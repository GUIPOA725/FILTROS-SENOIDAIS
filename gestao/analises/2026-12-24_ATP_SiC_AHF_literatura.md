# Modelo ATP do AHF SiC (CoePower Edge, 150 A, 400 V, 40 kHz): base na literatura aberta

Data da pesquisa: 24/12/2026. Escopo: o que a literatura aberta permite fixar no modelo ATP do filtro ativo shunt SiC (fsen/atp_ativo.py), já que o fabricante não abre o modelo interno.

**Legenda**
- **[VERIFICADO]**: li o trecho na fonte (texto completo ou página do fabricante).
- **[NÃO VERIFICADO]**: só tive acesso a resumo, snippet de busca ou fonte secundária.
- **[DERIV]**: conta feita aqui a partir de valores citados. A fórmula vai junto.
- **[NÃO ENCONTRADO]**: procurei e não achei.

**Complementa, sem repetir:**
- `2026-12-24_SiC_x_IGBT_AHF_SVG.md`: perdas, Esw, RDS(on), regra fsw/fres, faixas de fsw "EMI-friendly" da Wolfspeed, curto-circuito.
- `2026-12-24_Sinexcel_SiC.md`: dados do Ultra AHF.

**Bloqueios de acesso** (ResearchGate não foi usado; procurei as mesmas obras por DOI ou repositório):
- Bloquearam a leitura automática: trepo.tuni.fi (tese Routimo), core.ac.uk, iris.polito.it, iris.unitn.it, re.public.polimi.it, digibuo.uniovi.es e a cópia do Akagi 2005 (ethw.org). Os itens que dependem deles ficam [NÃO VERIFICADO].
- Os PDFs de Aalborg (vbn.aau.dk), IPST, Strathclyde, Wolfspeed, Danfoss e KTU foram baixados e lidos com pdftotext.

---

## 0. Conclusão rápida

1. **Ninguém publica o "interior" de um AHF SiC comercial.** CoePower não tem nada na web aberta. Sinexcel, Danfoss e MTE publicam fsw, ordens compensadas e tempo de resposta. Nenhum publica topologia do produto SiC, LCL, taxa de amostragem ou atraso.
2. **O ponto fraco que mais pesa é o atraso digital somado à detecção ideal, não o chaveamento ideal.**
   - Com o atraso usual de 1,5 amostra sem compensação, o resíduo na 50ª ficaria entre 35 e 69 % [DERIV].
   - A Sinexcel declara mais de 95 % de compensação na faixa da 31ª à 51ª. Para isso, o atraso precisa estar compensado com erro de fase abaixo de cerca de 3° [DERIV].
   - Logo, o modelo precisa de amostragem + atraso + compensação de fase parametrizados. Sem eles, o "ideal" esconde a principal fonte de erro do equipamento real.
3. **2 ou 3 níveis: as duas são plausíveis.**
   - A Sinexcel anuncia "3-level Topology" no site, sem dizer em qual linha.
   - Os trabalhos acadêmicos com SiC 1200 V em 400 V usam 2 níveis.
   - O modelo deve ter as duas opções. O de 2 níveis com portadoras em fase continua sendo o limite conservador para o ripple.
4. **dv/dt finito não afeta a faixa de 2 a 150 kHz.** A 2ª quina do espectro trapezoidal fica na casa de MHz [DERIV]. O chaveamento ideal é adequado para supraharmônicos. O dv/dt só importa num subestudo de modo comum/EMI acima de 150 kHz.
5. **Validação.** Não encontrei nenhum caso aberto que dê transformador (kVA, Z%) + inversor de 6 pulsos com indutor CC + APF + THDi medido antes e depois com todos os dados.
   - Os dois melhores parciais são Energies 18(3):556 (2025) e Hou et al. (2014).
   - A validação definitiva só sai de ensaio de campo/comissionamento ou de relatório de ensaio do fabricante (§7c).

---

## 1. Produtos comerciais SiC: o que as fontes dizem

