"""Ein Lauf für die Anzeige: gleiche Zusammenfassung, ob vorab gespeichert (tools/prp_erzeugen.py) oder live in der App gerechnet."""

import numpy as np

import prp_constants as C
import prp_kern as K
import prp_welt as W

KURVENPUNKTE = 160
PRIO_KLASSEN = np.geomspace(0.015, 4.0, 25)          # kleinste mögliche Priorität: 0,001 ** 0,6 = 0,0158


def zusammenfassung(ergebnis: dict, L: int) -> dict:
    """Aus dem Ergebnis eines Laufs: Schritte, ausgedünnte Fehlerkurve, Trefferanteil des belohnten Übergangs, Prioritäten in Klassen."""
    schritte = int(ergebnis["schritte"][0])
    kurve = ergebnis["kurve"][0][: max(1, int(np.ceil(schritte / C.PRUEFE_ALLE)))]
    idx = np.unique(np.round(np.geomspace(1, len(kurve), KURVENPUNKTE)).astype(int)) - 1
    prio = ergebnis["prio"][0]
    anzahl = np.histogram(np.clip(prio, PRIO_KLASSEN[0], PRIO_KLASSEN[-1]), PRIO_KLASSEN)[0]
    return {
        "schritte": schritte,
        "x": [int((i + 1) * C.PRUEFE_ALLE) for i in idx],
        "fehler": [float("%.5g" % kurve[i]) for i in idx],
        "treffer": int(ergebnis["treffer"][0]),
        "ziehungen": int(ergebnis["ziehungen"][0]),
        "prio_klassen": anzahl.tolist(),
        "prio_belohnt": float("%.5g" % prio[W.klippengang(L).belohnt]),
    }


def ein_lauf(lerner: str, L: int, prio_an: bool, seed: int) -> dict:
    return zusammenfassung(K.lerne(lerner, L, prio_an, [seed]), L)
