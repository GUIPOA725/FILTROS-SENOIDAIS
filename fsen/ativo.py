"""SVG (compensador estático de reativos) e AHF (filtro ativo de harmônicas) – dimensionamento – v1.38.0.

Diferente do banco/filtro passivo: aqui não se projeta reator nem capacitor – escolhem-se MÓDULOS de fabricante
(catálogo atualizável em fsen/ativo_catalogo.py) e verifica-se o resultado contra as normas:

  • carga: por MEDIÇÃO (P, FP, espectro de corrente por ordem) ou por ESTIMATIVA (lista de cargas com espectro típico,
    cargas do mesmo tipo somadas aritmeticamente (α = 1); tipos diferentes pela IEC TR 61000-3-6, α = 1 / 1,4 / 2 –
    v1.54.0 (banca M));
  • corrente de compensação: I = √(I_harm² + I_q² + I_deseq²)  (o módulo é limitado pela corrente RMS total de saída);
  • escolha dos módulos: menor combinação do catálogo (≤ máx. em paralelo) com N·I_mód·derating ≥ I·margem;
  • conferências: IEEE 519-2022 (TDD e limites por ordem pela relação Isc/IL; THDv), PRODIST Módulo 8 (DTT ≤ 10 %
    até 2,3 kV), banco de capacitores SEM reator na mesma barra (proibido com AHF/SVG), TC, proteção, perdas e ventilação.
"""
import math
from dataclasses import dataclass, field, asdict

from .trafos import TrafosParalelo
from typing import Any, Dict, List

from . import ativo_catalogo as AC

RAIZ3 = math.sqrt(3)
FABRICANTE_PADRAO = "COEPOWER"   # v1.40.1 (engenheiro, 16/12/2026): fabricante de referência da Electric – os outros entram na comparação
# v1.41.0 (engenheiro, 16/12/2026): as duas opções PRINCIPAIS em baixa tensão – CoePower (padrão) e Sinexcel; as demais só na comparação
FABRICANTES_PRINCIPAIS = ["COEPOWER", "SINEXCEL"]

# Espectros típicos (fração da fundamental) – usados só na ESTIMATIVA, quando não há medição.
# v1.54.0 (banca M – espectro): os valores POR ORDEM não têm tabela/página de fonte primária conferida – são PREMISSA. O THDi
# total de cada perfil cai na faixa da literatura (guias de aplicação de fabricantes de inversores, referências [1] [2] do estudo
# ATP) e o 6 pulsos com 3 % é conferido pela calibração do modelo ATP em barra firme (seção 3.1 do estudo) – campo "fonte".
ESPECTROS = {
    "vfd6_sem_reator": dict(nome="Inversor 6 pulsos sem reator (THDi ≈ 80 %)", fp_desl=0.97,
                            h={5: .64, 7: .45, 11: .085, 13: .075, 17: .05, 19: .04, 23: .03, 25: .025}),
    "vfd6_com_reator": dict(nome="Inversor 6 pulsos com reator 3 % CA/CC (THDi ≈ 38 %)", fp_desl=0.97,
                            h={5: .33, 7: .13, 11: .08, 13: .05, 17: .04, 19: .03, 23: .02, 25: .02},
                            fonte="PREMISSA calibrada: valores por ordem sem tabela de fonte primária; THDi ≈ 37 % (barra firme) dentro da "
                                  "faixa da literatura para impedância de entrada de 3 % (35–45 %) e conferido pela calibração do modelo "
                                  "ATP em barra firme (estudo ATP, seção 3.1); vale para reator CA ou indutor CC equivalentes"),
    "vfd12": dict(nome="Conversor 12 pulsos (THDi ≈ 11 %)", fp_desl=0.96,
                  h={5: .02, 7: .015, 11: .08, 13: .06, 23: .025, 25: .02}),
    "afe": dict(nome="Inversor regenerativo / AFE (THDi ≈ 4 %)", fp_desl=1.0,
                h={5: .02, 7: .015, 11: .01, 13: .01, 17: .005, 19: .005}),
    "cc_tiristor": dict(nome="Acionamento CC a tiristor 6 pulsos (laminador, THDi ≈ 30 %)", fp_desl=0.75,
                        h={5: .20, 7: .14, 11: .09, 13: .07, 17: .05, 19: .04, 23: .03, 25: .03}),
    "forno_inducao": dict(nome="Forno de indução – retificador a tiristor 6 pulsos (THDi ≈ 30 %, interharmônicas)", fp_desl=0.92,
                          h={5: .25, 7: .12, 11: .08, 13: .05, 17: .04, 19: .03, 23: .02, 25: .02}),
    "forno_inducao_12p": dict(nome="Forno de indução – retificador 12 pulsos (THDi ≈ 12 %, interharmônicas)", fp_desl=0.92,
                              h={5: .03, 7: .02, 11: .08, 13: .05, 23: .02, 25: .02}),
    "motor_direto": dict(nome="Motor em partida direta / soft-starter (linear)", fp_desl=0.85, h={}),
    "linear": dict(nome="Carga linear (resistiva, iluminação LED de boa qualidade)", fp_desl=0.98, h={}),
}

# IEEE 519-2022 tabela 2 (120 V – 69 kV; valores iguais aos da 2014): limites de corrente em % de IL por faixa de ordem e TDD, por Isc/IL
IEEE519_I = [  # (Isc/IL até, [h<11, 11–17, 17–23, 23–35, 35–50], TDD)
    (20, [4.0, 2.0, 1.5, 0.6, 0.3], 5.0), (50, [7.0, 3.5, 2.5, 1.0, 0.5], 8.0), (100, [10.0, 4.5, 4.0, 1.5, 0.7], 12.0),
    (1000, [12.0, 5.5, 5.0, 2.0, 1.0], 15.0), (math.inf, [15.0, 7.0, 6.0, 2.5, 1.4], 20.0)]


