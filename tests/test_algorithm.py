"""Kern-Einheiten gegen die Mini-Instanz (Handwerte aus PLAN-03 / handbeispiele_03.py) und Eigenschaften (Delta = Neubewertung)."""

import itertools

import numpy as np
import pytest
from conftest import KL, plan_aus

from klp_belegung import bitmengen, gewichte, gleichzeitig, personen_mit_ueberschneidung, pruefe_plan
from klp_carter import (annehmen, beste_reihenfolge, carter_ls, carter_summe, delta_kempe, delta_verschieben, kempe_kette,
                        klassen_gewichte, reihenfolge_kosten, T_ENDE, temperatur)
from klp_faerben import dsatur, dsatur_k, greedy, greedy_zufall, konfliktkanten, kleinste_freie_farbe
from klp_instanz import erzeuge, instanz
from klp_rng import SplitMix64
from klp_tabucol import gamma_matrix, konflikte_aus_gamma, senke_k, tabucol, tabucol_min_k, tabudauer, zug_deltas
from klp_wahrheit import cliquenzahl, max_clique

BEST3 = {"A": 0, "F": 0, "C": 1, "D": 1, "B": 2, "E": 2}
OPT5 = {"A": 0, "F": 0, "C": 2, "D": 2, "B": 4, "E": 4}


# ---------------------------------------------------------------- Belegung und Prüfer


def test_konfliktgraph_des_handbeispiels(hand):
    W = hand.W
    assert hand.kanten == 12
    assert W[0, 1] == 2 and sorted(int(W[i, j]) for i in range(6) for j in range(i + 1, 6) if W[i, j]) == [1] * 11 + [2]
    assert all(len(a) == 4 for a in hand.adj)
    frei = {KL[i] + KL[j] for i in range(6) for j in range(i + 1, 6) if W[i, j] == 0}
    assert frei == {"AF", "BE", "CD"}


def test_pruefer_zaehlt_die_handwerte(hand):
    assert pruefe_plan(hand.bel, 6, plan_aus(BEST3), 3) == dict(gueltig=True, konfliktkanten=0, kollisionen=0, carter=168,
                                                                 carter_je=168 / 9)
    # AF und BE nicht außen: 16 · (5 + 4) + 8 · 4 = 176
    assert pruefe_plan(hand.bel, 6, plan_aus({"A": 0, "F": 0, "B": 1, "E": 1, "C": 2, "D": 2}), 3)["carter"] == 16 * 9 + 8 * 4
    assert pruefe_plan(hand.bel, 6, plan_aus(OPT5), 5)["carter"] == 74
    alle_null = pruefe_plan(hand.bel, 6, [0] * 6, 1)
    assert alle_null["konfliktkanten"] == 12 and alle_null["kollisionen"] == 3 + 1 + 1 + 1 + 3 + 1 + 1 + 1 + 1
    assert not pruefe_plan(hand.bel, 6, [0, 1, 2, 3, 4, 5], 5)["gueltig"]


def test_bitmengen_und_gleichzeitig(hand):
    m = bitmengen(6, hand.bel)
    assert m.shape == (6, 1) and m.dtype == np.uint64
    assert int(m[0, 0]) == (1 << 0) | (1 << 1) | (1 << 6) | (1 << 8)  # A: s1, s2, s7, s9
    plan = plan_aus({"A": 0, "B": 0, "C": 1, "D": 1, "E": 2, "F": 2})
    d = gleichzeitig(m, plan, 3)
    # Termin 0: AB -> s1, s9; Termin 1: CD -> keiner; Termin 2: EF -> s5
    assert [int(x[0]) for x in d] == [(1 << 0) | (1 << 8), 0, 1 << 4]
    assert personen_mit_ueberschneidung(m, plan, 3) == [0, 4, 8]


