# Banca 04: cabos, harmônicas e proteção (Fraport AHF 8 × 150 A, 380 V 60 Hz)

Parecer independente. Escopo: `C:\PlataformaFILTROS\fsen\ativo_eletrico.py` (todo) e onde é usado (`ativo.py`, `painel_ativo.py`, `rfq_instalacao.py`). Comparação com o RESUMO de `fraport_F22\AHF-1200A-380V_20261225_1248`.
Recálculo: `C:\Users\guila\AppData\Local\Temp\claude\s\418759187581\scratchpad\banca\scripts\cabos_recalc.py`. Esse script importa `fsen.ativo_eletrico` só para comparar e não altera nada.
Espectro usado: `resultado_ativo.json → necessidade.comp` (5ª 652 A, 7ª 256, 11ª 157, 13ª 98, 17ª 79, 19ª 59, 23ª e 25ª 39; I_q = 0).

## Fontes conferidas

- **NBR 5410:2004, tab. 39, 40 e 42 (incluindo a nota 3a da 42).** Conferidas na reprodução do *Guia de Dimensionamento de Cabos BT* da Prysmian (Rev9, tabelas 10, 11 e 13). Esse guia reproduz as tabelas da NBR 5410:2004 e da IEC 60364-5-52:2009. Também conferido ali o §10 do guia (cabos em paralelo).
- **Sem o texto à mão.** IEC 60364-4-43, IEC 60364-5-54, IEC 60287-1-1, IEC 61439-1 e NBR 5410 §5.1/§5.3/§6.2.5.7/§6.4.3. Os textos e números dessas normas estão marcados "(de memória, confirmar)".

---

## 1. Capacidade de condução: 510 A, 185 mm², XLPE, método F

**CORRETO.**
- A tab. 39 da NBR 5410 dá, na coluna (5) "três condutores carregados, em trifólio, método F", cobre, 185 mm² = **510 A**. A coluna "justapostos no mesmo plano" (6) dá 533 A. Logo, coluna e arranjo (trifólio, 3 carregados) estão certos.
- Toda a tabela `IZ_F_TRIFOLIO` (`ativo_eletrico.py:30`) confere de 25 a 300 mm²: 135, 169, 207, 268, 328, 383, 444, 510, 607, 703.

**ERRADO, severidade baixa.** `ativo_eletrico.py:30`, chave 16 mm²: a plataforma usa 104 A, e a tab. 39 col. (5) dá **101 A**. Não afeta o caso Fraport. Correção: trocar por 101.

## 2. FCT a 47 °C

**CORRETO e conservador.** `ativo_eletrico.py:32` e `_tab` em `:69`.
- A tab. 40 (XLPE) confere: 45 °C → 0,87; 50 °C → 0,82; 55 °C → 0,76.
- A função `_tab` arredonda para o degrau superior (47 → 50 °C → 0,82). Interpolando, ou pela fórmula √((90−47)/(90−30)), daria 0,85 (Iz +3 %).
- Manter: é conservador.

## 3. FCA 0,88

**CORRETO para bandeja perfurada.** `ativo_eletrico.py:34`, `:143`.
- O valor é a tab. 42, ref. 4 ("camada única em bandeja perfurada"), coluna 2 circuitos.
- A nota 3a da tab. 42 manda contar os circuitos "sem considerar condutores em paralelo; ... 6 cabos unipolares, entrar com 2 circuitos". Portanto 2 × 185 por fase = 2 trifólios = 2 circuitos. A conta `npar × n_circ = 2 × 1` está certa.
- **Não** é FCA entre os dois alimentadores. Eles estão em leitos separados (`bandeja_compartilhada = false`).

**ERRADO, severidade baixa.** O texto (RESUMO e RFQ `rfq_instalacao.py:353`) diz "leito". Leito (escada) é a ref. 5: **0,87**, o que dá Iz 655 A em vez de 663 A.
- Correção: escolher o FCA pela tab. 42 conforme o suporte (bandeja perfurada 0,88; leito 0,87).

**DISCUTÍVEL, severidade baixa.** `rfq_instalacao.py:341` diz "≥ 1 diâmetro entre trifólios (condição do FCA adotado)".
- Os fatores da tab. 42 valem para cabos encostados. Pela nota 2, só acima de 2 De entre cabos dispensa-se a redução.
- Logo, o espaçamento de 1 D não é condição do 0,88: é folga. Corrigir o texto.
- A IEC B.52.22 (trifólios espaçados 2 De em bandeja) daria cerca de 0,98 (de memória, confirmar).

