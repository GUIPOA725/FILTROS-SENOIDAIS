"""Ponte com a PlataformaQEE – medição direto dos arquivos dos analisadores (v1.50.0, REQ-INT-001 e REQ-INT-003).

A PlataformaQEE é o padrão da Electric para os relatórios de medição. Esta ponte usa os LEITORES dela sem alterar, copiar ou
importar o código dela dentro da FSEN:
  * localiza a QEE instalada (catálogo → plataforma.json da PlataformaPROTECAO → locais padrão);
  * roda `fsen/ponte_qee_worker.py` num processo separado, que importa os leitores da QEE e grava um resumo em JSON na PASTA
    DE TRABALHO do projeto de filtros (nunca na pasta do cliente nem na da QEE; o cache da QEE fica desligado);
  * devolve a medição padronizada (P, Q, FP, I, THD, espectro de corrente em A e de tensão em %, condições de carga);
  * faz a DUPLA CHECAGEM com os números lidos do PDF do relatório – o PDF continua sendo a entrada principal (documento
    assinado); divergência vira ATENÇÃO com os dois valores, e o engenheiro decide;
  * registra a versão da QEE, o arquivo (tamanho e data) e o leitor que produziu cada número.
Sem a QEE instalada, ou se ela falhar, a FSEN segue com o PDF e a entrada manual – nada trava.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

EXT_ANALISADOR = (".ddbx", ".ddb", ".px5", ".dv7", ".dv6", ".dat", ".emb", ".blb")
PREFERENCIA = {".ddbx": 0, ".ddb": 1, ".px5": 2, ".dv7": 3, ".dv6": 4, ".dat": 5, ".emb": 6, ".blb": 7}
LOCAIS_QEE = [r"C:\PlataformaQEE", r"C:\PlataformaPROTECAO\PlataformaEstudos\GeradorQEE_3.11",
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "PlataformaQEE")]
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ponte_qee_worker.py")
TOL_OK, TOL_ATENCAO = 3.0, 10.0                      # % de diferença PDF × arquivo bruto


def _eh_qee(p):
    return bool(p) and os.path.isfile(os.path.join(p, "qee", "leitura.py"))


def localizar(cat=None):
    """Pasta, versão e Python da PlataformaQEE instalada, ou None."""
    cfg = ((cat or {}).get("integracao") or {})
    cands = [cfg.get("qee_pasta")]
    try:
        pj = r"C:\PlataformaPROTECAO\PlataformaEstudos\plataforma.json"
        if os.path.isfile(pj):
            cands.append(json.load(open(pj, encoding="utf-8")).get("pasta_qee"))
    except Exception:
        pass
    for p in cands + LOCAIS_QEE:
        if _eh_qee(p):
            versao = ""
            try:
                with open(os.path.join(p, "VERSAO.txt"), encoding="utf-8", errors="ignore") as fh:
                    versao = next((ln.strip() for ln in fh if ln.strip().lower().startswith("vers")), "")
            except OSError:
                pass
            return dict(pasta=os.path.abspath(p), versao=versao, python=cfg.get("qee_python") or sys.executable)
    return None


def achar_medicoes(pasta, prof_max=5):
    """Arquivos de analisador na pasta do cliente. Do mesmo registro (mesmo nome antes da extensão, sem o sufixo _harm), fica o
    formato mais completo: .ddbx/.ddb do analisador antes do .dv7 do Dran-View."""
    achados = {}
    base = os.path.abspath(pasta)
    for raiz, dirs, arqs in os.walk(base):
        if raiz[len(base):].count(os.sep) >= prof_max:
            dirs[:] = []
        dirs[:] = [d for d in dirs if not d.startswith((".", "__")) and d.upper() not in ("FILTROS_TRABALHO",)]
        ptw = any(a.lower().endswith((".prj", ".ptd", ".drw")) for a in arqs) or "eventlog" in raiz.lower()
        for a in arqs:
            ext = os.path.splitext(a)[1].lower()
            if ext == ".dat" and (ptw or a.upper() in ("OBJECTS.DAT", "CUSTOMLABEL.DAT")):   # .dat do PTW, não do RMS MARH
                continue
            if ext in EXT_ANALISADOR:
                chave = os.path.join(raiz, os.path.splitext(a)[0].lower().replace("_harm", ""))
                c = os.path.join(raiz, a)
                if chave not in achados or PREFERENCIA[ext] < PREFERENCIA[os.path.splitext(achados[chave])[1].lower()]:
                    achados[chave] = c
    return sorted(achados.values())


def ler(arquivo, pasta_trabalho, cat=None, timeout=1200, log=print):
    """Resumo da medição (dict) lido pela QEE em processo separado; guardado em pasta_trabalho/qee/ (reaproveitado se o
    arquivo do analisador não mudou). Em erro devolve {ok: False, erro: ...}."""
    q = localizar(cat)
    if not q:
        return dict(ok=False, erro="PlataformaQEE não encontrada neste computador – seguir com o PDF do relatório")
    st = os.stat(arquivo)
    h = hashlib.sha1(f"{os.path.abspath(arquivo)}|{st.st_size}|{int(st.st_mtime)}|{q['versao']}".encode("utf-8")).hexdigest()[:12]
    d = os.path.join(pasta_trabalho, "qee")
    os.makedirs(d, exist_ok=True)
    saida = os.path.join(d, f"{os.path.splitext(os.path.basename(arquivo))[0][:50]}_{h}.json")
    if not os.path.isfile(saida):
        log(f"   PlataformaQEE ({q['versao'] or q['pasta']}): lendo {os.path.basename(arquivo)}...")
        try:
            subprocess.run([q["python"], WORKER, q["pasta"], arquivo, saida], cwd=d, timeout=timeout, capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        except Exception as ex:
            return dict(ok=False, erro=f"QEE não rodou: {type(ex).__name__}: {ex}", arquivo=arquivo)
    try:
        r = json.load(open(saida, encoding="utf-8"))
    except Exception as ex:
        return dict(ok=False, erro=f"resumo da QEE ilegível: {ex}", arquivo=arquivo)
    r["qee"] = dict(pasta=q["pasta"], versao=q["versao"])
    r["resumo_json"] = saida
    if r.get("ok"):
        r["condicoes"] = condicoes_validas(r)
    return r


def condicoes_validas(r):
    """Condições de carga com carga de verdade (P ≥ 5 % da maior) – o trecho com o analisador ligado e a carga parada
    (ex. inversor de 300 cv desligado: THDv 138 % de ruído) fica fora."""
    cs = r.get("condicoes") or []
    pmax = max([abs((c.get("P") or {}).get("media") or 0) for c in cs] or [0])
    return [dict(c, rotulo=f"{c['n']}: {((c.get('P') or {}).get('media') or 0):.0f} kW ({c['inicio'][11:16]}–{c['fim'][11:16]})")
            for c in cs if pmax and abs((c.get("P") or {}).get("media") or 0) >= 0.05 * pmax]


def condicao(r, qual="pior"):
    """'pior' = maior potência; 'geral' = a medição inteira (mesma base do relatório em PDF – P95 de todo o período,
    usada na dupla checagem); ou o número da condição."""
    if qual == "geral":
        return dict(n=0, rotulo="medição inteira", inicio=r.get("inicio"), fim=r.get("fim"), harm_i=r.get("harm_i"),
                    harm_v_pct=r.get("harm_v_pct"), **(r.get("estatisticas") or {}))
    cs = r.get("condicoes") or []
    if not cs:
        return None
    if qual == "pior":
        return max(cs, key=lambda c: (c.get("P") or {}).get("p95") or 0)
    return next((c for c in cs if c["n"] == int(qual)), cs[-1])


def _v(c, k, campo="p95"):
    return ((c or {}).get(k) or {}).get(campo)


def medicao_padrao(r, c):
    """Grandezas no formato dos pedidos da FSEN, com a origem de cada uma."""
    I = [_v(c, k) for k in ("IA", "IB", "IC")]
    V = [x for x in (_v(c, k, "media") for k in ("VAB", "VBC", "VCA")) if x]
    thdi = max([x for x in (_v(c, k) for k in ("THDiA", "THDiB", "THDiC")) if x is not None] or [0])
    thdv = max([x for x in (_v(c, k) for k in ("THDvA", "THDvB", "THDvC")) if x is not None] or [0])
    hi = {int(h): v["p95"] for h, v in (c.get("harm_i") or {}).items() if v.get("p95") is not None and int(h) <= 50}
    hv = {int(h): v["p95"] for h, v in (c.get("harm_v_pct") or {}).items() if v.get("p95") is not None and int(h) <= 50}
    org = (f"arquivo do analisador {os.path.basename(r.get('arquivo', ''))} lido pela PlataformaQEE {(r.get('qee') or {}).get('versao', '')} "
           f"({r.get('leitor')}), condição {c.get('rotulo') or c.get('n')}, P95 dos registros")
    return dict(p_kw=_v(c, "P"), q_kvar=_v(c, "Q"), dpf=_v(c, "DPF", "media"), fp_real=_v(c, "PF", "media"),
                v_linha_v=sum(V) / len(V) if V else None, i_fases_a=I, thdi_pct=thdi, thdv_pct=thdv, harm_a=hi, harm_v_pct=hv,
                origem=org)


def aplicar_ativo(ped, r, qual="pior"):
    """Preenche o pedido do filtro ativo com a medição bruta (o engenheiro confere na tela). Devolve a medição usada."""
    c = condicao(r, qual)
    if not c:
        return None
    m = medicao_padrao(r, c)
    ped.p_kw = round(m["p_kw"] or ped.p_kw, 1)
    ped.fp_atual = round(m["dpf"] or ped.fp_atual, 4)
    ped.harm_a = {h: round(v, 2) for h, v in m["harm_a"].items()} or ped.harm_a
    ped.harm_v_pct = {h: round(v, 3) for h, v in m["harm_v_pct"].items()}
    ped.med_v_linha_v = round(m["v_linha_v"] or 0, 1)
    ped.med_i_fases_a = [round(x or 0) for x in m["i_fases_a"]]
    ped.med_fp_real = round(m["fp_real"] or 0, 4)
    ped.med_thdi_pct = round(m["thdi_pct"], 2)
    ped.med_thdv_pct = round(m["thdv_pct"], 2)
    od = dict(ped.origem_dados or {})
    for k in ("p_kw", "fp_atual", "harm_a", "harm_v_pct", "medicao"):
        od[k] = m["origem"]
    ped.origem_dados = od
    return m


def aplicar_banco(ped, r, qual="pior"):
    """Banco/sintonizado: espectro de corrente da carga (A) e distorção de tensão na barra (%) da medição bruta."""
    c = condicao(r, qual)
    if not c:
        return None
    m = medicao_padrao(r, c)
    ped.harm_carga_a = {h: round(v, 2) for h, v in m["harm_a"].items() if h >= 2}
    if m["harm_v_pct"]:
        ped.harm_tensao_pct = {h: round(v, 3) for h, v in m["harm_v_pct"].items() if v >= 0.05}
    od = dict(ped.origem_dados or {})
    od["harm_carga_a"] = od["harm_tensao_pct"] = m["origem"]
    ped.origem_dados = od
    return m


def dupla_checagem(pdf: dict, m: dict):
    """Linhas (grandeza, PDF, arquivo bruto, diferença %, resultado). pdf: {p_kw, q_kvar, dpf, thdi_pct, thdv_pct, i_fases_a,
    harm_a: {h: A}} – o que foi lido do relatório; m: medicao_padrao()."""
    L = []

    def lin(nome, a, b, un=""):
        if a in (None, 0, 0.0) or b is None:
            return
        d = abs(b - a) / abs(a) * 100
        L.append(dict(grandeza=nome, pdf=round(a, 3), bruto=round(b, 3), unidade=un, dif_pct=round(d, 1),
                      resultado="OK" if d <= TOL_OK else "ATENÇÃO" if d <= TOL_ATENCAO else "DIVERGE"))
    lin("Potência ativa P95", pdf.get("p_kw"), m.get("p_kw"), "kW")
    lin("Potência reativa P95", pdf.get("q_kvar"), m.get("q_kvar"), "kvar")
    lin("Fator de deslocamento", pdf.get("dpf"), m.get("dpf"))
    lin("THDi (maior fase)", pdf.get("thdi_pct"), m.get("thdi_pct"), "%")
    lin("THDv (maior fase)", pdf.get("thdv_pct"), m.get("thdv_pct"), "%")
    for i, f in enumerate("ABC"):
        a = (pdf.get("i_fases_a") or [None] * 3)[i] if len(pdf.get("i_fases_a") or []) > i else None
        lin(f"Corrente fase {f}", a, (m.get("i_fases_a") or [None] * 3)[i], "A")
    for h, a in sorted((pdf.get("harm_a") or {}).items()):
        if int(h) in (3, 5, 7, 11, 13, 17, 19, 23, 25):
            lin(f"Corrente harmônica h{int(h)}", a, (m.get("harm_a") or {}).get(int(h)), "A")
    return L


# ------------------------------------------------------------------ formas de onda MEDIDAS (v1.50.0 – "forma de onda muito importante")
def formas_onda(r, qual="pior"):
    """Captura de forma de onda do analisador na condição pedida (3 ciclos de V e I por fase, ms): a referência para conferir
    as formas de onda que o ATP simula para cada solução (sem filtro = medida; com filtro = ATP)."""
    o = r.get("ondas") or {}
    caps = o.get("capturas") or []
    if not caps:
        return None
    c = condicao(r, qual) if qual != "geral" else None
    n = (c or {}).get("n")
    return next((x for x in caps if x.get("condicao") == n), caps[-1])


def grafico_ondas(cap, arq_png, titulo="Forma de onda medida", sim=None):
    """PNG: tensões (em cima) e correntes (embaixo) medidas; sim = {'ms': [...], 'AI': [...], ...} sobrepõe a do ATP (tracejada)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True)
    cores = {"A": "#1f5fa8", "B": "#c0392b", "C": "#2e7d32"}
    for f in "ABC":
        if cap.get(f + "V"):
            ax[0].plot(cap["ms"], cap[f + "V"], color=cores[f], lw=1.1, label=f"V{f} medida")
        if cap.get(f + "I"):
            ax[1].plot(cap["ms"], cap[f + "I"], color=cores[f], lw=1.1, label=f"I{f} medida")
        if sim:
            for k, a in ((f + "V", 0), (f + "I", 1)):
                if sim.get(k):
                    ax[a].plot(sim["ms"], sim[k], color=cores[f], lw=1.0, ls="--", label=f"{k[1]}{f} ATP")
    ax[0].set_ylabel("Tensão fase-neutro (V)")
    ax[1].set_ylabel("Corrente (A)")
    ax[1].set_xlabel("Tempo (ms)")
    for a in ax:
        a.grid(alpha=0.3)
        a.legend(fontsize=7, ncol=6, loc="upper right")
    ax[0].set_title(f"{titulo} – {cap.get('instante', '')[:19].replace('T', ' ')}", fontsize=10)
    fig.tight_layout()
    fig.savefig(arq_png, dpi=130)
    plt.close(fig)
    return arq_png


