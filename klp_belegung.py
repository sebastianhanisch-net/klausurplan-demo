"""Belegung: wer schreibt welche Klausur, und wer hat welche Termine gleichzeitig (Besitzer dieses Moduls ist diese Demo).

Eine Belegung ist eine Liste: je Person ein Tupel der Klausuren (Indizes 0 .. N-1), die sie schreibt. Ein Plan ist eine Liste
mit dem Termin (0 .. k-1) je Klausur. Alles hier rechnet aus der Belegung, also über die Personen, nicht über den
Konfliktgraphen der Verfahren; darum dient `pruefe_plan` als unabhängiger Prüfer jedes Ergebnisses.

Schnittstelle für die Kopie in der Konferenzplan-Demo (dort nur `bitmengen`, mit Kopier-Test):
    bitmengen(n, mengen) -> np.ndarray (n, ceil(P / 64)), dtype uint64
Zeile i ist die Bitmenge der Personen a (Bit a % 64 im Wort a // 64), deren Menge `mengen[a]` das Element i enthält.
"""

import numpy as np

CARTER = {1: 16, 2: 8, 3: 4, 4: 2, 5: 1}  # Abstand d in Terminen -> Kosten je gemeinsamer Person (Carter, Laporte, Lee 1996)


def bitmengen(n, mengen):
    """Je Element i (0 .. n-1) die Bitmenge der Personen, deren Menge i enthält; Personen als Bits in 64-Bit-Wörtern."""
    worte = max(1, (len(mengen) + 63) // 64)
    m = np.zeros((n, worte), dtype=np.uint64)
    for a, menge in enumerate(mengen):
        for i in menge:
            m[i, a // 64] |= np.uint64(1 << (a % 64))
    return m


def gleichzeitig(masken, plan, k):
    """Je Termin t die Bitmenge der Personen, die in t mindestens zwei Klausuren haben (Liste der Länge k)."""
    worte = masken.shape[1]
    einmal = np.zeros((k, worte), dtype=np.uint64)
    doppelt = np.zeros((k, worte), dtype=np.uint64)
    for i, t in enumerate(plan):
        doppelt[t] |= einmal[t] & masken[i]
        einmal[t] |= masken[i]
    return doppelt


def personen_mit_ueberschneidung(masken, plan, k):
    """Indizes der Personen mit mindestens einem Termin, in dem sie zwei Klausuren hätten (aufsteigend)."""
    alle = np.bitwise_or.reduce(gleichzeitig(masken, plan, k), axis=0) if k > 0 else np.zeros(masken.shape[1], np.uint64)
    return [64 * w + b for w in range(len(alle)) for b in range(64) if (int(alle[w]) >> b) & 1]


def gewichte(bel, n):
    """W[i, j] = Zahl der Personen, die die Klausuren i und j beide schreiben (W[i, i] = 0)."""
    W = np.zeros((n, n), dtype=np.int64)
    for cs in bel:
        cs = sorted(set(cs))
        for a in range(len(cs)):
            for b in range(a + 1, len(cs)):
                W[cs[a], cs[b]] += 1
                W[cs[b], cs[a]] += 1
    return W


def nachbarn(W):
    """Nachbarlisten des Konfliktgraphen: j ist Nachbar von i, wenn mindestens eine Person beide schreibt."""
    return [[int(j) for j in np.flatnonzero(W[v])] for v in range(len(W))]


def pruefe_plan(bel, n, plan, k):
    """Prüfer aus der Definition, über jede Person und jedes ihrer Klausurpaare.

    Rückgabe: gueltig (n Termine, alle in 0 .. k-1), konfliktkanten (Klausurpaare mit gemeinsamer Person im selben Termin),
    kollisionen (Personen-Paare im selben Termin: je Person und Klausurpaar eins), carter (Summe 2^(5-d) je Person und Paar
    im Abstand d = 1 .. 5), carter_je (÷ Zahl der Personen)."""
    ok = len(plan) == n and all(0 <= int(p) < k for p in plan)
    kanten = set()
    koll = 0
    carter = 0
    for cs in bel:
        cs = sorted(set(cs))
        for a in range(len(cs)):
            for b in range(a + 1, len(cs)):
                d = abs(int(plan[cs[a]]) - int(plan[cs[b]]))
                if d == 0:
                    koll += 1
                    kanten.add((cs[a], cs[b]))
                else:
                    carter += CARTER.get(d, 0)
    return dict(gueltig=ok, konfliktkanten=len(kanten), kollisionen=koll, carter=carter, carter_je=carter / max(1, len(bel)))
