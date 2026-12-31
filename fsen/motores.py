"""Motores de cálculo cruzados (REQ-SIM-027, 030, 031, 032): cada motor é comparado só na faixa em que vale.

Grupo FREQUÊNCIA (regime, fasorial por ordem): Python (matriz nodal), OpenDSS e PTW HI_WAVE (relatório gravado pelo programa).
Grupo TEMPO (transitórios eletromagnéticos): ATP, ATPDraw e Python (fsen/emt.py).
Entre os grupos: a mesma corrente harmônica (medida ou calculada no tempo) tem de dar a mesma tensão por ordem.
Os limites são critério próprio, não de norma: 1 % ATP × ATPDraw; 5 % por ordem entre motores; 10 % na distorção total × medição.
"""
from __future__ import annotations

import cmath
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
LIMITES = dict(atp_atpdraw=1.0, ordem=5.0, ordem_abs=0.05, angulo=5.0, mesma_entrada=0.5, fundamental=1.0, fundamental_medicao=2.0,
               instrumento=5.0, dht_medicao=10.0, dominante_medicao=10.0)
#   dominante_medicao – contra a medição, a maior harmônica de cada fase (v1.64.0, REQ-SIM-047, decisão do Guilherme em 30/12/2026:
#                    "Pode desbloquear ... é muito difícil bater com a medição"): fundamental, distorção total e ordem dominante decidem a
#                    situação; as demais ordens fora da exatidão do instrumento viram RESSALVA declarada, sem bloquear. 10 % é PREMISSA Electric.
# Critério próprio da Electric (não é limite de norma), em %:
#   atp_atpdraw    – mesmo caso nos dois programas
#   ordem          – entre motores, por ordem e por fase; ordem_abs (% da fundamental) vale para ordem abaixo de 1 %
#   angulo         – graus, entre motores, com cada onda referida à própria fundamental (só quando os dois informam fasor)
#   mesma_entrada  – motores lineares que recebem exatamente a mesma rede e as mesmas correntes (só confere a conta)
#   fundamental    – tensão fundamental entre motores; fundamental_medicao contra a medição
#   instrumento    – contra a medição: 5 % do valor ou ordem_abs da fundamental, exatidão do instrumento classe I
#                    (IEC 61000-4-7, tabela 1, lida em fonte secundária – conferir no texto da norma), somada à faixa das capturas
#   dht_medicao    – distorção total contra a medição, só como complemento
# o que cada tipo de filtro exige; o que faltar deixa o caso NÃO CONFERIDO
EXIGE = {
    "sintonizado": ("frequencia", "tempo"), "dessintonizado": ("frequencia", "tempo"), "amortecido": ("frequencia", "tempo"),
    "ahf": ("frequencia", "tempo"), "svg": ("frequencia", "tempo"), "hibrido": ("frequencia", "tempo"), "senoidal": ("tempo",),
    "sem_filtro": ("frequencia", "tempo"),
}
SITUACOES = ("BLOQUEADO", "NÃO CONFERIDO", "VERIFICADO NUMERICAMENTE", "CALIBRADO", "VALIDADO COM MEDIÇÃO")
SIGNIFICA = {
    "BLOQUEADO": "há comparação fora do limite; o resultado não sai como final até a causa ser explicada",
    "NÃO CONFERIDO": "falta motor, ordem ou comparação exigida; nada pode ser afirmado",
    "VERIFICADO NUMERICAMENTE": "os motores concordam entre si; isso confere a conta, não o modelo nem os dados de entrada",
    "CALIBRADO": "o modelo reproduz a medição que foi usada para ajustá-lo; não é validação independente",
    "VALIDADO COM MEDIÇÃO": "o modelo reproduz, por ordem e por fase, medição que não entrou no ajuste",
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


def _vistas(X: Dict[str, Any]) -> Dict[str, Dict[int, Any]]:
    """Por fase quando o motor informa "fases"; senão a média, na chave "média". A ordem 1 é a fundamental."""
    if X.get("fases"):
        return {f: dict(v) for f, v in X["fases"].items()}
    v = dict(X.get("V") or {})
    if X.get("V1") and 1 not in v:
        v[1] = X["V1"]
    return {"média": v}


def _media(X: Dict[str, Any]) -> Dict[int, Any]:
    v = _vistas(X)
    if "média" in v:
        return v["média"]
    hs = set().union(*[set(x) for x in v.values()])
    return {h: sum(abs(x.get(h, 0.0)) for x in v.values()) / len(v) for h in hs}


def comparar(res: Dict[str, Dict[str, Any]], tipo: str = "sem_filtro", minimo: float = 0.1, mesma_corrente: bool = True) -> Dict[str, Any]:
    """Trava de confiança. res = {motor: dados} → quadro de comparações, situação e registro.

    dados de cada motor: "V" {ordem: volts, média das fases} e "V1", ou "fases" {"A": {ordem: volts ou fasor, com a ordem 1}, ...};
    "dht" (%), opcional "dht_fases"; "origem" = de onde vêm a rede e as correntes (motores com a mesma origem só conferem a conta).
    Na medição: "papel" = "calibracao" (entrou no ajuste do modelo) ou "validacao" (não entrou); "faixa" {fase: {ordem: (mín, máx)}}
    das capturas, opcional.

    Regras (auditoria de 29/12/2026): comparação por ordem e por fase, na união das ordens dos dois lados (ordem que falta num deles
    reprova); fundamental conferida; todos os pares de cada grupo; a medição contra todos os motores; a distorção declarada tem de
    conferir com as ordens; sem comparação, sem motor exigido ou com tipo desconhecido o caso sai NÃO CONFERIDO.
    mesma_corrente=False: os grupos usam correntes de origens diferentes; entre eles só a distorção total, e isso vira ressalva.
    """
    import datetime
    import getpass
    import hashlib
    linhas, bloqueia, ressalvas = [], [], []
    desconhecidos = [m for m in res if m not in MOTORES]
    if desconhecidos:
        bloqueia.append("motor desconhecido: " + ", ".join(desconhecidos))
    por = {g: [m for m in res if m in MOTORES and MOTORES[m]["grupo"] == g] for g in ("frequencia", "tempo", "medicao")}
    nome = lambda m: MOTORES[m]["nome"]

    for m, X in res.items():                                     # distorção declarada × ordens informadas
        if m not in MOTORES or X.get("dht") is None:
            continue
        v = _media(X)
        v1 = abs(v.get(1, 0.0))
        if v1 > 0 and len(v) > 3:
            calc = 100 * math.sqrt(sum(abs(x) ** 2 for h, x in v.items() if h > 1)) / v1
            if X["dht"] < 0.98 * calc:
                bloqueia.append(f"{nome(m)}: distorção declarada ({X['dht']:.2f} %) menor que a das ordens informadas ({calc:.2f} %)")
            elif X["dht"] > 1.2 * calc:
                ressalvas.append(f"{nome(m)}: distorção declarada ({X['dht']:.2f} %) inclui conteúdo fora das ordens comparadas ({calc:.2f} %)")

    def par(a, b, total=False):
        A, B = res[a], res[b]
        med = "medicao" in (a, b)
        if b == "medicao":
            a, b, A, B = b, a, B, A                              # a medição é sempre a referência
        mesma = bool(A.get("origem")) and A.get("origem") == B.get("origem")
        lim = (LIMITES["instrumento"] if med else LIMITES["atp_atpdraw"] if {a, b} == {"atp", "atpdraw"}
               else LIMITES["mesma_entrada"] if mesma else LIMITES["ordem"])
        va, vb = _vistas(A), _vistas(B)
        if "média" in va or "média" in vb or set(va) != set(vb):
            va, vb = {"média": _media(A)}, {"média": _media(B)}
            ressalvas.append(f"{nome(a)} × {nome(b)}: comparado só pela média das fases")
        fora, pior, pior_v1, n_ord, pq = [], None, None, 0, []
        res_ord = []
        for f in va:
            xa, xb = va[f], vb[f]
            a1, b1 = abs(xa.get(1, 0.0)), abs(xb.get(1, 0.0))
            if a1 <= 0 or b1 <= 0:
                fora.append(f"fase {f}: fundamental ausente")
                continue
            d1 = 100 * (b1 / a1 - 1)
            if pior_v1 is None or abs(d1) > abs(pior_v1[1]):
                pior_v1 = (f, d1)
            if abs(d1) > (LIMITES["fundamental_medicao"] if med else LIMITES["fundamental"]):
                fora.append(f"fase {f}: fundamental {d1:+.1f} %")
            if total:
                continue
            hs = sorted(h for h in set(xa) | set(xb) if h > 1 and 100 * max(abs(xa.get(h, 0.0)) / a1, abs(xb.get(h, 0.0)) / b1) >= minimo)
            n_ord = max(n_ord, len(hs))
            fx = (A.get("faixa") or {}).get(f, {}) if med else {}
            hdom = max((h for h in hs if h in xa), key=lambda h: abs(xa[h]), default=None) if med else None
            for h in hs:
                if h not in xa or h not in xb:
                    fora.append(f"fase {f}: ordem {h} ausente em {nome(a if h not in xa else b)}")
                    continue
                ya, yb = xa[h], xb[h]
                ma, mb = abs(ya), abs(yb)
                rel = 100 * (mb / ma - 1) if ma > 0 else float("inf")
                if pior is None or abs(rel) > abs(pior[2]):
                    pior = (f, h, rel)
                absoluto = 100 * abs(mb - ma) / a1
                vet = None
                if med:
                    tol = max(LIMITES["instrumento"] / 100 * ma, LIMITES["ordem_abs"] / 100 * a1)
                    lo, hi = fx.get(h, (ma, ma))
                    ok_h = lo - tol <= mb <= hi + tol
                    if not ok_h and h == hdom and abs(rel) <= LIMITES["dominante_medicao"]:
                        ok_h = True
                    if not ok_h and h != hdom:                      # nível 2: fora do instrumento numa ordem não dominante → ressalva
                        res_ord.append((f, h, rel))
                        ok_h = True
                else:
                    if isinstance(ya, complex) and isinstance(yb, complex) and isinstance(xa.get(1), complex) and isinstance(xb.get(1), complex) and ma > 0:
                        ra, rb = ya * cmath.exp(-1j * h * cmath.phase(xa[1])), yb * cmath.exp(-1j * h * cmath.phase(xb[1]))
                        vet = abs(math.degrees(cmath.phase(rb / ra))) if abs(rb) > 0 else 180.0   # graus, ondas referidas à própria fundamental
                    ok_h = abs(rel) <= lim and (vet or 0.0) <= LIMITES["angulo"]
                    if not ok_h and ma < a1 / 100 and mb < b1 / 100 and absoluto <= LIMITES["ordem_abs"]:
                        ok_h = True
                        pq.append((f, h))
                if not ok_h:
                    fora.append(f"fase {f}: ordem {h} {rel:+.1f} %" + (f" (ângulo {vet:.1f}°)" if not med and vet is not None and vet > LIMITES["angulo"] else ""))
        da, db = A.get("dht"), B.get("dht")
        dd = 100 * (db / da - 1) if da and db else None
        if dd is None:
            fora.append("distorção total ausente")
        elif abs(dd) > (LIMITES["dht_medicao"] if (med or total) else lim if not pq else max(lim, LIMITES["ordem"])):
            if total and not med and tipo != "sem_filtro":
                # v1.64.0 (REQ-SIM-050, decisão do Guilherme em 30/12/2026): com filtro não há medição de referência; tempo × frequência
                # são métodos e entradas diferentes (corrente fixa × inversor que reage ao filtro). A diferença vira FAIXA declarada.
                ressalvas.append(f"{nome(a)} × {nome(b)}: com filtro, tempo e frequência diferem {dd:+.1f} % na distorção total "
                                 f"({min(da, db):.2f} a {max(da, db):.2f} %): resultado em faixa, vale o maior para o projeto")
            else:
                fora.append(f"distorção total {dd:+.1f} %")
        if not total and n_ord == 0:
            fora.append("nenhuma ordem em comum para comparar")
        linhas.append(dict(
            a=a, b=b, pior_fase=None if pior is None else pior[0], pior_ordem=None if pior is None else pior[1],
            pior_pct=None if pior is None else pior[2], fundamental_pct=None if pior_v1 is None else pior_v1[1],
            dht_a=da, dht_b=db, dht_pct=dd, limite=LIMITES["dht_medicao"] if total else lim, ordens=n_ord, fases=list(va),
            criterio=("distorção total (correntes de origens diferentes)" if total else "medição: fundamental, distorção total e ordem dominante por fase; demais ordens são ressalva"
                      if med else "por ordem e por fase"),
            independencia=("medição de " + {"calibracao": "ajuste do modelo", "validacao": "validação (não entrou no ajuste)"}.get(A.get("papel"), "papel não declarado")
                           if med else "mesma rede e mesmas correntes: confere só a conta" if mesma
                           else "mesmos dados de entrada e premissas; implementações diferentes" if not (A.get("origem") and B.get("origem"))
                           else "entradas de origens diferentes"),
            ok=not fora, fora=fora, pelo_absoluto=pq, ressalva_ordens=res_ord))

    if tipo not in EXIGE:
        bloqueia.append(f"tipo de filtro desconhecido: {tipo}")
    for g in ("frequencia", "tempo"):
        ms = por[g]
        for i in range(len(ms)):
            for j in range(i + 1, len(ms)):
                par(ms[i], ms[j])
        if g in EXIGE.get(tipo, ()):
            if len(ms) < 2:
                bloqueia.append(f"menos de dois motores no grupo {'da frequência' if g == 'frequencia' else 'do tempo'}")
            elif g == "frequencia" and all(x["independencia"].startswith("mesma rede") for x in linhas if x["a"] in ms and x["b"] in ms):
                bloqueia.append("grupo da frequência só com motores de mesma entrada: falta um segundo motor de fato (OpenDSS nativo ou relatório do PTW)")
    if "tempo" in EXIGE.get(tipo, ()) and not {"atp", "atpdraw"} <= set(por["tempo"]):
        bloqueia.append("falta o par ATP × ATPDraw")
    if por["frequencia"] and por["tempo"]:
        par(por["tempo"][0], por["frequencia"][0], total=not mesma_corrente)
        if not mesma_corrente:
            ressalvas.append("frequência × tempo comparados só pela distorção total (correntes de origens diferentes)")
    for m in por["medicao"]:
        for x in por["tempo"] + por["frequencia"]:
            par(m, x)
    if not linhas:
        bloqueia.append("nenhuma comparação feita")
    reprova = [x for x in linhas if not x["ok"]]
    fora = [f"{nome(x['a'])} × {nome(x['b'])} fora do limite ({'; '.join(x['fora'][:4])}{' …' if len(x['fora']) > 4 else ''})" for x in reprova]
    ressalvas += [f"{nome(x['a'])} × {nome(x['b'])}: ordem {', '.join(sorted({str(h) for _f, h in x['pelo_absoluto']}, key=int))} aceita pelo limite absoluto "
                  f"({str(LIMITES['ordem_abs']).replace('.', ',')} % da fundamental)" for x in linhas if x["ok"] and x["pelo_absoluto"]]
    for x in linhas:
        if x.get("ressalva_ordens"):
            _o = sorted(x["ressalva_ordens"], key=lambda t: -abs(t[2]) if t[2] != float("inf") else -1e9)
            ressalvas.append(f"{nome(x['a'])} × {nome(x['b'])}: {len(_o)} ordem(ns) não dominante(s) fora da exatidão do instrumento ("
                             + "; ".join(f"fase {f} ordem {h} {r:+.0f} %" for f, h, r in _o[:5]) + (" …" if len(_o) > 5 else "") + ")")
    papel = [res[m].get("papel") for m in por["medicao"]]
    if not por["medicao"]:
        ressalvas.append("sem medição de campo: o modelo não está validado")
    elif "validacao" not in papel:
        ressalvas.append("a medição usada entrou no ajuste do modelo (ou o papel não foi declarado): não é validação independente")
    situacao = ("BLOQUEADO" if reprova else "NÃO CONFERIDO" if bloqueia else "VERIFICADO NUMERICAMENTE" if not por["medicao"]
                else "VALIDADO COM MEDIÇÃO" if "validacao" in papel else "CALIBRADO")
    try:
        from fsen.versao import VERSAO as _versao
    except Exception:
        _versao = "?"
    registro = dict(data=datetime.datetime.now().isoformat(timespec="seconds"), versao=_versao, usuario=getpass.getuser(), tipo=tipo,
                    limites=dict(LIMITES), minimo=minimo, entradas=hashlib.sha256(repr(sorted((m, repr(x)) for m, x in res.items())).encode()).hexdigest())
    return dict(linhas=linhas, faltas=fora + bloqueia + ressalvas, fora=fora, bloqueia=bloqueia, ressalvas=ressalvas, situacao=situacao,
                significado=SIGNIFICA[situacao], registro=registro)


ARQ_TRAVA = "trava_motores.json"


def gravar(pasta: str, quadro: Dict[str, Any], nome: str = ARQ_TRAVA) -> str:
    """Grava o quadro da trava na pasta do projeto; é esse arquivo que os relatórios leem."""
    import json
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, nome)
    json.dump(quadro, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda x: [x.real, x.imag] if isinstance(x, complex) else float(x))
    return arq


