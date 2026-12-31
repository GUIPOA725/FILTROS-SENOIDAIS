"""Cálculos elétricos do painel de filtro ativo AHF/SVG (v1.46.0) – memória de cálculo para o projeto executivo.

Fonte única para o esquema de força/comando/medição (fsen/eplan/ativo_qet.py), o memorial e a lista de material.
Cada item devolve (grandeza, valor, critério, norma, status) para o memorial e o RESUMO, e os números usados nos desenhos.

Normas (o projeto segue a IEC; a NBR equivalente vale no Brasil):
  - Curto-circuito: IEC 60909-0 (Ik3 máx. com c_max e cabo a 20 °C, Ik mín. com c_min e cabo quente, κ local, ip, fator m da
    componente contínua); disjuntores IEC 60947-2 (Icu, Icm = n·Icu tab. 2); conjunto NBR IEC 61439-1 §10.11; esforços IEC 60865-1.
  - Cabos de campo: IEC 60364-5-52 / NBR 5410 (tab. 39 método F; FCT tab. 40; FCA tab. 42 ref. 4 bandeja perfurada e ref. 5
    leito), coordenação IB ≤ In ≤ Iz (IEC 60364-4-43 §433.1) ou dispensa da sobrecarga (§433.3.1 b), curto adiabático
    S ≥ √(I²t)/k com I²t = Ik²·(m+n)·t (IEC 60364-4-43 §434.5.2 + IEC 60909-0 §4.8), condutores em paralelo sem dividir a Ik
    (§434.4), PE pela IEC 60364-5-54 §543.1.2, contatos indiretos TN (NBR 5410 §5.1.2.2.4).
  - Harmônicas no cabo: IEC 60287-1-1 §2.1.2 (pelicular ys) e §2.1.4 (proximidade yp, trifólio).
  - Barramento: DIN 43671 (capacidade da barra nua, fator k2 de temperatura), harmônicas pela fórmula de placa (PREMISSA).
  - Fiação interna: NBR IEC 61439-1 Anexo H (fsen/fiacao_iec61439.py), borne a 70 °C.
  - Arco: IEEE 1584-2018 (VCB, VCBB e HCB – pior caso), fronteira de arco a 1,2 cal/cm² (IEEE 1584 / NFPA 70E).
  - TC: IEC 61869-2 (classe 0,5, FS, carga nominal ≥ carga real; Ith/Idyn ≥ curto da barra).
v1.54.0 (banca H6–H12 / M cabos e curto, 25/12/2026): ver os comentários "v1.54.0 (banca …)" em cada mudança.
"""
import math

RAIZ3 = math.sqrt(3)
RHO20 = 0.017241          # Ω·mm²/m cobre recozido 20 °C – só para seções fora da tabela IEC 60228 abaixo
ALFA = 0.00393
X_CABO_OHM_KM = 0.08      # (antigo, 50 Hz – não usado desde a v1.54.0: a reatância sai de x_cabo_ohm_m na frequência real)
K_CU_XLPE = 143           # IEC 60364-5-54 tab. A.54.2 – Cu, isolação XLPE/EPR 90 → 250 °C (guia Prysmian tab. 37)
K_PE_ISOLADO = 176        # v1.54.0: PE isolado XLPE/EPR não incorporado ao cabo, 30 → 250 °C (IEC 60364-5-54; guia Prysmian tab. 38)
T_CURTO_MONTANTE_S = 0.05   # v1.53.2 (REQ-ATV-037, decisão do engenheiro): curto eliminado no INSTANTÂNEO do disjuntor a montante –
#   IEEE 1584 (tempo de abertura de disjuntor BT de potência com disparo integral ≈ 3 ciclos); PREMISSA até o I²t/curva do catálogo
#   (IEC 60364-4-43 §434.5.2: abaixo de 0,1 s vale o I²t de passagem do fabricante); exige falta ≥ Ii e curto retardado desligado
T_CURTO_S = 0.02          # tempo de passagem conservador para MCCB limitador (½ ciclo + arco) – só no ramal com disjuntor por módulo
C_MIN_BT = 0.95           # v1.54.0 (banca M curto): IEC 60909-0 tab. 1 – c_min em BT (corrente MÍNIMA de curto)
T_COND_QUENTE = 90.0      # v1.54.0: condutor na temperatura máxima de serviço para a corrente mínima (IEC 60909-0: R no fim do curto)
SECOES = (16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300)
# IEC 60364-5-52 tab. B.52.13 (NBR 5410 tab. 39) – Cu, XLPE/EPR 90 °C, ar 30 °C, método F, unipolares em trifólio, 3 carregados
# v1.54.0 (banca cabos): 16 mm² = 101 A (tab. 39 col. 5, conferida no guia Prysmian), antes 104 A
IZ_F_TRIFOLIO = {16: 101, 25: 135, 35: 169, 50: 207, 70: 268, 95: 328, 120: 383, 150: 444, 185: 510, 240: 607, 300: 703}
# tab. B.52.14 (NBR tab. 40) – XLPE/EPR, temperatura ambiente
FCT_XLPE = {25: 1.04, 30: 1.00, 35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82, 55: 0.76, 60: 0.71}
# NBR 5410 tab. 42 (conferida no guia Prysmian, tab. 13): ref. 4 camada única em bandeja perfurada; ref. 5 camada única em leito/suporte
FCA_BANDEJA = {1: 1.00, 2: 0.88, 3: 0.82, 4: 0.77, 5: 0.75, 6: 0.73, 7: 0.73, 8: 0.72, 9: 0.72}
FCA_LEITO = {1: 1.00, 2: 0.87, 3: 0.82, 4: 0.80, 5: 0.80, 6: 0.79, 7: 0.79, 8: 0.78, 9: 0.78}   # v1.54.0 (banca cabos)
METODOS = {"F": "bandeja perfurada / leito, cabos unipolares em trifólio (método F)"}
# v1.54.0 (banca cabos): R20 máxima IEC 60228 (Ω/km) – classe 2 (cabos de campo) e classe 5 (flexível, ramais); guia Prysmian tab. 18
R20_CL2 = {1.5: 12.1, 2.5: 7.41, 4: 4.61, 6: 3.08, 10: 1.83, 16: 1.15, 25: 0.727, 35: 0.524, 50: 0.387, 70: 0.268, 95: 0.193,
           120: 0.153, 150: 0.124, 185: 0.0991, 240: 0.0754, 300: 0.0601}
R20_CL5 = {1.5: 13.3, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.780, 35: 0.554, 50: 0.386, 70: 0.272, 95: 0.206,
           120: 0.161, 150: 0.129, 185: 0.106, 240: 0.0801, 300: 0.0641}
F_ENCH = {2: 0.92, 5: 0.80}      # v1.54.0: fator de enchimento do condutor (diâmetro dc = 1,128·√(S/f)) – PREMISSA
GMR_FATOR = 0.75                 # v1.54.0: raio médio geométrico = 0,75 × raio do condutor encordoado – PREMISSA
DT_ZONA_GERAIS = 5.0     # K acima do ar da sala na zona dos gerais (compartimento inferior) – PREMISSA (v1.53.1, I6)
K_DJ_POR_K = 0.01        # redução conservadora do disjuntor por K acima de 40 °C – PREMISSA até a curva do catálogo
T_BARRA_MAX, T_BARRA_REF = 65.0, 50.0   # (antigo – v1.54.0 usa capacidade_barra)
# v1.54.0 (banca H11): barramento – DIN 43671 (barra Cu NUA, CA, ar 35 °C, barra 65 °C); valores em dados/componentes_db.yaml
# (ferragens.barra_ampacidade_A); pintada só onde o valor da norma foi conferido (50 × 10 = 1020 A – parecer 05 da banca)
BARRA_DIN_NUA = {"30x10": 573, "40x10": 715, "50x10": 852, "60x10": 985, "80x10": 1240, "2x40x10": 1290, "2x50x10": 1510}
BARRA_DIN_PINTADA = {"50x10": 1020}
DIN_T_AR, DIN_T_BARRA = 35.0, 65.0
T_BARRA_ADM = 90.0       # v1.54.0 (banca H11): temperatura admissível da barra limitada pelos terminais ligados a ela (cabo HEPR/XLPE
#   90 °C dos ramais e do alimentador; NBR IEC 61439-1 tab. 6: barra limitada pelos componentes ligados) – PREMISSA até os fabricantes
#   do disjuntor e dos módulos confirmarem
DT_MOD_K = 15.0          # v1.54.0 (banca H11): elevação do ar ATRAVÉS do módulo (= painel_ativo.DT_MOD) quando a vazão real não é conhecida
T_BORNE_MODULO = 70.0    # v1.54.0 (banca cabos): borne do módulo ensaiado com condutor a 70 °C (IEC 61439-1 Anexo H; fiacao_iec61439) –
#   PREMISSA até o fabricante dos módulos declarar 90 °C
L_RAMAL_M = 3.0          # ramal barramento → módulo ≤ 3 m (IEC 60364-4-43 §434.2.1) – usado no Ik mínimo nos bornes do módulo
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
# Esforço eletrodinâmico (IEC 60865-1 §5.2–5.4): F = μ0/2π·(√3/2)·ip²·l/am (fase central, trifásico); σ = Vσ·Vr·β·F·l/(8·Z)
# β = 0,73 (viga contínua, ≥ 3 vãos), limite da norma q·Rp0,2 com q = 1,5 (seção retangular).
# Rp0,2 do cobre: PREMISSA 180 N/mm² (Cu-ETP R240 meio-duro, EN 13601) – confirmar com o fornecedor da barra.
BETA_VIGA = 0.73
GAMMA_VIGA = 3.56         # v1.54.0 (banca H12): fator da frequência própria, viga contínua ≥ 3 vãos (IEC 60865-1 tab. 3)
E_CU = 1.15e11            # Pa – módulo de elasticidade do cobre – PREMISSA
RHO_CU = 8900.0           # kg/m³
M_DERIV_KG = 0.2          # v1.54.0: massa concentrada por vão (terminal + pino + porca + ponta de cabo) – PREMISSA (estimativa de Rayleigh)
Q_RET = 1.5
RP02_CU = 180.0
D_FURO_MM = 8.5           # v1.54.0 (banca 3.5): furo do pino M8 prensado na largura da barra – seção líquida no momento máximo
ALFA_APOIO = 1.1          # força no apoio intermediário (IEC 60865-1 tab. 3, viga contínua)
VAO_ISOL_MM = 300.0       # vão máximo entre isoladores do barramento vertical (desenho 3D, painel3d_ativo)
MARGEM_SIGMA = 0.90      # v1.53.1 (auditoria 5): σ ≤ 90 % do limite na escolha do vão (critério Electric – evita passar no limite)
VAOS_ISOL_MM = (300.0, 250.0, 200.0, 150.0, 100.0)   # v1.53.1: o cálculo escolhe o MAIOR vão que passa (σ ∝ l², F ∝ l)
VAO_H1_MM = 430.0         # v1.54.0 (banca H12): trecho livre da barra entre o borne do disjuntor geral e o 1º suporte (3D atual)
APOIO_H1_MM = 100.0       # v1.54.0 (banca H12): apoio exigido a ≤ 100 mm do borne do disjuntor geral
PASSO_FASES_MM = {3: 35.0, 4: 24.0}   # v1.53.2 (REQ-PNL-035): 3 fases a 35 mm = espessura 10 + ferragem da derivação 15 + isolação 8 +
#   margem 2 (antes 30 mm: a derivação aparafusada deixava < 8 mm até a outra fase)
FERRAGEM_DERIV_MM = 15.0   # v1.53.2 (auditoria do executivo, decisão do engenheiro 25/12/2026 – opção a): pino M8 × 25 prensado de cabeça
#   embutida (cabeça rente na face oposta; ponta 25 − 10 = 15 mm acima da face do terminal) > terminal 70 mm² furo M8 (palma ≤ 4 mm,
#   PREMISSA) + porca flangeada serrilhada DIN 6923 M8 (m = 8 mm) = 12 mm. A 1ª versão (M10 + arruelas, 12 mm) somava errado: ≈ 20 mm.
TORQUE_DERIV_NM = 20.0     # M8 em barra de cobre – DIN 43673 (M8 20 N·m, a mesma tabela do M10 40 N·m já usada no projeto)
DIST_ISOL_MM = 8.0         # NBR IEC 61439-1 tab. 1 com Uimp 8 kV (conservador; o Uimp declarado sai do menor componente – v1.54.0 banca)
PASSO_FASES_MM_ANT = 30.0   # centro a centro das barras verticais (= desenho 3D); faces largas voltadas uma para a outra
ICC_ISENCAO_KA, CORTE_ISENCAO_KA = 10.0, 17.0   # v1.54.0 (banca H9): NBR IEC 61439-1 §10.11.2 a) e b)
SERIE_PE = (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240)


