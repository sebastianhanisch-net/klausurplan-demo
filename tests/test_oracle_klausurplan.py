"""Orakel gegen die Definition (DEMO-PLAYBOOK §12): Aufzählung aller Pläne kleiner Instanzen, Prüfer über die Personen,
networkx für die Cliquenzahl, CP-SAT-Modelle des Tabellen-Erzeugers gegen die Aufzählung. Keine Funktion der Demo dient als
eigene Wahrheit."""

import itertools

import pytest

from klp_carter import beste_reihenfolge, carter_ls, carter_summe, reihenfolge_kosten, klassen_gewichte
from klp_faerben import dsatur
from klp_instanz import aus_belegung, erzeuge
from klp_rng import SplitMix64
from klp_tabucol import tabucol_min_k
from klp_wahrheit import max_clique

CW = {1: 16, 2: 8, 3: 4, 4: 2, 5: 1}


def kosten_definition(bel, plan):
    """Unabhängig vom Code der Demo: (Personen-Paare im selben Termin, Carter-Summe) über jede Person."""
    koll = carter = 0
    for cs in bel:
        for a, b in itertools.combinations(sorted(set(cs)), 2):
            d = abs(plan[a] - plan[b])
            koll += d == 0
            carter += CW.get(d, 0)
    return koll, carter


def klein(seed, n=None):
    rng = SplitMix64(seed)
    n = n or 5 + rng.below(3)
    bel = erzeuge(n, 2 * n, 0.4, seed, je=3, gruppe=3)
    return aus_belegung(n, bel)


def chi_aufzaehlung(inst):
    for k in range(1, inst.n + 1):
        if any(kosten_definition(inst.bel, p)[0] == 0 for p in itertools.product(range(k), repeat=inst.n)):
            return k


def carter_opt_aufzaehlung(inst, k):
    werte = [kosten_definition(inst.bel, p) for p in itertools.product(range(k), repeat=inst.n)]
    werte = [c for koll, c in werte if koll == 0]
    return min(werte) if werte else None


@pytest.mark.parametrize("seed", range(40))
def test_chi_schranken_und_tabucol_gegen_aufzaehlung(seed):
    inst = klein(seed)
    chi = chi_aufzaehlung(inst)
    omega = len(max_clique(inst.adj))
    ds = dsatur(inst.adj, SplitMix64(seed))
    k, plan, *_ = tabucol_min_k(inst.adj, ds, omega, SplitMix64(seed + 1), 2000)
    assert omega <= chi <= k <= max(ds) + 1
    assert k == chi  # bei bis zu 7 Klausuren findet TabuCol die kleinste Terminzahl
    assert kosten_definition(inst.bel, plan)[0] == 0


def test_lokalsuche_gegen_aufzaehlung_des_carter_optimums():
    treffer = faelle = 0
    for seed in range(15):
        inst = klein(100 + seed, n=6)
        ds = dsatur(inst.adj, SplitMix64(seed))
        for k in (max(ds) + 1, max(ds) + 2):
            opt = carter_opt_aufzaehlung(inst, k)
            start, _, _ = beste_reihenfolge(inst.W, ds, k, SplitMix64(seed))
            best, c, _ = carter_ls(inst.W, inst.adj, start, k, SplitMix64(seed + 7), 2000)
            assert kosten_definition(inst.bel, best) == (0, c) and c >= opt  # nie unter dem Optimum, Kosten richtig gezählt
            faelle += 1
            treffer += c == opt
    assert treffer >= 0.9 * faelle, (treffer, faelle)


def test_reihenfolge_aufzaehlung_gegen_alle_zuordnungen_und_lokalsuche():
    for seed in range(20):
        inst = klein(200 + seed, n=7)
        ds = dsatur(inst.adj, SplitMix64(seed))
        k = max(ds) + 2
        B = klassen_gewichte(inst.W, ds, k)
        best_auf = min(reihenfolge_kosten(B, q) for q in itertools.permutations(range(k)))
        neu, c, exakt = beste_reihenfolge(inst.W, ds, k, SplitMix64(1))
        assert exakt and c == best_auf == kosten_definition(inst.bel, neu)[1]
        _, c_ls, exakt_ls = beste_reihenfolge(inst.W, ds, k, SplitMix64(1), aufzaehlen_bis=0)
        assert not exakt_ls and c_ls >= best_auf


def test_cliquenzahl_gegen_networkx():
    nx = pytest.importorskip("networkx")
    for seed in range(60):
        inst = aus_belegung(25, erzeuge(25, 30 + seed, 0.2 + 0.01 * seed, seed))
        G = nx.Graph()
        G.add_nodes_from(range(25))
        G.add_edges_from((v, u) for v in range(25) for u in inst.adj[v] if u > v)
        assert len(max_clique(inst.adj)) == max(len(c) for c in nx.find_cliques(G))


def test_cpsat_modelle_des_erzeugers_gegen_aufzaehlung():
    pytest.importorskip("ortools")
    from klp_cpsat import carter_cpsat, chi_cpsat

    for seed in range(8):
        inst = klein(300 + seed, n=6)
        chi = chi_aufzaehlung(inst)
        cl = max_clique(inst.adj)
        v, bew, plan = chi_cpsat(inst.adj, cl, inst.n, time_limit=10.0)
        assert bew and v == chi and kosten_definition(inst.bel, plan)[0] == 0
        for k in (chi, chi + 1):
            v, bew, plan, lb = carter_cpsat(inst.W, inst.adj, k, time_limit=10.0)
            assert bew and v == carter_opt_aufzaehlung(inst, k) == kosten_definition(inst.bel, plan)[1]


def test_umnummerieren_und_spiegeln_aendern_die_kosten_nicht():
    rng = SplitMix64(4)
    for seed in range(10):
        inst = klein(400 + seed, n=7)
        k = 6
        plan = [rng.below(k) for _ in range(inst.n)]
        perm = list(range(inst.n))
        rng.shuffle(perm)  # Klausur i heißt jetzt perm[i]
        bel2 = [tuple(perm[i] for i in cs) for cs in inst.bel]
        plan2 = [0] * inst.n
        for i in range(inst.n):
            plan2[perm[i]] = plan[i]
        assert kosten_definition(bel2, plan2) == kosten_definition(inst.bel, plan)
        assert carter_summe(inst.W, [k - 1 - t for t in plan]) == carter_summe(inst.W, plan)  # Spiegeln der Termine
