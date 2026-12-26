"""TabuCol (Hertz, de Werra 1987): feste Terminzahl k, Zahl der Konfliktkanten minimieren.

Einstellung aus der Literatur, nicht abgestimmt: Tabudauer = Zufall 0 .. 9 + 0,6 · Zahl der Klausuren in Konflikt
(so bei Moalic und Gondran, arXiv 1401.2184, die diese Einstellung Galinier und Hao 1999 zuschreiben). Je Iteration werden alle Züge (Klausur in Konflikt,
anderer Termin) bewertet; der beste nicht tabuisierte Zug wird ausgeführt, ein tabuisierter nur, wenn er den bisher besten
Wert unterbietet (Aspiration). Gleichstand: Zufall. Abbruch bei 0 Konflikten oder nach `max_iter` Iterationen."""

import numpy as np

GROSS = 10 ** 9
TABU_L = 10
TABU_ALPHA = 0.6


def gamma_matrix(adj, plan, k):
    """gamma[v, c] = Zahl der Nachbarn von v im Termin c."""
    n = len(adj)
    g = np.zeros((n, k), dtype=np.int64)
    for v in range(n):
        for u in adj[v]:
            g[v, plan[u]] += 1
    return g


def konflikte_aus_gamma(gamma, plan):
    """Konfliktkanten = (Summe der Nachbarn im eigenen Termin) ÷ 2."""
    p = np.asarray(plan)
    return int(gamma[np.arange(len(p)), p].sum()) // 2


def zug_deltas(gamma, plan):
    """Klausuren in Konflikt und Delta-Matrix: delta[j, c] = Änderung der Konfliktkanten, wenn Klausur kv[j] nach c geht
    (eigener Termin: GROSS)."""
    p = np.asarray(plan)
    eigen = gamma[np.arange(len(p)), p]
    kv = np.flatnonzero(eigen > 0)
    delta = gamma[kv] - eigen[kv][:, None]
    delta[np.arange(len(kv)), p[kv]] = GROSS
    return kv, delta


def zug_waehlen(kv, delta, tabu, it, f, best_f, rng):
    """Bester erlaubter Zug: nicht tabu (tabu[v, c] < it) oder Aspiration (f + delta < best_f); Gleichstand per Zufall.
    Rückgabe (v, c, delta) oder None, wenn kein Zug erlaubt ist."""
    erlaubt = (tabu[kv] < it) | (f + delta < best_f)
    d = np.where(erlaubt, delta, GROSS)
    m = int(d.min()) if d.size else GROSS
    if m >= GROSS:
        return None
    ii, cc = np.nonzero(d == m)
    j = rng.below(len(ii))
    return int(kv[ii[j]]), int(cc[j]), m


def tabudauer(rng, zahl_in_konflikt, L=TABU_L, alpha=TABU_ALPHA):
    """Wie viele Iterationen der Rückweg verboten bleibt: Zufall 0 .. L-1 + alpha · Zahl der Klausuren in Konflikt."""
    return rng.below(L) + int(alpha * zahl_in_konflikt)


def zug_ausfuehren(adj, plan, gamma, v, c):
    """Klausur v nach Termin c verlegen und gamma nachführen; Rückgabe der alte Termin."""
    alt = int(plan[v])
    plan[v] = c
    for u in adj[v]:
        gamma[u, alt] -= 1
        gamma[u, c] += 1
    return alt


def tabucol(adj, k, start, rng, max_iter):
    """Rückgabe (bester Plan, Konfliktkanten, Iterationen, bewertete Züge)."""
    n = len(adj)
    plan = np.array(start, dtype=np.int64)
    if n == 0 or k < 1:
        return list(start), 0, 0, 0
    gamma = gamma_matrix(adj, plan, k)
    f = konflikte_aus_gamma(gamma, plan)
    best_f, best = f, plan.copy()
    tabu = np.zeros((n, k), dtype=np.int64)
    bewertet = 0
    it = 0
    while f > 0 and it < max_iter and k > 1:
        it += 1
        kv, delta = zug_deltas(gamma, plan)
        bewertet += len(kv) * (k - 1)
        zug = zug_waehlen(kv, delta, tabu, it, f, best_f, rng)
        if zug is None:
            continue
        v, c, m = zug
        alt = zug_ausfuehren(adj, plan, gamma, v, c)
        f += m
        tabu[v, alt] = it + tabudauer(rng, len(kv))
        if f < best_f:
            best_f, best = f, plan.copy()
    return [int(x) for x in best], best_f, it, bewertet


def senke_k(adj, plan, k_neu):
    """Plan mit mehr Terminen auf k_neu Termine: jede Klausur mit Termin >= k_neu in den Termin mit den wenigsten
    Nachbarn (unter k_neu; Gleichstand: der kleinste)."""
    plan = list(plan)
    for v in range(len(plan)):
        if plan[v] >= k_neu:
            zahl = [0] * k_neu
            for u in adj[v]:
                if plan[u] < k_neu:
                    zahl[plan[u]] += 1
            plan[v] = int(np.argmin(zahl))
    return plan


def tabucol_min_k(adj, start_plan, untere_schranke, rng, max_iter):
    """Von einem konfliktfreien Plan aus k schrittweise senken, bis TabuCol scheitert oder k die untere Schranke erreicht.
    Rückgabe (kleinstes k mit 0 Konflikten, Plan, Summe Iterationen, Summe Bewertungen, Versuche)."""
    best_k = max(start_plan) + 1 if len(start_plan) else 0
    best = list(start_plan)
    its = bew = versuche = 0
    while best_k > max(1, untere_schranke):
        k = best_k - 1
        p, f, it, ev = tabucol(adj, k, senke_k(adj, best, k), rng, max_iter)
        its += it
        bew += ev
        versuche += 1
        if f == 0:
            best_k, best = k, p
        else:
            break
    return best_k, best, its, bew, versuche
