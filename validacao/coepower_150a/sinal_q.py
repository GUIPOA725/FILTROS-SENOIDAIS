"""Sinal do reativo no trafo em torno das partidas e paradas do filtro (ângulo da fundamental por fase, registros por minuto)."""
import os, pickle
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados"); L = lambda k: pickle.load(open(os.path.join(D, k + "_tend.pkl"), "rb")).set_index("t")
pd.set_option("display.width", 250)
T, F = L("r3_trafo"), L("r3_filtro")
c = [x for x in T.columns if "phi" in x.lower()][:14] + [x for x in T.columns if x.startswith("TOTPF") or x.startswith("TOTDPF") or "TOTQ" in x][:6]
print(T.loc["2025-04-09 15:33:30":"2025-04-09 15:42:30", [x for x in c if "Max" in x]].astype(float).round(2).T.to_string())
q = "TOTQFnd(kVAR)Max[kVAR]"; p = "TOTP-Fnd(kW)Max[kW]"
j = pd.concat([T[[p, q]].rename(columns={p: "PT", q: "QT"}), F[[q]].rename(columns={q: "QF"})], axis=1).astype(float).groupby(lambda t: t.round("1min")).mean().dropna()
print("QT min/max", j.QT.min(), j.QT.max(), "| minutos com QT<0:", (j.QT < 0).sum(), "de", len(j))
j["carga_com_sinal+"] = j.QT - j.QF; j["carga_se_cap"] = -j.QT - j.QF
s = j.loc["2025-04-09 15:30":"2025-04-10 03:00"]; print(s.iloc[::25].round(1).to_string())
par = j[abs(j.QF) < 3]; print("filtro sem carga:", len(par), "min; Q/P do trafo mediana", (par.QT / par.PT).median()); on = j[j.QF < -60]; print("filtro acima de 60 kvar: Q/P trafo", (on.QT / on.PT).median(), "carga Q/P (sinal +)", (on["carga_com_sinal+"] / on.PT).median(), "(sinal −)", (on["carga_se_cap"] / on.PT).median())
