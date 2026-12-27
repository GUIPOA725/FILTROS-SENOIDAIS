# Artigo CASAN (AHF SiC × passivo sintonizado) – revisão bibliográfica, rodada 2 (27/12/2026)

Status: **V** = página/resumo aberto e dados conferidos · **M** = metadados conferidos (Crossref), texto ainda não lido · **B** = achada na busca (título/link), falta abrir o texto antes de citar ·
**P** = fonte primária do caso (documento do fabricante, norma ou dado de campo).
Regra: V e P entram; M entra só como citação de apoio; B fica até ser conferida.

## 1. AHF × ressonância da rede (argumento central: a injeção até a 50ª amplifica 2–2,5 kHz)
| St | Referência | O que sustenta no artigo |
|---|---|---|
| V | R. Hou, P. Wang, J. Wu, D. Xu, "Research on Oscillation Suppression Methods in Shunt Active Power Filter System", *Energies* 15(9):3125, 2022. doi:10.3390/en15093125 | Separa a oscilação do APF em amplificação pela ressonância do LCL e auto-oscilação com carga capacitiva; compensação seletiva é a prática de engenharia para conter; amortecimento virtual exige amostragem ~6× a ressonância. Base para: "compensar até a 50ª sobre a ressonância de 2–3 kHz amplifica; hmax 13 reduz" (nosso ATP). |
| V | R. Guzman Iturra, P. Thiemann, "Asymmetrical Three-Level Inverter SiC-Based Topology for High Performance Shunt Active Power Filter", *Energies* 13(1):141, 2020. doi:10.3390/en13010141 | APF com detecção de tensão funciona como resistor harmônico virtual e amortece a ressonância L-rede × C; SiC 3 níveis – contexto do módulo SiC CoePower (ganho de eficiência da topologia assimétrica só acima de ~60 kHz). |
| V | B. Xie, L. Zhou, M. Mao et al., "Analysis of resonance and harmonic amplification for grid-connected inverters", *IET Gener. Transm. Distrib.* 13(10), abr/2019. doi:10.1049/iet-gtd.2018.6499 | Amplificação harmônica sempre acompanha baixa margem de estabilidade; o centro da distribuição harmônica é onde a margem é menor – o conversor precisa de margem de fase contra as harmônicas de fundo da rede. Base teórica para a amplificação de 2–2,5 kHz do AHF. |
| V | X. Chen, K. Dai, C. Xu et al., "Harmonic Compensation and Resonance Damping for Shunt Active Power Filter with Selective Closed-Loop Regulation of Terminal Voltage", *IET Power Electronics* 10(6), dez/2016. doi:10.1049/iet-pel.2016.0344 | Com ressonância paralela entre a impedância da linha e carga capacitiva, o APF convencional (que só compensa a corrente da carga) não elimina a distorção da tensão no PCC; propõe condutância virtual seletiva. Exatamente o mecanismo da CASAN (C da MT + L da Celesc). |
| B | Overview "Damping techniques for grid-connected VSC based on LCL filter", *Renew. Sustain. Energy Rev.* (ScienceDirect S1364032117311206) | Lacuna: a maioria dos trabalhos supõe rede sem harmônicas – o nosso caso é rede distorcida e ressonante (contribuição do artigo). |
| V | K. Lee, W. Yao, D. Carnovale, Y. Huang, "Harmonics Performance and System Stability Evaluation between 18-Pulse and LCL Filter Based Active Front End Converters under Weak Grid Condition", IEEE APEC 2017, pp. 2476–2483 (texto completo, Drive da Electric) | Conversor PWM com LCL em rede fraca: ressonância LCL+rede cai para ≈1,98 kHz e domina o espectro (THDi 19,6 % simulado, 32,3 % medido em 10 kW, no limite da instabilidade); corrigido reduzindo a banda do controle de corrente de 220 para 110 Hz. O retificador a diodos é inerentemente estável na mesma rede. Mesmo fenômeno e faixa da CASAN (2–2,5 kHz). |
| V | X. Wang, F. Blaabjerg, P. C. Loh, "Grid-Current-Feedback Active Damping for LCL Resonance in Grid-Connected Voltage-Source Converters", *IEEE Trans. Power Electron.* 31(1), 2016 – via nota técnica imperix TN123 (L. Horrein, 2021; Drive da Electric) | O LCL tem ressonância própria que exige amortecimento (passivo com resistor ou ativo pelo controle); sem o amortecimento ativo o conversor fica instável em milissegundos (simulação imperix, ressonância ≈2,5 kHz). Apoio: o AHF depende do controle para não amplificar a ressonância. |

