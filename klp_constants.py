"""Konstanten: Reglergrenzen, Verfahrensparameter, Farben und Voreinstellungen.

Rechenaufwand am Reglermaximum (N = 120, S/N = 3, Mischanteil 1,0): Greedy 20 · O(N²), DSATUR O(N²), Cliquenzahl
exakt (Bron–Kerbosch, bei den Dichten hier Millisekunden), TabuCol höchstens 20.000 Iterationen je Terminzahl mit
O(N · k) numpy-Arbeit je Iteration. Gemessene Zeiten: tools/klp_zeitmessung.py (kein Test)."""

# --- Instanz (E1 bis E3, live)
N_WERTE = (30, 60, 90, 120)  # Klausuren; je Studiengang 10
DEFAULT_N = 60
SF_WERTE = (1, 3)  # Personen je Klausur (S/N); jede Person schreibt 4 Klausuren
DEFAULT_SF = 3
EPS_MIN, EPS_MAX, EPS_STEP, DEFAULT_EPS = 0.0, 1.0, 0.1, 0.3
SEED_MAX = 999_999

# --- Verfahren (wie in der Vormessung des Plans; TabuCol nicht abgestimmt)
GREEDY_REIHENFOLGEN = 20
DSATUR_SEEDS = 5
TABU_ITER_MIN_K = 20_000  # TabuCol-Iterationen je Terminzahl beim Senken
TABU_ITER_UNTER = 5_000  # TabuCol-Iterationen bei zu wenig Terminen (E3)
K_ITER_NUR_KONFLIKTE = 50_000  # TabuCol ab Zufallsstart für den Plan K (E4)
LS_BUDGET = 60_000  # Bewertungen der Carter-Lokalsuche (E4)
LS_T0_FAKTOR = 0.2  # aus der Abstimmung (tools/klp_make_tables.py, Seeds ab 9000)
LS_KEMPE_ANTEIL = 0.5

# --- E3: Termine unter der besten bekannten Terminzahl
UNTER_WERTE = (1, 2)
DEFAULT_UNTER = 1

# --- E4: zusätzliche Termine über kt (kt = kleinste Terminzahl, die TabuCol schafft)
DK_MIN, DK_MAX, DEFAULT_DK = 0, 10, 5
ZELLEN_E4 = ("N = 30, Mischanteil 0,1", "N = 30, Mischanteil 0,3", "N = 60, Mischanteil 0,1", "N = 60, Mischanteil 0,3")
ZELLE_PARAM = {ZELLEN_E4[0]: (30, 0.1), ZELLEN_E4[1]: (30, 0.3), ZELLEN_E4[2]: (60, 0.1), ZELLEN_E4[3]: (60, 0.3)}
DEFAULT_ZELLE = ZELLEN_E4[1]
VERFAHREN_E4 = {
    "F": "gedrängt (Farbe = Termin)",
    "K": "nur Konflikte vermeiden",
    "R": "gefundene Reihenfolge",
    "A": "Lokalsuche (Abstand)",
}

TABELLEN_DATEI = "klp_tabellen.json"

# --- Farben
FARBEN_VERFAHREN = {"Greedy": "#9e9e9e", "DSATUR": "#4c78a8", "TabuCol": "#2F6B65", "ω": "#e45756",
                    "F": "#e45756", "K": "#f58518", "R": "#4c78a8", "A": "#2F6B65"}
FARBE_STUDIENGANG = ("#4c78a8", "#f58518", "#54a24b", "#e45756", "#72b7b2", "#b279a2", "#ff9da6", "#9d755d",
                     "#bab0ac", "#eeca3b", "#2F6B65", "#8c564b")

# --- Voreinstellungen (gewählt nach der Neumessung; tests/test_presets.py prüft je Preset, was Name und Verdikt sagen)
PRESETS = {
    "Standardfall (Voreinstellung)": {"n": 60, "sf": 3, "eps": 0.3, "seed": 2, "unter": 1, "zelle": ZELLEN_E4[1], "dk": 5},
    "Reine Studiengänge": {"n": 30, "sf": 3, "eps": 0.1, "seed": 2, "unter": 1, "zelle": ZELLEN_E4[0], "dk": 5},
    "TabuCol trifft mehr Personen": {"n": 30, "sf": 3, "eps": 0.3, "seed": 6, "unter": 1, "zelle": ZELLEN_E4[1], "dk": 5},
    "Keine zusätzlichen Termine": {"n": 60, "sf": 3, "eps": 0.3, "seed": 2, "unter": 1, "zelle": ZELLEN_E4[1], "dk": 0},
    "Zehn zusätzliche Termine": {"n": 60, "sf": 3, "eps": 0.3, "seed": 2, "unter": 1, "zelle": ZELLEN_E4[3], "dk": 10},
}
PRESET_HELP = {
    "Standardfall (Voreinstellung)": "60 Klausuren, gemischte Studiengänge: DSATUR braucht mehr Termine als nötig. Abstand: fünf Termine mehr.",
    "Reine Studiengänge": "30 Klausuren, kaum Mischung: alle Verfahren erreichen die Cliquenzahl.",
    "TabuCol trifft mehr Personen": "Zu wenig Termine: TabuCol hat weniger Klausurpaare in Konflikt, aber mehr betroffene Personen als DSATUR.",
    "Keine zusätzlichen Termine": "Abstand bei der kleinsten Terminzahl: zusätzliche Termine gibt es nicht.",
    "Zehn zusätzliche Termine": "Abstand mit zehn zusätzlichen Terminen, 60 Klausuren.",
}
