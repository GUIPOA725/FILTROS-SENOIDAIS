# Filtro ativo (AHF/SVG): o que os fabricantes publicam e o que a literatura diz

Pesquisa de 28–29/12/2026 para o modelo ATP da plataforma e para o artigo da CASAN. Marcação de confiabilidade:
**[LIDO]** texto completo lido; **[RESUMO]** só resumo/registro; **[TRECHO]** só trecho de busca (conferir antes de citar).
Itens não abertos: Peng 1998 (só resumo), Lascu 2007/2009 (só registro), CIGRE TB 719. Não foi encontrado documento de
fabricante com os capacitores X/Y do WEG CFW-11, Danfoss, ABB ACS880, Vacon NX ou Siemens.

## A. Fabricantes

### A.1 Danfoss AAF 007 (SiC, 35/55/100/150 A) [LIDO] – Operating Guide AQ448528300938en-000201 (08/2025)
https://assets.danfoss.com/documents/528635/AQ448528300938en-000201.pdf
- Padrão: malha aberta, TC no lado da carga; malha fechada (lado da rede) por configuração (§7.4, p. 44–45; tab. 21, p. 65).
- Modos (p. 64): Auto (procura o ótimo, usa detecção de ressonância, ajustes por ordem são máximos); Manual; Completely.
- Detecção de ressonância (§1.5, p. 9): o filtro altera a impedância da rede e pode amplificar ressonâncias; a detecção evita.
- Até a 60ª ordem; 50/60 Hz ± 2 Hz; pré-distorção máxima THDu 8 % (§5.1, p. 20).
- Chaveamento 40–60 kHz; resposta 0,02 ms; acomodação 5 ms; até 8 módulos por jogo de TC; TC só 5 A (§5.8–5.9, p. 29).
- Perdas a 100 %: 556/833 W (35/55 A), 1283/2120 W (100/150 A).
- Bancos de capacitores (§7.9, p. 55): só dessintonizados (abaixo da 3ª), a montante, ou TC que não meça a corrente do banco.
- **Redução de corrente por ordem (tab. 3, p. 20–21), fração da nominal:**

| Ordem | 35 A | 55 A | 100 A | 150 A | | Ordem | 35 A | 55 A | 100 A | 150 A |
|---|---|---|---|---|---|---|---|---|---|---|
| 1–13 | 1,00 | 1,00 | 1,00 | 1,00 | | 37 | 0,72 | 0,64 | 0,35 | 0,47 |
| 14 | 1,00 | 1,00 | 0,93 | 1,00 | | 38 | 0,70 | 0,63 | 0,34 | 0,45 |
| 15 | 1,00 | 1,00 | 0,87 | 1,00 | | 39 | 0,69 | 0,61 | 0,33 | 0,45 |
| 16 | 1,00 | 1,00 | 0,82 | 1,00 | | 40 | 0,67 | 0,60 | 0,33 | 0,44 |
| 17 | 1,00 | 1,00 | 0,77 | 1,00 | | 41 | 0,65 | 0,58 | 0,32 | 0,43 |
| 18 | 1,00 | 1,00 | 0,72 | 0,95 | | 42 | 0,64 | 0,57 | 0,31 | 0,41 |
| 19 | 1,00 | 1,00 | 0,68 | 0,92 | | 43 | 0,63 | 0,56 | 0,30 | 0,40 |
| 20 | 1,00 | 1,00 | 0,65 | 0,87 | | 44 | 0,61 | 0,55 | 0,30 | 0,39 |
| 21 | 1,00 | 1,00 | 0,62 | 0,81 | | 45 | 0,60 | 0,53 | 0,30 | 0,39 |
| 22 | 1,00 | 1,00 | 0,59 | 0,79 | | 46 | 0,59 | 0,52 | 0,29 | 0,38 |
| 23 | 1,00 | 1,00 | 0,57 | 0,75 | | 47 | 0,58 | 0,51 | 0,28 | 0,37 |
| 24 | 1,00 | 0,98 | 0,54 | 0,72 | | 48 | 0,57 | 0,50 | 0,27 | 0,36 |
| 25 | 1,00 | 0,94 | 0,52 | 0,69 | | 49 | 0,56 | 0,49 | 0,27 | 0,35 |
| 26 | 1,00 | 0,90 | 0,50 | 0,67 | | 50 | 0,55 | 0,48 | 0,26 | 0,35 |
| 27 | 0,97 | 0,87 | 0,48 | 0,65 | | 51 | 0,54 | 0,47 | 0,26 | 0,34 |
| 28 | 0,94 | 0,84 | 0,47 | 0,62 | | 52 | 0,53 | 0,47 | 0,25 | 0,33 |
| 29 | 0,91 | 0,81 | 0,45 | 0,60 | | 53 | 0,52 | 0,46 | 0,25 | 0,33 |
| 30 | 0,88 | 0,79 | 0,43 | 0,58 | | 54 | 0,51 | 0,45 | 0,24 | 0,32 |
| 31 | 0,85 | 0,76 | 0,42 | 0,56 | | 55 | 0,50 | 0,44 | 0,24 | 0,32 |
| 32 | 0,83 | 0,74 | 0,41 | 0,54 | | 56 | 0,49 | 0,44 | 0,24 | 0,32 |
| 33 | 0,80 | 0,72 | 0,40 | 0,53 | | 57 | 0,49 | 0,43 | 0,23 | 0,31 |
| 34 | 0,78 | 0,70 | 0,38 | 0,51 | | 58 | 0,48 | 0,42 | 0,23 | 0,31 |
| 35 | 0,76 | 0,68 | 0,37 | 0,50 | | 59 | 0,47 | 0,42 | 0,22 | 0,30 |
| 36 | 0,74 | 0,66 | 0,36 | 0,48 | | 60 | 0,47 | 0,41 | 0,22 | 0,30 |

  A tabela é por ordem, sem distinguir 50/60 Hz. Acima do joelho cai como ≈ 1/h (≈ 13×100 A e 17×150 A em ordem·ampère).
  **É a única base numérica publicada para o limite de corrente × ordem de um módulo SiC de 100–150 A.**

