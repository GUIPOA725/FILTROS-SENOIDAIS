"""Reprodução do caso experimental Energies 18(3):556 (2025), Tab. 1–3: 380 V 50 Hz, ponte de diodos 6 pulsos com R = 11,75 Ω,
APF 25 A, L = 3,56 mH, Vdc 690 V, fsw 15 kHz, amostragem 52 kHz. Medido: THDi 29,1 → 5,6 %, THDv 0,9 → 0,2 %. Simulado (artigo): 27,7 → 3,47 %.
Impedância da fonte não publicada: calibrada para THDv sem APF = 0,9 %."""
import sys, dataclasses, json
sys.path.insert(0, r"C:\PlataformaFILTROS")
from fsen import atp_ativo as HF
pasta = sys.argv[1]
V = 380.0; R = 11.75; Vdc = 1.35 * V; P = Vdc ** 2 / R
base = HF.RedeHF(V=V, f1=50.0, S_tr=200e3, z_pct=4.0, xr_tr=3.0, C_tr=0.0, C_tr_serie=0.0, Rp_tr_fator=0.0,
                 P_drv=P, n_drv=1, lac_pct=0.0, ldc_pct=0.0, C_dc_uf_kw=0.05, Cx_uf=0.0, Cy_uf=0.0, saida_igbt=False,
                 cabo_m=1.0, cabo_par=1, cabo_C_nf_m=0.0, k_pel=0.0,
                 n_mod=1, I_mod=25.0, niveis=2, Vdc_ahf=690.0, fs=15e3, L1_mod=3.56e-3, C_mod=0.05e-6, Rd_mod=50.0, L2_mod=5e-6,
                 Kp=0.5 * 3.56e-3 / (250e-6 / 8), digital=True, fsa_fator=52.0 / 15.0, eta_comp=0.95, hmax=50)
# calibração da fonte: THDv sem APF = 0,9 %
res = {}
for S in (100e3, 200e3, 400e3, 800e3):
    r = dataclasses.replace(base, S_tr=S, ahf=False)
    p, _ = HF.rodar_caso(r, f"VA_S{int(S/1e3)}", pasta, None, print, tmax=0.15)
    m = HF.metricas(p, r); res[S] = (m["THDv_%"], m["THDi_rede_%"]); print("S", S, res[S], flush=True)
import numpy as np
Ss = sorted(res); tv = [res[s][0] for s in Ss]
S_cal = float(np.exp(np.interp(0.9, tv[::-1], np.log(Ss)[::-1])))
print("S calibrado", S_cal, flush=True)
out = {}
for nm, kw in {"digital_eta95": {}, "continuo_ideal": dict(digital=False)}.items():
    r = dataclasses.replace(base, S_tr=S_cal, **kw)
    o = HF.caso_completo(r, "VA_" + nm, pasta, print, tmax=0.15)
    ms, mc = HF.metricas(o["sem"], o["r"]), HF.metricas(o["com"], o["r"])
    out[nm] = dict(THDi_sem=ms["THDi_rede_%"], THDi_com=mc["THDi_rede_%"], THDv_sem=ms["THDv_%"], THDv_com=mc["THDv_%"], lim=o["fator_limite"])
    print(nm, out[nm], flush=True)
json.dump(dict(S_cal=S_cal, res=out), open(pasta + "/valid_A.json", "w"), indent=1)
