# Parecer da banca: estudo ATP de alta frequência do AHF (FSEN v1.53.3), caso Fraport

Membro da banca: simulação de transitórios (ATP/EMTP) e controle de conversores (filtro ativo shunt, LCL, SiC).
Data: 25/12/2026. Escopo: `fsen/atp_ativo.py`, `fsen/atp.py` (funções auxiliares), `fsen/atpdraw.py`, uso em `doc_ativo.py`, saída
`fraport_F22/AHF-1200A-380V_20261225_1248` (PDF do estudo, decks R_*/RI_*, RESUMO.md).
Método: li o código e os decks, rodei de novo o deck R_2 no ATP local (tpbig) com tmax = 0,4 s e fiz três conferências
independentes em Python: ondulação PWM analítica, estabilidade com atraso digital e espectro com janela síncrona.
Scripts e resultados estão em `scratchpad/banca/atp/`. Nada foi alterado na plataforma.

Legenda: **CORRETO**, **ERRADO**, **SEM FONTE**, **DISCUTÍVEL**. Severidade: A (alta), M (média), B (baixa).
"(de memória, confirmar)" marca as referências que não conferi nesta sessão.

---

## 1. O que o modelo realmente é

| Bloco | Como está modelado | Avaliação |
|---|---|---|
| Rede | Fonte ideal (barramento infinito) atrás do trafo: R+L série (X/R = 6), R paralela = 40·X, C à terra de 10 nF e C série de 1 nF. Sem saturação nem magnetização. O campo `scc_rede_mva` **não é lido** pelo atp_ativo. | Serve para harmônicas, mas veja os achados A3 e M1 |
| Carga | Física: ponte de diodos de 6 pulsos (com snubber), indutor CC 3 % (equivalente 2·Lac), C CC calibrado em 40 µF/kW, inversor IGBT SVPWM de 3,6 kHz com chaves reais, motor R-L, capacitâncias de modo comum, Cx/Cy do EMC. Os 4 drives viram **um equivalente agregado** (portadoras em fase, f_mot = 60 Hz). | É o ponto forte do estudo. Agregação e f_mot = 60 Hz no item M5 |
| AHF | 8 módulos agregados num conversor equivalente: fonte TACS tipo 60 (Vcc ideal de 750 V, sem tempo morto, sem queda nas chaves, sem balanço do ponto neutro), PD-PWM de 3 níveis com injeção de sequência zero, LCL agregado (L1/n, C·n, Rd/n, L2/n) | Ver abaixo |
| Controle do AHF | A referência **não é calculada a partir do TC dentro da simulação**. Ela é uma soma de senoides com amplitude e fase tiradas por FFT de uma rodada anterior em regime (rodada "b" com barra senoidal, depois 1 refinamento com relaxação 0,6). Lei de controle: v* = v_barra + L1·di*/dt + Kp·(i* − i_L1), com Kp = 0,5 Ω agregado. Só a **referência** passa por ZOH a 80 kHz, e já vem adiantada de ½ amostra menos td_res = 2,7 µs. As realimentações de i_L1 e de v_barra **não têm atraso** (só o passo do TACS, 0,2 µs) | Ponto central da auditoria (A1) |
| Integração | dt = 0,2 µs (125 passos por período de 40 kHz), tmax = 0,15 s, AHF em rampa de 0,05 a 0,07 s, análise nos 2 últimos ciclos com janela retangular | Regime confirmado (seção 3.1) |
| Métricas | THD/TDD por raia exata da FFT (resolução de 30 Hz) até a 50ª; bandas 2–9 e 9–150 kHz por Parseval; 2–9 kHz por grupos de 200 Hz (IEC 61000-4-7 anexo B) contra uma curva 1,4 → 0,65 % atribuída à IEC 61000-2-2 AMD1 | M3, M4, B2 |
| Varredura de Z | Rede linear, diodos bloqueados, **conversor do AHF em curto**. Comparada com o cálculo analítico (`impedancias`), que usa as mesmas premissas | A2 |
| ATPDraw | `atpdraw.py` só desenha o filtro **senoidal**. O caso AHF não tem desenho ATPDraw | B (só registro) |