def z_harm_medida(r, h=5, v_fase_v=None):
    """Impedância harmônica da rede vista do ponto de medição, pela VARIAÇÃO entre duas condições de carga:
    |Z_h| ≈ ΔV_h / ΔI_h (IEEE 519-2022 §  –  método da variação de carga; ver também IEC 61000-3-6 anexo sobre a
    impedância harmônica da rede). Magnitudes (sem ângulo): ESTIMATIVA para conferir o modelo da rede – não substitui ele.
    Devolve também a tensão harmônica de fundo (rede sem a carga) pela reta V_h = V_fundo + |Z_h|·I_h."""
    cs = r.get("condicoes") or []
    if len(cs) < 2:
        return None
    a, b = sorted(cs, key=lambda c: (c.get("P") or {}).get("media") or 0)[0], max(cs, key=lambda c: (c.get("P") or {}).get("media") or 0)
    vf = v_fase_v or ((_v(b, "VAB", "media") or 380.0) / 3 ** 0.5)
    ia, ib = ((a.get("harm_i") or {}).get(str(h)) or {}).get("p95"), ((b.get("harm_i") or {}).get(str(h)) or {}).get("p95")
    va, vb = ((a.get("harm_v_pct") or {}).get(str(h)) or {}).get("p95"), ((b.get("harm_v_pct") or {}).get(str(h)) or {}).get("p95")
    if None in (ia, ib, va, vb) or abs(ib - ia) < 0.05 * max(ib, ia, 1e-9):
        return None
    z = (vb - va) / 100 * vf / (ib - ia)
    fundo = vb - z * ib / vf * 100
    return dict(h=h, z_ohm=z, v_fundo_pct=fundo, condicoes=(a.get("rotulo") or a["n"], b.get("rotulo") or b["n"]),
                i_a=(ia, ib), v_pct=(va, vb),
                origem="ESTIMATIVA pela variação entre duas condições de carga da medição (magnitudes, sem ângulo)")


