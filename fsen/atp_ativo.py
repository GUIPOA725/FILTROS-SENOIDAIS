"""Estudo de interação em alta frequência – filtro ativo (AHF/SVG) × inversores × transformador, no ATP-EMTP (v1.48.0).

Mesmo método da dupla checagem do filtro senoidal (fsen/atp.py): a plataforma escreve o deck .atp, roda o ATP instalado
(tpbig.exe) em segundo plano, lê o .pl4 e mede. A rede (por fase, 3 fios):

  fonte 13,8 kV ideal referida à BT → transformador (R + L da impedância percentual; capacitância do enrolamento BT à terra)
  → [TC de rede] → barra do QGBT
       ├─ alimentador dos inversores: cabo (R, L) → reator de entrada (opcional) → capacitores X do filtro EMC do inversor
       │   (estrela flutuante) → ponte de diodos de 6 pulsos (diodos tipo 11 com RC) → indutor CC (opcional) →
       │   pré-carga (resistor curto-circuitado por chave temporizada) → capacitor do barramento CC → carga (resistor)
       └─ filtro ativo equivalente (n módulos em paralelo, portadoras em fase = caso conservador): conversor de 2 ou 3 níveis
           (catálogo: topologia por tecnologia) PWM com injeção de sequência zero (TACS), corrente controlada (proporcional +
           antecipação da tensão da barra e da derivada da referência) → L1 → capacitor do filtro de saída com resistor de
           amortecimento (estrela flutuante) → L2 → barra.

A referência do filtro ativo é a parcela harmônica da corrente dos inversores (h = 2…50) tirada de uma rodada com a barra senoidal
e refinada com a rodada COM o filtro (ponto fixo carga ↔ filtro). v1.54.0 (banca H4): isso é um AHF IDEAL – a referência vem de
uma FFT de rodada anterior (o filtro "conhece" a carga em regime), as realimentações não têm o atraso de amostragem/cálculo/TC e a
eficiência na 50ª é PREMISSA (η 95 %): é o LIMITE SUPERIOR de desempenho. O caso de projeto aplica o THDi residual realista
(garantia/típico do fabricante ou literatura) sobre a carga simulada. A rede a montante entra com a Scc informada (0 = infinita).

Dados que os fabricantes NÃO publicam (frequência de chaveamento, L1/C/L2 do filtro de saída do módulo, capacitores EMC
e barramento CC dos inversores, capacitância do trafo) entram como PREMISSAS explícitas, com estudo de sensibilidade, e
vão para a lista de perguntas ao fabricante.
"""
from __future__ import annotations

import dataclasses
import math
import os
from typing import Any, Dict, List, Optional

import numpy as np

from .atp import _f, _no, _ramo, _medidor, _tacs98, _fonte, ler_pl4, rodar_atp, achar_tpbig

FASES = ("A", "B", "C")
DEFAS = {"A": 0.0, "B": -2 * math.pi / 3, "C": 2 * math.pi / 3}


@dataclasses.dataclass
class RedeHF:
    # rede / transformador
    V: float = 380.0                 # V linha
    f1: float = 60.0
    S_tr: float = 2000e3             # VA
    z_pct: float = 6.0
    xr_tr: float = 6.0               # X/R do trafo (premissa típica 1–2,5 MVA); v1.54.0 (banca M1): premissas() usa o MESMO R/X do
    #                                  cálculo de curto (ativo.R_X_TRAFO) – um valor só na plataforma
    scc_mva: float = 0.0             # v1.54.0 (banca H2): Scc da rede no primário (MVA); 0 = barramento infinito
    C_tr: float = 10e-9              # F por fase à terra (enrolamento BT – premissa)
    Rp_tr_fator: float = 40.0        # amortecimento em alta frequência: R em paralelo com a dispersão = fator × X(60 Hz)
    #                                  (modelo usual de trafo em estudos de harmônicas – premissa; 0 = sem)
    # inversores (equivalente agregado de n_drv inversores iguais)
    P_drv: float = 1600e3            # W total no barramento CC
    n_drv: int = 4
    lac_pct: float = 0.0             # reator de entrada em % da base de cada inversor (0 = sem reator)
    ldc_pct: float = 0.0             # indutor CC em % equivalente (0 = sem)
    C_dc_uf_kw: float = 40.0         # µF/kW do barramento CC – v1.48.9: calibrado em barra firme contra a literatura
                                     # (THDi 100 % sem reator, 41 % com 3 %; ondulação ≈ 5 %). 10 µF/kW dava 74 % com reator.
    Cx_uf: float = 3.0               # µF por fase (estrela) do filtro EMC de CADA inversor (premissa)
    cabo_m: float = 30.0
    cabo_L_uh_m: float = 0.25        # por condutor
    cabo_R_mohm_m: float = 0.0754    # 240 mm² Cu
    cabo_par: int = 2                # condutores em paralelo por fase por inversor
    # saída dos inversores (v1.48.0): ponte IGBT 2 níveis SVPWM – mesmo modelo TACS do filtro senoidal (fsen/atp.py) –
    # ligada ao barramento CC real (função de chaveamento: tensão de fase = V(CC−) + S·Vcc; corrente CC = Σ S·i),
    # cabo do motor e motor com capacitâncias à terra (caminho de MODO COMUM até o neutro aterrado do trafo)
    saida_igbt: bool = True
    fsw_inv: float = 2000.0          # Hz – premissa: Danfoss FC102 355–1400 kW 1,5–2 kHz a plena carga (MG16C322 §5.1.11);
    #                                  Schneider ATV600 2,5 ou 4 kHz de fábrica (EAV64318) – confirmar o parâmetro no inversor
    m_inv: float = 1.0               # índice de modulação (SVPWM, até 1,155)
    f_mot: float = 60.0              # Hz na saída (plena carga)
    fp_mot: float = 0.85             # FP do motor (equivalente R-L)
    z_mot_fator: float = 1.0         # correção da impedância do motor para bater a potência pedida
    cabo_mot_m: float = 50.0         # m inversor → motor (premissa)
    cabo_mot_Cpg_nf_m: float = 0.25  # nF/m por condutor à terra (premissa – cabo blindado típico)
    Cwf_mot_nf: float = 30.0         # nF enrolamento → carcaça por motor (premissa)
    Cy_uf: float = 0.1               # µF por fase à terra do filtro EMC de cada inversor (capacitor Y – premissa)
    # filtro ativo (equivalente de n_mod módulos)
    ahf: bool = True
    n_mod: int = 6
    I_mod: float = 150.0
    Vdc_ahf: float = 750.0           # premissa
    fs: float = 20e3                 # premissa (CoePower: parâmetro de fábrica P5, valor não publicado)
    L1_mod: float = 250e-6           # premissas típicas de AHF 150 A
    C_mod: float = 10e-6
    Rd_mod: float = 0.7
    L2_mod: float = 50e-6
    Kp: float = 0.5                  # ganho proporcional do controle de corrente (Ω, agregado) – só no nível "referencia"
    k_corrente: float = 0.25         # nível "completo": Kp = k·L/Ts, L = indutância série do grupo; escala com o nº de módulos. O erro
    #                                  segue z² − z + k: 0,25 = amortecimento crítico, instável acima de 1 (PREMISSA)
    erro_L: float = 0.0              # erro relativo da indutância que o controle supõe (−0,2 = supõe 20 % menos que a real) – PREMISSA
    erro_tc: float = 0.0             # erro de relação do TC da carga (−0,01 = mede 1 % a menos; classe 1 da IEC 61869-2) – PREMISSA
    hmax: int = 50
    # v1.61.0 (estudo CASAN – AHF em rede ressonante): modos de controle que os fabricantes oferecem (confirmar no manual):
    ordens_excluir: List[int] = dataclasses.field(default_factory=list)   # compensação seletiva: ordens que o AHF NÃO injeta
    #                                  (ex.: as próximas da ressonância da rede – Hou 2022, Chen 2017)
    ordens_max: int = 0              # v1.63.0 – nº máximo de ordens compensadas ao mesmo tempo (0 = sem limite). Perfil real do
    #                                  fabricante: CoePower IGBT = 10 linhas de ordem por módulo (AHF User Manual 2504 V1.2,
    #                                  pág. 123 e 137). Ficam as N primeiras ordens características (6k ± 1)
    # v1.63.0 – UM CIRCUITO COMPLETO POR INVERSOR (sem equivalente): alimentador, reator, Cx/Cy de EMC, ponte de diodos,
    # barramento CC, ponte IGBT com portadora própria, cabo do motor em células e motor. O cabo e o motor usam o cadastro do
    # filtro senoidal (dados/catalogo.yaml: cabos_parametros e motor_modelo) – os dois módulos partem dos mesmos dados.
    drv_separados: bool = True       # False = equivalente agregado antigo (só para comparar completo × simplificado)
    drives: List[Dict[str, Any]] = dataclasses.field(default_factory=list)   # um dict por inversor, só com o que difere do padrão:
    #                                  P_w, lac_pct, ldc_pct, cabo_m, cabo_par, cabo_mot_m, fsw, f_mot, port (fração do período da
    #                                  portadora), ang_graus (ângulo da tensão de saída). Vazio = n_drv inversores iguais
    motor_modelo: str = "fcem"       # "fcem": dispersão + força contraeletromotriz (modelo do senoidal); "rl": R-L fixo (antigo)
    comp_vcc: bool = True            # o inversor corrige a modulação pela tensão CC medida (tensão de saída constante)
    tau_vcc_ms: float = 10.0         # v1.64.0 – filtro da tensão CC medida (PREMISSA); 0 = correção instantânea, que faz o barramento
    #                                  oscilar a ~155 Hz: a medição da CASAN não mostra isso (validacao/motores/casan_oscilacao_medida.py)
    cabo_mot_secao_mm2: float = 0.0  # > 0: R, L, Cpg e Cpp do cabo do motor vêm da tabela do senoidal para esta seção
    cabo_mot_par: int = 0            # condutores em paralelo por fase no cabo do motor (0 = o mesmo do alimentador)
    cabo_mot_Cpp_nf_m: float = 0.125 # nF/m fase–fase (tabela do senoidal: Cpp = Cpg/2)
    cabo_mot_secoes: int = 0         # células do cabo do motor (0 = regra do senoidal: 1 a cada 25 m, mínimo 2)
    # v1.63.0 – NÍVEL DO MODELO do filtro ativo / SVG (a escolha é do engenheiro; os níveis anteriores continuam):
    #   "referencia": conversor = fonte de tensão PWM com referência calculada fora do ATP e iterada (o modelo até a v1.62)
    #   "completo":   conversor real (chaves, diodos, barramento CC com malha de tensão, LCL) e controle digital em MODELS
    #                 (fsen/atp_ahf_models.py) – sem iteração externa: a malha fecha dentro da simulação
    modelo_ahf: str = "referencia"
    deteccao: str = "seletiva"       # "seletiva" (DFT por ordem, com avanço de fase) | "banda_larga" (tudo menos a fundamental)
    ordens_ahf: List[int] = dataclasses.field(default_factory=list)   # ordens do seletivo (vazio = ímpares até a ordem efetiva)
    Cdc_ahf_uf_mod: float = 4700.0   # µF de barramento CC por módulo – PREMISSA (nenhum fabricante publica)
    pico_fator: float = 2.0          # corrente de pico admitida / (√2 · nominal) – PREMISSA (GRIDCON declara 2×)
    q_var_ref: float = 0.0           # var fixos injetados (SVG; + = capacitivo), além da compensação do reativo da carga
    ki_malha: float = 0.3            # ganho do integrador por ordem em malha fechada (por ciclo) – PREMISSA
    f_malha_vcc: float = 15.0        # Hz – banda da malha de tensão CC – PREMISSA
    R_pre_ahf: float = 0.5           # Ω – pré-carga do barramento (acelerada: só encurta a simulação)
    Ron_ahf: float = 1e-3               # Ω por chave da ponte (condução; PREMISSA) – também exigido pelo ATP entre chaves
    t_morto_us: float = 2.0          # µs – tempo morto da ponte (PREMISSA: 2 µs IGBT; usar 0,5 µs em SiC)
    comp_morto: float = 0.8          # parcela do tempo morto que o controle compensa (PREMISSA)
    v_cond: float = 1.5              # V – queda de condução por fase da ponte (PREMISSA)
    Cy_ahf_uf: float = 0.0           # µF por módulo do ponto médio CC à terra (EMC do filtro) – sem dado: 0
    f_max_hz: float = 0.0            # v1.63.0 – limite de compensação em FREQUÊNCIA (Hz); 0 = vale só hmax. Fabricantes limitam em Hz,
    #                                  não em ordem: GRIDCON ACF "1st .. 51st harmonic (50 Hz) // 1st .. 41st harmonic (60 Hz)" (folheto
    #                                  F0327500, dados técnicos) = ~2,5 kHz. A ordem efetiva é h_ef = mín(hmax, f_max_hz / f1)
    ordens_tensao: List[int] = dataclasses.field(default_factory=list)   # v1.63.0 – modo por ordem: nas ordens desta lista o AHF
    #                                  trabalha por TENSÃO (absorve g_tensao_s·Vh e NÃO cancela a corrente da carga); nas demais,
    #                                  por CORRENTE. Lista vazia + g_tensao_s > 0 = comportamento antigo (os dois em todas as ordens)
    malha: str = "aberta"            # v1.63.0 – "aberta": TC no lado da carga (referência = corrente da carga, o erro de fase do
    #                                  conversor fica no resultado); "fechada": TC no lado da rede (a referência é corrigida pelo
    #                                  resíduo da corrente da rede a cada iteração – representação quase-estática da malha: se a
    #                                  correção não converge, a malha real seria instável naquela ordem)
    derating_ordem: Dict[int, float] = dataclasses.field(default_factory=dict)   # v1.63.0 – {ordem inicial: fração da corrente
    #                                  nominal disponível daquela ordem em diante} (curva do fabricante); vazio = sem redução
    g_tensao_s: float = 0.0          # modo "resistor harmônico" (detecção da tensão, Akagi): além da carga, absorve g·Vh da barra
    #                                  (S por fase) em cada ordem compensada – amortece a ressonância e a distorção de fundo
    # v1.53.0 – modelo do conversor SiC mais próximo do real (gestao/analises/2026-12-24_ATP_SiC_AHF_literatura.md):
    digital: bool = True             # referência amostrada e retida (ZOH) na taxa de amostragem; False = referência contínua ideal
    fsa_fator: float = 2.0           # amostragem = fator × fs (2 = atualização dupla, usual – PREMISSA; o fabricante não publica)
    eta_comp: float = 0.95           # eficiência de compensação na maior ordem (hmax) – define o erro de fase residual depois da
    #                                  compensação do atraso digital: |1 − e^(−jε)| = 1 − η (PREMISSA: fabricantes de AHF SiC declaram
    #                                  > 95 % até a 51ª; o atraso bruto de 1,5 amostra sem compensação deixaria 35–69 % na 50ª)
    niveis: int = 3                  # 3 = NPC/T-type, PWM de portadoras empilhadas (padrão, SiC e IGBT – decisão 29/12/2026); 2 = ponte 2 níveis
    grupos: int = 1                  # 1 = portadoras em fase (lado da segurança); 2 = dois grupos de módulos com portadoras a 180°
    # v1.64.0 – módulos em paralelo (só com grupos > 1, nível "completo"); ver atp_ahf_models.corrente_carga_modulo
    paralelo: str = "ideal"          # ideal | independente (IGBT: cada módulo lê o TC e decide sozinho) | mestre_can (SiC)
    # amortecimento ativo: cada módulo absorve corrente proporcional à tensão da barra acima de f_amort_hz (resistor virtual que
    # amortece C do LCL × L2 + rede). S por módulo de 150 A; 0 = sem. PREMISSA: o fabricante não publica o método.
    g_amort_s: float = 0.0
    f_amort_hz: float = 1000.0
    # fração da corrente estimada da carga que o filtro compensa (nível "completo"). Com TC na rede e módulos independentes, 1,0 deixa a
    # divisão entre módulos sem força de retorno (cada um repete a própria corrente); o fabricante manda reduzir. 0,95 é PREMISSA.
    taxa_comp: float = 1.0
    # indutância de L1 e L2 no ponto de carga ÷ indutância de pequeno sinal (1,0 = constante, o padrão). HIPÓTESE medida de fora: na
    # unidade IGBT de 150 A o pico de ressonância sobe de 3,75 kHz (sem carga) para 6,25 kHz (144 A) → 0,23 se L1 e L2 caem juntos.
    # Não há dado do fabricante; usar só como sensibilidade (faixa), nunca como resultado único. BASE_MODELO_AHF_SVG.md, seção 5A.
    k_ind_carga: float = 1.0
    tc_lado: str = "rede"            # rede | carga: só muda o resultado com grupos > 1 e paralelo diferente de "ideal"
    comp_harm: bool = True           # compensa as harmônicas da carga (AHF)
    comp_reativo: bool = False       # compensa a corrente reativa fundamental da carga (SVG, ou AHF com correção de FP)
    # v1.53.0 – rede em alta frequência
    cabo_ahf_R: float = 0.0          # Ω por fase (60 Hz) do(s) alimentador(es) QGBT → painel do filtro em paralelo (cálculo elétrico)
    cabo_ahf_L: float = 0.0          # H por fase
    cabo_ahf_C: float = 0.0          # F por fase (equivalente estrela, total do alimentador)
    paineis_ahf: List[int] = dataclasses.field(default_factory=list)   # v1.64.0 – módulos por painel, cada painel com o seu alimentador
    #                                  (ex.: [4, 4] com grupos = 8). Vazio = um alimentador para todos. R, L e C acima são do conjunto
    dft_reduzida: Optional[bool] = None   # memória da DFT por blocos (atp_ahf_models.dizimacao): None = só quando não couber no MODELS
    cabo_C_nf_m: float = 0.3         # nF/m por condutor (cabos unipolares 0,6/1 kV XLPE em trifólio, equivalente estrela) – PREMISSA
    k_pel: float = 0.0               # R(fs)/R(60 Hz) dos cabos (efeito pelicular e de proximidade); 0 = R constante (lado da segurança)
    f_pel: float = 0.0               # Hz – canto da célula de Foster ajustada para R(3 kHz) e R(fs) da IEC 60287-1-1
    # v1.64.0 – transformador pronto do ATP (TRANSFORMER saturável, 3 unidades) preenchido com a placa; só com a lista `trafos`
    trafo_modelo: str = "rl"         # "rl" (dispersão R-L por fase referida à BT) | "nativo" (componente do ATP/ATPDraw, MT na tensão real)
    trafo_lig: str = "Dyn"           # Dyn | YNd | YNyn | Dd (fsen/trafo_atp.LIGACOES)
    trafo_io_pct: float = 1.3        # % corrente a vazio (PREMISSA; por trafo: "io_pct")
    trafo_po_w_kva: float = 1.55     # W/kVA de perdas a vazio (PREMISSA; por trafo: "po_w")
    # capacitâncias que faltavam (PREMISSA de ordem de grandeza: o ensaio do trafo e os catálogos do painel substituem)
    C_tr_ab: float = 1e-9            # F – entre alta e baixa, por trafo (só no modelo nativo, onde existe a MT real)
    C_barra_nf: float = 0.0          # nF por fase à terra do barramento e dos disjuntores do QGBT, no nó da barra
    C_tr_serie: float = 1e-9         # F – capacitância série equivalente do enrolamento do trafo (ressonância própria ~ MHz) – PREMISSA
    # rodada auxiliar "barra senoidal" (estimativa inicial da referência): trafo em curto e fonte = tensão da barra
    trafo_curto: bool = False
    fonte_amp: float = 1.0
    fonte_fase_graus: float = 0.0
    # v1.48.5: tensão harmônica de FUNDO da rede {h: % da tensão de fase} na fonte (antes do trafo). Vazio = rede senoidal.
    # Vem da medição (só se aprovada na trava), descontada a contribuição da própria carga (IEC/TR 61000-3-6, somatório α).
    v_fundo: Dict[int, float] = dataclasses.field(default_factory=dict)
    # v1.49.7 (REQ-ATV-010): carga MEDIDA (cargas mistas, medição no secundário do trafo) no lugar dos inversores:
    # fundamental = R-L equivalente (P, Q medidos) + fontes de corrente harmônicas {h: (A ef., ângulo° seno, fase A)}
    carga_med: Dict[int, Any] = dataclasses.field(default_factory=dict)
    P_med_w: float = 0.0
    Q_med_var: float = 0.0
    # v1.60.0 (estudo CASAN, passivo × ativo): rede desequilibrada, capacitância da MT e filtro passivo sintonizado
    # Auditoria de 29/12/2026 (REQ-SIM-042/043): V é a tensão A VAZIO na barra (o que a fonte entrega); a base da impedância do trafo e
    # dos reatores do inversor é a tensão NOMINAL do enrolamento de BT. Com derivação no primário as duas diferem:
    # V = V_nom_bt / (1 + derivação %/100) com a MT na nominal. V_nom_bt = 0 mantém V como base (casos sem derivação).
    V_nom_bt: float = 0.0            # V de linha nominal do secundário do trafo (base de z %, lac % e ldc %)
    deseq_pct: float = 0.0           # sequência negativa da tensão da rede, % da positiva (medida a vazio; 0 = rede equilibrada)
    deseq_graus: float = 0.0         # ângulo da sequência negativa em relação à positiva, na fase A
    fase_tr: Dict[str, float] = dataclasses.field(default_factory=dict)   # multiplicador da impedância trafo→barra por fase
    #                                  ({"A": 1.3} = fase A com 30 % mais impedância – ex.: condutores em paralelo desligados)
    C_mt_nf: float = 0.0             # nF por fase à terra no lado de MT (cabos/rede da concessionária) – exige scc_mva > 0:
    #                                  a Scc fica antes do nó de MT e a capacitância é referida à BT por (V_mt/V)²
    V_mt: float = 23100.0            # V linha do primário (só para referir C_mt_nf)
    R_mt_fator: float = 0.0          # amortecimento da MT: R em paralelo com a Scc = fator × X(60 Hz); 0 = sem
    xr_rede: float = 10.0            # X/R da rede a montante (10 = RQ = 0,1·XQ da IEC 60909-0, como antes)
    serie_R: float = 0.0             # Ω por fase em série com o trafo (cabos trafo → barra, equivalente dos paralelos)
    serie_L: float = 0.0             # H por fase (idem) – fase_tr multiplica trafo + série
    passivo: List[Dict[str, float]] = dataclasses.field(default_factory=list)
    trafos: List[Dict[str, float]] = dataclasses.field(default_factory=list)
    #                                  v1.62.0 (Guilherme 28/12/2026: "sempre representar os trafos sem fazer equivalente"): um item
    #                                  por transformador em paralelo – {"kva", "r_pct", "x_pct", "cabo_R" Ω, "cabo_L" H (cabos do
    #                                  secundário até o ponto comum), "C_tr" F opcional}. Com a lista, o deck tem um ramo por trafo
    #                                  (dispersão, amortecimento, capacitâncias e cabos próprios); serie_R/serie_L passam a ser só
    #                                  o trecho comum (ponto comum → barra). Sem a lista vale o trafo único S_tr/z_pct/xr_tr.
    #                                  ramos sintonizados na barra: {"kvar": Q efetivo a V e f1 (total do ramo), "h": sintonia,
    #                                  "q": fator de qualidade do reator (X_L(h)/R), "n": estágios iguais em paralelo}
    #                                  v1.61.0: "tipo": "passa_alta" = filtro amortecido de 2ª ordem (IEEE 1531-2020): C em série
    #                                  com L ∥ R, R = q·Xn (Xn = XL(h) = Xc/h; q típico 0,5–2)

    # ---------------------------------------------------------------- derivados
    @property
    def w1(self):
        return 2 * math.pi * self.f1

    @property
    def Vb(self):
        """Tensão de linha que serve de base às impedâncias em % (nominal do secundário do trafo)."""
        return self.V_nom_bt or self.V

    def trafo_RL(self):
        """R (Ω) e L (H) por fase do trafo + rede a montante referida à BT (v1.54.0, banca H2: Scc finita somada em série,
        RQ = 0,1·XQ como no cálculo de curto – IEC 60909-0)."""
        R, X = self._trafo_RX()
        if self.scc_mva:
            XQ = self.V ** 2 / (self.scc_mva * 1e6)
            X, R = X + XQ, R + XQ / self.xr_rede
        return R, X / self.w1

    def trafo_ramos(self):
        """Com `trafos`: lista de (R, L, cabo_R, cabo_L, C_tr) por transformador, referidos à BT; senão lista vazia."""
        out = []
        for t in self.trafos or []:
            Zb = self.Vb ** 2 / (float(t["kva"]) * 1e3)
            out.append((float(t["r_pct"]) / 100 * Zb, float(t["x_pct"]) / 100 * Zb / self.w1, float(t.get("cabo_R", 0.0)),
                        float(t.get("cabo_L", 0.0)), float(t.get("C_tr", self.C_tr)) + float(t.get("cabo_C", 0.0)) / 2))
        return out

    def cabo_fator(self, j, fase):
        """v1.64.0 (REQ-SIM-046) – condutores realmente ligados por fase nos cabos do transformador j (0, 1, …): com
        `cabo_n` (condutores por fase de projeto) e `cabo_n_fase` {fase: ligados}, R e L do cabo naquela fase ficam multiplicados
        por cabo_n / ligados (condutores iguais em paralelo; o acoplamento entre eles não muda – PREMISSA). Sem os campos: 1."""
        t = (self.trafos or [])[j] if j < len(self.trafos or []) else {}
        n, lig = float(t.get("cabo_n", 0) or 0), float((t.get("cabo_n_fase") or {}).get(fase, 0) or 0)
        return n / lig if n > 0 and lig > 0 else 1.0

    def com_z(self, z_pct):
        """Cópia com outra impedância de trafo. Com `trafos` (um ramo por trafo) escala R e X de cada um: o deck lê a lista, não z_pct."""
        k = z_pct / self.z_pct
        return dataclasses.replace(self, z_pct=z_pct, trafos=[dict(t, r_pct=float(t["r_pct"]) * k, x_pct=float(t["x_pct"]) * k) for t in self.trafos or []])

    def _trafo_RX(self):
        """R e X (Ω, 60 Hz) do(s) transformador(es) vistos da barra, sem a rede a montante. Com `trafos`, é o paralelo dos
        ramos (trafo + cabos de cada um) – só para as contas analíticas; o deck do ATP tem os ramos separados."""
        ramos = self.trafo_ramos()
        if ramos:
            z = 1 / sum(1 / complex(R + cR, (L + cL) * self.w1) for R, L, cR, cL, _c in ramos)
            return z.real, z.imag
        Zb = self.Vb ** 2 / self.S_tr
        Z = self.z_pct / 100 * Zb
        X = Z * self.xr_tr / math.sqrt(1 + self.xr_tr ** 2)
        return X / self.xr_tr, X

    def mt_split(self):
        """Com C_mt_nf: (R, L) da rede a montante (Scc) e (R, L) só do trafo, referidos à BT; senão None."""
        if not (self.C_mt_nf and self.scc_mva):
            return None
        R, X = self._trafo_RX()
        XQ = self.V ** 2 / (self.scc_mva * 1e6)
        return (XQ / self.xr_rede, XQ / self.w1), (R, X / self.w1)

    def C_mt_bt(self):
        """Capacitância de MT por fase referida à BT (F)."""
        return self.C_mt_nf * 1e-9 * (self.V_mt / self.V) ** 2

    def passivo_RLC(self, ramo):
        """R, L, C por fase (estrela) de um ramo sintonizado: Q efetivo = V²/(Xc − XL) a f1, XL = Xc/h², R = XL·h/q."""
        Q = float(ramo["kvar"]) * 1e3
        h = float(ramo["h"])
        Xef = self.V ** 2 / Q
        Xc = Xef * h * h / (h * h - 1)
        XL = Xc / (h * h)
        q = float(ramo.get("q", 50.0))
        return XL * h / q, XL / self.w1, 1 / (self.w1 * Xc)

    def isc(self):
        """Corrente de curto (A) na barra, sem fator c (a da razão Isc/IL da IEEE 519) – trafo + rede."""
        R, L = self.trafo_RL()
        return self.V / (math.sqrt(3) * math.hypot(R, L * self.w1))

    def lista_drives(self):
        """Um dict por circuito de inversor do deck. Agregado (antigo): um só circuito com n = n_drv."""
        if not self.drv_separados:
            return [dict(s="", n=int(self.n_drv), P=self.P_drv, lac_pct=self.lac_pct, ldc_pct=self.ldc_pct, cabo_m=self.cabo_m,
                         cabo_par=self.cabo_par, cabo_mot_m=self.cabo_mot_m, fsw=self.fsw_inv, f_mot=self.f_mot, port=0.0, ang=0.0)]
        n = len(self.drives) or int(self.n_drv)
        if n > 9:
            raise ValueError("Até 9 inversores separados por deck (nomes de nó de 6 caracteres)")
        # portadoras e ângulos de saída de inversores independentes não são sincronizados: defasagens fixas e desiguais (PREMISSA)
        PORT = (0.0, 0.31, 0.58, 0.83, 0.17, 0.44, 0.71, 0.93, 0.25)
        out = []
        for i in range(n):
            e = self.drives[i] if self.drives else {}
            out.append(dict(s=str(i + 1), n=1, P=float(e.get("P_w", self.P_drv / n)), lac_pct=float(e.get("lac_pct", self.lac_pct)),
                            ldc_pct=float(e.get("ldc_pct", self.ldc_pct)), cabo_m=float(e.get("cabo_m", self.cabo_m)),
                            cabo_par=int(e.get("cabo_par", self.cabo_par)), cabo_mot_m=float(e.get("cabo_mot_m", self.cabo_mot_m)),
                            fsw=float(e.get("fsw", self.fsw_inv)), f_mot=float(e.get("f_mot", self.f_mot)),
                            port=float(e.get("port", PORT[i])), ang=math.radians(float(e.get("ang_graus", 360.0 * PORT[i])))))
        return out

    def cabo_motor(self, d):
        """Células do cabo do motor do circuito d: (n, R, L, Cpg, Cpp) POR CÉLULA, já com os paralelos (e as n unidades do agregado)."""
        par = (self.cabo_mot_par or d["cabo_par"]) * d["n"]
        R, L, Cpg, Cpp = self.cabo_R_mohm_m, self.cabo_L_uh_m, self.cabo_mot_Cpg_nf_m, self.cabo_mot_Cpp_nf_m
        if self.cabo_mot_secao_mm2:
            tab = {int(k): v for k, v in _cat_senoidal().get("cabos_parametros", {}).items()}
            if tab:
                R, Lm_, Cg, Cp = tab[min(tab, key=lambda x: abs(x - self.cabo_mot_secao_mm2))]     # Ω/km, mH/km, nF/km, nF/km
                L, Cpg, Cpp = Lm_ * 1e3, Cg / 1e3, Cp / 1e3                                       # µH/m, nF/m, nF/m
        m = d["cabo_mot_m"]
        n = self.cabo_mot_secoes or int(min(20, max(2, math.ceil(m / 25))))
        return n, R * 1e-3 * m / par / n, L * 1e-6 * m / par / n, Cpg * 1e-9 * m * par / n, Cpp * 1e-9 * m * par / n

    def motor_fcem(self, d):
        """Motor do circuito d pelo modelo do senoidal: Rm + Lm de dispersão (pu do cadastro) e f.c.e.m. por Norton.
        Devolve (Rm, Lm, |iN| pico, ângulo de iN em rad, Vp de fase pico) para absorver P com FP fp_mot na tensão Vp."""
        mm = _cat_senoidal().get("motor_modelo", {})
        wm = 2 * math.pi * d["f_mot"]
        Vp = self.m_inv * 1.31 * self.V / 2
        Ip = d["P"] / (1.5 * Vp * self.fp_mot) / self.z_mot_fator
        Zb = Vp / Ip
        Rm, Lm = float(mm.get("r_pu", 0.012)) * Zb, float(mm.get("l_disp_pu", 0.15)) * Zb / wm
        Z = complex(Rm, wm * Lm)
        E = Vp - Z * Ip * complex(self.fp_mot, -math.sqrt(1 - self.fp_mot ** 2))
        iN = E / Z
        return Rm, Lm, abs(iN), math.atan2(iN.imag, iN.real), Vp

    def motor_RL(self):
        """Motor equivalente R-L (por fase, estrela) que absorve P_drv com Vcc ≈ 1,31·V e modulação m_inv."""
        Vp = self.m_inv * 1.31 * self.V / 2
        Z = 1.5 * Vp ** 2 * self.fp_mot / self.P_drv * self.z_mot_fator
        return Z * self.fp_mot, Z * math.sqrt(1 - self.fp_mot ** 2) / (2 * math.pi * self.f_mot)

    @property
    def h_ef(self):
        """Maior ordem que o controle compensa: hmax limitado pela faixa em frequência do equipamento (f_max_hz)."""
        if self.f_max_hz:
            return max(1, min(int(self.hmax), int(self.f_max_hz / self.f1 + 1e-6)))
        return int(self.hmax)

    def lim_ordem(self, h):
        """Corrente eficaz máxima (A) que o equipamento entrega na ordem h (curva de redução do fabricante); None = sem limite."""
        d = self.derating_ordem or {}
        ks = [k for k in d if int(k) <= h]
        if not ks:
            return None
        return float(d[max(ks, key=int)]) * self.n_mod * self.I_mod

    @property
    def fsa(self):
        return self.fs * self.fsa_fator

    def td_res(self):
        """Atraso residual equivalente (s) depois da compensação do atraso digital, calibrado por eta_comp na ordem hmax."""
        e = 2 * math.asin(min(max(1 - self.eta_comp, 0.0), 1.0) / 2)
        return e / (self.hmax * self.w1)

    def lcl(self):
        n = self.n_mod
        k = self.k_ind_carga
        return self.L1_mod * k / n, self.C_mod * n, self.Rd_mod / n, self.L2_mod * k / n

    def f_res_lcl(self, com_rede=True):
        L1, C, _r, L2 = self.lcl()
        if com_rede:
            L2 = L2 + self.trafo_RL()[1]
        Lp = L1 * L2 / (L1 + L2)
        return 1 / (2 * math.pi * math.sqrt(Lp * C))


# ----------------------------------------------------------------------------------------------- deck
_CAT_SEN = None


def _cat_senoidal():
    """Cadastro do filtro senoidal (tabela de cabos e modelo de motor) – a mesma fonte de dados dos dois módulos."""
    global _CAT_SEN
    if _CAT_SEN is None:
        try:
            from .dimensionamento import carregar_catalogo
            _CAT_SEN = carregar_catalogo()
        except Exception:
            _CAT_SEN = {}
    return _CAT_SEN


def _sg(x):
    return f"{'+' if x >= 0 else '-'}{abs(x):.8f}"


def _foster(R, L, k_pel, fs, f_pel):
    """R1, L1 da célula (R1 ∥ L1) que dá R(fs) = k_pel·R e canto em f_pel (ajuste de 2 pontos à IEC 60287-1-1)."""
    if not f_pel:
        return (k_pel - 1) * R, 0.2 * L
    x2 = (fs / f_pel) ** 2
    R1 = (k_pel - 1) * R * (1 + x2) / x2
    return R1, min(R1 / (2 * math.pi * f_pel), 0.5 * L)


def paineis_ahf(r) -> List[int]:
    """Painel (0, 1, …) de cada grupo simulado do filtro ativo."""
    G, p = max(1, int(r.grupos)), [int(x) for x in (getattr(r, "paineis_ahf", None) or []) if int(x) > 0]
    if not p or r.cabo_ahf_L <= 0:
        return [0] * G
    if sum(p) != G:
        raise ValueError(f"paineis_ahf {p} não soma os {G} módulos simulados")
    return [i for i, n in enumerate(p) for _ in range(n)]


def no_painel(p) -> str:
    return "XB" + (str(p) if p else "")


def _cabo_hf(n1, n2, R, L, C, k_pel, fs, w1, ramo, f_pel=0.0, meio=""):
    """v1.53.0 – cabo em π: C/2 – (R0 + L0 + (R1 ∥ L1)) – C/2. Com k_pel > 0 a resistência sobe de R0 (60 Hz) para ≈ k_pel·R0 em
    fs (efeito pelicular/proximidade): a indutância interna (≈ 20 % de L) fica em paralelo com R1 = (k_pel − 1)·R0. Devolve linhas."""
    out = []
    if C > 0:
        out.append(ramo(n1, "", R=0.01, C=C / 2))
    if k_pel and k_pel > 1 and R > 0:
        R1, L1 = _foster(R, L, k_pel, fs, f_pel)
        mid = (meio or n2[:-1]) + "S" + n2[-1]                        # nó do meio com a fase no fim (trifásico no ATPDraw)
        out.append(ramo(n1, mid, R=max(R, 1e-6), L=L - L1))
        out.append(ramo(mid, n2, L=L1))
        out.append(ramo(mid, n2, R=R1))
    else:
        out.append(ramo(n1, n2, R=max(R, 1e-6), L=L))
    if C > 0:
        out.append(ramo(n2, "", R=0.01, C=C / 2))
    return out


def Z_cabo(R, L, C, k_pel, w, fs=40e3, f_pel=0.0):
    """Impedância série do cabo (mesmo modelo do deck) – a capacitância entra à parte (π)."""
    if k_pel and k_pel > 1 and R > 0:
        R1, L1 = _foster(R, L, k_pel, fs, f_pel)
        return R + 1j * w * (L - L1) + 1 / (1 / R1 + 1 / (1j * w * L1))
    return R + 1j * w * L


def _num(x, d=6):
    s = f"{x:.{d}f}"
    return s if x >= 0 else f"({s})"


