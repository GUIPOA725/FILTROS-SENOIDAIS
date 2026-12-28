"""Comparador de soluções de filtragem e correção do fator de potência (v1.50.0 – REQ-SOL-001/002/003).

"Seleciono dessintonizado, sintonizado, AHF, SVG ou AHF + SVG, roda tudo e ela me mostra a melhor opção – primeiro a rodada técnica,
depois a técnico-financeira; a escolhida vai para o projeto detalhado que já temos" (engenheiro, 23/12/2026).

RODADA TÉCNICA – todas as opções sobre a MESMA rede e os MESMOS casos de carga, com os MESMOS critérios:
  rede      impedância de Thévenin na barra do filtro (PROTECAO ou Scc + trafo), corrigida por ordem pela impedância harmônica
            medida (QEE, variação de carga) quando houver; tensão harmônica de fundo da rede;
  carga     casos de carga da medição (QEE: cada patamar) ou do relatório (PDF) – P, Q e espectro de corrente por ordem;
  passivo   admitância de cada estágio (R·√h + j(h·XL − XC/h), banco.estagio – padrão Electric) com o controlador de FP ligando os
            estágios em cada caso (não sobrecompensa); ressonância paralela varrida em TODAS as combinações de estágios;
  AHF       fonte de corrente em malha fechada pelos TCs do lado da rede: leva a corrente harmônica da rede ao alvo (IEEE 519 –
            TDD e limites por ordem pela Isc/IL); a corrente que o módulo injeta inclui a que o passivo em paralelo puxa do fundo
            da rede (interação real filtro ativo × capacitor);
  SVG       só a fundamental (reativo); nas harmônicas é aberto.
Resultado por opção e por caso: THDv e tensões por ordem, TDD e correntes por ordem (IEEE 519-2022), FP de deslocamento e FP
verdadeiro, corrente RMS e fator K do trafo (IEEE C57.110 / UL 1561), perdas, ressonâncias, equipamento (estágios, módulos) e
custo conhecido (mesma moeda – sem câmbio na plataforma, regra da v1.42: câmbio só se informado em dados/comparador.yaml).
Fase das harmônicas: carga e fundo em fase (desconhecida → PREMISSA conservadora, assinalada).

RODADA ATP (por tipo, cada um com o seu modelo – REQ-SOL-002): passivo = transitorios.py (energização, back-to-back, abertura,
religamento, com dupla checagem no ATP); ativo = atp_ativo.py (IGBT, LCL, inversor real, alta frequência). Chamada pelo
`rodada_atp()` para as opções aprovadas na rodada técnica.
"""
from __future__ import annotations

import copy
import math
import os
from typing import Dict, List, Optional

import numpy as np

RAIZ3 = math.sqrt(3)
HS = list(range(2, 51))

OPCOES = {
    "dessintonizado": dict(nome="Banco dessintonizado (FP)", passivo=[("dessintonizado", 1.0)], ativo=None),
    "sintonizado": dict(nome="Filtro sintonizado na 5ª (harmônicas + FP)", passivo=[("sintonizado", 1.0)], ativo=None),
    "ahf": dict(nome="AHF – harmônicas e FP no mesmo módulo", passivo=[], ativo="ahf_hq"),
    "svg": dict(nome="SVG – só FP", passivo=[], ativo="svg"),
    "ahf_svg": dict(nome="AHF (harmônicas) + SVG (FP), módulos separados", passivo=[], ativo="ahf_h+svg"),
    "dessint_ahf": dict(nome="Dessintonizado (FP) + AHF (harmônicas)", passivo=[("dessintonizado", 1.0)], ativo="ahf_h"),
    "sint_ahf": dict(nome="Sintonizado 5ª (FP + 5ª) + AHF (residual)", passivo=[("sintonizado", 1.0)], ativo="ahf_h"),
    "sint_svg": dict(nome="Sintonizado 5ª + SVG (ajuste fino do FP)", passivo=[("sintonizado", 0.75)], ativo="svg_resto"),
    "dessint_sint": dict(nome="Sintonizado 5ª + dessintonizado (FP)", passivo=[("sintonizado", 0.5), ("dessintonizado", 0.5)], ativo=None),
}


