"""Estudo da CASAN gravado pelo PTW 7.0.2.4 HI_WAVE (abr/2024) × Python e OpenDSS, com os mesmos dados (REQ-SIM-027).

O PTW não é executado: só o relatório que ele gravou é lido. uso: python casan_ptw_hiwave.py <pasta 'casan' do estudo>
"""
import cmath
import math
import sys

sys.path.insert(0, "C:/PlataformaFILTROS")
from fsen import motores as M

NO = "BUS BT CCM"                                       # onde o estudo injeta a corrente medida dos 3 inversores
CASOS, REDES = {}, {}
for titulo, arq in (("sem filtro", "/Scenario2/HW_CASE1.RPT"), ("3 filtros passivos", "/Scenario5/HW_CASE1.RPT")):
    p = M.ler_hiwave(sys.argv[1] + arq)
    ccm = p["barras"][NO]
    ent = M.ler_entrada_ptw(sys.argv[1] + arq.rsplit("/", 1)[0] + "/HW_INPUT.RPT")
    V1 = ccm["V"][1][0]
    out = {"python_f": {}, "opendss": {}}
    for s0 in (False, True):
        r = M.rede_do_ptw(ent, p, s0)
        r.corrente(NO, {h: cmath.rect(a / 100, math.radians(g)) for h, (a, g) in p["fonte"].items() if h > 1 and (h % 3 == 0) == s0})
        REDES[titulo, s0] = r
        for m, v in (("python_f", r.python()), ("opendss", r.opendss() or {})):
            if v:
                out[m].update({h: abs(x) * 3 ** .5 for h, x in v[NO].items()})
    res = {"ptw": dict(V={h: v for h, (v, _a) in ccm["V"].items()}, V1=V1, dht=ccm["dht"])}
    res.update({m: dict(V=v, V1=V1, dht=M.dht(v, V1)) for m, v in out.items() if v})
    print("==", titulo, "| filtros:", [(f["kvar"], f["ordem"], f["Q"]) for f in p["filtros"]], "| DHT", {m: round(x["dht"], 2) for m, x in res.items()})
    print("  h: PTW / Python / OpenDSS (V)", {h: tuple(round(res[m]["V"].get(h, 0), 2) for m in res) for h in (3, 5, 7, 9, 11, 13, 17, 19, 23, 25, 35, 37, 47, 49)})
    CASOS[titulo] = res
    q = M.comparar(res)
    for x in q["linhas"]:
        print("  ", x)
