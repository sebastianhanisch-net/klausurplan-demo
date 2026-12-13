"""Untere Schranke für die Terminzahl: die Cliquenzahl ω (größte Menge paarweise benachbarter Klausuren).

Jede Klausur einer Clique braucht einen eigenen Termin, also gilt ω ≤ χ. Findet ein Verfahren einen konfliktfreien Plan mit
ω Terminen, ist χ = ω bewiesen. Exakt per Bron–Kerbosch mit Pivot (Tomita) auf Bitmengen; geprüft gegen networkx in den Tests.
CP-SAT (nur im Tabellen-Erzeuger und in den Tests) steht in tools/klp_cpsat.py."""


def _bits(adj):
    return [sum(1 << u for u in a) for a in adj]


def max_clique(adj):
    """Eine größte Clique (aufsteigend sortiert)."""
    nb = _bits(adj)
    best = [0]
    best_set = [0]

    def zaehle(x):
        return bin(x).count("1")

    def bk(r, r_zahl, p, x):
        if p == 0 and x == 0:
            if r_zahl > best[0]:
                best[0], best_set[0] = r_zahl, r
            return
        if r_zahl + zaehle(p) <= best[0]:
            return
        px = p | x
        # Pivot: Knoten aus P ∪ X mit den meisten Nachbarn in P
        u, m = -1, -1
        y = px
        while y:
            low = y & -y
            i = low.bit_length() - 1
            c = zaehle(p & nb[i])
            if c > m:
                u, m = i, c
            y ^= low
        kand = p & ~nb[u]
        while kand:
            low = kand & -kand
            v = low.bit_length() - 1
            bk(r | low, r_zahl + 1, p & nb[v], x & nb[v])
            p &= ~low
            x |= low
            kand ^= low

    n = len(adj)
    if n == 0:
        return []
    bk(0, 0, (1 << n) - 1, 0)
    r = best_set[0]
    return [i for i in range(n) if (r >> i) & 1]


def cliquenzahl(adj):
    """ω: Größe einer größten Clique."""
    return len(max_clique(adj))
