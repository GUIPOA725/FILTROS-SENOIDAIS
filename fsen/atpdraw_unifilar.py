"""Rede do estudo no ATPDraw como DIAGRAMA UNIFILAR em blocos (REQ-SIM-012).

Usa os mesmos cartões do deck .atp que a plataforma rodou (fsen.atpdraw_rede.ler_deck/agrupar). Cada equipamento – rede, trafo, cabo,
inversor, motor, módulo do filtro – vira um grupo (GROUP) do ATPDraw com símbolo próprio; dentro do grupo ficam os componentes e o
controle daquele equipamento, com os mesmos nós e valores. Formato do grupo: exemplo All.acp do ATPDraw 7.7 salvo em XML (29/12/2026).
"""
from __future__ import annotations

import html
import json
import os
import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List
from xml.sax.saxutils import escape, quoteattr

from . import atpdraw_rede as R
from .atpdraw import _Desenho, _asc, _g, _rot

BRANCO = 0xFFFFFF


# ------------------------------------------------------------------------------------------------ símbolos
def _forma(kind, pts, cor=BRANCO, pena=1, tag=0):
    return (f'<icon_shape Kind="{kind}" Visible="true" Tag="{tag}" PenColor="0" PenStyle="0" PenWidth="{pena}" BrushColor="{cor}" BrushStyle="0">'
            + "".join(f'<point X="{x}" Y="{y}"/>' for x, y in pts) + "</icon_shape>")


def _texto(t, y, tam=7, cor=0, x=0):
    return (f'<icon_text Visible="true" Tag="0" PosX="{x}" PosY="{y}" FontIdx="0" FontSize="{tam}" FontColor="{cor}" FontAttrib="0" Angle="0" '
            f'Rotate="false">{escape(_asc(t))}</icon_text>')


def _linha(*pts, pena=1, cor=0):
    """Traço (2 pontos) ou linha quebrada, como nos símbolos da biblioteca do ATPDraw."""
    return _forma(0 if len(pts) == 2 else 3, pts, cor, pena).replace('BrushStyle="0"', 'BrushStyle="1"')


def _bobina(y0, x0=0, passo=10, n=4, lado=1):
    """Indutor da biblioteca (RLC, ícone 6), em pé: n meias voltas de y0 para baixo."""
    v = [(x0, y0 + i * passo) for i in range(n + 1)]
    return [_forma(6, [p, (x0 + lado * passo, p[1]), (x0 + lado * passo, q[1]), q], 0).replace('BrushStyle="0"', 'BrushStyle="1"') for p, q in zip(v, v[1:])]


def _enrolamento(y, lado):
    """Enrolamento deitado (IEEE 315 e SATTRAFO do ATPDraw): 4 meias voltas de x = -16 a 16; lado = +1 abre para baixo."""
    v = [-16, -8, 0, 8, 16]
    return [_forma(6, [(p, y), (p, y + 7 * lado), (q, y + 7 * lado), (q, y)], 0).replace('BrushStyle="0"', 'BrushStyle="1"') for p, q in zip(v, v[1:])]


_PREF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "atpdraw_preferencias.json")


def simbologia(nova: str = "") -> str:
    """Norma dos símbolos do unifilar: "iec" (IEC 60617, padrão) ou "ieee" (IEEE 315). Com argumento, grava a escolha para toda a plataforma."""
    if nova:
        with open(_PREF, "w", encoding="utf-8") as h:
            json.dump({"simbolos": nova}, h)
        return nova
    try:
        with open(_PREF, encoding="utf-8") as h:
            return "ieee" if json.load(h).get("simbolos") == "ieee" else "iec"
    except (OSError, ValueError):
        return "iec"


def _senoide(x, y, e=1.0):
    p = lambda *v: _forma(6, [(round(x + a * e), round(y + b * e)) for a, b in v], 0).replace('BrushStyle="0"', 'BrushStyle="1"')
    return [p((-10, 0), (-7, -11), (-3, -11), (0, 0)), p((0, 0), (3, 11), (7, 11), (10, 0))]


def _conversor(y, ca_em_cima):
    """Conversor (IEC 60617): quadrado de 32 com a diagonal; ~ no lado CA e = no lado CC."""
    ca, cc = (-8, y - 8) if ca_em_cima else (8, y + 8), (8, y + 8) if ca_em_cima else (-8, y - 8)
    return [_forma(1, [(-16, y - 16), (16, y + 16)]), _linha((-16, y + 16), (16, y - 16))] + _senoide(*ca, 0.6) + [
        _linha((cc[0] - 5, cc[1] - 2), (cc[0] + 5, cc[1] - 2)), _linha((cc[0] - 5, cc[1] + 2), (cc[0] + 5, cc[1] + 2))]


def _simbolo(tipo, linhas, pinos):
    """(formas, meia largura, meia altura) em simbologia de norma: IEC 60617 (padrão) ou IEEE 315, escolha em `simbologia`; muda o trafo, a
    impedância do cabo, a contatora e o motor. pinos = [(x, y)] dos nós externos; o traço do pino vem primeiro."""
    s, w, h, iec = [], 10, 20, simbologia() == "iec"
    if tipo == "rede":                                       # fonte CA
        w, h = 20, 20
        s = [_forma(2, [(-16, -16), (16, 16)])] + _senoide(0, 0)
    elif tipo == "trafo":
        lig = linhas or ["", ""]
        if iec:                                              # dois círculos entrelaçados
            w, h = 18, 28
            aro = lambda y0, y1: _forma(2, [(-17, y0), (17, y1)], 0).replace('BrushStyle="0"', 'BrushStyle="1"')
            s = [aro(-28, 6), aro(-6, 28), _texto(lig[0], -15, 8), _texto(lig[-1], 15, 8)]
        else:
            w, h = 40, 26
            s = _enrolamento(-10, 1) + _enrolamento(10, -1)
            s += [_linha((-20, -1), (20, -1)), _linha((-20, 1), (20, 1)), _forma(2, [(-23, -11), (-19, -7)], 0), _forma(2, [(-23, 7), (-19, 11)], 0)]
            s += [_linha((0, -26), (0, -18), (-16, -18), (-16, -10)), _linha((0, 26), (0, 18), (-16, 18), (-16, 10))]
            s += [_linha((16, -10), (16, -14)), _linha((16, 10), (16, 14)), _texto(lig[0], -12, 8, 0, -32), _texto(lig[-1], 12, 8, 0, -32)]
    elif tipo == "cabo":                                     # impedância do cabo ou barramento, com os três riscos de condutor
        w, h = 12, 20
        if iec:
            s = [_linha((0, -20), (0, -8)), _forma(1, [(-5, -8), (5, 14)]), _linha((0, 14), (0, 20))]
        else:
            s = [_linha((0, -20), (0, -8), (0, -8)), _linha((0, -8), (-5, -6), (5, -2), (-5, 2), (5, 6), (-5, 10), (0, 12)), _linha((0, 12), (0, 20))]
        s += [_linha((-5, a + 3), (5, a - 3)) for a in (-18, -15, -12)]
    elif tipo == "reator":
        w, h = 12, 26
        s = [_linha((0, -26), (0, -20))] + _bobina(-20) + [_linha((0, 20), (0, 26))]
    elif tipo == "passivo":                                  # reator em série com o capacitor, à terra
        w, h = 14, 34
        s = [_linha((0, -34), (0, -28))] + _bobina(-28, passo=7) + [_linha((0, 0), (0, 8)), _linha((-10, 8), (10, 8), pena=2), _linha((-10, 13), (10, 13), pena=2),
             _linha((0, 13), (0, 24))] + _TERRA(24)
    elif tipo == "contatora":
        w, h = 14, 20
        if iec:                                              # contato principal de contator: contato aberto com o semicírculo no fixo
            s = [_linha((0, -20), (0, -8)), _linha((0, 9), (-10, -7), pena=2), _linha((0, 9), (0, 20)),
                 _forma(6, [(0, -8), (5, -8), (5, -14), (0, -14)], 0).replace('BrushStyle="0"', 'BrushStyle="1"')]
        else:
            s = [_linha((0, -20), (0, -4)), _linha((-9, -4), (9, -4), pena=2), _linha((-9, 4), (9, 4), pena=2), _linha((0, 4), (0, 20))]
    elif tipo == "capacitor":
        w, h = 14, 24
        s = [_linha((0, -24), (0, -3)), _linha((-10, -3), (10, -3), pena=2), _linha((-10, 3), (10, 3), pena=2), _linha((0, 3), (0, 14))] + _TERRA(14)
    elif tipo == "motor":
        w, h = 22, 22
        s = [_forma(2, [(-22, -22), (22, 22)])] + ([_texto("M", -6, 11), _texto("3~", 9, 8)] if iec else [_texto("M", 0, 12)])
    elif tipo == "inversor":                                 # retificador e inversor: dois conversores ligados pelo lado CC
        w, h = 48, 32
        s = _conversor(-16, True) + _conversor(16, False)
    elif tipo == "ahf":                                      # um conversor com o capacitor do barramento CC
        w, h = 48, 62
        s = _conversor(-16, True) + [_linha((0, 0), (0, 6)), _linha((-9, 6), (9, 6), pena=2), _linha((-9, 11), (9, 11), pena=2)]
    else:                                                    # controle (TACS/MODELS): bloco funcional com texto
        w, h = 48, 28
        s = [_forma(1, [(-w, -h), (w, h)])]
    if tipo not in ("rede", "trafo", "motor"):
        n, (x0, y0, p) = len(linhas), {"inversor": (0, 42, 13), "ahf": (0, 24, 13)}.get(tipo, (0, -(len(linhas) - 1) * 7.5, 15))
        if tipo == "inversor":                               # ao lado do símbolo: embaixo passa o cabo do motor
            x0, y0 = 54, -(n - 1) * 6.5
            w = 90
        s += [_texto(t, int(y0 + k * p), 8 if k == 0 else 7, 0, x0) for k, t in enumerate(linhas)]
    borda = {"rede": 16, "ahf": 32}.get(tipo, h)
    for k, (x, y) in enumerate(pinos, 1):
        s.insert(0, _forma(0, [(x, y), (x, borda if y > 0 else -borda)], 0, 2, k))
    return "".join(s), w, max([h] + [abs(y) for _x, y in pinos])


