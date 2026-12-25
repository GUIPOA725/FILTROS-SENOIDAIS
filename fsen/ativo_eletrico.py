"""Cálculos elétricos do painel de filtro ativo AHF/SVG (v1.46.0) – memória de cálculo para o projeto executivo.

Fonte única para o esquema de força/comando/medição (fsen/eplan/ativo_qet.py), o memorial e a lista de material.
Cada item devolve (grandeza, valor, critério, norma, status) para o memorial e o RESUMO, e os números usados nos desenhos.

Normas (o projeto segue a IEC; a NBR equivalente vale no Brasil):
  - Curto-circuito: IEC 60909-0 (Ik3, κ, ip); disjuntores IEC 60947-2 (Icu, Icm = n·Icu tab. 2); conjunto IEC/NBR IEC 61439-1/2
    (Icw, Ipk, §10.11); altitude ≤ 2000 m sem redução (IEC 61439-1 §7.1.4, IEC 60947-1 §6.1.3).
  - Cabos de campo: IEC 60364-5-52 / NBR 5410 (tab. B.52.13 = NBR 5410 tab. 39, método F; FCT tab. B.52.14 = NBR tab. 40;
    FCA tab. B.52.20 = NBR tab. 42), coordenação IB ≤ In ≤ Iz e I2 ≤ 1,45·Iz (IEC 60364-4-43 §433.1), curto adiabático
    S ≥ √(I²t)/k (IEC 60364-4-43 §434.5.2, k = 143 Cu/XLPE), PE pela IEC 60364-5-54 tab. 54.2 (NBR 5410 tab. 58), queda ≤ 2 %
    no alimentador do filtro (critério Electric; NBR 5410 §6.2.7 admite 7 % no total).
  - Efeito pelicular das correntes harmônicas: IEC 60287-1-1 §2.1.2 (ys por ordem); o fabricante pede "aumentar uma bitola".
  - Fiação interna: NBR IEC 61439-1 Anexo H (fsen/fiacao_iec61439.py).
  - TC: IEC 61869-2 (classe 0,5, FS, carga nominal ≥ carga real; Ith/Idyn ≥ curto da barra).
"""
import math

RAIZ3 = math.sqrt(3)
RHO20 = 0.017241          # Ω·mm²/m cobre recozido 20 °C (IEC 60228)
ALFA = 0.00393
X_CABO_OHM_KM = 0.08      # reatância de cabo unipolar em trifólio (típica, 0,6/1 kV)
K_CU_XLPE = 143           # IEC 60364-5-54 tab. A.54.2 – Cu, isolação XLPE/EPR 90 → 250 °C
T_CURTO_MONTANTE_S = 0.05   # v1.53.2 (REQ-ATV-037, decisão do engenheiro): curto eliminado no INSTANTÂNEO do disjuntor a montante –
#   IEEE 1584 (tempo de abertura de disjuntor BT de potência com disparo integral ≈ 3 ciclos); PREMISSA até o I²t/curva do catálogo
#   (IEC 60364-4-43 §434.5.2: abaixo de 0,1 s vale o I²t de passagem do fabricante); exige falta ≥ Ii e curto retardado desligado
T_CURTO_S = 0.02          # tempo de passagem conservador para MCCB limitador (½ ciclo + arco); a curva I²t real reduz
SECOES = (16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300)
# IEC 60364-5-52 tab. B.52.13 (NBR 5410 tab. 39) – Cu, XLPE/EPR 90 °C, ar 30 °C, método F, unipolares em trifólio, 3 carregados
IZ_F_TRIFOLIO = {16: 104, 25: 135, 35: 169, 50: 207, 70: 268, 95: 328, 120: 383, 150: 444, 185: 510, 240: 607, 300: 703}
# tab. B.52.14 (NBR tab. 40) – XLPE/EPR, temperatura ambiente
FCT_XLPE = {25: 1.04, 30: 1.00, 35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82, 55: 0.76, 60: 0.71}
# tab. B.52.20 ref. 4 (NBR tab. 42) – circuitos em camada única em bandeja perfurada
FCA_BANDEJA = {1: 1.00, 2: 0.88, 3: 0.82, 4: 0.77, 5: 0.75, 6: 0.73, 7: 0.73, 8: 0.72, 9: 0.72}
METODOS = {"F": "bandeja perfurada / leito, cabos unipolares em trifólio (método F)"}
DT_ZONA_GERAIS = 5.0     # K acima do ar da sala na zona dos gerais/barramento (entrada de ar frio) – PREMISSA (v1.53.1, I6)
K_DJ_POR_K = 0.01        # redução conservadora do disjuntor por K acima de 40 °C – PREMISSA até a curva do catálogo
T_BARRA_MAX, T_BARRA_REF = 65.0, 50.0   # DIN 43671: barra a 65 °C; tabela BARRAS do painel já com ar interno 50 °C
N_ICM = ((50, 2.2), (20, 2.1), (10, 2.0), (6, 1.7), (0, 1.5))   # IEC 60947-2 tab. 2: n = Icm/Icu
# v1.49.6 – painel com UM disjuntor geral (sem disjuntor por módulo): suportabilidade ao curto de barramento, ramais e arco.
# Tempo de eliminação pelo disparo instantâneo (tempos típicos de abertura usados com a IEEE 1584-2018): disjuntor caixa moldada BT 1,5 ciclo; disjuntor aberto
# (ACB) 3 ciclos. Só vale se a corrente de falta (inclusive a de ARCO) passar do ajuste Ii – a tolerância do disparo é ± 20 %
# (IEC 60947-2 §8.3.3.1.2), por isso Ii ≤ I_arco_reduzida / 1,2.
CICLOS_GERAL = {"MCCB": 1.5, "ACB": 3.0}
TOL_II = 1.2
# Barra de cobre nu (IEC 60364-5-54 Anexo A: k = 226·√ln((234,5 + θf)/(234,5 + θi)) para Cu; θi 90 °C em regime,
# θf 200 °C = máximo recomendado para Cu nu durante o curto (IEC 60865-1 §6)
K_CU_NU = 226 * math.sqrt(math.log((234.5 + 200) / (234.5 + 90)))
# Esforço eletrodinâmico (IEC 60865-1 §5.2–5.4): F = μ0/2π·(√3/2)·ip²·l/a (fase central, trifásico); σ = Vσ·Vr·β·F·l/(8·Z)
# β = 0,73 (viga contínua, ≥ 3 vãos), Vσ·Vr = 1 (sem religamento), limite q·Rp0,2 com q = 1,5 (seção retangular).
# Rp0,2 do cobre: PREMISSA 180 N/mm² (Cu-ETP R240 meio-duro, EN 13601) – confirmar com o fornecedor da barra.
BETA_VIGA = 0.73
Q_RET = 1.5
RP02_CU = 180.0
ALFA_APOIO = 1.1          # força no apoio intermediário (IEC 60865-1 §5.4, viga contínua)
VAO_ISOL_MM = 300.0       # vão máximo entre isoladores do barramento vertical (desenho 3D, painel3d_ativo)
MARGEM_SIGMA = 0.90      # v1.53.1 (auditoria 5): σ ≤ 90 % do limite na escolha do vão (critério Electric – evita passar no limite)
VAOS_ISOL_MM = (300.0, 250.0, 200.0, 150.0, 100.0)   # v1.53.1: o cálculo escolhe o MAIOR vão que passa (σ ∝ l², F ∝ l)
PASSO_FASES_MM = {3: 35.0, 4: 24.0}   # v1.53.2 (REQ-PNL-035): 3 fases a 35 mm = espessura 10 + ferragem da derivação 15 + isolação 8 +
#   margem 2 (antes 30 mm: a derivação aparafusada deixava < 8 mm até a outra fase)
FERRAGEM_DERIV_MM = 15.0   # v1.53.2 (auditoria do executivo, decisão do engenheiro 25/12/2026 – opção a): pino M8 × 25 prensado de cabeça
#   embutida (cabeça rente na face oposta; ponta 25 − 10 = 15 mm acima da face do terminal) > terminal 70 mm² furo M8 (palma ≤ 4 mm,
#   PREMISSA) + porca flangeada serrilhada DIN 6923 M8 (m = 8 mm) = 12 mm. A 1ª versão (M10 + arruelas, 12 mm) somava errado: ≈ 20 mm.
TORQUE_DERIV_NM = 20.0     # M8 em barra de cobre – DIN 43673 (M8 20 N·m, a mesma tabela do M10 40 N·m já usada no projeto)
DIST_ISOL_MM = 8.0         # NBR IEC 61439-1 tab. 1, Uimp 8 kV
PASSO_FASES_MM_ANT = 30.0   # centro a centro das barras verticais (= desenho 3D); faces largas voltadas uma para a outra


