"""Mini-Instanz (Handbeispiel des Plans): sechs Klausuren A bis F, neun Personen; alle Werte von Hand gerechnet.

s1 ABC, s2 AD, s3 BD, s4 CE, s5 DEF, s6 BF, s7 AE, s8 CF, s9 AB. Konfliktgraph: 12 Kanten, AB mit Gewicht 2, sonst 1;
konfliktfrei sind nur AF, BE, CD (Oktaeder), also ω = χ = 3. Carter-Optimum bei 3 / 4 / 5 / 6 Terminen: 168 / 116 / 74 / 53."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

KL = "ABCDEF"
HAND = ["ABC", "AD", "BD", "CE", "DEF", "BF", "AE", "CF", "AB"]


def plan_aus(d):
    """{'A': 0, …} -> Liste der Termine in der Reihenfolge A..F."""
    return [d[c] for c in KL]


@pytest.fixture
def hand():
    from klp_instanz import aus_belegung

    return aus_belegung(6, [tuple(KL.index(c) for c in s) for s in HAND])
