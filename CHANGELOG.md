# Registro de atualizações – Plataforma FSEN

## v1.64.0 – 01/01/2027 – Conferência entre motores de cálculo, ATPDraw com a rede completa, condução avançada e auditoria dos modelos
- **Auditoria técnica dos modelos (29–31/12/2026):** cinco frentes (tempo, frequência, filtro ativo/SVG, passivos e trava), com as correções na fonte. Registro em `gestao/analises/auditoria_v164/`.
- **Conferência entre motores de cálculo:** Python em frequência, OpenDSS e PTW gravado de um lado; ATP, ATPDraw e Python de transitórios (SineTransit) do outro. Fora do limite, a trava bloqueia; o selo sai nos relatórios. Com filtro e sem medição, o resultado sai como faixa.
- **ATPDraw:** toda rede de estudo sai também em ATPDraw, com símbolos clássicos, dados preenchidos em cada componente e os parâmetros do controle comentados; botão ATPDraw nas telas. CASAN e Fraport conferidas pelo F2 contra o ATP.
- **Rede sem equivalente:** cada transformador em paralelo em ramo próprio (modelo de transformador, não R-L), cada inversor em circuito separado até o motor; cabos por fase (CASAN: fase com número diferente de cabos).
- **Filtro ativo no ATP:** referência só vale convergida; módulos em paralelo; TC no lado da rede como padrão; passo de integração revisto; indutância em carga como parâmetro opcional (padrão 1,0). **Modelo IGBT ainda PARCIAL** – falta calibrar com a unidade de 150 A.
- **Medição e situação dos dados:** identificação da rede pela medição (com a PlataformaQEE), caminho próprio para caso sem medição (níveis de dados e faixa), tela Condução avançada e escolha da pasta onde gravar o estudo.
- **Fraport:** projeto refeito pela tela com as correções da revisão dos documentos; oito textos da versão em inglês que ficavam em português foram traduzidos.
- **Material de referência:** apostila "Harmônicas na prática" (39 p.) e artigo da CASAN, em `validacao/` – não fazem parte do programa dos colegas.
- **Limites desta versão:** projeto de teste gerado sem o estudo ATP (os textos do estudo foram conferidos direto no tradutor); banco e senoidal sem projeto de teste novo; REQ-PNL-033 (exaustão) ficou em ATENÇÃO por isso; SVG e conferência automática em projeto novo continuam em aberto (REQ-SIM-052).

## v1.63.0 – 29/12/2026 – Modelo completo do filtro ativo no ATP (3 fases 3 fios), com escolha na tela
- **Modelo do filtro ativo no estudo ATP (escolha na tela):** "referência calculada" (o de antes, continua sendo o padrão) ou "completo" – conversor de 3 níveis com chaves, barramento CC, filtro de saída e controle digital em MODELS (`fsen/atp_ahf_models.py`). Também disponível por alternativa nos estudos de rede.
- **3 fases 3 fios:** sem caminho de neutro e referência de corrente sem sequência zero. O modelo de 4 fios não existe.
- **3 níveis é o padrão para SiC e IGBT** (decisão do Guilherme). Fabricante sem topologia cadastrada caía em 2 níveis; agora usa 3 (PREMISSA). No SiC da CoePower continua PREMISSA até a confirmação do fabricante.
- **Correções do modelo completo durante a validação:** diodos de pré-carga com nó comum (perda falsa de ~100 kW); 3ª harmônica fora das ordens padrão (realimentava a oscilação do barramento CC dos inversores); malha de corrente comparando instantes diferentes (amplificava a faixa de 2 kHz).
- **Resultado (simulação, sem validação de campo):** CASAN, 6 × 150 A IGBT: THDv 3,5–3,6 %; Fraport, 8 × 150 A SiC: THDv 0,9–1,0 %, THDi 1,2 %. Fraport sem reator nos inversores: o filtro satura (1189 de 1200 A, precisaria de 1715 A) e a THDi fica em 20,6 %.
- **Limites:** filtro de saída, ganhos, capacitor CC e tempo morto são PREMISSA; perda das chaves não representada por inteiro (usar o catálogo); SVG, malha fechada e grupos intercalados não conferidos.
- **Inversores das cargas em circuitos separados** (retificador, barramento CC, ponte, cabo e motor de cada um), sem equivalente.

## v1.62.0 – 29/12/2026 – Trafos em ramos separados no ATP e filtro ativo com referência convergida (CASAN)
- **Transformadores sem equivalente:** os estudos de rede no ATP representam cada transformador em paralelo no seu próprio ramo (dispersão, capacitâncias e cabos). Os scripts de `validacao/casan_erab/` leem a rede do caso de campo (`dados/casos_campo/casan_erab_chapeco.yaml`), fonte única.
- **Filtro ativo com referência convergida:** a referência de corrente do AHF é refeita em 5 iterações carga ↔ filtro e a convergência do THDi fica gravada em cada resultado (`convergencia_THDi`). Com 1 iteração o caso CASAN dava 8,6 % de DTT; convergido dá 4,31–4,54 %.
- **Sensibilidade ao erro de fase do AHF (CASAN, compensação até a 50ª):** 2,9° na 50ª → 4,31–4,54 %; 11,5° → 5,00–5,26 %; 29° → 6,50–6,66 %; 60° não converge. Limitado à 13ª, 25ª ou 31ª fica em 7,2–8,1 %. O resultado até a 50ª é o limite superior de desempenho: o controle do modelo ainda é idealizado.
- **Todos os casos da CASAN refeitos** (passivos, amortecidos, híbridos, AHF, barramento CC e varredura do indutor/capacitor CC). Resultados anteriores guardados em pastas `_equivalente_v161`.
- **Novo `validacao/casan_erab/opcoes_casan.py`:** regenera as opções de filtro sintonizado com a DTT do ATP.
- **Artigo CASAN (PT e EN) regerado** com os números novos; seção do filtro ativo, resumo, limitações e conclusões reescritos.
- **Recomendação do sintonizado (`fsen/opcoes_sintonizado.py`):** exemplos da CASAN atualizados (só a 11ª ligada: V5 9,0 → 11,4 %; 5ª pura no ATP: 7,5 %).

- Nova conferência da medição (AHF e SVG): confere se P, V, I, FP e THDi do relatório fecham entre si (FP ≤ FPdesl/√(1+THDi²); P/(√3·V·I) dá o THDi máximo possível), compara com o multimedidor fixo do painel, aponta desequilíbrio com carga trifásica (TC/alicate errado), tensão fora, cargas medidas em dias diferentes e parte das cargas ligadas (multiplica para o pior caso).
- Compara medição × placa (lista de cargas com o tipo de conversor) e recomenda o caminho: medição, medição com o THDi corrigido ou placa. A tela mostra o resultado dos três caminhos; o engenheiro escolhe e a escolha vai para o memorial.
- A leitura por IA traz das fotos as placas/inversores (tipo de conversor e kW), a tela do medidor do painel e quantas cargas estavam ligadas; até 24 fotos vão para a IA, espalhadas pela sequência.
- ET do painel com a montagem pelo manual do fabricante (catálogo CoePower rev. 2026-12-20): medidas do módulo, placa frontal com recorte e fixação, cabo uma bitola acima, torque, TC (relação 1,2 ×, posição; com vários módulos e TC do lado da rede entra o 2º jogo de TC em oposição), cabo de sinal, IHM/RS485, endereços DIP, checklist antes de energizar e ensaios (dielétrico com os módulos desconectados). Lista de material com 21 itens. Nova escolha 'Posição dos TC'.
- Filtro de ar dos módulos: limpeza/troca mensal (manual CoePower).
- Caso real: Fraport POA – relatório com THDi 90 % e FP 0,96 (impossível juntos); pela placa e pela medição corrigida o AHF cai de 1.650 A para 900 A.
## v1.60.1 – 27/12/2026 – AHF ligado sem injeção no ATP e barramento CC do CFW-11 da CASAN
- **Correção `fsen/atp_ativo.py`:** com a referência do AHF vazia (AHF ligado sem compensar harmônicas e sem reativo, `comp_harm=False`) o deck escrevia `RMP*None` nos TACS e o ATP abortava. Agora a referência vale zero e o caso roda (só o filtro LCL e o chaveamento do módulo). Decks com referência continuam iguais.
- **Caso de campo CASAN:** CFW-11 identificado (CFW110720T4SZ, tamanho G, indutor CC interno, 2 kHz – brochura WEG 50019076); indutor CC identificado pela medição do inversor (1,5–3 %); capacitor CC com referência similar pública (ABB ACS880-04F: 14–21 mF); novo caso "AHF sem injeção" mostrando que a amplificação de 2–2,5 kHz vem do controle (injeção até a 50ª), não do LCL.
- **Novos scripts em `validacao/casan_erab/`:** `link_cc_varredura.py` (indutor × capacitor CC contra a medição), `diagrama_link_cc.py` (rede CA + barramento CC e malhas ressonantes) e `ahf_sem_injecao.py`.

## v1.60.0 – 27/12/2026 – ATP com a rede completa e biblioteca de casos de campo validados (CASAN)
- **`fsen/atp_ativo.py` – rede completa no ATP:** nó de MT opcional com capacitância da rede (`C_mt_nf`, `V_mt`, `R_mt_fator`), X/R da rede separado (`xr_rede`), cabos em série com o trafo (`serie_R`, `serie_L`), assimetria por fase (`fase_tr`), distorção de fundo com ângulo (`v_fundo` = [%, graus]) e ramos passivos sintonizados (`passivo` = kvar, h, q, n). Valores padrão neutros: os decks antigos saem iguais.
- **Novo `fsen/casos_campo.py` + `dados/casos_campo/`:** caso de campo validado salvo para reaproveitar (`listar`, `carregar`, `parecidos`, `rede`). Primeiro caso: CASAN ERAB Chapecó (2 × 1000 kVA, 3 × CFW-11 500 cv), com rede do PTW, Thévenin medido, calibração, passivo do ET-133 e AHF SiC.
- **Validação contra o Dranetz (DJ geral, 3 inversores):** THDv simulada 12,47 / 11,59 / 10,96 % × medida 12,50 / 11,55 / 11,36 %; I5 dentro de 5 %. Scripts e dados em `validacao/casan_erab/`; análise em `gestao/analises/2026-12-27_CASAN_ATP_validacao.md`.
- **Integração das plataformas:** medição lida pela PlataformaQEE (.ddbx), rede lida pelo leitor de PTW da PlataformaPROTECAO (só leitura) e simulação no ATP da plataforma de filtros.

## v1.59.0 – 27/12/2026 – Instalação no local e RFQ da instaladora para banco, sintonizado e senoidal
- **Instalação no local para todos os tipos de filtro:** o banco dessintonizado, o filtro sintonizado e o filtro senoidal em caixa também geram a pasta `07_Instalacao`, como o filtro ativo.
  - Conteúdo: planta, corte, modelo 3D/BIM, DXF, IFC e verificações com fonte (afastamentos IEC 60364-7-729, separação força × sinal IEC 60364-4-44, entrada dos cabos IEC 60364-5-52).
  - Novas funções `equipamento_banco` (medidas, perdas e ventilação do gabinete; cabo de entrada e disjuntor geral do banco) e `equipamento_senoidal` (caixa, perdas e cabo do estudo).
  - **Sem a planta do cliente:** o local é uma sala ILUSTRATIVA (`cfg_generico`), marcada como PREMISSA nos desenhos, nas verificações e nos textos. A posição e os comprimentos são confirmados na vistoria.
  - Dados do local no pedido: `instalacao` (banco) e `local_instalacao` (senoidal; o campo `instalacao` do senoidal continua sendo "abrigada"/"ao tempo").
- **Novo `fsen/rfq_instalacao_passivo.py`:** RFQ da instalação para a instaladora, no padrão do RFQ do filtro ativo, mais o e-mail.
  - Seções: escopo; local com planta, corte, 3D, rotas e verificações; equipamento; circuitos de força; sequência e desligamentos; ensaios; segurança e documentação; o que cotar.
  - Circuitos de força: cabo NBR 5410 com PE da tab. 58, disjuntor de saída na origem.
  - Banco: TC do controlador (cabo 2 × 2,5 mm² em eletroduto de aço, polaridade e fase de referência).
  - Senoidal: PTC do indutor, frequência de chaveamento fixa e cabo até o motor igual ao do estudo.
  - O filtro senoidal aberto vai dentro do painel do cliente e não tem RFQ de instalação.
- **Propostas de banco e senoidal:**
  - seção "Instalação no local" com o modelo 3D e os dados do alimentador;
  - cronograma por etapas;
  - instalação como item opcional ("a cotar" no senoidal, preço em branco no banco).
- **Rótulos do 3D e da planta** seguem o equipamento: painel do banco, caixa do filtro senoidal, porta traseira só quando existe, trás como "acesso" quando a exaustão é pelo teto.
- **Pasta da instalação renomeada para `07_Instalacao`** em todos os tipos, inclusive no filtro ativo: o número 06 já é da pasta `06_Evidencias` (maturidade). Projetos antigos continuam com a pasta antiga; a próxima rodada grava na nova.
## v1.58.0 – 27/12/2026 – Layout novo da proposta também para banco e senoidal
- **Banco dessintonizado e filtro sintonizado (`gerar_banco`):** a proposta sai no layout novo da Electric, com a capa destacando "BANCO / FILTRO PASSIVO".
  - Seções: resumo; sobre a Electric; solução (como funciona, dados de entrada do estudo, solução ofertada com estágios, capacitores, sintonia e reatores, e o quadro IMPORTANTE); escopo; premissas e exclusões; proposta comercial com preços em branco; cadastro e aceite.
  - No sintonizado entram também a TAG, o painel e os componentes.
- **Filtro senoidal (`gerar_senoidal`):** mesmo layout, com a capa destacando "FILTRO SENOIDAL".
  - Seções: resumo (objeto, inversor, motor, frequência de chaveamento); características garantidas; condições de aplicação no quadro IMPORTANTE; documentos; proposta comercial com os preços do orçamento e a outra forma de fornecimento (aberto × caixa) como opção; condições comerciais; cadastro e aceite.
  - As garantias, as observações e a descrição do item saíram de `documentos.proposta` para funções próprias (`linhas_garantidas`, `observacoes_proposta`, `descricao_fornecimento`). A proposta antiga e a nova usam a mesma fonte.
  - Números com vírgula decimal (ex.: "750,0 V"). Números de parâmetro do inversor e o NCM ficam como estão.
- **Partes comuns separadas** em `proposta_electric.py` (`_capa`, `_sobre`, `_fim`): a capa escolhe a solução destacada e o filtro ativo usa as mesmas funções. O texto da campanha de medição deixou de citar "chillers" e "QGBT" (termos da Fraport).
- **Campo `proposta`** também no pedido de banco e no de senoidal (número, revisão, A/C, itens, opcionais, condições). Sem número, o arquivo mantém o nome antigo; sem o modelo, sai a proposta antiga.
- O organizador de pastas reconhece o nome novo da proposta.
- Testado com Panatlântica (BCD 400 kvar), PLASBIL (FHSBT 300 kvar), A & W (FSEN LC 269 A) e de novo com a Fraport (P4151).
## v1.57.0 – 26/12/2026 – Proposta técnica e comercial no layout novo da Electric
- **Novo `fsen/proposta_electric.py`:** a proposta ao cliente do filtro ativo/SVG sai no layout novo da Electric. O modelo é a P4144 (PROELT, 15/12/2026); o código copia os elementos do modelo e troca só o texto.
  - Capa com o tipo de solução e o quadro de dados (cliente, A/C, proposta, data, validade). Rodapé com número, revisão, título e cliente.
  - Seções: resumo, sobre a Electric, diagnóstico e solução (antes × depois, solução ofertada, modelo 3D da instalação, quadro IMPORTANTE), escopo com equipe técnica, cronograma por etapas, premissas e exclusões (consumo de energia sempre explícito), proposta comercial (itens e opcionais, marcos de medição, condições), cadastro e aceite.
  - Preços em branco; PDF junto (Word ou LibreOffice).
- **Novo campo `proposta` no pedido:** número, revisão, A/C, referências, nota de escopo, itens com unidade e quantidade (os da planilha do cliente), opcionais, marcos, cabe ao cliente, não incluso, condições técnicas e de garantia, pagamento e seguros. Sem número, o arquivo mantém o nome antigo.
- **O modelo não vai ao GitHub** (tem dados bancários da empresa). Fica em `dados/modelos_local/` e em `PlataformaFILTROS\MODELOS` no Drive. Sem o modelo, sai a proposta antiga.
- **Fraport:** P4151, só o Aeroporto de Porto Alegre. Itens 3.1–3.8 e 4.1–4.3 da planilha RFQ deles, opcionais (chassis NT10 e reator de linha) e marcos M1–M6. Respostas aos questionamentos aplicadas: consumo não garantido, relatórios trimestrais, janela das 22 h às 4 h e seguros a alinhar com suprimentos. Condições técnicas declaradas: impedância de entrada dos inversores ≥ 3 %, medição da Etapa 2 antes da compra, TDD no limite com o residual típico do fabricante e tempo de resposta de 10 ms.

- **Medições existentes e nova campanha na proposta** (pedido do Guilherme: "preciso me blindar nessa parte"):
  - Seção "Medições existentes – não utilizadas": tabela com cada constatação nos relatórios do cliente e por que ela invalida a medição, mais a lista do que não foi medido. Dados no pedido (`proposta.medicoes_existentes`).
  - Seção "Nova campanha de medição, análise e simulação" (`proposta.campanha`: instrumento, quantidade, dias e pontos). Explica como as medições são feitas (IEC 61000-4-30 classe A, IEC 61000-4-7, IEC 61000-4-15, IEEE 1459) e como são analisadas (IEEE 519-2022 §5 e tab. 2, PRODIST Mód. 8, nova simulação ATP).
  - Subseção sobre as formas de onda em alta resolução e o porquê: modelo real da carga, ângulo de fase das harmônicas, validação do modelo, notching e alta frequência, degraus de carga, fundo de tensão.
  - Quadro IMPORTANTE: a solução é um pré-dimensionamento e só é confirmada após a medição e a simulação; qualquer mudança passa por revisão técnica e comercial aprovada pelo cliente.
- **Fraport:**
  - 13 inconsistências nos 6 relatórios da Dicel (12/2025) e 14 itens não medidos.
  - Campanha com 3 Dranetz HDPQ simultâneos por 7 dias (QGBT da CAG e dois chillers).
  - Planilha RFQ da Fraport preenchida para POA: dados do proponente e Dados Técnicos; preços em branco; Fortaleza "não ofertado".
## v1.56.1 – 26/12/2026 – Instalação em BIM (padrão de catálogo), opção A/B de saída do QGBT, PE do ramal e portas
- **Novo `fsen/instalacao_bim.py`: modelo construtivo da instalação**, uma só geometria para o 3D, a planta, o DXF e o IFC. Vale para todos os tipos de filtro.
  - Leito em escada (longarinas + travessas a cada 0,3 m), um por alimentador, largura e altura comerciais pelo Ø real dos cabos. Curvas com raio ≥ 12 × Ø do cabo (PREMISSA, catálogo do cabo).
  - Trifólios com o PE encostado.
  - Suportes a cada ≤ 1,5 m e a 0,3 m de cada curva (PREMISSA, catálogo do leito, IEC 61537): perfilado na parede, na canaleta; tirante Ø 3/8" + trapézio, no leito aéreo.
  - Jumper de 16 mm² nas emendas (PREMISSA).
  - Eletroduto de aço 1" dos TCs, na parede da canaleta ou no trapézio, ao lado dos leitos.
  - Vistas no padrão de catálogo/Revit: fundo branco, axonometria, sala recortada, arestas e rótulos com chamada (LEITO W × H, EL.). São quatro: geral, detalhe da canaleta sem tampas, planta superior e corredor com as portas do QGBT e do filtro abertas a 90°.
  - Corte B-B da canaleta com cotas.
- **Saída dos cabos do QGBT a confirmar** (`saida_cabos: "confirmar"`): a RFQ traz a opção A (por baixo, canaleta) e a opção B (por cima, leito aéreo, descida ao lado do painel e entrada pela base). Os cabos são dimensionados e comprados pelo maior comprimento. Verificação ATENÇÃO até a vistoria.
- **Entrada dos cabos unipolares pela base, em placa de alumínio**, com fases e PE do circuito juntos (IEC 60364-5-52 §521.5).
- **TCs:** a separação da força em eletroduto de aço passa a citar a tab. 444.1 da IEC 60364-4-44 (0 mm). A distância real ao cabo de força entra na verificação.
- **Portas:** com o painel de frente para o QGBT, o corredor tem que caber a porta do painel e a do QGBT abertas ao mesmo tempo (IEC 60364-7-729 §729.513.2). Porta traseira dupla de 2 folhas com dobradiças como padrão; a porta única de 800 mm deixava só 0,15 m livres.
- **PE do ramal do módulo** pelo cálculo adiabático (IEC 60364-5-54 §543.1.2), nunca abaixo da tab. 54.2. Vale na memória elétrica, no EPLAN (-W22) e no executivo.
- **Fraport:**
  - Painel com frente a 1,60 m do QGBT e traseira a 0,85 m da parede.
  - Opção A: −QF1 ≈ 7,7 m e −QF2 ≈ 8,5 m. Opção B: ≈ 9,4 m e 9,8 m. TCs ≈ 12,2 m.
  - PE do ramal: 50 mm².
## v1.56.0 – 26/12/2026 – Localização do painel e rotas de instalação (2D, 3D, BIM)
A RFQ de instalação passa a mostrar onde o painel fica no local e por onde passam os cabos, desenhado sobre a planta do cliente (REQ-ATV-038). Vale para todos os tipos de filtro; a Fraport (AHF) é o piloto.
- **Novo `fsen/instalacao_local.py` e `dados/instalacao_regras.yaml`.** Entrada é o campo `instalacao` do pedido: planta do cliente (escala e origem), área livre, equipamentos existentes, QGBT com saídas e TCs, canaleta existente.
  - Posição escolhida pela plataforma entre todas as que cabem na área livre: atende aos afastamentos e dá o menor cabo + obra civil nova.
  - Afastamentos com fonte: frente 1,0 m e trás 0,7 m com porta traseira, ou 0,3 m só para o ar (IEC 60364-7-729 §729.513.2). Corredor do QGBT mantido livre; com o painel de frente para o QGBT, porta aberta + 700 mm. O ar quente atrás fica ≤ 2 m/s (PREMISSA).
  - Rotas: força com o PE junto, na mesma rota; TCs e comunicação em eletroduto de aço a ≥ 200 mm da força (IEC 60364-4-44 §444.6.2). A rota aérea, que exigiria abrir o QGBT existente, entra só como alternativa.
  - Os comprimentos medidos voltam ao cálculo do cabo (`dist_qgbt_m`, `dist_tc_m`), marcados "medido na planta – confirmar na vistoria".
  - Saídas: planta A3 sobre o desenho do cliente, planta ampliada para a RFQ, corte com a circulação do ar, vista 3D, foto anotada (fotomontagem em escala só com 4 pontos medidos na vistoria), DXF em camadas e IFC4.
- **RFQ de instalação, seção 3:** subseções 3.1 a 3.4 com os desenhos, a tabela de rotas e comprimentos e as verificações com fonte.
- **Uma só frase de afastamentos** (`texto_afastamentos`) em todos os documentos. Saem os "1000/800/500 mm" que não tinham fonte.
- **Correções da CASAN** (estação climática sem tabela ASHRAE; texto da Isc/IL sem faixa de incerteza) e 30 traduções EN.
- **Fraport:** painel de frente para o QGBT, 1,50 m de corredor, 0,95 m até a parede. Alimentadores −QF1 ≈ 7,6 m e −QF2 ≈ 8,4 m (eram 20 m de PREMISSA); TCs ≈ 12,1 m; ≈ 2,2 m de canaleta nova (ATENÇÃO, obra civil).
  - Com o cabo mais curto, o Ik1 no barramento sobe e o PE de 35 mm² do ramal do módulo fica ATENÇÃO: pede 50 mm² ou geral limitador.

## v1.55.0 – 25/12/2026 – Pendências do AHF/SVG fechadas com fontes publicadas
Dados que dependiam de terceiros, agora tirados de normas e catálogos públicos. Cada valor tem a fonte citada; o que é aproximação continua marcado como PREMISSA:
- **Disjuntor de referência** (`dados/disjuntores_referencia.yaml`, catálogo Schneider Compact NS 2011): prova que existe no mercado um disjuntor que cumpre o requisito. Não define a marca.
  - Curto no ramal do módulo: curva de energia limitada (pág. E-4). O NS800H deixa passar ≈ 51 MA²s em 43,2 kA, e o ramal de 70 mm² suporta 100 MA²s, então o item passa a OK. O I²t máximo vira requisito de compra do geral (memória, RFQ da montadora e folha do barramento).
  - Instantâneo Micrologic com tempo máximo de interrupção de 50 ms (pág. A-9): confirma os 50 ms usados.
  - Alimentação por cima ou por baixo sem redução de desempenho (pág. B-3): a premissa da alimentação reversa vira requisito de compra.
  - NS800 N/L com 800 A até 70 °C (pág. B-8), citado no item do geral a 52 °C.
- **IEC 60076-5:2006:**
  - Tab. 1: 6 % é a impedância mínima reconhecida para trafos de 1251–2500 kVA.
  - Tab. 2 (§3.2.2.4): rede de 500 MVA quando a Scc não é informada (Um 7,2–24 kV).
  - Classe da IEEE 519: a plataforma calcula a faixa de Isc/IL com Z ±10 % (IEC 60076-1) e a rede entre barramento infinito e a Scc da tab. 2. Quando o projeto atende a classe mais severa dessa faixa, a conclusão é robusta e o item passa a OK.
- **Redução de temperatura dos módulos SiC** (CoePower E-AHF/E-SVG): PREMISSA de mercado de 3 %/K acima de 40 °C (até 55 °C), a maior entre quatro fabricantes similares. Os outros declaram 2 %/K, e as fontes ficam só em comentário do catálogo.
  - Sala abrigada, ar na frente dos módulos e faixa anual passam a ser verificados pela capacidade com redução, contra a corrente com margem: Fraport tem 1053 A a 44 °C, para 979 A necessários.
  - A curva do fabricante continua pedida no RFQ.
- **Catálogo do Drive:** o loader escolhe a revisão mais nova; COEPOWER.yaml passa a "2026-12-25b" e é copiado para CATALOGO_ATIVOS.
## v1.54.0 – 25/12/2026 – Banca técnica independente do AHF/SVG (6 áreas) e correções na fonte
Seis revisores independentes refizeram os cálculos do zero e compararam com normas e literatura. Pareceres em gestao/analises/BANCA_AHF_2026-12-25.md e banca_2026-12-25/. Correções que valem para toda a plataforma:
- **Harmônicos (IEEE 519):**
  - Isc/IL a menos de 10 % de uma fronteira da tab. 2 → classe mais severa, com o motivo escrito; Scc finita lida também no ATP; PCC declarado; ATENÇÃO para carga do PCC fora de IL.
  - "Depois" = desempenho previsto com o instalado (residual realista, 5 % típico do fabricante, NÃO garantido); a corrente para a meta fica separada (não é previsão).
  - Soma de cargas iguais independe de qtd; pico por módulo; tempo de resposta × TR sempre conferido; THDv com individual ≤ 5 %; derating único.
- **ATP:**
  - Margem aplicada na sugestão (N+1 só se N−1 módulos ≥ I × margem; mostra a leitura alternativa).
  - "AHF ideal" rotulado + caso de projeto com residual realista.
  - Casos P0 (sem reator), Rh (fundo de rede) e Rz (Z −10 %) automáticos.
  - Janela de 50 ms síncrona e eficaz por banda; sensibilidade de L1 0,1×–1×; "robusto" só dentro da faixa variada.
- **Curto e arco:**
  - I²t = Ik²(m+n)t (componente contínua) em cabo, PE, ramal e barra; curto no alimentador sem dividir pelos paralelos (§434.4).
  - Um tempo só para o disjuntor do QGBT (cabo, PE e arco).
  - Arco IEEE 1584-2018 em VCB, VCBB e HCB com o pior caso e a fronteira de arco na etiqueta; Ii pelo Ibf mínimo; referências corrigidas (NR-10 não define 455 mm nem 1,2 cal/cm²).
  - IEC 60865-1 completa (κ local, k12, fc/VF, apoio, ligação H1 com apoio a ≤ 100 mm do borne, regime elástico, Cu-ETP R240).
  - §10.11 = verificação de projeto PENDENTE quando Icc > 10 kA.
- **Cabos e proteção:**
  - kh com efeito de proximidade (IEC 60287-1-1); FCA de leito 0,87 / bandeja 0,88; X a 60 Hz; queda harmônica.
  - Contatos indiretos TN com Ik1 mínimo → Ii máximo do disjuntor do QGBT na RFQ de instalação.
  - Ramal do módulo pela tabela do manual do fabricante + uma bitola (recomendação do manual): 70 mm², PE 35 mm² (decisão do engenheiro); o cálculo pelo borne a 70 °C só vale sem dado do fabricante.
- **Térmico:**
  - Barra Cu NUA pela DIN 43671 com k2 e ar da câmara traseira (antes 820 A sem fonte, zona +5 K).
  - Desvio ASHRAE corrigido (a coluna lida era a TBU mínima); sensibilidade da sala.
  - §10.10 = verificação de projeto PENDENTE (ventilação forçada: ensaio ou projeto de referência), RDF 1,0.
- **Construção:**
  - Portas com furo quadrado de 10 mm (≤ 12 mm, IP2X), área livre pela geometria real; intertravamento da porta traseira; placas também na porta traseira.
  - Raio de curvatura do alimentador → alimentação reversa do geral quando não cabe por cima (PREMISSA).
  - Suportes especificados por Ipk/passo/vão/CTI; arruela cônica DIN 6796; placa com Uimp pelo menor componente, RDF, Forma 1 e EMC A; blindagem e terminação RS485 coerentes; RFQ da montadora com as verificações de projeto exigidas.