@dataclass
class PedidoAtivo(TrafosParalelo):
    cliente: str = ""
    projeto: str = ""
    destino_entrega: str = ""             # v1.49.9: local de entrega dos módulos (cidade/obra) – vai no pedido de cotação ao fabricante
    # v1.50.0 (REQ-ATV-023): RFQ da montadora – requisitos da ET do cliente e condições (vazio/0 = texto padrão, sem mudar projetos antigos)
    montadora: str = ""                   # nome da montadora (capa "Preparado para"); vazio = "Montadora de painéis"
    et_cliente: str = ""                  # documento de referência do cliente (ex.: "Termo de Referência FRAPORT – set/2026")
    req_cliente: List[Dict[str, str]] = field(default_factory=list)   # [{item, requisito, ref}] da ET do cliente que tocam o painel
    garantia_meses: int = 0               # garantia exigida pelo cliente final (0 = garantia padrão da montadora, a informar)
    prazo_cliente_dias: int = 0           # prazo total da obra pelo cliente (0 = não informado)
    montadora_instalacao: bool = False    # inclui a instalação em campo como item opcional da cotação
    # v1.50.0 (REQ-ATV-024): RFQ da instalação no local (3.º RFQ: fabricante × montadora × instaladora)
    instaladora: str = ""                 # nome da empresa de instalação ("" = genérico)
    turnkey: bool = False                 # contrato turnkey com o cliente final (a Electric responde pelo conjunto)
    descricao_local: List[str] = field(default_factory=list)      # o que se viu no local (levantamento de campo)
    instalacao: Dict[str, Any] = field(default_factory=dict)       # v1.56.0: planta, QGBT, área livre, rotas (fsen/instalacao_local.py)
    fotos_campo: Dict[str, Any] = field(default_factory=dict)      # {origem: pasta|zip (só leitura), legendas: {arquivo: legenda}}
    anexos_cliente: List[Dict[str, str]] = field(default_factory=list)  # [{titulo, origem, membro (no zip)}] – ex.: unifilar do QGBT
    tipo: str = "ahf"                     # "ahf" (harmônicas + reativo + deseq.) | "svg" (reativo + desequilíbrio) –
    # v1.41.1: uma tela só ("Filtro ativo – AHF/SVG"); o tipo sai das funções marcadas (harmônicas → AHF)
    tensao_v: float = 380.0
    freq_hz: float = 60.0
    fios: str = "3P3W"                    # "3P3W" (sem neutro) | "3P4W" (com neutro – AHF compensa o neutro)
    trafo_kva: float = 1000.0             # potência TOTAL (soma dos trafos em paralelo)
    trafo_qtd: int = 1                    # v1.64.0: transformadores IGUAIS em paralelo (cada um = trafo_kva / trafo_qtd)
    trafos_det: list = field(default_factory=list)   # v1.64.0: transformadores DIFERENTES em paralelo: [{nome, kva, z_pct, xr}]; vale se a soma = trafo_kva
    trafo_z_pct: float = 6.0
    scc_rede_mva: float = 250.0           # curto-circuito da concessionária no primário (0 = barramento infinito)
    pcc: str = ""                         # v1.54.0 (banca H2): ponto de avaliação da IEEE 519 ("" = barra de BT do ponto de ligação)
    modo_carga: str = "medicao"           # "medicao" | "estimativa"
    # medição (no ponto de instalação, pior caso de 15 min / P95)
    p_kw: float = 0.0
    fp_atual: float = 0.85                # FP de deslocamento (cos φ da fundamental)
    harm_a: Dict[int, float] = field(default_factory=dict)   # corrente harmônica por ordem (A)
    deseq_a: float = 0.0                  # corrente de sequência negativa a compensar (A) – só se o objetivo pedir
    i_neutro_a: float = 0.0               # corrente de neutro medida (3P4W)
    # estimativa: [{tipo, kw, qtd, fu}]  (fu = fator de utilização simultânea)
    cargas: List[dict] = field(default_factory=list)
    # objetivos
    fp_alvo: float = 0.98
    corrigir_fp: bool = True
    thdi_alvo_pct: float = 0.0            # 0 = usar o TDD da IEEE 519 pela relação Isc/IL
    compensar_deseq: bool = False
    margem: float = 1.20                  # margem sobre a corrente calculada (crescimento, picos, envelhecimento)
    # v1.42.0 – composição dos módulos e prioridade de limitação (manuais CoePower AHF pág 66-67/78, Sinexcel P5 pág 30)
    composicao: str = "auto"              # "auto" | "ahf" (tudo no mesmo módulo) | "ahf_svg" (AHF p/ harmônicas + SVG p/ reativo/deseq.)
    prioridade: str = "auto"              # "auto" | "harmonicas" | "reativo" | "desequilibrio" | "nenhuma"
    custo_svg_rel: float = 0.6            # custo por ampère do SVG ÷ AHF, quando o catálogo não tem preço – conferir com cotação
    parte: str = ""                       # "" | "ahf_misto" | "svg_misto" (uma das partes de uma composição AHF + SVG)
    # fabricante e ambiente
    fabricante: str = FABRICANTE_PADRAO
    montagem: str = "rack"                # "rack" (em painel) | "parede"
    amb_c: float = 40.0                   # temperatura de PROJETO do ar na entrada dos módulos (sala climatizada: setpoint)
    altitude_m: float = 1000.0
    # v1.41.0 – instalação e operação (fsen/ativo_operacao.py)
    sala: str = "climatizada"             # "climatizada" | "ventilada" (ar externo filtrado)
    temp_externa_max_c: float = 38.0      # máxima do ar externo no local (verão)
    temp_falha_ac_c: float = 0.0          # sala climatizada SEM o ar-condicionado (0 = ar externo + 7 K)
    ac_redundante: bool = True            # ar-condicionado N+1
    outras_perdas_sala_kw: float = 0.0    # outros equipamentos que aquecem a mesma sala
    dT_painel_c: float = 5.0              # v1.49.4: ar da sala → entrada dos módulos dentro do painel (premissa 5 °C; Schaffner até 10)
    # v1.50.0 (REQ-ATV-020): sala "abrigada" (não climatizada, grande, pé-direito alto) e ano climático típico (8760 h)
    clima_arquivo: str = ""               # EPW em dados/clima (nome ou parte dele) – liga a simulação anual; "" = sem simulação
    sala_volume_m3: float = 0.0           # 0 = desconhecido (ΔT interno premissa 3 °C)
    sala_trocas_h: float = 0.0            # renovações de ar/h; 0 = premissa 4/h
    sala_tau_h: float = 0.0               # constante de tempo térmica da sala (h); 0 = premissa 4 h
    sala_ganho_solar_c: float = -1.0      # °C a 1000 W/m²; < 0 = premissa 2 °C
    sala_estratificacao_c: float = 0.0    # tomada de ar baixa mais fria que a média da sala
    sala_exaustao_duto: bool = False      # ar quente dos painéis por duto para fora da sala
    carga_temperatura: str = "constante"
    termico_base: str = "conservador"     # v1.50.0: "conservador" = modelo térmico mais quente; "fabricante" = manual (ponto de campo = sensibilidade)  # "constante" (conservador) | "chiller" (carga cresce com o ar externo – premissa)
    poeira: str = "industrial"            # "limpa" | "industrial" | "pesada" | "condutiva"
    umidade_condensacao: bool = False
    notches: str = "auto"                 # "auto" (pelas cargas a tiristor) | "sim" | "nao"
    reator_scr_pct: float = 0.0           # reator/trafo de comutação dos conversores a tiristor (% na base deles; 0 = não informado)
    kva_scr: float = 0.0                  # potência dos conversores a tiristor quando a carga é por medição
    sistema_notch: str = "geral"          # IEEE 519-1992 tab. 10.2: "especial" | "geral" | "dedicado"
    notch_medido: Dict[str, object] = field(default_factory=dict)   # v1.50.0 (REQ-INT-004): entalhes MEDIDOS na forma de onda (ponte_qee.entalhes)
    carga_rapida: bool = False            # laminador, solda, forno, prensa: variação rápida da carga
    # painel (fase 2 – v1.39.0)
    painel_alt_mm: float = 2000.0         # altura do painel sem a base de 100 mm
    painel_prof_max_mm: float = 800.0     # profundidade máxima admitida na sala
    exaustao: str = "frente_tras"         # "frente_tras" (portas perfuradas, ventiladores dos módulos) | "teto" (exaustores)
    entrada_cabos: str = "baixo"          # "baixo" | "cima"
    # rede
    bancos_existentes: List[dict] = field(default_factory=list)   # [{kvar, reator: bool, fd_pct}]
    origem_dados: Dict[str, str] = field(default_factory=dict)
    # v1.44.0 – conferência da medição (fsen/ativo_medicao.py): números do relatório e do medidor do painel
    base_carga: str = "auto"              # "auto" | "medicao" | "medicao_corrigida" | "placa" (escolha do engenheiro)
    usar_medicao: bool = True             # v1.48.3: chave "Usar a medição de campo no projeto" – False = só dados de placa
    med_justificativa: str = ""           # v1.48.4: obrigatória para usar uma medição INCONSISTENTE (fica no memorial)
    med_v_linha_v: float = 0.0            # tensão de linha MÉDIA medida pelo analisador
    med_i_fases_a: List[float] = field(default_factory=list)   # [IA, IB, IC] RMS no momento de maior carga
    med_fp_real: float = 0.0              # FP verdadeiro (total) informado no relatório
    med_thdi_pct: float = 0.0             # THDi com carga informado no relatório
    med_thdv_pct: float = 0.0             # THDv medido (fundo da rede)
    painel_v_linha_v: float = 0.0         # multimedidor fixo do painel (foto da tela): tensão de linha
    painel_i_a: float = 0.0               # ... corrente média
    painel_p_kw: float = 0.0              # ... potência ativa
    painel_thdi_pct: float = 0.0          # ... THDi, se a tela mostrar
    med_cargas_ligadas: int = 0           # cargas principais ligadas durante a medição (ex. 2 chillers)
    med_cargas_total: int = 0             # cargas que funcionam juntas no pior caso (ex. 4 chillers)
    med_dias_diferentes: bool = False     # cargas medidas em dias diferentes
    harm_a_medido: Dict[int, float] = field(default_factory=dict)   # espectro original, quando o engenheiro usa o corrigido
    tc_posicao: str = "auto"              # v1.44.0: "auto" | "carga" (TC depois do ponto de ligação) | "rede" (TC na entrada)
    # v1.45.0 – decisões de montagem do painel rack: "auto"/-1/0 = a plataforma recomenda; o engenheiro pode trocar
    modulos_reserva: int = -1             # módulos a mais (N+1); -1 = automático (1 reserva a partir de 3 módulos)
    tecnologia: str = "auto"              # v1.51.0 (REQ-ATV-028): "auto" = padrão do fabricante (SiC); "SiC" | "IGBT" (2ª opção)
    mod_por_gabinete: int = 0             # máx. de módulos por gabinete; 0 = automático (catálogo do fabricante / altura)
    alim_por_gabinete: int = 1            # v1.52.0 (REQ-ATV-029): 1 = um disjuntor geral por gabinete; 2 = dois disjuntores embaixo, cada um com
                                          # seu barramento vertical (metade dos módulos) e seu alimentador do QGBT (padrão vertical)
    protecao_painel: str = "auto"         # v1.49.6: "auto" = "vertical_geral" (1ª: só disjuntor geral) | "modulo_geral_gab" (2ª: arranjo
    #                                       anterior, MCCB por módulo + geral por gabinete); "modulo_geral_unico"/"geral_gab" só p/ projetos antigos
    disj_qgbt_a: float = 0.0              # disjuntor de saída disponível no QGBT para o filtro (A); 0 = não informado
    comando_externo: bool = False         # v1.50.0 (REQ-ATV-025): False = padrão do fabricante – só disjuntor geral + IHM (sem trafo de
                                          # comando, emergência, sinaleiros, relé, termostato, DPS, resistência, iluminação/tomada)
    # v1.50.0 (REQ-ATV-026): medidor FIXO de qualidade de energia do sistema (fornecido e instalado pela instaladora)
    medidor_fixo: bool = False            # True = ET do cliente pede medidor permanente (ex.: classe A IEC 61000-4-30 integrado à supervisão)
    medidor_classe: str = "A"             # classe do medidor pela IEC 61000-4-30 (A ou S)
    medidor_local: str = ""               # onde mede (ex.: entrada do QGBT, junto ao disjuntor geral do trafo)
    medidor_integracao: str = ""          # supervisão do cliente que recebe os dados (ex.: PME) e protocolo
    disj_qgbt_fabricante: str = ""        # v1.50.0 (REQ-ATV-024): fabricante do chassi/disjuntor existente no QGBT (equipamento do cliente)
    disj_qgbt_modelo: str = ""            # linha/modelo do disjuntor extraível compatível com o chassi existente
    tc_auxiliar: str = "auto"             # "auto" | "secundario_1a" (ex. 4000/5 → 800/1) | "mesma_relacao" | "intermediario"
    #                                       (TC menor + TC intermediário) | "nao" (só com confirmação do fabricante)
    # v1.46.0 – projeto executivo (fsen/ativo_eletrico.py e esquema fsen/eplan/ativo_qet.py)
    dist_qgbt_m: float = 20.0             # comprimento do alimentador QGBT → painel do filtro (m)
    dist_tc_m: float = 30.0               # comprimento do cabo dos TC (barramento do QGBT → bornes do painel) (m)
    bandeja_compartilhada: bool = True    # os alimentadores dos gabinetes na mesma bandeja (fator de agrupamento)
    alimentador_secao_min_mm2: float = 0.0     # v1.64.0: seção mínima do alimentador escolhida pelo engenheiro (0 = a menor que passa)
    alimentador_sem_sobrecarga: bool = False   # v1.53.1 (REQ-ATV-036): cabo por Iz ≥ IB – os módulos limitam a própria corrente
    #                                            (IEC 60364-4-43 §433.3.1 b); o disjuntor do QGBT protege só contra curto
    # v1.47.0 – DOCUMENTO MESTRE: unifilar do cliente e dados de campo, cada valor com a sua FONTE (arquivo/página/foto);
    # o que não tem fonte fica "a confirmar" e vira ponto de espera no documento (nada é inventado).
    unifilar_cliente: Dict = field(default_factory=dict)   # {trafo, entrada, barramento, tc_principal, medidor, rede, ponto_ligacao,
                                                           #  alimentadores: [...], fontes: {chave: fonte}}
    harm_v_pct: Dict[int, float] = field(default_factory=dict)   # tensão harmônica por ordem (% da fundamental) no ponto medido
    med_ponto: str = ""                   # onde foi a medição (ex. secundário do TR-05, entrada do QGBT)
    med_periodo: str = ""                 # período / data da medição
    med_estatistica: str = ""             # estatística das tabelas (máx., P95, média) – IEC 61000-4-30 / IEEE 519
    requisitos_cliente: Dict = field(default_factory=dict)  # TR / RFQ: normas, metas, IP, idioma, ensaios… {item: texto}
    estudo_hf: str = "auto"               # v1.48.0: estudo ATP de alta frequência AHF × inversores × trafo ("auto" | "sim" | "nao")
    atp_modulos: str = "operacao"         # v1.48.8 (sem uso desde a v1.49.0 – o ATP simula os módulos LIGADOS)
    modulo_modelo: str = ""               # v1.61.0: escolha do engenheiro – modelo do módulo (ex. "E-AHF/150-0.4"); "" = plataforma escolhe
    #                                       (usar quando o estudo ATP pede mais corrente que o critério da IEEE 519 – ex. modo resistor harmônico)
    n_modulos_total: int = 0              # v1.49.0: escolha do engenheiro – total de módulos instalados (0 = dimensionamento da plataforma)
    modulos_desligados: int = 0           # v1.49.0: escolha do engenheiro – módulos desligados como reserva fria (0 = todos ligados)
    limite_corrente_pct: float = 0.0      # v1.49.1: set point "Current limit" do módulo (% da nominal); 0 = 100 % (sem limite)
    # v1.49.2 – dados do local e da proposta
    acionamento_cargas: str = "desconhecido"  # "desconhecido" | "6p" (6 pulsos, diodos) | "6p_indutor" (indutor CC/reator) | "afe" (retificador ativo / baixa harmônica)
    # v1.49.7 (REQ-ATV-007) – inversor REAL de campo para o estudo ATP (manual do drive / plaqueta / foto); cada valor com fonte
    drv_modelo: str = ""                  # ex. "VACON NX refrigerado a líquido (gabinete Danfoss, chiller Carrier)"
    drv_codigo: str = ""                  # código de tipo da plaqueta (ex. VACON "NXP 0520 5 A 0 N 1 YWV …") – decodificado se a família for conhecida
    drv_entrada: str = "auto"             # "auto" ou tecnologia de dados/inversores_tecnologias.yaml (sem, reator_ca, indutor_cc, ca_cc, 12p, 18p, afe, passivo)
    drv_ldc_pct: float = 0.0              # indutor CC (% equivalente); 0 = premissa da tecnologia
    drv_cdc_uf_kw: float = 0.0            # capacitor do barramento CC (µF/kW); 0 = calibrado em barra firme (40 µF/kW)
    drv_cx_uf: float = 0.0                # capacitores EMC (X) por fase de cada inversor (µF); 0 = premissa 3 µF
    drv_lcl_l1_uh: float = 0.0            # AFE: filtro LCL – L lado conversor (µH)
    drv_lcl_c_uf: float = 0.0             # AFE: filtro LCL – C (µF por fase)
    drv_lcl_l2_uh: float = 0.0            # AFE: filtro LCL – L lado rede (µH)
    drv_l_pct: float = 0.0                # impedância do reator/indutor (% na base do inversor); 0 = pelos µH/A ou premissa 3 %
    drv_l_uh: float = 0.0                 # indutância do reator por fase (µH) – manual do drive
    drv_l_a: float = 0.0                  # corrente nominal do reator (A) – manual do drive
    drv_fsw_khz: float = 0.0              # chaveamento do inversor (kHz); 0 = premissa 2 kHz
    drv_fonte: str = ""                   # fonte dos dados do inversor (manual, tabela, página, foto)
    atp_modelo_carga: str = "auto"          # v1.49.7 (REQ-ATV-010): "auto" | "inversores" | "medicao" (cargas mistas: corrente medida)
    atp_modelo_ahf: str = "referencia"      # v1.63.0: modelo do filtro no ATP: "referencia" (refinada por rodadas) | "completo" (conversor + MODELS)
    # v1.64.0 – modelo completo: módulos em paralelo, amortecimento e taxa; trafo do cliente e capacitâncias da rede (REQ-SIM-016/018)
    atp_paralelo: str = "auto"              # "auto" | "separados" (um circuito e um controle por módulo) | "equivalente" (um conversor só)
    atp_g_amort_s: float = 0.25             # amortecimento ativo por módulo de 150 A (S); 0 = sem – PREMISSA
    atp_taxa_comp: float = 0.0              # taxa de compensação; 0 = automático (0,95 com módulos IGBT independentes, 1 nos demais) – PREMISSA
    atp_trafo_modelo: str = "nativo"        # "nativo" (transformador saturável pronto do ATP/ATPDraw) | "rl" (dispersão R-L por fase)
    atp_trafo_lig: str = "Dyn"              # Dyn | YNd | YNyn | Dd
    atp_v_mt: float = 13800.0               # tensão de linha da MT (V); 23,1 kV ou outra pela placa
    atp_trafo_io_pct: float = 0.0           # corrente a vazio de placa (%); 0 = PREMISSA
    atp_trafo_po_w: float = 0.0             # perdas a vazio de placa (W, por trafo); 0 = PREMISSA
    atp_c_ab_nf: float = 1.0                # capacitância entre alta e baixa por trafo (nF) – PREMISSA até o ensaio
    atp_c_barra_nf: float = 1.0             # barramento + disjuntores do QGBT, por fase à terra (nF) – PREMISSA
    harm_ang_graus: Dict[int, float] = field(default_factory=dict)   # ângulo de cada harmônica medida (° seno, fase A), se o analisador der
    atp_casos_extra: List[str] = field(default_factory=list)   # casos opcionais do ATP (o padrão é só o caso real)
    disj_reserva_a: float = 0.0           # corrente nominal dos disjuntores reserva existentes onde o filtro será ligado (0 = não informado)
    n_disj_reserva: int = 0               # quantos disjuntores reserva há
    supervisorio: str = ""                # sistema do cliente para integrar medidor/filtro (ex. "Schneider PME + EBO")
    janela_intervencao: str = ""          # ex. "22 h às 4 h"
    proposta_etapas: bool = False         # proposta em 2 etapas: medição/estudo firme + filtro orientativo
    garantia_meses: int = 12
    relatorios_garantia: str = ""         # ex. "trimestrais" (relatórios do medidor durante a garantia)
    proposta: Dict[str, Any] = field(default_factory=dict)   # v1.57.0: dados da proposta no layout novo (fsen/proposta_electric.py)

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        p = PedidoAtivo()
        for k, v in (d or {}).items():
            if hasattr(p, k):
                setattr(p, k, v)
        p.harm_a = {int(k): float(v) for k, v in (p.harm_a or {}).items()}
        p.harm_a_medido = {int(k): float(v) for k, v in (p.harm_a_medido or {}).items()}
        p.harm_ang_graus = {int(k): float(v) for k, v in (getattr(p, 'harm_ang_graus', None) or {}).items()}
        p.harm_v_pct = {int(k): float(v) for k, v in (p.harm_v_pct or {}).items()}
        return p


