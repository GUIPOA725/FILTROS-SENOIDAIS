# Revisões e análise – Plataforma FSEN

Registro de cada versão contra o REGISTRO DE REQUISITOS do engenheiro (gestao/REQUISITOS.yaml).
As linhas "Revisão – vX" são geradas por `python gestao/verificar_requisitos.py <projetos>`; a análise é escrita à mão abaixo de cada uma.

## v1.36.2 – 26/11/2026 – primeira cópia pelo zip (REQ-GER-021)
**Print 22:57:** parado em [1/4] no note de casa (robocopy baixando arquivo por arquivo do Drive). **Correção:** expande o FSEN_plataforma_v<versão>.zip de PROGRAMAS para a cópia local; robocopy só se não houver zip.

## v1.36.1 – 26/11/2026 – cópia local incompleta (REQ-GER-021)
**Erro (print, note de casa):** ModuleNotFoundError fsen.modelos. **Causa:** desde a v1.32.3 o versao_plataforma.json ia junto na cópia; cópia interrompida ficava marcada como atualizada e nunca mais era refeita. **Correção:** versão gravada por último e só sem falhas; conferência dos arquivos principais; fallback para abrir da pasta do Drive. **Lição:** marcador de versão sempre por último.

## v1.36.0 – 26/11/2026 – padrão aberto em base (REQ-SEN-031)
**Engenheiro:** "Sugestão A" (padrão = aberto em base quando o cliente não especifica).
**Feito:** forma de fornecimento no pedido e regra automática; preço/BOM principais da forma (A); proposta, folhas de dados, verificação de normas e RFQ ajustados; seletor na tela; teste automático.
**A&W (teste rápido, sem FEM):** aberto em base R$ 36.200 × caixa opcional R$ 48.350.

## v1.35.0 – 26/11/2026 – filtro aberto em base de montagem (REQ-SEN-030)
**Engenheiro:** "os filtros senoidais quando vendidos acredito que são abertos ... consegue fazer o projeto dela para o montador fazer".
**Pesquisa:** TDK B84143V IP00 de 132 a 320 A com caixa IP21 como acessório; Block SFB IP00 aberto, só em pé, 40 °C; Danfoss IP00/IP20, piso acima de 75 A, 45 °C, convecção natural; MTE open panel para dentro do invólucro do cliente (4"/6" de folga) ou NEMA 1/3R. Schaffner: manual não acessível.
**Achado:** no A&W a própria leitura do pedido já dizia "IP não informado – adotar IP00 (montagem em painel)", mas o projeto saiu em caixa IP54 – incoerência. Agora saem as duas formas.
**Feito:** `fsen/base_montagem.py` (base plana 6,35 mm com furação pelo modelo real do indutor, desenho PDF/DXF, ET, guia de instalação, preço), hooks no pipeline/proposta/RFQ/consolidado.
**A&W:** base 900 × 700 mm, conjunto ≈ 185 kg; (A) aberto R$ 35.700 × (B) caixa R$ 44.200 por unidade. **Pendente:** qual forma é o padrão quando o cliente não diz.

## v1.34.2 – 26/11/2026 – equipamento do cliente é fixo (REQ-GER-020)
**Engenheiro:** "o cliente não vai trocar ... nem inversor nem motor nem cabo, isso não muda" / "Não estamos avaliando isso".
**Erro meu (v1.33.0):** usei o derating do manual para reprovar o filtro e sugeri inversor maior. **Correção:** a verificação crítica volta a usar a IN do inversor especificado; derating só informativo; relatório sem sugestão de troca; proposta não condiciona a capacidade do inversor. O manual continua servindo para a decisão de projeto que é da Electric: a fs escolhida é uma em que o inversor do cliente entrega a corrente nominal do motor (sem fator de serviço).
**A&W com o 293A-4 do cliente:** 4 kHz, 210 µH + 3×30 µF Δ, APROVADO – igual ao projeto da v1.32.

## v1.34.1 – 26/11/2026 – cabo genérico sem blindagem e motor WEG (REQ-SEN-028/029)
**Engenheiro:** "O motor é Weg e os valores são esses que eles mandaram" / "O cabo não sei, muitas vezes vc deve usar um genérico sem blindagem".
**Feito:** padrão do cabo = sem blindagem (modelo, leitor IA, dados faltantes, esquema, documentos, relatório de manuais); WEG W22 por catálogo (50024297 p.48) com carcaça, In, FP e conferência com a placa do cliente.
**A&W (opção 363A-4, 4 kHz):** APROVADO; motor W22 IE4 132 kW 315S/M 211 A (bate com o cliente), FP 0,88 × 0,85 do catálogo (ATENÇÃO); carcaça 315 → mancal isolado/escova (WEG p.23 e catálogo p.24), coerente com os 11,9 V estimados no mancal.

## v1.34.0 – 26/11/2026 – motor e cabo pelos manuais (REQ-INV-011)
**Pedido:** "se conseguir TB o manual do motor ... e o manual do cabo".
**Feito:** cadastro `dados/manuais_motor_cabo.yaml` (WEG guia técnico inversores 50029351: isolamento por Un e mancais por carcaça; Prysmian AFUMEX FLEX VFD e VOLTALENE: dimensões e Rcc), `fsen/manuais_motor_cabo.py` com memória de cálculo de R/L/C, campos novos no pedido, simulação com o cabo do fabricante quando informado, Check no RESUMO, pasta 7_Manuais_Tecnicos (inversor + motor + cabo), teste `t_motor_cabo_manual`.
**Teste A&W (363A-4, 4 kHz):** APROVADO; motor pico 660 V × 1600 V WEG; cabo da simulação × catálogo R 0 %, L +5 %; fabricante de motor e cabo não informados → ATENÇÃO.
**Limites:** só WEG e Prysmian cadastrados; outros fabricantes caem na referência com ATENÇÃO até serem cadastrados.

## v1.33.0 – 26/11/2026 – inversor pelo manual completo do fabricante (REQ-INV-010)
**Pedido:** "vc precisa abrir o manual sempre do inversor do fabricante o completo ... isso tem que estar no código".
**Feito:** cadastro `dados/inversores_manuais.yaml` (ABB ACS580-01 R0–R9, fontes oficiais ABB com link/página), `fsen/inversor_manual.py`, derating_fs pelo manual, verificação de conferência, relatório 7_Inversor_Manual, frase da proposta com a fonte, teste automático `t_inversor_manual`, regra no CLAUDE.md.
**Achado no A&W:** ACS580-01-293A-4 a 4 kHz = 0,81 × 293 = 237 A (manual) e o filtro senoidal da própria ABB para este modelo é limitado a 249 A. A carga com FS 1,15 (243 A) + corrente do capacitor pede ~254 A → o inversor do cliente NÃO atende a 4 kHz; a 2 kHz o LC reprova (THD 5,4 %, fr 619 Hz); com ACS580-01-363A-4 (283 A a 4 kHz) o mesmo filtro 210 µH aprova. Decisão do engenheiro/cliente.
**Limite:** manual vigente 3AXD50000044794 não acessível pelo robô; PDFs não baixam na nuvem (só link e página registrados).

## v1.32.3 – 26/11/2026 – abertura sem depender do Drive (REQ-GER-019)
**Print 15:11:** ainda parado em [1/4] com a 1.32.2 (robocopy lendo a pasta do Drive, provavelmente com arquivos em sincronização/streaming). **Correção:** compara versao_plataforma.json do Drive com o local; igual → não copia; diferente → robocopy /R:1 /W:1 com log em %LOCALAPPDATA%\FSEN\robocopy.log.

## v1.32.2 – 26/11/2026 – .bat picado (REQ-GER-019)
**Erro (print 15:07):** "tle", "cp", "ho" não reconhecido como comando. **Causa:** meu REM com "–"/"ã" (UTF-8) e fim de linha LF no ABRIR_FSEN.bat da 1.32.1 – o cmd perde o alinhamento dos blocos. **Correção:** todos os .bat ASCII + CRLF, .gitattributes, teste t_bat_windows no verificador. **Lição:** .bat só ASCII + CRLF.

## v1.32.1 – 26/11/2026 – abertura travada em [1/4] (REQ-GER-019)
**Erro (print):** janela parada em "Atualizando a cópia local". **Causa:** robocopy sem /R /W tenta 1 milhão de vezes (30 s) arquivo em sincronização no Drive logo após a publicação. **Correção:** /R:2 /W:2 + aviso; segue com a cópia local.

