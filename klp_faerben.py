"""Färben ohne und mit fester Terminzahl: Greedy (feste Reihenfolge), DSATUR (Brélaz 1979), DSATUR mit k Terminen.

Termin = Farbe: Klausuren mit gemeinsamer Person (Nachbarn im Konfliktgraphen) sollen nicht im selben Termin liegen.
Zufall nur über einen übergebenen SplitMix64-Generator (Gleichstände, Reihenfolgen)."""

import numpy as np


def kleinste_freie_farbe(belegt):
    """Kleinste Farbe 0, 1, 2, … die nicht in `belegt` liegt."""
    c = 0
    while c in belegt:
        c += 1
    return c


def greedy(adj, reihenfolge):
    """Greedy-Färbung: Klausuren in der gegebenen Reihenfolge, jede bekommt den kleinsten Termin ohne Nachbarn."""
    farbe = {}
    for v in reihenfolge:
        farbe[v] = kleinste_freie_farbe({farbe[u] for u in adj[v] if u in farbe})
    return [farbe[v] for v in range(len(adj))]


def greedy_zufall(adj, rng, reihenfolgen=20):
    """Greedy in `reihenfolgen` zufälligen Reihenfolgen; Rückgabe Liste der Terminzahlen und der beste Plan."""
    zahlen, bester = [], None
    for _ in range(reihenfolgen):
        o = list(range(len(adj)))
        rng.shuffle(o)
        p = greedy(adj, o)
        zahlen.append(max(p) + 1 if p else 0)
        if bester is None or zahlen[-1] < max(bester) + 1:
            bester = p
    return zahlen, bester


def dsatur_auswahl(offen, saettigung, restgrad, gleichstand):
    """DSATUR-Regel: größte Sättigung (Zahl verschiedener Termine bei den Nachbarn), dann größter Grad im ungefärbten Rest,
    dann der kleinste Zufallswert aus `gleichstand` (festgelegt je Klausur)."""
    return max(offen, key=lambda u: (saettigung(u), restgrad[u], -gleichstand[u]))


def dsatur(adj, rng):
    """DSATUR ohne Terminvorgabe: jede gewählte Klausur bekommt den kleinsten Termin ohne Nachbarn."""
    n = len(adj)
    gleich = [rng.random() for _ in range(n)]
    farbe = [-1] * n
    nb = [set() for _ in range(n)]
    rest = [len(adj[v]) for v in range(n)]
    offen = set(range(n))
    while offen:
        v = dsatur_auswahl(sorted(offen), lambda u: len(nb[u]), rest, gleich)
        c = kleinste_freie_farbe(nb[v])
        farbe[v] = c
        offen.remove(v)
        for u in adj[v]:
            nb[u].add(c)
            if u in offen:
                rest[u] -= 1
    return farbe


def dsatur_k(adj, k, rng):
    """DSATUR mit fester Terminzahl k: ist kein Termin frei, der Termin mit den wenigsten gefärbten Nachbarn
    (Gleichstand: der kleinste)."""
    n = len(adj)
    gleich = [rng.random() for _ in range(n)]
    farbe = [-1] * n
    zahl = np.zeros((n, k), dtype=np.int64)
    rest = [len(adj[v]) for v in range(n)]
    offen = set(range(n))
    while offen:
        v = dsatur_auswahl(sorted(offen), lambda u: int((zahl[u] > 0).sum()), rest, gleich)
        c = int(np.argmin(zahl[v]))
        farbe[v] = c
        offen.remove(v)
        for u in adj[v]:
            zahl[u, c] += 1
            if u in offen:
                rest[u] -= 1
    return farbe


def konfliktkanten(adj, plan):
    """Zahl der Nachbarpaare im selben Termin (auf dem Konfliktgraphen; der unabhängige Prüfer zählt über die Personen)."""
    return sum(1 for v in range(len(adj)) for u in adj[v] if u > v and plan[u] == plan[v])