- **Consolidado:** tabela com título de célula única ocupa a largura toda (LayoutError).
## v1.53.4 – 25/12/2026 – Pendências do executivo e auditoria independente (montadora e instaladora)
- Executivo: nova folha "Anteparos IP2X dos barramentos e barreira entre os gerais", com a planta 1:5 cotada (barras, suportes, anteparo atrás de cada barramento com fundo e abas, barreira 4 mm entre as ligações H1 de -Q01 e -Q02). Material e espessura são PREMISSA. O passo 10 da sequência aponta para essa folha.
- Barramento direito a 80 mm da porta traseira (antes 62), para caber o anteparo (8 mm de ar + 3 mm). Os ramais da metade direita passam na frente dele. Nova verificação "Anteparo IP2X" no 3D.
- As barras verticais terminam logo acima da última derivação (a D ia até 1965 mm com a derivação mais alta a 1487 mm).
- Régua de bornes com a coluna "Fio" preenchida. Lista de conexões -Q0x → -W como "barra Cu (executivo H1)".
- Auditoria independente:
  - suportes isolantes por barramento (E 11 + D 8 = 19, antes 22);
  - tampa IP2X nas ligações H1;
  - placa de passagem de alumínio obrigatória;
  - polaridade dos TC retirada do escopo da montadora (fica no comissionamento);
  - aterramento do S2 só no QGBT, incluído na RFQ da instaladora;
  - PONTO DE ESPERA do comprimento do alimentador (curto no painel e etiqueta de arco);
  - PE das massas sem fio em dobro, porta e estrutura iguais ao executivo (cordoalha à estrutura);
  - direção de chegada do cabo na derivação por barramento;
  - vazão das portas marcada como PREMISSA;
  - correspondência dos nomes de borne RS485/CAN no esquema;
  - termos em inglês trocados (autocravante, cabeça aberta);
  - textos truncados encurtados.
- Fica para depois: altura da IHM (≈ 2,1 m, acima do §8.5.5 da NBR IEC 61439-1 para manobra), já registrada no REQ-PNL-036.
## v1.53.3 – 25/12/2026 – IHM fixa na porta, como no padrão do fabricante dos módulos
- IHM 7" volta a ser FIXA, embutida na porta de cima (REQ-PNL-036, decisão do engenheiro): a móvel com ímã e cabo espiralado, publicada na v1.53.2, foi descartada (desgaste do cabo e do conector, fora do padrão do fabricante). Recorte de 192 × 138 mm tirado do desenho do gabinete 800 × 800 × 2200 V1.1 do fabricante (antes 200 × 130 mm, PREMISSA). A altura no rack vertical com 8 módulos (≈ 2,1 m) fica para revisar depois.

## v1.53.2 – 25/12/2026 – Projeto executivo de montagem do filtro ativo
- Novo: Projeto_Executivo_Montagem_<cod>.pdf + Executivo_Listas_<cod>.xlsx na pasta da montadora (REQ-PNL-035). Barras com comprimento de corte e furação cotada da ponta de baixo, cada derivação com face, ferragem e torque, suportes nas alturas exatas, cabos de força/PE com comprimento de corte da rota do 3D, fiação DE/PARA do esquema com comprimento pela rota, aterramento, sequência de montagem com pontos de espera (H) e verificação (W), ensaios de rotina NBR IEC 61439 cap. 11 com critérios, placa de identificação e lista de material com código; desenhos anexados com índice único. Duas auditorias independentes "como montador" (40 + 25 achados) corrigidas na fonte.
- Barramento vertical: a derivação aparafusada M10 não cabia entre fases a 30 mm (< 8 mm de isolação, IEC 61439-1 tab. 1). Agora fases a 35 mm e, por decisão do engenheiro, derivação com pino M8 × 25 prensado de cabeça embutida + terminal furo M8 + porca flangeada serrilhada DIN 6923, 20 N·m (ponta do pino a 15 mm → 10 mm de ar ≥ 8 mm; pino prensado na bancada; protótipo como ponto de espera H2); as 2 derivações do mesmo vão desniveladas 35 mm; suportes fora das derivações, o de baixo acima das uniões ao geral e o de cima com 25 mm de barra acima; vão entre suportes 200 mm (IEC 60865-1, σ 222 ≤ 270 N/mm²).
- IHM do rack vertical MÓVEL, na frente (REQ-PNL-036, decisão do engenheiro): caixa de sobrepor com base magnética guardada na parte lisa de cima da porta, presa na porta na altura de leitura (≈ 1,6 m) ou usada na mão; cabo espiralado ultraflexível blindado (PUR, classe 6, 4 pares) com plugue M12 8 polos na tomada M12 blindada da porta (-X?7 no esquema, com pinagem). A porta da frente é perfurada na altura toda dos módulos e a parte lisa ficava acima de 2 m.
- Curto no dimensionamento (REQ-ATV-037): eliminação no instantâneo do disjuntor a montante e do geral do painel, 50 ms por padrão (IEEE 1584), sempre a avaliar com o disjuntor real; PE pelo cálculo adiabático (IEC 60364-5-54 §543.1.2). Fraport: PE do alimentador de 240 para 95 mm²; a RFQ da instaladora exige o ajuste do disjuntor do QGBT (instantâneo ativo, curto retardado desligado) como ponto de espera.
- Esquema: porta 2 (RS485-2) da IHM ligada aos bornes -X14 (antes a régua apontava a porta 1); ramais e geral → barramento passam a ser da montadora; fios de TC como medição; cabo de comunicação com 2 pares trançados e blindagem geral.
- Lista de material: somas reais das barras verticais, das ligações ao geral (item próprio), dos cabos 70/35 mm², terminais lado barra/lado módulo, pinos e ferragens.
- Traduções EN com números fixos normalizadas (124): o RFQ ao fabricante ainda mostrava PE 240 mm².

## v1.53.1 – 24/12/2026 – RFQs do filtro ativo (fabricante, montadora, instaladora) auditadas e coerentes
- 5 auditorias independentes das 3 RFQs da Fraport (8 × AHF 150 A SiC): todos os achados críticos e importantes corrigidos na fonte.
- Painel: 1 gabinete com 2 alimentadores (-Q01/-Q02 embaixo, manoplas na porta inferior, IHM na porta superior), barramento vertical na faixa REAL por dentro das colunas, vão entre isoladores escolhido pela IEC 60865-1 com margem de 10 % (critério Electric), comprimento de barra e suportes tirados do desenho; desenho geral, 2D (PDF e DXF cotados, corte do barramento), 3D e ET do mesmo modelo.
- Elétrico: cabos, gerais e barramento verificados no ar do ano extremo (47 °C); TC só no módulo mestre (SiC), Ith/Idyn arredondados para cima; opção de alimentador sem proteção de sobrecarga (IEC 60364-4-43 §433.3.1 b) – Iz ≥ IB, um leito por alimentador, PREMISSA até a confirmação do fabricante (pergunta B4) e cabo opcional na RFQ da instaladora (REQ-ATV-036).
- Esquema: CAN e RS485 condutor a condutor com terminações, -X16, Ir/Ii dos gerais, DE/PARA interno × externo, placas de arco e de duas alimentações, índice completo.
- RFQ da montadora/instaladora sem identificação do fabricante dos módulos (texto, fontes e metadados); RFQ ao fabricante sem dados internos do cliente, com esquema anexo e tabela de normas igual às usadas nos cálculos.
- Tradução EN: 39 modelos com número fixo corrigidos; vírgula decimal PT sem afetar tags, normas, fios e classe 8.8.

## v1.53.0 – 24/12/2026 – ATP do filtro ativo (SiC e IGBT) mais real e conferido
- Controle digital do AHF/SVG: amostragem com retenção (2 × fs) e atraso compensado com erro residual calibrado pela eficiência declarada na 50ª (PREMISSA).
- Topologia por tecnologia lida do catálogo do fabricante: CoePower IGBT 3 níveis NPC (brochura, catálogo do site, manual do SVG §13.3); SiC Edge 3 níveis NPC (mesma plataforma – confirmação pedida na B5). Modulação PD-PWM; portadoras intercaladas opcionais.
- Caso de comparação automático com a linha IGBT do mesmo fabricante (20 kHz, 3 níveis NPC) quando o módulo escolhido é SiC.
- SVG simulado pela corrente reativa da carga; AHF pelas harmônicas (e reativo se corrigir FP).
- Rede em alta frequência: cabos em π com efeito pelicular (IEC 60287-1-1), alimentador real do painel do filtro, capacitância à terra e série do trafo.
- Conferência do modelo: varredura de impedância no ATP × cálculo analítico (desvio máx. 1,0 %), sensibilidade das premissas desconhecidas (robusto) e reprodução de caso publicado (Energies 18(3):556, 2025).
- Corrigido: comprimento do cabo dos inversores (era usada a distância do filtro).

## v1.52.1 – 24/12/2026 – preços de cotação fora do código publicado
- Preços de cotação dos fabricantes de filtro ativo (módulos, IHM, gabinete, propostas de terceiros) saem dos catálogos e do CHANGELOG e passam para CATALOGO_ATIVOS/_PRECOS.yaml (Drive) ou dados/precos_local.yaml (PC), fora do GitHub (.gitignore). O catálogo junta os preços ao carregar: a comparação de custo não muda.

## v1.52.0 – 24/12/2026 – 2 alimentadores por gabinete, fornecedor oculto e RFQs revisados
- **2 alimentadores no mesmo gabinete (AHF e SVG, padrão vertical)**: opção "Alimentadores por gabinete" = 2 – metade dos módulos em cada disjuntor geral (embaixo, lado a lado), um barramento vertical traseiro por geral com barreira, um alimentador do QGBT por geral; curto, cabo e QGBT conferidos por alimentador; 3D, esquema, unifilar e RFQs com intertravamento das 2 manoplas (porta só abre com as duas em OFF), tampa IP2X e placa "DUAS ALIMENTAÇÕES". PREMISSA do engenheiro: um geral aberto para o filtro inteiro, sem contato nem comando do QGBT; monitoração só pela IHM (Modbus RTU/TCP, bornes RS485 + RJ45; gateway cotado à parte na instalação).
- **Fornecedor do módulo oculto** nos documentos da montadora e da instaladora (desenhos, esquema, listas, ET, RFQs): módulo "AHF 150 A / SVG 100 kvar", fornecimento Electric; nenhum fabricante de filtro citado. Os documentos ao fabricante continuam com o nome real.
- **RFQ ao fabricante**: perguntas em parte A (só o necessário para cotar) e parte B (projeto executivo, quando for conveniente); tom de parceria (sem "entenderemos que", sem carimbo; garantia como pedido de recomendação); SiC com TC só no mestre, CAN, 40 kHz e manual do SiC; gabinetes físicos; nenhum texto em português no EN.
- **RFQ da montadora**: lista de material para orçamento com quantidades da geometria e da memória de cálculo (barra em m e kg, isoladores pelo vão e pela força de curto, barreira, ramais, terminais, PE pela IEC 61439-1 tab. 5) e referência de mercado; montagem por arranjo (geral embaixo/em cima, 2 alimentadores) e por tecnologia (SiC sem dados do manual IGBT); sem contatos secos sem comando externo.
- **Estudo ATP**: chaveamento do módulo escolhido (SiC 40 kHz); a topologia de 3 níveis deixou de ser afirmada sem fonte (2 níveis = PREMISSA do lado da segurança). Base para a revisão do modelo: gestao/analises/2026-12-24_ATP_SiC_AHF_literatura.md.

## v1.51.0 – 24/12/2026 – módulos SiC (padrão) e IGBT como 2ª opção
- **SiC MOSFET é o padrão** para AHF e SVG; IGBT fica como 2ª opção (campo "Tecnologia dos módulos": auto/SiC/IGBT). Sem SiC na tensão pedida, a plataforma usa IGBT e avisa.
- **CoePower série Edge (SiC)**: E-AHF 100/150 A e E-SVG 75/100 kvar (nome do SVG por analogia – conferir), 576,5 × 522 × 104,5 mm, 28 kg, perdas 1,5 % (fabricante), 40 kHz, 100 % até 40 °C (PREMISSA) e operação até 55 °C, CAN em paralelo com TC só no módulo mestre, TC 1 A ou 5 A. Fontes: comparativo e brochura CoePower de 24/12/2026. Preços da cotação em arquivo local (fora do GitHub).
- **Sinexcel Ultra (P5) marcada como SiC**, com medidas dos SVG 30/50/100 kvar e o novo SVG 200 kvar (ficha Ultra SVG). A linha IGBT da Sinexcel (única com 690 V) ainda não está no catálogo.
- **Gabinete 800 × 800 para o SiC**: sem desenho de rack, o módulo usa o gabinete declarado pelo fabricante (CoePower: mais de 8 módulos em 800 × 800 × 2200); as folgas ficam com o espaço que sobra (ATENÇÃO até o desenho de rack).
- **Esquema com SiC**: laço do TC só no módulo mestre, barramento CAN entre todos os módulos (inclusive entre gabinetes), cabo CAN entre gabinetes; descrição do módulo com a tecnologia. O ponto térmico de campo (medido no IGBT) não vale para o SiC.
- **Documentos**: textos térmicos com "SiC MOSFET" ou "IGBT" conforme o módulo; 5 perguntas do SiC ao fabricante (CAN/IHM, módulos por gabinete e desenho de rack, curva 0–55 °C, 3P3W por software, referências).
- **Base técnica**: gestao/analises/2026-12-24_SiC_x_IGBT_AHF_SVG.md e 2026-12-24_Sinexcel_SiC.md (SiC × IGBT, fabricantes, normas, onde o IGBT ainda é melhor).

## v1.50.1 – 24/12/2026 – clima de Chapecó e ano típico no comparador
- **Clima de Chapecó – SC** (ano típico TMYx 2011-2025, estação 838830, climate.onebuilding.org) em dados/clima, para a análise anual da CASAN ERAB São José.
- **Leitura do .stat sem tabela ASHRAE**: estações cujo .stat traz só as estatísticas do próprio arquivo (sem a tabela do ASHRAE Handbook, caso de Chapecó) agora são lidas (TBS 0,4/1/2 %, mínima 99,6/99 %, amplitude) e marcadas como "calculado só do ano típico", sem extremos de retorno; o relatório do filtro ativo cita a fonte certa.
- **Relatório do comparador – ano típico**: diz o arquivo de clima, os dados de projeto e a fonte, a sala (com PREMISSA quando não há dados da sala) e a carga. CASAN: AHF 5 × 150 A sem limitação em nenhuma hora do ano (sala ventilada, ar externo + 5 °C – PREMISSA); com um módulo em falha, 96 % de cobertura em 15 h; capacitores na categoria D (IEC 60831-1) atendem.

## v1.50.0 – 24/12/2026 – filtro ativo: 3 RFQs padrão, painel sem comando externo, IHM por gabinete; comparador de soluções
- **3 RFQs padrão para AHF/SVG**: fabricante (só módulos + IHM, EN/PT, REQ-ATV-022), montadora (painel em fábrica + TAF, seguindo a ET do cliente, REQ-ATV-023) e instalação turnkey no local (posicionamento, cabos de força e de TC, leitos, TCs, disjuntores do QGBT, ensaios, segurança, REQ-ATV-024) – todos no padrão RTM-QEE, com sumário e anexos com marcadores. Requisitos da ET do cliente separados por destino (montadora / instalação).
- **Painel rack sem comando externo (REQ-ATV-025)**: "Não precisa de tp nem dps nem resistência, pode usar isso como padrão para todos". Por gabinete só disjuntor geral com manopla, barramento, ramais, bornes de TC e RS485 e a IHM com 24 Vcc de um módulo; sem transformador de comando, emergência, bobina de mínima, sinaleiros, termostato, DPS, resistência, iluminação, exaustor e neutro. Opção comando_externo para o arranjo antigo. Esquema, lista, memória, 3D, ET e documento mestre.
- **Medidor de qualidade de energia fixo (REQ-ATV-026)**: quando a ET pede, o RFQ da instalação inclui analisador classe A IEC 61000-4-30 na entrada do QGBT, junto ao disjuntor geral do trafo, com TCs próprios 0,5S, integração à supervisão e instalação antes de ligar o filtro (antes × depois). 3D com a manopla rotativa externa do geral e puxadores nas portas da frente.
- **IHM por gabinete e módulos por gabinete (REQ-ATV-027)**: cada IHM comanda os módulos do seu gabinete (RS485-1, até 8 por IHM CoePower / 16 Sinexcel); o supervisório lê todas as IHMs pela RS485-2 ou Ethernet (manual AHF V1.5.3 pág. 102/149/267-268). Máximo por gabinete com as fontes cruzadas (catálogo 750 A, cotação, desenho do gabinete V1.1 com 4 posições) e ATENÇÃO acima das posições do desenho; perguntas ao fabricante.
- **Comparador de soluções (REQ-SOL-001, parcial)**: análise anual com um módulo em falha (N−1) e novo relatório RTM-QEE (fsen/relatorio_comparador.py): dados, rodada técnica com todas as opções, ano típico, técnico-financeiro só com preços com fonte, comparação com a solução de referência (estudo manual) e conclusão. CASAN ERAB São José: AHF 5 × 150 A atende (THDv 2,6 %, TDD 4,4 %); o sintonizado 4,8ª do estudo manual não atende a TDD 5 % da IEEE 519-2022 com a calibração pela medição. Falta a tela.

## v1.49.11 – 22/12/2026 – filtro ativo: PDF ao fabricante enxuto + aprovação do nosso painel
- **PDF único ao fabricante (REQ-ATV-017)**: "Grande, o comando não precisa, pois será nosso, tem que reduzir" + "3D é importante pois preciso do ok deles do painel que vou montar" + "não vou usar o painel deles". Sai do PDF o que é só do nosso painel: esquema elétrico (comando, fiação) e etiquetas; ficam cálculos, unifilar, vistas, montagem 2D cotada, 3D e estudo ATP (Fraport: 80 → 48 págs.). A parte A pede ao fabricante APROVAR o painel que montamos no Brasil (arranjo em rack, espaçamentos, ar, disjuntor por módulo, TC, comunicação) para manter a garantia, e lista o que não foi incluído.
- Rodapé da montagem 2D em inglês (saía misturado: 'Gerado of the mesmo modelo…').

## v1.49.10 – 22/12/2026 – filtro ativo: PDF ao fabricante neutro (só o fabricante escolhido) e local de entrega
- **PDF único ao fabricante (REQ-ATV-015)**: "não tenho um documento geral em pdf para enviar à CoePower… eles precisam analisar o que simulei, considerei, o painel, para um orçamento" + "faz em PT também". Novo fsen/pacote_fabricante.py: EN_English/00_Review_and_RFQ_<Fab>_<cod>_EN.pdf e PT_Portugues/00_Revisao_e_Orcamento_<Fab>_<cod>_PT.pdf – parte A (capa, o que pedimos: revisar simulação/premissas e painel, confirmar a seleção, cotar só os módulos; conteúdo com páginas; resumo do projeto e todas as perguntas, do mesmo texto do e-mail/consulta) + parte B (documento mestre completo) com marcadores por seção e por anexo (unifilar, esquema, painel, 2D, 3D, etiquetas, estudo ATP); imagens a 150 dpi (Fraport: 80 págs., 5,4 MB).
- **Neutro ao fabricante escolhido**: "o documento é para o fabricante chinês dos filtros, CoePower ou Sinexcel ou outro" + "use do fabricante, pois vou selecionar ele na hora da simulação na plataforma". O pacote EN (e o PDF único) sai em nome do fabricante selecionado (ped.fabricante) e não cita nenhum OUTRO fabricante de filtro ativo: fontes de concorrentes viram texto genérico (doc_mestre.neutro_en, aplicado na tradução e nos textos EN do estudo ATP); o PDF único confere no fim e avisa se sobrou algum nome. O PT (interno) mantém as fontes.
- **Local de entrega** (novo campo na seção 1 do filtro ativo): vai no pedido de cotação (destino final do frete CIF).
- Pedido de cotação: linha 'dimensionar para N ligados + reserva (caso pior do estudo ATP)'; parte A diz que para o orçamento bastam a 1a e a seção 7.
- Traduções que faltavam no 2D/3D EN (escala/janela do detalhe, entrada dos cabos por baixo).

## v1.49.9 – 22/12/2026 – filtro ativo: PDF único ao fabricante (EN e PT)
- **PDF único ao fabricante (REQ-ATV-015)**: "não tenho um documento geral em pdf para enviar à CoePower… eles precisam analisar o que simulei, considerei, o painel, para um orçamento" + "faz em PT também". Novo fsen/pacote_fabricante.py: EN_English/00_Review_and_RFQ_<Fab>_<cod>_EN.pdf e PT_Portugues/00_Revisao_e_Orcamento_<Fab>_<cod>_PT.pdf – parte A (capa, o que pedimos: revisar simulação/premissas e painel, confirmar a seleção, cotar só os módulos; conteúdo com páginas; resumo do projeto e todas as perguntas, do mesmo texto do e-mail/consulta) + parte B (documento mestre completo) com marcadores por seção e por anexo (unifilar, esquema, painel, 2D, 3D, etiquetas, estudo ATP); imagens a 150 dpi (Fraport: 80 págs., 5,4 MB).
- Traduções que faltavam no 2D/3D EN (escala/janela do detalhe, entrada dos cabos por baixo).

## v1.49.8 – 22/12/2026 – filtro ativo: indutor CC 3 %, idiomas separados e e-mail único ao fabricante
- **Indutor CC interno de 3 % (REQ-ATV-013)**: opção do inversor usada na Fraport como PREMISSA do engenheiro (manual VACON NX §5.4 prevê reator CA de entrada; a premissa representa uma impedância de entrada de 3 %). Resultado ATP: 920 A a compensar × 1200 A instalados (77 %), THDi da rede 28,2 → 1,3 %, THDv 8,4 → 0,9 %; sugestão 7 ligados + 1 reserva, 8 instalados atende também com 1 em falha.
- **ATP – correções**: (1) a calibração em barra firme herdava o indutor CC do caso real (THDi 37/34 % "fora da literatura"); agora calibra sem indutor CC (106/42 %). (2) Com indutor CC o ATP abortava com KILL 363 (laço só de chaves fechadas quando 4 diodos conduzem) e o pl4 truncado era aceito – resultado falso (91 A). Correção: 0,1 mΩ em série com os diodos superiores e a rodada passa a FALHAR se o .lis tiver KILL. Conferidos os .lis antigos: só as rodadas de hoje com indutor CC abortaram.
- **PT e EN totalmente separados (REQ-ATV-011)**: o consolidado PT não inclui mais nada do pacote EN; o pacote EN tem pastas e nomes de arquivo em inglês, sem listas .xlsx e sem editáveis .qet/.dxf/.dwg (ficam com a montadora, em PT); traduzidos origens dos dados térmicos, nota do termostato no esquema, título do 2D e posição do módulo no 3D. Varredura de idioma: EN sem frases em português (restam só as tags IEC 81346 =GERAL/+PAINEL do esquema).
- **E-mail único ao fabricante (REQ-ATV-012)**: Email_<Fab>_<cod>_EN.txt (pacote EN) e Consulta_Fabricante_<cod>.txt (PT) com dados do projeto, casos do ATP e TODAS as dúvidas (seleção, temperatura 40–50 °C e falha do ar-condicionado, TC em série nos 2 gabinetes / lado rede ou carga, comunicação, proteção, alta frequência) junto com o pedido de orçamento só dos módulos.
- **Auditoria independente (2 revisores)**: o ATP roda ANTES dos documentos e a quantidade necessária passa a ser a maior entre espectro e ATP – unifilar, esquema, listas, mestre e e-mail com a mesma divisão (Fraport 7 + 1; antes 6 + 2 com rótulo "N+1" fixo e tabela do ATP "7 + 2"); rótulo N+x pela reserva real; carga do TC única na ET/lista (≥ 20 VA, antes ≥ 15 VA abaixo dos 15,3 VA calculados); verificação "Icu e Icw" passa a ser só Icu (Icw fica na memória elétrica); proposta com temperatura de projeto e máxima; IEEE 519-2022 em todos os textos; chaveamento simulado na validação; premissas do estudo HF traduzidas; e-mail avisa que a entrada do inversor é premissa; teste de tradução (REQ-ATV-005) voltou a ler o arquivo certo.

## v1.49.7 – 22/12/2026 – filtro ativo: correções da auditoria independente (Fraport)
- **Curto pela IEC 60909-0**: Ik3 máximo com c_max 1,10 e KT do trafo (Fraport 50,6 → 55,2 kA no QGBT, 45,0 kA no gabinete); o Isc sem c continua só na razão Isc/IL da IEEE 519. Icw do barramento deixa de dar OK pelo catálogo quando o cálculo do barramento não passa. Adiabático do alimentador com o tempo do disjuntor do QGBT (500 ms adotado se não informado).
- **Estudo ATP com o inversor REAL de campo (REQ-ATV-007)**: o padrão automático é UM caso – entrada do inversor pelo manual (reator CA, indutor CC, sem reator; µH/A → %), chaveamento do inversor, AHF na frequência do catálogo e trafo de campo; os demais casos (sem reator, 3 %, sensibilidades) são opcionais e escolhidos na tela ("Inversores de campo"). Fraport: VACON NX refrigerado a líquido, reator CA 51 µH/650 A = 5,7 % (manual AQ319735084634 §5.4), 3,6 kHz, AHF 20 kHz.
- **Tecnologias de inversor (REQ-ATV-008)**: catálogo dados/inversores_tecnologias.yaml (6 pulsos sem reator, reator CA, indutor CC, CA+CC, 12/18 pulsos, AFE + LCL, filtro passivo – com fonte ou PREMISSA); código de tipo da plaqueta decodificado (VACON NX refrigerado a líquido, manual §3.1); leitor IA preenche o inversor pelas fotos; capacitor CC, EMC e LCL editáveis. Fraport no PIOR CASO: 6 pulsos sem reator CA e sem indutor CC (reator não visto em campo, plaqueta não fotografada).
- **Qualquer inversor – manual na internet (REQ-ATV-009)**: botão "Buscar manual do inversor na internet" (fsen/inversor_web.py): a IA da plataforma (Claude Code pela assinatura com WebSearch/WebFetch, ou API com web_search/web_fetch) acha o manual/catálogo do FABRICANTE e preenche entrada, reator/indutor, capacitores, EMC, chaveamento e LCL, cada valor com URL e trecho; o resto fica PREMISSA. Teste: Danfoss FC 102 P400T4 → indutor CC 4 % (UK 4 %) e THDi ≈ 40 % com URL Danfoss, 142 s.
- **Só medição – cargas mistas (REQ-ATV-010)**: "Modelo da carga no estudo ATP" (automático / inversores / carga medida). Sem dados dos equipamentos (medição no secundário do trafo), a carga entra no ATP como a corrente harmônica MEDIDA por ordem (fonte de corrente – IEEE 519 / IEC TR 61000-3-6) + R-L da fundamental (P, FP); ângulos medidos ou PREMISSA 6 pulsos; validação contra a própria medição; sem calibração de inversor.
- **Esquema elétrico**: comando e bobina de mínima tirados ANTES do geral (antes o geral não fechava); DPS com seccionador-fusível de retaguarda -F?4 (IEC 61643-12); bornes reais do módulo pelo manual (CoePower: CT1/CT1N…, operando COM-K1, falha COM-K2) – antes 'operando' e 'falha' e as 3 fases do TC caíam no mesmo borne; contato SD do geral no alarme; cabo de TC -W20 (não colide com o barramento -W2); ligação PE entre gabinetes -W22.
- **Tags iguais** no esquema, 2D, 3D e unifilar (-U1.1…, -F11/-F12/-F14). Lista do painel igual ao esquema (DPS e termostato por gabinete, 50 °C, RS485 0,5 mm², comando listado); texto de disjuntor por módulo só na 2ª opção.
- **Catálogo CoePower** pelo manual V1.5.3 e brochura: AHF/150-0.4 tamanho G 540 × 551 × 219, 42 kg, 20 kHz, resposta < 10 ms; vazão do fabricante 4 × 190 CFM com o fator 0,7 do gabinete (declarado e em ATENÇÃO até confirmação escrita).
- E-mail gerado ao fabricante sem TC auxiliar inexistente, pergunta do fusível interno/geral único e sem observação interna; quantidade de disjuntores livres do QGBT não informada passa a ATENÇÃO.
- Novo teste antes de publicar: ativo_auditoria (REQ-ATV-006).

## v1.49.6 – 22/12/2026 – painel AHF/SVG só com disjuntor geral + curto + catálogo CoePower novo
- **Disjuntores**: 1ª opção (padrão) = vertical SÓ com o disjuntor geral, sem disjuntor por módulo (módulos com fusível interno – manuais CoePower V1.5.3/V1.6.3 e brochura Sinexcel); 2ª opção = arranjo anterior com disjuntor por módulo + geral por gabinete, para o cliente que pedir. Esquema elétrico, lista, 2D e memorial sem disjuntor por módulo na 1ª opção.
- **Curto com geral único** (memória de cálculo, grupo "Curto – disjuntor geral único"): proteção dos ramais pelo geral (IEC 60364-4-43 §433.3/§434 – NBR 5410), ramal barramento → módulo adiabático, barramento térmico e eletrodinâmico (IEC 60865-1: crista admissível, força nos isoladores, exigência de geral limitador ou fases mais afastadas), energia incidente IEEE 1584 no lado de linha e no lado de carga do geral e ajuste máximo do instantâneo (Ii ≤ I arco reduzida ÷ 1,2).
- **Catálogo CoePower** pelos manuais AHF 2603 V1.5.3, SVG 2603 V1.6.3 e resposta técnica de 22/12/2026: um jogo de TC (rede ou carga) por todos os módulos, sem TC auxiliar; TC 0,8 VA/módulo; IHM 7" até 8 módulos (máx. em paralelo 6 → 8); vários gabinetes = IHM mestre-escravo Modbus até ~50 m; vazão 4 × 190 CFM/módulo, gabinete 0,7 × soma (Sinexcel 1,5×: conflito).
- **Verificação antes de publicar com testes próprios do filtro ativo** (ativo_entregaveis, ativo_protecao_geral, ativo_traducao): projeto AHF/SVG não é mais conferido pelos testes de banco/senoidal – equipamentos diferentes.
- Fraport (8 × AHF/150-0.4): 1 sistema e 1 jogo de TC 4000/5 A ≥ 15 VA (antes 2 sistemas + 2 jogos de TC auxiliar); barramento em ATENÇÃO – crista presumida 95 kA × admissível 69 kA com fases a 30 mm: geral limitador ou fases ≥ 57 mm.