**Resposta curta à pergunta central:** o estudo representa bem a carga (retificador físico) e a física passiva da alta frequência.
O comportamento do filtro ativo é **idealizado**: um AHF que conhece a corrente harmônica da carga em regime, com controle sem
atraso, cuja eficiência na 50ª é imposta por premissa (η = 95 %). O resultado "THDi 28,1 → 1,5 %" mede essa premissa; ele não é uma
previsão do equipamento.

---

## 2. Achados

### 2.1 Severidade alta

**A1. O desempenho de compensação vem da premissa e não da dinâmica. Classificação: ERRADO como "resultado" (correto só como cenário ideal). Severidade A.**
- `atp_ativo.py:92` (eta_comp = 0,95), `:262-275` (ZOH só na referência, adiantamento `adv = 0.5/fsa − td_res`), `:294`
  (VR com BUS e IM instantâneos), `:517-538` e `:858-905` (referência por FFT de uma rodada anterior: o filtro age como "oráculo").
- td_res = 2·asin(0,025)/(50·377) = 2,65 µs. O erro residual fica em 0,5 % na 5ª e 5 % na 50ª **por construção**. As realimentações não
  têm o atraso de 1,5 Ts, nem o atraso de cálculo, nem o atraso do TC e do filtro anti-aliasing, nem a latência da CAN entre mestre e
  escravos, nem tempo morto. Também não há algoritmo de detecção (p-q de Akagi, SRF ou FFT seletiva com janela deslizante).
- O próprio PDF mostra a incoerência, na tabela 3.1: "THDi da rede com AHF, literatura 4–7 %; modelo 1 %". O relatório põe isso
  como validação e conclui OK. Para a banca, um modelo 4 a 7 vezes mais otimista que a referência que ele mesmo cita está
  **não validado nesse ponto**.
- A reprodução do caso Energies 18(3):556 (2025) dá o sentido contrário: modelo 8,0 % contra 5,6 % medidos. Só que lá o filtro é L,
  com 15 kHz e 5 iterações, e no caso Fraport é LCL, com 40 kHz e 1 iteração. O artigo existe (Gaiceanu et al.,
  doi:10.3390/en18030556), mas não valida LCL, SiC nem 40 kHz.
- **Consequência:** o "TDD 1,5 % (P95 e máximo no ano)" da seção 3.5 e do RESUMO herda a idealização.
- **Correção:**
  - (a) Rotular o caso como "AHF ideal (limite superior de desempenho)".
  - (b) Para o atendimento, adotar o THDi residual **garantido pelo fabricante** à carga nominal (por exemplo ≤ 3–5 %), ou o da
    literatura (4–7 %), como **caso de projeto**. Também dá para modelar o residual por ordem (η_h por faixa de ordem) a partir de um
    ensaio do fabricante.
  - (c) Pôr atraso real nas realimentações: amostrar e reter i_L1 e v_barra a fsa e atrasar a saída 1 amostra. Implementar a
    detecção (SRF por ordem ou p-q com FPB) a partir do TC dentro do TACS/MODELS. Assim a corrente da rede passa a ser a saída de uma
    malha fechada, e não de uma referência pré-calculada.

**A2. O "ROBUSTO" das conclusões de alta frequência não se sustenta. Classificação: ERRADO. Severidade A.**
- `atp_ativo.py:83-86` (L1 250 µH, C 10 µF, Rd 0,7 Ω, L2 50 µH, "premissas típicas de AHF 150 A", sem fonte), `:796-799`
  (sensibilidade de só ±30 % no LCL), `:817-823` (o critério só procura ressonância a ±20 % de fs e 2fs), `:402` e `:730`
  (conversor = curto em AF).
- **(i) Premissa de L1 provavelmente irreal para SiC a 40 kHz.** Numa base de 98,7 kVA por módulo, 250 µH dá 6,4 % pu. A ondulação
  pico a pico máxima por módulo é ≈ Vcc/(16·L1·fs) = 4,7 A, cerca de 2 % do pico nominal. Conferi analiticamente: 5,4 A eficaz
  agregado, idêntico ao ATP. Projetos de LCL (Liserre/Blaabjerg/Hansen, IEEE TIA 2005) escolhem L1 para ondulação de 10–25 %. A razão
  de chavear em 40 kHz com SiC é justamente reduzir L1. Um L1 real pode ser **5 a 10 vezes menor**. Isso multiplica a ondulação
  na mesma proporção e desloca a ressonância.
