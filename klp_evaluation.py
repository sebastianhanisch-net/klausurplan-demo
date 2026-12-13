"""Auswertung: die Rechnungen hinter den Experimenten (E1, E3, E4) und die Verdikte als reine Funktionen.

Jedes Ergebnis wird vor der Anzeige mit `klp_belegung.pruefe_plan` über die Personen nachgezählt (`pruefe_*`)."""

from dataclasses import dataclass

import klp_constants as C
from klp_belegung import pruefe_plan
from klp_carter import beste_reihenfolge, carter_ls, carter_summe, gedraengt
from klp_faerben import dsatur, dsatur_k, greedy_zufall
from klp_instanz import instanz
from klp_rng import SplitMix64
from klp_tabucol import tabucol, tabucol_min_k
from klp_wahrheit import max_clique

# Zufalls-Seeds der Verfahren je Instanz (aus dem Seed der Instanz abgeleitet, wie in der Vormessung)


def seed_greedy(s):
    return s * 7 + 1


def seed_dsatur(s, i):
    return s * 11 + i


def seed_tabu(s):
    return s * 13 + 5


def seed_unter(s, dk, art):
    return s * (17 if art == "dsatur" else 19) + dk


# ------------------------------------------------------------------------------------------------------------------ E1


@dataclass(frozen=True)
class ErgebnisE1:
    inst: object
    greedy: tuple  # Terminzahlen der 20 Reihenfolgen
    dsatur: tuple  # Terminzahlen der 5 DSATUR-Seeds
    ds_plan: tuple  # DSATUR-Plan (erster Seed)
    tabu_k: int
    tabu_plan: tuple
    tabu_it: int
    clique: tuple

    @property
    def omega(self):
        return len(self.clique)

    @property
    def ds1(self):
        return self.dsatur[0]

    @property
    def beste(self):
        """Kleinste gefundene Terminzahl (TabuCol startet vom DSATUR-Plan, ist also nie schlechter)."""
        return min(self.tabu_k, min(self.greedy), min(self.dsatur))

    @property
    def bewiesen(self):
        return self.beste == self.omega

    @property
    def quelle(self):
        """Verfahren, das die beste Terminzahl fand (TabuCol zuerst, dann Greedy, dann ein anderer DSATUR-Seed)."""
        if self.tabu_k == self.beste:
            return "TabuCol"
        return "Greedy" if min(self.greedy) == self.beste else "DSATUR (anderer Zufalls-Seed)"


def analyse_e1(n, sf, eps, seed):
    inst = instanz(n, sf * n, eps, seed)
    gz, _ = greedy_zufall(inst.adj, SplitMix64(seed_greedy(seed)), C.GREEDY_REIHENFOLGEN)
    ds_plaene = [dsatur(inst.adj, SplitMix64(seed_dsatur(seed, i))) for i in range(C.DSATUR_SEEDS)]
    cl = max_clique(inst.adj)
    tk, tplan, tit, _, _ = tabucol_min_k(inst.adj, ds_plaene[0], len(cl), SplitMix64(seed_tabu(seed)), C.TABU_ITER_MIN_K)
    return ErgebnisE1(inst, tuple(gz), tuple(max(p) + 1 if p else 0 for p in ds_plaene), tuple(ds_plaene[0]), tk,
                      tuple(tplan), tit, tuple(cl))


def pruefe_e1(e):
    """Unabhängige Nachzählung: TabuCol- und DSATUR-Plan konfliktfrei über die Personen, Clique wirklich eine Clique."""
    r_t = pruefe_plan(e.inst.bel, e.inst.n, e.tabu_plan, e.tabu_k)
    r_d = pruefe_plan(e.inst.bel, e.inst.n, e.ds_plan, e.ds1)
    cl_ok = all(e.inst.W[a, b] > 0 for i, a in enumerate(e.clique) for b in e.clique[i + 1:])
    return r_t["gueltig"] and r_t["konfliktkanten"] == 0 and r_d["gueltig"] and r_d["konfliktkanten"] == 0 and cl_ok


# ------------------------------------------------------------------------------------------------------------------ E3


