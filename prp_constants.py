"""Regler-Stufen, feste Annahmen, Farben und Presets."""

LAENGEN = (6, 9, 12)
LERNER = ("linear", "netz")
LERNER_NAMEN = {"linear": "linear", "netz": "kleines Netz"}
DEFAULT_LAENGE = 9
DEFAULT_LERNER = "linear"
DEFAULT_SEED = 1
SEED_MAX = 999

# Zufall: Grundwert dieser Reihe; der Zufalls-Seed der App ist die Laufnummer (Strom-Zähler in rb_rng).
GRUNDWERT = 20261228
ALPHA = 0.6                     # Exponent der Priorität
ZUSATZ = 0.001                  # Zuschlag zum Fehlerbetrag, damit jeder Übergang ziehbar bleibt
SCHWELLE = 1e-3                 # mittlerer quadratischer Q-Fehler, unter dem gezählt wird
PRUEFE_ALLE = 20

LINEAR = dict(lr=0.25, budget=400000)
NETZ = dict(lr=3e-3, budget=30000, H=32, batch=32, ziel_alle=50, beta0=0.4)
LRS_ABSTIMMUNG = (3e-4, 1e-3, 3e-3, 1e-2)
LAEUFE_ABSTIMMUNG = tuple(range(1000, 1010))
LAEUFE = tuple(range(50, 100))   # Läufe der gespeicherten Tabellen

FARBE_GLEICH = "#8a8f98"
FARBE_PRIO = "#1f77b4"
FARBE_SCHWELLE = "#d62728"
FARBE_ZIEL = "#e8a020"
FARBE_FELD = "#eef1f5"

PRESETS = {
    "Voreinstellung: mittlerer Gang": {"laenge": 9, "lerner": "linear", "seed": 1},
    "Kurzer Gang mit Netz": {"laenge": 6, "lerner": "netz", "seed": 1},
    "Langer Gang": {"laenge": 12, "lerner": "linear", "seed": 1},
    "Langer Gang mit Netz": {"laenge": 12, "lerner": "netz", "seed": 1},
}
PRESET_HELP = {
    "Voreinstellung: mittlerer Gang": "9 Felder, linearer Lerner: 1.022 Übergänge im Speicher, einer mit Belohnung.",
    "Kurzer Gang mit Netz": "6 Felder, kleines Netz: hier bringt die Priorität nichts.",
    "Langer Gang": "12 Felder, linearer Lerner: 8.190 Übergänge, einer mit Belohnung.",
    "Langer Gang mit Netz": "12 Felder, kleines Netz: die Priorität spart deutlich Lernschritte.",
}