def gerar_deck(r: RedeHF, ref: Optional[Dict[str, List]] = None, titulo="FSEN AHF HF", tmax=0.15, dt=2e-7,
               iplot=5, t_pre=0.02, t_ahf=0.05, rampa=0.02, varredura=None) -> Dict[str, Any]:
    """ref: {fase: [(h, amp, fase_rad), ...]} – corrente que o AHF deve INJETAR na barra (seno, referência TIMEX): i_rede = i_carga − i_AHF."""
    L = []
    a = L.append
    med = bool(r.carga_med)
    if med:                                        # carga medida: sem inversores (sem EMC, IGBT nem barramento CC)
        r = dataclasses.replace(r, Cx_uf=0.0, Cy_uf=0.0, saida_igbt=False)
    import unicodedata
    asc = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    a("BEGIN NEW DATA CASE")
    a(asc(f"C {titulo}")[:80])
    from .versao import assinatura as _assin
    a(asc("C " + _assin(curta=True))[:80])
    a(asc(f"C fs AHF = {r.fs:.0f} Hz, n_mod = {r.n_mod}, Lac = {r.lac_pct:g} %, Cx = {r.Cx_uf:g} uF/inv")[:80])
    a("C  dT  >< Tmax >< Xopt >< Copt ><Epsiln>")
    a(_f(dt, 8) + _f(tmax, 8) + _f(0, 8) + _f(0, 8) + "  1.E-12")      # EPSILN igual ao que o ATPDraw grava: sem isso o caso com filtro ativo não fecha ponto a ponto (REQ-SIM-048)
    a(f"{999999:8d}{iplot:8d}{0:8d}{0:8d}{1:8d}{0:8d}{0:8d}{1:8d}{0:8d}")
    vz = bool(varredura)                         # v1.53.0: varredura de impedância (rede linear, fonte em curto, injeção na barra)
    usa_ahf = bool(r.ahf and ref) and not vz
    ahf_c = bool(r.ahf) and r.modelo_ahf == "completo" and not vz     # conversor real + controle em MODELS
    if ahf_c:
        usa_ahf = False
        from . import atp_ahf_models as _AM
    igbt = bool(r.saida_igbt) and not vz
    drvs = r.lista_drives()
    fcem = igbt and r.motor_modelo == "fcem"
    if usa_ahf or igbt or ahf_c:
        a("TACS HYBRID")
        a(_tacs98("TH", "TIMEX+" + f"{dt / 2:.4E}"))
    # saídas do MODELS comandam as chaves da ponte diretamente (sem fonte TACS tipo 27): é como o ATPDraw grava o MODEL dele (REQ-SIM-048)
    if igbt:
        # inversores dos motores: SVPWM regular simétrica (mesma lei de fsen/atp.py), partida em rampa após a pré-carga.
        # v1.63.0: um modulador por inversor (portadora, ângulo e frequência próprios)
        a(_tacs98("MV0", f"(TIMEX-{t_pre + 0.005:.4f})/0.0100"))
        a(_tacs98("MV1", "(MV0+ABS(MV0))/2"))
        a(_tacs98("MVR", "(MV1+1-ABS(MV1-1))/2"))
        a(_tacs98("EN", f"TIMEX .GT. {t_pre + 0.004:.4f}"))     # pulsos liberados após a pré-carga
        for d in drvs:
            s_, po = d["s"], d["port"]
            wm = 2 * math.pi * d["f_mot"]
            a(_tacs98("FSV" + s_, f"{d['fsw']:.6f}"))
            a(_tacs98("TKV" + s_, f"TRUNC(TH*FSV{s_}+{po:.4f})"))
            a(_tacs98("TCV" + s_, f"(TKV{s_}{0.5 - po:+.4f})/FSV{s_}"))
            a(_tacs98("FRV" + s_, f"TH*FSV{s_}+{po:.4f}-TKV{s_}"))
            a(_tacs98("TRV" + s_, f"ABS(2*FRV{s_}-1)*2-1"))
            if fcem:
                Rm_, Lm_, iN, aN, Vp_m = r.motor_fcem(d)
            if fcem and r.comp_vcc:
                # tensão de saída constante: a modulação é corrigida pela tensão CC medida (como o inversor real faz)
                a(f"90DCQ{s_}")
                a(f"90DCN{s_}")
                a(_tacs98("VDC" + s_, f"DCQ{s_}-DCN{s_}"))
                v0 = 0.7 * 1.35 * r.V
                vm = "VDC" + s_
                if r.tau_vcc_ms > 0:                           # 1ª ordem: bloco 1/(1 + tau·s) do TACS (LO_PASS no ATPDraw)
                    a(f" 1VDF{s_:<5s}+VDC{s_:<3s}".ljust(50) + "    1.")
                    a("        1.        0.")
                    a("        1." + f"{r.tau_vcc_ms / 1e3:10.6f}")
                    vm = "VDF" + s_
                a(_tacs98("VDX" + s_, f"({vm}+{v0:.1f}+ABS({vm}-{v0:.1f}))/2"))
                amp = f"MVR*{2 * Vp_m:.3f}/VDX{s_}"
            else:
                amp = f"MVR*{r.m_inv:.5f}"
            for k in FASES:
                a(_tacs98(f"U{k}{s_}", f"{amp}*SIN({wm:.6f}*TCV{s_}{_sg(DEFAS[k] + d['ang'])})"))
            a(_tacs98("UXAB" + s_, f"(UA{s_}+UB{s_}+ABS(UA{s_}-UB{s_}))/2"))
            a(_tacs98("UX" + s_, f"(UXAB{s_}+UC{s_}+ABS(UXAB{s_}-UC{s_}))/2"))
            a(_tacs98("UNAB" + s_, f"(UA{s_}+UB{s_}-ABS(UA{s_}-UB{s_}))/2"))
            a(_tacs98("UN" + s_, f"(UNAB{s_}+UC{s_}-ABS(UNAB{s_}-UC{s_}))/2"))
            a(_tacs98("ZU" + s_, f"(UX{s_}+UN{s_})/2"))
            for k in FASES:
                a(_tacs98(f"W{k}{s_}", f"U{k}{s_}-ZU{s_}"))
                a(_tacs98(f"H{k}{s_}", f"EN*(W{k}{s_} .GT. TRV{s_})"))         # IGBT superior
                a(_tacs98(f"HN{k}{s_}", f"EN*(1-(W{k}{s_} .GT. TRV{s_}))"))    # IGBT inferior (complementar)
                if fcem:                                                       # f.c.e.m. do motor (Norton), na mesma rampa
                    a(_tacs98(f"EM{s_}{k}", f"MVR*{iN:.4f}*SIN({wm:.6f}*TIMEX{_sg(aN + DEFAS[k] + d['ang'])})"))
    if usa_ahf:
        L1, Cf, Rd, L2 = r.lcl()
        G = max(1, int(r.grupos))
        for k in FASES:
            a(f"90BUS{k}")
        for g in range(G):
            sg = "" if g == 0 else str(g)
            for k in FASES:
                a(f"91IM{sg}{k}")
        a(_tacs98("FS", f"{r.fs:.6f}"))
        a(_tacs98("RM0", f"(TIMEX-{t_ahf:.4f})/{rampa:.4f}"))
        a(_tacs98("RM1", "(RM0+ABS(RM0))/2"))                  # máx(0, ·)
        a(_tacs98("RMP", "(RM1+1-ABS(RM1-1))/2"))               # mín(1, ·)
        if r.digital:
            # v1.53.0: controle digital – a referência é calculada nos instantes de amostragem e retida (ZOH) até a próxima
            # amostra; o atraso médio do ZOH (½ amostra) + cálculo/PWM é compensado pelo controle do fabricante, sobrando o
            # erro de fase residual td_res (calibrado pela eficiência de compensação declarada)
            a(_tacs98("FSA", f"{r.fsa:.6f}"))
            a(_tacs98("TQ", "TRUNC(TH*FSA)/FSA"))
            tvar, adv = "TQ", 0.5 / r.fsa - r.td_res()
        else:
            tvar, adv = "TIMEX", 0.0
        for k in FASES:
            prev_r = prev_d = None
            for j, (h, amp, ph) in enumerate(ref[k]):
                wh = h * r.w1
                nr, nd = f"R{k}{j:02d}", f"D{k}{j:02d}"
                phx = ph + wh * adv
                a(_tacs98(nr, (prev_r + "+" if prev_r else "") + f"{_num(amp, 4)}*SIN({wh:.5f}*{tvar}+{_num(phx, 6)})"))
                a(_tacs98(nd, (prev_d + "+" if prev_d else "") + f"{_num(amp * wh, 2)}*COS({wh:.5f}*{tvar}+{_num(phx, 6)})"))
                prev_r, prev_d = nr, nd
            # v1.60.1: referência vazia (AHF ligado sem injeção: comp_harm=False e sem reativo) → IR = DR = 0
            # (antes escrevia "RMP*None" e o ATP abortava o deck)
            a(_tacs98(f"IR{k}", f"RMP*{prev_r}" if prev_r else "0.0*RMP"))
            a(_tacs98(f"DR{k}", f"RMP*{prev_d}" if prev_d else "0.0*RMP"))
        vd2 = f"{r.Vdc_ahf / 2:.3f}"
        for g in range(G):
            sg = "" if g == 0 else str(g)
            # portadora do grupo (defasada de g/G do período: intercalação); 3 níveis: duas portadoras empilhadas (PD-PWM)
            a(_tacs98(f"FR{sg}", f"TH*FS+{g / G:.4f}-TRUNC(TH*FS+{g / G:.4f})"))
            a(_tacs98(f"TRI{sg}", f"ABS(2*FR{sg}-1)*2-1"))
            if r.niveis == 3:
                a(_tacs98(f"TU{sg}", f"(TRI{sg}+1)/2"))
                a(_tacs98(f"TL{sg}", f"(TRI{sg}-1)/2"))
            L1g, Kpg = L1 * G, r.Kp * G               # cada grupo: n/G módulos, metade da referência
            for k in FASES:
                # tensão de referência do conversor: barra + L1·di/dt + Kp·erro
                a(_tacs98(f"VR{k}{sg}", f"BUS{k}+{L1g:.6E}*DR{k}/{G}+{Kpg:.4f}*(IR{k}/{G}-IM{sg}{k})"))
                a(_tacs98(f"M{k}{sg}", f"VR{k}{sg}/{r.Vdc_ahf / 2:.3f}"))
            a(_tacs98(f"MXAB{sg}", f"(MA{sg}+MB{sg}+ABS(MA{sg}-MB{sg}))/2"))
            a(_tacs98(f"MX{sg}", f"(MXAB{sg}+MC{sg}+ABS(MXAB{sg}-MC{sg}))/2"))
            a(_tacs98(f"MNAB{sg}", f"(MA{sg}+MB{sg}-ABS(MA{sg}-MB{sg}))/2"))
            a(_tacs98(f"MN{sg}", f"(MNAB{sg}+MC{sg}-ABS(MNAB{sg}-MC{sg}))/2"))
            a(_tacs98(f"ZS{sg}", f"(MX{sg}+MN{sg})/2"))
            for k in FASES:
                a(_tacs98(f"S{k}{sg}", f"M{k}{sg}-ZS{sg}"))
                a(_tacs98(f"T{k}{sg}", f"(S{k}{sg}+1-ABS(S{k}{sg}-1))/2"))          # mín(1, ·)
                a(_tacs98(f"Q{k}{sg}", f"(T{k}{sg}-1+ABS(T{k}{sg}+1))/2"))          # máx(−1, ·)
                if r.niveis == 3:
                    a(_tacs98(f"G{k}{sg}", f"Q{k}{sg} .GT. TU{sg}"))
                    a(_tacs98(f"J{k}{sg}", f"TL{sg} .GT. Q{k}{sg}"))     # (H{k} é a chave do inversor dos motores)
                    a(_tacs98(f"P{k}{sg}", f"{vd2}*(G{k}{sg}-J{k}{sg})"))    # +Vd/2, 0, −Vd/2
                else:
                    a(_tacs98(f"G{k}{sg}", f"Q{k}{sg} .GT. TRI{sg}"))
                    a(_tacs98(f"P{k}{sg}", f"{vd2}*(2*G{k}{sg}-1)"))
            a(_tacs98(f"PZ{sg}", f"(PA{sg}+PB{sg}+PC{sg})/3"))
            for k in FASES:
                a(_tacs98(f"VAF{sg}{k}", f"P{k}{sg}-PZ{sg}"))       # tensão do conversor 3 fios (sem sequência zero)
        a("33IRA   IRB   IRC   MA    TRI   ")
    if usa_ahf or igbt or ahf_c:
        a("BLANK TACS")
    if ahf_c:
        for ln in _AM.secao_models(r, dt, t_ahf, rampa):
            a(ln)
    # ---------------- ramos
    a("$VINTAGE,1")
    Rt, Lt = r.trafo_RL()
    if r.trafo_curto:
        Rt, Lt = 1e-6, 0.0
    sp = None if r.trafo_curto else r.mt_split()           # v1.60.0: nó de MT com capacitância (Scc antes, trafo depois)
    for k in FASES:
        if vz:
            a(_ramo(f"SRC{k}", "", R=1e-6))                      # varredura: fonte ideal = curto
        ft = float((r.fase_tr or {}).get(k, 1.0))
        n_tr = f"SRC{k}"
        if sp:
            (RQ, LQ), (Rt, Lt) = sp
            a(_ramo(f"SRC{k}", f"MT{k}", R=RQ, L=LQ))
            if r.R_mt_fator > 0:
                a(_ramo(f"SRC{k}", f"MT{k}", R=r.R_mt_fator * LQ * r.w1))
            a(_ramo(f"MT{k}", "", R=0.01, C=r.C_mt_bt()))
            n_tr = f"MT{k}"
        ramos_tr = [] if r.trafo_curto else r.trafo_ramos()
        if ramos_tr:                                          # v1.62.0: um ramo por transformador, sem equivalente
            if r.scc_mva and not sp:                          # rede a montante sem capacitância de MT: ainda assim antes dos trafos
                XQ = r.V ** 2 / (r.scc_mva * 1e6)
                a(_ramo(f"SRC{k}", f"MT{k}", R=XQ / r.xr_rede, L=XQ / r.w1))
                n_tr = f"MT{k}"
            n_jun = f"TJ{k}" if (r.serie_R or r.serie_L) else f"TR{k}"
            for jt, (Rj, Lj, cR, cL, Cj) in enumerate(ramos_tr, 1):
                n_s = f"T{jt}{k}"
                a(_ramo(n_tr, n_s, R=Rj * ft, L=Lj * ft))
                if r.Rp_tr_fator > 0:
                    a(_ramo(n_tr, n_s, R=r.Rp_tr_fator * Lj * ft * r.w1))
                if r.C_tr_serie:
                    a(_ramo(n_tr, n_s, R=0.1, C=r.C_tr_serie))
                if Cj:
                    a(_ramo(n_s, "", C=Cj))
                _fc = r.cabo_fator(jt - 1, k)                 # condutores ligados nesta fase (REQ-SIM-046)
                a(_ramo(n_s, n_jun, R=max(cR * ft * _fc, 1e-6), L=cL * ft * _fc))
            Cjun = sum(float(t.get("cabo_C", 0.0)) for t in r.trafos) / 2 + (0.0 if n_jun != f"TR{k}" else r.C_barra_nf * 1e-9)
            if Cjun:                                          # outra ponta dos cabos do secundário
                a(_ramo(n_jun, "", C=Cjun))
            if n_jun != f"TR{k}" and r.C_barra_nf:
                a(_ramo(f"TR{k}", "", C=r.C_barra_nf * 1e-9))
            if n_jun != f"TR{k}":
                a(_ramo(n_jun, f"TR{k}", R=max(r.serie_R * ft, 1e-6), L=r.serie_L * ft))
            continue
        a(_ramo(n_tr, f"TR{k}", R=(Rt + r.serie_R) * ft, L=(Lt + r.serie_L) * ft))
        if r.Rp_tr_fator > 0 and not r.trafo_curto:
            a(_ramo(n_tr, f"TR{k}", R=r.Rp_tr_fator * Lt * ft * r.w1))
        if r.C_tr or r.C_barra_nf:
            a(_ramo(f"TR{k}", "", C=r.C_tr + r.C_barra_nf * 1e-9))
        if r.C_tr_serie and not r.trafo_curto:
            a(_ramo(n_tr, f"TR{k}", R=0.1, C=r.C_tr_serie))       # v1.53.0: capacitância série do enrolamento
    for j, rp in enumerate(r.passivo or []):                 # v1.60.0: filtro passivo sintonizado (estrela isolada por ramo)
        Rp_, Lp_, Cp_ = r.passivo_RLC(rp)
        ph = str(rp.get("tipo", "")) == "passa_alta"
        if ph:                                               # v1.61.0: R em paralelo com L (q = R/Xn)
            Xn = Lp_ * r.w1 * float(rp["h"])
            Rpar = float(rp.get("q", 1.0)) * Xn
        for k in FASES:
            if ph:
                a(_ramo(f"PF{j}{k}", f"PG{j}{k}", R=Rpar))
                a(_ramo(f"PF{j}{k}", f"PG{j}{k}", R=1e-4, L=Lp_))
            else:
                a(_ramo(f"PF{j}{k}", f"PG{j}{k}", R=Rp_, L=Lp_))
            a(_ramo(f"PG{j}{k}", f"PN{j}", R=1e-4, C=Cp_))
        a(_ramo(f"PN{j}", "", R=1e6))
    # inversores: um circuito completo por inversor (v1.63.0) – ou o equivalente agregado antigo (drv_separados=False)
    if med:                                        # carga = a corrente MEDIDA (fundamental + harmônicas): fontes de corrente
        for k in FASES:
            a(_ramo(f"FD{k}", f"DV{k}", R=1e-6))                       # medição no secundário: sem alimentador
    for d in ([] if med else drvs):
        s_, nq = d["s"], d["n"]
        npar = nq * d["cabo_par"]
        Rc = r.cabo_R_mohm_m * 1e-3 * d["cabo_m"] / npar
        Lc = r.cabo_L_uh_m * 1e-6 * d["cabo_m"] / npar
        Zb = r.Vb ** 2 / d["P"]                         # base ≈ potência (FP de deslocamento ~1 no lado CA), tensão nominal
        Lac = d["lac_pct"] / 100 * Zb / r.w1
        Cc = r.cabo_C_nf_m * 1e-9 * d["cabo_m"] * npar
        dcp2 = "DCP2" if not s_ else "DP2" + s_
        for k in FASES:
            for ln in _cabo_hf(f"FD{k}", f"DV{s_}{k}", Rc, Lc, Cc, r.k_pel, r.fs, r.w1, _ramo, r.f_pel):
                a(ln)
            if Lac > 0:
                a(_ramo(f"DV{s_}{k}", f"RC{s_}{k}", R=Lac * r.w1 / 40, L=Lac))
            else:
                a(_ramo(f"DV{s_}{k}", f"RC{s_}{k}", R=1e-6))
            if r.Cx_uf > 0:
                a(_ramo(f"CX{s_}{k}", "NCX" + s_, R=0.01, C=r.Cx_uf * 1e-6 * nq))
            if igbt and r.Cy_uf > 0:
                a(_ramo(f"CY{s_}{k}", "", R=0.01, C=r.Cy_uf * 1e-6 * nq))     # capacitores Y (fase → PE)
            if vz:
                continue                                       # varredura: diodos bloqueados (o caminho em AF é o Cx)
            # RC de amortecimento dos diodos
            a(_ramo(f"RC{s_}{k}", "DCP" + s_, R=50.0, C=0.02e-6))
            # v1.49.8: 0,1 mΩ em série com o diodo superior – com indutor CC a corrente não zera e, na comutação, os 4 diodos
            # de dois braços conduzem juntos: sem isso o ATP vê um laço só de chaves (KILL 363). Perda < 0,05 %.
            a(_ramo(f"RC{s_}{k}", f"DU{s_}{k}", R=1e-4))
            a(_ramo("DCN" + s_, f"RC{s_}{k}", R=50.0, C=0.02e-6))
        if r.Cx_uf > 0:
            a(_ramo("NCX" + s_, "", R=1e6))
        if vz:
            continue
        Vdc = 1.35 * r.V
        Ldc = d["ldc_pct"] / 100 * Zb / r.w1 * 2           # equivalente CC ≈ 2 × L por fase
        if Ldc > 0:
            a(_ramo("DCP" + s_, dcp2, R=Ldc * r.w1 / 40, L=Ldc))
        else:
            a(_ramo("DCP" + s_, dcp2, R=1e-6))
        a(_ramo(dcp2, "DCQ" + s_, R=0.5))                  # pré-carga
        Cdc = r.C_dc_uf_kw * 1e-6 * d["P"] / 1e3
        a(_ramo("DCQ" + s_, "DCN" + s_, R=1e-3, C=Cdc))
        if igbt and fcem:
            # ponte → cabo do motor em células (modelo do senoidal: Cpg à terra e Cpp entre fases em cada célula; a primeira
            # meia indutância fica entre a ponte e a primeira capacitância) → motor: dispersão + f.c.e.m. e Cwf à carcaça
            nsec, Rs, Ls, Cg, Cp = r.cabo_motor(d)
            Rm_, Lm_, _iN, _aN, _Vp = r.motor_fcem(d)
            nos = [f"K{s_}{j + 1:02d}" for j in range(nsec)]
            for k in FASES:
                ant = f"OI{s_}{k}"
                for j, nb in enumerate(nos):
                    f_ = 0.5 if j == 0 else 1.0
                    a(_ramo(ant, nb + k, R=max(Rs * f_, 1e-4), L=Ls * f_))
                    a(_ramo(nb + k, "", R=0.5, C=Cg))
                    ant = nb + k
                a(_ramo(ant, f"EM{s_}{k}", R=max(Rs / 2, 1e-4), L=Ls / 2))
                a(_ramo(f"EM{s_}{k}", "", R=0.5, C=r.Cwf_mot_nf * 1e-9 * nq / 3))
                a(_ramo(f"EM{s_}{k}", "NMOT" + s_, R=Rm_, L=Lm_))
            if Cp > 0:
                for nb in nos:
                    for x, y in (("A", "B"), ("B", "C"), ("C", "A")):
                        a(_ramo(nb + x, nb + y, R=0.5, C=Cp))
            a(_ramo("NMOT" + s_, "", R=1e6))
            a(_ramo("DCQ" + s_, "DCN" + s_, R=Vdc ** 2 / (0.01 * d["P"])))   # 1 % (auxiliares)
        elif igbt:
            # antigo: cabo do motor em 1 célula T e motor R-L fixo
            Rm, Lm = r.motor_RL()
            fz_ = r.P_drv / d["P"]                          # motor_RL é do total: escala para este circuito
            Rm, Lm = Rm * fz_, Lm * fz_
            Rcm = r.cabo_R_mohm_m * 1e-3 * d["cabo_mot_m"] / npar
            Lcm = r.cabo_L_uh_m * 1e-6 * d["cabo_mot_m"] / npar
            Cpg = r.cabo_mot_Cpg_nf_m * 1e-9 * d["cabo_mot_m"] * npar
            for k in FASES:
                a(_ramo(f"OI{s_}{k}", f"MO{s_}{k}", R=max(Rcm / 2, 1e-4), L=Lcm / 2))
                a(_ramo(f"MO{s_}{k}", "", R=0.5, C=Cpg))
                a(_ramo(f"MO{s_}{k}", f"MC{s_}{k}", R=max(Rcm / 2, 1e-4), L=Lcm / 2))
                a(_ramo(f"MC{s_}{k}", "", R=0.5, C=r.Cwf_mot_nf * 1e-9 * nq / 3))
                a(_ramo(f"MC{s_}{k}", "NMOT" + s_, R=Rm, L=Lm))
            a(_ramo("NMOT" + s_, "", R=1e6))
            a(_ramo("DCQ" + s_, "DCN" + s_, R=Vdc ** 2 / (0.01 * d["P"])))   # 1 % (auxiliares)
        else:
            a(_ramo("DCQ" + s_, "DCN" + s_, R=Vdc ** 2 / d["P"]))
        a(_ramo("DCN" + s_, "", R=1e6))
    # filtro ativo
    if usa_ahf or ahf_c or (vz and r.ahf):
        L1, Cf, Rd, L2 = r.lcl()
        G = max(1, int(r.grupos))
        L1, Cf, Rd, L2 = L1 * G, Cf / G, Rd * G, L2 * G              # filtro de saída de cada grupo (n/G módulos)
        if vz:
            for g in range(G):
                for k in FASES:
                    a(_ramo(f"VAF{k}{'' if g == 0 else g}", "", R=1e-6))   # conversor = curto em AF
        for g in range(G):
            sg = "" if g == 0 else str(g)
            for k in FASES:
                # no conversor real o nó VAF só tem chaves e diodos: 1 µΩ ali faz o ATP tratar o nó como flutuante e aterrá-lo
                a(_ramo(f"VAF{sg}{k}", f"IM{sg}{k}", R=1e-3 if ahf_c else 1e-6))
                a(_ramo(f"A1{sg}{k}", f"AC{sg}{k}", R=L1 * r.w1 / 30, L=L1))
                a(_ramo(f"CF{sg}{k}", f"NCF{sg}", R=Rd, C=Cf))
                a(_ramo(f"AC{sg}{k}", f"AO{sg}{k}", R=L2 * r.w1 / 30, L=L2))
            a(_ramo(f"NCF{sg}", "", R=1e6))
        if r.cabo_ahf_L > 0:                       # v1.53.0: alimentador(es) QGBT → painel do filtro
            np_ = max(paineis_ahf(r)) + 1                  # um alimentador por painel; R, L, C do conjunto repartidos por igual
            for p in range(np_):
                for k in FASES:
                    for ln in _cabo_hf(no_painel(p) + k, f"BUS{k}", r.cabo_ahf_R * np_, r.cabo_ahf_L * np_, r.cabo_ahf_C / np_, r.k_pel, r.fs,
                                       r.w1, _ramo, r.f_pel, no_painel(p) if p else ""):
                        a(ln)
    if ahf_c:
        for ln in _AM.ramos_conversor(r, _ramo):
            a(ln)
    a("$VINTAGE,0")
    a("BLANK BRANCH")
    # ---------------- chaves
    for k in FASES:
        a(_medidor(f"TR{k}", f"BUS{k}"))           # corrente da rede (trafo)
        a(_medidor(f"BUS{k}", f"FD{k}"))           # corrente dos inversores
        for j in range(len(r.passivo or [])):
            a(_medidor(f"BUS{k}", f"PF{j}{k}"))    # v1.60.0: corrente do ramo passivo j
        for d in drvs:
            s_ = d["s"]
            if r.Cx_uf > 0:
                a(_medidor(f"RC{s_}{k}", f"CX{s_}{k}"))        # corrente nos capacitores EMC do inversor
            if igbt:
                a(_medidor(f"JI{s_}{k}", f"OI{s_}{k}"))        # corrente de saída do inversor (Σ fases = modo comum)
                if r.Cy_uf > 0:
                    a(_medidor(f"RC{s_}{k}", f"CY{s_}{k}"))    # corrente nos capacitores Y (para o PE)
        if usa_ahf or ahf_c or (vz and r.ahf):
            for g in range(max(1, int(r.grupos))):
                sg = "" if g == 0 else str(g)
                a(_medidor(f"IM{sg}{k}", f"A1{sg}{k}"))       # corrente do conversor (grupo)
                a(_medidor(f"AO{sg}{k}", no_painel(paineis_ahf(r)[g]) + k if r.cabo_ahf_L > 0 else f"BUS{k}"))   # corrente injetada pelo AHF (grupo)
                a(_medidor(f"AC{sg}{k}", f"CF{sg}{k}"))       # corrente do capacitor do filtro de saída (grupo)
    for d in ([] if (med or vz) else drvs):
        s_ = d["s"]
        for k in FASES:
            a(("11" + _no(f"DU{s_}{k}") + _no("DCP" + s_)).ljust(79) + "0")
            a(("11" + _no("DCN" + s_) + _no(f"RC{s_}{k}")).ljust(79) + "0")
        a("  " + _no("DCP2" if not s_ else "DP2" + s_) + _no("DCQ" + s_) + _f(t_pre, 10) + _f(100.0, 10) + _f(0.0, 10))
    for d in (drvs if igbt else []):
        # ponte IGBT real: chaves controladas pelo TACS (tipo 13, nome da variável nas colunas 71–76)
        s_ = d["s"]
        for k in FASES:
            a(("13" + _no("DCQ" + s_) + _no(f"JI{s_}{k}")).ljust(70) + f"H{k}{s_}".ljust(6) + "   0")
            a(("13" + _no(f"JI{s_}{k}") + _no("DCN" + s_)).ljust(70) + f"HN{k}{s_}".ljust(6) + "   0")
    if ahf_c:
        for ln in _AM.chaves_conversor(r, _no, _f, max(t_ahf - 0.01, 0.0), t_ahf - 20e-6):
            a(ln)
    a("BLANK SWITCH")
    # ---------------- fontes
    Vp = r.V * math.sqrt(2 / 3)
    for fz in (varredura or []):                   # varredura: 1 A de pico por frequência, sequência positiva, injetado na barra
        for k in FASES:
            a(_fonte(14, f"BUS{k}", 1.0, fz, math.degrees(DEFAS[k]), corrente=True, t_ini=0.0))
    for k in ([] if vz else FASES):
        # ATP tipo 14 = cosseno → seno de referência com −90°
        a(_fonte(14, f"SRC{k}", Vp * r.fonte_amp, r.f1, math.degrees(DEFAS[k]) + r.fonte_fase_graus - 90.0))
        if r.deseq_pct > 0 and not r.trafo_curto:          # sequência negativa da rede: mesma frequência, ordem de fases invertida
            a(_fonte(14, f"SRC{k}", Vp * r.fonte_amp * r.deseq_pct / 100.0, r.f1,
                     -math.degrees(DEFAS[k]) + r.fonte_fase_graus - 90.0 + r.deseq_graus))
        for h, pct in sorted((r.v_fundo or {}).items()):   # fundo da rede: fase 0° (premissa – ângulo não medido)
            if isinstance(pct, (list, tuple)):             # v1.60.0: [%, ângulo° em relação a h × fundamental] – medido (Thévenin)
                pc, ang = float(pct[0]), float(pct[1])
                if pc > 0 and not r.trafo_curto:
                    a(_fonte(14, f"SRC{k}", Vp * pc / 100.0, r.f1 * h,
                             h * (math.degrees(DEFAS[k]) + r.fonte_fase_graus - 90.0) + ang))
                continue
            if pct > 0 and not r.trafo_curto:
                a(_fonte(14, f"SRC{k}", Vp * pct / 100.0, r.f1 * h, h * math.degrees(DEFAS[k]) - 90.0))
    for k in ([] if vz else FASES):                # carga medida: corrente consumida = −(corrente injetada)
        if med:                                    # fundamental (P, Q medidos) em regime fasorial; harmônicas a partir de t = 0
            I1 = math.hypot(r.P_med_w, r.Q_med_var) / (math.sqrt(3) * r.V)
            a(_fonte(14, f"DV{k}", I1 * math.sqrt(2), r.f1, -math.degrees(math.atan2(r.Q_med_var, r.P_med_w))
                     + math.degrees(DEFAS[k]) + 180.0 - 90.0, corrente=True))
        for h, (ia, ang) in sorted((r.carga_med or {}).items()):
            if ia > 0:
                a(_fonte(14, f"DV{k}", ia * math.sqrt(2), r.f1 * h, ang + h * math.degrees(DEFAS[k]) + 180.0 - 90.0, corrente=True,
                            t_ini=0.0))           # t ≥ 0: fora do regime fasorial (ATP só aceita 1 frequência nele)
    if usa_ahf:
        for g in range(max(1, int(r.grupos))):
            sg = "" if g == 0 else str(g)
            for k in FASES:
                a(f"60VAF{sg}{k}".ljust(60) + _f(-1.0, 10) + _f(100.0, 10))
    if fcem:                                       # f.c.e.m. dos motores: fonte de CORRENTE comandada pelo TACS (tipo 60)
        for d in drvs:
            for k in FASES:
                a(("60" + _no(f"EM{d['s']}{k}") + "-1").ljust(60) + _f(-1.0, 10) + _f(100.0, 10))
    a("BLANK SOURCE")
    a("  " + "".join(_no(x) for x in [f"BUS{k}" for k in FASES] + ([] if (med or vz) else ["DCQ" + drvs[0]["s"], "DCN" + drvs[0]["s"]])
                         + ([("EM" if fcem else "MC") + drvs[0]["s"] + "A", "NMOT" + drvs[0]["s"]] if igbt else [])))
    a("BLANK OUTPUT")
    a("BLANK PLOT")
    a("BEGIN NEW DATA CASE")
    a("BLANK")
    texto = "\n".join(L) + "\n"
    if r.trafo_modelo == "nativo" and r.trafos and (r.scc_mva or sp) and not (vz or r.trafo_curto):
        from . import trafo_atp as _TA
        vazio = {i: _TA.placa(float(t["kva"]), r.V_mt, r.V, float(t.get("io_pct", r.trafo_io_pct)),
                              float(t.get("po_w", r.trafo_po_w_kva * float(t["kva"]))), r.f1, r.trafo_lig) for i, t in enumerate(r.trafos, 1)}
        texto = _TA.nativo(texto, r.V_mt, r.V, vazio, r.trafo_lig, r.C_tr_ab)
    return dict(texto=texto, tmax=tmax, dt=dt)


# ----------------------------------------------------------------------------------------------- análise
def _ultimo(t, y, f1, n=2):
    T = n / f1
    sel = t >= t[-1] - T + 1e-12
    tt, yy = t[sel], y[sel]
    N = int(round(T / np.median(np.diff(tt))))
    tg = t[-1] - T + np.arange(N) * (T / N)
    return np.interp(tg, tt, yy), T / N, tg


def n_sinc(r, t, nmax=4):
    """v1.54.0 (banca M4): ciclos de f1 da janela síncrona = f1/mdc(f1, fs, fsw_inv) (60 Hz, 40 kHz, 3,6 kHz → 20 Hz → 3 ciclos =
    50 ms); limitado ao trecho em regime depois da rampa do AHF (0,07 s) e a nmax; senão 2 ciclos (com vazamento – declarado)."""
    vals = [int(round(r.f1))] + [int(round(x)) for x in (r.fs, getattr(r, "fsw_inv", 0)) if x]
    g = vals[0]
    for v in vals[1:]:
        g = math.gcd(g, v)
    n = int(round(r.f1 / g)) if g else 2
    t_dis = float(t[-1]) - 0.07
    return n if 2 <= n <= nmax and n / r.f1 <= t_dis + 1e-9 else 2


def espectro(t, y, f1, n=2):
    """Amplitude (pico) por frequência nos últimos n ciclos. Devolve f, |Y|, fase (seno de referência, TIMEX)."""
    yy, dtg, tg = _ultimo(t, y, f1, n)
    N = len(yy)
    F = np.fft.rfft(yy) / N * 2
    F[0] /= 2
    f = np.fft.rfftfreq(N, dtg)
    # fase em relação a sen(ω t) com t absoluto: X(t) = |F| cos(ωt + ∠F − ω t0) → sen(ωt + ∠F − ωt0 + π/2)
    t0 = tg[0]
    fase = np.angle(F) - 2 * np.pi * f * t0 + np.pi / 2
    return f, np.abs(F), fase


def espectro_rms(t, y, f1, janelas=6, t_min=0.2):
    """v1.64.0: como espectro (janelas de 2 ciclos), com a amplitude pela média quadrática de até 6 janelas seguidas = 12 ciclos, o
    tempo da IEC 61000-4-7 em 60 Hz. Não é o agrupamento da norma (raias de 5 Hz). Só usa o trecho depois de t_min."""
    k = max(1, min(int(janelas), int((float(t[-1]) - t_min) * f1 / 2 + 1e-6)))
    f, A, fase = espectro(t, y, f1)
    if k == 1:
        return f, A, fase
    S = A ** 2
    for j in range(1, k):
        s = t <= t[-1] - j * 2 / f1 + 1e-9
        _f, Aj, _p = espectro(t[s], y[s], f1)
        m = min(len(S), len(Aj))
        S, f, fase = S[:m] + Aj[:m] ** 2, f[:m], fase[:m]
    return f, np.sqrt(S / k), fase


def regime(pl4, r) -> Dict[str, Any]:
    """v1.64.0: a simulação chegou ao regime? Compara os últimos 6 ciclos com os 6 anteriores (as duas metades da janela de medida de
    12 ciclos): corrente eficaz da rede e do filtro (variação ≤ 1,5 %) e THDi da rede (≤ 0,3 ponto). Médias de 6 ciclos porque a carga
    oscila devagar (na CASAN ± 2,5 % com período de 6 a 7 ciclos, também sem filtro) e isso não é falta de regime."""
    t, D = pl4["t"], pl4["dados"]
    out, ok = {}, True
    def ef(y, a, b):
        s = (t > t[-1] - a / r.f1) & (t <= t[-1] - b / r.f1)
        return float(np.sqrt(np.mean(y[s] ** 2)))
    for nome in ("rede",) + (("filtro",) if r.ahf else ()):
        try:
            y = _ser(D, "I:TRA-BUSA") if nome == "rede" else _ser_ahf(D)
        except KeyError:
            continue
        a, b = ef(y, 12, 6), ef(y, 6, 0)
        out[nome + "_var_pct"] = 100 * (b / a - 1) if a > 0 else 0.0
        out[nome + "_A"] = b
        ok = ok and (abs(out[nome + "_var_pct"]) <= 1.5 or (nome == "filtro" and abs(b - a) < 2.0))
    ig = _ser(D, "I:TRA-BUSA")
    def thd(fim):
        s = t <= t[-1] - fim / r.f1 + 1e-9
        _f, A, _p = espectro_rms(t[s], ig[s], r.f1, 3, 0.0)
        return 100 * math.sqrt(float(np.sum(A[4:101:2] ** 2))) / float(A[2])
    out["THDi_var"] = thd(0) - thd(6)
    out["ok"] = bool(ok and abs(out["THDi_var"]) <= 0.3)
    return out


def conferencias_completo(pl4, r) -> Dict[str, Any]:
    """v1.64.0: conferências do conversor completo nos últimos 6 ciclos: fração do tempo com modulação saturada (fase A do 1º grupo),
    tensão CC e desequilíbrio entre as metades do barramento."""
    t, D = pl4["t"], pl4["dados"]
    s = t > t[-1] - 6 / r.f1
    out = {}
    for k, v in D.items():
        n = k.upper()
        if n.endswith("-MA"):
            out["modulacao_saturada_pct"] = float(100 * np.mean(np.abs(v[s]) > 0.999))
        elif n.endswith("-VDCF"):
            out["Vcc_filtrada_V"] = [float(v[s].min()), float(v[s].max())]
        elif n.endswith("-DVO"):
            out["desequilibrio_ponto_medio_V"] = [float(v[s].min()), float(v[s].max()), float(v[s].mean())]
    return out


def _ser(D, chave):
    for k, v in D.items():
        if k.upper().startswith(chave.upper()):
            return v
    import re as _re
    m = _re.fullmatch(r"I:(RC|JI)([ABC])-(CX|CY|OI)([ABC])", chave.upper())
    if m:                                          # v1.63.0: inversores separados → soma das correntes de todos
        tot = None
        for d_ in range(1, 10):
            pre = f"I:{m.group(1)}{d_}{m.group(2)}-{m.group(3)}{d_}{m.group(4)}"
            for k, v in D.items():
                if k.upper().startswith(pre):
                    tot = v.copy() if tot is None else tot + v
                    break
        if tot is not None:
            return tot
    raise KeyError(chave)


def _ser_ou_nada(D, chave):
    """_ser sem erro: None quando o caso não tem o canal."""
    try:
        return _ser(D, chave)
    except KeyError:
        return None


