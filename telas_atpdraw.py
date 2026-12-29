"""Botão "ATPDraw" das telas de filtro (REQ-SIM-009): abre no ATPDraw a rede do estudo, do mesmo deck que o ATP rodou.

Só abre quando o engenheiro clica; a plataforma não comanda o ATPDraw (REQ-SEG-002). Quem manda rodar é o engenheiro, no próprio programa."""
from __future__ import annotations

import os
import subprocess

import streamlit as st

from fsen import atp as _A
from fsen import atpdraw_pacote as _P
from fsen import atpdraw_unifilar as _R


def redes(pasta: str) -> list:
    """Redes do projeto: .xml do ATPDraw já gravados e decks .atp que ainda não têm desenho."""
    xml, atp = [], []
    for r, _d, fs in os.walk(pasta or ""):
        for f in sorted(fs):
            a = os.path.join(r, f)
            if f.lower().endswith(".xml"):
                try:
                    with open(a, encoding="latin-1") as h:
                        if "<project" in h.read(600).lower():
                            xml.append(a)
                except OSError:
                    pass
            elif f.lower().endswith(".atp"):
                atp.append(a)
    com = {os.path.splitext(x)[0].lower() for x in xml}
    return xml + [a for a in atp if os.path.splitext(a)[0].lower() not in com]


def preparar(arq: str) -> str:
    """Devolve o .xml; se só houver o deck, desenha e confere cartão a cartão. Não conferiu = erro, não abre."""
    if arq.lower().endswith(".xml"):
        return arq
    with open(arq, encoding="latin-1") as h:
        texto = h.read()
    xml = os.path.splitext(arq)[0] + ".xml"
    tmp = xml + ".novo"
    try:
        _R.ao_lado(texto, tmp, os.path.splitext(os.path.basename(arq))[0])
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.replace(tmp, xml)
    return xml


def abrir(arq: str) -> str:
    exe = _A._achar("atpdraw", _A.ATPDRAW_PADRAO)
    if not exe:
        raise FileNotFoundError("ATPDraw não encontrado neste PC")
    xml = preparar(arq)
    subprocess.Popen([exe, xml], cwd=os.path.dirname(xml))
    return xml


def botao(chave: str, pasta: str = "", arquivos=None) -> None:
    lista = [a for a in dict.fromkeys(arquivos or []) if os.path.exists(a)] or redes(pasta)
    if not lista or os.name != "nt":
        return
    st.markdown("**ATPDraw**")
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    a = c1.selectbox("Rede para abrir", lista, key=f"atpd_sel_{chave}",
                     format_func=lambda x: os.path.splitext(os.path.basename(x))[0])
    if c2.button("⚡ ATPDraw", key=f"atpd_bt_{chave}", use_container_width=True):
        try:
            st.success(f"Rede aberta no ATPDraw: {os.path.basename(abrir(a))}. Para simular, use o menu ATP do programa.")
        except Exception as e:                              # noqa: BLE001 – o motivo aparece na tela
            st.error(f"ATPDraw: {e}")
    with st.expander("Rede do ATPDraw: textos, pacote e comparação"):
        _ferramentas(chave, pasta or os.path.dirname(a), a)


ROTULOS = {"titulo": "Título", "rede": "Rede", "trafo1": "Trafo 1", "trafo2": "Trafo 2", "barra": "Barra", "cabo_ahf": "Cabo do filtro ativo",
           "modulo": "Módulo do filtro ativo", "reator": "Reator", "capacitor": "Capacitor", "passivo": "Filtro passivo", "motor": "Motor"}


