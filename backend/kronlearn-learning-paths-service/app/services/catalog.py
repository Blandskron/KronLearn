"""Catálogo de instructores (auditoría learning-paths, Ciclo 5, decisión D1).

- **Autoría:** el autor (roles ``AUTHORING_ROLES``) edita un borrador libre; publicar valida el contenido completo
  y congela una versión inmutable. Volver a publicar crea otra versión; archivar retira el curso del catálogo.
- **Inscripción:** el estudiante recibe una copia propia de la versión vigente (``Course`` con ``source=catalog``),
  con las opciones barajadas. Nada de lo que el autor cambie después altera su progreso ni sus intentos.
- **Certificado con revisión:** al completar un curso de catálogo que cumple D3 se abre una revisión; el autor
  la aprueba (se emite el certificado) o la rechaza con un comentario que el estudiante ve. Si el estudiante
  mejora sus niveles tras un rechazo, la revisión vuelve a quedar pendiente.
- **Avisos (auditoría de notifications, Ciclo 4):** abrir o reabrir una revisión avisa al autor
  (``certificate_review_requested``); aprobar o rechazar avisa al estudiante (``certificate_review_decided``).
  Se envían después del commit con ``app.services.notifier``.
"""

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import BackgroundTasks, status
from kronlearn_shared.contracts import MIN_LESSONS_FOR_CERTIFICATE, MIN_QUESTIONS_PER_LEVEL
from kronlearn_shared.security import AuthUser
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import (
    CATALOG_ENROLLMENTS,
    CATALOG_PUBLICATIONS,
    CERTIFICATE_REVIEWS,
    CERTIFICATES,
    COURSES_CREATED,
)
from app.models.level import CatalogCourse, CatalogCourseVersion, CatalogEnrollment, CertificateReview, Course
from app.repositories.catalog_repo import CatalogRepository
from app.repositories.levels_repo import LevelsRepository
from app.schemas.catalog import (
    CatalogAuthoringOut,
    CatalogAuthoringSummaryOut,
    CatalogCourseDraftIn,
    CatalogLevelDraft,
    CatalogPublicOut,
    CatalogVersionOut,
    CertificateReviewOut,
)
from app.schemas.level import CourseCreateIn, LevelSeedIn, QuestionSeedIn
from app.services.activities_sync import ActivitiesSync, catalog_activities
from app.services.certification import issue_certificate
from app.services.common import SOURCE_CATALOG, problem
from app.services.notifier import deliver, review_decided, review_requested
from app.services.question_bank import shuffle_question

logger = logging.getLogger(__name__)

ADMIN_ROLES = ("admin", "curriculum:admin")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _is_admin(user: AuthUser) -> bool:
    return user.has_any_role(ADMIN_ROLES)


def _require_author(user: AuthUser) -> None:
    if not user.has_any_role(get_settings().authoring_roles):
        raise problem(
            status.HTTP_403_FORBIDDEN, "authoring_forbidden", "Solo instructores o administradores pueden crear cursos"
        )


def _content(course: CatalogCourse) -> dict:
    """Contenido comparable del borrador (lo que se congelaría al publicar)."""
    return {
        "topic": course.topic,
        "title": course.title,
        "description": course.description,
        "levels": (course.draft or {}).get("levels", []),
    }


def publish_issues(draft: dict) -> list[str]:
    """Lo que falta para publicar, en frases que el autor puede seguir. Vacío = se puede publicar."""
    issues: list[str] = []
    levels = draft.get("levels", [])
    if not levels:
        return ["Agrega al menos una lección."]
    for li, level in enumerate(levels, start=1):
        if not str(level.get("title", "")).strip():
            issues.append(f"Lección {li}: escribe un título.")
        questions = level.get("questions", [])
        if len(questions) < MIN_QUESTIONS_PER_LEVEL:
            issues.append(
                f"Lección {li}: tiene {len(questions)} preguntas y necesita al menos {MIN_QUESTIONS_PER_LEVEL}."
            )
        prompts: set[str] = set()
        for qi, question in enumerate(questions, start=1):
            seed = _seed(question)
            if seed is None:
                issues.append(
                    f"Lección {li}, pregunta {qi}: completa el enunciado y al menos dos opciones, "
                    "y elige la respuesta correcta entre ellas."
                )
                continue
            key = seed.prompt.lower()
            if key in prompts:
                issues.append(f"Lección {li}, pregunta {qi}: repite el enunciado de otra pregunta.")
            prompts.add(key)
    return issues