**Condição dura (CORRETO, mas tem de constar como obrigatória).** Se os 2 alimentadores fossem para o mesmo leito, seriam 4 circuitos. Com FCA 0,77 e kh recalculado (item 5): Iz = 2 × 510 × 0,82 × 0,77 ÷ 1,205 = **534 A < 600 A → REPROVA**. Os leitos separados (≥ 300 mm ou septo), já escritos no RFQ, são indispensáveis.

## 4. Condutores em paralelo

**CORRETO, com uma recomendação.** NBR 5410 §6.2.5.7, de memória: mesma seção, material e comprimento, sem derivações, disposição que divida a corrente igualmente.
- O guia Prysmian (§10) confirma: "trifólio com as três fases em cada um é sempre aceitável".
- O RFQ fala em trifólios, mas não diz explicitamente "cada trifólio = L1 L2 L3".
- Com harmônicas, a parcela indutiva cresce com h. Um arranjo errado (por exemplo, as duas L1 juntas) desequilibra mais a divisão de corrente do que a 60 Hz.
- Recomendação: no RFQ, escrever "2 trifólios por alimentador, cada um com L1-L2-L3, comprimentos iguais (±1 %), mesma ordem de fases nas duas pontas".

## 5. Fator de harmônicas kh = 1,11

**DISCUTÍVEL / SUBESTIMADO, severidade média.** `ativo_eletrico.py:85-102`.

O que está certo:
- **A base de corrente.** O IB de 4 × 150 A é RMS e inclui as harmônicas (corrente nominal RMS do módulo). Então a forma √Σ(Ih/I)²·(1+ys,h)/(1+ys,1) é coerente: é o aquecimento equivalente para o mesmo RMS total. O AHF injeta essencialmente harmônicas (I_q = 0 neste caso). Usar o espectro normalizado da carga é razoável.
- **O ys.** Fórmulas da IEC 60287-1-1 §2.1.2, ks = 1, nas três faixas de xs. Reproduzido: ys185 = 0,008 (60 Hz), 0,18 (5ª), 0,31 (7ª), 0,58 (11ª), 0,71 (13ª), 1,26 (25ª). Bate com kh 1,110.

O que falta:
- **O efeito de proximidade yp** (IEC 60287-1-1 §2.1.4, trifólio): yp = F·(dc/s)²·[0,312(dc/s)² + 1,18/(F+0,27)]. Num trifólio de 185 mm², a proximidade é da mesma ordem que o pelicular.
- Recalculado com dc = 15,9 mm e Ø externo 22–26 mm (PREMISSA, cabo típico 0,6/1 kV): yp(60 Hz) = 0,014–0,019 e yp(5ª) = 0,18–0,26.
- Resultado: **kh = 1,19–1,22**. Com R20 da IEC 60228 (0,0991 Ω/km): 1,19.
- Ressalva: acima de xp = 2,8 (h ≥ 7) a fórmula é extrapolação (limite de validade da IEC 60287, de memória). A literatura mostra o mesmo efeito: Hiranandani, IEEE Ind. Appl. Mag. 1998; Meliopoulos & Martin, IEEE Trans. PWRD 1992 (de memória, confirmar).

Iz recalculado:

| Hipótese | Iz (A) | Margem sobre IB 600 A |
|---|---|---|
| Plataforma (só ys), bandeja, FCT 0,82 | 663 | +10 % |
| ys + yp, bandeja, FCT 0,82 | **611** | **+1,8 %** |
| ys + yp, leito 0,87, FCT 0,82 | **604** | **+0,7 %** |
| ys + yp, bandeja, FCT 0,85 (47 °C pela fórmula) | 631 | +5 % |

Conclusão:
- O cabo **ainda passa**, mas a margem real é de 1–5 %, não de 10 %.
- Atenuantes: a carga prevista é 733 A ÷ 2 = 366 A por alimentador (grau de carga de 61 %). Os 600 A são o teto pelo limite dos módulos.
- Correção: incluir yp em `fator_harmonicas`, com De e o espaçamento s do arranjo. Isso vale para toda a plataforma (comparador CASAN incluído).

## 6. "+ uma bitola pela alta frequência" (ramal de 70 mm²)