| Produto | Topologia | fsw | Filtro de saída | Controle / amostragem | Paralelo | Fonte |
|---|---|---|---|---|---|---|
| CoePower Edge (E-AHF) | [NÃO ENCONTRADO] | [NÃO ENCONTRADO] na web; o briefing do fabricante diz 40 kHz, até 90 kHz | [NÃO ENCONTRADO] | [NÃO ENCONTRADO] | CAN, TC só no mestre (informação do cliente) | busca sem resultado do fabricante |
| Sinexcel Ultra (SiC) | Não diz na página do Ultra. A página geral de AHF tem a seção "3-level Topology" ("One more output level, less ripple current content"), sem dizer a linha. **[VERIFICADO]** | "Average 40kHz, up to 95kHz" **[VERIFICADO]** | não informado | Ordens "2nd to 50th, selectable for each order, amplitude ajustment"; reação "< 50us", resposta "< 5ms"; TC "Load / Supply side" **[VERIFICADO]** | "Unlimited" **[VERIFICADO]** | https://en.sinexcel.com/power/P5.php ; https://en.sinexcel.com/power/ahf.php |
| Sinexcel BLADE (SiC, 5–15 A) | não informado | "average 50KHz, up to 90KHz" **[VERIFICADO]** | – | – | – | https://en.sinexcel.com/power/ahf.php |
| Danfoss AAF 007 (SiC) | não informado | "40 kHz - 60 kHz" **[VERIFICADO]** | não informado | "Selective harmonic mitigation", "Automatic detection of resonances", "Adaptation of switching frequency" **[VERIFICADO]** | "Parallel multiple modules … utilizing the same current measurements" **[VERIFICADO]**; até 4 × 150 A | Fact sheet AM424046423864en-US0402 (2024.05), p.1–2: https://assets.danfoss.com/documents/396428/AM424046423864en-US0402.pdf |
| Wolfspeed para Sinexcel P5 | Cita só "WolfPACK" SiC; sem número de peça nem topologia **[VERIFICADO]** | – | – | – | – | https://wolfspeed.com/knowledge-center/article/wolfspeed-and-sinexcel-deliver-silicon-carbide-to-power-quality-solutions |
| FREEDM/NCSU, AHF SiC 150 A (acadêmico) | Inversores intercalados, módulo six-pack Wolfspeed 1,2 kV, 100 kHz **[NÃO VERIFICADO]** (snippet; o PDF deu 404) | 100 kHz | – | – | intercalado | https://www.freedm.ncsu.edu/wp-content/uploads/2018/06/2018-FREEDM-Poster_AHF_v1_DR-Dhrubo-Rahman.pdf |
| Voldoire et al., Electronics 2025 (acadêmico, SiC) | **2 níveis**, ponte completa VSI **[VERIFICADO]** | 16 e 100 kHz | indutor L (valor não dado) | não detalhado; PLECS | – | https://www.mdpi.com/2079-9292/14/10/1972 (§2, Tab. 1) |

**Intercalação entre módulos (genérico, não CoePower):**
- Patente US11404954 (Carrier): mestre-escravo. O mestre envia pulsos do clock PWM pela rede para o escravo operar com portadora defasada de 180° **[NÃO VERIFICADO]** (snippet). https://patents.google.com/patent/US11404954
- Asiminoaei, Aeloiza, Enjeti, Blaabjerg, IEEE TIE 55(3) 2008, DOI 10.1109/TIE.2007.907671: APF intercalado, 2 VSIs com barramento comum, protótipo de 10 kVA/400 V **[NÃO VERIFICADO]** (resumo).
- Aalborg (UPS modular com APF): os valores de compensação vão por CAN porque o atraso de comunicação é pequeno **[NÃO VERIFICADO]** (snippet). https://vbn.aau.dk/ws/files/210193647/ECCEAisaFinal_2.pdf
- **Latência de CAN em AHF comercial: [NÃO ENCONTRADO].**

---

## 2. Controle digital do APF shunt: como modelar no ATP (MODELS)

### 2.1 Atraso de amostragem + cálculo + PWM

**Modelo usual: atraso total de 1,5·Ts.**
- He, Li, Blaabjerg, Wang, IEEE TPEL 29(2) 2014, eq. (19): V_PWM = e^(−1,5·Ts·s)·V*_PWM. O texto explica: "one sampling period processing delay and half sampling period voltage modulation delay". A Tabela de parâmetros traz amostragem/chaveamento de 20 kHz/10 kHz (dupla amostragem) **[VERIFICADO]**. Preprint: https://vbn.aau.dk/ws/files/176784757/Preprint_Version.pdf (p.4).
- Peña-Alzola, Liserre, Blaabjerg et al., IEEE TII 2014, eq. (8): atraso computacional e^(−sTs) × ZOH do PWM (1−e^(−sTs))/(sTs). Considera Ts = 1/fsw, com amostragem síncrona e cálculo em um período PWM **[VERIFICADO]**. https://strathprints.strath.ac.uk/70302/1/Pena_Alzola_etal_IEEE_TOII_2014_Robust_design_of_LCL_filters_for_active_damping_in_grid.pdf (§III.B)
- Buso & Mattavelli, *Digital Control in Power Electronics* (Morgan & Claypool, 2006/2015) é a referência clássica desse modelo **[NÃO VERIFICADO]**: não li o livro nesta pesquisa.

**[DERIV] Defasagem na harmônica h:** φ_h = 360°·h·f1·1,5·Ts (f1 = 60 Hz).