def _seed(question: dict) -> QuestionSeedIn | None:
    """Pregunta lista para estudiantes (sin opciones vacías) o None si está incompleta."""
    options = {k: str(v).strip() for k, v in (question.get("options") or {}).items() if str(v).strip()}
    key = (question.get("correct_option") or "").strip().upper()
    if not str(question.get("prompt", "")).strip() or len(options) < 2 or key not in options:
        return None
    try:
        return QuestionSeedIn(
            prompt=str(question["prompt"]).strip(),
            options=options,
            correct_option=key,
            explanation=str(question.get("explanation", "")).strip(),
        )
    except ValidationError:
        return None


class CatalogAuthoringService:
    @staticmethod
    def _owned(db: Session, user: AuthUser, catalog_id: str) -> CatalogCourse:
        _require_author(user)
        course = CatalogRepository.get(db, catalog_id)
        if not course or (course.owner_ref != user.user_ref and not _is_admin(user)):
            # Un curso ajeno se trata como inexistente: no se revela qué cursos tiene otro autor.
            raise problem(status.HTTP_404_NOT_FOUND, "catalog_course_not_found", "Curso de catálogo no encontrado")
        return course

    @staticmethod
    def _changed(course: CatalogCourse) -> bool:
        if course.published_version is None:
            return False
        latest = next((v for v in course.versions if v.version == course.published_version), None)
        return latest is None or latest.content != _content(course)

    @classmethod
    def to_out(cls, db: Session, course: CatalogCourse) -> CatalogAuthoringOut:
        counts = CatalogRepository.enrollment_counts(db, [course.id])
        draft = course.draft or {}
        levels = [CatalogLevelDraft.model_validate(level) for level in draft.get("levels", [])]
        return CatalogAuthoringOut(
            id=course.id,
            topic=course.topic,
            title=course.title,
            description=course.description,
            status=course.status,
            levels=levels,
            published_version=course.published_version,
            has_unpublished_changes=cls._changed(course),
            versions=[
                CatalogVersionOut(
                    version=v.version, published_at=v.published_at, enrollments=counts.get((course.id, v.version), 0)
                )
                for v in course.versions
            ],
            enrollments_total=sum(n for (cid, _), n in counts.items() if cid == course.id),
            pending_reviews=CatalogRepository.pending_review_counts(db, [course.id]).get(course.id, 0),
            publish_issues=publish_issues(draft),
            certifiable_when_published=len(levels) >= MIN_LESSONS_FOR_CERTIFICATE,
            updated_at=course.updated_at,
        )

    @classmethod
    def list_owned(cls, db: Session, user: AuthUser) -> list[CatalogAuthoringSummaryOut]:
        _require_author(user)
        courses = CatalogRepository.list_owned(db, None if _is_admin(user) else user.user_ref)
        ids = [c.id for c in courses]
        counts = CatalogRepository.enrollment_counts(db, ids)
        pending = CatalogRepository.pending_review_counts(db, ids)
        return [
            CatalogAuthoringSummaryOut(
                id=c.id,
                topic=c.topic,
                title=c.title,
                status=c.status,
                published_version=c.published_version,
                has_unpublished_changes=cls._changed(c),
                enrollments_total=sum(n for (cid, _), n in counts.items() if cid == c.id),
                pending_reviews=pending.get(c.id, 0),
                updated_at=c.updated_at,
            )
            for c in courses
        ]

    @staticmethod
    def _apply(course: CatalogCourse, data: CatalogCourseDraftIn) -> None:
        course.topic = data.topic.strip()
        course.title = data.title.strip()
        course.description = data.description.strip()
        course.draft = {"levels": [level.model_dump(mode="json") for level in data.levels]}
        course.updated_at = _now()

    @classmethod
    def create(cls, db: Session, user: AuthUser, data: CatalogCourseDraftIn) -> CatalogCourse:
        _require_author(user)
        course = CatalogCourse(id=str(uuid4()), owner_ref=user.user_ref, status="draft")
        cls._apply(course, data)
        db.add(course)
        db.commit()
        return course

    @classmethod
    def update(cls, db: Session, user: AuthUser, catalog_id: str, data: CatalogCourseDraftIn) -> CatalogCourse:
        """Cambia el borrador. Lo publicado y las copias de los estudiantes no cambian hasta volver a publicar."""
        course = cls._owned(db, user, catalog_id)
        cls._apply(course, data)
        db.commit()
        return course

    @classmethod
    def get(cls, db: Session, user: AuthUser, catalog_id: str) -> CatalogCourse:
        return cls._owned(db, user, catalog_id)

    @classmethod
    def delete(cls, db: Session, user: AuthUser, catalog_id: str) -> None:
        course = cls._owned(db, user, catalog_id)
        if course.versions:
            raise problem(
                status.HTTP_409_CONFLICT,
                "catalog_course_published",
                "Un curso que ya se publicó no se borra: archívalo para retirarlo del catálogo",
            )
        db.delete(course)
        db.commit()

    @classmethod
    def publish(cls, db: Session, user: AuthUser, catalog_id: str) -> CatalogCourse:
        course = cls._owned(db, user, catalog_id)
        issues = publish_issues(course.draft or {})
        if issues:
            raise problem(status.HTTP_422_UNPROCESSABLE_ENTITY, "catalog_not_publishable", " ".join(issues[:5]))
        if course.published_version is not None and not cls._changed(course):
            # Nada nuevo: no se crea otra versión (idempotente); un curso archivado vuelve al catálogo.
            if course.status != "published":
                course.status = "published"
                course.updated_at = _now()
                db.commit()
                CATALOG_PUBLICATIONS.inc(action="republished")
            return course
        version = (course.published_version or 0) + 1
        course.versions.append(
            CatalogCourseVersion(version=version, content=_content(course), published_by=user.user_ref, published_at=_now())
        )
        course.published_version = version
        course.status = "published"
        course.updated_at = _now()
        db.commit()
        CATALOG_PUBLICATIONS.inc(action="published")
        return course

    @classmethod
    def archive(cls, db: Session, user: AuthUser, catalog_id: str) -> CatalogCourse:
        """Retira el curso del catálogo: nadie más se inscribe; los inscritos conservan su copia."""
        course = cls._owned(db, user, catalog_id)
        if course.status != "archived":
            course.status = "archived"
            course.updated_at = _now()
            db.commit()
            CATALOG_PUBLICATIONS.inc(action="archived")
        return course


