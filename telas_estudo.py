"""Tela "Estudo de rede" (v1.62.0) – banco de casos de campo editável, lado da rede (banco sintonizado/amortecido, AHF, SVG).

Uso interno dos engenheiros: tudo o que o modelo ATP usa aparece em tabela e pode ser alterado, com a fonte de cada valor
(sem fonte = PREMISSA). O motor é fsen/casos_campo.py (carregar, duplicar, salvar, simular) sobre fsen/atp_ativo.py.
"""
import os

import pandas as pd
import streamlit as st

from fsen import casos_campo as CC
from fsen import estudo_calibracao as EC
from fsen import estudo_relatorio as ER
from fsen import ptw_rede as PTW

FASES = "ABC"


def _carrega(nome):
    st.session_state["est_nome"] = nome
    st.session_state["est_caso"] = CC.carregar(nome)
    st.session_state["est_v"] = st.session_state.get("est_v", 0) + 1     # troca as chaves das tabelas (recarrega o editor)


def _medicao_linhas(c):
    med = {}
    for g, d in (c.get("validacao") or {}).items():
        for k, v in d.items():
            med[(g, k)] = v[1] if isinstance(v, (list, tuple)) else v
    for g, d in (c.get("medicao") or {}).items():
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, (int, float)):
                    med[(g, k)] = v
    return [dict(grandeza=g, fase=k, medido=v) for (g, k), v in med.items()]