| fsw = 40 kHz | Ts | 1,5·Ts | φ na 25ª (1,5 kHz) | φ na 50ª (3 kHz) |
|---|---|---|---|---|
| amostragem simples (fs = fsw) | 25 µs | 37,5 µs | 20,3° | 40,5° |
| amostragem dupla (fs = 2·fsw) | 12,5 µs | 18,75 µs | 10,1° | 20,3° |

**[DERIV] Resíduo de uma injeção em malha aberta com atraso não compensado:** |1 − e^(−jφ)| = 2·sen(φ/2).
- φ = 20,3° dá 35 % de resíduo.
- φ = 40,5° dá 69 % de resíduo.
- Para resíduo < 5 % (a ">95 %" declarada pela Sinexcel na 31ª–51ª), o erro de fase precisa ficar abaixo de 2·asen(0,025) ≈ 2,9°.
- **Conclusão:** o produto real compensa o atraso (avanço de fase por harmônica ou predição). O modelo deve representar essa compensação com o erro residual como parâmetro, e não omitir o atraso.

**Compensação por harmônica, com evidência aberta:**
- Hou, Wu, Liu, Xu, Elektronika ir Elektrotechnika 20(5) 2014: SRF por harmônica + FPB, com avanço de fase θkc e fator de amplitude Mck na Park inversa (Tab. III: θkc = 0,0071/0,0201/0,0853/0,1497 rad e Mck = 1/1,0503…1/1,3946 para 5ª/7ª/11ª/13ª). No experimento, o THD da rede cai de 22,2 % para 15,1 % com a correção **[VERIFICADO]**. http://dx.doi.org/10.5755/j01.eee.20.5.3910 (PDF: https://eejournal.ktu.lt/index.php/elt/article/view/3910/3636)
- Mattavelli, "A closed-loop selective harmonic compensation for active filters", IEEE TIA 37(1) 2001: controladores em SRF por harmônica, malha fechada na corrente de linha **[NÃO VERIFICADO]** (o PDF não abriu).
- Lascu, Asiminoaei, Boldea, Blaabjerg, IEEE TPEL 22(5) 2007 (controle seletivo com controladores ressonantes) e IEEE TIE 2009, DOI 10.1109/TIE.2008.2006953 (resposta em frequência de 4 estruturas) **[NÃO VERIFICADO]**.
- Yepes et al., IEEE TPEL 26(2) 2011, DOI 10.1109/TPEL.2010.2066290: ressonante com "leading angle" para compensar o atraso. O de 2010 (TPEL 25(7)) testa num APF monofásico **[NÃO VERIFICADO]**.

### 2.2 Detecção de harmônicas

- Asiminoaei, Blaabjerg, Hansen, "Detection is key", IEEE IA Magazine 13(4) 2007, DOI 10.1109/MIA.2007.4283506. O primeiro autor era da Danfoss Drives. Conclusão: o estágio de filtragem numérica do detector define precisão e dinâmica. O artigo propõe simular o detector desacoplado do modelo do filtro **[NÃO VERIFICADO]** (resumo).
- Métodos citados na tese de Asiminoaei (Aalborg 2006): potência instantânea, SRF fundamental e por harmônica, integradores harmônicos generalizados **[NÃO VERIFICADO]** (resumo). https://vbn.aau.dk/en/publications/estimation-and-reduction-of-harmonic-currents-from-power-converte
- DFT deslizante: janela de 1 ciclo é a escolha típica para dinâmica rápida; a latência é de até 1 ciclo **[NÃO VERIFICADO]** (secundária). https://gesep.ufv.br/wp-content/uploads/2018/09/Artigo_Heverton.pdf ; https://mdpi.com/1996-1073/16/3/1453
- Fabricantes:
  - A Sinexcel declara seleção e ajuste de amplitude por ordem.
  - A Danfoss declara mitigação seletiva **[VERIFICADO]** (§1).
  - **O método exato (SRF, DFT, ressonante): [NÃO ENCONTRADO] em nenhum fabricante.**

### 2.3 Forma proposta para o bloco MODELS ([DERIV], com base nas fontes acima)

1. **Amostragem:** amostrar i_carga (ou i_rede, se o TC estiver na fonte) e v_barra a cada Ts_a = 1/(k·fsw), com k = 1 ou 2 (parâmetro).
2. **Detecção:** para cada h de 2 a 50, Park em h·θ (θ do PLL) seguida de média móvel de 1 ciclo da fundamental. A média é exata para harmônicas inteiras em regime e dá Ih,d e Ih,q.
   - Alternativa equivalente: DFT deslizante de N = fs_a/f1 pontos.
3. **Referência:** i*_h = −Mh·Park⁻¹(Ih,dq, h·θ + h·ω1·τ_comp). Três parâmetros:
   - τ_comp = atraso que o fabricante compensa: 0 = sem compensação; 1,5·Ts_a = ideal; com erro intermediário para sensibilidade.
   - Mh = ganho por ordem.
   - Seleção de ordens.