def selo(pasta: str = "") -> Dict[str, Any]:
    """Situação da trava para o projeto da pasta (ou das pastas acima dela). Sem quadro gravado: NÃO CONFERIDO, nunca aprovado por omissão."""
    import json
    p = os.path.abspath(pasta) if pasta else ""
    for _ in range(3):
        arq = os.path.join(p, ARQ_TRAVA) if p else ""
        if arq and os.path.isfile(arq):
            q = json.load(open(arq, encoding="utf-8"))
            if q.get("situacao") in SITUACOES:
                return q
        p = os.path.dirname(p) if p else ""
    s = "NÃO CONFERIDO"
    f = ["a conferência entre motores de cálculo não foi rodada para este projeto"]
    return dict(situacao=s, significado=SIGNIFICA[s], linhas=[], fora=[], bloqueia=f, ressalvas=[], faltas=f, registro=None)


def texto_selo(q: Dict[str, Any], maximo: int = 8) -> List[str]:
    """Parágrafos para o relatório: situação, o que ela significa e o que ficou fora, faltou ou é ressalva (REQ-SIM-030)."""
    out = [f"Situação: {q['situacao']} – {q.get('significado') or SIGNIFICA.get(q['situacao'], '')}."]
    for rot, k in (("Fora do limite", "fora"), ("Falta para conferir", "bloqueia"), ("Ressalvas", "ressalvas")):
        x = q.get(k) or []
        if x:
            out.append(f"{rot}: " + "; ".join(x[:maximo]) + (f"; e mais {len(x) - maximo}" if len(x) > maximo else "") + ".")
    g = q.get("registro")
    if g:
        out.append(f"Conferência rodada em {g['data'].replace('T', ' ')}, versão {g['versao']}. Limites: critério próprio da Electric, não de norma.")
    if q["situacao"] != "VALIDADO COM MEDIÇÃO":
        out.append("Os resultados deste documento são previsão de cálculo com as premissas declaradas; não são desempenho garantido nem validado em campo.")
    return out


