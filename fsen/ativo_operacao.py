"""Requisitos de instalação e OPERAÇÃO do AHF/SVG – v1.41.0.

O filtro ativo é eletrônica de potência (IGBT chaveando em kHz, capacitores eletrolíticos no barramento CC, ventiladores):
o que derruba um filtro ativo em campo quase nunca é a corrente – é temperatura, poeira, ar, rede "suja" e a vizinhança.
Este módulo transforma o pedido + o resultado do dimensionamento em verificações e requisitos para o memorial, a ET e a
proposta:

  1. Temperatura da sala – climatizada (setpoint + cenário de FALHA do ar-condicionado) ou ventilada (ar externo):
     corrente disponível em cada cenário pela regra do catálogo; sem regra do fabricante acima da faixa = sem garantia.
  2. Ar-condicionado (kW, TR, BTU/h, N+1) ou vazão de ventilação da sala (V = 3,0·P/ΔT, ar 1,2 kg/m³, cp 1005 J/kgK).
  3. Vida relativa de capacitores/ventiladores pela temperatura (regra de Arrhenius: ½ a cada +10 K – ordem de grandeza).
  4. Poeira e umidade: limpa / industrial / pesada / CONDUTIVA (pó metálico, carvão, grafite) → tipo de ventilação/sala.
  5. Grau de carga previsto (I necessária ÷ I instalada): < 50 % = capital parado; > 90 % = sem folga.
  6. Chaveamento em alta frequência: ripple na barra, bancos sem reator, cabos e aterramento.
  7. Rede com NOTCHES de comutação (conversores a tiristor: motores CC, fornos de indução, retificadores):
     profundidade estimada do notch na barra e limites da IEEE 519-1992 tab. 10.2; interharmônicas de fornos de indução.
"""
from __future__ import annotations

import math

RAIZ3 = math.sqrt(3)
TR_KW = 3.517                                   # 1 TR = 12 000 BTU/h = 3,517 kW
CARGAS_SCR = {"cc_tiristor", "forno_inducao", "forno_inducao_12p"}
CARGAS_INTERHARM = {"forno_inducao", "forno_inducao_12p"}
# IEEE 519-1992 tab. 10.2 (≤ 1 kV): profundidade do notch, THDv e área do notch (V·µs referida a 480 V)
NOTCH_LIM = dict(especial=(10.0, 3.0, 16400), geral=(20.0, 5.0, 22800), dedicado=(50.0, 10.0, 36500))

POEIRA = {
    "limpa": dict(nome="limpa (sala elétrica fechada)", nivel="OK",
                  req="Filtros de ar dos módulos: limpeza ou troca MENSAL (CoePower AHF pág 3); limpeza do dissipador anual."),
    "industrial": dict(nome="industrial (pó comum)", nivel="ATENÇÃO",
                       req="Filtro de ar na entrada do painel (G3/G4) e limpeza/troca MENSAL (manual CoePower: filtro sujo reduz a "
                           "compensação e leva a sobretemperatura do IGBT). Preferir sala pressurizada com ar filtrado."),
    "pesada": dict(nome="pesada (fundição, cimento, madeira)", nivel="ATENÇÃO",
                   req="Não usar ar da área de produção: sala elétrica fechada e pressurizada com ar filtrado/climatizado, ou painel "
                       "IP54 com ar-condicionado de painel (circuito fechado). Plano de limpeza mensal obrigatório."),
    "condutiva": dict(nome="CONDUTIVA (pó metálico, alumínio, carvão, grafite)", nivel="REPROVADO",
                      req="Pó condutivo não pode passar pelos módulos (curto entre barramentos/IGBT): só sala CLIMATIZADA FECHADA "
                          "(ar recirculado, pressão positiva, sem tomada de ar da produção) ou painel IP54 com ar-condicionado de "
                          "painel. Ventilação frente → trás com ar da área é proibida."),
}


def _tmax(res, esc):
    m = (esc or {}).get("modulo") or {}
    fx = m.get("faixa_temperatura_c") or (res.get("catalogo") or {}).get("faixa_temperatura_c") or [None, 40]
    return float(fx[1] if fx[1] is not None else 40)


