"""Ponte com a PlataformaPROTECAO – rede, curto e barra do filtro (v1.50.0, REQ-INT-002 e REQ-INT-003).

A PlataformaPROTECAO monta a rede do cliente (unifilares, listas, folhas de ajuste e o estudo PTW anterior) e grava o
`modelo_rede.json`: fonte (Icc, X/R), barras, trafos (kVA, Z, X/R, ligação), cabos (seção, cabos por fase, comprimento) e a
origem de cada valor. Esta ponte:
  * acha um `modelo_rede.json` já gerado na pasta do cliente (estudo já rodado) – senão
  * copia os dados do cliente para a PASTA DE TRABALHO do projeto de filtros e roda SÓ a montagem da rede da PROTECAO num
    processo separado (`fsen/ponte_protecao_worker.py`; sem IA externa, sem PTW, sem aviso de celular) – com o PTW anterior,
    se houver, para completar os dados;
  * calcula a impedância de Thévenin na barra do filtro pela rede inteira (trafos em paralelo e cabos – impedância dos cabos
    pela mesma conta do curto da PROTECAO/PTW), o curto trifásico na barra e a impedância por ordem harmônica;
  * devolve os parâmetros equivalentes para os pedidos da FSEN (Scc da concessionária, trafo, Z até a barra) com a origem.
Nada é gravado na pasta do cliente nem na da PROTECAO. Sem a PROTECAO, a FSEN segue com os dados do relatório/digitados.
"""
from __future__ import annotations

import cmath
import json
import math
import os
import shutil
import subprocess
import sys

LOCAIS = [r"C:\PlataformaPROTECAO\PlataformaEstudos\GeradorProtecao", r"C:\PlataformaEstudos_dev\GeradorProtecao",
          os.path.join(os.environ.get("LOCALAPPDATA", ""), "PlataformaEstudos", "GeradorProtecao")]
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ponte_protecao_worker.py")
PULA_COPIA = (".zip", ".rar", ".7z", ".jpg", ".jpeg", ".png", ".heic", ".mp4", ".mov", ".ddbx", ".ddb", ".dv7", ".dv6", ".px5",
              ".pkl", ".parquet")
PASTAS_FORA = ("FOTOS", "ESTUDOS-PLATAFORMA", "FILTROS_TRABALHO", "__PYCACHE__")


def localizar(cat=None):
    cfg = ((cat or {}).get("integracao") or {})
    for p in [cfg.get("protecao_pasta")] + LOCAIS:
        if p and os.path.isfile(os.path.join(p, "protecao", "estudo_automatico.py")):
            v = ""
            try:
                with open(os.path.join(p, "VERSAO.txt"), encoding="utf-8", errors="ignore") as fh:
                    v = fh.readline().strip()
            except OSError:
                pass
            return dict(pasta=os.path.abspath(p), versao=v, python=cfg.get("protecao_python") or sys.executable)
    return None


def achar(pasta):
    """O que já existe na pasta do cliente: modelos de rede da PROTECAO e estudos PTW (pastas com INPUT.RPT ou SC.RPT)."""
    modelos, ptw = [], []
    for raiz, dirs, arqs in os.walk(pasta):
        dirs[:] = [d for d in dirs if not d.upper().startswith(("FOTOS", "FILTROS_TRABALHO", "__PYCACHE__"))]
        low = {a.lower() for a in arqs}
        if "modelo_rede.json" in low:
            modelos.append(os.path.join(raiz, "modelo_rede.json"))
        if ("input.rpt" in low or "sc.rpt" in low) and any(a.endswith(".prj") for a in low) and "backup" not in raiz.lower():
            ptw.append(raiz)
    modelos.sort(key=lambda a: os.path.getmtime(a), reverse=True)
    ptw.sort(key=lambda a: os.path.getmtime(a), reverse=True)
    return dict(modelos=modelos, ptw=ptw)


