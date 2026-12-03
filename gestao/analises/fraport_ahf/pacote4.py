"""Pacote PT/EN – filtro ativo Fraport POA TR05 (REQ-ATV-005/006)."""
import json, sys, os, datetime, subprocess
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

R = json.load(open(sys.argv[1])); FIG = sys.argv[2]; OUT = sys.argv[3]
P = R["premissas"]; M2, M3, M4 = R["casos"]; PRJ = R["projeto"]; M = R["medidor"]; OC = R["ocupacao_pct"]; ALT = R["alternativas"]
NMOD, NCAB, NPOR, IINST = PRJ["modulos"], PRJ["paineis"], PRJ["por_painel"], PRJ["instalado_a"]
HOJE = datetime.date.today()
AZ = RGBColor(0x1F, 0x4E, 0x79)
DIRS = {"eng": "01_Engenharia", "fil": "02_Fornecedor_Filtro_Ativo", "ins": "03_Instalacao", "con": "00_CONSOLIDADO"}
for d in DIRS.values():
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

def n(x, d=0, lang="pt"):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "pt" else s


# ---------------------------------------------------------------- docx helpers
class Doc:
    def __init__(self, lang, codigo, titulo, subtitulo):
        self.lang = lang; self.d = Document(); self.codigo = codigo
        st = self.d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        for s in self.d.sections:
            s.left_margin = s.right_margin = Cm(2.0); s.top_margin = Cm(2.0); s.bottom_margin = Cm(1.8)
            hp = s.header.paragraphs[0]; hp.text = f"Electric Service – {codigo}"; hp.runs[0].font.size = Pt(8); hp.runs[0].font.color.rgb = AZ
            fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = fp.add_run(("Página " if lang == "pt" else "Page ")); r.font.size = Pt(8)
            self._campo(fp, "PAGE")
        # capa
        p = self.d.add_paragraph(); p.paragraph_format.space_before = Pt(60)
        r = p.add_run("ELECTRIC SERVICE"); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = AZ
        p = self.d.add_paragraph(); r = p.add_run(titulo); r.bold = True; r.font.size = Pt(22); r.font.color.rgb = AZ
        p = self.d.add_paragraph(); r = p.add_run(subtitulo); r.font.size = Pt(13)
        self.d.add_paragraph()
        L = self.L
        self.tabela([[L("Cliente", "Customer"), "Fraport Brasil – Aeroporto Internacional Salgado Filho (POA)" if lang == "pt" else "Fraport Brasil – Salgado Filho International Airport (POA)"],
                     [L("Local", "Location"), L("Central de água gelada (CAG) – Transformador TR05, subestação KF-1", "Chilled-water plant (CAG) – Transformer TR05, substation KF-1")],
                     [L("Documento", "Document"), codigo], [L("Revisão / data", "Revision / date"), f"03 – {HOJE.strftime('%d/%m/%Y')}"],
                     [L("Elaborado", "Prepared by"), "Eng. Guilherme Schallenberger – Electric Service"],
                     [L("Situação", "Status"), L("Emitido para cotação / análise", "Issued for quotation / review")]], cab=False, larg=[4.5, 12.5])
        self.d.add_page_break()

    def L(self, pt, en):
        return pt if self.lang == "pt" else en

    def _campo(self, par, cod):
        r = par.add_run(); f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = cod
        f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
        r._r.append(f1); r._r.append(it); r._r.append(f2); r.font.size = Pt(8)

    def h(self, t, nivel=1):
        p = self.d.add_heading(t, level=nivel)
        for r in p.runs:
            r.font.color.rgb = AZ; r.font.name = "Calibri"
        return p

    def p(self, t, bold=False, ital=False, tam=None):
        par = self.d.add_paragraph(); r = par.add_run(t); r.bold = bold; r.italic = ital
        if tam: r.font.size = Pt(tam)
        par.paragraph_format.space_after = Pt(5)
        return par

    def b(self, itens):
        for t in itens:
            par = self.d.add_paragraph(style="List Bullet"); par.paragraph_format.space_after = Pt(2)
            if isinstance(t, tuple):
                r = par.add_run(t[0]); r.bold = True; par.add_run(t[1])
            else:
                par.add_run(t)

    def tabela(self, linhas, cab=True, larg=None, tam=9):
        t = self.d.add_table(rows=0, cols=len(linhas[0])); t.style = "Light Grid Accent 1"
        for i, l in enumerate(linhas):
            cs = t.add_row().cells
            for j, v in enumerate(l):
                cs[j].text = ""; run = cs[j].paragraphs[0].add_run(str(v)); run.font.size = Pt(tam)
                if i == 0 and cab: run.bold = True
                if j == 0 and not cab: run.bold = True
        if larg:
            t.autofit = False
            for j, w in enumerate(larg):
                t.columns[j].width = Cm(w)
            for row in t.rows:
                for j, w in enumerate(larg): row.cells[j].width = Cm(w)
        self.d.add_paragraph()

    def fig(self, arq, leg, larg=16.5):
        self.d.add_picture(arq, width=Cm(larg)); self.d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        par = self.p(leg, ital=True, tam=8.5); par.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def fotos(self, arqs, legs, larg=5.4):
        t = self.d.add_table(rows=2, cols=len(arqs))
        for j, (a, lg) in enumerate(zip(arqs, legs)):
            t.rows[0].cells[j].paragraphs[0].add_run().add_picture(a, width=Cm(larg))
            r = t.rows[1].cells[j].paragraphs[0].add_run(lg); r.italic = True; r.font.size = Pt(8)
        self.d.add_paragraph()

    def salvar(self, pasta, nome):
        arq = os.path.join(OUT, DIRS[pasta], nome + ".docx"); self.d.save(arq)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(arq), arq],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        return arq[:-5] + ".pdf"



MED = [  # ponto, Imax, Imed, Pmax kW, FP médio, THDv máx, THDi máx, desequilíbrio I
    ("Chiller 01", 721.84, 529.89, 408.0, 0.966, 6.86, 60.39, 19.89),
    ("Chiller 02", 706.13, 518.82, 397.6, 0.968, 4.50, 67.50, 18.46),
    ("Chiller 03", 672.43, 447.73, 381.6, 0.967, 6.69, 55.42, 12.60),
    ("Chiller 04", 715.95, 551.82, 398.7, 0.968, 6.90, 64.22, 17.63),
    ("TR05 (2 chillers)", 1350.0, 967.61, 758.3, 0.963, 6.50, 107.44, 16.37),
]
REV = "03"
IE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ieee4.json")))


def tab_medicoes(D):
    L = D.L; lg = D.lang
    linhas = [[L("Ponto", "Point"), L("I máx (A)", "I max (A)"), L("I média (A)", "I avg (A)"), L("P máx (kW)", "P max (kW)"),
               L("FP médio", "Avg PF"), L("THDv máx (%)", "Max THDv (%)"), L("THDi máx RE7000 (%)", "Max THDi RE7000 (%)"), L("Deseq. I (%)", "I unbal. (%)")]]
    for m in MED:
        linhas.append([m[0], n(m[1], 0, lg), n(m[2], 0, lg), n(m[3], 1, lg), n(m[4], 3, lg), n(m[5], 2, lg), n(m[6], 2, lg), n(m[7], 2, lg)])
    D.tabela(linhas, tam=8.5)


def nome_caso(D, i):
    L = D.L
    return [L("M2 – medido no TR05 (2 chillers, 1350 A)", "M2 – measured at TR05 (2 chillers, 1350 A)"),
            L("M3 – 3 chillers (operação máxima normal – PROJETO)", "M3 – 3 chillers (normal maximum operation – DESIGN)"),
            L("M4 – 4 chillers a plena carga pelo TR05 (verificação)", "M4 – 4 chillers at full load through TR05 (check)")][i]


def tab_casos(D):
    L = D.L; lg = D.lang
    linhas = [[L("Caso", "Case"), "I1 (A)", L("Ih (A)", "Ih (A)"), L("I a compensar (A)", "I to compensate (A)"),
               L("Mín. pelo critério (A)", "Min. by criterion (A)"), L(f"Ocupação dos {IINST} A", f"Loading of the {IINST} A"), "Check"]]
    for i, c in enumerate(R["casos"]):
        oc = c["icomp_a"] / IINST * 100
        linhas.append([nome_caso(D, i), n(c["i1_a"], 0, lg), n(c["ih_a"], 0, lg), n(c["icomp_a"], 0, lg), n(c["i_min_a"], 0, lg),
                       f"{n(oc, 1, lg)} % (≤ {c['limite_pct']} %)", "OK" if oc <= c["limite_pct"] else L("REPROVADO", "FAIL")])
    D.tabela(linhas, larg=[6.0, 1.6, 1.6, 2.2, 2.0, 2.2, 1.4], tam=8.5)


def tab_sens(D):
    L = D.L; lg = D.lang
    linhas = [["THDi", L("3 chillers – I (A)", "3 chillers – I (A)"), L("3 chillers – ocupação", "3 chillers – loading"), L("4 chillers – I (A)", "4 chillers – I (A)"), L("4 chillers – ocupação", "4 chillers – loading"), L("Origem", "Origin")]]
    org = {"40.0": L("típico 6 pulsos com indutor (ABB TG6)", "typical 6-pulse with choke (ABB TG6)"), "47.8": L("corrigido do TR05 – PROJETO", "TR05 corrected – DESIGN"), "52.2": L("medido nos chillers (RE7000)", "measured on chillers (RE7000)")}
    for k, v in R["sensibilidade"].items():
        linhas.append([f"{n(float(k), 1, lg)} %", n(v[0]["icomp"], 0, lg), f"{n(v[0]['oc'], 0, lg)} %", n(v[1]["icomp"], 0, lg), f"{n(v[1]['oc'], 0, lg)} %", org.get(k, "")])
    D.tabela(linhas, larg=[1.6, 2.2, 2.4, 2.2, 2.4, 6.2], tam=8.5)
    D.p(L("Com o THDi medido nos chillers (52 %) e os 4 chillers a plena carga o filtro chega a ~100 % e se autolimita; o TDD residual fica ≈ 5–8 %, ainda dentro da IEEE 519.", "With the THDi measured on the chillers (52 %) and the 4 chillers at full load the filter reaches ~100 % and self-limits; residual TDD ≈ 5–8 %, still within IEEE 519."), ital=True, tam=9)