**CORRETO como exigência do fabricante; sem fonte normativa.** `painel_ativo.py:690-697`.
- O cálculo mostra kh70 = 1,02 até a 25ª. Pelas harmônicas, a bitola extra não se justifica.
- O ripple de 40 kHz: ys ≈ 10 em 185 mm², mas com 2 % de ripple residual após o LCL ((0,02)² × 11 ≈ 0,4 %) é desprezível (PREMISSA de amplitude).
- Manter como "recomendação do fabricante", sem atribuir à norma.

## 7. Queda de tensão 0,28 %

**DISCUTÍVEL, severidade baixa.** `ativo_eletrico.py:151-155`.
- O cálculo usa cos φ 0,2 e impedância de 60 Hz com IB = 600 A. Para um AHF a corrente fundamental é ≈ 0, então "0,28 %" não representa nada físico.
- O que importa é a queda harmônica (folga de tensão do barramento CC do módulo).
- Recalculado com R(1+ys+yp) e X·h: 5ª = 1,05 % de U0, 7ª = 0,56 %, RSS 1,5 %, soma aritmética 3,9 %. Irrelevante para 20 m, mas o número declarado é enganoso.

**SEM FONTE, severidade baixa.** `X_CABO_OHM_KM = 0,08` em `:22`.
- Pela geometria (trifólio encostado, Ø 24 mm, GMR 5,8 mm), dá ≈ 0,107 Ω/km a 60 Hz. O 0,08 é típico de 50 Hz.
- Correção: X = 2πf·2·10⁻⁷·ln(GMD/GMR), ou o valor do catálogo × 60/50.
- `RHO20` (`:20`) dá R20 6 % abaixo do máximo da IEC 60228 classe 2 (0,0991 Ω/km). Correção: usar a tabela da IEC 60228.

## 8. Curto adiabático nos condutores em paralelo

**ERRADO no método, severidade média (vale para toda a plataforma).** `ativo_eletrico.py:157` e texto em `:290`.
- O código faz `s_cc = Ik·√t/k/npar` (43,2 mm²).
- A IEC 60364-4-43 §434.4 (de memória, confirmar) exige verificar a falta na posição mais desfavorável de **um** dos condutores em paralelo. Essa falta é alimentada pelas duas pontas.
- Numa falta junto ao QGBT, o condutor com falta leva praticamente todo o Ik: S ≥ 55,2 kA·√0,05/143 = **86,3 mm²**.
- 185 mm² passa com folga. Mas a divisão por npar é insegura em outros casos.
- Correção: usar Ik integral, sem ÷ npar.

## 9. PE de 95 mm²

**CORRETO.** `ativo_eletrico.py:160-166`.
- Pelo cálculo (IEC 60364-5-54 §543.1.2 / NBR 5410 §6.4.3.1, de memória): 55,2 kA·√0,05/176 = 70,1 → 95 mm². O k 176 vale para PE isolado XLPE separado (de memória). O cálculo é alternativa válida à tab. 58, que daria S/2 = 185 mm².
- Verificado também o caso de falta mínima F-PE no fim do cabo:
  - Premissas: Z0 = Z1 do trafo Dyn, X do laço 0,2–0,3 mΩ/m, c = 0,95.
  - Ik1 ≈ **17–20 kA**.
  - O PE de 95 suporta essa corrente por **0,68–0,92 s**. Mesmo com curto retardado de 0,4 s, passa.
- Ressalva: abaixo de 0,1 s a norma pede o I²t de passagem do disjuntor, não Ik²·t (isso já está como PREMISSA/ATENÇÃO).

## 10. Dispensa da proteção de sobrecarga (§433.3.1 b)

**Enquadramento CORRETO, com ressalvas.** `ativo_eletrico.py:296-300`, `:319-323`; `rfq_instalacao.py:346-352`.
- Condições da IEC 60364-4-43 §433.3.1 b), de memória:
  1. condutor que não possa ser percorrido por sobrecarga;
  2. protegido contra curto conforme §434;
  3. sem derivações nem tomadas.
- As três se aplicam ao trecho QGBT → painel, com a premissa do limite de corrente dos módulos (B4). A NBR 5410 tem a mesma dispensa em §5.3.4 (subitem e numeração de memória, confirmar).

