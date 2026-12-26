"""Abstandskosten nach Carter: Reihenfolge der Termine und Lokalsuche über konfliktfreie Pläne.

Zwei Klausuren mit w gemeinsamen Personen im Abstand d = 1 .. 5 Termine kosten w · 2^(5-d) (16, 8, 4, 2, 1; so bei Aslan,
arXiv 2306.00534, auf den Instanzen nach Carter, Laporte, Lee 1996). Die Termine bilden eine Kette ohne Tage und Wochenenden (Vereinfachung).
Lokalsuche: Simulated Annealing über zwei Züge, die einen konfliktfreien Plan konfliktfrei lassen: Verschieben einer Klausur
in einen Termin ohne Nachbarn und Kempe-Tausch (eine zusammenhängende Kette zweier Termine tauscht ihre Termine)."""

import itertools
import math

import numpy as np

from klp_belegung import CARTER

_TAB = np.array([0, 16, 8, 4, 2, 1, 0], dtype=np.int64)
T_ENDE = 0.01  # Endtemperatur der Abkühlung


def cw(d):
    """Kosten je gemeinsamer Person im Abstand d (Termine); 0 für d = 0 und d > 5."""
    return CARTER.get(abs(int(d)), 0)


def carter_summe(W, plan):
    """Carter-Kosten aus den Gewichten W (Summe über alle Klausurpaare w · Kosten des Abstands)."""
    p = np.asarray(plan, dtype=np.int64)
    D = np.minimum(np.abs(p[:, None] - p[None, :]), 6)
    return int((W * _TAB[D]).sum()) // 2


def klassen_gewichte(W, plan, k):
    """B[a, b] = Zahl gemeinsamer Personen zwischen den Klausuren in Termin a und in Termin b."""
    p = np.asarray(plan)
    M = np.zeros((len(p), k), dtype=np.int64)
    M[np.arange(len(p)), p] = 1
    return M.T @ W @ M


def reihenfolge_kosten(B, perm):
    """Carter-Kosten, wenn Klasse a in Termin perm[a] liegt."""
    q = np.asarray(perm, dtype=np.int64)
    D = np.minimum(np.abs(q[:, None] - q[None, :]), 6)
    return int((B * _TAB[D]).sum()) // 2


def reihenfolge_lokalsuche(B, k, rng, neustarts=20):
    """Tausch-Lokalsuche über die Zuordnung Klasse -> Termin mit Neustarts (beste gefundene, nicht beweisbar beste)."""
    best, bc = None, None
    for _ in range(neustarts):
        q = list(range(k))
        rng.shuffle(q)
        c = reihenfolge_kosten(B, q)
        besser = True
        while besser:
            besser = False
            for a in range(k):
                for b in range(a + 1, k):
                    q[a], q[b] = q[b], q[a]
                    c2 = reihenfolge_kosten(B, q)
                    if c2 < c:
                        c, besser = c2, True
                    else:
                        q[a], q[b] = q[b], q[a]
        if bc is None or c < bc:
            best, bc = list(q), c
    return best, bc


def beste_reihenfolge(W, plan, k, rng, neustarts=20, aufzaehlen_bis=7):
    """Die Klassen eines Plans (Termin-Inhalte) auf die k Termine verteilen: bis k = aufzaehlen_bis alle k! Zuordnungen
    (dann beweisbar die beste), sonst Tausch-Lokalsuche. Rückgabe (neuer Plan, Kosten, exakt?)."""
    if k <= 1:
        return list(plan), carter_summe(W, plan), True
    B = klassen_gewichte(W, plan, k)
    if k <= aufzaehlen_bis:
        best = list(min(itertools.permutations(range(k)), key=lambda q: (reihenfolge_kosten(B, q), q)))
        exakt = True
    else:
        best, _ = reihenfolge_lokalsuche(B, k, rng, neustarts)
        exakt = False
    neu = [best[c] for c in plan]
    return neu, carter_summe(W, neu), exakt