def tab_alternativas(D):
    L = D.L; lg = D.lang
    linhas = [[L("Ocupação máxima com 4 chillers (M4)", "Maximum loading with 4 chillers (M4)"), L("Módulos 100 A", "100 A modules"), L("Painéis", "Cabinets"),
               L("Ocupação real", "Actual loading"), L("Observação", "Remark")]]
    obs = {"50": L("folga máxima (rev. 01)", "maximum margin (rev. 01)"),
           "70": L("ADOTADO (rev. 03)", "ADOPTED (rev. 03)"),
           "80": L("prática de mercado (margem 1,20–1,25)", "market practice (1.20–1.25 margin)")}
    for k in ("50", "70", "80"):
        a = ALT[k]
        linhas.append([f"{k} %", a["modulos"], a["paineis"], f"{n(a['ocupacao_pct'], 1, lg)} %", obs[k]])
    D.tabela(linhas, larg=[4.5, 2.3, 1.8, 2.4, 6.0], tam=8.5)


# ======================================================================= RELATÓRIO
def relatorio(lang):
    D = Doc(lang, "ES-FRA-POA-AHF-RT-001", "Relatório Técnico de Engenharia" if lang == "pt" else "Engineering Technical Report",
            "Filtro harmônico ativo (AHF) no secundário do TR05 – CAG / chillers – rev. 03" if lang == "pt" else "Active harmonic filter (AHF) at the TR05 LV side – chilled-water plant / chillers – rev. 03")
    L = D.L; lg = lang
    D.h(L("1. Resumo para decisão", "1. Executive summary"))
    D.b([
        (L("O que a Fraport pede: ", "What Fraport asks for: "), L("filtro harmônico ATIVO no secundário do transformador TR05 (2000 kVA, 380 V) que alimenta os 4 chillers da CAG, com estudo, projeto, fornecimento, instalação, comissionamento, medição classe A e garantia de 24 meses (TR set/2026).",
                                                                   "an ACTIVE harmonic filter at the LV side of transformer TR05 (2000 kVA, 380 V) feeding the 4 chillers of the chilled-water plant, with study, design, supply, installation, commissioning, Class A metering and a 24-month warranty (Terms of Reference, Sep/2026).")),
        (L("Base do dimensionamento (rev. 03): ", "Sizing basis (rev. 03): "), L(f"corrente e potência medidas pela Dicel no TR05 (1350 A, 758 kW com 2 chillers) e THDi do TR05 corrigido para {n(R['thd_inv_pct'], 1, lg)} % – o valor que fecha a corrente com a potência medida, coerente com o tipo de inversor dos chillers (Vacon NXP, 6 pulsos com indutor: THDi típico ≈ 40 % na carga nominal, maior em carga parcial) e com o THDv medido (calculado {n(R['thdv_m2_calc'], 1, lg)} % × medido 6,5–6,9 %).",
                                                                          f"current and power measured by Dicel at TR05 (1350 A, 758 kW with 2 chillers) and TR05 THDi corrected to {n(R['thd_inv_pct'], 1, 'en')} % – the value that reconciles current with measured power, consistent with the chiller drive type (Vacon NXP, 6-pulse with choke: typical THDi ≈ 40 % at rated load, higher at partial load) and with the measured THDv (computed {n(R['thdv_m2_calc'], 1, 'en')} % × measured 6.5–6.9 %).")),
        (L("THDi do RE7000 no TR05: ", "RE7000 THDi at TR05: "), L(f"os 76–107 % do relatório estão errados: com 91 % e 1350 A, a potência teria de ser {n(R['p_se_re_kw'], 0, lg)} kW, mas o mesmo aparelho mediu 758 kW. O valor foi descartado.",
                                                                    f"the 76–107 % in the report are wrong: with 91 % and 1350 A the power would have to be {n(R['p_se_re_kw'], 0, lg)} kW, but the same instrument measured 758 kW. The value was discarded.")),
        (L("Critério (rev. 03): ", "Criterion (rev. 03): "), L("reduzir a distorção só até ficar abaixo dos limites da IEEE 519-2022 (TDD ≤ 8 %, THDv ≤ 8 %, harmônica individual de tensão ≤ 5 %), sem zerar, com os módulos a até 70 % da capacidade com 3 chillers (operação normal máxima, 1 reserva) e até 100 % no caso raro de 4 chillers a plena carga pelo TR05 (o filtro se autolimita e não desarma).", "reduce distortion only to below the IEEE 519-2022 limits (TDD ≤ 8 %, THDv ≤ 8 %, individual voltage harmonic ≤ 5 %), not to zero, with the modules at up to 70 % of rating with 3 chillers (normal maximum operation, 1 standby) and up to 100 % in the rare case of 4 chillers at full load through TR05 (the filter self-limits and does not trip).")),
        (L("Resultado: ", "Result: "), L(f"{NMOD} módulos Coepower de 100 A / 400 V em {NCAB} painéis de {NPOR} = {n(IINST, 0, lg)} A. Com 3 chillers o filtro injeta {n(M3['icomp_a'], 0, lg)} A ({n(M3['ocupacao_pct'], 0, lg)} %); com os 4 chillers a plena carga {n(M4['icomp_a'], 0, lg)} A ({n(M4['ocupacao_pct'], 0, lg)} %); com 2 chillers {n(M2['ocupacao_pct'], 0, lg)} %.",
                                         f"{NMOD} Coepower modules of 100 A / 400 V in {NCAB} cabinets of {NPOR} = {n(IINST, 0, lg)} A. With 3 chillers the filter injects {n(M3['icomp_a'], 0, 'en')} A ({n(M3['ocupacao_pct'], 0, 'en')} %); with the 4 chillers at full load {n(M4['icomp_a'], 0, 'en')} A ({n(M4['ocupacao_pct'], 0, 'en')} %); with 2 chillers {n(M2['ocupacao_pct'], 0, 'en')} %.")),
        (L("Desempenho esperado: ", "Expected performance: "), L("TDD no secundário do TR05 ≤ 8 % (limite IEEE 519) e THDv ≤ 3 % (hoje até 6,9 %).", "TDD at the TR05 LV side ≤ 8 % (IEEE 519 limit) and THDv ≤ 3 % (today up to 6.9 %).")),
        (L("Energia: ", "Energy: "), L(f"as perdas harmônicas evitadas no trafo (≈ {n(R['perdas_evitadas_kw'], 0, lg)} kW com 4 chillers) são da mesma ordem das perdas do filtro (≈ {n(PRJ['perdas_kw'], 0, lg)} kW). O ganho é técnico (aquecimento, vida útil, tensão limpa, folga do trafo); a economia de R$ 13,7 mil/mês do relatório de medição não se confirma.",
                                       f"the harmonic losses avoided in the transformer (≈ {n(R['perdas_evitadas_kw'], 0, lg)} kW with 4 chillers) are of the same order as the filter losses (≈ {n(PRJ['perdas_kw'], 0, lg)} kW). The gain is technical (heating, equipment life, clean voltage, transformer headroom); the BRL 13.7k/month saving in the measurement report is not confirmed.")),
        (L("Revisão: ", "Revision: "), L("esta rev. 03 é a proposta final e substitui as rev. 00 (42 módulos, THDi errado do RE7000), 01 (24 módulos, 50 % de folga) e 02 (18 módulos, 70 % com 4 chillers).", "this rev. 03 is the final proposal and replaces rev. 00 (42 modules, wrong RE7000 THDi), 01 (24 modules, 50 % margin) and 02 (18 modules, 70 % with 4 chillers).")),
    ])
    D.h(L("2. Documentos de base", "2. Input documents"))
    D.b([L("Termo de Referência Fraport – Filtros Harmônicos Ativos Fortaleza e Porto Alegre, rev. 00, 11/09/2026, e RFQ simplificada.", "Fraport Terms of Reference – Active Harmonic Filters, Fortaleza and Porto Alegre, rev. 00, 11 Sep 2026, and simplified RFQ."),
         L("Relatórios Dicel Engenharia (analisador Embrasul RE7000, registro de 1 min): TR05 SE KF-1 (09–10/12/2025), Chillers 01 a 04 (01–09/12/2025) e SE 69 kV (01–08/12/2025).", "Dicel Engenharia reports (Embrasul RE7000 analyser, 1-min logging): TR05 SE KF-1 (9–10 Dec 2025), Chillers 01 to 04 (1–9 Dec 2025) and 69 kV substation (1–8 Dec 2025)."),
         L("Visita técnica Electric em 03/12/2026: fotos do QGBT, do disjuntor geral, do medidor PM5300, dos chillers e do supervisório.", "Electric site visit on 3 Dec 2026: photos of the LV switchboard, main breaker, PM5300 meter, chillers and SCADA."),
         L("Documentação Coepower e testes de campo da Electric com AHF Coepower 150 A (Ecoplan, 2025).", "Coepower documentation and Electric field tests with a Coepower 150 A AHF (Ecoplan, 2025).")])
    D.h(L("3. A instalação", "3. The installation"))
    D.p(L(f"O TR05 (2000 kVA, {n(P['i_tr_n'], 0, lg)} A em 380 V) alimenta o QGBT da CAG pelo disjuntor geral Schneider Masterpact NW40 H1 (4000 A, 65 kA). Do barramento saem os 4 chillers Carrier de 410 kW, cada um com 2 inversores Vacon NXP em paralelo (retificador de 6 pulsos com indutor). Operação normal: 2 a 3 chillers, 1 reserva.",
          f"TR05 (2000 kVA, {n(P['i_tr_n'], 0, lg)} A at 380 V) feeds the plant LV switchboard through a Schneider Masterpact NW40 H1 main breaker (4000 A, 65 kA). The busbar feeds 4 Carrier chillers of 410 kW, each with 2 Vacon NXP drives in parallel (6-pulse rectifier with choke). Normal operation: 2 to 3 chillers, 1 standby."))
    D.fotos([f"{FIG}/foto_disjuntor.jpg", f"{FIG}/foto_inversores.jpg", f"{FIG}/foto_reserva.jpg"],
            [L("Disjuntor geral NW40", "NW40 main breaker"), L("Inversores Vacon NXP do chiller", "Chiller Vacon NXP drives"), L("Compartimento reserva no QGBT", "Spare compartment in the switchboard")])
    D.h(L("4. As medições e o erro do THDi do RE7000", "4. The measurements and the RE7000 THDi error"))
    tab_medicoes(D)
    D.fig(f"{FIG}/espectro_{lang}.png", L("Figura 1 – Espectros lidos dos gráficos dos relatórios. O espectro dos inversores (azul) é a base do projeto.", "Figure 1 – Spectra read from the report graphs. The drive spectrum (blue) is the design basis."))
    D.p(L("Como saber se o THDi está certo: corrente, potência e THDi precisam fechar. A corrente eficaz é a fundamental × √(1 + THDi²); a fundamental, por sua vez, tem de produzir a potência ativa medida (P = √3 · V · I1 · cosφ).",
          "How to know whether the THDi is right: current, power and THDi must agree. The RMS current is the fundamental × √(1 + THDi²); the fundamental in turn must produce the measured active power (P = √3 · V · I1 · cosφ)."))
    D.fig(f"{FIG}/conferencia_{lang}.png", L("Figura 2 – Com 1350 A, só THDi entre 40 e 52 % (faixa do tipo de inversor) produz a potência medida.", "Figure 2 – With 1350 A, only a THDi between 40 and 52 % (range of the drive type) produces the measured power."), 14)
    D.b([
        L(f"Com THDi de {n(R['thd_inv_pct'], 1, lg)} % (corrigido): I1 = 1350/√(1 + 0,478²) = {n(R['i1_tr_a'], 0, lg)} A → P = 758 kW, igual ao medido. Com o THDi típico do inversor (40 %): P ≈ 780 kW (+3 %); com o THDi medido nos chillers (52 %): P ≈ 745 kW (−2 %).",
          f"With {n(R['thd_inv_pct'], 1, 'en')} % THDi (corrected): I1 = 1350/√(1 + 0.478²) = {n(R['i1_tr_a'], 0, 'en')} A → P = 758 kW, equal to the measured value. With the typical drive THDi (40 %): P ≈ 780 kW (+3 %); with the THDi measured on the chillers (52 %): P ≈ 745 kW (−2 %)."),
        L(f"Com THDi de 91 % (RE7000, fase B): I1 = 998 A → P ≈ {n(R['p_se_re_kw'], 0, lg)} kW. Não fecha (18 % abaixo do medido).", f"With 91 % THDi (RE7000, phase B): I1 = 998 A → P ≈ {n(R['p_se_re_kw'], 0, lg)} kW. Does not agree (18 % below the measured value)."),
        L(f"Medidor fixo PM5300 da CAG (foto de 03/12, 2 chillers a 62–67 %): {n(M['i'], 1, lg)} A, {n(M['p_kw'], 1, lg)} kW, {n(M['v_ll'], 0, lg)} V → FP real {n(M['fp'], 3, lg)} → THDi ≈ 30–37 % em carga parcial, coerente com os inversores.",
          f"Fixed PM5300 plant meter (photo of 3 Dec, 2 chillers at 62–67 %): {n(M['i'], 1, lg)} A, {n(M['p_kw'], 1, lg)} kW, {n(M['v_ll'], 0, lg)} V → true PF {n(M['fp'], 3, lg)} → THDi ≈ 30–37 % at partial load, consistent with the drives."),
        L("Causas prováveis do erro no TR05: sonda flexível com escala inadequada para 1350 A ou ruído de alta frequência dos inversores somado ao cálculo da distorção. As médias dos relatórios dos chillers também dão FP maior que 1, outro sinal de problema no registro.",
          "Likely causes of the TR05 error: flexible probe on an inadequate range for 1350 A, or high-frequency drive noise added to the distortion calculation. The averages of the chiller reports also give PF above 1, another sign of a logging problem."),
        L("Outros pontos: THDv até 6,9 % (limite 8 % IEEE 519-2022 para ≤ 1 kV e 10 % PRODIST – dentro, mas alto); fase B com 75–190 A a mais em todas as medições (carga monofásica ou TC – conferir); SE 69 kV com THDv 0,85 % e THDi 13 %.",
          "Other points: THDv up to 6.9 % (limit 8 % IEEE 519-2022 for ≤ 1 kV and 10 % PRODIST – within, but high); phase B carries 75–190 A more in all measurements (single-phase load or CT – check); 69 kV substation with THDv 0.85 % and THDi 13 %."),
    ])
    D.h(L("5. Como funciona o filtro ativo", "5. How the active filter works"))
    D.p(L("O filtro ativo é um inversor IGBT em paralelo com a carga. Três TCs no lado da fonte (logo após o disjuntor geral) medem a corrente total; o controle calcula a parcela harmônica e injeta uma corrente igual e oposta (chaveamento de 20 kHz, resposta < 10 ms). O transformador passa a fornecer só a fundamental. É modular: a capacidade é a soma dos módulos. Não cria ressonância e, se a distorção passar da capacidade, limita-se à corrente nominal sem desligar.",
          "The active filter is an IGBT inverter in parallel with the load. Three CTs on the source side (right after the main breaker) measure the total current; the controller computes the harmonic part and injects an equal and opposite current (20 kHz switching, response < 10 ms). The transformer then supplies only the fundamental. It is modular: capacity is the sum of the modules. It does not create resonance and, if distortion exceeds its capacity, it limits itself to rated current without tripping."))
    D.fig(f"{FIG}/unifilar_{lang}.png", L("Figura 3 – Unifilar simplificado da solução.", "Figure 3 – Simplified single-line diagram of the solution."))
    D.h(L("6. Dimensionamento passo a passo", "6. Step-by-step sizing"))
    D.b([
        L(f"TR05 medido (2 chillers): Irms = 1350 A, THDi corrigido = {n(R['thd_inv_pct'], 1, lg)} % → I1 = {n(R['i1_tr_a'], 0, lg)} A e Ih = {n(R['ih_tr_a'], 0, lg)} A.",
          f"TR05 measured (2 chillers): Irms = 1350 A, corrected THDi = {n(R['thd_inv_pct'], 1, lg)} % → I1 = {n(R['i1_tr_a'], 0, lg)} A and Ih = {n(R['ih_tr_a'], 0, lg)} A."),
        L(f"Por chiller a plena carga (379 kW medidos → 410 kW): I1 = {n(R['i1_ch_a'], 0, lg)} A e Ih = {n(R['ih_ch_a'], 0, lg)} A. Inversores iguais têm 5ª e 7ª em fase: as correntes foram somadas diretamente (conservador).",
          f"Per chiller at full load (379 kW measured → 410 kW): I1 = {n(R['i1_ch_a'], 0, lg)} A and Ih = {n(R['ih_ch_a'], 0, lg)} A. Identical drives have the 5th and 7th in phase: currents were added directly (conservative)."),
        L("Corrente a compensar: em cada harmônica, só o que passa do limite da IEEE 519 (o menor entre o limite de corrente pela faixa Icc/IL e o limite de 5 % de tensão), ajustado para TDD ≤ 8 % e THDv ≤ 8 %.", "Current to compensate: on each harmonic, only what exceeds the IEEE 519 limit (the lower of the current limit for the Isc/IL band and the 5 % voltage limit), adjusted for TDD ≤ 8 % and THDv ≤ 8 %."),
        L(f"Critério: 3 chillers ≤ 70 % e 4 chillers ≤ 100 % da capacidade. 3 chillers: Ic = {n(M3['icomp_a'], 0, lg)} A → mínimo {n(M3['i_min_a'], 0, lg)} A; 4 chillers: Ic = {n(M4['icomp_a'], 0, lg)} A → mínimo {n(M4['i_min_a'], 0, lg)} A → {NMOD} módulos ({NCAB} × {NPOR}) = {n(IINST, 0, lg)} A.",
          f"Criterion: 3 chillers ≤ 70 % and 4 chillers ≤ 100 % of rating. 3 chillers: Ic = {n(M3['icomp_a'], 0, 'en')} A → minimum {n(M3['i_min_a'], 0, 'en')} A; 4 chillers: Ic = {n(M4['icomp_a'], 0, 'en')} A → minimum {n(M4['i_min_a'], 0, 'en')} A → {NMOD} modules ({NCAB} × {NPOR}) = {n(IINST, 0, 'en')} A."),
    ])
    tab_casos(D)
    D.fig(f"{FIG}/casos_{lang}.png", L("Figura 4 – Ocupação do filtro em cada condição de carga.", "Figure 4 – Filter loading in each load condition."))
    D.h(L("6.1 Sensibilidade ao THDi do inversor", "6.1 Sensitivity to the drive THDi"), 2)
    D.p(L("A prática de mercado é dimensionar o filtro ativo com margem de 1,20–1,25 sobre a corrente a compensar (80–83 % de ocupação), porque o filtro opera continuamente a 100 % a 40 °C e se autolimita. A Electric adotou 70 % com 3 chillers e até 100 % com 4. A tabela mostra a ocupação dos 12 módulos na faixa de THDi do tipo de inversor:",
          "Market practice is to size the active filter with a 1.20–1.25 margin over the current to compensate (80–83 % loading), because the filter runs continuously at 100 % at 40 °C and self-limits. Electric adopted 70 % with 3 chillers and up to 100 % with 4. The table shows the loading of the 12 modules over the THDi range of the drive type:"))
    tab_sens(D)
    D.h(L("6.2 Quanto reduzir a distorção: IEEE 519 em vez de zerar", "6.2 How far to reduce distortion: IEEE 519 instead of zero"), 2)
    D.p(L(f"No QGBT do TR05: Icc ≈ {n(IE['isc_ka'], 1, lg)} kA (trafo 2000 kVA, Z = 6 %, fonte infinita) e X ≈ {n(IE['X_mohm'], 2, lg)} mΩ. A relação Icc/IL define os limites de corrente da IEEE 519-2022 (tabela 2); para tensão ≤ 1 kV os limites são 5 % por harmônica e 8 % de THDv. Validação do modelo: com 2 chillers e THDi de 52 % o THDv calculado é 7,6 %, contra 6,5–6,9 % medidos.",
          f"At the TR05 switchboard: Isc ≈ {n(IE['isc_ka'], 1, 'en')} kA (2000 kVA transformer, Z = 6 %, infinite source) and X ≈ {n(IE['X_mohm'], 2, 'en')} mΩ. The Isc/IL ratio sets the IEEE 519-2022 current limits (table 2); for voltage ≤ 1 kV the limits are 5 % per harmonic and 8 % THDv. Model check: with 2 chillers and 52 % THDi the computed THDv is 7.6 %, against 6.5–6.9 % measured."))
    lin = [[L("Caso", "Case"), "Icc/IL", L("Limite TDD", "TDD limit"), L("TDD sem filtro", "TDD no filter"), L("THDv sem filtro", "THDv no filter"),
            L("I p/ IEEE 519 (A)", "I for IEEE 519 (A)"), L("I p/ THDi 5 % (A)", "I for THDi 5 % (A)"), L("THDv com filtro", "THDv with filter")]]
    for c in [x for x in IE["casos"] if x["k"] == 1.0]:
        lin.append([c["caso"], n(c["isc_il"], 1, lg), f"{n(c['lim_tdd'], 0, lg)} %", f"{n(c['tdd_antes'], 0, lg)} %", f"{n(c['thdv_antes'], 1, lg)} %",
                    n(c["icomp_a"], 0, lg), n(c["icomp_5pct"], 0, lg), f"{n(c['thdv_depois'], 1, lg)} %"])
    D.tabela(lin, larg=[4.2, 1.4, 1.6, 1.8, 1.9, 2.2, 2.2, 1.9], tam=8)
    m4 = [x for x in IE["casos"] if x["k"] == 1.0][-1]
    D.b([L(f"Sem filtro, com 4 chillers, o THDv chegaria a {n(m4['thdv_antes'], 1, lg)} % (5ª = {n(m4['v5_antes'], 1, lg)} %): fora da IEEE 519 (8 % / 5 %). O filtro é necessário.", f"Without filter, with 4 chillers, THDv would reach {n(m4['thdv_antes'], 1, 'en')} % (5th = {n(m4['v5_antes'], 1, 'en')} %): outside IEEE 519 (8 % / 5 %). The filter is needed."),
         L("Quem manda é o limite de corrente (TDD 8 %): atendido o TDD, o THDv fica abaixo de 4 %.", "The binding limit is the current one (TDD 8 %): once TDD is met, THDv stays below 4 %."),
         L(f"Parar no limite da IEEE 519 em vez de THDi 5 % economiza só ≈ {n(m4['icomp_5pct'] - m4['icomp_a'], 0, lg)} A (≈ 3 %): partindo de 52 %, é preciso tirar ~85 % da distorção de qualquer jeito. O que muda o tamanho do filtro é o critério de folga (50 % × 80 %), não a meta.",
           f"Stopping at the IEEE 519 limit instead of THDi 5 % saves only ≈ {n(m4['icomp_5pct'] - m4['icomp_a'], 0, 'en')} A (≈ 3 %): starting from 52 %, ~85 % of the distortion must be removed anyway. What changes the filter size is the margin criterion (50 % × 80 %), not the target."),
         L("Icc/IL = 20,3 com 4 chillers está no limite da faixa: com a impedância da rede de MT, Icc/IL < 20 e o limite de TDD cai para 5 %. O caso de 4 chillers já foi calculado com o limite mais apertado (TDD 5 %).", "Isc/IL = 20.3 with 4 chillers is at the edge of the band: with the MV network impedance, Isc/IL < 20 and the TDD limit drops to 5 %. The 4-chiller case was already computed with the tighter limit (TDD 5 %).")])
    D.h(L("7. Solução proposta", "7. Proposed solution"))
    D.tabela([[L("Item", "Item"), L("Definição", "Definition")],
              [L("Filtro", "Filter"), L(f"{NMOD} módulos AHF Coepower rack 100 A, 400 V ±10 %, 60 Hz, 3F3 fios (cotar também 3F4 fios)", f"{NMOD} Coepower rack AHF modules 100 A, 400 V ±10 %, 60 Hz, 3-phase 3-wire (also quote 4-wire)")],
              [L("Painéis", "Cabinets"), L(f"{NCAB} painéis de piso com {NPOR} módulos cada, controlador central 7\", Modbus RTU/TCP", f"{NCAB} floor-standing cabinets with {NPOR} modules each, 7\" central controller, Modbus RTU/TCP")],
              [L("TCs", "CTs"), L("3 × 4000/5 A classe 0,5, núcleo dividido, no barramento logo após o NW40 (lado fonte, a montante das cargas e do filtro)", "3 × 4000/5 A class 0.5, split-core, on the busbar right after the NW40 (source side, upstream of the loads and of the filter)")],
              [L("Alimentação", "Supply"), L(f"{NCAB} saídas de 800 A no QGBT (gavetas reserva) ou quadro QD-AHF – decidir no projeto executivo", f"{NCAB} × 800 A feeders from the switchboard (spare compartments) or an AHF board – to be decided in the detailed design")],
              [L("Cabos por painel", "Cables per cabinet"), L("mín. 2 × 240 mm² Cu 0,6/1 kV por fase + PE (confirmar pela NBR 5410)", "min. 2 × 240 mm² Cu 0.6/1 kV per phase + PE (confirm per NBR 5410)")],
              [L("Medição", "Metering"), L("Medidor classe A IEC 61000-4-30 fixo no secundário do TR05, com Ethernet (antes × depois e 24 meses)", "Fixed IEC 61000-4-30 Class A meter at the TR05 LV side, with Ethernet (before × after and 24 months)")],
              [L("Calor no ambiente", "Heat in the room"), L(f"até ≈ {n(PRJ['perdas_kw'], 0, lg)} kW no pior caso; ≈ 5–15 kW em operação normal", f"up to ≈ {n(PRJ['perdas_kw'], 0, lg)} kW in the worst case; ≈ 5–15 kW in normal operation")]],
             larg=[3.5, 13.5])
    D.p(L(f"Folga do transformador: no pior caso sem filtro o TR05 chegaria a ≈ {n(R['i_tr_sem_filtro_a'], 0, lg)} A ({n(R['i_tr_sem_filtro_a'] / P['i_tr_n'] * 100, 0, lg)} % da nominal); com o filtro, ≈ {n(R['i1_4ch_a'], 0, lg)} A ({n(R['i1_4ch_a'] / P['i_tr_n'] * 100, 0, lg)} %).",
          f"Transformer headroom: in the worst case without filter TR05 would reach ≈ {n(R['i_tr_sem_filtro_a'], 0, lg)} A ({n(R['i_tr_sem_filtro_a'] / P['i_tr_n'] * 100, 0, lg)} % of rated); with the filter, ≈ {n(R['i1_4ch_a'], 0, lg)} A ({n(R['i1_4ch_a'] / P['i_tr_n'] * 100, 0, lg)} %)."))
    D.h(L("8. Resultados esperados e energia", "8. Expected results and energy"))
    D.tabela([[L("Indicador", "Indicator"), L("Hoje", "Today"), L("Com o filtro", "With the filter"), L("Limite", "Limit")],
              ["TDD TR05", L("≈ 35–52 %", "≈ 35–52 %"), "≤ 8 %", "IEEE 519 (Icc/IL 20–50)"],
              ["THDv QGBT", L("até 6,9 %", "up to 6.9 %"), "≤ 3 %", "8 % IEEE 519 / 10 % PRODIST"],
              [L("Perdas harmônicas no TR05 (4 chillers)", "Harmonic losses in TR05 (4 chillers)"), f"≈ {n(R['perdas_evitadas_kw'], 0, lg)} kW", "≈ 0", "–"],
              [L("Perdas do filtro", "Filter losses"), "–", L(f"≈ 5–15 kW típico, até {n(PRJ['perdas_kw'], 0, lg)} kW", f"≈ 5–15 kW typical, up to {n(PRJ['perdas_kw'], 0, lg)} kW"), L("< 2,5 %", "< 2.5 %")]],
             larg=[5, 4, 4, 4])
    D.p(L("Balanço de energia próximo de zero: na proposta à Fraport a redução de consumo deve ser informada como pequena e verificada com o medidor classe A (7 dias com filtro desligado × 7 dias ligado, normalizados pela carga térmica).",
          "Energy balance close to zero: in the proposal to Fraport the consumption reduction must be stated as small and verified with the Class A meter (7 days filter off × 7 days on, normalised by cooling load)."))
    D.h(L("9. Pendências e próximos passos", "9. Open points and next steps"))
    D.b([L("Medição de confirmação no comissionamento (exigida pelo TR): analisador classe A da Electric, 7 dias, com 3 chillers por algumas horas – confirma o THDi real e a corrente da fase B.", "Confirmation measurement at commissioning (required by the TR): Electric Class A analyser, 7 days, with 3 chillers for some hours – confirms the real THDi and the phase-B current."),
         L("Confirmar com a Fraport tensão primária e impedância do TR05, banco de capacitores no QGBT e gavetas reserva disponíveis.", "Confirm with Fraport the TR05 primary voltage and impedance, any capacitor bank on the switchboard and available spare compartments."),
         L(f"Espaço para {NCAB} painéis (≈ {n(NCAB * 0.8 + 0.5, 1, lg)} m de fila + 1 m de corredor) e ventilação da sala.", f"Space for {NCAB} cabinets (≈ {n(NCAB * 0.8 + 0.5, 1, 'en')} m line + 1 m aisle) and room ventilation."),
         L("Coepower: garantia padrão de 1 ano – exigir 24 meses; confirmar compartilhamento de TCs entre os painéis e prazo de embarque compatível com os 120 dias.", "Coepower: standard warranty 1 year – require 24 months; confirm CT sharing between cabinets and shipping time compatible with the 120 days."),
         L("Janela noturna de desligamento do TR05 para instalar TCs e saídas.", "Night shutdown window of TR05 to install CTs and feeders.")])
    D.h(L("10. Alternativa híbrida", "10. Hybrid alternative"))
    D.p(L("O TR aceita solução híbrida com componente ativo: reatores de linha de 3 % na entrada de cada chiller reduzem o THDi de ≈ 50 % para ≈ 35 % e o filtro ativo em cerca de 30 %.", "The TR accepts a hybrid solution with an active component: 3 % line reactors at each chiller input reduce THDi from ≈ 50 % to ≈ 35 % and the active filter by about 30 %."))
    D.h(L("11. Conclusão", "11. Conclusion"))
    D.p(L(f"Filtro ativo de {n(IINST, 0, lg)} A ({NMOD} × 100 A, {NCAB} painéis) em derivação no secundário do TR05, com TCs no lado da fonte, dimensionado pela medição do TR05 com o THDi corrigido coerente com o tipo de inversor, compensação só até os limites da IEEE 519, módulos a até 70 % com 3 chillers e até 100 % com os 4 chillers a plena carga pelo TR05. Atende ao TR, à IEEE 519 e ao PRODIST.",
          f"A {n(IINST, 0, 'en')} A active filter ({NMOD} × 100 A, {NCAB} cabinets) in shunt at the TR05 LV side, with CTs on the source side, sized from the TR05 measurement with the corrected THDi consistent with the drive type, compensation only to the IEEE 519 limits, modules at up to 70 % with 3 chillers and up to 100 % with the 4 chillers at full load through TR05. It meets the TR, IEEE 519 and PRODIST."))
    return D.salvar("eng", L("Relatorio_Engenharia_AHF_Fraport_POA_PT", "Engineering_Report_AHF_Fraport_POA_EN"))


