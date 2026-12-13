"""Zeitmessung der Live-Rechnungen (DEMO-PLAYBOOK §1c „Erst messen“): einmal, kein Test, keine README-Zahl.

E1: Greedy (20 Reihenfolgen), DSATUR, TabuCol (Senken ab DSATUR, 20.000 Iterationen je k), Cliquenzahl; an den Reglerrändern.
E3: DSATUR mit k und TabuCol (5.000 Iterationen). E4 live: eine Lokalsuche (60.000 Bewertungen) bei N = 30.
Aufruf: python.exe -X utf8 -B tools/klp_zeitmessung.py < /dev/null
"""
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import klp_evaluation as ev  # noqa: E402

for (n, sf, eps, seed) in [(120, 3, 0.6, 1), (120, 3, 1.0, 1), (120, 3, 0.3, 2), (120, 1, 1.0, 3), (30, 3, 0.6, 4), (30, 3, 1.0, 5), (60, 3, 0.6, 6)]:
    for wdh in range(2):
        t = time.perf_counter()
        e1 = ev.analyse_e1(n, sf, eps, seed)
        t1 = time.perf_counter() - t
        t = time.perf_counter()
        e3 = ev.analyse_e3(n, sf, eps, seed, 2)
        t3 = time.perf_counter() - t
        print(f"N={n} S/N={sf} eps={eps} seed={seed}: E1 {t1:.2f} s (TabuCol {e1.tabu_k}, omega {e1.omega}, It. {e1.tabu_it}), "
              f"E3 {t3:.2f} s", flush=True)
for eps in (0.1, 0.3, 1.0):
    for dk in (0, 5, 10):
        t = time.perf_counter()
        r = ev.e4_live(eps, 7, dk)
        print(f"E4 live N=30 eps={eps} dk={dk}: {time.perf_counter() - t:.2f} s (A je Person {r['A'] / r['S']:.2f})", flush=True)
