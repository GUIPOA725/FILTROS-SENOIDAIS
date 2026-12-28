# Marco de comparação – ferramentas de filtros do mercado × Plataforma FSEN

Data: 28/12/2026. Pesquisa em páginas públicas dos fabricantes (links no fim). O que não foi confirmado em fonte pública está
marcado como NÃO CONFIRMADO. Este arquivo é interno: não vai a fabricante, montadora ou instaladora.

Público da FSEN (Guilherme, 28/12/2026): plataforma de DESENVOLVIMENTO de filtros e de estudos, de uso interno dos engenheiros da
Electric. Não é ferramenta para cliente nem de venda. A comparação abaixo serve para medir profundidade técnica e facilidade de
uso pelo engenheiro, não para copiar as calculadoras comerciais (feitas para o cliente escolher um produto).

## 1. O que cada ferramenta do mercado faz

| Ferramenta | Tipo | O que faz | Limite |
|---|---|---|---|
| Mirus SOLV | programa gratuito do fabricante | estima THDi/THDv com inversores (reator CA, indutor CC, multipulso) e com o filtro passivo da própria Mirus; formas de onda e espectro; relatório IEEE 519; compara 2 cenários; energia; exporta espectro | só produtos Mirus; rede simples; sem medição de campo, sem ressonância de rede, sem projeto físico |
| Danfoss MyDrive Harmonics (sucessor do MCT 31 / HCS) | web, com nível "Expert" por licença | estima distorção de corrente e tensão da instalação, diz se precisa de filtro e simula as soluções Danfoss; relatório para baixar | só produtos Danfoss; modelagem de AHF/AAF não confirmada nas páginas lidas (NÃO CONFIRMADO) |
| TCI HarmonicGuard Solution Center | web gratuito | dimensiona filtro passivo/ativo TCI para meta de harmônicas e fator de potência | só produtos TCI; sem rede detalhada |
| MTE Harmonic Calculator | calculadora web | estimativa IEEE 519-2014 | conteúdo não lido em detalhe (NÃO CONFIRMADO) |
| NEPSI (hoje AMSC) | planilhas gratuitas | parâmetros de filtro sintonizado, passa-alta e tipo C; verificação de capacitor, reator, resistor e fusível; reator de inrush; ajuste de relé de desequilíbrio | planilhas soltas, foco em média tensão; o estudo de rede fica em outro programa |
| ABB DriveSize | web e PC, gratuito | seleção de inversor, motor e trafo; calcula harmônicas na rede | dimensionamento de filtro ativo PQF não encontrado (NÃO CONFIRMADO) |
| Schneider | EcoStruxure Motor Management Design | mostra as harmônicas geradas pelos inversores | para o AccuSine a página manda procurar o representante: não há ferramenta pública de dimensionamento |
| Schaffner PQS | simulador web | modela rede trifásica de BT, simula e verifica a norma escolhida | só produtos Schaffner |
| Eaton | calculadora gratuita + CYME (pago) | estimativa IEEE 519; no CYME, estudo de rede com fontes harmônicas e filtros | calculadora simples; CYME é programa de rede, não projeta o painel |
| Powerside, Hubbell | calculadoras web | dimensionam o filtro ativo próprio | só o produto próprio |
| ETAP, SKM PTW (HI_WAVE), EasyPower, CYME | programas de rede pagos | fluxo harmônico e varredura em frequência; ETAP dimensiona filtros pela IEEE 1531 | rede estática no domínio da frequência; não leem medição, não calibram, não projetam o equipamento |

Resumo: as ferramentas de fabricante vendem o próprio produto com uma rede simplificada; os programas de rede fazem o estudo,
mas param antes do equipamento. Nenhuma das fontes lidas mostra uma ferramenta que vá da medição ao painel.

## 2. Onde a FSEN já está à frente (verificado no código e nos projetos rodados)

1. Todos os tipos numa plataforma: senoidal, dessintonizado, sintonizado, amortecido, AHF, SVG e híbrido.
2. Independente de fabricante: compara soluções pela meta do cliente (caso CASAN: 5/7/11, amortecido, AHF, híbrido).
3. Simulação no tempo (ATP) com ponte de diodos, indutor e capacitor CC, chaveamento, capacitância da MT – mostrou na CASAN a
   diferença de 1,4 ponto para o cálculo em frequência com o filtro de 5ª (PTW 6,0 % × ATP 7,4 %).
4. Calibração com medição de campo (Dranetz): Thévenin medido, tensão de fundo da distribuidora, banda de 2–3 kHz.
5. Projeto do equipamento: reator por MEF, capacitores, proteção, transitórios de manobra, térmica do painel.
6. Projeto executivo: esquema, 2D, 3D, lista de material, conferência automática entre eles, RFQs, planta e BIM da instalação.
7. Verificações por norma com check (IEC 61439, 61921, 60831, IEEE 18, 519, 1531, 1584, NBR 5410) e fonte de cada valor.