def _alpha(h):
    """Expoente de soma da IEC 61000-3-6 (fontes harmônicas de fases independentes)."""
    return 1.0 if h < 5 else (1.4 if h <= 10 else 2.0)


def carga(ped: PedidoAtivo):
    """P, Q, I1 e espectro de corrente (A por ordem) na barra, pela medição ou pela estimativa."""
    V = ped.tensao_v
    if ped.modo_carga == "estimativa" and ped.cargas:
        P = Q = 0.0
        por_tipo = {}                              # v1.54.0 (banca M): cargas do MESMO tipo na mesma barra → soma aritmética (α = 1)
        linhas = []
        for c in ped.cargas:
            esp = ESPECTROS.get(c.get("tipo"), ESPECTROS["linear"])
            kw = float(c.get("kw", 0)) * float(c.get("qtd", 1)) * float(c.get("fu", 1.0))
            fp = float(c.get("fp") or esp["fp_desl"])
            q = kw * math.tan(math.acos(min(fp, 1.0)))
            i1 = math.hypot(kw, q) * 1000 / (RAIZ3 * V)
            P, Q = P + kw, Q + q
            pt = por_tipo.setdefault(str(c.get("tipo") or "linear"), {})
            for h, frac in esp["h"].items():
                pt[h] = pt.get(h, 0.0) + frac * i1         # mesma família de conversor: fases quase coerentes (independe de qtd/linhas)
            linhas.append(dict(tipo=esp["nome"], kw=kw, fp=fp, i1=i1, fonte_espectro=esp.get("fonte", "PREMISSA – espectro típico")))
        soma = {}
        for pt in por_tipo.values():                   # tipos diferentes de conversor: IEC TR 61000-3-6 (α = 1 / 1,4 / 2)
            for h, a in pt.items():
                soma[h] = soma.get(h, 0.0) + a ** _alpha(h)
        harm = {h: s ** (1 / _alpha(h)) for h, s in soma.items()}
        origem = ("estimativa por lista de cargas (espectros típicos – PREMISSA): cargas do mesmo tipo somadas aritmeticamente (α = 1)"
                  + ("; tipos diferentes pela IEC TR 61000-3-6 (α = 1 / 1,4 / 2)" if len(por_tipo) > 1 else ""))
    else:
        from .ativo_medicao import _fator_cobertura
        k = _fator_cobertura(ped)              # v1.44.0: medição com parte das cargas ligadas → pior caso
        P = float(ped.p_kw) * k
        fp = min(max(float(ped.fp_atual), 0.1), 1.0)
        Q = P * math.tan(math.acos(fp))
        harm = {int(h): float(a) * k for h, a in (ped.harm_a or {}).items() if float(a) > 0 and int(h) > 1}
        linhas = []
        origem = "medição informada" + (f" × {k:.2f} (pior caso {ped.med_cargas_total} cargas; medição com "
                                         f"{ped.med_cargas_ligadas})" if k > 1 else "")
    I1 = math.hypot(P, Q) * 1000 / (RAIZ3 * V) if V else 0.0
    Ih = math.sqrt(sum(a * a for a in harm.values()))
    return dict(P_kw=P, Q_kvar=Q, I1=I1, harm=dict(sorted(harm.items())), Ih=Ih, thdi=Ih / I1 * 100 if I1 else 0.0,
                fp_desl=P / math.hypot(P, Q) if (P or Q) else 1.0, linhas=linhas, origem=origem)


def rede(ped: PedidoAtivo):
    """Impedância de curto-circuito na barra (trafo + concessionária) e Isc."""
    V = ped.tensao_v
    Zb = V * V / (ped.trafo_kva * 1000)
    Xt = ped.trafo_z_pct / 100 * Zb
    Xr = V * V / (ped.scc_rede_mva * 1e6) if ped.scc_rede_mva else 0.0
    X = Xt + Xr
    Isc = V / (RAIZ3 * X)
    out = dict(X_ohm=X, Isc_a=Isc, Scc_mva=RAIZ3 * V * Isc / 1e6, I_trafo=ped.trafo_kva * 1000 / (RAIZ3 * V),
               rede_infinita=not ped.scc_rede_mva, z_premissa=z_premissa(ped))     # v1.54.0 (banca H2)
    out.update(ik_iec60909(ped))
    return out


# v1.55.0: IEC 60076-5:2006 tab. 1 (impedância de curto mínima reconhecida, trafo de 2 enrolamentos) e tab. 2 (potência de curto
# da rede a usar quando não especificada – §3.2.2.4), e tolerância de Z da IEC 60076-1 (±10 % para Z < 10 %)
Z_MIN_IEC60076_5 = [(630, 4.0), (1250, 5.0), (2500, 6.0), (6300, 7.0), (25000, 8.0), (40000, 10.0), (63000, 11.0), (100000, 12.5)]
SCC_IEC60076_5 = [(24.0, 500.0), (36.0, 1000.0), (72.5, 3000.0), (123.0, 6000.0)]     # Um (kV) → MVA (prática europeia)
UM_DE_UN = [(6.6, 7.2), (11.0, 12.0), (15.0, 17.5), (22.0, 24.0), (33.0, 36.0), (46.0, 52.0), (69.0, 72.5), (115.0, 123.0)]
TOL_Z = 0.10


def z_min_iec60076_5(kva):
    return next((z for lim, z in Z_MIN_IEC60076_5 if kva <= lim), None)


def scc_iec60076_5(un_kv):
    """Potência de curto da rede (MVA) da IEC 60076-5 tab. 2 para a tensão nominal un_kv (Um = próxima tensão máxima)."""
    um = next((u for un, u in UM_DE_UN if un_kv <= un), None)
    return next((s for u, s in SCC_IEC60076_5 if um is not None and um <= u), None), um


def faixa_isc_il(ped, rd, isc_il):
    """v1.55.0: Isc/IL mínimo e máximo dentro das incertezas – Z do trafo ±10 % (IEC 60076-1) se é premissa e, sem a Scc, de
    barramento infinito até a Scc da IEC 60076-5 tab. 2. Devolve (lo, hi, scc_norma, um)."""
    V = float(ped.tensao_v)
    Zb = V * V / (ped.trafo_kva * 1000)
    Xt = ped.trafo_z_pct / 100 * Zb
    Xr = V * V / (ped.scc_rede_mva * 1e6) if ped.scc_rede_mva else 0.0
    X = Xt + Xr
    tol = TOL_Z if rd.get("z_premissa") else 0.0
    un = float((((getattr(ped, "unifilar_cliente", None) or {}).get("rede") or {}).get("v_kv")) or 13.8)
    s_n, um = scc_iec60076_5(un)
    Xr_lo = (V * V / (s_n * 1e6) if s_n else 0.0) if rd.get("rede_infinita") else Xr
    hi = isc_il * X / ((1 - tol) * Xt + Xr)
    lo = isc_il * X / ((1 + tol) * Xt + Xr_lo)
    return lo, hi, s_n, um


def z_premissa(ped):
    """v1.54.0 (banca H2): Z do trafo sem placa? (fonte do unifilar do cliente vazia ou marcada premissa/a confirmar)."""
    fz = str(((getattr(ped, "unifilar_cliente", None) or {}).get("fontes") or {}).get("trafo.z_pct") or "").lower()
    return (not fz) or "premissa" in fz or "confirmar" in fz


