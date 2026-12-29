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
LIMITES = dict(atp_atpdraw=1.0, ordem=5.0, ordem_abs=0.05, dht_medicao=10.0)     # %; ordem_abs em % da fundamental, para ordem abaixo de 1 %:
# 5 % do valor ou 0,05 % da nominal é a exatidão exigida do instrumento classe I (IEC 61000-4-7, tabela 1), usada aqui por analogia
# o que cada tipo de filtro exige; o que faltar sai declarado como não conferido
EXIGE = {
    "sintonizado": ("frequencia", "tempo"), "dessintonizado": ("frequencia", "tempo"), "amortecido": ("frequencia", "tempo"),
    "ahf": ("frequencia", "tempo"), "svg": ("frequencia", "tempo"), "hibrido": ("frequencia", "tempo"), "senoidal": ("tempo",),
    "sem_filtro": ("frequencia", "tempo"),
}


def pelicular(r_km: float, f: float, ks: float = 1.0) -> float:
    """1 + ys da IEC 60287-1-1 (efeito pelicular) para um condutor de r_km Ω/km em corrente contínua. Proximidade não incluída."""
    x = math.sqrt(8 * math.pi * f / (r_km / 1000) * 1e-7 * ks)
    if x <= 2.8:
        y = x ** 4 / (192 + 0.8 * x ** 4)
    elif x <= 3.8:
        y = -0.136 - 0.0177 * x + 0.0563 * x * x
    else:
        y = 0.354 * x - 0.733
    return 1 + y