class CatalogEnrollmentService:
    @staticmethod
    def list_published(db: Session, user_ref: str) -> list[CatalogPublicOut]:
        enrolled = CatalogRepository.enrollments_of_user(db, user_ref)
        out: list[CatalogPublicOut] = []
        for course in CatalogRepository.list_published(db):
            version = CatalogRepository.get_version(db, course.id, course.published_version)
            if version is None:
                continue
            levels = [str(level.get("title", "")) for level in version.content.get("levels", [])]
            enrollment = enrolled.get(course.id)
            out.append(
                CatalogPublicOut(
                    id=course.id,
                    topic=version.content.get("topic", course.topic),
                    title=version.content.get("title", course.title),
                    description=version.content.get("description", ""),
                    version=version.version,
                    levels=levels,
                    certifiable=len(levels) >= MIN_LESSONS_FOR_CERTIFICATE,
                    enrolled=enrollment is not None,
                    course_id=enrollment.course_id if enrollment else None,
                )
            )
        return out

    @staticmethod
    async def enroll(db: Session, user_ref: str, catalog_id: str) -> tuple[str, bool]:
        """Inscribe al estudiante en la versión vigente. Idempotente: devuelve (course_id, creado).

        La lectura de cada lección se envía a activities (como en los cursos de blueprint); si activities falla,
        el curso queda con ``sync_status=failed`` y ``POST /levels/internal/sync/retry`` lo reenvía.
        """
        existing = CatalogRepository.get_enrollment(db, catalog_id, user_ref)
        if existing:
            return existing.course_id, False
        catalog = CatalogRepository.get(db, catalog_id)
        version = (
            CatalogRepository.get_version(db, catalog_id, catalog.published_version)
            if catalog and catalog.status == "published" and catalog.published_version
            else None
        )
        if version is None:
            raise problem(
                status.HTTP_409_CONFLICT, "catalog_not_available", "Este curso no está disponible para inscribirse"
            )
        content = version.content
        levels = []
        for index, level in enumerate(content.get("levels", []), start=1):
            seeds = [seed for seed in (_seed(q) for q in level.get("questions", [])) if seed is not None]
            levels.append(
                LevelSeedIn(
                    order_index=index,
                    title=level["title"],
                    learning_objectives=[o for o in level.get("learning_objectives", []) if str(o).strip()],
                    passing_threshold=float(level.get("passing_threshold", 70.0)),
                    questions=[shuffle_question(seed) for seed in seeds],
                )
            )
        course_id = str(uuid4())
        course = LevelsRepository.create_course(
            db,
            user_ref,
            CourseCreateIn(
                topic=content["topic"], title=content["title"], description=content.get("description", ""), levels=levels
            ),
            generation_metadata={
                "source": SOURCE_CATALOG,
                "catalog_course_id": catalog_id,
                "catalog_version": version.version,
            },
            course_id=course_id,
            commit=False,
        )
        db.flush()  # El curso existe antes que la inscripción que lo referencia.
        db.add(
            CatalogEnrollment(catalog_course_id=catalog_id, version=version.version, user_ref=user_ref, course_id=course_id)
        )
        lessons = {index: level for index, level in enumerate(content.get("levels", []), start=1)}
        ActivitiesSync.prepare(course, None, items=catalog_activities(course, lessons))
        try:
            db.commit()
        except IntegrityError:
            # Dos inscripciones simultáneas: gana la primera y esta devuelve su curso.
            db.rollback()
            existing = CatalogRepository.get_enrollment(db, catalog_id, user_ref)
            if existing is None:
                raise
            return existing.course_id, False
        CATALOG_ENROLLMENTS.inc()
        COURSES_CREATED.inc(source=SOURCE_CATALOG)
        await ActivitiesSync.push(db, course)
        return course_id, True


