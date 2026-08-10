"""Persistence tests — SQLite stand-in, no Postgres/Docker required."""

import json

from backend.db import database
from backend.db.models import Order, Plan


def test_db_roundtrip_with_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    assert database.init_db() is True
    assert database.db_available()

    session = database.session()
    try:
        session.add(Plan(diet="vegan", days=2, model="test-model", meals='[{"meal": "x"}]'))
        session.add(Order(order_id="ord-123", status="confirmed", ingredients='["tofu"]'))
        session.commit()

        plans = session.query(Plan).all()
        orders = session.query(Order).all()
        assert len(plans) == 1 and plans[0].diet == "vegan"
        assert plans[0].meals == '[{"meal": "x"}]'
        assert len(orders) == 1 and orders[0].order_id == "ord-123"
        assert json.loads(orders[0].ingredients) == ["tofu"]
    finally:
        session.close()


def test_db_unavailable_when_no_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    assert database.init_db() is False
    assert not database.db_available()