class Rede:
    """Rede por fase: ramos R-L-C série (Ω, H, F), fontes de corrente por ordem. X cresce com a ordem, R constante."""

    def __init__(self, f1: float = 60.0):
        self.f1, self.ramos, self.inj = f1, [], {}
        self.info: List[Dict[str, Any]] = []                      # um por ramo, na mesma ordem: é daqui que sai o desenho
        self.rf: Dict[int, Any] = {}                              # correção de R com a frequência, por ramo
        self.fora: List[Dict[str, Any]] = []                      # equipamento que existe na rede e NÃO entra neste cálculo
        self.barras: Dict[str, str] = {}                          # nome por extenso de cada nó

    def ramo(self, a: str, b: str, R: float = 0.0, L: float = 0.0, C: float = 0.0, tipo: str = "impedancia", nome: str = "", dados=(), r_km: float = 0.0) -> None:
        """dados = linhas de texto com a entrada de placa/catálogo que gerou R, L e C (aparecem no desenho)."""
        self.ramos.append((a, b, float(R), float(L), float(C)))
        self.info.append(dict(tipo=tipo, nome=nome or f"{a}-{b or 'terra'}", dados=list(dados), r_km=r_km))

    def sem_calculo(self, a: str, b: str, tipo: str, nome: str, dados=()) -> None:
        self.fora.append(dict(a=a, b=b, tipo=tipo, nome=nome, dados=list(dados)))

    def corrente(self, no: str, espectro: Dict[int, complex]) -> None:
        d = self.inj.setdefault(no, {})
        for h, i in espectro.items():
            d[int(h)] = d.get(int(h), 0) + complex(i)

    def nos(self) -> List[str]:
        return sorted({n for r in self.ramos for n in r[:2] if n})

    def ordens(self) -> List[int]:
        return sorted({h for d in self.inj.values() for h in d})

    # ------------------------------------------------------------------ Python
    def r_h(self, j: int, h: float) -> float:
        """Resistência do ramo j na ordem h. Sem correção (rf vazio) vale a regra do manual do HI_WAVE: Z = R + j·h·X, R fixo."""
        g = self.rf.get(j)
        return self.ramos[j][2] * (g(h) if g else 1.0)

    def corrigir_r(self, P_trafo: float) -> "Rede":
        """Resistência em função da frequência: cabo pela IEC 60287-1-1 (pelicular); trafo R·(1 + P·h²) (Grady 2012, eq. 5.4, P de 0,01 a 0,10)."""
        for j, i in enumerate(self.info):
            if i["tipo"] == "cabo" and i.get("r_km"):
                self.rf[j] = lambda h, r=i["r_km"]: pelicular(r, self.f1 * h) / pelicular(r, self.f1)
            elif i["tipo"] == "trafo":
                self.rf[j] = lambda h: (1 + P_trafo * h * h) / (1 + P_trafo)
        return self

    def _y(self, h: float) -> Tuple[Dict[str, int], np.ndarray]:
        k = {n: i for i, n in enumerate(self.nos())}
        Y = np.zeros((len(k), len(k)), complex)
        w = 2 * math.pi * self.f1 * h
        for j, (a, b, R, L, C) in enumerate(self.ramos):
            R = self.r_h(j, h)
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

    def impedancia(self, no: str, ordens, complexa: bool = False) -> np.ndarray:
        """Impedância vista do nó: o módulo mostra a ressonância; complexa=True devolve também o ângulo."""
        z = []
        for h in ordens:
            k, Y = self._y(h)
            e = np.zeros(len(k), complex)
            e[k[no]] = 1
            z.append(np.linalg.solve(Y, e)[k[no]])
        return np.array(z) if complexa else np.abs(z)

    # ------------------------------------------------------------------ OpenDSS
    def script_dss(self, h: int) -> List[str]:
        """Comandos do OpenDSS para a ordem h: os mesmos que o cálculo usa e que vão para o arquivo .dss."""
        k = {n: "n%d" % i for i, n in enumerate(self.nos())}
        f, w = self.f1 * h, 2 * math.pi * self.f1
        c = ["clear", "set defaultbasefrequency=%g" % self.f1,
             "new circuit.r basekv=1 pu=0.000001 phases=1 bus1=iso r1=1e6 x1=1e6 r0=1e6 x0=1e6"]
        for j, (a, b, R, L, C) in enumerate(self.ramos):
            R = self.r_h(j, h)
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
        return c + ["set mode=snapshot", "set frequency=%g" % f, "calcv", "solve mode=direct"]

    def gravar_dss(self, arquivo: str, h: int = 5) -> str:
        """Arquivo que abre e roda no OpenDSS (ordem h), com o equipamento de cada linha em comentário."""
        k = {n: "n%d" % i for i, n in enumerate(self.nos())}
        L = ["! Gerado pela Plataforma FSEN - ordem %d (%g Hz); para outra ordem mude 'set frequency' e a corrente da fonte" % (h, h * self.f1),
             "! Nos: " + "; ".join(f"{v} = {self.barras.get(n, n)}" for n, v in k.items())]
        for x in self.script_dss(h):
            m = re.match(r"new (?:reactor|capacitor)\.[rc](\d+) ", x)
            if m:
                e = self.info[int(m[1])]
                L.append("! " + e["nome"] + ": " + "; ".join(e["dados"]))
            L.append(x)
        L += ["show voltages LN nodes"]
        open(arquivo, "w", encoding="latin-1", errors="replace").write("\n".join(L) + "\n")
        return arquivo

    def lido_do_opendss(self) -> Optional[List[Tuple[float, float, float]]]:
        """(R Ω, L H, C F) de cada ramo como o OpenDSS os guardou: prova de que a entrada chegou certa."""
        try:
            from py_dss_interface import DSS
        except ImportError:
            return None
        d = DSS()
        rf, self.rf = self.rf, {}
        for x in self.script_dss(self.ordens()[0]):
            d.text(x)
        self.rf = rf
        w, out = 2 * math.pi * self.f1, []
        num = lambda t: float(re.findall(r"[-+.\deE]+", str(t))[0])
        for j, (_a, _b, R, L, C) in enumerate(self.ramos):
            r = x = c = 0.0
            if R or L or not C:
                r, x = num(d.text(f"? reactor.r{j}.r")), num(d.text(f"? reactor.r{j}.x"))
            if C:
                c = num(d.text(f"? capacitor.c{j}.cuf")) * 1e-6
            out.append((r, x / w, c))
        return out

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
            c = self.script_dss(h)
            for x in c:
                d.text(x)
            for n in k:
                d.circuit.set_active_bus(k[n])
                v = d.bus.vmag_angle
                out[n][h] = float(v[0]) if len(v) else float("nan")
        return out


