# Base do modelo ATP do filtro ativo (AHF) e do SVG – o que é, de onde vem, o que falta e como auditar

Plataforma FSEN v1.64.0 – 29/12/2026. Vale para o nível **completo** (`fsen/atp_ahf_models.py`). O nível **referência calculada**
continua disponível e é descrito no fim. Rede e cargas: `fsen/atp_ativo.py`.

**Situação: conferido em simulação, sem validação de campo.** Só passa a "igual ao de campo" depois de comparar com a medição de um
filtro em operação.

## 1. O que é simulado

| Parte | Representação | Ferramenta no ATP |
|---|---|---|
| Rede de MT, transformadores | Scc e capacitância da MT; cada transformador separado: componente saturável pronto do ATP (ligação, magnetização, capacitâncias) ou ramo R-L da placa | TRANSFORMER saturável ou ramos RLC |
| Inversores da carga | um circuito por inversor: reator, EMC, diodos, barramento CC, ponte 2 níveis, cabo em células, motor com fcem | ramos, diodos (tipo 11), TACS |
| Ponte do filtro | 3 níveis, três chaves por fase (+, ponto médio, −) com resistência própria; 2 níveis é opção | chaves tipo 13 |
| Barramento CC do filtro | dois capacitores, equalização, pré-carga | ramos, chave de tempo |
| Saída do filtro | LCL com amortecimento, alimentador até a barra | ramos RLC |
| Controle do filtro | digital, calculado só nos instantes de amostragem | MODELS |

Os módulos em paralelo podem entrar um a um (`grupos` = nº de módulos, com um alimentador por painel) ou agrupados. O agrupamento só foi aceito depois
de comparado com os módulos separados (seção 5B); com IGBT e controle independente usar os módulos separados.

Por que cada modelo é adequado, com norma e literatura: `dados/fundamentacao_modelos.yaml` (PDF por `python -m fsen.fundamentacao`).

## 2. Controle, passo a passo

1. **Fundamental e harmônicas:** DFT deslizante de um ciclo, por ordem, da corrente do TC e da tensão da barra.
2. **Ordens:** 6k ± 1 até o limite do equipamento. A 3ª e as triplas ficam fora por padrão (motivo na seção 6).
3. **Atraso digital:** a tensão calculada na amostra n é aplicada de n+1 a n+2. A referência é calculada para n+2 e a corrente medida é
   comparada com a referência que valia para o mesmo instante. Sobra o erro de fase residual `eta_comp` (PREMISSA).
4. **Barramento CC:** PI com banda de 15 Hz e amortecimento 0,7, da planta C·dV/dt = 1,5·Vp·Ip/Vcc. A tensão passa antes por uma
   média de 1/6 de ciclo: sem ela, a ondulação de 360 Hz vira 5ª e 7ª na referência.
5. **Reativo (SVG):** compensa o reativo da carga (Q = 0 na rede), injeta um valor fixo, ou os dois.
6. **Limites:** corrente por ordem (curva do fabricante), corrente total em 98 % da nominal e pico. Com reativo e harmônicas juntos,
   o reativo tem prioridade e as harmônicas ficam com o que sobra: √(Inom² − Iq²) (PREMISSA; há fabricante com prioridade ajustável).
7. **3 fases 3 fios:** referência sem sequência zero; o ponto médio não é ligado ao neutro.
8. **Malha de corrente e PWM:** tensão da barra + L·Δi/Ts + Kp·erro, com Kp = k·L/Ts, que acompanha o nº de módulos; portadoras empilhadas, injeção de sequência zero na modulação.
9. **Tempo morto e condução:** erro médio de tensão ΔV = (Vcc/2)·t_morto·(1 − compensação)·fs + V_condução, com o sinal da corrente.

## 3. De onde vem cada valor

