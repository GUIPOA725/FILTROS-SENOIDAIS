"""Caderno da rede de cada motor: desenho completo + dados de entrada + resultado (REQ-SIM-035 a 038).

uso: python redes.py <pasta 'casan' do estudo do PTW> [P do trafo: 0.01 a 0.10]
Saída em gestao/saida/motores/redes/: <caso>_<motor>.pdf/.png, .dss que abre no OpenDSS e <caso>.json para a tela.
"""
import json
import os
import pickle
import runpy
import sys
import tempfile

sys.path.insert(0, "C:/PlataformaFILTROS")
import numpy as np
from fsen import motores as M, motores_desenho as D, opendss_nativo as N, ptw_desenho as W, sequencias as S

RAIZ = "C:/PlataformaFILTROS"
SAI = RAIZ + "/gestao/saida/motores/redes/"
os.makedirs(SAI, exist_ok=True)
TMP = tempfile.mkdtemp().replace("\\", "/") + "/"               # exportações do OpenDSS
pasta = sys.argv[1]
P_TR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
NO = "BUS BT CCM"
n2 = lambda x: f"{x:.2f}".replace(".", ",")

caps = [x for x in pickle.load(open(RAIZ + "/validacao/casan_erab/_dados/dj_geral_casan.pkl", "rb"))["W"]["caps"] if not x["ff_only"]]
i1 = np.array([abs(S.fasores(x["IA"], x["spc"], [1])[1]) for x in caps])
med = S.medir([x for x, i in zip(caps, i1) if i > .9 * i1.max()])          # só com os 3 inversores ligados
HS = [h for h in range(1, 51) if h % 2]
I = {h: med["I"][h] for h in HS}


def _exporta(L, arq):
    """No arquivo entregue, cada ordem grava o seu CSV (o monitor só guarda a última solução)."""
    out = []
    for i, x in enumerate(L):
        out.append(x)
        if x.startswith("Solve mode=harm"):
            out.append(f"Export Voltages {arq}_h{int(L[i - 1].split('(')[1].strip(')')):02d}.csv")
    return out


