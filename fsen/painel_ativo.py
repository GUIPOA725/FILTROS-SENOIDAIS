"""Painel do SVG / AHF (módulos de filtro ativo em rack) – v1.39.0 (fase 2).

Arranjo (padrão dos fabricantes de módulos em rack – CoePower, Sinexcel, Schaffner):
  • colunas de 600/800/1000 mm; módulos empilhados na vertical com 50 mm entre eles;
  • ar FRENTE → TRÁS pelos ventiladores dos próprios módulos (portas perfuradas), ou exaustores no teto;
  • topo: barramento + disjuntor de cada módulo (fileiras); base: entrada de cabos e barra PE;
  • disjuntor geral ≤ 630 A no topo da 1ª coluna; acima disso, coluna de entrada com disjuntor aberto (ACB).
Térmica: perdas dos módulos (catálogo, ≤ 3 %) + disjuntores + barramento + comando. Vazão V = 3,1·P/ΔT (IEC/TR 60890).
Valores de disjuntor/barra/cabo são orientativos (conferir no catálogo da marca escolhida pela montadora).
Determinístico: mesma entrada → mesmo painel.
"""
import math

from . import painel_gabinete as PG

LARG_COLS = (600, 800, 1000)
PROF_COLS = (600, 800, 1000)
FOLGA_LARG = 90          # montantes + trilhos de rack
FOLGA_PROF = 150         # 50 frente (porta) + 100 atrás (ar quente / cabos)
# v1.45.0 – gabinete do módulo em rack (desenho do fabricante): coluna = corpo + 2 × (montante 40 + canaleta lateral 100),
# e nunca menos que as orelhas + montantes; profundidade = câmara fria da frente (placa frontal) + módulo + câmara quente atrás
PERFIL_COL = 40          # montante da coluna (mm)
DUTO_LAT = 100           # canaleta vertical atrás da placa frontal, ao lado do módulo (força de um lado, sinal do outro)
PLENO_FRENTE = 120       # porta → placa frontal (alças do módulo + ar frio)
CAMARA_TRAS = 150        # traseira do módulo → porta traseira (curvatura do cabo de força + saída do ar quente)
GAP_MOD = 20             # entre módulos: ar frente → trás, não precisa de vão (Sinexcel: até 8 módulos empilhados em 2200 mm)
ESTRUTURA = 100          # perfis superior + inferior
ZONA_BASE = 200          # entrada de cabos, placa de passagem, barra PE
ZONA_BARRA = 150         # barramento principal no topo
FILEIRA_DISJ = 220       # altura de uma fileira de disjuntores de módulo
FOLGA_CABOS = 100        # v1.45.0: defletor sobre os módulos → borne de baixo dos disjuntores (cabos descendo)
ZONA_GERAL_MCCB = 380    # v1.45.0: disjuntor geral MCCB (até 327 mm de altura) no topo de cada gabinete + bornes
DT_K = 10.0              # elevação do ar do PAINEL fechado com exaustor (mesmo critério do banco)
CFM_M3H = 1.699           # 1 CFM = 1,699 m³/h
DT_MOD = 15.0            # elevação do ar ATRAVÉS do módulo (ventiladores próprios, frente → trás) – típico de eletrônica de potência
V_GRELHA = 2.0           # m/s máximos na área livre da porta perfurada
ABERTURA_PERF = 0.45     # área livre da chapa perfurada

# disjuntores (orientativo): In, tipo, largura × altura (mm), perdas totais 3 polos a In (W)
DISJ = [(40, "MCCB", 75, 130, 6), (63, "MCCB", 75, 130, 9), (100, "MCCB", 105, 161, 14), (125, "MCCB", 105, 161, 18),
        (160, "MCCB", 105, 161, 24), (200, "MCCB", 105, 161, 30), (250, "MCCB", 105, 161, 38), (400, "MCCB", 140, 255, 60),
        (630, "MCCB", 140, 255, 95), (800, "MCCB", 210, 327, 110), (1000, "MCCB", 210, 327, 130), (1250, "MCCB", 210, 327, 160),
        (1600, "MCCB", 210, 327, 200), (2000, "ACB", 440, 430, 260), (2500, "ACB", 440, 430, 330), (3200, "ACB", 440, 430, 420),
        (4000, "ACB", 440, 430, 520)]
ICU = (25, 36, 50, 70, 100, 150)
# barras de cobre dentro do painel (orientativo: DIN 43671 pintada, ar interno 50 °C ≈ 0,8 × tabela)
BARRAS = [("20 × 5", 250), ("30 × 5", 330), ("40 × 5", 420), ("50 × 5", 500), ("40 × 10", 700), ("50 × 10", 820),
          ("60 × 10", 950), ("80 × 10", 1200), ("100 × 10", 1450), ("2 × 80 × 10", 2100), ("2 × 100 × 10", 2500),
          ("3 × 100 × 10", 3300), ("4 × 100 × 10", 4000)]
CABO_240_A = 400         # A por cabo 240 mm² Cu 90 °C (orientativo – confirmar método de instalação e agrupamento, NBR 5410)
PESO_COL = {600: 110, 800: 140, 1000: 170}   # kg por coluna (estrutura + portas + placas, 2000 mm)
KG_POR_A = 0.35          # peso estimado do módulo quando o catálogo não tem (150 A ≈ 50 kg)


def _disj(i):
    return next((d for d in DISJ if d[0] >= i), DISJ[-1])


def _icu(ka):
    return next((x for x in ICU if x >= ka), ICU[-1])


def _barra(i):
    return next((b for b in BARRAS if b[1] >= i), BARRAS[-1])


def _std(v, serie):
    return next((x for x in serie if x >= v), None)