| Grandeza | Valor padrão | Fonte |
|---|---|---|
| Nº de níveis, IGBT CoePower | 3 (NPC) | fabricante |
| Nº de níveis, SiC | 3 | PREMISSA (decisão de projeto 29/12/2026; pergunta B5 do RFQ) |
| Frequência de chaveamento | catálogo do módulo (20 kHz IGBT, 40 kHz SiC) | catálogo quando informado; senão PREMISSA |
| Nº de ordens simultâneas, CoePower IGBT | 10 por módulo; **desligado nos casos da seção 4** (16 ordens) | AHF User Manual 2504 V1.2, p. 123 e 137 |
| Limite em frequência | por fabricante; desligado, salvo nos casos 25ª e 13ª | ex.: GRIDCON ACF, folheto F0327500 |
| Redução de corrente por ordem | por fabricante; desligada nos casos da seção 4 | ex.: Danfoss AAF 007, AQ448528300938en, tab. 3 |
| Resistor próprio por chave | 1 mΩ | exigência do ATP: Aredes et al., IPST 2003; valor é PREMISSA |
| C / L2 / Rd por módulo de 150 A, IGBT CoePower | 32,3 µF / 51 µH / 0,06 Ω | **medido** (seção 5A) |
| L1 por módulo de 150 A | 250 µH | PREMISSA (não dá para medir por fora) |
| C / Rd / L2, SiC e demais fabricantes | 10 µF / 0,7 Ω / 50 µH | PREMISSA |
| Capacitor CC por módulo | 4700 µF | PREMISSA |
| Tensão do barramento CC, IGBT CoePower | 738 V | **medido** (IHM a 141 A); no SiC do mesmo fabricante é PREMISSA; demais, 750 V PREMISSA |
| Queda residual por fase (tempo morto não compensado + condução), CoePower | 1,4 V | **calibrada** na bancada (seção 5A); no SiC é PREMISSA |
| Tempo morto e queda, demais fabricantes | 2,0 µs (IGBT) ou 0,5 µs (SiC), 80 % compensado; 1,5 V | PREMISSA |
| k da malha de corrente (Kp = k·L/Ts) | 0,25 (erro segue z² − z + k; instável acima de 1) | PREMISSA |
| Banda da malha CC, fator de pico | 15 Hz, 2,0 | PREMISSA |
| Erros do controle: indutância suposta, relação do TC | 0 e 0; sensibilidade com −20 % e −1 % | PREMISSA |
| Resistência entre ponte e filtro de saída | 1 mΩ (evita nó flutuante no ATP) | exigência numérica |
| Erro de fase residual (`eta_comp`) | 95 % na maior ordem (2,9°) | PREMISSA |

Conferência de ordem de grandeza: a ressonância do LCL adotado é 1/(2π·√(L1∥L2·C)) = 7,8 kHz, acima de 1,5 vez a maior ordem
compensada (3 kHz), critério de Hou et al., 2014 (doi 10.5755/j01.eee.20.5.3910). Com o C medido no IGBT a mesma conta (L1 PREMISSA)
dá 4,3 kHz, logo abaixo do critério: a folga para compensar até a 50ª é menor do que a premissa antiga indicava.

Fontes completas, com a indicação do que foi lido inteiro e do que foi só resumo:
`gestao/analises/2026-12-29_pesquisa_AHF_fabricantes_e_literatura.md` e `2026-12-24_ATP_SiC_AHF_literatura.md`.

## 4. Resultados de referência (para repetir)

Simulação. A rede da CASAN sem filtro foi comparada com medição (DTT dentro de 0,5 ponto percentual, `dados/casos_campo/`);
o filtro não.

