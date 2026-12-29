"""CASAN sem filtro: 2 trafos de 1000 kVA em paralelo e 3 inversores de 500 cv, motor de transitórios em Python × ATP × medição (REQ-SIM-025).

Mesmos dados de entrada do caso do ATP: impedâncias por fase calibradas e 5ª e 7ª de fundo na rede de MT. Cada trafo é completo: triângulo-estrela, dispersão nos dois lados e núcleo saturável.
uso: python casan_emt.py [dt_us] [tmax] [sem_fundo]
"""
import cmath
import math
import os
import sys
import time

sys.path.insert(0, "C:/PlataformaFILTROS")
import numpy as np
from fsen import emt, trafo_atp

dt = float(sys.argv[1]) * 1e-6 if len(sys.argv) > 1 else 2e-6
tmax = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
w = 2 * math.pi * 60
FUNDO = "sem_fundo" not in sys.argv
G = math.pi / 180
VMT, VF = 23100.0, 380 / math.sqrt(3)
_bt = dict(A=[(1, 316.80067, -90), (5, 5.8608125, -278), (7, 4.9104104, -778)], B=[(1, 316.80067, -210), (5, 5.8608125, -878), (7, 4.9104104, -1618)],
           C=[(1, 316.80067, 30), (5, 5.8608125, 322), (7, 4.9104104, 62)])              # tensão a vazio na BT, por fase
SRC = {}                                                             # fonte de MT que devolve essa tensão no secundário do trafo Dyn (V_AB/n = Va)
for f, g_ in zip("ABC", "CAB"):
    SRC[f] = [(h, VMT / VF / 3 * (cmath.rect(a, p * G) - cmath.rect(b, q * G))) for (h, a, p), (_, b, q) in zip(_bt[f], _bt[g_])]
K2 = (VMT / 380) ** 2
TR = dict(A=(1.938254e-3, 29.4006979425e-6, 0.44335208), B=(1.7475298064e-3, 26.507669265e-6, 0.399726235328), C=(1.612627328e-3, 24.4613806882e-6, 0.36886893056))
CB = {"1": dict(A=(1.705e-3, 11.95e-6), B=(1.537228e-3, 10.77412e-6), C=(1.41856e-3, 9.9424e-6)),
      "2": dict(A=(1.42125e-3, 9.9625e-6), B=(1.281399e-3, 8.98219e-6), C=(1.18248e-3, 8.2888e-6))}
BR = dict(A=(2.475e-4, 1.9125e-6), B=(2.23146e-4, 1.72431e-6), C=(2.0592e-4, 1.5912e-6))
LMOT, RMOT = 82.9505520416e-6, 2.5017297111e-3
LM, RM = LMOT + 3.125e-6, RMOT + 9.425e-4
_z = RMOT + 1j * w * LMOT
EM, FE = 7443.2456 * abs(_z), -1.62323838 + float(np.angle(_z))
PORT = [(0.0, 0.5, 0.0), (0.31, 0.19, 1.94778745), (0.58, -0.08, 3.64424748)]
c = emt.Circuito()
c.bloco("CELESC", "", "rede", "Rede de MT", ["23,1 kV", "2000 A, X/R 8", "5ª e 7ª de fundo" if FUNDO else "sem distorção de fundo"])
for f in "ABC":
    e = [(h * w, abs(v), cmath.phase(v)) for h, v in SRC[f] if FUNDO or h == 1]
    c.fonte_v("S" + f, lambda t, e=e: sum(emt.partida(a, q, g, t) for q, a, g in e))
    c.r("S" + f, "Q" + f, 2.35225e-4 * K2)
    c.l("Q" + f, "MT" + f, 4.9916295318e-6 * K2)
c.bloco("CELESC", "", "capacitor", "Capacitância da MT", ["200 nF por fase (PREMISSA)"])
for f in "ABC":
    c.r("MT" + f, "cm" + f, 0.01 * K2)
    c.c("cm" + f, "", 708.90902327559e-6 / K2)
NUC = trafo_atp.placa(1000, 23100, 380, 1.3, 1550.0)                  # a vazio 1,3 % e 1,55 W/kVA (PREMISSA)
kt = 3 * (VMT / 380) ** 2                                            # impedância por fase da BT → enrolamento em triângulo da MT
for k in "12":
    c.bloco("CELESC", "BT TR0" + k, "trafo", "TR-0" + k, ["1000 kVA, 23,1 kV / 380 V, Dyn", "R e X por fase, calibrados", "núcleo com saturação, 1 nF MT–BT", "Rp = 40·X em alta frequência (PREMISSA)"])
    c.trafo_dyn("T" + k, "MT", "u" + k, VMT, VF, {f: TR[f][0] / 2 * kt for f in TR}, {f: TR[f][1] / 2 * kt for f in TR}, {f: TR[f][0] / 2 for f in TR},
                {f: TR[f][1] / 2 for f in TR}, NUC["curva"], NUC["rmag"], {f: TR[f][2] for f in TR}, 1e-9 / 3)
    for f in "ABC":
        c.c("u" + k + f, "", 0.01e-6)
    c.bloco("BT TR0" + k, "QTA", "cabo", "Cabo BT TR0" + k, ["R e X por fase, calibrados"])
    for f in "ABC":
        c.r("u" + k + f, "v" + k + f, CB[k][f][0])
        c.l("v" + k + f, "J" + f, CB[k][f][1])
c.bloco("QTA", "BARRA CCM", "cabo", "Cabo QTA–CCM", ["R e X por fase, calibrados"])
for f in "ABC":
    c.r("J" + f, "j" + f, BR[f][0])
    c.l("j" + f, "BUS" + f, BR[f][1])
c.bloco("BARRA CCM", "", "capacitor", "Capacitância dos cabos", ["54 nF por fase"])
for f in "ABC":
    c.c("BUS" + f, "", 54e-9)
for d in "123":
    at, am, an = PORT[int(d) - 1]
    emt.inversor6p(c, d, "BARRA CCM", cabo=(1.875e-6, 5.655e-4, None, None), rfi=(3e-6, 0.1e-6), Lcc=60.6577765894e-6, Rcc=5.7168607595e-4, Ccc=15.8e-3,
                   Rdes=69.459858, Lm=LM, Rm=RM, E=EM, fe=FE, Vref=508.28, vmin=366.7, fc=2000.0, portadora=(at, am), angulo=an, notas=dict(cabo=["0,57 mΩ, 1,9 µH por fase"]))
if os.environ.get("SO_REDE"):
    raise SystemExit
t0 = time.time()
T, D, info = c.simular(tmax, dt, ["BUSA", "BUSB", "BUSC", "q1", "n1"], ["I%s%s" % (d, f) for d in "123" for f in "ABC"],
                       t_ini=tmax - 0.2001, passo_saida=max(1, int(round(4e-6 / dt))))
print("nós", len(c.nos), info, "%.0f s" % (time.time() - t0), "Vcc médio %.1f V" % np.mean(D["q1"] - D["n1"]))
r = {f: (emt.ordens(T, D["BUS" + f]), emt.ordens(T, sum(D["I%s%s" % (d, f)] for d in "123"))) for f in "ABC"}
ref = "C:/ATP/work/cabo_nativo/vf_cn.pl4"
if os.path.exists(ref) and FUNDO:
    g = emt.comparar_pl4(ref, r)
