"""Creación de cursos: materialización desde curriculum y completado a 10 lecciones de 10 preguntas.

Los cursos de instructores se crean en el catálogo (``app.services.catalog``, Ciclo 5).

Al materializar, evaluation escribe las preguntas de cada nivel (Ciclo 3); las plantillas son el respaldo
marcado. Toda la expansión ocurre al crear el curso. Leer cursos nunca escribe (antes `GET /levels/me` expandía en cada
lectura y las lecturas concurrentes duplicaban lecciones).
"""

import logging
from urllib.parse import quote

from fastapi import status
from kronlearn_shared.contracts import MIN_LESSONS_FOR_CERTIFICATE, CourseBlueprint, curriculum_url
from kronlearn_shared.security import AuthUser
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import COURSES_CREATED
from app.models.level import Course, CourseLevel, LevelQuestion
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import CourseCreateIn, LevelSeedIn
from app.services.common import SOURCE_BLUEPRINT, course_source, http_client, problem
from app.services.question_bank import build_level_questions, complete_level_questions
from app.services.question_generation import QuestionGenerator, course_question_source

logger = logging.getLogger(__name__)

_LESSON_EXPANSION_TEMPLATES: tuple[tuple[str, str], ...] = (
    ("Fundamentos", "Conceptos y terminología clave"),
    ("Fundamentos", "Principios operativos esenciales"),
    ("Fundamentos", "Análisis de casos base"),
    ("Fundamentos", "Práctica estructurada de fundamentos"),
    ("Aplicación Práctica", "Resolución de problemas intermedios"),
    ("Aplicación Práctica", "Herramientas y buenas prácticas"),
    ("Aplicación Práctica", "Diagnóstico y corrección de errores"),
    ("Aplicación Práctica", "Optimización y criterios de calidad"),
    ("Aplicación Práctica", "Proyecto aplicado guiado"),
    ("Aplicación Práctica", "Desafío integrador y síntesis final"),
)


def _expansion_levels(topic: str, existing_titles: set[str], next_order: int, missing: int, rubric_id: str | None):
    """Lecciones de plantilla para completar un curso, sin repetir títulos."""
    for module_label, lesson_label in _LESSON_EXPANSION_TEMPLATES:
        if missing <= 0:
            return
        title = f"{module_label} de {topic}: {lesson_label} en {topic}"
        if title.strip().lower() in existing_titles:
            continue
        objectives = [f"{lesson_label} aplicados a {topic}", f"Resolver casos prácticos de {topic}"]
        yield LevelSeedIn(
            order_index=next_order,
            title=title,
            learning_objectives=objectives,
            passing_threshold=70.0 if next_order <= 5 else 75.0,
            rubric_id=rubric_id,
            questions=build_level_questions(topic, title, objectives),
        )
        existing_titles.add(title.strip().lower())
        next_order += 1
        missing -= 1


