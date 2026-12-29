"""Gemeinsames für alle Tests: Projektordner im Importpfad, gespeicherte Messreihen als Fixture."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(scope="session")
def daten():
    import prp_evaluation as E

    return E.lade_daten()
