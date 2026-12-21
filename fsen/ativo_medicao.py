"""Conferência da MEDIÇÃO antes de dimensionar o filtro ativo – AHF / SVG (v1.44.0).

Caso que originou (Fraport POA, dez/2026): relatório de QEE com THDi de 55–107 %, FP 0,96 e fase B 190 A acima das outras.
Os números não fechavam entre si e o filtro saía com 1.650 A; pela placa (inversores de 6 pulsos com reator) saía com 900 A.

O que este módulo faz, sempre que a carga vem de medição:
1. confere se P, V, I, FP e THDi do relatório são compatíveis entre si (física, não opinião):
   - FP verdadeiro ≤ FP de deslocamento / √(1 + THDi²)  →  um FP alto com THDi alto é impossível;
   - P / (√3·V·I) dá o FP verdadeiro e, com ele, o THDi MÁXIMO compatível (usar a corrente máxima só aumenta esse teto);
2. compara com o multimedidor fixo do painel (foto), quando houver;
3. aponta desequilíbrio de corrente com carga trifásica equilibrada (sinal de TC/alicate/escala errados);
4. confere a tensão medida × nominal × medidor do painel;
5. confere a cobertura: quantas cargas estavam ligadas e se foram medidas em dias diferentes;
6. compara com a estimativa pelos dados de PLACA (lista de cargas com o tipo de conversor);
e recomenda o caminho: "medicao" (usar como está), "medicao_corrigida" (espectro reescalado para o THDi compatível)
ou "placa" (lista de cargas + espectro típico do conversor; a medição de campo não é usada em nada – v1.48.2).
O engenheiro escolhe na tela; a escolha e o motivo vão para o memorial.
"""
import copy
import math

RAIZ3 = math.sqrt(3)

CAMINHOS = {
    "medicao": "Medição como está",
    "medicao_corrigida": "Medição com o THDi corrigido (compatível com P, V e I)",
    "placa": "Dados de placa (lista de cargas e tipo de conversor) – a medição de campo não é usada",
}


def trava(ped, conf=None):
    """v1.48.4: (bloqueada, motivo). Medição com inconsistência física NÃO entra no projeto, a menos que o engenheiro
    escreva a justificativa (med_justificativa), que vai para o memorial e o documento mestre."""
    if not (ped.p_kw and (ped.harm_a or ped.med_i_fases_a or ped.med_fp_real)):
        return False, ""
    conf = conf or conferir(ped)
    if conf["nivel"] != "inconsistente" or str(getattr(ped, "med_justificativa", "") or "").strip():
        return False, ""
    n = sum(1 for x in conf["achados"] if x["resultado"] == "INCONSISTENTE")
    return True, f"TRAVA: medição com {n} inconsistência(s) física(s) – não usada sem justificativa do engenheiro"


def usa_medicao(ped) -> bool:
    """v1.48.2: False quando o engenheiro escolheu 'Dados de placa' – aí a medição de campo não entra em NADA
    (carga, estudo ATP, validação, consulta ao fabricante, documento mestre); fica só registrada como descartada."""
    if not (bool(getattr(ped, "usar_medicao", True)) and str(getattr(ped, "base_carga", "auto") or "auto") != "placa"):
        return False
    try:
        return not trava(ped)[0]
    except Exception:
        return True


def _thd_de_fp(fp_desl, fp_real):
    """THDi (%) que leva o FP de deslocamento ao FP verdadeiro: FPr = FPd / √(1+THD²)."""
    if not fp_real or fp_real >= fp_desl:
        return 0.0
    return 100 * math.sqrt((fp_desl / fp_real) ** 2 - 1)


def _harm_med(ped):
    """Espectro MEDIDO (o original, mesmo depois de o engenheiro usar o corrigido)."""
    return {int(h): float(a) for h, a in ((ped.harm_a_medido or ped.harm_a) or {}).items() if float(a) > 0 and int(h) > 1}


def _thdi_espectro(ped, V):
    harm = _harm_med(ped)
    if not harm or not ped.p_kw or not V:
        return 0.0
    I1 = ped.p_kw * 1000 / (RAIZ3 * V * max(min(ped.fp_atual, 1.0), 0.1))
    return 100 * math.sqrt(sum(a * a for a in harm.values())) / I1 if I1 else 0.0


def _fator_cobertura(ped):
    lig, tot = int(ped.med_cargas_ligadas or 0), int(ped.med_cargas_total or 0)
    return tot / lig if lig > 0 and tot > lig else 1.0