def _TERRA(y):
    return [_linha((-9, y), (9, y)), _linha((-6, y + 3), (6, y + 3)), _linha((-3, y + 6), (3, y + 6))]


# ------------------------------------------------------------------------------------------------ divisão em equipamentos
_NO_AHF = re.compile(r"(VAF|IM|A1|AC|AO|CF|NCF|YP|YQ|YO|YN|SP|SO|SN|XU|XL)([ABC]?)(\d?)([ABC]?)$")      # nós internos de um módulo do AHF/SVG


def _modulo(ns):
    """Nº do módulo do filtro ativo (0 = primeiro, sem sufixo) ou None."""
    for x in ns:
        m = _NO_AHF.match(x)
        if m:
            return int(m.group(3) or 0)
    return None


_DRV = re.compile(r"(DV|RC|DCP|DCN|DCQ|JI|OI|CX|CY|DU|NCX)(\d?)$|DP2(\d)$|(DCP2)$")
_PASSIVO = re.compile(r"(PF|PG|PN)(\d)")


def _vazio():
    return dict(el=[], f14=[], f60=[], tacs=[], tin=[])


def _models_nativo(d, out) -> bool:
    """Controle no componente MODEL do próprio ATPDraw, um em cada módulo do filtro (REQ-SIM-026): dois cliques abrem dados e código.
    Lê o texto do deck (MODEL … ENDMODEL e um USE por módulo). Devolve False, sem mexer em nada, quando a ligação não cabe no
    componente (soma de correntes de vários módulos, ponte de 2 níveis): aí o texto vai inteiro num cartão."""
    tx = [l.strip() for l in d["models"]]
    i0, i1 = next(i for i, l in enumerate(tx) if l.startswith("MODEL ")), tx.index("ENDMODEL")
    ent = dict(m.groups() for l in tx[:i0] for m in [re.fullmatch(r"(\w+) \{(.*)\}", l)] if m)
    usos, u = [], None
    for l in tx[i1 + 1:]:
        if l.startswith("USE "):
            u = dict(nome=l.split()[-1], val={}, sai={})
        elif l == "ENDUSE":
            usos.append(u)
        elif u is not None and ":=" in l:
            a, b = [x.strip() for x in l.split(":=")]
            u["sai" if re.search(r"^G[PON]", a) else "val"][a] = b
    novos = {}
    for k, u in enumerate(usos):
        nos = []
        for n in ("vb", "ig", "ia", "ic"):                   # entradas trifásicas: v(nó) ou i(chave no nó)
            f = [re.fullmatch(r"([vi])\((\w+)([ABC])\)", ent.get(u["val"].get(f"{n}[{j}]", ""), "")) for j in (1, 2, 3)]
            if None in f or [x.group(3) for x in f] != list("ABC") or len({x.group(2) for x in f}) != 1:
                return False
            nos.append((n, f[0].group(2), 3, 2 if f[0].group(1) == "v" else 1))
        for n in ("vp", "vn", "vo"):
            f = re.fullmatch(r"v\((\w+)\)", ent.get(u["val"].get(n, ""), ""))
            if not f:
                return False
            nos.append((n, f.group(1), 1, 2))
        for n in ("gp", "go", "gn"):
            f = {re.sub("[ABC]$", "", a) for a, b in u["sai"].items() if b.startswith(n + "[")}
            if len(f) != 1:
                return False
            nos.append((n, f.pop(), 3, None))
        g = re.search(r"\d+$", u["nome"]).group()
        if ("ahf", int(g)) not in out:
            return False
        i2 = next((i for i, l in enumerate(tx) if l == "RECORD"), len(tx))
        rec = [l for l in d["models"][i2 + 1:-1] if l.strip().startswith(u["nome"] + ".")]
        novos[("ahf", int(g))] = dict(nos=nos, dados=[(a, u["val"][a]) for a in ("tn0", "fr0", "nmod")], usa=u["nome"], ordem=k + 1,
                                      rec=[re.sub(r"^\s*\w+\.", "", l) for l in rec], texto="\n".join(d["models"][i0:i1 + 1]))
    for ch, m in novos.items():
        out[ch]["model"] = m
    return True


def _comp_model(D, x, y, m) -> None:
    ent, sai = [n for n in m["nos"] if n[3]], [n for n in m["nos"] if not n[3]]
    nos = [dict(nome=n, valor=v, fases=f, kind=k, px=-40, py=20 * j - 60) for j, (n, v, f, k) in enumerate(ent)] + \
          [dict(nome=n, valor=v, fases=f, kind=k, px=40, py=20 * j - 60) for j, (n, v, f, k) in enumerate(sai)]
    D.comp("MODEL", x, y, nos, [(a, "", v) for a, v in m["dados"]], ordem=m["ordem"], datastring=m["texto"], caption="Controle do modulo (MODELS)",
           comentario="Controle do modulo: dados nesta janela; codigo no botao de edicao do MODEL")
    ic = [_forma(1, [(-34, -76), (34, 76)]), _texto("MODEL", 0, 8), _texto("AHFC", 14, 8)] + \
         [_linha((-40, n["py"]), (-34, n["py"])) for n in nos if n["px"] < 0] + [_linha((34, n["py"]), (40, n["py"])) for n in nos if n["px"] > 0]
    t = D.obj[-1].replace('<comp Name="MODEL"', '<comp Name="MODEL" Id="AHFC"').replace('Icon="default"', 'Icon="vector"')
    t = t.replace("        <comment>", '        <icon BRectTop="-80" BRectLeft="-40" BRectBottom="80" BRectRight="40" ExtPX="0" ExtPY="0">' + "".join(ic) + "</icon>\n        <comment>", 1)
    D.obj[-1] = t.replace("      </comp_content>", "      </comp_content>\n      <Model UseAs=" + quoteattr(m["usa"]) + ">" + escape("\n".join(m["rec"])) + "</Model>")