- **(ii) A faixa de sensibilidade não cobre a incerteza.** ±30 % é tolerância de componente, não desconhecimento de projeto.
- **(iii) O conversor em curto ignora a admitância de saída ativa** (laço de corrente, feedforward de tensão com atraso). Pela
  análise por impedância (Harnefors 2007; Sun 2011, de memória, confirmar), é essa admitância que decide estabilidade e ressonância
  com a rede. A conferência "ATP × analítico, desvio 1 %" é **verificação de código**: os dois lados usam as mesmas premissas. Não é
  validação. O texto do PDF reconhece isso no parágrafo "Limite desta conferência", mas a frase "a conclusão de alta frequência não
  depende dos valores desconhecidos" contradiz esse limite.
- **Correção:**
  - Faixa de L1 de 0,1× a 1×, com C e L2 coerentes com o critério de Liserre, 10·f1 < f_res < 0,5·fs.
  - Rotular "PREMISSA SEM FONTE" e pedir os valores no RFQ (já está em B).
  - Trocar "ROBUSTO" por "robusto dentro da faixa variada".
  - Incluir a admitância do conversor na varredura (modelo linear com Kp, atraso e feedforward) ou fazer varredura no domínio do
    tempo com o AHF chaveando e uma injeção pequena.

**A3. A razão Isc/IL = 20,2 fica na fronteira da tabela 2 da IEEE 519 e depende do barramento infinito. Classificação: ERRADO (omissão de dado disponível). Severidade A.**
- `atp_ativo.py:41-120` não tem impedância da rede. O campo `scc_rede_mva` existe em `ativo.py:76/282` mas o atp_ativo não o lê.
  No pedido Fraport ele vale 0.
- Com uma Scc típica de 13,8 kV, por exemplo 150 MVA (PREMISSA para ilustrar: pedir à concessionária), Zs ≈ 0,96 mΩ somado aos
  4,33 mΩ do trafo dá Isc ≈ 41,5 kA. Isc/IL ≈ 16,6 cai na faixa < 20, com TDD de 5 % e 4 % (h < 11), 2 % (11–17), 1,5 % (17–23),
  0,6 % (23–35) e 0,3 % (≥ 35).
- O resultado ideal do ATP continua passando. O **dimensionamento espectral do RESUMO (TDD 7,9 % ≤ 8 %) reprova**, e a THDv sem
  filtro sobe.
- Há outro ponto: a IEEE 519 se aplica no PCC. Se o PCC for o 13,8 kV da concessionária, a barra de BT é avaliação interna. Isso
  precisa estar declarado.
- **Correção:**
  - Ler `scc_rede_mva` no atp_ativo (fonte com R+L equivalente atrás do trafo).
  - Rodar com Scc mínima e máxima.
  - Mostrar o limite IEEE 519 nas duas faixas de Isc/IL enquanto a Scc real não chegar.
  - Declarar onde fica o PCC.

**A4. Faltam no relatório os casos que mais pesam na decisão: inversor sem reator (P0), fundo da rede (Rh) e rede mais firme (Rz). Classificação: SEM FONTE. Severidade A.**
- `pedido_ativo.json`: `atp_casos_extra = []`. `drv_entrada = indutor_cc 3 %` é **PREMISSA do engenheiro**, e o reator CA não foi
  visto em campo.
- A decisão de 8 módulos é condicionada a reator ≥ 3 % no drive, e a memória do projeto registra que sem reator o AHF satura. Mesmo
  assim, o estudo entregue não tem o caso P0 que quantifica esse risco.
- A rede é tratada como senoidal (`v_fundo = {}`). A THDv final de 0,94 % não é previsão realista: o AHF compensa a corrente da
  carga, não o fundo de tensão da rede.
- **Correção:** rodar P0, Rh e Rz por padrão sempre que a entrada do drive for PREMISSA, e mostrar a corrente necessária e a
  limitação (fator_limite) em cada caso.

### 2.2 Severidade média

