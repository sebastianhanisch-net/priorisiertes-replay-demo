"""Was lohnt sich nochmal zu lernen? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)

import streamlit as st

import prp_constants as C
import prp_evaluation as E
import prp_lauf as LA
import prp_welt as W
from prp_layout import dunkles_design, kopf_css
from prp_pdf_export import build_pdf
from prp_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from prp_visualization import build_fehler, build_gang, build_prioritaeten

modul_frisch.aktualisieren(__file__)

st.set_page_config(page_title="Was lohnt sich nochmal zu lernen? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _daten():
    return E.lade_daten()


@st.cache_data(show_spinner="Zwei Läufe werden gerechnet (kann eine Weile dauern) ...", max_entries=30)
def _live(lerner: str, L: int, seed: int) -> tuple:
    return LA.ein_lauf(lerner, L, False, seed), LA.ein_lauf(lerner, L, True, seed)


daten = _daten()

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎟️ Was lohnt sich nochmal zu lernen?")
st.markdown(
    """
Ein Kommissionierautomat muss mehrere Griffe hintereinander richtig setzen. Ein falscher Griff bricht den Versuch ab, eine **Belohnung** gibt es
nur, wenn alle stimmen. Die Versuche liegen schon in einem **Speicher**, und darin führt genau **ein** Übergang zur Belohnung. Gelernt wird aus
Stichproben. **Priorisiertes Replay** zieht die Übergänge öfter, bei denen die Schätzung stark daneben liegt. Weiter unten: die **Kernfrage**,
**Wer wird gezogen?** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert das Ziehen nach Fehlergröße", expanded=True):
    st.markdown(
        """
1. Jeder Übergang im Speicher ist ein Griff: Feld, Aktion, Belohnung, nächstes Feld. Bei L Feldern sind es 2^(L+1) − 2 Übergänge.
2. Gelernt wird Schritt für Schritt: einen Übergang ziehen, den **Fehler** der Schätzung an ihm ausrechnen, die Schätzung verschieben.
3. **Gleichverteilt** ist jeder Übergang gleich wahrscheinlich. **Nach Fehlergröße** ist die Wahrscheinlichkeit proportional zur **Priorität**
   (Fehlerbetrag + 0,001)^0,6. Neue Übergänge starten mit Priorität 1.

**Ein Beispiel:** bei drei Feldern sind es 14 Übergänge, einer mit Belohnung. Gleichverteilt trifft ihn im Mittel jede 14. Ziehung. Haben die 13
anderen den Fehler 0 und der belohnte den Fehler 1, ist seine Priorität 1,001 gegen je 0,016, und er wird in **83 %** der Ziehungen getroffen.
"""
    )

