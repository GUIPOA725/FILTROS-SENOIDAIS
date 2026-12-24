"""Leitura da solicitação e das medições para o FILTRO ATIVO – AHF / SVG (v1.42.1).

Mesmo caminho dos bancos (leitor_ia.extrair_dados: Claude Code pela assinatura, API ou compatível OpenAI; sem IA, regras),
com instrução e campos próprios do filtro ativo: corrente de desequilíbrio (sequência negativa ou correntes por fase),
corrente de neutro, funções pedidas (harmônicas / FP / desequilíbrio), banco existente e conversores a tiristor.
`aplicar()` passa os dados para o PedidoAtivo e devolve a justificativa e as lacunas para a tela.
"""
import math
import re

from . import leitor_banco as LB

CAMPOS = dict(LB.CAMPOS)
CAMPOS.update({
    "harm_corrente_ang_graus": "object", "medicao_ponto": "string",
    "fios": "string", "correntes_fase_a": "array", "corrente_seq_negativa_a": "number", "desequilibrio_corrente_pct": "number",
    "corrente_neutro_a": "number", "banco_existente_com_reator": "boolean", "thdi_alvo_pct": "number",
    "conversores_tiristor_kva": "number", "altitude_m": "number", "sala": "string", "poeira": "string",
    "funcoes_pedidas": "strings",
    # v1.44.0 – conferência da medição e dados de placa
    "tensao_medida_v": "number", "fp_real_relatorio": "number", "painel_v_linha_v": "number", "painel_corrente_a": "number",
    "painel_kw": "number", "painel_thdi_pct": "number", "cargas_ligadas_medicao": "number", "cargas_pior_caso": "number",
    "medicoes_dias_diferentes": "boolean", "cargas_placa": "cargas",
    # v1.49.7 (REQ-ATV-008) – inversor de campo pelas FOTOS (plaqueta, teclado, gabinete) e pelo manual
    "inversor_modelo": "string", "inversor_codigo_tipo": "string", "inversor_entrada": "string",
    "inversor_reator_uh": "number", "inversor_reator_a": "number", "inversor_indutor_cc_pct": "number",
    "inversor_chaveamento_khz": "number", "inversor_fonte": "string",
})
for _k in ("estagios_kvar", "nr", "ordens", "quantidade", "modulo_ou_painel", "tipo_pedido"):
    CAMPOS.pop(_k, None)

