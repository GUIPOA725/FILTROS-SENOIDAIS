"""v1.50.0 (REQ-ATV-020) – Clima do local e sala do filtro ativo ao longo do ANO (8760 h).

Engenheiro, 23/12/2026: "a sala é grande, não tem como ser climatizada; abrigada, pé-direito alto, que não reflete a temperatura
externa sem abrigo… não preciso reduzir 100 % a corrente harmônica, mas saber quanto a sala não climatizada impacta ao longo do ano".

Prática internacional seguida (e onde cada número entra):
  * clima de projeto: ano climático típico hora a hora (EPW TMYx, base das estações oficiais – no Brasil INMET/aeroporto) e os
    dados de projeto da ASHRAE Handbook Fundamentals cap. 14 (TBS 0,4 / 1 / 2 % do mês mais quente, extremo anual médio e desvio →
    período de retorno de n anos, fórmula de Gumbel da própria ASHRAE); no Brasil a NBR 16401-1 usa os mesmos dados;
  * painel: IEC 61439-1 §7.1.1 – ar ambiente médio 24 h ≤ 35 °C e máximo 40 °C; acima é "condição especial" (acordo com o
    fabricante); a corrente do módulo acima da faixa declarada é a CURVA DO FABRICANTE (pedida por escrito) – até lá vale o modelo
    térmico calibrado pelo manual (termico_ativo) e a regra típica publicada (100 % até 40 °C, −3 %/°C até 50 °C);
  * vida de capacitores eletrolíticos e ventiladores: Arrhenius (metade a cada +10 °C) INTEGRADA hora a hora no ano;
  * sala abrigada não climatizada (galpão/subestação grande, pé-direito alto): a temperatura do ar no ponto de tomada dos módulos
    segue o ar externo com ATRASO e AMORTECIMENTO (massa térmica – constante de tempo τ), mais o calor interno dividido pela
    ventilação (ΔT = Q / (ρ·cp·V̇)), mais o ganho de insolação pela cobertura; menos a estratificação quando a tomada de ar é baixa.
    τ, renovações de ar, ganho solar e estratificação são PREMISSAS até a calibração por registrador de temperatura (calibrar()).

O resultado é estatístico e honesto: horas do ano com o ar acima da faixa do fabricante, capacidade disponível hora a hora, horas
dentro da IEEE 519, TDD P95/máxima, mapa mês × hora e vida dos capacitores – não um número único de "pior caso".
"""
from __future__ import annotations

import csv
import glob
import math
import os
from typing import Any, Dict, List, Optional

RHO_CP = 1.2 * 1005.0          # J/(m³·K) – ar a ~20 °C, nível do mar
PASTA_CLIMA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "clima")

# premissas da sala abrigada (declaradas no relatório; calibrar com registrador)
SALA_PADRAO = dict(
    tau_h=4.0,               # h – constante de tempo térmica de sala grande de alvenaria/concreto (amortece o pico diário)
    trocas_h=4.0,            # renovações de ar por hora (ventilação natural por venezianas de subestação)
    dT_interno_c=3.0,        # °C – usado quando o volume da sala não é informado (calor interno ÷ ventilação)
    ganho_solar_c=2.0,       # °C a 1000 W/m² de radiação global horizontal (cobertura/paredes ao sol)
    estratificacao_c=0.0,    # °C – ar na tomada dos módulos (baixa) mais frio que a média da sala
    fracao_calor_filtro=1.0,  # 1 = o calor do filtro fica na sala; ~0,1 com exaustão por duto para fora
)


def p_de_pedido(ped) -> Dict[str, Any]:
    """Parâmetros da sala a partir do pedido (0 / negativo = premissa padrão)."""
    g = lambda k, d=0.0: float(getattr(ped, k, d) or 0)          # noqa: E731
    p = dict(volume_m3=g("sala_volume_m3"), estratificacao_c=g("sala_estratificacao_c"))
    if g("sala_trocas_h") > 0:
        p["trocas_h"] = g("sala_trocas_h")
    if g("sala_tau_h") > 0:
        p["tau_h"] = g("sala_tau_h")
    if float(getattr(ped, "sala_ganho_solar_c", -1.0) if getattr(ped, "sala_ganho_solar_c", None) is not None else -1.0) >= 0:
        p["ganho_solar_c"] = float(ped.sala_ganho_solar_c)
    if getattr(ped, "sala_exaustao_duto", False):
        p["fracao_calor_filtro"] = 0.1
    return p


