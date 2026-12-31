"""Tela de filtro ativo – AHF / SVG numa tela só (v1.38.0; v1.41.1 funções marcáveis)."""
import pandas as pd
import os

import streamlit as st

from fsen import ativo as A
from fsen import ativo_catalogo as AC

TIPOS_CARGA = {k: v["nome"] for k, v in A.ESPECTROS.items()}
H_PADRAO = [3, 5, 7, 11, 13, 17, 19, 23, 25]


def _catalogo():
    cat = AC.carregar()
    with st.expander(f"Catálogo de módulos ({len(cat)} fabricante(s)) – atualizável sem nova versão", expanded=False):
        st.caption(f"Arquivos lidos de: Drive `{AC.PASTA_DRIVE}` (revisão mais nova vale) e reserva do programa `{AC.PASTA_LOCAL}`. "
                   "Para incluir ou atualizar módulos, edite o YAML do fabricante no Drive (modelo: MODELO_novo_fabricante.yaml).")
        for fab, d in cat.items():
            (st.error if d.get("_erros") else st.success)(
                f"{fab} – revisão {d.get('revisao', '?')} ({d.get('_origem', '?')}) – {len(d.get('modulos') or [])} módulo(s) ativo(s)"
                + (" – PROBLEMAS: " + "; ".join(d["_erros"]) if d.get("_erros") else ""))
            if d.get("modulos"):
                st.dataframe(pd.DataFrame([dict(familia=m.get("familia"), modelo=m.get("modelo"), tensao_v=m.get("tensao_v"),
                                                 fios=m.get("fios"), corrente_a=m.get("corrente_a"), kvar=m.get("kvar"),
                                                 fonte=m.get("fonte")) for m in d["modulos"]]), hide_index=True)
    return cat


def _leitura(tipo, p, provedor, nome_ia):
    """v1.42.1: e-mail + arquivos de medição (Dranview, Fluke, CSV/XLSX, relatório de QEE, PDF) e medição/estudo da Plataforma
    de Estudos → preenche carga, harmônicas, desequilíbrio, rede e funções."""
    with st.expander("📎 Solicitação e medições – cole o e-mail e solte os arquivos (preenche os campos abaixo)",
                     expanded=not st.session_state.get(f"at_lido_{tipo}")):
        texto = st.text_area("E-mail / pedido do cliente", height=120, key=f"at_email_{tipo}",
                             help="Texto do pedido. O que o engenheiro escrever no início vale sobre os documentos.")
        arquivos = st.file_uploader("Arquivos: medição (xlsx, csv, txt), relatório de QEE, unifilar, placa do trafo, pedido (pdf, docx, imagens)",
                                    accept_multiple_files=True, key=f"at_anexos_{tipo}",
                                    help="Exportações do Dranview/Fluke/analisador: séries longas viram média, P95 e máximo por coluna. "
                                         "A leitura pega P, FP, corrente por ordem harmônica, correntes por fase/sequência negativa, neutro, "
                                         "trafo e banco existente. Arquivos .zip são abertos; com vários relatórios de QEE ou "
                                         "transformadores, a plataforma pergunta qual usar antes de ler.")
        from telas_triagem import triagem
        tri = triagem(arquivos, f"at_{tipo}")              # v1.43.0: abre .zip e pergunta relatório base / trafo
        try:
            from telas_banco import _plataforma_estudos
            integ = _plataforma_estudos()
        except Exception:
            integ = {}
        if st.button(f"🔎 Ler solicitação e medições ({nome_ia})", type="primary", key=f"at_ler_{tipo}",
                     help="Lê o e-mail, os arquivos e a medição/estudo escolhidos e preenche os campos. Confira tudo depois."):
            import os
            import tempfile
            from fsen import leitor_ativo as LA, integracao as IN
            caminhos = list(tri["caminhos"])
            if not caminhos and not texto.strip() and not (integ.get("qee") or integ.get("rede")):
                st.error("Cole o e-mail, solte os arquivos ou escolha a medição (QEE) / o estudo de proteção antes de ler.")
                return
            dados_ia, evid, dq, dp = {}, [], None, None
            if caminhos or texto.strip():
                with st.spinner(f"Lendo o e-mail e {len(caminhos)} arquivo(s) com {nome_ia}..."):
                    dados_ia = LA.ler((tri["nota"] + "\n\n" + texto) if tri["nota"] else texto, caminhos, provedor)
                if tri["trafo_kva"]:                       # escolhido na triagem: vale sobre a leitura
                    dados_ia["trafo_kva"] = tri["trafo_kva"]
                evid += list(tri["resumo"]) + list(dados_ia.get("evidencias") or [])
            if integ.get("qee"):
                dq, ev = IN.ler_qee(integ["qee"])
                dq, ev2 = IN.ponto_de_ligacao(dq, integ.get("no_ponto", True))
                evid += ev + ev2
            if integ.get("rede"):
                dp, ev = IN.dados_de_protecao(integ["rede"], integ.get("barra"))
                evid += ev
            dados, origem, avisos = IN.mesclar(qee=dq, protecao=dp, ia=dados_ia)
            dados["lacunas"] = list(dados_ia.get("lacunas") or []) + list(avisos or [])
            dados["_fonte"] = dados_ia.get("_fonte") or "Plataforma de Estudos"
            just, lac, _ = LA.aplicar(p, dados)
            p.origem_dados = {k: str(v) for k, v in (origem or {}).items() if not str(k).startswith("_") and k not in ("evidencias", "lacunas")}
            # os campos da tela guardam o valor antigo na sessão: apaga para que mostrem o que foi lido
            manter = {f"at_email_{tipo}", f"at_anexos_{tipo}", f"at_ped_{tipo}", f"at_ler_{tipo}"}
            for k in [k for k in st.session_state if str(k).startswith("at_") and str(k).endswith(f"_{tipo}") and k not in manter]:
                del st.session_state[k]
            st.session_state[f"at_ped_{tipo}"] = p
            st.session_state[f"at_lido_{tipo}"] = dict(fonte=dados["_fonte"], just=just, lac=lac, evid=evid[:30], obs=str(dados_ia.get("observacoes") or ""))
            st.rerun()
        lido = st.session_state.get(f"at_lido_{tipo}")
        if lido:
            st.success(f"Lido por {lido['fonte']} – confira os campos abaixo e clique Dimensionar.")
            for x in lido["just"]:
                st.markdown("- " + x)
            if lido.get("obs"):
                st.info("Observações da leitura: " + lido["obs"])
            for x in lido["lac"]:
                st.warning(x)
            if lido["evid"]:
                st.caption("Origem dos números: " + " · ".join(lido["evid"]))


