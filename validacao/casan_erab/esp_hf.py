import pickle, numpy as np, pandas as pd, sys
sys.path.insert(0, r"C:/PlataformaQEE")
def analisa(f, corte=None):
    d = pickle.load(open(f, "rb")); W = d["W"]; N = W["spc"]; fs = W["fs"]
    caps = W["caps"]
    grupos = {"todos": caps} if corte is None else {
        "antes": [c for c in caps if pd.Timestamp(c["t0"]) < corte], "depois": [c for c in caps if pd.Timestamp(c["t0"]) >= corte]}
    for g, cs in grupos.items():
        acc = {}; nn = 0
        for c in cs:
            n = (int(c["n"]) // N) * N
            if n < 4 * N: continue
            n = 4 * N
            for p in "ABC":
                v = np.asarray(c["V" + p][:n], float)
                if not np.all(np.isfinite(v)): continue
                X = np.abs(np.fft.rfft(v * np.hanning(n))) * 2 / (n * 0.5) / np.sqrt(2)
                acc.setdefault(p, []).append(X)
            nn += 1
        fr = np.fft.rfftfreq(4 * N, 1 / fs)
        print(f"-- {f} [{g}] capturas={nn}")
        for p in "ABC":
            if p not in acc: continue
            M = np.median(np.array(acc[p]), axis=0)
            v1 = M[np.argmin(abs(fr - 60))]
            # bandas de 200 Hz nao-harmonicas: energia fora das harmonicas caracteristicas
            sel = (fr > 1500) & (fr < 14000)
            # remove harmonicas 6k±1 (±20 Hz)
            h = fr / 60; carac = np.isclose(h, np.round(h), atol=0.34) & np.isin(np.round(h) % 6, [1, 5])
            s2 = sel & ~carac
            top = np.argsort(M * s2)[-6:][::-1]
            vhf = np.sqrt(np.sum(M[sel] ** 2))
            print(f"   fase {p}: V1={v1:.1f} V  Vrms(1,5-14 kHz)={vhf:.2f} V ({100*vhf/v1:.2f} %)  picos nao-caract: " +
                  ", ".join(f"{fr[i]:.0f} Hz {M[i]:.2f} V" for i in top))
            # bandas de 500 Hz
            b = [(lo, np.sqrt(np.sum(M[(fr >= lo) & (fr < lo + 500)] ** 2))) for lo in range(1500, 14000, 500)]
            print("     bandas 500 Hz (V): " + " ".join(f"{lo/1000:.1f}k:{x:.1f}" for lo, x in b))
analisa("dj_geral_casan.pkl", pd.Timestamp("2024-03-05 10:40"))
analisa("inversor_500cv.pkl")
analisa("inversor_300cv_gerad.pkl")
