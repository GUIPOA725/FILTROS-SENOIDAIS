"""Espectro (janela de 4 ciclos) das capturas: python espectro.py <pkl sem extensão> [máx capturas]"""
import os, pickle, sys
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
W = pickle.load(open(os.path.join(D, sys.argv[1] + ".pkl"), "rb"))
N = W["spc"]; caps = W["caps"]; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 12
def esp(x, nc):
    X = np.fft.rfft(x[:nc * N]) / (nc * N) * np.sqrt(2)
    return X, [abs(X[h * nc]) if h * nc < len(X) else 0 for h in range(N // 2)]
print("fs", W["fs"], "caps", len(caps), "ciclos/captura", caps[0]["n"] / N)
for k in np.unique(np.linspace(0, len(caps) - 1, mx).astype(int)):
    c = caps[k]; nc = int(min(4, c["n"] // N))
    if nc < 1: continue
    l = []
    for f in "ABC":
        x = np.nan_to_num(np.asarray(c["I" + f], float)); X, h = esp(x, nc)
        rms = np.sqrt(np.mean(x[:nc * N] ** 2)); hf = np.sqrt(sum(a * a for a in h[51:]))
        ords = sorted(range(2, 50), key=lambda q: -h[q])[:5]
        l.append("%s rms %.1f I1 %.1f hf>50 %.1f " % (f, rms, h[1], hf) + " ".join("%d:%.1f" % (q, h[q]) for q in ords))
    v = np.nan_to_num(np.asarray(c["VA"], float)); _, hv = esp(v, nc)
    print(k, str(c["t0"])[5:23], "V1 %.1f thdv %.2f |" % (hv[1], 100 * np.sqrt(sum(a * a for a in hv[2:51])) / max(hv[1], 1)), " | ".join(l))
