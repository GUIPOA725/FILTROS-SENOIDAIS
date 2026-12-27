# CASAN ERAB Chapecó – ATP validado contra a medição (v1.60.0, 27/12/2026)

Caso salvo para reaproveitar: `dados/casos_campo/casan_erab_chapeco.yaml` + `fsen/casos_campo.py`
(`rede("casan_erab_chapeco", alternativa=...)`). Scripts e dados medidos: `validacao/casan_erab/`.

## Integração das plataformas
- **QEE** (`C:\PlataformaQEE`, `qee/formas_onda`, `dranetz_ddb`): leitura direta dos .ddbx – alvos (`alvo_medido.json`) e
  equivalente de Thévenin por harmônica (`thevenin.json`, etapas 2 → 3 inversores, Z = −ΔV/ΔI).
- **PROTEÇÃO** (`protecao/ptw_input.ler`, só leitura): rede do PTW CASAN001 – Celesc 2000 A X/R 8, 2 × 1000 kVA
  1,03 + j5,89 %, tap −4,85 %, cabos 5/6 × 150 mm² (5 m + 50 m) e 5 × 185 mm² (10 m).
- **FILTROS / ATP** (`fsen/atp_ativo.py`): rede completa com nó de MT, assimetria por fase, cabos em série, passivo e AHF.

## Conferência da rede
- Impedância calculada pelo PTW 21,9 µH × medida 23,1–26,8 µH (fase C/B/A) → fase_tr 1,04/1,127/1,25.
- Distância dos cabos: GPS das fotos de campo – subestação a 39 m em linha reta do painel do DJ geral (caminho 50–80 m) →
  confirma os 65 m do PTW (os 250 m citados no Eng-Tips em 2024 não se confirmam).
- Sem banco de correção de FP na instalação → a capacitância da ressonância 2–3 kHz fica na rede de MT (PREMISSA C_mt 200 nF).

## Validação (DJ geral, 3 inversores, 1184 kW) – simulado / medido
| Fase | THDv % | V5 % | I5 A | THDi % |
|---|---|---|---|---|
| A | 12,47 / 12,50 | 8,86 / 8,82 | 465 / 455 | 26,5 / 27,6 |
| B | 11,59 / 11,55 | 8,16 / 8,14 | 475 / 454 | 27,4 / 26,6 |
| C | 10,96 / 11,36 | 7,48 / 8,08 | 473 / 451 | 26,4 / 25,3 |

Inversor 500 cv medido: I1 ~590 A, THDi 32–34 % (guia WEG CFW-11 com indutor CC: 30–40 %) – coerente com ldc 3 %.

## Barramento CC do CFW-11 identificado pela medição (link_cc_varredura.py)
Etapa de 2 inversores (a medição do INV500 tem THDv 9,9 % = DJ_2inv), medido I5 30,4 % · I7 8,3 % · THDi 32,5 %:
| ldc % | L CC µH/inv | Cdc mF/inv | f res. CC Hz | I5 % | I7 % | THDi % | erro p.p. |
|---|---|---|---|---|---|---|---|
| 1,5 | 30 | 15,8 | 230 | 30,6 | 6,2 | 32,1 | 0,82 |
| 3 | 61 | 5,9 | 266 | 29,7 | 5,9 | 31,1 | 0,94 |
| 3 | 61 | 15,8 | 163 | 28,2 | 6,2 | 29,9 | 1,10 |
| 5 | 101 | 15,8 | 126 | 26,0 | 7,0 | 28,1 | 1,62 |
| 8 | 162 | 15,8 | 100 | 24,0 | 8,1 | 26,6 | 2,26 |
Conclusão: o indutor CC equivalente fica entre 1,5 e 3 % (≥ 5 % descartado); o Cdc não é identificável pela corrente a plena
carga. A I7 simulada fica ~2 p.p. abaixo em todos os casos (sensível ao ângulo do V7 de fundo e ao desequilíbrio).
Referências similares públicas: Cdc – ABB ACS880-04F (400 V) 649 A = 14 mF, 725 A = 21 mF (“DC connection data”) → os 15,8 mF
do modelo estão na faixa; indutor CC – WEG (interno até o tamanho G; tamanho H com reator de 3 %), Yaskawa A1000 grande com reator CC
interno equivalente a 3 %. O manual de manutenção CFW-11 R05 (seção 4.4.3) não está aberto ao público.
Diagrama: `validacao/casan_erab/figuras/diagrama_link_cc.png`.

## Alternativas
- Passivo ET-133 (3 × 75 kvar, h 4,8): THDv 7,4 / 6,9 / 6,7 %; 172 A eficaz por estágio (131 A de 5ª – parte vem da Celesc);
  não amortece 2–3 kHz.
- AHF SiC CoePower 6 × 150 A, 40 kHz, 3 níveis (PREMISSA): V5 1,7 %, THDi da rede 7 %, 612 A; THDv 8,6 % porque, compensando até
  a 50ª, amplifica 2–2,5 kHz (4,5 → 9,5 V). hmax 13: faixa 5,5–6,6 V. LCL mais amortecido e eficiência de compensação 99 % não
  mudam → efeito da injeção de ordens altas sobre a ressonância (coerente com a recomendação da literatura de excluir ordens
  próximas da ressonância / amortecimento ativo – amarrar às referências na revisão bibliográfica). Limitação: referência
  iterativa do AHF no modelo (não malha fechada contínua).
- Sem a capacitância de MT: AHF 6,7 % × passivo 7,1 %.
- AHF ligado SEM injeção (comp_harm False – só LCL e chaveamento 40 kHz): THDv 12,52 / 11,83 / 11,26 % (= sem filtro), faixa
  2–2,5 kHz 4,5 → 5,2 V, faixa 2–9 kHz 3,4 → 2,8 V, 33 A no filtro. → A amplificação de 2–2,5 kHz (9,5 V) é do CONTROLE
  (injeção até a 50ª sobre a ressonância), não do hardware LCL – argumento central do artigo (`ahf_sem_injecao.py`).

## Pendências
- CFW-11 identificado: CFW110720T4SZ, tamanho G, indutor CC interno, 2 kHz (brochura WEG 50019076 pág. 12, 19, 33). Falta o valor do indutor CC e do capacitor CC (WEG não publica).
- LCL, atraso e amortecimento ativo reais do AHF SiC – CoePower.
- C_mt da rede Celesc (dado da concessionária ou sensibilidade).
- (resolvido v1.60.1) deck do AHF sem injeção.
