"""Piezas compartidas por los servicios de learning-paths: errores con código, origen del curso y cliente HTTP."""

from fastapi import HTTPException
from kronlearn_shared.contracts import MIN_LESSONS_FOR_CERTIFICATE
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.security import aresolve_internal_auth, resolve_internal_api_key

from app.core.config import Settings
from app.models.level import Course

SERVICE_NAME = "levels"
SOURCE_BLUEPRINT = "blueprint"
SOURCE_AUTHORING = "authoring"
# Copia de una versión publicada del catálogo de un instructor (Ciclo 5).
SOURCE_CATALOG = "catalog"
# Origen de las preguntas de un curso de blueprint (Ciclo 3). Sin marca = curso anterior al Ciclo 3.
QUESTIONS_LLM = "llm"
QUESTIONS_MIXED = "mixed"
QUESTIONS_TEMPLATE = "template"

# Un cliente por proceso (conexiones reutilizadas); se cierra en el lifespan de la app.
http_client = InternalServiceClient(timeout_seconds=8.0)


def problem(status_code: int, code: str, message: str, headers: dict[str, str] | None = None) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message}, headers=headers)


def internal_api_key(settings: Settings) -> str:
    """Identidad `levels:` de INTERNAL_API_KEYS para las llamadas salientes."""
    return resolve_internal_api_key(settings.INTERNAL_API_KEYS, SERVICE_NAME)


async def internal_auth(settings: Settings) -> tuple[str | None, str | None]:
    """Resuelve cuenta de servicio KronIAM (``service.levels``) o clave interna heredada."""
    return await aresolve_internal_auth(settings.INTERNAL_API_KEYS, SERVICE_NAME)


def course_source(course: Course) -> str:
    """Origen del curso. Los cursos previos a la marca se deducen: con rúbrica = blueprint, sin ella = autoría."""
    meta = course.generation_metadata if isinstance(course.generation_metadata, dict) else {}
    source = meta.get("source")
    if source in (SOURCE_BLUEPRINT, SOURCE_AUTHORING, SOURCE_CATALOG):
        return source
    return SOURCE_BLUEPRINT if any(lvl.rubric_id for lvl in course.levels) else SOURCE_AUTHORING


def question_source(course: Course) -> str | None:
    """Origen de las preguntas del curso; None para cursos anteriores al Ciclo 3 (sin marca)."""
    meta = course.generation_metadata if isinstance(course.generation_metadata, dict) else {}
    source = meta.get("question_source")
    return source if source in (QUESTIONS_LLM, QUESTIONS_MIXED, QUESTIONS_TEMPLATE) else None


def non_certifiable_reason(course: Course) -> str | None:
    """Por qué el curso no otorga puntos ni certificado, o None si los otorga.

    D1: cursos de blueprint y de catálogo (estos con revisión del instructor); los de autoría propia son de
    práctica. D3: un curso de catálogo con menos de 10 lecciones también. D4: un curso cuyas preguntas son
    todas de plantilla es de práctica.
    """
    source = course_source(course)
    if source == SOURCE_CATALOG:
        # D3: el certificado exige 10 lecciones; un curso de catálogo más corto es de práctica.
        if len(course.levels) < MIN_LESSONS_FOR_CERTIFICATE:
            return (
                f"Este curso del catálogo tiene menos de {MIN_LESSONS_FOR_CERTIFICATE} lecciones: "
                "es de práctica y no otorga puntos ni certificado."
            )
        return None
    if source != SOURCE_BLUEPRINT:
        return "Este es un curso de práctica: no otorga puntos ni certificado."
    if question_source(course) == QUESTIONS_TEMPLATE:
        return (
            "Las preguntas de este curso son de respaldo porque no se pudieron generar: "
            "es de práctica y no otorga puntos ni certificado."
        )
    return None


def is_certifiable(course: Course) -> bool:
    return non_certifiable_reason(course) is None
