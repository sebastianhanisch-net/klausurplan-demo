"""Jede Zahl der README (und der Kernbotschaft der App) aus klp_tabellen.json bzw. dem Handbeispiel nachgerechnet.

Die Raster sind eingefroren (Erzeuger tools/klp_make_tables.py, --check rechnet neu); hier wird nur ausgewertet, mit denselben
Funktionen wie in der App (klp_eingefroren, klp_texte). Jeder Satz wird als Textstück in der README gesucht."""

import itertools
from pathlib import Path

import pytest

import klp_eingefroren as E
import klp_texte as T
from klp_belegung import pruefe_plan
from klp_carter import kempe_kette
from klp_evaluation import de

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def steht(teil):
    assert teil in README, f"nicht in der README: {teil!r}"


def spanne(werte, stellen, faktor=1.0):
    lo, hi = de(min(werte) * faktor, stellen), de(max(werte) * faktor, stellen)
    return lo if lo == hi else f"{lo} bis {hi}"


def test_kernbotschaft():
    k = T.kennzahlen()
    teil = (f"um {k['A_ersparnis']} %; schon ein Plan, der Abstände gar nicht beachtet und nur alle Termine belegt, wurde um "
            f"{k['K_ersparnis']} % billiger")
    steht(teil)
    steht(f"TabuCol in {k['tabu']} von {k['bewiesen']} Instanzen mit bewiesenem Optimum")
    steht(f"nur in {k['ds_gemischt']} von 15.")
    assert k["A_ersparnis"] == "50,9 bis 52,5" and k["K_ersparnis"] == "30 bis 34"
    # Die App bildet denselben Satz aus denselben Zahlen.
    assert k["A_ersparnis"] in T.einleitung() and f"{k['tabu']} von {k['bewiesen']}" in T.einleitung()
    # Rahmen der Kernbotschaft: 10 Instanzen je Zelle, N = 30 und 60, 4 Klausuren je Person.
    b = E.daten()["B"]
    assert {r["N"] for r in b} == {30, 60}
    assert all(len(E.zeilen_b(N, e, 5)) == 10 for N in (30, 60) for e in (0.1, 0.3))


def test_messung_a():
    a = E.summe_a()
    zellen = {(c["N"], c["sf"], c["eps"]): c for c in E.tabelle_a()}
    assert len(zellen) == 18 and all(c["m"] == 15 for c in zellen.values())
    steht(f"zusammen {a['instanzen']}; Zufalls-Seeds ab 100000")
    assert min(r["seed"] for r in E.daten()["A"]) >= 100000
    steht(f"In {a['bewiesen']} von {a['instanzen']} Instanzen (ω = Farbzahl oder CP-SAT, 10 s); die {a['unbewiesen']} offenen")
    offen = {(c["N"], c["sf"], c["eps"]) for c in zellen.values() if c["chi_bew"] < c["m"]}
    assert offen == {(120, 3, 0.3), (120, 3, 0.6)}
    steht(f"CP-SAT fand in {a['cpsat_besser_tabu']} von {a['cpsat_laeufe']} Läufen eine bessere Färbung als TabuCol")
    steht(f"In {a['tabu_gleich_chi']} von {a['bewiesen']} Instanzen mit bewiesenem χ; einmal einen Termin darüber "
          "(N = 60, S/N = 3, Mischanteil 0,6)")
    ueber = a["tabu_ueber_chi"]
    assert len(ueber) == 1 and (ueber[0]["N"], ueber[0]["sf"], ueber[0]["eps"]) == (60, 3, 0.6)
    assert ueber[0]["tabu"] - ueber[0]["chi"] == 1
    steht(f"besser in {a['tabu_besser_ds1']}, gleich in {a['tabu_gleich_ds1']}, schlechter in {a['tabu_schlechter_ds1']}")
    assert a["tabu_schlechter_ds1"] == 0
    d = a["ds1_je_eps"]
    steht(f"bei Mischanteil 0,1 in {d[0.1]}, bei 0,3 in {d[0.3]}, bei 0,6 in {d[0.6]} von je 90")
    g = a["gemischt_ds1"]
    steht(f"Mischanteil 0,3 und 0,6 in {min(g)} bis {max(g)} von 15")
    dicht = zellen[(30, 3, 0.6)]
    assert max(c["dichte"] for c in zellen.values()) == dicht["dichte"]
    steht(f"Dichte {de(dicht['dichte'], 2)}) dagegen in {dicht['ds1_gleich_chi']} von 15")
    o = a["omega_je_eps"]
    steht(f"ω = χ bewiesen in {o[0.1]}, {o[0.3]}, {o[0.6]} von je 90")
    m, se = a["greedy_minus_dsatur"]
    steht(f"im Mittel {de(m, 2)} ± {de(se, 2)} Termine mehr (gepaart über {a['instanzen']})")
    steht(f"in {a['greedy_best_besser']} von {a['instanzen']} Instanzen, DSATUR war besser in {a['greedy_best_schlechter']}")


