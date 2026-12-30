# Auditoria A4 – Filtros passivos (senoidal, dessintonizado, sintonizado, amortecido, híbrido)

Data: 29/12/2026. Somente leitura em C:\PlataformaFILTROS. Scripts e saídas do auditor: `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\auditoria\A4\` (s1.py dessintonizado, s2.py sintonizado CASAN, s3.py rede medida e ressonâncias, s4.py amortecido e senoidal).

Módulos auditados: `fsen/banco.py`, `fsen/normas_banco.py`, `fsen/opcoes_sintonizado.py`, `fsen/comparador.py`, `fsen/transitorios.py` (parte), `fsen/pipeline_banco.py` (trechos), `fsen/doc_banco.py` (trechos), `fsen/dimensionamento.py`, `fsen/simulacao.py`, `fsen/normas_senoidal.py`, `fsen/spec_capacitor.py`, `dados/catalogo.yaml` (critérios), `validacao/casan_erab/projetos_fisicos.py` e `opcoes_casan.py`, `gestao/saida/motores/casan_passivo_ptw.json`, `gestao/saida/motores/redes/casan_passivo*`, `gestao/saida/artigo_casan/`.

Normas: não tive acesso ao texto de nenhuma norma. Conferi em fonte secundária na internet só os limites da IEEE 18 (110 % V, 120 % pico, 135 % I, 135 % kvar, e que são limites de contingência, não base de projeto; a 18-2012 foi substituída pela 18-2025). Todo o resto de norma citado abaixo é "de memória, não conferido".

---

## (a) Achados, do mais grave ao menos grave

### 1. CRÍTICO – DHTv "com o banco" sai aprovado contra a IEEE 519 com um modelo que subestima a distorção quase pela metade

- Onde: `fsen/banco.py:276-291` (`thd_tensao`), `fsen/banco.py:139-142` (`_x_rede`); publicado em `fsen/pipeline_banco.py:629-633` ("DHTv com o banco (IEEE 519) … APROVADO"), `fsen/normas_banco.py:201` (linha da "FOLHA DE DADOS – VALORES GARANTIDOS"), `fsen/doc_banco.py:635` (texto para o cliente) e `telas_banco.py:371`.
- O que está errado: o DHTv é calculado só com a corrente da carga (a tensão de fundo da concessionária não entra nessa conta), só nas ordens informadas (CASAN: até a 25ª), com a rede como reatância pura de placa (Scc + trafo), sem capacitância de MT nem cabos.
- Prova (reproduzida em s2.py e s3.py, caso CASAN 3×5ª + 7ª + 11ª, 375 kvar):
  - plataforma: 2,57 % (igual ao `RESUMO.md` do projeto `FHSBT-H5-7-11-375kvar-380V_20261229_0952`, linha 70, "APROVADO, 32 % do limite");
  - ATP validado na medição, mesma configuração: 4,94 % (`gestao/saida/artigo_casan/opcoes_sintonizado_casan.json`); só 5ª: banco 4,08 % × ATP 7,48 %;
  - sem filtro: banco 7,9 % × medido 11,7 % (soma das ordens 5–25 da medição) e 12,5 % (total medido);
  - reatância da rede na 5ª: modelo 30,6 mΩ × medida 48,3 mΩ (média das fases; fase A 51,3 mΩ, `validacao/casan_erab/thevenin.json`) – 1,6 vez;
  - com a impedância medida e o fundo em fase, meu cálculo dá 3,41 % (5 ramos) e 6,23 % (só 5ª); o restante até o ATP vem de ordens acima da 25ª e da rede de MT.
- Consequência: num projeto sem ATP, a plataforma declara que atende com folga um caso que está no limite do critério do cliente (5 %). `opcoes_sintonizado.gerar` sem `thdv_externo` escolhe a topologia por esse número (ele imprime um aviso, mas o resumo, a folha de dados e o documento do cliente não).
- Fonte técnica: comparação com a medição e o ATP do próprio repositório; IEEE 519 (avaliação inclui a distorção total no ponto, não só a parcela da carga) – de memória, não conferido.
- Correção: (1) incluir o fundo no DHTv e mostrar as duas parcelas; (2) tirar o DHTv de "valores garantidos" enquanto vier do Thévenin de placa, ou rotular "estimativa – rede de placa"; (3) quando houver medição, usar a impedância medida por ordem (o comparador já tem `cal_h`); (4) exigir o estudo completo (ATP/OpenDSS) para afirmar atendimento.

### 2. ALTO – Ressonância paralela conferida só na rede nominal, com todos os ramos ligados e só contra as ordens digitadas

- Onde: `fsen/banco.py:265-273` e `418-424`; `fsen/pipeline_banco.py:623-628`; `fsen/comparador.py:168-179`.
- O que está errado: não há varredura com Scc mínima/máxima, com um trafo fora, com as tolerâncias de L e C, nem por combinação de ramos ligados (sequência de energização). A distância é medida só até as harmônicas presentes na entrada; ordens não características (4ª, 6ª) e a 3ª não são olhadas se não forem digitadas. `cenarios_rede` existe no pedido, mas só é usado num texto de `doc_banco.py:279-291`, não nas verificações.
- Prova (s3.py, CASAN):
  - todos ligados, 2 trafos: picos em 4,29 / 6,39 / 9,56 (a plataforma dá 4,28 / 6,38 / 9,55 e marca 4,28 "APROVADO, 14 % da harmônica mais próxima");
  - com 1 trafo fora: 3,96 / 6,26 / 9,28; com a reatância MEDIDA da rede: 4,02 / 6,28 / 9,32 – a antirressonância cai em cima da 4ª harmônica (amplificação 100 vezes a impedância da rede no modelo sem amortecimento, o que exagera, mas a posição é real);
  - só a 11ª ligada: pico em 9,11 (8,38 com 1 trafo); 7ª + 11ª sem a 5ª: 6,21 (5,85 com 1 trafo) e a 5ª amplificada 1,37 vez; a 6ª, 3,47 vezes.
- O intertravamento "ligar da menor para a maior" aparece só como texto de recomendação em `opcoes_sintonizado.py:109-115`; não achei conferência dele em `pipeline_banco.py`, `doc_banco.py` nem `transitorios.py`.
- `comparador.ressonancias` diz "todas as combinações", mas só testa os prefixos (1, 1+2, …) na ordem da lista (`comparador.py:172-173`).
- Fonte: IEEE 1531 e IEC 61642 (análise de ressonância em todas as configurações de rede e de ramos) – de memória, não conferido.
- Correção: varrer Scc mín/máx, N−1 de trafo, cantos de tolerância e todas as combinações de ramos permitidas pelo intertravamento; conferir contra todas as ordens inteiras de 2 a 13, com peso menor para as não características; reprovar se cair a menos de 5 % de ordem inteira.

### 3. ALTO – Solicitações do capacitor e do reator calculadas só na sintonia e na tensão nominais

- Onde: `fsen/banco.py:299-309` (`limites_capacitor` usa `Uc1` e `I60` com rede a 1,00 pu e L, C nominais); `fsen/banco.py:312-316` (tolerância só desloca a frequência, não recalcula corrente); `banco.py:85` (`tol_c_pct = 5` simétrico).
- Prova (s2.py, CASAN, corrente rms / nominal do capacitor e corrente do ramo):
  - 5ª: nominal 0,961 (193 A) → C −5 %, L −2 %: 1,087 (218 A); com V5 de fundo 2 %: 1,104 (222 A). Reator especificado para 224,6 A, sem contar os +10 % de tensão;
  - 7ª: 0,811 (163 A) → 1,004 (202 A), +24 %;
  - DHTv com C +10 %, L +2 %: 2,68 % → 4,30 % (mesma conta, fundo incluído).
- Neste caso fica dentro dos limites porque o capacitor é de 690 V em 380 V e porque o espectro mínimo "padrão Electric" (1,1·I1; 0,55; 0,44) cobre a diferença. Mas a plataforma não demonstra isso: com capacitor escolhido à mão (`caps`) ou fator de sintonia mais alto a margem some sem aviso.
- Detalhe: o aviso "com as tolerâncias a sintonia pode chegar a 298 Hz (≥ 5ª)" (`banco.py:430-432`) dispara em 0,99·h e diz "≥ 5ª" com 298 Hz < 300 Hz; o projeto CASAN foi gerado com esse aviso nos 5 ramos (fator 0,96).
- Fonte: tolerância de capacitância −5/+10 % em capacitores de correção de FP (IEC 60831-1) – de memória, não conferido; perda de capacitância por envelhecimento sobe a sintonia.
- Correção: calcular limites do capacitor e corrente do reator no pior canto (tensão 1,10; C e L nos extremos; perda de C por envelhecimento declarada pelo fabricante) e mostrar o DHTv nos cantos.

### 4. ALTO – Limites de norma do capacitor trocados entre IEEE 18 e IEC 60831 (a conferir no texto da norma)

- `fsen/banco.py:59` e `407-410`: aceita o capacitor por 110 % V / 120 % pico / 135 % I / 135 % kvar "IEEE 18". Esses são limites de contingência, não base de projeto (conferido em fonte secundária) – e os capacitores usados (TDK/Epcos série F, PhiCap) são IEC 60831.
- `fsen/normas_banco.py:94-95`: "60831-1 / 61921 – Sobretensão permanente ≤ 110 % Un". Pela IEC 60831-1, 1,10·UN vale 8 h em cada 24 h; em regime permanente o limite é 1,00·UN (de memória, não conferido). O próprio catálogo diz isso no comentário (`dados/catalogo.yaml:149` "1,10·UN 8 h/24 h") e mesmo assim usa 1,10 como contínuo (`catalogo.yaml:38`, `dimensionamento.py:454-456` e `509`). Prova: para o WEG UCW 480 V (IEC 60831) o limite de tensão rms sai 528 V (s4.py).
- `fsen/doc_banco.py:737` (especificação ao fornecedor): "Corrente ≥ 1,35 × a corrente nominal (IEC 60831)". A IEC 60831 dá 1,3 (de memória); 1,35 é IEEE 18. No mesmo projeto `normas_banco.py:83` usa 1,30 e `banco.py:59` usa 1,35.
- Efeito prático hoje: pequeno na escolha automática (dessintonizado 380 V fica em 86 % de UN; sintonizado em 60 %), real quando o engenheiro fixa o capacitor ou no senoidal com capacitor IEC 60831.
- Correção: um conjunto de limites por norma do capacitor comprado (IEC 60831: 1,00 UN contínuo com as durações da tabela, 1,3 In; IEEE 18 só informativo), citado igual em todos os documentos.

### 5. ALTO – Filtro amortecido: só o regime foi modelado; transitórios e documentos não têm o resistor

- Onde: `fsen/banco.py:192-213` e `238`. Busca por `R_par` e `amort` em `fsen/transitorios.py`, `fsen/pipeline_banco.py` e `fsen/doc_banco.py`: nenhuma ocorrência. O resistor só aparece no texto de aviso.
- O que falta: energia e pico no resistor na energização, no religamento e no back-to-back (o deck ATP dos transitórios é montado sem ele, `transitorios.py:296-316`); item na lista de material e na folha de dados; tipos de 1ª e 3ª ordem e tipo C (só existe 2ª ordem, resistor em paralelo com o reator).
- Prova do que está certo no regime (s4.py, 11ª, q = 5): Xn = √(L/C) = Nr·XL = 0,1879 Ω; R = 0,939 Ω; corrente fundamental no resistor 2,32 A e perda fundamental 15,2 W nas 3 fases (confere com 3·(I1·XL)²/R); mínimo de impedância em 10,567 (10,56 sem resistor); |Z| na 11ª sobe de 15 para 40 mΩ (filtra 2,6 vezes menos na 11ª, como esperado).
- Potência de especificação: 1,5 × o espectro de projeto = 1840 W por fase, contra 268 W por fase em operação (805 W nas 3) – conservador em regime, mas é PREMISSA sem fonte, e a energia transitória não foi calculada (ordem de grandeza: 64 J por fase por manobra, estimativa minha).
- "IEEE 1531-2020" é citada como base (`banco.py:92-94`, `telas_banco.py:251`); não há conta nenhuma tirada dela no código.
- Fonte: Arrillaga & Watson (Q = R/X0 no passa-alta de 2ª ordem, faixa usual 0,5–5) – de memória, não conferido. O código diz "típico 2–10".
- Correção: pôr o resistor na rede dos transitórios e tirar energia e pico por manobra; resistor na lista, na folha de dados e na especificação; declarar o tipo como "2ª ordem" e a fonte do q.

### 6. MÉDIO – Perdas dos reatores na tabela de opções e no comparador estão erradas (unidade e ordem de grandeza)

- `fsen/opcoes_sintonizado.py:75-76`: soma `espectro[1]`, que é a TENSÃO de pico harmônica sobre o reator em volts (`banco.py:351`), como se fosse corrente em ampères. Prova (s2.py): "corrente" usada 179,7 A × correta 193,0 A; perdas 0,286 kW × 0,334 kW (R constante) ou 0,60 kW (R·√h).
- Mais grave que o erro de unidade: R = XL/FQ com FQ 100 a 60 Hz (`banco.py:232`) dá 96 W por reator de 5ª; o projeto do mesmo reator por elementos finitos dá 605 W (`RESUMO.md` do CASAN: 3 × 605 + 472 + 308 = 2,6 kW contra 0,29 kW da tabela). A coluna "Perdas" das opções e `perdas_passivo_kw` do comparador (`comparador.py:271-274`) estão cerca de 9 vezes abaixo.
- Efeito no DHTv: desprezível (testei Q na sintonia 219 → 30: 3,21 % → 3,37 %). O efeito é na comparação técnico-financeira e na ventilação, se alguém usar esse número.
- Correção: usar as perdas do projeto do reator (ou W/kvar de catálogo) na comparação; corrigir a linha 75 para usar `e["Ih"]`.

### 7. MÉDIO – Híbrido passivo + ativo é só uma conta em frequência com AHF ideal

- `fsen/comparador.py:183-204`: o AHF é fonte de corrente que leva a rede ao alvo; a conta da corrente que o passivo puxa está certa (conferi a equação de nós: Ia = Ig + Yp·V − IL). Não há limite de corrente do módulo por ordem, nem estabilidade do AHF com o ramo passivo e a antirressonância (o LCL do AHF e o capacitor do banco), nem o caso "passivo desligado".
- `comparador.py:305`: confere só THDv ≤ 8 %; o limite individual de 5 % por ordem não é conferido aqui (em `ativo.py:773` é).
- `comparador.py:122`: sem tensão de fundo informada, o banco dessintonizado é dimensionado com `harm_tensao_pct = {}` – os limites do capacitor ficam sem espectro de tensão nos terminais (lido no código, não executado).
- Correção: tratar o híbrido como triagem e exigir o estudo no tempo (o repositório já tem ATP para o ativo); acrescentar o limite individual.

### 8. MÉDIO – Atendimento à IEEE 519 / PRODIST no caminho passivo

- Ponto de avaliação: sempre a barra de BT do filtro, com 8 % (`pipeline_banco.py:630`). Se o PCC com a concessionária for na MT, o limite é outro (5 % de 1 a 69 kV – de memória) e a conta teria de ser feita lá.
- TDD: no comparador, IL = maior demanda fundamental entre os casos (`comparador.py:56`) – correto como conceito. No pipeline do banco não há TDD, só DHTv.
- Percentil e janela (95 % semanal de 10 min, 99 % diário de 3 s; DTT95 do PRODIST): não existem no caminho passivo; o cálculo é determinístico sobre o espectro informado (CASAN: "pior fase, média da janela"). O PRODIST só aparece na triagem (`integracao.py:361-365`).
- Conclusão: o que a plataforma pode afirmar é "DHTv calculado na barra de BT para o espectro informado", não "atende à IEEE 519".

### 9. MÉDIO – `opcoes_sintonizado` quebra sem corrente de carga e decide por DHTv sem fundo

- `fsen/opcoes_sintonizado.py:78`: `r["thd"]["sem"]` com `r["thd"] = None` quando `harm_carga_a` está vazio (`banco.py:277-278`) – erro de execução (lido no código, não executado).
- `opcoes_sintonizado.py:95`: "atende" usa o DHTv do achado 1.

### 10. MÉDIO – Proteção do ramo sintonizado

- `fsen/banco.py:515-516`: fusível = 1,6 × a corrente de PROJETO do reator. CASAN 5ª: 1,6 × 224,6 = 359 A → NH 400 A para um ramo de 115,6 A fundamentais (3,5 vezes). O fusível só cobre curto; a sobrecarga fica com o multimedidor e o CLP por estágio (`banco.py:771-778`), cujo ajuste não é calculado. `normas_banco.py:77-78` cita fusível "500 V" mesmo em rede de 690 V.
- Correção: calcular e documentar o ajuste de sobrecorrente e de desequilíbrio por ramo; conferir a tensão do fusível.

### 11. MÉDIO – Filtro senoidal: aprovação depende do amortecimento suposto

- `fsen/simulacao.py:393` (Q equivalente 4, ajustado em 2 instalações medidas sem motor) e `dimensionamento.py:349-388`. No exemplo do repositório (293 A, 440 V, L 161 µH, 180 µF Y, 4 kHz – s4.py) o projeto fica aprovado com três alertas não críticos: baixa ordem no pior caso 9,51 %, com metade do amortecimento 9,38 %, sem motor 7,90 % (limite 6 %). O código declara a limitação; a decisão de liberar fica com medição em campo.
- Rótulo "Ressonância ≥ 10·f saída máx" (`dimensionamento.py:332`) com limite de 13 vezes (`catalogo.yaml:35`): 624 Hz para 48 Hz.
- No ponto de placa (60 Hz, 293 A) o inversor precisa de m = 1,256 e entrega 96,3 % da tensão – alerta não crítico.
- Tensão de mancal 11,9 V > 10 V, alerta não crítico; BVR 0,04 e 10 V são PREMISSAS do catálogo sem fonte (`catalogo.yaml:218-219`).
- `dimensionamento.py:505-506` e `962`: 60 Hz fixo na corrente nominal e no kvar do capacitor (errado para rede de 50 Hz).
- `dimensionamento.py:405-407`: dv/dt padrão 500 V/µs atribuído à IEC TS 60034-25; esse valor é da IEC 60034-17 (de memória, não conferido).
- Ressonância com cabo e motor: modelada (células π e dispersão do motor). Reflexão de onda não se aplica depois do filtro (dv/dt calculado 0,8 V/µs).

### 12. BAIXO

- `banco.py:433`: `hr_sem_reator` ignora a Scc da rede.
- `opcoes_sintonizado.py:17` e `normas_banco.py:226`: IEEE 18-2012 citada; foi substituída pela 18-2025.
- `banco.py:53`: preço por kvar marcado como estimativa – correto marcar, mas entra no custo do comparador.
- `gestao/saida/motores/redes/casan_passivo.json`: o bloco "modos" traz 4,90 / 4,74 / 4,70 e o resumo traz DHT 5,99 % (PTW 6,02 %). Não investiguei a que grandeza cada um se refere (é do escopo dos motores cruzados).

---

## (b) Conferido e achado correto

- Dessintonizado 50 kvar, 380 V, Nr 3,5 (s1.py, à mão × plataforma): 4 × 18 kvar/480 V; Xc 3,200 Ω; XL 0,2612 Ω; L 692,9 µH; C 828,9 µF em estrela = 276,3 µF por ramo do triângulo; I60 74,65 A; Q efetivo 49,14 kvar; tensão no capacitor 413,8 V = V·Nr²/(Nr²−1); p 8,16 %; 210 Hz. Tudo igual.
- Mesmo caso no pior canto (rede 1,10; C +10 %; L −2 %): corrente 1,08 × nominal do capacitor, tensão 0,956 × UN, pico 1,03 – dentro dos limites; reator 93 A < 97 A de projeto. A regra de escolher o capacitor ≥ 1,1 × a tensão de operação é conservadora.
- Faixa de sintonia com tolerâncias: 202,9–217,6 Hz (fórmula correta).
- Bases e unidades: kvar trifásico, tensão de linha, Xc em estrela equivalente, C do triângulo = C estrela / 3, √3 nas correntes de linha e nas tensões harmônicas de linha – coerentes em `banco.estagio` e em `transitorios.parametros`.
- Estudo de referência de 2024 (3 filtros 180 kvar/600 V, sintonia 4,9): Xc = 600²/180 000 = 2,000 Ω; XL = 2/4,9² = 0,0833 Ω; R = 4,9·XL/100 = 4,08 mΩ – iguais ao arquivo `casan_passivo_opendss_corrigido.dss`.
- Divisão da corrente da carga entre rede e ramos e fundo com todos os ramos (`banco.py:252-262`, `378-386`): refiz por admitâncias e obtive as mesmas correntes por ramo (193 / 163 / 140 A).
- Sensibilidade do DHTv ao fator de qualidade do reator: pequena (3,21 → 3,37 %).
- Resistor do amortecido em regime: divisor de corrente e perda fundamental conferem (item 5).
- Senoidal (s4.py): fr = 934,9 Hz; queda 5,6 % a 48 Hz; corrente capacitiva fundamental 17,2 A a 60 Hz (5,9 % de In); 3,32 A por capacitor em triângulo – iguais à plataforma. Conversão estrela/triângulo de corrente e tensão por unidade correta (`dimensionamento.py:446-452`).
- Curto na barra (`banco.py:725`, `normas_banco.py:26-32`): 23,7 kA para 1000 kVA, 6 %, 250 MVA – confere.
- Limites da IEEE 18 (valores numéricos) conferem com a fonte secundária.

## (c) Não verificado, e por quê

- Texto das normas IEC 60831-1/-2, IEC 61642, IEC 61921, IEEE 1531, IEEE 519-2022, PRODIST módulo 8, IEC 61000-2-4, IEC 60076-6, IEC 60034-17/-25, IEC 61800-8, NEMA MG1: sem acesso ao texto. Falta: as normas em PDF.
- Projeto do reator (FEM, térmico, saturação, perdas em frequência, classe térmica): módulos `ind_*.py` não auditados em profundidade; só usei os resultados do `RESUMO.md`. Linearidade e B de projeto são requisitos declarados (`banco.py:57-58`, `354-360`), não conferi se o projeto os cumpre.
- Transitórios (energização, back-to-back, religamento) e decks ATP: não rodei (proibido rodar o ATP); li só os critérios.
- Pipeline completo, telas Streamlit e documentos Word/PDF finais: não gerei projeto; li trechos do código e o `RESUMO.md` existente.
- Rede em 50 Hz e ligação em estrela dos capacitores de banco: sem caso de teste.
- Absorção de fundo da concessionária com ângulo real: usei fase zero (pior caso), como a plataforma.
- Um comando meu foi barrado pela trava contra apagar arquivos (o script tinha uma variável chamada `rm`; não apagava nada). Regravei o script pela ferramenta de escrita, sem esse nome, e rodei normalmente.

## (d) Parecer por tipo de filtro

- Banco dessintonizado: pode ser usado hoje para especificar capacitor, reator, fusível e contatora. Restrições: corrigir a citação dos limites (item 4) e fazer a ressonância com Scc mín/máx e N−1 (item 2) antes de liberar; não afirmar atendimento à IEEE 519 pelo DHTv do banco.
- Filtro sintonizado: o cálculo elétrico de L, C, correntes e tensões está correto e o dimensionamento automático é conservador (capacitor 690 V, espectro mínimo). Não pode ser liberado só pela plataforma: o DHTv declarado está otimista (item 1), a ressonância não cobre N−1, tolerâncias nem sequência de ramos (item 2) e as solicitações não são calculadas no pior canto (item 3). Usar apenas com estudo completo validado em medição e com as três conferências feitas à parte.
- Filtro amortecido: não usar para especificar o resistor. Só o regime está calculado; faltam transitórios, energia, documentos e fonte do q (item 5).
- Híbrido passivo + ativo: serve como triagem de opções. Não serve para especificar; falta estudo no tempo da interação e limite de corrente do módulo (item 7).
- Filtro senoidal: cálculo elétrico e verificação do capacitor coerentes; pode ser usado para especificar com capacitor IEC 61071 de catálogo. Restrições: a aprovação do THD depende do amortecimento suposto (medir no comissionamento ou prever amortecimento RC quando os alertas de baixa ordem passarem do limite); corrigir o limite de 1,10 UN contínuo para capacitor IEC 60831; mancal e modo comum são estimativas com premissas sem fonte.