| Caso | THDv (%) | THDi da rede (%) | Corrente do filtro / nominal (A) |
|---|---|---|---|
| CASAN sem filtro | 11,4–13,0 | 26,3–27,4 | – |
| CASAN AHF IGBT 20 kHz, até a 50ª | 3,5–3,6 | 1,3–2,0 | 803 / 900 |
| CASAN AHF SiC 40 kHz, até a 50ª | 3,8–3,9 | 1,3–2,0 | 810 / 900 |
| CASAN AHF SiC, até a 25ª | 5,2–5,4 | 2,0–2,7 | 804 / 900 |
| CASAN AHF SiC, até a 13ª | 6,2–6,7 | 3,5–3,8 | 842 / 900 |
| CASAN AHF SiC, até a 50ª, fase 11,5° | 4,4–4,5 | 1,6–2,3 | 812 / 900 |
| CASAN híbrido (5ª, 7ª, passa-alta 11ª + 2 módulos até a 13ª) | 3,8–4,1 | 8,4–8,6 | 295 / 300 (no limite) |
| CASAN SVG 4 módulos, reativo + harmônicas | 3,6–4,3 | 8,1–8,6 | 590 / 600 (no limite) |
| Fraport, reator 3 % (R), sem → com | 8,3 → 1,0 | 27,4 → 1,3 | 915 / 1200 |
| Fraport, linha IGBT (RI) | 8,3 → 0,9 | 27,1 → 1,1 | precisa 914 / 1200 |
| Fraport, trafo Z − 10 % (Rz) | 7,6 → 0,8 | 27,8 → 1,3 | precisa 911 / 1200 |
| Fraport, com fundo de tensão da rede (Rh) | 13,7 → 7,7 | 25,1 → 1,4 | precisa 834 / 1200 |
| Fraport sem reator (P0) | 9,8 → 6,0 | 33,8 → 20,6 | 1189 / 1200 (satura; precisa 1715) |

O caso Rh mostra um limite do método: com o TC na carga o filtro cancela a corrente da carga, não a distorção de tensão que já vem
da concessionária.

## 5. Conferências feitas

- **Curto na ponte:** nenhuma amostra gravada com corrente de chave acima de 20 kA depois da correção dos diodos de pré-carga (o arquivo
  guarda 1 a cada 5 passos).
- **Balanço de energia:** fecha no caso do SVG (1,71 kW absorvidos, 1,61 kW de perdas calculadas). No AHF de 6 módulos sobravam 1,6 de
  6,7 kW, atribuídos aos amortecedores e às resistências dos capacitores, sem conferência.
- **Regime:** a plataforma compara os últimos 6 ciclos com os 6 anteriores (corrente da rede e do filtro ≤ 1,5 %, DHT da corrente ≤ 0,3
  ponto). Se não passar em 0,5 s, repete com 0,8 s; se ainda não passar, avisa que o caso não vale.
- **Medida:** média quadrática de 6 janelas de 2 ciclos (12 ciclos, o tempo da IEC 61000-4-7). Não faz o agrupamento da norma, então as
  inter-harmônicas ficam fora da DTT informada.
- **Ponto médio e modulação:** o desequilíbrio entre as metades do barramento e o tempo com modulação saturada saem em cada caso.
- **Limite de corrente:** na Fraport sem reator, o filtro satura em 1189 de 1200 A quando precisaria de 1715 A, e a distorção sobe.
- **Limite com reativo:** com 4 módulos, reativo e harmônicas juntos, a corrente do filtro fica em 590 de 600 A nas três fases.
- **SVG, valor fixo:** pedido 300 kvar, injetado 295 kvar. **SVG automático:** reativo da rede de 252 para −1 kvar.
- **Rede no ATPDraw:** cada desenho é comparado com o arquivo que rodou, componente a componente, e verificado contra nós encostados.

## 5A. Conferência com a unidade real (CoePower AHF/150-0.4-D, IGBT, 3 fases 3 fios)

Medições próprias: bancada de 30/09/2024 (mala Conprove nas entradas de TC, 1 A de fundamental + 7 A de 5ª) e Ecoplan, abril de 2025
(Dranetz no ramal do filtro e no trafo, 512 amostras por ciclo). Scripts em `validacao/coepower_150a`; dados brutos fora do repositório.