def _copiar(src, dst):
    n = 0
    for raiz, dirs, arqs in os.walk(src):
        dirs[:] = [d for d in dirs if not d.upper().startswith(PASTAS_FORA)]
        for a in arqs:
            if a.lower().endswith(PULA_COPIA):
                continue
            o = os.path.join(raiz, a)
            d = os.path.join(dst, os.path.relpath(o, src))
            if os.path.isfile(d) and os.path.getsize(d) == os.path.getsize(o):
                continue
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(o, d)
            n += 1
    return n


def _rodar(q, args, saida, timeout):
    subprocess.run([q["python"], WORKER] + args, cwd=os.path.dirname(saida), timeout=timeout, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                   env=dict(os.environ, PYTHONIOENCODING="utf-8", PLATAFORMA_AVISOS="0"))
    return json.load(open(saida, encoding="utf-8"))


def obter_rede(pasta_cliente, pasta_trabalho, cat=None, timeout=1800, log=print, forcar=False):
    """Modelo da rede (dict da PROTECAO, cabos com z_fsen) – do modelo_rede.json existente ou rodando a montagem."""
    q = localizar(cat)
    if not q:
        return dict(ok=False, erro="PlataformaPROTECAO não encontrada neste computador – seguir com os dados do relatório")
    d = os.path.join(pasta_trabalho, "protecao")
    os.makedirs(d, exist_ok=True)
    ach = achar(pasta_cliente)
    saida = os.path.join(d, "rede_protecao.json")
    if os.path.isfile(saida) and not forcar:
        r = json.load(open(saida, encoding="utf-8"))
    elif ach["modelos"]:
        log(f"   PlataformaPROTECAO: modelo de rede já gerado – {ach['modelos'][0]}")
        r = _rodar(q, ["anotar", q["pasta"], ach["modelos"][0], saida], saida, timeout)
        r["fonte_modelo"] = ach["modelos"][0]
    else:
        ent = os.path.join(d, "entrada_copia")
        log(f"   PlataformaPROTECAO ({q['versao']}): copiando os dados do cliente para a pasta de trabalho e montando a rede"
            + (f" (completa pelo PTW: {ach['ptw'][0]})" if ach["ptw"] else "") + "...")
        _copiar(pasta_cliente, ent)
        ptw = os.path.join(ent, os.path.relpath(ach["ptw"][0], pasta_cliente)) if ach["ptw"] else ""
        r = _rodar(q, ["montar", q["pasta"], ent, saida] + ([ptw] if ptw else []), saida, timeout)
        r["fonte_modelo"] = "montagem da rede da PlataformaPROTECAO" + (f" + PTW {ach['ptw'][0]}" if ach["ptw"] else "")
    r["protecao"] = dict(pasta=q["pasta"], versao=q["versao"])
    r["achados"] = ach
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)
    return r


# ------------------------------------------------------------------ rede em p.u. (Sbase 100 MVA) e Thévenin na barra
SBASE = 100.0   # MVA – a mesma base do curto da PROTECAO


def _ramos(m):
    """Ramos (de, para, Z em p.u. a 60 Hz, R/X separados p/ harmônicas, descrição, origem). Ignora o ramo interno de inversor/
    motor (origem 'VFD') e cabos sem impedância."""
    kv = {b["nome"]: float(b.get("kv") or 0) for b in m.get("barras") or []}
    R = []
    for t in m.get("trafos") or []:
        z = float(t.get("z_pct") or 0) / 100 * SBASE / (float(t.get("kva") or 0) / 1000 or 1e9)
        xr = float(t.get("xr") or 6.0)
        x = z * xr / math.hypot(1, xr)
        r = x / xr
        R.append(dict(de=t["prim"], para=t["sec"], r=r, x=x, tipo="trafo", nome=t.get("nome"), kva=t.get("kva"),
                      z_pct=t.get("z_pct"), xr=xr, origem=t.get("origem")))
    for c in m.get("cabos") or []:
        if "VFD" in str(c.get("origem", "")).upper() or not (c.get("z_fsen") or {}).get("x_ohm"):
            continue
        k = kv.get(c["de"]) or kv.get(c["para"]) or 0.38
        zb = k * k / SBASE
        R.append(dict(de=c["de"], para=c["para"], r=c["z_fsen"]["r_ohm"] / zb, x=c["z_fsen"]["x_ohm"] / zb, tipo="cabo",
                      nome=c.get("nome"), secao_mm2=c.get("secao_mm2"), por_fase=c.get("por_fase"),
                      comprimento_m=c.get("comprimento_m"), origem=c.get("origem")))
    R += _ligar_ilhas(R, kv, (m.get("fonte") or {}).get("barra"))
    return R, kv


