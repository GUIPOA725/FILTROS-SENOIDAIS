# SiC MOSFET × Si IGBT em AHF/SVG de baixa tensão: base técnica para a plataforma

Data da pesquisa: 24/12/2026. Escopo: filtros ativos shunt (AHF/APF) e SVG/STATCOM de BT (380 a 480 V, alguns em 690 V) montados com módulos rack de cerca de 100 a 150 A.

**Legenda de confiabilidade (vale para todo o documento):**
- **[FAB]**: alegação de marketing ou de folheto de fabricante, sem verificação independente.
- **[DS]**: valor de datasheet de componente, medido pelo fabricante em condição de teste definida.
- **[LIT]**: artigo técnico ou tese (simulação ou bancada).
- **[DERIV]**: conta feita nesta pesquisa a partir dos números citados. A fórmula vai junto.
- **[NÃO ENCONTRADO]**: procurado e não achado. Nada foi estimado sem aviso.

Sinexcel aparece só de passagem, porque outro agente está cobrindo esse fabricante.

---

## 0. Tabela-resumo

| Tema | SiC MOSFET | Si IGBT | Fonte |
|---|---|---|---|
| Eficiência de AHF/SVG comercial | 98,2 a >99 % [FAB] (Danfoss >98,2 %; MTE >99 %; Schneider PCSU 98,5 %; Circutor >98 %; CoePower 98,5 a 99 %) | ~97 % pico [FAB]; perdas "<3 %" (TDK PQSine); "2 a 3 %" (Merus) | ver §1 |
| Perda medida por módulo SiC | 2120 W em 150 A, 1283 W em 100 A (Danfoss AAF 007, 380 a 480 V) [FAB/DS] | n/d | Danfoss fact sheet 2024.05 |
| fsw típica em AHF | 40 a 60 kHz (Danfoss), >100 kHz (Yingtong), 40 kHz médio até 90/95 kHz (CoePower/Sinexcel) [FAB] | 16 kHz (Schaffner), 18 kHz (PQactiF), 20 kHz (TDK), ~15 a 21 kHz (AccuSine, fórum) | §1 |
| Ordem máxima compensada | 2ª a 50ª (MTE, Circutor), 2ª a 60ª (Danfoss), 2ª a 51ª (Yingtong) [FAB] | 2ª a 50ª (TDK, Schaffner, PQactiF) [FAB] | §1 |
| RDS(on) / VCE(sat) de 25 a 150 °C | +60 % (16,0 para 25,6 mΩ); +80 % até 175 °C (Wolfspeed CAB016M12FM3) [DS] | VCE(sat) +17 % (1,75 para 2,05 V a 150 A; FF150R12RT4) [DS] | §2, §6 |
| Esw de 25 a 150 °C | Eon+Eoff 1,54 para 1,74 mJ (+13 %) [DS] | Eon+Eoff 17,0 para 30,5 mJ (+79 %) [DS] | §6 |
| Esw/A a 600 V e 150 °C | ~0,022 mJ/A (80 A) [DERIV] | ~0,20 mJ/A (150 A) [DERIV] | §6 |
| Curto-circuito | evento e perda na faixa de 2 a 3 µs (Infineon); proteção <1,8 µs (Wolfspeed); concluir em <3 µs (Fuentes 2021) | tP ≤ 10 µs a 150 °C, VCC = 800 V (FF150R12RT4) [DS] | §2 |
| Ciclagem de potência | até 5× menos vida que IGBT no mesmo encapsulamento (citação secundária) | referência | §2 |
| Preço do dispositivo | discreto 650 V/60 A: SiC US$ 20 × IGBT US$ 1,42 (~14×); 1200 V discreto: US$ 30 × US$ 10 (3×) | referência | §2, §5 |
| 690 V (AFE 190 kVA) | η 98,9 %, filtro −2/3 em volume, custo de sistema −11 % (1700 V SiC a 20 kHz) [LIT] | η 98,3 % (1700 V IGBT a 2,25 kHz) [LIT] | Fuentes et al. 2021 |

---

## 1. Fabricantes de AHF/SVG: quem tem SiC e quem segue em IGBT

### 1.1 Com SiC (confirmado)

**Danfoss, Advanced Active Filter AAF 007** (fact sheet AM424046423864en-US0402, 2024.05)
URL: https://assets.danfoss.com/documents/396428/AM424046423864en-US0402.pdf (pág. 2, tabela "Specifications")
- Usa chaves SiC "da geração mais nova" e alega **60 % menos perdas** que filtros similares [FAB] (pág. 1).
- **Eficiência > 98,2 %** [FAB].
- **fsw de 40 a 60 kHz**, com **detecção automática de ressonância e adaptação da fsw**, o que permite operação contínua sem desligamento (pág. 1, "Resonance control"). Revisões anteriores davam 60 kHz fixo, conforme resumo de busca de https://files.danfoss.com/download/Drives/AM424046423864en-US0204_Danfoss_AAF007.pdf.
- Compensa harmônicas da **2ª à 60ª**, corrige FP e equilibra correntes.
- Rede 3 × 380 a 480 V. Módulos de 35, 55, 100 e 150 A, máximo 600 A (4 × 150 A).
- **Perdas por módulo: 556 W (35 A), 833 W (55 A), 1283 W (100 A), 2120 W (150 A)**.
- Ambiente: **40 °C (104 °F) sem derating**. Altitude: <1000 m, **derating de 5 %/1000 m, máximo 4000 m**. Umidade de 5 a 95 % sem condensação.
- Normas: UL 508, **EN IEC 62477-1:2012/A1:2017, EN IEC 61000-6-2:2019, EN IEC 61000-6-4:2020, IEEE 519-2022**. Gabinetes: **EN IEC 61439-1:2021**.
- [DERIV] 150 A a 400 V corresponde a S = √3 × 400 × 150 = 103,9 kVA, então a perda é 2,04 % (η ≈ 97,96 %). A 480 V, S = 124,7 kVA, perda de 1,70 % (η ≈ 98,3 %). O ">98,2 %" bate com a operação em 480 V. **Em 400 V, o número real de perda de um módulo SiC de 150 A é cerca de 2 %, não 1 %.**
- [DERIV] Perda específica: 15,9 W/A (35 A), 15,1 W/A (55 A), 12,8 W/A (100 A), 14,1 W/A (150 A).

**MTE, SyntriX AHF** (lançado em 22/09/2025). URL: https://mtecorp.com/?p=32938
- SiC, com eficiência de sistema **"over 99 %"** [FAB], até 30 % menos perdas e até 30 % menor [FAB].
- Vida "até 2×" maior que AHF convencional [FAB].
- 50 a 450 A, até 480 V, 3 fios.
- **Resposta < 50 µs**, harmônicas **até a 50ª**.
- fsw: [NÃO ENCONTRADO].