4. **Atraso de aplicação:** o comando calculado no instante k vale de k+1 a k+2 (ZOH). Equivale a e^(−sTs)·ZOH, como na eq. (8) de Peña-Alzola.
5. **Paralelo por CAN (TC só no mestre):** referência por módulo = referência total × coeficiente de rateio (método de rateio por coeficiente, [NÃO VERIFICADO], citado no snippet da busca §1), com atraso extra τ_CAN (parâmetro: 0, 1·Ts_a ou 2·Ts_a até o fabricante informar).
6. **TC no lado da carga = malha aberta. TC no lado da fonte = malha fechada.** A Sinexcel aceita os dois [VERIFICADO]. O modelo atual faz malha aberta refinada por iteração (rodadas 2 e 3), o que equivale a uma malha fechada ideal sem atraso. O item 3 substitui isso.

**Observação sobre o ATP:** a interface TACS/MODELS ↔ rede já tem 1 passo de atraso, porque os controles são resolvidos com valores do passo anterior. Aredes et al. destacam isso (IPST 2003, §III) **[VERIFICADO]**. Com Δt = 0,25–0,5 µs, esse atraso é desprezível frente a 1,5·Ts_a.

---

## 3. Filtro LCL para APF de 20 a 40 kHz

**Critérios verificados:**
- **Peña-Alzola et al. 2014** (link no §2.1) **[VERIFICADO]**:
  - "fres should be halfway between fbw and fsw", o que dá rf = fsw/fres ≈ 4,5 (§III.A).
  - Com amortecimento ativo, rf ótimo ≈ 3,1 (corrente do capacitor) ou 3,2 a 3,4 (lead-lag). Mínimo rf = 2.
  - Abaixo de rf = 6, o sinal do ganho de amortecimento se inverte (eq. 13).
  - rl = Lg/L = 1 corresponde à mínima energia armazenada.
- **Hou et al. 2014**, específico de APF **[VERIFICADO]** (§III.C–E):
  - A ressonância deve exceder a banda de compensação em 50 % e ficar abaixo de fsw/2.
  - Capacitor: corrente reativa < 5 % da capacidade.
  - Atenuação do ripple: < 0,2 (ou < 0,15 em casos exigentes).
  - Exemplo de 200 A/800 V a 5 kHz: L1 0,2 mH, L2 0,07 mH, C 60 µF Δ, R 0,5 Ω, fres 1,13 kHz.
  - Protótipo de 100 kVA: L1 0,3 mH, L2 0,075 mH, C 90 µF, R 0,5 Ω (Y), ζ 0,15, fres ≈ 1,5 kHz.
- **Liserre, Blaabjerg, Hansen**, IEEE TIA 41(5) 2005, DOI 10.1109/TIA.2005.853373 (procedimento original): os percentuais de ripple e de capacitor que costumam ser atribuídos a esse artigo **não foram verificados aqui [NÃO VERIFICADO]**.
- **Valores de LCL de AHF SiC comercial: [NÃO ENCONTRADO].**

**[DERIV] Checagem dos valores atuais do modelo** (por módulo: L1 = 250 µH, C = 10 µF, Rd = 0,7 Ω, L2 = 50 µH):
- Sem a rede: Lp = 41,7 µH, fres ≈ 7,8 kHz.
- Com fsw = 40 kHz, rf ≈ 5,1. Fica dentro de 2 < rf < 6 e atende Hou: fres > 1,5 × 3 kHz = 4,5 kHz e fres < fsw/2 = 20 kHz.
- Com o fs = 20 kHz que está hoje no código, rf ≈ 2,6. É a região em que o atraso digital pesa na estabilidade do amortecimento.
- **Para SiC, o default deve passar a 40 kHz.** O LCL "típico" atual é coerente com 40 kHz, mas continua PREMISSA.

---

## 4. Efeitos do SiC em nível de sistema

**dv/dt**
- Christensen et al. (Aalborg, EPE 2017), p.1: "dv/dt … typically may reach 30kV/µs", "an order of magnitude larger compared to Si IGBT". Medido: 19 a 22 kV/µs em módulo de média tensão **[VERIFICADO]**. https://vbn.aau.dk/ws/files/408850677/commonmodemitigation_preprint.pdf
- Datasheet Wolfspeed CAB016M12FM3 (1200 V): Fig. 25/27/29 dão dv/dt e di/dt em V/ns e A/ns por corrente, Tj e RG. A existência das curvas está **[VERIFICADA]**; o valor numérico não foi extraído com confiança (gráfico). https://assets.wolfspeed.com/uploads/2023/05/Wolfspeed_CAB016M12FM3_data_sheet.pdf (p.8)
- IGBT4 FF150R12RT4 a 150 A/600 V: tr = 0,02 / 0,03 / 0,035 µs e tf = 0,045 / 0,08 / 0,09 µs (25/125/150 °C). São tempos de corrente; o datasheet não traz dv/dt **[VERIFICADO]** (p.2). https://sy-dep-epc-lpc.web.cern.ch/components/datasheets/epc-lpc%20(converters)/FF150R12RT4_IGBT-Module_Infineon.pdf