def _ligar_ilhas(R, kv, fonte):
    """Disjuntor/chave do PTW que o modelo da PROTECAO não traz como ramo (CASAN: BUS-0008 → BUS-0009 – o CCM ficava sem
    caminho até a fonte). Ilha sem a fonte com UMA barra de entrada (só sai ramo dela) e a rede principal com UMA barra
    terminal da mesma tensão sem saída → ligação sem impedância entre elas, marcada como PREMISSA."""
    viz = {}
    for r in R:
        viz.setdefault(r["de"], set()).add(r["para"])
        viz.setdefault(r["para"], set()).add(r["de"])
    if fonte not in viz:
        return []

    def comp(n0):
        vis, fila = {n0}, [n0]
        while fila:
            for v in viz.get(fila.pop(), ()):
                if v not in vis:
                    vis.add(v)
                    fila.append(v)
        return vis
    principal = comp(fonte)
    entra = {r["para"] for r in R}
    sai = {r["de"] for r in R}
    extra, vistos = [], set(principal)
    for n in sorted(viz):
        if n in vistos:
            continue
        ilha = comp(n)
        vistos |= ilha
        raizes = [b for b in ilha if b in sai and b not in entra and 0 < kv.get(b, 0) < 1]
        folhas = [b for b in principal if b in entra and b not in sai and raizes and abs(kv.get(b, 0) - kv.get(raizes[0], -1)) < 1e-6]
        if len(raizes) == 1 and len(folhas) == 1:
            extra.append(dict(de=folhas[0], para=raizes[0], r=0.0, x=1e-9, tipo="ligacao", nome=f"{folhas[0]} → {raizes[0]}",
                              origem="PREMISSA FSEN: ligação sem impedância (disjuntor/chave do PTW não exportado no modelo da PROTECAO)"))
            principal |= ilha
    return extra


def thevenin(m, barra, h=1):
    """Impedância de Thévenin (p.u., Ω) na barra para a ordem h: X·h, R constante (premissa conservadora para a ressonância –
    R dos trafos cresce com h na prática). Fonte = Icc3/X/R da concessionária no ponto de entrega."""
    import numpy as np
    ramos, kv = _ramos(m)
    f = m.get("fonte") or {}
    if not f.get("icc3_ka") or f.get("barra") not in kv:
        return None
    nos = sorted({n for r in ramos for n in (r["de"], r["para"])} | {f["barra"]})
    if barra not in nos:
        return None
    ix = {n: i for i, n in enumerate(nos)}
    Y = np.zeros((len(nos), len(nos)), dtype=complex)
    for r in ramos:
        z = complex(r["r"], r["x"] * h)
        if abs(z) < 1e-12:
            z = complex(0, 1e-9)
        a, b = ix[r["de"]], ix[r["para"]]
        Y[a, a] += 1 / z
        Y[b, b] += 1 / z
        Y[a, b] -= 1 / z
        Y[b, a] -= 1 / z
    scc = math.sqrt(3) * kv[f["barra"]] * float(f["icc3_ka"])          # MVA
    zf = SBASE / scc
    xr = float(f.get("xr3") or 10.0)
    xf = zf * xr / math.hypot(1, xr)
    Y[ix[f["barra"]], ix[f["barra"]]] += 1 / complex(xf / xr, xf * h)
    try:
        Z = np.linalg.inv(Y)
    except np.linalg.LinAlgError:
        Z = np.linalg.pinv(Y)
    zpu = complex(Z[ix[barra], ix[barra]])
    zb = kv[barra] ** 2 / SBASE
    return dict(z_pu=zpu, z_ohm=zpu * zb, kv=kv[barra], scc_mva=SBASE / abs(zpu) if h == 1 else None,
                icc3_ka=SBASE / abs(zpu) / (math.sqrt(3) * kv[barra]) if h == 1 else None,
                xr=(zpu.imag / zpu.real) if zpu.real else None, scc_fonte_mva=scc)


