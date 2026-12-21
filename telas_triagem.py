"""Triagem dos arquivos soltos na leitura (v1.43.0) – usada pelo filtro ativo e pelos bancos.

Abre os .zip, mostra os relatórios de QEE encontrados e PERGUNTA qual é o do ponto de ligação (base do dimensionamento) e
quais entram só como apoio; mostra os transformadores citados e pergunta qual alimenta o ponto. O resultado vai para a IA
como comando do engenheiro no início do e-mail, com as folhas de desenho em imagem.
"""
import os
import tempfile

import pandas as pd
import streamlit as st


def _fmt(v, casas=0, un=""):
    if v is None:
        return ""
    return (f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")) + un


def triagem(arquivos, chave):
    """arquivos: lista do st.file_uploader. Devolve dict(caminhos, nota, trafo_kva, resumo) – caminhos já com os .zip abertos,
    só os relatórios escolhidos e as folhas de desenho em imagem. Sem arquivos devolve caminhos vazios."""
    from fsen import triagem as T
    vazio = dict(caminhos=[], nota="", trafo_kva=None, resumo=[])
    if not arquivos:
        st.session_state.pop(f"tri_{chave}", None)
        return vazio
    assinatura = tuple((f.name, f.size) for f in arquivos)
    tri = st.session_state.get(f"tri_{chave}")
    if not tri or tri.get("assinatura") != assinatura:
        tmp = tempfile.mkdtemp(prefix="fsen_tri_")
        cams = []
        for f in arquivos:
            c = os.path.join(tmp, T._seguro(f.name))
            with open(c, "wb") as fh:
                fh.write(f.getbuffer())
            cams.append(c)
        with st.spinner("Abrindo os .zip e separando relatórios de QEE, transformadores e desenhos..."):
            arqs, notas, fora = T.expandir(cams, os.path.join(tmp, "_zip"))
            cl = T.classificar(arqs, tmp)
        tri = dict(assinatura=assinatura, arquivos=arqs, notas=notas, fora=[os.path.basename(x) for x in fora],
                   qee=cl["qee"], trafos=cl["trafos"], desenhos=cl["desenhos"], imagens=cl["imagens_desenho"])
        st.session_state[f"tri_{chave}"] = tri

    qee, trs = tri["qee"], tri["trafos"]
    st.markdown("##### Triagem dos arquivos")
    for n in tri["notas"]:
        st.caption("📦 " + n)
    if tri["desenhos"]:
        st.caption(f"📐 {len(tri['desenhos'])} folha(s) de desenho ({', '.join(os.path.basename(d) for d in tri['desenhos'])}) "
                   + ("vão também em imagem para a IA ler o texto de CAD (kVA, tensão, disjuntores)." if tri["imagens"]
                      else "– PyMuPDF não instalado: a IA recebe o PDF, mas texto de CAD em traços pode não ser lido."))

    base, apoio = None, []
    if qee:
        st.dataframe(pd.DataFrame([{
            "Relatório": q["arquivo"], "Ponto medido": q["ponto"], "Papel provável": T.PAPEL_TXT.get(q["papel"], q["papel"]),
            "Período": q["periodo"], "I máx (A)": _fmt(q["i_max_a"]), "P máx (kW)": _fmt(q["p_max_kw"]),
            "THDi máx (%)": _fmt(q["thdi_pct"], 1), "THDv máx (%)": _fmt(q["thdv_pct"], 1),
            "Trafo (kVA)": _fmt(q["trafo_kva"])} for q in qee]), hide_index=True)
        nomes = [q["arquivo"] for q in qee]
        sug = T.base_sugerida(qee)
        if len(qee) >= 2:
            base = st.selectbox("Relatório de QEE do ponto de ligação (base do dimensionamento)", nomes,
                                index=nomes.index(sug) if sug in nomes else 0, key=f"tri_base_{chave}",
                                help="O equipamento é dimensionado com os números DESTE relatório (demanda, FP, harmônicas, "
                                     "desequilíbrio). Escolha a medição feita na barra onde ele será ligado (secundário do trafo, "
                                     "QGBT). Sugestão: o relatório da barra/trafo.")
            outros = [n for n in nomes if n != base]
            apoio = st.multiselect("Relatórios de apoio (só referência, não somam com o ponto de ligação)", outros, default=outros,
                                   key=f"tri_apoio_{chave}",
                                   help="Medições de cada carga (espectro por máquina, para projetar mais cargas ligadas) e da "
                                        "entrada/PAC (conferência da IEEE 519). Desmarque os que não têm relação com o ponto.")
            st.caption("A IA recebe o relatório base e os de apoio marcados; os desmarcados não são enviados.")
        else:
            base = nomes[0]
            st.caption(f"Um relatório de QEE: **{base}** – usado como ponto de ligação.")

    trafo = None
    if trs:
        q_base = next((q for q in qee if q["arquivo"] == base), None)
        sug = T.trafo_sugerido(trs, q_base)
        if len(trs) >= 2:
            ops = [None] + [t["id"] for t in trs]
            rot = {None: "A IA identifica pelos documentos"}
            rot.update({t["id"]: t["rotulo"] for t in trs})
            esc = st.selectbox("Transformador que alimenta o ponto de ligação", ops, index=ops.index(sug) if sug in ops else 0,
                               format_func=lambda i: rot[i], key=f"tri_trafo_{chave}",
                               help="Vários transformadores aparecem nos documentos (planta, unifilar, relatórios). Escolha o que "
                                    "alimenta a barra do equipamento: o kVA e a impedância entram no curto-circuito e na IEEE 519. "
                                    "Sugestão: o citado no relatório base.")
            trafo = next((t for t in trs if t["id"] == esc), None)
        else:
            trafo = trs[0]
            st.caption(f"Transformador encontrado: **{trafo['rotulo']}**.")
        if trafo and not trafo.get("kva"):
            st.warning(f"{trafo['rotulo']}: a potência não está no texto dos documentos – a IA tenta ler no unifilar em imagem; "
                       "confira o kVA em '1. Rede' depois da leitura.")

    usar = set(tri["arquivos"])
    if len(qee) >= 2:
        fora_q = {q["caminho"] for q in qee if q["arquivo"] != base and q["arquivo"] not in apoio}
        usar -= fora_q
    caminhos = [c for c in tri["arquivos"] if c in usar] + list(tri["imagens"])
    q_b = next((q for q in qee if q["arquivo"] == base), None)
    esp = []
    if q_b and q_b["caminho"].lower().endswith(".pdf"):          # gráfico do espectro do relatório base em imagem
        cache = tri.setdefault("espectro", {})
        if base not in cache:
            cache[base] = T.paginas_espectro(q_b["caminho"], os.path.join(os.path.dirname(q_b["caminho"]), "_espectro"))
        esp = cache[base]
        caminhos += esp
    nota = T.nota_engenheiro(base if len(qee) >= 2 or trafo else None, apoio, trafo, qee)
    if tri["imagens"]:
        nota += ("\nFolhas de desenho também em IMAGEM (" + ", ".join(os.path.basename(i) for i in tri["imagens"]) + "): o texto "
                 "de CAD (kVA e tensão do trafo, disjuntores, cargas) só aparece nelas – abra e leia.")
    if esp:
        nota += ("\nPáginas com os GRÁFICOS de harmônicas do relatório base em imagem (" + ", ".join(os.path.basename(e) for e in esp)
                 + "): leia nelas o espectro por ordem no MOMENTO DE MAIOR CORRENTE (barras em % da fundamental) e o THDi com carga.")
    resumo = [f"Relatório base: {base}"] if base else []
    if trafo:
        resumo.append(f"Transformador: {trafo['rotulo']}")
    return dict(caminhos=caminhos, nota=nota, trafo_kva=(trafo or {}).get("kva"), resumo=resumo)
