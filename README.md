# Was lohnt sich nochmal zu lernen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-priorisiertes-replay-demo.streamlit.app/)**

Stück der Linie „Vier Reparaturen für DQN“ in der „Konzepte“-Reihe der Website „Sebastian Hanisch – Operations Research und Machine Learning“.
Die Linie nimmt ein kleines DQN und tauscht je Stück einen Baustein: hier die **Ziehregel aus dem Speicher**. Verwandt: die
[Zielnetz-Demo](https://github.com/sebastianhanisch-net/zielnetz-demo) (Zusammensetzung des Speichers), die
[Demo zu alten Erfahrungen](https://github.com/sebastianhanisch-net/alte-erfahrungen-demo) (Alter der Erfahrungen) und die
[Dyna-Q-Demo](https://github.com/sebastian-hanisch/dyna-q-demo) (gleichverteiltes Nachspielen).

## Warum dieses Problem

Ein Kommissionierautomat muss mehrere Griffe hintereinander richtig setzen, und nur dann gibt es eine Belohnung. Im Speicher liegen alle Versuche,
aber nur **ein** Übergang führt zur Belohnung. Die Frage der Demo: **Wie viel spart es, die Übergänge mit großem Fehler öfter zu ziehen?**

## Modell

Gang mit L Feldern und je zwei Aktionen, eine richtig; eine falsche beendet den Versuch, Belohnung 1 nur nach L richtigen in Folge, γ = 1 − 1/L
(in der Literatur „Blind Cliffwalk“, Schaul u. a. 2016). Der Speicher enthält vorab alle 2^L Aktionsfolgen, also 2^(L+1) − 2 Übergänge. Der Agent
handelt nicht, er lernt nur.

## Methodik

- **Linearer Lerner:** ein Gewicht je Feld und Aktion plus Konstante, Schrittweite 0,25, ein Übergang je Lernschritt.
- **Kleines Netz:** 32 Einheiten, Huber-Verlust, Adam, Stapel 32, Zielnetz alle 50 Lernschritte, beide Seiten geschichtet gezogen.
- **Die eine Änderung:** Übergänge mit Wahrscheinlichkeit proportional zu (|Fehler| + 0,001)^0,6 ziehen statt gleichverteilt; im Netz mit
  Gewichten (β von 0,4 auf 1).
- **Maß:** Lernschritte, bis der mittlere quadratische Fehler gegen die wahren Werte unter 0,001 liegt (geprüft alle 20 Lernschritte).
- **Messreihen:** 50 gepaarte Läufe (Nummern 50 bis 99), gespeichert in `prp_daten.json`; neu rechnen mit `python tools/prp_erzeugen.py`.
  Zufall: SplitMix64.

## Befunde (gemessen)

Lernschritte bis zur Schwelle, Median über 50 Läufe, **gleichverteilt / nach Fehlergröße** (Faktor):

| Lerner | 6 Felder | 9 Felder | 12 Felder |
|---|---|---|---|
| linear | 1.280 / 500 (2,56) | 9.680 / 2.620 (3,69) | 80.360 / 17.850 (4,50) |
| Netz, Lernrate 0,003 | 300 / 300 (1,00) | 640 / 520 (1,23) | 4.560 / 1.500 (3,04) |
| Netz, Lernrate je Seite abgestimmt | 280 / 300 (0,93) | 640 / 520 (1,23) | 4.560 / 1.640 (2,78) |

- Beim linearen Lerner wächst der Vorsprung mit der Länge: Faktor 2,6 bis 4,5.
- Beim Netz bringt die Priorität im kurzen Gang nichts; je Seite abgestimmt ist sie dort in 24 von 50 Läufen langsamer und in 6 schneller (Median
  300 gegen 280). Im langen Gang spart sie deutlich.
- Die Lernschritte von linearem Lerner und Netz sind nicht vergleichbar (ein Übergang gegen 32 je Schritt).
- Die Abstimmung wählte die Lernrate je Seite auf zehn eigenen Läufen (1000 bis 1009) aus 0,0003, 0,001, 0,003 und 0,01.

## Ehrliche Grenzen

- Der Speicher ist vorab gefüllt. Ob die Priorität hilft, wenn der Agent den Erfolg erst selbst finden muss, ist hier nicht gemessen.
- Die Belohnungen sind ohne Rauschen.
- Faktoren gelten für diese Längen, Lerner und Einstellungen.
- Schaul u. a. berichten auf diesem Gang (bis 16 Felder) Beschleunigungen um Größenordnungen. In diesem Nachbau sind es bis 12 Felder
  Faktoren bis 4,5; woher der Unterschied kommt, ist nicht geklärt.

## Verifikation

98 Tests.

- **Orakel** (`tests/test_oracle_priorisiertes_replay.py`): wahre Werte gegen Value Iteration, Speicher gegen rekursive Aufzählung, Ziehung gegen
  eine einfache Schleife.
- **Bausteine** (`tests/test_algorithm.py`): Handbeispiel zur Priorität, Gradient gegen numerische Ableitung, α = 0 gleich gleichverteilt,
  Wiederholbarkeit.
- **Aussagen** (`tests/test_claims.py`): jede Zahl der Tabelle aus `prp_daten.json` nachgerechnet, dazu kurze echte Läufe.
- **Oberfläche:** AppTest für jede Länge und jeden Lerner, jeden Knopf, Presets, Permalink, Layout und Footer.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `prp_kern.py` | Ziehregeln, linearer Lerner, Netz |
| `rb_netz.py`, `rb_rng.py` | kleines Netz mit Adam und SplitMix64-Zufall, gleich in allen Stücken der Linie |
| `prp_welt.py` | Gang, Speicher, wahre Werte |
| `prp_lauf.py` | ein Lauf als Anzeigedaten |
| `prp_evaluation.py` | Kennzahlen und Verdikt aus den gespeicherten Läufen |
| `prp_daten.json`, `tools/prp_erzeugen.py` | gespeicherte Messreihen und ihr Erzeuger |
| `prp_visualization.py`, `prp_layout.py`, `prp_presets.py`, `prp_pdf_export.py` | Abbildungen, fester Kopf, Presets und Permalink, PDF |
| `prp_constants.py` | Einstellungen und Farben |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

- Die rangbasierte Fassung der Priorität aus Schaul u. a.
- Die übrigen Bausteine der Linie (Double DQN, n-Schritt-Ziele, Dueling): je ein eigenes Stück.

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 13621
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
