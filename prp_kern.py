"""Lernen aus dem vorab gefüllten Speicher: linear (ein Übergang je Lernschritt) und kleines Netz (Stapel 32), gleichverteilt oder nach Fehlergröße
gezogen. Alle Rechnungen für S Läufe gleichzeitig.

Zurück kommt je Lauf: `schritte` (Lernschritte bis zur Schwelle, sonst die volle Zahl), `treffer` (wie oft der belohnte Übergang gezogen wurde),
`ziehungen` (wie oft überhaupt), `kurve` (Fehler alle 20 Schritte) und `prio` (Prioritäten am Ende)."""

import numpy as np

import prp_constants as C
import prp_welt as W
import rb_netz as netze
import rb_rng as rng


def ziehe(prio, u):
    """Proportionale Ziehung je Lauf: prio (S, N), u (S, B) in [0, 1) -> Indizes (S, B) und die Summen (S, 1)."""
    S, N = prio.shape
    kum = np.cumsum(prio, axis=1)
    reihe = np.arange(S)[:, None]
    flach = (kum / kum[:, -1:] + reihe).ravel()
    j = np.searchsorted(flach, (u + reihe).ravel(), side="right").reshape(u.shape) - reihe * N
    return np.clip(j, 0, N - 1), kum[:, -1:]


def prioritaet(delta, alpha=C.ALPHA, zusatz=C.ZUSATZ):
    return (np.abs(delta) + zusatz) ** alpha


def linear(L: int, prio_an: bool, laeufe, budget: int = C.LINEAR["budget"], lr: float = C.LINEAR["lr"], grundwert: int = C.GRUNDWERT,
           alpha: float = C.ALPHA) -> dict:
    """Ein Gewicht je Feld und Aktion plus Konstante, ein Übergang je Lernschritt, keine Gewichtskorrektur."""
    w = W.klippengang(L)
    laeufe = np.asarray(laeufe, dtype=np.int64)
    S = len(laeufe)
    reihe = np.arange(S)
    X = np.concatenate([np.eye(L), np.ones((L, 1))], axis=1)
    G = 0.1 * np.stack([W.normal(grundwert, int(lauf), 2 * (L + 1)) for lauf in laeufe]).reshape(S, L + 1, 2)
    prio = np.ones((S, w.N))
    fertig = np.full(S, -1, dtype=np.int64)
    treffer, ziehungen = np.zeros(S, dtype=np.int64), np.zeros(S, dtype=np.int64)
    kurve = []
    for t in range(budget):
        u = rng.uniform(grundwert, rng.STROM_STICHPROBE, laeufe, t)
        j = ziehe(prio, u[:, None])[0][:, 0] if prio_an else (u * w.N).astype(np.int64)
        offen = fertig < 0
        treffer += offen & (j == w.belohnt)
        ziehungen += offen
        q_folge = np.einsum("sf,sfa->sa", X[w.s2[j]], G)
        soll = w.r[j] + w.gamma * q_folge.max(axis=1) * (1.0 - w.fertig[j])
        delta = soll - np.einsum("sf,sf->s", X[w.s[j]], G[reihe, :, w.a[j]])
        G[reihe, :, w.a[j]] += lr * delta[:, None] * X[w.s[j]]
        if prio_an:
            prio[reihe, j] = prioritaet(delta, alpha)
        if (t + 1) % C.PRUEFE_ALLE == 0:
            Q = np.einsum("nf,sfa->sna", X, G)
            fehler = ((Q - w.wahr[None]) ** 2).mean(axis=(1, 2))
            kurve.append(fehler)
            fertig = np.where((fertig < 0) & (fehler < C.SCHWELLE), t + 1, fertig)
            if (fertig >= 0).all():
                break
    return {"schritte": np.where(fertig < 0, budget, fertig), "treffer": treffer, "ziehungen": ziehungen, "kurve": np.array(kurve).T,
            "prio": prio}


def netz(L: int, prio_an: bool, laeufe, lr: float = C.NETZ["lr"], budget: int = C.NETZ["budget"], grundwert: int = C.GRUNDWERT,
         alpha: float = C.ALPHA) -> dict:
    """DQN mit Zielnetz auf dem vorab gefüllten Speicher. Beide Seiten ziehen geschichtet (ein Zug je 32stel); mit Priorität gleichen
    Gewichte (β von 0,4 auf 1 über die volle Schrittzahl) die schiefe Ziehung teilweise aus."""
    w = W.klippengang(L)
    k = C.NETZ
    batch, H, ziel_alle, beta0 = k["batch"], k["H"], k["ziel_alle"], k["beta0"]
    laeufe = np.asarray(laeufe, dtype=np.int64)
    S = len(laeufe)
    reihe = np.arange(S)[:, None]
    X = np.eye(L)
    alle = np.broadcast_to(X, (S, L, L))
    online = netze.Netz(S, L, 2, H, grundwert, laeufe)
    ziel = online.kopie()
    adam = netze.Adam(online.p)
    prio = np.ones((S, w.N))
    fertig = np.full(S, -1, dtype=np.int64)
    treffer, ziehungen = np.zeros(S, dtype=np.int64), np.zeros(S, dtype=np.int64)
    kurve = []
    for t in range(budget):
        u = rng.uniform(grundwert, rng.STROM_STICHPROBE, laeufe[:, None], (t * 64 + np.arange(batch))[None, :])
        zug = (np.arange(batch)[None, :] + u) / batch
        if prio_an:
            j, summe = ziehe(prio, zug)
            beta = beta0 + (1.0 - beta0) * t / budget
            gewicht = (w.N * prio[reihe, j] / summe) ** (-beta)
            gewicht = gewicht / gewicht.max(axis=1, keepdims=True)
        else:
            j, gewicht = (zug * w.N).astype(np.int64), None
        offen = fertig < 0
        treffer += offen * (j == w.belohnt).sum(axis=1)
        ziehungen += offen * batch
        q_folge = ziel.vor(X[w.s2[j]])[0]
        soll = w.r[j] + w.gamma * q_folge.max(axis=2) * (1.0 - w.fertig[j])
        q, c = online.vor(X[w.s[j]])
        aj = w.a[j][:, :, None]
        delta = np.take_along_axis(q, aj, axis=2)[:, :, 0] - soll
        g = np.clip(delta, -1.0, 1.0) / batch
        if gewicht is not None:
            g = g * gewicht
        dQ = np.zeros_like(q)
        np.put_along_axis(dQ, aj, g[:, :, None], axis=2)
        adam.schritt(online.p, online.rueck(c, dQ), lr)
        if prio_an:
            prio[reihe, j] = prioritaet(delta, alpha)
        if t % ziel_alle == 0:
            ziel.uebernimm(online)
        if (t + 1) % C.PRUEFE_ALLE == 0:
            Q = online.vor(alle)[0]
            fehler = ((Q - w.wahr[None]) ** 2).mean(axis=(1, 2))
            kurve.append(fehler)
            fertig = np.where((fertig < 0) & (fehler < C.SCHWELLE), t + 1, fertig)
            if (fertig >= 0).all():
                break
    return {"schritte": np.where(fertig < 0, budget, fertig), "treffer": treffer, "ziehungen": ziehungen, "kurve": np.array(kurve).T,
            "prio": prio}


def lerne(lerner: str, L: int, prio_an: bool, laeufe, **wahl) -> dict:
    return (linear if lerner == "linear" else netz)(L, prio_an, laeufe, **wahl)
