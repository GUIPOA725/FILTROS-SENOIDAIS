"""Bancos de capacitores DESSINTONIZADOS e filtros SINTONIZADOS – método padrão Electric (v1.14.0).

O PADRÃO vem das planilhas de engenharia da Electric ("ESTAGIO xxkVAr yyyV FD8,16%.xlsx", "Ajuste Indutor Trifásico para
Banco de capacitor Dessintonizado…", "mem calculo…", "Ajuste Indutor Monofásico para Filtro de Harmônica…") e das
especificações enviadas à Cootrans/IFG (2013–2023):

  Entradas por estágio: tensão da rede V, CAPACITOR associado (n × kvar unitário na tensão nominal V_cap), ordem de sintonia Nr
  (dessintonizado 3,5 = FD 8,16 % [padrão]; 3,78 = 7 %; 2,67 = 14 %; 2,5 = 16 % · sintonizado ≈ 0,94·h, ex. 4,7 na 5ª),
  fator de qualidade FQ (60 dessintonizado, 100 sintonizado) e fator de corrente de projeto k (1,3 dessintonizado; ≈1,8 sintonizado).
  X_C = V_cap²/Q_cap ;  X_L = X_C/Nr² ;  FD = 1/Nr² ;  L = X_L/ω
  I60 (rede, por fase) = (V/(X_C − X_L))/√3 ;  Q efetivo = √3·V·I60 ;  I_cap(V_cap) = Q_cap/(√3·V_cap)
  V_cap em operação = Nr²/(Nr²−1)·V  (+10 % de sobretensão) ;  R = X_L/FQ ;  perda fundamental = 3·I60²·R
  I de PROJETO do reator = k·I60  (dessintonizado k = 1,3 – DHTi ≈ 83 % no indutor)
  Ensaio/ajuste do reator: trifásico 60 Hz – corrente de AJUSTE = I60 com V por fase = I60·X_L (e a corrente de projeto)
  Sintonizado (planilha do indutor monofásico): I1 com V+10 %; I5 = 1,1·I1; I7 = 0,55·I1; I11 = 0,44·I1 → I_RMS ≈ 1,65·I1;
  V_h = h·X_L·I_h.

A plataforma acrescenta (física, conferência): espectro pela distorção de tensão da rede e pela corrente da carga, varredura de
impedância com a rede (transformador + Scc), THD antes/depois, limites do capacitor (IEEE 18: V pico 120 %, V rms 110 %,
I rms 135 %, kvar 135 %), faixa de sintonia com as tolerâncias. A corrente de projeto do reator é a MAIOR entre o padrão
Electric (k·I60) e a calculada pela física. O REATOR é projetado pelo mesmo motor do filtro senoidal (FEM, 3D, térmico,
desenhos, CAD).
"""
import math
from dataclasses import dataclass, field

from .trafos import TrafosParalelo
from typing import Dict, List, Optional

import numpy as np

# distorção de tensão de PROJETO (dessintonizado, nos terminais) – guias de fabricantes; IEC 61000-2-4 classe 2
HARM_PADRAO = {3: 0.5, 5: 6.0, 7: 5.0, 11: 3.5, 13: 3.0}
# sintonizado: fundo da rede a montante (Thévenin atrás da reatância de curto-circuito, SEM o filtro)
HARM_PADRAO_SINT = {5: 2.0, 7: 1.5, 11: 1.0, 13: 0.8}
NR_DESSINT = {3.5: "FD 8,16 % (Nr 3,5 – 210 Hz) – padrão Electric", 3.78: "FD 7 % (Nr 3,78 – 227 Hz)",
              2.67: "FD 14 % (Nr 2,67 – 160 Hz) – rede com 3ª harmônica", 2.5: "FD 16 % (Nr 2,5 – 150 Hz)"}
V_CAP_PADRAO = (380, 440, 480, 525, 600, 690, 800)   # 550 V (série F) só por escolha manual
# kvar unitários usuais por tensão do capacitor (Phicap/série F usados pela Electric/IFG)
UNID_KVAR = {380: (25, 27.5, 12.5, 15, 20, 30, 10), 440: (10, 12.5, 15, 20, 25), 480: (18, 20, 25, 12.5, 15, 10),
             525: (20, 25, 15, 12.5), 550: (50, 25), 600: (20, 25, 12.5), 690: (40, 20, 30), 800: (50, 25, 40)}
K_CORRENTE_DESSINT = 1.30          # planilha ESTAGIO: "Corrente Indutor = I60 × 1,3"
K_CORRENTE_SINT = 1.80             # planilha do indutor monofásico: 1,1·I60·√(1+1,1²+0,55²+0,44²) = 1,81·I60 (140 A / 77,5 A)
K_HIST_SINT = "histórico Electric: 1,615 (DHTi 50 %), 2,0 (DHTi 150 %), 2,5 (52 kvar/400 V)"
FQ_DESSINT, FQ_SINT = 60.0, 100.0
LARGURA_REATOR_MAX_MM = 315.0      # (800 − 80 placa − 3 × 30 folgas) / 2 – reator real Cootrans 796 µH/95 A (Panatlântica 2024) cabe
P_W_POR_KVAR = 10.0                # teto de perdas do reator (W/kvar efetivo). v1.37.0 (engenheiro, 16/12/2026): era 6 W/kvar
                                   # (catálogo TDK, cobre) e dimensionava o reator sozinho (elevação 32 K para meta 80 K, 77 kg);
                                   # com 10 W/kvar e a MESMA meta térmica (classe F, ponto quente 10 K abaixo do limite) o motor chega
                                   # à massa do reator Cootrans de alumínio testado em campo (50 kvar/380 V, 52 kg – AGCO 2022).
                                   # Quem limita passa a ser a temperatura (norma); as perdas entram no custo e na ventilação do painel.
P_W_POR_KVAR_SINT = 10.0           # sintonizado: corrente ≈ 1,8–2,5 × I60 com a harmônica sintonizada a 300 Hz (FQ ≥ 60 na fundamental)
R_POR_KVAR_CAP = 45.0              # R$/kvar (ESTIMATIVA – confirmar com fornecedor)
# REQ-REA-013 (engenheiro, 22/11/2026: "nunca no limite, boa folga, nem que fique um pouco maior") – critério mais conservador
# dos fabricantes lidos (gestao/analises/2026-11-22_reatores_fabricantes.md): indução de pico ≤ 1,2–1,4 T com os picos das
# harmônicas coincidentes e núcleo sem saturar (perda de L < 10 %) até 2,5 × a corrente fundamental (NEPSI; TDK ≈ 2,36 ×).
B_PROJ_REATOR_T = 1.30
K_LIN_FUND = 2.5
LIM_CAP = dict(V_pico=1.20, V_rms=1.10, I_rms=1.35, kvar=1.35)   # IEEE 18 / planilha PTW "LIMITES BANCO CAPACITORES"


