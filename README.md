# Klausurplan: feste Terminzahl, Abstand statt Farbzahl – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-klausurplan-demo.streamlit.app/)**

Stück der Linie **Stundenpläne** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Linie behandelt Stundenpläne als Färbungs- und Zuordnungsprobleme; weitere Stücke sind `kantenfaerbung-demo` (Lehrkräfte × Klassen als Kantenfärbung), `vorbelegung-demo`, `curriculum-timetabling-demo` (Vorlesungsplan mit Räumen und weichen Bedingungen) und `konferenzplan-demo` (Wünsche statt Pflichtkonflikte). Hier geht es um die Prüfungsphase einer erfundenen Hochschule: Klausuren bekommen Termine, keine Person darf zwei Klausuren zur selben Zeit schreiben, und zwischen den Klausuren einer Person soll Abstand liegen.

## Warum dieses Problem

Ein Klausurplan soll nicht nur ohne Überschneidung sein, Studierende brauchen auch Abstand zwischen ihren Klausuren. Gibt man mehr Termine frei, wird der Plan dafür viel besser, aber nur, wenn man die Termine auch nutzt: In unseren erfundenen Plänen (30 und 60 Klausuren, je Person 4, 10 Instanzen je Zelle, Abstand bepreist nach Carter) senkten fünf Termine mehr die Abstandskosten der Lokalsuche im Mittel um 50,9 bis 52,5 %; schon ein Plan, der Abstände gar nicht beachtet und nur alle Termine belegt, wurde um 30 bis 34 % billiger. Wer die Klausuren dagegen auf die wenigsten Termine drängt („Farbe = Termin“), hat von zusätzlichen Terminen nichts. Die kleinste Terminzahl selbst fand TabuCol in 249 von 250 Instanzen mit bewiesenem Optimum; DSATUR traf sie bei 60 und 120 Klausuren mit gemischten Studiengängen (S/N = 3, Mischanteil 0,3 und 0,6) nur in 0 bis 1 von 15.

## Modell

* **Belegung:** Studiengänge mit je 10 eigenen Klausuren; jede Person gehört zu einem Studiengang und schreibt 4 Klausuren, jede mit Wahrscheinlichkeit 1 − Mischanteil aus dem eigenen Studiengang, sonst aus allen. S/N ist die Zahl der Personen je Klausur (1 oder 3).
* **Konfliktgraph:** Zwei Klausuren mit mindestens einer gemeinsamen Person sind verbunden; das Gewicht ist die Zahl dieser Personen. Ein Plan ohne Überschneidung ist eine **Knotenfärbung** (Graph Coloring), die kleinste Terminzahl die **chromatische Zahl χ**, die größte Clique (**Cliquenzahl ω**) eine untere Schranke.
* **Zu wenig Termine** (k < χ): gezählt werden Konfliktkanten (Klausurpaare) und Personen-Paare (je Person und Klausurpaar im selben Termin eins).
* **Abstand:** Carter-Kosten 16, 8, 4, 2, 1 für zwei Klausuren einer Person im Abstand von 1 bis 5 Terminen (Carter, Laporte, Lee 1996), ausgewiesen je Person; die Termine bilden eine Kette ohne Tage und Wochenenden.

Die Formeln stehen im Expander **📐 Mathematische Formulierung** der App.

## Methodik

| Verfahren | Was es tut |
|---|---|
| Greedy | 20 Zufallsreihenfolgen; jede Klausur bekommt den ersten Termin ohne Nachbarn. |
| DSATUR (Brélaz 1979) | Nächste Klausur mit der größten Sättigung, Gleichstand: mehr ungefärbte Nachbarn, dann Zufall; 5 Zufalls-Seeds. |
| TabuCol (Hertz, de Werra 1987) | Feste Terminzahl, Literatureinstellung (Tabudauer nach Galinier, Hao 1999), nicht abgestimmt; senkt k ab dem DSATUR-Plan mit 20.000 Iterationen je k, unter χ 5.000. |
| K „nur Konflikte vermeiden“ | TabuCol mit k Terminen ab einem Zufallsplan, Ende beim ersten Plan ohne Konflikt. |
| F „gedrängt“ (Farbe = Termin) | DSATUR-Färbung auf den ersten Terminen; zusätzliche Termine bleiben leer. |
| R „gefundene Reihenfolge“ | Die Terminklassen von F auf k Termine verteilt: bis k = 7 alle Reihenfolgen, sonst Tausch-Lokalsuche mit 20 Neustarts. |
| A Lokalsuche | Simulated Annealing ab R mit Verschieben und Kempe-Tausch, 60.000 Bewertungen; T0-Faktor 0,2 und Kempe-Anteil 0,5, abgestimmt auf getrennten Zufalls-Seeds (sechs Einstellungen: 20,28 bis 21,49 je Person). |