## 2. Inversor 6 pulsos, indutor CC × reator CA, barramento CC
| St | Referência | O que sustenta |
|---|---|---|
| P | WEG, CFW11 brochure 50019076 (pág. 12, 19, 33) | CFW110720T4 tamanho G; indutor CC interno até G; 2 kHz. |
| P | WEG, Manual do usuário CFW-11 mec. F a H (Tab. 3.2, 8.1; nota do reator de 3 % no H) | Correntes, chaveamento, reator obrigatório no H. |
| P | ABB, ACS880-04F hardware manual (2019), "DC connection data" | Cdc de inversor similar 400 V: 649 A = 14 mF, 725 A = 21 mF (premissa Cdc 15,8 mF). |
| B | Eaton AP040109EN "AC Line Reactors vs DC Link Chokes"; Yaskawa WP.AFD.02; Schneider "DC chokes versus AC line reactors" | Indutor CC e reator CA dão THDi parecido (~30–45 %); DC choke + 5 % CA: 43 → 28,5 % (Schneider). Coerente com 32,5 % medido. Notas de fabricante – usar como apoio, não como prova. |
| P | Medição Dranetz INV500 + varredura ATP (`link_cc_varredura.py`) | Indutor CC identificado 1,5–3 %; Cdc não identificável pela corrente a plena carga. |

## 3. Notches de comutação e estabilidade (Eng-Tips / Middlebrook)
| St | Referência | O que sustenta |
|---|---|---|
| P | Eng-Tips, "VFD Resonance With AC Grid" (thread 517486, mar/2024 – tópico do autor) – respostas de M. Empson (impedância incremental negativa / Middlebrook) e iop95 (rede sem amortecimento) | Hipóteses de campo que o ATP confirma: ressonância 2–3 kHz excitada pela comutação, sem amortecimento. Citar como discussão técnica, não como fonte de valor. |
| M | M. Wu, D. D.-C. Lu, "Active stabilization methods of electric power systems with constant power loads: a review", *J. Mod. Power Syst. Clean Energy* 2:233–243, 2014. doi:10.1007/s40565-014-0066-y | Revisão de instabilidade com carga de potência constante (Middlebrook) – apoio à hipótese do Empson. |
| B | arXiv 1803.01918 "Stability of DC Networks with Generic Load Models" | Origem e limite do critério de Middlebrook (ganho de laço menor < 1). |
| V | A. H. Hoevenaars, M. McGraw, K. Rittammer, "Preventing Centrifuge Failures Due to Voltage Distortion on a Drilling Rig", *IEEE Trans. Ind. Appl.* 52(1):633–640, 2016. doi:10.1109/TIA.2015.2461620 (texto completo lido) | Notches de comutação e o "voltage ringing" também ocorrem com ponte de diodos (mais severos com tiristores); o ringing vem da ressonância entre a capacitância do sistema e a indutância natural (seção II-D). THDv até 25 % em rede fraca, falhas de inversores; filtro passivo série reduziu a profundidade do notch pela metade. Sustenta o mecanismo ① da CASAN (notches dos diodos excitando a ressonância 2–3 kHz). |
| V | Electrotek Concepts, "Voltage Notching and Distribution Systems – Large Induction Motor Drive", PQSoft Case Study PQS0320, 18/07/2003 (republicado no Power Quality Blog, 2022; Drive da Electric) | Notches de comutação excitam a frequência natural do sistema (capacitância de linhas/cabos/capacitores em paralelo com a indutância da fonte) em rede de baixo Scc; oscilação ≈60ª harmônica medida em 25 kV, reproduzida no EMTP; queimou capacitores de surto de motor em alimentador vizinho; filtro passa-alta não amortece a ressonância alta; resolvido com banco de capacitores que deslocou a ressonância. Mesmo mecanismo ① da CASAN (C da MT + L da Celesc, 2–3 kHz) e mesma ferramenta (ATP/EMTP). Ressalva do texto: o caso é de retificador controlado/CSI; na CASAN é ponte de diodos com notch menor (Hoevenaars mostra que o diodo também produz). |
| V | IEEE Std 519-1992, §8.5 (área do notch) e §10.3 / Tab. 10.2 (limites em BT: profundidade 20 %, THDv 5 %, área 22 800 V·µs em 480 V – corrigir por V/480, ou seja ≈18 050 V·µs em 380 V, para "sistema geral") (texto completo, Drive da Electric) | Critério normativo para avaliar os notches medidos no Dranetz. Citar como edição de 1992 (a de 2014 não foi conferida para este item). |

