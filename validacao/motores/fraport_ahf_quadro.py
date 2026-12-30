"""Fraport COM filtro ativo nos cinco motores (REQ-SIM-052): ATP, ATPDraw (F2), Python de transitórios, Python de harmônicas por matrizes e OpenDSS.

Tempo: ATP e ATPDraw com o conversor chaveado; Python com o mesmo controle e o conversor em valor médio (fsen/emt_ahf.py).
Frequência: a corrente da carga e a corrente do filtro (tiradas do ATP, por fase e por ordem) entram como duas fontes na rede do trafo;
Python por matrizes e OpenDSS em modo harmônico (transformador nativo) calculam a tensão da barra e a corrente da rede – conferem a conta da
rede, não o controle do filtro (o controle só existe nos motores do tempo).
uso: python fraport_ahf_quadro.py <caso R_1.atp da plataforma> [pasta do pacote ATPDraw R_1]
"""
import contextlib
import csv
import io
import json
import math
import os
import runpy
import sys

RAIZ = "C:/PlataformaFILTROS"
sys.path.insert(0, RAIZ)
import numpy as np
from fsen import atp, atp_ativo as aa, emt, motores as M

deck = sys.argv[1]
pac = sys.argv[2] if len(sys.argv) > 2 else ""
sai = RAIZ + "/gestao/saida/motores"
H = [h for h in range(5, 50) if h % 6 in (1, 5)]                  # ordens que o filtro compensa


def espectros(arq):
    q = atp.ler_pl4(arq)
    t = np.asarray(q["t"], float)
    m = t > t[-1] - 0.2 - 1e-9
    o = lambda n: emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], n), float)[m][1:])
    s = lambda a, b: {h: a[h] + b[h] for h in a}
    out = {}
    for f in "ABC":
        filt = o(f"I:AO{f}-XB{f}")
        for g in range(1, 8):
            filt = s(filt, o(f"I:AO{g}{f}-XB{f}"))
        out[f] = dict(V=o("V:BUS" + f), Ig=o(f"I:TR{f}-BUS{f}"), Ic=o(f"I:BUS{f}-FD{f}"), If=filt)
    return out


def linha(nome, V, I, origem):
    """V, I = {fase: {ordem: pico (complexo ou módulo)}}. DHT só com as ordens características (5ª a 49ª), igual em todos os motores."""
    d = lambda x: {f: 100 * math.sqrt(sum(abs(x[f][h]) ** 2 for h in H)) / abs(x[f][1]) for f in "ABC"}
    dv, di = d(V), d(I)
    return dict(nome=nome, origem=origem, dht_v=float(np.mean(list(dv.values()))), dht_i=float(np.mean(list(di.values()))), dht_v_fases=dv, dht_i_fases=di,
                V={h: float(np.mean([abs(V[f][h]) for f in "ABC"])) / 2 ** .5 for h in [1] + H},
                I={h: float(np.mean([abs(I[f][h]) for f in "ABC"])) / 2 ** .5 for h in [1] + H})


def opendss(Ic, If, kva=2000, vmt=13800.0, vbt=380.0, r_pct=0.888, x_pct=5.932, rp_x=40.0, c_f=11e-9):
    """OpenDSS em modo harmônico: transformador triângulo-estrela nativo, carga e filtro como duas fontes de corrente com espectro por fase.
    Devolve ({fase: {ordem: V eficaz}}, {fase: {ordem: I da rede eficaz}})."""
    import py_dss_interface as pdi
    d = pdi.DSS()
    zb = vbt ** 2 / (kva * 1e3)
    R, X = r_pct / 100 * zb, x_pct / 100 * zb
    hs = [1] + H
    L = ["clear", "new circuit.f basekv=%g pu=1.0 phases=3 bus1=mt mvasc3=1000000 mvasc1=1000000" % (vmt / 1e3), "set defaultbasefrequency=60",
         "new transformer.t1 phases=3 windings=2 buses=(mt,sec.1.2.3.0) conns=(delta,wye) kvs=(%g,%g) kvas=(%g,%g) xhl=0.001 %%loadloss=0 %%noloadloss=0 %%imag=0"
         % (vmt / 1e3, vbt / 1e3, kva, kva),
         "new reactor.disp phases=3 bus1=sec bus2=bt R=%.9g X=%.9g Rp=%.9g" % (R, X, rp_x * X),
         "new capacitor.cb phases=3 bus1=bt kv=%g kvar=%.9g" % (vbt / 1e3, 2 * math.pi * 60 * c_f * vbt ** 2 / 1e3)]
    for n, f in enumerate("ABC", 1):
        for nome, I, sinal in (("c", Ic, 180.0), ("f", If, 0.0)):       # carga tira corrente da barra; filtro injeta
            a0, g0 = abs(I[f][1]), math.degrees(np.angle(I[f][1]))
            L += ["new spectrum.s%s%d numharm=%d harmonic=(%s) %%mag=(%s) angle=(%s)" % (
                      nome, n, len(hs), " ".join(map(str, hs)), " ".join("%.6f" % (100 * abs(I[f][h]) / a0) for h in hs),
                      " ".join("%.4f" % (math.degrees(np.angle(I[f][h])) - h * g0 if h > 1 else 0.0) for h in hs)),
                  "new isource.i%s%d bus1=bt.%d phases=1 amps=%.6f angle=%.4f frequency=60 spectrum=s%s%d" % (nome, n, n, a0 / 2 ** .5, g0 + sinal, nome, n)]
    L += ["new monitor.m element=reactor.disp terminal=2 mode=0", "set voltagebases=[%g %g]" % (vmt / 1e3, vbt / 1e3), "calcvoltagebases", "solve",
          "solve mode=harmonics"]
    for x in L:
        e = d.text(x)
        if e and "error" in str(e).lower():
            raise RuntimeError("OpenDSS: %s -> %s" % (x[:60], e))
    open(sai + "/fraport_com_ahf.dss", "w", encoding="utf-8").write("\n".join(L) + "\n")
    V, I = {f: {} for f in "ABC"}, {f: {} for f in "ABC"}
    for w in list(csv.reader(open(d.text("export monitors m").strip())))[1:]:
        h = int(round(float(w[1])))
        for k, f in enumerate("ABC"):
            V[f][h], I[f][h] = float(w[2 + 2 * k]) * 2 ** .5, float(w[8 + 2 * k]) * 2 ** .5
    return V, I