Einen exakten Löser (CP-SAT mit einem Worker) für χ und die Abstandskosten rechnet nur der Tabellen-Erzeuger (`tools/klp_make_tables.py`), nicht die App; die App bestimmt nur die Cliquenzahl exakt (und zählt die Reihenfolgen bis k = 7 vollständig auf). Alle Zufallszahlen aus SplitMix64 (`klp_rng.py`). Live rechnet die App E1, E3 und die Lokalsuche von E4 bei 30 Klausuren; die Raster E2, die Kurve von E4 und E5 sind eingefroren (`klp_tabellen.json`; der Erzeuger prüft jeden Plan mit dem eigenen Prüfer über die Personen, `--check` rechnet die Tabellen neu und vergleicht).

## Befunde (gemessen, keine Behauptungen)

**Messung A** (Termine ohne Konflikt): 18 Zellen, N ∈ {30, 60, 120}, S/N ∈ {1, 3}, Mischanteil ∈ {0,1; 0,3; 0,6}, 15 Instanzen je Zelle, zusammen 270; Zufalls-Seeds ab 100000. Zähleinheit: Instanzen.

| Frage | Befund |
|---|---|
| Wie oft ist χ bewiesen? | In 250 von 270 Instanzen (ω = Farbzahl oder CP-SAT, 10 s); die 20 offenen liegen alle bei N = 120, S/N = 3, Mischanteil 0,3 und 0,6. CP-SAT fand in 2 von 111 Läufen eine bessere Färbung als TabuCol. (`tests/test_claims.py::test_messung_a`) |
| Trifft TabuCol χ? | In 249 von 250 Instanzen mit bewiesenem χ; einmal einen Termin darüber (N = 60, S/N = 3, Mischanteil 0,6). Gegen DSATUR (Seed 1): besser in 132, gleich in 138, schlechter in 0 (es startet vom DSATUR-Plan). (`test_messung_a`) |
| Trifft DSATUR χ? | DSATUR (Seed 1) = χ (bzw. beste bekannte Färbung, wo χ offen ist) bei Mischanteil 0,1 in 78, bei 0,3 in 31, bei 0,6 in 29 von je 90. Bei N = 60 und 120, S/N = 3, Mischanteil 0,3 und 0,6 in 0 bis 1 von 15; in der dichtesten Zelle (N = 30, S/N = 3, Mischanteil 0,6, Dichte 0,71) dagegen in 11 von 15. Die Cliquenschranke wird mit der Mischung schwach: ω = χ bewiesen in 89, 53, 17 von je 90. (`test_messung_a`) |
| Greedy gegen DSATUR | Greedy braucht im Mittel 1,61 ± 0,05 Termine mehr (gepaart über 270). Das beste von 20 Greedy-Reihenfolgen schlug DSATUR (Seed 1) in 14 von 270 Instanzen, DSATUR war besser in 142. (`test_messung_a`) |
| Zu wenig Termine (k = χ − 1) | 250 Instanzen mit bewiesenem χ: Konfliktkanten im Mittel DSATUR mit k 8,83, TabuCol 3,02; TabuCol hatte nie mehr Konfliktkanten, aber mehr Personen-Paare in 14 von 250 Instanzen (bei k = χ − 2 in 8 von 250). (`test_zu_wenig_termine`) |

**Messung B** (Abstand): N ∈ {30, 60}, S/N = 3, Mischanteil 0,1 und 0,3, 10 Instanzen je Zelle, k = kt + 0 bis kt + 10 mit kt = kleinste Terminzahl, die TabuCol schafft (9 bis 11); 440 Fälle. Zähleinheit: Instanzen, gepaart.

