"""Tela: Condução avançada (v1.64.0, REQ-INT-006 e REQ-USO-006).

A plataforma mostra a situação dos dados que reconheceu na pasta (medição, unifilar, estudo de proteção) e o caminho de cálculo
para o tipo de filtro. O engenheiro troca qualquer item, a lista de casos e as regras (critérios e faixas) aqui mesmo, sem pedir
alteração de código. Tudo o que ele muda fica gravado com data e motivo.
"""
import os

import pandas as pd
import streamlit as st

from fsen import situacao_dados as SD

ROT_TIPO = dict(senoidal="Filtro senoidal", banco="Banco dessintonizado", sintonizado="Filtro sintonizado", amortecido="Filtro amortecido",
                ahf="Filtro ativo (AHF)", svg="Gerador estático (SVG)", hibrido="Híbrido (passivo + ativo)")
SITUACOES = ["MEDIDO", "CALCULADO", "ESTIMADO", "CATÁLOGO", "CONFIRMADO", "PREMISSA"]


def _mostrar_situacao(sit):
    m = sit["medicao"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Medição", {"ondas": "com formas de onda", "analisador": "sem formas de onda", "pdf": "só PDF", "planilha": "só planilha/TXT",
                          "nenhuma": "não há"}[m["nivel"]])
    c2.metric("Diagrama unifilar", "sim" if sit["unifilar"]["tem"] else "não")
    c3.metric("Estudo de proteção", "sim" if sit["protecao"]["tem"] else "não")
    c4.metric("PlataformaQEE", "instalada" if sit.get("qee_instalada") else "não instalada")
    for a in sit.get("avisos") or []:
        st.warning(a)
    with st.expander("Arquivos reconhecidos"):
        for rot, lst in (("Arquivos do analisador", m["arquivos_analisador"]), ("Relatórios de medição em PDF", m["relatorios_pdf"]),
                         ("Planilhas e textos de medição", m["planilhas"]), ("Desenhos", sit["unifilar"]["arquivos"]),
                         ("Estudos de proteção", sit["protecao"]["ptw"] + sit["protecao"]["modelos"])):
            if lst:
                st.markdown(f"**{rot}**\n" + "\n".join("- " + os.path.relpath(x, sit["pasta"]) if sit.get("pasta") else "- " + x for x in lst[:25]))