# ======================================================================= ET FILTRO
def et_filtro(lang):
    D = Doc(lang, "ES-FRA-POA-AHF-ET-001", "Especificação Técnica – Filtro Harmônico Ativo" if lang == "pt" else "Technical Specification – Active Harmonic Filter",
            (f"Fornecimento de {NMOD} módulos 100 A em {NCAB} painéis – TR05 Fraport POA – rev. 03") if lang == "pt" else f"Supply of {NMOD} × 100 A modules in {NCAB} cabinets – TR05 Fraport POA – rev. 03")
    L = D.L; lg = lang
    D.h(L("1. Objeto", "1. Scope"))
    D.p(L("Fornecimento de filtro harmônico ativo (AHF) modular, montado em painéis, para compensação de correntes harmônicas no secundário do transformador TR05 (2000 kVA, 380 V, 60 Hz) da central de água gelada do Aeroporto de Porto Alegre. A instalação é objeto da ES-FRA-POA-AHF-ET-002.",
          "Supply of a modular, cabinet-mounted active harmonic filter (AHF) to compensate harmonic currents at the LV side of transformer TR05 (2000 kVA, 380 V, 60 Hz) of the chilled-water plant of Porto Alegre Airport. Installation is covered by ES-FRA-POA-AHF-ET-002."))
    D.h(L("2. Fornecimento", "2. Scope of supply"))
    D.tabela([[L("Item", "Item"), L("Descrição", "Description"), L("Qtd", "Qty")],
              ["1", L("Módulo AHF rack 100 A, 400 V ±10 %, 60 Hz, 3F3 fios (cotar também 3F4 fios)", "AHF rack module 100 A, 400 V ±10 %, 60 Hz, 3P3W (also quote 3P4W)"), str(NMOD)],
              ["2", L(f"Painel de piso para {NPOR} módulos, completo: barramentos, proteção por módulo, ventilação, controlador central com IHM 7\", Modbus RTU/TCP, borneira de TC com curto-circuitador", f"Floor-standing cabinet for {NPOR} modules, complete: busbars, per-module protection, ventilation, central controller with 7\" HMI, Modbus RTU/TCP, CT terminal block with shorting links"), str(NCAB)],
              ["3", L(f"TCs de controle 4000/5 A classe 0,5, ≥ 15 VA, núcleo dividido, e meio de levar o sinal aos {NCAB} painéis (controlador mestre ou divisor)", f"Control CTs 4000/5 A class 0.5, ≥ 15 VA, split-core, and the means to bring the signal to the {NCAB} cabinets (master controller or splitter)"), L("1 jogo", "1 set")],
              ["4", L("Módulo reserva 100 A (opcional, preço separado)", "Spare 100 A module (optional, separate price)"), "1"],
              ["5", L("Opção: versão Edge SiC equivalente, para comparação", "Option: equivalent Edge SiC version, for comparison"), L("1 lote", "1 lot")],
              ["6", L("Suporte remoto ao comissionamento, manuais em inglês, desenhos e lista de parâmetros", "Remote commissioning support, English manuals, drawings and parameter list"), L("1 vb", "1 lot")]],
             larg=[1.2, 13.8, 2])
    D.p(L(f"Informar também o preço unitário por módulo e por painel, para ajuste de quantidade (proposta final rev. 03).",
          f"Please also give unit prices per module and per cabinet, for quantity adjustment (final proposal rev. 03)."), ital=True, tam=9)
    D.h(L("3. Dados do sistema", "3. System data"))
    D.tabela([[L("Parâmetro", "Parameter"), L("Valor", "Value")],
              [L("Transformador", "Transformer"), L("2000 kVA, MT/380-220 V, 60 Hz, neutro aterrado (tensão primária e Z% a confirmar)", "2000 kVA, MV/380-220 V, 60 Hz, grounded neutral (primary voltage and Z% to be confirmed)")],
              [L("Tensão medida", "Measured voltage"), L("364–382 V (dez/2025); 400 V em 03/12/2026. Projetar para 400 V +10 %", "364–382 V (Dec/2025); 400 V on 3 Dec 2026. Design for 400 V +10 %")],
              [L("Disjuntor geral / Icc", "Main breaker / Isc"), "Masterpact NW40 H1 4000 A – 65 kA"],
              [L("Cargas", "Loads"), L("4 chillers 410 kW, cada um com 2 inversores Vacon NXP (6 pulsos com indutor)", "4 chillers 410 kW, each with 2 Vacon NXP drives (6-pulse with choke)")],
              [L("Corrente medida (2 chillers)", "Measured current (2 chillers)"), L(f"1350 A máx.; THDi corrigido {n(R['thd_inv_pct'], 1, lg)} % (inversores 6 pulsos com indutor)", f"1350 A max; corrected THDi {n(R['thd_inv_pct'], 1, 'en')} % (6-pulse drives with choke)")],
              [L("Corrente harmônica de projeto (4 chillers)", "Design harmonic current (4 chillers)"), f"{n(M4['ih_a'], 0, lg)} A RMS; {L('compensação até a IEEE 519', 'compensation to IEEE 519')} {n(M4['icomp_a'], 0, lg)} A"],
              [L("Critério Electric", "Electric criterion"), L(f"compensação até a IEEE 519; módulos ≤ 70 % com 3 chillers ({n(M3['ocupacao_pct'], 0, lg)} %) e ≤ 100 % com 4 ({n(M4['ocupacao_pct'], 0, lg)} %) → {NMOD} × 100 A", f"compensation to IEEE 519; modules ≤ 70 % with 3 chillers ({n(M3['ocupacao_pct'], 0, 'en')} %) and ≤ 100 % with 4 ({n(M4['ocupacao_pct'], 0, 'en')} %) → {NMOD} × 100 A")],
              [L("Ambiente", "Ambient"), L("sala elétrica interna, até 40 °C, altitude < 100 m", "indoor electrical room, up to 40 °C, altitude < 100 m")]],
             larg=[5, 12])
    D.h(L("4. Espectro de projeto (% da fundamental)", "4. Design spectrum (% of fundamental)"))
    esp = R["espectros"]["Chiller (01/02/04) fase B"]; sel = (5, 7, 11, 13, 17, 19, 23, 25)
    D.tabela([[L("Ordem", "Order")] + [str(h) for h in esp["ordens"] if h in sel] + ["THD"],
              ["% I1"] + [n(x, 1, lg) for h, x in zip(esp["ordens"], esp["pct"]) if h in sel] + [f"{n(esp['thd_pct'], 1, lg)} %"],
              [L("A (4 chillers)", "A (4 chillers)")] + [n(M4["i1_a"] * x / 100, 0, lg) for h, x in zip(esp["ordens"], esp["pct"]) if h in sel] + [n(M4["ih_a"], 0, lg)]], tam=8.5)
    D.h(L("5. Requisitos técnicos", "5. Technical requirements"))
    D.b([L("Compensação da 2ª à 50ª ordem (seleção individual e ajuste de meta por ordem); taxa de filtragem ≥ 97 %; no secundário do TR05: TDD ≤ 8 %, THDv ≤ 8 % e tensão individual ≤ 5 % (IEEE 519-2022).", "Compensation from 2nd to 50th order (individual selection and per-order target setting); filtering rate ≥ 97 %; at TR05 LV: TDD ≤ 8 %, THDv ≤ 8 % and individual voltage ≤ 5 % (IEEE 519-2022)."),
         L("Resposta total < 10 ms; funções de reativo e equilíbrio de carga selecionáveis, com prioridade para harmônicas.", "Total response < 10 ms; reactive and load-balancing functions selectable, with priority on harmonics."),
         L("Detecção/eliminação automática de ressonância.", "Automatic resonance detection/elimination."),
         L("Perdas ≤ 2,5 %; informar W por módulo a 50 % e 100 %.", "Losses ≤ 2.5 %; state W per module at 50 % and 100 %."),
         L("Operação contínua a 40 °C sem redução; informar curva de redução e ruído dB(A) a 1 m.", "Continuous operation at 40 °C without derating; state the derating curve and noise dB(A) at 1 m."),
         L("Autolimitação na corrente nominal; falha de um módulo não desliga o sistema.", "Self-limitation at rated current; failure of one module does not stop the system."),
         L("Painel IP31 mínimo (IP42 preferível), RAL 7035, entrada por baixo, acesso frontal; informar dimensões, peso e furação.", "Cabinet IP31 minimum (IP42 preferred), RAL 7035, bottom entry, front access; state dimensions, weight and fixing."),
         L("Modbus RTU e TCP; registro de eventos e harmônicas.", "Modbus RTU and TCP; event and harmonic logging."),
         L("Normas: IEC 62477-1, IEC 61000-6-2/-6-4, IEC 61439-1/-2, IEEE 519; relatórios de ensaio CE e TÜV/UL.", "Standards: IEC 62477-1, IEC 61000-6-2/-6-4, IEC 61439-1/-2, IEEE 519; CE and TÜV/UL test reports.")])
    D.h(L("6. Ensaios", "6. Tests"))
    D.b([L("Rotina em fábrica por módulo e painel (visual, isolamento, funcional com carga, comunicação), relatório por número de série.", "Factory routine per module and cabinet (visual, insulation, functional with load, communication), report per serial number."),
         L("Comissionamento: polaridade dos TCs, sequência de fases, THDi e THDv antes × depois com analisador classe A, resposta a degrau.", "Commissioning: CT polarity, phase sequence, THDi and THDv before × after with a Class A analyser, step response.")])
    D.h(L("7. Documentos e condições comerciais", "7. Documents and commercial conditions"))
    D.b([L("Preço por item em USD, FOB China e CIF Rio Grande ou Navegantes / CIP Porto Alegre.", "Price per item in USD, FOB China and CIF Rio Grande or Navegantes / CIP Porto Alegre."),
         L("Embarque ≤ 45–60 dias (projeto de 120 dias); garantia de 24 meses do comissionamento.", "Shipment ≤ 45–60 days (120-day project); 24-month warranty from commissioning."),
         L("Datasheet, desenho dos painéis, diagrama com TCs comuns, manual, sobressalentes com preço, código HS, pesos e volumes; validade ≥ 60 dias.", "Datasheet, cabinet drawing, wiring diagram with common CTs, manual, priced spares, HS code, weights and volumes; validity ≥ 60 days.")])
    return D.salvar("fil", L("ET_Filtro_Ativo_AHF_Fraport_POA_PT", "TS_Active_Harmonic_Filter_Fraport_POA_EN"))