## v1.49.5 – 2026-12-21
- Painel AHF/SVG: 1ª opção (padrão) = vertical – módulos empilhados, barramento vertical na faixa lateral traseira, ligação curta borne → barra, um disjuntor geral por painel (embaixo com cabos por baixo, em cima com cabos por cima); arranjo antigo vira 2ª opção.
- Máximo de módulos por gabinete de cada fabricante nos catálogos (CoePower 5, Sinexcel 8, TDK 4, Yingtong 2, Comsys 3, Schaffner 5 × 60 A); se faltar, outro painel.
- 3D: câmara traseira livre, portas furadas dos dois lados e também quando abertas; novas verificações (faixa do barramento, câmara traseira livre, geral × módulos).
## v1.49.4 – 2026-12-21
- Estudo 3.4: sala climatizada / ventilada / fechada – ar no módulo, IGBT, corrente admissível (modelo do módulo e regra europeia), módulos necessários, vida dos capacitores, calor a retirar.
- Conclusão com o ar máximo admissível na entrada dos módulos.
- Proposta: CONDIÇÃO TÉRMICA DA SALA DO FILTRO; proposta regravada depois do estudo ATP; correção de maiúsculas nas condições do local.
- Novo campo: aquecimento do ar dentro do painel (°C).
## v1.49.3 – 2026-12-21
- Correção da v1.49.2: o painel 3D/2D não era gerado quando o disjuntor reserva do QGBT era informado.
- Traduções EN: acionamento das cargas, disjuntor reserva, módulos ligados/desligados.
## v1.49.2 – 2026-12-21
- Novos campos: acionamento das cargas (ponto de espera se não confirmado; alerta se retificador ativo), disjuntor reserva do QGBT e quantidade (conferência por alimentador de painel), supervisório (Schneider PME/ION → medidor ION), janela de intervenção, proposta em 2 etapas, garantia e relatórios na garantia.
- Proposta: Etapa 1 firme (medição classe A 7 dias, dados brutos, identificação do acionamento, revisão do estudo) + Etapa 2 orientativa; seção Consumo de energia (o filtro não reduz consumo); garantia sem redução de consumo.
- Correção: total de módulos escolhido pelo engenheiro só vale para módulos que atendem a necessidade (antes podia escolher módulo pequeno).
## v1.49.1 – 2026-12-21
- Novo campo Limite de corrente do módulo – set point (%): reduz a corrente útil de cada módulo no dimensionamento e no ATP.
- Novo fsen/termico_ativo.py e seção 3.3 do estudo ATP: IGBT × carga 0–100 %, corrente máxima × temperatura do ar, ponto de operação no pior caso, vida relativa; modelo calibrado pelo manual e por ponto medido no módulo (CoePower 150 A: 94,6 % → IGBT 82 °C, teste Ecoplan 04/04/2025). Vale o mais quente.
- Catálogo CoePower: bloco termico (parâmetro Current limit, pág. do manual, ponto de campo).
## v1.49.0 – 2026-12-21
- Novos campos Total de módulos instalados (0 = a plataforma dimensiona) e Módulos desligados (reserva fria). O ATP simula só os ligados (substitui a opção Módulos no estudo ATP).
- Estudo ATP: casos de pior caso P3z (Z do trafo 1 ponto menor) e P3h (fundo da rede nos níveis de planejamento de MT da IEC/TR 61000-3-6, só sem fundo medido). Sugestão da plataforma = maior corrente necessária entre os casos com reator → ligados + reserva; conclusão compara com a escolha do engenheiro e confere 1 módulo em falha.
## v1.48.9 – 2026-12-21
- Estudo ATP: a premissa de 10 µF/kW no barramento CC dos inversores dava THDi de 74 % com reator 3 % em barra firme (literatura 35–45 %) e ondulação de 204 V, e inflava a corrente harmônica necessária. Agora 40 µF/kW: 106 % sem reator e 42 % com 3 % (literatura 90–120 % e 35–45 %), ondulação de cerca de 5 %.
- Todo estudo roda antes a calibração em barra firme (sem e com reator) e mostra o resultado na validação; fora da literatura sai um alerta de que o dimensionamento não é confiável.
- Caso de sensibilidade P3d agora com o capacitor CC 2× menor.
## v1.48.8 – 2026-12-21
- Estudo ATP, seção 3.2: tabela de carregamento por caso – módulos instalados, reserva e simulados; capacidade, corrente necessária e entregue; % de carga dos módulos; parte da referência atendida; limitação (capacidade ou di/dt) e módulos necessários (+ reserva).
- Nova opção Módulos no estudo ATP: em operação (reserva fora – N+1) ou todos, inclusive a reserva.
## v1.48.7 – 2026-12-21
- Estudo ATP, nova seção 4.1 por caso: DHTv e DHTi até a 50ª, 2–9 kHz, 9–150 kHz e total até 150 kHz, sem e com AHF; TDD; tabela por ordem (tensão % U1 e corrente A e % IL) com limites IEC 61000-2-2 e IEEE 519-2022 (Isc/IL do trafo), acima do limite em vermelho; gráfico de barras por ordem com os limites. Linhas DHT por faixa também na tabela de resultados.
- Gráficos sem notação científica (eixos só com números em V, A, Hz e %).
- Relatório consolidado: decks .atp não são mais transcritos (formato do ATP com notação científica) – fica a indicação do arquivo.
## v1.48.6 – 2026-12-21
- Estudo ATP, seção 3.1: sem medição de campo a tabela compara só com a literatura (sem colunas de medição). Nova linha: impedância do trafo na base dos inversores (Z × P/S) – a faixa 90–120 % sem reator vale para rede rígida; com o trafo equivalendo a 3–5 % a literatura dá 35–45 %.
## v1.48.5 – 2026-12-21
- Estudo ATP: com a medição aprovada (passou na trava ou foi justificada), as tensões harmônicas medidas por ordem viram fontes de fundo na rede (antes do trafo). Medição com carga: o fundo é a medição descontada da contribuição da própria carga, calculada no ATP, pela lei de somatório da IEC/TR 61000-3-6 (alfa 1 / 1,4 / 2) – estimativa conservadora, ângulo 0 graus como premissa. Medição com as cargas desligadas: usada direto. Sem medição ou com dados de placa: rede senoidal (decks idênticos aos anteriores).
## v1.48.4 – 2026-12-21
- Trava: medição com inconsistência física (FP × THDi, P × V × I, painel × relatório, medição × placa > 2×, THDi > 2× o típico do conversor) NÃO entra no projeto nem no ATP sem justificativa escrita do engenheiro; sem ela o projeto usa a placa.
- Estudo ATP: a validação agora compara a medição com o modelo da configuração DECLARADA na placa (com/sem reator); diferença > 30 % → ✖ medição × placa × ATP não conferem. Antes comparava com o modelo sem reator e dava a medição como validada.
## v1.48.3 – 2026-12-21
- Nova chave Usar a medição de campo no projeto – Sim: a medição entra em todo o estudo (carga, ATP com casos de medição e validação, fabricante, documento mestre); Não: somente dados de placa, com o motivo registrado.
## v1.48.2 – 2026-12-21
- Base da carga: com 'Dados de placa' a medição de campo NÃO é usada em nada – carga, estudo ATP (sem casos de medição e sem validação por ela), consulta ao fabricante e documento mestre (a seção 5 registra que a medição foi descartada e o motivo, e pede nova medição classe A nos pontos de espera). Com 'Medição' ou 'Medição corrigida' ela entra em todo o estudo, inclusive no ATP. Antes, o estudo ATP usava a medição mesmo com a base 'Dados de placa'.
- Novo campo 'Motivo da base da carga' (vai para o memorial e o documento mestre).
## v1.48.1 – 2026-12-21
- Consulta ao fabricante dos módulos (e-mail em inglês): leva a medição de campo (THDi, h5, THDv) e o resultado do estudo ATP por caso (corrente harmônica necessária × ativa, THDi da rede com o AHF) e pede revisão da quantidade, a exigência de reator nos inversores e os valores reais de chaveamento e filtro de saída; o relatório ATP em inglês vai junto na pasta do fabricante. Observação do catálogo traduzida (não sai mais texto em português no e-mail).
- Traduções revisadas das premissas do estudo ATP e dos títulos das folhas de detalhe do painel 2D.
## v1.48.0 – 2026-12-21
- Filtro ativo: ESTUDO DE INTERAÇÃO EM ALTA FREQUÊNCIA no ATP-EMTP (mesmo programa do ATPDraw), como na dupla checagem do filtro senoidal: transformador, inversores de 6 pulsos (ponte de diodos, barramento CC, capacitores EMC X e Y, com e sem reator de entrada, e a SAÍDA IGBT real – mesma SVPWM do filtro senoidal, chaves TACS no barramento CC –, cabo e motor com capacitâncias à terra, retorno de modo comum pelo PE e neutro do trafo) e o filtro ativo chaveando (PWM com controle de corrente e filtro de saída LCL). Casos com a carga medida e a de projeto, com e sem reator, e sensibilidade da frequência de chaveamento e dos capacitores EMC. Mede: capacidade do AHF frente ao di/dt dos retificadores, THDi/THDv, tensão e corrente de 2–9 kHz e 9–150 kHz, ondulação nos capacitores EMC dos inversores, ondulação do barramento CC, ressonâncias (varredura de impedância) e fator de perdas do trafo (IEEE C57.110). Relatório em PT e EN, decks .atp na pasta e resumo no documento mestre (seção 8.1 e anexo H). Premissas que os fabricantes não publicam ficam explícitas e viram perguntas ao fabricante.
- Pasta do projeto separada por idioma: EN_English (documento mestre, desenhos e estudo em inglês) e PT_Portugues.
- Painel 3D do filtro ativo com renders 2× (3400 × 2500 px) e tags maiores; painel 2D com as tags nas vistas e 2 folhas de DETALHES AMPLIADOS (disjuntores/barramento, módulos no rack, corte lateral e cabos de força/PE). O banco de capacitores não muda.
- Consulta ao fabricante (rack): cotação só dos módulos vindos da China, kit de rack, IHM, chaveamento/filtro de saída, exigência de reator nos inversores, documentos de importação, peças de reserva e suporte ao comissionamento no Brasil.
## v1.47.0 – 2026-12-21
- Filtro ativo AHF/SVG: DOCUMENTO MESTRE do projeto em INGLÊS (fabricantes na China, Europa e EUA) e em PORTUGUÊS (montadora e cliente), gerados dos mesmos dados: controle do documento e escopo, normas, condições do local, resumo do unifilar do cliente (rede, trafo, entrada, TC e medidor, barramento, alimentadores e cargas, ponto de ligação do filtro) com a FONTE de cada valor, medições (corrente e tensão harmônica por ordem, estatística), folha de dados e perguntas ao fabricante dos módulos, base de projeto, memória de cálculo elétrica, TC/medição/comunicação, painel rack com ventilação e térmica, lista de desenhos e de material, montagem/FAT/SAT e PONTOS DE ESPERA (tudo o que falta confirmar antes de fabricar). Anexos: unifilar, esquemas de força, comando e medição, DE/PARA, etiquetas, painel 2D e 3D – a versão em inglês leva os desenhos em inglês (05_Desenhos/EN).
- Nada é presumido: valor sem fonte sai como 'a confirmar / to be confirmed' e entra nos pontos de espera. As designações IEC 81346 (=FORCA1, +PAINEL…) ficam iguais nas duas línguas para bater com o painel físico.
- Tela do filtro ativo: novo bloco 'Sistema elétrico do cliente e medição' (trafo, entrada, barramento, TC, medidor, alimentadores, ponto de ligação, fonte de cada dado, tensões harmônicas, ponto/período/estatística da medição, requisitos do cliente e divergências de campo).
- Traduções revisadas em dados/traducao_en.json (atualizável sem nova versão); o que ficar sem tradução é listado em 05_Desenhos/EN/textos_sem_traducao.txt.
## v1.46.2 – 2026-12-21
- Painel do filtro ativo AHF/SVG sem a placa de montagem do banco: estrutura RACK como CoePower, Yingtong, Sinexcel e Aktif – montantes perfurados na frente e atrás de cada lado do módulo, módulo apoiado em trilhos laterais e orelhas aparafusadas nos montantes (4 × M6 em porca gaiola), TAMPAS CEGAS galvanizadas nos vãos sem módulo, disjuntores e geral em travessas horizontais no alto. Folhas 3D, vistas 2D, DXF/DWG, detalhe de montagem (fixação no rack, posição contada de cima) e verificações atualizados.
- Cores claras só no painel do filtro ativo: gabinete RAL 7035, rack galvanizado, módulos cinza claro; coluna de entrada também sem placa (travessas). O painel do banco dessintonizado/sintonizado não muda.
## v1.46.1 – 2026-12-21
- Painel do filtro ativo AHF/SVG em rack refeito no padrão dos fabricantes (desenho 'Rack Mount Cabinet' do catálogo CoePower, fotos e renders CoePower, Sinexcel Flexi Cabinet 800 × 800 × 2200): porta da frente em duas – a de cima lisa com IHM 7", sinaleiros, EMERGÊNCIA (-Sj0) e manopla do geral; a de baixo com uma faixa PERFURADA (malha de furos, ≈ 45 % de área livre) em frente a cada módulo; porta traseira de altura total com faixas perfuradas na saída de ar de cada módulo e no alto (disjuntores); rodapé com rasgo de ventilação.
- Módulos montados de CIMA para BAIXO logo abaixo dos disjuntores (como CoePower/Sinexcel); o espaço livre fica embaixo (tampas cegas / reserva). Vale para o 3D, a vista frontal, o corte lateral, a isométrica, o detalhe do módulo e o DXF.
- DWG (AutoCAD): cada DXF do projeto do filtro ativo ganha um .dwg ao lado (AutoCAD 2018) quando o ODA File Converter gratuito está instalado (fsen/dwg.py; caminho também pela variável FSEN_ODAFC). Sem ele fica o DXF e o log diz onde baixar.
## v1.46.0 – 2026-12-21
- Filtro ativo AHF/SVG em rack (1 ou N módulos, 1 ou vários gabinetes): ESQUEMA ELÉTRICO completo no mesmo motor do banco dessintonizado – projeto QElectroTech (.qet editável) + PDF A3 com carimbo Electric + DXF (EPLAN/AutoCAD) + planilha + DE/PARA e etiquetas. Folhas: alimentação pelo QGBT do cliente (trafo, geral, TC principal, saídas reserva com Ir, TC auxiliares, cabos), força de cada gabinete (geral MCCB com mínima tensão, DPS, fusíveis do comando, MCCB por módulo, módulos, barra PE), comando (trafo de comando, emergência → mínima tensão, fonte 24 V, IHM), sinalização e alarmes (operando, falha, relé para o BMS), laço de TC (TC principal → bornes com curto → TC auxiliares em oposição → entrada de TC de todos os módulos em série), comunicação RS485/Modbus com endereços DIP, bornes, cabos e peças.
- MEMÓRIA DE CÁLCULO ELÉTRICA (fsen/ativo_eletrico.py, fonte única do esquema e do memorial): ambiente e altitude (IEC 61439-1), curto IEC 60909 (Ik3, κ, ip) × Icu/Icm (IEC 60947-2) e Icw/Ipk do barramento, alimentador de cada gabinete pela IEC 60364-5-52 (método F, FCT, FCA) com o efeito pelicular das harmônicas (IEC 60287-1-1), queda ≤ 2 %, curto adiabático, PE pela seção total, coordenação IB ≤ In ≤ Iz e ajuste Ir do disjuntor do QGBT, Ik no gabinete, ramal do módulo (cabo 90 °C + uma bitola do fabricante), carga do TC em VA pelo comprimento do cabo e nº de módulos (IEC 61869-2), Ith/Idyn, trafo de comando. Seção 11 do memorial e tabela no RESUMO.
- PROJETO EXECUTIVO num PDF só (Projeto_Executivo_<cod>.pdf): capa com conteúdo + memorial + esquema + unifilar + painel 2D cotado + 3D + vistas; os editáveis ficam na pasta e na pasta da montadora.
- Tela '4. Painel': comprimento do alimentador QGBT → painel, comprimento do cabo dos TC e bandeja compartilhada.
- Catálogo Yingtong: gabinetes do site (150–600 A em 800×800×2200, 750 A em 1000×1000×2200, pesos) – diverge do manual, a conferir.
## v1.45.0 – 2026-12-21
- Painel do AHF/SVG em rack refeito no padrão CoePower (fotos do site e cotação de 18/12/2026): GABINETES 800 × 800 × 2200 lado a lado, cada um com disjuntor geral MCCB (manopla rotativa na porta), barramento, disjuntor de cada módulo, IHM 7" e porta da frente em duas (lisa em cima, perfurada na frente de cada módulo). Sem coluna de entrada com ACB.
- Decisões de montagem com RECOMENDAÇÃO da plataforma e escolha do engenheiro (tela '4. Painel'; tabela na prévia e no memorial): módulos reserva N+1 (auto: 1 a partir de 3 módulos), máx. de módulos por gabinete (catálogo: 5 em 400 V, 4 em 690 V; divide por igual – 7 → 4 + 3), disjuntores (por módulo + geral por gabinete com alimentador próprio, por módulo + um geral, ou só o geral como na cotação), disjuntor reserva do QGBT (confere 1,25 × corrente) e TC auxiliar.
- TC na rede com vários módulos: TC auxiliar no alimentador de cada gabinete com secundário de 1 A e relação equivalente (4000/5 ≡ 800/1, tamanho normal), ou mesma relação, ou TC menor + intermediário, ou sem (só com confirmação do fabricante); um laço de TC só por todos os módulos (CoePower 6.1.2.2, Sinexcel apêndice VII).
- Altura: a mesma geometria do desenho 3D decide quantos módulos cabem; aviso quando 2200 mm reduziria gabinetes.
- Catálogo CoePower (revisão 2026-12-21): máx. por gabinete, preço do gabinete, peso 42 kg do módulo 400 V, SVG 690 V = 120 kvar (64 kg) e preços EXW da cotação; MCCB até 1600 A na tabela de disjuntores.
- Unifilar com um alimentador por gabinete (saída do QGBT, TC auxiliares, geral, módulos e o reserva N+1); 3D com o topo de cada gabinete (geral, bornes de TC/RS485, DPS) e o alimentador por cima ou subindo pela traseira.
## v1.43.0 – 20/12/2026 – Triagem dos arquivos antes da leitura (filtro ativo e bancos)
- Arquivos .zip soltos na leitura são abertos (também .zip dentro de .zip), sem repetir o que já veio solto (comparação pelo conteúdo). Fotos de campo: as 12 primeiras vão para a IA.
- Com vários relatórios de QEE, a tela mostra um quadro (ponto medido, período, I e P máximas, THDi, THDv, trafo) e PERGUNTA qual é o do ponto de ligação (sugere o da barra/trafo) e quais entram só como apoio; os desmarcados não vão à IA.
- Com vários transformadores na planta, unifilar e relatórios, junta os nomes do mesmo trafo (TRF-0005 = Trafo 05) e PERGUNTA qual alimenta o ponto; o kVA escolhido vale sobre a leitura.
- Folhas grandes de desenho (unifilar de CAD, texto em traços) vão também em imagem para a IA ler kVA, tensão e disjuntores.
- As páginas de gráfico de harmônicas do relatório base (barras no momento de maior corrente) vão em imagem: a IA lê o espectro por ordem em vez de adotar um típico.
- Correção (filtro ativo e bancos): a leitura usa o THDi COM CARGA, nunca o pico 'no momento de maior distorção' (acontece com carga leve e dobrava a corrente harmônica).
- Caso real: Fraport POA (2 .zip, 6 relatórios de QEE, 5 trafos na planta).

## v1.42.1 – 16/12/2026 – Filtro ativo: envio dos arquivos recebidos
- Nova seção '📎 Solicitação e medições' na tela do filtro ativo (como nos bancos): cole o e-mail e solte todos os arquivos (medição xlsx/csv/txt, relatório de QEE em PDF, unifilar, placa do trafo, docx, imagens) ou use a medição/estudo da Plataforma de Estudos → '🔎 Ler solicitação e medições'. Preenche P, FP, corrente por ordem harmônica, desequilíbrio (sequência negativa, % ou correntes por fase), neutro, ligação, trafo, banco existente, conversores a tiristor, sala, poeira e as funções (pedidas pelo cliente ou pela medição), com lacunas e a origem de cada número.
- Correção (todos os tipos): planilha de medição com coluna verdadeiro/falso não quebra mais a leitura.

## v1.42.0 – 16/12/2026 – Filtro ativo: composição dos módulos e prioridade
- Com duas ou mais funções (harmônicas, FP, desequilíbrio) a plataforma compara 'tudo no mesmo módulo AHF' com 'AHF só para harmônicas + SVG para reativo e desequilíbrio' (CoePower e Sinexcel têm SVG). Automática: índice de custo dos módulos (SVG = 0,6 × AHF por ampère, ajustável; usa o preço do catálogo se houver) e AHF + SVG só se economizar ≥ 10 %. Manual: o engenheiro escolhe a composição.
- AHF + SVG gera um projeto completo para cada parte numa pasta comum (RESUMO_COMPOSICAO.md); o SVG confere o TDD como compensado pelo AHF parceiro; mesmo jogo de TCs no lado da carga.
- Prioridade quando faltar capacidade (CoePower 'Limiting priority setting', manual AHF pág 66-67/78; Sinexcel 'Operation mode' H+Q+B, manual P5 pág 30): recomendada harmônicas primeiro; tabela do que cada função recebe com carga +50 % e +100 %. Memorial ganha as seções 4.1 Composição e 4.2 Prioridade.

## v1.41.1 – 16/12/2026 – Filtro ativo: AHF e SVG numa opção só
- Tipo de filtro 'Filtro ativo – AHF / SVG' substitui as duas opções separadas. Em 'Funções do equipamento' marque harmônicas, fator de potência e/ou desequilíbrio (como os fabricantes fazem no mesmo módulo). Corrente = √(Ih² + Iq² + Id²) × margem. Com harmônicas usa módulos AHF; sem, usa SVG (ou AHF em modo reativo).
- O SVG agora respeita a escolha: só desequilíbrio é possível. Título do memorial, consolidado e proposta mostra as funções escolhidas.

## v1.41.0 – 16/12/2026 – SVG/AHF: temperatura, sala e requisitos de operação; logo Electric nos documentos
- SVG/AHF – nova seção '5. Instalação e operação': sala climatizada (setpoint + cenário de FALHA do ar-condicionado, com a corrente que sobra) ou ventilada (vazão de ar; com ar externo perto do limite do fabricante pede para climatizar); ar-condicionado em kW/TR/BTU/h com N+1; vida relativa de capacitores/ventiladores (½ a cada +10 K); poeira (limpa, industrial, pesada, CONDUTIVA) contra o grau de poluição do fabricante; umidade/condensação; grau de carga previsto (50–90 %); frequência de chaveamento; THDv da rede × limite do fabricante; notches de conversores a tiristor (motores CC, fornos de indução) com profundidade estimada d = Xs/(Xs+Xc), limite da IEEE 519-1992 e limite do fabricante; interharmônicas de forno de indução; tempo de resposta para carga rápida.
- Novos tipos de carga: forno de indução 6 e 12 pulsos.
- Memorial (seção 6), ET do painel e proposta (condições do local) trazem os requisitos; conferências entram no consolidado.
- Catálogos: CoePower (grau de poluição 2, umidade, manutenção, chaveamento ajustável), Sinexcel (40 kHz, supressão de ressonância Mode3 – banco sem reator vira ATENÇÃO, placas coladas p/ pó condutivo, THDv ≤ 15 %, armazenamento), Schaffner (16 kHz, notch ≤ 50 % e área ≤ 76 µs·U), Yingtong (grau de poluição 2).
- CoePower (padrão) e Sinexcel são as duas opções PRINCIPAIS em baixa tensão: aparecem primeiro na lista e na comparação; se a CoePower não atende, a sugestão é a Sinexcel.
- Todos os documentos (filtro senoidal, banco dessintonizado, sintonizado, AHF e SVG): cabeçalho no padrão RTM com o logo Electric (tipo, título, cliente, documento, revisão, data) e rodapé com Electric Consultoria · Electric Service, site, e-mail, telefone, endereços e folha x/y (Word); logo e dados da empresa nos PDFs (consolidado, auditoria, normas, arco) e nos carimbos dos desenhos; cabeçalho de impressão nas planilhas. Dados em catalogo.yaml → empresa.

## v1.40.3 – 16/12/2026 – SVG/AHF: relatório consolidado, como nos outros tipos
- Todo projeto SVG/AHF agora tem o 00_RELATORIO_CONSOLIDADO_<código>.pdf na raiz da pasta: capa, sumário, resumo, como foi decidido (carga, rede, I = √(I_harm² + I_q² + I_deseq²), escolha do módulo), premissas e dados a confirmar, painel, comparação entre fabricantes, figuras, conteúdo completo do memorial, proposta, ET, lista de material, e-mails e JSON, índice de todos os arquivos e, em anexo, desenho do painel e unifilar (com marcadores para navegar).

## v1.40.2 – 16/12/2026 – SVG/AHF: projetos do mesmo minuto não se sobrescrevem
- Dois projetos SVG/AHF com o mesmo código gerados no mesmo minuto (ex.: duas barras de 450 A do mesmo cliente) caíam na mesma pasta e o segundo sobrescrevia o primeiro. Agora o segundo ganha o sufixo _2, _3…

## v1.40.1 – 16/12/2026 – CoePower como fabricante padrão de SVG/AHF
- CoePower é o fabricante padrão: vem selecionada (marcada '(padrão)'), fica na 1ª linha da comparação e é usada nos projetos e propostas. Os demais fabricantes continuam na comparação.
- Se a CoePower não tiver módulo para o caso (ex.: 600 V), a tela avisa e indica a melhor alternativa do catálogo.

## v1.40.0 – 16/12/2026 – SVG e AHF fase 3: seis fabricantes e comparação
- **Catálogo com 6 fabricantes (177 módulos):** CoePower (+ AHF 220 V), Sinexcel, Schaffner (ECOsine Active Sync), TDK (PQSine S), Comsys (ADF P300) e Yingtong (APF H100) – extraídos dos manuais da pasta 8 - FILTRO ATIVO, com página de origem; dados conflitantes marcados 'conferir' (saem como ATENÇÃO). Atualizáveis no Drive (CATALOGO_ATIVOS).
- **Comparação entre fabricantes:** o mesmo pedido em todos os catálogos – solução, montagem, corrente, painel, perdas, peso, custo (quando o catálogo tem preço na mesma moeda) e status. Na tela, no memorial (seção 9) e em planilha.
- **Armário completo do fabricante** (montagem 'armario'): linha de armários + coluna de entrada; se o módulo não tem a montagem pedida, usa a próxima oferecida (rack → armário → parede). Faixa de temperatura e derating por módulo.
- Catálogo: valida montagem, medidas e preço; campos opcionais vazao_m3h, tempo_resposta_ms, ip, preco no modelo. A proposta Bree de 2023 ficou só como registro (não cita a marca dos módulos – não vira preço de fabricante).

## v1.39.0 – 16/12/2026 – SVG e AHF fase 2: painel, desenhos, ET e proposta
- **Painel do SVG/AHF:** módulos em rack em colunas de 600/800/1000 mm, disjuntor por módulo e geral (MCCB ≤ 630 A no topo; acima, coluna de entrada com ACB), barramento, Icu/Icw ≥ Icc da barra, cabos, TC no lado da fonte. Térmica: perdas dos módulos + disjuntores; ar frente → trás pelos ventiladores dos módulos (portas perfuradas) ou exaustores no teto – a quantidade de módulos por coluna é limitada pela ventilação. Módulos de parede: fileira + quadro de proteção.
- A escolha dos módulos agora prefere os que cabem na profundidade máxima do painel (ex.: ALCAST T1: 5 × 150 A em 1800 × 2000 × 800 em vez de 4 × 200 A que pediria 1000 mm).
- **Desenhos:** painel (frontal, lateral com fluxo de ar, planta, isométrica, quadro de dados) em PDF/PNG/DXF e diagrama unifilar (trafo, TC, barra, cargas, bancos existentes, painel com os módulos).
- **Documentos:** ET + lista de material da montadora (Word/Excel) e e-mail, e-mail de consulta ao fabricante (inglês, com os dados a confirmar), proposta técnica e comercial ao cliente (antes/depois, solução, escopo; preços em branco), seção Painel no memorial e RESUMO com status geral.
- Tela: seção '4. Painel' (altura, profundidade, ventilação, entrada de cabos), prévia do painel com verificações e botão 'Gerar projeto completo' (exige o nome do cliente).

## v1.38.0 – 16/12/2026 – SVG e AHF (filtros ativos) + nomes de pasta curtos
- **Dois tipos novos em 'Tipo de filtro': AHF (filtro ativo de harmônicas) e SVG (compensador estático de reativos).** Entradas: rede (trafo kVA/Z %, Scc), carga por medição (P, FP, A por ordem) ou por estimativa (lista de cargas com espectros típicos, soma IEC 61000-3-6), objetivo (TDD pela IEEE 519 ou alvo do cliente, FP alvo, desequilíbrio, margem). Calcula I = √(I_harm² + I_q² + I_deseq²), escolhe os módulos do fabricante (menos módulos; acima do máximo em paralelo divide em sistemas independentes) e confere IEEE 519 (TDD e por ordem), THDv/PRODIST M8, FP, banco sem reator na barra (reprova), TC, proteção, perdas e ventilação. Gera memorial (Word), gráfico antes/depois e JSON.
- **Catálogo de módulos atualizável sem nova versão:** um YAML por fabricante em PlataformaFILTROS\CATALOGO_ATIVOS no Drive (a revisão mais nova vale; reserva em dados/ativos). Validado ao abrir; módulo fora de linha = status descontinuado. CoePower cadastrada a partir dos manuais AHF V1.2 e SVG V1.3 (dados conflitantes marcados 'conferir').
- Calibração: teste Electric/Ecoplan (trafo 1000 kVA 380 V) – sem margem a plataforma escolhe 1 × AHF 150 A a 97 % (em campo saturou em ~95 kvar); com margem 1,2 pede 200 A, como o teste concluiu.
- **Nomes de pasta mais curtos no banco/sintonizado:** 3_Reator_n_MEF, Interno_NAO_ENVIAR, Ref_Reator_n.pdf (antes …_Elementos_Finitos, Projeto_interno_conferencia_NAO_ENVIAR, Projeto_Referencia_…) – ~75 caracteres a menos.