def tela_conducao(pasta_saida=None):
    st.title("Condução avançada")
    st.caption("A plataforma reconhece o que há na pasta e propõe o caminho. Você corrige o que quiser aqui: situação de cada dado, casos a "
               "rodar, critérios e faixas. Vale para todos os tipos de filtro.")
    ss = st.session_state
    tipo = st.selectbox("Tipo de filtro", list(SD.TIPOS), format_func=ROT_TIPO.get, key="cond_tipo")
    modo = st.radio("Situação dos dados", ["Reconhecer uma pasta", "Informar à mão"], horizontal=True, key="cond_modo")
    if modo == "Reconhecer uma pasta":
        pasta = st.text_input("Pasta do cliente (só leitura)", key="cond_pasta")
        ler = st.checkbox("Abrir os arquivos do analisador e contar as formas de onda (demora)", key="cond_ler")
        if st.button("Reconhecer", key="cond_rec") and pasta:
            if not os.path.isdir(pasta):
                st.error("Pasta não encontrada.")
            else:
                with st.spinner("Lendo a pasta..."):
                    ss["cond_sit"] = SD.reconhecer(pasta, ler_ondas=ler)
                    ss["cond_dec"] = (SD.carregar(_trab(pasta, pasta_saida)).get("decisoes") or {})
    else:
        c = st.columns(3)
        med = c[0].selectbox("Medição", list(SD.NIVEIS_MEDICAO), format_func=SD.NIVEIS_MEDICAO.get, key="cond_m_med")
        unif = c[1].checkbox("Tem diagrama unifilar", key="cond_m_unif")
        prot = c[1].checkbox("Tem estudo de proteção", key="cond_m_prot")
        ident = c[2].checkbox("Rede identificada pelas formas de onda", key="cond_m_ident", disabled=med != "ondas")
        inv = c[2].checkbox("Inversores com manual (código completo)", key="cond_m_inv")
        ss["cond_sit"] = SD.situacao_manual(med, unif, prot, True, ident and med == "ondas", inv)
        ss.setdefault("cond_dec", {})
    sit = ss.get("cond_sit")
    if not sit:
        st.info("Escolha a pasta e clique em Reconhecer, ou informe a situação à mão.")
        _regras()
        return
    if modo == "Reconhecer uma pasta":
        c = st.columns(2)
        sit["rede_identificada"] = c[0].checkbox("Rede já identificada pelas formas de onda", value=bool(sit.get("rede_identificada")), key="cond_ident")
        sit["inversor_manual"] = c[1].checkbox("Inversores com manual (código completo)", value=bool(sit.get("inversor_manual")), key="cond_inv")
    _mostrar_situacao(sit)
    dec = ss.setdefault("cond_dec", {})
    cam = SD.caminho(sit, tipo, dec)
    st.subheader(f"Caminho – {ROT_TIPO[tipo]}")
    {"A": st.success, "B": st.warning, "C": st.warning}[cam["nivel"]](
        f"Nível {cam['nivel']} de dados · situação máxima do resultado: {cam['situacao_maxima']}"
        + (" · resultado em faixa (pior e melhor caso)" if cam["resultado_em_faixa"] else ""))
    st.markdown("\n".join(f"{i}. {p}" for i, p in enumerate(cam["passos"], 1)))
    st.markdown("**De onde sai cada dado** – edite a situação, a fonte e escreva o motivo; a linha editada passa a valer como decisão sua.")
    df = pd.DataFrame([{"Dado": x["nome"], "Situação": x["situacao"], "Fonte": x["fonte"], "Observação": x["obs"], "Quem decidiu": x["origem"],
                        "Motivo da mudança": x.get("motivo", "")} for x in cam["itens"]])
    ed = st.data_editor(df, hide_index=True, disabled=["Dado", "Quem decidiu"], key=f"cond_ed_{tipo}",
                        column_config={"Situação": st.column_config.SelectboxColumn(options=SITUACOES)})
    casos_txt = st.text_input("Casos a rodar além do caso de projeto (separados por vírgula)", ", ".join(cam["casos"]), key=f"cond_casos_{tipo}")
    motivo_casos = st.text_input("Motivo, se mudou a lista de casos", key=f"cond_mot_{tipo}")
    c = st.columns(3)
    if c[0].button("Aplicar minhas mudanças", key="cond_apl"):
        novo, falta = dict(dec), []
        for x, (_, lin) in zip(cam["itens"], ed.iterrows()):
            if lin["Situação"] != x["situacao"] or lin["Fonte"] != x["fonte"] or lin["Observação"] != x["obs"]:
                if not str(lin["Motivo da mudança"] or "").strip():
                    falta.append(x["nome"])
                    continue
                novo = SD.decidir(novo, x["item"], str(lin["Motivo da mudança"]).strip(), situacao=lin["Situação"], fonte=lin["Fonte"], obs=lin["Observação"])
        lista = [k.strip() for k in casos_txt.split(",") if k.strip()]
        if lista != cam["casos"]:
            if motivo_casos.strip():
                novo = SD.decidir(novo, "casos", motivo_casos.strip(), lista=lista)
            else:
                falta.append("lista de casos")
        if falta:
            st.error("Escreva o motivo da mudança em: " + ", ".join(falta))
        else:
            ss["cond_dec"] = novo
            st.rerun()
    if c[1].button("Voltar ao que a plataforma reconheceu", key="cond_volta"):
        ss["cond_dec"] = {}
        st.rerun()
    if c[2].button("Gravar no projeto", key="cond_grava"):
        arq = SD.gravar(_trab(sit.get("pasta") or "", pasta_saida), sit, dec, tipo)
        st.success(f"Gravado em {arq}")
    if dec:
        st.markdown("**Decisões suas em vigor**\n" + "\n".join(
            f"- {SD.NOMES.get(k, k)}: {v.get('situacao') or ', '.join(v.get('lista') or [])} – {v['motivo']} ({v['data']})" for k, v in dec.items()))
    if cam["pedir"]:
        st.markdown("**Dados a pedir ao cliente ou à concessionária**\n" + "\n".join("- " + p for p in cam["pedir"]))
    _regras()


