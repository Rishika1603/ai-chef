import pytest


@pytest.fixture(autouse=True)
def _no_pantry_mutation(monkeypatch):
    """Tests must never write to the real pantry.json."""
    monkeypatch.setenv("PANTRY_AUTO_UPDATE", "0")
