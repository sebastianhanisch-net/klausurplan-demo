"""Kopier-Test (Festlegung M1): klp_rng.py ist eine wörtliche Kopie von rundreise-planung/gemeinsam/rr_rng.py.

Die eingefrorenen Werte stehen hier (die CI sieht nur diesen Ordner); liegt die Quelle neben dem Repo, wird zusätzlich
Byte-Gleichheit geprüft. Werte erzeugt mit tools/klp_rng_werte.py."""

from pathlib import Path

import pytest

from klp_rng import SplitMix64

QUELLE = Path(__file__).resolve().parents[2] / "rundreise-planung" / "gemeinsam" / "rr_rng.py"


def test_eingefrorene_werte():
    r = SplitMix64(12345)
    assert [r.next_u64() for _ in range(4)] == [2454886589211414944, 3778200017661327597, 2205171434679333405,
                                                  3248800117070709450]
    r = SplitMix64(7)
    assert [r.random() for _ in range(3)] == [0.3898297483912715, 0.01678829452815611, 0.9007606806068834]
    r = SplitMix64(99)
    assert [r.below(10) for _ in range(10)] == [3, 4, 7, 7, 6, 9, 5, 5, 6, 2]
    r = SplitMix64(3)
    x = list(range(8))
    r.shuffle(x)
    assert x == [7, 0, 1, 4, 2, 6, 3, 5]
    r = SplitMix64(5)
    assert [r.normal() for _ in range(2)] == [0.019979106634035845, 1.3856395252820704]


def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden():
    if not QUELLE.is_file():
        pytest.skip("Quelle rr_rng.py liegt nicht neben dem Repo (CI)")
    eigen = Path(__file__).resolve().parent.parent / "klp_rng.py"
    assert eigen.read_bytes().replace(b"\r\n", b"\n") == QUELLE.read_bytes().replace(b"\r\n", b"\n")