@dataclass(frozen=True)
class ErgebnisE3:
    k: int
    ds_plan: tuple
    tb_plan: tuple
    ds: dict  # Prüfer-Ergebnis über die Personen
    tb: dict


def analyse_e3(n, sf, eps, seed, unter):
    """Zu wenig Termine: k = beste bekannte Terminzahl − unter; DSATUR mit k gegen TabuCol (5.000 Iterationen ab DSATUR)."""
    e1 = analyse_e1(n, sf, eps, seed)
    k = e1.beste - unter
    if k < 1:
        return None
    inst = e1.inst
    pd = dsatur_k(inst.adj, k, SplitMix64(seed_unter(seed, unter, "dsatur")))
    pt, _, _, _ = tabucol(inst.adj, k, pd, SplitMix64(seed_unter(seed, unter, "tabu")), C.TABU_ITER_UNTER)
    return ErgebnisE3(k, tuple(pd), tuple(pt), pruefe_plan(inst.bel, n, pd, k), pruefe_plan(inst.bel, n, pt, k))


# ------------------------------------------------------------------------------------------------------------------ E4


def kt_und_plan(inst, seed):
    """kt = kleinste Terminzahl, die TabuCol ab dem DSATUR-Plan (erster Seed) konfliktfrei schafft; dazu Plan und DSATUR-Plan."""
    ds = dsatur(inst.adj, SplitMix64(seed_dsatur(seed, 0)))
    w = len(max_clique(inst.adj))
    kt, tplan, *_ = tabucol_min_k(inst.adj, ds, w, SplitMix64(seed_tabu(seed)), C.TABU_ITER_MIN_K)
    return kt, tplan, ds


def e4_fall(inst, seed, kt, tplan, ds, dk, t0_faktor=C.LS_T0_FAKTOR, kempe_anteil=C.LS_KEMPE_ANTEIL, budget=C.LS_BUDGET):
    """Die vier Pläne bei k = kt + dk Terminen, alle konfliktfrei:
    K nur Konflikte (TabuCol ab Zufallsstart, hört bei 0 Konflikten auf; scheitert er, der TabuCol-Plan bei kt),
    F gedrängt (DSATUR-Farbe = Termin, nur wenn DSATUR mit k Terminen auskommt),
    R gefundene Reihenfolge der Klassen von F (sonst des TabuCol-Plans bei kt) auf k Termine,
    A Lokalsuche ab R. Rückgabe dict mit Plänen und Carter-Summen."""
    n = inst.n
    k = kt + dk
    rng = SplitMix64(seed * 101 + dk)
    pk, fk, _, _ = tabucol(inst.adj, k, [rng.below(k) for _ in range(n)], rng, C.K_ITER_NUR_KONFLIKTE)
    if fk > 0:
        pk = list(tplan)
    pf = gedraengt(ds) if max(ds) + 1 <= k else None
    basis = pf if pf is not None else list(tplan)
    pr, cr, exakt = beste_reihenfolge(inst.W, basis, k, SplitMix64(seed * 103 + dk))
    pa, ca, _ = carter_ls(inst.W, inst.adj, pr, k, SplitMix64(seed * 107 + dk), budget, t0_faktor, kempe_anteil)
    return dict(k=k, kt=kt, dk=dk, S=inst.s, plaene=dict(K=list(pk), F=pf, R=list(pr), A=list(pa)),
                K=carter_summe(inst.W, pk), F=carter_summe(inst.W, pf) if pf is not None else None, R=cr, A=ca,
                R_exakt=exakt)


def e4_live(eps, seed, dk, n=30):
    """Eine Instanz der Messreihe (S/N = 3) live: kt bestimmen, dann die vier Pläne bei kt + dk."""
    inst = instanz(n, 3 * n, eps, seed)
    kt, tplan, ds = kt_und_plan(inst, seed)
    return e4_fall(inst, seed, kt, tplan, ds, dk)


def pruefe_e4(inst, fall):
    """Jeder Plan konfliktfrei über die Personen, und jede Carter-Summe stimmt mit dem Prüfer überein."""
    for key in "KFRA":
        p = fall["plaene"][key]
        if p is None:
            continue
        r = pruefe_plan(inst.bel, inst.n, p, fall["k"])
        if not (r["gueltig"] and r["konfliktkanten"] == 0 and r["carter"] == fall[key]):
            return False
    return True


