"""Erzeugt bzw. prüft klp_tabellen.json: die eingefrorenen Messreihen der Demo (Messung A, B, C, Abstimmung der Lokalsuche).

Erzeuger und Verfahren sind die Module der Demo (SplitMix64, klp_instanz.erzeuge). Jeder Plan wird mit
klp_belegung.pruefe_plan über die Personen nachgezählt; am Ende steht „GESAMT: <n> Prüfungen, <m> Fehler“.

Messung A (Termine für einen konfliktfreien Plan): N in {30, 60, 120}, S/N in {1, 3}, Mischanteil in {0,1; 0,3; 0,6},
15 Instanzen je Zelle (270), Zufalls-Seeds 100000 + 10000·iN + 1000·iS + 100·iε + r. Greedy (20 Zufallsreihenfolgen),
DSATUR (5 Zufalls-Seeds), TabuCol (Senken ab DSATUR Seed 1, 20.000 Iterationen je k), Cliquenzahl ω. χ bewiesen, wenn die
beste Färbung ω erreicht, sonst CP-SAT (1 Worker, 10 s). Zu wenig Termine (nur bewiesenes χ): k = χ − 1, χ − 2,
DSATUR mit k gegen TabuCol (5.000 Iterationen ab DSATUR mit k).
Messung B (Abstand statt Farbzahl): N in {30, 60}, S/N = 3, Mischanteil in {0,1; 0,3}, 10 Instanzen je Zelle, Zufalls-Seeds
200000 + 10000·iN + 1000·iε + r; k = kt + dk, dk = 0 .. 10; Pläne K, F, R, A (klp_evaluation.e4_fall). CP-SAT (1 Worker, 10 s,
Startwert A) bei N = 30 und dk in {0, 2}. Abstimmung der Lokalsuche vorher auf getrennten Seeds 9000 .. 9005
(N = 30, Mischanteil 0,3, k = kt + 2, Budget 30.000): T0-Faktor in {0,01; 0,05; 0,2}, Kempe-Anteil in {0; 0,5}.
Messung C (Wahrheit für die Abstandskosten): N in {8, 10}, 4 Klausuren je Studiengang, 3 je Person, Mischanteil 0,3,
S = 3N, 5 Instanzen je N, Zufalls-Seeds 300000 + 1000·N + r, k in {kt, kt + 2}, Lokalsuche mit 2.000·N Bewertungen,
CP-SAT 20 s.

Vorab festgelegt (vor dem Lauf, aus PLAN-03):
* A: TabuCol trifft χ in jeder Zelle in mindestens 95 % der Instanzen mit bewiesenem χ -> Rangfolge TabuCol >= DSATUR >=
  Greedy gilt im Raster. Die Zelle N = 120, S/N = 3, ε = 0,3 gilt als Kipp, wenn DSATUR (Seed 1) dort in höchstens 3 von 15
  Instanzen χ trifft.
* B: „Abstand statt Farbzahl“ gilt, wenn A(kt + 5) im Mittel mindestens 30 % unter A(kt) liegt (jede Zelle). Die Falle
  „erst die wenigsten Termine, dann nur die Reihenfolge“ gilt als Falle, wenn R(kt + 5) im Mittel mehr als doppelt so teuer
  ist wie A(kt + 5); sonst ist sie ein Negativbefund. K billiger als A in irgendeinem Fall wird genannt.
* C: Lücke nur über bewiesene Fälle; „A trifft das Optimum in k von m“.

Aufruf: python.exe -X utf8 -B tools/klp_make_tables.py [--check] < /dev/null
  ohne Option: alles rechnen und die JSON schreiben (etwa 20 bis 30 Minuten, ein Faden);
  --check: alle Werte ohne CP-SAT neu rechnen und mit der JSON vergleichen, CP-SAT-Pläne der JSON mit dem Prüfer nachzählen.
"""
import json
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
sys.path.insert(0, HIER)

import numpy as np  # noqa: E402