**[DERIV] Por que o tempo de subida não afeta 2–150 kHz**
- O espectro de um pulso trapezoidal tem a 1ª quina em 1/(π·t_pulso) e a 2ª em 1/(π·tr).
- Com Vdc ≈ 750 V e 20–30 kV/µs, tr ≈ 25–38 ns e a 2ª quina fica em ≈ 8–13 MHz.
- Na faixa de 2 a 150 kHz, a fonte ideal (degrau) e a trapezoidal dão a mesma amplitude nas raias de fsw e seus múltiplos.
- O tr só interessa para modo comum/EMI acima de cerca de 1 MHz (CISPR 11). Isso é coerente com a Wolfspeed ("only in the megahertz range" [FAB], já citado no documento SiC×IGBT §2.4).

**Raias de chaveamento** ([DERIV], teoria de PWM seno-triângulo)
- 1º grupo em fsw (40 kHz) com bandas laterais fsw ± 2f1.
- 2º grupo em 2·fsw ± f1 (≈ 80 kHz).
- Os dois caem na faixa de 2 a 150 kHz.
- Com intercalação entre módulos ou com 3 níveis, a amplitude na barra muda. Por isso o modelo de 2 níveis com portadoras em fase é o limite superior.

**Normas da faixa de 2 a 150 kHz**
- IEC 61000-2-2 Amd1:2017 (2–30 kHz) e Amd2:2018 (30–150 kHz, Tab. 4 em dB(µV), modo diferencial). O snippet indica cerca de 122→119 dB(µV) de 30 a 50 kHz e cerca de 113→89 dB(µV) de 50 a 150 kHz **[NÃO VERIFICADO]**: só vi a amostra da norma. https://standards.iteh.ai/catalog/standards/iec/919ff6b7-51cc-409f-b79b-477e02a89ef7/iec-61000-2-2-2002-amd2-2018
- IEC 61000-4-19 (imunidade em modo diferencial, 2–150 kHz) e CISPR 11 (> 150 kHz): não consultadas nesta pesquisa.

**Modo comum**
- O modelo já tem caminho de modo comum pelos inversores (Cy, cabos, motores).
- **Capacitores Y e LCL do AHF SiC: [NÃO ENCONTRADO].** Devem ir para o fabricante.

---

## 5. Casos de validação (ordenados pela completude dos dados)