# ------------------------------------------------------------------ rede e casos
def estudo_base(tensao_v, freq_hz, R_ohm, X_ohm, casos, fp_alvo=0.95, isc_a=None, fundo_v_pct=None, cal_h=None,
                fabricante="COEPOWER", amb_c=40.0, altitude_m=1000.0, origem=None, margem_ativo=1.2):
    """casos: [{nome, P_kw, Q_kvar, harm_a: {h: A}}]. R/X: Thévenin na barra (Ω, 60 Hz)."""
    X = float(X_ohm)
    isc = isc_a or tensao_v / (RAIZ3 * abs(complex(R_ohm, X)))
    IL = max(math.hypot(c["P_kw"], c["Q_kvar"]) * 1000 / (RAIZ3 * tensao_v) for c in casos)   # demanda máxima (fundamental)
    return dict(V=float(tensao_v), f=float(freq_hz), R=float(R_ohm), X=X, casos=casos, fp_alvo=float(fp_alvo), isc_a=isc, IL=IL,
                fundo_v_pct={int(h): float(v) for h, v in (fundo_v_pct or {}).items()}, cal_h={int(h): float(k) for h, k in (cal_h or {}).items()},
                fabricante=fabricante, amb_c=amb_c, altitude_m=altitude_m, margem=margem_ativo, origem=dict(origem or {}))


def de_pedido_ativo(ped, casos=None, R_X=None):
    """Base pelo pedido do filtro ativo (Scc + trafo da tela) – quando não há PROTECAO."""
    from . import ativo as A
    rd = A.rede(ped)
    X = rd["X_ohm"]
    rx = R_X if R_X is not None else A.R_X_TRAFO[ped.trafo_kva >= 1000]
    if not casos:
        cg = A.carga(ped)
        casos = [dict(nome="medição/projeto", P_kw=cg["P_kw"], Q_kvar=cg["Q_kvar"], harm_a=cg["harm"])]
    return estudo_base(ped.tensao_v, ped.freq_hz, rx * X, X, casos, fp_alvo=ped.fp_alvo, isc_a=rd["Isc_a"],
                       fundo_v_pct=None, fabricante=ped.fabricante, amb_c=ped.amb_c, altitude_m=ped.altitude_m,
                       origem=dict(rede=f"Scc {ped.scc_rede_mva:g} MVA + trafo {ped.trafo_kva:g} kVA {ped.trafo_z_pct:g} % "
                                        f"(R/X {rx:g} PREMISSA)"))


def casos_de_qee(r_qee):
    """Casos de carga = condições válidas da medição bruta (ponte_qee)."""
    from . import ponte_qee as PQ
    out = []
    for c in r_qee.get("condicoes") or []:
        m = PQ.medicao_padrao(r_qee, c)
        out.append(dict(nome=c.get("rotulo") or f"condição {c['n']}", P_kw=m["p_kw"], Q_kvar=m["q_kvar"],
                        harm_a={h: a for h, a in m["harm_a"].items() if h >= 2}, harm_v_med_pct=m["harm_v_pct"],
                        thdv_med_pct=m["thdv_pct"], origem=m["origem"]))
    return out


def Zs(E, h):
    return complex(E["R"], E["X"] * h) * E["cal_h"].get(h, _interp_cal(E, h))


def _interp_cal(E, h):
    c = E["cal_h"]
    if not c:
        return 1.0
    ks = sorted(c)
    if h <= ks[0]:
        return c[ks[0]]
    if h >= ks[-1]:
        return c[ks[-1]]
    a = max(k for k in ks if k <= h)
    b = min(k for k in ks if k >= h)
    return c[a] if a == b else c[a] + (c[b] - c[a]) * (h - a) / (b - a)


# ------------------------------------------------------------------ passivo
def _q_necessario(E):
    return max(0.0, max(c["Q_kvar"] - c["P_kw"] * math.tan(math.acos(min(E["fp_alvo"], 0.9999))) for c in E["casos"]))


def estagios_passivo(E, tipo, Q_kvar, casos_pior=None):
    """Estágios padrão Electric (banco.estagio) para Q_kvar: degraus de 12,5 kvar, 2 a 6 estágios (≤ 100 kvar cada)."""
    from . import banco as B
    if Q_kvar < 5:
        return [], None
    n = min(6, max(2, math.ceil(Q_kvar / 100.0)))
    q = math.ceil(Q_kvar / n / 12.5) * 12.5
    pior = max(E["casos"], key=lambda c: c["P_kw"])
    ped = B.PedidoBanco(tipo=tipo, tensao_v=E["V"], freq_hz=E["f"], estagios_kvar=[q] * n, ordens=[5.0] * n,
                        harm_carga_a={h: a for h, a in pior["harm_a"].items() if h >= 2},
                        harm_tensao_pct=dict(E["fundo_v_pct"]) or {}, amb_c=E["amb_c"])
    # rede do banco = Thévenin desta base (Scc equivalente; trafo zerado) – mesmos números do comparador
    ped.trafo_z_pct, ped.trafo_kva = 1e-6, 1e6
    ped.scc_rede_mva = E["V"] ** 2 / (E["X"] * E["cal_h"].get(5, 1.0)) / 1e6
    res = B.dimensionar(ped)
    return res["estagios"], res