def tela_estudo(pasta_saida):
    st.title("🔬 Estudo de rede – casos de campo")
    st.caption("Rede, cargas, medição e calibração do ATP num caso editável. Parta de um caso validado, altere o que for diferente, "
               "simule as alternativas de filtro e salve. Sem fonte informada, o valor vale como PREMISSA.")
    with st.expander("📂 Onde gravar os estudos (arquivos do ATP, calibração e relatório)", expanded=False):   # v1.64.0, REQ-USO-008
        from seletor import seletor_pasta as _sel
        pasta_saida = _sel("Pasta onde gravar (padrão: pasta de saída do menu lateral)", "est_destino", pasta_saida, lembrar_escolha=False)
        _col = st.text_input("…ou cole o caminho aqui", key="est_destino_txt").strip().strip('"')
        if _col:
            pasta_saida = _col
        st.caption(f"Os estudos ficam em: `{os.path.join(pasta_saida, '_estudos_rede')}`")
    nomes = CC.listar()
    if not nomes:
        st.error("Nenhum caso em dados/casos_campo.")
        return
    if st.session_state.get("est_nome") not in nomes:
        _carrega(nomes[0])
    c1, c2 = st.columns([3, 2])
    esc = c1.selectbox("Caso", nomes, index=nomes.index(st.session_state["est_nome"]),
                       format_func=lambda n: f"{n}  –  {CC.carregar(n).get('nome', '')}" + ("  🔒 referência" if CC.protegido(n) else ""),
                       help="🔒 = caso de referência validado em campo: a tela não o sobrescreve; as alterações são salvas com outro nome.")
    if esc != st.session_state["est_nome"]:
        _carrega(esc)
        st.rerun()
    with c2.expander("Começar um caso novo pelo mais parecido"):
        v = st.number_input("Tensão da barra (V)", 100.0, 1000.0, 380.0, key="est_pv")
        kva = st.number_input("Potência total dos trafos (kVA)", 50.0, 20000.0, 2000.0, key="est_pk")
        cv = st.number_input("Potência total dos inversores (cv)", 0.0, 50000.0, 1500.0, key="est_pc")
        par = CC.parecidos(v, kva, cv or None)
        st.dataframe(pd.DataFrame([dict(caso=n, distancia=d, **s) for d, n, s in par]), hide_index=True, use_container_width=True)
        novo = st.text_input("Nome do caso novo", key="est_novo", placeholder="cliente_local")
        if st.button("Criar a partir do mais parecido", disabled=not (novo and par)):
            try:
                _carrega(CC.duplicar(par[0][1], novo, titulo=novo))
                st.rerun()
            except FileExistsError as e:
                st.error(str(e))

    c = st.session_state["est_caso"]
    ver = st.session_state.get("est_v", 0)
    t_dados, t_med, t_cal, t_alt, t_sim, t_salvar = st.tabs(["1 Rede, cargas e modelo", "2 Medição e meta", "3 Calibrar pela medição",
                                                            "4 Alternativas de filtro", "5 Simular e comparar", "6 Salvar"])

    with t_dados:
        with st.expander("Importar a rede de um estudo do PTW (INPUT.RPT)"):
            st.caption("Lê cabos, transformadores, concessionária, inversores e motores do relatório de entrada do SKM PTW e reduz a "
                       "rede à barra escolhida. Substitui `rede` e os parâmetros de trafo, rede e cabos do modelo; o resto do caso fica.")
            arq_p = st.text_input("Caminho do INPUT.RPT", key="est_arq_ptw")
            if arq_p:
                try:
                    imp0 = PTW.importar(arq_p.strip().strip('"'))
                    bar = st.selectbox("Barra do estudo", imp0["barras"], index=imp0["barras"].index(imp0["barra"]))
                    imp = imp0 if bar == imp0["barra"] else PTW.importar(arq_p.strip().strip('"'), barra=bar)
                    for a in imp["avisos"]:
                        st.warning(a)
                    st.write({"Thévenin a 60 Hz (mΩ)": imp["zth_mohm"], **imp["calibracao_atp"]})
                    if st.button("Aplicar a rede do PTW ao caso"):
                        st.session_state["est_caso"] = PTW.aplicar_ao_caso(c, imp)
                        st.session_state["est_v"] = ver + 1
                        st.rerun()
                except Exception as e:                      # noqa: BLE001 – arquivo ilegível ou barra desligada: mostra o motivo
                    st.error(f"Não foi possível importar: {e}")
        st.caption("Uma linha por valor. `rede` e `cargas` descrevem a instalação; `calibracao_atp` são os parâmetros que o modelo ATP "
                   "usa de fato (nomes da RedeHF). Listas e mapas ficam numa célula, no formato [a, b] ou {chave: valor}. "
                   "Linhas podem ser acrescentadas ou apagadas.")
        df = st.data_editor(pd.DataFrame(CC.achatar(c)), num_rows="dynamic", use_container_width=True, hide_index=True, height=520,
                            key=f"est_dados_{ver}",
                            column_config={"campo": st.column_config.TextColumn("Campo", width="medium"),
                                           "valor": st.column_config.TextColumn("Valor", width="medium"),
                                           "fonte": st.column_config.TextColumn("Fonte (vazio = PREMISSA)", width="large")})
        c_ed, erros = CC.remontar(c, df.fillna("").to_dict("records"))
        for e in erros:
            st.error(e)
        val = CC.validar(c_ed)
        for p in val["problemas"]:
            st.warning(p)
        st.caption(f"{len(val['sem_fonte'])} de {len(df)} valores sem fonte informada (PREMISSA).")
        if c.get("fontes"):
            with st.expander("Fontes gerais do caso"):
                st.json(c["fontes"])

    with t_med:
        meta = st.number_input("Meta de DTT na barra (%)", 0.5, 20.0, float((c.get("meta") or {}).get("THDv_pct", 5.0)), 0.5,
                               help="Meta do cliente ou do limite normativo aplicado; usada para ordenar as alternativas.")
        st.caption("Valores medidos por fase na barra (o ponto da medição). Grandezas que a simulação compara: THDv, V5, I5, THDi, V1, I1.")
        dm = st.data_editor(pd.DataFrame(_medicao_linhas(c) or [dict(grandeza="THDv", fase="A", medido=None)]), num_rows="dynamic",
                            use_container_width=True, hide_index=True, key=f"est_med_{ver}",
                            column_config={"grandeza": st.column_config.SelectboxColumn("Grandeza", options=["THDv", "V5", "I5", "THDi", "V1", "I1"]),
                                           "fase": st.column_config.SelectboxColumn("Fase", options=list(FASES)),
                                           "medido": st.column_config.NumberColumn("Medido", format="%.2f")})
        c_ed["meta"] = dict(THDv_pct=meta)
        med = {}
        for l in dm.dropna(subset=["medido"]).to_dict("records"):
            if l.get("grandeza") and l.get("fase"):
                med.setdefault(l["grandeza"], {})[l["fase"]] = float(l["medido"])
        # tensão por banda de 500 Hz, por fase ({"A": {2000: V, ...}, ...}): opcional e editável
        _b0 = (c.get("medicao") or {}).get("bandas_V")
        _b0 = {k: d for k, d in _b0.items() if k in FASES and isinstance(d, dict)} if isinstance(_b0, dict) else {}
        _lb = [dict(inicio_Hz=lo, **{k: next((float(v) for q, v in _b0.get(k, {}).items() if int(q) == lo), None) for k in FASES})
               for lo in sorted({int(q) for d in _b0.values() for q in d})]
        with st.expander("Tensão medida por banda de 500 Hz (opcional)", expanded=False):
            st.caption("Início da banda em Hz (ex.: 2000 = 2,0 a 2,5 kHz) e a tensão fase-neutro eficaz da banda, em V. Só com registro de "
                       "forma de onda com amostragem suficiente para a faixa.")
            db = st.data_editor(pd.DataFrame(_lb or [dict(inicio_Hz=None, A=None, B=None, C=None)]), num_rows="dynamic", use_container_width=True,
                                hide_index=True, key=f"est_bandas_{ver}",
                                column_config={"inicio_Hz": st.column_config.NumberColumn("Início da banda (Hz)", min_value=1500, max_value=13500, step=500, format="%d"),
                                               **{k: st.column_config.NumberColumn(f"Fase {k} (V)", min_value=0.0, format="%.2f") for k in FASES}})
        _bd = {}
        for l in db.dropna(subset=["inicio_Hz"]).to_dict("records"):
            for k in FASES:
                if l.get(k) is not None and not pd.isna(l[k]):
                    _bd.setdefault(k, {})[int(l["inicio_Hz"])] = float(l[k])
        if _bd:
            med["bandas_V"] = _bd
        c_ed["medicao"] = med
        c_ed.pop("validacao", None)                     # a comparação passa a usar a medição editada + a simulação desta sessão

    with t_alt:
        pas, atv = CC.alternativas_em_linhas(c)
        st.markdown("**Filtros passivos** – um ramo por linha; ramos com o mesmo nome de alternativa formam um filtro.")
        st.caption("h = ordem de sintonia (ex.: 4,8 para a 5ª). q = fator de qualidade do reator (sintonizado) ou R/Xn do resistor em "
                   "paralelo com o reator (passa_alta = amortecido de 2ª ordem, IEEE 1531).")
        dp = st.data_editor(pd.DataFrame(pas or [dict(alternativa="", kvar=None, h=None, q=50.0, tipo="sintonizado")]), num_rows="dynamic",
                            use_container_width=True, hide_index=True, key=f"est_pas_{ver}",
                            column_config={"tipo": st.column_config.SelectboxColumn("Tipo", options=["sintonizado", "passa_alta"]),
                                           "kvar": st.column_config.NumberColumn("kvar"), "h": st.column_config.NumberColumn("h", format="%.2f"),
                                           "q": st.column_config.NumberColumn("q", format="%.1f")})
        st.markdown("**Filtros ativos (AHF / SVG)** – uma alternativa por linha. O mesmo nome de um passivo acima forma um híbrido.")
        st.caption("fs, níveis e Vdc do módulo são do fabricante; o que não estiver no manual é PREMISSA. hmax = maior ordem compensada; "
                   "g_tensao_s = modo resistor harmônico (S por fase). Modelo do filtro: referencia = ideal (padrão); completo = conversor e controle digital.")
        da = st.data_editor(pd.DataFrame(atv or [dict(alternativa="", n_mod=None, I_mod=None, fs=None, niveis=None, Vdc_ahf=None, hmax=None,
                                                      g_tensao_s=None, comp_harm=None, comp_reativo=None, modelo_ahf=None)]), num_rows="dynamic",
                            use_container_width=True, hide_index=True, key=f"est_atv_{ver}",
                            column_config={"modelo_ahf": st.column_config.SelectboxColumn("Modelo do filtro", options=["referencia", "completo"])})
        c_ed["alternativas"] = CC.alternativas_de_linhas(c, dp.to_dict("records"), da.to_dict("records"))
        st.caption(f"{len(c_ed['alternativas'])} alternativa(s): " + ", ".join(c_ed["alternativas"]) if c_ed["alternativas"] else "Nenhuma alternativa.")

    with t_sim:
        alts = list(c_ed.get("alternativas") or {})
        s1, s2 = st.columns([3, 1])
        sel = s1.multiselect("O que simular", ["sem_filtro"] + alts, default=["sem_filtro"],
                             help="Cada item é uma rodada do ATP (1 a 3 minutos; AHF leva mais).")
        n_drv = s2.number_input("Inversores em operação", 1, 50, int(c_ed["cargas"]["inversores"].get("n", 1)))
        pasta = os.path.join(pasta_saida, "_estudos_rede", CC.slug(c_ed.get("nome", st.session_state["est_nome"])))
        st.caption(f"Arquivos do ATP em: {pasta}")
        if st.button("▶ Simular no ATP", type="primary", disabled=bool(val["problemas"] and any("falta" in p for p in val["problemas"]))):
            res = st.session_state.setdefault("est_res", {}).setdefault(st.session_state["est_nome"], {})
            barra = st.progress(0.0)
            for i, rot in enumerate(sel):
                barra.progress(i / len(sel), f"ATP: {rot}")
                try:
                    o = CC.simular(c_ed, None if rot == "sem_filtro" else rot, pasta, rotulo=rot, n_drv=n_drv, log=lambda *a: None)
                    res[rot] = dict(n_drv=int(n_drv), fases={k: {g: v for g, v in o["fases"][k].items() if g != "bandas_V"} for k in FASES},
                                    bandas_A=o["fases"]["A"]["bandas_V"], atpdraw=o.get("atpdraw") or [], regime=(o.get("regime") or {}).get("ok", True),
                                    satura=(o.get("conferencias") or {}).get("modulacao_saturada_pct"))
                except Exception as e:                      # noqa: BLE001 – mostra a falha do ATP e segue para a próxima alternativa
                    st.error(f"{rot}: {e}")
            barra.progress(1.0, "Concluído")
        res = (st.session_state.get("est_res") or {}).get(st.session_state["est_nome"]) or {}
        if res:
            meta = c_ed["meta"]["THDv_pct"]
            lin = []
            for rot, r in res.items():
                thd = [r["fases"][k]["THDv"] for k in FASES]
                lin.append({"Alternativa": rot, "Inversores": r["n_drv"], "DTT A (%)": round(thd[0], 2), "DTT B (%)": round(thd[1], 2),
                            "DTT C (%)": round(thd[2], 2), "Pior fase (%)": round(max(thd), 2), "V5 A (%)": round(r["fases"]["A"]["V5"], 2),
                            "2,0–2,5 kHz A (V)": round(r["bandas_A"].get(2000, 0.0), 2), f"Atende {meta:g} %": "sim" if max(thd) <= meta else "não"})
            _sr = [rot for rot, r in res.items() if not r.get("regime", True)]
            if _sr:
                st.warning("Simulação sem regime permanente (corrente ainda variando): não usar o resultado de " + ", ".join(_sr) + ".")
            _st = [f"{rot} {r['satura']:.1f} %".replace(".", ",") for rot, r in res.items() if (r.get("satura") or 0) >= 5]
            if _st:
                st.warning("Tensão do conversor no limite em parte do tempo (modulação saturada): " + "; ".join(_st)
                           + ". Resultado sensível à tensão CC e ao indutor do filtro.")
            _des = [a for r in res.values() for a in r.get("atpdraw") or []]
            if _des:
                import telas_atpdraw as _TD
                _TD.botao("estudo", arquivos=_des)
            st.markdown("**Alternativas ordenadas pela pior fase**")
            st.dataframe(pd.DataFrame(lin).sort_values("Pior fase (%)"), hide_index=True, use_container_width=True)
            if "sem_filtro" in res and c_ed.get("medicao"):
                cmp = CC.comparar_medicao(c_ed, res["sem_filtro"]["fases"])
                if cmp:
                    st.markdown("**Sem filtro: simulado × medido** (calibração do modelo)")
                    st.dataframe(pd.DataFrame(cmp), hide_index=True, use_container_width=True)
            st.bar_chart(pd.DataFrame({rot: r["bandas_A"] for rot, r in res.items()}).rename(index=lambda f: f / 1000),
                         x_label="Banda de 500 Hz (kHz, início)", y_label="Tensão fase A (V)", stack=False)
            c_ed["resultados"] = {rot: dict(n_drv=r["n_drv"], THDv_pct={k: round(r["fases"][k]["THDv"], 2) for k in FASES})
                                  for rot, r in res.items()}

    with t_cal:                                             # executado depois das outras abas: c_ed já tem todas as edições
        st.caption("Dois passos, os dois opcionais. O que sair daqui é ajuste à medição (PREMISSA ajustada), não dado de placa; "
                   "a fonte de cada parâmetro aplicado fica registrada no caso.")
        st.markdown("**A. Impedância da rede e tensão de fundo (Thévenin medido)**")
        st.caption("Precisa de formas de onda com a carga em duas etapas (ex.: 2 e 3 inversores). Z_h = −ΔV_h/ΔI_h entre as etapas; "
                   "a leitura do arquivo usa a PlataformaQEE.")
        arq = st.text_input("Arquivo do analisador com formas de onda (.ddbx e os demais que a PlataformaQEE lê)", key="est_arq_ondas")
        if st.button("Ler formas de onda", disabled=not arq):
            try:
                with st.spinner("Lendo as capturas…"):
                    st.session_state["est_W"] = EC.ler_capturas(arq.strip().strip('"'))
            except Exception as e:                          # noqa: BLE001 – arquivo ilegível: mostra o motivo
                st.error(f"Não foi possível ler: {e}")
        W = st.session_state.get("est_W")
        if W:
            et = EC.etapas_por_corrente(W)
            st.dataframe(pd.DataFrame([dict(etapa=i + 1, I1_A=round(e["I1_A"]), capturas=len(e["indices"])) for i, e in enumerate(et)]),
                         hide_index=True)
            if len(et) < 2:
                st.warning("A medição tem uma só etapa de carga: não dá para separar a rede da carga por este método.")
            else:
                k1, k2 = st.columns(2)
                ea = k1.selectbox("Etapa de menor carga", range(1, len(et) + 1), index=len(et) - 2)
                eb = k2.selectbox("Etapa de maior carga", range(1, len(et) + 1), index=len(et) - 1)
                if ea != eb:
                    th = EC.thevenin(W, et[ea - 1]["indices"], et[eb - 1]["indices"], f1=float(c_ed["rede"].get("f1", 60.0)))
                    st.dataframe(pd.DataFrame([dict(fase=p_, h=h, R_mohm=round(d["R_ohm"] * 1e3, 2), X_mohm=round(d["X_ohm"] * 1e3, 2),
                                                    L_uH=round(d["L_uH"], 1), V_fundo_pct=round(d["Vfundo_pct"], 2),
                                                    V_fundo_graus=round(d["Vfundo_graus"]))
                                               for p_ in FASES for h, d in th.get(p_, {}).items() if h != "n_capturas"]),
                                 hide_index=True, use_container_width=True, height=260)
                    mod = EC.thevenin_para_modelo(th, c_ed)
                    st.write("Proposta para o modelo:", {"fase_tr": mod["fase_tr"], "v_fundo": mod["v_fundo"]},
                             f"(indutância nominal do modelo {mod['L_modelo_nominal_uH']} µH; medida por fase "
                             f"{ {k: round(v, 1) for k, v in mod['L_medida_uH'].items()} } µH)")
                    if st.button("Aplicar o Thévenin medido ao caso"):
                        st.session_state["est_caso"] = EC.aplicar(
                            c_ed, dict(fase_tr=mod["fase_tr"], v_fundo=mod["v_fundo"]),
                            dict(tipo="thevenin", arquivo=os.path.basename(arq), etapas_A=[round(et[ea - 1]["I1_A"]), round(et[eb - 1]["I1_A"])]),
                            origem=f"Thévenin medido entre duas etapas de carga ({os.path.basename(arq)})")
                        st.session_state["est_v"] = ver + 1
                        st.rerun()
        st.markdown("**B. Parâmetros sem dado de placa (varredura no ATP)**")
        st.caption("Cada combinação é uma rodada do ATP sem filtro, comparada com a medição da aba 2 (THDv, V5, I5, THDi). "
                   "Valores separados por ponto e vírgula. Exemplos: C_mt_nf (capacitância da MT, nF), ldc_pct (indutor CC, %), "
                   "C_dc_uf_kw (capacitor CC, µF/kW).")
        dg = st.data_editor(pd.DataFrame([dict(parametro="C_mt_nf", valores="0; 100; 200; 400"), dict(parametro="ldc_pct", valores="1,5; 3; 5")]),
                            num_rows="dynamic", hide_index=True, use_container_width=True, key=f"est_grade_{ver}")
        grade = {}
        for l in dg.fillna("").to_dict("records"):
            try:
                vals = [float(x.replace(",", ".")) for x in str(l["valores"]).split(";") if x.strip()]
            except ValueError:
                st.error(f"{l['parametro']}: valores ilegíveis")
                vals = []
            if str(l["parametro"]).strip() and vals:
                grade[str(l["parametro"]).strip()] = vals
        _gt = st.text_input("…ou escreva a varredura numa linha (substitui a tabela)", key="est_grade_txt",
                            placeholder="C_dc_uf_kw = 40; 50; 60 | deseq_graus = -172; 160",
                            help="Parâmetros separados por |, valores por ponto e vírgula. Vale qualquer parâmetro do modelo da rede.")
        if _gt.strip():
            grade = {}
            for _it in _gt.split("|"):
                _n, _, _v = _it.partition("=")
                try:
                    _vals = [float(x.replace(",", ".")) for x in _v.split(";") if x.strip()]
                except ValueError:
                    st.error(f"{_n.strip()}: valores ilegíveis")
                    _vals = []
                if _n.strip() and _vals:
                    grade[_n.strip()] = _vals
            st.caption("Varredura em uso: " + "; ".join(f"`{k}` = {v}" for k, v in grade.items()))
        n_pts = 1
        for v_ in grade.values():
            n_pts *= len(v_)
        alvo = EC.alvo_do_caso(c_ed)
        tem_alvo = any(alvo.get(g) for g in EC.GRANDEZAS)
        if not tem_alvo:
            st.warning("Preencha a medição na aba 2 para poder calibrar.")
        if st.button(f"▶ Varrer {n_pts} combinações no ATP (≈ {max(1, round(n_pts * 20 / 60))} min)", disabled=not (grade and tem_alvo)):
            pasta_c = os.path.join(pasta_saida, "_estudos_rede", CC.slug(c_ed.get("nome", st.session_state["est_nome"])), "calibracao")
            try:
                with st.spinner("Rodando o ATP…"):
                    st.session_state["est_var"] = EC.varrer(c_ed, grade, pasta_c, alvo=alvo, log=lambda *a: None)
            except Exception as e:                          # noqa: BLE001
                st.error(f"Falha na varredura: {e}")
        var = st.session_state.get("est_var")
        if var:
            st.dataframe(pd.DataFrame([dict(**x["parametros"], erro_pct=x["erro_pct"], **{"erro sem bandas (%)": x.get("erro_sem_bandas_pct")},
                                            **{f"DTT {k} (%)": x["THDv"][k] for k in FASES}, **{f"I1 {k} (A)": (x.get("I1") or {}).get(k) for k in FASES})
                                       for x in var]), hide_index=True, use_container_width=True)
            st.caption("erro_pct = erro relativo eficaz contra a medição, com as bandas de alta frequência; 'erro sem bandas' deixa só THDv, V5, I5, "
                       "THDi, V1 e I1 por fase – use esta coluna para parâmetros de baixa ordem (barramento CC, desequilíbrio, cabos por fase).")
            st.caption("erro_pct = erro relativo eficaz contra a medição. Diferenças pequenas entre linhas significam que a medição "
                       "não distingue aqueles valores: escolha pelo critério físico e registre como PREMISSA.")
            esc_l = st.selectbox("Linha a aplicar", range(len(var)), format_func=lambda i: f"{var[i]['parametros']} – erro {var[i]['erro_pct']} % (sem bandas {var[i].get('erro_sem_bandas_pct')} %)")
            if st.button("Aplicar a linha escolhida ao caso"):
                st.session_state["est_caso"] = EC.aplicar(c_ed, var[esc_l]["parametros"],
                                                          dict(tipo="varredura", grade=grade, resultado=var[:10]))
                st.session_state["est_v"] = ver + 1
                st.session_state.pop("est_var", None)
                st.rerun()

    with t_salvar:
        prot = CC.protegido(st.session_state["est_nome"])
        if prot:
            st.info("Este é um caso de referência: salve as alterações com outro nome.")
        nome = st.text_input("Nome do arquivo do caso", "" if prot else st.session_state["est_nome"], key=f"est_salvar_{ver}")
        c_ed["nome"] = st.text_input("Título do caso", c_ed.get("nome", ""), key=f"est_titulo_{ver}")
        if st.button("📄 Gerar o relatório do estudo (DOCX)"):
            res_s = (st.session_state.get("est_res") or {}).get(st.session_state["est_nome"]) or {}
            pasta_r = os.path.join(pasta_saida, "_estudos_rede", CC.slug(c_ed.get("nome", st.session_state["est_nome"])))
            try:
                arq_r = ER.gerar(c_ed, res_s, pasta_r)
                st.success(f"Relatório em {arq_r}")
                st.download_button("Baixar o relatório", open(arq_r, "rb").read(), os.path.basename(arq_r))
            except Exception as e:                          # noqa: BLE001
                st.error(f"Falha ao gerar o relatório: {e}")
        if st.button("💾 Salvar o caso", disabled=not nome or bool(erros)):
            try:
                final = CC.salvar(nome, c_ed, sobrescrever=not prot and CC.slug(nome) == st.session_state["est_nome"])
                st.success(f"Salvo em dados/casos_campo/{final}.yaml")
                _carrega(final)
            except FileExistsError as e:
                st.error(str(e))
