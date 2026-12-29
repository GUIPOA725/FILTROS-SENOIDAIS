"""Tela: Conferência entre motores de cálculo (REQ-SIM-030, 031, 032)."""
import glob
import json
import os

import streamlit as st

from fsen import motores as M

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gestao", "saida", "motores")
_v = lambda x, c=2: "–" if x is None else f"{x:.{c}f}".replace(".", ",")


def _redes(caso):
    """Desenho da rede e dados de entrada de cada motor, gravados por validacao/motores/redes.py (REQ-SIM-035)."""
    base = os.path.join(PASTA, "redes")
    arq = next((a for a in glob.glob(os.path.join(base, "*.json")) if json.load(open(a, encoding="utf-8"))["caso"] == caso), None)
    st.subheader("Rede e dados de entrada de cada motor")
    if not arq:
        st.info("Desenho das redes deste caso ainda não gerado.")
        return
    d = json.load(open(arq, encoding="utf-8"))
    if d.get("modos"):
        st.dataframe([{"Modelo": k, "Motor": n, "Fase A (%)": _v(v[m][0]), "Fase B (%)": _v(v[m][1]), "Fase C (%)": _v(v[m][2])}
                      for k, v in d["modos"].items() for m, n in (("opendss", "OpenDSS em ABC"), ("python", "Python por sequências"))]
                     + ([dict(zip(("Modelo", "Motor", "Fase A (%)", "Fase B (%)", "Fase C (%)"), ["Medição", "Dranetz", *map(_v, d["medido"])]))] if d.get("medido") else []), hide_index=True)
    m = st.radio("Motor", list(d["arquivos"]), format_func=lambda x: M.MOTORES[x]["nome"], horizontal=True, key="mot_rede_" + caso)
    for a in d["arquivos"][m]:
        p = os.path.join(base, a)
        if a.endswith(".png"):
            st.image(p)
        else:
            st.download_button("Baixar " + a, open(p, "rb").read(), a, key="mot_dl_" + a)


def tela_motores():
    st.title("Conferência entre motores")
    st.caption("Cada motor é comparado só na faixa em que vale: Python, OpenDSS e PTW na frequência; ATP, ATPDraw e Python no tempo. "
               f"Limites (critério próprio): {_v(M.LIMITES['ordem'], 0)} % por ordem entre motores (ordem abaixo de 1 %: {_v(M.LIMITES['ordem_abs'], 2)} % da fundamental, como na classe I da IEC 61000-4-7), {_v(M.LIMITES['atp_atpdraw'], 0)} % entre ATP e ATPDraw, "
               f"{_v(M.LIMITES['dht_medicao'], 0)} % na distorção total contra a medição.")
    arqs = sorted(glob.glob(os.path.join(PASTA, "*.json")))
    if not arqs:
        st.info("Nenhum caso conferido ainda.")
        return
    casos = {json.load(open(a, encoding="utf-8"))["caso"]: a for a in arqs}
    q = json.load(open(casos[st.selectbox("Caso", list(casos), key="mot_caso")], encoding="utf-8"))
    usa = st.multiselect("Motores", list(q["motores"]), default=list(q["motores"]), format_func=lambda m: q["motores"][m]["nome"], key="mot_sel_" + q["caso"])
    {"CONFERIDO": st.success, "CONFERIDO COM RESSALVA": st.warning}.get(q["situacao"], st.error)(
        q["situacao"] + (" – " + "; ".join(q["faltas"]) if q["faltas"] else ""))
    st.dataframe([{"Motor": q["motores"][m]["nome"], "Distorção total de tensão (%)": _v(q["motores"][m]["dht"])} for m in usa], hide_index=True)
    st.dataframe([{"Comparação": f"{q['motores'][x['a']]['nome']} × {q['motores'][x['b']]['nome']}", "Critério": x["criterio"],
                   "Pior ordem": "–" if x["pior_ordem"] is None else f"{x['pior_ordem']}ª", "Diferença na pior ordem (%)": _v(x["pior_pct"], 1),
                   "Diferença na distorção total (%)": _v(x["dht_pct"], 1), "Limite (%)": _v(x["limite"], 0), "Situação": "dentro" if x["ok"] else "FORA"}
                  for x in q["linhas"] if x["a"] in usa and x["b"] in usa], hide_index=True)
    _redes(q["caso"])