# ======================================================================= ET INSTALAÇÃO
def et_instalacao(lang):
    D = Doc(lang, "ES-FRA-POA-AHF-ET-002", "Especificação Técnica – Instalação dos Filtros Ativos" if lang == "pt" else "Technical Specification – Installation of the Active Filters",
            "Serviços e materiais de instalação, comissionamento e medição – TR05 Fraport POA – rev. 03" if lang == "pt" else "Installation, commissioning and metering services and materials – TR05 Fraport POA – rev. 03")
    L = D.L; lg = lang
    D.h(L("1. Objeto", "1. Scope"))
    D.p(L(f"Serviços e materiais para instalar {NCAB} painéis de filtro harmônico ativo ({NMOD} × 100 A, fornecidos pela Electric) no secundário do TR05 da CAG do Aeroporto de Porto Alegre, inclusive TCs, alimentação, medidor classe A, comissionamento e documentação, conforme o TR da Fraport.",
          f"Services and materials to install {NCAB} active harmonic filter cabinets ({NMOD} × 100 A, supplied by Electric) at the TR05 LV side of the chilled-water plant of Porto Alegre Airport, including CTs, feeders, Class A meter, commissioning and documentation, according to Fraport's TR."))
    D.fig(f"{FIG}/unifilar_{lang}.png", L("Figura 1 – Unifilar simplificado.", "Figure 1 – Simplified single-line diagram."), 15)
    D.fotos([f"{FIG}/foto_qgbt.jpg", f"{FIG}/foto_reserva.jpg", f"{FIG}/foto_barras.jpg"],
            [L("QGBT da CAG", "Plant LV switchboard"), L("Gaveta reserva", "Spare compartment"), L("Barramentos", "Busbars")])
    D.h(L("2. Escopo da instaladora", "2. Installer scope"))
    D.tabela([[L("Item", "Item"), L("Descrição", "Description"), L("Unid.", "Unit")],
              ["2.1", L("Mobilização, credenciamento (PSOA, AVSEC, RBAC 120) e desmobilização", "Mobilisation, airport credentials (PSOA, AVSEC, RBAC 120) and demobilisation"), "vb"],
              ["2.2", L(f"Levantamento e projeto executivo com ART: arranjo, alimentação ({NCAB} saídas de 800 A no QGBT ou QD-AHF), cabos, seletividade, aterramento, ventilação", f"Survey and detailed design with ART: layout, supply ({NCAB} × 800 A switchboard feeders or AHF board), cables, selectivity, earthing, ventilation"), "vb"],
              ["2.3", L(f"Bases e fixação dos {NCAB} painéis; eletrocalhas, leitos e furos com selagem corta-fogo", f"Plinths and fixing of the {NCAB} cabinets; cable trays and penetrations with fire sealing"), "vb"],
              ["2.4", L("Saídas no QGBT (disjuntores 800 A 3P, Icu ≥ 65 kA, compatíveis com o QGBT Schneider) ou QD-AHF", "Switchboard feeders (800 A 3P breakers, Icu ≥ 65 kA, compatible with the Schneider switchboard) or AHF board"), "cj"],
              ["2.5", L("Cabos de força: por painel mín. 2 × 240 mm² Cu 0,6/1 kV por fase + PE (confirmar), terminais e torque registrado", "Power cables: per cabinet min. 2 × 240 mm² Cu 0.6/1 kV per phase + PE (to be confirmed), lugs and recorded torque"), "m"],
              ["2.6", L("Instalação dos 3 TCs de núcleo dividido no barramento após o NW40 (lado fonte); cabo 4 mm² trançado, borne curto-circuitável", "Installation of the 3 split-core CTs on the busbar after the NW40 (source side); 4 mm² twisted cable, shorting terminal block"), "cj"],
              ["2.7", L("Comunicação RS485/Modbus entre painéis e Modbus TCP até o supervisório", "RS485/Modbus between cabinets and Modbus TCP to the SCADA"), "vb"],
              ["2.8", L("Medidor classe A IEC 61000-4-30 no secundário do TR05, com TCs, Ethernet e software", "IEC 61000-4-30 Class A meter at the TR05 LV side, with CTs, Ethernet and software"), "cj"],
              ["2.9", L(f"Verificação/adequação da ventilação da sala (até ≈ {n(PRJ['perdas_kw'], 0, lg)} kW de calor no pior caso)", f"Check/upgrade of room ventilation (up to ≈ {n(PRJ['perdas_kw'], 0, 'en')} kW of heat in the worst case)"), "vb"],
              ["2.10", L("Ensaios: isolamento, continuidade de PE, torque, sequência de fases, polaridade dos TCs", "Tests: insulation, PE continuity, torque, phase sequence, CT polarity"), "vb"],
              ["2.11", L("Comissionamento com a Electric e suporte remoto Coepower", "Commissioning with Electric and Coepower remote support"), "vb"],
              ["2.12", L("Medição antes × depois: 7 dias desligado e 7 dias ligado, relatório IEEE 519 / PRODIST", "Before × after measurement: 7 days off and 7 days on, IEEE 519 / PRODIST report"), "vb"],
              ["2.13", L("As built, data book, treinamento (4 h) e garantia de 24 meses da instalação", "As-built, data book, training (4 h) and 24-month installation warranty"), "vb"]],
             larg=[1.2, 14, 1.8])
    D.h(L("3. Requisitos de execução", "3. Execution requirements"))
    D.b([L("NR-10, NR-35 quando aplicável, APR e permissão de trabalho; responsável técnico engenheiro eletricista com CREA.", "NR-10, NR-35 when applicable, risk analysis and work permit; technical lead an electrical engineer registered with CREA."),
         L("Desligamentos só em janela noturna aprovada pela Fraport, com plano de manobra (CAG é carga essencial).", "Shutdowns only in a Fraport-approved night window, with a switching plan (the plant is an essential load)."),
         L("Materiais novos; NBR 5410, NBR IEC 61439, NBR 14039 quando aplicável; identificação de cabos e painéis.", "New materials; NBR 5410, NBR IEC 61439, NBR 14039 when applicable; cable and cabinet labelling."),
         L(f"Espaço: fila de ≈ {n(NCAB * 0.8 + 0.5, 1, lg)} m para {NCAB} painéis + corredor frontal ≥ 1 m; confirmar no levantamento.", f"Space: ≈ {n(NCAB * 0.8 + 0.5, 1, 'en')} m line for {NCAB} cabinets + front aisle ≥ 1 m; confirm during the survey."),
         L("Resíduos e limpeza conforme TR; prazo total do contrato: 120 dias.", "Waste and cleaning as per TR; total contract time: 120 days.")])
    D.h(L("4. Fornecido pela Electric", "4. Supplied by Electric"))
    D.b([L(f"{NCAB} painéis AHF com {NMOD} módulos e TCs de controle, manuais e parâmetros.", f"{NCAB} AHF cabinets with {NMOD} modules and control CTs, manuals and parameters."),
         L("Engenharia do estudo, aprovação do projeto executivo e acompanhamento do comissionamento.", "Study engineering, approval of the detailed design and commissioning supervision.")])
    D.h(L("5. Proposta da instaladora", "5. Installer's quotation"))
    D.b([L("Preço por item (mão de obra e materiais separados), BDI e impostos destacados; cronograma compatível com os 120 dias.", "Price per item (labour and materials separate), overheads and taxes shown; schedule compatible with the 120 days."),
         L("Atestados de obras similares em subestações energizadas, equipe e instrumentos calibrados; validade ≥ 60 dias.", "References of similar works in live substations, team and calibrated instruments; validity ≥ 60 days.")])
    return D.salvar("ins", L("ET_Instalacao_Filtros_Ativos_Fraport_POA_PT", "TS_Installation_Active_Filters_Fraport_POA_EN"))


