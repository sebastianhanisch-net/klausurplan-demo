"""Gibt die eingefrorenen SplitMix64-Werte für tests/test_rng_kopie.py aus (einmal erzeugt, dann in den Test kopiert).
Aufruf: python.exe -X utf8 -B tools/klp_rng_werte.py < /dev/null"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from klp_rng import SplitMix64  # noqa: E402

r = SplitMix64(12345)
print("U64 =", [r.next_u64() for _ in range(4)])
r = SplitMix64(7)
print("RANDOM =", [r.random() for _ in range(3)])
r = SplitMix64(99)
print("BELOW =", [r.below(10) for _ in range(10)])
r = SplitMix64(3)
x = list(range(8))
r.shuffle(x)
print("SHUFFLE =", x)
r = SplitMix64(5)
print("NORMAL =", [r.normal() for _ in range(2)])
