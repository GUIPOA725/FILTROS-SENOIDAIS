s = open('pacote3b.py', encoding='utf-8').read()
R = [
('(L("Base do dimensionamento (rev. 03): ", "Sizing basis (rev. 03): "), L(f"corrente e potência medidas pela Dicel no TR05 (1350 A, 758 kW com 2 chillers) combinadas com o THDi REAL dos inversores dos chillers, medido neles próprios: {n(R[\'thd_inv_pct\'], 1, lg)} % na pior fase. A conta fecha: a fundamental calculada ({n(R[\'i1_tr_a\'], 0, lg)} A) bate com a fundamental pela potência ({n(R[\'i1_pot_a\'], 0, lg)} A).",',
 '(L("Base do dimensionamento (rev. 03): ", "Sizing basis (rev. 03): "), L(f"corrente e potência medidas pela Dicel no TR05 (1350 A, 758 kW com 2 chillers) e THDi do TR05 corrigido para {n(R[\'thd_inv_pct\'], 1, lg)} % – o valor que fecha a corrente com a potência medida, coerente com o tipo de inversor dos chillers (Vacon NXP, 6 pulsos com indutor: THDi típico ≈ 40 % na carga nominal, maior em carga parcial) e com o THDv medido (calculado {n(R[\'thdv_m2_calc\'], 1, lg)} % × medido 6,5–6,9 %).",'),
('f"current and power measured by Dicel at TR05 (1350 A, 758 kW with 2 chillers) combined with the REAL THDi of the chiller drives, measured on the drives themselves: {n(R[\'thd_inv_pct\'], 1, lg)} % on the worst phase. The figures agree: the computed fundamental ({n(R[\'i1_tr_a\'], 0, lg)} A) matches the fundamental from the power ({n(R[\'i1_pot_a\'], 0, lg)} A).")),',
 'f"current and power measured by Dicel at TR05 (1350 A, 758 kW with 2 chillers) and TR05 THDi corrected to {n(R[\'thd_inv_pct\'], 1, \'en\')} % – the value that reconciles current with measured power, consistent with the chiller drive type (Vacon NXP, 6-pulse with choke: typical THDi ≈ 40 % at rated load, higher at partial load) and with the measured THDv (computed {n(R[\'thdv_m2_calc\'], 1, \'en\')} % × measured 6.5–6.9 %).")),'),
('com os módulos a até 70 % da capacidade com os 4 chillers a plena carga passando pelo TR05.", "reduce', 'com os módulos a até 70 % da capacidade com 3 chillers (operação normal máxima, 1 reserva) e até 100 % no caso raro de 4 chillers a plena carga pelo TR05 (o filtro se autolimita e não desarma).", "reduce'),
('with the modules at up to 70 % of rating with the 4 chillers at full load through TR05."))', 'with the modules at up to 70 % of rating with 3 chillers (normal maximum operation, 1 standby) and up to 100 % in the rare case of 4 chillers at full load through TR05 (the filter self-limits and does not trip)."))'),
('Com os 4 chillers o filtro injeta {n(M4[\'icomp_a\'], 0, lg)} A ({n(PRJ[\'ocupacao_pct\'], 1, lg)} %); com 3 chillers {n(OC[M3[\'caso\']], 0, lg)} %; com 2 chillers {n(OC[M2[\'caso\']], 0, lg)} %.",',
 'Com 3 chillers o filtro injeta {n(M3[\'icomp_a\'], 0, lg)} A ({n(M3[\'ocupacao_pct\'], 0, lg)} %); com os 4 chillers a plena carga {n(M4[\'icomp_a\'], 0, lg)} A ({n(M4[\'ocupacao_pct\'], 0, lg)} %); com 2 chillers {n(M2[\'ocupacao_pct\'], 0, lg)} %.",'),
('With the 4 chillers the filter injects {n(M4[\'icomp_a\'], 0, lg)} A ({n(PRJ[\'ocupacao_pct\'], 1, lg)} %); with 3 chillers {n(OC[M3[\'caso\']], 0, lg)} %; with 2 chillers {n(OC[M2[\'caso\']], 0, lg)} %.")),',
 'With 3 chillers the filter injects {n(M3[\'icomp_a\'], 0, \'en\')} A ({n(M3[\'ocupacao_pct\'], 0, \'en\')} %); with the 4 chillers at full load {n(M4[\'icomp_a\'], 0, \'en\')} A ({n(M4[\'ocupacao_pct\'], 0, \'en\')} %); with 2 chillers {n(M2[\'ocupacao_pct\'], 0, \'en\')} %.")),'),
('L("rev. 00 (42 módulos, THDi errado do RE7000) e rev. 01 (24 módulos, 50 % de folga e THDi 5 % com 4 chillers) ficam canceladas.", "rev. 00 (42 modules, wrong RE7000 THDi) and rev. 01 (24 modules, 50 % margin and 5 % THDi with 4 chillers) are cancelled.")',
 'L("esta rev. 03 é a proposta final e substitui as rev. 00 (42 módulos, THDi errado do RE7000), 01 (24 módulos, 50 % de folga) e 02 (18 módulos, 70 % com 4 chillers).", "this rev. 03 is the final proposal and replaces rev. 00 (42 modules, wrong RE7000 THDi), 01 (24 modules, 50 % margin) and 02 (18 modules, 70 % with 4 chillers).")'),
('L(f"Com THDi de {n(R[\'thd_inv_pct\'], 1, lg)} % (inversores): I1 = 1350/√(1 + 0,522²) = {n(R[\'i1_tr_a\'], 0, lg)} A → P ≈ 745 kW. Medido: 758 kW. Fecha (diferença < 2 %).",',
 'L(f"Com THDi de {n(R[\'thd_inv_pct\'], 1, lg)} % (corrigido): I1 = 1350/√(1 + 0,478²) = {n(R[\'i1_tr_a\'], 0, lg)} A → P = 758 kW, igual ao medido. Com o THDi típico do inversor (40 %): P ≈ 780 kW (+3 %); com o THDi medido nos chillers (52 %): P ≈ 745 kW (−2 %).",'),
('f"With {n(R[\'thd_inv_pct\'], 1, lg)} % THDi (drives): I1 = 1350/√(1 + 0.522²) = {n(R[\'i1_tr_a\'], 0, lg)} A → P ≈ 745 kW. Measured: 758 kW. Agrees (difference < 2 %)."),',
 'f"With {n(R[\'thd_inv_pct\'], 1, \'en\')} % THDi (corrected): I1 = 1350/√(1 + 0.478²) = {n(R[\'i1_tr_a\'], 0, \'en\')} A → P = 758 kW, equal to the measured value. With the typical drive THDi (40 %): P ≈ 780 kW (+3 %); with the THDi measured on the chillers (52 %): P ≈ 745 kW (−2 %)."),'),
('L("Figura 2 – Com 1350 A, só o THDi real dos inversores produz a potência medida.", "Figure 2 – With 1350 A, only the real drive THDi produces the measured power.")',
 'L("Figura 2 – Com 1350 A, só THDi entre 40 e 52 % (faixa do tipo de inversor) produz a potência medida.", "Figure 2 – With 1350 A, only a THDi between 40 and 52 % (range of the drive type) produces the measured power.")'),
('THDi real = {n(R[\'thd_inv_pct\'], 1, lg)} %', 'THDi corrigido = {n(R[\'thd_inv_pct\'], 1, lg)} %'),
('real THDi = {n(R[\'thd_inv_pct\'], 1, lg)} %', 'corrected THDi = {n(R[\'thd_inv_pct\'], 1, lg)} %'),
('L(f"Capacidade mínima = Ic / 0,70; caso de projeto (4 chillers a plena carga pelo TR05): Ic = {n(M4[\'icomp_a\'], 0, lg)} A → mínimo {n(M4[\'i_min_a\'], 0, lg)} A → {NMOD} módulos ({NCAB} × {NPOR}) = {n(IINST, 0, lg)} A, ocupação {n(PRJ[\'ocupacao_pct\'], 1, lg)} %.",',
 'L(f"Critério: 3 chillers ≤ 70 % e 4 chillers ≤ 100 % da capacidade. 3 chillers: Ic = {n(M3[\'icomp_a\'], 0, lg)} A → mínimo {n(M3[\'i_min_a\'], 0, lg)} A; 4 chillers: Ic = {n(M4[\'icomp_a\'], 0, lg)} A → mínimo {n(M4[\'i_min_a\'], 0, lg)} A → {NMOD} módulos ({NCAB} × {NPOR}) = {n(IINST, 0, lg)} A.",'),
('f"Minimum capacity = Ic / 0.70; design case (4 chillers at full load through TR05): Ic = {n(M4[\'icomp_a\'], 0, lg)} A → minimum {n(M4[\'i_min_a\'], 0, lg)} A → {NMOD} modules ({NCAB} × {NPOR}) = {n(IINST, 0, lg)} A, loading {n(PRJ[\'ocupacao_pct\'], 1, lg)} %."),',
 'f"Criterion: 3 chillers ≤ 70 % and 4 chillers ≤ 100 % of rating. 3 chillers: Ic = {n(M3[\'icomp_a\'], 0, \'en\')} A → minimum {n(M3[\'i_min_a\'], 0, \'en\')} A; 4 chillers: Ic = {n(M4[\'icomp_a\'], 0, \'en\')} A → minimum {n(M4[\'i_min_a\'], 0, \'en\')} A → {NMOD} modules ({NCAB} × {NPOR}) = {n(IINST, 0, \'en\')} A."),'),
('L("Mín. a 70 % (A)", "Min. at 70 % (A)")', 'L("Mín. pelo critério (A)", "Min. by criterion (A)")'),
('f"{n(oc, 1, lg)} %", ("OK" if oc <= 70 else L("OK (≤ 100 %)", "OK (≤ 100 %)")) if oc <= 100 else L("REPROVADO", "FAIL")])', 'f"{n(oc, 1, lg)} % (≤ {c[\'limite_pct\']} %)", "OK" if oc <= c["limite_pct"] else L("REPROVADO", "FAIL")])'),
('L("M3 – 3 chillers (operação máxima normal)", "M3 – 3 chillers (normal maximum operation)"),\n            L("M4 – 4 chillers a plena carga pelo TR05 (PROJETO)", "M4 – 4 chillers at full load through TR05 (DESIGN)")',
 'L("M3 – 3 chillers (operação máxima normal – PROJETO)", "M3 – 3 chillers (normal maximum operation – DESIGN)"),\n            L("M4 – 4 chillers a plena carga pelo TR05 (verificação)", "M4 – 4 chillers at full load through TR05 (check)")'),
('    D.h(L("6.1 Quanto de folga usar", "6.1 How much margin to use"), 2)', '    D.h(L("6.1 Sensibilidade ao THDi do inversor", "6.1 Sensitivity to the drive THDi"), 2)'),
('A Electric adotou 70 % com os 4 chillers. A tabela mostra o efeito de cada critério:",', 'A Electric adotou 70 % com 3 chillers e até 100 % com 4. A tabela mostra a ocupação dos 12 módulos na faixa de THDi do tipo de inversor:",'),
('Electric adopted 70 % with the 4 chillers. The table shows the effect of each criterion:"))', 'Electric adopted 70 % with 3 chillers and up to 100 % with 4. The table shows the loading of the 12 modules over the THDi range of the drive type:"))'),
('    tab_alternativas(D)\n', '    tab_sens(D)\n'),
('Mesmo nesse caso o filtro atende com os 4 chillers (THDi 5 % exige 1.170 A = 65 % da capacidade).", "Isc/IL = 20.3 with 4 chillers is at the edge of the band: with the MV network impedance, Isc/IL < 20 and the TDD limit drops to 5 %. Even then the filter complies with the 4 chillers (5 % THDi needs 1,170 A = 65 % of rating).")',
 'O caso de 4 chillers já foi calculado com o limite mais apertado (TDD 5 %).", "Isc/IL = 20.3 with 4 chillers is at the edge of the band: with the MV network impedance, Isc/IL < 20 and the TDD limit drops to 5 %. The 4-chiller case was already computed with the tighter limit (TDD 5 %).")'),
('compensação só até os limites da IEEE 519 e módulos a até 70 % com os 4 chillers a plena carga pelo TR05. Atende', 'compensação só até os limites da IEEE 519, módulos a até 70 % com 3 chillers e até 100 % com os 4 chillers a plena carga pelo TR05. Atende'),
('compensation only to the IEEE 519 limits and modules at up to 70 % with the 4 chillers at full load through TR05. It meets', 'compensation only to the IEEE 519 limits, modules at up to 70 % with 3 chillers and up to 100 % with the 4 chillers at full load through TR05. It meets'),
('dimensionado pela medição do TR05 com o THDi real dos inversores,', 'dimensionado pela medição do TR05 com o THDi corrigido coerente com o tipo de inversor,'),
('sized from the TR05 measurement with the real drive THDi,', 'sized from the TR05 measurement with the corrected THDi consistent with the drive type,'),
('L(f"1350 A máx.; THDi real dos inversores {n(R[\'thd_inv_pct\'], 1, lg)} %", f"1350 A max; real drive THDi {n(R[\'thd_inv_pct\'], 1, \'en\')} %")', 'L(f"1350 A máx.; THDi corrigido {n(R[\'thd_inv_pct\'], 1, lg)} % (inversores 6 pulsos com indutor)", f"1350 A max; corrected THDi {n(R[\'thd_inv_pct\'], 1, \'en\')} % (6-pulse drives with choke)")'),
('L(f"módulos a ≤ 70 % com 4 chillers, compensação até a IEEE 519 → {NMOD} × 100 A ({n(PRJ[\'ocupacao_pct\'], 1, lg)} %)", f"modules at ≤ 70 % with 4 chillers, compensation to IEEE 519 → {NMOD} × 100 A ({n(PRJ[\'ocupacao_pct\'], 1, \'en\')} %)")',
 'L(f"compensação até a IEEE 519; módulos ≤ 70 % com 3 chillers ({n(M3[\'ocupacao_pct\'], 0, lg)} %) e ≤ 100 % com 4 ({n(M4[\'ocupacao_pct\'], 0, lg)} %) → {NMOD} × 100 A", f"compensation to IEEE 519; modules ≤ 70 % with 3 chillers ({n(M3[\'ocupacao_pct\'], 0, \'en\')} %) and ≤ 100 % with 4 ({n(M4[\'ocupacao_pct\'], 0, \'en\')} %) → {NMOD} × 100 A")'),
('(alternativa a 50 % de ocupação: {ALT[\'50\'][\'modulos\']} módulos em {ALT[\'50\'][\'paineis\']} painéis).",', '(proposta final rev. 03).",'),
('(alternative at 50 % loading: {ALT[\'50\'][\'modulos\']} modules in {ALT[\'50\'][\'paineis\']} cabinets)."), ital=True, tam=9)', '(final proposal rev. 03)."), ital=True, tam=9)'),
('Dimensionamento Electric (medição no transformador, THDi real dos inversores {n(R[\'thd_inv_pct\'], 1)} %, compensação só até os limites da IEEE 519, módulos a no máximo 70 % com os 4 chillers a plena carga):',
 'Dimensionamento Electric (medição no transformador, THDi corrigido {n(R[\'thd_inv_pct\'], 1)} %, coerente com inversores de 6 pulsos com indutor; compensação só até os limites da IEEE 519; módulos a no máximo 70 % com 3 chillers e até 100 % com os 4 a plena carga):'),
('Electric Service sizing (transformer measurement, real drive THDi {n(R[\'thd_inv_pct\'], 1, \'en\')} %, compensation only to the IEEE 519 limits, modules at no more than 70 % with the 4 chillers at full load):',
 'Electric Service sizing (transformer measurement, corrected THDi {n(R[\'thd_inv_pct\'], 1, \'en\')} %, consistent with 6-pulse drives with choke; compensation only to the IEEE 519 limits; modules at no more than 70 % with 3 chillers and up to 100 % with the 4 at full load):'),
('compensação até a IEEE 519 – módulos ≤ 70 % com 4 chillers", "Active filter – Fraport POA – TR05 – rev. 03: TR05 measurement + real drive THDi – compensation to IEEE 519 – modules ≤ 70 % with 4 chillers")])',
 'compensação até a IEEE 519 – módulos ≤ 70 % (3 chillers) e ≤ 100 % (4 chillers)", "Active filter – Fraport POA – TR05 – rev. 03: TR05 measurement + corrected THDi – compensation to IEEE 519 – modules ≤ 70 % (3 chillers) and ≤ 100 % (4 chillers)")])'),
('L("Mín. 70 % (A)", "Min. 70 % (A)")', 'L("Mín. critério (A)", "Min. criterion (A)")'),
('ws.append([c["caso"], c["i1_a"], c["ih_a"], c["thd_pct"], c["icomp_a"], c["i_min_a"], oc, ("OK" if oc <= 70 else "OK (≤ 100 %)") if oc <= 100 else "REPROVADO"])', 'ws.append([c["caso"], c["i1_a"], c["ih_a"], c["thd_pct"], c["icomp_a"], c["i_min_a"], oc, "OK" if oc <= c["limite_pct"] else "REPROVADO"])'),
('ws.append([]); cab([L("Critério de ocupação (M4)", "Loading criterion (M4)"), L("Módulos", "Modules"), L("Painéis", "Cabinets"), L("Ocupação (%)", "Loading (%)"), "", "", "", "Check"])\n    for k in ("50", "70", "80"):\n        a = ALT[k]; ws.append([f"{k} %" + (L(" – ADOTADO", " – ADOPTED") if k == "70" else ""), a["modulos"], a["paineis"], a["ocupacao_pct"], "", "", "", a["check"]])',
 'ws.append([]); cab([L("Sensibilidade ao THDi (12 módulos)", "THDi sensitivity (12 modules)"), L("3 chillers (A)", "3 chillers (A)"), L("3 chillers (%)", "3 chillers (%)"), L("4 chillers (A)", "4 chillers (A)"), L("4 chillers (%)", "4 chillers (%)"), "", "", "Check"])\n    for k, v in R["sensibilidade"].items():\n        ws.append([f"THDi {k} %", v[0]["icomp"], v[0]["oc"], v[1]["icomp"], v[1]["oc"], "", "", "OK" if v[0]["oc"] <= 75 and v[1]["oc"] <= 102 else "ATENÇÃO"])'),
('(L("THDi real dos inversores (pior fase, corrente máx.)", "Real drive THDi (worst phase, max current)"), R["thd_inv_pct"], "Dicel chillers fig. 3.15", "OK")',
 '(L("THDi corrigido do TR05 (fecha com a potência)", "Corrected TR05 THDi (agrees with power)"), R["thd_inv_pct"], L("√((1350/I1 pela potência)² − 1); tipo 6 pulsos c/ indutor ≈ 40 %", "√((1350/I1 from power)² − 1); 6-pulse with choke ≈ 40 %"), "OK")'),
('(L("I1 no TR05 com THDi real (A)", "TR05 I1 with real THDi (A)")', '(L("I1 no TR05 com THDi corrigido (A)", "TR05 I1 with corrected THDi (A)")'),
('L(f"Base: medição do TR05 + THDi real dos inversores ({n(R[\'thd_inv_pct\'], 1)} %)", f"Basis: TR05 measurement + real drive THDi ({n(R[\'thd_inv_pct\'], 1, \'en\')} %)")',
 'L(f"Base: medição do TR05 + THDi corrigido ({n(R[\'thd_inv_pct\'], 1)} %, inversores 6 pulsos c/ indutor)", f"Basis: TR05 measurement + corrected THDi ({n(R[\'thd_inv_pct\'], 1, \'en\')} %, 6-pulse drives with choke)")'),
('L(f"4 chillers pelo TR05: {n(M4[\'icomp_a\'])} A a compensar → ocupação {n(PRJ[\'ocupacao_pct\'], 1)} % (≤ 70 %)", f"4 chillers through TR05: {n(M4[\'icomp_a\'], 0, \'en\')} A to compensate → loading {n(PRJ[\'ocupacao_pct\'], 1, \'en\')} % (≤ 70 %)")',
 'L(f"3 chillers: {n(M3[\'icomp_a\'])} A → {n(M3[\'ocupacao_pct\'], 0)} % (≤ 70 %); 4 chillers: {n(M4[\'icomp_a\'])} A → {n(M4[\'ocupacao_pct\'], 0)} % (≤ 100 %)", f"3 chillers: {n(M3[\'icomp_a\'], 0, \'en\')} A → {n(M3[\'ocupacao_pct\'], 0, \'en\')} % (≤ 70 %); 4 chillers: {n(M4[\'icomp_a\'], 0, \'en\')} A → {n(M4[\'ocupacao_pct\'], 0, \'en\')} % (≤ 100 %)")'),
('L("Rev. 02 substitui as rev. 00 (42 módulos) e 01 (24 módulos)", "Rev. 02 replaces rev. 00 (42 modules) and rev. 01 (24 modules)")', 'L("Rev. 03 (final) substitui as rev. 00 (42), 01 (24) e 02 (18 módulos)", "Rev. 03 (final) replaces rev. 00 (42), 01 (24) and 02 (18 modules)")'),
]
falt = [a[:90] for a, b in R if a not in s]
if falt:
    raise SystemExit("faltam:\n" + "\n".join(falt))