def _y_estagio(e, h):
    from . import banco as _B                  # v1.61.0: mesma impedância do banco (inclui ramo amortecido)
    return 1 / complex(_B.z_ramo(e, h))


def q_sintonizado(E, frac=1.0, passo=25.0, q_max=None):
    """Potência do filtro sintonizado na 5ª pelo DEVER HARMÔNICO (o FP pode já estar bom): menor Q, em degraus de 25 kvar, que leva a
    corrente de 5ª da rede ao limite IEEE 519 por ordem, sem sobrecompensar no caso de menor carga (Q da rede ≥ −5 % de P – limite
    que a plataforma adota, PREMISSA). Se nenhum Q atende, fica o maior que não sobrecompensa (a opção sai reprovada e mostra o
    quanto falta)."""
    from . import ativo as A
    faixas, _ = A.limites_ieee519(E["isc_a"] / E["IL"])
    lim5 = faixas[A._faixa(5)] / 100 * E["IL"]
    leve = min(E["casos"], key=lambda c: c["P_kw"])
    q_teto = q_max or max(passo, leve["Q_kvar"] + 0.05 * leve["P_kw"])
    melhor = None
    q = passo
    while q <= q_teto * frac + 1e-6:
        e_, _ = estagios_passivo(E, "sintonizado", q)
        if e_:
            ok = all(abs(_solucao(E, c, e_).get(5, {}).get("Ig", 0)) <= lim5 for c in E["casos"])
            melhor = q
            if ok:
                return q
        q += passo
    return melhor or 0.0


def controlador(est, Q_pede, sobra_max=0.0):
    """Estágios ligados (na ordem) sem sobrecompensar além de sobra_max kvar – controlador automático de FP."""
    on, Q = [], 0.0
    for e in est:
        if Q + e["Q_kvar"] <= Q_pede + max(sobra_max, 0.5 * e["Q_kvar"]):
            on.append(e)
            Q += e["Q_kvar"]
    return on, Q


def ressonancias(E, est, hmax=25.0):
    """Ressonâncias paralelas na barra em TODAS as combinações de estágios ligados (1, 1+2, …)."""
    hs = np.linspace(1.5, hmax, 2000)
    out = []
    for k in range(1, len(est) + 1):
        on = est[:k]
        Z = np.array([abs(1 / (1 / Zs(E, h) + sum(_y_estagio(e, h) for e in on))) for h in hs])
        Z0 = np.array([abs(Zs(E, h)) for h in hs])
        for i in range(1, len(hs) - 1):
            if Z[i] > Z[i - 1] and Z[i] > Z[i + 1] and Z[i] > 1.5 * Z0[i]:
                out.append(dict(estagios=k, h=round(float(hs[i]), 2), amplif=round(float(Z[i] / Z0[i]), 1)))
    return out


# ------------------------------------------------------------------ solução por caso
def _solucao(E, caso, est_on, ahf=None):
    """Harmônicas: V_h, I_grid_h, I_ahf_h (fase 0 para carga e fundo – PREMISSA). ahf=(alvos por ordem) ou None."""
    Vf = E["V"] / RAIZ3
    R = {}
    for h in HS:
        IL_h = complex(caso["harm_a"].get(h, 0.0), 0)
        Vbg = complex(E["fundo_v_pct"].get(h, 0.0) / 100 * Vf, 0)
        if abs(IL_h) == 0 and abs(Vbg) == 0:
            continue
        Z = Zs(E, h)
        Yp = sum((_y_estagio(e, h) for e in est_on), 0j)
        V = (Vbg + Z * IL_h) / (1 + Z * Yp)
        Ig = (V - Vbg) / Z
        Ia = 0j
        if ahf is not None and abs(Ig) > 1e-9:
            alvo = ahf.get(h, abs(Ig))
            if alvo < abs(Ig):
                Ig = Ig * (alvo / abs(Ig))
                V = Vbg + Z * Ig
                Ia = Ig + Yp * V - IL_h
        R[h] = dict(V=V, Ig=Ig, Ia=Ia, Ist=[abs(_y_estagio(e, h) * V) for e in est_on])
    return R


