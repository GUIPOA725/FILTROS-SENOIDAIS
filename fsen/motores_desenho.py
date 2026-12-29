"""Unifilar e tabela de entrada de cada motor (REQ-SIM-035): saem da mesma lista de equipamentos que o motor resolve.

equipamento = dict(a, b, tipo, nome, dados=[linhas de placa/catálogo], calc="valores usados no cálculo", calcula=True/False)
b = "" → ligado entre o nó e a terra. calcula=False → existe na instalação e NÃO entra neste cálculo (tracejado).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Arc, Circle, Polygon, Rectangle

LC, LN = 2.75, 1.55                                               # polegadas por coluna e por nível


def num(x: float, d: int = 4) -> str:
    if 1e4 <= abs(x) < 1e7:
        return f"{x:.0f}"
    return f"{x:.{d}g}".replace(".", ",") if x == 0 or 1e-3 <= abs(x) < 1e5 else f"{x:.2e}".replace(".", ",")


def de_rede(r) -> List[Dict[str, Any]]:
    """Equipamentos de fsen.motores.Rede, na ordem dos ramos, mais as correntes injetadas e o que fica fora do cálculo."""
    eq = []
    for (a, b, R, L, C), i in zip(r.ramos, r.info):
        if not a:
            a, b = b, a
        v = [f"R {num(R * 1e3)} mΩ"] + ([f"L {num(L * 1e6)} µH"] if L else []) + ([f"C {num(C * 1e6)} µF"] if C else [])
        eq.append(dict(a=a, b=b, tipo=i["tipo"], nome=i["nome"], dados=i["dados"], calc="  ".join(v), calcula=True, rlc=(R, L, C)))
    for n, e in r.inj.items():
        m = sorted(e, key=lambda h: -abs(e[h]))[:3]
        eq.append(dict(a=n, b="", tipo="fonte_i", nome="Corrente harmônica", dados=[f"{len(e)} ordens; maiores:"] + [f"{h}ª = {num(abs(e[h]))} A" for h in m],
                       calc="", calcula=True, espectro=e))
    return eq + [dict(x, calc="", calcula=False) for x in r.fora]


# ------------------------------------------------------------------------------------------------ símbolos (IEC 60617)
def _simbolo(ax, x, y, tipo, cor, ls):
    """Desenha centrado em (x, y); devolve meia altura ocupada pelo símbolo."""
    k = dict(ec=cor, fc="white", lw=1.3, ls=ls, zorder=3)
    tx = lambda s, dy=0, dx=0, t=9: ax.text(x + dx, y + dy, s, ha="center", va="center", fontsize=t, color=cor, zorder=4)
    if tipo == "trafo":
        ax.add_patch(Circle((x, y + .11), .17, **k))
        ax.add_patch(Circle((x, y - .11), .17, **dict(k, fc="none")))
        return .28
    if tipo in ("rede", "fonte_v"):
        ax.add_patch(Circle((x, y), .2, **k)); tx("~", t=15)
        return .2
    if tipo == "fonte_i":
        ax.add_patch(Circle((x, y), .2, **k))
        ax.annotate("", (x, y + .15), (x, y - .15), arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.3), zorder=4)
        return .2
    if tipo == "motor":
        ax.add_patch(Circle((x, y), .2, **k)); tx("M", .04); tx("3~", -.09, t=6)
        return .2
    if tipo in ("inversor", "diodos"):
        ax.add_patch(Rectangle((x - .2, y - .2), .4, .4, **k)); ax.plot([x - .2, x + .2], [y - .2, y + .2], color=cor, lw=1, ls=ls, zorder=4)
        tx("~", .09, -.1, 11); tx("=", -.1, .1, 10)
        return .2
    if tipo == "carga":
        ax.add_patch(Polygon([(x - .16, y + .14), (x + .16, y + .14), (x, y - .16)], **k))
        return .15
    if tipo == "chave":
        ax.plot([x, x], [y - .14, y + .14], color=cor, lw=1.3, zorder=4)
        for s in (1, -1):
            ax.plot([x - .06, x + .06], [y - .06 * s, y + .06 * s], color=cor, lw=1.3, zorder=4)
        return .14
    if tipo == "capacitor":
        for d in (.04, -.04):
            ax.plot([x - .15, x + .15], [y + d, y + d], color=cor, lw=1.8, zorder=4)
        return .04
    if tipo in ("filtro", "rc"):                                  # série: R (retângulo), L (arcos), C (placas)
        if tipo == "filtro":
            for i in range(4):
                ax.add_patch(Arc((x, y + .27 - .09 * i), .1, .09, theta1=-90, theta2=90, color=cor, lw=1.3, zorder=4))
            ax.plot([x, x], [y + .32, y + .34], color=cor, lw=1.3)
        ax.plot([x, x], [y - .22, y + (-.045 if tipo == "filtro" else .3)], color=cor, lw=1.3, zorder=2)
        ax.add_patch(Rectangle((x - .055, y - .19), .11, .13 if tipo == "filtro" else .22, **k))
        for d in (-.23, -.3):
            ax.plot([x - .14, x + .14], [y + d, y + d], color=cor, lw=1.8, zorder=4)
        return .3 if tipo == "rc" else .34
    if tipo == "indutor":
        for i in range(4):
            ax.add_patch(Arc((x, y + .135 - .09 * i), .1, .09, theta1=-90, theta2=90, color=cor, lw=1.4, zorder=4))
        return .18
    ax.add_patch(Rectangle((x - .065, y - .2), .13, .4, **k))     # cabo, impedância, resistor
    return .2


def _posicoes(eq, raiz):
    """Coluna de cada nó e de cada equipamento; ramos paralelos lado a lado, o resto em árvore."""
    viz: Dict[str, List[int]] = {}
    for i, e in enumerate(eq):
        for n in (e["a"], e["b"]):
            if n:
                viz.setdefault(n, []).append(i)
    # sentido: da fonte para a carga
    nivel, fila = {raiz: 0}, [raiz]
    while fila:
        n = fila.pop(0)
        for i in viz[n]:
            o = eq[i]["b"] if eq[i]["a"] == n else eq[i]["a"]
            if o and o not in nivel:
                nivel[o] = nivel[n] + 1
                fila.append(o)
    sai: Dict[str, List[int]] = {n: [] for n in viz}
    ent = {n: 0 for n in viz}
    for i, e in enumerate(eq):
        if not e["b"]:
            sai[e["a"]].append(i)
            continue
        d, p = (e["a"], e["b"]) if nivel.get(e["a"], 99) <= nivel.get(e["b"], 99) else (e["b"], e["a"])
        e["_de"], e["_para"] = d, p
        sai[d].append(i)
        ent[p] += 1
    for _ in range(len(viz)):                                     # nível = caminho mais longo
        for e in eq:
            if e["b"]:
                nivel[e["_para"]] = max(nivel[e["_para"]], nivel[e["_de"]] + 1)
    xn, xe = {}, {}

    def fim(i):
        """Barra de reencontro de um ramo em cadeia simples (None se não houver)."""
        while eq[i]["b"]:
            p = eq[i]["_para"]
            if ent[p] > 1:
                return p
            if len(sai[p]) != 1:
                return None
            i = sai[p][0]
        return None

    def larg(n):
        g = {}
        for i in sai[n]:
            f = fim(i)
            g.setdefault(f or ("i", i), []).append(i)
        return sum(max(len(v), larg(k)) if isinstance(k, str) else (larg(eq[v[0]]["_para"]) if eq[v[0]]["b"] else 1) for k, v in g.items()) or 1

    def poe(n, x0, lg):
        xn[n] = x0 + lg / 2
        g = {}
        for i in sai[n]:
            f = fim(i)
            g.setdefault(f or ("i", i), []).append(i)
        x = x0 + (lg - larg(n)) / 2
        for k, v in g.items():
            if isinstance(k, str):
                w = max(len(v), larg(k))
                for j, i in enumerate(v):
                    c = x + (w - len(v)) / 2 + j + .5
                    while True:
                        xe[i] = c
                        p = eq[i]["_para"]
                        if p == k:
                            break
                        xn[p] = c
                        i = sai[p][0]
                poe(k, x, w)
            else:
                i = v[0]
                w = larg(eq[i]["_para"]) if eq[i]["b"] else 1
                xe[i] = x + w / 2
                if eq[i]["b"]:
                    poe(eq[i]["_para"], x, w)
            x += w
    poe(raiz, 0, larg(raiz))
    falta = [e["nome"] for i, e in enumerate(eq) if i not in xe]
    if falta:
        raise ValueError("equipamento sem lugar no desenho: " + ", ".join(falta))
    return xn, xe, nivel, larg(raiz)


def desenhar(eq: List[Dict[str, Any]], titulo: str, motor: str, notas=(), barras: Optional[Dict[str, str]] = None, raiz: str = ""):
    """Figura do unifilar. barras: {nó: texto do resultado ao lado do nome}. Levanta erro se algum equipamento ficar fora."""
    eq = [dict(e) for e in eq]
    barras = barras or {}
    topo = [e for e in eq if e["tipo"] in ("rede", "fonte_v") and not e["b"]]
    raiz = raiz or topo[0]["a"]
    corpo = [e for e in eq if not (e in topo and e["a"] == raiz)]
    xn, xe, nivel, col = _posicoes(corpo, raiz)
    prof = max([nivel[e["_para"]] if e["b"] else nivel[e["a"]] + 1 for e in corpo])
    W, H = max(col * LC + .9, 9.5), (prof + 1) * LN + 1.5 + .17 * len(notas)
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, W); ax.set_ylim(-H, 0); ax.axis("off"); ax.set_aspect("equal")
    dx = (W - col * LC) / 2 - LC * .22
    X, Y = (lambda c: dx + c * LC), (lambda n: -(1.05 + LN + n * LN))
    ax.text(.25, -.3, titulo, fontsize=13, weight="bold", va="center")
    ax.text(.25, -.58, motor, fontsize=10, va="center", color="#1F4E79")

    def texto(x, y, e, cor):
        ax.text(x + .3, y + .3, e["nome"], fontsize=7.6, weight="bold", va="center", color=cor)
        ls = list(e["dados"]) + ([e["calc"]] if e.get("calc") else [])
        for j, t in enumerate(ls):
            ax.text(x + .3, y + .15 - .145 * j, t, fontsize=6.7, va="center", color="#1F4E79" if e.get("calc") and j == len(ls) - 1 else cor)

    def fio(xs, ys, cor="black", ls="-"):
        ax.plot(xs, ys, color=cor, lw=1.2, ls=ls, zorder=1, solid_capstyle="round")

    ligs: Dict[str, List[float]] = {n: [X(xn[n])] for n in xn}
    for e in topo:
        if e["a"] == raiz:
            x, y = X(xn[raiz]), Y(0) + LN * .55
            h = _simbolo(ax, x, y, e["tipo"], "black", "-")
            fio([x, x], [y - h, Y(0)]); texto(x, y, e, "black")
    for i, e in enumerate(corpo):
        cor, ls = ("black", "-") if e["calcula"] else ("#808080", (0, (4, 2)))
        x = X(xe[i])
        de = e["_de"] if e["b"] else e["a"]
        y1 = Y(nivel[de])
        y2 = Y(nivel[e["_para"]]) if e["b"] else y1 - LN * .93
        y = y1 - LN * .5
        ligs[de].append(x)
        if e["b"]:
            ligs[e["_para"]].append(x)
        h = _simbolo(ax, x, y, e["tipo"], cor, ls)
        fio([x, x], [y1, y + h], cor, ls)
        if e["b"] or e["tipo"] not in ("carga", "motor"):
            fio([x, x], [y - h, y2], cor, ls)
        if not e["b"] and e["tipo"] not in ("carga", "motor"):
            for j, s in enumerate((.12, .075, .03)):              # terra
                ax.plot([x - s, x + s], [y2 - .045 * j] * 2, color=cor, lw=1.2)
        texto(x, y, e, cor)
    for n, xs in ligs.items():
        y, a, b = Y(nivel[n]), min(xs), max(xs)
        if b - a > .01 or len(xs) > 3:
            ax.plot([a - .22, b + .22], [y, y], color="black", lw=3.2, zorder=5, solid_capstyle="butt")
            ax.text(b + .3, y, n + ("   " + barras[n] if n in barras else ""), fontsize=7.6, weight="bold", va="center", color="#7F3F00")
        else:
            ax.plot([a], [y], "o", color="black", ms=4, zorder=5)
            ax.text(a + .1, y, n + ("   " + barras[n] if n in barras else ""), fontsize=6.6, va="center", color="#7F3F00")
    for j, t in enumerate(notas):
        ax.text(.25, -H + .17 * (len(notas) - j), t, fontsize=7.2, va="center")
    fig.subplots_adjust(0, 0, 1, 1)
    return fig


def tabela(titulo: str, cab: List[str], linhas: List[List[str]], larg: List[float], notas=()):
    H = 1.0 + .23 * (len(linhas) + 1) + .17 * len(notas)
    fig, ax = plt.subplots(figsize=(sum(larg) + .5, H))
    ax.set_xlim(0, sum(larg) + .5); ax.set_ylim(-H, 0); ax.axis("off")
    ax.text(.25, -.3, titulo, fontsize=12, weight="bold", va="center")
    y = -.62
    for k, l in enumerate([cab] + linhas):
        x = .25
        if k == 0:
            ax.add_patch(Rectangle((.25, y - .115), sum(larg), .23, fc="#DCE6F1", ec="none"))
        for t, w in zip(l, larg):
            ax.text(x + .04, y, t, fontsize=7, va="center", weight="bold" if k == 0 else "normal")
            x += w
        ax.plot([.25, .25 + sum(larg)], [y - .115] * 2, color="#B0B0B0", lw=.5)
        y -= .23
    for t in notas:
        ax.text(.25, y - .02, t, fontsize=7.2, va="center"); y -= .17
    fig.subplots_adjust(0, 0, 1, 1)
    return fig


def tabela_rede(r, titulo: str, lido=None):
    """Entrada de cada ramo; com `lido`, a coluna do que o OpenDSS devolveu e a diferença."""
    cab = ["Nº", "Equipamento", "De", "Para", "Dado de entrada", "R (mΩ)", "L (µH)", "C (µF)"] + (["R lido", "L lido", "C lido", "Dif. (%)"] if lido else [])
    f = lambda x, k: num(x * k) if x else "–"
    out = []
    for j, ((a, b, R, L, C), i) in enumerate(zip(r.ramos, r.info)):
        l = [str(j + 1), i["nome"], a or "terra", b or "terra", "; ".join(i["dados"]), f(R, 1e3), f(L, 1e6), f(C, 1e6)]
        if lido:
            q = lido[j]
            d = max(abs(y / x - 1) * 100 for x, y in zip((R, L, C), q) if x)
            l += [f(q[0], 1e3), f(q[1], 1e6), f(q[2], 1e6), f"{d:.4f}".replace(".", ",")]
        out.append(l)
    return tabela(titulo, cab, out, [.35, 1.75, 1.2, 1.2, 4.0, .75, .75, .75] + ([.75, .75, .75, .7] if lido else []))


def tabela_espectro(e: Dict[int, complex], titulo: str):
    hs = sorted(e)
    n = math.ceil(len(hs) / 4)
    linhas = []
    for i in range(n):
        l = []
        for c in range(4):
            h = hs[i + c * n] if i + c * n < len(hs) else None
            l += [f"{h}ª", num(abs(e[h])), num(math.degrees(math.atan2(e[h].imag, e[h].real)), 3)] if h else ["", "", ""]
        linhas.append(l)
    return tabela(titulo, ["Ordem", "A eficaz", "Ângulo (°)"] * 4, linhas, [.6, .85, .95] * 4)


def gravar(figs, base: str, dpi: int = 130) -> List[str]:
    """base.pdf com todas as folhas e um PNG por folha."""
    out = []
    with PdfPages(base + ".pdf") as pdf:
        for i, f in enumerate(figs):
            pdf.savefig(f)
            f.savefig(f"{base}_{i + 1}.png", dpi=dpi)
            out.append(f"{base}_{i + 1}.png")
            plt.close(f)
    return out + [base + ".pdf"]


def tabela_elementos(eq, titulo: str):
    """Todos os elementos do circuito no tempo, agrupados por equipamento e valor (nada fica de fora: a soma aparece na nota)."""
    un = dict(R=("Ω", 1), L=("µH", 1e6), C=("µF", 1e6), D=("mΩ (Ron)", 1e3), I=("", 1), V=("", 1))
    nm = dict(R="Resistor", L="Indutor", C="Capacitor", D="Diodo", I="Fonte de corrente", V="Fonte de tensão")
    lin, tot = [], 0
    for e in eq:
        g: Dict[tuple, list] = {}
        for t, a, b, v in e.get("elementos", []):
            g.setdefault((t, v), []).append(f"{a}–{b}")
            tot += 1
        for (t, v), n in g.items():
            lin.append([e["nome"], nm[t], str(len(n)), "função do tempo" if v is None else num(v * un[t][1]) + " " + un[t][0], "; ".join(n[:3]) + (" …" if len(n) > 3 else "")])
    return tabela(titulo, ["Equipamento", "Elemento", "Quantidade", "Valor usado no cálculo", "Entre os nós"], lin, [1.9, 1.5, .9, 1.7, 3.6], [f"Total: {tot} elementos."])
