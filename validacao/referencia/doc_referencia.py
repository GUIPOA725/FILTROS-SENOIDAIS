"""Apostila de referência (REQ-DOC-022/023): filtros de harmônicas do problema ao painel instalado.
Molde de estrutura: guia + estudos de caso (EPRI TR-1000566, 2000) e apostila didática com casos reais (Grady, 2012);
figuras de campo em pares onda + espectro (IEEE PCIC 2022-0635). Só a estrutura vem desses documentos; texto, medições e
simulações são próprios. Sem nome de cliente (só o setor) e sem nome de fabricante (A, B, C). Número só de arquivo de
medição/simulação; sem fonte primária = PREMISSA.
uso: python fig_medicao.py ; python fig_onda_espectro.py ; python doc_referencia.py → gestao/saida/referencia_filtros/"""
import glob, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from docx.enum.text import WD_BREAK

A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(A, "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "validacao", "casan_erab")); sys.path.insert(0, RAIZ); sys.path.insert(0, A)
import fig_impedancia as FZ
import artigo_casan as AC                                    # números e figuras já rastreados do caso principal

FIG = os.path.join(A, "figuras"); FAC = os.path.join(RAIZ, "validacao", "casan_erab", "figuras")
RED = os.path.join(RAIZ, "gestao", "saida", "motores", "redes")
SAIDA = os.path.join(RAIZ, "gestao", "saida", "referencia_filtros"); os.makedirs(SAIDA, exist_ok=True)
MR = json.load(open(os.path.join(A, "medicao_resumo.json"), encoding="utf-8"))
OE = json.load(open(os.path.join(A, "onda_espectro_resumo.json"), encoding="utf-8"))
L = AC.Idioma("pt"); n = L.n


def conferencia(trecho):
    """Linhas da conferência entre motores gravada pela plataforma (dados/conferencias_motores) para o caso cujo nome contém `trecho`."""
    for f in glob.glob(os.path.join(RAIZ, "dados", "conferencias_motores", "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        if trecho.lower() in d["caso"].lower():
            return d
    return None


def sem_titulo(origem, destino, corte=48):
    """Copia uma figura da plataforma sem a faixa do título (o título traz o nome do cliente)."""
    im = Image.open(origem); im.crop((0, corte, im.size[0], im.size[1])).save(destino); return destino


class Doc(AC.Doc):
    def parte(self, txt):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE); self.d.add_heading(txt, level=0)

    def cap(self, num, txt):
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
        return [self.fig(a if os.path.isabs(a) else os.path.join(FIG, a), leg, larg) for a, leg in itens]


def unifilar(arq):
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
    t3 = lambda s: " / ".join(n(x, 2) for x in AC.thd3(s))
    pend = lambda t: D.p(f"[Em elaboração: {t}]", italic=True)
    # ================= capa =================
    D.p("Harmônicas na prática", bold=True, center=True, size=24)
    D.p("Medição, diagnóstico, simulação e projeto de filtros passivos e ativos", bold=True, center=True, size=15)
    D.p("Guia de engenharia com casos reais de campo", center=True, size=13)
    D.p("Filtros dessintonizados, sintonizados, amortecidos, ativos (IGBT e SiC) e mistos, com modelos validados por medição e "
        "conferidos em ATP, ATPDraw, Python e OpenDSS", center=True, size=10)
    D.p("Guilherme Schallenberger – Electric Consultoria e Serviços (electricservice.com.br)", center=True, size=11)
    D.p("Versão de trabalho. Os casos são identificados só pelo setor de atuação do cliente; os fabricantes aparecem como A, B e C.",
        center=True, italic=True, size=9)
    D.quadro("Como este material está organizado",
             ["Parte I – Guia: como reconhecer o problema, como conduzir a investigação, quais soluções existem e como simular com segurança.",
              "Parte II – Caso completo: uma estação de bombeamento, da medição ao painel, com todas as soluções comparadas no mesmo modelo.",
              "Parte III – Outros casos de campo, com medição antes e depois do filtro.",
              "Apêndices – lista de verificação para especificar e comissionar um filtro, e exercícios.",
              "Toda afirmação vem com figura ou tabela de medição ou de simulação, e diz qual das duas é. Valor sem fonte primária aparece como PREMISSA."])
    # ================= PARTE I =================
    D.parte("Parte I – Guia")
    D.cap(1, "Como o problema aparece")
    D.p("Quem chama o engenheiro raramente fala em harmônicas. Fala do que quebrou. A tabela abaixo relaciona o que o cliente relata "
        "com o que se deve medir para confirmar ou descartar harmônica como causa.")
    D.tab("Do relato do cliente à grandeza que confirma", ["O que o cliente relata", "O que medir", "O que procurar"],
          [["Transformador aquecendo ou queimando sem estar sobrecarregado", "Corrente por fase com espectro; fator K", "Fator K alto; perdas adicionais nos enrolamentos"],
           ["Capacitor estufado, fusível de banco abrindo", "Corrente do banco com forma de onda", "Corrente eficaz acima da nominal; uma ordem amplificada (ressonância)"],
           ["Disjuntor ou relé atuando sem motivo", "Forma de onda de corrente e de tensão", "Pico de corrente alto; múltiplas passagens por zero"],
           ["Inversor acusando falha de rede ou sobretensão", "Tensão nos terminais do inversor", "Entalhes de comutação (notches) e oscilação em alta frequência"],
           ["Multa ou notificação da distribuidora", "DHTv e correntes no ponto de entrega", "Limites do PRODIST ou do contrato"],
           ["Fator de potência baixo mesmo com banco ligado", "Fator de potência verdadeiro e de deslocamento", "Diferença entre os dois = efeito da distorção"]])
    D.p(f"Os limites que decidem o projeto são os do contrato ou, na falta dele, os do PRODIST {c('prodist')} e da IEEE 519 {c('ieee519')}. "
        "Antes de medir, é preciso saber contra qual limite o resultado será julgado.")
    D.cap(2, "Como conduzir a investigação")
    D.sec("2.1 O que pedir ao cliente antes de ir a campo")
    D.lista(["Diagrama unifilar atualizado, com potências e impedâncias dos transformadores.",
             "Lista das cargas não lineares: inversores (modelo, potência, se têm reator de entrada ou no barramento CC), retificadores, fornos, no-breaks.",
             "Bancos de capacitores existentes: potência, tensão nominal, se têm reator e de quanto.",
             "Nível de curto-circuito no ponto de entrega (a distribuidora informa) e estudo de proteção, se houver.",
             "Histórico das falhas: o que queimou, quando, em que condição de carga. Sem datas não se prova causa.",
             "Regime de operação: quantas máquinas rodam juntas, se há gerador e quais cargas ele alimenta."])
    D.sec("2.2 Onde e como medir")
    D.lista([f"Analisador classe A da IEC 61000-4-30 {c('iec61000_4_30')}, com harmônicas pelo método da IEC 61000-4-7 {c('iec61000_4_7')}.",
             "Um ponto no secundário do transformador (o que a rede vê) e um ponto em cada tipo de carga não linear (o que a carga emite). Medir os dois ao mesmo tempo, quando houver mais de um analisador.",
             "Registrar tendências (tensão, corrente, potências, DHTv, DHTi, harmônicas individuais) e também capturas de forma de onda: a tendência mostra quanto, a forma de onda mostra por quê.",
             "Pedir ao cliente para variar a carga durante a medição (ligar e desligar uma máquina). O degrau permite calcular a impedância da rede pela própria medição (seção 7.1).",
             "Anotar o horário de cada manobra. Sem isso a medição não se relaciona com a operação."])
    D.sec("2.3 Como apresentar a medição")
    D.p("Neste material cada ponto medido aparece sempre na mesma sequência: tensão e corrente no tempo; distorção total; potências "
        "e fator de potência; harmônicas individuais no tempo; espectro por etapa de carga; e o par forma de onda + espectro de uma "
        "captura representativa de cada etapa. O capítulo 6 mostra a sequência completa.")
    D.cap(3, "As soluções e onde cada uma se aplica")
    D.tab("Famílias de solução em baixa tensão", ["Solução", "O que faz", "Quando se aplica", "Cuidado principal"],
          [["Banco dessintonizado", "Corrige reativo sem amplificar harmônicas; filtra pouco", "Falta reativo e há harmônicas na barra", "Escolher a sintonia abaixo da menor ordem presente"],
           ["Filtro sintonizado", "Caminho de baixa impedância para uma ordem", "Uma ou duas ordens dominam e há espaço para reativo capacitivo", "Ressonância paralela logo abaixo da sintonia; sobrecarga por harmônica de fundo"],
           ["Filtro amortecido", "Passa-altas com resistor: atenua uma faixa", "Ordens altas ou ressonância em frequência alta", "Perda no resistor; calor a retirar do painel"],
           ["Filtro ativo", "Injeta a corrente harmônica em oposição", "Carga variável, várias ordens, pouco reativo a corrigir", "Capacidade em ampères; interação com ressonâncias da rede"],
           ["Compensador estático", "Injeta reativo indutivo ou capacitivo continuamente", "Reativo variável rápido, desequilíbrio", "Não é filtro: trata harmônicas só se tiver essa função"],
           ["Misto (passivo + ativo)", "Passivo tira as ordens baixas; ativo cuida do resto", "Muita 5ª e 7ª e ainda ordens altas a tratar", "Coordenar os dois para um não trabalhar contra o outro"]])
    D.fig(FZ.gerar(os.path.join(FIG, "impedancia_familias.png")), "Impedância vista da barra de 380 V em função da frequência, para a mesma rede "
          "sem capacitor, com banco puro, com banco dessintonizado, com filtro sintonizado na 5ª e com filtro amortecido (exemplo didático; "
          "parâmetros na figura).", 15.5)
    D.p("A figura resume o que separa as famílias passivas. O banco puro cria um pico de impedância (ressonância paralela) que pode "
        "cair em cima de uma ordem presente. O reator de dessintonia leva esse pico para baixo da 5ª. O filtro sintonizado abre um vale "
        "na ordem escolhida, mas mantém um pico logo abaixo dela. O amortecido troca a profundidade do vale por um comportamento suave "
        "nas frequências altas.")
    D.p(f"A norma de aplicação de filtros passivos usada aqui é a IEEE 1531 {c('ieee1531')}. O capítulo 9 compara todas essas famílias "
        "no mesmo caso, com os mesmos critérios.")
    D.cap(4, "Como simular e como saber se a simulação está certa")
    D.p("Uma simulação só vale como base de projeto depois de reproduzir a medição sem filtro. O roteiro usado neste material:")
    D.lista(["Montar a rede com cada equipamento separado (cada transformador, cada inversor, cada cabo), sem equivalentes.",
             "Ajustar só o que não tem dado de placa (tensão de fundo da distribuidora, capacitância da média tensão) e declarar o ajuste como PREMISSA.",
             "Comparar simulado e medido por fase: DHTv, 5ª harmônica de tensão e de corrente, fundamental, e a forma de onda sobreposta.",
             "Repetir o mesmo caso em programas de naturezas diferentes: no domínio do tempo (ATP, ATPDraw e um motor próprio em Python) e no domínio da frequência (matrizes em Python, OpenDSS e um programa comercial de fluxo harmônico).",
             "Só depois inserir o filtro. Com filtro não há medição: o resultado é conferido entre os programas."])
    D.p("O capítulo 8 aplica esse roteiro e mostra as diferenças encontradas.")
    # ================= PARTE II =================
    D.parte("Parte II – Caso completo: estação de bombeamento de água")
    D.cap(5, "O problema do cliente")
    D.p("Estação de bombeamento de água bruta de uma companhia de saneamento, no Sul do Brasil. O cliente relatava queima recorrente de "
        "transformadores e contratou medição com três, dois e um motor em operação, diagnóstico e solução, e o projeto executivo do "
        f"filtro, conforme NR 10, NBR 5410 {c('nbr5410')}, IEEE 519 e IEC 61000.")
    D.fig(unifilar(os.path.join(FIG, "unifilar_geral.png")), "Diagrama unifilar geral e pontos de medição M1, M2 e M3.", 15.5)
    D.p("Dois transformadores a seco de 1000 kVA, 23,1 kV/380 V, em paralelo. Três bombas de 500 cv com inversores de 6 pulsos (ponte de "
        "diodos), inversores de 100 e 60 cv e duas partidas suaves. Não há capacitores.")
    D.tab("Requisitos de desempenho contratados", ["Grandeza", "Limite"],
          [["Distorção total de tensão (DHTv)", "≤ 5 %"], ["Tensão harmônica individual", "≤ 3 %"],
           ["Corrente harmônica ímpar h < 11 / 11–17 / 17–23", "7 / 3,5 / 2,5 %"], ["Corrente harmônica par (mesmas faixas)", "3,5 / 1,8 / 1,3 %"]])
    D.cap(6, "Medição")
    D.p(f"Medição em {M1['inicio'][8:10]}/03/2024, das {M1['inicio'][11:]} às {M1['fim'][11:]}, com três analisadores classe A ligados ao "
        f"mesmo tempo. Um registro a cada 30 s ({M1['n']} em M1) e capturas de forma de onda com 512 amostras por ciclo "
        f"({OE['M1_3inv']['capturas']} capturas válidas em M1). O cliente operou com dois inversores de 500 cv e, às 10:39, ligou o terceiro.")
    D.sec("6.1 Ponto M1 – disjuntor geral")
    D.figs([("M1_tensao_corrente.png", "M1 – tensão fase-fase e corrente eficaz. O terceiro inversor entra às 10:39."),
            ("M1_distorcao.png", "M1 – DHTv, DHTi e corrente harmônica total."),
            ("M1_potencias.png", "M1 – potência ativa, reativa fundamental e fator de potência."),
            ("M1_harmonicas_tempo.png", "M1 – tensões e correntes harmônicas de 5ª, 7ª, 11ª e 13ª ordem, fase A."),
            ("M1_espectro_etapas.png", "M1 – espectro médio de tensão e de corrente com dois e com três inversores."),
            ("M1_onda_espectro_2inv.png", "M1 – forma de onda e espectro de uma captura com dois inversores."),
            ("M1_onda_espectro_3inv.png", "M1 – forma de onda e espectro de uma captura com três inversores. Os entalhes de comutação e a oscilação que os segue aparecem na tensão."),
            ("M1_fator_k.png", "M1 – fator K da corrente dos transformadores.")])
    D.tab("M1 – resumo por etapa de carga (médias dos registros de 30 s; fases A / B / C)",
          ["Etapa", "I (A)", "DHTv (%)", "DHTi (%)", "V5 (%)", "I5 (A)", "P (kW)", "Q (kvar)", "FP", "Fator K"],
          [[e["etapa"].split(" (")[0], " / ".join(n(x, 0) for x in e["I"]), " / ".join(n(x) for x in e["DHTv"]), " / ".join(n(x, 1) for x in e["DHTi"]),
            " / ".join(n(x) for x in e["V5"]), " / ".join(n(x, 0) for x in e["I5"]), n(e["P"], 0), n(e["Q"], 0), n(e["FP"], 3),
            " / ".join(n(x, 1) for x in e["K"])] for e in M1["etapas"]])
    D.p(f"Com três inversores a DHTv fica em {fx(e3['DHTv'], 1)} %, mais que o dobro da meta. A 5ª harmônica de tensão sozinha "
        f"({fx(e3['V5'], 1)} %) ultrapassa o limite de 3 % por ordem. A fase A é sempre a mais distorcida. O fator de potência verdadeiro "
        f"({n(e3['FP'], 3)}) é reduzido pela distorção e não por falta de reativo.")
    D.sec("6.2 Ponto M2 – entrada de um inversor de 500 cv")
    D.figs([("M2_tensao_corrente.png", "M2 – tensão e corrente na entrada de um inversor."),
            ("M2_distorcao.png", "M2 – DHTv, DHTi e corrente harmônica total."),
            ("M2_harmonicas_tempo.png", "M2 – harmônicas individuais, fase A."),
            ("M2_onda_espectro_2inv.png", "M2 – forma de onda e espectro com dois inversores na barra."),
            ("M2_onda_espectro_3inv.png", "M2 – forma de onda e espectro com três inversores na barra.")])
    D.tab("M2 – resumo (fases A / B / C)", ["Etapa na barra", "I (A)", "DHTv (%)", "DHTi (%)", "I5 (A)", "P (kW)", "FP"],
          [[e["etapa"].split(" (")[0], " / ".join(n(x, 0) for x in e["I"]), " / ".join(n(x) for x in e["DHTv"]), " / ".join(n(x, 1) for x in e["DHTi"]),
            " / ".join(n(x, 0) for x in e["I5"]), n(e["P"], 0), n(e["FP"], 3)] for e in M2["etapas"]])
    D.p("A corrente do inversor medido quase não muda quando o terceiro entra, mas a tensão nos seus terminais fica mais distorcida: cada "
        "inversor sofre a distorção que os outros produzem na impedância comum da rede.")
    D.sec("6.3 Alta frequência")
    D.fig(os.path.join(FAC, "fig_onda_medida_pt.png"), "M1, fase A, três inversores: detalhe dos entalhes de comutação e da oscilação de 2 a 3 kHz.", 15.5)
    D.p(f"Na faixa de 2,0 a 2,5 kHz a fase A tem {n(AC.HF['A'][AC.HF['bandas_lo_Hz'].index(2000)], 1)} V eficazes, e há picos em ordens que "
        "uma ponte de 6 pulsos não emite (33ª a 57ª).")
    D.cap(7, "Diagnóstico")
    D.sec("7.1 A impedância da rede tirada da medição")
    D.p(f"Comparando os patamares de dois e três inversores, Z_h = −ΔV_h/ΔI_h, admitindo tensão de fundo constante {c('kasemuana')}. "
        f"Para as ordens 5 a 13 a indutância resultou em {n(AC.Lmin, 1)} a {n(AC.Lmax, 1)} µH (21,9 µH pelos dados de placa), com tensão de "
        f"fundo da distribuidora de V5 ≈ {n(AC.cal['v_fundo'][5][0], 2)} % e V7 ≈ {n(AC.cal['v_fundo'][7][0], 2)} %.")
    D.tab("Indutância da rede por ordem, tirada da medição (µH)", ["Fase", "5ª", "7ª", "11ª", "13ª"],
          [[f] + [n(x, 1) for x in AC.L_th[f]] for f in "ABC"])
    D.sec("7.2 A oscilação de 2 a 3 kHz")
    D.p(f"A indutância da distribuidora ({n(AC.L_rede_bt * 1e6, 2)} µH referida à baixa tensão) fica em paralelo com a capacitância da rede "
        f"de média tensão. Para reproduzir a frequência medida o modelo precisou de {n(AC.cal['C_mt_nf'], 0)} nF na média tensão "
        f"(PREMISSA ajustada à medição), o que dá {n(AC.f_res / 1e3, 2)} kHz. Cada comutação da ponte aplica um degrau de tensão "
        f"{c('ieee519_92')} que excita esse circuito. O mecanismo está descrito em {c('hoevenaars', 'electrotek')}.")
    D.fig(os.path.join(FAC, "fig_hf_medido_simulado_pt.png"), "Tensão por banda de 500 Hz, de 1,5 a 5,5 kHz: medido e simulado, com e sem a "
          "capacitância da média tensão.", 12)
    D.quadro("Diagnóstico em resumo",
             [f"DHTv de {fx(e3['DHTv'], 1)} % com três inversores, contra meta de 5 %.",
              "A 5ª harmônica domina; 7ª, 11ª e 13ª passam de 3 % ou ficam perto.",
              "Ressonância paralela entre a rede e a capacitância da média tensão, em 2 a 3 kHz, excitada pelos entalhes de comutação.",
              "Não falta reativo: o fator de potência de deslocamento é alto.",
              "A relação com a queima dos transformadores não foi provada: não havia datas nem laudos das falhas."])
    D.cap(8, "Modelo e conferência entre os programas")
    D.sec("8.1 Modelo contra medição, sem filtro")
    V = AC.CASO["validacao"]
    D.tab("Simulado no ATP e medido em M1, três inversores", ["Grandeza", "Fase A (sim. / med.)", "Fase B (sim. / med.)", "Fase C (sim. / med.)"],
          [[nm] + [f"{n(V[k][f][0], d)} / {n(V[k][f][1], d)}" for f in "ABC"] for nm, k, d in
           (("DHTv (%)", "THDv", 2), ("5ª de tensão (%)", "V5", 2), ("5ª de corrente (A)", "I5", 0), ("DHTi (%)", "THDi", 1), ("Corrente fundamental (A)", "I1", 0), ("Tensão fundamental (V)", "V1", 1))])
    D.fig(sem_titulo(os.path.join(RED, "casan_onda.png"), os.path.join(FIG, "onda_medido_atp_python.png")),
          "Um ciclo medido (preto), simulado no ATP (vermelho) e no motor próprio em Python (azul tracejado), tensão e corrente das três fases, três inversores.", 16)
    D.p(f"A maior diferença de DHTv entre simulado e medido é de {n(AC.ERRV, 2)} ponto percentual. O modelo reproduz o formato da corrente "
        "de cada fase, os entalhes e a oscilação.")
    D.sec("8.2 Os programas entre si, com filtro ativo")
    cf = conferencia("CASAN")
    if cf:
        nome = {"python_f": "Python (frequência)", "opendss": "OpenDSS", "atp": "ATP", "atpdraw": "ATPDraw", "python_t": "Python (tempo)"}
        D.tab("Conferência entre programas – caso com filtro ativo de seis módulos (DHTv médio e maior diferença por ordem e por fase)",
              ["Programa A", "Programa B", "DHTv A (%)", "DHTv B (%)", "Ordem da maior diferença", "Diferença (%)", "Tolerância (%)"],
              [[nome.get(l["a"], l["a"]), nome.get(l["b"], l["b"]), n(l["dht_a"], 2), n(l["dht_b"], 2), f"{l['pior_ordem']}ª", n(l["pior_pct"], 2), n(l["limite"], 1)] for l in cf["linhas"]])
        D.p("ATP e ATPDraw rodam o mesmo caso e dão o mesmo resultado. O motor próprio no tempo concorda na DHTv e tem diferença maior em "
            "uma ordem isolada (coluna 'Diferença'). Os programas no domínio da frequência concordam entre si e com o ATP.")
    pend("desenho da rede de cada programa (ATPDraw, OpenDSS, programa comercial e Python) sem a identificação do cliente.")
    D.cap(9, "As soluções comparadas no mesmo modelo")
    base = AC.SIM["PAS_C200"]
    linhas = [["Sem filtro (base do modelo)", t3(base), "—"],
              ["Sintonizado 5ª (3 estágios) + 7ª + 11ª", t3(AC.SOLS["T_5x3_7_11"]), "passivo"],
              ["Sintonizado 5ª (2 estágios) + 7ª + 11ª", t3(AC.SOLS["T_5x2_7_11"]), "passivo"],
              ["Sintonizado 5ª + amortecido", t3(AC.SOLS["E1_P5_HP25"]), "passivo"],
              ["Filtro ativo SiC, 6 módulos, faixa até a 50ª", t3(AC.NC["sic50"]), "ativo"],
              ["Filtro ativo SiC, faixa até a 25ª", t3(AC.NC["sic25"]), "ativo"],
              ["Filtro ativo SiC, faixa até a 13ª", t3(AC.NC["sic13"]), "ativo"],
              ["Filtro ativo IGBT, faixa até a 50ª (conservador)", t3(AC.NC["igbt50"]), "ativo"],
              ["Misto: passivo + ativo", t3(AC.NC["hibrido"]), "misto"]]
    D.tab("DHTv simulada com três inversores, fases A / B / C (%) – meta 5 %", ["Alternativa", "DHTv A / B / C (%)", "Família"], linhas)
    D.fig(os.path.join(FAC, "fig_alternativas_pt.png"), "DHTv das alternativas nas três fases, contra a meta de 5 %.", 14)
    D.fig(os.path.join(FAC, "fig_hf_alternativas.png"), "Efeito de cada alternativa na faixa de 1,5 a 5,5 kHz.", 12)
    D.p("O resultado do filtro ativo com IGBT é apresentado como faixa: o valor da tabela é o conservador.")
    pend("esforços nos componentes dos passivos, varredura de impedância com cada filtro, corrente por módulo do ativo e comparação de perdas, espaço e custo relativo.")
    D.cap(10, "Da simulação ao painel")
    D.fig(os.path.join(FAC, "fig_banco_x_atp_pt.png"), "Filtro sintonizado: o que o dimensionamento do banco previa e o que o modelo completo mostrou.", 13)
    D.fig(os.path.join(FAC, "fig_planta_instalacao.png"), "Planta de instalação do painel, com as faixas livres de operação (sala = PREMISSA).", 13)
    pend("vistas 2D e 3D dos painéis passivo e ativo, esquemas, lista de materiais, perdas e ventilação.")
    # ================= PARTE III =================
    D.parte("Parte III – Outros casos de campo")
    for i, t in enumerate(["Indústria de têmpera de vidros – filtros sintonizados, medições antes e depois", "Indústria com banco dessintonizado – medições antes e depois",
                           "Indústria com filtro ativo IGBT de 150 A – base sem filtro e filtro em operação", "Aeroporto – filtro ativo dimensionado sem medição"], 11):
        D.cap(i, t); pend("unifilar, medição antes, simulação, medição depois, resumo.")
    D.parte("Apêndices")
    D.cap("A", "Lista de verificação para especificar e comissionar um filtro"); pend("dados de entrada, ensaios de fábrica, ensaios em campo, medição de aceitação.")
    D.cap("B", "Exercícios"); pend("exercícios com os dados dos casos.")
    D.d.add_heading("Referências", level=1)
    for i, k in enumerate(c.ordem, 1):
        D.p(f"[{i}] " + dict(AC.REFS)[k][0], size=9)
    arq = os.path.join(SAIDA, "Referencia_Filtros_PT.docx"); D.d.save(arq); return arq, D.nfig, D.ntab


if __name__ == "__main__":
    print(gerar())
