"""Texte der App. Jede Befundzahl wird aus den eingefrorenen Messreihen gebildet (klp_eingefroren), nicht von Hand eingetragen;
tests/test_claims.py prüft dieselben Zahlen in der README."""

import klp_constants as C
import klp_eingefroren as E
from klp_evaluation import de


def _spanne(werte, stellen=1, faktor=100):
    lo, hi = min(werte) * faktor, max(werte) * faktor
    return de(lo, stellen) if de(lo, stellen) == de(hi, stellen) else f"{de(lo, stellen)} bis {de(hi, stellen)}"


def kennzahlen():
    """Die Zahlen der Kernbotschaft (aus Messung A und B)."""
    a, b = E.summe_a(), E.summe_b()
    z = b["zellen"].values()
    return dict(
        A_ersparnis=_spanne([c["A_ersparnis"] for c in z]),
        K_ersparnis=_spanne([c["K_ersparnis"] for c in z], 0),
        tabu=a["tabu_gleich_chi"], bewiesen=a["bewiesen"],
        ds_gemischt=f"{min(a['gemischt_ds1'])} bis {max(a['gemischt_ds1'])}" if min(a["gemischt_ds1"]) != max(a["gemischt_ds1"])
        else str(min(a["gemischt_ds1"])),
    )


def einleitung():
    k = kennzahlen()
    return (
        "Ein **Klausurplan** soll nicht nur ohne Überschneidung sein: Studierende brauchen auch **Abstand** zwischen ihren Klausuren. "
        "Gibt man mehr Termine frei, wird der Plan dafür viel besser, aber nur, wenn man die Termine auch nutzt. In unseren erfundenen "
        "Plänen (30 und 60 Klausuren, je Person 4, 10 Instanzen je Zelle, Abstand bepreist nach Carter) senkten fünf Termine mehr die "
        f"Abstandskosten der Lokalsuche im Mittel um **{k['A_ersparnis']} %**; schon ein Plan, der Abstände gar nicht beachtet und nur "
        f"alle Termine belegt, wurde um {k['K_ersparnis']} % billiger. Wer die Klausuren dagegen auf die wenigsten Termine drängt "
        "(„Farbe = Termin“), hat von zusätzlichen Terminen nichts. Die kleinste Terminzahl selbst fand **TabuCol** in "
        f"{k['tabu']} von {k['bewiesen']} Instanzen mit bewiesenem Optimum; **DSATUR** traf sie bei 60 und 120 Klausuren mit "
        f"gemischten Studiengängen (S/N = 3, Mischanteil 0,3 und 0,6) nur in {k['ds_gemischt']} von 15.\n\n"
        "Weiter unten: vier Abschnitte **🔬** (Rangfolge, zu wenig Termine, Abstand, Güte der Lokalsuche), **🚧 Wo die Annahmen enden** "
        "und die Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**."
    )


SO_FUNKTIONIERT = """
1. **Belegung:** Jede Person schreibt 4 Klausuren. Zwei Klausuren, die mindestens eine Person beide schreibt, stehen im
   **Konfliktgraphen** durch eine Kante verbunden; das Gewicht der Kante ist die Zahl dieser Personen.
2. **Termin = Farbe:** Ein Plan ohne Überschneidung gibt benachbarten Klausuren verschiedene Termine. Das ist eine
   **Knotenfärbung** (Graph Coloring); die kleinste Terminzahl heißt **chromatische Zahl χ**.
3. **Untere Schranke:** Eine **Clique** sind Klausuren, die paarweise verbunden sind; jede braucht einen eigenen Termin. Die
   größte Clique (**Cliquenzahl ω**) zeigt: weniger als ω Termine gehen nicht. Findet ein Verfahren einen Plan mit ω Terminen,
   ist χ = ω bewiesen.
4. **Abstand:** Zwei Klausuren einer Person im Abstand von 1, 2, 3, 4 oder 5 Terminen kosten 16, 8, 4, 2 oder 1 Punkte
   (**Carter-Kosten**, Carter, Laporte, Lee 1996); ausgewiesen je Person.

| Verfahren | Was es tut |
|---|---|
| **Greedy** | Klausuren in einer festen Reihenfolge; jede bekommt den ersten Termin ohne Nachbarn. Hier 20 Zufallsreihenfolgen. |
| **DSATUR** (Brélaz 1979) | Als Nächstes die Klausur mit den meisten verschiedenen Terminen bei den Nachbarn (Sättigung); Gleichstand: mehr ungefärbte Nachbarn, dann Zufall. |
| **TabuCol** (Hertz, de Werra 1987) | Feste Terminzahl k; verlegt je Schritt eine Klausur in Konflikt so, dass möglichst wenige Klausurpaare in Konflikt bleiben. Der Rückweg ist einige Schritte verboten (Tabu). Hier senkt TabuCol k ab dem DSATUR-Plan, solange es einen Plan ohne Konflikt findet. |
| **nur Konflikte vermeiden** (K) | TabuCol mit k Terminen ab einem Zufallsplan, hört beim ersten Plan ohne Konflikt auf; der Abstand spielt keine Rolle. |
| **gedrängt** (F, „Farbe = Termin“) | Die DSATUR-Färbung belegt die ersten Termine; zusätzliche Termine bleiben leer. |
| **gefundene Reihenfolge** (R) | Die Terminklassen von F auf die k Termine verteilt (Lücken erlaubt): bis k = 7 alle Reihenfolgen, sonst Tausch-Lokalsuche mit 20 Neustarts. |
| **Lokalsuche** (A) | Simulated Annealing ab R: verschiebt Klausuren in Termine ohne Nachbarn oder tauscht eine **Kempe-Kette** (die zusammenhängenden Klausuren zweier Termine tauschen ihre Termine); jeder Zug bleibt ohne Überschneidung. |
"""


