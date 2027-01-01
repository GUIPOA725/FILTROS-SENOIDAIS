"""Artigo CBQEE – CASAN ERAB Chapecó: do problema do cliente à solução física (passivo sintonizado × filtro ativo × híbrido).

v1.61.0 (pedido do Guilherme, 27–28/12/2026): artigo longo, com todo o caminho – Termo de Referência do cliente → medição →
diagnóstico (ressonância da rede) → modelo ATP validado → alternativas (passivo, AHF em vários modos, híbrido) → escolha da
construção do sintonizado → arranjo físico (2D/3D da plataforma) → instalação → roteiro prático reaplicável.
Gera duas versões SEPARADAS (sem misturar idiomas): gestao/saida/artigo_casan/Artigo_CASAN_CBQEE_PT.docx e _EN.docx,
mais PENDENCIAS_artigo.md. Cada número vem de arquivo salvo (medição, Thévenin, ATP, pipelines da plataforma).
PREMISSA = sem fonte primária; [A COMPLETAR PELO AUTOR: ...] / [AUTHOR TO COMPLETE: ...] = depende do autor.
"""
import glob
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
# v1.64.0: todos os casos com cada inversor e cada trafo em circuito separado (conf_v164)
ATP = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "base_cadastro")   # rede do cadastro (casan_base_cadastro.py)
SOL = ATP                                                                   # casos de solução (casan_solucao.py)
CMP = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "nivel_cadastro")  # filtro ativo no modelo completo (casan_ahf.py)
FIS = os.path.join(RAIZ, "gestao", "saida", "artigo_casan", "fisico", "CASAN")
SAIDA = os.path.join(RAIZ, "gestao", "saida", "artigo_casan")
FIG = os.path.join(AQUI, "figuras")
PI = math.pi


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f) if p.endswith(".json") else yaml.safe_load(f)


CASO = ler(os.path.join(RAIZ, "dados", "casos_campo", "casan_erab_chapeco.yaml"))
MED = ler(os.path.join(AQUI, "alvo_medido.json"))
TH = ler(os.path.join(AQUI, "thevenin.json"))
HF = ler(os.path.join(AQUI, "esp_hf_medido.json"))
SI = ler(os.path.join(AQUI, "ahf_sem_injecao.json"))
SIM = {k: ler(os.path.join(ATP, k + ".json")) for k in ("S0_C200", "PAS_C200", "AHF_C200", "s_h13", "S0_C0", "PAS_C0", "AHF_C0",
                                                       "s_eta99", "s_Cmod5_Rd2", "s_eta80", "s_eta50", "s_eta00", "s_h25")
       if os.path.exists(os.path.join(ATP, k + ".json"))}
_sol = lambda k: ler(os.path.join(SOL, k + ".json"))
SOLS = {k: _sol(k) for k in ("T_5x2_7", "T_5x1_7_11", "T_5x2_7_11", "T_5x3_7_11", "E1_P5_HP25", "E2_P5_HP30", "E10_P5_P7_HP11_AHF",
                             "E3_P5_AHF13", "A1_AHF6_h31", "A4_AHF6_h31_g10", "A6_AHF6_h25_g10", "A7_AHF6_h13_g10",
                             "A9_AHF8_h25_g10", "A11_AHF6_h25_g15", "A12_AHF6_h19_g10")
        if os.path.exists(os.path.join(SOL, k + ".json"))}
NC = {k: ler(os.path.join(CMP, k + ".json")) for k in ("igbt50", "sic50", "sic25", "sic13", "sic_eta80", "hibrido", "sic50_err", "igbt50_err", "igbt25")}
OPC = ler(os.path.join(SAIDA, "opcoes_sintonizado_casan.json"))

# ---------- grandezas derivadas (rastreáveis) ----------
cal = CASO["calibracao_atp"]
# maior diferença de DTT simulado − medido entre as fases (pontos percentuais): sai do caso de campo, não é fixa no texto
ERRV = max(abs(v[0] - v[1]) for v in CASO["validacao"]["THDv"].values())
_thdA = lambda k: max(thd3(_sol(k)))        # DTT da pior fase de uma solução simulada
V = CASO["rede"]["V"]
kV_mt = CASO["rede"]["concessionaria"]["kV"]
scc = cal["scc_mva"]
L_rede_bt = (V ** 2 / (scc * 1e6)) / (2 * PI * 60)
C_bt = cal["C_mt_nf"] * 1e-9 * (kV_mt * 1e3 / V) ** 2
f_res = 1 / (2 * PI * (L_rede_bt * C_bt) ** 0.5)
L_th = {f: [TH[f][str(h)]["L_uH"] for h in (5, 7, 11, 13)] for f in "ABC"}
Lmin = min(min(v) for v in L_th.values()); Lmax = max(max(v) for v in L_th.values())
m3 = MED["DJ_3inv"]
Lf, Lr_, Cf = 55e-6, 17e-6, 390e-6                                     # LCL do AFE medido no XV CBQEE 2023
f_lcl = (1 / (2 * PI)) * ((Lf + Lr_) / (Lf * Lr_ * Cf)) ** 0.5
L_cabo_km = cal["C_mt_nf"] / 300.0                                      # PREMISSA: ~0,3 µF/km p/ cabo XLPE 25 kV (ordem de grandeza)


def banda(sim, lo, fase="A"):
    return sim[fase]["bandas"][str(lo)]


def thd3(s):
    return [s[f]["THDv"] for f in "ABC"]


# ---------- textos bilíngues ----------
class Idioma:
    def __init__(self, lang):
        self.lang = lang

    def T(self, pt, en):
        return en if self.lang == "en" else pt

    def n(self, x, d=2):
        s = f"{float(x):.{d}f}"
        return s if self.lang == "en" else s.replace(".", ",")

    def faixa(self, xs, d=1):
        return f"{self.n(min(xs), d)}–{self.n(max(xs), d)}"


# ---------- figuras ----------
def figuras(L):
    os.makedirs(FIG, exist_ok=True)
    T = L.T
    lo = HF["bandas_lo_Hz"]
    x = [l / 1000 + 0.25 for l in lo]
    plt.rcParams.update({"font.size": 8, "font.family": "serif"})
    out = {}
    fig, ax = plt.subplots(figsize=(3.4, 2.2), dpi=300)
    ax.plot(x, HF["A"], "o-", color="#1f3b73", label=T("Medido (fase A)", "Measured (phase A)"))
    ax.plot(x, [banda(SIM["S0_C200"], l) for l in lo], "s--", color="#b5452b", label=T("ATP sem filtro", "ATP, no filter"))
    ax.plot(x, [banda(SIM["S0_C0"], l) for l in lo], "^:", color="#777777", label=T("ATP sem C da MT", "ATP without MV capacitance"))
    ax.set_xlabel(T("Centro da banda de 500 Hz (kHz)", "500 Hz band centre (kHz)")); ax.set_ylabel(T("Tensão fase-neutro (V)", "Phase-neutral voltage (V)"))
    ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=7); fig.tight_layout()
    out["hf"] = os.path.join(FIG, f"fig_hf_medido_simulado_{L.lang}.png"); fig.savefig(out["hf"]); plt.close(fig)
    # alternativas – DTT das três fases
    casos = [("S0_C200", T("Sem filtro", "No filter"), SIM), ("PAS_C200", T("Passivo 5ª (3×75)", "Passive 5th (3×75)"), SIM),
             ("T_5x3_7_11", T("Passivo 5/7/11 (3+1+1)", "Passive 5/7/11 (3+1+1)"), SOLS),
             ("sic50", T("AHF até h50", "AHF to h50"), NC),
             ("sic25", T("AHF até h25", "AHF to h25"), NC),
             ("sic13", T("AHF até h13", "AHF to h13"), NC),
             ("hibrido", T("Híbrido 5/7/HP11 + AHF 2 mód.", "Hybrid 5/7/HP11 + 2-module AHF"), NC)]
    casos = [c for c in casos if c[0] in c[2]]
    fig, ax = plt.subplots(figsize=(3.4, 2.6), dpi=300)
    ys = range(len(casos))
    for i, (k, lab, src) in enumerate(casos):
        v = thd3(src[k]); ax.barh(i, max(v), color="#b8c4d9"); ax.plot(v, [i] * 3, "k|", ms=6)
        _d = 3.9 <= max(v) <= 5.0                                 # rótulo cruzaria a linha da meta: vai para dentro da barra
        ax.text(min(v) - 0.25 if _d else max(v) + 0.15, i, L.n(max(v), 1), va="center", ha="right" if _d else "left", fontsize=6.5)
    ax.axvline(5, color="#b5452b", ls="--", lw=1); ax.text(5.05, len(casos) - 0.6, T("meta TR 5 %", "target 5 %"), color="#b5452b", fontsize=6.5)
    ax.set_yticks(list(ys)); ax.set_yticklabels([c[1] for c in casos], fontsize=6.5); ax.invert_yaxis()
    ax.set_xlabel(T("DTT simulada no barramento (%)\nbarra = pior fase", "Simulated bus THDv (%)\nbar = worst phase"), fontsize=7); ax.grid(axis="x", alpha=.3)
    fig.tight_layout(); out["alt"] = os.path.join(FIG, f"fig_alternativas_{L.lang}.png"); fig.savefig(out["alt"]); plt.close(fig)
    # cálculo do banco × ATP
    tb = OPC["tabela"]
    fig, ax = plt.subplots(figsize=(3.4, 2.2), dpi=300)
    xx = range(len(tb))
    ax.bar([i - 0.2 for i in xx], [t["thd_banco"] for t in tb], 0.4, color="#9aa9c4", label=T("Cálculo em frequência (Thévenin)", "Frequency-domain calc. (Thévenin)"))
    ax.bar([i + 0.2 for i in xx], [t["thd"] for t in tb], 0.4, color="#1f3b73", label=T("ATP validado (fase A)", "Validated ATP (phase A)"))
    ax.axhline(5, color="#b5452b", ls="--", lw=1)
    ax.set_xticks(list(xx)); ax.set_xticklabels([t["nome"].replace("5ª + 7ª + 11ª", "5/7/11").replace("5ª + 7ª", "5/7").replace("5ª", "5").replace(" estágios", "")
                                                  .replace("(", "\n(") for t in tb], fontsize=6)
    ax.set_ylabel(T("DTT com filtro (%)", "THDv with filter (%)")); ax.legend(frameon=False, fontsize=6.5); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); out["opc"] = os.path.join(FIG, f"fig_banco_x_atp_{L.lang}.png"); fig.savefig(out["opc"]); plt.close(fig)
    return out


def achar(padrao):
    r = sorted(glob.glob(padrao, recursive=True))
    return r[-1] if r else None


def fisicos(L):
    pt = L.lang != "en"
    ahf = achar(os.path.join(FIS, "AHF-900A-380V_*"))
    def _ped(pa):
        try:
            return json.load(open(os.path.join(pa, "pedido_banco.json"), encoding="utf-8"))
        except Exception:
            return {}
    _bs = sorted(b for b in glob.glob(os.path.join(FIS, "FHSBT-H5-7-11-375kvar-380V_*")) if os.path.exists(os.path.join(b, "RESUMO.md")))   # só rodadas completas
    # v1.61.0: duas variantes – toda sintonizada e 11ª amortecida (amort_q); mais recentes de cada
    ban = next((b for b in reversed(_bs) if not any(_ped(b).get("amort_q") or [])), None)
    banq = next((b for b in reversed(_bs) if any(_ped(b).get("amort_q") or [])), None)
    sub = "PT_Portugues" if pt else "EN_English"
    o = dict(ahf=ahf, ban=ban, banq=banq)
    for chave, pasta in (("q", banq), ("s", ban)):
        if not pasta:
            continue
        rs = glob.glob(os.path.join(pasta, "**", "RESUMO*.md"), recursive=True)
        txt = open(rs[0], encoding="utf-8").read() if rs else ""
        o["res_" + chave] = txt
        try:
            br = json.load(open(glob.glob(os.path.join(pasta, "01_*", "banco_resultado.json"))[0], encoding="utf-8"))
            g = br["_gab_final"]
            o["dim_" + chave] = (g["dimensoes_mm"]["largura"], g["dimensoes_mm"]["altura"], g["dimensoes_mm"]["profundidade"], len(g["colunas"]))
        except Exception:
            o["dim_" + chave] = None
        import re as _re
        m = _re.search(r"perdas \((\d+) W\)", txt)
        o["perdas_" + chave] = int(m.group(1)) / 1e3 if m else None
    if ahf:
        o["ahf3d"] = achar(os.path.join(ahf, sub, "05_*", "Pa*3D", "*", ("Painel3D_aberto_f_*" if pt else "Panel3D_open_front_*")))
        o["ahf2d"] = achar(os.path.join(ahf, sub, "05_*", ("Painel_AHF-*.png" if pt else "Panel_AHF-*.png")))
        o["ahf_res"] = open(os.path.join(ahf, "RESUMO.md"), encoding="utf-8").read()
    if ban:
        pngs = glob.glob(os.path.join(ban, "**", "*.png"), recursive=True)
        o["ban3d"] = next((p for p in pngs if "3D" in p and ("aberto" in p.lower() or "open" in p.lower())), None) or \
            next((p for p in pngs if "3D" in p), None)
        o["ban2d"] = next((p for p in pngs if os.path.basename(p).lower().startswith(("painel_", "panel_", "layout"))), None)
        rs = glob.glob(os.path.join(ban, "**", "RESUMO*.md"), recursive=True)
        o["ban_res"] = open(rs[0], encoding="utf-8").read() if rs else ""
        try:   # v1.61.0: dimensões e perdas do painel gerado (banco_resultado.json)
            br = json.load(open(glob.glob(os.path.join(ban, "01_*", "banco_resultado.json"))[0], encoding="utf-8"))
            g = br["_gab_final"]
            o["ban_dim"] = (g["dimensoes_mm"]["largura"], g["dimensoes_mm"]["altura"], g["dimensoes_mm"]["profundidade"], len(g["colunas"]))
            import re as _re
            m = _re.search(r"perdas \((\d+) W\)", o["ban_res"])
            o["ban_perdas_kw"] = int(m.group(1)) / 1e3 if m else None
        except Exception:
            o["ban_dim"], o["ban_perdas_kw"] = None, None
    return o