def _ser_ahf(D, g=0):
    """Corrente injetada pelo grupo g do AHF (o medidor vai à barra ou ao alimentador do filtro – v1.53.0)."""
    sg = "" if not g else str(g)
    for n in ["BUS"] + [no_painel(p) for p in range(9)]:
        try:
            return _ser(D, f"I:AO{sg}A-{n}A")
        except KeyError:
            pass
        try:                                             # .pl4 de antes da v1.64.0: a fase vinha antes do numero do modulo
            return _ser(D, f"I:AOA{sg}-{n}A")
        except KeyError:
            pass
    raise KeyError(f"I:AOA{sg}")


def harm_referencia(pl4, r: RedeHF, lim_pct=0.3):
    """Parcela harmônica (h = 2…hmax) da corrente dos inversores = corrente que o AHF injeta na barra (rede = carga − AHF)."""
    t, D = pl4["t"], pl4["dados"]
    ref = {}
    for k in FASES:
        i = _ser(D, f"I:BUS{k}-FD{k}")
        f, A, ph = espectro(t, i, r.f1)
        n = 2
        i1 = A[n]
        lst = []
        if getattr(r, "comp_reativo", False):          # v1.53.0 (SVG): parcela em quadratura com a tensão da barra
            _fv, _Av, phv = espectro(t, _ser(D, f"V:BUS{k}"), r.f1)
            I1c = A[n] * np.exp(1j * ph[n]); u = np.exp(1j * phv[n])
            Iq = I1c - (I1c * np.conj(u)).real * u
            if abs(Iq) > 1e-3:
                lst.append((1, float(abs(Iq)), float(np.angle(Iq))))
        exc = set(int(x) for x in (getattr(r, "ordens_excluir", None) or []))
        g = float(getattr(r, "g_tensao_s", 0.0) or 0.0)
        if g:
            _fv, Av_, phv_ = espectro(t, _ser(D, f"V:BUS{k}"), r.f1)
        tens = set(int(x) for x in (getattr(r, "ordens_tensao", None) or []))
        for h in (range(2, r.h_ef + 1) if getattr(r, "comp_harm", True) else ()):
            if h in exc:
                continue
            Ic = A[h * n] * np.exp(1j * ph[h * n])
            if g and tens:                               # v1.63.0: modo por ordem – tensão OU corrente
                if h in tens:
                    Ic = -g * Av_[h * n] * np.exp(1j * phv_[h * n])
            elif g:                                      # v1.61.0: resistor harmônico – injeção −g·Vh (absorve corrente em fase com Vh)
                Ic = Ic - g * Av_[h * n] * np.exp(1j * phv_[h * n])
            lim_h = r.lim_ordem(h)                       # v1.63.0: redução de corrente por ordem (curva do fabricante)
            if lim_h is not None and abs(Ic) / math.sqrt(2) > lim_h:
                Ic = Ic * (lim_h * math.sqrt(2) / abs(Ic))
            if abs(Ic) > lim_pct / 100 * i1 or (h in tens and abs(Ic) > 1e-3):
                lst.append((h, float(abs(Ic)), float(np.angle(Ic))))
        ref[k] = lst
    nmax = int(getattr(r, "ordens_max", 0) or 0)
    if nmax > 0:                                     # v1.63.0: o equipamento só aceita nmax ordens – ficam as de maior corrente
        amp = {}
        for k in FASES:
            for h, a_, _p in ref[k]:
                if h > 1:
                    amp[h] = max(amp.get(h, 0.0), a_)
        fica = set(sorted(amp, key=amp.get, reverse=True)[:nmax])
        for k in FASES:
            ref[k] = [x for x in ref[k] if x[0] == 1 or x[0] in fica]
    return ref


def limitar_ref(ref, r: RedeHF, fator=0.98):
    """O AHF limita a corrente na capacidade nominal (n_mod × I_mod eficaz): escala a referência por igual."""
    cap = r.n_mod * r.I_mod * fator
    pior = max(math.sqrt(sum(a ** 2 for _h, a, _p in ref[k]) / 2) for k in FASES)
    if pior <= cap:
        return ref, 1.0
    k_ = cap / pior
    return {k: [(h, a * k_, p) for h, a, p in ref[k]] for k in FASES}, k_


def combinar_ref(ref_a, ref_b):
    """Soma das referências (refino iterativo: a referência nova = antiga + o que sobrou na carga)."""
    out = {}
    for k in FASES:
        acc = {}
        for h, amp, ph in ref_a[k] + ref_b[k]:
            acc[h] = acc.get(h, 0) + amp * np.exp(1j * ph)
        out[k] = [(h, abs(v), float(np.angle(v))) for h, v in sorted(acc.items()) if abs(v) > 1e-3]
    return out


BANDAS = [(0, 3000, "harmônicas (até 50ª)"), (3000, 9000, "2–9 kHz"), (9000, 150000, "9–150 kHz")]