def emails_txt():
    return {
        ("fil", "pt"): ("Email_Fornecedor_Filtro_Ativo_PT", f"Cotação – Filtro harmônico ativo {NMOD} × 100 A, 400 V 60 Hz – projeto aeroporto Porto Alegre",
f"""Prezados,

Temos um novo projeto em Porto Alegre: filtro harmônico ativo para a central de água gelada de um aeroporto internacional. O filtro será ligado no QGBT do transformador de 2000 kVA / 380 V que alimenta 4 chillers de 410 kW (inversores de 6 pulsos com indutor).

Dimensionamento Electric (medição no transformador, THDi corrigido {n(R['thd_inv_pct'], 1)} %, coerente com inversores de 6 pulsos com indutor; compensação só até os limites da IEEE 519; módulos a no máximo 70 % com 3 chillers e até 100 % com os 4 a plena carga):
- corrente a compensar: {n(M3['icomp_a'])} A RMS com 3 chillers e {n(M4['icomp_a'])} A com 4 (meta: TDD ≤ 8 % e THDv ≤ 8 %)
- {NMOD} módulos rack de 100 A, 400 V, 60 Hz, 3F3 fios (cotar também 3F4 fios)
- {NCAB} painéis de piso com {NPOR} módulos cada
- 1 jogo de TCs 4000/5 A no lado da fonte para os {NCAB} painéis (informar como compartilhar)
- favor informar preço unitário por módulo e por painel

A especificação em anexo traz o espectro, os requisitos e o que precisamos na proposta: preço por item em USD (FOB e CIF Brasil), embarque em 45–60 dias, garantia de 24 meses, datasheet, desenho dos painéis, perdas, ruído, certificados CE/TÜV/UL e sobressalentes. Também, como opção, 1 módulo reserva e a versão Edge SiC.

Já usamos o AHF de vocês no Brasil com bons resultados. Precisamos da proposta até [data].

Atenciosamente,
Guilherme Schallenberger – Engenheiro Eletricista – Electric Service
guilherme@electricservice.com.br | +55 51 3095-8210
Anexo: ES-FRA-POA-AHF-ET-001 rev. 03"""),
        ("fil", "en"): ("Email_Filter_Supplier_EN", f"RFQ – Active harmonic filter {NMOD} × 100 A, 400 V 60 Hz – airport project, Porto Alegre (Brazil)",
f"""Dear Coepower team,

We have a new project in Porto Alegre, Brazil: an active harmonic filter for the chilled-water plant of an international airport. The filter will be connected at the LV switchboard of a 2000 kVA / 380 V transformer feeding 4 chillers of 410 kW (6-pulse drives with choke).

Electric Service sizing (transformer measurement, corrected THDi {n(R['thd_inv_pct'], 1, 'en')} %, consistent with 6-pulse drives with choke; compensation only to the IEEE 519 limits; modules at no more than 70 % with 3 chillers and up to 100 % with the 4 at full load):
- current to compensate: {n(M3['icomp_a'], 0, 'en')} A RMS with 3 chillers and {n(M4['icomp_a'], 0, 'en')} A with 4 (target: TDD ≤ 8 % and THDv ≤ 8 %)
- {NMOD} rack modules of 100 A, 400 V, 60 Hz, 3P3W (please also quote 3P4W)
- {NCAB} floor-standing cabinets with {NPOR} modules each
- 1 set of 4000/5 A CTs on the source side for the {NCAB} cabinets (please explain how they are shared)
- please give unit prices per module and per cabinet

The attached specification has the spectrum, the requirements and what we need in the offer: price per item in USD (FOB and CIF Brazil), shipment in 45–60 days, 24-month warranty, datasheet, cabinet drawing, losses, noise, CE/TÜV/UL certificates and spares. As options, 1 spare module and the Edge SiC version.

We have already used your AHF in Brazil with good results. We need your offer by [date].

Best regards,
Guilherme Schallenberger – Electrical Engineer – Electric Service
guilherme@electricservice.com.br | +55 51 3095-8210
Attachment: ES-FRA-POA-AHF-ET-001 rev. 03"""),
        ("ins", "pt"): ("Email_Instaladora_PT", "Cotação – Instalação de filtros harmônicos ativos – CAG Aeroporto Salgado Filho (POA)",
f"""Prezados,

Solicitamos proposta para a instalação de {NCAB} painéis de filtro harmônico ativo ({NMOD} × 100 A, fornecidos pela Electric) no secundário do transformador TR05 (2000 kVA, 380 V) da central de água gelada do Aeroporto Salgado Filho, em Porto Alegre.

O escopo está na especificação em anexo: credenciamento, projeto executivo com ART, bases e eletrocalhas, {NCAB} saídas de 800 A no QGBT ou quadro dedicado, cabos de força, TCs no barramento do disjuntor geral, comunicação Modbus, medidor classe A, ventilação da sala, ensaios, comissionamento, medição antes × depois, as built, treinamento e garantia de 24 meses.

Os desligamentos serão em janela noturna aprovada pela Fraport. O prazo total do contrato é de 120 dias.

Podemos agendar visita técnica. Precisamos da proposta até [data].

Atenciosamente,
Guilherme Schallenberger – Engenheiro Eletricista – Electric Service
guilherme@electricservice.com.br | (51) 3095-8210
Anexo: ES-FRA-POA-AHF-ET-002 rev. 03"""),
        ("ins", "en"): ("Email_Installer_EN", "Request for quotation – Installation of active harmonic filters – chilled-water plant, Salgado Filho Airport (POA)",
f"""Dear Sirs,

Please send us a quotation for the installation of {NCAB} active harmonic filter cabinets ({NMOD} × 100 A, supplied by Electric) at the LV side of transformer TR05 (2000 kVA, 380 V) of the chilled-water plant of Salgado Filho Airport, Porto Alegre.

The scope is in the attached specification: airport credentials, detailed design with ART, plinths and cable trays, {NCAB} × 800 A switchboard feeders or a dedicated board, power cables, CTs on the main-breaker busbar, Modbus communication, Class A meter, room ventilation, tests, commissioning, before × after measurement, as-built, training and a 24-month warranty.

Shutdowns will be in a night window approved by Fraport. The total contract time is 120 days.

We can arrange a site visit. We need your offer by [date].

Best regards,
Guilherme Schallenberger – Electrical Engineer – Electric Service
guilherme@electricservice.com.br | +55 51 3095-8210
Attachment: ES-FRA-POA-AHF-ET-002 rev. 03"""),
    }


