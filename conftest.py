import pytest


@pytest.fixture(autouse=True)
def _no_pantry_mutation(monkeypatch):
    """Tests must never write to the real pantry.json."""
    monkeypatch.setenv("PANTRY_AUTO_UPDATE", "0")


@pytest.fixture(autouse=True)
def _no_real_groq(monkeypatch):
    """Tests must never call the real Groq, even with a key in .env."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
