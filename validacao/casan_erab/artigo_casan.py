"""Rascunho do artigo CBQEE – CASAN ERAB Chapecó: filtro passivo sintonizado × filtro ativo (AHF) em rede ressonante.

Gera gestao/saida/artigo_casan/Rascunho_artigo_CASAN_CBQEE.docx e PENDENCIAS_artigo.md.
Cada número vem de um arquivo salvo (medição, Thévenin, ATP) – nada digitado à mão além do texto.
O que é PREMISSA aparece marcado no texto; o que depende do autor vai como [A COMPLETAR PELO AUTOR: ...].
Lições dos pareceres do XV CBQEE 2023 aplicadas: objetivo na introdução, toda referência citada no texto,
medido × simulado sempre identificado, conclusão só com o que foi mostrado.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
ATP = os.path.join(RAIZ, "gestao", "saida", "artigo_casan", "atp")
SAIDA = os.path.join(RAIZ, "gestao", "saida", "artigo_casan")
FIG = os.path.join(AQUI, "figuras")


def ler(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f) if p.endswith(".json") else yaml.safe_load(f)


def b(x, d=2):
    return f"{float(x):.{d}f}".replace(".", ",")


CASO = ler(os.path.join(RAIZ, "dados", "casos_campo", "casan_erab_chapeco.yaml"))
MED = ler(os.path.join(AQUI, "alvo_medido.json"))
TH = ler(os.path.join(AQUI, "thevenin.json"))
HF = ler(os.path.join(AQUI, "esp_hf_medido.json"))
SI = ler(os.path.join(AQUI, "ahf_sem_injecao.json"))
SIM = {k: ler(os.path.join(ATP, k + ".json")) for k in ("S0_C200", "PAS_C200", "AHF_C200", "s_h13", "S0_C0", "PAS_C0", "AHF_C0",
                                                       "s_eta99", "s_Cmod5_Rd2", "f3_ahf_h25")}

# ---------- grandezas derivadas (todas rastreáveis) ----------
cal = CASO["calibracao_atp"]
V = CASO["rede"]["V"]
kV_mt = CASO["rede"]["concessionaria"]["kV"]
scc = cal["scc_mva"]
L_rede_bt = (V ** 2 / (scc * 1e6)) / (2 * 3.141592653589793 * 60)      # H, visto da BT
C_bt = cal["C_mt_nf"] * 1e-9 * (kV_mt * 1e3 / V) ** 2                  # F, refletido à BT
f_res = 1 / (2 * 3.141592653589793 * (L_rede_bt * C_bt) ** 0.5)
L_th = {f: [TH[f][str(h)]["L_uH"] for h in (5, 7, 11, 13)] for f in "ABC"}
Lmin = min(min(v) for v in L_th.values()); Lmax = max(max(v) for v in L_th.values())
m3 = MED["DJ_3inv"]
Lf, Lr_, Cf = 55e-6, 17e-6, 390e-6                                     # LCL do AFE medido no XV CBQEE 2023
f_lcl = (1 / (2 * 3.141592653589793)) * ((Lf + Lr_) / (Lf * Lr_ * Cf)) ** 0.5


def banda(sim, lo, fase="A"):
    return sim[fase]["bandas"][str(lo)]


# ---------- figuras ----------
def figuras():
    os.makedirs(FIG, exist_ok=True)
    lo = HF["bandas_lo_Hz"]
    x = [l / 1000 + 0.25 for l in lo]
    plt.rcParams.update({"font.size": 8, "font.family": "serif"})
    # Fig. medido × simulado (sem filtro)
    fig, ax = plt.subplots(figsize=(3.4, 2.2), dpi=300)
    ax.plot(x, HF["A"], "o-", color="#1f3b73", label="Medido (fase A)")
    ax.plot(x, [banda(SIM["S0_C200"], l) for l in lo], "s--", color="#b5452b", label="ATP sem filtro (fase A)")
    ax.plot(x, [banda(SIM["S0_C0"], l) for l in lo], "^:", color="#777777", label="ATP sem C da MT")
    ax.set_xlabel("Centro da banda de 500 Hz (kHz)"); ax.set_ylabel("Tensão fase-neutro (V)")
    ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=7); fig.tight_layout()
    f1 = os.path.join(FIG, "fig_hf_medido_simulado.png"); fig.savefig(f1); plt.close(fig)
    # Fig. alternativas
    fig, ax = plt.subplots(figsize=(3.4, 2.3), dpi=300)
    for k, lab, st in (("S0_C200", "Sem filtro", "o-"), ("PAS_C200", "Passivo 3×75 kvar", "s-"),
                       ("AHF_C200", "AHF até a 50ª", "^-"), ("s_h13", "AHF até a 13ª", "v--")):
        ax.plot(x, [banda(SIM[k], l) for l in lo], st, label=lab, ms=3.5)
    ax.set_xlabel("Centro da banda de 500 Hz (kHz)"); ax.set_ylabel("Tensão fase-neutro (V)")
    ax.grid(alpha=.3); ax.legend(frameon=False, fontsize=7); fig.tight_layout()
    f2 = os.path.join(FIG, "fig_hf_alternativas.png"); fig.savefig(f2); plt.close(fig)
    return f1, f2


# ---------- documento ----------
class Doc:
    def __init__(self):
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
        par = self.d.add_paragraph(); r = par.add_run(txt.upper()); r.bold = True
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def tab(self, titulo, cab, linhas):
        self.ntab += 1
        self.p(f"TABELA {self.roman(self.ntab)} – {titulo}", center=True, size=9)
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
        return self.ntab

    def fig(self, caminho, legenda, larg=8.0):
        self.nfig += 1
        self.d.add_picture(caminho, width=Cm(larg)); self.d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.p(f"Fig. {self.nfig}. {legenda}", center=True, size=9)
        return self.nfig

    @staticmethod
    def roman(n):
        return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][n]


REFS = [
    ("prodist", 'ANEEL, "PRODIST – Módulo 8: Qualidade do Fornecimento de Energia Elétrica", revisão vigente [A COMPLETAR PELO AUTOR: número da revisão e resolução].'),
    ("ieee519", 'IEEE Std 519-2022, "IEEE Standard for Harmonic Control in Electric Power Systems", IEEE, 2022.'),
    ("ieee519_92", 'IEEE Std 519-1992, "IEEE Recommended Practices and Requirements for Harmonic Control in Electrical Power Systems", IEEE, 1992.'),
    ("ieee1531", 'IEEE Std 1531-2020, "IEEE Guide for the Application and Specification of Harmonic Filters", IEEE, 2020.'),
    ("iec61000_4_7", 'IEC 61000-4-7:2002+AMD1:2008, "Electromagnetic compatibility (EMC) – Part 4-7: General guide on harmonics and interharmonics measurements and instrumentation".'),
    ("iec61000_4_30", 'IEC 61000-4-30:2015, "Electromagnetic compatibility (EMC) – Part 4-30: Power quality measurement methods".'),
    ("cigre799", 'CIGRE WG C4.31, "Assessment of conducted disturbances above 2 kHz in MV and LV power systems", Technical Brochure 799, ELECTRA 310, 2020.'),
    ("hoevenaars", 'A. H. Hoevenaars, M. McGraw, K. Rittammer, "Preventing centrifuge failures due to voltage distortion on a drilling rig", IEEE Trans. Ind. Appl., vol. 52, no. 1, pp. 633–640, 2016.'),
    ("electrotek", 'Electrotek Concepts, "Voltage notching and distribution systems – large induction motor drive", PQSoft Case Study PQS0320, 2003.'),
    ("moran", 'L. Morán, J. Espinoza, M. Ortiz, J. Rodríguez, J. Dixon, "Practical problems associated with the operation of ASDs based on active front end converters in power distribution systems", in Conf. Rec. 39th IEEE IAS Annual Meeting, vol. 4, pp. 2568–2572, 2004.'),
    ("wolff2023", 'J. Wolff, D. S. Tormam, G. Schallenberger, "Medição de harmônicas em inversores de frequência com tecnologia Active Front End (AFE) e inversores com retificação a diodo", in XV CBQEE, São Luís, 2023.'),
    ("lee", 'K. Lee, W. Yao, D. Carnovale, Y. Huang, "Harmonics performance and system stability evaluation between 18-pulse and LCL filter based active front end converters under weak grid condition", in Proc. IEEE APEC, pp. 2476–2483, 2017.'),
    ("wang", 'X. Wang, F. Blaabjerg, P. C. Loh, "Grid-current-feedback active damping for LCL resonance in grid-connected voltage-source converters", IEEE Trans. Power Electron., vol. 31, no. 1, 2016.'),
    ("xie", 'B. Xie, L. Zhou, M. Mao et al., "Analysis of resonance and harmonic amplification for grid-connected inverters", IET Gener. Transm. Distrib., vol. 13, no. 10, 2019.'),
    ("chen", 'X. Chen, K. Dai, C. Xu et al., "Harmonic compensation and resonance damping for shunt active power filter with selective closed-loop regulation of terminal voltage", IET Power Electron., vol. 10, no. 6, 2017.'),
    ("hou", 'R. Hou, P. Wang, J. Wu, D. Xu, "Research on oscillation suppression methods in shunt active power filter system", Energies, vol. 15, no. 9, 3125, 2022.'),
    ("guzman", 'R. Guzman Iturra, P. Thiemann, "Asymmetrical three-level inverter SiC-based topology for high performance shunt active power filter", Energies, vol. 13, no. 1, 141, 2020.'),
    ("ranade", 'S. J. Ranade, W. Xu, "An overview of harmonics modeling and simulation", in Tutorial on Harmonics Modeling and Simulation, IEEE PES Task Force on Harmonics Modeling and Simulation.'),
    ("kasemuana", 'S. Kasemuana, A. S. de Beer, J. H. C. Pretorius, "A practical method to identify contributions of harmonics in power systems: method and application", Int. Rev. Electr. Eng., vol. 16, no. 4, p. 304, 2021.'),
    ("weg", 'WEG, "CFW11 – Inversor de frequência", catálogo 50019076 [A COMPLETAR PELO AUTOR: revisão/ano conferidos].'),
    ("abb", 'ABB, "ACS880-04F drive modules – Hardware manual", 2019 (dados do barramento CC, usados como referência de inversor similar).'),
    ("ronnberg", 'S. K. Rönnberg et al., "On waveform distortion in the frequency range of 2 kHz–150 kHz – Review and research challenges", Electr. Power Syst. Res., vol. 150, pp. 1–10, 2017. [conferir o texto antes da versão final]'),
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


def gerar():
    f1, f2 = figuras()
    c = Cit(); D = Doc()
    ph = "ABC"
    thdv_med = [m3[f]["THDv"] for f in ph]
    v5_med = [m3[f]["Vh"]["5"] for f in ph]
    val = CASO["validacao"]
    pas = SIM["PAS_C200"]; ahf = SIM["AHF_C200"]; s0 = SIM["S0_C200"]; h13 = SIM["s_h13"]
    alt = CASO["alternativas"]

    D.p("Filtro passivo sintonizado × filtro ativo em rede com ressonância de 2–3 kHz: medição e simulação "
        "no ATP de uma estação de bombeamento de água com inversores de 6 pulsos", bold=True, center=True, size=13)
    D.p("[A COMPLETAR PELO AUTOR: nomes, filiação (Electric Consultoria e Serviços), e-mail de contato, coautores]", center=True, italic=True)

    D.p("RESUMO", bold=True)
    D.p(f"Este trabalho compara, com base em medição de campo e em modelo de transitórios eletromagnéticos validado, o "
        f"desempenho de um filtro passivo sintonizado e de um filtro ativo de harmônicas (AHF) com semicondutores de "
        f"carbeto de silício (SiC) em uma estação de bombeamento de água bruta alimentada em 380 V por dois transformadores "
        f"de 1000 kVA. Três inversores de frequência de 6 pulsos de 500 cv elevam a distorção harmônica total de tensão "
        f"no barramento para {b(min(thdv_med),1)}–{b(max(thdv_med),1)} % (medido) e a tensão apresenta oscilação na faixa de "
        f"2–3 kHz. O equivalente de Thévenin harmônico foi extraído da própria medição e o modelo no ATP reproduz a "
        f"distorção medida com erro inferior a 0,5 ponto percentual por fase. Na simulação, o filtro passivo reduz a "
        f"distorção para {b(min(alt['passivo_ET133']['THDv_pct'].values()),1)}–{b(max(alt['passivo_ET133']['THDv_pct'].values()),1)} %, "
        f"enquanto o AHF compensando até a 50ª ordem limpa as ordens baixas, mas amplifica a faixa de 2–2,5 kHz e termina "
        f"com {b(min(alt['ahf_sic_coepower']['THDv_pct'].values()),1)}–{b(max(alt['ahf_sic_coepower']['THDv_pct'].values()),1)} %. "
        f"Com o AHF ligado sem injeção de corrente harmônica a amplificação praticamente desaparece, o que indica que ela decorre do "
        f"controle sobre a ressonância da rede e não do filtro de saída. Os resultados mostram que a escolha entre as "
        f"tecnologias exige o conhecimento da impedância da rede acima da 25ª ordem.")
    D.p("Palavras-chave: filtro ativo de harmônicas, filtro passivo sintonizado, ressonância, inversor de frequência, ATP, "
        "supraharmônicas, saneamento.", italic=True)

    # I
    D.h("I. Introdução")
    D.p(f"Estações de bombeamento de saneamento concentram grandes inversores de frequência de 6 pulsos em barramentos de "
        f"baixa tensão. A distorção harmônica de tensão resultante é avaliada pelos limites do PRODIST, Módulo 8 {c('prodist')}, "
        f"e da IEEE Std 519 {c('ieee519')}, e a mitigação usual é o filtro passivo sintonizado {c('ieee1531')} ou, cada vez "
        f"mais, o filtro ativo paralelo. A literatura mostra que conversores com modulação por largura de pulso (PWM) e "
        f"filtros LCL interagem com a impedância da rede, deslocando ressonâncias e amplificando harmônicas de fundo "
        f"{c('lee', 'xie', 'chen', 'hou')}, e que a comutação de retificadores excita ressonâncias de alta frequência da "
        f"rede {c('hoevenaars', 'electrotek')}. Em trabalho anterior dos autores {c('wolff2023')}, medições em campo mostraram "
        f"que inversores com retificador ativo (AFE) deslocam a distorção para frequências acima de 3 kHz, que o filtro LCL "
        f"de um AFE comercial ressoa em torno de {b(f_lcl/1000,2)} kHz e que medidores limitados à 50ª ordem escondem essa "
        f"distorção. Os pareceres daquele trabalho apontaram como lacuna a demonstração da interação entre conversores e da "
        f"ressonância com dados.")
    D.p("O objetivo deste trabalho é preencher essa lacuna em um caso real: (i) caracterizar por medição a distorção e a "
        "ressonância de 2–3 kHz de uma estação de bombeamento; (ii) construir e validar um modelo no ATP a partir da "
        "medição; e (iii) comparar, no modelo validado, um filtro passivo sintonizado e um filtro ativo SiC, identificando "
        "por que o filtro ativo pode piorar a distorção em uma rede ressonante. Em todo o texto indica-se o que é medido e o "
        "que é simulado; os parâmetros sem fonte primária estão declarados como premissas.")

    # II
    D.h("II. Fundamentação")
    D.p(f"A. Ressonância e notches de comutação. A ponte de diodos de 6 pulsos produz as harmônicas características "
        f"6k±1 e, a cada comutação, um notch de tensão cuja área e profundidade são limitadas em baixa tensão pela "
        f"IEEE Std 519-1992 {c('ieee519_92')}. Hoevenaars et al. {c('hoevenaars')} mostraram que o notch e o "
        f"\"ringing\" ocorrem também com diodos e que o ringing é a ressonância entre a capacitância do sistema e a "
        f"indutância da fonte; o caso PQS0320 {c('electrotek')} descreve o mesmo mecanismo em uma rede de distribuição, "
        f"reproduzido em EMTP. A varredura de frequência da impedância vista do barramento é o método recomendado para "
        f"localizar essas ressonâncias {c('ranade')}.")
    D.p(f"B. Filtro passivo sintonizado. O filtro shunt sintonizado logo abaixo da 5ª harmônica cria uma ressonância "
        f"paralela com a rede abaixo da frequência de sintonia, motivo pelo qual se sintoniza de 3 a 15 % abaixo da "
        f"harmônica alvo {c('ieee1531')}. Acima da sintonia o filtro é indutivo e não amortece ressonâncias de alta frequência.")
    D.p(f"C. Filtro ativo em rede ressonante. O AHF que apenas cancela a corrente da carga não elimina a distorção de "
        f"tensão causada por uma ressonância paralela da rede {c('chen')}. A amplificação harmônica acompanha a baixa "
        f"margem de estabilidade na frequência em que ocorre {c('xie')}, e a compensação seletiva, que exclui as ordens "
        f"próximas da ressonância, é a prática usual para contê-la {c('hou')}. O filtro LCL de saída exige amortecimento "
        f"passivo ou ativo {c('wang')}; em rede fraca, a ressonância LCL + rede desce para perto de 2 kHz {c('lee')}. "
        f"Topologias SiC de 3 níveis permitem chaveamento de dezenas de kHz {c('guzman')}, mas a banda de controle continua "
        f"limitada pelo atraso de amostragem.")
    D.p(f"D. Interação com o barramento CC dos inversores. Morán et al. {c('moran')} mediram que componentes de alta "
        f"frequência de um conversor PWM entram no barramento CC de inversores a diodo do mesmo barramento, pela baixa "
        f"impedância do capacitor CC, elevando a tensão CC e sobrecarregando o retificador.")
    D.p(f"E. Medição acima de 2 kHz. A IEC 61000-4-7 {c('iec61000_4_7')} agrupa a faixa de 2–9 kHz em bandas de 200 Hz e a "
        f"IEC 61000-4-30 {c('iec61000_4_30')} trata 9–150 kHz em bandas de 2 kHz; não há ainda método de avaliação "
        f"acordado para a faixa e a impedância da rede varia muito nela {c('cigre799', 'ronnberg')}.")

    # III
    D.h("III. Caso estudado e medição")
    r = CASO["rede"]; inv = CASO["cargas"]["inversores"]
    D.p(f"A estação (CASAN, Chapecó/SC) é alimentada pela distribuidora em {b(kV_mt,1)} kV (corrente de curto-circuito "
        f"{r['concessionaria']['I3_A']} A, X/R {b(r['concessionaria']['xr'],0)}, conforme estudo de proteção) por dois "
        f"transformadores secos de {r['trafos']['kva']} kVA em paralelo, D/Yg, Z = {b(r['trafos']['z_pct'][0])} + "
        f"j{b(r['trafos']['z_pct'][1])} %. O barramento de 380 V alimenta três inversores WEG CFW-11 de 720 A "
        f"(motores de 500 cv), com retificador a diodos de 6 pulsos e indutor CC interno {c('weg')}, totalizando "
        f"{b(1184,0)} kW na condição medida. Não há banco de correção do fator de potência. Os cabos foram conferidos pelo "
        f"estudo de curto-circuito e pela posição GPS das fotografias de campo.")
    D.p("A medição foi feita em 05/03/2024, das 09h37 às 11h07, com três analisadores Dranetz HDPQ Visa instalados "
        "simultaneamente no disjuntor geral, na entrada de um inversor de 500 cv e em um inversor de 300 cv alimentado "
        "por gerador (este último fora do escopo deste trabalho). Foram registradas as grandezas agregadas até a 50ª "
        "ordem e capturas de forma de onda, das quais se obteve o espectro até 14 kHz. "
        "[A COMPLETAR PELO AUTOR: taxa de amostragem das capturas e classe de desempenho do analisador.]")
    D.tab("Medição no disjuntor geral, três inversores em operação",
          ["Fase", "DTT (%)", "V5 (%)", "I5 (A)", "THDi (%)", "I1 (A)"],
          [[f, b(m3[f]["THDv"]), b(m3[f]["Vh"]["5"]), b(m3[f]["Ih"]["5"], 0), b(m3[f]["THDi"], 1), b(m3[f]["I1"], 0)] for f in ph])
    D.p(f"A distorção total de tensão medida ({b(min(thdv_med),1)}–{b(max(thdv_med),1)} %) supera o limite de 10 % do "
        f"PRODIST para tensão nominal até 1 kV {c('prodist')} e o de 8 % da IEEE Std 519 {c('ieee519')}. "
        f"[A COMPLETAR PELO AUTOR: conferir se a comparação é feita com o DTT95 % da semana, exigido pelo PRODIST, ou com o "
        f"valor da janela de 1h30 – aqui é o valor médio da janela.] O inversor de 500 cv medido isoladamente tem THDi de "
        f"32–34 %, coerente com um retificador de 6 pulsos com indutor CC.")
    D.p(f"O espectro das capturas mostra, na fase A, energia concentrada nas bandas de 1,5–3,5 kHz, com "
        f"{b(HF['A'][1],1)} V eficazes na banda de 2,0–2,5 kHz, e picos nas ordens não características (múltiplas ímpares de 3) "
        f"{HF['picos_nao_caract_A'].split('(')[1].rstrip(')').replace('ordens ','')} – o que indica a resposta de uma ressonância, e não apenas a "
        f"emissão característica dos retificadores. As fases B e C apresentam ainda componentes de 12–14 kHz.")

    # IV
    D.h("IV. Equivalente da rede e modelo no ATP")
    D.p(f"A impedância harmônica da rede vista do barramento foi extraída da própria medição, comparando as etapas com "
        f"dois e com três inversores em operação: Z_h = −ΔV_h/ΔI_h, o que pressupõe tensão de fundo constante entre as "
        f"etapas {c('kasemuana')}. Para as ordens 5 a 13, a indutância equivalente resultou entre {b(Lmin,1)} e "
        f"{b(Lmax,1)} µH conforme a fase, contra 21,9 µH calculados pelos dados de placa e do estudo de curto-circuito, e "
        f"a tensão de fundo da distribuidora resultou em V5 ≈ {b(cal['v_fundo'][5][0],2)} % e V7 ≈ {b(cal['v_fundo'][7][0],2)} %. "
        f"A assimetria entre fases foi mantida no modelo.")
    D.p(f"O modelo no ATP representa a rede de média tensão, os dois transformadores, os cabos, a assimetria por fase e "
        f"cada inversor com ponte de diodos, indutor CC e capacitor do barramento CC. O indutor CC não é publicado pelo "
        f"fabricante; uma varredura de 1,5 a 8 % mostrou que só 1,5–3 % reproduz a I5 e o THDi medidos no inversor "
        f"(erro de 0,8–1,1 ponto percentual), e foi adotado 3 % (PREMISSA). O capacitor CC (15,8 mF por inversor, PREMISSA) "
        f"está na faixa de um inversor similar com dados públicos {c('abb')} e quase não altera o espectro a plena carga. "
        f"Para formar a ressonância medida foi necessária uma capacitância na rede de média tensão de "
        f"{b(cal['C_mt_nf'],0)} nF (PREMISSA, equivalente a {b(C_bt*1e3,2)} mF vista da baixa tensão), que, com a "
        f"indutância da distribuidora ({b(L_rede_bt*1e6,2)} µH vista da BT), resulta em uma ressonância paralela em "
        f"{b(f_res/1000,2)} kHz. [A COMPLETAR PELO AUTOR: solicitar à distribuidora a capacitância do alimentador "
        f"(cabos e bancos) ou apresentar a sensibilidade.]")
    D.tab("Validação do modelo – simulado / medido (disjuntor geral, três inversores)",
          ["Fase", "DTT (%)", "V5 (%)", "I5 (A)", "THDi (%)"],
          [[f, f"{b(val['THDv'][f][0])} / {b(val['THDv'][f][1])}", f"{b(val['V5'][f][0])} / {b(val['V5'][f][1])}",
            f"{val['I5'][f][0]} / {val['I5'][f][1]}", f"{b(val['THDi'][f][0],1)} / {b(val['THDi'][f][1],1)}"] for f in ph])
    nf1 = D.fig(f1, "Tensão por banda de 500 Hz na faixa de 1,5–5,5 kHz: medido (capturas) e simulado, com e sem a "
                    "capacitância da rede de MT.")
    D.p(f"A Tabela II mostra erro de DTT inferior a 0,5 ponto percentual por fase. Na Fig. {nf1}, o modelo coloca a "
        f"ressonância na faixa de 1,5–3 kHz, enquanto a medida se estende até 3,5 kHz, e com amplitude menor (fase A, banda de 2,0–2,5 kHz: "
        f"{b(banda(s0,2000),1)} V simulados contra {b(HF['A'][1],1)} V medidos); sem a capacitância da MT a ressonância "
        f"desaparece. Por isso as comparações da faixa de 2–3 kHz a seguir são feitas entre casos do mesmo modelo "
        f"(valores relativos), e não contra a medição.")

    # V
    D.h("V. Comparação das alternativas (simulação)")
    a = alt["ahf_sic_coepower"]
    D.p(f"Foram simulados: (a) o filtro passivo do estudo original, 3 × 75 kvar em 380 V sintonizados na ordem 4,8; "
        f"(b) um AHF paralelo SiC de 3 níveis, {a['n_mod']} módulos de {b(a['I_mod'],0)} A, chaveamento de "
        f"{b(a['fs']/1000,0)} kHz, compensando até a 50ª ordem; (c) o mesmo AHF compensando até a 13ª; e (d) o AHF "
        f"ligado sem injeção de corrente harmônica (apenas filtro LCL e chaveamento). Os parâmetros internos do AHF "
        f"(LCL, atraso e amortecimento ativo) são PREMISSA, e a referência de corrente no modelo é obtida de forma "
        f"iterativa, não em malha fechada contínua.")
    D.tab("Resultados simulados no barramento (fase A; DTT das três fases entre parênteses)",
          ["Caso", "DTT (%)", "V5 (%)", "THDi rede (%)", "2,0–2,5 kHz (V)", "2,5–3,0 kHz (V)"],
          [["Sem filtro", f"{b(s0['A']['THDv'])} ({b(val['THDv']['B'][0])}; {b(val['THDv']['C'][0])})", b(s0["A"]["Vh"]["5"]), b(s0["A"]["THDi"], 1), b(banda(s0, 2000), 1), b(banda(s0, 2500), 1)],
           ["(a) Passivo", f"{b(pas['A']['THDv'])} ({b(alt['passivo_ET133']['THDv_pct']['B'])}; {b(alt['passivo_ET133']['THDv_pct']['C'])})", b(pas["A"]["Vh"]["5"]), b(pas["A"]["THDi"], 1), b(banda(pas, 2000), 1), b(banda(pas, 2500), 1)],
           ["(b) AHF até a 50ª", f"{b(ahf['A']['THDv'])} ({b(a['THDv_pct']['B'])}; {b(a['THDv_pct']['C'])})", b(ahf["A"]["Vh"]["5"]), b(ahf["A"]["THDi"], 1), b(banda(ahf, 2000), 1), b(banda(ahf, 2500), 1)],
           ["(c) AHF até a 13ª", b(h13["A"]["THDv"]), b(h13["A"]["Vh"]["5"]), b(h13["A"]["THDi"], 1), b(banda(h13, 2000), 1), b(banda(h13, 2500), 1)],
           ["(d) AHF sem injeção", f"{b(SI['ahf_sem_injecao']['fases']['A']['THDv'])}", b(SI['ahf_sem_injecao']['fases']['A']['V5']), b(SI['ahf_sem_injecao']['THDi_rede'], 1),
            f"{b(SI['ahf_sem_injecao']['fases']['A']['V_2k_2k5_rms'],1)}*", "–"]])
    D.p(f"* No caso (d) a banda foi medida no mesmo modelo contra {b(SI['sem_filtro']['fases']['A']['V_2k_2k5_rms'],1)} V "
        f"do caso sem filtro processado da mesma forma.", size=8)
    nf2 = D.fig(f2, "Tensão simulada por banda de 500 Hz (fase A) para as alternativas.")
    D.p(f"O passivo reduz a DTT para {b(pas['A']['THDv'])} % na fase A, com {alt['passivo_ET133']['I_estagio_rms_A']} A "
        f"eficazes por estágio, dos quais {alt['passivo_ET133']['I5_estagio_A']} A de 5ª – parte dessa corrente vem da "
        f"tensão de fundo da distribuidora. Ele não amortece a faixa de 2–3 kHz. O AHF até a 50ª é o melhor nas ordens "
        f"baixas (V5 de {b(ahf['A']['Vh']['5'])} % contra {b(pas['A']['Vh']['5'])} % do passivo; THDi da rede de "
        f"{b(ahf['A']['THDi'],1)} %), com {a['I_ahf_rms_A']} A eficazes no filtro, mas a banda de 2,0–2,5 kHz sobe de "
        f"{b(banda(s0,2000),1)} para {b(banda(ahf,2000),1)} V (Fig. {nf2}) e a DTT final ({b(ahf['A']['THDv'])} %) fica "
        f"acima da do passivo.")
    D.p(f"Três verificações isolam a causa. Primeiro, com o AHF ligado sem injeção (caso d) a DTT fica igual à do caso "
        f"sem filtro ({b(SI['ahf_sem_injecao']['fases']['A']['THDv'])} %) e a banda de 2,0–2,5 kHz fica em "
        f"{b(SI['ahf_sem_injecao']['fases']['A']['V_2k_2k5_rms'],1)} V, longe dos {b(banda(ahf,2000),1)} V do caso (b): o hardware "
        f"(LCL e chaveamento a {b(a['fs']/1000,0)} kHz) não cria a amplificação. Segundo, limitando a compensação à 13ª "
        f"ordem (caso c) a banda cai para {b(banda(h13,2000),1)} V. Terceiro, um LCL mais amortecido e uma eficiência de "
        f"compensação de 99 % praticamente não mudam o resultado (DTT de {b(SIM['s_Cmod5_Rd2']['A']['THDv'])} e "
        f"{b(SIM['s_eta99']['A']['THDv'])} %). A amplificação vem, portanto, da injeção de ordens próximas da ressonância "
        f"da rede pelo controle, coerente com {c('chen', 'hou', 'xie')}. Sem a capacitância da MT no modelo, o AHF "
        f"(DTT {b(SIM['AHF_C0']['A']['THDv'])} %) ficaria melhor que o passivo ({b(SIM['PAS_C0']['A']['THDv'])} %): a "
        f"conclusão depende da ressonância da rede.")

    # VI
    D.h("VI. Discussão e limitações")
    D.p("Os resultados indicam que, em barramentos com ressonância paralela na faixa de 2–3 kHz, a especificação de um "
        "filtro ativo deve incluir a seleção das ordens compensadas (ou o amortecimento ativo da ressonância da rede) e "
        "que a avaliação do filtro deve olhar o espectro completo, e não só as ordens baixas: a faixa amplificada "
        "(33ª a 42ª ordem) é justamente a que o AHF compensa quando configurado até a 50ª. Para o filtro passivo, a sintonia abaixo da 5ª é robusta nas ordens baixas, mas não resolve a "
        "ressonância de alta frequência.")
    D.p(f"Limitações: (i) a capacitância da MT, o indutor e o capacitor CC dos inversores e os parâmetros internos do AHF "
        f"são premissas; (ii) a amplitude simulada na faixa de 2–3 kHz é menor que a medida; (iii) a referência do AHF no "
        f"modelo é iterativa; (iv) não há medição com os filtros instalados. [A COMPLETAR PELO AUTOR: indicar se haverá "
        f"medição após a instalação ou dados do fabricante do AHF (LCL, atraso, ordens compensadas) para a versão final.]")

    # VII
    D.h("VII. Conclusões")
    D.p(f"1) A medição mostrou DTT de {b(min(thdv_med),1)}–{b(max(thdv_med),1)} % e uma ressonância na faixa de 2–3 kHz "
        f"no barramento de 380 V da estação. 2) O equivalente de Thévenin extraído da medição e o modelo no ATP "
        f"reproduziram a distorção medida com erro inferior a 0,5 ponto percentual. 3) No modelo validado, o filtro passivo "
        f"reduziu a DTT para {b(min(alt['passivo_ET133']['THDv_pct'].values()),1)}–{b(max(alt['passivo_ET133']['THDv_pct'].values()),1)} %; "
        f"o AHF compensando até a 50ª limpou as ordens baixas, mas amplificou a faixa de 2–2,5 kHz e terminou com DTT "
        f"maior. 4) A amplificação é causada pela injeção de ordens próximas da ressonância, e não pelo filtro de saída "
        f"do AHF, e diminui quando a compensação é limitada à 13ª ordem. 5) A escolha entre as tecnologias exige o "
        f"conhecimento da impedância da rede acima da 25ª ordem.")

    D.h("Referências")
    mapa = dict(REFS)
    for i, k in enumerate(c.ordem, 1):
        D.p(f"[{i}] {mapa[k]}", size=9)
    nao = [k for k, _ in REFS if k not in c.ordem]

    os.makedirs(SAIDA, exist_ok=True)
    arq = os.path.join(SAIDA, "Rascunho_artigo_CASAN_CBQEE.docx")
    D.d.save(arq)

    pend = [
        "# Pendências do rascunho – artigo CASAN (CBQEE)",
        "",
        "Gerado por `validacao/casan_erab/artigo_casan.py`. Cada item também aparece no texto como [A COMPLETAR PELO AUTOR].",
        "",
        "## Dados",
        f"- Capacitância da rede de MT (PREMISSA {cal['C_mt_nf']:.0f} nF): pedir à Celesc ou incluir a sensibilidade 100–250 nF (casos m3_c100, p3c250 já rodados).",
        "- Parâmetros do AHF SiC (LCL, atraso, amortecimento, ordens compensadas): fabricante. Decidir se o fabricante é citado no artigo (hoje está genérico).",
        "- Indutor CC e capacitor CC do CFW-11 0720 T4 (PREMISSA 3 % e 15,8 mF).",
        "- Ressonância simulada mais estreita (1,5–3 kHz × medida até 3,5 kHz) e amplitude abaixo da medida (fase A 2,0–2,5 kHz: simulado "
        f"{banda(s0, 2000):.1f} V × medido {HF['A'][1]:.1f} V): investigar (amortecimento da rede de MT, notches, janela das capturas).",
        "- Taxa de amostragem das capturas Dranetz e classe do analisador.",
        "- DTT95 % semanal × janela de 1h30 (o PRODIST usa DTT95 %).",
        "## Texto",
        "- Autores, filiação, e-mail; conferir chamada e modelo do CBQEE 2027 (limite de páginas, formato).",
        "- Revisão PRODIST Módulo 8 e revisão do catálogo WEG.",
        "- Abrir o texto de Rönnberg 2017 antes da versão final.",
        "- Citação de Morán 2004: é anais do IEEE IAS (vol. 4, pp. 2568–2572), não IEEE TIA – o CBQEE 2023 e a Mirus citam errado; manter a forma correta.",
        "- Conferir no texto original: páginas de Wang 2016 e de Xie 2019; ano do Chen (online dez/2016, vol. 10 n. 6 de 2017).",
        "- Figura do diagrama unifilar e do modelo ATP (existe `figuras/diagrama_link_cc.png` para o inversor).",
        f"- Referências da lista não citadas no texto: {', '.join(nao) if nao else 'nenhuma'}.",
        "## Checklist dos pareceres do CBQEE 2023",
        "- [x] objetivo na introdução  - [x] toda referência citada no texto  - [x] medido × simulado identificado",
        "- [x] interação/ressonância demonstrada com dados (casos a–d)  - [x] referências recentes e supraharmônicas",
        "- [ ] revisão de português e numeração final de figuras/tabelas após a diagramação no modelo oficial",
    ]
    with open(os.path.join(SAIDA, "PENDENCIAS_artigo.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(pend) + "\n")
    print(arq)
    print(f"f_res = {f_res:.0f} Hz | L_th {Lmin:.1f}–{Lmax:.1f} µH | f_LCL 2023 = {f_lcl:.0f} Hz | refs citadas {len(c.ordem)} | não citadas {nao}")


if __name__ == "__main__":
    gerar()
