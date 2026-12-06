"""Lógica de negocio unificada para Actividades, Progreso, Logros y Glosario."""

import asyncio
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from kronlearn_shared.contracts import ActivityBatchSyncIn, GlossaryBatchSyncIn, LearningProgressSummaryContract
from kronlearn_shared.security import AuthUser
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.repositories.activity_repo import ActivityRepository, FlashcardRepository, GlossaryRepository
from app.schemas.activity import (
    AchievementItemOut,
    AchievementsOut,
    ActivityBatchSyncOut,
    ActivityCreate,
    ActivityOut,
    ActivityWithProgressOut,
    CertificateIssueOut,
    CompetenciaTreeOut,
    FlashcardOut,
    GlossaryBatchSyncOut,
    GlossaryTermCreate,
    GlossaryWordOut,
    ProgressIn,
    ProgressOut,
    ProgressSummaryOut,
)
from app.services.clients import ServiceClients

# Rangos e insignias pertenecen a gamification-service (ver kronlearn_shared.contracts.gamification).
TIER_UNAVAILABLE = "No disponible"
COMPLETED_RATIO = 100.0


@dataclass
class ProgressSubmission:
    progress: Any
    completed_now: bool


class ActivityService:
    @staticmethod
    def create_activity(db: Session, data: ActivityCreate):
        return ActivityRepository.create(db, data)

    @staticmethod
    def sync_activities_batch(db: Session, payload: ActivityBatchSyncIn) -> ActivityBatchSyncOut:
        rows = ActivityRepository.upsert_batch(db, payload)
        items = [ActivityOut.model_validate(r) for r in rows]
        return ActivityBatchSyncOut(synced_count=len(items), items=items)

    @staticmethod
    def list_activities_with_progress(
        db: Session,
        user_ref: str,
        *,
        course_id: str | None = None,
        level_id: str | None = None,
        topic: str | None = None,
        kind: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ActivityWithProgressOut]:
        activities = ActivityRepository.list_filtered(
            db,
            course_id=course_id,
            level_id=level_id,
            topic=topic,
            kind=kind,
            limit=limit,
            offset=offset,
        )
        act_ids = [a.id for a in activities]
        prog_rows = ActivityRepository.list_user_progress(db, user_ref, activity_ids=act_ids, limit=len(act_ids) or 1)
        prog_by_act = {p.activity_id: ProgressOut.model_validate(p) for p in prog_rows}
        output: list[ActivityWithProgressOut] = []
        for act in activities:
            base = ActivityOut.model_validate(act)
            output.append(
                ActivityWithProgressOut(
                    **base.model_dump(by_alias=False),
                    my_progress=prog_by_act.get(act.id),
                )
            )
        return output

    @staticmethod
    def get_activity_or_404(db: Session, activity_id: str):
        activity = ActivityRepository.get_by_id(db, activity_id)
        if not activity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Actividad no encontrada")
        return activity

    @staticmethod
    def get_activity_progress(db: Session, user_ref: str, activity_id: str):
        ActivityService.get_activity_or_404(db, activity_id)
        return ActivityRepository.get_progress(db, user_ref, activity_id)

    @staticmethod
    def list_my_progress(db: Session, user_ref: str, *, limit: int = 100, offset: int = 0):
        return ActivityRepository.list_user_progress(db, user_ref, limit=limit, offset=offset)

    @staticmethod
    def submit_progress(db: Session, user_ref: str, activity_id: str, payload: ProgressIn) -> ProgressSubmission:
        """Guarda el progreso e indica si esta entrega completó la actividad por primera vez."""
        ActivityService.get_activity_or_404(db, activity_id)
        previous = ActivityRepository.get_progress(db, user_ref, activity_id)
        was_completed = previous is not None and previous.progress_ratio >= COMPLETED_RATIO
        row = ActivityRepository.upsert_progress(
            db=db,
            user_ref=user_ref,
            activity_id=activity_id,
            progress_ratio=payload.progress_ratio,
            artifacts=payload.artifacts,
            notes=payload.notes,
        )
        return ProgressSubmission(progress=row, completed_now=not was_completed and row.progress_ratio >= COMPLETED_RATIO)

    @classmethod
    async def get_progress_summary(cls, db: Session, user: AuthUser) -> ProgressSummaryOut:
        token = user.raw_token or ""
        profile_res, points_res, levels_res = await asyncio.gather(
            ServiceClients.get_profile(token),
            ServiceClients.get_points_balance(token),
            ServiceClients.get_learning_summary(token),
        )
        degraded: list[str] = []
        if profile_res.degraded:
            degraded.append("profile")
        if points_res.degraded:
            degraded.append("gamification")
        if levels_res.degraded:
            degraded.append("levels")

        profile = profile_res.data
        balance = points_res.data or {}
        points = int(balance.get("total_points", 0) or 0)
        tier_name = (balance.get("tier") or {}).get("name") or TIER_UNAVAILABLE
        try:
            learning = LearningProgressSummaryContract.model_validate({"user_ref": user.user_ref, **levels_res.data})
        except ValidationError:
            learning = LearningProgressSummaryContract(user_ref=user.user_ref)
            if "levels" not in degraded:
                degraded.append("levels")

        user_progress_rows = ActivityRepository.list_user_progress(db, user.user_ref, limit=500)
        activities_completed = sum(1 for p in user_progress_rows if p.progress_ratio >= 100.0)
        activities_in_progress = sum(1 for p in user_progress_rows if 0.0 < p.progress_ratio < 100.0)
        avg_activity_progress = (
            round(sum(p.progress_ratio for p in user_progress_rows) / len(user_progress_rows), 2)
            if user_progress_rows
            else 0.0
        )

        return ProgressSummaryOut(
            user_ref=user.user_ref,
            learning_topic=profile.get("target_topic"),
            points=points,
            courses_completed=learning.courses_completed,
            levels_completed=learning.levels_passed,
            activities_completed=activities_completed,
            activities_in_progress=activities_in_progress,
            average_activity_progress=avg_activity_progress,
            tier_name=tier_name,
            degraded_services=degraded,
        )

    @classmethod
    async def get_achievements(cls, user: AuthUser) -> AchievementsOut:
        """Logros de rango leídos de gamification-service; aquí solo se cruzan con los certificados."""
        token = user.raw_token or ""
        badges_res, certs_res = await asyncio.gather(
            ServiceClients.get_badges(token),
            ServiceClients.get_user_certificates(token),
        )
        degraded: list[str] = []
        if badges_res.degraded:
            degraded.append("gamification")
        if certs_res.degraded:
            degraded.append("certificates")

        badges = badges_res.data or {}
        valid_certs = [
            c for c in (certs_res.data or []) if isinstance(c, dict) and c.get("valid", True) and c.get("certificate_code")
        ]
        items: list[AchievementItemOut] = []
        for badge in badges.get("items") or []:
            title = str(badge.get("title", ""))
            matched_cert = next(
                (
                    c
                    for c in valid_certs
                    if title.lower() in str(c.get("course_name", "")).lower()
                    or title.lower() in str(c.get("discipline", "")).lower()
                ),
                None,
            )
            unlocked = bool(badge.get("unlocked"))
            items.append(
                AchievementItemOut(
                    level=int(badge.get("level", 0)),
                    title=title,
                    required_points=int(badge.get("required_points", 0)),
                    unlocked=unlocked,
                    badge_code=badge.get("code") if unlocked else None,
                    certificate_issued=matched_cert is not None,
                    certificate_code=matched_cert.get("certificate_code") if matched_cert else None,
                )
            )
        return AchievementsOut(
            points=int(badges.get("total_points", 0) or 0), achievements=items, degraded_services=degraded
        )

    @classmethod
    async def issue_achievement_certificate(cls, user: AuthUser, level: int) -> CertificateIssueOut:
        """Confirma una insignia de rango ya otorgada por gamificación (no emite certificados académicos)."""
        if level < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nivel de logro inválido")

        badges_res = await ServiceClients.get_badges(user.raw_token or "")
        if badges_res.degraded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No se pudo verificar tus insignias en gamification-service",
            )
        badges = badges_res.data or {}
        badge = next((b for b in badges.get("items") or [] if b.get("level") == level), None)
        if badge is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nivel de logro inválido")
        if not badge.get("unlocked"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Requiere {badge.get('required_points')} puntos para desbloquear esta insignia "
                    f"(actual: {badges.get('total_points', 0)})."
                ),
            )
        return CertificateIssueOut(
            success=True,
            message=(
                f"Insignia '{badge.get('title')}' desbloqueada. Los certificados académicos PDF se emiten "
                "al completar mínimo 10 lecciones de 10 preguntas con aprobación de rúbrica."
            ),
            badge_code=badge.get("code"),
            certificate_code=None,
        )