def _derating_t(res, esc, T):
    """Fator de corrente na temperatura T pela regra do catálogo (módulo > fabricante); None = fabricante não garante."""
    from . import ativo_catalogo as AC
    m = (esc or {}).get("modulo") or {}
    cat_fab = dict(derating_temperatura=(res.get("catalogo") or {}).get("derating_temperatura"),
                   faixa_temperatura_c=(res.get("catalogo") or {}).get("faixa_temperatura_c"))
    dt = m.get("derating_temperatura") or cat_fab.get("derating_temperatura")
    tmax = _tmax(res, esc)
    lim_abs = float((dt or {}).get("max_c", tmax + 10 if dt else tmax))
    if T > lim_abs or (not dt and T > tmax):
        return None
    f, _ = AC.derating(cat_fab, m, T, 0.0)
    return f


def _d(x, n=1):
    """Decimal com vírgula (padrão dos documentos)."""
    return f"{x:.{n}f}".replace(".", ",")


def _mil(x):
    """Número inteiro com ponto de milhar (padrão brasileiro)."""
    return f"{x:,.0f}".replace(",", ".")


def vida_relativa(T, T_ref=35.0):   # v1.50.0: 35 °C = média 24 h IEC 61439-1 §7.1.1 (mesma base do estudo ATP)
    """Vida de capacitores eletrolíticos/ventiladores relativa à de T_ref (½ a cada +10 K – ordem de grandeza)."""
    return 2 ** ((T_ref - T) / 10.0)


def notch(ped, rd, cg, cat_info=None):
    """Profundidade estimada do notch de comutação na barra: d = Xs / (Xs + Xc) (Xs = rede+trafo; Xc = reator/trafo do conversor)."""
    scr = [c for c in (ped.cargas or []) if c.get("tipo") in CARGAS_SCR]
    kw = sum(float(c.get("kw", 0)) * float(c.get("qtd", 1)) for c in scr)
    med = (getattr(ped, "notch_medido", None) or {}).get("resumo")   # v1.50.0: entalhe MEDIDO na forma de onda manda
    tem = bool(scr) or getattr(ped, "notches", "auto") == "sim" or bool(med)
    if getattr(ped, "notches", "auto") == "nao":
        tem = False
    if not tem:
        return None
    S = (kw / 0.9 if kw else float(getattr(ped, "kva_scr", 0) or 0)) * 1000
    rc = float(getattr(ped, "reator_scr_pct", 0) or 0)
    Xs = rd["X_ohm"]
    out = dict(cargas_kw=round(kw), reator_pct=rc, inter=any(c.get("tipo") in CARGAS_INTERHARM for c in scr))
    if S and rc:
        Xc = rc / 100 * ped.tensao_v ** 2 / S
        out["profundidade_pct"] = Xs / (Xs + Xc) * 100
    else:
        out["profundidade_pct"] = None          # sem reator de comutação informado: notch ≈ profundo (até 100 % no conversor)
    if med:
        out.update(profundidade_pct=float(med["prof_max_pct"]), area_medida_vus=med.get("area_max_vus"), medido=True,
                   origem_medida=med.get("origem", "forma de onda medida (PlataformaQEE)"))
    sist = getattr(ped, "sistema_notch", "geral") or "geral"
    d_lim, thd_lim, area480 = NOTCH_LIM.get(sist, NOTCH_LIM["geral"])
    out.update(sistema=sist, lim_prof_pct=d_lim, lim_thdv_pct=thd_lim, lim_area_vus=round(area480 * ped.tensao_v / 480),
               fonte="IEEE 519-1992 tab. 10.2")
    ci = cat_info or {}
    if ci.get("notch_prof_max_pct"):                # o fabricante declara o que o filtro aceita (ex.: Schaffner)
        out["fab_prof_pct"] = float(ci["notch_prof_max_pct"])
        out["fab_area_vus"] = round(float(ci.get("notch_area_vus_por_v") or 0) * ped.tensao_v) or None
    return out


