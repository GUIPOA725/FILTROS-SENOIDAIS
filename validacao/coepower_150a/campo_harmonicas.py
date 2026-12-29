"""Efeito em campo do modo harmônicas (Ecoplan, 09/04/2025): trafo e ramal do filtro, por minuto. Colunas HGnn = grupo harmônico (A)."""
import os, pickle, sys
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
L = lambda k: pickle.load(open(os.path.join(D, k + "_tend.pkl"), "rb")).set_index("t")
hs = (3, 5, 7, 9, 11, 13, 17, 19, 23, 25); T, F = L("r3_trafo"), L("r3_filtro"); print("trafo", T.index[0], T.index[-1])
def tab(d, p): return pd.DataFrame({f"{p}{h}": d[[f"{x}I HG{h:02d}Avg[Amps]" for x in "ABC"]].astype(float).mean(axis=1) for h in hs}).assign(**{p + "I": d[[f"{x}Irms1sMax[Amps]" for x in "ABC"]].astype(float).mean(axis=1), p + "THDv": d[[f"{x}VThdAvg[%]" for x in "ABC"]].astype(float).mean(axis=1), p + "Q": d["TOTQFnd(kVAR)Max[kVAR]"].astype(float)}).dropna(how="all")
t, f = tab(T, "T"), tab(F, "F"); a, b = sys.argv[1:3] if len(sys.argv) > 2 else ("2025-04-09 15:00", "2025-04-09 15:50")
print(t.loc[a:b].round(1).to_string()); print(f.loc[a:b].round(1).to_string())
