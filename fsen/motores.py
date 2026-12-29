"""Motores de cálculo cruzados (REQ-SIM-027, 030, 031, 032): cada motor é comparado só na faixa em que vale.

Grupo FREQUÊNCIA (regime, fasorial por ordem): Python (matriz nodal), OpenDSS e PTW HI_WAVE (relatório gravado pelo programa).
Grupo TEMPO (transitórios eletromagnéticos): ATP, ATPDraw e Python (fsen/emt.py).
Entre os grupos: a mesma corrente harmônica (medida ou calculada no tempo) tem de dar a mesma tensão por ordem.
Os limites são critério próprio, não de norma: 1 % ATP × ATPDraw; 5 % por ordem entre motores; 10 % na distorção total × medição.
"""
from __future__ import annotations

import math
import os
import re
import tempfile
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

MOTORES = {
    "python_f": dict(nome="Python – frequência", grupo="frequencia"),
    "opendss": dict(nome="OpenDSS", grupo="frequencia"),
    "ptw": dict(nome="PTW HI_WAVE (relatório gravado)", grupo="frequencia"),
    "atp": dict(nome="ATP", grupo="tempo"),
    "atpdraw": dict(nome="ATPDraw", grupo="tempo"),
    "python_t": dict(nome="Python – transitórios", grupo="tempo"),
    "medicao": dict(nome="Medição de campo", grupo="medicao"),
}
LIMITES = dict(atp_atpdraw=1.0, ordem=5.0, dht_medicao=10.0)     # %
# o que cada tipo de filtro exige; o que faltar sai declarado como não conferido
EXIGE = {
    "sintonizado": ("frequencia", "tempo"), "dessintonizado": ("frequencia", "tempo"), "amortecido": ("frequencia", "tempo"),
    "ahf": ("frequencia", "tempo"), "svg": ("frequencia", "tempo"), "hibrido": ("frequencia", "tempo"), "senoidal": ("tempo",),
    "sem_filtro": ("frequencia", "tempo"),
}


