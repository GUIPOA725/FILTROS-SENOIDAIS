"""Bancada 30/09/2024: por captura, 5ª e fundamental da corrente do filtro, sequência (Fortescue) da 5ª e ângulo relativo à tensão."""
import os, pickle, sys
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados"); a = np.exp(2j * np.pi / 3)
for n in ("01", "02"):
    W = pickle.load(open(os.path.join(D, f"bancada_{n}_DDB.pkl"), "rb")); N = W["spc"]; C = W["caps"]; print("== arquivo", n, "capturas", len(C), "spc", N, "de", C[0]["t0"], "a", C[-1]["t0"])
    R = []
    for c in C:
        nc = c["n"] // N
        if nc < 1: continue
        F = {ch: np.fft.rfft(np.nan_to_num(np.asarray(c[ch], float))[:nc * N]) / (nc * N) * np.sqrt(2) for ch in ("IA", "IB", "IC", "VA", "VB", "VC")}
        seq = lambda p, h: [abs(F[p + "A"][h * nc] + a ** k * F[p + "B"][h * nc] + a ** (2 * k) * F[p + "C"][h * nc]) / 3 for k in (1, 2, 0)]   # +, −, 0
        th = np.angle(F["VA"][nc]); fi = lambda ch, h: np.degrees(np.angle(F[ch][h * nc] * np.exp(-1j * h * th))) % 360
        R.append((str(c["t0"])[11:19], nc, abs(F["VA"][nc]), [abs(F["I" + p][nc]) for p in "ABC"], [abs(F["I" + p][5 * nc]) for p in "ABC"], seq("I", 5), seq("V", 1), [fi("I" + p, 5) for p in "ABC"], fi("IA", 1),
                  [np.sqrt(sum(abs(F["IA"][h * nc]) ** 2 for h in range(2, 51) if h != 5))]))
    u = R[::max(1, len(R) // int(sys.argv[1]) if len(sys.argv) > 1 else 10)]
    for r in u: print(r[0], "nc", r[1], "V %.1f" % r[2], "I1", np.round(r[3], 1), "I5", np.round(r[4], 1), "5ª +/-/0", np.round(r[5], 1), "V1 +/-/0", np.round(r[6], 0), "fase5 ABC", np.round(r[7], 0), "fase1A %.0f" % r[8], "resto A %.1f" % r[9][0])