def projetar(ped, res):
    """Arranjo, dimensões, proteção, térmica e verificações do painel. Retorna None se não houver módulo escolhido."""
    esc = res.get("escolha")
    if not esc:
        return None
    m = esc["modulo"]
    n = int(esc["n"])
    V = ped.tensao_v
    In_mod = float(m["corrente_a"])
    I_tot = n * In_mod
    Icc_ka = (res["rede"].get("Ik_iec_a") or res["rede"]["Isc_a"]) / 1000      # v1.49.7: Ik máx IEC 60909 (c, KT)
    alt = float(getattr(ped, "painel_alt_mm", 2000) or 2000)
    prof_max = float(getattr(ped, "painel_prof_max_mm", 800) or 800)
    exaustao = getattr(ped, "exaustao", "frente_tras") or "frente_tras"
    ver = []

    def chk(item, valor, limite, ok, ref, nivel=None):
        ver.append(dict(item=item, valor=valor, limite=limite, resultado=nivel or ("OK" if ok else "REPROVADO"), ref=ref))

    # ---------- proteção
    dm = _disj(float(esc.get("disjuntor_a") or In_mod * 1.25))
    I_geral = 1.25 * I_tot
    dg = _disj(I_geral)
    icu = _icu(Icc_ka * 1.05)
    barra = _barra(dg[0])
    n_cabo = max(1, math.ceil(dg[0] / CABO_240_A))
    pr = dict(modulo=dict(In=dm[0], tipo=dm[1], Icu_ka=icu, qtd=n, cabo_mm2=m.get("cabo_mm2")),
              geral=dict(In=dg[0], tipo=dg[1], Icu_ka=icu, I_calc=I_geral),
              barramento=dict(barra=barra[0], I_adm=barra[1], Icw_ka=icu),
              alimentacao=dict(cabos=f"{n_cabo} × 240 mm² Cu 90 °C por fase" + (" + neutro" if ped.fios == "3P4W" else "") + " + PE",
                               n_por_fase=n_cabo))

    # ---------- arranjo
    mont = esc.get("montagem") or ped.montagem
    dim = esc.get("dim") or (m.get("montagens") or {}).get(mont, {}).get("dim_mm")
    if not dim:
        dim = next((v.get("dim_mm") for v in (m.get("montagens") or {}).values() if v.get("dim_mm")), [500, 500, 250])
        ver.append(dict(item="Dimensões do módulo", valor=f"sem medidas de {mont} no catálogo – usadas as de outra montagem",
                        limite="medidas do fabricante", resultado="ATENÇÃO", ref=m.get("fonte", "catálogo")))
    w, d, h = (float(x) for x in dim)
    dr = (m.get("desenho_rack") or {}) if mont == "rack" else {}
    w_or = w
    if dr:                                          # v1.45.0: medidas do desenho dimensional do fabricante (mais completas)
        w, d, h = float(dr["largura_mm"]), float(dr["profundidade_mm"]), float(dr["altura_frente_mm"])
        w_or = float(dr.get("largura_orelhas_mm") or w)
    peso_mod = float(((m.get("montagens") or {}).get(mont) or {}).get("peso_kg") or 0) or In_mod * KG_POR_A
    peso_est = not ((m.get("montagens") or {}).get(mont) or {}).get("peso_kg")

    if mont == "parede":
        return _parede(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka)
    if mont == "armario":
        return _armario(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka, alt, prof_max)

    larg_min = max(w + 2 * (PERFIL_COL + DUTO_LAT), w_or + 2 * PERFIL_COL + 20)
    larg = _std(larg_min, LARG_COLS) or LARG_COLS[-1]
    prof = _std(PLENO_FRENTE + d + CAMARA_TRAS, PROF_COLS) or PROF_COLS[-1]
    por_fileira = max(1, int((larg - FOLGA_LARG) // (dm[2] + 20)))
    h_int = alt - ESTRUTURA - ZONA_BASE
    # limite térmico de módulos por coluna (v1.39.0): o ar de cada módulo passa pela porta perfurada (frente → trás)
    # ou sai pelos exaustores do teto; acima disso a coluna recebe menos módulos
    p_mod_w = float(esc["perdas_kw"]) * 1000 / n
    q_mod = float(m.get("vazao_m3h") or 0) or 3.1 * (p_mod_w + dm[4]) / DT_MOD
    # v1.49.7 (auditoria D1): vazão declarada pelo fabricante em CFM por modelo (CoePower 4 × 190 CFM) e fator do gabinete
    _mt = montagem_fab(ped)
    _cfm = (_mt.get("vazao_modulo_cfm") or {}).get(m.get("modelo"))
    q_fab = float(_cfm) * CFM_M3H if _cfm else 0.0
    f_gab = float(_mt.get("vazao_gabinete_fator") or 1.0) if _cfm else 1.0
    if q_fab:
        q_mod = q_fab * f_gab
    A_porta = (larg - 100) / 1000 * (alt - 300) / 1000 * ABERTURA_PERF
    if exaustao == "teto":
        ex = PG.EXAUSTOR_REAL
        n_fan = max(1, int((larg - 60) // (ex["L"] + 30)) * max(1, int((prof - 60) // (ex["A"] + 30))))
        k_term = int(n_fan * ex["q60"] * PG.K_GRELHA // (3.1 * (p_mod_w + dm[4]) / DT_K))
    else:
        k_term = int(A_porta * V_GRELHA * 3600 // q_mod)
    # ---------- v1.45.0: GABINETES (padrão CoePower: 800 × 800 × 2200, disjuntor geral em cada um) – decisões com recomendação
    dec = decisoes(ped, res, esc)
    prot = dec["protecao"]["valor"]
    so_geral = prot in ("geral_gab", "vertical_geral")
    vert = prot == "vertical_geral"                 # v1.49.5: padrão vertical (módulos empilhados, barramento vertical traseiro)
    zona_geral = ZONA_GERAL_MCCB
    def cabe_alt(k, alt_):
        """Mesma geometria do desenho 3D: base 100 + zona de cabos + módulos + defletor/folga dos cabos + disjuntores dos módulos
        + barramento + geral + 60 mm do teto."""
        fil = 0 if so_geral else math.ceil(k / por_fileira)
        topo = 60 + ZONA_BARRA + zona_geral + (90 + dm[3] + 18 + FOLGA_CABOS + (fil - 1) * FILEIRA_DISJ if fil else FOLGA_CABOS) + 80
        if vert:                                    # sem disjuntores nem cabos descendo: só barramento + geral + folga
            topo = 60 + ZONA_BARRA + zona_geral + 100
        return k * (h + GAP_MOD) - GAP_MOD <= alt_ + 100 - topo - (100 + ZONA_BASE + 20)
    k_alt = next((k for k in range(n, 0, -1) if cabe_alt(k, alt)), 0)
    k_2200 = next((k for k in range(n, 0, -1) if cabe_alt(k, 2200)), 0)
    k_cat = dec["por_gabinete"]["catalogo"]
    k_max = int(dec["por_gabinete"]["valor"])
    if k_alt == 0:
        chk("Altura do painel", f"{alt:.0f} mm", f"cabe ao menos 1 módulo de {h:.0f} mm + disjuntores", False, "Arranjo")
        k_alt = 1
    k_lim = max(1, min(k_max, k_alt, max(k_term, 1)))
    if k_alt < min(k_max, k_term) and alt < 2200 and k_2200 > k_alt:
        chk("Altura × módulos por gabinete", f"{alt:.0f} mm: cabem {k_alt} por gabinete",
            f"com 2200 mm cabem {min(k_2200, k_max)} (padrão CoePower 800 × 800 × 2200)", True,
            "Trocar a altura do painel em '4. Painel' para usar menos gabinetes", "ATENÇÃO")
    n_gab = math.ceil(n / k_lim)
    base_, extra = divmod(n, n_gab)                 # distribui por igual, maiores primeiro (7 → 4 + 3)
    qtds = [base_ + (1 if j < extra else 0) for j in range(n_gab)]
    por_gab_feed = prot in ("modulo_geral_gab", "geral_gab", "vertical_geral")
    gabs, colunas, k_mod = [], [], 0
    for j, q in enumerate(qtds):
        I_g = q * In_mod
        dgj = _disj(1.25 * I_g)
        gabs.append(dict(n=q, I=I_g, geral=dict(In=dgj[0], tipo=dgj[1], L=dgj[2], A=dgj[3], perdas=dgj[4], tag=f"-Q0{j + 1}" if n_gab > 1 else "-Q0"),
                         alimentador=por_gab_feed or j == 0))
        fil = 0 if so_geral else math.ceil(q / por_fileira)
        idx = list(range(k_mod, k_mod + q))
        cont = ([f"Disjuntor geral {gabs[-1]['geral']['tag']} {dgj[0]} A ({dgj[1]}) Icu {icu} kA"] if (por_gab_feed or j == 0) else
                ["Acoplado ao gabinete 1 por barramento"])
        cont += ["Barramento " + _barra(dgj[0])[0] + (" + barramento vertical traseiro" if vert else "")] + ([] if so_geral else [f"{q} disjuntor(es) {dm[0]} A em {fil} fileira(s)"]) \
            + [f"{q} × {m['modelo']}", "IHM 7\" na porta"]
        colunas.append(dict(tipo="modulos", largura=larg, modulos=idx, fileiras=fil, gabinete=j + 1,
                            topo_mm=ZONA_BARRA + zona_geral + fil * FILEIRA_DISJ, conteudo=cont, geral=por_gab_feed or j == 0,
                            geral_dados=gabs[-1]["geral"]))
        k_mod += q
    entrada_acb = False
    if not por_gab_feed:                            # um geral só para o conjunto (gabinetes acoplados por barramento)
        gabs[0]["geral"].update(In=dg[0], tipo=dg[1], L=dg[2], A=dg[3], perdas=dg[4], tag="-Q0")
        colunas[0]["geral_dados"] = gabs[0]["geral"]
        colunas[0]["conteudo"][0] = f"Disjuntor geral -Q0 {dg[0]} A ({dg[1]}) Icu {icu} kA (todo o painel)"
    pr["gabinetes"] = [dict(n=g["n"], I=g["I"], geral=dict(In=g["geral"]["In"], tipo=g["geral"]["tipo"], tag=g["geral"]["tag"]),
                            alimentador=g["alimentador"]) for g in gabs]
    pr["por_modulo"] = not so_geral
    dr_res = float(getattr(ped, "disj_reserva_a", 0) or 0)     # v1.49.2: cabe nos disjuntores reserva do QGBT?
    if dr_res > 0:
        n_al = n_gab if por_gab_feed else 1
        In_al = max(g["geral"]["In"] for g in gabs) if por_gab_feed else dg[0]
        nr = int(getattr(ped, "n_disj_reserva", 0) or 0)
        chk("Disjuntor reserva do QGBT para o filtro", f"{n_al} × {In_al:.0f} A necessários",
            f"{nr or '?'} × {dr_res:.0f} A existentes", In_al <= dr_res and (nr == 0 or n_al <= nr),
            "NBR 5410 / fabricante (disjuntor 1,2–1,5 × In do filtro)" + ("" if In_al <= dr_res else
            " – não cabe: dividir em mais painéis/alimentadores ou trocar o disjuntor do QGBT")
            + ("" if nr else " – quantidade de disjuntores livres NÃO informada: confirmar no QGBT (existência, Icu e ajuste)"),
            None if (nr or In_al > dr_res) else "ATENÇÃO")
    if por_gab_feed:                                # cada gabinete com seu alimentador: o "geral" do resumo é o maior
        gmax = max(gabs, key=lambda g: g["geral"]["In"])["geral"]
        pr["geral"] = dict(In=gmax["In"], tipo=gmax["tipo"], Icu_ka=icu, I_calc=1.25 * max(g["I"] for g in gabs), por_gabinete=True)
        nc = max(1, math.ceil(gmax["In"] / CABO_240_A))
        pr["alimentacao"] = dict(cabos=f"{n_gab} alimentador(es), cada um {nc} × 240 mm² Cu 90 °C por fase" + (" + neutro" if ped.fios == "3P4W" else "")
                                 + " + PE", n_por_fase=nc, n_alimentadores=n_gab)
        pr["barramento"] = dict(barra=_barra(gmax["In"])[0], I_adm=_barra(gmax["In"])[1], Icw_ka=icu)
        barra = _barra(gmax["In"])
    else:
        pr["alimentacao"]["n_alimentadores"] = 1
    for c in colunas:
        c["barra"] = _barra(c["geral_dados"]["In"])[0] if por_gab_feed else barra[0]
    # verificações das decisões
    chk("Módulos por gabinete", " + ".join(str(q) for q in qtds) + f" em {n_gab} gabinete(s) {larg:.0f} × {prof:.0f} × {alt:.0f} mm",
        f"≤ {k_lim} (escolha {k_max}; fabricante {k_cat or '—'}; altura {k_alt}; ventilação {k_term})", True,
        dec["por_gabinete"]["motivo"], "OK" if k_max == dec["por_gabinete"]["recomendado"] else "INFO")
    if esc.get("n_reserva"):
        chk("Módulos redundantes (N+1 ativo)", f"{esc['n_necessario']} necessários + {esc['n_reserva']} redundante, todos ligados",
            "com um módulo parado os outros cobrem a corrente necessária", True, dec["reserva"]["motivo"], "INFO")
    if not so_geral:
        chk("Proteção", f"MCCB {dm[0]} A por módulo + geral " + ("por gabinete (um alimentador cada)" if por_gab_feed else "único"),
            "seletividade: módulo abre antes do geral", dm[0] < min(g["geral"]["In"] for g in gabs), dec["protecao"]["motivo"])
    elif vert:
        chk("Proteção", "padrão vertical: um disjuntor geral por painel, módulos no barramento vertical traseiro (sem MCCB por módulo)",
            "proteção individual = a interna do módulo (fusível – confirmar com o fabricante); para retirar um módulo abre-se o geral "
            "do painel (o outro painel continua operando)", True,
            "manuais de gabinete de fabricantes de módulos em rack e cotação CoePower 18/12/2026 (1 MCCB por gabinete)", "ATENÇÃO")
    else:
        chk("Proteção", "só o geral de cada gabinete (sem MCCB por módulo)", "um módulo em falha desliga o gabinete inteiro", True,
            "Cotação CoePower 18/12/2026 (1 MCCB por gabinete)", "ATENÇÃO")
    qg = float(getattr(ped, "disj_qgbt_a", 0) or 0)
    if qg:
        for g in gabs:
            if g["alimentador"]:
                need = 1.25 * (g["I"] if por_gab_feed else I_tot)
                chk(f"Disjuntor de saída do QGBT ({g['geral']['tag']})", f"{qg:.0f} A disponível",
                    f"≥ 1,25 × {(g['I'] if por_gab_feed else I_tot):.0f} A = {need:.0f} A", qg >= need,
                    "Pedido (unifilar do cliente) – se não bastar: um alimentador por gabinete ou trocar o disjuntor do QGBT")
    L = sum(c["largura"] for c in colunas)
    chk("Largura da coluna de módulos", f"{larg:.0f} mm", f"≥ {larg_min:.0f} mm (módulo {w:.0f} mm, {w_or:.0f} com as orelhas, + montantes "
        f"e canaletas laterais de {DUTO_LAT} mm)", True, "Desenho do fabricante + canaleta de força de um lado e de sinal do outro")
    # ---------- térmica (por coluna de módulos: os ventiladores dos módulos empurram o ar frente → trás)
    p_disj = (0 if so_geral else n * dm[4]) + sum(g["geral"]["perdas"] for g in gabs if g["alimentador"])
    p_barra = 0.10 * p_disj
    p_cmd = 40.0 if getattr(ped, "comando_externo", False) else 0.0   # v1.50.0: sem comando externo
    P = n * p_mod_w + p_disj + p_barra + p_cmd
    term = dict(perdas_w=dict(modulos=round(n * p_mod_w), disjuntores=round(p_disj), barramento=round(p_barra), comando=p_cmd, total=round(P)))
    pior = max((c for c in colunas if c["modulos"]), key=lambda c: len(c["modulos"]))
    P_col = len(pior["modulos"]) * (p_mod_w + (0 if so_geral else dm[4]) * 1.1) + (pior["geral_dados"].get("perdas", 0) if pior.get("geral") else 0)
    Q_col = len(pior["modulos"]) * q_mod
    A_livre = Q_col / 3600 / V_GRELHA
    term.update(coluna_pior_w=round(P_col), vazao_coluna_m3h=round(Q_col), area_livre_m2=round(A_livre, 2), area_porta_m2=round(A_porta, 2),
                vazao_total_m3h=round(n * q_mod), carga_termica_sala_kw=round(P / 1000, 1), exaustao=exaustao,
                vazao_modulo_m3h=round(q_mod),
                vazao_fonte=(f"fabricante {_cfm:g} CFM = {q_fab:.0f} m³/h × fator do gabinete {f_gab:g}" if q_fab else
                             "catálogo" if m.get("vazao_m3h") else f"estimada 3,1·P/ΔT com ΔT {DT_MOD:g} K no módulo"),
                max_por_coluna_termico=k_term)
    if q_fab:
        chk("Vazão de ar do módulo", f"{_cfm:g} CFM = {q_fab:.0f} m³/h por módulo (fabricante); gabinete {f_gab:g} × soma = "
            f"{q_fab * f_gab * len(pior['modulos']):.0f} m³/h na coluna de {len(pior['modulos'])}",
            f"sem o fator: {q_fab * len(pior['modulos']):.0f} m³/h → {q_fab * len(pior['modulos']) / 3600 / V_GRELHA:.2f} m² de porta "
            f"(disponível {A_porta:.2f} m²)", True,
            "Brochura do fabricante (vazão por módulo) e e-mail do fabricante (fator do gabinete) – confirmar o fator por escrito",
            "ATENÇÃO" if f_gab < 1 and q_fab * len(pior["modulos"]) / 3600 / V_GRELHA > A_porta else "OK")
    elif not m.get("vazao_m3h"):
        chk("Vazão de ar do módulo", f"≈ {q_mod:.0f} m³/h (estimada, ΔT {DT_MOD:g} K)", "dado do fabricante", True,
            "Catálogo sem vazão – confirmar com o fabricante", "ATENÇÃO")
    if exaustao == "teto":
        vt = PG.ventilacao(P_col, ped.amb_c, DT_K)
        term["exaustores_por_coluna"] = vt["n_exaustores"]
        term["exaustor"] = vt["exaustor"]["codigo"]
        cabem = max(1, int((larg - 60) // (vt["exaustor"]["L"] + 30)) * max(1, int((prof - 60) // (vt["exaustor"]["A"] + 30))))
        chk("Exaustores no teto (coluna mais carregada)", f"{vt['n_exaustores']} × {vt['exaustor']['codigo']} ({vt['vazao_necessaria_m3h']} m³/h)",
            f"cabem {cabem} no teto de {larg:.0f} × {prof:.0f}", vt["n_exaustores"] <= cabem,
            "IEC/TR 60890 – se não couber, usar ar frente → trás (porta traseira perfurada) ou menos módulos por coluna")
    else:
        chk("Área livre das portas perfuradas (por coluna)", f"precisa {A_livre:.2f} m² ({Q_col:.0f} m³/h a {V_GRELHA:g} m/s)",
            f"porta {larg:.0f} × {alt:.0f} com {ABERTURA_PERF * 100:.0f} % livre = {A_porta:.2f} m²", A_livre <= A_porta,
            "IEC/TR 60890 – ar frente → trás pelos ventiladores dos módulos (manual do fabricante)")
    tmax = (m.get("faixa_temperatura_c") or (res.get("catalogo") or {}).get("faixa_temperatura_c") or [None, 40])[1] or 40
    _an = (((res.get("estudo_hf") or {}).get("termico") or {}).get("anual") or {}).get("principal") or {}
    if (getattr(ped, "sala", "climatizada") or "climatizada") != "climatizada":   # v1.50.0: sala NÃO climatizada → ar do ano típico
        _tar = float(_an.get("T_ar_max") or 0)
        chk("Temperatura do ar na frente dos módulos",
            (f"até {_tar:.0f} °C no ano típico (sala {ped.sala}, sem climatização)" if _tar else f"sala {ped.sala} sem climatização"),
            f"≤ {tmax:g} °C sem redução (fabricante)", bool(_tar) and _tar <= tmax,
            "Manual do fabricante; acima do limite vale a capacidade × temperatura da memória (N e N−1) – confirmar a curva com o "
            "fabricante", None if (_tar and _tar <= tmax) else "ATENÇÃO")
    else:
        chk("Temperatura do ar na frente dos módulos", f"{ped.amb_c:g} °C (ar da sala)", f"≤ {tmax:g} °C (fabricante)", ped.amb_c <= tmax,
            "Manual do fabricante – acima disso, climatizar a sala")
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga", "prever exaustão/ar-condicionado da sala", True,
        "Projeto da sala elétrica", "INFO")

    # ---------- verificações dimensionais e de curto
    chk("Profundidade do painel", f"{prof:.0f} mm (frente {PLENO_FRENTE} + módulo {d:.0f} + trás ≥ {CAMARA_TRAS} mm)", f"≤ {prof_max:.0f} mm (pedido)", prof <= prof_max,
        "Pedido do cliente / sala")
    chk("Altura do painel", f"{alt:.0f} mm + base 100 mm", "pedido", True, "Pedido do cliente", "INFO")
    if L > 2400:
        chk("Largura total", f"{L:.0f} mm em {len(colunas)} colunas", "transporte em seções de até 2400 mm", True,
            "Logística – dividir em seções de transporte", "ATENÇÃO")
    chk("Capacidade de interrupção do disjuntor geral (Icu)", f"{icu} kA", f"≥ Icc na barra {Icc_ka:.1f} kA", icu >= Icc_ka,
        "IEC 61439-1 10.11 / IEC 60947-2")
    gq = max(g["geral"]["In"] for g in gabs)
    chk("Barramento principal" + (" (de cada gabinete)" if por_gab_feed else ""), f"Cu {barra[0]} mm ({barra[1]} A)", f"≥ disjuntor geral {gq} A", barra[1] >= gq,
        "IEC 61439-1 10.10 (orientativo DIN 43671)")
    if not so_geral:                                # v1.49.7 (auditoria C1): só quando há disjuntor por módulo
        chk("Disjuntor de cada módulo", f"{dm[0]} A", f"{esc.get('disjuntor_fonte', '')}", True, m.get("fonte", "catálogo"), "INFO")
    chk("Afastamentos na sala", "frente ≥ 1000 mm; trás ≥ 800 mm; acima ≥ 500 mm" if exaustao != "teto" else "frente ≥ 1000 mm; trás ≥ 100 mm",
        "saída de ar e manutenção", True, "manual de fabricante de referência (retirada de módulo) / NBR 5410 (passagens)", "INFO")
    if esc.get("n_sistemas", 1) > 1:
        chk("Módulos em paralelo num laço de TC", f"{n} módulos (catálogo: {esc['nmax']} por sistema)",
            "confirmar com o fabricante: todos no mesmo laço de TC; senão, um sistema por gabinete com coeficiente de compensação",
            True, "Catálogo do fabricante (limite não declarado no manual CoePower – exemplo com 6)", "ATENÇÃO")
    tc_ = _tc(ped, res, n_alim=pr["alimentacao"].get("n_alimentadores", 1), I_alim=max(g["I"] for g in gabs) if por_gab_feed else I_tot)
    dec["tc_auxiliar"] = tc_["decisao_aux"]
    if tc_["auxiliar"]:
        chk("TC auxiliar", f"{tc_['qtd_aux']} × {tc_['relacao_aux']}" + (f" + intermediário {tc_['intermediario']}" if tc_["intermediario"] else ""),
            f"mesma corrente secundária que o principal {tc_['relacao']} para a mesma corrente", True,
            "CoePower AHF 6.1.2.2 / Sinexcel apêndice VII – confirmar o esquema de ligação com o fabricante", "ATENÇÃO")
    elif tc_.get("sem_aux_pendente"):
        chk("TC auxiliar", "não previsto (escolha do engenheiro)", "TC na rede + vários módulos: o manual pede o jogo auxiliar", True,
            "Só com confirmação ESCRITA do fabricante (modo mestre/escravo)", "ATENÇÃO")

    if exaustao == "teto":                          # compara com ar frente → trás (padrão dos módulos em rack)
        import copy
        p2 = copy.copy(ped)
        p2.exaustao = "frente_tras"
        alt2 = projetar(p2, res)
        if alt2 and alt2["dim_mm"]["largura"] < L:
            chk("Exaustão pelo teto × ar frente → trás", f"teto: {len(colunas)} colunas / {L:.0f} mm",
                f"frente → trás: {len(alt2['colunas'])} colunas / {alt2['dim_mm']['largura']:.0f} mm", True,
                "Recomendado ar frente → trás (portas perfuradas) – os módulos já têm ventiladores próprios", "ATENÇÃO")
    peso = sum(PESO_COL.get(c["largura"], 150) for c in colunas) + n * peso_mod + 25 * n_gab
    return dict(tipo="rack", colunas=colunas, dim_mm=dict(largura=L, altura=alt, profundidade=prof, base=100),
                modulo=dict(modelo=m["modelo"], dim=[w, d, h], largura_orelhas=w_or, peso_kg=peso_mod, peso_estimado=peso_est, n=n,
                            desenho=dr or None),
                arranjo=dict(pleno_frente=PLENO_FRENTE, camara_tras=prof - PLENO_FRENTE - d, duto_lat=DUTO_LAT, gap_mod=GAP_MOD,
                             zona_base=ZONA_BASE, zona_barra=ZONA_BARRA, fileira_disj=FILEIRA_DISJ, por_fileira=por_fileira,
                             disj_mod=dict(L=dm[2], A=dm[3]), disj_geral=dict(In=gq, tipo=_disj(gq)[1], L=_disj(gq)[2], A=_disj(gq)[3]), zona_geral=zona_geral,
                             so_geral=so_geral, por_gab_feed=por_gab_feed, n_gabinetes=n_gab, qtds=qtds, barramento_vertical=vert),
                decisoes=dec, gabinetes=pr["gabinetes"],
                protecao=pr, termica=term, peso_kg=round(peso), peso_estimado=peso_est, verificacoes=ver,
                tc=tc_, ip="IP21 (portas perfuradas)" if exaustao != "teto" else "IP31 (exaustor com filtro)")


PROTECOES = {"vertical_geral": "padrão vertical: módulos empilhados, barramento vertical traseiro e um disjuntor geral por painel "
                               "(um alimentador por painel; se faltar espaço, outro painel)",
             "modulo_geral_gab": "2ª opção – arranjo anterior: MCCB por módulo + geral em cada gabinete (um alimentador por gabinete) – "
                                 "para o cliente que pede disjuntor por módulo",
             "modulo_geral_unico": "MCCB por módulo + um geral para o painel (gabinetes acoplados por barramento) – projetos antigos",
             "geral_gab": "só o geral de cada gabinete, sem barramento vertical – projetos antigos"}
# v1.49.6 (decisão do engenheiro 22/12/2026): 1ª opção = vertical SÓ com disjuntor geral ("fica ruim usar um DJ por módulo com
# muitos módulos, e como eles têm fusível interno não preciso de DJ para cada módulo"); 2ª opção = o arranjo anterior com DJ por
# módulo + DJ geral ("tem cliente que pode pedir DJ por módulo também"). Na tela só essas duas; "modulo_geral_unico" e
# "geral_gab" ficam só para abrir projetos antigos. Curto a jusante do geral único: fsen/ativo_eletrico.curto_geral_unico.


def _max_gab_catalogo(mt, V, familia):
    """Máx. de módulos por gabinete do catálogo (montagem.max_por_gabinete: {"400": 5, "690": 4} ou {"AHF_400": ...})."""
    tab = mt.get("max_por_gabinete") or {}
    if not isinstance(tab, dict):
        return int(tab or 0)
    faixa = "690" if V > 600 else "480" if V > 440 else "400"
    for k in (f"{familia}_{faixa}", faixa):
        if tab.get(k):
            return int(tab[k])
    return 0


def decisoes(ped, res, esc):
    """Decisões de montagem do painel rack (v1.45.0): para cada uma, a RECOMENDAÇÃO da plataforma, o VALOR usado (a escolha
    do engenheiro, se ele trocou) e o motivo. O engenheiro decide na tela "4. Painel"; "auto" = recomendação."""
    from .ativo import reserva_auto
    m = esc["modulo"]
    mt = montagem_fab(ped)
    n = int(esc["n"])
    n_nec = int(esc.get("n_necessario") or n)
    r_rec = reserva_auto(n_nec)
    r_val = int(esc.get("n_reserva", 0))
    k_cat = _max_gab_catalogo(mt, float(ped.tensao_v), m.get("familia", "AHF"))
    k_rec = k_cat or 6
    k_val = int(getattr(ped, "mod_por_gabinete", 0) or 0) or k_rec
    n_gab = math.ceil(n / max(1, k_val))
    k_des = int(mt.get("por_gabinete_desenho") or 0)       # v1.50.0: posições do desenho do gabinete do fabricante
    k_por = math.ceil(n / max(1, n_gab))                    # módulos por gabinete de fato (divididos por igual)
    p_rec = "vertical_geral"                        # v1.49.5: padrão (decisão do engenheiro 21/12/2026); os outros são 2ª opção
    p_val = getattr(ped, "protecao_painel", "auto") or "auto"
    p_val = p_rec if p_val == "auto" or p_val not in PROTECOES else p_val
    return dict(
        reserva=dict(recomendado=r_rec, valor=r_val, catalogo=None,
                     motivo=(f"N+1 a partir de 3 módulos: {n_nec} necessários + 1 – se um módulo parar, os outros cobrem a corrente "
                             "necessária; todos operam dividindo a carga" if r_rec else "com 1–2 módulos o reserva custa 50–100 % a mais")),
        por_gabinete=dict(recomendado=k_rec, valor=k_val, catalogo=k_cat,
                          motivo=(f"fabricante: até {k_cat} por gabinete 800 × 800 × 2200 ({mt.get('por_gabinete_fonte') or 'cotação/manual'})"
                                  if k_cat else "padrão: até 6 por gabinete") + "; módulos divididos por igual entre os gabinetes"
                                 + (f"; ATENÇÃO: {k_por} por gabinete passa das {k_des} posições do desenho do gabinete do fabricante – "
                                    "confirmar com o fabricante (ventilação)" if k_des and k_por > k_des else
                                    f"; {k_por} por gabinete cabe nas {k_des} posições do desenho do fabricante" if k_des else "")),
        protecao=dict(recomendado=p_rec, valor=p_val, texto=PROTECOES[p_val],
                      motivo=("padrão vertical (gabinete Sinexcel/CoePower): cabos curtos módulo → barramento traseiro, câmara "
                              "traseira livre para o ar quente, um disjuntor geral e um alimentador por painel; cada painel leva o "
                              "máximo de módulos que o fabricante admite – se faltar, outro painel; sem disjuntor por módulo (os "
                              "módulos têm fusível interno; ramais protegidos contra curto pelo geral – ver memória de cálculo)"
                              if p_rec == "vertical_geral" else
                              "MCCB por módulo: tira um módulo para manutenção sem parar os outros e dá seletividade; geral por gabinete "
                              "com alimentador próprio: um gabinete continua operando com o outro desligado e cada alimentador fica "
                              "menor (cabe em disjuntores reserva de 1000 A do QGBT)" if p_rec == "modulo_geral_gab" else
                              "MCCB por módulo + geral: manutenção de um módulo sem parar os outros")))


def _parede(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka):
    """Módulos de parede: fileira na parede + quadro de proteção (disjuntor de cada módulo + geral)."""
    esp = 200
    L = n * w + (n - 1) * esp
    P = float(esc["perdas_kw"]) * 1000
    chk("Espaço na parede", f"{L:.0f} mm de largura × {h:.0f} mm de altura (+300 mm livres acima e abaixo)", "parede disponível",
        True, "Manual do fabricante – ar de baixo para cima", "INFO")
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga", "prever exaustão/ar-condicionado da sala", True,
        "Projeto da sala elétrica", "INFO")
    chk("Capacidade de interrupção (Icu)", f"{pr['geral']['Icu_ka']} kA", f"≥ Icc na barra {Icc_ka:.1f} kA",
        pr["geral"]["Icu_ka"] >= Icc_ka, "IEC 60947-2")
    return dict(tipo="parede", colunas=[], dim_mm=dict(largura=L, altura=h, profundidade=d, base=0),
                modulo=dict(modelo=esc["modulo"]["modelo"], dim=[w, d, h], peso_kg=peso_mod, peso_estimado=peso_est, n=n),
                protecao=pr, termica=dict(perdas_w=dict(total=round(P)), carga_termica_sala_kw=round(P / 1000, 1)),
                peso_kg=round(n * peso_mod), peso_estimado=peso_est, verificacoes=ver, tc=_tc(ped, res), ip="IP20 (módulo)")


def _armario(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka, alt, prof_max):
    """Armário completo do fabricante (já com módulos, ventilação e, em geral, disjuntor próprio): N armários lado a lado
    + coluna/quadro de entrada com o disjuntor geral quando há mais de um armário."""
    entrada = n > 1
    larg_ent = (800 if pr["geral"]["In"] >= 2000 else 600) if entrada else 0
    L = n * w + larg_ent
    P = float(esc["perdas_kw"]) * 1000
    colunas = ([dict(tipo="entrada", largura=larg_ent, modulos=[], fileiras=0,
                     conteudo=[f"Disjuntor geral -Q0 {pr['geral']['In']} A ({pr['geral']['tipo']}) Icu {pr['geral']['Icu_ka']} kA",
                               f"{n} saídas {pr['modulo']['In']} A para os armários"])] if entrada else [])
    colunas += [dict(tipo="armario", largura=w, modulos=[i], fileiras=0, conteudo=[f"Armário {esc['modulo']['modelo']}"]) for i in range(n)]
    chk("Profundidade do armário", f"{d:.0f} mm", f"≤ {prof_max:.0f} mm (pedido)", d <= prof_max, esc["modulo"].get("fonte", "catálogo"))
    chk("Altura do armário", f"{h:.0f} mm", f"≈ {alt:.0f} mm (linha de painéis)", True, "Catálogo do fabricante", "INFO")
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga", "prever exaustão/ar-condicionado da sala", True,
        "Projeto da sala elétrica", "INFO")
    chk("Capacidade de interrupção (Icu)", f"{pr['geral']['Icu_ka']} kA", f"≥ Icc na barra {Icc_ka:.1f} kA",
        pr["geral"]["Icu_ka"] >= Icc_ka, "IEC 60947-2 / IEC 61439-1 10.11 – confirmar o Icw do armário com o fabricante")
    if L > 2400:
        chk("Largura total", f"{L:.0f} mm", "transporte em seções de até 2400 mm", True, "Logística", "ATENÇÃO")
    peso = n * peso_mod + (150 if entrada else 0)
    return dict(tipo="armario", colunas=colunas, dim_mm=dict(largura=L, altura=h, profundidade=d, base=0),
                modulo=dict(modelo=esc["modulo"]["modelo"], dim=[w, d, h], peso_kg=peso_mod, peso_estimado=peso_est, n=n),
                protecao=pr, termica=dict(perdas_w=dict(total=round(P)), carga_termica_sala_kw=round(P / 1000, 1), exaustao="fabricante"),
                peso_kg=round(peso), peso_estimado=peso_est, verificacoes=ver, tc=_tc(ped, res),
                ip=str(((esc["modulo"].get("montagens") or {}).get("armario") or {}).get("ip") or esc["modulo"].get("ip") or "conforme fabricante"))


BITOLAS = (10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240)
VA_PADRAO = (10, 15, 20, 30, 40, 45, 60, 80, 100)


def tag_modulo(pn, im, pref="-U"):
    """v1.49.7 (auditoria C4): tag do módulo (ou do seu disjuntor) igual à do esquema elétrico – <pref><gabinete>.<posição>."""
    k = im
    for jj, g in enumerate(pn.get("gabinetes") or [], start=1):
        if k < g["n"]:
            return f"{pref}{jj}.{k + 1}"
        k -= g["n"]
    return f"{pref}1.{im + 1}"


def montagem_fab(ped):
    """Dados de montagem do catálogo do fabricante (v1.44.0) – {} se o catálogo não tiver."""
    from . import ativo_catalogo as AC
    try:
        return dict(AC.carregar().get(ped.fabricante, {}).get("montagem") or {})
    except Exception:
        return {}


def cabo_modulo(ped, m):
    """Cabo de força disjuntor → módulo: o do manual e, se o fabricante pedir, uma bitola acima (corrente de alta frequência)."""
    c = m.get("cabo_mm2")
    if not c:
        return None, None
    up = montagem_fab(ped).get("cabo_aumentar_uma_bitola")
    rec = next((b for b in BITOLAS if b > float(c)), c) if up else c
    return c, rec


PRIM_TC = (150, 200, 250, 300, 400, 500, 600, 800, 1000, 1200, 1500, 1600, 2000, 2500, 3000, 4000, 5000, 6000, 8000)
TC_AUX = {"secundario_1a": "secundário 1 A com a relação equivalente (ex. 4000/5 → 800/1)",
          "mesma_relacao": "mesma relação dos principais",
          "intermediario": "TC do tamanho do alimentador + TC intermediário que iguala a relação",
          "nao": "sem TC auxiliar (só com modo mestre/escravo confirmado pelo fabricante)"}


def _tc(ped, res, n_alim=1, I_alim=None):
    """TC do AHF/SVG pelo manual (v1.44.0/v1.45.0): relação 1,2 × corrente da barra; com VÁRIOS módulos o fabricante pede TC do
    lado da CARGA – do lado da rede (TC na entrada do QGBT, filtro ligado num disjuntor do mesmo barramento) exige um 2º jogo de
    TC no(s) alimentador(es) do filtro, com os secundários em oposição (Sinexcel apêndice VII; CoePower só até o manual V1.2 – desde a V1.5.3 um jogo basta). O TC
    auxiliar precisa dar a MESMA corrente secundária para a mesma corrente primária: secundário 1 A com relação ÷ 5
    (4000/5 ≡ 800/1, tamanho normal), mesma relação, ou TC menor + intermediário."""
    rd, cg = res["rede"], res["carga"]
    esc = res.get("escolha") or {}
    I_tc = max(rd["I_trafo"], cg["I1"] * 1.1) * 1.2
    prim = next((x for x in PRIM_TC if x >= I_tc), 8000)
    n = int(esc.get("n") or 1)
    In_mod = float((esc.get("modulo") or {}).get("corrente_a") or 0)
    I_alim = I_alim or n * In_mod
    mt = montagem_fab(ped)
    pos = getattr(ped, "tc_posicao", "auto") or "auto"
    multi = n > 1 and mt.get("tc_multimodulo") == "carga"
    if pos == "auto":
        pos = "rede"                       # retrofit típico: filtro num disjuntor reserva do QGBT, TC na entrada do trafo
    precisa = multi and pos == "rede"
    a_rec = "secundario_1a" if precisa else "nao"
    a_val = getattr(ped, "tc_auxiliar", "auto") or "auto"
    a_val = a_rec if (a_val == "auto" or a_val not in TC_AUX or not precisa) else a_val
    aux = precisa and a_val != "nao"
    rel_aux, interm = None, None
    if aux:
        if a_val == "secundario_1a":
            rel_aux = f"{prim // 5}/1 A"
            if prim / 5 * 1.2 < I_alim:    # fator térmico 1,2: alimentador maior que isso → TC menor + intermediário
                a_val = "intermediario"
        if a_val == "mesma_relacao":
            rel_aux = f"{prim}/5 A"
        if a_val == "intermediario":
            p2 = next((x for x in PRIM_TC if x >= I_alim * 1.2), 8000)
            rel_aux = f"{p2}/5 A"
            interm = f"5/{5 * p2 / prim:.3g} A (relação {prim / p2:.3g}:1)"
    va_cabo = 25 * 2 * 15 * 0.0087        # 5 A no laço de 15 m de 2,5 mm² (ida e volta)
    va_mod = float(mt.get("consumo_tc_va_por_modulo") or 5)   # v1.49.6: consumo declarado pelo fabricante (CoePower 0,8 VA); sem dado, 5 VA
    va = va_mod * n + va_cabo + 2
    va_n = next((x for x in VA_PADRAO if x >= va), 100)
    if pos == "carga":
        txt = ("lado da CARGA: TC no barramento DEPOIS do ponto de ligação do filtro (o filtro ligado entre o trafo e os TC), "
               "medindo só a corrente das cargas")
    else:
        txt = "lado da REDE: TC na entrada do trafo/QGBT, medindo carga + filtro"
        if aux:
            txt += (f"; TC AUXILIAR {rel_aux}" + (f" + intermediário {interm}" if interm else "") + f" em cada alimentador do filtro "
                    f"({n_alim} jogo(s) de 3), secundários ligados em oposição aos principais – os módulos passam a ver só a carga "
                    "(IHM em 'lado da carga', Sinexcel apêndice VII)")
        elif precisa:
            txt += "; SEM TC auxiliar – só se o fabricante confirmar por escrito o modo mestre/escravo com um jogo de TC"
    dec = dict(recomendado=a_rec, valor=a_val if precisa else "nao", texto=TC_AUX.get(a_val if precisa else "nao"),
               motivo=("TC na rede com vários módulos: o fabricante pede o jogo auxiliar; o secundário de 1 A dá a relação equivalente "
                       "com TC de tamanho normal" if precisa else
                       ("não precisa: o fabricante aceita UM jogo de TC (rede ou carga) passando por todos os módulos – "
                        + (mt.get("tc_ref") or "manual do fabricante")) if mt.get("tc_multimodulo") == "rede_ou_carga" and n > 1 else
                       "não precisa (TC do lado da carga ou um módulo só)"))
    return dict(relacao=f"{prim}/5 A", classe="0,5", qtd=3, tipo="janela ou núcleo partido", carga_va=f"≥ {va_n} VA",
                local=txt, posicao=pos, posicao_txt=("lado da carga" if pos == "carga" else "lado da rede"), auxiliar=aux,
                qtd_aux=3 * n_alim if aux else 0, relacao_aux=rel_aux, intermediario=interm, n_por_sistema=n, decisao_aux=dec,
                sem_aux_pendente=precisa and not aux,
                cabo=mt.get("cabo_sinal_tc") or "2 × 2,5 mm² blindado (até 15 m) / 2 × 4 mm² (15–30 m)",
                serie=mt.get("tc_serie") or "secundários em série por todos os módulos e retorno ao S2",
                ref=("Manual do fabricante – vários módulos: TC do lado da carga, ou 2º jogo de TC do lado da rede (Sinexcel Ultra "
                     "AHF apêndice VII)" if multi else (mt.get("tc_ref") or "Manual do fabricante (malha fechada)")))


def lista_material(ped, res, pn):
    """Lista de material do painel (montadora) – sem os módulos (fornecimento do fabricante via Electric)."""
    pr, esc = pn["protecao"], res["escolha"]
    m = esc["modulo"]
    L = []
    if pn["tipo"] == "armario":
        if any(c["tipo"] == "entrada" for c in pn["colunas"]):
            L.append((f"Coluna de entrada {pn['colunas'][0]['largura']} mm (mesma altura dos armários) com barramento e saídas", 1, "pç"))
    elif pn["tipo"] == "rack":
        for c in pn["colunas"]:
            L.append((f"Coluna {c['largura']} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm, base 100 mm, "
                      + ("portas frontal e traseira perfuradas (área livre ≥ 45 %)" if pn["termica"].get("exaustao") != "teto"
                         else "porta frontal com grelhas e filtro, exaustores no teto"), 1, "pç"))
        L.append((f"Par de trilhos de apoio (cantoneira 30 × 30 mm, aço galvanizado) para {m['modelo']}, presos à placa frontal e aos "
                  f"montantes traseiros, carga ≥ {pn['modulo']['peso_kg']:.0f} kg", esc["n"], "par"))
        L.append(("Montantes de montagem traseiros (perfil perfurado 30 × 30) para os trilhos, um par por coluna de módulos",
                  sum(1 for c in pn["colunas"] if c.get("modulos")), "par"))
        L.append(("Defletor horizontal (chapa 2 mm) entre a placa frontal e a placa dos disjuntores + vedação das frestas (escova/espuma)",
                  sum(1 for c in pn["colunas"] if c.get("modulos")), "cj"))
        L.append(("Canaletas 80 × 60 mm com tampa: vertical de FORÇA e de SINAL atrás de cada coluna + horizontal sob os disjuntores", 1, "lote"))
        if pn["termica"].get("exaustores_por_coluna"):
            L.append((f"Exaustor de teto {pn['termica']['exaustor']}", pn["termica"]["exaustores_por_coluna"] * sum(1 for c in pn["colunas"] if c["modulos"]), "pç"))
    else:
        L.append(("Quadro de proteção de sobrepor IP54 para os disjuntores dos módulos", 1, "pç"))
    gabs = pn.get("gabinetes") or [dict(geral=dict(In=pr["geral"]["In"], tipo=pr["geral"]["tipo"], tag="-Q0"), alimentador=True)]
    from collections import Counter
    for (In_, tp), q in Counter((g["geral"]["In"], g["geral"]["tipo"]) for g in gabs if g["alimentador"]).items():
        L.append((f"Disjuntor geral tripolar {In_} A {tp} Icu ≥ {pr['geral']['Icu_ka']} kA {ped.tensao_v:g} V, com manopla rotativa na porta"
                  + (" (um por gabinete)" if len(gabs) > 1 else ""), q, "pç"))
    if pr.get("por_modulo", True):
        L.append((f"Disjuntor tripolar {pr['modulo']['In']} A MCCB Icu ≥ {pr['modulo']['Icu_ka']} kA (um por módulo)", esc["n"], "pç"))
    L.append((f"Barramento Cu {pr['barramento']['barra']} mm (fases" + (" + neutro" if ped.fios == "3P4W" else "") + "), Icw ≥ "
              f"{pr['barramento']['Icw_ka']} kA 1 s, isoladores e suportes", 1, "cj"))
    c_man, c_rec = cabo_modulo(ped, m)
    if c_man:
        pe = next((x for x in BITOLAS if x >= (c_rec / 2 if c_rec > 35 else c_rec)), c_rec)
        L.append((f"Cabo flexível {c_rec} mm² Cu 90 °C 0,6/1 kV " + ("disjuntor → módulo" if pr.get("por_modulo", True) else
                  "barramento → módulo (ramal curto, sem disjuntor por módulo)") + " (fases" + (" + N" if ped.fios == "3P4W" else "")
                  + f") + PE {pe} mm²" + (f" – manual pede {c_man:g} mm² e uma bitola acima pela corrente de alta frequência"
                                          if c_rec != c_man else ""), esc["n"], "cj"))
    mt = montagem_fab(ped)
    dr = m.get("desenho_rack") or {}
    if pn["tipo"] == "rack" and dr.get("recorte_mm"):
        cols = sum(1 for c in pn["colunas"] if c.get("modulos"))
        L.append((f"Placa frontal de montagem dos módulos, chapa 2 mm, com recorte {dr['recorte_mm'][0]} × {dr['recorte_mm'][1]} mm por "
                  f"módulo e furação {dr['furos_mm'][0]} × {dr['furos_mm'][1]} mm ({dr.get('fixacao', '')}); separa o ar frio (frente) "
                  "do quente (trás) – vedar as frestas", cols, "pç"))
    tc = pn["tc"]
    L.append((f"TC {tc['relacao']} classe {tc['classe']} {tc['tipo']}, {tc['carga_va']} – {tc['posicao_txt']} (instalado no QGBT)",
              tc["qtd"], "pç"))
    if tc.get("auxiliar"):
        L.append((f"TC AUXILIAR {tc.get('relacao_aux') or tc['relacao']} classe {tc['classe']} {tc['tipo']} – no alimentador de cada "
                  "gabinete do filtro, secundários em oposição aos TC principais", tc["qtd_aux"], "pç"))
        if tc.get("intermediario"):
            L.append((f"TC intermediário {tc['intermediario']} (iguala a relação do auxiliar à dos principais)", tc["qtd_aux"], "pç"))
    L.append((f"Cabo de sinal dos TC: {tc['cabo']}", 1, "lote"))
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    L.append(("Bornes seccionáveis de curto-circuito para TC (um por fase e por jogo de TC) + bornes " +
              ("de comando, RS485 e 24 Vcc" if cmd_ext else "RS485/Modbus da IHM para o supervisório"), 1, "cj"))
    if esc["n"] > 1 or mt.get("ihm"):
        L.append(("Cabo RS485 par trançado blindado 2 × 0,5 mm² + GND em cadeia módulo a módulo até a IHM + resistor de terminação 120 Ω "
                  "(igual ao esquema elétrico)", 1, "lote"))
        L.append(("Recorte na porta e fixação da IHM 7\" (a IHM vem com os módulos, do fabricante dos módulos) – uma por gabinete, ou uma "
                  "mestre se o fabricante recomendar", len(pn.get("gabinetes") or [1]), "pç"))
    n_g = len(gabs)                                 # v1.49.7 (auditoria C6): mesma quantidade e ajuste do esquema elétrico (-B?1 50 °C)
    if cmd_ext:
        L.append(("Termostato NA de alarme no compartimento traseiro (ar quente), ajuste 50 °C (-B?1 do esquema), um por gabinete", n_g, "pç"))
    if getattr(ped, "poeira", "limpa") != "limpa":
        L.append(("Mantas filtrantes G3/G4 nas entradas de ar da porta frontal (troca mensal)", 1, "cj"))
    if cmd_ext and getattr(ped, "umidade_condensacao", False):
        L.append(("Resistência de aquecimento + higrostato por coluna (anticondensação)", len(pn.get("colunas") or [1]), "cj"))
    if cmd_ext:                                     # v1.50.0 (REQ-ATV-025): só com comando externo
        L.append((f"DPS classe II 3P+PE {ped.tensao_v:g} V, In 20 kA, Imax 40 kA, Up ≤ 1,8 kV (IEC 61643-11) – -F?1, um por gabinete", n_g, "pç"))
        L.append(("Seccionador-fusível 3P de retaguarda do DPS (-F?4), fusível gG no valor MÁXIMO indicado pelo fabricante do DPS "
                  "(IEC 61643-12) – um por gabinete", n_g, "pç"))
        L.append(("Comando por gabinete, conforme o esquema elétrico: transformador -T?1, fusíveis -F?2, disjuntor 2P -F?3, emergência -S?0, "
                  "sinaleiros -H?1/-H?2/-H?3, relé -K?1, fonte 24 Vcc -G?1 (se usada) e bornes -X?3/-X?4", n_g, "cj"))
    L.append(("Barra PE de cobre e cordoalhas de aterramento de portas e estrutura", 1, "cj"))
    L.append(("Placas de passagem de cabos (base) com prensa-cabos", 1, "cj"))
    if cmd_ext:
        L.append(("Iluminação interna e tomada de serviço", 1, "cj"))
    L.append(("Plaquetas de identificação, etiqueta de arco elétrico, diagrama na porta e tabela de endereços dos módulos", 1, "cj"))
    return L