@dataclass
class PedidoBanco(TrafosParalelo):
    cliente: str = ""
    projeto: str = ""
    tipo: str = "dessintonizado"          # "dessintonizado" | "sintonizado"
    tensao_v: float = 380.0
    freq_hz: float = 60.0
    estagios_kvar: List[float] = field(default_factory=lambda: [25.0, 50.0, 50.0])   # kvar EFETIVOS desejados na rede
    caps: List[Optional[list]] = field(default_factory=list)   # por estágio: [n, kvar_unit, V_cap] (None = escolha automática)
    nr: float = 3.5                       # dessintonizado: ordem de sintonia (3,5 = FD 8,16 %)
    ordens: List[float] = field(default_factory=lambda: [5.0])   # sintonizado: harmônica de cada ramo
    fator_sintonia: float = 0.94          # sintonizado: Nr = fator × h (Electric: 4,4–4,8 na 5ª)
    fq: Optional[float] = None            # fator de qualidade do reator (None → 60 / 100)
    k_corrente: Optional[float] = None    # I_projeto / I60 (None → 1,3 / 1,8)
    dhti_carga_pct: float = 50.0          # sintonizado: DHTi drenada da rede (informativo / proposta)
    harm_tensao_pct: Dict[int, float] = field(default_factory=lambda: dict(HARM_PADRAO))
    harm_carga_a: Dict[int, float] = field(default_factory=dict)
    trafo_kva: float = 1000.0             # potência TOTAL (soma dos trafos em paralelo)
    scc_rede_min_mva: float = 0.0         # auditoria 29/12/2026: curto MÍNIMO da rede (0 = não informado → aviso; só a rede nominal é verificada)
    trafo_qtd: int = 1                    # v1.64.0: transformadores IGUAIS em paralelo (cada um = trafo_kva / trafo_qtd)
    trafos_det: list = field(default_factory=list)   # v1.64.0: transformadores DIFERENTES em paralelo: [{nome, kva, z_pct, xr}]; vale se a soma = trafo_kva
    trafo_z_pct: float = 6.0
    scc_rede_mva: float = 250.0
    amb_c: float = 40.0
    tol_c_pct: float = 5.0
    tol_l_pct: float = 2.0                # especificação Electric: −2 %/+2 %
    sobretensao: float = 1.10
    classe: str = "F"                     # especificação Electric: classe F (155 °C), isolação 1 kV, IP00
    condutor: str = "AL"                  # "AL" (padrão Electric: chapa/barra de alumínio) | "CU"
    monofasico: bool = False              # sintonizado: 3 reatores monofásicos de 2 colunas em vez de 1 trifásico
    capacitor_dieletrico: str = "seco"
    # v1.61.0 (Guilherme 28/12/2026): ramo AMORTECIDO – resistor em paralelo com o reator (passa-alta amortecido de 2ª ordem,
    # IEEE 1531-2020). Por estágio: q = R_par / Xn (Xn = √(L/C) = Nr·XL); 0 = sintonizado puro. Típico 2–10 no ramo mais alto
    # (11ª/13ª) para tirar a antirressonância entre ramos e amortecer ressonâncias de alta frequência.
    amort_q: List[float] = field(default_factory=list)
    entrada_cabos: str = "baixo"          # v1.25.1 (REQ-PNL-025): entrada dos cabos do cliente no disjuntor geral – "baixo" ou "cima"    # v1.23.0 sintonizado: "seco" (PPM metalizado, ex. TDK série F) | "oleo" (impregnado em óleo – construção robusta, ex. Pirelli)
    # v1.16.0 – Plataforma de Estudos: cenários de curto da barra (estudo de proteção) e origem de cada dado
    cenarios_rede: List[dict] = field(default_factory=list)
    origem_dados: Dict[str, str] = field(default_factory=dict)
    barra_ligacao: str = ""
    acesso_painel: str = "frontal/traseiro"   # v1.17.4: "frontal/traseiro" (prof. 800, padrão) | "frontal" (prof. 400, mais largo)
    leitura: Dict[str, object] = field(default_factory=dict)
    marca: str = "Padrão Electric"        # v1.20.0: fabricante dos componentes (reator sempre Electric) – dados/fabricantes.yaml   # v1.19.0: leitura da IA (critério, premissas) p/ o relatório consolidado
    arranjo_cabos_forca: str = "espacados"   # v1.29.0: "espacados" (≥ 1 diâmetro, padrão Electric) | "encostados" – NUNCA na canaleta
    t_protecao_montante_ms: float = 0.0   # v1.28.1: tempo de eliminação da proteção do cliente a montante (0 = não informado → 500 ms)
    # v1.37.0 (engenheiro 16/12/2026): ENTRADAS DO PROJETO COMPACTO – limites e padrões de montagem dados pelo engenheiro;
    # o motor testa só gabinetes dentro deles (do menor para o maior) e entrega o 1º sem reprovação, numa rodada só
    painel_larg_max_mm: float = 0.0       # largura máxima do painel (0 = livre, até 3200)
    painel_alt_max_mm: float = 2200.0     # altura máxima (gabinetes de mercado: 2000 ou 2200)
    painel_prof_max_mm: float = 800.0     # profundidade máxima (frente/trás: reatores atrás, capacitores na frente – máx. 800)
    painel_corpo_unico: bool = True       # aceita corpo único de 1000/1200 mm com 2 portas (AGCO 300 kvar: 1200 × 2000 × 800)
    exaustao: str = "teto"                # "teto" (AGCO: exaustores no teto) | "porta" (porta traseira, no alto)
    capacitor_codigo: str = ""            # lata padrão da casa (ex.: Epcos B32344E4152A080 18 kvar 480 V Ø85 × 273) – "" = automático
    capacitores_fileiras_prof: int = 2    # fileiras de latas na profundidade da placa da frente (AGCO: 2)
    instalacao: Dict[str, object] = field(default_factory=dict)  # v1.59.0: planta do local, QGBT, área livre (fsen/instalacao_local.py)
    proposta: Dict[str, object] = field(default_factory=dict)   # v1.58.0: dados da proposta no layout novo (fsen/proposta_electric.py)

    @property
    def p_pct(self):
        return 100.0 / self.nr ** 2

    @staticmethod
    def from_dict(d):
        d = dict(d)
        if "p_pct" in d and "nr" not in d:
            d["nr"] = 1 / math.sqrt(float(d["p_pct"]) / 100)
        for k in ("harm_tensao_pct", "harm_carga_a"):
            if k in d and d[k]:
                d[k] = {int(a): float(b) for a, b in d[k].items()}
        return PedidoBanco(**{k: v for k, v in d.items() if k in PedidoBanco.__dataclass_fields__})

    def fq_(self):
        return self.fq or (FQ_SINT if self.tipo == "sintonizado" else FQ_DESSINT)

    def k_(self):
        return self.k_corrente or (K_CORRENTE_SINT if self.tipo == "sintonizado" else K_CORRENTE_DESSINT)


def _x_rede(ped):
    """Reatância de curto-circuito na barra (Ω, por fase) = rede + transformador."""
    Un = ped.tensao_v
    return Un ** 2 / (ped.scc_rede_mva * 1e6) + ped.trafo_z_pct / 100 * Un ** 2 / (ped.trafo_kva * 1e3)


def fator_q(V, Vcap, nr):
    """Q efetivo na rede / Q de placa do capacitor."""
    return (V / Vcap) ** 2 * nr ** 2 / (nr ** 2 - 1)


def v_cap_padrao(ped, nr):
    """Tensão nominal do capacitor no padrão Electric: a menor da série ≥ 1,1 × V_cap em operação (dessintonizado);
    sintonizado ≥ 1,1 × (V_op + 15 % de harmônicas) – a Electric usa 690/800 V em 380–440 V."""
    vop = nr ** 2 / (nr ** 2 - 1) * ped.tensao_v
    if ped.tipo == "sintonizado":            # prática Electric: capacitores "especiais para filtro" 690 V (380–440 V) / 800 V
        tab = [(230, 440), (415, 690), (460, 690), (520, 800)]
        return next((vc for vmax, vc in tab if ped.tensao_v <= vmax), 800)
    alvo = vop * ped.sobretensao
    return next((v for v in V_CAP_PADRAO if v >= alvo - 0.5), V_CAP_PADRAO[-1])


def escolher_capacitor(ped, Q_alvo, nr, Vcap=None):
    """Combinação n × kvar unitário (na V_cap padrão) com Q efetivo mais próximo do alvo (preferindo menos unidades)."""
    Vcap = Vcap or v_cap_padrao(ped, nr)
    serie = UNID_KVAR.get(Vcap, (10, 12.5, 15, 20, 25, 30, 40, 50))
    if getattr(ped, "marca", "") and ped.marca != "Padrão Electric":      # v1.20.0: unidades do catálogo da marca escolhida
        from . import fabricantes as FB
        uc = FB.unidades_cap(ped.marca, Vcap)
        if uc:
            # REQ-CMP-004 (engenheiro, 22/11): unidades MENORES ≈ 25 kvar, 3 ou 4 por estágio – capacitor grande em PPM a seco esquenta
            Vcap, serie = uc[0], tuple(sorted(uc[1], key=lambda u: (abs(u - 25), -u)))
    fq = fator_q(ped.tensao_v, Vcap, nr)
    melhor = None
    for rk, u in enumerate(serie):
        for n in range(1, 13):
            Qe = n * u * fq
            err = abs(Qe - Q_alvo) / Q_alvo
            key = (round(err, 3) > 0.08, n > 6, rk if err <= 0.08 else 0, round(err, 2), n)   # ±8 %, ≤ 6 unidades, unidade usual da Electric
            if melhor is None or key < melhor[0]:
                melhor = (key, [n, u, Vcap])
    return melhor[1]


def z_ramo(e, h):
    """Impedância do ramo por fase na ordem h (escalar ou numpy). Amortecido: (R·√h + j·h·XL) ∥ R_par − j·Xc/h."""
    zl = e["R_ohm"] * np.sqrt(h) + 1j * h * e["Xl"]
    rp = e.get("R_par_ohm") or 0.0
    if rp:
        zl = zl * rp / (zl + rp)
    return zl - 1j * e["Xc"] / h


