"""Importa a rede de um INPUT.RPT do SKM PTW para um caso de estudo de rede (v1.62.0).

O formato do relatório é o mesmo que a Plataforma de Proteção lê (protecao/ptw_input.py); aqui fica só o necessário ao estudo
harmônico: cabos, transformadores, concessionária, inversores e motores. A rede é reduzida ao equivalente de Thévenin a 60 Hz
na barra escolhida e separada nos parâmetros da RedeHF (fsen/atp_ativo.py): transformadores em paralelo, rede a montante
e o restante (cabos) em série. O PTW é a fonte dos dados; o que ele não traz (indutor CC, capacitâncias) continua PREMISSA.
"""
from __future__ import annotations

import math
import re

import numpy as np

_N = r"-?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?"


def ler(caminho):
    txt = open(caminho, encoding="latin-1", errors="replace").read()
    L = txt.splitlines()
    m = re.search(r"([A-Z][a-z]{2} \d{2}, \d{4})", txt)
    out = dict(data=m.group(1) if m else "", cabos=[], trafos=[], fontes=[], vfds=[], motores=[], cargas=[])
    sec = None
    for i, ln in enumerate(L):
        if "FEEDER  INPUT  DATA" in ln:
            sec = "cabo"
        elif "TRANSFORMER  INPUT  DATA" in ln:
            sec = "trafo"
        elif "GENERATION  CONTRIBUTION  DATA" in ln or re.search(r"^\s+GENERATION\s+DATA\s*$", ln):
            sec = "fonte"
        elif "VFD  INPUT  DATA" in ln:
            sec = "vfd"
        elif "MOTOR  LOAD  DATA" in ln:
            sec = "motor"
        elif "MOTOR  CONTRIBUTION  DATA" in ln or "ENERGY  AUDIT  LOADS" in ln or "T R A N S M I S S I O N" in ln or "EQUIVALENT  PI  DATA" in ln:
            sec = None
        if sec == "cabo":
            mm = re.match(r"^ (.{14})(.{16})(.{16})\s*(\d+)\s+(\d+)\s+(" + _N + r") METER\s+(.*?)\s*(Copper|Aluminum)", ln)
            if mm and i + 2 < len(L):
                z = re.search(r"Impedance:\s*(" + _N + r") \+ J\s*(" + _N + r")\s+Ohms/1000 m", L[i + 2])
                if z:
                    out["cabos"].append(dict(nome=mm.group(1).strip(), de=mm.group(2).strip(), para=mm.group(3).strip(), qtd=int(mm.group(4)),
                                             v=float(mm.group(5)), m=float(mm.group(6)), secao=mm.group(7).strip(), material=mm.group(8),
                                             r_ohm_km=float(z.group(1)), x_ohm_km=float(z.group(2))))
        elif sec == "trafo":
            mm = re.match(r"^ (.{15})(.{15})(\S+)\s+(" + _N + r")\s+(.{15})(\S+)\s+(" + _N + r")\s+(" + _N + r")\s+(" + _N + r")", ln)
            if mm and i + 1 < len(L):
                pz = re.search(r"Z%:\s*(" + _N + r") \+ J\s*(" + _N + r")", L[i + 1])
                tp = next((float(t.group(1)) for k in range(i + 2, min(i + 5, len(L)))
                           for t in [re.search(r"Taps\s+Pri\.\s*(" + _N + r")\s*%", L[k])] if t), None)
                if pz:
                    out["trafos"].append(dict(nome=mm.group(1).strip(), prim=mm.group(2).strip(), con_p=mm.group(3), v_p=float(mm.group(4)),
                                              sec=mm.group(5).strip(), con_s=mm.group(6), v_s=float(mm.group(7)), kva=float(mm.group(9)),
                                              r_pct=float(pz.group(1)), x_pct=float(pz.group(2)), tap_pri=tp))
        elif sec == "fonte":
            b = re.match(r"^ (\S.{13})\s+(.+?)\s+1 pu", ln) or re.match(r"^ (\S.{13})\s(.{15})\s*(\d+\.?\d*)\s+(" + _N + r")\s*$", ln)
            if b:
                out["fontes"].append(dict(barra=b.group(1).strip(), nome=b.group(2).strip()))
            c3 = re.search(r"Three Phase\s+Contribution:\s*(" + _N + r") AMPS\s+(?:X/R\s*:\s*)?(" + _N + r")", ln)
            if c3 and out["fontes"]:
                out["fontes"][-1].update(i3=float(c3.group(1)), xr=float(c3.group(2)))
        elif sec == "vfd":
            mm = re.match(r"^ (\S.{13})(.{15})(.{15})\s*(\d+)\s+(" + _N + r")", ln)
            if mm and mm.group(1).strip() not in ("NAME", "VFD"):
                out["vfds"].append(dict(nome=mm.group(1).strip(), de=mm.group(2).strip(), para=mm.group(3).strip(), v=float(mm.group(4))))
        elif sec == "motor":
            mm = re.match(r"^ (\S.{16})\s+(.{14})\s*(" + _N + r")\s+(" + _N + r")\*?\s+(\d+)\s+(HP|KW)\s+\S+\s+(" + _N + r")\s+(" + _N + r")", ln)
            if mm:
                out["motores"].append(dict(barra=mm.group(1).strip(), nome=mm.group(2).strip(), v=float(mm.group(3)), pot=float(mm.group(4)),
                                           n=int(mm.group(5)), unidade=mm.group(6), rend=float(mm.group(7)), fp=float(mm.group(8))))
    return out