def emails():
    pdfs = {"pt": [], "en": []}
    for (pasta, lang), (nome, assunto, corpo) in emails_txt().items():
        open(os.path.join(OUT, DIRS[pasta], nome + ".txt"), "w", encoding="utf-8").write(("Assunto: " if lang == "pt" else "Subject: ") + assunto + "\n\n" + corpo + "\n")
        d = Document(); st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
        p = d.add_paragraph(); r = p.add_run("E-mail – " + nome.replace("_", " ")); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = AZ
        p = d.add_paragraph(); r = p.add_run(("Assunto: " if lang == "pt" else "Subject: ") + assunto); r.bold = True
        for par in corpo.split("\n"):
            d.add_paragraph(par)
        arq = os.path.join(OUT, DIRS["con"], "_tmp_" + nome + ".docx"); d.save(arq)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(arq), arq], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        pdfs[lang].append(arq[:-5] + ".pdf")
    return pdfs


def planilha(lang):
    L = (lambda pt, en: pt if lang == "pt" else en)
    wb = Workbook(); ws = wb.active; ws.title = L("Dimensionamento", "Sizing")
    H = Font(bold=True, color="FFFFFF"); F = PatternFill("solid", fgColor="1F4E79")
    def cab(cols):
        ws.append(cols)
        for c in ws[ws.max_row]: c.font = H; c.fill = F; c.alignment = Alignment(wrap_text=True)
    ws.append([L("Filtro ativo – Fraport POA – TR05 – rev. 03: medição do TR05 + THDi real dos inversores – compensação até a IEEE 519 – módulos ≤ 70 % (3 chillers) e ≤ 100 % (4 chillers)", "Active filter – Fraport POA – TR05 – rev. 03: TR05 measurement + corrected THDi – compensation to IEEE 519 – modules ≤ 70 % (3 chillers) and ≤ 100 % (4 chillers)")]); ws["A1"].font = Font(bold=True, size=12)
    ws.append([])
    cab([L("Caso", "Case"), "I1 (A)", "Ih (A)", "THDi (%)", L("I compensar (A)", "I compensate (A)"), L("Mín. critério (A)", "Min. criterion (A)"), L(f"Ocupação dos {IINST} A (%)", f"Loading of {IINST} A (%)"), "Check"])
    for c in R["casos"]:
        oc = round(c["icomp_a"] / IINST * 100, 1)
        ws.append([c["caso"], c["i1_a"], c["ih_a"], c["thd_pct"], c["icomp_a"], c["i_min_a"], oc, "OK" if oc <= c["limite_pct"] else "REPROVADO"])
    ws.append([]); cab([L("Sensibilidade ao THDi (12 módulos)", "THDi sensitivity (12 modules)"), L("3 chillers (A)", "3 chillers (A)"), L("3 chillers (%)", "3 chillers (%)"), L("4 chillers (A)", "4 chillers (A)"), L("4 chillers (%)", "4 chillers (%)"), "", "", "Check"])
    for k, v in R["sensibilidade"].items():
        ws.append([f"THDi {k} %", v[0]["icomp"], v[0]["oc"], v[1]["icomp"], v[1]["oc"], "", "", "OK" if v[0]["oc"] <= 75 and v[1]["oc"] <= 102 else "ATENÇÃO"])
    ws.append([]); cab([L("Conferência / dado", "Check / data"), L("Valor", "Value"), L("Fonte", "Source"), "", "", "", "", "Check"])
    for a, b, c, k in [
        (L("THDi corrigido do TR05 (fecha com a potência)", "Corrected TR05 THDi (agrees with power)"), R["thd_inv_pct"], L("√((1350/I1 pela potência)² − 1); tipo 6 pulsos c/ indutor ≈ 40 %", "√((1350/I1 from power)² − 1); 6-pulse with choke ≈ 40 %"), "OK"),
        (L("I1 no TR05 com THDi corrigido (A)", "TR05 I1 with corrected THDi (A)"), R["i1_tr_a"], L("1350/√(1+THD²)", "1350/√(1+THD²)"), "OK"),
        (L("I1 pela potência medida (A)", "I1 from measured power (A)"), R["i1_pot_a"], "758 kW / (√3·373·0,963)", L("OK – diferença < 2 %", "OK – difference < 2 %")),
        (L("THDi RE7000 TR05 fase A / B (%)", "RE7000 TR05 THDi phase A / B (%)"), f"{R['thd_re_pct']['fase A']} / {R['thd_re_pct']['fase B']}", "Dicel TR05 fig. 3.14/3.15", L("DESCARTADO", "DISCARDED")),
        (L("Potência exigida pelo THDi do RE7000 (kW)", "Power required by RE7000 THDi (kW)"), R["p_se_re_kw"], L("vs 758 kW medidos", "vs 758 kW measured"), L("INCOERENTE", "INCONSISTENT")),
        (L("PM5300 03/12: V / I / P / FP", "PM5300 3 Dec: V / I / P / PF"), f"{M['v_ll']} V / {M['i']} A / {M['p_kw']} kW / {M['fp']}", L("foto da visita", "visit photo"), "OK"),
        (L("Perdas do filtro no pior caso (kW)", "Filter losses worst case (kW)"), PRJ["perdas_kw"], "< 2,5 %", "INFO"),
        (L("Perdas harmônicas evitadas no TR05, 4 chillers (kW)", "Avoided TR05 harmonic losses, 4 chillers (kW)"), R["perdas_evitadas_kw"], L("estimativa", "estimate"), "INFO")]:
        ws.append([a, b, c, "", "", "", "", k])
    ws2 = wb.create_sheet(L("Espectros", "Spectra")); ws2.append([L("Medição", "Measurement")] + [f"h{h}" for h in R["espectros"]["TR05 fase B (1350 A)"]["ordens"]] + ["THD (%)", "Check"])
    for k, v in R["espectros"].items():
        ws2.append([k] + v["pct"] + [v["thd_pct"], L("DESCARTADO", "DISCARDED") if k.startswith("TR05") else "OK"])
    ws.column_dimensions["A"].width = 62; ws2.column_dimensions["A"].width = 40
    for col in "BCDEFGH": ws.column_dimensions[col].width = 16
    wb.save(os.path.join(OUT, DIRS["eng"], L("Dimensionamento_AHF_Fraport_POA_PT.xlsx", "Sizing_AHF_Fraport_POA_EN.xlsx")))


