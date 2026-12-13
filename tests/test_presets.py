"""Presets: vollständig, gültig, Standard = Voreinstellung; und jedes Preset zeigt, was sein Name und sein Verdikt sagen
(nachgerechnet, nicht angenommen; Auswahlregel in tools/klp_preset_suche.py)."""

import klp_constants as C
import klp_eingefroren as E
import klp_evaluation as ev
import klp_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_presetwerte_liegen_in_den_reglern():
    for preset in C.PRESETS.values():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            if spec.options is not None:
                assert preset[key] in spec.options, (key, preset[key])
            else:
                assert spec.lo <= preset[key] <= spec.hi


def test_standard_preset_gleich_voreinstellung():
    std = C.PRESETS["Standardfall (Voreinstellung)"]
    assert all(std[key] == P.SETTING_SPECS[sk].default for key, sk in P.PRESET_KEYS.items())
    assert next(iter(C.PRESETS)) == "Standardfall (Voreinstellung)"


def test_permalink_rastet_ein_und_begrenzt():
    assert P.einrasten(P.SETTING_SPECS["n_select"], 100) == 90
    assert P.einrasten(P.SETTING_SPECS["eps_select"], 0.33) == 0.3
    assert P.einrasten(P.SETTING_SPECS["dk_slider"], 99) == C.DK_MAX
    assert P.einrasten(P.SETTING_SPECS["zelle_select"], "unbekannt") is None


def _e1(name):
    p = C.PRESETS[name]
    return ev.analyse_e1(p["n"], p["sf"], p["eps"], p["seed"])


def test_standardfall_zeigt_dsatur_ueber_bewiesenem_chi():
    e = _e1("Standardfall (Voreinstellung)")
    assert e.bewiesen and e.ds1 > e.beste
    kind, text = ev.verdict_e1(e.omega, e.beste, e.quelle, e.ds1, e.tabu_k)
    assert kind == "success" and "mehr als nötig" in text


def test_reine_studiengaenge_alle_verfahren_erreichen_omega():
    e = _e1("Reine Studiengänge")
    assert e.omega == e.ds1 == e.tabu_k == min(e.greedy) and C.PRESETS["Reine Studiengänge"]["eps"] == 0.1
    assert "DSATUR und TabuCol erreichen diese untere Schranke" in ev.verdict_e1(e.omega, e.beste, e.quelle, e.ds1, e.tabu_k)[1]


def test_tabucol_trifft_mehr_personen():
    p = C.PRESETS["TabuCol trifft mehr Personen"]
    e3 = ev.analyse_e3(p["n"], p["sf"], p["eps"], p["seed"], p["unter"])
    assert e3.tb["kollisionen"] > e3.ds["kollisionen"] and e3.tb["konfliktkanten"] <= e3.ds["konfliktkanten"]
    assert ev.verdict_e3(e3, p["unter"], _e1("TabuCol trifft mehr Personen").beste)[0] == "warning"


def _verdict_e4(name):
    p = C.PRESETS[name]
    N, eps = C.ZELLE_PARAM[p["zelle"]]
    dk = p["dk"]
    return ev.verdict_e4(E.zelle_b(N, eps, dk), dk, E.gepaart(N, eps, 0, dk, "K"), E.anteil_reihenfolge(N, eps, dk),
                         [r["A"] - r["R"] for r in E.zeilen_b(N, eps, dk)])


def test_keine_zusaetzlichen_termine_ohne_effekt():
    kind, text = _verdict_e4("Keine zusätzlichen Termine")
    assert kind == "info" and "Keine zusätzlichen Termine" in text and "spart" not in text


def test_presets_mit_zusaetzlichen_terminen_zeigen_die_ersparnis():
    for name in ("Standardfall (Voreinstellung)", "Zehn zusätzliche Termine", "Reine Studiengänge"):
        kind, text = _verdict_e4(name)
        assert kind == "success" and "Schon das bloße Nutzen der Termine spart" in text, name