def gedraengt(plan):
    """„Farbe = Termin“: die Klassen einer Färbung belegen die ersten Termine 0 .. Farbzahl-1, weitere Termine bleiben leer."""
    return [int(c) for c in plan]


def kempe_kette(adj, plan, v, b):
    """Zusammenhängende Menge der Klausuren in den Terminen plan[v] und b, die v enthält."""
    a = plan[v]
    gesehen = {v}
    stapel = [v]
    while stapel:
        x = stapel.pop()
        for u in adj[x]:
            if u not in gesehen and plan[u] in (a, b):
                gesehen.add(u)
                stapel.append(u)
    return gesehen


def delta_verschieben(W, adj, plan, v, b):
    """Kostenänderung, wenn Klausur v in Termin b geht (nur zulässig, wenn kein Nachbar in b liegt)."""
    return sum(W[v][u] * (cw(b - plan[u]) - cw(plan[v] - plan[u])) for u in adj[v])


def delta_kempe(W, adj, plan, kette, a, b):
    """Kostenänderung des Kempe-Tauschs der Kette zwischen den Terminen a und b (Termine a ↔ b in der Kette). Paare innerhalb
    der Kette behalten ihren Abstand |a - b|; es zählen nur Paare mit einem Ende außerhalb."""
    d = 0
    for x in kette:
        neu = b if plan[x] == a else a
        for u in adj[x]:
            if u not in kette:
                d += W[x][u] * (cw(neu - plan[u]) - cw(plan[x] - plan[u]))
    return d


def temperatur(t0, schritt, budget, t1=T_ENDE):
    """Geometrische Abkühlung von t0 auf t1 über das Budget."""
    return t0 * (t1 / t0) ** (schritt / max(1, budget - 1))


def annehmen(d, T, rng):
    """Metropolis-Regel: Verbesserung oder Gleichstand immer, Verschlechterung d > 0 mit Wahrscheinlichkeit exp(-d / T).
    Zieht nur bei d > 0 eine Zufallszahl."""
    return d <= 0 or rng.random() < math.exp(-d / T)


def startwert_temperatur(kosten, n, faktor):
    """T0 = max(1, Faktor · Kosten des Startplans ÷ Zahl der Klausuren)."""
    return max(1.0, faktor * kosten / max(1, n))


def carter_ls(W, adj, plan, k, rng, budget, t0_faktor=0.2, kempe_anteil=0.5):
    """Simulated Annealing auf den Carter-Kosten, nur konfliktfreie Pläne. Budget in Bewertungen (eine je vorgeschlagenem
    Zug; ein Verschieben in einen Termin mit Nachbarn wird verworfen und zählt mit). Rückgabe (bester Plan, Kosten,
    angenommene Züge)."""
    n = len(plan)
    p = [int(x) for x in plan]
    cur = carter_summe(W, p)
    best, bc = list(p), cur
    if k < 2 or n == 0:
        return best, bc, 0
    t0 = startwert_temperatur(cur, n, t0_faktor)
    W = np.asarray(W).tolist()  # Python-Listen: Einzelzugriffe in der Zugschleife sind so deutlich schneller als auf numpy
    angenommen = 0
    for schritt in range(budget):
        T = temperatur(t0, schritt, budget)
        v = rng.below(n)
        b = rng.below(k - 1)
        if b >= p[v]:
            b += 1
        if rng.random() < kempe_anteil:
            a = p[v]
            kette = kempe_kette(adj, p, v, b)
            d = delta_kempe(W, adj, p, kette, a, b)
            if annehmen(d, T, rng):
                for x in kette:
                    p[x] = b if p[x] == a else a
                cur += d
                angenommen += 1
        else:
            if any(p[u] == b for u in adj[v]):
                continue
            d = delta_verschieben(W, adj, p, v, b)
            if annehmen(d, T, rng):
                p[v] = b
                cur += d
                angenommen += 1
        if cur < bc:
            bc, best = cur, list(p)
    return best, bc, angenommen