def resistor_amortecimento(ped, e):
    """Corrente, tensão e potência do resistor de amortecimento (por fase) – fundamental a 110 % + espectro de projeto."""
    rp = e.get("R_par_ohm") or 0.0
    if not rp:
        return None
    parc = {}
    for h, I in [(1, e["I60"] * ped.sobretensao)] + sorted(e.get("Ih_projeto", {}).items()):
        zl = complex(e["R_ohm"] * math.sqrt(h), h * e["Xl"])
        parc[h] = abs(I * zl / (zl + rp))          # divisor de corrente reator ∥ resistor
    I_rms = math.sqrt(sum(v ** 2 for v in parc.values()))
    P = 3 * I_rms ** 2 * rp
    op = [(1, e["I60"])] + sorted(e.get("Ih", {}).items())                 # operação: espectro calculado (rede + carga)
    P_op = 3 * rp * sum(abs(I * complex(e["R_ohm"] * math.sqrt(h), h * e["Xl"]) /
                            (complex(e["R_ohm"] * math.sqrt(h), h * e["Xl"]) + rp)) ** 2 for h, I in op)
    V_rms = I_rms * rp
    return dict(R_ohm=rp, q=e["q_amort"], I_rms_A=I_rms, I_h=parc, V_rms_fase_V=V_rms, P_total_W=P, P_por_fase_W=P / 3, P_operacao_W=P_op,
                P_especificar_W=1.5 * P / 3,
                nota=("3 resistores (um por fase) ligados nos terminais de cada fase do reator, mesmo potencial do reator (isolação "
                      "≥ 1 kV, classe do reator). Baixa indutância própria (fita/grade de aço inox ou fio enrolado bifilar) para "
                      "valer até a faixa de kHz; montado no alto do painel, em compartimento ventilado, acima do reator, com "
                      "termostato. Potência de especificação = 1,5 × a calculada (PREMISSA de margem térmica – IEEE 1531 pede "
                      "o resistor dimensionado para fundamental + harmônicas no pior caso)."))


def estagio(ped, Q_alvo, cap=None, nr=None, ordem=None, q_amort=0.0):
    """Estágio pelo método da planilha ESTAGIO da Electric + espectro físico."""
    V, f1 = ped.tensao_v, ped.freq_hz
    w1 = 2 * math.pi * f1
    if nr is None:
        nr = ped.fator_sintonia * ordem if ped.tipo == "sintonizado" else ped.nr
    if not cap:
        cap = escolher_capacitor(ped, Q_alvo, nr)
    n, u, Vcap = cap
    Qcap = n * u * 1e3
    Xc = Vcap ** 2 / Qcap                       # Ω (estrela equivalente)
    Xl = Xc / nr ** 2
    p = 1 / nr ** 2
    I60 = (V / (Xc - Xl)) / math.sqrt(3)
    Qe = math.sqrt(3) * V * I60
    fq = ped.fq_()
    R = Xl / fq                                 # planilha: R = X_L / FQ
    I_cap_nom = Qcap / (math.sqrt(3) * Vcap)
    Uc1 = nr ** 2 / (nr ** 2 - 1) * V
    hs = sorted(set(list(ped.harm_tensao_pct) + list(ped.harm_carga_a)))
    Xs = _x_rede(ped)
    Ih, Uch = {}, {}
    R_par = float(q_amort or 0) * nr * Xl                         # v1.61.0: q = R_par / Xn, Xn = Nr·XL
    _e = dict(R_ohm=R, Xl=Xl, Xc=Xc, R_par_ohm=R_par)
    for h in hs:
        Zf = complex(z_ramo(_e, h))                               # R cresce ~√h (pelicular) – conservador para o fator de mérito
        Vh = ped.harm_tensao_pct.get(h, 0) / 100 * V / math.sqrt(3)
        Ih[h] = abs(Vh / (complex(0, h * Xs) + Zf)) if ped.tipo == "sintonizado" else abs(Vh / Zf)
        Uch[h] = Ih[h] * (Xc / h) * math.sqrt(3)
    ft = f1 * nr
    return dict(Q_alvo=Q_alvo, Q_kvar=Qe / 1e3, cap=[n, u, Vcap], Q_cap_nom_kvar=Qcap / 1e3, U_cap_nom=Vcap, nr=nr, p=p, p_pct=p * 100,
                ordem=ordem, f_sintonia=ft, h_sintonia=nr, Xc=Xc, Xl=Xl, C_uF_estrela=1e6 / (w1 * Xc), C_delta_uF=1e6 / (w1 * Xc) / 3,
                L_uH=Xl / w1 * 1e6, R_ohm=R, fq=fq, I1=I60, I60=I60, I_cap_nom=I_cap_nom, Ih=Ih, Uc1=Uc1, Uc1_110=Uc1 * 1.1,
                Uch=Uch, P_fund_W=3 * I60 ** 2 * R, V_ajuste_fase=I60 * Xl, q_amort=float(q_amort or 0), R_par_ohm=R_par)


def sintonizado_correntes_carga(ped, est_list):
    """Corrente harmônica da carga dividida entre a rede e os ramos (divisor de impedâncias na barra)."""
    Xs = _x_rede(ped)
    for h, Ilh in ped.harm_carga_a.items():
        Zs = complex(0, h * Xs)
        Yf = [1 / complex(z_ramo(e, h)) for e in est_list]
        Vbus = Ilh / (1 / Zs + sum(Yf))
        for e, y in zip(est_list, Yf):
            e["Ih"][h] = e["Ih"].get(h, 0) + abs(Vbus * y)          # soma (fase desconhecida → conservador)
            e["Uch"][h] = e["Ih"][h] * (e["Xc"] / h) * math.sqrt(3)
    return est_list


def varredura(ped, est_list, hmax=25, n=2400):
    """|Z| na barra (Ω) com e sem o banco; picos (ressonâncias paralelas)."""
    Xs = _x_rede(ped)
    h = np.linspace(1.0, hmax, n)
    Zs = 1j * h * Xs
    Yb = sum(1 / z_ramo(e, h) for e in est_list)
    Z = 1 / (1 / Zs + Yb)
    picos = [float(h[i]) for i in range(1, n - 1) if abs(Z[i]) > abs(Z[i - 1]) and abs(Z[i]) > abs(Z[i + 1]) and abs(Z[i]) > 1.5 * abs(Zs[i])]
    return dict(h=h, Z=np.abs(Z), Zs=np.abs(Zs), picos=picos)


def ressonancia_cenarios(ped, est_list, hmax=25, n=1200):
    """Auditoria 29/12/2026 (P2): ressonâncias paralelas em TODOS os estados de operação, não só no nominal com tudo ligado.
    Cenários: estágios ligados em sequência (1, 1+2, …) e cada estágio fora (N−1); tolerâncias de C e de L nos quatro cantos;
    rede nominal e, se informada, rede mínima (scc_rede_min_mva) e um transformador fora (trafo_qtd > 1)."""
    import copy
    h = np.linspace(1.0, hmax, n)
    redes = [("rede nominal", _x_rede(ped))]
    Un = ped.tensao_v
    xt = ped.trafo_z_pct / 100 * Un ** 2 / (ped.trafo_kva * 1e3)
    if ped.scc_rede_min_mva > 0:
        redes.append(("rede mínima", Un ** 2 / (ped.scc_rede_min_mva * 1e6) + xt))
    if int(getattr(ped, "trafo_qtd", 1) or 1) > 1:
        q = int(ped.trafo_qtd)
        redes.append((f"{q - 1} de {q} transformadores", Un ** 2 / (ped.scc_rede_mva * 1e6) + xt * q / (q - 1)))
    ne = len(est_list)
    grupos = [("todos os estágios", list(range(ne)))]
    grupos += [(f"estágios 1 a {k}", list(range(k))) for k in range(1, ne)]
    grupos += [(f"sem o estágio {k + 1}", [i for i in range(ne) if i != k]) for k in range(ne) if ne > 2]
    tc, tl = ped.tol_c_pct / 100, ped.tol_l_pct / 100
    cantos = [("nominal", 0.0, 0.0)] + [(f"C {a * 100:+.0f} %, L {b * 100:+.0f} %", a, b) for a in (-tc, tc) for b in (-tl, tl) if tc or tl]
    out, visto = [], set()
    for nr_, Xs in redes:
        Zs = 1j * h * Xs
        for ng, idx in grupos:
            for nc, dc, dl in cantos:
                ee = []
                for i in idx:
                    e = dict(est_list[i])
                    e["Xc"], e["Xl"] = e["Xc"] / (1 + dc), e["Xl"] * (1 + dl)
                    ee.append(e)
                Z = 1 / (1 / Zs + sum(1 / z_ramo(e, h) for e in ee))
                pk = tuple(round(float(h[i]), 2) for i in range(1, n - 1)
                           if abs(Z[i]) > abs(Z[i - 1]) and abs(Z[i]) > abs(Z[i + 1]) and abs(Z[i]) > 1.5 * abs(Zs[i]))
                if (nr_, tuple(idx), nc) in visto:
                    continue
                visto.add((nr_, tuple(idx), nc))
                out.append(dict(cenario=f"{nr_}; {ng}; {nc}", picos=list(pk)))
    return out


