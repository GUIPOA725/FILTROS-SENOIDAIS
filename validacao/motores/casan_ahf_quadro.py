"""CASAN COM filtro ativo nos cinco motores (REQ-SIM-052): ATP, ATPDraw (F2), Python de transitórios, Python de harmônicas por matrizes e OpenDSS.

Tempo: ATP e ATPDraw com o conversor chaveado e o controle em MODELS; Python com o mesmo controle e o conversor em valor médio (fsen/emt_ahf.py).
Frequência: a corrente da carga e a do filtro (tiradas do ATP, por fase e por ordem) entram como duas fontes na barra do CCM; a 5ª, a 7ª e a 11ª de
fundo do cadastro entram na fonte de média tensão. A rede é a do cadastro do caso: rede de MT com a sua capacitância, DOIS transformadores
separados (cada um com o seu cabo, por fase), cabo até o CCM. Python por matrizes e OpenDSS (transformador nativo) calculam a tensão da barra e
a corrente da rede – conferem a conta da rede, não o controle do filtro (o controle só existe nos motores do tempo).
uso: python casan_ahf_quadro.py <caso com filtro do ATP: ..._1.atp> [pasta do pacote ATPDraw]      (SEM_EMT=1 pula o Python de transitórios; DT_EMT_US = passo dele em µs, padrão 1:
com 2 µs a 47ª de tensão fica 13,8 % acima do ATP na fase A e a trava bloqueia; com 1 µs passa)
"""
import cmath
import contextlib
import csv
import io
import math
import os
import runpy
import sys

RAIZ = "C:/PlataformaFILTROS"
sys.path.insert(0, RAIZ)
sys.path.insert(0, RAIZ + "/validacao/motores")
import numpy as np
from fsen import casos_campo as CC, motores as M
from ahf_comum import H, espectros, fechar, linha

deck = sys.argv[1]
pac = sys.argv[2] if len(sys.argv) > 2 else ""
sai = RAIZ + "/gestao/saida/motores"
W = 2 * math.pi * 60
G = math.pi / 180
RD = CC.rede("casan_erab_chapeco")
VP = RD.V * math.sqrt(2 / 3)                                          # pico fase-neutro a vazio (derivação de −4,85 %)
K2 = (RD.V_mt / RD.V) ** 2
ZQ = RD.V ** 2 / (RD.scc_mva * 1e6)                                   # rede de MT referida à BT
RAMOS = RD.trafo_ramos()
A0 = dict(A=0.0, B=-120.0, C=120.0)
FUNDO = {f: {h: cmath.rect(VP * pc / 100, (h * (A0[f] - 90) + ang) * G) for h, (pc, ang) in RD.v_fundo.items()} for f in "ABC"}   # como no caso do ATP


def matrizes(Ic, If, fundo=True):
    """Python de harmônicas por matrizes de admitância (fsen.motores.Rede), uma rede por fase referida à BT (carga a 3 fios: as fases não se acoplam).
    Devolve V da barra e I da rede (cabo QTA–CCM), pico complexo por ordem."""
    V, I = {}, {}
    for f in "ABC":
        r = M.Rede()
        r.ramo("MT", "", ZQ / RD.xr_rede, ZQ / W)
        r.ramo("MT", "", 0.01, 0.0, RD.C_mt_nf * 1e-9 * K2)
        for k, (Rt, Lt, Rc, Lc, _c) in enumerate(RAMOS):
            u = "U%d" % (k + 1)
            r.ramo("MT", u, Rt, Lt)
            r.ramo("MT", u, RD.Rp_tr_fator * Lt * W)
            r.ramo(u, "", C=0.01e-6)
            r.ramo(u, "J", Rc * RD.cabo_fator(k, f), Lc * RD.cabo_fator(k, f))
        r.ramo("J", "BUS", RD.serie_R, RD.serie_L)
        r.ramo("BUS", "", C=54e-9)
        r.corrente("BUS", {h: If[f][h] - Ic[f][h] for h in H})
        if fundo:
            r.corrente("MT", {h: v / (ZQ / RD.xr_rede + 1j * h * ZQ) for h, v in FUNDO[f].items()})
        v = r.python()
        V[f] = {h: v["BUS"][h] for h in H}
        I[f] = {h: (v["J"][h] - v["BUS"][h]) / (RD.serie_R + 1j * h * W * RD.serie_L) for h in H}
    return V, I


