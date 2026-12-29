"""Casos consistentes (potência dos inversores ajustada a 1184 kW medidos): sem filtro, passivo, AHF SiC – com e sem a ressonância da MT."""
import sys, json, os, time, dataclasses, math
sys.path.insert(0, "."); sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import casan_atp as ca
from fsen import atp_ativo as aa
K = dict(ca.K_REDE)                # dois trafos em ramos separados (caso de campo), sem equivalente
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
    out = aa.caso_completo(r, nome, ca.OUT, iteracoes=ca.IT_AHF, tmax=0.40)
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
    sim["extra"] = extra; sim["regime"] = aa.regime(pl, out["r"]); sim["convergencia_THDi"] = [float(x) for x in out.get("convergencia", [])]; sim["z_mot_fator"] = out["r"].z_mot_fator
    json.dump(sim, open(os.path.join(ca.OUT, nome + ".json"), "w"), indent=1, default=float)
    print(f"== {nome} ({time.time()-t0:.0f} s) {extra}", flush=True)
    ca.comparar(sim, ca.ALVO["DJ_3inv"])
    for k in "ABC": print("   bandas", k, " ".join(f"{int(lo)/1000:.1f}k:{v:.1f}" for lo, v in list(sim[k]["bandas"].items())[:10]), flush=True)
