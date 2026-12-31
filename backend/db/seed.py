"""Copy the starting pantry from pantry.json into the database."""
import json
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from backend.db.models import PantryItem

PANTRY_FILE = Path(__file__).resolve().parent / "pantry.json"


def seed_pantry(session, path=PANTRY_FILE) -> int:
    """Add the items that are not in the database yet. Returns how many were added."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    # " Eggs " and "eggs" are the same item, so add their quantities together.
    items = {}
    for name, quantity in data.items():
        key = name.strip().lower()
        items[key] = items.get(key, 0) + quantity
    if not items:
        return 0

    # Each database has its own insert() that knows about ON CONFLICT.
    is_sqlite = session.get_bind().dialect.name == "sqlite"
    insert = sqlite_insert if is_sqlite else postgresql_insert
    rows = [{"name": name, "quantity": quantity} for name, quantity in items.items()]

    # DO NOTHING skips names that already exist. So a restart never resets
    # quantities, and two copies of the app cannot add the same item twice.
    statement = insert(PantryItem.__table__).values(rows)
    result = session.execute(statement.on_conflict_do_nothing(index_elements=["name"]))
    session.commit()
    return result.rowcount
