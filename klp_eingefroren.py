"""Eingefrorene Messreihen (klp_tabellen.json, Erzeuger tools/klp_make_tables.py) und ihre Auswertung.

Alle Kennzahlen der Experimente E2, E4 (Kurve) und E5 und der Kernbotschaft werden hier aus den Rohzeilen der JSON gerechnet;
tests/test_claims.py rechnet dieselben Zahlen nach."""

import json
import math
from functools import lru_cache
from pathlib import Path

import klp_constants as C

DATEI = Path(__file__).resolve().parent / C.TABELLEN_DATEI


@lru_cache(maxsize=1)
def daten():
    return json.loads(DATEI.read_text(encoding="utf-8"))


def mittel_se(werte):
    """Mittel und Standardfehler (Stichproben-Standardabweichung ÷ √n); bei n < 2 Standardfehler nan."""
    werte = list(werte)
    n = len(werte)
    if n == 0:
        return float("nan"), float("nan")
    m = sum(werte) / n
    if n < 2:
        return m, float("nan")
    var = sum((x - m) ** 2 for x in werte) / (n - 1)
    return m, math.sqrt(var / n)


# ------------------------------------------------------------------------------------------------------------- Messung A


def zeilen_a(N=None, sf=None, eps=None):
    return [r for r in daten()["A"] if (N is None or r["N"] == N) and (sf is None or r["sf"] == sf)
            and (eps is None or r["eps"] == eps)]


def zelle_a(N, sf, eps):
    """Kennzahlen einer Zelle der Messung A (15 Instanzen). χ ist bei offenem Beweis die beste bekannte Färbung."""
    z = zeilen_a(N, sf, eps)
    bew = [r for r in z if r["chi_bew"]]
    return dict(
        N=N, sf=sf, eps=eps, m=len(z), dichte=mittel_se(r["dichte"] for r in z)[0],
        chi_bew=len(bew), omega_gleich_chi=sum(r["omega"] == r["chi"] for r in z),
        ds1_gleich_chi=sum(r["dsatur"][0] == r["chi"] for r in z),
        tabu_gleich_chi=sum(r["tabu"] == r["chi"] for r in z),
        ds1_gleich_chi_bew=sum(r["dsatur"][0] == r["chi"] for r in bew),
        tabu_gleich_chi_bew=sum(r["tabu"] == r["chi"] for r in bew),
        greedy_ueber=mittel_se(sum(r["greedy"]) / len(r["greedy"]) - r["chi"] for r in z),
        dsatur_ueber=mittel_se(sum(r["dsatur"]) / len(r["dsatur"]) - r["chi"] for r in z),
        tabu_ueber=mittel_se(r["tabu"] - r["chi"] for r in z),
    )


def tabelle_a():
    return [zelle_a(N, sf, eps) for N in (30, 60, 120) for sf in (1, 3) for eps in (0.1, 0.3, 0.6)]


def summe_a():
    """Zählungen über das ganze Raster der Messung A."""
    z = daten()["A"]
    bew = [r for r in z if r["chi_bew"]]
    gemischt = [zelle_a(N, 3, e) for N in (60, 120) for e in (0.3, 0.6)]
    greedy_best = [min(r["greedy"]) for r in z]
    return dict(
        instanzen=len(z), bewiesen=len(bew), tabu_gleich_chi=sum(r["tabu"] == r["chi"] for r in bew),
        tabu_ueber_chi=[r for r in bew if r["tabu"] > r["chi"]],
        ds1_ueber_chi=sum(r["dsatur"][0] > r["chi"] for r in z),
        tabu_besser_ds1=sum(r["tabu"] < r["dsatur"][0] for r in z), tabu_gleich_ds1=sum(r["tabu"] == r["dsatur"][0] for r in z),
        tabu_schlechter_ds1=sum(r["tabu"] > r["dsatur"][0] for r in z),
        ds1_je_eps={e: sum(r["dsatur"][0] == r["chi"] for r in z if r["eps"] == e) for e in (0.1, 0.3, 0.6)},
        omega_je_eps={e: sum(r["omega"] == r["chi"] for r in z if r["eps"] == e) for e in (0.1, 0.3, 0.6)},
        gemischt_ds1=[c["ds1_gleich_chi"] for c in gemischt],
        greedy_minus_dsatur=mittel_se(sum(r["greedy"]) / 20 - sum(r["dsatur"]) / 5 for r in z),
        greedy_best_besser=sum(g < r["dsatur"][0] for g, r in zip(greedy_best, z)),
        greedy_best_schlechter=sum(g > r["dsatur"][0] for g, r in zip(greedy_best, z)),
        unbewiesen=len(z) - len(bew),
        cpsat_besser_tabu=sum(1 for r in z if r["cpsat"] is not None and r["cpsat"] < r["tabu"]),
        cpsat_laeufe=sum(1 for r in z if r["beste"] > r["omega"]),
    )


def unter_a(dk):
    """Zu wenig Termine (k = χ − dk, nur bewiesenes χ): Mittel und Zählungen DSATUR mit k gegen TabuCol."""
    z = [r for r in daten()["A"] if f"u{dk}" in r]
    ds_k = [r[f"u{dk}"][0] for r in z]
    ds_p = [r[f"u{dk}"][1] for r in z]
    tb_k = [r[f"u{dk}"][2] for r in z]
    tb_p = [r[f"u{dk}"][3] for r in z]
    return dict(m=len(z), ds_kanten=mittel_se(ds_k)[0], tb_kanten=mittel_se(tb_k)[0], ds_paare=mittel_se(ds_p)[0],
                tb_paare=mittel_se(tb_p)[0], tb_mehr_kanten=sum(t > d for t, d in zip(tb_k, ds_k)),
                tb_mehr_paare=sum(t > d for t, d in zip(tb_p, ds_p)), tb_weniger_paare=sum(t < d for t, d in zip(tb_p, ds_p)))