def caminho(m, barra):
    """Elementos entre a concessionária e a barra (busca em largura no grafo de ramos) – para o memorial e o ATP."""
    ramos, kv = _ramos(m)
    f = (m.get("fonte") or {}).get("barra")
    viz = {}
    for i, r in enumerate(ramos):
        viz.setdefault(r["de"], []).append((r["para"], i))
        viz.setdefault(r["para"], []).append((r["de"], i))
    ant, fila = {f: None}, [f]
    while fila:
        n = fila.pop(0)
        for v, i in viz.get(n, []):
            if v not in ant:
                ant[v] = (n, i)
                fila.append(v)
    if barra not in ant:
        return []
    cam, n = [], barra
    while ant[n]:
        n0, i = ant[n]
        cam.append(ramos[i])
        n = n0
    return cam[::-1]


def barras_bt(m):
    return [b["nome"] for b in m.get("barras") or [] if 0 < float(b.get("kv") or 0) < 1.0]


def equivalente(m, barra):
    """Parâmetros para os pedidos da FSEN: Scc da concessionária, trafo(s) equivalente(s) e a impedância da barra (Thévenin),
    com a parcela dos cabos – a FSEN modela rede + trafo; a diferença para o Thévenin (cabos) vai em 'z_cabos_ohm'."""
    th = thevenin(m, barra)
    if not th:
        return None
    cam = caminho(m, barra)
    trafos = [r for r in _ramos(m)[0] if r["tipo"] == "trafo"]
    sec = {r["para"] for r in trafos}
    # trafos que alimentam a barra (em paralelo pelo mesmo primário)
    no_cam = [r for r in cam if r["tipo"] == "trafo"]
    paral = [t for t in trafos if no_cam and t["de"] == no_cam[0]["de"]] or no_cam
    kva = sum(float(t["kva"] or 0) for t in paral)
    zpct = (sum(1 / complex(t["r"], t["x"]) for t in paral) ** -1) if paral else 0
    z_tr_pct = abs(zpct) * (kva / 1000) / SBASE * 100 if paral else None
    f = m.get("fonte") or {}
    kv_f = {b["nome"]: float(b.get("kv") or 0) for b in m.get("barras") or []}.get(f.get("barra"), 0.0)
    scc_f = math.sqrt(3) * kv_f * float(f.get("icc3_ka") or 0)
    # parte da rede + trafo (o que a FSEN modela) e parte dos cabos (diferença)
    zb = th["kv"] ** 2 / SBASE
    xr_f = float(f.get("xr3") or 10)
    zf = SBASE / scc_f if scc_f else 0
    z_rede_tr = complex(zf / math.hypot(1, xr_f), zf * xr_f / math.hypot(1, xr_f)) + (zpct if paral else 0)
    z_cab = th["z_pu"] - z_rede_tr
    # quantidade só quando são iguais (mesma potência e impedância); diferentes vão na lista trafos_det, um a um
    iguais = len({(round(float(t["kva"] or 0), 1), round(abs(complex(t["r"], t["x"])), 6)) for t in paral}) == 1
    return dict(barra=barra, kv=th["kv"], scc_rede_mva=round(scc_f, 2), xr_rede=xr_f, trafo_kva=kva,
                trafo_qtd=len(paral) if paral and iguais else 1,
                trafos_det=[] if iguais or not paral else [dict(nome=t["nome"], kva=float(t["kva"] or 0), z_pct=float(t["z_pct"] or 0), xr=t.get("xr")) for t in paral],
                trafo_z_pct=round(z_tr_pct, 3) if z_tr_pct else None, trafos=[t["nome"] for t in paral],
                z_th_ohm=th["z_ohm"], scc_barra_mva=round(th["scc_mva"], 2), icc3_barra_ka=round(th["icc3_ka"], 2),
                xr_barra=round(th["xr"], 2) if th["xr"] else None, z_cabos_ohm=z_cab * zb,
                caminho=[dict(tipo=r["tipo"], nome=r["nome"], de=r["de"], para=r["para"], origem=r.get("origem"),
                              **({"kva": r.get("kva"), "z_pct": r.get("z_pct"), "xr": r.get("xr")} if r["tipo"] == "trafo" else
                                 {"secao_mm2": r.get("secao_mm2"), "por_fase": r.get("por_fase"), "comprimento_m": r.get("comprimento_m")}))
                         for r in cam],
                origem=f"PlataformaPROTECAO {m.get('_versao', '')}: modelo da rede (fonte, trafos, cabos) – Thévenin na barra {barra}")