def thd_tensao(ped, est_list):
    if not ped.harm_carga_a:
        return None
    Xs = _x_rede(ped)
    Un_f = ped.tensao_v / math.sqrt(3)
    s0 = s1 = 0.0
    det = {}
    for h, Ilh in ped.harm_carga_a.items():
        Zs = complex(0, h * Xs)
        Yf = sum(1 / complex(z_ramo(e, h)) for e in est_list)
        v0 = abs(Ilh * Zs) / Un_f * 100
        v1 = abs(Ilh / (1 / Zs + Yf)) / Un_f * 100
        det[h] = (v0, v1)
        s0 += v0 ** 2
        s1 += v1 ** 2
    return dict(sem=math.sqrt(s0), com=math.sqrt(s1), por_h=det)


def espectro_electric_sint(I1):
    """Planilha 'Ajuste Indutor Monofásico para Filtro de Harmônica': I1 (V+10 %), I5 = 1,1·I1, I7 = 0,55·I1, I11 = 0,44·I1."""
    return {5: 1.1 * I1, 7: 0.55 * I1, 11: 0.44 * I1}


def limites_capacitor(e, Ih):
    """IEEE 18 (planilha PTW): V pico ≤ 120 %, V rms ≤ 110 %, I rms ≤ 135 %, kvar ≤ 135 % da placa."""
    Vn = e["U_cap_nom"]
    In = e["I_cap_nom"]
    Uch = {h: Ih[h] * (e["Xc"] / h) * math.sqrt(3) for h in Ih}
    vpk = (e["Uc1"] + sum(Uch.values())) / Vn
    vrms = math.sqrt(e["Uc1"] ** 2 + sum(v ** 2 for v in Uch.values())) / Vn
    irms = math.sqrt(e["I60"] ** 2 + sum(v ** 2 for v in Ih.values())) / In
    kvar = vrms * irms
    return [("Tensão de pico", vpk, LIM_CAP["V_pico"]), ("Tensão rms", vrms, LIM_CAP["V_rms"]),
            ("Corrente rms", irms, LIM_CAP["I_rms"]), ("Potência reativa", kvar, LIM_CAP["kvar"])]


def faixa_sintonia(e, tol_c, tol_l):
    """Frequência de sintonia com as tolerâncias de C e L (envelhecimento do capacitor reduz C → sintonia sobe)."""
    f = e["f_sintonia"]
    return dict(f_nom=f, f_min=f / math.sqrt((1 + tol_c / 100) * (1 + tol_l / 100)),
                f_max=f / math.sqrt((1 - tol_c / 100) * (1 - tol_l / 100)))


def requisitos_reator(ped, e):
    """Requisitos do reator: corrente de projeto = max(padrão Electric k·I60, física) + espectro de tensão sobre ele."""
    f1 = ped.freq_hz
    k = ped.k_()
    I_el = k * e["I60"]
    I1 = e["I60"] * ped.sobretensao                                # V + 10 % (planilha)
    Ih = dict(e["Ih"])
    if ped.tipo == "sintonizado":                                  # espectro mínimo do padrão Electric (planilha do monofásico)
        carac = [5, 7, 11, 13, 17, 19]
        h0 = int(round(e["ordem"] or 5))
        i0 = carac.index(h0) if h0 in carac else 0
        for h, rel in zip(carac[i0:], (1.1, 0.55, 0.44)):
            Ih[h] = max(Ih.get(h, 0.0), rel * I1)
    Ih2 = sum(v ** 2 for v in Ih.values())
    I_fis = math.sqrt(I1 ** 2 + Ih2) * (1 + ped.tol_c_pct / 200)
    Ith = max(I_el, I_fis)
    Ihs = math.sqrt(Ih2)
    hdom = max(Ih, key=lambda h: Ih[h] * h) if Ih else 5
    L = e["L_uH"] * 1e-6
    hs = sorted(Ih)
    # v1.26.4 (REQ-GER-014): o dimensionamento TÉRMICO é feito na corrente de projeto In (a da placa e da especificação), com a
    # MESMA composição do espectro do local: fundamental e harmônicas × k_t, de modo que √(I1² + ΣIh²) = In. Antes o projeto
    # calculava as perdas com o espectro físico (≈ 0,9·In) e a análise avançada punha toda a folga em harmônicas (≈ 2× as
    # harmônicas do local) – auditoria 23/11: 291 W × 483 W no mesmo reator. O caso "toda a folga em harmônicas" (limite do
    # capacitor IEC 60831: 1,3·In com V + 10 %) continua sendo calculado, como caso EXTREMO informativo (k_h).
    I_esp = math.sqrt(I1 ** 2 + Ih2)
    k_t = max(Ith / I_esp, 1.0) if I_esp > 0 else 1.0
    k_h = max(math.sqrt(max(Ith ** 2 - I1 ** 2, 0.0)) / Ihs, 1.0) if Ihs > 0 else 1.0
    Ih_t = {h: v * k_t for h, v in Ih.items()}
    I1_t = I1 * k_t
    Ihs_t = Ihs * k_t
    fh = np.array([h * f1 for h in hs])
    Vh = np.array([math.sqrt(2) * Ih_t[h] * 2 * math.pi * h * f1 * L for h in hs])
    ipk = math.sqrt(2) * (I1_t + sum(Ih_t.values()))               # soma aritmética do espectro de projeto (o da especificação)
    lin = 1.5                                                      # "Sobrecarga 50 %" (ET Electric) – L mantida até 1,5×I_proj
    req = dict(L=L, In=Ith, I1=I1_t, I1_fisica=I1, Ipk=ipk, Isat=max(math.sqrt(2) * lin * Ith * 0.97, ipk), Iovl=math.sqrt(2) * 2.0 * Ith,
               Iinv=e["I60"], rpp=2 * math.sqrt(2) * Ihs_t, rrms=Ihs_t, fs=hdom * f1, f1=f1, V=ped.tensao_v,
               Vdc=math.sqrt(2) * ped.tensao_v * 1.1, classe=ped.classe,
               P_max=(P_W_POR_KVAR_SINT if ped.tipo == "sintonizado" else P_W_POR_KVAR) * e["Q_kvar"] * k_t ** 2, k_Pmax=0.88,   # teto de catálogo (na corrente física) levado à corrente de projeto
               k_termico=k_t, k_harm_extremo=k_h, I_harm_fisica=Ihs, I_harm_termica=Ihs_t, Ih_termico=Ih_t,
               aplicacao=("reator de banco dessintonizado" if ped.tipo == "dessintonizado" else f"reator de filtro sintonizado ({e['ordem']:g}ª)"),
               B_proj_T=B_PROJ_REATOR_T, Ilin=math.sqrt(2) * K_LIN_FUND * e["I60"],     # v1.26.1 (REQ-REA-013)
               linearidade=lin, tol_L_pct=ped.tol_l_pct, I_electric=I_el, I_fisica=I_fis, k_corrente=k, I_ajuste=e["I60"],
               V_ajuste_fase=e["V_ajuste_fase"], fq=e["fq"],
               L_env_max_mm=LARGURA_REATOR_MAX_MM)       # v1.24.3: 2 reatores lado a lado na coluna de 800 mm (Cootrans Panatlântica)
    return req, (fh, Vh), Ih