# ------------------------------------------------------------------ arquivos de clima
def arquivos(pasta: str = PASTA_CLIMA) -> List[str]:
    return sorted(glob.glob(os.path.join(pasta, "*.epw")))


def achar(nome: str = "", pasta: str = PASTA_CLIMA) -> Optional[str]:
    """EPW pelo nome (cidade, estação ou caminho)."""
    if nome and os.path.isfile(nome):
        return nome
    fs = arquivos(pasta)
    if not fs:
        return None
    if not nome:
        return None
    n = nome.lower().replace(" ", ".")
    for f in fs:
        if n in os.path.basename(f).lower():
            return f
    return None


def ler_epw(arq: str) -> Dict[str, Any]:
    """Ano típico: listas de 8760 (mês, dia, hora 1–24, TBS °C, radiação global horizontal W/m²) + cabeçalho."""
    with open(arq, encoding="latin-1") as f:
        rows = list(csv.reader(f))
    loc = rows[0]
    dados = rows[8:]
    out = dict(arquivo=os.path.basename(arq), local=f"{loc[1].replace('.', ' ')} – {loc[2]} ({loc[3]})", lat=float(loc[6]), lon=float(loc[7]),
               alt_m=float(loc[9]), wmo=loc[5], mes=[], dia=[], hora=[], tbs=[], ghi=[], ur=[])
    for r in dados:
        out["mes"].append(int(r[1]))
        out["dia"].append(int(r[2]))
        out["hora"].append(int(r[3]))
        out["tbs"].append(float(r[6]))
        out["ur"].append(float(r[8]) if r[8] not in ("", "999") else float("nan"))       # EPW campo 9: umidade relativa (%)
        out["ghi"].append(max(0.0, float(r[13])) if r[13] not in ("", "9999") else 0.0)
    return out


DP_EXT_PREMISSA = 1.5   # K – desvio-padrão da máxima anual extrema: PREMISSA (sem fonte no .stat) – v1.54.0 (banca 05 2.1)


def ler_stat(arq_epw: str) -> Dict[str, Any]:
    """Dados de projeto ASHRAE do .stat que acompanha o EPW (resfriamento 0,4/1/2 %, amplitude diária, extremos anuais)."""
    st = os.path.splitext(arq_epw)[0] + ".stat"
    out: Dict[str, Any] = {}
    if not os.path.isfile(st):
        return out
    with open(st, encoding="latin-1") as f:
        ln = f.read().splitlines()
    so_arquivo = any("calculated from this weather source data" in l for l in ln)   # v1.50.0: estação sem tabela ASHRAE (ex.: Chapecó)
    for i, l in enumerate(ln):
        p = [x.strip() for x in l.strip().split("\t") if x.strip() != ""]
        if so_arquivo:      # formato "calculado do próprio arquivo": Cooling | mês | CDB 0,4 | 1 | 2 | CDP 0,4 | 1 | 2 | amplitude
            if p[:1] == ["Cooling"] and len(p) >= 9:
                out.update(mes_quente=int(float(p[1])), tbs_04=float(p[2]), tbs_1=float(p[3]), tbs_2=float(p[4]), amplitude_c=float(p[8]))
            if p[:1] == ["Heating"] and len(p) >= 4:
                out.update(mes_frio=int(float(p[1])), aq_996=float(p[2]), aq_99=float(p[3]))
            continue
        if p[:1] == ["Cooling"] and len(p) >= 8:
            out.update(mes_quente=int(float(p[1])), amplitude_c=float(p[2]), tbs_04=float(p[3]), tbs_1=float(p[5]), tbs_2=float(p[7]))
        if p[:1] == ["Extremes"] and len(p) >= 8:
            # v1.54.0 (banca 05 2.1): a linha "Extremes" do .stat traz Extreme Annual WS (3 colunas), Extreme Annual DB (mín., máx.)
            # e Extreme Annual WB (mín., máx.) – NÃO traz o desvio-padrão dos extremos anuais (antes p[6] = TBU mínima era lido como
            # desvio). O desvio fica como PREMISSA declarada (DP_EXT_PREMISSA) até a tabela do ASHRAE Handbook da estação.
            out.update(ext_max_media=float(p[5]), ext_min_media=float(p[4]), ext_wb_min=float(p[6]),
                       ext_wb_max=float(p[7]) if len(p) > 7 else None,
                       ext_max_dp=DP_EXT_PREMISSA, ext_max_dp_premissa=True,
                       ext_max_dp_fonte=(f"PREMISSA {DP_EXT_PREMISSA:g} K – o arquivo .stat não traz o desvio-padrão dos extremos "
                                         "anuais (confirmar na tabela do ASHRAE Handbook da estação)"))
        if p[:1] == ["Heating"] and len(p) >= 4:
            out.update(mes_frio=int(float(p[1])), aq_996=float(p[2]), aq_99=float(p[3]))
        if "ASHRAE Handbook" in l:
            out["fonte"] = l.strip().lstrip("- ").strip()
    if so_arquivo and out:
        out["fonte"] = "calculado só do ano típico TMYx da estação (a estação não tem tabela do ASHRAE Handbook; sem extremos de retorno)"
        out["so_arquivo"] = True
    if "ext_max_media" in out:
        for n in (5, 10, 20, 50):
            out[f"ext_{n}anos"] = retorno(out["ext_max_media"], out["ext_max_dp"], n)
    return out


