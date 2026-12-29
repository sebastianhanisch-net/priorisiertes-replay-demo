"""Der Gang, in dem jede Entscheidung stimmen muss („Blind Cliffwalk“, Schaul u. a. 2016), sein vorab gefüllter Speicher und die wahren Werte.
Dazu plattformfeste Normalzahlen für die Startgewichte des linearen Lerners."""

import decimal
import math
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

import rb_rng as rng

_CTX = decimal.Context(prec=45)


def exact_log(x: float) -> float:
    """Natürlicher Logarithmus, auf jeder Plattform bitgleich (math.log der C-Bibliothek ist es nicht)."""
    return float(_CTX.ln(decimal.Decimal(x)))


def exact_cos(x: float) -> float:
    """Kosinus für |x| bis etwa 10, auf jeder Plattform bitgleich (Taylorreihe in 45 Stellen)."""
    d = decimal.Decimal(x)
    x2 = _CTX.multiply(d, d)
    term, total, k = decimal.Decimal(1), decimal.Decimal(1), 0
    limit = decimal.Decimal(10) ** -48
    while True:
        k += 2
        term = _CTX.divide(_CTX.multiply(term, x2), k * (k - 1))
        total = _CTX.subtract(total, term) if (k // 2) % 2 == 1 else _CTX.add(total, term)
        if term < limit:
            break
    return float(total)


def normal(grundwert: int, lauf: int, anzahl: int) -> np.ndarray:
    """`anzahl` standardnormale Zahlen des Laufs (Box-Muller aus zwei Gleichverteilten je Zahl)."""
    u = rng.uniform(grundwert, rng.STROM_INIT, lauf, np.arange(2 * anzahl))
    return np.array([math.sqrt(-2.0 * exact_log(1.0 - float(u[2 * i]))) * exact_cos(2.0 * math.pi * float(u[2 * i + 1])) for i in range(anzahl)])


@lru_cache(maxsize=None)
def klippengang(L: int) -> SimpleNamespace:
    """Speicher aus allen 2^L Aktionsfolgen. Die richtige Aktion eines Felds führt weiter, die falsche beendet den Versuch; Belohnung 1 nur
    nach L richtigen in Folge. Felder von 0 bis L-1, γ = 1 - 1/L."""
    richtig = np.arange(L) % 2
    s, a, r, s2, fertig = [], [], [], [], []
    for folge in range(2 ** L):
        z = 0
        for t in range(L):
            akt = (folge >> t) & 1
            gut = akt == richtig[z]
            ende = (not gut) or z == L - 1
            s.append(z)
            a.append(akt)
            r.append(1.0 if gut and z == L - 1 else 0.0)
            s2.append(z if ende else z + 1)
            fertig.append(1.0 if ende else 0.0)
            if ende:
                break
            z += 1
    gamma = 1.0 - 1.0 / L
    wahr = np.zeros((L, 2))
    wahr[np.arange(L), richtig] = gamma ** (L - 1 - np.arange(L))
    r = np.array(r)
    return SimpleNamespace(L=L, s=np.array(s), a=np.array(a), r=r, s2=np.array(s2), fertig=np.array(fertig), richtig=richtig, wahr=wahr,
                           gamma=gamma, N=len(s), belohnt=int(np.flatnonzero(r)[0]))