def barras_bt(inp, vmax=1000.0):
    """Barras de baixa tensão candidatas a ponto do estudo (extremos de cabos e secundários de trafo até vmax)."""
    b = []
    for c in inp["cabos"]:
        if c["v"] <= vmax:
            b += [c["de"], c["para"]]
    b += [t["sec"] for t in inp["trafos"] if t["v_s"] <= vmax]
    return sorted(set(b))


def _grau(inp):
    g = {}
    for c in inp["cabos"]:
        for k in (c["de"], c["para"]):
            g[k] = g.get(k, 0) + 1
    for t in inp["trafos"]:
        for k in (t["prim"], t["sec"]):
            g[k] = g.get(k, 0) + 1
    return g


def ligacoes_presumidas(inp, barra):
    """O INPUT.RPT não lista disjuntores e chaves: barras ligadas só por um deles aparecem soltas. Devolve os pares de barras
    de BT com um único ramo (fora a barra do estudo, as fontes e as cargas) – se forem exatamente duas, a ligação é única."""
    g = _grau(inp)
    fora = {barra} | {f["barra"] for f in inp["fontes"]} | {v["para"] for v in inp["vfds"]} | {m["barra"] for m in inp["motores"]}
    soltas = sorted(k for k, n in g.items() if n == 1 and k not in fora)
    return [tuple(soltas)] if len(soltas) == 2 else [], soltas


def thevenin_60hz(inp, barra, ligacoes=(), f1=60.0):
    """Impedância de Thévenin (Ω, complexa, referida à tensão da barra) vista da barra, com a concessionária como fonte ideal
    atrás da própria impedância. Análise nodal; ligacoes = pares de barras unidos por dispositivo sem impedância."""
    vb = next((c["v"] for c in inp["cabos"] if barra in (c["de"], c["para"])), None) or \
        next((t["v_s"] for t in inp["trafos"] if t["sec"] == barra), None)
    if not vb:
        raise ValueError(f"barra '{barra}' não encontrada no INPUT.RPT")
    ramos = []
    for c in inp["cabos"]:
        z = complex(c["r_ohm_km"], c["x_ohm_km"]) * c["m"] / 1000 / c["qtd"] * (vb / c["v"]) ** 2
        ramos.append((c["de"], c["para"], z if abs(z) > 1e-9 else 1e-9))
    for t in inp["trafos"]:
        ramos.append((t["prim"], t["sec"], complex(t["r_pct"], t["x_pct"]) / 100 * vb ** 2 / (t["kva"] * 1e3)))
    for a, b in ligacoes:
        ramos.append((a, b, 1e-9))
    zf = {}
    for f in inp["fontes"]:
        vf = next((c["v"] for c in inp["cabos"] if f["barra"] in (c["de"], c["para"])), None) or \
            next((t["v_p"] for t in inp["trafos"] if t["prim"] == f["barra"]), vb)
        zm = vf / (math.sqrt(3) * f["i3"]) * (vb / vf) ** 2
        x = zm * f["xr"] / math.sqrt(1 + f["xr"] ** 2)
        zf[f["barra"]] = complex(x / f["xr"], x)
        f["kv"] = vf / 1000
    nos = sorted({k for a, b, _ in ramos for k in (a, b)})
    ix = {k: i for i, k in enumerate(nos)}
    Y = np.zeros((len(nos), len(nos)), complex)
    for a, b, z in ramos:
        y = 1 / z
        Y[ix[a], ix[a]] += y
        Y[ix[b], ix[b]] += y
        Y[ix[a], ix[b]] -= y
        Y[ix[b], ix[a]] -= y
    for k, z in zf.items():
        if k in ix:
            Y[ix[k], ix[k]] += 1 / z
    # só a parte ligada à barra (o resto do relatório pode ter ilhas)
    viz = {barra}
    mud = True
    while mud:
        mud = False
        for a, b, _ in ramos:
            if (a in viz) != (b in viz):
                viz |= {a, b}
                mud = True
    if not any(k in viz for k in zf):
        raise ValueError(f"a barra '{barra}' não está ligada à concessionária no INPUT.RPT (falta uma ligação por disjuntor/chave)")
    sel = [ix[k] for k in nos if k in viz]
    Yr = Y[np.ix_(sel, sel)]
    e = np.zeros(len(sel), complex)
    e[sel.index(ix[barra])] = 1
    return complex(np.linalg.solve(Yr, e)[sel.index(ix[barra])]), vb, viz, zf