| Grandeza | Medido | Modelo | Situação |
|---|---|---|---|
| Capacitor e indutor do lado da rede | 32,3 µF e 51 µH (filtro parado, I/V por ordem, 48 pontos) | adotados | medido |
| Barramento CC a 141 A | 738,1 V | 738 V | medido |
| Ponto médio, "Neu Fluc." da IHM | −9,1 V a 141 A | oscila de −11 a +11 V, média −0,3 V | mesma ordem; a IHM não define a grandeza |
| 5ª entregue / injetada, 7 A | 94 a 97 % (A e C), 82 a 88 % (B) | 84 % antes, 95 % depois de calibrar | calibrado com um parâmetro |
| 5ª nas duas sequências | segue as duas | não simulado na sequência inversa | – |
| Perda | 2,98 kW a 141 A, 3,2 % (1° de erro no TC = 1,6 kW) | não representada | catálogo: ≤ 3 % |
| Fundamental em modo reativo | 138 a 144 A | 144 A (valor pedido) | – |
| Corrente de 3 a 9 kHz, a 144 A | 6 a 7 A | 0,2 A | **não fecha** |

- **A emissão de alta frequência do filtro real é muito maior que a do modelo.** O espectro medido é largo, com máximo entre 4 e 6,5 kHz, perto
  da ressonância do LCL. Trocar L1 (150 µH), k (0,6) ou a frequência (10 kHz) não reproduziu. Não usar este modelo para afirmar a emissão de
  2 a 9 kHz do filtro; usar medição.
- O chaveamento de 20 kHz fica acima da faixa do Dranetz (15,4 kHz): não foi conferido.
- **O pico da alta frequência muda com a corrente:** perto de 4 kHz com 27 A (modo harmônicas) e de 6 kHz com 142 A (modo reativo)
  (`linha_tempo.py`). HIPÓTESE, não comprovada: ressonância do LCL com L1 caindo por saturação do núcleo. Com C = 32,3 µF, L2 = 51 µH e trafo
  de 1000 kVA Z 5 % (19 µH), 4 kHz corresponde a L1 perto de 160 µH, contra 250 µH da PREMISSA.
- **11ª ordem:** no modo harmônicas ela ficou maior no trafo com o filtro ligado (2,5 A) do que logo após parar (0,5 A).
- A calibração da queda não é única: k = 0,5 com a premissa antiga também aproxima (92 %). A bancada usou 5 % da corrente nominal.
- **Efeito no trafo (Ecoplan):** TCs do filtro (600/5 A) e um Dranetz na saída do disjuntor geral, no barramento inteiro de cada fase
  (foto de 03/04/2025), medindo carga + filtro; o outro Dranetz só no filtro; banco de capacitores desligado.
  No modo harmônicas a 5ª no trafo caiu de 18,7 para 4,0 A em um minuto (ao ligar, 15:06 → 15:07) e subiu de 3,4 para 9,1 A ao parar
  (15:34 → 15:35). A carga oscila muito (informação do engenheiro; a 5ª dela varia de 9 a 17 A em segundos), então a redução vale como ordem
  de grandeza, não como número.
- **Ponto aberto:** nas três manobras de liga/desliga com registro por minuto e potência parecida, o reativo do trafo mudou 45 a 54 kvar contra
  90 a 93 kvar do filtro (razão 0,48 a 0,59). A oscilação da carga pode explicar, mas a repetição não foi explicada. Não afeta a calibração,
  que usa só medições no próprio filtro.
- **O que a medição cobre para o IGBT (31/12/2026):** os arquivos lidos vão de 03 a 13/04/2025: cerca de 198 h em modo reativo e só
  28 min em modo harmônicas (09/04, 15:06 a 15:34; o medidor do ramal do filtro pegou os 3 últimos minutos e 7 capturas de onda).
  Nesse trecho o filtro injetou só 5ª (22,6 A), 7ª (10,5 A) e 11ª (5,2 A); da 13ª à 49ª ficou entre 0,3 e 1,2 A por ordem, o mesmo
  piso do modo reativo. **Não há medição do IGBT compensando acima da 11ª:** amortecimento e ganho nas ordens altas seguem PREMISSA.
