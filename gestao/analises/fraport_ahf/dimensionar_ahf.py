"""Dimensionamento do filtro ativo (AHF) – Fraport POA, TR05 SE KF-1 (CAG/chillers).
Regra do engenheiro (REQ-ATV-002): módulos Coepower 100 A / 380 V trabalhando a 50 % da capacidade.
Base: relatórios Dicel dez/2025 (espectros digitalizados das figuras 3.14–3.16, % da fundamental)."""
import math, json, sys

ORD = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37, 39, 41]
# barras digitalizadas (resolução da figura ≈ 1,2 % por pixel; 1,2 = 'barra mínima')
ESP = {
    "TR05 fase A (09/12 11:00, 1180 A)": [100, 3.7, 70.4, 21.0, 1.2, 13.6, 11.1, 1.2, 6.2, 6.2, 1.2, 3.7, 3.7, 1.2, 3.7, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2],
    "TR05 fase B (1350 A)": [100, 6.2, 85.2, 23.5, 3.7, 16.0, 11.1, 1.2, 6.2, 3.7, 1.2, 3.7, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2],
    "TR05 fase C": [100, 1.2, 70.4, 21.0, 1.2, 13.6, 11.1, 1.2, 6.2, 6.2, 1.2, 3.7, 3.7, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2],
    "Chiller (01/02/04) fase A": [100, 1.2, 40.7, 11.1, 1.2, 8.6, 6.2, 1.2, 3.7, 3.7, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2],
    "Chiller (01/02/04) fase B": [100, 1.2, 48.1, 13.6, 1.2, 11.1, 6.2, 1.2, 3.7, 3.7, 1.2, 3.7, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2],
    "Chiller 03 fase B": [100, 1.2, 43.2, 13.6, 1.2, 8.6, 6.2, 1.2, 3.7, 3.7, 1.2, 3.7, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2],
}


def thd(v):
    return math.sqrt(sum(x * x for x in v[1:])) / 100


# ---------------- premissas ----------------
P = dict(
    v_ll=380.0, v_min=370.0, f=60, s_tr_kva=2000, ucc=0.06,
    p_chiller_kw=410.0, dpf=0.97, n_inst=4, n_simult=3,
    thd_alvo=0.05, carga_modulo=0.50, i_modulo=100.0, mod_por_sistema=6,
    perda_ahf=0.025,
)
P["i_tr_n"] = P["s_tr_kva"] * 1e3 / (math.sqrt(3) * P["v_ll"])

# ---------------- base A: chiller (dados coerentes com potência) ----------------
thd_ch = thd(ESP["Chiller (01/02/04) fase B"])           # pior fase
i1_ch = P["p_chiller_kw"] * 1e3 / (math.sqrt(3) * P["v_min"] * P["dpf"])
ih_ch = thd_ch * i1_ch
ih_A = P["n_simult"] * ih_ch                               # soma aritmética (drives iguais, 5ª/7ª em fase) – conservador
i1_A = P["n_simult"] * i1_ch

# ---------------- base B: medição do TR05 (2 chillers) + 1 chiller ----------------
thd_trB = thd(ESP["TR05 fase B (1350 A)"])
i1_trB = 1350 / math.sqrt(1 + thd_trB ** 2)
ih_trB = thd_trB * i1_trB
ih_B = ih_trB + ih_ch                                      # 3º chiller ligado
i1_B = i1_trB + i1_ch
# coerência: potência medida no TR05 → I1 esperada
i1_pot = 758.304e3 / (math.sqrt(3) * 373.28 * 0.963)
thd_coerente = math.sqrt(max((1350 / i1_pot) ** 2 - 1, 0))


def dimensiona(ih, i1, nome):
    resid = P["thd_alvo"] * i1
    icomp = max(ih - resid, 0)
    inst = icomp / P["carga_modulo"]
    n = math.ceil(inst / P["i_modulo"])
    n_sis = math.ceil(n / P["mod_por_sistema"])
    n = max(n, n_sis)                                        # mantém
    n_por = math.ceil(n / n_sis)
    n_tot = n_por * n_sis
    carga = icomp / (n_tot * P["i_modulo"])
    kva_inj = math.sqrt(3) * P["v_ll"] * icomp / 1e3
    return dict(caso=nome, ih_a=round(ih), i1_a=round(i1), thd_antes_pct=round(ih / i1 * 100, 1),
                residual_a=round(resid), icomp_a=round(icomp), i_instalada_min_a=round(inst),
                n_sistemas=n_sis, modulos_por_sistema=n_por, modulos_total=n_tot, i_instalada_a=n_tot * int(P["i_modulo"]),
                carga_real_pct=round(carga * 100, 1), check="OK" if carga <= P["carga_modulo"] + 1e-6 else "REPROVADO",
                kva_injetado=round(kva_inj), perdas_ahf_kw=round(P["perda_ahf"] * kva_inj, 1),
                disjuntor_por_sistema_a=int(math.ceil(n_por * P["i_modulo"] * 1.25 / 100) * 100))