def dimensionar(ped, cat=None):
    """Cálculo de todos os estágios (padrão Electric) + física (espectro, ressonância, THD, limites, sintonia)."""
    est = []
    for i, Q in enumerate(ped.estagios_kvar):
        cap = ped.caps[i] if i < len(ped.caps) and ped.caps[i] else None
        if ped.tipo == "sintonizado":
            ordem = ped.ordens[i] if i < len(ped.ordens) else ped.ordens[-1]
            qa = ped.amort_q[i] if i < len(ped.amort_q or []) else 0.0
            est.append(estagio(ped, Q, cap=cap, ordem=ordem, q_amort=qa))
        else:
            est.append(estagio(ped, Q, cap=cap))
    if ped.tipo == "sintonizado" and len(est) > 1:   # fundo da rede com TODOS os ramos ligados
        Xs = _x_rede(ped)
        for h in list(est[0]["Ih"]):
            Vh = ped.harm_tensao_pct.get(h, 0) / 100 * ped.tensao_v / math.sqrt(3)
            Yf = [1 / complex(z_ramo(e, h)) for e in est]
            Vbus = Vh / (1 + complex(0, h * Xs) * sum(Yf))
            for e, y in zip(est, Yf):
                e["Ih"][h] = abs(Vbus * y)
                e["Uch"][h] = e["Ih"][h] * (e["Xc"] / h) * math.sqrt(3)
    if ped.harm_carga_a:
        sintonizado_correntes_carga(ped, est)
    avisos = []
    for i, e in enumerate(est):
        e["Uc_arit"] = e["Uc1"] + sum(e["Uch"].values())
        e["Uc_rms"] = math.sqrt(e["Uc1"] ** 2 + sum(v ** 2 for v in e["Uch"].values()))
        e["requisitos"], e["espectro"], e["Ih_projeto"] = requisitos_reator(ped, e)
        e["I_cap_rms"] = math.sqrt(e["I60"] ** 2 + sum(v ** 2 for v in e["Ih_projeto"].values()))
        e["limites_cap"] = limites_capacitor(e, e["Ih_projeto"])
        e["faixa_sintonia"] = faixa_sintonia(e, ped.tol_c_pct, ped.tol_l_pct)
        e["custo_cap_R"] = e["Q_cap_nom_kvar"] * R_POR_KVAR_CAP
        e["codigo"] = codigo_modulo(ped, e)
        e["resistor_amort"] = resistor_amortecimento(ped, e)          # v1.61.0
        if e["resistor_amort"]:
            ra = e["resistor_amort"]
            avisos.append(f"Estágio {i+1} amortecido (q {ra['q']:g}): resistor {ra['R_ohm']:.3f} Ω por fase em paralelo com o reator, "
                          f"{ra['I_rms_A']:.0f} A, {ra['V_rms_fase_V']:.0f} V, {ra['P_por_fase_W']:.0f} W por fase "
                          f"(especificar ≥ {ra['P_especificar_W']:.0f} W) – perdas no resistor: {ra['P_operacao_W']/1000:.2f} kW em operação (espectro calculado), "
                          f"{ra['P_total_W']/1000:.2f} kW no espectro de projeto – resistor fora do painel, em caixa aletada no teto (ventilação natural), "
                          f"dimensionada por este valor; não entra na térmica interna do painel.")
        for nome, v, lim in e["limites_cap"]:
            if v > lim:
                avisos.append(f"Estágio {i+1}: capacitor {e['cap'][0]}×{e['cap'][1]:g} kvar/{e['U_cap_nom']} V – {nome.lower()} "
                              f"{v*100:.0f} % > {lim*100:.0f} % (IEEE 18). Subir a tensão do capacitor.")
        if abs(e["Q_kvar"] - e["Q_alvo"]) / e["Q_alvo"] > 0.08:
            avisos.append(f"Estágio {i+1}: potência efetiva {e['Q_kvar']:.1f} kvar difere {abs(e['Q_kvar']/e['Q_alvo']-1)*100:.0f} % do pedido "
                          f"({e['Q_alvo']:g} kvar) com os capacitores padrão.")
        r = e["requisitos"]
        if r["I_fisica"] > r["I_electric"] * 1.05:
            avisos.append(f"Estágio {i+1}: a corrente calculada pelo espectro ({r['I_fisica']:.0f} A) é maior que o padrão Electric "
                          f"k·I60 = {r['I_electric']:.0f} A – o reator foi especificado pela maior.")
    vr = varredura(ped, est)
    hs_rel = [h for h, u in ped.harm_tensao_pct.items() if u >= 0.5] + list(ped.harm_carga_a)
    tol_r = 0.03 if ped.tipo == "sintonizado" else 0.10   # no sintonizado a paralela fica logo abaixo da sintonia (inerente)
    for pk in vr["picos"]:
        for h in hs_rel:
            if abs(pk - h) / h < tol_r:
                avisos.append(f"Ressonância paralela em {pk:.2f}ª harmônica, a menos de 10 % da {h}ª presente na rede/carga.")
    vr["cenarios"] = ressonancia_cenarios(ped, est)                # auditoria 29/12/2026 (P2): todos os estados de operação
    _pior = {}
    for c_ in vr["cenarios"][1:]:
        for pk in c_["picos"]:
            for h in hs_rel:
                d_ = abs(pk - h) / h
                if d_ < tol_r and not any(abs(p0 - h) / h < tol_r for p0 in vr["picos"]) and d_ < _pior.get(h, (1.0,))[0]:
                    _pior[h] = (d_, pk, c_["cenario"])
    for h, (d_, pk, cen) in sorted(_pior.items()):
        avisos.append(f"Ressonância paralela em {pk:.2f}ª harmônica, a {d_ * 100:.0f} % da {h}ª presente, no cenário \"{cen}\" "
                      f"(não aparece no nominal com todos os estágios).")
    if ped.scc_rede_min_mva <= 0:
        avisos.append("Ressonância verificada só com o curto nominal da rede: informar o curto mínimo da concessionária (scc_rede_min_mva).")
    if ped.tipo == "dessintonizado" and ped.harm_tensao_pct.get(3, 0) >= 1.0 and ped.nr > 3:
        avisos.append(f"3ª harmônica de {ped.harm_tensao_pct[3]:g} % com Nr {ped.nr:g}: usar FD 14 % (Nr 2,67, sintonia abaixo da 3ª).")
    if ped.tipo == "sintonizado":
        for i, e in enumerate(est):
            fs = e["faixa_sintonia"]
            if fs["f_max"] >= (e["ordem"] or 5) * ped.freq_hz * 0.99:
                avisos.append(f"Estágio {i+1}: com as tolerâncias a sintonia pode chegar a {fs['f_max']:.0f} Hz (≥ {e['ordem']:g}ª) – "
                              "baixar o fator de sintonia.")
    hr_simples = math.sqrt(ped.trafo_kva / (ped.trafo_z_pct / 100) / max(sum(e["Q_cap_nom_kvar"] for e in est), 1e-6))
    return dict(estagios=est, varredura=vr, thd=thd_tensao(ped, est), avisos=avisos, x_rede_ohm=_x_rede(ped),
                Q_total_kvar=sum(e["Q_kvar"] for e in est), hr_sem_reator=hr_simples)


def codigo_modulo(ped, e):
    """Código de produto Electric: '380FD8-50' (dessintonizado), '380FS5-75' (sintonizado)."""
    if ped.tipo == "sintonizado":
        return f"{ped.tensao_v:.0f}FS{e['ordem']:g}-{round(e['Q_alvo']):d}"
    fd = {3.5: "8", 3.78: "7", 2.67: "14", 2.5: "16"}.get(round(e["nr"], 2), f"{e['p_pct']:.0f}")
    return f"{ped.tensao_v:.0f}FD{fd}-{round(e['Q_alvo']):d}"


def reatores_distintos(res):
    """Agrupa estágios com o mesmo reator (mesma L e corrente) – um projeto de indutor por grupo."""
    grupos = {}
    for i, e in enumerate(res["estagios"]):
        k = (round(e["L_uH"], 0), round(e["requisitos"]["In"], 0), e.get("ordem"))
        grupos.setdefault(k, []).append(i)
    return list(grupos.values())


def wf_de_espectro(f1, I1_rms, Ih_rms, n_por_h=64):
    """Formas de onda das 3 fases a partir do espectro (harmônicas de sequência natural, em fase com a fundamental –
    conservador para o pico). Mesmo formato de ind_avancado.formas_onda."""
    hmax = max([1] + list(Ih_rms))
    n = int(n_por_h * hmax)
    n += (-n) % 6
    t = np.arange(n) / (n * f1)
    nh = n // 2 + 1
    F = np.zeros(nh, complex)
    F[1] = I1_rms * math.sqrt(2) * n / 2
    for h, v in Ih_rms.items():
        if int(h) % 3 == 0:            # sequência zero: não circula em banco trifásico a 3 fios
            continue
        if h < nh:
            F[int(h)] = v * math.sqrt(2) * n / 2
    from .ind_avancado import _normalizar
    ia = np.fft.irfft(F, n)
    return _normalizar(t, ia, f1, I1_rms)


# ------------------------------------------------------------------ painel (padrão das ET Electric → IFG)
NH = (32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 355, 400, 500, 630)
CONTATORES = [("Epcos B44066-S2011 (≤ 22 kvar 440 V)", 28.9), ("Epcos B44066-S3312 (≤ 36 kvar 440 V)", 48.0),
              ("Epcos B44066-S6012 (≤ 66 kvar 440 V)", 92.0), ("Epcos B44066-S7410 (≤ 80 kvar 440 V)", 108.0),
              ("Epcos B44066-S9910 (≤ 100 kvar 400 V)", 144.0), ("Schneider LC1D150 AC6b", 150.0), ("Schneider LC1F185 AC6b", 185.0),
              ("Schneider LC1F265 AC6b", 265.0), ("Schneider LC1F330 AC6b", 330.0)]
CABO_90C = [(10, 60), (16, 80), (25, 105), (35, 130), (50, 160), (70, 205), (95, 245), (120, 285), (150, 325), (185, 370), (240, 435)]


