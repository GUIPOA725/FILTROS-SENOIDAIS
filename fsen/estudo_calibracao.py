"""Calibração do modelo ATP do lado da rede pela medição de campo (v1.62.0).

Generaliza os scripts do caso CASAN (validacao/casan_erab/thevenin.py e link_cc_varredura.py):

1. Thévenin harmônico medido – com a carga em duas etapas (ex.: 2 e 3 inversores), a impedância da rede vista da barra é
   Z_h = −ΔV_h / ΔI_h e a tensão de fundo é V_fundo,h = V_h + Z_h·I_h (corrente medida entrando na carga). Método de duas
   condições de operação (não invasivo); os fasores são referidos ao ângulo da fundamental de cada captura.
2. Thévenin → modelo: multiplicador por fase da impedância trafo + cabos (fase_tr) e tensão de fundo (v_fundo).
3. Varredura – parâmetros sem dado de placa (capacitância da MT, indutor e capacitor CC, …) em grade; cada ponto é uma
   rodada do ATP sem filtro, comparada com a medição (THDv, V5, I5, THDi e, se houver, tensão por banda de 500 Hz).

O que sai da varredura é PREMISSA ajustada à medição, não dado de placa: o registro guarda a grade testada e o erro de cada ponto.
"""
from __future__ import annotations

import copy
import itertools
import math
import os

import numpy as np

from . import casos_campo as CC

FASES = "ABC"
ORDENS = (5, 7, 11, 13, 17, 19)


# ---------------------------------------------------------------------------------------------- medição
def ler_capturas(arquivo, pasta_qee=r"C:/PlataformaQEE", log=lambda *a: None):
    """Formas de onda de um arquivo de analisador pela PlataformaQEE (só leitura do código dela).
    Devolve dict(caps=[{t0, n, VA, IA, …}], spc, fs)."""
    import sys
    if pasta_qee not in sys.path:
        sys.path.insert(0, pasta_qee)
    from qee import formas_onda as fo
    W = fo.ler_ondas(arquivo, log=log)
    return dict(caps=W["caps"], spc=W["spc"], fs=W["fs"])


def _fasores(c, spc, fase, ordens, ncic=4):
    v = np.asarray(c["V" + fase][:ncic * spc], float)
    i = np.asarray(c["I" + fase][:ncic * spc], float)
    if len(v) < ncic * spc or not (np.all(np.isfinite(v)) and np.all(np.isfinite(i))):
        return None
    V = np.fft.rfft(v) * math.sqrt(2) / (ncic * spc)        # eficaz, complexo
    I = np.fft.rfft(i) * math.sqrt(2) / (ncic * spc)
    a1 = np.angle(V[ncic])
    return {h: (V[ncic * h] * np.exp(-1j * h * a1), I[ncic * h] * np.exp(-1j * h * a1)) for h in (1,) + tuple(ordens)}


def etapas_por_corrente(W, fase="A", salto=0.15, minimo=5):
    """Agrupa as capturas em etapas de carga pela corrente fundamental (degraus maiores que `salto` × a maior corrente).
    Devolve lista de dict(I1_A, indices) em ordem crescente de corrente, só etapas com pelo menos `minimo` capturas."""
    spc = W["spc"]
    i1 = []
    for k, c in enumerate(W["caps"]):
        f = _fasores(c, spc, fase, ())
        if f is not None:
            i1.append((abs(f[1][1]), k))
    if not i1:
        return []
    i1.sort()
    imax = i1[-1][0]
    grupos, atual = [], [i1[0]]
    for a, b in zip(i1, i1[1:]):
        if b[0] - a[0] > salto * imax:
            grupos.append(atual)
            atual = []
        atual.append(b)
    grupos.append(atual)
    return [dict(I1_A=float(np.median([x[0] for x in g])), indices=[x[1] for x in g]) for g in grupos
            if len(g) >= minimo and np.median([x[0] for x in g]) > 0.05 * imax]