def dividir(d, el, bases) -> Dict[tuple, Dict[str, Any]]:
    """{(tipo, índice): elementos} pelos nomes dos nós que a própria plataforma dá no deck. Nó desconhecido = erro (nunca some do desenho)."""
    sk = re.compile(r"[ABC]SK$")                             # nó do meio da escada de efeito pelicular do cabo que chega em <nó>
    meio = re.compile(r"(DV\d?|BUS|XB\d)S$")                  # o mesmo nó do meio no nome novo (fase no fim: BUSSA, DV1SA)
    e_pele = lambda n: bool(sk.search(n) or meio.match(R._base(n, bases) or ""))
    nb = lambda n: sk.sub("", n) if sk.search(n) else re.sub(meio, r"\1", R._base(n, bases) or n)
    todos = {nb(n) for g in el for n in (g["n1"], g.get("n2", "")) if n}
    com_xb, unico = "XB" in todos, "DV" in todos
    ncb = 0
    out: Dict[tuple, Dict[str, Any]] = {}
    num = lambda x: int(x or 1)
    nfd = 0
    for g in el:
        a, b = nb(g["n1"]), nb(g.get("n2", ""))
        ns = [x for x in (a, b) if x]
        ks = lambda padrao: next((num(re.fullmatch(padrao, x).group(1)) for x in ns if re.fullmatch(padrao, x)), None)
        pele = any(e_pele(n + "A" if g["tipo"] in ("rlc3", "rlcy3", "med3") and n in bases else n) for n in (g["n1"], g.get("n2", "")) if n)
        if _modulo(ns) is not None:
            ch = ("ahf", _modulo(ns))
        elif any(re.fullmatch(r"XB\d?", x) for x in ns):       # alimentador do painel p do filtro
            ch = ("cabo_ahf", int(next(x for x in ns if re.fullmatch(r"XB\d?", x))[2:] or 0))
        elif com_xb and "BUS" in ns and pele:
            ch = ("cabo_ahf", 0)
        elif com_xb and ns == ["BUS"]:                       # capacitância da ponta da barra: uma por alimentador, na ordem do deck
            ch, ncb = ("cabo_ahf", ncb), ncb + 1
        elif any(_PASSIVO.match(x) for x in ns):
            ch = ("passivo", int(next(_PASSIVO.match(x) for x in ns if _PASSIVO.match(x)).group(2)))
        elif g["tipo"] == "med3" and set(ns) <= {"TR", "BUS", "FD"}:
            ch = ("tc", b)
        elif ns == ["SRC"] or set(ns) == {"SRC", "MT"} or ns == ["MT"]:
            ch = ("rede", 0)
        elif any(re.fullmatch(r"T\d", x) for x in ns):
            ch = ("cabo_t" if "TJ" in ns else "trafo", ks(r"T(\d)"))
        elif (set(ns) <= {"TJ", "TR"} and "TJ" in ns) or (ns == ["TR"] and "TJ" in todos):
            ch = ("cabo_g", 0)
        elif set(ns) <= {"SRC", "MT", "TR"}:                 # um trafo só, sem cabo próprio: da fonte à barra
            ch = ("trafo", 1)
        elif ns == ["FD"]:                                   # capacitância do início de cada cabo de entrada, na ordem do deck
            nfd += 1
            ch = ("cabo_e", nfd)
        elif pele or (any(re.fullmatch(r"DV\d?", x) for x in ns) and not any(re.fullmatch(r"RC\d?", x) for x in ns)):
            ch = ("cabo_e", ks(r"DV(\d?)"))
        elif "MO" in ns or ns == ["MC"]:                    # inversor equivalente: OI-MO-MC é o cabo do motor
            ch = ("cabo_m", 1)
        elif any(re.match(r"NMOT|EM\d?$", x) for x in ns) and not any(re.match(r"K\d", x) for x in ns):
            ch = ("motor", num(re.search(r"(?:NMOT|EM)(\d?)", " ".join(ns)).group(1)))
        elif any(re.match(r"K\d", x) for x in ns):
            k = next(x for x in ns if re.match(r"K\d", x))
            ch = ("cabo_m", num(k[1] if len(k) == 4 else ""))
        elif any(_DRV.match(x) for x in ns):
            m = next(_DRV.match(x) for x in ns if _DRV.match(x))
            ch = ("inversor", 1 if unico else num(m.group(2) or m.group(3)))      # um inversor só: DCP2 é o 2º nó do link, não o inversor 2
        else:
            raise ValueError(f"unifilar: elemento sem equipamento {g}")
        if ch[1] is None:
            raise ValueError(f"unifilar: elemento sem equipamento {g}")
        out.setdefault(ch, _vazio())["el"].append(g)
    for tr in d["trafos"]:
        out.setdefault(("trafo", int(tr["nome"][1])), _vazio()).setdefault("trafos", []).append(tr)
    for f in d["f14"]:
        out.setdefault(("rede", 0) if f["no"][:-1] == "SRC" else ("motor", num(re.sub(r"\D", "", f["no"]))), _vazio())["f14"].append(f)
    for f in d["f60"]:
        out[("motor", num(re.sub(r"\D", "", f["no"])))]["f60"].append(f)
    n_inv = sum(t == "inversor" for t, _k in out)
    ini = next((i for i, (n, _e) in enumerate(d["tacs98"]) if re.fullmatch(r"FSV\d?", n)), len(d["tacs98"]))
    comum = out.setdefault(("controle", 0), _vazio())
    for i, (n, e) in enumerate(d["tacs98"]):
        m = re.search(r"\d", n)
        k = 1 if unico else num(m.group() if m else "")
        alvo = comum if i < ini or not (m or n_inv == 1) else out[("motor" if n.startswith("EM") else "inversor", k)]
        alvo["tacs"].append((len(d["tacs_in"]) + i + 1, n, e))
    for i, (tp, n) in enumerate(d["tacs_in"]):
        m = re.search(r"\d", n)
        out.get(("inversor", 1 if unico else num(m.group() if m else "")), comum)["tin"].append((i + 1, tp, n))   # sinal sem inversor (medição do filtro) → controle comum
    if d["models"] and _models_nativo(d, out):               # um MODEL do ATPDraw dentro de cada módulo (REQ-SIM-026)
        pass
    elif d["models"]:                                        # medição, referência e pulsos dos módulos: texto do MODELS inteiro, na ordem do deck
        out[("ctrl_ahf", 0)] = dict(_vazio(), cartoes=[("1", d["tacs27"]), ("2", d["models"][1:-1])])
    if not comum["tacs"]:
        del out[("controle", 0)]
    return out


