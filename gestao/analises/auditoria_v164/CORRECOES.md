# Auditoria v1.64.0 – andamento das correções

Regra (REQ-SIM-042 e 043): cada achado é reproduzido antes de ser aceito; a correção é feita na fonte, vale para todos os casos e
tipos de filtro, tem antes e depois, e passa por revisão independente no fim. Achado sem prova fica como "não confirmado".

## Feito em 29/12/2026

| Achado | O que foi feito | Prova |
|---|---|---|
| T2, T3, T6 – trava só olhava a distorção total, não via ordem ausente, usava a média das fases | `fsen/motores.py comparar`: por ordem e por fase, união das ordens, fundamental conferida, todos os pares de cada grupo, medição contra todos os motores, módulo e ângulo | `validacao/motores/teste_trava.py`: 22 tentativas de enganar, 22 barradas |
| T3 – sem comparação saía "conferido com ressalva" | Situações novas: BLOQUEADO, NÃO CONFERIDO, VERIFICADO NUMERICAMENTE, CALIBRADO, VALIDADO COM MEDIÇÃO | idem |
| T4 – ajuste e validação com a mesma medição | A medição declara o papel (`calibracao` ou `validacao`); sem papel declarado o máximo é CALIBRADO | idem |
| T5 – pares de mesma entrada contavam como conferência | Cada motor declara a origem; mesma origem = "confere só a conta", limite de 0,5 %, e não vale como segundo motor da frequência | idem |
| T1 – trava fora dos relatórios | `selo` e `texto_selo`; seção "Conferência entre motores de cálculo" em `doc_banco`, `doc_ativo`, `estudo_relatorio`, `relatorio_comparador`, `relatorio_final`; sem quadro gravado sai NÃO CONFERIDO | teste automático `trava_motores` em `gestao/verificar_requisitos.py` |
| Rastreabilidade | Cada quadro grava data, versão, usuário, limites e a assinatura das entradas | campo `registro` |
| M2 – tensão a vazio = tensão medida sob carga | `RedeHF.V` é a tensão a vazio; `V_nom_bt` é a base das impedâncias; o cadastro calcula V pela derivação (`casos_campo.rede`) | CASAN: E = V + Z·I com Z de placa dá 398,5 V (3 inversores) e 399,3 V (2 inversores); pela derivação, 399,4 V. Fundamental simulada × medida: de −3,3 % para +0,1 % |
| M1 – impedância diferente por fase sem base física | `fase_tr` retirado do caso CASAN; entra a sequência negativa medida da rede (`deseq_pct`, `deseq_graus`) | sequência negativa a vazio 0,46 % ∠−173° e 0,61 % ∠−170° nas duas etapas |
| Modelo em Python copiava números do caso do ATP | `validacao/motores/casan_emt.py` lê o cadastro pelas mesmas funções do gerador do ATP | ATP × Python no caso novo: até 2,3 % em módulo |
| Defeito achado na correção | `trafo_atp.nativo` duplicava a fonte quando havia duas na mesma frequência | caso `vf_c2.atp`: uma fonte por fase e frequência |
| A3 – caso "linha IGBT" com a lógica do SiC | `atp_ativo`: a linha IGBT roda com módulos independentes e taxa 0,95 | leitura do código; falta rodar |
| A7 – reativo e desequilíbrio em quadratura | `ativo.py`: os dois são de 60 Hz e somam em módulo na pior fase | conta: 100 A + 100 A = 200 A (antes 141 A) |
| P4 – "1,35 × In (IEC 60831)" | Texto corrigido: critério da Electric, limite de contingência da IEEE 18 | o valor da IEC (1,3) é de memória; conferir no texto da norma |
| P1 – distorção "com o banco" como valor garantido | Rotulada ESTIMATIVA na folha de dados e no resumo; não aprova mais contra a IEEE 519 | fórmula: só a corrente da carga, reatância de placa, sem fundo |
| A5 – nível referência do AHF com uma iteração e escolha da melhor rodada | `caso_completo`: até 5 iterações, para quando a THDi muda menos de 0,1 ponto, resultado = última rodada, aviso e marca `convergiu` | leitura do código; falta rodar |
| Perdas dos reatores na tabela de opções do sintonizado | `opcoes_sintonizado._avaliar`: corrente pelo espectro de corrente (antes somava o espectro de tensão), resistência por ordem | 3 × 75 kvar na 5ª: 0,78 kW, 219 A por estágio |
| P2 – ressonância só no nominal com tudo ligado | `banco.ressonancia_cenarios`: estágios em sequência, cada estágio fora, quatro cantos de tolerância de C e L, um trafo fora, rede mínima (`scc_rede_min_mva`); aviso quando o curto mínimo não foi informado | dessintonizado 4 estágios: 70 cenários, pico entre 3,04ª e 3,58ª (nominal 3,27ª); sintonizado 5ª: 50 cenários, 3,92ª a 4,70ª (nominal 4,28ª) |

## CASAN – modelo físico × medição, nas duas etapas (`validacao/motores/casan_validacao.py`)

Modelo sem nenhum multiplicador por fase: placa do trafo, derivação, cabos do PTW, sequência negativa e 5ª/7ª de fundo da rede,
potência medida da etapa. A distorção de fundo saiu das duas etapas juntas, então isto é ajuste conferido, não validação independente.

| Item | 3 inversores (58 capturas, 393 kW cada) | 2 inversores (131 capturas, 414 kW cada) |
|---|---|---|
| Tensão fundamental, por fase | +0,7 / 0,0 / +0,1 % | +0,2 / −0,1 / 0,0 % |
| Corrente fundamental, por fase | +2,8 / −2,9 / −4,4 % | +2,8 / −2,8 / −4,4 % |
| Distorção de tensão, medida → simulada | 12,09 / 10,84 / 10,64 → 10,90 / 10,68 / 10,65 % | 9,26 / 8,27 / 8,05 → 8,36 / 8,21 / 8,17 % |
| Distorção de corrente, medida → simulada | 27,7 / 26,7 / 25,3 → 28,9 / 28,7 / 27,8 % | 30,7 / 30,0 / 28,4 → 32,0 / 31,9 / 30,9 % |
| 5ª a 13ª, tensão: erro mediano / máximo | 9 % / 17 % (7 de 12 em ±10 %) | 11 % / 19 % (6 de 12) |
| 5ª a 13ª, corrente: erro mediano / máximo | 6 % / 32 % (8 de 12) | 6 % / 27 % (8 de 12) |
| 17ª a 25ª, tensão: erro mediano | 26 % | 18 % |
| 29ª a 49ª, tensão: erro mediano | 61 % | 52 % |

Leitura: a fundamental fecha; a distorção total das fases B e C fecha em 1 a 2 %; a fase A fica 10 % abaixo; a 5ª de tensão fica
12 a 19 % abaixo nas duas etapas (a de corrente fica 4 a 7 % acima), o que aponta para a impedância ou o fundo na 5ª, não para a carga.
O mesmo desvio aparece nas duas etapas, com os mesmos sinais por fase: é sistemático, não é ruído. Acima da 13ª o modelo não é prova.

## CASAN – impedância da rede identificada pela medição (`validacao/motores/casan_impedancia_medida.py`)

Ajuste de V_h = Vfundo_h − Z_h·I_h nas 189 capturas (as duas etapas de carga dão a variação de corrente), em componente de sequência,
resíduo de 1,6 a 3,1 %.

| Ordem | Z medida (mΩ) | Z de placa (mΩ) | X medida / X de placa | Fundo da rede |
|---|---|---|---|---|
| 5 | 7,2 + j48,0 | 1,8 + j42,3 | 1,14 | 1,51 % ∠174° |
| 7 | 9,2 + j63,0 | 1,8 + j59,2 | 1,06 | 1,33 % ∠−164° |
| 11 | 12,8 + j102,9 | 1,8 + j93,1 | 1,11 | 0,20 % ∠108° |
| 13 | 15,6 + j119,8 | 1,8 + j110,0 | 1,09 | 0,07 % |
| 17 | 19,2 + j154,9 | 1,8 + j143,8 | 1,08 | 0,03 % |
| 19 | 23,6 + j170,3 | 1,8 + j160,7 | 1,06 | 0,05 % |

- A reatância real é 6 a 14 % maior que a soma de placa. Entrou no cadastro como 0,76 mΩ em série (2,02 µH); a medição em BT não diz
  se a diferença está no curto da Celesc, na tolerância do trafo ou nos cabos.
- A resistência medida cresce na proporção da ordem (X/R perto de 7,4 em todas), de 7 para 24 mΩ. O modelo (resistor de 40·X em paralelo
  com a dispersão do trafo) dá 4,5 mΩ na 5ª e 40 mΩ na 19ª: baixo nas ordens baixas, alto nas altas. Confirma o achado M4; a forma certa
  é resistência em série proporcional à frequência – ainda NÃO implementada.
- A distorção de fundo foi recalculada (antes 1,85 % e 1,55 %).
- Com isso (caso `vf_c3`), 3 inversores: 5ª de tensão −7 / −3 / −2 % (antes −17 / −13 / −12 %); 5ª a 13ª de tensão com erro mediano de 6 %
  (8 de 12 dentro de ±10 %), de corrente 3 %; distorção de tensão 11,63 / 11,39 / 11,37 % contra 12,09 / 10,84 / 10,64 % medidos.
  2 inversores: 5ª −8 / −4 / −4 %; 5ª a 13ª mediano 7 %; distorção 8,84 / 8,68 / 8,64 % contra 9,26 / 8,27 / 8,05 %.