| Frage | Befund |
|---|---|
| Was bringen fünf Termine mehr? | Lokalsuche A(kt + 5) gegen A(kt): 50,9 bis 52,5 % billiger (Mittel je Zelle). Plan K: 30 bis 34 % billiger, und K(kt + 5) war in 40 von 40 Instanzen billiger als A(kt). (`test_messung_b`) |
| Falle „gedrängt planen: Farbe = Termin“ | F ändert sich mit k nicht (per Konstruktion); bei kt + 5 kostet F das 2,32- bis 2,88-Fache von A. K kostet das 1,64- bis 1,85-Fache von A und war in 0 von 440 Fällen billiger als A. (`test_messung_b`) |
| Reicht die Reihenfolge? (Negativbefund) | Keine Falle: R/A bei kt + 5 im Mittel 1,11 bis 1,20. Die gefundene Reihenfolge holt von der Einsparung zwischen F und A im Mittel 73,1 % bei kt (25 Fälle mit F), 84,8 / 90,8 / 95,2 % bei kt + 2 / + 5 / + 10. R ist die beste gefundene, nicht die beweisbar beste (k ≥ 9, keine Aufzählung). (`test_messung_b`) |

**Messung C** (Wahrheit für die Abstandskosten): kleinere Familie mit 3 Klausuren je Person, N ∈ {8, 10}, Mischanteil 0,3, 5 Instanzen je N, k ∈ {kt, kt + 2}, CP-SAT 20 s.

| Frage | Befund |
|---|---|
| Findet die Lokalsuche das Optimum? | CP-SAT bewies 16 von 20 Fällen; die Lokalsuche traf das Optimum in 16 von 16. R/Optimum im Mittel 1,02 bis 1,06, K/Optimum 1,22 bis 1,97 (der höchste Wert aus nur einem bewiesenen Fall bei N = 10, kt + 2). (`test_messung_c`) |
| Und bei 30 Klausuren? | CP-SAT (10 s, gestartet mit dem Plan der Lokalsuche) bewies 0 von 40, die Schranke blieb 0; in 1 von 40 Läufen fand es einen billigeren Plan als die Lokalsuche (um 0,45 %). Der Abstand zum Optimum ist dort unbekannt. (`test_messung_c`) |

**Handbeispiel** (sechs Klausuren, neun Personen; `tests/conftest.py`): ω = χ = 3; Carter-Optimum bei 3 / 4 / 5 / 6 Terminen 168 / 116 / 74 / 53; der gedrängte Plan (Klassen AF, CD, BE auf den ersten drei Terminen) kostet auch bei 5 Terminen 168; ein Kempe-Tausch im Optimum bei 5 Terminen führt auf 80. (`tests/test_algorithm.py`, `test_claims.py::test_handbeispiel`)

## Befunde und Korrekturen gegenüber dem Plan

Neu gemessen mit eigenen Seeds; die Planwerte stammen aus einer Vormessung mit anderem Zufalls-Seed-Bereich.
* TabuCol = χ in 249 statt 245 von 250; DSATUR (Seed 1) = χ je Mischanteil 78 / 31 / 29 statt 76 / 28 / 31; dichteste Zelle 11 statt 9 von 15.
* TabuCol mit mehr Personen-Paaren als DSATUR: 14 und 8 von 250 statt 11 und 17 (die Richtung „χ − 2 öfter“ hält nicht).
* Ersparnis der Lokalsuche 50,9 bis 52,5 % statt 51,5 bis 51,9 %; K 30 bis 34 % statt 31 bis 33 %; K(kt + 5) unter A(kt) in 40 statt 39 von 40.
* Messung C: 16 statt 17 Fälle bewiesen; K/Optimum bis 1,97 statt 1,78.
* Neu: Bei 30 Klausuren fand CP-SAT einmal einen billigeren Plan als die Lokalsuche; die Lokalsuche ist dort also nicht immer die beste bekannte Lösung.

## Ehrliche Grenzen

* Erfundene Zufallsinstanzen einer Familie; Färbung ist im schlechtesten Fall NP-schwer. Die Zahlen gelten nur für die gemessenen Zellen.
* Termine als Kette ohne Tage, Wochenenden, Räume und Kapazitäten.
* TabuCol ist nicht abgestimmt; mit mehr Iterationen kann es öfter χ treffen.
* Für die Abstandskosten fand CP-SAT bei 30 Klausuren (10 s) keine Schranke über 0, bei 60 lief es nicht; „Optimum“ steht nur für bewiesene Fälle bei 8 und 10 Klausuren.
* Rechenzeiten in der Cloud sind nicht gemessen.

## Literatur