def tela_ativo(tipo, pasta_saida, provedor=None, nome_ia="IA"):
    st.title("Filtro ativo – AHF / SVG")
    st.caption("Escolha dos módulos do fabricante, conferência pelas normas (IEEE 519, IEC 61000-3-6, PRODIST M8), painel (arranjo, "
               "proteção, térmica), desenhos (painel e unifilar), ET da montadora, consulta ao fabricante e proposta.")
    cat = _catalogo()
    if not cat:
        st.error("Nenhum catálogo de fabricante encontrado.")
        return
    base_k, ger_k = tipo, int(st.session_state.get("at_geracao", 0))
    tipo = base_k if not ger_k else f"{base_k}g{ger_k}"       # chaves dos campos: geração nova a cada projeto aberto (o navegador não reaproveita o valor antigo)
    p = st.session_state.get(f"at_ped_{tipo}") or A.PedidoAtivo(tipo="ahf")
    with st.expander("📂 Abrir um projeto já feito (pasta com pedido_ativo.json)"):
        cam = st.text_input("Pasta do projeto ou caminho do pedido_ativo.json", key=f"abrir_at_cam_{tipo}",
                            help="Cole o caminho da pasta de um projeto de filtro ativo já gerado. Os campos da tela passam a mostrar o pedido salvo; confira, altere o que quiser e clique Dimensionar.")
        if st.button("Abrir projeto", key=f"abrir_at_btn_{tipo}"):
            import json
            arq = cam.strip().strip('"')
            arq = os.path.join(arq, "pedido_ativo.json") if os.path.isdir(arq) else arq
            if not os.path.isfile(arq):
                st.error(f"Não encontrei o pedido em {arq}")
            else:
                try:
                    p = A.PedidoAtivo.from_dict(json.load(open(arq, encoding="utf-8")))
                except Exception as e:
                    st.error(f"Não consegui ler o pedido: {type(e).__name__}: {e}")
                else:
                    # os campos da tela guardam o valor antigo (na sessão e no navegador): geração nova de chaves para mostrarem o pedido aberto
                    novo = f"{base_k}g{ger_k + 1}"
                    st.session_state["at_geracao"] = ger_k + 1
                    st.session_state[f"at_ped_{novo}"] = p
                    st.session_state[f"abrir_at_ok_{novo}"] = arq
                    st.rerun()
        if st.session_state.get(f"abrir_at_ok_{tipo}"):
            st.success("Pedido aberto de " + st.session_state[f"abrir_at_ok_{tipo}"] + " – confira os campos abaixo e clique Dimensionar.")
    _leitura(tipo, p, provedor, nome_ia)

    st.subheader("Funções do equipamento")
    st.caption("Os fabricantes fazem tudo no mesmo módulo: marque o que ele deve compensar. A corrente necessária é "
               "√(Ih² + Iq² + Id²) × margem. Com harmônicas usa módulos AHF; só reativo/desequilíbrio usa SVG.")
    c1, c2, c3 = st.columns(3)
    f_h = c1.checkbox("Harmônicas", p.tipo == "ahf", key=f"at_fh_{tipo}", help="Cancela as correntes harmônicas da carga (TDD pela IEEE 519 ou alvo do cliente). Usa módulos AHF.")
    p.corrigir_fp = c2.checkbox("Fator de potência (reativo)", bool(p.corrigir_fp), key=f"at_cfp_{tipo}", help="Gera o reativo para chegar ao FP alvo, de forma contínua (sem degraus).")
    p.compensar_deseq = c3.checkbox("Desequilíbrio entre fases", bool(p.compensar_deseq), key=f"at_cdeseq_{tipo}", help="Compensa a corrente de sequência negativa (e de neutro em 3P4W) – informe a corrente em '2. Carga' ou '3. Objetivo'.")
    if not (f_h or p.corrigir_fp or p.compensar_deseq):
        st.error("Marque pelo menos uma função.")
        return
    p.tipo = "ahf" if f_h else "svg"
    p.parte = ""
    st.info(("**AHF**" if f_h else "**SVG**") + f" – compensa {A._e(A.funcoes(p))}.")
    n_f = sum((f_h, p.corrigir_fp, p.compensar_deseq))
    if n_f >= 2:                                    # v1.42.0: composição dos módulos e prioridade de limitação
        c1, c2, c3 = st.columns(3)
        _cps = ["auto", "ahf", "ahf_svg"] if f_h else ["auto"]
        p.composicao = c1.selectbox("Composição dos módulos", _cps, index=_cps.index(p.composicao) if p.composicao in _cps else 0,
                                    key=f"at_comp_sel_{tipo}", disabled=not f_h,
                                    format_func=lambda v: {"auto": "Automática (a plataforma compara e escolhe)",
                                                           "ahf": "Tudo no mesmo módulo AHF",
                                                           "ahf_svg": "AHF (harmônicas) + SVG (reativo/desequilíbrio)"}[v],
                                    help="Tudo no AHF: um tipo de módulo, a capacidade se divide sozinha entre as funções (prioridade abaixo). "
                                         "AHF + SVG: o AHF só filtra harmônicas e o SVG (mais barato por ampère) faz o reativo e o "
                                         "desequilíbrio – compensa quando o reativo é grande. Automática compara as duas e só escolhe "
                                         "AHF + SVG se economizar ≥ 10 %. CoePower e Sinexcel têm SVG; os demais, só AHF.")
        _prs = ["auto", "harmonicas", "reativo", "desequilibrio", "nenhuma"]
        p.prioridade = c2.selectbox("Prioridade quando faltar capacidade", _prs, index=_prs.index(p.prioridade) if p.prioridade in _prs else 0,
                                    key=f"at_prio_{tipo}",
                                    format_func=lambda v: "Automática (recomendada)" if v == "auto" else A.PRIORIDADES[v],
                                    help="O módulo tem um limite de corrente RMS. Se a carga passar do previsto, a prioridade diz qual função "
                                         "ele mantém: CoePower 'Limiting priority setting' (manual AHF pág 66-67/78); Sinexcel 'Operation "
                                         "mode' H+Q+B, Q+H… (manual P5 pág 30). Recomendada: harmônicas primeiro (FP é faturado pela "
                                         "média horária; harmônica desarma na hora).")
        p.custo_svg_rel = c3.number_input("Custo do SVG por ampère (× AHF)", 0.2, 1.5, float(p.custo_svg_rel), 0.05,
                                          key=f"at_csvg_{tipo}", disabled=not f_h,
                                          help="Só usado se o catálogo não tiver preço dos módulos. 0,6 = o ampère de SVG custa 60 % do "
                                               "ampère de AHF (referência de mercado – ajuste com a última cotação).")

    st.subheader("1. Cliente e rede")
    c1, c2, c3, c4 = st.columns(4)
    p.cliente = c1.text_input("Cliente", p.cliente, key=f"at_cli_{tipo}", help="Nome do cliente (a pasta do projeto usa no máximo 40 caracteres).")
    p.projeto = c2.text_input("Projeto / local", p.projeto, key=f"at_proj_{tipo}", help="Local ou barra de instalação (ex.: QGBT T1 – laminador).")
    fabs = sorted(cat, key=lambda f: (f != A.FABRICANTE_PADRAO, f not in A.FABRICANTES_PRINCIPAIS, f))
    if p.fabricante not in cat:
        p.fabricante = fabs[0]
    p.fabricante = c3.selectbox("Fabricante dos módulos", fabs, index=fabs.index(p.fabricante), key=f"at_fab_{tipo}", format_func=lambda f: f + (" (padrão)" if f == A.FABRICANTE_PADRAO else " (principal)" if f in A.FABRICANTES_PRINCIPAIS else ""), help="CoePower (padrão) e Sinexcel são as duas opções principais da Electric em baixa tensão; os demais fabricantes do catálogo (pasta CATALOGO_ATIVOS no Drive) aparecem na comparação.")
    _mts = ["rack", "armario", "parede"]
    p.montagem = c4.selectbox("Montagem", _mts, index=_mts.index(p.montagem) if p.montagem in _mts else 0, key=f"at_mont_{tipo}", format_func=lambda v: {"rack": "rack (módulos em painel Electric)", "armario": "armário completo do fabricante", "parede": "módulos de parede"}[v], help="rack = módulos em painel montado pela Electric; armário = gabinete pronto do fabricante; parede = módulos avulsos na parede. Se o módulo não tiver a montagem pedida, usa a próxima que o fabricante oferece.")
    _tecs = ["auto", "SiC", "IGBT"]                  # v1.51.0 (REQ-ATV-028): SiC padrão, IGBT 2ª opção
    _tv = str(getattr(p, "tecnologia", "auto") or "auto")
    _fmt_tec = {"auto": "automático (SiC – padrão)", "SiC": "SiC MOSFET", "IGBT": "IGBT (2ª opção)"}
    p.tecnologia = st.radio("Tecnologia dos módulos", _tecs, index=_tecs.index(_tv) if _tv in _tecs else 0, horizontal=True, key=f"at_tec_{tipo}", format_func=lambda v: _fmt_tec[v], help="SiC: rendimento 98,5–99 %, operação até 55 °C, TC só no módulo mestre (CAN), módulo de 104,5 mm de altura e 28 kg. IGBT: linha antiga (97 %, até 50 °C). Se o fabricante não tiver a tecnologia pedida, usa a outra e avisa.")
    p.destino_entrega = st.text_input("Local de entrega dos módulos (cidade / obra)", getattr(p, "destino_entrega", "") or "", key=f"at_dest_{tipo}", help="v1.49.9: vai no pedido de cotação ao fabricante (destino final do frete). Ex.: Porto Alegre – RS, Brasil (Fraport). Em branco = 'a informar'.")
    c1, c2, c3, c4 = st.columns(4)
    p.tensao_v = c1.number_input("Tensão de linha (V)", 200.0, 1000.0, float(p.tensao_v), key=f"at_v_{tipo}", help="Tensão nominal da barra onde o equipamento será ligado.")
    p.freq_hz = c2.selectbox("Frequência (Hz)", [60.0, 50.0], index=0 if p.freq_hz == 60 else 1, key=f"at_f_{tipo}", help="Frequência da rede.")
    p.fios = c3.selectbox("Ligação", ["3P3W", "3P4W"], index=0 if p.fios == "3P3W" else 1, key=f"at_fios_{tipo}", help="3P3W = 3 fios sem neutro; 3P4W = com neutro (o AHF compensa a corrente de neutro, até 3× a de fase).")
    p.amb_c = c4.number_input("Ar na entrada dos módulos (°C)", 0.0, 60.0, float(p.amb_c), key=f"at_amb_{tipo}", help="Temperatura de PROJETO do ar que entra nos módulos: sala climatizada = setpoint (ex.: 25–30 °C); sala ventilada = ar externo máximo + 3 K ou mais. Acima da faixa do fabricante aplica o derating do catálogo (CoePower: 100 % só até 40 °C, sem regra acima).")
    c0, c1, c2, c3, c4 = st.columns([1, 1, 1, 1.3, 1])
    p.trafo_qtd = int(c0.number_input("Trafos em paralelo", 1, 10, int(p.trafo_n), key=f"at_tqtd_{tipo}", help="Quantos transformadores IGUAIS alimentam a barra ao mesmo tempo. O ATP recebe um ramo por transformador. Se forem diferentes, use Estudo de rede (cada um com os seus dados)."))
    _tun = c1.number_input("Potência de cada trafo (kVA)", 10.0, 50000.0, float(p.trafo_kva) / p.trafo_n, key=f"at_tkva_{tipo}", help="Potência do transformador que alimenta a barra – define o curto-circuito e a relação Isc/IL da IEEE 519.")
    p.trafo_kva = _tun * p.trafo_qtd
    if p.trafos_dif:
        st.caption(f"Trafos diferentes em paralelo, da plataforma de proteção: {p.trafo_txt}. O ATP recebe um ramo por transformador, com a potência e a impedância de cada um; se a potência total for mudada aqui, a lista deixa de valer.")
    p.trafo_z_pct = c2.number_input("Impedância do trafo (%)", 1.0, 20.0, float(p.trafo_z_pct), key=f"at_tz_{tipo}", help="Z% de placa do transformador.")
    p.scc_rede_mva = c3.number_input("Scc da rede a montante (MVA, 0 = infinita)", 0.0, 10000.0, float(p.scc_rede_mva), key=f"at_scc_{tipo}", help="Potência de curto-circuito da concessionária no primário do trafo.")
    p.altitude_m = c4.number_input("Altitude (m)", 0.0, 5000.0, float(p.altitude_m), key=f"at_alt_{tipo}", help="Acima do limite do fabricante (ex.: 2000 m) aplica o derating do catálogo.")

    st.subheader("2. Carga")
    p.modo_carga = st.radio("Dados da carga", ["medicao", "estimativa"], index=0 if p.modo_carga == "medicao" else 1, horizontal=True, key=f"at_modo_{tipo}", format_func=lambda m: "Medição (recomendado)" if m == "medicao" else "Estimativa pela lista de cargas", help="Medição: P, FP e espectro de corrente no ponto de instalação (pior caso P95). Estimativa: lista de cargas com espectros típicos – só para orçamento.")
    if p.modo_carga == "medicao":
        c1, c2, c3, c4 = st.columns(4)
        p.p_kw = c1.number_input("Potência ativa (kW)", 0.0, 100000.0, float(p.p_kw), key=f"at_p_{tipo}", help="Demanda ativa máxima medida (P95 de 10 min ou máximo de 15 min).")
        p.fp_atual = c2.number_input("FP de deslocamento atual", 0.10, 1.0, float(p.fp_atual), key=f"at_fp_{tipo}", help="cos φ da fundamental na mesma condição da potência.")
        p.i_neutro_a = c3.number_input("Corrente de neutro (A)", 0.0, 10000.0, float(p.i_neutro_a), key=f"at_in_{tipo}", help="Só para ligação 3P4W.")
        p.deseq_a = c4.number_input("Seq. negativa a compensar (A)", 0.0, 10000.0, float(p.deseq_a), key=f"at_deseq_{tipo}", help="Corrente de sequência negativa medida, se o objetivo incluir equilibrar as fases.")
        st.caption("Corrente harmônica medida por ordem (A, RMS por fase). Deixe 0 nas ordens não medidas.")
        df = pd.DataFrame({"ordem": sorted(set(H_PADRAO) | set(p.harm_a)), "A": [float(p.harm_a.get(h, 0)) for h in sorted(set(H_PADRAO) | set(p.harm_a))]})
        df = st.data_editor(df, num_rows="dynamic", hide_index=True, key=f"at_harm_{tipo}")
        p.harm_a = {int(r.ordem): float(r.A) for r in df.itertuples() if r.ordem and r.A}
    else:
        st.caption("Cargas da barra (kW de entrada de cada equipamento). fu = fator de utilização simultânea.")
        cg = p.cargas or [dict(tipo="vfd6_com_reator", kw=100.0, qtd=1, fu=0.8)]
        df = pd.DataFrame(cg)
        df = st.data_editor(df, num_rows="dynamic", hide_index=True, key=f"at_cargas_{tipo}",
                            column_config={"tipo": st.column_config.SelectboxColumn("tipo", options=list(TIPOS_CARGA))})
        p.cargas = [dict(tipo=r.tipo, kw=float(r.kw or 0), qtd=float(r.qtd or 1), fu=float(r.fu or 1)) for r in df.itertuples() if r.tipo]
        st.caption(" · ".join(f"{k} = {v}" for k, v in TIPOS_CARGA.items()))

    _conferencia_medicao(p, tipo, cat)
    _sistema_cliente(p, tipo)

    st.subheader("3. Objetivo")
    c1, c2, c3, c4 = st.columns(4)
    if p.compensar_deseq and p.modo_carga != "medicao":
        p.deseq_a = c1.number_input("Seq. negativa a compensar (A)", 0.0, 10000.0, float(p.deseq_a), key=f"at_deseq2_{tipo}", help="Corrente de sequência negativa estimada ou medida que o equipamento deve compensar.")
    p.fp_alvo = c2.number_input("FP alvo", 0.80, 1.0, float(p.fp_alvo), key=f"at_fpa_{tipo}", disabled=not p.corrigir_fp, help="Ex.: 0,98 (alvo comum) – a ANEEL exige no mínimo 0,92.")
    p.thdi_alvo_pct = c3.number_input("TDD alvo (%, 0 = IEEE 519)", 0.0, 50.0, float(p.thdi_alvo_pct), key=f"at_thd_{tipo}", help="0 = limite da IEEE 519-2014 pela relação Isc/IL; ou o valor pedido pelo cliente (ex.: 5 %).", disabled=p.tipo == "svg")
    p.margem = c4.number_input("Margem sobre a corrente", 1.0, 2.0, float(p.margem), 0.05, key=f"at_marg_{tipo}", help="Folga para picos, crescimento de carga e envelhecimento (padrão 1,20).")
    st.caption("Bancos de capacitores que continuam ligados na mesma barra (kvar e se têm reator). Banco SEM reator reprova.")
    dfb = st.data_editor(pd.DataFrame(p.bancos_existentes or [], columns=["kvar", "reator", "fd_pct"]), num_rows="dynamic", hide_index=True, key=f"at_bancos_{tipo}")
    p.bancos_existentes = [dict(kvar=float(r.kvar or 0), reator=bool(r.reator), fd_pct=r.fd_pct) for r in dfb.itertuples() if r.kvar]

    st.subheader("4. Painel")
    c1, c2, c3, c4 = st.columns(4)
    p.painel_alt_mm = float(c1.selectbox("Altura do painel (mm)", [2000, 2200, 1800], index=[2000, 2200, 1800].index(int(p.painel_alt_mm)) if int(p.painel_alt_mm) in (2000, 2200, 1800) else 0, key=f"at_palt_{tipo}", help="Altura sem a base de 100 mm. 2000 = padrão AGCO/IFG; 2200 cabe mais um módulo por coluna."))
    p.painel_prof_max_mm = float(c2.selectbox("Profundidade máxima (mm)", [800, 600, 1000], index=[800, 600, 1000].index(int(p.painel_prof_max_mm)) if int(p.painel_prof_max_mm) in (800, 600, 1000) else 0, key=f"at_pprof_{tipo}", help="Limite da sala. A escolha dos módulos prefere os que cabem nessa profundidade (módulo + 150 mm)."))
    p.exaustao = c3.selectbox("Ventilação", ["frente_tras", "teto"], index=0 if p.exaustao != "teto" else 1, key=f"at_pexa_{tipo}", format_func=lambda v: "Ar frente → trás (portas perfuradas)" if v == "frente_tras" else "Exaustores no teto", help="Frente → trás usa os ventiladores dos próprios módulos (padrão dos fabricantes, exige 600 mm livres atrás). Teto: exaustores com filtro – cabem menos módulos por coluna.")
    p.entrada_cabos = c4.selectbox("Entrada dos cabos", ["baixo", "cima"], index=0 if p.entrada_cabos != "cima" else 1, key=f"at_pent_{tipo}", help="Por onde chegam os cabos de alimentação até o disjuntor geral.")

    _tcs = ["auto", "rede", "carga"]
    p.tc_posicao = st.selectbox("Posição dos TC", _tcs, index=_tcs.index(getattr(p, "tc_posicao", "auto")) if getattr(p, "tc_posicao", "auto") in _tcs else 0,
                                key=f"at_tcpos_{tipo}", format_func=lambda v: {"auto": "automático (lado da rede)", "rede": "lado da rede – TC na entrada do trafo/QGBT",
                                                                              "carga": "lado da carga – TC depois do ponto de ligação do filtro"}[v],
                                help="Lado da rede: TC na entrada, filtro num disjuntor do mesmo barramento (retrofit comum). Com vários módulos a "
                                     "CoePower pede, nesse caso, um 2º jogo de TC (mesma relação) na saída do filtro, em oposição – a plataforma inclui. "
                                     "Lado da carga: o filtro fica ligado antes dos TC, que medem só as cargas.")

    st.markdown("**Montagem do painel rack** – deixe em *automático* para usar a recomendação da plataforma (aparece na prévia do "
                "painel, com o motivo); troque se quiser outra solução.")
    c1, c2, c3 = st.columns(3)
    _res = ["auto", 0, 1, 2]
    _rv = int(getattr(p, "modulos_reserva", -1))
    p.modulos_reserva = c1.selectbox("Módulos reserva (N+1)", [-1, 0, 1, 2], index=[-1, 0, 1, 2].index(_rv) if _rv in (-1, 0, 1, 2) else 0,
                                     key=f"at_res_{tipo}", format_func=lambda v: "automático (1 a partir de 3 módulos)" if v < 0 else f"{v}",
                                     help="Módulos a mais além dos necessários. Todos operam dividindo a corrente; se um parar, os outros "
                                          "cobrem a carga. Automático: 1 reserva a partir de 3 módulos.")
    c4, c5 = st.columns(2)
    p.n_modulos_total = int(c4.number_input("Total de módulos instalados", 0, 60, int(getattr(p, "n_modulos_total", 0) or 0), key=f"at_ntot_{tipo}",
                                            help="0 = a plataforma dimensiona. A escolha é sua: o estudo ATP mostra a sugestão da plataforma "
                                                 "(pior caso) e confere se a sua escolha atende, inclusive com 1 módulo em falha."))
    p.modulos_desligados = int(c5.number_input("Módulos desligados (reserva fria)", 0, 20, int(getattr(p, "modulos_desligados", 0) or 0),
                                               key=f"at_ndesl_{tipo}",
                                               help="Quantos ficam desligados, entrando só se outro falhar. 0 = todos ligados dividindo a "
                                                    "corrente. O estudo ATP simula só os ligados."))
    p.limite_corrente_pct = float(st.number_input("Limite de corrente do módulo – set point (%)", 0.0, 100.0,
                                                  float(getattr(p, "limite_corrente_pct", 0) or 0), 5.0, key=f"at_lim_{tipo}",
                                                  help="Parâmetro 'Current limit' do módulo (CoePower: tela de fábrica P4 / Modbus 51). "
                                                       "0 = 100 %. Reduz a corrente útil de cada módulo; o estudo ATP mostra a temperatura "
                                                       "do IGBT nesse ponto."))
    _ac = ["desconhecido", "6p", "6p_indutor", "afe"]
    p.acionamento_cargas = st.selectbox("Acionamento das cargas não lineares", _ac,
        index=_ac.index(getattr(p, "acionamento_cargas", "desconhecido")) if getattr(p, "acionamento_cargas", "desconhecido") in _ac else 0,
        key=f"at_acion_{tipo}", format_func=lambda v: {"desconhecido": "não confirmado (ponto de espera)", "6p": "6 pulsos sem indutor",
                                                      "6p_indutor": "6 pulsos com indutor CC / reator", "afe": "retificador ativo / baixa harmônica"}[v])
    # v1.49.7 (REQ-ATV-010): só a medição (cargas mistas, medição no secundário do trafo) → a carga do ATP é a corrente medida
    _mc = ["auto", "inversores", "medicao"]
    p.atp_modelo_carga = st.selectbox("Modelo da carga no estudo ATP", _mc,
        index=_mc.index(getattr(p, "atp_modelo_carga", "auto")) if getattr(p, "atp_modelo_carga", "auto") in _mc else 0,
        key=f"at_modcarga_{tipo}",
        format_func=lambda v: {"auto": "automático (medição se não houver inversores cadastrados)",
                               "inversores": "inversores (ponte de diodos com os dados do inversor)",
                               "medicao": "carga medida – cargas mistas (corrente harmônica medida, ex.: secundário do trafo)"}[v],
        help="Cargas mistas de várias potências sem dados de cada equipamento: a carga entra no ATP como a corrente harmônica MEDIDA "
             "por ordem (fonte de corrente – IEEE 519 / IEC TR 61000-3-6) + a fundamental R-L da potência e FP medidos. Os ângulos, se o "
             "analisador não registrou, viram PREMISSA (6 pulsos). Exige a medição usada no projeto com o espectro por ordem.")
    from fsen import atp_ativo as _HFm
    _mm = _HFm.modelo_carga(p, bool(getattr(p, "usar_medicao", True)))
    if p.atp_modelo_carga == "medicao" and not _mm["pode"]:
        st.warning("Carga medida pedida, mas falta a medição usada no projeto com potência e corrente harmônica por ordem – o ATP usa os inversores.")
    elif _mm["med"]:
        st.info(f"ATP com a carga MEDIDA: {_mm['P'] / 1e3:.0f} kW, FP {_mm['fp']:.2f}, THDi {_mm['thdi']:.1f} % "
                f"(h{min(_mm['fontes'])}–h{max(_mm['fontes'])}); ângulos {'medidos' if _mm['ang_med'] else 'PREMISSA 6 pulsos'}.")
    # v1.63.0: nível do modelo do FILTRO (o da carga é o de cima)
    _ma = ["referencia", "completo"]
    p.atp_modelo_ahf = st.selectbox("Modelo do filtro ativo no estudo ATP", _ma,
        index=_ma.index(getattr(p, "atp_modelo_ahf", "referencia")) if getattr(p, "atp_modelo_ahf", "referencia") in _ma else 0,
        key=f"at_modahf_{tipo}",
        format_func=lambda v: {"referencia": "referência calculada (padrão) – conversor ideal, para comparar alternativas",
                               "completo": "completo – conversor de 3 níveis, barramento CC e controle digital (3 fases 3 fios)"}[v],
        help="Completo: ponte com chaves, capacitor CC, filtro de saída e controle amostrado em MODELS (detecção por ordem, atraso, limites, "
             "tempo morto). Leva 3 a 6 min por caso. CoePower IGBT: filtro de saída (lado da rede), tensão CC e 5ª conferidos com a unidade real de 150 A; o resto é PREMISSA. Não usar para a emissão acima de 2 kHz.")
    if p.atp_modelo_ahf == "completo" and tipo == "svg":
        st.caption("SVG no modelo completo: conferido em simulação no caso CASAN (reativo fixo, automático e junto com harmônicas); sem validação de campo.")
    with st.expander("Rede e módulos no ATP/ATPDraw", expanded=False):
        c1, c2, c3 = st.columns(3)
        _tm, _tl, _pl = ["nativo", "rl"], ["Dyn", "YNd", "YNyn", "Dd"], ["auto", "separados", "equivalente"]
        _ix = lambda l, v: l.index(v) if v in l else 0
        p.atp_trafo_modelo = c1.selectbox("Transformador", _tm, index=_ix(_tm, p.atp_trafo_modelo), key=f"at_trm_{tipo}",
                                          format_func=lambda v: {"nativo": "componente pronto do ATP (saturável)", "rl": "só a dispersão (R-L)"}[v])
        p.atp_trafo_lig = c2.selectbox("Ligação do transformador", _tl, index=_ix(_tl, p.atp_trafo_lig), key=f"at_trl_{tipo}", disabled=p.atp_trafo_modelo == "rl",
                                       format_func=lambda v: {"Dyn": "Δ-Y aterrado (padrão)", "YNd": "Y-Δ", "YNyn": "Y-Y", "Dd": "Δ-Δ"}[v])
        p.atp_v_mt = c3.number_input("Tensão da média tensão (V)", 1000.0, 145000.0, float(p.atp_v_mt), 100.0, key=f"at_vmt_{tipo}")
        p.atp_trafo_io_pct = c1.number_input("Corrente a vazio (%) – 0 = premissa", 0.0, 10.0, float(p.atp_trafo_io_pct), 0.1, key=f"at_io_{tipo}")
        p.atp_trafo_po_w = c2.number_input("Perdas a vazio por trafo (W) – 0 = premissa", 0.0, 50000.0, float(p.atp_trafo_po_w), 50.0, key=f"at_trpo_{tipo}")
        p.atp_c_ab_nf = c3.number_input("Capacitância alta-baixa do trafo (nF)", 0.0, 50.0, float(p.atp_c_ab_nf), 0.1, key=f"at_cab_{tipo}")
        p.atp_c_barra_nf = c1.number_input("Capacitância do barramento e disjuntores (nF por fase)", 0.0, 100.0, float(p.atp_c_barra_nf), 0.1, key=f"at_cba_{tipo}")
        if p.atp_modelo_ahf == "completo":
            p.atp_paralelo = c2.selectbox("Módulos em paralelo", _pl, index=_ix(_pl, p.atp_paralelo), key=f"at_par_{tipo}",
                                          format_func=lambda v: {"auto": "automático (um a um até 10 módulos)", "separados": "um a um, cada qual com seu controle",
                                                                 "equivalente": "um conversor equivalente"}[v],
                                          help="IGBT: cada módulo lê o TC e decide sozinho. SiC: TC no mestre e comunicação entre módulos.")
            p.atp_g_amort_s = c3.number_input("Amortecimento ativo por módulo de 150 A (S)", 0.0, 1.0, float(p.atp_g_amort_s), 0.05, key=f"at_gam_{tipo}",
                                              help="PREMISSA: o fabricante não publica o método. 0 = sem amortecimento.")
            p.atp_taxa_comp = c1.number_input("Taxa de compensação – 0 = automático", 0.0, 1.0, float(p.atp_taxa_comp), 0.01, key=f"at_tx_{tipo}")
    # v1.49.7 (REQ-ATV-007): inversor REAL de campo – é o caso padrão do estudo ATP; os demais casos são opcionais
    with st.expander("Inversores de campo – dados reais para o estudo ATP", expanded=False):
        st.caption("O estudo ATP roda por padrão UM caso: o inversor real (entrada e chaveamento pelo manual/plaqueta), o AHF "
                   "escolhido na frequência do catálogo e o trafo/unifilar de campo. O que ficar em branco vira PREMISSA no relatório.")
        p.drv_modelo = st.text_input("Modelo do inversor (plaqueta / código)", getattr(p, "drv_modelo", "") or "", key=f"at_drvm_{tipo}",
                                     help="Ex.: VACON NXP 0520 5 refrigerado a líquido; Danfoss FC102 P400T4. Foto da plaqueta.")
        from fsen import atp_ativo as _HF
        _tec = (_HF.tecnologias_inversor().get("tecnologias") or {})
        # v1.49.7 (REQ-ATV-009): busca o manual/catálogo do fabricante na internet e preenche os campos (com URL e trecho)
        if st.button("Buscar manual do inversor na internet", key=f"at_drvweb_{tipo}",
                     help="A IA da plataforma (Claude com busca na web) procura o manual/catálogo do FABRICANTE pelo modelo e pelo código "
                          "de tipo e preenche a tecnologia de entrada, reator/indutor, capacitores e chaveamento – cada valor com a URL e o "
                          "trecho do documento. O que não achar continua como PREMISSA. Leva de 1 a 5 min."):
            from fsen import inversor_web as _IW
            try:
                with st.spinner("Pesquisando o manual do fabricante…"):
                    _kw = max([float(c.get("kw", 0)) for c in (p.cargas or []) if "vfd" in str(c.get("tipo", ""))] or [0])
                    _d = _IW.buscar(getattr(p, "drv_modelo", ""), getattr(p, "drv_codigo", ""), p.tensao_v, _kw or None)
                    _pre, _lac = _IW.aplicar(p, _d)
                st.session_state[f"at_drvweb_res_{tipo}"] = _d
                st.success("Preenchido pelo manual: " + (", ".join(_pre) or "nada com fonte – escolha a tecnologia abaixo"))
                for _l in _lac + list(_d.get("observacoes") or []):
                    st.caption("• " + str(_l))
            except Exception as _e:
                st.error(f"Busca não concluída: {type(_e).__name__}: {_e}")
        _wr = st.session_state.get(f"at_drvweb_res_{tipo}")
        if _wr and _wr.get("fontes"):
            with st.expander("Fontes da busca (manual do fabricante)"):
                for _f in _wr["fontes"]:
                    st.markdown(f"- **{_f.get('campo')}** – [{_f.get('url')}]({_f.get('url')}) – “{_f.get('trecho', '')}”")

        p.drv_codigo = st.text_input("Código de tipo da plaqueta (se houver)", getattr(p, "drv_codigo", "") or "", key=f"at_drvc_{tipo}",
                                     help="Ex.: VACON NX refrigerado a líquido 'NXP 0520 5 A 0 N 1 YWV …' – a plataforma decodifica a "
                                          "alimentação (S/Y com reator, N sem, T/W/U 12 pulsos, 2 = AFE; manual §3.1) e o reator da tabela.")
        _dc = _HF.decodificar_codigo(p.drv_codigo)
        if p.drv_codigo and _dc:
            st.success(f"Código decodificado: {_tec.get(_dc.get('entrada'), {}).get('nome', _dc.get('entrada'))}"
                       + (f", reator {_dc['L_uh']:g} µH / {_dc['I_L']:g} A" if _dc.get("L_uh") else "") + f" ({_dc['familia']})")
        elif p.drv_codigo:
            st.warning("Código não reconhecido (família sem regra cadastrada) – escolha a tecnologia abaixo.")
        _de = ["auto"] + list(_tec)
        d1, d2, d3, d4 = st.columns(4)
        p.drv_entrada = d1.selectbox("Tecnologia de entrada do inversor", _de,
                                     index=_de.index(getattr(p, "drv_entrada", "auto")) if getattr(p, "drv_entrada", "auto") in _de else 0,
                                     key=f"at_drve_{tipo}",
                                     format_func=lambda v: "pelo código / acionamento (premissa)" if v == "auto"
                                     else _tec[v]["nome"] + ("" if _tec[v].get("simula_atp") else " – não simulada no ATP"),
                                     help="Como diz o MANUAL/plaqueta. Sem informação, escolha o PIOR caso (6 pulsos sem reator nem indutor). "
                                          "THDi típico de cada tecnologia: " + "; ".join(f"{v['nome']}: {v.get('thdi_tipico', '')}" for v in _tec.values()))
        p.drv_l_uh = float(d2.number_input("Reator CA (µH/fase)", 0.0, 100000.0, float(getattr(p, "drv_l_uh", 0) or 0), key=f"at_drvl_{tipo}",
                                           help="Tabela do manual (ex.: VACON CHK-0520 = 65 µH a 400–480 V). Com a corrente, a plataforma calcula o %."))
        p.drv_l_a = float(d3.number_input("Reator CA: corrente (A)", 0.0, 10000.0, float(getattr(p, "drv_l_a", 0) or 0), key=f"at_drva_{tipo}"))
        p.drv_l_pct = float(d4.number_input("ou reator CA (%)", 0.0, 20.0, float(getattr(p, "drv_l_pct", 0) or 0), 0.5, key=f"at_drvp_{tipo}",
                                            help="Usado se µH/A estiverem em branco. 0 = premissa da tecnologia (3 %)."))
        e1, e2, e3 = st.columns(3)
        p.drv_ldc_pct = float(e1.number_input("Indutor CC (% equivalente)", 0.0, 20.0, float(getattr(p, "drv_ldc_pct", 0) or 0), 0.5, key=f"at_drvd_{tipo}",
                                              help="Danfoss VLT, por exemplo, tem indutor CC embutido – valor no manual. 0 = premissa 3 %."))
        p.drv_cdc_uf_kw = float(e2.number_input("Capacitor CC (µF/kW)", 0.0, 1000.0, float(getattr(p, "drv_cdc_uf_kw", 0) or 0), key=f"at_drvcc_{tipo}",
                                                help="Capacitância do barramento CC ÷ potência. 0 = calibrado em barra firme (40 µF/kW)."))
        p.drv_cx_uf = float(e3.number_input("Capacitores EMC X (µF/fase)", 0.0, 100.0, float(getattr(p, "drv_cx_uf", 0) or 0), key=f"at_drvx_{tipo}",
                                            help="Filtro RFI de cada inversor. 0 = premissa 3 µF."))
        if p.drv_entrada == "afe":
            f1_, f2_, f3_ = st.columns(3)
            p.drv_lcl_l1_uh = float(f1_.number_input("LCL: L lado conversor (µH)", 0.0, 100000.0, float(getattr(p, "drv_lcl_l1_uh", 0) or 0), key=f"at_lcl1_{tipo}"))
            p.drv_lcl_c_uf = float(f2_.number_input("LCL: C (µF/fase)", 0.0, 10000.0, float(getattr(p, "drv_lcl_c_uf", 0) or 0), key=f"at_lclc_{tipo}"))
            p.drv_lcl_l2_uh = float(f3_.number_input("LCL: L lado rede (µH)", 0.0, 100000.0, float(getattr(p, "drv_lcl_l2_uh", 0) or 0), key=f"at_lcl2_{tipo}"))
            st.info("AFE: o modelo ATP da plataforma é ponte de diodos – o caso real não é simulado; os dados do LCL vão para o memorial "
                    "e para a consulta ao fabricante (ressonância do LCL × filtro ativo).")
        d5, d6 = st.columns([1, 3])
        p.drv_fsw_khz = float(d5.number_input("Chaveamento do inversor (kHz)", 0.0, 20.0, float(getattr(p, "drv_fsw_khz", 0) or 0), 0.1, key=f"at_drvf_{tipo}",
                                              help="Parâmetro do inversor (ex.: VACON NX_5 ≥ 0072: 3,6 kHz de fábrica). 0 = premissa 2 kHz."))
        p.drv_fonte = d6.text_input("Fonte dos dados do inversor", getattr(p, "drv_fonte", "") or "", key=f"at_drvs_{tipo}",
                                    help="Manual, tabela e página; foto da plaqueta. Vai para a tabela de premissas do relatório ATP.")
        _op = list(_HF.CASOS_EXTRA)
        p.atp_casos_extra = st.multiselect("Casos extras do ATP (opcional)", _op,
                                           default=[x for x in (getattr(p, "atp_casos_extra", None) or []) if x in _op], key=f"at_atpx_{tipo}",
                                           format_func=lambda v: f"{v} – {_HF.CASOS_EXTRA[v][0]}",
                                           help="Cada caso soma cerca de 2 min. Os casos de sensibilidade partem do caso real.")
    c6, c7 = st.columns(2)
    p.disj_reserva_a = float(c6.number_input("Disjuntor reserva do QGBT (A)", 0.0, 6300.0, float(getattr(p, "disj_reserva_a", 0) or 0), 50.0, key=f"at_dres_{tipo}"))
    p.n_disj_reserva = int(c7.number_input("Quantidade de disjuntores reserva", 0, 10, int(getattr(p, "n_disj_reserva", 0) or 0), key=f"at_ndres_{tipo}"))
    p.supervisorio = st.text_input("Supervisório do cliente", getattr(p, "supervisorio", "") or "", key=f"at_sup_{tipo}")
    p.janela_intervencao = st.text_input("Janela para intervenção no QGBT", getattr(p, "janela_intervencao", "") or "", key=f"at_jan_{tipo}")
    c8, c9, c10 = st.columns(3)
    p.proposta_etapas = c8.checkbox("Proposta em 2 etapas (medição + orientativa)", bool(getattr(p, "proposta_etapas", False)), key=f"at_etp_{tipo}")
    p.garantia_meses = int(c9.number_input("Garantia (meses)", 6, 60, int(getattr(p, "garantia_meses", 12) or 12), key=f"at_gar_{tipo}"))
    p.relatorios_garantia = c10.text_input("Relatórios na garantia", getattr(p, "relatorios_garantia", "") or "", key=f"at_rel_{tipo}")
    _gv = int(getattr(p, "mod_por_gabinete", 0) or 0)
    p.mod_por_gabinete = c2.selectbox("Módulos por gabinete (máx.)", [0, 3, 4, 5, 6, 8], index=[0, 3, 4, 5, 6, 8].index(_gv) if _gv in (0, 3, 4, 5, 6, 8) else 0,
                                      key=f"at_gab_{tipo}", format_func=lambda v: "automático (catálogo do fabricante)" if v == 0 else f"até {v}",
                                      help="Limite por gabinete 800 × 800. Os módulos são divididos por igual (7 com máx. 5 → 4 + 3). "
                                           "A altura e a ventilação também limitam: a plataforma usa o menor e avisa.")
    _av = int(getattr(p, "alim_por_gabinete", 1) or 1)       # v1.52.0 (REQ-ATV-029): 2 alimentadores no mesmo gabinete
    p.alim_por_gabinete = c2.selectbox("Alimentadores por gabinete", [1, 2], index=[1, 2].index(_av) if _av in (1, 2) else 0, key=f"at_alim_{tipo}", format_func=lambda v: "1 – um disjuntor geral" if v == 1 else "2 – dois disjuntores embaixo, um barramento vertical cada", help="2 = metade dos módulos em cada disjuntor geral (embaixo, lado a lado), cada um com o seu barramento vertical e o seu alimentador do QGBT; serve quando o QGBT só tem reservas menores que o total do gabinete (ex.: 8 × 150 A com 2 reservas de 1000 A). Porta com as duas manoplas intertravadas; para intervir, desligar as 2 reservas do QGBT. Só no padrão vertical.")
    _pp = ["auto", "vertical_geral", "modulo_geral_gab"]   # v1.49.6: 1ª só geral; 2ª DJ por módulo + geral (cliente que pede)
    p.protecao_painel = c3.selectbox("Disjuntores", _pp, index=_pp.index(getattr(p, "protecao_painel", "auto")) if getattr(p, "protecao_painel", "auto") in _pp else 0,
                                     key=f"at_prot_{tipo}", format_func=lambda v: {"auto": "automático (padrão vertical)",
                                                                                   "vertical_geral": "1ª opção – vertical: barramento traseiro + um geral por painel",
                                                                                   "modulo_geral_gab": "2ª opção – arranjo anterior: disjuntor por módulo + geral por gabinete"}.get(v, v),
                                     help="1ª opção (padrão): UM disjuntor geral por painel, sem disjuntor por módulo (módulos com fusível "
                                          "interno); a memória de cálculo confere o curto no barramento, nos ramais dos módulos e a energia "
                                          "incidente com o geral único. 2ª opção: arranjo anterior com disjuntor por módulo + geral em cada "
                                          "gabinete – quando o cliente pede disjuntor por módulo.")
    c1, c2, c3 = st.columns(3)
    p.disj_qgbt_a = c1.number_input("Disjuntor disponível no QGBT (A, 0 = não sei)", 0.0, 6300.0, float(getattr(p, "disj_qgbt_a", 0) or 0), 50.0,
                                    key=f"at_qgbt_{tipo}", help="Saída reserva do QGBT que vai alimentar o filtro (do unifilar do cliente). "
                                                                "A plataforma confere se cada alimentador cabe nela (1,25 × corrente).")
    _ta = ["auto", "secundario_1a", "mesma_relacao", "intermediario", "nao"]
    p.tc_auxiliar = c2.selectbox("TC auxiliar (TC na rede + vários módulos)", _ta,
                                 index=_ta.index(getattr(p, "tc_auxiliar", "auto")) if getattr(p, "tc_auxiliar", "auto") in _ta else 0,
                                 key=f"at_tcaux_{tipo}", format_func=lambda v: {"auto": "automático", "secundario_1a": "secundário 1 A (ex. 800/1 ≡ 4000/5)",
                                                                                "mesma_relacao": "mesma relação do principal",
                                                                                "intermediario": "TC menor + TC intermediário",
                                                                                "nao": "sem TC auxiliar (só com confirmação do fabricante)"}[v],
                                 help="Com TC na entrada do QGBT e vários módulos, CoePower e Sinexcel pedem um 2º jogo de TC no alimentador do "
                                      "filtro, ligado em oposição: os módulos passam a ver só a carga. Secundário 1 A dá a mesma relação com TC "
                                      "de tamanho normal (4000/5 = 800/1). 'Sem' só com o modo mestre/escravo confirmado por escrito.")
    c1, c2, c3b = st.columns(3)
    p.dist_qgbt_m = c1.number_input("Comprimento do alimentador QGBT → painel (m)", 1.0, 500.0, float(getattr(p, "dist_qgbt_m", 20) or 20), 5.0,
                                    key=f"at_dqg_{tipo}", help="Usado no cabo, na queda de tensão e no curto no gabinete (memória de cálculo elétrica).")
    p.dist_tc_m = c2.number_input("Comprimento do cabo dos TC (m)", 1.0, 300.0, float(getattr(p, "dist_tc_m", 30) or 30), 5.0,
                                  key=f"at_dtc_{tipo}", help="Do barramento do QGBT aos bornes -X1 do painel: define a seção do par e a carga (VA) do TC.")
    p.bandeja_compartilhada = c3b.checkbox("Alimentadores na mesma bandeja", bool(getattr(p, "bandeja_compartilhada", True)),
                                           key=f"at_band_{tipo}", help="Aplica o fator de agrupamento de todos os circuitos (IEC 60364-5-52 B.52.20).")
    _smin = [0, 95, 120, 150, 185, 240]
    _s0 = int(float(getattr(p, "alimentador_secao_min_mm2", 0) or 0))
    p.alimentador_secao_min_mm2 = float(c1.selectbox("Seção mínima do alimentador (mm²)", _smin, index=_smin.index(_s0) if _s0 in _smin else 0,
                                                     format_func=lambda x: "a menor que passa no cálculo" if not x else f"{x} mm² por condutor",
                                                     key=f"at_smin_{tipo}", help="Escolha do engenheiro: o cálculo só aceita seção igual ou maior que esta."))
    c3.caption("Padrão CoePower (cotação 18/12/2026): gabinete 800 × 800 × 2200 IP20, IHM 7\" por gabinete, até 5 módulos de 400 V "
               "ou 4 de 690 V.")

    st.subheader("5. Instalação e operação")
    st.caption("O que derruba um filtro ativo em campo: temperatura, poeira, ar, rede com notches e banco sem reator na barra.")
    c1, c2, c3, c4 = st.columns(4)
    _salas = ["climatizada", "ventilada"]
    p.sala = c1.selectbox("Sala", _salas, index=_salas.index(p.sala) if p.sala in _salas else 0, key=f"at_sala_{tipo}", format_func=lambda v: "Climatizada (ar-condicionado)" if v == "climatizada" else "Ventilada (ar externo filtrado)", help="Climatizada: dimensiona o ar-condicionado (kW/TR) e testa a FALHA do ar. Ventilada: calcula a vazão de ar da sala; com ar externo perto do limite do fabricante a vazão fica impraticável e a plataforma pede para climatizar.")
    p.temp_externa_max_c = c2.number_input("Ar externo máximo (°C)", 10.0, 55.0, float(p.temp_externa_max_c), key=f"at_text_{tipo}", help="Temperatura máxima do ar externo no local (verão). Base da sala ventilada e do cenário de falha do ar-condicionado.")
    p.temp_falha_ac_c = c3.number_input("Sala sem o ar-condicionado (°C, 0 = automático)", 0.0, 70.0, float(p.temp_falha_ac_c), key=f"at_tfalha_{tipo}", help="Temperatura que a sala atinge com o ar-condicionado parado. 0 = ar externo + 7 K. A plataforma mostra a corrente que sobra nessa condição.")
    p.outras_perdas_sala_kw = c4.number_input("Outros equipamentos na sala (kW de calor)", 0.0, 500.0, float(p.outras_perdas_sala_kw), key=f"at_outras_{tipo}", help="Calor de inversores, transformadores secos e outros painéis na mesma sala – entra no ar-condicionado/ventilação.")
    p.dT_painel_c = st.number_input("Aquecimento do ar dentro do painel (°C)", 0.0, 20.0, float(getattr(p, "dT_painel_c", 5.0)), key=f"at_dtp_{tipo}", help="Do ar da sala até a entrada dos módulos (premissa 5 °C com fluxo frente→trás vedado; a Schaffner mostra até 10 °C). Entra nos cenários de sala do estudo (climatizada / ventilada / fechada).")
    c1, c2, c3, c4 = st.columns(4)
    _po = ["limpa", "industrial", "pesada", "condutiva"]
    p.poeira = c1.selectbox("Poeira", _po, index=_po.index(p.poeira) if p.poeira in _po else 1, key=f"at_po_{tipo}", format_func=lambda v: {"limpa": "limpa (sala elétrica)", "industrial": "industrial (pó comum)", "pesada": "pesada (fundição, cimento, madeira)", "condutiva": "CONDUTIVA (pó metálico, alumínio, carvão)"}[v], help="Os módulos aspiram o ar da sala. Pó condutivo (laminação de alumínio, carvão, grafite) exige sala fechada climatizada ou painel IP54 com ar-condicionado de painel – a CoePower é grau de poluição 2 (só pó não condutivo).")
    p.ac_redundante = c2.checkbox("Ar-condicionado N+1", bool(p.ac_redundante), key=f"at_acn1_{tipo}", help="Duas unidades de 100 % (uma reserva). Recomendado: sem o ar a sala passa da temperatura do fabricante.")
    p.umidade_condensacao = c3.checkbox("Risco de condensação", bool(p.umidade_condensacao), key=f"at_umid_{tipo}", help="Área úmida, sala fria ou longas paradas: pede resistência de aquecimento + higrostato no painel.")
    p.carga_rapida = c4.checkbox("Carga com variação rápida", bool(p.carga_rapida), key=f"at_rap_{tipo}", help="Laminador, solda, prensa, forno: confere o tempo de resposta do fabricante (≤ 1 ciclo).")
    c1, c2, c3, c4 = st.columns(4)
    _nt = ["auto", "sim", "nao"]
    p.notches = c1.selectbox("Notches de comutação (tiristores)", _nt, index=_nt.index(p.notches) if p.notches in _nt else 0, key=f"at_notch_{tipo}", format_func=lambda v: {"auto": "automático (pelas cargas)", "sim": "sim – há conversores a tiristor", "nao": "não há"}[v], help="Motores CC, fornos de indução e retificadores a tiristor cortam a tensão (notches). O LCL do filtro ativo vê dv/dt alto: sobrecorrente, desarme e aquecimento. Automático = detecta pelos tipos de carga da estimativa.")
    p.reator_scr_pct = c2.number_input("Reator de comutação dos conversores (%)", 0.0, 20.0, float(p.reator_scr_pct), key=f"at_rscr_{tipo}", help="Reator (ou trafo dedicado) de cada conversor a tiristor, em % na base dele. 0 = não informado (notch profundo). Com ele a plataforma estima a profundidade do notch na barra: d = Xs/(Xs+Xc).")
    p.kva_scr = c3.number_input("Conversores a tiristor (kVA, se por medição)", 0.0, 100000.0, float(p.kva_scr), key=f"at_kvascr_{tipo}", help="Potência dos conversores a tiristor quando a carga vem por medição (na estimativa sai da lista de cargas).")
    _sis = ["especial", "geral", "dedicado"]
    p.sistema_notch = c4.selectbox("Tipo de sistema (notch)", _sis, index=_sis.index(p.sistema_notch) if p.sistema_notch in _sis else 1, key=f"at_sisn_{tipo}", format_func=lambda v: {"especial": "especial (hospital, aeroporto) – 10 %", "geral": "geral – 20 %", "dedicado": "dedicado ao conversor – 50 %"}[v], help="Limite de profundidade do notch e de THDv da IEEE 519-1992 tab. 10.2.")
    _hf = ["auto", "sim", "nao"]
    p.estudo_hf = st.selectbox("Estudo de alta frequência no ATP", _hf, index=_hf.index(getattr(p, "estudo_hf", "auto")) if getattr(p, "estudo_hf", "auto") in _hf else 0,
                               key=f"at_hf_{tipo}", format_func=lambda v: {"auto": "automático (com inversores e ATP instalado)", "sim": "sim", "nao": "não fazer"}[v],
                               help="Simula no ATP-EMTP o filtro ativo chaveando junto com os inversores e o trafo: capacidade frente ao di/dt dos retificadores, reator de entrada, ressonâncias, ondulação nos capacitores EMC dos inversores, 2–150 kHz e perdas no trafo. Leva cerca de 10 min ao gerar o projeto.")

    st.session_state[f"at_ped_{tipo}"] = p

    if st.button("Dimensionar", type="primary", key=f"at_go_{tipo}", help="Calcula a corrente de compensação, compara as composições, escolhe os módulos e confere as normas."):
        st.session_state[f"at_comp_{tipo}"] = A.composicoes(p, cat)
    comp = st.session_state.get(f"at_comp_{tipo}")
    if not comp:
        return
    _composicao(comp)
    partes = comp["escolhida"]["partes"]
    for i, (pp, rr) in enumerate(partes):
        if len(partes) > 1:
            st.header(f"Parte {i + 1} – " + ("AHF: harmônicas" if pp.tipo == "ahf" else f"SVG: {A._e(A.funcoes(pp))}"))
        _resultado(pp, rr, cat, tipo, f"{tipo}_{i}")
    sem_cli = not (p.cliente or "").strip()
    if sem_cli:
        st.warning("Informe o **Cliente** (seção 1) para gerar o projeto – a pasta é criada com o nome dele.")
    st.caption(f"Pasta de saída: {pasta_saida}")
    if st.button("Gerar projeto completo", type="primary", disabled=sem_cli, key=f"at_doc_{tipo}", help="Grava na pasta do cliente em PROJETOS: memorial, desenhos do painel (PDF/PNG/DXF) e unifilar, ET e lista da montadora, e-mail ao fabricante e proposta ao cliente. Na composição AHF + SVG gera um projeto para cada parte, numa pasta comum."):
        from fsen import doc_ativo as DA
        from fsen.dimensionamento import carregar_catalogo
        with st.status("Gerando o projeto...", expanded=True) as stt:
            if len(partes) == 1:
                r = DA.gerar(partes[0][0], partes[0][1], pasta_saida, carregar_catalogo(), log=st.write)
            else:
                r = DA.gerar_composto(p, comp, pasta_saida, carregar_catalogo(), log=st.write)
            stt.update(label="Projeto gerado", state="complete")
        st.success(f"Pasta: {r['pasta']}")
        st.session_state[f"at_ult_{tipo}"] = r["pasta"]
    _ult = st.session_state.get(f"at_ult_{tipo}")
    if _ult and os.path.isdir(_ult):                        # fora do botão: continua na tela depois de gerar
        import telas_atpdraw as _TD
        _TD.botao(f"ativo_{tipo}", _ult)


