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
P = R["premissas"]; A, W1, W2 = R["casos"]; PRJ = R["projeto"]; M = R["medidor"]; OC = R["ocupacao_pct"]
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
                     [L("Documento", "Document"), codigo], [L("Revisão / data", "Revision / date"), f"00 – {HOJE.strftime('%d/%m/%Y')}"],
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


def tab_medicoes(D):
    L = D.L; lg = D.lang
    linhas = [[L("Ponto", "Point"), L("I máx (A)", "I max (A)"), L("I média (A)", "I avg (A)"), L("P máx (kW)", "P max (kW)"),
               L("FP médio", "Avg PF"), L("THDv máx (%)", "Max THDv (%)"), L("THDi máx (%)", "Max THDi (%)"), L("Deseq. I (%)", "I unbal. (%)")]]
    for m in MED:
        linhas.append([m[0], n(m[1], 0, lg), n(m[2], 0, lg), n(m[3], 1, lg), n(m[4], 3, lg), n(m[5], 2, lg), n(m[6], 2, lg), n(m[7], 2, lg)])
    D.tabela(linhas, tam=8.5)


def tab_casos(D):
    L = D.L; lg = D.lang
    linhas = [[L("Caso", "Case"), L("Ih antes (A)", "Ih before (A)"), L("I a compensar (A)", "I to compensate (A)"),
               L("Mín. instalado – 50 % (A)", "Min. installed – 50 % (A)"), L("Módulos 100 A", "100 A modules"), L("Ocupação no projeto", "Loading of the design"), "Check"]]
    nomes = [L("A – típico: 3 chillers × THDi 52 % (informativo)", "A – typical: 3 chillers × THDi 52 % (information)"),
             L("W1 – 4 chillers plena carga × THDi máx. chiller 67,5 %", "W1 – 4 chillers full load × max chiller THDi 67.5 %"),
             L("W2 – 4 chillers plena carga × THDi máx. TR05 107,4 % (PIOR DOS PIORES = PROJETO)", "W2 – 4 chillers full load × max TR05 THDi 107.4 % (WORST OF WORST = DESIGN)")]
    for nm, c in zip(nomes, R["casos"]):
        oc = c["icomp_a"] / PRJ["i_instalada_a"] * 100
        linhas.append([nm, n(c["ih_a"], 0, lg), n(c["icomp_a"], 0, lg), n(c["i_instalada_min_a"], 0, lg), c["modulos_total"],
                       f"{n(oc, 1, lg)} %", "OK" if oc <= 50 else L("REPROVADO", "FAIL")])
    D.tabela(linhas, larg=[6.2, 1.8, 2.0, 2.4, 1.6, 2.0, 1.2], tam=8.5)


