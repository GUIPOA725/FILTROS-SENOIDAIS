"""Tela: Conferência entre motores de cálculo (REQ-SIM-030, 031, 032)."""
import glob
import json
import os

import streamlit as st

from fsen import motores as M

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gestao", "saida", "motores")
_v = lambda x, c=2: "–" if x is None else f"{x:.{c}f}".replace(".", ",")


def tela_motores():
    st.title("Conferência entre motores")
    st.caption("Cada motor é comparado só na faixa em que vale: Python, OpenDSS e PTW na frequência; ATP, ATPDraw e Python no tempo. "
               f"Limites (critério próprio): {_v(M.LIMITES['ordem'], 0)} % por ordem entre motores, {_v(M.LIMITES['atp_atpdraw'], 0)} % entre ATP e ATPDraw, "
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
