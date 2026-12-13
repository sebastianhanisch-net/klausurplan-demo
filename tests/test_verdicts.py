"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jeder Zweig der Art."""

import klp_evaluation as ev


def test_e1_bewiesen_alle_gleich():
    kind, text = ev.verdict_e1(9, 9, "TabuCol", 9, 9)
    assert kind == "success" and "ω = 9, TabuCol 9, DSATUR 9" in text and "χ = 9 ist bewiesen" in text
    assert "DSATUR und TabuCol erreichen diese untere Schranke" in text


def test_e1_bewiesen_dsatur_darueber():
    kind, text = ev.verdict_e1(9, 9, "TabuCol", 11, 9)
    assert kind == "success" and "DSATUR braucht 2 Termine mehr als nötig" in text
    assert "DSATUR braucht 1 Termin mehr" in ev.verdict_e1(9, 9, "TabuCol", 10, 9)[1]


def test_e1_nicht_bewiesen_nennt_die_spanne():
    kind, text = ev.verdict_e1(7, 10, "TabuCol", 12, 10)
    assert kind == "info" and "χ liegt zwischen 7 und 10, **nicht bewiesen**" in text and "bewiesen." not in text.split("**")[0]


def test_e1_nennt_ein_anderes_verfahren_als_quelle():
    kind, text = ev.verdict_e1(8, 9, "Greedy", 10, 10)
    assert "beste gefundene 9 (Greedy)" in text and "zwischen 8 und 9" in text


def _zellen(ds, tb, bew=15, eps=0.3, sf=3):
    return [dict(N=N, eps=eps, sf=sf, m=15, chi_bew=bew, ds1_gleich_chi=d, tabu_gleich_chi=t) for N, d, t in zip((30, 60, 120), ds, tb)]


def test_e2_zaehlt_je_groesse_und_nennt_offene_beweise():
    kind, text = ev.verdict_e2(_zellen((9, 0, 1), (15, 14, 15), bew=12))
    assert kind == "info" and "Mischanteil 0,3, S/N = 3" in text
    assert "trifft χ in 9 / 0 / 1 von je 15 Instanzen (N = 30 / 60 / 120), TabuCol in 15 / 14 / 15" in text
    assert "In 9 der Instanzen ist χ nicht bewiesen" in text


def test_e2_ohne_unterschied():
    kind, text = ev.verdict_e2(_zellen((15, 15, 15), (15, 15, 15), eps=0.1))
    assert kind == "success" and "Hier sind alle gleich" in text and "nicht bewiesen" not in text


class _E3:
    def __init__(self, k, ds, tb):
        self.k = k
        self.ds = dict(konfliktkanten=ds[0], kollisionen=ds[1])
        self.tb = dict(konfliktkanten=tb[0], kollisionen=tb[1])


def test_e3_zweige():
    kind, text = ev.verdict_e3(_E3(8, (10, 16), (3, 18)), 1, 9)
    assert kind == "warning" and "Mit 8 Terminen (1 unter der besten bekannten Zahl): TabuCol 3 Konfliktkanten, 18 Personen-Paare" in text
    assert "DSATUR mit k: 10, 16" in text and "mehr Personen" in text
    assert ev.verdict_e3(_E3(8, (10, 16), (3, 6)), 1, 9)[0] == "success"
    assert ev.verdict_e3(_E3(8, (4, 6), (4, 6)), 1, 9)[0] == "info"
    kind, text = ev.verdict_e3(None, 2, 1)
    assert kind == "info" and "Mit 1 − 2 Terminen gibt es keinen Plan" in text


def _z(K, F, R, A, f_n=10):
    def e(m, n=10):
        return dict(mittel=m, se=0.5, n=n)
    return dict(K=e(K), F=e(F, f_n), R=e(R), A=e(A), m=10)


def test_e4_ohne_zusaetzliche_termine():
    kind, text = ev.verdict_e4(_z(34.6, 35.0, 30.0, 29.0, f_n=3), 0, [0.0] * 10, [], [-1, -2, -1, -1, -2, -1, -1, -2, -1, -1])
    assert kind == "info" and "Keine zusätzlichen Termine" in text and "gedrängt 35,0 (3 von 10 Instanzen)" in text
    assert "nur Termine nutzen 34,6, gefundene Reihenfolge 30,0, Lokalsuche 29,0" in text
    assert "nicht zu unterscheiden" not in text


def test_e4_mit_terminen_nennt_ersparnis_und_anteil():
    k_ers = [0.30, 0.32, 0.31, 0.33, 0.29, 0.30, 0.34, 0.31, 0.32, 0.28]
    kind, text = ev.verdict_e4(_z(23.8, 34.4, 15.3, 13.9), 5, k_ers, [0.9, 0.92], [-1.0, -2.0, -1.5, -1.2, -1.1, -1.4, -1.3, -1.6, -1.0, -1.8])
    assert kind == "success" and "Mit kt + 5 Terminen" in text and "gedrängt 34,4, nur Termine nutzen 23,8" in text
    assert "spart hier im Mittel 31,0 % gegenüber kt" in text and "im Mittel 91,0 % der Einsparung" in text
    assert "ändert sich mit k nicht" in text


def test_e4_rauschregel():
    kind, text = ev.verdict_e4(_z(23.8, 34.4, 15.3, 15.3), 1, [0.05, -0.05, 0.02, -0.03, 0.0, 0.01, -0.01, 0.02, -0.02, 0.01],
                               [], [0.0] * 10)
    assert "Reihenfolge und Lokalsuche sind hier nicht zu unterscheiden" in text
    assert "Plan K mit kt + dk und mit kt Terminen sind nicht zu unterscheiden" in text and "Einsparung" not in text


def test_rauschregel_grenzen():
    assert not ev.unterscheidbar([1.0])
    assert not ev.unterscheidbar([0.0, 0.0, 0.0])
    assert ev.unterscheidbar([1.0, 1.0, 1.0])  # Standardfehler 0, Mittel 1
    assert not ev.unterscheidbar([1.0, -1.0, 1.0, -1.0])


def test_e5():
    c = dict(bewiesen=17, faelle=20, treffer=17)
    kind, text = ev.verdict_e5(c, dict(bewiesen=0, laeufe=20))
    assert kind == "info" and "in 17 von 20 Fällen; die Lokalsuche traf es in 17 von 17" in text
    assert "mit dem Plan der Lokalsuche) 0 von 20; dort ist das Ergebnis der Lokalsuche die beste bekannte Lösung" in text
    assert "beste bekannte Lösung" in ev.verdict_e5(dict(bewiesen=0, faelle=20, treffer=0), dict(bewiesen=0, laeufe=20))[1]
    # CP-SAT schlägt die Lokalsuche: dann darf das Verdikt sie nicht „beste bekannte Lösung“ nennen.
    kind, text = ev.verdict_e5(c, dict(bewiesen=0, laeufe=40, besser_als_A=1, besser_um=0.004509))
    assert "in 1 von 40 Läufen fand es einen billigeren Plan als die Lokalsuche (um höchstens 0,45 %)" in text
    assert "die beste bekannte Lösung, ohne" not in text and "nicht einmal immer die beste bekannte Lösung" in text


def test_e5_mit_den_eingefrorenen_daten():
    import klp_eingefroren as E

    s = E.schranke_b()
    text = ev.verdict_e5(E.summe_c(), s)[1]
    assert f"in {s['besser_als_A']} von {s['laeufe']} Läufen fand es einen billigeren Plan" in text