def test_zu_wenig_termine():
    u1, u2 = E.unter_a(1), E.unter_a(2)
    steht(f"{u1['m']} Instanzen mit bewiesenem χ: Konfliktkanten im Mittel DSATUR mit k {de(u1['ds_kanten'], 2)}, "
          f"TabuCol {de(u1['tb_kanten'], 2)}")
    assert u1["tb_mehr_kanten"] == 0 and u2["tb_mehr_kanten"] == 0
    steht(f"mehr Personen-Paare in {u1['tb_mehr_paare']} von {u1['m']} Instanzen (bei k = χ − 2 in {u2['tb_mehr_paare']} "
          f"von {u2['m']})")
    steht(f"{u1['tb_mehr_paare']} und {u2['tb_mehr_paare']} von 250 statt 11 und 17")


def test_messung_b():
    b = E.summe_b()
    z = list(b["zellen"].values())
    kt = [r["kt"] for r in E.daten()["B"]]
    steht(f"die TabuCol schafft ({min(kt)} bis {max(kt)}); {b['faelle']} Fälle")
    steht(f"A(kt): {spanne([c['A_ersparnis'] for c in z], 1, 100)} % billiger (Mittel je Zelle). Plan K: "
          f"{spanne([c['K_ersparnis'] for c in z], 0, 100)} % billiger")
    k5 = sum(c["K5_unter_A0"] for c in z)
    steht(f"K(kt + 5) war in {k5} von {10 * len(z)} Instanzen billiger als A(kt)")
    steht(f"K(kt + 5) unter A(kt) in {k5} statt 39 von {10 * len(z)}")
    steht(f"kostet F das {spanne([c['F_durch_A'] for c in z], 2).replace(' bis', '- bis')}-Fache von A")
    steht(f"K kostet das {spanne([c['K_durch_A'] for c in z], 2).replace(' bis', '- bis')}-Fache von A und war in {b['K_billiger_A']} von "
          f"{b['faelle']} Fällen billiger als A")
    assert b["K_billiger_A"] == 0
    steht(f"R/A bei kt + 5 im Mittel {spanne([c['R_durch_A'] for c in z], 2)}")
    an = {dk: E.anteil_reihenfolge(dk=dk) for dk in (0, 2, 5, 10)}

    def p(dk):
        return de(100 * sum(an[dk]) / len(an[dk]), 1)

    steht(f"im Mittel {p(0)} % bei kt ({len(an[0])} Fälle mit F), {p(2)} / {p(5)} / {p(10)} % bei kt + 2 / + 5 / + 10")
    assert all(len(an[dk]) == 40 for dk in (5, 10))
    assert b["R_exakt"] == 0 and b["kleinstes_k"] >= 8
    steht(f"(k ≥ {b['kleinstes_k']}, keine Aufzählung)")
    # F ändert sich mit k nicht (per Konstruktion): je Instanz derselbe Wert für alle dk, wo F existiert.
    for N, e in ((30, 0.1), (30, 0.3), (60, 0.1), (60, 0.3)):
        for rep in range(10):
            f = {r["F"] for r in E.daten()["B"] if r["N"] == N and r["eps"] == e and r["rep"] == rep and r["F"] is not None}
            assert len(f) <= 1
    ab = E.daten()["abstimmen"]
    steht(f"sechs Einstellungen: {spanne(list(ab.values()), 2)} je Person")
    assert len(ab) == 6 and min(ab, key=ab.get) == "0.2|0.5"


