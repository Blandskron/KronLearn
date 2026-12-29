"""Sincronización de actividades y glosario de un curso hacia activities.

El payload se calcula al materializar y se guarda en `generation_metadata.pending_sync` mientras no se
confirme; `courses.sync_status` queda en `pending` (aún no enviado), `synced` o `failed`. Así un fallo de
activities queda visible y `POST /levels/internal/sync/retry` puede reenviarlo sin el blueprint ni el JWT.
activities trata ambos lotes de forma idempotente, por lo que reintentar es seguro.
"""

import logging
from typing import Any

from kronlearn_shared.contracts import (
    ActivityBatchSyncIn,
    ActivitySyncItem,
    CourseBlueprint,
    GlossaryBatchSyncIn,
    GlossarySyncItem,
)
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import ACTIVITY_SYNCS
from app.models.level import Course
from app.repositories.levels_repo import LevelsRepository
from app.services.common import http_client, internal_auth

logger = logging.getLogger(__name__)

SYNC_PENDING = "pending"
SYNC_SYNCED = "synced"
SYNC_FAILED = "failed"


def _activities(course: Course, blueprint: CourseBlueprint | None) -> list[ActivitySyncItem]:
    by_order: dict[int, list] = {}
    if blueprint:
        order = 1
        for module in sorted(blueprint.modules, key=lambda m: m.order):
            for lvl in sorted(module.levels, key=lambda item: item.order):
                by_order[order] = list(lvl.activities or [])
                order += 1

    items: list[ActivitySyncItem] = []
    for lvl in sorted(course.levels, key=lambda item: item.order_index):
        objectives = lvl.learning_objectives or [f"Dominar los fundamentos de {lvl.title}"]
        objectives_md = "\n".join(f"- {obj}" for obj in objectives)
        metadata = {"order_index": lvl.order_index, "rubric_id": lvl.rubric_id}
        planned = by_order.get(lvl.order_index, [])
        for act in planned:
            items.append(
                ActivitySyncItem(
                    level_id=lvl.id,
                    title=act.title,
                    kind=act.kind,
                    instructions=act.instructions,
                    content_markdown=act.content_markdown
                    or (
                        f"# {lvl.title}\n\n## Instrucciones\n{act.instructions}\n\n"
                        f"## Objetivos de aprendizaje\n{objectives_md}\n\n"
                        "> [!TIP]\n> Completa tus notas personales y realiza la evaluación de 10 preguntas para aprobar esta lección."
                    ),
                    estimated_minutes=act.estimated_minutes,
                    metadata=metadata,
                )
            )
        if not planned:
            items.append(
                ActivitySyncItem(
                    level_id=lvl.id,
                    title=f"Lección {lvl.order_index}: {lvl.title}",
                    kind="lesson" if lvl.order_index <= 5 else "practice",
                    instructions=f"Estudia la lección '{lvl.title}' y completa la evaluación de 10 preguntas.",
                    content_markdown=(
                        f"# {lvl.title}\n\n## Objetivos de la lección\n{objectives_md}\n\n## Actividad guiada\n"
                        f"Analiza los conceptos clave de **{course.topic}**, documenta tus conclusiones en las notas "
                        "personales y valida tu aprendizaje en la evaluación de 10 preguntas."
                    ),
                    estimated_minutes=20,
                    metadata=metadata,
                )
            )
    return items


def catalog_activities(course: Course, lessons: dict[int, dict]) -> list[ActivitySyncItem]:
    """Una lectura por lección de un curso de catálogo: el Markdown del autor o, si no escribió, sus objetivos."""
    items: list[ActivitySyncItem] = []
    for lvl in sorted(course.levels, key=lambda item: item.order_index):
        lesson = lessons.get(lvl.order_index, {})
        objectives = "\n".join(f"- {obj}" for obj in (lvl.learning_objectives or []))
        content = str(lesson.get("content_markdown") or "").strip() or (
            f"# {lvl.title}\n\n## Objetivos de la lección\n{objectives or '- Repasa los conceptos de la lección.'}"
        )
        items.append(
            ActivitySyncItem(
                level_id=lvl.id,
                title=f"Lección {lvl.order_index}: {lvl.title}",
                kind="lesson",
                instructions=f"Lee la lección '{lvl.title}' y luego responde su evaluación.",
                content_markdown=content,
                estimated_minutes=int(lesson.get("estimated_minutes") or 20),
                metadata={"order_index": lvl.order_index, "source": "catalog"},
            )
        )
    return items


class ActivitiesSync:
    @staticmethod
    def prepare(
        course: Course, blueprint: CourseBlueprint | None, *, items: list[ActivitySyncItem] | None = None
    ) -> None:
        """Calcula y guarda el payload pendiente (sin commit). Validado con los contratos de activities.

        ``items`` reemplaza las actividades derivadas del blueprint (cursos de catálogo).
        """
        activities = ActivityBatchSyncIn(
            course_id=course.id, topic=course.topic, activities=items if items is not None else _activities(course, blueprint)
        )
        terms = [
            GlossarySyncItem(term=k, definition=v)
            for k, v in ((blueprint.glossary_terms if blueprint else None) or {}).items()
            if k and v
        ]
        payload: dict[str, Any] = {"activities": activities.model_dump(mode="json")}
        if terms:
            payload["glossary"] = GlossaryBatchSyncIn(
                course_id=course.id, topic=course.topic, terms=terms
            ).model_dump(mode="json")
        # JSON no rastrea mutaciones internas: se reasigna el diccionario completo.
        course.generation_metadata = {**(course.generation_metadata or {}), "pending_sync": payload}
        course.sync_status = SYNC_PENDING

    @staticmethod
    async def push(db: Session, course: Course) -> bool:
        """Envía el payload pendiente y deja el estado final con commit. Devuelve True si quedó sincronizado."""
        settings = get_settings()
        meta = dict(course.generation_metadata or {})
        payload = meta.get("pending_sync")
        if not payload:
            course.sync_status = SYNC_SYNCED
            db.commit()
            return True
        svc_token, api_key = await internal_auth(settings)
        ok = bool(settings.ACTIVITIES_URL and (svc_token or api_key))
        if not ok:
            logger.warning("Sincronización con activities omitida: falta ACTIVITIES_URL o credenciales internas")
        if ok:
            base = settings.ACTIVITIES_URL.rstrip("/")
            batches = [("/api/v1/activities/batch", payload["activities"])]
            if payload.get("glossary"):
                batches.append(("/api/v1/glossary/batch", payload["glossary"]))
            for path, body in batches:
                res = await http_client.post_json(
                    base + path, payload=body, token=svc_token, api_key=api_key, default={}, retries=2
                )
                if not res.ok:
                    logger.warning("Sincronización %s del curso %s falló: %s", path, course.id, res.error)
                    ok = False
                    break
        if ok:
            meta.pop("pending_sync", None)
            course.generation_metadata = meta
        course.sync_status = SYNC_SYNCED if ok else SYNC_FAILED
        ACTIVITY_SYNCS.inc(outcome=course.sync_status)
        db.commit()
        return ok

    @classmethod
    async def retry_pending(cls, db: Session, limit: int = 50) -> dict[str, int]:
        """Reintenta los cursos con sincronización pendiente o fallida (los más antiguos primero)."""
        courses = LevelsRepository.list_courses_by_sync_status(db, (SYNC_PENDING, SYNC_FAILED), limit)
        synced = 0
        for course in courses:
            if await cls.push(db, course):
                synced += 1
        return {"attempted": len(courses), "synced": synced, "failed": len(courses) - synced}