| # | Caso | Tipo | Dados que dá | Dados que faltam | Status |
|---|---|---|---|---|---|
| A | Energies 18(3):556 (2025), "Power Quality Improvement with Three-Phase SAPF Prototype Based on Harmonic Component Separation Method with LPF". https://www.mdpi.com/1996-1073/18/3/556 | Experimental + Simulink | Retificador de 6 pulsos a diodos, 380 V/50 Hz, R = 11,75 Ω (forno ~5 kW); APF IGBT 2 níveis 25 A, L = 3,56 mH, Vdc 690 V, C = 4,7 mF, fsw 15 kHz, amostragem da malha de corrente 52 kHz, histerese adaptativa, PI do CC kp 1,3 / ki 30; THDi 29,1 → 5,6 % (exp., Tab. 2) e 27,7 → 3,47 % (sim.); THDu 0,9 → 0,2 % | Impedância da fonte/trafo, L e C do lado CC do retificador, reator CA, frequência de corte do FPB, banda da histerese, PLL; harmônicas individuais só em gráfico; 380 V × 400 V e R por fase ambíguos | **[VERIFICADO]** (HTML) |
| B | Hou et al. 2014, EEJ 20(5) (§2.1) | Experimental (100 kVA) + Simulink | 380 V, Vdc 760 V, fsw 5 kHz, LCL L1 0,3 mH / L2 0,075 mH / C 90 µF / R 0,5 Ω (Y), ζ 0,15, fres ≈ 1,5 kHz, Ls estimada 0,04 mH; carga retificador SCR com harmônicas tabeladas (Tab. IV: 5ª 28,2 A, 7ª 15,9 A, 11ª 6,1 A, 13ª 5,6 A); seletivo 5/7/11/13 com avanço de fase; THD da rede 22,2 → 15,1 % | Amostragem, ganhos, ângulo de disparo e lado CC da carga, kVA do trafo | **[VERIFICADO]** |
| C | Energies 17(1):80 (2023), influência do reator de entrada da ponte de 6 pulsos na eficácia do SAPF. https://www.mdpi.com/1996-1073/17/1/80 | Sim. (Simulink) + lab | Ponte tiristorizada com LT 0,25 mH (sim.) e 2 / 2,5 mH (lab); SAPF 20 kHz (sim.) / 14,63 kHz (lab, 4 fios), Linv 1,4 / 7,2 mH (sim.) e 2 mH (lab); teoria p-q; conclusão: Linv ≤ LT dá o melhor THD | Valores das Tab. 1 e 3–9 e da Fig. 27 não foram extraídos (o texto lido não traz tabelas); Ssc; potência | **[VERIFICADO]** (texto); números **[NÃO VERIFICADO]** |
| D | Energies 13(7):1691 (2020), HB-NPC (5 níveis) como SAPF. https://www.mdpi.com/1996-1073/13/7/1691 | PSCAD + exp. (0,5–1 kW) | Retificadores a diodo com carga RC; 7 kHz; P + ressonantes; THDi 53,8 → 2,32 % (exp.) | Tabelas 2/3 (rede, L, ganhos) não extraídas; impedância da rede desconhecida pelos próprios autores | **[VERIFICADO]** parcial |
| E | Aredes, Watanabe et al., IPST 2003, "Comparative Analysis of Shunt Active Filter Models in the EMTP/ATP and SABER Programs". https://www.ipstconf.org/papers/Proc_IPST2003/03IPST03b-02.pdf | Simulação ATP × SABER | Metodologia ATP (§6) | Não é experimental | **[VERIFICADO]** |
| F | IEEE Harmonics Modeling & Simulation TF: Test System 3 (13 barras, industrial, equilibrado) + pacote "step-by-step guide … ATP and Matlab". https://sagroups.ieee.org/harmonicswg/harmonics-modeling-and-simulation-task-force | Benchmark de rede (sem APF) | Arquivos de caso e exemplo ATP para download | Não tem APF nem dados de AHF | **[VERIFICADO]** (página); conteúdo dos zips não aberto |
| G | Routimo, tese TUT 785 (2008), APF VSI com controle digital, compensação do atraso computacional, LCL. https://trepo.tuni.fi/handle/10024/114925 | Exp. | Seria o melhor candidato a "APF + atraso + LCL" | Acesso bloqueado (Anubis/403) | **[NÃO VERIFICADO]** |

**Fatos de literatura que afetam a validação**
- Peng, "Application issues of active power filters", IEEE IA Mag. 4(5) 1998, DOI 10.1109/2943.715502: o APF shunt é adequado a fonte harmônica tipo corrente. Diante de um retificador com capacitor CC (tipo tensão), o APF shunt pode aumentar a corrente harmônica **[NÃO VERIFICADO]** (resumo).
- Akagi et al. (IEEJ, DOI 10.1541/ieejias.113.33): com retificador a diodo e filtro capacitivo, a corrente injetada pode fluir para o retificador **[NÃO VERIFICADO]** (snippet).
- **Consequência:** o resultado do modelo depende da impedância vista pelo retificador (reator CA, indutor CC de cerca de 3 % e trafo). O caso C mostra isso experimentalmente para a relação Linv/LT. O modelo já representa o indutor CC e o trafo, o que está correto.

**Benchmarks de simulação de APF:**
- O exemplo MathWorks "Three-Phase Active Harmonic Filter" aparece em resumo de busca com THD de 22,41 → 0,69 % para carga de 6 pulsos, mas as URLs deram 404 **[NÃO VERIFICADO]**.
- **Benchmark IEEE/CIGRE de APF shunt: [NÃO ENCONTRADO].**
- CIGRE TB 766 (JWG C4/B4.38, "Network modelling for harmonic studies", 2019) trata de modelagem de rede, não de APF. Não li o documento.

---

## 6. Implementações ATP/EMTP de APF shunt publicadas

**Aredes, Watanabe, Bonatto, Mertens, Dias, Nosaki (COPPE/UFRJ + ELEKTRO), IPST 2003** **[VERIFICADO]**:
- Controle em **TACS**: Clarke, potência instantânea p-q, detector de sequência positiva e PWM por **banda de histerese**, chaveamento em torno de 10 kHz.
- Carga: ponte tiristorizada de 6 pulsos.
- Fonte de corrente não aterrada: fonte de tensão aterrada + transformador ideal.
- Amortecimento numérico com R em paralelo a cada L, RL = 2L/Δt, eq. (1). A eq. (1) também dá RC para os capacitores; confirmar a forma exata no PDF.
- Snubbers "numéricos" mesmo onde fisicamente não seriam necessários.
- Resistores mínimos para não ligar várias chaves no mesmo nó.
- **1 passo de atraso inerente** entre controle e rede, o que obriga Δt muito menor que o período de chaveamento.
- Conclusão: ATP e SABER dão "equal tendencies", com diferenças em eventos curtos. "the best simulator is that one I have in hand…"