st.caption("🔗 Die Adresszeile spiegelt die Einstellungen wider: kopieren, um einen Fall zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    L = st.radio("Länge des Gangs (Felder)", C.LAENGEN, horizontal=True, key="laenge_wahl")
    lerner = st.radio("Lerner", C.LERNER, horizontal=True, key="lerner_wahl", format_func=C.LERNER_NAMEN.get,
                      help="Linear: ein Gewicht je Feld und Aktion, ein Übergang je Lernschritt. Netz: 32 Einheiten, 32 Übergänge je Lernschritt.")
    seed = st.number_input("Zufalls-Seed", 1, C.SEED_MAX, key="seed_input", step=1, help="Nummer des Laufs; er bestimmt alle Würfe.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

sync_query_params({"laenge_wahl": L, "lerner_wahl": lerner, "seed_input": int(seed)})
seed = int(seed)
gang = W.klippengang(L)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.plotly_chart(build_gang(L), width="stretch", key=f"gang_{L}", config={"displayModeBar": False})
st.caption(f"{L} Felder, {E.tausender(gang.N)} Übergänge im Speicher, genau einer mit Belohnung.")

if seed == C.DEFAULT_SEED:
    lauf = tuple(daten["verlauf"][E.schluessel(lerner, L, p)] for p in (False, True))
else:
    gerechnet = st.session_state.setdefault("gerechnet", set())
    if (lerner, L, seed) not in gerechnet and st.button("▶ Diesen Lauf rechnen", key="rechnen", type="primary"):
        gerechnet.add((lerner, L, seed))
    lauf = _live(lerner, L, seed) if (lerner, L, seed) in gerechnet else None

if lauf is None:
    st.info(f"Für den Zufalls-Seed {seed} ist noch nichts gerechnet. Ein Klick rechnet die zwei Läufe. Die Kernfrage unten gilt für 50 Läufe "
            "und steht sofort da.")
else:
    gleich, prio = lauf
    m1, m2 = st.columns(2)
    hilfe = "Lernschritte, bis der mittlere quadratische Fehler der Schätzung zum ersten Mal unter 0,001 liegt (geprüft alle 20 Lernschritte)."
    m1.metric("Gleichverteilt gezogen", E.lauf_text(gleich["schritte"], lerner), help=hilfe)
    m2.metric("Nach Fehlergröße gezogen", E.lauf_text(prio["schritte"], lerner),
              delta=E.differenz_text(gleich["schritte"], prio["schritte"], lerner), delta_color="inverse", help=hilfe)
    st.caption(f"Dieser eine Lauf (Zufalls-Seed {seed}). Die Aussage über 50 Läufe steht bei der Kernfrage.")
    st.plotly_chart(build_fehler(gleich, prio), width="stretch", key=f"fehler_{lerner}_{L}_{seed}", config={"displayModeBar": False})
    st.caption("Fehler der Schätzung: mittlere quadratische Abweichung von den wahren Werten über alle Felder und beide Aktionen.")

st.download_button("📄 Ergebnis als PDF", data=build_pdf(daten, lerner, L), file_name="priorisiertes_replay.pdf", mime="application/pdf")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel spart die Priorität?")
art, text = E.verdikt(daten, lerner, L)
getattr(st, art)(text)


def _tabelle(teil: str, welcher: str) -> str:
    zeilen = ["| Felder | gleichverteilt | nach Fehlergröße | Faktor |", "|---|---|---|---|"]
    for laenge in C.LAENGEN:
        v = E.vergleich(daten, welcher, laenge, teil)
        zeilen.append(f"| {laenge} | {E.tausender(v['gleich'])} | {E.tausender(v['prio'])} | {E.komma(v['faktor'], 2)} |")
    return "\n".join(zeilen)


st.markdown("**Lernschritte bis zur Schwelle, Median über 50 Läufe.**")
st.markdown("Linearer Lerner, Schrittweite 0,25\n\n" + _tabelle("tabelle", "linear"))
st.markdown("Kleines Netz, Lernrate 0,003\n\n" + _tabelle("tabelle", "netz"))
abgestimmt = ", ".join(
    f"{n} Felder: {E.komma(E.vergleich(daten, 'netz', n, 'abgestimmt')['faktor'], 2)}" for n in C.LAENGEN
)
st.caption(f"Ein linearer Lernschritt nimmt einen Übergang, ein Netz-Lernschritt 32: Die beiden Tabellen sind nicht gegeneinander vergleichbar. "
           f"Wählt man die Lernrate des Netzes je Seite eigens (auf zehn anderen Läufen), sind die Faktoren {abgestimmt}.")

st.markdown("---")

# --- Wer wird gezogen ----------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔍 Wer wird gezogen?")
if lauf is None:
    st.info("Nach dem Rechnen des Laufs steht hier, wie oft der belohnte Übergang gezogen wurde.")
else:
    st.markdown("**Wie oft wurde der eine belohnte Übergang gezogen?** In diesem Lauf, bis zur Schwelle (oder bis zur Obergrenze):")
    z1, z2, z3 = st.columns(3)
    z1.metric("Rechnerisch", f"1 von {E.tausender(gang.N)}", help="Anteil bei reiner Gleichverteilung: ein Übergang unter allen im Speicher.")
    z2.metric("Gleichverteilt", E.anteil_text(gleich["treffer"], gleich["ziehungen"]))
    z3.metric("Nach Fehlergröße", E.anteil_text(prio["treffer"], prio["ziehungen"]))
    st.plotly_chart(build_prioritaeten(prio), width="stretch", key=f"prio_{lerner}_{L}_{seed}", config={"displayModeBar": False})
    st.caption("Prioritäten aller Übergänge am Ende des priorisierten Laufs. Nie gezogene Übergänge stehen noch bei der Startpriorität 1.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das heißt |
|---|---|
| **Der Speicher ist vorab gefüllt** | Alle Versuche liegen schon vor, auch der eine erfolgreiche. Ob die Priorität hilft, wenn der Agent ihn erst selbst finden muss, misst die Demo nicht. |
| **Belohnungen ohne Rauschen** | Ein großer Fehler heißt hier: Die Schätzung liegt weit vom momentanen Lernziel entfernt. Bei zufälligen Belohnungen könnte er auch nur Zufall sein. |
| **Verzerrung nur teilweise ausgeglichen** | Im Netz wächst der Ausgleich β von 0,4 auf 1 über 30.000 Lernschritte; die gezeigten Läufe sind meist viel früher fertig. |
| **Eine Einstellung** | Schrittweite bzw. Lernrate, α = 0,6 und die Schwelle 0,001 sind fest. Andere Werte ändern die Zahlen. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben** ist ein Speicher mit $N = 2^{L+1}-2$ Übergängen (Feld, Aktion, Belohnung, nächstes Feld) aller Folgen eines Gangs mit $L$ Feldern.
**Gesucht** ist eine Schätzung $Q(s,a)$ der künftigen, abgezinsten Belohnung. Die wahren Werte sind $Q^*(s,a) = \gamma^{L-1-s}$ für die
richtige Aktion im Feld $s = 0,\dots,L-1$ und sonst 0.

| Symbol | Bedeutung |
|---|---|
| $L$ | Zahl der Felder |
| $N$ | Zahl der Übergänge im Speicher |
| $\gamma$ | Abzinsung, $\gamma = 1 - 1/L$ |
| $\delta_i$ | Fehler am Übergang $i$: Schätzung minus Lernziel |
| $p_i$ | Priorität des Übergangs $i$ |
| $P(i)$ | Wahrscheinlichkeit, den Übergang $i$ zu ziehen |
| $w_i$, $\beta$ | Gewicht beim Lernen und sein Exponent (nur Netz) |

**Lernziel:** $y_i = r_i + \gamma \max_a Q(s'_i, a)$, ohne zweiten Summanden, wenn der Versuch endet.

**Priorität:** $p_i = (|\delta_i| + 0{,}001)^{\alpha}$ mit $\alpha = 0{,}6$, gesetzt nach jedem Ziehen; Start 1. Gezogen wird mit
$P(i) = p_i / \sum_k p_k$ (gleichverteilt: $P(i) = 1/N$).

**Regeln zum Nachbauen.**
- **Linear:** ein Gewicht je Feld und Aktion plus eine Konstante, Startgewichte normalverteilt mit Streuung 0,1, Schrittweite 0,25, ein Übergang je
  Lernschritt, keine Gewichtung.
- **Netz:** eine gemeinsame Schicht und ein Kopf mit einer zweiten Schicht, je 32 Einheiten (ReLU), Huber-Verlust, Adam, Zielnetz alle 50
  Lernschritte, Stapel 32. Beide Seiten ziehen geschichtet (ein Zug je 32stel). Mit Priorität:
  $w_i = (N\,P(i))^{-\beta}$, geteilt durch das größte Gewicht des Stapels, $\beta$ linear von 0,4 auf 1 über 30.000 Lernschritte.
- **Schwelle:** mittlerer quadratischer Fehler gegen $Q^*$ unter 0,001, geprüft alle 20 Lernschritte.
- **Zufall:** SplitMix64; der Zufalls-Seed ist die Nummer des Laufs, die Tabellen rechnen die Läufe 50 bis 99.

**Literatur.** Schaul, T., Quan, J., Antonoglou, I. und Silver, D. (2016): *Prioritized Experience Replay.* ICLR 2016, arXiv 1511.05952. Dort
heißt dieser Gang „Blind Cliffwalk“; die Arbeit berichtet dort (bis 16 Felder) Beschleunigungen um Größenordnungen. In diesem Nachbau sind es
bis 12 Felder kleinere Faktoren; woher der Unterschied kommt, ist nicht geklärt.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