Ressalvas:
- **(a)** A condição "protegido contra curto conforme §434" inclui a falta **mínima** no fim do cabo. A plataforma só verifica o Ik3 máximo. Ver item 11.
- **(b)** Com kh correto, Iz cai para 604–631 A ≥ IB 600 A. Passa, mas por pouco. A dispensa só se sustenta se o limite de corrente do módulo for ≤ 150 A RMS **sem** sobrecarga temporária. Pedir isso na B4 (por exemplo, 110 % por 60 s anularia a margem).
- **(c) SEM FONTE normativa, severidade baixa.** A regra "Ir ≥ 1,25 × IB" (`:267`, `:320`) é prática ou recomendação de fabricante, não exigência da NBR 5410/IEC (que pedem IB ≤ In ≤ Iz). É ela que força Ir 800 > Iz. Com disparador eletrônico de RMS verdadeiro, Ir pode ficar entre IB e Iz.
- **(d) Inconsistência de texto, severidade baixa.** `rfq_instalacao.py:348` diz "disjuntor do QGBT (Ir = In)", mas o ajuste é Ir 800 A num disjuntor de 1000 A.

## 11. Contatos indiretos (TN): seccionamento automático

**SEM VERIFICAÇÃO na plataforma, severidade média.** Nenhuma função calcula Zs/Ia nem o tempo da NBR 5410 §5.1.2.2.4. A tab. 25 dá 0,4 s para U0 = 220 V na situação 1 (de memória, confirmar).
- Recalculado: Ik1 mínimo no fim do cabo ≈ 17–20 kA (PREMISSA Z0 = Z1, X do laço 0,2–0,3 mΩ/m).
- O RFQ manda "Ii abaixo da menor corrente de falta no fim do cabo" sem dar o número.
- Correção: calcular Ik1min (fase + PE pelo laço) e escrever no RFQ **Ii ≤ Ik1min ÷ 1,2 ≈ 14 kA**, também acima da energização do filtro. Isso garante seccionamento < 0,1 s, coerente com os 50 ms do adiabático e com a §434 da ressalva 10(a).
- Se o Micrologic do NT10 não chegar abaixo de 14 kA no instantâneo, usar o curto retardado ou a função G (LSIG), com tempo ≤ 0,4 s (PE suporta até 0,68 s).

## 12. Seletividade QGBT × disjuntor geral do painel

**DISCUTÍVEL, severidade baixa.**
- Os dois têm Ir 800 A no mesmo circuito radial (o MCCB de 800 A só alimenta o próprio alimentador). Não há seletividade de sobrecarga possível, e ela também não é necessária: qualquer um que abra desliga o mesmo meio-filtro.
- A seletividade que importa é entre o NT10 de saída (Ii ligado, S desligado) e a **entrada do QGBT** (trafo 2000 kVA). A plataforma não verifica. Com a saída no instantâneo e a entrada com retardo, tende a ser seletiva.
- Correção: pedir o ajuste da entrada no levantamento de campo.
- A exigência de "S desligado" é coerente com os 50 ms adotados e não conflita.

## 13. Disjuntor geral a 52 °C (800 × 0,88 = 707 A)

**SEM FONTE (PREMISSA declarada), severidade baixa.** `ativo_eletrico.py:37`, `:305-310`.
- 1 %/K acima de 40 °C é conservador para disparador termomagnético. Com disparador eletrônico, a redução real costuma ser menor. Confirmar na curva do catálogo.
- A citação "IEC 60947-2 §4.3.2.1 (temperatura de referência 40 °C)" é imprecisa. O §4.3.2.1 trata de Ith. Os 40 °C são o limite das condições normais de serviço (IEC 60947-1 §6.1.1). A temperatura de calibração é declarada pelo fabricante (de memória, confirmar).
- **Inconsistência (DISCUTÍVEL):** o geral é verificado a 52 °C, mas os ramais no mesmo gabinete a 55 °C. Usar 55 °C nos dois (dá 0,85 × 800 = 680 A ≥ 600 A, continua passando).

## 14. Ramal interno 70 mm² (Iz 254 A)

**ERRADO por inconsistência interna, severidade média.** `ativo_eletrico.py:330-341`.
- `iz90` pega a tab. H.1 da IEC 61439-1 (condutor a **70 °C**, ar interno 55 °C, 171 A espaçado). Converte para 30 °C (÷ 0,61), sobe para 90 °C (× 1,22) e aplica o FCT XLPE a 55 °C (× 0,76): 254 A.
- Mas o próprio `fiacao_iec61439.py:12-13` adota 70 °C porque "os bornes dos dispositivos são ensaiados com condutor a 70 °C". O Anexo H também é de 70 °C.
- Com 70 °C no borne (do módulo e do barramento): Iz = 171 ÷ 1,02 = **167 A < 1,25 × 150 = 187,5 A**. O 70 mm² **não atende** o critério de 125 % que a própria plataforma usa (IEC 61439-1 §10.10.4.x f, de memória). Atende 150 A em regime.
- O 95 mm² dá 208 ÷ 1,04 = 200 A ≥ 187,5 A.
- A conversão de 70 °C para 90 °C também omite R90/R70: o valor exato seria 247 A, não 254 A (+3 % otimista).
- Correção:
  - ou ramal de **95 mm²** (verificar se o borne do módulo aceita);
  - ou documentar, com o fabricante do módulo, que o borne admite condutor a 90 °C, e manter 70 mm².

