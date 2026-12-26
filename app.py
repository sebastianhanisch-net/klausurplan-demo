# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
"""Klausurplan: feste Terminzahl, Abstand statt Farbzahl - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Erfundene Hochschule: Klausuren mit gemeinsamen Personen dürfen nicht im selben Termin liegen (Färbung des Konfliktgraphen),
und Personen brauchen Abstand zwischen ihren Klausuren (Carter-Kosten). Lauffähig mit: streamlit run app.py
"""

import modul_frisch

modul_frisch.aktualisieren(__file__)  # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import klp_constants as C
import klp_eingefroren as E
import klp_evaluation as ev
import klp_texte as T
import klp_visualization as V
from klp_belegung import bitmengen, personen_mit_ueberschneidung
from klp_layout import dunkles_design, kopf_css
from klp_pdf_export import plan_pdf
from klp_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    options,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)  # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Klausurplan – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _e1(n, sf, eps, seed):
    return ev.analyse_e1(n, sf, eps, seed)


@st.cache_data(show_spinner=False)
def _e3(n, sf, eps, seed, unter):
    return ev.analyse_e3(n, sf, eps, seed, unter)


@st.cache_data(show_spinner=False)
def _e4(eps, seed, dk):
    return ev.e4_live(eps, seed, dk)


st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🗓️ Klausurplan: feste Terminzahl, Abstand statt Farbzahl")
st.markdown(T.einleitung())

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/klausurplan-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Klausurplan darf niemandem zwei Prüfungen zur selben Zeit geben. Trotzdem kann jemand drei Klausuren an drei Terminen hintereinander haben. Darum vergibt diese Demo Strafpunkte, umso mehr, je näher zwei Klausuren einer Person liegen, und vergleicht an erfundenen Hochschulen mehrere Wege, einen Plan zu bauen.

Zusätzliche Termine helfen nur, wenn der Plan sie auch belegt. Wer die Klausuren auf die ersten Termine drängt, gewinnt durch eine längere Prüfungszeit nichts. Schon das bloße Nutzen der Termine senkt die Strafpunkte; wer außerdem Klausurgruppen gezielt auf Termine verteilt und einzelne Klausuren verschiebt, senkt sie in diesen Plänen noch weiter. Die Strafpunkte sind eine Vereinbarung, kein gemessener Stress.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/klausurplan-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert ein Klausurplan als Färbung", expanded=True):
    st.markdown(T.SO_FUNKTIONIERT)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Instanz")
    n = st.select_slider("Klausuren N", options=options("n_select"), key="n_select",
                         help="Je 10 Klausuren bilden einen Studiengang.")
    sf = st.radio("Personen je Klausur (S/N)", options=options("sf_select"), key="sf_select", horizontal=True,
                  help="Jede Person schreibt 4 Klausuren; S/N = 3 heißt dreimal so viele Personen wie Klausuren.")
    eps = st.select_slider("Mischanteil", options=options("eps_select"), key="eps_select",
                           format_func=lambda x: f"{x:.1f}".replace(".", ","),
                           help="Anteil der Klausuren einer Person, die nicht aus dem eigenen Studiengang kommen "
                                "(0 = reine Studiengänge, 1 = keine Studiengänge).")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)
    st.header("✂️ Zu wenig Termine")
    unter = st.radio("Termine unter der besten bekannten Zahl", options=options("unter_select"), key="unter_select",
                     horizontal=True)
    st.header("📏 Abstand")
    zelle = st.selectbox("Messreihe (eingefroren, S/N = 3)", options=options("zelle_select"), key="zelle_select")
    dk = st.slider("Zusätzliche Termine dk", *bounds("dk_slider"), key="dk_slider",
                   help="k = kt + dk; kt ist die kleinste Terminzahl, die TabuCol konfliktfrei schafft.")

sync_query_params({"n_select": int(n), "sf_select": int(sf), "eps_select": float(eps), "seed_input": int(seed),
                   "unter_select": int(unter), "zelle_select": zelle, "dk_slider": int(dk)})
n, sf, eps, seed, unter, dk = int(n), int(sf), float(eps), int(seed), int(unter), int(dk)

with st.spinner("Färbe den Konfliktgraphen (Greedy, DSATUR, TabuCol, Cliquenzahl) … das dauert einige Sekunden."):
    e1 = _e1(n, sf, eps, seed)