### A.2 Danfoss VLT AAF 006 (IGBT, 190–400 A) [LIDO] – MG90V302 (09/2014)
https://assets.danfoss.com/documents/271628/AQ361180646341en-000501.pdf
- Modos (par. 300-00): Overall (até a 40ª, mais equilíbrio e flicker) e Selective (só 5, 7, 11, 13, 17, 19, 23, 25).
- TC no PAC (padrão) ou na carga (par. 300-26, p. 23). LCL embutido (p. 20); até 4 unidades por jogo de TC.
- Chaveamento médio 3,0–4,5 kHz (progressivo); resposta < 0,5 ms; acomodação < 20 ms; rendimento 97 %.
- Máximo por ordem (% da nominal, ≈ p. 80): 5ª 70; 7ª 50; 11ª 32; 13ª 28; 17ª 20; 19ª 18; 23ª 16; 25ª 14; pares 3–10; total 90 %.
- Com banco de capacitores de qualquer tipo: obrigatório modo seletivo; banco dessintonizado abaixo da 3ª, a montante (§4.2.10).
- THDv de fundo até 10 %; melhor THDi < 4 %; projetado para IEEE 519 com Isc/IL > 20.

### A.3 Schaffner/TE ecosine active sync [LIDO – folha de dados 2025]
- NPC 3 níveis IGBT, 16 kHz; resposta < 100 µs; até a 50ª (pares e ímpares); THDi < 5 %; TC na rede ou na carga.
- Sobrecarga 150 A por 10 ms por módulo de 60 A (2,5×); perdas < 1300 W por módulo; −3 %/K de 40 a 50 °C.
- O manual Rev 3.0 tem a §6.6 "corrente máxima por ordem" (p. 27) – **não obtido** (baixar manualmente).

### A.4 Merus A2 [LIDO – folha 1-26]
- FFT em tempo real; modos: todas as harmônicas; todas menos a fundamental; selecionável (Standard = DFT; Drives = SRF).
- 2ª–50ª; ajuste individual só até a 25ª. NPC 3 níveis, 20 kHz, perdas < 2,3 %; reação < 50 µs; resposta < 100 µs.
- Desempenho: < 5 % THDi típico; < 3 % quando a harmônica da carga > 50 % do módulo **e a carga tem > 3 % de impedância indutiva**.

### A.5 Comsys ADF [LIDO – folhas P300 G3, P100N, P200]
- Malha fechada, aberta e sem sensor; até a 49ª individual; redução > 98 %; resposta < 1 ms. P200: 50 Hz–5 kHz, "eliminação de
  ressonância", compensa sem TC. Frequência de chaveamento e topologia não publicadas.

