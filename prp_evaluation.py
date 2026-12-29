"""Kennzahlen, Verdikt und Zahlenformate. Alle Tabellenwerte kommen aus prp_daten.json (tools/prp_erzeugen.py)."""

import json
from functools import lru_cache
from math import comb
from pathlib import Path
from statistics import median

import prp_constants as C

DATEN = Path(__file__).resolve().parent / "prp_daten.json"
SPART_DEUTLICH = 1.5        # ab diesem Faktor „spart deutlich“
SPART_WENIG = 1.1           # darunter gilt als „kein nennenswerter Unterschied“


@lru_cache(maxsize=1)
def lade_daten() -> dict:
    return json.loads(DATEN.read_text(encoding="utf-8"))


def schluessel(lerner: str, L: int, prio: bool) -> str:
    return "%s_L%d_p%d" % (lerner, L, int(prio))


def vorzeichentest(besser: int, schlechter: int) -> float:
    """Zweiseitiger Vorzeichentest für gepaarte Läufe; Gleichstände zählen nicht."""
    m = besser + schlechter
    if m == 0:
        return 1.0
    k = min(besser, schlechter)
    return min(1.0, 2 * sum(comb(m, i) for i in range(k + 1)) / 2 ** m)


def vergleich(daten: dict, lerner: str, L: int, teil: str = "tabelle") -> dict:
    """Gepaarter Vergleich aus den 50 Läufen. `teil`: „tabelle“ (gemeinsame Einstellung) oder „abgestimmt“ (nur Netz)."""
    ohne, mit = daten[teil][schluessel(lerner, L, False)], daten[teil][schluessel(lerner, L, True)]
    a, b = ohne["schritte"], mit["schritte"]
    besser = sum(y < x for x, y in zip(a, b))
    schlechter = sum(y > x for x, y in zip(a, b))
    budget = C.LINEAR["budget"] if lerner == "linear" else C.NETZ["budget"]
    return {"gleich": median(a), "prio": median(b), "faktor": median(a) / median(b), "besser": besser, "schlechter": schlechter,
            "p": vorzeichentest(besser, schlechter), "laeufe": len(a), "nie_gleich": sum(x >= budget for x in a),
            "nie_prio": sum(x >= budget for x in b), "lr_gleich": ohne.get("lr"), "lr_prio": mit.get("lr")}


def art_des_unterschieds(v: dict) -> str:
    if v["p"] < 0.01 and v["faktor"] >= SPART_DEUTLICH:
        return "deutlich"
    if v["p"] < 0.01 and v["faktor"] >= SPART_WENIG:
        return "wenig"
    if v["p"] < 0.01 and v["faktor"] <= 1 / SPART_WENIG:
        return "schadet"
    return "keiner"


def verdikt(daten: dict, lerner: str, L: int) -> tuple[str, str]:
    """(Art der Meldung, Text) zur Kernfrage."""
    v = vergleich(daten, lerner, L)
    wer = "linearer Lerner" if lerner == "linear" else "kleines Netz, Lernrate 0,003 auf beiden Seiten"
    zahlen = (f"Median über {v['laeufe']} Läufe: **{tausender(v['prio'])}** Lernschritte mit Priorität, **{tausender(v['gleich'])}** gleichverteilt. "
              f"Die Priorität war in {v['besser']} Läufen schneller und in {v['schlechter']} langsamer.")
    wo = f"bei {L} Feldern ({wer})"
    art = art_des_unterschieds(v)
    if art == "deutlich":
        return "success", f"**Die Priorität spart deutlich: Faktor {komma(v['faktor'])}** {wo}. " + zahlen
    if art == "wenig":
        return "info", f"**Die Priorität spart hier nur wenig: Faktor {komma(v['faktor'])}** {wo}. " + zahlen
    if art == "schadet":
        return "warning", f"**Die Priorität ist hier langsamer** {wo}. " + zahlen
    return "info", f"**Die Priorität bringt hier keinen klaren Unterschied** {wo}. " + zahlen


def anteil_text(treffer: int, ziehungen: int) -> str:
    """„1 von 512“ (Ziehungen) bzw. „nie“."""
    return "nie" if treffer == 0 else f"1 von {tausender(ziehungen / treffer)}"


def budget_von(lerner: str) -> int:
    return C.LINEAR["budget"] if lerner == "linear" else C.NETZ["budget"]


def differenz_text(gleich: int, prio: int, lerner: str):
    """„−4.500 Lernschritte“; None, wenn ein Lauf die Schwelle nicht erreicht (die Obergrenze ist kein Messwert)."""
    if max(gleich, prio) >= budget_von(lerner):
        return None
    return f"{prio - gleich:+,} Lernschritte".replace(",", ".")


def lauf_text(schritte: int, lerner: str) -> str:
    budget = budget_von(lerner)
    return f"nicht in {tausender(budget)}" if schritte >= budget else tausender(schritte)


def tausender(x) -> str:
    return f"{int(round(x)):,}".replace(",", ".")


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")
