"""Casos consistentes (potência dos inversores ajustada a 1184 kW medidos): sem filtro, passivo, AHF SiC – com e sem a ressonância da MT."""
import sys, json, os, time, dataclasses, math
sys.path.insert(0, "."); sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import casan_atp as ca
from fsen import atp_ativo as aa
K = dict(xr_tr=5.72, xr_rede=8.0, serie_R=0.82e-3, serie_L=5.9e-6, fase_tr={"A": 1.25, "B": 1.127, "C": 1.04},
         v_fundo={5: [1.85, 172], 7: [1.55, -148]})
PAS = [dict(kvar=75, h=4.8, q=50)] * 3
AHF = dict(ahf=True, n_mod=6, I_mod=150.0, fs=40e3, niveis=3, Vdc_ahf=750.0)
casos = {}
for cm in (200.0, 0.0):
    s = f"C{int(cm)}"
    casos[f"S0_{s}"] = dict(K, C_mt_nf=cm)
    casos[f"PAS_{s}"] = dict(K, C_mt_nf=cm, passivo=PAS)
    casos[f"AHF_{s}"] = dict(K, C_mt_nf=cm, **AHF)
sel = sys.argv[1:] or list(casos)
res = {}
for nome in sel:
    t0 = time.time()
    r = ca.base(3, **casos[nome])
    out = aa.caso_completo(r, nome, ca.OUT, iteracoes=1, tmax=0.15)
    pl = out.get("com") or out["sem"]
    sim = ca.medir(pl, out["r"])
    t, D = pl["t"], pl["dados"]
    extra = {}
    for j in range(3 if "PAS" in nome else 0):
        y = aa._ser(D, f"I:BUSA-PF{j}A"); f, A, _ = aa.espectro(t, y, 60)
        extra[f"pas{j}_I1"] = A[2] / math.sqrt(2); extra[f"pas{j}_Irms"] = math.sqrt(float((A[2:] ** 2).sum()) / 2)
        extra[f"pas{j}_I5"] = A[10] / math.sqrt(2)
    if "AHF" in nome:
        y = aa._ser(D, "I:AOA-BUSA"); f, A, _ = aa.espectro(t, y, 60)
        extra["ahf_Irms"] = math.sqrt(float((A[2:] ** 2).sum()) / 2); extra["ahf_I1"] = A[2] / math.sqrt(2)
    sim["extra"] = extra; sim["z_mot_fator"] = out["r"].z_mot_fator
    json.dump(sim, open(os.path.join(ca.OUT, nome + ".json"), "w"), indent=1, default=float)
    print(f"== {nome} ({time.time()-t0:.0f} s) {extra}", flush=True)
    ca.comparar(sim, ca.ALVO["DJ_3inv"])
    for k in "ABC": print("   bandas", k, " ".join(f"{int(lo)/1000:.1f}k:{v:.1f}" for lo, v in list(sim[k]["bandas"].items())[:10]), flush=True)