def retorno(media: float, dp: float, n: int) -> float:
    """Máxima anual de período de retorno n anos (ASHRAE Fundamentals cap. 14, Gumbel): T = M + I·F."""
    F = -math.sqrt(6) / math.pi * (0.5772 + math.log(math.log(n / (n - 1))))
    return media + dp * F


# ------------------------------------------------------------------ sala
def sala_horaria(clima: Dict[str, Any], tipo: str, p: Dict[str, Any], q_interno_w: List[float], q_ref_w: float = 0.0) -> List[float]:
    """Temperatura do ar na TOMADA dos módulos (antes do painel), hora a hora.
    climatizada: setpoint; abrigada: 1ª ordem (τ) sobre ar externo + calor interno/ventilação + insolação − estratificação;
    ventilada/fechada (compatibilidade v1.49.4): ar externo + 5 / + 10 °C."""
    tbs, ghi = clima["tbs"], clima["ghi"]
    n = len(tbs)
    if tipo == "climatizada":
        return [float(p.get("setpoint_c", 25.0))] * n
    if tipo in ("ventilada", "fechada"):
        d = 5.0 if tipo == "ventilada" else 10.0
        return [t + d for t in tbs]
    vol = float(p.get("volume_m3") or 0)
    vaz = vol * float(p.get("trocas_h") or SALA_PADRAO["trocas_h"]) / 3600.0      # m³/s
    tau = max(0.01, float(p.get("tau_h") if p.get("tau_h") is not None else SALA_PADRAO["tau_h"]))
    gs = float(p.get("ganho_solar_c") if p.get("ganho_solar_c") is not None else SALA_PADRAO["ganho_solar_c"])
    es = float(p.get("estratificacao_c") if p.get("estratificacao_c") is not None else SALA_PADRAO["estratificacao_c"])
    dTi_fixo = float(p.get("dT_interno_c") if p.get("dT_interno_c") is not None else SALA_PADRAO["dT_interno_c"])
    a = 1 - math.exp(-1.0 / tau)
    # partida em regime: média das primeiras 48 h
    T = sum(tbs[:48]) / 48
    out = []
    for k in range(2):                       # 2 voltas para sair do transitório inicial (ano "circular")
        out = []
        for i in range(n):
            # sem volume: ΔT fixo (premissa) para o calor de referência (filtro a plena carga, todo na sala) – escala com o calor
            dTi = (q_interno_w[i] / (RHO_CP * vaz)) if vaz > 0 else dTi_fixo * (q_interno_w[i] / q_ref_w if q_ref_w > 0 else 1.0)
            Teq = tbs[i] + dTi + gs * ghi[i] / 1000.0
            T = T + a * (Teq - T)
            out.append(T - es)
    return out