INSTRUCAO = """Você é engenheiro de aplicação de FILTROS ATIVOS (AHF – filtro ativo de harmônicas) e SVG (compensador estático de
reativos) em baixa tensão. Extraia da solicitação (e-mail e anexos: pedido, unifilar, placa do trafo, relatório de qualidade de
energia, planilhas/exportações de MEDIÇÃO – Dranview, Fluke, CSV/XLSX) os dados e chame a ferramenta `registrar_ativo`.
Regras:
- O texto do INÍCIO é o comando do engenheiro: quando ele define um valor, esse valor vale sobre os documentos.
- Use só o que está escrito ou medido; não invente. Ausentes: omita e liste em `lacunas` com a premissa sugerida.
- Medição no ponto onde o equipamento será ligado, pior caso: kw_carga = demanda ativa P95 (ou máxima); fp_atual = FP de
  deslocamento medido SEM o banco/filtro; corrente_fundamental_a = corrente de 60 Hz P95 (pior fase).
- harm_corrente_ang_graus: ÂNGULO de fase de cada harmônica de corrente (graus, fase A), SÓ se o relatório do analisador trouxer, ex. {"5": 175}.
- medicao_ponto: onde a medição foi feita (ex. 'secundário do trafo', 'entrada do QGBT', 'alimentador do chiller').
- harm_corrente_a: corrente harmônica por ordem em AMPÈRES, P95 (ou máximo) da PIOR fase, ex. {"5": 180, "7": 110, "11": 50};
  se só houver %, use harm_corrente_pct (% da fundamental). dhti_carga_pct = THDi/TDD; dhtv_pct = THDv; harm_tensao_pct por ordem.
- ATENÇÃO ao THDi: use o THDi COM CARGA (no momento de maior corrente, média em carga ou P95), NUNCA o pico "no momento de maior
  distorção" – esse pico acontece com carga leve e, multiplicado pela corrente cheia, dobra o filtro. Leia o espectro nos
  gráficos de barras do momento de maior corrente (% da fundamental) e converta em A com a corrente fundamental desse momento.
- Desequilíbrio: corrente_seq_negativa_a se o relatório trouxer I2 (sequência negativa) em A; desequilibrio_corrente_pct se
  trouxer % de desequilíbrio de corrente; correntes_fase_a = [IA, IB, IC] RMS (P95) se houver as três.
- corrente_neutro_a = corrente de neutro P95 (só 3 fios + neutro); fios = "3P4W" se houver neutro na barra, senão "3P3W".
- funcoes_pedidas: o que o cliente quer compensar, entre "harmonicas", "fp", "desequilibrio" (ex. 'corrigir FP e harmônicas'
  → ["harmonicas","fp"]). Omita se não disser.
- kvar_existente: banco de capacitores que continua ligado na barra; banco_existente_com_reator true/false; fd_pct se informado.
- conversores_tiristor_kva: motores CC, fornos de indução, retificadores a tiristor na barra (kVA somados).
- trafo_kva, trafo_z_pct, scc_rede_mva; amb_c; altitude_m; sala ("climatizada"/"ventilada"); poeira ("limpa", "industrial",
  "pesada", "condutiva" – pó metálico/alumínio/carvão = condutiva). thdi_alvo_pct se o cliente pedir um TDD.
- CONFERÊNCIA DA MEDIÇÃO (a plataforma confere se os números fecham – traga-os mesmo que pareçam errados, sem corrigir):
  tensao_medida_v = tensão de LINHA média medida pelo analisador; fp_real_relatorio = FP total/verdadeiro do relatório;
  dhti_carga_pct = THDi com carga; correntes_fase_a = [IA, IB, IC] no momento de maior corrente.
- FOTOS do multimedidor fixo do painel (PM5300, PowerLogic, Kron, Embrasul fixo...): painel_v_linha_v (se a tela mostrar
  fase-neutro, multiplique por 1,732), painel_corrente_a (média), painel_kw, painel_thdi_pct se houver tela de harmônicas.
- Quantas cargas principais estavam ligadas na medição (cargas_ligadas_medicao: tela de supervisão, texto do relatório) e
  quantas funcionam juntas no pior caso (cargas_pior_caso, pelo pedido do cliente ou pelo engenheiro); medicoes_dias_diferentes
  = true se cada carga foi medida num dia diferente.
- cargas_placa: lista das cargas pela PLACA / unifilar / fotos: [{"tipo": ..., "kw": ..., "qtd": ...}], tipo entre
  "vfd6_sem_reator", "vfd6_com_reator", "vfd12", "afe", "cc_tiristor", "forno_inducao", "forno_inducao_12p", "motor_direto",
  "linear". Inversor de 6 pulsos de grande porte (Vacon/Danfoss NX, ABB ACS880 padrão, WEG CFW11 com indutor) = "vfd6_com_reator";
  "low harmonic"/regenerativo/AFE = "afe"; 12 ou 18 pulsos = "vfd12". kw = potência de entrada por unidade (placa do chiller/
  inversor; se só houver medição por carga, use a demanda máxima de cada uma).
- INVERSOR DE CAMPO (fotos da plaqueta/etiqueta lateral, do teclado, do gabinete; manual): inversor_modelo (fabricante e família,
  ex. "VACON NX refrigerado a líquido", "Danfoss VLT FC102"); inversor_codigo_tipo = código de tipo COMPLETO como está na
  plaqueta (ex. "NXP 0520 5 A 0 N 1 YWV A1A20000E3"), sem completar o que não for legível; inversor_entrada entre "sem",
  "reator_ca", "indutor_cc", "ca_cc", "12p", "18p", "afe", "passivo" SÓ se estiver escrito/visível (reator CA visto no painel,
  indutor CC citado no manual, filtro LCL de AFE visto); inversor_reator_uh / inversor_reator_a da placa do reator;
  inversor_indutor_cc_pct; inversor_chaveamento_khz se aparecer no teclado/parâmetro; inversor_fonte = foto/arquivo de cada dado.
  Se a plaqueta não aparecer nas fotos, NÃO deduza a tecnologia: liste em lacunas "foto da plaqueta do inversor".
"""