def cargas_fora_il(ped):
    """v1.54.0 (banca H2/H3): alimentadores do PCC (unifilar do cliente) que não são reserva e não têm carga informada –
    a IEEE 519 pede IL = demanda máxima de TODAS as cargas no PCC; a plataforma não inventa o valor, só avisa."""
    out = []
    for a in ((getattr(ped, "unifilar_cliente", None) or {}).get("alimentadores") or []):
        dsc = str(a.get("descricao") or "")
        if "reserva" in dsc.lower() or a.get("carga_kw") not in (None, "", 0, 0.0) or a.get("filtro"):
            continue
        out.append(f"{a.get('tag') or '?'} \"{dsc}\"" + (f" ({a['disj_a']:g} A)" if a.get("disj_a") else ""))
    return out


C_MAX_BT = 1.10          # IEC 60909-0:2016 tab. 1 – BT com tolerância de tensão +10 % (1,05 só se a tolerância for +6 %)
R_X_TRAFO = {True: 0.15, False: 0.25}   # R/X do trafo de distribuição (PREMISSA sem a placa: uR não informado)


def ik_iec60909(ped):
    """v1.49.7 (auditoria B1) – corrente de curto trifásica MÁXIMA na barra do QGBT pela IEC 60909-0:2016: fonte de tensão
    equivalente c·Un/√3 (c_max 1,10), impedância do trafo corrigida por KT = 0,95·c_max/(1 + 0,6·xT) (§6.3.3) e rede a montante
    c·Un²/S"kQ com RQ = 0,1·XQ (§6.2). É a corrente para a suportabilidade (disjuntores, barramentos, cabos, TC, arco).
    O Isc sem c (Isc_a) continua sendo o da razão Isc/IL da IEEE 519 (curto disponível)."""
    V = float(ped.tensao_v)
    c = C_MAX_BT
    Zb = V * V / (ped.trafo_kva * 1000)
    rx = R_X_TRAFO[ped.trafo_un_kva >= 1000]
    ZT = ped.trafo_z_pct / 100 * Zb
    XT = ZT / math.sqrt(1 + rx * rx)
    RT = rx * XT
    KT = 0.95 * c / (1 + 0.6 * XT / Zb)
    Z = complex(KT * RT, KT * XT)
    if ped.scc_rede_mva:
        ZQ = c * V * V / (ped.scc_rede_mva * 1e6)
        XQ = 0.995 * ZQ
        Z += complex(0.1 * XQ, XQ)
    Ik = c * V / (RAIZ3 * abs(Z))
    return dict(Ik_iec_a=Ik, R_iec_ohm=Z.real, X_iec_ohm=Z.imag, c_max=c, KT=round(KT, 4), R_X_iec=Z.real / Z.imag)


BANDA_FRONTEIRA = 0.10   # v1.54.0 (banca H2): Isc/IL a menos de 10 % acima de uma fronteira → classe MAIS severa (tolerância de Z
#                          ±10 % da IEC 60076-1 para Z < 10 % – de memória, confirmar; Scc da rede e IL também incertos)


def classe_ieee519(isc_il, banda=BANDA_FRONTEIRA):
    """v1.54.0 (banca H2): classe da IEEE 519-2022 tab. 2 aplicada. Se Isc/IL está até `banda` acima de uma fronteira
    (20, 50, 100, 1000), aplica a classe abaixo (mais severa) e explica. Devolve dict(faixas, tdd, isc_il, isc_il_classe,
    severa, fronteira, motivo)."""
    def _cl(x):
        for lim, faixas, tdd in IEEE519_I:
            if x < lim:
                return lim, faixas, tdd
        return IEEE519_I[-1]
    lim0, f0, t0 = _cl(isc_il)
    x_min = isc_il / (1 + banda)
    lim1, f1, t1 = _cl(x_min)
    severa = t1 < t0
    fr = next((lim for lim, _f, _t in IEEE519_I if x_min < lim <= isc_il), None)
    motivo = (f"Isc/IL = {isc_il:.1f} está a menos de {banda * 100:.0f} % da fronteira {fr:g} da tabela 2: com Z do trafo +10 % "
              f"(tolerância), Scc finita da rede ou carga maior no PCC, a razão cai para ≈ {x_min:.1f} – aplicada a classe mais severa "
              f"(TDD {t1:g} % em vez de {t0:g} %)") if severa else ""
    return dict(faixas=f1 if severa else f0, tdd=t1 if severa else t0, isc_il=isc_il, isc_il_classe=x_min if severa else isc_il,
                severa=severa, fronteira=fr, tdd_sem_banda=t0, motivo=motivo)


def limites_ieee519(isc_il, banda=BANDA_FRONTEIRA):
    """Limites (faixas por ordem, TDD) da IEEE 519-2022 tab. 2. v1.54.0 (banca H2): a menos de 10 % de uma fronteira vale a
    classe mais severa (classe_ieee519) – banda=0 dá a tabela pura. Mesmos números para toda a plataforma (comparador, ATP, mestre)."""
    c = classe_ieee519(isc_il, banda)
    return c["faixas"], c["tdd"]


def _faixa(h):
    return 0 if h < 11 else 1 if h < 17 else 2 if h < 23 else 3 if h < 35 else 4


def thdv(harm, X50, freq=60.0, V=380.0):
    """THDv (%) causado pelas correntes harmônicas na reatância da rede (X ∝ h)."""
    vf = V / RAIZ3
    return math.sqrt(sum((a * X50 * h) ** 2 for h, a in harm.items())) / vf * 100 if vf else 0.0


def necessidade(ped: PedidoAtivo, cg, rd):
    """Correntes que o equipamento precisa injetar para cumprir os objetivos."""
    V = ped.tensao_v
    IL = max(cg["I1"], 1e-6)                      # IEEE 519: IL = corrente de demanda máxima (fundamental)
    isc_il = rd["Isc_a"] / IL
    cls = classe_ieee519(isc_il)                  # v1.54.0 (banca H2): a menos de 10 % da fronteira → classe mais severa
    faixas, tdd_lim = cls["faixas"], cls["tdd"]
    alvo_thd = ped.thdi_alvo_pct or tdd_lim
    # alvo por ordem: o menor entre o limite individual da IEEE 519 e a parcela proporcional ao alvo de THD
    harm_res, comp = {}, {}
    if ped.tipo == "ahf" or ped.parte == "svg_misto":     # svg_misto: o AHF parceiro compensa as harmônicas
        Ih = cg["Ih"]
        esc = min(1.0, alvo_thd / 100 * IL / Ih) if Ih else 1.0
        for h, a in cg["harm"].items():
            lim_h = faixas[_faixa(h)] / 100 * IL * (0.25 if h % 2 == 0 else 1.0)   # pares: 25 % do limite ímpar (IEEE 519-2014;
            #                                                     a 2022 é menos restritiva para as pares – mantido o conservador)
            r = min(a * esc, lim_h, a)
            harm_res[h], comp[h] = r, a - r
    else:
        harm_res = dict(cg["harm"])                # SVG: não é dimensionado para harmônicas (só não piora)
    I_harm = math.sqrt(sum(c * c for c in comp.values())) if ped.tipo == "ahf" else 0.0
    Q_comp = 0.0
    if ped.corrigir_fp:
        P = cg["P_kw"]
        Q_comp = max(0.0, cg["Q_kvar"] - P * math.tan(math.acos(min(ped.fp_alvo, 0.9999))))
        for b in ped.bancos_existentes or []:     # bancos que ficam ligados já fornecem parte do reativo
            Q_comp = max(0.0, Q_comp - float(b.get("kvar", 0)))
    I_q = Q_comp * 1000 / (RAIZ3 * V)
    I_d = ped.deseq_a if ped.compensar_deseq else 0.0
    I_req = math.sqrt(I_harm ** 2 + (I_q + I_d) ** 2)      # auditoria 29/12/2026: reativo e desequilíbrio são de 60 Hz e, na pior fase, somam em
    #                                                        módulo (lado da segurança); só as harmônicas entram em quadratura com a fundamental
    tdd_meta = math.sqrt(sum(r * r for r in harm_res.values())) / IL * 100
    # v1.54.0 (banca H1): I_req/I_proj = corrente MÍNIMA para levar a carga à meta; tdd_meta é a meta (por construção), não uma
    # previsão. O "depois" (harm_res/comp/tdd_depois) é trocado em dimensionar() pelo DESEMPENHO PREVISTO com o instalado.
    return dict(isc_il=isc_il, classe=cls, tdd_lim=tdd_lim, faixas=faixas, alvo_thd=alvo_thd, comp=comp, harm_res=harm_res,
                comp_meta=dict(comp), harm_res_meta=dict(harm_res), tdd_meta=tdd_meta,
                I_harm=I_harm, Q_comp=Q_comp, I_q=I_q, I_d=I_d, I_req=I_req, I_proj=I_req * ped.margem,
                tdd_antes=cg["Ih"] / IL * 100, tdd_depois=tdd_meta)


# v1.54.0 (banca H4): THDi residual da rede com o AHF à carga nominal. Sem garantia no catálogo → faixa da literatura (ABB,
# Harmonics in HVAC applications, p. 8–9 = referência [2] do estudo ATP: 4–7 %), extremo superior como PREMISSA de projeto.
RESIDUAL_LITERATURA = (4.0, 7.0)
RESIDUAL_LIT_FONTE = "PREMISSA – faixa da literatura 4–7 % (guia de aplicação em HVAC, referência [2] do estudo ATP); adotado o extremo superior"


def residual_realista(m, cat_fab=None):
    """THDi residual (% de I1) do AHF instalado: garantia do fabricante > valor típico do catálogo > literatura (PREMISSA).
    Devolve (pct, fonte, tipo) com tipo em "garantido" | "tipico" | "premissa"."""
    for src in (m or {}, cat_fab or {}):
        v = src.get("thdi_residual_pct")
        if v:
            tipo = str(src.get("thdi_residual_tipo") or "tipico").lower()
            tipo = "garantido" if tipo.startswith("garant") else "tipico"
            return float(v), str(src.get("thdi_residual_fonte") or "catálogo do fabricante"), tipo
    return RESIDUAL_LITERATURA[1], RESIDUAL_LIT_FONTE, "premissa"


def _sinal_6p(h):
    """Sinal da harmônica h na corrente de linha da ponte de 6 pulsos ideal (série em cosseno: −1/5, +1/7, −1/11, +1/13…)."""
    return -1.0 if h % 6 == 5 else 1.0


def pico_compensacao(comp, I_fund=0.0):
    """v1.54.0 (banca M – pico): valor de pico da corrente de compensação {h: A ef.} com as fases da ponte de 6 pulsos ideal
    (PREMISSA: ângulo de comutação desprezado) + parcela fundamental (reativo/desequilíbrio) em quadratura. Devolve (pico, FC)."""
    rms = math.sqrt(sum(v * v for v in comp.values()) + I_fund ** 2)
    if rms <= 0:
        return 0.0, 0.0
    pk = 0.0
    for k in range(720):
        th = 2 * math.pi * k / 720
        y = sum(math.sqrt(2) * v * _sinal_6p(h) * math.cos(h * th) for h, v in comp.items()) + math.sqrt(2) * I_fund * math.sin(th)
        pk = max(pk, abs(y))
    return pk, pk / rms