# ------------------------------------------------------------------------------------------------------------- Messung B


def zeilen_b(N, eps, dk=None):
    return [r for r in daten()["B"] if r["N"] == N and r["eps"] == eps and (dk is None or r["dk"] == dk)]


def je_person(r, key):
    return r[key] / r["S"]


def zelle_b(N, eps, dk):
    """Kosten je Person (Mittel, Standardfehler, Zahl der Instanzen) je Verfahren bei kt + dk Terminen."""
    z = zeilen_b(N, eps, dk)
    aus = {}
    for key in "KFRA":
        werte = [je_person(r, key) for r in z if r[key] is not None]
        m, se = mittel_se(werte)
        aus[key] = dict(mittel=m, se=se, n=len(werte))
    aus["m"] = len(z)
    return aus


def kurve_b(N, eps):
    return {dk: zelle_b(N, eps, dk) for dk in range(C.DK_MIN, C.DK_MAX + 1)}


def gepaart(N, eps, dk_von, dk_bis, key):
    """Ersparnis (1 − Wert bei dk_bis ÷ Wert bei dk_von) je Instanz, gepaart über dieselben Instanzen."""
    von = {r["rep"]: r for r in zeilen_b(N, eps, dk_von)}
    bis = {r["rep"]: r for r in zeilen_b(N, eps, dk_bis)}
    return [1 - bis[i][key] / von[i][key] for i in von if von[i][key]]


def anteil_reihenfolge(N=None, eps=None, dk=None):
    """(F − R) ÷ (F − A) je Fall mit F > A: welcher Teil der Einsparung von F nach A schon die Reihenfolge R holt."""
    z = [r for r in daten()["B"] if (N is None or r["N"] == N) and (eps is None or r["eps"] == eps)
         and (dk is None or r["dk"] == dk) and r["F"] is not None and r["F"] > r["A"]]
    return [(r["F"] - r["R"]) / (r["F"] - r["A"]) for r in z]


def summe_b():
    z = daten()["B"]
    zellen = [(N, e) for N in (30, 60) for e in (0.1, 0.3)]
    aus = dict(faelle=len(z), K_billiger_A=sum(r["K"] < r["A"] for r in z), R_exakt=sum(r["R_exakt"] for r in z),
               kleinstes_k=min(r["k"] for r in z), zellen={})
    for N, e in zellen:
        a = gepaart(N, e, 0, 5, "A")
        k = gepaart(N, e, 0, 5, "K")
        c0 = {r["rep"]: r for r in zeilen_b(N, e, 0)}
        c5 = {r["rep"]: r for r in zeilen_b(N, e, 5)}
        aus["zellen"][(N, e)] = dict(
            A_ersparnis=mittel_se(a)[0], A_min=min(a), A_max=max(a),
            K_ersparnis=mittel_se(k)[0], K_min=min(k), K_max=max(k),
            K5_unter_A0=sum(c5[i]["K"] < c0[i]["A"] for i in c0),
            R_durch_A=mittel_se(c5[i]["R"] / c5[i]["A"] for i in c5)[0],
            R_durch_A_min=min(c5[i]["R"] / c5[i]["A"] for i in c5), R_durch_A_max=max(c5[i]["R"] / c5[i]["A"] for i in c5),
            K_durch_A=mittel_se(c5[i]["K"] / c5[i]["A"] for i in c5)[0],
            F_durch_A=mittel_se(c5[i]["F"] / c5[i]["A"] for i in c5 if c5[i]["F"] is not None)[0],
            kt_mittel=mittel_se(r["kt"] for r in c0.values())[0], kt_min=min(r["kt"] for r in c0.values()),
            kt_max=max(r["kt"] for r in c0.values()),
        )
    return aus


def schranke_b():
    """CP-SAT bei N = 30, dk in {0, 2} (10 s): bewiesen, besser als A, Schranke."""
    z = [r for r in daten()["B"] if "X" in r]
    besser = [r for r in z if r["X"] is not None and r["X"] < r["A"]]
    return dict(laeufe=len(z), bewiesen=sum(1 for r in z if r["X_bew"]),
                besser_als_A=len(besser),
                besser_um=max((1 - r["X"] / r["A"] for r in besser), default=0.0),
                besser_faelle=[(r["eps"], r["rep"], r["dk"], r["A"], r["X"]) for r in besser],
                gleich_A=sum(1 for r in z if r["X"] is not None and r["X"] == r["A"]),
                schranke_max=max((r["X_lb"] for r in z if r["X_lb"] is not None), default=None))


# ------------------------------------------------------------------------------------------------------------- Messung C


def summe_c():
    z = daten()["C"]
    bew = [r for r in z if r["X_bew"]]
    aus = dict(faelle=len(z), bewiesen=len(bew), treffer=sum(r["A"] == r["X"] for r in bew), je={})
    for N in (8, 10):
        for dk in (0, 2):
            c = [r for r in z if r["N"] == N and r["dk"] == dk]
            b = [r for r in c if r["X_bew"]]
            aus["je"][(N, dk)] = dict(m=len(c), bewiesen=len(b), treffer=sum(r["A"] == r["X"] for r in b),
                                      R_opt=mittel_se(r["R"] / r["X"] for r in b)[0] if b else float("nan"),
                                      K_opt=mittel_se(r["K"] / r["X"] for r in b)[0] if b else float("nan"))
    return aus