def _ferramenta():
    props = {}
    for k, v in CAMPOS.items():
        if v == "array":
            props[k] = {"type": "array", "items": {"type": "number"}}
        elif v == "strings":
            props[k] = {"type": "array", "items": {"type": "string"}}
        elif v == "cargas":
            props[k] = {"type": "array", "items": {"type": "object", "properties": {
                "tipo": {"type": "string"}, "kw": {"type": "number"}, "qtd": {"type": "number"}}}}
        elif v == "object":
            props[k] = {"type": "object", "additionalProperties": {"type": "number"}}
        else:
            props[k] = {"type": v}
    props["lacunas"] = {"type": "array", "items": {"type": "string"}}
    props["evidencias"] = {"type": "array", "items": {"type": "string"},
                           "description": "De onde saiu cada número importante (arquivo/aba/coluna), para conferência."}
    return {"name": "registrar_ativo", "description": "Registra os dados de um filtro ativo AHF / SVG.",
            "input_schema": {"type": "object", "properties": props, "required": ["tensao_v"]}}


def ler_com_ia(texto, anexos, provedor=None):
    from .leitor_ia import extrair_dados
    dados, pc = extrair_dados(texto, anexos, INSTRUCAO, _ferramenta(), "", provedor)
    dados["_fonte"] = f"IA – {pc['nome']} / {pc['modelo']}" + (f" / esforço {pc['esforco']}" if pc.get("esforco") else "")
    return dados


def ler_por_regras(texto):
    """Sem IA: tensão, kW, FP e THDi pelo texto (o resto fica para o engenheiro)."""
    t = texto or ""
    d = LB.ler_por_regras(t)
    d.pop("tipo_pedido", None)
    d.pop("fd_pct", None)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*kW\b", t)
    if m:
        d["kw_carga"] = float(m.group(1).replace(",", "."))
    m = re.search(r"(?:FP|fator de pot[êe]ncia)\D{0,15}(0[.,]\d+)", t, re.I)
    if m:
        d["fp_atual"] = float(m.group(1).replace(",", "."))
    m = re.search(r"(?:THDi|DHTi|TDD)\D{0,10}(\d+(?:[.,]\d+)?)\s*%", t, re.I)
    if m:
        d["dhti_carga_pct"] = float(m.group(1).replace(",", "."))
    return d


def ler(texto, anexos=None, provedor=None):
    from .leitor_ia import status_provedores, config_ia, _texto_anexos
    provedor = provedor or config_ia().get("provedor_padrao", "claude")
    if status_provedores().get(provedor, {}).get("pronto"):
        try:
            return ler_com_ia(texto, anexos, provedor)
        except Exception as e:
            d = ler_por_regras((texto or "") + "\n" + _texto_anexos(anexos))
            d["lacunas"].insert(0, f"⚠️ A IA ({provedor}) falhou: {type(e).__name__}: {str(e)[:200]}")
            return d
    return ler_por_regras((texto or "") + "\n" + _texto_anexos(anexos))


# espectro típico de conversor de 6 pulsos (relativo) – só quando a medição traz o THDi sem as ordens
_ESPECTRO_6P = {5: 1.0, 7: 0.62, 11: 0.28, 13: 0.18, 17: 0.10, 19: 0.07}


