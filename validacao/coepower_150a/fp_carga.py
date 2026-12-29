"""O medidor do trafo vê toda a corrente do filtro? O FP da carga (trafo − r·filtro) tem de ser o mesmo com o filtro ligado e parado.
Só dia 09/04/2025, 14:00 às 16:30, com carga parecida (P do trafo entre 90 e 200 kW)."""
import os, pickle
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados"); L = lambda k: pickle.load(open(os.path.join(D, k + "_tend.pkl"), "rb")).set_index("t")
q = "TOTQFnd(kVAR)Max[kVAR]"; p = "TOTP-Fnd(kW)Max[kW]"
T = L("r3_trafo")[[p, q]].astype(float).dropna(); F = L("r3_filtro")[[p, q]].astype(float).dropna()
T.index = T.index.round("1min"); F.index = F.index.round("1min"); T, F = T.groupby(level=0).mean(), F.groupby(level=0).mean()
off = T.loc["2025-04-09 15:06":"2025-04-09 15:36"]; j = T.join(F, rsuffix="_f", how="inner").loc["2025-04-09 15:38":"2025-04-09 17:30"]
fp = lambda P, Q: P / np.hypot(P, Q)
print("filtro sem reativo (parado ou só harmônicas): n %d FP %.3f (%.3f a %.3f) P %.0f a %.0f kW" % (len(off), fp(off[p], off[q]).median(), fp(off[p], off[q]).quantile(.1), fp(off[p], off[q]).quantile(.9), off[p].min(), off[p].max()))
for r in (0.4, 0.5, 0.58, 0.7, 0.85, 1.0):
    z = fp(j[p] - r * j[p + "_f"], j[q] - r * j[q + "_f"]); print("  razão %.2f: FP da carga com filtro ligado %.3f (%.3f a %.3f), n %d" % (r, z.median(), z.quantile(.1), z.quantile(.9), len(z)))