def _sistema_cliente(p, tipo):
    """v1.47.0: dados do unifilar do cliente, da medição e do pedido do cliente para o DOCUMENTO MESTRE (PT e EN). Cada valor
    tem a fonte ao lado; o que ficar vazio sai como 'a confirmar' e entra nos pontos de espera – nada é presumido."""
    u = dict(p.unifilar_cliente or {})
    fx = dict(u.get("fontes") or {})
    tem = bool(u or p.harm_v_pct or p.med_ponto)
    with st.expander("🗺️ Sistema elétrico do cliente e medição – para o documento mestre (fabricante, montadora)", expanded=tem):
        st.caption("Resumo do unifilar do cliente: trafo, entrada, barramento, TC e medidor, alimentadores e cargas, ponto de ligação. "
                   "Informe a FONTE de cada dado (desenho, foto, placa, relatório). Vazio = 'a confirmar' (ponto de espera).")

        def campo(rot, chave, sub, dica, num=False):
            d = dict(u.get(chave) or {}) if sub else u
            c1, c2 = st.columns([3, 2])
            if num:
                v = c1.number_input(rot, 0.0, 1e6, float(d.get(sub, 0) or 0), key=f"at_uc_{chave}_{sub}_{tipo}", help=dica)
            else:
                v = c1.text_input(rot, str(d.get(sub or chave, "") or ""), key=f"at_uc_{chave}_{sub}_{tipo}", help=dica)
            fk = f"{chave}.{sub}" if sub and sub not in ("descricao",) else chave
            fx[fk] = c2.text_input(f"Fonte – {rot.split(' (')[0].lower()}", fx.get(fk, ""), key=f"at_ucf_{fk}_{tipo}",
                                   help="De onde veio o dado: desenho nº, foto, placa, relatório e página.")
            if sub:
                d[sub] = v
                u[chave] = d
            else:
                u[chave] = v

        st.markdown("**Rede e transformador**")
        campo("Tensão primária (kV)", "rede", "v_kv", "Tensão do primário do trafo (ex. 13,8 kV).", num=True)
        campo("Scc no primário (MVA)", "rede", "scc_mva", "Potência de curto da concessionária no primário. 0 = não informada "
              "(barramento infinito, conservador).", num=True)
        campo("Identificação do trafo", "trafo", "tag", "TAG do trafo no unifilar do cliente.")
        campo("Tensões do trafo", "trafo", "tensoes", "Ex.: 13,8 kV / 380-220 V (placa).")
        campo("Grupo de ligação", "trafo", "grupo", "Ex.: Dyn1 (placa).")
        campo("Fabricante / resfriamento", "trafo", "fabricante", "Fabricante e tipo de resfriamento (placa).")
        st.markdown("**Quadro geral (QGBT)**")
        campo("Disjuntor de entrada", "entrada", "descricao", "Marca, modelo, corrente, disparador (foto/desenho).")
        campo("Icu da entrada (kA)", "entrada", "Icu_ka", "Capacidade de interrupção do disjuntor de entrada.", num=True)
        campo("Barramento", "barramento", "descricao", "Corrente, Icw, material, forma de separação (desenho).")
        campo("Aterramento", "aterramento", "", "Esquema de aterramento: TN-S, TN-C-S, IT…")
        campo("TC principal", "tc_principal", "descricao", "Relação, classe e VA dos TC do medidor principal.")
        campo("Posição do TC principal", "tc_principal", "posicao", "Ex.: na entrada, lado do trafo.")
        campo("Multimedidor existente", "medidor", "descricao", "Modelo e comunicação (ex. PM5300 Modbus).")
        campo("Ponto de ligação do filtro", "ponto_ligacao", "", "Qual disjuntor/barramento alimenta o filtro.")
        st.markdown("**Alimentadores e cargas do QGBT** (tag, descrição, disjuntor A, carga kW, tipo, fonte)")
        df = pd.DataFrame(u.get("alimentadores") or [], columns=["tag", "descricao", "disj_a", "carga_kw", "tipo_carga", "fonte"])
        df = st.data_editor(df, num_rows="dynamic", hide_index=True, key=f"at_ucal_{tipo}")
        u["alimentadores"] = [{k: (float(v) if k in ("disj_a", "carga_kw") and v == v and v not in ("", None) else ("" if v != v else v))
                               for k, v in r._asdict().items() if k != "Index"} for r in df.itertuples() if (r.tag or r.descricao)]
        txt = st.text_area("Divergências e lacunas nos documentos de campo", "\n".join(u.get("pendencias") or []),
                           key=f"at_ucpend_{tipo}", help="Uma por linha: o que não fecha entre desenho, foto e relatório. Cada linha vira "
                                                         "ponto de espera no documento mestre.")
        u["pendencias"] = [x.strip() for x in txt.splitlines() if x.strip()]
        u["fontes"] = {k: v for k, v in fx.items() if v}
        p.unifilar_cliente = u
        st.markdown("**Medição**")
        c1, c2, c3 = st.columns(3)
        p.med_ponto = c1.text_input("Ponto de medição", p.med_ponto, key=f"at_mpto_{tipo}",
                                    help="Onde o analisador foi ligado (ex. secundário do trafo 05, QGBT).")
        p.med_periodo = c2.text_input("Período da medição", p.med_periodo, key=f"at_mper_{tipo}",
                                      help="Datas, integração (1 min, 10 min) e quantas cargas estavam ligadas.")
        p.med_estatistica = c3.text_input("Estatística das tabelas", p.med_estatistica, key=f"at_mest_{tipo}",
                                          help="Máximo, P95 ou média – e se o espectro veio de tabela ou de gráfico.")
        st.caption("Tensão harmônica medida por ordem (% da fundamental) no ponto de ligação.")
        dv = pd.DataFrame({"ordem": sorted(p.harm_v_pct), "pct_U1": [p.harm_v_pct[h] for h in sorted(p.harm_v_pct)]})
        dv = st.data_editor(dv, num_rows="dynamic", hide_index=True, key=f"at_hv_{tipo}")
        p.harm_v_pct = {int(r.ordem): float(r.pct_U1) for r in dv.itertuples() if r.ordem == r.ordem and r.ordem and r.pct_U1 == r.pct_U1}
        st.markdown("**Requisitos do cliente** (especificação / RFQ)")
        dr = pd.DataFrame([dict(requisito=k, valor=(v[0] if isinstance(v, (list, tuple)) else v),
                                fonte=(v[1] if isinstance(v, (list, tuple)) and len(v) > 1 else "")) for k, v in (p.requisitos_cliente or {}).items()],
                          columns=["requisito", "valor", "fonte"])
        dr = st.data_editor(dr, num_rows="dynamic", hide_index=True, key=f"at_req_{tipo}")
        p.requisitos_cliente = {str(r.requisito): (str(r.valor or ""), str(r.fonte or "")) for r in dr.itertuples() if r.requisito}


