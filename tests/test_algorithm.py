"""Bausteine einzeln: Speicherinhalt, Ziehung, Priorität (Handbeispiel), Gradient, kurze Läufe."""

import numpy as np
import pytest

import prp_constants as C
import prp_kern as K
import prp_lauf as LA
import prp_welt as W
import rb_netz as netze
import rb_rng as rng


@pytest.mark.parametrize("L", [1, 3, 6])
def test_speicher_gezaehlt(L):
    w = W.klippengang(L)
    assert w.N == 2 ** (L + 1) - 2 and w.r.sum() == 1.0
    assert [(w.s == f).sum() for f in range(L)] == [2 ** (L - f) for f in range(L)]       # je Feld halbiert sich die Zahl der Versuche
    b = w.belohnt
    assert w.s[b] == L - 1 and w.a[b] == w.richtig[L - 1] and w.fertig[b] == 1.0


def test_handbeispiel_prioritaet():
    """Drei Felder, 14 Übergänge: 13 mit Fehler 0, der belohnte mit Fehler 1."""
    prio = np.full((1, 14), K.prioritaet(0.0))
    prio[0, 5] = K.prioritaet(1.0)
    assert prio[0, 0] == pytest.approx(0.0158, abs=1e-4) and prio[0, 5] == pytest.approx(1.0006, abs=1e-4)
    assert prio[0, 5] / prio.sum() == pytest.approx(0.829, abs=5e-4)


def test_ziehung_trifft_nach_den_prioritaeten():
    prio = np.array([[1.0, 2.0, 5.0], [4.0, 4.0, 0.0]])
    u = np.broadcast_to((np.arange(8000) + 0.5) / 8000, (2, 8000))
    j, summe = K.ziehe(prio, u)
    assert summe[:, 0].tolist() == [8.0, 8.0]
    assert np.bincount(j[0], minlength=3).tolist() == [1000, 2000, 5000]
    assert np.bincount(j[1], minlength=3).tolist() == [4000, 4000, 0]


def test_startgewichte_sind_normalverteilt():
    z = W.normal(C.GRUNDWERT, 7, 400)
    assert abs(z.mean()) < 0.2 and 0.8 < z.std() < 1.2 and np.array_equal(z[:5], W.normal(C.GRUNDWERT, 7, 5))


def test_gradient_gegen_numerische_ableitung():
    netz = netze.Netz(1, 3, 2, 6, 5, [0])
    x = rng.uniform(5, 9, 0, np.arange(6)).reshape(1, 2, 3)
    gewicht = rng.uniform(5, 9, 1, np.arange(4)).reshape(1, 2, 2) - 0.5

    def verlust():
        return float((netz.vor(x)[0] * gewicht).sum())

    g = netz.rueck(netz.vor(x)[1], gewicht)
    h = 1e-6
    for name, wert in netz.p.items():
        for stelle in ((0, 0, 0), tuple(np.array(wert.shape) - 1)):
            alt = wert[stelle]
            wert[stelle] = alt + h
            oben = verlust()
            wert[stelle] = alt - h
            unten = verlust()
            wert[stelle] = alt
            assert g[name][stelle] == pytest.approx((oben - unten) / (2 * h), abs=1e-5), (name, stelle)


@pytest.mark.parametrize("lerner", C.LERNER)
def test_alpha_null_ist_gleichverteilt(lerner):
    """Zweig-Test: mit α = 0 sind alle Prioritäten 1, die priorisierte Seite zieht dann dieselben Übergänge wie die gleichverteilte
    (das Netzgewicht ist dann ebenfalls 1)."""
    aus = K.lerne(lerner, 6, False, [1, 2])
    mit = K.lerne(lerner, 6, True, [1, 2], alpha=0.0)
    assert np.array_equal(aus["schritte"], mit["schritte"]) and np.array_equal(aus["treffer"], mit["treffer"])
    assert aus["kurve"] == pytest.approx(mit["kurve"], abs=1e-12)


def test_prioritaet_aendert_den_lauf():
    a, b = K.linear(6, False, [1]), K.linear(6, True, [1])
    assert a["schritte"][0] != b["schritte"][0] and b["treffer"][0] / b["ziehungen"][0] > a["treffer"][0] / a["ziehungen"][0]


@pytest.mark.parametrize("lerner", C.LERNER)
def test_ein_lauf_rechnet_allein_wie_im_stapel(lerner):
    allein = K.lerne(lerner, 6, True, [2])
    stapel = K.lerne(lerner, 6, True, [1, 2])
    assert allein["schritte"][0] == stapel["schritte"][1]


@pytest.mark.parametrize("lerner", C.LERNER)
def test_zusammenfassung(lerner):
    z = LA.ein_lauf(lerner, 6, True, 1)
    assert z["schritte"] == z["x"][-1] and len(z["x"]) == len(z["fehler"]) and z["x"][0] == C.PRUEFE_ALLE
    assert z["fehler"][-1] < C.SCHWELLE <= min(z["fehler"][:-1])
    assert sum(z["prio_klassen"]) == W.klippengang(6).N and 0 < z["treffer"] <= z["ziehungen"]