# ======================================================================= RELATÓRIO
def relatorio(lang):
    D = Doc(lang, "ES-FRA-POA-AHF-RT-001", "Relatório Técnico de Engenharia" if lang == "pt" else "Engineering Technical Report",
            "Filtro harmônico ativo (AHF) no secundário do TR05 – CAG / chillers" if lang == "pt" else "Active harmonic filter (AHF) at the TR05 LV side – chilled-water plant / chillers")
    L = D.L; lg = lang
    D.h(L("1. Resumo para decisão", "1. Executive summary"))
    D.b([
        (L("O que a Fraport pede: ", "What Fraport asks for: "), L("filtro harmônico ATIVO no secundário do transformador TR05 (2000 kVA, 380 V) que alimenta os 4 chillers da CAG, com estudo, projeto, fornecimento, instalação, comissionamento, sistema de medição classe A e garantia de 24 meses (TR set/2026).",
                                                                   "an ACTIVE harmonic filter at the LV side of transformer TR05 (2000 kVA, 380 V) feeding the 4 chillers of the chilled-water plant, with study, design, supply, installation, commissioning, Class A metering and a 24-month warranty (Terms of Reference, Sep/2026).")),
        (L("Critério de projeto: ", "Design criterion: "), L("os módulos trabalham com 50 % de folga no PIOR DOS PIORES casos de carga e distorção (4 chillers a plena carga com a maior distorção já medida).",
                                                             "the modules run with 50 % margin in the WORST OF THE WORST load and distortion case (4 chillers at full load with the highest distortion ever measured).")),
        (L("Resultado: ", "Result: "), L(f"42 módulos Coepower de 100 A / 400 V em 7 painéis de 6 módulos = 4.200 A instalados. No pior caso o filtro injeta {n(PRJ['icomp_a'], 0, lg)} A ({n(PRJ['carga_real_pct'], 1, lg)} % da capacidade). Na operação típica (3 chillers) a ocupação é de {n(OC[A['caso']], 0, lg)} % e hoje (2 chillers) cerca de {n(list(OC.values())[-1], 0, lg)} %.",
                                         f"42 Coepower modules of 100 A / 400 V in 7 cabinets of 6 modules = 4,200 A installed. In the worst case the filter injects {n(PRJ['icomp_a'], 0, lg)} A ({n(PRJ['carga_real_pct'], 1, lg)} % of rating). In typical operation (3 chillers) the loading is {n(OC[A['caso']], 0, lg)} % and today (2 chillers) about {n(list(OC.values())[-1], 0, lg)} %.")),
        (L("Desempenho esperado: ", "Expected performance: "), L("THDi no secundário do TR05 ≤ 5 % e THDv ≤ 3 % (hoje até 6,9 %).", "THDi at the TR05 LV side ≤ 5 % and THDv ≤ 3 % (today up to 6.9 %).")),
        (L("Atenção 1 – medição do TR05: ", "Caution 1 – TR05 measurement: "), L(f"o THDi de 76–107 % do relatório do TR05 não fecha com a potência medida no mesmo ponto (THDi coerente ≈ {n(R['thd_coerente_com_potencia_pct'], 0, lg)} %) nem com o medidor do disjuntor geral fotografado em 03/12 (THDi ≈ 30–37 %). Por exigência de projeto o valor foi usado assim mesmo; a medição complementar própria pode reduzir o filtro para cerca de 20 módulos (ver 4.1).",
                                                                               f"the 76–107 % THDi in the TR05 report does not match the power measured at the same point (consistent THDi ≈ {n(R['thd_coerente_com_potencia_pct'], 0, lg)} %) nor the main-breaker meter photographed on 03/12 (THDi ≈ 30–37 %). As a design requirement it was used anyway; our own complementary measurement may reduce the filter to about 20 modules (see 4.1).")),
        (L("Atenção 2 – energia: ", "Caution 2 – energy: "), L("a redução de consumo é pequena: as perdas harmônicas evitadas no trafo (≈ 11 kW com 3 chillers) são da mesma ordem das perdas do próprio filtro. O ganho real é técnico (aquecimento, vida útil, tensão limpa, folga do trafo), não de conta de energia – a estimativa de R$ 13,7 mil/mês do relatório de medição não se confirma.",
                                                                 "the energy saving is small: the harmonic losses avoided in the transformer (≈ 11 kW with 3 chillers) are of the same order as the filter's own losses. The real gain is technical (heating, equipment life, clean voltage, transformer headroom), not on the energy bill – the BRL 13.7k/month estimate of the measurement report is not confirmed.")),
    ])
    D.h(L("2. Documentos de base", "2. Input documents"))
    D.b([L("Termo de Referência Fraport – Filtros Harmônicos Ativos Fortaleza e Porto Alegre, rev. 00, 11/09/2026, e RFQ simplificada (planilha de preços, dados técnicos, marcos).",
           "Fraport Terms of Reference – Active Harmonic Filters, Fortaleza and Porto Alegre, rev. 00, 11 Sep 2026, and simplified RFQ (price sheet, technical data, milestones)."),
         L("Relatórios de qualidade de energia Dicel Engenharia (analisador Embrasul RE7000, registro de 1 min): TR05 SE KF-1 (09–10/12/2025), Chillers 01 a 04 (01–09/12/2025) e SE 69 kV (01–08/12/2025).",
           "Dicel Engenharia power-quality reports (Embrasul RE7000 analyser, 1-min logging): TR05 SE KF-1 (9–10 Dec 2025), Chillers 01 to 04 (1–9 Dec 2025) and 69 kV substation (1–8 Dec 2025)."),
         L("Visita técnica Electric em 03/12/2026: fotos do QGBT, do disjuntor geral, do medidor PM5300, dos chillers e do supervisório.",
           "Electric site visit on 3 Dec 2026: photos of the LV switchboard, main breaker, PM5300 meter, chillers and SCADA."),
         L("Documentação Coepower (manual APF, dimensões dos módulos, site do fabricante) e testes de campo da Electric com AHF Coepower 150 A (Ecoplan, 2025).",
           "Coepower documentation (APF manual, module dimensions, manufacturer website) and Electric field tests with a Coepower 150 A AHF (Ecoplan, 2025).")])
    D.h(L("3. A instalação", "3. The installation"))
    D.p(L(f"O TR05 (2000 kVA, corrente nominal {n(P['i_tr_n'], 0, lg)} A em 380 V) alimenta o QGBT da CAG pelo disjuntor geral Schneider Masterpact NW40 H1 (4000 A, 65 kA). Do barramento saem os 4 chillers Carrier centrífugos de 410 kW; cada chiller é acionado por 2 inversores Vacon NXP em paralelo (retificador de 6 pulsos com indutor no barramento CC). O supervisório mostrou em 03/12 dois chillers em operação; a operação normal é de 2 a 3 chillers, com 1 reserva.",
          f"TR05 (2000 kVA, rated current {n(P['i_tr_n'], 0, lg)} A at 380 V) feeds the chilled-water plant LV switchboard through a Schneider Masterpact NW40 H1 main breaker (4000 A, 65 kA). The busbar feeds 4 Carrier centrifugal chillers of 410 kW; each chiller is driven by 2 Vacon NXP drives in parallel (6-pulse rectifier with DC-link choke). On 3 Dec the SCADA showed two chillers running; normal operation is 2 to 3 chillers, with 1 standby."))
    D.fotos([f"{FIG}/foto_disjuntor.jpg", f"{FIG}/foto_inversores.jpg", f"{FIG}/foto_reserva.jpg"],
            [L("Disjuntor geral NW40", "NW40 main breaker"), L("Inversores Vacon NXP do chiller", "Chiller Vacon NXP drives"), L("Compartimento reserva no QGBT", "Spare compartment in the switchboard")])
    D.h(L("4. O que as medições mostram", "4. What the measurements show"))
    tab_medicoes(D)
    D.fig(f"{FIG}/espectro_{lang}.png", L("Figura 1 – Espectros lidos dos gráficos de barras dos relatórios (corrente máxima). A 5ª harmônica domina, típico de retificador de 6 pulsos.",
                                         "Figure 1 – Spectra read from the bar charts of the reports (maximum current). The 5th harmonic dominates, typical of a 6-pulse rectifier."))
    D.b([
        (L("Distorção de corrente: ", "Current distortion: "), L("cada chiller tem THDi de 44–52 % na corrente máxima (até 67,5 % em carga parcial). É o normal para inversor de 6 pulsos com indutor CC.", "each chiller has 44–52 % THDi at maximum current (up to 67.5 % at partial load). This is normal for a 6-pulse drive with DC choke.")),
        (L("Distorção de tensão: ", "Voltage distortion: "), L("THDv até 6,9 % no QGBT. A IEEE 519-2022 limita 8 % para tensões ≤ 1 kV e o PRODIST Módulo 8 limita 10 % (DTT95 %): está dentro, mas alto – o relatório de medição comparou com 5 %, critério antigo.", "THDv up to 6.9 % at the switchboard. IEEE 519-2022 limits 8 % for voltages ≤ 1 kV and PRODIST Module 8 limits 10 % (DTT95 %): within limits but high – the measurement report compared it with 5 %, an older criterion.")),
        (L("Coerência do TR05: ", "TR05 consistency: "), L(f"com 758 kW, FP 0,963 e 373 V, a fundamental é ≈ {n(R['i1_pela_potencia_a'], 0, lg)} A; com 1350 A eficazes isso dá THDi ≈ {n(R['thd_coerente_com_potencia_pct'], 0, lg)} %, e não 76–107 %.", f"with 758 kW, PF 0.963 and 373 V the fundamental is ≈ {n(R['i1_pela_potencia_a'], 0, lg)} A; with 1350 A RMS this gives THDi ≈ {n(R['thd_coerente_com_potencia_pct'], 0, lg)} %, not 76–107 %.")),
        (L("Medidor do disjuntor geral (03/12, 10:32): ", "Main-breaker meter (3 Dec, 10:32): "), L(f"{n(M['v_fn'], 2, lg)} V fase-neutro ({n(M['v_ll'], 0, lg)} V entre fases – o TAP provavelmente já foi ajustado), {n(M['i'], 1, lg)} A, {n(M['p_kw'], 1, lg)} kW → FP real {n(M['fp'], 3, lg)} → THDi ≈ 30–37 % com 2 chillers a 62–67 %.",
                                                                                                    f"{n(M['v_fn'], 2, lg)} V phase-neutral ({n(M['v_ll'], 0, lg)} V phase-phase – the tap has probably been changed), {n(M['i'], 1, lg)} A, {n(M['p_kw'], 1, lg)} kW → true PF {n(M['fp'], 3, lg)} → THDi ≈ 30–37 % with 2 chillers at 62–67 %.")),
        (L("Fase B: ", "Phase B: "), L("em todas as medições a fase B tem 75–190 A a mais. Com cargas trifásicas equilibradas isso indica carga monofásica na fase B ou problema no TC/alicate da medição – conferir na medição complementar. O filtro ativo também corrige desequilíbrio, se necessário.", "in all measurements phase B carries 75–190 A more. With balanced three-phase loads this points to a single-phase load on phase B or a CT/clamp issue in the measurement – check in the complementary measurement. The active filter can also correct unbalance if needed.")),
        (L("SE 69 kV (ponto de conexão): ", "69 kV substation (point of connection): "), L("THDv 0,85 % e THDi máx. 13,1 % (5ª = 9,8 %): a CAG é a principal fonte de harmônicas do aeroporto.", "THDv 0.85 % and max THDi 13.1 % (5th = 9.8 %): the chilled-water plant is the main harmonic source of the airport.")),
    ])
    D.h(L("4.1 Medição × medidor de hoje × carga instalada", "4.1 Measurement × today's meter × installed load"), 2)
    D.p(L("Corrente eficaz, potência ativa e THDi precisam fechar entre si: S = √3·V·Irms e FP real = P/S. Com cosφ de 0,97–1,00, o THDi máximo possível é √((cosφ/FP)² − 1).",
          "RMS current, active power and THDi must agree: S = √3·V·Irms and true PF = P/S. With cosφ of 0.97–1.00, the maximum possible THDi is √((cosφ/PF)² − 1)."))
    D.tabela([[L("Fonte / condição", "Source / condition"), L("Irms (A)", "Irms (A)"), "P (kW)", "√3·V·I (kVA)", L("FP real", "True PF"), L("THDi possível", "Possible THDi"), L("THDi informado", "Reported THDi"), L("Coerente?", "Consistent?")],
              [L("Dicel TR05 – máximos (2 chillers)", "Dicel TR05 – maxima (2 chillers)"), "1.230" if lg == "pt" else "1,230", "758", "795", n(0.954, 3, lg), "19–32 %", "76–107 %", L("NÃO", "NO")],
              [L("Dicel TR05 – médias", "Dicel TR05 – averages"), "1.012" if lg == "pt" else "1,012", "632", "654", n(0.966, 3, lg), "9–27 %", "58–78 %", L("NÃO", "NO")],
              [L("Dicel Chiller 01 – máximos", "Dicel Chiller 01 – maxima"), "722", "408", "467", n(0.874, 3, lg), "48–56 %", "44–60 %", L("sim", "yes")],
              [L("Dicel Chillers 01/02/04 – médias", "Dicel Chillers 01/02/04 – averages"), "519–552", "344–363", "335–357", "> 1", "–", "–", L("NÃO (FP > 1 é impossível)", "NO (PF > 1 is impossible)")],
              [L("Medidor PM5300 do disjuntor geral – foto 03/12 10:32 (2 chillers a 62–67 %)", "PM5300 main-breaker meter – photo 3 Dec 10:32 (2 chillers at 62–67 %)"), "737", "470", "512", n(M["fp"], 3, lg), "30–43 %", "–", L("referência", "reference")],
              [L("Carga instalada (placa)", "Installed load (nameplate)"), L("660 por chiller", "660 per chiller"), L("4 × 410", "4 × 410"), "–", "–", L("35–45 % típico 6 pulsos c/ indutor", "35–45 % typical 6-pulse with choke"), "–", "–"]],
             larg=[5.0, 1.6, 1.4, 1.7, 1.4, 2.4, 1.8, 1.9], tam=8)
    D.p(L("Conclusão: as potências e correntes do relatório do TR05 indicam THDi de no máximo 20–30 %, e o medidor fixo da CAG (mais confiável) indica 30–37 % com carga parcial. Os THDi de 58–107 % dos gráficos não fecham com as próprias potências do relatório, e as médias dos chillers dão FP maior que 1. A medição existente NÃO é suficiente para dimensionar: é preciso uma medição complementar própria. Se ela confirmar THDi ≈ 40 % a plena carga, o critério de 50 % no pior caso (4 chillers) leva a cerca de 20 módulos (4 painéis), e não 42.",
          "Conclusion: the powers and currents in the TR05 report indicate a THDi of at most 20–30 %, and the plant's fixed meter (more reliable) indicates 30–37 % at partial load. The 58–107 % THDi values in the graphs do not agree with the report's own powers, and the chiller averages give PF above 1. The existing measurement is NOT sufficient for sizing: our own complementary measurement is needed. If it confirms THDi ≈ 40 % at full load, the 50 % criterion in the worst case (4 chillers) leads to about 20 modules (4 cabinets), not 42."), bold=True)
    D.p(L("Dados a coletar: (1) analisador classe A da Electric no secundário do TR05 por 7 dias, harmônicas até a 50ª, com 3 chillers por algumas horas e, se a Fraport permitir, 4 chillers por 30 min; (2) um chiller isolado a 25/50/75/100 % de carga (curva THDi × carga); (3) telas de THD e harmônicas do PM5300 e histórico do supervisório; (4) placas dos chillers Carrier e código dos inversores Vacon NXP; (5) conferência do TC/alicate da fase B e das demais cargas do TR05.",
          "Data to collect: (1) Electric Class A analyser at the TR05 LV side for 7 days, harmonics up to the 50th, with 3 chillers for some hours and, if Fraport allows, 4 chillers for 30 min; (2) one chiller alone at 25/50/75/100 % load (THDi × load curve); (3) PM5300 THD and harmonic screens and SCADA history; (4) Carrier chiller nameplates and Vacon NXP type codes; (5) check of the phase-B CT/clamp and of the other TR05 loads."))
    D.h(L("5. Como funciona o filtro ativo", "5. How the active filter works"))
    D.p(L("O filtro ativo é um inversor IGBT ligado em paralelo com a carga. Três TCs no lado da fonte (logo após o disjuntor geral) medem a corrente total; o controle calcula, a cada ciclo, a parcela harmônica e o inversor injeta uma corrente igual e oposta (chaveamento de 20 kHz, resposta < 10 ms). O transformador passa a fornecer só a fundamental. Como é modular, a capacidade é a soma dos módulos e a corrente é dividida entre eles. Ao contrário do filtro passivo, não cria ressonância com a rede e não sobrecarrega se a distorção aumentar: limita-se à corrente nominal.",
          "The active filter is an IGBT inverter connected in parallel with the load. Three CTs on the source side (just after the main breaker) measure the total current; every cycle the controller computes the harmonic part and the inverter injects an equal and opposite current (20 kHz switching, response < 10 ms). The transformer then supplies only the fundamental. Being modular, its capacity is the sum of the modules and the current is shared between them. Unlike a passive filter it does not create resonance with the network and does not overload if distortion grows: it limits itself to its rated current."))
    D.fig(f"{FIG}/unifilar_{lang}.png", L("Figura 2 – Unifilar simplificado da solução.", "Figure 2 – Simplified single-line diagram of the solution."))
    D.h(L("6. Dimensionamento passo a passo", "6. Step-by-step sizing"))
    D.b([
        L(f"Corrente fundamental de um chiller a plena carga: I1 = P/(√3·V·cosφ) = 410.000/(√3·370·0,97) = {R['i1_chiller_a']} A (370 V = menor tensão medida, pior caso).",
          f"Fundamental current of one chiller at full load: I1 = P/(√3·V·cosφ) = 410,000/(√3·370·0.97) = {R['i1_chiller_a']} A (370 V = lowest measured voltage, worst case)."),
        L("Corrente harmônica: Ih = THDi × I1. Inversores iguais na mesma carga têm a 5ª e a 7ª em fase, por isso as correntes dos chillers foram somadas diretamente (soma aritmética, conservadora).",
          "Harmonic current: Ih = THDi × I1. Identical drives at the same load have the 5th and 7th in phase, so the chiller currents were added directly (arithmetic sum, conservative)."),
        L(f"Corrente a compensar: Ic = Ih − 5 % × I1 (o que pode sobrar para THDi ≤ 5 %).", f"Current to compensate: Ic = Ih − 5 % × I1 (what may remain for THDi ≤ 5 %)."),
        L("Capacidade mínima: Ic / 0,50 (critério do engenheiro: 50 % de folga). Módulos = capacidade / 100 A, arredondado para painéis completos de 6 módulos.",
          "Minimum capacity: Ic / 0.50 (engineer's criterion: 50 % margin). Modules = capacity / 100 A, rounded up to full 6-module cabinets."),
        L(f"Pior dos piores (W2): 4 chillers a plena carga com a maior distorção já registrada (TR05 fase B, 107,4 %, aplicada a 1350 A e levada à plena carga): Ih = {n(W2['ih_a'], 0, lg)} A; Ic = {n(W2['icomp_a'], 0, lg)} A; mínimo {n(W2['i_instalada_min_a'], 0, lg)} A → 42 módulos (7 × 6) = 4.200 A, ocupação {n(W2['carga_real_pct'], 1, lg)} %.",
          f"Worst of the worst (W2): 4 chillers at full load with the highest distortion ever recorded (TR05 phase B, 107.4 %, applied to 1350 A and scaled to full load): Ih = {n(W2['ih_a'], 0, lg)} A; Ic = {n(W2['icomp_a'], 0, lg)} A; minimum {n(W2['i_instalada_min_a'], 0, lg)} A → 42 modules (7 × 6) = 4,200 A, loading {n(W2['carga_real_pct'], 1, lg)} %."),
    ])
    tab_casos(D)
    D.fig(f"{FIG}/casos_{lang}.png", L("Figura 3 – Corrente a compensar e capacidade instalada por caso.", "Figure 3 – Current to compensate and installed capacity per case."))
    D.h(L("7. Solução proposta", "7. Proposed solution"))
    D.tabela([[L("Item", "Item"), L("Definição", "Definition")],
              [L("Filtro", "Filter"), L("42 módulos AHF Coepower rack 100 A, 400 V ±10 %, 60 Hz, 3F3 fios (cotar também 3F4 fios)", "42 Coepower rack AHF modules 100 A, 400 V ±10 %, 60 Hz, 3-phase 3-wire (also quote 4-wire)")],
              [L("Painéis", "Cabinets"), L("7 painéis de piso com 6 módulos cada, controlador central 7\", Modbus RTU/TCP", "7 floor-standing cabinets with 6 modules each, 7\" central controller, Modbus RTU/TCP")],
              [L("TCs", "CTs"), L("3 × 4000/5 A classe 0,5, núcleo dividido, no barramento logo após o NW40 (lado fonte, a montante de todas as cargas e do filtro)", "3 × 4000/5 A class 0.5, split-core, on the busbar right after the NW40 (source side, upstream of all loads and of the filter)")],
              [L("Alimentação", "Supply"), L("7 saídas de 800 A no QGBT (gavetas reserva) ou quadro QD-AHF alimentado por saída(s) dimensionada(s) pela corrente máxima de compensação (2005 A × 1,25) – decidir no projeto executivo", "7 × 800 A feeders from the switchboard (spare compartments) or an AHF board fed by feeder(s) sized for the maximum compensation current (2005 A × 1.25) – to be decided in the detailed design")],
              [L("Cabos por painel", "Cables per cabinet"), L("mín. 2 × 240 mm² Cu 0,6/1 kV por fase + PE (confirmar pela NBR 5410)", "min. 2 × 240 mm² Cu 0.6/1 kV per phase + PE (confirm per NBR 5410)")],
              [L("Medição", "Metering"), L("Medidor classe A IEC 61000-4-30 fixo no secundário do TR05, com Ethernet, para o relatório antes × depois e os 24 meses de acompanhamento", "Fixed IEC 61000-4-30 Class A meter at the TR05 LV side, with Ethernet, for the before × after report and the 24-month monitoring")],
              [L("Calor no ambiente", "Heat in the room"), L(f"até ≈ {n(PRJ['perdas_ahf_kw'], 0, lg)} kW no pior caso; ≈ 3–15 kW em operação normal – verificar ventilação da sala", f"up to ≈ {n(PRJ['perdas_ahf_kw'], 0, lg)} kW in the worst case; ≈ 3–15 kW in normal operation – check room ventilation")]],
             larg=[3.5, 13.5])
    D.p(L(f"Folga do transformador: no pior caso, sem filtro, a corrente do TR05 chegaria a ≈ {n(R['i_tr_pior_sem_filtro_a'], 0, lg)} A ({n(R['i_tr_pior_sem_filtro_a'] / P['i_tr_n'] * 100, 0, lg)} % da nominal); com o filtro cai para ≈ {n(R['i1_4ch_a'], 0, lg)} A ({n(R['i1_4ch_a'] / P['i_tr_n'] * 100, 0, lg)} %). O filtro devolve capacidade ao trafo.",
          f"Transformer headroom: in the worst case, without filter, the TR05 current would reach ≈ {n(R['i_tr_pior_sem_filtro_a'], 0, lg)} A ({n(R['i_tr_pior_sem_filtro_a'] / P['i_tr_n'] * 100, 0, lg)} % of rated); with the filter it drops to ≈ {n(R['i1_4ch_a'], 0, lg)} A ({n(R['i1_4ch_a'] / P['i_tr_n'] * 100, 0, lg)} %). The filter gives capacity back to the transformer."))
    D.h(L("8. Resultados esperados e energia", "8. Expected results and energy"))
    D.tabela([[L("Indicador", "Indicator"), L("Hoje", "Today"), L("Com o filtro", "With the filter"), L("Limite", "Limit")],
              ["THDi TR05", L("30–52 % (até 107 % no relatório)", "30–52 % (up to 107 % in the report)"), "≤ 5 %", "IEEE 519 / TR"],
              ["THDv QGBT", L("até 6,9 %", "up to 6.9 %"), "≤ 3 %", L("8 % IEEE 519 / 10 % PRODIST", "8 % IEEE 519 / 10 % PRODIST")],
              [L("Perdas harmônicas no TR05 (3 chillers)", "Harmonic losses in TR05 (3 chillers)"), f"≈ {n(R['perdas_evitadas_trafo_kw'], 0, lg)} kW", "≈ 0", "–"],
              [L("Perdas do filtro", "Filter losses"), "–", L("≈ 3–15 kW (típico), até 33 kW", "≈ 3–15 kW (typical), up to 33 kW"), L("< 2,5 %", "< 2.5 %")]],
             larg=[5, 4.5, 3.5, 4])
    D.p(L("Conclusão sobre energia: o balanço líquido fica próximo de zero. Na proposta à Fraport a redução de consumo deve ser informada como pequena e a verificação feita pelo medidor classe A (linha de base de 7 dias com filtro desligado × 7 dias ligado, normalizada pela carga térmica).",
          "Energy conclusion: the net balance is close to zero. In the proposal to Fraport the consumption reduction must be stated as small and verified with the Class A meter (7-day baseline with the filter off × 7 days on, normalised by cooling load)."))
    D.h(L("9. Riscos, pendências e próximos passos", "9. Risks, open points and next steps"))
    D.b([L("Medição complementar própria (exigida pelo TR) no TR05 com 3 chillers, 7 dias, analisador classe A – confirmar entre cerca de 20 e 42 módulos antes do pedido.", "Own complementary measurement (required by the TR) at TR05 with 3 chillers, 7 days, Class A analyser – confirm between about 20 and 42 modules before ordering."),
         L("Investigar a corrente extra da fase B.", "Investigate the extra phase-B current."),
         L("Confirmar com a Fraport a tensão primária e a impedância do TR05, a existência de banco de capacitores no QGBT e as gavetas reserva disponíveis.", "Confirm with Fraport the TR05 primary voltage and impedance, whether there is a capacitor bank on the switchboard, and the available spare compartments."),
         L("Espaço para 7 painéis (≈ 6 m de fila + 1 m de corredor frontal) e ventilação da sala.", "Space for 7 cabinets (≈ 6 m line + 1 m front aisle) and room ventilation."),
         L("Coepower: garantia padrão de 1 ano – exigir 24 meses; confirmar nº máximo de módulos por controlador e o compartilhamento de TCs entre 7 painéis; prazo de embarque compatível com os 120 dias.", "Coepower: standard warranty 1 year – require 24 months; confirm the maximum modules per controller and CT sharing between 7 cabinets; shipping time compatible with the 120 days."),
         L("Janela de desligamento do TR05 para instalar os TCs e as saídas (noturno, com a CAG parada ou em operação mínima).", "TR05 shutdown window to install the CTs and feeders (at night, with the chilled-water plant stopped or at minimum).")])
    D.h(L("10. Alternativa para reduzir custo (híbrida)", "10. Cost-reduction alternative (hybrid)"))
    D.p(L("O TR aceita solução híbrida com componente ativo. Reatores de linha de 3 % na entrada de cada chiller reduzem o THDi de cada um de ≈ 50 % para ≈ 35 %, o que diminui o filtro ativo em cerca de 30 % (≈ 30 módulos no pior caso). Pode ser oferecida como opção à Fraport.",
          "The TR accepts a hybrid solution with an active component. 3 % line reactors at the input of each chiller reduce each THDi from ≈ 50 % to ≈ 35 %, which cuts the active filter by about 30 % (≈ 30 modules in the worst case). It can be offered to Fraport as an option."))
    D.h(L("11. Conclusão", "11. Conclusion"))
    D.p(L("A solução técnica é um filtro ativo de 4.200 A (42 × 100 A, 7 painéis) em derivação no secundário do TR05, com TCs no lado da fonte. Ele atende ao TR, à IEEE 519 e ao PRODIST com 50 % de folga no pior caso exigido. O principal ponto em aberto é a validade da medição do TR05, que pode reduzir a solução para cerca de 20 módulos (4 painéis) – por isso a medição complementar deve vir antes do pedido de compra.",
          "The technical solution is a 4,200 A active filter (42 × 100 A, 7 cabinets) in shunt at the TR05 LV side, with CTs on the source side. It meets the TR, IEEE 519 and PRODIST with 50 % margin in the required worst case. The main open point is the validity of the TR05 measurement, which may reduce the solution to about 20 modules (4 cabinets) – so the complementary measurement must come before the purchase order."))
    return D.salvar("eng", L("Relatorio_Engenharia_AHF_Fraport_POA_PT", "Engineering_Report_AHF_Fraport_POA_EN"))