* Aslan, A. (2023), arXiv 2306.00534: Strafe 2^(5−s) im Abstand von s = 1 bis 5 Terminen auf den Toronto-Instanzen, Kempe-Tausch.
* Datenseite der University of Nottingham (https://people.cs.nott.ac.uk/pszrq/data.htm): die Toronto-Instanzen stammen von Carter, Laporte und Lee (1996).
* Moalic, L. und Gondran, A., arXiv 1401.2184: TabuCol (Hertz, de Werra 1987) und die Tabudauer Zufall 0 bis 9 + 0,6 · Klausuren in Konflikt, die sie Galinier und Hao (1999) zuschreiben.
* Lewis, R. (2026), arXiv 2602.18246: die DSATUR-Regel (Brélaz 1979).

Die Originalarbeiten von 1979 bis 1999 werden nach diesen Quellen zitiert und sind nicht selbst gelesen.

## Verifikation

- **Kern:** Handbeispiel (`tests/conftest.py`) mit Handwerten für Konfliktgraph, Färbung, Carter-Kosten, Klassengewichte und Kempe-Tausch; jedes Delta (TabuCol, Verschieben, Kempe) gleich der vollen Neubewertung (`tests/test_algorithm.py`).
- **Orakel gegen die Definition:** χ und Carter-Optimum gegen Aufzählung kleiner Instanzen, Cliquenzahl gegen networkx, CP-SAT gegen Aufzählung, Prüfer über die Personen statt über die Gewichte, Umnummerieren und Spiegeln (`tests/test_oracle_klausurplan.py`).
- **Randfälle, Verdikte, Presets:** `tests/test_edge_cases.py`, `tests/test_verdicts.py`, `tests/test_presets.py` (jedes Preset zeigt, was sein Name sagt).
- **Oberfläche:** AppTest für Standard, jedes Preset, jede Ansicht und die Reglerränder (`tests/test_app.py`, `tests/test_app_ansichten.py`), Layout, Footer, Laufzeit-Importe, frisches Nachladen der Hilfsmodule.
- **Zahlen:** jede Zahl dieser README in `tests/test_claims.py` aus `klp_tabellen.json`; Kopie der Zufallsquelle gegen eingefrorene Werte (`tests/test_rng_kopie.py`).
- **Tests:** 162 Tests, alle grün.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `klp_belegung.py` | Belegung als Bitmengen, Prüfer „wer hat welche Termine gleichzeitig“, Gewichte, Nachbarn |
| `klp_instanz.py` | Erzeuger der Belegungen (Studiengänge, Mischanteil) |
| `klp_faerben.py` | Greedy, DSATUR, DSATUR mit k Terminen |
| `klp_tabucol.py` | TabuCol (Delta-Matrix, Zugwahl, Tabudauer, Aspiration) |
| `klp_carter.py` | Carter-Kosten, Reihenfolge, Lokalsuche mit Kempe-Tausch |
| `klp_wahrheit.py` | Cliquenzahl (Bron–Kerbosch) |
| `klp_rng.py` | SplitMix64 (Kopie mit Kopier-Test) |
| `klp_evaluation.py` | Rechnungen der Ansichten, Verdikte |
| `klp_eingefroren.py` | Auswertung der eingefrorenen Messreihen |
| `klp_tabellen.json` | Eingefrorene Messungen A, B, C |
| `klp_texte.py` | Texte der App, Zahlen aus den Messreihen |
| `klp_constants.py` | Regler-Grenzen, Annahmen, Farben, Presets |
| `klp_presets.py` | Permalink, Presets, Zufalls-Seed-Button |
| `klp_layout.py` | Fester Kopf |
| `klp_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `klp_pdf_export.py` | Plan als PDF |
| `modul_frisch.py` | Hilfsmodule nach einem Update frisch laden |
| `tools/` | Tabellen-Erzeuger, CP-SAT-Modelle, Auswertung, Zeitmessung, Preset-Suche |
| `requirements.txt` | Laufzeit-Bibliotheken |
| `requirements-dev.txt` | Laufzeit plus pytest, networkx, ortools |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

* Kein exakter Löser in der App (CP-SAT nur im Erzeuger und in den Tests).
* Keine Tage, Wochenenden und Räume; die gehören zum Vorlesungsplan (`curriculum-timetabling-demo`).
* TabuCol mit Personen als Zielgröße statt Klausurpaaren ist nicht gemessen.

## Lokal ausführen

Python 3.14 (wie in der Cloud).

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
python tools/klp_make_tables.py --check   # rechnet die eingefrorenen Tabellen neu (lang)
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2. Idee, Modell, Code und Erklärtexte KI-gestützt; Prüfung automatisiert und in Stichproben.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