def opendss(Ic, If, fundo=True, arq=""):
    """OpenDSS em modo harmônico, em ABC: fonte de MT com a distorção de fundo (sequência girando com a ordem), dois transformadores triângulo-estrela
    nativos, dispersão e cabo de cada um, carga e filtro como fontes de corrente com espectro por fase. Devolve (V, I da rede), pico complexo."""
    import py_dss_interface as pdi
    d = pdi.DSS()
    hs = [1] + H
    kv = RD.V / 1e3
    zq = RD.V_mt ** 2 / (RD.scc_mva * 1e6)
    L = ["clear", "set defaultbasefrequency=60",
         "new circuit.casan basekv=%g pu=1.0 angle=-60 phases=3 bus1=mt R1=%.9g X1=%.9g R0=%.9g X0=%.9g" % (RD.V_mt / 1e3, zq / RD.xr_rede, zq, zq / RD.xr_rede, zq)]
    if fundo:                                                         # ângulo da ordem h em relação à fundamental da MT: o trafo Dy gira ∓30° (seq. + / –)
        fh = sorted(RD.v_fundo)
        rel = lambda h: RD.v_fundo[h][1] - (30 * h + (-30 if h % 3 == 1 else 30))
        L += ["new spectrum.sfundo numharm=%d harmonic=(1 %s) %%mag=(100 %s) angle=(0 %s)" % (
                  len(fh) + 1, " ".join(map(str, fh)), " ".join("%.5f" % RD.v_fundo[h][0] for h in fh), " ".join("%.4f" % rel(h) for h in fh)),
              "edit vsource.source spectrum=sfundo scantype=none"]
    L.append("new capacitor.cmt phases=3 bus1=mt kv=%g kvar=%.9g R=%.9g" % (RD.V_mt / 1e3, W * RD.C_mt_nf * 1e-9 * RD.V_mt ** 2 / 1e3, 0.01 * K2))
    for k, (Rt, Lt, Rc, Lc, _c) in enumerate(RAMOS):
        n = k + 1
        L += ["new transformer.t%d phases=3 windings=2 buses=(mt,s%d.1.2.3.0) conns=(delta,wye) kvs=(%g,%.6f) kvas=(%g,%g) xhl=0.001 %%loadloss=0 %%noloadloss=0 %%imag=0 LeadLag=Lag"
              % (n, n, RD.V_mt / 1e3, kv, RD.trafos[k]["kva"], RD.trafos[k]["kva"]),
              "new reactor.disp%d phases=3 bus1=s%d bus2=u%d R=%.9g X=%.9g Rp=%.9g" % (n, n, n, Rt, Lt * W, RD.Rp_tr_fator * Lt * W),
              "new capacitor.cu%d phases=3 bus1=u%d kv=%.6f kvar=%.9g" % (n, n, kv, W * 0.01e-6 * RD.V ** 2 / 1e3)]
        for j, f in enumerate("ABC", 1):                              # condutores realmente ligados em cada fase
            L.append("new reactor.cabo%d%s phases=1 bus1=u%d.%d bus2=j.%d R=%.9g X=%.9g" % (n, f, n, j, j, Rc * RD.cabo_fator(k, f), Lc * W * RD.cabo_fator(k, f)))
    L += ["new reactor.serie phases=3 bus1=j bus2=bt R=%.9g X=%.9g" % (RD.serie_R, RD.serie_L * W),
          "new capacitor.cb phases=3 bus1=bt kv=%.6f kvar=%.9g" % (kv, W * 54e-9 * RD.V ** 2 / 1e3)]
    for n, f in enumerate("ABC", 1):
        for nome, I, sinal in (("c", Ic, 180.0), ("f", If, 0.0)):       # carga tira corrente da barra; filtro injeta
            if I is None:
                continue
            a0, g0 = abs(I[f][1]), math.degrees(np.angle(I[f][1]))
            L += ["new spectrum.s%s%d numharm=%d harmonic=(%s) %%mag=(%s) angle=(%s)" % (
                      nome, n, len(hs), " ".join(map(str, hs)), " ".join("%.6f" % (100 * abs(I[f][h]) / a0) for h in hs),
                      " ".join("%.4f" % (math.degrees(np.angle(I[f][h])) - h * g0 if h > 1 else 0.0) for h in hs)),
                  "new isource.i%s%d bus1=bt.%d phases=1 amps=%.6f angle=%.4f frequency=60 spectrum=s%s%d" % (nome, n, n, a0 / 2 ** .5, g0 + sinal, nome, n)]
    L += ["new monitor.m element=reactor.serie terminal=2 mode=0", "set voltagebases=[%g %.6f]" % (RD.V_mt / 1e3, kv), "calcvoltagebases", "solve",
          "solve mode=harmonics"]
    for x in L:
        e = d.text(x)
        if e and "error" in str(e).lower():
            raise RuntimeError("OpenDSS: %s -> %s" % (x[:60], e))
    if arq:
        open(arq, "w", encoding="utf-8").write("\n".join(L) + "\n")
    V, I = {f: {} for f in "ABC"}, {f: {} for f in "ABC"}
    for w in list(csv.reader(open(d.text("export monitors m").strip())))[1:]:
        h = int(round(float(w[1])))
        for k, f in enumerate("ABC"):
            V[f][h] = cmath.rect(float(w[2 + 2 * k]) * 2 ** .5, float(w[3 + 2 * k]) * G)
            I[f][h] = cmath.rect(float(w[8 + 2 * k]) * 2 ** .5, float(w[9 + 2 * k]) * G)
    return V, I


