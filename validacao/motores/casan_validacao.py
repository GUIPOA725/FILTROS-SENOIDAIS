"""CASAN – modelo físico (placa, derivação, cabos, sem ajuste por fase) × medição no DJ geral, nas duas etapas de operação.

Uso: python casan_validacao.py <etapa 3|2> [potência por inversor em kW]
A potência por inversor é o ponto de operação da etapa (entrada), não um parâmetro de ajuste. A distorção de fundo da rede (5ª e 7ª) e a
sequência negativa saíram das duas etapas juntas: por isso esta comparação NÃO é validação independente; mostra só o quanto o modelo,
sem multiplicador por fase, reproduz cada etapa. Resultado por ordem e por fase, tensão e corrente."""
import contextlib
import io
import os
import pickle
import runpy
import sys

import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import sequencias as S  # noqa: E402

etapa = int(sys.argv[1]) if len(sys.argv) > 1 else 3
caps = [x for x in pickle.load(open(RAIZ + "/validacao/casan_erab/_dados/dj_geral_casan.pkl", "rb"))["W"]["caps"] if not x["ff_only"]]
i1 = np.array([abs(S.fasores(x["IA"], x["spc"], [1])[1]) for x in caps])
caps = [x for x, i in zip(caps, i1) if (i > .9 * i1.max() if etapa == 3 else .55 * i1.max() < i < .8 * i1.max())]
ORD = [1, 3, 5, 7, 9, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49]
med = {g + f: {h: float(np.mean([abs(S.fasores(x[g + f], x["spc"], [h])[h]) for x in caps])) for h in ORD} for g in "VI" for f in "ABC"}
pm = float(np.mean([sum((S.fasores(x["V" + f], x["spc"], [1])[1] * np.conj(S.fasores(x["I" + f], x["spc"], [1])[1])).real for f in "ABC") for x in caps])) / 1e3
print(f"etapa de {etapa} inversores: {len(caps)} capturas, potência medida {pm:.0f} kW ({pm / etapa:.0f} kW por inversor)")
os.environ["N_INV"] = str(etapa)
os.environ["P_INV_KW"] = sys.argv[2] if len(sys.argv) > 2 else f"{pm / etapa:.1f}"
sys.argv = ["casan_emt.py", "2", "0.4"]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(os.path.dirname(__file__), "casan_emt.py"))
r = g["r"]                                                        # {fase: (ordens de V, ordens de I)}, valores de PICO
sim = {gz + f: {h: float(abs(r[f][k][h])) / 2 ** .5 for h in ORD} for k, gz in enumerate("VI") for f in "ABC"}
print("ordem |  V medida A B C  |  V simulada A B C  |  dif %  ||  I medida A B C  |  I simulada A B C  |  dif %")
for h in ORD:
    lin = f"{h:5d} |"
    for gz in "VI":
        m, s = [med[gz + f][h] for f in "ABC"], [sim[gz + f][h] for f in "ABC"]
        lin += " " + " ".join(f"{v:7.1f}" for v in m) + " | " + " ".join(f"{v:7.1f}" for v in s) + " | " + " ".join(f"{100 * (b / a - 1):+5.0f}" for a, b in zip(m, s)) + " ||"
    print(lin)
for nome, hs in (("5ª a 13ª", [5, 7, 11, 13]), ("17ª a 25ª", [17, 19, 23, 25]), ("29ª a 49ª", [29, 31, 35, 37, 41, 43, 47, 49])):
    for gz in "VI":
        e = [abs(100 * (sim[gz + f][h] / med[gz + f][h] - 1)) for f in "ABC" for h in hs]
        print(f"  {nome} {gz}: erro mediano {np.median(e):.0f} %, máximo {max(e):.0f} %, dentro de ±10 %: {sum(x <= 10 for x in e)} de {len(e)}")
for gz in "VI":
    d = lambda q: [100 * np.sqrt(sum(q[gz + f][h] ** 2 for h in ORD if h > 1)) / q[gz + f][1] for f in "ABC"]
    print(f"  distorção total {gz} (%): medida " + " ".join(f"{v:.2f}" for v in d(med)) + " | simulada " + " ".join(f"{v:.2f}" for v in d(sim)))
print("  fundamental V: " + " ".join(f"{100 * (sim['V' + f][1] / med['V' + f][1] - 1):+.1f} %" for f in "ABC")
      + " | I: " + " ".join(f"{100 * (sim['I' + f][1] / med['I' + f][1] - 1):+.1f} %" for f in "ABC"))