def _alvos_ieee519(E, Ig0):
    """Alvo da corrente harmônica da rede: TDD e limites por ordem pela Isc/IL (IEEE 519-2022 tab. 2) – mesmo critério do
    dimensionamento do filtro ativo (ativo.necessidade): pares a 25 % do limite ímpar."""
    from . import ativo as A
    faixas, tdd = A.limites_ieee519(E["isc_a"] / E["IL"])
    tot = math.sqrt(sum(abs(i) ** 2 for i in Ig0.values()))
    esc = min(1.0, tdd / 100 * E["IL"] / tot) if tot else 1.0
    return {h: min(abs(i) * esc, faixas[A._faixa(h)] / 100 * E["IL"] * (0.25 if h % 2 == 0 else 1.0)) for h, i in Ig0.items()}, faixas, tdd


def avaliar_opcao(E, chave, cat=None):
    """Rodada técnica de uma opção: equipamento + resultado em todos os casos + conferências."""
    from . import ativo as A
    op = OPCOES[chave]
    Qn = _q_necessario(E)
    est, res_b, partes_p = [], None, []
    for tipo, frac in op["passivo"]:
        Qt = Qn * frac
        if tipo == "sintonizado":
            Qt = max(Qt, q_sintonizado(E, frac))
        e_, r_ = estagios_passivo(E, tipo, Qt)
        for x in e_:
            x["_tipo"] = tipo
        est += e_
        partes_p.append(dict(tipo=tipo, estagios=[(round(x["Q_kvar"], 1), x["cap"], round(x["h_sintonia"], 2)) for x in e_],
                             avisos=(r_ or {}).get("avisos", [])))
        res_b = res_b or r_
    est.sort(key=lambda x: 0 if x["_tipo"] == "sintonizado" else 1)        # sintonizado entra primeiro (ramo de base)
    ativo = op["ativo"]
    casos_out, I_ahf_max, Q_svg_max = [], 0.0, 0.0
    for c in E["casos"]:
        Q_pede = max(0.0, c["Q_kvar"] - c["P_kw"] * math.tan(math.acos(min(E["fp_alvo"], 0.9999))))
        fixos = [e for e in est if e.get("_tipo") == "sintonizado"]          # sintonizado: ligado com a carga (dever harmônico)
        on_d, Qd = controlador([e for e in est if e.get("_tipo") != "sintonizado"], Q_pede - sum(e["Q_kvar"] for e in fixos))
        on, Qp = fixos + on_d, sum(e["Q_kvar"] for e in fixos) + Qd
        base = _solucao(E, c, on)
        Ig0 = {h: r["Ig"] for h, r in base.items()}
        faz_h = ativo in ("ahf_hq", "ahf_h", "ahf_h+svg")
        alvos = _alvos_ieee519(E, Ig0)[0] if faz_h else None
        sol = _solucao(E, c, on, alvos) if faz_h else base
        Q_act = 0.0
        if ativo in ("ahf_hq", "svg", "ahf_h+svg"):
            Q_act = max(0.0, Q_pede - Qp)
        elif ativo == "svg_resto":
            Q_act = Q_pede - Qp                                           # SVG também absorve (indutivo) se o passivo sobrar
        Q_rede = c["Q_kvar"] - Qp - Q_act
        I1 = math.hypot(c["P_kw"], Q_rede) * 1000 / (RAIZ3 * E["V"])
        Ih = math.sqrt(sum(abs(r["Ig"]) ** 2 for r in sol.values()))
        Vf = E["V"] / RAIZ3
        thdv = math.sqrt(sum(abs(r["V"]) ** 2 for r in sol.values())) / Vf * 100
        Irms = math.hypot(I1, Ih)
        K = (I1 ** 2 + sum((abs(r["Ig"]) * h) ** 2 for h, r in sol.items())) / Irms ** 2 if Irms else 1.0
        I_a_h = math.sqrt(sum(abs(r["Ia"]) ** 2 for r in sol.values()))
        I_q = abs(Q_act) * 1000 / (RAIZ3 * E["V"])
        if ativo == "ahf_hq":
            I_ahf = math.hypot(I_a_h, I_q)
        elif ativo in ("ahf_h", "ahf_h+svg"):
            I_ahf = I_a_h
        else:
            I_ahf = 0.0
        I_ahf_max = max(I_ahf_max, I_ahf)
        if ativo in ("svg", "ahf_h+svg", "svg_resto"):
            Q_svg_max = max(Q_svg_max, abs(Q_act))
        # perdas do passivo ligado: reator I²R (R·√h nas harmônicas) + capacitor 0,5 W/kvar (cadastro de componentes)
        p_pas = 0.0
        for j, e in enumerate(on):
            p_pas += 3 * e["I60"] ** 2 * e["R_ohm"] + sum(3 * r["Ist"][j] ** 2 * e["R_ohm"] * math.sqrt(h) for h, r in sol.items())
            p_pas += 0.5 * e["Q_cap_nom_kvar"]
        tdd = Ih / E["IL"] * 100
        tdd0 = math.sqrt(sum(abs(r["Ig"]) ** 2 for r in base.values())) / E["IL"] * 100   # mesma opção sem o AHF
        casos_out.append(dict(caso=c["nome"], tdd0=tdd0, Q_pede=Q_pede, P_kw=c["P_kw"], Q_kvar=c["Q_kvar"], estagios_ligados=len(on), Q_passivo=round(Qp, 1),
                              Q_ativo=round(Q_act, 1), Q_rede=round(Q_rede, 1), fp_desl=c["P_kw"] / math.hypot(c["P_kw"], Q_rede),
                              fp_real=c["P_kw"] * 1000 / (RAIZ3 * E["V"] * Irms) if Irms else 1.0, I_rms=Irms, tdd=tdd, thdv=thdv,
                              K=K, I_ahf=I_ahf, perdas_passivo_kw=p_pas / 1000,
                              v_h={h: abs(r["V"]) / Vf * 100 for h, r in sol.items()}, i_h={h: abs(r["Ig"]) for h, r in sol.items()},
                              thdv_med=c.get("thdv_med_pct")))
    # equipamento ativo (mesma escolha de módulos do projeto detalhado – ativo.escolher_modulos)
    eq_at = []
    cat = cat if cat is not None else __import__("fsen.ativo_catalogo", fromlist=["x"]).carregar()
    cat_fab = cat.get(E["fabricante"]) or {}
    for fam, I in (("ahf", I_ahf_max), ("svg", Q_svg_max * 1000 / (RAIZ3 * E["V"]))):
        if I <= 0:
            continue
        p = A.PedidoAtivo(tipo=fam, tensao_v=E["V"], freq_hz=E["f"], fabricante=E["fabricante"], amb_c=E["amb_c"],
                          altitude_m=E["altitude_m"])
        ops = A.escolher_modulos(p, cat_fab, I * E["margem"])
        esc = next((o for o in ops if o["cabe"]), None)
        if esc:
            eq_at.append(dict(familia=fam.upper(), modelo=esc["modulo"]["modelo"], n=esc["n"], n_nec=esc["n_necessario"],
                              I_nec=round(I, 1), I_proj=round(I * E["margem"], 1), I_total=round(esc["I_total"], 1),
                              perdas_kw=round(esc["perdas_kw"], 2), custo=esc.get("custo"), dim=esc.get("dim")))
        else:
            eq_at.append(dict(familia=fam.upper(), modelo=None, I_nec=round(I, 1), erro="nenhum módulo do catálogo atende"))
    # conferências (iguais para todas as opções)
    from . import ativo as A2
    faixas, tdd_lim = A2.limites_ieee519(E["isc_a"] / E["IL"])
    conf = []
    for co in casos_out:
        conf.append(("THDv ≤ 8 % (IEEE 519-2022 tab. 1, ≤ 1 kV)", co["caso"], co["thdv"], 8.0, co["thdv"] <= 8.0))
        conf.append((f"TDD ≤ {tdd_lim:g} % (IEEE 519-2022 tab. 2, Isc/IL {E['isc_a'] / E['IL']:.0f})", co["caso"], co["tdd"], tdd_lim,
                     co["tdd"] <= tdd_lim + 1e-6))
        viol = [h for h, i in co["i_h"].items() if i > faixas[A2._faixa(h)] / 100 * E["IL"] * (0.25 if h % 2 == 0 else 1.0) * 1.0001]
        conf.append(("Correntes harmônicas por ordem (IEEE 519-2022 tab. 2)", co["caso"], len(viol), 0, not viol))
        conf.append((f"FP de deslocamento ≥ {E['fp_alvo']:g}", co["caso"], co["fp_desl"], E["fp_alvo"], co["fp_desl"] >= E["fp_alvo"] - 0.005))
        conf.append(("Sem sobrecompensação (FP capacitivo)", co["caso"], co["Q_rede"], 0.0, co["Q_rede"] >= -0.05 * co["P_kw"]))
    resn = ressonancias(E, est) if est else []
    perigo = [r for r in resn if any(abs(r["h"] - h) / h < 0.10 for h in (5, 7, 11, 13))]
    conf.append(("Ressonância paralela a ≥ 10 % de 5ª/7ª/11ª/13ª (todas as combinações de estágios)", "todos", len(perigo), 0, not perigo))
    for p_ in partes_p:
        for a_ in p_["avisos"]:
            if "IEEE 18" in a_ or "Ressonância" in a_:
                conf.append((f"Passivo ({p_['tipo']}): {a_[:110]}", "projeto", 1, 0, False))
    for x in eq_at:
        conf.append((f"{x['familia']}: módulos do catálogo atendem", "pior caso", x.get("I_proj", x.get("I_nec")), x.get("I_total", 0),
                     bool(x.get("modelo"))))
    aprov = all(c[4] for c in conf)
    custo = _custo(E, est, eq_at)
    perdas = max((co["perdas_passivo_kw"] for co in casos_out), default=0.0) + sum(x.get("perdas_kw", 0) for x in eq_at)
    return dict(chave=chave, nome=op["nome"], passivo=partes_p, n_estagios=len(est), Q_passivo_kvar=round(sum(e["Q_kvar"] for e in est), 1),
                ativo=eq_at, casos=casos_out, conferencias=conf, aprovado=aprov, reprovacoes=[c for c in conf if not c[4]],
                ressonancias=resn, perdas_kw=round(perdas, 2), custo=custo,
                pior=dict(thdv=max(c["thdv"] for c in casos_out), tdd=max(c["tdd"] for c in casos_out),
                          fp=min(c["fp_desl"] for c in casos_out), fp_real=min(c["fp_real"] for c in casos_out),
                          K=max(c["K"] for c in casos_out)))