class CourseBuilder:
    MIN_LEVELS = MIN_LESSONS_FOR_CERTIFICATE

    @classmethod
    def levels_from_blueprint(cls, blueprint: CourseBlueprint) -> list[LevelSeedIn]:
        """Un nivel por nivel del blueprint (en orden de módulo), completado hasta MIN_LEVELS con plantillas."""
        levels: list[LevelSeedIn] = []
        for module in sorted(blueprint.modules, key=lambda m: m.order):
            for lvl in sorted(module.levels, key=lambda item: item.order):
                levels.append(
                    LevelSeedIn(
                        order_index=len(levels) + 1,
                        title=f"{module.title}: {lvl.title}",
                        learning_objectives=lvl.learning_objectives,
                        passing_threshold=lvl.rubric.passing_threshold,
                        rubric_id=lvl.rubric.rubric_id,
                        questions=build_level_questions(blueprint.topic, lvl.title, lvl.learning_objectives),
                    )
                )
        if not levels:
            raise problem(
                status.HTTP_422_UNPROCESSABLE_ENTITY, "empty_blueprint", "El blueprint no contiene niveles para materializar"
            )
        levels.extend(
            _expansion_levels(
                blueprint.topic,
                {lvl.title.strip().lower() for lvl in levels},
                len(levels) + 1,
                cls.MIN_LEVELS - len(levels),
                levels[-1].rubric_id,
            )
        )
        return levels

    @classmethod
    def existing_course(cls, db: Session, user_ref: str, course_id: str) -> Course | None:
        """El curso ya materializado de este estudiante, o None. 409 si el id pertenece a otro estudiante."""
        existing = LevelsRepository.get_course(db, course_id)
        if existing and existing.user_ref != user_ref:
            raise problem(status.HTTP_409_CONFLICT, "course_id_conflict", "El curso pertenece a otro usuario")
        return existing

    @classmethod
    async def materialize(cls, db: Session, user_ref: str, blueprint: CourseBlueprint) -> tuple[Course, bool]:
        """Crea el curso con el MISMO id del blueprint de curriculum. Idempotente: si ya existe, lo devuelve.

        Las preguntas se piden a evaluation solo si el curso no existe; no hace commit.
        """
        existing = cls.existing_course(db, user_ref, blueprint.course_id)
        if existing:
            return existing, False
        levels, question_sources = await QuestionGenerator.fill_levels(
            blueprint.topic, cls.levels_from_blueprint(blueprint)
        )
        course = LevelsRepository.create_course(
            db,
            user_ref,
            CourseCreateIn(
                topic=blueprint.topic,
                title=blueprint.title,
                description=blueprint.description,
                levels=levels,
            ),
            generation_metadata={
                "source": SOURCE_BLUEPRINT,
                "question_source": course_question_source(question_sources),
                "question_sources": question_sources,
            },
            learning_outcomes=list(blueprint.learning_outcomes),
            course_id=blueprint.course_id,
            commit=False,
        )
        COURSES_CREATED.inc(source=SOURCE_BLUEPRINT)
        return course, True

    @classmethod
    async def fetch_blueprint(cls, user: AuthUser, course_id: str) -> CourseBlueprint:
        """Blueprint del curso desde curriculum con el JWT del propio estudiante (curriculum filtra por dueño)."""
        url = curriculum_url(get_settings().CURRICULUM_URL, "course_me", course_id=quote(course_id, safe=""))
        res = await http_client.get_json(url, token=user.raw_token, default={})
        if res.status_code == 404:
            raise problem(status.HTTP_404_NOT_FOUND, "blueprint_not_found", "No existe un curso diseñado con ese id")
        if not res.ok:
            raise problem(
                status.HTTP_503_SERVICE_UNAVAILABLE, "curriculum_unavailable", "No pudimos obtener el diseño del curso"
            )
        try:
            blueprint = CourseBlueprint.model_validate(res.data)
        except ValidationError as exc:
            logger.warning("curriculum devolvió un blueprint inválido para %s: %s", course_id, exc.error_count())
            raise problem(
                status.HTTP_502_BAD_GATEWAY, "invalid_blueprint", "El diseño del curso no cumple el contrato"
            ) from exc
        if blueprint.course_id != course_id:
            raise problem(status.HTTP_502_BAD_GATEWAY, "invalid_blueprint", "El diseño recibido es de otro curso")
        return blueprint

    @classmethod
    def complete_course(cls, course: Course) -> bool:
        """Completa un curso de blueprint a MIN_LEVELS lecciones de 10 preguntas. No hace commit.

        Lo usa el completado único de cursos antiguos (`app.scripts.complete_courses`).
        """
        if course_source(course) != SOURCE_BLUEPRINT or not course.levels:
            return False
        changed = False
        ordered = sorted(course.levels, key=lambda lv: lv.order_index)
        for seed in _expansion_levels(
            course.topic,
            {lvl.title.strip().lower() for lvl in ordered},
            ordered[-1].order_index + 1,
            cls.MIN_LEVELS - len(ordered),
            next((lvl.rubric_id for lvl in reversed(ordered) if lvl.rubric_id), None),
        ):
            level = CourseLevel(
                order_index=seed.order_index,
                title=seed.title,
                learning_objectives=seed.learning_objectives,
                passing_threshold=seed.passing_threshold,
                rubric_id=seed.rubric_id,
            )
            level.questions.extend(
                LevelQuestion(
                    prompt=q.prompt, options=q.options, correct_option=q.correct_option, explanation=q.explanation
                )
                for q in seed.questions
            )
            course.levels.append(level)
            changed = True
        for level in course.levels:
            changed = complete_level_questions(level, course.topic) or changed
        return changed