import klp_constants as C  # noqa: E402
from klp_belegung import pruefe_plan  # noqa: E402
from klp_carter import beste_reihenfolge, carter_ls  # noqa: E402
from klp_evaluation import analyse_e1, e4_fall, kt_und_plan, seed_tabu, seed_unter  # noqa: E402
from klp_faerben import dsatur, dsatur_k  # noqa: E402
from klp_instanz import aus_belegung, erzeuge, instanz  # noqa: E402
from klp_rng import SplitMix64  # noqa: E402
from klp_tabucol import tabucol, tabucol_min_k  # noqa: E402
from klp_wahrheit import max_clique  # noqa: E402

DATEI = os.path.join(os.path.dirname(HIER), C.TABELLEN_DATEI)
CHECK = "--check" in sys.argv
NS_A, SF_A, EPS_A, REPS_A = (30, 60, 120), (1, 3), (0.1, 0.3, 0.6), 15
NS_B, EPS_B, REPS_B, DKS_B = (30, 60), (0.1, 0.3), 10, tuple(range(0, 11))
TUNE = [(t, ka) for t in (0.01, 0.05, 0.2) for ka in (0.0, 0.5)]


class Pruefungen:
    def __init__(self):
        self.n = self.fehler = 0
        self.meldungen = []

    def __call__(self, ok, text):
        self.n += 1
        if not ok:
            self.fehler += 1
            self.meldungen.append(text)

    def bericht(self):
        return "\n".join([f"FEHLER: {m}" for m in self.meldungen[:30]] + [f"GESAMT: {self.n} Prüfungen, {self.fehler} Fehler"])


P = Pruefungen()


def seed_a(iN, iS, iE, r):
    return 100000 + 10000 * iN + 1000 * iS + 100 * iE + r


def seed_b(iN, iE, r):
    return 200000 + 10000 * iN + 1000 * iE + r


def messung_a(cpsat):
    rows = []
    for iN, N in enumerate(NS_A):
        for iS, sf in enumerate(SF_A):
            for iE, eps in enumerate(EPS_A):
                for r in range(REPS_A):
                    seed = seed_a(iN, iS, iE, r)
                    e = analyse_e1(N, sf, eps, seed)
                    inst = e.inst
                    rt = pruefe_plan(inst.bel, N, e.tabu_plan, e.tabu_k)
                    P(rt["gueltig"] and rt["konfliktkanten"] == 0, f"A TabuCol {seed}")
                    rd = pruefe_plan(inst.bel, N, e.ds_plan, e.ds1)
                    P(rd["gueltig"] and rd["konfliktkanten"] == 0, f"A DSATUR {seed}")
                    P(all(inst.W[a, b] > 0 for i, a in enumerate(e.clique) for b in e.clique[i + 1:]), f"A Clique {seed}")
                    P(e.tabu_k <= e.ds1, f"A TabuCol nie über DSATUR {seed}")
                    row = dict(N=N, sf=sf, eps=eps, rep=r, seed=seed, kanten=inst.kanten, dichte=round(inst.dichte, 6),
                               omega=e.omega, greedy=list(e.greedy), dsatur=list(e.dsatur), tabu=e.tabu_k, tabu_it=e.tabu_it,
                               beste=e.beste)
                    if cpsat is not None:
                        chi, bew, cp_wert, cp_plan = e.beste, e.bewiesen, None, None
                        if not bew:
                            v, pr, plan = cpsat.chi_cpsat(inst.adj, list(e.clique), e.beste, time_limit=10.0, seed=seed % 1000)
                            if v is not None:
                                rr = pruefe_plan(inst.bel, N, plan, v)
                                P(rr["gueltig"] and rr["konfliktkanten"] == 0, f"A CP-SAT-Plan {seed}")
                                cp_wert, cp_plan = v, plan
                                chi, bew = min(e.beste, v), pr
                        row.update(chi=chi, chi_bew=bool(bew), cpsat=cp_wert, cpsat_plan=cp_plan)
                    rows.append(row)
                print(f"A: N={N} S/N={sf} fertig, {time.time() - T0:.0f} s", flush=True)
    return rows


