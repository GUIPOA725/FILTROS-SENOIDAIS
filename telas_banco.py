"""Tela de BANCO DESSINTONIZADO e FILTRO SINTONIZADO (v1.14.0) – mesmo caminho do filtro senoidal:
cola o e-mail, solta os anexos (pedido, unifilar, placa do trafo, relatório de QEE, exportações de medição Dranview/Fluke/CSV),
a IA lê, a plataforma decide pelo critério Electric e o engenheiro confere e gera o projeto completo."""
import datetime as dt
import os
import tempfile

import pandas as pd
import streamlit as st

from fsen import banco as B
from fsen.doc_banco import titulo_tipo, codigo


def _harm_editor(chave, padrao, rotulo, unidade):
    df = pd.DataFrame([dict(h=int(h), valor=float(v)) for h, v in sorted(padrao.items())] or [dict(h=5, valor=0.0)])
    ed = st.data_editor(df, key=chave, num_rows="dynamic", width="stretch",
                        column_config={"h": st.column_config.NumberColumn("Harmônica", min_value=2, max_value=50, step=1),
                                       "valor": st.column_config.NumberColumn(f"{rotulo} ({unidade})", min_value=0.0, format="%.2f")})
    return {int(r["h"]): float(r["valor"]) for _, r in ed.dropna().iterrows() if r["valor"] > 0}


def _plataforma_estudos():
    """Medição do GeradorQEE e estudo do GeradorProtecao (Plataforma de Estudos) – cada um opcional e independente."""
    from fsen import integracao as IN
    from seletor import seletor_pasta
    out = {}
    with st.expander("Medição (QEE) e estudo de proteção da Plataforma de Estudos – opcional, cada um sozinho ou os dois",
                     expanded=bool(st.session_state.get("bc_usar_qee") or st.session_state.get("bc_usar_prot"))):
        c1, c2 = st.columns(2)
        if c1.checkbox("Usar medição do ícone QEE", key="bc_usar_qee"):
            pq = seletor_pasta("Pasta 'relatorios' do ponto medido", "bc_qee", "", container=c1,
                               ajuda="onde estão resumo - *.json, ficha - *.json e anexo - *.xlsx")
            if IN.e_pasta_qee(pq):
                out["qee"] = pq
                c1.success("Medição reconhecida.")
                out["no_ponto"] = c1.radio("A medição foi feita na barra onde o filtro será ligado?", ["Sim", "Não"],
                                           horizontal=True, key="bc_no_ponto") == "Sim"
            elif pq:
                c1.warning("Esta pasta não tem 'resumo - *.json' do gerador de QEE.")
        if c2.checkbox("Usar estudo de proteção / curto", key="bc_usar_prot"):
            pp = seletor_pasta("Pasta do estudo de proteção", "bc_prot", "", container=c2,
                               ajuda="pasta com o PDF do estudo (Estudo de Proteção / curto-circuito)")
            pdfs = IN.pdfs_protecao(pp)
            if pdfs:
                arq = c2.selectbox("Estudo", pdfs, format_func=os.path.basename, key="bc_prot_pdf")
                cache = st.session_state.get("_bc_rede")
                if not cache or cache[0] != arq:
                    with st.spinner("Lendo o estudo de proteção..."):
                        st.session_state["_bc_rede"] = cache = (arq, IN.ler_protecao(arq))
                rede = cache[1]
                bts = IN.barras_bt(rede)
                if bts:
                    out["rede"] = rede
                    txt = c2.text_input("Barra/equipamento onde o filtro será ligado (como no estudo)", key="bc_barra_txt",
                                        placeholder="ex.: QDF-03, TF-02, banco do QDF-03")
                    sug = IN.achar_barra(rede, txt) if txt else bts[0]
                    idx = bts.index(sug) if sug in bts else 0
                    out["barra"] = c2.selectbox("Barra do estudo (confira)", bts, index=idx, key=f"bc_barra_{sug}")
                    cen = IN.cenarios_barra(rede, out["barra"])
                    c2.caption(f"{rede.get('cliente', '')} – {len(rede['trafos'])} trafo(s), {len(cen)} cenário(s) de curto nesta barra: "
                               + "; ".join(f"{c['scc_mva']:.1f} MVA" for c in cen))
                else:
                    c2.warning("Não achei as tabelas de curto por barra neste PDF.")
            elif pp:
                c2.warning("Nenhum PDF de estudo de proteção nesta pasta.")
    return out


