"""PDF des Klausurplans der aktuellen Instanz (fpdf2, Kernschriften: keine Gedankenstriche, kein ω, kein Euro-Zeichen)."""

from fpdf import FPDF

from klp_instanz import studiengang


def plan_pdf(e1, n, sf, eps, seed):
    """Termin je Klausur aus dem TabuCol-Plan, dazu die Kennzahlen; Rückgabe der PDF-Bytes."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 9, "Klausurplan (erfundene Hochschule)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", size=10)
    zeilen = [
        f"{n} Klausuren, {sf * n} Personen mit je 4 Klausuren, Mischanteil {eps:.1f}, Zufalls-Seed {seed}".replace(".", ","),
        f"Cliquenzahl (untere Schranke): {e1.omega}; DSATUR: {e1.ds1}; TabuCol: {e1.tabu_k} Termine",
        ("Kleinste Terminzahl bewiesen." if e1.bewiesen else "Kleinste Terminzahl nicht bewiesen (beste gefundene)."),
        "Plan: TabuCol, konfliktfrei (vom Prüfer über die Personen nachgezählt).",
    ]
    for z in zeilen:
        pdf.multi_cell(0, 6, z, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    for t in range(e1.tabu_k):
        klausuren = [i for i in range(n) if e1.tabu_plan[i] == t]
        text = ", ".join(f"K{i} (SG {studiengang(i) + 1})" for i in klausuren)
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(0, 6, f"Termin {t + 1} ({len(klausuren)} Klausuren)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", size=9)
        pdf.multi_cell(0, 5, text or "(leer)", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