def _tab(t, x):
    ks = sorted(t)
    for k in ks:
        if x <= k:
            return t[k]
    return t[ks[-1]]


def _f(x, n=1):
    return f"{float(x):.{n}f}".replace(".", ",")


def rdc_ohm_m(secao, T=90.0, classe=2):
    """Resistência CC por metro à temperatura T. v1.54.0 (banca cabos): R20 máxima da IEC 60228 (classe 2 ou 5), não ρ."""
    tb = R20_CL5 if classe == 5 else R20_CL2
    r20 = tb[secao] / 1000 if secao in tb else RHO20 / secao
    return r20 * (1 + ALFA * (T - 20))


def d_condutor_mm(secao, classe=2):
    """Diâmetro do condutor (mm) – PREMISSA: dc = 1,128·√(S/f), f = enchimento (0,92 classe 2 compactado, 0,80 classe 5)."""
    return 1.128 * math.sqrt(float(secao) / F_ENCH.get(classe, 0.92))


def d_cabo_mm(secao):
    """Diâmetro externo estimado do cabo unipolar 0,6/1 kV (mesma estimativa da plataforma, painel3d._d_cabo) – PREMISSA."""
    from .painel3d import _d_cabo
    return _d_cabo(float(secao))


def ys_pelicular(secao, f_hz, T=90.0, classe=2):
    """Fator de efeito pelicular ys (IEC 60287-1-1 §2.1.2), condutor redondo encordoado (ks = 1)."""
    r = rdc_ohm_m(secao, T, classe)
    xs2 = 8 * math.pi * f_hz / r * 1e-7
    xs = math.sqrt(xs2)
    if xs <= 2.8:
        return xs ** 4 / (192 + 0.8 * xs ** 4)
    if xs <= 3.8:
        return -0.136 - 0.0177 * xs + 0.0563 * xs ** 2
    return 0.354 * xs - 0.733


def yp_proximidade(secao, f_hz, s_mm=None, T=90.0, classe=2):
    """v1.54.0 (banca cabos – kh com proximidade): fator de proximidade yp de 3 cabos unipolares (IEC 60287-1-1 §2.1.4.1, trifólio),
    kp = 1 (conservador). s = distância entre eixos (trifólio encostado: s = diâmetro externo). Acima de xp = 2,8 a fórmula é
    extrapolada (limite de validade da norma) – usada como estimativa, como na literatura de cabos com harmônicas."""
    r = rdc_ohm_m(secao, T, classe)
    xp4 = (8 * math.pi * f_hz / r * 1e-7) ** 2
    Fp = xp4 / (192 + 0.8 * xp4)
    dc = d_condutor_mm(secao, classe)
    s = float(s_mm or d_cabo_mm(secao))
    q = (dc / s) ** 2
    return Fp * q * (0.312 * q + 1.18 / (Fp + 0.27))


def fator_harmonicas(secao, espectro, f1, s_mm=None, classe=2, proximidade=True):
    """Fator de aquecimento do cabo pela corrente harmônica: √(Σ (Ih/I)²·(1+ys_h+yp_h)/(1+ys_1+yp_1)). espectro: {ordem: A}.
    v1.54.0 (banca cabos): inclui o efeito de PROXIMIDADE (IEC 60287-1-1 §2.1.4) além do pelicular; s_mm = distância entre eixos
    (padrão: trifólio encostado)."""
    tot = math.sqrt(sum(v * v for v in espectro.values())) or 1.0

    def _y(f):
        return ys_pelicular(secao, f, classe=classe) + (yp_proximidade(secao, f, s_mm, classe=classe) if proximidade else 0.0)
    y1 = _y(f1)
    k = math.sqrt(sum((v / tot) ** 2 * (1 + _y(h * f1)) / (1 + y1) for h, v in espectro.items()))
    return max(k, 1.0)


def x_cabo_ohm_m(secao, f_hz, s_mm=None, classe=2):
    """v1.54.0 (banca cabos – X a 60 Hz): reatância de sequência positiva por condutor, X = 2πf·2·10⁻⁷·ln(GMD/GMR); trifólio encostado
    (GMD = diâmetro externo), GMR = 0,75·rc (PREMISSA). Para 185 mm² a 60 Hz dá ≈ 0,10 Ω/km, a ordem de grandeza dos catálogos."""
    s = float(s_mm or d_cabo_mm(secao)) / 1000
    gmr = GMR_FATOR * d_condutor_mm(secao, classe) / 2000
    return 2 * math.pi * f_hz * 2e-7 * math.log(s / gmr)


def x_laco_pe_ohm_m(secao, pe, f_hz, classe=2):
    """v1.54.0 (banca – contatos indiretos TN): reatância do laço fase + PE (ida e volta) por metro de rota, PE encostado ao trifólio:
    X = 2πf·4·10⁻⁷·ln(d/√(GMR_f·GMR_pe)), d = (De_fase + De_pe)/2 + De_fase/2 (PREMISSA – conservador para a corrente mínima)."""
    d = (d_cabo_mm(secao) + d_cabo_mm(pe)) / 2 + d_cabo_mm(secao) / 2
    g1, g2 = GMR_FATOR * d_condutor_mm(secao, classe) / 2, GMR_FATOR * d_condutor_mm(pe, classe) / 2
    return 2 * math.pi * f_hz * 4e-7 * math.log(d / math.sqrt(g1 * g2))


def fator_m(kp, Tk, f_hz=60.0):
    """v1.54.0 (banca H6): fator m da componente contínua no efeito térmico do curto (IEC 60909-0:2016 §4.8 / IEC 60865-1 §6):
    m = 1/(2·f·Tk·ln(κ−1))·[e^(4·f·Tk·ln(κ−1)) − 1]; com n = 1 (curto longe do gerador) I²t = Ik²·(m + n)·Tk."""
    if kp <= 1.0 + 1e-9 or Tk <= 0:
        return 0.0
    x = math.log(kp - 1)
    return 1 / (2 * f_hz * Tk * x) * (math.exp(4 * f_hz * Tk * x) - 1)


def disjuntor_referencia(In_a, Icu_min_ka=0.0):
    """v1.55.0: disjuntor de REFERÊNCIA de catálogo publicado (dados/disjuntores_referencia.yaml) com a mesma corrente nominal e
    Icu ≥ Icu_min – prova de mercado para o requisito de compra do geral; não é a escolha da marca. None se não houver."""
    import os
    try:
        import yaml
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "disjuntores_referencia.yaml")
        d = yaml.safe_load(open(p, encoding="utf-8")) or {}
    except Exception:
        return None
    for m in d.get("modelos") or []:
        if float(m.get("In_a") or 0) == float(In_a) and float(m.get("Icu_ka_400v") or 0) >= float(Icu_min_ka or 0):
            return dict(m, fonte_cat=d.get("fonte", ""))
    return None


def i2t_referencia(ref, Ik_ka):
    """v1.55.0: I²t deixado passar (A²s) pelo disjuntor de referência em Ik (kA), interpolado log-log na curva do catálogo; None
    fora da faixa do gráfico (não extrapola)."""
    pts = sorted((float(a), float(b)) for a, b in ((ref or {}).get("i2t_400v") or []))
    if len(pts) < 2 or not (pts[0][0] <= Ik_ka <= pts[-1][0]):
        return None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= Ik_ka <= x1:
            t = (math.log(Ik_ka) - math.log(x0)) / (math.log(x1) - math.log(x0))
            return math.exp(math.log(y0) + t * (math.log(y1) - math.log(y0)))
    return None


def i2t_curto(Ik_ka, Tk, kp, f_hz=60.0, i2t_catalogo_a2s=0.0):
    """v1.54.0 (banca H6): integral de Joule (A²s) – I²t de catálogo do dispositivo, se informado (IEC 60364-4-43 §434.5.2), senão
    Ik²·(m+n)·Tk (IEC 60909-0 §4.8, n = 1)."""
    if i2t_catalogo_a2s and float(i2t_catalogo_a2s) > 0:
        return float(i2t_catalogo_a2s)
    return (Ik_ka * 1000) ** 2 * (fator_m(kp, Tk, f_hz) + 1.0) * Tk


def _fca(n, suporte=None):
    """v1.54.0 (banca cabos): FCA da NBR 5410 tab. 42 pelo suporte – bandeja perfurada (ref. 4) ou leito (ref. 5); sem suporte
    definido, o MENOR dos dois (vale para qualquer um)."""
    if suporte == "bandeja":
        return _tab(FCA_BANDEJA, n)
    if suporte == "leito":
        return _tab(FCA_LEITO, n)
    return min(_tab(FCA_BANDEJA, n), _tab(FCA_LEITO, n))


def _txt_suporte(suporte):
    return {"bandeja": "bandeja perfurada (NBR 5410 tab. 42 ref. 4)", "leito": "leito (NBR 5410 tab. 42 ref. 5)"}.get(
        suporte, "menor entre bandeja perfurada (ref. 4) e leito (ref. 5) da NBR 5410 tab. 42 – vale para os dois")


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