**DISCUTÍVEL, severidade baixa.** Curto no ramal:
- `:343` usa 20 ms (S ≥ 44 mm²); `:448` usa 50 ms (S ≥ 69 mm²). São dois valores no mesmo memorial. 70 mm² contra 69 mm² dá margem de 1,5 %.
- Correção: um só tempo (50 ms, ou o I²t real do MCCB limitador).

## 15. `espectro_filtro` e `curto_geral_unico`

**CORRETO no que toca a cabos.**
- `espectro_filtro` (`:105-127`) pega `comp` (ordens > 1) e soma I_q + I_d. No SVG zera as harmônicas, o que está certo.
- `curto_geral_unico` está correto no ramal (k 143, I²t admissível). O barramento e o arco ficam fora deste parecer.

---

## Resumo (achados ERRADO / SEM FONTE de severidade alta ou média)

Nenhum achado de severidade alta. O alimentador de 2 × 185 mm² **continua aprovado**, com margem menor que a declarada.

1. **kh subestimado: falta o efeito de proximidade (média).** `ativo_eletrico.py:85-102` (`fator_harmonicas`).
   - Com o yp da IEC 60287-1-1 em trifólio, kh = 1,19–1,22, não 1,11.
   - Iz = 604–631 A, não 663 A: margem de 1–5 % sobre os 600 A.
   - Correção: incluir yp (De e espaçamento) em toda a plataforma. Exigir na B4 que o limite do módulo seja ≤ 150 A RMS sem sobrecarga temporária.
2. **Adiabático dividido por npar (média, toda a plataforma).** `ativo_eletrico.py:157` e `:290`.
   - A IEC 60364-4-43 §434.4 pede a falta em um condutor só, alimentada pelas duas pontas: S ≥ 86 mm², não 43 mm². 185 mm² passa.
   - Correção: tirar o `/npar`.
3. **Contatos indiretos TN não verificados (média, SEM FONTE no memorial).** Falta item em `calcular()` (`:247-327`).
   - Ik1min no fim do cabo ≈ 17–20 kA.
   - Correção: calcular Zs/Ik1min (NBR 5410 §5.1.2.2.4) e escrever no RFQ (`rfq_instalacao.py`, linha "Ajuste exigido do curto") Ii ≤ ≈ 14 kA. Isso fecha também a condição da §434 exigida pela dispensa de sobrecarga.
4. **Ramal interno de 70 mm² a 90 °C, inconsistente com o Anexo H a 70 °C (média).** `ativo_eletrico.py:330-332`.
   - A 70 °C no borne: 167 A < 187,5 A.
   - Correção: ramal de 95 mm², ou confirmação escrita do fabricante de que o borne admite 90 °C. Unificar o tempo de curto do ramal (`:343` 20 ms contra `:448` 50 ms).
5. **Menores (baixa):**
   - FCA de leito 0,87 contra 0,88 (`:34`, RFQ `:353`).
   - Iz de 16 mm² 104 → 101 (`:30`).
   - X de 0,08 Ω/km é de 50 Hz; a 60 Hz ≈ 0,107 (`:22`).
   - Queda "0,28 %" sem sentido para AHF; a queda harmônica é ≈ 1,5 % RSS (`:151-155`).
   - "Ir ≥ 1,25 IB" sem fonte normativa (`:267`).
   - Texto "Ir = In" no RFQ (`rfq_instalacao.py:348`).
   - Citação da IEC 60947-2 sobre 40 °C (`:309`).

**Corretos:** 510 A (tab. 39 col. 5), FCT 0,82 (conservador), FCA 0,88 = tab. 42 ref. 4 com 2 circuitos (nota 3a), PE de 95 mm² pelo cálculo, enquadramento da §433.3.1 b) para o trecho QGBT → painel. Os leitos separados são condição obrigatória: com os 2 alimentadores num mesmo leito, Iz = 534 A e reprova.