# ======================================================================= ET FILTRO
def et_filtro(lang):
    D = Doc(lang, "ES-FRA-POA-AHF-ET-001", "Especificação Técnica – Filtro Harmônico Ativo" if lang == "pt" else "Technical Specification – Active Harmonic Filter",
            "Fornecimento de 42 módulos 100 A em 7 painéis – TR05 Fraport POA" if lang == "pt" else "Supply of 42 × 100 A modules in 7 cabinets – TR05 Fraport POA")
    L = D.L; lg = lang
    D.h(L("1. Objeto", "1. Scope"))
    D.p(L("Fornecimento de filtro harmônico ativo (AHF) modular, montado em painéis, para compensação de correntes harmônicas no secundário do transformador TR05 (2000 kVA, 380 V, 60 Hz) da central de água gelada do Aeroporto de Porto Alegre. A instalação no local é objeto da ES-FRA-POA-AHF-ET-002.",
          "Supply of a modular active harmonic filter (AHF), cabinet-mounted, to compensate harmonic currents at the LV side of transformer TR05 (2000 kVA, 380 V, 60 Hz) of the chilled-water plant of Porto Alegre Airport. Site installation is covered by ES-FRA-POA-AHF-ET-002."))
    D.h(L("2. Fornecimento", "2. Scope of supply"))
    D.tabela([[L("Item", "Item"), L("Descrição", "Description"), L("Qtd", "Qty")],
              ["1", L("Módulo AHF rack 100 A, 400 V ±10 %, 60 Hz, 3F3 fios (cotar também 3F4 fios)", "AHF rack module 100 A, 400 V ±10 %, 60 Hz, 3P3W (also quote 3P4W)"), L("42 (*)", "42 (*)")],
              ["2", L("Painel de piso para 6 módulos, completo: barramentos, proteção por módulo (disjuntor ou fusível), ventilação, controlador central com IHM 7\", Modbus RTU/TCP, borneira de TC com curto-circuitador", "Floor-standing cabinet for 6 modules, complete: busbars, per-module protection (breaker or fuse), ventilation, central controller with 7\" HMI, Modbus RTU/TCP, CT terminal block with shorting links"), "7"],
              ["3", L("TCs de controle 4000/5 A classe 0,5, ≥ 15 VA, núcleo dividido, e meio de levar o sinal aos 7 painéis (controlador mestre ou divisor de TC)", "Control CTs 4000/5 A class 0.5, ≥ 15 VA, split-core, and the means to bring the signal to the 7 cabinets (master controller or CT splitter)"), L("1 jogo", "1 set")],
              ["4", L("Módulo reserva 100 A (opcional, preço separado)", "Spare 100 A module (optional, separate price)"), "1"],
              ["5", L("Opção: versão Edge SiC equivalente, para comparação", "Option: equivalent Edge SiC version, for comparison"), L("1 lote", "1 lot")],
              ["6", L("Suporte remoto ao comissionamento, manuais em inglês, desenhos e lista de parâmetros", "Remote commissioning support, English manuals, drawings and parameter list"), L("1 vb", "1 lot")]],
             larg=[1.2, 13.8, 2])
    D.p(L("(*) Quantidade preliminar pelo pior caso da medição existente. A quantidade final (previsão 20 a 42 módulos, 4 a 7 painéis) será confirmada após a medição complementar: informar preço unitário por módulo e por painel.",
          "(*) Preliminary quantity from the worst case of the existing measurement. The final quantity (expected 20 to 42 modules, 4 to 7 cabinets) will be confirmed after the complementary measurement: please give unit prices per module and per cabinet."), ital=True, tam=9)
    D.h(L("3. Dados do sistema", "3. System data"))
    D.tabela([[L("Parâmetro", "Parameter"), L("Valor", "Value")],
              [L("Transformador", "Transformer"), L("2000 kVA, MT/380-220 V, 60 Hz, neutro aterrado (tensão primária e Z% a confirmar)", "2000 kVA, MV/380-220 V, 60 Hz, grounded neutral (primary voltage and Z% to be confirmed)")],
              [L("Tensão medida", "Measured voltage"), L("364–382 V (dez/2025); 400 V em 03/12/2026 (TAP alterado). Projetar para 400 V +10 %", "364–382 V (Dec/2025); 400 V on 3 Dec 2026 (tap changed). Design for 400 V +10 %")],
              [L("Disjuntor geral / Icc", "Main breaker / Isc"), "Masterpact NW40 H1 4000 A – 65 kA"],
              [L("Cargas", "Loads"), L("4 chillers 410 kW, cada um com 2 inversores Vacon NXP (6 pulsos, indutor CC); bombas com inversor", "4 chillers 410 kW, each with 2 Vacon NXP drives (6-pulse, DC choke); pumps with VFDs")],
              [L("Corrente harmônica de projeto (pior caso)", "Design harmonic current (worst case)"), f"{n(W2['ih_a'], 0, lg)} A RMS; {L('compensação', 'compensation')} {n(W2['icomp_a'], 0, lg)} A"],
              [L("Critério Electric", "Electric criterion"), L("módulos a ≤ 50 % da capacidade no pior caso → 42 × 100 A", "modules at ≤ 50 % of rating in the worst case → 42 × 100 A")],
              [L("Ambiente", "Ambient"), L("sala elétrica interna, até 40 °C, altitude < 100 m, sem atmosfera agressiva", "indoor electrical room, up to 40 °C, altitude < 100 m, no aggressive atmosphere")]],
             larg=[5, 12])
    D.h(L("4. Espectro de projeto (por chiller a plena carga, % de I1 = 660 A)", "4. Design spectrum (per chiller at full load, % of I1 = 660 A)"))
    esp = R["espectros"]["Chiller (01/02/04) fase B"]
    linhas = [[L("Ordem", "Order")] + [str(h) for h, x in zip(esp["ordens"], esp["pct"]) if h in (5, 7, 11, 13, 17, 19, 23, 25)] + ["THD"]]
    linhas.append(["% I1"] + [n(x, 1, lg) for h, x in zip(esp["ordens"], esp["pct"]) if h in (5, 7, 11, 13, 17, 19, 23, 25)] + [f"{n(esp['thd_pct'], 1, lg)} %"])
    D.tabela(linhas, tam=8.5)
    D.p(L("No pior caso o THDi de projeto é 81 % (4 chillers) – o filtro deve compensar o espectro completo até a 50ª ordem.", "In the worst case the design THDi is 81 % (4 chillers) – the filter must compensate the whole spectrum up to the 50th order."))
    D.h(L("5. Requisitos técnicos", "5. Technical requirements"))
    D.b([L("Compensação da 2ª à 50ª ordem (seleção individual); taxa de filtragem ≥ 97 %; THDi no secundário do TR05 ≤ 5 % em qualquer carga.", "Compensation from 2nd to 50th order (individually selectable); filtering rate ≥ 97 %; THDi at TR05 LV ≤ 5 % at any load."),
         L("Resposta total < 10 ms; funções de reativo e equilíbrio de carga selecionáveis, com prioridade para harmônicas.", "Total response < 10 ms; reactive and load-balancing functions selectable, with priority on harmonics."),
         L("Detecção/eliminação automática de ressonância.", "Automatic resonance detection/elimination."),
         L("Perdas ≤ 2,5 % da potência nominal; informar W por módulo a 50 % e 100 %.", "Losses ≤ 2.5 % of rated power; state W per module at 50 % and 100 %."),
         L("Operação contínua a 40 °C sem redução; informar curva de redução e ruído dB(A) a 1 m.", "Continuous operation at 40 °C without derating; state the derating curve and noise dB(A) at 1 m."),
         L("Limitação automática na corrente nominal (sem desligar por sobrecarga); redundância: falha de um módulo não desliga o sistema.", "Automatic limitation at rated current (no overload trip); redundancy: failure of one module does not stop the system."),
         L("Painel IP31 mínimo (IP42 preferível), RAL 7035, entrada de cabos por baixo, acesso frontal; informar dimensões, peso e furação.", "Cabinet IP31 minimum (IP42 preferred), RAL 7035, bottom cable entry, front access; state dimensions, weight and fixing holes."),
         L("Comunicação Modbus RTU e TCP para o supervisório; registro de eventos e de harmônicas.", "Modbus RTU and TCP to the SCADA; event and harmonic logging."),
         L("Normas: IEC 62477-1, IEC 61000-6-2/-6-4, IEC 61439-1/-2 (painel), IEEE 519; relatórios de ensaio CE e TÜV/UL.", "Standards: IEC 62477-1, IEC 61000-6-2/-6-4, IEC 61439-1/-2 (cabinet), IEEE 519; CE and TÜV/UL test reports.")])
    D.h(L("6. Ensaios", "6. Tests"))
    D.b([L("Rotina em fábrica (por módulo e por painel): inspeção visual, isolamento, funcional com carga, comunicação; relatório por número de série.", "Factory routine (per module and per cabinet): visual, insulation, functional with load, communication; report per serial number."),
         L("Comissionamento no local (com a instaladora): polaridade dos TCs, sequência de fases, THDi e THDv antes × depois com analisador classe A, resposta a degrau de carga.", "Site commissioning (with the installer): CT polarity, phase sequence, THDi and THDv before × after with a Class A analyser, response to a load step.")])
    D.h(L("7. Documentos e condições comerciais", "7. Documents and commercial conditions"))
    D.b([L("Proposta com preço por item em USD, FOB China e CIF Rio Grande ou Navegantes / CIP Porto Alegre.", "Quotation with price per item in USD, FOB China and CIF Rio Grande or Navegantes / CIP Porto Alegre."),
         L("Prazo de embarque ≤ 45–60 dias (projeto total de 120 dias).", "Shipment ≤ 45–60 days (total project 120 days)."),
         L("Garantia de 24 meses a partir do comissionamento.", "24-month warranty from commissioning."),
         L("Datasheet, desenho dos painéis, diagrama com os 7 painéis e TCs comuns, manual, lista de peças sobressalentes com preço, código HS, pesos e volumes.", "Datasheet, cabinet drawing, wiring diagram of the 7 cabinets with common CTs, manual, priced spare-parts list, HS code, weights and volumes."),
         L("Validade mínima da proposta: 60 dias.", "Minimum quotation validity: 60 days.")])
    return D.salvar("fil", L("ET_Filtro_Ativo_AHF_Fraport_POA_PT", "TS_Active_Harmonic_Filter_Fraport_POA_EN"))


