# Banca 03: curto-circuito, suportabilidade de barramento e arco elétrico (FSEN, caso Fraport AHF-1200A-380V)

Parecer independente de um membro da banca, escrito com ceticismo. Escopo: `fsen/ativo.py` (ik_iec60909), `fsen/ativo_eletrico.py`, `fsen/arco.py`, `fsen/painel3d_ativo.py` e `fsen/painel_ativo.py`. Resultados auditados: RESUMO.md e PT_Portugues (Projeto Executivo, Etiquetas) de `fraport_F22/AHF-1200A-380V_20261225_1248`.
Recálculo: `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\banca\scripts\curto_arco_fraport.py`. A plataforma foi apenas lida. Para o arco, o recálculo usa o mesmo módulo `arcflash` (MIT) da plataforma: confere as entradas e as configurações, mas não valida o módulo de forma independente.

Classificação usada: **CORRETO** / **ERRADO** / **SEM FONTE** / **DISCUTÍVEL**. Severidade: A (alta), M (média), B (baixa).
Onde a referência foi citada de memória, o texto traz a marca "(de memória, confirmar)".

---

## 1. Curto-circuito, IEC 60909-0:2016

| # | Ponto | Plataforma | Recalculado | Classe / Sev. | Arquivo:linha |
|---|---|---|---|---|---|
| 1.1 | c_max BT = 1,10 | 1,10 | Tab. 1 (BT com tolerância +10 %) → 1,10. No Brasil (PRODIST, faixa adequada até +5 %) caberia 1,05, então 1,10 é conservador | CORRETO | ativo.py:290 |
| 1.2 | KT = 0,95·cmax/(1+0,6·xT) | 1,009 | xT = 0,0593 → KT = 1,0091 | CORRETO | ativo.py:306 |
| 1.3 | Ik3 no QGBT | 55,2 kA | 55,21 kA | CORRETO | ativo.py:312 |
| 1.4 | κ = 1,02 + 0,98·e^(−3R/X) e ip | 1,64 / 128 kA | 1,645 / 128,4 kA | CORRETO | ativo_eletrico.py:130-131, 233-234 |
| 1.5 | R/X do trafo 0,15 | PREMISSA declarada | Para um trafo de 2000 kVA, uR ≈ 1 % dá R/X ≈ 0,17. 0,15 é ligeiramente conservador para κ | DISCUTÍVEL / B | ativo.py:291 |
| 1.6 | Contribuição de motores (§3.8/§6.9 IEC 60909-0) | não considerada | Os VACON NX com retificador a diodo não contribuem. Faltam a lista de motores com partida direta no QGBT e a contribuição do próprio AHF (≈ 1,2 kA, cerca de 2 %) | SEM FONTE / B | ativo.py:294-313 |
| 1.7 | Ik no painel com R do cabo a **90 °C** e pelicular | 44,3 kA | Para o **máximo**, a IEC 60909-0 manda usar R a 20 °C: Ik3 = 44,9-45,0 kA (+1,4 %). O ρ 0,017241 subestima R frente à IEC 60228 (0,0991 Ω/km para 185 mm²) | ERRADO (método) / B | ativo_eletrico.py:151, 276-277 |
| 1.8 | ip no painel calculado com o κ do QGBT (1,64) | 103 kA | No painel R/X = 0,31-0,36, κ = 1,35-1,41 e ip = 85-90 kA. A plataforma superestima ip em 15-21 % (força em 32-46 %). É conservador, mas não é o valor da norma | DISCUTÍVEL (conservador) / M (ver 3.x) | ativo_eletrico.py:438 |
| 1.9 | Corrente **mínima** de falta | não calculada | Ik3 min no painel (cmin 0,95, sem KT, cabo a 90-160 °C) = 37,7-38,4 kA; Ik2 min = 32,6 kA; Ik1 fase-PE no fim do cabo (PE 95, X do laço 0,2 Ω/km PREMISSA) = 19,4 kA (mín.) a 24,2 kA (máx.). Esses são os valores que devem conferir o instantâneo do -QF1 (cabo) e o Ii do -Q01 | SEM FONTE (falta o cálculo) / M | ativo_eletrico.py:257-258, 436 |
| 1.10 | Icm = n·Icu (tab. 2 IEC 60947-2) | n por faixa | 1,5/1,7/2,0/2,1/2,2 com limites 6/10/20/50 kA conferem | CORRETO | ativo_eletrico.py:39, 134-136 |

