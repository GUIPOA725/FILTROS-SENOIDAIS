"""v1.61.0 – Opções de filtro sintonizado para o engenheiro escolher (pedido do Guilherme, 28/12/2026).

A plataforma roda sozinha:
  • TOPOLOGIAS com a mesma potência por estágio do pedido: só 5ª; 5ª + 7ª; 5ª + 7ª + 11ª; e as mesmas com um estágio de 5ª a mais
    (mais margem). Cada uma passa pelo cálculo físico do banco (banco.dimensionar: rede de Thévenin, fundo da rede, carga,
    limites IEEE 18 do capacitor);
  • CONSTRUÇÕES da prática Electric (banco.CONSTRUCOES_SINT): reator trifásico ou 3 monofásicos por ramo × capacitor trifásico seco
    PPM (TDK/Epcos série F, 690 V em 380–440 V) ou trifásico impregnado em óleo (Inepar/Bree).
A recomendação segue uma regra FIXA (mesmo pedido, mesma resposta) e a escolha final é do engenheiro: o resultado lista tudo.

Fontes das construções (projetos reais da Electric no Drive Engenharia):
  • Pirelli Gravataí / Bree 2019 (CR 47127, LM-47127-3-14): filtro de 5ª 300 kvar 440 V, 3 estágios – 9 reatores MONOFÁSICOS de núcleo
    de ferro 0,2331 mH 214 A (Cootrans) + 3 capacitores TRIFÁSICOS tipo MPT impregnados 210 kvar 652 V com sobrecaixa (Bree);
    painel 1000 × 1000 × 2300 mm, ~900 kg, IP42 (LY-47127-3-11).
  • Modelo Electric LY-43893 (2015): filtro de 5ª 380 V 225 kvar, 3 estágios, 1200 × 1000 × 2300 mm, ~750 kg, IP42.
  • Capacitor PPM 690 V: TDK/Epcos B32344E4401F080 (40 kvar 690 V, Ø116 × 291 mm) – dados/dimensoes_componentes.yaml.
Normas: IEEE 18-2012 (limites do capacitor 110 % V rms, 120 % V pico, 135 % I rms, 135 % kvar); IEC 60831-1/-2 (capacitor BT
autorregenerativo – PPM); IEC 60931-1/-2 (capacitor BT não autorregenerativo – impregnado); IEC 60076-6 (reatores);
IEEE 1531-2020 (projeto do filtro).
"""
import copy

ALVO_THDV_PADRAO = 5.0

CONSTR_INFO = {
    "padrao": dict(prós="mais compacto e leve; menor custo; padrão atual dos fabricantes de painel",
                   contras="reator trifásico: acoplamento entre fases e troca do conjunto inteiro em falha; PPM tem menor capacidade térmica "
                           "e de sobrecorrente que o impregnado",
                   norma="IEC 60831-1/-2 (PPM autorregenerativo) + IEC 60076-6"),
    "mono_seco": dict(prós="reatores monofásicos: sem acoplamento entre fases, melhor dissipação, peças menores e troca por fase; capacitor "
                           "PPM leve e barato",
                      contras="3× mais reatores (mais espaço e conexões); PPM com menor margem térmica",
                      norma="IEC 60831-1/-2 + IEC 60076-6"),
    "tri_oleo": dict(prós="capacitor impregnado: maior capacidade térmica e de sobrecorrente (serviço pesado, harmônicas altas, rede com "
                          "fundo); uma unidade por estágio",
                     contras="capacitor maior e mais pesado; não autorregenerativo (proteção por sobrecaixa/sobrepressão); prazo de "
                             "fabricação maior",
                     norma="IEC 60931-1/-2 (não autorregenerativo) + IEC 60076-6"),
    "robusta": dict(prós="construção mais robusta da prática Electric (Pirelli/Bree 2019): reatores monofásicos + capacitor impregnado – "
                         "maior vida útil em serviço pesado",
                    contras="maior volume, peso e custo; painel mais profundo (referência 1000 × 1000 × 2300 mm, ~900 kg para 300 kvar)",
                    norma="IEC 60931-1/-2 + IEC 60076-6"),
}