# ======================================================================= ET INSTALAÇÃO
def et_instalacao(lang):
    D = Doc(lang, "ES-FRA-POA-AHF-ET-002", "Especificação Técnica – Instalação dos Filtros Ativos" if lang == "pt" else "Technical Specification – Installation of the Active Filters",
            "Serviços e materiais de instalação, comissionamento e medição – TR05 Fraport POA" if lang == "pt" else "Installation, commissioning and metering services and materials – TR05 Fraport POA")
    L = D.L; lg = lang
    D.h(L("1. Objeto", "1. Scope"))
    D.p(L("Serviços e materiais para instalar 7 painéis de filtro harmônico ativo (42 × 100 A, fornecidos pela Electric) no secundário do TR05 da CAG do Aeroporto de Porto Alegre, inclusive TCs, alimentação, medidor classe A, comissionamento e documentação, conforme o Termo de Referência da Fraport.",
          "Services and materials to install 7 active harmonic filter cabinets (42 × 100 A, supplied by Electric) at the TR05 LV side of the chilled-water plant of Porto Alegre Airport, including CTs, supply feeders, Class A meter, commissioning and documentation, according to Fraport's Terms of Reference."))
    D.fig(f"{FIG}/unifilar_{lang}.png", L("Figura 1 – Unifilar simplificado.", "Figure 1 – Simplified single-line diagram."), 15)
    D.fotos([f"{FIG}/foto_qgbt.jpg", f"{FIG}/foto_reserva.jpg", f"{FIG}/foto_barras.jpg"],
            [L("QGBT da CAG", "Plant LV switchboard"), L("Gaveta reserva", "Spare compartment"), L("Barramentos", "Busbars")])
    D.h(L("2. Escopo da instaladora", "2. Installer scope"))
    D.tabela([[L("Item", "Item"), L("Descrição", "Description"), L("Unid.", "Unit")],
              ["2.1", L("Mobilização, credenciamento (PSOA, AVSEC, RBAC 120) e desmobilização", "Mobilisation, airport credentials (PSOA, AVSEC, RBAC 120) and demobilisation"), "vb"],
              ["2.2", L("Levantamento de campo e projeto executivo com ART: arranjo, alimentação (7 saídas de 800 A no QGBT ou QD-AHF), cabos, seletividade, aterramento, ventilação", "Site survey and detailed design with ART: layout, supply (7 × 800 A feeders from the switchboard or AHF board), cables, selectivity, earthing, ventilation"), "vb"],
              ["2.3", L("Bases/soleiras e fixação dos 7 painéis; eletrocalhas, leitos e furos com selagem corta-fogo", "Plinths and fixing of the 7 cabinets; cable trays and wall penetrations with fire sealing"), "vb"],
              ["2.4", L("Fornecimento e montagem das saídas no QGBT (disjuntores 800 A 3P, Icu ≥ 65 kA, compatíveis com o QGBT Schneider) ou do QD-AHF", "Supply and installation of the switchboard feeders (800 A 3P breakers, Icu ≥ 65 kA, compatible with the Schneider switchboard) or of the AHF board"), "cj"],
              ["2.5", L("Cabos de força: por painel mín. 2 × 240 mm² Cu 0,6/1 kV por fase + PE (confirmar), terminais e torque registrado", "Power cables: per cabinet min. 2 × 240 mm² Cu 0.6/1 kV per phase + PE (to be confirmed), lugs and recorded torque"), "m"],
              ["2.6", L("Instalação dos 3 TCs de núcleo dividido no barramento após o NW40 (lado fonte); cabo 4 mm² trançado até os painéis, borne curto-circuitável", "Installation of the 3 split-core CTs on the busbar after the NW40 (source side); 4 mm² twisted cable to the cabinets, shorting terminal block"), "cj"],
              ["2.7", L("Comunicação RS485/Modbus entre painéis e Modbus TCP até o supervisório", "RS485/Modbus between cabinets and Modbus TCP to the SCADA"), "vb"],
              ["2.8", L("Fornecimento e instalação de medidor classe A IEC 61000-4-30 no secundário do TR05, com TCs, Ethernet e software", "Supply and installation of an IEC 61000-4-30 Class A meter at the TR05 LV side, with CTs, Ethernet and software"), "cj"],
              ["2.9", L("Verificação/adequação da ventilação da sala (até ≈ 33 kW de calor no pior caso)", "Check/upgrade of room ventilation (up to ≈ 33 kW of heat in the worst case)"), "vb"],
              ["2.10", L("Ensaios: isolamento, continuidade de PE, torque, sequência de fases, polaridade dos TCs", "Tests: insulation, PE continuity, torque, phase sequence, CT polarity"), "vb"],
              ["2.11", L("Comissionamento com a Electric (e suporte remoto Coepower): energização painel a painel, ajuste, teste de desempenho", "Commissioning with Electric (and Coepower remote support): energisation cabinet by cabinet, settings, performance test"), "vb"],
              ["2.12", L("Medição antes × depois: 7 dias com filtro desligado e 7 dias ligado, relatório IEEE 519 / PRODIST", "Before × after measurement: 7 days filter off and 7 days on, IEEE 519 / PRODIST report"), "vb"],
              ["2.13", L("As built, data book, treinamento da manutenção (4 h) e garantia de 24 meses da instalação", "As-built, data book, maintenance training (4 h) and 24-month installation warranty"), "vb"]],
             larg=[1.2, 14, 1.8])
    D.h(L("3. Requisitos de execução", "3. Execution requirements"))
    D.b([L("NR-10, NR-35 quando aplicável, APR e permissão de trabalho; equipe com responsável técnico engenheiro eletricista com CREA.", "NR-10, NR-35 when applicable, risk analysis and work permit; team with an electrical engineer registered with CREA as technical lead."),
         L("Desligamentos somente em janela aprovada pela Fraport (noturno), com plano de manobra; a CAG é carga essencial.", "Shutdowns only in a Fraport-approved window (night), with a switching plan; the chilled-water plant is an essential load."),
         L("Materiais novos, normas NBR 5410, NBR IEC 61439, NBR 14039 quando aplicável; identificação de cabos e painéis.", "New materials, standards NBR 5410, NBR IEC 61439, NBR 14039 when applicable; cable and cabinet labelling."),
         L("Espaço: fila de ≈ 6 m para 7 painéis + corredor frontal ≥ 1 m; confirmar no levantamento.", "Space: ≈ 6 m line for 7 cabinets + front aisle ≥ 1 m; confirm during the survey."),
         L("Resíduos e limpeza conforme TR Fraport; prazo total do contrato: 120 dias.", "Waste and cleaning as per Fraport TR; total contract time: 120 days.")])
    D.h(L("4. Fornecido pela Electric", "4. Supplied by Electric"))
    D.b([L("7 painéis AHF com 42 módulos e TCs de controle, manuais e parâmetros.", "7 AHF cabinets with 42 modules and control CTs, manuals and parameters."),
         L("Engenharia do estudo, aprovação do projeto executivo e acompanhamento do comissionamento.", "Study engineering, approval of the detailed design and commissioning supervision.")])
    D.h(L("5. Proposta da instaladora", "5. Installer's quotation"))
    D.b([L("Preço por item da tabela 2 (mão de obra e materiais separados), BDI e impostos destacados.", "Price per item of table 2 (labour and materials separate), overheads and taxes shown."),
         L("Cronograma compatível com os 120 dias e com a entrega dos painéis.", "Schedule compatible with the 120 days and with cabinet delivery."),
         L("Atestados de obras similares (subestações/QGBT em operação), equipe e equipamentos de medição (certificado de calibração).", "References of similar works (live substations/switchboards), team and measuring equipment (calibration certificate)."),
         L("Validade mínima de 60 dias.", "Minimum validity 60 days.")])
    return D.salvar("ins", L("ET_Instalacao_Filtros_Ativos_Fraport_POA_PT", "TS_Installation_Active_Filters_Fraport_POA_EN"))


