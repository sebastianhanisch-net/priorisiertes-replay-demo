"""Presets und Permalink: vollständig, gültige Werte, und jedes Preset zeigt, was sein Hilfetext verspricht."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import prp_constants as C
import prp_evaluation as E
import prp_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_jedes_preset_hat_hilfe_und_gueltige_werte():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert preset["laenge"] in C.LAENGEN and preset["lerner"] in C.LERNER and 1 <= preset["seed"] <= C.SEED_MAX
        assert C.PRESET_HELP[name]


def test_erstes_preset_ist_die_standardeinstellung():
    erstes = next(iter(C.PRESETS.values()))
    assert {P.PRESET_KEYS[k]: w for k, w in erstes.items()} == {k: s.default for k, s in P.SETTING_SPECS.items()}


def test_jedes_preset_zeigt_was_es_verspricht(daten):
    assert E.art_des_unterschieds(E.vergleich(daten, "netz", 6)) == "keiner"
    assert E.art_des_unterschieds(E.vergleich(daten, "netz", 12)) == "deutlich"
    for L in C.LAENGEN:
        assert E.art_des_unterschieds(E.vergleich(daten, "linear", L)) == "deutlich"


@pytest.mark.parametrize("parameter, laenge, lerner, seed", [
    ({"laenge": "12", "lerner": "netz", "seed": "7"}, 12, "netz", 7),
    ({"laenge": "8", "lerner": "baum", "seed": "5000"}, 9, "linear", C.SEED_MAX),
    ({"laenge": "x", "seed": "0"}, 9, "linear", 1),
    ({}, 9, "linear", 1),
])
def test_permalink(parameter, laenge, lerner, seed):
    at = AppTest.from_file(APP, default_timeout=300)
    for name, wert in parameter.items():
        at.query_params[name] = wert
    at.run()
    assert not at.exception
    assert at.sidebar.radio(key="laenge_wahl").value == laenge
    assert at.sidebar.radio(key="lerner_wahl").value == lerner
    assert at.sidebar.number_input(key="seed_input").value == seed