- **A corrente de 3 a 9 kHz é emissão do conversor, não absorção:** com a ponte parada (09/04, 14:04) o ramal tinha 0,1 A de 5 a 7 kHz
  e a barra 0,2 V; em operação a 144 A, 4,6 a 5,2 A e 1,3 a 1,6 V. No modo harmônicas (27 A) o máximo desce para 3 a 4 kHz (3,5 a 4,1 A).
  O modelo dá 0,1 a 0,2 A mesmo sem amortecimento ativo (os casos `m_lcl*` rodaram com `g_amort_s` = 0). Ou seja, na faixa da
  ressonância do filtro de saída o equipamento real é menos amortecido que o modelo – o modelo é otimista ali.
- **5ª da carga sobe com o filtro ligado:** o filtro injetava 23 A de 5ª com 3,4 A no trafo (15:34); um minuto depois de parar o trafo
  tinha 9,1 A. A carga oscila, então é indício e não número; é o comportamento esperado de retificador sem reator diante de filtro
  ativo em paralelo (mesma condição do reator ≥ 3 % adotada na Fraport).
- **Medição de base, antes do filtro (11 a 14/11/2024, mesmo trafo de 1000 kVA, registro de 10 min):** carga sem filtro com 5ª de 10 a 13 A, 7ª de 7 a 9 A, 11ª de 7 a 15 A e 13ª de 8 a 13 A, para 200 a 280 A de fundamental. Em abril de 2025, com o filtro só em reativo, a 5ª e a 7ª do trafo são as mesmas (10 a 11 A e 7 A); a 11ª e a 13ª caíram para 2 a 4 A, sinal de que a composição da carga mudou entre as duas campanhas. Em modo harmônicas o filtro injetou 22,6 A de 5ª e o trafo ficou com 4,5 A: a carga passou a puxar perto do dobro da 5ª que puxa sem filtro. Não existe outra medição do filtro além de 03 a 13/04/2025 e da bancada de 30/09/2024 (procurado em todos os drives em 31/12/2026).
- **O pico de ressonância do módulo real muda com a corrente (24 capturas de onda):** tirando os múltiplos de 60 Hz, a corrente espalhada do ramal tem o pico em 3,75 kHz com o filtro sem carga (10 capturas), 4,75 kHz perto de 100 A (1 captura) e 6,25 kHz a 144 A (13 capturas). O modelo, com L1 250 µH (PREMISSA), L2 51 µH e C 32,3 µF (medidos) e o trafo de 1000 kVA a 5 %, dá 3,8 kHz: fecha com o equipamento sem carga. A 144 A o pico pede uma indutância equivalente 2,8 vezes menor. HIPÓTESE (sem dado do fabricante): os indutores perdem indutância com a corrente; se L1 e L2 caem juntos, valem cerca de 0,23 do valor de pequeno sinal na corrente nominal. O modelo usa indutância constante. Caso de sensibilidade na CASAN: `igbt50_sat` em `validacao/casan_erab/casan_ahf_cadastro.py`. Resultado (31/12/2026, regime atingido): DTT 2,50/2,58/2,46 % contra 5,34/5,36/5,08 % com a indutância de pequeno sinal e 2,80/2,93/2,82 % do SiC; corrente por módulo 115 a 119 A contra 137 a 145 A. Ou seja, o resultado ruim do IGBT até a 50ª vinha da indutância de pequeno sinal usada em plena carga, e não do controle. Vale como sensibilidade enquanto a curva de indutância × corrente for hipótese.
- **O que passa para o SiC:** tensão CC e queda residual, como PREMISSA (mesma rede e mesmo fabricante). O filtro de saída não passa: a 40 kHz
  tende a ser menor. O caso `sic50_lclmed` mede a sensibilidade.

## 6. O que apareceu de errado e foi corrigido (29/12/2026)