**Circutor, AFQs** (notícia de 03/06/2024). URL: https://circutor.com/en/novelties/afqs-active-filters-innovation-in-filtering-in-a-smaller-space/
- Datasheet: https://alfresco.circutor.com/alfresco/download/attach/workspace/SpacesStore/a101bcdf-3f98-4cf6-959a-c8e22490df4f/DP_AFQs_EN_MD41.pdf?guest=true (pág. 3 e pág. 11, "Technical specifications").
- SiC, η > 98 % [FAB], 70 % menos volume e 40 % menos peso [FAB].
- 208 a 480 V, 3 fios, módulo de 30 A (pico de 60 A), **205 × 490 × 201 mm, 13 kg**, 2ª a 50ª harmônica, resposta transitória < 20 ms.
- Ambiente de **−10 a 45 °C**, IP20.
- Normas: **IEC 62477-1, IEC 61000-6-2, IEC 61000-6-4**, IEC 60068-2-x.
- fsw: [NÃO ENCONTRADO].

**Schneider Electric, PowerLogic PCSU** (plataforma SiC, produzida em Xiamen; artigo de 15/12/2026). URL: https://tech.ifeng.com/c/8ysOtzVCIXr
- Eficiência "até 98,5 %" [FAB]. Cerca de 500 × 750 × 120 mm e cerca de 47 kg.
- Caso de data center com economia anual de cerca de 1,87 milhão de kWh frente a uma solução IGBT [FAB, conteúdo promocional].
- fsw e ordem máxima: [NÃO ENCONTRADO].
- A linha clássica AccuSine PCS+ é IGBT (ver §1.2).

**Shanghai Yingtong (YT Electric), YTPQC-AHF/SVG/SC** (21/11/2025). URL: https://www.ytelect.com/test_n132
- SiC com fsw **> 100 kHz** [FAB], eficiência "até 98 %" [FAB].
- 2ª a 51ª harmônica (2ª a 50ª na home), resposta de "4 µs" (comunicado) contra "< 50 µs / < 5 ms" (home). As informações são inconsistentes.
- 20/50/100/200 A, até 10 em paralelo, burn-in a 45 °C.

**Sinexcel, P5/Ultra** (só de passagem)
- Wolfspeed informa pico de **99 % contra 97 % do IGBT anterior**, mais de 50 % menor e mais de 40 % mais leve, com módulos WolfPACK [FAB]: https://wolfspeed.com/knowledge-center/article/wolfspeed-and-sinexcel-deliver-silicon-carbide-to-power-quality-solutions (07/07/2023).
- Página do Ultra SVG: fsw média de 40 kHz, até 95 kHz (resumo de busca): https://en.sinexcel.com/power/ultra-svg.php

**CoePower, Edge (E-AHF/E-SVG)**
- [NÃO ENCONTRADO] na web aberta. Uma busca por "coepower SiC Edge" não retornou página do fabricante.
- As alegações do briefing ficam como **[FAB, fornecidas pelo fabricante ao cliente]**: η 98,5 a 99 %, fsw de 40 a 90 kHz, THDi < 5 %, módulo de 28 kg.
- Os números da CoePower são **coerentes com os demais fabricantes SiC** (Danfoss, MTE, Sinexcel, Schneider), com uma ressalva: o único valor de perda publicado por módulo (Danfoss) dá cerca de **98 % em 400 V**, abaixo dos 98,5 a 99 % alegados.

### 1.2 Seguem em IGBT (confirmado ou indicado)

| Fabricante/produto | Topologia | fsw | Perdas | Fonte |
|---|---|---|---|---|
| TDK/EPCOS PQSine | NPC 3 níveis, 12 IGBT | 20 kHz | < 3 % (depende da carga) | https://www.tdk-electronics.tdk.com/pfc_pqsine |
| Schaffner (TE) ECOsine Active Sync | NPC 3 níveis IGBT | 16 kHz | sem número | resumo de busca de https://www.schaffner.com/product/FN3540/FN3541/FN3541.pdf (hoje redireciona para te.com) |
| Hitachi Energy (ex-ABB) PQactiF | 3 níveis | 18 kHz | sem número | resumo de busca (tabela comparativa Hitachi); a página https://www.hitachienergy.com/products-and-solutions/capacitors-and-filters/low-voltage-capacitors-and-filters/modular-power-quality-solutions/pqactif não dá números |
| ABB PQF (legado) | IGBT | n/d | "better than 97 % at rated load" | resumo de busca de https://library.e.abb.com/public/fabbae4981b2d0cfc1257893004a96ae/51-55%204m089_ENG_72dpi.pdf |
| Merus A2 (até 480 V) / M (690 a 960 V) | NPC 3 níveis IGBT | n/d | "about 2-3 %" | resumo de busca do folheto https://onegrid.com.au/wp-content/uploads/2023/07/MP%20-%20Brochure%20-%20Active%20harmonic%20filters%20A2-series.pdf |
| Schneider AccuSine PCS+ | IGBT 3 níveis | ~15 a 21 kHz (fórum, não é datasheet) | n/d | https://community.se.com/t5/Metering-Power-Quality/AccuSine-RMS-current-switching-frequency/td-p/527340 |
| Comsys ADF (Danfoss) | não informado | n/d | n/d | https://store.danfoss.com/br/en/Drives/Filters-and-Braking-Options/Comsys-Active-Filter/c/33756 |
| Delta PQC | não menciona SiC | n/d | n/d | https://deltapowersolutions.com/en/mcis/pqc-active-power-filter-specifications.php |

