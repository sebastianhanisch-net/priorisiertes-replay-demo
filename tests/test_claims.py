"""Jede Zahl der README: aus den gespeicherten Läufen nachgerechnet. Dazu kurze echte Läufe gegen die Speicherung."""

import re
from pathlib import Path

import pytest

import prp_constants as C
import prp_evaluation as E
import prp_kern as K
import prp_lauf as LA

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def test_daten_vollstaendig(daten):
    namen = {E.schluessel(a, L, p) for a in C.LERNER for L in C.LAENGEN for p in (False, True)}
    assert set(daten["tabelle"]) == set(daten["verlauf"]) == namen
    assert set(daten["abgestimmt"]) == {E.schluessel("netz", L, p) for L in C.LAENGEN for p in (False, True)}
    for teil in ("tabelle", "abgestimmt"):
        assert all(len(v["schritte"]) == len(v["anteil"]) == len(C.LAEUFE) for v in daten[teil].values())
    assert all(v["lr"] in C.LRS_ABSTIMMUNG for v in daten["abgestimmt"].values())


@pytest.mark.parametrize("zeile, lerner, teil", [
    ("linear", "linear", "tabelle"),
    ("Netz, Lernrate 0,003", "netz", "tabelle"),
    ("Netz, Lernrate je Seite abgestimmt", "netz", "abgestimmt"),
])
def test_tabelle_der_readme(daten, zeile, lerner, teil):
    zellen = []
    for L in C.LAENGEN:
        v = E.vergleich(daten, lerner, L, teil)
        zellen.append(f"{E.tausender(v['gleich'])} / {E.tausender(v['prio'])} ({E.komma(v['faktor'], 2)})")
    assert f"| {zeile} | " + " | ".join(zellen) + " |" in README


def test_saetze_der_readme(daten):
    linear = [E.vergleich(daten, "linear", L)["faktor"] for L in C.LAENGEN]
    assert linear == sorted(linear) and f"Faktor {E.komma(linear[0])} bis {E.komma(linear[-1])}" in README
    assert f"Faktoren bis {E.komma(linear[-1])}" in README
    assert E.art_des_unterschieds(E.vergleich(daten, "netz", 6)) == "keiner"
    assert E.vergleich(daten, "netz", 6, "abgestimmt")["faktor"] < 1
    assert E.vergleich(daten, "netz", 12, "abgestimmt")["faktor"] >= 1.5


def test_kurze_laeufe_passen_zur_speicherung(daten):
    r = K.linear(6, True, list(C.LAEUFE[:10]))
    assert r["schritte"].tolist() == daten["tabelle"]["linear_L6_p1"]["schritte"][:10]
    neu = K.netz(6, True, [C.LAEUFE[0]])["schritte"][0]
    assert abs(int(neu) - daten["tabelle"]["netz_L6_p1"]["schritte"][0]) <= 100


def test_gezeigter_lauf_ist_der_gespeicherte(daten):
    neu = LA.ein_lauf("linear", 6, True, C.DEFAULT_SEED)
    alt = daten["verlauf"]["linear_L6_p1"]
    assert (neu["schritte"], neu["treffer"], neu["ziehungen"]) == (alt["schritte"], alt["treffer"], alt["ziehungen"])
    assert neu["fehler"] == pytest.approx(alt["fehler"], rel=1e-3)


def test_preset_hilfen_nennen_die_richtigen_zahlen():
    assert E.tausender(2 ** 10 - 2) in C.PRESET_HELP["Voreinstellung: mittlerer Gang"]
    assert E.tausender(2 ** 13 - 2) in C.PRESET_HELP["Langer Gang"]


def test_testzahl_der_readme():
    assert re.search(r"\d+ Tests", README)