def operacao(ped, res, pn=None):
    """Verificações e requisitos de instalação/operação. Devolve dict(conferencias, requisitos, termica, notch, ...)."""
    esc, nec, rd, cg = res.get("escolha"), res["necessidade"], res["rede"], res["carga"]
    conf, req = [], []

    def c(item, valor, limite, nivel, ref):
        conf.append(dict(item=item, valor=valor, limite=limite, resultado=nivel, ref=ref))

    out = dict(conferencias=conf, requisitos=req)
    if not esc:
        return out
    sala = getattr(ped, "sala", "climatizada") or "climatizada"
    T = float(ped.amb_c)
    T_ext = float(getattr(ped, "temp_externa_max_c", 38.0) or 38.0)
    tmax = _tmax(res, esc)
    I_mod_nom = float(esc["modulo"]["corrente_a"])
    n = int(esc["n"])
    I_req = float(nec["I_req"])

    # ---------------------------------------------------------------- perdas que vão para a sala
    if pn and (pn.get("termica") or {}).get("perdas_w"):
        P_w = float(pn["termica"]["perdas_w"]["total"])
        p_fonte = "painel: módulos, disjuntores, barramento e comando"
    else:
        P_w = float(esc["perdas_kw"]) * 1000 * 1.15
        p_fonte = "módulos + 15 % para disjuntores, barramento e comando"
    P_out = float(getattr(ped, "outras_perdas_sala_kw", 0) or 0) * 1000
    P_sala = P_w + P_out

    # ---------------------------------------------------------------- 1. temperatura e cenários
    cen = []

    from . import ativo_catalogo as AC
    cat_alt = dict(derating_altitude=(res.get("catalogo") or {}).get("derating_altitude"))
    f_alt, _ = AC.derating(cat_alt, {k: v for k, v in esc["modulo"].items() if k == "derating_altitude"}, -99.0, ped.altitude_m)

    def cenario(nome, Tc):
        f = _derating_t(res, esc, Tc)
        # corrente disponível = n × I nominal × derating de temperatura × derating de altitude
        disp = None if f is None else n * I_mod_nom * f * f_alt
        cen.append(dict(cenario=nome, T_c=Tc, fator=f, I_disp=disp, vida=vida_relativa(Tc)))
        return cen[-1]

    cp = cenario("projeto", T)
    if sala == "climatizada":
        T_falha = float(getattr(ped, "temp_falha_ac_c", 0) or 0) or (T_ext + 7.0)
        cf = cenario("falha do ar-condicionado", T_falha)
        if T > 32:
            c("Setpoint da sala climatizada", f"{T:g} °C", "≤ 30 °C recomendado (folga para o ar-condicionado)", "ATENÇÃO",
              "Boa prática / vida dos capacitores")
        if cf["fator"] is None:
            c("Falha do ar-condicionado", f"sala chega a ≈ {T_falha:g} °C", f"fabricante garante até {tmax:g} °C (sem regra acima)",
              "ATENÇÃO", "Catálogo do fabricante – o módulo limita a corrente ou desarma por sobretemperatura do IGBT")
            req.append(f"Ar-condicionado REDUNDANTE (N+1) ou alarme de temperatura da sala integrado ao AHF/SVG: sem o ar a sala chega a "
                       f"≈ {T_falha:g} °C e o fabricante não garante operação acima de {tmax:g} °C.")
        else:
            ok = cf["I_disp"] >= I_req - 1e-6
            c("Falha do ar-condicionado", f"{T_falha:g} °C → {cf['I_disp']:.0f} A disponíveis (fator {_d(cf['fator'], 2)})",
              f"≥ {I_req:.0f} A necessários (sem margem)", "OK" if ok else "ATENÇÃO", "Regra de derating do catálogo")
        # ar-condicionado
        kw_ac = P_sala / 1000 * 1.2                       # +20 %: insolação/paredes/pessoas não modeladas
        out["ar_condicionado"] = dict(kw=round(kw_ac, 1), tr=round(kw_ac / TR_KW, 1), btuh=round(kw_ac * 3412 / 1000) * 1000,
                                      unidades="2 × 100 % (N+1)" if getattr(ped, "ac_redundante", True) else "1 × 100 %",
                                      base=f"{_d(P_sala / 1000, 1)} kW de perdas ({p_fonte}" + (f" + {_d(P_out / 1000, 1)} kW de outros equipamentos" if P_out else "") + ") × 1,2")
        a = out["ar_condicionado"]
        c("Ar-condicionado da sala", f"{_d(a['kw'], 1)} kW = {_d(a['tr'], 1)} TR ≈ {_mil(a['btuh'])} BTU/h",
          f"{a['unidades']}; base {a['base']}", "INFO", "Balanço térmico (perdas a plena carga)")
        req.append(f"Sala climatizada a {T:g} °C: ar-condicionado de {_d(a['kw'], 1)} kW ({_d(a['tr'], 1)} TR) – {a['unidades']}; "
                   "insuflar na FRENTE do painel (entrada de ar dos módulos) e não na traseira.")
    elif sala == "abrigada":                        # v1.50.0 (REQ-ATV-020): sala grande, abrigada, não climatizada
        _cq = cenario("dia mais quente (abrigada)", T_ext + 5.0)     # v1.55.0: capacidade pela regra de redução do catálogo
        _dtr = ((esc or {}).get("modulo") or {}).get("derating_temperatura") or (res.get("catalogo") or {}).get("derating_temperatura") or {}
        _Ip = float(nec.get("I_proj") or I_req)
        if _cq["fator"] is not None and _dtr:
            _okq = _cq["I_disp"] >= _Ip - 1e-6
            c("Sala abrigada não climatizada", f"ar dos módulos acompanha o ar externo (máxima anual média {T_ext:g} °C, ASHRAE) com amortecimento; "
              f"no dia mais quente ({T_ext + 5:g} °C) {_cq['I_disp']:.0f} A disponíveis (fator {_d(_cq['fator'], 2)})",
              f"≥ {_Ip:.0f} A (com margem); redução de {float(_dtr.get('pct_por_c', 0)):g} %/K acima de {float(_dtr.get('acima_de_c', 40)):g} °C "
              + ("(PREMISSA de mercado – curva do fabricante pedida)" if _dtr.get("premissa") else "(catálogo)"),
              "OK" if _okq else ("ATENÇÃO" if _cq["I_disp"] >= I_req - 1e-6 else "REPROVADO"),
              "Simulação anual 8760 h (estudo ATP, seção 3.5); " + str(_dtr.get("fonte") or "regra de redução do catálogo"))
        else:
            c("Sala abrigada não climatizada", f"ar dos módulos acompanha o ar externo (máxima anual média {T_ext:g} °C, ASHRAE) com amortecimento",
              f"fabricante garante até {tmax:g} °C; acima vale a curva dele (pedida)", "ATENÇÃO",
              "Simulação anual 8760 h (estudo ATP, seção 3.5) – horas acima da faixa e filtragem entregue")
        req += ["Sala abrigada não climatizada: tomada de ar dos painéis na parte BAIXA da sala (ar mais frio) e saída do ar quente "
                "pelo alto ou por duto para fora da sala – o calor do filtro não pode voltar à frente dos painéis;",
                "Venezianas/ventilação da sala desobstruídas; alarme de temperatura do ar dos painéis e dos módulos integrado ao "
                "supervisório; registrador de temperatura na sala no primeiro verão (calibra a simulação anual);",
                "Nas horas mais quentes do verão os módulos reduzem a corrente (curva do fabricante): a filtragem cai dentro do previsto "
                "na simulação anual – não é defeito."]
    else:
        dT = tmax - T_ext
        if T < T_ext + 3:
            c("Temperatura de projeto × ar externo", f"projeto {T:g} °C; ar externo até {T_ext:g} °C",
              f"sala ventilada: projeto ≥ {T_ext + 3:g} °C (ar externo + 3 K)", "ATENÇÃO",
              "A sala ventilada nunca fica mais fria que o ar que entra – a temperatura de projeto está otimista")
        if dT <= 3:
            c("Ventilação da sala", f"ar externo {T_ext:g} °C", f"< {tmax - 3:g} °C para ventilar (limite {tmax:g} °C do fabricante)",
              "REPROVADO", "Sem diferença de temperatura não há vazão que resolva – climatizar a sala")
            req.append("Ar externo quente demais para ventilar: a sala do AHF/SVG precisa ser CLIMATIZADA.")
        else:
            dT_us = min(dT - 2, 10.0)
            V = 3.0 * P_sala / dT_us
            out["ventilacao_sala"] = dict(m3h=round(V, -1), dT_k=dT_us)
            dificil = dT_us < 5
            c("Ventilação da sala", f"{_mil(V)} m³/h (ΔT {dT_us:.0f} K, ar externo {T_ext:g} °C)",
              f"ar de entrada filtrado ≤ {tmax:g} °C" + ("; ΔT < 5 K → vazão impraticável, climatizar" if dificil else ""),
              "ATENÇÃO" if dificil else "INFO", "Balanço térmico V = 3,0·P/ΔT")
            req.append(f"Sala ventilada: insuflamento de {_mil(V)} m³/h de ar FILTRADO na frente dos painéis e exaustão pelo alto, "
                       f"oposta; a sala fica ≈ {T_ext + dT_us:g} °C nos dias mais quentes."
                       + (" Com tão pouca folga de temperatura a vazão fica enorme: CLIMATIZAR a sala." if dificil else ""))
        cenario("dia mais quente (ventilada)", T_ext + min(max(dT - 2, 0), 10.0))
    vida_txt = "; ".join(f"{x['T_c']:g} °C → ×{_d(x['vida'], 1)}" for x in cen)
    c("Vida relativa de capacitores/ventiladores", vida_txt, "referência 35 °C = ×1,0 (½ a cada +10 K)", "INFO",
      "Arrhenius – ordem de grandeza; MTBF do fabricante vale na faixa declarada")
    out["cenarios"] = cen

    # ---------------------------------------------------------------- 2. poeira, ar e umidade
    po = POEIRA.get(getattr(ped, "poeira", "industrial") or "industrial", POEIRA["industrial"])
    exa = getattr(ped, "exaustao", "frente_tras")
    nivel = po["nivel"]
    if nivel == "REPROVADO" and sala == "climatizada" and getattr(ped, "sala_fechada", True):
        nivel = "ATENÇÃO"                       # sala climatizada fechada resolve – fica como requisito
    gp = (res.get("catalogo") or {}).get("grau_poluicao")
    lim_po = (f"fabricante: grau de poluição {gp} (IEC 60664 / GB 14048.1)" + (" – só pó NÃO condutivo" if gp and int(gp) <= 2 else "")
              if gp else "módulos com ventilação forçada aspiram o ar da sala")
    cf_ = res.get("catalogo") or {}
    if cf_.get("pcb_protegida") and getattr(ped, "poeira", "") in ("pesada", "condutiva"):
        lim_po += f"; fabricante: {cf_['pcb_protegida']}"
    c("Poeira no ambiente", po["nome"], lim_po, nivel, "Manuais (filtro de ar sujo → sobretemperatura) / boa prática")
    req.append(po["req"])
    if cf_.get("armazenamento"):
        req.append(f"Armazenamento antes da instalação: {cf_['armazenamento']}.")
    else:
        req.append("Armazenamento antes da instalação: módulos em local seco, embalagem lacrada; parado por meses, pedir ao fabricante "
                   "o procedimento de energização (reforma dos capacitores eletrolíticos).")
    if getattr(ped, "umidade_condensacao", False):
        c("Umidade / condensação", "risco de condensação (parada, sala fria, área úmida)", "sem condensação (IEC 61439 / fabricante)",
          "ATENÇÃO", "Manual do fabricante – umidade relativa máx. 95 % sem condensação")
        req.append("Resistência de aquecimento + higrostato no painel; manter a alimentação auxiliar ligada com o filtro parado.")
    if exa == "frente_tras":
        from .instalacao_local import texto_afastamentos
        req.append("Ar frente → trás – afastamentos: " + texto_afastamentos() + "; não bloquear as portas perfuradas; o ar quente "
                   "de trás não pode voltar para a frente (curto-circuito de ar).")

    # ---------------------------------------------------------------- 3. grau de carga
    It = float(esc["I_total"])
    # v1.54.0 (banca M – grau de carga): a corrente REAL de operação é a maior entre a mínima para a meta, a compensação total
    # prevista (taxa de compensação 100 %, padrão de fábrica) e a necessária no estudo ATP – é ela que aquece e envelhece
    _pv = (nec.get("previsto") or {})
    _atp = float(((res.get("estudo_hf") or {}).get("sugestao") or {}).get("I") or 0)
    _cand = [(I_req, "mínima para a meta"), (float(_pv.get("I_comp_100") or 0), "compensação de todas as ordens (Ih total)"),
             (_atp, "estudo ATP")]
    I_op, I_op_txt = max(_cand, key=lambda x: x[0])
    n_lig = int(esc.get("n_ligados") or n)
    It_lig = It * n_lig / n if n else It
    gc = I_op / It_lig * 100 if It_lig else 0
    gc1 = I_op / (It_lig * (n_lig - 1) / n_lig) * 100 if n_lig > 1 else None
    out["grau_carga_pct"] = gc
    out["grau_carga_base"] = dict(I=I_op, base=I_op_txt, n_ligados=n_lig, falha_1_pct=gc1)
    lim = "50–90 % (PREMISSA Electric: vida longa sem capital parado)"
    _v = (f"{gc:.0f} % ({I_op:.0f} A – {I_op_txt} – de {It_lig:.0f} A ligados)"
          + (f"; com 1 módulo em falha {gc1:.0f} %" if gc1 else ""))
    if gc < 50:
        c("Grau de carga previsto", _v, lim, "ATENÇÃO",
          "Equipamento folgado: confirmar a carga por MEDIÇÃO (P95 de 7 dias) antes de comprar – capital parado")
    elif gc > 90:
        c("Grau de carga previsto", _v, lim, "ATENÇÃO",
          "Sem folga: picos e dias quentes saturam o filtro (prioridade do fabricante decide o que fica sem compensar)")
    else:
        c("Grau de carga previsto", _v, lim, "OK", "Dimensionamento")
    if ped.modo_carga == "estimativa":
        req.append("Carga por ESTIMATIVA: antes da compra, medir 7 dias (PRODIST M8, intervalos de 10 min, espectro até a 50ª) e "
                   "redimensionar pelo P95; usar o P99 só para conferir a saturação.")

    # ---------------------------------------------------------------- 4. chaveamento em alta frequência
    m = esc["modulo"]
    fsw = m.get("freq_chaveamento_khz") or (res.get("catalogo") or {}).get("freq_chaveamento_khz")
    c("Frequência de chaveamento", (f"{fsw} kHz" + (" (SiC: menor perda por comutação permite chavear alto; filtro de saída menor e ondulação mais longe das harmônicas)"
                                if float(fsw) >= 30 else "")) if fsw
      else "não declarada no catálogo",
      "ripple filtrado pelo LCL do módulo; nada capacitivo sem reator na barra", "INFO" if fsw else "ATENÇÃO",
      "Pedir ao fabricante: fsw, ripple residual (% de In) e emissão conduzida (IEC 61000-6-4)")
    req.append("Chaveamento em kHz: na mesma barra, banco de capacitores só DESSINTONIZADO; filtros EMC/capacitores de entrada de "
               "inversores próximos absorvem ripple – manter o AHF/SVG em barra própria ou com cabo ≥ 10 m até eles; cabos de potência "
               "blindados/curtos, aterramento em malha (equipotencial), cabos dos TC e RS485 separados da potência.")

    # ---------------------------------------------------------------- 4b. rede distorcida e bancos existentes × recursos do fabricante
    from . import ativo as A
    cf_ = res.get("catalogo") or {}
    thv = A.thdv(cg["harm"], rd["X_ohm"], ped.freq_hz, ped.tensao_v)
    if cf_.get("thdv_max_rede_pct"):
        lim_v = float(cf_["thdv_max_rede_pct"])
        c("THDv da rede (antes do filtro)", f"≈ {_d(thv)} % (estimado pela carga)", f"≤ {lim_v:g} % para operação normal (fabricante)",
          "OK" if thv <= lim_v else "ATENÇÃO", "Catálogo do fabricante – acima disso, solução especial")
    if cf_.get("supressao_ressonancia"):
        for cc in res.get("conferencias") or []:
            if cc["item"].startswith("Banco de capacitores existente") and cc["resultado"] == "REPROVADO":
                cc["resultado"] = "ATENÇÃO"
                cc["ref"] = (f"Fabricante declara supressão de ressonância ({cf_['supressao_ressonancia']}) – ainda assim o "
                             "recomendado é banco dessintonizado; configurar o modo e o TC conforme o manual no comissionamento")
        if any(not b.get("reator") for b in ped.bancos_existentes or []):
            req.append("Banco SEM reator na barra: só aceitável com o modo de supressão de ressonância do fabricante ativo e o TC "
                       "instalado como o manual pede para banco existente; preferir trocar por dessintonizado.")

    # ---------------------------------------------------------------- 5. notches de comutação (SCR) e interharmônicas
    nt = notch(ped, rd, cg, res.get("catalogo"))
    out["notch"] = nt
    if nt:
        if nt["profundidade_pct"] is None:
            c("Notches de comutação (conversores a tiristor)", f"{nt['cargas_kw']} kW a tiristor SEM reator de comutação informado",
              f"profundidade ≤ {nt['lim_prof_pct']:g} % (sistema {nt['sistema']})", "ATENÇÃO",
              "IEEE 519-1992 tab. 10.2 – notch profundo: o LCL do AHF/SVG vê dv/dt alto (sobrecorrente, desarme, aquecimento)")
        else:
            ok = nt["profundidade_pct"] <= nt["lim_prof_pct"]
            c("Notches de comutação na barra (rede)", f"≈ {nt['profundidade_pct']:.0f} % "
              f"(reator {nt['reator_pct']:g} %, {nt['cargas_kw']} kW)", f"≤ {nt['lim_prof_pct']:g} % (sistema {nt['sistema']}); "
              f"área ≤ {_mil(nt['lim_area_vus'])} V·µs", "OK" if ok else "ATENÇÃO",
              "IEEE 519-1992 tab. 10.2 (d = Xs / (Xs + Xc)) – qualidade da rede; o que decide o filtro é o limite do fabricante")
        # o que o FILTRO aceita: limite do fabricante; sem dado, 50 % (IEEE 519 sistema dedicado) como referência
        lim_f = nt.get("fab_prof_pct") or 50.0
        prof = nt["profundidade_pct"]
        if prof is None:
            nv, val = "ATENÇÃO", "não estimado (informe o reator de comutação)"
        elif prof <= lim_f:
            nv, val = "OK", f"≈ {prof:.0f} %"
        else:
            nv, val = ("REPROVADO" if nt.get("fab_prof_pct") else "ATENÇÃO"), f"≈ {prof:.0f} %"
        c("Notches × o que o filtro aceita", val,
          f"≤ {lim_f:g} %" + (f" e área ≤ {_mil(nt['fab_area_vus'])} V·µs (fabricante)" if nt.get("fab_area_vus")
                              else (" (fabricante)" if nt.get("fab_prof_pct") else " – fabricante não declara: referência IEEE 519 sistema dedicado")),
          nv, "Manual do fabricante – medir U fase-fase com amostragem > 10 kHz (profundidade E área)")
        req.append("Rede com conversores a tiristor: reator de comutação ≥ 3–5 % em cada conversor (reduz o notch); o AHF/SVG "
                   "ligado do lado da FONTE desses reatores; exigir do fabricante declaração de operação com notches "
                   f"(profundidade até {nt['lim_prof_pct']:g} %) e medir o notch (profundidade, área, THDv) antes do comissionamento.")
        if nt["inter"]:
            c("Interharmônicas (forno de indução)", "frequência do inversor do forno varia com a carga",
              "AHF em modo de banda larga (não só ordens inteiras)", "ATENÇÃO",
              "IEC 61000-4-7 (grupos/subgrupos) – AHF seletivo não compensa interharmônicas e pode amplificá-las")
            req.append("Forno de indução: medir interharmônicas (IEC 61000-4-7) e flicker (Pst/Plt); exigir do fabricante modo de "
                       "compensação de banda larga e resposta ≤ 1 ciclo; verificar ressonância com o banco do forno.")
    tr = m.get("tempo_resposta_ms") or (res.get("catalogo") or {}).get("tempo_resposta_ms")
    # v1.54.0 (banca M – tempo de resposta): requisito do cliente (TR/ET) × catálogo, sempre conferido
    import re as _re
    _rq = None
    for _k, _v in (getattr(ped, "requisitos_cliente", None) or {}).items():
        if "resposta" in str(_k).lower():
            _txt = " ".join(str(x) for x in (_v if isinstance(_v, (list, tuple)) else [_v]))
            _mm = _re.search(r"(\d+(?:[.,]\d+)?)\s*ms", _txt)
            if _mm:
                _rq = (float(_mm.group(1).replace(",", ".")), _txt)
                break
    if _rq:
        _ok = bool(tr) and float(tr) <= _rq[0]
        c("Tempo de resposta × requisito do cliente", f"catálogo: {tr} ms (definição do fabricante)" if tr else "não declarado no catálogo",
          f"≤ {_rq[0]:g} ms ({_rq[1]})", "OK" if _ok else "ATENÇÃO",
          "Catálogo do fabricante × TR do cliente – pedir ao fabricante o tempo de resposta e a definição usada (resposta instantânea × "
          "resposta total até o regime)")
    if getattr(ped, "carga_rapida", False) or (nt and nt.get("inter")):
        c("Carga com variação rápida (laminador, forno, solda)", f"resposta {tr} ms" if tr else "tempo de resposta não declarado",
          "≤ 1 ciclo (16,7 ms) para acompanhar a carga", "OK" if tr and float(tr) <= 16.7 else "ATENÇÃO",
          "Catálogo do fabricante")
    _semi = "dos semicondutores (SiC)/dissipador" if str(m.get("tecnologia") or "").upper() == "SIC" else "de IGBT/dissipador"
    req.append(f"Comissionamento: registrar a taxa de carga (%) e as temperaturas {_semi} na IHM/Modbus na 1ª semana – "
               "confirma o dimensionamento e mostra se a sala está quente.")
    out["perdas_sala_w"] = round(P_sala)
    return out


