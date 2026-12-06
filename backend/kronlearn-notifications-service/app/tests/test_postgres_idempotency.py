"""Idempotencia concurrente contra PostgreSQL real.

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

WORKERS = 30


@pytest.fixture
def pg_session_factory(app_and_engine):
    from app.core.database import Base

    engine = create_engine(POSTGRES_URL, pool_size=WORKERS, max_overflow=0, pool_pre_ping=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, future=True)
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_same_key_creates_exactly_one_notification(pg_session_factory):
    from kronlearn_shared.contracts import NotificationSendContract

    from app.models.notification import Notification
    from app.services.notification_service import NotificationService

    data = NotificationSendContract(
        user_ref="race", type="badge_awarded", payload={"message": "¡Nuevo rango!"}, idempotency_key="badge:B2"
    )

    def _one(_):
        with pg_session_factory() as db:
            notification, created = NotificationService(db).send(data, issuer="gamification")
            return notification.id, created

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(_one, range(WORKERS)))

    assert sum(1 for _, created in results if created) == 1
    assert len({notif_id for notif_id, _ in results}) == 1
    with pg_session_factory() as db:
        assert db.execute(select(func.count()).select_from(Notification)).scalar_one() == 1


def test_user_ref_index_is_used_for_the_inbox(pg_session_factory):
    from sqlalchemy import text

    with pg_session_factory() as db:
        db.execute(text("SET enable_seqscan = off"))
        plan = "\n".join(
            row[0]
            for row in db.execute(
                text(
                    "EXPLAIN SELECT * FROM notifications WHERE user_ref = 'u1' AND is_read = false "
                    "ORDER BY created_at DESC LIMIT 20"
                )
            )
        )
    assert "ix_notifications_user_read_created" in plan