class CertificateReviewService:
    @staticmethod
    async def request(
        db: Session, user: AuthUser, course: Course, average: float, *, background: BackgroundTasks | None = None
    ) -> CertificateReview:
        """Abre (o reabre tras un rechazo) la revisión del certificado de un curso de catálogo y avisa al autor.
        Confirma antes de responder, para que la corrección ya la refleje; una revisión ya pendiente o aprobada
        no genera otro aviso."""
        review = CatalogRepository.review_for_course(db, course.id)
        if review and review.status in ("pending", "approved"):
            if review.status == "pending" and average != review.average_score:
                review.average_score = average
                db.commit()
            return review
        meta = course.generation_metadata if isinstance(course.generation_metadata, dict) else {}
        if review is None:
            review = CertificateReview(
                course_id=course.id,
                catalog_course_id=meta.get("catalog_course_id"),
                user_ref=user.user_ref,
                student_name=(user.username or user.email or user.user_ref)[:255],
                average_score=average,
            )
            db.add(review)
        else:  # Rechazada: el estudiante mejoró y vuelve a pedirla.
            review.status = "pending"
            review.average_score = average
            review.decided_at = None
            review.reviewer_ref = None
        review.requested_at = _now()
        db.commit()
        CERTIFICATE_REVIEWS.inc(outcome="requested")
        catalog = CatalogRepository.get(db, review.catalog_course_id) if review.catalog_course_id else None
        if catalog is not None and catalog.owner_ref != "erased":
            await deliver(review_requested(review, owner_ref=catalog.owner_ref, course_title=catalog.title), background)
        return review

    @staticmethod
    def _out(review: CertificateReview, title: str) -> CertificateReviewOut:
        return CertificateReviewOut(
            id=review.id,
            course_id=review.course_id,
            catalog_course_id=review.catalog_course_id,
            course_title=title,
            student_name=review.student_name,
            average_score=review.average_score,
            status=review.status,
            note=review.note,
            requested_at=review.requested_at,
            decided_at=review.decided_at,
            certificate_code=review.certificate_code,
        )

    @classmethod
    def list_reviews(cls, db: Session, user: AuthUser, status_filter: str | None) -> list[CertificateReviewOut]:
        _require_author(user)
        rows = CatalogRepository.list_reviews(db, None if _is_admin(user) else user.user_ref, status_filter)
        return [cls._out(review, title) for review, title in rows]

    @staticmethod
    def _reviewable(db: Session, user: AuthUser, review_id: str) -> tuple[CertificateReview, CatalogCourse]:
        _require_author(user)
        review = CatalogRepository.get_review(db, review_id)
        catalog = CatalogRepository.get(db, review.catalog_course_id) if review else None
        if not review or not catalog or (catalog.owner_ref != user.user_ref and not _is_admin(user)):
            raise problem(status.HTTP_404_NOT_FOUND, "review_not_found", "Revisión no encontrada")
        if review.status != "pending":
            raise problem(status.HTTP_409_CONFLICT, "review_already_decided", "Esta revisión ya fue resuelta")
        return review, catalog

    @classmethod
    async def approve(
        cls, db: Session, user: AuthUser, review_id: str, note: str, *, background: BackgroundTasks | None = None
    ) -> CertificateReviewOut:
        review, catalog = cls._reviewable(db, user, review_id)
        course = CatalogRepository.course(db, review.course_id)
        if course is None:
            raise problem(status.HTTP_404_NOT_FOUND, "review_not_found", "Revisión no encontrada")
        code = await issue_certificate(review.user_ref, review.student_name, course, review.average_score)
        CERTIFICATES.inc(outcome="issued" if code else "issuer_failed")
        if not code:
            raise problem(
                status.HTTP_502_BAD_GATEWAY,
                "certificate_issuer_failed",
                "No se pudo emitir el certificado; la revisión sigue pendiente. Inténtalo más tarde.",
            )
        review.status = "approved"
        review.note = note.strip()
        review.reviewer_ref = user.user_ref
        review.decided_at = _now()
        review.certificate_code = code
        LevelsRepository.get_or_create_course_completion(db, review.user_ref, course.id, certificate_code=code)
        db.commit()
        CERTIFICATE_REVIEWS.inc(outcome="approved")
        await deliver(review_decided(review, course_title=catalog.title), background)
        return cls._out(review, catalog.title)

    @classmethod
    async def reject(
        cls, db: Session, user: AuthUser, review_id: str, note: str, *, background: BackgroundTasks | None = None
    ) -> CertificateReviewOut:
        if len(note.strip()) < 5:
            raise problem(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "review_note_required",
                "Explica al estudiante qué debe mejorar (al menos 5 caracteres).",
            )
        review, catalog = cls._reviewable(db, user, review_id)
        review.status = "rejected"
        review.note = note.strip()
        review.reviewer_ref = user.user_ref
        review.decided_at = _now()
        db.commit()
        CERTIFICATE_REVIEWS.inc(outcome="rejected")
        await deliver(review_decided(review, course_title=catalog.title), background)
        return cls._out(review, catalog.title)
