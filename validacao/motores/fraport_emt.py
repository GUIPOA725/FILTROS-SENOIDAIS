"""Rede de 2000 kVA com 4 inversores de 400 kW, sem filtro: motor de transitórios em Python × ATP (REQ-SIM-025).

Entra: placa do trafo, cabo de catálogo, reator CC, capacitor CC. O ATP só aparece no fim, para comparar.
PWM, cabo e motor completos (emt.CargaPWM); chaves do inversor ideais. Mesmos dados de entrada do caso do ATP.
uso: python fraport_emt.py [dt_us] [tmax]
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, "C:/PlataformaFILTROS")
import numpy as np
from fsen import emt

dt = float(sys.argv[1]) * 1e-6 if len(sys.argv) > 1 else 2e-6
tmax = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
w = 2 * math.pi * 60
S, V, Z, XR = 2000e3, 380.0, 0.06, 5.932 / 0.888                      # R 0,888 % e X 5,932 %, os do caso do ATP
zb = V * V / S
R = Z * zb / math.sqrt(1 + XR ** 2)
X = R * XR
RON = 1e-4
LMOT, RMOT = 75.9189230856e-6, 2.2896607779e-3                       # motor equivalente
LM, RM = LMOT + 6.25e-6, RMOT + 1.885e-3                             # mais o cabo do motor
_z = RMOT + 1j * w * LMOT
EM, FE = 7964.9575 * abs(_z), -1.62323838 + float(np.angle(_z))      # no ATP a fem entra como fonte de corrente em paralelo com o motor
PORT = [(0.0, 0.5, 0.0), (0.31, 0.19, 1.94778745), (0.58, -0.08, 3.64424748), (0.83, -0.33, 5.2150438)]   # portadoras e ângulos não sincronizados
c = emt.Circuito()
c.bloco("MT", "", "rede", "Rede de MT", ["13,8 kV", "curto 100 GVA (quase infinita, PREMISSA)"])
for f, a in dict(A=-120, B=120, C=0).items():
    c.fonte_v("S" + f, lambda t, a=math.radians(a): emt.partida(11267.653, w, a, t))
    c.r("S" + f, "Q" + f, 1.9044e-4)
    c.l("Q" + f, "MT" + f, 5.0515778937e-6)
c.bloco("MT", "BARRA 380 V", "trafo", "Transformador", ["2000 kVA, 13,8 kV / 380 V, Dyn", "Z 6 % (R 0,888 %, X 5,932 %)", "núcleo com saturação", "Rp = 40·X em alta frequência (PREMISSA)"])
SAT = [(.15362677, 12.94204704), (.24539589, 25.88409409), (.32949682, 38.82614113), (.43593792, 45.29716466), (.88815344, 51.76818818),
       (1.88674819, 55.0036997), (13.1057099, 59.85696758), (102.6959706, 64.71023522), (415.24488591, 67.94574698)]     # A, V·s na MT
n2_ = (13800 / 219.39) ** 2
c.trafo_dyn("T1", "MT", "BUS", 13800.0, 219.39, R / 2 * n2_, X / w / 2 * n2_, R / 2, X / w / 2, SAT, 1.84e5, 40 * X, 0.33333e-9)
c.bloco("BARRA 380 V", "", "capacitor", "Capacitância à terra", ["trafo e barramento, por fase"])
for f in "ABC":
    c.c("BUS" + f, "", 11e-9)
for d in "1234":
    at, am, an = PORT[int(d) - 1]
    emt.inversor6p(c, d, "BARRA 380 V", cabo=(3.402866747e-6, 1.131e-3, 0.34713325e-6, 0.0123319538), rfi=(3e-6, 0.1e-6), Lcc=57.4549344562e-6, Rcc=5.415e-4,
                   Ccc=16e-3, Rdes=65.79225, Lm=LM, Rm=RM, E=EM, fe=FE, Vref=497.8, vmin=359.1, fc=3600.0, portadora=(at, am), angulo=an, ron=RON,
                   notas=dict(cabo=["2 × 240 mm² Cu por fase, 30 m", "ramo R-L em paralelo: pelicular"], cc=["3 % (PREMISSA)"]))
if os.environ.get("SO_REDE"):                                        # usado pelo desenho: monta o circuito e não simula
    raise SystemExit
t0 = time.time()
T, D, info = c.simular(tmax, dt, ["BUSA", "BUSB", "BUSC", "q1", "n1"], ["I%s%s" % (d, f) for d in "1234" for f in "ABC"],
                       t_ini=tmax - 0.2001, passo_saida=max(1, int(round(4e-6 / dt))))
print("nós", len(c.nos), info, "%.0f s" % (time.time() - t0))
r = {f: (emt.ordens(T, D["BUS" + f]), emt.ordens(T, sum(D["I%s%s" % (d, f)] for d in "1234"))) for f in "ABC"}
print("Vcc médio %.1f V" % np.mean(D["q1"] - D["n1"]))
ref = "C:/ATP/work/cabo_nativo/vf_f.pl4"
if os.path.exists(ref):
    g = emt.comparar_pl4(ref, r)
