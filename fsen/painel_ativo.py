"""Painel do SVG / AHF (módulos de filtro ativo em rack) – v1.39.0 (fase 2).

Arranjo (padrão dos fabricantes de módulos em rack – CoePower, Sinexcel, Schaffner):
  • colunas de 600/800/1000 mm; módulos empilhados na vertical com 50 mm entre eles;
  • ar FRENTE → TRÁS pelos ventiladores dos próprios módulos (portas perfuradas), ou exaustores no teto;
  • topo: barramento + disjuntor de cada módulo (fileiras); base: entrada de cabos e barra PE;
  • disjuntor geral ≤ 630 A no topo da 1ª coluna; acima disso, coluna de entrada com disjuntor aberto (ACB).
Térmica: perdas dos módulos (catálogo, ≤ 3 %) + disjuntores + barramento + comando. Vazão MÍNIMA por balanço V = 3,1·P/ΔT
(Q = ρ·cp·V̇·ΔT com ~4 % de margem – v1.54.0 (banca 05 1.2): não é a vazão do ventilador, que é pedida ao fabricante; o IEC/TR 60890
é método de convecção natural e não se aplica a ventilação forçada).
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
ORELHAS_PREMISSA_MM = 60   # v1.53.1 (auditoria 4): orelhas = corpo + 2 × 30 mm (furo M6 no centro do montante 30 mm) – PREMISSA sem desenho de rack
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
V_GRELHA = 2.0           # m/s máximos na área livre da porta perfurada – PREMISSA de projeto (nenhuma norma fixa; banca 05 1.5)
# v1.54.0 (banca H13): IP2X exige que a esfera de 12,5 mm não passe (IEC 60529) – furo de 20 mm é IP1X. Chapa perfurada de furo
# QUADRADO 10 mm em passo 14 mm (abertura ≤ 12 mm): área livre GEOMÉTRICA (10/14)² = 51 % – PREMISSA de desenho (furo redondo com a
# mesma área livre e abertura ≤ 12 mm também serve); a área das portas sai das faixas DESENHADAS (faixas_porta), não da porta inteira.
FURO_PORTA_MM, PASSO_PORTA_MM = 10.0, 14.0
ABERTURA_MAX_IP2X_MM = 12.0
ABERTURA_PERF = (FURO_PORTA_MM / PASSO_PORTA_MM) ** 2     # área livre da chapa perfurada (geometria do furo)
MARGEM_PERF_X = 45.0     # faixa perfurada começa a 45 mm de cada lado da coluna (mesma conta do 3D)
# v1.54.0 (banca 05 1.5): critério físico = perda de carga das 2 portas sobre a curva do ventilador do módulo. ζ da chapa perfurada fina
# (Idelchik, aproximação para placa de borda viva, referida à velocidade de face): ζ = (0,707·√(1−f) + 1 − f)² / f² – PREMISSA de
# cálculo; a pressão disponível do ventilador é dado do fabricante (pedido): até lá Δp só INFORMATIVO.
RHO_AR = 1.2             # kg/m³ (ar a ~20 °C, nível do mar)
# v1.54.0 (banca H15): raio mínimo de curvatura dos cabos do alimentador – dado do FABRICANTE DO CABO; sem catálogo: PREMISSA 8 × Ø
# (limite inferior da faixa típica 8–12 × Ø de cabo unipolar 0,6/1 kV na instalação; se não cabe com 8 × Ø, não cabe com o real)
K_RAIO_CABO = 8.0
RETA_BORNE_MM = 50.0     # trecho reto do cabo antes do borne (PREMISSA de montagem)

# disjuntores (orientativo): In, tipo, largura × altura (mm), perdas totais 3 polos a In (W)
DISJ = [(40, "MCCB", 75, 130, 6), (63, "MCCB", 75, 130, 9), (100, "MCCB", 105, 161, 14), (125, "MCCB", 105, 161, 18),
        (160, "MCCB", 105, 161, 24), (200, "MCCB", 105, 161, 30), (250, "MCCB", 105, 161, 38), (400, "MCCB", 140, 255, 60),
        (630, "MCCB", 140, 255, 95), (800, "MCCB", 210, 327, 110), (1000, "MCCB", 210, 327, 130), (1250, "MCCB", 210, 327, 160),
        (1600, "MCCB", 210, 327, 200), (2000, "ACB", 440, 430, 260), (2500, "ACB", 440, 430, 330), (3200, "ACB", 440, 430, 420),
        (4000, "ACB", 440, 430, 520)]
ICU = (25, 36, 50, 70, 100, 150)
# v1.54.0 (banca H11): barras de cobre NUAS (a barra especificada é Cu-ETP nua) – DIN 43671, CA, ar 35 °C, barra 65 °C (a capacidade
# no ar REAL da câmara traseira, com k2 e as harmônicas, é da memória elétrica: ativo_eletrico.capacidade_barra). Antes: 820 A sem
# fonte ("pintada × 0,8"). 50 × 10 = 852 A conferido pela banca nas tabelas que reproduzem a norma (Rittal/Druseidt); os demais
# valores são da mesma tabela, transcritos de memória – PREMISSA até a conferência na DIN 43671 (barras múltiplas: espaço = espessura).
T_AR_REF_BARRA, T_BARRA_REF_DIN = 35.0, 65.0
BARRAS = [("20 × 5", 274), ("30 × 5", 379), ("40 × 5", 482), ("50 × 5", 583), ("40 × 10", 715), ("50 × 10", 852),
          ("60 × 10", 985), ("80 × 10", 1240), ("100 × 10", 1490), ("2 × 80 × 10", 2110), ("2 × 100 × 10", 2560),
          ("3 × 100 × 10", 3450), ("4 × 100 × 10", 4000)]
BARRAS_FONTE = ("DIN 43671 (Cu nu, CA, ar 35 °C, barra 65 °C) – 50 × 10 = 852 A conferido; demais PREMISSA até a conferência na norma")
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


# ------------------------------------------------------------------ v1.54.0 (banca H11/H13): barra e portas – fontes únicas
def barra_mm(txt):
    """'50 × 10' → (1, 50, 10); '2 × 100 × 10' → (2, 100, 10). Mesma leitura do ativo_eletrico._barra_mm."""
    try:
        v = [float(x) for x in str(txt).replace(",", ".").replace("x", "×").split("×")]
        return (int(v[0]), v[1], v[2]) if len(v) == 3 else (1, v[0], v[1])
    except (ValueError, IndexError):
        return (1, 50.0, 10.0)


def barra_txt(n, larg, esp):
    t = f"{larg:g} × {esp:g}"
    return f"{int(n)} × {t}" if int(n or 1) > 1 else t


def barra_escolhida(pn, res=None):
    """v1.54.0 (banca H11): barra do barramento vertical ESCOLHIDA PELO CÁLCULO (res['eletrico']['barra'] = larg, esp, n, I_adm,
    criado pela memória elétrica) – com fallback seguro para a barra do painel (pn['protecao']['barramento']['barra']).
    Devolve dict(txt, n, larg, esp, pacote, I_adm, fonte). pacote = espessura do conjunto de UMA fase (n barras + (n−1) espaços
    iguais à espessura – arranjo da DIN 43671)."""
    b = ((pn or {}).get("protecao") or {}).get("barramento") or {}
    eb = (((res or {}).get("eletrico") or {}).get("barra") or {}) if res else {}
    if eb and (eb.get("larg") or eb.get("largura")):
        n = int(eb.get("n") or 1)
        larg = float(eb.get("larg") or eb.get("largura"))
        esp = float(eb.get("esp") or eb.get("espessura") or 10)
        I_adm = eb.get("I_adm")
        fonte = eb.get("fonte") or "memória de cálculo elétrica (capacidade no ar da câmara traseira)"
    else:
        n, larg, esp = barra_mm(b.get("barra", "50 × 10"))
        I_adm = b.get("I_adm")
        fonte = b.get("fonte") or BARRAS_FONTE
    return dict(txt=barra_txt(n, larg, esp), n=n, larg=larg, esp=esp, pacote=n * esp + (n - 1) * esp, I_adm=I_adm, fonte=fonte)


def sincronizar_calculo(pn, res):
    """v1.54.0 (banca H11/H15): depois da memória elétrica, o painel passa a usar a barra e o cabo do alimentador ESCOLHIDOS pelo
    cálculo (3D, 2D, executivo, lista de material e textos leem pn['protecao']). Idempotente; sem cálculo, nada muda."""
    if not pn or not res:
        return pn
    el = res.get("eletrico") or {}
    pr = pn.get("protecao") or {}
    b = pr.get("barramento")
    eb = el.get("barra") or {}
    if b is not None and eb and (eb.get("larg") or eb.get("largura")):
        be = barra_escolhida(pn, res)
        b.update(barra=be["txt"], fonte=be["fonte"])
        if be.get("I_adm"):
            b["I_adm"] = round(float(be["I_adm"]))
        for k_ in ("I_din", "T_ar", "T_barra", "kh"):
            if eb.get(k_) is not None:
                b[k_] = eb[k_]
        for c in pn.get("colunas") or []:
            if c.get("barra"):
                c["barra"] = be["txt"]
            c["conteudo"] = [(_re_barra(t, be["txt"]) if isinstance(t, str) else t) for t in (c.get("conteudo") or [])]
        for v in pn.get("verificacoes") or []:
            if str(v.get("item", "")).startswith("Barramento principal"):
                v.update(valor=f"Cu {be['txt']} mm nua" + (f": {float(be['I_adm']):.0f} A no ar da câmara traseira" if be.get("I_adm") else ""),
                         limite="IB dos módulos (sem sobrecarga – os módulos limitam a corrente); seção escolhida pela memória elétrica",
                         resultado="INFO", ref="DIN 43671 (barra nua) com k2 e harmônicas – memória de cálculo elétrica")
    cab = next((g.get("cabo") for g in (el.get("gabinetes") or []) if g.get("cabo")), None)
    if cab and cab.get("secao"):
        al = pr.setdefault("alimentacao", {})
        al["secao_mm2"] = float(cab["secao"])
        al["n_por_fase"] = int(cab.get("paralelos") or al.get("n_por_fase") or 1)
    return pn


def _re_barra(t, novo):
    import re as _re
    return _re.sub(r"(?<![\d,.])(\d+ × )?\d+ × \d+(?= |$|\))", novo, t, count=1) if ("arramento" in t) else t


def faixas_porta(Lc, zs, h, vert, lado, H=None, z_div=None):
    """v1.54.0 (banca H13 / 05 1.4): faixas PERFURADAS desenhadas numa porta (mesma regra do 3D – fonte única da área livre).
    zs = alturas da base de cada módulo da coluna; devolve [(x_off, z, L, A)] em mm (x_off a partir da lateral da coluna)."""
    L = float(Lc) - 2 * MARGEM_PERF_X
    if not zs:
        return []
    zs = sorted(zs)
    if vert and lado == "t":                       # traseira do padrão vertical: UMA janela na altura da pilha (saída do ar quente)
        return [(MARGEM_PERF_X, zs[0] - 10, L, zs[-1] + h + 10 - (zs[0] - 10))]
    out = [(MARGEM_PERF_X, z - 10, L, h + 20) for z in zs]
    if lado == "t" and H is not None and z_div is not None:
        out.append((MARGEM_PERF_X, z_div + 100, L, min(360, H - 200 - z_div - 100)))
    return out


def area_portas(Lc, k, h, gap, vert, H=None, z_div=None):
    """Área bruta e LIVRE (furo/passo da chapa) das faixas perfuradas da frente e de trás de uma coluna com k módulos (m²)."""
    zs = [j * (h + gap) for j in range(k)]
    out = {}
    for lado in ("f", "t"):
        br = sum(L * A for _x, _z, L, A in faixas_porta(Lc, zs, h, vert, lado, H, (zs[-1] + h + 100) if (zs and z_div is None and H) else z_div)) / 1e6
        out[lado] = dict(bruta=br, livre=br * ABERTURA_PERF)
    return out


def dp_porta(q_m3h, A_bruta_m2, f=None):
    """Perda de carga de UMA porta perfurada (Pa) – Idelchik, chapa fina (aproximação, PREMISSA de cálculo)."""
    f = f or ABERTURA_PERF
    if A_bruta_m2 <= 0:
        return float("inf")
    zeta = (0.707 * math.sqrt(1 - f) + 1 - f) ** 2 / f ** 2
    v = q_m3h / 3600 / A_bruta_m2
    return zeta * 0.5 * RHO_AR * v * v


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
    w_or = w + ORELHAS_PREMISSA_MM                  # v1.53.1 (auditoria 4): sem desenho de rack – orelhas PREMISSA (furo no centro do montante)
    if dr:                                          # v1.45.0: medidas do desenho dimensional do fabricante (mais completas)
        w, d, h = float(dr["largura_mm"]), float(dr["profundidade_mm"]), float(dr["altura_frente_mm"])
        w_or = float(dr.get("largura_orelhas_mm") or w)
    peso_mod = float(((m.get("montagens") or {}).get(mont) or {}).get("peso_kg") or 0) or In_mod * KG_POR_A
    peso_est = not ((m.get("montagens") or {}).get(mont) or {}).get("peso_kg")

    if mont == "parede":
        return _parede(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka)
    if mont == "armario":
        return _armario(ped, res, esc, pr, w, d, h, n, peso_mod, peso_est, ver, chk, Icc_ka, alt, prof_max)

    # v1.51.0: gabinete declarado pelo fabricante (ex.: CoePower SiC "more than 8 modules in an 800×800×2200 cabinet") sem desenho de
    # rack – usa o gabinete do fabricante; canaleta lateral e câmara fria da frente ficam com o espaço que sobra (mín. 50 mm cada),
    # câmara quente atrás mantida em CAMARA_TRAS. Sem isso: regra conservadora da v1.45.0.
    gf = m.get("gabinete_fabricante") or {}
    duto, pleno = DUTO_LAT, PLENO_FRENTE
    if gf and not dr:
        larg, prof = float(gf["largura_mm"]), float(gf["profundidade_mm"])
        duto = (larg - w - 2 * PERFIL_COL) / 2
        pleno = prof - d - CAMARA_TRAS - 2                 # v1.53.1: menos a chapa da placa frontal (2 mm) – mesma conta do 3D
        larg_min = w + 2 * (PERFIL_COL + 50)
        _lmin_txt = f"módulo {w:.0f} mm + 2 × coluna do gabinete {PERFIL_COL:.0f} mm + 2 × faixa lateral mínima 50 mm (PREMISSA)"
        chk("Gabinete declarado pelo fabricante", f"{larg:.0f} × {prof:.0f} mm: canaleta lateral {duto:.0f} mm, frente {pleno:.0f} mm, trás {CAMARA_TRAS} mm",
            "canaleta ≥ 50 mm e frente ≥ 50 mm (PREMISSA até o desenho de rack)", duto >= 50 and pleno >= 50,
            (f"brochura SiC do fabricante: mais de 8 módulos num gabinete {larg:.0f} × {prof:.0f} × 2200 mm"
             if str(m.get("tecnologia") or "") == "SiC" else _sem_marca(ped, gf.get("fonte", "catálogo")))
            + " – confirmar com o desenho de rack do fabricante", "ATENÇÃO" if duto >= 50 and pleno >= 50 else None)
        if duto < 50 or pleno < 50:
            gf = {}
    if not (gf and not dr):
        duto, pleno = DUTO_LAT, PLENO_FRENTE
        larg_min = max(w + 2 * (PERFIL_COL + DUTO_LAT), w_or + 2 * PERFIL_COL + 20)
        _lmin_txt = (f"módulo {w:.0f} mm ({w_or:.0f} com as orelhas) + 2 × coluna {PERFIL_COL:.0f} mm + 2 × canaleta lateral "
                     f"{DUTO_LAT:.0f} mm")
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
    # v1.54.0 (banca 05 1.4): área livre pela GEOMETRIA das faixas perfuradas desenhadas (antes: porta inteira × 45 % = 0,60 m²,
    # enquanto as faixas desenhadas davam 0,31 m²). Por módulo: faixa da frente (h + 20) e trecho da janela traseira (h + gap).
    a1 = min((larg - 2 * MARGEM_PERF_X) / 1000 * (h + 20) / 1000, (larg - 2 * MARGEM_PERF_X) / 1000 * (h + GAP_MOD) / 1000) * ABERTURA_PERF
    A_porta = a1 * max(1, n)                                  # provisório (coluna com todos os módulos); recalculado por coluna abaixo
    if exaustao == "teto":
        ex = PG.EXAUSTOR_REAL
        n_fan = max(1, int((larg - 60) // (ex["L"] + 30)) * max(1, int((prof - 60) // (ex["A"] + 30))))
        k_term = int(n_fan * ex["q60"] * PG.K_GRELHA // (3.1 * (p_mod_w + dm[4]) / DT_K))
    else:
        # cada módulo traz a SUA faixa perfurada (frente e trás): a área por módulo não depende de quantos há na coluna – a ventilação
        # não limita k; se a faixa de um módulo não bastar, a verificação "Área livre das portas" acusa (ajustar o furo/faixa no desenho)
        k_term = 99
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
    # v1.52.0 (REQ-ATV-029): 2 alimentadores no MESMO gabinete (padrão vertical) – cada metade dos módulos com o seu disjuntor
    # na parte de baixo e o seu barramento vertical traseiro (esquerda / direita), separados por barreira; cada alimentador vai a
    # uma reserva do QGBT. "gabs" = alimentadores; "colunas" = gabinetes físicos.
    alim2 = vert and int(getattr(ped, "alim_por_gabinete", 1) or 1) == 2
    gabs, colunas, k_mod = [], [], 0
    n_feed_tot = sum((2 if (alim2 and q > 1) else 1) for q in qtds)
    for j, q in enumerate(qtds):
        partes = [q - q // 2, q // 2] if (alim2 and q > 1) else [q]
        idx_col, gds = [], []
        for qq in partes:
            I_g = qq * In_mod
            dgj = _disj(1.25 * I_g)
            tg = f"-Q0{len(gabs) + 1}" if n_feed_tot > 1 else "-Q0"
            gabs.append(dict(n=qq, I=I_g, geral=dict(In=dgj[0], tipo=dgj[1], L=dgj[2], A=dgj[3], perdas=dgj[4], tag=tg),
                             alimentador=por_gab_feed or j == 0, coluna=j + 1, lado=(("esquerdo", "direito")[len(gds)] if len(partes) > 1 else "")))
            gds.append(gabs[-1]["geral"])
            idx_col += list(range(k_mod, k_mod + qq)); k_mod += qq
        fil = 0 if so_geral else math.ceil(q / por_fileira)
        dgj = _disj(1.25 * q * In_mod) if len(partes) == 1 else _disj(1.25 * partes[0] * In_mod)
        if len(partes) > 1:
            cont = [f"2 disjuntores gerais embaixo: " + " + ".join(f"{g_['tag']} {g_['In']} A ({g_['tipo']})" for g_ in gds) + f", Icu {icu} kA – um alimentador cada",
                    f"2 barramentos verticais traseiros {_barra(dgj[0])[0]} (esquerdo: {partes[0]} módulos; direito: {partes[1]} módulos) com barreira entre eles",
                    "Placa de advertência: DUAS ALIMENTAÇÕES – desligar os 2 disjuntores do QGBT antes de intervir"]
        else:
            cont = ([f"Disjuntor geral {gds[0]['tag']} {dgj[0]} A ({dgj[1]}) Icu {icu} kA"] if (por_gab_feed or j == 0) else
                    ["Acoplado ao gabinete 1 por barramento"])
            cont += ["Barramento " + _barra(dgj[0])[0] + (" + barramento vertical traseiro" if vert else "")]
        cont += ([] if so_geral else [f"{q} disjuntor(es) {dm[0]} A em {fil} fileira(s)"]) + [f"{q} × {m['modelo']}", "IHM 7\" na porta"]
        colunas.append(dict(tipo="modulos", largura=larg, modulos=idx_col, fileiras=fil, gabinete=j + 1,
                            topo_mm=ZONA_BARRA + zona_geral + fil * FILEIRA_DISJ, conteudo=cont, geral=por_gab_feed or j == 0,
                            geral_dados=gds[0], gerais=gds if len(partes) > 1 else None, alim2=len(partes) > 1,
                            partes=partes if len(partes) > 1 else None))
    entrada_acb = False
    if not por_gab_feed:                            # um geral só para o conjunto (gabinetes acoplados por barramento)
        gabs[0]["geral"].update(In=dg[0], tipo=dg[1], L=dg[2], A=dg[3], perdas=dg[4], tag="-Q0")
        colunas[0]["geral_dados"] = gabs[0]["geral"]
        colunas[0]["conteudo"][0] = f"Disjuntor geral -Q0 {dg[0]} A ({dg[1]}) Icu {icu} kA (todo o painel)"
    pr["gabinetes"] = [dict(n=g["n"], I=g["I"], geral=dict(In=g["geral"]["In"], tipo=g["geral"]["tipo"], tag=g["geral"]["tag"]),
                            alimentador=g["alimentador"], coluna=g.get("coluna"), lado=g.get("lado", "")) for g in gabs]
    pr["por_modulo"] = not so_geral
    dr_res = float(getattr(ped, "disj_reserva_a", 0) or 0)     # v1.49.2: cabe nos disjuntores reserva do QGBT?
    if dr_res > 0:
        n_al = len([g for g in gabs if g["alimentador"]]) if por_gab_feed else 1
        In_al = max(g["geral"]["In"] for g in gabs) if por_gab_feed else dg[0]
        nr = int(getattr(ped, "n_disj_reserva", 0) or 0)
        _pl = str((getattr(ped, "unifilar_cliente", None) or {}).get("ponto_ligacao", "")).lower()
        _ret = "retirad" in _pl or "sem disjuntor" in _pl          # v1.53.1 (auditoria 3, C2): gavetas reserva sem disjuntor
        chk("Disjuntor reserva do QGBT para o filtro", f"{n_al} × {In_al:.0f} A necessários",
            (f"{nr or n_al} gavetas reserva de {dr_res:.0f} A SEM disjuntor (-QF1…-QF{nr or n_al}): disjuntores novos fornecidos e "
             "instalados pela instaladora (RFQ de instalação)") if _ret else
            f"{nr or '?'} × {dr_res:.0f} A existentes", In_al <= dr_res and (nr == 0 or n_al <= nr),
            "NBR 5410 / fabricante (disjuntor 1,2–1,5 × In do filtro)" + ("" if In_al <= dr_res else
            " – não cabe: dividir em mais painéis/alimentadores ou trocar o disjuntor do QGBT")
            + ("" if nr else " – quantidade de disjuntores livres NÃO informada: confirmar no QGBT (existência, Icu e ajuste)"),
            None if (nr or In_al > dr_res) else "ATENÇÃO")
    if por_gab_feed:                                # cada gabinete com seu alimentador: o "geral" do resumo é o maior
        gmax = max(gabs, key=lambda g: g["geral"]["In"])["geral"]
        pr["geral"] = dict(In=gmax["In"], tipo=gmax["tipo"], Icu_ka=icu, I_calc=1.25 * max(g["I"] for g in gabs), por_gabinete=True)
        nc = max(1, math.ceil(gmax["In"] / CABO_240_A))
        n_gab_al = len([g for g in gabs if g["alimentador"]])
        pr["alimentacao"] = dict(cabos=f"{n_gab_al} alimentador{'es' if n_gab_al > 1 else ''}, cada um {nc} × 240 mm² Cu 90 °C por fase" + (" + neutro" if ped.fios == "3P4W" else "")
                                 + " + PE", n_por_fase=nc, n_alimentadores=n_gab_al)
        pr["barramento"] = dict(barra=_barra(gmax["In"])[0], I_adm=_barra(gmax["In"])[1], Icw_ka=icu)
        barra = _barra(gmax["In"])
    else:
        pr["alimentacao"]["n_alimentadores"] = 1
    for c in colunas:
        c["barra"] = _barra(c["geral_dados"]["In"])[0] if por_gab_feed else barra[0]
    if any(c.get("alim2") for c in colunas):
        chk("Duas alimentações no mesmo gabinete", " + ".join(f"gabinete {c['gabinete']}: {c['partes'][0]} + {c['partes'][1]} módulos, "
            + " + ".join(f"{g_['tag']} {g_['In']} A" for g_ in c["gerais"]) for c in colunas if c.get("alim2")),
            "2 manoplas externas com intertravamento de porta: a porta só abre com AS DUAS em OFF; mesmo assim o lado de linha dos 2 "
            "disjuntores e os cabos do QGBT continuam energizados – tampa IP2X nos bornes de entrada, barreira entre os 2 gerais, "
            "placa DUAS ALIMENTAÇÕES; para mexer nos disjuntores/cabos de entrada: abrir e bloquear as 2 reservas do QGBT; antes de tocar "
            "nos módulos, esperar a descarga dos capacitores do barramento CC (tempo do manual do fabricante)",
            True, "NBR IEC 61439-1/-2 (identificação dos circuitos e proteção contra choque) e NR-10 10.5 (desenergização de todas as fontes) – "
            "arranjo a confirmar com o fabricante dos módulos (bornes de força traseiros)", "ATENÇÃO")
        # PREMISSA do usuário (24/12/2026): "se um disjuntor 800 A desligar, o filtro inteiro vai ter que ser desligado ... ele não vai
        # trabalhar só com 4" – o filtro é UM sistema; a abertura de qualquer geral para todos os módulos
        # v1.54.0 (banca 06 8.4): a IHM é alimentada (24 Vcc) por UM módulo do alimentador de -Q01 (manual: sem paralelar fontes) –
        # se -Q01 abrir, a IHM apaga e a supervisão vê PERDA DE COMUNICAÇÃO (não a falha pela IHM); se -Q02 abrir, a IHM mostra a falha
        chk("Abertura de um dos 2 gerais", "PREMISSA: o filtro inteiro para sozinho – metade dos módulos sem tensão sai da CAN e o "
            "sistema entra em falha; nenhum contato nem comando do geral (nem do QGBT) é ligado ao filtro; abrindo o geral do "
            "alimentador que dá os 24 Vcc da IHM (-Q01), a IHM apaga e a supervisão do cliente vê PERDA DE COMUNICAÇÃO Modbus (tratar "
            "como alarme do filtro); abrindo o outro (-Q02), a IHM continua acesa e mostra a falha; religação manual no local depois "
            "de verificar a causa (alimentar a IHM dos 2 alimentadores só com aprovação escrita do fabricante dos módulos)"
            + (" – com o filtro parado, não há metade operando sem o mestre (TC)" if m.get("tc_so_mestre") else ""),
            "fabricante confirma que o sistema para (falha) ao perder metade dos módulos"
            + ("; a redundância N+1 vale para falha de um módulo, não de um alimentador" if esc.get("n_reserva") else ""), True, "premissa do usuário 24/12/2026 – confirmar com o fabricante", "ATENÇÃO")
    # verificações das decisões
    chk("Módulos por gabinete", " + ".join(str(q) for q in qtds) + f" em {n_gab} {'gabinete' if n_gab == 1 else 'gabinetes'} {larg:.0f} × {prof:.0f} × {alt:.0f} mm"
        + (f" – {len(gabs)} alimentadores (2 por gabinete)" if any(c.get("alim2") for c in colunas) else ""),
        f"≤ {k_lim} (escolha {k_max}; fabricante {k_cat or '—'}; altura {k_alt}; ventilação "
        + ("sem limite – uma faixa perfurada por módulo" if k_term >= 99 else str(k_term)) + ")", True,
        dec["por_gabinete"]["motivo"], "OK" if k_max == dec["por_gabinete"]["recomendado"] else "INFO")
    if esc.get("n_reserva"):
        chk("Módulos redundantes (N+1 ativo)", f"{esc['n_necessario']} necessários + {esc['n_reserva']} redundante, todos ligados",
            "com um módulo parado os outros cobrem a corrente necessária", True, dec["reserva"]["motivo"], "INFO")
    if not so_geral:
        chk("Proteção", f"MCCB {dm[0]} A por módulo + geral " + ("por gabinete (um alimentador cada)" if por_gab_feed else "único"),
            "seletividade: módulo abre antes do geral", dm[0] < min(g["geral"]["In"] for g in gabs), dec["protecao"]["motivo"])
    elif vert:
        _m2 = len(gabs) > len({g.get("coluna") or k for k, g in enumerate(gabs)})     # v1.53.1: 2 alimentadores no mesmo gabinete
        chk("Proteção", ("padrão vertical: um disjuntor geral por alimentador (" + " e ".join(g["geral"]["tag"] for g in gabs)
                         + ", embaixo, no mesmo gabinete), cada um com o seu barramento vertical traseiro (sem MCCB por módulo)") if _m2 else
            "padrão vertical: um disjuntor geral por painel, módulos no barramento vertical traseiro (sem MCCB por módulo)",
            ("proteção individual = a interna do módulo (fusível – confirmar com o fabricante); para retirar um módulo abrem-se OS DOIS "
             "gerais (a porta só abre com os dois em OFF)") if _m2 else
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
                _pl2 = str((getattr(ped, "unifilar_cliente", None) or {}).get("ponto_ligacao", "")).lower()
                _ret2 = "retirad" in _pl2 or "sem disjuntor" in _pl2
                _jq = len([x for x in gabs[:gabs.index(g) + 1] if x["alimentador"]])
                chk(f"Disjuntor de saída do QGBT (-QF{_jq})", (f"gaveta reserva {qg:.0f} A: disjuntor NOVO (instaladora)" if _ret2
                                                               else f"{qg:.0f} A disponível"),
                    f"≥ 1,25 × {(g['I'] if por_gab_feed else I_tot):.0f} A = {need:.0f} A", qg >= need,
                    "Pedido (unifilar do cliente) – se não bastar: um alimentador por gabinete ou trocar o disjuntor do QGBT")
    L = sum(c["largura"] for c in colunas)
    chk("Largura da coluna de módulos", f"{larg:.0f} mm (faixa lateral real {duto:.0f} mm de cada lado, por dentro das colunas)",
        f"≥ {larg_min:.0f} mm ({_lmin_txt})", True,
        "Desenho do fabricante; faixas laterais: barramento vertical (um em cada faixa com 2 alimentadores; canaleta de sinal na frente "
        "da faixa direita) – ver a verificação da faixa lateral do barramento" if gf and not dr else
        "Desenho do fabricante + canaleta de força de um lado e de sinal do outro")
    # ---------- térmica (por coluna de módulos: os ventiladores dos módulos empurram o ar frente → trás)
    p_disj = (0 if so_geral else n * dm[4]) + sum(g["geral"]["perdas"] for g in gabs if g["alimentador"])
    p_barra = 0.10 * p_disj
    p_cmd = 40.0 if getattr(ped, "comando_externo", False) else 0.0   # v1.50.0: sem comando externo
    P = n * p_mod_w + p_disj + p_barra + p_cmd
    term = dict(perdas_w={"modulos": round(n * p_mod_w), "disjuntores": round(p_disj), "barramento": round(p_barra), "comando": p_cmd, "total": round(P)})
    pior = max((c for c in colunas if c["modulos"]), key=lambda c: len(c["modulos"]))
    P_col = len(pior["modulos"]) * (p_mod_w + (0 if so_geral else dm[4]) * 1.1) + (pior["geral_dados"].get("perdas", 0) if pior.get("geral") else 0)
    if len([c for c in colunas if c["modulos"]]) == 1:      # v1.53.1 (auditoria 4): coluna única = perdas totais do painel
        P_col = P
    Q_col = len(pior["modulos"]) * q_mod
    A_livre = Q_col / 3600 / V_GRELHA
    # v1.54.0 (banca 05 1.4 / H13): área das portas pela geometria das faixas desenhadas (fonte única com o 3D) – frente e trás
    _ap = area_portas(larg, len(pior["modulos"]), h, GAP_MOD, vert, alt + 100)
    A_f, A_t = _ap["f"]["livre"], _ap["t"]["livre"]
    A_porta = min(A_f, A_t)
    dp_f, dp_t = dp_porta(Q_col, _ap["f"]["bruta"]), dp_porta(Q_col, _ap["t"]["bruta"])
    term.update(coluna_pior_w=round(P_col), vazao_coluna_m3h=round(Q_col), area_livre_m2=round(A_livre, 3), area_porta_m2=round(A_porta, 3),
                area_porta_frente_m2=round(A_f, 3), area_porta_tras_m2=round(A_t, 3), furo_porta_mm=FURO_PORTA_MM, passo_porta_mm=PASSO_PORTA_MM,
                abertura_perf=round(ABERTURA_PERF, 3), dp_portas_pa=round(dp_f + dp_t, 1),
                vazao_total_m3h=round(n * q_mod), carga_termica_sala_kw=round(P / 1000, 1), exaustao=exaustao,
                vazao_modulo_m3h=round(q_mod), vazao_minima=not (q_fab or m.get("vazao_m3h")),
                vazao_fonte=(f"fabricante {_cfm:g} CFM = {q_fab:.0f} m³/h × fator do gabinete {f_gab:g}" if q_fab else
                             "catálogo" if m.get("vazao_m3h") else
                             f"MÍNIMA por balanço térmico 3,1·P/ΔT com ΔT {DT_MOD:g} K no módulo – não é a vazão do ventilador (pedida ao fabricante)"),
                max_por_coluna_termico=k_term)
    if q_fab:
        chk("Vazão de ar do módulo", f"{_cfm:g} CFM = {q_fab:.0f} m³/h por módulo (fabricante); gabinete {f_gab:g} × soma = "
            f"{q_fab * f_gab * len(pior['modulos']):.0f} m³/h na coluna de {len(pior['modulos'])}",
            f"sem o fator: {q_fab * len(pior['modulos']):.0f} m³/h → {q_fab * len(pior['modulos']) / 3600 / V_GRELHA:.2f} m² de porta "
            f"(disponível {A_porta:.2f} m²)", True,
            "Brochura do fabricante (vazão por módulo) e e-mail do fabricante (fator do gabinete) – confirmar o fator por escrito",
            "ATENÇÃO" if f_gab < 1 and q_fab * len(pior["modulos"]) / 3600 / V_GRELHA > A_porta else "OK")
    elif not m.get("vazao_m3h"):
        # v1.54.0 (banca 05 1.2): a vazão estimada é a MÍNIMA para levar o calor com ΔT 15 K – a do ventilador é maior (e desconhecida);
        # subestimar a vazão NÃO é conservador para a área de porta, a recirculação e a perda de carga
        chk("Vazão de ar do módulo", f"≥ {q_mod:.0f} m³/h por módulo – vazão MÍNIMA por balanço térmico (3,1·P/ΔT, ΔT {DT_MOD:g} K), "
            "não é a vazão que o ventilador move", "vazão e curva de pressão do ventilador do módulo (dado do fabricante – pedido)", True,
            "Catálogo sem vazão – PREMISSA até o fabricante; Q = ρ·cp·V̇·ΔT", "ATENÇÃO")
    if exaustao == "teto":
        vt = PG.ventilacao(P_col, ped.amb_c, DT_K)
        term["exaustores_por_coluna"] = vt["n_exaustores"]
        term["exaustor"] = vt["exaustor"]["codigo"]
        cabem = max(1, int((larg - 60) // (vt["exaustor"]["L"] + 30)) * max(1, int((prof - 60) // (vt["exaustor"]["A"] + 30))))
        chk("Exaustores no teto (coluna mais carregada)", f"{vt['n_exaustores']} × {vt['exaustor']['codigo']} ({vt['vazao_necessaria_m3h']} m³/h)",
            f"cabem {cabem} no teto de {larg:.0f} × {prof:.0f}", vt["n_exaustores"] <= cabem,
            "balanço térmico Q = ρ·cp·V̇·ΔT (ventilação forçada) – se não couber, usar ar frente → trás (porta traseira perfurada) ou menos "
            "módulos por coluna")
    else:
        # v1.54.0 (banca H13 / 05 1.4-1.5): abertura ≤ 12 mm (IP2X) e área das faixas DESENHADAS (frente e trás)
        _okA = A_livre <= A_porta
        chk("Área livre das portas perfuradas (por coluna)",
            f"precisa {A_livre:.3f} m² ({Q_col:.0f} m³/h a {V_GRELHA:g} m/s – vazão " + ("mínima por balanço, PREMISSA" if term["vazao_minima"] else "do fabricante") + ")",
            f"faixas desenhadas: frente {A_f:.3f} m², trás {A_t:.3f} m² (furo quadrado {FURO_PORTA_MM:g} mm, passo {PASSO_PORTA_MM:g} mm = "
            f"{ABERTURA_PERF * 100:.0f} % livre)", _okA,
            f"geometria das faixas do 3D; {V_GRELHA:g} m/s = PREMISSA de projeto (nenhuma norma fixa) – o critério físico é a perda de carga",
            ("ATENÇÃO" if term["vazao_minima"] else None) if _okA else None)
        chk("Abertura dos furos das portas (IP2X)", f"furo quadrado {FURO_PORTA_MM:g} mm (passo {PASSO_PORTA_MM:g} mm)",
            f"≤ {ABERTURA_MAX_IP2X_MM:g} mm: a esfera de 12,5 mm não passa (furo de 20 mm seria IP1X)", FURO_PORTA_MM <= ABERTURA_MAX_IP2X_MM,
            "IEC 60529 (IP2X – esfera de 12,5 mm; dedo de prova no ensaio de rotina 11.2)")
        chk("Perda de carga das portas × ventilador do módulo", f"Δp frente {dp_f:.1f} Pa + trás {dp_t:.1f} Pa = {dp_f + dp_t:.1f} Pa "
            f"com {Q_col:.0f} m³/h", "pequena frente à pressão disponível do ventilador do módulo (curva do fabricante – pedida); "
            "até lá, só informativo", True, "Idelchik (chapa perfurada fina, ζ referido à velocidade de face – aproximação, PREMISSA); "
            "curva do ventilador: fabricante dos módulos", "ATENÇÃO")
    tmax = (m.get("faixa_temperatura_c") or (res.get("catalogo") or {}).get("faixa_temperatura_c") or [None, 40])[1] or 40
    _an = (((res.get("estudo_hf") or {}).get("termico") or {}).get("anual") or {}).get("principal") or {}
    if (getattr(ped, "sala", "climatizada") or "climatizada") != "climatizada":   # v1.50.0: sala NÃO climatizada → ar do ano típico
        _tar = float(_an.get("T_ar_max") or 0)
        _dtr = m.get("derating_temperatura") or (res.get("catalogo") or {}).get("derating_temperatura") or {}
        _Ip = float((res.get("necessidade") or {}).get("I_proj") or 0)
        if _tar > tmax and _dtr and _tar <= float(_dtr.get("max_c", tmax)) and _Ip:      # v1.55.0: capacidade com a regra de redução
            _f = max(0.0, 1 - float(_dtr.get("pct_por_c", 0)) / 100 * (_tar - float(_dtr.get("acima_de_c", 40))))
            _Id = I_tot * _f
            chk("Temperatura do ar na frente dos módulos", f"até {_tar:.0f} °C no ano típico (sala {ped.sala}, sem climatização) → "
                f"{_Id:.0f} A disponíveis (fator {_f:.2f})",
                f"≥ {_Ip:.0f} A (com margem); redução de {float(_dtr.get('pct_por_c', 0)):g} %/K acima de {float(_dtr.get('acima_de_c', 40)):g} °C "
                + ("(PREMISSA de mercado – curva do fabricante pedida)" if _dtr.get("premissa") else "(catálogo)"), _Id >= _Ip,
                str(_dtr.get("fonte") or "regra de redução do catálogo"), None if _Id >= _Ip else "ATENÇÃO")
        else:
          chk("Temperatura do ar na frente dos módulos",
              (f"até {_tar:.0f} °C no ano típico (sala {ped.sala}, sem climatização)" if _tar else f"sala {ped.sala} sem climatização"),
              f"≤ {tmax:g} °C sem redução (fabricante)", bool(_tar) and _tar <= tmax,
              "Manual do fabricante; acima do limite vale a capacidade × temperatura da memória (N e N−1) – confirmar a curva com o "
              "fabricante", None if (_tar and _tar <= tmax) else "ATENÇÃO")
    else:
        chk("Temperatura do ar na frente dos módulos", f"{ped.amb_c:g} °C (ar da sala)", f"≤ {tmax:g} °C (fabricante)", ped.amb_c <= tmax,
            "Manual do fabricante – acima disso, climatizar a sala")
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga".replace(".", ","), _calor_sala(ped, res), True,
        "Projeto da sala elétrica", "INFO")

    # ---------- verificações dimensionais e de curto
    chk("Profundidade do painel", (f"{prof:.0f} mm (frente {pleno:g} + chapa 2 + módulo {d:g} + trás {prof - pleno - 2 - d:g} mm)".replace(".", ",")), f"≤ {prof_max:.0f} mm (pedido)", prof <= prof_max,
        "Pedido do cliente / sala")
    chk("Altura do painel", f"{alt:.0f} mm + base 100 mm", "pedido", True, "Pedido do cliente", "INFO")
    if L > 2400:
        chk("Largura total", f"{L:.0f} mm em {len(colunas)} colunas", "transporte em seções de até 2400 mm", True,
            "Logística – dividir em seções de transporte", "ATENÇÃO")
    chk("Capacidade de interrupção do disjuntor geral (Icu)", f"{icu} kA", f"≥ Icc na barra {Icc_ka:.1f} kA", icu >= Icc_ka,
        "IEC 61439-1 10.11 / IEC 60947-2")
    gq = max(g["geral"]["In"] for g in gabs)
    # v1.54.0 (banca H11): a barra é verificada contra a IB real (os módulos limitam a corrente – §433.3.1 b) no ar da CÂMARA TRASEIRA
    # (onde ela fica, atrás dos módulos), com k2 e harmônicas – memória elétrica; aqui só a referência DIN 43671 de barra NUA
    chk("Barramento principal" + ((" (de cada alimentador)" if len(gabs) > len({g.get("coluna") or k for k, g in enumerate(gabs)})
                                   else " (de cada gabinete)") if por_gab_feed else ""),
        f"Cu {barra[0]} mm nua: {barra[1]} A na referência (ar 35 °C, barra 65 °C)",
        "IB dos módulos no ar da câmara traseira, com k2 e harmônicas – seção final escolhida pela memória de cálculo elétrica", True,
        BARRAS_FONTE, "INFO")
    # v1.54.0 (banca H10): §10.10 – com ventilação FORÇADA pelos módulos e > 630 A por circuito, a elevação de temperatura NÃO pode
    # ser verificada por cálculo (§10.10.4.2 só ≤ 630 A num compartimento; §10.10.4.3 / IEC TR 60890 é convecção natural com calor
    # uniforme): fica PENDENTE de ensaio (§10.10.2) ou derivação de projeto ensaiado (§10.10.3), exigido no RFQ da montadora
    _tl10 = {}
    try:
        from .doc_ativo import temperatura_local as _tlf
        _tl10 = _tlf(ped, res) or {}
    except Exception:                                   # noqa: BLE001
        _tl10 = {}
    _amb_esp = float(_tl10.get("ar_max_ext") or ped.amb_c or 0) > 40 if _tl10 else float(ped.amb_c or 0) > 40
    chk("Verificação de projeto – elevação de temperatura (NBR IEC 61439-1 §10.10)",
        "verificação de projeto pendente – ensaio (§10.10.2) ou derivação de projeto ensaiado (§10.10.3), a cargo da montadora",
        f"RDF 1,0 declarado (todos os módulos operam juntos e continuamente); {P / 1000:.1f} kW de perdas internas; ".replace(".", ",")
        + ("ambiente acima das condições normais (§7.1: máx. 40 °C, média 24 h ≤ 35 °C) – condição especial acordada (§7.2) com o ar "
           f"máximo de {float(_tl10.get('ar_max_ext') or ped.amb_c):.0f} °C" if _amb_esp else "ambiente dentro das condições normais (§7.1)"),
        True, "NBR IEC 61439-1 §10.10.2/§10.10.3 (o cálculo do §10.10.4 não vale: ventilação forçada, corrente > 630 A, calor não "
        "uniforme) – exigido no RFQ da montadora", "ATENÇÃO")
    if vert and por_gab_feed:
        chk("Verificação de projeto – suportabilidade ao curto (NBR IEC 61439-1 §10.11)",
            "verificação de projeto pendente – sistema de barras e suportes com ensaio declarado ou comparação com projeto de "
            "referência ensaiado (tab. 13), a cargo da montadora",
            "I²t e crista deixados passar pelos gerais ≤ os do ensaio de referência; o cálculo Electric (IEC 60865-1) é pré-dimensionamento",
            True, "NBR IEC 61439-1 §10.11 (Icc presumida > 10 kA: cálculo isolado não verifica) – exigido no RFQ da montadora", "ATENÇÃO")
    if not so_geral:                                # v1.49.7 (auditoria C1): só quando há disjuntor por módulo
        chk("Disjuntor de cada módulo", f"{dm[0]} A", f"{esc.get('disjuntor_fonte', '')}", True, m.get("fonte", "catálogo"), "INFO")
    chk("Afastamentos na sala", "frente ≥ {:.0f} mm; trás ≥ {:.0f} mm; acima ≥ {:.0f} mm".format(*[1000 * __import__("fsen.instalacao_local", fromlist=["_v"])._v(k)
                                                                              for k in ("frente_m", "tras_m_acesso", "acima_m")]) if exaustao != "teto" else "frente ≥ 1000 mm; trás ≥ 100 mm",
        "saída de ar e manutenção", True, "frente: retirada dos módulos pela frente e manobra (NBR 5410 – passagens); trás: saída do ar quente e "
        "acesso aos barramentos; acima: PREMISSA (ar quente que sobe e acesso ao teto)", "INFO")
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
                arranjo=dict(pleno_frente=pleno, camara_tras=prof - pleno - d, duto_lat=duto, gap_mod=GAP_MOD,
                             zona_base=ZONA_BASE, zona_barra=ZONA_BARRA, fileira_disj=FILEIRA_DISJ, por_fileira=por_fileira,
                             disj_mod=dict(L=dm[2], A=dm[3]), disj_geral=dict(In=gq, tipo=_disj(gq)[1], L=_disj(gq)[2], A=_disj(gq)[3]), zona_geral=zona_geral,
                             so_geral=so_geral, por_gab_feed=por_gab_feed, n_gabinetes=n_gab, qtds=qtds, barramento_vertical=vert),
                decisoes=_dec_legivel(dec), gabinetes=pr["gabinetes"],
                protecao=pr, termica=term, peso_kg=round(peso), peso_estimado=peso_est, verificacoes=ver,
                tc=tc_, ip=(f"IP21 (portas perfuradas com abertura ≤ {ABERTURA_MAX_IP2X_MM:g} mm – furo quadrado {FURO_PORTA_MM:g} mm)"
                            if exaustao != "teto" else "IP31 (exaustor com filtro)"))   # v1.54.0 (banca H13)


PROT_ROTULO = {"vertical_geral": "vertical: um disjuntor geral por alimentador, sem disjuntor por módulo",
               "modulo_geral_gab": "disjuntor por módulo + geral em cada gabinete",
               "modulo_geral_unico": "disjuntor por módulo + um geral para o painel",
               "geral_gab": "só o geral de cada gabinete"}


def _sem_marca(ped, t):
    """Tira o nome do fabricante dos módulos de um texto que pode ir para a montadora/instaladora (marca oculta)."""
    import re as _re
    f_ = str(getattr(ped, "fabricante", "") or "")
    t = str(t or "")
    return _re.sub(r"(?i)co\s?e\s?power|" + _re.escape(f_), "fabricante", t) if f_ else _re.sub(r"(?i)co\s?e\s?power", "fabricante", t)


def _calor_sala(ped, res):
    """v1.53.1 (auditoria 3, C2 e): com a sala real analisada (ano típico/extremo), o calor já está na análise – não pedir exaustão."""
    try:
        from .doc_ativo import temperatura_local
        tl = temperatura_local(ped, res) or {}
    except Exception:                                   # noqa: BLE001
        tl = {}
    if tl:
        return (f"incluído na análise térmica da sala real (ar na entrada dos módulos até {tl.get('ar_max_ext', tl.get('ar_max', 0)):.0f} °C "
                "no ano extremo) – sem exaustão adicional no escopo do painel")
    return "prever exaustão/ar-condicionado da sala"


def _dec_legivel(dec):
    """v1.53.1 (auditoria 3, C2): decisões gravadas no painel com rótulo legível (o código interno fica em 'codigo')."""
    out = {k: dict(v) for k, v in dec.items()}
    p_ = out.get("protecao")
    if p_:
        p_["codigo"], p_["codigo_rec"] = p_.get("valor"), p_.get("recomendado")
        p_["valor"] = PROT_ROTULO.get(p_["codigo"], p_["codigo"])
        p_["recomendado"] = PROT_ROTULO.get(p_["codigo_rec"], p_["codigo_rec"])
    return out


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
    k_cat = int(m.get("max_por_gabinete") or 0) or _max_gab_catalogo(mt, float(ped.tensao_v), m.get("familia", "AHF"))   # v1.51.0: módulo manda (SiC)
    k_rec = k_cat or 6
    k_val = int(getattr(ped, "mod_por_gabinete", 0) or 0) or k_rec
    n_gab = math.ceil(n / max(1, k_val))
    k_des = int(mt.get("por_gabinete_desenho") or 0) if str(m.get("tecnologia") or "IGBT") == "IGBT" else 0   # v1.50.0: desenho = gabinete IGBT
    k_por = math.ceil(n / max(1, n_gab))                    # módulos por gabinete de fato (divididos por igual)
    p_rec = "vertical_geral"                        # v1.49.5: padrão (decisão do engenheiro 21/12/2026); os outros são 2ª opção
    p_val = getattr(ped, "protecao_painel", "auto") or "auto"
    p_val = p_rec if p_val == "auto" or p_val not in PROTECOES else p_val
    return dict(
        reserva=dict(recomendado=r_rec, valor=r_val, catalogo=None,
                     motivo=(f"N+1 a partir de 3 módulos: {n_nec} necessários + 1 – se um módulo parar, os outros cobrem a corrente "
                             "necessária; todos operam dividindo a carga" if r_rec else "com 1–2 módulos o reserva custa 50–100 % a mais")),
        por_gabinete=dict(recomendado=k_rec, valor=k_val, catalogo=k_cat,
                          motivo=(f"fabricante: até {k_cat} por gabinete 800 × 800 × 2200 ({_sem_marca(ped, (m.get('fonte_paralelo') if m.get('max_por_gabinete') else mt.get('por_gabinete_fonte')) or 'cotação/manual do fabricante')})"
                                  if k_cat else "padrão: até 6 por gabinete") + "; módulos divididos por igual entre os gabinetes"
                                 + (f"; ATENÇÃO: {k_por} por gabinete passa das {k_des} posições do desenho do gabinete do fabricante – "
                                    "confirmar com o fabricante (ventilação)" if k_des and k_por > k_des else
                                    f"; {k_por} por gabinete cabe nas {k_des} posições do desenho do fabricante" if k_des else "")),
        protecao=dict(recomendado=p_rec, valor=p_val, texto=PROTECOES[p_val],
                      motivo=("padrão vertical (gabinete do fabricante dos módulos): cabos curtos módulo → barramento traseiro, câmara "
                              "traseira livre para o ar quente, um disjuntor geral por alimentador (2 alimentadores podem ficar no "
                              "mesmo gabinete, cada um com o seu barramento); cada gabinete leva o máximo de módulos que o fabricante "
                              "admite – se faltar, outro gabinete; sem disjuntor por módulo (os "
                              "módulos têm fusível interno; ramais protegidos contra curto pelo geral – cálculo Electric)"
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
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga".replace(".", ","), _calor_sala(ped, res), True,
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
    chk("Calor entregue à sala", f"{P / 1000:.1f} kW a plena carga".replace(".", ","), _calor_sala(ped, res), True,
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


def texto_barramento(pn, res, lang="pt"):
    """v1.53.1 (auditoria RFQ, achado 4): descrição do barramento pela memória de cálculo (suportabilidade condicionada ao geral,
    NBR IEC 61439-1 §10.11) em vez do Icw de catálogo fixo. Para doc_ativo/doc_mestre usarem na linha 'Barramento'."""
    b = (pn.get("protecao") or {}).get("barramento") or {}
    gu = (((res.get("eletrico") or {}).get("curto") or {}).get("geral_unico") or {})
    v = (lambda x, n=1: f"{float(x):.{n}f}".replace(".", ",")) if lang == "pt" else (lambda x, n=1: f"{float(x):.{n}f}")   # noqa: E731
    if not gu:
        return (f"Cu {b.get('barra')} mm – {b.get('I_adm')} A, Icw ≥ {b.get('Icw_ka')} kA 1 s" if lang == "pt" else
                f"Cu {b.get('barra')} mm – {b.get('I_adm')} A, Icw ≥ {b.get('Icw_ka')} kA 1 s")
    if lang == "pt":
        # v1.54.0 (banca H9/H11): barra nua; cálculo = pré-dimensionamento; §10.11 pendente de ensaio/referência ensaiada
        t = (f"Cu nu {b.get('barra')} mm – {b.get('I_adm')} A; fases a {gu.get('passo_mm')} mm, suportes a cada {gu.get('vao_mm')} mm; "
             f"pré-dimensionamento ao curto condicionado ao disjuntor geral: Icc {v(gu['Ik_ka'])} kA eliminada em "
             f"{gu.get('t_geral_ms')} ms, crista {v(gu['ip_ka'], 0)} kA ≤ admissível {v(gu['ip_adm_ka'], 0)} kA (IEC 60865-1); "
             "verificação de projeto do §10.11 (NBR IEC 61439-1) pendente: ensaio ou projeto de referência ensaiado (tab. 13), a cargo "
             "da montadora")
        return t + (f"; geral LIMITADOR com crista ≤ {v(gu['ip_adm_ka'], 0)} kA" if gu.get("limitador") else "")
    t = (f"Bare Cu {b.get('barra')} mm – {b.get('I_adm')} A; phases at {gu.get('passo_mm')} mm, supports every {gu.get('vao_mm')} mm; "
         f"short-circuit pre-sizing conditional on the main breaker: Isc {v(gu['Ik_ka'])} kA cleared in "
         f"{gu.get('t_geral_ms')} ms, peak {v(gu['ip_ka'], 0)} kA ≤ permissible {v(gu['ip_adm_ka'], 0)} kA (IEC 60865-1); "
         "§10.11 design verification (IEC 61439-1) pending: test or tested reference design (table 13), by the panel builder")
    return t + (f"; current-limiting main breaker, let-through peak ≤ {v(gu['ip_adm_ka'], 0)} kA" if gu.get("limitador") else "")


def texto_portas(ped, pn, lang="pt"):
    """v1.53.1 (auditoria RFQ, achado 3): onde ficam a IHM e as manoplas dos gerais – a mesma regra do 3D (geral embaixo com entrada
    de cabos por baixo no padrão vertical)."""
    baixo = getattr(ped, "entrada_cabos", "baixo") != "cima" and bool((pn.get("arranjo") or {}).get("barramento_vertical"))
    n_g = len([g for g in (pn.get("gabinetes") or []) if g.get("alimentador")]) or 1
    if lang == "pt":
        man = "as manoplas rotativas dos 2 disjuntores gerais" if n_g > 1 else "a manopla rotativa do disjuntor geral"
        return (f"porta da frente em duas: a de cima lisa (porta com dobradiças), com a IHM 7\"; a de baixo perfurada na frente de cada módulo e, embaixo da "
                f"faixa perfurada, {man} (os gerais ficam embaixo)") if baixo else (
                f"porta da frente em duas: a de cima lisa (porta com dobradiças), com a IHM 7\" e {man} (os gerais ficam em cima); a de baixo perfurada "
                "na frente de cada módulo")
    man = "the rotary handles of the 2 main breakers" if n_g > 1 else "the rotary handle of the main breaker"
    return (f"front door in two parts: upper plain hinged door, with the 7\" HMI; lower perforated in front of each module and, below the "
            f"perforated band, {man} (main breakers at the bottom)") if baixo else (
            f"front door in two parts: upper plain hinged door, with the 7\" HMI and {man} (main breakers at the top); lower perforated in "
            "front of each module")


def n_fisicos(pn):
    """v1.53.1 (auditoria RFQ): número de gabinetes FÍSICOS (colunas de módulos), não de alimentadores."""
    return len({g.get("coluna") or k for k, g in enumerate(pn.get("gabinetes") or [])}) or 1


def mesmo_gabinete(pn):
    """True quando há mais alimentadores (grupos de módulos) do que gabinetes físicos – ex.: 1 gabinete com 2 disjuntores."""
    return len(pn.get("gabinetes") or []) > n_fisicos(pn)


def rotulo_grupo(pn, j, lang="pt", maiusc=False):
    """v1.53.1: nome do grupo j (0-based) de módulos/alimentador: 'alimentador esquerdo' quando é o mesmo gabinete,
    senão 'gabinete N'. Use em TODOS os textos, etiquetas, esquema e listas – nunca 'gabinete 2' quando só há 1 gabinete."""
    gs = pn.get("gabinetes") or []
    g = gs[j] if 0 <= j < len(gs) else {}
    if mesmo_gabinete(pn):
        lado = g.get("lado") or ("esquerdo", "direito")[min(j, 1)]
        t = (f"alimentador {lado}" if lang == "pt" else f"{ {'esquerdo': 'left', 'direito': 'right'}.get(lado, lado)} feeder")
    else:
        t = f"gabinete {j + 1}" if lang == "pt" else f"cabinet {j + 1}"
    return t.upper() if maiusc else t


def dip_endereco(mt, n):
    """v1.53.1 (auditoria RFQ): chaves DIP do endereço n (1, 2, …) do módulo. Usa a tabela do catálogo (manual do fabricante) e,
    além dela, o mesmo código 8421 da tabela (chave 1 = 8, 2 = 4, 3 = 2, 4 = 1 – a tabela do catálogo segue exatamente esse código:
    1 → '4', 2 → '3', 3 → '3+4', 4 → '2', 5 → '2+4', 6 → '2+3'). Sem tabela no catálogo: '' (a definir com o fabricante)."""
    tab = list((mt or {}).get("enderecos_dip_400v") or [])
    if not tab or n < 1:
        return ""
    if n <= len(tab):
        return str(tab[n - 1])
    if n > 15:
        return ""
    return "+".join(str(k) for k, b in ((1, 8), (2, 4), (3, 2), (4, 1)) if n & b)


def rotulo_endereco(mt, n):
    """'end. 3 (DIP 3+4)' – endereço Modbus/CAN do módulo e a posição das chaves DIP que o dão."""
    d = dip_endereco(mt, n)
    return f"{n} (DIP {d})" if d else f"{n} (DIP a confirmar com o fabricante)"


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
        mt = dict(AC.carregar().get(getattr(ped, "fabricante_cat", "") or ped.fabricante, {}).get("montagem") or {})
        _tx = getattr(ped, "_tx_marca", None)       # v1.52.0 (REQ-ATV-030): documentos locais sem a marca
        return _tx(mt) if _tx else mt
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


def secao_ramal(ped, res, m):
    """v1.54.0 (banca 06 9.3): seção do ramal barramento → módulo – a ESCOLHIDA pela memória elétrica (ar da câmara traseira,
    limite do borne) quando existir e for maior que a do manual (+1 bitola); senão a do manual. None sem dado."""
    _c, rec = cabo_modulo(ped, m)
    s_el = ((((res or {}).get("eletrico") or {}).get("ramal") or {}).get("secao"))
    try:
        s_el = float(s_el) if s_el else None
    except (TypeError, ValueError):
        s_el = None
    if s_el and (not rec or s_el > float(rec)):
        return int(s_el) if float(s_el).is_integer() else s_el
    return rec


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
               motivo=("não usado – TC só no módulo mestre; os demais recebem a referência pela CAN (regra do fabricante para a linha SiC)"
                       if ((res.get("escolha") or {}).get("modulo") or {}).get("tc_so_mestre") else
                       "TC na rede com vários módulos: o fabricante pede o jogo auxiliar; o secundário de 1 A dá a relação equivalente "
                       "com TC de tamanho normal" if precisa else
                       ("não precisa: o fabricante aceita UM jogo de TC (rede ou carga) passando por todos os módulos – "
                        + (mt.get("tc_ref") or "manual do fabricante")) if mt.get("tc_multimodulo") == "rede_ou_carga" and n > 1 else
                       "não precisa (TC do lado da carga ou um módulo só)"))
    return dict(relacao=f"{prim}/5 A", classe="0,5", qtd=3, tipo="janela ou núcleo partido", carga_va=f"≥ {va_n} VA",
                local=txt, posicao=pos, posicao_txt=("lado da carga" if pos == "carga" else "lado da rede"), auxiliar=aux,
                qtd_aux=3 * n_alim if aux else 0, relacao_aux=rel_aux, intermediario=interm, n_por_sistema=n, decisao_aux=dec,
                sem_aux_pendente=precisa and not aux,
                cabo=mt.get("cabo_sinal_tc") or "2 × 2,5 mm² blindado (até 15 m) / 2 × 4 mm² (15–30 m)",
                serie=("secundários só no módulo MESTRE; os demais recebem a referência pela CAN (regra do fabricante para a linha SiC)"
                       if (esc.get("modulo") or {}).get("tc_so_mestre") else
                       mt.get("tc_serie") or "secundários em série por todos os módulos e retorno ao S2"),   # v1.52.0: SiC
                ref=("Manual do fabricante – vários módulos: TC do lado da carga, ou 2º jogo de TC do lado da rede (Sinexcel Ultra "
                     "AHF apêndice VII)" if multi else (mt.get("tc_ref") or "Manual do fabricante (malha fechada)")))


def lista_material(ped, res, pn):
    """Lista de material do painel (montadora) – sem os módulos (fornecimento do fabricante via Electric)."""
    LO = lista_orcamento(ped, res, pn)               # v1.53.1 (auditoria RFQ): rack – planilha = MESMA lista do RFQ da montadora
    if LO:
        return [(f"{g}: {a_} – ref.: {rf}", q, u) for g, a_, rf, q, u in LO]
    pr, esc = pn["protecao"], res["escolha"]
    m = esc["modulo"]
    L = []
    if pn["tipo"] == "armario":
        if any(c["tipo"] == "entrada" for c in pn["colunas"]):
            L.append((f"Coluna de entrada {pn['colunas'][0]['largura']} mm (mesma altura dos armários) com barramento e saídas", 1, "pç"))
    elif pn["tipo"] == "rack":
        for c in pn["colunas"]:
            L.append((f"Coluna {c['largura']} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm, base 100 mm, "
                      + (f"portas frontal e traseira perfuradas (abertura ≤ {ABERTURA_MAX_IP2X_MM:g} mm, área livre ≈ {ABERTURA_PERF * 100:.0f} %)"
                         if pn["termica"].get("exaustao") != "teto"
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
                  + ((" (um por alimentador, -Q01/-Q02 no mesmo gabinete)" if mesmo_gabinete(pn) else " (um por gabinete)")
                     if len(gabs) > 1 else ""), q, "pç"))
    if pr.get("por_modulo", True):
        L.append((f"Disjuntor tripolar {pr['modulo']['In']} A MCCB Icu ≥ {pr['modulo']['Icu_ka']} kA (um por módulo)", esc["n"], "pç"))
    _vb = pr["barramento"]
    L.append((f"Barramento Cu {_vb['barra']} mm (fases" + (" + neutro" if ped.fios == "3P4W" else "") + ")"
              + (f", fases a {_vb['passo_mm']} mm, suportes isolantes a cada {_vb['vao_mm']} mm (cálculo de curto, IEC 60865-1)"
                 if _vb.get("vao_mm") else f", Icw ≥ {_vb['Icw_ka']} kA 1 s") + ", isoladores e suportes", 1, "cj"))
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
    tc = pn["tc"]                                   # v1.53.1: TC do QGBT e cabos dele = RFQ de instalação (não é da montadora)
    if False:
        L.append((f"TC AUXILIAR {tc.get('relacao_aux') or tc['relacao']} classe {tc['classe']} {tc['tipo']} – no alimentador de cada "
                  "gabinete do filtro, secundários em oposição aos TC principais", tc["qtd_aux"], "pç"))
        if tc.get("intermediario"):
            L.append((f"TC intermediário {tc['intermediario']} (iguala a relação do auxiliar à dos principais)", tc["qtd_aux"], "pç"))
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    L.append(("Bornes seccionáveis de curto-circuito para TC (um por fase e por jogo de TC) + bornes " +
              ("de comando, RS485 e 24 Vcc" if cmd_ext else "RS485/Modbus da IHM para o supervisório"), 1, "cj"))
    if esc["n"] > 1 or mt.get("ihm"):
        L.append(("Cabo RS485 com 2 pares trançados e blindagem geral 0,5 mm² (par 1 = A/B, par 2 = GND) em cadeia módulo a módulo até a IHM + resistor de terminação 120 Ω "
                  "(igual ao esquema elétrico)", 1, "lote"))
        L.append(("Recorte na porta e fixação da IHM 7\" (a IHM vem com os módulos, do fabricante dos módulos) – uma por gabinete "
                  "físico (até 8 módulos por IHM)", n_fisicos(pn), "pç"))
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


def _pe_iec61439(S):
    """Seção mínima do condutor PE em função da fase (IEC 61439-1, tabela 5): S ≤ 16 → S; ≤ 35 → 16; ≤ 400 → S/2; ≤ 800 → 200; > 800 → S/4."""
    return S if S <= 16 else 16 if S <= 35 else S / 2 if S <= 400 else 200 if S <= 800 else S / 4


def lista_orcamento(ped, res, pn):
    """v1.52.0 – lista de material da montadora PARA ORÇAMENTO (painel rack): quantidades tiradas da geometria do painel e da
    memória de cálculo (barramento, isoladores, ramais, terminais), com a referência técnica de mercado de cada item.
    Linhas: (item, especificação técnica, referência de mercado / norma, qtd, un). Valores estimados dizem 'estimado' e a base."""
    import math as _m
    if pn.get("tipo") != "rack":
        return None
    pr, esc = pn["protecao"], res["escolha"]
    m = esc["modulo"]
    el = res.get("eletrico") or {}
    gu = ((el.get("curto") or {}).get("geral_unico") or {})
    dim, arr = pn["dim_mm"], pn.get("arranjo") or {}
    cols = [c for c in pn["colunas"] if c.get("tipo") == "modulos" or c.get("modulos")]
    ncol = len(cols) or 1
    alim2 = any(c.get("alim2") for c in pn["colunas"])
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    sic = str(m.get("tecnologia") or "IGBT") == "SiC"
    gabs = [g for g in (el.get("gabinetes") or pn.get("gabinetes") or []) if g.get("alimentador")] or [dict(n=esc["n"], geral=pr["geral"])]
    nal = len(gabs)
    sincronizar_calculo(pn, res)                     # v1.54.0 (banca H11): barra e cabo escolhidos pelo cálculo
    _be = barra_escolhida(pn, res)
    S_b = _be["n"] * _be["larg"] * _be["esp"]
    kg_m = S_b * 8.96e-3                             # Cu 8,96 g/cm³
    h_mod = float((pn.get("modulo") or {}).get("dim", [0, 0, 104.5])[2] or 104.5)
    n_col_max = max(len(c.get("modulos") or []) for c in cols) if cols else esc["n"]
    L_vert = (n_col_max * (h_mod + GAP_MOD) + 300) / 1000      # pilha de módulos + ligação ao geral (estimado – medir no 2D)
    L_bar = _m.ceil(L_vert * 1.1 * 10) / 10                    # + 10 % (curvas, furação)
    l_iso = float(gu.get("vao_mm") or pr["barramento"].get("vao_mm") or 300) / 1000   # v1.53.1: vão escolhido pelo cálculo de curto
    n_apoio = _m.ceil(L_vert / l_iso) + 1
    _geo = None
    try:                                                         # v1.53.1 (auditoria 4): geometria ÚNICA do 3D/2D
        from . import painel3d_ativo as _P3
        _geo = _P3.geo_barramento(ped, pn)
    except Exception:
        _geo = None
    if _geo:
        L_fase = _geo["L_fase_max_m"]                             # maior barra de fase (vertical + ligação ao geral), do desenho
        L_bar = _m.ceil(L_fase * 1.1 * 10) / 10                   # + 10 % (curvas, furação)
        n_apoio = _geo["apoios_por_barramento"]
        L_vert = (max(b["z_hi"] for b in _geo["barras"]) - min(b["z_lo"] for b in _geo["barras"])) / 1000
    # v1.53.2 (auditoria executivo): barras VERTICAIS = soma dos cortes do executivo + 10 %; ligações H1 (geral → barra) em item próprio
    _L_tot_bar = round(sum(b["z_hi"] - b["z_lo"] for b in _geo["barras"]) / 1000 * 1.1, 1) if _geo else None
    _L_h1 = round(sum(b["link"] for b in _geo["barras"]) / 1000 * 1.1, 1) if _geo else None
    F_ap = gu.get("F_apoio_kn")
    S_pe_b = _pe_iec61439(S_b)
    pe_bar = next(((a, b) for a, b in ((20, 5), (25, 5), (30, 5), (40, 5), (50, 5), (40, 10), (50, 10), (60, 10)) if a * b >= S_pe_b), (60, 10))
    c_man, c_rec = cabo_modulo(ped, m)
    c_rec = secao_ramal(ped, res, m) or c_rec          # v1.54.0 (banca 06 9.3): seção do ramal ESCOLHIDA pela memória elétrica
    pe_mod = next((x for x in BITOLAS if x >= (c_rec / 2 if c_rec > 35 else c_rec)), c_rec) if c_rec else 0
    _pe_el = (((res or {}).get("eletrico") or {}).get("ramal") or {}).get("pe")     # v1.64.0: o PE da lista de compra é o da memória
    if _pe_el:                                                                       # elétrica (adiabático), o mesmo do esquema e do executivo
        pe_mod = int(_pe_el) if float(_pe_el) == int(_pe_el) else float(_pe_el)
    L_ramal = 1.0                                              # m por ramal barramento → módulo (estimado – medir no 2D)
    _L_f = _L_pe = None                                         # v1.53.2 (auditoria executivo): soma dos cortes da rota real do 3D
    try:
        from . import painel3d_ativo as _P3m
        _cx = _P3m.modelo(ped, res, pn).get("cabos_ex") or []
        if _cx:
            _ct = lambda L: _m.ceil((L + 150) / 10) * 10 / 1000       # noqa: E731 – mesmo corte do executivo (rota + 150 mm)
            _L_f = round(sum(_ct(c["L"]) for c in _cx if c["tipo"] == "F") * 1.1, 1)
            _L_pe = round(sum(_ct(c["L"]) for c in _cx if c["tipo"] != "F") * 1.1, 1)
    except Exception:                                           # noqa: BLE001
        _L_f = _L_pe = None
    H, W, P = dim["altura"], dim["largura"], dim["profundidade"]
    L = []
    a = L.append
    _baixo = getattr(ped, "entrada_cabos", "baixo") != "cima"
    _man = ("das manoplas rotativas dos 2 disjuntores gerais, que ficam" if nal > 1 else "da manopla rotativa do disjuntor geral, que fica")
    # v1.54.0 (banca H13): abertura ≤ 12 mm (IP2X) e área livre pelas faixas desenhadas
    _perf = (f"perfurada com abertura máxima de {ABERTURA_MAX_IP2X_MM:g} mm (desenho: furo quadrado {FURO_PORTA_MM:g} mm em passo "
             f"{PASSO_PORTA_MM:g} mm = {ABERTURA_PERF * 100:.0f} % de área livre; furo redondo só com a mesma área livre e abertura ≤ "
             f"{ABERTURA_MAX_IP2X_MM:g} mm)")
    _tm = pn.get("termica") or {}
    _areas = (f"; área livre das faixas: frente {_tm['area_porta_frente_m2']:.3f} m², trás {_tm['area_porta_tras_m2']:.3f} m² "
              "(não reduzir)" if _tm.get("area_porta_frente_m2") else "")
    _portas_txt = ((f"superior lisa (porta, com dobradiças) com o recorte da IHM; inferior {_perf} na altura dos módulos e, "
                    f"abaixo da faixa perfurada, o recorte {_man} embaixo") if _baixo else
                   f"superior lisa (porta, com dobradiças) com o recorte da IHM e {_man} em cima; inferior {_perf} na "
                   "altura dos módulos")
    a(("Estrutura", f"Gabinete autoportante modular {W / ncol:.0f} × {P:.0f} × {H:.0f} mm (L × P × A) + base/soleira 100 mm, chapa ≥ 1,5 mm "
       "(portas 2 mm), RAL 7035, com: teto, laterais (só nas extremidades), porta frontal em duas partes (" + _portas_txt + "), porta "
       f"traseira DUPLA (2 folhas de {W / ncol / 2:.0f} mm com dobradiças, abrindo 90° no espaço atrás do painel; folha com a fechadura "
       "e a outra com ferrolhos internos em cima e embaixo – só abre depois da primeira) "
       + ("lisa com UMA janela " + _perf + " na altura de toda a pilha de módulos (saída do ar quente, conforme o 3D), fechos "
          if arr.get("barramento_vertical") else
          "com faixas " + _perf + " em frente à saída de ar de cada módulo e uma no alto (conforme o 3D), fechos ") +
       "com chave" + (" e intertravamento da porta traseira (item próprio)" if alim2 or arr.get("barramento_vertical") else "")
       + ", olhais de içamento, cordoalhas de aterramento de portas" + _areas,
       "linha modular tipo Rittal VX25, Schneider PanelSeT SFN ou equivalente (mesmas medidas, chapa e grau de proteção); "
       "NBR IEC 61439-1/-2; IEC 60529 (IP2X)", ncol, "cj"))
    _drk = (m.get("desenho_rack") or {}).get("recorte_mm")     # v1.53.1: placa recortada só se o desenho de rack do fabricante pedir
    a(("Estrutura", "Montantes perfurados internos (perfil 30 × 30 mm ou da linha), frente e trás, para os trilhos e as orelhas dos módulos "
       f"(4 × M6 em porca gaiola), a {arr.get('pleno_frente', 0):.0f} mm da porta, um conjunto por coluna", "da linha do gabinete", ncol, "cj"))
    a(("Estrutura", f"Par de trilhos/cantoneiras de apoio dos módulos (aço galvanizado 30 × 30 mm), carga ≥ {pn['modulo']['peso_kg']:.0f} kg por módulo, "
       "presos aos montantes da frente e de trás", "fabricação da montadora (ou kit do fabricante dos módulos, se vier)", esc["n"], "par"))
    if _drk:
        a(("Estrutura", f"Placa frontal de montagem dos módulos, chapa 2 mm, recortes conforme o desenho de rack do fabricante, a "
           f"{arr.get('pleno_frente', 0):.0f} mm da porta, + vedação das frestas (escova/espuma) para o ar quente não voltar para a frente",
           "fabricação da montadora", ncol, "pç"))
    else:
        a(("Estrutura", "Tampas cegas (chapa 1,5 mm) em todos os vãos sem módulo entre os montantes e vedação das frestas laterais "
           "(escova/espuma): o ar quente não volta para a frente (rack sem placa de montagem)", "fabricação da montadora", ncol, "cj"))
    _eg = {}
    try:                                                         # v1.54.0 (banca H15): por onde os cabos entram no geral
        from . import painel3d_ativo as _P3e
        _eg = _P3e.entrada_geral(ped, pn) or {}
    except Exception:                                           # noqa: BLE001
        _eg = {}
    for g in gabs:
        gg = g.get("geral") or pr["geral"]
        cb = g.get("cabo") or {}
        a(("Disjuntor geral", f"{gg.get('tag', '-Q0')}: disjuntor caixa moldada (MCCB) tripolar {gg['In']} A, {ped.tensao_v:g} V {ped.freq_hz:g} Hz, "
           f"Icu ≥ {pr['geral']['Icu_ka']} kA, unidade de proteção eletrônica LSI, ajuste Ir = {gg['In']} A (= In; ≥ 1,25 × IB "
           f"{float(g.get('I_B') or g.get('I') or 0):.0f} A = {1.25 * float(g.get('I_B') or g.get('I') or 0):.0f} A), manopla rotativa "
           "prolongada na porta com bloqueio por cadeado" + (" e intertravamento de porta" if not alim2 else "") + ", tampa de bornes / "
           "separadores de fase IP2X" + (f", terminais/espaçadores para {cb['paralelos']} × {cb['secao']} mm² por fase" if cb.get("secao") else "")
           + (f"; ajuste do instantâneo Ii ≤ {gu['Ii_max_ka']:.1f} kA (a corrente de arco tem de cair no instantâneo – energia incidente do "
              "lado de carga, cálculo Electric pela IEEE 1584)" if gu.get("Ii_max_ka") else "")
           + (f"; LIMITADOR: crista deixada passar ≤ {gu['ip_adm_ka']:.0f} kA em {gu['Ik_ka']:.1f} kA (curva do fabricante)"
              if gu.get("limitador") else "")
           + (f"; I²t deixado passar ≤ {gu['i2t_geral_max_a2s'] / 1e6:.0f} MA²s em {gu['Ik_ka']:.1f} kA (curva de energia limitada do "
              "catálogo – protege os ramais dos módulos)" if gu.get("i2t_geral_max_a2s") else "")
           + ("; ALIMENTAÇÃO REVERSA: cabos do QGBT nos bornes de BAIXO e ligação H1 nos bornes de CIMA – o disjuntor tem de aceitar "
              "alimentação reversa sem redução de Icu (REQUISITO DE COMPRA – existe no mercado: catálogo do disjuntor de referência, "
              "alimentação por cima ou por baixo sem redução de desempenho; declarar no desenho H1)"
              if _eg.get("reversa") else ""),
           # v1.54.0 (banca H9): "equivalente" definido pelo que a verificação do §10.11 exige
           "família de referência: Schneider ComPacT NS (NS800 H), ABB Tmax T6 H – outro modelo só com Icu ≥ o especificado em 380/415 V e "
           "I²t e crista deixados passar ≤ os do disjuntor do ensaio de referência do barramento (§10.11); IEC 60947-2", 1, "pç"))
    if alim2:
        a(("Disjuntor geral", "Intertravamento das 2 manoplas com a porta: a porta só abre com OS DOIS disjuntores em OFF (kit mecânico da "
           "linha do disjuntor ou trava de porta com 2 chaves)", "acessório da linha do disjuntor", 1, "cj"))
    if arr.get("barramento_vertical"):
        # v1.54.0 (banca H14): a porta traseira dá acesso aos bornes de força traseiros dos módulos, aos ramais e às derivações, que
        # NÃO têm proteção IPXXB própria (tampa de borne do módulo não confirmada pelo fabricante). Escolha: INTERTRAVAR a porta
        # traseira com os gerais (não depende de acessório do fabricante; desenergiza tudo o que fica atrás); os anteparos IPXXB do
        # barramento ficam como proteção adicional e a tampa IP2X dos bornes de entrada protege o lado de linha.
        a(("Disjuntor geral", "Intertravamento da PORTA TRASEIRA com " + ("os 2 disjuntores gerais" if alim2 else "o disjuntor geral")
           + ": fechadura de transferência de chave (chave da porta traseira liberada só com " + (" e ".join(
               (g.get("geral") or {}).get("tag", "-Q0") for g in gabs) or "-Q0") + " em OFF e bloqueados; geral não religa com a chave fora) "
           "– sem ela, a porta traseira deixa acessíveis os bornes de força dos módulos e os ramais energizados",
           "fechadura de transferência de chave (trapped-key) compatível com a manopla do disjuntor; NBR IEC 61439-1 §8.4; NR-10 10.2.8.2",
           1, "cj"))
    # v1.53.1 (auditoria RFQ): suportabilidade ao curto pela memória de cálculo (não texto fixo) – IEC 60865-1 / IEC 61439-1 §10.11
    from .ativo_eletrico import PASSO_FASES_MM as _PF
    _a0 = _PF[4 if ped.fios == "3P4W" else 3]
    _ip, _ipa = float(gu.get("ip_ka") or 0), float(gu.get("ip_adm_ka") or 0)
    _a0 = float(gu.get("passo_mm") or _a0)
    _lim = bool(gu.get("limitador"))
    # v1.54.0 (banca H9): o cálculo IEC 60865-1 é PRÉ-DIMENSIONAMENTO – a verificação do §10.11 (Icc > 10 kA) é da montadora, por
    # ensaio do sistema de barras/suportes ou comparação com projeto de referência ensaiado (tab. 13)
    _cc = (f"pré-dimensionamento Electric ao curto (IEC 60865-1), condicionado ao disjuntor geral especificado: Icc presumida "
           f"{gu.get('Ik_ka', 0):.1f} kA no ponto do painel, eliminada pelo geral em {gu.get('t_geral_ms', 0):.0f} ms (seção mínima "
           f"{gu.get('s_barra_min', 0):.0f} mm²), crista ip {_ip:.0f} kA; EXIGIDO: fases a {_a0:.0f} mm centro a centro (faces largas "
           f"voltadas uma para a outra) e suportes isolantes a cada {l_iso * 1000:.0f} mm no máximo (σ {gu.get('sigma_mpa', 0):.0f} ≤ "
           f"{gu.get('sigma_lim_mpa', 270):.0f} N/mm²); a VERIFICAÇÃO do §10.11 é da montadora: sistema de barras e suportes com ensaio "
           "declarado ou comparação com projeto de referência ensaiado (NBR IEC 61439-1 tab. 13), com I²t e crista deixados passar "
           "pelos gerais ≤ os do ensaio de referência" if gu else
           f"Icw ≥ {pr['barramento']['Icw_ka']} kA 1 s")
    if gu and _lim:
        _cc += (f"; mesmo assim a barra só aguenta crista de {_ipa:.0f} kA – EXIGIDO também disjuntor geral LIMITADOR com crista deixada "
                f"passar ≤ {_ipa:.0f} kA em {gu.get('Ik_ka', 0):.1f} kA, comprovada pela curva de limitação do fabricante")
    _bt = pr["barramento"]["barra"]
    _Iad = pr["barramento"].get("I_adm")
    a(("Barramento", f"Barra de cobre eletrolítico (Cu-ETP) NUA {_bt} mm por fase" + (f" ({float(_Iad):.0f} A no ar da câmara traseira – memória "
       "elétrica)" if _Iad and (el.get("barra") or {}) else "") + ", " + (f"{nal} barramentos verticais traseiros (um por alimentador)" if nal > 1 else "1 barramento vertical traseiro") + (f" – barras VERTICAIS: soma dos {len(_geo['barras'])} cortes da tabela de barras do projeto executivo + 10 % de perda de "
          "corte (a ligação de cada geral à barra é o item seguinte), furação" if _geo else
          f", ≈ {L_bar:.1f} m por fase (estimado: pilha de {n_col_max} módulos + ligação ao geral; confirmar no 2D), furação")
       + f" conforme os desenhos; {_cc}; peso de cobre ≈ {(_L_tot_bar or 3 * nal * L_bar) * kg_m:.1f} kg ({kg_m:.2f} kg/m, só "
       "referência – o item é cotado por metro)", "NBR IEC 61439-1 §10.11 e tab. 13; IEC 60865-1; DIN 43671 (barra nua); estanhamento: "
       "informar se cotado", _L_tot_bar or round(3 * nal * L_bar, 1), "m"))
    if _L_h1:
        a(("Barramento", f"Barra Cu-ETP {_bt} mm para as ligações de cada geral à barra vertical "
           f"({len(_geo['barras'])} peças; comprimento pela geometria do 3D + 10 % – comprimento final pelo desenho H1 da montadora); "
           "apoio isolante logo acima da ligação H1, a ≤ 100 mm do borne do disjuntor, e vão ≤ 200 mm ao longo da H1 (os bornes do "
           "disjuntor não recebem o esforço eletrodinâmico)", "NBR IEC 61439-1 §8.3.2 e §10.11; DIN 43673; IEC 60865-1", _L_h1, "m"))
    _CTI = "CTI ≥ 175 (grupo de material IIIa) ou melhor"
    a(("Barramento", f"Suporte isolante tripolar para barra {_bt} mm, apoios a cada {l_iso * 1000:.0f} mm (vão do cálculo "
       f"de curto) em TODO o comprimento vertical da barra: "
       + (("; ".join(f"barramento {a_['lado']}: {len(a_['zs'])}" for a_ in _geo["apoios"]) + " (alturas na tabela de suportes do projeto "
           "executivo: a cada ≤ vão, fora das janelas das derivações; o de baixo logo acima da união H1 – abaixo dele a barra fica presa ao "
           "geral pela H1; o de cima logo acima da última derivação)") if _geo else f"{n_apoio} por barramento "
          f"({L_vert:.2f} m ÷ {l_iso * 1000:.0f} mm, arredondado para cima, + 1 – apoio nas 2 pontas)")
       # v1.54.0 (banca H12): suporte especificado por Ipk, passo, vão, CTI e escoamento (não só "≥ 1 kV / > x kN")
       + (f"; ESPECIFICAÇÃO: Ipk ≥ {_ip:.0f} kA declarado pelo fabricante do suporte (ensaio) para fases a {_a0:.0f} mm e vão de "
          f"{l_iso * 1000:.0f} mm; Ui ≥ 690 V; grau de poluição 3; {_CTI}; escoamento ≥ 12,5 mm entre fases e para a base de fixação"
          if gu else "; Ui ≥ 690 V; grau de poluição 3; " + _CTI + "; escoamento ≥ 12,5 mm")
       + (f"; força no apoio com a crista presumida ≈ {F_ap:.1f} kN (cálculo Electric, IEC 60865-1 – só referência: vale o Ipk "
          "declarado)" if F_ap else ""),
       "suporte de barramento com Ipk/Icw ensaiado pelo fabricante do suporte; IEC 60865-1; NBR IEC 61439-1 tab. 2 (escoamento)",
       (sum(len(a_["zs"]) for a_ in _geo["apoios"]) if _geo else n_apoio * nal), "pç"))
    # v1.54.0 (banca H14): IPXXB com a porta traseira aberta só vale com a porta INTERTRAVADA (item do disjuntor geral) – os anteparos
    # cobrem o barramento e as derivações; os bornes traseiros dos módulos e os ramais ficam desenergizados pela abertura dos gerais
    a(("Barramento", "Proteção contra contato direto IP2X (IPXXB) do barramento vertical traseiro e das derivações: "
       "anteparo isolante (fundo + abas) atrás de cada barramento, removível só com ferramenta, na altura toda do barramento – medidas "
       "na folha de anteparos do projeto executivo; passagem dos ramais pelas abas com recorte justo e passa-cabo de borracha ou "
       "escova de vedação (dedo de prova em cada passagem no ensaio 11.2); e tampa isolante IP2X sobre as ligações H1 (geral → "
       "barra), também removível só com ferramenta, forma pelo desenho H1 da montadora. Com a porta traseira aberta (só com os gerais "
       "em OFF – intertravamento) os bornes traseiros dos módulos e os ramais ficam sem tensão; o lado de linha dos gerais tem tampa "
       "IP2X", "NBR IEC 61439-1 §8.4.2 e §8.4.3; NR-10 10.2.8.2; IEC 60529 (dedo de prova)",
       nal, "cj"))
    if alim2:
        a(("Barramento", "Barreira isolante entre as ligações H1 dos 2 gerais, " + ("acima dos disjuntores" if _eg.get("reversa") else "abaixo dos disjuntores") + " (zona onde as 2 alimentações correm lado a lado; acima, os barramentos ficam em faixas laterais opostas, cada um com o seu anteparo), espessura 4 mm, autoextinguível – medidas no projeto executivo",
           "policarbonato ou poliéster com fibra de vidro, UL 94 V-0", 1, "pç"))
    a(("Ramais aos módulos", f"Cabo flexível classe 5 Cu {c_rec} mm² 0,6/1 kV 90 °C (fases) barramento → módulo, "
       + ("soma dos comprimentos de corte da tabela de cabos do projeto executivo + 10 %" if _L_f else
          f"≈ {L_ramal:.1f} m por fase e por módulo (estimado)") + (f" – manual: {c_man:g} mm²; uma bitola acima pela corrente de alta frequência" if c_man and c_rec != c_man else "")
       + (" – bitola a confirmar no manual do módulo SiC" if sic else ""), "NBR NM 280 classe 5; NBR 5410", _L_f or round(3 * esc["n"] * L_ramal, 1), "m"))
    a(("Ramais aos módulos", f"Cabo flexível Cu {pe_mod} mm² verde-amarelo, PE de cada módulo à barra PE"
       + (" (soma dos cortes da tabela de cabos do projeto executivo + 10 %)" if _L_pe else ""), "NBR NM 280 classe 5",
       _L_pe or round(esc["n"] * L_ramal, 1), "m"))
    a(("Terminais", f"Terminal de compressão tubular de cobre estanhado {c_rec} mm² " + ("furo M8, palma ≤ 4 mm " if _geo else "")
       + "(fases, lado do BARRAMENTO)", "compressão com matriz do fabricante do terminal", 3 * esc["n"], "pç"))
    a(("Terminais", f"Terminal de compressão tubular de cobre estanhado {c_rec} mm² (fases, lado do MÓDULO) – furo conforme o borne do módulo"
       + (" (PREMISSA até o manual do módulo SiC)" if sic else ""), "compressão com matriz do fabricante do terminal", 3 * esc["n"], "pç"))
    if _geo and _geo.get("derivs"):
        # v1.54.0 (banca 06 5.1): os torques da DIN 43673 pressupõem arruela cônica de mola (DIN 6796) – ela compensa a fluência do
        # cobre e os ciclos térmicos; a porca flangeada serrilhada morde o estanho e não tem elemento elástico
        a(("Barramento", "Derivações aos módulos: pino roscado M8 × 25 prensado de cabeça embutida (autocravante – self-clinching, aço inox, cabeça rente na face "
           "OPOSTA ao terminal) + arruela cônica de mola M8 (DIN 6796) + porca sextavada M8 classe 8 – pino instalado na bancada antes de "
           "montar as barras; pasta de contato só na face de contato, rosca seca", "pino: catálogo do fabricante (PREMISSA, furo e "
           "prensagem em cobre); DIN 6796; ISO 4032 classe 8; torque DIN 43673", 3 * esc["n"], "cj"))
    a(("Barramento", "Ferragem das uniões: parafusos, arruelas e porcas da ligação geral → barra (H1), da barra PE e da fixação dos "
       "suportes, porcas gaiola M6 das orelhas dos módulos, pasta de contato para cobre, termocontrátil dos terminais, abraçadeiras, "
       "trilho DIN, terminais de fim, tampas e pontes de curto dos bornes", "conforme o projeto executivo", 1, "lote"))
    a(("Terminais", f"Terminal de compressão {pe_mod} mm² (PE dos módulos)", "idem", 2 * esc["n"], "pç"))
    a(("Aterramento", f"Barra PE de cobre {pe_bar[0]} × {pe_bar[1]} mm (≥ {S_pe_b:.0f} mm² para a barra de fase de {S_b:.0f} mm²), na largura do painel, "
       "com furação para os PE dos módulos, da entrada e das cordoalhas", "IEC 61439-1 tabela 5 (seção do PE)", round(W / 1000 + 0.2, 1), "m"))
    a(("Canaletas", ("Canaleta de PVC 60 × 40 mm com tampa, vertical de SINAL (TC e comunicação) na FRENTE da faixa lateral direita, "
                      "afastada dos 2 barramentos (posição do 3D)" if alim2 else
                      "Canaleta de PVC 80 × 60 mm com tampa, vertical de SINAL (TC e comunicação) na faixa lateral oposta ao barramento"),
       "PVC antichama", round(ncol * H / 1000 * 0.85, 1), "m"))
    _jtc = 1 if (sic or not pn["tc"].get("auxiliar")) else 1 + int(pn["tc"].get("qtd_aux", 0) // 3)   # jogos de TC que chegam ao painel
    a(("Bornes", "Bornes seccionáveis com ponte de curto para TC: S1/S2 das 3 fases (régua -X1 do esquema); blindagem aterrada na barra PE",
       "borne de TC com ponte de curto, 6 mm²", 6 * _jtc * ncol, "pç"))
    a(("Bornes", "Bornes de passagem 2,5 mm² para a RS485 da IHM (A, B, GND) para a supervisão", "trilho DIN", 3 * ncol, "pç"))
    a(("Bornes", "-X16: tomada RJ45 blindada para trilho DIN (Modbus TCP da IHM para a supervisão), ao lado dos bornes -X14",
       "Cat6 blindada", ncol, "pç"))
    a(("Comunicação", (f"-W41 (CAN, controle entre os {esc['n']} módulos): par trançado blindado com H, L e GND, em cadeia módulo a módulo, "
                       "malha aterrada conforme o esquema, com as terminações de 120 Ω TR.2 e TR.3 nas portas CAN LIVRES das 2 pontas da "
                       "cadeia (primeiro e último módulo); -W40 (RS485 da IHM): par trançado blindado com A, B e GND, rota e bornes "
                       "conforme o esquema elétrico, com a terminação de 120 Ω TR.1 no último módulo da cadeia. Bornes "
                       "CAN1/CAN2 do módulo: PREMISSA, conforme o manual do módulo – a montadora passa, fixa, identifica e ensaia a "
                       "continuidade" if sic else
                       "Cabo RS485 com 2 pares trançados e blindagem geral 0,5 mm² (par 1 = A/B, par 2 = GND) em cadeia módulo a módulo até a IHM + resistor de terminação 120 Ω"),
       "conforme o esquema elétrico", 1, "lote"))
    _s_tc = float(((el.get("tc") or {}).get("secao")) or 2.5)        # mesma seção do -W20 (esquema) – memória de cálculo do TC
    a(("Comunicação", "Cabo de sinal dos TC dentro do painel (bornes -X1 → módulo mestre" + ("" if sic else " e laço pelos módulos")
       + f"): cabo blindado 6 × {_s_tc:g} mm² (3 pares S1/S2, preto numerado – mesma seção do cabo -W20 do QGBT)", "conforme o esquema elétrico", 1, "lote"))
    a(("IHM", ("Recorte 192 × 138 mm na porta superior (desenho do gabinete do fabricante dos módulos) e fixação da IHM 7\""
) + " (a IHM vem com os módulos, fornecimento Electric) – uma por gabinete físico, "
       "uma só cadeia de comunicação com todos os módulos", "conforme o 3D", n_fisicos(pn), "pç"))
    a(("Identificação", "Plaquetas de identificação (acrílico gravado), anilhas nos cabos, etiqueta de risco de arco elétrico"
       + (f" (energia incidente a 455 mm: lado de linha dos gerais {gu['E_linha']:.1f} cal/cm²; barramento e módulos "
          f"{gu['E_carga']:.2f} cal/cm²)" if gu.get("E_linha") is not None else "") + ", diagrama na porta"
       + (", placa \"DUAS ALIMENTAÇÕES – desligar os 2 disjuntores do QGBT antes de intervir\"" if alim2 else "")
       # v1.54.0 (banca H14 / 06 7.2): a porta traseira também dá acesso a partes energizadas → placas também nela
       + (" – etiqueta de arco e placa de duas alimentações também na PORTA TRASEIRA" if alim2 else " – etiqueta de arco também na PORTA TRASEIRA")
       + "; placa de identificação com os dados nominais da folha de ensaios do projeto executivo (Ui/Uimp pelo menor componente, RDF, "
       "corrente de cada entrada, forma de separação e ambiente EMC)", "NR-10; NBR IEC 61439-1/-2 §6", 1, "cj"))
    _nc = sum(int((g.get("cabo") or {}).get("paralelos") or 1) * (4 if ped.fios == "3P4W" else 3) + int((g.get("cabo") or {}).get("n_pe") or 1)
              for g in gabs)                                    # v1.53.1: = lista de cabos (fases × paralelos + PE)
    a(("Entrada de cabos", f"Placa de passagem na base com prensa-cabos/vedação para {_nc} "
       "cabos unipolares do QGBT (fases + PE)" + (
           f"; os cabos sobem RETOS do piso aos bornes de BAIXO dos gerais (alimentação reversa): por cima não cabe o raio de curvatura "
           f"({_eg['R']:.0f} mm = {_eg['k']:g} × Ø {_eg['D']:.0f} mm + {_eg['reta']:.0f} mm reto > {_eg['folga']:.0f} mm livres até o "
           "módulo – PREMISSA de raio até o catálogo do cabo)" if _eg.get("reversa") else ""),"placa não magnética (alumínio) – obrigatória: cabos unipolares de até 800 A passam separados (correntes parasitas)", ncol, "cj"))
    if cmd_ext:
        a(("Comando", "Comando conforme o esquema elétrico (DPS, fusíveis, transformador de comando, sinaleiros) – ver planilha por tag",
           "conforme o esquema", 1, "lote"))
    # v1.54.0 (banca H9/H10): §10.10 sem cálculo (ventilação forçada, > 630 A) e §10.11 sem cálculo isolado (Icc > 10 kA)
    _tlv = {}
    try:
        from .doc_ativo import temperatura_local as _tlf2
        _tlv = _tlf2(ped, res) or {}
    except Exception:                                           # noqa: BLE001
        _tlv = {}
    _Tamb = float(_tlv.get("ar_max_ext") or ped.amb_c or 0)
    a(("Verificação de projeto", f"Verificações de projeto da montadora (fabricante do conjunto) – PENDENTES até o relatório: (1) elevação "
       f"de temperatura (§10.10) com {(pn.get('termica') or {}).get('perdas_w', {}).get('total', 0) / 1000:.1f} kW de perdas internas, "
       "RDF 1,0 (todos os módulos operam juntos e continuamente) e ar ambiente de projeto " + f"{_Tamb:.0f} °C"
       + (" – acima das condições normais (§7.1), condição especial acordada (§7.2)" if _Tamb > 40 else "")
       + ": SÓ por ensaio (§10.10.2) ou derivação de projeto ensaiado (§10.10.3) – o cálculo do §10.10.4 não se aplica (ventilação "
       "forçada pelos módulos, circuitos > 630 A, calor não uniforme); (2) suportabilidade ao curto-circuito (§10.11): sistema de barras "
       "e suportes com ensaio declarado ou comparação com projeto de referência ensaiado pela tab. 13 (mesmo passo ou maior, mesmo "
       "suporte, vão igual ou menor), com I²t e crista deixados passar pelos gerais ≤ os do ensaio de referência – o cálculo Electric "
       "(IEC 60865-1) é pré-dimensionamento; (3) §10.2 a §10.5 e §10.13 (materiais, IP2X, distâncias, proteção contra choque e operação "
       "mecânica dos intertravamentos); entregar os relatórios e a declaração de conformidade",
       "NBR IEC 61439-1 §10 (10.10.2/10.10.3, 10.11, tab. 13) e anexo D; NBR IEC 61439-2", 1, "vb"))
    a(("Mão de obra", "Montagem mecânica, barramentos, ramais, fiação de sinal, instalação e ligação dos módulos e da IHM, identificação, "
       "ensaios de rotina e TAF, embalagem para transporte com os módulos MONTADOS e ligados no painel", "NBR IEC 61439-2 cap. 11", 1, "vb"))
    import re as _re                                 # vírgula decimal (documento em português)
    _v = lambda t: _re.sub(r"(§\s?\d+(?:\.\d+)+|\b\d+\.\d+\.\d+(?:\.\d+)*)|(?<=\d)\.(?=\d)", lambda m_: m_.group(1) or ",", t)   # noqa: E731  §10.11 e NR-10 10.3.9 ficam
    return [(g, _v(d_), _v(r_), q, u) for g, d_, r_, q, u in L]
