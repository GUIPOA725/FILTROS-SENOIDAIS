"""CASAN sem filtro: 2 trafos de 1000 kVA em paralelo e 3 inversores de 500 cv, motor de transitórios em Python × ATP × medição (REQ-SIM-025).

Dados do cadastro do caso (placa, derivação, cabos, curto da rede), sequência negativa medida e 5ª e 7ª de fundo na rede de MT. Cada trafo é completo: triângulo-estrela, dispersão nos dois lados e núcleo saturável.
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
from fsen import casos_campo as CC

# Auditoria de 29/12/2026: nada de número copiado do caso do ATP nem de impedância ajustada por fase. Tudo sai do cadastro do caso
# (placa do trafo, derivação, cabos do PTW, curto da concessionária) pelas mesmas funções que montam o caso do ATP.
ALT = os.environ.get("ALT") or None                                   # v1.64.0 (REQ-SIM-048): alternativa de filtro passivo do cadastro
RD = CC.rede("casan_erab_chapeco", alternativa=ALT, **({"n_drv": int(os.environ["N_INV"])} if os.environ.get("N_INV") else {}))
NINV = int(RD.n_drv)
VMT, VF = RD.V_mt, RD.V / math.sqrt(3)                               # V é a tensão a vazio (derivação de −4,85 %): 399,4 V
VP = RD.V * math.sqrt(2 / 3)
_bt = {}
for f, a0 in zip("ABC", (0.0, -120.0, 120.0)):                       # positiva + negativa medida + 5ª e 7ª de fundo, como no caso do ATP
    v1 = cmath.rect(VP, (a0 - 90) * G) + cmath.rect(VP * RD.deseq_pct / 100, (-a0 - 90 + RD.deseq_graus) * G)
    _bt[f] = [(1, abs(v1), math.degrees(cmath.phase(v1)))] + [(h, VP * pc / 100, h * (a0 - 90) + ang) for h, (pc, ang) in sorted(RD.v_fundo.items())]
SRC = {}                                                             # fonte de MT que devolve essa tensão no secundário do trafo Dyn (V_AB/n = Va)
for f, g_ in zip("ABC", "CAB"):
    SRC[f] = [(h, VMT / VF / 3 * (cmath.rect(a, p * G) - cmath.rect(b, q * G))) for (h, a, p), (_, b, q) in zip(_bt[f], _bt[g_])]
K2 = (VMT / RD.V) ** 2
ZQ = VMT ** 2 / (RD.scc_mva * 1e6)                                    # rede de MT no lado de MT: R = X/(X/R), como no caso do ATP
RAMOS = RD.trafo_ramos()                                             # (R, L, cabo R, cabo L, C) de cada trafo, na base nominal de 380 V
TR = {f: (RAMOS[0][0], RAMOS[0][1], RD.Rp_tr_fator * RAMOS[0][1] * w) for f in "ABC"}
CB = {str(k + 1): {f: (x[2] * RD.cabo_fator(k, f), x[3] * RD.cabo_fator(k, f)) for f in "ABC"} for k, x in enumerate(RAMOS)}   # condutores ligados por fase
BR = {f: (RD.serie_R, RD.serie_L) for f in "ABC"}
DRV = RD.lista_drives()[0]
if os.environ.get("P_INV_KW"):                                        # ponto de operação da etapa (potência medida por inversor)
    DRV = dict(DRV, P=float(os.environ["P_INV_KW"]) * 1e3)
RMOT, LMOT, _iN, _aN, _vpm = RD.motor_fcem(DRV)
LM, RM = LMOT + 3.125e-6, RMOT + 9.425e-4
_z = RMOT + 1j * w * LMOT
EM, FE = _iN * abs(_z), _aN + float(np.angle(_z))
LCC = DRV["ldc_pct"] / 100 * RD.Vb ** 2 / DRV["P"] / w * 2           # indutor CC: % na base nominal do inversor (PREMISSA: 3 %)
PORT = [(0.0, 0.5, 0.0), (0.31, 0.19, 1.94778745), (0.58, -0.08, 3.64424748)]
c = emt.Circuito()
c.bloco("CELESC", "", "rede", "Rede de MT", ["23,1 kV", "2000 A, X/R 8", "5ª e 7ª de fundo" if FUNDO else "sem distorção de fundo"])
for f in "ABC":
    e = [(h * w, abs(v), cmath.phase(v)) for h, v in SRC[f] if FUNDO or h == 1]
    c.fonte_v("S" + f, lambda t, e=e: sum(emt.partida(a, q, g, t) for q, a, g in e))
    c.r("S" + f, "Q" + f, ZQ / RD.xr_rede)
    c.l("Q" + f, "MT" + f, ZQ / w)
c.bloco("CELESC", "", "capacitor", "Capacitância da MT", ["200 nF por fase (PREMISSA)"])
for f in "ABC":
    c.r("MT" + f, "cm" + f, 0.01 * K2)
    c.c("cm" + f, "", RD.C_mt_nf * 1e-9)
NUC = trafo_atp.placa(1000, VMT, RD.V, RD.trafo_io_pct, RD.trafo_po_w_kva * 1000)                  # a vazio 1,3 % e 1,55 W/kVA (PREMISSA)
kt = 3 * (VMT / RD.V) ** 2                                            # impedância por fase da BT → enrolamento em triângulo da MT
for k in "12":
    c.bloco("CELESC", "BT TR0" + k, "trafo", "TR-0" + k, ["1000 kVA, 23,1 kV / 380 V, Dyn", "R e X de placa (1,03 % + j5,89 %), derivação −4,85 %", "núcleo com saturação, 1 nF MT–BT", "Rp = 40·X em alta frequência (PREMISSA)"])
    c.trafo_dyn("T" + k, "MT", "u" + k, VMT, VF, {f: TR[f][0] / 2 * kt for f in TR}, {f: TR[f][1] / 2 * kt for f in TR}, {f: TR[f][0] / 2 for f in TR},
                {f: TR[f][1] / 2 for f in TR}, NUC["curva"], NUC["rmag"], {f: TR[f][2] for f in TR}, 1e-9 / 3)
    for f in "ABC":
        c.c("u" + k + f, "", 0.01e-6)
    c.bloco("BT TR0" + k, "QTA", "cabo", "Cabo BT TR0" + k, ["R e X do estudo do PTW"])
    for f in "ABC":
        c.r("u" + k + f, "v" + k + f, CB[k][f][0])
        c.l("v" + k + f, "J" + f, CB[k][f][1])
c.bloco("QTA", "BARRA CCM", "cabo", "Cabo QTA–CCM", ["R e X do estudo do PTW"])
AHF = os.environ.get("COM_AHF", "")                                  # caminho do caso do ATP com filtro ativo (REQ-SIM-052)
BT = "TB" if AHF else "BUS"
for f in "ABC":
    c.r("J" + f, "j" + f, BR[f][0])
    c.l("j" + f, BT + f, BR[f][1])
    if AHF:                                                          # medição da corrente da rede (o TC do filtro): shunt + indutor de leitura
        c.r("TB" + f, "TC" + f, 1e-5)
        c.l("TC" + f, "BUS" + f, 1e-9, nome="IG" + f)
c.bloco("BARRA CCM", "", "capacitor", "Capacitância dos cabos", ["54 nF por fase"])
for f in "ABC":
    c.c("BUS" + f, "", 54e-9)
for j, rp in enumerate(RD.passivo or []):                             # filtro passivo: os mesmos R, L, C do caso do ATP, estrela isolada por ramo
    Rp_, Lp_, Cp_ = RD.passivo_RLC(rp)
    if str(rp.get("tipo", "")) == "passa_alta":
        raise SystemExit("ramo passa-alta ainda não está no modelo em Python no tempo")
    c.bloco("BARRA CCM", "", "capacitor", "Filtro passivo %d" % (j + 1), ["%g kvar, h %g, q %g" % (rp["kvar"], rp["h"], rp.get("q", 50.0))])
    for f in "ABC":
        c.r("BUS" + f, "pf%d%s" % (j, f), Rp_)
        c.l("pf%d%s" % (j, f), "pg%d%s" % (j, f), Lp_)
        c.r("pg%d%s" % (j, f), "ph%d%s" % (j, f), 1e-4)
        c.c("ph%d%s" % (j, f), "pn%d" % j, Cp_)
INV = "123"[:NINV]
for d in INV:
    at, am, an = PORT[int(d) - 1]
    emt.inversor6p(c, d, "BARRA CCM", cabo=(1.875e-6, 5.655e-4, None, None), rfi=(3e-6, 0.1e-6), Lcc=LCC, Rcc=LCC * w / 40, Ccc=RD.C_dc_uf_kw * 1e-6 * DRV["P"] / 1e3,
                   Rdes=69.459858 * (RD.V / 388.0) ** 2, Lm=LM, Rm=RM, E=EM, fe=FE, Vref=2 * _vpm, vmin=0.7 * 1.35 * RD.V, fc=2000.0, portadora=(at, am), angulo=an, notas=dict(cabo=["0,57 mΩ, 1,9 µH por fase"]))
if AHF:                                                              # mesmo módulo de 150 A SiC da Fraport (filtro de saída medido no fabricante);
    from fsen import emt_ahf                                         # alimentador do filtro: o da Fraport, PREMISSA (a CASAN não tem projeto do painel)
    MODS = emt_ahf.montar(c, AHF, L1=0.25e-3, R1=3.1415926536e-3, Cf=10e-6, Rd=0.7, L2=0.05e-3, R2=6.2831853072e-4,
                          cabo=(3.6946e-4, 1.1116031373e-6, 1.1339686265e-7, 4.0284382564e-3), Cdc=4700e-6, C_cabo=2.94e-9)
if os.environ.get("SO_REDE"):
    raise SystemExit
t0 = time.time()
if AHF:
    T, D, info = c.simular(tmax, dt, ["BUSA", "BUSB", "BUSC"], ["IG" + f for f in "ABC"] + ["IF" + f for f in "ABC"] + ["I%s%s" % (d, f) for d in INV for f in "ABC"],
                           t_ini=tmax - 0.2001, passo_saida=max(1, int(round(4e-6 / dt))))
    print("nós", len(c.nos), info, "%.0f s" % (time.time() - t0), "| Vcc módulo 1 %.1f V, corrente ativa pedida pela malha de Vcc %.1f A (pico)" % (MODS[0].vdc, MODS[0].ipk))
    r = {f: (emt.ordens(T, D["BUS" + f]), emt.ordens(T, D["IG" + f]), emt.ordens(T, D["IF" + f])) for f in "ABC"}
else:
    T, D, info = c.simular(tmax, dt, ["BUSA", "BUSB", "BUSC", "q1", "n1"], ["I%s%s" % (d, f) for d in INV for f in "ABC"],
                           t_ini=tmax - 0.2001, passo_saida=max(1, int(round(4e-6 / dt))))
    print("nós", len(c.nos), info, "%.0f s" % (time.time() - t0), "Vcc médio %.1f V" % np.mean(D["q1"] - D["n1"]))
    r = {f: (emt.ordens(T, D["BUS" + f]), emt.ordens(T, sum(D["I%s%s" % (d, f)] for d in INV))) for f in "ABC"}
    ref = "C:/ATP/work/cabo_nativo/vf_c3.pl4"
    if os.path.exists(ref) and FUNDO and not ALT:
        g = emt.comparar_pl4(ref, r)