def metricas(pl4, r: RedeHF) -> Dict[str, Any]:
    t, D = pl4["t"], pl4["dados"]
    f1 = r.f1
    out = {}

    def thd(y, hmax=50):
        f, A, _ = espectro_rms(t, y, f1)
        n = 2
        h = A[n:n * hmax + 1:n]
        return 100 * math.sqrt(float(np.sum(h[1:] ** 2))) / h[0], h[0]

    def banda(y, f0, f1_):
        f, A, _ = espectro_rms(t, y, f1)
        sel = (f >= f0) & (f < f1_) & (f > 1.5 * r.f1)
        return math.sqrt(float(np.sum(A[sel] ** 2)) / 2)            # eficaz na banda

    def pico_hf(y, f0=2000):
        f, A, _ = espectro(t, y, f1)
        sel = f >= f0
        j = int(np.argmax(np.where(sel, A, 0)))
        return float(f[j]), float(A[j])

    vab = _ser(D, "V:BUSA") - _ser(D, "V:BUSB")
    out["THDv_%"], v1 = thd(vab)
    out["V1_LL_rms"] = v1 / math.sqrt(2)
    ig = _ser(D, "I:TRA-BUSA")
    out["THDi_rede_%"], ig1 = thd(ig)
    out["I1_rede_rms"] = ig1 / math.sqrt(2)
    try:                                            # v1.53.0: fator de potência de deslocamento na rede (fase A)
        _f, _A, phi_i = espectro(t, ig, f1)
        _f, _A, phi_v = espectro(t, _ser(D, "V:BUSA"), f1)
        out["cosφ_rede"] = float(abs(math.cos(phi_v[2] - phi_i[2])))
    except Exception:                               # noqa: BLE001
        pass
    # v1.48.7: harmônicas por ordem (2–50) de tensão (% U1, fase-fase) e corrente da rede (A ef.)
    _f, _Av, _ = espectro_rms(t, vab, f1)
    _f, _Ai, _ = espectro_rms(t, ig, f1)
    out["hV_%"] = {h: float(100 * _Av[2 * h] / v1) for h in range(2, 51) if 2 * h < len(_Av)}
    out["hI_A"] = {h: float(_Ai[2 * h] / math.sqrt(2)) for h in range(2, 51) if 2 * h < len(_Ai)}
    iv = _ser(D, "I:BUSA-FDA")
    out["THDi_inv_%"], iv1 = thd(iv)
    _f5, _A5, _ = espectro(t, iv, f1)
    out["I5_inv_A"] = float(_A5[10]) / math.sqrt(2)
    out["I1_inv_rms"] = iv1 / math.sqrt(2)
    for f0, f1_, nome in BANDAS[1:]:
        out[f"V_LL {nome} (V)"] = banda(vab, f0, f1_)
        out[f"I rede {nome} (A)"] = banda(ig, f0, f1_)
        out[f"DHTv {nome} (%)"] = 100 * out[f"V_LL {nome} (V)"] / out["V1_LL_rms"]       # v1.48.7: distorção por faixa
        out[f"DHTi {nome} (%)"] = 100 * out[f"I rede {nome} (A)"] / out["I1_rede_rms"]
        try:
            out[f"I EMC inv. {nome} (A)"] = banda(_ser(D, "I:RCA-CXA"), f0, f1_)
        except KeyError:
            pass
    out["DHTv total até 150 kHz (%)"] = math.sqrt(out["THDv_%"] ** 2 + sum(out[f"DHTv {n_} (%)"] ** 2 for _a, _b, n_ in BANDAS[1:]))
    out["DHTi total até 150 kHz (%)"] = math.sqrt(out["THDi_rede_%"] ** 2 + sum(out[f"DHTi {n_} (%)"] ** 2 for _a, _b, n_ in BANDAS[1:]))
    out["pico HF V_LL (Hz)"], out["pico HF V_LL (V pico)"] = pico_hf(vab)
    out["pico HF I rede (Hz)"], out["pico HF I rede (A pico)"] = pico_hf(ig)
    try:
        icx = _ser(D, "I:RCA-CXA")
        yy, _d, _t = _ultimo(t, icx, f1)
        out["I EMC inv. total (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
    except KeyError:
        pass
    try:
        ia = _ser_ahf(D)
        for g in range(1, max(1, int(r.grupos))):          # v1.53.0: grupos intercalados – corrente total injetada
            ia = ia + _ser_ahf(D, g)
        yy, _d, _t = _ultimo(t, ia, f1)
        out["I AHF saída (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
        icf = _ser(D, "I:ACA-CFA")
        yy, _d, _t = _ultimo(t, icf, f1)
        out["I capacitor filtro AHF (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
        i1 = _ser(D, "I:IMA-A1A")
        for g in range(1, max(1, int(r.grupos))):
            i1 = i1 + _ser(D, f"I:IM{g}A-A1{g}A")
        yy, _d, _t = _ultimo(t, i1, f1)
        out["I conversor AHF (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
        # v1.54.0 (banca M4): janela SÍNCRONA (múltiplo de 1/mdc(f1, fs, fsw_inv)) e eficaz por banda fs / 2fs / 3fs – no PD-PWM
        # de 3 níveis a energia diferencial fica nas bandas laterais de fs e de 2fs (a portadora é de modo comum)
        nc = n_sinc(r, t)
        f, A, _ = espectro(t, i1, f1, nc)
        sel = (f > r.fs * 0.5) & (f < r.fs * 1.5)
        out["ondulação conversor em fs (A pico)"] = float(A[sel].max())
        for kb in (1, 2, 3):
            sb = (f >= r.fs * (kb - 0.5)) & (f < r.fs * (kb + 0.5))
            out[f"ondulação conversor banda {'' if kb == 1 else kb}fs (A ef.)"] = math.sqrt(float(np.sum(A[sb] ** 2)) / 2)
        out["janela ondulação (ciclos)"] = nc
    except KeyError:
        pass
    # barramento CC dos inversores
    try:                                            # carga medida: sem barramento CC
        vdc = _ser(D, "V:DCQ") - _ser(D, "V:DCN")
        yy, _d, _t = _ultimo(t, vdc, f1)
        out["Vcc inversores média (V)"] = float(yy.mean())
        out["Vcc ondulação pico-pico (V)"] = float(yy.max() - yy.min())
    except KeyError:
        pass
    # perdas adicionais no trafo (IEEE C57.110: correntes parasitas ∝ (Ih/IR)² h²) – h² vale até ~3 kHz; acima é limite superior
    In_tr = r.S_tr / (math.sqrt(3) * r.Vb)
    f, A, _ = espectro(t, ig, f1)
    h = f / f1
    Ih = A / math.sqrt(2)
    sel_h = (h >= 1.5) & (h <= 50.5)
    sel_hf = h > 50.5
    out["F_HL trafo até h50 (Σ(Ih/IR)²h²)"] = float(np.sum((Ih[sel_h] / In_tr) ** 2 * h[sel_h] ** 2))
    out["F_HL trafo acima de h50 (lim. sup.)"] = float(np.sum((Ih[sel_hf] / In_tr) ** 2 * h[sel_hf] ** 2))
    out["P inversores (kW)"] = potencia_inv(pl4) / 1e3
    f, A, _ = espectro(t, vab, f1)
    pior, f_pior = 0.0, 0.0
    for fc in np.arange(2100.0, 9000.0, 200.0):                 # grupos de 200 Hz centrados (IEC 61000-4-7 anexo B)
        sel = (f >= fc - 100) & (f < fc + 100)
        g = math.sqrt(float(np.sum(A[sel] ** 2))) / v1 * 100      # % da fundamental
        if r.f1 == 60 and fc < 2400:
            continue
        nivel = 1.4 if fc < 3000 else 1.4 * (0.65 / 1.4) ** (math.log(fc / 3000) / math.log(3))
        if g / nivel > pior:
            pior, f_pior = g / nivel, fc
    out["IEC 61000-2-2 2–9 kHz (pior grupo / nível)"] = pior
    out["IEC 61000-2-2 2–9 kHz (Hz do pior grupo)"] = f_pior
    try:                                            # saída IGBT dos inversores: modo comum e capacitores Y
        isa = [_ser(D, f"I:JI{k}-OI{k}") for k in FASES]
        icm = isa[0] + isa[1] + isa[2]
        yy, _d, _t = _ultimo(t, icm, f1)
        out["I modo comum inversores (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
        out["I modo comum inversores (A pico)"] = float(np.abs(yy).max())
        for f0, f1_, nome in BANDAS[1:]:
            out[f"I modo comum {nome} (A)"] = banda(icm, f0, f1_)
        yy, _d, _t = _ultimo(t, isa[0], f1)
        out["I saída inversores (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
        yy, _d, _t = _ultimo(t, _ser(D, "I:RCA-CYA"), f1)
        out["I capacitores Y (A rms)"] = float(np.sqrt(np.mean(yy ** 2)))
        yy, _d, _t = _ultimo(t, _ser(D, "V:NMOT"), f1)
        out["V neutro motor–terra (V pico)"] = float(np.abs(yy).max())
    except KeyError:
        pass
    return out


def potencia_inv(pl4):
    """Potência ativa média na entrada dos inversores (últimos 2 ciclos)."""
    t, D = pl4["t"], pl4["dados"]
    p = sum(_ser(D, f"V:BUS{k}") * _ser(D, f"I:BUS{k}-FD{k}") for k in FASES)
    yy, _d, _t = _ultimo(t, p, 60.0)
    return float(yy.mean())


# ----------------------------------------------------------------------------------------------- varredura de impedância
def impedancias(r: RedeHF, f=None):
    """Impedância vista da barra (fase-neutro, sequência positiva) com e sem o filtro de saída do AHF e os capacitores
    EMC dos inversores; e o ganho de corrente do conversor para a rede (quanto da ondulação vai para o trafo).

    LIMITE: o filtro entra só com o LCL e o conversor em curto. O controle não está aqui: dentro da faixa que ele compensa o filtro
    não se comporta como essa impedância passiva (ele injeta corrente). Vale para a faixa acima da compensação e para comparar com a
    varredura do ATP, que usa a mesma hipótese; o desempenho nas harmônicas vem da simulação no tempo."""
    if f is None:
        f = np.logspace(np.log10(60), np.log10(150e3), 2000)
    w = 2 * np.pi * f
    Rt, Lt = r.trafo_RL()
    Zt = Rt * np.sqrt(np.maximum(f / r.f1, 1)) + 1j * w * Lt          # R do trafo cresce ~√f (pelicular)
    if r.Rp_tr_fator > 0:                                             # mesmo modelo do deck: R em paralelo com a dispersão
        Zt = 1 / (1 / Zt + 1 / (r.Rp_tr_fator * Lt * r.w1))
    if r.C_tr_serie:                                                  # v1.53.0: capacitância série do enrolamento
        Zt = 1 / (1 / Zt + 1 / (0.1 + 1 / (1j * w * r.C_tr_serie)))
    Ztr = 1 / (1 / Zt + 1j * w * r.C_tr) if r.C_tr else Zt
    npar = r.n_drv * r.cabo_par
    Zc = Z_cabo(r.cabo_R_mohm_m * 1e-3 * r.cabo_m / npar, r.cabo_L_uh_m * 1e-6 * r.cabo_m / npar, 0, r.k_pel, w, r.fs, r.f_pel)
    Cc = r.cabo_C_nf_m * 1e-9 * r.cabo_m * npar if r.Cx_uf or r.saida_igbt else 0.0
    Zb = r.Vb ** 2 / r.P_drv
    Lac = r.lac_pct / 100 * Zb / r.w1
    Zcx = (0.01 + 1 / (1j * w * r.Cx_uf * 1e-6 * r.n_drv)) if r.Cx_uf else np.inf * np.ones_like(w)
    Zinv = Zc + 1j * w * Lac + Zcx                                    # diodos bloqueados em AF: o caminho é o Cx
    if Cc:                                                            # cabo em π: C/2 nas duas pontas
        Zinv = 1 / (1 / (Zc + 1j * w * Lac + 1 / (1 / Zcx + 1j * w * Cc / 2)) + 1j * w * Cc / 2) \
            if np.all(np.isfinite(Zcx)) else 1 / (1 / (Zc + 1 / (1j * w * Cc / 2)) + 1j * w * Cc / 2)
    L1, Cf, Rd, L2 = r.lcl()
    Zcf = Rd + 1 / (1j * w * Cf)
    Zahf = 1j * w * L2 + 1 / (1 / Zcf + 1 / (1j * w * L1 + 0.0))      # vista da barra (conversor = curto em AF)
    if r.cabo_ahf_L > 0:                                              # v1.53.0: alimentador do filtro (π)
        Zca = Z_cabo(r.cabo_ahf_R, r.cabo_ahf_L, 0, r.k_pel, w, r.fs, r.f_pel)
        Ych = 1j * w * r.cabo_ahf_C / 2
        Zahf = 1 / (1 / (Zca + 1 / (1 / Zahf + Ych)) + Ych)
    par = lambda *zs: 1 / sum(1 / z for z in zs)
    Z_sem = par(Ztr, Zinv)
    Z_com = par(Ztr, Zinv, Zahf)
    # divisão da corrente de ondulação do conversor: i1 → Cf / (L2 + rede∥inversores)
    Zrede = Z_sem
    Zsaida = 1j * w * L2 + Zrede
    k_saida = Zcf / (Zcf + Zsaida)                                    # fração da corrente do conversor que sai do AHF
    if np.all(np.isinf(Zinv)):                                        # carga medida (sem inversores/Cx): tudo vai para o trafo
        k_trafo, k_inv = k_saida, np.zeros_like(k_saida)
    else:
        k_trafo = k_saida * (Zinv / (Zinv + Ztr))                     # fração que vai para o trafo
        k_inv = k_saida * (Ztr / (Zinv + Ztr))                        # fração que vai para os Cx dos inversores
    return dict(f=f, Z_sem=Z_sem, Z_com=Z_com, k_trafo=k_trafo, k_inv=k_inv, k_saida=k_saida)


def freqs_varredura(fmin=100.0, fmax=150e3, n=90):
    """Frequências log-espaçadas, múltiplas de 100 Hz (janela de 10 ms exata na análise)."""
    fz = sorted({int(round(x / 100.0)) * 100 for x in np.logspace(np.log10(fmin), np.log10(fmax), n)})
    return [float(x) for x in fz if x >= 100]


def varredura_atp(r: RedeHF, pasta, freqs=None, tmax=0.12, dt=2e-7, log=print) -> Dict[str, Any]:
    """v1.53.0 – conferência independente: impedância da barra medida NO ATP (mesmo deck, rede linear, fonte em curto,
    diodos bloqueados, conversor do AHF em curto) × cálculo analítico (impedancias). Desvio por frequência."""
    fz = freqs or freqs_varredura()
    os.makedirs(pasta, exist_ok=True)
    deck = gerar_deck(r, None, titulo="FSEN varredura Z", tmax=tmax, dt=dt, iplot=1, varredura=fz)
    arq = os.path.join(pasta, "VARREDURA_Z.atp")
    with open(arq, "w", encoding="ascii", newline="\r\n") as fh:
        fh.write(deck["texto"])
    rr = rodar_atp(arq)
    if not rr["ok"]:
        return dict(ok=False, msg=rr["msg"][-400:])
    pl = ler_pl4(rr["pl4"])
    t, v = np.asarray(pl["t"]), np.asarray(_ser(pl["dados"], "V:BUSA"))
    T = 0.01                                        # 10 ms: período comum de todas as frequências (múltiplas de 100 Hz)
    n = 2 ** 16
    tu = np.linspace(t[-1] - T, t[-1], n, endpoint=False)
    vu = np.interp(tu, t, v)
    F = np.fft.rfft(vu) * 2 / n
    ff = np.fft.rfftfreq(n, T / n)
    Za = []
    for f_ in fz:
        j = int(round(f_ * T))
        Za.append(F[j] * np.exp(-1j * (2 * np.pi * f_ * tu[0])) / np.exp(1j * (np.pi / 2 - np.pi / 2)))
    Za = np.abs(np.array(Za))                       # |Z| = |V| / 1 A
    Zc = np.abs(impedancias(r, np.array(fz))["Z_com" if r.ahf else "Z_sem"])
    dev = 100 * (Za - Zc) / Zc
    return dict(ok=True, f=np.array(fz), Z_atp=Za, Z_calc=Zc, desvio_pct=dev, desvio_max=float(np.max(np.abs(dev))),
                desvio_med=float(np.median(np.abs(dev))), deck=arq)


VARIACOES_SENS = [   # (id, rótulo PT, rótulo EN, função) – valores desconhecidos variados na faixa plausível (PREMISSAS)
    ("base", "caso base", "base case", lambda q: q),
    ("Ctr/2", "capacitância do trafo ÷ 2", "transformer capacitance ÷ 2", lambda q: dataclasses.replace(q, C_tr=q.C_tr / 2)),
    ("Ctr×3", "capacitância do trafo × 3", "transformer capacitance × 3", lambda q: dataclasses.replace(q, C_tr=q.C_tr * 3)),
    ("Cx/2", "capacitores EMC dos inversores ÷ 2", "drive EMC capacitors ÷ 2", lambda q: dataclasses.replace(q, Cx_uf=q.Cx_uf / 2)),
    ("Cx×3", "capacitores EMC dos inversores × 3", "drive EMC capacitors × 3", lambda q: dataclasses.replace(q, Cx_uf=q.Cx_uf * 3)),
    ("Ccabo×2", "capacitância dos cabos × 2", "cable capacitance × 2",
     lambda q: dataclasses.replace(q, cabo_C_nf_m=q.cabo_C_nf_m * 2, cabo_ahf_C=q.cabo_ahf_C * 2)),
    ("Lcabo×3", "cabo dos inversores 3× mais longo", "drive cable 3× longer", lambda q: dataclasses.replace(q, cabo_m=q.cabo_m * 3)),
    ("LCL-30", "filtro de saída do módulo −30 %", "module output filter −30 %",
     lambda q: dataclasses.replace(q, L1_mod=q.L1_mod * 0.7, C_mod=q.C_mod * 0.7, L2_mod=q.L2_mod * 0.7)),
    ("LCL+30", "filtro de saída do módulo +30 %", "module output filter +30 %",
     lambda q: dataclasses.replace(q, L1_mod=q.L1_mod * 1.3, C_mod=q.C_mod * 1.3, L2_mod=q.L2_mod * 1.3)),
    ("Rd/3", "amortecimento do filtro de saída ÷ 3", "output filter damping ÷ 3", lambda q: dataclasses.replace(q, Rd_mod=q.Rd_mod / 3)),
    ("sem pel.", "sem efeito pelicular nos cabos", "no cable skin effect", lambda q: dataclasses.replace(q, k_pel=0.0)),
    ("Z-1", "trafo Z − 1 %", "transformer Z − 1 %", lambda q: q.com_z(max(q.z_pct - 1, 3.0))),
    ("Rp/4", "amortecimento do trafo em AF ÷ 4", "transformer HF damping ÷ 4", lambda q: dataclasses.replace(q, Rp_tr_fator=q.Rp_tr_fator * 4)),
    # v1.54.0 (banca H4/A2): L1 desconhecido – SiC a 40 kHz pode ter L1 5–10× menor (ondulação 10–25 %, critério de Liserre 2005)
    ("L1×0,5", "L1 do módulo × 0,5", "module L1 × 0.5", lambda q: dataclasses.replace(q, L1_mod=q.L1_mod * 0.5)),
    ("L1×0,2", "L1 do módulo × 0,2", "module L1 × 0.2", lambda q: dataclasses.replace(q, L1_mod=q.L1_mod * 0.2)),
    ("L1×0,1", "L1 do módulo × 0,1", "module L1 × 0.1", lambda q: dataclasses.replace(q, L1_mod=q.L1_mod * 0.1)),
]


def sensibilidade(r: RedeHF) -> Dict[str, Any]:
    """v1.53.0 – varia cada valor desconhecido (PREMISSA) e vê se as conclusões de alta frequência mudam: ressonâncias da barra
    perto da frequência de chaveamento (e do dobro: 3 níveis / portadoras intercaladas), fração da ondulação que vai ao trafo."""
    f = np.logspace(np.log10(500), np.log10(150e3), 4000)
    fs = r.fs
    out = []
    fsw = float(getattr(r, "fsw_inv", 0) or 0)
    alvos = [fs, 2 * fs] + ([fsw, 2 * fsw] if fsw else [])      # v1.54.0 (banca M6): também o chaveamento dos INVERSORES
    for vid, pt, en, fn in VARIACOES_SENS:
        q = fn(r)
        Z = impedancias(q, f)
        pk = [(fr, zm) for fr, zm in ressonancias(f, Z["Z_com"], fmin=500)]
        perto = [fr for fr, _ in pk if any(0.8 * x <= fr <= 1.2 * x for x in (fs, 2 * fs))]
        perto_inv = [fr for fr, _ in pk if fsw and any(0.8 * x <= fr <= 1.2 * x for x in (fsw, 2 * fsw))]
        j = int(np.argmin(np.abs(f - fs)))
        flcl = float(q.f_res_lcl())
        out.append(dict(id=vid, nome=pt, nome_en=en, ress=[round(fr) for fr, _ in pk][:6], perto_fs=[round(x) for x in perto],
                        perto_inv=[round(x) for x in perto_inv], k_trafo_fs=float(abs(Z["k_trafo"][j])), Z_fs=float(abs(Z["Z_com"][j])),
                        f_lcl=flcl, liserre=10 * r.f1 < flcl < 0.5 * fs,          # Liserre/Blaabjerg/Hansen 2005: 10·f1 < f_res < fs/2
                        ondulacao_rel=r.L1_mod / q.L1_mod))                        # ondulação do conversor ∝ 1/L1 (relativa à base)
    kb = out[0]["k_trafo_fs"]
    rob_fs = all(not o["perto_fs"] for o in out) and all(o["k_trafo_fs"] <= max(3 * kb, 0.05) for o in out)
    rob_inv = all(not o["perto_inv"] for o in out)
    # v1.54.0 (banca A2): "robusto" só DENTRO da faixa variada; a admitância ativa do conversor (laço de corrente com atraso) não está
    # na varredura (conversor = curto em AF) – a conclusão fica "dentro da faixa variada", nunca absoluta
    return dict(linhas=out, robusto=rob_fs and rob_inv, robusto_fs=rob_fs, robusto_inv=rob_inv, fs=fs, fsw_inv=fsw, alvos=alvos,
                admitancia_conversor=False)


def ressonancias(f, Z, fmin=100):
    """Picos de |Z| (ressonâncias paralelas) acima de fmin."""
    m = np.abs(Z)
    out = []
    for i in range(1, len(f) - 1):
        if f[i] > fmin and m[i] > m[i - 1] and m[i] > m[i + 1]:
            out.append((float(f[i]), float(m[i])))
    return out


# ----------------------------------------------------------------------------------------------- execução
def rotulos(r: RedeHF) -> Dict[str, str]:
    """Textos do unifilar do ATPDraw com os dados do caso. O engenheiro pode trocar qualquer um no <caso>_rotulos.json."""
    g = lambda x: f"{x:g}".replace(".", ",")
    kw = r.P_drv / 1e3 / (r.n_drv if r.drv_separados else 1)    # P_drv é o total dos inversores
    d = {"barra": f"QGBT - barra {g(r.V)} V", "inversor": f"{g(round(kw))} kW|6 pulsos", "motor": f"Motor {g(round(kw))} kW",
         "cabo_e": f"Cabo de entrada\n{g(r.cabo_m)} m", "modulo": f"{g(r.I_mod * r.n_mod / max(1, int(r.grupos)))} A {g(round(r.fs / 1e3, 1))} kHz|ponte {r.niveis} niveis"}
    if r.trafos:
        for i, t in enumerate(r.trafos, 1):
            d[f"trafo{i}"] = f"Trafo {i} - {g(float(t['kva']))} kVA\nZ {g(round(math.hypot(float(t['r_pct']), float(t['x_pct'])), 2))} %"
    else:
        d["trafo"] = f"Trafo {g(r.S_tr / 1e3)} kVA\nZ {g(r.z_pct)} %"
    if r.cabo_ahf_L > 0:
        d["cabo_ahf"] = "Cabo do filtro"
    if r.modelo_ahf == "completo":                   # aparece no botão Help do bloco de controle
        d["ctrl_dados"] = "\n".join([f"Chaveamento {g(r.fs / 1e3)} kHz, ponte de {r.niveis} niveis, tempo morto {g(r.t_morto_us)} us", f"Tensao do barramento CC {g(r.Vdc_ahf)} V",
                                     f"Modulos {g(r.n_mod)} x {g(r.I_mod)} A, controle: {r.paralelo}", f"Taxa de compensacao {g(r.taxa_comp)}",
                                     f"Amortecimento ativo {g(r.g_amort_s)} S por modulo (PREMISSA)"])
    for i, p in enumerate(r.passivo or []):
        d[f"passivo{i}"] = f"Filtro {i + 1}\n{g(float(p['kvar']))} kvar h {g(float(p['h']))}"
    return d


def rodar_caso(r: RedeHF, nome, pasta, ref=None, log=print, **kw):
    os.makedirs(pasta, exist_ok=True)
    from .atp import gravar_rotulos
    gravar_rotulos(os.path.join(pasta, nome), rotulos(r))
    deck = gerar_deck(r, ref, titulo=f"FSEN {nome}", **kw)
    arq = os.path.join(pasta, nome + ".atp")
    with open(arq, "w", encoding="ascii", newline="\r\n") as fh:
        fh.write(deck["texto"])
    rr = rodar_atp(arq)
    if not rr["ok"]:
        raise RuntimeError(f"ATP falhou em {nome}: {rr['msg'][-800:]}")
    try:                                            # v1.49.8: o ATP pode abortar no meio (KILL) e deixar o .pl4 incompleto
        lis = open(rr["lis"], encoding="latin-1", errors="ignore").read()
    except OSError:
        lis = ""
    import re as _re
    mk = _re.search(r"KILL\s*=\s*(\d+)\.\s*(.{0,200})", lis, _re.S)
    if mk:
        raise RuntimeError(f"ATP abortou em {nome} (KILL {mk.group(1)}): {' '.join(mk.group(2).split())[:200]}")
    return ler_pl4(rr["pl4"]), arq


def desenhar_atpdraw(out, nome, m_sem=None, m_com=None, log=print) -> List[str]:
    """v1.64.0: rede final do caso no ATPDraw (.xml, abre com File > Open), sem e com filtro, a partir do MESMO deck que rodou.
    O desenho é conferido contra o deck (contagem e nós encostados); se não conferir, não é entregue."""
    from . import atpdraw_unifilar as _DR
    fim = [(out["arquivos"][0], m_sem, "sem filtro")] + ([(out["final"], m_com, "com filtro")] if out.get("final") else [])
    feitos = []
    for arq, m, rot in fim:
        xml = os.path.splitext(arq)[0] + "_ATPDraw.xml"
        try:
            with open(arq, encoding="latin-1") as fh:
                texto = fh.read()
            rs = {"Caso": f"{nome} - {rot}", "Arquivo do estudo": os.path.basename(arq)}
            if m:
                rs.update({"DTT da barra (%)": f"{m['THDv_%']:.2f}", "THDi da rede (%)": f"{m['THDi_rede_%']:.2f}"})
            rs["Situacao"] = "simulacao; premissas no relatorio do estudo"
            try:
                _DR.ao_lado(texto, xml, f"{nome} - {rot}", rs)
            except Exception:
                if os.path.exists(xml):                  # desenho que não conferiu não fica na pasta
                    os.remove(xml)
                raise
            feitos.append(xml)
        except Exception as e:                          # noqa: BLE001 – o estudo não depende do desenho
            log(f"   (ATPDraw de {nome} – {rot} não gerado: {e})")
    return feitos


def caso_completo(r: RedeHF, nome, pasta, log=print, iteracoes=12, relax=0.6, tol_conv=0.1, **kw):
    """Rodada 1 sem AHF → referência → rodada com AHF (+ refino). Devolve dict(sem, com, ref, arquivos)."""
    r0 = dataclasses.replace(r, ahf=False)
    p0, a0 = rodar_caso(r0, nome + "_0", pasta, None, log, **kw)
    if r.saida_igbt:                                # motor R-L: ajusta a impedância até a potência pedida (±3 %)
        for _i in range(3):
            P = potencia_inv(p0)
            if abs(P / r.P_drv - 1) <= 0.03:
                break
            r = dataclasses.replace(r, z_mot_fator=r.z_mot_fator * P / r.P_drv)
            r0 = dataclasses.replace(r, ahf=False)
            p0, a0 = rodar_caso(r0, nome + "_0", pasta, None, log, **kw)
    out = dict(sem=p0, arquivos=[a0], r=r)
    if not r.ahf:
        return out
    if r.modelo_ahf == "completo":                  # v1.63.0: a malha fecha dentro do ATP – uma rodada só, mais longa
        # v1.64.0 (revisão independente): até a v1.63 parava em 0,20 s, com a corrente do filtro ainda subindo. Agora 0,50 s e, se a
        # conferência de regime não passar, repete uma vez com 0,80 s
        kw2 = dict(kw)
        kw2["tmax"] = max(float(kw.get("tmax", 0.15)), 0.50)
        p1, a1 = rodar_caso(r, nome + "_1", pasta, None, log, **kw2)
        reg = regime(p1, r)
        if not reg["ok"] and kw2["tmax"] < 0.80:
            log(f"   ({nome}: regime não atingido em {kw2['tmax']:g} s – repetindo com 0,8 s)")
            kw2["tmax"] = 0.80
            p1, a1 = rodar_caso(r, nome + "_1", pasta, None, log, **kw2)
            reg = regime(p1, r)
        if not reg["ok"]:
            log(f"   ⚠ {nome}: SEM REGIME em {kw2['tmax']:g} s ({reg}) – resultado não vale como permanente")
        out["regime"] = reg
        out["conferencias"] = conferencias_completo(p1, r)
        f, A, _ = espectro(p1["t"], _ser(p1["dados"], "I:BUSA-FDA"), r.f1)
        hh = A[4:2 * r.hmax + 1:2]
        from . import atp_ahf_models as _AM
        out["arquivos"].append(a1)
        _nec = math.sqrt(float(np.sum(hh ** 2)) / 2)
        # parcela da corrente pedida que cabe no limite total do controle (0,98·Inom, o mesmo do MODEL)
        _lim = min(1.0, 0.98 * r.n_mod * r.I_mod / _nec) if _nec > 0 and r.comp_harm else 1.0
        out["final"] = a1
        out.update(com=p1, ref={k: [] for k in FASES}, I_harm_necessaria=_nec,
                   fator_limite=_lim, convergencia=[metricas(p1, r)["THDi_rede_%"]], modelo=_AM.descricao(r, kw.get("dt", 2e-7)))
        return out
    # estimativa inicial: com o AHF a tensão da barra fica senoidal → a carga é a que um barramento senoidal alimentaria
    t, D = p0["t"], p0["dados"]
    f, A, ph = espectro(t, _ser(D, "V:BUSA"), r.f1)
    Vp = r.V * math.sqrt(2 / 3)
    rb = dataclasses.replace(r, ahf=False, trafo_curto=True, fonte_amp=A[2] / Vp, fonte_fase_graus=math.degrees(ph[2]), v_fundo={})
    pb, ab = rodar_caso(rb, nome + "_b", pasta, None, log, **kw)
    out["arquivos"].append(ab)
    ref = harm_referencia(pb, r)
    nec = max(math.sqrt(sum(a ** 2 for _h, a, _p in ref[k]) / 2) for k in FASES)
    ref, k_lim = limitar_ref(ref, r)
    out.update(I_harm_necessaria=nec, fator_limite=k_lim)
    melhor = None
    for it in range(1 + iteracoes):
        p1, a1 = rodar_caso(r, f"{nome}_{it + 1}", pasta, ref, log, **kw)
        out["arquivos"].append(a1)
        thd = metricas(p1, r)["THDi_rede_%"]
        out.setdefault("convergencia", []).append(thd)
        if melhor is None or thd < melhor[0]:
            melhor = (thd, p1, ref, a1)
        ultimo = (thd, p1, ref, a1)
        cv = out["convergencia"]
        if len(cv) >= 2 and abs(cv[-1] - cv[-2]) <= tol_conv:   # auditoria 29/12/2026 (A5): para quando a THDi muda menos de 0,1 ponto
            break
        if it < iteracoes:
            # a carga muda quando o AHF limpa a tensão: nova referência = harmônicas da corrente dos inversores
            # nesta rodada (ponto fixo carga ↔ filtro, como o AHF real faz continuamente pelo TC), com relaxação
            nova = harm_referencia(p1, r)
            if getattr(r, "malha", "aberta") == "fechada":
                # v1.63.0: TC no lado da rede – nas ordens em modo corrente a referência nova = a anterior + o resíduo que
                # sobrou na corrente da rede (o que o controle em malha fechada integra até zerar)
                tens_ = set(int(x) for x in (getattr(r, "ordens_tensao", None) or []))
                for k in FASES:
                    fg, Ag, pg = espectro(p1["t"], _ser(p1["dados"], f"I:TR{k}-BUS{k}"), r.f1)
                    ant = {h: a * np.exp(1j * p_) for h, a, p_ in ref[k]}
                    lst = []
                    for h, a, p_ in nova[k]:
                        if h == 1 or h in tens_:
                            lst.append((h, a, p_)); continue
                        v = ant.get(h, 0) + Ag[2 * h] * np.exp(1j * pg[2 * h])
                        lim_h = r.lim_ordem(h)
                        if lim_h is not None and abs(v) / math.sqrt(2) > lim_h:
                            v = v * (lim_h * math.sqrt(2) / abs(v))
                        lst.append((h, float(abs(v)), float(np.angle(v))))
                    nova[k] = lst
            mist = {k: [(h, a * (1 - relax), p) for h, a, p in ref[k]] + [(h, a * relax, p) for h, a, p in nova[k]]
                    for k in FASES}
            ref, k_lim = limitar_ref(combinar_ref(mist, {k: [] for k in FASES}), r)
            out["fator_limite"] = min(out.get("fator_limite", 1.0), k_lim)
    cv = out["convergencia"]
    out["convergiu"] = bool(len(cv) >= 2 and abs(cv[-1] - cv[-2]) <= tol_conv)
    out["divergiu"] = bool(len(cv) >= 2 and cv[-1] > min(cv) + 3 * tol_conv)
    if len(cv) >= 3 and (cv[-1] - 2 * cv[-2] + cv[-3]) != 0:   # convergência geométrica lenta: limite estimado (Aitken) das 3 últimas rodadas
        out["thdi_limite"] = cv[-1] - (cv[-1] - cv[-2]) ** 2 / (cv[-1] - 2 * cv[-2] + cv[-3])
        log(f"  THDi da rede por iteração: {' → '.join(f'{x:.2f}' for x in cv)} %; limite estimado {out['thdi_limite']:.2f} %")
    if not out["convergiu"]:
        log(f"  ATENÇÃO: a iteração carga ↔ filtro NÃO convergiu ({' → '.join(f'{x:.2f}' for x in cv)} % de THDi): o resultado não vale como final")
    # o resultado é a ÚLTIMA rodada (o ponto fixo), não a de menor THDi; se divergiu, fica a melhor, marcada como não convergida
    _thd, p1, ref, out["final"] = melhor if out["divergiu"] else ultimo
    f, A, _ = espectro(p1["t"], _ser(p1["dados"], "I:BUSA-FDA"), r.f1)
    hh = A[4:2 * r.hmax + 1:2]
    out.update(com=p1, ref=ref, I_harm_necessaria=math.sqrt(float(np.sum(hh ** 2)) / 2), I_harm_barra_ideal=nec)
    return out


# ================================================================================================ estudo do projeto
def T(lang, pt, en):
    if lang != "en":
        return pt
    from .doc_mestre import neutro_en                # v1.49.9: sem outros fabricantes no pacote EN
    return neutro_en(en)


def tecnologias_inversor() -> Dict[str, Any]:
    """v1.49.7: dados/inversores_tecnologias.yaml (tecnologias de entrada + famílias com código de tipo documentado)."""
    import yaml
    arq = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "inversores_tecnologias.yaml")
    try:
        return yaml.safe_load(open(arq, encoding="utf-8")) or {}
    except OSError:
        return {}


def decodificar_codigo(codigo: str) -> Dict[str, Any]:
    """Código de tipo da plaqueta → tecnologia de entrada (só famílias com regra no manual). Ex.: VACON NX refrigerado a líquido
    'NXP 0520 5 A 0 N 1 YWV …': 1ª letra do grupo de 3 após o freio = alimentação (manual AQ319735084634 §3.1)."""
    import re
    c = " ".join(str(codigo or "").upper().split())
    if not c:
        return {}
    fam = (tecnologias_inversor().get("familias") or {})
    m = re.search(r"\bNX([PCSAIN])\s*(\d{4})\s*([2-6])\s*\w\s*\w\s*\w\s*\w\s*([SYNTWUI2])\w{2}", c)
    if m and "vacon_nx_liquido" in fam:
        f = fam["vacon_nx_liquido"]
        ent = f["alimentacao"].get(m.group(4))
        if m.group(1) == "A":
            ent = "afe"
        L = (f.get("reatores_uh") or {}).get(m.group(2)) if ent == "reator_ca" else None
        return dict(entrada=ent, tamanho=m.group(2), L_uh=L, I_L=float(m.group(2)) if L else None,
                    familia=f["nome"], fonte=f"{f['fonte']} – código {m.group(0)}")
    return {}


def drive_real(ped) -> Dict[str, Any]:
    """v1.49.7 (REQ-ATV-007/008): entrada, indutâncias, capacitores e chaveamento REAIS do inversor de campo.
    Ordem: código de tipo da plaqueta → tecnologia escolhida → acionamento/cargas (PREMISSA). Sem fonte = PREMISSA."""
    tec = (tecnologias_inversor().get("tecnologias") or {})
    ent = str(getattr(ped, "drv_entrada", "auto") or "auto")
    prem, fontes = [], []
    dc = decodificar_codigo(getattr(ped, "drv_codigo", ""))
    if dc.get("entrada") and ent == "auto":
        ent = dc["entrada"]
        fontes.append(dc["fonte"])
    if ent == "auto":
        ac = str(getattr(ped, "acionamento_cargas", "desconhecido") or "desconhecido")
        tipos = " ".join(str(c.get("tipo", "")) for c in (getattr(ped, "cargas", None) or []))
        ent = {"6p": "sem", "afe": "afe"}.get(ac) or ("sem" if "sem_reator" in tipos else "afe" if "afe" in tipos
                                                       else "12p" if "vfd12" in tipos else "reator_ca")
        prem.append("tecnologia de entrada")
    td = tec.get(ent) or dict(nome=ent, nome_en=ent, simula_atp=False)
    V, f1 = float(getattr(ped, "tensao_v", 380) or 380), float(getattr(ped, "freq_hz", 60) or 60)
    L, IL = float(getattr(ped, "drv_l_uh", 0) or 0), float(getattr(ped, "drv_l_a", 0) or 0)
    if not (L and IL) and dc.get("L_uh"):
        L, IL = float(dc["L_uh"]), float(dc["I_L"])
    lac = ldc = 0.0
    if ent in ("reator_ca", "ca_cc"):
        if L > 0 and IL > 0:
            lac = 100 * 2 * math.pi * f1 * L * 1e-6 / (V / (math.sqrt(3) * IL))
        elif float(getattr(ped, "drv_l_pct", 0) or 0) > 0:
            lac = float(ped.drv_l_pct)
        else:
            lac = float(td.get("lac_pct") or 3)
            prem.append(f"reator CA {lac:g} %")
    if ent in ("indutor_cc", "ca_cc"):
        ldc = float(getattr(ped, "drv_ldc_pct", 0) or 0)
        if ldc <= 0:
            ldc = float(td.get("ldc_pct") or 3)
            prem.append(f"indutor CC {ldc:g} %")
    fsw = float(getattr(ped, "drv_fsw_khz", 0) or 0)
    if fsw <= 0:
        fsw = 2.0
        prem.append("chaveamento 2 kHz")
    cdc, cx = float(getattr(ped, "drv_cdc_uf_kw", 0) or 0), float(getattr(ped, "drv_cx_uf", 0) or 0)
    if not cdc:
        prem.append("capacitor CC calibrado (40 µF/kW)")
    if not cx:
        prem.append("EMC 3 µF")
    lcl = dict(L1_uh=float(getattr(ped, "drv_lcl_l1_uh", 0) or 0), C_uf=float(getattr(ped, "drv_lcl_c_uf", 0) or 0),
               L2_uh=float(getattr(ped, "drv_lcl_l2_uh", 0) or 0)) if ent == "afe" else {}
    pct = lac if ent in ("reator_ca", "ca_cc") else ldc
    fonte = "; ".join(x for x in fontes + [str(getattr(ped, "drv_fonte", "") or "")] if x)
    return dict(entrada=ent, pct=round(pct, 2), lac=round(lac, 2), ldc=round(ldc, 2), L_uh=L, I_L=IL, fsw_khz=fsw,
                cdc_uf_kw=cdc, cx_uf=cx, lcl=lcl, premissas=prem, simula=bool(td.get("simula_atp")),
                thdi_tipico=td.get("thdi_tipico", ""), fonte_tec=td.get("fonte", ""), codigo=dc,
                modelo=str(getattr(ped, "drv_modelo", "") or "") or dc.get("familia", ""), fonte=fonte,
                nome=td.get("nome", ent), nome_en=td.get("nome_en", ent))


def modelo_carga(ped, um=True) -> Dict[str, Any]:
    """v1.49.7 (REQ-ATV-010): modelo da carga no ATP. "inversores" = ponte de diodos (dados do inversor); "medicao" = cargas
    mistas representadas pela corrente harmônica MEDIDA (ex.: medição no secundário do trafo, sem dados de cada equipamento).
    auto: medição quando ela é usada no projeto, tem o espectro por ordem e não há inversores cadastrados nas cargas."""
    esc = str(getattr(ped, "atp_modelo_carga", "auto") or "auto")
    hm = {int(h): float(a) for h, a in (getattr(ped, "harm_a", {}) or {}).items() if float(a or 0) > 0 and 1 < int(h) <= 50}
    vfd = [c for c in (getattr(ped, "cargas", None) or []) if "vfd" in str(c.get("tipo", ""))]
    P = float(getattr(ped, "p_kw", 0) or 0) * 1e3
    med = bool(um and hm and P > 0 and (esc == "medicao" or (esc == "auto" and not vfd)))
    out = dict(med=med, escolha=esc, pode=bool(um and hm and P > 0))
    if not med:
        return out
    fp = min(max(float(getattr(ped, "fp_atual", 0.85) or 0.85), 0.05), 1.0)
    phi = math.acos(fp)
    angs = {int(h): float(v) for h, v in (getattr(ped, "harm_ang_graus", {}) or {}).items()}
    fontes = {}
    for h, a in sorted(hm.items()):
        if h in angs:
            ang = angs[h]
        else:                                          # 6 pulsos: i = Σ s_h/h·sen(h(ωt−φ1)), s_h = (−1)^k para h = 6k ± 1
            k6 = round(h / 6)
            ang = -h * math.degrees(phi) + (180.0 if (h in (6 * k6 - 1, 6 * k6 + 1) and k6 % 2 == 1) else 0.0)
        fontes[h] = (a, ang)
    I1 = P / (math.sqrt(3) * float(ped.tensao_v) * fp)
    return dict(out, fontes=fontes, P=P, Q=P * math.tan(phi), fp=fp, ang_med=all(h in angs for h in hm),
                thdi=100 * math.sqrt(sum(a * a for a in hm.values())) / I1)


def premissas(ped, res, cat_fab=None) -> Dict[str, Any]:
    """RedeHF base do projeto + lista de premissas (o que é dado do projeto e o que é premissa a confirmar)."""
    esc = res["escolha"]
    md = esc["modulo"]
    n_tot, n_res = int(esc["n"]), int(esc.get("n_reserva", 0) or 0)
    n_desl = int(esc.get("n_desligados", getattr(ped, "modulos_desligados", 0)) or 0)
    n_at = max(1, n_tot - n_desl)                  # v1.49.0: o ATP simula os módulos LIGADOS (escolha do engenheiro)
    lim_pct = float(getattr(ped, "limite_corrente_pct", 0) or 0)       # v1.49.1: set point "Current limit" do módulo
    vfd = [c for c in (ped.cargas or []) if "vfd" in str(c.get("tipo", ""))]
    P_proj = sum(float(c.get("kw", 0)) * float(c.get("qtd", 1)) * float(c.get("fu", 1)) for c in vfd) * 1e3
    n_drv = int(sum(int(c.get("qtd", 1)) for c in vfd)) or 1
    fs_cat = (cat_fab or {}).get("freq_chaveamento_khz")
    r = RedeHF(V=float(ped.tensao_v), f1=float(ped.freq_hz), S_tr=float(ped.trafo_kva or 1000) * 1e3,
               z_pct=float(ped.trafo_z_pct or 6.0), P_drv=P_proj or float(ped.p_kw or 0) * 1e3, n_drv=n_drv,
               n_mod=n_at, I_mod=float(md.get("corrente_a") or 100) * (lim_pct / 100 if 0 < lim_pct < 100 else 1.0),
               fs=float(md.get("freq_chaveamento_khz") or fs_cat or 20) * 1e3,   # v1.52.0: SiC 40 kHz
               comp_harm=str(ped.tipo) == "ahf", comp_reativo=str(ped.tipo) == "svg" or bool(getattr(ped, "corrigir_fp", False)),
               cabo_m=30.0,                     # v1.53.0: QGBT → inversores (premissa); dist_qgbt_m é o cabo do FILTRO
               scc_mva=float(getattr(ped, "scc_rede_mva", 0) or 0))     # v1.54.0 (banca H2): Scc finita da rede quando informada
    from .ativo import R_X_TRAFO as _RX, residual_realista as _resid, z_premissa as _zp
    if ped.trafos_dif:                       # v1.64.0: transformadores diferentes, cada um com a sua potência, Z e X/R
        _lt = []
        for i, t in enumerate(ped.trafos_dif):
            _rx = 1 / float(t["xr"]) if t.get("xr") else _RX[float(t["kva"]) >= 1000]
            _x = float(t["z_pct"]) / math.sqrt(1 + _rx ** 2)
            _lt.append(dict(nome=f"TR{i + 1}", kva=float(t["kva"]), r_pct=_rx * _x, x_pct=_x))
        r = dataclasses.replace(r, trafos=_lt)
    elif ped.trafo_n > 1:                    # v1.64.0: um ramo por transformador no ATP (sem equivalente)
        _rx = _RX[ped.trafo_un_kva >= 1000]
        _x = float(ped.trafo_z_pct or 6.0) / math.sqrt(1 + _rx ** 2)
        r = dataclasses.replace(r, trafos=[dict(nome=f"TR{i + 1}", kva=ped.trafo_un_kva, r_pct=_rx * _x, x_pct=_x) for i in range(ped.trafo_n)])
    r = dataclasses.replace(r, xr_tr=round(1 / _RX[ped.trafo_un_kva >= 1000], 2))   # v1.54.0 (banca M1): X/R = o do curto
    # alimentador(es) QGBT → painel do filtro: do cálculo elétrico (R, X por alimentador, em paralelo)
    _gab = [g for g in ((res.get("eletrico") or {}).get("gabinetes") or []) if g.get("alimentador") and g.get("cabo")]
    if _gab:
        _y = sum(1 / complex(g["cabo"]["R_ohm"], g["cabo"]["X_ohm"]) for g in _gab)
        _Lm = float(_gab[0]["cabo"].get("L_m") or getattr(ped, "dist_qgbt_m", 20) or 20)
        _npc = sum(int(g["cabo"].get("paralelos") or 1) for g in _gab)
        r = dataclasses.replace(r, cabo_ahf_R=(1 / _y).real, cabo_ahf_L=(1 / _y).imag / r.w1,
                                cabo_ahf_C=r.cabo_C_nf_m * 1e-9 * _Lm * _npc)
    else:
        _Lm = float(getattr(ped, "dist_qgbt_m", 20) or 20)
        r = dataclasses.replace(r, cabo_ahf_R=r.cabo_R_mohm_m * 1e-3 * _Lm / 2, cabo_ahf_L=r.cabo_L_uh_m * 1e-6 * _Lm / 2,
                                cabo_ahf_C=r.cabo_C_nf_m * 1e-9 * _Lm * 2)
    # efeito pelicular em fs (IEC 60287-1-1, 2.1.2: x_s² = 8πf/R'·10⁻⁷·k_s, k_s = 1; R' do cabo de 240 mm² a 90 °C)
    _Rl = r.cabo_R_mohm_m * 1e-3 * 1.28                               # Ω/m a 90 °C
    _xs = math.sqrt(8 * math.pi * r.fs / _Rl * 1e-7)
    _ys = (_xs ** 4 / (192 + 0.8 * _xs ** 4)) if _xs <= 2.8 else (0.354 * _xs - 0.733)      # IEC 60287-1-1 (faixas de x_s)
    def _kp(f_):
        x_ = math.sqrt(8 * math.pi * f_ / _Rl * 1e-7)
        return 1 + ((x_ ** 4 / (192 + 0.8 * x_ ** 4)) if x_ <= 2.8 else (0.354 * x_ - 0.733))
    _k3 = _kp(3000.0); _kf = 1 + _ys; lo, hi = 300.0, r.fs
    for _ in range(60):                                               # canto da célula: R(3 kHz) do modelo = IEC 60287
        fc = math.sqrt(lo * hi); x2 = (r.fs / fc) ** 2; R1n = (_kf - 1) * (1 + x2) / x2
        if 1 + R1n * (3000 / fc) ** 2 / (1 + (3000 / fc) ** 2) > _k3:
            lo = fc
        else:
            hi = fc
    r = dataclasses.replace(r, k_pel=round(_kf, 2), f_pel=round(fc, 0))
    # v1.53.0: topologia do conversor por tecnologia (catálogo do fabricante: IGBT CoePower 3 níveis NPC confirmado; SiC premissa)
    _tec = str(md.get("tecnologia") or (cat_fab or {}).get("tecnologia_padrao") or "IGBT")
    _top = ((cat_fab or {}).get("topologia") or {}).get(_tec) or {}
    r = dataclasses.replace(r, niveis=int(_top.get("niveis") or 3))           # v1.63.0: 3 níveis é o padrão (SiC e IGBT)
    r = dataclasses.replace(r, modelo_ahf="completo" if getattr(ped, "atp_modelo_ahf", "referencia") == "completo" else "referencia")
    r = dataclasses.replace(r, t_morto_us=0.5 if _tec == "SiC" else 2.0)      # nível completo (PREMISSA por tecnologia)
    # v1.64.0: valores MEDIDOS numa unidade real do fabricante, quando o cadastro tem (só na mesma tecnologia; L1 não é mensurável por fora)
    _med = ((cat_fab or {}).get("medido_atp") or {}).get(_tec) or {}
    if _med:
        _e = float(md.get("corrente_a") or 100) / float(_med["I_mod"])                                   # módulo de outra corrente: escala (mesma impedância em p.u.)
        r = dataclasses.replace(r, C_mod=float(_med["C_mod_uf"]) * 1e-6 * _e, L2_mod=float(_med["L2_mod_uh"]) * 1e-6 / _e,
                                Rd_mod=float(_med["Rd_mod_ohm"]) / _e)
    # tensão CC e queda residual do controle: medidas no IGBT; no SiC do mesmo fabricante entram como PREMISSA (mesma rede, mesmo controle)
    _mc = _med or (((cat_fab or {}).get("medido_atp") or {}).get("IGBT") or {})
    if _mc:
        r = dataclasses.replace(r, Vdc_ahf=float(_mc["Vcc"]), comp_morto=float(_mc["comp_morto"]), v_cond=float(_mc["v_cond"]))
    # v1.53.0: módulo SiC → roda também a linha IGBT do mesmo fabricante (topologia e fs do catálogo), mesmo filtro de saída
    _ti = ((cat_fab or {}).get("topologia") or {}).get("IGBT") or {}
    _alt_igbt = (dict(fs=float(fs_cat or 20) * 1e3, niveis=int(_ti.get("niveis") or 3), tipo=_ti.get("tipo") or "")
                 if _tec == "SiC" and _ti else None)
    if _alt_igbt and _mc and "C_mod_uf" in _mc:                               # v1.64.0: a linha IGBT usa o filtro de saída medido nela
        _e = float(md.get("corrente_a") or 100) / float(_mc["I_mod"])
        _alt_igbt["lcl"] = dict(C_mod=float(_mc["C_mod_uf"]) * 1e-6 * _e, L2_mod=float(_mc["L2_mod_uh"]) * 1e-6 / _e, Rd_mod=float(_mc["Rd_mod_ohm"]) / _e)
    if r.modelo_ahf == "completo":                 # v1.64.0: módulos em paralelo como o fabricante faz (IGBT: cada um lê o TC; SiC: mestre + CAN)
        _par = str(getattr(ped, "atp_paralelo", "auto") or "auto")
        r = dataclasses.replace(r, g_amort_s=float(getattr(ped, "atp_g_amort_s", 0.25) or 0.0))
        if _par != "equivalente" and 1 < r.n_mod <= 10:
            _tx = float(getattr(ped, "atp_taxa_comp", 0.0) or 0.0) or (1.0 if _tec == "SiC" else 0.95)
            r = dataclasses.replace(r, grupos=r.n_mod, paralelo="mestre_can" if _tec == "SiC" else "independente", taxa_comp=_tx)
            if _alt_igbt:                          # auditoria 29/12/2026: o caso "linha IGBT" roda como IGBT (módulos independentes, taxa
                _alt_igbt.update(paralelo="independente", taxa_comp=0.95)   # 0,95 – PREMISSA), não com o mestre + CAN do SiC
            if len(_gab) > 1:                      # um alimentador por painel
                _np = [int(g.get("n") or 0) for g in _gab]
                if sum(_np) != r.n_mod or min(_np) < 1:       # há reserva desligada: módulos ligados repartidos entre os painéis
                    _np = [r.n_mod // len(_gab) + (i < r.n_mod % len(_gab)) for i in range(len(_gab))]
                r = dataclasses.replace(r, paineis_ahf=[n for n in _np if n > 0])
        elif float(getattr(ped, "atp_taxa_comp", 0.0) or 0.0):
            r = dataclasses.replace(r, taxa_comp=float(ped.atp_taxa_comp))
    r = dataclasses.replace(r, C_barra_nf=float(getattr(ped, "atp_c_barra_nf", 0.0) or 0.0))
    if getattr(ped, "atp_trafo_modelo", "rl") == "nativo":    # transformador do cliente = componente pronto do ATP, um por trafo
        if not r.trafos:
            _rx = 1 / r.xr_tr
            _x = r.z_pct / math.sqrt(1 + _rx ** 2)
            r = dataclasses.replace(r, trafos=[dict(nome="TR1", kva=r.S_tr / 1e3, r_pct=_rx * _x, x_pct=_x)])
        _io, _po = float(getattr(ped, "atp_trafo_io_pct", 0) or 0), float(getattr(ped, "atp_trafo_po_w", 0) or 0)
        r = dataclasses.replace(r, trafo_modelo="nativo", trafo_lig=str(ped.atp_trafo_lig), V_mt=float(ped.atp_v_mt), C_tr_ab=float(ped.atp_c_ab_nf) * 1e-9,
                                trafos=[dict(t, **({"io_pct": _io} if _io else {}), **({"po_w": _po} if _po else {})) for t in r.trafos],
                                scc_mva=r.scc_mva or 1e5)      # sem Scc informada a rede já era ideal: 100 GVA mantém isso e cria o nó da MT
    dr = drive_real(ped)                           # v1.49.7: o caso base É o inversor real de campo
    r = dataclasses.replace(r, lac_pct=dr["lac"], ldc_pct=dr["ldc"], fsw_inv=dr["fsw_khz"] * 1e3)
    if dr["cdc_uf_kw"]:
        r = dataclasses.replace(r, C_dc_uf_kw=dr["cdc_uf_kw"])
    if dr["cx_uf"]:
        r = dataclasses.replace(r, Cx_uf=dr["cx_uf"])
    _fd = dr["fonte"] or "não informada"
    _ld = ((f"{dr['L_uh']:g} µH / {dr['I_L']:g} A → " if dr["L_uh"] and dr["I_L"] else "") + f"{dr['lac']:.1f} %" if dr["lac"] else "") \
        + (" + " if dr["lac"] and dr["ldc"] else "") + (f"indutor CC {dr['ldc']:.1f} %" if dr["ldc"] else "")
    lst = [
        ("Transformador", f"{r.S_tr / 1e3:.0f} kVA, Z = {r.z_pct:g} %, X/R = {r.xr_tr:g}",
         ("Z PREMISSA (placa não recebida; tolerância ±10 %)" if _zp(ped) else "Z da placa")
         + "; X/R PREMISSA típica – o mesmo do cálculo de curto"),
        ("Rede a montante", (f"Scc {r.scc_mva:g} MVA no primário (R = 0,1·X)" if r.scc_mva else "barramento infinito (Scc não informada)")
         + ("" if getattr(ped, "scc_rede_mva", 0) else " – barramento infinito: Scc não informada"),
         "dado do projeto" if (r.scc_mva and getattr(ped, "scc_rede_mva", 0)) else "PREMISSA – lado otimista para a IEEE 519 (Isc/IL maior) e para a distorção de tensão; pedir a Scc à concessionária"),
        ("Transformador no ATP", (f"componente saturável pronto do ATP, ligação {r.trafo_lig}, MT {r.V_mt / 1e3:g} kV".replace(".", ",") if r.trafo_modelo == "nativo"
                                  else "dispersão R-L por fase, referida à BT"),
         ("potência do projeto; Z PREMISSA (placa não recebida)" if _zp(ped) else "placa do cliente (potência, Z)")
         + "; corrente a vazio, perdas a vazio e curva B-H são PREMISSA quando não informadas"),
        ("Capacitâncias da rede", f"alta-baixa do trafo {r.C_tr_ab * 1e9 if r.trafo_modelo == 'nativo' else 0:g} nF; barramento e disjuntores {r.C_barra_nf:g} nF por fase".replace(".", ","),
         "PREMISSA de ordem de grandeza; trocar pelo ensaio do trafo e pelo catálogo do painel"),
        ("Capacitância do trafo (BT)", f"{r.C_tr * 1e9:.0f} nF por fase à terra; {r.C_tr_serie * 1e9:g} nF série do enrolamento",
         "PREMISSA – faixa típica de trafo de distribuição (CIGRE TB 577); pedir ao fabricante do trafo ou medir (FRA, IEEE C57.149)"),
        ("Cabos (alta frequência)", (f"modelo π: {r.cabo_C_nf_m:g} nF/m por condutor; resistência em {r.fs / 1e3:g} kHz = {r.k_pel:g} × a de 60 Hz").replace(".", ","),
         "pelicular pela IEC 60287-1-1 (proximidade não somada: lado da segurança); capacitância PREMISSA (catálogo do cabo)"),
        ("Alimentador QGBT → filtro", (f"{_Lm:g} m; R {r.cabo_ahf_R * 1e3:.2f} mΩ, L {r.cabo_ahf_L * 1e6:.2f} µH por fase (equivalente)").replace(".", ","),
         "cálculo elétrico do painel (cabos em paralelo)"),
        ("Alimentador QGBT → inversores", f"{r.cabo_m:g} m, {r.cabo_par} × 240 mm² por fase por inversor", "PREMISSA – confirmar no campo"),
        ("Inversores", f"{n_drv} × {P_proj / n_drv / 1e3:.0f} kW, ponte de diodos 6 pulsos" + (f" – {dr['modelo']}" if dr["modelo"] else ""),
         "dados do projeto (cargas); modelo: foto/plaqueta"),
        ("Entrada dos inversores (caso real)", dr["nome"] + (f" – {_ld}" if _ld else "")
         + ("" if dr["simula"] else " – NÃO simulada no ATP (modelo de ponte de diodos 6 pulsos)"),
         (("PREMISSA – " + ", ".join(dr["premissas"]) + " – confirmar no manual/plaqueta do inversor; ") if dr["premissas"] else "") + _fd),
        ("Barramento CC dos inversores", f"{r.C_dc_uf_kw:g} µF/kW",
         f"manual do inversor: {_fd}" if dr["cdc_uf_kw"] else "PREMISSA calibrada em barra firme contra a literatura (ver 3.1) – confirmar no manual do inversor"),
        ("Indutor CC no modelo", "equivalente CC = 2 × L por fase do lado CA (Ldc = 2·Lac)",
         "PREMISSA – aproximação usual sem fonte citada; o espectro depende de Ldc e do capacitor CC juntos"),
        ("Capacitores EMC (X) de cada inversor", f"{r.Cx_uf:g} µF por fase", f"manual do inversor: {_fd}" if dr["cx_uf"] else "premissa – manual do inversor (filtro RFI)"),
        ("Filtro ativo", (f"{n_tot} × {md.get('modelo')} instalados: {n_at} ligados ({n_at * r.I_mod:.0f} A) e {n_desl} desligados (reserva fria)"
                          if n_desl else f"{n_tot} × {md.get('modelo')} instalados e ligados ({n_at * r.I_mod:.0f} A) – todos dividem a carga"),
         "escolha do engenheiro" if (int(getattr(ped, "n_modulos_total", 0) or 0) or n_desl) else "dimensionamento da plataforma"),
        ("Frequência de chaveamento", f"{r.fs / 1e3:g} kHz", "catálogo" if fs_cat else "premissa – fabricante não publica"),
        ("Filtro de saída do módulo", f"L1 {r.L1_mod * 1e6:.0f} µH, C {r.C_mod * 1e6:.0f} µF + {r.Rd_mod:g} Ω, L2 {r.L2_mod * 1e6:.0f} µH",
         ("C, L2 e Rd medidos em unidade do mesmo fabricante e tecnologia; L1 PREMISSA – " + str(_med.get("fonte") or "")) if _med
         else "premissa típica de AHF – fabricante não publica"),
        ("Barramento CC do AHF", f"{r.Vdc_ahf:.0f} V", "medido em unidade do mesmo fabricante (IHM a plena carga)" if _med else "PREMISSA – valor medido na unidade IGBT do mesmo fabricante" if _mc else "PREMISSA – valor típico de conversor 3 níveis em rede de 380–400 V; o fabricante não publica"),
        ("Conversor do AHF", f"{_tec}, {r.niveis} níveis" + (f" {_top.get('tipo')}" if _top.get("tipo") else "") + ", "
         + ("portadoras em fase" if r.grupos == 1 else f"{r.grupos} grupos com portadoras intercaladas"),
         (("fabricante: " + _top["fonte"]) if _top.get("confirmado") else (_top.get("fonte") or
          "PREMISSA – topologia não publicada por este fabricante; 3 níveis é a usual nos filtros ativos de BT (CoePower IGBT, TDK, Schaffner, Merus)")) + "; portadoras em fase = lado da segurança"),
        ("Modelo do filtro ativo no ATP", *(
            ("completo: conversor com chaves, barramento CC e controle digital em MODELS, 3 fases 3 fios",
             f"tempo morto {r.t_morto_us:g} µs, {r.comp_morto * 100:.0f} % compensado, queda {r.v_cond:g} V, capacitor CC {r.Cdc_ahf_uf_mod:g} µF por módulo: ".replace(".", ",")
             + "PREMISSA; sem validação de campo") if r.modelo_ahf == "completo" else
            ("referência calculada e refinada por rodadas (fonte PWM ideal atrás do filtro de saída)", "conversor ideal, para comparar alternativas; não é limite de desempenho"))),
        ("Controle digital do AHF", f"amostragem {r.fsa / 1e3:g}".replace(".", ",") + f" kHz com retenção (ZOH); atraso compensado com erro residual de "
                                    f"{r.td_res() * 1e6:.1f}".replace(".", ",") + f" µs (eficiência {r.eta_comp * 100:.0f} % na {r.hmax}ª)",
         "PREMISSA – valor típico declarado por fabricantes de AHF SiC (> 95 % até a 51ª); sem compensação, o atraso de 1,5 amostra deixaria "
         "35–69 % da 50ª (literatura de controle de APF) – confirmar com o fabricante"),
        ("Saída dos inversores", f"ponte IGBT 2 níveis SVPWM {r.fsw_inv / 1e3:g} kHz, {r.f_mot:g} Hz, chaves reais no barramento CC",
         ("PREMISSA – Danfoss FC102 grande 1,5–2 kHz, Schneider ATV600 2,5/4 kHz – confirmar no inversor"
          if "chaveamento 2 kHz" in dr["premissas"] else f"frequência do inversor real: {_fd}")),
        ("Portadoras dos inversores", "em fase (equivalente agregado)", "lado da segurança: na prática não são sincronizadas"),
        ("Motor", f"R-L equivalente, FP {r.fp_mot:g}; {r.Cwf_mot_nf:g} nF enrolamento → carcaça por motor",
         "premissa típica – a potência é ajustada à pedida"),
        ("Cabo inversor → motor", f"{r.cabo_mot_m:g} m, {r.cabo_mot_Cpg_nf_m:g} nF/m por condutor à terra",
         "premissa – confirmar comprimento e tipo (blindado) no campo"),
        ("Capacitores Y do filtro RFI", f"{r.Cy_uf:g} µF por fase à terra, por inversor", "premissa – manual do inversor (RFI ligado, rede TN)"),
        ("Aterramento", "neutro do trafo aterrado (TN); retorno de modo comum pelo PE", "sistema da Fraport (TN-S) – confirmar"),
    ]
    from .ativo_medicao import usa_medicao
    um = usa_medicao(ped)                          # v1.48.2: 'Dados de placa' → sem casos de medição e sem validação por ela
    mm = modelo_carga(ped, um)
    if mm["med"]:                                  # v1.49.7 (REQ-ATV-010): só a medição (cargas mistas) → fonte de corrente medida
        r = dataclasses.replace(r, carga_med=mm["fontes"], P_med_w=mm["P"], Q_med_var=mm["Q"], P_drv=mm["P"], n_drv=1,
                                lac_pct=0.0, ldc_pct=0.0, saida_igbt=False, Cx_uf=0.0, cabo_m=0.0)
        _ahf = [x for x in lst if x[0] in ("Transformador", "Capacitância do trafo (BT)", "Filtro ativo", "Frequência de chaveamento",
                                           "Filtro de saída do módulo", "Barramento CC do AHF", "Conversor do AHF", "Aterramento")]
        lst = _ahf[:2] + [
            ("Carga (medição no secundário do trafo)",
             f"{mm['P'] / 1e3:.0f} kW, FP {mm['fp']:.2f} – cargas mistas: corrente medida (fundamental + harmônicas por ordem) "
             f"(h{min(mm['fontes'])}–h{max(mm['fontes'])}, THDi {mm['thdi']:.1f} %)",
             "medição de campo aprovada (relatório do analisador)"),
            ("Modelo da carga", "fontes de corrente ideais: fundamental (P, FP) + harmônicas medidas – não mudam quando o AHF limpa a tensão",
             "IEEE Std 519 / IEC TR 61000-3-6 (fonte de corrente) – lado da segurança para o dimensionamento"),
            ("Ângulos das harmônicas", "medidos" if mm["ang_med"] else "retificador 6 pulsos (h·φ1 + 0°/180°)",
             "medição de campo" if mm["ang_med"] else "PREMISSA – o analisador não registrou os ângulos; amplitudes medidas"),
            ("Supraharmônicas das cargas (2–150 kHz)", "não representadas", "PREMISSA – a medição até h50 não as contém; só as do AHF são simuladas"),
        ] + _ahf[2:]
    thd_med = (float(getattr(ped, "med_thdi_pct", 0) or 0) or None) if um else None
    lst.append(("Trafo em alta frequência", f"R em paralelo = {r.Rp_tr_fator:g} × X(60 Hz)", "premissa – ajustada à medição de um caso real; perdas adicionais acima da faixa de Grady (1 a 10 %)"))
    if not um:
        lst.append(("Base da carga", "dados de placa (lista de cargas e tipo de conversor)", "escolha do engenheiro"))   # v1.53.1 (M19)
    hv_med = {int(h): float(v) for h, v in ((getattr(ped, "harm_v_pct", {}) or {}) if um else {}).items() if float(v or 0) > 0}
    if um and not hv_med:
        lst.append(("Tensão harmônica de fundo", "rede senoidal (medição sem tensões por ordem)", "premissa – medir as tensões harmônicas por ordem"))
    return dict(r=r, premissas=lst, P_med=float(ped.p_kw or 0) * 1e3 if (um and not mm["med"]) else 0.0, modo_med=mm["med"],
                n_med=int(getattr(ped, "med_cargas_ligadas", 0) or 0) if um else 0,
                alvo_thd=float((res.get("necessidade") or {}).get("alvo_thd") or 8.0),
                thdi_med=thd_med, thdv_med=(float(getattr(ped, "med_thdv_pct", 0) or 0) or None) if um else None,
                h5_med=(float((getattr(ped, "harm_a", {}) or {}).get(5, 0) or 0) or None) if um else None,
                reator_declarado=not any("sem_reator" in str(c.get("tipo", "")) for c in (ped.cargas or [])),
                drv=dr, extras=_extras_auto(ped, dr),
                margem=float(getattr(ped, "margem", 1.0) or 1.0),                       # v1.54.0 (banca H3)
                residual=dict(zip(("pct", "fonte", "tipo"), _resid(md, cat_fab))),        # v1.54.0 (banca H4)
                z_premissa=_zp(ped), rede_infinita=not r.scc_mva,
                harm_v_med=hv_med, n_tot=n_tot, n_res=n_res, n_sim=n_at, n_desl=n_desl, I_mod=r.I_mod,
                topologia_confirmada=bool(_top.get("confirmado")), tecnologia=_tec,
                alt_igbt=_alt_igbt,
                der=float(esc.get("derating", 1.0) or 1.0), sem_medicao=not um,
                term_in=dict(cat=dict(termico=(cat_fab or {}).get("termico"), faixa_temperatura_c=(cat_fab or {}).get("faixa_temperatura_c"),
                                      perdas_pct=(cat_fab or {}).get("perdas_pct"), derating_automatico=(cat_fab or {}).get("derating_automatico")),
                             mod=md, V=float(ped.tensao_v), T_ar=float(ped.amb_c), lim=lim_pct or 100.0,
                             base=getattr(ped, "termico_base", "conservador") or "conservador",
                             T_ext=float(getattr(ped, "temp_externa_max_c", 38.0) or 38.0),
                             T_clim=float(ped.amb_c) - float(getattr(ped, "dT_painel_c", 5.0) or 0.0)
                             if (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada" else 25.0,
                             dT_painel=float(getattr(ped, "dT_painel_c", 5.0) or 0.0),
                             sala=str(getattr(ped, "sala", "climatizada") or "climatizada"),           # v1.50.0 (REQ-ATV-020)
                             clima=str(getattr(ped, "clima_arquivo", "") or ""), p_sala=_p_sala(ped),
                             carga_temp=str(getattr(ped, "carga_temperatura", "constante") or "constante"),
                             perdas_sala_w=float(getattr(ped, "outras_perdas_sala_kw", 0) or 0) * 1000,
                             setpoint=(float(ped.amb_c) - float(getattr(ped, "dT_painel_c", 5.0) or 0.0))
                             if (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada" else 25.0))


def _extras_auto(ped, dr):
    """v1.54.0 (banca H5): casos extras do engenheiro + P0 (sem reator), Rh (fundo da rede) e Rz (Z −10 %) AUTOMÁTICOS quando a
    entrada do inversor é PREMISSA (sem placa/manual) – são os casos que decidem se o dimensionamento vale."""
    ext = [str(x) for x in (getattr(ped, "atp_casos_extra", None) or [])]
    prem = bool(dr.get("premissas")) or "premissa" in str(getattr(ped, "drv_fonte", "") or "").lower() or \
        not str(getattr(ped, "drv_fonte", "") or "").strip()
    if prem and dr.get("simula", True) and dr.get("entrada") not in ("sem",):
        ext += [k for k in ("P0", "Rh", "Rz") if k not in ext]
    elif prem and dr.get("simula", True):
        ext += [k for k in ("Rh", "Rz") if k not in ext]
    try:                                               # v1.64.0 (REQ-SIM-044): sem medição, a rede inteira é premissa – casos de faixa
        from .ativo_medicao import usa_medicao
        from .sem_medicao import CASOS_FAIXA
        if not usa_medicao(ped) and dr.get("simula", True):
            ext += [k for k in CASOS_FAIXA if k not in ext]
    except Exception:                                  # noqa: BLE001
        pass
    return ext


def _p_sala(ped):
    from . import clima_sala as CS
    return CS.p_de_pedido(ped)


def regime_termico(est) -> Dict[str, Any]:
    """v1.49.1: regime térmico dos módulos no pior caso da sugestão (corrente necessária ÷ módulos ligados)."""
    from . import termico_ativo as TM
    ti = (est.get("base") or {}).get("term_in")
    sg = sugestao(est)
    if not ti or not sg or not ti["mod"].get("corrente_a"):
        return {}
    I_mod = sg["I"] / max(1, sg["n_sim"]) / 0.98
    a = TM.analise(ti["cat"], ti["mod"], ti["V"], ti["T_ar"], ti["lim"], I_mod, base=ti.get("base", "conservador"))
    a.update(caso=sg["caso"], nome=sg["nome"], nome_en=sg["nome_en"], n_sim=sg["n_sim"], I_nec=sg["I"])
    # v1.49.4: caso de projeto (reator 3 %) × pior caso; ar máximo admissível; cenários de sala
    pj = next((c for c in est["casos"] if c["id"] == "R"), None) or next((c for c in est["casos"] if c["id"] == "P3"), None)
    I_pj = pj["I_nec"] if pj else sg["I"]
    In = a["d"]["I_n"]
    L_pj, L_pc = min(I_pj / max(1, sg["n_sim"]) / 0.98 / In, 1.0), min(I_mod / In, 1.0)
    _rg = lambda L_: TM.REGRA_EU["acima_c"] + max(0.0, 1.0 - L_) * 100 / TM.REGRA_EU["pct_por_c"]   # noqa: E731  v1.50.0
    a.update(I_proj=I_pj, carga_proj=100 * L_pj, T_ar_max_proj=min(TM.t_ar_max(L_pj, a["d"], a["mod"]), _rg(L_pj)),
             T_ar_max=min(TM.t_ar_max(L_pc, a["d"], a["mod"]), _rg(L_pc)), T_ext=ti.get("T_ext", 38.0), dT_painel=ti.get("dT_painel", 5.0),
             T_clim=ti.get("T_clim", 25.0), regra_eu=TM.REGRA_EU, vida_T_ar=TM.vida_ar(ti["T_ar"]),
             cenarios=TM.cenarios(a, I_pj, sg["n_sim"], ti.get("T_ext", 38.0), ti.get("T_clim", 25.0), ti.get("dT_painel", 5.0)))
    if ti.get("clima"):                                   # v1.50.0 (REQ-ATV-020): ano típico hora a hora
        try:
            a["anual"] = anual_termico(est, a, ti, pj, I_pj, sg["n_sim"])
        except Exception as ex:                           # o estudo continua; o relatório avisa
            a["anual"] = dict(erro=f"{type(ex).__name__}: {ex}")
    return a


NOME_SALA = {"climatizada": ("climatizada", "air-conditioned"),
             "abrigada": ("abrigada não climatizada (grande, pé-direito alto)", "sheltered, not air-conditioned (large, high ceiling)"),
             "abrigada_duto": ("abrigada, ar quente dos painéis por duto para fora", "sheltered, panel hot air ducted outside"),
             "ventilada": ("ventilada (ar externo + 5 °C, sem massa térmica)", "ventilated (outdoor + 5 °C, no thermal mass)"),
             "fechada": ("fechada sem climatização (ar externo + 10 °C)", "closed, not conditioned (outdoor + 10 °C)"),
             "abrigada_20a": ("abrigada – ano extremo (retorno 20 anos)", "sheltered – extreme year (20-year return)"),
             "ventilada_20a": ("ventilada – ano extremo (retorno 20 anos)", "ventilated – extreme year (20-year return)")}


def _secao_anual(an_, rt, lang, pasta, suf, T, Paragraph, Image, Spacer, tab, sH2, sS, mm):
    """Seção 3.5 do relatório: clima de projeto, sala ao longo do ano, comparação de salas e o que isso custa em filtragem."""
    from . import clima_sala as CS
    pr, st_, cl = an_["principal"], an_.get("stat") or {}, an_["clima"]
    png = CS.grafico(pr, an_["_clima"], os.path.join(pasta, f"ATP_sala_anual_{suf}.png"), lang)
    ps = pr["p_sala"]
    ns = NOME_SALA.get(pr["sala"], (pr["sala"], pr["sala"]))
    car = T(lang, "constante (100 % o ano todo – conservador)" if pr["carga"] == "constante" else
            "acompanha o ar externo (chiller: 30 % a 15 °C → 100 % na TBS 1 % – PREMISSA)",
            "constant (100 % all year – conservative)" if pr["carga"] == "constante" else
            "follows outdoor air (chiller: 30 % at 15 °C → 100 % at the 1 % DB – ASSUMPTION)")
    proj = (T(lang, f"Dados de projeto (ASHRAE Handbook Fundamentals 2025, cap. 14 – mesma base da NBR 16401-1): TBS 0,4 % = {st_['tbs_04']:.1f} °C, "
                    f"1 % = {st_['tbs_1']:.1f} °C, 2 % = {st_['tbs_2']:.1f} °C; amplitude diária do mês mais quente {st_['amplitude_c']:.1f} °C; "
                    f"máxima anual média {st_['ext_max_media']:.1f} °C (desvio {st_['ext_max_dp']:.1f} °C) → retorno de 20 anos "
                    f"{st_['ext_20anos']:.1f} °C, 50 anos {st_['ext_50anos']:.1f} °C.",
              f"Design data (ASHRAE Handbook Fundamentals 2025, ch. 14 – same basis as Brazilian NBR 16401-1): cooling DB 0.4 % = "
              f"{st_['tbs_04']:.1f} °C, 1 % = {st_['tbs_1']:.1f} °C, 2 % = {st_['tbs_2']:.1f} °C; daily range of the hottest month "
              f"{st_['amplitude_c']:.1f} °C; mean annual extreme {st_['ext_max_media']:.1f} °C (s.d. {st_['ext_max_dp']:.1f} °C) → "
              f"20-year return {st_['ext_20anos']:.1f} °C, 50-year {st_['ext_50anos']:.1f} °C.") if st_.get("ext_20anos") else
            T(lang, f"Dados de projeto calculados só do ano típico da estação (sem tabela do ASHRAE Handbook para ela): TBS 0,4 % = "
                    f"{st_['tbs_04']:.1f} °C, 1 % = {st_['tbs_1']:.1f} °C, 2 % = {st_['tbs_2']:.1f} °C; amplitude diária do mês mais quente "
                    f"{st_['amplitude_c']:.1f} °C; sem extremos de retorno.",
                    f"Design data computed only from the station's typical year (no ASHRAE Handbook table for it): cooling DB 0.4 % = "
                    f"{st_['tbs_04']:.1f} °C, 1 % = {st_['tbs_1']:.1f} °C, 2 % = {st_['tbs_2']:.1f} °C; daily range of the hottest month "
                    f"{st_['amplitude_c']:.1f} °C; no return-period extremes.") if st_.get("tbs_04") else "")
    vol = ps.get("volume_m3") or 0
    out = [Paragraph(T(lang, "3.5 Sala do filtro ao longo do ano (ano climático típico, 8760 h)",
                       "3.5 Filter room over the year (typical climatic year, 8760 h)"), sH2),
           Paragraph(T(lang,
               f"Local: {cl['local']} (arquivo {cl['arquivo']}, ano típico TMYx das medições oficiais). {proj} "
               f"Sala {ns[0]}: o ar na tomada dos módulos segue o ar externo com atraso e amortecimento pela massa térmica "
               f"(constante de tempo {ps['tau_h']:g} h), mais o calor interno ("
               + (f"volume {vol:g} m³, {ps['trocas_h']:g} renovações/h" if vol else f"ΔT {ps['dT_interno_c']:g} °C com o filtro a plena carga")
               + f"; {ps['fracao_calor_filtro'] * 100:.0f} % das perdas do filtro ficam na sala), mais a insolação ({ps['ganho_solar_c']:g} °C a "
               f"1000 W/m²), menos a estratificação ({ps['estratificacao_c']:g} °C); no painel +{pr['dT_painel']:g} °C até a entrada dos módulos. "
               "Esses valores são PREMISSAS até a calibração por registrador de temperatura na sala (a plataforma ajusta τ e ΔT pelo "
               f"registro). Carga: {car}. A cada hora: corrente admissível por módulo = menor valor entre o modelo térmico e a regra "
               "típica publicada; compensação entregue = mín(disponível, necessária); THDi da rede interpolada entre o caso do ATP sem e "
               f"com filtro ({an_['thdi_sem']:.1f} % → {an_['thdi_com']:.1f} %, caso {an_['caso']}); TDD = THDi × carga ÷ demanda máxima "
               "(estimativa – o ponto de projeto é o do ATP).",
               f"Site: {cl['local']} (file {cl['arquivo']}, TMYx typical year from official records). {proj} "
               f"Room {ns[1]}: the air at the module intake follows the outdoor air with lag and damping by the thermal mass "
               f"(time constant {ps['tau_h']:g} h), plus internal heat ("
               + (f"volume {vol:g} m³, {ps['trocas_h']:g} air changes/h" if vol else f"ΔT {ps['dT_interno_c']:g} °C with the filter at full load")
               + f"; {ps['fracao_calor_filtro'] * 100:.0f} % of the filter losses stay in the room), plus solar gain ({ps['ganho_solar_c']:g} °C at "
               f"1000 W/m²), minus stratification ({ps['estratificacao_c']:g} °C); inside the panel +{pr['dT_painel']:g} °C to the module "
               "inlet. These values are ASSUMPTIONS until calibrated by a temperature logger in the room (the platform fits the time "
               f"constant and ΔT to the record). Load: {car}. Every hour: admissible current per module = lower of the thermal model "
               "and the typical published rule; delivered compensation = min(available, needed); grid THDi interpolated between the "
               f"ATP cases without and with filter ({an_['thdi_sem']:.1f} % → {an_['thdi_com']:.1f} %, case {an_['caso']}); TDD = THDi × "
               "load ÷ maximum demand (estimate – the design point is the ATP one)."), sS),
           Spacer(1, 2 * mm), Image(png, 182 * mm, 182 * mm * 4.6 / 14), Spacer(1, 2 * mm)]
    _x = next((v for k, v in an_["variantes"].items() if k.startswith("abrigada_20a")), None)
    if _x:
        out.append(Paragraph(T(lang,
            f"Ano extremo: o ano típico deslocado de +{_x['delta_extremo_c']:.1f} °C em todas as horas, para que a máxima chegue à de "
            f"retorno de 20 anos ({st_.get('ext_20anos', 0):.1f} °C, Gumbel/ASHRAE) – teste de estresse conservador (o deslocamento "
            "uniforme também aquece noites e inverno).",
            f"Extreme year: the typical year shifted by +{_x['delta_extremo_c']:.1f} °C in every hour so that its maximum reaches the "
            f"20-year return value ({st_.get('ext_20anos', 0):.1f} °C, Gumbel/ASHRAE) – a conservative stress test (the uniform shift "
            "also warms nights and winter)."), sS))
    cab = [T(lang, "Sala", "Room"), T(lang, "Carga", "Load"), T(lang, "Sala máx. (°C)", "Room max (°C)"),
           T(lang, "Módulo máx. / P99 (°C)", "Module max / P99 (°C)"), T(lang, f"Horas > {pr['Ta_max']:g} °C", f"Hours > {pr['Ta_max']:g} °C"),
           T(lang, "Horas com capacidade < necessidade", "Hours capacity < need"), T(lang, "Cobertura mínima", "Minimum coverage"),
           T(lang, "TDD P95 / máx. (%)", "TDD P95 / max (%)"), T(lang, f"Horas TDD ≤ {pr['alvo']:g} %", f"Hours TDD ≤ {pr['alvo']:g} %"),
           T(lang, "Vida capacitores (× 35 °C)", "Capacitor life (× 35 °C)")]
    lin = [cab]
    for k, v in an_["variantes"].items():
        sl, cg = k.split("|")
        nm = NOME_SALA.get(sl, (sl, sl))
        lin.append([nm[0] if lang == "pt" else nm[1], T(lang, "constante", "constant") if cg == "constante" else "chiller",
                    f"{v['T_sala_max']:.0f}", f"{v['T_ar_max']:.0f} / {v['T_ar_p99']:.0f}", str(v["h_fora"]), str(v["h_limitado"]),
                    f"{v['cob_min'] * 100:.0f} %", f"{v['tdd_p95']:.1f} / {v['tdd_max']:.1f}", f"{v['h_atende']} / {v['n']}",
                    f"{v['vida_rel']:.2f}"])
    out.append(tab(lin, [40, 15, 14, 19, 15, 19, 15, 17, 17, 15]))
    ok = pr["h_atende"] == pr["n"]
    out.append(Paragraph(T(lang,
        f"Resultado para a sala real ({ns[0]}, carga {pr['carga']}): o ar na entrada dos módulos passa de {pr['Ta_max']:g} °C (faixa "
        f"declarada pelo fabricante) em {pr['h_fora']} h/ano e chega a {pr['T_ar_max']:.0f} °C; em {pr['h_limitado']} h/ano os módulos "
        f"entregam menos que a corrente necessária (mínimo {pr['cob_min'] * 100:.0f} %); a TDD da rede fica em {pr['tdd_p95']:.1f} % (P95) e "
        f"{pr['tdd_max']:.1f} % (máxima) – " + (f"dentro do limite de {pr['alvo']:g} % em todas as horas do ano. "
        if ok else f"acima do limite de {pr['alvo']:g} % em {pr['n'] - pr['h_atende']} h/ano. ")
        + "Acima da faixa declarada vale a curva do fabricante (pedida por escrito); a vida de capacitores e ventiladores é a média "
          f"de Arrhenius no ano: {pr['vida_rel']:.2f} × a de 35 °C constante.",
        f"Result for the actual room ({ns[1]}, {'constant' if pr['carga'] == 'constante' else 'chiller'} load): the air at the module inlet exceeds {pr['Ta_max']:g} °C (range "
        f"declared by the manufacturer) for {pr['h_fora']} h/year and reaches {pr['T_ar_max']:.0f} °C; for {pr['h_limitado']} h/year the "
        f"modules deliver less than the needed current (minimum {pr['cob_min'] * 100:.0f} %); the grid TDD stays at {pr['tdd_p95']:.1f} % "
        f"(P95) and {pr['tdd_max']:.1f} % (maximum) – " + (f"within the {pr['alvo']:g} % limit in every hour of the year. "
        if ok else f"above the {pr['alvo']:g} % limit for {pr['n'] - pr['h_atende']} h/year. ")
        + "Above the declared range the manufacturer's curve applies (requested in writing); capacitor and fan life is the annual "
          f"Arrhenius average: {pr['vida_rel']:.2f} × that at a constant 35 °C."), sS))
    return out


def anual_termico(est, a, ti, pj, I_pj, n_sim):
    """Simulação 8760 h da sala real + comparação climatizada × abrigada × abrigada com duto × ventilada."""
    from . import clima_sala as CS
    arq = CS.achar(ti["clima"])
    if not arq:
        return dict(erro=f"arquivo de clima não encontrado: {ti['clima']} (pasta dados/clima)")
    cl = CS.ler_epw(arq)
    st = CS.ler_stat(arq)
    c_ = pj or max(est["casos"], key=lambda c: c["I_nec"])
    sem, com = float(c_["sem"]["THDi_rede_%"]), float(c_["com"]["THDi_rede_%"])
    alvo = float((est.get("base") or {}).get("alvo_thd") or 8.0)
    sala = ti.get("sala", "climatizada")
    sala = sala if sala in ("climatizada", "abrigada", "ventilada", "fechada") else "abrigada"
    ps = dict(ti.get("p_sala") or {}, setpoint_c=ti.get("setpoint", 25.0))
    tmc = st.get("tbs_1")                                 # carga 100 % a partir da TBS 1 % (premissa do modo chiller)
    pr = CS.anual(cl, a, I_pj, n_sim, sem, com, sala, ps, ti.get("dT_painel", 5.0), ti.get("carga_temp", "constante"), alvo,
                  ti.get("perdas_sala_w", 0.0), tmc)
    var = {k: CS.resumo(v) for k, v in CS.comparar_salas(cl, a, I_pj, n_sim, sem, com, ps, ti.get("dT_painel", 5.0), alvo,
                                                           ti.get("perdas_sala_w", 0.0), tmc, ti.get("setpoint", 25.0),
                                                           st.get("ext_20anos")).items()}
    return dict(principal=pr, variantes=var, stat=st, clima=dict(local=cl["local"], arquivo=cl["arquivo"], alt_m=cl["alt_m"]),
                caso=c_["id"], thdi_sem=sem, thdi_com=com, _clima=cl)


def graf_termico(a, arq, lang="pt"):
    """v1.49.1: IGBT × carga (0–100 %) e corrente máxima × temperatura do ar, com o ponto de operação."""
    plt = _plt()
    SW = a["d"].get("sw", "IGBT")
    fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
    cs = [r["carga_pct"] for r in a["tabela"]]
    cor = {"manual": "#2471a3", "campo": "#c0392b"}
    nm = {"manual": T(lang, "calibrado pelo manual", "manual-calibrated"), "campo": T(lang, "calibrado pela medição no módulo", "calibrated by module measurement")}
    for k in a["mods"]:
        ax[0].plot(cs, [r["T_" + k] for r in a["tabela"]], "-o", color=cor[k], ms=3, label=nm[k])
        ax[1].plot([c["T_ar"] for c in a["curva"]], [c["I_" + k] for c in a["curva"]], "-o", color=cor[k], ms=3, label=nm[k])
    d = a["d"]
    ax[0].axhline(d["T_lim"], color="#d35400", ls="--", lw=1, label=T(lang, f"limite {SW} {d['T_lim']:.0f} °C", f"{SW} limit {d['T_lim']:.0f} °C"))
    ax[0].axvline(a["limite_pct"], color="#7f8c8d", ls=":", lw=1, label=T(lang, f"set point {a['limite_pct']:.0f} %", f"set point {a['limite_pct']:.0f} %"))
    if a["op"]:
        ax[0].plot([a["op"]["carga_pct"]], [a["op"]["T_igbt"]], "k*", ms=14, label=T(lang, "ponto de operação (pior caso)", "operating point (worst case)"))
    ax[0].set_xlabel(T(lang, "Carga do módulo (% da corrente nominal)", "Module loading (% of rated current)"))
    ax[0].set_ylabel(T(lang, f"Temperatura do {SW} (°C) – ar a {a['T_ar']:.0f} °C", f"{SW} temperature (°C) – air at {a['T_ar']:.0f} °C"))
    ax[1].axhline(a["I_limite"], color="#7f8c8d", ls=":", lw=1, label=T(lang, "set point", "set point"))
    ax[1].axvline(a["T_ar"], color="#7f8c8d", ls="--", lw=1, label=T(lang, "ar de projeto", "design air"))
    ax[1].set_xlabel(T(lang, "Temperatura do ar na entrada do módulo (°C)", "Air temperature at module inlet (°C)"))
    ax[1].set_ylabel(T(lang, f"Corrente máxima com {SW} ≤ {d['T_lim']:.0f} °C (A)", f"Max current with {SW} ≤ {d['T_lim']:.0f} °C (A)"))
    for a_ in ax:
        a_.grid(alpha=0.3)
        a_.legend(fontsize=8)
    fig.suptitle(T(lang, "Regime térmico do módulo – carga × temperatura", "Module thermal regime – loading × temperature"), fontsize=12)
    fig.tight_layout()
    _sem_cientifica(fig)
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


# v1.49.0: fundo da rede "alto" para o pior caso sem medição – níveis de planejamento indicativos em MT da IEC/TR 61000-3-6
FUNDO_PIOR = {5: 5.0, 7: 4.0, 11: 3.0, 13: 2.5}   # % U1 – v1.54.0 (banca H5): níveis de planejamento indicativos de MT da IEC/TR
#                                                  61000-3-6 (de memória, confirmar a tabela) – PREMISSA de fundo, ângulo 0°


def sugestao(est) -> Dict[str, Any]:
    """v1.49.0: sugestão da plataforma = maior corrente necessária entre os casos COM reator (pior caso) → ligados + reserva.
    Os casos sem reator não entram: neles o limite é o di/dt e mais módulos não resolvem (ponto de espera)."""
    b = est.get("base") or {}
    if any(c["id"] == "R" for c in est["casos"]):     # v1.49.7: o caso real e as suas premissas de pior caso (rede/capacitor CC)
        cs = [c for c in est["casos"] if c["id"] in ("R", "Rz", "Rh", "Rd", "Rw", "Ru")]
    else:
        cs = [c for c in est["casos"] if c["r"].lac_pct > 0 and c["id"] not in ("P3f", "P3v", "P3c", "Rf", "Rv", "Rc")]
    if not cs:
        return {}
    c = max(cs, key=lambda x: x["I_nec"])
    I_ef = float(b.get("I_mod") or c["r"].I_mod) * float(b.get("der", 1.0)) * 0.98
    mg = float(b.get("margem", 1.0) or 1.0)       # v1.54.0 (banca H3): a MESMA margem do dimensionamento espectral
    I_m = c["I_nec"] * mg
    n_lig = max(1, math.ceil(I_m / I_ef))         # com margem
    n_lig_sm = max(1, math.ceil(c["I_nec"] / I_ef))
    from .ativo import reserva_auto
    n_res = reserva_auto(n_lig)
    n_sim, n_tot, n_desl = int(b.get("n_sim") or c["r"].n_mod), int(b.get("n_tot") or 0), int(b.get("n_desl") or 0)
    atende_sm = n_sim * I_ef >= c["I_nec"]
    atende = n_sim * I_ef >= I_m
    n_fal = n_sim if n_desl else n_sim - 1        # reserva fria entra no lugar do que falhar
    falha = n_fal * I_ef >= I_m                   # N+1 só é declarado se N−1 módulos cobrem I × margem
    falha_sm = n_fal * I_ef >= c["I_nec"]
    # leitura escolhida (a plataforma declara uma e mostra a outra): margem primeiro – é o critério de projeto
    if falha:
        leitura, alt = "n1_com_margem", ""
    elif atende and falha_sm:
        leitura, alt = "n_com_margem_sem_reserva", "n1_sem_margem"
    elif atende:
        leitura, alt = "n_com_margem_sem_reserva", ""
    elif atende_sm:
        leitura, alt = "sem_margem", ""
    else:
        leitura, alt = "nao_atende", ""
    if leitura == "n_com_margem_sem_reserva":
        n_res = max(0, n_sim - n_lig) if not n_desl else n_res
    return dict(caso=c["id"], nome=c["nome"], nome_en=c["nome_en"], I=c["I_nec"], I_margem=I_m, margem=mg, I_mod_ef=I_ef,
                n_lig=n_lig, n_lig_sem_margem=n_lig_sm, n_res=n_res, n_tot_sug=n_lig + reserva_auto(n_lig), n_tot=n_tot, n_sim=n_sim,
                n_desl=n_desl, atende=atende, atende_sem_margem=atende_sm, falha=falha, falha_sem_margem=falha_sm,
                leitura=leitura, leitura_alt=alt)


def alfa_iec(h: int) -> float:
    """Expoente de somatório da IEC/TR 61000-3-6 (tabela 4): 1 (h < 5), 1,4 (5 ≤ h ≤ 10), 2 (h > 10)."""
    return 1.0 if h < 5 else 1.4 if h <= 10 else 2.0


def fundo_da_rede(hv_med: Dict[int, float], hv_carga: Dict[int, float]) -> Dict[int, float]:
    """Fundo = medido 'descontado' da contribuição da carga (IEC/TR 61000-3-6): Vb = (Vm^α − Vc^α)^(1/α), ≥ 0."""
    out = {}
    for h, vm in hv_med.items():
        a = alfa_iec(h)
        vc = float(hv_carga.get(h, 0.0))
        out[h] = round(float(max(vm ** a - vc ** a, 0.0) ** (1 / a)), 3)
    return out


def harm_tensao_barra(pl4, r: "RedeHF", hs) -> Dict[int, float]:
    """Tensão harmônica de fase na barra (% da fundamental) por ordem."""
    f, A, _ = espectro(pl4["t"], _ser(pl4["dados"], "V:BUSA"), r.f1)
    return {h: 100.0 * A[2 * h] / A[2] for h in hs if 2 * h < len(A)}


# v1.49.7 (REQ-ATV-007): casos OPCIONAIS – escolhidos na tela; o padrão automático é só o caso real
CASOS_EXTRA = {
    "P0": ("Inversores sem reator", "Drives without reactor"),
    "P3": ("Inversores com reator de entrada 3 %", "Drives with 3 % input reactor"),
    "Rf": ("Real – AHF chaveando na metade da frequência", "Real – AHF switching at half frequency"),
    "Rc": ("Real – capacitores EMC dos inversores 10 µF", "Real – drive EMC capacitors 10 µF"),
    "Rd": ("Real – capacitor CC dos inversores 2× menor", "Real – drive DC capacitor 2× smaller"),
    "Rv": ("Real – inversores chaveando 2× mais rápido", "Real – drives switching 2× faster"),
    "Rz": ("Real – trafo Z − 10 % (tolerância de Z, rede mais firme)", "Real – transformer Z − 10 % (impedance tolerance, stiffer grid)"),
    "Rh": ("Real – fundo de tensão da rede (PREMISSA: níveis de planejamento MT da IEC/TR 61000-3-6)",
           "Real – grid voltage background (ASSUMPTION: IEC/TR 61000-3-6 MV planning levels)"),
    "R2": ("Real – conversor do filtro em 2 níveis (sensibilidade da topologia)", "Real – filter converter 2-level (topology sensitivity)"),
    # v1.64.0 (REQ-SIM-044): casos de faixa quando não há medição – ver fsen/sem_medicao.py para a fonte de cada número
    "Rw": ("Real – rede fraca: impedância do trafo + 15 % (PREMISSA: tolerância de Z e reatância real acima da placa)",
           "Real – weak grid: transformer impedance + 15 % (ASSUMPTION: Z tolerance and actual reactance above nameplate)"),
    "Ru": ("Real – tensão desequilibrada: 2 % de sequência negativa (PREMISSA: nível de compatibilidade da IEC 61000-2-2; filtro com a 3ª ordem habilitada)",
           "Real – unbalanced voltage: 2 % negative sequence (ASSUMPTION: IEC 61000-2-2 compatibility level)"),
}


def casos_padrao(base: Dict[str, Any], extras=None) -> List[Dict[str, Any]]:
    r = base["r"]
    dr = base.get("drv") or {}
    ext = [x for x in (extras if extras is not None else base.get("extras") or []) if x in CASOS_EXTRA]
    out = []
    if base.get("modo_med"):                       # v1.49.7: cargas mistas – o caso real é a carga MEDIDA (fonte de corrente)
        ext = [x for x in ext if x in ("Rf", "Rz", "Rh")]          # os demais casos extras são do modelo de inversor
        out.append(dict(id="R", nome=f"Real – carga medida no secundário do trafo (cargas mistas), AHF {r.fs / 1e3:g} kHz",
                        nome_en=f"Real – load measured at the transformer secondary (mixed loads), AHF {r.fs / 1e3:g} kHz", r=r))
        dr = {"simula": False}
    if base["P_med"] > 0:                          # medição aprovada: validação do modelo pela medição (automático)
        rm = dataclasses.replace(r, P_drv=base["P_med"], n_drv=base["n_med"] or r.n_drv)
        out += [dict(id="M0", nome="Medição – inversores sem reator", nome_en="Measured load – drives without reactor",
                     r=dataclasses.replace(rm, lac_pct=0, ldc_pct=0)),
                dict(id="M3", nome="Medição – reator de entrada 3 %", nome_en="Measured load – 3 % input reactor",
                     r=dataclasses.replace(rm, lac_pct=3, ldc_pct=0))]
    if dr.get("simula", True):                     # o modelo ATP é ponte de diodos 6 pulsos (AFE, 12/18 p e passivo: não)
        _p = [f"CA {dr['lac']:.1f} %" if dr.get("lac") else "", f"CC {dr['ldc']:.1f} %" if dr.get("ldc") else ""]
        _x = " + ".join(x for x in _p if x)
        dsc = dr.get("nome", "inversor de campo") + (f" ({_x})" if _x else "")
        dsc_en = dr.get("nome_en", "field drive") + (f" ({_x.replace('CA', 'AC').replace('CC', 'DC')})" if _x else "")
        out.append(dict(id="R", nome=f"Real – {dsc}, inversor {r.fsw_inv / 1e3:g} kHz, AHF {r.fs / 1e3:g} kHz",
                        nome_en=f"Real – {dsc_en}, drive {r.fsw_inv / 1e3:g} kHz, AHF {r.fs / 1e3:g} kHz", r=r))
    from .situacao_dados import regras as _regras           # v1.64.0 (REQ-USO-006): faixas editáveis em dados/conducao.yaml
    _fx = _regras()["faixas"]
    from . import atp_ahf_models as _AM
    fz = {"P0": lambda q: dataclasses.replace(q, lac_pct=0, ldc_pct=0),
          "P3": lambda q: dataclasses.replace(q, lac_pct=3, ldc_pct=0),
          "Rf": lambda q: dataclasses.replace(q, fs=q.fs / 2),
          "Rc": lambda q: dataclasses.replace(q, Cx_uf=10.0),
          "Rd": lambda q: dataclasses.replace(q, C_dc_uf_kw=q.C_dc_uf_kw / 2),
          "Rv": lambda q: dataclasses.replace(q, fsw_inv=q.fsw_inv * 2),
          "Rz": lambda q: q.com_z(round(q.z_pct * (1 - _fx["z_menos_pct"] / 100), 3)),   # v1.54.0 (banca H5): tolerância −10 % (IEC 60076-1)
          "Rh": lambda q: dataclasses.replace(q, v_fundo=dict(_fx["fundo_pct"])),
          "R2": lambda q: dataclasses.replace(q, niveis=2),
          "Rw": lambda q: q.com_z(round(q.z_pct * (1 + _fx["z_mais_pct"] / 100), 3)),
          "Ru": lambda q: dataclasses.replace(q, deseq_pct=float(_fx["deseq_pct"]), deseq_graus=0.0,   # 3ª habilitada: com desequilíbrio o 6 pulsos gera 3ª
                                               ordens_ahf=sorted({3, *_AM.ordens_controle(q)}))}   # fora da sequência zero (Fraport 30/12: 6,2 % sem ela, 1,5 % com)
    ai = base.get("alt_igbt")
    if ai and out:                                 # v1.53.0: comparação SiC × IGBT do mesmo fabricante
        _t = f"{ai['fs'] / 1e3:g} kHz, {ai['niveis']} níveis" + (f" {ai['tipo']}" if ai.get("tipo") else "")
        _te = f"{ai['fs'] / 1e3:g} kHz, {ai['niveis']}-level" + (f" {ai['tipo']}" if ai.get("tipo") else "")
        out.append(dict(id="RI", nome=f"Real – linha IGBT do fabricante ({_t}), " + ("filtro de saída medido" if ai.get("lcl") else "mesmo filtro de saída"),
                        nome_en=f"Real – manufacturer's IGBT line ({_te}), " + ("measured output filter" if ai.get("lcl") else "same output filter"),
                        r=dataclasses.replace(r, fs=ai["fs"], niveis=ai["niveis"], t_morto_us=2.0, **(ai.get("lcl") or {}),
                                              **{k: ai[k] for k in ("paralelo", "taxa_comp") if k in ai}), extra=True))
    for k in ext:
        if k == "Rh" and base.get("harm_v_med"):
            continue                               # fundo medido: o caso de fundo alto não se aplica
        nm, nm_en = CASOS_EXTRA[k]
        out.append(dict(id=k, nome=nm, nome_en=nm_en, r=fz[k](r), extra=True))
    return out


def estudo(ped, res, pasta, cat_fab=None, log=print, casos=None, tmax=0.40) -> Dict[str, Any]:
    """Roda os casos no ATP e devolve métricas, varreduras e premissas. pasta = pasta de trabalho do ATP."""
    if not achar_tpbig():
        return dict(ok=False, msg="ATP (tpbig.exe) não encontrado neste PC")
    base = premissas(ped, res, cat_fab)
    casos = casos or casos_padrao(base)
    if not casos:
        return dict(ok=False, msg="tecnologia de entrada dos inversores não simulável no ATP (AFE, 12/18 pulsos ou filtro passivo – o modelo "
                                  "é ponte de diodos 6 pulsos) – escolha casos extras na tela")
    os.makedirs(pasta, exist_ok=True)
    # v1.48.9: calibração do modelo do inversor em barra firme (trafo 20× maior, sem AHF) contra a literatura
    cal = {}
    for lac in (() if base.get("modo_med") else (0, 3)):
        rc = dataclasses.replace(base["r"], S_tr=base["r"].S_tr * 20, trafos=[], trafo_modelo="rl", lac_pct=lac, ldc_pct=0.0, ahf=False, v_fundo={},
                                 scc_mva=0.0)  # v1.49.8; v1.54.0: barra firme = sem a Scc da rede
        o = caso_completo(rc, f"CAL{lac}", pasta, log, tmax=tmax)
        cal[lac] = metricas(o["sem"], o["r"])["THDi_inv_%"]
    if cal:
        cal["ok"] = 85 <= cal[0] <= 125 and 33 <= cal[3] <= 48
    base["calib"] = cal
    if cal:
        log(f"   ATP – calibração em barra firme: THDi sem reator {cal[0]:.0f} %, com 3 % {cal[3]:.0f} % "
            f"({'dentro' if cal['ok'] else 'FORA'} da literatura)")
    hv = base.get("harm_v_med") or {}
    if hv and getattr(ped, "med_cargas_total", 0) and not getattr(ped, "med_cargas_ligadas", 0):
        # medição com as cargas desligadas = o próprio fundo da rede (IEC/TR 61000-3-6: método preferido)
        base["v_fundo"] = dict(hv)
        base["premissas"].append(("Tensão harmônica de fundo (% U1)",
                                  "; ".join(f"h{h}: {hv[h]:.2f}" for h in sorted(hv)), "medição aprovada com as cargas desligadas; ângulo 0° – premissa"))
        for c in casos:
            c["r"] = dataclasses.replace(c["r"], v_fundo=dict(hv))
    elif hv:
        # v1.48.5: fundo da rede a partir da medição APROVADA – roda a carga medida na configuração declarada, sem AHF e com
        # rede senoidal, mede a contribuição dela na barra e desconta da medição (IEC/TR 61000-3-6)
        cid = "M3" if base.get("reator_declarado", True) else "M0"
        cm = next((c for c in casos if c["id"] == cid), None) or next((c for c in casos if c["id"].startswith("M")), casos[0])
        log(f"   ATP – fundo da rede: contribuição da carga ({cm['id']}) na barra")
        o = caso_completo(dataclasses.replace(cm["r"], ahf=False, v_fundo={}), "FUNDO", pasta, log, tmax=tmax)
        hc = harm_tensao_barra(o["sem"], o["r"], hv)
        vb = fundo_da_rede(hv, hc)
        base["v_fundo"], base["v_carga_barra"] = vb, hc
        base["premissas"].append(("Tensão harmônica de fundo – medido / carga / fundo (% U1)",
                                  "; ".join(f"h{h}: {hv[h]:.2f} / {hc.get(h, 0):.2f} / {vb[h]:.2f}" for h in sorted(hv)),
                                  "medição aprovada com carga; desconto da carga pela IEC/TR 61000-3-6 (α) – estimativa conservadora "
                                  "(ângulo não medido, 0° – premissa); preferir medir com as cargas desligadas"))
        for c in casos:
            c["r"] = dataclasses.replace(c["r"], v_fundo=vb)
    for c in casos:
        log(f"   ATP alta frequência – caso {c['id']}: {c['nome']}")
        o = caso_completo(c["r"], c["id"], pasta, log, tmax=tmax)
        c["r"] = o.get("r", c["r"])
        c["sem"], c["com"] = metricas(o["sem"], c["r"]), metricas(o["com"], c["r"])
        c["I_nec"], c["lim"], c["conv"] = o["I_harm_necessaria"], o["fator_limite"], o.get("convergencia")
        c["cap"] = c["r"].n_mod * c["r"].I_mod
        c["regime"], c["conferencias"] = o.get("regime"), o.get("conferencias")
        c["pl4_sem"], c["pl4_com"] = o["sem"], o["com"]
        c["decks"] = o["arquivos"]
        c["atpdraw"] = desenhar_atpdraw(o, c["id"], c["sem"], c["com"], log)
    Zs = {c["id"]: impedancias(c["r"]) for c in casos}
    # v1.53.0: conferência independente (varredura de impedância no ATP × cálculo analítico) e sensibilidade das premissas
    c_r = next((c for c in casos if c["id"] == "R"), casos[0])
    try:
        log("   ATP – varredura de impedância da barra (conferência do modelo)")
        varr = varredura_atp(c_r["r"], pasta, log=log)
    except Exception as e:                              # noqa: BLE001
        varr = dict(ok=False, msg=str(e))
    sens = sensibilidade(c_r["r"])
    try:                                                # v1.50.0 (auditoria): IL único = corrente de demanda de projeto (placa)
        _IL = float(((res or {}).get("carga") or {}).get("I1") or 0)
        for c_ in casos:
            c_["IL_proj"] = _IL or None
    except Exception:                                   # noqa: BLE001
        pass
    return dict(ok=True, base=base, casos=casos, Z=Zs, varredura=varr, sens=sens)


# ----------------------------------------------------------------------------------------------- gráficos
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _num_simples(x, _pos=None):
    """Número sem notação científica (ex. 0,001 · 150 · 20000)."""
    if x == 0:
        return "0"
    a = abs(x)
    d = 0 if a >= 10 else 1 if a >= 1 else min(6, int(-math.floor(math.log10(a))) + 1)
    return f"{x:.{d}f}".rstrip("0").rstrip(".") if d else f"{x:.0f}"


def _sem_cientifica(fig):
    """v1.48.7: eixos só com números (V, A, Hz, %) – sem notação científica nem multiplicador '1e3' no canto."""
    from matplotlib.ticker import FuncFormatter, ScalarFormatter, NullFormatter
    for ax in fig.axes:
        for eixo in (ax.xaxis, ax.yaxis):
            if eixo.get_scale() == "log":
                eixo.set_major_formatter(FuncFormatter(_num_simples))
                eixo.set_minor_formatter(NullFormatter())
            else:
                f = ScalarFormatter(useOffset=False)
                f.set_scientific(False)
                eixo.set_major_formatter(f)


def graf_ondas(c, arq, lang="pt"):
    plt = _plt()
    fig, ax = plt.subplots(4, 2, figsize=(15, 10.5), sharex=True)
    for j, (chave, tit) in enumerate((("pl4_sem", T(lang, "SEM filtro ativo", "WITHOUT active filter")),
                                      ("pl4_com", T(lang, "COM filtro ativo", "WITH active filter")))):
        d = c[chave]
        t, D = d["t"], d["dados"]
        sel = t > t[-1] - 2 / c["r"].f1
        tt = (t[sel] - t[sel][0]) * 1e3
        g = lambda k: D[k][sel]
        ax[0, j].plot(tt, g("V:BUSA") - g("V:BUSB"), lw=0.6, color="#1b4f9c")
        ax[0, j].set_title(tit, fontsize=11, fontweight="bold")
        ax[1, j].plot(tt, g("I:TRA-BUSA"), lw=0.7, color="#c0392b", label=T(lang, "rede (trafo)", "grid (transformer)"))
        ax[1, j].plot(tt, g("I:BUSA-FDA"), lw=0.6, color="#7f8c8d", label=T(lang, "inversores", "drives"))
        try:                                       # v1.53.0: soma dos grupos; medidor na barra ou no alimentador do filtro
            _ia = sum(_ser_ahf(D, g_) for g_ in range(max(1, int(c["r"].grupos))))[sel]
            ax[2, j].plot(tt, _ia, lw=0.6, color="#27ae60", label=T(lang, "saída do AHF", "AHF output"))
        except KeyError:
            pass
        if _ser_ou_nada(D, "I:RCA-CXA") is not None:
            ax[3, j].plot(tt, _ser_ou_nada(D, "I:RCA-CXA")[sel], lw=0.5, color="#8e44ad", label=T(lang, "capacitores EMC dos inversores", "drive EMC capacitors"))
        for a_ in ax[:, j]:
            a_.grid(alpha=0.3)
            if a_.get_legend_handles_labels()[0]:
                a_.legend(fontsize=8, loc="upper right")
    ax[0, 0].set_ylabel(T(lang, "V barra L-L (V)", "Bus V L-L (V)"))
    ax[1, 0].set_ylabel(T(lang, "Corrente fase A (A)", "Phase A current (A)"))
    ax[2, 0].set_ylabel(T(lang, "AHF (A)", "AHF (A)"))
    ax[3, 0].set_ylabel(T(lang, "EMC inversor (A)", "Drive EMC (A)"))
    for j in range(2):
        ax[3, j].set_xlabel(T(lang, "t (ms) – 2 ciclos em regime", "t (ms) – 2 cycles, steady state"))
    fig.suptitle(f"ATP – {c['nome'] if lang == 'pt' else c['nome_en']}", fontsize=12)
    fig.tight_layout()
    _sem_cientifica(fig)
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


def graf_hf(c, arq, lang="pt"):
    """Zoom de 1 ms da ondulação de alta frequência (sinal menos a fundamental e as harmônicas até a 50ª)."""
    plt = _plt()
    fig, ax = plt.subplots(4, 1, figsize=(14, 11), sharex=True)
    for chave, cor, rot in (("pl4_sem", "#7f8c8d", T(lang, "sem AHF", "without AHF")), ("pl4_com", "#c0392b", T(lang, "com AHF", "with AHF"))):
        d = c[chave]
        t, D = d["t"], d["dados"]
        for i, (k, lab) in enumerate((("VAB", T(lang, "V barra L-L, só > 3 kHz (V)", "Bus V L-L, > 3 kHz only (V)")),
                                      ("I:TRA-BUSA", T(lang, "I rede, só > 3 kHz (A)", "Grid I, > 3 kHz only (A)")),
                                      ("I:RCA-CXA", T(lang, "I EMC inversor, só > 3 kHz (A)", "Drive EMC I, > 3 kHz only (A)")),
                                      ("ICM", T(lang, "I modo comum → PE, só > 3 kHz (A)", "Common-mode I → PE, > 3 kHz only (A)")))):
            if k == "VAB":
                y = D["V:BUSA"] - D["V:BUSB"]
            elif k == "ICM":
                _cm = [_ser_ou_nada(D, f"I:JI{f_}-OI{f_}") for f_ in "ABC"]
                y = sum(_cm) if all(x is not None for x in _cm) else None
            else:
                y = _ser_ou_nada(D, k)
            if y is None:
                continue
            yy, dtg, tg = _ultimo(t, y, c["r"].f1)
            F = np.fft.rfft(yy)
            fr = np.fft.rfftfreq(len(yy), dtg)
            F[fr < 3000] = 0
            hp = np.fft.irfft(F, len(yy))
            n1 = int(1e-3 / dtg)
            i0 = int(len(yy) * 0.30)
            ax[i].plot((tg[i0:i0 + n1] - tg[i0]) * 1e3, hp[i0:i0 + n1], lw=0.7, color=cor, label=rot)
            ax[i].set_ylabel(lab, fontsize=9)
    for a_ in ax:
        a_.grid(alpha=0.3)
        a_.legend(fontsize=8)
    ax[3].set_xlabel(T(lang, "t (ms) – janela de 1 ms", "t (ms) – 1 ms window"))
    fig.suptitle(T(lang, f"Alta frequência (chaveamento e comutação) – {c['nome']}", f"High frequency (switching and commutation) – {c['nome_en']}"), fontsize=12)
    fig.tight_layout()
    _sem_cientifica(fig)
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


def graf_espectro(c, arq, lang="pt"):
    plt = _plt()
    fig, ax = plt.subplots(2, 1, figsize=(14, 8.5), sharex=True)
    for chave, cor, rot in (("pl4_sem", "#7f8c8d", T(lang, "sem AHF", "without AHF")), ("pl4_com", "#c0392b", T(lang, "com AHF", "with AHF"))):
        d = c[chave]
        t, D = d["t"], d["dados"]
        f, A, _ = espectro(t, D["V:BUSA"] - D["V:BUSB"], c["r"].f1)
        ax[0].semilogy(f[1:] / 1e3, A[1:] / math.sqrt(2), lw=0.6, color=cor, label=rot)
        f, A, _ = espectro(t, D["I:TRA-BUSA"], c["r"].f1)
        ax[1].semilogy(f[1:] / 1e3, A[1:] / math.sqrt(2), lw=0.6, color=cor, label=rot)
    for a_ in ax:
        for k in (1, 2, 3):
            a_.axvline(k * c["r"].fs / 1e3, color="#e67e22", ls="--", lw=0.8)
        a_.axvline(c["r"].f_res_lcl() / 1e3, color="#2980b9", ls=":", lw=1)
        a_.axvspan(2, 9, color="#f1c40f", alpha=0.08)
        a_.grid(alpha=0.3, which="both")
        a_.legend(fontsize=8)
        a_.set_xlim(0, min(160, 4 * c["r"].fs / 1e3))
    ax[0].set_ylabel(T(lang, "V barra L-L eficaz (V)", "Bus V L-L rms (V)"))
    ax[1].set_ylabel(T(lang, "I rede eficaz (A)", "Grid I rms (A)"))
    ax[1].set_xlabel(T(lang, "frequência (kHz) – laranja: fs, 2fs, 3fs; azul: ressonância LCL do AHF; faixa 2–9 kHz",
                       "frequency (kHz) – orange: fs, 2fs, 3fs; blue: AHF LCL resonance; band 2–9 kHz"))
    fig.suptitle(T(lang, f"Espectro até {min(160, 4 * c['r'].fs / 1e3):.0f} kHz – {c['nome']}", f"Spectrum up to {min(160, 4 * c['r'].fs / 1e3):.0f} kHz – {c['nome_en']}"), fontsize=12)
    fig.tight_layout()
    _sem_cientifica(fig)
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


def graf_impedancia(est, arq, lang="pt"):
    plt = _plt()
    fig, ax = plt.subplots(2, 1, figsize=(14, 8.5), sharex=True)
    cores = ["#1b4f9c", "#c0392b", "#27ae60", "#8e44ad", "#e67e22", "#7f8c8d"]
    vistos = set()
    for i, c in enumerate(est["casos"]):
        chave = (c["r"].lac_pct, c["r"].Cx_uf, c["r"].fs)
        if chave in vistos:
            continue
        vistos.add(chave)
        Z = est["Z"][c["id"]]
        nm = c["nome"] if lang == "pt" else c["nome_en"]
        ax[0].loglog(Z["f"], np.abs(Z["Z_com"]) * 1e3, lw=1, color=cores[i % 6], label=nm)
        ax[1].semilogx(Z["f"], 100 * np.abs(Z["k_trafo"]), lw=1, color=cores[i % 6], label=nm)
    Z = est["Z"][est["casos"][0]["id"]]
    ax[0].loglog(Z["f"], np.abs(Z["Z_sem"]) * 1e3, lw=1, color="k", ls="--", label=T(lang, "sem AHF", "without AHF"))
    r = est["casos"][0]["r"]
    for a_ in ax:
        a_.axvspan(r.f1 * 2, r.f1 * 50, color="#f1c40f", alpha=0.08)
        a_.axvline(r.fs, color="#e67e22", ls="--", lw=0.8)
        a_.grid(alpha=0.3, which="both")
    ax[0].set_ylabel(T(lang, "|Z| da barra (mΩ)", "Bus |Z| (mΩ)"))
    ax[1].set_ylabel(T(lang, "% da ondulação do conversor\nque vai para o trafo", "% of converter ripple\nflowing into transformer"))
    ax[1].set_xlabel(T(lang, "frequência (Hz) – amarelo: harmônicas 2ª–50ª; laranja: chaveamento do AHF",
                       "frequency (Hz) – yellow: 2nd–50th harmonics; orange: AHF switching"))
    ax[0].legend(fontsize=7, loc="upper left")
    fig.suptitle(T(lang, "Varredura de impedância e caminho da ondulação de chaveamento", "Impedance scan and switching-ripple path"), fontsize=12)
    fig.tight_layout()
    _sem_cientifica(fig)
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


# ----------------------------------------------------------------------------------------------- conclusões
def n1_temperatura(sg, est, temps=None):
    """v1.50.0 (auditoria 23/12/2026): capacidade com N e N−1 módulos × ar na entrada, pela redução publicada (−3 %/°C acima de
    40 °C, TM.REGRA_EU) e o fator 0,98 do modelo. Devolve linhas e as temperaturas-limite de N e N−1."""
    from . import termico_ativo as TM
    b = est.get("base") or {}
    In = float(b.get("I_mod") or 0) or sg["I_mod_ef"] / 0.98
    t0, k = TM.REGRA_EU["acima_c"], TM.REGRA_EU["pct_por_c"]
    f = lambda T_: min(1.0, max(0.0, 1 - (T_ - t0) * k / 100.0)) if T_ > t0 else 1.0      # noqa: E731
    n = sg["n_sim"]
    def t_lim(nn):
        if nn <= 0:
            return None
        x = sg["I"] / (nn * In * 0.98)
        return t0 + (1 - x) * 100.0 / k if x <= 1 else None
    linhas = [(T_, n * In * f(T_) * 0.98, (n - 1) * In * f(T_) * 0.98) for T_ in (temps or (35, 40, 42, 44, 47))]
    return dict(In=In, linhas=linhas, T_N=t_lim(n), T_N1=t_lim(n - 1), I=sg["I"], n=n)


def frase_modulos(sg, nm_, est, lang):
    if sg["n_desl"]:
        return T(lang,
            f"{'✔' if sg['atende'] else '✖'} Módulos – pior caso ({nm_}, {sg['I']:.0f} A): {sg['n_lig']} necessários. Escolha do engenheiro: "
            f"{sg['n_tot']} instalados, {sg['n_sim']} ligados e {sg['n_desl']} desligado(s) de reserva (entra no lugar do que falhar) → "
            f"{sg['n_sim'] * sg['I_mod_ef']:.0f} A.",
            f"{'✔' if sg['atende'] else '✖'} Modules – worst case ({nm_}, {sg['I']:.0f} A): {sg['n_lig']} required. Engineer's choice: "
            f"{sg['n_tot']} installed, {sg['n_sim']} running and {sg['n_desl']} switched off as standby (replaces a failed one) → "
            f"{sg['n_sim'] * sg['I_mod_ef']:.0f} A.")
    q = n1_temperatura(sg, est)
    capN, capN1 = sg["n_sim"] * sg["I_mod_ef"], (sg["n_sim"] - 1) * sg["I_mod_ef"]
    tN = (f"{q['T_N']:.1f}" if q["T_N"] else "–")
    tN1 = (f"{q['T_N1']:.1f}" if q["T_N1"] else "–")
    mg = float(sg.get("margem", 1.0) or 1.0)
    Im = float(sg.get("I_margem", sg["I"]))
    # v1.54.0 (banca H3): a margem vale também no caso ATP; N+1 só se N−1 módulos ≥ I × margem – as duas leituras quando não fecham
    lt = sg.get("leitura", "")
    n_sm = int(sg.get("n_lig_sem_margem", sg["n_lig"]))
    if lt == "n1_com_margem":
        pt_ = (f"{sg['n_sim']} ligados = {sg['n_lig']} necessários com a margem {mg:g} + {sg['n_sim'] - sg['n_lig']} redundante "
               f"(N+1 com margem: com 1 em falha {capN1:.0f} A ≥ {Im:.0f} A).")
        en_ = (f"{sg['n_sim']} running = {sg['n_lig']} required with the {mg:g} margin + {sg['n_sim'] - sg['n_lig']} redundant "
               f"(N+1 with margin: with 1 failed {capN1:.0f} A ≥ {Im:.0f} A).")
    elif lt == "n_com_margem_sem_reserva":
        pt_ = (f"leitura adotada: {sg['n_sim']} módulos COM a margem {mg:g} ({capN:.0f} A ≥ {Im:.0f} A) e SEM reserva – com 1 em falha "
               f"{capN1:.0f} A < {Im:.0f} A." + (f" Leitura alternativa: {n_sm} + {sg['n_sim'] - n_sm} (N+1) SEM margem ({capN1:.0f} A ≥ "
                                                 f"{sg['I']:.0f} A sem margem). Não se declaram as duas ao mesmo tempo." if sg.get("leitura_alt") else ""))
        en_ = (f"adopted reading: {sg['n_sim']} modules WITH the {mg:g} margin ({capN:.0f} A ≥ {Im:.0f} A) and WITHOUT redundancy – with "
               f"1 failed {capN1:.0f} A < {Im:.0f} A." + (f" Alternative reading: {n_sm} + {sg['n_sim'] - n_sm} (N+1) WITHOUT margin "
                                                         f"({capN1:.0f} A ≥ {sg['I']:.0f} A without margin). Both are not claimed at once." if sg.get("leitura_alt") else ""))
    elif lt == "sem_margem":
        pt_ = f"{sg['n_sim']} ligados atendem {sg['I']:.0f} A SEM a margem {mg:g} ({capN:.0f} A < {Im:.0f} A) e sem reserva."
        en_ = f"{sg['n_sim']} running meet {sg['I']:.0f} A WITHOUT the {mg:g} margin ({capN:.0f} A < {Im:.0f} A) and without redundancy."
    else:
        pt_ = f"{sg['n_sim']} ligados NÃO atendem ({capN:.0f} A < {sg['I']:.0f} A)."
        en_ = f"{sg['n_sim']} running do NOT meet the need ({capN:.0f} A < {sg['I']:.0f} A)."
    return T(lang,
        f"{'✔' if sg['atende'] else ('⚠' if sg.get('atende_sem_margem') else '✖')} Módulos – pior caso ({nm_}, {sg['I']:.0f} A; × {mg:g} = "
        f"{Im:.0f} A): {sg['n_lig']} necessários com margem ({n_sm} sem margem); " + pt_ + " "
        f"Com ar ≤ 40 °C: {sg['n_sim']} × {q['In']:g} A × 0,98 = {capN:.0f} A. Acima de 40 °C, pela redução PREMISSA de −3 %/°C (o "
        f"fabricante não declara a curva – pedida), a redundância cobre {sg['I']:.0f} A até ≈ {tN1} °C de ar na entrada e os {sg['n_sim']} "
        f"módulos até ≈ {tN} °C (tabela N / N−1 na seção 7 do documento mestre). 0,98 = limite da referência no modelo (PREMISSA).",
        f"{'✔' if sg['atende'] else ('⚠' if sg.get('atende_sem_margem') else '✖')} Modules – worst case ({nm_}, {sg['I']:.0f} A; × {mg:g} = "
        f"{Im:.0f} A): {sg['n_lig']} required with margin ({n_sm} without margin); " + en_ + " "
        f"With inlet air ≤ 40 °C: {sg['n_sim']} × {q['In']:g} A × 0.98 = {capN:.0f} A. Above 40 °C, with an ASSUMED derating of −3 %/°C "
        f"(the manufacturer does not state the curve – requested), the redundancy covers {sg['I']:.0f} A up to ≈ {tN1} °C inlet air and the "
        f"{sg['n_sim']} modules up to ≈ {tN} °C (N / N−1 table in section 7 of the master document). 0.98 = reference limit in the model (ASSUMPTION).")


def caso_projeto(est) -> Dict[str, Any]:
    """v1.54.0 (banca H4): AHF ideal (o ATP) × caso de PROJETO (THDi residual realista sobre a carga simulada com o AHF ligado).
    TDD_projeto = residual × I1 dos inversores / IL. Classe IEEE 519 pela Isc do caso (trafo + rede) e IL de projeto, com a banda
    de 10 % da fronteira (ativo.classe_ieee519)."""
    from .ativo import classe_ieee519
    b = est.get("base") or {}
    cs = {c["id"]: c for c in est["casos"]}
    c = cs.get("R") or est["casos"][0]
    rs = b.get("residual") or {}
    IL = float(c.get("IL_proj") or c["com"].get("I1_rede_rms") or 1.0)
    isc = c["r"].isc()
    cl = classe_ieee519(isc / IL)
    w = c["com"]
    tdd_ideal = w["THDi_rede_%"] * w["I1_rede_rms"] / IL
    res_pct = float(rs.get("pct") or 0)
    tdd_proj = res_pct * w.get("I1_inv_rms", w["I1_rede_rms"]) / IL if res_pct else None
    return dict(caso=c["id"], IL=IL, isc=isc, classe=cl, tdd_ideal=tdd_ideal, tdd_proj=tdd_proj, residual=rs,
                ok=(tdd_proj is not None and tdd_proj <= cl["tdd"] + 0.05))


def caso_projeto_txt(est, lang="pt") -> List[str]:
    out = []
    try:
        cp = caso_projeto(est)
    except Exception:                                   # noqa: BLE001
        return out
    b = est.get("base") or {}
    cl, rs = cp["classe"], cp["residual"]
    _tp = {"garantido": ("garantido pelo fabricante", "guaranteed by the manufacturer"),
           "tipico": ("típico do fabricante, NÃO garantido", "manufacturer's typical value, NOT guaranteed"),
           "premissa": ("PREMISSA de literatura 4–7 % [2]", "literature ASSUMPTION 4–7 % [2]")}.get(rs.get("tipo"), ("", ""))
    _cl_pt = (f" – {cl['motivo']}" if cl["severa"] else "")
    _cl_en = (f" – Isc/IL within 10 % of the {cl['fronteira']:g} boundary: the stricter class applies (TDD {cl['tdd']:g} % instead of "
              f"{cl['tdd_sem_banda']:g} %)" if cl["severa"] else "")
    _rd = T(lang, " (rede a montante infinita – PREMISSA otimista)" if b.get("rede_infinita") else "",
            " (infinite upstream grid – optimistic ASSUMPTION)" if b.get("rede_infinita") else "")
    sim = "✔" if cp["ok"] and rs.get("tipo") == "garantido" else ("⚠" if cp["tdd_proj"] is not None and (cp["ok"] or rs.get("tipo") != "garantido") else "✖")
    _comp = any(c["id"] == cp["caso"] and c["r"].modelo_ahf == "completo" for c in est["casos"])
    _m_pt = ("AHF SIMULADO", "um AHF com conversor e controle digital completos, com ganhos, filtro de saída e tempo morto de PREMISSA e sem "
             "validação de campo") if _comp else ("AHF IDEAL", "um AHF ideal (referência por FFT da carga em regime, realimentações sem atraso, "
             "eficiência de 95 % na 50ª PREMISSA)")
    _m_en = ("SIMULATED AHF", "an AHF with full converter and digital control, with ASSUMED gains, output filter and dead time and no field "
             "validation") if _comp else ("IDEAL AHF", "an ideal AHF (reference from an FFT of the steady-state load, feedbacks without delay, "
             "95 % efficiency at the 50th ASSUMED)")
    out.append(T(lang,
        f"{sim} Desempenho – {_m_pt[0]} × caso de PROJETO (caso {cp['caso']}): o ATP representa {_m_pt[1]} – TDD {cp['tdd_ideal']:.1f} % é o LIMITE SUPERIOR de "
        f"desempenho, não a previsão. Caso de projeto com o THDi residual de {rs.get('pct', 0):g} % ({_tp[0]}): TDD ≈ "
        + (f"{cp['tdd_proj']:.1f} %" if cp["tdd_proj"] is not None else "–") + f" × limite {cl['tdd']:g} % (Isc/IL = {cp['isc'] / cp['IL']:.1f}"
        + _rd + f"; IL = {cp['IL']:.0f} A){_cl_pt}. Exigir do fabricante o THDi residual GARANTIDO à carga nominal ≤ {cl['tdd']:g} %.",
        f"{sim} Performance – {_m_en[0]} × DESIGN case (case {cp['caso']}): the ATP represents {_m_en[1]} – TDD {cp['tdd_ideal']:.1f} % is the UPPER BOUND "
        f"of performance, not the prediction. Design case with a residual THDi of {rs.get('pct', 0):g} % ({_tp[1]}): TDD ≈ "
        + (f"{cp['tdd_proj']:.1f} %" if cp["tdd_proj"] is not None else "–") + f" × limit {cl['tdd']:g} % (Isc/IL = {cp['isc'] / cp['IL']:.1f}"
        + _rd + f"; IL = {cp['IL']:.0f} A){_cl_en}. The manufacturer must GUARANTEE the residual THDi at rated load ≤ {cl['tdd']:g} %."))
    # v1.54.0 (banca H5): casos de premissa rodados automaticamente – o que cada um muda no dimensionamento
    cs = {c["id"]: c for c in est["casos"]}
    sg = sugestao(est)
    for k in ("P0", "Rz", "Rh", "Rw", "Ru"):
        c = cs.get(k)
        if not c:
            continue
        cap_m = c["cap"] * 0.98
        mg = float(b.get("margem", 1.0) or 1.0)
        nec_m = c["I_nec"] * mg
        nm = c["nome"] if lang == "pt" else c["nome_en"]
        rep_ = c["lim"] < 0.999 or c["com"]["THDi_rede_%"] > float(b.get("alvo_thd") or 8.0) or nec_m > cap_m
        if k == "P0":
            out.append(T(lang,
                f"{'✖' if rep_ else '✔'} {nm} (caso automático – entrada do inversor é PREMISSA): AHF precisa de {c['I_nec']:.0f} A "
                f"(× {mg:g} = {nec_m:.0f} A) de {cap_m:.0f} A; THDi da rede com o AHF {c['com']['THDi_rede_%']:.1f} %"
                + ("; NÃO ATENDE – a compra fica CONDICIONADA a impedância de entrada ≥ 3 % (reator CA ou indutor CC) confirmada na placa/manual "
                   "dos inversores; mais módulos não resolvem o di/dt." if rep_ else "; atende mesmo sem reator."),
                f"{'✖' if rep_ else '✔'} {nm} (automatic case – the drive input is an ASSUMPTION): the AHF needs {c['I_nec']:.0f} A "
                f"(× {mg:g} = {nec_m:.0f} A) of {cap_m:.0f} A; grid THDi with the AHF {c['com']['THDi_rede_%']:.1f} %"
                + ("; NOT MET – the purchase is CONDITIONAL on a drive input impedance ≥ 3 % (AC reactor or DC choke) confirmed on the "
                   "drive nameplate/manual; more modules do not solve the di/dt." if rep_ else "; met even without reactors.")))
        else:
            gov = bool(sg) and sg.get("caso") == k
            out.append(T(lang,
                f"{'⚠' if rep_ else '✔'} {nm} (caso automático de premissa): AHF precisa de {c['I_nec']:.0f} A (× {mg:g} = {nec_m:.0f} A) de "
                f"{cap_m:.0f} A; THDi da rede {c['sem']['THDi_rede_%']:.1f} → {c['com']['THDi_rede_%']:.1f} %, THDv {c['sem']['THDv_%']:.1f} → "
                f"{c['com']['THDv_%']:.1f} %" + ("; É O PIOR CASO e governa a quantidade de módulos." if gov else
                                                 "; entra no pior caso da sugestão de módulos (não governa).")
                + (" NÃO cabe com a margem nos módulos ligados." if nec_m > cap_m else ""),
                f"{'⚠' if rep_ else '✔'} {nm} (automatic assumption case): the AHF needs {c['I_nec']:.0f} A (× {mg:g} = {nec_m:.0f} A) of "
                f"{cap_m:.0f} A; grid THDi {c['sem']['THDi_rede_%']:.1f} → {c['com']['THDi_rede_%']:.1f} %, THDv {c['sem']['THDv_%']:.1f} → "
                f"{c['com']['THDv_%']:.1f} %" + ("; it IS THE WORST CASE and governs the module count." if gov else
                                                 "; included in the module sizing worst case (does not govern).")
                + (" It does NOT fit with the margin in the running modules." if nec_m > cap_m else "")))
    return out


def conclusoes(est, lang="pt") -> List[str]:
    out = []
    alvo = float((est.get("base") or {}).get("alvo_thd") or 8.0)
    cs = {c["id"]: c for c in est["casos"]}
    sg = sugestao(est)
    if sg:                                              # v1.49.0: sugestão da plataforma × escolha do engenheiro
        nm_ = sg["nome"] if lang == "pt" else sg["nome_en"]
        out.append(frase_modulos(sg, nm_, est, lang))
    out += caso_projeto_txt(est, lang)                  # v1.54.0 (banca H4/H5)
    if (est.get("base") or {}).get("sem_medicao"):      # v1.64.0 (REQ-SIM-044): sem medição o resultado sai em faixa
        from . import sem_medicao as _SM
        out += _SM.texto(_SM.faixa(est["casos"]), lang)
    rt = regime_termico(est)
    SW = ((rt or {}).get("d") or {}).get("sw", "IGBT")
    if rt and rt.get("op"):                             # v1.49.1: regime térmico no pior caso
        o, d = rt["op"], rt["d"]
        ok = o["T_igbt"] <= d["T_lim"] + 0.5 and not o["limitado"]
        out.append(T(lang,
            f"{'✔' if ok else '✖'} Térmica dos módulos (pior caso, ar a {rt['T_ar']:.0f} °C, set point {rt['limite_pct']:.0f} % = "
            f"{rt['I_limite']:.0f} A): {o['I']:.0f} A por módulo = {o['carga_pct']:.0f} % → {SW} ≈ {o['T_igbt']:.0f} °C "
            f"(limite {d['T_lim']:.0f} °C, {d['fonte_T_lim']}); corrente máxima nessa temperatura do ar ≈ {rt['I_max_T_ar']:.0f} A"
            + ("; o set point CORTA a corrente necessária." if o["limitado"] else ".")
            + f" De 80 % para 100 % o {SW} sobe ≈ {rt['dT_80_100']:.0f} °C."
            + "".join(f" Sensibilidade (modelo pelo ponto de campo – ar do ensaio e limite do {SW} são PREMISSAS): ≈ {v['I_max_T_ar']:.0f} A "
                      f"por módulo a {rt['T_ar']:.0f} °C = {v['I_max_T_ar'] * rt['n_sim'] * 0.98:.0f} A com {rt['n_sim']} módulos – por isso "
                      "pedimos ao fabricante a curva e os limiares de proteção." for v in (rt.get("sens") or {}).values()
                      if rt.get("base") == "fabricante"),
            f"{'✔' if ok else '✖'} Module thermal regime (worst case, air at {rt['T_ar']:.0f} °C, set point {rt['limite_pct']:.0f} % = "
            f"{rt['I_limite']:.0f} A): {o['I']:.0f} A per module = {o['carga_pct']:.0f} % → {SW} ≈ {o['T_igbt']:.0f} °C "
            f"(limit {d['T_lim']:.0f} °C{', ASSUMPTION' if 'premissa' in str(d.get('fonte_T_lim', '')).lower() else ''}); maximum current at this air temperature ≈ {rt['I_max_T_ar']:.0f} A"
            + ("; the set point CUTS the needed current." if o["limitado"] else ".")
            + f" From 80 % to 100 % the {SW} rises ≈ {rt['dT_80_100']:.0f} °C."
            + "".join(f" Sensitivity (model from the field point – test air and {SW} limit are ASSUMPTIONS): ≈ {v['I_max_T_ar']:.0f} A "
                      f"per module at {rt['T_ar']:.0f} °C = {v['I_max_T_ar'] * rt['n_sim'] * 0.98:.0f} A with {rt['n_sim']} modules – this is why "
                      "we ask the manufacturer for the curve and the protection thresholds." for v in (rt.get("sens") or {}).values()
                      if rt.get("base") == "fabricante")))
    if rt and rt.get("cenarios"):                       # v1.49.4: sala → painel → módulo
        cz = {c_["sala"]: c_ for c_ in rt["cenarios"]}
        okc = all(c_["ok"] for c_ in rt["cenarios"] if c_["sala"] == "climatizada")
        # v1.53.1 (auditoria RFQ, achado 18): com N instalados, cenário que pede mais (ou nenhum atende) = ATENÇÃO, não OK
        _nok = [c_ for c_ in rt["cenarios"] if not c_["n_nec"] or c_["n_nec"] > rt["n_sim"]]
        _sim = "✖" if not okc else ("⚠" if _nok else "✔")
        # v1.53.1 (auditoria 2, achado 1): a conclusão vale para a SALA REAL; os outros tipos de sala são só informativos
        _ti = (est.get("base") or {}).get("term_in") or {}
        _sr = _ti.get("sala", "climatizada")
        _pr_an = ((rt.get("anual") or {}).get("principal") or {})
        if _sr in cz:
            c_r = cz[_sr]
            _sim = "✔" if (c_r["n_nec"] and c_r["n_nec"] <= rt["n_sim"]) else "⚠"
        elif _pr_an.get("n"):
            _sim = "✔" if _pr_an.get("h_atende") == _pr_an.get("n") else "⚠"
        _info = _sr not in ("climatizada",) or bool(_nok)
        sal = lambda c_, l_: (f"{c_['T_sala']:.0f} °C → módulo {c_['T_ar']:.0f} °C → {SW} {c_['T_igbt']:.0f} °C, "   # noqa: E731
                              + (f"{c_['n_nec']} módulos ligados necessários" if c_["n_nec"] else ("nenhuma quantidade atende" if l_ == "pt" else "no quantity works"))
                              + (f" – NÃO atende com os {rt['n_sim']} instalados" if (not c_["n_nec"] or c_["n_nec"] > rt["n_sim"]) else "")
                              if l_ == "pt" else
                              f"{c_['T_sala']:.0f} °C → module {c_['T_ar']:.0f} °C → {SW} {c_['T_igbt']:.0f} °C, "
                              + (f"{c_['n_nec']} running modules needed" if c_["n_nec"] else "no quantity works")
                              + (f" – NOT met with the {rt['n_sim']} installed" if (not c_["n_nec"] or c_["n_nec"] > rt["n_sim"]) else ""))
        out.append(T(lang,
            f"{_sim} Sala do filtro (caso de projeto {rt['I_proj']:.0f} A, {rt['n_sim']} módulos ligados a "
            f"{rt['carga_proj']:.0f} %; painel +{rt['dT_painel']:.0f} °C): o ar na entrada dos módulos admite no máximo "
            f"{rt['T_ar_max_proj']:.0f} °C (pior caso {rt['T_ar_max']:.0f} °C), ou seja, sala até ≈ {rt['T_ar_max_proj'] - rt['dT_painel']:.0f} °C. "
            + (f"Sala real: {NOME_SALA.get(_sr, (_sr, _sr))[0]}"
               + (f" – {_pr_an['h_atende']} de {_pr_an['n']} h/ano com a TDD no limite (ano típico, seção 3.5). " if _pr_an.get("n") and _sr not in cz else ". ")
               + "Outros tipos de sala, só informativo: " if _info else "")
            + f"Climatizada {sal(cz['climatizada'], 'pt')}; ventilada (ar externo {rt['T_ext']:.0f} + 5 °C) {sal(cz['ventilada'], 'pt')}; "
            f"fechada sem climatização (+10 °C) {sal(cz['fechada'], 'pt')}. Capacitores e ventiladores: vida ≈ {cz['climatizada']['vida']:.1f} / "
            f"{cz['ventilada']['vida']:.1f} / {cz['fechada']['vida']:.1f} × a de 35 °C – mais módulos não recuperam essa vida, só ar mais frio.",
            f"{_sim} Filter room (design case {rt['I_proj']:.0f} A, {rt['n_sim']} running modules at "
            f"{rt['carga_proj']:.0f} %; panel +{rt['dT_painel']:.0f} °C): the module inlet air can be at most "
            f"{rt['T_ar_max_proj']:.0f} °C (worst case {rt['T_ar_max']:.0f} °C), i.e. room up to ≈ {rt['T_ar_max_proj'] - rt['dT_painel']:.0f} °C. "
            + (f"Actual room: {NOME_SALA.get(_sr, (_sr, _sr))[1]}"
               + (f" – {_pr_an['h_atende']} of {_pr_an['n']} h/year with TDD within the limit (typical year, section 3.5)." if _pr_an.get("n") and _sr not in cz else ".")
               if _info else "")
            # v1.53.1 (auditoria RFQ, M20): ao fabricante só a sala real – os outros tipos de sala ficam no documento PT
            + ((f" {sal(cz[_sr], 'en')}. Capacitors and fans: life ≈ {cz[_sr]['vida']:.1f} × that at 35 °C." if _sr in cz else "")
               if _info else
               f"Air-conditioned {sal(cz['climatizada'], 'en')}; ventilated (outdoor {rt['T_ext']:.0f} + 5 °C) {sal(cz['ventilada'], 'en')}; "
               f"closed, not conditioned (+10 °C) {sal(cz['fechada'], 'en')}. Capacitors and fans: life ≈ {cz['climatizada']['vida']:.1f} / "
               f"{cz['ventilada']['vida']:.1f} / {cz['fechada']['vida']:.1f} × that at 35 °C – more modules do not recover this life, only cooler air.")))
    cal = (est.get("base") or {}).get("calib") or {}
    if cal:                                             # v1.48.9: o modelo do inversor confere com a literatura?
        out.append(T(lang, f"{'✔' if cal['ok'] else '✖'} Calibração do modelo dos inversores em barra firme: THDi {cal[0]:.0f} % sem reator "
                           f"(literatura 90–120 %) e {cal[3]:.0f} % com reator 3 % (literatura 35–45 %)"
                           + ("." if cal["ok"] else " – FORA da literatura: o dimensionamento abaixo não é confiável; revisar o capacitor CC/reator."),
                     f"{'✔' if cal['ok'] else '✖'} Drive model calibration on a stiff bus: THDi {cal[0]:.0f} % without reactor "
                     f"(literature 90–120 %) and {cal[3]:.0f} % with 3 % reactor (literature 35–45 %)"
                     + ("." if cal["ok"] else " – OUTSIDE the literature: the sizing below is not reliable; review DC capacitor/reactor.")))
    for c in est["casos"]:                              # v1.64.0: regime e saturação da modulação (nível completo), em todos os casos
        nm = c["nome"] if lang == "pt" else c["nome_en"]
        if c.get("regime") and not c["regime"].get("ok", True):
            out.append(T(lang, f"✖ {nm}: a simulação não chegou ao regime permanente no tempo simulado – os números deste caso são só indicativos.",
                         f"✖ {nm}: the simulation did not reach steady state within the simulated time – the figures of this case are indicative only."))
        _ms = (c.get("conferencias") or {}).get("modulacao_saturada_pct") or 0.0
        if _ms >= 5:
            out.append(T(lang, f"✖ {nm}: tensão do conversor no limite em {_ms:.0f} % do tempo – resultado sensível à tensão CC e ao indutor do "
                               "filtro (PREMISSA); confirmar com o fabricante.",
                         f"✖ {nm}: converter voltage at its limit {_ms:.0f} % of the time – result sensitive to the DC voltage and filter "
                         "inductor (ASSUMPTION); confirm with the manufacturer."))
    for c in est["casos"]:
        if c["id"] in ("P0", "Rz", "Rh", "Rw", "Ru") and c["id"] in ((est.get("base") or {}).get("extras") or []):
            continue                                    # v1.54.0: já descritos em caso_projeto_txt (casos de premissa)
        nm = c["nome"] if lang == "pt" else c["nome_en"]
        sobra = c["cap"] - c["I_nec"]
        if c["lim"] < 0.999:
            out.append(T(lang, f"✖ {nm}: o AHF precisaria de {c['I_nec']:.0f} A de harmônicas e tem {c['cap']:.0f} A ativos – "
                               f"opera LIMITADO ({100 * c['lim']:.0f} % da referência)"
                               + (f" e não atinge a meta (THDi da rede {c['com']['THDi_rede_%']:.1f} %)." if c["com"]["THDi_rede_%"] > alvo else
                                  f"; a THDi da rede ({c['com']['THDi_rede_%']:.1f} %) atende a meta de {alvo:g} %, mas o AHF fica 100 % carregado – sem folga."),
                         f"✖ {nm}: the AHF would need {c['I_nec']:.0f} A of harmonic current and has {c['cap']:.0f} A active – it runs "
                         f"CURRENT-LIMITED ({100 * c['lim']:.0f} % of reference)"
                         + (f" and misses the target (grid THDi {c['com']['THDi_rede_%']:.1f} %)." if c["com"]["THDi_rede_%"] > alvo else
                            f"; grid THDi ({c['com']['THDi_rede_%']:.1f} %) meets the {alvo:g} % target, but the AHF is 100 % loaded – no margin.")))
        elif c["com"]["THDi_rede_%"] > alvo:
            out.append(T(lang, f"✖ {nm}: o AHF tem capacidade ({c['I_nec']:.0f} A de {c['cap']:.0f} A), mas entrega só "
                               f"{c['com'].get('I AHF saída (A rms)', 0):.0f} A eficaz e a THDi da rede fica {c['com']['THDi_rede_%']:.1f} % "
                               f"(meta {alvo:g} %): o conversor não consegue seguir a referência nas comutações dos retificadores (di/dt da corrente e "
                               "limite de tensão do conversor).",
                         f"✖ {nm}: the AHF has the capacity ({c['I_nec']:.0f} A of {c['cap']:.0f} A) but only delivers "
                         f"{c['com'].get('I AHF saída (A rms)', 0):.0f} A rms and grid THDi stays at {c['com']['THDi_rede_%']:.1f} % "
                         f"(target {alvo:g} %): the converter cannot follow the reference at the rectifier commutations (current di/dt and "
                         "converter voltage limit)."))
        else:
            out.append(T(lang, f"✔ {nm}: AHF precisa de {c['I_nec']:.0f} A de {c['cap']:.0f} A (folga {sobra:.0f} A, sem margem); THDi da rede "
                               f"{c['sem']['THDi_rede_%']:.1f} % → {c['com']['THDi_rede_%']:.1f} % ({'modelo completo' if c['r'].modelo_ahf == 'completo' else 'AHF ideal'}); THDv {c['sem']['THDv_%']:.1f} % → {c['com']['THDv_%']:.1f} %.",
                         f"✔ {nm}: AHF needs {c['I_nec']:.0f} A out of {c['cap']:.0f} A (headroom {sobra:.0f} A, no margin); grid THDi "
                         f"{c['sem']['THDi_rede_%']:.1f} % → {c['com']['THDi_rede_%']:.1f} % ({'full model' if c['r'].modelo_ahf == 'completo' else 'ideal AHF'}); THDv {c['sem']['THDv_%']:.1f} % → {c['com']['THDv_%']:.1f} %."))
    if "P0" in cs and "P3" in cs:
        a, b = cs["P0"], cs["P3"]
        ka = "I_inv_pico"
        if b["I_nec"] < a["I_nec"]:
            out.append(T(lang, f"Reator de entrada 3 %: reduz a corrente harmônica que o AHF precisa compensar de {a['I_nec']:.0f} A para {b['I_nec']:.0f} A "
                               f"({100 * (1 - b['I_nec'] / a['I_nec']):.0f} % menos) e o di/dt que o conversor precisa seguir.",
                         f"3 % input reactor: cuts the harmonic current the AHF must supply from {a['I_nec']:.0f} A to {b['I_nec']:.0f} A "
                         f"({100 * (1 - b['I_nec'] / a['I_nec']):.0f} % less) and the di/dt that the converter must follow."))
        else:
            out.append(T(lang, f"⚠ Reator de entrada 3 % COM o AHF ligado: a corrente harmônica dos inversores fica {b['I_nec']:.0f} A (sem reator {a['I_nec']:.0f} A). "
                               "O AHF deixa a tensão senoidal e o reator com o capacitor do barramento CC ressoa perto da 6ª harmônica – "
                               "o inversor passa a puxar MAIS 5ª e 7ª. Sem AHF o reator reduz as harmônicas como esperado. Depende do capacitor CC "
                               "real (ver caso de sensibilidade) – confirmar no manual do inversor.",
                         f"⚠ 3 % input reactor WITH the AHF running: drive harmonic current is {b['I_nec']:.0f} A (without reactor {a['I_nec']:.0f} A). "
                         "The AHF makes the voltage sinusoidal and the reactor resonates with the DC-link capacitor near the 6th harmonic – "
                         "the drive draws MORE 5th and 7th. Without the AHF the reactor reduces harmonics as expected. Depends on the actual "
                         "DC capacitor (see sensitivity case) – confirm in the drive manual."))
    for c in est["casos"]:
        s, w = c["sem"], c["com"]
        k = "I EMC inv. total (A rms)"
        if k in s and k in w and w[k] > 1.3 * s[k]:
            nm = c["nome"] if lang == "pt" else c["nome_en"]
            out.append(T(lang, f"⚠ {nm}: corrente nos capacitores EMC dos inversores sobe de {s[k]:.1f} A para {w[k]:.1f} A eficaz com o AHF "
                               "(soma de todos os inversores) – conferir a corrente admissível do filtro RFI no manual do inversor.",
                         f"⚠ {nm}: current in the drives' EMC capacitors rises from {s[k]:.1f} A to {w[k]:.1f} A rms with the AHF "
                         "(all drives together) – check the RFI filter current rating in the drive manual."))
    for c in est["casos"]:                          # modo comum: o AHF muda a corrente para o PE?
        s, w = c["sem"], c["com"]
        k = "I modo comum inversores (A rms)"
        if k in s and k in w:
            nm = c["nome"] if lang == "pt" else c["nome_en"]
            d = w[k] / max(s[k], 1e-6)
            out.append(T(lang, f"{'⚠' if d > 1.3 else '✔'} {nm}: corrente de modo comum dos inversores para o PE {s[k]:.1f} A → {w[k]:.1f} A eficaz "
                               f"com o AHF (pico {w.get('I modo comum inversores (A pico)', 0):.0f} A; capacitores Y {w.get('I capacitores Y (A rms)', 0):.1f} A).",
                         f"{'⚠' if d > 1.3 else '✔'} {nm}: drive common-mode current to PE {s[k]:.1f} A → {w[k]:.1f} A rms with the AHF "
                         f"(peak {w.get('I modo comum inversores (A pico)', 0):.0f} A; Y capacitors {w.get('I capacitores Y (A rms)', 0):.1f} A)."))
    thd_med = (est.get("base") or {}).get("thdi_med")
    if thd_med and ("M0" in cs or "M3" in cs):
        # v1.48.4: cruza medição × placa × ATP – compara com o modelo da configuração DECLARADA (com reator = M3)
        com_reator = bool((est.get("base") or {}).get("reator_declarado", True))
        ref = cs.get("M3" if com_reator else "M0") or cs.get("M0") or cs.get("M3")
        mod = ref["sem"]["THDi_rede_%"]
        d = abs(thd_med - mod) / max(mod, 1e-6)
        if d <= 0.30:
            out.append(T(lang, f"✔ Medição × placa × ATP conferem: THDi medida {thd_med:.0f} % × modelo da configuração declarada "
                               f"{mod:.0f} % (diferença {100 * d:.0f} %, tolerância 30 %).",
                         f"✔ Measurement × nameplate × ATP agree: measured THDi {thd_med:.0f} % × model of the declared configuration "
                         f"{mod:.0f} % (difference {100 * d:.0f} %, tolerance 30 %)."))
        else:
            out.append(T(lang, f"✖ Medição × placa × ATP NÃO conferem: THDi medida {thd_med:.0f} % × modelo da configuração declarada "
                               f"{mod:.0f} % (diferença {100 * d:.0f} %, tolerância 30 %; literatura 6 pulsos: sem reator 90–120 %, com reator "
                               "35–45 %). Ou a medição está errada, ou a placa (reator/indutor CC) não é a declarada. A medição NÃO deve ser "
                               "usada até confirmar a placa e refazer a medição classe A.",
                         f"✖ Measurement × nameplate × ATP do NOT agree: measured THDi {thd_med:.0f} % × model of the declared configuration "
                         f"{mod:.0f} % (difference {100 * d:.0f} %, tolerance 30 %; literature 6-pulse: no reactor 90–120 %, with reactor "
                         "35–45 %). Either the measurement is wrong or the nameplate (reactor/DC choke) is not as declared. The measurement "
                         "must NOT be used until the nameplate is confirmed and a class A measurement is repeated."))
    c3 = cs.get("R") or cs.get("P3") or est["casos"][-1]
    w = c3["com"]
    r = c3["r"]
    out.append(T(lang, f"Ressonância do filtro de saída do AHF com a rede ≈ {r.f_res_lcl() / 1e3:.1f} kHz: acima da 50ª harmônica "
                       f"({r.f1 * 50 / 1e3:.1f} kHz) e abaixo do chaveamento ({r.fs / 1e3:g} kHz), como pretendido (o filtro atenua o chaveamento); "
                       "a validar pelo fabricante (amortecimento, variação da impedância da rede, tolerâncias L/C, vários módulos).",
                 f"AHF output filter resonance with the grid ≈ {r.f_res_lcl() / 1e3:.1f} kHz: above the 50th harmonic "
                 f"({r.f1 * 50 / 1e3:.1f} kHz) and below switching ({r.fs / 1e3:g} kHz), as intended (the filter attenuates switching); to be "
                 "validated by the manufacturer (damping, grid impedance variation, L/C tolerances, several modules)."))
    out.append(T(lang, f"Transformador: fator de perdas por correntes parasitas (IEEE C57.110, Σ(Ih/IR)²h²) até a 50ª = {w['F_HL trafo até h50 (Σ(Ih/IR)²h²)']:.2f} "
                       f"com AHF (sem: {c3['sem']['F_HL trafo até h50 (Σ(Ih/IR)²h²)']:.2f}); acima da 50ª (chaveamento, limite superior) = "
                       f"{w['F_HL trafo acima de h50 (lim. sup.)']:.2f} (sem AHF: {c3['sem']['F_HL trafo acima de h50 (lim. sup.)']:.2f}). O AHF REDUZ o aquecimento "
                       "por harmônicas e quase não muda a parcela acima da 50ª, que vem do chaveamento dos INVERSORES. Essa parcela usa h² "
                       "(IEEE C57.110), que superestima as perdas em kHz (efeito pelicular) – é um teto, não o valor real.",
                 f"Transformer: eddy-current loss factor (IEEE C57.110, Σ(Ih/IR)²h²) up to the 50th = {w['F_HL trafo até h50 (Σ(Ih/IR)²h²)']:.2f} "
                 f"with AHF (without: {c3['sem']['F_HL trafo até h50 (Σ(Ih/IR)²h²)']:.2f}); above the 50th (switching, upper bound) = "
                 f"{w['F_HL trafo acima de h50 (lim. sup.)']:.2f} (without AHF: {c3['sem']['F_HL trafo acima de h50 (lim. sup.)']:.2f}). The AHF REDUCES "
                 "harmonic heating and barely changes the share above the 50th, which comes from the DRIVES' switching. That share uses h² "
                 "(IEEE C57.110), which overstates kHz losses (skin effect) – it is a ceiling, not the real value."))
    return out


# ----------------------------------------------------------------------------------------------- relatório PDF
def carregamento(est, lang="pt"):
    """v1.48.8: tabela de carregamento do AHF por caso – quantos módulos, se trabalha a 100 % e o que limita."""
    b = est.get("base") or {}
    n_tot, n_res = b.get("n_tot"), b.get("n_res", 0)
    lin = [[T(lang, "Caso", "Case"), T(lang, "Módulos inst. / desligados / ligados", "Modules inst. / switched off / running"),
            T(lang, "Capacidade (A)", "Capacity (A)"), T(lang, "Necessária (A)", "Needed (A)"), T(lang, "Entregue (A ef.)", "Delivered (A rms)"),
            T(lang, "Carga dos módulos", "Module loading"), T(lang, "Referência atendida", "Reference met"), T(lang, "Limitação", "Limitation"),
            T(lang, "Módulos necessários", "Modules needed")]]
    for c in est["casos"]:
        r = c["r"]
        cap, nec = c["cap"], c["I_nec"]
        ent = float(c["com"].get("I AHF saída (A rms)", 0) or 0)
        carga = 100 * ent / (cap * 0.98) if cap else 0          # v1.53.1 (achado 18): mesma base da térmica (limite 0,98)
        lim_cap = c["lim"] < 0.999
        lim_didt = ent < 0.9 * min(cap, nec)
        lim = (T(lang, "capacidade", "capacity") if lim_cap else "") + (" + " if lim_cap and lim_didt else "") + \
              (T(lang, "di/dt (sem reator)", "di/dt (no reactor)") if lim_didt else "")
        n_nec = math.ceil(nec / (r.I_mod * 0.98))
        n_rc = max(0, int(n_tot) - n_nec) if n_tot else int(n_res or 0)   # v1.49.8: reserva do caso com os instalados
        txt_n = f"{n_nec} + {n_rc} " + T(lang, "redundante", "redundant") + (T(lang, " (só com reator)", " (reactor needed)") if lim_didt else "")
        mods = (f"{int(n_tot)} / {max(0, int(n_tot) - int(r.n_mod))} / {r.n_mod}" if n_tot else f"– / {n_res} / {r.n_mod}")   # v1.50.0
        lin.append([c["id"], mods, f"{cap:.0f}", f"{nec:.0f}", f"{ent:.0f}", f"{carga:.0f} %", f"{100 * c['lim']:.0f} %",
                    lim or T(lang, "nenhuma", "none"), txt_n])
    return lin


def lim_iec_2_2(h: int) -> float:
    """IEC 61000-2-2 (classe de compatibilidade em BT), % de U1."""
    if h % 2 == 0:
        return {2: 2.0, 4: 1.0, 6: 0.5, 8: 0.5}.get(h, 0.25 * 10 / h + 0.25)
    if h % 3 == 0:
        return {3: 5.0, 9: 1.5, 15: 0.4, 21: 0.3}.get(h, 0.2)
    return {5: 6.0, 7: 5.0, 11: 3.5, 13: 3.0}.get(h, 2.27 * 17 / h - 0.27)


IEEE519_I = [(20, (4.0, 2.0, 1.5, 0.6, 0.3), 5.0), (50, (7.0, 3.5, 2.5, 1.0, 0.5), 8.0), (100, (10.0, 4.5, 4.0, 1.5, 0.7), 12.0),
             (1000, (12.0, 5.5, 5.0, 2.0, 1.0), 15.0), (1e12, (15.0, 7.0, 6.0, 2.5, 1.4), 20.0)]


def lim_ieee519_i(h: int, isc_il: float):
    """IEEE 519-2022 tabela 2 (120 V–69 kV): limite individual (% IL) e TDD. Pares: 25 % do ímpar da faixa (IEEE 519-2014 –
    conservador). v1.54.0 (banca H2): mesma classe do dimensionamento (ativo.limites_ieee519, banda de 10 % na fronteira)."""
    from .ativo import limites_ieee519
    ind, tdd = limites_ieee519(isc_il)
    k = 0 if h < 11 else 1 if h < 17 else 2 if h < 23 else 3 if h < 35 else 4
    v = ind[k] * (0.25 if h % 2 == 0 else 1.0)
    return v, tdd


def analise_harmonica(c, lang="pt"):
    """v1.48.7: tabela por ordem (tensão e corrente, sem → com AHF) com IEC 61000-2-2 / IEEE 519 e índices por faixa."""
    r, s, w = c["r"], c["sem"], c["com"]
    isc = r.isc()                                   # v1.54.0 (banca H2): trafo + rede (Scc informada)
    IL = c.get("IL_proj") or max(s.get("I1_rede_rms", 0), w.get("I1_rede_rms", 0), 1e-6)   # demanda de projeto (mesmo IL do dimensionamento)
    isc_il = isc / IL
    ords = [h for h in range(2, 51) if max(s["hV_%"].get(h, 0), w["hV_%"].get(h, 0)) >= 0.1
            or max(s["hI_A"].get(h, 0), w["hI_A"].get(h, 0)) >= 0.002 * IL or h in (5, 7, 11, 13)]
    lin = [[T(lang, "h", "h"), T(lang, "V sem → com (% U1)", "V without → with (% U1)"), T(lang, "IEC 61000-2-2 (%)", "IEC 61000-2-2 (%)"),
            T(lang, "I sem → com (A)", "I without → with (A)"), T(lang, "I sem → com (% IL)", "I without → with (% IL)"),
            T(lang, "IEEE 519 (% IL)", "IEEE 519 (% IL)")]]
    nv = ni = 0
    for h in ords:
        vs, vw = s["hV_%"].get(h, 0), w["hV_%"].get(h, 0)
        is_, iw = s["hI_A"].get(h, 0), w["hI_A"].get(h, 0)
        lv, (li, _tdd) = lim_iec_2_2(h), lim_ieee519_i(h, isc_il)
        fv, fi = vw > lv, 100 * iw / IL > li
        nv, ni = nv + fv, ni + fi
        m = lambda x, bad: (f"<font color='#c0392b'><b>{x}</b></font>" if bad else x)  # noqa: E731
        lin.append([str(h), m(f"{vs:.2f} → {vw:.2f}", fv), f"{lv:.2f}", f"{is_:.0f} → {iw:.0f}",
                    m(f"{100 * is_ / IL:.1f} → {100 * iw / IL:.1f}", fi), f"{li:.1f}"])
    tdd_s = s["THDi_rede_%"] * s["I1_rede_rms"] / IL
    tdd_w = w["THDi_rede_%"] * w["I1_rede_rms"] / IL
    _l, tdd_lim = lim_ieee519_i(5, isc_il)
    ind = [[T(lang, "Índice", "Index"), T(lang, "Sem AHF", "Without AHF"), T(lang, "Com AHF", "With AHF"), T(lang, "Limite / referência", "Limit / reference")],
           [T(lang, "DHTv até a 50ª (THDv)", "THDv up to 50th"), f"{s['THDv_%']:.2f} %", f"{w['THDv_%']:.2f} %",
            T(lang, "8 % IEEE 519 (< 1 kV) e IEC 61000-2-2; DTT95 10 % PRODIST M8", "8 % IEEE 519 (< 1 kV) and IEC 61000-2-2; DTT95 10 % PRODIST M8")],
           [T(lang, "DHTv 2–9 kHz", "Voltage distortion 2–9 kHz"), f"{s.get('DHTv 2–9 kHz (%)', 0):.3f} %", f"{w.get('DHTv 2–9 kHz (%)', 0):.3f} %",
            T(lang, "1,4 → 0,65 % por grupo de 200 Hz (atribuído à IEC 61000-2-2 A1, rede pública BT – valores não conferidos no texto: "
                    "PREMISSA; instalação industrial: IEC 61000-2-4 classe 2, a conferir)",
              "1.4 → 0.65 % per 200 Hz group (attributed to IEC 61000-2-2 A1, public LV grid – values not checked against the text: "
              "ASSUMPTION; industrial installation: IEC 61000-2-4 class 2, to be checked)")],
           [T(lang, "DHTv 9–150 kHz", "Voltage distortion 9–150 kHz"), f"{s.get('DHTv 9–150 kHz (%)', 0):.3f} %", f"{w.get('DHTv 9–150 kHz (%)', 0):.3f} %",
            T(lang, "IEC 61000-2-2 A2 (sem valor aplicado aqui)", "IEC 61000-2-2 A2 (no value applied here)")],
           [T(lang, "DHTv total até 150 kHz", "Total voltage distortion up to 150 kHz"), f"{s.get('DHTv total até 150 kHz (%)', 0):.2f} %",
            f"{w.get('DHTv total até 150 kHz (%)', 0):.2f} %", "–"],
           [T(lang, "DHTi até a 50ª (THDi da rede)", "Grid THDi up to 50th"), f"{s['THDi_rede_%']:.1f} %", f"{w['THDi_rede_%']:.1f} %",
            T(lang, f"meta do projeto {c.get('alvo', 8):g} %", f"design target {c.get('alvo', 8):g} %")],
           [T(lang, "TDD (IEEE 519)", "TDD (IEEE 519)"), f"{tdd_s:.1f} %", f"{tdd_w:.1f} %",
            T(lang, f"{tdd_lim:g} % (Isc/IL = {isc_il:.1f})", f"{tdd_lim:g} % (Isc/IL = {isc_il:.1f})")],
           [T(lang, "DHTi 2–9 kHz", "Current distortion 2–9 kHz"), f"{s.get('DHTi 2–9 kHz (%)', 0):.3f} %", f"{w.get('DHTi 2–9 kHz (%)', 0):.3f} %", "–"],
           [T(lang, "DHTi 9–150 kHz", "Current distortion 9–150 kHz"), f"{s.get('DHTi 9–150 kHz (%)', 0):.3f} %", f"{w.get('DHTi 9–150 kHz (%)', 0):.3f} %", "–"],
           [T(lang, "DHTi total até 150 kHz", "Total current distortion up to 150 kHz"), f"{s.get('DHTi total até 150 kHz (%)', 0):.1f} %",
            f"{w.get('DHTi total até 150 kHz (%)', 0):.1f} %", "–"]]
    resumo = T(lang, f"Com AHF: {nv} ordem(ns) de tensão acima da IEC 61000-2-2 e {ni} de corrente acima da IEEE 519 "
                     f"(Isc/IL = {isc_il:.1f}; IL = {IL:.0f} A = corrente de demanda de projeto); TDD {tdd_w:.1f} % × {tdd_lim:g} %. Resultado "
                     "preliminar – condicionado à nova medição classe A e ao curto real da concessionária.",
               f"With AHF: {nv} voltage order(s) above IEC 61000-2-2 and {ni} current order(s) above IEEE 519 "
               f"(Isc/IL = {isc_il:.1f}; IL = {IL:.0f} A = design demand current); TDD {tdd_w:.1f} % × {tdd_lim:g} %. Preliminary "
               "result – conditional on the new Class A measurement and the actual utility short-circuit level.")
    return lin, ind, resumo


def graf_harm(c, arq, lang="pt"):
    """v1.48.7: barras por ordem – tensão (% U1) e corrente (A), sem e com AHF, com os limites."""
    plt = _plt()
    s, w = c["sem"], c["com"]
    hs = list(range(2, 51))
    fig, ax = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    x = np.array(hs)
    ax[0].bar(x - 0.2, [s["hV_%"].get(h, 0) for h in hs], 0.4, color="#7f8c8d", label=T(lang, "sem AHF", "without AHF"))
    ax[0].bar(x + 0.2, [w["hV_%"].get(h, 0) for h in hs], 0.4, color="#c0392b", label=T(lang, "com AHF", "with AHF"))
    ax[0].step(x, [lim_iec_2_2(h) for h in hs], where="mid", color="#1e8449", lw=1.2, label="IEC 61000-2-2")
    ax[0].set_ylabel(T(lang, "Tensão (% U1)", "Voltage (% U1)"))
    ax[1].bar(x - 0.2, [s["hI_A"].get(h, 0) for h in hs], 0.4, color="#7f8c8d", label=T(lang, "sem AHF", "without AHF"))
    ax[1].bar(x + 0.2, [w["hI_A"].get(h, 0) for h in hs], 0.4, color="#c0392b", label=T(lang, "com AHF", "with AHF"))
    r = c["r"]
    IL = c.get("IL_proj") or max(s.get("I1_rede_rms", 0), w.get("I1_rede_rms", 0), 1e-6)
    isc_il = r.isc() / IL
    ax[1].step(x, [lim_ieee519_i(h, isc_il)[0] * IL / 100 for h in hs], where="mid", color="#1e8449", lw=1.2, label="IEEE 519")
    ax[1].set_ylabel(T(lang, "Corrente da rede (A ef.)", "Grid current (A rms)"))
    ax[1].set_xlabel(T(lang, "Ordem harmônica", "Harmonic order"))
    for a_ in ax:
        a_.legend(fontsize=8)
        a_.grid(alpha=0.3)
    fig.suptitle(T(lang, f"Harmônicas de tensão e corrente (ATP) – {c['nome']}", f"Voltage and current harmonics (ATP) – {c['nome_en']}"), fontsize=12)
    fig.tight_layout()
    _sem_cientifica(fig)
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


LINHAS_TAB = [
    ("THDi_rede_%", "THDi da rede (%)", "Grid THDi (%)", "{:.1f}"),
    ("THDv_%", "THDv da barra (%)", "Bus THDv (%)", "{:.1f}"),
    ("THDi_inv_%", "THDi dos inversores (%)", "Drive THDi (%)", "{:.1f}"),
    ("DHTv 2–9 kHz (%)", "DHTv 2–9 kHz (%)", "Voltage distortion 2–9 kHz (%)", "{:.3f}"),
    ("DHTv 9–150 kHz (%)", "DHTv 9–150 kHz (%)", "Voltage distortion 9–150 kHz (%)", "{:.3f}"),
    ("DHTi 2–9 kHz (%)", "DHTi 2–9 kHz (%)", "Current distortion 2–9 kHz (%)", "{:.3f}"),
    ("DHTi 9–150 kHz (%)", "DHTi 9–150 kHz (%)", "Current distortion 9–150 kHz (%)", "{:.3f}"),
    ("V_LL 2–9 kHz (V)", "V barra 2–9 kHz (V ef.)", "Bus V 2–9 kHz (V rms)", "{:.1f}"),
    ("V_LL 9–150 kHz (V)", "V barra 9–150 kHz (V ef.)", "Bus V 9–150 kHz (V rms)", "{:.1f}"),
    ("I rede 9–150 kHz (A)", "I rede 9–150 kHz (A ef.)", "Grid I 9–150 kHz (A rms)", "{:.1f}"),
    ("I EMC inv. total (A rms)", "I capacitores EMC inversores (A ef.)", "Drive EMC capacitor I (A rms)", "{:.1f}"),
    ("Vcc ondulação pico-pico (V)", "Ondulação Vcc inversores (V p-p)", "Drive DC-link ripple (V p-p)", "{:.0f}"),
    ("I AHF saída (A rms)", "I saída AHF (A ef.)", "AHF output I (A rms)", "{:.0f}"),
    ("ondulação conversor em fs (A pico)", "Ondulação do conversor em fs (A pico)", "Converter ripple at fs (A peak)", "{:.1f}"),
    ("F_HL trafo até h50 (Σ(Ih/IR)²h²)", "Fator perdas trafo até h50", "Transformer loss factor up to h50", "{:.2f}"),
    ("F_HL trafo acima de h50 (lim. sup.)", "Fator perdas trafo > h50 (lim. sup.)", "Transformer loss factor > h50 (upper)", "{:.2f}"),
    ("P inversores (kW)", "Potência dos inversores (kW)", "Drive power (kW)", "{:.0f}"),
    ("IEC 61000-2-2 2–9 kHz (pior grupo / nível)", "2–9 kHz: pior grupo ÷ nível (IEC 61000-2-2 A1, PREMISSA)", "2–9 kHz: worst group ÷ level (IEC 61000-2-2 A1, ASSUMPTION)", "{:.2f}"),
    ("ondulação conversor banda fs (A ef.)", "Ondulação do conversor – banda fs (A ef.)", "Converter ripple – fs band (A rms)", "{:.1f}"),
    ("ondulação conversor banda 2fs (A ef.)", "Ondulação do conversor – banda 2fs (A ef.)", "Converter ripple – 2fs band (A rms)", "{:.1f}"),
    ("ondulação conversor banda 3fs (A ef.)", "Ondulação do conversor – banda 3fs (A ef.)", "Converter ripple – 3fs band (A rms)", "{:.1f}"),
    ("I modo comum inversores (A rms)", "I modo comum inversores → PE (A ef.)", "Drive common-mode I → PE (A rms)", "{:.1f}"),
    ("I modo comum inversores (A pico)", "I modo comum inversores (A pico)", "Drive common-mode I (A peak)", "{:.0f}"),
    ("I modo comum 9–150 kHz (A)", "I modo comum 9–150 kHz (A ef.)", "Common-mode I 9–150 kHz (A rms)", "{:.1f}"),
    ("I capacitores Y (A rms)", "I capacitores Y do RFI (A ef.)", "RFI Y-capacitor I (A rms)", "{:.1f}"),
    ("V neutro motor–terra (V pico)", "V neutro do motor → terra (V pico)", "Motor neutral → earth V (V peak)", "{:.0f}"),
]

PERGUNTAS = [
    ("Frequência de chaveamento do módulo (parâmetro P5); a linha IGBT é 3 níveis NPC – a linha SiC também (NPC ou T-type)? Os módulos em paralelo intercalam as portadoras?",
     "Module switching frequency (parameter P5); the IGBT line is 3-level NPC – is the SiC line also 3-level (NPC or T-type)? Do paralleled modules interleave their carriers?"),
    ("Valores do filtro de saída (L1, C, R de amortecimento, L2) e a ressonância; corrente de ondulação injetada na rede em fs.",
     "Output filter values (L1, C, damping R, L2) and resonance; ripple current injected into the grid at fs."),
    ("Exigência de reator de entrada (ou indutor CC) nos inversores de 6 pulsos e limite de di/dt / área de notch.",
     "Requirement for input reactors (or DC chokes) on 6-pulse drives and di/dt / notch-area limit."),
    ("Compatibilidade com inversores com filtro RFI (capacitores X/Y) na mesma barra; casos de referência.",
     "Compatibility with drives fitted with RFI filters (X/Y capacitors) on the same bus; reference cases."),
    ("Emissão conduzida 2–150 kHz (IEC 61000-6-4 / IEC 61000-2-2 A1) – relatório de ensaio.",
     "Conducted emission 2–150 kHz (IEC 61000-6-4 / IEC 61000-2-2 A1) – test report."),
    ("Controle digital: frequência de amostragem, atualização simples ou dupla, atraso total e como é compensado; eficiência de "
     "compensação por ordem (THDi residual × ordem) – usamos 95 % na 50ª como premissa.",
     "Digital control: sampling frequency, single or double update, total delay and how it is compensated; compensation efficiency "
     "per order (residual THDi × order) – we assumed 95 % at the 50th."),
    ("Paralelo pela CAN: latência mestre → escravos e se as portadoras dos módulos são defasadas entre si.",
     "Parallel operation over CAN: master → slave latency and whether the module carriers are phase-shifted."),
    ("Relatório de ensaio com carga de 6 pulsos (com e sem indutor CC): potência de curto do ensaio, THDi antes e depois e espectro até a 50ª.",
     "Test report with a 6-pulse load (with and without DC choke): test short-circuit power, THDi before and after and spectrum up to the 50th."),
    # v1.54.0 (banca H4/M7/M16)
    ("THDi residual GARANTIDO na rede à carga nominal (e por ordem, h5/h7/h11/h13), com a definição e as condições do ensaio – o valor "
     "típico do catálogo não é garantia.",
     "GUARANTEED residual grid THDi at rated load (and per order, h5/h7/h11/h13), with the definition and test conditions – the typical "
     "catalogue value is not a guarantee."),
    ("Corrente de pico admissível por módulo (A pico / fator de crista) e limite de di/dt da corrente de saída; comportamento na "
     "saturação (recorte) e com 1 módulo em falha.",
     "Permissible peak current per module (A peak / crest factor) and output current di/dt limit; behaviour in saturation (clipping) "
     "and with 1 module failed."),
    ("Tempo de resposta (instantâneo e até o regime) com a definição usada, e a curva de corrente × temperatura do ar acima de 40 °C.",
     "Response time (instantaneous and to steady state) with the definition used, and the current × inlet-air temperature curve above 40 °C."),
]


def _pagina_rede(est, lang, W, pasta_saida, suf, sH1, sN, PageBreak, Paragraph, Image):
    """Unifilar da rede simulada, tirado do mesmo .xml que abre no ATPDraw (REQ-REL-050)."""
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader

    from . import atpdraw_figura as _F, atpdraw_unifilar as _U
    c = next((c for c in est["casos"] if c["id"] == "R"), est["casos"][0])
    xmls = [x for x in (c.get("atpdraw") or []) if os.path.exists(x)]
    if not xmls:
        return []
    x = xmls[-1]
    if lang != "pt":
        x = _U.ingles(x, os.path.join(pasta_saida, f"ATPDraw_{c['id']}_{suf}.xml"))
    png = _F.figura(x, os.path.join(pasta_saida, f"ATPDraw_{c['id']}_{suf}.png"))
    if x != xmls[-1]:
        os.remove(x)
    if not png:
        return []
    lw, lh = ImageReader(png).getSize()
    return [PageBreak(), Paragraph(T(lang, "4.2 Rede simulada no ATP/ATPDraw", "4.2 Network simulated in ATP/ATPDraw"), sH1), Image(png, W * mm, W * mm * lh / lw),
            Paragraph(T(lang, f"Unifilar da rede do caso {c['id']}, lido do arquivo {os.path.basename(xmls[-1])}, que abre e roda no ATPDraw. Cada bloco contém o circuito completo do equipamento.",
                        f"Single-line diagram of case {c['id']}, read from {os.path.basename(xmls[-1])}, which opens and runs in ATPDraw. Each block holds the full circuit of the equipment."), sN)]


def relatorio(est, ped, cod, pasta_saida, versao="", lang="pt", log=print) -> Dict[str, Any]:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
    os.makedirs(pasta_saida, exist_ok=True)
    suf = "EN" if lang == "en" else "PT"
    pngs = {}
    for c in est["casos"]:
        pngs[c["id"]] = (graf_ondas(c, os.path.join(pasta_saida, f"ATP_ondas_{c['id']}_{suf}.png"), lang),
                         graf_hf(c, os.path.join(pasta_saida, f"ATP_alta_freq_{c['id']}_{suf}.png"), lang),
                         graf_espectro(c, os.path.join(pasta_saida, f"ATP_espectro_{c['id']}_{suf}.png"), lang))
    pz = graf_impedancia(est, os.path.join(pasta_saida, f"ATP_impedancia_{suf}.png"), lang)
    nome = (f"HF_Interaction_Study_AHF_Drives_{cod}_EN.pdf" if lang == "en" else f"Estudo_Alta_Frequencia_AHF_Inversores_{cod}_PT.pdf")
    arq = os.path.join(pasta_saida, nome)
    ss = getSampleStyleSheet()
    sN = ParagraphStyle("n", parent=ss["Normal"], fontName="Helvetica", fontSize=8.8, leading=11.5)
    sS = ParagraphStyle("s", parent=sN, fontSize=7.4, leading=9)
    sH1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=13, spaceBefore=6, spaceAfter=5,
                         textColor=colors.HexColor("#c0392b"))
    sH2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, spaceBefore=5, spaceAfter=3)

    def tab(dados, larg, rep=1):
        t = Table([[Paragraph(str(x), sS) for x in l] for l in dados], colWidths=[w * mm for w in larg], repeatRows=rep)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f2d7c9")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    W = 180
    st = [Paragraph(T(lang, "Estudo de interação em alta frequência – filtro ativo × inversores × transformador",
                      "High-frequency interaction study – active filter × drives × transformer"), ParagraphStyle("c", parent=sH1, fontSize=16)),
          Paragraph(f"{cod} – {getattr(ped, 'cliente', '')} – {getattr(ped, 'projeto', '')} – {versao}", sN), Spacer(1, 4 * mm)]
    st += [Paragraph(T(lang, "1. Objetivo e método", "1. Purpose and method"), sH1),
           Paragraph(T(lang,
               "Verificar se o chaveamento do filtro ativo (AHF/SVG) interage com os inversores e o transformador: ressonâncias, "
               "corrente de ondulação nos capacitores EMC dos inversores, tensão de alta frequência na barra (2–150 kHz), "
               "capacidade do AHF frente ao di/dt dos retificadores e perdas adicionais no transformador. Simulação no domínio do "
               "tempo no ATP-EMTP (mesmo programa do ATPDraw), com ponte de diodos real, conversor PWM com controle de corrente "
               "e filtro de saída LCL; passo de 0,2 µs; resultados nos 2 últimos ciclos em regime. Os arquivos .atp e .pl4 ficam "
               "na pasta do estudo (abrir o .pl4 no PlotXY).",
               "Check whether the active filter (AHF/SVG) switching interacts with the drives and the transformer: resonances, "
               "ripple current in the drives' EMC capacitors, high-frequency voltage on the bus (2–150 kHz), AHF capability "
               "against the rectifiers' di/dt and additional transformer losses. Time-domain simulation in ATP-EMTP (the engine "
               "behind ATPDraw) with a real diode bridge, a current-controlled PWM converter and an LCL output filter; 0.2 µs time "
               "step; results over the last 2 steady-state cycles. The .atp and .pl4 files are kept in the study folder (open the "
               ".pl4 in PlotXY)."), sN)]
    st += [Paragraph(T(lang, "2. Dados e premissas", "2. Data and assumptions"), sH1)]
    pr = [[T(lang, "Item", "Item"), T(lang, "Valor", "Value"), T(lang, "Origem", "Source")]]
    for a_, b_, c_ in est["base"]["premissas"]:
        pr.append([_tr(a_, lang), _tr(b_, lang), _tr(c_, lang)])
    st += [tab(pr, [50, 70, 60]), Spacer(1, 2 * mm),
           Paragraph(T(lang, "As premissas marcadas são valores típicos que os fabricantes não publicam. O estudo de sensibilidade "
                             "(chaveamento e capacitores EMC) mostra o quanto o resultado depende delas.",
                       "Assumptions are typical values that manufacturers do not publish. The sensitivity cases (switching "
                       "frequency and EMC capacitors) show how much the result depends on them."), sS)]
    st += [Paragraph(T(lang, "3. Conclusões", "3. Conclusions"), sH1)]
    for t_ in conclusoes(est, lang):
        st.append(Paragraph("• " + t_.replace("✔", "<font color='#1e8449'>OK</font>").replace("✖", "<font color='#c0392b'>NOK</font>")
                            .replace("⚠", "<font color='#d35400'>ATENÇÃO</font>" if lang == "pt" else "<font color='#d35400'>WARNING</font>"), sN))
    st += validacao(est, lang, Paragraph, sN, sS, sH1, sH2, tab)
    st += [Paragraph(T(lang, "3.2 Carregamento do filtro ativo", "3.2 Active filter loading"), sH2),
           tab(carregamento(est, lang), [14, 26, 17, 17, 17, 17, 18, 26, 28]),
           Paragraph(T(lang,
               "Carga dos módulos = corrente entregue ÷ (capacidade simulada × 0,98) – a mesma base da análise térmica (100 % = trabalhando no limite). Referência atendida = "
               "parte da corrente harmônica necessária que o controle pediu (< 100 % = limitado pela capacidade). Di/dt: o conversor "
               "não acompanha os pulsos estreitos de retificadores sem reator – mais módulos não resolvem. Módulos necessários = "
               "necessária ÷ (corrente do módulo × 0,98), mais o redundante (N+1). 0,98 = limite da referência no modelo (2 % de folga "
               "antes da saturação do controle) – PREMISSA Electric; o ajuste real é o parâmetro 'Current limit' do módulo (pergunta B1 – 'Current limit').",
               "Module loading = delivered current ÷ (simulated capacity × 0.98) – the same basis as the thermal analysis (100 % = working at the limit). Reference met = share of "
               "the needed harmonic current the control asked for (< 100 % = capacity-limited). Di/dt: the converter cannot follow "
               "the narrow pulses of rectifiers without reactors – more modules do not fix it. Modules needed = needed ÷ (module "
               "current × 0.98), plus the redundant one (N+1). 0.98 = reference limit in the model (2 % headroom before the control "
               "saturates) – Electric ASSUMPTION; the actual setting is the module 'Current limit' parameter (question B1 – 'Current limit')."), sS)]
    rt = regime_termico(est)
    if rt:                                              # v1.49.1: 3.3 regime térmico
        d = rt["d"]
        SW = d.get("sw", "IGBT")
        ks = list(rt["mods"])
        nm = {"manual": T(lang, f"{SW} – manual (°C)", f"{SW} – manual (°C)"), "campo": T(lang, f"{SW} – medição (°C)", f"{SW} – measured cal. (°C)")}
        lt = [[T(lang, "Carga (%)", "Loading (%)"), T(lang, "Corrente (A)", "Current (A)"), T(lang, "Perdas (W)", "Losses (W)")]
              + [nm[k] for k in ks] + [T(lang, "Vida relativa a 80 %", "Life relative to 80 %")]]
        for r_ in rt["tabela"]:
            lt.append([f"{r_['carga_pct']:.0f}", f"{r_['I_a']:.0f}", f"{r_['perdas_w']:.0f}"] + [f"{r_['T_' + k]:.0f}" for k in ks]
                      + [f"{r_['vida_rel']:.2f}"])
        from .doc_mestre import traduzir as _tr_                   # v1.49.8: origem dos dados (catálogo, em PT) traduzida no EN
        tr_ = lambda x: _tr_(x, lang) if isinstance(x, str) else x  # noqa: E731
        fontes = [[T(lang, "Dado", "Data"), T(lang, "Valor", "Value"), T(lang, "Origem", "Source")],
                  [T(lang, "Parâmetro de limite de corrente", "Current limit parameter"), tr_(d["parametro"] or "–"), T(lang, "manual", "manual")],
                  [T(lang, "Limite de fábrica", "Factory limit"), f"{d['limite_fabrica']:g} %" if d["limite_fabrica"] else T(lang, "não declarado", "not stated"), tr_(d["fonte_limite"])],
                  [T(lang, "Set point usado no estudo", "Set point used in the study"), f"{rt['limite_pct']:.0f} % = {rt['I_limite']:.0f} A", T(lang, "escolha do engenheiro", "engineer's choice")],
                  [T(lang, "Perdas a plena carga", "Full-load losses"), f"{d['P_n']:.0f} W", tr_(d["fonte_perdas"])],
                  [T(lang, "Ambiente máximo sem derating", "Max ambient without derating"), f"{d['Ta_max']:.0f} °C", T(lang, "manual", "manual")],
                  [T(lang, f"Limite do {SW} (redução/desarme)", f"{SW} limit (derating/trip)"), f"{d['T_lim']:.0f} °C", tr_(d["fonte_T_lim"])],
                  [T(lang, "Alarme / referência do manual", "Alarm / manual reference"), (T(lang, f"{d['t_alarme']:.0f} °C – PREMISSA", f"{d['t_alarme']:.0f} °C – ASSUMPTION") if d["t_alarme"] else "–"),
                   tr_(d["fonte_alarme"] or "–")]]          # v1.53.1 (auditoria RFQ, achado 31): o manual não dá o valor
        if "campo" in rt["mods"]:
            pc = rt["mods"]["campo"]["campo"]
            fontes.append([T(lang, "Ponto medido no módulo", "Point measured on the module"),
                           f"{pc['carga_pct']:.1f} % → {SW} {pc['T_igbt']:.0f} °C, " + T(lang, "ar", "air") + f" {pc['T_amb']:.0f} °C" + (T(lang, " (ar = premissa)", " (air = assumption)") if pc.get("amb_premissa") else ""),
                           f"{pc.get('data', '')} – {tr_(pc.get('fonte', ''))}"])
        fontes.append([T(lang, "Modelo usado (base declarada pelo fabricante; o outro = sensibilidade)" if rt.get("base") == "fabricante"
                         else "Modelo usado (o mais quente)",
                         "Model used (manufacturer-declared basis; the other = sensitivity)" if rt.get("base") == "fabricante"
                         else "Model used (the hotter)"),
                       T(lang, "medição no módulo" if rt["usado"] == "campo" else "manual", "module measurement" if rt["usado"] == "campo" else "manual"),
                       f"Rth = {rt['mod']['Rth'] * 1000:.1f} K/kW"])
        pt_ = graf_termico(rt, os.path.join(pasta_saida, f"ATP_termico_{suf}.png"), lang)
        st += [Paragraph(T(lang, "3.3 Regime térmico dos módulos (carga × temperatura)", "3.3 Module thermal regime (loading × temperature)"), sH2),
               Paragraph(T(lang,
                   "Os fabricantes não publicam a curva carga × temperatura. O modelo usa as perdas declaradas, divididas em parcela "
                   "fixa (ventiladores, controle, ferro), proporcional (chaveamento) e quadrática (condução) – 15 / 45 / 40 % (premissa "
                   "típica de conversor IGBT) – e a resistência térmica calibrada: (a) pelo manual, admitindo que a 100 % no ambiente "
                   "máximo o IGBT chega ao limite; (b) por um ponto medido na IHM do módulo real, quando existe. Vale o mais quente "
                   "(ou, por decisão de projeto, o declarado pelo fabricante, com o outro como sensibilidade). "
                   "A curva é convexa (cada 10 % de carga aquece mais que o anterior), não exponencial; exponencial é a perda de vida: "
                   "capacitores eletrolíticos e ventiladores perdem cerca de metade da vida a cada 10 °C (Arrhenius).",
                   "Manufacturers do not publish the loading × temperature curve. The model uses the stated losses, split into a fixed "
                   "share (fans, control, iron), a proportional share (switching) and a quadratic share (conduction) – 15 / 45 / 40 % "
                   "(typical IGBT converter assumption) – and a thermal resistance calibrated: (a) from the manual, assuming the IGBT "
                   "reaches its limit at 100 % and maximum ambient; (b) from a point read on the real module's HMI, when available. The "
                   "hotter one is used (or, by design decision, the manufacturer-declared one, with the other as sensitivity). The curve is convex (each 10 % of load heats more than the previous one), not exponential; what "
                   "is exponential is the life loss: electrolytic capacitors and fans lose about half their life every 10 °C (Arrhenius)."), sS),
               tab(fontes, [44, 46, 90]), Spacer(1, 2 * mm), Image(pt_, 180 * mm, 180 * mm * 5.5 / 14), Spacer(1, 2 * mm),
               tab(lt, [18, 20, 20] + [30] * len(ks) + [30])]
        if rt.get("cenarios"):                          # v1.49.4: 3.4 sala → painel → módulo
            nsl = {"climatizada": T(lang, "climatizada", "air-conditioned"), "ventilada": T(lang, "ventilada (ar externo + 5 °C)", "ventilated (outdoor + 5 °C)"),
                   "fechada": T(lang, "fechada, sem climatização (ar externo + 10 °C)", "closed, not conditioned (outdoor + 10 °C)")}
            lc = [[T(lang, "Sala", "Room"), T(lang, "Ar da sala (°C)", "Room air (°C)"), T(lang, "Ar no módulo (°C)", "Module inlet (°C)"),
                   T(lang, f"{SW} (°C)", f"{SW} (°C)"), T(lang, "I adm. modelo (A)", "Adm. I model (A)"), T(lang, "I adm. regra europeia (A)", "Adm. I European rule (A)"),
                   T(lang, "Módulos ligados necessários", "Running modules needed"), T(lang, "Vida capacitores (× 35 °C)", "Capacitor life (× 35 °C)"),
                   T(lang, "Calor a retirar (kW)", "Heat to remove (kW)")]]
            for c_ in rt["cenarios"]:
                lc.append([nsl[c_["sala"]], f"{c_['T_sala']:.0f}", f"{c_['T_ar']:.0f}", f"{c_['T_igbt']:.0f}", f"{c_['I_mod']:.0f}",
                           f"{c_['I_eu']:.0f}", str(c_["n_nec"]) if c_["n_nec"] else T(lang, "nenhuma", "none"), f"{c_['vida']:.2f}", f"{c_['P_kw']:.1f}"])
            st += [Paragraph(T(lang, "3.4 Sala do filtro: ar externo → sala → painel → módulo", "3.4 Filter room: outdoor air → room → panel → module"), sH2),
                   Paragraph(T(lang,
                       ("Sala real ABRIGADA: ver 3.5 (ano típico). Esta tabela é só sensibilidade a tipos de sala. " if rt.get("anual") else "") +
                       f"O que vale para o módulo é o ar que entra nele, não o ar da sala. Cadeia usada: ar externo de projeto "
                       f"{rt['T_ext']:.0f} °C (informado); sala ventilada = ar externo + 5 °C; sala fechada sem climatização = ar externo "
                       f"+ 10 °C; dentro do painel +{rt['dT_painel']:.0f} °C até a entrada dos módulos (premissas – a Schaffner mostra que "
                       "o mesmo módulo perde 10 °C de folga dentro do gabinete). Corrente admissível: o menor valor entre o modelo térmico "
                       f"do módulo (acima) e a regra dos fabricantes europeus ({rt['regra_eu']['fonte']}). Acima de 50 °C nenhum fabricante "
                       "garante operação. A vida dos capacitores eletrolíticos do barramento CC e dos ventiladores cai pela metade a cada "
                       "+10 °C de ar (Arrhenius; interior de painel recomendado 35 °C – Rittal): reduzir a corrente protege o IGBT, mas não "
                       "os capacitores – só ar mais frio protege. Os chineses, em geral, não publicam regra: a Sinexcel reduz a corrente pela "
                       "temperatura do IGBT com o equipamento já operando (acima de 95 °C, −10 % a cada 10 min até 50 %; desarme a 100 °C); "
                       "a CoePower não publica regra nem limiares.",
                       ("Actual room is SHELTERED: see 3.5 (typical year). This table is only a sensitivity to room types. " if rt.get("anual") else "") +
                       f"What matters to the module is the air entering it, not the room air. Chain used: outdoor design air "
                       f"{rt['T_ext']:.0f} °C (input); ventilated room = outdoor + 5 °C; closed room without air conditioning = outdoor "
                       f"+ 10 °C; inside the panel +{rt['dT_painel']:.0f} °C up to the module inlet (assumptions – Schaffner shows the same "
                       "module loses 10 °C of margin inside the cabinet). Admissible current: the lower of the module thermal model (above) "
                       f"and the European manufacturers' rule ({_tr_(rt['regra_eu']['fonte'], 'en')}). Above 50 °C no manufacturer guarantees operation. "
                       "The life of the DC-bus electrolytic capacitors and of the fans halves every +10 °C of air (Arrhenius; recommended "
                       "panel interior 35 °C – Rittal): reducing current protects the IGBT, not the capacitors – only cooler air does. "
                       "Chinese manufacturers generally publish no rule: Sinexcel derates by IGBT temperature while running (above 95 °C, "
                       "−10 % every 10 min down to 50 %; trip at 100 °C); CoePower publishes neither rule nor thresholds."), sS),
                   tab(lc, [34, 16, 17, 14, 18, 20, 22, 20, 19]),
                   Paragraph(T(lang,
                       f"Caso de projeto {rt['I_proj']:.0f} A com {rt['n_sim']} módulos ligados ({rt['carga_proj']:.0f} %): ar máximo na "
                       f"entrada dos módulos {rt['T_ar_max_proj']:.0f} °C (pior caso {rt['T_ar_max']:.0f} °C). Módulos necessários = "
                       "corrente do caso de projeto ÷ (corrente admissível × 0,98), sem o redundante.",
                       f"Design case {rt['I_proj']:.0f} A with {rt['n_sim']} running modules ({rt['carga_proj']:.0f} %): maximum air at "
                       f"the module inlet {rt['T_ar_max_proj']:.0f} °C (worst case {rt['T_ar_max']:.0f} °C). Modules needed = design-case "
                       "current ÷ (admissible current × 0.98), without the redundant one."), sS)]
    an_ = (rt or {}).get("anual") or {}
    if an_.get("erro"):
        st += [Paragraph(T(lang, f"3.5 Simulação anual da sala não feita: {an_['erro']}", f"3.5 Annual room simulation not done: {an_['erro']}"), sS)]
    elif an_.get("principal"):                          # v1.50.0 (REQ-ATV-020): ano típico, 8760 h
        st += _secao_anual(an_, rt, lang, pasta_saida, suf, T, Paragraph, Image, Spacer, tab, sH2, sS, mm)
    st += [Paragraph(T(lang, "4. Resultados por caso", "4. Results per case"), sH1)]
    cab = [T(lang, "Grandeza", "Quantity")] + [c["id"] for c in est["casos"]]
    lin = [cab, [T(lang, "Caso", "Case")] + [(c["nome"] if lang == "pt" else c["nome_en"]) for c in est["casos"]],
           [T(lang, "I harm. necessária / ativa (A)", "Harm. I needed / active (A)")] + [f"{c['I_nec']:.0f} / {c['cap']:.0f}" for c in est["casos"]]]
    for k, pt_, en_, fmt in LINHAS_TAB:
        lin.append([T(lang, pt_, en_)] + [f"{fmt.format(c['sem'][k])} → {fmt.format(c['com'][k])}" if k in c["sem"]
                                           else (fmt.format(c["com"][k]) if k in c["com"] else "–") for c in est["casos"]])
    n = len(est["casos"])
    st += [tab(lin, [42] + [(W - 42) / n] * n, rep=2),
           Paragraph(T(lang, "Valores \"sem AHF → com AHF\".", "Values \"without AHF → with AHF\"."), sS)]
    # v1.48.7: 4.1 análise harmônica por caso (baixa e alta frequência, sem e com AHF, limites das normas)
    st += [PageBreak(), Paragraph(T(lang, "4.1 Análise harmônica de tensão e corrente (ATP)", "4.1 Voltage and current harmonic analysis (ATP)"), sH1),
           Paragraph(T(lang,
               "Do ATP, nos 2 últimos ciclos em regime: tensão fase-fase da barra e corrente da rede (secundário do trafo). Baixa "
               "frequência = ordens 2–50 (DHTv/DHTi = THD); alta frequência = faixas 2–9 kHz e 9–150 kHz (eficaz da faixa ÷ fundamental). "
               "Limites: tensão IEC 61000-2-2 (compatibilidade em BT); corrente IEEE 519-2022 tabela 2 com Isc/IL do trafo + rede (Scc "
               "informada; 0 = infinita) e IL = corrente de demanda de projeto – a menos de 10 % de uma fronteira vale a classe mais "
               "severa. Ondulação do conversor: janela síncrona (múltiplo de 1/mdc das frequências) e eficaz por banda fs/2fs/3fs. "
               "Vermelho = acima do limite com AHF.",
               "From ATP, last 2 steady-state cycles: bus line-to-line voltage and grid current (transformer secondary). Low "
               "frequency = orders 2–50 (THD); high frequency = 2–9 kHz and 9–150 kHz bands (band rms ÷ fundamental). Limits: "
               "voltage IEC 61000-2-2 (LV compatibility); current IEEE 519-2022 table 2 with the transformer + grid Isc/IL (stated "
               "Scc; 0 = infinite) and IL = design demand current – within 10 % of a boundary the stricter class applies. Converter "
               "ripple: synchronous window (multiple of 1/gcd of the frequencies) and rms per fs/2fs/3fs band. "
               "Red = above the limit with AHF."), sS)]
    for c in est["casos"]:
        if "hV_%" not in c["sem"]:
            continue
        c.setdefault("alvo", (est.get("base") or {}).get("alvo_thd", 8.0))
        lin_h, ind_h, res_h = analise_harmonica(c, lang)
        ph = graf_harm(c, os.path.join(pasta_saida, f"ATP_harmonicas_{c['id']}_{suf}.png"), lang)
        st += [PageBreak(), Paragraph(f"4.1.{c['id']} – " + (c["nome"] if lang == "pt" else c["nome_en"]), sH2),
               tab(ind_h, [52, 30, 30, 68]), Spacer(1, 2 * mm), Paragraph(res_h, sN), Spacer(1, 2 * mm),
               Image(ph, W * mm, W * mm * 8 / 14), tab(lin_h, [12, 40, 26, 34, 40, 28])]
    st += _pagina_rede(est, lang, W, pasta_saida, suf, sH1, sN, PageBreak, Paragraph, Image)
    st += [PageBreak(), Paragraph(T(lang, "5. Varredura de impedância", "5. Impedance scan"), sH1), Image(pz, W * mm, W * mm * 8.5 / 14)]
    for c in est["casos"]:
        st += [PageBreak(), Paragraph(f"6.{c['id']} – " + (c["nome"] if lang == "pt" else c["nome_en"]), sH1)]
        for p in pngs[c["id"]]:
            st.append(Image(p, W * mm, W * mm * (10.5 / 15 if "ondas" in p else 11 / 14 if "alta_freq" in p else 9 / 14)))
    st += [PageBreak(), Paragraph(T(lang, "7. Perguntas ao fabricante do filtro ativo", "7. Questions to the active filter manufacturer"), sH1)]
    if lang == "en":                    # v1.53.1 (auditoria RFQ, achado 31): uma lista só – a do RFQ (parte A para cotar, B depois)
        st.append(Paragraph("The questions raised by this study are consolidated in the RFQ: part A (needed to quote) and part B "
                            "(detailed design, after the order). They are not repeated here.", sN))
    else:
        for pt_, en_ in PERGUNTAS:
            st.append(Paragraph("• " + T(lang, pt_, en_), sN))
    st += [Spacer(1, 3 * mm), Paragraph(T(lang, "Arquivos ATP: ", "ATP files: ") + ", ".join(os.path.basename(x) for c in est["casos"] for x in c["decks"]), sS)]
    doc = SimpleDocTemplate(arq, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title=nome)
    doc.build(st)
    log(f"   Estudo de alta frequência ({suf}): {arq}")
    return dict(pdf=arq, pngs=[x for v in pngs.values() for x in v] + [pz])


REFERENCIAS = [
    "Siemens, Harmonics in power systems – whitepaper, tab. 4.1 (6 pulsos 480 V, SCR 20–50).",
    "ABB, Harmonics in HVAC applications – application guide rev. A, p. 8–9.",
    "Danfoss, VLT HVAC Drive FC102 355–1400 kW Design Guide MG16C322, §5.1.11 e tab. 10.45.",
    # fontes (não impressas: documento vai ao fabricante dos módulos): AccuSine PCSn PHA57270-03 p. 14, PCS+ NHA41798-02 p. 14; AAF006 MG90V302 p. 4–5
    "Manuais de instalação de filtros ativos de mercado (dois produtos) – mínimo 3 % de reator CA ou indutor CC nas cargas.",
    "Instruções de operação de filtro ativo de mercado – bobinas CA nas cargas com retificador a diodos.",
    "Schneider Electric, Altivar Process ATV600 Programming Manual EAV64318 (frequência de chaveamento SFR).",
    "IEC 61000-2-2:2002/AMD1:2017 – níveis de compatibilidade 2–9 kHz (tab. 2).",
    "Hoevenaars, Farbis, McGraw – Active Harmonic Mitigation: What the Manufacturers Don't Tell You, IEEE IA Magazine, 2020.",
    "Bollen et al. – Standards for supraharmonics (2 to 150 kHz), IEEE EMC Magazine, 2014.",
    "Rönnberg, Bollen et al. – On waveform distortion in the frequency range 2–150 kHz, EPSR 150, 2017.",
    "Akagi – Active Harmonic Filters, Proc. IEEE 93(12), 2005.",
    "Liserre, Blaabjerg, Hansen – Design and control of an LCL-filter-based three-phase active rectifier, IEEE TIA 41(5), 2005.",
    "IEEE Task Force on Harmonics Modeling and Simulation – IEEE Trans. Power Delivery 11(1), 1996.",
    "IEEE C57.110-2018 – capacidade do transformador com correntes não senoidais.",
]


def validacao_medida(est, lang, Paragraph, sN, sS, sH1, sH2, tab):
    """v1.49.7 (REQ-ATV-010): carga medida (cargas mistas) – o ATP é conferido contra a própria medição."""
    b = est.get("base") or {}
    c = next((x for x in est["casos"] if x["id"] == "R"), est["casos"][0])
    sem = c["sem"]
    lin = [[T(lang, "Grandeza", "Quantity"), T(lang, "Medição", "Measurement"), T(lang, "Modelo ATP (sem AHF)", "ATP model (no AHF)"),
            T(lang, "Observação", "Remark")]]
    if b.get("thdi_med"):
        lin.append([T(lang, "THDi da corrente", "Current THDi"), f"{b['thdi_med']:.1f} %", f"{sem.get('THDi_rede_%', 0):.1f} %",
                    T(lang, "a carga é a corrente medida (confere por construção)", "the load is the measured current (matches by construction)")])
    if b.get("h5_med"):
        lin.append([T(lang, "Corrente de 5ª", "5th-harmonic current"), f"{b['h5_med']:.0f} A", f"{sem.get('I5_inv_A', 0):.0f} A", ""])
    if b.get("thdv_med"):
        lin.append([T(lang, "THDv", "THDv"), f"{b['thdv_med']:.1f} %", f"{sem.get('THDv_%', 0):.1f} %",
                    T(lang, "confere a impedância da rede (trafo + fundo)", "checks the grid impedance (transformer + background)")])
    lin.append([T(lang, "Tensão 2–9 kHz", "Voltage 2–9 kHz"), T(lang, "1,4 % → 0,65 % (níveis de compatibilidade)", "1.4 % → 0.65 % (compatibility levels)"),
                T(lang, "tabela da seção 4", "section 4 table"), "[7]"])
    return [Paragraph(T(lang, "3.1 Validação contra a medição (carga medida – cargas mistas)",
                        "3.1 Validation against the measurement (measured load – mixed loads)"), sH2),
            tab(lin, [42, 40, 40, 58]),
            Paragraph(T(lang,
                "Sem dados de cada equipamento (cargas mistas, medição no secundário do trafo), a carga entra no ATP como a corrente "
                "harmônica MEDIDA (fonte de corrente – IEEE Std 519 / IEC TR 61000-3-6). VALIDADO: amplitudes por ordem (medição) e THDv "
                "(impedância da rede). PREMISSA: ângulos das harmônicas quando o analisador não os registrou, e a carga não muda quando "
                "o AHF limpa a tensão (lado da segurança). NÃO REPRESENTADO: supraharmônicas das próprias cargas (2–150 kHz), que a medição "
                "até a 50ª não contém – os resultados de alta frequência mostram só a contribuição do AHF.",
                "Without data for each piece of equipment (mixed loads, measurement at the transformer secondary), the load enters the "
                "ATP as the MEASURED harmonic current (current source – IEEE Std 519 / IEC TR 61000-3-6). VALIDATED: amplitudes per order "
                "(measurement) and THDv (grid impedance). ASSUMPTION: harmonic angles when the analyser did not record them, and the load "
                "does not change when the AHF cleans the voltage (safe side). NOT REPRESENTED: the loads' own supraharmonics (2–150 kHz), "
                "which a measurement up to the 50th does not contain – the high-frequency results show only the AHF contribution."), sS),
            Paragraph(T(lang, "Referências", "References"), sH2)] + [Paragraph(f"[{i + 1}] {_tr(x, lang)}", sS) for i, x in enumerate(REFERENCIAS)]


def validacao(est, lang, Paragraph, sN, sS, sH1, sH2, tab):
    """Seção 3.1: o que o modelo reproduz da literatura/medição, o que é premissa e o que não foi validado."""
    cs = {c["id"]: c for c in est["casos"]}
    if (est.get("base") or {}).get("modo_med"):
        return validacao_medida(est, lang, Paragraph, sN, sS, sH1, sH2, tab)
    g = lambda i, lado, k: (f"{cs[i][lado][k]:.0f} %" if i in cs and k in cs[i][lado] else "–")  # noqa: E731
    thd_med = (est.get("base") or {}).get("thdi_med")
    tem_m = "M0" in cs or "M3" in cs                    # v1.48.6: sem medição → só literatura (sem colunas M)

    cal = (est.get("base") or {}).get("calib") or {}

    def cal_txt(lac):                                   # v1.48.9: barra firme (calibração) + com o trafo do projeto
        if lac not in cal:
            return ""
        return T(lang, f"barra firme {cal[lac]:.0f} % · com trafo: ", f"stiff bus {cal[lac]:.0f} % · with transformer: ")

    ent_r = ((est.get("base") or {}).get("drv") or {}).get("entrada")
    ent_r = "reator_ca" if ent_r == "ca_cc" else ent_r

    def mp(lado, k, m, p):
        if p not in cs and "R" in cs and ((p == "P0" and ent_r == "sem") or (p == "P3" and ent_r in ("reator_ca", "indutor_cc"))):
            p = "R"                                     # v1.49.7: o caso real no lugar do caso genérico
        return (f"{m} {g(m, lado, k)} · " if tem_m else "") + (f"{p} {g(p, lado, k)}" if p in cs else T(lang, "– (caso não rodado)", "– (case not run)"))
    lin = [[T(lang, "Grandeza", "Quantity"), T(lang, "Literatura / campo", "Literature / field") if tem_m else T(lang, "Literatura", "Literature"),
            T(lang, "Modelo ATP", "ATP model"), T(lang, "Fonte", "Source")],
           [T(lang, "THDi 6 pulsos sem reator (rede rígida)", "6-pulse THDi, no reactor (stiff grid)"),
            "90–120 % (ABB); 101,5 % (Siemens)" if lang == "pt" else "90–120 % (ABB); 101.5 % (Siemens)",
            cal_txt(0) + mp('sem', 'THDi_inv_%', 'M0', 'P0'), "[1] [2]"],
           [T(lang, "THDi 6 pulsos com reator 3 %", "6-pulse THDi, 3 % reactor"), "35–45 % (ABB, 3–5 %); 43,6 % (Siemens, 2–3 %)" if lang == "pt"
            else "35–45 % (ABB, 3–5 %); 43.6 % (Siemens, 2–3 %)", cal_txt(3) + mp('sem', 'THDi_inv_%', 'M3', 'P3'), "[1] [2]"],
           [T(lang, "THDi da rede com AHF (com reator)", "Grid THDi with AHF (with reactor)"), "4–7 % (ABB)",
            mp('com', 'THDi_rede_%', 'M3', 'P3'), "[2]"]]
    # v1.48.6: a literatura "sem reator" vale para rede rígida – o trafo já age como reator na base dos inversores
    rp = (cs.get("P0") or est["casos"][0])["r"]
    z_eq = rp.z_pct * rp.P_drv / max(rp.S_tr, 1.0)
    lin.append([T(lang, "Impedância do trafo na base dos inversores", "Transformer impedance on the drive base"),
                T(lang, "o trafo age como reator: com ≥ 3–5 % a literatura dá 35–45 % mesmo sem reator no inversor",
                  "the transformer acts as a reactor: with ≥ 3–5 % the literature gives 35–45 % even without a drive reactor"),
                f"{rp.z_pct:g} % × {rp.P_drv / 1e3:.0f} kW / {rp.S_tr / 1e3:.0f} kVA = {z_eq:.1f} %", "[1] [2]"])
    b_ = est.get("base") or {}
    if thd_med:
        lin.append([T(lang, "THDi medida em campo (sem AHF)", "Field-measured THDi (no AHF)"), f"{thd_med:.0f} %",
                    f"M0 {g('M0', 'sem', 'THDi_rede_%')} · M3 {g('M3', 'sem', 'THDi_rede_%')}", T(lang, "medição de campo", "field measurement")])
    if b_.get("thdv_med") and "M0" in cs:
        lin.append([T(lang, "THDv medida em campo", "Field-measured THDv"), f"{b_['thdv_med']:.1f} %",
                    f"M0 {cs['M0']['sem']['THDv_%']:.1f} % · M3 {cs['M3']['sem']['THDv_%']:.1f} %" if "M3" in cs else f"M0 {cs['M0']['sem']['THDv_%']:.1f} %",
                    T(lang, "medição de campo", "field measurement")])
    if b_.get("h5_med") and "M0" in cs:
        lin.append([T(lang, "Corrente de 5ª medida", "Measured 5th-harmonic current"), f"{b_['h5_med']:.0f} A",
                    f"M0 {cs['M0']['sem'].get('I5_inv_A', 0):.0f} A · M3 {cs['M3']['sem'].get('I5_inv_A', 0):.0f} A" if "M3" in cs else "–",
                    T(lang, "medição de campo", "field measurement")])
    lin += [[T(lang, "Reator nos inversores com AHF", "Drive reactors with an AHF"),
             T(lang, "mín. 3 % de reator CA ou CC em todas as cargas; “bobinas CA” nas cargas a diodo (manuais de filtros ativos de mercado)",
               "min. 3 % AC reactor or DC choke on all loads; “AC coils” on diode-rectifier loads (active-filter manufacturers' manuals)"),
             T(lang, "M0: AHF limitado pelo di/dt", "M0: AHF limited by di/dt") if tem_m else
             T(lang, "caso sem reator: ver conclusões (capacidade e di/dt)", "no-reactor case: see conclusions (capacity and di/dt)"), "[4] [5]"],
            [T(lang, "Chaveamento de inversores grandes", "Large-drive switching frequency"),
             "1,5–2 kHz (Danfoss FC102 355–1400 kW); 2,5/4 kHz (ATV600)" if lang == "pt" else "1.5–2 kHz (Danfoss FC102 355–1400 kW); 2.5/4 kHz (ATV600)",
             " / ".join(sorted({f"{c_['r'].fsw_inv / 1e3:g} kHz" for c_ in est["casos"] if getattr(c_["r"], "fsw_inv", 0)}))
             + T(lang, " (simulado)", " (simulated)"), "[3] [6]"],
            [T(lang, "Tensão 2–9 kHz", "Voltage 2–9 kHz"), T(lang, "1,4 % → 0,65 % (níveis de compatibilidade)", "1.4 % → 0.65 % (compatibility levels)"),
             T(lang, "tabela da seção 4 (pior grupo ÷ nível)", "section 4 table (worst group ÷ level)"), "[7]"],
            [T(lang, "Riscos conhecidos do AHF", "Known AHF risks"),
             T(lang, "ressonância com capacitores de LCL/EMI; trafo de 2000 kVA danificado por chaveamento > 10 kHz de filtros ativos",
               "resonance with LCL/EMI capacitors; a 2000 kVA transformer damaged by > 10 kHz switching of active filters"),
             T(lang, "ressonâncias e correntes EMC/Y medidas em todos os casos", "resonances and EMC/Y currents evaluated in every case"), "[8] [9] [10]"]]
    out = [Paragraph(T(lang, "3.1 Validação contra a literatura e a medição", "3.1 Validation against literature and measurement") if tem_m else
                     T(lang, "3.1 Validação contra a literatura (medição de campo não usada)", "3.1 Validation against literature"), sH2),
           tab(lin, [42, 58, 40, 40]),
           Paragraph(T(lang,
               "VALIDADO: corrente de entrada dos inversores (comutação dos diodos, notches, THDi com e sem reator) contra "
               + ("a medição e os " if tem_m else "os ") + "guias dos fabricantes. NÃO VALIDADO (indicativo): amplitudes acima de 3 kHz – dependem da frequência de chaveamento, do filtro "
               "de saída do AHF, dos capacitores EMC/Y e das capacitâncias de cabo e motor, que os fabricantes não publicam. A física "
               "(onde e por que acontece) está no modelo; os números de 2–150 kHz ficam conclusivos com os dados reais (seção 7) ou "
               "com medição de supraharmônicas em campo.",
               "VALIDATED: drive input current (diode commutation, notches, THDi with and without reactor) against "
               + ("the measurement and " if tem_m else "") + "the manufacturers' guides. NOT VALIDATED (indicative): amplitudes above 3 kHz – they depend on switching frequency, AHF "
               "output filter, EMC/Y capacitors and cable/motor capacitances, which manufacturers do not publish. The physics (where and "
               "why it happens) is in the model; the 2–150 kHz figures become conclusive with real data (section 7) or a supraharmonic "
               "field measurement."), sS),
           ]
    out += conferencia_modelo(est, lang, Paragraph, sS, sH2, tab)
    out += [Paragraph(T(lang, "Referências", "References"), sH2)]
    out += [Paragraph(f"[{i + 1}] {_tr(x, lang)}", sS) for i, x in enumerate(REFERENCIAS)]
    return out


def conferencia_modelo(est, lang, Paragraph, sS, sH2, tab):
    """v1.53.0 – 3.2: conferência independente do modelo (ATP × analítico) e sensibilidade das premissas de alta frequência."""
    out = []
    v, sn = est.get("varredura") or {}, est.get("sens") or {}
    if not v and not sn:
        return out
    out.append(Paragraph(T(lang, "3.1.1 Conferência independente do modelo de alta frequência",
                           "3.1.1 Independent check of the high-frequency model"), sH2))
    if v.get("ok"):
        out.append(Paragraph(T(lang,
            f"Impedância da barra medida NO ATP (mesmo deck do estudo, rede linear, fonte em curto, injeção de corrente em "
            f"{len(v['f'])} frequências de {v['f'][0]:.0f} Hz a {v['f'][-1] / 1e3:.0f} kHz) comparada com o cálculo analítico "
            f"independente da plataforma: desvio máximo {v['desvio_max']:.1f} %, mediana ".replace(".", ",")
            + f"{v['desvio_med']:.2f}".replace(".", ",") + " %. "
            + ("Os dois caminhos concordam: o deck representa o circuito pretendido." if v["desvio_max"] <= 5 else
               "ATENÇÃO: desvio acima de 5 % em parte da faixa – os números de alta frequência valem como ordem de grandeza, não como valor de projeto."),
            f"Bus impedance measured IN ATP (same study deck, linear network, source shorted, current injected at "
            f"{len(v['f'])} frequencies from {v['f'][0]:.0f} Hz to {v['f'][-1] / 1e3:.0f} kHz) compared with the platform's independent "
            f"analytical calculation: maximum deviation {v['desvio_max']:.1f} %, median {v['desvio_med']:.2f} %. "
            + ("Both paths agree: the deck represents the intended circuit." if v["desvio_max"] <= 5 else
               "ATTENTION: deviation above 5 % – review the deck before using the high-frequency figures.")), sS))
    if sn.get("linhas"):
        fs = sn["fs"]
        fi = sn.get("fsw_inv") or 0
        lin = [[T(lang, "Variação (premissa)", "Variation (assumption)"), T(lang, "Ressonâncias da barra (kHz)", "Bus resonances (kHz)"),
                T(lang, f"Perto de {fs / 1e3:g} / {2 * fs / 1e3:g} kHz", f"Near {fs / 1e3:g} / {2 * fs / 1e3:g} kHz"),
                T(lang, f"Perto do inversor {fi / 1e3:g} / {2 * fi / 1e3:g} kHz", f"Near drive {fi / 1e3:g} / {2 * fi / 1e3:g} kHz"),
                T(lang, "Ondulação ao trafo", "Ripple to transformer")]]
        _k = lambda xs: ", ".join((f"{x / 1e3:.2f} kHz".replace(".", ",") if lang == "pt" else f"{x / 1e3:.2f} kHz") for x in xs) or T(lang, "nenhuma", "none")   # noqa: E731
        for o in sn["linhas"]:
            lin.append([o["nome"] if lang == "pt" else o["nome_en"], ", ".join((f"{x / 1e3:.2f}".replace(".", ",") if lang == "pt" else f"{x / 1e3:.2f}") for x in o["ress"]) or "–",   # achado 24
                        _k(o["perto_fs"]), _k(o.get("perto_inv") or []),
                        (f"{o['k_trafo_fs'] * 100:.1f} %" if lang != "pt" else f"{o['k_trafo_fs'] * 100:.1f} %".replace(".", ","))])
        out.append(tab(lin, [50, 42, 30, 30, 28]))
        out.append(Paragraph(T(lang,
            ("Robusto DENTRO DA FAIXA VARIADA (LCL ±30 %, L1 de 0,1× a 1×, capacitâncias, cabos, Z do trafo): nenhuma variação põe "
             "ressonância a ±20 % do chaveamento do AHF (nem do dobro) nem do chaveamento dos inversores, e a fração da ondulação que vai "
             "ao trafo fica pequena." if sn.get("robusto") else
             "NÃO ROBUSTO: alguma variação põe ressonância perto do chaveamento do AHF" + (" ou dos INVERSORES (o LCL do AHF desloca a "
             "ressonância da barra para a faixa em que os inversores emitem)" if not sn.get("robusto_inv", True) else "")
             + " ou aumenta muito a ondulação ao trafo – a conclusão depende do valor real: pedir o dado ao fabricante ou medir antes de fechar.")
            + " Com L1 menor a ondulação do conversor cresce na proporção (∝ 1/L1). Limite: a admitância ativa do conversor (laço de "
            "corrente com atraso digital) não está na varredura – o conversor entra como curto em alta frequência.",
            ("Robust WITHIN THE RANGE VARIED (LCL ±30 %, L1 from 0.1× to 1×, capacitances, cables, transformer Z): no variation puts a "
             "resonance within ±20 % of the AHF switching frequency (or twice it) or of the drives' switching frequency, and the ripple "
             "fraction reaching the transformer stays small." if sn.get("robusto") else
             "NOT ROBUST: some variation puts a resonance near the AHF switching frequency" + (" or the DRIVES' switching frequency (the AHF "
             "LCL shifts the bus resonance into the band where the drives emit)" if not sn.get("robusto_inv", True) else "")
             + " or greatly increases the ripple to the transformer – the conclusion depends on the real value: ask the manufacturer or "
             "measure before closing.")
            + " With a smaller L1 the converter ripple grows proportionally (∝ 1/L1). Limit: the converter's active admittance (current "
            "loop with digital delay) is not in the sweep – the converter is treated as a short circuit at high frequency."), sS))
    out.append(Paragraph(T(lang,
        "Reprodução de caso experimental publicado (Energies 18(3):556, 2025 – ponte de diodos 6 pulsos, filtro ativo 25 A, 15 kHz, "
        "380 V; script gestao/validacao/atp_caso_energies2025.py): medido 29,1 % → 5,6 %; este modelo 30,9 % → 8,0 % (5 iterações). "
        "A redução é reproduzida; o modelo fica 2,4 pontos acima do ensaio nas ordens altas (lado da segurança: o controle real é mais "
        "rápido que o equivalente P + antecipação, e a impedância da fonte do ensaio não foi publicada).",
        "Reproduction of a published experimental case (Energies 18(3):556, 2025 – 6-pulse diode bridge, 25 A active filter, 15 kHz, "
        "380 V): measured 29.1 % → 5.6 %; this model 30.9 % → 8.0 % (5 iterations). "
        "The reduction is reproduced; the model stays 2.4 points above the test at the high orders (safe side: the real control is "
        "faster than the P + feed-forward equivalent, and the test source impedance was not published)."), sS))
    out.append(Paragraph(T(lang,
        "Limite desta conferência: ela prova que o modelo está implementado como pretendido e que as conclusões resistem às premissas; "
        "a amplitude absoluta acima de 3 kHz só é confirmada por medição de supraharmônicas (IEC 61000-4-7 anexo B / IEC 61000-4-30) "
        "no comissionamento, com o filtro ligado e desligado.",
        "Limit of this check: it proves the model is implemented as intended and that the conclusions withstand the assumptions; "
        "the absolute amplitude above 3 kHz is only confirmed by a supraharmonic measurement (IEC 61000-4-7 annex B / IEC 61000-4-30) "
        "at commissioning, with the filter on and off."), sS))
    return out


def _tr(txt, lang):
    if lang != "en":
        return txt
    try:
        from .doc_mestre import traduzir
        return traduzir(txt, "en")
    except Exception:
        return txt
