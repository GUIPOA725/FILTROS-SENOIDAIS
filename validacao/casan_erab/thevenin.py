import pickle, numpy as np, pandas as pd, json
d = pickle.load(open("dj_geral_casan.pkl", "rb")); W = d["W"]; N = W["spc"]; fs = W["fs"]
corte = pd.Timestamp("2024-03-05 10:39"); fim2 = pd.Timestamp("2024-03-05 10:38")
res = {}
for p in "ABC":
    st = {"2": [], "3": []}
    for c in W["caps"]:
        n = (int(c["n"]) // N) * N
        if n < 4 * N: continue
        t = pd.Timestamp(c["t0"])
        g = "2" if t < fim2 else ("3" if t > pd.Timestamp("2024-03-05 10:47") else None)
        if not g: continue
        v = np.asarray(c["V" + p][:4 * N], float); i = np.asarray(c["I" + p][:4 * N], float)
        if not (np.all(np.isfinite(v)) and np.all(np.isfinite(i))): continue
        V = np.fft.rfft(v) / (2 * N) * 2 / np.sqrt(2); I = np.fft.rfft(i) / (2 * N) * 2 / np.sqrt(2)
        V = np.fft.rfft(v) * np.sqrt(2) / (4 * N); I = np.fft.rfft(i) * np.sqrt(2) / (4 * N)
        a1 = np.angle(V[4])
        st[g].append({h: (V[4 * h] * np.exp(-1j * h * a1), I[4 * h] * np.exp(-1j * h * a1)) for h in (1, 5, 7, 11, 13, 17, 19)})
    res[p] = {}
    print(f"fase {p}: capturas 2inv={len(st['2'])} 3inv={len(st['3'])}")
    for h in (5, 7, 11, 13, 17, 19):
        Va = np.median([x[h][0].real for x in st["2"]]) + 1j * np.median([x[h][0].imag for x in st["2"]])
        Ia = np.median([x[h][1].real for x in st["2"]]) + 1j * np.median([x[h][1].imag for x in st["2"]])
        Vb = np.median([x[h][0].real for x in st["3"]]) + 1j * np.median([x[h][0].imag for x in st["3"]])
        Ib = np.median([x[h][1].real for x in st["3"]]) + 1j * np.median([x[h][1].imag for x in st["3"]])
        Z = -(Vb - Va) / (Ib - Ia)
        Vbg = Va + Z * Ia
        V1 = abs(np.median([x[1][0] for x in st["2"]]))
        L = Z.imag / (2 * np.pi * 60 * h)
        res[p][h] = dict(Z=[Z.real, Z.imag], L_uH=L * 1e6, Vbg_pct=100 * abs(Vbg) / V1, Vbg_ang=float(np.degrees(np.angle(Vbg))),
                         V2=100*abs(Va)/V1, V3=100*abs(Vb)/V1, I2=abs(Ia), I3=abs(Ib))
        print(f"  h{h:2d}: |V| {100*abs(Va)/V1:.2f}->{100*abs(Vb)/V1:.2f} %  |I| {abs(Ia):.0f}->{abs(Ib):.0f} A  "
              f"Zs = {Z.real*1e3:6.2f} + j{Z.imag*1e3:6.2f} mOhm (L = {L*1e6:5.1f} uH)  Vfundo = {100*abs(Vbg)/V1:.2f} % ang {np.degrees(np.angle(Vbg)):.0f}")
json.dump(res, open("thevenin.json", "w"), indent=1)