def desempenho_previsto(ped, cg, rd, nec, esc, cat_fab=None):
    """v1.54.0 (banca H1/H4): o que o equipamento INSTALADO entrega (não a meta): o AHF compensa todas as ordens (taxa de
    compensação 100 %, padrão de fábrica) até o residual realista (garantia/típico do fabricante ou literatura) e até a
    capacidade dos módulos LIGADOS (prioridade harmônicas). Residual com a forma do espectro da carga (atenuação uniforme –
    PREMISSA conservadora para as ordens baixas; o fabricante deve garantir por ordem)."""
    IL = max(cg["I1"], 1e-6)
    harm = dict(cg["harm"])
    Ih = cg["Ih"]
    m = (esc or {}).get("modulo") or {}
    res_pct, res_fonte, res_tipo = residual_realista(m, cat_fab)
    if ped.tipo != "ahf" and ped.parte != "svg_misto":
        return None
    n_lig = int((esc or {}).get("n_ligados") or (esc or {}).get("n") or 0)
    I_ef = float((esc or {}).get("I_total") or 0) / max(int((esc or {}).get("n") or 1), 1)
    C = n_lig * I_ef
    k_res = min(1.0, res_pct / 100 * cg["I1"] / Ih) if Ih else 1.0
    comp_full = {h: a * (1 - k_res) for h, a in harm.items()}
    I_h_full = math.sqrt(sum(v * v for v in comp_full.values()))
    I_fund = math.hypot(nec["I_q"], nec["I_d"])
    I_full = math.sqrt(I_h_full ** 2 + I_fund ** 2)
    disp_h = math.sqrt(max(0.0, C * C - I_fund ** 2)) if C else 0.0          # prioridade: harmônicas antes? (ver prioridade_info)
    s = min(1.0, disp_h / I_h_full) if I_h_full else 1.0
    if ped.parte == "svg_misto":                   # o AHF parceiro faz as harmônicas: aqui só a referência do residual
        s = 1.0
    comp = {h: v * s for h, v in comp_full.items()}
    resid = {h: harm[h] - comp[h] for h in harm}
    tdd = math.sqrt(sum(r * r for r in resid.values())) / IL * 100
    pk, fc = pico_compensacao({h: a * s for h, a in harm.items()}, I_fund)    # pico com TODAS as ordens (residual zero: pior caso)
    return dict(residual_pct=res_pct, residual_fonte=res_fonte, residual_tipo=res_tipo, k_res=k_res, capacidade=C, n_ligados=n_lig,
                I_comp_100=math.hypot(Ih, I_fund),          # taxa 100 % e residual zero: teto da corrente de operação (grau de carga)
                I_comp_total=I_full, I_comp_entregue=math.sqrt(sum(v * v for v in comp.values()) + I_fund ** 2), saturado=s < 0.999,
                fator_saturacao=s, comp=comp, harm_res=resid, tdd=tdd, pico_a=pk, fator_crista=fc,
                pico_por_modulo_a=pk / n_lig if n_lig else 0.0)


def funcoes(ped):
    """Funções pedidas ao equipamento (v1.41.1)."""
    f = (["harmônicas"] if ped.tipo == "ahf" else []) + (["fator de potência"] if ped.corrigir_fp else []) \
        + (["desequilíbrio"] if ped.compensar_deseq else [])
    return f or ["fator de potência"]


def _e(lista):
    return lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " e " + lista[-1]


def reserva_auto(n_nec):
    """Recomendação de módulos reserva (v1.45.0): a partir de 3 módulos, um a mais (N+1) – perder um módulo tiraria ≥ 1/3 da
    corrente com 3 e a carga continua coberta com o reserva; com 1–2 módulos o reserva custa 50–100 % a mais."""
    return 1 if n_nec >= 3 else 0


def tecnologia_de(m):
    """SiC | IGBT do módulo (catálogo; sem o campo = IGBT, a linha antiga dos fabricantes)."""
    return str(m.get("tecnologia") or "IGBT")


def tecnologia_alvo(ped, cat_fab):
    """Tecnologia preferida: a do pedido; "auto" = padrão do fabricante (tecnologia_padrao do catálogo); vazio = sem preferência."""
    t = str(getattr(ped, "tecnologia", "auto") or "auto")
    return (cat_fab.get("tecnologia_padrao") or "") if t.lower() == "auto" else t


def derating_modulo(cat_fab, m, amb_c, altitude_m):
    """v1.54.0 (banca M – derating único): regra do catálogo; se o fabricante não declara regra de temperatura e o ar passa da
    faixa dele, aplica a MESMA redução PREMISSA usada no estudo ATP (termico_ativo.REGRA_EU: −3 %/°C acima de 40 °C) e avisa."""
    f, notas = AC.derating(cat_fab, m, amb_c, altitude_m)
    dt = m.get("derating_temperatura") or cat_fab.get("derating_temperatura")
    tmax = (m.get("faixa_temperatura_c") or cat_fab.get("faixa_temperatura_c") or [None, None])[1]
    if not dt and tmax is not None and amb_c > float(tmax):
        from .termico_ativo import REGRA_EU as _R
        k = min(1.0, _R["pct_por_c"] / 100 * (amb_c - _R["acima_c"])) if amb_c > _R["acima_c"] else 0.0
        f *= max(0.0, 1 - k)
        notas.append(f"temperatura {amb_c:g} °C: −{k * 100:.1f} % (PREMISSA −{_R['pct_por_c']:g} %/°C acima de {_R['acima_c']:g} °C, a "
                     "mesma do estudo ATP – o fabricante não declara a curva; pedida no RFQ)")
    return f, notas


def escolher_modulos(ped: PedidoAtivo, cat_fab, I_proj):
    """Menor combinação de módulos do catálogo (mesmo modelo em paralelo, até o máximo do fabricante) que atende I_proj."""
    familia = "SVG" if ped.tipo == "svg" else "AHF"
    mods = AC.modulos_para(cat_fab, familia, ped.tensao_v, ped.fios)
    if ped.tipo == "svg" and not mods:            # SVG pode ser feito com AHF em modo reativo (mesmo hardware na CoePower)
        mods = [dict(m, _via="AHF em modo reativo") for m in AC.modulos_para(cat_fab, "AHF", ped.tensao_v, ped.fios)]
    _mm = str(getattr(ped, "modulo_modelo", "") or "").strip()
    if _mm and any(str(m.get("modelo")) == _mm for m in mods):     # v1.61.0: modelo fixado pelo engenheiro
        mods = [m for m in mods if str(m.get("modelo")) == _mm]
    opcoes = []
    for m in mods:
        der, notas = derating_modulo(cat_fab, m, ped.amb_c, ped.altitude_m)     # v1.54.0 (banca M): derating único (= ATP)
        lim_pct = float(getattr(ped, "limite_corrente_pct", 0) or 0)        # v1.49.1: set point do módulo
        I_ef = float(m["corrente_a"]) * der * (lim_pct / 100 if 0 < lim_pct < 100 else 1.0)
        nmax = int(m.get("max_paralelo") or cat_fab.get("max_paralelo") or 6)
        n_nec = max(1, math.ceil(I_proj / I_ef)) if I_ef else 0
        n_res = reserva_auto(n_nec) if int(getattr(ped, "modulos_reserva", -1)) < 0 else int(ped.modulos_reserva)
        n = n_nec + (n_res if n_nec else 0)        # v1.45.0: N+1 – todos operam dividindo a corrente; se um falhar, os outros cobrem
        if int(getattr(ped, "n_modulos_total", 0) or 0) > 0:     # v1.49.0: o engenheiro manda no total
            n = int(ped.n_modulos_total)
        n_desl = max(0, min(int(getattr(ped, "modulos_desligados", 0) or 0), n - 1))
        # v1.40.0: se o módulo não tem a montagem pedida, usa a próxima que o fabricante oferece (rack → armário → parede)
        mts = m.get("montagens") or {}
        mont_usada = next((k for k in (ped.montagem, "rack", "armario", "parede") if mts.get(k)), ped.montagem)
        mont = mts.get(mont_usada) or {}
        n_sis = math.ceil(n / nmax) if nmax else 1   # acima do máx. em paralelo: sistemas independentes, cada um com seus TCs
        dmm = mont.get("dim_mm")                       # v1.39.0: em rack, prefere módulo que cabe na profundidade pedida
        prof_extra = 150 if mont_usada == "rack" else 0
        cabe_painel = mont_usada == "parede" or not dmm or float(dmm[1]) + prof_extra <= float(ped.painel_prof_max_mm or 9999)
        pc = m.get("preco") or {}
        n_fix = int(getattr(ped, "n_modulos_total", 0) or 0)
        cabe_ = n > 0 and (not n_fix or n >= n_nec)      # v1.49.2: total do engenheiro só vale para módulos que atendem a necessidade
        opcoes.append(dict(modulo=m, montagem=mont_usada, n=n, n_necessario=n_nec, n_reserva=n - n_nec, cabe=cabe_, cabe_painel=cabe_painel, nmax=nmax,
                           n_ligados=n - n_desl, n_desligados=n_desl,
                           custo=dict(valor=n * float(pc["valor"]), moeda=pc.get("moeda"), data=pc.get("data"), fonte=pc.get("fonte"))
                           if pc.get("valor") else None, n_sistemas=n_sis, derating=der, notas_derating=notas,
                           I_total=n * I_ef, kvar_total=n * AC.kvar_de(m, ped.tensao_v) * der,
                           sobra_pct=(n * I_ef / I_proj - 1) * 100 if I_proj else 0.0,
                           perdas_kw=n * float(m.get("perdas_pct") or cat_fab.get("perdas_pct") or 3.0) / 100 * RAIZ3 * ped.tensao_v * float(m["corrente_a"]) / 1000,
                           dim=mont.get("dim_mm"), peso_kg=mont.get("peso_kg")))
    # v1.51.0 (REQ-ATV-028): tecnologia pedida (auto = padrão do fabricante, SiC) vem antes; a outra fica como 2ª opção
    tec = tecnologia_alvo(ped, cat_fab)
    for o in opcoes:
        o["tecnologia"] = tecnologia_de(o["modulo"])
    # critério: tecnologia → menos sistemas → menos módulos (menos disjuntores, painel menor, menor custo) → menor corrente instalada
    opcoes.sort(key=lambda o: (not o["cabe"], not o["cabe_painel"], bool(tec) and o["tecnologia"].lower() != tec.lower(),
                               o["n_sistemas"], o["n"], o["I_total"]))
    return opcoes