def casan(cen, arq, titulo, com_medicao):
    e, q = M.ler_entrada_ptw(f"{pasta}/{cen}/HW_INPUT.RPT"), M.ler_hiwave(f"{pasta}/{cen}/HW_CASE1.RPT")
    saida = dict(caso="CASAN – " + {"3 filtros passivos": "passivo do estudo de 2024"}.get(titulo, titulo), arquivos={})
    # ---- PTW: desenho original
    f, falta = W.desenhar(f"{pasta}/{cen}/1Line001.drw", W.dados(e, q), f"PTW HI_WAVE – CASAN, {titulo}: desenho do projeto e dados gravados pelo programa")
    h3 = [h for h in sorted(q["fonte"]) if h > 1]
    figs = [f, D.tabela_espectro({h: q["fonte"][h][0] * np.exp(1j * np.radians(q["fonte"][h][1])) / 100 for h in h3},
                                    f"PTW – corrente harmônica injetada em {NO} (fonte I HARM. 3 INVERSORES)")]
    saida["arquivos"]["ptw"] = [os.path.basename(x) for x in D.gravar(figs, SAI + arq + "_ptw")]
    saida["ptw_sem_simbolo"] = falta
    # ---- Python por sequências
    r1, r0 = M.rede_do_ptw(e, q), M.rede_do_ptw(e, q, True)
    lig = [(a, b) for (a, b, *_), i in zip(r1.ramos, r1.info) if i["tipo"] == "chave"]
    r1.corrente(NO, {h: -S.para_012(I[h])[2 if h % 3 == 2 else 1] for h in HS if h > 1})
    r0.corrente(NO, {h: -S.para_012(I[h])[0] for h in HS if h > 1})
    fp = [D.desenhar(D.de_rede(r1), f"Python na frequência – CASAN, {titulo}", "Rede das sequências positiva e negativa, por fase, referida a 380 V. Em azul, o valor que entrou no cálculo", raiz="BUS CELESC"),
          D.tabela_rede(r1, "Python e OpenDSS – sequências positiva e negativa: entrada e o que o OpenDSS leu", r1.lido_do_opendss()),
          D.tabela_rede(r0, "Python – sequência zero (o triângulo do trafo fecha à terra; filtro sem neutro não conduz)")]
    saida["arquivos"]["python_f"] = [os.path.basename(x) for x in D.gravar(fp, SAI + arq + "_python")]
    # ---- OpenDSS nativo em ABC, dois modos de resistência
    res, tab = {}, []
    for modo, P in (("R fixo (regra do manual do HI_WAVE)", None), (f"R corrigido (IEC 60287-1-1 e Grady, P = {n2(P_TR)})", P_TR)):
        th = -.586
        for _ in range(3):
            L = N.script(e, q, NO, 0, 0, lig, fases={h: v * np.exp(1j * h * th) for h, v in I.items()}, P_trafo=P, coord=arq + "_barras.csv")
            open(SAI + arq + "_barras.csv", "w").write("".join(f"{N._n(b)},{x},{y}\n" for b, (x, y) in N.coordenadas(D.de_rede(r1)).items()))
            o = N.rodar([x for x in L if not x.startswith("BusCoords")], TMP)
            th = np.angle(o["fases"][1][0])
        if o["avisos"]:
            raise SystemExit(f"OpenDSS avisou: {o['avisos']}")
        r1.rf.clear(); r0.rf.clear()
        if P is not None:
            r1.corrigir_r(P); r0.corrigir_r(P)
        Vd = {h: np.array(o["fases"][h]) * np.exp(-1j * h * th) for h in HS}
        Vp = S.resolver(r1, r0, NO, I)
        pior = max(((100 * abs(Vp[h] - Vd[h]).max() / abs(Vd[h]).max(), h) for h in HS if h > 1))
        res[modo] = dict(opendss=S.dht_fases(Vd, Vd[1]).tolist(), python=S.dht_fases(Vp, Vd[1]).tolist(), pior_pct=pior[0], pior_ordem=pior[1])
        open(SAI + arq + ("_opendss_manual.dss" if P is None else "_opendss_corrigido.dss"), "w").write("\n".join(_exporta(L, arq) if P is not None else L) + "\n")
        if P is None:
            eq, fluxo, base = N.equipamentos(o["dss"]), o["fluxo"], Vd
    n1 = lambda x: f"{x:.1f}".replace(".", ",")
    fo = [D.desenhar(eq, f"OpenDSS – CASAN, {titulo}", "Rede trifásica com os componentes e as propriedades lidos do circuito carregado no OpenDSS"),
          D.tabela("OpenDSS – fluxo de potência em ABC (fundamental, com a corrente medida em cada fase)", ["Barra", "VA (V)", "VB (V)", "VC (V)", "V+ (V)", "V– (V)", "V0 (V)", "V+ × √3 (V)", "PTW (V)"],
                   [[b] + [n1(x) for x in v] + [n2(x) for x in seq[b]] + [n1(seq[b][0] * 3 ** .5), next((n1(x["V"][1][0]) for k, x in q["barras"].items() if N._n(k) == b and 1 in x["V"]), "–")] for b, v in fluxo["barras"].items() if len(v) == 3 and not b.startswith("FILTRO")],
                   [1.8, .9, .9, .9, .9, .8, .8, 1.1, .9], [f"Perdas em cabos e trafos: {n1(fluxo['perdas_kw'])} kW" + (" (inclui os filtros)." if q["filtros"] else "."), "PTW: tensão fundamental entre fases gravada no relatório; '–' = barra sem espectro no relatório."]),
          D.tabela("OpenDSS – potência e corrente por fase", ["Elemento", "kW A", "kW B", "kW C", "kvar A", "kvar B", "kvar C", "A (A)", "A (B)", "A (C)"],
                   [[k] + [n1(x) for x in v["kw"] + v["kvar"] + v["A"]] for k, v in fluxo["elementos"].items()], [2.7] + [.75] * 9),
          D.tabela(f"Harmônicas por sequência no {NO}",
                   ["Ordem", "I0", "I+", "I–", "V0 simulada", "V+ simulada", "V– simulada"] + (["V0 medida", "V+ medida", "V– medida"] if com_medicao else []),
                   [[f"{h}ª"] + [n2(abs(x)) for x in S.para_012(I[h])] + [n2(abs(x)) for x in S.para_012(base[h])] + ([n2(abs(x)) for x in S.para_012(med["V"][h])] if com_medicao else []) for h in HS],
                   [.6, .7, .8, .8, 1, 1, 1] + ([1, 1, 1] if com_medicao else []),
                   ["Corrente medida em A e tensão fase-neutro em V, valores eficazes.", "Simulada: OpenDSS em ABC, R fixo. A distorção que já vem da rede de média tensão não está no modelo."])]
    saida["arquivos"]["opendss"] = [os.path.basename(x) for x in D.gravar(fo, SAI + arq + "_opendss")] + [arq + "_opendss_manual.dss", arq + "_opendss_corrigido.dss", arq + "_barras.csv"]
    saida.update(modos=res, ptw=q["barras"][NO]["dht"])
    if com_medicao:
        saida["medido"] = S.dht_fases({h: med["V"][h] for h in HS}, med["V"][1]).tolist()
    json.dump(saida, open(SAI + arq + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print(arq, {k: v for k, v in saida.items() if k != "arquivos"})


seq = {}                                                     # módulos V+, V–, V0 de cada barra no fluxo de potência
_antigo = N._fluxo


def _fluxo_com_seq(d):
    r = _antigo(d)
    for n in d.circuit.buses_names:
        d.circuit.set_active_bus(n)
        v = d.bus.vmag_angle
        if len(v) >= 6:
            s = S.para_012([v[k] * np.exp(1j * np.radians(v[k + 1])) for k in (0, 2, 4)])
            seq[n.upper()] = [abs(s[1]), abs(s[2]), abs(s[0])]
    return r


N._fluxo = _fluxo_com_seq
casan("Scenario2", "casan_sem_filtro", "sem filtro", True)
casan("Scenario5", "casan_passivo", "3 filtros passivos", False)
# ---- Fraport: Python de transitórios
os.environ["SO_REDE"] = "1"
g = {}
try:
    sys.argv = ["fraport_emt.py"]
    exec(compile(open(RAIZ + "/validacao/motores/fraport_emt.py", encoding="utf-8").read(), "fraport_emt.py", "exec"), g)
except SystemExit:
    pass
eq = g["c"].eq
assert not any(e["nome"] == "sem equipamento" for e in eq)
arqs = D.gravar([D.desenhar(eq, "Python de transitórios – Fraport, sem filtro", "Trifásico, no tempo; cada bloco reúne os elementos R, L, C e diodos da tabela", raiz="MT"),
                 D.tabela_elementos(eq, "Python de transitórios – todos os elementos do circuito")], SAI + "fraport_python_t")
json.dump(dict(caso="Fraport – sem filtro", arquivos=dict(python_t=[os.path.basename(x) for x in arqs])), open(SAI + "fraport_sem_filtro.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("fraport", len(eq), "equipamentos")