# v1.24.3 (REQ-PNL-017) – v1.29.0: tabelas da NBR 5410 usadas SÓ nos cabos de CAMPO (cliente → painel); fiação interna em
# fsen/fiacao_iec61439.py (NBR IEC 61439-1 Anexo H). Capacidade de condução × FCT (temperatura do ar DENTRO do painel)
# × FCA (circuitos agrupados na mesma canaleta). Base: CABO_90C (EPR/XLPE 90 °C, 30 °C).
FCT_90C = {30: 1.00, 35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82, 55: 0.76, 60: 0.71}          # NBR 5410 tab. 40 (EPR/XLPE)
FCA_FEIXE = {1: 1.00, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60, 6: 0.57, 7: 0.54, 8: 0.52, 9: 0.50, 12: 0.45, 16: 0.41, 20: 0.38}  # tab. 42
T_INTERNA_PROJETO_C = 50.0                                     # ar interno de projeto (verificado no térmico IEC 60890 ≤ 55 °C)
ISO_IEC60502 = {10: 1.0, 16: 1.0, 25: 1.2, 35: 1.2, 50: 1.4, 70: 1.4, 95: 1.6, 120: 1.6, 150: 1.8, 185: 2.0, 240: 2.2}


def _fator(tab, x, menor=True):
    ks = sorted(tab)
    for k in ks:
        if x <= k:
            return tab[k]
    return tab[ks[-1]]


def cabo_nbr5410(I, n_agrup, T_int=T_INTERNA_PROJETO_C):
    """Menor seção com Iz = I0·FCT·FCA ≥ I. Devolve dict(secao, Iz, I0, FCT, FCA, d_ext_mm)."""
    fct = _fator(FCT_90C, T_int)
    fca = _fator(FCA_FEIXE, max(1, int(n_agrup)))
    for sec, i0 in CABO_90C:
        if i0 * fct * fca >= I:
            break
    d_ext = 1.15 * 1.128 * math.sqrt(sec) + 2 * ISO_IEC60502.get(sec, 1.6)   # cabo flexível classe 5 (estimativa IEC 60502)
    return dict(secao=sec, Iz=i0 * fct * fca, I0=i0, FCT=fct, FCA=fca, d_ext_mm=round(d_ext, 1), T_int=T_int, n_agrup=n_agrup, I=I)


def protecao_estagio(ped, e):
    """Chave-fusível, fusível, contator e cabos por estágio (regras tiradas das ET Electric 2017–2023)."""
    sint = ped.tipo == "sintonizado"
    I_ref = e["requisitos"]["In"] if sint else e["I60"]
    fus = next(x for x in NH if x >= 1.6 * I_ref)
    chave = 100 if fus <= 63 else 160 if fus <= 125 else 250 if fus <= 250 else 400 if fus <= 400 else 630
    base = "NH00" if fus <= 160 else "NH01" if fus <= 250 else "NH2"
    I_ct = e["requisitos"]["In"] * 0.96 if sint else e["I60"] * 1.1
    # v1.29.0 (REQ-PNL-032): NBR IEC 61439-1 §10.10.4.3.1 c) – circuito ≤ 80 % da corrente térmica do componente; IEC 61921 §6.2.2
    # – chaves e conexões para 1,3 × a corrente senoidal nominal
    I_80 = max(e["requisitos"]["In"] / 0.8, 1.3 * e["I60"])
    I_ct = max(I_ct, I_80)
    cont = next((c for c in CONTATORES if c[1] >= I_ct), CONTATORES[-1])
    cont_pico, cont_tipo = None, "para capacitor (AC-6b)"
    if getattr(ped, "marca", "") and ped.marca != "Padrão Electric":      # v1.20.0: contatora da marca (comum AC-3/AC-1 c/ reator)
        from . import fabricantes as FB
        I_req = 1.15 * max(e.get("I_cap_rms") or 0, e["I60"]) if not sint else e["requisitos"]["In"] * 1.05
        I_req = max(I_req, I_80)                               # v1.29.0: AC-1 ≥ In / 0,8 (61439-1) e ≥ 1,3 × I60 (IEC 61921)
        cm = FB.contatora(ped.marca, I_req, e["Q_kvar"], ped.tensao_v)
        if cm:
            cont, cont_pico, cont_tipo = (cm["nome"], cm["ie"]), cm["pico"], cm["tipo"]
    from . import fiacao_iec61439 as FI                    # v1.29.0 (REQ-PNL-032): fiação interna pela NBR IEC 61439-1 Anexo H
    _arr = getattr(ped, "arranjo_cabos_forca", "") or FI.ARRANJO_FORCA   # força FORA da canaleta (canaleta só comando)
    cb = FI.cabo(e["requisitos"]["In"], _arr)
    # v1.28.1 (REQ-BCO-006): o cabo calculado TEM que entrar no borne – se não entra, sobe a contatora (mesma marca) até a
    # primeira cujo borne (catálogo) aceita o cabo. Regra geral, não ajuste de um projeto.
    cont_motivo = ""
    _bm = borne_contatora_mm2(cont[0], cont[1])
    if _bm and cb["secao"] > _bm:
        _orig = cont[0]
        _lista = []
        if getattr(ped, "marca", "") and ped.marca != "Padrão Electric":
            from . import fabricantes as FB
            _lista = [(n, float(ie), float(pk)) for n, ie, pk in ((FB._m(ped.marca).get("contatoras") or {}).get("comum") or [])]
        else:
            _lista = [(n, float(ie), None) for n, ie in CONTATORES]
        for n_, ie_, pk_ in _lista:
            b_ = borne_contatora_mm2(n_, ie_)
            if ie_ >= cont[1] and (b_ is None or b_ >= cb["secao"]):
                cont, cont_pico = (n_, ie_), (pk_ if pk_ is not None else cont_pico)
                cont_motivo = (f"contatora aumentada de {_orig} para {n_}: o cabo calculado de {cb['secao']:g} mm² (NBR IEC 61439-1 "
                               f"Anexo H, 125 % da corrente) não entra no borne de {_bm:g} mm² da menor (REQ-BCO-006)")
                break
    n_c = max(1, int(e["cap"][0]))                             # REQ-PNL-027: UM cabo por fase de CADA capacitor até o reator
    I_unid = (e.get("I_cap_rms") or e["I60"]) / n_c * 1.10     # corrente da lata (+10 % tolerância de capacitância, IEC 60831)
    I_unid = max(I_unid, 1.3 * (e.get("I_cap_rms") or e["I60"]) / n_c)   # IEC 61921 §6.2.2: conexões para 1,3 × In
    cc = FI.cabo(I_unid, _arr)                                 # cada lata: 1 cabo por fase, força fora da canaleta
    cc["I_unid"] = round(I_unid, 1)
    return dict(fusivel_A=fus, chave_A=chave, base=base, contator=cont[0], contator_In=cont[1], cabo_mm2=cb["secao"],
                contator_pico=cont_pico, contator_tipo=cont_tipo, contator_motivo=cont_motivo, cabo_calc=cb, cabo_cap_calc=cc,
                cabo_ind_cap_mm2=cc["secao"], cabo_cap_unid_mm2=cc["secao"], n_cabos_cap_fase=n_c)


# v1.26.4 (auditoria BCD-04/BCD-05): conferências que faltavam na coordenação do estágio ------------------------------------
# I²t total de interrupção de fusíveis NH gG (A²s) – valores TÍPICOS de catálogo, arredondados para cima (A CONFERIR no catálogo
# do fusível comprado). Serve para provar que o cabo aguenta o curto (IEC 60364-4-43, citada pela NBR IEC 61439-1: I²t ≤ k²·S²) quando o fusível é maior que a
# capacidade de condução do cabo (em banco de capacitores o fusível é 1,6 × In e protege SÓ contra curto-circuito).
I2T_NH_GG = {32: 6e3, 40: 1.0e4, 50: 1.8e4, 63: 3.0e4, 80: 5.5e4, 100: 1.0e5, 125: 1.7e5, 160: 3.0e5, 200: 5.0e5, 250: 9.0e5,
             315: 1.5e6, 355: 2.0e6, 400: 2.8e6, 500: 4.5e6, 630: 9.0e6}
K_CABO_EPR_CU = 143.0                # IEC 60364-4-43 tab. 43A: condutor de cobre, isolação EPR/XLPE


# v1.28.1 (REQ-BCO-006): seção máxima do borne de potência para cabo FLEXÍVEL (com ponteira), folhas de dados ABB conferidas
# em 25/11/2026: AF52 1SBL367001R1300 4–35 mm² (1/2×); AF96 1SBL407001R1300 6–50 mm² (1/2×); AF116 1SFL427001R1300 2×10–70 mm².
BORNE_CATALOGO_MM2 = {"AF52": 35, "AF65": 35, "AF80": 50, "AF96": 50, "AF116": 70, "AF146": 70}