def messung_a_unter(rows):
    """Zu wenig Termine, nur bei bewiesenem χ."""
    for row in rows:
        if not row.get("chi_bew"):
            continue
        inst = instanz(row["N"], row["sf"] * row["N"], row["eps"], row["seed"])
        for dk in (1, 2):
            k = row["chi"] - dk
            if k < 1:
                continue
            pd = dsatur_k(inst.adj, k, SplitMix64(seed_unter(row["seed"], dk, "dsatur")))
            pt, ft, _, _ = tabucol(inst.adj, k, pd, SplitMix64(seed_unter(row["seed"], dk, "tabu")), C.TABU_ITER_UNTER)
            rd = pruefe_plan(inst.bel, row["N"], pd, k)
            rt = pruefe_plan(inst.bel, row["N"], pt, k)
            P(rt["konfliktkanten"] == ft and rt["konfliktkanten"] <= rd["konfliktkanten"], f"A unter {row['seed']} {dk}")
            row[f"u{dk}"] = [rd["konfliktkanten"], rd["kollisionen"], rt["konfliktkanten"], rt["kollisionen"]]
    return rows


def abstimmen():
    ergebnis = {f"{t}|{ka}": [] for t, ka in TUNE}
    for r in range(6):
        seed = 9000 + r
        inst = instanz(30, 90, 0.3, seed)
        kt, tplan, _ = kt_und_plan(inst, seed)
        k = kt + 2
        start, c0, _ = beste_reihenfolge(inst.W, tplan, k, SplitMix64(seed))
        for t, ka in TUNE:
            bp, bc, _ = carter_ls(inst.W, inst.adj, start, k, SplitMix64(seed * 3 + 1), 30000, t, ka)
            P(pruefe_plan(inst.bel, 30, bp, k)["carter"] == bc, f"Abstimmen {seed}")
            ergebnis[f"{t}|{ka}"].append(bc / inst.s)
    return {key: float(np.mean(v)) for key, v in ergebnis.items()}


def messung_b(cpsat):
    rows = []
    for iN, N in enumerate(NS_B):
        for iE, eps in enumerate(EPS_B):
            for r in range(REPS_B):
                seed = seed_b(iN, iE, r)
                inst = instanz(N, 3 * N, eps, seed)
                kt, tplan, ds = kt_und_plan(inst, seed)
                for dk in DKS_B:
                    f = e4_fall(inst, seed, kt, tplan, ds, dk)
                    for key in "KFRA":
                        p = f["plaene"][key]
                        if p is None:
                            continue
                        rr = pruefe_plan(inst.bel, N, p, f["k"])
                        P(rr["gueltig"] and rr["konfliktkanten"] == 0 and rr["carter"] == f[key], f"B {key} {seed} {dk}")
                    P(f["A"] <= f["R"], f"B A nie über R {seed} {dk}")
                    row = dict(N=N, eps=eps, rep=r, seed=seed, S=inst.s, kt=kt, ds=max(ds) + 1, dk=dk, k=f["k"],
                               K=f["K"], F=f["F"], R=f["R"], R_exakt=f["R_exakt"], A=f["A"])
                    if cpsat is not None and N == 30 and dk in (0, 2):
                        v, pr, px, lb = cpsat.carter_cpsat(inst.W, inst.adj, f["k"], time_limit=10.0, hint=f["plaene"]["A"])
                        if v is not None:
                            rx = pruefe_plan(inst.bel, N, px, f["k"])
                            P(rx["konfliktkanten"] == 0 and rx["carter"] == v, f"B CP-SAT {seed} {dk}")
                            P(lb <= f["A"] + 1e-9, f"B Schranke über A {seed} {dk}")
                        row.update(X=v, X_bew=bool(pr), X_lb=lb)
                    rows.append(row)
                print(f"B: N={N} eps={eps} r={r} fertig, {time.time() - T0:.0f} s", flush=True)
    return rows