- Continua sistemático e sem explicação: a fase A (7ª, 13ª de corrente 25 a 28 % acima; 11ª das fases B e C 10 a 19 % acima).
- O ajuste usou todas as capturas: é identificação da rede, não validação independente.

## CASAN com o filtro ativo (6 × 150 A SiC, nível referência) – primeira rodada com a iteração nova

- THDi da rede a cada iteração: 6,60 → 5,60 → 4,83 → 4,23 → 3,80 → 3,46 %. Cai sempre, mas devagar: em 6 simulações NÃO convergiu
  (critério: mudar menos de 0,1 ponto). Confirma o achado A5: o resultado de uma iteração só (6,6 ou 5,6 %) não é o resultado do filtro.
- Na última rodada: THDv 5,29 % na fase A, 5ª de tensão 1,41 %, 5ª de corrente 31 A; a tensão que sobra está entre 2 e 3 kHz
  (7,2 V e 6,5 V nas faixas de 2,0 e 2,5 kHz), que é a ressonância com a capacitância da MT (200 nF, PREMISSA).
- Defeito achado: o desenho do ATPDraw do caso com filtro não saiu com o trafo completo (`unifilar: KeyError ('inversor', 0)`). A corrigir.
- Rodada com até 15 iterações (`C:/ATP/work/aud164/ahf_it14_*`, 32 min): 6,60 → 5,60 → 4,83 → 4,23 → 3,80 → 3,46 → 3,20 → 2,99 → 2,83 →
  2,71 → 2,60 → 2,51 %. Parou na 12ª pelo critério de 0,1 ponto, mas ainda caía; o limite estimado pelas três últimas é perto de 2,1 %.
  Na 12ª: THDi 2,51 / 2,48 / 2,44 %, THDv 4,09 / 4,07 / 3,91 %, 5ª de tensão 1,6 %, 5ª de corrente 24 a 26 A (sem filtro: 452 A).
  O que sobra na tensão está entre 1,5 e 4 kHz (5,5 V em 2 kHz). O padrão passou a 12 iterações e o programa informa o limite estimado.

## Situação dos casos fixos com a trava nova

| Caso | Situação | Motivo |
|---|---|---|
| CASAN sem filtro | BLOQUEADO | por ordem e por fase o modelo não reproduz a medição dentro da faixa das capturas + 5 % (5ª da fase A −17 %; ordens 9, 15 e acima da 17ª); falta o par ATP × ATPDraw |
| CASAN passivo de 2024 | NÃO CONFERIDO | só há o grupo da frequência |
| Fraport sem filtro | NÃO CONFERIDO | grupo da frequência só com motores de mesma entrada; falta ATP × ATPDraw; sem medição |

## O que a medição da CASAN mostrou e o modelo NÃO reproduz (hipóteses, não provadas)

- Corrente fundamental 1710 / 1807 / 1888 A (sequência negativa 4,7 %); o modelo com a sequência negativa de tensão medida dá cerca de 1,7 %.
- 3ª harmônica de corrente 4 / 75 / 76 A; o modelo dá 31 / 29 / 10 A.
- Na fase A as ordens 11, 17, 23, 29, 35, 41, 47 são maiores e as 7, 13, 19, 25 menores que nas fases B e C, na tensão e na corrente.
- A corrente medida tem 1,4 % de sequência zero, proporcional à carga e com ângulo fixo nas duas etapas. Num alimentador a 3 fios isso
  não existe: indica erro de ganho das sondas de corrente dessa ordem, que também contamina a sequência negativa medida.
- Metade do indutor CC não muda o desequilíbrio nem a 3ª harmônica (testado).

## Falta fazer

1. Trava: gerar o quadro dentro de cada pipeline de filtro; incluir o ATPDraw no quadro; segundo motor independente na frequência da Fraport (OpenDSS nativo).
2. Rede: M4 (resistor de alta frequência do trafo, 40·X = coeficiente 0,17, fora da faixa 0,01 a 0,10); M5 (curto da concessionária na Fraport – dado de fora);
   F1 (distorção de fundo como entrada em todos os motores da frequência); F2 (resistência corrigida como padrão); efeito pelicular do cabo no ATP;
   oscilação de alta frequência do filtro RFI no ATP.
3. Validação: usar a etapa de 2 inversores e a medição no inversor de 500 cv, que não entraram no ajuste; a potência por inversor muda entre as etapas (414 × 393 kW).
4. Passivos: P1 (cálculo com fundo e impedância real, não só o rótulo), P2 (ressonância por cenários), P3 (pior canto de tolerâncias), P5 (resistor do amortecido), perdas dos reatores na tabela de opções.
5. AHF e SVG: A1 (refazer a tabela da CASAN e os casos de SVG e híbrido em regime), A2 (critério de regime com conteúdo entre harmônicas; par com e sem amortecimento),
   A4 (IGBT independentes com TC na rede), A5 (convergência obrigatória no nível referência), A6 (textos de "calibrado" e "medido").
6. Refazer CASAN e Fraport com filtro; revisão independente das correções; conferir normas no texto original.

## Fraport com filtro – projeto inteiro refeito (30/12/2026)

Projeto de teste em `gestao/saida/teste_fraport_v164_aud` (pedido original, AHF nível completo, trafo completo do ATP, 6085 s, sem erro).
No nível completo o controle do filtro roda dentro da simulação: não há iteração carga ↔ filtro a convergir.

| Caso | THDi rede sem → com (%) | THDv sem → com (%) | Corrente do filtro |
|---|---|---|---|
| R – projeto, SiC 40 kHz | 27,8 → 1,28 | 8,50 → 1,14 | 908 A de 1200 A |
| RI – linha IGBT 20 kHz, módulos independentes | 27,8 → 5,38 | 8,50 → 3,27 | 900 A necessários |
| P0 – inversores sem reator | 33,9 → 21,1 | 9,81 → 6,08 | 1702 A necessários: NÃO ATENDE |
| Rz – trafo Z −10 % | 28,5 → 1,30 | 7,84 → 1,06 | 909 A |
| Rh – fundo no nível de planejamento (PREMISSA) | 25,0 → 1,61 | 13,75 → 7,78 | 836 A |

- Antes das correções o caso R dava THDi 0,90 %, THDv 0,77 % e 896 A. A conclusão de projeto não muda: 8 módulos, condicionado a reator ≥ 3 % nos inversores.
- O caso IGBT com módulos independentes (A4) agora roda e fica acima de 5 % de THDi: a linha IGBT não atende a classe de 5 % neste ponto.
- No caso Rh a THDv com filtro (7,8 %) é quase toda o fundo imposto pela rede (PREMISSA); o filtro em modo corrente não a remove.
- O desenho do ATPDraw saiu para os 5 casos com filtro e trafo completo (a falha `KeyError ('inversor', 0)` não se repetiu).
- A seção "Conferência entre motores de cálculo" saiu no relatório com situação NÃO CONFERIDO: o quadro ainda não roda dentro do pipeline (item 1 de "Falta fazer").

## Quadro dos motores refeito com o modelo final da CASAN (30/12/2026, caso `vf_c3`)

- Distorção total de tensão: medição 11,31 %; ATP 11,51 %; Python de transitórios 11,52 %; Python de frequência e OpenDSS 11,66 %; PTW 11,73 %.
  Antes da identificação da rede o ATP dava 10,78 %.
- Situação da CASAN sem filtro: continua BLOQUEADO. A 5ª harmônica saiu da lista; ficam fora, na fase A, as ordens 7 (+13,6 %), 13 (+14,8 %), 17 (−15 %)
  e as múltiplas de 3 (9 e 15), além das ordens acima da 29ª. É o comportamento da fase A descrito acima, ainda sem explicação.
- ATP × Python de transitórios: só as ordens pares 44 e 46 da fase A ficam fora (valores muito pequenos).
- CASAN passivo e Fraport sem filtro: NÃO CONFERIDO, sem mudança.

## Identificação pela medição, com a PlataformaQEE (REQ-INT-005, 30/12/2026)

Função nova `fsen/identificacao_medicao.py`: recebe o arquivo do analisador, lê as capturas pela PlataformaQEE (sem alterar o código dela)
e devolve tensão a vazio, sequência negativa, impedância complexa e fundo por ordem, etapas de carga com espectro por fase, indício de
erro das sondas e os campos do cadastro com a origem. Cada ordem sai MEDIDO ou NÃO IDENTIFICADO (fica a placa, PREMISSA).
Critério (PREMISSA Electric): ≥ 20 capturas, corrente da ordem variando ≥ 15 %, resíduo ≤ 10 %, R ≥ 0 e X > 0.

| Prova | Resultado |
|---|---|
| Teste sintético de resposta conhecida (`validacao/motores/teste_identificacao.py`) | 0 falhas: recupera E, sequência negativa, R, X e fundo com ângulo; recusa a ordem de corrente fixa |
| CASAN direto do `.ddbx` (189 capturas) | tensão a vazio 399,1 V (cadastro 399,37 V); sequência negativa 0,48 % ∠−171°; série 2,00 µH a acrescentar; fundo 5ª 1,51 % ∠174°, 7ª 1,33 % ∠−164°, 11ª 0,20 % ∠108° – igual ao cadastro |
| CASAN, ordens 17, 19 e 25 | NÃO IDENTIFICADO: a corrente dessas ordens varia só 4 a 8 % entre as etapas; ficam de placa |
| Medição longa no trafo com o módulo de 150 A (4 capturas) | tudo NÃO IDENTIFICADO pelas capturas, como deve; a atribuição da QEE rodou (11 ordens, origem da corrente por ordem) |
| Atribuição da QEE na CASAN | não se aplica: a medição tem 9 registros de 10 min e a QEE exige 50 |

