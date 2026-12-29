"""Enden der Regler und Sonderfälle."""

import pytest

import prp_constants as C
import prp_kern as K
import prp_lauf as LA
import prp_visualization as V
from prp_pdf_export import build_pdf


def test_ein_feld_hat_zwei_uebergaenge():
    r = K.linear(1, True, [1])
    assert r["prio"].shape == (1, 2) and r["schritte"][0] < C.LINEAR["budget"]


def test_nicht_erreicht_zaehlt_mit_der_vollen_zahl():
    r = K.linear(12, False, [1], budget=100)
    assert r["schritte"][0] == 100 and LA.zusammenfassung(r, 12)["x"][-1] == 100


@pytest.mark.parametrize("L", C.LAENGEN)
@pytest.mark.parametrize("lerner", C.LERNER)
def test_pdf_fuer_jede_einstellung(daten, L, lerner):
    pdf = build_pdf(daten, lerner, L)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 1000


def test_alle_achsen_fest(daten):
    a, b = daten["verlauf"]["netz_L12_p0"], daten["verlauf"]["netz_L12_p1"]
    for fig in (V.build_gang(12), V.build_fehler(a, b), V.build_prioritaeten(b)):
        assert all(x.fixedrange for x in list(fig.select_xaxes()) + list(fig.select_yaxes()))