**M1. X/R do trafo diferente entre os estudos. Classificação: DISCUTÍVEL. Severidade M.**
`atp_ativo.py:47` usa X/R = 6. O curto no RESUMO usa R/X = 0,15 (X/R = 6,7). As duas são premissas sem placa. Unificar na fonte
(memória: "corrigir na fonte").

**M2. Duas correntes necessárias diferentes sem conciliação. Classificação: DISCUTÍVEL. Severidade M.**
- O RESUMO usa o espectral, 733 A × 1,2 = 879 A. O ATP dá 907 A, porque a THDi dos inversores sobe de 28 para 36 % quando a barra
  fica senoidal.
- O fenômeno é **CORRETO** e é um mérito do modelo: carga tipo fonte de tensão com filtro shunt, Peng, IEEE IA Magazine 1998 (de
  memória, confirmar).
- Só que a necessidade do ATP já passa da necessidade com margem do método espectral. `sugestao()` (`:1384-1403`) usa o I_nec do ATP
  **sem margem**, só com N+1.
- **Correção:** declarar o ATP como base do dimensionamento e aplicar a margem sobre 907 A. Resultado: 1088 A ≤ 1176 A, ainda
  atende com 8, mas N+1 com margem não fecha: 7 × 147 = 1029 A < 1088 A.

**M3. Curva de 2–9 kHz e norma aplicada. Classificação: SEM FONTE (valores) e DISCUTÍVEL (norma). Severidade M.**
- `atp_ativo.py:672` interpola 1,4 % → 0,65 % em escala log. Não consegui confirmar os valores da tabela da AMD1:2017. A busca
  confirmou só que a emenda criou níveis acima da 40ª harmônica até 9 kHz.
- A IEC 61000-2-2 vale para rede **pública** de BT. Uma subestação privada de aeroporto pede a IEC 61000-2-4, classe 2.
- Níveis de compatibilidade também não são limites de emissão. O mesmo vale para a tabela por ordem: usa os 6 % da IEC para a 5ª,
  enquanto a IEEE 519-2022 tabela 1 dá 5 % individual em ≤ 1 kV.
- **Correção:** citar tabela e cláusula exatas depois de conferir o texto, e usar 61000-2-4 classe 2 como referência de ambiente.

**M4. Ondulação "em fs" com janela não síncrona e banda incompleta. Classificação: ERRADO (metodologia). Severidade M.**
- `atp_ativo.py:479-498` e `:643`.
- 2 ciclos = 33,3 ms dão resolução de 30 Hz. Nem 40 kHz nem 3,6 kHz são múltiplos de 30 Hz, então há vazamento espectral. Conferido
  com janela síncrona de 50 ms: a raia da ondulação é 2,02 A pico, contra 1,64 A no relatório (−19 %).
- No PD-PWM de 3 níveis a portadora é de modo comum e some na tensão de linha. A energia diferencial fica nas bandas laterais
  fs ± 2f1 e **2fs ± f1**. Medido no ATP: 3,2 A eficaz em fs ± 2 kHz e 3,4 A em 2fs ± 2 kHz. A métrica olha só 0,5–1,5 fs e perde
  metade.
- **Correção:**
  - Janela = múltiplo de 1/mdc(f1, fs, fsw_inv). Para 60 Hz, 40 kHz e 3,6 kHz, mdc = 20 Hz e a janela é 50 ms (3 ciclos).
  - Reportar eficaz por banda (fs, 2fs, 3fs) e não pico de raia.
  - THD/TDD com 10/12 ciclos (IEC 61000-4-7) quando houver componentes não síncronos.

**M5. Agregação e frequência do motor igual à da rede. Classificação: DISCUTÍVEL. Severidade M.**
- `atp_ativo.py:63` (f_mot = 60) e o equivalente de 4 drives.
- Com f_mot = f1, as inter-harmônicas do lado CC (|6k·f1 ± 6m·f_mot|) caem em cima das harmônicas e o sinal fica periódico em
  2 ciclos. Na operação real os compressores rodam em velocidades diferentes. Agregar com portadoras em fase soma em fase a emissão de
  3,6 kHz, o que é conservador.
- **Correção:** rodar pelo menos um caso com f_mot = 45–55 Hz e janela de 10/12 ciclos. Com AHF por TC isso também testa a resposta
  a inter-harmônicas.

