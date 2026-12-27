"""CASAN ERAB – identificação do indutor CC (ldc_pct) e do capacitor do barramento CC (C_dc_uf_kw) do CFW-11 0720 T4
pela corrente medida no inversor de 500 cv (Dranetz, alvo INV500). Rede = caso de campo validado (casos_campo).
Uso: python link_cc_varredura.py   (grava link_cc_varredura.json ao lado)"""
import os, sys, json, math, itertools
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import casos_campo as cc, atp_ativo as aa
OUT = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "link_cc")
os.makedirs(OUT, exist_ok=True)
M = json.load(open(os.path.join(AQUI, "alvo_medido.json")))["INV500"]["A"]
H = (5, 7, 11, 13, 17, 19, 23, 25)
med = {h: 100 * M["Ih"][str(h)] / M["I1"] for h in H}
res = []
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2      # INV500 medido com THDv 9,9 % = etapa de 2 inversores (DJ_2inv 9,5 %)
for ldc, cdc in itertools.product((1.5, 3, 5, 8), (15, 40, 100)):
    r = cc.rede("casan_erab_chapeco", n_drv=N, ldc_pct=ldc, C_dc_uf_kw=cdc)
    nome = f"lcc{N}_L{ldc:g}_C{cdc:g}".replace(".", "p")
    pl4, _ = aa.rodar_caso(r, nome, OUT)
    t, D = pl4["t"], pl4["dados"]
    i = aa._ser(D, "I:BUSA-FDA") / r.n_drv
    f, A, _ = aa.espectro(t, i, r.f1); i1 = A[2]
    sim = {h: 100 * A[2 * h] / i1 for h in H}
    thdi = 100 * math.sqrt(sum(A[2 * h] ** 2 for h in range(2, 51))) / i1
    erro = math.sqrt(sum((sim[h] - med[h]) ** 2 for h in H) / len(H))
    Zb = r.V ** 2 / r.P_drv * r.n_drv                     # base por inversor
    L_uh = ldc / 100 * Zb / r.w1 * 2 * 1e6                # indutor CC equivalente (lado CC), por inversor
    C_mf = cdc * (r.P_drv / r.n_drv) / 1e6                # mF por inversor
    f_dc = 1 / (2 * math.pi * math.sqrt(L_uh * 1e-6 * C_mf * 1e-3))
    d = dict(ldc_pct=ldc, C_dc_uf_kw=cdc, L_dc_uH=round(L_uh, 1), C_dc_mF=round(C_mf, 2), f_ressonancia_cc_Hz=round(f_dc, 1),
             I1_A=round(i1 / math.sqrt(2), 1), THDi=round(thdi, 1), Ih_pct={h: round(sim[h], 1) for h in H}, erro_rms_pp=round(erro, 2))
    res.append(d); print(json.dumps(d, ensure_ascii=False), flush=True)
json.dump(dict(medido=dict(THDi=M["THDi"], I1=M["I1"], Ih_pct={h: round(med[h], 1) for h in H}), casos=res),
          open(os.path.join(AQUI, f"link_cc_varredura_{N}inv.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