# medidor PM5300 do disjuntor geral da CAG – foto 03/12/2026 10:32 (2 chillers a 62–67 %)
med = dict(v_fn=231.26, i=737.4, p_kw=470.186)
s_med = 3 * med["v_fn"] * med["i"] / 1e3
fp_med = med["p_kw"] / s_med
thd_hoje = {d: math.sqrt(max((d / fp_med) ** 2 - 1, 0)) for d in (0.96, 0.97, 0.98)}

# pior dos piores (REQ-ATV-006): 4 chillers em plena carga com a maior distorção medida
thd_ch_max = 0.675                                          # Chiller 02: 67,50 % no momento de maior distorção (Dicel 4.1.9)
ih_W1 = P["n_inst"] * i1_ch * thd_ch_max
thd_tr_max = 1.0744                                         # TR05 fase B: 107,44 % (09/12 10:51)
ih_tr_max = 1350 * thd_tr_max / math.sqrt(1 + thd_tr_max ** 2)  # aplicado à corrente máxima medida (1350 A)
ih_ch_tr = ih_tr_max / 2 * (P["p_chiller_kw"] / (758.304 / 2))  # por chiller, levado a plena carga
ih_W2 = P["n_inst"] * ih_ch_tr
i1_4 = P["n_inst"] * i1_ch

casos = [
    dimensiona(ih_A, i1_A, f"A – operação típica: {P['n_simult']} chillers, espectro do chiller (informativo)"),
    dimensiona(ih_W1, i1_4, "W1 – 4 chillers a plena carga × THDi máx. do chiller 67,5 %"),
    dimensiona(ih_W2, i1_4, "W2 – 4 chillers a plena carga × THDi máx. do TR05 107,4 % (PIOR DOS PIORES – PROJETO)"),
]
projeto = casos[2]
# ocupação dos módulos do projeto em cada condição
ocup = {c["caso"]: round(c["icomp_a"] / projeto["i_instalada_a"] * 100, 1) for c in casos}
ih_hoje = 0.35 * med["i"] / math.sqrt(1 + 0.35 ** 2)
ocup["Hoje 03/12 (2 chillers ~65 %, THDi ≈ 35 %)"] = round(ih_hoje / projeto["i_instalada_a"] * 100, 1)
i_tr_pior_sem = math.sqrt(i1_4 ** 2 + ih_W2 ** 2)

# perdas evitadas (estimativa): trafo I²R + correntes parasitas (P_EC-R ≈ 10 % das perdas em carga), seco 2 MVA ~ 18 kW
p_cu = 18.0
r_pu = 1.0
def perdas_harm(ih_esp):
    """ih_esp: lista (h, I_h A). Retorna kW de perdas harmônicas no trafo (I²R + PEC·h²)."""
    In = P["i_tr_n"]
    i2r = sum((i / In) ** 2 for h, i in ih_esp) * p_cu * 0.9
    ec = sum((i / In) ** 2 * h * h for h, i in ih_esp) * p_cu * 0.1
    return i2r + ec

esp_ch = ESP["Chiller (01/02/04) fase B"]
ih_esp_A = [(h, P["n_simult"] * i1_ch * x / 100) for h, x in zip(ORD[1:], esp_ch[1:])]
perda_evitada = perdas_harm(ih_esp_A)

res = dict(premissas=P, thd_chiller_pct=round(thd_ch * 100, 1), i1_chiller_a=round(i1_ch), ih_chiller_a=round(ih_ch),
           thd_tr05_B_pct=round(thd_trB * 100, 1), thd_tr05_A_pct=round(thd(ESP["TR05 fase A (09/12 11:00, 1180 A)"]) * 100, 1),
           i1_pela_potencia_a=round(i1_pot), thd_coerente_com_potencia_pct=round(thd_coerente * 100, 1),
           casos=casos, projeto=projeto, ocupacao_pct=ocup, medidor=dict(med, s_kva=round(s_med,1), fp=round(fp_med,3), v_ll=round(med['v_fn']*math.sqrt(3),1), thd_hoje_pct={str(k): round(v*100,1) for k,v in thd_hoje.items()}), i_tr_pior_sem_filtro_a=round(i_tr_pior_sem), i1_4ch_a=round(i1_4), perdas_evitadas_trafo_kw=round(perda_evitada, 1),
           espectros={k: dict(ordens=ORD, pct=v, thd_pct=round(thd(v) * 100, 1)) for k, v in ESP.items()})
json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
for k in ("thd_chiller_pct", "i1_chiller_a", "ih_chiller_a", "thd_tr05_B_pct", "thd_tr05_A_pct", "i1_pela_potencia_a",
          "thd_coerente_com_potencia_pct", "perdas_evitadas_trafo_kw"):
    print(k, res[k])
for c in casos:
    print(c)
print(ocup); print(res["medidor"]); print("Itr pior sem filtro", res["i_tr_pior_sem_filtro_a"])