def _leitura(tipo, provedor, nome_ia):
    st.markdown("#### 1. Solicitação – cole o e-mail e solte os arquivos (igual ao filtro senoidal)")
    texto = st.text_area("E-mail / pedido do cliente", height=150, key="bc_email")
    arquivos = st.file_uploader("Anexos: pedido, unifilar, placa do trafo, fotos, relatório de QEE, medições (xlsx, csv, txt, pdf, docx, imagens)",
                                accept_multiple_files=True, key="bc_anexos",
                                help="Arquivos .zip são abertos; com vários relatórios de QEE ou transformadores, a plataforma "
                                     "pergunta qual usar antes de ler.")
    from telas_triagem import triagem
    tri = triagem(arquivos, "bc")                           # v1.43.0: abre .zip e pergunta relatório base / trafo
    integ = _plataforma_estudos()
    if st.button("🔎 Ler solicitação e medições", type="primary", key="bc_ler"):
        caminhos = list(tri["caminhos"])
        if not caminhos and not texto.strip() and not (integ.get("qee") or integ.get("rede")):
            st.error("Cole o e-mail, anexe arquivos ou escolha a medição (QEE) / o estudo de proteção antes de ler.")
            return
        from fsen import leitor_banco as LB
        from fsen import integracao as IN
        import time
        t0 = time.time()
        dados_ia = {}
        if caminhos or texto.strip():
            with st.spinner(f"Lendo e-mail e {len(caminhos)} anexo(s) com {nome_ia}..."):
                dados_ia = LB.ler((tri["nota"] + "\n\n" + texto) if tri["nota"] else texto, caminhos, provedor)
            if tri["trafo_kva"]:                           # escolhido na triagem: vale sobre a leitura
                dados_ia["trafo_kva"] = tri["trafo_kva"]
        evid, avisos_int = list(tri["resumo"]) + list(dados_ia.get("evidencias") or []), []
        dq = dp = None
        if integ.get("qee"):
            dq, ev = IN.ler_qee(integ["qee"])
            dq, ev2 = IN.ponto_de_ligacao(dq, integ.get("no_ponto", True))
            evid += ev + ev2
        if integ.get("rede"):
            dp, ev = IN.dados_de_protecao(integ["rede"], integ.get("barra"))
            evid += ev
        dados, origem, avisos_int = IN.mesclar(qee=dq, protecao=dp, ia=dados_ia)
        dados["evidencias"] = evid
        dados["_fonte"] = dados_ia.get("_fonte") or ("Plataforma de Estudos (" + ", ".join(
            x for x, y in (("QEE", dq), ("Proteção", dp)) if y) + ")")
        precisa, motivos = IN.necessidade(dados)
        _fg = st.session_state.get("bc_folga", {})
        dados.update({k: v for k, v in _fg.items() if v is not None})
        ped, just, lac = LB.decidir(dados)
        ped.acesso_painel = st.session_state.get("bc_acesso", "frontal/traseiro")
        _mc = str(dados.get("marca_componentes") or "").strip()      # v1.23.3: marca pedida no e-mail vai para o campo
        if _mc:
            from fsen import fabricantes as _FB2
            _ok = next((m for m in _FB2.marcas() if m.lower().split()[0] == _mc.lower().split()[0]), None)
            if _ok:
                st.session_state["bc_marca"] = _ok
                st.session_state["_marca_pend"] = _ok       # aplicado no seletor antes de ele ser desenhado (próxima rodada)
        ped.marca = st.session_state.get("bc_marca", "Padrão Electric")
        IN.aplicar_rede(ped, dados)
        ped.cenarios_rede = dados.get("_cenarios_rede") or []
        ped.origem_dados = {k: v for k, v in origem.items() if not k.startswith("_") and k not in ("evidencias", "lacunas")}
        ped.barra_ligacao = dados.get("_barra") or ""
        ped.leitura = dict(fonte=str(dados.get("_fonte") or ""), justificativa=list(just), lacunas=list(lac),
                           observacoes=str(dados.get("observacoes") or ""), evidencias=list(evid))   # v1.19.0: p/ o consolidado
        cen = IN.verificar_cenarios(ped, dados.get("_cenarios_rede")) if dados.get("_cenarios_rede") else []
        if ped.tipo == "dessintonizado" and ped.nr > 3 and any("3ª" in x for c in cen for x in c.get("avisos") or []):
            just.append("Em algum cenário do estudo de proteção a ressonância cai perto da 3ª harmônica: avaliar FD 14 % (Nr 2,67), "
                        "que sintoniza abaixo da 3ª – troque o fator de dessintonia abaixo e confira a tabela de cenários.")
        st.session_state["bc_integ"] = dict(precisa=precisa, motivos=motivos, avisos=avisos_int, cenarios=cen,
                                            origem=origem, barra=dados.get("_barra"))
        st.session_state["bc_dados"] = dados
        st.session_state["bc_ped"] = ped.__dict__.copy()
        st.session_state["bc_just"] = just
        st.session_state["bc_lac"] = lac
        st.session_state["bc_info"] = dict(fonte=dados.get("_fonte"), arquivos=[os.path.basename(c) for c in caminhos],
                                           hora=dt.datetime.now().strftime("%H:%M:%S"), seg=round(time.time() - t0, 1))
        st.session_state.pop("resultado_banco", None)
        for k in list(st.session_state):
            if k.startswith("bcf_"):
                del st.session_state[k]
        # v1.18.7 (teste de fogo): chaves novas a cada leitura – senão a tela continuava mostrando os valores antigos
        # (380 V, 25 + 50 + 50) e, ao mexer em qualquer campo, eles voltavam por cima da leitura
        st.session_state["bc_rev"] = st.session_state.get("bc_rev", 0) + 1
        st.rerun()


