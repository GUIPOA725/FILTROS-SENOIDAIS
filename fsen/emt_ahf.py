"""Filtro ativo no motor de transitórios em Python (REQ-SIM-052) – segunda opinião do caso com AHF rodado no ATP/ATPDraw.

O que é igual ao ATP: a lei de controle de cada módulo (mesmo algoritmo e mesmas constantes do MODEL AHFC, lidas do próprio texto do
modelo: é o dado de entrada "controlador") e o circuito de potência do lado CA (LCL de cada módulo e alimentador).
O que é independente do ATP: a solução da rede (emt.Circuito) e o conversor, aqui em VALOR MÉDIO por período de chaveamento
(cada perna = fonte de tensão m·Vcc/2 referida ao ponto médio do barramento CC; sem chaves). O barramento CC é o balanço de
potência do conversor sobre o capacitor total. Consequência: este motor confere a compensação até a 49ª ordem; a ondulação de
chaveamento (40 kHz e bandas) só existe no ATP/ATPDraw.
"""
import math
import re

import numpy as np

_N = r"([-+]?\d+\.?\d*(?:[Ee][-+]?\d+)?)"


def ler_controle(deck):
    """Constantes do MODEL AHFC e dados de cada USE, do texto de um caso do ATP (ou da seção MODELS gerada pela plataforma)."""
    s = open(deck, encoding="latin-1").read() if "\n" not in deck else deck
    m = s[s.index("MODEL AHFC"):s.index("ENDMODEL", s.index("MODEL AHFC"))]
    k = {}
    for a, b in re.findall(r"(\w+)(?:\[[^\]]*\])? \{VAL: ([^}]+)\}", m):
        b = b.replace("\n", " ").strip()
        k[a] = [float(x) for x in b.strip("[]").split(",")] if b.startswith("[") else float(b)

    def um(p, n=1):
        r = re.search(p, m)
        if not r:
            raise ValueError("MODEL AHFC mudou: não achei " + p)
        return [float(x) for x in r.groups()] if n > 1 else float(r.group(1))

    k["N"] = int(um(r"IF p > (\d+)"))
    k["jan_vcc"] = int(um(r"IF pd > (\d+)"))
    k["k_vf"] = um(r"vf := vf \+ " + _N + r" \*")
    k["bloco_i"], k["n_bloco_i"] = int(um(r"IF qi > (\d+)")), int(um(r"IF pi1 > (\d+)"))
    k["bloco_v"], k["n_bloco_v"] = int(um(r"IF qv > (\d+)")), int(um(r"IF pv1 > (\d+)"))
    k["k_tc"] = um(r"x := " + _N + r" \* \(ig")
    k["w0"], k["atraso_v"] = um(r"w := " + _N + r" \* \(ns - " + _N + r"\)", 2)
    k["k_v1"] = um(r"va1\[k\] \+ " + _N + r" \* dv")
    k["k_h"] = um(r"ca\[jj\] \+ " + _N + r" \* dx")
    k["avanco"] = um(r"hh\[q\] \* \(ns \+ " + _N + r"\)")
    k["k_amort"] = um(r"vh\[k\] := " + _N + r" \*")
    k["L_Ts"] = um(r"vb\[k\] \+ " + _N + r" \* \(ir")
    k["v_morto"], k["i_morto"] = um(r"dq := " + _N + r" \* min\(1, max\(-1, ic\[k\] / " + _N + r"\)", 2)
    k["vcc_min"] = um(r"max\(vp - vn, " + _N + r"\)")
    k["divisor"] = um(r"f \* y / " + _N + r" \* Taxa")
    k["gq"] = [float(b) for _, b in sorted(((int(a), b) for a, b in re.findall(r"gq\[(\d+)\] := " + _N, m)))]
    usos = [dict(tn0=float(a), fr0=float(b), nmod=float(c)) for a, b, c in
            re.findall(r"USE AHFC AS AHFC\d+\s+DATA\s+tn0 := " + _N + r"\s+fr0 := " + _N + r"\s+nmod := " + _N, s)]
    return k, usos


