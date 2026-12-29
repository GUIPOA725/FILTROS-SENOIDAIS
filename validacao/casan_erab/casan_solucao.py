"""CASAN ERAB – soluções para a meta do Termo de Referência (DHT ≤ 5 %): passivo 5ª + passa-alta amortecido, híbrido passivo + AHF
seletivo, AHF seletivo + passa-alta. Mesmo modelo validado (casan_casos.py), C_mt 200 nF. v1.61.0."""
import sys, json, os, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import casan_atp as ca
from fsen import atp_ativo as aa
K = dict(ca.K_REDE, C_mt_nf=200.0)   # dois trafos em ramos separados (caso de campo), sem equivalente
P5 = [dict(kvar=75, h=4.8, q=50)] * 3
HP = lambda kvar, h, q: dict(kvar=kvar, h=h, q=q, tipo="passa_alta")
AHF = lambda n, hm: dict(ahf=True, n_mod=n, I_mod=150.0, fs=40e3, niveis=3, Vdc_ahf=750.0, hmax=hm)
casos = {
    "E1_P5_HP25": dict(K, passivo=P5 + [HP(75, 25, 1.0)]),
    "E2_P5_HP30": dict(K, passivo=P5 + [HP(100, 30, 1.0)]),
    "E3_P5_AHF13": dict(K, passivo=P5, **AHF(3, 13)),
    "E4_AHF13_HP30": dict(K, passivo=[HP(100, 30, 1.0)], **AHF(6, 13)),
    "E6_P5_P7_HP11": dict(K, passivo=P5 + [dict(kvar=75, h=6.8, q=50), HP(75, 10.5, 2.0)]),
    "E7_P5_HP11": dict(K, passivo=P5 + [HP(100, 10.5, 2.0)]),
    "E8_P5_AHF13_4m": dict(K, passivo=P5, **AHF(4, 13)),
    "E9_P5_P7_HP11b": dict(K, passivo=P5 + [dict(kvar=75, h=6.8, q=50), HP(100, 10.5, 1.0)]),
    "E10_P5_P7_HP11_AHF": dict(K, passivo=P5 + [dict(kvar=75, h=6.8, q=50), HP(75, 10.5, 2.0)], **AHF(2, 13)),
    "E11_P5x4_P7_HP11": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 4 + [dict(kvar=75, h=6.8, q=50), HP(75, 10.5, 2.0)]),
    "E12_P5x2_P7_HP11": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 2 + [dict(kvar=75, h=6.8, q=50), HP(75, 10.5, 2.0)]),
    "E13_P5x4_P7_P11": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 4 + [dict(kvar=75, h=6.8, q=50), dict(kvar=75, h=10.6, q=50)]),
    "E14_P5x3_P7_P11": dict(K, passivo=P5 + [dict(kvar=75, h=6.8, q=50), dict(kvar=75, h=10.6, q=50)]),
    "E15_P5x4_P7_P11_q20": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 4 + [dict(kvar=75, h=6.8, q=50), dict(kvar=75, h=10.6, q=20)]),
    "A1_AHF6_h31": dict(K, **AHF(6, 31)),
    "A3_AHF6_h50_g10": dict(K, g_tensao_s=10.0, **AHF(6, 50)),
    "A4_AHF6_h31_g10": dict(K, g_tensao_s=10.0, **AHF(6, 31)),
    "A5_AHF8_h31_g20": dict(K, g_tensao_s=20.0, **AHF(8, 31)),
    "A6_AHF6_h25_g10": dict(K, g_tensao_s=10.0, **AHF(6, 25)),
    "T_5x2_7": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 2 + [dict(kvar=75, h=6.72, q=50)]),
    "T_5x1_7_11": dict(K, passivo=[dict(kvar=75, h=4.8, q=50), dict(kvar=75, h=6.72, q=50), dict(kvar=75, h=10.56, q=50)]),
    "T_5x2_7_11": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 2 + [dict(kvar=75, h=6.72, q=50), dict(kvar=75, h=10.56, q=50)]),
    "T_5x3_7_11": dict(K, passivo=P5 + [dict(kvar=75, h=6.72, q=50), dict(kvar=75, h=10.56, q=50)]),
    "A7_AHF6_h13_g10": dict(K, g_tensao_s=10.0, **AHF(6, 13)),
    "A8_AHF8_h19_g20": dict(K, g_tensao_s=20.0, **AHF(8, 19)),
    "A9_AHF8_h25_g10": dict(K, g_tensao_s=10.0, **AHF(8, 25)),
    "A10_AHF6_h25_g5": dict(K, g_tensao_s=5.0, **AHF(6, 25)),
    "A11_AHF6_h25_g15": dict(K, g_tensao_s=15.0, **AHF(6, 25)),
    "A12_AHF6_h19_g10": dict(K, g_tensao_s=10.0, **AHF(6, 19)),
    # v1.61.0 – interação entre ramos (observação do Guilherme 28/12: "a 11 amplifica a 7 e a 7 amplifica a 5")
    "D1_5x3_7_11q5": dict(K, passivo=P5 + [dict(kvar=75, h=6.72, q=50), HP(75, 10.56, 5.0)]),
    "D2_5x3_7q5_11q5": dict(K, passivo=P5 + [HP(75, 6.72, 5.0), HP(75, 10.56, 5.0)]),
    "D3_5x3_7q10_11q5": dict(K, passivo=P5 + [HP(75, 6.72, 10.0), HP(75, 10.56, 5.0)]),
    "F1_so_11": dict(K, passivo=[dict(kvar=75, h=10.56, q=50)]),
    "F2_7_11_sem5": dict(K, passivo=[dict(kvar=75, h=6.72, q=50), dict(kvar=75, h=10.56, q=50)]),
    "F3_5x3_11_sem7": dict(K, passivo=P5 + [dict(kvar=75, h=10.56, q=50)]),
    "F4_so_11q5": dict(K, passivo=[HP(75, 10.56, 5.0)]),
    "F5_7q5_11q5_sem5": dict(K, passivo=[HP(75, 6.72, 5.0), HP(75, 10.56, 5.0)]),
    # filtro de amortecimento tipo "passa-alta amortecido pequeno em paralelo" (conceito RεSI, catálogo C. Dominit: 25–35 kvar, H11)
    "R1_HP11_35_q1": dict(K, passivo=[HP(35, 11.0, 1.0)]),
    "R2_HP11_35_q05": dict(K, passivo=[HP(35, 11.0, 0.5)]),
    "R3_HP11_35_q2": dict(K, passivo=[HP(35, 11.0, 2.0)]),
    "R4_5x3_7_HP11_35_q1": dict(K, passivo=P5 + [dict(kvar=75, h=6.72, q=50), HP(35, 11.0, 1.0)]),
    "D4_5x2_7q5": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 2 + [HP(75, 6.72, 5.0)]),
    "D5_5x2_7_11q5": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 2 + [dict(kvar=75, h=6.72, q=50), HP(75, 10.56, 5.0)]),
    "D6_5_7_11q5": dict(K, passivo=[dict(kvar=75, h=4.8, q=50), dict(kvar=75, h=6.72, q=50), HP(75, 10.56, 5.0)]),
    "E5_P5x4_HP30": dict(K, passivo=[dict(kvar=75, h=4.8, q=50)] * 4 + [HP(100, 30, 1.0)]),
}
sel = sys.argv[1:] or list(casos)
for nome in sel:
    t0 = time.time()
    r = ca.base(3, **casos[nome])
    out = aa.caso_completo(r, nome, ca.OUT, iteracoes=ca.IT_AHF, tmax=0.40)
    pl = out.get("com") or out["sem"]
    sim = ca.medir(pl, out["r"])
    t, D = pl["t"], pl["dados"]; extra = {}
    for j in range(len(casos[nome].get("passivo", []))):
        y = aa._ser(D, f"I:BUSA-PF{j}A"); f, A, _ = aa.espectro(t, y, 60)
        extra[f"pas{j}_I1"] = A[2] / math.sqrt(2); extra[f"pas{j}_Irms"] = math.sqrt(float((A[2:] ** 2).sum()) / 2)
    if casos[nome].get("ahf"):
        y = aa._ser(D, "I:AOA-BUSA"); f, A, _ = aa.espectro(t, y, 60)
        extra["ahf_Irms"] = math.sqrt(float((A[2:] ** 2).sum()) / 2)
    sim["extra"] = extra; sim["regime"] = aa.regime(pl, out["r"]); sim["convergencia_THDi"] = [float(x) for x in out.get("convergencia", [])]; sim["caso"] = {k: v for k, v in casos[nome].items() if k not in K}
    json.dump(sim, open(os.path.join(ca.OUT, nome + ".json"), "w"), indent=1, default=float)
    print(f"== {nome} ({time.time()-t0:.0f} s) conv {[round(x, 2) for x in sim['convergencia_THDi']]} THDv " + " ".join(f"{sim[k]['THDv']:.2f}" for k in "ABC") +
          f" | V5 {sim['A']['Vh'][5]:.2f} | 2–2,5k {sim['A']['bandas'][2000]:.1f} V | {extra}", flush=True)