def _queda(I_B, espectro, Rdc, X, secao, f1, V, cosphi, npar=1):
    """v1.54.0 (banca cabos – queda do AHF): queda FUNDAMENTAL (só a parcela de 60 Hz da corrente, com cos φ) e tensão HARMÔNICA no
    cabo (RSS de Ih·|R(1+ys+yp) + jX·h|, em % de U0) – a corrente do AHF é quase toda harmônica."""
    tot = math.sqrt(sum(v * v for v in espectro.values())) or 1.0
    sinphi = math.sqrt(max(0.0, 1 - cosphi ** 2))
    du1, duh2 = 0.0, 0.0
    for h, v in espectro.items():
        I_h = I_B * v / tot
        if h == 1:
            du1 = RAIZ3 * I_h * (Rdc * (1 + ys_pelicular(secao, f1) + yp_proximidade(secao, f1)) * cosphi + X * sinphi) / V * 100
        else:
            Rh = Rdc * (1 + ys_pelicular(secao, h * f1) + yp_proximidade(secao, h * f1))
            duh2 += (RAIZ3 * I_h * math.hypot(Rh, X * h) / V * 100) ** 2
    return du1, math.sqrt(duh2)


def cabo_campo(I_B, In_prot, L_m, V, T_amb, espectro, f1, n_circ_bandeja=1, dU_max=2.0, cosphi=0.2, Ik_ka=0.0, t_cc_s=T_CURTO_S,
               kp_cc=1.0, i2t_a2s=0.0, suporte=None, s_min=0.0):
    """Alimentador QGBT → gabinete: menor (n paralelos × seção ≤ 240) que passa em TODOS os critérios.
    v1.54.0 (banca H6 / cabos): curto com I²t = Ik²·(m+n)·t (κ do ponto, kp_cc) ou I²t de catálogo (i2t_a2s), SEM dividir pelos
    condutores em paralelo (IEC 60364-4-43 §434.4: a falta num condutor é alimentada pelos dois lados); kh com proximidade; FCA pelo
    suporte; X na frequência real; queda fundamental + tensão harmônica."""
    fct = _tab(FCT_XLPE, T_amb)
    i2t = i2t_curto(Ik_ka, t_cc_s, kp_cc, f1, i2t_a2s) if Ik_ka > 0 else 0.0
    for npar in range(1, 7):
        fca = _fca(npar * n_circ_bandeja, suporte)
        for s in SECOES:
            if s > 240 or s < s_min:               # v1.64.0: s_min = seção mínima escolhida pelo engenheiro
                continue
            kh = fator_harmonicas(s, espectro, f1)
            Iz = npar * IZ_F_TRIFOLIO[s] * fct * fca / kh
            if not (Iz >= In_prot and I_B <= In_prot):
                continue
            Rdc = rdc_ohm_m(s) * L_m / npar
            R = Rdc * (1 + ys_pelicular(s, f1))
            X = x_cabo_ohm_m(s, f1) * L_m / npar
            dU, dUh = _queda(I_B, espectro, Rdc, X, s, f1, V, cosphi, npar)
            if dU > dU_max:
                continue
            s_cc = math.sqrt(i2t) / K_CU_XLPE                     # v1.54.0 (banca cabos, §434.4): sem ÷ npar
            if s < s_cc:
                continue
            st_ = npar * s                                          # IEC 60364-5-54 tab. 54.2 pela seção TOTAL da fase
            # v1.53.2 (REQ-ATV-037): PE pelo CÁLCULO (IEC 60364-5-54 §543.1.2, S = √(I²t)/k, k 176 PE isolado XLPE) quando há Ik;
            # a tab. 54.2 (S/2) é o método alternativo da §543.1.1 – a norma pede um OU outro, não o maior dos dois
            spe_req = (max(math.sqrt(i2t) / K_PE_ISOLADO, 16 if st_ > 16 else st_) if Ik_ka > 0 else
                       (st_ if st_ <= 16 else 16 if st_ <= 35 else st_ / 2))
            n_pe = 1 if spe_req <= 240 else 2
            spe = min((x for x in SECOES if x >= spe_req / n_pe), default=240)
            return dict(paralelos=npar, secao=s, Iz=round(Iz), I0=IZ_F_TRIFOLIO[s], FCT=fct, FCA=fca, kh=round(kh, 3),
                        dU_pct=round(dU, 2), dUh_pct=round(dUh, 2), R_ohm=R, R20_ohm=rdc_ohm_m(s, 20) * L_m / npar,
                        Rq_ohm=rdc_ohm_m(s, T_COND_QUENTE) * L_m / npar, X_ohm=X, S_cc_min=round(s_cc, 1),
                        S_pe_min=round(math.sqrt(i2t) / K_PE_ISOLADO, 1) if i2t else 0.0, I2t_a2s=round(i2t),
                        m_cc=round(fator_m(kp_cc, t_cc_s, f1), 3), pe=spe, n_pe=n_pe, L_m=L_m, suporte=suporte or "",
                        texto=f"{npar} × {s} mm² Cu 0,6/1 kV XLPE 90 °C por fase + PE {(str(n_pe) + ' × ') if n_pe > 1 else ''}{spe:g} mm² "
                              f"({METODOS['F']})")
    return dict(paralelos=6, secao=240, Iz=0, I0=IZ_F_TRIFOLIO[240], FCT=fct, FCA=_fca(6, suporte), kh=1, dU_pct=99, dUh_pct=0, R_ohm=0,
                R20_ohm=0, Rq_ohm=0, X_ohm=0, S_cc_min=0, S_pe_min=0, I2t_a2s=0, m_cc=0, pe=120, n_pe=2, L_m=L_m, suporte=suporte or "",
                texto="SEM SOLUÇÃO até 6 × 240 mm² – dividir o alimentador")


# ------------------------------------------------------------------ v1.54.0 (banca H11): barramento – funções públicas
def t_ar_camara_traseira(T_entrada, dT_modulo=None):
    """v1.54.0 (banca H11): ar em volta do barramento vertical, que fica na câmara TRASEIRA (descarga dos módulos):
    ar de entrada dos módulos + elevação do ar através do módulo (não '+5 K')."""
    return float(T_entrada) + float(DT_MOD_K if dT_modulo is None else dT_modulo)


def dt_modulo(pn, n_mod=None):
    """v1.54.0 (banca H11): elevação do ar através do módulo (K) = 3,1·P/Q (P em W, Q em m³/h – mesma regra do painel), pela vazão do
    fabricante quando declarada; sem ela, DT_MOD_K (15 K, PREMISSA)."""
    tm = (pn or {}).get("termica") or {}
    q = float(tm.get("vazao_modulo_m3h") or 0)
    fonte = str(tm.get("vazao_fonte") or "")
    n = int(n_mod or (pn or {}).get("n_modulos") or 0)
    p = float((tm.get("perdas_w") or {}).get("modulos") or 0) / n if n else 0.0
    if q > 0 and p > 0 and not fonte.startswith("estimada"):
        return 3.1 * p / q
    return DT_MOD_K


def _barra_chave(larg, esp, n_barras=1):
    return (f"{int(n_barras)}x" if int(n_barras) > 1 else "") + f"{float(larg):g}x{float(esp):g}"


def barra_txt(larg, esp, n_barras=1):
    """'50 × 10' / '2 × 50 × 10' (mesmo formato de painel_ativo.BARRAS)."""
    return (f"{int(n_barras)} × " if int(n_barras) > 1 else "") + f"{float(larg):g} × {float(esp):g}"


def _rac_placa(f_hz, esp_mm, T=T_BARRA_ADM):
    """Rac/Rdc de placa (fita) de espessura e – fórmula 1-D: x/2·(sinh x + sin x)/(cosh x − cos x), x = e/δ (PREMISSA, conservadora)."""
    rho = 1.7241e-8 * (1 + ALFA * (T - 20))
    d = math.sqrt(rho / (math.pi * f_hz * 4e-7 * math.pi))
    x = esp_mm / 1000 / d
    return x / 2 * (math.sinh(x) + math.sin(x)) / (math.cosh(x) - math.cos(x))


def kh_barra(esp_mm, espectro, f1, T=T_BARRA_ADM):
    """v1.54.0 (banca H11 – harmônicas na barra): fator de corrente √(Σ (Ih/I)²·Rac_h/Rac_1) – a tabela DIN já inclui o efeito a 50/60 Hz."""
    tot = math.sqrt(sum(v * v for v in espectro.values())) or 1.0
    r1 = _rac_placa(f1, esp_mm, T)
    return max(1.0, math.sqrt(sum((v / tot) ** 2 * _rac_placa(h * f1, esp_mm, T) / r1 for h, v in espectro.items())))


def capacidade_barra(larg, esp, n_barras=1, T_ar=DIN_T_AR, pintada=False, kh=1.0, T_barra=T_BARRA_ADM):
    """v1.54.0 (banca H11): capacidade da barra Cu pela DIN 43671 (nua por padrão – a barra especificada é Cu-ETP nua) com o fator
    de temperatura k2 = √((θ barra − θ ar)/(65 − 35)) e o fator de harmônicas kh: I = I_DIN·k2/kh.
    Devolve dict(I_din, k2, kh, I_adm, T_ar, T_barra, chave) ou None se a barra não está na tabela conferida."""
    ch = _barra_chave(larg, esp, n_barras)
    I_din = (BARRA_DIN_PINTADA if pintada else BARRA_DIN_NUA).get(ch)
    if not I_din:
        return None
    k2 = math.sqrt(max(0.0, float(T_barra) - float(T_ar)) / (DIN_T_BARRA - DIN_T_AR))
    return dict(I_din=I_din, k2=round(k2, 3), kh=round(float(kh), 3), I_adm=round(I_din * k2 / float(kh)), T_ar=round(float(T_ar), 1),
                T_barra=float(T_barra), chave=ch, pintada=bool(pintada))


def escolher_barra(I_req, T_ar, espectro, f1, pintada=False, T_barra=T_BARRA_ADM, barra_min=None):
    """v1.54.0 (banca H11): menor barra da tabela DIN conferida que passa: I_adm ≥ I_req. Devolve o dict de capacidade_barra +
    larg/esp/n/texto e ok. barra_min ('50 × 10'): o cálculo só AUMENTA a barra do desenho – nunca a reduz abaixo dela (critério
    Electric: a temperatura admissível da barra é PREMISSA e o desenho/suportes/derivações foram feitos para ela)."""
    cand = []
    for ch in (BARRA_DIN_PINTADA if pintada else BARRA_DIN_NUA):
        v = [float(x) for x in ch.split("x")]
        n, b, e = (int(v[0]), v[1], v[2]) if len(v) == 3 else (1, v[0], v[1])
        cb = capacidade_barra(b, e, n, T_ar, pintada, kh_barra(e, espectro, f1, T_barra), T_barra)
        if cb:
            cand.append(dict(cb, larg=b, esp=e, n=n, texto=barra_txt(b, e, n)))
    cand.sort(key=lambda c: (c["I_din"], c["n"]))
    if barra_min:
        try:
            nb_, b_, e_ = _barra_mm(barra_min)
            i_min = (BARRA_DIN_PINTADA if pintada else BARRA_DIN_NUA).get(_barra_chave(b_, e_, nb_))
        except (TypeError, ValueError):
            i_min = None
        if i_min:
            cand = [c for c in cand if c["I_din"] >= i_min] or cand
    ok = [c for c in cand if c["I_adm"] >= I_req]
    esc = ok[0] if ok else cand[-1]
    return dict(esc, ok=bool(ok), I_req=round(float(I_req)))