def _custo(E, est, eq_at):
    """Custo do equipamento PRINCIPAL conhecido, por moeda (painel/montagem fora – iguais em ordem de grandeza e não cotados)."""
    from . import banco as B
    por_moeda, notas = {}, []
    if est:
        cap = sum(e["Q_cap_nom_kvar"] for e in est) * B.R_POR_KVAR_CAP
        por_moeda["BRL"] = por_moeda.get("BRL", 0.0) + cap
        notas.append(f"capacitores R$ {B.R_POR_KVAR_CAP:g}/kvar (ESTIMATIVA do banco.py – confirmar com fornecedor); reatores sem preço "
                     "na plataforma (cotação Cootrans)")
    for x in eq_at:
        c = x.get("custo")
        if c and c.get("valor"):
            por_moeda[c["moeda"]] = por_moeda.get(c["moeda"], 0.0) + float(c["valor"])
            notas.append(f"{x['n']} × {x['modelo']}: {c['moeda']} {c['valor']:,.0f} ({c.get('fonte', '')})")
        elif x.get("modelo"):
            notas.append(f"{x['n']} × {x['modelo']}: sem preço no catálogo")
    return dict(por_moeda={k: round(v) for k, v in por_moeda.items()}, notas=notas,
                completo=bool(eq_at or est) and all((x.get("custo") or {}).get("valor") for x in eq_at) and not est)