# ---------- documento ----------
class Doc:
    def __init__(self, L):
        self.L = L
        self.d = Document()
        st = self.d.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(10)
        for s in self.d.sections:
            s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(2)
        self.nfig = 0; self.ntab = 0

    def p(self, txt, bold=False, center=False, italic=False, size=None):
        par = self.d.add_paragraph(); r = par.add_run(txt); r.bold = bold; r.italic = italic
        if size: r.font.size = Pt(size)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
        return par

    def h(self, txt):
        par = self.d.add_paragraph(); r = par.add_run(txt.upper().replace("KHZ", "kHz")); r.bold = True

    def h2(self, txt):
        par = self.d.add_paragraph(); r = par.add_run(txt); r.italic = True; r.bold = True

    def lista(self, itens):
        for it in itens:
            self.d.add_paragraph(it, style="List Bullet")

    def tab(self, titulo, cab, linhas):
        self.ntab += 1
        self.p(f"{self.L.T('TABELA', 'TABLE')} {self.roman(self.ntab)} – {titulo}", center=True, size=9)
        t = self.d.add_table(rows=1, cols=len(cab)); t.style = "Table Grid"
        for i, c in enumerate(cab):
            t.rows[0].cells[i].text = c
        for ln in linhas:
            cs = t.add_row().cells
            for i, c in enumerate(ln):
                cs[i].text = str(c)
        for row in t.rows:
            for c in row.cells:
                for pp in c.paragraphs:
                    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in pp.runs:
                        r.font.size = Pt(8)
        self.d.add_paragraph()
        return self.roman(self.ntab)

    def fig(self, caminho, legenda, larg=8.0):
        if not caminho or not os.path.exists(caminho):
            self.p(f"[{self.L.T('FIGURA AUSENTE', 'MISSING FIGURE')}: {legenda}]", italic=True, center=True)
            return "?"
        self.nfig += 1
        self.d.add_picture(caminho, width=Cm(larg)); self.d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.p(f"Fig. {self.nfig}. {legenda}", center=True, size=9)
        return self.nfig

    @staticmethod
    def roman(n):
        return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"][n]


REFS = [
    ("et133", ("Electric Service, \"ET-QEE-133-01-00 – Filtragem de harmônicas – ERAB São José – inversores\", estudo técnico (SKM PTW 7.0, módulo HI_WAVE), CASAN, Chapecó/SC, abr. 2024.",
               "Electric Service, \"ET-QEE-133-01-00 – Harmonic filtering – ERAB São José – drives\", technical study (SKM PTW 7.0, HI_WAVE module), CASAN, Chapecó/SC, Brazil, Apr. 2024.")),
    ("tr", ("CASAN, \"Termo de Referência – serviço de medição de qualidade de energia, diagnóstico e projeto de filtro para a subestação da ERAB São José\", Chapecó/SC, 2023; contrato STE nº 108/2024/SRO.",
            "CASAN, \"Terms of Reference – power quality measurement, diagnosis and filter design for the ERAB São José substation\", Chapecó/SC, Brazil, 2023; contract STE no. 108/2024/SRO.")),
    ("prodist", ("ANEEL, \"PRODIST – Módulo 8: Qualidade do Fornecimento de Energia Elétrica\", aprovado pela Resolução Normativa ANEEL nº 956, de 7 de dezembro de 2021 (versão aplicada no relatório de medição).",
                 "ANEEL, \"PRODIST – Module 8: Power Quality\", approved by ANEEL Normative Resolution No. 956 of 7 December 2021 (version applied in the measurement report).")),
    ("ieee519", ("IEEE Std 519-2022, \"IEEE Standard for Harmonic Control in Electric Power Systems\", IEEE, 2022.",) * 2),
    ("ieee519_92", ("IEEE Std 519-1992, \"IEEE Recommended Practices and Requirements for Harmonic Control in Electrical Power Systems\", IEEE, 1992.",) * 2),
    ("ieee1531", ("IEEE Std 1531-2020, \"IEEE Guide for the Application and Specification of Harmonic Filters\", IEEE, 2020.",) * 2),
    ("ieee18", ("IEEE Std 18-2012, \"IEEE Standard for Shunt Power Capacitors\", IEEE, 2012.",) * 2),
    ("iec60831", ("IEC 60831-1:2014, \"Shunt power capacitors of the self-healing type for a.c. systems having a rated voltage up to and including 1 000 V – Part 1\".",) * 2),
    ("iec60931", ("IEC 60931-1:1996, \"Shunt power capacitors of the non-self-healing type for a.c. systems having a rated voltage up to and including 1 000 V – Part 1\".",) * 2),
    ("iec60076_6", ("IEC 60076-6:2007, \"Power transformers – Part 6: Reactors\".",) * 2),
    ("iec61439", ("ABNT NBR IEC 61439-1:2016, \"Conjuntos de manobra e comando de baixa tensão – Parte 1: Regras gerais\".",
                  "IEC 61439-1:2020, \"Low-voltage switchgear and controlgear assemblies – Part 1: General rules\".")),
    ("nbr5410", ("ABNT NBR 5410:2004, \"Instalações elétricas de baixa tensão\".", "ABNT NBR 5410:2004, \"Low-voltage electrical installations\" (Brazilian standard).")),
    ("iec61000_4_7", ("IEC 61000-4-7:2002+AMD1:2008, \"Electromagnetic compatibility (EMC) – Part 4-7: General guide on harmonics and interharmonics measurements and instrumentation\".",) * 2),
    ("iec61000_4_30", ("IEC 61000-4-30:2015, \"Electromagnetic compatibility (EMC) – Part 4-30: Power quality measurement methods\".",) * 2),
    ("cigre799", ("CIGRE WG C4.31, \"Assessment of conducted disturbances above 2 kHz in MV and LV power systems\", Technical Brochure 799, 2020.",) * 2),
    ("hoevenaars", ("A. H. Hoevenaars, M. McGraw, K. Rittammer, \"Preventing centrifuge failures due to voltage distortion on a drilling rig\", IEEE Trans. Ind. Appl., vol. 52, no. 1, pp. 633–640, 2016.",) * 2),
    ("electrotek", ("Electrotek Concepts, \"Voltage notching and distribution systems – large induction motor drive\", PQSoft Case Study PQS0320, 2003.",) * 2),
    ("moran", ("L. Morán, J. Espinoza, M. Ortiz, J. Rodríguez, J. Dixon, \"Practical problems associated with the operation of ASDs based on active front end converters in power distribution systems\", in Conf. Rec. 39th IEEE IAS Annual Meeting, vol. 4, pp. 2568–2572, 2004.",) * 2),
    ("wolff2023", ("J. Wolff, D. S. Tormam, G. Schallenberger, \"Medição de harmônicas em inversores de frequência com tecnologia Active Front End (AFE) e inversores com retificação a diodo\", in XV CBQEE, São Luís, 2023.",) * 2),
    ("lee", ("K. Lee, W. Yao, D. Carnovale, Y. Huang, \"Harmonics performance and system stability evaluation between 18-pulse and LCL filter based active front end converters under weak grid condition\", in Proc. IEEE APEC, pp. 2476–2483, 2017.",) * 2),
    ("wang", ("X. Wang, F. Blaabjerg, P. C. Loh, \"Grid-current-feedback active damping for LCL resonance in grid-connected voltage-source converters\", IEEE Trans. Power Electron., vol. 31, no. 1, 2016.",) * 2),
    ("xie", ("B. Xie, L. Zhou, M. Mao et al., \"Analysis of resonance and harmonic amplification for grid-connected inverters\", IET Gener. Transm. Distrib., vol. 13, no. 10, 2019.",) * 2),
    ("chen", ("X. Chen, K. Dai, C. Xu et al., \"Harmonic compensation and resonance damping for shunt active power filter with selective closed-loop regulation of terminal voltage\", IET Power Electron., vol. 10, no. 6, 2017.",) * 2),
    ("hou", ("R. Hou, P. Wang, J. Wu, D. Xu, \"Research on oscillation suppression methods in shunt active power filter system\", Energies, vol. 15, no. 9, 3125, 2022.",) * 2),
    ("akagi", ("H. Akagi, H. Fujita, K. Wada, \"A shunt active filter based on voltage detection for harmonic termination of a radial power distribution line\", IEEE Trans. Ind. Appl., vol. 35, no. 3, pp. 638–645, 1999.",) * 2),
    ("guzman", ("R. Guzman Iturra, P. Thiemann, \"Asymmetrical three-level inverter SiC-based topology for high performance shunt active power filter\", Energies, vol. 13, no. 1, 141, 2020.",) * 2),
    ("ranade", ("S. J. Ranade, W. Xu, \"An overview of harmonics modeling and simulation\", in Tutorial on Harmonics Modeling and Simulation, IEEE PES Task Force on Harmonics Modeling and Simulation.",) * 2),
    ("kasemuana", ("S. Kasemuana, A. S. de Beer, J. H. C. Pretorius, \"A practical method to identify contributions of harmonics in power systems: method and application\", Int. Rev. Electr. Eng., vol. 16, no. 4, p. 304, 2021.",) * 2),
    ("weg", ("WEG, \"CFW11 – Inversor de frequência\", catálogo cód. 50019076.", "WEG, \"CFW11 – Variable speed drive\", catalogue code 50019076.")),
    ("abb", ("ABB, \"ACS880-04F drive modules – Hardware manual\", 2019 (dados do barramento CC, inversor similar).", "ABB, \"ACS880-04F drive modules – Hardware manual\", 2019 (DC-link data of a similar drive).")),
    ("ronnberg", ("S. K. Rönnberg et al., \"On waveform distortion in the frequency range of 2 kHz–150 kHz – Review and research challenges\", Electr. Power Syst. Res., vol. 150, pp. 1–10, 2017.",) * 2),
    ("hoevenaars13", ("A. H. Hoevenaars, I. C. Evans, B. Desai, \"Preventing AC drive failure due to commutation notches on a drilling rig\", IEEE Trans. Ind. Appl., 2013, doi: 10.1109/TIA.2013.2253078.",) * 2),
    ("mansoor95", ("A. Mansoor, W. M. Grady et al., \"Effect of supply voltage harmonics on the input current of single-phase diode bridge rectifier loads\", IEEE Trans. Power Del., vol. 10, no. 3, pp. 1416–1422, 1995, doi: 10.1109/61.400924.",) * 2),
    ("eaton", ("Eaton, \"Adjustable frequency drives and power factor correction capacitors\", Application Note AP040002EN, 2013.",) * 2),
    ("abs", ("ABS, \"Guidance Notes on Control of Harmonics in Electrical Power Systems\", American Bureau of Shipping, 2006.",) * 2),
    ("abb_tg6", ("ABB, \"Technical guide No. 6 – Guide to harmonics with AC drives\", 3AFE64292714 Rev F.",) * 2),
    ("ahf_cat", ("Schneider Electric, \"AccuSine PCS+ – Active Harmonic Filter\", catálogo e folha de dados, 2018 (função de prevenção de ressonância: desliga a injeção na ordem ressonante).",
                 "Schneider Electric, \"AccuSine PCS+ – Active Harmonic Filter\", catalogue and datasheet, 2018 (resonance-avoidance function: disables injection at the resonant order).")),
    ("resi", ("Condensator Dominit, \"RεSI – Resonance Elimination Systems\", catálogo, Brilon, 2023.", "Condensator Dominit, \"RεSI – Resonance Elimination Systems\", brochure, Brilon, Germany, 2023.")),
    ("ieee1584", ("IEEE Std 1584-2018, \"IEEE Guide for Performing Arc-Flash Hazard Calculations\", IEEE, 2018.",) * 2),
]


class Cit:
    def __init__(self):
        self.ordem = []

    def __call__(self, *chaves):
        ns = []
        for k in chaves:
            if k not in self.ordem:
                self.ordem.append(k)
            ns.append(self.ordem.index(k) + 1)
        return "[" + "], [".join(str(n) for n in ns) + "]"