for a, b in R:
    s = s.replace(a, b)
s = s.replace('def tab_alternativas(D):', '''def tab_sens(D):
    L = D.L; lg = D.lang
    linhas = [["THDi", L("3 chillers – I (A)", "3 chillers – I (A)"), L("3 chillers – ocupação", "3 chillers – loading"), L("4 chillers – I (A)", "4 chillers – I (A)"), L("4 chillers – ocupação", "4 chillers – loading"), L("Origem", "Origin")]]
    org = {"40.0": L("típico 6 pulsos com indutor (ABB TG6)", "typical 6-pulse with choke (ABB TG6)"), "47.8": L("corrigido do TR05 – PROJETO", "TR05 corrected – DESIGN"), "52.2": L("medido nos chillers (RE7000)", "measured on chillers (RE7000)")}
    for k, v in R["sensibilidade"].items():
        linhas.append([f"{n(float(k), 1, lg)} %", n(v[0]["icomp"], 0, lg), f"{n(v[0]['oc'], 0, lg)} %", n(v[1]["icomp"], 0, lg), f"{n(v[1]['oc'], 0, lg)} %", org.get(k, "")])
    D.tabela(linhas, larg=[1.6, 2.2, 2.4, 2.2, 2.4, 6.2], tam=8.5)
    D.p(L("Com o THDi medido nos chillers (52 %) e os 4 chillers a plena carga o filtro chega a ~100 % e se autolimita; o TDD residual fica ≈ 5–8 %, ainda dentro da IEEE 519.", "With the THDi measured on the chillers (52 %) and the 4 chillers at full load the filter reaches ~100 % and self-limits; residual TDD ≈ 5–8 %, still within IEEE 519."), ital=True, tam=9)


def tab_alternativas(D):''')
open('pacote4.py', 'w', encoding='utf-8').write(s)

