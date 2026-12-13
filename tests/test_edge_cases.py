"""Randfälle der Kernroutinen (PLAN-03, Abschnitt Tests): keine Kante, eine Clique, k = 1, k = χ, reine Studiengänge,
eine Person mit nur einer Klausur, zwei Klausuren."""

from klp_belegung import pruefe_plan
from klp_carter import beste_reihenfolge, carter_ls, carter_summe
from klp_faerben import dsatur, dsatur_k, greedy
from klp_instanz import aus_belegung, instanz
from klp_rng import SplitMix64
from klp_tabucol import tabucol, tabucol_min_k
from klp_wahrheit import cliquenzahl


def test_keine_kante_alles_in_einen_termin():
    inst = aus_belegung(5, [(0,), (1,), (2,), (3,), (4,)])  # jede Person nur eine Klausur
    assert inst.kanten == 0 and cliquenzahl(inst.adj) == 1
    assert dsatur(inst.adj, SplitMix64(1)) == [0] * 5 and greedy(inst.adj, range(5)) == [0] * 5
    k, plan, *_ = tabucol_min_k(inst.adj, [0] * 5, 1, SplitMix64(1), 100)
    assert k == 1 and pruefe_plan(inst.bel, 5, plan, 1) == dict(gueltig=True, konfliktkanten=0, kollisionen=0, carter=0,
                                                                  carter_je=0.0)


def test_eine_clique_braucht_n_termine():
    inst = aus_belegung(5, [(0, 1, 2, 3, 4)])
    assert cliquenzahl(inst.adj) == 5 and max(dsatur(inst.adj, SplitMix64(2))) + 1 == 5
    p, f, _, _ = tabucol(inst.adj, 4, dsatur_k(inst.adj, 4, SplitMix64(1)), SplitMix64(2), 500)
    assert f == 1  # fünf Klausuren auf vier Terminen: mindestens ein Paar teilt sich einen Termin


def test_k_gleich_eins():
    inst = aus_belegung(3, [(0, 1), (1, 2)])
    p, f, it, _ = tabucol(inst.adj, 1, [0, 0, 0], SplitMix64(1), 100)
    assert p == [0, 0, 0] and f == 2 and it == 0  # nichts zu verlegen
    best, c, acc = carter_ls(inst.W, inst.adj, [0, 1, 0], 1, SplitMix64(1), 100)
    assert acc == 0 and c == carter_summe(inst.W, [0, 1, 0])
    assert beste_reihenfolge(inst.W, [0, 0, 0], 1, SplitMix64(1))[1] == 0


def test_k_gleich_chi_lokalsuche_bleibt_konfliktfrei():
    inst = aus_belegung(3, [(0, 1), (1, 2)])
    best, c, _ = carter_ls(inst.W, inst.adj, [0, 1, 0], 2, SplitMix64(3), 200)
    r = pruefe_plan(inst.bel, 3, best, 2)
    assert r["konfliktkanten"] == 0 and r["carter"] == c == 32  # zwei Personen, je Abstand 1: 2 · 16


def test_zwei_klausuren():
    inst = aus_belegung(2, [(0, 1), (0, 1)])
    assert inst.W[0, 1] == 2 and cliquenzahl(inst.adj) == 2
    # Abstand 1 kostet 2 · 16, Abstand 5 kostet 2 · 1: mit 6 Terminen legt die Reihenfolge sie an die Ränder
    neu, c, exakt = beste_reihenfolge(inst.W, [0, 1], 6, SplitMix64(1))
    assert exakt and c == 2 and abs(neu[0] - neu[1]) == 5


def test_reine_studiengaenge_zerfallen_in_komponenten():
    inst = instanz(30, 90, 0.0, 5)
    for v in range(30):
        assert all(u // 10 == v // 10 for u in inst.adj[v])  # Kanten nur innerhalb eines Studiengangs
