"""Zufall der Reihe „Vier Reparaturen für DQN“: zählerbasiertes, vektorisiertes SplitMix64.

Der i-te Wert hängt nur von (Grundwert, Strom, Lauf, Zähler) ab: ein Lauf würfelt gleich, ob er allein oder mit 49 anderen im Stapel läuft, und
zwei Varianten desselben Laufs sehen dieselben Würfe. Zähler-Aufbau: Strom (16 Bit) | Lauf (16 Bit) | Zähler (32 Bit). Nur ganzzahlige Operationen
und eine Division durch eine Zweierpotenz, also auf jeder Plattform bitgleich. Diese Datei ist in allen Stücken der Reihe wortgleich."""

import numpy as np

_G = np.uint64(0x9E3779B97F4A7C15)
_C1 = np.uint64(0xBF58476D1CE4E5B9)
_C2 = np.uint64(0x94D049BB133111EB)
_S30, _S27, _S31, _S11, _S32, _S48 = (np.uint64(k) for k in (30, 27, 31, 11, 32, 48))

STROM_RAUSCHEN = 2
STROM_ERKUNDEN = 3
STROM_ZUFALLSAKTION = 4
STROM_TIEBREAK = 5
STROM_STICHPROBE = 6
STROM_INIT = 7


def roh(seed: int, strom: int, lauf, zaehler) -> np.ndarray:
    with np.errstate(over="ignore"):
        idx = (np.uint64(strom) << _S48) | (np.asarray(lauf, dtype=np.uint64) << _S32) | np.asarray(zaehler, dtype=np.uint64)
        z = np.uint64(seed) + (idx + np.uint64(1)) * _G
        z = (z ^ (z >> _S30)) * _C1
        z = (z ^ (z >> _S27)) * _C2
        return z ^ (z >> _S31)


def uniform(seed: int, strom: int, lauf, zaehler) -> np.ndarray:
    """Gleichverteilt in [0, 1) mit 53 Bit."""
    return (roh(seed, strom, lauf, zaehler) >> _S11).astype(np.float64) * (1.0 / float(1 << 53))
