import pickle, re, json, numpy as np, pandas as pd
out = {}
def tab(arq, nome, msk_fn):
    df = pickle.load(open(arq, "rb")); df = df[msk_fn(df)]
    r = {"n": len(df)}
    for p in "ABC":
        r[p] = {"THDv": float(df[f"{p}VThdAvg[%]"].median()), "THDi": float(df[f"{p}IThdAvg[%]"].median()),
                "I1": float(df[f"{p}I HG01Avg[Amps]"].median()) if f"{p}I HG01Avg[Amps]" in df else None,
                "V1": float(df[f"{p}V HG01Avg[Volts]"].median()) if f"{p}V HG01Avg[Volts]" in df else None,
                "Vh": {h: float(df[f"{p}V HG{h:02d}Avg[%]"].median()) for h in (5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37)},
                "Ih": {h: float(df[f"{p}I HG{h:02d}Avg[Amps]"].median()) for h in (5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37)}}
    out[nome] = r
    print(f"== {nome} (n={len(df)})")
    for p in "ABC":
        x = r[p]
        print(f" {p}: THDv {x['THDv']:.2f} THDi {x['THDi']:.2f} I1 {x['I1']} | Vh% " + " ".join(f"{h}:{v:.2f}" for h, v in x["Vh"].items()))
        print("     Ih A " + " ".join(f"{h}:{v:.0f}" for h, v in x["Ih"].items()))
c = pd.Timestamp("2024-03-05 10:40")
tab("G_dj_geral_casan.pkl", "DJ_2inv", lambda d: (d.t < c - pd.Timedelta(minutes=2)) & (d.t > pd.Timestamp("2024-03-05 09:40")))
tab("G_dj_geral_casan.pkl", "DJ_3inv", lambda d: d.t > c + pd.Timedelta(minutes=2))
tab("G_inversor_500cv.pkl", "INV500", lambda d: d.t > pd.Timestamp("2024-03-05 09:45"))
tab("G_inversor_300cv_gerad.pkl", "INV300_GER", lambda d: d.t > pd.Timestamp("2024-03-05 10:00"))
json.dump(out, open("alvo_medido.json", "w"), indent=1)