## 3. Onde a FSEN ainda perde (o que falta para ser o marco)

| Lacuna | Quem faz hoje | O que construir |
|---|---|---|
| Qualquer engenheiro da casa usar sem ajuda | SOLV, MyDrive, PQS (tela simples) | módulo "Estudo de rede" com telas totalmente editáveis, cada premissa visível e alterável, como nas plataformas de QEE e de proteção; estimativa rápida só como triagem interna antes do ATP |
| Motor de casos e banco de dados | nenhum concorrente tem | `fsen/casos_campo.py` + `dados/casos_campo/` com tela: criar, duplicar, partir do mais parecido |
| Calibração automática | nenhum | generalizar os scripts da CASAN (Thévenin, C da MT, indutor CC) |
| Biblioteca de cargas | SOLV, MyDrive, DriveSize (inversores por modelo) | biblioteca de inversores por fabricante e topologia (6/12/18 pulsos, AFE, reator CA/CC), com fonte |
| Importar medição direto | nenhum fabricante; a QEE da casa lê Dranetz | ler pela PlataformaQEE (só leitura) e outros medidores (CSV, PQDIF, COMTRADE) |
| Importar a rede | ETAP/PTW são a origem | ler `INPUT.RPT` do PTW pela lógica da PlataformaPROTEÇÃO (só leitura) |
| Relatório de conformidade em um clique | SOLV (IEEE 519), PQS | relatório PRODIST Módulo 8 e IEEE 519-2022 gerado do caso |
| Comparar cenários lado a lado | SOLV (2 cenários) | ranking de N alternativas pela meta, com custo e perdas |
| Energia e retorno | SOLV | perdas e payback por alternativa (sem preços no código: tabela externa) |
| Lado do motor no mesmo motor de casos | nenhum | levar os casos reais do senoidal para a mesma estrutura |
| Velocidade | calculadoras são instantâneas | o projeto físico leva 45 min a 2 h (MEF); cache do reator já verificado e fila em segundo plano |

## 4. Roteiro proposto

1. Banco de casos com tela editável, CASAN como primeiro caso (lado da rede).
2. Calibração automática e gerador de alternativas com ranking.
3. Importadores: PTW (rede), QEE/Dranetz e arquivos genéricos (medição).
4. Biblioteca de inversores e modo rápido de estimativa.
5. Relatório de estudo e de conformidade (PRODIST, IEEE 519-2022).
6. Lado do motor (senoidal) na mesma estrutura.
7. Uso pelos engenheiros da casa: instalação pelo Drive, ajuda nas telas, casos de exemplo e um roteiro de teste com um colega.

## Fontes

- Mirus SOLV: https://ww.mirusinternational.com/solv.php
- Danfoss MyDrive Harmonics: https://www.danfoss.com/en-us/about-danfoss/news/dds/mydrive-harmonics-software-from-danfoss-drives-provides-breakthrough-technology-to-manage-harmonic-distortions/
- Danfoss MCT 31: https://www.danfoss.com/en-gb/service-and-support/downloads/dds/vlt-motion-control-tool-mct-31
- TCI: https://transcoil.com/wp-content/uploads/2019/09/HGA-Brochure-V2.pdf
- MTE: https://mtecorp.com/test-for-harmonic-calculator/
- NEPSI/AMSC planilhas: https://www.amsc.com/all-resources/spreadsheet-tools/
- ABB DriveSize: https://www.abb.com/global/en/areas/motion/digital-tools/drivesize
- Schneider (comunidade): https://community.se.com/t5/Solutions-for-Motor-Management/How-to-ensure-you-make-the-right-design-for-motor-application-in/td-p/280138
- Schneider AccuSine: https://productinfo.se.com/nadigest/5c51d645347bdf0001f1f280/Master/17704_MAIN%20(bookmap)_0000041932.xml/$/AccuSinePCSAHF-AC01231F
- Schaffner PQS: https://pqs.schaffner.com/manual.pdf
- Eaton: https://www.eaton.com/us/en-us/products/utility-grid-solutions/software-modules/harmonic-analysis.html
- ETAP: https://etap.com/product/harmonic-filters-sizing-software
- Powerside: https://powerside.com/power-quality-calculators/
- Hubbell: https://www.hubbell.com/powerohm/en/harmonic-calculator

## 5. Recursos: o que a plataforma tem e o que ainda precisa (28/12/2026)

Levantado no código (`fsen/`, 116 módulos) e nas bibliotecas instaladas; pesquisa em Eng-Tips, artigos e ferramentas abertas.
A busca no Eng-Tips rendeu pouco (2 tópicos úteis, lidos só pelo resumo da busca); os artigos foram vistos pelo resumo, não na íntegra.