- Diodos de pré-carga com nó comum: curto de um passo e cerca de 100 kW de perda falsa.
- 3ª harmônica compensada: realimentava a oscilação do barramento CC dos inversores (≈ 126 Hz, vista como ≈ 66 e ≈ 186 Hz no lado CA).
- Malha de corrente comparando instantes diferentes: amplificava a faixa de 2 kHz (banda de 2,0–2,5 kHz de 4,9 para 11,2 V).
- **Revisão independente (outro modelo de IA, 29/12/2026):** a simulação parava em 0,20 s, com a corrente do filtro ainda subindo; Kp fixo,
  sem escala pelo nº de módulos; ondulação de 360 Hz na malha do barramento CC. Os três foram corrigidos e todos os casos refeitos.
- Limite de corrente total sem o reativo: com reativo e harmônicas juntos o filtro poderia passar da nominal.

## 7. Limites do modelo

- **Perda das chaves** não é representada por inteiro: usar a perda do catálogo no projeto térmico.
- **Tempo morto** é valor médio, não a comutação real; o diodo ideal do ATP leva um passo para conduzir.
- **Tecnologia SiC × IGBT:** os dois usam o mesmo filtro de saída (PREMISSA). No SiC a 40 kHz o real tende a ser menor.
- **THDi de 1 a 2 %** é otimista (o controle conhece a indutância exata, TC ideal, rede em 60 Hz exatos): fabricantes declaram tipicamente < 5 % e sem garantia. Usar o valor do fabricante como garantia.
- **Interferência eletromagnética** (acima de cerca de 150 kHz) está fora: passo de 0,2 µs e capacitâncias parasitas por premissa.
- **Sem conferência ainda:** 4 fios, malha fechada (TC do lado da rede), banda larga, grupos intercalados e 2 níveis.

## 8. Como auditar

1. **Mesma rede no ATPDraw:** abrir o `.xml` da pasta `ATPDraw` do estudo no ATPDraw 7, marcar "Skip 'Same node name' test" (aba Simulation,
   a cada abertura), apertar F2 e comparar o `.pl4` pelo botão da plataforma. Se perguntar "Same name on different nodes", não aceitar: junta as fases (KILL 64).
2. **Ler e mudar o controle:** no ATPDraw, selecionar o bloco CONTROLE MODELS, Ctrl+G, abrir o item MOD. Os parâmetros ficam juntos no bloco CONST, comentados.
3. **Repetir os casos:** `gestao/validacao/fraport_nivel_completo.py` e `validacao/casan_erab/casan_ahf.py`.
4. **Impedância da rede:** varredura no ATP × cálculo analítico, no relatório de cada estudo.
5. **Completar a validação em campo** (parcial, seção 5A): com o filtro em operação, medir tensão e corrente da rede, da carga e do filtro (formas de onda), filtro
   desligado e ligado na mesma carga. Comparar DTT, THDi por ordem, corrente do filtro e a faixa de 2 a 9 kHz.

## 9. O que pedir ao fabricante para trocar premissa por dado

LCL por módulo; capacitor e tensão do barramento CC; níveis do conversor SiC; frequência de amostragem; tempo morto; curva de corrente
por ordem; nº de ordens; prioridade entre reativo e harmônicas; efeito do modo de detecção de ressonância.

## 10. Nível "referência calculada"

Conversor como fonte de tensão PWM com referência calculada fora do ATP e repetida até convergir (carga ↔ filtro). Representa um filtro
com fase e corrente limitadas, sem a dinâmica do controle: serve para comparar alternativas rápido. **Não é limite superior de
desempenho:** na CASAN dá 4,3–4,5 % até a 50ª, contra 3,8–3,9 % do modelo completo, e 7,2–7,6 % até a 25ª, contra 5,2–5,4 %. A ordem
entre os casos é a mesma. A causa da diferença não está demonstrada.

## 5B. Módulos em paralelo (v1.64.0)

