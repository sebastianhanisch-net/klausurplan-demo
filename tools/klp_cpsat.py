"""CP-SAT (OR-Tools, ein Worker) als Wahrheit: kleinste Terminzahl χ und Carter-Optimum bei fester Terminzahl.

Nur im Tabellen-Erzeuger und in den Tests; die App ruft CP-SAT nicht auf. „Bewiesen“ heißt hier: Status OPTIMAL. Jede gemeldete
Lösung prüft der Aufrufer mit `klp_belegung.pruefe_plan` über die Personen nach."""

from klp_carter import cw


def chi_cpsat(adj, clique, ub, time_limit=10.0, seed=0):
    """Kleinste Terminzahl ohne Konflikte, höchstens ub. Rückgabe (Wert oder None, bewiesen, Plan)."""
    from ortools.sat.python import cp_model

    n, K = len(adj), ub
    m = cp_model.CpModel()
    x = [[m.NewBoolVar("") for _ in range(K)] for _ in range(n)]
    y = [m.NewBoolVar("") for _ in range(K)]
    for v in range(n):
        m.AddExactlyOne(x[v])
        for c in range(K):
            m.AddImplication(x[v][c], y[c])
    for v in range(n):
        for u in adj[v]:
            if u > v:
                for c in range(K):
                    m.AddBoolOr([x[v][c].Not(), x[u][c].Not()])
    for c in range(K - 1):
        m.AddImplication(y[c + 1], y[c])
    for i, v in enumerate(clique):  # Symmetrie: die Clique-Klausuren in den ersten Terminen
        m.Add(x[v][i] == 1)
    m.Minimize(sum(y))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = time_limit
    s.parameters.random_seed = seed
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, False, None
    plan = [next(c for c in range(K) if s.Value(x[v][c])) for v in range(n)]
    return int(round(s.ObjectiveValue())), st == cp_model.OPTIMAL, plan


def carter_cpsat(W, adj, k, time_limit=20.0, hint=None):
    """Carter-Optimum bei k Terminen ohne Konflikte. Rückgabe (Wert oder None, bewiesen, Plan, untere Schranke);
    bei bewiesener Unlösbarkeit (None, True, None, None)."""
    from ortools.sat.python import cp_model

    n = len(W)
    m = cp_model.CpModel()
    p = [m.NewIntVar(0, k - 1, f"p{v}") for v in range(n)]
    tab = [cw(d) for d in range(-(k - 1), k)]
    terme = []
    for v in range(n):
        for u in adj[v]:
            if u > v:
                m.Add(p[v] != p[u])
                idx = m.NewIntVar(0, 2 * k - 2, "")
                m.Add(idx == p[v] - p[u] + k - 1)
                c = m.NewIntVar(0, 16, "")
                m.AddElement(idx, tab, c)
                terme.append(int(W[v][u]) * c)
    if n:
        m.Add(p[0] <= (k - 1) // 2)  # Spiegelsymmetrie: Plan und gespiegelter Plan kosten gleich viel
    if hint is not None:
        pl = hint if hint[0] <= (k - 1) // 2 else [k - 1 - x for x in hint]
        for v in range(n):
            m.AddHint(p[v], int(pl[v]))
    m.Minimize(sum(terme))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = time_limit
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, st == cp_model.INFEASIBLE, None, None
    plan = [int(s.Value(x)) for x in p]
    return int(round(s.ObjectiveValue())), st == cp_model.OPTIMAL, plan, s.BestObjectiveBound()
