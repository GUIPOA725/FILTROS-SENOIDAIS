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

from .atpdraw import _Desenho, _asc, _g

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


def ler_deck(texto: str) -> Dict[str, Any]:
    """Cartões do deck gerado pela plataforma ($VINTAGE,1 nos ramos) → listas de elementos."""
    L = texto.splitlines()
    d = dict(tacs98=[], tacs_in=[], tacs33=[], ramos=[], med=[], diodos=[], sw13=[], swt=[], f14=[], f60=[], saidas=[], hibrido=False)
    i = 0
    while i < len(L) and not L[i].lstrip().startswith(("C  dT", "C dT")):
        i += 1
    d["dt"], d["tmax"] = _num(L[i + 1][0:8]), _num(L[i + 1][8:16])
    d["iplot"] = int(L[i + 2][8:16])
    i += 3
    if L[i].startswith("TACS HYBRID"):
        d["hibrido"] = True
        i += 1
        while not L[i].startswith("BLANK"):
            c = L[i]
            if c.startswith("98"):
                d["tacs98"].append((c[2:8].strip(), c.split("=", 1)[1]))
            elif c.startswith(("90", "91")):
                d["tacs_in"].append((int(c[:2]), c[2:8].strip()))
            elif c.startswith("33"):
                d["tacs33"] += [c[k:k + 6].strip() for k in range(2, len(c), 6) if c[k:k + 6].strip()]
            i += 1
        i += 1
    while not L[i].startswith("BLANK"):                     # ramos
        c = L[i]
        if not c.startswith(("$", "C ")):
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
            d["swt"].append((c[2:8].strip(), c[8:14].strip(), _num(c[14:24]), _num(c[24:34])))
        i += 1
    i += 1
    while not L[i].startswith("BLANK"):                     # fontes
        c = L[i]
        if c.startswith("14"):
            d["f14"].append(dict(no=c[2:8].strip(), corrente=c[8:10].strip() == "-1", amp=_num(c[10:20]), f=_num(c[20:30]),
                                 fase=_num(c[30:40]), t0=_num(c[60:70]), t1=_num(c[70:80])))
        elif c.startswith("60"):
            d["f60"].append(dict(no=c[2:8].strip(), t0=_num(c[60:70]), t1=_num(c[70:80])))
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
    for a, b, tc, to in d["swt"]:
        el.append(dict(tipo="swt", n1=a, n2=b, tc=tc, to=to))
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
        D.comp("FORTRAN1", X0 + 110 * (j % 16), Y0 - 700 + 90 * (j // 16) + 90 * ((len(d["tacs_in"]) - 1) // 16 - 0),
               [dict(nome="OUT", valor=nome, px=0, py=20, kind=None)], [("Type", "Use 98", "98")], caption=nome, ordem=ordem,
               datastring=expr, comentario=f"TACS 98 {nome} = {expr}")
    y_rede = Y0 - 700 + 90 * (len(d["tacs98"]) // 16 + 2) + 90 * (len(d["tacs_in"]) // 16 + 1) + 200
    # ---------------- colunas e barras dos nós
    fontes = [f["no"] for f in d["f14"] if not f["corrente"]] or [el[0]["n1"]]
    col = _colunas(el, bases, fontes)
    por_col: Dict[int, List[str]] = {}
    for n, c in sorted(col.items(), key=lambda kv: (kv[1], kv[0])):
        por_col.setdefault(c, []).append(n)
    xbar = {n: X0 + c * DX + 20 * por_col[c].index(n) for n, c in col.items()}
    ybar: Dict[str, List[int]] = {}

    def liga(no, x, y, f3):
        """Fio do pino (x, y) até a barra vertical do nó; devolve False se o pino é só nomeado (fase de um nó trifásico)."""
        chave = no if (no in bases) == f3 and no in xbar else None
        if chave is None:
            return False
        D.fio(x, y, xbar[chave], y, fases=3 if f3 else 1)
        ybar.setdefault(chave, []).append(y)
        return True

    el.sort(key=lambda g: (min(col.get(_base(g["n1"], bases) or g["n1"], 99), col.get(_base(g.get("n2", ""), bases) or g.get("n2", ""), 99)),
                           g["n1"], g.get("n2", "")))
    y = y_rede
    for g in el:
        t = g["tipo"]
        n1, n2 = g["n1"], g.get("n2", "")
        c1 = col.get(_base(n1, bases) or n1, 0)
        c2 = col.get(_base(n2, bases) or n2, c1 + 1) if n2 else c1 + 1
        if c2 < c1:                                       # desenha da esquerda para a direita
            esq, dir_ = (n2, n1)
        else:
            esq, dir_ = (n1, n2)
        xe = (xbar.get(_base(esq, bases) or esq, X0) + (xbar.get(_base(dir_, bases) or dir_, X0 + DX) if dir_ else xbar.get(esq, X0) + DX)) // 2
        xe = (xe // 20) * 20
        if xe - 20 <= xbar.get(_base(esq, bases) or esq, -1):
            xe = xbar.get(_base(esq, bases) or esq, X0) + 100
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
            D.comp("SWITCHTC", xe, y, _nos("SWITCHTC", {"SWF": n1, "SWT": n2}), _dados("SWITCHTC", **{"T-cl": g["tc"], "T-op": g["to"], "Imar": 0}),
                   angulo=ang, caption="pre-carga", cap_pos=(-20, -22))
            liga(n1, *p1, False); liga(n2, *p2, False)
        y += DY
    y_fim = y
    for n, ys in ybar.items():                             # barra vertical de cada nó, com o nome
        f3 = n in bases
        if max(ys) > min(ys):
            D.fio(xbar[n], min(ys), xbar[n], max(ys), fases=3 if f3 else 1)
    # ---------------- sonda de tensão na barra e fontes
    if "BUS" in bases and "BUS" in ybar:
        D.sonda_v(xbar["BUS"], min(ybar["BUS"]) - 40, "BUS")
        D.fio(xbar["BUS"], min(ybar["BUS"]) - 40, xbar["BUS"], min(ybar["BUS"]), fases=3)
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
               _dados("TACSSOUR", **{"U/I": 0, "TStart": f["t0"], "TStop": f["t1"]}), angulo=90, caption=f["no"],
               comentario=f"Fonte TACS tipo 60 {f['no']} - tensao do conversor do filtro ativo")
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
                tacs98=(len(d["tacs98"]), n("FORTRAN1")), tacs_entradas=(len(d["tacs_in"]), n("EMTP_OUT")),
                ok=all(a == b for a, b in ((len(d["ramos"]), ramos_xml), (len(d["med"]), med_xml), (len(d["diodos"]), n("DIODE")),
                                           (len(d["sw13"]), n("SW_TACS")), (len(d["swt"]), n("SWITCHTC")), (len(d["f14"]), n("AC1PH")),
                                           (len(d["f60"]), n("TACSSOUR")), (len(d["tacs98"]), n("FORTRAN1")),
                                           (len(d["tacs_in"]), n("EMTP_OUT")))))
