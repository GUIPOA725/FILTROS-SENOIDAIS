"""Estudo da CASAN gravado pelo PTW 7.0.2.4 HI_WAVE (abr/2024) × Python e OpenDSS, com os mesmos dados (REQ-SIM-027).

O PTW não é executado: só o relatório que ele gravou é lido. uso: python casan_ptw_hiwave.py <pasta 'casan' do estudo>
"""
import cmath
import math
import sys

sys.path.insert(0, "C:/PlataformaFILTROS")
from fsen import motores as M

W = 2 * math.pi * 60
ZB = 0.38 ** 2 / 100                                    # Ω na base de 100 MVA, 380 V
TAP = 1 - 0.0485                                        # derivação primária dos trafos


def rede(filtros, seq0=False):
    r = M.Rede()

    def z(a, b, R, X, k=1.0):
        r.ramo(a, b, R * ZB * k, X * ZB * k / W)
    k = 1 / TAP ** 2                                    # lado de MT visto do secundário com a derivação
    if not seq0:
        z("AT", "", 0.1550 + 0.0025, 1.24 + 0.00065, k)
    for t, (c1, c2) in dict(T1=((.0859, .2270), (.8588, 2.27)), T2=((.0716, .1892), (.7157, 1.89))).items():
        c0 = dict(T1=((.1365, .5776), (1.37, 5.78)), T2=((.1138, .4813), (1.14, 4.81)))[t]
        a, b = c0 if seq0 else (c1, c2)
        z("" if seq0 else "AT", t, 1.03, 5.89)
        z(t, "Q", a[0] + b[0], a[1] + b[1])
    z("Q", "CCM", *((.2182, 1.02) if seq0 else (.1373, .3995)))
    for f in filtros:
        C = f["kvar"] * 1e3 / (W * f["V_nom"] ** 2)
        X = 1 / (W * C) / f["ordem"] ** 2
        if not seq0:                                    # estrela sem neutro: não conduz sequência zero
            r.ramo("CCM", "", X * f["ordem"] / f["Q"], X / W, C)
    return r


CASOS = {}
for titulo, arq in (("sem filtro", "/Scenario2/HW_CASE1.RPT"), ("3 filtros passivos", "/Scenario5/HW_CASE1.RPT")):
    p = M.ler_hiwave(sys.argv[1] + arq)
    ccm = p["barras"]["BUS BT CCM"]
    V1 = ccm["V"][1][0]
    out = {"python_f": {}, "opendss": {}}
    for s0 in (False, True):
        r = rede(p["filtros"], s0)
        r.corrente("CCM", {h: cmath.rect(a / 100, math.radians(g)) for h, (a, g) in p["fonte"].items() if h > 1 and (h % 3 == 0) == s0})
        for m, v in (("python_f", r.python()), ("opendss", r.opendss() or {})):
            if v:
                out[m].update({h: abs(x) * 3 ** .5 for h, x in v["CCM"].items()})
    res = {"ptw": dict(V={h: v for h, (v, _a) in ccm["V"].items()}, V1=V1, dht=ccm["dht"])}
    res.update({m: dict(V=v, V1=V1, dht=M.dht(v, V1)) for m, v in out.items() if v})
    print("==", titulo, "| filtros:", [(f["kvar"], f["ordem"], f["Q"]) for f in p["filtros"]], "| DHT", {m: round(x["dht"], 2) for m, x in res.items()})
    print("  h: PTW / Python / OpenDSS (V)", {h: tuple(round(res[m]["V"].get(h, 0), 2) for m in res) for h in (3, 5, 7, 9, 11, 13, 17, 19, 23, 25, 35, 37, 47, 49)})
    CASOS[titulo] = res
    q = M.comparar(res)
    for x in q["linhas"]:
        print("  ", x)