def _topologias(ped):
    n = len(ped.estagios_kvar)
    q = ped.estagios_kvar[0] if ped.estagios_kvar else 50.0
    t = {f"5ª ({n} estágios)": [5.0] * n}
    if n >= 2:
        t[f"5ª + 7ª ({n - 1} + 1)"] = [5.0] * (n - 1) + [7.0]
    if n >= 3:
        t[f"5ª + 7ª + 11ª ({n - 2} + 1 + 1)"] = [5.0] * (n - 2) + [7.0, 11.0]
    if n >= 2:
        t[f"5ª + 7ª + 11ª ({n - 1} + 1 + 1)"] = [5.0] * (n - 1) + [7.0, 11.0]
    t[f"5ª + 7ª + 11ª ({n} + 1 + 1)"] = [5.0] * n + [7.0, 11.0]
    out = {k: ([q] * len(v), v, []) for k, v in t.items()}
    # v1.61.0: variantes com o ramo mais alto AMORTECIDO (resistor ∥ reator, q 5) – só onde há ramos de ordens diferentes
    for k, v in list(t.items()):
        if len(set(v)) > 1:
            out[k + " – última amortecida q 5"] = ([q] * len(v), v, [0.0] * (len(v) - 1) + [5.0])
    return out


def _avaliar(ped, kvars, ordens, amort=None):
    from . import banco as B
    p = copy.deepcopy(ped)
    p.tipo, p.estagios_kvar, p.ordens, p.caps = "sintonizado", list(kvars), list(ordens), []
    p.amort_q = list(amort or [])
    r = B.dimensionar(p)
    est = r["estagios"]
    pior_i = max(max(v for n_, v, lim in e.get("limites_cap", []) if "Corrente" in n_) for e in est) if est else 0
    pior_v = max(max(v for n_, v, lim in e.get("limites_cap", []) if "pico" in n_) for e in est) if est else 0
    viol = [a for a in r["avisos"] if "IEEE 18" in a]
    # auditoria 29/12/2026: corrente pelo espectro de CORRENTE de projeto (Ih_projeto); antes somava o espectro de tensão do reator.
    # Resistência do reator em cada ordem pelo mesmo z_ramo do dimensionamento (R de 60 Hz = XL/fq, crescendo com √h).
    i_rms = [(e["I1"] ** 2 + sum(x ** 2 for x in (e.get("Ih_projeto") or {}).values())) ** 0.5 for e in est]
    perdas = sum(3 * (e["R_ohm"] * e["I1"] ** 2 + sum(e["R_ohm"] * h ** 0.5 * x ** 2 for h, x in (e.get("Ih_projeto") or {}).items()))
                 for e in est) / 1e3
    perdas += sum((e.get("resistor_amort") or {}).get("P_operacao_W", 0.0) for e in est) / 1e3   # v1.61.0: resistor do amortecido
    return dict(thd_sem=r["thd"]["sem"], thd_com=r["thd"]["com"], Q=r["Q_total_kvar"], pior_I_cap=pior_i, pior_Vpico=pior_v,
                violacoes=viol, avisos=r["avisos"], perdas_kw=perdas, est=est, I_rms=i_rms,
                antirressonancias=[round(x, 2) for x in r["varredura"]["picos"]])


