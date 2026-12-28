"""Tela "Estudo de rede" (v1.62.0) – banco de casos de campo editável, lado da rede (banco sintonizado/amortecido, AHF, SVG).

Uso interno dos engenheiros: tudo o que o modelo ATP usa aparece em tabela e pode ser alterado, com a fonte de cada valor
(sem fonte = PREMISSA). O motor é fsen/casos_campo.py (carregar, duplicar, salvar, simular) sobre fsen/atp_ativo.py.
"""
import os

import pandas as pd
import streamlit as st

from fsen import casos_campo as CC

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
    t_dados, t_med, t_alt, t_sim, t_salvar = st.tabs(["1 Rede, cargas e modelo", "2 Medição e meta", "3 Alternativas de filtro",
                                                     "4 Simular e comparar", "5 Salvar"])

    with t_dados:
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
                   "g_tensao_s = modo resistor harmônico (S por fase).")
        da = st.data_editor(pd.DataFrame(atv or [dict(alternativa="", n_mod=None, I_mod=None, fs=None, niveis=None, Vdc_ahf=None, hmax=None,
                                                      g_tensao_s=None, comp_harm=None, comp_reativo=None)]), num_rows="dynamic",
                            use_container_width=True, hide_index=True, key=f"est_atv_{ver}")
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
                                    bandas_A=o["fases"]["A"]["bandas_V"])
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

    with t_salvar:
        prot = CC.protegido(st.session_state["est_nome"])
        if prot:
            st.info("Este é um caso de referência: salve as alterações com outro nome.")
        nome = st.text_input("Nome do arquivo do caso", "" if prot else st.session_state["est_nome"], key=f"est_salvar_{ver}")
        c_ed["nome"] = st.text_input("Título do caso", c_ed.get("nome", ""), key=f"est_titulo_{ver}")
        if st.button("💾 Salvar o caso", disabled=not nome or bool(erros)):
            try:
                final = CC.salvar(nome, c_ed, sobrescrever=not prot and CC.slug(nome) == st.session_state["est_nome"])
                st.success(f"Salvo em dados/casos_campo/{final}.yaml")
                _carrega(final)
            except FileExistsError as e:
                st.error(str(e))