### 5.1 Já existe
- ATP instalado (`C:\ATP`), MEF do reator (ngsolve), 3D (pyvista), DXF (ezdxf), DOCX/PDF, arco (IEEE 1584), Streamlit.
- Torque e parafusos já aparecem em 25 e 15 módulos; tolerância e envelhecimento em 8 e 7; varredura em frequência em 12.
- Leitura do Dranetz (.ddbx) pela PlataformaQEE (só leitura).
- Bases em `dados/`: componentes, disjuntores, reatores, inversores (manuais e tecnologias), fabricantes, regras de instalação.

### 5.2 Falta no código (posso fazer sem recurso novo)
| Recurso | Por quê | Fonte |
|---|---|---|
| Telas totalmente editáveis | só 2 arquivos usam tabela editável (`data_editor`) | comparação com QEE/PROTEÇÃO |
| Sensibilidade estatística (Monte Carlo) de tolerância, temperatura e envelhecimento sobre sintonia, DHT e ressonância | hoje há tolerância por caso extremo, sem distribuição | Azebaze Mboving et al., Energies 2022; Mohamed et al., IEEE Access 2026 |
| Falha de elemento/unidade capacitiva (perda de capacitância → sintonia sobe) | não há no código | guia de projeto de filtro do PSCAD |
| Harmônicas pares e não características em transitório de carga (aceleração) | caso real: filtro desarmando por ressonância paralela abaixo da sintonia | tópico Eng-Tips "tripping of harmonic filter" |
| Estabilidade do AHF/SVG com a impedância da rede e com capacitores existentes (critério de impedância) e interação entre módulos em paralelo | só 3 módulos tratam estabilidade | Lei et al., IEEE TIE 2020; Aalborg (inversores em paralelo) |
| Motor de casos, calibração automática, ranking | seção 3 | – |
| Lista até o último parafuso com conferência 3D × lista por ferragem | existe por componente; ferragem ainda parcial | – |

### 5.3 Precisa de recurso externo (depende do Guilherme)
| Recurso | Para quê | Situação |
|---|---|---|
| Autorização para instalar bibliotecas Python | leitor COMTRADE; OpenDSS (conferência independente da varredura em frequência, EPRI); CAD sólido com exportação STEP (cadquery/build123d) | nenhuma instalada; não instalo sem ok |
| Leitor PQDIF | medidores que não são Dranetz | biblioteca Python NÃO CONFIRMADA; alternativa: exportar CSV do medidor |
| Git local em `C:\PlataformaFILTROS` | histórico e duas sessões trabalhando sem sobrescrever | hoje só a cópia do rascunho tem git |
| Normas em PDF | IEEE 1531, IEEE 519-2022, IEC 61642, IEC 61000-4-7 e 4-30, IEC TR 61000-3-6, IEC 61439-1/2 | confirmar quais a Electric tem |
| Catálogos e CAD (STEP/DWG) dos componentes reais | capacitores, reatores, resistores de grade, ventiladores, gabinetes, barramentos, ferragens | 3D hoje é paramétrico, medidas de catálogo |
| Espectros/dados de inversores por modelo | biblioteca de cargas (WEG, Danfoss, ABB, Schneider, Vacon) | parcial em `dados/inversores_*.yaml` |
| Projetos e medições antigos do Drive | povoar o banco de casos (antes e depois do filtro) | só a CASAN está gravada |
| Medição pós-instalação de algum filtro | validar o resultado previsto | não há |
| Arquivos de projeto do PTW (não só o PDF) | importar a rede direto | CASAN veio do PDF |
| Um colega para testar | medir se usa sem ajuda | – |
| Tempo de máquina | MEF leva 45 min a 2 h e vaza memória | corrigir o vazamento e guardar reatores já verificados |

### Fontes desta seção
- Eng-Tips, filtro desarmando: https://www.eng-tips.com/threads/tripping-of-harmonic-filter.68135
- Eng-Tips, capacitores dessintonizados: https://eng-tips.com/threads/de-tuned-capacitors-pfc-and-harmonics-filters-question.140694
- Tolerância e dessintonia (Energies 2022): https://mdpi.com/1996-1073/15/5/1894/xml
- Projeto de filtro passivo (PSCAD): https://www.pscad.com/webhelp/Master_Library_Models/Passive/Filters/Passive_Filter_Design.htm
- Estabilidade do filtro ativo (TU Delft, IEEE TIE): https://pure.tudelft.nl/ws/files/85430232/TXT_20_TIE_2584.pdf
- Inversores em paralelo (Aalborg): https://vbn.aau.dk/ws/files/206305047/harmonic_stability_assessment_for_multi_paralleled_grid_connected_inverters.pdf
- OpenDSS, fluxo harmônico: https://opendss.epri.com/HarmonicFlowAnalysis.html