**M6. Ressonância de barra em 4,27 kHz criada pelo LCL do AHF, perto do chaveamento dos drives. Classificação: DISCUTÍVEL (conclusão "OK" incompleta). Severidade M.**
- A ressonância aparece na varredura do PDF. O DHTv de 2–9 kHz **dobra** com o AHF, de 0,915 para 1,836 %, e a razão pior grupo ÷
  nível vai de 0,48 para 0,73.
- `sensibilidade()` (`:817`) só procura ressonância perto de fs e 2fs do AHF, e não perto de fsw_inv (3,6 kHz) e múltiplos, onde os
  drives emitem.
- **Correção:** incluir fsw_inv, 2·fsw_inv e as faixas de emissão dos drives no critério. Declarar que o AHF aumenta a distorção de
  2–9 kHz e que a folga depende da premissa do LCL (A2).

**M7. Corrente de pico, tempo morto e saturação do conversor. Classificação: SEM FONTE. Severidade M.**
- `limitar_ref` (`:541-548`) limita só o eficaz (0,98 × n × 150 A). Rodada R_2: pico agregado de 1712 A, fator de crista 1,9, ou
  214 A por módulo ≈ √2·150 A. Com 1 módulo em falha fica em 245 A por módulo. O limite de pico do módulo não é verificado.
- O sinal MA chega a 1,69 (v* até 636 V contra Vcc/2 = 375 V). O conversor satura nas comutações (di/dt de 12 A/µs agregado). O
  modelo representa isso pelo recorte, o que é **CORRETO**, mas com Vcc = 750 V como PREMISSA.
- O tempo morto não está modelado. Com SiC, 0,2–0,5 µs a 40 kHz dá ΔV ≈ Vcc·td·fs ≈ 6–15 V e distorção em 5ª/7ª.
- **Correção:** acrescentar no RFQ a corrente de pico admissível e o limite de di/dt do módulo. Verificar o pico por módulo no caso
  N−1. Fazer sensibilidade de Vcc (700/800 V) e de tempo morto.

**M8. Modo comum do próprio AHF fora do modelo. Classificação: DISCUTÍVEL. Severidade M.**
- `:312-314`: a tensão VAF = P − PZ retira a sequência zero e a fonte fica aterrada idealmente. O estrela do C fica flutuante
  (1 MΩ).
- Assim a tensão de modo comum de 40 kHz do AHF e as correntes dele para o PE (Y-caps internos, capacitância do dissipador) não
  existem no estudo. Só o modo comum dos drives é calculado.
- **Correção:** declarar a limitação, ou modelar Vcm e um C_Y por módulo como premissa com sensibilidade.

**M9. Convergência do ponto fixo não demonstrada. Classificação: DISCUTÍVEL. Severidade M (B se A1 for corrigido).**
`caso_completo(iteracoes=1)` (`:858`) faz só 2 rodadas com AHF e fica com a melhor. Não há critério de convergência (variação da
referência < x %). Na reprodução do caso Energies foram 5 iterações.

**M10. Calibração do C CC para bater o THDi. Classificação: DISCUTÍVEL. Severidade M.**
- `atp_ativo.py:56` e `:1508-1517`: ajustar C_dc (40 µF/kW) para reproduzir o THDi "de literatura" mistura o efeito de Ldc e C_dc.
- O critério de aceitação (85–125 % e 33–48 %) é largo.
- A equivalência Ldc = 2·Lac (`:368`) é aproximação sem fonte citada.
- **Correção:** citar a fonte da equivalência. Usar C_dc do manual VACON NX quando houver. Comparar espectro por ordem (5ª, 7ª, 11ª,
  13ª) e não só o THDi.

### 2.3 Severidade baixa

- **B1. Docstring desatualizada. ERRADO (documentação).** `atp_ativo.py:11-20` ainda diz "conversor 2 níveis… refinada (rodada
  2 → 3)", mas o caso roda com 3 níveis.
- **B2. Agrupamento IEC 61000-4-7 aplicado em parte. DISCUTÍVEL.** O THD usa raias exatas e não grupos/subgrupos. Em sinal
  estritamente periódico dá o mesmo resultado; com M5 corrigido, não.
