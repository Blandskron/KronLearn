"""Derechos ARCO de learning-paths: cursos personalizados, progreso por nivel, intentos, cursos completados,
inscripciones y revisiones de certificado del catálogo.

Los cursos de catálogo que un instructor escribió son contenido compartido del que dependen otros estudiantes:
al suprimir al instructor se conservan y se reemplaza su referencia por ``erased`` (autor, quien publicó cada
versión y quien resolvió cada revisión).

Los cursos de catálogo (``is_catalog_seed``) son contenido compartido y nunca se borran. Al borrar un
curso personalizado, PostgreSQL elimina en cascada lo que cuelga de él en otros servicios (módulos,
actividades y glosario del curso, y el progreso sobre ellos), porque se generó a partir del perfil del
usuario.
"""

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.models.level import (
    CatalogCourse,
    CatalogCourseVersion,
    CatalogEnrollment,
    CertificateReview,
    Course,
    CourseLevel,
    LevelAttempt,
    LevelQuestion,
    UserCourseCompletion,
    UserLevelProgress,
)

ERASED_REF = "erased"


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
        attempts = db.scalars(
            select(LevelAttempt)
            .where(LevelAttempt.user_ref == user_ref)
            .order_by(LevelAttempt.created_at, LevelAttempt.id)
        ).all()
        enrollments = db.scalars(
            select(CatalogEnrollment)
            .where(CatalogEnrollment.user_ref == user_ref)
            .order_by(CatalogEnrollment.created_at, CatalogEnrollment.id)
        ).all()
        reviews = db.scalars(
            select(CertificateReview)
            .where(CertificateReview.user_ref == user_ref)
            .order_by(CertificateReview.requested_at, CertificateReview.id)
        ).all()
        authored = db.scalars(
            select(CatalogCourse).where(CatalogCourse.owner_ref == user_ref).order_by(CatalogCourse.created_at)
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
            "level_attempts": [
                {
                    "course_id": a.course_id,
                    "level_id": a.level_id,
                    "score": a.score,
                    "passed": a.passed,
                    "created_at": a.created_at.isoformat(),
                }
                for a in attempts
            ],
            "catalog_enrollments": [
                {
                    "catalog_course_id": e.catalog_course_id,
                    "version": e.version,
                    "course_id": e.course_id,
                    "created_at": e.created_at.isoformat(),
                }
                for e in enrollments
            ],
            "certificate_reviews": [
                {
                    "course_id": r.course_id,
                    "student_name": r.student_name,
                    "average_score": r.average_score,
                    "status": r.status,
                    "note": r.note,
                    "certificate_code": r.certificate_code,
                    "requested_at": r.requested_at.isoformat(),
                    "decided_at": r.decided_at.isoformat() if r.decided_at else None,
                }
                for r in reviews
            ],
            "authored_catalog_courses": [
                {
                    "id": c.id,
                    "title": c.title,
                    "status": c.status,
                    "published_version": c.published_version,
                    "created_at": c.created_at.isoformat(),
                }
                for c in authored
            ],
        }

    @classmethod
    def erase_user_data(cls, db: Session, user_ref: str) -> dict[str, int]:
        """Borra sin hacer commit. Se borra de hijo a padre, sin depender de ``ON DELETE CASCADE`` (SQLite
        no lo aplica sin ``PRAGMA foreign_keys``)."""
        own_courses = cls._own_courses(user_ref)
        own_levels = select(CourseLevel.id).where(CourseLevel.course_id.in_(own_courses))
        reviews = db.execute(
            delete(CertificateReview).where(
                (CertificateReview.user_ref == user_ref) | CertificateReview.course_id.in_(own_courses)
            )
        ).rowcount
        enrollments = db.execute(
            delete(CatalogEnrollment).where(
                (CatalogEnrollment.user_ref == user_ref) | CatalogEnrollment.course_id.in_(own_courses)
            )
        ).rowcount
        authored = db.execute(
            update(CatalogCourse).where(CatalogCourse.owner_ref == user_ref).values(owner_ref=ERASED_REF)
        ).rowcount
        db.execute(
            update(CatalogCourseVersion)
            .where(CatalogCourseVersion.published_by == user_ref)
            .values(published_by=ERASED_REF)
        )
        db.execute(
            update(CertificateReview).where(CertificateReview.reviewer_ref == user_ref).values(reviewer_ref=ERASED_REF)
        )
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
        attempts = db.execute(
            delete(LevelAttempt).where((LevelAttempt.user_ref == user_ref) | LevelAttempt.course_id.in_(own_courses))
        ).rowcount
        questions = db.execute(delete(LevelQuestion).where(LevelQuestion.level_id.in_(own_levels))).rowcount
        levels = db.execute(delete(CourseLevel).where(CourseLevel.course_id.in_(own_courses))).rowcount
        courses = db.execute(
            delete(Course).where(Course.user_ref == user_ref, Course.is_catalog_seed.is_(False))
        ).rowcount
        return {
            "user_level_progress": progress,
            "user_course_completions": completions,
            "level_attempts": attempts,
            "level_questions": questions,
            "course_levels": levels,
            "courses": courses,
            "certificate_reviews": reviews,
            "catalog_enrollments": enrollments,
            "catalog_courses_pseudonymized": authored,
        }
