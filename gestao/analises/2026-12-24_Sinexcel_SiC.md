# Sinexcel – linha SiC (MOSFET de carbeto de silício) para AHF e SVG – pesquisa de fontes primárias

Data da pesquisa: 24/12/2026. Só web, só leitura. Nenhum valor foi estimado: quando não achei, está escrito "não encontrado".
Numeração de página: "PDF p.X" é a página do arquivo PDF (contando do 1); entre parênteses, o número impresso quando é diferente.

## 0. Conclusão rápida

- **A linha SiC existe e é oficial.** O nome é **Sinexcel Ultra Series** ("Ultra AHF" e "Ultra SVG"). Também aparece como "P5 series" no estudo de caso da Wolfspeed e na URL da página (P5.php). O fabricante escreve "Revolutionary SiC Mosfet Technology". Os semicondutores são módulos SiC WolfPACK da Wolfspeed. Existe ainda uma linha pequena, **BLADE AHF** (5/10/15 A, SiC).
- **As linhas IGBT** são a Standard AHF/SVG e, provavelmente, a PRO AHF/SVG. Elas têm média de 20 kHz e ≥97 % (a PRO tem pico de 98,5 %). A página da Standard SVG cita "DSP/IGBT".
- **Tensões da linha SiC:** 400 V (380/400/415 V, faixa 228–456 V) e 220 V (CE). Existe só **um modelo 480 V**: AHF Ultra ETL 150 A, 3P3W. **Não encontrei Ultra SiC em 600 V nem em 690 V**. Os 600/690 V da Sinexcel são só da linha Standard (IGBT).
- **Preço:** não encontrado em nenhuma fonte.

### Fontes usadas (URLs)
| ID | Fonte | Tipo |
|---|---|---|
| F1 | https://en.sinexcel.com/power/P5.php | Fabricante – página do Ultra AHF (tabela de especificação) |
| F2 | https://en.sinexcel.com/power/ultra-svg.php | Fabricante – página do Ultra SVG |
| F3 | https://en.sinexcel.com/power/ahf.php | Fabricante – AHF Standard / PRO / BLADE |
| F4 | https://en.sinexcel.com/power/svg.php | Fabricante – SVG Standard / PRO |
| F5 | https://shop.fortop.co.uk/files/ultra-ahf-specification_3826264438083.pdf | Datasheet Sinexcel "Ultra Series AHF" (1 p.) hospedado no distribuidor Fortop UK. Documento com marca Sinexcel. |
| F6 | https://shop.fortop.co.uk/files/sinexcel-ultra-300a-ahf-specificationv11_3826264437897.pdf | Datasheet Sinexcel Ultra AHF 300A v1.1 (1 p.), via Fortop |
| F7 | https://shop.fortop.co.uk/files/ultra-ahf-user-manual-v30_3826264438140.pdf | Manual Sinexcel Ultra AHF V3 (01/11/2023), 169 p., via Fortop |
| F8 | https://shop.fortop.co.uk/files/ultra-svg-specification_3826264440210.pdf | Datasheet Sinexcel "Ultra Series SVG" (1 p.), via Fortop |
| F9 | https://shop.fortop.co.uk/files/ultra-svg-user-manual-v11_3826264445149.pdf | Manual Sinexcel Ultra SVG V2 (01/11/2023), 150 p., via Fortop |
| F10 | https://wolfspeed.com/knowledge-center/article/wolfspeed-and-sinexcel-deliver-silicon-carbide-to-power-quality-solutions | Wolfspeed (fornecedor do SiC), 07/07/2023 |
| F11 | https://mtecorp.com/wp-content/uploads/SyntriX-AHF-TRM-E-2025.pdf | **SECUNDÁRIA:** MTE SyntriX AHF, rebrand do Ultra 480 V da Sinexcel para os EUA (manual TRM jun/2025) |

Observação: F5–F9 são documentos com marca Sinexcel, mas eu os baixei do site do distribuidor Fortop. O site da Sinexcel tem botões "View manual" sem link público.

---

## 1. Ultra AHF (SiC) – 400 V CE (também existe em 220 V CE)

Linha comum a todos os modelos (F1, F5, F7 PDF p.77–78 / impressas 64–65):