def test_messung_c():
    c = E.summe_c()
    steht(f"CP-SAT bewies {c['bewiesen']} von {c['faelle']} Fällen; die Lokalsuche traf das Optimum in {c['treffer']} von "
          f"{c['bewiesen']}")
    je = [v for v in c["je"].values() if v["bewiesen"]]
    steht(f"R/Optimum im Mittel {spanne([v['R_opt'] for v in je], 2)}, K/Optimum {spanne([v['K_opt'] for v in je], 2)}")
    hoch = max(je, key=lambda v: v["K_opt"])
    zelle = next(key for key, v in c["je"].items() if v is hoch)
    assert hoch["bewiesen"] == 1 and zelle == (10, 2)
    steht(f"(der höchste Wert aus nur einem bewiesenen Fall bei N = {zelle[0]}, kt + {zelle[1]})")
    steht(f"{c['bewiesen']} statt 17 Fälle bewiesen; K/Optimum bis {de(max(v['K_opt'] for v in je), 2)} statt 1,78")
    s = E.schranke_b()
    steht(f"bewies {s['bewiesen']} von {s['laeufe']}, die Schranke blieb {s['schranke_max']:.0f}; in {s['besser_als_A']} von "
          f"{s['laeufe']} Läufen fand es einen billigeren Plan als die Lokalsuche (um {de(100 * s['besser_um'], 2)} %)")
    assert f"in {s['besser_als_A']} von {s['laeufe']} Läufen" in T.GRENZEN_TABELLE


def _carter_optimum(hand, k):
    best = None
    for plan in itertools.product(range(k), repeat=hand.n):
        r = pruefe_plan(hand.bel, hand.n, list(plan), k)
        if r["konfliktkanten"] == 0:
            best = r["carter"] if best is None else min(best, r["carter"])
    return best


@pytest.mark.parametrize("k,wert", [(3, 168), (4, 116), (5, 74), (6, 53)])
def test_handbeispiel(hand, k, wert):
    steht("Carter-Optimum bei 3 / 4 / 5 / 6 Terminen 168 / 116 / 74 / 53")
    assert _carter_optimum(hand, k) == wert


def test_handbeispiel_gedraengt_und_kempe(hand):
    steht("der gedrängte Plan (Klassen AF, CD, BE auf den ersten drei Terminen) kostet auch bei 5 Terminen 168; "
          "ein Kempe-Tausch im Optimum bei 5 Terminen führt auf 80")
    # Gedrängt: AF, BE, CD auf den Terminen 0, 1, 2 (AF und BE außen ist 168): AF=0, CD=1, BE=2.
    gedraengt = [0, 2, 1, 1, 2, 0]
    assert pruefe_plan(hand.bel, 6, gedraengt, 5)["carter"] == 168
    opt = [0, 4, 2, 2, 4, 0]  # AF in 1, CD in 3, BE in 5
    assert pruefe_plan(hand.bel, 6, opt, 5)["carter"] == 74
    kette = kempe_kette(hand.adj, opt, 0, 2)
    neu = [(2 if t == 0 else 0) if v in kette else t for v, t in enumerate(opt)]
    assert sorted(kette) == [0, 2, 3, 5]
    r = pruefe_plan(hand.bel, 6, neu, 5)
    assert r["konfliktkanten"] == 0 and r["carter"] == 80
    steht("ω = χ = 3")
