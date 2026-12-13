"""Erfundene Hochschule: Studiengänge mit je 10 eigenen Klausuren, Personen mit je 4 Klausuren (Erzeuger mit SplitMix64)."""

from dataclasses import dataclass

from klp_belegung import gewichte, nachbarn
from klp_rng import SplitMix64

GRUPPE = 10  # Klausuren je Studiengang
JE_PERSON = 4  # Klausuren je Person


def erzeuge(n, s, eps, seed, je=JE_PERSON, gruppe=GRUPPE):
    """Belegung: n Klausuren in max(1, n // gruppe) Studiengängen (Klausuren g·gruppe .. g·gruppe + gruppe - 1 gehören zu g);
    s Personen, jede in einem zufälligen Studiengang, mit `je` verschiedenen Klausuren; jede Klausur mit Wahrscheinlichkeit
    1 - eps aus dem eigenen Studiengang, sonst aus allen n (eps = Mischanteil: 0 reine Studiengänge, 1 keine Studiengänge)."""
    rng = SplitMix64(seed)
    g_zahl = max(1, n // gruppe)
    je = min(je, n)
    bel = []
    for _ in range(s):
        g = rng.below(g_zahl)
        cs = set()
        while len(cs) < je:
            if rng.random() >= eps:
                cs.add(g * gruppe + rng.below(min(gruppe, n)))
            else:
                cs.add(rng.below(n))
        bel.append(tuple(sorted(cs)))
    return bel


def studiengang(i, gruppe=GRUPPE):
    """Studiengang der Klausur i."""
    return i // gruppe


@dataclass(frozen=True)
class Instanz:
    n: int
    bel: tuple
    W: object
    adj: tuple

    @property
    def s(self):
        return len(self.bel)

    @property
    def kanten(self):
        return sum(len(a) for a in self.adj) // 2

    @property
    def dichte(self):
        return 2 * self.kanten / (self.n * (self.n - 1)) if self.n > 1 else 0.0


def instanz(n, s, eps, seed):
    """Belegung, Gewichte W und Nachbarlisten zu einem Zufalls-Seed."""
    bel = erzeuge(n, s, eps, seed)
    W = gewichte(bel, n)
    return Instanz(n, tuple(bel), W, tuple(tuple(a) for a in nachbarn(W)))


def aus_belegung(n, bel):
    """Instanz aus einer gegebenen Belegung (Handbeispiel, Tests)."""
    W = gewichte(bel, n)
    return Instanz(n, tuple(tuple(sorted(set(c))) for c in bel), W, tuple(tuple(a) for a in nachbarn(W)))