- Achado: a impedância de placa tem de referir a rede a montante pela relação real do trafo (tensão a vazio com a derivação), como o deck faz;
  com 380 V a reatância de placa sai 2 % menor.
- Limite: nenhum dos dois casos tem ao mesmo tempo muitas capturas e registro longo; o cruzamento capturas × QEE por ordem ainda não foi exercitado com dados reais.
- Falta: tela, espectro de cada carga medida em separado, paradas, e usar a inclinação da QEE como estimativa (marcada) quando não houver capturas.

## Situação dos dados e condução avançada (REQ-INT-006, REQ-USO-006, REQ-SIM-044 – 30/12/2026)

- `fsen/situacao_dados.py`: reconhece na pasta o que há (arquivo do analisador, relatório em PDF, planilha ou TXT, desenho, estudo de proteção,
  PlataformaQEE instalada ou não) e, para cada um dos 7 tipos de filtro, diz de onde sai cada dado, se é MEDIDO, CALCULADO, ESTIMADO ou PREMISSA,
  que casos de faixa rodam sozinhos, o que pedir e a situação máxima do resultado (níveis A, B e C).
- `dados/conducao.yaml`: critérios, faixas, casos e o que cada filtro precisa – editável; o código só tem o padrão de reserva.
- `telas_conducao.py` (menu "Condução avançada"): o engenheiro troca a situação de qualquer dado, a lista de casos e as regras; mudança exige motivo
  e fica gravada com data em `conducao.json`, fora da pasta do cliente.
- `fsen/sem_medicao.py`: premissas com faixa e fonte, resultado em faixa e dados a pedir; casos novos Rw (Z + 15 %) e Ru (2 % de sequência negativa).

| Prova | Resultado |
|---|---|
| `teste_situacao_dados.py` | 672 combinações de dados × tipo de filtro, 0 falhas; decisão do engenheiro vale sobre o reconhecido; regra do arquivo vale sobre o código |
| `teste_sem_medicao.py` | 0 falhas (faixa, níveis, casos automáticos, texto PT e EN) |
| Pasta real da CASAN | analisador 3, PDF 9, unifilar e estudo de proteção reconhecidos; rede CALCULADA pelo estudo até a identificação |
| Pasta real da Fraport | só PDF; unifilar NÃO reconhecido (está dentro de .zip, que o reconhecimento ainda não abre) |
| Tela, sem navegador | 7 tipos sem erro; mudar a lista de casos sem motivo é recusado, com motivo é aplicado |

Limites: o caminho ainda não é chamado no início de cada pipeline (hoje é consulta e registro); planilha/TXT é reconhecida mas não importada;
níveis de planejamento (IEC/TR 61000-3-6) e desequilíbrio (IEC 61000-2-2) continuam "conferir no texto".

## Fraport – faixa completa sem medição (30/12/2026)

Casos Rw e Ru rodados no ATP (848 s e 840 s, saída 0), mesmo pedido e modelo do projeto refeito. Com filtro, 8 × 150 A:

| Caso | DHT de corrente na rede (%) | DHT de tensão na barra (%) | Corrente do filtro (A) |
|---|---|---|---|
| R – projeto | 1,28 | 1,14 | 908 |
| Rz – impedância −10 % | 1,30 | 1,06 | – |
| Rw – impedância +15 % | 1,24 | 1,26 | 912 |
| Rh – fundo de planejamento | 1,61 | 7,78 | 836 |
| Ru – 2 % de sequência negativa | 6,19 | 1,53 | 897 |

Faixa: corrente 1,2 a 6,2 % (pior: Ru); tensão 1,1 a 7,8 % (pior: Rh); corrente do filtro 836 a 912 A de 1200 A.

Achado no Ru: com tensão desequilibrada os retificadores de 6 pulsos geram 3ª harmônica que não é de sequência zero (5,3 % sem filtro,
fase A). O controle seletivo do modelo compensa só 6k ± 1 (a 3ª ficou fora por instabilidade vista em 29/12 – `atp_ahf_models.ordens_controle`),
então a 3ª permanece (6,1 % com filtro) e responde por quase toda a distorção; as demais ordens ficam ≤ 0,43 %. Só a fase A é medida na saída
do caso. Variante Ru3 (3ª incluída na lista) em rodada para ver se é estável neste caso.

Teste com mouse e teclado na plataforma aberta (REQ-USO-007): condução avançada com a pasta real da Fraport e as outras 11 telas do menu sem
exceção; cinco pontos corrigidos (tipo de filtro duplicado, seletor de pasta, aviso de .zip, campo vazio no senoidal, subpasta do estudo manual);
botão de onde gravar (REQ-USO-008).

Variante Ru3 (ATP, 845 s, saída 0): mesma tensão desequilibrada com a 3ª na lista do controle – estável; DHT de corrente 1,51 % (3ª 0,42 %),
DHT de tensão 1,21 %, corrente do filtro 951 A de 1200 A. O caso Ru da plataforma passa a rodar com a 3ª habilitada (`casos_padrao`).
Faixa da Fraport com isso: corrente 1,2 a 1,6 %; tensão 1,1 a 7,8 %; filtro 836 a 951 A. Condição de comissionamento: se a tensão do local for
desequilibrada, habilitar a 3ª ordem no filtro; sem ela ficam ≈ 6 % de 3ª. Fora do caso desequilibrado a 3ª continua desabilitada (instabilidade
vista em 29/12 com rede equilibrada).

## CASAN – fase A diferente das outras (30/12/2026, em andamento)

Origem: Guilherme lembrou que na medição uma fase era diferente e que faltava cabo numa fase (REQ-SIM-046).

Evidências (só leitura dos dados de campo):
- Relatório de medição RT-QEE-131 (2024), folhas 50, 55 e 56: "cabos desconectados no transformador 1 gerando impedâncias diferentes" e "desequilíbrio de tensão na FASE A". O relatório não diz quantos cabos nem a fase; as fotos da subestação não abriram (arquivos do Drive não disponíveis no computador).
- Medição no DJ geral, 189 capturas, regressão V_h = Vf_h − Z_h·I_h por fase (5ª a 19ª): indutância vista A 26,8 µH, B 23,3 µH, C 22,6 µH → fase A 16,7 % acima da média de B e C, em todas as ordens (+10 % na 5ª até +28 % na 19ª).
- Corrente fundamental: sequência negativa 4,7 % com só 0,58 % de sequência negativa na tensão da barra; 3ª harmônica de 75 A em B e C e 4 A em A; 5ª igual nas três fases.

Testes no motor Python de transitórios (3 inversores, 393 kW cada), erro eficaz por fase nas ordens 1, 5, 7, 11, 13, 17, 19:

| caso | I−/I+ | corrente fundamental A B C (A) | erro I | erro V |
|---|---|---|---|---|
| medição | 4,70 % ∠−165° | 1710 1807 1888 | – | – |
| modelo atual (40 µF/kW, cabos iguais, 0,5 % ∠−172°) | 1,87 % ∠−119° | 1763 1762 1812 | 18 % | 15 % |
| só desequilíbrio da fonte (0 a 1 %, 3 ângulos) | até 3,7 % | – | 14 a 20 % | – |
| só cabos (1 a 3 ligados de 5 na fase A do TR-01) | – | 1789 1730 1846 (1 ligado) | 14 a 16 % | 15 a 17 % |
| 60 µF/kW + 2 ligados de 5 + fonte 0,5 % ∠160° | 3,76 % ∠−175° | 1716 1812 1822 | 11 % | 11 % |

Conclusões parciais:
1. O desequilíbrio da fonte sozinho não explica; o cabo sozinho também não.
2. A resposta dos inversores ao desequilíbrio depende da ressonância indutor CC × capacitor do barramento perto de 120 Hz: 30 µF/kW dá I−/I+ 0,7 %, 40 dá 1,9 %, 50 dá 3,2 %. Indutor CC (3 %) e capacitor (40 µF/kW) são PREMISSA; a medição da CASAN consegue calibrar o par.
3. Com 60 µF/kW, 2 de 5 condutores ligados na fase A do TR-01 e a fonte reidentificada, a tensão de sequência negativa na barra fecha (0,58 % ∠163°) e o erro cai de 18 para 11 %. Falta: 7ª e 13ª da fase A (modelo 100 A, medido 84 A) e I− (3,8 contra 4,7 %).

Feito no código: `RedeHF.cabo_fator` + campos `cabo_n` e `cabo_n_fase` em cada item de `trafos` (condutores ligados por fase; ATP e motor Python); sem os campos nada muda. O cadastro da CASAN ainda NÃO foi alterado: os três valores entram juntos depois do ajuste pela aba "3 Calibrar pela medição" da plataforma e da confirmação do número de cabos com o Guilherme.