def ler_entrada_ptw(arquivo: str) -> Dict[str, List[Dict[str, Any]]]:
    """HW_INPUT.RPT gravado pelo PTW: cabos, trafos, concessionária, inversores e motores, como o programa imprimiu."""
    L = [x.rstrip() for x in open(arquivo, encoding="latin-1") if x.strip()]
    d: Dict[str, List[Dict[str, Any]]] = dict(cabos=[], trafos=[], rede=[], inversores=[], motores=[])
    z = lambda t: [float(v) for v in re.findall(r"([\d.]+) \+ J\s*([\d.]+)", t, re.I)[0]]
    sec = ""
    for i, x in enumerate(L):
        for a, b in (("FEEDER  INPUT", "cabo"), ("TRANSFORMER  INPUT", "trafo"), ("GENERATION  DATA", "rede"), ("VFD  INPUT", "vfd"),
                     ("ENERGY  AUDIT", ""), ("MOTOR  LOAD", "motor")):
            if a in x:
                sec = b
        if sec == "cabo" and " METER" in x:
            q = x[47:].split()
            n = next(k for k in range(i + 1, i + 6) if "+/-" in L[k])
            d["cabos"].append(dict(nome=x[1:15].strip(), de=x[15:31].strip(), para=x[31:47].strip(), n=int(q[0]), V=float(q[1]), m=float(q[2]),
                                   mm2=q[4] if len(q) > 5 else "", mat=q[-1], z1=z(L[n]), z0=z(L[n + 1])))
        m = re.match(r" (\S+)\s+(.+?)\s+(D|YG|Y)\s+([\d.]+)\s+(.+?)\s+(D|YG|Y)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$", x) if sec == "trafo" else None
        if m:
            tap = float(re.search(r"Pri\.\s*(-?[\d.]+)", L[i + 3])[1])
            d["trafos"].append(dict(nome=m[1], de=m[2], para=m[5], lig=f"{m[3]}-{m[6]}", V1=float(m[4]), V2=float(m[7]), kva=float(m[9]),
                                    z1=z(L[i + 1]), z0=z(L[i + 2]), tap=tap))
        if sec == "rede" and "Three Phase" in x:
            q = L[i - 1].split()
            a, xr = re.search(r"([\d.]+) AMPS X/R :\s*([\d.]+)", x).groups()
            d["rede"].append(dict(nome=q[-4] if len(q) > 4 else q[-1], barra=L[i - 1][1:16].strip(), A=float(a), xr=float(xr), z1=z(L[i + 2]), z0=z(L[i + 3])))
        if sec == "vfd" and "LineSide" in x:
            q = x[45:].split()
            fp = re.search(r"Power Factor: ([\d.]+)", L[i + 2])
            d["inversores"].append(dict(nome=x[1:15].strip(), de=x[15:30].strip(), para=x[30:45].strip(), V=float(q[0]), kw=float(q[1]), fp=float(fp[1])))
        if sec == "motor" and " HP " in x:
            q = x[1:].split()
            d["motores"].append(dict(barra=q[0], nome=" ".join(q[1:3]), V=float(q[3]), hp=float(q[4].strip("*")), ef=float(q[8]), fp=float(q[9])))
    return d


def rede_do_ptw(entrada: Dict[str, Any], saida: Dict[str, Any], seq0: bool = False, zb_kv: float = 0.38) -> Rede:
    """Monta a rede só com o que está nos dois relatórios do PTW. Tudo referido à baixa tensão, por fase."""
    r, zb, w = Rede(), zb_kv ** 2 / 100, 2 * math.pi * 60
    n = lambda x: f"{x:g}".replace(".", ",")
    tap = {t["de"]: 1 / (1 + t["tap"] / 100) ** 2 for t in entrada["trafos"]}
    k = max(tap.values()) if tap else 1.0
    s = "z0" if seq0 else "z1"
    for g in entrada["rede"]:
        if not seq0:                                              # o triângulo do trafo não passa sequência zero
            R, X = (v * zb * k for v in g["z1"])
            r.ramo(g["barra"], "", R, X / w, tipo="rede", nome=g["nome"], dados=[f"curto trifásico {n(g['A'])} A, X/R {n(g['xr'])}", f"Z = {n(g['z1'][0])} + j{n(g['z1'][1])} pu (100 MVA)"])
    for c in entrada["cabos"]:
        mt = c["V"] > 1000
        if mt and seq0 or c["de"] == c["para"]:
            continue
        e = (zb_kv * 1e3 / c["V"]) ** 2 * (k if mt else 1) * c["m"] / 1000 / c["n"]
        R, X = c[s][0] * e, c[s][1] * e
        r.ramo(c["de"], c["para"], R, X / w, tipo="cabo", nome=c["nome"], r_km=c["z1"][0] if c["mm2"] else 0.0, dados=[
            f"{c['n']} por fase" + (f" × {c['mm2']} mm²" if c["mm2"] else "") + f", {n(c['m'])} m, {'Cu' if c['mat'] == 'Copper' else c['mat']}", f"{n(c[s][0])} + j{n(c[s][1])} Ω/km"])
    for t in entrada["trafos"]:
        b = zb_kv ** 2 * 1e3 / t["kva"] / 100
        R, X = t[s][0] * b, t[s][1] * b
        r.ramo("" if seq0 else t["de"], t["para"], R, X / w, tipo="trafo", nome=t["nome"], dados=[
            f"{n(t['kva'])} kVA, {n(t['V1'] / 1e3)} kV / {n(t['V2'])} V, {t['lig']}", f"Z = {n(t[s][0])} + j{n(t[s][1])} %, derivação {n(t['tap'])} %"])
    for f in saida["filtros"]:
        if seq0:                                                  # estrela sem neutro: não conduz sequência zero
            continue
        C = f["kvar"] * 1e3 / (w * f["V_nom"] ** 2)
        X = 1 / (w * C) / f["ordem"] ** 2
        r.ramo(f["barra"], "", X * f["ordem"] / f["Q"], X / w, C, tipo="filtro", nome=f["nome"], dados=[
            f"{n(f['kvar'])} kvar, {n(f['V_nom'])} V, Q {n(f['Q'])}", f"sintonia {n(f['ordem'])} ({n(round(f['ordem'] * 60, 1))} Hz)"])
    # barras soltas de mesma tensão no relatório: ligação direta (chave fechada), que o quadro de cabos não lista
    lig = {x for a, b, *_ in r.ramos for x in (a, b) if x}
    pai = {x: x for x in lig}

    def acha(x):
        while pai[x] != x:
            x = pai[x]
        return x
    for a, b, *_ in r.ramos:
        if a and b:
            pai[acha(a)] = acha(b)
    V = saida["resumo"]
    for a in sorted(lig):
        for b in sorted(lig):
            if acha(a) != acha(b) and V.get(a) and V.get(b) and abs(V[a][0] - V[b][0]) < 0.011 and abs(V[a][1] - V[b][1]) < 0.00015:
                r.ramo(a, b, 1e-7, tipo="chave", nome=f"{a} – {b}", dados=["ligação direta: mesma tensão e mesma", "distorção nas duas barras no PTW"])
                pai[acha(a)] = acha(b)
    if len({acha(x) for x in lig}) > 1:
        raise ValueError("rede do PTW com partes soltas: " + ", ".join(sorted({acha(x) for x in lig})))
    for v in entrada["inversores"]:
        r.sem_calculo(v["de"], v["para"], "inversor", v["nome"], [f"{n(v['kw'])} kW, fp {n(v['fp'])}", "sem corrente harmônica própria"])
    for m in entrada["motores"]:
        r.sem_calculo(m["barra"], "", "motor", m["nome"], [f"{n(m['hp'])} HP, rend. {n(m['ef'])}, fp {n(m['fp'])}"])
    return r


