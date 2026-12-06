"""Acceso a datos del catálogo de instructores (Ciclo 5). Ningún método hace commit."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.level import CatalogCourse, CatalogCourseVersion, CatalogEnrollment, CertificateReview, Course


class CatalogRepository:
    @staticmethod
    def get(db: Session, catalog_id: str) -> CatalogCourse | None:
        return db.get(CatalogCourse, catalog_id)

    @staticmethod
    def list_owned(db: Session, owner_ref: str | None) -> list[CatalogCourse]:
        """Cursos de un autor; ``None`` = todos (administradores)."""
        query = select(CatalogCourse).order_by(CatalogCourse.updated_at.desc(), CatalogCourse.id)
        if owner_ref is not None:
            query = query.where(CatalogCourse.owner_ref == owner_ref)
        return list(db.scalars(query))

    @staticmethod
    def list_published(db: Session) -> list[CatalogCourse]:
        return list(
            db.scalars(
                select(CatalogCourse)
                .where(CatalogCourse.status == "published", CatalogCourse.published_version.is_not(None))
                .order_by(CatalogCourse.title, CatalogCourse.id)
            )
        )

    @staticmethod
    def get_version(db: Session, catalog_id: str, version: int) -> CatalogCourseVersion | None:
        return db.scalar(
            select(CatalogCourseVersion).where(
                CatalogCourseVersion.catalog_course_id == catalog_id, CatalogCourseVersion.version == version
            )
        )

    @staticmethod
    def enrollment_counts(db: Session, catalog_ids: list[str]) -> dict[tuple[str, int], int]:
        """Inscripciones por (curso de catálogo, versión)."""
        if not catalog_ids:
            return {}
        rows = db.execute(
            select(CatalogEnrollment.catalog_course_id, CatalogEnrollment.version, func.count(CatalogEnrollment.id))
            .where(CatalogEnrollment.catalog_course_id.in_(catalog_ids))
            .group_by(CatalogEnrollment.catalog_course_id, CatalogEnrollment.version)
        ).all()
        return {(cid, version): count for cid, version, count in rows}

    @staticmethod
    def pending_review_counts(db: Session, catalog_ids: list[str]) -> dict[str, int]:
        if not catalog_ids:
            return {}
        rows = db.execute(
            select(CertificateReview.catalog_course_id, func.count(CertificateReview.id))
            .where(CertificateReview.catalog_course_id.in_(catalog_ids), CertificateReview.status == "pending")
            .group_by(CertificateReview.catalog_course_id)
        ).all()
        return dict(rows)

    @staticmethod
    def enrollments_of_user(db: Session, user_ref: str) -> dict[str, CatalogEnrollment]:
        rows = db.scalars(select(CatalogEnrollment).where(CatalogEnrollment.user_ref == user_ref))
        return {e.catalog_course_id: e for e in rows}

    @staticmethod
    def get_enrollment(db: Session, catalog_id: str, user_ref: str) -> CatalogEnrollment | None:
        return db.scalar(
            select(CatalogEnrollment).where(
                CatalogEnrollment.catalog_course_id == catalog_id, CatalogEnrollment.user_ref == user_ref
            )
        )

    @staticmethod
    def get_review(db: Session, review_id: str) -> CertificateReview | None:
        return db.get(CertificateReview, review_id)

    @staticmethod
    def review_for_course(db: Session, course_id: str) -> CertificateReview | None:
        return db.scalar(select(CertificateReview).where(CertificateReview.course_id == course_id))

    @staticmethod
    def reviews_of_user(db: Session, user_ref: str) -> dict[str, CertificateReview]:
        rows = db.scalars(select(CertificateReview).where(CertificateReview.user_ref == user_ref))
        return {r.course_id: r for r in rows}

    @staticmethod
    def list_reviews(db: Session, owner_ref: str | None, status: str | None) -> list[tuple[CertificateReview, str]]:
        """Revisiones de los cursos de un autor (``None`` = todos) con el título del curso."""
        query = (
            select(CertificateReview, CatalogCourse.title)
            .join(CatalogCourse, CatalogCourse.id == CertificateReview.catalog_course_id)
            .order_by(CertificateReview.requested_at, CertificateReview.id)
        )
        if owner_ref is not None:
            query = query.where(CatalogCourse.owner_ref == owner_ref)
        if status is not None:
            query = query.where(CertificateReview.status == status)
        return [(review, title) for review, title in db.execute(query).all()]

    @staticmethod
    def course(db: Session, course_id: str) -> Course | None:
        return db.get(Course, course_id)
