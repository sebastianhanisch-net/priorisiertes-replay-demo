"""Orakel: andere Rechenwege für die Teile, auf denen die Aussagen stehen.

1. Wahre Werte (geschlossene Formel) gegen Value Iteration auf den Übergängen des Speichers.
2. Speicherinhalt gegen eine rekursive Aufzählung aller Versuche.
3. Proportionale Ziehung gegen eine einfache Schleife über die kumulierten Prioritäten."""

import numpy as np
import pytest

import prp_constants as C
import prp_kern as K
import prp_welt as W
import rb_rng as rng


@pytest.mark.parametrize("L", C.LAENGEN)
def test_wahre_werte_gegen_value_iteration(L):
    w = W.klippengang(L)
    Q = np.zeros((L, 2))
    for _ in range(L + 2):
        neu = w.r + w.gamma * Q[w.s2].max(axis=1) * (1.0 - w.fertig)
        Q[w.s, w.a] = neu
    assert Q == pytest.approx(w.wahr, abs=1e-12)


def _versuche(L, feld, richtig):
    """Alle Übergänge aller Aktionsfolgen ab `feld` (mit Wiederholungen, so wie der Speicher sie enthält)."""
    aus = []
    for aktion in (0, 1):
        gut = aktion == richtig[feld]
        ende = (not gut) or feld == L - 1
        anzahl = 2 ** (L - 1 - feld)             # so viele Folgen setzen die restlichen Plätze beliebig
        aus += [(feld, aktion, float(gut and feld == L - 1), float(ende))] * anzahl
        if not ende:
            aus += _versuche(L, feld + 1, richtig)
    return aus


@pytest.mark.parametrize("L", [2, 5])
def test_speicher_gegen_aufzaehlung(L):
    """Jede der 2^L Folgen liefert ihre Übergänge bis zum ersten Fehler; die Häufigkeit eines (Feld, Aktion) ist 2^(L-1-Feld)."""
    w = W.klippengang(L)
    erwartet = sorted(_versuche(L, 0, w.richtig))
    assert sorted(zip(w.s.tolist(), w.a.tolist(), w.r.tolist(), w.fertig.tolist())) == erwartet


def test_ziehung_gegen_schleife():
    prio = rng.uniform(3, 1, 0, np.arange(60)).reshape(3, 20) + 0.01
    u = rng.uniform(3, 2, 0, np.arange(150)).reshape(3, 50)
    j = K.ziehe(prio, u)[0]
    for i in range(3):
        for b in range(50):
            ziel, summe, k = u[i, b] * prio[i].sum(), 0.0, 0
            while summe + prio[i, k] <= ziel:
                summe += prio[i, k]
                k += 1
            assert j[i, b] == k