class Rede:
    """Rede por fase: ramos R-L-C série (Ω, H, F), fontes de corrente por ordem. X cresce com a ordem, R constante."""

    def __init__(self, f1: float = 60.0):
        self.f1, self.ramos, self.inj = f1, [], {}

    def ramo(self, a: str, b: str, R: float = 0.0, L: float = 0.0, C: float = 0.0) -> None:
        self.ramos.append((a, b, float(R), float(L), float(C)))

    def corrente(self, no: str, espectro: Dict[int, complex]) -> None:
        d = self.inj.setdefault(no, {})
        for h, i in espectro.items():
            d[int(h)] = d.get(int(h), 0) + complex(i)

    def nos(self) -> List[str]:
        return sorted({n for r in self.ramos for n in r[:2] if n})

    def ordens(self) -> List[int]:
        return sorted({h for d in self.inj.values() for h in d})

    # ------------------------------------------------------------------ Python
    def _y(self, h: float) -> Tuple[Dict[str, int], np.ndarray]:
        k = {n: i for i, n in enumerate(self.nos())}
        Y = np.zeros((len(k), len(k)), complex)
        w = 2 * math.pi * self.f1 * h
        for a, b, R, L, C in self.ramos:
            z = R + 1j * w * L + (1 / (1j * w * C) if C else 0)
            if z == 0:
                raise ValueError(f"ramo {a}-{b} sem impedância")
            for p, q in ((a, b), (b, a)):
                if p:
                    Y[k[p], k[p]] += 1 / z
                    if q:
                        Y[k[p], k[q]] -= 1 / z
        return k, Y

    def python(self) -> Dict[str, Dict[int, complex]]:
        out: Dict[str, Dict[int, complex]] = {n: {} for n in self.nos()}
        for h in self.ordens():
            k, Y = self._y(h)
            i = np.zeros(len(k), complex)
            for n, d in self.inj.items():
                i[k[n]] += d.get(h, 0)
            v = np.linalg.solve(Y, i)
            for n in k:
                out[n][h] = complex(v[k[n]])
        return out

    def impedancia(self, no: str, ordens) -> np.ndarray:
        """Módulo da impedância vista do nó: mostra a ressonância."""
        z = []
        for h in ordens:
            k, Y = self._y(h)
            e = np.zeros(len(k), complex)
            e[k[no]] = 1
            z.append(abs(np.linalg.solve(Y, e)[k[no]]))
        return np.array(z)

    # ------------------------------------------------------------------ OpenDSS
    def opendss(self) -> Optional[Dict[str, Dict[int, float]]]:
        """A mesma rede resolvida pelo OpenDSS, uma ordem por vez (módulos, V eficaz). None se não estiver instalado."""
        try:
            from py_dss_interface import DSS
        except ImportError:
            return None
        d = DSS()
        out: Dict[str, Dict[int, float]] = {n: {} for n in self.nos()}
        k = {n: "n%d" % i for i, n in enumerate(self.nos())}
        for h in self.ordens():
            f = self.f1 * h
            w = 2 * math.pi * self.f1
            c = ["clear", "set defaultbasefrequency=%g" % self.f1,
                 # fonte exigida pelo programa, isolada por 1 TΩ: não participa
                 "new circuit.r basekv=1 pu=0.000001 phases=1 bus1=iso r1=1e6 x1=1e6 r0=1e6 x0=1e6"]
            for j, (a, b, R, L, C) in enumerate(self.ramos):
                p, q = k.get(a), k.get(b)
                if not p:
                    p, q = q, None
                m = p
                if C:                                             # C em série com o R-L: nó interno só quando os dois existem
                    if R or L:
                        m = "m%d" % j
                        c.append(f"new reactor.r{j} phases=1 bus1={p}.1 bus2={m}.1 r={R:.12g} x={w * L:.12g}")
                    c.append(f"new capacitor.c{j} phases=1 bus1={m}.1 bus2={(q + '.1') if q else m + '.0'} cuf={C * 1e6:.12g} kv=1")
                else:
                    c.append(f"new reactor.r{j} phases=1 bus1={p}.1 bus2={(q + '.1') if q else p + '.0'} r={R:.12g} x={w * L:.12g}")
            for j, (n, e) in enumerate(self.inj.items()):
                i = e.get(h, 0)
                c.append(f"new isource.i{j} phases=1 bus1={k[n]}.1 amps={abs(i):.12g} angle={math.degrees(np.angle(i)):.9g} frequency={f:g} basefreq={self.f1:g}")
            c += ["set mode=direct" if h == 1 else "set mode=snapshot", "set frequency=%g" % f, "calcv", "solve mode=direct"]
            for x in c:
                d.text(x)
            for n in k:
                d.circuit.set_active_bus(k[n])
                v = d.bus.vmag_angle
                out[n][h] = float(v[0]) if len(v) else float("nan")
        return out


def dht(v: Dict[int, Any], v1: float) -> float:
    return 100 * math.sqrt(sum(abs(x) ** 2 for h, x in v.items() if h > 1)) / v1


def ler_hiwave(arquivo: str) -> Dict[str, Any]:
    """Relatório HW_*.RPT gravado pelo PTW: fonte harmônica (%), tensão por ordem em cada barra e DHT."""
    L = [re.sub("[³º]", "|", x.rstrip()) for x in open(arquivo, encoding="latin-1") if x.strip()]
    d: Dict[str, Any] = dict(fonte={}, barras={}, filtros=[])
    barra, em_fonte = None, False
    for x in L:
        if "HARMONIC SOURCE " in x and "INDEX" not in x:
            em_fonte = True
        if "S O U R C E   I N D E X" in x:
            em_fonte = False
        m = re.match(r"\s*\|\s+(\d+)\s*\|\s*([\d.]+)\|\s*(-?[\d.]+)\|", x)
        if em_fonte and m:
            d["fonte"][int(m[1])] = (float(m[2]), float(m[3]))
        if "CURRENT  SPECTRUM" in x:
            barra = None
        m2 = re.search(r"Bus:\s+(.+?) \(([\d.]+)V\)", x)
        if m2:
            barra = m2[1].strip()
            d["barras"].setdefault(barra, dict(V={}, kV=float(m2[2]) / 1e3))
        elif barra and m:
            d["barras"][barra]["V"].setdefault(int(m[1]), (float(m[2]), float(m[3])))
        m3 = re.search(r"V_THD\(%\):\s*([\d.]+)", x)
        if barra and m3:
            d["barras"][barra]["dht"] = float(m3[1])
        m4 = re.match(r"\s*\|(.{16})\|(.{16})\|\s*(\d+)\|\s*(\d+)\|\s*(\w+)\|\s*(\w+)\|\s*([\d.]+)\|\s*([\d.]+)\|\s*([\d.]+)\|", x)
        if m4 and "Tuned" in m4[6]:
            d["filtros"].append(dict(nome=m4[1].strip(), barra=m4[2].strip(), V_nom=float(m4[4]), kvar=float(m4[7]), ordem=float(m4[8]), Q=float(m4[9])))
    # o quadro de dados imprime a sintonia arredondada para inteiro; o espectro do filtro dá o valor usado: VL/VC = (h/ho)²
    txt = "\n".join(L)
    for f in d["filtros"]:
        i = txt.find("Filter Name:  " + f["nome"])
        m = re.search(r"\|\s+5\s+\|(.+)\|", txt[i:i + 4000]) if i >= 0 else None
        c = [x.strip() for x in m[1].split("|")] if m else []
        if len(c) >= 9 and c[7] and c[8] and float(c[8]):
            f["ordem"] = round(5 / math.sqrt(float(c[7]) / float(c[8])), 3)
    return d