def _conferencia_medicao(p, tipo, cat):
    """v1.44.0: confere a medição (P, V, I, FP, THDi, medidor do painel, cobertura) e compara com a placa; o engenheiro escolhe
    a base da carga – medição, medição com o THDi corrigido ou placa – e a escolha vai para o memorial."""
    from fsen import ativo_medicao as AM
    tem = bool(p.med_i_fases_a or p.med_fp_real or p.painel_p_kw or (p.cargas and p.p_kw))
    with st.expander("🔍 Conferência da medição × dados de placa (decide de onde vem a carga)", expanded=tem):
        # v1.48.3: chave explícita – usar ou não a medição de campo em TODO o projeto (carga, estudo ATP, e-mail, documento mestre)
        _um = ["sim", "nao"]
        _v = "sim" if getattr(p, "usar_medicao", True) and p.base_carga != "placa" else "nao"
        usar = st.radio("Usar a medição de campo no projeto", _um, index=_um.index(_v), horizontal=True, key=f"at_usamed_{tipo}",
                        format_func=lambda v: {"sim": "Sim – a medição entra em todo o estudo (inclusive ATP)",
                                               "nao": "Não – somente dados de placa"}[v],
                        help="Sim: a carga, o estudo ATP (casos de medição e validação do modelo), a consulta ao fabricante e o "
                             "documento mestre usam a medição. Não: tudo sai dos dados de placa (lista de cargas e tipo de "
                             "conversor); a medição fica só registrada como não usada, com o motivo.")
        if usar == "nao":
            mot = st.text_input("Motivo da base da carga", (p.origem_dados or {}).get("motivo_sem_medicao", ""), key=f"at_motbase_{tipo}",
                                help="Por que a medição não é usada (ex.: 'medição descartada – não representativa'). Vai para o "
                                     "memorial e o documento mestre.")
            if not p.cargas:
                st.error("Sem a medição é preciso informar a lista de cargas (placa) na seção da carga.")
            if p.usar_medicao or p.base_carga != "placa" or mot != (p.origem_dados or {}).get("motivo_sem_medicao", ""):
                n = AM.aplicar_caminho(p, "placa", None, motivo=mot.strip() or "escolha do engenheiro")
                for k in ("modo_carga", "harm_a", "harm_a_medido", "origem_dados", "base_carga", "usar_medicao"):
                    setattr(p, k, getattr(n, k))
                p.origem_dados["motivo_sem_medicao"] = mot
                st.session_state.pop(f"at_comp_{tipo}", None)
            st.info("A medição de campo NÃO é usada: carga pela placa; o estudo ATP roda só os casos de projeto; o e-mail ao "
                    "fabricante e o documento mestre registram que ela foi descartada.")
            st.session_state[f"at_ped_{tipo}"] = p
            return
        if not p.usar_medicao or p.base_carga == "placa":
            p.usar_medicao = True
            if p.base_carga == "placa":
                p.base_carga = "auto"
            st.session_state.pop(f"at_comp_{tipo}", None)
        st.caption("Relatório de QEE pode vir errado (TC/alicate fora de posição, escala, THDi de carga leve, dias diferentes). "
                   "A plataforma confere se os números fecham entre si, com o medidor fixo do painel e com a placa das cargas.")
        c1, c2, c3, c4 = st.columns(4)
        p.med_v_linha_v = c1.number_input("Tensão de linha medida (V)", 0.0, 1000.0, float(p.med_v_linha_v), key=f"at_mv_{tipo}",
                                          help="Tensão de linha MÉDIA do analisador (relatório). 0 = não informada.")
        p.med_fp_real = c2.number_input("FP verdadeiro do relatório", 0.0, 1.0, float(p.med_fp_real), key=f"at_mfp_{tipo}",
                                        help="FP total (com harmônicas) que o relatório informa. Com THDi alto ele não pode ser alto: "
                                             "FP ≤ FP deslocamento / √(1 + THDi²).")
        p.med_thdi_pct = c3.number_input("THDi do relatório com carga (%)", 0.0, 300.0, float(p.med_thdi_pct), key=f"at_mthdi_{tipo}",
                                         help="THDi no momento de maior corrente. 0 = calcula pelo espectro.")
        p.med_thdv_pct = c4.number_input("THDv medido (%)", 0.0, 50.0, float(p.med_thdv_pct), key=f"at_mthdv_{tipo}",
                                         help="Distorção de tensão de fundo – vale mesmo quando a carga vem da placa.")
        c1, c2, c3, c4 = st.columns(4)
        txt = c1.text_input("Correntes por fase IA / IB / IC (A)", " / ".join(f"{x:g}" for x in p.med_i_fases_a or []),
                            key=f"at_mif_{tipo}", help="No momento de maior carga. Separe por '/'. Desvio > 10 % com carga trifásica "
                                                       "equilibrada aponta TC/alicate errado.")
        try:
            p.med_i_fases_a = [float(x.replace(",", ".")) for x in txt.replace(";", "/").split("/") if x.strip()]
        except ValueError:
            st.warning("Correntes por fase: use números separados por '/'.")
        p.med_cargas_ligadas = int(c2.number_input("Cargas ligadas na medição", 0, 100, int(p.med_cargas_ligadas), key=f"at_mlig_{tipo}",
                                                   help="Ex.: 2 chillers ligados durante a medição. 0 = não informado."))
        p.med_cargas_total = int(c3.number_input("Cargas no pior caso", 0, 100, int(p.med_cargas_total), key=f"at_mtot_{tipo}",
                                                 help="Ex.: 4 chillers juntos. Maior que as ligadas → a medição é multiplicada."))
        p.med_dias_diferentes = c4.checkbox("Cargas medidas em dias diferentes", bool(p.med_dias_diferentes), key=f"at_mdias_{tipo}",
                                            help="Ex.: um relatório por chiller, cada um num dia – somar os picos superestima.")
        st.caption("Multimedidor fixo do painel (foto da tela) – outro instrumento para conferir o analisador.")
        c1, c2, c3, c4 = st.columns(4)
        p.painel_v_linha_v = c1.number_input("Painel: tensão de linha (V)", 0.0, 1000.0, float(p.painel_v_linha_v), key=f"at_pv_{tipo}",
                                             help="Se a tela mostrar fase-neutro (ex. 231 V), multiplique por 1,732.")
        p.painel_i_a = c2.number_input("Painel: corrente média (A)", 0.0, 20000.0, float(p.painel_i_a), key=f"at_pi_{tipo}",
                                       help="Corrente média das fases no multimedidor fixo.")
        p.painel_p_kw = c3.number_input("Painel: potência ativa (kW)", 0.0, 100000.0, float(p.painel_p_kw), key=f"at_pp_{tipo}",
                                        help="Potência ativa total no mesmo instante.")
        p.painel_thdi_pct = c4.number_input("Painel: THDi (%)", 0.0, 300.0, float(p.painel_thdi_pct), key=f"at_pthdi_{tipo}",
                                            help="Se a tela de harmônicas foi fotografada. 0 = calcula por P, V e I.")
        if p.modo_carga == "medicao":
            st.caption("Cargas pela placa (para conferir a medição e, se preciso, dimensionar por elas).")
            df = pd.DataFrame(p.cargas or [], columns=["tipo", "kw", "qtd", "fu"])
            df = st.data_editor(df, num_rows="dynamic", hide_index=True, key=f"at_cargasplaca_{tipo}",
                                column_config={"tipo": st.column_config.SelectboxColumn("tipo", options=list(TIPOS_CARGA))})
            p.cargas = [dict(tipo=r.tipo, kw=float(r.kw or 0), qtd=float(r.qtd or 1), fu=float(r.fu or 1)) for r in df.itertuples() if r.tipo]
        conf = AM.conferir(p)
        if not conf["achados"]:
            st.caption("Sem dados suficientes para conferir (informe tensão, correntes por fase, FP, medidor do painel ou as cargas).")
            return
        cor = {"OK": "✅", "ATENÇÃO": "⚠️", "INCONSISTENTE": "❌"}
        st.dataframe(pd.DataFrame([dict(r=cor.get(x["resultado"], ""), item=x["item"], valor=x["valor"], referencia=x["limite"],
                                         por_que=x["ref"]) for x in conf["achados"]]), hide_index=True, use_container_width=True)
        msg = f"Medição **{conf['nivel']}** – recomendado: **{AM.CAMINHOS[conf['recomendado']]}**. {conf['motivo']}."
        (st.error if conf["nivel"] == "inconsistente" else st.warning if conf["nivel"] == "duvidosa" else st.success)(msg)
        if conf["nivel"] == "inconsistente":                          # v1.48.4: trava
            st.error("TRAVA: a medição tem inconsistência física (FP × THDi, P × V × I, painel × relatório ou medição × placa). "
                     "Ela NÃO entra no projeto (carga e estudo ATP) sem uma justificativa técnica escrita – o recomendado é "
                     "'Não – somente dados de placa' e pedir nova medição classe A.")
            p.med_justificativa = st.text_area("Justificativa para usar medição inconsistente", p.med_justificativa or "",
                                               key=f"at_medjust_{tipo}",
                                               help="Só preencha se tiver certeza de que a medição está certa apesar das "
                                                    "inconsistências (ex.: TC conferido em campo). Vai para o memorial e o documento mestre.")
            if not p.med_justificativa.strip():
                st.caption("Sem justificativa: o projeto usa os dados de placa mesmo com 'Sim' marcado.")
        cams = AM.caminhos_possiveis(p, conf, so_medicao=True)        # 'Não usar' fica na chave acima
        if len(cams) > 1:
            st.dataframe(pd.DataFrame([{k: v for k, v in l.items() if k != "chave"} for l in AM.comparar_caminhos(p, cat, conf)]),
                         hide_index=True, use_container_width=True)
        if cams:
            atual = p.base_carga if p.base_carga in cams else conf["recomendado"] if conf["recomendado"] in cams else cams[0]
            esc = st.radio("Base da carga", cams, index=cams.index(atual), horizontal=True, key=f"at_base_{tipo}",
                           format_func=lambda c: AM.CAMINHOS[c] + (" (recomendado)" if c == conf["recomendado"] else ""),
                           help="Medição: usa o relatório como está. Corrigida: reescala o espectro para o THDi compatível com "
                                "P, V, I e o medidor do painel. Placa: lista de cargas com o espectro típico do conversor e a medição de "
                                "campo NÃO é usada em nada (carga, estudo ATP, validação, e-mail ao fabricante, documento mestre). "
                                "Com medição, ela entra em todo o estudo, inclusive no ATP. A escolha e o motivo vão para o memorial.")
            if st.button("Usar esta base da carga", key=f"at_usabase_{tipo}"):
                n = AM.aplicar_caminho(p, esc, conf)
                for k in ("modo_carga", "harm_a", "harm_a_medido", "origem_dados", "base_carga", "usar_medicao"):
                    setattr(p, k, getattr(n, k))
                for k in (f"at_modo_{tipo}", f"at_harm_{tipo}", f"at_cargas_{tipo}", f"at_cargasplaca_{tipo}"):
                    st.session_state.pop(k, None)
                st.session_state[f"at_ped_{tipo}"] = p
                st.session_state.pop(f"at_comp_{tipo}", None)
                st.rerun()