def _interior(b, bases, externos) -> List[str]:
    """Objetos de dentro do grupo; o primeiro pino de cada nó externo leva Inherited = posição do nó no grupo."""
    D = _Desenho()
    X0, y = 4000, 4000
    for j, (o, tp, n) in enumerate(b["tin"]):
        D.comp("EMTP_OUT", X0 + 110 * j, y, R._nos("EMTP_OUT", {"Probe": n}), R._dados("EMTP_OUT", Type=tp, T_sta=-1, T_sto=1000), caption=n, ordem=o)
    y += 90 if b["tin"] else 0
    for j, (o, n, e) in enumerate(b["tacs"]):
        if e.startswith("LO_PASS "):
            R.passa_baixa(D, X0 + 110 * (j % 8), y + 90 * (j // 8), n, e, o)
            continue
        D.comp("FORTRAN1", X0 + 110 * (j % 8), y + 90 * (j // 8), [dict(nome="OUT", valor=n, px=0, py=20, kind=None)], [("Type", "Use 98", "98")],
               caption=n, ordem=o, datastring=e, comentario=f"TACS 98 {n} = {e}")
    y += 90 * ((len(b["tacs"]) + 7) // 8) + 100
    if b["el"]:
        fontes = [f["no"] for f in b["f14"]] or [externos[0]]
        y = R.desenhar_rede(D, b["el"], bases, fontes, X0, y, BARRAS=())
    for j, tr in enumerate(b.get("trafos", [])):             # transformador saturável pronto do ATP (SATTRAFO1), uma unidade por fase
        nos, val = {}, dict(Io=tr["io"], Fo=tr["fo"], Rmag=tr["rmag"], NumWind=len(tr["enr"]), RMS=0)
        for w, (p, q, r, l, v) in enumerate(tr["enr"], 1):
            nos.update({f"Pw{w}": p, f"Nw{w}": q})
            val.update({f"Rw{w}": r, f"Lw{w}": l, f"Vw{w}": v})
        usa = [f"{c}w{w}" for w in range(1, len(tr["enr"]) + 1) for c in "PN"]
        D.comp("SATTRAFO1", X0 + 140 * (j % 3), y + 160 + 100 * (j // 3),
               R._nos("SATTRAFO1", nos, terra=[n for n in usa if not nos[n]], off=[n["nome"] for n in R.biblioteca()["SATTRAFO1"]["nos"] if n["nome"] not in usa]),
               R._dados("SATTRAFO1", **val), caption=tr["nome"], nonlin=tr["curva"])
    for j, f in enumerate(b["f14"]):
        D.comp("AC1PH", X0 + 90 * (j % 9), y + 100 + 90 * (j // 9), R._nos("AC1PH", {"AC": f["no"]}),
               R._dados("AC1PH", **{"U/I": -1 if f["corrente"] else 0, "Amplitude": f["amp"], "Frequency": f["f"], "Pha": f["fase"], "A1": 0,
                                    "TStart": f["t0"], "TStop": f["t1"]}), angulo=90, caption=f"{f['no']} {f['f']:.0f}Hz")
    for j, f in enumerate(b["f60"]):
        D.comp("TACSSOUR", X0 + 90 * j, y + 100, R._nos("TACSSOUR", {"TACS": f["no"]}),
               R._dados("TACSSOUR", **{"U/I": -1 if f["corrente"] else 0, "TStart": f["t0"], "TStop": f["t1"]}), angulo=90, caption=f["no"])
    for j, (tipo, txt) in enumerate(b.get("cartoes", [])):
        D.comp("ADDITIONAL", X0 + 100 * j, y, [], [("Kind", "", tipo)], datastring="\n".join(txt),
               comentario={"1": "Comandos das chaves (saidas do MODELS, tipo 27)", "2": "Controle do filtro ativo em MODELS"}[tipo])
    if b.get("model"):
        _comp_model(D, X0 - 400, 4300, b["model"])
    for k, n in enumerate(externos):                         # nó externo usado só por fase dentro do bloco: divisor trifásico pronto do ATPDraw
        if not any(n in (R._base(g["n1"], bases) or g["n1"], R._base(g.get("n2", ""), bases) or g.get("n2", "")) and g["tipo"] in ("rlc3", "rlcy3", "med3") and not g.get("incompleto")
                   for g in b["el"]):
            D.comp("SPLITTER", X0 - 300, 4000 + 60 * k, [dict(nome="IN", valor=n, fases=3, px=-20, py=0)] +
                   [dict(nome=f"OUT{p}", valor=n + p, px=20, py=q) for p, q in zip("ABC", (-10, 0, 10))], [])
    for j, (n, f3) in enumerate(b.get("tensoes", [])):       # tensões de nó que a plataforma também grava
        D.comp("PROBE_V", X0 - 500, 4000 + 60 * j, [dict(nome="OUT", valor=n, fases=3 if f3 else 1, px=0, py=20)],
               [("Scale", "/pu", "1"), ("Freq", "Hz", "60"), ("Time", "sec", "0")], extra=' NumPhases="3"' if f3 else "", probe=True, fases_probe=3 if f3 else 1)
    linhas = "\n".join(D.serializar()).split("\n")
    for k, n in enumerate(externos, 1):
        i = next(i for i, l in enumerate(linhas) if f'Value="{n}" UserNamed="true" NumPhases="3"' in l)
        linhas[i] = linhas[i].replace("/>", f' Inherited="{k}"/>')
    return linhas                                            # sem recuo: os cartões do ADDITIONAL (MODELS, tipo 27) dependem da coluna


# Papel de cada ramo dentro do bloco, pela legenda "nó1-nó2" sem números: (bloco, expressão, sufixo do dado, descrição). Sufixo None = ramo só
# numérico (medição, fuga de 1 Mohm), que fica visível apenas no interior (Ctrl+G).
PAPEIS = [
    ("", r"^(VAF[ABC]?-IM[ABC]?|DV-RC|RC-DU|VAF[ABC]?-XU[ABC]?|T-TR|SO[ABC]?-YO|SN[ABC]?-YN|NCF-terra|YO-terra|NCX-terra|DCN-terra|NMOT-terra|YP-SP[ABC]|YN-XL[ABC])$", None, ""),
    ("REDE", r"^SRC-", "rede", "impedancia da rede ate o ponto de entrega"),
    ("REDE", r"terra$", "MT", "capacitancia da media tensao"),
    ("TRAFO", r"^TP-T$", "AF", "ramo de alta frequencia do trafo"),
    ("TRAFO", r"^MT-T", "AT_BT", "capacitancia entre alta e baixa, por fase"),
    ("TRAFO", r"terra$", "terra", "capacitancia para a terra, por fase"),
    ("AHF", r"^A[ABC]?-AC[ABC]?$", "L1", "reator do lado do conversor"),
    ("AHF", r"^AC[ABC]?-AO", "L2", "reator do lado da rede"),
    ("AHF", r"^CF[ABC]?-NCF$", "Cf", "capacitor do filtro de saida (LCL)"),
    ("AHF", r"^YP-YQ$", "pre", "resistor de pre-carga"),
    ("AHF", r"^(YQ-YO|YO-YN)$", "CC", "barramento CC (cada metade)"),
    ("AHF", r"^(VAF[ABC]?-YP|YN-VAF[ABC])$", "snub", "snubber das chaves"),
    ("INVERSOR", r"^CX-", "CX", "capacitor X de entrada"),
    ("INVERSOR", r"^CY-", "CY", "capacitor Y para a terra"),
    ("INVERSOR", r"^(RC-DCP|DCN-RC[ABC])$", "snub", "snubber dos diodos"),
    ("INVERSOR", r"^DCP-DP$", "ind", "indutor do barramento CC"),
    ("INVERSOR", r"^DP-DCQ$", "pre", "resistor de pre-carga"),
    ("INVERSOR", r"^DCQ-DCN$", "CC", "capacitor do barramento CC"),
    ("MOTOR", r"terra$", "terra", "capacitancia do motor para a terra"),
    ("MOTOR", r"^EM-", "motor", "motor equivalente por fase"),
    ("CABO", r"terra$", "terra", "capacitancia do cabo ou barramento para a terra (por ponta)"),
    ("CABO", r"^K-K$", "meio", "trecho central do cabo"),
    ("CABO", r"^(OI-K|K-EM)$", "ponta", "trecho de cada ponta do cabo"),
    ("CABO", r"^K[ABC]-K[ABC]$", "fases", "capacitancia entre fases"),
    ("CABO", r"S-", "pele", "efeito pelicular (alta frequencia)"),
    ("CABO", r"", "", "impedancia serie por fase"),
]
_UN = {"Ohms": "Ohm", "XOPT": "mH", "COPT": "uF"}
_SAT = {"Io": ("Io", "A"), "Fo": ("Fo", "Wb"), "Rmag": ("Rmag", "Ohm"), "Vw1": ("Vp", "V"), "Rw1": ("Rp", "Ohm"), "Lw1": ("Lp", "mH"), "Vw2": ("Vs", "V"), "Rw2": ("Rs", "Ohm"), "Lw2": ("Ls", "mH")}


def _tabela(ident, linhas):
    """Dados do bloco na janela de dois cliques, ligados ao componente interno (Inherited): mudar ali muda a simulação.
    Dados com o mesmo nome são um só na janela (ajuda do ATPDraw, "Compress"): só recebe o mesmo nome o que tem o mesmo papel e valor."""
    bloco, comps, itens = re.sub(r"[^A-Z].*$", "", ident.upper()), [], []
    for i, l in enumerate(linhas):
        m = re.search(r'<comp Name="(\w+)"(?:.*? Caption="([^"]*)")?', l)
        if m:
            comps.append((m.group(1), m.group(2) or "", []))
            continue
        m = re.search(r'<data Name="([^"]*)" Unit="([^"]*)" Value="([^"]*)"/>', l)
        if m and comps:
            comps[-1][2].append((i, *m.groups()))
    for nc, (comp, cap, dados) in enumerate(comps):
        def poe(i, nome, fase, un, v, des, prio):
            itens.append([i, nome, fase, un, v, des, prio, nc])
        if comp in ("RLC", "RLC3", "RLCY3"):
            tem = {n[0] for _i, n, _u, v in dados if float(v)}
            nos = re.sub(r"\d", "", cap)
            papel = next((p for p in PAPEIS if bloco.startswith(p[0]) and re.search(p[1], nos)), None)
            if papel and papel[2] is None:
                continue
            suf, des = (papel[2], papel[3]) if papel else ("", "")
            if suf == "CC" and "C" not in tem:
                suf, des = "desc", "resistor de descarga do barramento CC"
            elif suf == "AT_BT" and "C" not in tem:
                suf, des = ("", "dispersao do trafo por fase, referida a baixa") if "L" in tem else ("AF", "ramo de alta frequencia do trafo")
            elif not papel and tem == {"R"}:
                suf, des = "par", "resistor em paralelo (perdas em alta frequencia ou descarga)"
            for i, n, un, v in dados:
                if float(v) == 0 or (n[0] == "R" and float(v) >= 1e6):
                    continue
                sf = "ESR" if not papel and n[0] == "R" and "C" in tem else suf
                poe(i, n[0] + ("_" + sf if sf else ""), "ABC"[int(n[2]) - 1] if n[1:2] == "_" else "", _UN.get(un, un), v,
                    "resistencia serie do capacitor" if sf == "ESR" else des, 1)
        elif comp == "SATTRAFO1":
            y = "Y" in cap
            for i, n, _u, v in dados:
                if n in _SAT and float(v):
                    poe(i, _SAT[n][0] + ("_AF" if y else ""), cap[-1:] if cap[-1:] in "ABC" else "", _SAT[n][1], v,
                        "unidade auxiliar do ramo de alta frequencia" if y else "transformador saturavel: p = alta, s = baixa, por fase", 2 if y else 0)
        elif comp == "AC1PH":
            k = re.match(r"\S*?([ABC]) (\d+)Hz", cap)
            for i, n, _u, v in dados:
                if k and n in ("Amplitude", "Pha"):
                    poe(i, ("U" if n == "Amplitude" else "Ang") + k.group(2), k.group(1), "V pico" if n == "Amplitude" else "graus",
                        "0" if abs(float(v)) < 1e-9 else v, "fonte da rede em cada frequencia (Hz), fase-terra", 0)
        elif comp == "SWITCHTC" and bloco == "CONTATORA":
            for i, n, _u, v in dados:
                if n in ("T-cl", "T-op"):
                    poe(i, "T_fecha" if n == "T-cl" else "T_abre", "ABC"[sum(c[0] == comp for c in comps[:nc]) % 3], "s", v, "instante de cada polo da contatora", 0)
    por = {}
    for it in itens:
        por.setdefault(it[1], []).append(it)
    for nome, g in por.items():
        if len({x[4] for x in g}) == 1:                      # mesmo valor em todas as fases/ramos: um dado só
            continue
        fases = {x[2] for x in g}
        if "" not in fases and all(len({y[4] for y in g if y[2] == f}) == 1 for f in fases):
            for x in g:
                x[1] = f"{nome}_{x[2]}"
            continue
        vs = {}                                              # mesmo papel com valores diferentes: numera por componente; fase só se mudar entre elas
        for x in g:
            ch = tuple(y[4] for y in g if y[7] == x[7])
            x[1] = f"{nome}{vs.setdefault(ch, len(vs) + 1)}" + (f"_{x[2]}" if x[2] and len(set(ch)) > 1 else "")
    itens.sort(key=lambda x: (x[6], x[0]))
    dados, ajuda = [], {}
    for k, (i, nome, _f, un, v, des, _p, _c) in enumerate(itens, 1):
        dados.append(f'        <data Name="{nome}" Unit="{un}" Value="{v}"/>')
        linhas[i] = re.sub(r'Value="[^"]*"/>', f'Value="{v}" Inherited="{k}"/>', linhas[i])
        ajuda.setdefault(des, [])
        if nome not in ajuda[des]:
            ajuda[des].append(nome)
    txt = [f"{', '.join(n)}: {d}" if d else ", ".join(n) for d, n in ajuda.items()]
    if not dados:                                            # controle: o valor está em texto (TACS 98 ou MODELS), não em campo numérico
        cart = "\n".join(linhas)
        for m in re.finditer(r"<comment>TACS 98 ([^<]*)</comment>", cart):
            txt.append(html.unescape(m.group(1)))
        for m in re.finditer(r"^ *(\w+ \{VAL: .+)$", cart, re.M):
            txt.append(html.unescape(m.group(1)).strip())
    return dados, txt


def _grupo(x, y, ident, tipo, linhas, pinos, interior, comentario="", ordem=0, extra=()) -> List[str]:
    """pinos = [(nome, px, py)] em ordem."""
    dados, ajuda = _tabela(ident, interior)
    ajuda = list(extra) + ajuda
    ic, w, h = _simbolo(tipo, linhas, [(px, py) for _n, px, py in pinos])
    s = [f'    <comp Name="GROUP" Id={quoteattr(ident)}>', f'      <comp_content{f" Order={chr(34)}{ordem}{chr(34)}" if ordem else ""} PosX="{x}" PosY="{y}" HighRes="false" Icon="vector">']
    s += [f'        <node Name="{n}" Value="{n}" UserNamed="true" NumPhases="3" Kind="1" PosX="{px}" PosY="{py}" NamePosX="6" NamePosY="0"/>' for n, px, py in pinos]
    s += dados
    s.append(f'        <icon BRectTop="{-h}" BRectLeft="{-w}" BRectBottom="{h}" BRectRight="{w}" ExtPX="0" ExtPY="0">{ic}</icon>')
    if not dados and ajuda and not comentario:
        comentario = "Controle: valores no botao Help; editar com Ctrl+G"
    if comentario:
        s.append(f"        <comment>{escape(_asc(comentario))}</comment>")
    ajuda = ajuda + ["Circuito interno completo: selecionar o bloco e apertar Ctrl+G"]
    s.append("        <helpstring>" + escape(r"{\rtf1\ansi\deff0{\fonttbl{\f0\fnil\fcharset0 Courier New;}}\f0\fs20 " + "\n\\par ".join(_asc(a) for a in ajuda) + "\n\\par }") + "</helpstring>")
    return s + ["      </comp_content>", "      <objects>"] + interior + ["      </objects>", "    </comp>"]


def _ordem(b) -> int:
    """Ordem do bloco no arquivo do ATP = a do primeiro TACS dele no deck (as expressões têm de sair na mesma sequência)."""
    return min([o + 1 for o, *_r in b["tacs"]] or [0])


def _nota(x, y, t, tam=9, estilo=0, cor=0) -> List[str]:
    return ["    <text>", f'      <text_content PosX="{x}" PosY="{y}" FontName="Arial" FontSize="{tam}" FontStyle="{estilo}" Color="{cor}" Orientation="0" '
            f'BckCol="16777215" FrmCol="16777215">{escape(_asc(t))}</text_content>', "    </text>"]


def _tensoes(d, bl, bases, fora) -> None:
    """Põe no bloco que tem o nó a sonda de cada tensão gravada pela plataforma (menos as já postas no desenho)."""
    feito = set(fora)
    for n in d["saidas"]:
        nb = R._base(n, bases)
        f3 = bool(nb) and all(nb + k in d["saidas"] for k in "ABC")
        nome = nb if f3 else n
        if nome in feito:
            continue
        feito.add(nome)
        dono = next((b for b in bl.values() for g in b["el"] + [dict(n1=f["no"]) for f in b["f60"]]
                     if n in (g["n1"], g.get("n2")) or (nb and nb in (g["n1"], g.get("n2")))), None)
        if dono is not None:
            dono.setdefault("tensoes", []).append((nome, f3))


# ------------------------------------------------------------------------------------------------ desenho
def gerar_unifilar(deck, arquivo: str, titulo: str = "", rot: Dict[str, str] | None = None) -> str:
    """Grava o .xml do ATPDraw. rot = textos: rede, trafo1.., cabo_t1.., cabo_g, barra, inversor, cabo_e, cabo_m, motor."""
    rot = rot or {}
    d = R.ler_deck(deck["texto"] if isinstance(deck, dict) else str(deck))
    el, bases = R.agrupar(d)
    if any(re.fullmatch(r"K0\dA", c[1]) and c[0] == "BUSA" for c in d["swt"]):
        return _banco(d, el, bases, arquivo, titulo, rot)
    if any(f["no"][:-1] == "VL" for f in d["f60"]):
        return _senoidal(d, el, bases, arquivo, titulo, rot)
    bl = dividir(d, el, bases)
    _tensoes(d, bl, bases, ["BUS"])
    D, s, notas = _Desenho(), [], []
    feito = set()
    inv = sorted(k for t, k in bl if t == "inversor")
    tra = sorted(k for t, k in bl if t == "trafo")
    PX, XI = 220, 3200
    cx = XI + PX * (len(inv) - 1) // 40 * 20

    def grupo(ch, x, y, tipo, linhas, ext, hp=40, obs=""):
        pinos = [(ext[0], 0, -hp)] + ([(ext[1], 0, hp)] if len(ext) > 1 else [])
        if ch[0] == "rede":
            pinos = [(ext[0], 0, hp)]
        s.extend(_grupo(x, y, _asc(f"{ch[0]}{ch[1] or ''}").upper()[:10], tipo, linhas, pinos, _interior(bl[ch], bases, ext),
                        obs or re.sub(r"[\n|]+", " ", str(rot.get(f"{ch[0]}{ch[1] or ''}", rot.get({"ahf": "modulo"}.get(ch[0], ch[0]), "")))), _ordem(bl[ch])))
        for _n, px, py in pinos:
            D.pontos.add((x + px, y + py))
        feito.add(ch)

    def medidor(ch, x, y):
        g = bl[ch]["el"][0]
        D.comp("PROBE_I", x, y, R._nos("PROBE_I", {"IN": g["n1"], "OUT": g["n2"]}, {"IN": 3, "OUT": 3, "CURR": 3}, off=("CURR",)),
               R._dados("PROBE_I", SCALE=1, FREQ=60, TIME=0), angulo=270, extra=' NumPhases="3"', probe=True)
        feito.add(ch)
    y = 3000
    nos = {x for g in el for x in (R._base(g["n1"], bases) or g["n1"], R._base(g.get("n2", ""), bases) or g.get("n2", ""))} | {"SRC"}
    n_mt = "MT" if "MT" in nos or d["trafos"] else "SRC"
    n_ab = "XB" if "XB" in nos else "BUS"
    n_mot = lambda k: "MC" if "MC" in nos else f"EM{suf[k]}"
    suf = {k: (str(k) if f"DV{k}" in nos else "") for k in inv}
    cabo_t = ("cabo_t", 1) in bl
    n_sec = lambda k: f"T{k}" if cabo_t else "TR"
    grupo(("rede", 0), cx, y, "rede", [], [n_mt])
    notas += _nota(cx + 30, y - 12, rot.get("rede", "Rede da concessionaria (MT)"))
    y1 = y + 60
    D.fio(cx, y + 40, cx, y1)
    xt = [cx + 20 * round((i - (len(tra) - 1) / 2) * 260 / 20) for i in range(len(tra))]
    D.fio(min(xt), y1, max(xt), y1)
    for x, k in zip(xt, tra):
        D.fio(x, y1, x, y1 + 20)
        tr_ = bl[("trafo", k)].get("trafos") or []
        lig_ = [("D" if tr_[0]["enr"][w][1] else ("Yn" if w else "YN")) for w in (0, 1)] if tr_ else []
        grupo(("trafo", k), x, y1 + 60, "trafo", lig_, [n_mt, n_sec(k)])
        notas += _nota(x + 24, y1 + 48, rot.get(f"trafo{k}", rot.get("trafo", f"Trafo {k}")))
        D.fio(x, y1 + 100, x, y1 + 120)
        if cabo_t:
            grupo(("cabo_t", k), x, y1 + 150, "cabo", [], [f"T{k}", "TJ" if ("cabo_g", 0) in bl else "TR"], 30)
            notas += _nota(x + 14, y1 + 142, rot.get(f"cabo_t{k}", "Cabos do secundario"), 8)
            D.fio(x, y1 + 180, x, y1 + 200)
        else:
            D.fio(x, y1 + 120, x, y1 + 200)
    y2 = y1 + 200
    D.fio(min(xt), y2, max(xt), y2)
    D.fio(cx, y2, cx, y2 + 20)
    if ("cabo_g", 0) in bl:
        grupo(("cabo_g", 0), cx, y2 + 50, "cabo", [], ["TJ", "TR"], 30)
        notas += _nota(cx + 14, y2 + 42, rot.get("cabo_g", "Barramento ate o QGBT"), 8)
    else:
        D.fio(cx, y2 + 20, cx, y2 + 80)
    medidor(("tc", "BUS"), cx, y2 + 100)
    notas += _nota(cx + 24, y2 + 92, "TC geral (carga + filtro)", 8, 0, 0x0000C0)
    y3 = y2 + 140
    x_e, x_d = XI - 100, XI + PX * (len(inv) - 1) + 100
    mod = sorted(k for t, k in bl if t == "ahf")
    paineis = rot.get("paineis") or ([("AHF", len(mod))] if mod else [])          # [(nome do painel, nº de módulos)]
    pas = sorted(k for t, k in bl if t == "passivo")
    PM, XM = 120, x_d + 120 + 120 * len(pas)
    for i, k in enumerate(pas):                              # filtros passivos pendurados na barra
        x = x_d + 100 + 120 * i
        D.fio(x, y3, x, y3 + 20)
        grupo(("passivo", k), x, y3 + 60, "passivo", [], ["BUS"])
        notas += _nota(x + 20, y3 + 44, rot.get(f"passivo{k}", rot.get("passivo", f"Filtro {k + 1}")), 8)
    x_d = x_d + 100 + 120 * (len(pas) - 1) if pas else x_d
    if mod:
        x_d = XM + PM * (len(mod) - 1) + 80 * (len(paineis) - 1)
    D.fio(cx, y2 + 120, cx, y3)
    D.fio(x_e, y3, x_d, y3)                                   # barra geral
    D.sonda_v(x_e, y3, "BUS")
    notas += _nota(x_e + 20, y3 - 22, rot.get("barra", "QGBT - barra 380 V"), 10, 1)
    medidor(("tc", "FD"), cx, y3 + 40)
    D.fio(cx, y3, cx, y3 + 20)
    notas += _nota(cx + 24, y3 + 32, "TC da carga", 8, 0, 0x0000C0)
    ncab = sum(t == "cabo_ahf" for t, _k in bl)
    if ncab > 1 and not rot.get("paineis"):                   # módulos de cada painel: lidos dos medidores AO…-XBp do próprio deck
        cont = [0] * ncab
        for g in el:
            m_ = re.fullmatch(r"XB(\d?)A?", g.get("n2", ""))
            if g["tipo"] in ("med", "med3") and m_ and _modulo([g["n1"]]) is not None and (g["tipo"] == "med3" or g["n2"].endswith("A")):
                cont[int(m_.group(1) or 0)] += 1
        paineis = [(f"PAINEL {i + 1}", n) for i, n in enumerate(cont)]
    if n_ab == "XB" and (len(paineis) != ncab or sum(n for _p, n in paineis) != len(mod)):
        raise ValueError("unifilar: paineis do AHF nao batem com os alimentadores do deck")
    ini = 0
    for ip, (nome, nm) in enumerate(paineis):                 # cada painel: descida da barra, barra do painel e os módulos em paralelo
        xs = [XM + PM * i + 80 * ip for i in range(ini, ini + nm)]
        xp = xs[0] + (xs[-1] - xs[0]) // 40 * 20
        yp = y3 + 80
        if n_ab.startswith("XB"):                            # cabo entre a barra e o painel do filtro
            yp = y3 + 120
            D.fio(xp, y3, xp, y3 + 20)
            n_ab = "XB" + (str(ip) if ip else "")
            grupo(("cabo_ahf", ip), xp, y3 + 50, "cabo", [], ["BUS", n_ab], 30)
            notas += _nota(xp + 14, y3 + 42, rot.get("cabo_ahf", "Cabo do filtro"), 8)
            D.fio(xp, y3 + 80, xp, yp)
        else:
            D.fio(xp, y3, xp, yp)
        D.fio(xs[0], yp, xs[-1], yp)
        notas += _nota(xs[0], yp - 22, nome, 9, 1)
        for x, k in zip(xs, mod[ini:ini + nm]):
            D.fio(x, yp, x, yp + 20)
            grupo(("ahf", k), x, yp + 60, "ahf", [f"MODULO {k + 1}"] + rot.get("modulo", "ponte 3 niveis|LCL").split("|"), [n_ab])
        ini += nm
    if ("ctrl_ahf", 0) in bl:
        s.extend(_grupo(XM, y3 + 280, "CTRLAHF", "controle", ["CONTROLE", "MODELS"], [], _interior(bl[("ctrl_ahf", 0)], bases, []),
                        extra=[l for l in str(rot.get("ctrl_dados", "")).split("\n") if l]))
        feito.add(("ctrl_ahf", 0))
        notas += _nota(XM + 60, y3 + 266, rot.get("ctrl_ahf", "Controle dos modulos (MODELS)\nLe o TC geral, a tensao da barra e a corrente de cada modulo"), 8)
    y4 = y3 + 80
    D.fio(cx, y3 + 60, cx, y4)
    D.fio(XI, y4, XI + PX * (len(inv) - 1), y4)
    for i, k in enumerate(inv):
        x, yy = XI + PX * i, y4
        D.fio(x, yy, x, yy + 20)
        grupo(("cabo_e", k), x, yy + 50, "cabo", [], ["FD", f"DV{suf[k]}"], 30)
        notas += _nota(x + 14, yy + 42, rot.get("cabo_e", "Cabo de entrada"), 8)
        D.fio(x, yy + 80, x, yy + 100)
        grupo(("inversor", k), x, yy + 140, "inversor", [f"INVERSOR {k}"] + rot.get("inversor", "6 pulsos").split("|"), [f"DV{suf[k]}"] + ([f"OI{suf[k]}"] if ("cabo_m", k) in bl else []))
        if ("cabo_m", k) not in bl:
            continue
        D.fio(x, yy + 180, x, yy + 200)
        grupo(("cabo_m", k), x, yy + 230, "cabo", [], [f"OI{suf[k]}", n_mot(k)], 30)
        notas += _nota(x + 14, yy + 222, rot.get("cabo_m", "Cabo do motor"), 8)
        D.fio(x, yy + 260, x, yy + 280)
        grupo(("motor", k), x, yy + 320, "motor", [], [n_mot(k)])
        notas += _nota(x - 36, yy + 354, rot.get("motor", "Motor"), 8)
    if ("controle", 0) in bl:
        s[:0] = _grupo(x_e - 60, y4 + 140, "PWMCOMUM", "controle", ["CONTROLE", "PWM comum"], [], _interior(bl[("controle", 0)], bases, []), "", 1)
        feito.add(("controle", 0))
    if set(bl) - feito:
        raise ValueError(f"unifilar: equipamentos sem lugar no desenho: {sorted(set(bl) - feito)}")
    if titulo:
        notas += _nota(x_e - 60, 2960, titulo, 12, 1)
    return _gravar(d, s, D, notas, arquivo, x_e - 120, 2940)


def _gravar(d, s, D, notas, arquivo, tx, ty) -> str:
    notas = notas + _nota(tx + 60, ty + 45, "Dois cliques: dados do equipamento. Ctrl+G: circuito interno.\nPara rodar: marcar 'Skip Same node name test' (aba Simulation) e apertar F2", 8, 0, 0x808080)
    x = ['<?xml version="1.0"?>', '<project Application="ATPDraw" Version="7" VersionXML="1">',
         f'  <header Timestep="{_g(d["dt"])}" Tmax="{_g(d["tmax"])}" XOPT="0" COPT="0" EPSILN="1E-12" SysFreq="60" TopLeftX="{tx}" TopLeftY="{ty}">',
         f'    <header_output IOUT="999999" IPLOT="{d["iplot"]}" ICAT="1" MEMSAVE="0" AutoError="true" AutoCode="1" IDOUBLE="1" KSSOUT="0" MAXOUT="1"/>',
         '    <header_format SORT_C="true" SORT_O="true" SORT_X="false" FORCE_V="false" AutoPath="false" AutoCode="1" ExactPE="false" PL4Comments="false" '
         f'TACSHybrid="{"true" if d["hibrido"] else "false"}"/>', '    <header_um INITUM="0" INPU="0" ICOMP="1"/>', "  </header>", "  <objects>"]
    x += s + D.serializar() + notas + ["  </objects>", '  <variables NumSim="1" IOPCVP="0" UseParser="false"/>', "</project>", ""]
    with open(arquivo, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write("\n".join(x))
    return arquivo


def dividir_senoidal(d, el, bases) -> Dict[tuple, Dict[str, Any]]:
    """Filtro senoidal: inversor (fontes PWM em VL) - TC - reator LI-CP - capacitores - cabo C01... - TC - motor MI."""
    nb = lambda n: R._base(n, bases) or n
    out: Dict[tuple, Dict[str, Any]] = {}
    for g in el:
        ns = [x for x in (nb(g["n1"]), nb(g.get("n2", ""))) if x]
        if g["tipo"] == "med3":
            ch = ("tc", ns[-1])
        elif set(ns) == {"LI", "CP"}:
            ch = ("reator", 0)
        elif any(x.startswith("KM") or x in ("NCF", "CD") for x in ns):
            ch = ("capacitor", 0)
        elif "MI" in ns or ns == ["NMOT"]:
            ch = ("motor", 1)
        elif all(re.fullmatch(r"C\d+|CP|MT", x) for x in ns):
            ch = ("cabo_m", 1)
        else:
            raise ValueError(f"unifilar senoidal: elemento sem equipamento {g}")
        out.setdefault(ch, _vazio())["el"].append(g)
    inv = out.setdefault(("inversor", 1), _vazio())
    inv["f60"], inv["tin"] = list(d["f60"]), [(i + 1, tp, n) for i, (tp, n) in enumerate(d["tacs_in"])]
    inv["tacs"] = [(len(d["tacs_in"]) + i + 1, n, e) for i, (n, e) in enumerate(d["tacs98"])]
    out.setdefault(("motor", 1), _vazio())["f14"] = list(d["f14"])
    return out


def _senoidal(d, el, bases, arquivo, titulo, rot) -> str:
    bl = dividir_senoidal(d, el, bases)
    _tensoes(d, bl, bases, ["CP"])
    nos = {R._base(n, bases) or n for g in el for n in (g["n1"], g.get("n2", "")) if n}
    D, s, notas, x, y = _Desenho(), [], [], 3400, 3000

    def grupo(ch, y, tipo, linhas, ext, hp):
        pinos = [(n, 0, p) for n, p in zip(ext, hp)]
        s.extend(_grupo(x, y, _asc(ch[0]).upper()[:10], tipo, linhas, pinos, _interior(bl.pop(ch), bases, ext), "", 0))

    def tc(ch, y, nota):
        g = bl.pop(ch)["el"][0]
        D.comp("PROBE_I", x, y, R._nos("PROBE_I", {"IN": g["n1"], "OUT": g["n2"]}, {"IN": 3, "OUT": 3, "CURR": 3}, off=("CURR",)),
               R._dados("PROBE_I", SCALE=1, FREQ=60, TIME=0), angulo=270, extra=' NumPhases="3"', probe=True)
        notas.extend(_nota(x + 24, y - 8, nota, 8, 0, 0x0000C0))
    notas += _nota(x - 220, y - 100, titulo, 12, 1)
    grupo(("inversor", 1), y, "inversor", ["INVERSOR"] + rot.get("inversor", "PWM").split("|"), ["VL"], [40])
    D.fio(x, y + 40, x, y + 60)
    tc(("tc", "LI"), y + 80, "TC na saida do inversor")
    D.fio(x, y + 100, x, y + 120)
    grupo(("reator", 0), y + 160, "reator", [], ["LI", "CP"], [-40, 40])
    notas += _nota(x + 14, y + 152, rot.get("reator", "Reator do filtro senoidal"), 8)
    D.fio(x, y + 200, x, y + 220)
    D.fio(x, y + 220, x, y + 240)
    xs = x
    if ("capacitor", 0) in bl:
        xs = xc = x + 200
        D.fio(x, y + 220, xc, y + 220)
        D.fio(xc, y + 220, xc, y + 240)
        s.extend(_grupo(xc, y + 280, "CAPACITOR", "capacitor", [], [("CP", 0, -40)], _interior(bl.pop(("capacitor", 0)), bases, ["CP"])))
        notas += _nota(xc + 20, y + 268, rot.get("capacitor", "Capacitores do filtro senoidal"), 8)
    D.sonda_v(xs, y + 220, "CP")
    fim = "MT" if "MT" in nos else "MI"
    grupo(("cabo_m", 1), y + 280, "cabo", [], ["CP", fim], [-40, 40])
    notas += _nota(x + 14, y + 272, rot.get("cabo_m", "Cabo do motor"), 8)
    D.fio(x, y + 320, x, y + 340)
    if ("tc", "MI") in bl:
        tc(("tc", "MI"), y + 360, "TC no motor")
        D.fio(x, y + 380, x, y + 400)
    else:
        D.fio(x, y + 340, x, y + 400)
    grupo(("motor", 1), y + 440, "motor", [], ["MI"], [-40])
    notas += _nota(x + 30, y + 432, rot.get("motor", "Motor"), 8)
    if bl:
        raise ValueError(f"unifilar senoidal: equipamentos sem lugar no desenho: {sorted(bl)}")
    return _gravar(d, s, D, notas, arquivo, x - 260, y - 120)


def _banco(d, el, bases, arquivo, titulo, rot) -> str:
    """Banco de capacitores por estágios (transitórios): rede - barra - contatora K0i - reator - capacitores em cada estágio."""
    bl: Dict[tuple, Dict[str, Any]] = {}
    for g in el:
        ns = [R._base(n, bases) or n for n in (g["n1"], g.get("n2", "")) if n]
        m = re.search(r"[KL]0(\d)", " ".join(ns))
        if "SRC" in ns:
            ch = ("rede", 0)
        elif m and g["tipo"] == "swt":
            ch = ("contatora", int(m.group(1)))
        elif m and any(n.startswith("K") for n in ns):
            ch = ("reator", int(m.group(1)))
        elif m:
            ch = ("capacitor", int(m.group(1)))
        else:
            raise ValueError(f"unifilar do banco: elemento sem equipamento {g}")
        bl.setdefault(ch, _vazio())["el"].append(g)
    for f in d["f14"]:
        bl.setdefault(("rede", 0) if f["no"].startswith("SRC") else ("carga", 0), _vazio())["f14"].append(f)
    _tensoes(d, bl, bases, ["BUS"])
    est = sorted(k for t, k in bl if t == "contatora")
    D, s, notas, X, y, P = _Desenho(), [], [], 3200, 3000, 160
    cx = X + P * (len(est) - 1) // 40 * 20

    def grupo(ch, x, y, tipo, linhas, ext, hp):
        s.extend(_grupo(x, y, _asc(f"{ch[0]}{ch[1] or ''}").upper()[:10], tipo, linhas, [(n, 0, p) for n, p in zip(ext, hp)], _interior(bl.pop(ch), bases, ext)))
    grupo(("rede", 0), cx, y, "rede", [], ["BUS"], [40])
    notas += _nota(cx + 30, y - 12, rot.get("rede", "Rede + transformador (secundario)"))
    yb = y + 80
    D.fio(cx, y + 40, cx, yb)
    D.fio(X - 60, yb, X + P * (len(est) - 1) + 100, yb)
    D.sonda_v(X - 60, yb, "BUS")
    notas += _nota(X - 40, yb - 22, rot.get("barra", "Barra do banco"), 10, 1)
    if ("carga", 0) in bl:
        xc = X + P * (len(est) - 1) + 100
        D.fio(xc, yb, xc, yb + 20)
        grupo(("carga", 0), xc, yb + 60, "controle", ["CARGA", "harmonicas"], ["BUS"], [-40])
    for i, k in enumerate(est):
        x, n = X + P * i, f"0{k}"
        D.fio(x, yb, x, yb + 20)
        grupo(("contatora", k), x, yb + 60, "contatora", [], ["BUS", "K" + n], [-40, 40])
        notas += _nota(x + 14, yb + 52, f"K{k}", 9)
        D.fio(x, yb + 100, x, yb + 120)
        grupo(("reator", k), x, yb + 160, "reator", [], ["K" + n, "L" + n], [-40, 40])
        notas += _nota(x + 14, yb + 152, rot.get(f"reator{k}", rot.get("reator", f"Reator {k}")), 8)
        D.fio(x, yb + 200, x, yb + 220)
        grupo(("capacitor", k), x, yb + 260, "capacitor", [], ["L" + n], [-40])
        notas += _nota(x + 18, yb + 252, rot.get(f"capacitor{k}", rot.get("capacitor", f"Capacitor {k}")), 8)
    notas += _nota(X - 60, y - 60, titulo, 12, 1)
    if bl:
        raise ValueError(f"unifilar do banco: equipamentos sem lugar no desenho: {sorted(bl)}")
    return _gravar(d, s, D, notas, arquivo, X - 120, y - 80)


EN = [("Rede da concessionaria (MT)", "Utility supply (MV)"), ("Rede + transformador (secundario)", "Supply + transformer (secondary)"),
      ("Cabos do secundario", "Secondary cables"), ("Barramento ate o QGBT", "Busway to the main switchboard"), ("TC geral (carga + filtro)", "Main CT (load + filter)"),
      ("TC da carga", "Load CT"), ("TC na saida do inversor", "CT at drive output"), ("TC no motor", "CT at motor"), ("QGBT - barra", "Main switchboard - busbar"),
      ("Barra do banco", "Capacitor bank busbar"), ("Cabo do filtro", "Filter feeder"), ("Cabo de entrada", "Drive feeder"), ("Cabo do motor", "Motor cable"),
      ("Controle dos modulos (MODELS)", "Module control (MODELS)"), ("Le o TC geral, a tensao da barra e a corrente de cada modulo", "Reads main CT, busbar voltage and each module current"),
      ("Reator do filtro senoidal", "Sine filter reactor"), ("Capacitores do filtro senoidal", "Sine filter capacitors"), ("Reator", "Reactor"), ("Capacitor", "Capacitor"),
      ("ponte 3 niveis", "3-level bridge"), ("ponte 2 niveis", "2-level bridge"), ("6 pulsos", "6-pulse"), ("PWM comum", "common PWM"), ("INVERSOR", "DRIVE"), ("CONTROLE", "CONTROL"),
      ("MODULO", "MODULE"), ("PAINEL", "PANEL"), ("Trafo", "Transformer"), ("Filtro", "Filter"), ("CARGA", "LOAD"), ("harmonicas", "harmonics"),
      (" - com filtro", " - with filter"), (" - sem filtro", " - without filter"), ("Dois cliques: dados do equipamento. Ctrl+G: circuito interno.\nPara rodar: marcar 'Skip Same node name test' (aba Simulation) e apertar F2",
                                                                              "Double-click: equipment data. Ctrl+G: inner circuit.\nTo run: tick 'Skip Same node name test' (Simulation tab) and press F2")]


EN += [("impedancia da rede ate o ponto de entrega", "supply impedance up to the point of delivery"), ("capacitancia da media tensao", "medium-voltage capacitance"),
       ("ramo de alta frequencia do trafo", "transformer high-frequency branch"), ("capacitancia entre alta e baixa, por fase", "HV-LV capacitance per phase"),
       ("capacitancia para a terra, por fase", "capacitance to earth per phase"), ("reator do lado do conversor", "converter-side reactor"),
       ("reator do lado da rede", "grid-side reactor"), ("capacitor do filtro de saida (LCL)", "output filter capacitor (LCL)"), ("resistor de pre-carga", "pre-charge resistor"),
       ("barramento CC (cada metade)", "DC link (each half)"), ("snubber das chaves", "switch snubber"), ("capacitor X de entrada", "input X capacitor"),
       ("capacitor Y para a terra", "Y capacitor to earth"), ("snubber dos diodos", "diode snubber"), ("indutor do barramento CC", "DC-link choke"),
       ("capacitor do barramento CC", "DC-link capacitor"), ("capacitancia do motor para a terra", "motor capacitance to earth"), ("motor equivalente por fase", "equivalent motor per phase"),
       ("trecho central do cabo", "cable middle section"), ("trecho de cada ponta do cabo", "cable end sections"), ("capacitancia entre fases", "phase-to-phase capacitance"),
       ("capacitancia do cabo ou barramento para a terra (por ponta)", "cable or busbar capacitance to earth (per end)"), ("efeito pelicular (alta frequencia)", "skin effect (high frequency)"),
       ("impedancia serie por fase", "series impedance per phase"), ("resistor de descarga do barramento CC", "DC-link discharge resistor"),
       ("dispersao do trafo por fase, referida a baixa", "transformer leakage per phase, referred to LV"),
       ("resistor em paralelo (perdas em alta frequencia ou descarga)", "parallel resistor (high-frequency losses or discharge)"), ("resistencia serie do capacitor", "capacitor series resistance"),
       ("unidade auxiliar do ramo de alta frequencia", "auxiliary unit of the high-frequency branch"),
       ("transformador saturavel: p = alta, s = baixa, por fase", "saturable transformer: p = HV, s = LV, per phase"),
       ("fonte da rede em cada frequencia (Hz), fase-terra", "supply source at each frequency (Hz), phase-to-earth"), ("instante de cada polo da contatora", "contactor pole instants"),
       ("Circuito interno completo: selecionar o bloco e apertar Ctrl+G", "Full inner circuit: select the block and press Ctrl+G"),
       ("Controle: valores no botao Help; editar com Ctrl+G", "Control: values under Help; edit with Ctrl+G"),
       ("tensao CC de referencia (V)", "DC voltage reference (V)"), ("taxa de compensacao (1 = 100 %)", "compensation rate (1 = 100 %)"),
       ("amortecimento da ressonancia (S por fase)", "resonance damping (S per phase)"), ("limite rms, soma dos modulos (A)", "rms limit, sum of modules (A)"),
       ("limite de pico de cada modulo (A)", "peak limit of each module (A)"), ("instante em que o filtro liga (s)", "filter start instant (s)"),
       ("duracao da rampa de entrada (s)", "start ramp duration (s)"), ("ganhos (calculados pela plataforma)", "gains (calculated by the platform)"),
       ("malha de corrente (V/A)", "current loop (V/A)"), ("tensao CC, proporcional (A/V)", "DC voltage, proportional (A/V)"),
       ("tensao CC, integral por amostra (A/V)", "DC voltage, integral per sample (A/V)"), ("ordens harmonicas compensadas", "compensated harmonic orders"),
       ("limite de cada ordem, soma dos modulos (A pico; 0 desliga a ordem)", "limit per order, sum of modules (A peak; 0 disables it)"),
       ("fixos: dependem do passo do ATP; mudar so pela plataforma", "fixed: tied to the ATP time step; change in the platform only"),
       ("frequencia de chaveamento (Hz)", "switching frequency (Hz)"), ("PARAMETROS DO CONTROLE: EDITAR AQUI", "CONTROL PARAMETERS: EDIT HERE"),
       ("FIM DOS PARAMETROS", "END OF PARAMETERS"), ("amostragem (s), ", "sampling (s), "), (" por ciclo", " per cycle"),
       ("Chaveamento ", "Switching "), (", ponte de ", ", bridge levels "), (" niveis, tempo morto ", ", dead time "), ("Tensao do barramento CC", "DC-link voltage"),
       ("Modulos ", "Modules "), (", controle: ", ", control: "), ("Taxa de compensacao", "Compensation rate"), ("Amortecimento ativo", "Active damping"),
       (" S por modulo (PREMISSA)", " S per module (ASSUMPTION)")]


def ingles(xml: str, saida: str = "") -> str:
    """A mesma rede com os textos do desenho em inglês (só notas e legendas dos blocos; nada da simulação muda)."""
    with open(xml, encoding="utf-8") as h:
        x = h.read()

    def tr(m):
        t = m.group(2)
        for a, b in sorted(EN, key=lambda p: -len(p[0])):
            t = t.replace(escape(a), escape(b))
        return m.group(1) + t + m.group(3)

    def tr_models(m):                                        # comentários do MODELS (depois de "--"); o cartão tem no máximo 80 colunas
        t = m.group(2)
        for a, b in sorted(EN, key=lambda p: -len(p[0])):
            t = t.replace(a, b)
        return t[:80]
    x = re.sub(r"(<(?:text_content|icon_text|helpstring|comment)\b[^>]*>)([^<]*)(</)", tr, x)
    x = re.sub(r"(^|(?<=[\n>\"]))((?: {2}\w+ \{VAL: [^\n]*? +)?-- [^\n<\"]*)()", tr_models, x)
    with open(saida or xml, "w", encoding="utf-8", newline="\n") as h:
        h.write(x)
    return saida or xml


def ao_lado(texto: str, xml: str, titulo: str = "", resumo=None) -> str:
    """Ponto único da plataforma (REQ-SIM-011/012): unifilar em blocos conferido; se a rede tiver nó que o unifilar não conhece, o
    esquema completo (fsen.atpdraw_rede). Textos dos equipamentos: <nome>_rotulos.json ao lado (editável). Devolve qual desenho saiu."""
    rot, arq = {}, re.sub(r"(_ATPDraw)?\.xml(\.novo)?$", "", xml) + "_rotulos.json"
    if os.path.exists(arq):
        with open(arq, encoding="utf-8") as h:
            rot = json.load(h)
    try:
        gerar_unifilar(texto, xml, rot.get("titulo", titulo), rot)
        c = conferir(texto, xml)
        if not c["ok"]:
            raise ValueError(f"unifilar não conferiu com o deck: {c}")
        return "unifilar"
    except (ValueError, KeyError, StopIteration, NotImplementedError) as e:
        if "TRANSFORMER" in texto:                           # o esquema antigo não tem o trafo pronto: melhor falhar do que sair incompleto
            raise ValueError(f"unifilar: {type(e).__name__} {e}") from e
        R.gerar_xml_rede(texto, xml, titulo, resumo or {})
        c = R.conferir(texto, xml)
        if not c["ok"]:
            raise ValueError("o desenho não conferiu com o deck") from e
        return "esquema"


def curtos(objs) -> List[List[str]]:
    """Nós de nomes diferentes que se encostam, no desenho e dentro de cada grupo."""
    pai: Dict[Any, Any] = {}

    def acha(p):
        pai.setdefault(p, p)
        while pai[p] != p:
            p = pai[p]
        return p
    nomes, ruins = [], []
    for o in objs:
        if o.tag == "conn":
            c = o.find("conn_content")
            a, b = [(int(c.get(f"Pos{k}X")), int(c.get(f"Pos{k}Y"))) for k in (1, 2)]
            pai[acha(a)] = acha(b)
        elif o.tag == "comp":
            c = o.find("comp_content")
            for n in c.findall("node"):
                if not n.get("Disabled"):
                    rx, ry = _rot(int(n.get("PosX")), int(n.get("PosY")), int(c.get("Angle", 0)))
                    nomes.append(((int(c.get("PosX")) + rx, int(c.get("PosY")) + ry), n.get("Value") or ("<terra>" if n.get("Ground") else "<sem nome>")))
            if o.find("objects") is not None:
                ruins += curtos(o.find("objects"))
    g: Dict[Any, set] = {}
    for p, v in nomes:
        g.setdefault(acha(p), set()).add(v)
    return ruins + [sorted(v) for v in g.values() if len(v) > 1]


def conferir(deck, arquivo: str) -> Dict[str, Any]:
    """Todo cartão do deck no desenho (contagem por tipo) e nenhum nó encostado, dentro e fora dos blocos."""
    r = R.conferir(deck, arquivo)
    dk = R.ler_deck(deck["texto"] if isinstance(deck, dict) else str(deck))
    r["trafos"] = (len(dk["trafos"]), open(arquivo, encoding="utf-8").read().count('<comp Name="SATTRAFO1"'))
    r["nos_encostados"] = curtos(ET.parse(arquivo).getroot().find("objects"))
    r["ok"] = not r["nos_encostados"] and all(v[0] == v[1] for v in r.values() if isinstance(v, tuple))
    return r