def atualizar(ped, res, pn):
    """Refaz a análise com as perdas reais do painel e troca as conferências de operação em res["conferencias"]."""
    antigas = (res.get("operacao") or {}).get("conferencias") or []
    ids = {id(c) for c in antigas}
    res["conferencias"] = [c for c in res["conferencias"] if id(c) not in ids]
    res["operacao"] = operacao(ped, res, pn)
    res["conferencias"].extend(res["operacao"]["conferencias"])
    return res["operacao"]


def secao_docx(d, ped, res, num, tab):
    """Seção do memorial: cenários de temperatura, ar-condicionado/ventilação e requisitos de instalação e operação."""
    op = res.get("operacao") or {}
    if not op.get("requisitos"):
        return
    sala = getattr(ped, "sala", "climatizada")
    d.add_heading(f"{num}. Instalação e operação (temperatura, sala, poeira, rede)", 1)
    d.add_paragraph(
        f"Sala {'CLIMATIZADA' if sala == 'climatizada' else 'VENTILADA'}; temperatura de projeto do ar na entrada dos módulos "
        f"{ped.amb_c:g} °C; ar externo até {getattr(ped, 'temp_externa_max_c', 38):g} °C; poeira: "
        f"{POEIRA.get(getattr(ped, 'poeira', 'industrial'), POEIRA['industrial'])['nome']}. O filtro ativo é eletrônica de potência: "
        "acima da temperatura do fabricante ele limita a corrente ou desarma por sobretemperatura dos semicondutores, e a vida dos capacitores "
        "e ventiladores cai pela metade a cada +10 K (ordem de grandeza).")
    linhas = []
    for x in op.get("cenarios") or []:
        disp = "sem garantia do fabricante" if x["I_disp"] is None else f"{x['I_disp']:.0f} A (fator {_d(x['fator'], 2)})"
        linhas.append((x["cenario"], f"{x['T_c']:g} °C", disp, f"×{_d(x['vida'], 1)}"))
    if linhas:
        tab(linhas, ["Cenário", "Ar na entrada", "Corrente disponível", "Vida relativa (40 °C = ×1)"])
    a = op.get("ar_condicionado")
    if a:
        d.add_paragraph(f"Ar-condicionado da sala: {_d(a['kw'], 1)} kW = {_d(a['tr'], 1)} TR ≈ {_mil(a['btuh'])} BTU/h – {a['unidades']} "
                        f"(base: {a['base']}).")
    v = op.get("ventilacao_sala")
    if v:
        d.add_paragraph(f"Ventilação da sala: {_mil(v['m3h'])} m³/h de ar filtrado (ΔT {v['dT_k']:.0f} K).")
    _gb = op.get("grau_carga_base") or {}
    d.add_paragraph(f"Grau de carga previsto: {op.get('grau_carga_pct', 0):.0f} % da corrente dos módulos ligados (faixa saudável 50–90 %)"
                    + (f" – base: {_gb['I']:.0f} A ({_gb['base']})" if _gb.get("I") else "") + ".")   # v1.54.0 (banca M)
    d.add_paragraph("Requisitos de instalação e operação:")
    for r in op["requisitos"]:
        d.add_paragraph(r, style="List Bullet")