def dht(v: Dict[int, Any], v1: float) -> float:
    return 100 * math.sqrt(sum(abs(x) ** 2 for h, x in v.items() if h > 1)) / v1


def ler_hiwave(arquivo: str) -> Dict[str, Any]:
    """Relatório HW_*.RPT gravado pelo PTW: fonte harmônica (%), tensão por ordem em cada barra e DHT."""
    L = [re.sub("[³º]", "|", x.rstrip()) for x in open(arquivo, encoding="latin-1") if x.strip()]
    d: Dict[str, Any] = dict(fonte={}, barras={}, filtros=[], resumo={})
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
        m5 = re.match(r"\s*\|(BUS.{13})\|\s*(\d+)\|\s*([\d.]+)\|\s*([\d.]+)\|\s*([\d.]+)", x)
        if m5:                                                    # quadro geral: tensão eficaz e distorção de TODAS as barras
            d["resumo"].setdefault(m5[1].strip(), (float(m5[3]), float(m5[5])))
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
        pq = [] if lim != LIMITES["ordem"] else [h for h in dif if abs(dif[h]) > lim and abs(A["V"][h]) < V1 / 100 and 100 * abs(abs(B["V"][h]) - abs(A["V"][h])) / V1 <= LIMITES["ordem_abs"]]
        ok = (dd is not None and abs(dd) <= lim) if med else (pior is not None and all(abs(x) <= lim or h in pq for h, x in dif.items()))
        linhas.append(dict(a=a, b=b, pior_ordem=pior, pior_pct=None if pior is None else dif[pior], dht_a=da, dht_b=db, dht_pct=dd,
                           limite=lim, criterio="distorção total" if med else "por ordem", ok=ok, pelo_absoluto=pq, ordens=len(hs)))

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
    pq = [(x, x["pelo_absoluto"]) for x in linhas if x["ok"] and x["pelo_absoluto"]]
    faltas += [f"{MOTORES[x['a']]['nome']} × {MOTORES[x['b']]['nome']}: ordem {', '.join(map(str, h))} aceita pelo limite absoluto ({str(LIMITES['ordem_abs']).replace('.', ',')} % da fundamental)" for x, h in pq]
    return dict(linhas=linhas, faltas=faltas, situacao="BLOQUEADO" if reprova else "CONFERIDO COM RESSALVA" if faltas else "CONFERIDO")