**Outros achados**
- **Teses brasileiras com APF em ATP/MODELS: [NÃO ENCONTRADO].** As teses achadas (UFPB, UNESP, UFSC, UFMS) usam PSIM, Simulink, OPAL-RT ou dSPACE.
- **Manual de MODELS:** Dubé, *Users Guide to MODELS in ATP* (1996), e o Rule Book trazem as diretivas TIMESTEP e a função delay(), que servem para amostragem e atraso **[NÃO VERIFICADO]**: só vi índice e cópias não oficiais. Conferir no Rule Book oficial do EEUG.

---

## 7. Fechamento

### (a) Mudanças recomendadas no modelo, por prioridade

| Prio | Mudança | Por quê / fonte |
|---|---|---|
| 1 | **fs default de 20 → 40 kHz para SiC**, com sensibilidade em 40 / 60 / 90 kHz (fsw variável: "average 40, up to 95"; Danfoss 40–60 e adaptativa) | §1 (Sinexcel P5.php, Danfoss fact sheet). Com 20 kHz, o LCL atual fica em rf ≈ 2,6 (§3) |
| 2 | **Amostragem + atraso de 1,5·Ts_a em MODELS**, com k = 1 ou 2 amostras por período, τ_comp de 0 a 1,5·Ts_a e τ_CAN para os escravos | He et al. 2014 eq. (19); Peña-Alzola eq. (8); [DERIV] §2.1: o resíduo sem compensação chega a 35–69 % na 50ª |
| 3 | **Detecção real** (SRF por harmônica com média móvel de 1 ciclo, ou SDFT), com seleção e ganho por ordem, no lugar da referência ideal da rodada sem filtro | Hou 2014 (SRF + FPB + avanço de fase); Asiminoaei 2007 (o estágio de filtragem define o desempenho); Sinexcel e Danfoss (seleção por ordem) |
| 4 | **Opção de 3 níveis (NPC/T-type, PD-PWM) e intercalação de portadoras entre módulos.** O 2 níveis em fase continua como limite superior de ripple | Sinexcel "3-level Topology"; Wolfspeed PRD-08907 (T-type SiC, ver documento SiC×IGBT); US11404954 (180° mestre-escravo) |
| 5 | **LCL parametrizado pelos critérios** fres > 1,5 × banda, fres < fsw/2, C ≤ 5 %, rf 3–6, com varredura de L1, C, L2 e ζ, até chegar o dado do fabricante | Hou 2014 §III; Peña-Alzola §III |
| 6 | **Numérica ATP:** Δt ≤ Ts_a/50 (PREMISSA a confirmar por convergência: rodar com Δt e Δt/2), RL = 2L/Δt onde houver oscilação numérica. **Não** modelar tr finito no estudo de 60 Hz a 150 kHz; dv/dt só num subestudo curto de modo comum, com Δt de alguns ns | IPST 2003 eq. (1) e §III; [DERIV] §4 |
| 7 | **Cadeia de validação:** (i) retificador sozinho contra curvas da literatura (já feito na v1.48.9, segundo o código); (ii) reproduzir o caso A; (iii) LCL + compensação de fase contra o caso B; (iv) ensaio no comissionamento com o módulo real | §5 |

### (b) Melhores casos de validação: parâmetros completos disponíveis

**Caso A: Energies 18(3):556 (2025)**, https://www.mdpi.com/1996-1073/18/3/556

| Parâmetro | Valor | Onde |
|---|---|---|
| Rede | 380 V F-F, 50 Hz (a Tab. 1 diz 400 V ±10 %) | Tab. 3 / Tab. 1 |
| Impedância da fonte | **não dada** (sugestão [DERIV]: calibrar Ssc para reproduzir THDu = 0,9 % sem APF) | – |
| Carga | ponte de diodos de 6 pulsos, forno ~5 kW, R = 11,75 Ω | §4.2, Tab. 3 |
| Lado CC da carga (L, C), reator CA | **não dados** | – |
| APF | VSI IGBT 3 fases, 25 A nominal, ordens 1–50 | Tab. 1 |
| Vdc / Cdc | 690 V / 4,7 mF | Tab. 3 |
| Filtro | L = 3,56 mH (sem LCL) | Tab. 3 |
| fsw / amostragem | 15 kHz / 52 kHz (malha de corrente, FPGA cRIO-9039) | Tab. 3, §4.2 |
| Controle | separação de harmônicas por FPB (corte não dado), histerese adaptativa, PI do CC kp 1,3 / ki 30 | Eq. 6–11, Tab. 3 |
| Resultado exp. | THDi 29,1 → 5,6 %; THDu 0,9 → 0,2 % (Fluke 437-II) | Tab. 2, Fig. 22–27 |
| Resultado sim. | THDi 27,7 → 3,47 % | Fig. 11–14 |