def thevenin(W, etapa_a, etapa_b, ordens=ORDENS, f1=60.0):
    """Thévenin harmônico por fase entre duas etapas (listas de índices de captura; b = maior carga).
    Devolve {fase: {h: dict(R_ohm, X_ohm, L_uH, Vfundo_pct, Vfundo_graus, Va_pct, Vb_pct, Ia_A, Ib_A)}} e a contagem de capturas."""
    spc = W["spc"]
    out = {}

    def med(lst, h, j):
        z = np.array([x[h][j] for x in lst])
        return complex(np.median(z.real), np.median(z.imag))

    for p in FASES:
        A = [f for f in (_fasores(W["caps"][k], spc, p, ordens) for k in etapa_a) if f]
        B = [f for f in (_fasores(W["caps"][k], spc, p, ordens) for k in etapa_b) if f]
        if not A or not B:
            continue
        V1 = abs(np.median([x[1][0] for x in A]))
        out[p] = {}
        for h in ordens:
            Va, Ia, Vb, Ib = med(A, h, 0), med(A, h, 1), med(B, h, 0), med(B, h, 1)
            if abs(Ib - Ia) < 1e-6:
                continue
            Z = -(Vb - Va) / (Ib - Ia)
            Vbg = Va + Z * Ia
            out[p][h] = dict(R_ohm=float(Z.real), X_ohm=float(Z.imag), L_uH=float(Z.imag / (2 * math.pi * f1 * h) * 1e6),
                             Vfundo_pct=float(100 * abs(Vbg) / V1), Vfundo_graus=float(np.degrees(np.angle(Vbg))),
                             Va_pct=float(100 * abs(Va) / V1), Vb_pct=float(100 * abs(Vb) / V1), Ia_A=float(abs(Ia)), Ib_A=float(abs(Ib)))
        out[p]["n_capturas"] = (len(A), len(B))
    return out


def thevenin_para_modelo(th, caso, ordens_L=(5, 7, 11, 13), ordens_fundo=(5, 7), fundo_min_pct=0.5):
    """Converte o Thévenin medido em parâmetros da RedeHF: fase_tr (multiplicador de trafo + cabos por fase, descontada a
    rede a montante) e v_fundo ({ordem: [%, graus]}, média complexa das fases; só ordens com pelo menos `fundo_min_pct`)."""
    r = CC.rede(caso, fase_tr={})
    w = r.w1
    sp = r.mt_split()
    if sp:
        L_rede, L_tr = sp[0][1], sp[1][1]
    else:
        L_rede, L_tr = 0.0, r.trafo_RL()[1]
    base = L_tr + r.serie_L
    fase_tr, L_med = {}, {}
    for p in FASES:
        Ls = [th[p][h]["L_uH"] for h in ordens_L if h in th.get(p, {}) and th[p][h]["L_uH"] > 0]
        if Ls:
            L_med[p] = float(np.median(Ls))
            fase_tr[p] = round((L_med[p] * 1e-6 - L_rede) / base, 3)
    v_fundo = {}
    for h in ordens_fundo:
        z = [th[p][h]["Vfundo_pct"] * np.exp(1j * math.radians(th[p][h]["Vfundo_graus"])) for p in FASES if h in th.get(p, {})]
        if z and abs(np.mean(z)) >= fundo_min_pct:
            m = np.mean(z)
            v_fundo[h] = [round(float(abs(m)), 2), round(float(np.degrees(np.angle(m))))]
    return dict(fase_tr=fase_tr, v_fundo=v_fundo, L_medida_uH=L_med, L_modelo_nominal_uH=round((base + L_rede) * 1e6, 2),
                w1=w)


# ---------------------------------------------------------------------------------------------- comparação e varredura
GRANDEZAS = ("THDv", "V5", "I5", "THDi", "I1", "V1")   # v1.64.0: fundamental por fase (desequilíbrio); só entra se a medição tiver