## v1.37.1 – 16/12/2026 – correção: erro ao gerar projeto com nome de cliente longo
- **Nome da pasta do cliente mais curto** (até 40 caracteres, cortado numa palavra) e nunca terminado em ponto ou espaço. Antes o corte em 60 caracteres podia terminar em ". " e o Windows recusava o caminho ("FileNotFoundError: WinError 3" ao gerar o projeto).
- **Pasta de saída já é a do cliente**: o projeto vai direto nela, sem criar outra pasta do cliente dentro.

## v1.37.0 – 16/12/2026 – banco dessintonizado compacto (padrão AGCO)
- **Novo bloco "Painel – projeto compacto"** na tela do banco: largura/altura/profundidade máximas, corpo único 1000/1200 mm (2 portas), exaustores no teto ou na porta, fileiras de latas e código da lata padrão. O motor testa só gabinetes dentro dos limites, do menor para o maior, e entrega o 1º sem reprovação – numa rodada só.
- **Reatores de banco/sintonizado ≤ 500 V calibrados pelos Cootrans de campo** (AGCO 2022): distâncias de isolação da IEC 60664-1 para rede BT sem PWM, quadro e terminal no padrão Cootrans e teto de perdas 10 W/kvar – a temperatura (classe F) passa a governar. Ex.: 50 kvar 380 V 58 kg (Cootrans 52 kg), 25 kvar 30 kg (Cootrans 27 kg). Filtro senoidal não muda.
- **Placa da frente no padrão AGCO**: canaleta só de comando (força nunca em canaleta), passa-cabo de cada estágio acima das latas, cabos dos capacitores em feixe até o passa-cabo.
- **Afastamento lateral entre componentes conforme o fabricante** (IEC 61439-1 8.5.3): Fupact ISFT160 pode ficar lado a lado (datasheet LV480801 + instrução Schneider 04696308); sem dado de catálogo vale o padrão Electric (30 mm).
- Catálogo de dimensões: lata EPCOS B32344E4152A080 (18 kvar 480 V, Ø85 × 273 mm, a da AGCO) e envelope PhaseCap Premium ≤ 525 V (antes o desenho usava a lata de 690 V, 291 mm). Profundidade máxima 800 mm com reatores atrás.
- Resultado de referência: banco 175 kvar 380 V FD 8,16 % (6 estágios) saiu em 1200 × 2000 × 800 mm (antes 1800 × 2200 × 800), sem reprovação; ar interno 45,7 °C a 40 °C de ambiente.

## v1.36.3 – 16/12/2026 – pasta do Drive renomeada para PlataformaFILTROS
- A pasta no Drive agora se chama PlataformaFILTROS. Feche a plataforma e abra uma vez pelo ABRIR_FSEN.bat de PlataformaFILTROS\PROGRAMAS\FSEN_v1.7.1; o atalho "FSEN Filtros" é refeito sozinho.

## v1.36.2 – 26/11/2026 – primeira abertura rápida em computador novo
- A cópia local é feita a partir do pacote .zip da versão (um arquivo só, baixa rápido do Google Drive); a cópia arquivo por arquivo fica só como reserva.

## v1.36.1 – 26/11/2026 – correção ao abrir em computador novo
- Se a cópia local do programa ficou incompleta (Google Drive ainda baixando), a plataforma agora percebe, copia de novo ou abre direto da pasta do Drive – não aparece mais "No module named fsen.modelos".

## v1.36.0 – 26/11/2026 – filtro aberto em base é o padrão
- Quando o cliente não pede grau de proteção nem armário, o filtro senoidal sai ABERTO (IP00) em base de montagem, para o painel dele – é o preço principal da proposta, e a caixa aparece como opcional.
- Se o cliente pedir IP (ex.: IP54), instalação ao tempo ou armário próprio, sai em caixa; o aberto fica como opção.
- Novo campo "Forma de fornecimento" na tela para escolher manualmente.

## v1.35.0 – 26/11/2026 – filtro senoidal aberto em base de montagem
- Como fazem TDK, Block, Danfoss e MTE nessa faixa de corrente, a plataforma gera também o filtro ABERTO (IP00) sobre uma base metálica, para o cliente instalar no painel dele.
- Projeto da base para o montador: desenho A3 (PDF e DXF) com toda a furação, notas de fabricação e torques, e ET da base.
- Guia de instalação para o cliente: onde instalar, posição, folgas, perdas a dissipar, ar de ventilação, temperatura e aterramento, com as fontes dos fabricantes.
- A proposta mostra as duas formas com preço: (A) aberto em base e (B) em caixa própria; o pedido de cotação da montadora pede as duas.

## v1.34.2 – 26/11/2026 – equipamento do cliente é fixo
- A plataforma não sugere mais trocar inversor, motor ou cabo do cliente, e não reprova o filtro pela capacidade do inversor; o derating do manual fica só como informação.
- A frequência de chaveamento é escolhida entre as que o manual do inversor do cliente ainda entrega a corrente nominal do motor (ex.: ACS580-01-293A-4 fica em 4 kHz; 8 kHz não).

## v1.34.1 – 26/11/2026 – cabo genérico sem blindagem e motor WEG pelo catálogo
- Quando o pedido não diz o tipo de cabo, o estudo adota cabo genérico SEM blindagem (antes era blindado); a análise de sensibilidade testa o blindado.
- Motor WEG: a plataforma acha a carcaça pela potência e polos no catálogo técnico W22 e confere a corrente e o FP que o cliente mandou.

## v1.34.0 – 26/11/2026 – motor e cabo pelos manuais do fabricante
- Motor: limites de pico, dV/dt e rise time do fabricante (WEG) comparados com o que o filtro garante; proteção de mancal pela carcaça.
- Cabo: R, L e C calculados a partir do catálogo do fabricante (Prysmian) e comparados com os valores da simulação; com fabricante e modelo informados, a simulação usa o cabo real.
- Pedido ganhou fabricante/modelo/carcaça do motor e fabricante/modelo do cabo (a IA lê do e-mail; se faltar, entra em dados faltantes).
- Pasta 01_Engenharia/7_Manuais_Tecnicos com inversor, motor e cabo – fonte, página e link de cada dado.

## v1.33.0 – 26/11/2026 – inversor pelo manual do fabricante
- Frequência de chaveamento, derating, corrente nominal e frame do inversor agora vêm do manual completo do fabricante, com documento, revisão, página e link.
- A plataforma confere se o modelo e a corrente informados pelo cliente batem com o manual; se o inversor não estiver cadastrado, aparece ATENÇÃO pedindo o cadastro.
- Novo relatório 01_Engenharia/7_Inversor_Manual (Word-livre .md + planilha) com a fonte de cada dado e, quando o inversor não atende, o menor modelo da família que atende.

## v1.32.3 – 26/11/2026 – abertura rápida
- Se a cópia local já está na mesma versão do Drive, abre direto, sem copiar nada do Drive.

## v1.32.2 – 26/11/2026 – correção urgente: a 1.32.1 não abria
- O arquivo de abertura tinha um acento e fim de linha errado para o Windows; corrigido e agora conferido automaticamente antes de publicar.

## v1.32.1 – 26/11/2026 – correção: abertura parada em [1/4]
- A cópia local não fica mais esperando arquivo que o Google Drive ainda está sincronizando (2 tentativas de 2 s e abre com a cópia local).

## v1.32.0 – 26/11/2026 – auditoria independente: documentos coerentes e normas corretas
- Valores garantidos iguais em folha de dados, proposta e relatório (pico do pior caso; THD da saída × THD total no motor; queda × inserção).
- Normas corrigidas (IEC 61071 no capacitor, IEC 61800-3, CE/UL declarada como não incluída).
- PTC 160 °C único no indutor (ET, esquema, lista de material); relé de PTC na lista.
- Lista de material com protótipo, resistor de descarga obrigatório e proteção do banco justificada.
- Perdas de cabos internos calculadas por I²R; comparação com players no mesmo critério (sem caixa, inserção real).
- Novos alertas: portadora fixa, derating do inversor, filtro abaixo da corrente do inversor, desequilíbrio 3D.

## v1.31.2 – 26/11/2026 – atualização automática ao abrir
- REQ-GER-018: janela_fsen.py compara a versão da cópia local com a pasta oficial do Drive (PROGRAMAS/FSEN_v1.7.1) e, se houver versão mais nova, copia tudo antes de subir o servidor – funciona de qualquer atalho, pasta de versão antiga extraída ou .bat. ABRIR_FSEN.bat usa o caminho oficial absoluto quando a pasta irmã FSEN_v1.7.1 não existe. Registro no janela.log ("atualização automática: vX → vY").

## v1.31.1 – 26/11/2026 – correção: plataforma não abria no notebook (Python 3.11)
- REQ-GER-017: fsen/pipeline.py tinha uma f-string com aspas iguais aninhadas (válida só no Python 3.12+), introduzida na v1.28.0 – no Python 3.11 do notebook a plataforma não abria (SyntaxError linha 105). Corrigido.
- gestao/verificar_requisitos.py: novo teste "compila_python_311" (crítico) – todo .py tem que compilar no Python 3.11 antes de publicar.

## v1.31.0 – 26/11/2026 – cotações: ET completa em Word + e-mail curto
- REQ-DOC-020: e-mail de cotação CURTO (pedido, resumo de 3 linhas, anexos, call); TODO o técnico na ET em Word: quadro "O QUE ESTAMOS COTANDO", requisitos e motivo, dados a declarar, ensaios, protótipo, critérios de aceitação, "O que a proposta deve trazer" (com a planilha de resposta), tabela de anexos com o conteúdo de cada arquivo e contato.
- Escopo Electric por tipo: senoidal = indutor + capacitores; dessintonizado = reatores; sintonizado = reatores + capacitores (ET NOVA dos capacitores do sintonizado: tensão acima da rede, harmônicas, tolerância de C para a sintonia, IEC 60831/61642).
- Montadora não é fornecedor: pacote em 04_Montadora/1_Cotacao_Montagem – RFQ completo (fornecimento Electric × montadora, requisitos de montagem com força fora da canaleta, ensaios de rotina, o que a proposta deve trazer, anexos) + ETs de caixa, plaqueta e cabos (compra da montadora) + e-mail curto. No banco, o pacote do painel saiu de 03_Fornecedores/2_Painel_Montadora.
- ET do reator do banco no novo padrão visual (antes formato carta), mesmo conteúdo técnico.

## v1.30.0 – 26/11/2026 – filtro senoidal × players mundiais
- REQ-SEN-024: base dados/players_filtro_senoidal.yaml (Schaffner FN5040, TDK EPCOS B84143V R227, Block SFB, Danfoss MCC 101, MTE SWG – datasheet oficial, link e data de consulta). Em cada projeto: modelos vizinhos de cada fabricante normalizados para a tensão/frequência do projeto (C em estrela, fr, uk, W/A, kg/A, fs mín, queda, classe), faixa de referência e Check (uk ±1 ponto, fr ±20 %, perdas/A ≤ máx +10 %; fora = ATENÇÃO com justificativa).
- Saída: 01_Engenharia/6_Players_Mercado/Players_Mercado_Filtro_<cod>.xlsx (abas Comparativo, Fontes, Critérios), bloco no RESUMO e no relatório consolidado.

## v1.29.0 – 25/11/2026 – fiação interna pela NBR IEC 61439-1 nos 3 filtros
- REQ-PNL-031/032/033: o painel é conjunto NBR IEC 61439-1/-2 (bancos: IEC 61921, que manda atender a 61439). A fiação INTERNA deixa a NBR 5410 e passa ao §10.10.4.3.1 f) + Anexo H: seção para 125 % da corrente, condutor a 70 °C (borne dos dispositivos), ar interno 55 °C (limite da térmica), cabos de força FORA da canaleta e espaçados ≥ 1 diâmetro (opção "encostados" no pedido). NBR 5410 só para cabos de campo.
- Componentes a ≤ 80 % (§10.10.4.3.1 c): contatora AC-1 ≥ In/0,8 e ≥ 1,3 × I60 (IEC 61921 §6.2.2); cabos dos capacitores para 1,3 × In.
- Banco dessintonizado/sintonizado (banco.py), filtro senoidal (mecanica.py, termico.py), EPLAN (banco_qet), lista de material (espaçadores; canaleta só comando), tabela de normas e 3D (rotas de força fora da canaleta; sem canaletas horizontais de força no verso).
- Panatlântica 50 kvar 415 V: 50 mm² + AF80 (antes 70 mm² + AF116), igual à prática Electric.
- Pesquisa: gestao/analises/2026-11-25_norma_fiacao_interna_IEC61439.md.

## v1.28.1 – 25/11/2026 – banco: borne da contatora e arco nos terminais de entrada (correções gerais)
- REQ-BCO-006: se o cabo calculado (NBR 5410) não entra no borne, a plataforma sobe sozinha a contatora da mesma marca até a primeira cujo borne de catálogo aceita o cabo. Bornes ABB conferidos nas folhas de dados: AF52/AF65 35 mm², AF80/AF96 50 mm², AF116/AF146 70 mm² (flexível). AF96 e AF116 com medidas reais no catálogo de dimensões.
- REQ-SEG-015: os terminais de entrada (lado de linha do disjuntor geral) recebem a energia do alimentador do cliente, que o painel não consegue reduzir. Agora: tampa de terminais + barreira IPXXB na lista de material, medida no estudo de arco, etiqueta, e Check ATENÇÃO até 40 cal/cm² (REPROVADO só acima, onde não existe vestimenta). O tempo da proteção do cliente passa a ser lido do pedido (sem ele: 500 ms e lacuna pedindo o estudo de seletividade).

## v1.28.0 – 2026-11-25 (filtro senoidal: correções gerais da auditoria do A&W)
Correções para TODOS os projetos (REQ-SEN-022), a partir da auditoria independente do dossiê FSEN-LC-268A-440V:
- **Ponto quente da análise avançada**: o mapa térmico 2D não resolve o gradiente dentro da bobina (máximo − média ≈ 1 K). Agora o ponto quente avançado é, no mínimo, a média do mapa + 15 K – a mesma regra do método de projeto. Com isso o "pior dos dois métodos" compara a mesma grandeza e o fechamento térmico refaz indutores que estavam a poucos kelvin do limite (no A&W auditado a margem real era ~3 K, não 18 K). Vale também para os reatores de banco.
- **Indutância equilibrada nas 3 fases**: quando a verificação 3D independente (NGSolve) mostra fase fora de ±5 % ou desequilíbrio > 3 % (típico da coluna central), a plataforma recalcula o entreferro de cada coluna pela matriz de sensibilidade e o desenho, o CAD e o memorial já saem com o entreferro ajustado. A verificação independente passou a rodar ANTES dos desenhos. A tabela de comparação mostra o desequilíbrio e a L prevista depois do ajuste.
- **Prova de linearidade**: a saturação é calculada duas vezes por elementos finitos não lineares – curva da chapa GO e curva CONSERVADORA (indução × 0,85, μr ≤ 8000, fluxo atravessando o grão nos cantos) – e a tabela publica o pior. Referência = L em baixa corrente na mesma curva (antes μr 4000, por isso aparecia 101 %). Novas colunas: B médio na coluna e Bmax local; nota explicando a tabela.
- **Ressonância com o motor ligado**: nova verificação com METADE do amortecimento calibrado (Q 8 em vez de 4) em toda a faixa de velocidade, com as harmônicas de baixa e alta ordem do tempo morto, mostrando a ressonância carregada fr·√(1 + L1/Lm). Se passar do limite, recomenda medir no comissionamento ou amortecimento RC.
- **Frequência de chaveamento fixa como requisito**: proposta/e-mail, folha de dados, verificação e comissionamento dizem que a fs é FIXA, com a redução automática do inversor desabilitada (ACS580: 97.01/97.02).
- **Documentos coerentes**: folha de dados em classe H (antes F/100 K); protocolo com elevação ≤ 125 K e ponto quente ≤ 180 °C; tensão de pico garantida pelo pior caso simulado (rede +10 %, tolerâncias) + 5 %; perdas do indutor como "calculadas" + "máximo garantido" (antes "estimadas"); resistor de descarga com o valor TOTAL por capacitor (2 em série = metade cada); cabo do motor no esquema igual ao da simulação (seção e blindagem); critério da ponte LCR pelo enrolamento (a ponte a 1 V não mede a perda do núcleo em operação); status do ATP explica que é teste do solver com o mesmo modelo.
- **Cotação com os fabricantes (REQ-SEN-023)**: os e-mails de cotação do indutor e dos capacitores trazem a lista do que a proposta deve entregar (desenho, curva L × I, perdas separadas, elevação e ponto quente com o método, chapa/condutor/entreferros, classe do sistema de isolação com certificado, protótipo × série) e uma planilha de resposta em anexo (Formulario_Resposta_*.xlsx, um item por linha). Na tela "Conferir proposta de fornecedor", a planilha devolvida preenche os campos sozinha e a conferência com a especificação e com o nosso modelo é imediata.
- **"AUDITORIA" interna renomeada** para "VERIFICACAO_SISTEMA": é o dossiê da própria plataforma para subsidiar uma auditoria independente, não uma auditoria.
- Não tratados nesta versão: atribuições de normas citadas pela auditoria (conferir nas fontes), fator de serviço do motor (placa), ESR do capacitor no deck ATP, massa do indutor acima do mercado (o fechamento térmico mais rigoroso pode aumentar a massa).

## v1.27.1 – 2026-11-23 (filtro senoidal sempre em classe H)
- **Classe H como ponto de partida (REQ-SEN-021, decisão do engenheiro)**: no filtro senoidal o indutor é projetado, especificado e cotado em classe H (180 °C). É o padrão de mercado conferido em folhas de dados: Block SFA classe H; Schaffner FN 5040 HV e MTE SineWave Guardian classe 200 (N); só o TDK B84143V é classe F.
- **Classe pedida pelo cliente = mínima**: se o cliente pede F e o ponto quente passa de 155 °C mas fica dentro da classe H, o projeto não reprova mais – sai um aviso para informar na proposta que a isolação é classe H (superior à solicitada) e obter o aceite por escrito. Acima de 180 °C continua REPROVADO.
- **Documentos**: proposta/e-mail e tabela de atendimento passam a dizer classe H; o relatório explica a diferença entre a classe pedida e a ofertada.
- Não muda: banco dessintonizado e filtro sintonizado continuam em classe F (padrão com a Cootrans).

## v1.27.0 – 2026-11-23 (nível de maturidade dos projetos)
- **Nível de maturidade 0 a 5 (REQ-GER-016)**: 0 não usar em projetos novos · 1 salvo/desenhado · 2 calculado e verificado · 3 vendido/fabricado · 4 testado em fábrica (TAF) · 5 instalado e medido em campo. Os níveis 1 e 2 a plataforma dá sozinha ao rodar o projeto (com item REPROVADO fica no 1). Do 3 em diante só sobe com evidência.
- **Pasta 06_Evidencias em cada projeto**, com três subpastas (vendido/fabricado, TAF, campo) e um LEIA-ME. Basta colocar o documento lá (pedido de compra, relatório de TAF, comissionamento, termografia) – a plataforma lê sozinha e sobe o nível. O nível e a tabela de como subir aparecem no fim do RESUMO.
- **Página 📚 Biblioteca › Maturidade dos projetos**: lista todos os projetos da pasta de saída com o nível e as evidências. Projeto há mais de 14 dias sem evidência e sem resposta vira pergunta ("não foi vendido", "em negociação", "vendido", "não usar") – ninguém precisa lembrar.
- **Biblioteca de reatores**: cada reator guarda a pasta do projeto de origem; entre os aprovados que cobrem o caso, é usado primeiro o de maior maturidade (empate: o mais leve). Nível alto não dispensa a conferência contra as correntes do local novo.
- Limitações: a evidência só é reconhecida dentro de 06_Evidencias; ainda não há nível por componente nem o módulo de estágio padrão completo (REQ-GER-015, REQ-CMP-008).

## v1.26.4 – 2026-11-23 (correções da auditoria independente: térmica pelo pior método, status geral, classe pedida pelo cliente)
- **Térmica do reator/indutor pelo resultado mais severo (REQ-GER-014)**: perdas, elevação e ponto quente publicados no resumo, na verificação e na biblioteca passam a ser o PIOR entre o método de projeto e a análise avançada. Com menos de 10 K de folga até o limite vira ATENÇÃO; acima do limite, REPROVADO.
- **Fechamento térmico automático (REQ-REA-017)**: depois do projeto, a plataforma roda a análise avançada e, se a folga for insuficiente, refaz o reator com meta de elevação menor (até 3 vezes) antes de gerar os documentos. Vale também para o indutor do filtro senoidal.
- **Causa da divergência 291 W × 483 W**: o projeto calculava as perdas com o espectro medido (≈ 26 A de harmônicas) e a análise avançada punha toda a folga de corrente em harmônicas (≈ 49 A). Agora os dois usam o mesmo espectro de projeto: o do local multiplicado por k, fechando na corrente de projeto. O caso "toda a folga em harmônicas" continua calculado, como caso extremo informativo. A tabela de correntes da especificação do fabricante passa a fechar com a corrente de projeto.
- **Classe térmica pedida pelo cliente (REQ-SEN-020)**: no filtro senoidal o ponto quente do indutor é conferido contra a classe pedida (ex.: F, 155 °C), com o ar no topo do indutor – antes o limite era a classe H do material e o projeto saía APROVADO com 164 °C para um pedido classe F. A meta de elevação do projeto já desconta o ambiente do painel, os 15 K de ponto quente e 10 K de folga.
- **Status geral do projeto**: bloco novo no início do RESUMO do banco somando os reprovados e as atenções de TODAS as tabelas (verificações, arco elétrico, transitórios, IEC 61439). O resumo da IEC avisa que conta só a própria tabela.
- **Banco – verificações novas (REQ-BCO-005)**: I²t do fusível × cabo no curto-circuito, justificativa quando o fusível é maior que a capacidade do cabo, borne da contatora × seção do cabo (reprova quando o cabo não entra) e arco elétrico reprovado repetido na tabela de verificações.
- **Desenho do núcleo**: com os entreferros nas culatras o detalhe passa a ser a junta de TOPO sobre o calço (antes a mesma folha dizia "não step-lap" e desenhava step-lap).
- **Documentos do filtro senoidal**: corrente por capacitor na tabela de pontos de operação (saía 0,00 A); tensão real no motor declarada contra o V/f; premissa do cabo coerente com o campo usado no cálculo; aviso de projeto de compromisso sem "largura ≤ 0 mm".
- **Transitórios**: o status informa que o regime permanente (S1) não entra na dupla checagem com o ATP.
- Limitações: os dois modelos térmicos ainda diferem cerca de 20 K (falta calibrar com termografia ou ensaio de aquecimento); I²t dos fusíveis e borne das contatoras são valores típicos (A CONFERIR); não tratados nesta versão: amplificação de baixa ordem do filtro senoidal, diferença de indutância da fase central no NGSolve, Icw do barramento por cálculo, TC/controlador e recalibração do DHTv com a medição.

## v1.26.3 – 2026-11-23 (biblioteca de reatores padrão; estágios de potências diferentes; indução conferida no 2º software)
- **Biblioteca de reatores padrão (REQ-REA-014)**: todo reator projetado fica salvo no Drive (BIBLIOTECA_REATORES › propostas) como A CONFERIR. Depois que o engenheiro aprova (página 📚 Biblioteca › Reatores padrão), os próximos projetos da mesma família (tipo, tensão, FD/ordem, kvar do estágio, capacitor, condutor, classe) USAM o reator salvo em vez de projetar outro, e o RESUMO traz a tabela "Reator PADRÃO da biblioteca" conferindo se ele cobre as correntes do caso (térmica, pico, saturação, linearidade, cada harmônica). Só reator APROVADO é reutilizado.
- **Banco com estágios de potências diferentes (REQ-BCO-004)**: lista de material por TIPO de estágio (chave, fusível, contatora, capacitor, cabos e terminais de cada tipo, com as tags certas); gabinete, comando e condutor de proteção dimensionados pelo MAIOR estágio; 2D/3D com o número de capacitores de cada estágio. Antes tudo saía pelo 1º estágio (fusível de 50 A em estágio de 88 A). Teste 25 + 25 + 7 × 50 kvar ABB: esquema × lista × 3D conferem.
- **Indução do reator conferida no NGSolve (REQ-REA-012)**: a verificação independente passa a comparar a indução MÉDIA na coluna (lateral e central) no pico de operação – plataforma × NGSolve (mesmo μr) – e mostra o valor não-linear e o da fórmula B = L·I/(N·A). Panatlântica 50 kvar: 1,02 T × 1,03 T (0,7 %), limite de projeto 1,30 T. O "B pico 2,26 T" do log é pico LOCAL de canto, não a indução da coluna.
- **Memória da IA**: limite de leitura ampliado (a memória tinha passado de 42 mil caracteres e o final era cortado).
- Limitações: capacitores de tipos diferentes no mesmo banco são desenhados com as medidas do maior; com Schneider não existe combinação de latas iguais de 525 V que feche 25 kvar (a verificação "potência efetiva × pedida" reprova); a biblioteca de reatores ainda não cobre o filtro senoidal.

## v1.26.2 – 2026-11-23 (especificação do reator: desempenho para o fabricante, projeto detalhado interno)
- **Reator de banco dessintonizado e de filtro sintonizado (REQ-REL-009)**: a pasta 03_Fornecedores passa a ter só a especificação de DESEMPENHO e o e-mail. Memorial, projeto de referência, desenho 2D e modelo 3D do reator vão para 01_Engenharia › …_Elementos_Finitos › Projeto_interno_conferencia_NAO_ENVIAR (servem para conferir a proposta).
- **Especificação mais completa**: linearidade (L ≥ 90 % até 2,5 × a fundamental; tolerância até 1,5 × a corrente de projeto), indução de pico ≤ 1,30 T pela soma aritmética das harmônicas, elevação máxima (classe F: 80 K em ar a 50 °C), perdas totais máximas, envelope dimensional e massa esperada (proposta > 15 % mais leve deve ser justificada), construção e ensaios adicionais (L em três correntes, aquecimento na primeira peça). Saiu o parágrafo com chapa, coluna e espiras.
- **Filtro senoidal**: sem mudança – continua com o pacote detalhado (decisão do engenheiro).
- **Assistente IA**: a contagem de "reprovadas" da mensagem final contava as legendas (dizia 4 quando havia 1) – corrigida.

## v1.26.1 – 2026-11-22 (reator com folga de segurança e conferido contra reatores reais; módulos padrão de estágio)
- **Reator de banco/filtro com mais folga (REQ-REA-013)**: indução de projeto 1,30 T (antes 1,45 T) no pico com as harmônicas coincidentes e verificação nova de linearidade – a indutância não pode cair mais de 10 % até 2,5 × a corrente fundamental (critério mais conservador dos fabricantes lidos; análise em gestao/analises/2026-11-22_reatores_fabricantes.md). Panatlântica 50 kvar 415 V: 53 → 59 kg, 260 W, elevação 41 K.
- **Reator × reatores reais (REQ-REA-015)**: tabela nova no RESUMO comparando o reator projetado com o Cootrans instalado e com folha de dados de fabricante (dados/reatores_referencia.yaml), com Check. Critério: massa levada ao porte do projeto por (L·I²)^0,75; aprovado entre −15 % e +40 % do reator real.
- **Módulos padrão de estágio (REQ-BCO-003)**: 12,5 – 25 – 50 – 75 – 100 kvar (25 e 50 por preferência; 100 kvar quando 50 passaria de 12 estágios). Estágio exigido pelo cliente fora do padrão é aceito, com aviso (REQ-GER-013). Corrigido: 600 kvar saía com 575.
- **FD 8,16 % é o padrão (REQ-BCO-002)**: a IA não lista mais o FD como lacuna nem sugere 7 %.
- **Verificação nova**: potência efetiva × pedida do estágio (±8 %) com Check – antes era só um aviso.
- **Assistente IA**: a resposta do operador às perguntas agora é aplicada (antes só entendia "continuar"); "com folga Electric" escrito no pedido vale como a opção da tela.
- **Ainda NÃO resolvido (REQ-BCO-004)**: banco com estágios de potências diferentes (ex.: 25 + 50 kvar) – proteção, lista e 2D/3D ainda usam o primeiro estágio para todos; a conferência cruzada reprova. Usar estágios iguais até a correção.

## v1.26.0 – 2026-11-22 (assistente que executa, memória no Drive, código protegido, biblioteca de componentes da equipe)
- **🤖 Assistente IA – pergunta ou manda fazer (REQ-IA-010)**: novo item no menu. O operador escreve como num chat, por exemplo "faça um banco sintonizado com os dados da pasta … e salve em …". A plataforma lê a pasta, monta o pedido, roda o projeto inteiro pelo mesmo caminho das telas e informa a pasta do resultado.
  - Decisão que é do operador (pasta que falta, dado que o cliente não informou, tipo de filtro) vira pergunta, e o assistente espera a resposta.
  - Sem IA configurada no computador, o comando ainda funciona por regras, desde que o texto traga o tipo de filtro e os caminhos.
  - Limites: só roda o que a plataforma já faz. Não altera código, não apaga, não instala e não digita senha.
- **Memória do projeto (REQ-IA-012)**: gestao/MEMORIA_PROJETO.md, um texto leve com o que é a plataforma, as regras e decisões do engenheiro (todos os requisitos), as lições dos projetos de referência e as últimas versões. É gerado a cada publicação e copiado para o Drive em MEMORIA_IA. O assistente lê esse texto a cada pergunta, então já conhece o histórico no computador de qualquer colega.
- **Registro de uso no Drive**: toda pergunta, comando, execução e erro vai para MEMORIA_IA\uso, um arquivo por pessoa e por mês. As dúvidas recentes da equipe entram no contexto do assistente.
- **Código protegido (REQ-GER-012)**: só o engenheiro edita.
  - A plataforma confere os arquivos de programa contra o manifesto da versão publicada.
  - Arquivo alterado por quem não está autorizado: tela de bloqueio, som no alto-falante, arquivo oficial restaurado do Drive e tentativa registrada.
  - Autorização: arquivo PROGRAMAS\autorizados_edicao.txt no Drive.
  - Com a plataforma aberta, aparece o aviso quando há versão nova no Drive. A atualização em si continua sendo feita a cada abertura pelo atalho.