def borne_contatora_mm2(nome, ie_ac1=None):
    """Seção máxima TÍPICA do borne de potência da contatora (mm², cabo flexível) pelo tamanho AC-3 lido do nome (AF52 → 52 A).
    Valores típicos de catálogo IEC – A CONFERIR; None = ligação por barra/terminal (sem limite de borne)."""
    import re
    m = re.search(r"(?:AF|LC1[DF]|3RT\d{2}|CWM|CWB)\s*-?(\d{2,3})", str(nome or ""))
    ac3 = float(m.group(1)) if m else (float(ie_ac1) / 1.6 if ie_ac1 else None)
    if ac3 is None:
        return None
    nm = str(nome or "").upper()
    for k_, v_ in BORNE_CATALOGO_MM2.items():              # v1.28.1: borne REAL de catálogo (cabo flexível) quando conhecido
        if re.search(rf"\b{k_}(?:-|\b)", nm):
            return v_
    for lim, mm2 in ((18, 6), (25, 10), (38, 16), (65, 35), (96, 50), (150, 70), (205, 120)):
        if ac3 <= lim:
            return mm2
    return None


def conferencias_protecao(ped, e, pr=None):
    """Linhas (grandeza, valor, limite, utilização %, status 'ok'|'atencao'|'reprovado', nota) da coordenação do estágio."""
    pr = pr or protecao_estagio(ped, e)
    out = []
    fus = float(pr["fusivel_A"])
    i2t = I2T_NH_GG.get(int(fus))
    for rot, cb in (("cabo de potência", pr["cabo_calc"]), ("cabo de cada capacitor", pr["cabo_cap_calc"])):
        S, Iz = float(cb["secao"]), float(cb["Iz"])
        if i2t:
            k2s2 = (K_CABO_EPR_CU * S) ** 2
            u = i2t / k2s2 * 100
            out.append((f"Curto-circuito: I²t do fusível NH {fus:.0f} A × suportabilidade do {rot} {S:g} mm² (k²·S², k = {K_CABO_EPR_CU:g})",
                        f"{i2t:.2g} A²s", f"≤ {k2s2:.2g} A²s", u, "ok" if u <= 100 else "reprovado",
                        "I²t típico de catálogo – conferir no fusível comprado"))
        if fus > Iz:
            out.append((f"Sobrecarga: fusível {fus:.0f} A maior que a capacidade do {rot} {S:g} mm² (Iz {Iz:.0f} A no painel)",
                        f"{fus:.0f} A", f"Iz {Iz:.0f} A", fus / Iz * 100, "atencao",
                        "em banco de capacitores o fusível (1,6 × In) protege só contra CURTO; a sobrecarga é limitada pela carga "
                        "(capacitor + reator) e protegida pelo controlador (sobrecorrente/harmônicas) e pelo termostato do reator – "
                        "registrar esta justificativa no projeto"))
    bm = borne_contatora_mm2(pr["contator"], pr.get("contator_In"))
    S = float(pr["cabo_calc"]["secao"])
    if bm:
        out.append((f"Borne da contatora {str(pr['contator'])[:40]} × cabo de potência",
                    f"cabo {S:g} mm²", f"borne ≤ {bm:g} mm² (" + ("folha de dados do fabricante" if any(k_ in str(pr["contator"]).upper() for k_ in BORNE_CATALOGO_MM2) else "típico – A CONFERIR") + ")", S / bm * 100, "ok" if S <= bm else "reprovado",
                    (pr.get("contator_motivo") or "") if S <= bm else "o cabo NÃO entra no borne: usar contatora de carcaça maior, barra de ligação/terminal redutor "
                                       "homologado ou 2 cabos menores por fase – definir antes da compra"))
    return out


def protecao_pior(ped, res):
    """Proteção do estágio de MAIOR corrente (v1.26.3, REQ-BCO-004) – usada onde o painel precisa de UM valor para dimensionar
    (medidas de contatora/chave no gabinete, cabo de terra, comando). Com estágios iguais é a mesma do estágio 1."""
    return protecao_estagio(ped, max(res["estagios"], key=lambda e: e["requisitos"]["In"]))


def grupos_estagio(ped, res):
    """Estágios agrupados por TIPO (mesma chave, fusível, contatora, capacitor e cabos): [{pr, e, idx:[1,2,…]}] – REQ-BCO-004."""
    g = {}
    for i, e in enumerate(res["estagios"], 1):
        pr = protecao_estagio(ped, e)
        k = (pr["chave_A"], pr["fusivel_A"], pr["contator"], tuple(e["cap"][:3]), pr["cabo_calc"]["secao"], pr["cabo_cap_calc"]["secao"])
        g.setdefault(k, dict(pr=pr, e=e, idx=[]))["idx"].append(i)
    return list(g.values())


def tags_estagio(pref, idx):
    """'-Q1…-Q3' se contíguos; senão '-Q1, -Q4'."""
    idx = sorted(idx)
    if len(idx) == 1:
        return f"{pref}{idx[0]}"
    if idx == list(range(idx[0], idx[-1] + 1)):
        return f"{pref}{idx[0]}…{pref}{idx[-1]}"
    return ", ".join(f"{pref}{i}" for i in idx)


TRAFO_VA = (100, 250, 400, 630, 1000, 1600, 2500)
DJ_GERAL_A = (250, 400, 630, 800, 1000, 1250, 1600)
ICU_KA = (25, 36, 50, 65, 70, 85, 100)


def _cargas_cat():
    import yaml, os
    try:
        return (yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados",
                                                   "dimensoes_componentes.yaml"), encoding="utf-8")) or {}).get("cargas_comando", {})
    except Exception:
        return {}


def trafo_comando(ped, res, prot=None, n_exaust=None):
    """REQ-PNL-020: trafo de comando pela CARGA – soma das retenções (tudo ligado) e pior instante de manobra
    (bobinas partindo ao mesmo tempo + retenção do resto). Critério: S_n ≥ ΣS_ret / 0,8 e S_n ≥ S_inst / 3
    (sobrecarga momentânea admissível ~3×S_n com queda ≤ 5 % – prática dos catálogos de trafos de comando)."""
    cat = _cargas_cat()
    from . import painel_gabinete as _PGt
    if n_exaust is None:
        n_exaust = _PGt.gabinete(ped, res)["ventilacao"]["n_exaustores"]
    va_ex = round(_PGt.EXAUSTOR_REAL["A60"] * 220)                # consumo REAL do ventilador de catálogo (0,85 A × 220 V)
    prot = prot or protecao_pior(ped, res)
    n = len(res["estagios"])
    bob = next((v for k, v in cat.items() if k.lower() in str(prot.get("contator", "")).lower()), {"partida_VA": 245, "retencao_VA": 26})
    sim = 2                                                    # o controlador manobra 1 estágio por vez; 2 = folga (religamento)
    itens = [(f"Bobinas das contatoras ({prot.get('contator')}) – retenção", n, bob.get("retencao_VA", 26)),
             ("Controlador de fator de potência", 1, cat.get("controlador", {}).get("retencao_VA", 15)),
             (f"Ventiladores 220 V ({_PGt.EXAUSTOR_REAL['codigo']}, {_PGt.EXAUSTOR_REAL['A60']} A)", n_exaust, va_ex),
             ("Sinaleiros LED (estágio ligado + energizado)", n + 1, cat.get("sinaleiro_led", {}).get("retencao_VA", 1.5)),
             ("Relé falta de fase", 1, cat.get("rele_falta_fase", {}).get("retencao_VA", 3))]
    S_ret = sum(q * va for _, q, va in itens)
    S_inst = S_ret + sim * (bob.get("partida_VA", 245) - bob.get("retencao_VA", 26))
    S_req = max(S_ret / 0.8, S_inst / 3.0)
    Sn = next(x for x in TRAFO_VA if x >= S_req)
    I2 = Sn / 220.0
    a_sec = next(x for x in (2, 4, 6, 10, 16) if x >= 1.25 * I2)
    a_pri = next(x for x in (2, 4, 6, 10, 16) if x >= 2.0 * Sn / ped.tensao_v)
    return dict(dj_sec_A=a_sec, dj_pri_A=a_pri, dj_rele=(3, "C", 2),itens=itens, S_ret=round(S_ret), S_inst=round(S_inst), S_req=round(S_req), Sn=Sn, sim=sim,
                bobina=bob, I_sec_A=round(I2, 2), I_pri_A=round(Sn / ped.tensao_v, 2),
                dj_sec=f"Disjuntor bipolar {next(x for x in (2, 4, 6, 10, 16) if x >= 1.25 * I2)} A curva C (secundário 220 V)",
                dj_pri=f"Disjuntor bipolar {next(x for x in (2, 4, 6, 10, 16) if x >= 2.0 * Sn / ped.tensao_v)} A curva D (primário – 2·In p/ o inrush do trafo)")