# ------------------------------------------------------------------------------------------------------------------ Verdikte
# Reine Funktionen (Art, Text); die App ruft getattr(st, Art)(Text). tests/test_verdicts.py prüft jeden Zweig.


def de(x, stellen=1):
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def termine(n):
    return f"{n} Termin" if n == 1 else f"{n} Termine"


def unterscheidbar(diffs):
    """Rauschregel: ein gepaarter Unterschied gilt als messbar, wenn |Mittel| mindestens zwei Standardfehler beträgt."""
    diffs = list(diffs)
    n = len(diffs)
    if n < 2:
        return False
    m = sum(diffs) / n
    se = (sum((d - m) ** 2 for d in diffs) / (n - 1) / n) ** 0.5
    return abs(m) >= 2 * se and m != 0


def verdict_e1(omega, beste, quelle, ds1, tabu):
    """E1: Cliquenzahl, beste gefundene Terminzahl (mit dem Verfahren, das sie fand), DSATUR (Seed 1), TabuCol."""
    kopf = f"ω = {omega}, TabuCol {tabu}, DSATUR {ds1}"
    if quelle != "TabuCol":
        kopf += f", beste gefundene {beste} ({quelle})"
    if beste == omega:
        if ds1 == beste:
            return "success", (f"{kopf}: χ = {beste} ist bewiesen, denn die Clique aus {omega} Klausuren braucht {termine(omega)}. "
                               "DSATUR und TabuCol erreichen diese untere Schranke.")
        return "success", (f"{kopf}: χ = {beste} ist bewiesen, denn die Clique aus {omega} Klausuren braucht {termine(omega)}. "
                           f"DSATUR braucht {termine(ds1 - beste)} mehr als nötig.")
    return "info", (f"{kopf}: χ liegt zwischen {omega} und {beste}, **nicht bewiesen**. Die Cliquenzahl ist nur eine untere Schranke; "
                    "ob es mit weniger Terminen geht, könnte erst ein exakter Löser zeigen (die App rechnet keinen).")


def verdict_e2(zellen):
    """E2: Zellen der Messung A zu einem Mischanteil und S/N, je N = 30, 60, 120 (15 Instanzen je Zelle)."""
    eps, sf = zellen[0]["eps"], zellen[0]["sf"]
    ds = " / ".join(str(c["ds1_gleich_chi"]) for c in zellen)
    tb = " / ".join(str(c["tabu_gleich_chi"]) for c in zellen)
    offen = sum(c["m"] - c["chi_bew"] for c in zellen)
    zusatz = (f" In {offen} der Instanzen ist χ nicht bewiesen; dort zählt die beste bekannte Färbung als χ." if offen else "")
    if all(c["ds1_gleich_chi"] == c["m"] and c["tabu_gleich_chi"] == c["m"] for c in zellen):
        return "success", (f"Mischanteil {de(eps)}, S/N = {sf}: Hier sind alle gleich. DSATUR und TabuCol treffen χ in jeder der "
                           f"15 Instanzen je Größe.{zusatz}")
    return "info", (f"Mischanteil {de(eps)}, S/N = {sf}: DSATUR (Seed 1) trifft χ in {ds} von je 15 Instanzen (N = 30 / 60 / 120), "
                    f"TabuCol in {tb}.{zusatz}")


def verdict_e3(e3, unter, beste):
    """E3: zu wenig Termine. `e3` ist None, wenn beste − unter < 1."""
    if e3 is None:
        return "info", f"Mit {beste} − {unter} Terminen gibt es keinen Plan: mindestens ein Termin ist nötig."
    ds, tb = e3.ds, e3.tb
    mit = "Mit 1 Termin" if e3.k == 1 else f"Mit {e3.k} Terminen"
    text = (f"{mit} ({unter} unter der besten bekannten Zahl): TabuCol {tb['konfliktkanten']} Konfliktkanten, "
            f"{tb['kollisionen']} Personen-Paare im selben Termin; DSATUR mit k: {ds['konfliktkanten']}, {ds['kollisionen']}.")
    if tb["kollisionen"] > ds["kollisionen"]:
        return "warning", text + (" TabuCol hat weniger oder gleich viele Klausurpaare in Konflikt, trifft hier aber **mehr Personen**: "
                                  "es zählt Klausurpaare, nicht Personen.")
    if tb["kollisionen"] == ds["kollisionen"] and tb["konfliktkanten"] == ds["konfliktkanten"]:
        return "info", text + " Beide Pläne sind in beiden Zählungen gleich gut."
    return "success", text + " TabuCol ist in keiner der beiden Zählungen schlechter."