- **📚 Biblioteca de componentes da equipe (REQ-CMP-006)**: novo item no menu, com as fichas no Drive em BIBLIOTECA_COMPONENTES.
  - Pesquisa no catálogo da plataforma, na biblioteca, nas pastas de PROJETOS e nos painéis aprovados antes de criar algo novo.
  - Componente novo exige código e fonte do catálogo, entra como A CONFERIR e só vale para todos depois da aprovação do engenheiro.
  - Componente a conferir pode ser usado, mas sai marcado no 3D e o projeto não fica liberado para cotação.
- Painel de 1 coluna: a régua de bornes -X1 não aparecia no 3D (achado pela conferência cruzada num teste de 4 estágios); corrigido.

## v1.25.3 – 2026-11-22 (capacitores menores, trafo de comando Rasatronic/Wise)
- **Capacitores menores (REQ-CMP-004)**: a escolha passa a preferir unidades de cerca de 25 kvar, 3 ou 4 por estágio, em todas as marcas – capacitor grande em PPM a seco esquenta muito (experiência de campo do engenheiro). O ABB volta para 3 × CLMD43 25 kvar 525 V (60525025000BR) por estágio.
- **Trafo de comando (REQ-CMP-005)**: fornecedor Rasatronic ou Wise, transformador isolador monofásico IP-00 sob encomenda, com a potência calculada pela carga. O site da Rasatronic não publica medidas (fabricação sob encomenda): no 3D o trafo continua marcado até chegar o desenho do fornecedor.

## v1.25.2 – 2026-11-22 (componentes reais de catálogo, cabos naturais, aterramento, campo do reator na montagem)
- **Componentes reais (REQ-CMP-002/003)**: códigos, medidas e status conferidos nos sites ABB e Schneider (22/11/2026). Erros corrigidos:
  - ABB: capacitor **CLMD43 (caixa metálica, fabricado no Brasil)** 60525025000BR, 275 × 180 (266 com abas) × 152 mm, 50 mm entre unidades;
    o banco ABB passa a usar 1 × CLMD63 75 kvar (60525075000BR) por estágio, que ocupa menos placa;
  - ABB: contatora **AF52-30-00-13** (a AF50 foi substituída), 55 × 125,5 × 111 mm; seccionadora **OS160GD03** (1SCA114221R1001), 147 × 140 × 130 mm;
    disjuntor geral **XT7S 800 Ekip Dip LS/I 1SDA100826R1** (210 × 268 × 166 mm); relé **CM-PFS.S 1SVR730824R9300** (o código CM-PFE
    antigo não existia e a CM-PFE só vai até 440 V);
  - Schneider: **não existe** VarPlus Can 25 kvar 525 V 60 Hz – passa a **BLRCH200A240B52 (24 kvar 525 V 60 Hz, se.com/br)**, Ø116 × 242 mm;
    BLRCH100A120B52 descontinuado (04/2024); disjuntor geral **ComPacT NS800N nova geração C080N350FM** (210 × 327 × 147 mm);
    relé **RM22TG20** (35 × 90 × 73 mm);
  - disjuntores de comando com código real pela corrente/curva calculada (Acti9 iC60N A9F7…, ABB S200 2CDS25…).
- **Gabinete que cabe o arranjo real**: a plataforma procura o menor gabinete (colunas, largura, profundidade, altura) em que os
  componentes de catálogo cabem sem reprovação, e esse gabinete passa a ser a fonte única para lista, normas e 3D.
- **Cabos naturais (REQ-PNL-030)**:
  - um cabo por fase de **cada** capacitor, calculado pela NBR 5410 para a corrente da lata, subindo pelo vão atrás das latas até a canaleta;
  - reatores com os bornes virados para a **porta traseira** (acesso para aperto e termografia), com terminal de compressão 2 furos aparafusado
    e os n cabos da fase num terminal só;
  - canaletas no verso da placa;
  - raio de curvatura em todos os cabos;
  - faixa própria com perfilado e abraçadeiras para os cabos do cliente subirem até o -Q0.
- **Aterramento (REQ-PNL-031)**:
  - barra PE na frente e atrás;
  - condutor verde-amarelo ou cordoalha para todas as massas: placa, montantes, portas, prateleiras, quadro de cada reator e chapa do compartimento do barramento;
  - PE do cliente;
  - prisioneiro com etiqueta ⏚ em cada ponto (NBR IEC 61439-1 8.4.3).
- **Exaustão real (REQ-PNL-033)**:
  - ventilador ClimaSys NSYCVF850M230PF: 803 m³/h com filtro a 60 Hz, 195 W, recorte 291 × 291 mm, no alto da porta traseira;
  - grelhas de entrada NSYCAG291LPF embaixo;
  - quantidade pelo cálculo térmico;
  - consumo real entra no trafo de comando (antes eram 45 VA por exaustor).
- **Montagem do reator pelo campo magnético FEM (REQ-REA-010)**: distâncias mínimas para aço, cabos de força, comando, outros reatores e porta, com os critérios declarados (ICNIRP 2010 para pessoas). Os valores são aplicados no arranjo e saem no RESUMO.
- **Conferência de capacitores por estágio (REQ-GER-011)**: quantidade, kvar e tensão iguais no cálculo, esquema, DE/PARA, lista, 3D e ET do reator; a conferência também acusa item que sobra na lista.
- Tags só nas vistas da placa, não nas portas abertas (REQ-PNL-029).

## v1.25.1 – 2026-11-22 (conferência cruzada esquema × painel × lista, entrada de cabos, cabos de força do padrão Electric)
- **Conferência cruzada obrigatória (REQ-PNL-028)**: a cada projeto a plataforma confere o esquema elétrico (lista de material e de cabos), o DE/PARA, o painel 2D/3D e a lista de material completa:
  - toda tag do esquema tem que estar no 3D e na lista, e vice-versa;
  - código e modelo iguais;
  - quantidade de capacitores;
  - seções de cabo;
  - ligações do DE/PARA.
  O resultado sai em 01_Engenharia/6_Conferencia_Projeto, vai no RESUMO e segue para a montadora. O verificador de requisitos bloqueia a publicação se houver REPROVADO. Panatlântica ABB e Schneider: 0 reprovado.
- **Fonte única** (as divergências que a conferência achou foram corrigidas na origem):
  - nº de exaustores pelo cálculo térmico (≥ 2 por coluna, o mesmo nº em cada coluna) no esquema, no 3D e na lista;
  - trafo de comando calculado pela carga também no esquema (antes o esquema dizia 500 VA e a lista 630 VA);
  - códigos de botoeiras, sinaleiros, termostatos e reator iguais no esquema e na lista;
  - tags iguais ao esquema no 3D e na lista: barras -R2/-S2/-T2, barra PE -PE2, controlador -A1 e seccionadoras -Qn no DE/PARA, termostatos -B1…-Bn, capacitores -C1…-Cn, sinaleiros -H0…-Hn, exaustores -M1…-Mn.
- **Entrada dos cabos do cliente no disjuntor geral (REQ-PNL-025)**: opção por cima ou por baixo na tela. Quantidade e seção calculadas pela NBR 5410 (cabos em paralelo ≤ 240 mm²); flange, cabos e etiqueta -X0 no 3D e na lista. Panatlântica: 3 × 240 mm² por fase.
- **Padrão Electric (REQ-PNL-026/027)**:
  - cabo (não barra) do barramento geral até cada seccionadora;
  - um cabo por fase de cada capacitor até a saída do reator, com um terminal para os n cabos por fase no borne do reator;
  - cabos de força afastados dos bornes.
- Painel 3D: correção de falha na vista com etiquetas no teto.

## v1.25.0 – 2026-11-22 (2D de montagem cotado, barramento atrás, lista de material completa, banco de componentes)
- **Painel 2D de montagem (novo)**: vistas frontal e traseira sem portas, lateral em corte e topo, vetoriais e COTADAS (largura, altura, profundidade, colunas e altura de montagem de cada fileira), geradas do MESMO modelo do 3D – 2D e 3D nunca divergem. PDF A3 + DXF por camadas (estrutura, placa, componentes, cabos, cotas). Vai para a montadora.
- **Barramento geral atrás da placa**, no alto, em compartimento próprio (chapa separando dos reatores + policarbonato): a porta da frente abre sem expor o barramento – forma de separação 2b (NBR IEC 61439-2). Derivações por barra flexível isolada através de passa-barras.
- **Lista de material completa** (Lista_Material_Completa.xlsx) por marca (ABB, Schneider ou padrão Electric = componentes da Panatlântica 2024): proteção geral com manopla, barramento calculado (DIN 43671 com a temperatura interna), isoladores pelo vão, parafusos 8.8 com arruelas e torque (DIN 43673), derivações, chaves, fusíveis, contatoras, capacitores, reatores, cabos calculados (NBR 5410) com comprimento, terminais de compressão, termocontráteis, passa-cabos, comando (trafo calculado, disjuntores, relé, bornes, ponteiras), PE, pinos de aterramento temporário, indicador de tensão, placas NR-10, canaletas, trilhos, suportes e plaquetas. O que não está confirmado no catálogo sai como "CONFERIR".
- **Banco de componentes** (dados/componentes_db.yaml) – primeira versão por marca, com código, medidas, bobina, torque, fonte e status de venda.
- **Energia incidente**: estudo e etiqueta marcados como PRELIMINAR (o estudo definitivo é o da instalação).
- Gestão: REQ-PNL-023/024, REQ-SEG-013/014 registrados.

## v1.24.3 – 2026-11-22 (segurança NR-10 2026, energia incidente, disjuntor geral e comando calculados)
- **Disjuntor geral -Q0 dentro do painel** com manopla rotativa externa, intertravamento da porta e cadeado (NR-10 10.4.1/10.6.5), calculado: In ≥ 1,30·ΣI dos capacitores, Icu ≥ Icc da barra, disparador LSI. Esquema, lista de material, 3D e checklist atualizados. Panatlântica: 800 A, Icu 36 kA.
- **Trafo de comando calculado pela carga**: retenção de todas as bobinas, controlador, exaustores, sinaleiros e relé, mais o pior instante de manobra, com disjuntores de primário e secundário. Panatlântica: 630 VA.
- **Cabos pela NBR 5410**: capacidade × fator de temperatura do ar dentro do painel × fator de agrupamento na canaleta. Panatlântica: 70 mm² nos estágios e 25 mm² do reator aos capacitores.
- **Barramento geral único** atravessando as colunas, num compartimento com policarbonato (IPXXB, forma 2b); barra PE com cordoalhas; pinos de aterramento temporário; indicador de presença de tensão; zona de comando separada.
- **Energia incidente IEEE 1584-2018** (módulo arcflash da Plataforma de Estudos, licença MIT): estudo por cenário (entrada, barramento, estágio), comparação com e sem disjuntor geral, etiqueta de arco para a porta. Na Panatlântica o barramento fica com 2,0 cal/cm² com o disjuntor geral, contra 19,9 cal/cm² sem ele. O tempo da proteção do cliente (500 ms) é premissa a confirmar.
- **Nova NR-10** (Portaria MTE 737/2026, vigência 01/06/2027) aplicada já: checklist de projeto com Check na folha de normas.
- **Painel 3D**:
  - reator REAL (as mesmas peças do STEP do fabricante);
  - disjuntor geral, comando, bornes, PE, retorno reator → capacitores e plaquetas com as tags do esquema;
  - altura automática de 2200 mm quando 2000 mm não dá folga.
- Reator: a busca agora inclui candidatos que cabem em colunas de 800 mm e avisa quando não cabe; comparação com o reator antigo é só referência (REQ-REF-003/004).
- Gestão: 91 requisitos; conversa de 22/11 registrada literalmente em gestao/conversas; normas aplicáveis em gestao/NORMAS_APLICAVEIS.md.

## v1.24.2 – 2026-11-22 (painel montável + biblioteca de painéis aprovados)
- **Componentes com a forma do catálogo** (envelope de catálogo, detalhes proporcionais): capacitor com friso, etiqueta, bloco de terminais e resistor de descarga; chave NH Fupact com base, tampa porta-fusíveis, janelas e punho; contatora TeSys escalonada com bornes, janela de indicação e A1/A2; reator com núcleo laminado, quadros em U zincados, tirantes, bobinas com enfaixamento, saídas em barra de cobre e caixa do termostato.
- **Arranjo revisado como montador**:
  - fileiras com folgas IGUAIS em toda a altura da placa (sem vazio concentrado);
  - chaves e contatoras espalhadas por igual na largura (ar e ferramenta);
  - capacitores espalhados na largura toda, no máx. 2 fileiras na profundidade (3ª fileira não dá acesso ao terminal);
  - reatores afastados por igual e prateleiras distribuídas na altura;
  - placa posicionada pela profundidade que o reator precisa atrás.
- **Barras, cabos e canaletas montáveis**: barramento sobre isoladores, cordoalhas barra→chave, cabos chave→contatora pela canaleta, passa-cabos na placa, cabos amarrados no verso da placa até as saídas do reator (rota ortogonal), canaletas horizontais entre fileiras e verticais nas laterais.
- **Verificações de montagem com Check**: folga entre fileiras, afastamento lateral, profundidade dos capacitores, ocupação da placa (50–90 %), profundidade e afastamento dos reatores.
- **Biblioteca de painéis aprovados (motor de experiência)**: botão "Aprovar painel" na tela do banco/sintonizado. O arranjo vai para BIBLIOTECA_PAINEIS no Drive e o próximo projeto parte do último aprovado compatível. O layout_painel.json de cada projeto registra de onde partiu.
- Gestão de requisitos: REQ-PNL-011…014, REQ-GER-008/009, REQ-SEG-007/008 registrados; verificador com os testes novos de montagem e da biblioteca.

## v1.24.1 – 2026-11-22 (gestão de requisitos do engenheiro + painel na concepção AGCO)
- **Gestão de requisitos (pasta gestao/)**: tudo que o engenheiro ensina vira registro, não fica solto no chat.
  - REQUISITOS.yaml / Registro_Requisitos.xlsx: 67 requisitos com palavras, fonte, onde a plataforma atende, teste e Check.
  - REFERENCIAS_PROJETOS.yaml: AGCO, CVI, Pirelli, PLASBIL, Panatlântica 2024, Cootrans, TECHNIP, ALCAST, Google Fotos, ABB/Schneider – lições e requisitos ligados.
  - REVISOES.md com a análise de cada versão; verificador automático (gestao/verificar_requisitos.py) que bloqueia a publicação quando um requisito crítico marcado como atendido falha ou regride.
  - CLAUDE.md: qualquer sessão de IA é obrigada a ler e atualizar o registro.
  - Cópia em ATUALIZACOES-MELHORIAS\GESTAO.
- **Painel 3D refeito na concepção do layout AGCO (SolidWorks) e do painel real da Panatlântica**:
  - placa de montagem ÚNICA no meio, dupla face: frente com capacitores, contatoras, chaves NH e barramento; trás com reatores em prateleiras pretas e cabos subindo;
  - portas frontais e traseiras, venezianas, exaustores no teto, controlador e sinaleiros na porta;
  - 6 folhas A3 com grade: fechado frente/fundo com cotas → portas abertas → topo com abertura das portas → sem chapas → placa frente/trás → vistas frontal/lateral/traseira + verificações com Check.
- **Achado (registrado em REQ-REA-002)**: o reator de 50 kvar sai maior que o Cootrans instalado na Panatlântica porque nenhum candidato passa no teto de perdas e a escolha cai no de menor perda (o maior). A correção vem na próxima versão.

## v1.24.0 – 2026-11-22 (painel 3D com medidas reais e gabinete pelo tamanho do reator)
- **Gabinete dimensionado pelo reator real**: a largura das colunas agora sai das medidas do reator Electric calculado por elementos finitos (largura × profundidade × altura). Se os reatores não cabem em colunas de 800 mm, a plataforma escolhe a menor largura total entre colunas de 800/1000/1200 mm e avisa. No teste Panatlântica (reator 412 × 284 × 357 mm) o painel passou de 1600 para 2000 mm (2 × 1000) – antes os reatores não cabiam.
- **Painel 3D (novo, 05_Desenhos/4_Painel_3D)**: 2 folhas A3 com carimbo Electric e 8 vistas – fechado frente e fundo, portas abertas, sem chapas (estrutura), placa de montagem com componentes e reatores atrás, vistas frontal, lateral e traseira – e as dimensões gerais. Componentes só com medida de catálogo (dados/dimensoes_componentes.yaml) ou do FEM do reator; o que não tem medida confirmada sai em vermelho e listado como "a confirmar", nunca chutado.
- Tabela de **verificação do arranjo físico com Check** na folha: fileira de seccionadoras/contatoras cabe na placa, altura dos reatores por coluna, profundidade placa + reator + folga de ar.
- O painel 3D vai para a montadora (03_Fornecedores) e entra inteiro no relatório consolidado (teste: 179 páginas, nenhum "NÃO INCLUÍDO").

## v1.23.4 – 2026-11-22 (teste de fogo: harmônicas que só existem em gráfico)
- No teste de fogo a IA avisou que os espectros de harmônicas do relatório RTM só existem como FIGURA (sem tabela) e ficaram de fora. Agora a plataforma extrai as figuras dos PDFs anexados e manda a IA abrir e ler os valores pela escala do gráfico (THD e cada ordem), registrando nas observações que foram lidos da figura.
- Início do catálogo de dimensões reais dos componentes (dados/dimensoes_componentes.yaml), cada medida com a fonte do catálogo – base do novo desenho 2D/3D do painel.

## v1.23.3 – 2026-11-22 (teste de fogo pela tela – Panatlântica com o relatório original)
- **Bug corrigido**: com o relatório original (banco de 300 kvar em operação durante a medição, FP sem o banco não medido) a leitura dava "25 kvar" – o kvar pelo FP não era calculável e o banco existente era subtraído de zero. Agora é SUBSTITUIÇÃO no mesmo porte (300 kvar) e, com folga Electric, 8 × 50 = 400 kvar (igual ao projeto real).
- A marca pedida no e-mail ("componentes todos Schneider") é lida pela IA e já vem selecionada em "Marca dos componentes".

## v1.23.2 – 2026-11-22 (identidade Electric nos 3 filtros – senoidal igualado)
- Filtro senoidal com o mesmo padrão do banco/sintonizado: **folha de dados + verificação de normas com Check** no mesmo PDF e na mesma pasta (01_Engenharia/5_Normas_Folha_de_Dados, cópia em 02_Cliente) – verificações do dimensionamento (motor NEMA MG1 Pt.30/31 e IEC TS 60034-25, inversor, capacitor IEC 60831/61071, térmico) + painel IEC 61439 (isolação calculada; IP/IK/dielétrico/rotina comprovados no recebimento).
- Coluna **Check com utilização %** em todas as tabelas de verificação do senoidal: memorial, RESUMO (agora tabela, igual ao banco), planilha BOM (aba Verificações pintada), térmico e modo comum.
- Relatório consolidado: decks ATP da dupla checagem do senoidal e scripts .bat transcritos; desenhos .xml do ATPDraw apontam para a figura do circuito – conferência sem nenhum "NÃO INCLUÍDO" (teste A&W 269 A: 219 páginas).

## v1.23.1 – 2026-11-22 (biblioteca de referências)
- "📚 Biblioteca de referências (projetos antigos)": informe a pasta de um projeto antigo (mesmo bem funda no Drive) e a plataforma copia só os documentos (PDF, Word, Excel, e-mail, CAD, ATP/PTW; até 25 MB; sem fotos e vídeos) para %LOCALAPPDATA%\FSEN\referencias, com o caminho original no nome do arquivo e um índice – para a IA estudar os projetos reais (CVI, PLASBIL, Pirelli, AGCO). Botão para apagar as cópias e liberar espaço. O Drive não é alterado.

## v1.23.0 – 2026-11-22 (no nível ABB/Schneider: folha de dados + verificação IEC 61439/61921; sintonizado robusto)
- **Folha de dados com valores garantidos** (banco dessintonizado e filtro sintonizado), no estilo dos catálogos ABB/Hitachi APCQ e Schneider VarSet: tensão, kvar e estágios, sintonia, DHTv admissível e na barra, capacitores, reatores, manobra e proteção, controlador (DHT, alarmes de DHT/temperatura, contador de manobras, Modbus RS-485), Icw, invólucro (IP31/IP54, IK10, IPXXB com porta aberta, RAL 7035), ventilação, perdas, transitórios e normas.
- **Verificação de projeto IEC 61439-1/2 e conformidade IEC 61921 com Check** em todo projeto: isolação e escoamento (Tab. 1/2), temperatura interna × categoria do capacitor e vazão (IEC 60890), curto-circuito na barra × Icw e fusíveis, coordenação tipo 2, sobretensão/sobrecorrente do capacitor, descarga ≤ 75 V/180 s, inrush ≤ 100·In, contatora × pico, termostato por reator, bloqueio de religamento. O que só se prova com ensaio/declaração (IP, IK, dielétrico, rotina) sai como ATENÇÃO "comprovar no recebimento (FAT)" – nunca aprovado sem prova.
- Saída: 01_Engenharia/5_Normas_Folha_de_Dados (cópia em 02_Cliente), tabela no RESUMO e no consolidado.
- **Filtro sintonizado – construção**: "Padrão" (reator trifásico + capacitor trifásico seco PPM, ex. TDK série F) ou "Robusta" (ex. Pirelli Gravataí: 3 reatores monofásicos de 2 colunas por ramo + capacitor trifásico impregnado em óleo). Vai para a proposta e a folha de dados.

## v1.22.0 – 2026-11-22 (coluna de CHECK em todo resultado)
- Padrão novo (fsen/checagem.py): todo resultado de simulação/cálculo leva **Check** – **APROVADO** (utilização < 90 % do limite, verde), **ATENÇÃO** (90–100 % ou critério de aviso violado, âmbar), **REPROVADO** (acima do limite obrigatório, vermelho), **INFO** (caso mostrado de propósito, cinza) – sempre palavra + cor, com a **utilização %** (valor ÷ limite), como nos softwares de estudo (alertas marginal/crítico) e nas tabelas de verificação conforme/não conforme.
- Transitórios: tabela do RESUMO com Check e observação (o que pegou e quanto %), planilha com Utilização (%) e Check pintados, comparação Plataforma × ATP com Check, e selo de Check em cada figura.
- Banco/filtro: tabela "Verificações (check)" no RESUMO – limites do capacitor (IEEE 18), elevação de temperatura do reator, ressonância × harmônicas presentes e DHTv na barra (IEEE 519); memorial com coluna Check nos limites do capacitor.
- Relatório consolidado: células de Check pintadas (verde/âmbar/vermelho/cinza).

## v1.21.2 – 2026-11-22 (espectros sempre com a coluna THD)
- Padrão Electric: **todo espectro de harmônicas tem a coluna THD** (distorção harmônica total) antes das ordens. Banco/filtro: corrente no estágio e tensão no capacitor com THD em barra e valor; estágios iguais aparecem uma vez só ("Estágio(s) 1–8"). Filtro senoidal – comparação Python × ATP: barra THD de cada um à esquerda do espectro (o espectro principal já tinha a tabela de DHTv por ponto).

## v1.21.1 – 2026-11-22 (consolidado: TUDO dentro + conferência arquivo a arquivo)
- Entram também **todas** as figuras e folhas de desenho (folhas do reator, corte 3D, folhas do esquema elétrico), os **decks ATP** de cada caso de transitório (texto completo) e todos os dados de entrada/resultados (JSON).
- O índice virou **conferência**: cada arquivo da pasta aparece com "onde está neste relatório" (página do conteúdo, página do anexo, ou o PDF que tem o mesmo desenho do DXF/QET, a vista 3D do STEP e a tabela Plataforma × ATP dos .pl4). Se algum arquivo ficar de fora aparece **NÃO INCLUÍDO** e o log avisa.
- Marcadores do PDF para cada documento, planilha e figura transcritos (navegação rápida). Cópias do mesmo arquivo em pastas diferentes (ex.: listas na pasta da montadora e em 05_Desenhos) entram uma vez só.
- As pastas por fornecedor/análise continuam iguais – servem para mandar a cada um só o que é dele.
- Exemplo Panatlântica ABB: 174 páginas, todos os 79 arquivos incluídos.

## v1.21.0 – 2026-11-22 (relatório consolidado com TUDO)
- O relatório consolidado (00_RELATORIO_CONSOLIDADO_*.pdf) agora traz no corpo o **conteúdo completo** de tudo o que a plataforma gera fora de PDF, nos 3 tipos de filtro: planilha de transitórios (critérios por caso e comparação **Plataforma × ATP** grandeza a grandeza), proposta técnica e comercial, planilhas ESTAGIO, especificações do reator/indutor para cada fornecedor, ET do painel (Word e Excel), lista de material/bornes/cabos, lista DE/PARA, planilha de resultados medidos, resultados numéricos do reator (verificação independente e análise avançada) e os textos dos e-mails. Os PDFs continuam anexados com marcadores. Só ficam de fora, listados no índice, os arquivos de CAD/ATP (DXF, STEP, QET, .pl4). Exemplo Panatlântica ABB: de 76 para 91 páginas.

## v1.20.1 – 2026-11-22 (dupla checagem Panatlântica Schneider: Plataforma = ATP)
- Primeira dupla checagem real no ATP (Panatlântica tudo Schneider): picos de corrente, I²t, tensão no capacitor e na barra bateram em até 0,45 % em todos os casos. Só a "tensão entre contatos" divergia porque era medida fase-terra: o capacitor BT é **trifásico em Δ, sem referência de terra** – aberto, fica como uma bateria entre fases e o potencial em relação à terra não é definido pelo circuito. Agora é medida **entre fases** (tensão da barra no par menos a tensão do lado do capacitor no mesmo par = rede em oposição à carga presa) e só nos casos de abertura. No filtro senoidal continua a análise de modo comum (alta frequência: capacitâncias à terra importam).

## v1.20.0 – 2026-11-22 (transitórios eletromagnéticos + marca dos componentes – dessintonizado e sintonizado)
- **Estudo de transitórios em todo projeto de banco dessintonizado e filtro sintonizado**, com o mesmo método do ATP-EMTP (regra trapezoidal, passo fixo, regime inicial fasorial, chave que abre no zero de corrente) e **dupla checagem no ATP**: a plataforma gera um deck .atp por caso, roda o ATP instalado em segundo plano e compara os picos (±3–8 %). Casos (IEEE 1036, IEEE C37.012, IEC 60831-1, IEC 60871 e práticas ABB/Schneider): energização do 1º estágio no pior ângulo (varredura 0–360°), back-to-back (último estágio com os demais ligados), **quantos estágios podem ligar ao mesmo tempo**, dispersão dos polos da contatora, desenergização (tensão entre contatos e carga residual), reacendimento, religamento com o capacitor carregado (mostra o bloqueio necessário no controlador) e regime permanente com as harmônicas da carga.
- Cada componente é conferido em cada caso: contatora (pico de fechamento × catálogo), fusível (I²t × I²t de fusão), disjuntor (pico × disparo magnético), capacitor (2√2·Un e 100·In – IEC 60831-1), reator (pico × Isat), barra (sobretensão × inversores e equipamentos BT), resistor de descarga (75 V em 3 min e bloqueio de religamento até 10 % de Un).
- **Contatora comum AC-3/AC-1 × AC-6b**: a plataforma diz qual serve, com o caso que decidiu (Schneider FAQ FA408331 e ABB 1SBC101140C0203: com reator em série não precisa de contatora para capacitor).
- **Marca dos componentes** (Padrão Electric, ABB, Schneider, Siemens, WEG, Epcos): capacitores da marca entram no cálculo da sintonia; contatora, seccionadora-fusível, fusíveis, controlador, relé de falta de fase, botões, termostatos e ventiladores da marca vão para o esquema elétrico e a lista de material. O **reator é sempre Electric**. Códigos não confirmados no catálogo atual saem marcados "(conferir código)". A pasta do projeto leva o nome da marca (ex.: …_Schneider_…).
- Saídas: 01_Engenharia/4_Transitorios (formas de onda de cada caso, planilha de critérios e Python × ATP, decks .atp), seção no RESUMO e no relatório consolidado.

## v1.19.0 – 2026-11-22 (relatório consolidado – tudo num PDF só)
- Cada projeto (filtro senoidal, banco dessintonizado e filtro sintonizado) passa a ter, na raiz da pasta, o **00_RELATORIO_CONSOLIDADO_<código>.pdf**, para ler tudo de uma vez: capa e sumário com a página de cada parte; resumo do projeto; **como o projeto foi decidido** (critério aplicado, observações da leitura da IA, premissas e dados faltantes a confirmar, de onde saiu cada número); painel (dimensões, perdas, ventilação, termostatos); figuras principais (espectro, varredura, reator/indutor 3D, campo FEM, mapa térmico); índice de todos os arquivos gerados por pasta; e, em anexo, todos os PDFs do projeto (relatório técnico, memorial, auditoria, reator/indutor, desenhos, layout, esquema elétrico, etiquetas), com marcadores no PDF para navegar.
- A tela mostra o caminho do relatório consolidado logo abaixo de "Projeto gerado em …".

## v1.18.7 – 2026-11-22 (teste de fogo: campos da tela atualizam após a leitura)
- Banco dessintonizado / filtro sintonizado: depois de "Ler solicitação e medições", os campos de "2. Dados" (cliente, tensão, estágios…) continuavam mostrando os valores anteriores (380 V, 25 + 50 + 50), embora a prévia já estivesse certa (400 kvar, 415 V). Ao mexer em qualquer campo, os valores antigos voltavam por cima da leitura. Agora os campos são recriados a cada leitura e mostram o que foi lido.

## v1.18.6 – 2026-11-22 (teste de fogo Panatlântica: substituição no mesmo porte)
- Quando já existe banco e o reativo calculado pelo FP cabe nele, o projeto é de **substituição no mesmo porte do banco existente** (antes usava o kvar calculado pelo FP com a potência P95). Em carga pulsante, como o gerador de solda da Panatlântica, o cálculo pelo FP deu 174 kvar, mas o banco de 300 kvar em operação é o reativo real da carga (257–292 kvar indutivos na entrada). Agora: reativo medido = 300 kvar; com folga Electric = 8 × 50 = 400 kvar, igual ao projeto real.