def matrizes(Ic, If):
    """Python de harmônicas por matrizes de admitância (fsen.motores.Rede): mesma rede do trafo, duas fontes de corrente."""
    zb = 380 ** 2 / 2e6
    Rt, Xt = 0.00888 * zb, 0.05932 * zb
    V, I = {}, {}
    for f in "ABC":
        r = M.Rede()
        r.ramo("P", "", 1e-7, 380 ** 2 / 1e11 / (2 * np.pi * 60))
        r.ramo("P", "BUS", Rt, Xt / (2 * np.pi * 60))
        r.ramo("P", "BUS", 40 * Xt)
        r.ramo("BUS", "", C=11e-9)
        r.corrente("BUS", {h: (If[f][h] - Ic[f][h]) / 2 ** .5 for h in H})
        v = r.python()["BUS"]
        V[f] = {h: abs(v[h]) * 2 ** .5 for h in H}
        I[f] = {h: abs(v[h]) * 2 ** .5 / abs(1 / (1 / (Rt + 1j * h * Xt) + 1 / (40 * Xt))) for h in H}   # corrente no trafo = V / Z do trafo
    return V, I


A = espectros(deck.replace(".atp", ".pl4"))
res = [linha("ATP", {f: A[f]["V"] for f in "ABC"}, {f: A[f]["Ig"] for f in "ABC"}, "conversor chaveado, controle em MODELS")]
dd = os.path.join(pac, "R_1.pl4") if pac else ""
if dd and os.path.exists(dd):
    B = espectros(dd)
    res.append(linha("ATPDraw", {f: B[f]["V"] for f in "ABC"}, {f: B[f]["Ig"] for f in "ABC"}, "mesma rede, rodada no ATPDraw pelo F2"))
os.environ["COM_AHF"] = deck
os.environ["SAIDA"] = sai + "/fraport_emt_ahf.json"
sys.argv = ["fraport_emt.py", "2", "0.5"]
with contextlib.redirect_stdout(io.StringIO()):
    P = runpy.run_path(RAIZ + "/validacao/motores/fraport_emt.py")["r"]
res.append(linha("Python transitórios", {f: P[f][0] for f in "ABC"}, {f: P[f][1] for f in "ABC"},
                 "mesmo controle do módulo; conversor em valor médio; integrador próprio"))
Ic, If = {f: A[f]["Ic"] for f in "ABC"}, {f: A[f]["If"] for f in "ABC"}
OF = "correntes da carga e do filtro tiradas do ATP (mesma entrada: confere a conta da rede, não o controle)"
V, I = matrizes(Ic, If)
for f in "ABC":
    V[f][1], I[f][1] = A[f]["V"][1], A[f]["Ig"][1]
res.append(linha("Python harmônicas (matrizes)", V, I, OF))
try:
    V, I = opendss(Ic, If)
    for f in "ABC":
        V[f][1], I[f][1] = A[f]["V"][1], A[f]["Ig"][1]            # fundamental: a do ATP (o modo harmônico não resolve a carga na fundamental)
    res.append(linha("OpenDSS (modo harmônico)", V, I, OF + "; transformador nativo"))
except Exception as e:                                           # noqa: BLE001
    print("OpenDSS não rodou:", type(e).__name__, e)
ref = res[0]
print("%-30s %8s %8s | pior ordem em V (dif. %% do ATP) | pior ordem em I" % ("motor", "DHT V %", "DHT I %"))
for x in res:
    pv = max(H, key=lambda h: abs(x["V"][h] - ref["V"][h]))
    pi = max(H, key=lambda h: abs(x["I"][h] - ref["I"][h]))
    x["pior_v"] = dict(ordem=pv, dif_pct_V1=100 * (x["V"][pv] - ref["V"][pv]) / ref["V"][1])
    x["pior_i"] = dict(ordem=pi, dif_pct_I1=100 * (x["I"][pi] - ref["I"][pi]) / ref["I"][1])
    print("%-30s %8.2f %8.2f | %2dª %+.3f %% de V1 | %2dª %+.3f %% de I1" % (x["nome"], x["dht_v"], x["dht_i"], pv, x["pior_v"]["dif_pct_V1"], pi, x["pior_i"]["dif_pct_I1"]))
json.dump(dict(caso="Fraport – com filtro ativo (8 módulos)", ordens=H, motores=res), open(sai + "/fraport_com_ahf.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
