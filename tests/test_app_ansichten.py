"""AppTest je Preset, Ansicht und Reglerrand (DEMO-PLAYBOOK §1d Eckfall-Matrix): keine Ausnahme, keine Prüfer-Meldung
(`st.error`), alle Abschnitte da, Verdikte gesetzt."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import klp_constants as C

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
ABSCHNITTE = ("Wo kippt die Rangfolge?", "Zu wenig Termine", "Abstand statt Farbzahl", "Wie gut ist die Lokalsuche?",
              "Wo die Annahmen enden")


def _lauf(**werte):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    for key, wert in werte.items():
        for art in ("select_slider", "radio", "selectbox", "slider", "number_input"):
            try:
                getattr(at.sidebar, art)(key=key).set_value(wert)
                break
            except KeyError:
                continue
        else:
            raise AssertionError(key)
    at.run()
    _pruefe(at)
    return at


def _pruefe(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    titel = " ".join(s.value for s in at.subheader)
    assert all(a in titel for a in ABSCHNITTE), titel
    assert len(at.success) + len(at.info) + len(at.warning) >= 5  # je Experiment ein Verdikt


def test_standard():
    at = _lauf()
    assert any("χ = " in s.value for s in at.success)  # Standardfall: χ bewiesen


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _pruefe(at)


@pytest.mark.parametrize("werte", [
    dict(n_select=120, sf_select=3, eps_select=1.0, seed_input=C.SEED_MAX),
    dict(n_select=30, sf_select=1, eps_select=0.0, seed_input=0, unter_select=2, dk_slider=0),
    dict(n_select=90, sf_select=1, eps_select=0.5, dk_slider=10, zelle_select=C.ZELLEN_E4[2]),
    dict(n_select=30, sf_select=3, eps_select=0.6, unter_select=2, zelle_select=C.ZELLEN_E4[3], dk_slider=1),
])
def test_reglerraender(werte):
    _lauf(**werte)


def test_ansichten_e3_und_e4_umschalten():
    at = _lauf()
    at.radio(key="e3_ziel").set_value("Personen").run()
    _pruefe(at)
    for wahl in at.radio(key="e4_verfahren").options:
        at.radio(key="e4_verfahren").set_value(wahl).run()
        _pruefe(at)


def test_pdf_knopf_liefert_einen_download():
    at = _lauf()
    at.button(key="pdf_erstellen").click().run()
    _pruefe(at)
    assert at.session_state["pdf"][1][:4] == b"%PDF"
