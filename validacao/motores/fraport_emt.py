"""Rede de 2000 kVA com 4 inversores de 400 kW, sem filtro: motor de transitórios em Python × ATP (REQ-SIM-025).

Entra: placa do trafo, cabo de catálogo, reator CC, capacitor CC. O ATP só aparece no fim, para comparar.
Simplificação declarada: o PWM e o motor entram como carga de potência constante no barramento CC.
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
S, V, Z, XR, SCC, XRR = 2000e3, 380.0, 0.06, 8.0, 1e11, 10.0        # placa; rede de MT quase infinita, como no caso
zb = V * V / S
R = Z * zb / math.sqrt(1 + XR ** 2)
X = R * XR
Xq = V * V / SCC
c = emt.Circuito()
fases = dict(A=0.0, B=-2 * math.pi / 3, C=2 * math.pi / 3)
c.bloco("MT", "", "rede", "Rede de MT", ["13,8 kV, vista pelo 380 V", "curto 100 GVA (quase infinita, PREMISSA)"])
for f, a in fases.items():
    c.fonte_v("S" + f, lambda t, a=a: V * math.sqrt(2 / 3) * math.sin(w * t + a) * min(1.0, t / 0.02))
    c.r("S" + f, "Q" + f, Xq / XRR)
    c.l("Q" + f, "P" + f, Xq / w)
c.bloco("MT", "BARRA 380 V", "trafo", "Transformador", ["2000 kVA, 13,8 kV / 380 V, Dyn", "Z 6 %, X/R 8", "Rp = 40·X em alta frequência (PREMISSA)"])
for f in fases:
    c.r("P" + f, "T" + f, R)
    c.l("T" + f, "BUS" + f, X / w)
    c.r("T" + f, "BUS" + f, 40 * X)                                  # alta frequência do trafo (PREMISSA, a mesma dos dois modelos)
c.bloco("BARRA 380 V", "", "capacitor", "Capacitância à terra", ["trafo e barramento, por fase"])
for f in fases:
    c.c("BUS" + f, "", 11e-9)
for d in "1234":
    c.bloco("BARRA 380 V", "INV " + d, "cabo", "Cabo " + d, ["2 × 240 mm² Cu por fase, 30 m", "ramo R-L em paralelo: pelicular"])
    for f in "ABC":
        c.l("BUS" + f, "a" + d + f, 3.402866747e-6, nome="I" + d + f)  # 30 m, 2 × 240 mm² Cu
        c.r("a" + d + f, "b" + d + f, 1.131e-3)
        c.l("b" + d + f, "R" + d + f, 0.34713325e-6)
        c.r("b" + d + f, "R" + d + f, 0.0123319538)
    c.bloco("INV " + d, "", "rc", "Filtro RFI " + d, ["3 µF em estrela + 0,1 µF à terra", "(PREMISSA)"])
    for f in "ABC":
        c.r("R" + d + f, "x" + d + f, 0.01)
        c.c("x" + d + f, "nx" + d, 3e-6)
        c.c("R" + d + f, "", 0.1e-6)
    c.r("nx" + d, "", 1e6)
    c.bloco("INV " + d, "CC " + d, "diodos", "Retificador " + d, ["6 diodos, Ron 1 mΩ", "amortecedor 50 Ω + 20 nF por diodo"])
    for f in "ABC":
        c.diodo("R" + d + f, "p" + d)
        c.diodo("n" + d, "R" + d + f)
        for o in ("p", "n"):
            c.r("R" + d + f, "s" + o + d + f, 50.0)
            c.c("s" + o + d + f, o + d, 0.02e-6)
    c.bloco("CC " + d, "LINK " + d, "indutor", "Indutor CC " + d, ["3 % (PREMISSA)"])
    c.l("p" + d, "m" + d, 57.4549344562e-6)                          # indutor CC de 3 %
    c.r("m" + d, "q" + d, 5.415e-4)
    c.bloco("LINK " + d, "", "capacitor", "Capacitor CC " + d, ["16 mF"])
    c.r("q" + d, "k" + d, 1e-3)
    c.c("k" + d, "n" + d, 16e-3)
    c.r("n" + d, "", 1e6)
    c.bloco("LINK " + d, "", "motor", "PWM + motor " + d, ["400 kW, potência constante", "(simplificação declarada)"])
    q, n = c.no("q" + d), c.no("n" + d)
    c.fonte_i("q" + d, "n" + d, lambda t, x, q=q, n=n: 400e3 / max(x[q] - x[n], 300.0) * min(1.0, max(0.0, (t - 0.025) / 0.01)))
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
    from fsen import atp, atp_ativo as aa
    p = atp.ler_pl4(ref)
    t, Q = p["t"], p["dados"]
    m = t > t[-1] - 0.2 - 1e-9
    g = {}
    for f in "ABC":
        o = []
        for s in ("V:BUS" + f, "I:BUS%s-FD%s" % (f, f)):
            y, tt = np.asarray(aa._ser(Q, s))[m][1:], np.asarray(t)[m][1:]
            o.append({h: 2 / len(y) * np.sum(y * np.exp(-2j * np.pi * 60 * h * tt)) for h in range(1, 51)})
        g[f] = o
    print("fase A | ordem | V ATP  V Python  dif% | I ATP  I Python  dif%")
    for h in (1, 5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49):
        l = []
        for j in (0, 1):
            a, b = abs(g["A"][j][h]) / 2 ** .5, abs(r["A"][j][h]) / 2 ** .5
            l.append("%8.3f %8.3f %+6.1f" % (a, b, 100 * (b / a - 1)))
        print("%3d | " % h + " | ".join(l))
    for f in "ABC":
        print(f, "DHTv ATP %.2f Python %.2f | DHTi ATP %.2f Python %.2f" % (emt.dht(g[f][0]), emt.dht(r[f][0]), emt.dht(g[f][1]), emt.dht(r[f][1])))