### A.6 Schneider AccuSine PCS+ [LIDO – manual NHA41798-02]
- **Toda carga geradora de harmônicas precisa de reator de linha ≥ 3 % ou indutor CC ≥ 3 %; retificador a SCR: reator ≥ 3 %**
  (p. 14 e 67, com aviso de dano ao equipamento). Sem capacitores a jusante dos TC principais.
- Cabos e seccionadoras a 125 % da corrente do filtro (efeito pelicular, p. 36).
- [TRECHO] IGBT 3 níveis, FFT; malha fechada < 3 % THDi; aberta < 5 % TDD; desliga a ordem ao detectar ressonância; até a 51ª.

### A.7 TDK PQSine S [LIDO]
- FFT, FFT inteligente e potência reativa instantânea; proteção de ressonância; 2ª–51ª, 0–100 % por ordem; IGBT 3 níveis 20 kHz;
  reação < 50 µs, resposta < 5 ms; redução por ordem: "consultar a TDK".

### A.8 Sinexcel Ultra e P5 [LIDO – folhas de especificação]
- FFT, FFT inteligente, potência reativa instantânea; TC na carga ou na rede; **supressão de ressonância; auto-ajuste; compensação
  de THDu sem TC** (modo por tensão). 2ª–50ª por ordem com amplitude. Chaveamento médio 40 kHz, até 90–95 kHz.
- Resposta rápida < 50 µs; completa < 5 ms; compensação > 97 %; redução só por temperatura e altitude.
- Manual do usuário Ultra V3.0 (> 10 MB) não aberto: https://shop.fortop.co.uk/files/ultra-ahf-user-manual-v30_3826264438140.pdf

### A.9 Delta PQC APF [LIDO – manual]
- DSP + FPGA; malha aberta ou fechada; por ordem com amplitude e ângulo ("Theta"); ajuste de amortecimento de ressonância.
- 3 níveis; resposta < 100 µs, completa < 10 ms; THDv < 3 % e THDi < 5 % **com THDv de fundo < 1 % em vazio**; tolera THDv 15 %.

### A.10 CoEpower [site do fabricante] e outros
- CoEpower: 2ª–50ª; resposta completa 10 ms; THDi < 5 %; taxa de filtragem até 95 %; 3 níveis declarado só no módulo de 800 V.
- MR GRIDCON ACF [TRECHO]: seletivo até a 51ª; 3 níveis, 12 IGBT; modo de controle por tensão; faixa até 2,5 kHz (3 kHz em
  60 Hz); módulos SHU até 10 kHz. ABB PQFS [TRECHO]: 20 ordens (3 fios), malha fechada, > 97 %. REVCON RHF-Active: até a 61ª.

### A.11 Síntese
- Só a Danfoss publica redução por ordem; só a MR dá a faixa em Hz para 50 e 60 Hz; os demais dão o limite por ordem.
- Exigência de reator explícita: Schneider (≥ 3 %, obrigatório) e Merus (condição de desempenho, > 3 %); EPRI e Hammond idem.
- Nenhum manual dá limite de entalhe ou de dv/dt. Supressão/detecção de ressonância: Danfoss, Sinexcel, TDK, Delta, Comsys P200,
  Schneider (desliga a ordem). Modo por tensão: Sinexcel (THDu sem TC), MR, Comsys (sem sensor).

## B. Literatura

### B.1 Entalhes de comutação excitando a ressonância da rede
- Electrotek PQS0320 (2003) e PQS0506 (2005) [LIDO, reprodução em powerquality.blog]: entalhes em rede fraca excitam a
  frequência natural (capacitância de linha/cabo/banco ∥ indutância da fonte), seis vezes por ciclo. Casos: ≈ 60ª (3,6 kHz) com
  12 km de linha de 25 kV; ≈ 35ª (2,1 kHz) em 34,5 kV. A oscilação não é múltipla de 60 Hz (espalha por várias ordens).
  Passa-alta "não amortece o suficiente"; banco de capacitores desloca a ressonância para baixo. 18 pulsos não removeu.
- Tang, McGranaghan et al., IEEE TPWRD 11(3), 1996, doi 10.1109/61.517503 [RESUMO].
- Ghandehari e Shoulaie, IEEE TPEL 24(9), 2009, doi 10.1109/TPEL.2009.2021058 [RESUMO]: expressões da profundidade do entalhe e
  da frequência de oscilação (impedâncias, bancos, snubbers).