## v1.18.5 – 2026-11-22 (atalho sempre abre a versão mais nova)
- Correção achada no teste de fogo: o atalho **"FSEN Filtros"** apontava para a pasta da versão em que foi criado (ex.: FSEN_plataforma_v1.18.2) e continuava abrindo aquela versão. Agora o ABRIR_FSEN.bat, de qualquer pasta de versão, passa sempre para a pasta atualizada `PROGRAMAS\FSEN_v1.7.1` e refaz o atalho apontando para ela. Quem já tem o atalho antigo passa a abrir a versão nova sem fazer nada.

## v1.18.4 – 2026-11-22 (termostato de sobretemperatura no esquema)
- **-BT2 55 °C no esquema elétrico** do banco dessintonizado e do filtro sintonizado: termostato NF do painel em série na cadeia de habilitação (-S0 emergência → -K0 falta de fase → **-BT2** → -S1 manual/auto). Se o ar interno passar de 55 °C (limite dos capacitores), o banco inteiro desliga; religa sozinho ao esfriar. O -B0 35 °C continua ligando os exaustores.
- -BT2 entra na lista de material, na lista DE/PARA de fios (-K0:14 → -BT2:1, -BT2:2 → -S1:13), nas etiquetas e na lista de plaquetas ("SOBRETEMPERATURA DO PAINEL").
- Desenho da folha do controlador: o fio do comum das saídas do controlador agora passa abaixo do L-HAB, sem parecer ligado antes da chave -S1.

## v1.18.3 – 2026-11-22 (fundo branco padrão; versões dos programas)
- **Fundo branco por padrão**; no topo da tela, ao lado da 🛟 Ajuda, a chave **🌙 Fundo escuro** (a escolha fica lembrada no computador).
- **ℹ️ Sobre / versões dos programas** no fim da barra lateral: versão da plataforma, Python, sistema, bibliotecas (Streamlit, NumPy, SciPy, Matplotlib, ezdxf, NGSolve, CadQuery, pywebview…), Claude Code e ATP encontrados neste computador.

## v1.18.2 – 2026-11-22 (abre como programa; ajuda visível)
- **Abre como PROGRAMA, não no navegador**: o ABRIR_FSEN.bat agora abre uma janela própria "FSEN v… – Filtros e Bancos" (janela nativa do Windows via pywebview; se não der, Edge/Chrome em modo aplicativo – sem abas e sem barra de endereço). A janela preta fecha sozinha e, ao fechar a janela do programa, tudo se encerra. Na primeira vez cria o atalho **"FSEN Filtros"** na área de trabalho.
- **Botão 🛟 Ajuda no canto superior direito** de todas as telas (antes ficava escondido no fim da barra lateral): pergunta ao assistente, explicar erro, passo a passo da tela e novidades da versão.
- Menu "Deploy" do Streamlit escondido.

## v1.18.1 – 2026-11-22 (ajuda em todas as versões)
- A ajuda passa a ser regra permanente: antes de publicar qualquer versão, `validacao/verificar_ajuda.py` confere que TODO campo e botão tem dica (hoje 142 dicas, 0 faltando) – versão com campo sem dica não é publicada.
- Na 🛟 Ajuda da barra lateral aparece **"Novidades desta versão"** (o que mudou e como usar), para quem atualiza saber o que há de novo sem perguntar.
- Completadas as dicas que faltavam (senoidal avançado, histórico/catálogo, ajuste manual, seletor de pastas).

## v1.18.0 – 2026-11-22 (ajuda embutida para usuários novos)
- **Dica em todos os campos**: passar o mouse no "?" mostra o que o campo faz, de onde vem o valor e o padrão Electric (≈ 130 campos das telas de filtro senoidal, banco dessintonizado, filtro sintonizado, ajuste manual e conferência). As dicas ficam num só lugar (`fsen/ajuda.py`, DICAS) e entram automaticamente em qualquer campo novo que tenha o mesmo nome.
- **🛟 Ajuda na barra lateral**: passo a passo da tela aberta (o que fazer agora e depois) + **assistente**: pergunta livre ("por que deu 400 kvar?", "o que é FD?"), respondida pela mesma IA da leitura de pedidos, sabendo a tela, o que foi preenchido, a justificativa/lacunas da leitura e o último erro. Sem IA, mostra as dicas relacionadas.
- **Erros explicados**: todo erro mostrado na tela é registrado em `%USERPROFILE%\.fsen\erros.log` e ganha o botão "Explicar este erro" (causa provável e o que fazer). Perguntas e respostas ficam em `.fsen\ajuda_historico.jsonl` – mostram ao desenvolvedor as dúvidas mais comuns para melhorar as dicas.

## v1.17.4 – 2026-11-22 (painel calibrado nos projetos reais)
- Largura do gabinete pela tabela de dimensionais da IFG (BCD 50 kvar/estágio) e pelos projetos executados: acesso frontal/traseiro (prof. 800) ≈ 200 mm por estágio em módulos de 400 mm, mín. 800 (4 → 800, 6 → 1200, 7–8 → 1600, 10 → 2000, 12 → 2400); acesso só frontal (prof. 400) ≈ 320 mm por estágio. Colunas/portas de até 800 mm. Confere com AGCO 300 kVAr 7 est. (2000 × 1600 × 800) e Panatlântica 400 kVAr 8 est. (2000 × 1600 × 800).
- Desenho interno no padrão do layout Electric Panatlântica 2024: na frente UMA placa de montagem por toda a largura, comando no topo e os estágios em faixas verticais lado a lado (chave NH, contatora, capacitores embaixo); atrás reatores em grade 2 × 2 por coluna em duas prateleiras, exaustores no topo.
- Tela: opção "Acesso ao painel" (frontal/traseiro × frontal). `dados/referencias_paineis.json` com os dimensionais da IFG e os gabinetes dos projetos reais.

## v1.17.3 – 2026-11-22 (montante: reativo medido × folga Electric – escolha do engenheiro)
- Novo seletor na tela do banco/filtro sintonizado: "Reativo das medições (sem folga)" (padrão) ou "Com folga Electric (crescimento + perdas do trafo + N-k)". A plataforma calcula sempre os dois e escreve o outro como referência na justificativa (ex.: Panatlântica – medido 300 kvar; com folga seria 400 kvar = 8 × 50). Vale para dessintonizado e sintonizado (no sintonizado os módulos são repartidos entre as ordens).

## v1.17.2 – 2026-11-22 (critério Electric de folga do banco)
- Montante do banco = maior entre (a) necessário × (1 + folga de crescimento, padrão 15 %) + perdas reativas do trafo quando a medição foi na BT (magnetização ~1 % + Z % × carregamento²) e (b) critério N-k: perdendo k estágios ainda sobra o necessário (N-2 a partir de 250 kvar, N-1 abaixo). Arredondado em módulos IGUAIS de 50 kvar (qualquer estágio perdido vale o mesmo).
- Validado no caso real Panatlântica TR 1500 kVA 415 V: necessário 300 kvar → 300 × 1,15 + 19 = 364; N-2 = 400 → 8 × 50 = 400 kvar, igual ao projeto da Electric (2024). Estágio: 3 × 25 kvar 525 V, Nr 3,5 (210 Hz), 796 µH, I60 71 A – iguais à planilha ESTAGIO 50KVAR 415V.
- Tela do banco: quadro "Critério de folga do banco" (folga %, estágios de reserva automático/0–3, medição na BT).

## v1.17.1 – 2026-11-22 (teste prático Panatlântica TR 1500 kVA 415 V)
- Leitura do pedido: quando a IA traz o montante total necessário e um banco existente que já cobre esse montante, a plataforma trata como SUBSTITUIÇÃO (painel novo do mesmo porte) e avisa para confirmar o escopo – antes descontava o existente e caía em 50 kvar.
- Lista de material do gabinete: IP 42 (padrão das propostas Electric).

## v1.17.0 – 2026-11-22 (módulo de painel – banco dessintonizado e sintonizado)
- **Gabinete no padrão Electric/AGCO** (`fsen/painel_gabinete.py`): capacitores NA FRENTE, reatores ATRÁS, compartimentos separados por chapa divisória vertical (como AGCO Ibirubá e filtros CVI); colunas de 800 mm com até 4 estágios, profundidade 800, altura 2000. Calibrado com o painel AGCO 300 kVAr 380 V (IFG: 2000 × 1600 × 800).
- Regras dos fabricantes (guia Schneider de cubículos de correção de FP / EN 61921): reator nunca abaixo do capacitor; ar entra embaixo (venezianas das portas, área calculada: 100 cm² até 100 kvar) e sai pelos exaustores no teto, sobre os reatores; termostatos -B0 35 °C (liga exaustores) e -BT2 55 °C (desliga o banco); folgas de 30 mm entre capacitores/fases e 100 mm do exaustor.
- **Ventilação IEC 60890** (vazão = 3,1·P/ΔT, rendimento do exaustor com filtro 0,70): perdas de reatores (P_max do dimensionamento), capacitores, contatoras, fusíveis e comando; escolha de nº e vazão dos exaustores; temperatura interna estimada; aviso se passar de 55 °C.
- **Desenhos do gabinete** (`fsen/painel_desenho.py`, PDF vetorial + DXF por camadas, mesmo carimbo dos esquemas): layout externo (frontal com portas e itens da porta, lateral, superior com exaustores), frente sem porta (placas de estágio: chave-fusível -FF, contatora -K, capacitores -C) e traseira sem porta (reatores -L em prateleiras), corte lateral com chapa divisória e fluxo de ar, isométricas com e sem portas.
- **Lista de plaquetas** no modelo das montadoras (FEMSA/Novemp): item, tipo (A 150×45, B 80×30, C 60×20, E 35×15 – acrílico 3 mm, fundo preto, letras brancas), quantidade e inscrição; tags iguais às do esquema elétrico. **Lista de material do gabinete** (gabinete, portas, chapa divisória, placas, prateleiras, exaustores, termostatos, barramentos, olhais).
- O pacote do banco grava `05_Desenhos/3_Layout_Painel` e copia o layout para `03_Fornecedores/2_Painel_Montadora`; a ET do painel passa a citar o gabinete calculado (dimensões, exaustores, termostatos).
- Referências levantadas: `dados/referencias_paineis.json` (padrão Electric BCD 2016 TECHNIP, reator sintonizado monofásico Cootrans 2016, projetos de montadora STW/FEMSA/CVI/Veolia/AGCO/Bunge/STIHL, filtros MT VALE/ALIANÇA).
- Pendente: termostato -BT2 55 °C ainda não desenhado no esquema elétrico; componentes desenhados como blocos (desenhos de fabricante virão com o banco de componentes); filtro senoidal ainda com o gabinete antigo.

## v1.16.3 – 2026-11-22 (motor de desenho próprio, treinado no EPLAN)
- Decisão: os esquemas são desenhados pelo MOTOR DA PLATAFORMA (não dependem do QElectroTech instalado); o .qet continua sendo gerado como formato aberto para quem quiser editar no QET.
- **Estilo aprendido dos PDFs do EPLAN** (`fsen/eplan/estilo.py`, `dados/estilo_eplan.json`): a plataforma mede os PDFs vetoriais exportados do EPLAN (traços, fonte, alturas de texto por função, cores, nº de colunas) e desenha com esses valores. Treinado com os 2 projetos AGCO Ibirubá (35 folhas): traço 0,25 mm (fino 0,13, grosso 0,35), fonte Tahoma, tag 3,11 mm, borne/dados/referência 2,24 mm, seção 1,61 mm, azul/vermelho/verde do EPLAN, 10 colunas. Mais projetos EPLAN lidos = padrão mais firme (`estilo.aprender([pdfs])`).
- **Conferência automática do desenho** a cada folha: textos sobrepostos e fio passando por cima de texto; o resultado vai para o log ("Conferência do desenho: N sobreposições"). A colocação das seções procura lugar livre ao longo do fio (dos dois lados); sem lugar, a seção vai para uma legenda da folha (e está na DE/PARA).
- Folha com 10 colunas (como as do EPLAN); nº dos bornes à direita do fio (não ficam sobre o fio); espelho de contatos à direita do fio da bobina.
- Controlador de 12 saídas: saídas 7–12 numa segunda folha ("CFP – saídas 7 a 12"), com continuação indicada (→ /folha) – antes as 12 bobinas saíam da folha.
- Filtro senoidal: PE do borne de entrada contornando o banco; descida do PE dos indutores fora da área do banco; nota do banco em duas linhas.

## v1.16.2 – 2026-11-21 (desenho no padrão gráfico do EPLAN)
- PDF dos esquemas (três filtros) redesenhado no padrão gráfico dos projetos EPLAN da Electric (AGCO): traço fino uniforme de 0,25 mm; barramentos em azul com ponto de derivação vazado; ponto preto só onde há derivação real (3+ condutores); seção marcada com traço oblíquo e texto vermelho só no último condutor do grupo (sem texto ao longo de cada fio); número do borne junto de cada terminal (1/2, 3/4, 5/6, A1/A2…); tag à ESQUERDA do símbolo em azul, dados embaixo em preto, referência cruzada em verde; neutro em azul, PE em verde; fiação de comando com nota geral de seção e cores (como no EPLAN) em vez de marcar fio a fio; moldura tracejada de local (+PAINEL).
- **Filtro senoidal: inversor (-U1), cabo blindado de entrada (-W1), cabo blindado de saída (-W2) e motor (-M) desenhados** na folha de força, fora da moldura do painel, com formação do cabo, comprimento, blindagem aterrada 360° e dados do motor; bornes PE de entrada/saída (-X1:PE, -X2:PE) ligados à barra PE. Os elementos externos não entram na DE/PARA nem nas plaquetas (vão na lista de cabos externos).
- Símbolos novos: inversor de frequência, motor trifásico, cabo multipolar blindado.

## v1.16.1 – 2026-11-21 (lista DE/PARA e etiquetas – todos os filtros)
- **Lista DE/PARA** (`fsen/eplan/etiquetas.py`) gerada do próprio esquema, para filtro senoidal, banco dessintonizado e filtro sintonizado: um registro por FIO FÍSICO – nº do fio (o do desenho ou folha.sequência), DE (tag:borne), PARA (tag:borne ou barra), seção e cor do condutor desenhado, tipo (força / comando / PE), folhas.
  - Monta os fios pela topologia do desenho: cada ponto de ligação é absorvido pelo borne vizinho de maior seção (onde os terminais se encontram); barramentos de cobre (-R2/-S2/-T2, -PE2/-PE) em estrela; potenciais que continuam em outra folha (L220/N220 do trafo de comando) ligados entre folhas.
  - PE: carcaças dos capacitores pela barra PE do desenho; massas (reatores, porta, placa, estrutura, bornes PE) com o condutor de proteção da NBR 5410 (tab. 58).
- **Etiquetas**: de fio (uma em CADA ponta: nº do fio + destino da outra ponta), de componente (plaqueta com a tag IEC 81346 + função na porta – "ESTÁGIO 1 LIGADO", "MANUAL – 0 – AUTOMÁTICO", "EMERGÊNCIA"… – ou descrição na placa de montagem), de cabo externo (alimentação, TC do cliente; no senoidal: inversor, motor, 220 V, alarme) e placa de identificação do painel.
  - Saídas: `Lista_DePara_Etiquetas_<código>.xlsx` (abas DE-PARA, Etiquetas fios, Etiquetas componentes, Etiquetas cabos, Como usar – colunas Linha1/Linha2 para importar no software da impressora Brady/Hellermann/Phoenix) e `Etiquetas_<código>.pdf` (DE/PARA + folhas de etiquetas para imprimir/conferir). A lista de conexão do PDF do esquema usa os mesmos números.
- **Filtro senoidal com esquema no mesmo modelo QElectroTech** (`fsen/eplan/senoidal_qet.py`): força (X1 do inversor → -L1 [→ -L2] → X2 para o motor, banco de capacitores em blocos de 3, barra PE com as massas), comando (X3 220 V → -F1 → -B0 → ventiladores -M1..; alarme do termostato do indutor -B1 em X3:3/4). Sai em .qet + PDF + DXF + DE/PARA + etiquetas, em 05_Desenhos/1_Esquema_Eletrico e na pasta 04_Montadora.
- Esquema do banco: cabo/barra da chave geral dimensionado; trafo de comando ligado aos potenciais L220/N220 das folhas de comando; neutro do comando em azul (AZ).
- Correção: nomes dos bornes de elemento girado (QET) pela posição original no símbolo.

## v1.16.0 – 2026-11-21 (painel – parte 2: esquema no padrão AGCO + Plataforma de Estudos)
- **Esquema elétrico no padrão do projeto AGCO Ibirubá (EPLAN)**, montado como **projeto QElectroTech** (`fsen/eplan/qet.py`, `banco_qet.py`) com os componentes OFICIAIS da biblioteca do QET (licença CC-BY em `qet_elementos/LICENCA_ELEMENTOS_QET.txt`) e símbolos próprios onde a biblioteca não tem (reator trifásico, capacitor trifásico, controlador BR6000, relé falta de fase).
  - Sequência de folhas da AGCO: capa, índice, alimentação e distribuição (X0, -Q0, barramentos -R2/-S2/-T2, -F01 → -K0 falta de fase, -F02 → -T1 220 V), estágios (2 por folha; 1 por folha quando o estágio tem mais de 4 capacitores), controlador (-S0, -K0, -S1, -U1, TC do cliente X1, termostatos -Bn, bobinas -Kn), sinalização e ventilação (-H1.., -B0, -M1..), régua de bornes, lista de conexão e lista de peças.
  - Referências cruzadas contato ↔ bobina, marcação dos fios como nos desenhos EPLAN da Electric (PT 16 mm², VM 1,5 mm², VD/AM), carimbo Electric com logotipo.
  - Saídas: **.qet** (abre e edita no QElectroTech 0.9/0.100 – conferido abrindo no QET: folhas, componentes, condutores e rótulos), **PDF**, **DXF** (AutoCAD) e **XLSX** (lista de conexão, bornes, peças para cotação). O usuário não precisa usar o QET: a plataforma gera tudo em segundo plano.
  - Integrado ao pipeline do banco/filtro (05_Desenhos/1_Esquema_Eletrico e pasta da montadora); se falhar, cai no esquema da 1.15.
- **Leitura da Plataforma de Estudos** (`fsen/integracao.py`), cada fonte sozinha ou as duas, inclusive de estudos separados:
  - **Medição do ícone QEE** (pasta "relatorios" do ponto): `resumo - *.json` (DTT95, TDD95, IL, Pmáx, Dmáx, Qmáx, FP, banco existente), `ficha - *.json` (FP alvo), `anexo - *.xlsx` aba Harmônicas (P95 por ordem, pior fase, tensão % e corrente A) e `consumo e geração por hora - *.xlsx`.
  - **Estudo de proteção / curto** (PDF do gerador de proteção; também sem poppler, pelo modo layout do pypdf): ponto de conexão (Icc, MVA, X/R), transformadores (kVA, Z %, X/R) e a potência de curto de CADA BARRA em CADA CENÁRIO.
  - O usuário indica a barra/equipamento do estudo onde o filtro será ligado (texto livre → barra do estudo, confirmada numa lista) e se a medição foi feita nesse ponto (se não: tensão harmônica de projeto = máx(medida, padrão) e carga como estimativa, sinalizado).
  - Mesclagem: digitado > QEE (carga) / proteção (rede) > IA (e-mail/anexos) > premissa; avisos quando as fontes não batem (tensão, cliente diferente).
  - **Necessidade**: se a medição mostra FP ≥ alvo e harmônicas dentro do PRODIST/IEEE 519, a plataforma diz que não precisa de banco nem filtro (teste: CGH Médio Garcia).
  - **Ressonância em todos os cenários** do estudo de proteção (ex.: BIMBO – só concessionária e ilhado nos geradores trazem a ressonância para perto da 3ª → sugere FD 14 %); tabela na tela e no memorial, com a origem de cada dado.
- Tela do banco/filtro: bloco "Medição (QEE) e estudo de proteção da Plataforma de Estudos" com seletores de pasta.

## v1.15.0 – 2026-11-21 (painel – parte 1)
- **Esquema elétrico estilo EPLAN** (`fsen/eplan/`) para banco dessintonizado e filtro sintonizado: folhas A3 com grade de colunas 1–10 e linhas A–F, carimbo (cliente, projeto, função =/local +, folha x/y, revisão), símbolos IEC 60617, identificação IEC 81346, REFERÊNCIAS CRUZADAS automáticas (contato ↔ bobina "/folha.coluna", espelho de contatos sob cada bobina), bornes numerados.
  - Folhas: capa com índice; força – alimentação geral (X0, -Q0, barramento, -F01 relé falta de fase, -F02/-T1 trafo de comando, TC do cliente); força – estágios (3 por folha: -Qn chave-fusível NH, -Kn contator Epcos B44066, [-T1n TCs no sintonizado], -Ln reator com termostato, -Cn capacitores, seções de cabo); comando – alimentação 220 V, emergência -S0, falta de fase -K0, seletor -S1, controlador -A1 BR6000, sinaleiro, ventilação -B0/-M1..; comando – estágios (saída do controlador → termostato do reator → [-Pn multimedidor no sintonizado] → bobina, sinaleiro pelo auxiliar 13-14); régua de bornes; lista de cabos; lista de material.
  - Saídas: PDF vetorial, **DXF** (abre no AutoCAD, camadas MOLDURA/FIOS/POTENCIA/SIMBOLOS/TEXTOS) e **XLSX** (lista de material por tag, consolidada para COTAÇÃO com colunas de preço, bornes, cabos).
  - Componentes pelas mesmas regras da ET Electric (chave/fusível/contator/cabo por estágio, controlador 6/12 saídas, ventiladores, trafo de comando); códigos reais onde conhecidos (Epcos BR6000 B44066R6006E230/R6012E230, contatores B44066S…J230, Embrasul MD4040), demais "a cotar".
  - Vai para 05_Desenhos/1_Esquema_Eletrico e junto da ET na pasta da montadora (03_Fornecedores/2_Painel_Montadora).

## v1.14.0 – 2026-11-21
- **Leitura por IA igual ao filtro senoidal** para banco dessintonizado e filtro sintonizado (`leitor_banco.py`, mesmo caminho `leitor_ia.extrair_dados`: Claude Code pela assinatura, API Anthropic ou compatível): cola o e-mail e solta os anexos – pedido, unifilar, placa do trafo, fotos, relatório de QEE e EXPORTAÇÕES DE MEDIÇÃO (Dranview, Fluke, xlsx/csv; séries longas viram média/P95/máximo por coluna). A IA devolve os dados, as lacunas, as evidências (arquivo/aba/coluna) e observações; `decidir()` aplica o critério Electric: kvar pelo FP alvo, estágios em módulos de 25/50 kvar, tipo (sintonizado se DHTi ≥ 40 %, DHTv ≥ 5 % ou V5 ≥ 3,5 %), FD 8,16 % padrão / 14 % com 3ª harmônica, ordens sintonizadas.
- **Padrão de engenharia da Electric** (varredura da pasta Engenharia: planilhas "ESTAGIO …kVAr …V FD8,16 %", "Ajuste Indutor Trifásico/Monofásico", "mem calculo", cartas à Cootrans 2013–2022, ET para a IFG, propostas FHSBT/BCD):
  - estágio definido pelo CAPACITOR (n × kvar/V_cap) e pela ordem Nr (3,5 = FD 8,16 % padrão; 3,78; 2,67; 2,5) – X_C = V_cap²/Q, X_L = X_C/Nr², I60 = V/(X_C − X_L)/√3, V_cap = Nr²/(Nr²−1)·V, R = X_L/FQ (FQ 60 / 100), corrente de projeto = k·I60 (1,3) ou o espectro, a maior;
  - escolha automática dos capacitores nas unidades usuais (4×18 kvar/480 V em 380 V, 4×20 kvar/600 V em 440 V, 40 kvar/690 V no sintonizado…), código de produto "380FD8-50";
  - conferência: recalcula 6 casos reais das planilhas (L, I60 e corrente de projeto idênticos);
  - limites do capacitor IEEE 18 (V pico 120 %, V rms 110 %, I rms 135 %, kvar 135 %) e faixa de sintonia com as tolerâncias.
- Documentos no formato Electric: planilha **ESTAGIO** com fórmulas vivas (mesmo leiaute) por estágio; **especificação do indutor** em carta ao fabricante (Cootrans, IBT, Wise – corrente de projeto e de AJUSTE com as tensões esperadas por fase, FQ, ±2 %, classe F, 1 kV, capacitor associado, espectro, chapa nova certificada); **ET do painel para a montadora** (por estágio: capacitores, chave-fusível, fusível, contator Epcos B44066, cabos; componentes gerais; fornecimento Electric) em DOCX + XLSX; **proposta técnica e comercial** (módulos com código ou FHSBT em painel, preços em branco).
- Reator: padrão Electric classe F, alumínio; dessintonizado em barra de alumínio (fallback fio/barra livre ou cobre); SINTONIZADO em CHAPA (folha) de alumínio – a barra única ficava pesada com a 5ª a 1,1·I1.
- Tela nova: leitura → critério aplicado (com evidências e observações da IA) → dados (Nr, k, FQ, classe, enrolamento, capacitores manuais opcionais) → prévia → projeto completo.

## v1.13.0 – 2026-11-21
- **Seletor "Tipo de filtro"** na barra lateral: Filtro senoidal (fluxo original, sem mudanças) | Banco de capacitores dessintonizado | Filtro harmônico sintonizado (5ª / 7ª / 11ª).
- Banco dessintonizado (`banco.py`): p = 5,67 / 7 / 14 %, estágios livres; X_C, X_L, sintonia, tensão elevada no capacitor (Un/(1−p) + harmônicas) e escolha da tensão nominal padrão (440/480/525/600/690 V) com a potência de placa; correntes harmônicas pela distorção de tensão de projeto (padrão de guias de fabricantes, editável); corrente harmônica da carga opcional; varredura de impedância na barra (rede + transformador) com as ressonâncias paralelas e avisos (ressonância perto de harmônica presente, 3ª harmônica com p = 7 %).
- Filtro sintonizado: ramo por harmônica com sintonia abaixo da harmônica (fator 0,95 editável), Q do reator, distorção de FUNDO da rede como fonte de Thévenin atrás da reatância de curto-circuito, divisão das correntes da carga entre rede e ramos, THD de tensão sem/com filtro.
- Requisitos do reator por estágio (corrente térmica com sobretensão, tolerância do capacitor e harmônicas; linearidade 1,8×I1 dessintonizado / 1,5×I1 sintonizado; perdas ≤ 6 W/kvar; tolerância de L ±3 % / ±2 %) → `ind_projeto.projetar_requisitos()`: o MESMO motor do filtro senoidal (triagem de chapas Aperam e fios/barras de cobre, FEM 2 entreferros/coluna, saturação, térmico) com o espectro harmônico no lugar da tensão PWM.
- Por reator distinto: desenhos, CAD STEP/DXF, memorial FEM, verificação independente NGSolve (2D + 3D), análise avançada (formas de onda montadas do espectro, núcleo no tempo, 3D com estrutura, mapa térmico), planilha de calibração e script FEMM.
- Documentos: memorial do banco/filtro (PDF com varredura de ressonância e espectros), ET do reator (IEC 60076-6, chapa nova certificada, ensaios de rotina e tipo, termostato), ET dos capacitores (IEC 60831), e-mails para Cootrans, IBT e Wise; pastas no mesmo padrão dos projetos de filtro senoidal.
- Textos dos desenhos/memorial do reator ajustados por aplicação (tolerância de L, linearidade, sem "PWM/4–8 kHz" nos reatores de banco).

## v1.12.0 – 2026-11-21
- Análise avançada do indutor (`ind_avancado.py`) – acoplamento direto com a simulação do circuito, como nos softwares comerciais:
  - correntes das 3 fases no pior ponto de operação (simulação conferida com o ATP), fundamental na corrente térmica de projeto;
  - núcleo no TEMPO: B(t) de cada elemento → parasitas exatas por linha do espectro (com pelicular na lâmina), excesso de Bertotti e histerese por contagem rainflow dos laços com fator de polarização CC;
  - campo espraiado em 3D (NGSolve, meio modelo com simetria, núcleo laminado anisotrópico, quadros e tirantes de aço magnético): fluxo normal às lâminas por modos espaciais com blindagem exata por correntes parasitas (substitui a fórmula empírica de Lee) e perdas na estrutura por impedância de superfície;
  - cobre: R CA em 8 frequências (malha refinada) aplicada a todas as linhas do espectro; resistividade iterada na temperatura calculada (eletrotérmico);
  - mapa térmico por diferenças finitas: corte da bobina (barras, isolação, canal, tubo) e plano das lâminas; ponto quente e média;
  - relatório `Analise_Avancada_Indutor_<cód>.pdf`, figuras e `avancado_indutor.json`; avisos se as perdas avançadas passarem as do projeto ou o ponto quente se aproximar do limite.
- Estrutura: a alma dos quadros em U termina 20 mm ANTES da junta coluna–culatra (o 3D mostrou que aço magnético rente ao entreferro desvia fluxo e aquece); texto da BOM/e-mail atualizado.
- O valor oficial de perdas do projeto continua o do método de projeto (conservador); o avançado é mostrado lado a lado.

## v1.11.9 – 2026-11-21
- IBT (São Bernardo do Campo/SP) e Wise Transformadores (Jaraguá do Sul/SC) incluídas na lista interna de fornecedores do indutor (já forneceram reatores de filtro de 5ª harmônica e de banco dessintonizado), com contatos e cuidados.
- E-mail ao fabricante: item 10 (montagem mecânica) com texto neutro – serve para Cootrans, IBT e Wise; o fabricante pode propor o seu padrão mecânico mantendo os itens elétricos, as distâncias e as exigências.
- Questionário: pede o software de projeto do fabricante e, se houver simulação, o cálculo dele para este projeto (L, Isat, perdas por parcela, elevação) para comparar antes do protótipo.
- Espessura do quadro com vírgula decimal no texto.

## v1.11.8 – 2026-11-21
- Verificação independente do indutor (`ind_verificacao.py`): o mesmo indutor é recalculado no NGSolve/Netgen (outro software de elementos finitos, malha não estruturada, elementos P2 em 2D e H(curl) em 3D):
  - L 2D no mesmo corte, L 3D COMPLETA (núcleo, 2 entreferros por coluna, 3 bobinas de cantos arredondados – confere a correção 3D da plataforma) e R CA da fase em 60 Hz, fs e 2·fs;
  - casos de resultado conhecido (ferro ideal → μ0N²A/g; R CC pelo FEM harmônico) e sensibilidade à malha;
  - relatório `Verificacao_Independente_Indutor_<cód>.pdf` + `verificacao_indutor.json`; aviso no projeto se alguma grandeza sair do critério.