def conferir(ped):
    """Achados da medição + caminho recomendado. Nada aqui muda o pedido."""
    from . import ativo as A
    out = []

    def a(item, valor, limite, resultado, ref):
        out.append(dict(item=item, valor=valor, limite=limite, resultado=resultado, ref=ref))

    Vn = float(ped.tensao_v or 380)
    Vm = float(ped.med_v_linha_v or 0)
    V = Vm or Vn
    fpd = max(min(float(ped.fp_atual or 0.97), 1.0), 0.1)
    thd_esp = _thdi_espectro(ped, V)
    thd_rel = float(ped.med_thdi_pct or 0) or thd_esp
    tetos = []                                     # THDi máximo compatível com outros números

    # 1. FP verdadeiro × THDi
    if ped.med_fp_real and thd_rel:
        fp_max = fpd / math.sqrt(1 + (thd_rel / 100) ** 2)
        teto = _thd_de_fp(fpd, ped.med_fp_real)
        if ped.med_fp_real > fp_max + 0.05:
            a("Medição: FP × THDi", f"FP {ped.med_fp_real:.2f} com THDi {thd_rel:.0f} %",
              f"com THDi {thd_rel:.0f} % o FP verdadeiro seria no máximo {fp_max:.2f}; FP {ped.med_fp_real:.2f} só com THDi ≤ {teto:.0f} %",
              "INCONSISTENTE", "FP = FPdesl / √(1 + THDi²) – ou o FP do relatório é de deslocamento, ou o THDi está alto demais")
            tetos.append(("FP do relatório", teto))
        else:
            a("Medição: FP × THDi", f"FP {ped.med_fp_real:.2f} com THDi {thd_rel:.0f} %", f"FP ≤ {fp_max:.2f}", "OK",
              "FP = FPdesl / √(1 + THDi²)")
    # 2. P, V e I do analisador
    I_f = [float(x) for x in (ped.med_i_fases_a or []) if x]
    if ped.p_kw and I_f:
        Im = sum(I_f) / len(I_f)
        fpr = ped.p_kw * 1000 / (RAIZ3 * V * Im)
        if fpr > 1.03:
            a("Medição: P × V × I", f"{ped.p_kw:.0f} kW com {Im:.0f} A a {V:.0f} V → FP {fpr:.2f}", "FP ≤ 1",
              "INCONSISTENTE", "Potência maior que √3·V·I: escala de TC, tensão ou potência errada no analisador")
            tetos.append(("P, V e I do relatório", 0.0))
        else:
            teto = _thd_de_fp(fpd, fpr)
            gap = thd_rel - teto
            res = "INCONSISTENTE" if gap > 20 else "ATENÇÃO" if gap > 10 else "OK"
            a("Medição: THDi × (P, V, I)", f"THDi informado {thd_rel:.0f} %; P/(√3·V·I) = FP {fpr:.2f} → THDi ≤ {teto:.0f} %",
              "diferença ≤ 10 pontos", res,
              "Usando a corrente MÁXIMA (o pior caso para este teste): o THDi real não passa do teto calculado")
            if res != "OK":
                tetos.append(("P, V e I do relatório", teto))
    # 3. multimedidor fixo do painel
    if ped.painel_p_kw and ped.painel_i_a:
        Vp = float(ped.painel_v_linha_v or V)
        fpp = ped.painel_p_kw * 1000 / (RAIZ3 * Vp * ped.painel_i_a)
        tp = float(ped.painel_thdi_pct or 0) or _thd_de_fp(fpd, fpp)
        gap = thd_rel - tp
        res = "INCONSISTENTE" if gap > 20 else "ATENÇÃO" if gap > 10 else "OK"
        a("Medidor do painel × relatório", f"painel: {ped.painel_p_kw:.0f} kW, {ped.painel_i_a:.0f} A, {Vp:.0f} V → THDi ≈ {tp:.0f} %"
          + ("" if ped.painel_thdi_pct else f" (FP {fpp:.2f})") + f"; relatório {thd_rel:.0f} %", "diferença ≤ 10 pontos", res,
          "Multimedidor fixo (instantâneo) – outro instrumento, outro TC. Em carga parcial o THDi em % SOBE: um THDi baixo no "
          "painel com carga parcial reforça que o relatório está alto")
        if res != "OK":
            tetos.append(("medidor do painel", tp))
    # 4. desequilíbrio com carga trifásica
    if len(I_f) >= 3:
        d = (max(I_f) - min(I_f)) / (sum(I_f) / len(I_f)) * 100
        tri = ped.fios == "3P3W" or any(str(c.get("tipo", "")).startswith(("vfd", "afe", "cc_", "forno")) for c in ped.cargas or [])
        if d > 10 and tri:
            a("Medição: correntes por fase", " / ".join(f"{x:.0f}" for x in I_f) + f" A (desvio {d:.0f} %)",
              "carga trifásica equilibrada (inversores, 3 fios): ≤ 10 %", "ATENÇÃO",
              "Provável TC/alicate fora de posição ou escala errada – não usar a pior fase; dimensionar pela média")
    # 5. tensão
    if Vm:
        dv = (Vm - Vn) / Vn * 100
        if abs(dv) > 5:
            a("Medição: tensão", f"{Vm:.0f} V ({dv:+.1f} % da nominal {Vn:.0f} V)", "± 5 %", "ATENÇÃO",
              "Conferir tap do trafo ou a escala do analisador")
        if ped.painel_v_linha_v and abs(Vm - ped.painel_v_linha_v) / ped.painel_v_linha_v > 0.03:
            a("Tensão: analisador × painel", f"{Vm:.0f} V × {ped.painel_v_linha_v:.0f} V", "diferença ≤ 3 %", "ATENÇÃO",
              "Dois instrumentos discordam – um deles está com escala errada")
    # 6. cobertura
    f = _fator_cobertura(ped)
    if f > 1:
        a("Medição: cargas ligadas", f"{ped.med_cargas_ligadas} de {ped.med_cargas_total}", "pior caso medido", "ATENÇÃO",
          f"A medição não viu o pior caso: a plataforma multiplica corrente e potência por {f:.2f}")
    if ped.med_dias_diferentes:
        a("Medição: dias diferentes", "cargas medidas em dias diferentes", "medição simultânea no ponto de ligação", "ATENÇÃO",
          "Somar picos de dias diferentes superestima; preferir a medição no ponto de ligação ou a placa")
    # 7. placa × medição
    est = None
    if ped.cargas:
        pe = copy.deepcopy(ped)
        pe.modo_carga = "estimativa"
        est = A.carga(pe)
        if _harm_med(ped) and ped.p_kw:
            pm = copy.deepcopy(ped)
            pm.modo_carga = "medicao"
            pm.harm_a = _harm_med(ped)
            Ih_m = A.carga(pm)["Ih"]
            r = Ih_m / est["Ih"] if est["Ih"] else 0
            res = "INCONSISTENTE" if r > 2.0 or (r and r < 0.5) else "ATENÇÃO" if r > 1.5 or (r and r < 0.6) else "OK"
            a("Medição × placa", f"harmônicas medidas {Ih_m:.0f} A × placa {est['Ih']:.0f} A (× {r:.1f})", "0,6 a 1,5 ×", res,
              "Placa: espectro típico do tipo de conversor informado. Fora da faixa: conversor diferente do declarado ou medição errada")
            tipos = {c.get("tipo") for c in ped.cargas}
            tip = max((math.sqrt(sum(v * v for v in A.ESPECTROS[t]["h"].values())) * 100 for t in tipos if t in A.ESPECTROS), default=0)
            if tip and thd_rel > 1.4 * tip:
                a("THDi × tipo de conversor", f"THDi {thd_rel:.0f} %", f"típico do conversor informado ≈ {tip:.0f} % (máx. 2×)",
                  "INCONSISTENTE" if thd_rel > 2.0 * tip else "ATENÇÃO",
                  "Ou o conversor não tem o reator declarado (conferir a placa/código do inversor), ou a medição está errada")

    n_inc = sum(1 for x in out if x["resultado"] == "INCONSISTENTE")
    n_at = sum(1 for x in out if x["resultado"] == "ATENÇÃO")
    # teto do THDi para a correção: medidor do painel > P, V e I > FP (o FP do relatório pode ser o de DESLOCAMENTO – fraco)
    ordem = ("medidor do painel", "P, V e I do relatório", "FP do relatório")
    teto = next((t for o in ordem for n, t in tetos if n == o and t > 0), 0.0)
    if n_inc and ped.cargas:
        rec, motivo = "placa", (f"{n_inc} inconsistência(s) física(s) na medição: dimensionar pela placa – a medição "
                                "de campo não é usada")
    elif n_inc and teto and thd_esp:
        rec, motivo = "medicao_corrigida", (f"{n_inc} inconsistência(s) na medição e sem lista de cargas: reescalar o espectro medido "
                                            f"para o THDi compatível ({teto:.0f} %) – informe as cargas pela placa para conferir")
    elif n_at >= 2 and ped.cargas:
        rec, motivo = "placa", f"{n_at} pontos de atenção na medição: comparar com a placa e preferir o menor risco de erro"
    else:
        rec, motivo = "medicao", "medição sem inconsistência física" + (f" ({n_at} ponto(s) de atenção)" if n_at else "")
    nivel = "inconsistente" if n_inc else "duvidosa" if n_at else "boa"
    return dict(achados=out, nivel=nivel, recomendado=rec, motivo=motivo, thdi_relatorio=thd_rel, thdi_espectro=thd_esp,
                thdi_teto=teto, fator_cobertura=f, estimativa_placa=est, tem_medicao=bool(ped.p_kw and _harm_med(ped)))


