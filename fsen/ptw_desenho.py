"""Unifilar ORIGINAL do PTW (1Line*.drw do projeto), com a entrada que o PTW gravou (HW_INPUT.RPT) ao lado de cada símbolo.

Só leitura: não abre nem executa o PTW. O leitor do .drw é o da Plataforma PROTEÇÃO (mesmo computador), usado como biblioteca.
"""
from __future__ import annotations

import re
import sys
from typing import Any, Dict, List

PROTECAO = "C:/PlataformaPROTECAO/PlataformaEstudos/GeradorProtecao"


def _leitor():
    antes, sys.dont_write_bytecode = sys.dont_write_bytecode, True       # nada é gravado na pasta da outra plataforma
    try:
        if PROTECAO not in sys.path:
            sys.path.append(PROTECAO)
        from protecao import desenho_unifilar as U
        return U
    finally:
        sys.dont_write_bytecode = antes


def dados(entrada: Dict[str, Any], saida: Dict[str, Any]) -> Dict[str, List[str]]:
    n = lambda x: f"{x:g}".replace(".", ",")
    d: Dict[str, List[str]] = {}
    for g in entrada["rede"]:
        d[g["nome"]] = [f"Icc3F {n(g['A'])} A, X/R {n(g['xr'])}", f"Z1 {n(g['z1'][0])} + j{n(g['z1'][1])} pu (100 MVA)", f"Z0 {n(g['z0'][0])} + j{n(g['z0'][1])} pu"]
    for c in entrada["cabos"]:
        t = [f"{c['n']}/fase" + (f" × {c['mm2']} mm²" if c["mm2"] else "") + f", {n(c['m'])} m", f"Z1 {n(c['z1'][0])} + j{n(c['z1'][1])} Ω/km", f"Z0 {n(c['z0'][0])} + j{n(c['z0'][1])} Ω/km"]
        if not c["mm2"]:                                          # ligação curta sem bitola no PTW
            t = [f"{n(c['m'])} m, sem bitola", "Z1 = Z0:", f"{n(c['z1'][0])}+j{n(c['z1'][1])} Ω/km"]
        k = c["nome"]
        if k in d or sum(x["nome"] == k for x in entrada["cabos"]) > 1:   # o relatório corta o nome em 14 letras: separa pela barra de origem
            k += "1" if c["de"].endswith("5") else "2"
        d[k] = t
    for t in entrada["trafos"]:
        d[t["nome"]] = [f"{n(t['kva'])} kVA, {n(t['V1'])}/{n(t['V2'])} V, {t['lig']}", f"Z1 {n(t['z1'][0])} + j{n(t['z1'][1])} %", f"Z0 {n(t['z0'][0])} + j{n(t['z0'][1])} %, tap {n(t['tap'])} %"]
    for v in entrada["inversores"]:
        d[v["nome"]] = [f"{n(v['kw'])} kW, fp {n(v['fp'])}"]
    for m in entrada["motores"]:
        d[m["nome"]] = [f"{n(m['hp'])} HP", f"rend. {n(m['ef'])}, fp {n(m['fp'])}"]
    for f in saida["filtros"]:
        d[f["nome"]] = [f"{n(f['kvar'])} kvar, {n(f['V_nom'])} V", f"ordem {n(f['ordem'])}, Q {n(f['Q'])}"]
    for b, q in saida["resumo"].items():
        d.setdefault(b, [f"{n(round(q[0], 1))} V, DHTv {n(round(q[1], 2))} %"])
    return d


def desenhar(drw: str, dad: Dict[str, List[str]], titulo: str = "", largura: float = 15.0):
    """Figura com os símbolos, posições, fios e textos do arquivo do PTW. Devolve (figura, nomes sem lugar no desenho)."""
    import os

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    U = _leitor()
    prims, textos, (x0, y0, x1, y1) = U._primitivas_do_ptw(U.ler_drw_ptw(drw), U.nomes_do_banco_ptw(os.path.dirname(os.path.abspath(drw))))
    limpo = lambda t: re.sub(r"^[A-Z]{1,5}:\s*", "", str(t)).strip()
    dado_de = {k.upper(): v for k, v in dad.items()}
    postos, extra = set(), []
    for x, y, t, *_ in textos:
        k = limpo(t).upper()
        if k in dado_de:
            postos.add(k)
            lin = dado_de[k]
            larg, yb_ = 4.4 * max(map(len, lin)), y + 11 + 8.5 * len(lin)
            xd = x
            for p in prims:                                       # dado não pode cruzar fio nem símbolo: vai para o lado livre
                xs, ys = ([p[1], p[3]], [p[2], p[4]]) if p[0] == "l" else (([q[0] for q in p[1]], [q[1] for q in p[1]]) if p[0] == "p" and p[1] else ([], []))
                if xs and max(xs) - min(xs) < 2 and x - 25 < xs[0] < x + larg and min(ys) < yb_ and max(ys) > y + 11:
                    xd = xs[0] + 16 if xs[0] < x + 25 else xs[0] - 12 - larg
            for j, l in enumerate(lin):
                extra.append((xd, y + 11 + 8.5 * j, l))
    xb = max([x1] + [x + 3.6 * len(l) for x, _y, l in extra] + [x + 5.4 * len(str(t)) for x, _y, t, *_ in textos])
    xa, ya, yb = min([x0] + [x for x, *_ in textos] + [x for x, *_ in extra]) - 12, y0 - 60, max([y1] + [y for _x, y, _l in extra]) + 24
    f = plt.figure(figsize=(largura, largura * (yb - ya) / (xb - xa)))
    ax = f.add_axes([0, 0, 1, 1])
    ax.set_xlim(xa, xb + 12); ax.set_ylim(yb, ya); ax.axis("off")
    pt = largura * 72 / (xb + 12 - xa)
    U.tracar_primitivas_ptw(ax, prims, textos, pt, 9 * pt * .9)
    for x, y, l in extra:
        ax.text(x, y, l, fontsize=7 * pt, color="#1F4E79", va="top", ha="left", zorder=6)
    ax.text(xa + 8, ya + 14, titulo, fontsize=12 * pt, weight="bold", va="center")
    return f, sorted(set(dado_de) - postos)