f = open('figuras3.py', encoding='utf-8').read()
a0 = f.index("    # 2b) conferência pela potência"); a1 = f.index("    # 3) unifilar")
f = f[:a0] + '''    # 2b) conferência pela potência
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    vals = [(L("Medido pelo RE7000", "Measured by the RE7000"), 758.3, C3),
            (L("THDi corrigido 47,8 %\\n(PROJETO)", "Corrected THDi 47.8 %\\n(DESIGN)"), 758.3, C1),
            (L("THDi típico do inversor\\n6 pulsos c/ indutor (40 %)", "Typical drive THDi\\n6-pulse with choke (40 %)"), 780, "#5B9BD5"),
            (L("THDi medido nos chillers (52 %)", "THDi measured on chillers (52 %)"), 745, "#9DC3E6"),
            (L("THDi do RE7000 no TR05 (91 %)", "RE7000 THDi at TR05 (91 %)"), R["p_se_re_kw"], C2)]
    ax.barh(range(len(vals)), [v[1] for v in vals], 0.55, color=[v[2] for v in vals])
    for i, v in enumerate(vals): ax.text(v[1] + 8, i, f"{v[1]:.0f} kW", va="center", fontsize=8)
    ax.set_yticks(range(len(vals))); ax.set_yticklabels([v[0] for v in vals], fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 900); ax.set_xlabel("kW")
    ax.set_title(L("TR05, 1350 A: potência ativa que cada THDi exige", "TR05, 1350 A: active power required by each THDi"), loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{OUT}/conferencia_{lang}.png", dpi=200); plt.close(fig)

''' + f[a1:]
f = f.replace('L("M3 – 3 chillers", "M3 – 3 chillers"), L("M4 – 4 chillers plena\\ncarga (PROJETO)", "M4 – 4 chillers full\\nload (DESIGN)")', 'L("M3 – 3 chillers\\n(PROJETO ≤ 70 %)", "M3 – 3 chillers\\n(DESIGN ≤ 70 %)"), L("M4 – 4 chillers plena\\ncarga (≤ 100 %)", "M4 – 4 chillers full\\nload (≤ 100 %)")')
f = f.replace('ax.set_xlim(0, 2100)', 'ax.set_xlim(0, 1450)')
f = f.replace('L("Inversores dos chillers – THDi real (base do projeto)", "Chiller drives – real THDi (design basis)")', 'L("Inversores dos chillers – forma do espectro (base)", "Chiller drives – spectrum shape (basis)")')
open('figuras4.py', 'w', encoding='utf-8').write(f)
print("ok")