def gerar(lang="pt"):
    L = Idioma(lang); T = L.T; n = L.n
    F = figuras(L); FI = fisicos(L)
    c = Cit(); D = Doc(L)
    ph = "ABC"
    thdv_med = [m3[f]["THDv"] for f in ph]
    val = CASO["validacao"]
    s0, pas = SIM["S0_C200"], SIM["PAS_C200"]
    alt = CASO["alternativas"]; a = alt["ahf_sic_completo"]
    S = SOLS
    p57 = S.get("T_5x3_7_11"); hib = NC["hibrido"]
    c50, c25, c13, c80, cig, cig25, cerr = NC["sic50"], NC["sic25"], NC["sic13"], NC["sic_eta80"], NC["igbt50"], NC["igbt25"], NC["sic50_err"]
    # as frases abaixo afirmam quem cumpre a meta: se um número novo mudar a conclusão, o artigo não gera
    assert max(thd3(c50)) < 5 and max(thd3(c25)) < 5 < min(thd3(c13)) and max(thd3(cig25)) < 5 < min(thd3(cig)), "conclusões do AHF mudaram"
    # erro de fase do controle do AHF na ordem máxima (graus) e atraso equivalente (µs) a partir de eta_comp do modelo
    FASE = lambda e: math.degrees(2 * math.asin((1 - e) / 2))
    TDUS = lambda e: math.radians(FASE(e)) / (2 * PI * 50 * 60) * 1e6
    ETA0 = a.get("eta_comp", 0.95)

    # ---------------- título / resumo ----------------
    D.p(T("Da queima de transformadores à solução instalada: diagnóstico por medição e ATP, filtro sintonizado, "
          "filtro ativo e híbrido em uma estação de bombeamento com ressonância de 2–3 kHz",
          "From transformer failures to an installed solution: measurement- and ATP-based diagnosis, tuned, active and "
          "hybrid filters in a pumping station with a 2–3 kHz resonance"), bold=True, center=True, size=13)
    D.p(T("Guilherme Schallenberger, Norton Valentini, Kauê Carvalho – Electric Consultoria e Serviços (electricservice.com.br)",
          "Guilherme Schallenberger, Norton Valentini, Kauê Carvalho – Electric Consultoria e Serviços (electricservice.com.br)"), center=True, italic=True)
    D.p(T("RESUMO", "ABSTRACT"), bold=True)
    D.p(T(f"Uma companhia de saneamento contratou o diagnóstico de falhas recorrentes em transformadores de uma estação de "
          f"bombeamento de água bruta com três inversores de 500 cv, exigindo distorção harmônica total de tensão (DTT) "
          f"≤ 5 %. Este trabalho documenta o caminho completo, do Termo de Referência à solução física instalável. A medição "
          f"com três analisadores simultâneos mostrou DTT de {L.faixa(thdv_med)} % e uma oscilação de 2–3 kHz, explicada como "
          f"a ressonância paralela entre a indutância da distribuidora e a capacitância da rede de média tensão, excitada pelos "
          f"notches de comutação dos retificadores. O equivalente de Thévenin harmônico foi extraído da medição e o modelo no "
          f"ATP reproduz a DTT medida com erro de até {n(ERRV,1)} ponto percentual. No modelo validado, o filtro de 5ª do projeto "
          f"original atinge {n(pas['A']['THDv'],1)} %; o filtro ativo (AHF), simulado com o conversor e o controle digital "
          f"completos, atinge {L.faixa(thd3(c50),1)} % compensando até a 50ª ordem, cumpre a meta com pouca folga quando limitado à 25ª "
          f"({L.faixa(thd3(c25),1)} %) e a perde limitado à 13ª ({L.faixa(thd3(c13),1)} %); o filtro sintonizado 5ª/7ª/11ª "
          f"atinge {L.faixa(thd3(p57),2) if p57 else '–'} % e o híbrido {L.faixa(thd3(hib),2) if hib else '–'} %. Mostra-se "
          f"ainda que o cálculo usual no domínio da frequência subestima a DTT em até 3 pontos percentuais quando a ressonância "
          f"da MT existe. As soluções são levadas a arranjo físico 2D/3D, especificação de componentes e instalação, e o "
          f"trabalho termina com um roteiro reaplicável a outras estações.",
          f"A water utility requested the diagnosis of recurring transformer failures in a raw-water pumping station with "
          f"three 500 hp drives, with a voltage total harmonic distortion (THDv) target of 5 %. This paper documents the whole "
          f"path, from the Terms of Reference to an installable physical solution. Measurements with three simultaneous "
          f"analysers showed THDv of {L.faixa(thdv_med)} % and a 2–3 kHz oscillation, explained as the parallel resonance "
          f"between the utility inductance and the medium-voltage network capacitance, excited by the rectifier commutation "
          f"notches. The harmonic Thévenin equivalent was extracted from the measurements and the ATP model reproduces the "
          f"measured THDv within {n(ERRV,1)} percentage point. In the validated model the original 5th-harmonic filter reaches "
          f"{n(pas['A']['THDv'],1)} %; the active harmonic filter (AHF), simulated with its full converter and digital control, "
          f"reaches {L.faixa(thd3(c50),1)} % when compensating up to the 50th order, meets the target with little margin when limited to the "
          f"25th ({L.faixa(thd3(c25),1)} %) and misses it when limited to the 13th ({L.faixa(thd3(c13),1)} %); the 5th/7th/11th tuned filter reaches "
          f"{L.faixa(thd3(p57),2) if p57 else '–'} % and the hybrid {L.faixa(thd3(hib),2) if hib else '–'} %. The usual "
          f"frequency-domain calculation is shown to underestimate THDv by up to 3 percentage points when the MV resonance "
          f"exists. The solutions are taken to 2D/3D physical layout, component specification and installation, and the paper "
          f"closes with a procedure that can be reused in other stations."))
    D.p(T("Palavras-chave: filtro sintonizado, filtro ativo de harmônicas, ressonância, notch de comutação, ATP, saneamento, "
          "arranjo físico.", "Keywords: tuned filter, active harmonic filter, resonance, commutation notch, ATP, water utility, physical layout."), italic=True)

    # ---------------- I ----------------
    D.h(T("I. Introdução", "I. Introduction"))
    D.p(T(f"Estações de bombeamento de saneamento concentram grandes inversores de 6 pulsos em barramentos de baixa tensão. "
          f"A distorção resultante é avaliada pelo PRODIST, Módulo 8 {c('prodist')}, e pela IEEE Std 519 {c('ieee519')}; a "
          f"mitigação usual é o filtro sintonizado {c('ieee1531')} ou, cada vez mais, o filtro ativo paralelo. A literatura "
          f"mostra que conversores PWM interagem com a impedância da rede {c('lee', 'xie', 'chen', 'hou')} e que a comutação de "
          f"retificadores excita ressonâncias de alta frequência {c('hoevenaars', 'electrotek')}. Em trabalho anterior "
          f"{c('wolff2023')} os autores mediram que inversores com AFE deslocam a distorção para acima de 3 kHz e que o filtro "
          f"LCL de um AFE comercial ressoa perto de {n(f_lcl/1000,2)} kHz; os pareceres apontaram como lacuna demonstrar a "
          f"interação e a ressonância com dados – e levar o diagnóstico até a solução.",
          f"Water and wastewater pumping stations concentrate large 6-pulse drives on low-voltage buses. The resulting "
          f"distortion is assessed by the Brazilian PRODIST Module 8 {c('prodist')} and by IEEE Std 519 {c('ieee519')}; the "
          f"usual mitigation is the tuned filter {c('ieee1531')} or, increasingly, the shunt active filter. The literature shows "
          f"that PWM converters interact with the grid impedance {c('lee', 'xie', 'chen', 'hou')} and that rectifier "
          f"commutation excites high-frequency resonances {c('hoevenaars', 'electrotek')}. In a previous work {c('wolff2023')} "
          f"the authors measured that AFE drives shift distortion above 3 kHz and that the LCL filter of a commercial AFE "
          f"resonates near {n(f_lcl/1000,2)} kHz; the reviewers pointed out as a gap the demonstration of the interaction and "
          f"of the resonance with data – and taking the diagnosis to a solution."))
    D.p(T("Este trabalho segue um caso real do início ao fim: (i) o problema do cliente e os requisitos contratados; (ii) a "
          "medição e a explicação física da oscilação observada; (iii) o modelo ATP construído e validado pela medição; (iv) a "
          "comparação de filtro sintonizado, filtro ativo com diferentes faixas de ordens e híbrido; (v) a escolha da "
          "construção do sintonizado; (vi) o arranjo físico e a instalação; e (vii) um roteiro prático para reaplicação. Em "
          "todo o texto distingue-se medido de simulado, e os parâmetros sem fonte primária são declarados como premissas.",
          "This paper follows a real case from start to finish: (i) the customer's problem and the contracted requirements; "
          "(ii) the measurement and the physical explanation of the observed oscillation; (iii) the ATP model built and "
          "validated against the measurement; (iv) the comparison of tuned filter, active filter with different order ranges "
          "and hybrid; (v) the choice of the tuned-filter construction; (vi) physical layout and installation; and (vii) "
          "a practical procedure for reuse. Measured and simulated values are always identified, and parameters without a "
          "primary source are declared as assumptions."))

    # ---------------- II problema ----------------
    D.h(T("II. O problema do cliente", "II. The customer's problem"))
    D.p(T(f"A estação ERAB São José (CASAN, Chapecó/SC) registrava falhas recorrentes nos transformadores. O Termo de Referência "
          f"{c('tr')} descreve dois transformadores secos de 1000 kVA, 23,1 kV/380 V, 5,98 %, em paralelo no barramento do "
          f"painel das bombas, que alimenta três bombas de 500 cv com inversores WEG CFW-11 {c('weg')}, uma de 100 cv e uma de 60 cv com "
          f"inversores e duas com soft starters (30 e 75 cv). O escopo contratado tem três entregas: medições com 3, 2 e 1 "
          f"motores; diagnóstico e solução; e projeto executivo (memorial, layout com cotas, esquema, lista de materiais, "
          f"orçamento, barramento de cobre, IHM), segundo NR 10, NBR 5410 {c('nbr5410')}, IEEE 519 e IEC 61000.",
          f"The ERAB São José station (CASAN, Chapecó, Brazil) had recurring transformer failures. The Terms of Reference "
          f"{c('tr')} describe two 1000 kVA, 23.1 kV/380 V, 5.98 % dry-type transformers in parallel on the pump switchboard "
          f"bus, which feeds three 500 hp pumps with WEG CFW-11 drives {c('weg')}, a 100 hp and a 60 hp pump with drives and two soft-"
          f"started motors (30 and 75 hp). The contracted scope has three deliverables: measurements with 3, 2 and 1 motors; "
          f"diagnosis and solution; and detailed design (calculation report, dimensioned layout, schematics, bill of materials, "
          f"budget, copper busbar, HMI) according to NR 10, NBR 5410 {c('nbr5410')}, IEEE 519 and IEC 61000."))
    D.tab(T("Requisitos de desempenho do Termo de Referência", "Performance requirements of the Terms of Reference"),
          [T("Grandeza", "Quantity"), T("Limite", "Limit")],
          [[T("DTT de tensão", "Voltage THD"), "≤ 5 %"], [T("Harmônica individual de tensão", "Individual voltage harmonic"), "≤ 3 %"],
           [T("Ih ímpares h < 11 / 11–17 / 17–23", "Odd Ih h < 11 / 11–17 / 17–23"), "7 / 3,5 / 2,5 %" if lang != "en" else "7 / 3.5 / 2.5 %"],
           [T("Ih pares (mesmas faixas)", "Even Ih (same ranges)"), "3,5 / 1,8 / 1,3 %" if lang != "en" else "3.5 / 1.8 / 1.3 %"]])
    D.p(T("A meta de 5 % é mais severa que os 8 % da IEEE 519 e os 10 % do PRODIST para tensões até 1 kV, e é ela que define "
          "a solução: as alternativas foram julgadas contra 5 % em todas as fases.",
          "The 5 % target is stricter than the 8 % of IEEE 519 and the 10 % of PRODIST for voltages up to 1 kV, and it is the "
          "one that defines the solution: the alternatives were judged against 5 % in all phases."))

    # ---------------- III medição ----------------
    D.h(T("III. Medição", "III. Measurement"))
    D.p(T("Em 05/03/2024, das 09h37 às 11h07, três analisadores Dranetz HDPQ Visa foram instalados simultaneamente no "
          "disjuntor geral, na entrada de um inversor de 500 cv e em um inversor alimentado por gerador (fora do escopo). "
          "Registraram-se as grandezas até a 50ª ordem e capturas de forma de onda, das quais se obteve o espectro até 14 kHz "
          "por bandas de 500 Hz. As capturas têm 512 amostras por ciclo (30,72 kHz), o que limita a análise a 15 kHz. "
          f"O fabricante declara o analisador como classe A da IEC 61000-4-30 {c('iec61000_4_30')}, que mede as harmônicas pelo método da IEC 61000-4-7 {c('iec61000_4_7')}.",
          "On 5 March 2024, from 09:37 to 11:07, three Dranetz HDPQ Visa analysers were installed simultaneously at the main "
          "breaker, at the input of a 500 hp drive and at a generator-fed drive (out of scope). Quantities up to the 50th "
          "order and waveform captures were recorded; the spectrum up to 14 kHz was obtained from the captures in 500 Hz "
          "bands. The captures have 512 samples per cycle (30.72 kHz), which limits the analysis to 15 kHz. "
          f"The manufacturer declares the analyser as IEC 61000-4-30 Class A {c('iec61000_4_30')}, which measures harmonics by the method of IEC 61000-4-7 {c('iec61000_4_7')}."))
    D.tab(T("Medição no disjuntor geral, três inversores em operação", "Measurement at the main breaker, three drives running"),
          [T("Fase", "Phase"), T("DTT (%)", "THDv (%)"), "V5 (%)", "I5 (A)", "THDi (%)", "I1 (A)"],
          [[f, n(m3[f]["THDv"]), n(m3[f]["Vh"]["5"]), n(m3[f]["Ih"]["5"], 0), n(m3[f]["THDi"], 1), n(m3[f]["I1"], 0)] for f in ph])
    D.p(T(f"A DTT medida ({L.faixa(thdv_med)} %) é mais que o dobro da meta do cliente e supera também os limites normativos. "
          f"O espectro das capturas mostra, na fase A, {n(HF['A'][1],1)} V eficazes na banda de 2,0–2,5 kHz e picos nas ordens "
          f"não características {HF['picos_nao_caract_A'].split('(')[1].rstrip(')').replace('ordens ','')}; as fases B e C têm "
          f"ainda componentes de 12–14 kHz. A Fig. {D.nfig + 1} mostra uma captura com os três inversores: a cada comutação da "
          f"ponte a tensão dá um degrau (notch) seguido de uma oscilação amortecida de 2–3 kHz.",
          f"The measured THDv ({L.faixa(thdv_med)} %) is more than twice the customer's target and also exceeds the standard "
          f"limits. The capture spectrum shows, in phase A, {n(HF['A'][1],1)} V rms in the 2.0–2.5 kHz band and peaks at the "
          f"non-characteristic orders {HF['picos_nao_caract_A'].split('(')[1].rstrip(')').replace('ordens ','')}; phases B and "
          f"C also show 12–14 kHz components. Fig. {D.nfig + 1} shows a capture with the three drives: at each bridge "
          f"commutation the voltage steps (notch) and a damped 2–3 kHz oscillation follows."))
    D.fig(os.path.join(AQUI, "figuras", f"fig_onda_medida_{'en' if lang == 'en' else 'pt'}.png"),
          T("Tensão e corrente medidas na fase A do disjuntor geral (05/03/2024 10h54, três inversores, 512 amostras por ciclo) e detalhe dos notches.",
            "Measured phase-A voltage and current at the main breaker (5 March 2024 10:54, three drives, 512 samples per cycle) and detail of the notches."), 12)

    # ---------------- IV explicação ----------------
    D.h(T("IV. O que é a oscilação de 2–3 kHz", "IV. What the 2–3 kHz oscillation is"))
    D.p(T(f"A. Ressonância paralela. Visto do barramento, a indutância da distribuidora ({n(L_rede_bt*1e6,2)} µH referida à "
          f"BT, para {n(scc,0)} MVA de curto-circuito) fica em paralelo com a capacitância da rede de média tensão (cabos e "
          f"eventuais bancos). O circuito LC resultante tem frequência própria f = 1/(2π√LC). Para colocá-la onde foi medida, o "
          f"modelo precisou de {n(cal['C_mt_nf'],0)} nF na MT (PREMISSA ajustada à medição – a distribuidora não dispõe do dado; "
          f"{n(C_bt*1e3,2)} mF vistos da BT), o que dá "
          f"{n(f_res/1000,2)} kHz – ordem de grandeza de menos de 1 km de cabo isolado de 25 kV. Um banco de capacitores na MT "
          f"levaria a ressonância para perto de 1 kHz, o que indica que não há banco relevante no alimentador na condição medida.",
          f"A. Parallel resonance. Seen from the bus, the utility inductance ({n(L_rede_bt*1e6,2)} µH referred to LV, for "
          f"{n(scc,0)} MVA short-circuit power) is in parallel with the medium-voltage network capacitance (cables and any "
          f"capacitor banks). The resulting LC circuit has a natural frequency f = 1/(2π√LC). To place it where it was measured "
          f"the model needed {n(cal['C_mt_nf'],0)} nF at MV (ASSUMPTION fitted to the measurement – the utility does not hold this "
          f"data; {n(C_bt*1e3,2)} mF seen from LV), which gives "
          f"{n(f_res/1000,2)} kHz – the order of magnitude of less than 1 km of 25 kV cable. A capacitor bank at MV would bring "
          f"the resonance close to 1 kHz, which indicates there was no significant bank on the feeder in the measured condition."))
    D.p(T(f"B. Excitação pelos notches. Cada ponte de 6 pulsos comuta 6 vezes por ciclo; durante a comutação duas fases ficam "
          f"em curto pelo retificador e a tensão cai bruscamente (notch) {c('ieee519_92')}. Cada degrau excita o circuito LC, "
          f"que responde com uma oscilação amortecida na sua frequência própria (\"ringing\") – 6 vezes por ciclo em cada um dos "
          f"três inversores. É o mecanismo descrito com retificadores a diodo em {c('hoevenaars', 'electrotek')}. Guias de aplicação "
          f"tratam o notch como mais típico de pontes a tiristor, mas registram que pontes a diodo também o produzem, em menor "
          f"grau, e associam o ringing a sobretensões e desligamentos do barramento CC em carga leve {c('abs')}; fabricantes "
          f"de inversores recomendam reatância de linha e alertam para ressonâncias com capacitores na mesma rede {c('eaton', 'abb_tg6')}.",
          f"B. Excitation by notches. Each 6-pulse bridge commutates 6 times per cycle; during commutation two phases are "
          f"short-circuited through the rectifier and the voltage drops abruptly (notch) {c('ieee519_92')}. Each step excites "
          f"the LC circuit, which answers with a damped oscillation at its natural frequency (ringing) – 6 times per cycle in "
          f"each of the three drives. This is the mechanism described with diode rectifiers in {c('hoevenaars', 'electrotek')}. Application "
          f"guides treat notching as more typical of thyristor bridges, but record that diode bridges also produce it, to a "
          f"lesser extent, and associate ringing with DC-bus overvoltage trips at light load {c('abs')}; drive manufacturers "
          f"recommend line reactance and warn about resonances with capacitors on the same network {c('eaton', 'abb_tg6')}."))
    D.p(T("C. Por que aparecem ordens não características. A ponte de 6 pulsos só emite as ordens 6k±1, mas o ringing é um "
          "surto amortecido que se repete, e o seu espectro preenche todas as ordens próximas da ressonância, com a forma da "
          "curva de ressonância; o desequilíbrio entre fases e a medição fase-neutro reforçam as ímpares múltiplas de 3. Os "
          "picos nas ordens 33–57 são, portanto, a assinatura da ressonância, e não emissão direta dos inversores.",
          "C. Why non-characteristic orders appear. The 6-pulse bridge only emits the 6k±1 orders, but the ringing is a "
          "repeated damped burst whose spectrum fills all orders near the resonance, shaped by the resonance curve; phase "
          "unbalance and the phase-neutral measurement reinforce the odd triplen orders. The peaks at orders 33–57 are therefore "
          "the signature of the resonance, not direct emission from the drives."))
    D.p(T(f"D. Consequências. A tensão de alta frequência sobre os transformadores e os capacitores dos inversores aumenta "
          f"perdas e solicitação de isolação, e componentes de alta frequência entram no barramento CC de inversores a diodo "
          f"{c('moran')}. A relação causal com as falhas dos transformadores não foi provada neste trabalho. O Termo de Referência "
          f"registra apenas \"recorrentes falhas em transformadores\", sem datas nem laudos. As componentes de 12–14 kHz das fases B e C não foram "
          f"explicadas (hipóteses: chaveamento dos inversores pelos capacitores de EMC ou uma segunda ressonância de cabos de BT); a emissão e a "
          f"propagação de distorção acima de 2 kHz são revistas em {c('ronnberg', 'cigre799')}.",
          f"D. Consequences. High-frequency voltage on the transformers and on the drive capacitors increases losses and "
          f"insulation stress, and high-frequency components enter the DC link of diode drives {c('moran')}. A causal link to "
          f"the transformer failures was not proven in this work. The Terms of Reference "
          f"only record \"recurrent transformer failures\", with no dates or failure reports. The 12–14 kHz components of phases B and C were not explained (hypotheses: drive switching through EMC "
          f"capacitors or a second LV-cable resonance); emission and propagation of distortion above 2 kHz are reviewed in "
          f"{c('ronnberg', 'cigre799')}."))

    # ---------------- V modelo ----------------
    D.h(T("V. Equivalente da rede e modelo no ATP", "V. Network equivalent and ATP model"))
    D.p(T(f"A impedância harmônica vista do barramento foi extraída da medição comparando as etapas com dois e três inversores: "
          f"Z_h = −ΔV_h/ΔI_h, supondo tensão de fundo constante {c('kasemuana')}. Para as ordens 5–13 a indutância resultou em "
          f"{n(Lmin,1)}–{n(Lmax,1)} µH (21,9 µH pelos dados de placa) e a tensão de fundo da distribuidora em "
          f"V5 ≈ {n(cal['v_fundo'][5][0],2)} % e V7 ≈ {n(cal['v_fundo'][7][0],2)} %.".replace("21,9", "21,9" if lang != "en" else "21.9"),
          f"The harmonic impedance seen from the bus was extracted from the measurement by comparing the two- and three-drive "
          f"steps: Z_h = −ΔV_h/ΔI_h, assuming constant background voltage {c('kasemuana')}. For orders 5–13 the inductance was "
          f"{n(Lmin,1)}–{n(Lmax,1)} µH (21.9 µH from nameplate data) and the utility background voltage V5 ≈ "
          f"{n(cal['v_fundo'][5][0],2)} % and V7 ≈ {n(cal['v_fundo'][7][0],2)} %."))
    D.p(T(f"O modelo representa a MT com a capacitância do item IV, os dois transformadores de 1000 kVA em ramos separados (cada um com sua dispersão, suas capacitâncias e seus cabos até o barramento, sem transformador equivalente), a assimetria por fase e "
          f"cada inversor com ponte de diodos, indutor CC (3 %, PREMISSA, único valor da varredura 1,5–8 % que reproduz I5 e THDi "
          f"medidos) e capacitor CC (15,8 mF, PREMISSA, na faixa de um inversor similar com dados públicos {c('abb')}).",
          f"The model represents the MV network with the capacitance of section IV, the two 1000 kVA transformers as separate branches (each with its own leakage, capacitances and cables to the bus, with no equivalent transformer), per-phase "
          f"asymmetry and each drive with diode bridge, DC inductor (3 %, ASSUMPTION, the only value of a 1.5–8 % sweep that "
          f"reproduces the measured I5 and THDi) and DC capacitor (15.8 mF, ASSUMPTION, within the range of a similar drive "
          f"with public data {c('abb')})."))
    D.tab(T("Validação – simulado / medido (disjuntor geral, três inversores)", "Validation – simulated / measured (main breaker, three drives)"),
          [T("Fase", "Phase"), T("DTT (%)", "THDv (%)"), "V5 (%)", "I5 (A)", "THDi (%)"],
          [[f, f"{n(val['THDv'][f][0])} / {n(val['THDv'][f][1])}", f"{n(val['V5'][f][0])} / {n(val['V5'][f][1])}",
            f"{val['I5'][f][0]} / {val['I5'][f][1]}", f"{n(val['THDi'][f][0],1)} / {n(val['THDi'][f][1],1)}"] for f in ph])
    nf = D.fig(F["hf"], T("Tensão por banda de 500 Hz (1,5–5,5 kHz): medido e simulado, com e sem a capacitância da MT.",
                          "Voltage per 500 Hz band (1.5–5.5 kHz): measured and simulated, with and without the MV capacitance."))
    D.p(T(f"O erro de DTT é de no máximo {n(ERRV,1)} ponto percentual por fase. Na Fig. {nf} o modelo reproduz a ressonância, mais estreita "
          f"(1,5–3 kHz contra até 3,5 kHz medido) e com amplitude menor ({n(banda(s0,2000),1)} V contra {n(HF['A'][1],1)} V); sem a "
          f"capacitância da MT ela desaparece. Por isso, na faixa de 2–3 kHz as alternativas são comparadas entre si no mesmo modelo.",
          f"The THDv error is at most {n(ERRV,1)} percentage point per phase. In Fig. {nf} the model reproduces the resonance, narrower "
          f"(1.5–3 kHz versus up to 3.5 kHz measured) and with lower amplitude ({n(banda(s0,2000),1)} V versus {n(HF['A'][1],1)} V); "
          f"without the MV capacitance it disappears. Therefore, in the 2–3 kHz range the alternatives are compared with each "
          f"other within the same model."))

    # v1.61.0: mesma rede no programa comercial no domínio da frequência (estudo ET-QEE-133, PTW HI_WAVE, barra do CCM)
    PTW = {"2inv": 9.1, "3inv": 11.7, "3inv_5a": 6.0}          # ET-QEE-133 Fig. 5, 6 e 9 (BUS BT CCM), lidos do PDF
    m2 = MED["DJ_2inv"]["A"]["THDv"]
    D.tab(T("Mesma rede: medição, programa comercial no domínio da frequência e ATP (DTT, %)",
            "Same network: measurement, commercial frequency-domain program and ATP (THDv, %)"),
          [T("Condição", "Condition"), T("Medido (fase A)", "Measured (phase A)"), "PTW HI_WAVE", T("ATP (fase A)", "ATP (phase A)")],
          [[T("2 inversores", "2 drives"), n(m2), n(PTW["2inv"], 1), "–"],
           [T("3 inversores", "3 drives"), n(val["THDv"]["A"][1]), n(PTW["3inv"], 1), n(val["THDv"]["A"][0])],
           [T("3 inversores + 3 × 75 kvar na 5ª (h 4,8)", "3 drives + 3 × 75 kvar 5th (h 4.8)"), "–", n(PTW["3inv_5a"], 1), n(pas["A"]["THDv"])]])
    D.p(T(f"O estudo original {c('et133')} usou os mesmos dados de rede (Celesc 2000 A com X/R 8, dois trafos de 1000 kVA, "
          f"cabos) num programa comercial de rede estática no domínio da frequência, com os inversores como fontes de corrente "
          f"harmônica, a representação usual nesse tipo de estudo {c('ranade')}, e sem a capacitância da MT nem a tensão de fundo. Essa rede foi a referência de dados do modelo no ATP, "
          f"que a refina para baixa e alta frequência, chaveamento e transitórios: capacitância da MT e do trafo, "
          f"ponte de diodos com indutor e capacitor CC, chaveamento dos inversores e tensão de "
          f"fundo medida. Sem filtro o PTW fica 0,4–0,8 ponto abaixo da medição ({n(PTW['3inv'],1)} "
          f"contra {n(val['THDv']['A'][1],1)} %) – resultado bom para um modelo de fontes de corrente. Com o filtro de 5ª a "
          f"diferença cresce: {n(PTW['3inv_5a'],1)} % no PTW contra {n(pas['A']['THDv'],1)} % no ATP. A diferença é física, não "
          f"de dados: o fundo de 5ª da distribuidora ({n(cal['v_fundo'][5][0],2)} %) passa a ser absorvido pelo filtro, as fontes "
          f"de corrente não mudam com a tensão e os notches excitam a ressonância da MT, que o modelo em frequência não tem. "
          f"Para o diagnóstico sem filtro os dois métodos concordam; para dimensionar o filtro com meta apertada (5 %), o "
          f"modelo no tempo calibrado na medição é o que decide.",
          f"The original study {c('et133')} used the same network data (utility 2000 A with X/R 8, two 1000 kVA transformers, "
          f"cables) in a commercial static-network frequency-domain program, with the drives as harmonic current sources, the usual representation in this kind of study {c('ranade')}, and "
          f"without the MV capacitance or the background voltage. That network was the data reference for the ATP model, which "
          f"refines it for low and high frequency, switching and transients: MV and transformer capacitance, "
          f"diode bridge with DC choke and capacitor, drive switching and the measured background voltage. Without filter PTW is 0.4–0.8 point below the measurement "
          f"({n(PTW['3inv'],1)} versus {n(val['THDv']['A'][1],1)} %) – a good result for a current-source model. With the 5th "
          f"filter the gap widens: {n(PTW['3inv_5a'],1)} % in PTW versus {n(pas['A']['THDv'],1)} % in ATP. The gap is physical, "
          f"not a data issue: the utility 5th background ({n(cal['v_fundo'][5][0],2)} %) is now absorbed by the filter, current "
          f"sources do not respond to voltage, and the notches excite the MV resonance, which the frequency model lacks. For "
          f"the diagnosis without filter both methods agree; to size a filter against a tight target (5 %), the time-domain "
          f"model calibrated on the measurement is the one that decides."))

    # ---------------- VI alternativas ----------------
    D.h(T("VI. Alternativas para atingir 5 % (simulação)", "VI. Alternatives to reach 5 % (simulation)"))
    D.h2(T("A. Filtro passivo sintonizado", "A. Passive tuned filter"))
    D.p(T(f"Todos os ramos têm 75 kvar em 380 V, sintonia a 96 % da ordem (4,8; 6,72; 10,56) e capacitores de 690 V, prática "
          f"da Electric para sintonizados em 380–440 V {c('ieee1531', 'ieee18')}. A plataforma de projeto dos autores varre as "
          f"topologias automaticamente; a Fig. {D.nfig + 1} compara o cálculo usual no domínio da frequência (Thévenin indutivo "
          f"com tensão de fundo) com o ATP validado.",
          f"All branches are 75 kvar at 380 V, tuned at 96 % of the order (4.8; 6.72; 10.56), with 690 V capacitors, the "
          f"authors' practice for tuned filters at 380–440 V {c('ieee1531', 'ieee18')}. The authors' design platform sweeps the "
          f"topologies automatically; Fig. {D.nfig + 1} compares the usual frequency-domain calculation (inductive Thévenin "
          f"with background voltage) with the validated ATP model."))
    D.fig(F["opc"], T("DTT com filtro sintonizado: cálculo no domínio da frequência × ATP validado (mesma rede, mesma carga).",
                      "THDv with tuned filter: frequency-domain calculation × validated ATP (same network, same load)."))
    D.tab(T("Topologias do filtro sintonizado (75 kvar por ramo)", "Tuned-filter topologies (75 kvar per branch)"),
          [T("Topologia", "Topology"), T("Q (kvar)", "Q (kvar)"), T("DTT cálculo (%)", "THDv calc. (%)"), T("DTT ATP fase A (%)", "THDv ATP phase A (%)"),
           T("I cap./nominal", "Cap. I/rated"), T("Atende 5 %", "Meets 5 %")],
          [[t["nome"] if lang != "en" else t["nome"].replace("ª", "th").replace("estágios", "steps").replace("última amortecida q 5", "last branch damped, q 5"), n(t["Q"], 0), n(t["thd_banco"]), n(t["thd"]),
            n(t["pior_I_cap"]), T("sim", "yes") if t["atende"] else T("não", "no")] for t in OPC["tabela"]])
    D.p(T(f"Duas lições. Primeira: o cálculo em frequência prevê que até a 5ª pura atende (4,1 %), mas o ATP mostra "
          f"{n(pas['A']['THDv'],1)} % – a ressonância da MT e os notches não estão no modelo indutivo. Segunda: só a topologia "
          f"5ª/7ª/11ª com três ramos de 5ª atende em todas as fases ({L.faixa(thd3(p57),2) if p57 else '–'} %, 375 kvar), com "
          f"pouca folga na fase A. Um ramo passa-alta amortecido sintonizado alto (25ª–30ª) piorou a DTT "
          f"({n(S['E2_P5_HP30']['A']['THDv'],1) if 'E2_P5_HP30' in S else '–'} %), pois cria com a 5ª uma ressonância paralela "
          f"nas ordens 11–13. Os 375 kvar superam o reativo da carga (≈ 297 kvar): os estágios devem acompanhar as bombas ligadas.",
          f"Two lessons. First: the frequency-domain calculation predicts that even the plain 5th filter meets the target "
          f"(4.1 %), but ATP shows {n(pas['A']['THDv'],1)} % – the MV resonance and the notches are not in the inductive model. "
          f"Second: only the 5th/7th/11th topology with three 5th branches meets the target in all phases "
          f"({L.faixa(thd3(p57),2) if p57 else '–'} %, 375 kvar), with little margin in phase A. A damped high-pass branch tuned "
          f"high (25th–30th) worsened THDv ({n(S['E2_P5_HP30']['A']['THDv'],1) if 'E2_P5_HP30' in S else '–'} %), since it "
          f"creates with the 5th branch a parallel resonance at orders 11–13. The 375 kvar exceed the load reactive power "
          f"(≈ 297 kvar): stages must follow the pumps in operation."))

    F_ = {k: _sol(k) for k in ("F1_so_11", "F2_7_11_sem5", "D1_5x3_7_11q5", "R1_HP11_35_q1") if os.path.exists(os.path.join(SOL, k + ".json"))}
    if len(F_) == 4:
        D.p(T(f"Interação entre ramos. Cada ramo sintonizado forma com a rede e com os ramos de ordem inferior uma antirressonância "
              f"logo abaixo da sua sintonia; com todos ligados elas caem entre as ordens características (≈ 6,3ª e 9,4ª), mas um "
              f"ramo superior ligado sem os inferiores amplifica as ordens de baixo: no modelo, só o ramo de 11ª eleva V7 de "
              f"{n(s0['A']['Vh']['7'],1)} para {n(F_['F1_so_11']['A']['Vh']['7'],1)} % e V5 de {n(s0['A']['Vh']['5'],1)} para "
              f"{n(F_['F1_so_11']['A']['Vh']['5'],1)} %; 7ª + 11ª sem a 5ª elevam V5 para {n(F_['F2_7_11_sem5']['A']['Vh']['5'],1)} %. "
              f"O intertravamento é, portanto, parte do projeto: ligar da menor para a maior ordem, desligar na ordem inversa e "
              f"abrir os ramos superiores quando um inferior sai {c('ieee1531')}. Amortecer o ramo de 11ª com resistor em paralelo "
              f"com o reator (q ≈ 5) elimina a antirressonância entre ramos com DTT de {L.faixa(thd3(F_['D1_5x3_7_11q5']),2)} %. "
              f"Um filtro de amortecimento pequeno e isolado (passa-alta amortecido de 35 kvar na 11ª, conceito oferecido "
              f"comercialmente para ressonâncias de alta frequência e notches de conversores {c('resi')}) reduz a banda de "
              f"2,0–2,5 kHz de {n(banda(s0,2000),1)} para {n(banda(F_['R1_HP11_35_q1'],2000),1)} V, mas não toca as ordens baixas "
              f"(DTT {n(F_['R1_HP11_35_q1']['A']['THDv'],1)} %): trata a oscilação, não a meta de 5 %.",
              f"Branch interaction. Each tuned branch forms with the network and the lower-order branches an antiresonance just "
              f"below its tuning; with all branches on they fall between characteristic orders (≈ 6.3 and 9.4), but a higher "
              f"branch energised without the lower ones amplifies the lower orders: in the model, the 11th branch alone raises V7 "
              f"from {n(s0['A']['Vh']['7'],1)} to {n(F_['F1_so_11']['A']['Vh']['7'],1)} % and V5 from {n(s0['A']['Vh']['5'],1)} to "
              f"{n(F_['F1_so_11']['A']['Vh']['5'],1)} %; 7th + 11th without the 5th raise V5 to {n(F_['F2_7_11_sem5']['A']['Vh']['5'],1)} %. "
              f"Interlocking is therefore part of the design: switch on from the lowest to the highest order, off in reverse, and "
              f"trip the higher branches when a lower one drops out {c('ieee1531')}. Damping the 11th branch with a resistor in "
              f"parallel with the reactor (q ≈ 5) removes the inter-branch antiresonance, with THDv of "
              f"{L.faixa(thd3(F_['D1_5x3_7_11q5']),2)} %. A small stand-alone damping filter (35 kvar damped high-pass at the 11th, "
              f"a concept offered commercially for high-frequency resonances and converter notches {c('resi')}) reduces the "
              f"2.0–2.5 kHz band from {n(banda(s0,2000),1)} to {n(banda(F_['R1_HP11_35_q1'],2000),1)} V, but does not touch the low "
              f"orders (THDv {n(F_['R1_HP11_35_q1']['A']['THDv'],1)} %): it treats the oscillation, not the 5 % target."))

    D.h2(T("B. Filtro ativo (AHF)", "B. Active harmonic filter (AHF)"))
    D.p(T(f"O AHF simulado é paralelo, em 3 fases e 3 fios, com {a['n_mod']} módulos de {n(a['I_mod'],0)} A e conversor de 3 "
          f"níveis {c('guzman')}. O modelo tem a ponte com chaves comandadas, o barramento CC com malha de tensão, o filtro LCL e o "
          f"controle digital em MODELS: corrente da carga medida por TC, separação por ordem com DFT deslizante de um ciclo, "
          f"compensação do atraso digital, limites de corrente e modulação PWM. São compensadas as ordens 6k ± 1. LCL, capacitor "
          f"CC, ganhos e tempo morto não são publicados pelos fabricantes e entram como PREMISSA. O caso de referência é SiC a "
          f"{n(a['fs']/1000,0)} kHz com {n(FASE(ETA0),1)}° de erro de fase residual na 50ª.",
          f"The simulated AHF is a shunt, 3-phase 3-wire unit with {a['n_mod']} × {n(a['I_mod'],0)} A modules and a 3-level "
          f"converter {c('guzman')}. The model includes the bridge with controlled switches, the DC bus with its voltage loop, the "
          f"LCL filter and the digital control written in MODELS: load current measured by CTs, per-order extraction with a one-cycle "
          f"sliding DFT, digital-delay compensation, current limits and PWM. Orders 6k ± 1 are compensated. The LCL, DC capacitor, "
          f"gains and dead time are not published by manufacturers and enter as ASSUMPTIONS. The reference case is SiC at "
          f"{n(a['fs']/1000,0)} kHz with {n(FASE(ETA0),1)}° of residual phase error at the 50th."))
    def _lin(lab, d):
        return [lab, L.faixa(thd3(d), 2), L.faixa([d[k]["THDi"] for k in "ABC"], 1), n(d["A"]["Vh"]["5"]), n(banda(d, 2000), 1)]
    linhas = [_lin(T("Sem filtro", "No filter"), s0),
              _lin(T(f"SiC, até a 50ª, fase {n(FASE(ETA0),1)}°", f"SiC, up to the 50th, phase {n(FASE(ETA0),1)}°"), c50),
              _lin(T(f"SiC, até a 50ª, fase {n(FASE(0.80),1)}°", f"SiC, up to the 50th, phase {n(FASE(0.80),1)}°"), c80),
              _lin(T("SiC, até a 25ª", "SiC, up to the 25th"), c25),
              _lin(T("SiC, até a 13ª", "SiC, up to the 13th"), c13),
              _lin(T("SiC, até a 50ª, erro no controle (L −20 %, TC −1 %)", "SiC, up to the 50th, control error (L −20 %, CT −1 %)"), cerr),
              _lin(T("IGBT 20 kHz, até a 25ª", "IGBT 20 kHz, up to the 25th"), cig25)]
    D.tab(T(f"Filtro ativo de {a['n_mod']} módulos – resultados do modelo completo (faixa das três fases)",
            f"{a['n_mod']}-module active filter – full-model results (range of the three phases)"),
          [T("Caso", "Case"), T("DTT (%)", "THDv (%)"), T("DHT da corrente da rede (%)", "Grid-current THDi (%)"), T("V5 fase A (%)", "V5 phase A (%)"),
           T("2,0–2,5 kHz (V)", "2.0–2.5 kHz (V)")], linhas)
    D.p(T(f"A faixa de ordens decide a folga. Até a 50ª a DTT fica em {L.faixa(thd3(c50),2)} %. Limitado à 25ª fica em "
          f"{L.faixa(thd3(c25),2)} %, ainda dentro da meta mas com pouca margem, e à 13ª em {L.faixa(thd3(c13),2)} %, fora dela, embora a DHT "
          f"da corrente da rede continue baixa ({L.faixa([c25[k]['THDi'] for k in 'ABC'],1)} e {L.faixa([c13[k]['THDi'] for k in 'ABC'],1)} %). "
          f"O que sobra é a faixa da ressonância, que o filtro limitado não compensa: a banda de 1,5–2,0 kHz tem {n(banda(s0,1500),1)} V "
          f"sem filtro, {n(banda(c50,1500),1)} V com o filtro até a 50ª e {n(banda(c25,1500),1)} V com o filtro até a 25ª. Um limite só de "
          f"corrente não mostra esse efeito; a meta em tensão mostra. O filtro simulado detecta corrente; para amortecer ressonância de rede "
          f"a literatura propõe o filtro ativo com detecção de tensão {c('akagi')}.",
          f"The order range decides the margin. Up to the 50th the THDv stays at {L.faixa(thd3(c50),2)} %. Limited to the 25th it stays at "
          f"{L.faixa(thd3(c25),2)} %, still within the target but with little margin, and to the 13th at {L.faixa(thd3(c13),2)} %, outside "
          f"it, although the grid-current THDi remains low ({L.faixa([c25[k]['THDi'] for k in 'ABC'],1)} and "
          f"{L.faixa([c13[k]['THDi'] for k in 'ABC'],1)} %). What remains is the resonance range, which the limited filter does not "
          f"compensate: the 1.5–2.0 kHz band has {n(banda(s0,1500),1)} V without filter, {n(banda(c50,1500),1)} V with the filter up to "
          f"the 50th and {n(banda(c25,1500),1)} V with the filter up to the 25th. A current-only limit does not reveal this effect; the "
          f"voltage target does. The simulated filter detects current; to damp a network resonance the literature proposes the "
          f"voltage-detection active filter {c('akagi')}."))
    D.p(T(f"O erro de fase e o erro de parâmetros do controle pesam menos que a faixa de ordens: com {n(FASE(0.80),1)}° na 50ª "
          f"({n(TDUS(0.80),1)} µs) a DTT passa a {L.faixa(thd3(c80),2)} %, e com a indutância suposta pelo controle 20 % menor e o TC com "
          f"−1 % ela fica em {L.faixa(thd3(cerr),2)} %. Com conversor IGBT de 20 kHz, usando o filtro de saída medido numa unidade de "
          f"150 A, o resultado até a 25ª é {L.faixa(thd3(cig25),2)} %, equivalente ao do SiC na mesma faixa. Até a 50ª o mesmo modelo dá "
          f"{L.faixa(thd3(cig),2)} %: o capacitor de saída maior, necessário para filtrar o chaveamento de 20 kHz, leva a ressonância do "
          f"filtro de saída com a rede para perto da 47ª, dentro da faixa compensada, e o módulo passa a injetar corrente nessas ordens. "
          f"A técnica usual é o amortecimento ativo por realimentação de corrente {c('wang')}, mas o ajuste do equipamento real não é publicado; por isso o número até a 50ª é uma "
          f"sensibilidade do modelo, e não um veredito sobre a tecnologia. Na prática, o ajuste por ordem deve ser verificado por medição "
          f"de tensão no comissionamento {c('xie', 'hou')}. Há filtros com função de prevenção de ressonância que desligam a injeção na "
          f"ordem ressonante {c('ahf_cat')}; nesta rede isso equivale a reduzir a faixa de ordens e, portanto, a folga sobre a meta.",
          f"The phase error and the control parameter error matter less than the order range: with {n(FASE(0.80),1)}° at the 50th "
          f"({n(TDUS(0.80),1)} µs) THDv becomes {L.faixa(thd3(c80),2)} %, and with the inductance assumed by the control 20 % lower and a "
          f"−1 % CT error it stays at {L.faixa(thd3(cerr),2)} %. With a 20 kHz IGBT converter, using the output filter measured on a "
          f"150 A unit, the result up to the 25th is {L.faixa(thd3(cig25),2)} %, equivalent to SiC over the same range. Up to the 50th "
          f"the same model gives {L.faixa(thd3(cig),2)} %: the larger output capacitor, needed to filter 20 kHz switching, brings the "
          f"resonance of the output filter with the network close to the 47th, inside the compensated range, and the module starts "
          f"injecting current at those orders. The usual technique is active damping by current feedback {c('wang')}, but the setting of the real equipment is not published; the "
          f"figure up to the 50th is therefore a model sensitivity, not a verdict on the technology. In practice the per-order setting "
          f"must be verified by voltage measurement at commissioning {c('xie', 'hou')}. Some filters have a resonance-avoidance function "
          f"that disables injection at the resonant order {c('ahf_cat')}; in this network that is equivalent to reducing the order range "
          f"and therefore the margin to the target."))

    D.h2(T("C. Híbrido", "C. Hybrid"))
    D.p(T(f"O passivo absorve a 5ª e a 7ª, e um AHF pequeno (2 módulos, até a 13ª) completa o restante: "
          f"{L.faixa(thd3(hib),2) if hib else '–'} %, sem depender das ordens altas no filtro ativo; os dois módulos trabalham no limite de corrente, e um terceiro dá reserva.",
          f"The passive filter absorbs the 5th and 7th and a small AHF (2 modules, up to the 13th) completes the rest: "
          f"{L.faixa(thd3(hib),2) if hib else '–'} %, without relying on high orders in the active filter; the two modules run at their current limit, and a third one adds reserve."))
    D.fig(F["alt"], T("DTT simulada das alternativas (barra = pior fase; traços = três fases).", "Simulated THDv of the alternatives (bar = worst phase; ticks = three phases)."))

    # ---------------- efeito nos inversores (v1.61.0) ----------------
    _lj = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "linkcc.json")
    LC = json.load(open(_lj, encoding="utf-8")) if os.path.exists(_lj) else {}
    if {"S0", "P5x3_7_11", "P5x3_7_11q5", "P5x3_7_11q1", "S0_carga20", "P5x3_7_11q5_carga20"} <= set(LC):
        s0, f3, fq, f1 = LC["S0"], LC["P5x3_7_11"], LC["P5x3_7_11q5"], LC["P5x3_7_11q1"]
        l0, lq = LC["S0_carga20"], LC["P5x3_7_11q5_carga20"]
        D.h2(T("D. Efeito da oscilação e do filtro nos inversores", "D. Effect of the oscillation and of the filter on the drives"))
        D.p(T(f"Corrigir a 5ª, a 7ª e a 11ª não basta se a oscilação de 2–2,5 kHz continuar. Por isso, o mesmo modelo ATP mediu o "
              f"barramento CC dos inversores. Notches com ringing já causaram falhas de inversores CA em barramentos fracos "
              f"{c('hoevenaars13')}, {c('hoevenaars')}. Neste caso, porém, a oscilação tem cerca de 1 % da tensão: a tensão de "
              f"linha de pico fica em {n(s0['Vll_pico_pu'],3)} pu sem filtro e em {n(lq['Vll_pico_pu'],3)} pu a 20 % de carga com "
              f"filtro, e o barramento CC chega no máximo a {n(lq['Vdc_max_V'],0)} V – longe do desarme por sobretensão. "
              f"O inversor não queima por ela; o efeito do filtro é outro. Com a tensão senoidal, o retificador conduz em pulsos "
              f"mais estreitos: a tensão CC sobe de {n(s0['Vdc_med_V'],0)} para {n(f3['Vdc_med_V'],0)} V e a corrente de 360 Hz nos "
              f"capacitores CC sobe de {n(s0['Icap_360_A'],0)} para {n(f3['Icap_360_A'],0)} A (os três inversores somados), cerca "
              f"de +{n(100*(f3['Icap_360_A']/s0['Icap_360_A']-1),0)} %. É o efeito que pouco se comenta: o filtro melhora a rede e "
              f"aumenta a solicitação do capacitor eletrolítico, cuja vida depende da corrente de ondulação e da temperatura. "
              f"A base física é conhecida: tensão com topo achatado reduz a distorção da corrente de retificadores a diodo e tensão "
              f"com pico a aumenta – a fase das harmônicas de tensão decide {c('mansoor95')}. "
              f"O aumento não é um defeito do filtro: a tensão achatada pela própria distorção aliviava os capacitores, e com o "
              f"filtro o inversor volta perto da condição senoidal para a qual foi projetado. "
              f"A corrente acima de 1 kHz que entra nos inversores também sobe ({n(s0['Iinv_hf_rms_A'],0)} → "
              f"{n(f3['Iinv_hf_rms_A'],0)} A); a 11ª amortecida a reduz ({n(fq['Iinv_hf_rms_A'],0)} A com q 5, "
              f"{n(f1['Iinv_hf_rms_A'],0)} A com q 1) e baixa a banda de 2–2,5 kHz de {n(s0['banda_2k_V'],1)} para "
              f"{n(fq['banda_2k_V'],1)} e {n(f1['banda_2k_V'],1)} V. A forma de mitigar a oscilação junto com o filtro é, portanto, o "
              f"ramo mais alto amortecido. O q 1 amortece mais, mas devolve parte da 11ª (DTT {n(f1['THDv_A'])} %); o q 5 atende a "
              f"meta e reduz a oscilação à metade. Como o fabricante do inversor não publica a capacitância nem a corrente de "
              f"ondulação admissível, a verificação é de campo: no comissionamento, medir a ondulação da tensão CC (osciloscópio "
              f"com ponta diferencial) e a temperatura dos capacitores, com e sem o filtro, à carga nominal.",
              f"Correcting the 5th, 7th and 11th is not enough if the 2–2.5 kHz oscillation remains, so the same ATP model measured "
              f"the drives' DC bus. Notches with ringing have caused AC-drive failures on weak buses {c('hoevenaars13')}, "
              f"{c('hoevenaars')}. Here, however, the oscillation is about 1 % of the voltage: the peak line voltage is "
              f"{n(s0['Vll_pico_pu'],3)} pu without filter and {n(lq['Vll_pico_pu'],3)} pu at 20 % load with filter, and the DC bus "
              f"reaches at most {n(lq['Vdc_max_V'],0)} V – far from the overvoltage trip. The drive does not fail because of it; "
              f"the filter's effect is a different one. With a sinusoidal voltage the rectifier conducts in narrower pulses: the DC "
              f"voltage rises from {n(s0['Vdc_med_V'],0)} to {n(f3['Vdc_med_V'],0)} V and the 360 Hz current in the DC capacitors "
              f"rises from {n(s0['Icap_360_A'],0)} to {n(f3['Icap_360_A'],0)} A (three drives together), about "
              f"+{n(100*(f3['Icap_360_A']/s0['Icap_360_A']-1),0)} %. This is the seldom-discussed effect: the filter improves the "
              f"network and increases the stress on the electrolytic capacitor, whose life depends on ripple current and "
              f"temperature. The physical basis is known: a flat-topped voltage reduces the current distortion of diode rectifiers "
              f"and a peaked one increases it – the phase of the voltage harmonics decides {c('mansoor95')}. "
              f"The increase is not a filter defect: the voltage flattened by the distortion itself was relieving the "
              f"capacitors, and with the filter the drive returns close to the sinusoidal condition it was designed for. "
              f"The current above 1 kHz entering the drives also rises ({n(s0['Iinv_hf_rms_A'],0)} → "
              f"{n(f3['Iinv_hf_rms_A'],0)} A); the damped 11th reduces it ({n(fq['Iinv_hf_rms_A'],0)} A with q 5, "
              f"{n(f1['Iinv_hf_rms_A'],0)} A with q 1) and lowers the 2–2.5 kHz band from {n(s0['banda_2k_V'],1)} to "
              f"{n(fq['banda_2k_V'],1)} and {n(f1['banda_2k_V'],1)} V. Mitigating the oscillation together with the filter is "
              f"therefore done by damping the highest branch. q 1 damps more but gives back part of the 11th (THDv "
              f"{n(f1['THDv_A'])} %); q 5 meets the target and halves the oscillation. Since the drive manufacturer does not publish the capacitance or the "
              f"allowable ripple current, the check is done in the field: at commissioning, measure the DC-voltage ripple "
              f"(oscilloscope with differential probe) and the capacitor temperature, with and without the filter, at rated load."))
        D.p(T("A ressonância própria do barramento CC não coincide com o fenômeno medido. Com o indutor CC de 3 % (≈ 61 µH por "
              "inversor) e o capacitor de ≈ 15,8 mF (PREMISSA de 40 µF/kW), o laço retificador–barramento ressoa em ≈ 163 Hz; "
              "somando o trafo, a rede e os cabos vistos pelos três inversores em paralelo, ≈ 90 Hz (1,5ª). Em kHz o capacitor "
              "CC é um curto e o indutor CC bloqueia: o barramento CC não participa dos 2–2,5 kHz, que é a capacitância da MT "
              "com a indutância da distribuidora. Os 90 Hz ficam abaixo da 6ª do lado CC (360 Hz) e não são excitados pela "
              "operação normal. Quem os excita é o desequilíbrio de tensão, que põe 120 Hz no barramento e devolve 3ª "
              "harmônica à rede. A antirressonância do filtro em 4,28ª (257 Hz) aparece no lado CC em 197 e 317 Hz, longe dos "
              "90 Hz. No ATP, o pico do espectro da tensão CC fica em 120 Hz sem filtro, pelo desequilíbrio medido, e em 360 Hz com filtro.",
              "The DC-bus own resonance does not coincide with the measured phenomenon. With the 3 % DC choke (≈ 61 µH per "
              "drive) and the ≈ 15.8 mF capacitor (ASSUMPTION of 40 µF/kW), the rectifier–DC bus loop resonates at ≈ 163 Hz; "
              "adding the transformer, network and cables seen by the three drives in parallel, ≈ 90 Hz (1.5th). At kHz the DC "
              "capacitor is a short and the DC choke blocks: the DC bus does not take part in the 2–2.5 kHz, which is the MV "
              "capacitance with the utility inductance. The 90 Hz is below the DC-side 6th (360 Hz) and is not excited in "
              "normal operation. What excites it is voltage unbalance, which puts 120 Hz on the bus and returns 3rd harmonic "
              "to the network. The filter's antiresonance at the 4.28th (257 Hz) appears on the DC side at 197 and 317 Hz, far "
              "from 90 Hz. In ATP the peak of the DC-voltage spectrum is at 120 Hz without filter, due to the measured unbalance, and at 360 Hz with filter."))

    # ---------------- VII construção ----------------
    D.h(T("VII. Construção do filtro sintonizado", "VII. Tuned-filter construction"))
    D.p(T(f"Com a topologia definida, a construção é escolha de engenharia com base na solicitação dos componentes. A plataforma "
          f"compara quatro construções usadas pelos autores: reator trifásico ou três monofásicos por ramo {c('iec60076_6')}, "
          f"combinados com capacitor trifásico seco autorregenerativo de polipropileno metalizado (ex. série F de 690 V) "
          f"{c('iec60831')} ou trifásico impregnado em óleo, não autorregenerativo {c('iec60931')}. A referência de construção "
          f"robusta é um filtro de 5ª de 300 kvar, 440 V, fornecido pelos autores em 2019 a uma indústria de pneus: 9 reatores "
          f"monofásicos de 0,2331 mH/214 A e 3 capacitores trifásicos impregnados de 210 kvar/652 V com sobrecaixa, em painel "
          f"1000 × 1000 × 2300 mm de ≈ 900 kg.",
          f"With the topology defined, the construction is an engineering choice based on component stress. The platform "
          f"compares four constructions used by the authors: three-phase reactor or three single-phase reactors per branch "
          f"{c('iec60076_6')}, combined with a dry self-healing metallised-polypropylene three-phase capacitor (e.g. 690 V F "
          f"series) {c('iec60831')} or an oil-impregnated non-self-healing three-phase capacitor {c('iec60931')}. The robust "
          f"reference is a 300 kvar, 440 V 5th-harmonic filter supplied by the authors in 2019 to a tyre plant: 9 single-phase "
          f"0.2331 mH/214 A reactors and 3 oil-impregnated 210 kvar/652 V three-phase capacitors with protective housing, in a "
          f"1000 × 1000 × 2300 mm, ≈ 900 kg panel."))
    D.tab(T("Construções comparadas", "Constructions compared"),
          [T("Construção", "Construction"), T("Vantagem", "Advantage"), T("Limitação", "Limitation")],
          [[T("Reator tri + capacitor seco", "3-ph reactor + dry capacitor"), T("compacto, leve, menor custo", "compact, light, lowest cost"), T("menor margem térmica do capacitor", "lower capacitor thermal margin")],
           [T("3 reatores mono + capacitor seco", "3 × 1-ph reactors + dry capacitor"), T("sem acoplamento entre fases, troca por fase", "no phase coupling, per-phase replacement"), T("mais espaço e conexões", "more space and connections")],
           [T("Reator tri + capacitor em óleo", "3-ph reactor + oil capacitor"), T("capacitor com maior capacidade térmica", "capacitor with higher thermal capability"), T("maior peso; proteção por sobrepressão", "heavier; overpressure protection")],
           [T("3 reatores mono + capacitor em óleo", "3 × 1-ph reactors + oil capacitor"), T("a mais robusta (serviço pesado)", "most robust (heavy duty)"), T("maior volume, peso e custo", "largest volume, weight and cost")]])
    pior = max(t["pior_I_cap"] for t in OPC["tabela"] if t["nome"].startswith("5ª + 7ª + 11ª (3"))
    D.p(T(f"Na topologia escolhida, a corrente eficaz do capacitor chega a {n(pior)} × a nominal, dentro dos 1,35 da IEEE Std 18 "
          f"{c('ieee18')}, e a regra fixa da plataforma indica a construção padrão; a robusta é recomendada quando a corrente "
          f"passa de 1,2 × ou a tensão de pico de 1,1 ×. A escolha final fica com o engenheiro – em saneamento, com operação "
          f"contínua e tensão de fundo da distribuidora, a construção robusta é uma opção defensável.",
          f"In the chosen topology the capacitor rms current reaches {n(pior)} × rated, within the 1.35 of IEEE Std 18 "
          f"{c('ieee18')}, and the platform's fixed rule points to the standard construction; the robust one is recommended "
          f"when the current exceeds 1.2 × or the peak voltage 1.1 ×. The final choice is the engineer's – in water utilities, "
          f"with continuous operation and utility background voltage, the robust construction is a defensible option."))

    # ---------------- VIII arranjo físico ----------------
    D.h(T("VIII. Arranjo físico", "VIII. Physical layout"))
    D.p(T(f"As duas soluções foram levadas a projeto executivo pela mesma plataforma, que gera memorial, desenhos 2D/3D, "
          f"esquema, listas e as verificações de projeto da NBR IEC 61439-1 {c('iec61439')}.",
          f"Both solutions were taken to detailed design by the same platform, which generates calculation report, 2D/3D "
          f"drawings, schematics, lists and the IEC 61439-1 design verifications {c('iec61439')}."))
    import re as _re
    def _dims(k, en=False):
        d, pk = FI.get("dim_" + k), FI.get("perdas_" + k)
        if not d:
            return "[TO COMPLETE]" if en else "[A COMPLETAR]"
        return (f"{d[3]} {'columns' if en else 'colunas'}, {d[0]} × {d[1]} × {d[2]} mm" +
                (f", {n(pk)} kW" if pk else ""))
    _mr = _re.search(r"resistor ([\d.]+) Ω por fase.*?perdas no resistor: ([\d.]+) kW em operação.*?([\d.]+) kW no espectro de projeto",
                     FI.get("res_q", ""))
    _R, _Pop, _Ppr = (float(_mr.group(1)), float(_mr.group(2)), float(_mr.group(3))) if _mr else (None, None, None)
    _ar = _re.search(r"Terminais de entrada[^|]*\| proteção a montante do cliente \| ([\d.]+) kA \| (\d+) ms \| ([\d.]+) cal/cm²",
                     FI.get("res_s", "") or FI.get("res_q", ""))
    FI["arco"] = (float(_ar.group(1)), int(_ar.group(2)), float(_ar.group(3))) if _ar else None
    _rtxt = (f" O resistor do ramo de 11ª ({n(_R,3)} Ω por fase, em paralelo com o reator) dissipa {n(_Pop)} kW em operação e "
             f"{n(_Ppr)} kW no espectro de projeto. Pela prática dos autores ele fica fora do painel, numa caixa aletada sobre o teto com ventilação "
             f"natural, dimensionada por este valor, e não entra na térmica interna; especifica-se resistor de grade de "
             f"baixa indutância com 1,5 × a potência do espectro de projeto.") if _R else ""
    _rtxe = (f" The 11th-branch resistor ({n(_R,3)} Ω per phase, in parallel with the reactor) dissipates {n(_Pop)} kW in "
             f"operation and {n(_Ppr)} kW with the design spectrum. Following the authors' practice it sits outside the panel, in a finned box on the roof "
             f"with natural ventilation sized for this value, and does not enter the internal thermal balance; a "
             f"low-inductance grid resistor rated at 1.5 × the design-spectrum power is specified.") if _R else ""
    D.p(T("A. Filtro sintonizado 5ª/7ª/11ª, 375 kvar, em duas variantes. Cinco estágios de 75 kvar, cada um com "
          "seccionadora-fusível, contator, reator, capacitor de 690 V, 3 TCs e um multimedidor de proteção na porta que "
          "desliga o estágio por sobrecorrente ou harmônicas, mais controlador de fator de potência e intertravamento da "
          "sequência de manobra (5ª → 7ª → 11ª), seguindo o arranjo do modelo de filtro de 5ª de 225 kvar dos autores (IP42, "
          f"entrada por baixo, afastamentos 1,0 m na frente e 0,5 m atrás). A variante toda sintonizada (DTT {n(_thdA('T_5x3_7_11'))} % no ATP) "
          f"resulta em {_dims('s')} de perdas; a variante com a 11ª amortecida q 5 ({n(_thdA('D1_5x3_7_11q5'))} %, oscilação de 2–2,5 kHz um pouco menor "
          f"e sem a antirressonância entre ramos) resulta em {_dims('q')}.{_rtxt} A escolha entre as duas é do projetista: a "
          "sintonizada é mais simples e tem menos perdas; a amortecida trata também a oscilação medida.",
          "A. 5th/7th/11th tuned filter, 375 kvar, in two variants. Five 75 kvar stages, each with fuse-switch, contactor, "
          "reactor, 690 V capacitor, 3 CTs and a protection meter on the door that trips the stage on overcurrent or "
          "harmonics, plus power-factor controller and switching-sequence interlock (5th → 7th → 11th), following the "
          "authors' 225 kvar 5th-filter layout (IP42, bottom entry, 1.0 m front and 0.5 m rear clearances). The fully tuned "
          f"variant (THDv {n(_thdA('T_5x3_7_11'))} % in ATP) results in {_dims('s', True)} of losses; the variant with the 11th damped at q 5 "
          f"({n(_thdA('D1_5x3_7_11q5'))} %, half the 2–2.5 kHz oscillation and no inter-branch antiresonance) results in {_dims('q', True)}.{_rtxe} "
          "The choice is the designer's: the tuned one is simpler and has lower losses; the damped one also treats the "
          "measured oscillation."))
    if FI.get("ban3d"):
        D.fig(FI["ban3d"], T("Filtro sintonizado – vista 3D gerada pela plataforma.", "Tuned filter – 3D view generated by the platform."), 6)
    D.p(T("B. Filtro ativo 6 × 150 A SiC (900 A). Um gabinete 800 × 800 mm com os módulos em rack vertical, IHM fixa na porta, "
          "um disjuntor geral e barramento vertical traseiro, sem comando externo; ventilação frente-trás pelos ventiladores "
          "dos módulos (≥ 312 m³/h por módulo, por balanço térmico). A plataforma acusa como pontos de atenção a capacidade "
          "de pico por módulo, a poeira (grau de poluição 2) e a sala sem climatização (≤ 40 °C sem redução).",
          "B. 6 × 150 A SiC active filter (900 A). One 800 × 800 mm cabinet with the modules in a vertical rack, HMI fixed on "
          "the door, one main breaker and rear vertical busbar, no external control; front-to-rear ventilation by the module "
          "fans (≥ 312 m³/h per module, by heat balance). The platform flags as attention points the per-module peak capability, "
          "dust (pollution degree 2) and the non-air-conditioned room (≤ 40 °C without derating)."))
    D.fig(FI.get("ahf3d"), T("Filtro ativo 6 × 150 A – vista 3D com a porta aberta, gerada pela plataforma.",
                             "6 × 150 A active filter – 3D view with door open, generated by the platform."), 5)

    # ---------------- IX instalação ----------------
    D.h(T("IX. Instalação", "IX. Installation"))
    D.p(T(f"O filtro é ligado ao barramento de 380 V por alimentador dimensionado pela NBR 5410 {c('nbr5410')} para a corrente "
          f"de projeto sem sobrecarga, verificado ao curto-circuito pelo critério adiabático com o instantâneo do disjuntor "
          f"(50 ms) e com energia incidente calculada pela IEEE 1584 {c('ieee1584')}"
          + (f"; com a proteção da CASAN a montante eliminando em {FI['arco'][1]} ms, os terminais de entrada ficam com "
             f"{n(FI['arco'][2],1)} cal/cm² ({n(FI['arco'][0],1)} kA de arco), categoria 3, e o barramento após o disjuntor geral "
             f"(50 ms) com cerca de metade" if FI.get("arco") else "") + f". Para o AHF, os TCs ficam do lado da rede, "
          f"englobando toda a carga (4000/5 A, classe 0,5). A distância do painel das bombas ao local disponível foi estimada "
          f"pelas fotografias georreferenciadas (≈ 39 m, PREMISSA a confirmar em campo). A plataforma gera a planta, o modelo BIM (IFC) e as "
          f"rotas de força, proteção e sinais com os afastamentos de operação (Fig. {D.nfig + 1}); a "
          f"sala desenhada é PREMISSA e deve ser ajustada ao levantamento do local.",
          f"The filter is connected to the 380 V bus by a feeder sized per NBR 5410 {c('nbr5410')} for the design current "
          f"without overload, checked for short circuit by the adiabatic criterion with the breaker instantaneous trip (50 ms) "
          f"and with incident energy per IEEE 1584 {c('ieee1584')}"
          + (f"; with the CASAN upstream protection clearing in {FI['arco'][1]} ms, the incoming terminals reach "
             f"{n(FI['arco'][2],1)} cal/cm² ({n(FI['arco'][0],1)} kA arcing current), category 3, and the bus after the main "
             f"breaker (50 ms) about half of that" if FI.get("arco") else "") + f". For the AHF, the CTs are on the grid side, enclosing the "
          f"whole load (4000/5 A, class 0.5). The distance from the pump switchboard to the available location was estimated "
          f"from geotagged photographs (≈ 39 m, ASSUMPTION to be confirmed on site). The platform generates the plan, the BIM model "
          f"(IFC) and the power, protective and signal routes with operating clearances (Fig. {D.nfig + 1}); "
          f"the room drawn is an ASSUMPTION and must be adjusted to the site survey."))
    _pl = glob.glob(os.path.join(AQUI, "figuras", "fig_planta_instalacao.png")) or \
        glob.glob(os.path.join(FI.get("banq") or FI.get("ban") or "", "07_Instalacao", "_bim_planta_*.png"))   # planta sem os arcos de porta (REQ-DOC-021)
    D.fig(_pl[0] if _pl else None, T("Planta de instalação do filtro sintonizado gerada pela plataforma: painel existente, painel do filtro, "
                                     "faixas livres de operação na frente e atrás (sala = PREMISSA).",
                                     "Installation plan of the tuned filter generated by the platform: existing switchboard, filter panel, "
                                     "front and rear operating clearances (room = ASSUMPTION)."), 12)

    # ---------------- X roteiro ----------------
    D.h(T("X. Roteiro prático para outras estações", "X. Practical procedure for other stations"))
    D.lista([T("Ler o Termo de Referência e fixar a meta (DTT, Vh, Ih) e o ponto de avaliação antes de medir.",
               "Read the Terms of Reference and fix the target (THDv, Vh, Ih) and the assessment point before measuring."),
             T("Medir em etapas (3, 2 e 1 inversores) com analisadores simultâneos e capturas de forma de onda, não só até a 50ª.",
               "Measure in steps (3, 2 and 1 drives) with simultaneous analysers and waveform captures, not only up to the 50th."),
             T("Extrair o Thévenin harmônico das etapas (Z_h = −ΔV_h/ΔI_h) e a tensão de fundo da distribuidora.",
               "Extract the harmonic Thévenin from the steps (Z_h = −ΔV_h/ΔI_h) and the utility background voltage."),
             T("Procurar picos em ordens não características entre 2 e 4 kHz: indicam ressonância excitada por notches.",
               "Look for peaks at non-characteristic orders between 2 and 4 kHz: they indicate a notch-excited resonance."),
             T("Pedir à distribuidora a capacitância do alimentador (cabos e bancos) ou estimá-la pela frequência medida.",
               "Ask the utility for the feeder capacitance (cables and banks) or estimate it from the measured frequency."),
             T("Validar um modelo no domínio do tempo (DTT por fase dentro de 0,5 p.p.) antes de comparar soluções.",
               "Validate a time-domain model (per-phase THDv within 0.5 p.p.) before comparing solutions."),
             T("Não confiar só no cálculo em frequência quando há ressonância de MT: aqui ele errou em até 3 p.p.",
               "Do not rely only on frequency-domain calculation when there is an MV resonance: here it erred by up to 3 p.p."),
             T("No passivo, preferir 5ª/7ª/11ª a passa-alta sintonizado alto; conferir capacitor pela IEEE 18 e o reativo nas cargas parciais.",
               "For passive filters, prefer 5th/7th/11th over a high-tuned high-pass; check capacitors per IEEE 18 and the reactive power at partial load."),
             T("Em filtros de várias ordens, intertravar a sequência (5ª→7ª→11ª; desligar na ordem inversa) e considerar o ramo mais alto amortecido.",
               "In multi-order filters, interlock the sequence (5th→7th→11th; off in reverse) and consider damping the highest branch."),
             T("No AHF, simular com o erro de fase por ordem do equipamento real e pedir ao fabricante o método de ajuste de fase e a ordem máxima efetiva.",
               "For AHFs, simulate with the per-order phase error of the real equipment and ask the manufacturer for the phase-adjustment method and the effective maximum order."),
             T("Quando a meta é apertada, avaliar o híbrido (passivo nas ordens baixas + AHF pequeno).",
               "When the target is tight, assess the hybrid (passive at low orders + small AHF)."),
             T("Levar a solução a projeto executivo: construção, painel 2D/3D, verificações da IEC 61439, alimentador e instalação.",
               "Take the solution to detailed design: construction, 2D/3D panel, IEC 61439 verifications, feeder and installation."),
             T("Medir de novo com o filtro instalado e comparar com o modelo.", "Measure again with the filter installed and compare with the model.")])

    # ---------------- XI limitações ----------------
    D.h(T("XI. Limitações", "XI. Limitations"))
    D.p(T("A capacitância da MT, o indutor e o capacitor CC dos inversores e os parâmetros internos do AHF são premissas; a "
          "amplitude simulada na faixa de 2–3 kHz é menor que a medida; o modelo do AHF tem conversor e controle completos, mas com "
          "parâmetros de PREMISSA e sem a malha de cada fabricante, e o resultado do IGBT até a 50ª depende de um amortecimento "
          "que os fabricantes não publicam; a margem do passivo 5ª/7ª/11ª na fase A é pequena; não há medição com os "
          "filtros instalados, porque a solução ainda não foi implantada.",
          "The MV capacitance, the drive DC inductor and capacitor and the AHF internal parameters are assumptions; the "
          "simulated amplitude in the 2–3 kHz range is lower than measured; the AHF model has a full converter and control, but "
          "with ASSUMED parameters and without each manufacturer's loop, and the IGBT result up to the 50th depends on a damping that "
          "manufacturers do not publish; the margin of the 5th/7th/11th passive filter in phase A is small; there is no "
          "measurement with the filters installed, because the solution has not been implemented yet."))

    # ---------------- XII conclusões ----------------
    D.h(T("XII. Conclusões", "XII. Conclusions"))
    D.p(T(f"1) A oscilação de 2–3 kHz medida é a ressonância paralela entre a indutância da distribuidora e a capacitância da MT, "
          f"excitada pelos notches dos retificadores; sem essa capacitância o modelo não a reproduz. 2) O modelo ATP construído a "
          f"partir da medição reproduz a DTT com erro de até {n(ERRV,1)} p.p. 3) O filtro de 5ª do projeto original ({n(pas['A']['THDv'],1)} %) "
          f"não atinge a meta de 5 %; o AHF puro a atinge compensando até a 50ª ({L.faixa(thd3(c50),2)} %), cumpre com pouca folga "
          f"limitado à 25ª ({L.faixa(thd3(c25),2)} %) e a perde limitado à 13ª ({L.faixa(thd3(c13),2)} %). 4) O filtro sintonizado 5ª/7ª/11ª de 375 kvar atinge a meta "
          f"({L.faixa(thd3(p57),2) if p57 else '–'} %) e o híbrido também ({L.faixa(thd3(hib),2) if hib else '–'} %). "
          f"5) O cálculo em frequência subestima a DTT em redes com ressonância de MT. 6) As soluções foram levadas a construção, "
          f"arranjo físico e instalação, e o roteiro da seção X permite reaplicar o método.",
          f"1) The measured 2–3 kHz oscillation is the parallel resonance between the utility inductance and the MV "
          f"capacitance, excited by the rectifier notches; without that capacitance the model does not reproduce it. 2) The "
          f"ATP model built from the measurement reproduces THDv within {n(ERRV,1)} p.p. 3) The original 5th filter "
          f"({n(pas['A']['THDv'],1)} %) does not reach the 5 % target; the pure AHF reaches it when compensating up to the "
          f"50th ({L.faixa(thd3(c50),2)} %), meets it with little margin when limited to the 25th ({L.faixa(thd3(c25),2)} %) and misses it when limited to the 13th ({L.faixa(thd3(c13),2)} %). 4) The 375 kvar 5th/7th/11th tuned "
          f"filter reaches the target ({L.faixa(thd3(p57),2) if p57 else '–'} %) and so does the hybrid "
          f"({L.faixa(thd3(hib),2) if hib else '–'} %). 5) The frequency-domain calculation underestimates THDv in networks with "
          f"an MV resonance. 6) The solutions were taken to construction, physical layout and installation, and the procedure "
          f"of section X allows the method to be reused."))

    D.h(T("Referências", "References"))
    mapa = {k: v for k, v in REFS}
    for i, k in enumerate(c.ordem, 1):
        D.p(f"[{i}] {mapa[k][1 if lang == 'en' else 0]}", size=9)
    nao = [k for k, _ in REFS if k not in c.ordem]

    os.makedirs(SAIDA, exist_ok=True)
    arq = os.path.join(SAIDA, f"Artigo_CASAN_CBQEE_{lang.upper()}.docx")
    D.d.save(arq)
    return arq, nao, FI