def gerar(ped, alvo_thdv=None, thdv_externo=None):
    """thdv_externo: {nome_topologia: THDv %} de um estudo mais completo (ex.: ATP validado) que substitui o cálculo do banco."""
    from . import banco as B
    alvo = float(alvo_thdv or getattr(ped, "thdv_alvo_pct", 0) or ALVO_THDV_PADRAO)
    tops = []
    for nome, (kv, ords, amq) in _topologias(ped).items():
        a = _avaliar(ped, kv, ords, amq)
        a["amort_q"] = amq
        thd = float((thdv_externo or {}).get(nome, a["thd_com"]))
        sem_ext = bool(thdv_externo) and nome not in thdv_externo   # v1.61.0: não misturar fontes – sem estudo externo não concorre
        a.update(nome=nome, ordens=ords, kvars=kv, thd=thd, fonte_thd="estudo externo" if thdv_externo and nome in thdv_externo
                 else ("cálculo do banco – SEM estudo externo, não concorre" if sem_ext else "cálculo do banco (Thévenin + fundo + carga)"),
                 atende=thd <= alvo and not a["violacoes"] and not sem_ext)
        tops.append(a)
    cons = []
    for k, (txt, mono, diel) in B.CONSTRUCOES_SINT.items():
        cons.append(dict(chave=k, texto=txt, monofasico=mono, dieletrico=diel, **CONSTR_INFO.get(k, {})))
    ok = [t for t in tops if t["atende"]]
    esc_t = min(ok, key=lambda t: (t["Q"], t["perdas_kw"])) if ok else min(tops, key=lambda t: t["thd"])
    severo = esc_t["pior_I_cap"] > 1.20 or esc_t["pior_Vpico"] > 1.10
    esc_c = "robusta" if severo else "padrao"
    rec = (f"Recomendação (regra fixa): topologia {esc_t['nome']} – menor potência que atende THDv ≤ {alvo:g} % sem violar a IEEE 18"
           if ok else f"Nenhuma topologia atende THDv ≤ {alvo:g} %: a de menor THDv é {esc_t['nome']} – avaliar híbrido ou mais estágios")
    rec += (f"; construção {B.CONSTRUCOES_SINT[esc_c][0]} – "
            + ("corrente/tensão do capacitor acima de 120 %/110 % da nominal: serviço pesado." if severo else
               "solicitação do capacitor moderada.") + " A escolha final é do engenheiro.")
    if len(set(esc_t["ordens"])) > 1:   # v1.61.0 (Guilherme 28/12: "a 11 amplifica a 7 e a 7 amplifica a 5")
        rec += (" Ramos de ordens diferentes: cada ramo cria com a rede uma antirressonância abaixo da sua sintonia – um ramo "
                "superior ligado sem os inferiores amplifica as ordens de baixo. Intertravamento obrigatório: ligar da menor para a "
                "maior ordem, desligar na ordem inversa, e a abertura de um ramo inferior desliga os superiores (IEEE 1531). No "
                "CASAN ERAB (ATP validado): só a 11ª ligada → V7 5,1→7,3 % e V5 9,0→11,4 %; 7ª + 11ª sem a 5ª → V5 9,0→10,3 %. "
                "Opção: ramo mais alto amortecido (resistor em paralelo com o reator, q ≈ 5) – remove a antirressonância entre "
                "ramos com pouca perda de filtragem (CASAN: DTT 4,94 → 4,99 %).")
    if not thdv_externo:   # v1.61.0 (lição CASAN ERAB): o cálculo do banco não tem a capacitância da rede de MT nem a ressonância de alta
        rec += (" ATENÇÃO: THDv pelo cálculo do banco (Thévenin indutivo). Com cabos de MT longos, inversores com AFE/notches ou meta apertada, "
                "confirmar no estudo ATP e passar o resultado em thdv_externo – no CASAN ERAB o cálculo deu 4,1 % para a 5ª pura e o ATP "
                "validado na medição 7,5 %.")
    return dict(alvo=alvo, topologias=tops, construcoes=cons, escolha_topologia=esc_t["nome"], escolha_construcao=esc_c,
                recomendacao=rec)


def tabela(op):
    import pandas as pd
    lin = []
    for t in op["topologias"]:
        lin.append({"Topologia": t["nome"], "THDv com filtro (%)": round(t["thd"], 2), "Fonte": t["fonte_thd"],
                    "Q total (kvar)": round(t["Q"], 0), "I cap / nominal (pior)": round(t["pior_I_cap"], 2),
                    "Perdas reatores + resistor (kW)": round(t["perdas_kw"], 2), "Antirressonâncias (ordem)": ", ".join(f"{x:g}" for x in t.get("antirressonancias", [])),
                    "Atende": "sim" if t["atende"] else "não",
                    "Recomendada": "◀" if t["nome"] == op["escolha_topologia"] else ""})
    return pd.DataFrame(lin)


def tabela_construcoes(op):
    import pandas as pd
    return pd.DataFrame([{"Construção": c["texto"], "Prós": c.get("prós", ""), "Contras": c.get("contras", ""),
                          "Normas": c.get("norma", ""), "Recomendada": "◀" if c["chave"] == op["escolha_construcao"] else ""}
                         for c in op["construcoes"]])


def gravar(op, pasta):
    """OPCOES_SINTONIZADO.md + .xlsx na pasta do projeto."""
    import os
    os.makedirs(pasta, exist_ok=True)
    t1, t2 = tabela(op), tabela_construcoes(op)
    with __import__("pandas").ExcelWriter(os.path.join(pasta, "OPCOES_SINTONIZADO.xlsx")) as xw:
        t1.to_excel(xw, sheet_name="Topologias", index=False); t2.to_excel(xw, sheet_name="Construcoes", index=False)
    L = ["# Opções de filtro sintonizado – escolha do engenheiro", "", op["recomendacao"], "", "## Topologias", "",
         "| " + " | ".join(t1.columns) + " |", "|" + "---|" * len(t1.columns)]
    L += ["| " + " | ".join(str(v) for v in r) + " |" for r in t1.values.tolist()]
    L += ["", "## Construções", "", "| " + " | ".join(t2.columns) + " |", "|" + "---|" * len(t2.columns)]
    L += ["| " + " | ".join(str(v) for v in r) + " |" for r in t2.values.tolist()]
    with open(os.path.join(pasta, "OPCOES_SINTONIZADO.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    return pasta