# ======================================================================= E-MAILS
EMAILS = {
    ("fil", "pt"): ("Email_Fornecedor_Filtro_Ativo_PT", "Cotação – Filtro harmônico ativo 42 × 100 A, 400 V 60 Hz – projeto aeroporto Porto Alegre",
        f"""Prezados,

Temos um novo projeto em Porto Alegre: filtro harmônico ativo para a central de água gelada de um aeroporto internacional. O filtro será ligado no QGBT do transformador de 2000 kVA / 380 V que alimenta 4 chillers de 410 kW (inversores de 6 pulsos com indutor CC).

Dimensionamento Electric (pior caso de carga e distorção, módulos a no máximo 50 %):
- corrente a compensar no pior caso: {n(W2['icomp_a'])} A RMS (meta THDi ≤ 5 %)
- 42 módulos rack de 100 A, 400 V, 60 Hz, 3F3 fios (cotar também 3F4 fios)
- 7 painéis de piso com 6 módulos cada
- quantidade preliminar: a final (20 a 42 módulos) será confirmada após nova medição – favor informar preço unitário por módulo e por painel
- 1 jogo de TCs 4000/5 A no lado da fonte para os 7 painéis (informar como compartilhar)

A especificação técnica em anexo traz o espectro, os requisitos e o que precisamos na proposta: preço por item em USD (FOB e CIF Brasil), prazo de embarque de 45–60 dias, garantia de 24 meses, datasheet, desenho dos painéis, perdas, ruído, certificados CE/TÜV/UL e lista de sobressalentes. Pedimos também preço opcional de 1 módulo reserva e da versão Edge SiC.

Já usamos o AHF de vocês no Brasil com bons resultados. Precisamos da proposta até [data].

Atenciosamente,
Guilherme Schallenberger – Engenheiro Eletricista – Electric Service
guilherme@electricservice.com.br | +55 51 3095-8210
Anexo: ES-FRA-POA-AHF-ET-001"""),
    ("fil", "en"): ("Email_Filter_Supplier_EN", "RFQ – Active harmonic filter 42 × 100 A, 400 V 60 Hz – airport project, Porto Alegre (Brazil)",
        f"""Dear Coepower team,

We have a new project in Porto Alegre, Brazil: an active harmonic filter for the chilled-water plant of an international airport. The filter will be connected at the LV switchboard of a 2000 kVA / 380 V transformer feeding 4 chillers of 410 kW (6-pulse drives with DC choke).

Electric Service sizing (worst load and distortion case, modules at no more than 50 %):
- worst-case current to compensate: {n(W2['icomp_a'], 0, 'en')} A RMS (target THDi ≤ 5 %)
- 42 rack modules of 100 A, 400 V, 60 Hz, 3P3W (please also quote 3P4W)
- 7 floor-standing cabinets with 6 modules each
- preliminary quantity: the final one (20 to 42 modules) will be confirmed after a new measurement – please give unit prices per module and per cabinet
- 1 set of 4000/5 A CTs on the source side for the 7 cabinets (please explain how they are shared)

The attached technical specification has the spectrum, the requirements and what we need in the offer: price per item in USD (FOB and CIF Brazil), shipment in 45–60 days, 24-month warranty, datasheet, cabinet drawing, losses, noise, CE/TÜV/UL certificates and a spare-parts list. Please also quote, as options, 1 spare module and the Edge SiC version.

We have already used your AHF in Brazil with good results. We need your offer by [date].

Best regards,
Guilherme Schallenberger – Electrical Engineer – Electric Service
guilherme@electricservice.com.br | +55 51 3095-8210
Attachment: ES-FRA-POA-AHF-ET-001"""),
    ("ins", "pt"): ("Email_Instaladora_PT", "Cotação – Instalação de filtros harmônicos ativos – CAG Aeroporto Salgado Filho (POA)",
        """Prezados,

Solicitamos proposta para a instalação de 7 painéis de filtro harmônico ativo (42 × 100 A, fornecidos pela Electric) no secundário do transformador TR05 (2000 kVA, 380 V) da central de água gelada do Aeroporto Salgado Filho, em Porto Alegre.

O escopo está na especificação em anexo e inclui: credenciamento, projeto executivo com ART, bases e eletrocalhas, saídas no QGBT (7 × 800 A) ou quadro dedicado, cabos de força, instalação de TCs no barramento do disjuntor geral, comunicação Modbus, medidor classe A, ventilação da sala, ensaios, comissionamento, medição antes × depois, as built, treinamento e garantia de 24 meses.

Os desligamentos serão em janela noturna aprovada pela Fraport. O prazo total do contrato é de 120 dias.

Podemos agendar visita técnica ao local. Precisamos da proposta até [data].

Atenciosamente,
Guilherme Schallenberger – Engenheiro Eletricista – Electric Service
guilherme@electricservice.com.br | (51) 3095-8210
Anexo: ES-FRA-POA-AHF-ET-002"""),
    ("ins", "en"): ("Email_Installer_EN", "Request for quotation – Installation of active harmonic filters – chilled-water plant, Salgado Filho Airport (POA)",
        """Dear Sirs,

Please send us a quotation for the installation of 7 active harmonic filter cabinets (42 × 100 A, supplied by Electric) at the LV side of transformer TR05 (2000 kVA, 380 V) of the chilled-water plant of Salgado Filho Airport, Porto Alegre.

The scope is in the attached specification and includes: airport credentials, detailed design with ART, plinths and cable trays, switchboard feeders (7 × 800 A) or a dedicated board, power cables, CT installation on the main-breaker busbar, Modbus communication, Class A meter, room ventilation, tests, commissioning, before × after measurement, as-built, training and a 24-month warranty.

Shutdowns will be in a night window approved by Fraport. The total contract time is 120 days.

We can arrange a site visit. We need your offer by [date].

Best regards,
Guilherme Schallenberger – Electrical Engineer – Electric Service
guilherme@electricservice.com.br | +55 51 3095-8210
Attachment: ES-FRA-POA-AHF-ET-002"""),
}


