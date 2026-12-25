# Banca – Parecer 01: Harmônicos e dimensionamento do AHF (Fraport POA, trafo 05, CAG)

**Membro:** qualidade de energia / harmônicos / filtros ativos
**Objeto:** plataforma FSEN (`C:\PlataformaFILTROS\fsen`) e o projeto `fraport_F22\AHF-1200A-380V_20261225_1248`
**Data:** 25/12/2026. Auditoria somente leitura. Recálculo independente em
`C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\banca\scripts\h01_recalculo.py` (não importa a plataforma).

---

## 1. Resumo do veredito

O equipamento proposto (8 × 150 A SiC = 1200 A) é **tecnicamente defensável** para 4 × 400 kW de inversores 6 pulsos com impedância de entrada de cerca de 3 %. Ele atende à IEEE 519 com folga real, porque um AHF compensa tudo o que alcança: o ATP prevê TDD de cerca de 1,5 % com o filtro ligado. **A memória de cálculo, porém, não passaria na banca como está.** Há três motivos:

1. **O "7,9 % ≤ 8 %" não é um resultado: é a meta.** O algoritmo reduz o resíduo de propósito até o limite (ativo.py:344-347). O número é tautológico e não serve como prova de desempenho nem como evidência de margem.
2. **A classe Isc/IL = 20,2 está na fronteira e depende de duas premissas otimistas.** São elas: Z do trafo = 6 % sem placa, e rede de 13,8 kV como barramento infinito. Com Z ≥ 6,06 %, qualquer Scc finita na 13,8 kV ou só +50 kW de carga auxiliar, a classe cai para Isc/IL < 20. Aí os limites passam a ser **TDD 5 % e h<11 4 %**, e o "7,9 % OK" vira **REPROVADO** na própria tabela da plataforma.
3. **A margem declarada não existe no caso que governa.** O ATP (907 A) substitui o espectral (733 A) sem aplicar a margem 1,2 (atp_ativo.py:1397-1398). Com um módulo em falha, sobram 1029 A, ou seja 1,13 × 907 A, e não 1,2. "Margem 1,2" e "N+1" ao mesmo tempo **não se sustentam**: um dos dois tem de ser abandonado ou declarado como tal.

Nenhum desses pontos derruba a quantidade de módulos (8 continua a quantidade certa). Todos derrubam a **forma como o resultado é demonstrado**.

---

## 2. Recálculo independente (números da banca)

### 2.1 Reprodução do caso declarado
Premissas: 4 × 400 kW, cos φ1 0,97, 380 V, trafo 2000 kVA com Z 6 % e barra infinita, espectro `vfd6_com_reator` da plataforma.

| Grandeza | Plataforma | Banca | Situação |
|---|---|---|---|
| I1 = IL (fundamental) | 2506 A | 2506 A | confere |
| Ih total (h5…h25) | 931 A | 931 A | confere |
| TDD antes | 37,1 % | 37,1 % | confere (mas é barra firme; veja 2.4) |
| Isc (sem c) / Isc/IL | 50,6 kA / 20,2 | 50,6 kA / 20,2 | confere |
| Corrente para levar à meta 8 % | 733 A | 733 A | confere |
| × 1,2 | 879 A | 879 A | confere |
| TDD depois | 7,9 % | 7,91 % | **por construção** (h5 limitado a 7 % de IL) |
| THDv antes → depois | 12,1 → 2,6 % | 12,1 → 2,6 % | confere (X ∝ h, sem fundo, barra infinita) |

A aritmética da plataforma está correta. O problema está nas premissas e na interpretação.

### 2.2 Sensibilidade da classe IEEE 519 (Isc/IL)

