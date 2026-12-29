"""Fasores por ordem no trafo e no filtro, referência = fundamental da tensão A de cada medidor (Ecoplan, 09/04/2025)."""
import os, pickle
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
def fas(c, ch, h, N): nc = c["n"] // N; g = lambda x, k: np.fft.rfft(np.nan_to_num(np.asarray(c[x], float))[:nc * N])[k * nc] / (nc * N) * np.sqrt(2); return g(ch, h) * np.exp(-1j * h * np.angle(g("VA", 1)))
p = lambda z: "%5.1f∠%4.0f" % (abs(z), np.degrees(np.angle(z)))
for k in ("r3_trafo", "r3_filtro", "r1_trafo_reativo", "r1_filtro_reativo"):
    W = pickle.load(open(os.path.join(D, k + ".pkl"), "rb")); N = W["spc"]; print("==", k, len(W["caps"]))
    for c in W["caps"][:14]:
        print(str(c["t0"])[5:19], "| I1", " ".join(p(fas(c, "I" + x, 1, N)) for x in "ABC"), "| I5", " ".join(p(fas(c, "I" + x, 5, N)) for x in "ABC"), "| V5", p(fas(c, "VA", 5, N)), "| I7", p(fas(c, "IA", 7, N)), "V7", p(fas(c, "VA", 7, N)), "| I11", p(fas(c, "IA", 11, N)))
F, T = (pickle.load(open(os.path.join(D, k + "_tend.pkl"), "rb")).set_index("t") for k in ("r3_filtro", "r3_trafo"))
for n, d in (("trafo", T), ("filtro", F)):
    x = d.loc["2025-04-09 15:32:30":"2025-04-09 15:38:30"]; cs = ["TOTP-Fnd(kW)Max[kW]", "TOTQFnd(kVAR)Max[kVAR]"] + [f"AV HG{h:02d}Avg[Volts]" for h in (5, 7, 11, 13)] + [f"{a}I HG05Avg[Amps]" for a in "ABC"]
    print(n); print(x[[c for c in cs if c in x.columns]].dropna(how="all").astype(float).round(2).to_string())
