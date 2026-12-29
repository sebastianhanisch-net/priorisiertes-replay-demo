"""Rechnet alle vorab gerechneten Zahlen der App und schreibt prp_daten.json.

Aufruf aus dem Demo-Ordner: python tools/prp_erzeugen.py [Prozesse]  (Dauer je nach Rechner einige Minuten)."""

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import numpy as np  # noqa: E402

import prp_constants as C  # noqa: E402
import prp_kern as K  # noqa: E402
import prp_lauf as LA  # noqa: E402

ZIEL = WURZEL / "prp_daten.json"


def _auftrag(auftrag):
    art, schluessel, args = auftrag
    t = time.time()
    if art == "verlauf":
        lerner, L, p = args
        aus = LA.ein_lauf(lerner, L, p, C.DEFAULT_SEED)
    else:
        lerner, L, p, lr, laeufe = args
        r = K.lerne(lerner, L, p, laeufe, **({} if lr is None else {"lr": lr}))
        aus = {"schritte": r["schritte"].tolist(), "anteil": [float("%.5g" % (a / b)) for a, b in zip(r["treffer"], r["ziehungen"])]}
    return art, schluessel, args, aus, time.time() - t


def schluessel(lerner, L, p):
    return "%s_L%d_p%d" % (lerner, L, int(p))


def erste_runde():
    """Tabellen mit gemeinsamer Einstellung, die Abstimmungsläufe des Netzes und die gezeigten Verläufe."""
    zehner = [list(C.LAEUFE[i:i + 10]) for i in range(0, len(C.LAEUFE), 10)]
    aus = []
    for L in C.LAENGEN:
        for p in (False, True):
            for lerner in C.LERNER:
                aus += [("tabelle", schluessel(lerner, L, p), (lerner, L, p, None, t)) for t in zehner]
                aus.append(("verlauf", schluessel(lerner, L, p), (lerner, L, p)))
            aus += [("abstimmung", schluessel("netz", L, p), ("netz", L, p, lr, list(C.LAEUFE_ABSTIMMUNG))) for lr in C.LRS_ABSTIMMUNG]
    return aus


def wahl(abstimmung):
    """Je Länge und Seite die Lernrate mit dem kleinsten Median (bei Gleichstand: kleinstes Mittel, dann kleinste Lernrate)."""
    return {k: min((float(np.median(w)), float(np.mean(w)), lr) for lr, w in v.items())[2] for k, v in abstimmung.items()}


def main(prozesse: int):
    t = time.time()
    tabelle, verlauf, abstimmung, abgestimmt = {}, {}, {}, {}

    def fertig(nr, gesamt, erg):
        print("%3d/%d %-10s %-14s %7.1f s (gesamt %.0f s)" % (nr, gesamt, erg[0], erg[1], erg[4], time.time() - t), flush=True)

    with mp.Pool(prozesse) as pool:
        alle = erste_runde()
        for nr, erg in enumerate(pool.imap_unordered(_auftrag, alle), 1):
            art, k, args, aus, _ = erg
            fertig(nr, len(alle), erg)
            if art == "verlauf":
                verlauf[k] = aus
            elif art == "abstimmung":
                abstimmung.setdefault(k, {})[args[3]] = aus["schritte"]
            else:
                tabelle.setdefault(k, []).append((args[4][0], aus))
        lrs = wahl(abstimmung)
        zweite = []
        for L in C.LAENGEN:
            for p in (False, True):
                k = schluessel("netz", L, p)
                zweite += [("abgestimmt", k, ("netz", L, p, lrs[k], list(C.LAEUFE[i:i + 10]))) for i in range(0, len(C.LAEUFE), 10)]
        for nr, erg in enumerate(pool.imap_unordered(_auftrag, zweite), 1):
            art, k, args, aus, _ = erg
            fertig(nr, len(zweite), erg)
            abgestimmt.setdefault(k, []).append((args[4][0], aus))

    def zusammen(stuecke):
        stuecke = sorted(stuecke, key=lambda s: s[0])
        return {feld: [w for _, teil in stuecke for w in teil[feld]] for feld in ("schritte", "anteil")}

    daten = {
        "tabelle": {k: zusammen(v) for k, v in sorted(tabelle.items())},
        "abgestimmt": {k: dict(zusammen(v), lr=lrs[k]) for k, v in sorted(abgestimmt.items())},
        "verlauf": dict(sorted(verlauf.items())),
    }
    ZIEL.write_text(json.dumps(daten, separators=(",", ":")), encoding="utf-8")
    print("geschrieben:", ZIEL, "(%d KB)" % (ZIEL.stat().st_size // 1024))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else max(1, (os.cpu_count() or 2) // 2))