def comparar(E, chaves=None, cat=None, log=print):
    """Rodada técnica de todas as opções pedidas + ordem técnica e técnico-financeira."""
    chaves = chaves or list(OPCOES)
    res = []
    for k in chaves:
        try:
            r = avaliar_opcao(E, k, cat)
        except Exception as ex:                                  # uma opção que falha não derruba as outras
            import traceback
            r = dict(chave=k, nome=OPCOES[k]["nome"], erro=f"{type(ex).__name__}: {ex}", tb=traceback.format_exc()[-1500:], aprovado=False,
                     reprovacoes=[("erro no cálculo", "", 0, 0, False)], pior={}, perdas_kw=None, custo={})
        res.append(r)
        log(f"   {r['nome']}: {'APROVADA' if r['aprovado'] else 'reprovada (' + str(len(r['reprovacoes'])) + ')'}"
            + (f" – THDv {r['pior']['thdv']:.1f} %, TDD {r['pior']['tdd']:.1f} %, FP {r['pior']['fp']:.3f}" if r.get("pior") else ""))
    tec = sorted(res, key=lambda r: (not r["aprovado"], len(r["reprovacoes"]), (r.get("pior") or {}).get("thdv", 99),
                                     r.get("perdas_kw") or 99))
    return dict(opcoes=res, ordem_tecnica=[r["chave"] for r in tec], rede=dict(R=E["R"], X=E["X"], cal_h=E["cal_h"], fundo=E["fundo_v_pct"],
                                                                                 isc_il=E["isc_a"] / E["IL"], origem=E["origem"]))