- Script FEMM (`Verificacao_FEMM_<cód>.lua`) gerado em cada projeto: o engenheiro roda no FEMM 4.2 (Windows) e carrega o CSV na tela de conferência – a comparação FEMM entra no relatório.
- CORREÇÃO encontrada pela verificação: a malha de triagem subestimava a R CA da barra em 2·fs (~25 %). A avaliação FINAL das perdas agora usa malha refinada dentro das barras (≤ δ/1,5 na maior frequência) – concorda com o NGSolve convergido.
- Calibração (`calibracao.py`): planilha `Resultados_Medidos_Indutor_<cód>.xlsx` (previsto preenchido); a tela de conferência lê a planilha preenchida, compara com as tolerâncias e guarda o histórico de fatores medido/previsto (não aplicados automaticamente).
- Protocolo do protótipo: tabela 3.1 (ensaio trifásico 60 Hz em degraus até a sobrecarga, com tensões esperadas – substitui CC sobreposta/pulso), 3.2 (R série × frequência na ponte LCR, enrolamento + núcleo), 3.3 (ajuste fino da indutância pelo entreferro com a sensibilidade por coluna) e 3.4 (pontos de inspeção com fotos); novos itens 18 e 19.
- Estudo opcional de 1 / 2 / 3 camadas da bobina (massa, perdas, elevação, posição das saídas) – opção na tela principal e tabela no relatório de verificação.
- Opções na tela principal: verificação independente (padrão ligado) e estudo de camadas. `requirements.txt`: ngsolve (opcional).
- Corrigido rótulo "folha CU" no título dos desenhos para bobina de barra.

## v1.11.7 – 2026-11-20
- Chapa do núcleo passa a ser EXIGÊNCIA (não orientação) na ET (item 4.1), no protocolo (itens 16 e 17), no questionário e no e-mail (item 11): chapa GO NOVA com certificado da usina do lote, espessura máx. 0,27 mm, proibida chapa reaproveitada/sucata; inspeção de recebimento (micrômetro 5 pontos, revestimento, rebarba ≤ 0,02 mm, fotos); preço do núcleo discriminado; ensaio com inversor como prova.
- Novo anexo técnico `Anexo_Tecnico_Referencias_Indutor_<cód>.pdf` (doc_referencias_indutor.py): o que fabricantes (MTE, Mirus, BLOCK, Ergun, Trafox, chineses, nacionais), literatura (Severns, Dönük, Altayef, Belgrand) e normas (IEC 60076-6, EN 61558-2-20) dizem sobre a construção, verificação da regra bobina–entreferro (2–3×), recomendações de fabricação da bobina de barra, figuras e fontes. Listado como anexo no e-mail.
- Fotos de referência de montagem (reatores dessintonizados nacionais) em dados/referencias_montagem.
- Corrigido texto do e-mail que dizia "espiras de folha" para bobina de barra.

## v1.11.6 – 2026-11-20
- Montagem do indutor no padrão dos reatores de banco dessintonizado nacionais (fotos Cootrans): novo módulo `ind_estrutura.py`, fonte única da geometria mecânica para a vista realista, desenhos 2D/3D, STEP e DXF.
  - Quadros de aperto em U de chapa dobrada zincada (frente/trás das culatras), isolados do núcleo; furo de içamento nas pontas do quadro superior; pés com 4 furos oblongos na aba inferior.
  - Tirantes nos vãos entre fases, fora das bobinas, passando por buchas soldadas na ponta das abas.
  - Saídas corrigidas: a própria barra da bobina sai horizontal para a frente (lado dos cabos) e é brasada em barra Cu estanhada 40×6 com 2 furos NEMA; nº ímpar de camadas → início em cima/fim embaixo; nº par → as duas em cima (interna pela cabeceira). Os terminais da fase U (que faltavam) foram incluídos.
  - Placa de identificação na culatra superior; enfaixamento creme com fio traçador vermelho na vista realista.
- Dimensões externas do indutor (arranjo do painel) passam a incluir quadros e saídas.
- Lista de materiais, sequência de fabricação e detalhe D atualizados; e-mail ao fabricante ganha o item 10 "Montagem mecânica" com as diferenças obrigatórias do filtro senoidal (GO 0,23 mm, classe H com VPI, 25 mm bobina–junta, ensaio com inversor).

## v1.11.5 – 20/11/2026 – Barra retangular de cobre única por espira (padrão)
- Nova opção "Condutor do enrolamento" (2 entreferros): BARRA RETANGULAR DE COBRE ÚNICA por espira (padrão – sem fios em
  paralelo, sem transposição, mais fácil de fabricar) ou busca livre (fio/barra, Cu/Al, até 6 em paralelo – mais leve).
- A&W: barra Cu 7,1 × 18 mm, 10 espiras (2 camadas × 5), chapa Aperam M125-27, coluna 90 × 165 mm – 197 kg, 640 W, 90 K,
  sem avisos (a busca livre dava 132 kg com 6 fios de 2 × 10 mm transpostos).
- Textos: "barra retangular" quando espessura ≥ 5 mm ou largura ≥ 16 mm; condutor único indicado nos desenhos e tabelas.

## v1.11.4 – 20/11/2026 – Desenho realista do indutor + folha do entreferro
- Projeto de referência do indutor ganhou 2 folhas:
  - Folha 6 – VISTA REALISTA: render 3D com materiais (aço-silício laminado, calços vermelhos de vidro-epóxi, tubo, fios de
    cobre/alumínio com papel aramida, resina VPI, cantoneiras, tirantes, base, terminais), bobina U em corte e um detalhe
    aproximado do corte; chamadas numeradas; tabela da construção e do sistema de isolação classe H; processo de impregnação VPI
    passo a passo (pré-secagem, vácuo, resina classe H, pressão, cura, 2ª imersão, controle).
  - Folha 7 – ENTREFERRO: esquema ampliado da junta coluna–culatra (calço EP GC 203, cola epóxi, lâminas, bobina afastada, fluxo
    espraiado, cotas) e o memorial de como a distância é calculada (ideal μ0·N²·A/L → FEM com espraiamento + correção 3D →
    valor por coluna e por peça, limites, sensibilidade e ajuste na fábrica).
- Render com pyvista/VTK (acrescentado ao requirements.txt). Sem pyvista, a folha 6 é pulada e o resto segue.
- Folhas do PDF com nova tentativa automática se alguma falhar (limites 3D do matplotlib eram intermitentes na folha 4).

## v1.11.3 – 20/11/2026 – Base de dados completa para o indutor de 2 entreferros por coluna
- Chapas: os 7 graus de grão orientado da Aperam (único fabricante nacional), perdas garantidas do catálogo "Aços Elétricos GO
  e GNO": M108-23, M117-23, M112-27, M125-27, M130-30, M140-30, M150-35 (preço R$/kg estimado – confirmar cotação).
- Condutores: série R20 COMPLETA da IEC 60317-0-2 – 23 espessuras (0,80 a 10 mm) × 25 larguras (2 a 31,5 mm), relação 1,4 a 8
  (de fio retangular a barra), em alumínio e cobre; 1 a 6 fios em paralelo; 1 a 8 camadas.
- Busca: triagem analítica de todas as combinações chapa × condutor × bitola × paralelos × camadas × espiras × núcleo; os 2
  melhores de cada chapa×condutor + os 10 melhores no geral vão para o FEM (perdas reais com os 2 entreferros, núcleo, perda de
  entreferro de Lee e o ENTREFERRO necessário para chegar em L, calculado por 2 pontos no FEM).
- Folgas exigidas: perdas ≤ 92 % do limite, elevação ≤ 90 % da meta, entreferro ≤ 90 % de 20 % da coluna e de 10 mm por peça –
  o escolhido sai sem nenhum aviso.
- Custo da escolha inclui mão de obra proporcional à massa (R$ 10/kg, estimativa); tabela de todos os candidatos com massa e custo
  no memorial/auditoria.

## v1.11.2 – 20/11/2026 – Indutor com 2 entreferros por coluna + fio retangular (padrão nacional)
- Nova construção (agora a PADRÃO): 2 entreferros por coluna nas juntas coluna–culatra + enrolamento em CAMADAS de fio
  retangular (espiras em série; fios em paralelo transpostos). É o padrão dos fabricantes nacionais (a Cootrans usou fio nos
  indutores menores).
  - Modelo FEM do enrolamento em fio: cada fio de cada espira é um condutor com corrente imposta (série) e I/np nos paralelos.
  - Triagem: o pré-dimensionamento analítico gera os 16 candidatos mais baratos (núcleo, espiras, bitola IEC 60317-0-2,
    paralelos, camadas) e o FEM confere a perda REAL de cada um com os 2 entreferros; fica o mais barato que passa.
  - Calcula alumínio E cobre e escolhe o de menor custo total (material + perdas capitalizadas) que passa em tudo.
  - Restrições de fabricação: entreferro ≤ 10 mm por peça e ≤ 20 % da coluna (espraiamento ×1,65 calibrado no FEM).
- Perda adicional no núcleo junto aos entreferros concentrados (fórmula de Lee/McLyman, Ki = 0,155 lâminas) somada às perdas e
  ao térmico do núcleo – margem para o efeito 3D que o FEM 2D não vê. Não se aplica a entreferros distribuídos ≤ 3 mm.
- Desenhos, lista de materiais, CAD (texto), memorial/auditoria e e-mail ao fabricante tratam o fio retangular: tabela de
  bobinagem por camada, corte B-B com cada fio, transposição dos paralelos, saída com barra, tabelas Al × Cu e triagem FEM.
- Tela: "Construção do indutor" com 3 opções – 2 entreferros + fio retangular (padrão), multigap + folha, 2 entreferros + folha.

## v1.11.1 – 20/11/2026 – Painel com o indutor real + opção de entreferros (multigap × 2 nas culatras)
- CORREÇÃO: o painel (arranjo, térmico, caixa, ventiladores) usava a estimativa simplificada do indutor (A&W: 400×300×200 mm,
  87 kg, 1463 W). Agora o projeto do indutor por elementos finitos roda ANTES do painel e o painel usa as dimensões e a massa
  reais (A&W: 500×480×230 mm, 103 kg) e, como perdas, o LIMITE CONTRATUAL do indutor (FEM + 15 %, teto de mercado) – o mesmo
  valor do protocolo de ensaio. ET e protocolo ficam coerentes com o térmico do painel.
- Nova opção na tela "Entreferros do indutor": distribuídos – multigap (padrão) ou 2 por coluna nas juntas coluna–culatra
  (padrão nacional). Modelo de elementos finitos, desenhos (núcleo com colunas inteiras e junta de topo), STEP/DXF e sequência
  de fabricação tratam as duas construções. Aviso automático quando o entreferro passa de 20 % da coluna ou do limite por peça.
- E-mail ao fabricante: item 9 pergunta se fazem coluna em pacotes com calços; se o padrão for só 2 entreferros, refazemos.
- Avisos: removido o texto "configuração definida manualmente" nas escolhas automáticas (mercado / mínimo de capacitores).
- Dupla checagem ATP: quando a THD passa pela tolerância absoluta (±0,5 ponto percentual) e não pela relativa, o texto diz isso.

## v1.11.0 – 20/11/2026 – Corrente definida pela Electric (carga × inversor) + pacote para o fabricante do indutor
- REGRA NOVA: "o cobre vai pela carga, o ferro vai pelo inversor". A corrente pedida pelo cliente passa a ser só informativa.
  - Corrente térmica = ⌈1,10 × √(I_fund² + I_ripple²)⌉, com I_fund = máx(|motor×FS (FP) + capacitores + cabo|, motor×FS) – sem
    crédito da compensação capacitiva. Sem corrente de placa, estima pela potência (cv/kW, η 0,94, FP). Sem dado do motor, usa a
    do cliente.
  - Duas passadas: 1ª com ripple estimado (5 %), 2ª com o banco e o ripple simulados; redimensiona se mudar mais que 2 %.
  - Saturação: Isat ≥ máx(1,25 × pico simulado; √2 × I_inversor + ripple/2). Sobrecarga: 1,5 × √2 × I_inversor + ripple/2 (L ≥ 70 %).
  - Aviso se a corrente da carga passar a do inversor. Opção na tela "Usar a corrente informada pelo cliente" (padrão desmarcado),
    com prévia da corrente antes de dimensionar e tabela da composição no resultado.
  - Composição da corrente no memorial (1.1), na proposta (Corrente nominal: pedida × ofertada), na ET do indutor (3.1), no
    e-mail ao fabricante, no memorial do indutor e no relatório de auditoria. Catálogo: bloco corrente_carga (margem, C do cabo).
  - Ajuste manual mantém a corrente definida pela carga.
- 03_Fornecedores/1_Indutor ganhou:
  - Protocolo_Ensaio_Prototipo_Indutor (DOCX editável): 15 ensaios com critério numérico (L ±5 %, desequilíbrio ≤ 3 %, Rdc ±10 %,
    L ≥ 90 % na Isat e ≥ 70 % na sobrecarga, perdas ≤ previsto +15 % e ≤ teto de mercado, elevação ≤ 100 K, ponto quente,
    3 kV/1 min, ≥ 100 MΩ, PTC, dimensões, massa, declaração do sistema de isolação, placa) e colunas Medido/Resultado.
  - Questionario_Fabricante_Indutor (DOCX): dados internos dos indutores já fornecidos (espiras, núcleo, chapa, entreferros,
    condutor, perdas e temperatura medidas, software) para calibrar o método.
  - E-mail ao fabricante: base da corrente, protótipo e série cotados SEPARADOS, protocolo e questionário, lista de anexos.
- 01_Engenharia/5_Compras_Interno: fornecedores sugeridos para cotar (Cootrans; Pólux e Cosmo com aviso de CONCORRENTE – só ET
  ou NDA; Eletromax; Tamura não indicado). Não vai ao fornecedor.
- Conferência de proposta do indutor: campos novos (espiras, coluna a × b, entreferro total, ponto quente) e tabela
  "Nosso cálculo × proposta" no parecer, comparando com o projeto de referência por elementos finitos.

## v1.10.4 – 20/11/2026 – CAD editável do indutor (STEP + DXF)
- Indutor_3D_<projeto>.step: STEP AP214 com sólidos B-rep (um por peça: culatras, pacotes das colunas, calços, tubos,
  bobinas, terminais, cantoneiras, tirantes, base, caixa do PTC), com nome e cor. Escritor próprio sem dependências (o
  OpenCascade/CadQuery não tem versão para Python 3.15). Validado: 68 sólidos lidos e válidos no OpenCascade (motor do FreeCAD).
- Indutor_2D_<projeto>.dxf: vistas frontal, lateral, superior/furação, planta do núcleo com calços e corte da bobina em
  escala 1:1 (mm), camadas (NUCLEO, BOBINA, ISOLACAO, CALCOS, ESTRUTURA, TERMINAIS, COTAS, EIXOS) e cotas associativas (ezdxf).
- Os dois vão para 03_Fornecedores/1_Indutor e são citados no e-mail ao fabricante. Dependência nova: ezdxf (instalação automática).

## v1.10.3 – 20/11/2026 – Desenhos do indutor padrão fábrica + ficha de fabricação
- 5 folhas A3 (ABNT NBR 10068/10582): carimbo completo com nº do desenho, escala normalizada, 1º diedro (símbolo), tabela de
  revisões, tolerâncias gerais ISO 2768-m; desenho em mm reais com escala por vista.
- Folha 1 Conjunto: vistas frontal, lateral esquerda e superior/furação da base, cotas em cadeia (colunas, janelas, passo,
  distância entre bobinas, altura total, furação), balões numerados = itens da lista de materiais, tirantes FORA das bobinas,
  olhais, caixa de bornes do PTC, placa, PE, quadro de características.
- Folha 2 Núcleo: planta das chapas com juntas a 45°, posição e espessura dos calços por coluna, alturas dos pacotes cotadas,
  detalhe step-lap, tabela de corte e de calços, força no entreferro e aperto mínimo.
- Folha 3 Bobina: cortes A-A e B-B cotados, tabela de bobinagem camada a camada (raios), comprimento/massa da folha, sentido de
  bobinagem, posição do PTC, detalhe do terminal (solda TIG, placa bimetálica, furação NEMA).
- Folha 4: vista 3D sombreada (bobinas arredondadas) + características. Folha 5: lista de materiais, sequência de fabricação
  (corte, montagem, calços, bobinagem, prensagem, ajuste de L no ensaio, VPI, ensaios) e notas.
- Memorial do indutor: nova seção "Ficha de fabricação" (lâminas, corte, pacotes/calços, bobinagem, sequência, aperto).

## v1.10.2 – 20/11/2026 – Pastas e tela organizadas
- Cada pasta principal do projeto agora tem subpastas: 01_Engenharia (memorial/custos, estudos, indutor FEM, auditoria, ATP),
  02_Cliente (proposta, folha de dados, relatório técnico, dados faltantes), 03_Fornecedores (1_Indutor, 2_Capacitores,
  3_Caixa_Metalica, 4_Plaqueta_Adesivos, 5_Cabos_Miscelanea), 04_Montadora (cotação, caderno, desenhos), 05_Desenhos (painel,
  indutor). Arquivo LEIA-ME_PASTAS.txt na raiz de cada projeto explica o que vai para quem.
- Os dados que a plataforma lê (projeto.json etc.) e a pasta ATP ficam no lugar – abrir projeto, ajuste manual e conferência
  continuam funcionando, inclusive com projetos antigos.
- Tela "Nova solicitação": arquivos gerados agrupados por pasta/subpasta (Fornecedores aberto por padrão).
- Conferência de proposta: parecer gravado na subpasta do componente (1_Indutor / 2_Capacitores).

## v1.10.1 – 20/11/2026 – Elemento finito do indutor mais rápido (notebook)
- Malha até 4× mais grossa no ar distante (fora da caixa núcleo+bobinas), metade dos nós com a mesma indutância (validação
  repetida: 427,7/435,1 µH idênticos).
- Perdas harmônicas: 1 fatoração por frequência para as 2 excitações; saturação da coluna central só em Isat; indução de pico
  da fase W pela simetria da fase U. Projeto A&W: 162 s → 71 s, resultados idênticos (671 W, 75 K, 180 µH).

## v1.10.0 – 20/11/2026 – Indutor por elementos finitos (projeto de referência para fabricação) + Relatório de Auditoria
- Novo solver de elementos finitos 2D próprio (fsen/ind_fem.py): magnetostático não-linear (curva B-H do aço GO) para saturação,
  linear para matriz de indutâncias 3×3 e ajuste do entreferro, e HARMÔNICO NO TEMPO com correntes induzidas e corrente imposta
  por condutor (blindagem/efeito pelicular reais na folha) para as perdas do enrolamento. Validado: limite CC exato e indutância
  entre o valor sem espraiamento e McLyman.
- Novo projeto magnético (fsen/ind_projeto.py): varredura de espiras × núcleo (inclusive maior que o mínimo para reduzir perda
  AF) × folha × canais; entreferro por peça ≤ 3 mm; estudo nº de entreferros × distância bobina–núcleo; equalização das colunas;
  saturação em pico/Isat/sobrecarga; perdas no núcleo elemento a elemento com o ESPECTRO REAL da tensão PWM sobre o indutor e
  correntes parasitas na lâmina com efeito pelicular; elevação de temperatura (IEC 60076-11); forças no entreferro; sistema de
  isolação classe F/H componente a componente (IEC 60085/61857: DMD e GPO-3 só servem em classe F); distâncias IEC 60664-1.
- Desenhos do projeto de referência (fsen/ind_desenhos.py), 4 folhas A3: vistas, cortes A-A/B-B, detalhes de entreferro e
  terminal, vista 3D, lista de materiais com normas e notas. Memorial de cálculo do indutor em PDF. Ambos vão para
  03_Fornecedores e são citados no e-mail ao fabricante.
- Novo Relatório de Auditoria (fsen/auditoria.py, 01_Engenharia/AUDITORIA_<projeto>.pdf, uso interno): entradas e origem de
  cada dado, normas, modelo e parâmetros, varreduras e motivos de descarte, robustez, todas as verificações, ATP completo,
  capacitores, indutor (FEM, perdas, térmico, isolação, desenhos), mecânica, custos, dados faltantes, incertezas, rastreabilidade
  (SHA-256 dos arquivos) e formulário de parecer do auditor.
- Calibração: o mesmo método aplicado aos indutores Cootrans já fornecidos (1586 µH/28 A, 0,588 mH/135 A, 0,336 mH/217 A) chega
  a massa e dimensões na mesma faixa (16/80/134 kg × reais 20/90/130 kg). Filtros anteriores (IHR, SENAI/Gelluns, AB) reavaliados
  na plataforma – resultados no relatório de auditoria.
- Dependência nova: reportlab (instalada automaticamente pelo ABRIR_FSEN).

## v1.9.13 – 20/11/2026 – Mínimo de capacitores com o capacitor do estoque
- Nova prioridade na tela "Nova solicitação": "MÍNIMO de capacitores com o capacitor escolhido (estoque)". Marque o capacitor
  (ex.: TDK 20 µF 480 V) e a ligação (ex.: Delta); a plataforma varre nº de capacitores × indutância (uk 4–14 %), simula todos
  os casos e escolhe o de MENOS capacitores aprovado em todos os critérios, robusto e com perda de inserção ≤ 6 % (MTE).
- Regra de escolha fixa, ancorada no que o mercado já fabrica: 1º menos capacitores; 2º L mais perto dos produtos de mercado
  para a corrente (Schaffner FN5040 / REO CNW 933 interpolados; sem referência, MTE 8–10 %); 3º menor custo.
- Critério de queda corrigido: a perda de inserção (queda real de tensão na saída, com o FP do motor) é o que vale para o motor
  (MTE ≤ 6 %); a queda reativa ωL·I no indutor continua mostrada, mas não é a tensão que o motor perde.
- Novo documento 01_Engenharia/Estudo_Opcoes_Minimo_Capacitores.docx: critérios, por que menos capacitores não serve, tabela de
  opções, gráfico THD × L e inserção × L, todos os casos válidos e referências. Tabela de opções também na tela.
- Alternativa "favor cotar também" da ET do indutor: 2ª melhor indutância com a MESMA quantidade de capacitores.

## v1.9.12 – 20/11/2026 – Alternativa de indutância com o capacitor que a empresa tem
- A varredura de ponto ótimo (e a alternativa "favor cotar também" da ET do indutor) passa a usar o MESMO capacitor do projeto
  (ex.: 20 µF 480 V, que é o que há em estoque) – a alternativa não pode depender de um capacitor que não temos.
  Para liberar outros capacitores na varredura: `alternativa_mesmo_capacitor: false` no catálogo.
- Regra de escolha FIXA e documentada (determinística): 1º menos capacitores; 2º indutância mais próxima da faixa MTE
  (8–10 % da impedância nominal); 3º menor custo. Só entram opções aprovadas em todos os critérios E robustas
  (L ±10 %, C ±5 %, cabo, motor).
- Teste de repetibilidade: o mesmo pedido rodado 3× dá resultado idêntico (projeto, verificações e alternativa).

## v1.9.11 – 20/11/2026 – Ponto ótimo de mercado e robustez (referências MTE / FRAKO / Schaffner / REO)
- Novo fsen/ponto_otimo.py e documento 01_Engenharia/Estudo_Ponto_Otimo_e_Robustez.docx em TODO projeto:
  - critérios de referência: MTE (L = 8–10 % da impedância nominal; fr 25–35 % de fs), FRAKO/IEC 61071 (UN do capacitor ≥ Vcc máx
    – em filtro PWM o pico pode chegar ao barramento), Schaffner/REO (L, perdas, massa por corrente);
  - robustez do projeto: THD no motor com L ±5/±10 %, C ±5 %, cabo ¼× e 4×, capacitância do motor ×3;
  - varredura "indutor de mercado (uk 7–10 %) × capacitores (IEC 61071) × ligação × nº por ramo", só aprovadas E robustas,
    ordenadas por nº de capacitores e custo; recomendação + robustez completa da recomendada;
  - seção explicando como cabo e motor entram no modelo e o que o ATP confirma (a conta) e o que só a medição confirma.
- Tela "Nova solicitação": escolha da prioridade – "Menor custo" ou "Indutor de mercado e MENOS capacitores (robusto)".
- A alternativa de indutância da ET do indutor passa a ser o ponto ótimo de mercado (com dupla checagem no ATP no PC).
- Fontes salvas no próprio estudo (MTE: artigo T. Luu IEEE 2020, manual SineWave Guardian, patentes US 9.571.058 e
  US 9.548.154; FRAKO: guia de projeto PEC, também no Gmail técnico; Schaffner; REO).

## v1.9.10 – 20/11/2026 – ATP-EMTP como referência em tudo que vai para o fornecedor
- Figuras das ETs (corrente no indutor e corrente no capacitor): quando o ATP rodou no projeto, a mesma corrente calculada no
  ATP é sobreposta (laranja tracejado) e o título mostra RMS ATP × Python.
- Alinhamento Python × ATP pela correlação da parcela de alta frequência (padrão PWM), em vez do cálculo de fase pelo f1 –
  o f1 do deck é ajustado ao passo de tempo do ATP e deslocava a ondulação no zoom. Vale também para o gráfico de dupla
  checagem (comparacao_fsen_casoN.png). Conferido com o ATP da A&W (138 µH): corrente no indutor 0,8–1,5 % de erro ponto a
  ponto do RMS (60 e 48 Hz); picos de corrente no capacitor no ATP 4–9 % maiores que no Python (Python limitado a 4,6·fs) –
  a exigência de Î na ET tem margem 1,5×.
- Alternativa de indutância recomendada passa pela dupla checagem no ATP (f máx e f mín) no PC com ATP; resultado na seção 9
  da ET do indutor e no e-mail ("confirmada no ATP-EMTP"). Sem ATP, a ET diz que a alternativa foi verificada só no Python.

## v1.9.9 – 20/11/2026 – Proteção contra erros de fornecedor (alta frequência)
- ET de CAPACITORES no padrão detalhado (fsen/spec_capacitor.py): "por que NÃO serve capacitor de correção de FP",
  figura da corrente real em um capacitor (Corrente_Capacitor_*.png), requisitos com coluna "Por quê" (IEC 61071, Imax,
  UN de pico, Î, ESR, ponto quente, vida, sobrepressão, lote ≤ 12 meses), dados a declarar, recebimento e critérios de
  aceitação (IEC 60831 = rejeição). E-mail reescrito no mesmo padrão.
- NOVA tela "Conferir proposta de fornecedor" (fsen/conferencia.py + telas_conferencia.py): digita-se o que o fornecedor
  declarou (indutor: L, linearidade, perdas 60 Hz/HF/total, massa, classe, chapa, entreferros, condutor, ensaios, protótipo,
  dimensões; capacitor: norma, UN, Imax, Î, ESR, ponto quente, sobrepressão, lote). A plataforma compara item a item com o
  porquê, aponta o que NÃO foi declarado (ex.: perdas de alta frequência), refaz o estudo térmico do painel com as perdas
  declaradas e o ponto quente do capacitor com a ESR declarada, e emite Parecer_Proposta_*.docx (+ .json) e o e-mail de
  resposta com as pendências em 03_Fornecedores. Parecer: APROVADO / COM RESSALVAS / INCOMPLETO / REPROVADO.
- Alternativa de indutância de mercado (fsen/alternativa_l.py): quando o L do projeto fica abaixo da faixa Schaffner/REO,
  simula L na faixa com o nº de capacitores reajustado, guarda as aprovadas (01_Engenharia/alternativa_indutancia.json),
  acrescenta a seção 9 na ET do indutor e pede no e-mail que o fornecedor cote também a recomendada.

## v1.9.8 – 20/11/2026 – Especificação detalhada do indutor (padrão para qualquer fornecedor)
- Nova ET_Indutor (fsen/spec_indutor.py), escrita para fornecedor que não conhece filtro senoidal:
  - "Por que este indutor NÃO é um reator de 60 Hz" + figura da forma de onda simulada do projeto (corrente com ondulação,
    zoom e pulsos de tensão PWM) – também salva como Forma_de_onda_Indutor_*.png para anexar;
  - tabela de requisitos com coluna "Por quê" (linearidade L × I até o pico e a sobrecarga, classe efetivamente fornecida,
    VPI, proteção térmica PTC/termostato, isolação para dv/dt, placa);
  - construção recomendada com o motivo (chapa fina, 2–4 entreferros por coluna – sem exigir entreferro distribuído –,
    bobina afastada do entreferro, sem fita atravessando o entreferro);
  - dados que o fornecedor deve DECLARAR, ensaios de rotina e de tipo (aquecimento com inversor + termografia), protótipo
    obrigatório ≥ 100 A, critérios de aceitação/rejeição;
  - referência de mercado (Schaffner FN5040 / REO N CNW 933) com faixa interpolada de L, perdas e massa; alerta se o L do
    projeto estiver abaixo da faixa; meta de perdas = menor entre a estimativa da plataforma e o teto do mercado.
- E-mail ao fornecedor reescrito no mesmo padrão, com o "por quê" de cada pedido.

## v1.9.7 – 19/11/2026 – Correção da leitura do ATP (.pl4 antigo)
- O tpbig não trunca um .pl4 que já existe. Quando a rodada anterior na mesma pasta de trabalho era mais longa (ex.: caso a
  30 Hz → 0,60 s), o fim do arquivo novo (41 Hz → 0,44 s) ficava com dados velhos e a comparação lia esse trecho.
  Foi o que gerou a falsa divergência na A&W v1.8.8 a 41 Hz (ATP 126 V × Python 302 V). Relido com a correção: 301,8 V × 302,1 V.
- Agora: .pl4/.lis/.dbg antigos são apagados antes de cada rodada; a leitura corta o arquivo no tamanho gravado no cabeçalho
  e para no primeiro salto de tempo (dupla proteção).
- Gráfico Python × ATP: a corrente no ramo do banco em triângulo agora também mostra a curva do Python (antes só a do ATP).