def emails():
    pdfs = {"pt": [], "en": []}
    for (pasta, lang), (nome, assunto, corpo) in EMAILS.items():
        txt = os.path.join(OUT, DIRS[pasta], nome + ".txt")
        open(txt, "w", encoding="utf-8").write(("Assunto: " if lang == "pt" else "Subject: ") + assunto + "\n\n" + corpo + "\n")
        d = Document(); st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
        p = d.add_paragraph(); r = p.add_run(("E-mail – " if lang == "pt" else "E-mail – ") + nome.replace("_", " ")); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = AZ
        p = d.add_paragraph(); r = p.add_run(("Assunto: " if lang == "pt" else "Subject: ") + assunto); r.bold = True
        for par in corpo.split("\n"):
            d.add_paragraph(par)
        arq = os.path.join(OUT, DIRS["con"], "_tmp_" + nome + ".docx"); d.save(arq)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(arq), arq], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        pdfs[lang].append(arq[:-5] + ".pdf")
    return pdfs


# ======================================================================= PLANILHA
def planilha(lang):
    L = (lambda pt, en: pt if lang == "pt" else en)
    wb = Workbook(); ws = wb.active; ws.title = L("Dimensionamento", "Sizing")
    H = Font(bold=True, color="FFFFFF"); F = PatternFill("solid", fgColor="1F4E79")
    def cab(cols):
        ws.append(cols)
        for c in ws[ws.max_row]: c.font = H; c.fill = F; c.alignment = Alignment(wrap_text=True)
    ws.append([L("Filtro ativo – Fraport POA – TR05 – critério: ≤ 50 % no pior dos piores casos (REQ-ATV-006)", "Active filter – Fraport POA – TR05 – criterion: ≤ 50 % in the worst of the worst case (REQ-ATV-006)")]); ws["A1"].font = Font(bold=True, size=12)
    ws.append([])
    cab([L("Caso", "Case"), "Ih (A)", "I1 (A)", L("THDi antes (%)", "THDi before (%)"), L("I compensar (A)", "I compensate (A)"), L("Mín. instalado (A)", "Min. installed (A)"),
         L("Painéis × módulos", "Cabinets × modules"), L("Módulos", "Modules"), L("Instalado (A)", "Installed (A)"), L("Ocupação no projeto (%)", "Loading of design (%)"), "Check"])
    for c in R["casos"]:
        oc = round(c["icomp_a"] / PRJ["i_instalada_a"] * 100, 1)
        ws.append([c["caso"], c["ih_a"], c["i1_a"], c["thd_antes_pct"], c["icomp_a"], c["i_instalada_min_a"], f"{c['n_sistemas']} × {c['modulos_por_sistema']}",
                   c["modulos_total"], c["i_instalada_a"], oc, "OK" if oc <= 50 else "REPROVADO"])
    ws.append([]); cab([L("Premissa / dado", "Assumption / data"), L("Valor", "Value"), L("Fonte", "Source"), "", "", "", "", "", "", "", "Check"])
    for a, b, c, k in [
        (L("Potência por chiller (kW)", "Power per chiller (kW)"), P["p_chiller_kw"], "Dicel 4.8", "INFO"),
        (L("Tensão mínima (V) / cos φ", "Minimum voltage (V) / cos φ"), f"{P['v_min']} / {P['dpf']}", "Dicel", "INFO"),
        (L("I1 por chiller (A)", "I1 per chiller (A)"), R["i1_chiller_a"], L("cálculo", "calculation"), "INFO"),
        (L("THDi máx. chiller (%)", "Max chiller THDi (%)"), 67.5, "Dicel Chiller 02 4.1.9", "INFO"),
        (L("THDi máx. TR05 (%)", "Max TR05 THDi (%)"), 107.44, "Dicel TR05 3.10", L("ATENÇÃO – incoerente com a potência", "CAUTION – inconsistent with power")),
        (L("THDi coerente com a potência (%)", "THDi consistent with power (%)"), R["thd_coerente_com_potencia_pct"], L("cálculo", "calculation"), "INFO"),
        (L("Medidor PM5300 03/12: V / I / P", "PM5300 meter 3 Dec: V / I / P"), f"{M['v_ll']} V / {M['i']} A / {M['p_kw']} kW", L("foto da visita", "visit photo"), "INFO"),
        (L("THDi hoje estimado (%)", "Estimated THDi today (%)"), "30–37", L("FP real 0,919", "true PF 0.919"), "INFO"),
        (L("Perdas do filtro no pior caso (kW)", "Filter losses worst case (kW)"), PRJ["perdas_ahf_kw"], "< 2,5 %", L("ATENÇÃO – ventilação", "CAUTION – ventilation")),
        (L("Perdas harmônicas evitadas no TR05, 3 chillers (kW)", "Avoided TR05 harmonic losses, 3 chillers (kW)"), R["perdas_evitadas_trafo_kw"], L("estimativa", "estimate"), "INFO")]:
        ws.append([a, b, c, "", "", "", "", "", "", "", k])
    ws2 = wb.create_sheet(L("Espectros", "Spectra")); ws2.append([L("Medição", "Measurement")] + [f"h{h}" for h in R["espectros"]["TR05 fase B (1350 A)"]["ordens"]] + ["THD (%)", "Check"])
    for k, v in R["espectros"].items():
        ws2.append([k] + v["pct"] + [v["thd_pct"], "OK"])
    ws.column_dimensions["A"].width = 70; ws2.column_dimensions["A"].width = 40
    for col in "BCDEFGHIJK": ws.column_dimensions[col].width = 14
    wb.save(os.path.join(OUT, DIRS["eng"], L("Dimensionamento_AHF_Fraport_POA_PT.xlsx", "Sizing_AHF_Fraport_POA_EN.xlsx")))