def comparar(res: Dict[str, Dict[str, Any]], tipo: str = "sem_filtro", minimo: float = 0.1, mesma_corrente: bool = True) -> Dict[str, Any]:
    """res = {motor: {"V": {h: volts}, "V1": volts, "dht": %}} → quadro por grupo, com aprovação.

    mesma_corrente=False: os grupos usam correntes de origens diferentes (medida × calculada); entre eles só a distorção total.
    Ordem abaixo de `minimo` % da fundamental não entra (erro relativo sem significado) e isso fica declarado.
    """
    linhas, faltas = [], []
    por = {g: [m for m in res if MOTORES[m]["grupo"] == g] for g in ("frequencia", "tempo", "medicao")}

    def par(a, b, total=False):
        A, B = res[a], res[b]
        V1 = A.get("V1") or 1.0
        hs = [h for h in A.get("V", {}) if h > 1 and h in B.get("V", {}) and 100 * abs(A["V"][h]) / V1 >= minimo]
        dif = {h: 100 * (abs(B["V"][h]) / abs(A["V"][h]) - 1) for h in hs}
        pior = max(dif, key=lambda h: abs(dif[h])) if dif else None
        if total:                                                # correntes de origens diferentes: a ordem a ordem não se compara
            dif, pior = {}, None
        da, db = A.get("dht"), B.get("dht")
        dd = 100 * (db / da - 1) if da and db else None
        med = total or "medicao" in (a, b)
        lim = LIMITES["dht_medicao"] if med else LIMITES["atp_atpdraw"] if {a, b} == {"atp", "atpdraw"} else LIMITES["ordem"]
        ok = (dd is not None and abs(dd) <= lim) if med else (pior is not None and abs(dif[pior]) <= lim)
        linhas.append(dict(a=a, b=b, pior_ordem=pior, pior_pct=None if pior is None else dif[pior], dht_a=da, dht_b=db, dht_pct=dd,
                           limite=lim, criterio="distorção total" if med else "por ordem", ok=ok, ordens=len(hs)))

    for g in ("frequencia", "tempo"):
        for b in por[g][1:]:
            par(por[g][0], b)
        if g in EXIGE.get(tipo, ()) and len(por[g]) < 2:
            faltas.append(f"menos de dois motores no grupo {'da frequência' if g == 'frequencia' else 'do tempo'}")
    if por["frequencia"] and por["tempo"]:
        par(por["tempo"][0], por["frequencia"][0], total=not mesma_corrente)
    for m in por["medicao"]:
        base = (por["tempo"] or por["frequencia"])[:1]
        if base:
            par(m, base[0])
    if not por["medicao"]:
        faltas.append("sem medição de campo")
    reprova = [x for x in linhas if not x["ok"]]
    faltas = [f"{MOTORES[x['a']]['nome']} × {MOTORES[x['b']]['nome']} fora do limite, causa a explicar" for x in reprova] + faltas
    return dict(linhas=linhas, faltas=faltas, situacao="BLOQUEADO" if reprova else "CONFERIDO COM RESSALVA" if faltas else "CONFERIDO")