class GlossaryService:
    @staticmethod
    def add_term(db: Session, data: GlossaryTermCreate) -> GlossaryWordOut:
        row = GlossaryRepository.upsert_term(db, data)
        return GlossaryWordOut(id=row.id, competencia=row.topic, palabra=row.term, significado=row.definition)

    @staticmethod
    def sync_terms_batch(db: Session, payload: GlossaryBatchSyncIn) -> GlossaryBatchSyncOut:
        rows = GlossaryRepository.upsert_batch(db, payload)
        words = [
            GlossaryWordOut(id=r.id, competencia=r.topic, palabra=r.term, significado=r.definition)
            for r in rows
        ]
        return GlossaryBatchSyncOut(synced_count=len(words), topic=payload.topic.strip(), terms=words)

    @staticmethod
    def get_tree(
        db: Session,
        *,
        search: str | None = None,
        course_id: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[CompetenciaTreeOut]:
        GlossaryRepository.ensure_default_seeded(db)
        terms = GlossaryRepository.get_all(db, search=search, course_id=course_id, limit=limit, offset=offset)
        grouped: dict[str, list[GlossaryWordOut]] = defaultdict(list)
        for t in terms:
            grouped[t.topic].append(
                GlossaryWordOut(id=t.id, competencia=t.topic, palabra=t.term, significado=t.definition)
            )
        return [CompetenciaTreeOut(competencia=k, palabras=v) for k, v in grouped.items()]

    @staticmethod
    def get_by_topic(db: Session, topic: str) -> CompetenciaTreeOut:
        GlossaryRepository.ensure_default_seeded(db)
        terms = GlossaryRepository.get_by_topic(db, topic)
        if not terms:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Sin términos para '{topic}'")
        return CompetenciaTreeOut(
            competencia=terms[0].topic,
            palabras=[
                GlossaryWordOut(id=t.id, competencia=t.topic, palabra=t.term, significado=t.definition)
                for t in terms
            ],
        )

    @staticmethod
    def list_flashcards(
        db: Session,
        user_ref: str,
        *,
        due_only: bool = False,
        topic: str | None = None,
        limit: int = 100,
    ) -> list[FlashcardOut]:
        GlossaryRepository.ensure_default_seeded(db)
        terms = GlossaryRepository.get_by_topic(db, topic) if topic else GlossaryRepository.get_all(db, limit=limit)
        progress_map = FlashcardRepository.list_progress_map(db, user_ref)
        now = datetime.now(timezone.utc)

        cards: list[FlashcardOut] = []
        for t in terms:
            prog = progress_map.get(t.id)
            next_rev = prog.next_review_at if prog else now
            if next_rev.tzinfo is None:
                next_rev = next_rev.replace(tzinfo=timezone.utc)
            is_due = prog is None or next_rev <= now
            if due_only and not is_due:
                continue
            cards.append(
                FlashcardOut(
                    term_id=t.id,
                    topic=t.topic,
                    term=t.term,
                    definition=t.definition,
                    repetitions=prog.repetitions if prog else 0,
                    interval_days=prog.interval_days if prog else 0,
                    ease_factor=prog.ease_factor if prog else 2.5,
                    next_review_at=next_rev,
                    is_due=is_due,
                )
            )
        cards.sort(key=lambda c: (not c.is_due, c.next_review_at))
        return cards[:limit]

    @staticmethod
    def review_flashcard(db: Session, user_ref: str, term_id: str, quality: int) -> FlashcardOut:
        term = GlossaryRepository.get_term_by_id(db, term_id)
        if not term:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Término de glosario no encontrado")
        prog = FlashcardRepository.record_sm2_review(db, user_ref, term_id, quality)
        next_rev = prog.next_review_at
        if next_rev.tzinfo is None:
            next_rev = next_rev.replace(tzinfo=timezone.utc)
        return FlashcardOut(
            term_id=term.id,
            topic=term.topic,
            term=term.term,
            definition=term.definition,
            repetitions=prog.repetitions,
            interval_days=prog.interval_days,
            ease_factor=prog.ease_factor,
            next_review_at=next_rev,
            is_due=next_rev <= datetime.now(timezone.utc),
        )