def conferencias(ped, cg, rd, nec, esc):
    out = []

    def c(item, valor, limite, ok, ref, nivel=None):
        out.append(dict(item=item, valor=valor, limite=limite, resultado=nivel or ("OK" if ok else "REPROVADO"), ref=ref))

    V = ped.tensao_v
    if esc:
        c("Corrente instalada (módulos × derating)", f"{esc['I_total']:.0f} A ({esc['n']} × {esc['modulo']['modelo']})",
          f"≥ {nec['I_proj']:.0f} A (necessário {nec['I_req']:.0f} A × margem {ped.margem:g})", esc["I_total"] >= nec["I_proj"] - 1e-6,
          "Dimensionamento")
        try:                                         # v1.51.0 (REQ-ATV-028): tecnologia pedida × usada
            from . import ativo_catalogo as _AC
            _ta = tecnologia_alvo(ped, (_AC.carregar().get(ped.fabricante) or {}))
        except Exception:
            _ta = ""
        _tu = tecnologia_de(esc["modulo"])
        if _ta and _tu.lower() != _ta.lower():
            c("Tecnologia do módulo", _tu, f"{_ta} (pedida/padrão)", False, f"{ped.fabricante} não tem módulo {_ta} para esta tensão/ligação – usado {_tu}", "ATENÇÃO")
        else:
            c("Tecnologia do módulo", _tu, _ta or "sem preferência", True, "Catálogo do fabricante (SiC = padrão da plataforma, IGBT = 2ª opção)")
        if esc["n_sistemas"] > 1:
            c("Módulos em paralelo", f"{esc['n']}" + (f" ({esc['n_necessario']} necessários + {esc['n_reserva']} redundante, N+1 ativo)" if esc.get("n_reserva") else ""),
              f"≤ {esc['nmax']} por sistema (catálogo)", True, "Catálogo do fabricante – confirmar se todos cabem num laço de TC só; "
              f"senão, {esc['n_sistemas']} sistemas (um por gabinete) com o coeficiente de compensação ajustado", "ATENÇÃO")
        else:
            c("Módulos em paralelo", f"{esc['n']}", f"≤ {esc['nmax']} (fabricante)", True, (esc.get("modulo") or {}).get("fonte_paralelo") or "Catálogo do fabricante")
        ac = str(getattr(ped, "acionamento_cargas", "desconhecido") or "desconhecido")
        _de = str(getattr(ped, "drv_entrada", "auto") or "auto")       # v1.49.7: a tecnologia do inversor de campo define
        if ac == "desconhecido" and _de != "auto":
            ac = {"sem": "6p", "reator_ca": "6p_indutor", "indutor_cc": "6p_indutor", "ca_cc": "6p_indutor", "afe": "afe"}.get(_de, ac)
        if ped.tipo == "ahf":                        # v1.49.2: o tipo de acionamento muda o dimensionamento por um fator de até 8
            if ac == "desconhecido":
                c("Acionamento das cargas não lineares", "não confirmado", "placa / código do inversor", False,
                  "Ponto de espera: 6 pulsos sem indutor ≈ 90–120 % THDi; com indutor CC/reator 35–45 %; retificador ativo ≤ 5 % "
                  "(ABB, Danfoss, Carrier). Dimensionado pelo pior caso plausível; confirmar na medição", "ATENÇÃO")
            elif ac == "afe":
                c("Acionamento das cargas não lineares", "retificador ativo / baixa harmônica", "THDi ≤ 5 % (fabricante)", False,
                  "Filtro ativo provavelmente superdimensionado – rever com medição", "ATENÇÃO")
        if esc.get("n_desligados"):                  # v1.49.0
            c("Módulos ligados / desligados (reserva fria)", f"{esc['n_ligados']} / {esc['n_desligados']}", "escolha do engenheiro", True,
              "Os desligados entram só se um ligado falhar")
    else:
        c("Módulo disponível", "nenhum", "módulo do fabricante para esta tensão/ligação", False, "Catálogo do fabricante")
    # v1.54.0 (banca H2): classe da IEEE 519 aplicada, rede, PCC e cargas do PCC
    cls = nec.get("classe") or classe_ieee519(nec["isc_il"])
    _base_isc = ("rede a montante INFINITA (Scc não informada – lado OTIMISTA para a IEEE 519: Isc/IL maior)" if rd.get("rede_infinita")
                 else f"Scc da rede {ped.scc_rede_mva:g} MVA + trafo")
    _z = f"Z do trafo {ped.trafo_z_pct:g} % " + ("(PREMISSA, sem placa – tolerância ±10 %)" if rd.get("z_premissa") else "(placa)")
    if not ped.thdi_alvo_pct:
        _lo, _hi, _sn, _um = faixa_isc_il(ped, rd, nec["isc_il"])           # v1.55.0: robustez da classe às incertezas
        _t_lo, _t_hi = classe_ieee519(_lo, 0)["tdd"], classe_ieee519(_hi, 0)["tdd"]
        _robusta = cls["tdd"] <= min(_t_lo, _t_hi) + 1e-9
        _zmin = z_min_iec60076_5(ped.trafo_un_kva)
        _rob_txt = (f"Z de placa e Scc da rede informada: sem faixa de incerteza na Isc/IL (classe {_t_lo:g} %). "
                    if (_hi - _lo) < 0.05 else
                    f"Conclusão robusta: Isc/IL entre {_lo:.1f} e {_hi:.1f} dentro das incertezas ("
                    + ("Z ±10 % – IEC 60076-1; " if rd.get("z_premissa") else "")
                    + (f"rede de barramento infinito até {_sn:g} MVA – Scc da IEC 60076-5 tab. 2 para Um {_um:g} kV, §3.2.2.4; " if (rd.get("rede_infinita") and _sn) else "")
                    + f"classes {_t_lo:g} % e {_t_hi:g} %) – o projeto atende TDD ≤ {cls['tdd']:g} %, a mais severa delas. "
                    ) if _robusta else ""
        _zref = (f" Z {ped.trafo_z_pct:g} % = mínimo reconhecido da IEC 60076-5 tab. 1 para {ped.trafo_un_kva:g} kVA."
                 if (rd.get("z_premissa") and _zmin and abs(_zmin - ped.trafo_z_pct) < 1e-6) else "")
        c("Classe da IEEE 519 (Isc/IL)", f"Isc/IL = {nec['isc_il']:.1f} ({_base_isc}; {_z}; IL = {cg['I1']:.0f} A)",
          f"TDD ≤ {cls['tdd']:g} %" + (f" – classe mais severa (sem a banda: {cls['tdd_sem_banda']:g} %)" if cls["severa"] else ""),
          True, (cls["motivo"] + ". " if cls["severa"] else "") + _rob_txt + "IEEE 519-2022 tab. 2 (Isc = curto máximo no PCC, IL = demanda máxima)." + _zref,
          "OK" if _robusta else ("ATENÇÃO" if (cls["severa"] or rd.get("rede_infinita") or rd.get("z_premissa")) else "INFO"))
    _pcc = str(getattr(ped, "pcc", "") or "") or (f"barra de BT do ponto de ligação (secundário do trafo {ped.trafo_txt})")
    c("Ponto de avaliação da IEEE 519 (PCC)", _pcc, "PCC declarado", True,
      "Se o PCC com a concessionária estiver na média tensão, a avaliação na BT é interna (exigência do cliente) – IEEE 519-2022 (PCC)", "INFO")
    _fora = cargas_fora_il(ped)
    if _fora:
        c("Cargas do PCC fora de IL", "; ".join(_fora), "IL = demanda máxima de TODAS as cargas no PCC", False,
          "IEEE 519-2022 (IL). Informar a carga desses alimentadores (kW, tipo – linear ou com inversor) ou a fonte de que é zero; "
          "carga a mais muda Isc/IL e o espectro – a plataforma não estima o valor", "ATENÇÃO")
    if ped.tipo == "ahf" or ped.parte == "svg_misto":
        pv = nec.get("previsto") or {}
        _rt = {"garantido": "garantido pelo fabricante", "tipico": "típico do fabricante, NÃO garantido", "premissa": "PREMISSA de literatura"}
        if pv:
            ok_t = nec["tdd_depois"] <= nec["alvo_thd"] + 0.05
            nv_t = ("OK" if pv["residual_tipo"] == "garantido" else "ATENÇÃO") if ok_t else ("REPROVADO" if pv["residual_tipo"] == "garantido" else "ATENÇÃO")
            c("TDD na barra (depois) – desempenho previsto com o instalado" + (" – pelo AHF da composição" if ped.parte == "svg_misto" else ""),
              f"{nec['tdd_depois']:.1f} % (antes {nec['tdd_antes']:.1f} %; {pv['n_ligados']} módulos ligados, residual {pv['residual_pct']:g} % "
              f"{_rt[pv['residual_tipo']]}" + (f"; SATURADO a {pv['fator_saturacao'] * 100:.0f} %" if pv["saturado"] else "") + ")",
              f"≤ {nec['alvo_thd']:g} % (Isc/IL = {nec['isc_il']:.1f})", ok_t,
              ("IEEE 519-2022 tab. 2" if not ped.thdi_alvo_pct else "Alvo do cliente") + f". Residual: {pv['residual_fonte']}"
              + ("" if pv["residual_tipo"] == "garantido" else " – exigir do fabricante o THDi residual GARANTIDO à carga nominal"), nv_t)
        c("Corrente mínima para a meta (critério de dimensionamento)",
          f"{nec['I_req']:.0f} A → TDD = {nec['tdd_meta']:.1f} % (= a meta, por construção – não é previsão)",
          f"× margem {ped.margem:g} = {nec['I_proj']:.0f} A", True,
          "O resíduo é reduzido até o limite: o número só fixa a corrente mínima; o desempenho é o da linha acima", "INFO")
        c("TDD antes do filtro – dois valores",
          f"{nec['tdd_antes']:.1f} % (espectro de barra firme)",
          "a previsão sem filtro com a impedância do trafo é menor (estudo ATP)", True,
          "Barra firme = base do dimensionamento: com o filtro ligado a barra fica limpa e os inversores puxam este espectro; o 'antes' "
          "com o trafo (estudo ATP) é o esperado na medição sem filtro", "INFO")
        IL = max(cg["I1"], 1e-6)
        piores = [(h, r / IL * 100, nec["faixas"][_faixa(h)] * (0.25 if h % 2 == 0 else 1)) for h, r in nec["harm_res"].items()]
        ruim = [p for p in piores if p[1] > p[2] + 0.05]
        _prem = bool(pv) and pv.get("residual_tipo") != "garantido"
        c("Harmônicas individuais (depois, previsto)", "todas dentro" if not ruim else ", ".join(f"h{h} {v:.1f} % > {l:g} %" for h, v, l in ruim),
          "limites por ordem pela Isc/IL; pares a 25 % do limite ímpar (IEEE 519-2014 – conservador; a 2022 é menos restritiva)", not ruim,
          "IEEE 519-2022 tab. 2" + (" – residual com a forma do espectro da carga (PREMISSA conservadora para as ordens baixas: "
                                    "o AHF compensa melhor as ordens baixas); pedir ao fabricante o residual garantido por ordem" if _prem else ""),
          None if not ruim or not _prem else "ATENÇÃO")
        if pv:
            I_mod = float((esc or {}).get("modulo", {}).get("corrente_a") or 0)
            pk_cat = float((esc or {}).get("modulo", {}).get("corrente_pico_a") or 0)
            lim_pk = pk_cat or math.sqrt(2) * I_mod
            c("Pico da corrente de compensação por módulo",
              f"{pv['pico_por_modulo_a']:.0f} A (fator de crista {pv['fator_crista']:.2f}; {pv['pico_a']:.0f} A ÷ {pv['n_ligados']} módulos)",
              (f"≤ {pk_cat:.0f} A (fabricante)" if pk_cat else f"capacidade de pico não declarada; senoide nominal √2 × {I_mod:g} = {lim_pk:.0f} A"),
              pv["pico_por_modulo_a"] <= lim_pk,
              "Fases da ponte de 6 pulsos ideal (PREMISSA); pedir ao fabricante a corrente de pico / fator de crista admissível e o di/dt do módulo",
              None if pk_cat else "ATENÇÃO")
    tv_a = thdv(cg["harm"], rd["X_ohm"], ped.freq_hz, V)
    tv_d = thdv(nec["harm_res"], rd["X_ohm"], ped.freq_hz, V)
    _vi = {h: a * rd["X_ohm"] * h / (V / RAIZ3) * 100 for h, a in nec["harm_res"].items()}
    _vi_a = {h: a * rd["X_ohm"] * h / (V / RAIZ3) * 100 for h, a in cg["harm"].items()}
    _hv = max(_vi, key=_vi.get) if _vi else None
    _hva = max(_vi_a, key=_vi_a.get) if _vi_a else None
    c("THDv na barra (cálculo espectral, só pela carga – SEM fundo de tensão da rede, PREMISSA; o estudo ATP no domínio do tempo dá o valor com amortecimento)",
      f"{tv_d:.1f} % (antes {tv_a:.1f} %); maior individual " + (f"h{_hv} {_vi[_hv]:.1f} %" if _hv else "–")
      + (f" (antes h{_hva} {_vi_a[_hva]:.1f} %)" if _hva else ""),
      "THD ≤ 8 % e individual ≤ 5 % (IEEE 519, ≤ 1 kV); DTT95 % ≤ 10 % (PRODIST M8)",
      tv_d <= 8.0 and (not _hv or _vi[_hv] <= 5.0), "IEEE 519-2022 tab. 1 / PRODIST Módulo 8 – com fundo de rede o THDv real é maior e, "
      "com o TC no lado da rede, o AHF absorve parte dele (corrente a mais)")
    if ped.parte == "ahf_misto":
        c("Reativo e desequilíbrio", "compensados pelo SVG da composição", "AHF dedicado às harmônicas", True,
          "Composição AHF + SVG – TC no lado da carga para os dois (manual SVG CoePower pág 137-138)", "INFO")
    if ped.corrigir_fp:
        P = cg["P_kw"]
        Q_res = cg["Q_kvar"] - nec["Q_comp"] - sum(float(b.get("kvar", 0)) for b in ped.bancos_existentes or [])
        fp_d = P / math.hypot(P, Q_res) if P else 1.0
        c("Fator de potência (depois)", f"{fp_d:.3f} (antes {cg['fp_desl']:.3f})", f"≥ {ped.fp_alvo:g}", fp_d >= ped.fp_alvo - 0.002,
          "Alvo do cliente / REN ANEEL 1000 (≥ 0,92)")
    for b in ped.bancos_existentes or []:
        sem = not b.get("reator")
        c(f"Banco de capacitores existente {b.get('kvar', 0):g} kvar", "SEM reator" if sem else f"com reator (FD {b.get('fd_pct', '?')} %)",
          "na mesma barra do AHF/SVG só banco dessintonizado (com reator)", not sem,
          "Manual do fabricante / boa prática: capacitor sem reator absorve o ripple de chaveamento e cria ressonância",
          None if sem is False else "REPROVADO")
    # TC: no lado da fonte (malha fechada), corrente total da barra
    I_tc = max(rd["I_trafo"], cg["I1"] * 1.1)
    prim = next((x for x in (100, 150, 200, 250, 300, 400, 500, 600, 800, 1000, 1200, 1500, 1600, 2000, 2500, 3000, 4000, 5000, 6000)
                 if x >= I_tc), math.ceil(I_tc / 1000) * 1000)
    from .painel_ativo import _tc
    tc = _tc(ped, dict(rede=rd, carga=cg, escolha=esc))
    c("TC do AHF/SVG", f"{tc['relacao']} classe {tc['classe']} – {tc['posicao_txt']}" + (" + TC AUXILIAR" if tc["auxiliar"] else ""),
      f"primário ≥ 1,2 × corrente do trafo/barra ({I_tc:.0f} A)", True, tc["ref"], "ATENÇÃO" if tc["auxiliar"] else "INFO")
    if ped.fios == "3P4W" and ped.i_neutro_a and esc:
        cap_n = 3 * esc["I_total"]
        c("Corrente de neutro", f"{ped.i_neutro_a:.0f} A", f"≤ {cap_n:.0f} A (3 × fase)", ped.i_neutro_a <= cap_n, "Catálogo (3P4W)")
    return out


