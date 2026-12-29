"""Carga oscilante: qual razão r torna a carga estimada (Q_trafo − r·Q_filtro) independente do que o filtro faz? Três testes, 3 rodadas.
1) ruído rápido: o r que minimiza a variância minuto a minuto da carga (enviesado se o filtro segue a carga);
2) partidas e paradas grandes do filtro (|ΔQ| > 60 kvar em 1 min) com P do trafo estável (< 8 kW)."""
import os, pickle
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados"); L = lambda k: pickle.load(open(os.path.join(D, k + "_tend.pkl"), "rb")).set_index("t")
q = "TOTQFnd(kVAR)Max[kVAR]"; p = "TOTP-Fnd(kW)Max[kW]"
for r in ("r1", "r2", "r3"):
    s = "_reativo" if r == "r1" else ""
    T, F = (L(f"{r}_{x}{s}")[[p, q]].astype(float).dropna() for x in ("trafo", "filtro")); T.index = T.index.round("1min"); F.index = F.index.round("1min")
    j = T.groupby(level=0).mean().join(F.groupby(level=0).mean(), rsuffix="_f", how="inner"); j.columns = ["PT", "QT", "PF", "QF"]
    passo = j.index.to_series().diff().dt.total_seconds() / 60; d = j.diff()[passo <= 15]
    sat = j[j.QF < -90]; g = d[(d.QF.abs() > 60)]
    print("==", r, "n", len(j), "passo típico %.0f min" % passo.median(), "| saturado (>90 kvar): %d min, Q trafo %.0f a %.0f, desvio minuto a minuto %.1f kvar" % (len(sat), sat.QT.min(), sat.QT.max(), sat.QT.diff().std()))
    print("   degraus do filtro > 60 kvar:", len(g)); print(pd.concat([g.round(1), j.loc[g.index].round(1).add_suffix("_v"), (g.QT / g.QF).round(2).rename("razao")], axis=1).head(14).to_string() if len(g) else "")