- Ganjavi, Zare, Davari et al., EPE'20, doi 10.23919/EPE20ECCEEurope43536.2020.9215815 [LIDO]: única fonte que põe ressonância
  de filtro EMC de inversor em 1,8–2,8 kHz (laço de MODO COMUM de inversor de 5,5 kW). Filtros projetados para 0–2 kHz e
  150 kHz–30 MHz "podem gerar ressonâncias" em 2–150 kHz.
- Limites de entalhe IEEE 519 (via fonte secundária, tab. C-1 de 2014): sistema geral 20 % e 22 800 V·µs a 480 V (≈ 18 050 a 380 V).
- Estimativa do agente (não é literatura): com 2 × 1000 kVA a 5 % (≈ 9,6 µH), oscilar em 2,3 kHz pede ≈ 500 µF por fase no lado
  BT; Cx de 5–15 µF oscilaria acima de 10 kHz. Logo a ressonância da CASAN vem da capacitância de MT refletida – coerente com
  o modelo calibrado (C_mt 200 nF, ≈ 2,68 kHz).

### B.2 Capacitores EMC de inversores e impedância em 2–150 kHz
- ABB DOCIIMRFIS902 (filtro RFI EPCOS B84143-A1000-S9, 1000 A) [LIDO]: C(L–L) 4,60–6,93 µF; C(L–terra) 2,12–3,20 µF
  (colunas da tabela a conferir no PDF). **Único número de fabricante para Cx/Cy de inversor grande.**
- Ganjavi et al., IEEE JESTPE 10(1), 2022, doi 10.1109/JESTPE.2020.3006878 [LIDO parcial]: modelo de modo comum com CyAC, CyDC,
  Ldc e motor, validado.
- Letha, Rönnberg, Bollen, Energies 14(4) 1093, 2021 [LIDO]: cabos de MT 0,2–0,6 µF/km; modelo concentrado vale até ≈ ¼ da
  frequência de ressonância; impedância na ressonância cai de > 144 Ω (vazio) para ≈ 4 Ω (com carga).
- CIGRE TB 799 (2020) [RESUMO]: supra-harmônicas vêm de PWM não sincronizado; num parque de 10 unidades a emissão em 19 kHz
  somou 5–10 × a de uma unidade.

### B.3 AHF paralelo com retificador a diodos e o reator de linha
- Peng, IEEE IAS Mag. 4(5), 1998, doi 10.1109/2943.715502 [RESUMO]: carga tipo fonte de tensão (capacitor CC): o filtro paralelo
  "aumenta a corrente harmônica e pode causar sobrecorrente na carga".
- Akagi, Bull. Pol. Acad. Sci. 54(3), 2006 [LIDO]: o indutor CA na entrada do retificador é "indispensável" (5 % no exemplo);
  malha de corrente com banda até 1 kHz → filtra da 5ª à 25ª; portadora desejável 10 kHz.
- Akagi, PEDES 1996 [LIDO]: caso de campo 300 kVA para oito inversores de 75–150 kW em trafo de 1200 kVA 6,6 kV/440 V: THDi
  38,4 → 7,4 %; 5ª 33,4 → 5,3 %; THDv 7,3 → 2,7 %. Detecção de tensão (iAF = Kv·vh) é estável em qualquer ponto.
- Asiminoaei, Kalaschnikow, Hansen, Blaabjerg, "Commutation effect of ASDs due to installation of active harmonic filters"
  [RESUMO]: com o AHF as harmônicas dos inversores AUMENTAM (muda a comutação dos diodos) → base da nossa iteração carga ↔ filtro.
- EPRI 1016474 (AccuSine, 2008) [LIDO]: pré-requisito reator ≥ 3 % em cada carga não linear. Caso de guindastes: 3 × 300 A no
  lugar de passivos de 5ª (que davam FP capacitivo e sobretensão): THDi 23 → < 5 %; THDv > 4 → < 3 %.

### B.4 Compensação seletiva, atraso e ordens altas
- Lascu, Asiminoaei, Boldea, Blaabjerg, IEEE TPEL 22(5), 2007 e IEEE TIE 2009 (doi 10.1109/TIE.2008.2006953) [RESUMO]:
  controladores ressonantes, um por harmônica.