def dimensionar(ped: PedidoAtivo, catalogo=None):
    catalogo = catalogo if catalogo is not None else AC.carregar()
    cat_fab = catalogo.get(ped.fabricante) or {}
    if getattr(ped, "instalacao", None):           # v1.56.0: comprimentos do alimentador e do TC medidos na planta do local
        try:
            from . import instalacao_local as IL
            IL.aplicar_distancias(ped)
        except Exception:                            # noqa: BLE001 – sem planta legível fica o valor informado
            pass
    cg = carga(ped)
    rd = rede(ped)
    nec = necessidade(ped, cg, rd)
    opcoes = escolher_modulos(ped, cat_fab, nec["I_proj"]) if cat_fab else []
    esc = next((o for o in opcoes if o["cabe"]), None)
    if esc is None and opcoes and int(getattr(ped, "n_modulos_total", 0) or 0):   # v1.49.2: nenhum atende com o total escolhido –
        esc = max(opcoes, key=lambda o: o["I_total"])                              # mostra o maior e a conferência reprova
    if esc:                                        # v1.54.0 (banca H1): "depois" = desempenho previsto com o instalado
        pv = desempenho_previsto(ped, cg, rd, nec, esc, cat_fab)
        if pv:
            nec["previsto"] = {k: v for k, v in pv.items() if k not in ("comp", "harm_res")}
            nec.update(harm_res=pv["harm_res"], comp=pv["comp"], tdd_depois=pv["tdd"])
    conf = conferencias(ped, cg, rd, nec, esc)
    from . import ativo_medicao as AM          # v1.44.0: conferência da medição e base da carga
    med = AM.conferir(ped) if (ped.p_kw and (ped.harm_a or ped.med_i_fases_a or ped.med_fp_real)) else None
    if med and ped.modo_carga == "medicao":
        for x in med["achados"]:
            conf.append(dict(x, item=x["item"] + (" – INCONSISTENTE" if x["resultado"] == "INCONSISTENTE" else ""),
                             resultado="ATENÇÃO" if x["resultado"] == "INCONSISTENTE" else x["resultado"]))
    if ped.origem_dados.get("base_carga") or med:
        conf.append(dict(item="Base da carga", valor=ped.origem_dados.get("base_carga") or ("medição" if ped.modo_carga == "medicao"
                                                                                             else "dados de placa"),
                         limite=("recomendado: " + AM.CAMINHOS[med["recomendado"]] + " – " + med["motivo"]) if med else "",
                         resultado="ATENÇÃO" if med and ped.modo_carga == "medicao" and med["recomendado"] != "medicao" else "INFO",
                         ref="Conferência da medição (P, V, I, FP, THDi, medidor do painel, cobertura e placa)"))
    if esc:
        pe = esc["perdas_kw"] * 1000
        esc["vazao_m3h"] = 3.1 * pe / 10          # ar do painel: ΔT 10 K (mesmo critério do banco)
        esc["disjuntor_a"] = esc["modulo"].get("disjuntor_a") or _disjuntor(float(esc["modulo"]["corrente_a"]) * 1.25)
        esc["disjuntor_fonte"] = "catálogo do fabricante" if esc["modulo"].get("disjuntor_a") else "1,25 × In (sem dado no catálogo)"
        if esc["modulo"].get("conferir"):
            conf.append(dict(item=f"Dados do módulo {esc['modulo']['modelo']}", valor=esc["modulo"].get("obs", "marcado 'conferir'"),
                             limite="confirmar com o fabricante", resultado="ATENÇÃO", ref=esc["modulo"].get("fonte", "catálogo")))
    res = dict(pedido=ped.to_dict(), carga=cg, rede=rd, necessidade=nec, opcoes=opcoes[:6], escolha=esc, conferencias=conf, medicao=med,
                catalogo=dict(fabricante=ped.fabricante, revisao=cat_fab.get("revisao"), origem=cat_fab.get("_origem"),
                              arquivo=cat_fab.get("_arquivo"), erros=cat_fab.get("_erros", []),
                              faixa_temperatura_c=cat_fab.get("faixa_temperatura_c"), tc=cat_fab.get("tc"), notas=cat_fab.get("notas") or [],
                              derating_temperatura=cat_fab.get("derating_temperatura"), derating_altitude=cat_fab.get("derating_altitude"),
                              freq_chaveamento_khz=cat_fab.get("freq_chaveamento_khz"), tempo_resposta_ms=cat_fab.get("tempo_resposta_ms"),
                              grau_poluicao=cat_fab.get("grau_poluicao"), manutencao=cat_fab.get("manutencao"),
                              **{k: cat_fab.get(k) for k in ("umidade_max_pct", "derating_automatico", "supressao_ressonancia",
                                                             "pcb_protegida", "thdv_max_rede_pct", "compensa_thdu_sem_tc",
                                                             "armazenamento", "notch_prof_max_pct", "notch_area_vus_por_v")}),
                passivo=equivalente_passivo(ped, cg, nec))
    # v1.41.0: temperatura/sala, poeira, grau de carga, chaveamento e notches → conferências + requisitos de operação
    from . import ativo_operacao as OP
    res["operacao"] = OP.operacao(ped, res)
    conf.extend(res["operacao"]["conferencias"])
    res["prioridade"] = prioridade_info(ped, res)       # v1.42.0
    if res["prioridade"] and res["prioridade"]["tabela"]:     # só faz sentido com 2+ funções no mesmo módulo
        pr = res["prioridade"]
        conf.append(dict(item="Prioridade de limitação do módulo", valor=PRIORIDADES[pr["escolhida"]],
                         limite="quando a corrente pedida passa da capacidade instalada",
                         resultado="INFO", ref=pr["ajuste"]))
    return res


# ---------------------------------------------------------------- v1.42.0: prioridade e composição
PRIORIDADES = {"harmonicas": "harmônicas primeiro", "reativo": "reativo primeiro", "desequilibrio": "desequilíbrio primeiro",
               "nenhuma": "sem prioridade (reduz tudo na mesma proporção)"}
_ORDEM = {"harmonicas": ["H", "Q", "B"], "reativo": ["Q", "H", "B"], "desequilibrio": ["B", "H", "Q"]}
NOME_F = {"H": "harmônicas", "Q": "reativo", "B": "desequilíbrio"}


def prioridade_recomendada(ped):
    """Harmônicas primeiro quando o equipamento compensa harmônicas: a harmônica não compensada aquece trafo e cabos e desarma
    equipamentos NA HORA, enquanto o FP é faturado pela média horária (REN ANEEL 1000) – falta momentânea de reativo custa pouco.
    É também o padrão da Sinexcel (H+Q+B). Sem harmônicas: reativo primeiro."""
    if ped.tipo == "ahf" and ped.parte != "svg_misto":
        return "harmonicas"
    return "reativo" if ped.corrigir_fp else "desequilibrio"


def simular_prioridade(C, pede, prioridade):
    """Corrente entregue a cada função com capacidade C (A RMS) – a soma é quadrática (frequências/sequências diferentes)."""
    tot = math.sqrt(sum(v * v for v in pede.values()))
    if prioridade == "nenhuma" or tot <= C:
        k = min(1.0, C / tot) if tot else 1.0
        return {f: v * k for f, v in pede.items()}
    out, usado2 = {}, 0.0
    for f in _ORDEM[prioridade]:
        if f in pede:
            out[f] = min(pede[f], math.sqrt(max(0.0, C * C - usado2)))
            usado2 += out[f] ** 2
    return out