def _tab(t, x):
    ks = sorted(t)
    for k in ks:
        if x <= k:
            return t[k]
    return t[ks[-1]]


def _f(x, n=1):
    return f"{float(x):.{n}f}".replace(".", ",")


def rdc_ohm_m(secao, T=90.0):
    return RHO20 / secao * (1 + ALFA * (T - 20))


def ys_pelicular(secao, f_hz, T=90.0):
    """Fator de efeito pelicular ys (IEC 60287-1-1 §2.1.2), condutor redondo encordoado (ks = 1)."""
    r = rdc_ohm_m(secao, T)
    xs2 = 8 * math.pi * f_hz / r * 1e-7
    xs = math.sqrt(xs2)
    if xs <= 2.8:
        return xs ** 4 / (192 + 0.8 * xs ** 4)
    if xs <= 3.8:
        return -0.136 - 0.0177 * xs + 0.0563 * xs ** 2
    return 0.354 * xs - 0.733


def fator_harmonicas(secao, espectro, f1):
    """Fator de aquecimento do cabo pela corrente harmônica: √(Σ (Ih/I)²·(1+ys_h)/(1+ys_1)). espectro: {ordem: A}."""
    tot = math.sqrt(sum(v * v for v in espectro.values())) or 1.0
    y1 = ys_pelicular(secao, f1)
    k = math.sqrt(sum((v / tot) ** 2 * (1 + ys_pelicular(secao, h * f1)) / (1 + y1) for h, v in espectro.items()))
    return max(k, 1.0)


def espectro_filtro(res, tipo="ahf"):
    """Corrente que o filtro entrega, por ordem (A) – a corrente que passa nos cabos do painel. SVG: fundamental reativa."""
    nec = res.get("necessidade") or {}
    out = {}
    for k in ("comp", "harm_res"):
        d = nec.get(k)
        if isinstance(d, dict) and d:
            try:
                out = {int(h): float(v if not isinstance(v, dict) else v.get("I", 0)) for h, v in d.items() if int(float(h)) > 1}
            except (TypeError, ValueError):
                out = {}
            out = {h: v for h, v in out.items() if v > 0}
            if out:
                break
    if tipo == "svg":
        out = {}
    elif not out:
        h = (res.get("carga") or {}).get("harm") or {}
        out = {int(k): float(v) for k, v in h.items() if float(v) > 0} if isinstance(h, dict) else {}
    iq = float(nec.get("I_q") or 0) + float(nec.get("I_d") or 0)
    if iq > 0:
        out[1] = iq
    return out or {1: 1.0}


def kappa(R_X):
    return 1.02 + 0.98 * math.exp(-3 * R_X)


def icm(icu):
    n = next(v for lim, v in N_ICM if icu > lim) if icu > 0 else 1.5
    return n * icu


def cabo_campo(I_B, In_prot, L_m, V, T_amb, espectro, f1, n_circ_bandeja=1, dU_max=2.0, cosphi=0.2, Ik_ka=0.0, t_cc_s=T_CURTO_S):
    """Alimentador QGBT → gabinete: menor (n paralelos × seção ≤ 240) que passa em TODOS os critérios."""
    fct = _tab(FCT_XLPE, T_amb)
    for npar in range(1, 7):
        fca = _tab(FCA_BANDEJA, npar * n_circ_bandeja)
        for s in SECOES:
            if s > 240:
                continue
            kh = fator_harmonicas(s, espectro, f1)
            Iz = npar * IZ_F_TRIFOLIO[s] * fct * fca / kh
            if not (Iz >= In_prot and I_B <= In_prot):
                continue
            R = rdc_ohm_m(s) * (1 + ys_pelicular(s, f1)) * L_m / npar
            X = X_CABO_OHM_KM / 1000 * L_m / npar
            sinphi = math.sqrt(max(0.0, 1 - cosphi ** 2))
            dU = RAIZ3 * I_B * (R * cosphi + X * sinphi) / V * 100
            if dU > dU_max:
                continue
            s_cc = Ik_ka * 1000 * math.sqrt(t_cc_s) / K_CU_XLPE / npar
            if s < s_cc:
                continue
            st_ = npar * s                                          # IEC 60364-5-54 tab. 54.2 pela seção TOTAL da fase
            # v1.53.2 (REQ-ATV-037): PE pelo CÁLCULO (IEC 60364-5-54 §543.1.2, S = √(I²t)/k, k 176 PE isolado XLPE) quando há Ik;
            # a tab. 54.2 (S/2) é o método alternativo da §543.1.1 – a norma pede um OU outro, não o maior dos dois
            spe_req = (max(Ik_ka * 1000 * math.sqrt(t_cc_s) / 176, 16 if st_ > 16 else st_) if Ik_ka > 0 else
                       (st_ if st_ <= 16 else 16 if st_ <= 35 else st_ / 2))
            n_pe = 1 if spe_req <= 240 else 2
            spe = min((x for x in SECOES if x >= spe_req / n_pe), default=240)
            return dict(paralelos=npar, secao=s, Iz=round(Iz), I0=IZ_F_TRIFOLIO[s], FCT=fct, FCA=fca, kh=round(kh, 3),
                        dU_pct=round(dU, 2), R_ohm=R, X_ohm=X, S_cc_min=round(s_cc, 1), pe=spe, n_pe=n_pe, L_m=L_m,
                        texto=f"{npar} × {s} mm² Cu 0,6/1 kV XLPE 90 °C por fase + PE {(str(n_pe) + ' × ') if n_pe > 1 else ''}{spe:g} mm² "
                              f"({METODOS['F']})")
    return dict(paralelos=6, secao=240, Iz=0, I0=IZ_F_TRIFOLIO[240], FCT=fct, FCA=_tab(FCA_BANDEJA, 6), kh=1, dU_pct=99, R_ohm=0,
                X_ohm=0, S_cc_min=0, pe=120, n_pe=2, L_m=L_m, texto="SEM SOLUÇÃO até 6 × 240 mm² – dividir o alimentador")