def cabos_entrada(ped, In):
    """In = corrente de ajuste Ir do disparador eletrônico do geral (IEC 60364-4-43 §433.1: em dispositivo regulável, In é o ajuste
    selecionado), não a nominal da caixa. REQ-PNL-025: cabos do cliente até o disjuntor geral – NBR 5410, cabos em paralelo (≤ 240 mm²), ar ambiente do local."""
    T = max(getattr(ped, "amb_c", 40) or 40, 30)
    melhor = None
    for k in (1, 2, 3, 4, 5, 6):
        for sec, i0 in CABO_90C:
            iz = i0 * _fator(FCT_90C, T) * (_fator(FCA_FEIXE, k) if k > 1 else 1.0)
            if k * iz >= In:
                melhor = dict(paralelos=k, secao=sec, Iz_total=round(k * iz), I=In, T=T)
                break
        if melhor and melhor["secao"] <= 240:
            break
        melhor = None
    melhor = melhor or dict(paralelos=6, secao=240, Iz_total=None, I=In, T=T)
    melhor["texto"] = (f"{melhor['paralelos']} × {melhor['secao']} mm² por fase + PE (cabo 0,6/1 kV 90 °C) – entrada por "
                       f"{getattr(ped, 'entrada_cabos', 'baixo')}")
    return melhor


def disjuntor_geral(ped, res):
    """REQ-PNL-020 / IEC 61921 / IEC 60831: corrente do geral ≥ 1,30 × ΣI dos capacitores (rms com harmônicas);
    Icu ≥ Icc trifásica na barra; disparador eletrônico LSI – Ir ajustado em 1,30·ΣI, Isd/Ii acima do pico de energização."""
    import math as _m
    It = sum(e["I_cap_rms"] for e in res["estagios"])
    In = next(x for x in DJ_GERAL_A if x >= 1.30 * It)
    s = ped.trafo_kva * 1e3
    icc = s / (_m.sqrt(3) * ped.tensao_v) / (ped.trafo_z_pct / 100 + (ped.trafo_kva / 1e3) / max(ped.scc_rede_mva, 1e-6)) / 1e3
    icu = next(x for x in ICU_KA if x >= 1.1 * icc)
    marca = (getattr(ped, "marca", "") or "").lower()
    ex = {"abb": "ABB Tmax XT (XT5/XT7 conforme corrente)", "schneider": "Schneider ComPact NSX/NS (conforme corrente)",
          "weg": "WEG DWB", "siemens": "Siemens 3VA"}.get(next((k for k in ("abb", "schneider", "weg", "siemens") if k in marca), ""),
                                                          "ABB Tmax XT / Schneider ComPact / WEG DWB / Siemens 3VA")
    return dict(It=round(It, 1), In=In, Ir=round(1.30 * It), Ir_frac=round(1.30 * It / In, 2), Icc_kA=round(icc, 1), Icu_kA=icu,
                exemplo=ex, texto=f"Disjuntor geral caixa moldada {In} A, 3P, Icu ≥ {icu} kA @ {ped.tensao_v:g} V, disparador eletrônico LSI "
                                  f"(Ir = {1.30 * It:.0f} A = {1.30 * It / In:.2f}·In), manopla rotativa externa c/ intertravamento e cadeado – ex.: {ex}")


def painel(ped, res):
    """Itens gerais do painel (padrão ET Electric) e dimensões orientativas."""
    n = len(res["estagios"])
    It = sum(e["I_cap_rms"] for e in res["estagios"])
    djg = disjuntor_geral(ped, res)
    geral = djg["In"]
    from .painel_gabinete import gabinete          # v1.17.0: gabinete padrão Electric/AGCO (frente/trás)
    gab = gabinete(ped, res)
    trc = trafo_comando(ped, res, n_exaust=gab["ventilacao"]["n_exaustores"])
    Dg = gab["dimensoes_mm"]
    larg = Dg["largura"]
    from . import fabricantes as _FB                                # v1.25.1: mesma marca/código do esquema (fonte única)
    _mc = getattr(ped, "marca", "") or _FB.PADRAO
    _ctl = (_FB._m(_mc).get("controlador") or {}).get(6 if n <= 6 else 12) or f"Epcos BR6000-R{6 if n <= 6 else 12}"
    _rff = _FB.item(_mc, "rele_falta_fase") or f"Relé falta de fase trifásico {ped.tensao_v:.0f} V"
    itens = [(f"Painel metálico {Dg['altura']}(A) × {larg}(L) × {Dg['profundidade']}(P) mm – placa de montagem dupla face: capacitores, "
              f"contatoras e chaves NH na frente; reatores atrás; barramento geral no alto atrás em compartimento próprio (forma 2b) – "
              f"{len(gab['colunas'])} coluna(s); ver Painel 2D/3D de montagem", 1, "pç"),
             (f"Controlador de fator de potência {6 if n <= 6 else 12} estágios – {_ctl}", 1, "pç"),
             (f"Relé falta de fase trifásico {ped.tensao_v:.0f} V – {_rff}", 1, "pç"),
             (trc["dj_pri"], 1, "pç"), (trc["dj_sec"], 1, "pç"), ("Disjuntor tripolar 2 A DIN curva C (relé falta de fase)", 1, "pç"),
             (f"Transformador de comando {ped.tensao_v:.0f}/220 V – {trc['Sn']} VA (carga calculada: retenção {trc['S_ret']} VA, "
              f"pior manobra {trc['S_inst']} VA)", 1, "pç"),
             (f"Ventilador {gab['ventilacao']['exaustor']['codigo']} ({gab['ventilacao']['exaustor_m3h']} m³/h c/ filtro, porta traseira) + grelha de entrada",
              gab["ventilacao"]["n_exaustores"], "pç"),
             ("Termostato do painel -B0 35 °C (liga exaustores) e -BT2 55 °C (desliga o banco)", 2, "pç"),
             ("Botoeira de emergência c/ trava Ø22 mm 1NF+1NA", 1, "pç"), ("Sinaleiro LED vermelho Ø22 mm 220 V (estágio ligado)", n, "pç"),
             ("Chave seletora 2 posições Ø22 mm (desligado – automático)", 1, "pç"),
             (djg["texto"] + " (NR-10 10.4.1/10.6.5)", 1, "pç"),
             ("Barreira de policarbonato no compartimento do barramento (IPXXB com porta aberta) – forma de separação 2b", 1, "cj"),
             ("Barramento geral único de cobre estanhado, isolado (termocontrátil), identificado L1/L2/L3", 1, "cj"),
             ("Barra PE de cobre + cordoalhas de aterramento de portas, placa e estrutura (verde-amarelo)", 1, "cj"),
             ("Pino esférico para aterramento temporário no barramento (NR-10 10.4.6)", 3, "pç"),
             ("Indicador de presença de tensão na porta (constatação de ausência de tensão – NR-10 10.13)", 1, "pç"),
             ("Etiqueta de energia incidente (IEEE 1584) + sinalização NR-10 (tensão, choque, arco, acesso restrito)", 1, "cj")]
    if ped.tipo == "sintonizado":
        Imx = max(e["requisitos"]["In"] for e in res["estagios"])
        itens += [(f"TCs de proteção por estágio {next(x for x in NH if x >= Imx)}/5 A", 3 * n, "pç"),
                  ("Chave de aferição de TC", 1, "pç")]
    eletric = ["Reatores (indutores) – fornecimento Electric"]
    if ped.tipo == "sintonizado":
        eletric += ["Multimedidores Embrasul MD4040 – proteção por estágio (1 por estágio)", "CLP de controle e proteção",
                    "Projeto elétrico (diagrama de força e comando)"]
    return dict(itens=itens, eletric=eletric, geral_A=geral, dim=(Dg['altura'], larg, Dg['profundidade']), I_total=It, gabinete=gab,
                disjuntor_geral=djg, trafo_comando=trc)


CONSTRUCOES_SINT = {   # v1.61.0: as 4 combinações da prática Electric (Guilherme, 27–28/12/2026) – fsen/opcoes_sintonizado.py compara
    "padrao": ("Padrão: reator trifásico + capacitor trifásico seco (PPM metalizado, ex. TDK/Epcos série F)", False, "seco"),
    "mono_seco": ("3 reatores monofásicos por ramo + capacitor trifásico seco (PPM, ex. TDK série F 690 V)", True, "seco"),
    "tri_oleo": ("Reator trifásico + capacitor trifásico impregnado em óleo (ex. Inepar/Bree)", False, "oleo"),
    "robusta": ("Robusta (ex. Pirelli): 3 reatores monofásicos de 2 colunas por ramo + capacitor trifásico impregnado em óleo", True, "oleo"),
}


def texto_capacitor(ped):
    """Descrição do dielétrico do capacitor conforme a construção escolhida."""
    if getattr(ped, "capacitor_dieletrico", "seco") == "oleo":
        return ("trifásico em Δ, impregnado em óleo isolante (não PCB, biodegradável), carcaça metálica com dispositivo de "
                "sobrepressão, resistores de descarga – maior capacidade térmica e de sobrecarga, para filtro sintonizado de serviço pesado")
    return ("trifásico em Δ, seco, filme de polipropileno metalizado autorregenerativo (PPM, ex. TDK/Epcos série F), "
            "dispositivo de sobrepressão, resistores de descarga")
