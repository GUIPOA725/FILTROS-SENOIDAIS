"""Rede do estudo escrita com os componentes nativos do OpenDSS (Vsource, Line, Transformer, Isource, Spectrum, Reactor, Capacitor).

Trifásica, em volts e quilômetros reais, com os nomes do projeto: abre e roda no programa OpenDSS (REQ-SIM-035).
"""
from __future__ import annotations

import csv
import math
import os
import re
from typing import Any, Dict, List

W = 2 * math.pi * 60


def _n(t: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", t.strip()).strip("_")


def coordenadas(eq) -> Dict[str, tuple]:
    """Posição de cada barra igual à do unifilar, para o 'Plot Circuit' do programa."""
    from .motores_desenho import _posicoes
    eq = [dict(e) for e in eq]
    raiz = next(e["a"] for e in eq if e["tipo"] == "rede")
    xn, _xe, niv, _l = _posicoes([e for e in eq if e["tipo"] != "rede"], raiz)
    return {n: (round(100 * xn[n], 1), -100 * niv[n]) for n in xn}


def script(ent: Dict[str, Any], sai: Dict[str, Any], no: str, I_inv: float, ang_v: float, ligacoes=(), coord: str = "", fases=None, P_trafo=None) -> List[str]:
    """fases = {h: 3 fasores de corrente de carga} (medição): injeta fase por fase, com todas as sequências, no lugar do espectro equilibrado.

    ent/sai = fsen.motores.ler_entrada_ptw / ler_hiwave; no = barra da corrente harmônica; I_inv = A por inversor na fundamental."""
    g = ent["rede"][0]
    kv = ent["trafos"][0]["V1"] / 1e3
    zb = kv ** 2 / 100
    L = ["! Rede do estudo com componentes nativos do OpenDSS - gerada pela Plataforma FSEN a partir da entrada gravada pelo PTW",
         "Clear", "Set DefaultBaseFrequency=60",
         f"New Circuit.{_n(g['nome'])} bus1={_n(g['barra'])} basekv={kv:g} pu=1.0 phases=3 R1={g['z1'][0] * zb:.6g} X1={g['z1'][1] * zb:.6g} R0={g['z0'][0] * zb:.6g} X0={g['z0'][1] * zb:.6g}",
         f"!   curto trifasico {g['A']:g} A, X/R {g['xr']:g}", "", "! ---- Transformadores (um por equipamento, sem equivalente)"]
    for t in ent["trafos"]:
        L.append(f"New Transformer.{_n(t['nome'])} phases=3 windings=2 buses=({_n(t['de'])}, {_n(t['para'])}.1.2.3.0) conns=(delta, wye) kvs=({t['V1'] / 1e3:g}, {t['V2'] / 1e3:g}) "
                 f"kvas=({t['kva']:g}, {t['kva']:g}) XHL={t['z1'][1]:g} %LoadLoss={t['z1'][0]:g} %NoLoadLoss=0 %imag=0 taps=({1 + t['tap'] / 100:.4f}, 1.0) LeadLag=Lag")
    L += ["", "! ---- Cabos (R e X em ohm/km ja divididos pelos condutores em paralelo)"]
    vis: Dict[str, int] = {}
    for c in ent["cabos"]:
        k = _n(c["nome"])
        vis[k] = vis.get(k, 0) + 1
        if sum(_n(x["nome"]) == k for x in ent["cabos"]) > 1:
            k += "_" + _n(c["de"])
        q = c["n"]
        L.append(f"New Line.{k} bus1={_n(c['de'])} bus2={_n(c['para'])} phases=3 length={c['m'] / 1000:g} units=km r1={c['z1'][0] / q:.6g} x1={c['z1'][1] / q:.6g} "
                 f"r0={c['z0'][0] / q:.6g} x0={c['z0'][1] / q:.6g} c1=0 c0=0 rg=0 xg=0   ! {q} x {c['mm2'] or '-'} mm2 por fase, {c['m']:g} m")
    for a, b in ligacoes:
        L.append(f"New Line.LIGACAO_{_n(a)}_{_n(b)} bus1={_n(a)} bus2={_n(b)} phases=3 switch=yes r1=1e-6 x1=1e-6 r0=1e-6 x0=1e-6 c1=0 c0=0 rg=0 xg=0 length=1   ! ligacao direta")
    if sai["filtros"]:
        L += ["", "! ---- Filtros passivos: R-L em serie com o capacitor, estrela sem neutro"]
    for f in sai["filtros"]:
        C = f["kvar"] * 1e3 / (W * f["V_nom"] ** 2)
        X = 1 / (W * C) / f["ordem"] ** 2
        k, b = _n(f["nome"]), _n(f["barra"])
        L.append(f"New Reactor.{k} phases=3 bus1={b} bus2={k}_C R={X * f['ordem'] / f['Q']:.6g} X={X:.6g}   ! sintonia {f['ordem']:g} ({f['ordem'] * 60:g} Hz), Q {f['Q']:g}")
        L.append(f"New Capacitor.{k} phases=3 bus1={k}_C.1.2.3 bus2={k}_N.1.1.1 kvar={f['kvar']:g} kv={f['V_nom'] / 1e3:g}")
        L.append(f"New Reactor.{k}_N phases=1 bus1={k}_N.1 bus2={k}_N.0 R=1e6 X=0   ! neutro isolado")
    if fases:
        L += ["", "! ---- Carga medida, uma fonte por fase (A, B, C): contem as sequencias zero, positiva e negativa de cada ordem"]
        for j, f in enumerate("ABC"):
            for nome, e in ((f"FUND_{f}", {1: fases[1][j]}), (f"HARM_{f}", {h: v[j] for h, v in fases.items() if h > 1})):
                q = {h: (abs(v), math.degrees(math.atan2(-v.imag, -v.real))) for h, v in e.items()}
                am, an = (q[1] if nome.startswith("FUND") else (1, 0))
                mg = " ".join("%.6g" % (100 * x[0] / (am if am != 1 else 1)) for x in q.values())
                ag = " ".join("%.5f" % (0 if nome.startswith("FUND") else x[1]) for x in q.values())
                L.append(f"New Spectrum.{nome} numharm={len(q)} harmonic=({' '.join(map(str, q))}) %mag=({mg}) angle=({ag})")
                L.append(f"New Isource.{nome} bus1={_n(no)}.{j + 1} phases=1 amps={am:.6g} angle={an:.5f} spectrum={nome}")
    else:
        L += ["", "! ---- Cargas: inversores so com a fundamental (como no estudo) e a corrente harmonica medida, 1 A x espectro",
              "New Spectrum.SO_FUNDAMENTAL numharm=1 harmonic=(1) %mag=(100) angle=(0)"]
        for nome, sel in (("MEDIDO", lambda h: h % 3), ("MEDIDO_TRIPLAS", lambda h: h % 3 == 0)):
            e = {h: v for h, v in sai["fonte"].items() if h > 1 and sel(h)}
            L.append(f"New Spectrum.{nome} numharm={len(e)} harmonic=({' '.join(map(str, e))}) %mag=({' '.join('%g' % a for a, _ in e.values())}) angle=({' '.join('%g' % a for _, a in e.values())})")
        for v in ent["inversores"]:
            a = ang_v - math.degrees(math.acos(v["fp"])) + 180
            L.append(f"New Isource.{_n(v['nome'])} bus1={_n(v['de'])} phases=3 amps={I_inv:g} angle={a:.3f} spectrum=SO_FUNDAMENTAL   ! {v['kw']:g} kW, fp {v['fp']:g}")
        L += [f"New Isource.HARMONICAS bus1={_n(no)} phases=3 amps=1 angle=0 spectrum=MEDIDO scantype=pos sequence=pos",
              f"New Isource.HARMONICAS_TRIPLAS bus1={_n(no)} phases=3 amps=1 angle=0 spectrum=MEDIDO_TRIPLAS scantype=zero sequence=zero", ""]
    L.append("! ---- Medidor de tensao na barra das cargas")
    ult = next(_ for _ in ent["cabos"] if _["para"] == no)
    L += [f"New Monitor.TENSAO element=Line.{_n(ult['nome'])} terminal=2 mode=0", f"Set VoltageBases=[{kv:g}, {ent['trafos'][0]['V2'] / 1e3:g}]", "CalcVoltageBases"]
    if coord:
        L.append(f"BusCoords {coord}")
    L.append("Solve")
    if P_trafo is None:                                           # manual do HI_WAVE e padrao do OpenDSS (XRConst=NO): R fixo, X = h.X1
        return L + ["Solve mode=harmonics"]
    from .motores import pelicular
    L += ["", f"! ---- Harmonicas ordem por ordem, com R corrigido: cabo IEC 60287-1-1; trafo R(1+P.h2), P = {P_trafo:g} (Grady 2012, eq. 5.4)"]
    ordens = sorted(h for h in (fases or sai["fonte"]) if h >= 1)
    for h in ordens:
        for c in ent["cabos"]:
            if c["mm2"]:
                g = pelicular(c["z1"][0], 60 * h) / pelicular(c["z1"][0], 60)
                k = _n(c["nome"])
                if sum(_n(x["nome"]) == k for x in ent["cabos"]) > 1:
                    k += "_" + _n(c["de"])
                L.append(f"Line.{k}.r1={c['z1'][0] / c['n'] * g:.6g}")
                L.append(f"Line.{k}.r0={c['z0'][0] / c['n'] * g:.6g}")
        for t in ent["trafos"]:
            L.append(f"Transformer.{_n(t['nome'])}.%LoadLoss={t['z1'][0] * (1 + P_trafo * h * h) / (1 + P_trafo):.6g}")
        L += [f"Set harmonics=({h})", "Solve mode=harmonics"]
    return L


def script_rede(nome: str, rede: Dict[str, Any], trafos, cabos, cargas, capacitores=(), coord: str = "") -> List[str]:
    """Rede trifásica radial com componentes nativos, a partir dos dados do projeto (sem PTW).

    rede = {barra, kv, scc_mva, xr, ang}; trafos = [{nome, de, para, kv1, kv2, kva, r_pct, x_pct, rp_fator}]; rp_fator: resistor em paralelo com o
    trafo = fator × X, posto como um segundo trafo só resistivo (o Transformer do OpenDSS não tem esse campo).
    cabos = [{nome, de, para, km, r1, x1, r0, x0, x2, rp2}]: x2 (ohm a 60 Hz) em paralelo com rp2 = efeito pelicular.
    cargas = [{nome, barra, fases = {h: 3 fasores eficazes de corrente consumida}}]; capacitores = [{nome, barra, uF, kv}]."""
    g = rede
    z = g["kv"] ** 2 / g["scc_mva"]
    r = z / math.sqrt(1 + g["xr"] ** 2)
    L = [f"! {nome} - rede com componentes nativos do OpenDSS, gerada pela Plataforma FSEN", "Clear", "Set DefaultBaseFrequency=60",
         f"New Circuit.{_n(g.get('nome', 'REDE'))} bus1={_n(g['barra'])} basekv={g['kv']:g} pu=1.0 angle={g.get('ang', 0):g} phases=3 R1={r:.6g} X1={r * g['xr']:.6g} R0={r:.6g} X0={r * g['xr']:.6g}",
         "", "! ---- Transformadores"]
    for t in trafos:
        base = f"phases=3 windings=2 buses=({_n(t['de'])}, {_n(t['para'])}.1.2.3.0) conns=(delta, wye) kvs=({t['kv1']:g}, {t['kv2']:g}) kvas=({t['kva']:g}, {t['kva']:g}) %NoLoadLoss=0 %imag=0 LeadLag=Lag"
        L.append(f"New Transformer.{_n(t['nome'])} {base} XHL={t['x_pct']:g} %LoadLoss={t['r_pct']:g}")
        if t.get("rp_fator"):
            L.append(f"New Transformer.{_n(t['nome'])}_AF {base} XHL=0.01 %LoadLoss={t['rp_fator'] * t['x_pct']:g}   ! resistor de alta frequencia, {t['rp_fator']:g} x X (PREMISSA)")
    L += ["", "! ---- Cabos"]
    for c in cabos:
        k, meio = _n(c["nome"]), _n(c["para"]) + "_P"
        L.append(f"New Line.{k} bus1={_n(c['de'])} bus2={meio if c.get('x2') else _n(c['para'])} phases=3 length={c['km']:g} units=km r1={c['r1']:.6g} x1={c['x1']:.6g} r0={c['r0']:.6g} x0={c['x0']:.6g} c1=0 c0=0 rg=0 xg=0")
        if c.get("x2"):
            L.append(f"New Reactor.{k}_PEL phases=3 bus1={meio} bus2={_n(c['para'])} R=0 X={c['x2']:.6g} Rp={c['rp2']:.6g}   ! efeito pelicular")
    for c in capacitores:
        L.append(f"New Capacitor.{_n(c['nome'])} phases=3 bus1={_n(c['barra'])} kv={c['kv']:g} kvar={W * c['uF'] * 1e-6 * (c['kv'] * 1e3) ** 2 / 1e3:.6g}")
    L += ["", "! ---- Cargas: corrente de cada fase, com modulo e angulo por ordem"]
    for q in cargas:
        for j, f in enumerate("ABC"):
            for tipo, e in (("FUND", {1: q["fases"][1][j]}), ("HARM", {h: v[j] for h, v in q["fases"].items() if h > 1})):
                k = f"{_n(q['nome'])}_{tipo}_{f}"
                p = {h: (abs(v), math.degrees(math.atan2(-v.imag, -v.real))) for h, v in e.items()}
                am, an = p[1] if tipo == "FUND" else (1, 0)
                L.append(f"New Spectrum.{k} numharm={len(p)} harmonic=({' '.join(map(str, p))}) %mag=({' '.join('%.6g' % (100 * a / am) for a, _ in p.values())}) "
                         f"angle=({' '.join('%.5f' % (0 if tipo == 'FUND' else g_) for _, g_ in p.values())})")
                L.append(f"New Isource.{k} bus1={_n(q['barra'])}.{j + 1} phases=1 amps={am:.6g} angle={an:.5f} spectrum={k}")
    L += ["", f"New Monitor.TENSAO element=Transformer.{_n(trafos[0]['nome'])} terminal=2 mode=0", f"Set VoltageBases=[{g['kv']:g}, {trafos[0]['kv2']:g}]", "CalcVoltageBases"]
    return L + ([f"BusCoords {coord}"] if coord else []) + ["Solve", "Solve mode=harmonics"]


def _fluxo(d) -> Dict[str, Any]:
    """Fluxo de potência em ABC lido do circuito: V fase-neutro por barra, kW e kvar por fase no primeiro terminal de cabos e trafos, perdas."""
    b, el = {}, {}
    for n in d.circuit.buses_names:
        d.circuit.set_active_bus(n)
        v = d.bus.vmag_angle
        b[n.upper()] = [float(x) for x in v[:6:2]]
    for e in d.circuit.elements_names:
        if e.lower().startswith(("line.", "transformer.")):
            d.circuit.set_active_element(e)
            p = [float(x) for x in d.cktelement.powers[:6]]
            i = [float(x) for x in d.cktelement.currents_mag_ang[:6:2]]
            el[e] = dict(kw=p[::2], kvar=p[1::2], A=i)
    return dict(barras=b, elementos=el, perdas_kw=float(d.circuit.losses[0]) / 1000)


def rodar(linhas: List[str], pasta: str) -> Dict[str, Any]:
    from py_dss_interface import DSS
    d = DSS()
    d.text(f"set datapath={pasta}")
    aviso, r_, fluxo = [], [], {}
    for x in linhas:
        x = x.split("   !")[0]
        if x.strip() and not x.startswith("!"):
            r = d.text(x)
            if r:
                aviso.append((x[:60], r))
            if x.strip() == "Solve":                              # fluxo de potência: guarda antes das harmônicas
                fluxo = _fluxo(d)
            if x.startswith("Solve mode=harm"):
                q = list(csv.reader(open(d.text("export monitors tensao").strip())))
                r_ = r_ + q[1:] if r_ else q
    r = r_
    cab = [c.strip() for c in r[0]]
    j = cab.index("V1")
    V = {round(float(x[1])): float(x[j]) * 3 ** .5 for x in r[1:]}
    fas = {round(float(x[1])): [float(x[cab.index(f"V{k}")]) * complex(math.cos(math.radians(float(x[cab.index(f"VAngle{k}")]))), math.sin(math.radians(float(x[cab.index(f"VAngle{k}")])))) for k in (1, 2, 3)] for x in r[1:]}
    return dict(V=V, V1=V[1], fases=fas, fluxo=fluxo, dht=100 * math.sqrt(sum(v * v for h, v in V.items() if h > 1)) / V[1], avisos=aviso, dss=d)


def equipamentos(d) -> List[Dict[str, Any]]:
    """Lista de equipamentos LIDA DO CIRCUITO CARREGADO NO OpenDSS (nome e propriedades do programa), para fsen.motores_desenho.desenhar."""
    q = lambda e, p: str(d.text(f"? {e}.{p}")).strip()
    no = lambda b: b.strip().split(".")[0].upper()
    f = lambda t: ("%.4g" % float(t)).replace(".", ",")
    lista = lambda t: [x.strip() for x in t.strip("[]() ").split(",") if x.strip()]
    eq = [dict(a=no(q("vsource.source", "bus1")), b="", tipo="rede", nome="Vsource.source", calcula=True, calc="",
               dados=[f"basekv={f(q('vsource.source', 'basekv'))} pu={f(q('vsource.source', 'pu'))}", f"R1={f(q('vsource.source', 'R1'))} X1={f(q('vsource.source', 'X1'))} Ω",
                      f"R0={f(q('vsource.source', 'R0'))} X0={f(q('vsource.source', 'X0'))} Ω"])]
    todos = [x.lower() for x in d.circuit.elements_names]
    for e in todos:
        c, n = e.split(".", 1)
        nome = {"transformer": "Transformer.", "line": "Line.", "reactor": "Reactor.", "capacitor": "Capacitor.", "isource": "Isource."}.get(c, c + ".") + n.upper()
        if c == "transformer":
            b, kv, kva, tp, cn = (lista(q(e, p)) for p in ("buses", "kvs", "kvas", "taps", "conns"))
            eq.append(dict(a=no(b[0]), b=no(b[1]), tipo="trafo", nome=nome, calcula=True, calc="", dados=[
                f"kvs=({f(kv[0])}; {f(kv[1])}) kvas={f(kva[0])}", f"conns=({cn[0]}; {cn[1]}) LeadLag={q(e, 'leadlag')}", f"XHL={f(q(e, 'xhl'))} %LoadLoss={f(q(e, '%loadloss'))}", f"taps=({f(tp[0])}; {f(tp[1])})"]))
        elif c == "line":
            lig = n.startswith("ligacao")
            eq.append(dict(a=no(q(e, "bus1")), b=no(q(e, "bus2")), tipo="chave" if lig else "cabo", nome=nome if not lig else "Line (switch=yes)", calcula=True, calc="", dados=(
                ["ligação direta"] if lig else [f"length={f(q(e, 'length'))} km", f"r1={f(q(e, 'r1'))} x1={f(q(e, 'x1'))} Ω/km", f"r0={f(q(e, 'r0'))} x0={f(q(e, 'x0'))} Ω/km"])))
        elif c == "reactor" and not n.endswith("_n"):
            eq.append(dict(a=no(q(e, "bus1")), b=no(q(e, "bus2")), tipo="indutor", nome=nome, calcula=True, calc="", dados=[f"R={f(q(e, 'r'))} Ω  X={f(q(e, 'x'))} Ω"] + ([f"Rp={f(q(e, 'rp'))} Ω"] if float(q(e, "rp") or 0) else [])))
        elif c == "capacitor":
            eq.append(dict(a=no(q(e, "bus1")), b="", tipo="capacitor", nome=nome, calcula=True, calc="", dados=[f"kvar={f(lista(q(e, 'kvar'))[0])} kv={f(q(e, 'kv'))}"] + (["estrela, neutro isolado (1 MΩ)"] if f"reactor.{n}_n" in todos else ["estrela aterrada"])))
        elif c == "isource":
            eq.append(dict(a=no(q(e, "bus1")), b="", tipo="fonte_i", nome=nome, calcula=True, calc="", dados=[
                f"phases={q(e, 'phases')} bus1={q(e, 'bus1').upper()}", f"amps={f(q(e, 'amps'))} angle={f(q(e, 'angle'))}°", f"spectrum={q(e, 'spectrum').upper()}"]))
    return eq