# --- E1 ---------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Wie viele Termine braucht der Plan?")
if not ev.pruefe_e1(e1):
    st.error("Prüfer: Ein Plan hat Überschneidungen oder die Clique ist keine Clique. Bitte melden; die Zahlen unten gelten nicht.")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Cliquenzahl ω (untere Schranke)", e1.omega)
m2.metric("DSATUR", f"{e1.ds1} Termine", delta=f"{e1.ds1 - e1.beste:+d} gegen die beste", delta_color="inverse")
m3.metric("TabuCol", f"{e1.tabu_k} Termine", delta=f"{e1.tabu_k - e1.beste:+d} gegen die beste", delta_color="inverse")
m4.metric("Greedy (20 Reihenfolgen)", f"{min(e1.greedy)} bis {max(e1.greedy)}")

kind, text = ev.verdict_e1(e1.omega, e1.beste, e1.quelle, e1.ds1, e1.tabu_k)
getattr(st, kind)(text)
st.plotly_chart(V.fig_terminzahlen(e1), width="stretch", key="e1_terminzahlen")
c1, c2 = st.columns(2)
c1.plotly_chart(V.fig_belegung(e1.inst), width="stretch", key="e1_belegung")
c2.plotly_chart(V.fig_konfliktgraph(e1.inst), width="stretch", key="e1_graph")
st.caption("Farbe = Studiengang. Mit großem Mischanteil verbinden mehr Kanten verschiedene Studiengänge.")
if st.button("📄 PDF des Plans erstellen", key="pdf_erstellen"):
    st.session_state["pdf"] = ((n, sf, eps, seed), plan_pdf(e1, n, sf, eps, seed))
if st.session_state.get("pdf", (None,))[0] == (n, sf, eps, seed):
    st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name="klausurplan.pdf", mime="application/pdf")

st.markdown("---")

# --- E2 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wo kippt die Rangfolge? (eingefrorene Messung)")
st.caption("Messung A: 15 Instanzen je Zelle, N = 30, 60, 120; S/N wie in der Seitenleiste. „χ“ ist bei offenem Beweis die beste "
           "bekannte Färbung (CP-SAT, 1 Worker, 10 s, nur im Tabellen-Erzeuger).")
zellen_sf = [c for c in E.tabelle_a() if c["sf"] == sf]
st.plotly_chart(V.fig_e2(zellen_sf, sf), width="stretch", key="e2_waermebild")
eps_mess = min((0.1, 0.3, 0.6), key=lambda e: (abs(e - eps), e))
if abs(eps_mess - eps) > 1e-9:
    st.caption(f"Mischanteil {ev.de(eps)} ist nicht gemessen; das Verdikt nennt den nächsten gemessenen Wert {ev.de(eps_mess)}.")
kind, text = ev.verdict_e2([c for c in zellen_sf if c["eps"] == eps_mess])
getattr(st, kind)(text)
st.markdown(T.text_e2_greedy())

st.markdown("---")

# --- E3 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Zu wenig Termine: Klausurpaare oder Personen?")
st.caption(f"DSATUR mit fester Terminzahl k gegen TabuCol ({C.TABU_ITER_UNTER:,} Iterationen ab dem DSATUR-Plan), live "
           "für die Instanz aus der Seitenleiste.".replace(",", "."))
e3 = _e3(n, sf, eps, seed, unter)
kind, text = ev.verdict_e3(e3, unter, e1.beste)
getattr(st, kind)(text)
if e3 is not None:
    ziel = st.radio("Zielgröße der Anzeige", ("Klausurpaare", "Personen"), horizontal=True, key="e3_ziel")
    st.plotly_chart(V.fig_e3(e3, ziel), width="stretch", key="e3_balken")
    masken = bitmengen(n, e1.inst.bel)
    p_ds = personen_mit_ueberschneidung(masken, e3.ds_plan, e3.k)
    p_tb = personen_mit_ueberschneidung(masken, e3.tb_plan, e3.k)
    st.caption(f"Betroffene Personen (mit zwei Klausuren im selben Termin): DSATUR {len(p_ds)}, TabuCol {len(p_tb)}. "
               f"Nur bei TabuCol betroffen: {', '.join(map(str, sorted(set(p_tb) - set(p_ds))[:20])) or 'keine'}"
               f"{' …' if len(set(p_tb) - set(p_ds)) > 20 else ''}.")
st.markdown(T.text_e3_messung())

st.markdown("---")