| Caso | Isc/IL | Limite TDD | Corrente à meta | × 1,2 |
|---|---|---|---|---|
| Base: Z 6 %, rede infinita | 20,2 | 8 % | 733 A | 879 A |
| Z 6,06 % (valor crítico) | 20,0 | 8 → 5 % | – | – |
| Z 6,3 % / 6,6 % (tolerância ±10 %, IEC 60076-1, de memória, confirmar) | 19,2 / 18,4 | **5 %** | 816 A | 979 A |
| Z 6 % + Scc 13,8 kV 500 MVA | 18,9 | **5 %** | 816 A | 979 A |
| Z 6 % + Scc 13,8 kV 250 MVA | 17,8 | **5 %** | 816 A | 979 A |
| Z 6 % + Scc 13,8 kV 100 MVA | 15,2 | **5 %** | 816 A | 979 A |
| +50 kW de carga auxiliar (alimentador DJ52-106 "C.A.G.") | 19,6 | **5 %** | 841 A | 1009 A |
| +200 kW de carga auxiliar | 18,0 | **5 %** | 917 A | 1101 A |

Conclusão: em quase todo cenário realista a classe é **< 20 (TDD 5 %)**. O equipamento continua atendendo (veja 2.3), mas a memória cita a classe errada e o critério "OK" está ancorado num número frágil.

### 2.3 Compensação total (o que o AHF faz de fato)
Com a taxa de compensação de fábrica em 100 %, o AHF não "para no limite": compensa todas as ordens até a 50ª.

| Base | Corrente | Módulos (150 × 0,98 A), sem margem | Com margem 1,2 | Carga com 8 módulos | Carga com 7 (1 em falha) |
|---|---|---|---|---|---|
| Espectral total (Ih) | 931 A | 7 | 8 (+1 = 9) | 79 % | 90 % |
| ATP caso R | 907 A | 7 | 8 (+1 = 9) | 77 % | 88 % |

Os 8 módulos dão "7 + 1 sem margem" **ou** "8 com margem e sem reserva". A plataforma declara as duas coisas ao mesmo tempo.

### 2.4 Espectro da plataforma × ATP (sem AHF)

| h | Plataforma (barra firme) | ATP caso R (trafo 6 %) | Limite IEEE (classe 20–50) |
|---|---|---|---|
| 5 | 33 % | 25,6 % | 7 % |
| 7 | 13 % | 8,4 % | 7 % |
| 11 | 8 % | 5,9 % | 3,5 % |
| 13 | 5 % | 3,9 % | 3,5 % |
| 17 / 19 | 4 / 3 % | 2,1 / 1,9 % | 2,5 % |
| 23 / 25 | 2 / 2 % | 0,9 / 0,9 % | 1,0 % |
| 29 / 31 | – | 0,63 / 0,61 % | 1,0 % |
| 35 / 37 | – | 0,48 / 0,50 % | **0,5 %** |

- O espectro de barra firme superestima o "antes" (37 % contra cerca de 28 %). Para dimensionar o AHF, porém, ele é fisicamente adequado: com o filtro ligado a barra fica limpa e os inversores puxam mais harmônicas (no ATP, o THDi dos inversores sobe de 28 % para 36 % e h5 vai a 764 A). O espectral total (931 A) e o ATP (907 A) ficam dentro de 3 %. **Esse é um bom argumento a favor da plataforma, mas ele não está escrito na memória espectral.**
- A plataforma corta o espectro na h25. As ordens 35/37 ficam no limite de 0,5 % sem filtro. O impacto é baixo, porque o AHF compensa até a 50ª e o ATP cobre isso.

### 2.5 Fator de crista da corrente de compensação
Com os sinais de ponte 6 pulsos (−5, −7, +11, +13, …):

- compensação total: 931 A RMS, pico ≈ 1840 A, **FC ≈ 2,0**;
- por módulo (8 módulos): pico ≈ 230 A, contra √2·150 = 212 A de uma senoide nominal.

O catálogo não informa a capacidade de pico (A pico ou fator de crista) nem o di/dt do módulo SiC. Hoje não há verificação.

---

## 3. Tabela de achados

Legenda: C = CORRETO, E = ERRADO, SF = SEM FONTE, D = DISCUTÍVEL. Severidade: A = alta, M = média, B = baixa.

