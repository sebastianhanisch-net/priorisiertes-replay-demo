"""Netz und Zufall sind in allen vier Stücken der Linie „Vier Reparaturen für DQN“ dieselben Dateien. Die Prüfsummen stehen in jedem Stück:
Wer eine Datei ändert, muss sie in allen vieren ändern."""

import hashlib
from pathlib import Path

import pytest

PRUEFSUMMEN = {
    "rb_netz.py": "37030b526f5d2cec822ac50bda956439960cb39c90376fb83e0aba407d896182",
    "rb_rng.py": "c58708df0c6d41a9e1e39659b57c25cca8e74d69cb8b79eaffa4a04211838172",
}


@pytest.mark.parametrize("name", PRUEFSUMMEN)
def test_gemeinsame_datei_unveraendert(name):
    inhalt = (Path(__file__).resolve().parent.parent / name).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(inhalt).hexdigest() == PRUEFSUMMEN[name]
