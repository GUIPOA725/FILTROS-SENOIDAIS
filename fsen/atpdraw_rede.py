"""Rede de QUALQUER estudo da plataforma no ATPDraw (v1.63.0).

O desenho é montado a partir do PRÓPRIO deck .atp que roda (fsen.atp_ativo.gerar_deck): cada cartão vira um componente do
ATPDraw com os mesmos nós e os mesmos valores – não há segunda descrição da rede para divergir.

  ramos trifásicos (três cartões iguais nas fases A/B/C)  → RLC3 (fase → fase) ou RLCY3 (fase → neutro comum / terra), com os
                                                            valores de cada fase (rede desequilibrada inclusive)
  ramos monofásicos (barramento CC etc.)                  → RLC
  chaves de medição (três fases)                          → PROBE_I trifásico
  diodos (tipo 11), chaves TACS (tipo 13), chave temporizada → DIODE, SW_TACS, SWITCHTC
  fontes tipo 14 (fundamental e harmônicas de fundo)      → AC1PH (uma por fase e por frequência)
  fontes tipo 60 (conversor do filtro ativo)              → TACSSOUR
  TACS 98 (mesmas expressões, mesma ordem), 90/91         → FORTRAN1, EMTP_OUT

Os nós levam o nome do deck (nó trifásico "BUS" = BUSA/BUSB/BUSC). Os componentes e seus nós/dados vêm da biblioteca do
ATPDraw 7.7 decodificada em dados/atpdraw_biblioteca.json (ATPDraw.scl). Unidades: XOPT = COPT = 0 → mH e µF, como no deck.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from .atpdraw import _Desenho, _rot, _asc, _g

FASES = "ABC"
_LIB = None


def biblioteca() -> Dict[str, Any]:
    global _LIB
    if _LIB is None:
        arq = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "atpdraw_biblioteca.json")
        _LIB = json.load(open(arq, encoding="utf-8"))["componentes"]
    return _LIB


# ----------------------------------------------------------------------------------------------- leitura do deck
def _num(s):
    s = s.strip()
    return float(s) if s else 0.0


def passa_baixa(D, x, y, nome, expr, ordem) -> None:
    """Componente original LO_PASS (K, tau) do ATPDraw; expr = "LO_PASS <entrada> <tau>"."""
    _t, ent, tau = expr.split()
    D.comp("LO_PASS", x, y, _nos("LO_PASS", {"IN": ent, "OUT": nome}), _dados("LO_PASS", K=1, tau=float(tau)), caption=nome, ordem=ordem,
           comentario=f"Filtro passa-baixa do TACS: {nome} = {ent} / (1 + {tau} s)")


def ler_deck(texto: str) -> Dict[str, Any]:
    """Cartões do deck gerado pela plataforma ($VINTAGE,1 nos ramos) → listas de elementos."""
    L = texto.splitlines()
    d = dict(tacs98=[], tacs_in=[], tacs33=[], ramos=[], med=[], diodos=[], sw13=[], swt=[], f14=[], f60=[], saidas=[], hibrido=False, tacs27=[], models=[], trafos=[], corr=set())
    i = 0
    while i < len(L) and not L[i].lstrip().startswith(("C  dT", "C dT")):
        i += 1
    d["dt"], d["tmax"] = _num(L[i + 1][0:8]), _num(L[i + 1][8:16])
    d["iplot"] = int(L[i + 2][8:16])
    if d["iplot"] > 1 and d["iplot"] % 2 == 0:           # sem ALLOW EVEN PLOT FREQUENCY o ATP soma 1 ao passo de gravação par; o ATPDraw não
        d["iplot"] += 1
    i += 3
    if L[i].startswith("TACS HYBRID"):
        d["hibrido"] = True
        i += 1
        while not L[i].startswith("BLANK"):
            c = L[i]
            if c.startswith("98"):
                d["tacs98"].append((c[2:8].strip(), c.split("=", 1)[1]))
            elif c.startswith(" 1"):                         # bloco 1/(1 + tau·s): fica na mesma sequência das expressões 98
                d["tacs98"].append((c[2:8].strip(), f"LO_PASS {c[11:17].strip()} {_num(L[i + 2][10:20]):g}"))
                i += 2
            elif c.startswith(("90", "91")):
                d["tacs_in"].append((int(c[:2]), c[2:8].strip()))
            elif c.startswith("27"):                         # saídas do MODELS que comandam chaves (modelo completo do AHF)
                d["tacs27"].append(c.rstrip())
            elif c.startswith("33"):
                d["tacs33"] += [c[k:k + 6].strip() for k in range(2, len(c), 6) if c[k:k + 6].strip()]
            i += 1
        i += 1
    if L[i].strip() == "MODELS":                            # controle do AHF em MODELS: o texto vai inteiro para o desenho
        while L[i].strip() != "ENDMODELS":
            d["models"].append(L[i].rstrip())
            i += 1
        d["models"].append("ENDMODELS")
        i += 1
    while not L[i].startswith("BLANK"):                     # ramos
        c = L[i]
        if c.startswith("  TRANSFORMER"):                   # trafo saturável pronto do ATP: cabeçalho, curva até 9999 e os 2 enrolamentos
            t = dict(nome=c[38:44].strip(), io=_num(c[26:32]), fo=_num(c[32:38]), rmag=_num(c[44:50]), curva=[], enr=[])
            i += 1
            while L[i].strip() != "9999":
                t["curva"].append((_num(L[i][:16]), _num(L[i][16:32])))
                i += 1
            for c in L[i + 1:i + 3]:
                t["enr"].append((c[2:8].strip(), c[8:14].strip(), _num(c[26:32]), _num(c[32:38]), _num(c[38:44])))
            d["trafos"].append(t)
            i += 3
            continue
        if not c.startswith(("$", "C ")):
            if c[79:80] in ("1", "3"):
                d["corr"].add((c[2:8].strip(), c[8:14].strip()))
            d["ramos"].append((c[2:8].strip(), c[8:14].strip(), _num(c[26:42]), _num(c[42:58]), _num(c[58:74])))
        i += 1
    i += 1
    while not L[i].startswith("BLANK"):                     # chaves
        c = L[i]
        if c.startswith("11"):
            d["diodos"].append((c[2:8].strip(), c[8:14].strip()))
        elif c.startswith("13"):
            d["sw13"].append((c[2:8].strip(), c[8:14].strip(), c[70:76].strip()))
        elif "MEASURING" in c:
            d["med"].append((c[2:8].strip(), c[8:14].strip()))
        else:
            if c[79:80] in ("1", "3"):
                d["corr"].add((c[2:8].strip(), c[8:14].strip()))
            d["swt"].append((c[2:8].strip(), c[8:14].strip(), _num(c[14:24]), _num(c[24:34]), _num(c[34:44])))
        i += 1
    i += 1
    while not L[i].startswith("BLANK"):                     # fontes
        c = L[i]
        if c.startswith("14"):
            d["f14"].append(dict(no=c[2:8].strip(), corrente=c[8:10].strip() == "-1", amp=_num(c[10:20]), f=_num(c[20:30]),
                                 fase=_num(c[30:40]), t0=_num(c[60:70]), t1=_num(c[70:80])))
        elif c.startswith("60"):
            d["f60"].append(dict(no=c[2:8].strip(), corrente=c[8:10].strip() == "-1", t0=_num(c[60:70]), t1=_num(c[70:80])))
        i += 1
    i += 1
    while not L[i].startswith("BLANK"):
        c = L[i]
        d["saidas"] += [c[k:k + 6].strip() for k in range(2, len(c), 6) if c[k:k + 6].strip()]
        i += 1
    return d


# ----------------------------------------------------------------------------------------------- agrupamento em trifásico
def _bases(d) -> set:
    nos = set()
    for a, b, *_ in d["ramos"]:
        nos.update((a, b))
    for a, b in d["med"] + d["diodos"]:
        nos.update((a, b))
    for a, b, *_ in d["sw13"] + d["swt"]:
        nos.update((a, b))
    nos.discard("")
    return {n[:-1] for n in nos if n and n[-1] == "A" and n[:-1] and n[:-1] + "B" in nos and n[:-1] + "C" in nos}


def _base(n, bases):
    return n[:-1] if n and n[-1] in FASES and n[:-1] in bases else None


def agrupar(d) -> List[Dict[str, Any]]:
    """Elementos do desenho: ramos e medidores trifásicos agrupados; o resto monofásico."""
    bases = _bases(d)
    el, pend = [], {}
    for a, b, R, Lm, C in d["ramos"]:
        ba, bb = _base(a, bases), _base(b, bases)
        if ba and ((bb and a[-1] == b[-1]) or not bb):
            kb = ("3", ba, bb if bb else "=" + b)
            lst = pend.setdefault(kb, [])
            for g in lst:                                # completa o primeiro grupo que ainda não tem esta fase
                if a[-1] not in g["val"]:
                    g["val"][a[-1]] = (R, Lm, C)
                    break
            else:
                g = dict(tipo="rlc3" if bb else "rlcy3", n1=ba, n2=bb if bb else b, val={a[-1]: (R, Lm, C)})
                lst.append(g)
                el.append(g)
        else:
            el.append(dict(tipo="rlc", n1=a, n2=b, val=(R, Lm, C)))
    pm = {}
    for a, b in d["med"]:
        ba, bb = _base(a, bases), _base(b, bases)
        if ba and bb and a[-1] == b[-1]:
            if (ba, bb) not in pm:
                pm[(ba, bb)] = dict(tipo="med3", n1=ba, n2=bb)
                el.append(pm[(ba, bb)])
        else:
            el.append(dict(tipo="med", n1=a, n2=b))
    for a, b in d["diodos"]:
        el.append(dict(tipo="diodo", n1=a, n2=b))
    for a, b, v in d["sw13"]:
        el.append(dict(tipo="sw13", n1=a, n2=b, tacs=v))
    for a, b, tc, to, im in d["swt"]:
        el.append(dict(tipo="swt", n1=a, n2=b, tc=tc, to=to, imar=im))
    for g in el:
        fs = g["val"] if g["tipo"] in ("rlc3", "rlcy3") else ("",)
        if any((g["n1"] + k, g.get("n2", "") + (k if g["tipo"] == "rlc3" else "")) in d["corr"] for k in fs):
            g["saida"] = True
    for g in el:                                          # fase que faltou num grupo (não deve acontecer): volta a monofásico
        if g["tipo"] in ("rlc3", "rlcy3") and len(g["val"]) != 3:
            g["incompleto"] = True
    return el, bases


# ----------------------------------------------------------------------------------------------- componentes
def _dados(nome, **v):
    """Lista de dados na ordem da biblioteca, com os valores dados (os outros ficam no padrão)."""
    out = []
    for x in biblioteca()[nome]["dados"]:
        val = v.get(x["nome"], x["default"])
        out.append((x["nome"], x["unid"], _g(float(val))))
    return out


def _nos(nome, nomes: Dict[str, str], fases: Dict[str, int] | None = None, terra=(), off=()):
    out = []
    for n in biblioteca()[nome]["nos"]:
        out.append(dict(nome=n["nome"], valor=nomes.get(n["nome"], ""), fases=(fases or {}).get(n["nome"], 1), px=n["x"], py=n["y"],
                        terra=n["nome"] in terra, off=n["nome"] in off))
    return out


def _colunas(el, bases, fontes):
    """Coluna de cada nó (largura da busca a partir das fontes) – a rede sai da esquerda para a direita."""
    viz = {}
    for g in el:
        a, b = g["n1"], g.get("n2", "")
        for x, y in ((a, b), (b, a)):
            if x and y:
                viz.setdefault(_base(x, bases) or x, set()).add(_base(y, bases) or y)
    col, fila = {}, []
    for f in fontes:
        f = _base(f, bases) or f
        if f not in col:
            col[f] = 0
            fila.append(f)
    while fila:
        x = fila.pop(0)
        for y in sorted(viz.get(x, ())):
            if y not in col:
                col[y] = col[x] + 1
                fila.append(y)
    for x in viz:                                         # nós não alcançados (não deve acontecer)
        col.setdefault(x, max(col.values(), default=0) + 1)
    return col


BARRAS = ("BUS", "FD")          # nós que repartem o desenho em blocos: barra geral e barra dos inversores


def _disposicao(el, bases, fontes, X0, Y0, DY, BARRAS=BARRAS):
    """Posição de tudo: a rede é cortada na barra geral (BUS); cada pedaço (alimentação, inversor, módulo do filtro) vira um
    quadro. Dentro do quadro os nós são colunas e os elementos dividem a mesma linha quando não se tocam na horizontal.
    Devolve (x de cada nó, [(quadro, y) por elemento], quadros, x final)."""
    nb = lambda n: _base(n, bases) or n
    pai: Dict[str, str] = {}

    def raiz(x):
        pai.setdefault(x, x)
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x
    for g in el:
        a, b = nb(g["n1"]), nb(g.get("n2", ""))
        if a and b and a not in BARRAS and b not in BARRAS:
            pai[raiz(a)] = raiz(b)
    grupos: Dict[str, List[int]] = {}
    for i, g in enumerate(el):
        ns = [x for x in (nb(g["n1"]), nb(g.get("n2", ""))) if x and x not in BARRAS]
        grupos.setdefault(raiz(ns[0]) if ns else "BUS", []).append(i)
    f0 = {raiz(nb(f)) for f in fontes if nb(f) in pai}
    ordem = sorted(grupos.items(), key=lambda kv: (kv[0] not in f0, min(kv[1])))
    xno: Dict[str, int] = {}
    linha: List[Any] = [None] * len(el)
    quadros = []
    for iq, (rz, idx) in enumerate(ordem):
        sub = [el[i] for i in idx]
        nos = {nb(x) for g in sub for x in (g["n1"], g.get("n2", "")) if x}
        ini = [nb(f) for f in fontes if nb(f) in nos] or ([b for b in BARRAS if b in nos][:1] or [nb(sub[0]["n1"])])
        col = _colunas(sub, bases, ini)
        if rz in f0 and "BUS" in col:                      # alimentação: a barra geral é a última coluna
            col["BUS"] = max(col.values()) + 1
        pc: Dict[int, List[str]] = {}
        for n, c in sorted(col.items(), key=lambda kv: (kv[1], kv[0])):
            pc.setdefault(c, []).append(n)
        x, xl = 0, {}
        for c in sorted(pc):
            for j, n in enumerate(pc[c]):
                xl[n] = x + 20 * j
            x += 20 * len(pc[c]) + 140
        if rz not in f0 and any(b in xl for b in BARRAS):  # faixa própria das barras: quadros empilhados não se encostam
            xl = {n: (40 * BARRAS.index(n) if n in BARRAS else v_ + 120) for n, v_ in xl.items()}
            x += 120
        ocup: List[List[Any]] = []
        lin = {}
        for i in sorted(idx, key=lambda i: (min(xl[nb(z)] for z in (el[i]["n1"], el[i].get("n2", "")) if z), i)):
            xs = [xl[nb(z)] for z in (el[i]["n1"], el[i].get("n2", "")) if z]
            a, b = min(xs) - 60, max(xs) + 190             # folga: componente à direita dos nós e legenda
            alt = 3 if el[i].get("incompleto") else 1      # grupo incompleto: um RLC por fase, uma linha cada
            k = 0
            while any(k + m < len(ocup) and any(a < q and p < b for p, q in ocup[k + m]) for m in range(alt)):
                k += 1
            while len(ocup) < k + alt:
                ocup.append([])
            for m in range(alt):
                ocup[k + m].append((a, b))
            lin[i] = k
        quadros.append(dict(larg=x + 200, alt=(len(ocup) + 2) * DY, xl=xl, lin=lin, fonte=rz in f0))
    # quadros em colunas: a alimentação sozinha à esquerda; os outros repartidos para o desenho ficar mais largo que alto
    outros = [q for q in quadros if not q["fonte"]]
    area = sum(q["larg"] * q["alt"] for q in outros)
    alvo = max([q["alt"] for q in outros] + [int((area / 1.7) ** 0.5)] or [0])
    x, y, lmax, primeiro = X0, Y0, 0, True
    for q in sorted(quadros, key=lambda q: not q["fonte"]):
        if not primeiro and (y + q["alt"] > Y0 + alvo * 1.05 or q_ant["fonte"]):
            x, y, lmax = x + (lmax // 20) * 20 + 60, Y0, 0
        q["x"], q["y"] = x, y
        y += q["alt"]
        lmax = max(lmax, q["larg"])
        primeiro, q_ant = False, q
    for iq, q in enumerate(quadros):
        q["xbar"] = {b: q["x"] + q["xl"][b] for b in BARRAS if b in q["xl"]}
        for n, xx in q["xl"].items():
            if n not in BARRAS:
                xno[n] = q["x"] + xx
        for i, k in q["lin"].items():
            linha[i] = (iq, q["y"] + k * DY)
    for b in BARRAS:
        for q in quadros:
            if b in q["xbar"]:
                xno.setdefault(b, q["xbar"][b])
    return xno, linha, quadros, x + lmax


def desenhar_rede(D, el, bases, fontes, X0, y_rede, DX=260, DY=80, BARRAS=BARRAS):
    """Desenha os elementos `el` no objeto D a partir de (X0, y_rede). Devolve o y do fim. BARRAS=() no interior de um bloco."""
    xbar, linha, quadros, x_dir = _disposicao(el, bases, fontes, X0, y_rede, DY, BARRAS)
    ybar: Dict[str, List[int]] = {}
    desvio = None

    def liga(no, x, y, f3):
        """Fio do pino (x, y) até a barra vertical do nó; devolve False se o pino é só nomeado (fase de um nó trifásico)."""
        chave = no if (no in bases) == f3 and no in xbar else None
        if chave is None:
            return False
        yb = y
        if x == desvio:                                    # volta por baixo do componente para não encostar no outro pino
            yb = y + 40
            D.fio(x, y, x, yb, fases=3 if f3 else 1)
        D.fio(x, yb, xbar[chave], yb, fases=3 if f3 else 1)
        if chave in BARRAS:
            barra_q.setdefault(chave, {}).setdefault(xbar[chave], []).append(yb)
        else:
            ybar.setdefault(chave, []).append(yb)
        return True

    barra_q: Dict[str, Dict[int, List[int]]] = {}
    y_max = y_rede
    x_padrao = dict(xbar)
    for i_el, g in enumerate(el):
        iq, y = linha[i_el]
        D.saida = bool(g.get("saida"))
        xbar = dict(x_padrao, **quadros[iq]["xbar"])
        y_max = max(y_max, y + 2 * DY)
        t = g["tipo"]
        n1, n2 = g["n1"], g.get("n2", "")
        c1 = xbar.get(_base(n1, bases) or n1, 0)
        c2 = xbar.get(_base(n2, bases) or n2, c1 + 1) if n2 else c1 + 1
        if c2 < c1:                                       # desenha da esquerda para a direita
            esq, dir_ = (n2, n1)
        else:
            esq, dir_ = (n1, n2)
        xe = (xbar.get(_base(esq, bases) or esq, X0) + (xbar.get(_base(dir_, bases) or dir_, X0 + DX) if dir_ else xbar.get(esq, X0) + DX)) // 2
        # pinos sempre em x = 10 (mod 20) e barras em x = 0 (mod 20): pino nunca cai sobre a barra de outro nó
        xe = (xe // 20) * 20 + 10
        be = xbar.get(_base(esq, bases) or esq, X0)
        bd = xbar.get(_base(dir_, bases) or dir_, xe + 60) if dir_ else xe + 60
        desvio = None
        if not (be < xe - 20 and xe + 20 < bd):            # nós vizinhos demais: componente à direita dos dois
            xe = max(be, bd if dir_ else be) + 90
            desvio = xe + 20
        inv = esq != n1                                    # componente espelhado (180° = espelho horizontal)
        ang = 180 if inv else 0
        pe, pd = (xe - 20, y), (xe + 20, y)
        p1, p2 = (pd, pe) if inv else (pe, pd)
        if t in ("rlc3", "rlcy3") and not g.get("incompleto"):
            v = g["val"]
            kv = {}
            for i_, k in enumerate(FASES, 1):
                kv[f"R_{i_}"], kv[f"L_{i_}"], kv[f"C_{i_}"] = v[k]
            if t == "rlc3":
                D.comp("RLC3", xe, y, _nos("RLC3", {"IN1": n1, "OUT1": n2}, {"IN1": 3, "OUT1": 3}), _dados("RLC3", **kv), angulo=ang,
                       caption=f"{n1}-{n2}", cap_pos=(-20, -22))
                liga(n1, *p1, True); liga(n2, *p2, True)
            else:
                D.comp("RLCY3", xe, y, _nos("RLCY3", {"IN": n1, "OUT": n2}, {"IN": 3}, terra=("OUT",) if not n2 else ()),
                       _dados("RLCY3", **kv), angulo=0, caption=f"{n1}-{n2 or 'terra'}", cap_pos=(-20, -22))
                liga(n1, xe - 20, y, True)
                if n2:
                    liga(n2, xe + 20, y, False)
        elif t in ("rlc3", "rlcy3"):                       # grupo incompleto: um RLC por fase
            for k, (R, Lm, C) in g["val"].items():
                D.comp("RLC", xe, y, _nos("RLC", {"From": n1 + k, "To": (n2 + k) if t == "rlc3" else n2}, terra=("To",) if not n2 else ()),
                       _dados("RLC", R=R, L=Lm, C=C), caption=f"{n1}{k}")
                y += DY
            continue
        elif t == "rlc":
            R, Lm, C = g["val"]
            D.comp("RLC", xe, y, _nos("RLC", {"From": n1, "To": n2}, terra=("To",) if not n2 else ()), _dados("RLC", R=R, L=Lm, C=C),
                   angulo=ang if n2 else 0, caption=f"{n1}-{n2 or 'terra'}", cap_pos=(-20, -22))
            if n2:
                liga(n1, *p1, False); liga(n2, *p2, False)
            else:
                liga(n1, xe - 20, y, False)
        elif t == "med3":
            D.comp("PROBE_I", xe, y, _nos("PROBE_I", {"IN": n1, "OUT": n2}, {"IN": 3, "OUT": 3, "CURR": 3}, off=("CURR",)),
                   _dados("PROBE_I", SCALE=1, FREQ=60, TIME=0), angulo=ang, extra=' NumPhases="3"', probe=True, caption=f"I {n1}-{n2}",
                   cap_pos=(-20, -22))
            liga(n1, *p1, True); liga(n2, *p2, True)
        elif t == "med":
            D.comp("SWMEAS", xe, y, _nos("SWMEAS", {"SWF": n1, "SWT": n2}), _dados("SWMEAS"), angulo=ang, extra=' Output="1"',
                   caption=f"I {n1}-{n2}", cap_pos=(-20, -22))
            liga(n1, *p1, False); liga(n2, *p2, False)
        elif t == "diodo":
            D.comp("DIODE", xe, y, _nos("DIODE", {"ANO": n1, "CAT": n2}), _dados("DIODE", CLOSED=0), angulo=ang, caption=f"D {n1}-{n2}",
                   cap_pos=(-20, -22))
            liga(n1, *p1, False); liga(n2, *p2, False)
        elif t == "sw13":
            D.comp("SW_TACS", xe, y, _nos("SW_TACS", {"From": n1, "To": n2, "TACS": g["tacs"]}), _dados("SW_TACS", CLOSED=0, GIFU=0),
                   angulo=ang, caption=f"{g['tacs']}", cap_pos=(12, -30))
            liga(n1, *p1, False); liga(n2, *p2, False)
        elif t == "swt":
            D.comp("SWITCHTC", xe, y, _nos("SWITCHTC", {"SWF": n1, "SWT": n2}), _dados("SWITCHTC", **{"T-cl": g["tc"], "T-op": g["to"], "Imar": g["imar"]}),
                   angulo=ang, caption="pre-carga", cap_pos=(-20, -22))
            liga(n1, *p1, False); liga(n2, *p2, False)
    D.saida = False
    y_fim = y_max
    for ib, nb_ in enumerate(BARRAS):                      # barra horizontal em cima, uma descida por coluna de blocos
        bq = barra_q.get(nb_)
        if not bq:
            continue
        yb0 = y_rede - 60 - 60 * ib
        f_ = 3 if nb_ in bases else 1
        xs_b = sorted(bq)
        D.fio(xs_b[0], yb0, xs_b[-1], yb0, fases=f_)
        for xb, ys in bq.items():
            D.fio(xb, yb0, xb, max(ys), fases=f_)
        if nb_ == "BUS" and f_ == 3:
            D.sonda_v(xs_b[0], yb0, "BUS")
    for n, ys in ybar.items():                             # barra vertical de cada nó, com o nome
        f3 = n in bases
        if max(ys) > min(ys):
            D.fio(xbar[n], min(ys), xbar[n], max(ys), fases=3 if f3 else 1)
    return y_fim


def gerar_xml_rede(deck: Dict[str, Any], arquivo: str, titulo: str = "FSEN", resumo: Dict[str, Any] | None = None) -> str:
    """Grava em `arquivo` (.xml do ATPDraw 7) a rede do deck (dict de gerar_deck ou o texto do .atp)."""
    texto = deck["texto"] if isinstance(deck, dict) else str(deck)
    d = ler_deck(texto)
    el, bases = agrupar(d)
    D = _Desenho()
    X0, Y0, DX, DY = 4000, 5200, 260, 80
    # ---------------- TACS no alto: entradas 90/91 e as expressões 98 na ordem do deck
    ordem = 0
    for j, (tp, no) in enumerate(d["tacs_in"]):
        ordem += 1
        D.comp("EMTP_OUT", X0 + 110 * (j % 16), Y0 - 900 + 90 * (j // 16), _nos("EMTP_OUT", {"Probe": no}),
               _dados("EMTP_OUT", Type=tp, T_sta=-1, T_sto=1000), caption=no, ordem=ordem,
               comentario=f"TACS {tp} {no} ({'tensao do no' if tp == 90 else 'corrente da chave'})")
    for j, (nome, expr) in enumerate(d["tacs98"]):
        ordem += 1
        if expr.startswith("LO_PASS "):
            passa_baixa(D, X0 + 110 * (j % 16), Y0 - 700 + 90 * (j // 16) + 90 * ((len(d["tacs_in"]) - 1) // 16), nome, expr, ordem)
            continue
        D.comp("FORTRAN1", X0 + 110 * (j % 16), Y0 - 700 + 90 * (j // 16) + 90 * ((len(d["tacs_in"]) - 1) // 16 - 0),
               [dict(nome="OUT", valor=nome, px=0, py=20, kind=None)], [("Type", "Use 98", "98")], caption=nome, ordem=ordem,
               datastring=expr, comentario=f"TACS 98 {nome} = {expr}")
    y_rede = Y0 - 700 + 90 * (len(d["tacs98"]) // 16 + 2) + 90 * (len(d["tacs_in"]) // 16 + 1) + 200
    # ---------------- blocos: alimentação, cada inversor e cada módulo do filtro no seu quadro, ligados pela barra geral
    fontes = [f["no"] for f in d["f14"] if not f["corrente"]] or [el[0]["n1"]]
    y_fim = desenhar_rede(D, el, bases, fontes, X0, y_rede, DX, DY)
    # ---------------- sonda de tensão na barra e fontes
    y = y_fim + 60
    for j, f in enumerate(d["f14"]):
        D.comp("AC1PH", X0 - 200 + 90 * (j % 24), y + 90 * (j // 24), _nos("AC1PH", {"AC": f["no"]}),
               _dados("AC1PH", **{"U/I": -1 if f["corrente"] else 0, "Amplitude": f["amp"], "Frequency": f["f"], "Pha": f["fase"], "A1": 0,
                                  "TStart": f["t0"], "TStop": f["t1"]}), angulo=90,
               caption=f"{f['no']} {f['f']:.0f}Hz", comentario=f"Fonte tipo 14 em {f['no']}: {f['amp']:.6g} {'A' if f['corrente'] else 'V'} pico, "
                                                           f"{f['f']:.6g} Hz, {f['fase']:.6g} graus (cosseno)")
    y += 90 * (len(d["f14"]) // 24 + 1) + 40
    for j, f in enumerate(d["f60"]):
        D.comp("TACSSOUR", X0 - 200 + 90 * j, y, _nos("TACSSOUR", {"TACS": f["no"]}),
               _dados("TACSSOUR", **{"U/I": -1 if f["corrente"] else 0, "TStart": f["t0"], "TStop": f["t1"]}), angulo=90, caption=f["no"],
               comentario=f"Fonte TACS tipo 60 {f['no']} - {'corrente' if f['corrente'] else 'tensao'} imposta pelo TACS")
    # modelo completo do AHF: cartões prontos no componente "Additional" (lista do programa: 0 REQUEST, 1 TACS, 2 MODELS, …)
    if d["tacs27"]:
        D.comp("ADDITIONAL", X0 - 200, Y0 - 1100, [], [("Kind", "", "1")], datastring="\n".join(d["tacs27"]),
               comentario="Fontes TACS tipo 27: comandos das chaves da ponte do filtro ativo (saidas do MODELS)")
    if d["models"]:
        D.comp("ADDITIONAL", X0 - 100, Y0 - 1100, [], [("Kind", "", "2")], datastring="\n".join(d["models"][1:-1]),   # MODELS/ENDMODELS quem escreve é o ATPDraw
               comentario="Controle do filtro ativo em MODELS - mesmo texto do estudo da plataforma")
    if resumo:
        txt = "\n".join("C " + _asc(f"{k}: {v}")[:78] for k, v in resumo.items())
        D.comp("ADDITIONAL", X0 - 200, y + 120, [], [("Kind", "", "0")], datastring=txt,
               comentario="Resultados da plataforma para este caso (comparar com a simulacao aberta no ATPDraw)")
    xml = ['<?xml version="1.0"?>', '<project Application="ATPDraw" Version="7" VersionXML="1">',
           f'  <header Timestep="{_g(d["dt"])}" Tmax="{_g(d["tmax"])}" XOPT="0" COPT="0" EPSILN="1E-12" SysFreq="60" '
           f'TopLeftX="{X0 - 300}" TopLeftY="{Y0 - 1000}">',
           f'    <header_output IOUT="999999" IPLOT="{d["iplot"]}" ICAT="1" MEMSAVE="0" AutoError="true" AutoCode="1" IDOUBLE="1" '
           'KSSOUT="0" MAXOUT="1"/>',
           '    <header_format SORT_C="true" SORT_O="true" SORT_X="false" FORCE_V="false" AutoPath="false" AutoCode="1" '
           f'ExactPE="false" PL4Comments="false" TACSHybrid="{"true" if d["hibrido"] else "false"}"/>',
           '    <header_um INITUM="0" INPU="0" ICOMP="1"/>', "  </header>", "  <objects>"]
    xml += D.serializar()
    xml += ["  </objects>", '  <variables NumSim="1" IOPCVP="0" UseParser="false"/>', "</project>", ""]
    with open(arquivo, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write("\n".join(xml))
    return arquivo


def curtos(arquivo: str) -> List[List[str]]:
    """Nós de nomes diferentes que se encostam no desenho (o ATPDraw os juntaria num só). Tem de voltar vazio."""
    import xml.etree.ElementTree as ET
    pai: Dict[Any, Any] = {}

    def acha(p):
        pai.setdefault(p, p)
        while pai[p] != p:
            p = pai[p]
        return p

    nomes: Dict[Any, set] = {}
    for o in ET.parse(arquivo).getroot().find("objects"):
        if o.tag == "conn":
            c = o.find("conn_content")
            a, b = [(int(c.get(f"Pos{k}X")), int(c.get(f"Pos{k}Y"))) for k in (1, 2)]
            pai[acha(a)] = acha(b)
        elif o.tag == "comp":
            c = o.find("comp_content")
            for n in c.findall("node"):
                if n.get("Disabled"):
                    continue
                rx, ry = _rot(int(n.get("PosX")), int(n.get("PosY")), int(c.get("Angle", 0)))
                p = (int(c.get("PosX")) + rx, int(c.get("PosY")) + ry)
                acha(p)
                nomes.setdefault(p, set()).add(n.get("Value") or ("<terra>" if n.get("Ground") else "<sem nome>"))
    grupos: Dict[Any, set] = {}
    for p, v in nomes.items():
        grupos.setdefault(acha(p), set()).update(v)
    return [sorted(v) for v in grupos.values() if len(v) > 1]


def conferir(deck: Dict[str, Any], arquivo: str) -> Dict[str, Any]:
    """Confere o desenho contra o deck: cada cartão do deck tem de estar no XML (contagem por tipo)."""
    texto = deck["texto"] if isinstance(deck, dict) else str(deck)
    d = ler_deck(texto)
    x = open(arquivo, encoding="utf-8").read()
    n = lambda nome: x.count(f'<comp Name="{nome}"')
    el, _b = agrupar(d)
    ramos_xml = 3 * (n("RLC3") + n("RLCY3")) + n("RLC")
    med_xml = 3 * n("PROBE_I") + n("SWMEAS")
    return dict(ramos=(len(d["ramos"]), ramos_xml), medidores=(len(d["med"]), med_xml), diodos=(len(d["diodos"]), n("DIODE")),
                chaves_tacs=(len(d["sw13"]), n("SW_TACS")), chave_tempo=(len(d["swt"]), n("SWITCHTC")),
                fontes14=(len(d["f14"]), n("AC1PH")), fontes60=(len(d["f60"]), n("TACSSOUR")),
                tacs98=(len(d["tacs98"]), n("FORTRAN1") + n("LO_PASS")), tacs_entradas=(len(d["tacs_in"]), n("EMTP_OUT")),
                tacs27=(len(d["tacs27"]), (9 * n("MODEL") if d["tacs27"] else 0) or sum(l.startswith("27") or "<datastring>27" in l for l in x.splitlines())),   # MODEL do ATPDraw: 3 saídas trifásicas, os cartões 27 são dele
                models=(bool(d["models"]), "ENDMODEL" in x),
                nos_encostados=curtos(arquivo),
                ok=not curtos(arquivo) and all(a == b for a, b in ((bool(d["models"]), "ENDMODEL" in x),(len(d["ramos"]), ramos_xml), (len(d["med"]), med_xml), (len(d["diodos"]), n("DIODE")),
                                           (len(d["sw13"]), n("SW_TACS")), (len(d["swt"]), n("SWITCHTC")), (len(d["f14"]), n("AC1PH")),
                                           (len(d["f60"]), n("TACSSOUR")), (len(d["tacs98"]), n("FORTRAN1") + n("LO_PASS")),
                                           (len(d["tacs_in"]), n("EMTP_OUT")))))
