"""Permalink (Begrenzen und Einrasten), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import klp_constants as C

EPS_WERTE = tuple(round(i / 10, 1) for i in range(11))  # Mischanteil 0,0 … 1,0 als feste Liste (exakte Gleichheit mit Presets)


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: object = None
    hi: object = None
    options: tuple | None = None  # Auswahlregler: nur diese Werte (Permalink rastet auf den nächsten ein)


SETTING_SPECS = {
    "n_select": SettingSpec("n", int, C.DEFAULT_N, C.N_WERTE[0], C.N_WERTE[-1], C.N_WERTE),
    "sf_select": SettingSpec("sf", int, C.DEFAULT_SF, C.SF_WERTE[0], C.SF_WERTE[-1], C.SF_WERTE),
    "eps_select": SettingSpec("eps", float, C.DEFAULT_EPS, EPS_WERTE[0], EPS_WERTE[-1], EPS_WERTE),
    "seed_input": SettingSpec("seed", int, C.PRESETS["Standardfall (Voreinstellung)"]["seed"], 0, C.SEED_MAX),
    "unter_select": SettingSpec("unter", int, C.DEFAULT_UNTER, C.UNTER_WERTE[0], C.UNTER_WERTE[-1], C.UNTER_WERTE),
    "zelle_select": SettingSpec("zelle", str, C.DEFAULT_ZELLE, C.ZELLEN_E4[0], C.ZELLEN_E4[-1], C.ZELLEN_E4),
    "dk_slider": SettingSpec("dk", int, C.DEFAULT_DK, C.DK_MIN, C.DK_MAX),
}
PRESET_KEYS = {"n": "n_select", "sf": "sf_select", "eps": "eps_select", "seed": "seed_input", "unter": "unter_select",
               "zelle": "zelle_select", "dk": "dk_slider"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def options(state_key):
    return list(SETTING_SPECS[state_key].options)


def einrasten(spec, value):
    """Wert aus der Adresszeile auf die Reglergrenzen begrenzen bzw. auf die nächste erlaubte Option setzen."""
    if spec.options is not None:
        if value in spec.options:
            return value
        if spec.caster is str:
            return None
        return min(spec.options, key=lambda o: (abs(o - value), o))
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, begrenzt bzw. eingerastet."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = einrasten(spec, spec.caster(qp[spec.url_param]))
            except (ValueError, TypeError):
                continue
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: aus dem Preset, sonst den Standardwert (DEMO-PLAYBOOK §2, Punkt 3)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
