"""PantryItem model tests — SQLite stand-in, no Postgres/Docker required."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.db.models import Base, PantryItem


@pytest.fixture
def session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/pantry.db")
    Base.metadata.create_all(engine)
    session = Session(engine)
    yield session
    session.close()
    engine.dispose()


def test_save_and_read_item(session):
    session.add(PantryItem(name="eggs", quantity=12))
    session.commit()

    item = session.query(PantryItem).one()
    assert item.name == "eggs"
    assert item.quantity == 12


def test_quantity_defaults_to_one(session):
    session.add(PantryItem(name="milk"))
    session.commit()

    assert session.query(PantryItem).one().quantity == 1


def test_duplicate_name_is_rejected(session):
    session.add(PantryItem(name="eggs"))
    session.commit()

    session.add(PantryItem(name="eggs"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_negative_quantity_is_rejected(session):
    session.add(PantryItem(name="eggs", quantity=-1))
    with pytest.raises(IntegrityError):
        session.commit()


def test_zero_quantity_means_out_of_stock(session):
    session.add(PantryItem(name="eggs", quantity=0))
    session.commit()

    assert session.query(PantryItem).one().quantity == 0