| # | Ponto | Arquivo:linha | Class. | Sev. | Recálculo / evidência | Fonte | Correção proposta |
|---|---|---|---|---|---|---|---|
| H1 | TDD "depois" 7,9 % apresentado como conformidade | ativo.py:344-347, 363, 486-490 | D (enganoso) | **A** | O resíduo é escalado até `alvo_thd`: o número é a meta, não uma previsão. O ATP com 8 módulos dá cerca de 1,5 % | IEEE 519-2022 §5 (avaliação pelo desempenho medido; de memória, confirmar) | Separar duas coisas: (a) "corrente mínima para a meta" e (b) "desempenho previsto com a capacidade instalada e a taxa de compensação ajustada". Declarar no memorial o desempenho previsto (ATP ou espectral com compensação total × atenuação do fabricante) e a folga em pontos percentuais |
| H2 | Isc/IL calculado com rede de 13,8 kV infinita e Z do trafo premissa | ativo.py:282 (`scc_rede_mva=0` → Xr = 0); pedido `scc_rede_mva: 0`, `trafo_z_pct` premissa | E / SF | **A** | 20,2 com Z crítico 6,063 %. Com qualquer Scc finita ou Z ≥ 6,06 %, a classe vira < 20 (TDD 5 %, h<11 4 %) | IEEE 519-2022 Tab. 2 (Isc = curto máximo no PCC); IEC 60076-1 tolerância de Z (de memória, confirmar) | (1) Obter a placa do trafo 05 e a Scc na 13,8 kV (já há Icc 69 kV de 7571 A no relatório Dicel, mais o trafo 69/13,8 kV). (2) Até lá, adotar a classe mais severa quando Isc/IL estiver a menos de ±10 % de uma fronteira, ou rodar as duas e reportar a pior. (3) A memória diz que barra infinita é "a maior Isc/IL"; isso é verdade e é exatamente por isso que ela é **otimista** para a IEEE 519 |
| H3 | IL só com os chillers; alimentador DJ52-106 "C.A.G." (1000 A) e auxiliares fora | pedido `cargas` (só 4 × 400 kW); ativo.py:336 | SF | M | +50 kW já põe Isc/IL em 19,6 (5 %) | IEEE 519-2022 def. de IL: demanda máxima no PCC, média de 12 meses (de memória, confirmar) | Incluir as cargas do DJ52-106 (lineares ou com inversor) em IL e no espectro, ou declarar que são zero e com que fonte |
| H4 | Margem 1,2 descartada quando o ATP governa; N+1 consumido pela margem | atp_ativo.py:1397-1398 (`I_ef × 0,98`, sem `ped.margem`); doc_ativo.py:1334-1338 (sobrescreve `n_necessario`) | E | **A** | 907 × 1,2 = 1089 A > 1029 A (7 módulos). N+1 real: 1,13 × a corrente de projeto | Consistência interna (a mesma margem no espectral e no ATP) | Aplicar `ped.margem` também em `sugestao()`: `n_lig = ceil(I_nec × margem / I_ef)`. Para Fraport isso dá 8 necessários e 0 de reserva, ou 9 com N+1. O engenheiro escolhe e o memorial declara: "8 = 7 + 1 sem margem de crescimento" ou "8 com margem 1,2 e sem redundância" |
| H5 | "Grau de carga 61 %" calculado com a corrente até a meta | ativo_operacao.py:131, 250-260 | E | M | Corrente real de operação com compensação de 100 %: 903 A (ATP) = 75 %; com 1 módulo em falha, 88 % | ATP caso R (`I AHF saída`) | Usar max(I_req, Ih total, ATP I_nec). A térmica e a vida dependem disso |
| H6 | O "espectro típico" é a premissa que substitui a medição, sem rastreabilidade | ativo.py:24-30 (`vfd6_com_reator`) | SF | M | Os valores (THDi 37 %) caem na faixa de literatura para barra firme com 3 % (35–45 %), e o ATP calibrado confere (41 %). Mas o comentário cita "ABB TG6, Schneider CT152, IEEE 519 anexo" sem tabela nem página; a IEEE 519-2014/2022 não traz esse espectro (de memória, confirmar) | Guias de fabricantes (não verificados nesta auditoria) | Citar a tabela e página exatas, ou declarar "PREMISSA calibrada pelo ATP (seção 3.1 do estudo)". Separar "reator CA 3 %" de "indutor CC 3 %": o rótulo mistura os dois e a premissa de campo é indutor CC |
| H7 | Soma "IEC 61000-3-6" com α = 1,4/2: grupos com `qtd` somam linearmente, linhas separadas somam com α | ativo.py:251-259 | D | M | Neste caso (1 linha, qtd 4) o resultado é a soma aritmética, que está correta e é conservadora para inversores idênticos. Se o usuário digitasse 4 linhas de 1 chiller, h5 cairia 33 % (4^0,714 = 2,69 em vez de 4) | IEC TR 61000-3-6:2008 §8 / Tab. 4 (α: 1 / 1,4 / 2; de memória, confirmar). O expoente é para agregar fontes com fases independentes; inversores iguais na mesma barra têm fases quase coerentes | Usar α = 1 para cargas do mesmo tipo de conversor na mesma barra e α da IEC só entre tipos diferentes. Corrigir o texto do memorial: "soma aritmética (cargas idênticas)" |
| H8 | Pares limitadas a 25 % das ímpares, citando a IEEE 519-2022 | ativo.py:346, 492 | E (citação) | B | A edição 2022 elevou o limite para 50 % (h ≤ 6) e 100 % (h > 6) | IEEE 519-2022 Tab. 2, notas (fontes secundárias abaixo; confirmar no texto da norma) | Implementar a regra de 2022 ou citar "IEEE 519-2014". É conservador, e as pares são cerca de 0 aqui |
| H9 | Docstring e memorial citam a IEEE 519-2014 e a 2022 alternadamente | ativo.py:10, 45 contra 490, 495 | E (editorial) | B | – | – | Unificar em 2022 |
| H10 | Tabela 2 da IEEE 519 (valores e faixas de ordem) | ativo.py:46-48, 316-324 | C | – | Os valores conferem com a Tab. 2 (120 V–69 kV); faixas 3–11, 11–17, 17–23, 23–35, 35–50 corretas | IEEE 519-2014/2022 Tab. 2 | – |
| H11 | IL = corrente fundamental (P, Q) e não RMS total | ativo.py:271, 336 | C | – | 2506 A | IEEE 519 (IL fundamental) | – |
| H12 | Corrente de compensação = √(ΣIh² + Iq² + Id²) | ativo.py:351, 360 | C | – | – | Ortogonalidade entre frequências e sequências | – (o ATP já soma a corrente do capacitor do LCL, cerca de 20 A) |
| H13 | THDv: limite individual de 5 % (≤ 1 kV) não verificado; fundo da rede não somado | ativo.py:327-330, 496-499 | E (omissão) / SF | B/M | Antes do AHF: V5 = 8,2 % (espectral) e 6,2 % (ATP), ambos acima de 5 %. Depois: 1,7 %. O fundo da 13,8 kV foi suposto 0, e a medição descartada sugere V5 de cerca de 5 % | IEEE 519-2022 Tab. 1; PRODIST M8 (DTT95 10 %, mais DTTi, DTTp e DTT3; de memória, confirmar); IEC 61000-2-4 classe 2 (h5 6 %, THD 8 %) | Verificar também o individual. Declarar o fundo como premissa. Com TC no lado da rede, o AHF também paga em corrente a parcela que o fundo impõe aos inversores (barra limpa → h5 maior). Incluir esse caso no ATP |
| H14 | Espectro cortado em h25 na conferência espectral | ativo.py:28-30, 492-495 | SF | B | h35/h37 com cerca de 0,5 % de IL = limite de 0,5 %. As ordens 29–49 somam cerca de 35 A RMS | IEEE 519-2022: avaliação até h50 | Estender o espectro típico até h49 (o ATP já faz) |
| H15 | Harmônicas não características (h3 por desequilíbrio de tensão, inter-harmônicas) ignoradas | ativo.py:245-260 (o `harm_a` com h3 = 50 A é descartado no modo estimativa) | SF | B | Com desequilíbrio de tensão de 1–2 %, a h3 de um 6 pulsos chega a alguns % de I1 (literatura, valor não verificado aqui) | – | Declarar a premissa, ou incluir 2–3 % de h3 no espectro de projeto |
| H16 | Capacidade de pico e di/dt do módulo não verificadas | dados/ativos/COEPOWER.yaml (sem campo de pico ou FC); ativo.py:394-438 | SF | M | FC ≈ 2,0; pico ≈ 230 A por módulo contra 212 A de uma senoide nominal | Datasheet do fabricante (ausente) | Pedir à CoePower a corrente de pico e o fator de crista admissível do E-AHF/150, e acrescentar uma conferência "pico da corrente de compensação ≤ capacidade de pico × n" |
| H17 | Tempo de resposta: o TR pede < 5 ms; o catálogo dá "< 10 ms" (full response) | COEPOWER.yaml:35; ativo_operacao.py:331-335 (só verifica com `carga_rapida`) | SF / não conforme | M | 10 ms > 5 ms | TR FRAPORT (`requisitos_cliente`: "Tempo de resposta < 5 ms") | Conferir sempre contra o requisito do cliente e gerar ATENÇÃO. Pedir à CoePower o tempo de resposta do SiC (a brochura cita 50 µs de resposta instantânea) com a definição usada |
| H18 | TC 4000/5 classe 0,5 no lado da rede (malha fechada) | ativo.py:515-522; painel_ativo._tc | D | B | Resíduo depois da compensação: cerca de 23 A de h5 = 0,6 % do primário, abaixo da faixa de exatidão garantida da classe 0,5 (5–120 % In; IEC 61869-2, de memória, confirmar). Isso afeta o resíduo final, não a capacidade | IEC 61869-2 | Registrar que a exatidão no resíduo é limitada pelo TC. O medidor classe A do TR (com TC próprio) é que faz a prova |
| H19 | Derating térmico: catálogo "sem regra" × conclusões do ATP "−3 %/°C publicada" | COEPOWER.yaml:16 contra conclusões do estudo HF | D (inconsistente) | M | Ar de entrada até 44 °C (103 h/ano). Pela regra do próprio estudo, o N+1 só cobre 100 % até 43,9 °C | – (área térmica; registro cruzado) | Uma fonte só para o derating. Se for −3 %/°C, aplicar em `AC.derating` (hoje dá 1,0 porque `amb_c = 40`, mas a entrada real chega a 42,7–44 °C) |
| H20 | IEC 60909 para a suportabilidade (KT, c_max) | ativo.py:290-313 | C | – | 55,2 kA; KT = 0,95·c/(1 + 0,6·xT) | IEC 60909-0:2016 §6.3.3 (de memória, confirmar) | – (lembrar que barra infinita é o lado da segurança para o curto e o lado otimista para a IEEE 519) |
| H21 | PCC: IEEE 519 aplicada na barra de 380 V (interna) | ativo.py:333-338 | D | B | A interface com a concessionária é em 69 kV. Na BT, a aplicação é por exigência do TR | IEEE 519-2022 §4 (PCC; de memória, confirmar) | Declarar no memorial: "ponto de avaliação = QGBT por exigência do TR (equivalente a PCC interno)" |
| H22 | "TDD antes" 37,1 % (espectral) × 28,1 % (ATP) no mesmo documento | ativo.py:363; conclusões do ATP | D | M | Diferença de 9 pontos. A banca perguntaria qual vale | – | Explicar: barra firme (para dimensionar) × com a impedância do trafo (previsão sem filtro). Mostrar o valor do ATP como o "antes" esperado |

