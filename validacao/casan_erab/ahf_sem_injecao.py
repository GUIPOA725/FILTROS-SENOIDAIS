"""CASAN ERAB – AHF SiC ligado SEM injeção harmônica (comp_harm=False): só o efeito passivo do filtro LCL do módulo e do
chaveamento a 40 kHz sobre a rede. Separa o que é do hardware (LCL) do que é do controle (injeção até hmax).
Uso: python ahf_sem_injecao.py   (grava ahf_sem_injecao.json ao lado)"""
import os, sys, json, math
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
import numpy as np
from fsen import casos_campo as cc, atp_ativo as aa
OUT = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "ahf_sem_injecao"); os.makedirs(OUT, exist_ok=True)

def resumo(pl4, r):
    t, D = pl4["t"], pl4["dados"]; m = aa.metricas(pl4, r); fa = {}
    for k in aa.FASES:
        f, A, _ = aa.espectro(t, aa._ser(D, f"V:BUS{k}"), r.f1)
        v1 = A[2]; fa[k] = dict(THDv=round(100 * math.sqrt(sum(A[2 * h] ** 2 for h in range(2, 51))) / v1, 2),
                               V5=round(100 * A[10] / v1, 2),
                               V_2k_2k5_rms=round(float(math.sqrt(np.sum(A[(f >= 1950) & (f <= 2550)] ** 2) / 2)), 2))
    return dict(fases=fa, THDi_rede=round(m["THDi_rede_%"], 1), V_LL_2_9kHz=round(m["V_LL 2–9 kHz (V)"], 2))

r = cc.rede("casan_erab_chapeco", alternativa="ahf_sic_coepower", comp_harm=False)
res = aa.caso_completo(r, "ahf_sem_inj", OUT, iteracoes=0)
out = dict(sem_filtro=resumo(res["sem"], res["r"]), ahf_sem_injecao=resumo(res["com"], res["r"]))
try:
    out["I_ahf_rms_A"] = round(float(np.sqrt(np.mean(aa._ser_ahf(res["com"]["dados"]) ** 2))), 1)
except Exception as e:                               # noqa: BLE001
    out["I_ahf_rms_A"] = str(e)
json.dump(out, open(os.path.join(AQUI, "ahf_sem_injecao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