---

## 2. Adiabático (IEC 60364-4-43 §434.5.2, IEC 60364-5-54 §543.1.2, NBR 5410, IEC 60949)

| # | Ponto | Plataforma | Recalculado | Classe / Sev. | Arquivo:linha |
|---|---|---|---|---|---|
| 2.1 | k = 143 (Cu/XLPE-EPR 90 → 250 °C) e k = 176 (PE isolado fora do cabo, XLPE, 30 → 250 °C) | 143 / 176 | Conferem com a tab. A.54.2 / NBR 5410 tab. 30/58 (de memória, confirmar numeração NBR) | CORRETO | ativo_eletrico.py:23, 163 |
| 2.2 | **I²t calculado como Ik²·t para t = 50 ms**, sem a componente contínua | ramal: S ≥ 69 mm² (70 instalado, "OK") | O próprio comentário da linha 26 diz que **abaixo de 0,1 s** vale o I²t do fabricante (§434.5.2), porque a assimetria pesa. Pela IEC 60909-0 / IEC 60865-1, a integral de Joule é Ik²·(m+n)·Tk. Com κ 1,64 e Tk 50 ms, m = 0,372. Com κ do painel 1,35-1,40, m = 0,16-0,19. **S ≥ 74,6 a 81,1 mm² > 70 mm²**. I²t presumido com m: 134,6 MA²s (98,1 sem m), contra 100,2 MA²s admissíveis no ramal de 70 mm². **O ramal reprova** se o geral não for limitador | ERRADO / A | ativo_eletrico.py:448-457 (também 157, 163, 461) |
| 2.3 | Duas verificações do mesmo ramal com tempos diferentes | "Curto no cabo do módulo" S ≥ 44 mm² (20 ms) e "Ramal… adiabático" S ≥ 69 mm² (50 ms) | Mesma grandeza, dois resultados no memorial. Isso contraria a regra de uma informação num só lugar, e o valor de 20 ms não tem base: não existe I²t de catálogo por trás dele | ERRADO (incoerência) / M | ativo_eletrico.py:343-345 (T_CURTO_S, linha 27) |
| 2.4 | Alimentador: S_cc = Ik/npar | 43,2 mm² por condutor | Numa falta junto à origem de um dos condutores em paralelo, esse condutor leva quase a Ik inteira, e não Ik/2 (IEC 60364-4-43 Anexo A, condutores em paralelo; de memória, confirmar). Com Ik inteira e m: 101 mm² < 185 mm². Passa, mas o método está errado | ERRADO (método) / B | ativo_eletrico.py:157 |
| 2.5 | **Tempo do -QF1 incoerente entre cabo e arco** | cabo e PE verificados a 50 ms (instantâneo do -QF1); arco do lado de linha a 500 ms (o mesmo -QF1, "adotado") | É o mesmo disjuntor com dois tempos. Se forem 500 ms, PE 95 mm² com Ik1 de 24 kA pede S ≥ 97 mm² (k 176) e **reprova por pouco**. Com Ik3 do QGBT (critério da plataforma), pede 222 mm². Os -QF1/-QF2 são **novos e especificados por este projeto**: a plataforma pode fixar o ajuste deles em vez de adotar 500 ms (ver 4.6) | ERRADO (incoerência) / A | ativo_eletrico.py:257-258, 291-295, 507 |
| 2.6 | PE do ramal 35 mm² (Projeto Executivo, folhas 4/6) | não verificado | Falta fase-PE nos bornes do módulo, Ik1 até cerca de 24 kA: 24²×0,05 ≈ 29 MA²s. O PE de 35 mm² admite 37,9 MA²s (k 176, condutor separado) ou 25,1 MA²s (k 143, no mesmo cabo). Margem baixa ou reprovação, conforme o tipo de PE | SEM FONTE / M | ativo_eletrico.py:427-457 (ausente) |
| 2.7 | Ramal sem proteção no ponto de redução de seção (≤ 3 m, §434.2.1) e condutores não protegidos dentro do conjunto (NBR IEC 61439-1 §8.6.4, tab. 4) | citado | Conceito correto. Falta declarar qual linha da tab. 4 o cabo HEPR flexível 0,6/1 kV atende (isolação, fixação, afastamento de partes aterradas) | DISCUTÍVEL / B | ativo_eletrico.py:440-443 |

