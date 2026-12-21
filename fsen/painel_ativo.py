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
GAP_MOD = 50             # entre módulos (ar e cabos)
ESTRUTURA = 100          # perfis superior + inferior
ZONA_BASE = 200          # entrada de cabos, placa de passagem, barra PE
ZONA_BARRA = 150         # barramento principal no topo
FILEIRA_DISJ = 220       # altura de uma fileira de disjuntores de módulo
ZONA_GERAL_MCCB = 320    # disjuntor geral em caixa moldada no topo da 1ª coluna
DT_K = 10.0              # elevação do ar do PAINEL fechado com exaustor (mesmo critério do banco)
DT_MOD = 15.0            # elevação do ar ATRAVÉS do módulo (ventiladores próprios, frente → trás) – típico de eletrônica de potência
V_GRELHA = 2.0           # m/s máximos na área livre da porta perfurada
ABERTURA_PERF = 0.45     # área livre da chapa perfurada

# disjuntores (orientativo): In, tipo, largura × altura (mm), perdas totais 3 polos a In (W)
DISJ = [(40, "MCCB", 75, 130, 6), (63, "MCCB", 75, 130, 9), (100, "MCCB", 105, 161, 14), (125, "MCCB", 105, 161, 18),
        (160, "MCCB", 105, 161, 24), (200, "MCCB", 105, 161, 30), (250, "MCCB", 105, 161, 38), (400, "MCCB", 140, 255, 60),
        (630, "MCCB", 140, 255, 95), (800, "ACB", 280, 320, 110), (1000, "ACB", 280, 320, 130), (1250, "ACB", 280, 320, 160),
        (1600, "ACB", 280, 320, 200), (2000, "ACB", 440, 430, 260), (2500, "ACB", 440, 430, 330), (3200, "ACB", 440, 430, 420),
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
    Icc_ka = res["rede"]["Isc_a"] / 1000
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
    peso_mod = float(((m.get("montagens") or {}).get(mont) or {}).get("peso_kg") or 0) or In_mod * KG_POR_A
    peso_est = not ((m.get("montagens") or {}).get(mont) or {}).get("peso_kg")

    if mont == "parede":
        return _parede(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka)
    if mont == "armario":
        return _armario(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka, alt, prof_max)

    larg = _std(w + FOLGA_LARG, LARG_COLS) or LARG_COLS[-1]
    prof = _std(d + FOLGA_PROF, PROF_COLS) or PROF_COLS[-1]
    por_fileira = max(1, int((larg - FOLGA_LARG) // (dm[2] + 20)))
    h_int = alt - ESTRUTURA - ZONA_BASE
    # limite térmico de módulos por coluna (v1.39.0): o ar de cada módulo passa pela porta perfurada (frente → trás)
    # ou sai pelos exaustores do teto; acima disso a coluna recebe menos módulos
    p_mod_w = float(esc["perdas_kw"]) * 1000 / n
    q_mod = float(m.get("vazao_m3h") or 0) or 3.1 * (p_mod_w + dm[4]) / DT_MOD
    A_porta = (larg - 100) / 1000 * (alt - 300) / 1000 * ABERTURA_PERF
    if exaustao == "teto":
        ex = PG.EXAUSTOR_REAL
        n_fan = max(1, int((larg - 60) // (ex["L"] + 30)) * max(1, int((prof - 60) // (ex["A"] + 30))))
        k_term = int(n_fan * ex["q60"] * PG.K_GRELHA // (3.1 * (p_mod_w + dm[4]) / DT_K))
    else:
        k_term = int(A_porta * V_GRELHA * 3600 // q_mod)
    colunas = []
    entrada_acb = dg[1] == "ACB"
    if entrada_acb:
        colunas.append(dict(tipo="entrada", largura=800 if dg[0] >= 2000 else 600, modulos=[], fileiras=0,
                            conteudo=[f"Disjuntor geral -Q0 {dg[0]} A ({dg[1]}) Icu {icu} kA", "Barramento principal " + barra[0],
                                      "Multimedidor / IHM", "Entrada de cabos " + pr["alimentacao"]["cabos"]]))
    rest, k_mod = n, 0
    while rest > 0:
        primeira = not colunas
        topo_fixo = ZONA_BARRA + (ZONA_GERAL_MCCB if (primeira and not entrada_acb) else 0)
        cabe = 0
        for k in range(min(rest, max(k_term, 1)), 0, -1):
            topo = topo_fixo + math.ceil(k / por_fileira) * FILEIRA_DISJ
            if k * (h + GAP_MOD) - GAP_MOD <= h_int - topo:
                cabe = k
                break
        if cabe == 0:
            chk("Altura do painel", f"{alt:.0f} mm", f"cabe ao menos 1 módulo de {h:.0f} mm + disjuntores", False, "Arranjo")
            break
        idx = list(range(k_mod, k_mod + cabe))
        cont = (["Disjuntor geral -Q0 " + f"{dg[0]} A ({dg[1]}) Icu {icu} kA"] if (primeira and not entrada_acb) else [])
        cont += ["Barramento " + barra[0], f"{cabe} disjuntor(es) {dm[0]} A em {math.ceil(cabe / por_fileira)} fileira(s)",
                 f"{cabe} × {m['modelo']}"]
        colunas.append(dict(tipo="modulos", largura=larg, modulos=idx, fileiras=math.ceil(cabe / por_fileira),
                            topo_mm=topo_fixo + math.ceil(cabe / por_fileira) * FILEIRA_DISJ, conteudo=cont, geral=primeira and not entrada_acb))
        k_mod += cabe
        rest -= cabe
    L = sum(c["largura"] for c in colunas)
    chk("Módulos por coluna", f"{max(len(c['modulos']) for c in colunas)} (limite térmico {k_term})",
        "ar suficiente para todos os módulos da coluna", k_term >= 1, "IEC/TR 60890 – a quantidade por coluna já é limitada pela ventilação",
        None if k_term >= 1 else "REPROVADO")

    # ---------- térmica (por coluna de módulos: os ventiladores dos módulos empurram o ar frente → trás)
    p_disj = n * dm[4] + dg[4]
    p_barra = 0.10 * p_disj
    p_cmd = 40.0
    P = n * p_mod_w + p_disj + p_barra + p_cmd
    term = dict(perdas_w=dict(modulos=round(n * p_mod_w), disjuntores=round(p_disj), barramento=round(p_barra), comando=p_cmd, total=round(P)))
    pior = max((c for c in colunas if c["modulos"]), key=lambda c: len(c["modulos"]))
    P_col = len(pior["modulos"]) * (p_mod_w + dm[4] * 1.1) + (dg[4] if pior.get("geral") else 0)
    Q_col = len(pior["modulos"]) * q_mod
    A_livre = Q_col / 3600 / V_GRELHA
    term.update(coluna_pior_w=round(P_col), vazao_coluna_m3h=round(Q_col), area_livre_m2=round(A_livre, 2), area_porta_m2=round(A_porta, 2),
                vazao_total_m3h=round(n * q_mod), carga_termica_sala_kw=round(P / 1000, 1), exaustao=exaustao,
                vazao_modulo_m3h=round(q_mod), vazao_fonte="catálogo" if m.get("vazao_m3h") else f"estimada 3,1·P/ΔT com ΔT {DT_MOD:g} K no módulo",
                max_por_coluna_termico=k_term)
    if not m.get("vazao_m3h"):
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
    chk("Temperatura do ar na frente dos módulos", f"{ped.amb_c:g} °C (ar da sala)", f"≤ {tmax:g} °C (fabricante)", ped.amb_c <= tmax,
        "Manual do fabricante – acima disso, climatizar a sala")
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga", "prever exaustão/ar-condicionado da sala", True,
        "Projeto da sala elétrica", "INFO")

    # ---------- verificações dimensionais e de curto
    chk("Profundidade do painel", f"{prof:.0f} mm (módulo {d:.0f} + {FOLGA_PROF} mm)", f"≤ {prof_max:.0f} mm (pedido)", prof <= prof_max,
        "Pedido do cliente / sala")
    chk("Altura do painel", f"{alt:.0f} mm + base 100 mm", "pedido", True, "Pedido do cliente", "INFO")
    if L > 2400:
        chk("Largura total", f"{L:.0f} mm em {len(colunas)} colunas", "transporte em seções de até 2400 mm", True,
            "Logística – dividir em seções de transporte", "ATENÇÃO")
    chk("Capacidade de interrupção (Icu) e barramento (Icw)", f"{icu} kA", f"≥ Icc na barra {Icc_ka:.1f} kA", icu >= Icc_ka,
        "IEC 61439-1 10.11 / IEC 60947-2")
    chk("Barramento principal", f"Cu {barra[0]} mm ({barra[1]} A)", f"≥ disjuntor geral {dg[0]} A", barra[1] >= dg[0],
        "IEC 61439-1 10.10 (orientativo DIN 43671)")
    chk("Disjuntor de cada módulo", f"{dm[0]} A", f"{esc.get('disjuntor_fonte', '')}", True, m.get("fonte", "catálogo"), "INFO")
    chk("Afastamentos na sala", "frente ≥ 1000 mm; trás ≥ 600 mm" if exaustao != "teto" else "frente ≥ 1000 mm; trás ≥ 100 mm",
        "saída de ar e manutenção", True, "Manual do fabricante / NBR 5410 (passagens)", "INFO")
    if esc.get("n_sistemas", 1) > 1:
        chk("Sistemas independentes", f"{esc['n_sistemas']} sistemas (máx. {esc['nmax']} módulos cada)",
            "cada sistema com seu jogo de TCs e IHM", True, "Catálogo do fabricante", "ATENÇÃO")

    if exaustao == "teto":                          # compara com ar frente → trás (padrão dos módulos em rack)
        import copy
        p2 = copy.copy(ped)
        p2.exaustao = "frente_tras"
        alt2 = projetar(p2, res)
        if alt2 and alt2["dim_mm"]["largura"] < L:
            chk("Exaustão pelo teto × ar frente → trás", f"teto: {len(colunas)} colunas / {L:.0f} mm",
                f"frente → trás: {len(alt2['colunas'])} colunas / {alt2['dim_mm']['largura']:.0f} mm", True,
                "Recomendado ar frente → trás (portas perfuradas) – os módulos já têm ventiladores próprios", "ATENÇÃO")
    peso = sum(PESO_COL.get(c["largura"], 150) for c in colunas) + n * peso_mod + (60 if entrada_acb else 25)
    return dict(tipo="rack", colunas=colunas, dim_mm=dict(largura=L, altura=alt, profundidade=prof, base=100),
                modulo=dict(modelo=m["modelo"], dim=[w, d, h], peso_kg=peso_mod, peso_estimado=peso_est, n=n),
                protecao=pr, termica=term, peso_kg=round(peso), peso_estimado=peso_est, verificacoes=ver,
                tc=_tc(ped, res), ip="IP21 (portas perfuradas)" if exaustao != "teto" else "IP31 (exaustor com filtro)")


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


def _tc(ped, res):
    """TC do AHF/SVG pelo manual (v1.44.0): relação 1,2 × corrente da barra; com VÁRIOS módulos o fabricante pede TC do lado
    da CARGA – do lado da rede (TC na entrada do QGBT, filtro ligado num disjuntor do mesmo barramento) exige um 2º jogo de TC,
    da mesma relação, nos cabos de saída do filtro, com os secundários em oposição (CoePower AHF pág 129)."""
    rd, cg = res["rede"], res["carga"]
    esc = res.get("escolha") or {}
    I_tc = max(rd["I_trafo"], cg["I1"] * 1.1) * 1.2
    prim = next((x for x in (150, 200, 250, 300, 400, 500, 600, 800, 1000, 1200, 1500, 1600, 2000, 2500, 3000, 4000, 5000, 6000, 8000)
                 if x >= I_tc), 8000)
    n_sis = esc.get("n_sistemas", 1) or 1
    n = int(esc.get("n") or 1)
    n_sis_mod = math.ceil(n / n_sis)
    mt = montagem_fab(ped)
    pos = getattr(ped, "tc_posicao", "auto") or "auto"
    multi = n_sis_mod > 1 and mt.get("tc_multimodulo") == "carga"
    if pos == "auto":
        pos = "rede"                       # retrofit típico: filtro num disjuntor reserva do QGBT, TC na entrada do trafo
    aux = multi and pos == "rede"
    va_cabo = 25 * 2 * 15 * 0.0087        # 5 A no laço de 15 m de 2,5 mm² (ida e volta)
    va = 5 * n_sis_mod + va_cabo + 2
    va_n = next((x for x in VA_PADRAO if x >= va), 100)
    if pos == "carga":
        txt = ("lado da CARGA: TC no barramento DEPOIS do ponto de ligação do filtro (o filtro ligado entre o trafo e os TC), "
               "medindo só a corrente das cargas")
    else:
        txt = ("lado da REDE: TC na entrada do trafo/QGBT, medindo carga + filtro" + (
            "; com vários módulos: 2º jogo de TC da MESMA relação nos cabos de saída do painel do filtro, secundários em oposição "
            "aos principais (a soma vira a corrente da carga)" if aux else ""))
    return dict(relacao=f"{prim}/5 A", classe="0,5", qtd=3 * n_sis, tipo="janela ou núcleo partido", carga_va=f"≥ {va_n} VA",
                local=txt, posicao=pos, posicao_txt=("lado da carga" if pos == "carga" else "lado da rede"), auxiliar=aux,
                qtd_aux=3 * n_sis if aux else 0, n_por_sistema=n_sis_mod,
                cabo=mt.get("cabo_sinal_tc") or "2 × 2,5 mm² blindado (até 15 m) / 2 × 4 mm² (15–30 m)",
                serie=mt.get("tc_serie") or "secundários em série por todos os módulos e retorno ao S2",
                ref=("Manual do fabricante – vários módulos: TC do lado da carga, ou 2º jogo de TC do lado da rede (CoePower AHF "
                     "pág 129)" if multi else "Manual do fabricante (malha fechada)"))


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
        L.append((f"Trilhos/suportes de rack para {m['modelo']} (perfil telescópico, carga ≥ {pn['modulo']['peso_kg']:.0f} kg)", esc["n"], "par"))
        if pn["termica"].get("exaustores_por_coluna"):
            L.append((f"Exaustor de teto {pn['termica']['exaustor']}", pn["termica"]["exaustores_por_coluna"] * sum(1 for c in pn["colunas"] if c["modulos"]), "pç"))
    else:
        L.append(("Quadro de proteção de sobrepor IP54 para os disjuntores dos módulos", 1, "pç"))
    L.append((f"Disjuntor geral -Q0 tripolar {pr['geral']['In']} A {pr['geral']['tipo']} Icu ≥ {pr['geral']['Icu_ka']} kA {ped.tensao_v:g} V", 1, "pç"))
    L.append((f"Disjuntor tripolar {pr['modulo']['In']} A MCCB Icu ≥ {pr['modulo']['Icu_ka']} kA (um por módulo)", esc["n"], "pç"))
    L.append((f"Barramento Cu {pr['barramento']['barra']} mm (fases" + (" + neutro" if ped.fios == "3P4W" else "") + "), Icw ≥ "
              f"{pr['barramento']['Icw_ka']} kA 1 s, isoladores e suportes", 1, "cj"))
    c_man, c_rec = cabo_modulo(ped, m)
    if c_man:
        pe = next((x for x in BITOLAS if x >= (c_rec / 2 if c_rec > 35 else c_rec)), c_rec)
        L.append((f"Cabo flexível {c_rec} mm² Cu 90 °C 0,6/1 kV disjuntor → módulo (fases" + (" + N" if ped.fios == "3P4W" else "")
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
        L.append((f"TC AUXILIAR {tc['relacao']} classe {tc['classe']} {tc['tipo']} – nos cabos de saída do painel do filtro, "
                  "secundários em oposição aos TC principais", tc["qtd_aux"], "pç"))
    L.append((f"Cabo de sinal dos TC: {tc['cabo']}", 1, "lote"))
    L.append(("Bornes seccionáveis de curto-circuito para TC (um por fase e por jogo de TC) + bornes de comando, RS485 e 24 Vcc", 1, "cj"))
    if esc["n"] > 1 or mt.get("ihm"):
        L.append(("Cabo RS485 par trançado blindado 2 × 0,75 mm² em cadeia módulo a módulo até a IHM + resistor de terminação 120 Ω", 1, "lote"))
        L.append(("IHM central do fabricante (multi-módulo) com recorte na porta – CONFIRMAR se vem com os módulos", esc.get("n_sistemas", 1), "pç"))
    L.append(("Termostato de alarme no compartimento traseiro (ar quente), ajuste 45 °C, contato seco para o supervisório", 1, "pç"))
    if getattr(ped, "poeira", "limpa") != "limpa":
        L.append(("Mantas filtrantes G3/G4 nas entradas de ar da porta frontal (troca mensal)", 1, "cj"))
    if getattr(ped, "umidade_condensacao", False):
        L.append(("Resistência de aquecimento + higrostato por coluna (anticondensação)", len(pn.get("colunas") or [1]), "cj"))
    L.append(("DPS classe II (tipo 2) na entrada do painel, 3 polos, Uc ≥ 1,1 × tensão de fase", 1, "pç"))
    L.append(("Barra PE de cobre e cordoalhas de aterramento de portas e estrutura", 1, "cj"))
    L.append(("Placas de passagem de cabos (base) com prensa-cabos", 1, "cj"))
    L.append(("Iluminação interna e tomada de serviço", 1, "cj"))
    L.append(("Plaquetas de identificação, etiqueta de arco elétrico, diagrama na porta e tabela de endereços dos módulos", 1, "cj"))
    return L
