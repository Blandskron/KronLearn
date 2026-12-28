"""Rachas de estudio persistentes, derivadas solo de eventos de estudio emitidos por servicios.

Reglas:
- Un día cuenta si hubo al menos un evento de estudio (``STUDY_SOURCES``) en la zona horaria del usuario.
- Días consecutivos suman 1. Si faltan días y hay protectores suficientes, se consumen y la racha sigue;
  si no, la racha vuelve a 1 y, si era de al menos ``STREAK_LOSS_NOTIFY_MIN`` días, se notifica.
- Se gana un protector cada ``STREAK_FREEZE_EVERY_DAYS`` días seguidos, hasta ``STREAK_FREEZE_MAX``.
- Un evento de un día anterior al último registrado (reintento tardío) queda como evidencia, pero no
  reescribe la racha.

El cliente no puede declarar estudio: solo elige su zona horaria.
"""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from kronlearn_shared.contracts import StudyEventResultContract
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.gamification import UserStreak
from app.repositories.progress_repository import StreakRepository
from app.schemas.gamification import StreakStatusOut
from app.services import notifier
from app.services.notifier import PendingNotification

RECENT_DAYS_IN_STATUS = 30


def utc_now() -> datetime:
    """Reloj del servicio (punto único para simular cambios de día en pruebas)."""
    return datetime.now(timezone.utc)


def parse_timezone(name: str | None) -> ZoneInfo | None:
    """Zona IANA válida o None. Rechaza nombres vacíos, demasiado largos o inexistentes."""
    if not name or len(name) > 64:
        return None
    try:
        return ZoneInfo(name.strip())
    except (ZoneInfoNotFoundError, ValueError):
        return None


@dataclass
class StudyOutcome:
    result: StudyEventResultContract
    notifications: list[PendingNotification]


class StreakService:
    @staticmethod
    def _zone(row: UserStreak | None) -> ZoneInfo:
        settings = get_settings()
        return parse_timezone(row.timezone if row else None) or ZoneInfo(settings.STREAK_DEFAULT_TIMEZONE)

    @classmethod
    def register_study(
        cls,
        db: Session,
        *,
        user_ref: str,
        source: str,
        source_ref: str | None = None,
        occurred_at: datetime | None = None,
    ) -> StudyOutcome:
        """Cuenta el día local del evento y recalcula la racha. No hace commit: lo decide el llamador."""
        settings = get_settings()
        row = StreakRepository.lock(db, user_ref, default_timezone=settings.STREAK_DEFAULT_TIMEZONE)
        instant = occurred_at or utc_now()
        study_date = instant.astimezone(cls._zone(row)).date()

        current = row.current_streak
        longest = row.longest_streak
        freezes = row.freezes_available
        last = row.last_study_date
        pending: list[PendingNotification] = []

        new_day = StreakRepository.add_study_day(db, user_ref, study_date, source=source, source_ref=source_ref)
        if new_day and (last is None or study_date > last):
            gap = (study_date - last).days if last else None
            if gap == 1:
                current += 1
            elif gap is not None and gap - 1 <= freezes:
                freezes -= gap - 1
                current += 1
            else:
                if current >= settings.STREAK_LOSS_NOTIFY_MIN:
                    pending.append(notifier.streak_lost(user_ref, previous_streak=current, lost_on=study_date))
                current = 1
            if current % settings.STREAK_FREEZE_EVERY_DAYS == 0:
                freezes = min(freezes + 1, settings.STREAK_FREEZE_MAX)
            longest = max(longest, current)
            last = study_date
            StreakRepository.save(
                db,
                user_ref,
                current_streak=current,
                longest_streak=longest,
                last_study_date=last,
                freezes_available=freezes,
            )

        return StudyOutcome(
            result=StudyEventResultContract(
                user_ref=user_ref,
                study_date=study_date,
                new_day=new_day,
                current_streak=current,
                longest_streak=longest,
            ),
            notifications=pending,
        )

    @classmethod
    def record_event(
        cls,
        db: Session,
        *,
        user_ref: str,
        source: str,
        source_ref: str | None,
        occurred_at: datetime | None,
    ) -> StudyOutcome:
        try:
            outcome = cls.register_study(
                db, user_ref=user_ref, source=source, source_ref=source_ref, occurred_at=occurred_at
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        return outcome

    @classmethod
    def status(cls, db: Session, user_ref: str, *, client_timezone: str | None = None) -> StreakStatusOut:
        """Estado visible. Si el usuario aún no fijó zona horaria y el cliente envía una válida, se adopta."""
        row = StreakRepository.get(db, user_ref)
        settings = get_settings()
        client_zone = parse_timezone(client_timezone)
        if client_zone and (row is None or row.timezone == settings.STREAK_DEFAULT_TIMEZONE):
            if client_zone.key != (row.timezone if row else None):
                row = cls._set_timezone(db, user_ref, client_zone.key)

        zone = cls._zone(row)
        today = utc_now().astimezone(zone).date()
        current, studied_today, at_risk = cls._effective(row, today)
        recent = StreakRepository.recent_study_dates(db, user_ref, limit=RECENT_DAYS_IN_STATUS)
        return StreakStatusOut(
            user_ref=user_ref,
            current_streak=current,
            longest_streak=row.longest_streak if row else 0,
            freeze_available=row.freezes_available if row else 1,
            timezone=zone.key,
            last_study_date=row.last_study_date if row else None,
            studied_today=studied_today,
            at_risk=at_risk,
            active_dates=sorted(d.isoformat() for d in recent),
        )

    @staticmethod
    def _effective(row: UserStreak | None, today: date) -> tuple[int, bool, bool]:
        """(racha vigente hoy, estudió hoy, en riesgo). Una racha rota se muestra en 0 aunque aún no se
        haya registrado el siguiente evento que la reinicia."""
        if row is None or row.last_study_date is None or row.current_streak == 0:
            return 0, False, False
        gap = (today - row.last_study_date).days
        if gap <= 0:
            return row.current_streak, True, False
        if gap - 1 <= row.freezes_available:
            return row.current_streak, False, True
        return 0, False, False

    @classmethod
    def update_timezone(cls, db: Session, user_ref: str, timezone_name: str) -> StreakStatusOut:
        zone = parse_timezone(timezone_name)
        if zone is None:
            raise ValueError("Zona horaria IANA no válida")
        cls._set_timezone(db, user_ref, zone.key)
        return cls.status(db, user_ref)

    @staticmethod
    def _set_timezone(db: Session, user_ref: str, zone_key: str) -> UserStreak:
        try:
            row = StreakRepository.lock(db, user_ref, default_timezone=zone_key)
            StreakRepository.set_timezone(db, user_ref, zone_key)
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(row)
        return row