Fotos de campo (05/03/2024, pasta do cliente `FOTOS NV`, só leitura – não copiadas para a plataforma):
- `TimePhoto_20240305_102136.jpg` e `…102138.jpg` (transformador com 5 cabos por fase, o TR-01 do PTW): no terminal da fase de cabos **vermelhos** há **3 cabos ligados** e parafusos sem terminal; nas fases de cabos brancos e pretos os terminais estão cheios.
- `TimePhoto_20240305_102017.jpg` (o outro transformador, 6 cabos por fase): as três fases cheias.
- Leitura minha da foto, a confirmar com o Guilherme: 3 de 5 ligados numa fase do TR-01. Que a fase vermelha seja a fase A do analisador é PREMISSA (a medição aponta a A como a diferente).
- A impedância medida pede algo entre 1,5 e 2 de 5 pela regra simples 1/n; 3 de 5 fica perto e é o dado de campo: entra 3 no cadastro, e a diferença restante vai para a calibração.

Complemento (Guilherme, 30/12/2026: "O cabo que tá desligado se não me engano é na saída do DJ Geral dos trafos até o painel dos inversores um cabo longo"):
- `TimePhoto_20240305_105232.jpg` (painel externo onde chegam os cabos longos, fotografado junto do gerador – provável quadro de transferência): um cabo com fita **branca** está com a ponta nua e o terminal quebrado, fora do barramento; há um parafuso vazio no barramento e outra ponta de cabo isolada com fita prateada solta no feixe. As fases de fita amarela e vermelha aparecem ligadas.
- Ficam então dois pontos com condutor fora: terminal do TR-01 (fase de cabos vermelhos, 3 ligados) e este painel (fase de fita branca, pelo menos 1 solto). As cores não são as mesmas nos dois pontos (cabo colorido no transformador, fita no painel) e não há como ligar cor à letra da fase do analisador só pelas fotos: fase e número exato continuam PREMISSA até confirmação.
- Efeito no modelo: cabo solto antes do ponto de medição (trafo → DJ geral) aumenta a impedância medida daquela fase (o que a medição mostra na fase A); cabo solto depois do DJ geral (DJ → painel dos inversores) não aparece na impedância medida, mas desequilibra a corrente. O modelo precisa dos dois trechos com condutores por fase (hoje só os cabos dos transformadores têm o campo).

Fechamento da busca (Guilherme, 30/12/2026: "Eu lembro com certeza onde tem um cabo desconectado do barramento, não sei se as fotos mostram ... acho que isso não vou ter mais como ajudar"): a foto `…105232.jpg` mostra exatamente um cabo fora do barramento (fita branca). Sem mais informação de campo, a atribuição fica como PREMISSA sustentada pela medição:
- a impedância medida por fase é A 26,8 > B 23,3 > C 22,6 µH; pela regra 1/n nos cabos do TR-01 (5 por fase), 3 ligados dão +1,4 µH e 4 ligados dão +0,6 µH – a ordem A > B > C bate com "fase A = cabos vermelhos, 3 de 5" e "fase B = fita branca, 4 de 5"; o valor da fase A medido (+3,9 µH) é maior que o da regra simples e o resto vai para a calibração;
- os dois pontos ficam antes do DJ geral (terminal do trafo e painel de chegada dos cabos), coerente com aparecerem na impedância medida.
Próximo passo: cadastro da CASAN com `cabo_n: 5, cabo_n_fase: {A: 3, B: 4}` no TR-01, marcado PREMISSA com as três fontes (relatório, fotos, medição), e calibração do capacitor do barramento CC e do desequilíbrio da rede pela tela.

### CASAN calibrada pela tela da plataforma (30/12/2026)

Feito com a plataforma aberta (tela Estudo de rede, mouse e teclado), gravando em `C:\ATP\work\aud164\casan_tela`:
- Cadastro: TR-01 com `cabo_n: 5, cabo_n_fase: {A: 3, B: 4}` (PREMISSA com três fontes) e `C_dc_uf_kw: 50` (PREMISSA ajustada).
- Aba 3, varredura de 8 casos no ATP (C_dc 40/50/60/70 µF/kW × ângulo do desequilíbrio −172°/160°). O erro total ficou em 15,5 a 15,9 % em todos, dominado pelas bandas de 3 a 3,5 kHz (−83 %, pendência da oscilação do filtro de RFI), e não distinguia nada; sem as bandas: 2,7 % (40), 2,1 % (50), 2,3 % (60), 2,4 % (70). A tela passou a mostrar a coluna "erro sem bandas" e a corrente fundamental por fase.
- Aba 5, caso final sem filtro (0,4 s):

| grandeza | simulado A B C | medido A B C | diferença |
|---|---|---|---|
| V1 (V) | 221,4 224,0 223,6 | 221,0 224,4 224,2 | +0,2 −0,2 −0,3 % |
| I1 (A) | 1752 1783 1856 | 1710 1807 1888 | +2,5 −1,3 −1,7 % |
| DTT (%) | 12,24 11,54 11,42 | 12,50 11,55 11,36 | −2,0 −0,1 +0,6 % |
| V5 (%) | 8,62 8,04 7,83 | 8,82 8,14 8,08 | −2,3 −1,2 −3,1 % |
| I5 (A) | 467 460 459 | 455 454 451 | +2,7 +1,3 +1,8 % |
| DTI (%) | 28,3 27,5 26,3 | 27,6 26,6 25,3 | +2,5 +3,3 +3,8 % |

Erro eficaz nessas 18 grandezas: 2,05 %. Antes (cabos iguais, 40 µF/kW) a corrente fundamental dava 1763/1762/1812 A.

O que NÃO fechou: sequência negativa da corrente 3,4 % (medido 4,7 %); ordens isoladas da fase A (7ª 106 A contra 84; 13ª 55 contra 44; 19ª 23 contra 17) e a 3ª (52/67/25 contra 4/75/76); bandas de 3 a 3,5 kHz. O quadro dos motores ainda não foi refeito com o cadastro novo.

Mudanças na tela: campo "Onde gravar os estudos" (testado), campo de texto para a varredura (testado), coluna "erro sem bandas".

Quadro dos motores refeito com o cadastro novo (30/12/2026, caso do ATP rodado pela tela):
- DHT de tensão: medição 11,31 %; ATP 11,74; Python no tempo 11,74; Python na frequência e OpenDSS 11,66; PTW 11,73.
- ATP × Python no tempo: agora DENTRO do limite (pior ordem 9, fase A, −4,1 %); antes estava fora nas ordens 44 e 46.
- Frequência (PTW, Python, OpenDSS) entre si: dentro (≤ 0,7 %).
- Medição × ATP: continua FORA no critério por ordem e por fase (5 %): fase A nas ordens 7 (+17,7 %), 13 (+18,0 %), 17 (−11,3 %), 19 (+26,7 %) e nas de valor pequeno (3, 9, 15); distorção total a 3,8 %.
- Situação: CASAN sem filtro continua BLOQUEADO pela medição; a parte numérica (motores entre si) fechou. Falta ainda o par ATP × ATPDraw.

Trava em dois níveis contra a medição (REQ-SIM-047, decisão do Guilherme em 30/12/2026): fundamental, distorção total e ordem dominante por fase (10 %, PREMISSA Electric) decidem; as demais ordens fora da exatidão do instrumento viram ressalva escrita no quadro. `teste_trava.py`: falhas 0. Quadro refeito: CASAN sem filtro saiu de BLOQUEADO para NÃO CONFERIDO – a única falta que impede CALIBRADO é o par ATP × ATPDraw. Fraport sem filtro: NÃO CONFERIDO (falta segundo motor de fato na frequência e o par ATP × ATPDraw).

### CASAN no ATPDraw pelo F2, com e sem filtro (30/12/2026, REQ-SIM-048)

- Casos rodados pela tela (aba 5): sem filtro e `passivo_ET133` (3 × 75 kvar, h 4,8). Pacotes em `C:\ATP\work\aud164\casan_atpdraw`.
- ATPDraw aberto no computador, caixa "Skip 'Same node name' test" marcada, F2. Comparação canal a canal, 400001 pontos: sem filtro 40 canais, com filtro 49 canais, maior diferença 0,00015 % nos dois → IGUAL.
- `casan_emt.py` passou a aceitar a alternativa de filtro passivo do cadastro (variável ALT), com os mesmos R, L, C do caso do ATP.
- `quadro.py` recebe a pasta dos pacotes e inclui o ATPDraw e o caso com filtro no tempo.

| caso | DHT de tensão (%) | situação |
|---|---|---|
| sem filtro | medição 11,31; ATP 11,74; ATPDraw 11,74; Python t 11,74; PTW 11,73; Python f e OpenDSS 11,66 | CALIBRADO |
| passivo do estudo de 2024 | ATP 6,85; ATPDraw 6,85; Python t 6,86; PTW 6,02; Python f e OpenDSS 5,99 | BLOQUEADO |

Com filtro: os três motores do tempo fecham entre si (pior ordem −4,6 %) e os três da frequência também (pior −2,4 %), mas tempo × frequência diferem 12,1 % na distorção total (limite 10 %). HIPÓTESE a conferir: o estudo de 2024 no PTW injeta as correntes harmônicas medidas sem filtro como fontes fixas, e no tempo os inversores mudam a corrente quando o filtro entra (e a rede tem 5ª e 7ª de fundo, que o filtro também absorve). Conferência prevista: injetar na rede da frequência as correntes tiradas do ATP com filtro.