def _composicao(comp):
    """Comparação das composições (tudo no mesmo módulo × AHF + SVG) e a escolhida (v1.42.0)."""
    r = comp["resumo"]
    if len(r["opcoes"]) > 1:
        st.subheader("Composição dos módulos")
        st.dataframe(pd.DataFrame([dict(composicao=o["nome"] + (" ✔ escolhida" if o["escolhida"] else "") + (" (automática)" if o["automatica"] and not o["escolhida"] else ""),
                                        modulos=o["solucao"], I_instalada_A=o["I_total"], perdas_kW=o["perdas_kw"],
                                        largura_painel_mm=o["largura_mm"] or "–",
                                        custo=(f"{o['custo']['valor']:,} {o['custo']['moeda']}".replace(",", ".") if o["custo"] else "–"),
                                        status=o["status"] + (f" – {o['motivo']}" if o["motivo"] else "")) for o in r["opcoes"]]),
                     hide_index=True, use_container_width=True)
        st.caption("Critério automático: " + r["criterio"] + ". Mude em 'Funções do equipamento → Composição dos módulos'.")
        if r["escolhida"] == "ahf_svg":
            st.info("AHF + SVG: os dois leem o MESMO jogo de TCs no lado da carga (manual SVG CoePower pág 137-138); AHF ajustado só "
                    "para harmônicas, SVG para reativo + desequilíbrio. A Sinexcel controla AHF e SVG juntos por uma IHM de 7\" "
                    "(até 16 módulos, apresentação P5 pág 12). Com banco de capacitores na barra, o cabo do AHF/SVG não passa pelo "
                    "TC do controlador do banco (manual AHF CoePower pág 123).")