- Yepes et al., IEEE TPEL 25(7), 2010, doi 10.1109/TPEL.2010.2041256 [RESUMO + tese]: discretização desloca o pico ressonante;
  projeto por margem de fase falha quando a frequência ressonante é alta frente a fs.
- Zhou, Yang, Blaabjerg, ECCE 2014, doi 10.1109/ECCE.2014.6953615 [LIDO]: controle repetitivo = banco infinito de ressonantes
  + avanço de fase; exige passa-baixa Q(z) que retira de propósito a ação nas ordens altas.
- Chou et al., Electronics 14(20) 4028, 2025 [LIDO]: **atraso ≈ 1,5 período de controle**; sem compensação margem −70,6°
  (diverge); com compensação 57,4°.
- Bing et al., Energies 12(11) 2084, 2019 [LIDO]: APF real de 75 kVA usa avanço z^k com k = 7, passa-baixa 1500 Hz, Q = 0,95.
- Hou, Wu, Liu, Xu, Elektronika ir Elektrotechnika 20(5), 2014, doi 10.5755/j01.eee.20.5.3910 [LIDO]: fatores de compensação de
  módulo e fase por harmônica para o LCL; a ressonância do LCL deve ficar 50 % acima da banda de compensação.
- Conta do agente: atraso de 1,5·Ts = 360°·f·1,5/fs → na 50ª (3 kHz): 81° com fs 20 kHz e 162° com 10 kHz; em 2,3–2,7 kHz com
  20 kHz: 62–73°. Sem avanço por harmônica a injeção fica em quadratura ou oposição (soma em vez de cancelar).

### B.5 Estabilidade com ressonância e carga capacitiva
- Bing et al. 2019 [LIDO]: APF que mede a corrente da carga extrai a corrente ressonante do capacitor e a reinjeta
  (realimentação positiva). Protótipo 75 kVA: THDi 29,6 % sem APF; 5,6 % com; **93,8 % ao ligar 366,5 µF na carga**.
- Hou, Wang, Wu, Xu, Energies 15(9) 3125, 2022 [LIDO]: "oscilação autoexcitada" quando há capacitor dentro da corrente medida e
  a ressonância está na banda; condição ωr·T < π/3 (amostrar ≥ 6 × a ressonância); correções: seletivo fora da ressonância,
  resistor virtual, ou reator série > 6 % no ramo do capacitor.
- Lei, Qin, Li, Bauer, He, IEEE TIE 68(12), 2021, doi 10.1109/TIE.2020.3044750 [LIDO parcial] e Zenodo 3585719 [LIDO]: admitâncias
  do SAPF e da carga acopladas; instável em 1,48, 2,9 e 3,17 kHz ao ligar o SAPF – **o modelo convencional (carga = fonte de
  corrente ideal) não prevê**.
- Lee, Wang, Li, Guerrero, IEEE TIE 2015, doi 10.1109/TIE.2014.2347008 [LIDO parcial]: híbrido com condutância variável; atraso
  modelado como T + T/2.
- Wada, Fujita, Akagi, IEEE TIA 38(4), 2002 [TRECHO]: filtro no meio do alimentador baixa numa barra e sobe em outra.
- Tan et al., PLoS ONE 11(6) e0157057, 2016 [LIDO, simulação]: R-APF tradicional elimina no máximo metade da corrente.

### B.6 LCL de unidades de porte comercial
- Hou et al. 2014 [LIDO]: APF 100 kVA, 380 V, CC 760 V, fsw 5 kHz: **L1 0,3 mH; L2 0,075 mH; C 90 µF; R 0,5 Ω (estrela)**;
  ressonância ≈ 1,5 kHz. Hou et al. 2022: L1 0,3 mH; L2 0,08–0,125 mH; C 60–90 µF; R série 1 Ω.