def text_e2_greedy():
    a = E.summe_a()
    return (f"**Greedy gegen DSATUR:** Im Mittel über alle {a['instanzen']} Instanzen braucht Greedy (Mittel aus 20 Reihenfolgen) "
            f"{de(a['greedy_minus_dsatur'][0], 2)} ± {de(a['greedy_minus_dsatur'][1], 2)} Termine mehr als DSATUR (Mittel aus 5 "
            f"Zufalls-Seeds). Das beste von 20 Greedy-Reihenfolgen schlug DSATUR (Seed 1) aber in {a['greedy_best_besser']} von "
            f"{a['instanzen']} Instanzen; DSATUR war besser in {a['greedy_best_schlechter']}.")


def text_e3_messung():
    u1, u2 = E.unter_a(1), E.unter_a(2)
    return (f"**Messung A** (nur Instanzen mit bewiesenem χ): TabuCol hatte nie mehr Konfliktkanten als DSATUR mit k (es startet "
            f"dort), aber mehr betroffene Personen-Paare in {u1['tb_mehr_paare']} von {u1['m']} Instanzen bei k = χ − 1 und in "
            f"{u2['tb_mehr_paare']} von {u2['m']} bei k = χ − 2.")


def text_e4():
    b = E.summe_b()
    return (
        "Bei fester, großzügiger Terminzahl ist nicht die Farbzahl das Ziel, sondern der Abstand. Die Kurve ist eingefroren "
        "(Messung B, S/N = 3, 10 Instanzen je Messreihe, kt = kleinste Terminzahl, die TabuCol schafft). "
        f"Plan K war in {b['K_billiger_A']} von {b['faelle']} Fällen billiger als die Lokalsuche. Die Reihenfolge R ist hier "
        f"**immer die beste gefundene**, nicht die beweisbar beste: per Aufzählung bestimmt in {b['R_exakt']} von {b['faelle']} "
        f"Fällen (k ist hier mindestens {b['kleinstes_k']})."
    )


GRENZEN_TABELLE = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| Termine bilden eine **Kette ohne Tage und Wochenenden** | Echte Prüfungsphasen haben Tage mit mehreren Terminen und freie Wochenenden; die Carter-Kosten zählen dann anders. Nicht gemessen. | Vorlesungsplan-Demo der Reihe (weiche Bedingungen) |
| **Keine Räume, keine Kapazitäten** | Eine Klausur passt hier in jeden Termin. Mit Räumen reicht die Terminzahl allein nicht. | Vorlesungsplan-Demo der Reihe |
| **Erfundene Zufallsinstanzen** mit Studiengängen zu je 10 Klausuren | Färbung ist im schlechtesten Fall NP-schwer; die Zahlen hier gelten nur für diese Familie und diese Größen. | – |
| **TabuCol nicht abgestimmt**, 20.000 Iterationen je Terminzahl | Mit anderer Einstellung oder mehr Iterationen kann TabuCol öfter χ treffen. | – |
| **Keine Schranke für die Abstandskosten bei 30 und 60 Klausuren** | Bei 30 Klausuren fand CP-SAT (10 s) keine Schranke über 0, aber in 1 von 40 Läufen einen etwas billigeren Plan; bei 60 lief es nicht. Der Abstand der Lokalsuche zum Optimum ist dort unbekannt. | – |
"""

ANNAHMEN_MARKDOWN = """
**Annahmen.** Erfundene Hochschule: Studiengänge mit je 10 eigenen Klausuren, jede Person in einem Studiengang mit 4 Klausuren,
jede mit Wahrscheinlichkeit 1 − Mischanteil aus dem eigenen Studiengang. Abstand nach Carter (16, 8, 4, 2, 1 für 1 bis 5 Termine),
Termine als Kette. Alle Zufallszahlen aus SplitMix64 mit festem Zufalls-Seed.