def _resultado(p, res, cat, tipo, k):
    esc, nec = res["escolha"], res["necessidade"]
    st.subheader("Resultado")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Necessário (com margem)", f"{nec['I_proj']:.0f} A")
    c2.metric("Instalado", f"{esc['I_total']:.0f} A" if esc else "—", f"{esc['n']} × {esc['modulo']['modelo']}" if esc else None)
    c3.metric("TDD", f"{nec['tdd_depois']:.1f} %", f"antes {nec['tdd_antes']:.1f} %", delta_color="off")
    c4.metric("Reativo compensado", f"{nec['Q_comp']:.0f} kvar")
    st.dataframe(pd.DataFrame(res["conferencias"]), hide_index=True, use_container_width=True)
    pr = res.get("prioridade")
    if pr and pr.get("tabela"):
        with st.expander(f"Prioridade quando faltar capacidade – {A.PRIORIDADES[pr['escolhida']]}", expanded=False):
            st.caption(pr["motivo"] + " Até a margem de projeto todas as funções recebem 100 %. Ajuste no módulo: " + pr["ajuste"] + ".")
            st.dataframe(pd.DataFrame([{**{"cenário": l["cenario"], "prioridade": l["prioridade"] + (" ✔" if l["escolhida"] else "")},
                                        **{f + " (%)": l[f] for f in pr["funcoes"]}} for l in pr["tabela"]]),
                         hide_index=True, use_container_width=True)
    _op = res.get("operacao") or {}
    if _op.get("requisitos"):
        with st.expander("Instalação e operação – requisitos para o cliente", expanded=False):
            if _op.get("ar_condicionado"):
                a = _op["ar_condicionado"]
                st.write(f"**Ar-condicionado:** {a['kw']:.1f} kW = {a['tr']:.1f} TR – {a['unidades']}")
            if _op.get("cenarios"):
                st.dataframe(pd.DataFrame([dict(cenario=x["cenario"], ar_c=x["T_c"], corrente_disponivel_a=None if x["I_disp"] is None else round(x["I_disp"]), vida_relativa=round(x["vida"], 1)) for x in _op["cenarios"]]), hide_index=True)
            for r_ in _op["requisitos"]:
                st.markdown("- " + r_)
    if res["catalogo"]["erros"]:
        st.warning("Catálogo com problemas: " + "; ".join(res["catalogo"]["erros"]))
    for t_ in res["passivo"]:
        st.info(t_)
    if len(cat) > 1:
        _comparar(p, cat, tipo)
    if esc:
        _painel(p, res, tipo)