def aplicar_inversor(p, dados):
    """v1.49.7: dados do inversor de campo lidos das fotos/manual → PedidoAtivo; devolve as lacunas do inversor."""
    from . import atp_ativo as HF
    f = lambda k: dados.get(k) not in (None, "", [], {})          # noqa: E731
    lac = []
    if f("inversor_modelo"):
        p.drv_modelo = str(dados["inversor_modelo"])
    if f("inversor_codigo_tipo"):
        p.drv_codigo = str(dados["inversor_codigo_tipo"])
    tec = HF.tecnologias_inversor().get("tecnologias") or {}
    dc = HF.decodificar_codigo(getattr(p, "drv_codigo", ""))
    if f("inversor_entrada") and str(dados["inversor_entrada"]) in tec:
        p.drv_entrada = str(dados["inversor_entrada"])
    elif dc.get("entrada") in tec:
        p.drv_entrada = dc["entrada"]
    for k, at in (("inversor_reator_uh", "drv_l_uh"), ("inversor_reator_a", "drv_l_a"), ("inversor_indutor_cc_pct", "drv_ldc_pct"),
                  ("inversor_chaveamento_khz", "drv_fsw_khz")):
        if f(k):
            setattr(p, at, float(dados[k]))
    if f("inversor_fonte"):
        p.drv_fonte = str(dados["inversor_fonte"])
    if str(getattr(p, "drv_entrada", "auto") or "auto") == "auto":
        lac.append("Inversor de campo: tecnologia de entrada não identificada (foto da plaqueta / manual) – escolha na tela "
                   "'Inversores de campo' ou use o pior caso (6 pulsos sem reator nem indutor)")
    if not float(getattr(p, "drv_fsw_khz", 0) or 0):
        lac.append("Inversor de campo: chaveamento não informado – premissa 2 kHz (parâmetro do inversor)")
    return lac