def aplicar_caminho(ped, caminho, conf=None, motivo=None):
    """Pedido pronto para o caminho escolhido (cópia); grava a base e o motivo em origem_dados.
    motivo: texto do engenheiro (ex. 'medição descartada – não representativa'); se vazio, usa o da conferência."""
    conf = conf or conferir(ped)
    bloq, mot_t = trava(ped, conf)
    if bloq and caminho != "placa" and ped.cargas:          # v1.48.4: medição inconsistente sem justificativa → placa
        caminho, motivo = "placa", mot_t + ((" – " + motivo) if motivo else "")
    p = copy.deepcopy(ped)
    p.base_carga = caminho
    p.usar_medicao = caminho != "placa"            # v1.48.3: a chave da tela acompanha o caminho
    if caminho == "placa":
        p.modo_carga = "estimativa"
        p.origem_dados["base_carga"] = "dados de placa, medição de campo não usada – " + (motivo or conf["motivo"])
    elif caminho == "medicao_corrigida" and conf["thdi_teto"] and conf["thdi_espectro"]:
        k = conf["thdi_teto"] / conf["thdi_espectro"]
        p.modo_carga = "medicao"
        p.harm_a_medido = _harm_med(ped)
        p.harm_a = {h: round(v * k, 1) for h, v in p.harm_a_medido.items()}
        p.origem_dados["base_carga"] = (f"medição com o espectro × {k:.2f} (THDi {conf['thdi_espectro']:.0f} % → {conf['thdi_teto']:.0f} %, "
                                        "compatível com P, V e I) – " + conf["motivo"])
    else:
        p.modo_carga = "medicao"
        if ped.harm_a_medido:                     # volta ao espectro original
            p.harm_a, p.harm_a_medido = dict(ped.harm_a_medido), {}
        p.origem_dados["base_carga"] = "medição – " + conf["motivo"]
    return p


