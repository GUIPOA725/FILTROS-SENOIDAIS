# Auditoria A3 – modelos de filtro ativo (AHF) e SVG no ATP – Plataforma FSEN

Data: 29/12/2026. Auditor independente (3 de 5). Somente leitura: nada foi alterado em C:\PlataformaFILTROS, C:\ATP nem no Drive; o ATP não foi rodado.
Scripts e saídas desta auditoria: `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\auditoria\A3\`
(`pl4.py`, `ordem.py`, `picos.py`, `modulos.py`, `sat.py`, `reg.py`, `conv.py`, `med1.py`, `med2.py`, `malha.py`, `dim.py`).

Método: reli os arquivos `.pl4` e `.atp` gravados dos casos (janela de 12 ciclos, 5 Hz de resolução, separando múltiplos de 60 Hz do que fica entre eles), refiz as contas da medição do módulo de 150 A a partir dos `.pkl` brutos e li o código que gera o caso e o controle.

Resumo em uma frase: o caso principal da Fraport (8 módulos SiC, reator de 3 %) está em regime e é coerente por dentro, mas o desempenho previsto depende de premissas sem fonte (amortecimento ativo, LCL do SiC, lógica de paralelo), a tabela de resultados de referência da CASAN no documento-base vem de rodadas antigas e fora de regime, e a medição do módulo real não comprova o desempenho em harmônicas.

---

## (a) Achados, do mais grave ao menos grave

### A1 – CRÍTICO – Tabela de referência da CASAN no documento-base vem de rodadas de 0,2 s, fora de regime e anteriores às correções
- Onde: `gestao/analises/BASE_MODELO_AHF_SVG.md` linhas 76-85 (seção 4) e linha 153 ("Os três foram corrigidos e todos os casos refeitos").
- O que está errado: as linhas CASAN da seção 4 batem com os arquivos de `gestao/saida/casan_erab/nivel_completo/` (`c_sel_v3`, `f_sic50`, `f_sic25`, `f_sic13`, `f_sic_eta80`, `f_hibrido`, `svg_lim`), gerados entre 08:16 e 09:48 com Tmax = 0,2 s (linha 6 de cada `.atp`), sem conferência de regime (`regime: None` nos JSON) e antes da adoção do LCL medido. É exatamente a condição que a seção 6 declara errada.
- Prova (reproduzida de `f_sic50_1.pl4`, `reg.py`): corrente do filtro em janelas sucessivas de 2 ciclos = 409,5 → 712,9 → 793,0 → 814,0 A (ainda subindo 2,6 % por janela no fim); corrente ativa do barramento CC oscilando de −24 a +54 A (a ondulação de 360 Hz que o documento diz ter corrigido).
- Os casos refeitos com 0,5–0,8 s (`nivel_v164/`) dão outros números:

| Caso | Documento (seção 4) | Refeito (JSON em `nivel_v164`) |
|---|---|---|
| IGBT até a 50ª | THDv 3,5–3,6 %; THDi 1,3–2,0 % | `igbt50` (LCL medido, sem amortecimento): 9,6–10,2 % / 3,9–4,1 %; `igbt50_ga`: 3,8–4,0 / 1,9–2,4; `igbt50_ind95` (módulos independentes, taxa 0,95): 5,1–5,5 / 4,5–4,9 |
| SiC até a 50ª | 3,8–3,9 / 1,3–2,0 | `sic50`: 3,3–3,4 / 1,7–2,2; `sic50_can_ga`: 2,8–3,0 / 2,1–2,5; `sic50_lclmed`: 11,6–12,6 / 4,7–4,9 |

- SVG (`svg_fixo`, `svg_auto`, `svg_lim`) e híbrido (`f_hibrido`) não têm nenhuma rodada posterior: os números de SVG e híbrido do documento são só os de 0,2 s. "Todos os casos refeitos" não se sustenta.
- Correção: refazer todos os casos da seção 4 com o código atual, gravar no JSON a versão, o Tmax e o resultado do regime, e gerar a tabela do documento a partir dos JSON (não à mão). Até lá, marcar a seção 4 (linhas CASAN) como desatualizada. Os modelos de SVG ficam sem nenhum resultado em regime.

### A2 – CRÍTICO – O resultado depende de um amortecimento ativo que é PREMISSA; sem ele o modelo com o LCL medido oscila e a conferência de regime diz "ok"
- Onde: `fsen/atp_ahf_models.py` linhas 219 e 444-448 (resistor virtual `Gam`); `fsen/ativo.py` linha 228 (`atp_g_amort_s = 0.25`, PREMISSA); `fsen/atp_ativo.py` linha 161 (padrão 0 na `RedeHF`) e linha 1744; `regime()` linhas 926-951.
- Prova (`picos.py` em `nivel_v164/igbt50_1.pl4`, LCL medido, sem amortecimento, 0,8 s): fora dos múltiplos de 60 Hz, entre 2 e 3 kHz, a corrente do filtro tem 173 A ef. (raias em 2085, 2205, 2445 e 2565 Hz), a tensão da barra 40,8 V (10,9 % da fundamental) e a carga 136 A. É oscilação sustentada rede–LCL–inversores. O JSON do caso traz `regime ok: True` e THDv 9,6–10,2 %.
- Com `Gam` 0,15 / 0,25 / 0,40 S a DTT cai para 4,0–4,2 / 3,8–4,0 / 3,5–3,7 %. Com o mesmo LCL num conversor SiC (`sic50_lclmed`): 11,6–12,6 % sem amortecimento (pior que sem filtro, 11,4–13,0 %) e 4,1–4,3 % com.
- O que isso significa: a DTT prevista varia de 3 % a 12 % conforme um parâmetro inventado (o fabricante não publica o método). O valor de Rd que define o amortecimento passivo (0,06 Ω) também não está determinado pela medição (achado A6).
- Outro defeito: `regime()` só compara valor eficaz e THDi em múltiplos de 60 Hz; não detecta oscilação fora das harmônicas. A DTT da plataforma usa janelas de 2 ciclos (raias de 30 Hz), então a oscilação entra por vazamento e o número deixa de ser DTT.
- Fonte técnica: interação filtro ativo × carga entre 1,5 e 3,2 kHz é o fenômeno que a própria fundamentação cita (Lei et al., ref. [12] do YAML); não li o artigo agora (de memória, não conferido).
- Correção: (1) declarar `g_amort_s` entre as premissas que mais mudam o resultado e rodar sempre o par "com/sem" como sensibilidade obrigatória; (2) acrescentar ao `regime()` um critério de conteúdo entre harmônicas (por exemplo, eficaz fora dos múltiplos de 60 Hz até 9 kHz, janela de 12 ciclos) e reprovar o caso; (3) pedir ao fabricante o método de amortecimento e o Rd real.

### A3 – ALTO – O caso "linha IGBT" da Fraport (RI) roda com a lógica de paralelo do SiC, não com a que o documento declara para IGBT
- Onde: `fsen/atp_ativo.py` linha 2218 (`casos_padrao`): o caso RI troca `fs`, `niveis`, `t_morto_us` e o LCL, mas herda `paralelo="mestre_can"` e `taxa_comp=1.0` do caso SiC.
- Prova: `C:/ATP/work/fsen_hf/AHF-1200A-380V_20261229_165640/RI_1.atp` linhas 600-817: os 8 módulos recebem `ia[1] := 8 * MAA` (corrente do mestre), `Taxa {VAL: 1.0000}`; `RI_1_rotulos.json`: "controle: mestre_can". O documento (seção 5B) diz que IGBT é `independente` com taxa 0,95.
- Efeito: na CASAN, onde a lógica independente foi de fato rodada (`igbt50_ind95`), o resultado muda muito (A4). O "IGBT: THDv 1,6 %, THDi 1,7 %, 910 A" da seção 5C é otimista e não representa a opção IGBT.
- Correção: no caso RI, definir `paralelo="independente"` e a taxa da tecnologia IGBT; refazer.

### A4 – ALTO – Módulos IGBT independentes com TC na rede: corrente circulando entre módulos, divisão desigual e pico alto, com "regime ok"
- Onde: `fsen/atp_ahf_models.py` linhas 117-130 (`corrente_carga_modulo`: cada módulo supõe carga = rede + n × a própria corrente).
- Prova (`modulos.py` em `nivel_v164/igbt50_ind95_1.pl4`, 6 módulos, taxa 0,95, Gam 0,25, 0,8 s):
  - cada módulo com 135–145 A ef. (limite 147 A), dos quais 63–67 A ef. entre 2 e 3 kHz fora das harmônicas (raias em 2815 e 2935 Hz); a soma dos 6 nessa faixa é só 7,9 A e na rede 3,1 A: a corrente circula entre os módulos;
  - soma aritmética dos eficazes 857 A; eficaz da soma 727 A (15 % da capacidade gasta em circulação);
  - 7ª por módulo de 24 a 53 A; pico por módulo de 335 a 402 A (fator de crista 2,3–2,8; limite adotado 424 A, PREMISSA);
  - 5ª residual na rede 57,5 A de 713 A (8 %); THDi 4,7 %; JSON com `regime ok: True`.
- Causa provável no modelo: a diferença entre módulos realimenta com ganho igual à taxa (0,95) em todas as ordens; perto da 47ª e 49ª o erro de fase leva o ganho acima de 1.
- Limite: essa lógica é PREMISSA (o manual, segundo o próprio documento, pede 2º jogo de TC ou TC na carga). O resultado mostra que a hipótese não é utilizável como previsão, não que o equipamento real circule 66 A.
- O dimensionamento (`fsen/ativo.py` linha 614, n = I/I_mod) supõe divisão perfeita.
- Correção: não usar o caso independente com TC na rede para previsão; pedir ao fabricante o algoritmo de divisão; simular a ligação recomendada (TC na carga); acrescentar ao relatório a corrente por módulo e a soma aritmética × vetorial.

### A5 – ALTO – Nível "referência calculada" (padrão da plataforma): uma iteração, sem convergência, e escolha da melhor rodada
- Onde: `fsen/ativo.py` linha 225 (`atp_modelo_ahf = "referencia"` é o padrão); `fsen/atp_ativo.py` linha 1446 (`iteracoes=1`), linhas 2242, 2264 e 2276 (o estudo da plataforma chama sem informar iterações), linhas 1505-1506 e 1532 (fica a rodada de menor THDi).
- Prova (`conv.py`, JSON de `gestao/saida/casan_erab/atp` e `perfil_fabricante`, 5 iterações):
  - `A1_AHF6_h31`: THDi 5,75 → 5,08 → 4,62 → 4,26 → 4,00 → 3,79 (ainda caindo 0,21 ponto no último passo). Com o padrão da plataforma (1 iteração) o resultado seria 5,08 %;
  - 11 de 23 casos ainda caem 0,13 a 0,40 ponto no último passo;
  - 5 casos divergem (`A5_AHF8_h31_g20`: 5,4 → 16,2 %; `A11`: 5,6 → 11,7 %; `A8`, `A4`, `A3`) e o código entrega a 1ª ou a 3ª rodada como resultado.
- Correção: critério de parada por variação (por exemplo < 0,1 ponto em duas iterações seguidas), reprovar caso que diverge em vez de escolher o mínimo, gravar a sequência no relatório; padrão de iterações ≥ 5.

### A6 – ALTO – A medição do módulo de 150 A sustenta três parâmetros, não o desempenho; "calibrado com medição" é mais do que a prova permite
- Onde: `dados/fundamentacao_modelos.yaml` linhas 8, 22, 27-28 e 49; `BASE_MODELO_AHF_SVG.md` linhas 51 e 116-125; `dados/ativos/COEPOWER.yaml` linhas 37-48.
- O que reproduzi dos dados brutos (`validacao/coepower_150a/_dados/*.pkl`):
  - filtro parado, 3 capturas em 15 s: ajuste global L = 51,2 µH, C = 32,2 µF (confere com 51 / 32,3). Por fase e faixa de ordens o L vai de −31 a +72 µH até a 37ª e só firma acima da 41ª, com tensões harmônicas de 0,3 a 0,8 V; R de −0,14 a +0,23 Ω. **Rd = 0,06 Ω não está medido** (o próprio YAML anota "±0,07");
  - bancada: 5ª entregue / 7,00 A = 97,0 / 87,5 / 96,5 % (seq. +) e 94,2 / 82,4 / 94,3 % (seq. −). O denominador (7,00 A) é o valor ajustado na mala, não medido no mesmo arquivo; a tensão da bancada tinha 13–16 % de distorção; o ensaio é a 5 % da corrente nominal;
  - modo reativo, 144 A: fundamental 138,6–143,8 A (o modelo dá o valor pedido, por construção);
  - modo harmônicas (`r3_filtro`, 7 capturas): o módulo entregou só 23,5–25,6 A ef. (17 % da nominal): 5ª 21–25 A, 7ª 7,7–13,3 A, 11ª 3,7–7,4 A, **13ª 0,2–0,55 A** e demais ordens abaixo de 1,5 A. No trafo a 13ª é 3,1–3,7 A: a unidade não estava compensando da 13ª para cima.
- Modelo × medição no modo reativo (JSON `svg_cal`, relido): 5ª 0,19 A × 1,85 A; 7ª 0,25 × 2,00 A; 3–5 kHz 0,20 × 4,01 A; 5–7 kHz 0,09 × 4,89 A. Conteúdo total fora da fundamental (0,12–15 kHz): 8,1 A medido (5,6 % da corrente) × 1,5 A no modelo. No modo harmônicas a 25 A, a faixa de 3–5 kHz medida é 4,3–6,7 A (pico em 3,5–4,0 kHz, a ressonância série L2–C).
- O que a medição prova: C e L2 do lado da rede (uma unidade, um dia), tensão CC de 738 V, fundamental em modo reativo, ordem de grandeza do ganho na 5ª a 5 % de carga.
- O que NÃO prova: compensação por ordem acima da 11ª; comportamento perto da nominal em harmônicas; saturação e limite de pico; resposta dinâmica; operação em paralelo; estabilidade com a rede; Rd e L1; emissão acima de 2 kHz (o modelo erra por fator 20 a 50, já declarado); a fase B (82–88 %) não é reproduzida. A calibração é de um parâmetro (queda 1,4 V) em um ponto, e não é única (o documento admite: k = 0,5 dá 92 %).
- IGBT medido → SiC não medido: sem base. Para o SiC passam só Vcc e a queda residual, como PREMISSA; LCL (10 µF / 0,7 Ω / 50 µH), níveis, amostragem, ganhos e lógica de paralelo são premissas. O caso `sic50_lclmed` mostra que trocar só o LCL muda a DTT de 3,3 % para 12 % (sem amortecimento).
- Correção: trocar "calibrado com medição" por "três parâmetros medidos; desempenho não validado"; tirar Rd da lista de medidos; medir a unidade própria com carga harmônica perto da nominal, todas as ordens habilitadas, corrente da carga, do filtro e da rede com o mesmo instrumento.

### A7 – MÉDIO – Malha de corrente fecha na corrente do conversor com L1 + L2 e ignora o capacitor; em ordens altas o acerto depende de compensação entre erros
- Onde: `fsen/atp_ahf_models.py` linhas 201-203 e 458-459; medidor em `fsen/atp_ativo.py` linha 805 (`IM → A1`, lado do conversor).
- Prova (`ordem.py`, Fraport `RI_1.pl4`, LCL medido): corrente de saída ÷ corrente do conversor = 1,16 (23ª), 1,48 (37ª), 2,14 (49ª), coerente com Zc/(Zc − ZL2) com a barra limpa (2,27 na 49ª). A soma fica perto de 1 porque a corrente do conversor fica abaixo da referência (0,54 na 49ª). Resíduo na rede ÷ carga: 16 % (23ª) a 38 % (49ª) no IGBT; 8 % a 23 % no SiC com LCL de premissa (`R_1.pl4`).
- Consequência 1: a "eficiência de 95 % na maior ordem" (`eta_comp`, PREMISSA) não é o que o modelo entrega nas ordens 23 a 49.
- Consequência 2: no caso RI as ordens 35ª a 49ª na rede ficam em 7,9–10,3 A = 0,32–0,41 % de IL (2488 A), acima de 0,3 % (IEEE 519, faixa 35 ≤ h ≤ 50 na classe Isc/IL < 20, que é a classe adotada no projeto por estar na fronteira, Isc/IL = 20,2). No SiC: 2,5–4,8 A = 0,10–0,19 %. Limite citado de memória, não conferido na norma agora.
- Consequência 3: a afirmação "instável acima de k = 1" (linha 58 do documento; `atp_ativo.py` linha 91) vale só para planta L pura. Com o LCL medido, a análise de polos que fiz (`malha.py`, carga como fonte de corrente, sem os capacitores dos inversores) dá instabilidade já em k = 0,8 (|z| = 1,016 em 6,9 kHz) e amortecimento de 0,07 a 0,20 sem `Gam`. Essa análise é simplificada e serve só de indicação.
- Correção: declarar a limitação; incluir no relatório a tabela resíduo/carga por ordem; conferir os limites individuais de 23ª a 49ª; sensibilidade de L1 e k obrigatória quando se afirma desempenho acima da 25ª.

### A8 – MÉDIO – Limites de fábrica não entram no estudo; limite de pico é PREMISSA e difere entre dimensionamento e ATP
- Onde: `fsen/atp_ativo.py` `premissas()` (linhas 1660-1887) nunca preenche `ordens_max`, `derating_ordem` nem `f_max_hz`; linha 125 (`pico_fator = 2.0`); `fsen/ativo.py` linha 757 (`lim_pk = √2 × I_mod`).
- Prova: todos os `.atp` lidos têm 16 ordens (5ª a 49ª) e `gl[...] = 1E+09` (sem limite por ordem), embora o documento cite 10 ordens por módulo no IGBT. O catálogo `COEPOWER.yaml` não tem corrente de pico nem curva por ordem. O dimensionamento compara o pico com 212 A; o ATP corta em 424 A. Pico simulado por módulo: 216 A (R), 290 A (P0), até 402 A (CASAN independente).
- Modulação saturada em 3,3 % do tempo no caso principal da Fraport (`sat.py`, `R_1.pl4`) e 5,0 % no P0: a folga de tensão depende de Vcc (medido só no IGBT) e de L1 (PREMISSA).
- Correção: levar ao caso-base os limites do manual (nº de ordens) como padrão; um único valor de pico nas duas contas, marcado PREMISSA; pedir pico admissível e curva por ordem.

### A9 – MÉDIO – Soma quadrática de reativo e desequilíbrio; corrente necessária lida só na fase A
- Onde: `fsen/ativo.py` linha 474: `I_req = √(I_harm² + I_q² + I_d²)`. Reativo (sequência positiva) e desequilíbrio (sequência negativa) são ambos de 60 Hz: na pior fase os fasores podem se somar até I_q + I_d. A soma quadrática só vale entre frequências diferentes. Exemplo: I_q = 100 A e I_d = 100 A → a conta dá 141 A, a pior fase pode ter 200 A.
- Onde: `fsen/atp_ativo.py` linhas 1477-1483 e 1533-1535: a corrente harmônica necessária (`I_harm_necessaria`, usada em `sugestao()`) é a da fase A, janela de 2 ciclos. Em rede desequilibrada (CASAN usa `fase_tr`) outra fase pode ser maior.
- Correção: soma aritmética de I_q e I_d (ou cálculo por fase); máximo das três fases.

### A10 – MÉDIO – Comportamento em saturação e TC na rede são hipóteses de modelo
- `fsen/atp_ahf_models.py` linhas 425-429: ao passar do limite, todas as ordens são reduzidas na mesma proporção. Conferi que o limite funciona (P0: 146 A ef. por módulo = 0,98 × 150; entregue 1166 de 1696 A; 5ª na rede 459 A; THDi 20,9 %). Como o equipamento real se comporta ao saturar não foi medido nem está em manual lido.
- TC do lado da rede: nos casos rodados o controle reconstrói a carga (rede + corrente do filtro) e trabalha em malha aberta (`x := ig + ia` nos `.atp`). A malha fechada verdadeira (`malha = "fechada"`) existe no código e não foi usada em nenhum caso final; o próprio documento a lista como "sem conferência". O projeto Fraport tem `tc_posicao = rede`.
- Resposta dinâmica não foi avaliada (carga em regime). A DFT deslizante de um ciclo responde em 16,7 ms, contra "< 10 ms" do catálogo.

### A11 – BAIXO – Rastreabilidade
- Os `.atp` trazem "Plataforma FSEN v1.63.0"; o documento-base diz v1.64.0. `fsen/atp_ahf_models.py` (18:28) e `fsen/atp_ativo.py` (19:26) foram alterados depois das últimas rodadas da Fraport (17:05–18:12); o código atual escreve `ig[k] + nmod * ia[k]`, os decks rodados têm `ig[k] + ia[k]`. Sem controle de versão não há como ligar resultado a código.
- `BASE_MODELO_AHF_SVG.md` (16:56) é anterior à rodada R_1 (17:16); os números da seção 5C (0,8 / 1,0 / 898 A) estão próximos dos que reli (0,77 / 0,90 / 896 A), não idênticos: vieram de outra rodada.
- `fundamentacao_modelos.yaml` linha 29 diz "rede de 8 módulos SiC, 132 canais, 0,0004 %" e a linha 76, para a mesma rede, "até 127 % nos amortecedores dos diodos".
- `gestao/REQUISITOS.yaml` linha 653: REQ-ATV-033 (ATP de AHF/SVG SiC "o mais real possível... seguindo os modelos dos fabricantes") está como ATENDIDO com verificação "manual"; o modelo SiC não tem nenhum dado de fabricante além da frequência de chaveamento.

---

## Respostas às 7 perguntas

1. **Origem de cada dado.** Manual/catálogo: frequência de chaveamento (20 e 40 kHz), 3 níveis no IGBT, máximo de 8 módulos, perdas, ligação dos TCs (páginas citadas não conferidas: os manuais não estão na pasta de fontes). Medição própria: C = 32,3 µF, L2 = 51 µH, Vcc = 738 V, fundamental em modo reativo. Calibrado em um ponto: queda residual 1,4 V. PREMISSA sem fonte: L1 (250 µH), Rd, todo o LCL do SiC, níveis do SiC, capacitor CC (4700 µF), amostragem (2 × fs), k = 0,25, banda da malha CC, `eta_comp`, fator de pico 2, amortecimento ativo 0,25 S, taxa 0,95, lógica de paralelo (as duas), prioridade do reativo, redução proporcional na saturação, tempo morto. As que mais mudam o resultado, pela prova: amortecimento ativo (DTT 3,5 → 10 %), LCL (3,3 → 12 %), lógica de paralelo (THDi 2 → 4,7 %), nº de iterações no nível referência (5,1 → 3,8 %), reator do inversor (896 → 1696 A).
2. **Plausibilidade do controle.** Estrutura plausível (DFT por ordem, avanço de fase, limite por ordem e total, malha de corrente com um período de atraso). Pontos fracos: realimenta a corrente do conversor ignorando o capacitor (A7); sem PLL (60 Hz exatos); estabilidade com a rede depende de amortecimento inventado (A2); saturação e malha fechada são hipóteses (A10). Literatura: a pasta de fontes não tem nenhum texto de controle de filtro ativo (só Glasdam sobre STATCOM, Mork, Grady, Wang, material de curso do ATP, HI_WAVE). Tudo o que cito de Akagi, critério fs/6 do LCL, IEEE 519, IEC 61000-3-6/-3-12 e IEC 62477 é **de memória, não conferido**.
3. **Comparação com o módulo real.** Feita em parte e refeita aqui (A6). Prova três parâmetros; não prova desempenho, saturação, ordens altas nem paralelo. A extrapolação para SiC não tem base.
4. **Paralelo.** O modelo tem um circuito e um controle por módulo, com portadoras defasadas. No modo `mestre_can` e módulos idênticos a divisão é perfeita por construção (Fraport: 8 × 112,0 A, sem circulação) – módulos iguais, sem tolerância de indutor nem de TC, é PREMISSA. No modo `independente` aparece circulação forte (A4). Ressonância entre LCL em paralelo: existe no circuito, mas só é excitada no modo independente. TC na rede em malha fechada não foi simulado (A10).
5. **Dimensionamento.** Fraport: carga 931 A de harmônicas (espectro de premissa, soma aritmética entre inversores iguais – conservador); mínimo 816 A × 1,2 = 979 A ≤ 1200 A instalados; ATP dá 896 A (SiC) no caso-base. A conta fecha e a condição do reator está marcada (sem reator: 1696 A pedidos, satura). Não conservador: sem reserva (8 necessários, 0 de reserva); sem redução por ordem; pico admissível desconhecido; divisão perfeita entre módulos; soma quadrática de reativo e desequilíbrio (A9). Erro de unidade: não encontrei.
6. **Convergência.** Fraport v1.64 (R, RI, P0): em regime (blocos de 6 ciclos: 888 → 898 → 896 → 896 A). CASAN seção 4: fora de regime e antigos (A1). Nível referência: não convergido (A5). `igbt50` e `igbt50_ind95` marcados "ok" com oscilação (A2, A4).
7. **"Validado".** Os documentos são em geral honestos ("sem validação de campo"). Excedem a prova: "módulo ativo de 150 A calibrado com medição", "LCL medido" incluindo Rd, "todos os casos refeitos", REQ-ATV-033 ATENDIDO, e "Dimensionar a corrente do filtro: Sim" sem restrição de paralelo/pico.

---

## (b) O que conferi e achei correto

- LCL do lado da rede: refiz o ajuste (`lcl_parado.py` sobre `r2_filtro.pkl`): 51,2 µH e 32,2 µF, 52 pontos. Pela fundamental sozinha: 2,77 A a 215,6 V → 34 µF.
- Ganho da 5ª na bancada: 97,0 / 87,5 / 96,5 % e 94,2 / 82,4 / 94,3 % (iguais aos do documento).
- Fraport caso principal `R_1.pl4` (8 SiC, reator CC 3 %): THDv 0,77 %, THDi 0,90 %, filtro 896 A, 8 módulos com 112,0 A cada, conteúdo entre harmônicas 1,4 A (2–3 kHz), regime atingido. Documento: 0,8 / 1,0 / 898.
- Fraport `RI_1.pl4`: 1,65 % / 1,65 % / 912 A (documento 1,6 / 1,7 / 910) – números conferem, mas o caso tem o defeito A3.
- Limite de corrente (`P0_1.pl4`): 146 A ef. por módulo, pico 290 A, tensão CC 738,0 V estável.
- Tensão CC e ponto médio no caso principal: 737,8–738,2 V; desequilíbrio −4,6 a +3,5 V.
- Dimensionamento espectral da Fraport (`resultado_ativo.json`): 816 A, × 1,2 = 979 A, 8 × 150 A; a plataforma já avisa do pico (230 A × 212 A) e do residual não garantido.
- Soma por ordem entre inversores do mesmo tipo é aritmética (`ativo.py` linha 285): lado conservador.
- Tabela de limites de corrente em `ativo.py` linhas 54-56: igual à que lembro da IEEE 519 (de memória, não conferido na norma).
- Malha de corrente com k = 0,25: estável na minha análise de polos, com rede da CASAN e da Fraport, com e sem `Gam` (|z| máx. 0,87 a 0,95).

## (c) O que não consegui verificar e por quê

- Páginas dos manuais do fabricante e os e-mails citados (não estão na pasta de fontes); perfil Sinexcel.
- Literatura de controle de filtro ativo e normas (não há texto na pasta; nada foi baixado).
- SVG: só existem as rodadas de 0,2 s; não há caso em regime para auditar. 4 fios, 2 níveis, banda larga e malha fechada: sem caso.
- Causa exata da oscilação de 2,1–2,6 kHz do `igbt50` e da circulação a 2,8–2,9 kHz: exigiria rodar o ATP com variações (proibido nesta auditoria). Minha análise linear não inclui os capacitores EMC nem os retificadores.
- Equivalência ATPDraw × plataforma, modelo térmico, perdas, e o artigo da CASAN (fora do escopo deste auditor). Observação: `artigo_casan.py` linha 53 lê `igbt50.json`, que é o caso com oscilação.
- Se o código atual (alterado após as rodadas) reproduz os `.pl4` gravados.

## (d) Parecer

**Dimensionar a quantidade de módulos (corrente eficaz): pode, com restrições.** O número sai da corrente harmônica da carga, que depende do modelo do inversor e do reator, não do controle do filtro. Para a Fraport, 8 × 150 A com 896–912 A simulados e 979 A de critério é coerente, desde que: (1) o reator ≥ 3 % nos inversores seja condição contratual (sem ele pede 1696 A); (2) fique claro que não há módulo de reserva; (3) o fabricante confirme por escrito pico admissível, curva de corrente por ordem, nº de ordens simultâneas e o esquema de TC/paralelo para 8 módulos.

**Prever e prometer desempenho (DTT, THDi, ordens individuais): não.** O valor depende de premissas sem fonte (amortecimento, LCL do SiC, lógica de paralelo) que mudam a DTT de 3 % para 12 %, e a medição do módulo real não cobre harmônicas acima da 11ª nem carga próxima da nominal. Usar como garantia só o valor do fabricante e confirmar no comissionamento.

**Não usar hoje:** a tabela da CASAN da seção 4 do documento-base (A1); qualquer resultado de SVG ou híbrido; o caso IGBT da Fraport (A3); resultados de módulos IGBT independentes com TC na rede (A4); o nível "referência" com uma iteração (A5); qualquer afirmação sobre emissão acima de 2 kHz.

**Antes de liberar:** corrigir a linha 2218; ampliar o critério de regime (conteúdo entre harmônicas); refazer e regenerar a seção 4; convergência no nível referência; corrigir os textos de "calibrado/medido" (Rd, SiC); gravar versão e parâmetros em cada resultado.
