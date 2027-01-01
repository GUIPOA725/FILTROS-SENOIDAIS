"""Documento de referência (REQ-DOC-022): do problema do cliente ao painel instalado – medição, diagnóstico, simulação em vários
motores, filtros passivos, ativos e mistos. Padrão dos artigos práticos da Electric: medição primeiro, uma figura por afirmação.
Sem nome de cliente (só o setor) e sem nome de fabricante (A, B, C). Todo número sai dos arquivos de medição/simulação.
uso: python fig_medicao.py ; python doc_referencia.py     → gestao/saida/referencia_filtros/Referencia_Filtros_PT.docx"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK

A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(A, "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "validacao", "casan_erab")); sys.path.insert(0, RAIZ)
import artigo_casan as AC                                    # números e figuras já rastreados do caso principal

FIG = os.path.join(A, "figuras"); FAC = os.path.join(RAIZ, "validacao", "casan_erab", "figuras")
SAIDA = os.path.join(RAIZ, "gestao", "saida", "referencia_filtros"); os.makedirs(SAIDA, exist_ok=True)
MR = json.load(open(os.path.join(A, "medicao_resumo.json"), encoding="utf-8"))
L = AC.Idioma("pt"); n = L.n


class Doc(AC.Doc):
    """Uma coluna, A4, títulos com estilo do Word (entram no sumário)."""
    def cap(self, num, txt):
        if num > 1:
            self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        self.d.add_heading(f"{num}. {txt}", level=1)

    def sec(self, txt):
        self.d.add_heading(txt, level=2)

    def quadro(self, titulo, linhas):
        t = self.d.add_table(rows=1, cols=1); t.style = "Table Grid"; c = t.rows[0].cells[0]
        c.paragraphs[0].add_run(titulo).bold = True
        for ln in linhas:
            c.add_paragraph(ln, style="List Bullet")
        self.d.add_paragraph()

    def figs(self, itens, larg=15.5):
        return [self.fig(os.path.join(FIG, a) if not os.path.isabs(a) else a, leg, larg) for a, leg in itens]


def unifilar(arq):
    """Unifilar geral do caso principal com os pontos de medição (desenho próprio, sem dado do cliente além do estudo)."""
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 7)
    k = dict(color="k", lw=1.4)
    ax.plot([1, 9], [6.5, 6.5], **k); ax.text(5, 6.62, "Rede da distribuidora 23,1 kV – Scc ≈ 80 MVA", ha="center", fontsize=8)
    for x, nm in ((3.2, "TR1"), (6.8, "TR2")):
        ax.plot([x, x], [6.5, 5.9], **k)
        for y in (5.7, 5.4):
            ax.add_patch(plt.Circle((x, y), 0.22, fill=False, lw=1.4))
        ax.plot([x, x], [5.18, 4.3], **k); ax.text(x + 0.35, 5.5, f"{nm} 1000 kVA\n23,1 kV / 380 V\nZ 5,98 % – seco", fontsize=7, va="center")
    ax.plot([3.2, 6.8], [4.3, 4.3], **k); ax.plot([5, 5], [4.3, 3.5], **k)
    ax.add_patch(plt.Rectangle((4.85, 3.75), 0.3, 0.3, fill=False, lw=1.4)); ax.text(5.3, 3.9, "disjuntor geral", fontsize=7, va="center")
    ax.add_patch(plt.Circle((5, 4.15), 0.13, color="#c0392b")); ax.text(4.75, 4.15, "M1", color="#c0392b", fontsize=8, ha="right", va="center", weight="bold")
    ax.plot([0.8, 9.2], [3.5, 3.5], color="k", lw=3); ax.text(0.8, 3.62, "Barramento do painel das bombas – 380 V", fontsize=8)
    cargas = [(1.6, "Inversor\n500 cv", "M2"), (3.0, "Inversor\n500 cv", ""), (4.4, "Inversor\n500 cv", ""), (5.8, "Inversores\n100 e 60 cv", ""), (7.2, "Partidas suaves\n75 e 30 cv", ""),
              (8.6, "Inversor 300 cv\n(no gerador –\nfora do escopo)", "M3")]
    for x, t, m in cargas:
        ax.plot([x, x], [3.5, 2.3], **k); ax.add_patch(plt.Rectangle((x - 0.28, 1.75), 0.56, 0.55, fill=False, lw=1.2))
        ax.plot([x, x], [1.75, 1.3], **k); ax.add_patch(plt.Circle((x, 1.05), 0.25, fill=False, lw=1.2)); ax.text(x, 1.05, "M", ha="center", va="center", fontsize=7)
        ax.text(x, 0.65, t, ha="center", va="top", fontsize=6.5)
        if m:
            ax.add_patch(plt.Circle((x, 2.9), 0.13, color="#c0392b")); ax.text(x + 0.2, 2.9, m, color="#c0392b", fontsize=8, va="center", weight="bold")
    fig.tight_layout(); fig.savefig(arq); plt.close(fig); return arq


def gerar():
    D = Doc(L); c = AC.Cit(); M1, M2 = MR["M1"], MR["M2"]
    e2, e3 = M1["etapas"][0], M1["etapas"][-1]
    fx = lambda v, d=1: L.faixa(v, d)
    # ---------------- capa ----------------
    D.p("Filtros de harmônicas do problema ao painel instalado", bold=True, center=True, size=20)
    D.p("Medição, diagnóstico, simulação em vários programas e projeto de filtros dessintonizados, sintonizados, amortecidos, "
        "ativos e mistos – com casos reais de campo", center=True, size=13)
    D.p("Guilherme Schallenberger – Electric Consultoria e Serviços (electricservice.com.br)", center=True, size=11)
    D.p("Documento técnico de referência – versão de trabalho. Os casos são identificados só pelo setor de atuação do cliente; "
        "os fabricantes de equipamentos aparecem como A, B e C.", center=True, italic=True, size=9)
    D.quadro("Como ler este documento",
             ["Cada afirmação vem acompanhada de uma figura ou tabela tirada de medição ou de simulação, e diz qual das duas é.",
              "Valor sem fonte primária (dado que o fabricante ou a distribuidora não publica) aparece marcado como PREMISSA.",
              "As simulações foram feitas em mais de um programa; o capítulo 4 mostra cada rede e a diferença entre os resultados.",
              "Os capítulos 5 a 7 comparam as soluções no mesmo modelo, validado contra a medição do capítulo 2."])
    # ---------------- 1 ----------------
    D.cap(1, "O problema do cliente")
    D.p("O caso principal é uma estação de bombeamento de água bruta de uma companhia de saneamento, no Sul do Brasil. O cliente "
        "relatava queima recorrente de transformadores e contratou três entregas: medição com três, dois e um motor em operação; "
        "diagnóstico e solução; e projeto executivo do filtro (memorial, arranjo dimensionado, esquemas, lista de materiais e "
        f"orçamento), conforme NR 10, NBR 5410 {c('nbr5410')}, IEEE 519 {c('ieee519')} e IEC 61000.")
    D.fig(unifilar(os.path.join(FIG, "unifilar_geral.png")), "Diagrama unifilar geral da estação e pontos de medição M1, M2 e M3.", 15.5)
    D.p("Dois transformadores a seco de 1000 kVA, 23,1 kV/380 V, alimentam em paralelo o barramento do painel das bombas. A carga "
        "principal são três bombas de 500 cv com inversores de 6 pulsos (ponte de diodos); há ainda inversores de 100 e 60 cv e duas "
        "partidas suaves. A estação não tem capacitores de correção de fator de potência.")
    D.tab("Requisitos de desempenho contratados", ["Grandeza", "Limite"],
          [["Distorção total de tensão (DHTv)", "≤ 5 %"], ["Tensão harmônica individual", "≤ 3 %"],
           ["Corrente harmônica ímpar h < 11 / 11–17 / 17–23", "7 / 3,5 / 2,5 %"], ["Corrente harmônica par (mesmas faixas)", "3,5 / 1,8 / 1,3 %"]])
    D.p(f"A meta de 5 % é mais severa que os 8 % da IEEE 519 e os 10 % do PRODIST {c('prodist')} para tensões até 1 kV. É ela que "
        "decide a solução: todas as alternativas deste documento são julgadas contra 5 % nas três fases.")
    # ---------------- 2 ----------------
    D.cap(2, "Medição")
    D.p(f"A medição foi feita em {M1['inicio'][8:10]}/03/2024, das {M1['inicio'][11:]} às {M1['fim'][11:]}, com três analisadores "
        f"Dranetz HDPQ instalados ao mesmo tempo, classe A da IEC 61000-4-30 {c('iec61000_4_30')}, com harmônicas pelo método da "
        f"IEC 61000-4-7 {c('iec61000_4_7')}. Os registros têm um ponto a cada 30 s ({M1['n']} pontos em M1) e capturas de forma de onda "
        "com 512 amostras por ciclo. Durante a medição o cliente operou primeiro com dois inversores de 500 cv e depois com três; "
        "essa manobra é o que permite tirar a impedância da rede da própria medição (capítulo 3).")
    D.sec("2.1 Ponto M1 – disjuntor geral")
    D.figs([("M1_tensao_corrente.png", "M1 – tensão fase-fase e corrente eficaz. A entrada do terceiro inversor aparece como um degrau de corrente."),
            ("M1_distorcao.png", "M1 – DHTv, DHTi e corrente harmônica total. A DHTv sobe com a carga; a DHTi em % cai porque a fundamental cresce mais que as harmônicas."),
            ("M1_potencias.png", "M1 – potência ativa, reativa fundamental e fator de potência (verdadeiro e de deslocamento)."),
            ("M1_harmonicas_tempo.png", "M1 – tensões e correntes harmônicas de 5ª, 7ª, 11ª e 13ª ordem na fase A."),
            ("M1_espectro_etapas.png", "M1 – espectro de tensão e de corrente com dois e com três inversores."),
            ("M1_fator_k.png", "M1 – fator K da corrente dos transformadores.")])
    D.tab("Resumo da medição em M1 por etapa de carga (valores médios; fases A / B / C)",
          ["Etapa", "I (A)", "DHTv (%)", "DHTi (%)", "V5 (%)", "I5 (A)", "P (kW)", "Q (kvar)", "FP", "Fator K"],
          [[e["etapa"].split(" (")[0], " / ".join(n(x, 0) for x in e["I"]), " / ".join(n(x) for x in e["DHTv"]), " / ".join(n(x, 1) for x in e["DHTi"]),
            " / ".join(n(x) for x in e["V5"]), " / ".join(n(x, 0) for x in e["I5"]), n(e["P"], 0), n(e["Q"], 0), n(e["FP"], 3),
            " / ".join(n(x, 1) for x in e["K"])] for e in M1["etapas"]])
    D.p(f"Com três inversores a DHTv fica em {fx(e3['DHTv'], 1)} %, mais que o dobro da meta, e a 5ª harmônica de tensão sozinha "
        f"({fx(e3['V5'], 1)} %) já ultrapassa o limite por ordem de 3 %. A fase A é sempre a mais distorcida. O fator de potência de "
        f"deslocamento é alto, como se espera de ponte de diodos; o fator de potência verdadeiro ({n(e3['FP'], 3)}) é reduzido pela "
        "distorção, e não por reativo. Isso já adianta uma conclusão de projeto: o problema aqui é harmônica, não falta de capacitor.")
    D.sec("2.2 Ponto M2 – entrada de um inversor de 500 cv")
    D.figs([("M2_tensao_corrente.png", "M2 – tensão e corrente na entrada de um inversor."),
            ("M2_distorcao.png", "M2 – DHTv, DHTi e corrente harmônica total na entrada do inversor."),
            ("M2_harmonicas_tempo.png", "M2 – harmônicas individuais na entrada do inversor."),
            ("M2_espectro_etapas.png", "M2 – espectro na entrada do inversor, com dois e com três inversores em operação na barra.")])
    D.tab("Resumo da medição em M2 (fases A / B / C)", ["Etapa na barra", "I (A)", "DHTv (%)", "DHTi (%)", "I5 (A)", "P (kW)", "FP"],
          [[e["etapa"].split(" (")[0], " / ".join(n(x, 0) for x in e["I"]), " / ".join(n(x) for x in e["DHTv"]), " / ".join(n(x, 1) for x in e["DHTi"]),
            " / ".join(n(x, 0) for x in e["I5"]), n(e["P"], 0), n(e["FP"], 3)] for e in M2["etapas"]])
    D.p("A corrente do inversor medido quase não muda quando o terceiro inversor entra, mas a tensão nos seus terminais fica mais "
        "distorcida: cada inversor sofre a distorção que os outros produzem na impedância comum da rede.")
    D.sec("2.3 Formas de onda e alta frequência")
    D.fig(os.path.join(FAC, "fig_onda_medida_pt.png"), "Tensão e corrente medidas na fase A em M1 com três inversores (512 amostras por ciclo) "
          "e detalhe dos entalhes de comutação (notches).", 15.5)
    D.p("A forma de onda mostra o que o registro de 30 s não mostra: a cada comutação da ponte a tensão dá um degrau (notch) e em "
        "seguida aparece uma oscilação amortecida de 2 a 3 kHz. No espectro das capturas, a fase A tem "
        f"{n(AC.HF['A'][AC.HF['bandas_lo_Hz'].index(2000)], 1)} V eficazes na faixa de 2,0 a 2,5 kHz e picos em ordens "
        "que uma ponte de 6 pulsos não emite (33ª a 57ª). O capítulo 3 explica de onde isso vem.")
    # ---------------- 3 ----------------
    D.cap(3, "Diagnóstico")
    D.sec("3.1 A impedância da rede tirada da medição")
    D.p(f"Comparando os patamares de dois e três inversores, a impedância harmônica vista da barra é Z_h = −ΔV_h/ΔI_h, admitindo "
        f"tensão de fundo constante {c('kasemuana')}. Para as ordens 5 a 13 a indutância resultou em {n(AC.Lmin, 1)} a {n(AC.Lmax, 1)} µH "
        f"(pelos dados de placa, 21,9 µH), e a tensão de fundo da "
        f"distribuidora em V5 ≈ {n(AC.cal['v_fundo'][5][0], 2)} % e V7 ≈ {n(AC.cal['v_fundo'][7][0], 2)} %.")
    D.tab("Indutância da rede por ordem, tirada da medição (µH)", ["Fase", "5ª", "7ª", "11ª", "13ª"],
          [[f] + [n(x, 1) for x in AC.L_th[f]] for f in "ABC"])
    D.sec("3.2 O que é a oscilação de 2 a 3 kHz")
    D.p(f"Vista da barra, a indutância da distribuidora ({n(AC.L_rede_bt * 1e6, 2)} µH referida à baixa tensão, para 80 MVA de "
        "curto-circuito) fica em paralelo com a capacitância da rede de média tensão. Esse circuito tem frequência natural "
        f"f = 1/(2π√LC). Para colocá-la onde foi medida, o modelo precisou de {n(AC.cal['C_mt_nf'], 0)} nF na média tensão (PREMISSA "
        f"ajustada à medição: a distribuidora não tem esse dado), o que dá {n(AC.f_res / 1e3, 2)} kHz. Cada comutação da ponte aplica um "
        f"degrau de tensão {c('ieee519_92')} que excita esse circuito, seis vezes por ciclo em cada inversor. É o mecanismo descrito "
        f"com retificadores a diodo em {c('hoevenaars', 'electrotek')}.")
    D.fig(os.path.join(FAC, "fig_hf_medido_simulado_pt.png"), "Tensão por banda de 500 Hz de 1,5 a 5,5 kHz: medido e simulado, com e sem a "
          "capacitância da média tensão. Sem ela a ressonância desaparece do modelo.", 12)
    D.quadro("Diagnóstico em resumo",
             [f"DHTv de {fx(e3['DHTv'], 1)} % com três inversores, contra meta contratada de 5 %.",
              "A 5ª harmônica domina; 7ª, 11ª e 13ª também passam de 3 % ou ficam próximas.",
              "Existe uma ressonância paralela entre a rede e a capacitância da média tensão, em 2 a 3 kHz, excitada pelos notches.",
              "Não há falta de reativo: o fator de potência de deslocamento é alto.",
              "A relação de causa com a queima dos transformadores não foi provada: o cliente não tinha datas nem laudos das falhas."])
    D.cap(4, "Modelo e conferência entre os programas")
    D.p("[Em elaboração: rede no ATP e no ATPDraw com o desenho, motor próprio em Python, OpenDSS e programa comercial de fluxo "
        "harmônico, lado a lado com a medição.]", italic=True)
    for i, t in enumerate(["Soluções passivas: dessintonizado, sintonizado e amortecido", "Soluções ativas: filtro ativo e compensador estático, IGBT e SiC",
                           "Solução mista", "Efeito nos inversores", "Da simulação ao painel", "A plataforma e o roteiro para outros casos",
                           "Outros casos de campo com filtro instalado"], 5):
        D.cap(i, t); D.p("[Em elaboração.]", italic=True)
    D.d.add_heading("Referências", level=1)
    for i, k in enumerate(c.ordem, 1):
        D.p(f"[{i}] " + dict(AC.REFS)[k][0], size=9)
    arq = os.path.join(SAIDA, "Referencia_Filtros_PT.docx"); D.d.save(arq); return arq, D.nfig, D.ntab


if __name__ == "__main__":
    print(gerar())
