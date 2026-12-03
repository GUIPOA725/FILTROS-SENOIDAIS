"""Rev. 01 – dimensionamento pela medição Dicel do TR05 (corrente e potência) com o THDi REAL dos inversores
(medido nos chillers: 52,2 % na pior fase, na corrente máxima). REQ-ATV-006/007/009."""
import math, json, sys

ORD = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37, 39, 41]
ESP = json.load(open(sys.argv[1]))["espectros"]          # reaproveita os espectros digitalizados (rev. 00)
def thd(k): return ESP[k]["thd_pct"] / 100

P = dict(v_ll=380.0, s_tr_kva=2000, p_chiller_kw=410.0, n_inst=4, thd_alvo=0.05, i_modulo=100.0, mod_por_painel=6,
         ocupacao=0.50, perda_ahf=0.025)
P["i_tr_n"] = P["s_tr_kva"] * 1e3 / (math.sqrt(3) * P["v_ll"])

# --- medição Dicel TR05 (09/12/2025): 2 chillers, corrente máxima 1350 A (fase B), 758,3 kW, 373,3 V, FP 0,963
I_MAX, P_MAX, V_MED, FP_MED = 1350.0, 758.304, 373.28, 0.963
THD_INV = math.sqrt((I_MAX / (P_MAX * 1e3 / (math.sqrt(3) * V_MED * FP_MED))) ** 2 - 1)  # THDi corrigido do TR05 (fecha com P medida)
i1_tr = I_MAX / math.sqrt(1 + THD_INV ** 2)                 # fundamental com o THDi real
ih_tr = THD_INV * i1_tr
i1_pot = P_MAX * 1e3 / (math.sqrt(3) * V_MED * FP_MED)      # fundamental pela potência – conferência
p_por_ch = P_MAX / 2
esc = P["p_chiller_kw"] / p_por_ch                          # leva cada chiller à plena carga
i1_ch = i1_tr / 2 * esc; ih_ch = ih_tr / 2 * esc

# conferência do THDi do RE7000 no TR05
thd_re = {"fase A": thd("TR05 fase A (09/12 11:00, 1180 A)"), "fase B": thd("TR05 fase B (1350 A)")}
i1_se_re = I_MAX / math.sqrt(1 + thd_re["fase B"] ** 2)
p_se_re = math.sqrt(3) * V_MED * i1_se_re * FP_MED / 1e3     # potência que o RE7000 teria de medir se o THDi fosse real


def dim(ih, i1, nome, f=None):
    f = f or P["ocupacao"]
    ic = max(ih - P["thd_alvo"] * i1, 0)
    n = math.ceil(ic / f / P["i_modulo"])
    cab = math.ceil(n / P["mod_por_painel"]); por = math.ceil(n / cab); tot = cab * por
    return dict(caso=nome, ih_a=round(ih), i1_a=round(i1), thd_pct=round(ih / i1 * 100, 1), icomp_a=round(ic),
                i_min_a=round(ic / f), modulos=tot, paineis=cab, por_painel=por, instalado_a=int(tot * P["i_modulo"]),
                ocupacao_pct=round(ic / (tot * P["i_modulo"]) * 100, 1), kva_inj=round(math.sqrt(3) * P["v_ll"] * ic / 1e3),
                perdas_kw=round(P["perda_ahf"] * math.sqrt(3) * P["v_ll"] * ic / 1e3, 1),
                check="OK" if ic / (tot * P["i_modulo"]) <= f + 1e-9 else "REPROVADO")


casos = [dim(ih_tr, i1_tr, "M2 – medido no TR05 (2 chillers, 1350 A)"),
         dim(ih_tr + ih_ch, i1_tr + i1_ch, "M3 – 3 chillers (operação máxima normal)"),
         dim(ih_tr + 2 * ih_ch, i1_tr + 2 * i1_ch, "M4 – 4 chillers a plena carga (pior caso – PROJETO)")]
prj = casos[2]
alt = {f"{int(f*100)}": dim(ih_tr + 2 * ih_ch, i1_tr + 2 * i1_ch, f"M4 a {int(f*100)} %", f) for f in (0.5, 0.7, 0.8)}
rev00 = dict(modulos=42, paineis=7, base="THDi 107 % do RE7000 (fase B) – descartado")
ocup = {c["caso"]: round(c["icomp_a"] / prj["instalado_a"] * 100, 1) for c in casos}
ocup["Hoje 03/12 (PM5300, 737 A, THDi ≈ 35 %)"] = round(0.35 * 737.4 / math.sqrt(1 + 0.35 ** 2) / prj["instalado_a"] * 100, 1)
i_tr_sem = math.sqrt((i1_tr + 2 * i1_ch) ** 2 + (ih_tr + 2 * ih_ch) ** 2)
# perdas evitadas no trafo (pior caso, I²R 90 % + parasitas 10 % de 18 kW)
In = P["i_tr_n"]; esp = ESP["Chiller (01/02/04) fase B"]["pct"]
ih_esp = [(h, (i1_tr + 2 * i1_ch) * x / 100) for h, x in zip(ORD[1:], esp[1:])]
perda_ev = sum((i / In) ** 2 for h, i in ih_esp) * 18 * 0.9 + sum((i / In) ** 2 * h * h for h, i in ih_esp) * 18 * 0.1

res = dict(premissas=P, thd_inv_pct=round(THD_INV * 100, 1), i1_tr_a=round(i1_tr), ih_tr_a=round(ih_tr), i1_pot_a=round(i1_pot),
           i1_ch_a=round(i1_ch), ih_ch_a=round(ih_ch), thd_re_pct={k: round(v * 100, 1) for k, v in thd_re.items()},
           p_se_re_kw=round(p_se_re), casos=casos, projeto=prj, alternativas=alt, rev00=rev00, ocupacao_pct=ocup,
           i_tr_sem_filtro_a=round(i_tr_sem), i1_4ch_a=round(i1_tr + 2 * i1_ch), perdas_evitadas_kw=round(perda_ev, 1),
           espectros=ESP, medidor=json.load(open(sys.argv[1]))["medidor"])
json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
print({k: res[k] for k in ("thd_inv_pct", "i1_tr_a", "ih_tr_a", "i1_pot_a", "i1_ch_a", "ih_ch_a", "thd_re_pct", "p_se_re_kw", "i_tr_sem_filtro_a", "i1_4ch_a", "perdas_evitadas_kw")})
for c in casos: print(c)
for k, v in alt.items(): print(k, v["modulos"], v["paineis"], v["ocupacao_pct"])
print(ocup)
