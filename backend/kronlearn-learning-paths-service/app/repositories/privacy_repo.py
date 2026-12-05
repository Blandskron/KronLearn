"""Derechos ARCO de learning-paths: cursos personalizados, progreso por nivel y cursos completados.

Los cursos de catálogo (``is_catalog_seed``) son contenido compartido y nunca se borran. Al borrar un
curso personalizado, PostgreSQL elimina en cascada lo que cuelga de él en otros servicios (módulos,
actividades y glosario del curso, y el progreso sobre ellos), porque se generó a partir del perfil del
usuario.
"""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.level import Course, CourseLevel, LevelQuestion, UserCourseCompletion, UserLevelProgress


class LearningPathsPrivacyRepository:
    @staticmethod
    def _own_courses(user_ref: str):
        return select(Course.id).where(Course.user_ref == user_ref, Course.is_catalog_seed.is_(False))

    @classmethod
    def export_user_data(cls, db: Session, user_ref: str) -> dict:
        courses = db.execute(
            select(Course, func.count(CourseLevel.id))
            .outerjoin(CourseLevel, CourseLevel.course_id == Course.id)
            .where(Course.id.in_(cls._own_courses(user_ref)))
            .group_by(Course.id)
            .order_by(Course.created_at, Course.id)
        ).all()
        progress = db.execute(
            select(UserLevelProgress, CourseLevel.title)
            .join(CourseLevel, CourseLevel.id == UserLevelProgress.level_id)
            .where(UserLevelProgress.user_ref == user_ref)
            .order_by(UserLevelProgress.updated_at, UserLevelProgress.id)
        ).all()
        completions = db.scalars(
            select(UserCourseCompletion)
            .where(UserCourseCompletion.user_ref == user_ref)
            .order_by(UserCourseCompletion.completed_at, UserCourseCompletion.id)
        ).all()
        return {
            "courses": [
                {
                    "id": c.id,
                    "topic": c.topic,
                    "title": c.title,
                    "description": c.description,
                    "learning_outcomes": c.learning_outcomes,
                    "status": c.status,
                    "levels": levels,
                    "created_at": c.created_at.isoformat(),
                }
                for c, levels in courses
            ],
            "level_progress": [
                {
                    "course_id": p.course_id,
                    "level_id": p.level_id,
                    "level_title": title,
                    "status": p.status,
                    "score": p.score,
                    "passed": p.passed,
                    "feedback": p.feedback,
                    "updated_at": p.updated_at.isoformat(),
                }
                for p, title in progress
            ],
            "course_completions": [
                {
                    "course_id": c.course_id,
                    "certificate_code": c.certificate_code,
                    "completed_at": c.completed_at.isoformat(),
                }
                for c in completions
            ],
        }

    @classmethod
    def erase_user_data(cls, db: Session, user_ref: str) -> dict[str, int]:
        """Borra sin hacer commit. Se borra de hijo a padre, sin depender de ``ON DELETE CASCADE`` (SQLite
        no lo aplica sin ``PRAGMA foreign_keys``)."""
        own_courses = cls._own_courses(user_ref)
        own_levels = select(CourseLevel.id).where(CourseLevel.course_id.in_(own_courses))
        progress = db.execute(
            delete(UserLevelProgress).where(
                (UserLevelProgress.user_ref == user_ref) | UserLevelProgress.course_id.in_(own_courses)
            )
        ).rowcount
        completions = db.execute(
            delete(UserCourseCompletion).where(
                (UserCourseCompletion.user_ref == user_ref) | UserCourseCompletion.course_id.in_(own_courses)
            )
        ).rowcount
        questions = db.execute(delete(LevelQuestion).where(LevelQuestion.level_id.in_(own_levels))).rowcount
        levels = db.execute(delete(CourseLevel).where(CourseLevel.course_id.in_(own_courses))).rowcount
        courses = db.execute(
            delete(Course).where(Course.user_ref == user_ref, Course.is_catalog_seed.is_(False))
        ).rowcount
        return {
            "user_level_progress": progress,
            "user_course_completions": completions,
            "level_questions": questions,
            "course_levels": levels,
            "courses": courses,
        }