---

## 4. O que um examinador com 30 anos de experiência perguntaria

1. **"Qual é o Isc na 13,8 kV e qual é a Z de placa do trafo?"** Sem esses dados, a classe IEEE 519 é um palpite na fronteira. É a primeira pergunta e derruba o "8 %".
2. **"O 7,9 % saiu de onde?"** Ao descobrir que é a meta e não uma previsão, ele pede o desempenho previsto (cerca de 1,5 % no ATP) e a margem até o limite verdadeiro (5 % ou 8 %).
3. **"Margem 1,2 sobre o quê? E o N+1?"** Com 907 A no ATP, os 8 módulos dão 7 + 1 sem margem ou 8 com margem e sem reserva. Ele exige que se escolha um e se escreva qual.
4. **"Por que somou pela IEC 61000-3-6?"** A resposta certa é: "não somei; são idênticos, soma aritmética". O código faz isso por acaso, porque `qtd` multiplica antes. O memorial diz o contrário.
5. **"O espectro de 33 % de h5 vem de onde?"** Ele aceita "barra firme, calibrado no ATP contra a literatura (35–45 % com 3 %)", desde que a tabela e a página da fonte estejam citadas.
6. **"O tempo de resposta atende o TR (< 5 ms)?"** Hoje não há evidência: o catálogo diz < 10 ms.
7. **"E o pico?"** Corrente de 6 pulsos com FC ≈ 2. Ele quer a capacidade de pico do módulo no papel.
8. **"E o fundo da 13,8 kV?"** Com o TC no lado da rede, a distorção de fundo vira corrente no AHF. Não foi considerada.

