"""Concurrencia real contra PostgreSQL: idempotencia, saldo, insignias y rachas bajo carrera.

Se ejecuta solo si KRONLEARN_TEST_POSTGRES_URL apunta a una base de datos desechable, por ejemplo:
    KRONLEARN_TEST_POSTGRES_URL=postgresql+psycopg://postgres:postgres@localhost:5432/kl_test
"""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

POSTGRES_URL = os.getenv("KRONLEARN_TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(not POSTGRES_URL, reason="KRONLEARN_TEST_POSTGRES_URL no configurada")

WORKERS = 50


@pytest.fixture
def pg_session_factory(app_and_engine):
    from app.models.gamification import Base

    engine = create_engine(POSTGRES_URL, pool_size=WORKERS, max_overflow=0, pool_pre_ping=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, future=True)
    Base.metadata.drop_all(engine)
    engine.dispose()


def _run_parallel(session_factory, calls):
    from app.services.points_service import PointsService

    def _one(kwargs):
        with session_factory() as db:
            return PointsService.award(db, issuer_service="levels", source="level_passed", **kwargs).result

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(_one, calls))


def test_same_idempotency_key_applies_exactly_once(pg_session_factory):
    from app.models.gamification import PointsTransaction, UserPoints

    results = _run_parallel(
        pg_session_factory,
        [{"user_ref": "race", "points": 50, "idempotency_key": "level-pass:l1"} for _ in range(WORKERS)],
    )

    assert sum(1 for r in results if not r.duplicate) == 1
    assert sum(1 for r in results if r.duplicate) == WORKERS - 1
    with pg_session_factory() as db:
        assert db.execute(select(func.count()).select_from(PointsTransaction)).scalar_one() == 1
        assert db.get(UserPoints, "race").total_points == 50


def test_concurrent_distinct_awards_never_lose_updates(pg_session_factory):
    from app.models.gamification import PointsTransaction, UserPoints

    calls = [{"user_ref": "busy", "points": 10, "idempotency_key": f"k{i}"} for i in range(WORKERS)]
    calls += [{"user_ref": "busy", "points": -3, "idempotency_key": f"p{i}"} for i in range(WORKERS)]
    _run_parallel(pg_session_factory, calls)

    with pg_session_factory() as db:
        balance = db.get(UserPoints, "busy").total_points
        ledger_sum = db.execute(
            select(func.sum(PointsTransaction.delta_applied)).where(PointsTransaction.user_ref == "busy")
        ).scalar_one()
        count = db.execute(select(func.count()).select_from(PointsTransaction)).scalar_one()
    assert count == 2 * WORKERS
    assert ledger_sum == balance
    assert balance >= 0


def test_concurrent_threshold_crossings_grant_one_badge_and_one_notification(pg_session_factory):
    from app.models.gamification import UserBadge
    from app.services.points_service import PointsService

    def _one(i):
        with pg_session_factory() as db:
            return PointsService.award(
                db, user_ref="climber", points=200, source="other", issuer_service="levels", idempotency_key=f"c{i}"
            )

    # 50 × 200 = 10.000 puntos: cruza Practicante (5000) y Especialista (10.000) en plena carrera.
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        outcomes = list(pool.map(_one, range(WORKERS)))

    notified = [n.payload["tier_name"] for o in outcomes for n in o.notifications if n.type == "badge_awarded"]
    assert sorted(notified) == ["Especialista", "Practicante"]
    with pg_session_factory() as db:
        codes = sorted(db.execute(select(UserBadge.badge_code).where(UserBadge.user_ref == "climber")).scalars())
    assert codes == ["BADGE-TIER-2-PRACTICANTE", "BADGE-TIER-3-ESPECIALISTA"]


def test_concurrent_study_events_same_day_count_once(pg_session_factory):
    from app.models.gamification import UserStreak, UserStudyDay
    from app.services.streak_service import StreakService

    def _one(i):
        with pg_session_factory() as db:
            return StreakService.record_event(
                db, user_ref="studious", source="activity_completed", source_ref=f"a{i}", occurred_at=None
            ).result

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(_one, range(WORKERS)))

    assert sum(1 for r in results if r.new_day) == 1
    with pg_session_factory() as db:
        assert db.execute(select(func.count()).select_from(UserStudyDay)).scalar_one() == 1
        assert db.get(UserStreak, "studious").current_streak == 1


def test_daily_cap_holds_under_concurrency(pg_session_factory):
    """El tope se comprueba con el saldo bloqueado: la carrera no permite superarlo."""
    from app.models.gamification import PointsAwardRejection, UserPoints
    from app.services.points_service import DailyCapExceeded, PointsService

    def _one(i):
        with pg_session_factory() as db:
            try:
                PointsService.award(
                    db, user_ref="capped", points=100, source="level_passed", issuer_service="levels",
                    idempotency_key=f"cap{i}", daily_cap=2000,
                )
                return "ok"
            except DailyCapExceeded:
                return "capped"

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(_one, range(WORKERS)))

    assert results.count("ok") == 20 and results.count("capped") == WORKERS - 20
    with pg_session_factory() as db:
        assert db.get(UserPoints, "capped").total_points == 2000
        assert db.execute(select(func.count()).select_from(PointsAwardRejection)).scalar_one() == WORKERS - 20
