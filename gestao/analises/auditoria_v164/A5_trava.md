# Auditoria A5 – Trava de confiança (conferência entre motores e medição)

Data: 29/12/2026. Escopo: `fsen/motores.py` (`comparar`, `LIMITES`, `EXIGE`), `telas_motores.py`, `validacao/motores/*`, saídas em `gestao/saida/motores/`. Somente leitura; nenhum arquivo da plataforma foi alterado; ATP, ATPDraw, PTW, Streamlit, `quadro.py` e `redes.py` não foram executados.

Provas: scripts e saídas em `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\auditoria\A5\` (`t1.py`/`t1.out` = 20 tentativas de enganar `comparar()` com dados fabricados; `t2.py`/`t2.out` = medido × simulado por ordem com os dados reais gravados).

**Resposta à pergunta central: sim, a trava deixa passar resultado errado.** Em 9 das tentativas fabricadas ela devolveu CONFERIDO para dados claramente divergentes, e no caso real da CASAN ela aprova com "+2,0 %" um modelo que erra mais de 10 % em 16 das 17 ordens de tensão.

---

## (a) Achados, do mais grave ao menos grave

### A5-01 – CRÍTICO – A trava não está ligada a nenhum relatório nem a nenhum projeto
- Onde: `fsen/motores.py:350` (`comparar`); chamadores: só `validacao/motores/quadro.py:46` e `validacao/motores/casan_ptw_hiwave.py:32`; leitor: só `telas_motores.py:45`.
- O que está errado: nenhum pipeline (`fsen/pipeline.py`, `pipeline_banco.py`, `atp_ativo.relatorio`, `doc_ativo.py`, `relatorio_comparador.py`) chama `motores.comparar` nem lê `gestao/saida/motores/*.json`. O docstring de `quadro.py:4` diz "lida pela tela e pelo relatório"; o relatório não lê. O REQ-SIM-030 pede "projeto fora do limite não emite relatório como final; quadro de confiança impresso no relatório": nada disso existe. Um caso BLOQUEADO não impede nada.
- Prova: busca em todos os `.py` por `motores.`, `saida/motores`, `situacao`, `CONFERIDO`, `BLOQUEADO` – só os arquivos acima. `gestao/verificar_requisitos.py` não tem verificação alguma de motores/trava.
- Consequência: tudo o que sai hoje da plataforma (senoidal, dessintonizado, sintonizado, amortecido, AHF, SVG, híbrido, comparador, proposta) sai SEM passar pela trava. A trava cobre dois casos fixos sem filtro e um caso passivo só na frequência.
- Correção: chamar a trava dentro de cada pipeline, gravar o resultado na pasta do projeto, imprimir o quadro no relatório e recusar o rótulo "final" se BLOQUEADO ou se não rodou.

### A5-02 – CRÍTICO – Contra a medição só se compara a distorção total; o erro por ordem é calculado e ignorado
- Onde: `fsen/motores.py:365-372` (`med` → critério "distorção total"); `quadro.py:67` passa a medição com `V={}`.
- Prova fabricada (t1, T4): medição 5ª 8 % / 7ª 2 % × simulado 5ª 2 % / 7ª 8 % → **CONFERIDO**, sem falta; a linha registra "pior ordem 7, +300 %" e `ok=True`.
- Prova com dado real (`casan_onda_espectro.dados`, média das fases, % da fundamental; t2):

| Ordem | Medido | ATP | Diferença |
|---|---|---|---|
| 3 | 0,70 | 0,18 | −74 % |
| 5 | 8,30 | 8,25 | −0,6 % |
| 7 | 4,16 | 4,84 | +16 % |
| 11 | 3,52 | 4,09 | +16 % |
| 13 | 2,86 | 3,32 | +16 % |
| 25 | 1,09 | 1,38 | +26 % |
| 31 | 1,02 | 1,38 | +36 % |
| 37 | 0,82 | 1,28 | +56 % |
| 41 | 0,81 | 1,54 | +90 % |
| 43 | 0,66 | 1,76 | +166 % |

  16 das 17 ordens de tensão estão fora de 10 % (só a 5ª fica dentro). Conteúdo sem a 5ª: medido 7,32 % × ATP 8,75 % (+19,6 %). Faixa 29ª–49ª (1,7–3 kHz): 2,53 % × 3,67 % (+45 %). A trava grava "Medição × ATP: +2,0 %, dentro".
- É compensação? Na tensão é principalmente **domínio da 5ª**, que foi calibrada (A5-04) e pesa tanto que esconde o resto. Na corrente há compensação de fato: 3ª −72 % contra as demais +5 a +47 %; o conteúdo sem a 5ª fecha em +1,4 %.
- Por que importa: o dimensionamento de filtro depende de ordem a ordem (corrente no capacitor, ressonância 2–3 kHz, quais ordens o AHF compensa). É exatamente a faixa em que o modelo erra 50–166 %.
- Fonte: IEEE 519 e IEC 61000-3-6 fixam limites individuais por ordem além do total (de memória, não conferido agora). Glasdam et al., CIGRE 2014 B4-206 (lido agora, em `fontes/`): validação por forma de onda no tempo, qualitativa, e declara que o desequilíbrio foi "compensado ajustando as fontes de Thévenin" – ou seja, declara o ajuste.
- Correção: contra medição, comparar por ordem e por fase, módulo e ângulo (ângulo referido à fundamental da tensão), com a faixa 5–95 % das capturas como incerteza; a distorção total fica como critério adicional, nunca único.

### A5-03 – CRÍTICO – Ordem ausente, ordem abaixo do piso e ordem extra não são vistas
- Onde: `fsen/motores.py:362` (`hs` = só ordens de A, presentes em B e ≥ `minimo` em A); `:372` (no critério por ordem a distorção total não entra).
- Provas (t1):
  - T2: OpenDSS sem a 7ª, 11ª e 13ª (só a 5ª) → **CONFERIDO**, com DHT −21 % registrado e ignorado.
  - T3: ressonância na 41ª só no motor B (0,09 % em A × 3,0 % em B, 33 vezes) → **CONFERIDO**: a ordem é descartada porque A está abaixo de 0,1 %.
  - T3b: B com 17ª, 19ª e 23ª que A não tem (DHT +41 %) → **CONFERIDO**.
- O piso decide pelo motor de referência (A). Se a referência não enxerga a ressonância, a ordem some da conferência. É o caso que mais importa em filtro.
- Correção: conjunto de ordens = união dos dois motores; ordem ausente num deles bloqueia; piso aplicado ao maior dos dois; DHT também verificado no critério por ordem.

### A5-04 – CRÍTICO – Calibração e validação usam a mesma medição, e a trava não distingue
- Onde: `validacao/casan_erab/thevenin.py` (impedância por fase e 5ª/7ª de fundo tiradas da passagem 2 → 3 inversores, capturas depois de 10:47); `alvo.py` (alvo `DJ_3inv` = registros depois de 10:42 do mesmo dia); `dados/casos_campo/casan_erab_chapeco.yaml` (`fase_tr`, `v_fundo`, `C_mt_nf: 200` "PREMISSA ajustada", `ldc_pct` "coerente com a THDi medida"); `casan_emt.py:3` ("impedâncias por fase calibradas e 5ª e 7ª de fundo").
- O que está errado: o estado de 3 inversores do DJ geral entra no ajuste (Thévenin, fundo, indutor CC, capacitância de MT) e é também o alvo da "validação". A 5ª fecha em −0,6 % porque foi ajustada; as ordens não ajustadas erram 12–166 %. `comparar()` não tem campo para dizer se a medição é de calibração ou independente.
- Atenuante: `dados/fundamentacao_modelos.yaml` (conferências, linha 1) declara "É calibração, não previsão às cegas". A tela e o JSON da trava não declaram.
- Dado separado disponível e não usado: etapa de 2 inversores, medição no inversor de 500 cv, inversor de 300 cv no gerador.
- Fonte: separação entre verificação, calibração e validação – ASME V&V 10/20 e guias NERC (de memória, não conferido; a busca feita agora só confirmou que a NERC define validação como comparação com medição e verificação como conferência de parâmetros, sem eu ter lido o texto do guia).
- Correção: cada medição entra marcada "calibração" ou "validação"; a trava só conta como validação a que não entrou em ajuste. Para a CASAN: ajustar com 2 inversores e validar com 3 (ou o inverso), e validar o inversor isolado com a medição do 500 cv.

### A5-05 – CRÍTICO – Os pares "conferidos" não são independentes
O que cada par dos casos fixos realmente prova:

| Par | Igual nos dois lados | Independente | O que prova |
|---|---|---|---|
| CASAN: PTW × Python-f × OpenDSS | Rede lida do relatório do PTW; corrente = a fonte do PTW; **ligações "chave" inferidas do resultado do PTW** (`motores.py:280-295`) e **sintonia do filtro recalculada do espectro de saída do PTW** (`motores.py:339-346`, 4,90 no lugar dos 288 Hz = 4,80 do texto do estudo) | Só a álgebra de resolver a rede | Que o Python reproduz a conta do PTW. Não prova que a rede está certa |
| CASAN: ATP × Python-t | Mesmos parâmetros calibrados, mesma topologia, mesmo modelo de inversor, mesmas premissas | Integrador numérico e código | Que os dois programas resolvem igual o mesmo circuito |
| CASAN: ATP × PTW (só DHT) | A fonte do PTW é a corrente medida; o ATP é calibrado na mesma medição | – | Quase nada: os dois vêm da medição |
| CASAN: Medição × ATP | Ver A5-04 | – | Calibração |
| Fraport: Python-f × OpenDSS | Mesmo objeto `Rede`, mesmos R, X e Rp = 40·X; diferença 3·10⁻¹⁰ % | Só o solver linear | Nada sobre o modelo |
| Fraport: ATP × Python-f | **Corrente extraída do próprio .pl4 do ATP** (`quadro.py:68-83`), mesma impedância do ATP, `V1` do ATP | – | Que V = Z·I dentro do ATP. É o mesmo dado dando a volta |
| Fraport: ATP × Python-t | Mesmos parâmetros e premissas (curto 100 GVA, 3 % no CC, 11 nF, Rp 40·X) | Integrador | Idem CASAN |

- Nenhum par testa: placa do trafo, comprimento de cabo, indutor e capacitor CC, capacitância, espectro do inversor contra fonte externa. Erro de entrada passa por todos os motores igual.
- Sinal de que a independência real muda o número: em `redes/casan_passivo.json`, o OpenDSS em ABC com a corrente medida por fase dá 4,90/4,74/4,70 % contra 6,02 % do PTW (−19 a −22 %); sem filtro 10,8/10,7/10,6 % contra 11,73 %. Esse modelo diferente fica numa tabela da tela e **não entra na trava**; o caso passivo sai "CONFERIDO COM RESSALVA".
- Correção: declarar em cada linha "mesma entrada" × "entrada independente"; contar como conferência de modelo só o par com entrada independente; os demais são "verificação numérica".

### A5-06 – CRÍTICO – Sem nenhuma comparação a trava devolve CONFERIDO ou CONFERIDO COM RESSALVA
- Onde: `fsen/motores.py:379, 387-393` (falta de motor vira texto em `faltas`, nunca bloqueio); `:379` `EXIGE.get(tipo, ())`.
- Provas (t1):
  - T1: `comparar({})` → **CONFERIDO COM RESSALVA** (zero linhas).
  - T1b: só a medição e tipo com erro de digitação ("sintonisado") → **CONFERIDO**, zero linhas, zero faltas.
  - T1c/T1d: um único motor (ATP), tipo senoidal ou AHF → **CONFERIDO COM RESSALVA**.
- `EXIGE` não corresponde ao que é verificado: exige "grupo com 2 motores", não exige ATPDraw, não exige medição, não bloqueia quando falta. Tipo desconhecido não exige nada.
- Correção: sem o mínimo de `EXIGE` → "NÃO CONFERIDO" (estado próprio, que bloqueia relatório final); tipo fora de `EXIGE` → erro.

### A5-07 – ALTO – Média das três fases esconde fase ruim
- Onde: `validacao/motores/quadro.py:33-36` (`media`), `:67` (medição = média de A, B, C); `comparar()` não tem fase.
- Prova fabricada (T9): fase A +30 %, fase B −30 % → **CONFERIDO**.
- Prova real: fase B, tensão: medido 10,96 % × ATP 12,02 % = **+9,7 %** (limite 10 %); fase A corrente −6,2 %, fase C +6,8 %. A trava mostra +2,0 %.
- Correção: comparar por fase; o resultado é o da pior fase.

### A5-08 – ALTO – Três valores "medidos" diferentes para a mesma grandeza; a trava usa o mais favorável
- `alvo_medido.json` (mediana do THD do instrumento, 1353 registros): 12,50/11,55/11,36 %, média 11,81 → ATP +2,0 %.
- `casan_onda_espectro.dados` (58 capturas de onda, ordens 2–50): 12,16/10,96/10,80 %, média 11,31 → ATP **+6,5 %**.
- `redes/casan_sem_filtro.json`: 12,15/10,94/10,80 %.
- Causa provável (não verificada): definições diferentes – THD do instrumento com agrupamento da IEC 61000-4-7 e janela de 12 ciclos, contra FFT de poucas capturas sem agrupamento; o simulado usa 12 ciclos sem agrupamento (`emt.py:305`, e o próprio yaml declara "sem o agrupamento").
- Correção: uma definição única de medida aplicada aos dois lados (mesma janela, mesmo agrupamento, mesmas ordens), registrada no resultado.

### A5-09 – ALTO – Fundamental, ângulo e distorção declarada não são conferidos
- `motores.py:361`: só o `V1` de A é usado; T6: V1 220 × 180 V → **CONFERIDO**. No dado real a fundamental simulada está 3,3 % abaixo da medida (215,8 × 223,2 V) e a corrente 3,0 % acima; ninguém aponta.
- `:363`: só módulos; T7: fasores opostos → **CONFERIDO**. O ângulo decide a soma com a distorção de fundo e a compensação do AHF.
- `:367`: o `dht` é aceito como veio, sem recalcular de `V`; T8: ATP com DHT declarado 3 % (real 6,3 %) contra medição 3 % → **CONFERIDO**.
- Correção: conferir a ordem 1 (limite próprio), comparar fasor, recalcular o DHT dentro de `comparar`.

### A5-10 – ALTO – Só o primeiro motor de cada grupo é referência; erros somam sem aparecer
- `motores.py:377-386`: pares = primeiro × demais; medição só contra o primeiro do tempo.
- T11: Python-f +4,9 % e OpenDSS −4,9 % em relação ao PTW (10 % entre si) → dentro.
- T13: com Python-t em primeiro, ATP e ATPDraw 8 % diferentes entre si passam; o limite de 1 % do par ATP × ATPDraw só vale se um for o primeiro. A ordem de inserção no dicionário decide.
- T12: frequência 9 % abaixo do tempo e tempo 9 % abaixo da medição (frequência 17 % abaixo da medição) → **CONFERIDO**.
- Além disso, nos dois casos fixos **o ATPDraw não entra no quadro** (não há motor `atpdraw` nos JSON); a comparação ATPDraw × ATP vive em `fsen/atpdraw_compara.py`, por valor eficaz de canal, fora da trava.
- Correção: todos os pares do grupo; medição contra todos os motores; par ATP × ATPDraw obrigatório nos tipos que usam o tempo.

### A5-11 – ALTO – Rótulo "CONFERIDO COM RESSALVA" induz confiança indevida
- Sem medição, o que a trava permite afirmar de verdade: "programas diferentes resolvem igual a mesma rede com as mesmas premissas". Não permite afirmar que a previsão está certa.
- O rótulo começa por "CONFERIDO" tanto para "uma ordem pequena passou pelo limite absoluto" quanto para "não há medição" e para "nada foi comparado" (A5-06). As ressalvas aparecem só na tela interna; não chegam a nenhum relatório de cliente (A5-01). O PDF de fundamentação tem a seção "O que ainda não está validado", honesta, mas é texto fixo do yaml, não é resultado da trava do projeto.
- Correção: níveis distintos – "VERIFICADO NUMERICAMENTE (sem medição)", "CALIBRADO COM MEDIÇÃO", "VALIDADO COM MEDIÇÃO INDEPENDENTE", "NÃO CONFERIDO", "BLOQUEADO"; ressalvas impressas no relatório.

### A5-12 – MÉDIO – Limites sem base citável
- `LIMITES` (`motores.py:27`): 1 %, 5 %, 10 % são "critério próprio" (declarado no docstring e na tela – honesto).
- 5 % por ordem entre motores de mesma entrada é **frouxo**: as diferenças reais são 10⁻¹⁰ % (Python × OpenDSS), 0,7–2,4 % (PTW) e 0,5 % (ATP × frequência). Um erro de 4 % numa conta que deveria fechar em 0,01 % indica defeito e passa.
- 10 % relativo no DHT contra a medição é ao mesmo tempo frouxo (ver A5-02) e sem relação com a incerteza da medição: a variação da própria medição entre capturas é 2,3–4,6 % na onda de tensão.
- Limite absoluto 0,05 % da fundamental: a tabela 1 da IEC 61000-4-7 (classe I: 5 % do valor para Um ≥ 1 % Unom; 0,05 % Unom abaixo) foi confirmada agora só em fonte secundária (nota técnica de fabricante de medidor); o texto da norma não foi lido. A analogia é fraca: exatidão de instrumento não é tolerância entre dois simuladores determinísticos. Efeito prático pequeno: nos casos atuais aceitou a 3ª (+7,2 %, CASAN) e a 49ª (+5,05 %, Fraport), e isso fica declarado. Não é o que esconde ordem importante; quem esconde é o piso `minimo` (A5-03).
- `minimo` é parâmetro livre da chamada (T14); com valor alto, zero ordens são comparadas (nesse caso bloqueia – correto).

### A5-13 – MÉDIO – Sem rastreabilidade
- Os JSON de `gestao/saida/motores/` não guardam versão da plataforma, data, usuário, caminho nem hash dos `.pl4`, dos relatórios do PTW e da medição, nem os limites usados. A plataforma não tem git.
- `quadro.py` recebe os `.pl4` por argumento e não registra quais. Datas observadas: `vf_f.pl4` (Fraport) 19:29; `fraport_emt.py` alterado 20:44; quadro gravado 20:47 – não há como provar que o ATP e o Python usaram os mesmos dados.
- `telas_motores.py:45` mostra o que estiver no arquivo, sem data; resultado antigo aparece como atual. Há sobra de rodada anterior em `redes/` (`fraport_python_t.*` de 20:13).
- O seletor "Motores" da tela (`:47`) só esconde linhas; a situação mostrada não muda.
- Correção: gravar em cada resultado versão, data/hora, usuário, hash de cada entrada e os limites; a tela mostra a data e marca como vencido se a entrada mudou.

### A5-14 – MÉDIO – Regime permanente não é verificado
- `casan_emt.py`/`fraport_emt.py`: 0,4 s de simulação, análise nos últimos 0,2 s (`emt.ordens`, 12 ciclos). Não há teste de que o regime foi atingido (barramento CC de 15,8 mF, trafo com saturação). A trava não tem critério de estacionariedade.
- Correção: comparar duas janelas consecutivas de 12 ciclos; diferença acima de um limite → não conferido.

### A5-15 – BAIXO – Casos de borda corretos mas frágeis
- Fronteira do limite absoluto sujeita a arredondamento de ponto flutuante (T5: 0,10 % × 0,15 % bloqueou por 10⁻¹⁷).
- `V1` ausente vira 1,0 V sem aviso (`:361`).

---

## (b) Conferido e achado correto
- Fora do limite bloqueia: par por ordem acima de 5 % → BLOQUEADO (T5, T14).
- `nan` do OpenDSS → BLOQUEADO (T10); DHT da medição igual a zero → BLOQUEADO (T10b); par sem ordem em comum → BLOQUEADO (T14).
- Os números gravados nos JSON batem com os dados de origem: média do alvo 11,808 = 11,8076 do quadro; médias de fase do ATP 12,045 = quadro.
- A tela declara que os limites são "critério próprio" e mostra as faltas junto da situação.
- `dados/fundamentacao_modelos.yaml` declara com honestidade: calibração e não previsão às cegas; 2–3 kHz cerca de 30 % abaixo; AHF instalado sem medição; CIGRE TB 766/832 só em resumo.
- REQ-SIM-041 registra as diferenças por ordem (37ª, 41ª, 43ª 1,5 a 2,6 vezes; 3ª quatro vezes menor) com status PARCIAL – a informação existe, só não está na trava.
- O PTW não foi executado pela plataforma: só o relatório gravado é lido (`casan_ptw_hiwave.py`).

## (c) Não verificado e por quê
- Reexecução dos motores (ATP, OpenDSS, Python de transitórios): proibida ou longa; usei só as saídas gravadas. Não confirmo que os JSON correspondem ao código atual.
- Regime permanente das simulações: exigiria rodar e comparar janelas.
- Causa da diferença entre os três valores medidos (A5-08): exigiria abrir os arquivos da medição e a definição de THD do instrumento.
- Texto das normas IEC 61000-4-7, IEC 61000-4-30, IEEE 519-2022, CIGRE TB 766/832 e do guia NERC de EMT: não lidos. A pasta `fontes/` não contém a diretriz NERC nem os requisitos de concessionária citados; contém Glasdam (CIGRE 2014), Wang (Energies 2021), Mork (2007), apostila de trafo do ATP, Grady, manual do HI_WAVE e um documento de inter-harmônicas. Li agora Glasdam (seções 4 e 6) e o trecho de janela e agrupamento do documento de inter-harmônicas.
- `gestao/REVISOES.md` não lido por inteiro; `fsen/atpdraw_compara.py` lido, não testado.
- Casos com filtro (AHF, passivo no tempo, senoidal): não há quadro gravado para auditar.

## (d) Parecer
**Com a trava como está, a plataforma não deve ser liberada apoiando-se nela.** Hoje ela é uma tela de consulta de dois casos sem filtro, não uma trava: não bloqueia nada, não cobre nenhum filtro no tempo, aprova a CASAN pelo número que foi calibrado e conta como conferência pares que compartilham a entrada.

Os resultados podem continuar a ser usados em estudo real como **previsão com premissas declaradas**, desde que o relatório não use a palavra "conferido" ou "validado" com base nesta trava.

Obrigatório antes de liberar:
1. Ligar a trava aos pipelines e ao relatório; sem ela rodada, sem rótulo "final" (A5-01).
2. Falta de motor, de ordem ou de comparação = NÃO CONFERIDO, nunca CONFERIDO (A5-03, A5-06).
3. Medição: por ordem, por fase, módulo e ângulo, com uma definição única de medida (A5-02, A5-07, A5-08, A5-09).
4. Marcar cada medição como calibração ou validação e validar a CASAN com dado que não entrou no ajuste (A5-04).
5. Declarar em cada par o que é independente; trocar os rótulos (A5-05, A5-11).
6. Gravar versão, data, hashes e limites em cada resultado (A5-13).

### Critério de aceitação proposto
| Comparação | Critério | Base |
|---|---|---|
| Mesma rede, mesma entrada, solvers lineares (Python-f × OpenDSS × PTW) | 0,5 % por ordem e por fase, fasor; união das ordens | Verificação numérica: as diferenças reais são 10⁻¹⁰ a 2,4 %; acima disso há defeito (critério próprio, declarado) |
| ATP × ATPDraw | 1 % por canal e por ordem, par obrigatório | Mesmo deck; REQ-SIM-034 |
| ATP × Python-t | 5 % ou 0,05 % da fundamental por ordem e por fase, piso pelo maior dos dois; fundamental 1 %; duas janelas consecutivas iguais dentro de 1 % | Critério próprio; estacionariedade |
| Simulado × medição | Por ordem e por fase: dentro da faixa 5–95 % das capturas alargada pela exatidão do instrumento (classe I: 5 % do valor ou 0,05 % de Unom); ângulo; fundamental; total como complemento | IEC 61000-4-7 tabela 1 (fonte secundária; conferir na norma) e dispersão medida |
| Entrada independente | Ao menos um par com dado que não veio do outro motor nem da medição de ajuste | Separação entre calibração e validação (de memória: ASME V&V; NERC) |

### Quadro "o que não foi validado" (uma página, por projeto)
| Item | Situação hoje |
|---|---|
| Desempenho de qualquer filtro instalado (antes × depois) | Sem medição; previsão |
| Casos com filtro no tempo (AHF, SVG, passivo, senoidal, híbrido) | Sem quadro de motores |
| Ordens 7ª a 49ª de tensão da CASAN | Simulado 12 a 166 % acima do medido |
| Faixa 1,7–3 kHz | +45 % no agregado; capacitância de MT é premissa ajustada |
| 3ª harmônica e desequilíbrio | Simulado 4 vezes menor |
| Fase a fase | Fase B de tensão a +9,7 % |
| Validação independente da calibração | Não existe |
| Dados de entrada (placa, cabos, CC do inversor) | Iguais em todos os motores; não cruzados |
| Fraport | Sem medição; frequência alimentada pelo próprio ATP |
| ATPDraw | Fora do quadro dos casos fixos |
| Regime permanente | Não testado |
| Rastreabilidade | Sem versão, data nem hash |
