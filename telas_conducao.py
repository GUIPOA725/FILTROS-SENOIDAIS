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


COR = {"MEDIDO": "🟢", "CATÁLOGO": "🟢", "CONFIRMADO": "🟢", "CALCULADO": "🟡", "ESTIMADO": "🟡", "PREMISSA": "🟠"}
CASOS_TXT = {"Rz": "Rede mais firme: impedância do trafo menor (tolerância para baixo)",
             "Rw": "Rede mais fraca: impedância do trafo maior (tolerância e reatância real acima da placa)",
             "Rh": "Rede já distorcida: fundo de tensão no nível de planejamento",
             "Ru": "Tensão desequilibrada entre as fases",
             "P0": "Inversores sem reator de entrada (condição de compra)",
             "P3": "Inversores com reator de entrada de 3 %", "Rd": "Capacitor CC dos inversores menor",
             "Rf": "Filtro ativo chaveando na metade da frequência", "R2": "Conversor do filtro em 2 níveis"}


def _mostrar_situacao(sit):
    m = sit["medicao"]
    tem = lambda ok, sim, nao: f"🟢 {sim}" if ok else f"🟠 {nao}"
    c1, c2 = st.columns(2)
    c1.markdown("**Medição**  \n" + ("🟢 " if m["nivel"] == "ondas" else "🟡 " if m["nivel"] != "nenhuma" else "🟠 ") + SD.NIVEIS_MEDICAO[m["nivel"]]
                + (f" ({m['capturas']} formas de onda)" if m.get("capturas") is not None else ""))
    c1.markdown("**Diagrama unifilar**  \n" + tem(sit["unifilar"]["tem"], "tem", "não tem"))
    c2.markdown("**Estudo de proteção**  \n" + tem(sit["protecao"]["tem"], "tem", "não tem"))
    c2.markdown("**PlataformaQEE neste computador**  \n" + tem(sit.get("qee_instalada"), "instalada", "não instalada"))
    for a in sit.get("avisos") or []:
        st.warning(a)
    with st.expander("Arquivos reconhecidos"):
        for rot, lst in (("Arquivos do analisador", m["arquivos_analisador"]), ("Relatórios de medição em PDF", m["relatorios_pdf"]),
                         ("Planilhas e textos de medição", m["planilhas"]), ("Desenhos", sit["unifilar"]["arquivos"]),
                         ("Estudos de proteção", sit["protecao"]["ptw"] + sit["protecao"]["modelos"])):
            if lst:
                st.markdown(f"**{rot}**\n" + "\n".join("- " + os.path.relpath(x, sit["pasta"]) if sit.get("pasta") else "- " + x for x in lst[:25]))


DO_MENU = dict(senoidal="senoidal", dessintonizado="banco", sintonizado="sintonizado", ativo="ahf")