def alvo_do_caso(caso):
    """Medição do caso no formato {grandeza: {fase: valor}} (+ 'bandas_V': {fase: {Hz inicial: V}} se houver)."""
    alvo = {}
    for g, d in (caso.get("validacao") or {}).items():
        alvo[g] = {k: (v[1] if isinstance(v, (list, tuple)) else v) for k, v in d.items()}
    for g, d in (caso.get("medicao") or {}).items():
        if isinstance(d, dict):
            alvo[g] = copy.deepcopy(d)
    return alvo


def erro(fases, alvo, peso_bandas=0.3, grandezas=GRANDEZAS):
    """Erro relativo eficaz (%) entre a simulação (CC.medir) e a medição. As bandas de alta frequência entram com peso menor:
    a amplitude nelas depende de amortecimentos que a medição de corrente não identifica."""
    soma, peso, det = 0.0, 0.0, {}
    for g in grandezas:
        for k, m in (alvo.get(g) or {}).items():
            s = (fases.get(k) or {}).get(g)
            if s is None or not m:
                continue
            e = (s - m) / m
            det[f"{g}_{k}"] = round(100 * e, 1)
            soma += e * e
            peso += 1.0
    for k, bandas in (alvo.get("bandas_V") or {}).items():
        for lo, m in bandas.items():
            s = ((fases.get(k) or {}).get("bandas_V") or {}).get(int(lo))
            if s is None or not m:
                continue
            e = (s - m) / m
            det[f"banda{int(lo)}_{k}"] = round(100 * e, 1)
            soma += peso_bandas * e * e
            peso += peso_bandas
    return (100 * math.sqrt(soma / peso) if peso else float("nan")), det


def varrer(caso, grade, pasta, alvo=None, n_drv=None, peso_bandas=0.3, tmax=0.15, log=print):
    """Roda o ATP sem filtro em todos os pontos da grade {parâmetro da RedeHF: [valores]} e ordena pelo erro contra a medição.
    Devolve lista de dict(parametros, erro_pct, detalhe, THDv) do melhor para o pior."""
    from . import atp_ativo as aa
    alvo = alvo or alvo_do_caso(caso)
    nomes = list(grade)
    os.makedirs(pasta, exist_ok=True)
    res = []
    for j, vals in enumerate(itertools.product(*[grade[n] for n in nomes])):
        par = dict(zip(nomes, vals))
        r = CC.rede(caso, n_drv=n_drv, **par)
        out = aa.caso_completo(r, f"cal_{j:03d}", pasta, log=lambda *a: None, tmax=tmax)
        fases = CC.medir(out["sem"], out["r"])
        e, det = erro(fases, alvo, peso_bandas)
        e0 = erro(fases, alvo, 0.0)[0]                    # v1.64.0: sem as bandas de alta frequência, que mascaram os parâmetros de baixa ordem
        res.append(dict(parametros=par, erro_pct=round(e, 2), erro_sem_bandas_pct=round(e0, 2), detalhe=det,
                        THDv={k: round(fases[k]["THDv"], 2) for k in FASES}, I1={k: round(fases[k]["I1"]) for k in FASES}))
        log(f"{par} → erro {e:.2f} %  THDv A {fases['A']['THDv']:.2f}")
    return sorted(res, key=lambda d: d["erro_pct"])


def aplicar(caso, parametros, registro=None, origem="PREMISSA ajustada à medição (varredura no ATP)"):
    """Cópia do caso com os parâmetros gravados em calibracao_atp, a fonte de cada um e o registro da calibração."""
    c = copy.deepcopy(caso)
    c.setdefault("calibracao_atp", {}).update(copy.deepcopy(parametros))
    f = c.setdefault("fontes_campos", {})
    for k in parametros:
        f[f"calibracao_atp.{k}"] = origem
    if registro is not None:
        c.setdefault("calibracao_registro", []).append(registro)
    return c
