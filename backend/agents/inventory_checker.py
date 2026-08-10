import json
from pathlib import Path


class InventoryChecker:
    def __init__(self, pantry_path: str | None = None):
        default = Path(__file__).resolve().parent.parent / "db" / "pantry.json"
        self.pantry_path = Path(pantry_path) if pantry_path else default

    def load(self) -> dict:
        """Current pantry snapshot (item -> quantity)."""
        with open(self.pantry_path) as f:
            return json.load(f)

    def check(
        self, ingredients: list[str], pantry: list[str] | None = None
    ) -> list[str]:
        if pantry is None:
            pantry = list(self.load().keys())
        return [i for i in ingredients if i not in pantry]

    def update(self, items: list[str]) -> dict:
        """Simulate delivery: merge purchased items into the pantry snapshot."""
        pantry = self.load()
        for item in items:
            key = str(item).strip().lower()
            pantry[key] = int(pantry.get(key, 0)) + 1
        with open(self.pantry_path, "w") as f:
            json.dump(pantry, f, indent=2, sort_keys=True)
        return pantry

    def add_item(self, item: str, qty: int = 1) -> dict:
        """Add or top up a single item (used by the UI's add form)."""
        pantry = self.load()
        key = str(item).strip().lower()
        pantry[key] = int(pantry.get(key, 0)) + qty
        with open(self.pantry_path, "w") as f:
            json.dump(pantry, f, indent=2, sort_keys=True)
        return pantry