**Caso B: Hou et al. 2014**, http://dx.doi.org/10.5755/j01.eee.20.5.3910

| Parâmetro | Valor | Onde |
|---|---|---|
| Rede | 380 V F-F; Ls estimada 0,04 mH (pelo trafo do local) | §V |
| Carga | retificador SCR. Harmônicas na carga (exp.): 5ª 28,2 A, 7ª 15,9 A, 11ª 6,1 A, 13ª 5,6 A; THD da carga 73,2 % | Tab. IV, §V |
| APF | 100 kVA, Vdc 760 V, fsw 5 kHz | §V |
| LCL | L1 0,3 mH, L2 0,075 mH, C 90 µF, R 0,5 Ω (Y); ζ 0,15; fres ≈ 1,5 kHz | §V |
| Controle | SRF por harmônica + FPB; correção de amplitude Mck e de fase θkc (Tab. III); seletivo 5/7/11/13 | §IV, Tab. III |
| Resultado exp. | THD da rede 22,2 → 15,1 %; harmônicas na rede sem/com correção: 5,1/2,1; 3,5/1,6; 3,8/2,8; 3,0/1,6 A | Tab. IV |
| Faltam | amostragem/atraso, ganhos, ângulo de disparo, lado CC | – |

**Caso E: Aredes et al., IPST 2003.** Serve como referência de método ATP (TACS, histerese, numérica), não como validação numérica (§6).

**Limite:** nenhum dos três reproduz a nossa configuração (trafo de 2 MVA, inversores com indutor CC de 3 %, AHF SiC 40 kHz, LCL). Eles validam **pedaços** do modelo: APF + diodo (A); LCL + compensação de fase (B); método ATP (E).

### (c) Lacunas que só o fabricante (CoePower) responde

1. Topologia do módulo Edge: 2 ou 3 níveis; se 3 níveis, NPC ou T-type. Tensão do barramento CC.
2. Política de fsw: fixa ou variável; o que significa "40 kHz médio"; regra de adaptação.
3. Frequência de amostragem, modo de atualização (simples ou dupla) e atraso total; se e como o atraso é compensado (avanço por harmônica, predição).
4. Método de detecção (SRF, DFT, ressonante, repetitivo), ganho e fase efetivos por ordem, banda de compensação garantida (THDi residual × ordem).
5. Valores do filtro de saída (L1, C, Rd, L2) e tipo de amortecimento (passivo ou ativo). Capacitores Y e EMC à terra.
6. Paralelo por CAN: latência mestre → escravo, rateio da referência, defasagem das portadoras entre módulos.
7. Relatório de ensaio com carga de 6 pulsos (com e sem indutor CC): Ssc do ensaio, THDi antes e depois, espectro até a 50ª e emissões de 2 a 150 kHz e > 150 kHz (CISPR 11, classe).
8. dv/dt típico de chaveamento e módulo SiC usado (fabricante/série), para o subestudo de modo comum.

---

## 8. Implementado na v1.53.0 e resultados (24/12/2026)

- Controle digital (ZOH a 2·fs, erro de fase residual calibrado por η = 95 % na 50ª), opção de 3 níveis (PD-PWM) e grupos com portadoras intercaladas, SVG (corrente reativa), cabos em π com pelicular pela IEC 60287-1-1 (célula de Foster ajustada a R(3 kHz) e R(fs)), alimentador real do filtro e capacitância série do trafo.
- Fraport (8 × SiC 40 kHz, inversores com indutor CC 3 %): THDi da rede 1,18 % (contínuo) → 1,28 % (digital); 3 níveis e intercalação reduzem a ondulação do conversor em fs de 6,2 A para 1,5 A e 0,04 A, mas a corrente da rede de 9 a 150 kHz não muda (5,5 A): a faixa é dominada pelos inversores.
- Conferência ATP × analítico (varredura de impedância, 71 frequências de 100 Hz a 150 kHz): desvio máximo 1,0 %.
- Sensibilidade (13 variações das premissas): nenhuma ressonância a ±20 % de 40 kHz ou de 80 kHz; ondulação ao trafo de 1,3 a 6,4 %. Conclusão ROBUSTA.
- Caso A (Energies 18(3):556): medido 29,1 → 5,6 %; modelo 30,9 → 8,0 % (5 iterações), pessimista em 2,4 pontos. Calibração da fonte por THDv instável com o barramento CC quase nulo: usado 800 kVA (THDv 0,43 % contra 0,9 % do artigo).