def _pe_ramal(s):
    """PE do ramal pela tab. 54.2 (S ≤ 16: S; ≤ 35: 16; acima: S/2) – a mesma regra do esquema (eplan/ativo_qet._pe_de)."""
    v = s if s <= 16 else 16 if s <= 35 else s / 2
    return min(x for x in SERIE_PE if x >= v)


def calcular(ped, res, pn):
    """Memória de cálculo elétrica completa. Devolve dict(itens=[...], gabinetes=[...], tc=..., curto=..., comando=..., barra=...)."""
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
        _dtr = ((esc.get("modulo") or {}).get("derating_temperatura") or (res.get("catalogo") or {}).get("derating_temperatura") or {})
        _ok_tl = bool(_dtr) and float(_tl["tdd_max"]) <= float(_tl["alvo"]) + 1e-9          # v1.55.0: com regra de redução
        _cap_ext = ""
        if _dtr and _tl.get("ar_max_ext"):
            _fx = max(0.0, 1 - float(_dtr.get("pct_por_c", 0)) / 100 * max(0.0, float(_tl["ar_max_ext"]) - float(_dtr.get("acima_de_c", 40))))
            _Ix = float(esc.get("I_total") or 0) * _fx
            _cap_ext = (f"; no ano extremo ({_tl['ar_max_ext']:.0f} °C) {_Ix:.0f} A disponíveis "
                        f"{'≥' if _Ix >= float(res['necessidade']['I_req']) else '<'} {float(res['necessidade']['I_req']):.0f} A necessários (sem margem)")
        it("Ambiente", "Ar na entrada dos módulos ao longo do ano (sala não climatizada)",
           f"{_tl['ar_min']:.0f} … {_tl['ar_max']:.0f} °C; > {_tl['Ta_max']:g} °C em {_tl['h_fora']} h/ano",
           (f"acima de {float(_dtr.get('acima_de_c', 40)):g} °C redução de {float(_dtr.get('pct_por_c', 0)):g} %/K "
            + ("(PREMISSA de mercado – curva do fabricante pedida)" if _dtr.get("premissa") else "(catálogo)") if _dtr else
            f"acima de {_tl['Ta_max']:g} °C vale a curva do fabricante (pedida)")
           + f"; TDD máx. no ano {_tl['tdd_max']:.1f} % ≤ {_tl['alvo']:g} % (AHF ideal – só o efeito da temperatura; o previsto com o residual real é a linha da TDD)"   # v1.54.0 (banca H4)
           + _cap_ext,
           "ano típico + ano extremo de 20 anos – estudo ATP 3.5; IEC 61439-1 §7.2 (condição especial acordada)", st="OK" if _ok_tl else "ATENÇÃO")
    # v1.53.1 (auditoria 3, I6): sala abrigada sem climatização – cabos, gerais e barramento verificados no ar MÁXIMO do ano extremo
    T_sala = max(T, float(_tl.get("ar_max_ext") or 0)) if _tl else T
    T_ger = T_sala + DT_ZONA_GERAIS
    n_tot = int(esc.get("n") or 1)
    dT_m = dt_modulo(pn, n_tot)                            # v1.54.0 (banca H11): câmara traseira = entrada + ΔT do módulo
    T_cam = t_ar_camara_traseira(T_sala, dT_m)
    if T_sala > T:
        for x in itens:
            if x["grandeza"] == "Temperatura de projeto do ar":
                x["valor"] = f"{T:g} °C (módulos) / {T_sala:.0f} °C (cabos, gerais e barramento)"
                x["criterio"] = (f"módulos pela curva do fabricante acima de {T:g} °C (pedida); cabos e disjuntores gerais verificados no "
                                 f"ar máximo do ano extremo na entrada dos módulos ({T_sala:.0f} °C; + {DT_ZONA_GERAIS:g} K na zona dos "
                                 f"gerais – PREMISSA); barramento e ramais na câmara traseira (descarga dos módulos): {T_sala:.0f} + "
                                 f"{dT_m:.0f} K = {T_cam:.0f} °C")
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
       f"c_max {c_max:g} × Un, trafo {ped.trafo_txt} uk {ped.trafo_z_pct:g} % com KT {rd['KT']:.4f}, R/X {R_X:.2f} (PREMISSA sem a placa), rede "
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
    suporte = (getattr(ped, "suporte_cabos", None) or None)              # v1.54.0: "bandeja" | "leito" | None (o menor FCA)
    # v1.49.7 (auditoria B5) / v1.54.0 (banca H7): o alimentador é protegido pelo -QF1/-QF2 NOVO no QGBT, especificado por este projeto:
    # tempo de eliminação = o informado no pedido; sem ele, o INSTANTÂNEO (50 ms – REQ-ATV-037) com Ii ≤ o calculado abaixo e curto
    # retardado DESLIGADO. O MESMO tempo vale para o cabo, o PE e o arco do lado de linha (um tempo só para o mesmo disjuntor).
    t_inf = float(getattr(ped, "t_protecao_montante_ms", 0) or 0)
    t_feed = (t_inf / 1000) if t_inf else T_CURTO_MONTANTE_S
    i2t_qgbt = float(getattr(ped, "i2t_qgbt_a2s", 0) or 0)                 # v1.54.0 (banca H6): I²t de catálogo, se informado
    out_g = []
    for j, g in enumerate(gabs):
        if not g.get("alimentador") and j > 0:
            out_g.append(dict(g, cabo=None, Ik_gab_ka=out_g[0]["Ik_gab_ka"] if out_g else Ik,
                              **({k_: out_g[0][k_] for k_ in ("Ik_min_ka", "Ik1_min_ka", "Ik1_max_ka", "kappa_gab", "R_X_gab")} if out_g else {})))
            continue
        I_B = g["I"] if g.get("alimentador") else sum(x["I"] for x in gabs)
        In_g = g["geral"]["In"]
        In_qgbt = float(getattr(ped, "disj_qgbt_a", 0) or 0)
        Ir_qgbt = In_g if not In_qgbt else min(In_qgbt, max(In_g, I_B * 1.25))
        _sso = bool(getattr(ped, "alimentador_sem_sobrecarga", False))      # v1.53.1 (REQ-ATV-036)
        I_cabo = I_B if _sso else max(In_g, Ir_qgbt)
        c = cabo_campo(I_B, I_cabo, L, V, max(T_sala, 30), esp, f1, n_circ, Ik_ka=Ik, t_cc_s=t_feed, kp_cc=kp, i2t_a2s=i2t_qgbt,
                       suporte=suporte, s_min=float(getattr(ped, "alimentador_secao_min_mm2", 0) or 0))
        if c["Iz"] > 0:                               # v1.50.0 (auditoria): desenhos e lista usam o cabo DESTA memória (fonte única)
            _al = pn.setdefault("protecao", {}).setdefault("alimentacao", {})
            _n_al = int(_al.get("n_alimentadores", 1) or 1)
            _al.update(n_por_fase=c["paralelos"], secao_mm2=c["secao"],
                       cabos=(f"{_n_al} alimentadores, cada um " if _n_al > 1 else "") + c["texto"])
        # v1.54.0 (banca – Ik no painel): MÁXIMO com o cabo a 20 °C (IEC 60909-0) e X na frequência real; κ LOCAL pelo R/X do painel;
        # MÍNIMO com c_min e cabo quente; fase-PE (TN) pelo laço fase + PE (Z0 = Z1 do trafo Dyn – PREMISSA)
        Zc_max = complex(R_s + c["R20_ohm"], X_s + c["X_ohm"])
        Ik_g = c_max * V / (RAIZ3 * abs(Zc_max)) / 1000
        RX_g = Zc_max.real / Zc_max.imag if Zc_max.imag else 1.0
        kp_g = kappa(RX_g)
        Zc_min = complex(R_s + c["Rq_ohm"], X_s + c["X_ohm"])
        Ik_g_min = C_MIN_BT * V / (RAIZ3 * abs(Zc_min)) / 1000
        _pe, _npe = float(c.get("pe") or 16), int(c.get("n_pe") or 1)
        Xl = x_laco_pe_ohm_m(c["secao"], _pe, f1) * L
        Z1_max = complex(R_s + c["R20_ohm"] + rdc_ohm_m(_pe, 20) * L / _npe, X_s + Xl)
        Z1_min = complex(R_s + c["Rq_ohm"] + rdc_ohm_m(_pe, T_COND_QUENTE) * L / _npe, X_s + Xl)
        Ik1_max = c_max * V / RAIZ3 / abs(Z1_max) / 1000
        Ik1_min = C_MIN_BT * V / RAIZ3 / abs(Z1_min) / 1000
        tag = g["geral"]["tag"]
        it("Alimentador", f"{tag}: corrente de projeto IB", f"{I_B:.0f} A ({g['n']} × {In_mod:g} A RMS)",
           "corrente nominal RMS dos módulos (harmônicas incluídas)", "manual do fabricante")
        it("Alimentador", f"{tag}: cabo QGBT → gabinete ({L:g} m)", c["texto"],
           (f"Iz = {c['paralelos']}×{c['I0']}×FCT {c['FCT']:.2f}×FCA {c['FCA']:.2f}÷kh {c['kh']:.2f} = {c['Iz']} A ≥ IB {I_B:.0f} A "
            "(sem proteção de sobrecarga: os módulos limitam a própria corrente)" if _sso else
            f"Iz = {c['paralelos']}×{c['I0']}×FCT {c['FCT']:.2f}×FCA {c['FCA']:.2f}÷kh {c['kh']:.2f} = {c['Iz']} A ≥ In {max(In_g, Ir_qgbt):.0f} A ≥ IB")
           + ("" if n_circ > 1 else "; um leito por alimentador (sem agrupamento entre alimentadores)")
           + f"; FCA: {_txt_suporte(suporte)}; kh com efeito pelicular e de proximidade (trifólio encostado, Ø do cabo estimado – PREMISSA)",
           "NBR 5410 tab. 39/40/42 (IEC 60364-5-52 B.52.13/14/20); IEC 60287-1-1 §2.1.2 e §2.1.4 (harmônicas)", c["Iz"] > 0)
        it("Alimentador", f"{tag}: queda de tensão", f"{_f(c['dU_pct'], 2)} % (fundamental); tensão harmônica no cabo {_f(c['dUh_pct'], 2)} % de U0",
           "queda fundamental ≤ 2 % no alimentador do filtro (critério Electric); a corrente do AHF é quase toda harmônica: a tensão "
           "harmônica no cabo (RSS de Ih·Zh, R com pelicular e proximidade, X·h) é informativa", "NBR 5410 §6.2.7; IEC 60287-1-1",
           c["dU_pct"] <= 2)
        it("Alimentador", f"{tag}: curto no cabo (adiabático)", f"S ≥ {c['S_cc_min']} mm² por condutor; PE ≥ {c['S_pe_min']} mm²",
           (f"I²t de catálogo {c['I2t_a2s'] / 1e6:.1f} MA²s" if i2t_qgbt else
            f"I²t = Ik² × (m + n) × t = {Ik:.1f}² kA² × ({c['m_cc']:.2f} + 1) × {t_feed * 1000:.0f} ms = {c['I2t_a2s'] / 1e6:.1f} MA²s "
            f"(κ {kp:.2f})")
           + "; Ik INTEIRA em cada condutor em paralelo (falta num condutor alimentada pelos dois lados)"
           + ("" if t_inf else "; disjuntor do QGBT no INSTANTÂNEO – PREMISSA 50 ms (IEEE 1584, ≈ 3 ciclos), Ii e curto retardado "
                                "desligado conforme o item 'disjuntor do QGBT'")
           + f"; k {K_CU_XLPE} (fase) e {K_PE_ISOLADO} (PE isolado)",
           "IEC 60364-4-43 §434.4 e §434.5.2 (NBR 5410 §5.3.5.5.2); IEC 60909-0 §4.8; IEC 60364-5-54 §543.1.2",
           c["secao"] >= c["S_cc_min"] and float(c["pe"]) * _npe >= c["S_pe_min"],
           None if (c["secao"] < c["S_cc_min"] or t_inf or i2t_qgbt) else "ATENÇÃO")
        if _sso:
            it("Alimentador", f"{tag}: coordenação", f"IB {I_B:.0f} A ≤ Iz {c['Iz']} A; proteção de sobrecarga dispensada, curto pelo disjuntor do QGBT",
               "condutor que não pode conduzir sobrecorrente: a carga são os módulos, que limitam a corrente de saída à nominal "
               "(PREMISSA até a confirmação do fabricante – pergunta B4 do RFQ); proteção contra curto verificada no item adiabático",
               "IEC 60364-4-43 §433.3.1 b) e §434", I_B <= c["Iz"], "ATENÇÃO")
        else:
            it("Alimentador", f"{tag}: coordenação", f"IB {I_B:.0f} ≤ In {max(In_g, Ir_qgbt):.0f} ≤ Iz {c['Iz']} A; I2 = 1,3·In ≤ 1,45·Iz",
               "proteção do cabo pelo disjuntor do QGBT (ajuste Ir)", "IEC 60364-4-43 §433.1",
               I_B <= max(In_g, Ir_qgbt) <= c["Iz"] and 1.3 * max(In_g, Ir_qgbt) <= 1.45 * c["Iz"])
        if T_sala > T:                                # v1.53.1 (I6): gerais no ar quente do ano extremo
            k_dj = max(0.0, 1 - K_DJ_POR_K * max(0.0, T_ger - 40))
            _rf = disjuntor_referencia(In_g)                  # v1.55.0: tabela de temperatura do catálogo de referência
            _dc = {float(k_): float(v_) for k_, v_ in ((_rf or {}).get("derating_c") or {}).items()}
            _tc = next((t_ for t_ in sorted(_dc) if t_ >= T_ger), None)
            _ref_txt = (f"; disjuntor de referência {_rf['modelo']}: {_dc[_tc]:.0f} A até {_tc:.0f} °C ({_rf['derating_fonte']}) – "
                        f"REQUISITO DE COMPRA: corrente nominal ≥ IB {I_B:.0f} A a {T_ger:.0f} °C na tabela de temperatura do catálogo"
                        ) if (_rf and _tc is not None and _dc[_tc] >= I_B) else ""
            it("Alimentador", f"{tag}: disjuntor geral a {T_ger:.0f} °C", f"{In_g:.0f} A × {_f(k_dj, 2)} = {In_g * k_dj:.0f} A ≥ IB {I_B:.0f} A",
               f"redução conservadora de {K_DJ_POR_K * 100:.0f} %/K acima de 40 °C (PREMISSA até a curva de temperatura do catálogo do "
               "disjuntor escolhido)" + _ref_txt, "catálogo do fabricante do disjuntor (IEC 60947-1 §6.1.1: 40 °C é o limite das condições normais)",
               In_g * k_dj >= I_B, None if In_g * k_dj >= I_B else "ATENÇÃO")
        it("Alimentador", f"{tag}: disjuntor do QGBT", f"ajustar Ir = {Ir_qgbt:.0f} A" + (f" (disjuntor {In_qgbt:.0f} A)" if In_qgbt else ""),
           ("Ir ≥ 1,25 × IB (critério Electric; a NBR 5410/IEC 60364-4-43 pedem IB ≤ In ≤ Iz); o cabo é protegido só contra curto (sem "
            "sobrecarga – IEC 60364-4-43 §433.3.1 b), PREMISSA até a B4); Ii conforme o item de contatos indiretos e acima da energização "
            "do filtro (pré-carga dos capacitores do DC)") if _sso else
           "Ir ≥ 1,25 × IB (critério Electric) e ≤ Iz do cabo; Ii conforme o item de contatos indiretos e acima da energização do filtro",
           "IEC 60947-2", (not In_qgbt) or In_qgbt >= 1.25 * I_B, None if In_qgbt else "ATENÇÃO")
        it("Alimentador", f"{tag}: Ik3 no barramento do gabinete", f"{Ik_g:.1f} kA máx. (κ {kp_g:.2f}, R/X {RX_g:.2f}); {Ik_g_min:.1f} kA mín.",
           f"máximo: c_max {c_max:g}, cabo a 20 °C (R IEC 60228) e X a {f1:g} Hz; mínimo: c_min {C_MIN_BT:g}, cabo a {T_COND_QUENTE:g} °C",
           "IEC 60909-0:2016 §4.3.1, tab. 1")
        c_alt = cabo_campo(I_B, max(In_g, Ir_qgbt), L, V, max(T_sala, 30), esp, f1, n_circ, Ik_ka=Ik, t_cc_s=t_feed, kp_cc=kp,
                           i2t_a2s=i2t_qgbt, suporte=suporte) if _sso else None
        out_g.append(dict(g, cabo=c, cabo_alt=c_alt, Ik_gab_ka=round(Ik_g, 1), Ik_min_ka=round(Ik_g_min, 1), Ik1_min_ka=round(Ik1_min, 1),
                          Ik1_max_ka=round(Ik1_max, 1), kappa_gab=round(kp_g, 3), R_X_gab=round(RX_g, 3), I_B=I_B, Ir_qgbt=Ir_qgbt,
                          sem_sobrecarga=_sso))
    # ------------------------------------------------------------ barramento do painel (v1.54.0, banca H11)
    I_req_b = max((x["I_B"] if x.get("sem_sobrecarga") else max(float(x["geral"]["In"]), float(x.get("Ir_qgbt") or 0)))
                  for x in out_g if x.get("cabo")) if any(x.get("cabo") for x in out_g) else float(pr["geral"]["In"])
    _b0 = dict(pr.get("barramento") or {})
    brr = escolher_barra(I_req_b, T_cam, esp, f1, barra_min=_b0.get("barra_painel") or _b0.get("barra"))
    pr.setdefault("barramento", {})
    pr["barramento"].setdefault("barra_painel", _b0.get("barra"))          # o que o painel tinha escolhido (tabela antiga)
    pr["barramento"]["barra"] = brr["texto"]                               # v1.54.0: o cálculo escolhe a barra (fonte única)
    pr["barramento"]["I_adm"] = brr["I_adm"]
    it("Barramento", "Barra de cobre – capacidade de corrente", f"Cu nua {brr['texto']} mm: {brr['I_din']} A × k2 {_f(brr['k2'], 2)} ÷ kh "
       f"{_f(brr['kh'], 2)} = {brr['I_adm']} A ≥ {brr['I_req']} A",
       f"DIN 43671 (barra nua, ar 35 °C, barra 65 °C) com k2 = √((θ barra − θ ar)/30): ar na câmara traseira {T_cam:.0f} °C (entrada "
       f"{T_sala:.0f} °C + {dT_m:.0f} K do módulo), barra admissível {T_BARRA_ADM:g} °C limitada pelos terminais ligados a ela (PREMISSA "
       "até os fabricantes do disjuntor e dos módulos); kh das harmônicas pela fórmula de placa (PREMISSA); a menor barra da tabela "
       "que passa, sem reduzir a barra do desenho" + (" (os módulos limitam a corrente: barra pela IB)" if any(x.get("sem_sobrecarga") for x in out_g) else " (pela In do geral)"),
       "DIN 43671; NBR IEC 61439-1 tab. 6", brr["ok"], None if brr["ok"] else "ATENÇÃO")
    # ------------------------------------------------------------ ramal do módulo (interno)
    c_man, c_rec = PA.cabo_modulo(ped, m)
    _sr = lambda s_: 2 * d_cabo_mm(s_)                                     # noqa: E731 – espaçados ≥ 1 diâmetro (eixos a 2 Ø)

    def _kh_r(s_):
        return fator_harmonicas(s_, esp, f1, s_mm=_sr(s_), classe=5)

    def iz_ramal(s_, T_ar, T_borne=T_BORNE_MODULO):
        """v1.54.0 (banca cabos): cabo flexível espaçado pela tab. H.1 da NBR IEC 61439-1 (condutor 70 °C) no ar T_ar; borne a 90 °C:
        conversão para condutor 90 °C (I ∝ √(Δθ/R)) – PREMISSA."""
        I30 = FI.H1[s_][3] / FI.H2[55]                                     # A a 30 °C, condutor 70 °C
        if T_borne > 70:
            I30 *= math.sqrt((T_borne - 30) / 40) * math.sqrt((1 + ALFA * 50) / (1 + ALFA * (T_borne - 20)))
        return I30 * math.sqrt(max(0.0, T_borne - T_ar) / (T_borne - 30)) / _kh_r(s_)
    _cand = [s_ for s_ in sorted(FI.H1) if s_ >= max(6, float(c_rec or 0)) and FI.H1[s_][3]]
    s70 = next((s_ for s_ in _cand if iz_ramal(s_, T_cam) >= 1.25 * In_mod), _cand[-1])
    s90 = next((s_ for s_ in _cand if iz_ramal(s_, T_cam, 90.0) >= 1.25 * In_mod), _cand[-1])
    # v1.54.0 (decisão do engenheiro 25/12/2026): com a seção no manual do fabricante, vale a do manual + uma bitola pela alta
    #   frequência (recomendação do próprio manual) – o cálculo pelo borne a 70 °C fica só sem dado do fabricante
    por_manual = bool(c_rec)
    s_mod = float(c_rec) if por_manual else s70
    kh_m = _kh_r(s_mod) if s_mod in FI.H1 else 1.0
    Iz_m = iz_ramal(s_mod, T_cam) if s_mod in FI.H1 else 0.0
    so_geral = not pr.get("por_modulo", True) or \
        (lambda d_: d_.get("codigo") or d_.get("valor"))((pn.get("decisoes") or {}).get("protecao") or {}) in ("vertical_geral", "geral_gab")
    _ok_m = Iz_m >= 1.25 * In_mod * 0.999
    if por_manual:
        it("Ramal do módulo", "Cabo barramento → módulo" if so_geral else "Cabo disjuntor → módulo",
           f"{s_mod:g} mm² Cu flexível HEPR 90 °C" + (f" (manual {c_man:g} mm² + uma bitola pela alta frequência)" if c_man and float(c_rec) != float(c_man)
                                                      else f" (manual {c_man or s_mod:g} mm²)"),
           f"seção do manual do fabricante para {In_mod:g} A, aumentada em uma bitola como o próprio manual recomenda (corrente de alta "
           "frequência); PE do ramal pela NBR 5410 tab. 58", "manual do fabricante; NBR 5410 tab. 58", True, None)
    else:
      it("Ramal do módulo", "Cabo barramento → módulo" if so_geral else "Cabo disjuntor → módulo",
       f"{s_mod:g} mm² Cu flexível HEPR 90 °C (manual {c_man or '–'} mm²" + (", + uma bitola pela alta frequência – recomendação do fabricante)"
                                                                             if c_rec and c_rec != c_man else ")"),
       f"Iz {Iz_m:.0f} A ≥ 1,25 × {In_mod:g} A: cabo espaçado, borne do módulo a {T_BORNE_MODULO:g} °C (PREMISSA até o fabricante), ar da "
       f"câmara traseira {T_cam:.0f} °C, ÷ kh {kh_m:.2f}"
       + (f"; com borne de 90 °C confirmado pelo fabricante bastaria {s90:g} mm²" if s90 < s_mod else "")
       + (f"; confirmar que o borne do módulo aceita {s_mod:g} mm²" if c_man and s_mod > float(c_man) else ""),
       "NBR IEC 61439-1 Anexo H (fiacao_iec61439); IEC 60364-5-52; manual do fabricante", _ok_m,
       "ATENÇÃO" if _ok_m and (s90 < s_mod or (c_man and s_mod > float(c_man))) else None)
    if not so_geral:                                  # v1.54.0 (banca): o curto do ramal com geral único fica só no item do geral
        kp_r = min(x.get("kappa_gab") or kp for x in out_g)
        s_cc_m = math.sqrt(i2t_curto(max(x["Ik_gab_ka"] for x in out_g), T_CURTO_S, kp_r, f1)) / K_CU_XLPE
        it("Ramal do módulo", "Curto no cabo do módulo", f"S ≥ {s_cc_m:.0f} mm²", f"{s_mod:g} mm² instalado; disjuntor do módulo limitador "
           f"{T_CURTO_S * 1000:.0f} ms, I²t = Ik²·(m+n)·t (PREMISSA até a curva I²t do catálogo)", "IEC 60364-4-43 §434.5.2; IEC 60909-0 §4.8",
           s_mod >= s_cc_m, None if s_mod >= s_cc_m else "ATENÇÃO")
    kp_loc = max(x.get("kappa_gab") or kp for x in out_g)
    Ik_min_p = min(x.get("Ik_min_ka") or x["Ik_gab_ka"] for x in out_g)
    Ik1_min_p = min(x.get("Ik1_min_ka") or x["Ik_gab_ka"] for x in out_g)
    Ik1_max_p = max(x.get("Ik1_max_ka") or x["Ik_gab_ka"] for x in out_g)
    # Ik1 mínimo nos bornes do módulo (ramal ≤ 3 m, classe 5, PE pela tab. 54.2)
    pe_r = _pe_ramal(s_mod)
    _g0 = next((x for x in out_g if x.get("cabo")), None)
    if _g0:
        _c0 = _g0["cabo"]
        Z_mod = complex(R_s + _c0["Rq_ohm"] + rdc_ohm_m(float(_c0["pe"]), T_COND_QUENTE) * L / int(_c0.get("n_pe") or 1)
                        + (rdc_ohm_m(s_mod, T_COND_QUENTE, 5) + rdc_ohm_m(pe_r, T_COND_QUENTE, 5)) * L_RAMAL_M,
                        X_s + x_laco_pe_ohm_m(_c0["secao"], float(_c0["pe"]), f1) * L + x_laco_pe_ohm_m(s_mod, pe_r, f1, 5) * L_RAMAL_M)
        Ik1_min_mod = C_MIN_BT * V / RAIZ3 / abs(Z_mod) / 1000
    else:
        Ik1_min_mod = Ik1_min_p
    sc = curto_geral_unico(ped, pn, out_g, kp_loc, In_mod, s_mod, it, Ik_min_ka=Ik_min_p, Ik1_max_ka=Ik1_max_p, pe_ramal=pe_r,
                           Ik1_min_mod_ka=Ik1_min_mod, Ik1_min_fim_ka=Ik1_min_p, t_feed_s=t_feed, t_informado=bool(t_inf)) if so_geral else None
    if sc and sc.get("pe_ramal"):                    # v1.56.1: PE escolhido pelo adiabático vale para esquema, listas e executivo
        pe_r = sc["pe_ramal"]                        # (Ik1 mín. do módulo ficou com o PE menor – conservador)
    # ------------------------------------------------------------ contatos indiretos TN (v1.54.0, banca cabos/curto)
    ii_arc = (sc or {}).get("I_arc_min_ka")
    ii_qf = min(Ik1_min_p, ii_arc or Ik1_min_p) / TOL_II
    curto.update(Ik_min_painel_ka=round(Ik_min_p, 1), Ik1_min_fim_ka=round(Ik1_min_p, 1), Ik1_max_painel_ka=round(Ik1_max_p, 1),
                 Ik1_min_modulo_ka=round(Ik1_min_mod, 1), Ii_qgbt_max_ka=round(ii_qf, 1), t_qgbt_ms=round(t_feed * 1000),
                 kappa_painel=round(kp_loc, 3))
    if any(x.get("cabo") for x in out_g):
        _c0 = next(x for x in out_g if x.get("cabo"))["cabo"]
        it("Proteção", "Contatos indiretos (TN): seccionamento automático do alimentador",
           f"Ik1 mín. fase-PE no fim do alimentador {Ik1_min_p:.1f} kA → Ii do disjuntor do QGBT ≤ {ii_qf:.1f} kA",
           f"c_min {C_MIN_BT:g}, laço fase ({_c0['paralelos']} × {_c0['secao']} mm²) + PE {_c0['pe']:g} mm² a {T_COND_QUENTE:g} °C, "
           f"{L:g} m, Z0 = Z1 do trafo Dyn (PREMISSA), X do laço com PE encostado ao trifólio (PREMISSA); Ii ≤ menor entre Ik1 mín. e a "
           f"corrente de arco reduzida mínima ({ii_arc:.1f} kA), ÷ 1,2 (tolerância do disparo): a falta cai no instantâneo, "
           f"seccionamento < 0,1 s (Zs·Ia ≤ U0)" if ii_arc else
           f"c_min {C_MIN_BT:g}, laço fase + PE a {T_COND_QUENTE:g} °C, Z0 = Z1 do trafo (PREMISSA); Ii ≤ Ik1 mín. ÷ 1,2",
           "NBR 5410 §5.1.2.2.4; IEC 60909-0 tab. 1; IEC 60947-2 §8.3.3.1.2",
           st="ATENÇÃO" if not t_inf else "OK")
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
    if sc:                                          # v1.49.7 (auditoria B2) / v1.54.0 (banca H9): §10.11 – cálculo não basta acima de 10 kA
        for x in itens:
            if x["grandeza"] == "Barramento: Icw 1 s / Ipk":
                _okv = sc["ip_adm_ka"] >= sc["ip_ka"] and sc["icw_1s_ka"] * 1.0 >= sc["Ik_ka"] * (sc["t_geral_ms"] / 1000) ** 0.5
                _corte = float(getattr(ped, "corte_geral_ka", 0) or 0)       # crista de corte do geral (catálogo), se informada
                _isento = sc["Ik_ka"] <= ICC_ISENCAO_KA or (0 < _corte <= CORTE_ISENCAO_KA)
                x["valor"] = (f"cálculo IEC 60865-1: crista admissível {_f(sc['ip_adm_ka'], 0)} kA ≥ presumida {_f(sc['ip_ka'], 0)} kA; "
                              f"térmico {_f(sc['icw_1s_ka'], 0)} kA 1 s" + ("" if _isento else " – verificação de projeto PENDENTE"))
                x["criterio"] = ((f"Icc {_f(sc['Ik_ka'], 1)} kA ≤ 10 kA ou corte ≤ 17 kA: isenção do §10.11.2" if _isento else
                                  f"Icc {_f(sc['Ik_ka'], 1)} kA > 10 kA e crista de corte do geral > 17 kA (ou não declarada): nenhuma isenção do "
                                  "§10.11.2 – a montadora tem de usar sistema de barras e suportes com ensaio de curto declarado (Ipk/Icw do "
                                  "fabricante do sistema para a barra, o vão e o afastamento usados) e preencher a lista de verificação da "
                                  "tab. 13 (§10.11.3), ou ensaiar (§10.11.5); o cálculo IEC 60865-1 é memória de dimensionamento")
                                 + f"; eliminação pelo geral em {sc['t_geral_ms']} ms")
                x["norma"] = "NBR IEC 61439-1 §10.11.2, §10.11.3 (tab. 13), §10.11.5; IEC 60865-1"
                x["status"] = "OK" if (_okv and sc["din_ok"] and _isento) else "ATENÇÃO"
                sc["verif_10_11"] = "isento" if _isento else "pendente"
    st_ = [x["status"] for x in itens]
    if sc:
        curto["geral_unico"] = sc
    return dict(itens=itens, gabinetes=out_g, curto=curto, tc=dict(secao=s_tc, L=Ltc, va=round(va, 1), va_n=va_n, n_laco=n_laco),
                ramal=dict(secao=s_mod, kh=round(kh_m, 2), Iz=round(Iz_m), secao_borne90=s90, T_ar=round(T_cam, 1), pe=pe_r,
                           T_borne=T_BORNE_MODULO),
                barra=dict(larg=brr["larg"], esp=brr["esp"], n=brr["n"], texto=brr["texto"], I_adm=brr["I_adm"], I_din=brr["I_din"],
                           k2=brr["k2"], kh=brr["kh"], I_req=brr["I_req"], T_ar=brr["T_ar"], T_barra=brr["T_barra"], ok=brr["ok"],
                           dT_modulo=round(dT_m, 1)),
                comando=comando, espectro=esp,
                status="REPROVADO" if "REPROVADO" in st_ else "ATENÇÃO" if "ATENÇÃO" in st_ else "OK")


