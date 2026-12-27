"""Repositorio de Actividades, Progreso y Glosario."""

from datetime import datetime, timedelta, timezone
from typing import Any

from kronlearn_shared.contracts import ActivityBatchSyncIn, GlossaryBatchSyncIn
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.activity import Activity, GlossaryTerm, UserActivityProgress, UserFlashcardProgress
from app.schemas.activity import ActivityCreate, GlossaryTermCreate

DEFAULT_GLOSSARY_TERMS: list[dict[str, str]] = [
    {
        "topic": "Inteligencia Artificial",
        "term": "Aprendizaje Supervisado",
        "definition": "Enfoque de Machine Learning que entrena modelos a partir de ejemplos etiquetados de entrada y salida.",
    },
    {
        "topic": "Inteligencia Artificial",
        "term": "Overfitting",
        "definition": "Sobreajuste de un modelo a los datos de entrenamiento que reduce su capacidad de generalizar a datos nuevos.",
    },
    {
        "topic": "Inteligencia Artificial",
        "term": "Embedding",
        "definition": "Representación vectorial densa que captura el significado semántico de textos, imágenes o entidades.",
    },
    {
        "topic": "Finanzas Personales",
        "term": "Fondo de Emergencia",
        "definition": "Reserva líquida equivalente a 3–6 meses de gastos esenciales destinada a imprevistos sin endeudarse.",
    },
    {
        "topic": "Finanzas Personales",
        "term": "Interés Compuesto",
        "definition": "Crecimiento exponencial del capital cuando los rendimientos generados se reinvierten y producen nuevos intereses.",
    },
    {
        "topic": "Finanzas Personales",
        "term": "Diversificación",
        "definition": "Distribución del capital entre activos distintos para reducir el riesgo específico sin sacrificar retorno esperado.",
    },
    {
        "topic": "Programación",
        "term": "Idempotencia",
        "definition": "Propiedad de una operación que produce el mismo estado final aunque se ejecute una o múltiples veces.",
    },
    {
        "topic": "Programación",
        "term": "Complejidad Temporal",
        "definition": "Medida asintótica (notación Big-O) de cómo crece el tiempo de ejecución de un algoritmo según el tamaño de entrada.",
    },
    {
        "topic": "Programación",
        "term": "Inyección de Dependencias",
        "definition": "Patrón de diseño que suministra colaboradores externos a un componente para facilitar pruebas y desacoplamiento.",
    },
    {
        "topic": "Pensamiento Crítico",
        "term": "Sesgo de Confirmación",
        "definition": "Tendencia cognitiva a buscar e interpretar información que refuerza creencias previas ignorando evidencia contraria.",
    },
    {
        "topic": "Pensamiento Crítico",
        "term": "Falsabilidad",
        "definition": "Criterio científico que exige que una hipótesis pueda ponerse a prueba y potencialmente refutarse con evidencia.",
    },
    {
        "topic": "Pensamiento Crítico",
        "term": "Pensamiento de Primeros Principios",
        "definition": "Método de análisis que descompone un problema en sus verdades fundamentales para reconstruir soluciones desde cero.",
    },
]