def _comparar(p, cat, tipo):
    """Mesmo pedido em todos os fabricantes do catálogo (v1.40.0)."""
    from fsen import doc_ativo as DA
    st.subheader("Comparação entre fabricantes")
    linhas = A.comparar(p, cat)
    pad = next((l for l in linhas if l["padrao"]), None)
    if p.fabricante == A.FABRICANTE_PADRAO and pad and pad["status"] == "REPROVADO":
        alt = next((l for l in linhas if l["status"] != "REPROVADO" and l.get("principal")), None) or \
            next((l for l in linhas if l["status"] != "REPROVADO"), None)
        st.warning(f"A {A.FABRICANTE_PADRAO} (padrão) não atende este caso ({'; '.join(pad['reprovados'])[:120]})."
                   + (f" Melhor alternativa do catálogo: **{alt['fabricante']}** – {alt['solucao']}. Troque o fabricante em "
                      "'1. Cliente e rede' para gerar o projeto com ela." if alt else " Nenhum fabricante do catálogo atende."))
    st.dataframe(pd.DataFrame([dict(fabricante=l["fabricante"] + (" (padrão)" if l["padrao"] else " (principal)" if l.get("principal") else ""), revisao=l["revisao"], solucao=l["solucao"], montagem=l["montagem"],
                                    I_A=l["I_total"], kvar=l["kvar"], painel_mm=l["painel"], perdas_kW=l["perdas_kw"],
                                    peso_kg=(f"≈ {l['peso_kg']}" + (" (est.)" if l["peso_estimado"] else "")) if l["peso_kg"] else "–",
                                    custo_modulos=DA._custo_txt(l["custo"]), status=l["status"],
                                    pendencias="; ".join(l["reprovados"] + l["atencao"])[:160]) for l in linhas]),
                 hide_index=True, use_container_width=True)
    st.caption("Ordem: CoePower (padrão) e Sinexcel (principal) primeiro, se atenderem; depois sem reprovação → menor custo (só se todos os preços estiverem na mesma moeda) → painel mais estreito → "
               "menos corrente instalada. Para adotar outro fabricante, troque em '1. Cliente e rede' e clique Dimensionar.")