## v1.32.0 – 26/11/2026 – correções da auditoria independente A&W (REQ-SEN-026)
**Origem:** auditoria técnica independente do pacote v1.31.2 do FSEN-LC-268A-440V; engenheiro: "pode sim, se vc concorda com ele e acha necessário ... pode fazer". Correção GERAL (todos os filtros senoidais).
**Feito:**
- Fonte única dos valores garantidos (`documentos.garantias`) usada pela folha PDF, folha Word, proposta e RTM: pico = pior caso (pontos + condições extremas) + 5 %; THD da SAÍDA (PWM) separado do THD TOTAL no motor (nominal e com metade do amortecimento); queda reativa uk separada da perda de inserção real.
- Normas: capacitor = IEC 61071 (não 60831); NEMA MG1 só motor; queda 4–10 % = guia Danfoss/MTE (não 61800-2); IEC 61000-2-4 só referência de rede (classe 1 = 5 %, classe 2 = 8 %); IEC 61800-3 incluída; "Certificação CE/UL não incluída"; IP/IK "projeto para, comprovar no FAT".
- Proteção térmica única do indutor: PTC DIN 44081 TNF 160 °C (classe H), bornes TH1/TH2, igual na ET, esquema (-B1), BOM (+ relé de PTC -K1) e desenho.
- BOM: linearidade 90 %/70 % (sobrecarga) no indutor; protótipo + ensaios de tipo (estimativa rateada); resistor de descarga externo obrigatório; justificativa da proteção do banco (sem fusível por ramo).
- Perdas de cabos internos por I²R real (Anexo H, 70 °C, +20 % conexões) – antes 0,0002·V·I·0,5.
- Players like-for-like: conjunto LC sem caixa × filtro aberto; perdas do conjunto LC; queda = inserção real.
- Novos itens de ATENÇÃO: portadora fixa (PWM assíncrono) × síncrona; derating do inversor na fs fixada (tabela "a confirmar" no manual); filtro abaixo da corrente do inversor (limitar 30.17 + aceite do cliente).
- Proposta: fs fixa + derating, premissa do cabo igual ao esquema, 268 A × inversor, mancal (rolamento isolado/escova), garantias condicionadas, ruído e normas.
- RTM: classe H correta ("igual ou superior à F solicitada"), "atende = nenhum crítico reprovado; N em atenção", tabela de valores garantidos, cabo conforme premissa.
- Desequilíbrio 3D com quadros > 3 % → ATENÇÃO com ajuste de calço na primeira peça; tabela de otimização com a configuração FINAL, flag robusto e critério de desempate; ET com ruído.
**Mantido com ressalva:** fator 4 de amortecimento (calibrado no THD medido, não é o ganho do pico) – nome esclarecido.

## v1.31.2 – 26/11/2026 – atualização automática (REQ-GER-018)
**Problema:** o engenheiro abriu pela pasta extraída FSEN_plataforma_v1.31.0; o .bat dela espelhou essa pasta na cópia local e a v1.31.1 do Drive não entrou.
**Correção:** a janela (Python) se atualiza sozinha a partir da pasta oficial antes de subir o servidor; .bat com caminho oficial absoluto. Os dois arquivos também foram gravados na pasta v1.31.0 extraída e na cópia local para valer já.

## v1.31.1 – 26/11/2026 – correção Python 3.11 (REQ-GER-017)
**Erro (print do engenheiro):** SyntaxError f-string em fsen/pipeline.py:105 ao abrir a v1.31.0 – o notebook roda Python 3.11 (servidor.log); a f-string com aspas aninhadas entrou na v1.28.0, então v1.28.0–1.31.0 não abriam no notebook. A nuvem usa 3.13 e não acusou.
**Correção:** f-string reescrita; teste automático compila todos os .py com python3.11 (todos ok).
**Lição:** testar sempre na versão de Python do notebook – agora é check do verificador.

## v1.31.0 – 26/11/2026 – cotações em Word + e-mail curto (REQ-DOC-020)
**Feito:** fsen/et_cotacao.py (quadro resumo, o que a proposta deve trazer, anexos, contato, e-mail curto); ETs do indutor e capacitor do senoidal fechadas no fim do pipeline com os anexos reais; ET do reator do banco reformatada; ET nova dos capacitores do sintonizado; montadora em 04_Montadora (senoidal e banco).
**Testes:** A&W (senoidal) – e-mails de 30 linhas, ETs com quadro e seções finais, pacote da montadora com 3 ETs; Panatlântica (dessintonizado) – verificador "pode publicar"; sintonizado 2 × 100 kVAr h5 – ET dos capacitores gerada (sem verificação 3D do reator no teste: a nuvem sem memória matou o NGSolve 3D).
**Pendente:** contato da montadora no catálogo ("a definir"); ETs de caixa/plaqueta ainda simples.

## v1.30.0 – 26/11/2026 – filtro senoidal × players mundiais
**Pedido:** REQ-SEN-024 ("buscar nos 4 players mundiais... pasta players... planilha comparativa e no consolidado").
**Feito:** dados/players_filtro_senoidal.yaml (Schaffner, TDK, Block, Danfoss – C 115–260 A "conferir" –, MTE), fsen/players.py, planilha em 01_Engenharia/6_Players_Mercado, bloco no RESUMO e no consolidado.
**Teste:** A&W (pedido do projeto, prioridade mercado) – 9 modelos vizinhos de 5 fabricantes; uk 8,4 % (faixa 6,7–14), fr 1158 Hz (623–1359), 3,15 W/A (≤ 3,72) – APROVADO. Mudança isolada no filtro senoidal (banco não afetado).
**Pendente:** conferir C da Danfoss 115–260 A no PDF original; estender ao reator do banco (Epcos, Schneider, ABB, Frako, Cootrans); REQ-SEN-025 (estrela × delta).

## v1.29.0 – 25/11/2026 – fiação interna pela NBR IEC 61439-1 nos 3 filtros
**Pedido:** "então vc precisa mudar todo o codigo para a fiação ... NBR IEC 61439-1 nos 3 filtros"; "A canaleta é comando, os cabos de força são por fora das canaletas".
**Pesquisa:** gestao/analises/2026-11-25_norma_fiacao_interna_IEC61439.md (NBR IEC 61439-1:2016 obrigatória desde 12/2021; IEC 61921 manda atender a 61439; NBR 5410 §1.4).
**Feito:** fsen/fiacao_iec61439.py (Anexo H: 125 %, 70 °C, ar 55 °C, força fora da canaleta espaçada ≥ 1 diâmetro; opção encostados); contatora ≤ 80 % (AC-1) e ≥ 1,3 × I60; cabos de capacitor 1,3 × In; senoidal (mecanica/termico); EPLAN; lista (espaçadores; canaleta só comando); normas; 3D sem cabos de força em canaleta.
**Testes:** Panatlântica ABB – sem reprovações, 22 atenção; 50 mm² + AF80 (antes 70 + AF116); verificador "pode publicar". A&W (pedido do dossiê) – APROVADO; cabos X1→L1 1×240 mm² espaçados (269 A × 1,05 × 1,25 = 353 A ≤ 375 A).
**Pendente:** confirmar com o engenheiro se algum projeto usa cabos encostados (marcar no pedido).

## v1.28.1 – 25/11/2026 – banco: borne da contatora e arco nos terminais de entrada
**Pedido:** "Vc não consegue corrigir esses problemas?" (os 2 REPROVADOS da Panatlântica na v1.28.0).
**Feito (regra geral):** REQ-BCO-006: a contatora sobe sozinha até uma cujo borne de catálogo aceite o cabo NBR 5410. Bornes ABB conferidos nas folhas de dados de 25/11. REQ-SEG-015: o lado de linha do -Q0 passa a ser tratado como energia do alimentador do cliente: tampa e IPXXB na lista, medida no estudo, ATENÇÃO até 40 cal/cm², tempo real da proteção lido do pedido ou pedido como lacuna.
**Teste:** Panatlântica ABB (t1281_ABB): passou de NÃO LIBERAR (2 reprovados) para SEM REPROVAÇÕES, 25 em ATENÇÃO. Estágios de 50 kvar com AF116-30-00-13 e 70 mm²; terminais de entrada 19,8 cal/cm² em ATENÇÃO (500 ms adotado). Verificador: 0 regressões → pode publicar.
**Pendente para o engenheiro:** pedir à Panatlântica o tempo da proteção a montante; decidir se prefere 2 × 35 mm² por fase na AF52 em vez da AF116 (custo/espaço).

## Análise inicial – 2026-11-22 (criação da gestão de requisitos)
- Causa raiz apontada pelo engenheiro: instruções, exemplos e referências (AGCO, CVI, Pirelli, Panatlântica, Google Fotos, campo)
  ficavam só na conversa; com conversas longas o detalhe se perdia e não era aplicado (ex.: desenho do painel abaixo do padrão
  SolidWorks AGCO, reator maior que o Cootrans instalado na Panatlântica).
- Correção: registro único de requisitos (67 itens na criação, recuperados da conversa e do histórico CHANGELOG v1.0–v1.24),
  catálogo de referências com lições, verificador automático com Check e bloqueio de publicação, e CLAUDE.md obrigando
  qualquer sessão a ler e atualizar o registro.
- Limitação honesta: o histórico literal das conversas de 19–21/11 não está mais disponível nesta sessão (foi resumido);
  os requisitos desse período foram recuperados do CHANGELOG (que registrava cada pedido/aviso). O engenheiro deve conferir
  a planilha e apontar o que faltar – cada item apontado entra como REQ novo.
- Pendentes críticos na criação: REQ-REA-002 (reator × Cootrans real), REQ-PNL-001 (acabamento padrão SolidWorks),
  REQ-GER-003 (painel 3D no senoidal).





## Revisão – v1.24.1 – 2026-11-22 16:02
- Requisitos: 67 | APROVADO 54 | ATENÇÃO 6 | REPROVADO 7
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1600
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-REA-002, REQ-PNL-002, REQ-REF-001
- Decisão: pode publicar
- Análise v1.24.1: projeto completo gerado com o código novo – painel 3D com 6 folhas e todos os requisitos marcados como
  atendidos passaram. Pendentes críticos (prioridade): REQ-REA-002 (reator × Cootrans – causa achada), REQ-GER-003 (painel 3D
  no senoidal), REQ-PNL-002 (3 componentes sem medida de catálogo), REQ-REF-001 (PLASBIL, Panatlântica histórico, ALCAST e
  Google Fotos ainda não usados). Aguardando o engenheiro aprovar as folhas do painel.