def verdict_e4(z, dk, k_ersparnis, anteil, a_minus_r):
    """E4: z = zelle_b bei dk; k_ersparnis = gepaarte Ersparnis von K gegen kt (je Instanz);
    anteil = (F − R) ÷ (F − A) je Fall mit F > A; a_minus_r = A − R je Instanz (für die Rauschregel)."""
    def w(key):
        return de(z[key]["mittel"], 1) if z[key]["n"] else "–"

    f_n, m = z["F"]["n"], z["m"]
    f_teil = "" if f_n == m else f" ({f_n} von {m} Instanzen)"
    text = (f"Mit kt + {dk} Terminen (Mittel über {m} Instanzen, Carter-Kosten je Person): gedrängt {w('F')}{f_teil}, "
            f"nur Termine nutzen {w('K')}, "
            f"gefundene Reihenfolge {w('R')}, Lokalsuche {w('A')}.")
    if not unterscheidbar(a_minus_r):
        text += " Reihenfolge und Lokalsuche sind hier nicht zu unterscheiden (Unterschied unter zwei Standardfehlern)."
    if dk == 0:
        return "info", text + (" **Keine zusätzlichen Termine:** Hier gibt es nichts zu nutzen; alle Pläne haben kt Termine. "
                               "Was zusätzliche Termine bringen, zeigt erst ein dk > 0.")
    mk = sum(k_ersparnis) / len(k_ersparnis)
    if unterscheidbar(k_ersparnis):
        text += f" Schon das bloße Nutzen der Termine spart hier im Mittel {de(100 * mk)} % gegenüber kt (Plan K, gepaart)."
    else:
        text += " Plan K mit kt + dk und mit kt Terminen sind nicht zu unterscheiden (Unterschied unter zwei Standardfehlern)."
    if anteil:
        text += (f" Die gefundene Reihenfolge holt bei diesem k im Mittel {de(100 * sum(anteil) / len(anteil))} % der Einsparung "
                 "vom gedrängten Plan zur Lokalsuche.")
    text += " Der gedrängte Plan ändert sich mit k nicht: die zusätzlichen Termine bleiben leer."
    return "success", text


def verdict_e5(c, b):
    """E5: Zusammenfassung der Messung C (kleine Instanzen, CP-SAT 20 s) und der CP-SAT-Läufe der Messung B."""
    besser = b.get("besser_als_A", 0)
    n30 = (f"Bei 30 Klausuren bewies CP-SAT (10 s, gestartet mit dem Plan der Lokalsuche) {b['bewiesen']} von {b['laeufe']}; ")
    if besser:
        n30 += (f"in {besser} von {b['laeufe']} Läufen fand es einen billigeren Plan als die Lokalsuche (um höchstens "
                f"{de(100 * b['besser_um'], 2)} %). Dort ist die Lokalsuche also nicht einmal immer die beste bekannte Lösung; "
                "ihr Abstand zum Optimum ist unbekannt.")
    else:
        n30 += "dort ist das Ergebnis der Lokalsuche die beste bekannte Lösung, ohne Aussage über den Abstand zum Optimum."
    if c["bewiesen"] == 0:
        return "info", "Nicht bewiesen: das Ergebnis der Lokalsuche ist die beste bekannte Lösung. " + n30
    return "info", (f"An einer kleineren Familie (3 Klausuren je Person, 8 und 10 Klausuren) bewies CP-SAT das Optimum in "
                    f"{c['bewiesen']} von {c['faelle']} Fällen; die Lokalsuche traf es in {c['treffer']} von {c['bewiesen']}. "
                    + n30)