def _trab(pasta, pasta_saida):
    """Pasta de trabalho da condução: nunca dentro da pasta do cliente."""
    base = pasta_saida or os.path.join(SD.RAIZ, "gestao", "saida")
    nome = os.path.basename(os.path.normpath(pasta)) or "manual"
    return os.path.join(base, "conducao", nome)


def _regras():
    with st.expander("Regras: critérios, faixas e casos (valem para todos os projetos)"):
        r = SD.regras()
        st.caption("Critério para aceitar a impedância medida de uma ordem; faixas usadas quando o dado não é medido; casos rodados sozinhos. "
                   "Os valores de norma estão marcados no arquivo como 'conferir no texto'.")
        c = st.columns(2)
        idf = c[0].data_editor(pd.DataFrame([{"Critério": k, "Valor": float(v)} for k, v in r["identificacao"].items()]), hide_index=True,
                               disabled=["Critério"], key="cond_r_id")
        fx = {k: v for k, v in r["faixas"].items() if k != "fundo_pct"}
        fdf = c[1].data_editor(pd.DataFrame([{"Faixa": k, "Valor": float(v)} for k, v in fx.items()]), hide_index=True, disabled=["Faixa"], key="cond_r_fx")
        fundo = st.data_editor(pd.DataFrame([{"Ordem": int(h), "Fundo (%)": float(v)} for h, v in r["faixas"]["fundo_pct"].items()]), hide_index=True,
                               num_rows="dynamic", key="cond_r_fundo")
        cdf = st.data_editor(pd.DataFrame([{"Dado não medido": k, "Casos": ", ".join(v)} for k, v in r["casos"].items()]), hide_index=True,
                             disabled=["Dado não medido"], key="cond_r_casos")
        ndf = st.data_editor(pd.DataFrame([{"Tipo de filtro": k, "O que precisa saber": ", ".join(v)} for k, v in r["necessidades"].items()]),
                             hide_index=True, disabled=["Tipo de filtro"], key="cond_r_nec")
        st.caption("Nomes aceitos em 'O que precisa saber': " + ", ".join(SD.NOMES))
        if st.button("Gravar as regras", key="cond_r_grava"):
            r["identificacao"] = {l["Critério"]: float(l["Valor"]) for _, l in idf.iterrows()}
            r["faixas"] = {l["Faixa"]: float(l["Valor"]) for _, l in fdf.iterrows()}
            r["faixas"]["fundo_pct"] = {int(l["Ordem"]): float(l["Fundo (%)"]) for _, l in fundo.dropna().iterrows()}
            r["casos"] = {l["Dado não medido"]: [k.strip() for k in str(l["Casos"]).split(",") if k.strip()] for _, l in cdf.iterrows()}
            nec = {l["Tipo de filtro"]: [k.strip() for k in str(l["O que precisa saber"]).split(",") if k.strip()] for _, l in ndf.iterrows()}
            ruim = sorted({k for v in nec.values() for k in v if k not in SD.NOMES})
            if ruim:
                st.error("Nome não reconhecido: " + ", ".join(ruim))
            else:
                r["necessidades"] = nec
                st.success(f"Regras gravadas em {SD.gravar_regras(r)} (a versão anterior ficou guardada ao lado).")