Observação do Guilherme ao abrir a rede no ATPDraw: o bloco de controle abre sem dados (valores só no Help e no Ctrl+G) e não ficou claro onde estão as TACS. Melhorar a leitura do desenho (pendente).

### CASAN – espectro ordem a ordem, frequência × tempo, com e sem filtro (30/12/2026, REQ-SIM-050)

Corrente dos inversores (A eficazes; PTW = fonte fixa do estudo de 2024, igual nos dois casos; ATP = soma dos 3 inversores):

| ordem | PTW (fonte) | ATP sem filtro | ATP com filtro |
|---|---|---|---|
| 5 | 457 | 462 | 562 |
| 7 | 107 | 109 | 117 |
| 11 | 89 | 86 | 98 |
| 13 | 58 | 57 | 53 |
| 17 | 31 | 27 | 40 |
| 19 | 25 | 25 | 31 |
| 23 | 19 | 15 | 17 |
| 25 | 13 | 13 | 17 |

Tensão na barra (% da fundamental):

| ordem | PTW sem | ATP sem | PTW com | ATP com |
|---|---|---|---|---|
| 5 | 8,71 | 8,16 | 1,04 | 2,21 |
| 7 | 2,85 | 4,61 | 1,76 | 2,56 |
| 11 | 3,73 | 3,78 | 2,66 | 3,14 |
| 13 | 2,89 | 3,10 | 2,10 | 2,13 |
| 17 | 2,03 | 1,89 | 1,50 | 2,12 |
| 19 | 1,82 | 1,95 | 1,35 | 1,86 |
| 23 | 1,67 | 1,40 | 1,25 | 1,27 |
| 25 | 1,20 | 1,31 | 0,90 | 1,36 |

Leitura: sem filtro, a corrente do ATP reproduz a fonte do PTW (a medição) em até 4 A nas ordens principais, e a tensão segue o mesmo espectro (5ª −6 %, 11ª +1 %, 13ª +7 %); a exceção é a 7ª de tensão (4,61 contra 2,85 %), em que o ATP tem a 7ª de fundo da rede de MT e o PTW não. Com filtro, a tendência é a mesma nos dois (a 5ª cai de ~8 % para 1 a 2 %; as demais caem pouco), mas no tempo os inversores passam a puxar mais 5ª (462 → 562 A, +22 %) porque o filtro baixa a impedância vista por eles nessa ordem; o PTW mantém 457 A. Isso e a 5ª/7ª de fundo explicam a distorção total de 6,85 % (tempo) contra 6,0 % (frequência). A hipótese registrada antes fica CONFIRMADA para a corrente.

Trava: com filtro e sem medição, a diferença tempo × frequência na distorção total vira faixa declarada (vale o maior), sem bloquear. `teste_trava.py`: falhas 0.

Quadro refeito com a regra da faixa: CASAN sem filtro CALIBRADO; CASAN com o passivo VERIFICADO NUMERICAMENTE (faixa 6,02 a 6,85 %); Fraport sem filtro NÃO CONFERIDO.

### Fraport no ATPDraw pelo F2 e OpenDSS em modo harmônico (30/12/2026, REQ-SIM-048)

- Pacotes em `C:\ATP\work\aud164\fraport_atpdraw` (R_0 sem filtro; R_1 com 8 módulos ativos, primeira iteração da referência).
- Sem filtro: ATPDraw (F2) × ATP IGUAL, 49 canais, 400001 pontos, maior diferença 0,045 %. DHT de tensão: ATP 8,50; ATPDraw 8,50; Python t 8,50; Python f 8,52; OpenDSS 8,52 %.
- `quadro.py`: novo `opendss_nativo` – OpenDSS em `solve mode=harmonics`, elemento Transformer triângulo-estrela, fontes de corrente com espectro por fase; dispersão, resistência e resistor de alta frequência (40·X, PREMISSA do caso do ATP) num Reactor em série na BT. Bate com o Python na frequência (pior ordem 0,0 %). Fraport sem filtro: NÃO CONFERIDO → VERIFICADO NUMERICAMENTE (sem medição).
- Com filtro ativo (R_1): ATPDraw × ATP NÃO fecha ponto a ponto (132 canais; nas correntes dos capacitores de RFI a diferença no ponto passa de 100 %), mas fecha no espectro: DHT de tensão 2,158/3,565/2,415 % (ATP) × 2,155/3,564/2,410 % (ATPDraw); fundamental igual; pior ordem de tensão 2,1 % (43ª, 0,56 V); corrente no trafo DHT 2,02/3,60/2,60 × 2,00/3,58/2,58 %, pior ordem 7,9 % numa componente de 2,5 A. Causa provável (não isolada): o ATPDraw regrava os números com um dígito a menos (415.2448859 × 415.24488591) e, com chaveamento em malha fechada a 40 kHz, um arredondamento desloca os instantes de comutação. A conferir: gravar na plataforma com os mesmos dígitos e repetir.
- Atenção: o R_1 é a primeira iteração da referência do filtro ativo; o número de projeto da Fraport é o do caso convergido, não este.

### Fraport com filtro ativo: por que o ATPDraw não dava igual, e a correção (30/12/2026, REQ-SIM-048)

Isolado com cinco rodadas de prova em `C:\ATP\work\aud164\fraport_sens` (arquivo da plataforma alterado um item por vez, comparado com o pl4 do ATPDraw rodado pelo F2):

| Alteração no arquivo da plataforma | Efeito |
|---|---|
| Curva de saturação com um dígito a menos | nenhum (0,00000 %) |
| Ângulo da fonte C em zero exato (era −6,06E-15) | nenhum (0,00000 %) |
| Todos os números com 10 algarismos (124 trocas) | nenhum (0,00001 %) |
| Sem as 72 fontes TACS tipo 27 (MODELS direto na chave) | muda o ponto a ponto |
| Relógio do módulo com os 4 algarismos do ATPDraw | muda o ponto a ponto |
| EPSILN = 1E-12 (o ATPDraw grava; a plataforma deixava o padrão 1E-8) | com os dois acima: **IGUAL, 132 canais, 0,00000 %** |

Correções na fonte:
- `fsen/atp_ativo.py`: não grava mais as fontes TACS tipo 27; a saída do MODELS comanda a chave diretamente (como o MODEL nativo do ATPDraw).
- `fsen/atp_ahf_models.py`: dado `tn0` do módulo passa a ser fração do período de chaveamento (4 casas; `tnx := tn0 / Fpwm`), porque o ATPDraw grava o dado do MODEL em 8 caracteres.
- `fsen/atp_ativo.py`, `fsen/atp.py`, `fsen/transitorios.py`: carta de passo com EPSILN = 1E-12, o mesmo valor que os desenhos do ATPDraw já levavam.
- `fsen/atpdraw_rede.py`: a conferência do desenho não espera mais cartões tipo 27 quando o deck não os tem.
- Caso real refeito pela plataforma em `C:\ATP\work\aud164\fraport_igual`: DHT de tensão 8,50 → 1,13 %; DHT de corrente na rede 27,8 → 1,27 %. Pacotes do ATPDraw em `C:\ATP\work\aud164\fraport_atpdraw2`. **Pendente: rodar os dois pelo F2 e comparar; testes do senoidal e dos transitórios depois da mudança do EPSILN.**
- Correção da nota anterior: `R_1` é o caso com filtro (sufixo 1 = com filtro), não "primeira iteração".

### Fraport pela tela do filtro ativo: dois defeitos achados e corrigidos (30/12/2026, REQ-USO-009)

- `telas_ativo.py`: a tela não abria um projeto já feito. Novo quadro "📂 Abrir um projeto já feito (pasta com pedido_ativo.json)". Os campos só mostram o pedido aberto se as chaves dos campos mudarem (o navegador guarda o valor antigo): cada projeto aberto usa uma geração nova de chaves (`at_geracao`).
- `seletor.py`: no modo "Navegar", depois de escolher "⬆ (pasta acima)" a lista continuava com a escolha marcada e a pasta subia um nível a cada atualização da tela (a pasta de saída foi parar em `...\Engenharia` e a tela não saía do lugar). Chave da lista com geração nova a cada escolha.
- A preferência `pasta_saida` (em `~/.fsen/prefs.json`) estava apontando para a pasta de um cliente dentro de PROJETOS; reposta na raiz de PROJETOS.
- Observação de uso: a comparação entre fabricantes leva 80 s ou mais e é refeita a cada clique na tela (inclusive antes de "Gerar projeto completo"). Pendente: guardar o resultado da comparação enquanto o pedido não muda.
- Estudo completo da Fraport disparado pela tela: modelo completo do filtro, estudo de alta frequência "sim", casos extras P0, Rz, Rh, Rw, Ru → pasta `PROJETOS\FRAPORT\AHF-1200A-380V_20261230_1544`.
- `telas_ativo.py`: depois de "Projeto gerado" a tela mostrava erro (`UnboundLocalError: os`) – um `import os` dentro do quadro "Abrir projeto" tornava `os` local na função. Removido (o módulo já importa `os` no topo). O projeto saiu completo; o erro era só na tela, depois de gerar.
- Resultado do estudo pela tela (pasta de 30/12 15:44), caso real: DHT V 8,50 → 1,13 %; DHT I da rede 27,8 → 1,27 %; faixa sem medição completa, situação VERIFICADO NUMERICAMENTE; pior condição: drive sem reator (P0), DHT I da rede 21,1 % com filtro.