**Grenzen.** Nur an erfundenen Instanzen geprüft. „Optimum“ und „bewiesen“ stehen nur dort, wo die Cliquenzahl oder CP-SAT
(Status OPTIMAL, eigener Prüfer) es zeigt; einen exakten Löser für χ und die Abstandskosten rechnet die App nicht, sie
bestimmt nur die Cliquenzahl exakt. Die Reihenfolge R ist ab k = 8 die beste
gefundene. TabuCol ist nicht abgestimmt; die Lokalsuche ist auf getrennten Zufalls-Seeds abgestimmt (6 Einstellungen,
gewählte am Rand des Rasters).

**Bekannte Probleme und Unsicherheiten.** Rechenzeiten in der Cloud sind nicht gemessen. Die Tabudauer (Zufall 0 bis 9 plus
0,6 mal Zahl der Klausuren in Konflikt) ist die Einstellung, mit der Moalic und Gondran (arXiv 1401.2184) TabuCol rechnen; sie
schreiben sie Galinier und Hao (1999) zu. Welche Arbeit wofür gelesen wurde, steht unter 📐.
"""

FORMELN_MARKDOWN = r"""
**Lesehilfe.** Gegeben sind Klausuren, Personen und ihre Belegung; gesucht ist ein Termin je Klausur.

| Symbol | Bedeutung |
|---|---|
| $N$, $S$ | Zahl der Klausuren, Zahl der Personen |
| $E_s$ | Klausuren der Person $s$ |
| $w_{ij}$ | Zahl der Personen, die Klausur $i$ und $j$ schreiben |
| $k$ | Zahl der Termine |
| $t_i \in \{1, \dots, k\}$ | Termin der Klausur $i$ |
| $\chi$, $\omega$ | kleinste Terminzahl ohne Konflikt, Cliquenzahl |

**Konfliktfrei (harte Bedingung).**

$$
t_i \neq t_j \quad \text{für alle } i < j \text{ mit } w_{ij} > 0
$$

**Kleinste Terminzahl.**

$$
\chi = \min \{ k : \text{es gibt } t \in \{1, \dots, k\}^N \text{ ohne Konflikt} \}, \qquad \omega \le \chi
$$

**Zu wenig Termine** ($k < \chi$): TabuCol minimiert die Zahl der Konfliktkanten; die App zählt daneben die Personen-Paare.

$$
\text{Konfliktkanten} = \bigl|\{ (i, j) : i < j,\ w_{ij} > 0,\ t_i = t_j \}\bigr|, \qquad \text{Personen-Paare} = \sum_{i < j,\ t_i = t_j} w_{ij}
$$

**Abstandskosten nach Carter** bei fester Terminzahl $k$ (ausgewiesen je Person, also geteilt durch $S$):

$$
\min_{t \text{ konfliktfrei}} \ \frac{1}{S} \sum_{i < j} w_{ij} \, c(|t_i - t_j|), \qquad c(d) = 2^{5-d} \text{ für } d = 1, \dots, 5, \quad c(d) = 0 \text{ für } d > 5
$$

Die Verfahren sind Heuristiken; exakt (CP-SAT, ein Worker) rechnet nur der Tabellen-Erzeuger der Demo, nicht die App.

**Literatur.** Gelesen: Aslan (arXiv 2306.00534) für die Strafe $2^{5-s}$ im Abstand von $s = 1$ bis $5$ Terminen auf den
Toronto-Instanzen und für den Kempe-Tausch; eine Datenseite der University of Nottingham
(people.cs.nott.ac.uk/pszrq/data.htm) dafür, dass diese Instanzen von Carter, Laporte und Lee (1996) stammen; Moalic und
Gondran (arXiv 1401.2184) für TabuCol und die Tabudauer; Lewis (arXiv 2602.18246) für die DSATUR-Regel. Nach diesen Quellen
zitiert, nicht im Original gelesen: Carter, Laporte, Lee, JORS 47(3), 1996; Hertz, de Werra, Computing 39(4), 1987; Galinier,
Hao, J. Comb. Optim. 3(4), 1999; Brélaz, CACM 22(4), 1979.
"""
