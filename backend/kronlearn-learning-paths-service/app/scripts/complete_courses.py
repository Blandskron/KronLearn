"""Completado único de cursos antiguos a 10 lecciones de 10 preguntas (auditoría, Ciclo 2).

Antes, `GET /levels/me` y `GET /levels/{id}/questions` completaban los cursos en cada lectura. Ahora eso
ocurre solo al materializar; este script deja al día los cursos creados antes. Es idempotente.

Uso (dentro del contenedor de levels): `python -m app.scripts.complete_courses`
"""

import logging

from app.db import session
from app.models.level import Course
from app.services.course_builder import CourseBuilder

logger = logging.getLogger("complete_courses")


def main() -> dict[str, int]:
    completed = 0
    with session.SessionLocal() as db:
        courses = db.query(Course).all()
        for course in courses:
            if CourseBuilder.complete_course(course):
                completed += 1
        db.commit()
        result = {"courses": len(courses), "completed": completed}
    logger.info("Completado de cursos: %s", result)
    return result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(main())