def tela_conducao(pasta_saida=None, tipo_menu=None):
    st.title("Condução avançada")
    st.caption("A plataforma reconhece o que há na pasta e propõe o caminho. Você corrige o que quiser aqui: situação de cada dado, casos a "
               "rodar, critérios e faixas. Vale para todos os tipos de filtro.")
    ss = st.session_state
    if tipo_menu and ss.get("cond_tipo_menu") != tipo_menu:      # acompanha o tipo escolhido no menu lateral
        ss["cond_tipo_menu"] = tipo_menu
        ss["cond_tipo"] = DO_MENU.get(tipo_menu, "senoidal")
    tipo = st.selectbox("Tipo de filtro deste estudo", list(SD.TIPOS), format_func=ROT_TIPO.get, key="cond_tipo",
                        help="Começa igual ao tipo do menu lateral; aqui dá para escolher também amortecido, SVG e híbrido.")
    modo = st.radio("Situação dos dados", ["Reconhecer uma pasta", "Informar à mão"], horizontal=True, key="cond_modo")
    if modo == "Reconhecer uma pasta":
        from seletor import seletor_pasta
        pasta = seletor_pasta("Pasta do cliente (só leitura)", "cond_pasta_cliente", "")
        colado = st.text_input("…ou cole o caminho da pasta aqui", key="cond_pasta").strip().strip('"')
        if colado:
            pasta = colado
        ler = st.checkbox("Abrir os arquivos do analisador e contar as formas de onda (demora)", key="cond_ler")
        if st.button("Reconhecer", key="cond_rec") and pasta:
            if not os.path.isdir(pasta):
                st.error("Pasta não encontrada.")
            else:
                with st.spinner("Lendo a pasta..."):
                    for k in ("cond_unif", "cond_prot", "cond_ident", "cond_inv"):
                        ss.pop(k, None)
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
        st.caption("Se a plataforma não achou algo que existe (por exemplo, desenho dentro de .zip), marque aqui:")
        c = st.columns(4)
        sit["unifilar"]["tem"] = c[0].checkbox("Tem diagrama unifilar", value=bool(sit["unifilar"]["tem"]), key="cond_unif")
        sit["protecao"]["tem"] = c[1].checkbox("Tem estudo de proteção", value=bool(sit["protecao"]["tem"]), key="cond_prot")
        sit["rede_identificada"] = c[2].checkbox("Rede já identificada pelas formas de onda", value=bool(sit.get("rede_identificada")), key="cond_ident")
        sit["inversor_manual"] = c[3].checkbox("Inversores com manual (código completo)", value=bool(sit.get("inversor_manual")), key="cond_inv")
    _mostrar_situacao(sit)
    dec = ss.setdefault("cond_dec", {})
    cam = SD.caminho(sit, tipo, dec)
    st.subheader(f"Caminho – {ROT_TIPO[tipo]}")
    {"A": st.success, "B": st.warning, "C": st.warning}[cam["nivel"]](
        {"A": "Dados completos: a rede foi medida.", "B": "Há medição da carga, mas a rede não foi medida.",
         "C": "Sem medição: carga e rede são premissas."}[cam["nivel"]]
        + f" O resultado pode ser afirmado até: {cam['situacao_maxima']}."
        + (" Sai em faixa (pior e melhor caso), não em número único." if cam["resultado_em_faixa"] else ""))
    st.markdown("**O que a plataforma vai fazer**\n" + "\n".join(f"{i}. {p[0].upper() + p[1:]}" for i, p in enumerate(cam["passos"], 1)))
    st.markdown("**De onde sai cada dado**  \n🟢 medido ou confirmado · 🟡 calculado ou estimado · 🟠 premissa. "
                "Para mudar, troque a situação ou a fonte na tabela.")
    df = pd.DataFrame([{" ": COR.get(x["situacao"], "🟠") + (" ✏️" if x["origem"] == "engenheiro" else ""), "Dado": x["nome"],
                        "Situação": x["situacao"], "Fonte": x["fonte"]} for x in cam["itens"]])
    ed = st.data_editor(df, hide_index=True, disabled=[" ", "Dado"], key=f"cond_ed_{tipo}_{len(dec)}", use_container_width=True,
                        column_config={"Situação": st.column_config.SelectboxColumn(options=SITUACOES, width="small"),
                                       " ": st.column_config.TextColumn(width="small"), "Fonte": st.column_config.TextColumn(width="large")})
    obs = [f"- {x['nome']}: {x['obs']}" for x in cam["itens"] if x.get("obs")]
    if obs:
        with st.expander("Ressalvas de cada dado"):
            st.markdown("\n".join(obs))
    st.markdown("**Casos que rodam além do caso de projeto** – marque ou desmarque.")
    if tipo in ("ahf", "svg", "hibrido"):
        opc = list(dict.fromkeys(list(CASOS_TXT)[:5] + cam["casos"]))
        lista = [k for k in opc if st.checkbox(f"{CASOS_TXT.get(k, k)}  ({k})", value=k in cam["casos"], key=f"cond_cx_{tipo}_{k}_{len(dec)}")]
    else:
        if not cam["casos"]:
            st.caption("Nenhum caso adicional para este tipo de filtro nesta situação. Se quiser, escreva abaixo.")
        lista = [k.strip() for k in st.text_input("Cenários (separados por vírgula)", ", ".join(cam["casos"]), key=f"cond_casos_{tipo}_{len(dec)}").split(",") if k.strip()]
    mudou = [x["nome"] for x, (_, lin) in zip(cam["itens"], ed.iterrows()) if lin["Situação"] != x["situacao"] or lin["Fonte"] != x["fonte"]]
    if lista != cam["casos"]:
        mudou.append("casos a rodar")
    motivo = ""
    if mudou:
        st.info("Você mudou: " + ", ".join(mudou) + ". Escreva o motivo e clique em Aplicar.")
        motivo = st.text_input("Motivo da mudança (fica gravado com a data)", key=f"cond_mot_{tipo}_{len(dec)}")
    c = st.columns(3)
    if c[0].button("Aplicar minhas mudanças", key="cond_apl", disabled=not mudou, type="primary"):
        if not motivo.strip():
            st.error("Escreva o motivo da mudança.")
        else:
            novo = dict(dec)
            for x, (_, lin) in zip(cam["itens"], ed.iterrows()):
                if lin["Situação"] != x["situacao"] or lin["Fonte"] != x["fonte"]:
                    novo = SD.decidir(novo, x["item"], motivo.strip(), situacao=lin["Situação"], fonte=lin["Fonte"])
            if lista != cam["casos"]:
                novo = SD.decidir(novo, "casos", motivo.strip(), lista=lista)
            ss["cond_dec"] = novo
            st.rerun()
    if c[1].button("Voltar ao que a plataforma reconheceu", key="cond_volta"):
        ss["cond_dec"] = {}
        st.rerun()
    grava = c[2].button("Gravar o estudo", key="cond_grava")
    with st.expander("📂 Onde gravar este estudo", expanded=True):
        from seletor import seletor_pasta as _sel
        destino = _sel("Pasta onde gravar (padrão: pasta de projetos da plataforma)", "cond_destino",
                       pasta_saida or os.path.join(SD.RAIZ, "gestao", "saida"), lembrar_escolha=False)
        _col = st.text_input("…ou cole o caminho aqui", key="cond_destino_txt").strip().strip('"')
        if _col:
            destino = _col
        st.caption("Será gravado em: " + os.path.join(_trab(sit.get("pasta") or "", destino), "conducao.json"))
    if grava:
        if sit.get("pasta") and os.path.abspath(destino).lower().startswith(os.path.abspath(sit["pasta"]).lower()):
            st.error("Essa pasta fica dentro da pasta do cliente, que é só leitura. Escolha outra.")
        else:
            arq = SD.gravar(_trab(sit.get("pasta") or "", destino), sit, dec, tipo)
            st.success(f"Gravado em {arq}")
    if dec:
        st.markdown("**Decisões suas em vigor**\n" + "\n".join(
            f"- ✏️ {SD.NOMES.get(k, 'Casos a rodar' if k == 'casos' else k)}: {v.get('situacao') or ', '.join(v.get('lista') or []) or 'nenhum'} – {v['motivo']} ({v['data']})"
            for k, v in dec.items()))
    if cam["pedir"]:
        st.markdown("**Dados a pedir ao cliente ou à concessionária**\n" + "\n".join("- " + p for p in cam["pedir"]))
    _regras()


def _trab(pasta, pasta_saida):
    """Pasta de trabalho da condução: nunca dentro da pasta do cliente."""
    base = pasta_saida or os.path.join(SD.RAIZ, "gestao", "saida")
    nome = (os.path.basename(os.path.normpath(pasta)) if pasta else "") or "manual"
    return os.path.join(base, "conducao", nome)


def _regras():
    st.divider()
    with st.expander("⚙️ Regras gerais: critérios, faixas e casos (valem para todos os projetos)"):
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
