"""Lógica de negocio unificada para Actividades, Progreso, Logros y Glosario."""

import asyncio
from collections import defaultdict
from datetime import datetime, timezone

from fastapi import HTTPException, status
from kronlearn_shared.contracts import ActivityBatchSyncIn, GlossaryBatchSyncIn
from kronlearn_shared.security import AuthUser
from sqlalchemy.orm import Session

from app.core.config import get_settings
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

MASTERY_TIERS = ["Explorador", "Practicante", "Especialista", "Estratega", "Maestro"]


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
    def submit_progress(db: Session, user_ref: str, activity_id: str, payload: ProgressIn):
        ActivityService.get_activity_or_404(db, activity_id)
        return ActivityRepository.upsert_progress(
            db=db,
            user_ref=user_ref,
            activity_id=activity_id,
            progress_ratio=payload.progress_ratio,
            artifacts=payload.artifacts,
            notes=payload.notes,
        )

    @staticmethod
    def _tier_for_points(points: int) -> tuple[int, str]:
        settings = get_settings()
        tier_idx = min(points // settings.POINTS_PER_TIER, len(MASTERY_TIERS) - 1)
        return tier_idx + 1, MASTERY_TIERS[tier_idx]

    @classmethod
    async def get_progress_summary(cls, db: Session, user: AuthUser) -> ProgressSummaryOut:
        token = user.raw_token or ""
        profile_res, points_res, levels_res = await asyncio.gather(
            ServiceClients.get_profile(token),
            ServiceClients.get_points(token),
            ServiceClients.get_levels(token),
        )
        degraded: list[str] = []
        if profile_res.degraded:
            degraded.append("profile")
        if points_res.degraded:
            degraded.append("gamification")
        if levels_res.degraded:
            degraded.append("levels")

        profile = profile_res.data
        points = points_res.data
        levels = levels_res.data

        completed = 0
        for item in levels:
            if isinstance(item, dict) and isinstance(item.get("levels"), list):
                completed += sum(1 for lvl in item["levels"] if lvl.get("status") == "completed")
            elif isinstance(item, dict) and item.get("status") == "completed":
                completed += 1

        user_progress_rows = ActivityRepository.list_user_progress(db, user.user_ref, limit=500)
        activities_completed = sum(1 for p in user_progress_rows if p.progress_ratio >= 100.0)
        activities_in_progress = sum(1 for p in user_progress_rows if 0.0 < p.progress_ratio < 100.0)
        avg_activity_progress = (
            round(sum(p.progress_ratio for p in user_progress_rows) / len(user_progress_rows), 2)
            if user_progress_rows
            else 0.0
        )

        _, tier_name = cls._tier_for_points(points)
        return ProgressSummaryOut(
            user_ref=user.user_ref,
            learning_topic=profile.get("target_topic"),
            points=points,
            modules_completed=completed,
            levels_completed=completed,
            activities_completed=activities_completed,
            activities_in_progress=activities_in_progress,
            average_activity_progress=avg_activity_progress,
            tier_name=tier_name,
            degraded_services=degraded,
        )

    @classmethod
    async def get_achievements(cls, user: AuthUser) -> AchievementsOut:
        settings = get_settings()
        token = user.raw_token or ""
        points_res, certs_res = await asyncio.gather(
            ServiceClients.get_points(token),
            ServiceClients.get_user_certificates(token),
        )
        degraded: list[str] = []
        if points_res.degraded:
            degraded.append("gamification")
        if certs_res.degraded:
            degraded.append("certificates")

        points = points_res.data
        valid_certs = [
            c for c in (certs_res.data or []) if isinstance(c, dict) and c.get("valid", True) and c.get("certificate_code")
        ]
        items: list[AchievementItemOut] = []
        for idx, tier_name in enumerate(MASTERY_TIERS, start=1):
            req_points = idx * settings.POINTS_PER_TIER
            unlocked = points >= req_points
            matched_cert = next(
                (
                    c
                    for c in valid_certs
                    if tier_name.lower() in str(c.get("course_name", "")).lower()
                    or tier_name.lower() in str(c.get("discipline", "")).lower()
                ),
                None,
            )
            items.append(
                AchievementItemOut(
                    level=idx,
                    title=tier_name,
                    required_points=req_points,
                    unlocked=unlocked,
                    badge_code=f"BADGE-TIER-{idx}-{tier_name.upper()}" if unlocked else None,
                    certificate_issued=matched_cert is not None,
                    certificate_code=matched_cert.get("certificate_code") if matched_cert else None,
                )
            )
        return AchievementsOut(points=points, achievements=items, degraded_services=degraded)

    @classmethod
    async def issue_achievement_certificate(cls, user: AuthUser, level: int) -> CertificateIssueOut:
        """Reclama insignia de hito por puntaje (los certificados académicos requieren 10x10 + rúbrica en levels)."""
        settings = get_settings()
        if level < 1 or level > len(MASTERY_TIERS):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nivel de logro inválido")

        token = user.raw_token or ""
        points_res = await ServiceClients.get_points(token)
        if points_res.degraded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No se pudo verificar tu puntaje actual en gamification-service",
            )

        points = points_res.data
        required = level * settings.POINTS_PER_TIER
        if points < required:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Requiere {required} puntos para desbloquear esta insignia (actual: {points}).",
            )

        tier_name = MASTERY_TIERS[level - 1]
        badge_code = f"BADGE-TIER-{level}-{tier_name.upper()}"
        return CertificateIssueOut(
            success=True,
            message=(
                f"Insignia '{tier_name}' desbloqueada. Los certificados académicos PDF se emiten "
                "al completar mínimo 10 lecciones de 10 preguntas con aprobación de rúbrica."
            ),
            badge_code=badge_code,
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