class Modulo:
    """Um módulo (ou grupo) do filtro ativo: controle amostrado + conversor em valor médio + barramento CC."""

    def __init__(self, k, uso, nos, Cdc, Rdc=40e3, vcc0=530.0, Rs=1e-3, Rsh=1e-3, Rtc=1e-5):
        """nos: dict com índices de nó – bus[3], tb[3]/tc[3] (shunt da corrente da rede), ao[3]/xb[3] (shunt da saída do módulo 0),
        vaf[3], a1[3] (shunt da corrente do conversor), yo (ponto médio)."""
        self.k, self.nos, self.C, self.Rdc, self.Rs, self.Rsh, self.Rtc = k, nos, Cdc, Rdc, Rs, Rsh, Rtc
        self.nmod = uso["nmod"]
        self.tnx = uso["tn0"] / k["Fpwm"]
        self.hh, self.gl, self.gq = (np.array(k[a]) for a in ("hh", "gl", "gq"))
        self.t, self.vdc, self.ns = 0.0, vcc0, 0
        self.vf = self.xi = self.ipk = self.rmp = self.vrf = self.sd = 0.0
        self.en = False
        self.bd, self.pd = np.zeros(k["jan_vcc"]), 0
        self.bi, self.bv = np.zeros((3, k["n_bloco_i"])), np.zeros((3, k["n_bloco_v"]))
        self.xs, self.vs = np.zeros(3), np.zeros(3)
        self.qi = self.qv = self.pi1 = self.pv1 = 0
        self.ca, self.cb = np.zeros((3, len(self.hh))), np.zeros((3, len(self.hh)))
        self.va1, self.vb1 = np.zeros(3), np.zeros(3)
        self.ir, self.irp, self.irq = np.zeros(3), np.zeros(3), np.zeros(3)
        self.vh, self.vz, self.un, self.uo = np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3)
        self.u = np.zeros(3)                                         # tensão de cada perna em relação ao ponto médio
        self.registro = []

    def _amostra(self, t, vb, ig, ia, ic):
        k = self.k
        self.ns += 1
        ns = self.ns
        self.uo = self.un.copy()
        self.pd = self.pd % k["jan_vcc"] + 1
        self.sd += self.vdc - self.bd[self.pd - 1]
        self.bd[self.pd - 1] = self.vdc
        self.vf += k["k_vf"] * (self.sd / k["jan_vcc"] - self.vf)
        if t >= k["Tlig"]:
            if not self.en:
                self.en, self.vrf = True, self.vf
            self.vrf = min(k["Vcc"], self.vrf + k["Vcc"] * k["Tam"] / k["Tramp"])
            self.rmp = min(1.0, max(0.0, (t - k["Tlig"] - k["Tramp"]) / k["Tramp"]))
            ev = self.vrf - self.vf
            lim = k["Ipico"] / 2
            self.xi = min(lim, max(-lim, self.xi + k["KiVcc"] * ev))
            self.ipk = min(lim, max(-lim, k["KpVcc"] * ev + self.xi))
        self.qi = self.qi % k["bloco_i"] + 1
        if self.qi == k["bloco_i"]:
            self.pi1 = self.pi1 % k["n_bloco_i"] + 1
        self.qv = self.qv % k["bloco_v"] + 1
        if self.qv == k["bloco_v"]:
            self.pv1 = self.pv1 % k["n_bloco_v"] + 1
        self.xs += k["k_tc"] * (ig + self.nmod * ia)
        dx = np.zeros(3)
        if self.qi == k["bloco_i"]:
            dx = self.xs - self.bi[:, self.pi1 - 1]
            self.bi[:, self.pi1 - 1] = self.xs
            self.xs = np.zeros(3)
        self.vs += vb
        if self.qv == k["bloco_v"]:
            dv = self.vs - self.bv[:, self.pv1 - 1]
            self.bv[:, self.pv1 - 1] = self.vs
            self.vs = np.zeros(3)
            w = k["w0"] * (ns - k["atraso_v"])
            self.va1 += k["k_v1"] * dv * math.cos(w)
            self.vb1 += k["k_v1"] * dv * math.sin(w)
        if dx.any():
            w = k["w0"] * self.hh * (ns - 0.5)
            self.ca += k["k_h"] * np.outer(dx, np.cos(w) * self.gq)
            self.cb += k["k_h"] * np.outer(dx, np.sin(w) * self.gq)
        am = np.hypot(self.ca, self.cb)
        f = np.where(am > self.gl, self.gl / np.maximum(am, 1e-30), 1.0)
        w = k["w0"] * self.hh * (ns + k["avanco"])
        y = (f * (self.ca * np.cos(w) + self.cb * np.sin(w))).sum(axis=1)
        tot = (f * f * am * am / 2).sum(axis=1)
        f = np.where(tot > k["Itot"] ** 2, k["Itot"] / np.sqrt(np.maximum(tot, 1e-30)), 1.0)
        hm = f * y / k["divisor"] * k["Taxa"]
        v1 = np.hypot(self.va1, self.vb1)
        w = k["w0"] * (ns + k["avanco"])
        d1 = np.where(v1 > 1, -self.ipk * (self.va1 * math.cos(w) + self.vb1 * math.sin(w)) / np.maximum(v1, 1e-30), 0.0)
        self.irq, self.irp = self.irp, self.ir
        ir = self.rmp * hm + d1
        self.vh = k["k_amort"] * (self.vh + vb - self.vz)
        self.vz = vb.copy()
        ir = np.clip(ir - self.rmp * k["Gam"] * self.vh, -k["Ipico"], k["Ipico"])
        self.ir = ir - ir.mean()
        self.un = vb + k["L_Ts"] * (self.ir - self.irp) + k["Kcor"] * (self.irq - ic)

    def passo(self, t, x):
        """Chamado a cada passo da rede (com as tensões do passo anterior). Atualiza a tensão média das três pernas."""
        h = t - self.t
        if h <= 0:
            return
        self.t = t
        n, k = self.nos, self.k
        v = lambda a: x[a]
        vb = np.array([v(a) for a in n["bus"]])
        ic = np.array([(v(a) - v(b)) / self.Rsh for a, b in zip(n["vaf"], n["a1"])])
        if self.en:                                                   # barramento CC: balanço de potência do conversor
            p = float(self.u @ ic)
            self.vdc += h * (-p / max(self.vdc, 1.0) - self.vdc / self.Rdc) / self.C
        if t >= self.tnx:
            self.tnx += k["Tam"]
            ig = np.array([(v(a) - v(b)) / self.Rtc for a, b in zip(n["tb"], n["tc"])])
            ia = np.array([(v(a) - v(b)) / self.Rtc for a, b in zip(n["ao"], n["xb"])])
            self._amostra(t, vb, ig, ia, ic)
        if not self.en:
            self.u = vb - vb.mean()                                   # conversor bloqueado: perna acompanha a barra (corrente ≈ 0)
            return
        vd2 = max(self.vdc, k["vcc_min"]) / 2
        mz = (self.uo.max() + self.uo.min()) / 2
        dq = k["v_morto"] * np.clip(ic / k["i_morto"], -1, 1)
        self.u = np.clip((self.uo - mz - dq) / vd2, -1, 1) * vd2