def caminhos_possiveis(ped, conf=None, so_medicao=False):
    """so_medicao=True (chave 'Usar a medição' = Sim): só os caminhos que usam a medição."""
    conf = conf or conferir(ped)
    c = []
    if conf["tem_medicao"]:
        c.append("medicao")
        if conf["thdi_teto"] and conf["thdi_espectro"] and conf["thdi_teto"] < conf["thdi_espectro"] - 1:
            c.append("medicao_corrigida")
    if ped.cargas and not so_medicao:
        c.append("placa")
    return c


def comparar_caminhos(ped, catalogo=None, conf=None):
    """Dimensiona por cada caminho possível – mesma rotina do botão Dimensionar."""
    from . import ativo as A
    conf = conf or conferir(ped)
    linhas = []
    for cm in caminhos_possiveis(ped, conf):
        p = aplicar_caminho(ped, cm, conf)
        r = A.dimensionar(p, catalogo)
        e, n, cg = r["escolha"], r["necessidade"], r["carga"]
        linhas.append(dict(caminho=CAMINHOS[cm], chave=cm, recomendado=cm == conf["recomendado"], P_kW=round(cg["P_kw"]),
                           Ih_A=round(cg["Ih"]), THDi_pct=round(cg["thdi"]), I_projeto_A=round(n["I_proj"]),
                           solucao=(f"{e['n']} × {e['modulo']['modelo']} = {e['I_total']:.0f} A" if e else "sem módulo"),
                           sistemas=(e or {}).get("n_sistemas")))
    return linhas
