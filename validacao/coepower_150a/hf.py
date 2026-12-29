"""Picos acima de 2 kHz da corrente e da tensão no ramal do AHF (janela de 12 ciclos; Nyquist = 15,36 kHz)."""
import os, pickle, sys
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
W = pickle.load(open(os.path.join(D, sys.argv[1] + ".pkl"), "rb")); N = W["spc"]
caps = W["caps"]; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 4
for k in np.unique(np.linspace(0, len(caps) - 1, mx).astype(int)):
    c = caps[k]; nc = c["n"] // N; fs = N * float(c.get("f_cap") or W["fs"] / N)
    print("captura", k, str(c["t0"])[5:19], "f", round(fs / N, 3), "ciclos", nc)
    for ch in ("IA", "IB", "IC", "VA"):
        x = np.nan_to_num(np.asarray(c[ch], float))[:nc * N]
        X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) / len(x) * 2 * np.sqrt(2); f = np.fft.rfftfreq(len(x), 1 / fs)
        P = X ** 2 / 1.5                                    # corrige a largura de banda da janela
        b = [(lo, np.sqrt(P[(f >= lo) & (f < lo + 1000)].sum())) for lo in range(2000, 15000, 1000)]
        s = np.where(f > 2000)[0]; pk = []
        Y = X.copy()
        for _ in range(6):
            i = s[np.argmax(Y[s])]; pk.append((int(f[i]), round(X[i], 2))); Y[abs(f - f[i]) < 40] = 0
        print("  ", ch, "bandas/kHz", " ".join("%d:%.2f" % (lo // 1000, v) for lo, v in b), "| picos", pk)
