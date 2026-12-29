"""Verdikt und Kennzahlen an von Hand gesetzten Werten."""

import pytest

import prp_evaluation as E


def _daten(gleich, prio):
    return {"tabelle": {"linear_L9_p0": {"schritte": gleich}, "linear_L9_p1": {"schritte": prio}}}


def test_vorzeichentest_von_hand():
    assert E.vorzeichentest(0, 0) == 1.0 and E.vorzeichentest(5, 0) == pytest.approx(2 / 32)


@pytest.mark.parametrize("gleich, prio, art, teile", [
    (3000, 1000, "success", ("spart deutlich", "Faktor 3,0", "1.000", "3.000", "in 50 Läufen schneller und in 0 langsamer")),
    (1200, 1000, "info", ("nur wenig", "Faktor 1,2")),
    (1000, 1050, "info", ("keinen klaren Unterschied",)),
    (1000, 2000, "warning", ("langsamer",)),
])
def test_verdikt_stufen(gleich, prio, art, teile):
    a, text = E.verdikt(_daten([gleich] * 50, [prio] * 50), "linear", 9)
    assert a == art and "bei 9 Feldern" in text
    for teil in teile:
        assert teil in text, teil


def test_ohne_signifikanz_kein_unterschied():
    a, text = E.verdikt(_daten([1000, 3000] * 25, [3000, 1000] * 25), "linear", 9)
    assert a == "info" and "keinen klaren Unterschied" in text


def test_formate():
    assert E.anteil_text(2, 1024) == "1 von 512" and E.anteil_text(0, 100) == "nie"
    assert E.lauf_text(30000, "netz") == "nicht in 30.000" and E.lauf_text(30000, "linear") == "30.000"


def test_differenz_nur_wenn_beide_die_schwelle_erreichen():
    assert E.differenz_text(7380, 2880, "linear") == "-4.500 Lernschritte"
    assert E.differenz_text(E.budget_von("netz"), 1860, "netz") is None