class ActivityRepository:
    @staticmethod
    def create(db: Session, data: ActivityCreate) -> Activity:
        activity = Activity(
            level_id=data.level_id,
            course_id=data.course_id,
            topic=data.topic,
            title=data.title,
            kind=data.kind,
            instructions=data.instructions,
            content_markdown=data.content_markdown,
            estimated_minutes=data.estimated_minutes,
            extra_metadata=data.metadata,
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)
        return activity

    @staticmethod
    def upsert_batch(db: Session, payload: ActivityBatchSyncIn) -> list[Activity]:
        results: list[Activity] = []
        for item in payload.activities:
            existing = (
                db.query(Activity)
                .filter(
                    Activity.level_id == item.level_id,
                    Activity.title == item.title,
                )
                .first()
            )
            if existing:
                existing.course_id = payload.course_id
                existing.topic = payload.topic
                existing.kind = item.kind
                existing.instructions = item.instructions
                existing.content_markdown = item.content_markdown
                existing.estimated_minutes = item.estimated_minutes
                existing.extra_metadata = item.metadata
                results.append(existing)
            else:
                row = Activity(
                    level_id=item.level_id,
                    course_id=payload.course_id,
                    topic=payload.topic,
                    title=item.title,
                    kind=item.kind,
                    instructions=item.instructions,
                    content_markdown=item.content_markdown,
                    estimated_minutes=item.estimated_minutes,
                    extra_metadata=item.metadata,
                )
                db.add(row)
                results.append(row)
        db.commit()
        for row in results:
            db.refresh(row)
        return results

    @staticmethod
    def get_by_id(db: Session, activity_id: str) -> Activity | None:
        return db.query(Activity).filter(Activity.id == activity_id).first()

    @staticmethod
    def list_filtered(
        db: Session,
        *,
        course_id: str | None = None,
        level_id: str | None = None,
        topic: str | None = None,
        kind: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Activity]:
        q = db.query(Activity)
        if course_id:
            q = q.filter(Activity.course_id == course_id)
        if level_id:
            q = q.filter(Activity.level_id == level_id)
        if topic:
            q = q.filter(Activity.topic.ilike(f"%{topic}%"))
        if kind:
            q = q.filter(Activity.kind == kind)
        return q.order_by(Activity.created_at.asc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_progress(db: Session, user_ref: str, activity_id: str) -> UserActivityProgress | None:
        return (
            db.query(UserActivityProgress)
            .filter(
                UserActivityProgress.user_ref == user_ref,
                UserActivityProgress.activity_id == activity_id,
            )
            .first()
        )

    @staticmethod
    def list_user_progress(
        db: Session,
        user_ref: str,
        *,
        activity_ids: list[str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[UserActivityProgress]:
        q = db.query(UserActivityProgress).filter(UserActivityProgress.user_ref == user_ref)
        if activity_ids is not None:
            if not activity_ids:
                return []
            q = q.filter(UserActivityProgress.activity_id.in_(activity_ids))
        return q.order_by(UserActivityProgress.updated_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def upsert_progress(
        db: Session,
        user_ref: str,
        activity_id: str,
        progress_ratio: float,
        artifacts: dict[str, Any],
        notes: str | None,
    ) -> UserActivityProgress:
        existing = (
            db.query(UserActivityProgress)
            .filter(
                UserActivityProgress.user_ref == user_ref,
                UserActivityProgress.activity_id == activity_id,
            )
            .first()
        )
        if existing:
            existing.progress_ratio = progress_ratio
            existing.artifacts = artifacts
            existing.notes = notes
            db.commit()
            db.refresh(existing)
            return existing

        row = UserActivityProgress(
            user_ref=user_ref,
            activity_id=activity_id,
            progress_ratio=progress_ratio,
            artifacts=artifacts,
            notes=notes,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row


class GlossaryRepository:
    @staticmethod
    def count_all(db: Session) -> int:
        return db.query(GlossaryTerm).count()

    @classmethod
    def ensure_default_seeded(cls, db: Session) -> None:
        if cls.count_all(db) > 0:
            return
        for item in DEFAULT_GLOSSARY_TERMS:
            db.add(GlossaryTerm(**item))
        db.commit()

    @staticmethod
    def upsert_term(db: Session, data: GlossaryTermCreate) -> GlossaryTerm:
        existing = (
            db.query(GlossaryTerm)
            .filter(
                func.lower(GlossaryTerm.topic) == data.topic.strip().lower(),
                func.lower(GlossaryTerm.term) == data.term.strip().lower(),
            )
            .first()
        )
        if existing:
            existing.definition = data.definition.strip()
            if data.course_id:
                existing.course_id = data.course_id
            db.commit()
            db.refresh(existing)
            return existing

        row = GlossaryTerm(
            course_id=data.course_id,
            topic=data.topic.strip(),
            term=data.term.strip(),
            definition=data.definition.strip(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def upsert_batch(db: Session, payload: GlossaryBatchSyncIn) -> list[GlossaryTerm]:
        results: list[GlossaryTerm] = []
        clean_topic = payload.topic.strip()
        for item in payload.terms:
            clean_term = item.term.strip()
            existing = (
                db.query(GlossaryTerm)
                .filter(
                    func.lower(GlossaryTerm.topic) == clean_topic.lower(),
                    func.lower(GlossaryTerm.term) == clean_term.lower(),
                )
                .first()
            )
            if existing:
                existing.definition = item.definition.strip()
                if payload.course_id:
                    existing.course_id = payload.course_id
                results.append(existing)
            else:
                row = GlossaryTerm(
                    course_id=payload.course_id,
                    topic=clean_topic,
                    term=clean_term,
                    definition=item.definition.strip(),
                )
                db.add(row)
                results.append(row)
        db.commit()
        for row in results:
            db.refresh(row)
        return results

    @staticmethod
    def get_all(
        db: Session,
        *,
        search: str | None = None,
        course_id: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[GlossaryTerm]:
        q = db.query(GlossaryTerm)
        if course_id:
            q = q.filter(GlossaryTerm.course_id == course_id)
        if search:
            pattern = f"%{search.strip()}%"
            q = q.filter(
                GlossaryTerm.topic.ilike(pattern)
                | GlossaryTerm.term.ilike(pattern)
                | GlossaryTerm.definition.ilike(pattern)
            )
        return q.order_by(GlossaryTerm.topic, GlossaryTerm.term).offset(offset).limit(limit).all()

    @staticmethod
    def get_by_topic(db: Session, topic: str) -> list[GlossaryTerm]:
        clean = topic.strip()
        exact = (
            db.query(GlossaryTerm)
            .filter(func.lower(GlossaryTerm.topic) == clean.lower())
            .order_by(GlossaryTerm.term)
            .all()
        )
        if exact:
            return exact
        return (
            db.query(GlossaryTerm)
            .filter(GlossaryTerm.topic.ilike(f"%{clean}%"))
            .order_by(GlossaryTerm.term)
            .all()
        )

    @staticmethod
    def get_term_by_id(db: Session, term_id: str) -> GlossaryTerm | None:
        return db.query(GlossaryTerm).filter(GlossaryTerm.id == term_id).first()


class FlashcardRepository:
    @staticmethod
    def list_progress_map(db: Session, user_ref: str) -> dict[str, UserFlashcardProgress]:
        rows = db.query(UserFlashcardProgress).filter(UserFlashcardProgress.user_ref == user_ref).all()
        return {r.term_id: r for r in rows}

    @staticmethod
    def record_sm2_review(
        db: Session, user_ref: str, term_id: str, quality: int
    ) -> UserFlashcardProgress:
        now = datetime.now(timezone.utc)
        existing = (
            db.query(UserFlashcardProgress)
            .filter(
                UserFlashcardProgress.user_ref == user_ref,
                UserFlashcardProgress.term_id == term_id,
            )
            .first()
        )
        repetitions = existing.repetitions if existing else 0
        interval_days = existing.interval_days if existing else 0
        ease_factor = existing.ease_factor if existing else 2.5

        if quality < 3:
            repetitions = 0
            interval_days = 1
        else:
            if repetitions == 0:
                interval_days = 1
            elif repetitions == 1:
                interval_days = 6
            else:
                interval_days = max(1, round(interval_days * ease_factor))
            repetitions += 1

        ease_factor = round(
            max(1.3, ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))),
            4,
        )
        next_review_at = now + timedelta(days=interval_days)

        if existing:
            existing.repetitions = repetitions
            existing.interval_days = interval_days
            existing.ease_factor = ease_factor
            existing.next_review_at = next_review_at
            db.commit()
            db.refresh(existing)
            return existing

        row = UserFlashcardProgress(
            user_ref=user_ref,
            term_id=term_id,
            repetitions=repetitions,
            interval_days=interval_days,
            ease_factor=ease_factor,
            next_review_at=next_review_at,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row