## v1.9.6 – 19/11/2026 – Relatório Técnico Final (padrão RTM)
- Novo documento em 02_Cliente: RTM-FSEN-<I>-<V>_Relatorio_Tecnico_Final.docx (+ PDF quando há Word/LibreOffice), no mesmo
  modelo dos relatórios de QEE/proteção da Plataforma de Estudos (capa Electric, índice de revisões, sumário com páginas):
  introdução, dados do sistema, especificação, referências técnicas (normas, critérios COM A ORIGEM de cada um, bibliografia),
  metodologia e softwares, validação da ferramenta, resultados Python, condições extremas, dupla checagem ATP-EMTP, limites de
  todos os componentes (motor, inversor/indutor, capacitores, ressonância, painel/cabos/refrigeração), estudo térmico,
  conclusões, síntese, pontos de atenção e recomendações.
- Memorial de cálculo: novo "Resumo para o cliente" e seção 2 com base normativa, origem dos critérios, metodologia,
  softwares, validação e bibliografia.

## v1.9.5 – 19/11/2026 – Medições sem motor
- As medições Dranetz de calibração foram SEM motor (confirmado pelo usuário). O modelo sem motor bate com elas.
- THD total ≤ 6 % a f máx (crítico) passa a ser calculado COM o motor (operação real); novo ALERTA "THD na saída do filtro
  SEM motor (teste/comissionamento a vazio)". Corrente e pico no capacitor continuam verificados com e sem motor (crítico).
- Validação: 8 de 11 projetos reais aprovados; GRATT 105 A, ASA e Franklin reprovam por pouco (6,1–6,4 %).

## v1.9.4 – 19/11/2026 – Calibração com as medições Dranetz
- Medições lidas direto dos .ddbx (leitor da Plataforma de Estudos, em cópia separada): SENAI 110/111 (958 µH/40 µF),
  112 (958 µH/20 µF) e IHR 2022 (1586 µH/20 µF) – saída do inversor × saída do filtro, harmônica a harmônica.
- Tabela de harmônicas de baixa ordem do inversor = medição (h5 2,3 · h7 0,7 · h11 1,1 · h13 0,5 · h17 0,45 · h19 0,5 %…);
  substitui a tabela teórica ×1,4 da v1.9.3.
- Amortecimento da ressonância de baixa ordem ajustado ao ganho de pico medido (Q equivalente 4).
- Pior caso considera também o filtro sem o motor (as 3 medições têm a ressonância na fr do LC sem motor).
  Resultado: SENAI 40 µF previsto 7,2 % (medido 7,2 %), IHR 4,9 % (medido 4,0 %), SENAI 20 µF 4,0–10,2 % (medido 4,9 %).
- Capacitores TDK B32361 10 µF (Imax 10 A, Î 400 A) e 30 µF (Imax 25 A, Î 800 A) com dados do datasheet.

## v1.9.3 – 19/11/2026 – Revisão dos filtros reais com ATP + calibração
- ATP: passo de tempo 2048 por período da portadora (antes 512). Com 512 a quantização das bordas do PWM gerava harmônicas
  falsas perto da ressonância (FN5040-24 a 30 Hz: 10,9 % no ATP × 2,4 % no Python; com 2048: 2,41 %). ~4× mais lento.
- Comparação Python × ATP: THD converge também com diferença absoluta ≤ 0,5 ponto; ondulação com tolerância 8 %.
- Calibração de campo: harmônicas de baixa ordem do inversor (tempo morto) × 1,4 (SENAI 958 µH/40 µF, Fluke: 3,6 % medido).
- Não abre mais ATPDraw/PlotXY ao terminar (pedido): roda o ATP em segundo plano e mostra na tela/diagramas; botão manual mantido.
- validacao/: decks_reais.py, comparar_atp_reais.py, aba "Python × ATP" e "Plataforma" na planilha de validação.

## v1.9.2 – 19/11/2026 – Desenho da rede no ATPDraw
- Em TODO projeto e em TODOS os pontos de operação a plataforma gera 01_Engenharia/ATP/fsen_casoN_desenho.xml: a MESMA
  rede do deck .atp desenhada no ATPDraw 7 (abre direto no programa): TACS do SVPWM (objetos FORTRAN 98 com as mesmas
  expressões), 3 fontes TACS tipo 60, sondas de tensão/corrente no inversor, banco e motor, L1 // Rp, banco Δ ou Y (com
  saída de corrente), cabo em células π (Cfase-terra e Cfase-fase), motor Rm+Lm em estrela + f.c.e.m. por fontes de corrente
  (Norton) + Cwf/3 à carcaça. Os valores do Python ficam no próprio desenho (comentário no topo do .atp que o ATPDraw gera).
- Conferido no ATPDraw 7.7 deste PC: o desenho rodado no próprio ATPDraw (F2) deu os MESMOS resultados do deck da
  plataforma (A&W Δ: DHTv banco 4,31 %, motor 4,28 %, I inversor 240,7 A, I motor 242,6 A, I ramo cap. 16,5 A – iguais),
  e bate com o Python (DHTv 4,20 % / 4,17 %; I 240,6 A / 242,5 A). Também conferido com banco em Y.
- Ao terminar a simulação abre juntos: PlotXY com o .pl4 do ATP + .mat do Python, e o ATPDraw com o desenho da rede.
- Caminho do ATPDraw corrigido para C:\ATP\ATPDraw77\Atpdraw.exe (catálogo e busca automática).

## v1.9.1 – 19/11/2026 – Abrir no PlotXY / ATPDraw
- Ao terminar a dupla checagem (Windows), abre sozinho o .pl4 do ATP no PlotXY JUNTO com as ondas do Python
  (fsen_casoN_python.mat, MATLAB v4, mesmas grandezas com sufixo _PY: V_INV_AB, V_CP_AB, V_MT_AB, I_L1_A, I_MT_A, I_CAP_RAMO),
  para sobrepor Python × ATP no próprio PlotXY; e abre o desenho .acp no ATPDraw quando existir.
- Botão "🖥️ Abrir este ponto no PlotXY (ATP + Python) e no ATPDraw" na tela de resultados.
- Catálogo: atp.plotxy, atp.atpdraw (caminhos) e atp.abrir_ao_terminar.
- PENDENTE: gerar o desenho ATPDraw (.acp) da rede – precisa do .acp de referência (PWMMOTOR_Jul_2023_filtro_LCL.acp) para
  copiar o formato exato da versão do ATPDraw instalada.

## v1.9.0 – 19/11/2026 – Simulação Python × ATP lado a lado
- Para cada ponto de operação, três vistas (tela, pasta 01_Engenharia/ATP e memorial 5.5):
  1. Rede elétrica simulada (inversor → L1 → banco Δ/Y → cabo π → motor) com os valores de CADA ramo calculados pelos dois
     programas: Python | ATP | diferença % (correntes, tensões, DHTv, picos, ondulação, corrente por capacitor).
  2. Formas de onda em 3 colunas – Python | ATP | sobreposição – para tensão do inversor, tensão no banco, tensão no motor,
     corrente do inversor/L1, corrente do motor e corrente do ramo do banco, com máx/mín/RMS em cada gráfico.
  3. Espectro em % da fundamental (linear) da tensão no banco e no motor, Python × ATP, com o DHTv de cada um.
- Quando há divergência, o quadro do ATP diz QUAIS grandezas divergiram (ponto, Python × ATP, %).
- O deck .atp passa a gravar também a tensão de saída do inversor (nós VLA/VLB/VLC) e os .pl4 ficam na pasta do projeto.
- Sem ATP no computador, as vistas mostram só o Python (coluna ATP vazia) e dizem que o ATP não rodou.

## v1.8.9 – 19/11/2026 – ATP sempre visível
- Barra lateral: "ATP: encontrado (caminho do tpbig)" em verde ou "ATP NÃO encontrado" em amarelo.
- Resultado do projeto: quadro destacado "Dupla checagem no ATP" – ✅ rodou e convergiu / ❌ divergência / ⚠️ não rodou (motivo),
  com hora, programa usado, tempo, tabela Python × ATP por ponto (diferença e tolerância) e as formas de onda sobrepostas.
- RESUMO.md ganha a seção "Dupla checagem no ATP" (sempre, inclusive quando não rodou e por quê).
- 01_Engenharia/ATP/status_atp.json registra o que aconteceu; o memorial (5.5) diz o motivo quando o ATP não roda.

## v1.8.8 – 19/11/2026 – Pastas sem digitar caminho
- Toda escolha de pasta agora é por botão "📁 Procurar..." (abre a janela do Windows) ou por "Navegar" (caixas de seleção:
  subpastas, pasta acima, unidades C:, G:…). Vale para a pasta de saída (menu lateral, lembrada no computador),
  "Abrir projeto já feito" (outra pasta) e "Importar pastas antigas" (lista montada por seleção).
- "Abrir um projeto já feito": lista o que existe de fato na pasta, inclusive subpastas antigas do cliente (até 3 níveis),
  clientes e projetos do mais recente para o mais antigo, com data/hora; caminho completo do projeto selecionado.

## v1.8.7 – 19/11/2026 – Leitura do pedido sem surpresas
- Problema visto no projeto das 17:16 (pasta "Cliente sem nome"): o pedido gravado tinha só corrente, quantidade e limites
  (sem cliente, motor, cabo, faixa 41–48 Hz, inversor) → simulação genérica e e-mail ao cliente perguntando tudo de novo.
- Agora, depois de "🔎 Ler solicitação", a tela mostra: quem leu (IA – modelo/esforço, ou REGRAS), hora, tempo e quais arquivos
  foram lidos; e um aviso com os campos essenciais NÃO encontrados (cliente, motor, cabo, inversor, faixa de operação).
  Se os dados não vieram de uma leitura nesta sessão, avisa. Ler de novo limpa o resultado anterior.
- Cliente passa a ser obrigatório para dimensionar (não cria mais "Cliente sem nome").
- IA pela assinatura: esquema JSON vai no texto do pedido (no Windows o claude.cmd estragava o --json-schema na linha de comando).
- Pasta do cliente sem traço sobrando no fim ("A & W Suprimentos Industriais –" → "A & W Suprimentos Industriais").

## v1.8.6 – 19/11/2026 – Questionário específico de cada pedido
- Corrigido (aviso do usuário: "faz sempre o mesmo questionário"): a leitura sem IA não reconhecia fs, tipo de controle,
  temperatura ambiente, altitude, IP, seção/blindagem do cabo, aterramento, filtro EMC, motor para inversor, mancal isolado,
  tensão auxiliar, espaço e tipo de carga → esses itens eram perguntados de novo mesmo quando vinham no pedido.
  Também valores iguais ao padrão (ex.: 60 Hz, IP54) contavam como "não informados".
- E-mail e questionário agora mostram "Dados que JÁ recebemos e usamos" e só perguntam o que falta NESTE pedido.
  Itens que não mudam nada na simulação deste projeto viram uma linha "Opcional" (montagem/caixa), não perguntas numeradas.
- Teste: pedido sem dados → 21 perguntas; A&W → 8 perguntas + opcionais; pedido completo → 2 perguntas.

## v1.8.5 – 19/11/2026 – IA pela assinatura + gráficos
- IA padrão agora usa a SUA ASSINATURA Claude (Claude Code instalado e logado no computador) – sem chave de API.
  Modelo (Opus 5.5 padrão) e esforço (médio padrão) por lista; botão "Testar IA". "Claude via API" continua como opção.
  Teste com a solicitação 0796/2026 + ficha + cartão: leu 3 pç, 293 A, 440 V, motor 211 A, cabo 20 m, 41–48 Hz e
  também o contato do cartão (Marcos Maia, comercial01@...).
- Espectro: escala LINEAR em % da fundamental (inversor em cima; saída do filtro e motor embaixo com escala própria),
  caixas com o máximo de cada um e tabela de DHTv % – Inversor | Saída do filtro | Motor – por ponto de operação.
- Novo gráfico "Correntes e tensões RMS por ramo": inversor/L1, ramo capacitivo, capacitor por unidade, motor e ondulação;
  tensões do inversor (PWM e fundamental), saída do filtro, motor, capacitor e queda no L1 – com máx/mín de cada ramo,
  In do filtro, Imax e V nominal do capacitor. Entra na tela, no memorial (Fig. 6b) e na pasta graficos.
- Formas de onda: caixas de máximo, mínimo e RMS em todas as curvas (inversor, filtro, i1, i2, iC) e a tensão no motor.

## v1.8.4 – 19/11/2026 – IA na leitura dos pedidos
- Menu lateral: lista para escolher o modelo Claude (Opus 5.5 – padrão, Sonnet 5.5, Haiku 5.5, Fable 5.2) e o esforço
  (baixo / médio – padrão / alto / muito alto / máximo → output_config.effort da API).
- 🔑 Chave da API: campo para colar a chave + botões Salvar e Testar IA. A chave fica só no computador
  (%USERPROFILE%\.fsen\chaves.json), nunca no Drive/GitHub. Preferências de modelo/esforço em %USERPROFILE%\.fsen\ia_usuario.yaml
  (não são apagadas quando o ABRIR_FSEN.bat atualiza o programa).
- Status visível: verde "IA ativa: modelo · esforço" ou amarelo "IA DESLIGADA – usando regras".
- Se a IA falhar (chave, rede, crédito), a leitura cai para regras e o motivo aparece nas premissas – não falha mais em silêncio.
- Chamada compatível com os modelos 5.x (thinking adaptativo): tool_choice auto, max_tokens 16000.

## v1.8.3 – 19/11/2026 – Leitura do pedido sem IA (docx com tabela)
- Corrigido (aviso do usuário: "não é 100 A o filtro"): sem chave de IA, a leitura por regras IGNORAVA os anexos .docx
  (só lia PDF/TXT). A solicitação da A&W vem em tabela no Word → corrente ficava 0 e o formulário preenchia 100 A escondido;
  motor (211 A, 175 CV, FP 0,88, FS 1,15) e cabo (20 m) também se perdiam.
- Agora lê parágrafos + tabelas do .docx; quantidade pela linha da tabela (Item | Qtd | Descrição).
  Teste com a solicitação 0796/2026: 3 pç, 293 A, 440 V, ACS580 293 A, motor 211 A, cabo 20 m, 41–48 Hz, 750 V, 375 V/µs, 2 µs.
- Formulário: sem valor padrão escondido – se faltar corrente/tensão, avisa e bloqueia; mostra a linha "Entra na simulação: ...".

## v1.8.2 – 19/11/2026 – Rastreabilidade da versão
- Nome e versão da plataforma na tela (menu lateral e aba do navegador) e em TODOS os arquivos gerados:
  RESUMO, rodapé dos .docx (memorial, proposta, folha de dados, ETs, RFQ, caderno), aba "Plataforma" e propriedades dos .xlsx,
  carimbo dos desenhos (PDF/PNG), linha "Ref. interna" no fim dos e-mails .txt, campo "gerado_por" dos .json e cabeçalho dos decks ATP.
- Corrigido: ao atualizar com a plataforma aberta aparecia "ImportError: cannot import name ..." (módulos antigos na memória);
  agora a plataforma recarrega os módulos sozinha quando a versão muda.

## v1.8.1 – 19/11/2026 – Abrir projeto já feito
- Novo painel "📂 Abrir um projeto já feito" em **Nova solicitação** e em **Ajuste manual e ressimulação**: escolha Cliente → Projeto
  (lista o que está em PROJETOS) ou cole o caminho da pasta do cliente/projeto. Carrega pedido, configuração (L, C, fs, ligação),
  resumo, gráficos, e-mails e arquivos; dá para ressimular, ajustar e gerar de novo.

## v1.8.0 – 19/11/2026 – Validação com os filtros fabricados
- Rodados 9 projetos reais (IHR/Randon, SENAI, Gelluns, Install, AB-Powertrain, GRATT, Franklin, ASA) + Schaffner FN5040 e medições Fluke (SENAI, IHR).
- Corrigido: o "pior caso teórico" de ressonância de baixa ordem (velocidade exata + tolerâncias) era crítico e reprovava todo LC sem resistor – agora é ALERTA.
  Críticos novos: consequência no capacitor nesse pior caso (I e Û) e THD total nominal na f máx (PWM + baixa ordem ≤ 6 %).
- Padrão Electric: SÓ LC sem resistor (cascata_topologias = [LC]); RC/LCL apenas por escolha na tela de comparação.
- fr mínima = 13 × f saída máx (calibrada nos filtros que funcionam em campo: 13,3–15×).
- Pasta validacao/: casos_reais.py (roda tudo de novo) e relatorio.py (planilha comparativa).

## v1.7.3 – 19/11/2026
- **Correção – sobremodulação** (aviso do usuário: a corrente do filtro saía menor que a da carga).
  - No ponto 60 Hz/In, com tensão de barramento insuficiente, a simulação mantinha a f.c.e.m. fixa e a corrente do motor caía (293 → 247 A).
  - Agora a CORRENTE de carga é mantida e só a tensão cai (função `op_efetivo`), no Python e no deck ATP.
  - A&W: inversor 289 A, motor 293 A e capacitores 11,5 A ∠+90°; a soma é vetorial.
- **ATP**: passo de tempo = submúltiplo exato da portadora (meio passo de defasagem no TACS).
  Isso elimina o jitter numérico das bordas, que gerava harmônica espúria a 48 Hz.
- **Nova verificação (alerta)**: ressonância natural do LC com o motor em paralelo × harmônicas altas do tempo morto (h29–h49).
  - Encontrada pela dupla checagem ATP: na A&W, a 41 Hz a h35 (1435 Hz) cai sobre a ressonância natural (~1430 Hz).
  - LC puro tem ganho ~55 nesse ponto; LC + RC tem ganho 2,4.
- Pastas de cliente: reaproveita a pasta existente mesmo com o nome escrito de forma diferente (acentos, LTDA etc.).

## v1.7.2 – 19/11/2026
- Projetos organizados em **uma pasta por cliente**: `PROJETOS\<Cliente>\<data>_<código>`.
  - O nome do cliente sai sem LTDA, S/A, (REVENDA) etc.
  - Quando a mesma solicitação é reprocessada no mesmo dia, ganha o sufixo _hhmm e a anterior não é sobrescrita.
- `ABRIR_FSEN.bat`: abre a plataforma com dois cliques.
  - Copia o programa do drive para o computador, encontra o Python (Anaconda primeiro) e instala as bibliotecas na primeira vez.
  - Abre o navegador automaticamente.

## v1.7.1 – 19/11/2026
- E-mails e ETs de fornecedores reescritos com contatos reais e conteúdo técnico completo:
  - **Cootrans** – Geraldo Nascimento, geraldogan@cootrans.com.br. O e-mail segue o padrão das cotações de 2022/23:
    L, Ir com ondulação, linearidade, sobrecarga, fs, dv/dt, classe H, perdas, espaço disponível e terminais.
  - **IFG** – André, ifg@ifg.com.br: capacitor B32361A4206J080, quantidade, norma IEC 61071, corrente aplicada × Imax.
    Desconta o estoque do catálogo e cita a OC anterior.
  - **Stampgraf** – Thiago, comercial3@stampgraf.com.br: novo e-mail e ET de plaqueta de identificação e adesivos.
  - Montagem, caixa e cabos: e-mails detalhados; a montadora continua "a definir".
- Indutor: classe H (180 °C, elevação ≤ 125 K) como padrão, como nas compras anteriores da Cootrans.
  A A&W passa a ter margem térmica de 27 K no indutor.
- Catálogo: os fornecedores ganharam os campos tratamento, telefone e referência.

## v1.7.0 – 19/11/2026
- **Dados faltantes automático** (novo módulo `fsen/dados_faltantes.py`):
  - checklist técnico de 20 itens: inversor, motor, cabos, local de instalação e requisitos;
  - detecta o que não veio no pedido (o leitor de IA registra os campos informados);
  - análise de sensibilidade: o projeto escolhido (mesmos L, C e fs) é refeito com valores plausíveis de cada dado
    ausente e classificado em CRÍTICO (reprova), IMPORTANTE ou CONFIRMAR. Valores testados:
    - fs 2 kHz;
    - ambiente 45 e 50 °C;
    - cabo de 100 e 200 m, cabo não blindado;
    - altitude 2000 m;
    - FP 0,80;
    - dispersão do motor 0,10 e 0,20 pu;
    - operação a 66 Hz.
  - Gera o e-mail ao cliente por prioridade, com a premissa adotada e o motivo de cada pergunta.
  - Gera o questionário técnico (.docx) e a planilha de sensibilidade.
  - Acrescenta uma tabela no memorial e uma seção no RESUMO.
  - Na tela, o e-mail aparece logo após o dimensionamento.
- Pedido: novos campos para esses dados; o leitor de IA passa a extraí-los dos e-mails:
  - temperatura ambiente, altitude, modo de controle, filtro EMC e aterramento;
  - motor para inversor, mancal isolado, tipo e seção do cabo;
  - alimentação auxiliar, espaço disponível, entrada de cabos e tipo de carga.
- A&W: 13 itens a confirmar, 3 críticos:
  - fs fixa: com 2 kHz reprova;
  - modo de controle;
  - temperatura ambiente: a 45 °C o indutor classe F reprova.

## v1.6.0 – 19/11/2026
- **Dupla checagem automática no ATP-EMTP** (novo módulo `fsen/atp.py`):
  - a plataforma gera o deck .atp da mesma rede simulada no Python:
    - inversor PWM em TACS com a mesma SVPWM de amostragem regular;
    - L1 com Rp de perdas e banco Δ/Y com ramo RC opcional;
    - cabo em células π;
    - motor R-L com f.c.e.m. por Norton e Cwf.
  - O ATP do PC (C:\ATP\atpmingw\tpbig.exe) roda em segundo plano, sem janela.
  - A plataforma lê o .pl4 e compara 12 grandezas por ponto de operação, com tolerância.
  - Gera a planilha de comparação, os gráficos sobrepostos e a seção 5.5 do memorial.
  - Sem ATP no computador: deixa os decks e o rodar_atp.bat em 01_Engenharia/ATP.
- Parâmetro `pelicular` na simulação: R constante para a comparação com o ATP.
- Catálogo: bloco `atp:` (habilitado, tpbig, pasta_trabalho).
- Validação na A&W em delta, 3 pontos (41, 48 e 60 Hz):
  - 36 de 36 grandezas convergiram;
  - tensões e correntes: diferença ≤ 0,6 %;
  - picos: ≤ 1,7 %;
  - THD: +6 % relativo (≈ 0,2 ponto percentual).

## v1.5.0 – 19/11/2026
- **Suportabilidade do capacitor conforme a norma do tipo do capacitor** (nova função `limites_capacitor`):
  - IEC 61071 (eletrônica de potência / filtro AC): Irms, Û recorrente (UN pico), dv/dt = Î/C, ponto quente e vida, todos do datasheet.
    Nas condições extremas de curta duração admite 1,10·UN (IEC 61071).
  - IEC 60831-1/2 (capacitor de correção de FP): 1,10·UN; Imax pelo fator do datasheet (mínimo 1,3·IN); Û ≤ 1,2·√2·UN.
  - IEEE Std 18 (informativo, só para capacitor IEC 60831): 110 % V, 120 % Vpico, 135 % I, 135 % kvar.
- Capacitor de estoque corrigido pela placa (fotos dos projetos IFG/New Technologies) e pela OC IFG:
  **EPCOS/TDK B32361A4206J080** (FilterCap MKP AC, chamado de "PEC"), 20 µF ±5 %, 480 V RMS, UN 680 V pico, IEC 61071.
  Imax 20 A, Î 800 A, Rs 4,3 mΩ, ponto quente 85 °C, 100 mil h, Ø63,5 × 70 mm, 0,3 kg, R$ 129,40.
  - Antes: tratado como PFC IEC 60831 com limite de 1,3·IN = 4,7 A.
- Ponto quente, vida e estudo térmico do painel passam a usar os limites próprios de cada capacitor.
- ET e BOM informam a norma do capacitor e a corrente aplicada versus a admissível.
- A&W 293 A / 440 V reprocessado:
  - LC puro em **Delta** aprovado com **6 capacitores**.
  - Estrela com 15 capacitores.

## v1.4.1 – 19/11/2026
- Correção: teste de condições extremas aplicava a tolerância de L/C duas vezes (resultado pessimista).

## v1.4.0 – 19/11/2026
- **Modelo do sistema**: cabo filtro→motor em células π (R, L, C fase-terra e fase-fase; seção, paralelos, comprimento, blindado) e motor com dispersão, efeito pelicular e capacitância enrolamento–carcaça. Tensão, THD, pico e dv/dt avaliados nos TERMINAIS DO MOTOR.
- **Modo comum e terra**: tensão de modo comum no motor, corrente no PE/blindagem (RMS e pico nas comutações) e tensão estimada no mancal; opção de filtro "all-pole" (centro-estrela ao barramento CC).
- **Suportabilidade dos capacitores** (Δ e Y): pico de tensão com harmônicas, corrente RMS, perdas ESR + dielétrico, ponto quente, vida estimada, dv/dt.
- **Estudo térmico do painel** (IEC TR 60890 / IEC 61439-1): perdas por componente, perfil de temperatura do ar, temperatura de cada componente (indutor, capacitores, resistores, cabos, bornes, superfície), escolha automática do nº de ventiladores e do arranjo (indutor embaixo × capacitores na entrada de ar), mapa térmico.
- **Robustez**: ressonância de baixa ordem verificada nos cantos de tolerância (L ±5 %, C −5/+10 %) e teste de condições extremas (rede ±10 %, L/C, cabo 2×, sem cabo).
- **Ligação Δ/Y** selecionável no pedido e no catálogo.

## v1.3.0 – 19/11/2026
- **Topologias** (prática dos fabricantes): LC sem resistor (padrão – Schaffner, TDK, ABB, Danfoss, TCI), LC + ramo RC paralelo (Rd ótimo de Erickson), LC + resistor série, LCL, LCL + RC. Resistor em paralelo com o indutor descartado (dissiparia a tensão de chaveamento).
- **Cascata automática**: o otimizador tenta primeiro LC sem resistor; só passa às outras se nenhuma configuração LC for aprovada. Na tela de pedido é possível forçar topologias.
- Tela de ajuste: escolha do amortecimento (nenhum / RC paralelo / série), Cd por ramo, Rd ótimo ou em Ω; painel **Comparar topologias** com carregamento direto no ajuste.
- Simulação inclui ramo RC (perdas e corrente dos capacitores de amortecimento verificadas).
- **Capacitores permitidos**: restringir a otimização aos capacitores do estoque (tela do pedido, `--capacitor` na linha de comando ou `capacitores_permitidos` no catálogo).
- **IA selecionável**: Claude (padrão), ChatGPT, DeepSeek, Gemini, Mistral, Grok, OpenRouter e Ollama local (offline); modelo editável; queda automática para leitura por regras sem chave/rede. Configuração em dados/ia.yaml.

## v1.2.0 – 19/11/2026
- **Tela "Ajuste manual e ressimulação"**: abre com a solução automática e permite editar fs, L1 (em µH ou uk %), L2 (LCL), capacitor do catálogo ou personalizado (µF, tensão, Imax, preço), fechamento Δ/Y, nº por ramo ou ressonância desejada, resistor de amortecimento (por Q ou em Ω). Ressimula em ~1–3 s com todas as verificações, gráficos e comparação lado a lado com o automático; gera o pacote completo com a configuração manual (pasta *_AJUSTE-MANUAL-hhmm*).
- **Tela "Critérios de projeto"**: limites (THD, ressonância, uk, ondulação, capacitores, tensão no motor, térmica) e pesos da otimização editáveis, gravados no catálogo preservando comentários.

## v1.1.0 – 19/11/2026
- **Otimização global multiobjetivo como motor padrão** (todos os pedidos): varre fs do inversor (2–8 kHz), uk 4–15 %, tipo/ligação/quantidade de capacitores e amortecimento; ~1.000–4.000 configurações simuladas por pedido; fronteira de Pareto e nota ponderada (custo, confiabilidade, tamanho, perdas, THD, queda).
- **Simulação PWM exata**: instantes de chaveamento analíticos (amostragem regular simétrica) e espectro sem quantização. Corrige harmônicas falsas da v1.0 que levavam a ressonâncias baixas e resistor de amortecimento desnecessário.
- Pré-filtro de THD recalibrado; ripple medido com resolução fina.
- Perdas do indutor calibradas na linha Schaffner FN5040 (cobre + núcleo/Steinmetz em fs).
- Derating do inversor por frequência de chaveamento.
- Índice de confiabilidade (capacitores, resistor, margem de ressonância, regra europeia fr ≥ 20·f máx, densidade de perdas).
- Custo da versão IP00 (sem caixa) calculado em cada configuração.
- Memorial com mapa de Pareto; planilha com todas as configurações simuladas.
- Caso A&W 293 A: uk 8,5 %, 12 × 30 µF em estrela, fr ≈ 1,04 kHz, sem resistor; −R$ 2,2 mil e −710 W por filtro vs v1.0.

## v1.0.0 – 19/11/2026
- Primeira versão: substitui a planilha "Filtro Senoidal LC_Ver_1.0".
- Leitura automática de solicitações (Claude API + extrator por regras de reserva).
- Otimizador LC/LCL: varre uk 4–10 %, frequência de ressonância e arranjos reais de capacitores (Δ/Y, n por ramo, TDK PEC / WEG UCW 20 µF 480 V), com opção de resistor de amortecimento.
- Simulação PWM (SVPWM) em regime permanente exato: THD, Vpico, dv/dt, correntes por ramo, ondulação, reserva de tensão do inversor; resposta em frequência; robustez à ressonância de harmônicas de tempo morto.
- Componentes reais: indutor (L, In térmica, Isat, ripple, perdas, massa), banco de capacitores (V, I por unidade, descarga), resistores de amortecimento.
- Arranjo na caixa metálica, térmica/ventilação, cabos (NBR 5410), desenhos A3 (vistas, cortes, 3D, vista externa, diagrama trifilar, lista de cabos).
- Documentos: memorial de cálculo, proposta, folha de dados, ET + e-mail por fornecedor, RFQ de montagem, caderno de montagem, planilha BOM/custos/preço.
- Histórico SQLite de projetos e clientes, importador de pastas antigas, calibração de custo por cotações reais.
- Interface web (Streamlit) e monitor de e-mail (IMAP) com rascunho automático de resposta.
- Caso de validação: A&W Suprimentos – 3 × 293 A / 440 V (ACS580-01-293A-4, bomba 175 cv).