def _painel(p, res, tipo):
    """Prévia do painel (arranjo, térmica, verificações e desenho) antes de gerar os documentos."""
    import os
    import tempfile
    from fsen import painel_ativo as PA, desenho_ativo as DW
    pn = PA.projetar(p, res)
    if not pn:
        return
    st.subheader("Painel")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Largura", f"{pn['dim_mm']['largura']:.0f} mm", help=f"Altura {pn['dim_mm']['altura']:.0f} mm (+ base {pn['dim_mm']['base']} mm), "
                                                                    f"profundidade {pn['dim_mm']['profundidade']:.0f} mm")
    c2.metric("Gabinetes / módulos", (f"{len(pn['colunas'])} / " + " + ".join(str(len(c_['modulos'])) for c_ in pn["colunas"]))
              if pn["tipo"] == "rack" else "parede")
    c3.metric("Perdas (calor na sala)", f"{pn['termica']['perdas_w']['total'] / 1000:.1f} kW")
    c4.metric("Peso", f"≈ {pn['peso_kg']} kg", help="Estimado: o catálogo não tem o peso do módulo." if pn["peso_estimado"] else "Catálogo + estrutura.")
    st.markdown(f"**Painel {pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm** (L × A × P)"
                + (" + base 100 mm" if pn["tipo"] == "rack" else ""))
    pr = pn["protecao"]
    st.caption(f"Disjuntor geral {pr['geral']['In']} A {pr['geral']['tipo']} · módulos {pr['modulo']['In']} A · Icu ≥ {pr['geral']['Icu_ka']} kA · "
               f"barramento Cu {pr['barramento']['barra']} mm · alimentação preliminar {pr['alimentacao']['cabos']} (o cabo final sai da memória elétrica, ao gerar) · TC {pn['tc']['qtd']} × {pn['tc']['relacao']}")
    if pn.get("decisoes"):
        st.markdown("**Decisões de montagem** – recomendação da plataforma × o que está sendo usado (troque em '4. Painel')")
        _nome = dict(reserva="Módulos reserva", por_gabinete="Módulos por gabinete (máx.)", protecao="Disjuntores", tc_auxiliar="TC auxiliar")
        st.dataframe(pd.DataFrame([dict(decisao=_nome.get(k, k), recomendado=str(v.get("recomendado")), usado=str(v.get("valor")),
                                        situacao="recomendação" if str(v.get("recomendado")) == str(v.get("valor")) else "escolha do engenheiro",
                                        motivo=v.get("motivo", "")) for k, v in pn["decisoes"].items()]),
                     hide_index=True, use_container_width=True)
    st.dataframe(pd.DataFrame(pn["verificacoes"]), hide_index=True, use_container_width=True)
    try:
        tmp = tempfile.mkdtemp(prefix="fsen_ativo_")
        png = os.path.join(tmp, "painel.png")
        DW.vistas_painel(pn, p, res, A.codigo(p, res), os.path.join(tmp, "painel.pdf"), png)
        st.image(png, caption="Prévia do painel (o PDF/DXF sai na pasta do projeto)")
    except Exception as ex:
        st.warning(f"Prévia do desenho não gerada: {type(ex).__name__}: {ex}")
