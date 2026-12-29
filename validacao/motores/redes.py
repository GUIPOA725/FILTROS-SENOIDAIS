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


def no_tempo(script, arq, caso, raiz, extra=None):
    """Desenho do circuito que o Python de transitórios resolve; não simula."""
    os.environ["SO_REDE"] = "1"
    g = {}
    try:
        sys.argv = [script]
        exec(compile(open(f"{RAIZ}/validacao/motores/{script}", encoding="utf-8").read(), script, "exec"), g)
    except SystemExit:
        pass
    os.environ.pop("SO_REDE")
    eq = g["c"].eq
    assert not any(e["nome"] == "sem equipamento" for e in eq)
    arqs = D.gravar([D.desenhar(eq, f"Python de transitórios – {caso}", "Trifásico, no tempo; cada bloco reúne os elementos R, L, C e diodos da tabela", raiz=raiz),
                     D.tabela_elementos(eq, "Python de transitórios – todos os elementos do circuito")], SAI + arq + "_python_t")
    f = SAI + arq + ".json"
    j = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else dict(caso=caso.replace(", ", " – "), arquivos={})
    j["arquivos"]["python_t"] = [os.path.basename(x) for x in arqs]
    j["arquivos"].update(extra or {})
    json.dump(j, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(arq, len(eq), "equipamentos no tempo")


def fraport_opendss():
    """Fraport nativa: 4 inversores separados, cada um com a sua corrente calculada no tempo (gravada por quadro.py)."""
    f = RAIZ + "/gestao/saida/motores/fraport_correntes.dat"
    if not os.path.exists(f):
        return print("Fraport no OpenDSS: rode quadro.py antes (faltam as correntes dos inversores)")
    j = json.load(open(f, encoding="utf-8"))
    cx = lambda q: {int(h): [complex(*x) for x in v] for h, v in q.items()}
    L = N.script_rede("Fraport sem filtro, 4 x 400 kW", dict(nome="REDE_MT", barra="MT", kv=13.8, scc_mva=1e5, xr=10, ang=-60),
                      [dict(nome="TRAFO", de="MT", para="BARRA_380", kv1=13.8, kv2=.38, kva=2000, r_pct=.888, x_pct=5.932, rp_fator=40)],
                      [dict(nome=f"CABO_{d}", de="BARRA_380", para=f"INV_{d}", km=.03, r1=1.131e-3 / .03, x1=N.W * 3.402866747e-6 / .03, r0=1.131e-3 / .03, x0=N.W * 3.402866747e-6 / .03,
                            x2=N.W * .34713325e-6, rp2=.0123319538) for d in "1234"],
                      [dict(nome=f"INV_{d}", barra=f"INV_{d}", fases=cx(j["I"][d])) for d in "1234"], [dict(nome="C_BARRA", barra="BARRA_380", uF=.011, kv=.38)], coord="fraport_barras.csv")
    o = N.rodar([x for x in L if not x.startswith("BusCoords")], TMP)
    if o["avisos"]:
        raise SystemExit(f"OpenDSS avisou: {o['avisos']}")
    eq = N.equipamentos(o["dss"])
    eq = [e for e in eq if e["tipo"] != "fonte_i" or e["nome"].endswith("HARM_A") or e["nome"].endswith("FUND_A")]   # as fases B e C estão na tabela
    open(SAI + "fraport_barras.csv", "w").write("".join(f"{N._n(b)},{x},{y}\n" for b, (x, y) in N.coordenadas(eq).items()))
    open(SAI + "fraport_sem_filtro_opendss.dss", "w").write("\n".join(L) + "\n")
    V = {h: [abs(x) for x in v] for h, v in o["fases"].items()}
    md = lambda h: float(np.mean(V[h]))
    vt = {int(h): x for h, x in j["V"].items()}
    dif = {h: 100 * (md(h) / vt[h] - 1) for h in vt if h in V}
    hs = [h for h in (1, 5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49)]
    pior = max((h for h in hs), key=lambda h: abs(dif[h]))
    dh = float(np.mean([100 * np.sqrt(sum(V[h][k] ** 2 for h in V if h > 1)) / V[1][k] for k in range(3)]))
    n1 = lambda x: f"{x:.1f}".replace(".", ",")
    fo = [D.desenhar(eq, "OpenDSS – Fraport, sem filtro", "Componentes lidos do circuito carregado no OpenDSS. Das fontes de corrente (uma por fase), aparece a fase A"),
          D.tabela("OpenDSS – fluxo de potência em ABC", ["Barra", "VA (V)", "VB (V)", "VC (V)"], [[b] + [n1(x) for x in v] for b, v in o["fluxo"]["barras"].items() if len(v) == 3], [2, 1, 1, 1], [f"Perdas em cabos e trafo: {n1(o['fluxo']['perdas_kw'])} kW."]),
          D.tabela("OpenDSS – potência e corrente por fase", ["Elemento", "kW A", "kW B", "kW C", "kvar A", "kvar B", "kvar C", "A (A)", "A (B)", "A (C)"], [[k] + [n1(x) for x in v["kw"] + v["kvar"] + v["A"]] for k, v in o["fluxo"]["elementos"].items()], [2.7] + [.75] * 9),
          D.tabela("Corrente de cada inversor, fase A (A eficazes), e tensão na barra", ["Ordem", "INV 1", "INV 2", "INV 3", "INV 4", "V OpenDSS", "V Python no tempo", "dif. %"],
                   [[f"{h}ª"] + [n2(abs(complex(*j["I"][d][str(h)][0]))) for d in "1234"] + [n2(md(h)), n2(vt[h]), n2(dif[h])] for h in hs], [.6, .9, .9, .9, .9, 1, 1.2, .7],
                   ["Correntes calculadas pelo Python de transitórios na saída da barra; tensão fase-neutro, média das três fases."])]
    arqs = [os.path.basename(x) for x in D.gravar(fo, SAI + "fraport_sem_filtro_opendss")]
    print("fraport OpenDSS nativo: DHT %.2f %%, pior ordem %s: %.2f %%" % (dh, pior, dif[pior]))
    return dict(opendss=arqs + ["fraport_sem_filtro_opendss.dss", "fraport_barras.csv"])


no_tempo("casan_emt.py", "casan_sem_filtro", "CASAN, sem filtro", "CELESC")
no_tempo("fraport_emt.py", "fraport_sem_filtro", "Fraport, sem filtro", "MT", fraport_opendss())
