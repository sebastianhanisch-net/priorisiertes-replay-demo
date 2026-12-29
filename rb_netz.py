"""Kleines Netz und Adam in reinem numpy, für S unabhängige Läufe gleichzeitig (Stapel-Achse 0). In allen Stücken der Reihe wortgleich.

Aufbau: Stamm (Eingang -> H, ReLU), darüber entweder ein Q-Kopf (H -> H -> A) oder zwei Ströme (H -> H/2 -> 1 für den Wert des Zustands und
H -> H/2 -> A für die Vorteile der Aktionen; Q = V + A - Mittel(A))."""

import numpy as np

import rb_rng as rng


def _relu(z):
    return np.maximum(z, 0.0)


class Netz:
    def __init__(self, S, n_in, A, H, seed, laeufe, dueling=False):
        self.dueling = dueling
        self.formen = {"stamm": (n_in, H)}
        if dueling:
            self.formen.update({"v1": (H, H // 2), "v2": (H // 2, 1), "a1": (H, H // 2), "a2": (H // 2, A)})
        else:
            self.formen.update({"q1": (H, H), "q2": (H, A)})
        self.p = {}
        for k, (name, (e, a)) in enumerate(sorted(self.formen.items())):
            zaehler = (np.arange(e * a)[None, :] + k * 100000).astype(np.uint64)
            u = rng.uniform(seed, rng.STROM_INIT, np.asarray(laeufe)[:, None], zaehler)
            grenze = np.sqrt(6.0 / e) if name in ("stamm", "q1", "v1", "a1") else np.sqrt(3.0 / e)
            self.p[name + ".W"] = (2.0 * u - 1.0).reshape(S, e, a) * grenze
            self.p[name + ".b"] = np.zeros((S, 1, a))

    def kopie(self):
        o = Netz.__new__(Netz)
        o.dueling, o.formen = self.dueling, self.formen
        o.p = {k: v.copy() for k, v in self.p.items()}
        return o

    def uebernimm(self, anderes):
        self.p = {k: v.copy() for k, v in anderes.p.items()}

    def vor(self, X):
        """X (S, B, n_in) -> Q (S, B, A) und Zwischenspeicher für rueck()."""
        c = {}

        def lin(name, x):
            W, b = self.p[name + ".W"], self.p[name + ".b"]
            c[name] = (x, W)
            return x @ W + b

        h = _relu(lin("stamm", X))
        c["h"] = h
        if self.dueling:
            hv = _relu(lin("v1", h))
            V = lin("v2", hv)
            ha = _relu(lin("a1", h))
            Av = lin("a2", ha)
            c["hv"], c["ha"] = hv, ha
            return V + Av - Av.mean(axis=2, keepdims=True), c
        hq = _relu(lin("q1", h))
        c["hq"] = hq
        return lin("q2", hq), c

    def rueck(self, c, dQ):
        """Gradient zu dQ (Ableitung des Verlusts nach den Q-Werten)."""
        g = {}

        def lin(name, dz):
            x, W = c[name]
            g[name + ".W"] = x.transpose(0, 2, 1) @ dz
            g[name + ".b"] = dz.sum(axis=1, keepdims=True)
            return dz @ W.transpose(0, 2, 1) if name != "stamm" else None

        if self.dueling:
            dV = dQ.sum(axis=2, keepdims=True)
            dA = dQ - dQ.mean(axis=2, keepdims=True)
            dh = lin("v1", lin("v2", dV) * (c["hv"] > 0)) + lin("a1", lin("a2", dA) * (c["ha"] > 0))
        else:
            dh = lin("q1", lin("q2", dQ) * (c["hq"] > 0))
        lin("stamm", dh * (c["h"] > 0))
        return g


class Adam:
    def __init__(self, p):
        self.m = {k: np.zeros_like(v) for k, v in p.items()}
        self.v = {k: np.zeros_like(v) for k, v in p.items()}
        self.t = 0

    def schritt(self, p, g, lr):
        self.t += 1
        a = lr * np.sqrt(1.0 - 0.999 ** self.t) / (1.0 - 0.9 ** self.t)
        for k in p:
            m, v = self.m[k], self.v[k]
            m *= 0.9
            m += 0.1 * g[k]
            v *= 0.999
            v += 0.001 * g[k] * g[k]
            p[k] -= a * m / (np.sqrt(v) + 1e-8)