def prioridade_info(ped, res):
    """Tabela do que cada função recebe quando a carga cresce além do previsto, para cada ajuste de prioridade."""
    esc, nec = res.get("escolha"), res["necessidade"]
    if not esc:
        return None
    pede = {f: v for f, v in (("H", nec["I_harm"]), ("Q", nec["I_q"]), ("B", nec["I_d"])) if v > 0.5}
    rec = prioridade_recomendada(ped)
    esc_p = rec if ped.prioridade in ("", "auto", None) else ped.prioridade
    linhas = []
    if len(pede) >= 2:
        C = esc["I_total"]
        for nome_c, k in (("carga +50 % (pico)", 1.5), ("carga +100 % (partida, forno)", 2.0)):   # até a margem tudo é 100 %
            for pr in ("harmonicas", "reativo", "desequilibrio", "nenhuma"):
                if pr in _ORDEM and _ORDEM[pr][0] not in pede:
                    continue
                d = simular_prioridade(C, {f: v * k for f, v in pede.items()}, pr)
                linhas.append(dict(cenario=nome_c, prioridade=PRIORIDADES[pr], escolhida=pr == esc_p,
                                   **{NOME_F[f]: round(d[f] / (pede[f] * k) * 100) for f in pede}))
    fab = (ped.fabricante or "").upper()
    ajuste = {"COEPOWER": "CoePower: parâmetro 'Limiting priority setting' (0 nenhuma, 1 reativo, 2 harmônicas, 3 desequilíbrio) – "
                          "manual AHF pág 66-67 e 78",
              "SINEXCEL": "Sinexcel: 'Operation mode' (H+Q+B = harmônicas, depois reativo, depois desequilíbrio; Q+H = reativo "
                          "primeiro) – manual P5 pág 30"}.get(fab, "Ajuste de prioridade no comissionamento – conforme manual do fabricante")
    return dict(recomendada=rec, escolhida=esc_p, funcoes=[NOME_F[f] for f in pede], tabela=linhas, ajuste=ajuste,
                motivo=("Harmônicas primeiro: a harmônica não compensada aquece trafo e cabos e desarma equipamentos na hora; o FP é "
                        "faturado pela média horária (REN ANEEL 1000), então falta momentânea de reativo custa pouco. Padrão da "
                        "Sinexcel (H+Q+B).") if rec == "harmonicas" else
                       "Reativo primeiro: é a função principal do SVG; o desequilíbrio usa a capacidade que sobrar.")


def sub_pedidos(ped):
    """Composição AHF + SVG: o AHF só compensa harmônicas; o SVG faz o reativo e o desequilíbrio."""
    import copy
    ph = copy.deepcopy(ped)
    ph.tipo, ph.corrigir_fp, ph.compensar_deseq, ph.parte, ph.composicao = "ahf", False, False, "ahf_misto", "ahf"
    pq = copy.deepcopy(ped)
    pq.tipo, pq.parte, pq.composicao = "svg", "svg_misto", "ahf"
    return ph, pq


def _custo_op(partes, rel_svg):
    """Custo real se todos os módulos têm preço na mesma moeda; senão, índice relativo (A instalados × peso do SVG)."""
    reais = [r["escolha"].get("custo") for _, r in partes]
    if all(reais) and len({c.get("moeda") for c in reais}) == 1:
        return dict(valor=sum(c["valor"] for c in reais), moeda=reais[0].get("moeda"), relativo=False)
    idx = 0.0
    for _, r in partes:
        e = r["escolha"]
        svg = e["modulo"].get("familia") == "SVG"
        idx += e["n"] * float(e["modulo"]["corrente_a"]) * (rel_svg if svg else 1.0)
    return dict(valor=round(idx), moeda="índice (A de AHF equivalente)", relativo=True)


def composicoes(ped, catalogo=None):
    """Compara 'tudo no mesmo módulo' com 'AHF para harmônicas + SVG para reativo/desequilíbrio' e escolhe (auto) ou usa a do engenheiro.
    Critério automático: sem reprovação → menor custo (real ou índice) → em empate (≤ 3 %) tudo no mesmo módulo (um tipo de
    peça de reserva, a capacidade se divide sozinha entre as funções). AHF + SVG só ganha se economizar ≥ 10 % (cobre o
    painel maior, os TCs/IHM do segundo tipo e a peça de reserva a mais)."""
    from . import painel_ativo as PA
    catalogo = catalogo if catalogo is not None else AC.carregar()
    ops = []

    def op(chave, partes, disponivel=True, motivo=""):
        ok = disponivel and all(r["escolha"] for _, r in partes)
        pns = [PA.projetar(p, r) if r["escolha"] else None for p, r in partes] if ok else []
        rep = [c["item"] for p, r in partes for c in r["conferencias"] if c["resultado"] == "REPROVADO"] + \
              [c["item"] for pn in pns if pn for c in pn["verificacoes"] if c["resultado"] == "REPROVADO"]
        ops.append(dict(chave=chave, partes=partes, disponivel=ok, motivo=motivo,
                        nome={"ahf": "Tudo no mesmo módulo AHF", "svg": "Tudo no mesmo módulo SVG",
                              "ahf_svg": "AHF (harmônicas) + SVG (reativo/desequilíbrio)"}[chave],
                        solucao=" + ".join(f"{r['escolha']['n']} × {r['escolha']['modulo']['modelo']}" for _, r in partes if r["escolha"])
                        or "–",
                        n=sum(r["escolha"]["n"] for _, r in partes if r["escolha"]),
                        I_total=round(sum(r["escolha"]["I_total"] for _, r in partes if r["escolha"])),
                        perdas_kw=round(sum(r["escolha"]["perdas_kw"] for _, r in partes if r["escolha"]), 1),
                        largura_mm=sum(pn["dim_mm"]["largura"] for pn in pns if pn) if pns else None,
                        custo=_custo_op(partes, ped.custo_svg_rel) if ok else None, reprovados=rep,
                        status=("REPROVADO" if rep else "OK") if ok else "INDISPONÍVEL"))

    r1 = dimensionar(ped, catalogo)
    op("ahf" if ped.tipo == "ahf" else "svg", [(ped, r1)])
    if ped.tipo == "ahf" and (ped.corrigir_fp or ped.compensar_deseq):
        ph, pq = sub_pedidos(ped)
        rh, rq = dimensionar(ph, catalogo), dimensionar(pq, catalogo)
        tem_svg = bool(rq["escolha"]) and not rq["escolha"]["modulo"].get("_via")
        op("ahf_svg", [(ph, rh), (pq, rq)], tem_svg, "" if tem_svg else f"{ped.fabricante} sem módulo SVG para esta tensão/ligação")
    validas = [o for o in ops if o["status"] == "OK"] or [o for o in ops if o["disponivel"]] or ops
    um = next((o for o in validas if o["chave"] in ("ahf", "svg")), None)
    mix = next((o for o in validas if o["chave"] == "ahf_svg"), None)
    if um and mix and um["custo"] and mix["custo"]:
        auto = mix if mix["custo"]["valor"] <= 0.90 * um["custo"]["valor"] else um
    else:
        auto = um or mix or validas[0]
    pedida = next((o for o in ops if o["chave"] == ped.composicao and o["disponivel"]), None)
    esc = pedida if ped.composicao not in ("", "auto") and pedida else auto
    for o in ops:
        o["escolhida"], o["automatica"] = o is esc, o is auto
    criterio = ("custo pelos preços do catálogo" if (auto["custo"] or {}).get("relativo") is False else
                f"índice de custo dos módulos (SVG = {ped.custo_svg_rel:g} × AHF por ampère – sem preço no catálogo)") + \
        "; AHF + SVG só se economizar ≥ 10 % (painel maior, 2º tipo de peça de reserva)"
    resumo = dict(escolhida=esc["chave"], automatica=auto["chave"], criterio=criterio,
                  opcoes=[{k: o[k] for k in ("chave", "nome", "solucao", "n", "I_total", "perdas_kw", "largura_mm", "custo",
                                               "status", "motivo", "escolhida", "automatica")} for o in ops])
    for p, r in esc["partes"]:
        r["composicao"] = resumo
    return dict(opcoes=ops, escolhida=esc, automatica=auto, resumo=resumo)


def comparar(ped: PedidoAtivo, catalogo=None):
    """v1.40.0: mesmo pedido em TODOS os fabricantes do catálogo – escolha, painel, perdas, peso, custo (se houver preço) e
    status das conferências. Ordem: sem reprovação → menor custo conhecido → menor painel → menos módulos."""
    import copy
    from . import painel_ativo as PA
    catalogo = catalogo if catalogo is not None else AC.carregar()
    linhas = []
    for fab, cf in catalogo.items():
        if cf.get("_erros") and not cf.get("modulos"):
            continue
        p = copy.copy(ped)
        p.fabricante = fab
        r = dimensionar(p, catalogo)
        e = r["escolha"]
        pn = PA.projetar(p, r) if e else None
        todas = r["conferencias"] + (pn["verificacoes"] if pn else [])
        rep = [c["item"] for c in todas if c["resultado"] == "REPROVADO"]
        at = [c["item"] for c in todas if c["resultado"] == "ATENÇÃO"]
        linhas.append(dict(
            fabricante=fab, revisao=cf.get("revisao"), origem=cf.get("_origem"),
            solucao=f"{e['n']} × {e['modulo']['modelo']}" if e else "sem módulo para esta tensão/ligação",
            montagem=(e or {}).get("montagem"), I_total=round(e["I_total"]) if e else 0, kvar=round(e["kvar_total"]) if e else 0,
            sistemas=(e or {}).get("n_sistemas", 0), sobra_pct=round(e["sobra_pct"]) if e else None,
            painel=(f"{pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f}" if pn else "–"),
            largura_mm=pn["dim_mm"]["largura"] if pn else 1e9, perdas_kw=round(e["perdas_kw"], 1) if e else None,
            peso_kg=pn["peso_kg"] if pn else None, peso_estimado=pn["peso_estimado"] if pn else None,
            custo=(e or {}).get("custo"), reprovados=rep, atencao=at,
            status="REPROVADO" if rep or not e else ("ATENÇÃO" if at else "OK")))
    # custo só entra na ordem se estiver na MESMA moeda (sem câmbio na plataforma)
    moedas = {(l["custo"] or {}).get("moeda") for l in linhas if l["custo"]}
    usa_custo = len(moedas) == 1
    for l in linhas:
        l["padrao"] = l["fabricante"] == FABRICANTE_PADRAO
        l["principal"] = l["fabricante"] in FABRICANTES_PRINCIPAIS
    # o fabricante padrão fica sempre na 1ª linha (se atender); os demais pela ordem técnica
    linhas.sort(key=lambda l: (l["status"] == "REPROVADO", not l["padrao"], not l["principal"],
                               (usa_custo and not l["custo"]), (l["custo"] or {}).get("valor", 0) if usa_custo else 0,
                               l["largura_mm"], l["I_total"] or 1e9))
    return linhas


def _disjuntor(i):
    return next((x for x in (32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 320, 400, 500, 630, 800, 1000, 1250, 1600) if x >= i), 1600)


def equivalente_passivo(ped, cg, nec):
    """Ordem de grandeza da alternativa passiva, para a proposta comparar (projeto completo: tipo Banco/Sintonizado)."""
    Q = nec["Q_comp"] if nec["Q_comp"] else 0.0
    txt = []
    if Q:
        txt.append(f"Banco dessintonizado ≈ {math.ceil(Q / 25) * 25:g} kvar efetivos (FD 7 % ou 8,16 %) corrige o FP, mas NÃO reduz "
                   f"as harmônicas da carga – use o tipo 'Banco de capacitores dessintonizado' para o projeto completo.")
    if ped.tipo == "ahf" and nec["I_harm"]:
        h5 = cg["harm"].get(5, 0)
        if h5:
            txt.append(f"Filtro sintonizado na 5ª absorveria parte de {h5:.0f} A de 5ª; o resultado depende da impedância da rede "
                       f"(risco de ressonância) – o AHF não depende.")
    return txt


def codigo(ped, res):
    esc = res.get("escolha")
    tam = f"{esc['I_total']:.0f}A" if esc and ped.tipo == "ahf" else (f"{esc['kvar_total']:.0f}kvar" if esc else "sem-modulo")
    return f"{ped.tipo.upper()}-{tam}-{ped.tensao_v:g}V"