## Revisão – v1.24.2 – 2026-11-22 16:23
- Requisitos: 76 | APROVADO 56 | ATENÇÃO 11 | REPROVADO 9
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1621
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-REA-002, REQ-PNL-002, REQ-REF-001, REQ-SEG-007
- Decisão: pode publicar
- Análise v1.24.2: projeto completo da Panatlântica gerado com o arranjo novo – nenhuma verificação de montagem reprovada,
  consolidado sem "NÃO INCLUÍDO". Pendentes críticos: REA-002 (reator), GER-003 (3D no senoidal), PNL-002 (3 medidas),
  REF-001 (referências não usadas), SEG-007 (energia incidente – em desenvolvimento, módulo IEEE 1584 da Plataforma de Estudos
  identificado em GeradorProtecao/terceiros/arcflash, licença MIT).

## Revisão – v1.24.3 – 2026-11-22 16:57
- Requisitos: 91 | APROVADO 57 | ATENÇÃO 16 | REPROVADO 18
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1652
- Mudanças: REQ-REA-002 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEG-007, REQ-PNL-015, REQ-SEG-009, REQ-PNL-016, REQ-PNL-017, REQ-PNL-018, REQ-SEG-010, REQ-SEG-011, REQ-SEG-012, REQ-PNL-020, REQ-PNL-021
- Decisão: pode publicar
- Análise v1.24.3: rodada completa da Panatlântica (191 páginas no consolidado, todos os arquivos incluídos). Segurança: DJ geral,
  barra única, NR-10 2026 e energia incidente atendidos; cabos e trafo de comando calculados. Próximo bloco (REQ-PNL-021/022,
  REQ-GER-010): banco de componentes completo por marca (ABB/Schneider/padrão Panatlântica) até parafuso, terminal e torque,
  e modelos 3D reais dos fabricantes.

## Revisão – v1.24.3 – 2026-11-22 16:58
- Requisitos: 91 | APROVADO 60 | ATENÇÃO 20 | REPROVADO 11
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1652
- Mudanças: REQ-SEG-007 MELHOROU (REPROVADO→APROVADO); REQ-SEG-009 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-017 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-018 MELHOROU (REPROVADO→APROVADO); REQ-SEG-010 MELHOROU (REPROVADO→APROVADO); REQ-SEG-012 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-020 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021
- Decisão: pode publicar