def importar(caminho, barra=None, ligacoes=None, f1=60.0):
    """Lê o INPUT.RPT e devolve dict(rede, cargas, calibracao_atp, fontes_campos, avisos, barras, barra) para o caso."""
    inp = ler(caminho)
    barras = barras_bt(inp)
    if not barra:                                       # a barra de BT que alimenta mais inversores; senão a primeira
        cont = {}
        for v in inp["vfds"]:
            cont[v["de"]] = cont.get(v["de"], 0) + 1
        barra = max(cont, key=cont.get) if cont else (barras[0] if barras else None)
    avisos = []
    if ligacoes is None:
        ligacoes, soltas = ligacoes_presumidas(inp, barra)
        if ligacoes:
            avisos.append(f"Ligação presumida entre {ligacoes[0][0]} e {ligacoes[0][1]} (disjuntor ou chave que o INPUT.RPT não lista) – confirmar no unifilar.")
        elif len(soltas) > 2:
            avisos.append(f"Barras soltas no relatório: {', '.join(soltas)} – informe as ligações por disjuntor/chave.")
    zth, vb, viz, zf = thevenin_60hz(inp, barra, ligacoes, f1)
    w = 2 * math.pi * f1
    trs = [t for t in inp["trafos"] if t["sec"] in viz and t["v_s"] == vb]
    if not trs:
        raise ValueError("nenhum transformador com secundário na tensão da barra")
    S = sum(t["kva"] for t in trs) * 1e3
    ytr = sum(1 / (complex(t["r_pct"], t["x_pct"]) / 100 * vb ** 2 / (t["kva"] * 1e3)) for t in trs)
    ztr = 1 / ytr
    ztr_pu = ztr * S / vb ** 2 * 100
    fonte = next(f for f in inp["fontes"] if f["barra"] in viz)
    zq = zf[fonte["barra"]]
    serie = zth - ztr - zq
    if serie.real < 0 or serie.imag < 0:
        avisos.append("O restante em série (Thévenin − trafos − rede) saiu negativo: a rede não é radial simples; conferir.")
    vfd = [v for v in inp["vfds"] if v["de"] == barra]
    mot = [m for m in inp["motores"] if m["barra"] in {v["para"] for v in vfd}]
    origem = f"PTW INPUT.RPT de {inp['data']}"
    rede = dict(V=vb, f1=f1, concessionaria=dict(nome=fonte["nome"], kV=round(fonte["kv"], 2), I3_A=fonte["i3"], xr=fonte["xr"]),
                trafos=dict(n=len(trs), kva=trs[0]["kva"], z_pct=[trs[0]["r_pct"], trs[0]["x_pct"]], tap_pct=trs[0]["tap_pri"],
                            ligacao=f"{trs[0]['con_p']}/{trs[0]['con_s']}".title()),
                cabos_bt=[dict(de=c["de"], para=c["para"], n_par=c["qtd"], mm2=c["secao"], m=c["m"]) for c in inp["cabos"]
                          if c["v"] == vb and c["de"] in viz and c["m"] >= 1])
    cal = dict(S_tr=S, z_pct=round(abs(ztr_pu), 2), xr_tr=round(ztr_pu.imag / ztr_pu.real, 2),
               scc_mva=round(math.sqrt(3) * fonte["kv"] * fonte["i3"] / 1000, 1), xr_rede=fonte["xr"],
               serie_R=round(max(serie.real, 0.0), 6), serie_L=round(max(serie.imag, 0.0) / w, 8))
    # v1.62.0: cada transformador com os cabos próprios (sem equivalente). Caminho de cada secundário até a barra pelos cabos;
    # o trecho comum a todos é o tronco (serie_R/serie_L); o que vem antes é o ramo de cada trafo.
    viz_c = {}
    for cb in inp["cabos"]:
        if cb["v"] == vb:
            z = complex(cb["r_ohm_km"], cb["x_ohm_km"]) * cb["m"] / 1000 / cb["qtd"]
            viz_c.setdefault(cb["de"], []).append((cb["para"], z))
            viz_c.setdefault(cb["para"], []).append((cb["de"], z))
    for a_, b_ in ligacoes or []:
        viz_c.setdefault(a_, []).append((b_, 0j))
        viz_c.setdefault(b_, []).append((a_, 0j))

    def _caminho(origem):
        fila, ant = [origem], {origem: None}
        while fila:
            n = fila.pop(0)
            if n == barra:
                break
            for m_, z in viz_c.get(n, []):
                if m_ not in ant:
                    ant[m_] = (n, z)
                    fila.append(m_)
        if barra not in ant:
            return None
        cam, n = [], barra
        while ant[n] is not None:
            cam.append((n, ant[n][1]))
            n = ant[n][0]
        return [(origem, 0j)] + cam[::-1]

    cams = [_caminho(t["sec"]) for t in trs]
    if all(cams):
        comuns = set.intersection(*[{n for n, _z in cm} for cm in cams])
        juncao = next(n for n, _z in cams[0] if n in comuns)
        lista, z_tronco = [], 0j
        for t, cm in zip(trs, cams):
            zr, depois = 0j, False
            zt_ = 0j
            for n, z in cm[1:]:
                if depois:
                    zt_ += z
                else:
                    zr += z
                if n == juncao:
                    depois = True
            z_tronco = zt_
            lista.append(dict(nome=t["nome"], kva=t["kva"], r_pct=t["r_pct"], x_pct=t["x_pct"],
                              cabo_R=round(zr.real, 6), cabo_L=round(zr.imag / w, 8)))
        cal["trafos"] = lista
        cal["serie_R"], cal["serie_L"] = round(z_tronco.real, 6), round(z_tronco.imag / w, 8)
        zchk = 1 / sum(1 / (complex(x["r_pct"], x["x_pct"]) / 100 * vb ** 2 / (x["kva"] * 1e3) + complex(x["cabo_R"], x["cabo_L"] * w))
                       for x in lista) + z_tronco + zq
        if abs(zchk - zth) > 0.02 * abs(zth):
            avisos.append("A soma dos ramos por transformador não fecha com o Thévenin nodal (rede em malha): conferir os ramos.")
    else:
        avisos.append("Não foi possível separar os cabos de cada transformador: o modelo ficou com o equivalente (conferir).")
    out = dict(rede=rede, calibracao_atp=cal, avisos=avisos, barras=barras, barra=barra, data=inp["data"],
               zth_mohm=[round(zth.real * 1e3, 3), round(zth.imag * 1e3, 3)])
    fontes = {f"rede.{k}": origem for k in ("V", "concessionaria", "trafos", "cabos_bt")}
    fontes.update({f"calibracao_atp.{k}": origem + " (redução de Thévenin a 60 Hz na barra " + barra + ")" for k in cal})
    if vfd:
        inv = dict(n=len(vfd), retificador="diodo_6p")
        fontes["cargas.inversores.n"] = origem
        if mot and len({(m["pot"], m["unidade"]) for m in mot}) == 1:
            m0 = mot[0]
            kw = m0["pot"] * (0.7457 if m0["unidade"] == "HP" else 1.0)
            inv.update(cv=round(kw / 0.7355), P_kw_cada=round(kw / m0["rend"], 1))
            fontes["cargas.inversores.cv"] = origem + f" (motor {m0['pot']:g} {m0['unidade']})"
            fontes["cargas.inversores.P_kw_cada"] = origem + f" (potência de placa do motor / rendimento {m0['rend']:g}) – trocar pela potência medida"
        else:
            avisos.append("Motores dos inversores diferentes ou ausentes no relatório: informe cv e P_kw_cada.")
        out["cargas"] = dict(inversores=inv)
        avisos.append("Tipo de retificador (diodo 6 pulsos) e indutor CC não constam no PTW: PREMISSA até confirmar o modelo do inversor.")
    out["fontes_campos"] = fontes
    return out


def aplicar_ao_caso(caso, imp):
    """Cópia do caso com a rede, as cargas e os parâmetros do trafo/rede/cabos vindos do PTW (o resto do caso fica como está)."""
    import copy
    c = copy.deepcopy(caso)
    c["rede"] = imp["rede"]
    if imp.get("cargas"):
        c.setdefault("cargas", {}).setdefault("inversores", {}).update(imp["cargas"]["inversores"])
    c.setdefault("calibracao_atp", {}).update(imp["calibracao_atp"])
    c["calibracao_atp"].pop("fase_tr", None)             # assimetria por fase era do caso de origem
    c.setdefault("fontes_campos", {}).update(imp["fontes_campos"])
    c.setdefault("fontes", {})["ptw"] = f"INPUT.RPT de {imp['data']}, barra {imp['barra']}"
    return c