def aplicar(ped, eq, r=None):
    """Preenche o pedido (ativo ou banco) com a rede da PROTECAO. Devolve o que mudou."""
    if not eq:
        return {}
    mud = {}
    for k_ped, v in (("scc_rede_mva", eq["scc_rede_mva"]), ("trafo_kva", eq["trafo_kva"]), ("trafo_qtd", eq.get("trafo_qtd")),
                     ("trafo_z_pct", eq["trafo_z_pct"])):
        if v and hasattr(ped, k_ped):
            mud[k_ped] = (getattr(ped, k_ped), v)
            setattr(ped, k_ped, v)
    if hasattr(ped, "trafos_det"):
        ped.trafos_det = list(eq.get("trafos_det") or [])
    od = dict(getattr(ped, "origem_dados", {}) or {})
    ver = ((r or {}).get("protecao") or {}).get("versao", "")
    org = f"PlataformaPROTECAO {ver} – {(r or {}).get('fonte_modelo', '')}; Thévenin na barra {eq['barra']}"
    for k in ("scc_rede_mva", "trafo_kva", "trafo_qtd", "trafo_z_pct", "rede_protecao"):
        od[k] = org
    ped.origem_dados = od
    if hasattr(ped, "rede_protecao"):
        ped.rede_protecao = {k: (str(v) if isinstance(v, complex) else v) for k, v in eq.items()}
    return mud


def dupla_checagem(ped_valores: dict, eq: dict, th_med_ohm5=None):
    """Rede digitada/relatório × rede da PROTECAO (e, se houver, × impedância na 5ª estimada pela medição)."""
    L = []

    def lin(nome, a, b, un=""):
        if not a or not b:
            return
        d = abs(b - a) / abs(a) * 100
        L.append(dict(grandeza=nome, relatorio=round(a, 4), protecao=round(b, 4), unidade=un, dif_pct=round(d, 1),
                      resultado="OK" if d <= 3 else "ATENÇÃO" if d <= 10 else "DIVERGE"))
    lin("Scc da concessionária", ped_valores.get("scc_rede_mva"), eq.get("scc_rede_mva"), "MVA")
    lin("Potência dos trafos", ped_valores.get("trafo_kva"), eq.get("trafo_kva"), "kVA")
    lin("Impedância dos trafos", ped_valores.get("trafo_z_pct"), eq.get("trafo_z_pct"), "%")
    if th_med_ohm5:
        lin("|Z| na 5ª na barra (medição × rede)", th_med_ohm5, abs(complex(eq["z_th_ohm"].real, eq["z_th_ohm"].imag * 5)), "Ω")
    return L
