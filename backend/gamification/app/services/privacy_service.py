"""Derechos del usuario sobre sus datos de gamificación: preferencias, exportación y supresión."""

import logging
from datetime import datetime, timezone

from kronlearn_shared.contracts import (
    GamificationErasureResultContract,
    GamificationExportContract,
    GamificationPreferencesContract,
    HiddenLeaderboardHandlesContract,
)
from kronlearn_shared.security import pseudonymize_ref
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.repositories.points_repository import PointsRepository
from app.repositories.privacy_repository import PrivacyRepository
from app.repositories.progress_repository import StreakRepository
from app.services.points_service import _RankingCache

logger = logging.getLogger(__name__)


class PrivacyService:
    @staticmethod
    def preferences(db: Session, user_ref: str) -> GamificationPreferencesContract:
        row = PointsRepository.get_user_points(db, user_ref)
        return GamificationPreferencesContract(show_in_leaderboard=not (row and row.hidden_from_leaderboard))

    @staticmethod
    def update_preferences(
        db: Session, user_ref: str, prefs: GamificationPreferencesContract
    ) -> GamificationPreferencesContract:
        try:
            PointsRepository.lock_balance(db, user_ref)  # garantiza la fila aunque aún no tenga XP
            PointsRepository.set_hidden(db, user_ref, not prefs.show_in_leaderboard)
            db.commit()
        except Exception:
            db.rollback()
            raise
        _RankingCache.clear()
        return prefs

    @staticmethod
    def export(db: Session, user_ref: str) -> GamificationExportContract:
        streak = StreakRepository.get(db, user_ref)
        return GamificationExportContract(
            user_ref=user_ref,
            exported_at=datetime.now(timezone.utc),
            total_points=(row.total_points if (row := PointsRepository.get_user_points(db, user_ref)) else 0),
            preferences=PrivacyService.preferences(db, user_ref),
            transactions=[
                {
                    "id": t.id,
                    "delta_requested": t.delta_requested,
                    "delta_applied": t.delta_applied,
                    "balance_after": t.balance_after,
                    "source": t.source,
                    "source_ref": t.source_ref,
                    "reason": t.reason,
                    "issuer_service": t.issuer_service,
                    "created_at": t.created_at.isoformat(),
                }
                for t in PrivacyRepository.transactions(db, user_ref)
            ],
            badges=[
                {"badge_code": b.badge_code, "awarded_at": b.awarded_at.isoformat()}
                for b in PrivacyRepository.badges(db, user_ref)
            ],
            streak=(
                {
                    "current_streak": streak.current_streak,
                    "longest_streak": streak.longest_streak,
                    "last_study_date": streak.last_study_date.isoformat() if streak.last_study_date else None,
                    "freezes_available": streak.freezes_available,
                    "timezone": streak.timezone,
                }
                if streak
                else None
            ),
            study_days=PrivacyRepository.study_days(db, user_ref),
            award_rejections=[
                {
                    "issuer_service": r.issuer_service,
                    "source": r.source,
                    "points": r.points,
                    "reason": r.reason,
                    "created_at": r.created_at.isoformat(),
                }
                for r in PrivacyRepository.rejections(db, user_ref)
            ],
        )

    @staticmethod
    def erase(db: Session, user_ref: str) -> GamificationErasureResultContract:
        try:
            deleted, redacted = PrivacyRepository.erase(db, user_ref)
            db.commit()
        except Exception:
            db.rollback()
            raise
        _RankingCache.clear()
        logger.info("Supresión DSAR en gamificación: %s filas, %d actor_ref anonimizados", sum(deleted.values()), redacted)
        return GamificationErasureResultContract(user_ref=user_ref, deleted=deleted, actor_refs_redacted=redacted)

    @staticmethod
    def hidden_handles(db: Session) -> HiddenLeaderboardHandlesContract:
        salt = get_settings().PII_PSEUDONYM_SALT or None
        return HiddenLeaderboardHandlesContract(
            handles=[pseudonymize_ref(ref, salt=salt) for ref in PrivacyRepository.hidden_user_refs(db)]
        )