### Fraport no ATPDraw pelo F2 depois da correção (30/12/2026, REQ-SIM-048)

Pacotes gerados pela plataforma já corrigida (`C:\ATP\work\aud164\fraport_atpdraw2`), abertos no ATPDraw e rodados pelo F2, sem nenhum ajuste à mão:

| Caso | Canais | Pontos | Maior diferença ATP × ATPDraw | Resultado |
|---|---|---|---|---|
| R_0 – sem filtro | 49 | 400 001 | 0,00001 % | IGUAL |
| R_1 – com 8 módulos AHF (modelo completo) | 132 | 500 001 | 0,00001 % | IGUAL |

Antes da correção: R_0 0,045 % e R_1 142 %. Observação: ao fim do R_1 o ATPDraw mostrou "Error in LIS-file. Access violation" (falha do próprio ATPDraw ao ler o .lis de 650 kB com "Auto-detect ATP errors" marcado); a simulação terminou e o .pl4 está completo. Pendente: mesma prova no AHF da CASAN.

### Fraport com filtro ativo nos cinco motores (30/12/2026, REQ-SIM-052)

Pedido do engenheiro: o caso com filtro também no Python de transitórios, no Python de harmônicas por matrizes e no OpenDSS (até aqui só ATP e ATPDraw tinham o filtro ativo).

- Novo `fsen/emt_ahf.py`: filtro ativo no motor Python de transitórios. Igual ao ATP: a lei de controle (constantes lidas do próprio MODEL AHFC do caso) e o LCL/alimentador. Independente do ATP: a solução da rede e o conversor, em valor médio por período de chaveamento (sem chaves), com o barramento CC por balanço de potência. Limite declarado: confere a compensação até a 49ª; a ondulação de 40 kHz só existe no ATP/ATPDraw.
- `validacao/motores/fraport_emt.py`: com `COM_AHF=<caso .atp>` liga os 8 módulos e mede a corrente da rede.
- Novo `validacao/motores/fraport_ahf_quadro.py`: os cinco motores lado a lado. Na frequência, a corrente da carga e a do filtro (do ATP, por fase e ordem) entram como duas fontes: confere a conta da rede, não o controle.

| Motor | DHT V (5ª–49ª) | DHT I da rede | Maior diferença do ATP |
|---|---|---|---|
| ATP | 1,13 % | 1,24 % | – |
| ATPDraw (F2) | 1,13 % | 1,24 % | 0,000 % |
| Python transitórios | 1,16 % | 1,27 % | 0,014 % de V1 (41ª); 0,012 % de I1 (5ª) |
| Python harmônicas (matrizes) | 1,13 % | 1,24 % | 0,015 % de V1 (5ª) |
| OpenDSS (modo harmônico) | 1,13 % | 1,24 % | 0,015 % de V1 (5ª) |

**Defeito achado na conferência e corrigido na fonte** – `fsen/emt.py`, `ordens()`: o passo era tirado de dois pontos vizinhos (`t[1] - t[0]`); o tempo do .pl4 vem em precisão simples e esses dois pontos erram até 2 %, a janela deixava de ter 12 ciclos inteiros e a fundamental vazava para as harmônicas (o ATP aparecia com 1,39 % e 2ª/3ª/4ª falsas). Agora usa o passo médio da janela. PENDENTE: refazer `quadro.py` (CASAN e Fraport sem filtro) com essa correção – a coluna do ATP dos quadros anteriores passou pela mesma função. Mesmo padrão em `ind_avancado.py:49`, `ind_projeto.py:221` e `transitorios.py:331` (a conferir se leem tempo de .pl4).

### PS Simul (Conprove) como referência para o motor próprio (30/12/2026, REQ-SIM-053) – pesquisa, sem alteração de código

- Fonte: página do produto na Conprove (conprove.com, "PS SIMUL — Power System Modeling and Electromagnetic Transient Simulation", 25/12/2025): "hybrid numerical method (Trapezoidal + Interpolation + Euler) that mitigates oscillations during switching and improves convergence". Ou seja: trapezoidal, com interpolação até o instante da comutação e Euler logo depois. Não achei publicação independente do método; o que há é material do fabricante.
- O `fsen/emt.py` já usa esse mesmo trio (trapezoidal no passo; interpolação até o instante da troca de estado; Euler implícito em passo curto depois da troca). A diferença para o PS Simul não está no método numérico, está em: biblioteca de blocos (mais de 400), chaves comandadas (IGBT, MOSFET, tiristor), blocos de controle prontos em vez de código, variáveis globais e rodadas em lote, e ambiente gráfico.
- Proposta para o motor próprio (a decidir pelo engenheiro, depois de Fraport/CASAN/artigo): 1) chaves comandadas; 2) biblioteca de componentes com dados e fonte de cada modelo; 3) blocos de controle (PI, filtros, DFT, PWM) no lugar de código por caso; 4) entrada por arquivo de rede (o mesmo que desenha o unifilar); 5) ambiente gráfico. O ATP/ATPDraw continua sendo o motor de resultado.
- Quadro geral refeito em 30/12/2026 com a correção de `ordens()`: nenhum número mudou (CASAN sem filtro CALIBRADO, 11,74 % ATP/ATPDraw/Python tempo; CASAN passivo 6,85/6,85/6,86 %; Fraport sem filtro 8,50/8,50/8,50 e 8,52/8,52 %). O defeito só pesava no caso com filtro ativo, gravado a 1 µs até 0,5 s, onde o arredondamento do tempo é maior. Fraport R_0 agora vem do caso e do pacote regenerados (`fraport_igual`, `fraport_atpdraw2`).

### Revisão de conteúdo dos documentos da Fraport (30/12/2026) – achados, ainda SEM correção

Pacote `AHF-1200A-380V_20261230_1544`, lido por três revisores independentes (técnicos, comerciais, montagem/instalação); os itens abaixo foram conferidos por mim no texto dos PDF. Números principais coerentes entre documentos e com o `resultado_ativo.json` (7 casos do ATP, 979 A, 1200 A, 12,1 kW, 389 kg, curto, cabos). Sigilo do fabricante limpo em 04_Montadora e 07_Instalacao; padrão rack cumprido; sem "None"/"nan".

Impedem o envio:
1. Proposta P4151: 14 campos de preço "R$ ______", "A/C —", título do PDF "Proposta – Medição de Campo Elétrico e Magnético" (resto de outro modelo), "4.0 × 400 kW"; resultado mostrado é a previsão espectral (TDD 37,1 → 5,0 %, h5 4,4 % > 4 %) e o do ATP (1,13 / 1,27 %) não aparece; garante desempenho e prevê h5 acima do limite.
2. Documento ao fabricante em PT é a versão interna (cita a empresa de medição 14 vezes, "preço provisório aceito pela FRAPORT", fotos, 51 pontos de espera) e diz "a versão em inglês tem o mesmo conteúdo"; referências [4] e [5] com produto/manual de outros fabricantes de filtro ("PCSn", "AAF006"); EN com português misturado ("abertura", "dado of the projeto", "chapa"); lista diz "fornecimento Electric (não cotar)" para módulo e IHM, que são o que se pede para cotar.
3. Documento mestre: mostra "COEPOWER E-AHF/150-0.4" na p. 1 e diz que montadora e cliente trabalham sobre ele (conflito com o sigilo); "caso sem nenhum reator NÃO está neste relatório" (está: P0); caso RI "não pode ser usado" mas tem tabela e conclusão; "faixa de TDD 8 %" × 5 %; afastamentos 800/500 × 700/200 mm; "8 + 0 redundante, N+1 ativo"; "desvio máximo 35,2 % … revisar o deck" e "NÃO ROBUSTO" impressos; origem "dado do projeto"/"placa" para o que é premissa.
4. Memorial: "Situação: NÃO CONFERIDO" (motores), "disjuntor 200 A, cabo 50 mm²" e "3.673 m³/h (ΔT 10 K)" × painel adotado (sem disjuntor por módulo, 70 mm², 2498 m³/h).
5. Montagem: PE do módulo 35 mm² na lista de compra × 50 mm² no esquema e no executivo; porta traseira dupla no texto × folha única no 3D; ferragem M8 (porca flangeada × arruela cônica + porca); leito 300 mm no texto × 200 mm nos cortes; textos sobrepostos/fora da folha no 2D (folhas 1 e 5) e no esquema (folha 4).
6. Alimentador: documentos saem com 2 × 150 mm² (Iz 611 A ≥ IB 600 A, critério Iz ≥ IB); a decisão registrada do engenheiro (24/12/2026) é 2 × 185 mm² – o pedido não tem campo que fixe a seção. A DECIDIR.
7. Formatação: ponto decimal no RESUMO/Memorial/consulta; vírgula trocada em numeração e nomes ("3,1", "GB 14048,1", "49,000 BTU/h"); figura de alta frequência com 2 de 4 gráficos vazios; glifo "■"; "Motivo: Motivo:".
A decidir pelo engenheiro: nome do cliente (FRAPORT) impresso nos documentos a montadora, instaladora e fabricante; consolidado (interno) traz a comparação entre fabricantes e um preço.

## Fraport – correções da revisão e nova geração (30–31/12/2026)

Pacote novo: `AHF-1200A-380V_20261230_2132`, gerado pela tela (abrir projeto, seção mínima 185 mm², 5 casos extras, "Gerar projeto completo"); 271 arquivos, 0 reprovado, 25 atenção. Conferido no texto dos PDF/DOCX:

- Alimentador: campo novo "Seção mínima do alimentador" (pedido `alimentador_secao_min_mm2`); documentos saem com 2 × 185 mm² por fase + PE 95 mm² (Iz 673 A ≥ IB 600 A) em memória, RFQ de montagem e de instalação; leito de 300 mm por alimentador (199 mm ocupados).
- PE do ramal do módulo 50 mm² na lista de compra, no esquema e no executivo; porta traseira dupla no texto e no 3D; ferragem M8 única (arruela cônica DIN 6796 + porca sextavada).
- Memorial: selo dos motores "VERIFICADO NUMERICAMENTE – não validado em campo" (trava em `PROJETOS/FRAPORT/trava_motores.json`); "3.673 m³/h" e "NÃO CONFERIDO" não aparecem; proteção por módulo aponta para a seção 9.
- Documento mestre: sem "faixa de TDD 8 %", sem "N+1 ativo", sem referência a produto de outro fabricante; afastamento traseiro ≥ 700 mm (regra da `instalacao_regras.yaml`); caso RI com a frase "não chegou ao regime permanente … só indicativos"; ATENÇÃO no desvio de alta frequência (35,2 % máximo).
- Proposta: título do PDF correto, "4 × 400 kW", parágrafo com o resultado do ATP (THDv 8,5 → 1,1 %, corrente da rede 27,8 → 1,3 %).
- RFQ ao fabricante em PT sem "PCSn" e sem "mesmo conteúdo"; RFQ de montagem e de instalação e executivo sem o nome do fabricante nem o código do módulo.
- Vírgula decimal no RESUMO, memorial e consulta PT.

Ajustes feitos depois desta geração (entram na próxima, não estão no pacote `_2132`):
- "GB 14048.1" virava "GB 14048,1" no RESUMO (`virgula_txt`).
- Inglês: "8 mm of ar + chapa 3 mm" e duas frases sem tradução (derivação M8; indutor CC) – glossário e `dados/traducao_en.json`.
- Tela: o resumo do painel mostrava o cabo preliminar (2 × 240 mm²) como definitivo; agora diz "preliminar".

Ficam abertos: preços e "A/C" da proposta (engenheiro); nome do cliente impresso nos documentos a terceiros (a decidir); RFQ PT ao fabricante ainda cita a empresa de medição e "preço provisório"; "IHM fornecimento Electric"; figura de alta frequência com gráficos vazios; textos sobrepostos no 2D; passo de integração do ATP (REQ-SIM-055).

## Passo de integração do ATP no caso com filtro ativo (REQ-SIM-055, 31/12/2026)

Caso R da Fraport (8 módulos SiC, portadora 40 kHz), mesmo modelo e mesma medida, 0,5 s simulado:

| Passo | Tempo | DHT V (até 50ª) | DHT I rede | 5ª da corrente da rede | V 9–150 kHz | Regime |
|---|---|---|---|---|---|---|
| 0,2 µs | 665 s | 1,03 % | 1,19 % | 0,45 % | 0,44 % | sim |
| 0,5 µs | 346 s | 1,89 % | 3,18 % | 0,81 % | 5,05 % | não |
| 1 µs | 233 s | 1,73 % | 3,72 % | 2,61 % (e 3ª 2,48 %) | 8,44 % | não |

Com passo maior aparecem harmônicas que não existem (3ª, 5ª) e ruído de alta frequência 10 a 20 vezes maior; o ganho de tempo é de 2 a 3 vezes, não 5. Fica 0,2 µs. Não testado: passo menor que 0,2 µs. Esta rodada isolada deu 1,03 / 1,19 % e o pacote `_2132` 1,13 / 1,27 % no mesmo caso – diferença não investigada.

## CASAN com filtro ativo no modelo completo e nos motores (REQ-SIM-052, 31/12/2026)

- Caso: 6 x 150 A SiC, conversor chaveado e controle em MODELS (o mesmo modelo da Fraport), passo 0,2 µs, 0,5 s; campos do módulo trazidos
  do caso R da Fraport (catálogo do fabricante). Alimentador do filtro: o da Fraport, PREMISSA (a CASAN não tem projeto do painel).
  Pasta `C:/ATP/work/casan_ahf_c` (562 s). Regime: sim (corrente da rede varia 0,08 %, a do filtro 0,10 %).
- ATP, por fase A / B / C (definição da medição, até a 50ª): THDv 12,23 / 11,53 / 11,42 % -> 2,80 / 2,93 / 2,82 %; THDi da rede
  28,25 / 27,44 / 26,29 % -> 2,93 / 3,62 / 2,71 %; 5ª de corrente 467 / 460 / 459 A -> 10,8 / 10,0 / 11,5 A; 5ª de tensão 8,6 / 8,0 / 7,8 V -> 1,7 / 1,6 / 1,6 V.
- Quadro (`validacao/motores/casan_ahf_quadro.py`, só ordens características da 5ª à 49ª, média das fases):

| Motor | DHT V % | DHT I rede % | Pior ordem em V (dif. do ATP) | Pior ordem em I |
|---|---|---|---|---|
| ATP | 2,64 | 1,04 | – | – |
| Python de transitórios | 2,71 | 1,01 | 47ª, +0,047 % de V1 | 7ª, −0,051 % de I1 |
| Python por matrizes | 2,63 | 1,04 | 5ª, −0,040 % de V1 | 0,000 % |
| OpenDSS (modo harmônico) | 2,63 | 1,04 | 5ª, −0,040 % de V1 | 0,000 % |

- Os dois motores da frequência recebem as correntes da carga e do filtro do ATP: conferem a conta da rede (dois trafos separados, cabo de cada um
  por fase, capacitância da MT, 5ª/7ª/11ª de fundo na fonte de MT), não o controle. Só com o fundo, sem carga, matrizes e OpenDSS dão a mesma
  tensão na barra em módulo e ângulo nas três fases (diferença 0,00 %).
- A DHT de corrente do quadro (1,04 %) é menor que a THDi por fase (2,7 a 3,6 %) porque o quadro soma só as ordens características; o resto
  são ordens fora da série (desequilíbrio).
- NÃO feito: ATPDraw pelo F2 (pacote montado em `C:/ATP/work/casan_ahf_c/atpdraw`, desenho conferido contra o deck); comparação com medição
  (não existe medição com filtro). Python de transitórios: 4 passos sem convergir em 250 000 e corrente de pico do módulo 1 informada como
  0,5 A – não investigado. `fraport_ahf_quadro.py` passou a usar `ahf_comum.py` (mesmas funções) e NÃO foi rodado de novo (o .pl4 da Fraport
  não fica guardado no projeto).

### Complemento (31/12/2026, depois): ATPDraw pelo F2, trava e passo do Python

- ATPDraw pelo F2 (pacote `C:/ATP/work/casan_ahf_c/atpdraw/casan_c_1`, caixa "Skip 'Same node name' test" marcada): IGUAL ao ATP,
  105 canais, 500 001 pontos, maior diferença 0,00000 %.
- O quadro com filtro passa agora pela trava de confiança (`fsen.motores.comparar`, tipo `ahf`; grava `<caso>_trava.json`), por ordem e por fase.
  Com o Python de transitórios em 2 µs: BLOQUEADO (47ª de tensão, fase A, +13,8 % – 0,79 V no ATP contra 0,89 V). Com 1 µs (248 s): a diferença
  cai (pior ordem 0,033 % de V1) e o caso sai VERIFICADO NUMERICAMENTE; as ordens 13, 23, 25, 29, 31, 43 e 47 passam pelo limite absoluto
  (0,05 % da fundamental), não pelo relativo de 5 %. O padrão do caso passou a 1 µs. O limite da trava NÃO foi mexido.
- Quadro final (5ª à 49ª, média das fases): ATP 2,64 / 1,04 %; ATPDraw 2,64 / 1,04 %; Python de transitórios 2,69 / 1,00 %; matrizes 2,63 / 1,04 %;
  OpenDSS 2,63 / 1,04 % (DHT V / DHT I da rede). ATP x matrizes: pior ordem 5ª, fase B, -2,7 %.
- "Corrente de pico 0,5 A" do Python: não era defeito, é a corrente ativa pedida pela malha de Vcc; o rótulo foi corrigido. Passos sem convergir:
  13 em 500 000 (não investigado).
- O caso ficou no cadastro: `CC.rede("casan_erab_chapeco", alternativa="ahf_sic_completo")` (antes era montado por script solto).
- Também corrigido: figura de alta frequência do estudo (2 painéis vazios com inversores separados – `graf_hf` e `graf_ondas` passam a usar `_ser`);
  fator KT com 4 casas (saía "1.009" sem vírgula); frase do N+1 só quando há módulo reserva.
- NÃO feito: rodar de novo `fraport_ahf_quadro.py` depois de passar a usar `ahf_comum.py`; os casos parciais da CASAN (até a 25ª, até a 13ª, IGBT)
  com o modelo de hoje; SVG; quadro com filtro dentro do pipeline do projeto.

### Fraport: quadro com filtro refeito com as funções comuns e a trava (31/12/2026)