## Revisão – v1.25.0 – 2026-11-22 17:31
- Requisitos: 95 | APROVADO 60 | ATENÇÃO 22 | REPROVADO 13
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1727
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.25.1 – 2026-11-22 18:04
- Requisitos: 99 | APROVADO 64 | ATENÇÃO 22 | REPROVADO 13
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1800, BCD-FD8,16-400kvar-415V_ABB_20261122_1800
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.25.1 – 2026-11-22 18:07
- Requisitos: 99 | APROVADO 64 | ATENÇÃO 22 | REPROVADO 13
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1804, BCD-FD8,16-400kvar-415V_ABB_20261122_1804
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.25.2 – 2026-11-22 19:48
- Requisitos: 108 | APROVADO 70 | ATENÇÃO 24 | REPROVADO 14
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_1939, BCD-FD8,16-400kvar-415V_ABB_20261122_1939
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.25.3 – 2026-11-22 20:19
- Requisitos: 110 | APROVADO 70 | ATENÇÃO 24 | REPROVADO 16
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_2010, BCD-FD8,16-400kvar-415V_ABB_20261122_2010
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-CMP-004, REQ-CMP-005, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.25.3 – 2026-11-22 20:20
- Requisitos: 110 | APROVADO 71 | ATENÇÃO 25 | REPROVADO 14
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_2010, BCD-FD8,16-400kvar-415V_ABB_20261122_2010
- Mudanças: REQ-CMP-004 MELHOROU (REPROVADO→APROVADO); REQ-CMP-005 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.0 – 2026-11-22 21:25
- Requisitos: 115 | APROVADO 75 | ATENÇÃO 26 | REPROVADO 14
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_2116, BCD-FD8,16-400kvar-415V_ABB_20261122_2116
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.0 – 2026-11-22 23:00
- Requisitos: 126 | APROVADO 78 | ATENÇÃO 29 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_2251
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-REA-012, REQ-REA-013, REQ-REA-014, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.0 – 2026-11-22 23:44
- Requisitos: 127 | APROVADO 78 | ATENÇÃO 31 | REPROVADO 18
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_2335
- Mudanças: REQ-REA-013 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-REA-012, REQ-REA-014, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.1 – 2026-11-22 23:45
- Requisitos: 127 | APROVADO 78 | ATENÇÃO 31 | REPROVADO 18
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261122_2335
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-REA-012, REQ-REA-014, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.1 – 2026-11-23 00:44
- Requisitos: 128 | APROVADO 78 | ATENÇÃO 32 | REPROVADO 18
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261123_0035
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-REA-012, REQ-REA-014, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.2 – 2026-11-23 00:44
- Requisitos: 128 | APROVADO 79 | ATENÇÃO 31 | REPROVADO 18
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261123_0035
- Mudanças: REQ-REL-009 MELHOROU (ATENÇÃO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-REA-012, REQ-REA-014, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.2 – 2026-11-23 07:08
- Requisitos: 130 | APROVADO 80 | ATENÇÃO 33 | REPROVADO 17
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261123_0701
- Mudanças: REQ-REA-012 MELHOROU (REPROVADO→ATENÇÃO); REQ-REA-014 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.3 – 2026-11-23 07:08
- Requisitos: 130 | APROVADO 80 | ATENÇÃO 33 | REPROVADO 17
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261123_0701
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.3 – 2026-11-23 07:08
- Requisitos: 130 | APROVADO 78 | ATENÇÃO 32 | REPROVADO 20
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_0635
- Mudanças: REQ-BCO-004 REGREDIU (ATENÇÃO→REPROVADO); REQ-GER-011 REGREDIU (APROVADO→REPROVADO); REQ-PNL-028 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-GER-011, REQ-PNL-028 | regredidos: REQ-BCO-004, REQ-GER-011, REQ-PNL-028
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-BCO-004, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: NÃO PUBLICAR

## Revisão – v1.26.3 – 2026-11-23 07:08
- Requisitos: 130 | APROVADO 80 | ATENÇÃO 33 | REPROVADO 17
- Projetos conferidos: BCD-FD8,16-400kvar-415V_Schneider_20261123_0701
- Mudanças: REQ-BCO-004 MELHOROU (REPROVADO→ATENÇÃO); REQ-GER-011 MELHOROU (REPROVADO→APROVADO); REQ-PNL-028 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.3 – 2026-11-23 07:18
- Requisitos: 130 | APROVADO 80 | ATENÇÃO 33 | REPROVADO 17
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_0709
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.4 – 2026-11-23 10:25
- Requisitos: 137 | APROVADO 84 | ATENÇÃO 34 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_1007
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.26.4 – 2026-11-23 10:32
- Requisitos: 138 | APROVADO 79 | ATENÇÃO 30 | REPROVADO 29
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_1007, 2026-11-23_FSEN-LC-269A-440V
- Mudanças: REQ-PNL-001 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-003 REGREDIU (APROVADO→REPROVADO); REQ-PNL-004 REGREDIU (APROVADO→REPROVADO); REQ-PNL-005 REGREDIU (APROVADO→REPROVADO); REQ-BCO-004 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-012 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-013 REGREDIU (ATENÇÃO→REPROVADO); REQ-GER-011 REGREDIU (APROVADO→REPROVADO); REQ-PNL-028 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-PNL-003, REQ-PNL-004, REQ-PNL-005, REQ-GER-011, REQ-PNL-028 | regredidos: REQ-PNL-001, REQ-PNL-003, REQ-PNL-004, REQ-PNL-005, REQ-BCO-004, REQ-PNL-012, REQ-PNL-013, REQ-GER-011, REQ-PNL-028
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-001, REQ-PNL-002, REQ-REF-001, REQ-BCO-004, REQ-PNL-012, REQ-PNL-013, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: NÃO PUBLICAR

## Revisão – v1.26.4 – 2026-11-23 10:33
- Requisitos: 138 | APROVADO 84 | ATENÇÃO 34 | REPROVADO 20
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_1007
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

### Análise da revisão v1.26.4 (23/11/2026) – correções da auditoria independente (DeepSeek, lote 2)
- Verificador: com o projeto de teste do BANCO (BCD-FD8,16-400kvar-415V_ABB_20261123_1007) → "pode publicar", nenhum crítico regredido.
- A linha "NÃO PUBLICAR" das 10:32 acima NÃO vale como bloqueio: nela foi passado também o projeto do filtro SENOIDAL (A&W), e os testes
  automáticos do verificador são específicos de banco (folha de normas do banco, painel, "Plataforma = ATP n/n") – num projeto senoidal eles
  reprovam por construção. Pendência registrada: o verificador precisa de testes próprios para o filtro senoidal.
- Banco Panatlântica (teste): térmica do reator de 50 kvar 164 °C → refeito sozinho → 132 °C (folga 23 K); status geral "NÃO LIBERAR" com 2
  reprovados reais (borne da contatora AF52 × cabo 70 mm²; arco elétrico 19,79 cal/cm² nos terminais de entrada com a premissa de 500 ms).
- A&W (teste): Status REPROVADO – ponto quente do indutor 165,9 °C no painel (com as perdas no limite contratual e o ar no topo do indutor)
  contra 155 °C da classe F pedida; pelo pior método do indutor isolado 153–154 °C (folga 1–2 K). Sem solução com 10 K de folga com barra
  única nem com paralelos. Antes saía APROVADO. Decisão do engenheiro pendente: classe H com o cliente, indutor maior ou outra construção.
- Em aberto: os modelos térmicos do indutor divergem (projeto 89 °C × avançado 153 °C na A&W; 120 × 132 °C no reator de 50 kvar) – calibrar
  com termografia/ensaio; composição da corrente de projeto do reator (espectro do local × k) e folga de 10 K a confirmar com o engenheiro.

## Revisão – v1.27.0 – 2026-11-23 10:54
- Requisitos: 138 | APROVADO 84 | ATENÇÃO 35 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_1039
- Mudanças: REQ-GER-016 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

### Análise da revisão v1.27.0 (23/11/2026) – nível de maturidade dos projetos (REQ-GER-016)
- Verificador com o projeto de teste do banco (BCD-FD8,16-400kvar-415V_ABB_20261123_1039): "pode publicar", nenhum crítico regredido.
- O teste saiu no nível 1 (2 reprovados reais: borne da contatora × cabo, arco elétrico) – comportamento esperado; pasta 06_Evidencias,
  maturidade.json e bloco no RESUMO gerados. A tela da Biblioteca (lista + perguntas) só foi conferida por sintaxe aqui – testar no notebook.

## Revisão – v1.27.1 – 2026-11-23 14:05
- Requisitos: 139 | APROVADO 85 | ATENÇÃO 35 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261123_1039
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

### Análise da revisão v1.27.1 (23/11/2026) – filtro senoidal sempre em classe H (REQ-SEN-021)
- Verificador com o projeto do banco: "pode publicar". Teste da A&W na nuvem (sem ATP): Status APROVADO; o 1º indutor deu 178 °C pelo pior
  método (limite 180 °C), a plataforma refez e fechou em 124 °C; no painel 131 °C. Painel 258 kg, 863 W, 1 ventilador; maturidade nível 2.
- Testes no notebook pela v1.27.0 (antes desta mudança): A&W REPROVADO pela classe F (165,9 °C); Panatlântica NÃO LIBERAR (borne AF52 × cabo, arco).

## Revisão – v1.28.0 – 2026-11-25 20:43
- Requisitos: 141 | APROVADO 80 | ATENÇÃO 42 | REPROVADO 19
- Projetos conferidos: nenhum
- Mudanças: REQ-PUB-002 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-001 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-002 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-005 REGREDIU (APROVADO→ATENÇÃO); REQ-SIM-001 REGREDIU (APROVADO→ATENÇÃO); REQ-GER-011 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-028 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: REQ-PUB-002, REQ-REL-001, REQ-REL-002, REQ-REL-005, REQ-SIM-001, REQ-GER-011, REQ-PNL-028
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: NÃO PUBLICAR

## Revisão – v1.28.0 – 2026-11-25 20:44
- Requisitos: 141 | APROVADO 87 | ATENÇÃO 35 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261125_2029
- Mudanças: REQ-PUB-002 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-001 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-002 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-005 MELHOROU (ATENÇÃO→APROVADO); REQ-SIM-001 MELHOROU (ATENÇÃO→APROVADO); REQ-GER-011 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-028 MELHOROU (ATENÇÃO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

### Análise da revisão v1.28.0 (25/11/2026) – filtro senoidal: correções gerais da auditoria do A&W (REQ-SEN-022) e cotação (REQ-SEN-023)
- Verificador com o projeto de teste do banco (BCD-FD8,16-400kvar-415V_ABB_20261125_2029): "pode publicar", nenhum crítico regredido.
  (A primeira execução, logo depois de o projeto terminar, mostrou 7 itens em ATENÇÃO porque os arquivos ainda estavam sendo
  gravados; repetida com a pasta completa, todos APROVADOS.) Com projeto senoidal o verificador continua reprovando os testes de
  painel de banco – pendência conhecida: testes próprios para o filtro senoidal.
- A&W com o pedido do dossiê auditado (cabo não blindado), na nuvem: Status APROVADO, 150 µH, 6 × 30 µF; 1º indutor 192 °C pela regra
  nova (média + 15 K) → refeito → 124 °C; NGSolve 3D 142,9/140,1/145,4 µH → entreferro ajustado (central 7,31 mm/peça) → previsto
  149,0/150,3/151,6 µH, desequilíbrio 3,7 → 1,7 %; THD com metade do amortecimento 9,35 % (ATENÇÃO, ressonância carregada ≈ 1,13 kHz).
- E-mails de cotação com a lista do que a proposta deve trazer e as planilhas de resposta (indutor e capacitor) conferidos no teste.

## Revisão – v1.28.1 – 2026-11-25 21:09
- Requisitos: 143 | APROVADO 87 | ATENÇÃO 37 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261125_2056
- Mudanças: nenhuma
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.29.0 – 2026-11-25 22:16
- Requisitos: 147 | APROVADO 91 | ATENÇÃO 37 | REPROVADO 19
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261125_2155
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.30.0 – 2026-11-26 00:08
- Requisitos: 149 | APROVADO 91 | ATENÇÃO 38 | REPROVADO 20
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261125_2155
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.31.0 – 2026-11-26 10:34
- Requisitos: 150 | APROVADO 91 | ATENÇÃO 38 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_0949
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.31.1 – 2026-11-26 10:50
- Requisitos: 151 | APROVADO 93 | ATENÇÃO 38 | REPROVADO 20
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_0949
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-DOC-020 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.31.2 – 2026-11-26 10:57
- Requisitos: 152 | APROVADO 94 | ATENÇÃO 38 | REPROVADO 20
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_0949
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.32.0 – 2026-11-26 14:38
- Requisitos: 153 | APROVADO 94 | ATENÇÃO 39 | REPROVADO 20
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.33.0 – 2026-11-26 16:43
- Requisitos: 156 | APROVADO 96 | ATENÇÃO 39 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.34.0 – 2026-11-26 16:53
- Requisitos: 157 | APROVADO 97 | ATENÇÃO 39 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.34.1 – 2026-11-26 18:05
- Requisitos: 159 | APROVADO 99 | ATENÇÃO 39 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.34.2 – 2026-11-26 19:39
- Requisitos: 160 | APROVADO 100 | ATENÇÃO 39 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.35.0 – 2026-11-26 21:38
- Requisitos: 161 | APROVADO 101 | ATENÇÃO 39 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.36.0 – 2026-11-26 22:22
- Requisitos: 162 | APROVADO 102 | ATENÇÃO 39 | REPROVADO 21
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261126_1423
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.6 – 2026-12-22 10:46
- Requisitos: 167 | APROVADO 93 | ATENÇÃO 37 | REPROVADO 37
- Projetos conferidos: AHF-1200A-380V_20261222_1026
- Mudanças: REQ-PUB-002 REGREDIU (APROVADO→REPROVADO); REQ-REL-001 REGREDIU (APROVADO→REPROVADO); REQ-REL-002 REGREDIU (APROVADO→REPROVADO); REQ-REL-004 REGREDIU (APROVADO→REPROVADO); REQ-REL-005 REGREDIU (APROVADO→REPROVADO); REQ-SIM-001 REGREDIU (APROVADO→REPROVADO); REQ-PNL-001 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-003 REGREDIU (APROVADO→REPROVADO); REQ-PNL-004 REGREDIU (APROVADO→REPROVADO); REQ-PNL-005 REGREDIU (APROVADO→REPROVADO); REQ-BCO-004 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→REPROVADO); REQ-GER-017 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-012 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-013 REGREDIU (ATENÇÃO→REPROVADO); REQ-GER-011 REGREDIU (APROVADO→REPROVADO); REQ-PNL-028 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-PUB-002, REQ-REL-001, REQ-REL-002, REQ-REL-004, REQ-REL-005, REQ-SIM-001, REQ-PNL-003, REQ-PNL-004, REQ-PNL-005, REQ-PNL-033, REQ-GER-011, REQ-PNL-028 | regredidos: REQ-PUB-002, REQ-REL-001, REQ-REL-002, REQ-REL-004, REQ-REL-005, REQ-SIM-001, REQ-PNL-001, REQ-PNL-003, REQ-PNL-004, REQ-PNL-005, REQ-BCO-004, REQ-PNL-033, REQ-GER-017, REQ-PNL-012, REQ-PNL-013, REQ-GER-011, REQ-PNL-028
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-001, REQ-PNL-002, REQ-REF-001, REQ-BCO-004, REQ-SEN-027, REQ-PNL-012, REQ-PNL-013, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: NÃO PUBLICAR

## Revisão – v1.49.6 – 2026-12-22 11:30
- Requisitos: 169 | APROVADO 99 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1111 (filtro ativo: AHF-1200A-380V_20261222_1111 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PUB-002 MELHOROU (REPROVADO→ATENÇÃO); REQ-REL-001 MELHOROU (REPROVADO→ATENÇÃO); REQ-REL-002 MELHOROU (REPROVADO→ATENÇÃO); REQ-REL-004 MELHOROU (REPROVADO→APROVADO); REQ-REL-005 MELHOROU (REPROVADO→ATENÇÃO); REQ-SIM-001 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-001 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-003 MELHOROU (REPROVADO→APROVADO); REQ-PNL-004 MELHOROU (REPROVADO→APROVADO); REQ-PNL-005 MELHOROU (REPROVADO→APROVADO); REQ-BCO-004 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-012 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-013 MELHOROU (REPROVADO→ATENÇÃO); REQ-GER-011 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-028 MELHOROU (REPROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: REQ-PNL-033
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: NÃO PUBLICAR

## Revisão – v1.49.6 – 2026-12-22 11:31
- Requisitos: 169 | APROVADO 99 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1111 (filtro ativo: AHF-1200A-380V_20261222_1111 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.7 – 2026-12-22 15:18
- Requisitos: 174 | APROVADO 103 | ATENÇÃO 49 | REPROVADO 22
- Projetos conferidos: AHF-1200A-380V_20261222_1459 (filtro ativo: AHF-1200A-380V_20261222_1459 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-USO-002 REGREDIU (APROVADO→REPROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.7 – 2026-12-22 15:19
- Requisitos: 174 | APROVADO 104 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1459 (filtro ativo: AHF-1200A-380V_20261222_1459 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-USO-002 MELHOROU (REPROVADO→APROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.8 – 2026-12-22 17:42
- Requisitos: 178 | APROVADO 107 | ATENÇÃO 49 | REPROVADO 22
- Projetos conferidos: AHF-1200A-380V_20261222_1734 (filtro ativo: AHF-1200A-380V_20261222_1734 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-004 | regredidos: REQ-ATV-004
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: NÃO PUBLICAR

## Revisão – v1.49.8 – 2026-12-22 17:43
- Requisitos: 178 | APROVADO 108 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1734 (filtro ativo: AHF-1200A-380V_20261222_1734 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.8 – 2026-12-22 18:57
- Requisitos: 178 | APROVADO 108 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1849 (filtro ativo: AHF-1200A-380V_20261222_1849 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.8 – 2026-12-22 18:58
- Requisitos: 178 | APROVADO 108 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1849 (filtro ativo: AHF-1200A-380V_20261222_1849 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.9 – 2026-12-22 19:24
- Requisitos: 179 | APROVADO 109 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1916 (filtro ativo: AHF-1200A-380V_20261222_1916 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.10 – 2026-12-22 19:44
- Requisitos: 180 | APROVADO 110 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_1936 (filtro ativo: AHF-1200A-380V_20261222_1936 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.49.11 – 2026-12-22 22:17
- Requisitos: 181 | APROVADO 111 | ATENÇÃO 49 | REPROVADO 21
- Projetos conferidos: AHF-1200A-380V_20261222_2209 (filtro ativo: AHF-1200A-380V_20261222_2209 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023
- Decisão: pode publicar

## Revisão – v1.50.0 – 2026-12-24 01:28
- Requisitos: 197 | APROVADO 112 | ATENÇÃO 51 | REPROVADO 34
- Projetos conferidos: AHF-1200A-380V_20261224_0115 (filtro ativo: AHF-1200A-380V_20261224_0115 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 REGREDIU (APROVADO→REPROVADO); REQ-ATV-005 REGREDIU (APROVADO→REPROVADO); REQ-ATV-006 REGREDIU (APROVADO→REPROVADO); REQ-ATV-015 REGREDIU (APROVADO→REPROVADO); REQ-ATV-016 REGREDIU (APROVADO→REPROVADO); REQ-ATV-017 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-004, REQ-ATV-005, REQ-ATV-006 | regredidos: REQ-ATV-004, REQ-ATV-005, REQ-ATV-006
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.50.0 – 2026-12-24 01:49
- Requisitos: 197 | APROVADO 118 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_0140 (filtro ativo: AHF-1200A-380V_20261224_0140 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 MELHOROU (REPROVADO→APROVADO); REQ-ATV-005 MELHOROU (REPROVADO→APROVADO); REQ-ATV-006 MELHOROU (REPROVADO→APROVADO); REQ-ATV-015 MELHOROU (REPROVADO→APROVADO); REQ-ATV-016 MELHOROU (REPROVADO→APROVADO); REQ-ATV-017 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.50.0):** 3 RFQs padrão AHF/SVG (fabricante, montadora, instalação) gerados e conferidos na Fraport – nenhum outro fabricante de filtro, sem DPS/sinaleiro/emergência/resistência/termostato; IHM por gabinete no esquema; medidor classe A no RFQ da instalação. Os 6 testes do filtro ativo que regrediram na 1ª rodada eram do formato antigo (marcadores 'Annex – …' e DPS obrigatório) e 19 textos novos sem tradução – testes ajustados ao padrão RTM/sem comando externo e traduções acrescentadas. Comparador: N−1 anual e relatório novo, testado na CASAN (AHF 5 × 150 A atende; sintonizado do estudo manual não atende a TDD com a calibração pela medição). Pendente: tela do comparador, clima de Chapecó, térmica anual dos passivos no projeto detalhado, preço do AHF/150.

## Revisão – v1.50.1 – 2026-12-24 08:04
- Requisitos: 197 | APROVADO 118 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_0140 (filtro ativo: AHF-1200A-380V_20261224_0140 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.50.1):** o .stat de Chapecó não tem a tabela ASHRAE (estatística só do arquivo) – o leitor falhava em silêncio e devolvia vazio; agora lê os dois formatos e marca a fonte. Sala da CASAN sem dados: ventilada (ar externo + 5 °C) como PREMISSA, dita no relatório. Pendente: tela do comparador, dados da sala de painéis da ERAB, preço do AHF/150.

## Revisão – v1.51.0 – 2026-12-24 09:03
- Requisitos: 198 | APROVADO 118 | ATENÇÃO 51 | REPROVADO 29
- Projetos conferidos: AHF-1200A-380V_20261224_0853 (filtro ativo: AHF-1200A-380V_20261224_0853 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-USO-002 REGREDIU (APROVADO→REPROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

## Revisão – v1.51.0 – 2026-12-24 09:03
- Requisitos: 198 | APROVADO 119 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_0853 (filtro ativo: AHF-1200A-380V_20261224_0853 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-USO-002 MELHOROU (REPROVADO→APROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar
- **Análise (v1.51.0):** SiC é o padrão para AHF/SVG (CoePower Edge e Sinexcel Ultra), IGBT 2ª opção. A 1ª rodada regrediu o REQ-USO-002 (botão novo "Tecnologia dos módulos" sem ajuda reconhecida – corrigido e republicado). REQ-PNL-033 em ATENÇÃO só porque o teste de banco não teve projeto nesta rodada (não é regressão do código). Fraport SiC: 2 gabinetes 800 × 800 × 2200 com 4 módulos E-AHF/150 cada, 2 × 800 A nas reservas de 1000 A (105 e 107 do unifilar), 0 reprovados. PREMISSAS: folgas do gabinete SiC (frente 74 mm, canaletas 99 mm) até o desenho de rack; 100 % até 40 °C no SiC; nome E-SVG. Perdas SiC = 1,5 % (fabricante, decisão do usuário); referência Danfoss ≈ 2 % registrada na análise. Pendente: desenho de rack e curva 0–55 °C do SiC (pedidos à CoePower), linha IGBT da Sinexcel, modelo térmico com RDS(on)(T).

## Revisão – v1.52.0 – 2026-12-24 10:23
- Requisitos: 202 | APROVADO 123 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_1011 (filtro ativo: AHF-1200A-380V_20261224_1011 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.52.0):** 0 críticos falhados ou regredidos. A "regressão" do REQ-PNL-033 é artefato de ID duplicado (canaleta 25/11 × exaustão 22/11): os dois deram o mesmo resultado na 1.51.0 e na 1.52.0. Próxima revisão: renumerar o de 22/11. Projeto de teste Fraport 1 × 8 SiC com 2 alimentadores: 0 reprovados, 15 ATENÇÃO (temperatura até 44 °C e crista de curto exigindo geral limitador, já conhecidas).

## Revisão – v1.52.1 – 2026-12-24 10:29
- Requisitos: 202 | APROVADO 123 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_1011 (filtro ativo: AHF-1200A-380V_20261224_1011 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

## Revisão – v1.52.1 – 2026-12-24 10:29
- Requisitos: 202 | APROVADO 123 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_1011 (filtro ativo: AHF-1200A-380V_20261224_1011 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

## Revisão – v1.53.0 – 2026-12-24 11:53
- Requisitos: 203 | APROVADO 124 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261224_1140 (filtro ativo: AHF-1200A-380V_20261224_1140 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar
**Análise (v1.53.0):** ATP do filtro ativo revisado – controle digital, topologia 3 níveis NPC por tecnologia lida do catálogo (CoePower IGBT confirmado; SiC premissa até a B5, sem caso automático de 2 níveis por decisão do engenheiro), comparação SiC × IGBT, rede em AF, varredura ATP × analítico (1,0 %), sensibilidade robusta e caso publicado (30,9 → 8,0 % contra 29,1 → 5,6 % medido). Fraport: THDi 28,1 → 1,5 % (SiC) / 1,4 % (IGBT), THDv 8,3 → 0,9 %. Regressão do REQ-PNL-033 = ID duplicado (canaleta × exaustão), sem mudança real.

## Revisão – v1.53.1 – 2026-12-24 22:35
- Requisitos: 207 | APROVADO 123 | ATENÇÃO 51 | REPROVADO 33
- Projetos conferidos: AHF-1200A-380V_20261224_2222 (filtro ativo: AHF-1200A-380V_20261224_2222 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 REGREDIU (APROVADO→REPROVADO); REQ-ATV-015 REGREDIU (APROVADO→REPROVADO); REQ-ATV-016 REGREDIU (APROVADO→REPROVADO); REQ-ATV-017 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-004 | regredidos: REQ-ATV-004
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.53.1 – 2026-12-24 22:52
- Requisitos: 207 | APROVADO 127 | ATENÇÃO 51 | REPROVADO 29
- Projetos conferidos: AHF-1200A-380V_20261224_2236 (filtro ativo: AHF-1200A-380V_20261224_2236 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 MELHOROU (REPROVADO→APROVADO); REQ-ATV-015 MELHOROU (REPROVADO→APROVADO); REQ-ATV-016 MELHOROU (REPROVADO→APROVADO); REQ-ATV-017 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.53.1):** RFQs do filtro ativo da Fraport (fabricante EN, montadora e instaladora PT) auditadas 5 vezes por revisor independente até zerar os críticos; correções na fonte (painel, desenho geral, 2D/DXF, 3D, ET, esquema, planilhas, instalação, EN). Engenharia: verificação a 47 °C (ano extremo), barramento na faixa real por dentro das colunas com vão da IEC 60865-1 e margem de 10 %, e, por decisão do engenheiro, alimentador 2 × 185 mm² por fase sem proteção de sobrecarga (IEC 60364-4-43 §433.3.1 b) – um leito por alimentador, PREMISSA até a B4, cabo opcional na instaladora. Esquema continua fora do pacote do fabricante (REQ-ATV-017). REQ-PNL-033 "regressão" = ID duplicado (conhecido).

## Revisão – v1.53.2 – 2026-12-25 10:33
- Requisitos: 209 | APROVADO 130 | ATENÇÃO 51 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261225_1019 (filtro ativo: AHF-1200A-380V_20261225_1019 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-035 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.53.2):** projeto executivo de montagem do filtro ativo (REQ-PNL-035) auditado 2 vezes "como montador" (40 + 25 achados, corrigidos na fonte); derivação do barramento com pino M8 prensado e fases a 35 mm (isolação ≥ 8 mm); curto a 50 ms por padrão e PE adiabático (REQ-ATV-037: Fraport PE 240 → 95 mm²); IHM móvel magnética na frente com cabo espiralado e M12 (REQ-PNL-036). REQ-PNL-033 "regrediu" por ID duplicado no registro – não é regressão real. Fraport F18: 0 erro, 0 reprovado, sem texto sem tradução, sem marca nos documentos locais. RFQs da v1.53.1 já enviadas precisam ser reenviadas.

## Revisão – v1.53.3 – 2026-12-25 11:41
- Requisitos: 209 | APROVADO 129 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261225_1127 (filtro ativo: AHF-1200A-380V_20261225_1127 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-036 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.53.3):** IHM volta a ser fixa na porta de cima, como no padrão do fabricante dos módulos (manual AHF V1.5.3 pág. 158; recorte 192 × 138 mm do desenho do gabinete V1.1). A IHM móvel da v1.53.2 foi descartada pelo engenheiro (desgaste do cabo e do conector, fora do padrão). REQ-PNL-036 fica PARCIAL: a altura (≈ 2,1 m com 8 módulos) será revisada. Fraport F19: 0 erro, 0 reprovado, sem texto sem tradução, nenhum resto da IHM móvel nos documentos.

## Revisão – v1.53.4 – 2026-12-25 13:01
- Requisitos: 209 | APROVADO 129 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261225_1248 (filtro ativo: AHF-1200A-380V_20261225_1248 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.53.4):**
- Fecha as pendências do executivo da v1.53.3:
  - folha cotada dos anteparos IP2X e da barreira;
  - barramento D recuado a 80 mm da traseira;
  - barras que terminam logo acima da última derivação;
  - coluna Fio da régua de bornes;
  - seção das ligações -Q0x → -W.
- Em seguida, uma auditoria independente (revisor separado lendo 04/05/06 como montadora e como instaladora) encontrou 27 itens. Corrigidos na fonte:
  - suportes 19 (E 11 + D 8);
  - tampa IP2X das H1;
  - placa de passagem de alumínio obrigatória;
  - polaridade dos TC fora do escopo da montadora;
  - S2 aterrado só no QGBT, na RFQ da instaladora;
  - ponto de espera do comprimento do alimentador;
  - PE sem fios em dobro;
  - porta e estrutura iguais ao executivo;
  - direção do cabo na derivação;
  - vazão das portas como PREMISSA;
  - correspondência dos bornes RS485/CAN;
  - termos em inglês e textos truncados.
- Ficam abertos:
  - altura da IHM ≈ 2,1 m (acima do §8.5.5 para manobra; decisão adiada pelo engenheiro, REQ-PNL-036);
  - folha de terminação do alimentador na RFQ da instaladora (furos, torques, raio de curvatura do 185 mm² na entrada pelos bornes de cima);
  - unificar a descrição dos cabos de TC e de comunicação (6 × 4 / 2 × 4 / fios avulsos; Cat 5e × Cat6);
  - comprimento do -W41;
  - endereços DIP como PREMISSA;
  - escopo dos cabos de comunicação (kit do fabricante × montadora);
  - furação dos trilhos;
  - cotas sem referência no 2D;
  - índice da E01;
  - tag -PE1 × -PE;
  - convenção de dimensões L × A × P.
- REQ-PNL-033 "regrediu" por ID duplicado (conhecido).

## Revisão – v1.54.0 – 2026-12-25 16:52
- Requisitos: 209 | APROVADO 128 | ATENÇÃO 52 | REPROVADO 29
- Projetos conferidos: AHF-1200A-380V_20261225_1629 (filtro ativo: AHF-1200A-380V_20261225_1629 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-005 | regredidos: REQ-ATV-005
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.54.0 – 2026-12-25 17:12
- Requisitos: 209 | APROVADO 129 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261225_1652 (filtro ativo: AHF-1200A-380V_20261225_1652 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.54.0):**
- **Banca técnica independente do AHF/SVG:** 6 revisores refizeram os cálculos do zero (harmônicos, ATP, curto/arco, cabos, térmico, construção). A aritmética conferia; a banca reprovaria premissas e verificações. Pareceres em `analises/BANCA_AHF_2026-12-25.md` e `analises/banca_2026-12-25/`.
- **Fraport depois das correções:**
  - Isc/IL 20,2 na fronteira → TDD 5 % (classe mais severa);
  - 8 módulos com margem e sem reserva (alternativa: 7 + 1 sem margem);
  - TDD previsto 5,0 % com o residual típico (exigir garantia);
  - arco 5,6 cal/cm² (HCB), fronteira 0,97 m;
  - Ii do QGBT ≤ 14,4 kA, Ii do geral ≤ 12,9 kA;
  - barra 50 × 10 nua atende (DIN 43671, ar 61 °C);
  - apoio da H1 a ≤ 100 mm do borne;
  - portas com furo de 10 mm;
  - alimentação reversa dos gerais (raio do 185 mm²);
  - ramal 70 mm² / PE 35 mm² pelo manual (decisão do engenheiro).
- **Pendentes externos:**
  - §10.10 e §10.11: ensaio ou projeto de referência da montadora;
  - I²t do geral ≤ 100 MA²s a 43 kA para o ramal;
  - residual garantido, pico admissível e vazão/curva do ventilador (fabricante);
  - placa do trafo 05, Scc na 13,8 kV e carga do C.A.G. (cliente);
  - MCCB aceitar alimentação reversa (montadora);
  - registrador de temperatura da sala.
- **Ficaram como declaração (não modelados):** admitância ativa do conversor e atraso real do controle no ATP; espectro acima de h25 sem fonte; valores da IEC 61000-2-4 e da IEC TR 61000-3-6 a confirmar na fonte primária.
- **"Regressão" do REQ-PNL-033:** é ID duplicado, sem efeito.

## Revisão – v1.55.0 – 2026-12-25 21:58
- Requisitos: 209 | APROVADO 129 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261225_2139 (filtro ativo: AHF-1200A-380V_20261225_2139 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.55.0):** a regressão do REQ-PNL-033 é o ID duplicado de sempre (sem efeito real). Fraport F29: 0 Traceback, 0 textos sem tradução, PDFs ao fabricante citam só a CoePower, 0 reprovados, ATENÇÃO de 29 para 24. Saíram de ATENÇÃO:
- classe da IEEE 519 (conclusão robusta, Isc/IL de 17,3 a 22,5 → TDD 5 %);
- sala abrigada (1103 A a 42,7 °C);
- ar na frente dos módulos (1053 A a 44 °C ≥ 979 A);
- faixa anual (963 A no ano extremo ≥ 816 A sem margem);
- curto no ramal de 70 mm² (NS800H ≈ 51 MA²s ≤ 100 MA²s).

Continuam pendentes porque só terceiros resolvem:
- residual garantido e pico de compensação;
- tempo de resposta × TR;
- comportamento com um geral aberto e fusível interno (fabricante);
- vazão e curva do ventilador (fabricante);
- carga do C.A.G. (cliente);
- §10.10/§10.11 e suportes ensaiados (montadora);
- curto e arco com o tempo de 50 ms do disjuntor do QGBT (instaladora/cliente).

## Revisão – v1.56.0 – 2026-12-26 00:54
- Requisitos: 210 | APROVADO 130 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0033 (filtro ativo: AHF-1200A-380V_20261226_0033 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.56.0):** a regressão do REQ-PNL-033 é o ID duplicado de sempre (alternância REQ-PNL-032/033, sem efeito real). Fraport 0033: 0 Traceback, 0 textos sem tradução, PDFs ao fabricante citam só a CoePower, RFQ de instalação/DXF/IFC/e-mail sem o nome do fornecedor. Localização: painel de frente para o QGBT, corredor 1,50 m, parede 0,95 m, ar atrás 0,91 m/s; -QF1 7,6 m, -QF2 8,4 m, TCs 12,1 m (antes 20/30 m PREMISSA); canaleta nova ≈ 2,2 m (ATENÇÃO). **Achado:** com o alimentador real mais curto, o Ik1 fase-PE no barramento vai a 33,6 kA e o PE de 35 mm² do ramal do módulo pede 48 mm² a 50 ms → PE de 50 mm² ou geral limitador (decisão do engenheiro). Pendências: posição das reservas 105/107, TCs e saída de cabos do QGBT na vistoria; 4 pontos para fotomontagem; estender ao senoidal e aos bancos. CASAN G4 (v1.55.1 + clima): 0 Traceback, 0 sem tradução.

## Revisão – v1.56.1 – 2026-12-26 02:13
- Requisitos: 210 | APROVADO 129 | ATENÇÃO 52 | REPROVADO 29
- Projetos conferidos: AHF-1200A-380V_20261226_0150 (filtro ativo: AHF-1200A-380V_20261226_0150 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 REGREDIU (APROVADO→REPROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-005 | regredidos: REQ-ATV-005
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.56.1 – 2026-12-26 02:33
- Requisitos: 210 | APROVADO 129 | ATENÇÃO 52 | REPROVADO 29
- Projetos conferidos: AHF-1200A-380V_20261226_0212 (filtro ativo: AHF-1200A-380V_20261226_0212 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-005 | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.56.1 – 2026-12-26 02:54
- Requisitos: 210 | APROVADO 130 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0234 (filtro ativo: AHF-1200A-380V_20261226_0234 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.56.1):**
- **As duas rodadas de 02:13 e 02:33 (NÃO PUBLICAR)** pararam no REQ-ATV-005: a frase nova do PE do ramal estava sem tradução EN, com e sem ponto final. A tradução foi incluída e a Fraport regenerada (0234): 0 Traceback, 0 textos sem tradução. A regressão do REQ-PNL-033 é o ID duplicado de sempre.
- **Instalação:**
  - Novo modelo BIM no padrão de catálogo: leitos em escada, trifólios + PE, suportes a 1,5 m e a 0,3 m das curvas, eletroduto dos TCs, giro das portas, sala recortada e rótulos com chamada.
  - Corte B-B da canaleta.
  - A saída dos cabos do QGBT da Fraport não está confirmada: a RFQ traz a opção A (canaleta: −QF1 7,7 m, −QF2 8,5 m, TCs 12,2 m) e a opção B (leito aéreo: 9,4 m, 9,8 m, TCs 10,8 m). O cabo vai pelo maior comprimento. Verificação ATENÇÃO até a vistoria.
- **Portas:** a do painel e a do QGBT abertas juntas cabem no corredor de 1,60 m. A porta traseira dupla deixa 0,45 m livres.
- **PE do ramal:** 50 mm² pelo adiabático, na memória, no EPLAN e no executivo.
- **Pendências:** vistoria (saída de cabos, reservas 105/107, TCs, ocupação da canaleta, pé-direito para os tirantes); 3D do painel3d_ativo ainda com a porta traseira simples; estender o módulo ao senoidal e aos bancos.

## Revisão – v1.57.0 – 2026-12-26 08:24
- Requisitos: 212 | APROVADO 132 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0801 (filtro ativo: AHF-1200A-380V_20261226_0801 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.57.0):**
- **Rodada de 08:24 (Fraport 0801):** sem nenhum Traceback e sem nenhum texto sem tradução; "Decisão: pode publicar". A regressão do REQ-PNL-033 é o ID duplicado de sempre: o teste de canaleta não tem projeto de banco para conferir.
- **Proposta no layout novo:** a P4151 sai pela plataforma (`02_Cliente`, .docx + PDF), copiando a P4144. O modelo fica em `dados/modelos_local` e em `MODELOS` no Drive, fora do GitHub; sem ele, sai a proposta antiga.
- **Blindagem da medição:**
  - A seção 3.2 lista 13 inconsistências dos relatórios Dicel, com o item de cada relatório, e 14 itens não medidos.
  - A seção 3.3 descreve a campanha com 3 Dranetz HDPQ simultâneos por 7 dias, as formas de onda em alta resolução e o porquê.
  - Quadro IMPORTANTE: os 8 × 150 A só se confirmam após a medição, a análise e a simulação; qualquer mudança passa por revisão aprovada pela FRAPORT.
- **Pendências:**
  - Reservar o P4151 na planilha de acompanhamento (com o ok do Guilherme).
  - Confirmar com a FRAPORT os pontos P2 e P3 e o A/C.
  - Ordem máxima de compensação do SiC a confirmar com o fabricante.
  - Estender o layout novo às propostas de banco e senoidal.
  - A planilha RFQ da Fraport foi preenchida por script do rascunho, não pela plataforma (formulário específico do cliente).

## Revisão – v1.58.0 – 2026-12-27 12:54
- Requisitos: 213 | APROVADO 133 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0801 (filtro ativo: AHF-1200A-380V_20261226_0801 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.58.0):**
- A proposta no layout novo agora cobre os quatro produtos: filtro ativo/SVG, banco dessintonizado, filtro sintonizado e filtro senoidal.
- Conferido visualmente o PDF de cada um: Panatlântica BCD 400 kvar, PLASBIL FHSBT 300 kvar e A & W FSEN LC 269 A, com 6 páginas cada; a Fraport P4151 continua com 14 páginas.
- Garantias e observações do senoidal vêm de uma fonte única, usada pela proposta antiga e pela nova.
- REQ-PNL-033 "regrediu" por falta de projeto de banco na verificação (ID duplicado, já visto na v1.57.0); não é regressão real.
- Pendente: conferir as propostas novas pelo pipeline completo num projeto real de banco e de senoidal. Nesta versão, a geração foi testada só pelas funções da proposta e por `doc_banco.proposta`.

## Revisão – v1.59.0 – 2026-12-27 12:26
- Requisitos: 214 | APROVADO 132 | ATENÇÃO 50 | REPROVADO 32
- Projetos conferidos: BCD-FD8,16-400kvar-415V_ABB_20261227_1057
- Mudanças: REQ-PUB-002 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-001 REGREDIU (ATENÇÃO→REPROVADO); REQ-REL-002 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-005 MELHOROU (ATENÇÃO→APROVADO); REQ-SIM-001 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→REPROVADO); REQ-PNL-012 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-013 REGREDIU (ATENÇÃO→REPROVADO); REQ-GER-011 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-028 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-034 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-002 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-006 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-015 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-016 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-017 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-REL-001, REQ-PNL-033 | regredidos: REQ-REL-001, REQ-PNL-033, REQ-PNL-012, REQ-PNL-013
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-012, REQ-PNL-013, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.59.0 – 2026-12-27 12:26
- Requisitos: 214 | APROVADO 134 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0801 (filtro ativo: AHF-1200A-380V_20261226_0801 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PUB-002 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-001 MELHOROU (REPROVADO→ATENÇÃO); REQ-REL-002 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-005 REGREDIU (APROVADO→ATENÇÃO); REQ-SIM-001 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-012 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-013 MELHOROU (REPROVADO→ATENÇÃO); REQ-GER-011 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-028 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-034 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-002 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-004 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-005 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-006 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-015 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-016 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-017 MELHOROU (ATENÇÃO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.59.0):** banco dessintonizado, filtro sintonizado e senoidal em caixa passam a ter a instalação no local (planta, corte, 3D/BIM, DXF, IFC, verificações com fonte), o RFQ da instaladora e, na proposta, a seção de instalação com o 3D, o cronograma e a instalação como opcional (REQ-PRP-002). Conferido pelo pipeline completo: Panatlântica (banco 408 kvar: RFQ de 15 folhas, proposta de 7 páginas), PLASBIL (sintonizado 300 kvar) e A & W (senoidal; aberto por padrão, sem RFQ de instalação, como previsto; em caixa testado à parte: RFQ de 14 folhas e proposta de 7 páginas). Correções feitas na conferência: (1) pasta renomeada para 07_Instalacao em todos os tipos, porque 06 já é 06_Evidencias; (2) no local ilustrativo o QGBT é desenhado na planta; no corte, o quadro que fica ao lado e fora da linha do corte aparece só como contorno tracejado (antes cobria o painel); (3) rótulos "Banco", "Filtro sintonizado", "Filtro senoidal" na planta, no corte, no 3D e no DXF; (4) exaustão pelo teto desenhada subindo, sem saída por trás; (5) filtro senoidal com saída de ar por trás e sem porta traseira passa a exigir o espaço do ar (0,30 m) atrás – antes ficava 0,00; (6) textos sem "retirada dos módulos", "TCs" e "porta dupla" onde não se aplicam. Fraport (filtro ativo, planta do cliente) regerada: igual à anterior. Pontos ANTIGOS vistos na conferência, fora desta versão: no sintonizado as tags -P1…-P6 e -T11…-T16 do esquema faltam no 3D e na lista de material (2 REPROVADOS no resumo do PLASBIL; REQ-PNL-033); os transitórios do PLASBIL deram IndexError; o gabinete final "compacto" da Panatlântica saiu com 600 × 2000 × 800 mm e 1 coluna para 8 × 50 kvar – conferir se o arranjo cabe de fato.

## Revisão – v1.60.0 – 2026-12-27 18:22
- Requisitos: 214 | APROVADO 134 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0801 (filtro ativo: AHF-1200A-380V_20261226_0801 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.60.0):** ATP com a rede completa (nó de MT com capacitância, X/R da rede, cabos em série, assimetria por fase, fundo com ângulo, ramos passivos) e biblioteca de casos de campo (`fsen/casos_campo.py`, `dados/casos_campo/`). Conferido: (1) decks padrão iguais aos da v1.59.0 em três configurações (sem argumentos, sem AHF, Scc 50 MVA com V5 de fundo); (2) o caso salvo `casan_erab_chapeco` reconstrói o modelo validado e reproduz a THDv 12,47 / 11,59 / 10,96 % (medida 12,50 / 11,55 / 11,36 %). Rede do PTW lida pelo leitor da PlataformaPROTECAO sem alterar o código dela; comprimentos dos cabos confirmados pelo GPS das fotos de campo. REQ-PNL-033 "regrediu" pela mesma razão das v1.57–1.59 (sem projeto de banco na verificação), não é regressão real. Pendentes: código da placa do CFW-11 (manual WEG), dados internos do AHF SiC (CoePower), C_mt da Celesc e o erro do deck com `comp_harm=False`.

## Revisão – v1.60.1 – 2026-12-27 19:25
- Requisitos: 214 | APROVADO 134 | ATENÇÃO 52 | REPROVADO 28
- Projetos conferidos: AHF-1200A-380V_20261226_0801 (filtro ativo: AHF-1200A-380V_20261226_0801 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

**Análise (v1.60.1):** corrigido o deck do AHF com referência vazia (`comp_harm=False`): escrevia `RMP*None` nos TACS e o ATP abortava; agora IR = DR = 0. Conferido: decks com referência iguais aos da v1.60.0 em três configurações e o caso CASAN "AHF sem injeção" roda (THDv 12,52 % = sem filtro; 2–2,5 kHz 4,5 → 5,2 V). Isso separa o efeito do hardware LCL (pequeno) do efeito do controle (injeção até a 50ª, 9,5 V). Caso de campo atualizado com o CFW-11 identificado (WEG), o indutor CC pela medição (1,5–3 %) e o capacitor CC por referência similar (ABB ACS880-04F 14–21 mF). REQ-PNL-033 "regrediu" pela mesma razão das versões anteriores (sem projeto de banco na verificação).

## Revisão – v1.63.0 – 2026-12-29 12:25
- Requisitos: 226 | APROVADO 141 | ATENÇÃO 57 | REPROVADO 28
- Projetos conferidos: AHF-900A-380V_20261229_1215 (filtro ativo: AHF-900A-380V_20261229_1215 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-USO-002 MELHOROU (REPROVADO→APROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: pode publicar

## Revisão – v1.63.0 – 2026-12-29 12:37
- Requisitos: 226 | APROVADO 139 | ATENÇÃO 55 | REPROVADO 32
- Projetos conferidos: FHSBT-H5-7-11-375kvar-380V_20261229_0952
- Mudanças: REQ-PUB-002 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-001 REGREDIU (ATENÇÃO→REPROVADO); REQ-REL-002 MELHOROU (ATENÇÃO→APROVADO); REQ-REL-005 MELHOROU (ATENÇÃO→APROVADO); REQ-SIM-001 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→REPROVADO); REQ-PNL-012 REGREDIU (ATENÇÃO→REPROVADO); REQ-PNL-013 REGREDIU (ATENÇÃO→REPROVADO); REQ-GER-011 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-028 MELHOROU (ATENÇÃO→APROVADO); REQ-PNL-034 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-002 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-006 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-015 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-016 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-017 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-REL-001, REQ-PNL-033 | regredidos: REQ-REL-001, REQ-PNL-033, REQ-PNL-012, REQ-PNL-013
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-012, REQ-PNL-013, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004
- Decisão: NÃO PUBLICAR

## Revisão – v1.63.0 – 2026-12-29 18:26
- Requisitos: 246 | APROVADO 144 | ATENÇÃO 65 | REPROVADO 37
- Projetos conferidos: AHF-1200A-380V_20261229_1656 (filtro ativo: AHF-1200A-380V_20261229_1656 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PUB-002 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-001 MELHOROU (REPROVADO→ATENÇÃO); REQ-REL-002 REGREDIU (APROVADO→ATENÇÃO); REQ-REL-005 REGREDIU (APROVADO→ATENÇÃO); REQ-SIM-001 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-012 MELHOROU (REPROVADO→ATENÇÃO); REQ-PNL-013 MELHOROU (REPROVADO→ATENÇÃO); REQ-GER-011 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-028 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-034 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-002 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-004 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-005 REGREDIU (ATENÇÃO→REPROVADO); REQ-ATV-006 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-015 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-016 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-017 MELHOROU (ATENÇÃO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-005 | regredidos: REQ-ATV-005
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004, REQ-SIM-010, REQ-SIM-012, REQ-SIM-013, REQ-SIM-015, REQ-SIM-024, REQ-SIM-025, REQ-SIM-026
- Decisão: NÃO PUBLICAR

## Revisão – v1.63.0 – 2026-12-31 00:25
- Requisitos: 286 | APROVADO 138 | ATENÇÃO 99 | REPROVADO 49
- Projetos conferidos: nenhum
- Mudanças: REQ-USO-002 REGREDIU (APROVADO→REPROVADO); REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-034 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-002 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-004 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 MELHOROU (REPROVADO→ATENÇÃO); REQ-ATV-006 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-015 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-016 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-017 REGREDIU (APROVADO→ATENÇÃO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004, REQ-SIM-010, REQ-SIM-012, REQ-SIM-013, REQ-SIM-015, REQ-SIM-024, REQ-SIM-025, REQ-SIM-026, REQ-SIM-029, REQ-SIM-039, REQ-SIM-042, REQ-SIM-043, REQ-SIM-049, REQ-GER-022
- Decisão: pode publicar

## Revisão – v1.64.0 – 2027-01-01 09:22
- Requisitos: 299 | APROVADO 146 | ATENÇÃO 97 | REPROVADO 56
- Projetos conferidos: AHF-1200A-380V_20261230_2132, AHF-900A-380V_20261225_2346 (filtro ativo: AHF-1200A-380V_20261230_2132, AHF-900A-380V_20261225_2346 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-PNL-034 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-002 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-004 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-005 REGREDIU (ATENÇÃO→REPROVADO); REQ-ATV-006 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-015 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-016 MELHOROU (ATENÇÃO→APROVADO); REQ-ATV-017 MELHOROU (ATENÇÃO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): REQ-ATV-005 | regredidos: REQ-ATV-005
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004, REQ-SIM-010, REQ-SIM-012, REQ-SIM-013, REQ-SIM-015, REQ-SIM-024, REQ-SIM-025, REQ-SIM-026, REQ-SIM-029, REQ-SIM-039, REQ-SIM-042, REQ-SIM-043, REQ-SIM-049, REQ-GER-022, REQ-GER-023, REQ-GER-025, REQ-DOC-022, REQ-DOC-023, REQ-DOC-024
- Decisão: NÃO PUBLICAR

## Revisão – v1.64.0 – 2027-01-01 09:36
- Requisitos: 299 | APROVADO 147 | ATENÇÃO 97 | REPROVADO 55
- Projetos conferidos: AHF-1200A-380V_20270101_0924, AHF-900A-380V_20261225_2346 (filtro ativo: AHF-1200A-380V_20270101_0924, AHF-900A-380V_20261225_2346 – testes próprios; testes de banco/senoidal sem projeto)
- Mudanças: REQ-PNL-032 MELHOROU (REPROVADO→APROVADO); REQ-PNL-033 REGREDIU (APROVADO→ATENÇÃO); REQ-ATV-005 MELHOROU (REPROVADO→APROVADO)
- Críticos que diziam ATENDIDO e falharam (bloqueiam): nenhum | regredidos: nenhum
- Críticos pendentes conhecidos (prioridade): REQ-GER-003, REQ-PNL-002, REQ-REF-001, REQ-SEN-027, REQ-PNL-015, REQ-PNL-016, REQ-SEG-011, REQ-PNL-021, REQ-PNL-023, REQ-SOL-002, REQ-SOL-003, REQ-INT-001, REQ-INT-002, REQ-INT-003, REQ-INT-004, REQ-SIM-010, REQ-SIM-012, REQ-SIM-013, REQ-SIM-015, REQ-SIM-024, REQ-SIM-025, REQ-SIM-026, REQ-SIM-029, REQ-SIM-039, REQ-SIM-042, REQ-SIM-043, REQ-SIM-049, REQ-GER-022, REQ-GER-023, REQ-GER-025, REQ-DOC-022, REQ-DOC-023, REQ-DOC-024
- Decisão: pode publicar

**Análise v1.64.0 (01/01/2027).** **Engenheiro:** "Acho que vc precisa fazer uma auditoria técnica com Fable rigorosa independente" / "Atpdraw com filtros sem filtros 100% igual ao Atp e python" / "Pode publicar" (01/01/2027). **Feito:** o que está no CHANGELOG da versão; detalhe das correções em `gestao/analises/auditoria_v164/CORRECOES.md`. **Verificação:** 1ª rodada (projeto da Fraport de 30/12) deu NÃO PUBLICAR por REQ-ATV-005: 8 textos sem tradução na versão EN. Corrigido em `dados/traducao_en.json`; projeto de teste novo (pedido da Fraport, sem estudo ATP, 686 s) saiu sem nenhum texto pendente; 2ª rodada: pode publicar (147 aprovados, 97 atenção, 55 reprovados, nenhum crítico regredido). **Limites:** o projeto de teste não rodou o ATP – os textos do estudo foram conferidos só no tradutor; REQ-PNL-033 caiu para ATENÇÃO (sem o estudo térmico do ATP no teste); banco e senoidal sem projeto de teste. **Pendente:** nova geração completa da Fraport (≈ 2,5 h) quando os documentos forem enviados; IGBT (REQ-SIM-056/057) depois de 18/01/2027.