def messung_c(cpsat):
    rows = []
    for N in (8, 10):
        for r in range(5):
            seed = 300000 + 1000 * N + r
            bel = erzeuge(N, 3 * N, 0.3, seed, je=3, gruppe=4)
            inst = aus_belegung(N, bel)
            ds = dsatur(inst.adj, SplitMix64(seed * 11))
            w = len(max_clique(inst.adj))
            kt, tplan, *_ = tabucol_min_k(inst.adj, ds, w, SplitMix64(seed_tabu(seed)), C.TABU_ITER_MIN_K)
            for dk in (0, 2):
                f = e4_fall(inst, seed, kt, tplan, ds, dk, budget=2000 * N)
                ra = pruefe_plan(inst.bel, N, f["plaene"]["A"], f["k"])
                P(ra["konfliktkanten"] == 0 and ra["carter"] == f["A"], f"C A {seed}")
                row = dict(N=N, rep=r, seed=seed, kt=kt, dk=dk, k=f["k"], K=f["K"], R=f["R"], A=f["A"])
                if cpsat is not None:
                    v, pr, px, lb = cpsat.carter_cpsat(inst.W, inst.adj, f["k"], time_limit=20.0, hint=f["plaene"]["A"])
                    rx = pruefe_plan(inst.bel, N, px, f["k"])
                    P(rx["konfliktkanten"] == 0 and rx["carter"] == v, f"C CP-SAT {seed}")
                    P(v <= f["A"] and lb <= v + 1e-9, f"C CP-SAT über A {seed}")
                    row.update(X=v, X_bew=bool(pr), X_lb=lb, X_plan=px)
                rows.append(row)
            print(f"C: N={N} r={r} fertig, {time.time() - T0:.0f} s", flush=True)
    return rows


def ohne_cpsat(rows, felder):
    return [{k: v for k, v in r.items() if k not in felder} for r in rows]


if __name__ == "__main__":
    T0 = time.time()
    if CHECK:
        alt = json.loads(open(DATEI, encoding="utf-8").read())
        a = messung_a(None)
        cp_felder = {"chi", "chi_bew", "cpsat", "cpsat_plan", "u1", "u2"}
        P(ohne_cpsat(alt["A"], cp_felder) == a, "Messung A neu gerechnet = JSON")
        for row in alt["A"]:
            if row["cpsat_plan"] is not None:
                inst = instanz(row["N"], row["sf"] * row["N"], row["eps"], row["seed"])
                rr = pruefe_plan(inst.bel, row["N"], row["cpsat_plan"], row["cpsat"])
                P(rr["gueltig"] and rr["konfliktkanten"] == 0, f"CP-SAT-Plan A {row['seed']}")
        neu_u = messung_a_unter(json.loads(json.dumps(alt["A"])))
        P(neu_u == alt["A"], "zu wenig Termine neu gerechnet = JSON")
        P(abstimmen() == alt["abstimmen"], "Abstimmung neu gerechnet = JSON")
        b = messung_b(None)
        P(ohne_cpsat(alt["B"], {"X", "X_bew", "X_lb"}) == b, "Messung B neu gerechnet = JSON")
        c = messung_c(None)
        P(ohne_cpsat(alt["C"], {"X", "X_bew", "X_lb", "X_plan"}) == c, "Messung C neu gerechnet = JSON")
    elif "--nur-abstimmen" in sys.argv:
        for key, wert in sorted(abstimmen().items(), key=lambda kv: kv[1]):
            print(f"T0-Faktor|Kempe-Anteil {key}: {wert:.3f} je Person")
    else:
        import klp_cpsat as cp  # noqa: E402

        daten = {"meta": {"erzeugt_mit": "tools/klp_make_tables.py", "ls_budget": C.LS_BUDGET}}
        daten["abstimmen"] = abstimmen()
        print("Abstimmung:", daten["abstimmen"], flush=True)
        daten["A"] = messung_a_unter(messung_a(cp))
        open(DATEI, "w", encoding="utf-8").write(json.dumps(daten, ensure_ascii=False) + "\n")
        daten["C"] = messung_c(cp)
        open(DATEI, "w", encoding="utf-8").write(json.dumps(daten, ensure_ascii=False) + "\n")
        daten["B"] = messung_b(cp)
        open(DATEI, "w", encoding="utf-8").write(json.dumps(daten, ensure_ascii=False) + "\n")
    print(f"Laufzeit {time.time() - T0:.0f} s")
    print(P.bericht())