# ---------------- conferência registrada por caso (v1.64.0, REQ-SIM-052)
PASTA_CONF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "conferencias_motores")


def assinatura_deck(arq: str) -> str:
    """Identidade do caso: SHA-1 do deck do ATP sem a linha da data de geração e sem diferença de fim de linha."""
    import hashlib
    t = open(arq, "rb").read().decode("latin-1").replace("\r\n", "\n")
    return hashlib.sha1("\n".join(x for x in t.split("\n") if "gerado em" not in x).encode("latin-1")).hexdigest()


def registrar_conferencia(deck: str, quadro: Dict[str, Any]) -> str:
    """Guarda o quadro da trava de um caso (ATP, ATPDraw pelo F2, Python de transitórios, matrizes, OpenDSS) pela assinatura do deck.
    Só vale para o MESMO deck: qualquer dado ou versão que mude o caso muda a assinatura e o projeto volta a NÃO CONFERIDO."""
    a = assinatura_deck(deck)
    return gravar(PASTA_CONF, dict(quadro, assinatura_deck=a, deck=os.path.basename(deck)), a[:16] + ".json")


def conferencia_registrada(deck: str) -> Optional[Dict[str, Any]]:
    """Quadro registrado para este deck, ou None."""
    import json
    try:
        a = assinatura_deck(deck)
        q = json.load(open(os.path.join(PASTA_CONF, a[:16] + ".json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return q if q.get("assinatura_deck") == a and q.get("situacao") in SITUACOES else None
