"""Botão "ATPDraw" das telas de filtro (REQ-SIM-009): abre no ATPDraw a rede do estudo, do mesmo deck que o ATP rodou.

Só abre quando o engenheiro clica; a plataforma não comanda o ATPDraw (REQ-SEG-002). Quem manda rodar é o engenheiro, no próprio programa."""
from __future__ import annotations

import os
import subprocess

import streamlit as st

from fsen import atp as _A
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