- **B3. Pelicular fora da faixa da fórmula. DISCUTÍVEL.** `:1061` usa y_s = 0,354·x_s − 0,733 para todo x_s > 2,8. A IEC 60287-1-1
  tem uma fórmula própria para 2,8–3,8 (de memória, confirmar). Além disso, a norma é para frequência industrial, e 40 kHz é
  extrapolação. O impacto é baixo porque desprezar a proximidade fica do lado da segurança.
- **B4. R do trafo diferente entre deck e analítico. DISCUTÍVEL.** `impedancias()` usa R que cresce com √f (`:711`) e o deck usa R
  constante. Não chega a ser um problema porque Rp domina, mas a "conferência independente" compara modelos ligeiramente diferentes.
- **B5. Rp = 40·X sem referência confirmada. SEM FONTE.** É um modelo usual (IEEE TF on Harmonics Modeling 1996 e CIGRE 36.05 usam
  R paralela proporcional a X, de memória, confirmar o fator), mas o fator 40 não tem referência.

### 2.4 O que está CORRETO (e a banca reconheceria)

1. Retificador físico, com comutação, notches e barramento CC, em vez de fonte de corrente fixa: captura o aumento da corrente
   harmônica quando o AHF limpa a tensão (28 → 36 %). É o efeito que mais pega o dimensionamento espectral desprevenido.
2. Regime permanente: rodei R_2 até 0,4 s. THDi da rede de 1,46 % e THDv de 0,94 %, idênticos em todas as janelas de 2 ciclos desde
   0,083 s, e Vcc médio estável em 501,8 V. A janela de análise está em regime.
3. Ondulação PWM do deck conferida analiticamente: 5,4 A eficaz agregado com 3 níveis, igual ao ATP. O deck de 3 níveis PD está certo.
4. Estabilidade do laço de corrente com atraso digital, na faixa das premissas. Simulação média discreta com Kp de 0,25–1 Ω, fsa de 80
   kHz e atraso de 1,5 Ts, com e sem feedforward: estável. Coerente com o critério f_res < fs/6 (13,3 kHz) para realimentação de
   corrente do lado do conversor (Parker, McGrath, Holmes, "Regions of active damping control for LCL filters", IEEE TIA 2014 –
   confirmar o lado do critério no original). Com fsa = 40 kHz, atraso de 2,5 Ts e Kp = 1 Ω fica instável: a premissa de atualização
   dupla pesa.
5. Ressonância do LCL: 5,3 kHz com a rede, 7,8 kHz sem ela. Atende 10·f1 < f_res < 0,5·fs (Liserre 2005). Rd = 0,7 Ω por módulo
   fica perto de 1/(3·ω_res·C) ≈ 1,0 Ω.
6. Conta do atraso sem compensação (35–69 % na 50ª para 1,5 amostra a 80 ou 40 kHz) conferida.
7. Separação explícita VALIDADO / NÃO VALIDADO e lista de perguntas ao fabricante: postura correta.
8. dt = 0,2 µs é adequado para 40 kHz. A resolução de comutação de 0,8 % do período é aceitável para ondulação; para perdas não.

---

## 3. Conferências feitas pela banca (reprodutíveis)

| Conferência | Arquivo | Resultado |
|---|---|---|
| Regime: R_2 com tmax 0,4 s | `banca/atp/R_2L.atp`, `an1.py` | THDi 1,46 % e THDv 0,94 % constantes de 0,083 a 0,4 s |
| Ondulação analítica 3N/2N | `rip.py` | 3N: 5,4 A eficaz agregado (igual ao ATP). 2N: 12,3 A |
| Janela síncrona 50 ms × 2 ciclos | `an1.py` | raia em fs 2,02 contra 1,64 A. 2fs ± 2 kHz = 3,4 A, fora da métrica |
| Estabilidade com 1,5 Ts | `estab.py` | estável nas premissas. Instável com 40 kHz, atraso de 2,5 Ts e Kp 1 Ω |
| Pico e saturação | `an2.py` | crista 1,9, 214 A por módulo, MA até 1,69 (recorte ativo) |

---

## 4. O que o estudo sustenta e o que não sustenta

**Sustenta (com as premissas declaradas):**
- A ordem de grandeza da corrente harmônica a compensar com drives de 6 pulsos com 3 % de indutância: ≈ 900 A. Inclui o aumento
  da carga sob tensão limpa.
