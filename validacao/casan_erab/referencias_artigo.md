# Artigo CASAN (AHF SiC × passivo sintonizado) – revisão bibliográfica, rodada 1 (27/12/2026)

Status: **V** = página aberta e dados conferidos · **B** = achada na busca (título/link), falta abrir o texto antes de citar ·
**P** = fonte primária do caso (documento do fabricante, norma ou dado de campo).
Regra: só entra no artigo o que for V ou P; B fica até ser conferida.

## 1. AHF × ressonância da rede (argumento central: a injeção até a 50ª amplifica 2–2,5 kHz)
| St | Referência | O que sustenta no artigo |
|---|---|---|
| V | R. Hou, P. Wang, J. Wu, D. Xu, "Research on Oscillation Suppression Methods in Shunt Active Power Filter System", *Energies* 15(9):3125, 2022. doi:10.3390/en15093125 | Separa a oscilação do APF em amplificação pela ressonância do LCL e auto-oscilação com carga capacitiva; compensação seletiva é a prática de engenharia para conter; amortecimento virtual exige amostragem ~6× a ressonância. Base para: "compensar até a 50ª sobre a ressonância de 2–3 kHz amplifica; hmax 13 reduz" (nosso ATP). |
| V | R. Guzman Iturra, P. Thiemann, "Asymmetrical Three-Level Inverter SiC-Based Topology for High Performance Shunt Active Power Filter", *Energies* 13(1):141, 2020. doi:10.3390/en13010141 | APF com detecção de tensão funciona como resistor harmônico virtual e amortece a ressonância L-rede × C; SiC 3 níveis – contexto do módulo SiC CoePower (ganho de eficiência da topologia assimétrica só acima de ~60 kHz). |
| B | Xie et al., "Analysis of resonance and harmonic amplification for grid-connected inverters", *IET Gener. Transm. Distrib.*, 2019. doi:10.1049/iet-gtd.2018.6499 | Ressonância com APF + banco de capacitores na mesma rede eleva a distorção perto da ressonância. (Wiley bloqueou – conferir.) |
| B | "Harmonic Compensation and Resonance Damping for Shunt Active Power Filter with Selective Closed-Loop Regulation of Terminal Voltage" (ResearchGate 311881187) | Compensação seletiva + condutância virtual para amortecer ressonância paralela. Abrir pelo Chrome (ResearchGate). |
| B | Overview "Damping techniques for grid-connected VSC based on LCL filter", *Renew. Sustain. Energy Rev.* (ScienceDirect S1364032117311206) | Lacuna: a maioria dos trabalhos supõe rede sem harmônicas – o nosso caso é rede distorcida e ressonante (contribuição do artigo). |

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
| B | Springer *J. Mod. Power Syst. Clean Energy*, doi:10.1007/s40565-014-0066-y | Pico de impedância do filtro LC de entrada viola Middlebrook com carga de potência constante (servidor fora – conferir). |
| B | arXiv 1803.01918 "Stability of DC Networks with Generic Load Models" | Origem e limite do critério de Middlebrook (ganho de laço menor < 1). |
| B | IEEE paper "Preventing Centrifuge Failures Due to Voltage Distortion on a Drilling Rig" (IEEE doc 07169596) | Notches/ringing de retificadores excitando ressonância – caso de campo análogo. |

## 4. Filtro passivo sintonizado
| St | Referência | O que sustenta |
|---|---|---|
| V | IEEE Std 1531-2020, *Guide for the Application and Specification of Harmonic Filters* (aprovada 24/09/2020) | Norma do passivo shunt (dimensionamento, componentes, proteção). Ressonância paralela abaixo da sintonia (h 4,8 → paralela abaixo de 288 Hz) – conferir a cláusula no texto da norma. |
| B | EC&M "The Devil in the Details" | Ressonância paralela ~1 ordem abaixo da sintonia (secundária – só apoio). |

## 5. 2–150 kHz (supraharmônicas) e chaveamento do AHF
| St | Referência | O que sustenta |
|---|---|---|
| V | CIGRE WG C4.31, TB 799 "Assessment of conducted disturbances above 2 kHz in MV and LV power systems", ELECTRA 310, jun/2020 | Sem norma de medição acordada em 2–150 kHz; impedância varia muito com a frequência e no tempo – limita a comparação da faixa 2–9 kHz do ATP. |
| B | IEC 61000-2-2:2002/AMD1:2017 | Níveis de compatibilidade 2–30 kHz (não intencional). |
| B | IEC TS 62578 | Emissão recomendada 2–150 kHz de conversores ativos (AFE/AHF). |
| B | Rönnberg et al., "On waveform distortion in the frequency range of 2 kHz–150 kHz – Review and research challenges", *EPSR* 150, 2017 (bibcode 2017EPSR..150....1R) | Revisão de supraharmônicas. |

## 6. Equivalente de Thévenin harmônico pela medição
| St | Referência | O que sustenta |
|---|---|---|
| B | Univ. Johannesburg, "A practical method to identify contributions of harmonics in power systems" (pure.uj.ac.za) | Dois instantes de carga (A/B) + superposição, sem injeção – mesmo princípio do nosso Z = −ΔV/ΔI (2 → 3 inversores). |
| B | IEEE Access 2020 (doaj 7da9cc7c…); MDPI Energies 13(16):4259 | Variações e limitações (fundo variável do lado da concessionária). |

## 7. Trabalhos do autor (ResearchGate, perfil Guilherme Schallenberger – 8 trabalhos 2011–2024, com J. Wolff e D. Tormam)
AFE × retificador a diodo (2023); filtro sintonizado em têmpera de vidro (2015); banco dessintonizado (2013); forno de indução (2011, 2024).
Títulos e eventos exatos a copiar do perfil (abrir no Chrome) antes de citar.

## Lacunas desta rodada
- Não achei estudo de campo público passivo × ativo em estação de bombeamento de água (só comparação de fabricante em data center – Mirus, viés comercial). → reforça a originalidade do artigo.
- Abrir B prioritárias: Xie 2019 (IET), Springer Middlebrook, IEEE 1531 cláusula de ressonância paralela, Rönnberg 2017, UJ Thévenin.