def calcular(ped, res, pn):
    """Memória de cálculo elétrica completa. Devolve dict(itens=[...], gabinetes=[...], tc=..., curto=..., comando=...)."""
    from . import painel_ativo as PA, fiacao_iec61439 as FI
    V, f1 = float(ped.tensao_v), float(ped.freq_hz)
    esc = res["escolha"]
    m = esc["modulo"]
    In_mod = float(m["corrente_a"])
    pr = pn["protecao"]
    itens = []

    def it(grupo, g, valor, crit, norma, ok=True, st=None):
        itens.append(dict(grupo=grupo, grandeza=g, valor=valor, criterio=crit, norma=norma,
                          status=st or ("OK" if ok else "REPROVADO")))

    # ------------------------------------------------------------ ambiente
    T = float(ped.amb_c)
    h = float(ped.altitude_m)
    rho = (1 - 2.25577e-5 * h) ** 5.2559
    it("Ambiente", "Temperatura de projeto do ar", f"{T:g} °C", "módulos, cabos e disjuntores dimensionados nesta temperatura",
       "IEC 61439-1 §7.1.1 (média 24 h ≤ 35 °C, máx. 40 °C: acima disso, projeto especial)", st="OK" if T <= 40 else "ATENÇÃO")
    it("Ambiente", "Altitude", f"{h:g} m", "≤ 2000 m: sem redução de tensão de isolamento nem de corrente",
       "IEC 61439-1 §7.1.4; IEC 60947-1 §6.1.3", h <= 2000, None if h <= 2000 else "ATENÇÃO")
    it("Ambiente", "Densidade do ar (ventilação)", f"{rho:.3f} × nível do mar", "vazão de ar dos módulos sem correção" if rho > 0.97
       else "aumentar a vazão na proporção", "ISA (atmosfera padrão)")
    der = esc.get("derating", 1.0)
    it("Ambiente", "Redução dos módulos (temperatura/altitude)", f"{der:.2f}", "catálogo do fabricante",
       "; ".join(esc.get("notas_derating") or []) or "sem redução declarada até esta temperatura/altitude")
    try:                                                   # v1.50.0 (REQ-ATV-020): sala não climatizada – faixa anual
        from .doc_ativo import temperatura_local
        _tl = temperatura_local(ped, res)
    except Exception:                                      # noqa: BLE001
        _tl = {}
    if _tl:
        it("Ambiente", "Ar na entrada dos módulos ao longo do ano (sala não climatizada)",
           f"{_tl['ar_min']:.0f} … {_tl['ar_max']:.0f} °C; > {_tl['Ta_max']:g} °C em {_tl['h_fora']} h/ano",
           f"acima de {_tl['Ta_max']:g} °C vale a curva do fabricante (pedida); TDD máx. no ano {_tl['tdd_max']:.1f} % ≤ {_tl['alvo']:g} %",
           "ano típico + ano extremo de 20 anos – estudo ATP 3.5; IEC 61439-1 §7.2 (condição especial acordada)", st="ATENÇÃO")
    # v1.53.1 (auditoria 3, I6): sala abrigada sem climatização – cabos, gerais e barramento verificados no ar MÁXIMO do ano extremo
    T_sala = max(T, float(_tl.get("ar_max_ext") or 0)) if _tl else T
    T_ger = T_sala + DT_ZONA_GERAIS
    if T_sala > T:
        for x in itens:
            if x["grandeza"] == "Temperatura de projeto do ar":
                x["valor"] = f"{T:g} °C (módulos) / {T_sala:.0f} °C (cabos, gerais e barramento)"
                x["criterio"] = (f"módulos pela curva do fabricante acima de {T:g} °C (pedida); cabos, disjuntores gerais e barramento "
                                 f"verificados no ar máximo do ano extremo da sala ({T_sala:.0f} °C) + {DT_ZONA_GERAIS:g} K na zona dos gerais "
                                 "e do barramento (PREMISSA: entrada de ar frio embaixo e nas faixas laterais)")
                x["status"] = "OK"
    T_int = 55.0
    # ------------------------------------------------------------ curto-circuito
    rd = res["rede"]
    if "Ik_iec_a" not in rd:                                          # resultado antigo (sem a IEC 60909): recalcula
        from . import ativo as _A
        rd = dict(rd, **_A.ik_iec60909(ped))
    c_max = rd["c_max"]                                               # v1.49.7 (auditoria B1): IEC 60909-0 com c e KT
    Ik = rd["Ik_iec_a"] / 1000
    X_s, R_s = rd["X_iec_ohm"], rd["R_iec_ohm"]
    R_X = rd["R_X_iec"]
    kp = kappa(R_X)
    ip = kp * math.sqrt(2) * Ik
    icu = pr["geral"]["Icu_ka"]
    curto = dict(Ik_ka=round(Ik, 1), kappa=round(kp, 2), ip_ka=round(ip, 1), Icu_ka=icu, Icm_ka=round(icm(icu), 1),
                 Isc_ieee_ka=round(rd["Isc_a"] / 1000, 1), c_max=c_max, KT=rd["KT"])
    it("Curto-circuito", "Ik3 máximo na barra do QGBT", f"{Ik:.1f} kA (κ {kp:.2f}, ip {ip:.0f} kA)",
       f"c_max {c_max:g} × Un, trafo {ped.trafo_kva:g} kVA uk {ped.trafo_z_pct:g} % com KT {rd['KT']:.3f}, R/X {R_X:.2f} (PREMISSA sem a placa), rede "
       + (f"{ped.scc_rede_mva:g} MVA" if ped.scc_rede_mva else "barramento infinito (pior caso para o curto; para a IEEE 519 é a maior Isc/IL)")
       + f"; sem c e KT seria {rd['Isc_a'] / 1000:.1f} kA (valor da razão Isc/IL da IEEE 519)", "IEC 60909-0:2016 §6.2, §6.3.3, tab. 1")
    it("Curto-circuito", "Disjuntores: Icu / Icm", f"{icu} kA / {icm(icu):.0f} kA", f"Icu ≥ {Ik:.1f} kA e Icm ≥ ip {ip:.0f} kA",
       "IEC 60947-2 §4.3.6, tab. 2", icu >= Ik and icm(icu) >= ip)
    it("Curto-circuito", "Barramento: Icw 1 s / Ipk", f"{pr['barramento']['Icw_ka']} kA / {icm(pr['barramento']['Icw_ka']):.0f} kA",
       f"≥ {Ik:.1f} kA / ≥ {ip:.0f} kA (ou curto condicional atrás do geral limitador)", "IEC 61439-1 §5.3, §10.11",
       pr["barramento"]["Icw_ka"] >= Ik and icm(pr["barramento"]["Icw_ka"]) >= ip)
    # ------------------------------------------------------------ alimentadores por gabinete
    esp = espectro_filtro(res, getattr(ped, "tipo", "ahf"))
    L = float(getattr(ped, "dist_qgbt_m", 0) or 20)
    gabs = pn.get("gabinetes") or [dict(n=esc["n"], I=esc["n"] * In_mod, geral=dict(In=pr["geral"]["In"], tipo=pr["geral"]["tipo"],
                                                                                         tag="-Q0"), alimentador=True)]
    feeds = [g for g in gabs if g.get("alimentador")] or gabs[:1]
    n_circ = len(feeds) if getattr(ped, "bandeja_compartilhada", True) else 1
    # v1.49.7 (auditoria B5): o alimentador é protegido pelo disjuntor EXISTENTE do QGBT (não pelo geral limitador do painel):
    # tempo de eliminação = o informado no pedido; sem ele, o INSTANTÂNEO do disjuntor do QGBT (50 ms – REQ-ATV-037). O arco do lado
    # de linha continua com o seu próprio tempo conservador (segurança das pessoas) até o ajuste real do cliente.
    t_inf = float(getattr(ped, "t_protecao_montante_ms", 0) or 0)
    t_feed = (t_inf / 1000) if t_inf else T_CURTO_MONTANTE_S
    out_g = []
    for j, g in enumerate(gabs):
        if not g.get("alimentador") and j > 0:
            out_g.append(dict(g, cabo=None, Ik_gab_ka=out_g[0]["Ik_gab_ka"] if out_g else Ik))
            continue
        I_B = g["I"] if g.get("alimentador") else sum(x["I"] for x in gabs)
        In_g = g["geral"]["In"]
        In_qgbt = float(getattr(ped, "disj_qgbt_a", 0) or 0)
        Ir_qgbt = In_g if not In_qgbt else min(In_qgbt, max(In_g, I_B * 1.25))
        _sso = bool(getattr(ped, "alimentador_sem_sobrecarga", False))      # v1.53.1 (REQ-ATV-036)
        I_cabo = I_B if _sso else max(In_g, Ir_qgbt)
        c = cabo_campo(I_B, I_cabo, L, V, max(T_sala, 30), esp, f1, n_circ, Ik_ka=Ik, t_cc_s=t_feed)
        if c["Iz"] > 0:                               # v1.50.0 (auditoria): desenhos e lista usam o cabo DESTA memória (fonte única)
            _al = pn.setdefault("protecao", {}).setdefault("alimentacao", {})
            _n_al = int(_al.get("n_alimentadores", 1) or 1)
            _al.update(n_por_fase=c["paralelos"], secao_mm2=c["secao"],
                       cabos=(f"{_n_al} alimentadores, cada um " if _n_al > 1 else "") + c["texto"])
        Zr, Zx = R_s + c["R_ohm"], X_s + c["X_ohm"]
        Ik_g = c_max * V / (RAIZ3 * math.hypot(Zr, Zx)) / 1000
        tag = g["geral"]["tag"]
        it("Alimentador", f"{tag}: corrente de projeto IB", f"{I_B:.0f} A ({g['n']} × {In_mod:g} A RMS)",
           "corrente nominal RMS dos módulos (harmônicas incluídas)", "manual do fabricante")
        it("Alimentador", f"{tag}: cabo QGBT → gabinete ({L:g} m)", c["texto"],
           (f"Iz = {c['paralelos']}×{c['I0']}×FCT {c['FCT']:.2f}×FCA {c['FCA']:.2f}÷kh {c['kh']:.2f} = {c['Iz']} A ≥ IB {I_B:.0f} A "
            "(sem proteção de sobrecarga: os módulos limitam a própria corrente)" if _sso else
            f"Iz = {c['paralelos']}×{c['I0']}×FCT {c['FCT']:.2f}×FCA {c['FCA']:.2f}÷kh {c['kh']:.2f} = {c['Iz']} A ≥ In {max(In_g, Ir_qgbt):.0f} A ≥ IB")
           + ("" if n_circ > 1 else "; um leito por alimentador (sem agrupamento entre alimentadores)"),
           "IEC 60364-5-52 B.52.13/14/20; IEC 60287-1-1 (harmônicas)", c["Iz"] > 0)
        it("Alimentador", f"{tag}: queda de tensão", f"{_f(c['dU_pct'], 2)} %", "≤ 2 % no alimentador do filtro (critério Electric)",
           "IEC 60364-5-52 §525 / NBR 5410 §6.2.7", c["dU_pct"] <= 2)
        it("Alimentador", f"{tag}: curto no cabo (adiabático)", f"S ≥ {c['S_cc_min']} mm² por condutor",
           f"Ik {Ik:.1f} kA ÷ {c['paralelos']} condutores em paralelo, t {t_feed * 1000:.0f} ms (disjuntor do QGBT"
       + ("" if t_inf else " no INSTANTÂNEO – PREMISSA 50 ms (IEEE 1584, ≈ 3 ciclos): confirmar o I²t/curva no catálogo, ajustar Ii abaixo da "
                            "menor corrente de falta no fim do cabo e o curto retardado desligado") + f"), k {K_CU_XLPE}; PE pelo mesmo I²t "
       "(IEC 60364-5-54 §543.1.2, k 176)",
       "IEC 60364-4-43 §434.5.2 (NBR 5410 §5.3.5.5.2)", c["secao"] >= c["S_cc_min"],
       None if (c["secao"] < c["S_cc_min"] or t_inf) else "ATENÇÃO")
        if _sso:
            it("Alimentador", f"{tag}: coordenação", f"IB {I_B:.0f} A ≤ Iz {c['Iz']} A; proteção de sobrecarga dispensada, curto pelo disjuntor do QGBT",
               "condutor que não pode conduzir sobrecorrente: a carga são os módulos, que limitam a corrente de saída à nominal "
               "(PREMISSA até a confirmação do fabricante – pergunta B4 do RFQ); proteção contra curto verificada no item adiabático",
               "IEC 60364-4-43 §433.3.1 b) e §434", I_B <= c["Iz"], "ATENÇÃO")
        else:
            it("Alimentador", f"{tag}: coordenação", f"IB {I_B:.0f} ≤ In {max(In_g, Ir_qgbt):.0f} ≤ Iz {c['Iz']} A; I2 = 1,3·In ≤ 1,45·Iz",
               "proteção do cabo pelo disjuntor do QGBT (ajuste Ir)", "IEC 60364-4-43 §433.1",
               I_B <= max(In_g, Ir_qgbt) <= c["Iz"] and 1.3 * max(In_g, Ir_qgbt) <= 1.45 * c["Iz"])
        if T_sala > T:                                # v1.53.1 (I6): gerais e barramento no ar quente do ano extremo
            k_dj = max(0.0, 1 - K_DJ_POR_K * max(0.0, T_ger - 40))
            it("Alimentador", f"{tag}: disjuntor geral a {T_ger:.0f} °C", f"{In_g:.0f} A × {_f(k_dj, 2)} = {In_g * k_dj:.0f} A ≥ IB {I_B:.0f} A",
               f"redução conservadora de {K_DJ_POR_K * 100:.0f} %/K acima de 40 °C (PREMISSA até a curva de temperatura do catálogo do "
               "disjuntor escolhido); ajuste Ir = In", "IEC 60947-2 §4.3.2.1 (temperatura de referência 40 °C)",
               In_g * k_dj >= I_B, None if In_g * k_dj >= I_B else "ATENÇÃO")
            _b = pr.get("barramento") or {}
            if _b.get("I_adm"):
                k_b = math.sqrt(max(0.0, T_BARRA_MAX - T_ger) / (T_BARRA_MAX - T_BARRA_REF))
                it("Alimentador", f"{tag}: barramento a {T_ger:.0f} °C", f"Cu {_b.get('barra')} mm: {float(_b['I_adm']):.0f} A × {_f(k_b, 2)} = "
                   f"{float(_b['I_adm']) * k_b:.0f} A ≥ IB {I_B:.0f} A",
                   f"I ∝ √(T barra {T_BARRA_MAX:g} °C − T ar) a partir da tabela com ar interno {T_BARRA_REF:g} °C; os módulos limitam a "
                   "própria corrente (sem sobrecarga no barramento)", "DIN 43671 (orientativo); IEC 60364-4-43 §433.3.1 b)",
                   float(_b["I_adm"]) * k_b >= I_B, None if float(_b["I_adm"]) * k_b >= I_B else "ATENÇÃO")
        it("Alimentador", f"{tag}: disjuntor do QGBT", f"ajustar Ir = {Ir_qgbt:.0f} A" + (f" (disjuntor {In_qgbt:.0f} A)" if In_qgbt else ""),
           ("Ir ≥ 1,25 × IB; o cabo é protegido só contra curto (sem sobrecarga – IEC 60364-4-43 §433.3.1 b), PREMISSA até a B4); "
            "Ii acima da energização do filtro (pré-carga dos capacitores do DC)") if _sso else
           "Ir ≥ 1,25 × IB e ≤ Iz do cabo; Ii acima da energização do filtro (pré-carga dos capacitores do DC)",
           "IEC 60947-2", (not In_qgbt) or In_qgbt >= 1.25 * I_B, None if In_qgbt else "ATENÇÃO")
        it("Alimentador", f"{tag}: Ik3 no barramento do gabinete", f"{Ik_g:.1f} kA", "reduzido pela impedância do cabo",
           "IEC 60909-0")
        c_alt = cabo_campo(I_B, max(In_g, Ir_qgbt), L, V, max(T_sala, 30), esp, f1, n_circ, Ik_ka=Ik, t_cc_s=t_feed) if _sso else None
        out_g.append(dict(g, cabo=c, cabo_alt=c_alt, Ik_gab_ka=round(Ik_g, 1), I_B=I_B, Ir_qgbt=Ir_qgbt))
    # ------------------------------------------------------------ ramal do módulo (interno)
    c_man, c_rec = PA.cabo_modulo(ped, m)
    def iz90(s_):                                   # cabo flexível HEPR 90 °C espaçado: Anexo H (70 °C) levado a 90 °C
        return (FI.imax(s_, T_ar=30) or 0) * 1.22 * _tab(FCT_XLPE, T_int) / fator_harmonicas(s_, esp, f1)
    s90 = next((s_ for s_ in sorted(FI.H1) if s_ >= 6 and iz90(s_) >= 1.25 * In_mod), 240)
    s_mod = max(c_rec or 0, s90)
    kh_m = fator_harmonicas(s_mod, esp, f1)
    Iz_m = iz90(s_mod)
    so_geral = not pr.get("por_modulo", True) or \
        (lambda d_: d_.get("codigo") or d_.get("valor"))((pn.get("decisoes") or {}).get("protecao") or {}) in ("vertical_geral", "geral_gab")
    it("Ramal do módulo", "Cabo barramento → módulo" if so_geral else "Cabo disjuntor → módulo", f"{s_mod:g} mm² Cu flexível HEPR 90 °C (manual {c_man or '–'} mm²"
       + (", + uma bitola pela alta frequência)" if c_rec and c_rec != c_man else ")"),
       f"Iz {Iz_m:.0f} A (espaçado, ar interno {T_int:g} °C, FCT {_tab(FCT_XLPE, T_int):.2f}, ÷ kh {kh_m:.2f}) ≥ 1,25 × {In_mod:g} A",
       "NBR IEC 61439-1 Anexo H + IEC 60364-5-52 (90 °C); manual do fabricante", Iz_m >= 1.25 * In_mod * 0.999)
    Ik_min_gab = min(x["Ik_gab_ka"] for x in out_g)
    s_cc_m = max(x["Ik_gab_ka"] for x in out_g) * 1000 * math.sqrt(T_CURTO_S) / K_CU_XLPE
    it("Ramal do módulo", "Curto no cabo do módulo", f"S ≥ {s_cc_m:.0f} mm²", f"{s_mod:g} mm² instalado", "IEC 60364-4-43 §434.5.2",
       s_mod >= s_cc_m * 0.999 or s_cc_m <= s_mod, None if s_mod >= s_cc_m else "ATENÇÃO")
    sc = curto_geral_unico(ped, pn, out_g, kp, In_mod, s_mod, it) if so_geral else None
    if not so_geral:
        fd = PA.montagem_fab(ped).get("disjuntor_fator")
        it("Proteção", "Disjuntor de cada módulo", f"{pr['modulo']['In']} A MCCB",
           (f"{fd[0]:g}–{fd[1]:g} × {In_mod:g} A (manual)" if fd else "≥ 1,25 × In do módulo") + "; disparo térmico a 50 °C ≥ In do módulo",
           "manual do fabricante; IEC 60947-2", pr["modulo"]["In"] * 0.9 >= In_mod)
        it("Proteção", "Seletividade módulo × geral", f"{pr['modulo']['In']} A → {pr['geral']['In']} A",
           "In geral ≥ 2 × In módulo e tabela de seletividade do fabricante do disjuntor (mesma marca)", "IEC 60947-2 Anexo A",
           pr["geral"]["In"] >= 2 * pr["modulo"]["In"], "ATENÇÃO" if pr["geral"]["In"] < 2 * pr["modulo"]["In"] else None)
    # ------------------------------------------------------------ TC
    tc = pn["tc"]
    Ltc = float(getattr(ped, "dist_tc_m", 0) or 30)
    s_tc = 2.5 if Ltc <= 15 else 4 if Ltc <= 30 else 6
    I2 = 5.0
    R_laco = 2 * Ltc * rdc_ohm_m(s_tc, 75)
    va_mod = float((PA.montagem_fab(ped).get("tc") or {}).get("carga_va_por_modulo") or 5)
    try:
        from . import ativo_catalogo as AC
        va_mod = float(((AC.carregar().get(getattr(ped, "fabricante_cat", "") or ped.fabricante) or {}).get("tc") or {}).get("carga_va_por_modulo") or va_mod)
    except Exception:
        pass
    n_laco = int(tc.get("n_por_sistema") or esc["n"])
    if esc["modulo"].get("tc_so_mestre"):          # v1.51.0 (REQ-ATV-028): SiC – TC só no módulo mestre, os outros pela CAN
        n_laco = 1
    va = I2 ** 2 * R_laco + n_laco * va_mod + 1.0
    from .painel_ativo import VA_PADRAO
    va_n = next((x for x in VA_PADRAO if x >= 1.25 * va), None)
    it("TC", "Relação e classe", f"{tc['relacao']} classe 0,5 FS5 ({tc['posicao_txt']})", "primário ≥ 1,2 × corrente do trafo/barra",
       "IEC 61869-2; manual do fabricante")
    if va_n:                                       # v1.49.8 (auditoria): ET, lista e mestre usam este valor
        tc["carga_va"] = f"≥ {va_n} VA"
    it("TC", "Carga no secundário", f"{va:.1f} VA → TC de {va_n or '> 100'} VA",
       f"laço 2 × {Ltc:g} m de {s_tc:g} mm² ({I2 ** 2 * R_laco:.1f} VA) + {n_laco} módulos × {va_mod:g} VA + bornes 1 VA; nominal ≥ 1,25 × real",
       "IEC 61869-2 §5.5", va_n is not None, None if va_n else "ATENÇÃO")
    it("TC", "Corrente térmica / dinâmica", f"Ith ≥ {math.ceil(round(Ik, 1) * 10 - 1e-9) / 10:.1f} kA 1 s, Idyn ≥ {math.ceil(ip - 1e-9):.0f} kA", "TC no barramento do QGBT", "IEC 61869-1 §5.6")
    if tc.get("auxiliar"):
        it("TC", "TC auxiliar (oposição)", f"{tc['qtd_aux']} × {tc['relacao_aux']} classe 0,5, ≥ 5 VA",
           f"mesma corrente secundária por ampère primário que o principal {tc['relacao']}; secundários em paralelo-oposição",
           "CoePower AHF 6.1.2.2; Sinexcel apêndice VII", st="ATENÇÃO")
    # ------------------------------------------------------------ comando (por gabinete)
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    P_cmd = 15 + 3 * 2 + 5 + 10                 # IHM 7" (fonte 24 Vcc) + 3 sinaleiros + termostato/relés + folga
    P_mx = 200                                  # bobina de abertura do geral (pico)
    S_trc = next(x for x in (100, 160, 250, 400) if x >= max(1.25 * P_cmd, P_mx / 3 * 1.25))
    comando = dict(trafo_va=S_trc, fusivel_pri_a=2, dj_sec_a=4, fonte_24v_a=2.5, P_w=P_cmd)
    if cmd_ext:
        it("Comando", "Transformador de comando por gabinete", f"{V:g}/230 V {S_trc} VA",
           f"carga {P_cmd} W + bobina de abertura {P_mx} VA momentânea (≤ 3 × Sn)", "IEC 61558-2-2; IEC 60204-1 §7.2.4 (prática)")
        it("Comando", "Proteção do comando", "fusíveis 3 × 2 A gG (primário e medição de tensão), disjuntor 2P 4 A curva C (230 V)",
           "seletivo com o geral; seção 1,5 mm² protegida", "IEC 60269 / IEC 60898")
    else:                                           # v1.50.0 (REQ-ATV-025): padrão do fabricante – sem comando externo
        comando = dict(trafo_va=0, fusivel_pri_a=0, dj_sec_a=0, fonte_24v_a=0, P_w=0)
        it("Comando", "Comando do painel", "nenhum externo: liga/desliga, alarmes, falhas e comunicação pela IHM do fabricante; IHM em "
           "24 Vcc tirados de um módulo; isolamento pela manopla do disjuntor geral",
           "padrão do fabricante (gabinete = disjuntor geral + IHM + material auxiliar)", "manual do fabricante (IHM, alimentação 24 Vcc)")
    if sc:                                          # v1.49.7 (auditoria B2): o Icw do catálogo só vale se o cálculo do barramento passar
        for x in itens:
            if x["grandeza"] == "Barramento: Icw 1 s / Ipk":
                # v1.53.1 (auditoria 3, I1): a barra é fabricada pela montadora – não há Icw de catálogo; vale só o verificado
                _okv = sc["ip_adm_ka"] >= sc["ip_ka"] and sc["icw_1s_ka"] * 1.0 >= sc["Ik_ka"] * (sc["t_geral_ms"] / 1000) ** 0.5
                x["valor"] = (f"crista admissível {_f(sc['ip_adm_ka'], 0)} kA ≥ presumida {_f(sc['ip_ka'], 0)} kA; térmico "
                              f"{_f(sc['icw_1s_ka'], 0)} kA 1 s")
                x["criterio"] = (f"suportabilidade condicionada ao disjuntor geral: Icc {_f(sc['Ik_ka'], 1)} kA eliminada em "
                                 f"{sc['t_geral_ms']} ms; barra fabricada pela montadora (sem valor de catálogo)"
                                 + ("" if sc["din_ok"] else f"; geral LIMITADOR com crista ≤ {_f(sc['ip_adm_ka'], 0)} kA"))
                x["norma"] = "IEC 60865-1; NBR IEC 61439-1 §10.11"
                x["status"] = "OK" if _okv and sc["din_ok"] else "ATENÇÃO"
    st_ = [x["status"] for x in itens]
    if sc:
        curto["geral_unico"] = sc
    return dict(itens=itens, gabinetes=out_g, curto=curto, tc=dict(secao=s_tc, L=Ltc, va=round(va, 1), va_n=va_n, n_laco=n_laco),
                ramal=dict(secao=s_mod, kh=round(kh_m, 2), Iz=round(Iz_m)), comando=comando, espectro=esp,
                status="REPROVADO" if "REPROVADO" in st_ else "ATENÇÃO" if "ATENÇÃO" in st_ else "OK")


