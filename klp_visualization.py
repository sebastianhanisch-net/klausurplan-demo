"""Plotly-Figuren (alle Achsen fest, fixedrange; Beschriftungen als Annotationen, wo sie Kanten oder Balken überlagern)."""

import math

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import klp_constants as C
from klp_instanz import studiengang


def _fest(fig, hoehe=360):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.18))
    return fig


def fig_belegung(inst, zeilen=120):
    """Belegung als Matrix: Zeilen Personen (die ersten `zeilen`), Spalten Klausuren; Farbe = Studiengang der Klausur."""
    xs, ys, farben = [], [], []
    for a, cs in enumerate(inst.bel[:zeilen]):
        for i in cs:
            xs.append(i)
            ys.append(a)
            farben.append(C.FARBE_STUDIENGANG[studiengang(i) % len(C.FARBE_STUDIENGANG)])
    fig = go.Figure(go.Scattergl(x=xs, y=ys, mode="markers", marker=dict(size=4, color=farben, symbol="square"),
                                 hovertemplate="Person %{y}, Klausur %{x}<extra></extra>"))
    fig.update_layout(title=f"Belegung: wer schreibt was (erste {min(zeilen, inst.s)} von {inst.s} Personen)")
    fig.update_xaxes(title="Klausur (nach Studiengang geordnet)", range=[-1, inst.n])
    fig.update_yaxes(title="Person", autorange="reversed")
    return _fest(fig)


def fig_konfliktgraph(inst):
    """Konfliktgraph auf einem Kreis, Klausuren nach Studiengang gruppiert und gefärbt; Kanten grau."""
    n = inst.n
    pos = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    ex, ey = [], []
    for v in range(n):
        for u in inst.adj[v]:
            if u > v:
                ex += [pos[v][0], pos[u][0], None]
                ey += [pos[v][1], pos[u][1], None]
    fig = go.Figure()
    fig.add_trace(go.Scattergl(x=ex, y=ey, mode="lines", line=dict(width=0.6, color="rgba(128,128,128,0.35)"),
                               hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=[p[0] for p in pos], y=[p[1] for p in pos], mode="markers",
                             marker=dict(size=8, color=[C.FARBE_STUDIENGANG[studiengang(i) % len(C.FARBE_STUDIENGANG)]
                                                        for i in range(n)]),
                             text=[f"Klausur {i}, Studiengang {studiengang(i) + 1}, {len(inst.adj[i])} Nachbarn" for i in range(n)],
                             hovertemplate="%{text}<extra></extra>", showlegend=False))
    fig.update_layout(title=f"Konfliktgraph: {inst.kanten} Kanten, Dichte {inst.dichte:.2f}".replace(".", ","))
    fig.update_xaxes(visible=False, range=[-1.15, 1.15])
    fig.update_yaxes(visible=False, range=[-1.15, 1.15])
    return _fest(fig, 380)


def fig_terminzahlen(e1):
    """Balken: Greedy (Spanne über 20 Reihenfolgen), DSATUR (Seed 1), TabuCol; Linie: Cliquenzahl ω."""
    g_min, g_max = min(e1.greedy), max(e1.greedy)
    namen = ["Greedy (20 Reihenfolgen)", "DSATUR", "TabuCol"]
    werte = [g_min, e1.ds1, e1.tabu_k]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=[C.FARBEN_VERFAHREN["Greedy"], C.FARBEN_VERFAHREN["DSATUR"],
                                                            C.FARBEN_VERFAHREN["TabuCol"]],
                           error_y=dict(type="data", symmetric=False, array=[g_max - g_min, 0, 0], arrayminus=[0, 0, 0]),
                           hovertemplate="%{x}: %{y} Termine<extra></extra>", showlegend=False))
    fig.add_hline(y=e1.omega, line_dash="dash", line_color=C.FARBEN_VERFAHREN["ω"])
    fig.add_annotation(x=1, y=e1.omega, text=f"ω = {e1.omega} (untere Schranke)", showarrow=False, yshift=10,
                       bgcolor="rgba(255,255,255,0.88)")
    fig.update_layout(title="Terminzahl je Verfahren (Greedy: bestes bis schlechtestes von 20)")
    fig.update_yaxes(title="Termine", range=[0, g_max + 2])
    return _fest(fig, 340)


