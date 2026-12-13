"""Auswahl der Zufalls-Seeds der Voreinstellungen (nach der Neumessung, Regel vorab festgelegt):
je Preset der kleinste Zufalls-Seed ab 1, bei dem die Instanz zeigt, was Name und Verdikt sagen.
* Standardfall: N = 60, S/N = 3, Mischanteil 0,3; χ bewiesen (Cliquenzahl erreicht) und DSATUR (Seed 1) darüber.
* Reine Studiengänge: N = 30, S/N = 3, Mischanteil 0,1; ω = DSATUR = TabuCol = bestes Greedy.
* TabuCol trifft mehr Personen: N = 30, S/N = 3, Mischanteil 0,3, zuerst unter = 1, dann 2; TabuCol mehr Personen-Paare als
  DSATUR mit k.
Aufruf: python.exe -X utf8 -B tools/klp_preset_suche.py < /dev/null
"""
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import klp_evaluation as ev  # noqa: E402


def erster(bedingung, bis=400):
    for s in range(1, bis):
        if bedingung(s):
            return s
    return None


std = erster(lambda s: (lambda e: e.bewiesen and e.ds1 > e.beste)(ev.analyse_e1(60, 3, 0.3, s)))
print("Standardfall:", std)
rein = erster(lambda s: (lambda e: e.omega == e.ds1 == e.tabu_k == min(e.greedy))(ev.analyse_e1(30, 3, 0.1, s)))
print("Reine Studiengänge:", rein)
for unter in (1, 2):
    s = erster(lambda s: (lambda r: r is not None and r.tb["kollisionen"] > r.ds["kollisionen"])(ev.analyse_e3(30, 3, 0.3, s, unter)))
    print(f"TabuCol trifft mehr Personen, unter = {unter}:", s)
    if s is not None:
        break