def _barra_mm(txt):
    """'60 × 10' → (n barras, largura, espessura); '2 × 100 × 10' → (2, 100, 10)."""
    v = [float(x) for x in str(txt).replace("x", "×").split("×")]
    return (int(v[0]), v[1], v[2]) if len(v) == 3 else (1, v[0], v[1])


def curto_geral_unico(ped, pn, gabs, kp, In_mod, s_mod, it):
    """v1.49.6 – painel protegido por UM disjuntor geral (sem disjuntor por módulo): tudo o que fica a jusante dele – barramento,
    ramais dos módulos – tem de suportar o curto até o geral abrir, e a energia incidente sai do tempo do geral.
    Normas: NBR IEC 61439-1 §10.11 (suportabilidade ao curto do conjunto); IEC 60865-1 (esforços térmico e eletrodinâmico);
    IEC 60364-4-43 §433.3 / §434 e NBR 5410 equivalente (omissão da proteção de sobrecarga e proteção do ramal pelo
    dispositivo a montante); IEEE 1584-2018 (arco); NR-10 10.4.12."""
    from . import arco as AR
    pr = pn["protecao"]
    tipo = str(pr["geral"].get("tipo") or "MCCB")
    t_g = max(CICLOS_GERAL.get(tipo, 3.0) / float(ped.freq_hz or 60), T_CURTO_MONTANTE_S)   # v1.53.2 (REQ-ATV-037): default 50 ms
    Ik = max(g.get("Ik_gab_ka") or 0 for g in gabs) or 1.0
    ip = kp * math.sqrt(2) * Ik
    G = "Curto – disjuntor geral único"
    it(G, "Proteção dos ramais dos módulos", f"um disjuntor geral {pr['geral']['In']} A {tipo} por alimentador do painel, sem disjuntor por módulo",
       "sobrecarga: o módulo limita a própria corrente (limite de corrente da IHM) – ramal não sobrecarregável; curto: protegido pelo "
       "geral a montante, ramal curto (≤ 3 m), sem risco de curto na instalação (cabo isolado, fixado, longe de material combustível)",
       "IEC 60364-4-43 §433.3.1 b) e §434.2.1 (NBR 5410 equivalente); NBR IEC 61439-1 §8.6.4", st="OK")
    it(G, "Tempo de eliminação pelo geral", f"{t_g * 1000:.0f} ms (PREMISSA default 50 ms no instantâneo – típico {tipo} {CICLOS_GERAL.get(tipo, 3.0):g} ciclos)",
       "vale se a corrente de falta passar do ajuste Ii (ver energia incidente); confirmar com a curva do disjuntor escolhido",
       "IEEE 1584-2018 (tempos típicos de abertura de disjuntores BT)", st="OK")
    # ---- ramal do módulo: I²t até o geral abrir (sem limitação de corrente – pior caso)
    s_cc = Ik * 1000 * math.sqrt(t_g) / K_CU_XLPE
    i2t_adm = (K_CU_XLPE * s_mod) ** 2                    # A²s que o ramal instalado suporta
    s_sug = next((x for x in SECOES if x >= s_cc), SECOES[-1])
    ok_r = s_mod >= s_cc
    it(G, "Ramal barramento → módulo: curto (adiabático)", f"S ≥ {s_cc:.0f} mm² sem limitação (instalado {s_mod:g} mm², suporta "
       f"I²t {i2t_adm / 1e6:.2f} MA²s)",
       f"Ik {Ik:.1f} kA durante {t_g * 1000:.0f} ms, k {K_CU_XLPE}" + ("" if ok_r else
       f" – ATENDE se o geral for LIMITADOR com I²t deixado passar ≤ {i2t_adm / 1e6:.2f} MA²s em {Ik:.1f} kA (curva do fabricante "
       f"do disjuntor); senão: ramal de {s_sug} mm² (se o borne do módulo aceitar) ou a 2ª opção (disjuntor por módulo)"),
       "IEC 60364-4-43 §434.5.2 (NBR 5410 equivalente)", ok_r, None if ok_r else "ATENÇÃO")
    # ---- barramento: esforço térmico
    nb, b, e = _barra_mm(pr["barramento"]["barra"])
    S = nb * b * e
    s_min = Ik * 1000 * math.sqrt(t_g) / K_CU_NU
    icw_1s = S * K_CU_NU / 1000
    it(G, "Barramento: esforço térmico", f"{pr['barramento']['barra']} mm = {S:.0f} mm² ≥ {s_min:.0f} mm²",
       f"Ik {Ik:.1f} kA durante {t_g * 1000:.0f} ms (geral); k {K_CU_NU:.0f} Cu nu 90 → 200 °C; a barra sozinha aguenta {icw_1s:.0f} kA 1 s",
       "IEC 60865-1 §6; NBR IEC 61439-1 §10.11", S >= s_min)
    # ---- barramento: esforço eletrodinâmico (crista ip SEM limitação – pior caso)
    nf = 4 if ped.fios == "3P4W" else 3
    a = PASSO_FASES_MM[nf] / 1000                         # afastamento que CABE na faixa lateral do gabinete (desenho)
    Z = nb * b * e ** 2 / 6 * 1e-9                       # m³ – força no sentido da espessura (faces largas voltadas)
    sig_lim = Q_RET * RP02_CU * 1e6                       # Pa

    def _din(l_):
        k_ = 2e-7 * math.sqrt(3) / 2 * l_ / a              # F = k_f · ip²
        F_ = k_ * (ip * 1000) ** 2
        s_ = BETA_VIGA * F_ * l_ / (8 * Z)
        ipa_ = math.sqrt(sig_lim * 8 * Z / (BETA_VIGA * l_) / k_) / 1000
        return F_, s_, ipa_
    # v1.53.1 (auditoria RFQ): o afastamento fica o que cabe no desenho; o VÃO entre isoladores é escolhido para passar
    l = next((v / 1000 for v in VAOS_ISOL_MM if _din(v / 1000)[1] <= MARGEM_SIGMA * sig_lim), VAOS_ISOL_MM[-1] / 1000)
    F, sig, ip_adm = _din(l)
    sig300 = _din(VAO_ISOL_MM / 1000)[1]
    ok_din = sig <= sig_lim
    pr["barramento"]["vao_mm"] = round(l * 1000)          # usado no desenho 3D e na lista de material
    pr["barramento"]["passo_mm"] = round(a * 1000)
    _livre = a * 1000 - e - FERRAGEM_DERIV_MM           # v1.53.2 (REQ-PNL-035): derivação aparafusada cabe entre as fases?
    it(G, "Barramento: derivação aparafusada entre as fases", f"{_livre:.0f} mm de ar da ferragem à outra fase (mínimo {DIST_ISOL_MM:g} mm)",
       f"fases a {a * 1000:.0f} mm − barra {e:g} mm − ferragem {FERRAGEM_DERIV_MM:g} mm (ponta do pino M8 × 25 prensado de cabeça "
       f"embutida; terminal + porca flangeada M8 = 12 mm); as 2 derivações que dividem o mesmo vão ficam desniveladas 35 mm – nunca frente a frente; palma do terminal "
       "≤ 4 mm PREMISSA (conferir o terminal comprado)", "NBR IEC 61439-1 §8.3.2 e tab. 1 (Uimp 8 kV)", _livre >= DIST_ISOL_MM)
    it(G, "Barramento: esforço eletrodinâmico", f"σ {sig / 1e6:.0f} N/mm² (limite {sig_lim / 1e6:.0f}); crista admissível ip {ip_adm:.0f} kA",
       f"ip presumida {ip:.0f} kA (κ {kp:.2f}); fases a {a * 1000:.0f} mm (centro a centro), isoladores a cada {l * 1000:.0f} mm, barra "
       f"{pr['barramento']['barra']} mm" + (f" – vão reduzido de {VAO_ISOL_MM:.0f} mm (σ {sig300 / 1e6:.0f} N/mm²) para {l * 1000:.0f} mm "
       "para a barra suportar a crista presumida SEM depender de limitação do geral" if ok_din and l * 1000 < VAO_ISOL_MM else "")
       + ("" if ok_din else f" – mesmo com isoladores a cada {l * 1000:.0f} mm: REQUER geral LIMITADOR com crista deixada passar ≤ "
          f"{ip_adm:.0f} kA na Icc de {Ik:.1f} kA (curva de limitação do fabricante do disjuntor = curto condicional)"),
       "IEC 60865-1 §5.4 (β 0,73, q 1,5, Rp0,2 180 N/mm² PREMISSA); NBR IEC 61439-1 §10.11", ok_din, None if ok_din else "ATENÇÃO")
    F_ap = ALFA_APOIO * F
    it(G, "Isoladores do barramento", f"força no apoio ≈ {F_ap / 1000:.1f} kN (com ip {ip:.0f} kA)",
       "isolador com resistência à flexão acima disso (o fator dinâmico Vf da IEC 60865-1 pode elevar até 2,7 ×); com o geral limitador a força "
       "cai com o quadrado da crista deixada passar", "IEC 60865-1 §5.4.4; catálogo do isolador", st="ATENÇÃO" if not ok_din else "OK")
    # ---- energia incidente (IEEE 1584-2018): lado de linha (proteção do cliente) × lado de carga (geral do painel)
    dim = pn.get("dim_mm") or {}
    larg = max((c.get("largura") or 800 for c in pn.get("colunas") or []), default=800)
    geo = dict(altura_mm=float(dim.get("altura") or 2200), largura_mm=float(larg), profundidade_mm=float(dim.get("profundidade") or 800))
    V = float(ped.tensao_v) / 1000
    Ibf = min(max(Ik, 0.5), 106.0)
    t_m = float(getattr(ped, "t_protecao_montante_ms", 0) or 500.0)
    linha = AR.calcular(V, Ibf, t_m, **geo)
    carga = AR.calcular(V, Ibf, t_g * 1000, **geo)
    i_red = min(c["I_arc_kA"] for c in carga["casos"])
    ii_max = i_red / TOL_II
    st_l = "OK" if linha["E"] <= 1.2 else ("ATENÇÃO" if linha["E"] <= AR.LIMITE_LADO_LINHA_CAL else "REPROVADO")
    st_c = "OK" if carga["E"] <= 1.2 else ("ATENÇÃO" if carga["E"] <= 8 else "REPROVADO")
    it(G, "Energia incidente – lado de linha do geral", f"{linha['E']:.1f} cal/cm² a 455 mm, fronteira {linha['AFB_mm'] / 1000:.2f} m",
       f"eliminada pela proteção do CLIENTE ({t_m:.0f} ms" + ("" if getattr(ped, "t_protecao_montante_ms", 0) else " – adotado, não informado")
       + "); terminais de entrada com tampa + IPXXB e intervenção só com o alimentador desligado e bloqueado a montante",
       "IEEE 1584-2018; NR-10 10.4.12, 10.5, 10.6.1", st=st_l)
    it(G, "Energia incidente – barramento e módulos (lado de carga)", f"{carga['E']:.2f} cal/cm² a 455 mm ({AR.categoria(carga['E'])})",
       f"eliminada pelo geral em {t_g * 1000:.0f} ms; sem o geral no painel seria {linha['E']:.1f} cal/cm²",
       "IEEE 1584-2018; NR-10 10.6.5", st=st_c)
    it(G, "Ajuste do instantâneo do geral (Ii)", f"Ii ≤ {ii_max:.1f} kA",
       f"corrente de arco reduzida {i_red:.1f} kA ÷ 1,2 (tolerância ± 20 % do disparo): o arco tem de cair no instantâneo, senão o "
       f"tempo vira o do disparo temporizado e a energia sobe", "IEEE 1584-2018 §4.10; IEC 60947-2 §8.3.3.1.2",
       st="OK" if ii_max >= 10 * float(pr["geral"]["In"]) / 1000 else "ATENÇÃO")
    return dict(t_geral_ms=round(t_g * 1000), Ik_ka=round(Ik, 1), ip_ka=round(ip, 1), ip_adm_ka=round(ip_adm, 1), sigma_mpa=round(sig / 1e6),
                vao_mm=round(l * 1000), passo_mm=round(a * 1000), sigma_lim_mpa=round(sig_lim / 1e6), din_ok=ok_din,
                limitador=not ok_din,
                icw_1s_ka=round(icw_1s, 1),
                F_apoio_kn=round(F_ap / 1000, 1), s_ramal_min=round(s_cc), s_barra_min=round(s_min), E_linha=round(linha["E"], 2),
                E_carga=round(carga["E"], 2), Ii_max_ka=round(ii_max, 1), t_montante_ms=t_m, i2t_ramal_adm=round(i2t_adm), ramal_ok=ok_r)
