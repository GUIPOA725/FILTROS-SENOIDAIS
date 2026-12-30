# Auditoria A1 – modelos no domínio do tempo (ATP e fsen/emt.py) contra a medição de campo

Data: 29/12/2026. Somente leitura. Nada foi alterado em C:\PlataformaFILTROS, C:\ATP ou G:\. O ATP não foi rodado.
Scripts e saídas das contas refeitas: `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\auditoria\A1\` (s1.py a s10.py).

Resumo em quatro frases:
- O motor em Python resolve corretamente as equações que recebe e o ATP está em regime, sem artefato até a 50ª ordem.
- O modelo da CASAN reproduz a distorção total e as ordens 5 a 13 (mediana de 7 % de erro no módulo), mas essas ordens foram ajustadas à mesma medição usada como "validação".
- Acima da 13ª, por fase, o modelo erra de 20 % a mais de 100 %, e não reproduz o desequilíbrio medido (3ª harmônica de 75 A em duas fases, corrente da fase A 10 % menor).
- A tensão fundamental do modelo está 3,3 % abaixo da medida, e a concordância ATP × Python não prova o modelo, porque os dois usam os mesmos números.

---

## (a) Achados, do mais grave ao menos grave

### 1. CRÍTICO – A "validação" da CASAN é circular nas ordens 5 a 13 e no fundo de 5ª e 7ª
- Onde: `dados/casos_campo/casan_erab_chapeco.yaml` (bloco `calibracao_atp`: `fase_tr`, `v_fundo`, `C_mt_nf`, `ldc_pct`); `fsen/estudo_calibracao.py:76` (`thevenin`) e `:106` (`thevenin_para_modelo`); `fsen/atp_ativo.py:201` e `:617`; `validacao/motores/casan_emt.py` (variáveis `_bt`, `TR`, `CB`, `BR`).
- O que está errado: a impedância da rede por fase (multiplicadores 1,25 / 1,127 / 1,04 sobre trafo e cabos) e a 5ª e 7ª de fundo (1,85 % e 1,55 %, com ângulo) saem da própria medição (diferença entre a etapa de 2 e a de 3 inversores). Depois o modelo é comparado com a etapa de 3 inversores da mesma medição. O indutor CC (3 %) também foi escolhido por "reproduzir I5 e THDi medidos".
- Prova: refiz o Thévenin pelo .pkl (131 capturas com 2 inversores, 58 com 3): L = 27 / 24 / 23 µH nas fases A / B / C em h5 a h13. O modelo usa 27,1 / 24,9 / 23,4 µH. A placa dá 21,9 µH (2 × 1000 kVA, 5,89 %, cabos do PTW, 80 MVA). O acerto de V5 a V13 é consequência do ajuste.
- O que ainda vale como prova independente: as ordens acima da 13ª, a forma de onda, a 3ª harmônica e o desequilíbrio. É onde o modelo falha (achado 2).
- Fonte técnica: separação entre dados de calibração e de validação – prática geral de validação de modelo (de memória, não conferido em norma).
- Correção: declarar no relatório que 5ª a 13ª e o fundo são calibrados. Validar com dado que não entrou no ajuste: a etapa de 2 inversores rodada no ATP com os mesmos parâmetros, a medição no inversor de 500 cv (`inversor_500cv.pkl`), ou a ondulação do barramento CC.

### 2. CRÍTICO – Por ordem e por fase o modelo não reproduz a medição acima da 13ª
- Onde: `C:/ATP/work/cabo_nativo/vf_cn.pl4` contra `validacao/casan_erab/_dados/dj_geral_casan.pkl`.
- Prova (ATP ÷ medido, 3 fases × ordens características; fasor médio de 58 capturas):

| Faixa | Grandeza | Erro de módulo (mín a máx) | Mediana | Dentro de ±10 % | Erro vetorial mediano | Erro de fase (mediana / máx) |
|---|---|---|---|---|---|---|
| 5ª a 13ª | V | −8 a +33 % | 7 % | 8 de 12 | 14 % | 6° / 13° |
| 5ª a 13ª | I | −6 a +35 % | 7 % | 8 de 12 | 11 % | 5° / 13° |
| 17ª a 25ª | V | −24 a +65 % | 26 % | 3 de 12 | 34 % | 12° / 27° |
| 17ª a 25ª | I | −22 a +78 % | 21 % | 3 de 12 | 39 % | 10° / 33° |
| 29ª a 49ª | V | −59 a +463 % | 68 % | 1 de 24 | 101 % | 21° / 159° |
| 29ª a 49ª | I | −60 a +126 % | 44 % | 3 de 24 | 79 % | 30° / 86° |

- Exemplos na fase A: I7 106 A contra 84,5 medido (+25 %); I13 59,2 contra 43,9 (+35 %); I19 24,6 contra 17,2 (+44 %); I25 12,9 contra 7,3 (+77 %); I47 3,5 contra 8,7 (−60 %). V43 3,9 V contra 1,4 V (+169 %).
- A dispersão da própria medição é de 0,5 a 3 % nessas ordens, portanto os desvios não são ruído.
- A distorção total esconde isso, porque os erros se compensam: THDv A / B / C = 12,74 / 12,02 / 11,38 % no ATP contra 12,16 / 10,97 / 10,81 % medido; THDi = 25,98 / 27,20 / 27,08 % contra 27,70 / 26,70 / 25,35 %.
- A média das três fases usada em `comparar_pl4` (`fsen/emt.py:364`) e em `quadro.py` (função `media`) esconde o erro por fase.
- Causa física mais provável: ver achado 3 (desequilíbrio) para as ordens baixas e médias; para 2 a 3 kHz, a ressonância criada pela capacitância de MT de 200 nF (PREMISSA ajustada) e o amortecimento Rp = 40·X.
- Fonte técnica: IEC 61000-4-7 (janela de 12 ciclos em 60 Hz; de memória, não conferido).
- Correção: critério de aceite por ordem e por fase, com erro vetorial, e não por distorção total nem média das fases.

### 3. CRÍTICO – O desequilíbrio medido não está no modelo; foi "absorvido" numa impedância por fase sem base física
- Onde: `fase_tr` no .yaml; fontes de MT equilibradas em `vf_cn.atp` (cartões 14SRCA/B/C, 19258,146 V nas três fases) e em `casan_emt.py` (`_bt`, 316,80067 nas três fases).
- Prova:
  - Corrente fundamental medida A / B / C = 1710 / 1807 / 1888 A (sequência negativa 4,7 %). No ATP: 1871 / 1835 / 1859 A (1,15 %). A fase A é a menor na medição e a maior no modelo.
  - 3ª harmônica medida: 3 / 75 / 76 A, com B e C em oposição (corrente entre as fases B e C). No ATP: 19 / 3 / 22 A. A 9ª (7 / 18 / 21 A) e a 15ª (5 / 10 / 14 A) seguem o mesmo padrão e também não aparecem.
  - Tensão fundamental medida: 221,0 / 224,4 / 224,2 V com 3 inversores e 224,3 / 226,9 / 226,7 V com 2. A fase A é 2,5 a 3,4 V menor nas duas etapas, ou seja, o desequilíbrio vem da fonte e não da carga.
  - A proporção das correntes (0,91 : 0,96 : 1) é igual nas duas etapas.
- Causa mais provável: desequilíbrio de tensão da rede (cerca de 0,5 % de sequência negativa), que num retificador a diodo gera desequilíbrio de corrente de vários por cento e harmônicas não características (3ª, 9ª). Alternativa a descartar: erro de ganho da sonda de corrente da fase A.
- Um trafo seco não tem dispersão 20 % diferente entre fases, e o mesmo fator foi aplicado aos cabos. O ajuste acerta V/I por fase em h5 a h13 pelo motivo errado.
- Como testar: pôr a tensão medida por fase na fonte (módulo e ângulo), voltar `fase_tr` a um valor único e ver se I1, a 3ª e as diferenças por fase aparecem. Conferir a sonda com a medição no inversor de 500 cv.
- Fonte técnica: harmônicas não características de retificador sob desequilíbrio – Arrillaga/Watson, Power System Harmonics (de memória, não conferido).

### 4. ALTO – Tensão fundamental do modelo 3,3 % abaixo da medida; o tap de −4,85 % não está modelado
- Onde: `vf_cn.atp` (fonte 19258,146 V = 388 V na BT a vazio; relação 23,1 kV / 219,39 V); `casan_emt.py` (`_bt`); .yaml `rede.V: 388.0` e `tap_pct: -4.85`.
- Prova: V1 na barra no ATP = 215,0 / 215,9 / 216,5 V (média 215,8). Medido com 3 inversores = 221,0 / 224,4 / 224,2 V (média 223,2). O próprio arquivo `casan_onda_espectro.dados` traz 223,18 contra 215,79.
- Os 388 V são a tensão medida sob carga e foram usados como tensão a vazio. Extrapolando a medição das duas etapas, a tensão a vazio é cerca de 402 V (232 V fase-neutro); o tap de −4,85 % dá 399 V.
- Efeito: corrente fundamental 3 % maior (1855 A contra 1801 A de sequência positiva) e porcentagens infladas. Em volts a soma das harmônicas quase coincide (27,4 V no ATP contra 27,0 V medido na fase A); a diferença de THDv em % vem em boa parte da fundamental errada.
- Também: as impedâncias foram multiplicadas por (388/380)² = 1,0425, sem justificativa escrita.
- Correção: tensão a vazio pelo tap (ou pela extrapolação das duas etapas) e conferir V1 e I1 antes de comparar harmônicas.

### 5. ALTO – Fraport: rede de MT quase infinita (100 GVA), sem fundo e sem desequilíbrio; não é o lado da segurança para a tensão
- Onde: `validacao/motores/fraport_emt.py` (bloco "Rede de MT", 1,9044e-4 Ω e 5,05 µH na MT); `vf_f.atp` linha 144.
- Prova: ATP dá THDv 8,48 %, THDi 27,9 %, I5 25,4 %, V1 215,3 V, 1601 kW. Com curto real de 13,8 kV (por exemplo 200 MVA) a impedância vista da barra sobe cerca de 0,7 mΩ sobre 4,3 mΩ do trafo, ou seja, da ordem de +15 % na tensão harmônica (estimativa minha, não simulada).
- Não há medição. Indutor CC de 3 %, capacitor CC de 16 mF, RFI de 3 µF e Rp = 40·X são PREMISSA; o Rp veio do ajuste da CASAN.
- Fonte técnica: IEEE 519 (avaliação no ponto de acoplamento com a relação Isc/IL; de memória, não conferido).
- Correção: usar o nível de curto da concessionária, incluir fundo e desequilíbrio como casos de sensibilidade, e tratar o resultado como estimativa de projeto com faixa, não como valor validado.

### 6. ALTO – A concordância ATP × Python não é prova independente
- Onde: `fsen/emt.py:1` ("segunda opinião independente do ATP"); `casan_emt.py` e `fraport_emt.py` ("Mesmos dados de entrada do caso do ATP").
- Prova: os scripts trazem os números do deck com 10 a 12 algarismos (7443.2456, 0.44335208, 60.6577765894e-6, 1.94778745). Mesma topologia, mesmo PWM (portadoras e ângulos), mesmas premissas. O acordo é de 0,0 a 1 % (V5 17,80 contra 17,80 V; I5 469,96 contra 469,49 A, em `casan_onda_espectro.dados`).
- O que de fato é independente: o método numérico (matriz nodal própria, interpolação na comutação), a implementação do PWM (TACS × `CargaPWM`) e a do trafo saturável. O acordo prova que não há erro de montagem do deck nem de integração. Não prova topologia, parâmetros nem premissas.
- Diferenças que encontrei entre os dois: capacitância na barra da Fraport 11 nF no Python contra 37 nF + 9 nF por inversor no ATP; na CASAN falta no Python o 18 nF na ponta do inversor; capacitâncias do cabo do motor só no ATP. Sem efeito até a 50ª.
- Correção: trocar o texto para "verificação numérica cruzada". Independência real exige o Python montado da placa e do catálogo, sem ler valores do deck.

### 7. MÉDIO – Oscilação de 50 a 500 kHz na tensão da barra do ATP da CASAN e comparação de onda sem filtro
- Onde: `vf_cn.pl4`, canal V:BUSA; `validacao/motores/casan_onda_espectro.py` (função `ciclo`, `np.interp` direto na saída de 1 µs).
- Prova: salto de até 79,9 V entre amostras de 1 µs; 12,3 V eficazes em 50 a 150 kHz e 8,0 V em 150 a 500 kHz; raias em 75 a 78 kHz. Na Fraport: 5,6 V de salto e 0,2 V na mesma faixa.
- Interpretação: ressonância entre o RFI de 3 µF (PREMISSA) e a indutância dos cabos, amortecida só por 0,01 Ω, com resistência dos cabos constante (`k_pel = 0`). É do modelo, não do método, mas não tem respaldo na medição, que só enxerga até 15 kHz.
- Efeito: nenhum até a 50ª. Contamina o "desvio da onda" do ATP (8,3 a 9,9 %) em relação ao do Python (5,5 a 7,8 %), porque a medição tem 512 pontos por ciclo e o ATP é interpolado sem filtro.
- Fonte técnica: IEC 60287-1-1 para a resistência com a frequência (citada no código, `atp_ativo.py:1704`; não conferi a norma).
- Correção: filtrar o ATP na banda do analisador antes de comparar a onda; ativar o efeito pelicular nos cabos também no caso sem filtro.

### 8. MÉDIO – Faixa de 2 a 9 kHz e inter-harmônicas subestimadas
- Prova: tensão em 3 a 9 kHz, fase A: 2,35 V no ATP contra 5,85 V medido (mediana). Inter-harmônicas até 3 kHz: 0,53 V contra 1,93 V.
- Causa provável: o motor do modelo gira a exatos 60 Hz (fem em 376,991 rad/s), sincronizado com a rede; no campo a bomba opera em outra frequência. Chaves ideais, sem tempo morto.
- Efeito: qualquer conclusão sobre ressonância de 2 a 3 kHz ou sobre o filtro ativo nessa faixa depende de `C_mt_nf` = 200 nF, que o próprio .yaml registra como não distinguível pela medição até a 50ª.

### 9. MÉDIO – Fonte de corrente dependente do passo anterior: erro de 1ª ordem
- Onde: `fsen/emt.py:27` (`CargaPWM.__call__`), `:62` (`Nucleo.__call__`), `:208` (uso de `x` do passo anterior).
- Prova: teste meu com carga de potência constante e ondulação de 2 kHz num circuito L-C: erro de corrente 202 / 113 / 24 A para passo de 20 / 10 / 2 µs (cai com o passo, e não com o quadrado). Elementos lineares caem com o quadrado.
- Nos casos reais o efeito é pequeno (capacitor CC de 15,8 mF, passo de 2 µs): o acordo com o ATP é de até 1 % até a 50ª.
- Correção: documentar a ordem do método e manter teste de convergência com o passo (1, 2, 4 µs) em cada caso.

### 10. BAIXO – Texto do código diferente do que ele faz
- `fsen/emt.py:3-5` diz "dois meios-passos de Euler implícito (CDA)". O código (`:251-289`) faz interpolação até o instante da troca e um passo curto de Euler de 0,05·dt. Funciona, mas a descrição está errada.
- `casan_emt.py` chama os parâmetros de "calibrados" sem dizer que o alvo é a medição com que depois se compara.
- .yaml: `validacao` lista só THDv, V5, I5 e THDi, que são as grandezas ajustadas.

---

## (b) Conferido e achado correto

| Item | Prova |
|---|---|
| Integração trapezoidal (R-L) | Erro 6,3e-3 / 1,6e-3 / 4,1e-4 A para 100 / 50 / 25 µs: 2ª ordem |
| R-L-C com fonte suave | Erro 11,6 / 2,9 / 0,72 V para 20 / 10 / 5 µs: 2ª ordem |
| Comutação de diodo (meia onda R-L) | Ângulo de extinção 217,30° contra 217,24° analítico (10 µs); erro de corrente 9e-5 A; sem corrente negativa além de 1e-5 A |
| Ponte de 6 pulsos | Harmônicas iguais em 20 / 10 / 5 µs (h5 159,94 / 159,95 / 159,95 A); 0 passos sem convergir |
| Trafo Dyn (`trafo_dyn`) | A vazio 219,390 V e +30°; curto trifásico 50 653 A contra 50 660 A; carga só na fase A: 219,25 A contra 219,25 A |
| Regime no ATP | Janelas de 0,1 s (0,1–0,2 / 0,2–0,3 / 0,3–0,4 s): V5 19,06 / 19,06 / 19,07 V; I5 460,58 / 460,60 / 460,89 A; tensão CC média por ciclo estável em ±0,5 V. Fraport igual |
| Passo e janela | Passo 0,2 µs, saída 1 µs, janela de 0,2 s = 12 ciclos exatos; medição com 512 pontos por ciclo sincronizados (6144 = 12 ciclos). Sem vazamento espectral |
| Thévenin medido | Minha conta independente dá 27 / 24 / 23 µH; o cálculo da plataforma está certo como conta |
| Potência | Medido 1178 kW e 260 kvar; ATP 1174 kW e 250 kvar |
| Ordens 5 e 11 | I5 +1,7 / +4,7 / +6,0 %; fase dentro de 5° |

Atenção: a segunda linha do meu primeiro teste R-L-C (degrau em t = 0) deu erro de 1ª ordem. É da descontinuidade da fonte no instante inicial, não do método; os casos reais sobem a tensão em rampa (`partida`).

---

## (c) Não verificado

- Não rodei `casan_emt.py` nem `fraport_emt.py` (passam do limite de 1 min). Os números do Python vêm de `casan_onda_espectro.dados`, tomado como dado.
- Etapa de 2 inversores no modelo: não existe caso do ATP gravado e eu não podia rodar. É o teste que falta para o achado 1.
- Fase A com corrente menor: não distingui desequilíbrio real de erro de sonda. Falta cruzar com `inversor_500cv.pkl` ou com a potência do medidor da concessionária.
- Impedância na fundamental pelo método das duas etapas: depende do giro de fase da barra entre as etapas, que a medição não dá (com 0° sai 4 µH, com −1° sai 23 µH). Só as harmônicas são confiáveis.
- Normas e livros: não li nenhum agora. Tudo o que citei (IEEE 519, IEC 61000-4-7, IEC 60287-1-1, IEEE C57.110, CIGRE, Arrillaga) está "de memória, não conferido". Em particular não conferi se Rp = 40·X está na faixa do modelo CIGRE de trafo (lembro de Rp da ordem de 20·X para 1 MVA) nem a citação "CIGRE TB 577" de `atp_ativo.py:1786`.
- Indutor e capacitor CC do CFW-11 e do VACON: sem dado do fabricante, como o próprio .yaml registra.
- Capacitância de MT de 200 nF: sem dado da concessionária.
- Curva de saturação e perdas a vazio dos trafos (1,3 % e 1,55 W/kVA): PREMISSA; efeito não testado.

---

## (d) Parecer

Os modelos no tempo podem ser usados hoje, com restrições.

Pode:
- Usar o motor Python e o ATP como ferramentas de cálculo: a parte numérica está correta e em regime.
- Usar o caso CASAN para distorção total de tensão e corrente e para as ordens 5 a 13 na média das fases, declarando que são grandezas calibradas na própria medição.

Não pode, sem corrigir antes:
- Chamar o caso CASAN de "validado contra a medição" sem ressalva (achado 1).
- Dimensionar por ordem individual acima da 13ª, ou por fase, com base nele (achado 2). Isso afeta o filtro ativo (corrente por ordem) e qualquer conclusão sobre 2 a 3 kHz.
- Usar a concordância ATP × Python como argumento de validade do modelo (achado 6).
- Entregar a Fraport como valor único: é estimativa de projeto sobre premissas, com rede infinita não conservadora para a tensão (achado 5). Precisa de faixa (curto real, fundo, desequilíbrio, indutor CC).

Ordem de correção sugerida:
1. Tensão a vazio pelo tap e tensão desequilibrada medida na fonte; `fase_tr` único (achados 3 e 4).
2. Rodar a etapa de 2 inversores com os mesmos parâmetros e comparar por ordem e por fase (achado 1).
3. Critério de aceite por ordem e fase com erro vetorial (achado 2).
4. Fraport com curto real e casos de sensibilidade (achado 5).

## Origem dos parâmetros (pergunta 1)

| Parâmetro | CASAN | Fraport |
|---|---|---|
| Trafo: potência, tensões, Z % | Placa / PTW (1000 kVA, 1,03 % e 5,89 %) | Placa (2000 kVA, 6 %; R 0,888 %, X 5,932 %) |
| Multiplicador por fase 1,25 / 1,127 / 1,04 | AJUSTADO à medição | não há |
| Fator (388/380)² nas impedâncias | sem fonte | não há |
| Tensão da fonte | 388 V medidos sob carga, usados como a vazio (erro) | nominal 13,8 kV |
| Tap −4,85 % | no .yaml, não modelado | não modelado |
| Curto da MT | PTW (2000 A, X/R 8) | PREMISSA 100 GVA |
| 5ª e 7ª de fundo | AJUSTADO à medição | não há |
| Capacitância de MT 200 nF | PREMISSA AJUSTADA (faixa 2–3 kHz) | não há |
| Cabos (R, L) | PTW / comprimento por GPS, vezes o multiplicador por fase | catálogo (2 × 240 mm², 30 m) |
| Efeito pelicular nos cabos | não aplicado (R constante) | célula R-L ajustada à IEC 60287-1-1 |
| Rp do trafo = 40·X | PREMISSA AJUSTADA | PREMISSA herdada da CASAN |
| Núcleo (1,3 %, 1,55 W/kVA, curva B-H) | PREMISSA | PREMISSA |
| Capacitâncias (barra, MT–BT, RFI 3 µF + 0,1 µF) | PREMISSA | PREMISSA |
| Indutor CC 3 % | PREMISSA escolhida pela medição | PREMISSA |
| Capacitor CC | PREMISSA (similar ABB), não identificável | PREMISSA |
| Chaveamento | catálogo WEG, 2 kHz | 3,6 kHz (fonte não verificada) |
| Motor (R-L + fem), carga | ajustado para dar a potência medida (1178 kW) | projeto, 4 × 400 kW |
| Amortecedor dos diodos, Ron | PREMISSA | PREMISSA |