def calibrar_por_medicao(E, metodo="aparente", r_qee=None):
    """Fator por ordem que leva a impedância do modelo (PROTECAO/pedido) à da rede real vista na medição.
    "aparente": k_h = média dos casos de V_h medido / (|Zs_h|·I_h medido) – reproduz a medição por ordem; a tensão de fundo
                fica embutida na impedância (PREMISSA: fundo em fase com a carga; conservador para ordens com fundo alto).
    "variacao": k_h = |ΔV_h/ΔI_h| entre condições (ponte_qee.z_harm_medida) / |Zs_h| – separa o fundo, mas erra quando o fundo
                tem fase diferente da carga.
    Só ordens com corrente ≥ 2 % da fundamental (abaixo, o erro de medição domina). Grava E['cal_h'] e E['cal_metodo']."""
    Vf = E["V"] / RAIZ3
    k = {}
    if metodo == "variacao" and r_qee is not None:
        from . import ponte_qee as PQ
        for h in (5, 7, 11, 13, 17, 19, 23, 25):
            z = PQ.z_harm_medida(r_qee, h)
            if z:
                k[h] = z["z_ohm"] / abs(complex(E["R"], E["X"] * h))
    else:
        for h in range(2, 51):
            ks = []
            for c in E["casos"]:
                I = c["harm_a"].get(h, 0.0)
                V = (c.get("harm_v_med_pct") or {}).get(h)
                I1 = math.hypot(c["P_kw"], c["Q_kvar"]) * 1000 / (RAIZ3 * E["V"])
                if V and I >= 0.02 * I1:
                    ks.append(V / 100 * Vf / (abs(complex(E["R"], E["X"] * h)) * I))
            if ks:
                k[h] = sum(ks) / len(ks)
    E["cal_h"] = {h: round(v, 3) for h, v in k.items()}
    E["cal_metodo"] = metodo
    return E["cal_h"]



# ------------------------------------------------------------------ v1.50.0 (REQ-ATV-020): ano típico para todas as opções
# Capacitor de potência – categoria de temperatura IEC 60831-1 §4.1 (ar em volta do capacitor): símbolo D = máx. 55 °C,
# média 24 h ≤ 45 °C, média anual ≤ 35 °C; símbolo C = 50 / 40 / 30 °C. O padrão Electric (banco.py) usa categoria D (PREMISSA
# quando o fabricante do capacitor não for informado).
CAT_CAPACITOR = {"C": (50.0, 40.0, 30.0), "D": (55.0, 45.0, 35.0)}


def _n1(an, n):
    """v1.50.0: um módulo em falha (N−1) ao longo do ano – a corrente disponível de cada hora cai para (n−1)/n (a mesma
    redução por temperatura de cada módulo); horas em que N−1 não cobre a necessidade e a menor cobertura."""
    if n < 2:
        return dict(n=n, h_n1=None, cob_n1_min=None)
    k = (n - 1) / n
    cob = [1.0 if hh["nec"] <= 0 else min(1.0, hh["disp"] * k / hh["nec"]) for hh in an["horas"]]
    return dict(n=n, h_n1=sum(c < 0.999 for c in cob), cob_n1_min=min(cob),
                T_ar_n1=max((hh["T_ar"] for hh, c in zip(an["horas"], cob) if c < 0.999), default=None))