def _ferramentas(chave: str, pasta: str, arq: str) -> None:
    """Textos do desenho editáveis, pacote pronto (também para terceiros) e comparação com o que rodou no ATPDraw (REQ-SIM-015)."""
    import json
    from fsen import atpdraw_unifilar as _U
    _ns = {"iec": "IEC 60617", "ieee": "IEEE 315"}
    nor = st.selectbox("Símbolos do unifilar", list(_ns), index=list(_ns).index(_U.simbologia()), key=f"atpd_simb_{chave}", format_func=_ns.get,
                       help="Vale para toda a plataforma: redes do ATPDraw e figuras dos relatórios. Só muda o desenho; a simulação é a mesma.")
    if nor != _U.simbologia():
        _U.simbologia(nor)
    if st.button("Fundamentação técnica dos modelos (PDF)", key=f"atpd_fund_{chave}",
                 help="Por que cada modelo serve, com que norma ou literatura, o que foi conferido e o limite. Texto em dados/fundamentacao_modelos.yaml."):
        from fsen import fundamentacao as _F
        with open(_F.gerar(os.path.join(pasta, "Fundamentacao_Modelos_ATP.pdf")), "rb") as h:
            st.download_button("Baixar o PDF", h.read(), "Fundamentacao_Modelos_ATP.pdf", "application/pdf", key=f"atpd_fund_dl_{chave}")
    deck = os.path.splitext(arq)[0] + ".atp"
    if os.path.exists(deck):
        rj = os.path.splitext(deck)[0] + "_rotulos.json"
        at = {}
        if os.path.exists(rj):
            with open(rj, encoding="utf-8") as h:
                at = json.load(h)
        tab = st.data_editor([{"Equipamento": v, "Texto no desenho": str(at.get(k, ""))} for k, v in ROTULOS.items()], key=f"atpd_rot_{chave}_{os.path.basename(deck)}",
                             hide_index=True, use_container_width=True, disabled=["Equipamento"])
        if st.button("Redesenhar com estes textos", key=f"atpd_red_{chave}"):
            novo = {k: v for k, v in at.items() if k not in ROTULOS}
            novo.update({k: l["Texto no desenho"].strip() for k, l in zip(ROTULOS, tab) if (l["Texto no desenho"] or "").strip()})
            with open(rj, "w", encoding="utf-8") as h:
                json.dump(novo, h, ensure_ascii=False, indent=1)
            r = _A.desenhar_ao_lado(deck)
            (st.success if r else st.error)("Rede redesenhada." if r else "A rede não foi redesenhada: ver o arquivo .sem_desenho.txt ao lado do deck.")
    terc = st.checkbox("Pacote para terceiros (sem nomes, em inglês)", key=f"atpd_ter_{chave}")
    termos = st.text_input("Nomes que não podem sair (separados por vírgula)", key=f"atpd_term_{chave}") if terc else ""
    rodar = st.checkbox("Rodar o ATP de novo", key=f"atpd_rod_{chave}")
    if st.button("Montar o pacote", key=f"atpd_pac_{chave}"):
        lt = [x.strip() for x in termos.split(",") if x.strip()]
        if terc and not lt:
            st.error("Informe pelo menos o nome do cliente: o pacote só sai depois de conferir que ele não aparece.")
        elif not os.path.exists(deck):
            st.error("Esta rede não tem o deck .atp ao lado.")
        else:
            destino = os.path.join(pasta, "ATPDraw_terceiros" if terc else "ATPDraw")
            with st.spinner("Montando a rede…"):
                r = _P.montar(deck, destino, rodar=rodar, terceiros=terc, termos=lt, log=lambda *_: None)[0]
            (st.success if r["ok"] else st.error)(f"Pacote em {r['pasta']} (resultado da plataforma: {r['pl4']})." if r["ok"] else r["erro"])
    base = os.path.join(pasta, "ATPDraw")
    prontos = [os.path.join(base, d) for d in sorted(os.listdir(base)) if os.path.isdir(os.path.join(base, d, "plataforma"))] if os.path.isdir(base) else []
    if prontos:
        p = st.selectbox("Pacote para comparar", prontos, key=f"atpd_cmp_sel_{chave}", format_func=os.path.basename)
        if st.button("Comparar ATPDraw × plataforma", key=f"atpd_cmp_{chave}"):
            r = _P.comparar(p)
            (st.success if r["ok"] else st.warning)(r["msg"])
