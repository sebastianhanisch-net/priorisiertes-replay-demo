"""Plotly-Figuren. Alle Achsen sind fest (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import plotly.graph_objects as go

import prp_constants as C
import prp_lauf as LA


def _fest(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_gang(L: int) -> go.Figure:
    """Der Gang: L Felder nacheinander, hinter dem letzten die Belohnung; von jedem Feld führt ein falscher Griff hinaus."""
    fig = go.Figure()
    for f in range(L + 1):
        farbe = C.FARBE_ZIEL if f == L else C.FARBE_FELD
        fig.add_shape(type="rect", x0=f + 0.55, x1=f + 1.45, y0=0, y1=1, line_width=0, fillcolor=farbe, layer="below")
    for f in range(L):
        fig.add_annotation(x=f + 1, y=0.5, text=str(f + 1), showarrow=False, font=dict(size=13, color="#555555"))
    fig.add_annotation(x=L + 1, y=0.5, text="🎁", showarrow=False, font=dict(size=18))
    fig.add_trace(go.Scatter(x=list(range(1, L + 2)), y=[0.5] * (L + 1), mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    fig.update_xaxes(range=[0.4, L + 1.6], visible=False)
    fig.update_yaxes(range=[0, 1], visible=False)
    fig.update_layout(height=55, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, plot_bgcolor="rgba(0,0,0,0)")
    return _fest(fig)


def build_fehler(gleich: dict, prio: dict) -> go.Figure:
    """Q-Fehler über die Lernschritte (beide Achsen logarithmisch), mit der Schwelle."""
    fig = go.Figure()
    for lauf, farbe, name in ((gleich, C.FARBE_GLEICH, "gleichverteilt gezogen"), (prio, C.FARBE_PRIO, "nach Fehlergröße gezogen")):
        fig.add_trace(go.Scatter(x=lauf["x"], y=lauf["fehler"], mode="lines", name=name, line=dict(color=farbe, width=3),
                                 hovertemplate="%{x} Lernschritte: Fehler %{y:.2g}<extra></extra>"))
    ende = max(gleich["x"][-1], prio["x"][-1])
    fig.add_hline(y=C.SCHWELLE, line=dict(color=C.FARBE_SCHWELLE, dash="dash"), annotation_text="Schwelle 0,001",
                  annotation_position="bottom left")
    tief = min(min(gleich["fehler"]), min(prio["fehler"]), C.SCHWELLE)
    hoch = max(max(gleich["fehler"]), max(prio["fehler"]), C.SCHWELLE)
    fig.update_xaxes(title_text="Lernschritte (logarithmisch)", type="log", range=[math.log10(C.PRUEFE_ALLE), math.log10(ende) + 0.02])
    fig.update_yaxes(title_text="Fehler der Schätzung (logarithmisch)", type="log", range=[math.log10(tief) - 0.15, math.log10(hoch) + 0.15])
    fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22), separators=",.",
                      plot_bgcolor="rgba(0,0,0,0)")
    return _fest(fig)


def build_prioritaeten(lauf: dict) -> go.Figure:
    """Wie viele Übergänge am Ende welche Priorität haben; der belohnte ist markiert."""
    grenzen = LA.PRIO_KLASSEN
    mitten = [float(math.sqrt(grenzen[i] * grenzen[i + 1])) for i in range(len(grenzen) - 1)]
    fig = go.Figure(go.Bar(x=[math.log10(m) for m in mitten], y=lauf["prio_klassen"], marker_color=C.FARBE_PRIO, name="Übergänge",
                           customdata=mitten, hovertemplate="Priorität etwa %{customdata:.3g}: %{y} Übergänge<extra></extra>"))
    x = math.log10(max(lauf["prio_belohnt"], grenzen[0]))
    fig.add_vline(x=x, line=dict(color=C.FARBE_ZIEL, width=3), annotation_text="der belohnte Übergang")
    marken = [0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
    fig.update_xaxes(title_text="Priorität (logarithmisch)", tickvals=[math.log10(m) for m in marken],
                     ticktext=[str(m).replace(".", ",") for m in marken], range=[math.log10(grenzen[0]), math.log10(grenzen[-1])])
    fig.update_yaxes(title_text="Übergänge", type="log")
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), showlegend=False, separators=",.", plot_bgcolor="rgba(0,0,0,0)")
    return _fest(fig)