| Parâmetro | Valor | Fonte |
|---|---|---|
| Tensão nominal | 380/400/415 V (228–456 V); F-N 220/230/240 V (132–264 V) | F1, F5, F7 p.77 |
| Frequência | 50/60 Hz auto (45–62,5 Hz) | F1, F5 |
| Ligação | 3P3W / 3P4W (mesmo módulo) | F1, F5; F7 p.7–8 (tabela de modelos) |
| Paralelo | "Unlimited"; 1 IHM 7" controla até 16 módulos ("Slave module quantity 1~16") | F1, F5; F7 PDF p.70 |
| Ordens de compensação | 2ª–50ª, seleção por ordem | F1, F5 |
| Taxa de compensação | >97 %; harmônicas altas (31ª–51ª) >95 % | F1 (texto), F5 |
| Sequência zero | 3× a capacidade, >97 % | F1, F5 |
| Tempo de reação / resposta total | <50 µs / <5 ms | F1, F5 |
| THDi residual | Não há valor garantido de THDi residual. O auto fine-tuning busca "THDi<5%" (com CT do lado da fonte) | F7 PDF p.14 |
| Frequência de chaveamento | Média 40 kHz, até 95 kHz | F1, F5 |
| Comunicação | RS485 + Ethernet (RJ45); Modbus RTU, TCP/IP. Terminais internos: 422 (paralelo), 485 (módulo↔IHM 7"), CAN (entre módulos), LAN e contatos secos opcionais | F1, F5; F7 PDF p.21–22, p.53 |
| IHM | 4,3" no módulo (parede, LCD); LED no rack; 7" central | F1; F7 PDF p.16 |
| CT | Lado da carga ou da fonte. Secundário **1 A ou 5 A**: 1 A → 10/1–6000/1; 5 A → 50/5–30000/5. A tabela de parâmetros da IHM diz "secondary of CT only can be 5" (1000:1 entra como 5000). As duas informações estão no manual e são conflitantes. | F7 PDF p.153 e p.61–62 / p.70 |
| Temperatura de operação | −10 a 40 °C, "may derate capacity if ambient temperature exceeds 40℃". **A Sinexcel não publica uma regra numérica de derating por °C.** | F1, F5, F7 p.78 |
| Derating térmico interno (firmware) | Se a temperatura do semicondutor passar de 95 °C por 10 min, a capacidade cai 10 %. O passo se repete até no máximo −50 %. Volta ao nominal abaixo de 85 °C. Acima de 100 °C: alarme e desligamento; religa abaixo de 60 °C por 5 min. (O manual ainda escreve "IGBT" aqui, texto herdado.) | F7 PDF p.71, p.90 |
| Altitude | ≤1500 m; de 1500 a 4000 m, −1 % a cada 100 m | F1, F5; F7 PDF p.31 |
| Armazenamento / umidade / IP | −40 a 70 °C / 5–95 % sem condensação / IP20 (customizável) | F5 |
| Certificação | CE (400 V). F5 também cita ETL para a versão 380–480 V | F5 |
| Gabinetes (400 V, 25–150 A) | Flexi 600×1000×2200: 6 módulos; Flexi 800×800 / 800×1000 / 1000×1000 ×2200: 8 módulos (entrada de ar frontal, saída traseira, IP20). Top-vent W800/W1000/W1200 ×600×2200: 4/5/6 módulos (entrada frontal, saída pelo topo). IP54 700×900×1800: 5; IP54 1000×1000×2200: 6. Máx. 1200 A (8×150 A) por gabinete; 16 módulos / 2400 A por IHM. | F7 PDF p.24; F1 |

Valores por modelo. Para montar a tabela, alinhei as colunas do datasheet F5 pela posição horizontal do texto no PDF. As células mescladas valem para várias correntes. O resultado bate com a tabela HTML de F1 (colspan) e com a numeração das figuras de F7.

| Modelo (Ultra AHF 400 V) | 25/35 A | 50/60 A | 75 A | 100 A | 150 A | 300 A |
|---|---|---|---|---|---|---|
| Eficiência | 99 % | 99 % | 99 % | 99 % | 99 % | 98,5 % (F5, F6) |
| Perdas (W) | não encontrado | não encontrado | não encontrado | não encontrado | não encontrado | não encontrado |
| Ar de refrigeração | 180 CFM | 180 CFM | 180 CFM | 165 CFM | 240 CFM | 480 CFM (F5); "80 CFM×6" (F6) |
| Ruído | <60 dB | <60 dB | <60 dB | <60 dB | <65 dB | <68 dB |
| Dimensões L×P×A (mm) | 500×470×88 | 500×470×88 | 500×470×88 | 500×520×88 | 500×520×100 | 500×646×220 |
| Peso líquido | 24 kg | 24 kg | 24 kg | 25 kg (F5, F7) / 27 kg (F1) | 32 kg (F5, F7) / 31 kg (F1) | 63 kg (F5, F7) / **50 kg** (F6 v1.1) |
| Montagem | parede, rack, gabinete | idem | idem | idem | idem | só parede e rack |
| Even harmonics | >97 % | >97 % | >97 % | >97 % | >97 % | >95 % |

Notas de dimensão (desenhos do F7, PDF p.18–20). O texto dá a mesma dimensão para parede e rack, mas os desenhos mostram diferenças:
- 25–75 A **parede**: corpo 500 (L) × 470 (A) × 91 (P); 541 de altura com suportes.
- 25–75 A **rack**: 518/530 (L, com alças) × 551,5 (P) × 88 (A, 2U).
- 100 A parede: 504 × ~561,5 × 88/91.
- 150 A parede: 504 × ~581 × 100/103. 150 A rack: 518/530 × 520 × 100.
- Os desenhos de 300 A não têm legibilidade suficiente. Use o valor do texto: 500×646×220.

Discrepância: o banner de F1 fala em "≥18KG", mas nenhuma tabela traz um modelo de 18 kg.

### 1b. Ultra AHF 480 V ETL 150 A (único Ultra acima de 400 V) – F7 PDF p.79 (impressa 66)
| Parâmetro | Valor |
|---|---|
| Corrente | 150 A |
| Tensão | 380–480 V (−10 %/+10 %) |
| Ligação | **somente 3P3W** |
| Eficiência | ≥99 % |
| Chaveamento | Média 40 kHz |
| Resposta | <50 µs / <5 ms |
| Ar / ruído | ~240 CFM (ventilador PWM 10–100 %) / <65 dB |
| Comunicação | RS485 + Ethernet (opcional); Modbus RTU |
| Dimensões / peso | 500×620×190 mm; ~36 kg (com potting); 41 kg embalado |
| Ambiente / altitude | −10 a 40 °C (derating acima de 40 °C) / −1 % a cada 100 m acima de 1500 m |
| Certificação | ETL |

**Fonte secundária (MTE SyntriX = rebrand nos EUA), F11 PDF p.58–60:**
- Modelos 50/75/100/150 A em 480 V, 3P3W, até 16 módulos em paralelo, ≥99 %.
- **Perdas típicas na corrente nominal: 831 / 1247 / 1662 / 2490 W** (50/75/100/150 A).
- Peso 80 lb.
- **Curva de derating por temperatura (lida do gráfico):** 100 % a 40 °C, 85 % de 41 a 45 °C, 70 % de 46 a 50 °C.
- Altitude: curva de −1 % a cada ~100 m a partir de 4590 ft.

Atenção: 2490 W em 150 A × 480 V (≈125 kVA) dá cerca de 2 %, o que não fecha com "≥99 %" no mesmo documento. Trate como dado da MTE, não da Sinexcel.

---

## 2. Ultra SVG (SiC) – 400 V CE (também existe em 220 V CE: 15/25/50/100 kvar)

Linha comum (F2, F8, F9 PDF p.72):

| Parâmetro | Valor | Fonte |
|---|---|---|
| Modelos 400 V | 30, 50, 100, 200 kvar. F2 lista "50K/60K/100K/200K". A tabela oficial de pedidos (F9) traz 30/50/100/200 kvar. | F8; F9 PDF p.7–8; F2 |
| Código | Exemplo: "SVG Ultra100K44LHL" = Ultra SVG 100 kvar, 400 V 3P4W, parede, IHM 4,3" | F9 PDF p.7 |
| Tensão | 380/400/415 V (228–456 V); ETL "compatible 380~480V type" | F8; F9 p.72 |
| Ligação | 3P3W / 3P4W | F8; F9 p.7–8 |
| Paralelo | Unlimited; até 16 módulos por IHM 7" | F8; F9 PDF p.67; F2 |
| Resposta | <50 µs rápida; total <5 ms (F8) ou <15 ms (F2, F9) | F2, F8, F9 |
| FP alvo | −1 a +1 | F8 |
| Chaveamento | Média 40 kHz, até 95 kHz | F2, F8 |
| Comunicação | RS485 + Ethernet RJ45 (F9: Ethernet opcional); Modbus RTU, TCP/IP; CAN entre módulos; 422 para paralelo | F8; F9 PDF p.48 |
| CT | Secundário 1 A (10/1–6000/1) ou 5 A (50/5–30000/5); escolher de 1,5 a 4× a corrente máxima da carga; corrente no secundário <3,9 A | F9 PDF p.144–147 |
| Temperatura | −10 a 40 °C (derating acima de 40 °C, sem regra numérica); armazenamento −40 a 70 °C | F8; F9 p.72 |
| Derating interno | Igual ao AHF: 95 °C por 10 min → −10 % por passo, até −50 %; volta ao nominal abaixo de 85 °C | F9 PDF p.68 |
| Altitude | −1 % a cada 100 m acima de 1500 m (até 4000 m) | F8; F9 PDF p.27 |
| Gabinetes | Flexi 600×1000×2200: 6; Flexi 800×800 / 800×1000 / 1000×1000: 8 (30–100 kvar); top-vent 4/5/6; IP54 1800H: 5; IP54 2200H: 6. Faixa por gabinete: 100–800 kvar | F9 PDF p.20–21 |

| Modelo (Ultra SVG 400 V) | 30 kvar | 50 kvar | 100 kvar | 200 kvar |
|---|---|---|---|---|
| Eficiência | 99 % | 99 % | 99 % | 98,5 % (F8; mesmo padrão do AHF 300 A) |
| Perdas (W) | não encontrado | não encontrado | não encontrado | não encontrado |
| Ar | 180 CFM (F8); "50 CFM×3" (F9) | 180 CFM | 240 CFM (F8); "80 CFM×3" (F9) | 480 CFM |
| Ruído | <60 dB | <60 dB | <65 dB | <68 dB |
| Dimensões (mm) | 500×470×88 (F8) / 500×520×88 (F9) | idem | 500×520×100 | 500×646×220 |
| Peso | 24 kg (F8) / 25 kg (F9) | idem | 32 kg (F8, F9); 31 kg (F2) | 63 kg |
| Montagem | parede, rack, gabinete | idem | idem | só parede e rack |

Uma Ultra SVG em 480 V só aparece como "compatible 380~480V" (ETL) e como menção à tensão de barramento de um "480V module" (F9 PDF p.59). **Não encontrei tabela de modelos 480 V da Ultra SVG. Não existe Ultra SVG em 690 V.**

---

## 3. BLADE AHF (SiC, pequeno) – F3
5/10/15 A; 400 V (228–456 V); 3P3W/3P4W; ordens 2ª–61ª; chaveamento médio 50 kHz, até 90 kHz; 4,98 kg; 410×340×45 (rack) / 410×45×340 (parede); WiFi / LED / IHM 7". Eficiência, perdas e temperatura: não encontrados.

---

## 4. SiC (Ultra) × IGBT (Standard/PRO) – o que é oficial

| Item | Ultra (SiC) | Standard (IGBT) | PRO | Fonte |
|---|---|---|---|---|
| Eficiência | 99 % (98,5 % no 300 A / 200 kvar) | AHF ≥97 %; SVG ≥97 % | pico de 98,5 % | F1, F3, F4 |
| Chaveamento | 40 kHz em média, até 95 kHz | 20 kHz em média | 20 kHz em média | F1, F3 |
| Ordens | 2ª–50ª (BLADE 2ª–61ª) | 2ª–50ª | 2ª–50ª | F1, F3 |
| Tensões | 220/400 V (+ um 480 V de 150 A) | 220/400/480/600/690 V | 400 V | F3, F4, F7 |
| Tamanho e peso | Wolfspeed: "over 50% reduction in size and over 40% reduction in weight"; IGBT antigo com "97% peak efficiency" | – | PRO AHF 150 A: 500×550×190, 40 kg; PRO SVG 100 kvar: 35 kg | F10, F3, F4 |
| Economia de energia (calculadora do site) | Fórmula oficial: U·I·√3·**0,02**·8760 (diferença de 2 % entre Ultra e Standard). Exemplo: 100 kvar a 415 V ≈ 18.890 kWh/ano | | | F1 (script), F2 |

A Sinexcel não publica uma tabela formal de perdas em W, nem para SiC nem para IGBT. A única comparação numérica oficial é a de eficiência: 99 % contra 97 %.

## 5. Preço
Não encontrado em nenhuma fonte (fabricante, distribuidor ou MTE).

## 6. O que não encontrei (precisa ser pedido à Sinexcel ou à CoePower por RFQ)
- Perdas em W por modelo, publicadas pela própria Sinexcel.
- Regra numérica de derating acima de 40 °C publicada pela Sinexcel. Existe apenas a curva da MTE (rebrand 480 V): 85 % de 41 a 45 °C e 70 % de 46 a 50 °C.
- Ultra em 600/690 V.
- Tabela de modelos 480 V da Ultra SVG.
- Ligação 3P4W em 480 V: o 480 V é só 3P3W.
- THDi residual garantido: só existe a meta "THDi<5%" do auto-tuning.
- Preço.