def _barra_mm(txt):
    """'60 × 10' → (n barras, largura, espessura); '2 × 100 × 10' → (2, 100, 10)."""
    v = [float(x) for x in str(txt).replace("x", "×").split("×")]
    return (int(v[0]), v[1], v[2]) if len(v) == 3 else (1, v[0], v[1])


def k12_retangular(a, b, d, n=16):
    """v1.54.0 (banca H12): fator k12 da IEC 60865-1 (Fig. 1) para condutores retangulares – força entre duas barras de seção b × d
    (d na direção da força, a = distância entre eixos), obtida por integração numérica da força entre filamentos, ÷ força entre os eixos.
    am = a/k12."""
    xs = [(-d / 2 + d * (i + 0.5) / n) for i in range(n)]
    ys = [(-b / 2 + b * (j + 0.5) / n) for j in range(n)]
    F = 0.0
    for x1 in xs:
        for x2 in xs:
            dx = a + x2 - x1
            for y1 in ys:
                for y2 in ys:
                    dy = y2 - y1
                    F += dx / (dx * dx + dy * dy)
    return F / n ** 4 * a


def curto_geral_unico(ped, pn, gabs, kp, In_mod, s_mod, it, Ik_min_ka=None, Ik1_max_ka=None, pe_ramal=None, Ik1_min_mod_ka=None,
                      Ik1_min_fim_ka=None, t_feed_s=None, t_informado=False):
    """v1.49.6 – painel protegido por UM disjuntor geral (sem disjuntor por módulo): tudo o que fica a jusante dele – barramento,
    ramais dos módulos – tem de suportar o curto até o geral abrir, e a energia incidente sai do tempo do geral.
    v1.54.0 (banca H6–H12): kp = κ LOCAL do painel; I²t com o fator m; PE do ramal; IEC 60865-1 completa (am = a/k12, fc, VF, apoios,
    ligação H1); arco VCB/VCBB/HCB com Ibf máx. e mín.; lado de linha com o MESMO tempo do disjuntor do QGBT.
    Normas: NBR IEC 61439-1 §10.11; IEC 60865-1; IEC 60909-0 §4.8; IEC 60364-4-43 §433.3 / §434; IEEE 1584-2018."""
    from . import arco as AR
    pr = pn["protecao"]
    f1 = float(ped.freq_hz or 60)
    tipo = str(pr["geral"].get("tipo") or "MCCB")
    t_g = max(CICLOS_GERAL.get(tipo, 3.0) / f1, T_CURTO_MONTANTE_S)   # v1.53.2 (REQ-ATV-037): default 50 ms
    Ik = max(g.get("Ik_gab_ka") or 0 for g in gabs) or 1.0
    ip = kp * math.sqrt(2) * Ik
    m_g = fator_m(kp, t_g, f1)
    i2t_cat = float(getattr(ped, "i2t_geral_a2s", 0) or 0)             # v1.54.0 (banca H6): I²t de catálogo do geral, se informado
    G = "Curto – disjuntor geral único"
    it(G, "Proteção dos ramais dos módulos", f"um disjuntor geral {pr['geral']['In']} A {tipo} por alimentador do painel, sem disjuntor por módulo",
       "sobrecarga: o módulo limita a própria corrente (limite de corrente da IHM) – ramal não sobrecarregável; curto: protegido pelo "
       "geral a montante, ramal curto (≤ 3 m), sem risco de curto na instalação (cabo isolado, fixado, longe de material combustível)",
       "IEC 60364-4-43 §433.3.1 b) e §434.2.1 (NBR 5410 equivalente); NBR IEC 61439-1 §8.6.4", st="OK")
    _ref = disjuntor_referencia(pr["geral"]["In"], pr["geral"].get("Icu_ka") or 0)     # v1.55.0: prova de mercado (catálogo)
    _t_ref = (f"; disjuntor de referência {_ref['modelo']}: instantâneo com tempo máximo de interrupção {_ref['t_inst_max_ms']:g} ms "
              f"({_ref['t_inst_fonte']})") if (_ref and _ref.get("t_inst_max_ms")) else ""
    it(G, "Tempo de eliminação pelo geral", f"{t_g * 1000:.0f} ms (PREMISSA default 50 ms no instantâneo – típico {tipo} {CICLOS_GERAL.get(tipo, 3.0):g} ciclos"
       + _t_ref + ")",
       "vale se a corrente de falta passar do ajuste Ii (ver energia incidente); confirmar com a curva do disjuntor escolhido",
       "IEEE 1584-2018 (tempos típicos de abertura de disjuntores BT)" + ("; catálogo do disjuntor de referência" if _t_ref else ""), st="OK")
    # ---- ramal do módulo: I²t até o geral abrir (sem limitação de corrente – pior caso), com o fator m
    i2t_r = i2t_curto(Ik, t_g, kp, f1, i2t_cat)
    s_cc = math.sqrt(i2t_r) / K_CU_XLPE
    i2t_adm = (K_CU_XLPE * s_mod) ** 2                    # A²s que o ramal instalado suporta
    s_sug = next((x for x in SECOES if x >= s_cc), SECOES[-1])
    ok_r = s_mod >= s_cc
    i2t_ref = None if (ok_r or i2t_cat) else i2t_referencia(_ref, Ik)      # v1.55.0: curva de energia limitada do catálogo de referência
    ok_ref = bool(i2t_ref) and i2t_ref <= i2t_adm
    _i2t_txt = (f"I²t de catálogo do geral {i2t_r / 1e6:.1f} MA²s" if i2t_cat else
                f"I²t = Ik² × (m + n) × t = {Ik:.1f}² kA² × ({m_g:.2f} + 1) × {t_g * 1000:.0f} ms = {i2t_r / 1e6:.1f} MA²s (κ do painel {kp:.2f})")
    it(G, "Ramal barramento → módulo: curto (adiabático)", f"S ≥ {s_cc:.0f} mm² sem limitação (instalado {s_mod:g} mm², suporta "
       f"I²t {i2t_adm / 1e6:.2f} MA²s)",
       _i2t_txt + f", k {K_CU_XLPE}" + ("" if ok_r else
       (f" – ATENDE com o I²t deixado passar pelo geral: disjuntor de referência {_ref['modelo']} ≈ {i2t_ref / 1e6:.0f} MA²s em {Ik:.1f} kA "
        f"({_ref['i2t_fonte']}) ≤ {i2t_adm / 1e6:.2f} MA²s; REQUISITO DE COMPRA do geral: I²t deixado passar ≤ {i2t_adm / 1e6:.0f} MA²s "
        f"em {Ik:.1f} kA (curva de energia limitada do catálogo)") if ok_ref else
       f" – ATENDE se o geral for LIMITADOR com I²t deixado passar ≤ {i2t_adm / 1e6:.2f} MA²s em {Ik:.1f} kA (curva do fabricante "
       f"do disjuntor); senão: ramal de {s_sug} mm² (se o borne do módulo aceitar) ou a 2ª opção (disjuntor por módulo)"),
       "IEC 60364-4-43 §434.5.2 (NBR 5410 equivalente); IEC 60909-0 §4.8", ok_r or ok_ref, None if (ok_r or ok_ref) else "ATENÇÃO")
    # ---- PE do ramal (v1.54.0, banca curto 2.6): falta fase-PE nos bornes do módulo
    s_pe_min, ok_pe = 0.0, True
    if pe_ramal:
        Ik1 = float(Ik1_max_ka or Ik)
        kp1 = kp
        i2t_pe = i2t_curto(Ik1, t_g, kp1, f1, i2t_cat)
        s_pe_min = math.sqrt(i2t_pe) / K_PE_ISOLADO
        s_pe_sug = next((x for x in SERIE_PE if x >= s_pe_min), SERIE_PE[-1])
        pe_tab = float(pe_ramal)                     # v1.56.1 (Guilherme, Fraport: "PE 50 mm2"): o PE do ramal é o MAIOR entre a
        pe_ramal = max(pe_tab, s_pe_sug)             # tab. 54.2 e o adiabático (§543.1.2) – sem depender de geral limitador
        ok_pe = float(pe_ramal) >= s_pe_min
        it(G, "Ramal barramento → módulo: PE (adiabático)", f"PE {pe_ramal:g} mm² ≥ {s_pe_min:.0f} mm²"
           + (f" (a tab. 54.2 daria {pe_tab:g} mm²; vale o adiabático)" if pe_ramal > pe_tab else ""),
           f"Ik1 máx. fase-PE no barramento {Ik1:.1f} kA (c_max, cabo a 20 °C, Z0 = Z1 do trafo – PREMISSA) durante {t_g * 1000:.0f} ms, "
           f"I²t = Ik1²·(m+n)·t = {i2t_pe / 1e6:.1f} MA²s, k {K_PE_ISOLADO} (PE isolado separado)"
           + ("" if ok_pe else f" – PE de {s_pe_sug:g} mm² ou geral LIMITADOR com I²t deixado passar ≤ {(K_PE_ISOLADO * float(pe_ramal)) ** 2 / 1e6:.1f} "
                               f"MA²s em {Ik1:.1f} kA (curva do fabricante do disjuntor)"),
           "IEC 60364-5-54 §543.1.2; IEC 60909-0 §4.8", ok_pe, None if ok_pe else "ATENÇÃO")
    # ---- barramento: esforço térmico (com o fator m)
    nb, b, e = _barra_mm(pr["barramento"]["barra"])
    S = nb * b * e
    s_min = math.sqrt(i2t_r) / K_CU_NU
    icw_1s = S * K_CU_NU / 1000
    it(G, "Barramento: esforço térmico", f"{pr['barramento']['barra']} mm = {S:.0f} mm² ≥ {s_min:.0f} mm²",
       f"{_i2t_txt}; k {K_CU_NU:.0f} Cu nu 90 → 200 °C; a barra sozinha aguenta {icw_1s:.0f} kA 1 s",
       "IEC 60865-1 §6; IEC 60909-0 §4.8", S >= s_min)
    # ---- barramento: esforço eletrodinâmico pela IEC 60865-1 completa (v1.54.0, banca H12)
    nf = 4 if ped.fios == "3P4W" else 3
    a = PASSO_FASES_MM[nf] / 1000                         # afastamento que CABE na faixa lateral do gabinete (desenho)
    d_f = (nb * e + (nb - 1) * e) / 1000                  # espessura do pacote na direção da força (vão entre barras = espessura – PREMISSA)
    k12 = k12_retangular(a, b / 1000, d_f)
    am = a / k12
    Z = nb * (b - D_FURO_MM) * e ** 2 / 6 * 1e-9          # m³ – seção LÍQUIDA (furo do pino M8), faces largas voltadas
    J = nb * (b / 1000) * (e / 1000) ** 3 / 12
    mpl = RHO_CU * nb * (b / 1000) * (e / 1000)
    sig_el = RP02_CU * 1e6                                 # regime ELÁSTICO (banca: folga de 10 mm contra 8 mm não admite flecha residual)
    sig_lim = Q_RET * RP02_CU * 1e6                        # limite da norma q·Rp0,2

    def _fc(l_):
        fc0 = GAMMA_VIGA / l_ ** 2 * math.sqrt(E_CU * J / mpl)
        return fc0 / math.sqrt(1 + M_DERIV_KG / (mpl * l_))      # Rayleigh com a massa concentrada por vão (PREMISSA)

    def _vf(l_):
        return 1.0 if _fc(l_) / f1 >= 10 else 2.7                # fig. 4 (fc/f ≥ 10 → VF ≈ 1); senão o máximo da tab. 2

    def _din(l_):
        k_ = 2e-7 * math.sqrt(3) / 2 * l_ / am              # F = k_f · ip²
        F_ = k_ * (ip * 1000) ** 2
        s_ = 1.0 * BETA_VIGA * F_ * l_ / (8 * Z)            # Vσ·Vr = 1 (sem religamento)
        ipa_ = math.sqrt(sig_el * 8 * Z / (BETA_VIGA * l_) / k_) / 1000
        return F_, s_, ipa_
    # vão: o MAIOR que fica em regime elástico com margem (σ ≤ 90 % de Rp0,2)
    l = next((v / 1000 for v in VAOS_ISOL_MM if _din(v / 1000)[1] <= MARGEM_SIGMA * sig_el), VAOS_ISOL_MM[-1] / 1000)
    F, sig, ip_adm = _din(l)
    fc, VF = _fc(l), _vf(l)
    ok_din = sig <= sig_el
    pr["barramento"]["vao_mm"] = round(l * 1000)          # usado no desenho 3D e na lista de material
    pr["barramento"]["passo_mm"] = round(a * 1000)
    _livre = a * 1000 - e - FERRAGEM_DERIV_MM           # v1.53.2 (REQ-PNL-035): derivação aparafusada cabe entre as fases?
    it(G, "Barramento: derivação aparafusada entre as fases", f"{_livre:.0f} mm de ar da ferragem à outra fase (mínimo {DIST_ISOL_MM:g} mm)",
       f"fases a {a * 1000:.0f} mm − barra {e:g} mm − ferragem {FERRAGEM_DERIV_MM:g} mm (ponta do pino M8 × 25 prensado de cabeça "
       f"embutida; terminal + arruela cônica DIN 6796 + porca sextavada M8 ≈ 13 mm); as 2 derivações que dividem o mesmo vão ficam desniveladas 35 mm – nunca frente a frente; palma do terminal "
       "≤ 4 mm PREMISSA (conferir o terminal comprado); só vale com a barra em regime elástico (sem flecha residual)",
       "NBR IEC 61439-1 §8.3.2 e tab. 1 (Uimp 8 kV)", _livre >= DIST_ISOL_MM)
    it(G, "Barramento: esforço eletrodinâmico", f"σ {sig / 1e6:.0f} N/mm² ≤ Rp0,2 {RP02_CU:g} N/mm² (regime elástico; limite da norma "
       f"{sig_lim / 1e6:.0f}); crista admissível ip {ip_adm:.0f} kA",
       f"ip {ip:.0f} kA com o κ do painel {kp:.2f}; am = a/k12 = {a * 1000:.0f}/{k12:.3f} = {am * 1000:.1f} mm (barra retangular); "
       f"seção líquida com o furo de {D_FURO_MM:g} mm; isoladores a cada {l * 1000:.0f} mm (maior vão em regime elástico com σ ≤ "
       f"{MARGEM_SIGMA * 100:.0f} % de Rp0,2); barra {pr['barramento']['barra']} mm Cu-ETP R240 (meio-duro, Rp0,2 ≥ {RP02_CU:g} N/mm² – "
       "certificado do fornecedor)" + ("" if ok_din else f" – REQUER geral LIMITADOR com crista deixada passar ≤ {ip_adm:.0f} kA"),
       "IEC 60865-1 §5.2–5.4 (β 0,73, Vσ·Vr 1, q 1,5)", ok_din, None if ok_din else "ATENÇÃO")
    it(G, "Barramento: frequência própria e fator dinâmico", f"fc {fc:.0f} Hz (fc/f {fc / f1:.1f}) → VF·Vr {VF:g}",
       f"fc = {GAMMA_VIGA:g}/l²·√(E·J/m'), E {E_CU / 1e9:.0f} GPa (PREMISSA), massa concentrada de {M_DERIV_KG:g} kg por vão (derivação "
       "– PREMISSA, estimativa de Rayleigh); fc/f ≥ 10: VF ≈ 1 (fig. 4 da IEC 60865-1); abaixo disso adota-se o máximo da tab. 2 (2,7)",
       "IEC 60865-1 §5.4.3, tab. 3, fig. 4", st="OK" if VF <= 1.0 else "ATENÇÃO")
    F_ap = VF * ALFA_APOIO * F
    it(G, "Suportes isolantes do barramento", f"força no apoio Fd = VF·α·Fm = {VF:g} × {ALFA_APOIO:g} × {F / 1000:.1f} = {F_ap / 1000:.1f} kN",
       f"suporte tripolar com Ipk de catálogo/ensaio ≥ {ip:.0f} kA para o afastamento de {a * 1000:.0f} mm e o vão de {l * 1000:.0f} mm "
       "(o valor de flexão de um isolador avulso não basta)", "IEC 60865-1 §5.4.4, tab. 3; NBR IEC 61439-1 §10.11.3 (tab. 13)",
       st="ATENÇÃO")
    # ---- ligação H1: barra entre o borne do geral e o 1º suporte
    Fpl = 2e-7 * math.sqrt(3) / 2 * (ip * 1000) ** 2 / am            # N/m
    s_h1 = BETA_VIGA * Fpl * (VAO_H1_MM / 1000) ** 2 / (8 * Z)
    F_borne = VF * Fpl * (APOIO_H1_MM / 1000) / 2
    it(G, "Barramento: ligação ao borne do disjuntor geral (H1)", f"sem apoio ({VAO_H1_MM:.0f} mm livres): σ {s_h1 / 1e6:.0f} N/mm²; com "
       f"apoio a ≤ {APOIO_H1_MM:.0f} mm do borne: força no borne ≈ {F_borne / 1000:.1f} kN",
       f"o borne do disjuntor não é apoio do barramento: suporte isolante a ≤ {APOIO_H1_MM:.0f} mm acima do borne; força admissível "
       "no terminal a confirmar com o fabricante do disjuntor (PREMISSA)", "IEC 60865-1 §5.4", s_h1 <= sig_el,
       "ATENÇÃO")
    # ---- energia incidente (IEEE 1584-2018): VCB, VCBB e HCB; Ibf máx. e mín.; lado de linha com o tempo do disjuntor do QGBT
    dim = pn.get("dim_mm") or {}
    larg = max((c.get("largura") or 800 for c in pn.get("colunas") or []), default=800)
    geo = dict(altura_mm=float(dim.get("altura") or 2200), largura_mm=float(larg), profundidade_mm=float(dim.get("profundidade") or 800))
    V = float(ped.tensao_v) / 1000
    Ibf = min(max(Ik, 0.5), 106.0)
    Ibf_min = min(max(float(Ik_min_ka or Ik), 0.5), Ibf)
    t_m = float(t_feed_s or T_CURTO_MONTANTE_S) * 1000                 # v1.54.0 (banca H7): o MESMO tempo do cabo e do PE
    linha = AR.calcular(V, Ibf, t_m, Ibf_min_kA=Ibf_min, **geo)
    carga = AR.calcular(V, Ibf, t_g * 1000, Ibf_min_kA=Ibf_min, **geo)
    i_red = min(linha["I_arc_min_kA"], carga["I_arc_min_kA"])
    ii_max = min(i_red, float(Ik1_min_mod_ka or i_red)) / TOL_II
    st_l = "OK" if linha["E"] <= 1.2 else ("ATENÇÃO" if linha["E"] <= AR.LIMITE_LADO_LINHA_CAL else "REPROVADO")
    st_c = "OK" if carga["E"] <= 1.2 else ("ATENÇÃO" if carga["E"] <= 8 else "REPROVADO")
    it(G, "Energia incidente – lado de linha do geral", f"{linha['E']:.1f} cal/cm² a 455 mm ({linha['EC']}), fronteira {linha['AFB_mm'] / 1000:.2f} m",
       f"eliminada pelo disjuntor do QGBT no instantâneo ({t_m:.0f} ms – o mesmo tempo do cabo e do PE"
       + ("" if t_informado else "; exige Ii ≤ o calculado e curto retardado desligado") + "); pior configuração entre VCB "
       f"{linha['por_config']['VCB']['E']:.1f}, VCBB {linha['por_config']['VCBB']['E']:.1f} e HCB {linha['por_config']['HCB']['E']:.1f} cal/cm², "
       f"com Ibf {Ibf:.1f} e {Ibf_min:.1f} kA; terminais de entrada com tampa + IPXXB e intervenção só com o alimentador desligado e "
       "bloqueado a montante", "IEEE 1584-2018; NR-10 10.5", st=st_l)
    it(G, "Energia incidente – barramento e módulos (lado de carga)", f"{carga['E']:.2f} cal/cm² a 455 mm ({carga['EC']}), fronteira "
       f"{carga['AFB_mm'] / 1000:.2f} m ({AR.categoria(carga['E'])})",
       f"eliminada pelo geral em {t_g * 1000:.0f} ms; pior configuração entre VCB, VCBB e HCB, Ibf {Ibf:.1f} e {Ibf_min:.1f} kA",
       "IEEE 1584-2018", st=st_c)
    it(G, "Ajuste do instantâneo do geral (Ii)", f"Ii ≤ {ii_max:.1f} kA",
       f"menor entre a corrente de arco reduzida mínima {i_red:.1f} kA (Ibf mín. {Ibf_min:.1f} kA, pior configuração) e o Ik1 mín. "
       f"fase-PE nos bornes do módulo {float(Ik1_min_mod_ka or 0):.1f} kA, ÷ 1,2 (tolerância ± 20 % do disparo): a falta tem de cair no "
       "instantâneo, senão o tempo vira o do disparo temporizado e a energia sobe", "IEEE 1584-2018 §4.10; IEC 60947-2 §8.3.3.1.2",
       st="OK" if ii_max >= 10 * float(pr["geral"]["In"]) / 1000 else "ATENÇÃO")
    return dict(t_geral_ms=round(t_g * 1000), Ik_ka=round(Ik, 1), ip_ka=round(ip, 1), ip_adm_ka=round(ip_adm, 1), sigma_mpa=round(sig / 1e6),
                vao_mm=round(l * 1000), passo_mm=round(a * 1000), sigma_lim_mpa=round(sig_el / 1e6), sigma_lim_norma_mpa=round(sig_lim / 1e6),
                din_ok=ok_din, limitador=not ok_din, kappa_local=round(kp, 3), m_geral=round(m_g, 3), k12=round(k12, 3),
                am_mm=round(am * 1000, 1), fc_hz=round(fc), VF=VF, icw_1s_ka=round(icw_1s, 1),
                F_apoio_kn=round(F_ap / 1000, 1), F_borne_H1_kn=round(F_borne / 1000, 2), sigma_H1_livre_mpa=round(s_h1 / 1e6),
                apoio_H1_mm=APOIO_H1_MM, s_ramal_min=round(s_cc), s_barra_min=round(s_min), s_pe_ramal_min=round(s_pe_min, 1),
                pe_ramal=pe_ramal, pe_ramal_ok=ok_pe, E_linha=round(linha["E"], 2), E_carga=round(carga["E"], 2),
                EC_linha=linha["EC"], EC_carga=carga["EC"], AFB_linha_mm=round(linha["AFB_mm"]), AFB_carga_mm=round(carga["AFB_mm"]),
                Ibf_min_ka=round(Ibf_min, 1), I_arc_min_ka=round(i_red, 1), Ii_max_ka=round(ii_max, 1), t_montante_ms=t_m,
                i2t_ramal_adm=round(i2t_adm), i2t_ramal_a2s=round(i2t_r), ramal_ok=ok_r or ok_ref,
                i2t_geral_max_a2s=(round(i2t_adm) if ok_ref else None), i2t_ref_a2s=(round(i2t_ref) if i2t_ref else None),
                ref_geral=(_ref or {}).get("modelo"), ref_reversa=bool((_ref or {}).get("alimentacao_reversa")),
                ref_reversa_fonte=(_ref or {}).get("reversa_fonte"), barra=pr["barramento"]["barra"])
