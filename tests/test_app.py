"""Rauchtest mit Streamlits AppTest: jede Länge mit jedem Lerner, jeder Knopf, der Live-Lauf."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import prp_constants as C
import prp_lauf as LA

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**parameter) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in parameter.items():
        at.query_params[name] = str(wert)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


@pytest.mark.parametrize("L", C.LAENGEN)
@pytest.mark.parametrize("lerner", C.LERNER)
def test_jede_einstellung(L, lerner):
    at = _app(laenge=L, lerner=lerner)
    assert [m.label for m in at.metric][:2] == ["Gleichverteilt gezogen", "Nach Fehlergröße gezogen"] and len(at.metric) == 5
    meldungen = list(at.success) + [i for i in at.info] + list(at.warning)
    assert any(f"bei {L} Feldern" in m.value for m in meldungen)


def test_pflichtteile_der_seite():
    at = _app()
    assert at.title[0].value == "🎟️ Was lohnt sich nochmal zu lernen?"
    assert [e.label for e in at.expander] == ["So funktioniert das Ziehen nach Fehlergröße", "📐 Mathematische Formulierung"]
    assert at.get("download_button")


def test_jeder_button_ohne_fehler():
    namen = [b.label for b in _app().button]
    assert set(C.PRESETS) <= set(namen)
    for index in range(len(namen)):
        at = _app()
        at.button[index].click().run()
        assert not at.exception, namen[index]


def test_anderer_zufalls_seed_rechnet_erst_auf_knopfdruck(monkeypatch, daten):
    aufrufe = []

    def ersatz(lerner, L, prio, seed):
        aufrufe.append((lerner, L, prio, seed))
        return dict(daten["verlauf"]["linear_L9_p%d" % prio], schritte=200 if prio else 900)

    monkeypatch.setattr(LA, "ein_lauf", ersatz)
    at = _app(seed=913)
    assert not at.metric and not aufrufe and any("noch nichts gerechnet" in i.value for i in at.info)
    at.button(key="rechnen").click().run()
    assert not at.exception and aufrufe == [("linear", 9, False, 913), ("linear", 9, True, 913)]
    assert [m.value for m in at.metric][:2] == ["900", "200"]