# --- E4 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Abstand statt Farbzahl (Falle: „gedrängt planen“, Farbe = Termin)")
st.markdown(T.text_e4())
N4, eps4 = C.ZELLE_PARAM[zelle]
kurve = E.kurve_b(N4, eps4)
st.plotly_chart(V.fig_e4_kurve(kurve, dk), width="stretch", key="e4_kurve")
kind, text = ev.verdict_e4(kurve[dk], dk, E.gepaart(N4, eps4, 0, dk, "K"), E.anteil_reihenfolge(N4, eps4, dk),
                           [r["A"] - r["R"] for r in E.zeilen_b(N4, eps4, dk)])
getattr(st, kind)(text)
st.markdown(f"**Live:** Ihre Instanz mit 30 Klausuren (S/N = 3), Mischanteil {ev.de(eps)} und Zufalls-Seed {seed} aus der "
            f"Seitenleiste, kt + {dk} Termine.")
with st.spinner("Rechne die vier Pläne (TabuCol, Reihenfolge, Lokalsuche) … das dauert einige Sekunden."):
    live = _e4(eps, seed, dk)
inst30 = ev.instanz(30, 90, eps, seed)
if not ev.pruefe_e4(inst30, live):
    st.error("Prüfer: Ein Plan hat Überschneidungen oder eine falsche Kostensumme. Bitte melden; die Zahlen unten gelten nicht.")
spalten = st.columns(4)
for sp, key in zip(spalten, ("F", "K", "R", "A")):
    wert = live[key]
    sp.metric(C.VERFAHREN_E4[key], "–" if wert is None else ev.de(wert / live["S"], 2),
              help="Carter-Kosten je Person" + (" (DSATUR braucht mehr als k Termine: kein gedrängter Plan)" if wert is None else ""))
st.caption(f"kt = {live['kt']}, k = {live['k']} Termine. Reihenfolge {'per Aufzählung (beweisbar beste)' if live['R_exakt'] else 'per Tausch-Lokalsuche (beste gefundene)'}.")
wahl = st.radio("Zeitleiste für", [C.VERFAHREN_E4[k] for k in ("A", "R", "K", "F") if live["plaene"][k] is not None],
                horizontal=True, key="e4_verfahren")
key_zl = next((k for k, v in C.VERFAHREN_E4.items() if v == wahl), "A")
st.plotly_chart(V.fig_e4_zeitleiste(inst30.bel, live["plaene"][key_zl], live["k"]), width="stretch", key="e4_zeitleiste")

st.markdown("---")

# --- E5 ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie gut ist die Lokalsuche? (eingefrorene Messung)")
summe_c = E.summe_c()
st.dataframe([
    {"Klausuren": N, "k": f"kt + {d}", "bewiesen": f"{v['bewiesen']} von {v['m']}", "Lokalsuche = Optimum": f"{v['treffer']} von {v['bewiesen']}",
     "Reihenfolge ÷ Optimum": ev.de(v["R_opt"], 2) if v["bewiesen"] else "–",
     "nur Konflikte ÷ Optimum": ev.de(v["K_opt"], 2) if v["bewiesen"] else "–"}
    for (N, d), v in sorted(summe_c["je"].items())], hide_index=True, width="stretch")
kind, text = ev.verdict_e5(summe_c, E.schranke_b())
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.GRENZEN_TABELLE)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.ANNAHMEN_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/klausurplan-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Klausuren, Personen und ihre Belegung, also wer welche Klausur schreibt, und eine feste Zahl von Terminen in einer Reihe. Gesucht ist ein Termin je Klausur, sodass niemand zwei Klausuren gleichzeitig hat und die Strafpunkte für dicht liegende Klausuren möglichst klein sind.

| Symbol | Bedeutung |
|---|---|
| $N, S$ | Zahl der Klausuren, Zahl der Personen |
| $E_s$ | Klausuren der Person $s$ |
| $w_{ij}$ | Zahl der Personen, die Klausur $i$ und $j$ schreiben |
| $k$ | Zahl der Termine |
| $t_i$ | Termin der Klausur $i$, eine Zahl von 1 bis $k$ |
| $\chi, \omega$ | kleinste Terminzahl ohne Konflikt, Cliquenzahl (untere Schranke) |
| $c(d)$ | Strafpunkte je gemeinsamer Person bei $d$ Terminen Abstand |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/klausurplan-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.FORMELN_MARKDOWN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