def entalhes(cap, f1=60.0, tensao_v=380.0):
    """Entalhes de comutação (notching) na tensão medida: profundidade (% do pico da fundamental) e área (V·µs) de cada
    entalhe, pelo desvio da tensão em relação à fundamental ajustada (mínimos quadrados) – fase-neutro → convertidas para
    fase-fase pelo fator √3 (premissa: entalhe simétrico nas duas fases que comutam). Referência dos limites: IEEE 519-1992
    Tabela 10.2 (BT 480 V: profundidade 10/20/50 %, área 16 400/22 800/36 500 V·µs – aplicação especial / sistema geral /
    sistema dedicado); a 519-2014/2022 não traz mais esta tabela – fica como referência, marcado."""
    import numpy as np
    out = {}
    ms = np.asarray(cap.get("ms") or [], dtype=float)
    if len(ms) < 64:
        return None
    t = ms / 1e3
    w = 2 * np.pi * f1
    M1 = np.c_[np.sin(w * t), np.cos(w * t), np.ones_like(t)]
    Mh = np.c_[[f(h * w * t) for h in range(1, 14) for f in (np.sin, np.cos)]].T          # até a 13ª: a forma "lenta"
    dt_us = float(np.median(np.diff(t))) * 1e6
    junta = max(1, int(round(150 / dt_us)))                                               # junta trechos a < 0,15 ms
    for f in "ABC":
        v = cap.get(f + "V")
        if not v:
            continue
        v = np.asarray([x if x is not None else np.nan for x in v], dtype=float)
        ok = ~np.isnan(v)
        c1, *_ = np.linalg.lstsq(M1[ok], v[ok], rcond=None)
        ch, *_ = np.linalg.lstsq(Mh[ok], v[ok], rcond=None)
        fund, lento = M1 @ c1, Mh @ ch
        pico = float(np.hypot(c1[0], c1[1]))
        rapido = np.abs(np.where(ok, v - lento, 0.0)) > 0.05 * pico                      # comutação = parte rápida
        idx = np.where(rapido)[0]
        grupos = []
        for k in idx:
            if grupos and k - grupos[-1][1] <= junta:
                grupos[-1][1] = k
            else:
                grupos.append([k, k])
        prof, areas, larg = [], [], []
        for i, j in grupos:
            dv = (v[i:j + 1] - fund[i:j + 1]) * -np.sign(fund[i:j + 1])                   # > 0 = para o zero (entalhe)
            dv = np.where(np.isnan(dv), 0, dv)
            if dv.max() <= 0.03 * pico:
                continue
            prof.append(float(dv.max()) / pico * 100)
            areas.append(float(np.clip(dv, 0, None).sum()) * dt_us * 3 ** 0.5)
            larg.append((j - i + 1) * dt_us)
        ciclos = max((t[-1] - t[0]) * f1, 1e-9)
        out[f] = dict(pico_fund_v=round(pico, 1), n_entalhes=len(prof), entalhes_por_ciclo=round(float(len(prof) / ciclos), 1),
                      prof_max_pct=round(max(prof or [0]), 1), area_max_vus=round(max(areas or [0])),
                      largura_max_us=round(max(larg or [0])))
    pmax = max(x["prof_max_pct"] for x in out.values()) if out else 0
    amax = max(x["area_max_vus"] for x in out.values()) if out else 0
    from .ativo_operacao import NOTCH_LIM          # mesma tabela da conferência do filtro ativo (área referida à tensão)
    lim = {k: (d, round(a480 * tensao_v / 480)) for k, (d, _t, a480) in NOTCH_LIM.items()}
    classe = next((k for k in ("especial", "geral", "dedicado") if pmax <= lim[k][0] and amax <= lim[k][1]), "acima de dedicado")
    out["resumo"] = dict(prof_max_pct=pmax, area_max_vus=amax, classe=classe, limites=lim,
                         origem=f"forma de onda medida {cap.get('instante', '')[:19]} (PlataformaQEE) – profundidade em relação à "
                                "fundamental, inclui a oscilação logo após a comutação",
                         referencia=f"IEEE 519-1992 Tabela 10.2, área referida a {tensao_v:g} V (a 519-2014/2022 não traz limite de entalhe)")
    return out