- **Elspec, Socomec, Mitsubishi, Fuji, Kehua, Acrel**: [NÃO ENCONTRADO] nenhum produto AHF/SVG com SiC anunciado.
- **Por que os IGBT ficam:** a escolha recorrente é o NPC de 3 níveis. Cada IGBT chaveia metade da tensão, o que reduz a perda de chaveamento e permite 16 a 20 kHz com IGBT (TDK, Merus). Mesmo assim, esses produtos compensam **até a 50ª**. **Compensar até a 50ª não é exclusividade do SiC.**
- A Danfoss documenta a lógica de projeto da geração IGBT anterior (AAF 006): "The filter runs with the lowest possible switching frequency to reduce IGBT switching losses" (resumo de busca de https://files.danfoss.com/test/Drives/DKDDPB650A202_AAF006_LR.pdf).
- **Losses mais altas e fsw baixa são o motivo técnico da migração.** O custo do dispositivo é o motivo da permanência (§5).

---

## 2. Literatura técnica: SiC × IGBT em conversores trifásicos conectados à rede / APF / STATCOM

### 2.1 Perdas de condução e comportamento com a carga

**Forma da característica**
- O IGBT tem um "joelho" de VCE(sat), enquanto o SiC MOSFET é resistivo/linear.
- "At one-third rated current, SiC's losses are half those of the IGBT" (peças de 50 A a Tj = 150 °C) [FAB/LIT]. Wolfspeed: https://www.wolfspeed.com/knowledge-center/article/design-considerations-for-silicon-carbide-power/ (Fig. 2).
- **Consequência para AHF:** o AHF opera boa parte do tempo em carga parcial e com corrente de forma de onda harmônica. É nessa região que o SiC ganha mais.

**Variação com a temperatura**
- Wolfspeed afirma de modo genérico que o RDS(on) do SiC muda "1.3× to 1.4×" em ampla faixa de temperatura (mesma URL).
- **O datasheet real de módulo mostra mais:**
  - CAB016M12FM3 (1200 V/16 mΩ): 16,0 mΩ a 25 °C, **25,6 mΩ a 150 °C (×1,60)** e **28,8 mΩ a 175 °C (×1,80)**, com VGS = 15 V e ID = 80 A [DS]. Com VGS = 18 V: 14,0, 24,3 e 27,7 mΩ (×1,74 e ×1,98).
  - Fonte: https://assets.wolfspeed.com/uploads/2023/05/Wolfspeed_CAB016M12FM3_data_sheet.pdf (pág. 2, "MOSFET Characteristics").
  - Tvj de operação contínua de −40 a 150 °C. 175 °C só de forma intermitente.
- ST, 650 V a 20 A: SiC de 1,1 para 1,48 V (×1,35) contra IGBT trench FS de 1,45 para 1,55 V (×1,07), de 25 a 175 °C [FAB]. https://st.com/resource/en/flyer/flsicmosfet0121.pdf
- IGBT4 FF150R12RT4 a 150 A: VCE(sat) 1,75 V (25 °C), 2,05 V (125 °C), 2,10 V (150 °C), um aumento de ×1,20 [DS]. https://sy-dep-epc-lpc.web.cern.ch/components/datasheets/epc-lpc%20(converters)/FF150R12RT4_IGBT-Module_Infineon.pdf (pág. 2).
- **Conclusão:** o SiC é mais sensível à temperatura em condução (+60 a 80 % de 25 a 150/175 °C). Isso torna obrigatório um **modelo eletrotérmico acoplado**: perda → Tj → RDS(on) → perda.

### 2.2 Perdas de chaveamento

- Para o SiC, o Esw quase não depende da temperatura. CAB016M12FM3 com VDD = 600 V, ID = 80 A, RG = 4 Ω [DS] (pág. 2):
  - Eon: 1,0 mJ (25 °C), 1,1 mJ (125 °C), 1,2 mJ (150 °C).
  - Eoff: 0,54 mJ, constante.
  - Err do diodo de corpo: 0,32 mJ (25 °C), 0,41 mJ (125 °C).
- Para o IGBT4 FF150R12RT4 com 150 A e 600 V [DS] (pág. 2):
  - Eon: 8,5, 13,5 e 15,0 mJ.
  - Eoff: 8,5, 13,5 e 15,5 mJ (25, 125 e 150 °C).
  - Erec: 5,0 mJ (150 °C).
- **Comparação APF direta (MDPI Electronics 2025, 14(10), 1972), Voldoire, Phulpin e Alali** [LIT]. https://www.mdpi.com/2079-9292/14/10/1972 (Tabelas 2 e 3, §5)
  - Condições: VDC = 800 V, rede de 230 V F-N, carga não linear de 61 A, iAPF de até 72 A.
  - Perdas do conversor com só filtragem: **IGBT a 16 kHz = 200 a 207 W; SiC a 16 kHz = 48 a 52 W; SiC a 100 kHz = 154 a 158 W**.
  - **O SiC a 100 kHz ainda perde menos que o IGBT a 16 kHz.**
  - No modo de injeção de potência: η IGBT a 16 kHz = 96,6 %; SiC a 16 kHz = 98,7 a 98,8 %; SiC a 100 kHz = 97,1 %.
  - Preços: IGBT IKQ50N120CH3 US$ 10; SiC C3M0021120K US$ 30.
  - A fórmula de perda está no §6 deste relatório.
- **AFE de 690 V, 190 kVA (Fuentes, Müller, Bernet, Kouro, Energies 2021, 14(11), 3054)** [LIT]. https://mdpi.com/1996-1073/14/11/3054
  - Dispositivos: SiC 1700 V (ROHM BSM250D17P2E004) a 20 kHz contra IGBT 1700 V (FF300R17ME4) a 2,25 kHz.
  - Eficiência nominal: **98,9 % × 98,3 %** (§5).
  - Filtro LCL com **−2/3 em volume e peso**, −56 % de custo de filtro (Tab. 7). Custo de sistema −11 %, peso −39 %.
  - Ponto de atenção: **maior oscilação de Tj por causa da menor área de chip** (§5).
  - Proteção de curto deve terminar em **< 3 µs** (§3.2).
- O poster SINTEF afirma que o SiC supera o IGBT em toda a faixa de fsw, com vantagem maior em fsw alta [LIT]. https://www.sintef.no/globalassets/project/eera-deepwind-2018/posters/b_tiwari_web.pdf

### 2.3 fsw × filtro LCL × banda compensável

- Peña-Alzola, Liserre, Blaabjerg et al., IEEE TII 2014 [LIT]. https://strathprints.strath.ac.uk/70302/1/Pena_Alzola_etal_IEEE_TOII_2014_Robust_design_of_LCL_filters_for_active_damping_in_grid.pdf (§III.A)
  - "fres should be halfway between fbw and fsw". Pela média geométrica, **rf = fsw/fres ≈ 4,5**.
  - Com amortecimento ativo por corrente do capacitor, rf ótimo ≈ 3,1. Com lead-lag, ≈ 3,3. **Mínimo rf = 2**, porque a ressonância precisa ser visível ao controle digital. Até rf = 6 o ganho de amortecimento muda de sinal.
- A frequência fsw/6 é tratada como **ressonância crítica** do LCL/LLCL (Aalborg) [LIT]. https://vbn.aau.dk/ws/files/217831916/Early_access_LLCL_Filtered_Grid_Converter_with_Improved_Stability_and_Robustness.pdf
- A ressonância deve ficar acima da maior harmônica compensada, ω_res ≥ n_max·ω1, e fora da região de compensação [LIT] (IET Power Electronics 2024). https://ietresearch.onlinelibrary.wiley.com/doi/full/10.1049/pel2.12689
- Há exemplo de compensação até a 43ª (2,15 kHz) com fres em 2,6 kHz [LIT]. https://www.mdpi.com/2079-9292/14/20/3991
- **[DERIV] Ordem máxima (critério de ressonância):** h_max ≈ fsw / (rf · f1).

| fsw | fres (rf = 3,1 a 4,5) | h_max em 60 Hz |
|---|---|---|
| 16 kHz | 3,6 a 5,2 kHz | ~59 a 86 |
| 20 kHz | 4,4 a 6,5 kHz | ~74 a 108 |
| 40 kHz | 8,9 a 12,9 kHz | ~148 a 215 |

- **Pelo critério de ressonância, IGBT a 16 a 20 kHz já cobre a 50ª, o que confirma §1.2.** O limite prático é outro: o **atraso digital**.
- **[DERIV] Atraso digital:** cerca de 1,5·Ts (cálculo + PWM ZOH). O modelo de atraso computacional + ZOH está na eq. (8) de Peña-Alzola. A defasagem na harmônica h é φ = 360° · h·f1 · 1,5/fs.
  - h = 50 em 60 Hz (3 kHz), amostrando a 20 kHz: **φ ≈ 81°**.
  - Amostrando a 40 kHz: **φ ≈ 40°**.
  - Amostrando a 80 kHz: **φ ≈ 20°**.
- O ganho real do SiC na banda é **margem de fase/precisão nas ordens altas** (25ª a 50ª) e a possibilidade de ir à 60ª (Danfoss). Daí vêm as alegações de THDi residual menor. Não se trata de "conseguir ou não" a 50ª.

### 2.4 dv/dt, EMI e modo comum

- A Wolfspeed cita dv/dt e CMTI de **>100 kV/µs** para os drivers. Diz também que o SiC "no effect on the low-frequency noise or the differential mode EMI filter size" e que o efeito aparece "only in the megahertz range" [FAB]. https://www.wolfspeed.com/knowledge-center/article/design-considerations-for-silicon-carbide-power/
- Wolfspeed PRD-08907 (inversor T-type de 25 kW a 60 kHz) [FAB/LIT]. https://assets.wolfspeed.com/uploads/2024/12/Wolfspeed_PRD-08907_Mitigating_EMI_with_SiC_Solutions_in_Renewable_Energy_and_Grid-Connected_Power_Converters.pdf
  - A banda de emissão conduzida é de **150 kHz a 30 MHz**. Os picos aparecem nos múltiplos de fsw. A 60 kHz, o primeiro pico na banda é o 3º múltiplo (180 kHz) (pág. 10).
  - Faixas "EMI-friendly" recomendadas: **≤ 47 kHz** (3º múltiplo < 150 kHz), **60 a 67 kHz** (2º < 150 kHz), **120 a 135 kHz** (pág. 11).
  - Os filtros EMI ocupam cerca de 1/3 do volume do inversor (pág. 3).
  - Conclusão: "conventional design and filtering approaches used in silicon IGBT and MOSFET-based designs apply to SiC-based designs as well" (pág. 27).
- Um conversor SiC com fsw variável tem projeto de filtro EMI difícil se o máximo cair acima de 150 kHz. Spread-spectrum ajuda [LIT]. https://www.uibk.ac.at/mechatronik/ides/publications/pdfdocuments/transactions/2023_ieee_accessanalysis-and-experimental-verification-of-the-emi-signature-of-three-phase-three-level-tcm-soft-switching-converter-systems.pdf
- **[DERIV] Aplicação ao CoePower (40 kHz médio, até 90 kHz):**
  - A 40 kHz, o 3º múltiplo (120 kHz) fica fora da banda e o 4º (160 kHz) dentro.
  - A 90 kHz, o **2º múltiplo (180 kHz) já cai na banda CISPR**, e a própria fsw cai na faixa de 2 a 150 kHz (supraharmônicos, §3).
  - IGBT a 16 a 20 kHz também gera múltiplos na banda (8º a 10º em diante), mas de amplitude menor por múltiplo.
- **Interação com VFD/rede em alta frequência:** [NÃO ENCONTRADO] estudo quantitativo sobre AHF SiC e capacitores de barramento de inversores. A evidência indireta é forte:
  - Danfoss adapta a fsw ao detectar ressonância (fact sheet, pág. 1).
  - CoePower alega supressão de ressonância com cargas capacitivas [FAB].
  - A rede vista nos 40 a 90 kHz (cabos, capacitores de EMI de VFDs, bancos) é desconhecida e pode ressonar.

### 2.5 Confiabilidade e robustez

**Curto-circuito**
- No SiC, o curto-circuito e a perda associada ficam "in the range of 2–3 µs". O pico de corrente chega a cerca de **10× o nominal**, contra cerca de **4×** no IGBT [FAB, Infineon]. https://semiengineering.com/short-circuit-ruggedness-in-sic-mosfets
- A Wolfspeed recomenda proteção rápida, **< 1,8 µs**. https://www.wolfspeed.com/knowledge-center/article/design-considerations-for-silicon-carbide-power/
- O IGBT4 é especificado com **tP ≤ 10 µs a 150 °C, VCC = 800 V, ISC = 600 A** (4× de 150 A) [DS] (FF150R12RT4, pág. 2).
- Survey de Aalborg: SiC atual tem capacidade de curto inferior ao IGBT. **Nenhum módulo SiC testado passou de 10 µs** [LIT]. https://vbn.aau.dk/files/296561388/A_Survey_of_SiC_Power_MOSFETs_Short_Circuit.pdf
- A TI recomenda desligamento < 2 µs e limiar de dessaturação menor que o usado em IGBT [FAB]. https://ti.com/lit/SLUA863

**Óxido de gate e deriva de Vth**
- Puschkarsky et al. (IEEE TED 2019, revisão): MOSFETs SiC têm densidade de defeitos extrínsecos de óxido "much higher" que Si. Triagem inteligente pode levar a taxa de falha extrínseca ao nível de Si MOSFET/IGBT, mas exige óxido mais espesso que o necessário para a vida intrínseca. Trecho via resumo de busca. https://iue.tuwien.ac.at/pdf/ib_2019/hashed_links/ep4P4PrdwXBHzGJXz1r4Y_us.pdf
- Deriva de Vth de até 0,5 V em operação prolongada (revisão Swansea) [LIT]. https://cronfa.swansea.ac.uk/Record/cronfa71804/Download/71804__36719__c756984bbc394791824c42f5b9e3cb0a.pdf
- JEDEC JEP184 (BTI) e JEP183 (medição de Vth) padronizam a caracterização (ver §3).

**Raios cósmicos e altitude**
- A Infineon trata raios cósmicos e óxido de gate como as duas parcelas do FIT de falha catastrófica. A estabilidade a raios cósmicos vem da distribuição de campo na zona de drift. https://hu.farnell.com/wcsstore/ExtendedSitesCatalogAssetStore/cms/asset/pdf/common/infineon-coolsic/whitepaper2-reliability_of_sic_power_semi-en.pdf
- Dado de campo de **< 5 FIT** para MOSFETs SiC (citado em documento NASA) [LIT]. https://ntrs.nasa.gov/api/citations/20180002439/downloads/20180002439.pdf
- [NÃO ENCONTRADO] curva FIT × VDC comparando SiC e IGBT de 1200 V em uso terrestre.

**Umidade (HV-H3TRB)**
- Teste H³TRB dinâmico em módulos SiC de 3,3 kV: mais de 4000 h a 80 % de Vnom, com degradação mínima [LIT]. https://www.scientific.net/KEM.1054.121
- [NÃO ENCONTRADO] comparação direta com IGBT de 1200 V.

**Ciclagem de potência e térmica**
- O SiC tem módulo de Young cerca de 3× o do Si (501 contra 162 GPa). Em encapsulamento idêntico (sem baseplate, DBC, gel), os IGBT tiveram **vida até 5× maior** (citação de [8] em Hanfa et al., Solid State Phenomena 360) [LIT, citação secundária]. https://www.scientific.net/SSP.360.195.pdf
- PCIM 2024 (módulos de 1,7 kV/1000 A, ΔT de 80 a 100 K): grande variação entre variantes e entre amostras, sem conclusão geral publicada no resumo [LIT]. https://www.tib.eu/en/search/id/vde:566262269
- Fuentes 2021 também aponta maior ΔTj no SiC por causa da menor área de chip (§5).

**Diodo de corpo (degradação bipolar)**
- O diodo de corpo do SiC degrada por expansão de falhas de empilhamento a partir de BPDs.
- O efeito tornou-se desprezível em < 1,2 kV para muitos fabricantes. O risco persiste em alguns trench com implante P+ profundo [LIT]. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10892601/
- O VSD do diodo de corpo é alto: **5,5 V a 80 A (25 °C) e 4,9 V (150 °C)** com VGS = −4 V (CAB016M12FM3, pág. 3) [DS]. O IGBT4 tem VF de 1,65 a 1,75 V.
- **No modelo, o tempo morto deve conduzir pelo diodo de corpo com VSD alto, ou usar condução síncrona.**

### 2.6 Custo e maturidade de fornecimento

- Discretos 600/650 V, 60 A, lote de 1000: IGBT US$ 1,42, Si MOSFET US$ 5,30, SiC US$ 20. [DERIV] Isso dá ~14× por ampère. A data do artigo não está clara. https://www.avnet.com/apac/resources/article/advances-in-wide-bandgap-semiconductors-for-vehicles (obtido via resumo de busca; a página retornou HTTP 400 no acesso direto)
- 1200 V discreto: IKQ50N120CH3 US$ 10 contra C3M0021120K US$ 30 (3×) [LIT]. https://www.mdpi.com/2079-9292/14/10/1972 (§2)
- No nível de sistema de 690 V, o SiC saiu **11 % mais barato**, com preços de 2020, porque o filtro e o dissipador encolhem [LIT]. https://mdpi.com/1996-1073/14/11/3054
- O mercado de IGBT ainda deve crescer cerca de 10 % ao ano após 2025, pela relação preço/desempenho [FAB/imprensa]. https://www.wevolver.com/article/why-igbts-remain-relevant-in-the-era-of-sic-and-gan-power-devices
- [NÃO ENCONTRADO] US$/A de **módulos** industriais de 1200 V em 2026.

---

## 3. Normas: o que muda com SiC

| Norma | Papel | O que muda com SiC |
|---|---|---|
| **IEEE 519-2022** | Limites de harmônicas no PCC | Listada pela Danfoss e pela MTE ("up to the 50th order", https://mtecorp.com/?p=32938). Os limites por ordem tratam da faixa de baixas ordens. A fsw de 40 a 90 kHz fica fora dela, então o SiC só ajuda pela compensação mais precisa nas ordens altas. Texto da norma não consultado nesta pesquisa. |
| **IEC 61000-3-12 / 3-2** | Emissão harmônica de equipamentos | Não consultadas nesta pesquisa. |
| **IEC 61000-2-2:2002/AMD1:2017** (+AMD2) | Níveis de compatibilidade de 2 a 150 kHz na rede pública BT (até 690 V trifásico), no PCC | **A fsw do SiC (40 a 90 kHz) e seus primeiros múltiplos caem exatamente nesta faixa supraharmônica.** O AMD1 fixa níveis para emissões não intencionais de 2 a 30 kHz e sinalização. De 30 a 150 kHz, os níveis vieram/viriam no AMD2. Valores numéricos: [NÃO ENCONTRADO]. https://cdn.standards.iteh.ai/samples/19695/e206f099a068466293d5cce764583de4/IEC-61000-2-2-2002-AMD1-2017.pdf ; https://www.vde-verlag.de/iec-normen/preview-pdf/info_iec61000-2-2{ed2.1}b.pdf |
| **IEC 61000-2-4** | Compatibilidade em redes industriais | Remete à 61000-2-2 para o PCC público. https://store.standards.org.au/product/iec-61000-2-4-2024 |
| **IEC 61000-6-2 / 6-4** (CISPR 11 por referência) | Imunidade e emissão industrial | Declaradas por Danfoss AAF 007 e Circutor AFQs. A emissão conduzida é medida de **150 kHz a 30 MHz**. Com fsw de 40 kHz, o 4º múltiplo já está na banda. A 90 kHz, o 2º. Ver faixas "EMI-friendly" em §2.4 (Wolfspeed PRD-08907, pág. 10-11). |
| **IEC 62477-1** | Segurança de conversores de potência | Declarada por Danfoss e Circutor. O texto não foi consultado aqui. O efeito de dv/dt alto em isolação/descargas parciais: [NÃO ENCONTRADO] nesta pesquisa. |
| **IEC 62909-1:2025** | Conversores bidirecionais conectados à rede (GCPC), com portas CC | O escopo cobre inversor de rede com portas CC (armazenamento etc.). A EMC vai por referência a outras IEC. **AHF/SVG puros não aparecem como exemplo no escopo encontrado**, então a aplicabilidade não foi confirmada. https://webstore.iec.ch/publication/32993 ; https://store.standards.org.au/product/iec-62909-1-2025 |
| **IEC 61439-1/-2** | Conjunto de manobra (painel) | Danfoss declara EN IEC 61439-1:2021 para os gabinetes. O SiC reduz a potência dissipada, o que muda a verificação de elevação de temperatura. O texto não foi consultado aqui. |
| **JEDEC JEP183** (Vth), **JEP184** (BTI, 2021), **JEP192** (gate charge), **JEP194** (óxido/TDDB), **JEP195** (instabilidade de gate em chaveamento) (2023), **JEP203** (curto-circuito), **JEP204** (estresses de confiabilidade) (2026) | Qualificação/caracterização de MOSFET SiC | Exigir do fabricante do módulo evidência de qualificação por estes guias. https://www.businesswire.com/news/home/20210430005037/en ; https://www.businesswire.com/news/home/20230216005190/en ; https://www.businesswire.com/news/home/20260603176123/en/ . **JEP190: [NÃO ENCONTRADO]**. |
| **ECPE AQG 324** | Qualificação de módulos (automotivo, usada como referência industrial) | Inclui estresse dinâmico. Segundo a NI: H3TRB dinâmico com VDC > 0,5·VDS,max, DRB > 0,8·VDS,max, sobretensão de 0,8 a 0,95·VDS,max, 1000 a 2000 h [FAB, fornecedor de equipamento de teste]. https://ni.com/content/dam/web/pdfs/niconnect/2024/semiconductor/Implementing_Dynamic_Wide-Bandgap_Device_Reliability_Testing.pdf |
| **IEC 60747-8** (FET discretos) | Norma de dispositivo | Texto não consultado nesta pesquisa. |

---

## 4. Estudos de campo e casos

- **Medição de campo independente de APF/SVG SiC × IGBT: [NÃO ENCONTRADO].** Tudo o que existe é dado de fabricante ou de bancada/simulação.
- **Schneider PCSU (SiC):** caso de data center com economia anual de cerca de 1,87 GWh e PUE −0,4 % frente a IGBT [FAB]. https://tech.ifeng.com/c/8ysOtzVCIXr
- **Sinexcel/Wolfspeed:** pico de 99 % contra 97 % e capacidade instalada de "dozens of millions of Amps" (somando IGBT e SiC) [FAB]. https://wolfspeed.com/knowledge-center/article/wolfspeed-and-sinexcel-deliver-silicon-carbide-to-power-quality-solutions
- **Circutor:** cerca de 5 anos de testes de laboratório antes do lançamento [FAB]. https://circutor.com/en/novelties/afqs-active-filters-innovation-in-filtering-in-a-smaller-space/
- **Protótipos acadêmicos:**
  - SVG de 220 V/50 kvar com MOSFETs SiC discretos (Chen et al., IEEE Access 2023). Pico de 99,03 % segundo resumo de busca. O texto completo não foi verificado. https://library.kab.ac.ug/Record/doaj-art-819777f1aa9349ebac4c278e9954ce39/Description
  - AHF intercalado SiC de 150 A/50 kVA (NCSU FREEDM 2018) com **metas** de η > 98 %, fsw > 50 kHz e cancelamento até a 51ª. Não são medições. O PDF original deu 404, então o dado vem do resumo de busca.
- **Lacuna de medição:** a Nottingham alerta para a diferença significativa entre datasheet e medição e para a necessidade de incluir as perdas do filtro de saída. https://nottingham-repository.worktribe.com/OutputFile/983597
- **Falhas e vida em campo de AHF SiC: [NÃO ENCONTRADO].** O lançamento comercial é recente: Circutor em 2024, MTE em 2025, Schneider em 2026.

---

## 5. Onde o IGBT ainda é melhor ou ainda é usado

1. **Robustez a curto-circuito.** O IGBT tem tP ≤ 10 µs especificado em datasheet (FF150R12RT4). O SiC fica na faixa de 2 a 3 µs e exige proteção < 1,8 a 3 µs (ver §2.5). Em painel com corrente de curto alta e coordenação por MCCB, o IGBT perdoa mais um driver lento.
2. **Custo do semicondutor.** O SiC custa 3× (1200 V discreto) a ~14× (650 V discreto) por dispositivo (§2.6). O custo do sistema só empata ou fica a favor do SiC quando a fsw maior reduz o filtro/dissipador (Fuentes 2021: −11 %).
3. **fsw baixa e alta potência (MV, MMC, STATCOM de transmissão).** Em centenas de Hz a poucos kHz, a condução domina e a vantagem do SiC encolhe. O STATCOM MMC já obtém boa forma de onda com fsw baixa. Fonte: resumo de busca de https://www.winton.phy.cam.ac.uk/system/files/documents/MRahimoPresentation.pdf e https://mdpi.com/1996-1073/14/11/3054. Módulos IGBT de 1000 A ou mais são padrão. Os dados de campo de SiC de 3,3 kV em STATCOM são [NÃO ENCONTRADO].
4. **Vida em ciclagem de potência no mesmo encapsulamento.** Até 5× a favor do IGBT (citação secundária, §2.5). Isso vale para cargas cíclicas (pontes rolantes, prensas, solda), em que o AHF tem ΔTj grande.
5. **Histórico de campo e reparabilidade.** O IGBT tem décadas de base instalada em AHF (TDK, Schaffner, Hitachi/ABB, Merus, AccuSine). O SiC em AHF comercial existe desde cerca de 2023 (Sinexcel) e 2024 a 2026 (Circutor, MTE, Schneider). Reparabilidade em campo: [NÃO ENCONTRADO] dado comparativo.
6. **690 V.** Exige SiC de 1700 V, com propriedades piores e perdas maiores com VDC alto. η cai de 97,1 % (800 V/1200 V) para cerca de 96,2 % (1200 V/1700 V) no modelo do MDPI 2025 (Tab. 5). https://www.mdpi.com/2079-9292/14/10/1972 . Mesmo assim, Fuentes 2021 mostra o SiC 1700 V vencendo o IGBT 1700 V em 690 V. A oferta comercial de AHF SiC em 690 V: [NÃO ENCONTRADO] (Danfoss, MTE e Circutor vão até 480 V). **Hoje, em 690 V, o mercado de AHF ainda é IGBT** (TDK PQSine até 690 V, Merus série M em 690/960 V).
7. **Diodo de corpo e tempo morto.** O VSD de 4,9 a 5,5 V do SiC contra cerca de 1,7 V do diodo do IGBT faz o tempo morto pesar mais no SiC se não houver condução síncrona (§2.5).
8. **Domínio de mercado.** A maioria das linhas tradicionais citadas em §1.2 continua IGBT NPC 3 níveis a 16 a 20 kHz e cobre a 50ª. O SiC ainda é a linha "premium/nova".

---

## 6. Guia de modelagem para a plataforma

### 6.1 Formulação de perdas (por chave; o conversor tem 6 chaves em 2 níveis)

Base: Voldoire et al., MDPI Electronics 2025, eqs. (5) a (12). https://www.mdpi.com/2079-9292/14/10/1972 . Semikron AN 1403, pág. 4. https://www.mikrocontroller.net/attachment/534722/SEMIKRON_Application-Note_Determining_switching_losses_of_SEMIKRON_IGBT_modules_EN_2014-08-19_Rev-00.pdf

- **MOSFET SiC (condução):** P_cond = R_DS(on)(Tj) · I_rms².
  - Puramente resistivo, eq. (5).
  - Com condução síncrona, a corrente reversa passa pelo canal, também por R_DS(on).
- **IGBT (condução):** P_cond = V_CE0 · I_avg + r_CE · I_rms² (eq. 6).
- **Diodo:** P_D = V_D0 · I_avg + R_D · I_rms² (eq. 11).
- **Chaveamento:** P_sw = f_sw · Σ_ciclo E_sw(i, V_DC, Tj).
  - E_sw(I, V, T) = E_ref · (I/I_ref)^Ki · (V/V_ref)^Kv · [1 + TC_sw·(Tj − T_ref)] (Semikron AN 1403, pág. 4).
  - **IGBT:** Kv ≈ 1,2 a 1,4, TC_sw ≈ 0,003/K, Ki ≈ 1. **Diodo FWD:** Kv ≈ 0,6, TC ≈ 0,005 a 0,006/K (pág. 4).
  - O MDPI usa E_tot(I) = a·I² + b·I + c, com coeficiente de temperatura fixado a 175 °C, escalado por V_DC/V_ref (eqs. 7 e 8).
- **Coeficientes SiC derivados do datasheet** CAB016M12FM3 (pág. 2), [DERIV]:
  - TC de R_DS(on): (25,6/16,0 − 1)/125 K = **+0,0048/K** até 150 °C. Até 175 °C: (28,8/16,0 − 1)/150 = 0,0053/K.
  - TC de Eon: (1,2/1,0 − 1)/125 = 0,0016/K. TC de Eoff ≈ 0. TC total (Eon+Eoff) ≈ **+0,001/K**.
  - Err: 0,32 para 0,41 mJ (25 para 125 °C), ≈ +0,0028/K.
- **Coeficientes IGBT4 do datasheet** FF150R12RT4 (pág. 2), [DERIV]:
  - TC de VCE(sat) a 150 A ≈ +0,0013/K.
  - TC de Eon+Eoff: (30,5/17,0 − 1)/125 = **+0,0064/K**. É maior que o "≈0,003" genérico da Semikron, então use o datasheet do módulo real quando houver.
- **Energia por ampère a 600 V/150 °C** [DERIV]:
  - SiC: 1,74 mJ/80 A = 0,022 mJ/A.
  - IGBT: 30,5 mJ/150 A = 0,203 mJ/A.
  - **Razão de cerca de 9×.** Os módulos são diferentes, então serve só para ordem de grandeza.

### 6.2 Modelo eletrotérmico acoplado (obrigatório para SiC)

- Itere Tj = T_dissipador + P · Rth(j-hs) até convergir, porque R_DS(on) sobe +60 a 80 % até 150/175 °C (§2.1).
- Exemplo de Rth(j-hs) = 0,543 °C/W por posição, com TIM pré-aplicado (CAB016M12FM3, pág. 2).
- **Tvj de projeto ≤ 150 °C contínuo.** 175 °C só intermitente (CAB016M12FM3).
- **Ciclagem:** use a ΔTj por ciclo de carga como saída do modelo. O SiC tem chip menor e ΔTj maior (Fuentes 2021, §5), além de vida potencialmente menor (§2.5).

### 6.3 Perda total de módulo e curva η × carga, quando faltar dado do fabricante

1. **Ponto de ancoragem a plena carga:**
   - Use a perda publicada de um módulo SiC equivalente: **Danfoss 150 A = 2120 W; 100 A = 1283 W** (380 a 480 V). https://assets.danfoss.com/documents/396428/AM424046423864en-US0402.pdf
   - Isso dá cerca de **2,0 % em 400 V** [DERIV]. A alegação CoePower de 98,5 a 99 % equivale a 1,0 a 1,5 %, ou seja, 1,04 a 1,56 kW a 150 A/400 V [DERIV].
   - **Recomendação:** simular cenário base com o valor do fabricante (CoePower) e cenário conservador com o Danfoss (~2 %), até a CoePower entregar uma tabela de perdas × corrente.
2. **Forma da curva:** P(I) = P0 + k1·I + k2·I².
   - P0 cobre ventiladores, controle e fonte auxiliar. Quanto ela vale: [NÃO ENCONTRADO]. Peça ao fabricante.
   - k1 cobre a parcela de chaveamento, cerca de linear em I no SiC (Ki ≈ 1).
   - k2 cobre a condução, I² · R_DS(on)(Tj).
   - A perda específica Danfoss de 12,8 a 15,9 W/A, quase constante entre 35 e 150 A, sugere grande parcela fixa + linear [DERIV].
3. **Derating por temperatura ambiente:**
   - Referências: Danfoss 40 °C sem derating; Circutor até 45 °C (§1.1).
   - A curva de derating acima disso: [NÃO ENCONTRADO] para SiC.
   - **PREMISSA conservadora:** 100 % até 40 °C. Acima disso, reduzir a corrente para manter Tj ≤ 150 °C pelo modelo térmico (§6.2). Sem modelo, usar a alegação CoePower de "< 55 °C" só se vier com curva por escrito.
4. **Altitude:** **5 %/1000 m acima de 1000 m, até 4000 m** (Danfoss AAF 007, pág. 2). É o único valor publicado encontrado para AHF SiC.

### 6.4 fsw × LCL × ripple × ordem máxima

- **Ripple:** pela lei do indutor (ΔI = V·Δt/L, com Δt ∝ 1/fsw), o ripple pico a pico na indutância do lado do conversor escala como **ΔI ∝ V_passo/(L·fsw)** [DERIV]. O coeficiente depende da modulação e do número de níveis. No 3 níveis, o passo de tensão é V_DC/2 (TDK: cada IGBT chaveia metade da tensão).
  - **Dobrar a fsw permite dividir L por 2 para o mesmo ripple.** É o que levou a −2/3 do filtro em Fuentes 2021.
- **Atenuação do LCL:** acima de fres, a função i_g/v_conv de um LCL ideal cai cerca de 60 dB/década (3ª ordem, propriedade do circuito) [DERIV]. Ir de 20 para 40 kHz com o mesmo LCL dá cerca de 18 dB a mais de atenuação no ripple de fsw.
- **Posicionamento da ressonância:** fres = fsw/rf, com rf ≈ 3,1 a 4,5 e mínimo 2 (Peña-Alzola 2014, §III.A). Além disso, fres > h_max · f1 com margem (IET 2024).
- **Ordem máxima e precisão:** modele o atraso de 1,5·Ts. Para fs = fsw (amostragem simples), a defasagem na 50ª/60 Hz é cerca de 81° a 20 kHz e cerca de 40° a 40 kHz [DERIV]. Recomendação para a plataforma:
  - **IGBT 16 a 20 kHz:** limitar a compensação útil à 50ª, com atenuação degradada nas ordens > 25ª. É coerente com o mercado (TDK, Schaffner, PQactiF: 2ª a 50ª).
  - **SiC ≥ 40 kHz:** permitir até a 50ª com melhor atenuação. Até a 60ª só se o fabricante declarar (Danfoss declara 2ª a 60ª a 40 a 60 kHz).
- **THDi residual:** CoePower declara < 5 % (podendo chegar a < 3 %) no SiC contra 5 a 8 % no IGBT [FAB]. Yingtong declara < 3 % [FAB]. Validação independente: [NÃO ENCONTRADO]. Use como dado do fabricante, não como resultado da simulação.
- **Resposta dinâmica:** MTE < 50 µs; TDK (IGBT) reação de cerca de 50 µs e resposta total < 5 ms; Circutor < 20 ms. Os valores são de fabricante e não diferenciam claramente SiC de IGBT.

### 6.5 Alta frequência e EMI (o que a simulação deve sinalizar)

- **Alerta quando fsw ou 2·fsw cair em 2 a 150 kHz** (IEC 61000-2-2 AMD1/AMD2), **ou quando n·fsw ≥ 150 kHz** com amplitude relevante (CISPR 11 / IEC 61000-6-4).
- Faixas "amigáveis" (Wolfspeed PRD-08907, pág. 11): ≤ 47 kHz, 60 a 67 kHz e 120 a 135 kHz.
- Para fsw variável (40 a 90 kHz, CoePower), registre o pior caso: o 2º múltiplo de 90 kHz é 180 kHz.
- **Ressonância da rede em alta frequência:** se o modelo de rede tiver capacitâncias (bancos, filtros EMI de VFD, cabos), varra a impedância até pelo menos 2·fsw_max e aponte ressonâncias perto de fsw. A lógica de detecção de ressonância com adaptação de fsw (Danfoss) mostra que isso ocorre na prática.

### 6.6 Proteção e confiabilidade (parâmetros de checagem, não de simulação)

- Proteção de curto do módulo SiC: **≤ 2 a 3 µs**. Peça ao fabricante (Wolfspeed < 1,8 µs; Fuentes < 3 µs).
- A coordenação com MCCB não muda o requisito interno do módulo, mas a robustez a falhas externas é menor que a do IGBT (10 µs).
- Peça à CoePower: qualificação dos MOSFETs (JEDEC JEP184/JEP194/JEP195/JEP203/JEP204, ou AQG 324), dados de H3TRB/HV-H3TRB, curva de vida em ciclagem de potência (ΔTj × Nf), FIT por raios cósmicos em função de VDC e altitude, e perdas × corrente × temperatura ambiente.

---

## 7. O que muda na simulação (recomendações concretas)

| # | Parâmetro na plataforma | Valor recomendado (default SiC) | Valor IGBT (2ª opção) | Fonte |
|---|---|---|---|---|
| 1 | Perda do módulo a plena carga, 150 A/400 V | Base: 1,0 a 1,5 % (CoePower) [FAB]. **Conservador: 2,0 % (2120 W)** | 3 % (η 97 %) | CoePower (briefing); Danfoss fact sheet pág. 2; Wolfspeed/Sinexcel 97 %; TDK < 3 % |
| 2 | Modelo de perda vs carga | P0 + k1·I + k2·I²(R_DS(on)(Tj)) | P0 + V_CE0·I_avg + r·I_rms² + Esw(Tj) | MDPI 2025 eqs. 5-12 |
| 3 | Coeficiente de temperatura de R_DS(on) | **+0,48 %/K** (×1,6 de 25 a 150 °C); ×1,8 até 175 °C | VCE(sat) +0,13 %/K | CAB016M12FM3 pág. 2; FF150R12RT4 pág. 2 |
| 4 | Coeficiente de temperatura de Esw | **+0,1 %/K** | **+0,64 %/K** (datasheet) ou 0,3 %/K (genérico) | idem; Semikron AN 1403 pág. 4 |
| 5 | Expoente de tensão Kv | [NÃO ENCONTRADO] para SiC. Usar 1 (linear) como PREMISSA e sinalizar | 1,2 a 1,4 | Semikron AN 1403 pág. 4; MDPI 2025 eq. 8 (linear em V_DC) |
| 6 | Tj máxima de projeto | 150 °C contínuo (175 °C só intermitente) | 150 °C (Tvj op) | CAB016M12FM3; FF150R12RT4 |
| 7 | Derating por ambiente | 100 % até 40 °C. Acima, pelo modelo térmico (PREMISSA) | idem | Danfoss 40 °C; Circutor 45 °C |
| 8 | Derating por altitude | 5 %/1000 m acima de 1000 m (máximo 4000 m) | idem (sem dado próprio) | Danfoss pág. 2 |
| 9 | fsw | 40 kHz nominal (CoePower). Pior caso de EMI em 90 kHz | 16 a 20 kHz | CoePower [FAB]; Schaffner/TDK/PQactiF |
| 10 | Ordem máxima compensável | 50ª. 60ª só se o fabricante declarar | 50ª, com atenuação reduzida acima da 25ª | Danfoss 2-60; TDK/Schaffner 2-50; §2.3 [DERIV] |
| 11 | Atraso de controle | 1,5/fs | 1,5/fs | Peña-Alzola 2014 eq. (8) |
| 12 | Ressonância LCL | fres = fsw/(3,1 a 4,5) e > h_max·f1 | idem | Peña-Alzola 2014 §III.A; IET 2024 |
| 13 | Ripple | ΔI ∝ V_passo/(L·fsw). Com fsw dobrada, L/2 para o mesmo ripple | referência | §6.4 [DERIV]; Fuentes 2021 (filtro −2/3) |
| 14 | Alerta EMI | fsw, 2·fsw em 2-150 kHz; n·fsw ≥ 150 kHz | idem (múltiplos mais altos) | IEC 61000-2-2 AMD1; Wolfspeed PRD-08907 pág. 10-11 |
| 15 | THDi residual | Dado de fabricante (< 5 %, < 3 % possível) [FAB]. Não é resultado de modelo | 5 a 8 % [FAB] | CoePower; Yingtong |
| 16 | Calor no painel (por módulo de 150 A/400 V) | 1,04 a 1,56 kW (CoePower) / 2,1 kW (Danfoss) | ~3,1 kW (97 %) | [DERIV] de 1 |
| 17 | 690 V | Só com módulo SiC de 1700 V declarado pelo fabricante. Penalizar η (MDPI: −0,9 p.p. de 800 para 1200 V DC) | **IGBT continua default em 690 V** até haver produto SiC 690 V comprovado | MDPI 2025 Tab. 5; Fuentes 2021; §5 |
| 18 | Ciclagem | Calcular ΔTj. Sinalizar cargas cíclicas, com vida SiC possivelmente até 5× menor no mesmo encapsulamento | referência | SSP 360 (citação); Fuentes 2021 |

**[DERIV] sobre "cabem 8 módulos SiC no mesmo painel?"**
- Em calor, 8 módulos SiC de 150 A dissipam 8 × 1,04 a 1,56 kW = 8,3 a 12,5 kW (valor CoePower), ou 8 × 2,12 = 17 kW (referência Danfoss).
- 5 módulos IGBT dissipam cerca de 5 × 3,1 = 15,6 kW.
- Ou seja, só cabe termicamente com os números CoePower. A limitação de MCCB e espaço do gabinete fica fora do escopo desta pesquisa.

---

## 8. Lacunas e o que pedir à CoePower

1. Tabela de perdas × corrente (25/50/75/100 %) × temperatura ambiente (25/40/50/55 °C), em 400 e 480 V.
2. Curva de derating por ambiente e por altitude.
3. Datasheet do módulo de potência SiC usado (fabricante, RDS(on), Esw, Rth) e topologia (2 ou 3 níveis).
4. Faixa e lei de variação da fsw (40 a 90 kHz), relatório de emissão conduzida (CISPR 11 / IEC 61000-6-4, classe A ou B) e emissões de 2 a 150 kHz.
5. Tempo de proteção de curto. Qualificação JEDEC/AQG 324. H3TRB. Curva de ciclagem de potência.
6. Ordem máxima, atenuação por ordem e tempo de resposta medidos.
7. Disponibilidade de versão de 690 V (módulo SiC de 1700 V).