def test_bitmengen_ueber_64_personen_stimmen_mit_der_definition():
    bel = erzeuge(30, 150, 0.5, 4)
    m = bitmengen(30, bel)
    assert m.shape == (30, 3)
    for i in range(30):
        for a, cs in enumerate(bel):
            assert bool((int(m[i, a // 64]) >> (a % 64)) & 1) == (i in cs)


def test_gleichzeitig_findet_genau_die_personen_mit_kollision():
    rng = SplitMix64(5)
    for seed in range(20):
        bel = erzeuge(20, 70, 0.4, seed)
        plan = [rng.below(4) for _ in range(20)]
        erwartet = [a for a, cs in enumerate(bel) if len({plan[i] for i in cs}) < len(cs)]
        assert personen_mit_ueberschneidung(bitmengen(20, bel), plan, 4) == erwartet


# ---------------------------------------------------------------- Erzeuger


def test_erzeuger_belegung_und_reine_studiengaenge():
    bel = erzeuge(60, 180, 0.3, 11)
    assert len(bel) == 180 and all(len(set(c)) == 4 and all(0 <= i < 60 for i in c) for c in bel)
    assert bel == erzeuge(60, 180, 0.3, 11) and bel != erzeuge(60, 180, 0.3, 12)
    rein = erzeuge(60, 180, 0.0, 11)
    assert all(len({i // 10 for i in c}) == 1 for c in rein)  # Mischanteil 0: alle Klausuren aus dem eigenen Studiengang


def test_gewichte_symmetrisch_und_aus_der_belegung():
    bel = erzeuge(30, 90, 0.3, 3)
    W = gewichte(bel, 30)
    assert (W == W.T).all() and (np.diag(W) == 0).all()
    assert W.sum() // 2 == 90 * 6  # je Person C(4, 2) = 6 Paare


# ---------------------------------------------------------------- Färben


def test_greedy_braucht_im_handbeispiel_immer_drei_termine(hand):
    assert all(max(greedy(hand.adj, o)) + 1 == 3 for o in itertools.permutations(range(6)))
    assert kleinste_freie_farbe({0, 1, 3}) == 2


def test_dsatur_und_greedy_sind_konfliktfrei_und_dsatur_braucht_drei(hand):
    for s in range(20):
        p = dsatur(hand.adj, SplitMix64(s))
        assert max(p) + 1 == 3 and konfliktkanten(hand.adj, p) == 0
    inst = instanz(60, 180, 0.3, 7)
    zahlen, bester = greedy_zufall(inst.adj, SplitMix64(1), 20)
    assert len(zahlen) == 20 and max(bester) + 1 == min(zahlen)
    assert pruefe_plan(inst.bel, 60, bester, min(zahlen))["konfliktkanten"] == 0


def test_dsatur_mit_k_haelt_die_terminzahl(hand):
    p = dsatur_k(hand.adj, 2, SplitMix64(3))
    assert set(p) <= {0, 1} and konfliktkanten(hand.adj, p) >= 4  # bei 2 Terminen bleiben mindestens 4 Konfliktkanten


# ---------------------------------------------------------------- TabuCol


def test_gamma_und_zugdelta_stimmen_mit_neubewertung():
    inst = instanz(30, 90, 0.5, 2)
    rng = SplitMix64(9)
    for _ in range(30):
        k = 2 + rng.below(6)
        plan = [rng.below(k) for _ in range(30)]
        g = gamma_matrix(inst.adj, plan, k)
        f = konflikte_aus_gamma(g, plan)
        assert f == konfliktkanten(inst.adj, plan) == pruefe_plan(inst.bel, 30, plan, k)["konfliktkanten"]
        kv, delta = zug_deltas(g, plan)
        for j, v in enumerate(kv):
            for c in range(k):
                if c != plan[v]:
                    neu = list(plan)
                    neu[v] = c
                    assert delta[j, c] == konfliktkanten(inst.adj, neu) - f


def test_tabucol_erreicht_im_handbeispiel_drei_und_bei_zwei_terminen_vier_kanten(hand):
    k, plan, *_ = tabucol_min_k(hand.adj, [0, 1, 2, 3, 4, 5], 1, SplitMix64(1), 2000)
    assert k == 3 and konfliktkanten(hand.adj, plan) == 0
    p, f, _, _ = tabucol(hand.adj, 2, dsatur_k(hand.adj, 2, SplitMix64(1)), SplitMix64(2), 2000)
    assert f == 4 == konfliktkanten(hand.adj, p)


def test_tabucol_nie_schlechter_als_der_start():
    for seed in range(10):
        inst = instanz(30, 90, 0.6, seed)
        start = dsatur_k(inst.adj, 6, SplitMix64(seed))
        p, f, _, _ = tabucol(inst.adj, 6, start, SplitMix64(seed + 1), 300)
        assert f <= konfliktkanten(inst.adj, start) and f == konfliktkanten(inst.adj, p)


def test_tabudauer_liegt_im_band():
    rng = SplitMix64(4)
    for z in (0, 5, 20):
        werte = {tabudauer(rng, z) for _ in range(500)}
        assert min(werte) >= int(0.6 * z) and max(werte) <= 9 + int(0.6 * z) and len(werte) == 10


def test_senke_k_haelt_die_neue_terminzahl():
    inst = instanz(30, 90, 0.3, 1)
    p = dsatur(inst.adj, SplitMix64(1))
    k = max(p)
    assert max(senke_k(inst.adj, p, k)) < k


# ---------------------------------------------------------------- Carter


def test_klassengewichte_und_reihenfolge_des_handbeispiels(hand):
    B = klassen_gewichte(hand.W, plan_aus(BEST3), 3)
    assert B[0, 2] == 5 and B[0, 1] == 4 and B[1, 2] == 4  # AF–BE 5, AF–CD 4, BE–CD 4
    assert reihenfolge_kosten(B, [0, 1, 2]) == 16 * (4 + 4) + 8 * 5 == 168
    assert reihenfolge_kosten(B, [0, 2, 1]) == 16 * (5 + 4) + 8 * 4 == 176
    for k, opt in ((3, 168), (4, 116), (5, 74), (6, 53)):
        neu, c, exakt = beste_reihenfolge(hand.W, plan_aus(BEST3), k, SplitMix64(1))
        assert exakt and c == pruefe_plan(hand.bel, 6, neu, k)["carter"]
        if k <= 5:
            assert c == opt  # ab drei Klassen und fünf Terminen holt die Reihenfolge das Optimum


def test_carter_summe_gleich_pruefer():
    rng = SplitMix64(8)
    for seed in range(15):
        inst = instanz(30, 90, 0.3, seed)
        k = 3 + rng.below(12)
        plan = [rng.below(k) for _ in range(30)]
        r = pruefe_plan(inst.bel, 30, plan, k)
        assert carter_summe(inst.W, plan) == r["carter"]


def test_kempe_tausch_des_handbeispiels(hand):
    p = plan_aus(OPT5)
    kette = kempe_kette(hand.adj, p, KL.index("A"), 2)
    assert {KL[i] for i in kette} == {"A", "F", "C", "D"}
    assert delta_kempe(hand.W.tolist(), hand.adj, p, kette, 0, 2) == 80 - 74


def test_deltas_der_lokalsuche_gleich_neubewertung():
    rng = SplitMix64(12)
    for seed in range(8):
        inst = instanz(30, 90, 0.3, seed)
        p = dsatur(inst.adj, SplitMix64(seed))
        k = max(p) + 4
        Wl = inst.W.tolist()
        alt = carter_summe(inst.W, p)
        for _ in range(60):
            v, b = rng.below(30), rng.below(k)
            if b == p[v]:
                continue
            if not any(p[u] == b for u in inst.adj[v]):
                neu = list(p)
                neu[v] = b
                assert delta_verschieben(Wl, inst.adj, p, v, b) == carter_summe(inst.W, neu) - alt
            a = p[v]
            kette = kempe_kette(inst.adj, p, v, b)
            neu = [(b if p[x] == a else a) if x in kette else p[x] for x in range(30)]
            assert konfliktkanten(inst.adj, neu) == 0  # Kempe-Tausch bleibt konfliktfrei
            assert delta_kempe(Wl, inst.adj, p, kette, a, b) == carter_summe(inst.W, neu) - alt


def test_kempe_kette_ist_abgeschlossen():
    inst = instanz(30, 90, 0.3, 3)
    p = dsatur(inst.adj, SplitMix64(3))
    for v in range(30):
        kette = kempe_kette(inst.adj, p, v, (p[v] + 1) % (max(p) + 1))
        farben = {p[v], (p[v] + 1) % (max(p) + 1)}
        assert all(u in kette for x in kette for u in inst.adj[x] if p[u] in farben)


def test_lokalsuche_bleibt_konfliktfrei_und_meldet_ihre_kosten_richtig():
    for seed in range(4):
        inst = instanz(30, 90, 0.3, seed)
        p = dsatur(inst.adj, SplitMix64(seed))
        k = max(p) + 3
        best, c, _ = carter_ls(inst.W, inst.adj, p, k, SplitMix64(seed), 3000)
        r = pruefe_plan(inst.bel, 30, best, k)
        assert r["gueltig"] and r["konfliktkanten"] == 0 and r["carter"] == c <= carter_summe(inst.W, p)


@pytest.mark.parametrize("k,opt", [(3, 168), (4, 116), (5, 74), (6, 53)])
def test_lokalsuche_trifft_das_optimum_des_handbeispiels(hand, k, opt):
    start, _, _ = beste_reihenfolge(hand.W, plan_aus(BEST3), k, SplitMix64(1))
    best, c, _ = carter_ls(hand.W, hand.adj, start, k, SplitMix64(2), 3000)
    assert c == opt == pruefe_plan(hand.bel, 6, best, k)["carter"]


def test_annahmeregel_und_abkuehlung():
    rng = SplitMix64(1)
    zustand = rng.state
    assert annehmen(0, 1.0, rng) and annehmen(-5, 1.0, rng) and rng.state == zustand  # keine Zufallszahl bei d <= 0
    assert not annehmen(1000, 1.0, rng)
    assert temperatur(5.0, 0, 100) == 5.0 and temperatur(5.0, 99, 100) == pytest.approx(T_ENDE)


# ---------------------------------------------------------------- Cliquenzahl


def test_cliquenzahl_des_handbeispiels(hand):
    cl = max_clique(hand.adj)
    assert len(cl) == 3 == cliquenzahl(hand.adj)
    assert all(hand.W[a, b] > 0 for a, b in itertools.combinations(cl, 2))