def anual_opcoes(E, R, clima_arquivo, sala="abrigada", p_sala=None, dT_painel=5.0, carga="constante", cat=None,
                 categoria_cap="D", setpoint_c=25.0):
    """Cada opção do comparador ao longo do ano (8760 h), com a particularidade do tipo:
       AHF – corrente admissível cai com o ar de entrada → filtragem entregue e TDD hora a hora;
       SVG – idem para o reativo → FP de deslocamento hora a hora;
       passivo – sem eletrônica: o limite é a categoria de temperatura do capacitor (IEC 60831-1) e a vida pelo ar do painel.
    Grava em cada opção r['anual'] e devolve o resumo por chave."""
    from . import clima_sala as CS, termico_ativo as TM, ativo_catalogo as AC
    arq = CS.achar(clima_arquivo)
    if not arq:
        return dict(erro=f"arquivo de clima não encontrado: {clima_arquivo}")
    cl = CS.ler_epw(arq)
    st = CS.ler_stat(arq)
    cat = cat if cat is not None else AC.carregar()
    cat_fab = cat.get(E["fabricante"]) or {}
    ps = dict(p_sala or {}, setpoint_c=setpoint_c)
    out = {}
    for r in R["opcoes"]:
        if r.get("erro"):
            continue
        pior = max(r["casos"], key=lambda c: c["P_kw"])
        res_o = dict(sala=sala, carga=carga)
        # ---- AHF
        x = next((a for a in r["ativo"] if a["familia"] == "AHF" and a.get("modelo")), None)
        an_h = None
        if x:
            m = next(mm for mm in cat_fab["modulos"] if mm["modelo"] == x["modelo"])
            a = TM.analise(cat_fab, m, E["V"], 40.0, 100, x["I_nec"] / x["n"])
            an_h = CS.anual(cl, a, x["I_nec"], x["n"], pior["tdd0"], pior["tdd"], sala, ps, dT_painel, carga,
                            _lim_tdd(E), 0.0, st.get("tbs_1"))
            res_o["ahf"] = dict(CS.resumo(an_h), **_n1(an_h, x["n"]))
        # ---- SVG (e o reativo do AHF que também faz FP não entra aqui: o AHF já foi limitado pela corrente total)
        y = next((a for a in r["ativo"] if a["familia"] == "SVG" and a.get("modelo")), None)
        if y:
            m = next(mm for mm in cat_fab["modulos"] if mm["modelo"] == y["modelo"])
            a = TM.analise(cat_fab, m, E["V"], 40.0, 100, y["I_nec"] / y["n"])
            an_q = CS.anual(cl, a, y["I_nec"], y["n"], 1.0, 0.0, sala, ps, dT_painel, carga, 1.0, 0.0, st.get("tbs_1"))
            fps = []
            for hh in an_q["horas"]:
                Qs = pior["Q_ativo"] * hh["f"] * hh["cob"]
                Qr = pior["Q_kvar"] * hh["f"] - pior["Q_passivo"] - Qs
                P = pior["P_kw"] * hh["f"]
                fps.append(P / math.hypot(P, Qr) if P > 0 else 1.0)
            res_o["svg"] = dict(CS.resumo(an_q), fp_min=min(fps), h_fp_baixo=sum(f_ < E["fp_alvo"] - 0.005 for f_ in fps), **_n1(an_q, y["n"]))
        # ---- passivo: capacitor no ar do painel
        if r.get("n_estagios"):
            an_p = an_h or CS.anual(cl, TM.analise(cat_fab, cat_fab["modulos"][0], E["V"], 40.0), 1.0, 1, 0.0, 0.0, sala, ps,
                                    dT_painel, carga, 100.0, 0.0, st.get("tbs_1"))
            Tp = [hh["T_ar"] for hh in an_p["horas"]]
            m24 = max(sum(Tp[i:i + 24]) / 24 for i in range(0, len(Tp) - 24, 24))
            lim = CAT_CAPACITOR[categoria_cap]
            res_o["passivo"] = dict(categoria=categoria_cap, T_max=max(Tp), T_24h_max=m24, T_ano=sum(Tp) / len(Tp),
                                    h_acima=sum(t > lim[0] for t in Tp), ok=max(Tp) <= lim[0] and m24 <= lim[1] and sum(Tp) / len(Tp) <= lim[2],
                                    limites=lim, ref="IEC 60831-1 §4.1 (categoria de temperatura)")
        r["anual"] = res_o
        out[r["chave"]] = res_o
    R["anual"] = dict(clima=dict(local=cl["local"], arquivo=cl["arquivo"]), stat=st, sala=sala, carga=carga, p_sala=ps)
    return out


def _lim_tdd(E):
    from . import ativo as A
    return A.limites_ieee519(E["isc_a"] / E["IL"])[1]
