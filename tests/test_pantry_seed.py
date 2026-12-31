"""Pantry seeding tests. SQLite always runs; PostgreSQL needs TEST_DATABASE_URL."""

import json
import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.db import database
from backend.db.models import Base, PantryItem
from backend.db.seed import PANTRY_FILE, seed_pantry


@pytest.fixture(params=["sqlite", "postgresql"])
def session(request, tmp_path):
    if request.param == "sqlite":
        url = f"sqlite:///{tmp_path}/seed.db"
    else:
        url = os.getenv("TEST_DATABASE_URL")
        if not url:
            pytest.skip("TEST_DATABASE_URL is not set")
    engine = create_engine(url)
    # PostgreSQL keeps data between tests, so start with empty tables.
    if request.param == "postgresql":
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = Session(engine)
    yield session
    session.close()
    if request.param == "postgresql":
        Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def app_db(monkeypatch, tmp_path):
    """Point the app at a SQLite file, then switch the database off again."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/app.db")
    yield
    monkeypatch.setenv("DATABASE_URL", "")
    database.init_db()


def quantities(session) -> dict:
    return {item.name: item.quantity for item in session.query(PantryItem).all()}


def write_pantry(tmp_path, data):
    path = tmp_path / "pantry.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def real_pantry() -> dict:
    with open(PANTRY_FILE, encoding="utf-8") as f:
        return json.load(f)


def test_copies_all_items(session):
    expected = real_pantry()

    assert seed_pantry(session) == len(expected)
    assert quantities(session) == expected


def test_seeding_again_keeps_changed_quantities(session):
    seed_pantry(session)
    session.query(PantryItem).filter_by(name="eggs").update({"quantity": 3})
    session.query(PantryItem).filter_by(name="milk").update({"quantity": 0})
    session.commit()

    assert seed_pantry(session) == 0
    assert quantities(session)["eggs"] == 3
    assert quantities(session)["milk"] == 0


def test_new_item_is_added(session, tmp_path):
    seed_pantry(session, write_pantry(tmp_path, {"eggs": 12}))

    added = seed_pantry(session, write_pantry(tmp_path, {"eggs": 99, "rice": 2}))

    assert added == 1
    assert quantities(session) == {"eggs": 12, "rice": 2}


def test_same_name_is_merged(session, tmp_path):
    path = write_pantry(tmp_path, {" Eggs ": 2, "eggs": 3})

    assert seed_pantry(session, path) == 1
    assert quantities(session) == {"eggs": 5}


def test_empty_file_adds_nothing(session, tmp_path):
    assert seed_pantry(session, write_pantry(tmp_path, {})) == 0
    assert quantities(session) == {}


def test_init_db_fills_the_pantry(app_db):
    assert database.init_db() is True

    db = database.session()
    try:
        assert quantities(db) == real_pantry()
    finally:
        db.close()


def test_init_db_survives_a_seed_error(app_db, monkeypatch):
    def broken_seed(session):
        raise ValueError("bad pantry file")

    monkeypatch.setattr(database, "seed_pantry", broken_seed)

    assert database.init_db() is True
    assert database.db_available()