## 4. Filtro passivo sintonizado
| St | Referência | O que sustenta |
|---|---|---|
| V | IEEE Std 1531-2020, *Guide for the Application and Specification of Harmonic Filters* (aprovada 24/09/2020) | Norma do passivo shunt (dimensionamento, componentes, proteção). Ressonância paralela abaixo da sintonia (h 4,8 → paralela abaixo de 288 Hz) – conferir a cláusula no texto da norma. |
| V | IEEE Std 1531-2003, *Guide for Application and Specification of Harmonic Filters* (texto completo, Drive da Electric) | §6.6.2: o filtro sintonizado cria ressonância paralela com o sistema logo abaixo da sintonia; desvios dos componentes ou da rede a deslocam e pode haver "amplificação de tensão danosa" – por isso sintonizar 3–15 % abaixo. §6.6.6.2: o passa-banda tem ressonância paralela alta abaixo da sintonia e filtragem pobre muito acima dela. §5.2.8: o filtro passa-alta amortecido é usado para atenuar notches de comutação (Ludbrook 1988). Citar a 2003 com cláusula; a 2020 só como edição vigente. |
| B | EC&M "The Devil in the Details" | Ressonância paralela ~1 ordem abaixo da sintonia (secundária – só apoio). |

## 5. 2–150 kHz (supraharmônicas) e chaveamento do AHF
| St | Referência | O que sustenta |
|---|---|---|
| V | CIGRE WG C4.31, TB 799 "Assessment of conducted disturbances above 2 kHz in MV and LV power systems", ELECTRA 310, jun/2020 | Sem norma de medição acordada em 2–150 kHz; impedância varia muito com a frequência e no tempo – limita a comparação da faixa 2–9 kHz do ATP. |
| B | IEC 61000-2-2:2002/AMD1:2017 | Níveis de compatibilidade 2–30 kHz (não intencional). |
| B | IEC TS 62578 | Emissão recomendada 2–150 kHz de conversores ativos (AFE/AHF). |
| M | S. K. Rönnberg, M. H. J. Bollen, H. Amaris, G. W. Chang, I. Y. H. Gu, Ł. H. Kocewiak, "On waveform distortion in the frequency range of 2 kHz–150 kHz—Review and research challenges", *Electr. Power Syst. Res.* 150:1–10, 2017. doi:10.1016/j.epsr.2017.04.032 | Revisão de supraharmônicas (faixa onde fica o chaveamento do AHF). |
| V | Mirus International, "Supraharmonics – The Next Big PQ Concern", apresentação técnica, set/2020 (Drive da Electric; fabricante de filtro passivo – usar só os fatos citados com fonte) | 2–150 kHz; a maioria dos analisadores mede só até a 50ª; IEC 61000-4-7 usa bandas de 200 Hz em 2–9 kHz e IEC 61000-4-30 bandas de 2 kHz em 9–150 kHz; AHF paralelo é "suscetível ao THDv de fundo" e introduz harmônicas de alta frequência; LCL ressoa com a rede e, em rede fraca, a ressonância desce para perto de harmônicas predominantes; lacuna normativa entre a 50ª e 150 kHz. Cita Morán, Espinoza et al., *IEEE TIA* 2004 (problemas práticos de AFE) – conferir no original antes de citar. |
| V | S. J. Ranade, W. Xu, "An Overview of Harmonics Modeling and Simulation", cap. 1 do tutorial IEEE PES (Task Force on Harmonics Modeling and Simulation; Drive da Electric) | Método: varredura de frequência (impedância de Thévenin no barramento) para achar ressonâncias paralelas; fontes múltiplas exigem fase das harmônicas; cabos > 150 m devem ter capacitância modelada; capacitância parasita de trafos só pesa acima de ~4 kHz. Justifica a metodologia do ATP e o limite de validade acima de 4 kHz. |

