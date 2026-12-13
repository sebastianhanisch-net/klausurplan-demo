"""Druckt alle Kennzahlen der eingefrorenen Messreihen (klp_tabellen.json) über klp_eingefroren; Ausgabe nach tools/klp_auswertung.txt.
Aufruf: python.exe -X utf8 -B tools/klp_auswertung.py < /dev/null"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import klp_eingefroren as E  # noqa: E402
import klp_texte as T  # noqa: E402

L = []
L.append("Messung A: N;S/N;eps;Dichte;chi bewiesen;omega=chi;DSATUR1=chi;TabuCol=chi;Greedy-chi;DSATUR-chi;TabuCol-chi")
for c in E.tabelle_a():
    L.append(f"{c['N']};{c['sf']};{c['eps']};{c['dichte']:.3f};{c['chi_bew']}/15;{c['omega_gleich_chi']}/15;{c['ds1_gleich_chi']}/15;"
             f"{c['tabu_gleich_chi']}/15;{c['greedy_ueber'][0]:.2f}±{c['greedy_ueber'][1]:.2f};{c['dsatur_ueber'][0]:.2f}±{c['dsatur_ueber'][1]:.2f};"
             f"{c['tabu_ueber'][0]:.2f}±{c['tabu_ueber'][1]:.2f}")
a = E.summe_a()
for k, v in a.items():
    if k == "tabu_ueber_chi":
        v = [(r["N"], r["sf"], r["eps"], r["seed"], r["tabu"] - r["chi"]) for r in v]
    L.append(f"A {k}: {v}")
for dk in (1, 2):
    L.append(f"A unter {dk}: {E.unter_a(dk)}")
b = E.summe_b()
for k, v in b.items():
    if k != "zellen":
        L.append(f"B {k}: {v}")
for z, v in b["zellen"].items():
    L.append(f"B Zelle {z}: " + ", ".join(f"{k}={x:.4f}" if isinstance(x, float) else f"{k}={x}" for k, x in v.items()))
for N, e in ((30, 0.1), (30, 0.3), (60, 0.1), (60, 0.3)):
    for dk in (0, 2, 5, 10):
        z = E.zelle_b(N, e, dk)
        L.append(f"B N={N} eps={e} dk={dk}: " + "; ".join(f"{k} {z[k]['mittel']:.3f}±{z[k]['se']:.3f} ({z[k]['n']})" for k in "KFRA"))
for dk in (0, 2, 5, 10):
    an = E.anteil_reihenfolge(dk=dk)
    L.append(f"B Anteil (F-R)/(F-A) dk={dk}: Mittel {100 * sum(an) / len(an):.1f} %, n={len(an)}")
an = E.anteil_reihenfolge()
L.append(f"B Anteil alle: {100 * sum(an) / len(an):.1f} %, n={len(an)}")
L.append(f"B Schranke: {E.schranke_b()}")
c = E.summe_c()
L.append(f"C: faelle {c['faelle']}, bewiesen {c['bewiesen']}, treffer {c['treffer']}")
for k, v in c["je"].items():
    L.append(f"C {k}: {v}")
L.append("Kennzahlen Kernbotschaft: " + str(T.kennzahlen()))
L.append("Abstimmen: " + str(E.daten()["abstimmen"]))
txt = "\n".join(L)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "klp_auswertung.txt"), "w", encoding="utf-8").write(txt + "\n")
print(txt)
