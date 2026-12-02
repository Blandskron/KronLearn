"""Lógica de negocio unificada para Actividades, Progreso, Logros y Glosario."""

import asyncio
from collections import defaultdict

from fastapi import HTTPException, status
from kronlearn_shared.security import AuthUser
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.activity_repo import ActivityRepository, GlossaryRepository
from app.schemas.activity import (
    AchievementItemOut,
    AchievementsOut,
    ActivityCreate,
    CertificateIssueOut,
    CompetenciaTreeOut,
    GlossaryTermCreate,
    GlossaryWordOut,
    ProgressIn,
    ProgressSummaryOut,
)
from app.services.clients import ServiceClients

MASTERY_TIERS = ["Explorador", "Practicante", "Especialista", "Estratega", "Maestro"]


class ActivityService:
    @staticmethod
    def create_activity(db: Session, data: ActivityCreate):
        return ActivityRepository.create(db, data)

    @staticmethod
    def get_activity_or_404(db: Session, activity_id: str):
        activity = ActivityRepository.get_by_id(db, activity_id)
        if not activity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Actividad no encontrada")
        return activity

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
    async def get_progress_summary(cls, user: AuthUser) -> ProgressSummaryOut:
        token = user.raw_token or ""
        profile, points, levels = await asyncio.gather(
            ServiceClients.get_profile(token),
            ServiceClients.get_points(token),
            ServiceClients.get_levels(token),
        )
        completed = 0
        for item in levels:
            if isinstance(item, dict) and isinstance(item.get("levels"), list):
                completed += sum(1 for lvl in item["levels"] if lvl.get("status") == "completed")
            elif isinstance(item, dict) and item.get("status") == "completed":
                completed += 1
        _, tier_name = cls._tier_for_points(points)
        return ProgressSummaryOut(
            user_ref=user.user_ref,
            learning_topic=profile.get("target_topic"),
            points=points,
            modules_completed=completed,
            tier_name=tier_name,
        )

    @classmethod
    async def get_achievements(cls, user: AuthUser) -> AchievementsOut:
        settings = get_settings()
        token = user.raw_token or ""
        points, certs = await asyncio.gather(
            ServiceClients.get_points(token),
            ServiceClients.get_user_certificates(token),
        )
        cert_by_course = {c.get("course_name"): c.get("certificate_code") for c in certs}
        items: list[AchievementItemOut] = []
        for idx, tier_name in enumerate(MASTERY_TIERS, start=1):
            req_points = idx * settings.POINTS_PER_TIER
            course_label = f"Nivel {idx} - {tier_name}"
            code = cert_by_course.get(course_label)
            items.append(
                AchievementItemOut(
                    level=idx,
                    title=tier_name,
                    required_points=req_points,
                    unlocked=points >= req_points,
                    certificate_issued=code is not None,
                    certificate_code=code,
                )
            )
        return AchievementsOut(points=points, achievements=items)

    @classmethod
    async def issue_achievement_certificate(cls, user: AuthUser, level: int) -> CertificateIssueOut:
        settings = get_settings()
        if level < 1 or level > len(MASTERY_TIERS):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nivel de logro inválido")

        token = user.raw_token or ""
        profile, points, certs = await asyncio.gather(
            ServiceClients.get_profile(token),
            ServiceClients.get_points(token),
            ServiceClients.get_user_certificates(token),
        )
        required = level * settings.POINTS_PER_TIER
        if points < required:
            return CertificateIssueOut(
                success=False,
                message=f"Requiere {required} puntos para desbloquear este certificado (actual: {points}).",
            )

        tier_name = MASTERY_TIERS[level - 1]
        course_label = f"Nivel {level} - {tier_name}"
        existing_code = next(
            (c.get("certificate_code") for c in certs if c.get("course_name") == course_label and c.get("certificate_code")),
            None,
        )
        if existing_code:
            return CertificateIssueOut(
                success=True,
                message="Certificado ya emitido anteriormente.",
                certificate_code=existing_code,
            )

        student_name = profile.get("full_name") or user.username or user.email or user.user_ref
        issued = await ServiceClients.issue_certificate(
            token,
            {
                "student_name": student_name,
                "course_name": course_label,
                "topic": profile.get("target_topic") or "Aprendizaje Adaptativo",
            },
        )
        code = issued.get("certificate_code")
        if not code:
            return CertificateIssueOut(success=False, message="No se pudo emitir el certificado en este momento.")
        return CertificateIssueOut(success=True, message="Certificado emitido correctamente.", certificate_code=code)


class GlossaryService:
    @staticmethod
    def add_term(db: Session, data: GlossaryTermCreate) -> GlossaryWordOut:
        row = GlossaryRepository.create_term(db, data)
        return GlossaryWordOut(competencia=row.topic, palabra=row.term, significado=row.definition)

    @staticmethod
    def get_tree(db: Session) -> list[CompetenciaTreeOut]:
        terms = GlossaryRepository.get_all(db)
        grouped: dict[str, list[GlossaryWordOut]] = defaultdict(list)
        for t in terms:
            grouped[t.topic].append(GlossaryWordOut(competencia=t.topic, palabra=t.term, significado=t.definition))
        return [CompetenciaTreeOut(competencia=k, palabras=v) for k, v in grouped.items()]

    @staticmethod
    def get_by_topic(db: Session, topic: str) -> CompetenciaTreeOut:
        terms = GlossaryRepository.get_by_topic(db, topic)
        if not terms:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Sin términos para '{topic}'")
        return CompetenciaTreeOut(
            competencia=terms[0].topic,
            palabras=[GlossaryWordOut(competencia=t.topic, palabra=t.term, significado=t.definition) for t in terms],
        )
