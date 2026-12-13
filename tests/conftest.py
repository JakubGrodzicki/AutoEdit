import pytest


@pytest.fixture(autouse=True)
def polish_messages(monkeypatch):
    """Testy sprawdzają polskie komunikaty, a bez AUTOEDIT_LANG język zależy od ustawień Windows."""
    monkeypatch.setenv("AUTOEDIT_LANG", "pl")