# ======================================================================= CONSOLIDADO
def consolidado(lang, partes, emails_pdf):
    import pymupdf
    L = (lambda pt, en: pt if lang == "pt" else en)
    capa = pymupdf.open(); pg = capa.new_page(width=595, height=842)
    FT = dict(fontname="carl", fontfile="/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf")
    pg.insert_text((50, 120), "ELECTRIC SERVICE", fontsize=14, color=(0.12, 0.31, 0.47), **FT)
    pg.insert_text((50, 170), L("Relatório Consolidado", "Consolidated Report"), fontsize=26, color=(0.12, 0.31, 0.47), **FT)
    pg.insert_text((50, 205), L("Filtro harmônico ativo – Fraport POA – TR05 / CAG", "Active harmonic filter – Fraport POA – TR05 / chilled-water plant"), fontsize=14, **FT)
    pg.insert_text((50, 230), f"ES-FRA-POA-AHF-CON-001 – rev. 00 – {HOJE.strftime('%d/%m/%Y')}", fontsize=11, **FT)
    itens = [L("1. Relatório técnico de engenharia (ES-FRA-POA-AHF-RT-001)", "1. Engineering technical report (ES-FRA-POA-AHF-RT-001)"),
             L("2. Especificação técnica do filtro ativo (ES-FRA-POA-AHF-ET-001)", "2. Active filter technical specification (ES-FRA-POA-AHF-ET-001)"),
             L("3. Especificação técnica da instalação (ES-FRA-POA-AHF-ET-002)", "3. Installation technical specification (ES-FRA-POA-AHF-ET-002)"),
             L("4. E-mails de cotação (fornecedor do filtro e instaladora)", "4. Quotation e-mails (filter supplier and installer)")]
    y = 300
    pg.insert_text((50, y - 25), L("Conteúdo", "Contents"), fontsize=13, color=(0.12, 0.31, 0.47), **FT)
    for t in itens:
        pg.insert_text((60, y), t, fontsize=11, **FT); y += 22
    y += 20
    resumo = [L(f"Solução: 42 módulos AHF 100 A em 7 painéis = 4.200 A", f"Solution: 42 AHF modules 100 A in 7 cabinets = 4,200 A"),
              L(f"Pior caso: {n(W2['icomp_a'])} A a compensar → ocupação {n(W2['carga_real_pct'], 1)} % (≤ 50 %)", f"Worst case: {n(W2['icomp_a'], 0, 'en')} A to compensate → loading {n(W2['carga_real_pct'], 1, 'en')} % (≤ 50 %)"),
              L("Meta: THDi ≤ 5 % e THDv ≤ 3 % no secundário do TR05", "Target: THDi ≤ 5 % and THDv ≤ 3 % at the TR05 LV side")]
    for t in resumo:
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
        partes = [relatorio(lang), et_filtro(lang), et_instalacao(lang)]
        print(consolidado(lang, partes, em[lang]))
    for f in os.listdir(os.path.join(OUT, DIRS["con"])):
        if f.startswith("_tmp_"):
            os.remove(os.path.join(OUT, DIRS["con"], f))