# v1.54.0 (banca 05 2.2): premissas do modelo da sala DECLARADAS e sensibilidade do pico de temperatura a cada uma
PREMISSAS_SALA = [
    ("volume_m3", "volume da sala", "m³", "informado no pedido; sem volume, usa ΔT interno fixo (PREMISSA)"),
    ("trocas_h", "renovações de ar por hora", "1/h", "PREMISSA – ventilação natural por venezianas (medir ou calcular pela área livre)"),
    ("tau_h", "constante de tempo térmica da sala", "h", "PREMISSA – sala de alvenaria/concreto; calibrar com registrador"),
    ("ganho_solar_c", "ganho solar a 1000 W/m²", "°C", "PREMISSA – depende da cobertura e das paredes ao sol"),
    ("dT_interno_c", "elevação do ar pelo calor interno (sem volume)", "°C", "PREMISSA – calor interno ÷ ventilação"),
    ("estratificacao_c", "estratificação na tomada dos módulos", "°C", "PREMISSA (0 = conservador)"),
    ("q_outros_w", "perdas de outros equipamentos na sala (trafo, QGBT)", "W",
     "NÃO incluídas, salvo se informadas no pedido – incluir se estiverem no mesmo ambiente"),
]


def premissas_sala(p: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Lista das premissas do modelo da sala com o valor usado (para o relatório)."""
    pp = dict(SALA_PADRAO, **{k: v for k, v in (p or {}).items() if v is not None})
    return [dict(chave=k, nome=n, unid=u, valor=pp.get(k), fonte=f) for k, n, u, f in PREMISSAS_SALA]


def sensibilidade_sala(clima: Dict[str, Any], p: Dict[str, Any], q_interno_w: List[float], q_ref_w: float = 0.0,
                       tipo: str = "abrigada") -> List[Dict[str, Any]]:
    """Pico anual do ar na tomada dos módulos variando UMA premissa por vez (½× e 2× para τ e renovações; ±50 % para ganho solar e
    ΔT interno). Devolve [dict(premissa, valor, T_max, dT)] com dT em relação ao caso base."""
    base = max(sala_horaria(clima, tipo, p, q_interno_w, q_ref_w))
    pp = dict(SALA_PADRAO, **{k: v for k, v in (p or {}).items() if v is not None})
    out = [dict(premissa="caso base", valor=None, T_max=base, dT=0.0)]
    for k, fs in (("tau_h", (0.5, 2.0)), ("trocas_h", (0.5, 2.0)), ("ganho_solar_c", (0.5, 1.5)), ("dT_interno_c", (0.5, 1.5))):
        if k == "trocas_h" and not float(pp.get("volume_m3") or 0):
            continue                                   # sem volume as renovações não entram no modelo
        if k == "dT_interno_c" and float(pp.get("volume_m3") or 0):
            continue                                   # com volume o ΔT interno sai do balanço
        for f in fs:
            q = dict(pp, **{k: float(pp[k]) * f})
            T = max(sala_horaria(clima, tipo, q, q_interno_w, q_ref_w))
            out.append(dict(premissa=k, valor=q[k], T_max=T, dT=T - base))
    return out


def calibrar(t_ext: List[float], t_sala: List[float]) -> Dict[str, float]:
    """Ajusta τ (h) e o acréscimo médio (°C) da sala a partir de um registro horário simultâneo (registrador × ar externo)."""
    melhor = None
    for tau in [x / 2 for x in range(1, 49)]:
        a = 1 - math.exp(-1.0 / tau)
        T = t_sala[0]
        sim = []
        for te in t_ext:
            T = T + a * (te - T)
            sim.append(T)
        off = sum(s - m for s, m in zip(t_sala, sim)) / len(sim)
        rms = math.sqrt(sum((m - s - off) ** 2 for s, m in zip(sim, t_sala)) / len(sim))
        if melhor is None or rms < melhor["rms_c"]:
            melhor = dict(tau_h=tau, dT_c=off, rms_c=rms)
    return melhor


# ------------------------------------------------------------------ carga × temperatura
def fator_carga(t_ext: float, modo: str, t_min: float = 15.0, f_min: float = 0.3, t_max: float = 33.0) -> float:
    """Fração da carga de projeto. 'constante' = 1 (conservador). 'chiller' = carga de resfriamento cresce com o ar externo
    (PREMISSA linear f_min em t_min → 100 % em t_max; substituir pela curva medida)."""
    if modo != "chiller":
        return 1.0
    if t_ext <= t_min:
        return f_min
    if t_ext >= t_max:
        return 1.0
    return f_min + (1 - f_min) * (t_ext - t_min) / (t_max - t_min)


# ------------------------------------------------------------------ simulação anual
def anual(clima: Dict[str, Any], a_term: Dict[str, Any], I_nec: float, n_sim: int, thdi_sem: float, thdi_com: float,
          sala: str, p_sala: Dict[str, Any], dT_painel: float, carga: str = "constante", alvo_tdd: float = 8.0,
          perdas_sala_w: float = 0.0, t_max_carga: Optional[float] = None) -> Dict[str, Any]:
    """Hora a hora: ar externo → tomada → entrada do módulo → corrente admissível (modelo térmico ∩ regra típica) → compensação
    entregue → THDi/TDD da rede (interpolação linear entre o caso SEM e COM filtro do ATP – estimativa) → vida dos capacitores."""
    from . import termico_ativo as TM
    d, mod = a_term["d"], a_term["mod"]
    In = d["I_n"]
    tbs = clima["tbs"]
    n = len(tbs)
    tmc = t_max_carga if t_max_carga is not None else 33.0
    f = [fator_carga(t, carga, t_max=tmc) for t in tbs]
    # calor do filtro na sala (perdas na carga do instante) + outros equipamentos
    fr = float(p_sala.get("fracao_calor_filtro") if p_sala.get("fracao_calor_filtro") is not None else SALA_PADRAO["fracao_calor_filtro"])
    q = []
    for i in range(n):
        L = min(I_nec * f[i] / max(1, n_sim) / 0.98 / In, 1.0)
        q.append(fr * n_sim * TM._perdas(L, d["P_n"]) + perdas_sala_w)
    q_ref = n_sim * TM._perdas(min(I_nec / max(1, n_sim) / 0.98 / In, 1.0), d["P_n"]) + perdas_sala_w
    t_sala = sala_horaria(clima, sala, p_sala, q, q_ref)
    cache: Dict[int, float] = {}

    def i_adm(T_ar):
        k = int(round(T_ar * 2))
        if k not in cache:
            Ta = k / 2
            cache[k] = min(In * min(TM.carga_max(Ta, d, mod), 1.0), In * TM.fator_europeu(Ta))
        return cache[k]
    hs = []
    for i in range(n):
        T_ar = t_sala[i] + dT_painel
        disp = n_sim * i_adm(T_ar) * 0.98
        nec = I_nec * f[i]
        c = 1.0 if nec <= 0 else min(1.0, disp / nec)
        thd = thdi_sem - c * (thdi_sem - thdi_com)                # THDi da rede na carga do instante (sem filtro → com filtro)
        tdd = thd * f[i]                                          # TDD = Ih / IL (IL = demanda máxima de projeto)
        hs.append(dict(T_ext=tbs[i], T_sala=t_sala[i], T_ar=T_ar, f=f[i], disp=disp, nec=nec, cob=c, tdd=tdd, thd=thd,
                       fora=T_ar > d["Ta_max"]))
    srt = sorted(x["tdd"] for x in hs)
    p95 = srt[int(0.95 * (n - 1))]
    vida = 1.0 / (sum(2 ** ((x["T_ar"] - TM.T_REF_VIDA) / TM.VIDA_DOBRA_C) for x in hs) / n)   # × vida a 35 °C constante
    mapa = [[0.0] * 24 for _ in range(12)]
    cont = [[0] * 24 for _ in range(12)]
    for i, x in enumerate(hs):
        m, h = clima["mes"][i] - 1, clima["hora"][i] - 1
        mapa[m][h] += min(1.0, x["disp"] / (n_sim * In * 0.98))
        cont[m][h] += 1
    mapa = [[mapa[m][h] / max(1, cont[m][h]) * 100 for h in range(24)] for m in range(12)]
    pior = max(hs, key=lambda x: x["tdd"])
    return dict(horas=hs, n=n, sala=sala, carga=carga, p_sala=dict(SALA_PADRAO, **{k: v for k, v in p_sala.items() if v is not None}),
                dT_painel=dT_painel, I_nec=I_nec, n_sim=n_sim, In=In, thdi_sem=thdi_sem, thdi_com=thdi_com, alvo=alvo_tdd,
                h_fora=sum(x["fora"] for x in hs), h_limitado=sum(x["cob"] < 0.999 for x in hs),
                h_atende=sum(x["tdd"] <= alvo_tdd + 1e-9 for x in hs), tdd_p95=p95, tdd_max=pior["tdd"], pior=pior,
                T_ar_max=max(x["T_ar"] for x in hs), T_sala_max=max(x["T_sala"] for x in hs), T_ext_max=max(tbs), T_ext_min=min(tbs),
                meses_fora=sorted({clima["mes"][i] for i, x in enumerate(hs) if x["fora"]}),
                mes_tmin=clima["mes"][min(range(n), key=lambda i: tbs[i])], mes_tmax=clima["mes"][max(range(n), key=lambda i: tbs[i])],
                ur_inverno=_media([clima["ur"][i] for i in range(n) if clima["mes"][i] in (6, 7, 8)]) if clima.get("ur") else None,
                ur_verao=_media([clima["ur"][i] for i in range(n) if clima["mes"][i] in (12, 1, 2)]) if clima.get("ur") else None,
                T_ar_min=min(x["T_ar"] for x in hs), T_sala_min=min(x["T_sala"] for x in hs),
                T_ar_p99=sorted(x["T_ar"] for x in hs)[int(0.99 * (n - 1))], cob_min=min(x["cob"] for x in hs),
                vida_rel=vida, mapa_cap=mapa, Ta_max=d["Ta_max"], perdas_sala_w=perdas_sala_w)


def comparar_salas(clima, a_term, I_nec, n_sim, thdi_sem, thdi_com, p_sala, dT_painel, alvo, perdas_sala_w=0.0, t_max_carga=None,
                   setpoint_c=25.0, extremo_c=None) -> Dict[str, Dict[str, Any]]:
    """Climatizada × abrigada × abrigada com exaustão por duto × ventilada (ar externo + 5 °C), carga constante e carga que
    acompanha a temperatura (chiller) – o engenheiro vê quanto cada escolha vale ao longo do ano."""
    out = {}
    base = dict(p_sala)
    var = [("climatizada", "climatizada", dict(base, setpoint_c=setpoint_c)), ("abrigada", "abrigada", base),
           ("abrigada_duto", "abrigada", dict(base, fracao_calor_filtro=0.1)), ("ventilada", "ventilada", base)]
    for nome, tipo, ps in var:
        for cg in ("constante", "chiller"):
            out[f"{nome}|{cg}"] = anual(clima, a_term, I_nec, n_sim, thdi_sem, thdi_com, tipo, ps, dT_painel, cg, alvo, perdas_sala_w, t_max_carga)
    if extremo_c:                     # v1.50.0: ano estressado = ano típico + (máxima de retorno de 20 anos − máxima do ano típico)
        dlt = float(extremo_c) - max(clima["tbs"])
        if dlt > 0:
            cl20 = dict(clima, tbs=[t + dlt for t in clima["tbs"]])
            for nome, tipo in (("abrigada_20a", "abrigada"), ("ventilada_20a", "ventilada")):
                r_ = anual(cl20, a_term, I_nec, n_sim, thdi_sem, thdi_com, tipo, base, dT_painel, "constante", alvo, perdas_sala_w, t_max_carga)
                r_["delta_extremo_c"] = dlt
                out[f"{nome}|constante"] = r_
    return out


def _media(v):
    v = [x for x in v if x == x]
    return sum(v) / len(v) if v else None


def resumo(an: Dict[str, Any]) -> Dict[str, Any]:
    """Linha de tabela (sem as 8760 horas)."""
    return {k: v for k, v in an.items() if k not in ("horas", "mapa_cap", "pior")} | dict(
        pior_mes=None if not an.get("pior") else an["pior"]["T_ext"])


# ------------------------------------------------------------------ gráficos
def grafico(an: Dict[str, Any], clima: Dict[str, Any], arq_png: str, lang: str = "pt") -> str:
    """3 painéis: (1) máxima diária do ar externo, da sala e da entrada do módulo; (2) mapa mês × hora da capacidade disponível;
    (3) curva de duração da TDD da rede com e sem limitação térmica."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    T = (lambda pt, en: en if lang == "en" else pt)
    hs = an["horas"]
    nd = len(hs) // 24
    dmax = lambda k: [max(x[k] for x in hs[i * 24:(i + 1) * 24]) for i in range(nd)]
    fig = plt.figure(figsize=(14, 4.6))
    ax1 = fig.add_subplot(1, 3, 1)
    ax1.plot(dmax("T_ext"), lw=0.8, color="#888888", label=T("ar externo", "outdoor air"))
    ax1.plot(dmax("T_sala"), lw=0.9, color="#c86428", label=T("sala (tomada de ar)", "room (air intake)"))
    ax1.plot(dmax("T_ar"), lw=0.9, color="#b01010", label=T("entrada do módulo", "module inlet"))
    ax1.axhline(an["Ta_max"], color="k", ls="--", lw=0.8)
    ax1.text(5, an["Ta_max"] + 0.4, T(f"fabricante: até {an['Ta_max']:g} °C", f"manufacturer: up to {an['Ta_max']:g} °C"), fontsize=7)
    ax1.set_xlabel(T("dia do ano", "day of year"))
    ax1.set_ylabel(T("máxima diária (°C)", "daily maximum (°C)"))
    ax1.legend(fontsize=7, loc="lower center")
    ax1.grid(alpha=0.3)
    ax2 = fig.add_subplot(1, 3, 2)
    im = ax2.imshow(np.array(an["mapa_cap"]), aspect="auto", cmap="RdYlGn", vmin=50, vmax=100, origin="upper")
    ax2.set_yticks(range(12))
    ax2.set_yticklabels(T("jan fev mar abr mai jun jul ago set out nov dez", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(), fontsize=7)
    ax2.set_xticks(range(0, 24, 3))
    ax2.set_xticklabels([f"{h}h" for h in range(1, 25, 3)], fontsize=7)
    ax2.set_title(T("capacidade disponível dos módulos (% do nominal)", "available module capacity (% of rating)"), fontsize=8)
    fig.colorbar(im, ax=ax2, fraction=0.046)
    ax3 = fig.add_subplot(1, 3, 3)
    srt = sorted((x["tdd"] for x in hs), reverse=True)
    ax3.plot(np.arange(len(srt)), srt, color="#b01010", lw=1.2, label=T("TDD com o filtro (ano)", "TDD with the filter (year)"))
    ax3.axhline(an["alvo"], color="k", ls="--", lw=0.8)
    ax3.text(len(srt) * 0.55, an["alvo"] + 0.3, T(f"limite {an['alvo']:g} %", f"limit {an['alvo']:g} %"), fontsize=7)
    ax3.set_xlabel(T("horas do ano (ordenadas)", "hours of the year (sorted)"))
    ax3.set_ylabel("TDD (%)")
    ax3.grid(alpha=0.3)
    ax3.legend(fontsize=7)
    _sl = {"climatizada": ("climatizada", "air-conditioned"), "abrigada": ("abrigada não climatizada", "sheltered, not air-conditioned"),
           "ventilada": ("ventilada", "ventilated"), "fechada": ("fechada", "closed")}.get(an["sala"], (an["sala"], an["sala"]))
    _cg = ("constante", "constant") if an["carga"] == "constante" else ("acompanha a temperatura (chiller)", "follows temperature (chiller)")
    fig.suptitle(T(f"Ano típico {clima['local']} – sala {_sl[0]}, carga {_cg[0]}",
                   f"Typical year {clima['local']} – room: {_sl[1]}, load: {_cg[1]}"), fontsize=9)
    fig.tight_layout()
    fig.savefig(arq_png, dpi=150)
    plt.close(fig)
    return arq_png