**Onde a plataforma é otimista:** classe Isc/IL (rede infinita, Z premissa, IL só dos chillers), margem do caso ATP, grau de carga de 61 %, tempo de resposta não conferido, fundo da rede.
**Onde a plataforma é conservadora:** espectro de barra firme (h5 33 % contra 26 % no ATP), soma aritmética, pares a 25 %, h23/h25 a 2 % contra 0,9 % no ATP.
O saldo, para a quantidade de módulos, é neutro a favorável. Para a demonstração, é desfavorável.

---

## 5. Conclusão: o que a banca aprovaria e o que reprovaria

**Aprovaria (com ressalvas):**
- A quantidade de 8 × 150 A para a carga de projeto, desde que a premissa "impedância de entrada ≥ 3 % nos VACON" seja confirmada antes da compra (sem ela o AHF satura, como o próprio estudo reconhece);
- a aritmética espectral, a tabela IEEE 519, a definição de IL fundamental, a soma RMS das parcelas e a IEC 60909;
- a física do ATP: barra limpa → inversores puxam mais, 907 A coerente com os 931 A espectrais.

**Reprovaria até corrigir:**
- **H1** "7,9 % ≤ 8 %" como prova de conformidade (é a meta, não um resultado);
- **H2/H3** classe Isc/IL = 20,2 com rede infinita, Z sem placa e IL sem os auxiliares. A classe provável é < 20 (TDD 5 %);
- **H4** margem 1,2 e N+1 declarados juntos quando o ATP governa (907 A × 1,2 > 7 módulos).