- Roveri, Mallemaci, Mandrile, Bojoi, IEEE OJIA 7, 2026, doi 10.1109/OJIA.2026.3658742 [TRECHO; baixar em
  https://iris.polito.it/handle/11583/3007550]: APF industrial de 100 kVA, procedimento de projeto do LCL.
- Tang, Loh et al., IEEE TIE 59(3), 2012, doi 10.1109/TIE.2011.2167117 [RESUMO]. Não achado: LCL de unidade SiC de 100–150 A.

### B.7 Supra-harmônicas e casos de campo
- Hoevenaars, Farbis, McGraw, IEEE IAS Mag. 26(5), 2020, doi 10.1109/MIAS.2020.2982484 [LIDO; autores de fabricante de passivo]:
  APF de 450 A em linha de teste com retificadores: THDv < 1 %, mas componentes **entre a 39ª e a 43ª (2,3–2,6 kHz)** ressoaram
  com uma fonte CC em outro andar; sumiu com o APF desligado; trocar o reator do LCL não resolveu; APF desativado.
  LCL sintonizado perto de 1 kHz pode ressoar com a rede na 11ª ou 13ª.
- ETE Corvallis (ES&E Magazine, 2005) [LIDO, imprensa técnica]: inversores com reator 3 %; AccuSine 50 A: TDD 5–7 % com um
  inversor e 18–21 % com dois (filtro subdimensionado).
- Não achado: comparação de campo revisada por pares passivo × ativo em estação de água/esgoto com inversores → **lacuna que o
  artigo da CASAN preenche**.

## C. O que isso muda no modelo ATP da plataforma
1. Limite de corrente por ordem: usar a tabela Danfoss AAF 007 como referência publicada para módulo SiC de 100–150 A
   (campo `derating_ordem` de `RedeHF`); para CoePower/Sinexcel fica como PREMISSA até o fabricante responder.
2. Atraso do controle digital: 1,5 período de amostragem, com avanço de fase por harmônica (Chou 2025; Bing 2019; Lee 2015).
3. LCL de referência para 100 kVA (Hou 2014/2022) para conferir a ordem de grandeza do LCL adotado por módulo.
4. A carga NÃO pode ser fonte de corrente ideal (Lei 2021; Asiminoaei): manter retificador real e iterar/fechar a malha.
5. Capacitores a jusante do TC (Cx dos inversores, passivos) entram na corrente medida: risco de realimentação positiva em
   malha aberta (Bing 2019; Hou 2022) – verificar em cada estudo.
6. Reator ≥ 3 % no inversor é exigência de Schneider/EPRI/Merus – coerente com a condição já posta no caso Fraport.
7. Portadoras de inversores independentes não são sincronizadas (CIGRE TB 799) – um circuito por inversor, cada um com a sua.

## MODELS × TACS no ATP para AHF/STATCOM (pesquisa de 29/12/2026)

Amostra pequena (só 2 fontes são de filtro ativo; o resto é STATCOM/DSTATCOM/DVR/inversor).

- TACS puro: Aredes, Watanabe et al., IPST 2003 (AHF, histerese, ~10 kHz) [lido]; Rojas-Cubides, DYNA 2015 (DSTATCOM 12 pulsos) [resumo]; Martinez, CCPQ 2003 (DVR) [trecho].
- Misto MODELS + TACS: Sierra Rodríguez, UIS 2006 (STATCOM, SVPWM em MODELS, PI em TACS, chaves tipo 13, passo 5 µs) [trecho]; Luchini et al., IPST 2023 (inversor equivalente) [lido].
- MODELS puro: exemplo oficial do ATPDraw Exa_25 (inversor PV, script único VSICTRLUQ, Høidalen 2018, passo 1 µs) [resumo].
- Dubé, Users Guide to MODELS (1996) [resumo]: o TACS abre malhas com bloco não linear e insere atrasos de um passo; o MODELS usado como controle também atua no passo seguinte.
- Aredes 2003: um passo de atraso entre medição e comando da chave; resistor mínimo para chaves controladas não ficarem no mesmo nó.
- Não foi achada fonte em ATP com compensação seletiva por ordem, atraso de cálculo de 1 a 1,5 período ou ponte de 3 níveis: essa parte do nosso nível "completo" é trabalho próprio e precisa de validação própria.

Decisão: controle do nível "completo" em MODELS (um script por grupo de módulos), chaves tipo 13 comandadas pelas saídas do MODELS (declaradas como fontes TACS tipo 27); o TACS fica para os inversores das cargas, como já estava.

Verificado no nosso ATP (tpbig), passo a passo de 0,2 µs:
- 1 µΩ entre a ponte e o medidor faz o ATP tratar o nó como flutuante e aterrá-lo (usar 1 mΩ);
- diodo ideal em paralelo com chave fechada leva um passo para abrir: põe o capacitor em curto a cada troca (diodos só na pré-carga);
- chaves controladas ligadas ao mesmo nó não fecham no mesmo passo: cada chave com o seu resistor de 1 mΩ.