## 6. Equivalente de Thévenin harmônico pela medição
| St | Referência | O que sustenta |
|---|---|---|
| V | S. Kasemuana, A. S. de Beer, J. H. C. Pretorius, "A Practical Method to Identify Contributions of Harmonics in Power Systems: Method and Application", *IREE* 16(4):304, 2021. doi:10.15866/iree.v16i4.19194 (resumo lido, hdl 10210/493857); versão AUPEC 2018 doi:10.1109/AUPEC.2018.8757956 | Dois instantes de carga + superposição, sem injeção – mesmo princípio do nosso Z = −ΔV/ΔI (2 → 3 inversores). |
| B | IEEE Access 2020 (doaj 7da9cc7c…); MDPI Energies 13(16):4259 | Variações e limitações (fundo variável do lado da concessionária). |

## 7. Trabalhos do autor (ResearchGate, perfil conferido no Chrome)
| St | Referência | Uso |
|---|---|---|
| V | J. Wolff, D. S. Tormam, G. Schallenberger, "Medição de Harmônicas em Inversores de Frequência com tecnologia Active Front End (AFE) e Inversores com Retificação a Diodo", XV CBQEE, jul/2023 | Espectro medido de inversor a diodo × AFE – base do modelo do CFW-11 e da discussão de 2–9 kHz. |
| V | G. Schallenberger, "Medição de Harmônicas em Inversores de Frequência com tecnologia Active Front End (AFE) e Filtro LCL de Entrada", artigo LinkedIn, jan/2022 (texto no Drive da Electric; precursor do CBQEE 2023) | Medição em fábrica de borracha: com filtro L o chaveamento (~4 kHz) passa à rede – VTHD 4,42 % até 3 kHz, mas 15,64 % até 15,3 kHz; com LCL 1,80 → 2,00 %. Conclusões do autor: LC/LCL/EMI podem ressonar e amplificar 5ª, 7ª e 11ª dos inversores de 6 pulsos da mesma rede; AFE e 6 pulsos no mesmo trafo com capacitores CA interferem; medidor limitado a 3 kHz (ordem 50) esconde a distorção. Base própria para medir até 9–15 kHz na CASAN e para a interação AHF × inversores a diodo. |
| V | J. Wolff, G. Schallenberger, "Melhora nos Indicadores de Qualidade de Energia utilizando Filtros de Harmônicas Sintonizados: Estudo de caso em indústria de têmpera de vidros", CBQEE, jul/2015 | Experiência de campo com sintonizado. |
| V | J. Wolff, G. Schallenberger, "Correção do Fator de Potência e Redução da Distorção Harmônica em planta industrial por meio de Banco de Capacitor Dessintonizado", CBQEE, jul/2013 | Dessintonizado. |
| V | J. Wolff, G. Schallenberger, "Análise Técnico/Financeira para Correção de Fator de Potência em Planta Industrial com Fornos de Indução", CBQEE, jul/2011 | Método técnico-financeiro (comparação de custo do artigo). |
| V | G. Schallenberger, "Filtragem de Harmônicas em Forno de Fusão por Indução para o Atendimento da Recomendação IEEE 519", relatório técnico, mar/2024 | IEEE 519 aplicada. |
| V | G. Schallenberger, "Problemas com Gerador e Inversor de Frequência? Um Filtro de Harmônica poderá resolver", artigo, mai/2020 | Caso do gerador × inversor (INV300 no gerador da CASAN). |
| V | G. Schallenberger, "Distorções Harmônicas – Uma visão na Prática", webinar PUCRS, nov/2020; "Comparativo de desempenho de grupos geradores de 375 kVA/380 V…", jul/2019 | Apoio. |

## Lacunas desta rodada
- Não achei estudo de campo público passivo × ativo em estação de bombeamento de água (só comparação de fabricante em data center – Mirus, viés comercial). → reforça a originalidade do artigo.
- Ainda abrir o texto: Wu & Lu 2014 (Springer fora do ar), Rönnberg 2017 (ScienceDirect/DiVA bloqueados). ResearchGate pede verificação anti-robô na busca (não marcada) – abrir pelos links diretos dos artigos.