def conferir_fundo():
    """Só a distorção de fundo, sem carga: a tensão da barra tem de ser a mesma nos dois motores da frequência (confere ângulo e sequência no OpenDSS)."""
    zero = {f: {h: 0j for h in [1] + H} for f in "ABC"}
    Vm, _ = matrizes(zero, zero)
    Vo, _ = opendss(None, None)
    pior = 0.0
    for h in sorted(RD.v_fundo):
        for f in "ABC":
            pior = max(pior, abs(Vo[f][h] - Vm[f][h]) / abs(Vm[f][h]))
        print("fundo %2dª, fase A: matrizes %.3f V %.1f° | OpenDSS %.3f V %.1f° | cadastro %.3f V %.1f°" % (
            h, abs(Vm["A"][h]) / 2 ** .5, math.degrees(cmath.phase(Vm["A"][h])), abs(Vo["A"][h]) / 2 ** .5, math.degrees(cmath.phase(Vo["A"][h])),
            abs(FUNDO["A"][h]) / 2 ** .5, math.degrees(cmath.phase(FUNDO["A"][h]))))
    return pior


if __name__ == "__main__":
    A = espectros(deck.replace(".atp", ".pl4"))
    print("módulos no caso do ATP:", A["n_mod"])
    res = [linha("ATP", {f: A[f]["V"] for f in "ABC"}, {f: A[f]["Ig"] for f in "ABC"}, "conversor chaveado, controle em MODELS", "atp")]
    dd = os.path.join(pac, os.path.basename(deck).replace(".atp", ".pl4")) if pac else ""
    if dd and os.path.exists(dd):
        B = espectros(dd)
        res.append(linha("ATPDraw", {f: B[f]["V"] for f in "ABC"}, {f: B[f]["Ig"] for f in "ABC"}, "mesma rede, rodada no ATPDraw pelo F2", "atpdraw"))
    if not os.environ.get("SEM_EMT"):
        os.environ["COM_AHF"] = deck
        sys.argv = ["casan_emt.py", os.environ.get("DT_EMT_US", "1"), "0.5"]
        with contextlib.redirect_stdout(io.StringIO()) as _s:
            P = runpy.run_path(RAIZ + "/validacao/motores/casan_emt.py")["r"]
        print(_s.getvalue().strip().splitlines()[-1])
        res.append(linha("Python transitórios", {f: P[f][0] for f in "ABC"}, {f: P[f][1] for f in "ABC"},
                         "mesmo controle do módulo; conversor em valor médio; integrador próprio", "python_t"))
    Ic, If = {f: A[f]["Ic"] for f in "ABC"}, {f: A[f]["If"] for f in "ABC"}
    OF = "correntes da carga e do filtro tiradas do ATP; distorção de fundo do cadastro (confere a conta da rede, não o controle)"
    V, I = matrizes(Ic, If)
    for f in "ABC":
        V[f][1], I[f][1] = A[f]["V"][1], A[f]["Ig"][1]
    res.append(linha("Python harmônicas (matrizes)", V, I, OF, "python_f"))
    extra = {}
    try:
        extra["fundo_matrizes_x_opendss_pior_pct"] = 100 * conferir_fundo()
        V, I = opendss(Ic, If, arq=sai + "/casan_com_ahf.dss")
        for f in "ABC":
            V[f][1], I[f][1] = A[f]["V"][1], A[f]["Ig"][1]            # fundamental: a do ATP (o modo harmônico não resolve a carga na fundamental)
        res.append(linha("OpenDSS (modo harmônico)", V, I, OF + "; OpenDSS em ABC com dois transformadores triângulo-estrela nativos", "opendss"))
    except Exception as e:                                           # noqa: BLE001
        print("OpenDSS não rodou:", type(e).__name__, e)
    fechar("CASAN – com filtro ativo (%d módulos)" % A["n_mod"], res, sai + "/casan_com_ahf.json", extra, deck=deck)
