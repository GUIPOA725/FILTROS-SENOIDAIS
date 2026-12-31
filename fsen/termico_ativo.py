"""v1.49.1 – Regime térmico dos módulos AHF/SVG: carga (0–100 %) × temperatura × limite de corrente.

Os fabricantes NÃO publicam resistência térmica, perdas por componente nem a curva do IGBT. Por isso o modelo é CALIBRADO
pelos limites que cada fabricante declara no manual (catálogo da plataforma, bloco `termico` do módulo ou do fabricante):
  - perdas a plena carga (W ou % da potência) .................. perdas_w / perdas_pct
  - temperatura ambiente máxima sem derating ................... faixa_temperatura_c[1]
  - temperatura do IGBT/dissipador em que reduz a corrente ...... termico.t_igbt_limite_c (ex. Sinexcel 85 °C)
  - limite de corrente ajustado de fábrica ..................... termico.limite_fabrica_pct
Hipótese de projeto (premissa, a confirmar com o fabricante): a 100 % da corrente nominal e na temperatura ambiente máxima o
IGBT chega exatamente ao limite – é o ponto que o fabricante garante. Daí sai a resistência térmica equivalente.

Perdas × carga L (0–1):  P(L) = P_n · (k0 + k1·L + k2·L²) – fixa (ventiladores, controle, ferro dos indutores pela ondulação),
proporcional (chaveamento e queda fixa do IGBT/diodo) e quadrática (resistência do IGBT/diodo e cobre). k2 cresce com a
temperatura (resistência do silício e do cobre ≈ +0,4 %/°C) – realimentação resolvida por iteração.
Elevação: T_igbt = T_ar + R_th · P(L). A curva é convexa (entre linear e quadrática), não exponencial; exponencial é a vida
útil × temperatura (capacitores eletrolíticos e ventiladores: ≈ metade a cada 10 °C – Arrhenius).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

K_PERDAS = (0.15, 0.45, 0.40)      # premissa típica de conversor IGBT 2–3 níveis a 10–20 kHz (fixa / linear / quadrática)
ALFA_R = 0.004                     # 1/°C – aumento da resistência com a temperatura (cobre e silício)
T_LIM_PADRAO = 85.0                # °C – premissa quando o manual não declara (Sinexcel declara 85 °C)
VIDA_DOBRA_C = 10.0                # °C – regra de Arrhenius para eletrolíticos/ventiladores
# v1.54.0 (banca 05 3.2): a regra "½ a cada 10 K" vale para capacitor ELETROLÍTICO (e, aproximadamente, rolamento de ventilador);
# o barramento CC do módulo pode ser de filme (sem dado do fabricante) – a vida relativa é INFORMATIVA, não critério de projeto
VIDA_NOTA = ("vida relativa informativa – regra de Arrhenius (½ a cada 10 K) de capacitor eletrolítico; o tipo do capacitor do "
             "barramento CC do módulo não é informado pelo fabricante (filme não segue esta regra)")
# v1.49.4 – sala → painel → módulo (premissas declaradas no relatório)
DT_SALA = {"ventilada": 5.0, "fechada": 10.0}   # °C acima do ar externo: ventilação forçada / sala fechada sem climatização
DT_PAINEL_PADRAO = 5.0             # °C do ar da sala à entrada dos módulos (painel com fluxo frente→trás vedado); Schaffner mostra até 10
T_REF_VIDA = 35.0                  # °C – interior de painel recomendado (Rittal); referência da vida relativa dos capacitores
REGRA_EU = dict(acima_c=40.0, pct_por_c=3.0, max_c=50.0,
                fonte="Schaffner Ecosine Sync e Danfoss AAF007: 100 % até 40 °C, −3 %/°C até 50 °C (manuais); ABB −3,5 %/°C; AccuSine −2 %/°C")


def dados(cat_fab: Dict[str, Any], m: Dict[str, Any], tensao_v: float) -> Dict[str, Any]:
    """Dados térmicos do módulo, com a origem de cada um (manual ou premissa)."""
    t = dict(cat_fab.get("termico") or {})
    t.update(m.get("termico") or {})
    I_n = float(m["corrente_a"])
    kva = math.sqrt(3) * tensao_v * I_n / 1000
    if m.get("perdas_w") or t.get("perdas_w"):
        P_n, f_p = float(m.get("perdas_w") or t["perdas_w"]), "manual"
    else:
        pct = float(m.get("perdas_pct") or cat_fab.get("perdas_pct") or 3.0)
        P_n, f_p = pct / 100 * kva * 1000, f"{pct:g} % de {kva:.0f} kVA (manual)" if (m.get("perdas_pct") or cat_fab.get("perdas_pct")) else "premissa 3 %"
    Ta_max = float((m.get("faixa_temperatura_c") or cat_fab.get("faixa_temperatura_c") or [None, 40])[1])
    T_lim = float(t.get("t_igbt_limite_c") or T_LIM_PADRAO)
    return dict(I_n=I_n, P_n=P_n, fonte_perdas=f_p, Ta_max=Ta_max, T_lim=T_lim,
                sw="SiC MOSFET" if str(m.get("tecnologia") or "IGBT") == "SiC" else "IGBT",     # v1.51.0: rótulo do semicondutor
                fonte_T_lim=t.get("fonte_t_igbt") or ("premissa (85 °C: valor publicado em manual de filtro ativo de mercado)" if not t.get("t_igbt_limite_c") else "manual"),
                limite_fabrica=t.get("limite_fabrica_pct"), fonte_limite=t.get("fonte_limite") or "não declarado no manual",
                parametro=t.get("parametro_limite") or "", t_alarme=t.get("t_alarme_c"), fonte_alarme=t.get("fonte_alarme") or "",
                derating_auto=t.get("derating_automatico") or cat_fab.get("derating_automatico") or "")


def _perdas(L, P_n, dT_igbt=0.0):
    k0, k1, k2 = K_PERDAS
    return P_n * (k0 + k1 * L + k2 * L * L * (1 + ALFA_R * dT_igbt))


def modelo(d: Dict[str, Any]) -> Dict[str, Any]:
    """Resistência térmica equivalente calibrada no ponto garantido (100 %, ambiente máximo → T_lim)."""
    Rth = (d["T_lim"] - d["Ta_max"]) / _perdas(1.0, d["P_n"], d["T_lim"] - 25)
    return dict(Rth=Rth)


def t_igbt(L, T_ar, d, mod) -> float:
    T = T_ar + mod["Rth"] * _perdas(L, d["P_n"])
    for _ in range(20):                                  # realimentação: perdas crescem com a temperatura
        T = T_ar + mod["Rth"] * _perdas(L, d["P_n"], T - 25)
    return T


def carga_max(T_ar, d, mod) -> float:
    """Maior carga (0–1,2) em que o IGBT fica no limite com o ar de entrada a T_ar."""
    lo, hi = 0.0, 1.2
    if t_igbt(0.0, T_ar, d, mod) >= d["T_lim"]:
        return 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_igbt(mid, T_ar, d, mod) < d["T_lim"] else (lo, mid)
    return lo


def analise(cat_fab, m, tensao_v, T_ar, limite_pct=None, I_por_modulo=None, base="conservador") -> Dict[str, Any]:
    """Tabela carga × temperatura do IGBT, corrente máxima × temperatura do ar e o ponto de operação.
    Dois modelos: (a) calibrado pelo manual (100 % no ambiente máximo = limite do IGBT); (b) calibrado por ponto MEDIDO no
    módulo real (catálogo: termico.ponto_campo). Vale o mais quente (conservador)."""
    d = dados(cat_fab, m, tensao_v)
    mods = {"manual": modelo(d)}
    pc = (dict(cat_fab.get("termico") or {}, **(m.get("termico") or {}))).get("ponto_campo")
    # v1.54.0 (banca 05 3.1): ponto medido num módulo IGBT não calibra módulo SiC (outra topologia, outras perdas e outro limite)
    _tec_m = str(m.get("tecnologia") or "IGBT").upper()
    if pc and str(pc.get("tecnologia") or "IGBT").upper() != _tec_m:
        pc = None
    if pc and pc.get("carga_pct") and pc.get("t_igbt_c"):
        mods["campo"] = modelo_campo(d, float(pc["carga_pct"]), float(pc["t_igbt_c"]), float(pc.get("t_amb_c") or 22))
        mods["campo"]["campo"].update(fonte=pc.get("fonte", ""), data=pc.get("data", ""), amb_premissa=not pc.get("t_amb_medido"))
    # v1.50.0: base "conservador" (padrão antigo) = o modelo mais quente; base "fabricante" = o declarado no manual (100 % até
    # Ta_max) – o ponto de campo vira SENSIBILIDADE (amb. e limite do IGBT são premissas) e é perguntado ao fabricante.
    usado = "manual" if base == "fabricante" else max(mods, key=lambda k: mods[k]["Rth"])
    mod = mods[usado]
    lim = float(limite_pct if limite_pct else (d["limite_fabrica"] or 100))
    tab = []
    for c in range(0, 101, 10):
        row = dict(carga_pct=c, I_a=d["I_n"] * c / 100, perdas_w=_perdas(c / 100, d["P_n"]))
        for k, mk in mods.items():
            row["T_" + k] = t_igbt(c / 100, T_ar, d, mk)
        row["vida_rel"] = 2 ** (-(t_igbt(c / 100, T_ar, d, mod) - t_igbt(0.8, T_ar, d, mod)) / VIDA_DOBRA_C)
        tab.append(row)
    curva = [dict(T_ar=Ta, **{"I_" + k: d["I_n"] * min(carga_max(Ta, d, mk), 1.0) for k, mk in mods.items()}) for Ta in range(20, 56, 5)]
    op = None
    if I_por_modulo is not None:
        Lop = min(I_por_modulo, d["I_n"] * lim / 100) / d["I_n"]
        T_op = t_igbt(Lop, T_ar, d, mod)
        op = dict(I=I_por_modulo, I_limitada=d["I_n"] * Lop, carga_pct=100 * Lop, T_igbt=T_op, folga_c=d["T_lim"] - T_op,
                  limitado=I_por_modulo > d["I_n"] * lim / 100 + 1e-6,
                  vida_rel_80=2 ** (-(T_op - t_igbt(0.8, T_ar, d, mod)) / VIDA_DOBRA_C))
    return dict(d=d, mods=mods, usado=usado, mod=mod, limite_pct=lim, I_limite=d["I_n"] * lim / 100, T_ar=T_ar, tabela=tab, vida_nota=VIDA_NOTA,
                curva=curva, op=op, I_max_T_ar=d["I_n"] * min(carga_max(T_ar, d, mod), 1.0),
                dT_80_100=t_igbt(1.0, T_ar, d, mod) - t_igbt(0.8, T_ar, d, mod), base=base,
                sens={k: dict(I_max_T_ar=d["I_n"] * min(carga_max(T_ar, d, mk), 1.0),
                              T_igbt_op=(t_igbt(op["carga_pct"] / 100, T_ar, d, mk) if op else None))
                      for k, mk in mods.items() if k != usado})


def fator_europeu(T_ar: float) -> float:
    """Redução linear dos fabricantes europeus (corrente admissível ÷ nominal) pela temperatura do ar de entrada."""
    r = REGRA_EU
    if T_ar <= r["acima_c"]:
        return 1.0
    if T_ar > r["max_c"]:
        return 0.0
    return 1 - r["pct_por_c"] / 100 * (T_ar - r["acima_c"])


def vida_ar(T_ar: float) -> float:
    """Vida relativa dos capacitores eletrolíticos e ventiladores pelo ar (1 = 35 °C); metade a cada +10 °C (Arrhenius)."""
    return 2 ** ((T_REF_VIDA - T_ar) / VIDA_DOBRA_C)


def t_ar_max(L: float, d: Dict[str, Any], mod: Dict[str, Any]) -> float:
    """Maior temperatura do ar na entrada do módulo em que, na carga L, o IGBT fica no limite."""
    lo, hi = -20.0, 80.0
    if t_igbt(L, lo, d, mod) > d["T_lim"]:
        return lo
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_igbt(L, mid, d, mod) <= d["T_lim"] else (lo, mid)
    return lo


def cenarios(a: Dict[str, Any], I_nec: float, n_sim: int, T_ext: float, T_clim: float, dT_painel: float) -> List[Dict[str, Any]]:
    """Sala climatizada / ventilada / fechada: ar no módulo, IGBT, corrente admissível (modelo do módulo e regra europeia),
    módulos ligados necessários, vida dos capacitores e calor a retirar da sala."""
    d, mod = a["d"], a["mod"]
    I_n = d["I_n"]
    L = min(I_nec / max(1, n_sim) / 0.98 / I_n, 1.0)
    out = []
    for sala, T_sala in (("climatizada", T_clim), ("ventilada", T_ext + DT_SALA["ventilada"]), ("fechada", T_ext + DT_SALA["fechada"])):
        T_ar = T_sala + dT_painel
        I_mod = I_n * min(carga_max(T_ar, d, mod), 1.0)
        f_eu = fator_europeu(T_ar)
        I_adm = min(I_mod, I_n * f_eu)
        n_nec = math.ceil(I_nec / (I_adm * 0.98)) if I_adm > 1 else None
        T_i = t_igbt(L, T_ar, d, mod)
        P = n_sim * _perdas(L, d["P_n"], T_i - 25)
        out.append(dict(sala=sala, T_sala=T_sala, T_ar=T_ar, carga_pct=100 * L, T_igbt=T_i, I_mod=I_mod, f_eu=f_eu,
                        I_eu=I_n * f_eu, I_adm=I_adm, n_nec=n_nec, vida=vida_ar(T_ar), P_kw=P / 1000,
                        ok=T_i <= d["T_lim"] and T_ar <= REGRA_EU["max_c"] and (n_nec is not None and n_nec <= n_sim)))
    return out


def modelo_campo(d: Dict[str, Any], carga_pct: float, T_igbt_med: float, T_amb: float) -> Dict[str, Any]:
    """Resistência térmica calibrada por um ponto MEDIDO no módulo real (IHM: carga, temperatura do IGBT, ambiente)."""
    L = carga_pct / 100
    Rth = (T_igbt_med - T_amb) / _perdas(L, d["P_n"], T_igbt_med - 25)
    return dict(Rth=Rth, campo=dict(carga_pct=carga_pct, T_igbt=T_igbt_med, T_amb=T_amb))