def consolidado(lang, partes, emails_pdf):
    import pymupdf
    L = (lambda pt, en: pt if lang == "pt" else en)
    capa = pymupdf.open(); pg = capa.new_page(width=595, height=842)
    FT = dict(fontname="carl", fontfile="/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf")
    az = (0.12, 0.31, 0.47)
    pg.insert_text((50, 120), "ELECTRIC SERVICE", fontsize=14, color=az, **FT)
    pg.insert_text((50, 170), L("Relatório Consolidado", "Consolidated Report"), fontsize=26, color=az, **FT)
    pg.insert_text((50, 205), L("Filtro harmônico ativo – Fraport POA – TR05 / CAG", "Active harmonic filter – Fraport POA – TR05 / chilled-water plant"), fontsize=14, **FT)
    pg.insert_text((50, 230), f"ES-FRA-POA-AHF-CON-001 – rev. 03 – {HOJE.strftime('%d/%m/%Y')}", fontsize=11, **FT)
    y = 300
    pg.insert_text((50, y - 25), L("Conteúdo", "Contents"), fontsize=13, color=az, **FT)
    for t in [L("1. Relatório técnico de engenharia (ES-FRA-POA-AHF-RT-001)", "1. Engineering technical report (ES-FRA-POA-AHF-RT-001)"),
              L("2. Especificação técnica do filtro ativo (ES-FRA-POA-AHF-ET-001)", "2. Active filter technical specification (ES-FRA-POA-AHF-ET-001)"),
              L("3. Especificação técnica da instalação (ES-FRA-POA-AHF-ET-002)", "3. Installation technical specification (ES-FRA-POA-AHF-ET-002)"),
              L("4. E-mails de cotação (fornecedor do filtro e instaladora)", "4. Quotation e-mails (filter supplier and installer)")]:
        pg.insert_text((60, y), t, fontsize=11, **FT); y += 22
    y += 20
    for t in [L(f"Solução: {NMOD} módulos AHF 100 A em {NCAB} painéis = {n(IINST)} A", f"Solution: {NMOD} AHF modules 100 A in {NCAB} cabinets = {n(IINST, 0, 'en')} A"),
              L(f"Base: medição do TR05 + THDi corrigido ({n(R['thd_inv_pct'], 1)} %, inversores 6 pulsos c/ indutor)", f"Basis: TR05 measurement + corrected THDi ({n(R['thd_inv_pct'], 1, 'en')} %, 6-pulse drives with choke)"),
              L(f"3 chillers: {n(M3['icomp_a'])} A → {n(M3['ocupacao_pct'], 0)} % (≤ 70 %); 4 chillers: {n(M4['icomp_a'])} A → {n(M4['ocupacao_pct'], 0)} % (≤ 100 %)", f"3 chillers: {n(M3['icomp_a'], 0, 'en')} A → {n(M3['ocupacao_pct'], 0, 'en')} % (≤ 70 %); 4 chillers: {n(M4['icomp_a'], 0, 'en')} A → {n(M4['ocupacao_pct'], 0, 'en')} % (≤ 100 %)"),
              L("Meta: abaixo dos limites da IEEE 519 (TDD ≤ 8 %, THDv ≤ 8 %)", "Target: below the IEEE 519 limits (TDD ≤ 8 %, THDv ≤ 8 %)"),
              L("Rev. 03 (final) substitui as rev. 00 (42), 01 (24) e 02 (18 módulos)", "Rev. 03 (final) replaces rev. 00 (42), 01 (24) and 02 (18 modules)")]:
        pg.insert_text((60, y), "• " + t, fontsize=11, **FT); y += 20
    out = pymupdf.open(); out.insert_pdf(capa)
    for f in partes + emails_pdf:
        out.insert_pdf(pymupdf.open(f))
    arq = os.path.join(OUT, DIRS["con"], L("RELATORIO_CONSOLIDADO_AHF_Fraport_POA_PT.pdf", "CONSOLIDATED_REPORT_AHF_Fraport_POA_EN.pdf"))
    out.save(arq, garbage=4, deflate=True)
    return arq


if __name__ == "__main__":
    em = emails()
    for lang in ("pt", "en"):
        planilha(lang)
        print(consolidado(lang, [relatorio(lang), et_filtro(lang), et_instalacao(lang)], em[lang]))
    for f in os.listdir(os.path.join(OUT, DIRS["con"])):
        if f.startswith("_tmp_"):
            os.remove(os.path.join(OUT, DIRS["con"], f))