| | Linha IGBT | Linha SiC |
|---|---|---|
| TC | um jogo, secundário em série por todos os módulos e gabinetes (AHF 2603 V1.5.3 Fig. 4-6 e pág. 151; e-mail técnico 22/12/2026) | só no módulo mestre, lado da rede (e-mail do fabricante, 29/12/2026) |
| Lado do TC com vários módulos | carga: recomendado (pág. 151). Rede: o manual pede 2º jogo em oposição; o e-mail de 22/12/2026 diz que um jogo basta e dispensa o 2º no SVG. Conflito só no AHF com TC na rede | rede |
| Comunicação | RS485 entre módulos e IHM, 19200 bit/s por padrão (V1.5.3 pág. 152, 154 e 267; até 8 módulos) | CAN entre módulos; RS485/Ethernet para supervisão (brochura SiC pág. 9-10) |
| No modelo (`paralelo`) | `independente`: cada módulo calcula a carga como rede + nº de módulos × a própria corrente | `mestre_can`: todos usam a corrente do mestre |

- DEDUÇÃO: a 19200 bit/s um byte leva cerca de 0,5 ms, dez períodos de 20 kHz. A RS485 não serve para dividir a corrente nem sincronizar o PWM.
- PREMISSAS: portadoras sem sincronismo entre módulos, com defasagem fixa e irregular; o conteúdo das mensagens CAN não é publicado e o
  atraso dela não está no modelo; módulos iguais, sem tolerância de indutor nem de TC.
- `tc_lado = carga`: cada módulo lê a corrente da carga direto do TC, sem estimar a dos vizinhos (é a ligação recomendada na linha IGBT).
- Entre gabinetes: IHM mestre-escravo por Modbus TCP ou RTU, até cerca de 50 m (e-mail técnico 22/12/2026).
- **Caso de campo do fabricante** (V1.5.3 pág. 179-180, Fig. 6-32 a 6-34): 5 módulos IGBT de 100 A, TC 2000:5 no lado da carga, 3ª, 5ª, 7ª, 9ª e
  11ª a 100 %, com reativo. THDi da rede de 20,1-20,7 % para 5,4-5,9 %; THDv A/B/C de 3,3/3,9/3,6 % para 4,4/4,0/3,3 %. Cada módulo ficou entre
  70 e 87 A, menos a fase B do 2º (12,3 A na tela, sem explicação). A carga subiu de 415-437 A para 567-585 A entre as duas telas, então serve
  só como ordem de grandeza. Mostra vários módulos operando, com ordens até a 11ª; não informa nada acima de 2 kHz.
- **Divisão de corrente com TC na rede e módulos independentes:** referência = rede/n + corrente do próprio módulo. Com taxa de 100 % a diferença
  entre módulos não volta a zero. No caso igbt50_ind_ga (CASAN, 0,8 s) a 5ª ficou entre 103 e 130 A por módulo e não houve regime; no caso
  `ideal`, 112 a 116 A. É coerente com o manual, que pede 2º jogo de TC, TC na carga ou taxa menor. Modelo: `taxa_comp` 0,95 (PREMISSA).
- `ideal` (soma exata das correntes, portadoras intercaladas) fica só como comparação.

## 5C. Fraport com os 8 módulos separados (29/12/2026)

| Caso | THDv sem → com (%) | THDi sem → com (%) | Corrente do filtro (A de 1200) |
|---|---|---|---|
| Principal: reator CC 3 %, SiC 40 kHz | 8,2 → 0,8 | 27,4 → 1,0 | 898 |
| Módulos IGBT no lugar de SiC | 8,2 → 1,6 | 27,5 → 1,7 | 910 |
| Trafo com Z 10 % menor | 7,6 → 0,7 | 28,2 → 0,9 | 895 |
| Tensão da concessionária já distorcida | 13,6 → 7,8 | 24,6 → 1,3 | 825 |
| Inversores sem reator | 9,8 → 6,0 | 33,8 → 20,9 | 1167 |

Todos em regime. O módulo IGBT usa a linha do mesmo fabricante; o fundo distorcido é o caso extremo da plataforma.
