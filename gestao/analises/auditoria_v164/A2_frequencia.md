# Auditoria A2 – grupo da FREQUÊNCIA (Python, OpenDSS, leitura do PTW HI_WAVE)

Data: 29/12/2026. Somente leitura na plataforma. Scripts e saídas do auditor: `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\auditoria\A2\` (a1.py a a5.py; cópias dos .dss em `A2\dss\`).
OpenDSS usado: 11.0.0.1 (py_dss_interface 2.3.0). Nenhum PTW, ATP ou ATPDraw foi executado.

Resumo em uma frase: a conta está certa (rede fiel ao PTW, unidades e bases corretas, OpenDSS usado conforme o manual), mas o que ela prova é pouco: os três "motores" da frequência resolvem a mesma rede linear, e contra a medição o modelo falha na 7ª ordem (-35 a -43 %) e subestima a impedância acima da 11ª (7 a 14 %); isso fica escondido porque a aprovação contra a medição usa só a distorção total.

---

## (a) Achados, do mais grave ao menos grave

### 1. CRÍTICO – Contra a medição o modelo falha por ordem; a aprovação só olha a distorção total
- Onde: `fsen/motores.py:350-393` (comparar: medição só por DHT, limite 10 %); `validacao/motores/quadro.py:60-61` (medição comparada só com o ATP); `validacao/motores/redes.py:90-94` (tabela medido × simulado sem critério de aprovação).
- Prova (a3.py: corrente medida das 58 capturas com 3 inversores como fonte, rede do PTW, R fixo; tensão fase-neutro em V, fases A/B/C):

| Ordem | Medido | Calculado | Calc./medido |
|---|---|---|---|
| 5ª | 19,33 / 18,22 / 17,99 | 19,16 / 19,10 / 19,04 | 0,99 / 1,05 / 1,06 |
| 7ª | 8,76 / 9,50 / 9,59 | 5,00 / 6,19 / 6,21 | 0,57 / 0,65 / 0,65 |
| 11ª | 9,20 / 7,46 / 6,93 | 8,21 / 7,41 / 6,69 | 0,89 / 0,99 / 0,96 |
| 13ª | 5,76 / 6,68 / 6,68 | 4,82 / 6,14 / 6,34 | 0,84 / 0,92 / 0,95 |
| 29ª | 4,28 / 1,65 / 1,63 | 3,56 / 2,04 / 1,46 | 0,83 / 1,24 / 0,90 |
| 41ª | 4,06 / 0,67 / 0,64 | 3,19 / 1,16 / 0,73 | 0,79 / 1,73 / 1,14 |
| 47ª | 4,65 / 1,43 / 0,93 | 3,56 / 1,23 / 0,50 | 0,76 / 0,87 / 0,54 |

  DHT medido 12,15 / 10,94 / 10,80 %; calculado 10,92 / 10,69 / 10,56 % (fase A: -10,1 %, já no limite de 10 %; a média passa).
- Causa mais provável da 7ª: distorção de fundo da média tensão, que o modelo não tem. Regressão V = V_fundo - Z·I nas 189 capturas (a4.py, dois patamares de carga: 130 capturas com ~1175 A e 58 com ~1730 A): na 7ª, Z ajustado = 59,7 mΩ ∠86,6° (modelo 59,2 mΩ) e fundo = 3,5 V (1,6 % de V1). Ou seja, a impedância está certa e faltam 1,6 % de 7ª que vêm da rede.
- Na 5ª o acerto (0,99 a 1,06) é provavelmente compensação de erros: a mesma regressão dá Z = 49,0 mΩ ∠78° (modelo 42,3 mΩ) e fundo de 4,0 V (1,8 %) em oposição. Ressalva: a regressão tem só dois patamares de carga, em horários diferentes; é indicativa, não prova.
- Consequência para estudo: filtro passivo sintonizado em 4,9 absorve também a 5ª de fundo da rede; sem o fundo no modelo, a corrente do filtro e a tensão final de 5ª e 7ª ficam subestimadas.
- Fonte: medição `dj_geral_casan.pkl`; IEC 61000-3-6 e CIGRE tratam a distorção de fundo como parcela do estudo (de memória, não conferido agora).
- Correção: (i) incluir fonte de tensão harmônica de fundo na MT (5ª e 7ª, valor medido com carga reduzida ou planejamento da concessionária); (ii) comparar com a medição ordem a ordem e por fase (5, 7, 11, 13 no mínimo), não só por DHT; (iii) reprovar quando uma ordem principal sair do limite.

### 2. ALTO – Impedância harmônica subestimada e ângulo errado com "R fixo"
- Onde: `fsen/motores.py:79-82` (R fixo como padrão), `fsen/opendss_nativo.py:91-92`.
- Prova (a3.py, a4.py, a5.py): impedância aparente medida da sequência dominante × modelo:

| Ordem | Medida (regressão) | Modelo R fixo | Modelo P = 0,05 |
|---|---|---|---|
| 11ª | 106,3 mΩ ∠82,3° | 93,1 mΩ ∠88,9° | 93,3 mΩ ∠86,0° |
| 13ª | 122,0 mΩ ∠83,1° | 110,0 mΩ ∠89,1° | 110,3 mΩ ∠85,7° |
| 17ª | 155,4 mΩ ∠82,7° | 143,8 mΩ ∠89,3° | 144,3 mΩ ∠84,9° |
| 25ª | 224,1 mΩ ∠82,8° | 211,4 mΩ ∠89,5° | 212,9 mΩ ∠83,3° |

  Módulo 6 a 14 % abaixo do medido em todas as ordens ≥ 11 (a rede real tem mais impedância que a entrada do PTW: curto de 2000 A em 23,1 kV e trafos de 5,89 %). O ângulo medido (~82 a 83°) mostra resistência crescente com a frequência; o "R fixo" dá 89° (amortecimento quase nulo, pessimista em ressonância com filtro e otimista em perdas). O modo corrigido (P = 0,05) acerta o ângulo na 25ª, mas não o módulo.
- Fonte: manual do HI_WAVE, cap. 1 ("R is resistance, which never changes") – lido agora; é regra do programa, não recomendação física. Grady 2012, eq. 5.4 – lido agora.
- Correção: usar o R corrigido como padrão em estudo real e deixar "R fixo" só para reproduzir o PTW; calibrar o equivalente da rede (curto da concessionária e Z dos trafos) com a impedância medida.

### 3. ALTO – Dois modelos diferentes de resistência do trafo na mesma plataforma, nenhum calibrado
- Onde: CASAN `fsen/motores.py:84-91` e `opendss_nativo.py:105-106` (série, R·(1+P·h²), P = 0,05); Fraport `validacao/motores/quadro.py:81`, `redes.py:153`, `opendss_nativo.py:127-128` (resistor de 40·X em paralelo).
- Prova (a5.py, trafo 2000 kVA da Fraport): o paralelo de 40·X equivale a P ≈ 0,16 nas ordens baixas (fora da faixa 0,01 a 0,10 de Grady) e reduz o módulo: |Z| paralelo / |Z| série(P = 0,05) = 0,96 na 11ª, 0,83 na 25ª, 0,60 na 49ª; ângulo de 57,7° na 25ª. Na CASAN a medição dá ~83° na 25ª, coerente com P ≈ 0,05 e não com esse amortecimento.
- Consequência: na Fraport as tensões de ordem alta podem estar subestimadas (até ~17 % na 25ª e ~40 % na 49ª em relação ao modelo usado na CASAN). O acordo ATP × Python × OpenDSS da Fraport não detecta isso, porque os três usam o mesmo resistor.
- Fonte: Grady 2012, eq. 5.4 e faixa de P (lido agora). Modelo CIGRE de trafo com Rp ≈ 10·X·tanψ, que daria ~34·X para 2 MVA: de memória, não conferido.
- Correção: um só modelo em toda a plataforma, com o valor declarado como PREMISSA e faixa de sensibilidade (por exemplo P de 0,01 a 0,10) impressa no resultado; calibrar onde houver medição.

### 4. ALTO – Fraport: rede de MT quase infinita (100 GVA) no grupo da frequência
- Onde: `validacao/motores/quadro.py:79`, `redes.py:152` (scc_mva=1e5). Está declarado como PREMISSA em `fraport_emt.py:31`.
- Efeito: toda tensão harmônica fica subestimada pela parcela da concessionária que falta. Referência de ordem de grandeza: na CASAN a concessionária responde por 23 % da impedância no CCM (1,98 de 8,46 mΩ a 60 Hz, a1.py). Para a Fraport o valor real não é conhecido: não verificado.
- Correção: pedir o nível de curto à concessionária; até lá, rodar com faixa (mínimo e máximo plausíveis) e mostrar os dois resultados.

### 5. ALTO – Python × OpenDSS (classe Rede) não é conferência independente, mas conta como "dois motores"
- Onde: `fsen/motores.py:132-154, 193-210` e `:379-380` (EXIGE satisfeito com 2 motores no grupo); `quadro.py:84-89`.
- Prova: os dois recebem a mesma lista de ramos R-L-C por fase, as mesmas correntes e o mesmo R(h) já calculado pelo Python; o OpenDSS faz só `solve mode=direct` numa frequência. A diferença gravada é 3·10⁻¹⁰ % (Fraport) e 10⁻⁸ % (CASAN): isso prova apenas que duas rotinas de álgebra linear resolvem a mesma matriz. Não confere topologia, parâmetros, conversão pu→Ω, derivação, modelo de frequência nem corrente. Na Fraport o grupo da frequência inteiro é esse par, e a corrente vem do próprio ATP.
- O que é de fato independente: (i) OpenDSS nativo em ABC (`opendss_nativo.script`) × Python por sequências: confere conversão de bases, derivação, Fortescue e sequência zero (0,02 %); (ii) PTW × Python: confere a montagem da rede (ver item 6). Nenhum dos dois confere os dados de entrada nem a realidade.
- Correção: não contar Rede.python × Rede.opendss como segundo motor; exigir o OpenDSS nativo (script trifásico) ou o PTW; declarar no quadro "mesma rede e mesma corrente".

### 6. MÉDIO – A comparação com o PTW valida a reprodução do PTW, não o estudo
- Prova: PTW × Python no CCM: -0,56 % no DHT sem filtro (pior ordem -0,66 %), -2,4 % na 5ª com filtros. Mas o estudo do PTW: (i) injeta as ordens múltiplas de 3 como sequência zero (regra do programa, manual cap. 1), e a medição mostra a 3ª com 44,9 A de sequência positiva, 42,1 A de negativa e só 0,5 A de zero (a3.py); (ii) usa todos os ângulos em 0°; (iii) R fixo; (iv) sem distorção de fundo. O DHT do PTW (11,73 %) próximo do medido (11,8 %) não é validação: com a corrente medida a mesma rede dá 10,6 a 10,9 %.
- Resíduo sistemático de -0,5 a -0,7 % entre Python e PTW em todas as ordens: causa não identificada (não verificado).
- O PTW relata ressonância paralela na ordem 31,4 em BUS CELESC (38,4 pu) no caso sem filtro e sem capacitor; o valor coincide com a reatância da própria fonte nessa ordem (1,24 × 31,4 = 38,9 pu); parece artefato do relatório. Não verificado.

### 7. MÉDIO – Acima da ~29ª ordem o modelo não representa a fase A medida
- Prova: fase A medida com 4,1 a 4,7 V nas ordens 29, 35, 41, 47 contra 0,6 a 1,7 V nas fases B e C; corrente de sequência zero medida de 0,8 a 1,9 A nessas ordens; a primeira captura registra oscilação em 3540 Hz. O modelo não tem capacitância nenhuma (c1 = c0 = 0, sem cabos de MT, sem filtros de entrada dos inversores).
- Causa provável: ressonância ou ruído de alta frequência numa fase, ou erro do canal A. Não verificado (faltaria examinar as formas de onda capturadas e a faixa de resposta dos sensores).
- Correção: declarar faixa de validade do grupo da frequência (até a 25ª) enquanto não houver capacitâncias no modelo.

### 8. MÉDIO – Ligação BUS-0008 – BUS-0009 presumida por heurística
- Onde: `fsen/motores.py:279-297` (liga barras "de mesma tensão e mesma distorção", tolerâncias 0,011 V e 0,00015 %).
- Conferido: neste caso a ligação existe no relatório (dispositivo "QTA", de BUS-0008 a BUS-0009, 1905,92 A, no quadro TOTAL CURRENT DISTORTION do HW_CASE1.RPT). Mas o código não a lê: adivinha. Em outra rede, duas barras sem ligação com tensões iguais seriam unidas.
- Também presumido: uma única derivação para todos os trafos (`:252-253`, k = max); com derivações diferentes o resultado sai errado sem aviso.
- Correção: ler os dispositivos do quadro de correntes do HW_CASE1.RPT; erro quando as derivações forem diferentes.

### 9. BAIXO – Fluxo de potência do OpenDSS com parcelas espúrias
- `opendss_nativo.py:73, 146`: as fontes HARM (amps=1, espectro sem a ordem 1) injetam 1 A a 0° na fundamental durante o `Solve` (medido: Isource.inv_1_harm_a = 1,0 A). Erro de 0,16 % na corrente, em sequência zero.
- `opendss_nativo.py:128`: o "trafo só resistivo" conduz 1,74 A no primário e dissipa 2,06 kW na fundamental, de 19,5 kW de perdas totais informadas na Fraport (10,6 % das "perdas em cabos e trafo" são fictícias).
- Correção: incluir a ordem 1 com 0 % no espectro HARM ou zerar amps no fluxo; descontar ou declarar a perda do resistor.

### 10. BAIXO – Efeito pelicular do cabo
- `fsen/motores.py:37-46, 88` e chamada em `:265`: usa como R' a resistência em corrente alternada a 60 Hz impressa pelo PTW (não a de corrente contínua); erro de 1,2 % no 185 mm². Proximidade não incluída (declarado no código), embora haja 5 e 6 cabos por fase. Fator de R calculado: 1,70 na 11ª, 2,42 na 25ª, 3,28 na 49ª (185 mm²). Peso no resultado: pequeno (cabo é ~11 % do R total a 60 Hz).
- As fórmulas por trechos (xs ≤ 2,8; ≤ 3,8; > 3,8) conferem com a IEC 60287-1-1 de memória, não conferido no texto da norma.

### 11. BAIXO – Itens de código
- `opendss_nativo.py:83`: ramo sem `fases` usa `scantype=pos sequence=pos` para todas as ordens não múltiplas de 3 (a 5ª sairia como positiva). Não é usado hoje (só `redes.py:67`, com `fases`). Pela documentação do OpenDSS, scantype mantém a sequência indicada no modo harmônico; com Z1 = Z2 o módulo não muda, só o ângulo após o trafo.
- `opendss_nativo.py:186-188`: V e DHT só da fase A × √3.
- `opendss_nativo.py:178`: não confere `solution.converged` após o `Solve`.
- `motores.py:250`: 60 Hz e 0,38 kV fixos; `:227`: nome do cabo cortado em 14 caracteres ("CABO BT - QTA0" para QTA01 e QTA02).
- `motores.py:27-28`: os limites de 5 % e 10 % são critério próprio (está declarado); a analogia com a IEC 61000-4-7 é de exatidão de instrumento, não de modelo.

---

## (b) Conferido e correto, com prova

1. Rede montada × relatório do PTW (a1.py): 7 cabos, 2 trafos, concessionária, 3 filtros conferidos linha a linha com HW_INPUT.RPT.
   - Curto: 2000 A em 23,1 kV = 80,0 MVA → 1,2497 pu em 100 MVA; X/R 8 → 0,155 + j1,240 pu (igual ao relatório). Referido a 380 V com a derivação de -4,85 % (×1,1045): 0,247 + j1,978 mΩ.
   - Impedância no CCM à mão, 60 Hz: fonte + (TR-01 + cabos) ∥ (TR-02 + cabos) + cabo do CCM = 1,81 + j8,46 mΩ; o código dá 1,82 + j8,46 mΩ.
   - Tensão no CCM à mão: vazio 380/0,9515 = 399,4 V; com 1203,2 kW e 274,2 kvar: queda em fase 11,65 V e em quadratura 25,0 V → 386,9 V ∠-33,59°. PTW: 386,94 V ∠-33,59°.
   - 5ª no PTW: 33,695 V / √3 / 457,1 A = 42,56 mΩ; Python 42,33 mΩ (-0,54 %).
   - Número de condutores em paralelo: 0,0991 Ω/km × 10 m / 5 = 0,198 mΩ = 0,1373 pu, igual ao PTW.
   - Filtros: 180 kvar em 600 V → 1326,3 µF (igual ao PTW); sintonia 4,9 deduzida de VL/VC na 5ª (96,929/93,072 → 4,8995), coerente com R = 0,0041 Ω do relatório (ordem 5 daria 0,0040); estrela sem corrente nas múltiplas de 3 no relatório, logo neutro isolado.
   - Inversores e motores fora do cálculo: correto, o PTW mostra corrente harmônica 0,000 A neles.
2. Unidades e bases: pu → Ω, V fase-fase × fase-neutro (√3 em `casan_ptw_hiwave.py:26` e `rodar`), pico × eficaz (`quadro.py:83`, `sequencias.fasores`), % do espectro × 1 A. Nenhum erro encontrado.
3. `fsen/sequencias.py`: matriz de Fortescue correta; fasor eficaz com referência cosseno; referência de fase por captura (rotação de h × ângulo de VA) correta; coerência entre capturas 0,99 a 1,00 (exceto corrente de 3ª na fase A: 0,77). Sequência zero: trafo triângulo-estrela aterrada fechando à terra pelo Z0 no lado de baixa, concessionária e MT fora, filtro sem neutro fora: correto.
4. OpenDSS conforme a documentação lida agora (opendss.epri.com: Harmonic Flow Analysis; páginas Xg/Line; propriedades do Vsource; nota do XRConst): `Solve` antes de `Solve mode=harmonics`; rg = xg = 0 para não ajustar o retorno pela terra; c1 = c0 = 0; trafo delta/estrela aterrada, LeadLag=Lag, taps=(0,9515; 1); XRConst padrão (R fixo); capacitor em estrela com neutro comum isolado por 1 MΩ; fontes por fase com espectro e ângulo.
5. Os cinco .dss abrem e rodam (cópia em pasta do auditor): convergem, sem mensagem de erro. Observação: `redirect` grava os CSV de exportação na pasta do arquivo.
6. "Trafo só resistivo em paralelo": numericamente equivale a um resistor em paralelo com R + jX do trafo, nas sequências positiva e zero. Varredura no OpenDSS: 21,19 mΩ na 5ª; analítico 21,18 mΩ. O OpenDSS aceitou %LoadLoss = 237,28 (118,64 % por enrolamento). Como artifício é aceitável; o que não se sustenta é o valor (item 3) e a perda fictícia (item 9).
7. Citação de Grady conferida: eq. 5.4, R_k = R_DC·(1 + k²·P), P de 0,01 a 0,10. O contexto no livro é aquecimento do trafo, não propagação harmônica.

## (c) Não verificado

- `fsen/motores_desenho.py` e `fsen/ptw_desenho.py`: não revisados (prioridade ao cálculo).
- IEEE 519, IEC 61000-3-6, IEEE 399/3002.8, IEC 60287-1-1, IEEE C57.110 e brochuras CIGRE: nenhum texto lido agora; o que cito deles está marcado "de memória". A plataforma, no grupo da frequência, afirma aplicar só IEC 60287-1-1 (pelicular, sem proximidade) e Grady; não aplica modelo de carga, motor, capacitância de cabo nem concessionária dependente da frequência.
- Regra do OpenDSS de multiplicar o ângulo da fonte pela ordem: não achei na documentação; só comprovada indiretamente pelo acordo de 0,02 % com o Python.
- Fluxo fundamental OpenDSS × PTW: a plataforma não compara (o OpenDSS usa a corrente medida, o PTW a carga de projeto); conferi apenas o PTW à mão.
- Curto real da concessionária e Z real dos trafos da CASAN e da Fraport: sem documento.
- Fase A acima da 29ª ordem e ressonância em 3,5 kHz: não examinei as formas de onda.
- Distorção de fundo: estimada por regressão com dois patamares; faltaria medição com os inversores desligados.

## (d) Parecer

O grupo da frequência pode ser usado hoje como conferência numérica (a álgebra, as bases e a leitura do PTW estão corretas), mas não como validação de estudo. Para estudo real, com restrições:

1. Não liberar resultado por ordem (5ª, 7ª) nem dimensionar filtro passivo sem a distorção de fundo da MT no modelo.
2. Usar o R corrigido como padrão e declarar o resultado com faixa de P; unificar o modelo do trafo entre os casos.
3. Faixa de validade: até a 25ª ordem enquanto não houver capacitâncias.
4. Fraport: resultado condicionado ao curto real da concessionária; hoje é limite inferior da distorção.
5. O selo "CONFERIDO" do quadro não deve contar Python × OpenDSS da mesma rede como dois motores, e a medição tem de ser comparada por ordem e por fase.