def pendencias(nao, FI):
    pend = [
        "# Pendências do artigo CASAN (CBQEE) – versões PT e EN",
        "",
        "Gerado por `validacao/casan_erab/artigo_casan.py`. Itens também marcados no texto como [A COMPLETAR].",
        "",
        "## Dados",
        f"- Capacitância da rede de MT (PREMISSA {cal['C_mt_nf']:.0f} nF): a Celesc não dispõe do dado (28/12/2026): fica como PREMISSA ajustada à medição.",
        "- Parâmetros do AHF (LCL, atraso, modos seletivo e de detecção de tensão): confirmar com o fabricante se o modo resistor harmônico existe no produto.",
        "- Indutor CC e capacitor CC do CFW-11 0720 T4 (PREMISSA 3 % e 15,8 mF).",
        "- Ressonância simulada mais estreita e com amplitude menor que a medida.",
        "- Taxa de amostragem das capturas Dranetz e classe do analisador; figura da forma de onda com a oscilação.",
        "- Histórico de falhas dos transformadores (CASAN) – a relação causal não está provada.",
        "- Componentes de 12–14 kHz das fases B e C: sem explicação confirmada.",
        f"- Margem do passivo 5/7/11 na pior fase ({_thdA('T_5x3_7_11'):.2f} %): avaliar 4 ramos de 5ª ou o híbrido.",
        "- Instalação: planta com posição dos painéis e rotas; distância de 39 m por GPS (PREMISSA).",
        f"- Projeto físico do sintonizado: {'gerado – ' + FI['ban'] if FI.get('ban') else 'pendente'}; do AHF: {FI.get('ahf') or 'pendente'}.",
        "## Texto",
        "- Autores, filiação, e-mail; modelo e limite de páginas do CBQEE 2027 (o texto está longo de propósito: decidir o corte).",
        "- Revisão PRODIST Módulo 8 e catálogo WEG; conferir páginas de Wang 2016, Xie 2019 e Akagi 1999.",
        "- Fabricante do AHF e cliente da referência robusta (indústria de pneus) estão genéricos no texto: manter assim.",
        f"- Referências da lista não citadas: {', '.join(nao) if nao else 'nenhuma'}.",
        "## Checklist dos pareceres do CBQEE 2023",
        "- [x] objetivo na introdução  - [x] toda referência citada  - [x] medido × simulado identificado",
        "- [x] ressonância explicada e demonstrada com dados  - [x] solução até o arranjo físico",
        "- [ ] revisão de linguagem (PT e EN) e diagramação no modelo oficial",
    ]
    with open(os.path.join(SAIDA, "PENDENCIAS_artigo.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(pend) + "\n")


if __name__ == "__main__":
    for lg in ("pt", "en"):
        arq, nao, FI = gerar(lg)
        print(arq, "| não citadas:", nao)
    pendencias(nao, FI)