**Sobre a decisão de usar 50 ms como default**, que respeito: ela está coerente para o **arco do lado de carga**, porque 50 ms fica acima do tempo real de um MCCB no instantâneo, normalmente < 25 ms. Para o **adiabático** ela não é conservadora como parece, porque a corrente é tratada como simétrica, e a própria nota da linha 26 manda usar o I²t de catálogo abaixo de 0,1 s. Um MCCB de 800 A no instantâneo, com 44 kA, deixa passar tipicamente bem menos que 100 MA²s (valor de memória, confirmar na curva I²t do NS800H / T6H). Por isso a solução correta é **exigir no RFQ a curva I²t do geral ≤ 100 MA²s a 44,3 kA**, não aumentar o cabo.

---

## 3. Barramento, IEC 60865-1 (esforço eletrodinâmico e térmico)

Dados: barra Cu 50 × 10 mm por fase, faces largas voltadas, eixos a 35 mm (conferido no Corte A-A do Projeto Executivo: 35/35, espessura 10, 25 mm livres), vão de 200 mm, β 0,73.

| # | Ponto | Plataforma | Recalculado | Classe / Sev. | Arquivo:linha |
|---|---|---|---|---|---|
| 3.1 | Fm3 = μ0/2π·(√3/2)·ip²·l/am, fase central | am = a = 35 mm | Para seção retangular, am = a/k12 (IEC 60865-1 §5.4.2, Fig. 1; de memória, confirmar). Por integração numérica, k12 = 0,804 → am = 43,5 mm. A força cai 20 %. A plataforma fica a favor da segurança, mas não segue a norma | DISCUTÍVEL (conservador) / B | ativo_eletrico.py:473 |
| 3.2 | σm = Vσ·Vr·β·Fm·l/(8Z), Z = b·d²/6 = 833 mm³, Vσ·Vr = 1 | σ = 230 MPa (Fm 10,4 kN) | Com os dados da plataforma: 228,6 MPa ✔. **Pela norma** (κ do painel e am = a/k12): σ ≈ 126-136 MPa | CORRETO (fórmula) | ativo_eletrico.py:475 |
| 3.3 | Limite q·Rp0,2, q = 1,5, Rp0,2 = 180 N/mm² | 270 MPa | q = 1,5 confere para seção retangular. Rp0,2 180 é o mínimo do Cu-ETP R240 da EN 13601 (de memória, confirmar). Se a montadora usar barra recozida (R200), o Rp0,2 pode ficar < 120 e o limite cai para < 180 MPa: o vão de 200 mm reprova com os números da plataforma. O RFQ já pede o certificado. Precisa **especificar o estado R240 (meio-duro) explicitamente** | DISCUTÍVEL / M | ativo_eletrico.py:51-54, 470 |
| 3.4 | σ = 230 MPa > Rp0,2 = 180 MPa | aceito porque ≤ 1,5·Rp0,2 | Com q = 1,5 a barra **pode deformar de forma permanente** (critério plástico). Ar livre da ponta do pino até a outra fase: **10 mm contra 8 mm mínimos**, ou seja, 2 mm de margem. Uma flecha residual de poucos mm reprova o §10.11.5.6 (folgas após o curto). Calculado corretamente (σ ≈ 130 MPa < Rp0,2), o regime é elástico e o problema desaparece. Recomendo calcular pela norma e **limitar σ ≤ Rp0,2 onde a folga é < 3 mm acima do mínimo** | DISCUTÍVEL / M | ativo_eletrico.py:479, 485-489 |
| 3.5 | Furo / pino M8 prensado na barra | não considerado | Com furo de cerca de 8,5 mm na largura de 50, Z líquido = 692 mm³ (σ × 1,205). Com os números da plataforma, **277 MPa > 270** se o furo cair no ponto de momento máximo. Pela norma (≈ 130 MPa → 157 MPa), passa | DISCUTÍVEL / M | ativo_eletrico.py:469 |
| 3.6 | Frequência própria e VF | não calculada; texto diz "VF pode elevar até 2,7×" com status OK | fc = 3,56/l²·√(EJ/m') = 924 Hz (sem massas de derivações) → fc/f ≈ 15. Pela Fig. 4 da IEC 60865-1 (de memória, confirmar), VF·Vr ≈ 1, o que torna o Fd = 1,1·Fm da plataforma aceitável. **O cálculo de fc tem de entrar no memorial**, junto com as massas das derivações e terminais. O texto atual ("até 2,7×") e o status OK se contradizem | SEM FONTE / M | ativo_eletrico.py:497-500 |
| 3.7 | Força no apoio Fd = α·Fm, α = 1,1 (interno) | 11,6 kN | 11,5 kN com os dados da plataforma; **6,3-7,9 kN pela norma**. Apoio extremo α = 0,4: 4,2 kN. **O apoio de baixo é o próprio disjuntor** (a barra "fica presa ao geral pela H1"): o borne do MCCB passa a ser um apoio do barramento, e ninguém verificou a força admissível nos terminais do disjuntor | SEM FONTE / A | ativo_eletrico.py:497; painel_ativo.py:1001-1003 |
| 3.8 | Suporte isolante especificado só por "resistência à flexão > 11,6 kN, resina/poliéster" | sem catálogo | A força útil do suporte tripolar (porta-barras) é a de catálogo e ensaio **naquela distância entre fases e naquele vão** (kA de crista declarado pelo fabricante do suporte), não a flexão de um isolador SM avulso. Isoladores SM de M8/M10 comuns ficam em poucos kN em balanço (de memória, confirmar). Sem catálogo o item não fecha. Ver também 5.3 (61439) | SEM FONTE / A | painel_ativo.py:996-1006 |
| 3.9 | Térmico: K = 226·√ln((234,5+200)/(234,5+90)) = 122, Icw 1 s = 61 kA | 61 kA / S ≥ 81 mm² | 122,1 ✔ e 61,1 kA ✔. θf 200 °C para cobre nu (IEC 60865-1 tab. 6) ✔. θi 90 °C é conservador (barra a 65 °C dá K = 138). **Falta o fator m**: Ith = Ik·√(m+n) → S ≥ 95 mm², ainda muito abaixo de 500 | ERRADO (método) / B | ativo_eletrico.py:48, 461-462 |
| 3.10 | Derivação M8: pino prensado, torque 20 N·m (DIN 43673) | 20 N·m | A DIN 43673 trata de **junta aparafusada passante**. Para pino prensado (clinching) em cobre valem o torque de arrancamento por giro e a força de extração do **fabricante do pino em cobre**. 20 N·m pode passar do torque-out de um M8 prensado em Cu (de memória, confirmar). "Palma ≤ 4 mm" é PREMISSA, e a folga de 10 mm só se mantém com palma ≤ 7 mm | SEM FONTE / M | ativo_eletrico.py:61-64 |
| 3.11 | Valor de reserva do passo = 30 mm quando `passo_mm` falta | 30 | A constante vigente é 35 mm (REQ-PNL-035). O fallback diverge da fonte | ERRADO / B | painel3d_ativo.py:71, 419, 681, 898 |
| 3.12 | Folga 8 mm para Uimp 8 kV (tab. 1 NBR IEC 61439-1) | 8 mm | Confere (caso A, campo não homogêneo; de memória, confirmar). Uimp 8 kV é escolha de projeto: 6 kV bastaria para 230/400 V categoria IV | CORRETO | ativo_eletrico.py:65 |

**Em resumo**, o cálculo da plataforma superestima as forças em cerca de 45-80 %: κ do QGBT no lugar do κ do painel, e am = a. Isso esconde um problema real (2.2) e cria problemas que não existem (3.4, 3.5). Faltam ainda os elos que a banca vai cobrar: suporte de catálogo, terminal do disjuntor como apoio, fc/VF e pino prensado.

---

## 4. Arco elétrico, IEEE 1584-2018

Recalculado com o mesmo módulo (Ibf 44,3 kA, 380 V, G 25 mm, D 455 mm):

| Config. | Caixa | Lado de carga 50 ms (E cal/cm²) | Lado de linha 500 ms | I_arc cheia / reduzida |
|---|---|---|---|---|
| VCB (plataforma) | 800 × 2200 × 800 | 2,45 | 24,5 | 25,3 / 22,1 kA |
| **VCBB** | 800 × 2200 × 800 | 3,91 | **39,1** | 29,2 / 25,5 kA |
| **HCB** | 800 × 2200 × 800 | 5,68 | **56,8** | 25,0 / 21,4 kA |
| VCB | 600 × 600 × 400 (compartimento) | 2,97 | 29,7 | |
| VCB, Ibf mín. 37 kA | 800 × 2200 × 800 | 2,17 | | 22,7 / **19,8 kA** |
| HCB, Ibf mín. 37 kA | | 5,03 | | 22,2 / **19,0 kA** |

| # | Ponto | Classe / Sev. | Arquivo:linha |
|---|---|---|---|
| 4.1 | **Só a configuração VCB.** Nos bornes de entrada do MCCB (lado de linha), os eletrodos terminam no corpo isolante do disjuntor, o que corresponde a VCBB. Se os terminais/espaçadores de 2 × 185 mm² apontarem para o trabalhador, vale HCB. Com VCBB o lado de linha vai a 39 cal/cm², no limite dos 40. Com HCB vai a 57 cal/cm², **acima de 40, e o status passaria a REPROVADO**. A etiqueta (24,5 cal/cm²) pode subestimar o risco. Correção: calcular VCB, VCBB e HCB e etiquetar o pior caso, ou justificar a configuração pela geometria real do 3D | ERRADO / A | arco.py:32; ativo_eletrico.py:508-509 |
| 4.2 | O Ii máximo vem da corrente de arco reduzida com **Ibf máximo e VCB**. Com Ibf mínimo (cmin) e HCB, a I_arc reduzida é 19,0 kA → **Ii ≤ 15,8 kA**, não 18,4 kA. A etiqueta e a lista de material levam 18,4 | ERRADO / M | ativo_eletrico.py:506, 510-511 |
| 4.3 | O cálculo usa o gabinete inteiro (largura da coluna 800, altura cortada em 1244,6 mm), o que está correto pelo §4.8 se o barramento estiver no volume livre do gabinete. Num compartimento menor (faixa lateral de 99 mm com anteparo IP2X), E sobe cerca de 20 % | DISCUTÍVEL / B | ativo_eletrico.py:502-504; arco.py:37 |
| 4.4 | Segunda iteração do tempo com a corrente reduzida: a plataforma mantém o mesmo T e exige Ii ≤ I_red/1,2 (tolerância ±20 %, IEC 60947-2 §8.3.3.1.2; de memória, confirmar). É válido enquanto as duas correntes caem no instantâneo | CORRETO | ativo_eletrico.py:510-524 |
| 4.5 | G = 25 mm confere com o vão real entre faces (35 − 10). D = 455 mm é a distância típica para CCM/painel BT da IEEE 1584-2018 | CORRETO | arco.py:32 |
| 4.6 | Lado de linha a 500 ms "adotado". Os -QF1/-QF2 são **novos e especificados por este projeto**, e a seletividade -QF1 × -Q01 não tem valor funcional (o mesmo circuito alimenta só aquele meio filtro). Dá para especificar o instantâneo do -QF1 ≤ (Ik1 mín. e I_arc reduzida mín.)/1,2 ≈ 15 kA, sem curto retardado (ou ≤ 0,1 s). O lado de linha cairia para 2,5-5,7 cal/cm², e o tempo do adiabático (2.5) ficaria coerente | DISCUTÍVEL / A (segurança e coerência) | ativo_eletrico.py:507; arco.py:53-54 |
| 4.7 | Citações erradas: "Distância de trabalho 455 mm (NR-10 Anexo IV)" e "1,2 cal/cm² … (glossário NR-10)". A NR-10 não define nenhum dos dois (de memória, confirmar no texto vigente). 455 mm vem da IEEE 1584-2018 (distâncias típicas) e 1,2 cal/cm² (5 J/cm²) é o limiar de queimadura de 2º grau usado na fronteira de arco (IEEE 1584 / NFPA 70E). "Acima de 40 cal/cm² proibido (NFPA 70E/NR-10)" também não está em nenhuma das duas como proibição explícita | SEM FONTE / M | arco.py:9, 23-25, 94 |
| 4.8 | A etiqueta não traz a **fronteira de arco** (3,0 m no lado de linha, 0,71 m no lado de carga) nem a data e a referência do estudo. A NFPA 70E §130.5(H) exige a fronteira na etiqueta (de memória, confirmar) | SEM FONTE / M | gerador da etiqueta (Etiquetas_*.pdf pág. 8) |
| 4.9 | Categoria de EPI atribuída pela energia (4/8/25/40). A NFPA 70E não admite misturar o método da energia incidente com a tabela de categorias: com a energia calculada, especifica-se o ATPV ≥ E | DISCUTÍVEL / B | arco.py:23-25 |

---

## 5. NBR IEC 61439-1 §10.11: o barramento da montadora pode ser declarado só por cálculo?

**Resposta à banca: não.** Os itens abaixo seguem a estrutura de 61439-1:2011/2020, citada de memória (confirmar texto e edição da NBR).

1. **§10.11.2 (isenções)** cobre: (a) Icw ou Icc ≤ 10 kA; (b) conjunto protegido por dispositivo limitador com corrente de corte ≤ 17 kA na Icc presumida máxima na entrada; (c) circuitos auxiliares com trafo ≤ 10 kVA (≥ 110 V) ou ≤ 1,6 kVA (< 110 V) e uk ≥ 4 %. **Nenhuma se aplica**: 44,3 kA, e a crista de corte de um MCCB de 800 A a 44 kA passa muito de 17 kA.
2. **§10.11.3 (comparação com projeto de referência, lista de verificação, tab. 13)** exige um **projeto de referência ensaiado**: barras com seção ≥, afastamento ≥, suportes do mesmo tipo, forma e material com vão igual ou menor, mesmo material, dispositivo de proteção equivalente (mesma marca e série, com limitação igual ou melhor), comprimento de condutores não protegidos ≤ etc. Hoje não existe referência ensaiada: a barra é desenhada pela Electric e fabricada pela montadora.
3. **§10.11.4 (comparação com referência usando cálculo)**: a IEC 60865-1 entra **para extrapolar a partir de um projeto de referência ensaiado**, não como verificação autônoma. Os demais itens da tab. 13 continuam valendo.
4. **§10.11.5 (ensaio)**: a única via sem referência.

**Consequências no projeto:**
- **5.1 (ERRADO / A)** — ativo_eletrico.py:401-412 marca "Barramento: Icw/Ipk" como **OK** com "suportabilidade condicionada ao disjuntor geral". O Projeto Executivo declara "Corrente de curto condicional Icc 44,3 kA". Para um conjunto IEC 61439, isso é uma **característica nominal declarada sem verificação de projeto**. O status deveria ser "verificação de projeto §10.11 pendente", com o caminho exigido da montadora: (i) usar um **sistema de barramento/suportes com ensaio de curto declarado** (Ipk/Icw do fabricante do sistema para 50 × 10 mm no vão e no afastamento usados) e preencher a tab. 13; ou (ii) ensaio. O cálculo IEC 60865-1 da plataforma fica como **memória de dimensionamento**.
- **5.2 (ERRADO / M)** — "NS800 H, T6 H **ou equivalente**" (painel_ativo.py:968): a Icc condicional só vale para o dispositivo da referência ensaiada (mesma marca/série, I²t e Ipk iguais ou menores). "Ou equivalente" precisa ser definido como "I²t e crista deixados passar ≤ os do dispositivo ensaiado, comprovados pelo catálogo".
- **5.3 (SEM FONTE / A)** — suportes isolantes: só valem com o Ipk de catálogo/ensaio do fabricante do suporte naquele vão e afastamento (ver 3.8).
- **5.4 (SEM FONTE / M)** — derivações M8 e ligação H1 geral → barra: entram na tab. 13 (ligações a dispositivos) e no apoio sobre o borne do MCCB (3.7).
- **5.5 (DISCUTÍVEL / M)** — responsabilidade: pela 61439-1, a verificação de projeto é do "fabricante original" e a de rotina é da montadora. O documento precisa dizer quem assume cada uma (Electric como projetista ou montadora com sistema certificado).

---

## 6. O que está bem (para registrar diante da banca)
IEC 60909 com c e KT corretos. Icm pela tab. 2. Fórmula da força e σ com β 0,73 e q 1,5. K do cobre nu 90 → 200 °C. Tempo de 50 ms aplicado ao arco do lado de carga com a condição Ii ≤ I_arc reduzida/1,2. Gap de arco igual à geometria real. Distinção entre lado de linha e lado de carga. Rastreabilidade das PREMISSAS (Rp0,2, palma do terminal, R/X).

---

## 7. Resumo para o coordenador (achados ERRADO/SEM FONTE de severidade A/M)

1. **[ERRADO/A] Adiabático a 50 ms sem a componente contínua.** `ativo_eletrico.py:448` (e 157, 163, 461). O ramal de 70 mm² precisa de 75-81 mm² (I²t 135 MA²s contra 100 admissíveis). Correção: usar Ik²·(m+n)·t (IEC 60909/60865, m = 0,37 para κ 1,64 em 50 ms) ou o I²t de catálogo (§434.5.2). Exigir no RFQ uma curva I²t do geral ≤ 100 MA²s a 44,3 kA.
2. **[ERRADO/A] O mesmo -QF1 com 50 ms (cabo/PE) e 500 ms (arco).** `ativo_eletrico.py:258, 507`. A 500 ms o PE de 95 mm² reprova (≥ 97 mm²). Correção: especificar o -QF1/-QF2 novos com Ii ≤ ~15 kA e sem curto retardado, e usar um só tempo nos dois cálculos.
3. **[ERRADO/A] Arco só em VCB.** `arco.py:32`, `ativo_eletrico.py:508`. No lado de linha VCBB dá 39 e HCB 57 cal/cm², contra 24,5 na etiqueta. Correção: calcular VCB, VCBB e HCB e etiquetar o pior caso.
4. **[ERRADO/A] Icc 44,3 kA declarada "OK" só por cálculo.** `ativo_eletrico.py:401-412`, `painel_ativo.py:979-985`. A NBR IEC 61439-1 §10.11 exige referência ensaiada (tab. 13) ou ensaio, e nenhuma isenção do §10.11.2 se aplica. Correção: status "verificação de projeto pendente" e exigir da montadora um sistema de barras/suportes com ensaio declarado. Trocar "ou equivalente" (`painel_ativo.py:968`) por "I²t/Ipk ≤ os do ensaiado".
5. **[SEM FONTE/A] Suportes (11,6 kN) sem catálogo, e borne do MCCB usado como apoio.** `ativo_eletrico.py:497`, `painel_ativo.py:996-1006`. Correção: Ipk de catálogo do suporte no vão/afastamento, e apoio logo acima da H1 com a força nos terminais verificada.
6. **[ERRADO/M] Ii ≤ 18,4 kA calculado com Ibf máximo e VCB.** `ativo_eletrico.py:510`. Com Ibf mínimo e HCB dá ≤ 15,8 kA.
7. **[ERRADO/M] Ramal verificado duas vezes (20 ms e 50 ms).** `ativo_eletrico.py:343`. Remover a verificação de 20 ms.
8. **[SEM FONTE/M]** Falta o cálculo de Ik mínimo (`ativo_eletrico.py:436`). Falta fc/VF (`:497-500`). O PE de 35 mm² do ramal não é verificado. Torque de 20 N·m num pino prensado sem dado do fabricante (`:64`). Citações NR-10 erradas para 455 mm e 1,2 cal/cm² (`arco.py:9`). Etiqueta sem fronteira de arco.
9. **[DISCUTÍVEL/M]** Usar κ do QGBT e am = a superestima σ em cerca de 70 % (pela norma, σ ≈ 130 MPa). Corrigido isso, o regime fica elástico, o que protege a folga de 10 mm contra 8 mm e o furo do pino. Especificar Cu-ETP R240.