def tela_banco(tipo, pasta_saida, provedor=None, nome_ia="IA"):
    if not st.session_state.get("_bib_sidebar"):     # app.py antigo (sem a biblioteca na barra lateral)
        from fsen import biblioteca as _BIB
        _BIB.tela(st)
    with st.expander("Montante do banco – reativo medido ou com folga Electric", expanded=False):
        _modo = st.radio("Como dimensionar o montante (kvar)",
                         ["Reativo das medições (sem folga)", "Com folga Electric (crescimento + perdas do trafo + N-k)"],
                         key="bc_modo", horizontal=True,
                         help="A plataforma sempre calcula os dois e mostra o outro como referência na justificativa. "
                              "Vale para banco dessintonizado e filtro sintonizado.")
        _c1, _c2, _c3 = st.columns(3)
        st.session_state["bc_folga"] = dict(
            criterio_montante="folga" if _modo.startswith("Com folga") else "medido",
            crescimento_pct=_c1.number_input("Folga p/ crescimento (%)", 0.0, 100.0, 15.0, 5.0, key="bc_cresc"),
            n_reserva={"automático": None, "0": 0, "1": 1, "2": 2, "3": 3}[_c2.selectbox(
                "Estágios de reserva (N-k)", ["automático", "0", "1", "2", "3"], key="bc_nres",
                help="Perdendo k estágios o banco ainda entrega o necessário. Automático: 2 a partir de 250 kvar, senão 1.")],
            medido_bt=_c3.checkbox("Medição na BT (somar perdas reativas do trafo)", True, key="bc_mbt"))
        from fsen import fabricantes as _FB
        if st.session_state.get("_marca_pend"):
            st.session_state["bc_marca_s"] = st.session_state.pop("_marca_pend")
        st.session_state["bc_marca"] = st.selectbox(
            "Marca dos componentes", _FB.marcas(), key="bc_marca_s",
            help="Fabricante de capacitores, contatoras, fusíveis, controlador, botões e climatização (o reator é sempre Electric). "
                 "Os capacitores da marca entram no cálculo da sintonia e a contatora é conferida no estudo de transitórios.")
        st.session_state["bc_acesso"] = st.radio(
            "Acesso ao painel", ["frontal/traseiro", "frontal"], key="bc_acesso_r", horizontal=True,
            help="Frontal/traseiro: profundidade 800, capacitores na frente e reatores atrás (padrão AGCO/Panatlântica). "
                 "Frontal: profundidade 400, painel mais largo (tabela de dimensionais da IFG).")
    sint_menu = tipo == "sintonizado"
    st.title("Filtro harmônico sintonizado" if sint_menu else "Banco de capacitores dessintonizado")
    st.caption("Padrão de engenharia da Electric (planilhas ESTAGIO, cartas à Cootrans, ET para a montadora, propostas FHSBT/BCD) + "
               "física (espectro, ressonância, limites do capacitor) + reator por elementos finitos (mesmo motor do filtro senoidal).")
    _leitura(tipo, provedor, nome_ia)
    info = st.session_state.get("bc_info")
    base = B.PedidoBanco.from_dict(st.session_state["bc_ped"]) if st.session_state.get("bc_ped") else B.PedidoBanco(tipo=tipo)
    if info:
        (st.success if str(info["fonte"]).startswith("IA") else st.warning)(
            f"Leitura por **{info['fonte']}** às {info['hora']} ({info['seg']} s) – arquivos: {', '.join(info['arquivos']) or 'nenhum'}")
        if base.tipo != tipo:
            st.warning(f"Pela solicitação/medição o indicado é **{base.tipo}** – troque o 'Tipo de filtro' na barra lateral, "
                       "ou continue aqui para estudar como " + tipo + ".")
        with st.expander("Critério aplicado (por que este banco/filtro)", expanded=True):
            for x in st.session_state.get("bc_just", []):
                st.markdown(f"- {x}")
            obs = (st.session_state.get("bc_dados") or {}).get("observacoes")
            if obs:
                st.markdown("**Observações da leitura:** " + obs)
            ev = (st.session_state.get("bc_dados") or {}).get("evidencias") or []
            if ev:
                st.caption("De onde saíram os números: " + " | ".join(ev))
        ig = st.session_state.get("bc_integ")
        if ig:
            if not ig["precisa"]:
                st.success("**Pela medição não há necessidade de banco nem de filtro:** " + " ".join(ig["motivos"])
                           + " Se o cliente quer assim mesmo (expansão, nova carga), siga ajustando os dados abaixo.")
            elif ig["motivos"]:
                st.info("Necessidade: " + " ".join(ig["motivos"]))
            for a_ in ig["avisos"]:
                st.warning(a_)
            if ig["cenarios"]:
                st.markdown(f"**Ressonância em cada cenário do estudo de proteção – barra {ig.get('barra')}**")
                st.dataframe(pd.DataFrame([dict(Cenário=c["nome"], **{"Scc (MVA)": c.get("scc_mva"),
                                                                       "h ress. sem reator": c.get("hr_sem_reator"),
                                                                       "Avisos": "; ".join(c.get("avisos") or []) or "ok"})
                                           for c in ig["cenarios"]]), hide_index=True, width="stretch")
        for x in st.session_state.get("bc_lac", []):
            st.info(x)
    base.tipo = tipo
    sint = sint_menu
    st.markdown("#### 2. Dados – confira e ajuste")
    _R = st.session_state.get("bc_rev", 0)
    p = B.PedidoBanco(**{k: getattr(base, k) for k in B.PedidoBanco.__dataclass_fields__})
    p.marca = st.session_state.get("bc_marca", base.marca)     # v1.20.0: pode trocar a marca sem ler de novo
    c1, c2, c3, c4 = st.columns(4)
    p.cliente = c1.text_input("Cliente", base.cliente, key=f"bcf_cli_{_R}")
    p.projeto = c2.text_input("Projeto / local", base.projeto, key=f"bcf_proj_{_R}")
    p.tensao_v = c3.number_input("Tensão da rede (V)", 200.0, 1000.0, float(base.tensao_v), key=f"bcf_v_{_R}")
    p.freq_hz = c4.selectbox("Frequência (Hz)", [60.0, 50.0], index=0 if base.freq_hz == 60 else 1, key=f"bcf_f_{_R}")
    c1, c2, c3 = st.columns([2, 1, 1])
    est = c1.text_input("Estágios (kvar efetivos na rede, separados por +)", " + ".join(f"{x:g}" for x in base.estagios_kvar), key=f"bcf_est_{_R}")
    try:
        p.estagios_kvar = [float(x.replace(",", ".")) for x in est.replace(";", "+").split("+") if x.strip()]
    except ValueError:
        st.error("Estágios: números separados por + (ex.: 25 + 50 + 50)")
        return
    n_bancos = c2.number_input("Quantidade de bancos/filtros", 1, 100, 1, key=f"bcf_n_{_R}")
    p.amb_c = c3.number_input("Ambiente (°C)", 20.0, 55.0, float(base.amb_c), key=f"bcf_amb_{_R}",
                              help="Temperatura REAL da sala onde o painel fica (máxima medida). Define o limite do ar interno "
                                   "(ambiente + 10 K) e, com ele, o tamanho dos reatores e a ventilação.")
    if sint:
        c1, c2, c3, c4 = st.columns(4)
        ords = c1.text_input("Harmônica de cada ramo (na ordem dos estágios)", " + ".join(f"{h:g}" for h in base.ordens), key=f"bcf_ord_{_R}")
        try:
            p.ordens = [float(x.replace(",", ".")) for x in ords.replace(";", "+").split("+") if x.strip()]
        except ValueError:
            st.error("Harmônicas: ex. 5 + 5 + 7")
            return
        p.fator_sintonia = c2.number_input("Nr = fator × h", 0.85, 0.99, float(base.fator_sintonia), 0.01, key=f"bcf_fs_{_R}",
                                           help="Electric: Nr 4,4–4,8 na 5ª (fator 0,88–0,96).")
        _qa = c4.text_input("Amortecimento por ramo (q; 0 = sintonizado)", " + ".join(f"{q:g}" for q in (base.amort_q or [])) or "",
                            key=f"bcf_amq_{_R}",
                            help="v1.61.0 – passa-alta amortecido (IEEE 1531): resistor em paralelo com o reator, q = R/Xn. Ex. 5 ramos "
                                 "5+5+5+7+11 com a 11ª amortecida: 0 + 0 + 0 + 0 + 5. q 5–10 tira a antirressonância entre ramos; "
                                 "q menor amortece mais e perde mais (a plataforma mostra a potência do resistor).")
        try:
            p.amort_q = [float(x.replace(",", ".")) for x in _qa.replace(";", "+").split("+") if x.strip()]
        except ValueError:
            st.error("Amortecimento: ex. 0 + 0 + 0 + 0 + 5")
            return
        p.dhti_carga_pct = c3.number_input("DHTi drenada da rede (%)", 0.0, 400.0, float(base.dhti_carga_pct), key=f"bcf_dhti_{_R}")
        _cons = list(B.CONSTRUCOES_SINT)
        _i0 = next((i for i, k in enumerate(_cons) if (B.CONSTRUCOES_SINT[k][1], B.CONSTRUCOES_SINT[k][2]) ==
                    (bool(base.monofasico), getattr(base, "capacitor_dieletrico", "seco"))), 0)   # v1.61.0: 4 construções
        _c = st.selectbox("Construção do filtro sintonizado", _cons, index=_i0, key=f"bcf_cons_{_R}",
                          format_func=lambda k: B.CONSTRUCOES_SINT[k][0])
        p.monofasico, p.capacitor_dieletrico = B.CONSTRUCOES_SINT[_c][1], B.CONSTRUCOES_SINT[_c][2]
        if st.button("Gerar as opções de sintonizado (topologia × construção) para eu escolher", key=f"bcf_opc_{_R}"):
            from fsen import opcoes_sintonizado as OS          # v1.61.0
            _op = OS.gerar(p)
            st.dataframe(OS.tabela(_op), use_container_width=True, hide_index=True)
            st.caption(_op["recomendacao"])
    else:
        nrs = list(B.NR_DESSINT)
        p.nr = st.radio("Fator de dessintonia", nrs, index=nrs.index(base.nr) if base.nr in nrs else 0, horizontal=True, key=f"bcf_nr_{_R}",
                        format_func=lambda x: B.NR_DESSINT[x])
    _ent = ["baixo", "cima"]                                                    # v1.25.1 (REQ-PNL-025)
    p.entrada_cabos = st.radio("Entrada dos cabos do cliente no disjuntor geral", _ent,
                               index=_ent.index(getattr(base, "entrada_cabos", "baixo")) if getattr(base, "entrada_cabos", "baixo") in _ent else 0,
                               horizontal=True, key=f"bcf_ent_{_R}", format_func=lambda x: "Por baixo (flange na base)" if x == "baixo" else "Por cima (flange no teto)")
    with st.expander("Painel – projeto compacto (limites e padrão de montagem)", expanded=True):   # v1.37.0
        st.caption("O motor testa só gabinetes dentro destes limites, do menor para o maior, e entrega o primeiro que passa em "
                   "TODAS as verificações (temperatura, curto, distâncias, campo do reator, montagem) – numa rodada só. "
                   "Padrão AGCO Ibirubá 300 kvar: 1200 × 2000 × 800, corpo único, exaustores no teto, 2 fileiras de latas.")
        c1, c2, c3, c4 = st.columns(4)
        p.painel_larg_max_mm = float(c1.number_input(
            "Largura máxima (mm, 0 = livre)", 0, 3200, int(getattr(base, "painel_larg_max_mm", 0) or 0), 200, key=f"bcf_lmax_{_R}",
            help="Espaço disponível na sala/eletrocentro. 0 = sem limite (o motor procura o menor até 3200 mm)."))
        _alts = [2000, 2200]
        _a0 = int(getattr(base, "painel_alt_max_mm", 2200) or 2200)
        p.painel_alt_max_mm = float(c2.selectbox("Altura máxima (mm)", _alts, index=_alts.index(_a0) if _a0 in _alts else 1,
                                                 key=f"bcf_amax_{_R}",
                                                 help="Alturas de gabinete de mercado. 2000 = AGCO; 2200 = TECHNIP/mais espaço vertical."))
        p.painel_prof_max_mm = float(c3.number_input(
            "Profundidade máxima (mm)", 400, 800, int(getattr(base, "painel_prof_max_mm", 800) or 800), 100, key=f"bcf_pmax_{_R}",
            help="Frente/trás (reatores atrás da placa, capacitores na frente): máximo 800 mm, padrão da casa."))
        p.painel_corpo_unico = c4.checkbox("Aceita corpo único 1000/1200 mm (2 portas)", bool(getattr(base, "painel_corpo_unico", True)),
                                           key=f"bcf_cu_{_R}",
                                           help="Sim: um gabinete inteiro de até 1200 mm com 2 portas, como a AGCO 300 kvar. "
                                                "Não: só colunas de 600/800 mm, uma porta por coluna.")
        c1, c2, c3 = st.columns(3)
        _ex = ["teto", "porta"]
        p.exaustao = c1.radio("Exaustores", _ex, index=_ex.index(getattr(base, "exaustao", "teto")) if getattr(base, "exaustao", "teto") in _ex else 0,
                              horizontal=True, key=f"bcf_exa_{_R}",
                              format_func=lambda x: "No teto (AGCO)" if x == "teto" else "Na porta traseira",
                              help="No teto libera ~130 mm de altura atrás para os reatores; a conta térmica usa a mesma vazão de catálogo.")
        p.capacitores_fileiras_prof = int(c2.selectbox("Fileiras de latas na profundidade", [1, 2],
                                                       index=1 if int(getattr(base, "capacitores_fileiras_prof", 2) or 2) >= 2 else 0,
                                                       key=f"bcf_fil_{_R}",
                                                       help="AGCO: 2 fileiras de latas na frente da placa. Só é usado se couber até a porta."))
        p.capacitor_codigo = c3.text_input("Código da lata padrão (opcional)", getattr(base, "capacitor_codigo", "") or "",
                                           key=f"bcf_ccod_{_R}",
                                           help="Ex.: Epcos B32344E4152A080 (18 kvar 480 V, Ø85 × 273 mm, usada na AGCO). "
                                                "Precisa estar em dados/dimensoes_componentes.yaml; vazio = automático pela marca.")
        st.caption(f"Temperatura ambiente usada no projeto: **{p.amb_c:g} °C** (campo 'Ambiente' acima) – é o dado que mais pesa no "
                   "tamanho: o ar interno fica limitado a ambiente + 10 K e isso define o tamanho dos reatores e a ventilação. "
                   "Informe a temperatura REAL da sala (medida), não a de catálogo.")
    with st.expander("Reator e capacitores (padrão Electric – altere só se precisar)"):
        c1, c2, c3, c4, c5 = st.columns(5)
        p.k_corrente = c1.number_input("k = I_projeto / I60", 1.0, 3.0, float(base.k_()), 0.01, key=f"bcf_k_{_R}",
                                       help="Planilha ESTAGIO: 1,3 dessintonizado. Sintonizado: " + B.K_HIST_SINT)
        p.fq = c2.number_input("Fator de qualidade FQ", 20.0, 200.0, float(base.fq_()), key=f"bcf_fq_{_R}")
        p.tol_l_pct = c3.number_input("Tolerância de L (±%)", 1.0, 5.0, float(base.tol_l_pct), key=f"bcf_tl_{_R}")
        p.classe = c4.selectbox("Classe térmica", ["F", "H"], index=0 if base.classe == "F" else 1, key=f"bcf_cl_{_R}")
        p.condutor = c5.selectbox("Enrolamento", ["AL", "CU"], index=0 if base.condutor == "AL" else 1, key=f"bcf_cd_{_R}",
                                  format_func=lambda x: "Alumínio (padrão Electric)" if x == "AL" else "Cobre")
        st.caption("Capacitores: deixe em branco para a escolha automática (unidades usuais: 4×18 kvar/480 V, 4×20 kvar/600 V, "
                   "4×40 kvar/690 V…). Para fixar: 'n×kvar/V' por estágio, separados por ';' – ex.: 4x18/480; 2x18/480")
        capt = st.text_input("Capacitores por estágio (opcional)", "", key=f"bcf_caps_{_R}")
        caps = []
        for tok in [t.strip() for t in capt.split(";")]:
            try:
                n_, rest = tok.lower().replace("×", "x").split("x")
                u_, v_ = rest.split("/")
                caps.append([int(n_), float(u_.replace(",", ".")), int(float(v_))])
            except Exception:
                caps.append(None)
        p.caps = caps if any(caps) else []
    st.markdown("**Rede**")
    c0, c1, c2, c3 = st.columns(4)
    p.trafo_qtd = int(c0.number_input("Trafos em paralelo", 1, 10, int(base.trafo_n), key=f"bcf_tq_{_R}", help="Quantos transformadores IGUAIS alimentam a barra ao mesmo tempo. O ATP recebe um ramo por transformador. Se forem diferentes, use Estudo de rede (cada um com os seus dados)."))
    p.trafo_kva = p.trafo_qtd * c1.number_input("Potência de cada trafo (kVA)", 50.0, 20000.0, float(base.trafo_kva) / base.trafo_n, key=f"bcf_tr_{_R}")
    p.trafos_det = list(base.trafos_det or [])
    if p.trafos_dif:
        st.caption(f"Trafos diferentes em paralelo, da plataforma de proteção: {p.trafo_txt}. Se a potência total for mudada aqui, a lista deixa de valer.")
    p.trafo_z_pct = c2.number_input("Impedância do transformador (%)", 2.0, 15.0, float(base.trafo_z_pct), key=f"bcf_z_{_R}")
    p.scc_rede_mva = c3.number_input("Scc da rede em MT (MVA)", 10.0, 5000.0, float(base.scc_rede_mva), key=f"bcf_scc_{_R}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Distorção de tensão (% de Un)** – " + ("fundo da rede (Thévenin)" if sint else "de projeto nos terminais"))
        p.harm_tensao_pct = _harm_editor(f"bcf_hv{'s' if sint else ''}_{_R}", base.harm_tensao_pct or
                                         (B.HARM_PADRAO_SINT if sint else B.HARM_PADRAO), "Tensão", "%")
    with c2:
        st.markdown("**Corrente harmônica da carga (A)**" + (" – define a absorção e o DHTv" if sint else " – opcional"))
        p.harm_carga_a = _harm_editor(f"bcf_hi_{_R}", base.harm_carga_a or ({5: 50.0, 7: 30.0} if sint else {}), "Corrente", "A")
    st.divider()
    try:
        res = B.dimensionar(p)
    except Exception as e:
        st.error(f"Cálculo não concluído: {type(e).__name__}: {e}")
        return
    st.markdown(f"#### 3. Prévia – {titulo_tipo(p)} – {codigo(p)}")
    df = pd.DataFrame([{"Est.": i + 1, "Código": e["codigo"], "Capacitor": f"{e['cap'][0]}×{e['cap'][1]:g} kvar/{e['U_cap_nom']} V",
                        "kvar efetivo": round(e["Q_kvar"], 1), "Nr / FD %": f"{e['nr']:.2f} / {e['p_pct']:.2f}",
                        "L µH": round(e["L_uH"], 1), "I60 (ajuste) A": round(e["I60"], 1), "V ajuste/fase": round(e["V_ajuste_fase"], 1),
                        "I projeto A": round(e["requisitos"]["In"], 1), "V cap op. V": round(e["Uc1"])}
                       for i, e in enumerate(res["estagios"])])
    st.dataframe(df, hide_index=True, width="stretch")
    vr = res["varredura"]
    st.line_chart(pd.DataFrame({"h": vr["h"], "|Z| com banco (Ω)": vr["Z"], "|Z| rede (Ω)": vr["Zs"]}).set_index("h"))
    st.caption("Ressonância paralela: " + (", ".join(f"{x:.2f}ª ({x*p.freq_hz:.0f} Hz)" for x in vr["picos"]) or "nenhuma"))
    if res.get("thd"):
        st.info(f"DHTv na barra pela carga: sem filtro {res['thd']['sem']:.2f} % → com filtro {res['thd']['com']:.2f} %")
    for a in res["avisos"]:
        st.warning(a)
    verif = st.checkbox("Verificação independente + análise avançada dos reatores (NGSolve, ~2–3 min por reator)", True, key=f"bcf_verif_{_R}")
    if st.button("Gerar projeto completo (reatores, desenhos, CAD, memorial, planilhas ESTAGIO, especificações, ET painel, proposta)",
                 type="primary"):
        from fsen.pipeline_banco import processar_banco
        msgs = st.status("Processando...", expanded=True)
        r = processar_banco(p, pasta_saida, log=lambda m: msgs.write(m), verificar_ind=verif, n_bancos=int(n_bancos))
        msgs.update(label="Concluído", state="complete")
        st.session_state["resultado_banco"] = dict(pasta=r["pasta"], zip=r["zip"], figuras=r["figuras"],
                                                   consolidado=r["arquivos"].get("consolidado"))
    rb = st.session_state.get("resultado_banco")
    if rb and os.path.isdir(rb["pasta"]):
        st.success(f"Projeto gerado em {rb['pasta']}")
        import telas_atpdraw as _TD
        _TD.botao("banco", rb["pasta"])
        if rb.get("consolidado"):
            st.info(f"📘 **Relatório consolidado (tudo num PDF só para ler):** {rb['consolidado']}")
        for k, f in rb["figuras"].items():
            if os.path.exists(f):
                st.image(f)
        if rb.get("zip") and os.path.exists(rb["zip"]):
            with open(rb["zip"], "rb") as fh:
                st.download_button("Baixar tudo (.zip)", fh.read(), file_name=os.path.basename(rb["zip"]))
        with st.expander("✅ Aprovar o painel deste projeto (biblioteca de painéis aprovados)", expanded=False):
            st.caption("Depois de conferir as folhas do painel (05_Desenhos/4_Painel_3D), aprove: o arranjo vai para a biblioteca "
                       "e os próximos projetos partem dele em vez do zero. Correções suas entram como nova versão aprovada.")
            obs_ap = st.text_input("Observação da aprovação (o que ficou bom / o que corrigir)", key="bc_aprov_obs")
            if st.button("Aprovar painel", key="bc_aprov_btn"):
                try:
                    from fsen import biblioteca_paineis as _BPN
                    st.success(f"Painel aprovado e salvo na biblioteca: {_BPN.aprovar(rb['pasta'], obs_ap)}")
                except Exception as _ex:
                    st.error(f"Não aprovou: {type(_ex).__name__}: {_ex}")
        resumo = os.path.join(rb["pasta"], "RESUMO.md")
        if os.path.exists(resumo):
            st.markdown(open(resumo, encoding="utf-8").read())
