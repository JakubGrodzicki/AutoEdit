import ast
import re
import string
from pathlib import Path

from autoedit import i18n
from autoedit.i18n import tr

PKG = Path(i18n.__file__).parent


def _fields(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f}


def test_same_keys_in_both_languages():
    assert i18n.PL.keys() == i18n.EN.keys()


def test_same_placeholders_in_both_languages():
    for key in i18n.PL:
        assert _fields(i18n.PL[key]) == _fields(i18n.EN[key]), key


def test_every_key_used_in_code_exists():
    used: set[str] = set()
    for f in PKG.rglob("*.py"):
        if f.name == "i18n.py":
            continue
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr" and node.args \
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                used.add(node.args[0].value)
    assert used, "nie znaleziono wywołań tr()"
    assert not used - i18n.PL.keys()
    # klucze składane z f-stringów (stany, kolumny, filtry)
    for prefix, names in (("state.", ("accepted", "rejected", "pending", "none")),
                          ("main.col_", ("script", "character", "state", "takes", "best", "text")),
                          ("main.f_", ("all", "pending", "accepted", "rejected", "none"))):
        for n in names:
            assert prefix + n in i18n.PL


def test_language_from_env(monkeypatch):
    monkeypatch.setenv(i18n.ENV, "en")
    assert tr("main.loaded", n=3) == "Loaded 3 lines."
    monkeypatch.setenv(i18n.ENV, "pl")
    assert tr("main.loaded", n=3) == "Wczytano 3 kwestii."
    assert tr("lang.restart", "en").startswith("The language")


def test_unknown_language_falls_back_to_system(monkeypatch):
    monkeypatch.setenv(i18n.ENV, "xx")
    assert i18n.lang() == i18n.system_lang() in i18n.LANGS


def test_english_warning_prefix(monkeypatch):
    from autoedit import device
    got = []
    device.on_warning(got.append)
    monkeypatch.setenv(i18n.ENV, "en")
    device.warn("test")
    assert got == ["WARNING: test"]


def test_no_polish_letters_in_english():
    pl_only = re.compile("[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]")
    allowed = {"lang.menu"}  # nazwa menu jest dwujęzyczna celowo
    assert [k for k, v in i18n.EN.items() if pl_only.search(v) and k not in allowed] == []