- `validacao/motores/fraport_ahf_quadro.py` (agora sobre `ahf_comum.py`) rodado com o caso R do projeto de 30/12 21:32
  (`C:/ATP/work/fsen_hf/AHF-1200A-380V_20261230_213241/R_1.atp`) e o resultado do ATPDraw pelo F2 (`C:/ATP/work/aud164/fraport_atpdraw2/R_1`,
  deck igual ao do projeto, só muda a linha da data). Mesmo quadro de antes: DHT V 1,13 / 1,13 / 1,16 / 1,13 / 1,13 % e DHT I da rede
  1,24 / 1,24 / 1,27 / 1,24 / 1,24 % (ATP, ATPDraw, Python de transitórios, matrizes, OpenDSS).
- Trava: VERIFICADO NUMERICAMENTE. ATP x Python de transitórios: pior 41ª, fase C, 4,8 % (limite 5 %). ATP x matrizes: 5ª, fase B, -12,8 % em
  relação ao valor da ordem, aceita pelo limite absoluto (0,015 % de V1 < 0,05 %) – a 5ª já é muito pequena com o filtro. Sem medição: não validado.
- Diferença 1,03 x 1,13 % (rodada isolada x projeto) EXPLICADA: `caso_completo` calibra a carga do motor (`z_mot_fator`, aqui 0,965) antes do caso
  com filtro; a rodada isolada chamava `rodar_caso` direto e ficava com o motor 3,6 % mais fraco (f.c.e.m. 7696 x 7976). Conferido pela diferença
  dos dois decks: só mudam a impedância e a f.c.e.m. dos 4 motores. O número do projeto (1,13 %) é o correto; não havia defeito na plataforma.
- Texto "x 240 mm²" de `painel_ativo.py:395`: é só o valor preliminar; `ativo_eletrico.py` (~552) grava por cima o cabo calculado. Não é defeito.

### Selo da conferência entre motores no projeto com filtro ativo (REQ-SIM-052, 31/12/2026)

- Achado: o memorial do filtro ativo (cap. 12) lia `trava_motores.json`, mas nada no projeto gravava esse arquivo – saía sempre NÃO CONFERIDO,
  mesmo com o caso conferido nos cinco motores por fora.
- Correção: `fsen/motores.py` ganhou `assinatura_deck`, `registrar_conferencia` e `conferencia_registrada` (pasta `dados/conferencias_motores/`).
  O quadro com filtro (`validacao/motores/ahf_comum.fechar(..., deck=)`) registra a trava pela assinatura do deck do ATP (SHA-1 sem a linha da
  data). `doc_ativo.estudo_alta_frequencia` procura a assinatura do deck que acabou de gerar e, se existir, grava `trava_motores.json` na pasta
  do projeto antes do memorial. Deck diferente em qualquer dado = sem selo (volta a NÃO CONFERIDO), de propósito.
- Registradas: Fraport caso R de 30/12 21:32 (527bb519…) e CASAN com 6 módulos (9b26ce42…), ambas VERIFICADO NUMERICAMENTE.
- Testado: leitura pelo deck que está na pasta do projeto da Fraport (acha), por um deck de outro caso (não acha) e o texto do selo.
  NÃO testado: uma geração completa do projeto pela tela com o selo saindo no memorial.
- Limite: o Python de transitórios e o ATPDraw pelo F2 ainda são montados caso a caso (scripts em `validacao/motores`); para um projeto novo
  a conferência não roda sozinha dentro do pipeline. Isso fica com o SineTransit (REQ-SIM-053) e com um montador genérico das redes de frequência.

### Artigo da CASAN: todos os casos refeitos na rede do cadastro (31/12/2026, em andamento)

- Achado: `validacao/casan_erab/artigo_casan.py` não gera hoje. Lê 13 + 15 + 4 casos de `gestao/saida/casan_erab/conf_v164` (só existem 4,
  de antes da auditoria de 29–30/12) e 8 de `nivel_v164` (faltam 4). `casan_atp.py`, que montava a rede desses casos, nem importa mais
  (`KeyError: 'fase_tr'` – o campo saiu do cadastro na auditoria). O sem filtro antigo dava 12,73 / 11,76 / 11,18 %; o do cadastro, 12,23 / 11,53 / 11,42 %.
- `validacao/casan_erab/casan_ahf_cadastro.py` (novo): 8 casos do filtro ativo no modelo completo pela alternativa `ahf_sic_completo` do cadastro,
  saída em `gestao/saida/casan_erab/nivel_cadastro`. `--ler` refaz o .json dos .pl4 já calculados.
- `validacao/casan_erab/casan_base_cadastro.py` (novo): 29 casos de base (sem filtro, passivos, sintonizados, amortecidos, híbridos e filtro ativo
  no modelo simples com 5 iterações), saída em `gestao/saida/casan_erab/base_cadastro`. Fila rodando; retoma de onde parou.
- Resultados do modelo completo (DTT A / B / C; sem filtro 12,23 / 11,53 / 11,42 %):
  SiC até a 50ª 2,80 / 2,93 / 2,82; com erro de fase maior (eta 0,80) 3,48 / 3,57 / 3,38; com erro do controle (L −20 %, TC −1 %) 3,24 / 3,36 / 3,17;
  até a 25ª 4,64 / 4,73 / 4,46 (antes 5,55 / 5,39 / 5,22 – a conclusão "perde a meta na 25ª" deixa de valer); até a 13ª 6,24 / 6,07 / 5,86.
- Linha IGBT (20 kHz, tempo morto 2 µs, filtro de saída medido na unidade de 150 A, módulos independentes, taxa 0,95): só chegou ao regime com
  0,8 s; DTT 5,34 / 5,36 / 5,08 %. O módulo injeta 46 A na 47ª e 35 A na 49ª (o SiC < 5 A): o filtro de saída medido (32,3 µF, 51 µH, 0,06 Ω)
  com a indutância da rede por módulo ressoa perto de 2,8 kHz (conta de mão), dentro da faixa compensada. Vale como SENSIBILIDADE; não se sabe
  se o equipamento real tem amortecimento ou redução nas ordens altas que o modelo não tem. Não entra no artigo como veredito.
- Erro meu corrigido no caminho: a primeira versão do script importava `casan_atp` e falhava depois de cada rodada do ATP; os resultados
  foram recuperados dos .pl4 com `--ler`, sem rodar de novo.
- FALTA: terminar as filas (igbt50_err, híbrido, 29 de base), apontar o artigo para as pastas novas, rever cada frase de conclusão com os
  números novos e gerar PT e EN.

### Artigo da CASAN gerado com todos os casos na rede do cadastro (31/12/2026, tarde)

- Investigação da linha IGBT (CASAN, 6 módulos): até a 25ª 4,26 / 4,43 / 4,07 % (cumpre); até a 50ª com o filtro de saída do SiC
  2,12 / 2,29 / 2,19 %; até a 50ª com o filtro de saída medido 5,34 / 5,36 / 5,08 %; com o controle supondo L 20 % menor 3,70 / 3,72 / 3,54 %.
  Conclusão: o modelo IGBT funciona; o que falta é o amortecimento para o filtro de saída medido (32,3 µF) quando se compensa até a 50ª.
  NÃO explicado: com o filtro de saída do SiC o IGBT deu melhor que o SiC (2,1 × 2,8 %) – conferir antes de usar. PENDENTE: amortecimento
  da linha IGBT em função do filtro de saída (ATP, ATPDraw e Python), calibrado com as medições da unidade de 150 A.
- Modelo simples do filtro ativo ("referencia", 5 iterações) NÃO converge na rede do cadastro (THDi ainda caindo: 6,56 → 4,58 %) e dá
  DTT 4,9–8,1 %. Pela regra "resultado iterativo só vale convergido", saiu do artigo; a fila desses casos (A*, E3, E10) foi interrompida.
  O artigo usa só o modelo completo. Saiu também a frase do modo resistor harmônico e a do filtro ligado sem injeção (não refeitos).
- `casan_atp.py`: `base()` monta a rede pelo cadastro (`casos_campo.rede`); `K_REDE` vazio. Voltam a rodar `casan_linkcc.py` e os scripts antigos.
- `casan_linkcc.py`: tmax 0,15 → 0,40 s. Com 0,15 s o barramento CC não chegava ao regime na rede do cadastro (pico falso em 40 Hz e
  ondulação de 42 V); com 0,40 s o pico fica em 120 Hz sem filtro (desequilíbrio medido) e 360 Hz com filtro. Frase do artigo corrigida.
- `casan_base_cadastro.py`: + D4, D5, D6 (última ordem amortecida q 5). `opcoes_casan.py` rodado com a pasta nova: só 5ª/7ª/11ª (3+1+1)
  cumpre (4,71 %; amortecida 4,77 %).
- `artigo_casan.py`: lê `base_cadastro` e `nivel_cadastro`, alternativa `ahf_sic_completo`; um `assert` impede gerar se os números mudarem
  quem cumpre a meta. Conclusões novas: AHF até a 25ª cumpre com pouca folga (4,46–4,73 %); até a 13ª não; IGBT até a 25ª 4,07–4,43 %;
  IGBT até a 50ª como sensibilidade. Gerados Artigo_CASAN_CBQEE_PT/EN (.docx e .pdf, 12 páginas) em gestao/saida/artigo_casan.
- NÃO refeito: projetos físicos citados (painéis do sintonizado e do AHF de 27/12), figura 4 com rótulo sobreposto à linha da meta.
- Limpeza do disco C: (pedido urgente do engenheiro): apagados 38 GB de .pl4/.lis/.dbg desta sessão; decks, .json e relatórios mantidos.
