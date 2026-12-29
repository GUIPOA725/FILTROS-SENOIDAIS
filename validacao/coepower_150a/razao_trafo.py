"""Quanto o medidor do trafo enxerga da corrente do filtro: degrau de reativo e de 5ª ao ligar/desligar (registros por minuto, r2 e r3)."""
import os, pickle
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados"); L = lambda k: pickle.load(open(os.path.join(D, k + "_tend.pkl"), "rb")).set_index("t")
for r in ("r1", "r2", "r3"):
    s = "_reativo" if r == "r1" else ""; T, F = L(f"{r}_trafo{s}"), L(f"{r}_filtro{s}"); q = "TOTQFnd(kVAR)Max[kVAR]"; p = "TOTP-Fnd(kW)Max[kW]"
    d = pd.DataFrame({k: v[c].astype(float).groupby(v.index.round("1min")).mean() for k, v, c in (("QT", T, q), ("QF", F, q), ("PT", T, p))}).dropna()
    e = d.diff(); g = e[(abs(e.QF) > 25) & (abs(e.PT) < 6)]; z = (g.QT / g.QF)
    print(r, "minutos", len(d), "| degraus > 25 kvar com P do trafo estável:", len(g), "| razão ΔQtrafo/ΔQfiltro mediana %.2f (quartis %.2f a %.2f)" % (z.median(), z.quantile(.25), z.quantile(.75)) if len(g) else "")
    s_ = abs(e.QF) > 3; s_ &= abs(e.PT) < 3; print("   regressão, todos os passos > 3 kvar: n %d razão %.2f" % (s_.sum(), np.polyfit(e.QF[s_], e.QT[s_], 1)[0] if s_.sum() > 5 else np.nan))
    print(g.round(1).join(d, rsuffix="_v").tail(6).round(1).to_string())