def montar(c, deck, *, L1, R1, Cf, Rd, L2, R2, cabo, Cdc, barra="BUS", tb="TB", C_cabo=0.0):
    """Liga ao circuito c os módulos do caso `deck`. cabo = (R, L, L_pelicular, Rp_pelicular) do alimentador comum XB → barra.

    Exige que a corrente da rede passe por um resistor de 1e-5 Ω entre os nós tb+fase e 'TC'+fase (quem monta a rede cria). Devolve os módulos."""
    k, usos = ler_controle(deck)
    Rs, Rsh, Rtc = 1e-3, 1e-3, 1e-5
    c.bloco("AHF", barra, "cabo", "Alimentador do filtro ativo", ["comum aos módulos", "ramo R-L em paralelo: pelicular"])
    for f in "ABC":
        c.r("XB" + f, "xb1" + f, cabo[0])
        c.l("xb1" + f, "xb2" + f, cabo[1], nome="IF" + f)
        c.l("xb2" + f, barra + f, cabo[2])
        c.r("xb2" + f, barra + f, cabo[3])
        if C_cabo:
            for a in ("XB" + f, barra + f):
                c.r(a, "cc" + a, 0.01)
                c.c("cc" + a, "", C_cabo)
    mods = []
    for g, uso in enumerate(usos):
        s = str(g)
        c.bloco("AHF", "", "ahf", f"Módulo {g + 1} do filtro ativo", [f"L1 {L1 * 1e6:.0f} µH, C {Cf * 1e6:.0f} µF + {Rd} Ω, L2 {L2 * 1e6:.0f} µH",
                                                                    "conversor em valor médio; controle = MODEL AHFC", f"barramento CC {Cdc * 1e3:.2f} mF"])
        nos = dict(bus=[], tb=[], tc=[], ao=[], xb=[], vaf=[], a1=[])
        for f in "ABC":
            vaf, a1, ac, ao = (p + s + f for p in ("VAF", "A1", "AC", "AO"))
            c.r(vaf, "YO" + s, Rs)                                   # perna: fonte de tensão atrás de Rs, referida ao ponto médio
            c.r(vaf, a1, Rsh)                                        # shunt da corrente do conversor
            c.r(a1, "l1" + s + f, R1)
            c.l("l1" + s + f, ac, L1)
            c.r(ac, "cf" + s + f, Rd)
            c.c("cf" + s + f, "NCF" + s, Cf)
            c.r(ac, "l2" + s + f, R2)
            c.l("l2" + s + f, ao, L2)
            c.r(ao, "XB" + f, Rtc)                                   # shunt da corrente de saída do módulo
            nos["bus"].append(c.no(barra + f))
            nos["tb"].append(c.no(tb + f))
            nos["tc"].append(c.no("TC" + f))
            nos["ao"].append(c.no("AO0" + f))                       # todos os módulos leem a saída do módulo 0 (como no caso do ATP)
            nos["xb"].append(c.no("XB" + f))
            nos["vaf"].append(c.no(vaf))
            nos["a1"].append(c.no(a1))
        c.r("NCF" + s, "", 1e6)
        c.r("YO" + s, "", 1e6)
        m = Modulo(k, uso, nos, Cdc, Rs=Rs, Rsh=Rsh, Rtc=Rtc)
        mods.append(m)
        for j, f in enumerate("ABC"):
            def fonte(t, x, m=m, j=j):
                m.passo(t, x)
                return m.u[j] / m.Rs
            c.fonte_i("YO" + s, "VAF" + s + f, fonte)                # corrente sai do ponto médio e entra na perna
    return mods