def fig_e2(zellen_sf, sf):
    """Zwei Wärmebilder über Mischanteil (x) und N (y): „DSATUR = χ“ und „ω = χ“, Zahl von 15 Instanzen."""
    eps = [0.1, 0.3, 0.6]
    ns = [30, 60, 120]
    fig = make_subplots(rows=1, cols=2, subplot_titles=("DSATUR (Seed 1) = χ", "ω = χ (Cliquenzahl reicht als Beweis)"))
    for spalte, key in ((1, "ds1_gleich_chi"), (2, "omega_gleich_chi")):
        z = [[next(c[key] for c in zellen_sf if c["N"] == N and c["eps"] == e) for e in eps] for N in ns]
        fig.add_trace(go.Heatmap(z=z, x=[str(e).replace(".", ",") for e in eps], y=[str(N) for N in ns], zmin=0, zmax=15,
                                 colorscale="Teal", showscale=spalte == 2, text=z, texttemplate="%{text} / 15",
                                 hovertemplate="Mischanteil %{x}, N = %{y}: %{z} von 15<extra></extra>",
                                 colorbar=dict(title=dict(text="von 15", side="top"), tickvals=[0, 5, 10, 15])),
                      row=1, col=spalte)
    fig.update_xaxes(title="Mischanteil")
    fig.update_yaxes(title="Klausuren N", col=1)
    fig.update_layout(title=f"Messung A, S/N = {sf}")
    return _fest(fig, 330)


def fig_e3(e3, ziel):
    """Balken DSATUR mit k gegen TabuCol, in der gewählten Zielgröße."""
    key = "konfliktkanten" if ziel == "Klausurpaare" else "kollisionen"
    titel = "Klausurpaare in Konflikt" if ziel == "Klausurpaare" else "Personen-Paare im selben Termin"
    fig = go.Figure(go.Bar(x=["DSATUR mit k", "TabuCol"], y=[e3.ds[key], e3.tb[key]],
                           marker_color=[C.FARBEN_VERFAHREN["DSATUR"], C.FARBEN_VERFAHREN["TabuCol"]],
                           hovertemplate="%{x}: %{y}<extra></extra>"))
    fig.update_layout(title=f"{titel} mit {e3.k} Terminen")
    fig.update_yaxes(title=titel, range=[0, max(1, e3.ds[key], e3.tb[key]) * 1.2])
    return _fest(fig, 300)


def fig_e4_kurve(kurve, dk):
    """Kosten je Person über die Zahl zusätzlicher Termine (Mittel ± Standardfehler, eingefroren)."""
    fig = go.Figure()
    xs = sorted(kurve)
    for key, name in C.VERFAHREN_E4.items():
        pts = [(x, kurve[x][key]) for x in xs if kurve[x][key]["n"]]
        fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[round(p[1]["mittel"], 3) for p in pts], mode="lines+markers",
                                 name=name, line=dict(color=C.FARBEN_VERFAHREN[key]),
                                 error_y=dict(type="data", array=[round(p[1]["se"], 3) if p[1]["se"] == p[1]["se"] else 0
                                                                  for p in pts])))
    fig.add_vline(x=dk, line_dash="dot", line_color="gray")
    fig.update_layout(title="Carter-Kosten je Person über zusätzliche Termine (Mittel ± Standardfehler, 10 Instanzen)")
    fig.update_xaxes(title="zusätzliche Termine dk (k = kt + dk)", range=[-0.5, C.DK_MAX + 0.5], dtick=1)
    fig.update_yaxes(title="Kosten je Person", rangemode="tozero")
    return _fest(fig, 400)


def fig_e4_zeitleiste(bel, plan, k, personen=24):
    """Zeitleiste: Termine der ersten `personen` Personen; Linien verbinden die Klausuren einer Person."""
    fig = go.Figure()
    xs, ys = [], []
    lx, ly = [], []
    for a, cs in enumerate(bel[:personen]):
        t = sorted(plan[i] + 1 for i in cs)
        xs += t
        ys += [a] * len(t)
        lx += [t[0], t[-1], None]
        ly += [a, a, None]
    fig.add_trace(go.Scatter(x=lx, y=ly, mode="lines", line=dict(color="rgba(128,128,128,0.4)", width=1), hoverinfo="skip",
                             showlegend=False))
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers", marker=dict(size=8, color=C.FARBEN_VERFAHREN["A"]),
                             hovertemplate="Person %{y}: Termin %{x}<extra></extra>", showlegend=False))
    fig.update_layout(title=f"Termine je Person (erste {min(personen, len(bel))} Personen, {k} Termine)")
    fig.update_xaxes(title="Termin", range=[0.5, k + 0.5], dtick=1)
    fig.update_yaxes(title="Person", autorange="reversed")
    return _fest(fig, 420)