def aplicar(p, dados):
    """Dados lidos → PedidoAtivo (modo medição). Devolve (justificativa, lacunas, origem{campo: texto})."""
    j, lac = [], list(dados.get("lacunas") or [])
    lac += aplicar_inversor(p, dados)                              # v1.49.7
    f = lambda k: dados.get(k) not in (None, "", [], {})          # noqa: E731
    for k, at in (("cliente", "cliente"), ("projeto", "projeto"), ("local_instalacao", "projeto")):
        if f(k) and not getattr(p, at):
            setattr(p, at, str(dados[k]))
    for k, at in (("tensao_v", "tensao_v"), ("freq_hz", "freq_hz"), ("trafo_kva", "trafo_kva"), ("trafo_z_pct", "trafo_z_pct"),
                  ("scc_rede_mva", "scc_rede_mva"), ("amb_c", "amb_c"), ("altitude_m", "altitude_m"), ("fp_alvo", "fp_alvo"),
                  ("thdi_alvo_pct", "thdi_alvo_pct")):
        if f(k):
            setattr(p, at, float(dados[k]))
        elif k in ("trafo_kva", "trafo_z_pct"):
            lac.append(f"{k} não informado – mantido {getattr(p, at):g}.")
    V = p.tensao_v
    I1 = float(dados.get("corrente_fundamental_a") or 0)
    if f("kw_carga"):
        p.modo_carga = "medicao"
        p.p_kw = float(dados["kw_carga"])
        if not I1 and f("fp_atual"):
            I1 = p.p_kw * 1000 / (math.sqrt(3) * V * float(dados["fp_atual"]))
    else:
        lac.append("Demanda ativa (kW) não encontrada – informe em '2. Carga'.")
    if f("fp_atual"):
        p.fp_atual = float(dados["fp_atual"])
    elif f("kw_carga"):
        lac.append("FP de deslocamento não encontrado – mantido " + f"{p.fp_atual:g}.")
    # harmônicas de corrente
    hi = LB._num_dict(dados.get("harm_corrente_a"))
    if not hi and f("harm_corrente_pct") and I1:
        hi = {h: v / 100 * I1 for h, v in LB._num_dict(dados["harm_corrente_pct"]).items()}
        j.append(f"Harmônicas em % convertidas para A com I1 = {I1:.0f} A.")
    if not hi and f("dhti_carga_pct") and I1:
        Ih = float(dados["dhti_carga_pct"]) / 100 * I1
        n = math.sqrt(sum(v * v for v in _ESPECTRO_6P.values()))
        hi = {h: Ih * v / n for h, v in _ESPECTRO_6P.items()}
        lac.append(f"Só o THDi ({float(dados['dhti_carga_pct']):g} %) foi medido: espectro por ordem ADOTADO de conversor de 6 pulsos "
                   f"({Ih:.0f} A harmônicos) – carregar a medição por ordem para confirmar.")
    if hi:
        p.harm_a = {int(h): round(float(v), 1) for h, v in sorted(hi.items())}
        j.append("Harmônicas de corrente (A): " + ", ".join(f"h{h} {v:.0f}" if v >= 10 else f"h{h} {v:.2g}".replace(".", ",")
                                                         for h, v in sorted(hi.items())[:10]) + ".")
    ang = LB._num_dict(dados.get("harm_corrente_ang_graus"))      # v1.49.7 (REQ-ATV-010): ângulos medidos, se houver
    if ang:
        p.harm_ang_graus = {int(h): float(v) for h, v in ang.items()}
        j.append("Ângulos das harmônicas de corrente lidos da medição (estudo ATP com carga medida).")
    if f("medicao_ponto"):
        j.append(f"Ponto da medição: {dados['medicao_ponto']}.")
    # desequilíbrio
    di = 0.0
    if f("corrente_seq_negativa_a"):
        di = float(dados["corrente_seq_negativa_a"])
        j.append(f"Desequilíbrio: sequência negativa medida {di:.0f} A.")
    elif f("correntes_fase_a") and len(dados["correntes_fase_a"]) >= 3:
        ia = [float(x) for x in dados["correntes_fase_a"][:3]]
        med = sum(ia) / 3
        di = max(abs(x - med) for x in ia)
        lac.append(f"Desequilíbrio ESTIMADO pelas correntes de fase {', '.join(f'{x:.0f}' for x in ia)} A: maior desvio da média "
                   f"= {di:.0f} A (aproxima a sequência negativa sem os ângulos – confirmar com I2 do analisador).")
    elif f("desequilibrio_corrente_pct") and I1:
        di = float(dados["desequilibrio_corrente_pct"]) / 100 * I1
        j.append(f"Desequilíbrio: {float(dados['desequilibrio_corrente_pct']):g} % de {I1:.0f} A = {di:.0f} A.")
    if di:
        p.deseq_a = round(di, 1)
    if f("corrente_neutro_a"):
        p.i_neutro_a = float(dados["corrente_neutro_a"])
        p.fios = "3P4W"
    if f("fios") and str(dados["fios"]).upper() in ("3P3W", "3P4W"):
        p.fios = str(dados["fios"]).upper()
    # banco existente e tiristores
    if f("kvar_existente"):
        p.bancos_existentes = [dict(kvar=float(dados["kvar_existente"]), reator=bool(dados.get("banco_existente_com_reator")
                                                                                     or dados.get("fd_pct")),
                                    fd_pct=dados.get("fd_pct"))]
        if not f("banco_existente_com_reator") and not f("fd_pct"):
            lac.append(f"Banco existente de {float(dados['kvar_existente']):g} kvar: não informado se tem reator – considerado SEM "
                       "(reprova na mesma barra do AHF/SVG); confirmar.")
    if f("conversores_tiristor_kva"):
        p.kva_scr = float(dados["conversores_tiristor_kva"])
        p.notches = "sim"
        lac.append("Conversores a tiristor na barra: informar o reator de comutação (%) em '5. Instalação e operação'.")
    if str(dados.get("sala") or "").lower() in ("climatizada", "ventilada", "abrigada"):
        p.sala = str(dados["sala"]).lower()
    if str(dados.get("poeira") or "").lower() in ("limpa", "industrial", "pesada", "condutiva"):
        p.poeira = str(dados["poeira"]).lower()
    # funções
    fs = {str(x).lower() for x in (dados.get("funcoes_pedidas") or [])}
    tdd = 100 * math.sqrt(sum(v * v for v in hi.values())) / I1 if hi and I1 else float(dados.get("dhti_carga_pct") or 0)
    if fs:
        h = any("harm" in x for x in fs)
        fp = any(x in ("fp", "reativo") or "fator" in x for x in fs)
        dq = any("deseq" in x for x in fs)
        j.append("Funções pedidas pelo cliente: " + ", ".join(sorted(fs)) + ".")
    else:
        h = tdd >= 5 or bool(hi)
        fp = bool(f("fp_atual") and float(dados["fp_atual"]) < p.fp_alvo - 0.005)
        dq = bool(di and I1 and di >= 0.10 * I1)
        j.append("Funções pela medição: " + ", ".join(x for x, ok in (
            (f"harmônicas (TDD {tdd:.0f} %)", h), (f"FP ({float(dados.get('fp_atual') or 0):.2f} < {p.fp_alvo:g})", fp),
            (f"desequilíbrio ({di:.0f} A ≥ 10 % de I1)", dq)) if ok) + " – confira em 'Funções do equipamento'.")
    if not (h or fp or dq):
        fp = True
        lac.append("A medição não mostra o que compensar – marcado FP; confira as funções.")
    p.tipo = "ahf" if h else "svg"
    p.corrigir_fp, p.compensar_deseq = fp, dq
    if dq and not di:
        lac.append("Desequilíbrio pedido, mas sem corrente medida – informe a sequência negativa em '2. Carga'.")
    # v1.44.0 – números para a conferência da medição e cargas pela placa
    for k, at in (("tensao_medida_v", "med_v_linha_v"), ("fp_real_relatorio", "med_fp_real"), ("dhti_carga_pct", "med_thdi_pct"),
                  ("dhtv_pct", "med_thdv_pct"), ("painel_v_linha_v", "painel_v_linha_v"), ("painel_corrente_a", "painel_i_a"),
                  ("painel_kw", "painel_p_kw"), ("painel_thdi_pct", "painel_thdi_pct")):
        if f(k):
            setattr(p, at, float(dados[k]))
    if f("correntes_fase_a") and len(dados["correntes_fase_a"]) >= 3:
        p.med_i_fases_a = [float(x) for x in dados["correntes_fase_a"][:3]]
    if f("cargas_ligadas_medicao"):
        p.med_cargas_ligadas = int(dados["cargas_ligadas_medicao"])
    if f("cargas_pior_caso"):
        p.med_cargas_total = int(dados["cargas_pior_caso"])
    if dados.get("medicoes_dias_diferentes"):
        p.med_dias_diferentes = True
    from .ativo import ESPECTROS
    cp = [dict(tipo=str(c.get("tipo")), kw=float(c.get("kw") or 0), qtd=float(c.get("qtd") or 1), fu=1.0)
          for c in (dados.get("cargas_placa") or []) if isinstance(c, dict) and c.get("tipo") in ESPECTROS and c.get("kw")]
    if cp:
        p.cargas = cp
        j.append("Cargas pela placa: " + "; ".join(f"{c['qtd']:g} × {c['kw']:g} kW ({ESPECTROS[c['tipo']]['nome']})" for c in cp) + ".")
    if p.p_kw and (p.med_i_fases_a or p.med_fp_real or p.painel_p_kw or cp):
        from . import ativo_medicao as AM
        cf = AM.conferir(p)
        if cf["nivel"] != "boa":
            lac.append(f"Medição {cf['nivel'].upper()}: " + "; ".join(x["item"] for x in cf["achados"] if x["resultado"] != "OK")
                       + f". Recomendado: {AM.CAMINHOS[cf['recomendado']]} – veja 'Conferência da medição × dados de placa'.")
    origem = {k: str(dados.get("_fonte") or "leitura") for k in ("p_kw", "fp_atual", "harm_a", "deseq_a", "trafo_kva") if True}
    return j, list(dict.fromkeys(lac)), origem