- Que, na topologia e no LCL premissados, não há ressonância passiva perto de 40/80 kHz e a ondulação que chega ao trafo é
  pequena.
- Que o laço de corrente é estável com atualização dupla, se o LCL real for parecido com o premissado.
- Que o AHF **aumenta** a distorção de 2–9 kHz da barra (ressonância de 4,3 kHz), por enquanto abaixo dos níveis de compatibilidade.

**Não sustenta:**
- THDi/TDD residual de 1,5 %. É desempenho imposto (A1). O "8760 h com TDD ≤ 8 %" depende disso só em parte: com 4–7 % ainda
  passaria se Isc/IL ≥ 20, mas não com 5 % na faixa < 20 (A3).
- Números absolutos acima de 3 kHz (o próprio relatório admite) e a palavra "ROBUSTO" (A2).
- Atendimento sem reator nos drives (caso não rodado, A4).
- Conformidade no PCC (impedância da rede e local do PCC não definidos, A3).
- Corrente de pico, di/dt e tempo morto do módulo real (M7).

**Como declarar a incerteza sem medição:**
1. Apresentar três camadas:
   - **AHF ideal** (este modelo, limite superior).
   - **AHF garantido** (residual do fabricante ou da literatura aplicado por ordem, que é o caso de projeto).
   - **Sensibilidades de premissa** (LCL de 0,1–1×, Scc mín./máx., P0, fundo da rede, f_mot ≠ 60 Hz).
2. Para cada número, indicar se é verificado (código conferido), validado (medição ou ensaio publicado do mesmo tipo de
   equipamento) ou premissa.
3. Fechar com um critério de aceitação no comissionamento: medição classe A (IEC 61000-4-30) e supraharmônicos pelo anexo B da IEC
   61000-4-7, com o filtro ligado e desligado e carga ≥ 70 %. Até essa medição, as conclusões são "preliminares, condicionadas".

---

## 5. Correções propostas, por prioridade

1. (A1) Rotular "AHF ideal". Criar o caso de projeto com residual garantido. Pôr atraso nas realimentações e detecção pelo TC no TACS/MODELS.
2. (A3) Ler `scc_rede_mva` no atp_ativo. Rodar com Scc mín./máx. Declarar o PCC.
3. (A4) Rodar P0, Rh e Rz automaticamente quando a entrada do drive for PREMISSA.
4. (A2) Sensibilidade de LCL de 0,1–1× com o critério de Liserre. Retirar "ROBUSTO". Admitância do conversor na varredura.
5. (M2) Margem sobre o I_nec do ATP. Rever o N+1 com margem.
6. (M4) Janela síncrona (múltiplo de 1/mdc) e métricas por banda fs/2fs/3fs.
7. (M3) Conferir a tabela da IEC 61000-2-2 AMD1 e passar para a IEC 61000-2-4 classe 2.
8. (M5–M10, B*) Conforme os itens.

## Fontes consultadas nesta sessão
- [IEC 61000-2-2:2002+AMD1:2017 (webstore)](https://webstore.iec.ch/publication/4133); [VDE preview](https://www.vde-verlag.de/iec-normen/preview-pdf/info_iec61000-2-2{ed2.1}b.pdf): confirma o escopo de 2–9 kHz, mas não os valores 1,4/0,65 %.
- [Parker, McGrath, Holmes – Regions of active damping control for LCL filters (RMIT)](https://research-repository.rmit.edu.au/articles/conference_contribution/Regions_of_active_damping_control_for_LCL_filters/27382224); [Springer s40565-017-0309-9](https://link.springer.com/article/10.1007/s40565-017-0309-9): limiar fs/6.
- [Energies 18(3):556, 2025](https://mdpi.com/1996-1073/18/3/556): o artigo existe (APF com filtro L, IGBT).
- De memória, não conferidas: Akagi (Proc. IEEE 2005); Liserre/Blaabjerg/Hansen (IEEE TIA 2005); Peng (IEEE IA Mag. 1998); Harnefors (2007) e Sun (2011), estabilidade por impedância; IEEE 519-2022 tabelas 1 e 2; IEC 60287-1-1 (faixas de x_s); IEEE TF Harmonics Modeling (1996).