**Exigiria como complemento:** H5 (grau de carga real de 75–88 %), H6 (fonte do espectro), H7 (texto da soma), H16 (pico), H17 (tempo de resposta contra o TR), H13 (fundo e limite individual de V) e H22 (explicar 37 % contra 28 %).

**Como reprovação condicional se torna aprovação:** com a placa do trafo e a Scc na 13,8 kV, refazer a classe. Com H1 e H4 corrigidos, o mesmo equipamento passa a ter uma demonstração honesta: TDD previsto de cerca de 1,5 % contra um limite de 5 % (ou 8 %), com uma margem declarada que é verdadeira.

---

### Fontes consultadas (web, sem download)
- Resumo das mudanças da IEEE 519-2022 (pares: 50 % até h6, 100 % acima; limites de V e TDD inalterados): [powerquality.blog – IEEE 519-2022 update](https://powerquality.blog/2022/10/27/ieee-standard-519-2022-update-and-changes-from-prior-version-2014/), [mb-drive-services – What has changed in IEEE 519](https://mb-drive-services.com/what-has-changed-in-ieee-519-between-2014-and-2022-editions/), [IEEE SA – 519](https://standards.ieee.org/519/). Confirmar no texto oficial.
- As demais cláusulas marcadas "(de memória, confirmar)" não foram verificadas no texto das normas nesta auditoria.
