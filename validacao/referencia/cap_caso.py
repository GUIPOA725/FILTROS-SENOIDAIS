"""Capítulos 5, 6, 7 e 9 da apostila (caso completo da estação de bombeamento), no nível de um relatório de campo completo:
instalação, medição por ponto com mínimo/médio/máximo por fase, espectros por configuração, formas de onda anotadas,
diagnóstico contra limites, capacidade do transformador (IEEE C57.110) e as soluções com os esforços nos componentes.
Os números vêm de campo_resumo.json (fig_campo.py), dos JSON do ATP e do estudo original em programa comercial. Sem nome de cliente."""
import json, os
import numpy as np

A = os.path.dirname(os.path.abspath(__file__)); FIG = os.path.join(A, "figuras"); FOT = os.path.join(A, "fotos_campo")
XREFS = {"c57110": ("IEEE Std C57.110-2018, \"IEEE Recommended Practice for Establishing Liquid-Immersed and Dry-Type Power and Distribution Transformer Capability When Supplying Nonsinusoidal Load Currents\".",),
         "ul1561": ("UL 1561, \"Dry-Type General Purpose and Power Transformers\" (definição do fator K).",),
         "dugan": ("R. C. Dugan, M. F. McGranaghan, S. Santoso, H. W. Beaty, \"Electrical Power Systems Quality\", McGraw-Hill (valores típicos de PEC-R por tipo de transformador).",),
         "iec61000_2_4": ("IEC 61000-2-4, \"Electromagnetic compatibility (EMC) – Part 2-4: Environment – Compatibility levels in industrial plants for low-frequency conducted disturbances\".",)}
# estudo original no programa comercial de fluxo harmônico (casos 1 a 6; correntes dos ramos do filtro lidas dos diagramas de resultado)
ESTAGIO = {"Q_kvar": 75.4, "V": 380, "cap_kvar": 245, "cap_V": 700, "L_uH": 230.26, "sintonia": 4.8, "I60_A": 114.7, "ind_I60_A": 125, "ind_Irms_A": 250, "fus_A": 300}
PTW_FILTRO = {"2 inversores, 2 estágios": (189.66, 124.19, 81.35), "3 inversores, 3 estágios": (179.72, 114.62, 80.27)}
PTW_DHTV = {"2inv": 9.1, "3inv": 11.7, "3inv_filtro": 6.0}
PTW_K = {"sem": 3.5, "com": 1.8}


def esforco_estagio(irms, thd_pct):
    """Esforços no capacitor e no indutor de um estágio, admitindo toda a corrente harmônica na 5ª ordem (pior caso para a tensão no capacitor)."""
    xc = ESTAGIO["cap_V"] ** 2 / (ESTAGIO["cap_kvar"] * 1e3); i1 = irms / np.sqrt(1 + (thd_pct / 100) ** 2); ih = i1 * thd_pct / 100
    in_cap = ESTAGIO["cap_kvar"] * 1e3 / (np.sqrt(3) * ESTAGIO["cap_V"]); v1 = i1 * xc * np.sqrt(3); v5 = ih * xc / 5 * np.sqrt(3)
    return {"I1": i1, "Ih": ih, "In_cap": in_cap, "I_pct_cap": 100 * irms / in_cap, "V1": v1, "V5": v5, "V_soma": v1 + v5, "V_pct": 100 * (v1 + v5) / ESTAGIO["cap_V"],
            "I_pct_ind": 100 * irms / ESTAGIO["ind_Irms_A"], "Q_kvar": 3 * (i1 ** 2 * xc + ih ** 2 * xc / 5) / 1e3, "Q_pct": 100 * 3 * (i1 ** 2 * xc + ih ** 2 * xc / 5) / 1e3 / ESTAGIO["cap_kvar"]}


def fhl_sim(s, pec=0.15, sn=2000.0):
    """FHL e capacidade admissível pelas ordens 5 a 37 de um resultado do ATP (pior fase)."""
    out = []
    for f in "ABC":
        h = np.array([1.0] + [float(k) for k in s[f]["Ih"]]); i = np.array([s[f]["I1"]] + list(s[f]["Ih"].values()))
        fhl = float(np.sum((i / i[0]) ** 2 * h ** 2) / np.sum((i / i[0]) ** 2)); out.append((fhl, float(np.sqrt((1 + pec) / (1 + fhl * pec))) * sn))
    return max(out)


def tab_estat(D, n, titulo, estat):
    fas = [g for g in estat if "total" not in g["fases"]]; tot = [g for g in estat if "total" in g["fases"]]
    f3 = lambda v, d: "—" if v is None else " / ".join(n(x, d) for x in v)
    D.tab(titulo + " – por fase (mínimo / médio / máximo)", ["Grandeza", "Fase A (ou A-B)", "Fase B (ou B-C)", "Fase C (ou C-A)"],
          [[g["grandeza"]] + [f3(v, g["casas"]) for v in g["fases"].values()] for g in fas])
    if tot:
        D.tab(titulo + " – totais trifásicos", ["Grandeza", "Mínimo", "Médio", "Máximo"], [[g["grandeza"]] + [n(x, g["casas"]) for x in g["fases"]["total"]] for g in tot])


def tab_princ(D, n, titulo, princ):
    D.tab(titulo, ["Ordem", "Hz", "Tensão A / B / C (% de V1)", "Corrente A / B / C (A)", "Corrente (% de I1)", "6 pulsos típico (%)", "6 pulsos ideal (%)"],
          [[f"{q['h']}ª", str(q["hz"]), " / ".join(n(x, 2) for x in q["V"]), " / ".join(n(x, 0) for x in q["IA"]), n(q["Ipct"], 1),
            n(q["teoria"], 1) if q["teoria"] else "—", n(q["ideal"], 1) if q["ideal"] else "—"] for q in princ])


def foto(D, nome, leg, larg=11.0):
    p = os.path.join(FOT, nome)
    if os.path.exists(p):
        D.fig(p, leg, larg)


def fundamentos(D, c, n):
    """Parte I: de onde vêm as harmônicas, ressonância, definições, limites e transformadores."""
    D.sec("1.1 De onde vêm as harmônicas")
    D.p("Carga não linear é aquela em que a corrente não acompanha a forma da tensão. Uma tensão senoidal aplicada a ela produz corrente "
        "distorcida; essa corrente, ao passar pela impedância da rede, deforma a tensão de todos os que estão ligados à mesma barra. "
        "Hoje a fonte principal são os conversores: inversores de frequência, retificadores, no-breaks e fontes chaveadas.")
    D.p("Um retificador de p pulsos, equilibrado e alimentado por tensão senoidal, só emite as ordens h = k·p ± 1 (k = 1, 2, 3…). "
        "Para 6 pulsos: 5ª, 7ª, 11ª, 13ª, 17ª, 19ª… Com corrente contínua perfeitamente lisa a amplitude seria 100/h % da fundamental. "
        "Na prática a indutância da rede, o reator de entrada e o reator do barramento de corrente contínua mudam esses valores: a 5ª "
        "sobe e as ordens altas caem. A tabela traz os dois conjuntos; o capítulo 7 compara ambos com a medição.")
    D.tab("Corrente harmônica de retificadores, em % da fundamental", ["Ordem", "Hz (60 Hz)", "6 pulsos ideal (100/h)", "6 pulsos típico", "12 pulsos típico"],
          [[f"{h}ª", str(60 * h), n(100 / h, 1), n(a, 1), n(b, 1)] for h, a, b in ((5, 37.6, 2.6), (7, 12.6, 1.6), (11, 7.0, 4.5), (13, 3.4, 2.9), (17, 2.9, 1.5), (19, 1.7, 1.0), (23, 1.1, 0.9), (25, 0.7, 0.8))])
    D.sec("1.2 Ressonância")
    D.p("Todo capacitor ligado à barra (banco, filtro, cabo longo, capacitância da rede de média tensão) forma com a indutância da rede um "
        "circuito ressonante paralelo. Na frequência de ressonância a impedância vista pela carga fica alta, e uma corrente harmônica "
        "pequena nessa frequência produz uma tensão grande. A ordem de ressonância de um banco é estimada por "
        "h_res = √(Scc / Qbanco), com a potência de curto-circuito Scc e a potência do banco Qbanco na mesma unidade; a frequência, por "
        "f_res = 1 / (2π√(L·C)). A figura do capítulo 3 mostra o efeito.")
    D.sec("1.3 Definições usadas")
    D.lista(["Distorção harmônica total de tensão (DHTv): raiz da soma dos quadrados das tensões harmônicas das ordens 2 a 50, dividida pela fundamental.",
             "Distorção harmônica total de corrente (DHTi): o mesmo para a corrente. Como a base é a fundamental do instante, uma DHTi alta com carga baixa pode significar pouca corrente em ampères. Por isso este material mostra sempre os ampères.",
             "Fator de potência verdadeiro: potência ativa dividida pela aparente, incluindo as harmônicas. Fator de deslocamento: cosseno do ângulo entre tensão e corrente de 60 Hz. A diferença entre os dois é efeito da distorção, e capacitor não a corrige.",
             "Fator de crista: pico dividido pelo valor eficaz (1,41 para senoide)."])
    D.sec("1.4 Limites")
    D.tab("Limites de distorção total de tensão em baixa tensão, por documento", ["Documento", "Onde se aplica", "DHTv", "Observação"],
          [[f"IEEE 519-2014 {c('ieee519')}", "Ponto de acoplamento comum, V ≤ 1 kV", "8 %", "5 % por ordem; limita também a corrente injetada conforme a relação Icc/IL"],
           [f"PRODIST, Módulo 8 {c('prodist')}", "Ponto de conexão, Vn ≤ 1 kV", "10 %", "Percentil 95 % de 1.008 leituras de 10 minutos (7 dias); limites próprios para ordens pares, ímpares e múltiplas de 3"],
           [f"IEC 61000-2-4 {c('iec61000_2_4')}", "Dentro da planta, por classe de ambiente", "5 / 8 / 10 %", "Classe 1 (cargas sensíveis), classe 2 (igual à rede pública), classe 3 (barras de conversores)"],
           ["Contrato ou especificação do cliente", "O que o contrato disser", "o que for contratado", "Prevalece sobre os demais quando é mais exigente"]])
    D.p("Os três documentos medem coisas diferentes em lugares diferentes. O primeiro passo de qualquer estudo é escrever qual limite "
        "vale, em qual barra e com qual forma de apuração.")
    D.sec("1.5 O que as harmônicas fazem com o transformador")
    D.p(f"As perdas por correntes parasitas nos enrolamentos crescem com o quadrado da corrente e com o quadrado da ordem. A "
        f"IEEE C57.110 {c('c57110')} resume isso no fator de perda harmônica FHL = Σ(Ih/I1)²·h² / Σ(Ih/I1)², e dá a corrente máxima que um "
        f"transformador a seco comum pode fornecer com aquela forma de corrente: Imáx(pu) = √[(1 + PEC-R) / (1 + FHL·PEC-R)], em que PEC-R é "
        f"a perda por correntes parasitas nos enrolamentos em condição nominal, em pu da perda ôhmica. O fator K da UL 1561 {c('ul1561')} usa "
        "a mesma soma, mas na base da corrente nominal do transformador: serve para escolher um transformador novo, não para avaliar um "
        "existente. O capítulo 7 aplica a conta ao caso.")


def cap5(D, c, n):
    D.cap(5, "O problema e a instalação")
    D.sec("5.1 O que o cliente pediu")
    D.p("Estação de bombeamento de água bruta de uma companhia de saneamento, no Sul do Brasil: capta água de um rio e a recalca para a "
        "estação de tratamento que abastece a cidade. O cliente relatava queima recorrente de transformadores e contratou, por termo de "
        "referência, a medição de qualidade de energia com três, dois e um motor em operação, o diagnóstico e o projeto do filtro, "
        f"conforme NR 10, NBR 5410 {c('nbr5410')}, IEEE 519 e IEC 61000.")
    D.sec("5.2 A instalação")
    D.fig(os.path.join(FIG, "unifilar_geral.png"), "Diagrama unifilar geral e pontos de medição M1, M2 e M3.", 15.5)
    D.tab("Dados da instalação usados no estudo", ["Item", "Dado", "Fonte"],
          [["Rede da distribuidora", "23,1 kV; corrente de curto-circuito 2000 A; X/R = 8 (≈ 80 MVA)", "Estudo original; distribuidora"],
           ["Cabo de média tensão", "35 mm², 1 por fase, 20 m", "Unifilar do cliente"],
           ["Transformadores TR-01 e TR-02", "1000 kVA cada, a seco, 23,1 kV (triângulo) / 380 V (estrela), Dyn1, Z = 5,98 %, X/R 5,7", "Placa e folha de dados"],
           ["Transformadores – construção", "Enrolamentos de alumínio, classe F, elevação 105 °C, fator K = 1, sem blindagem eletrostática; perdas a vazio 2250 W e totais 9970 W", "Folha de dados do fabricante"],
           ["Cabos do TR-01 ao quadro de transferência", "5 × 150 mm² por fase (5 m até o disjuntor e 50 m até o quadro)", "Estudo original; levantamento"],
           ["Cabos do TR-02 ao quadro de transferência", "6 × 150 mm² por fase (5 m e 50 m)", "Estudo original; levantamento"],
           ["Cabos do quadro de transferência ao painel das bombas", "5 × 185 mm² por fase, 10 m", "Estudo original"],
           ["Disjuntor geral de 380 V", "2000 A, em caixa aberta", "Levantamento em campo"],
           ["Geradores", "2 × 1000 kVA e 1 × 500 kVA, 380 V", "Cliente"],
           ["Bombas principais", "3 motores de 500 cv, fator de potência 0,89, cada um com inversor de 6 pulsos (ponte de diodos), saída PWM sem filtro senoidal", "Levantamento"],
           ["Outras cargas", "Inversores de 100 e 60 cv; partidas suaves de 75 e 30 cv; um inversor de 300 cv que no dia estava alimentado só pelo gerador", "Levantamento"],
           ["Capacitores", "Não há", "Levantamento"]])
    D.p("Dois detalhes do levantamento pesam no diagnóstico. Os dois transformadores em paralelo não têm o mesmo número de cabos por fase "
        "(cinco em um, seis no outro), e no campo foram vistos cabos desconectados na saída de um deles. E os transformadores são comuns "
        "(fator K = 1, sem blindagem), alimentando quase só inversores.")
    foto(D, "sala_bombas.jpg", "Sala das bombas.", 8.5)
    foto(D, "paineis_inversores.jpg", "Painéis dos inversores das bombas.", 8.5)
    D.sec("5.3 Contra qual limite o resultado será julgado")
    D.tab("Requisitos de desempenho do caso", ["Grandeza", "Limite", "Origem"],
          [["Distorção total de tensão (DHTv) na barra de 380 V", "≤ 5 %", "Requisito do cliente"], ["Tensão harmônica individual", "≤ 3 %", "Requisito do cliente"],
           ["Corrente harmônica ímpar h < 11 / 11–17 / 17–23", "7 / 3,5 / 2,5 %", "Requisito do cliente"], ["Corrente harmônica par (mesmas faixas)", "3,5 / 1,8 / 1,3 %", "Requisito do cliente"],
           ["DHTv em barra de baixa tensão", "≤ 8 %", "IEEE 519-2014 (usado no estudo original)"]])


def cap6(D, c, n, R, MR, OE):
    P = R["pontos"]; M1, M2, M3 = P["M1"], P["M2"], P["M3"]; e2, e3 = M1["etapas"]
    D.cap(6, "Medição")
    D.sec("6.1 Plano de medição")
    D.p(f"Três analisadores classe A (IEC 61000-4-30 {c('iec61000_4_30')}; harmônicas pela IEC 61000-4-7 {c('iec61000_4_7')}) ligados ao mesmo "
        f"tempo em 05/03/2024, das {M1['inicio'][11:16]} às {M1['fim'][11:16]}. Um registro a cada 30 segundos com mínimo, médio e máximo de "
        f"cada grandeza ({M1['registros']} registros em M1, {M2['registros']} em M2 e {M3['registros']} em M3) e uma captura de forma de onda a cada "
        f"30 segundos, com 512 amostras por ciclo ({OE['M1_3inv']['capturas']} capturas válidas em M1). Tensões medidas direto no barramento; "
        "correntes com sensores flexíveis em cada fase.")
    D.tab("Pontos de medição e manobras", ["Ponto", "Onde", "O que mostra"],
          [["M1", "Entrada do disjuntor geral de 380 V, no painel das bombas", "O que a rede e os dois transformadores veem"],
           ["M2", "Entrada de um dos inversores de 500 cv", "O que um inversor emite e a tensão que ele recebe"],
           ["M3", "Entrada do inversor de 300 cv, alimentado só pelo gerador", "O mesmo tipo de carga em fonte fraca"],
           ["Manobra", f"Dois inversores de 500 cv até {R['troca_3inv'][11:16]}; a partir daí, três", "O degrau de carga, usado para calcular a impedância da rede (7.3)"]])
    foto(D, "m1_painel.jpg", "M1 – analisador ligado na entrada do disjuntor geral.", 8.0)
    foto(D, "m1_sensores.jpg", "M1 – sensores de corrente nos cabos de chegada. A barra tem cinco cabos ligados e furos vagos ao lado.", 11.5)
    foto(D, "m2_sensores.jpg", "M2 – sensores de corrente e pontas de tensão na entrada do inversor de 500 cv, depois dos fusíveis.", 10.5)
    foto(D, "cabos_barramento.jpg", "M3 – pontas de tensão nos bornes de entrada do inversor de 300 cv.", 10.5)
    D.p("O período de duas horas não serve para apurar indicadores do PRODIST, que exigem sete dias com leituras de 10 minutos. Serve para o "
        "que o projeto precisa: o espectro de cada condição de carga, as formas de onda e a impedância da rede.")
    # ---- M1
    D.sec("6.2 Ponto M1 – disjuntor geral")
    D.figs([("M1_tensao_corrente.png", "M1 – tensão fase-fase e corrente eficaz. O terceiro inversor entra às 10:39."),
            ("M1_distorcao.png", "M1 – DHTv, DHTi e corrente harmônica total."),
            ("M1_potencias.png", "M1 – potência ativa, reativa fundamental e fator de potência."),
            ("M1_harmonicas_tempo.png", "M1 – tensões e correntes harmônicas de 5ª, 7ª, 11ª e 13ª ordem, fase A."),
            ("M1_fator_k.png", "M1 – fator K da corrente, calculado pelo analisador.")])
    for e in M1["etapas"]:
        tab_estat(D, n, f"M1 – {e['nome']} ({e['registros']} registros)", e["estat"])
    for j, e in enumerate(M1["etapas"]):
        D.fig(os.path.join(FIG, e["figura"]), f"M1 – espectro de tensão e de corrente, máximos de cada ordem com {e['nome'].split(' de')[0]}.", 15.5)
        tab_princ(D, n, f"M1 – ordens de maior corrente com {e['nome'].split(' de')[0]} (máximos)", e["principais"])
    D.figs([("M1_espectro_etapas.png", "M1 – espectro médio (média das fases) nas duas etapas, lado a lado."),
            ("M1_onda_espectro_2inv.png", "M1 – forma de onda e espectro de uma captura com dois inversores."),
            ("M1_onda_espectro_3inv.png", "M1 – forma de onda e espectro de uma captura com três inversores.")])
    g = lambda e, nome: next(x for x in e["estat"] if x["grandeza"].startswith(nome))["fases"]
    i3, v3, d3 = g(e3, "Corrente"), g(e3, "Tensão fase-neutro"), g(e3, "DHTv")
    D.p(f"Leitura do M1. (1) A DHTv média passa de {n(g(e2, 'DHTv')['A'][1], 1)} % para {n(d3['A'][1], 1)} % na fase A quando o terceiro inversor "
        f"entra, e chega a {n(d3['A'][2], 1)} % no máximo. (2) A 5ª harmônica de tensão ({n(e3['principais'][1]['V'][0], 1)} % na fase A) "
        "sozinha já ultrapassa o limite de 8 % para a distorção total; a 7ª e a 11ª passam de 3 % nas três fases, e a 13ª em duas. "
        f"(3) A DHTi cai de {n(g(e2, 'DHTi')['A'][1], 1)} para {n(g(e3, 'DHTi')['A'][1], 1)} % com mais carga, mas a corrente de 5ª em ampères sobe "
        f"de {n(e2['principais'][1]['IA'][0], 0)} para {n(e3['principais'][1]['IA'][0], 0)} A: percentual menor não quer dizer problema menor. "
        f"(4) As fases não são iguais: com três inversores a corrente é {n(i3['A'][1], 0)} / {n(i3['B'][1], 0)} / {n(i3['C'][1], 0)} A, a fase A tem a "
        f"menor tensão ({n(v3['A'][1], 1)} V contra {n(v3['B'][1], 1)} V) e a maior distorção. "
        f"(5) O fator de deslocamento é {n(g(e3, 'Fator de deslocamento')['A'][1], 3)} e o fator de potência verdadeiro, {n(g(e3, 'Fator de potência')['A'][1], 3)}: "
        "o que reduz o fator de potência é a distorção. Não falta reativo. "
        f"(6) A corrente máxima registrada, {n(R['trafo']['Imax_A'], 0)} A, encosta na corrente nominal do disjuntor geral ({n(R['trafo']['IN_DJ_A'], 0)} A).")
    # ---- M2
    D.sec("6.3 Ponto M2 – entrada de um inversor de 500 cv")
    D.figs([("M2_tensao_corrente.png", "M2 – tensão e corrente na entrada de um inversor."),
            ("M2_distorcao.png", "M2 – DHTv, DHTi e corrente harmônica total."),
            ("M2_harmonicas_tempo.png", "M2 – harmônicas individuais, fase A.")])
    for e in M2["etapas"]:
        tab_estat(D, n, f"M2 – com {e['nome']} na barra ({e['registros']} registros)", e["estat"])
    e = M2["etapas"][-1]
    D.fig(os.path.join(FIG, e["figura"]), "M2 – espectro máximo de um inversor de 500 cv, com a referência de um retificador de 6 pulsos (traços: típico; cruzes: ideal).", 15.5)
    tab_princ(D, n, "M2 – ordens de maior corrente de um inversor de 500 cv (máximos, três inversores na barra)", e["principais"])
    D.figs([("M2_onda_espectro_2inv.png", "M2 – forma de onda e espectro com dois inversores na barra."),
            ("M2_onda_espectro_3inv.png", "M2 – forma de onda e espectro com três inversores na barra.")])
    D.p("Leitura do M2. A corrente do inversor medido quase não muda quando o terceiro entra, mas a DHTv nos seus terminais sobe de "
        f"{n(g(M2['etapas'][0], 'DHTv')['A'][1], 1)} para {n(g(e, 'DHTv')['A'][1], 1)} %: cada inversor recebe a distorção que os outros produzem na "
        f"impedância comum. O fator de crista da corrente ({n(g(e, 'Fator de crista')['B'][1], 2)}) e o formato de dois pulsos por semiciclo "
        "são os de uma ponte de diodos com reator.")
    # ---- M3
    e = M3["etapas"][0]
    D.sec("6.4 Ponto M3 – inversor de 300 cv no gerador")
    D.fig(os.path.join(FIG, "c_M3_tendencia.png"), "M3 – tensão, corrente, DHTv e DHTi.", 15.5)
    tab_estat(D, n, f"M3 – inversor em carga ({e['registros']} registros)", e["estat"])
    D.fig(os.path.join(FIG, e["figura"]), "M3 – espectro máximo de tensão e de corrente no gerador.", 15.5)
    tab_princ(D, n, "M3 – ordens de maior corrente (máximos)", e["principais"])
    D.fig(os.path.join(FIG, "c_M3_onda.png"), "M3 – formas de onda de tensão e de corrente.", 14.5)
    D.p(f"Leitura do M3. Com só {n(g(e, 'Corrente')['A'][1], 0)} A, um inversor de 300 cv produz DHTv de {n(g(e, 'DHTv')['C'][1], 1)} % no gerador, mais do "
        f"que três inversores de 500 cv produzem na rede. A reatância que um gerador apresenta às harmônicas (a subtransitória, tipicamente de 12 a 20 %) é bem maior que a de um transformador de "
        f"mesma potência (6 % aqui). E aqui as três fases são iguais (desequilíbrio de corrente de {n(g(e, 'Desequilíbrio de corrente')['total'][1], 1)} %, contra "
        f"{n(g(e3, 'Desequilíbrio de corrente')['total'][1], 1)} % em M1): o desequilíbrio visto em M1 vem do lado da rede, não do tipo de carga.")
    # ---- regime, desequilíbrio
    de = R["desequilibrio"]
    D.sec("6.5 Tensão em regime, desequilíbrio e fator de potência")
    D.fig(os.path.join(FIG, "c_desequilibrio.png"), "M1 – tensão fase-fase contra a faixa adequada, desequilíbrio de sequência negativa, e corrente e DHTv por fase nas duas etapas.", 15.5)
    D.p(f"A tensão fase-fase ficou entre {n(de['Vff_min'], 1)} e {n(de['Vff_max'], 1)} V, dentro da faixa adequada (353 a 399 V para 380 V). O "
        f"desequilíbrio de tensão não passou de {n(de['Vunb_max'], 2)} %, longe do limite de 3 %. O de corrente, porém, ficou em "
        f"{n(de['Iunb_med'], 1)} % em média, com a fase A sempre com a menor corrente e a maior distorção. Um desequilíbrio de corrente dez vezes "
        "maior que o de tensão, com carga trifásica equilibrada (os inversores), aponta para impedâncias diferentes por fase no caminho "
        "entre os transformadores e o painel.")
    # ---- formas de onda
    cm = R["comutacao"]["M1"]; af = R["alta_freq"]["M1_3inv"]; af2 = R["alta_freq"]["M1_2inv"]; hf = R["hf_tempo"]
    D.sec("6.6 Formas de onda: comutação e oscilação")
    D.fig(os.path.join(FIG, "c_M1_comutacao.png"), "M1, três inversores: um ciclo da tensão com os afundamentos de comutação, e a corrente ampliada em torno do zero.", 15.5)
    D.fig(os.path.join(FIG, "c_M2_comutacao.png"), "M2, mesma hora: a mesma forma na entrada do inversor.", 15.5)
    D.p("A ponte de diodos comuta seis vezes por ciclo. Em cada comutação duas fases ficam em curto pela indutância da rede por uma fração "
        "de milissegundo, e a tensão dá um degrau. Isso é esperado. O que não é esperado é o que vem depois do degrau: na fase A uma "
        "oscilação amortecida, lenta; nas fases B e C uma oscilação rápida, de amplitude maior "
        f"(pico acima da 40ª ordem de {n(cm['A']['hf_pico_V'], 0)} V na fase A e de {n(cm['B']['hf_pico_V'], 0)} e {n(cm['C']['hf_pico_V'], 0)} V nas "
        "fases B e C). A corrente repete o comportamento em torno do zero.")
    D.sec("6.7 Alta frequência, até 15 kHz")
    D.fig(os.path.join(FIG, "c_M1_alta_freq_3inv.png"), "M1, três inversores: espectro da tensão até 15 kHz e os mesmos dados em grupos de 200 Hz.", 15.5)
    D.fig(os.path.join(FIG, "c_M1_alta_freq_2inv.png"), "M1, dois inversores: mesma análise.", 15.5)
    D.fig(os.path.join(FIG, "c_hf_tempo.png"), "Frequência e amplitude da oscilação dominante em cada captura, nos pontos M1 e M2.", 15.5)
    D.p(f"Com 512 amostras por ciclo o analisador enxerga até 15 kHz. A fase A concentra energia entre 2 e 3,5 kHz (grupo de maior valor em "
        f"{n(af['A']['grupo_max_khz'], 1)} kHz, com {n(af['A']['grupo_max_pct'], 1)} % da fundamental). As fases B e C têm menos nessa faixa e mais "
        f"acima de 9 kHz (soma de 9 a 15 kHz: {n(af['A']['soma_9a15k_pct'], 1)} % na fase A contra {n(af['B']['soma_9a15k_pct'], 1)} e "
        f"{n(af['C']['soma_9a15k_pct'], 1)} % nas fases B e C). O conteúdo acima de 9 kHz está perto do limite do instrumento e deve ser lido "
        f"como indicação, não como valor. Ao longo das {hf['M1_2inv']['n'] + hf['M1_3inv']['n']} capturas de M1 a frequência dominante fica em "
        f"{n(hf['M1_2inv']['f_mediana_hz'] / 1000, 2)} kHz com dois inversores e passa a {n(hf['M1_3inv']['f_mediana_hz'] / 1000, 2)} kHz na maior parte "
        "das capturas com três. A DHTv oficial, que soma só até a 50ª ordem (3 kHz), não mostra nada disso.")


def cap7(D, c, n, R, AC):
    P = R["pontos"]; e2, e3 = P["M1"]["etapas"]; tr = R["trafo"]; cg = R["carga"]; tm = R["teoria_medido"]
    g = lambda e, nome: next(x for x in e["estat"] if x["grandeza"].startswith(nome))["fases"]
    D.cap(7, "Diagnóstico")
    D.sec("7.1 O medido contra cada limite")
    d2, d3 = g(e2, "DHTv"), g(e3, "DHTv"); pior = lambda d: max(v[2] for v in d.values()); v5 = max(e3["principais"][1]["V"])
    D.tab("M1 – maior valor medido contra cada limite", ["Grandeza", "2 inversores", "3 inversores", "Requisito do caso", "IEEE 519", "IEC 61000-2-4 classe 3", "PRODIST"],
          [["DHTv máxima (%)", n(pior(d2), 1), n(pior(d3), 1), "5", "8", "10", "10 (*)"],
           ["5ª harmônica de tensão (%)", n(max(e2["principais"][1]["V"]), 1), n(v5, 1), "3", "5", "8 (**)", "—"],
           ["7ª harmônica de tensão (%)", n(max(e2["principais"][2]["V"]), 1), n(max(e3["principais"][2]["V"]), 1), "3", "5", "7 (**)", "—"]])
    D.p("(*) O PRODIST apura o percentil 95 % de sete dias; o valor de duas horas é só indicativo, e o limite por grupo de ordens (7,5 % para as ímpares não múltiplas de 3) não se compara com uma ordem isolada. (**) Níveis de compatibilidade da classe 3 "
        "para a 5ª e a 7ª ordens. A instalação está fora do requisito do caso e da IEEE 519 já com dois inversores, e fora de todos os "
        "limites com três.")
    D.sec("7.2 A distorção cresce em linha reta com a carga")
    D.fig(os.path.join(FIG, "c_dhtv_x_carga.png"), "M1 – à esquerda, DHTv de cada registro de 30 s contra a corrente total; à direita, tensão contra corrente de cada ordem.", 15.5)
    D.p(f"Os {P['M1']['registros']} registros caem sobre uma reta: {n(cg['dhtv_por_100A'], 2)} ponto percentual de DHTv a cada 100 A, com "
        f"{n(cg['dhtv_intercepto'], 1)} % quando a corrente é zero. Esse valor na origem é a distorção que já vem da rede da distribuidora "
        f"(a seção 7.3 chega a número parecido por outro caminho). Pela reta, a DHTv passa de 5 % com cerca de {n(cg['corrente_para_5'], 0)} A e de "
        f"8 % com {n(cg['corrente_para_8'], 0)} A: um único inversor de 500 cv já leva a barra acima do requisito do caso, e dois a levam acima "
        f"da IEEE 519. Na corrente nominal do disjuntor geral a projeção é de {n(cg['dhtv_no_dj'], 1)} %. A reta vale enquanto a carga for do "
        "mesmo tipo.")
    D.sec("7.3 A impedância da rede tirada da medição")
    D.p(f"Comparando os patamares de dois e três inversores, Z_h = −ΔV_h/ΔI_h, admitindo tensão de fundo constante {c('kasemuana')}. "
        f"Para as ordens 5 a 13 a indutância resultou em {n(AC.Lmin, 1)} a {n(AC.Lmax, 1)} µH (21,9 µH pelos dados de placa dos dois "
        f"transformadores em paralelo), com tensão de fundo da distribuidora de V5 ≈ {n(AC.cal['v_fundo'][5][0], 2)} % e V7 ≈ "
        f"{n(AC.cal['v_fundo'][7][0], 2)} %.")
    D.tab("Indutância da rede por ordem, tirada da medição (µH)", ["Fase", "5ª", "7ª", "11ª", "13ª"], [[f] + [n(x, 1) for x in AC.L_th[f]] for f in "ABC"])
    z = cg["Z"]
    D.p(f"A divisão direta V_h/I_h (gráfico da direita na figura anterior) dá {n(z['5']['por_ordem_mohm'], 1)} mΩ por ordem na 5ª, "
        f"{n(z['7']['por_ordem_mohm'], 1)} na 7ª, {n(z['11']['por_ordem_mohm'], 1)} na 11ª e {n(z['13']['por_ordem_mohm'], 1)} na 13ª. Se a rede fosse "
        "só uma indutância e não houvesse tensão de fundo, os quatro valores seriam iguais. A 7ª fica mais alta porque parte da tensão de "
        "7ª ordem não é produzida pela carga: vem da distribuidora. Por isso o método do degrau é o correto, e a divisão direta "
        "superestima a impedância.")
    D.sec("7.4 O que a corrente medida diz sobre o inversor")
    D.fig(os.path.join(FIG, "c_teoria_x_medido.png"), "Corrente de um inversor de 500 cv (M2): medição contra o retificador ideal e contra os valores típicos de tabela.", 15.0)
    D.p(f"A 5ª medida ({n(tm['5'], 1)} %) fica acima da ideal (20 %) e abaixo do valor típico de tabela (37,6 %); a 7ª ({n(tm['7'], 1)} %) fica "
        "abaixo das duas. Esse formato é o de uma ponte de diodos com indutância no caminho (reator de entrada ou no barramento de "
        "corrente contínua), que alisa a corrente. Duas consequências: usar a tabela típica no lugar do espectro medido erraria a 5ª em "
        "quase 30 %; e o modelo de simulação precisa representar a ponte, o reator e o capacitor do inversor, não uma fonte de corrente "
        "fixa, porque a corrente muda quando a tensão na barra muda (é o que acontecerá ao ligar um filtro).")
    D.sec("7.5 Os transformadores")
    f = e3["c57110"]["pior"]; cc = e3["c57110"][f]; c2 = e2["c57110"][e2["c57110"]["pior"]]
    D.fig(os.path.join(FIG, "c_trafo_c57110.png"), "Fator de perda harmônica com três inversores e capacidade admissível dos dois transformadores, contra a placa e contra o máximo medido.", 15.5)
    D.tab("Capacidade dos transformadores com a corrente medida (IEEE C57.110, transformador a seco)", ["Grandeza", "2 inversores", "3 inversores"],
          [["Fator de perda harmônica FHL (pior fase)", n(c2["FHL"], 2), n(cc["FHL"], 2)],
           ["Fator K na base nominal dos transformadores (UL 1561)", n(c2["K_UL"], 2), n(cc["K_UL"], 2)],
           ["Corrente máxima admissível (pu), com PEC-R = 0,15", n(c2["Imax_pu"], 3), n(cc["Imax_pu"], 3)],
           ["Capacidade admissível dos dois transformadores (kVA)", n(c2["kVA"], 0), n(cc["kVA"], 0)],
           ["Potência aparente máxima medida (kVA)", "—", n(tr["Smax_kVA"], 0)],
           ["Carregamento sobre a placa (2000 kVA)", "—", n(100 * tr["Smax_kVA"] / 2000, 1) + " %"],
           ["Carregamento sobre a capacidade admissível", "—", n(100 * tr["Smax_kVA"] / cc["kVA"], 1) + " %"]])
    D.p(f"Com três inversores FHL = {n(cc['FHL'], 2)}. A 5ª ordem sozinha responde por cerca de 40 % da soma. Com PEC-R = 0,15 (PREMISSA do relatório original, "
        f"conservadora: o valor exato sairia do ensaio de perdas do fabricante, e os valores típicos publicados para transformador a seco "
        f"de até 1 MVA vão de 0,03 a 0,08 {c('dugan')}; a barra preta na figura mostra a faixa de 0,03 a 0,15) os dois transformadores podem fornecer {n(cc['Imax_pu'], 3)} pu, ou {n(cc['kVA'], 0)} kVA. O máximo medido foi "
        f"{n(tr['Smax_kVA'], 0)} kVA: {n(100 * tr['Smax_kVA'] / cc['kVA'], 0)} % da capacidade corrigida. O relatório de campo original, feito à mão em "
        "planilha, chegou a 0,866 pu e 1732 kVA; a conta automática reproduz o valor.")
    D.p("Ou seja: pela média dos dois transformadores, a distorção medida não explica sozinha a queima. Três pontos ficam em aberto e "
        "dependem de dados que o cliente não tinha. (1) A divisão de carga entre os dois: com número diferente de cabos e cabos "
        "desconectados, um transformador pode levar bem mais que a metade; só a medição da corrente de cada um responde. (2) A operação "
        "com o gerador e com todas as bombas, que não ocorreu no dia. (3) As datas e os laudos das falhas. Sem eles a relação de causa "
        "não se prova, e o relatório deve dizer isso.")
    D.sec("7.6 Desequilíbrio e cabos")
    D.p("A fase A tem a menor tensão, a menor corrente e a maior distorção em M1 e em M2, nas duas etapas; no gerador (M3) as três fases "
        "são iguais. A foto dos cabos de chegada mostra cinco terminais ligados e furos vagos na barra, e o levantamento anotou cinco "
        "cabos por fase em um transformador e seis no outro, além de cabos desconectados na saída de um deles. Cabos em paralelo lançados "
        "lado a lado, fora de trifólio, não dividem a corrente por igual e apresentam indutâncias diferentes por fase. A recomendação é "
        "independente do filtro: conferir e refazer as conexões, igualar o número de cabos e medir a corrente de cada transformador.")
    D.sec("7.7 A oscilação de 2 a 3 kHz")
    D.p(f"A indutância da distribuidora ({n(AC.L_rede_bt * 1e6, 2)} µH referida à baixa tensão) fica em paralelo com a capacitância da rede "
        f"de média tensão. Para reproduzir a frequência medida o modelo precisou de {n(AC.cal['C_mt_nf'], 0)} nF na média tensão "
        f"(PREMISSA ajustada à medição), o que dá {n(AC.f_res / 1e3, 2)} kHz. Cada comutação da ponte aplica um degrau de tensão "
        f"{c('ieee519_92')} que excita esse circuito. O mecanismo está descrito em {c('hoevenaars', 'electrotek')}.")
    D.fig(os.path.join(AC_FAC(AC), "fig_hf_medido_simulado_pt.png"), "Tensão por banda de 500 Hz, de 1,5 a 5,5 kHz: medido e simulado, com e sem a capacitância da média tensão.", 12)
    D.p("A diferença entre as fases (oscilação lenta na fase A, rápida nas fases B e C) não é reproduzida por um modelo com as três fases "
        "iguais. Ela é coerente com a assimetria dos cabos da seção 7.6, mas isso é hipótese: para confirmá-la seria preciso medir depois "
        "de corrigir as conexões. Importa para a solução porque qualquer filtro, passivo ou ativo, passa a fazer parte desse circuito: um "
        "capacitor muda a frequência de ressonância, e um filtro ativo tem filtro de saída e malha de controle que podem amortecer ou "
        "excitar a oscilação.")
    D.quadro("Diagnóstico em resumo",
             [f"DHTv de até {n(pior(d3), 1)} % com três inversores e {n(pior(d2), 1)} % com dois; requisito de 5 %. Cresce {n(cg['dhtv_por_100A'], 2)} ponto a cada 100 A.",
              f"A 5ª harmônica domina ({n(v5, 1)} % de tensão, {n(max(e3['principais'][1]['IA']), 0)} A); 7ª, 11ª e 13ª ficam acima ou perto de 3 %.",
              f"Cerca de {n(cg['dhtv_intercepto'], 1)} % da distorção já vem da rede da distribuidora (5ª e 7ª de fundo).",
              "Não falta reativo: fator de deslocamento de 0,97 a 0,98. Um filtro com muito reativo capacitivo deixaria a instalação capacitiva.",
              f"Transformadores a {n(100 * tr['Smax_kVA'] / cc['kVA'], 0)} % da capacidade corrigida pelas harmônicas (média dos dois); a divisão entre eles é desconhecida.",
              f"Disjuntor geral no limite: {n(tr['Imax_A'], 0)} A medidos para {n(tr['IN_DJ_A'], 0)} A nominais.",
              "Fase A diferente das outras em tensão, corrente e distorção; cabos em número desigual e desconectados.",
              "Oscilação de 2 a 3,5 kHz após cada comutação, fora do alcance da DHTv oficial, e diferente entre as fases.",
              "A relação com a queima dos transformadores não foi provada: faltam datas, laudos e a corrente de cada transformador."])


def AC_FAC(AC):
    return os.path.join(AC.RAIZ, "validacao", "casan_erab", "figuras")


def cap9(D, c, n, R, AC):
    FAC = AC_FAC(AC); t3 = lambda s: " / ".join(n(s[f]["THDv"], 2) for f in "ABC"); v5 = lambda s: n(max(s[f]["Vh"]["5"] for f in "ABC"), 2) if "Vh" in s["A"] else "—"
    i5 = lambda s: n(np.mean([s[f]["Ih"]["5"] for f in "ABC"]), 0) if "Ih" in s["A"] else "—"; ti = lambda s: n(np.mean([s[f]["THDi"] for f in "ABC"]), 1) if "THDi" in s["A"] else "—"
    s0, pas = AC.SIM["S0_C200"], AC.SIM["PAS_C200"]
    D.cap(9, "As soluções comparadas no mesmo modelo")
    D.sec("9.1 O ponto de partida: o filtro do estudo original")
    D.p(f"O estudo original do caso foi feito em programa comercial de fluxo harmônico, com os inversores como fontes de corrente com o "
        f"espectro medido, e avaliou seis casos: um, dois e três inversores, sem e com filtro. O filtro proposto foi um sintonizado na "
        f"5ª ordem, com três estágios automáticos de 75 kvar, um para cada bomba, e o limite adotado foi o de 8 % da IEEE 519 {c('ieee519')}.")
    D.tab("Um estágio do filtro original", ["Componente", "Especificação"],
          [["Potência em 380 V, 60 Hz", f"{n(ESTAGIO['Q_kvar'], 1)} kvar ({n(ESTAGIO['I60_A'], 1)} A)"], ["Sintonia", "ordem 4,8 (288 Hz)"],
           ["Capacitor", f"{ESTAGIO['cap_kvar']} kvar em {ESTAGIO['cap_V']} V, impregnado a óleo"],
           ["Indutor", f"{n(ESTAGIO['L_uH'], 2)} µH ± 2 % por fase, monofásico a seco com entreferro; {ESTAGIO['ind_I60_A']} A em 60 Hz, {ESTAGIO['ind_Irms_A']} A eficazes (DHTi de 150 %), fator de qualidade > 60"],
           ["Manobra e proteção", f"Chave seccionadora com fusíveis NH de {ESTAGIO['fus_A']} A; contator para carga capacitiva"],
           ["Supervisão", "Multimedidor por estágio com DHT de tensão e de corrente e saída a relé para desligar o estágio por corrente eficaz ou DHTi acima do ajuste"],
           ["Comando", "Controlador automático: um estágio entra com cada bomba"]])
    D.p("Por que 245 kvar em 700 V para entregar 75 kvar em 380 V: o capacitor de um filtro trabalha com a tensão da rede aumentada pelo "
        "reator (fator n²/(n² − 1) = 1,045 para n = 4,8) mais a tensão que as correntes harmônicas produzem nele. Escolher a tensão "
        "nominal bem acima dá a folga. Por que 4,8 e não 5,0: a sintonia exata tornaria a impedância do ramo quase nula para a 5ª, e o "
        "filtro absorveria também a 5ª que vem da distribuidora; além disso o capacitor perde capacitância com o tempo e a sintonia sobe.")
    linhas = []
    for nome, (irms, thd, q) in PTW_FILTRO.items():
        e = esforco_estagio(irms, thd)
        linhas.append([nome, n(irms, 1), n(thd, 0), n(e["I1"], 0) + " / " + n(e["Ih"], 0), n(e["I_pct_cap"], 0) + " %", n(e["V_soma"], 0) + " V (" + n(e["V_pct"], 0) + " %)", n(e["I_pct_ind"], 0) + " %"])
    D.tab("Esforços em cada estágio do filtro original, pelas correntes do estudo em fluxo harmônico",
          ["Condição", "Corrente eficaz (A)", "DHTi do ramo (%)", "60 Hz / harmônica (A)", "Corrente sobre a nominal do capacitor", "Tensão no capacitor, soma aritmética (sobre 700 V)", "Corrente sobre a eficaz do indutor"], linhas)
    D.p(f"A corrente harmônica em cada estágio é maior que a de 60 Hz. Mesmo assim os componentes ficam dentro dos limites: o capacitor "
        f"admite 1,3 vez a corrente nominal em regime {c('iec60831')} e a tensão somada fica abaixo da nominal. A tensão no capacitor foi "
        "calculada admitindo toda a corrente harmônica na 5ª ordem, que é o pior caso. O estágio mais carregado é o da operação com dois "
        "inversores: menos estágios dividem a corrente de 5ª da rede.")
    D.tab("Resultado do filtro original: programa de fluxo harmônico e modelo completo no tempo (DHTv na barra das bombas)",
          ["Condição", "Medido (fase A, máx.)", "Fluxo harmônico (estudo original)", "Modelo completo no ATP (fases A / B / C)"],
          [["2 inversores, sem filtro", n(max(next(x for x in R["pontos"]["M1"]["etapas"][0]["estat"] if x["grandeza"].startswith("DHTv"))["fases"]["A"]), 1), n(PTW_DHTV["2inv"], 1), "—"],
           ["3 inversores, sem filtro", n(max(next(x for x in R["pontos"]["M1"]["etapas"][1]["estat"] if x["grandeza"].startswith("DHTv"))["fases"]["A"]), 1), n(PTW_DHTV["3inv"], 1), t3(s0)],
           ["3 inversores, 3 × 75 kvar na 5ª", "—", n(PTW_DHTV["3inv_filtro"], 1), t3(pas)]])
    D.p(f"Sem filtro, o programa de fluxo harmônico fica um pouco abaixo da medição, bom resultado para um modelo de fonte de corrente. "
        f"Com o filtro a diferença aparece: {n(PTW_DHTV['3inv_filtro'], 1)} % contra {n(max(pas[f]['THDv'] for f in 'ABC'), 1)} % no modelo completo. "
        "A razão é física. Quando o filtro reduz a 5ª de tensão na barra, a ponte de diodos passa a conduzir de outra forma e emite mais "
        "corrente nas outras ordens; a fonte de corrente fixa não enxerga isso, nem a 5ª e a 7ª que vêm da distribuidora. O filtro "
        f"original atende o limite de 8 % que o estudo adotou, mas não o requisito de 5 % do caso.")
    D.fig(os.path.join(FAC, "fig_banco_x_atp_pt.png"), "Filtro sintonizado: o que o dimensionamento pelo fluxo harmônico previa e o que o modelo completo mostrou.", 13)
    # ---- passivos
    D.sec("9.2 Famílias passivas")
    S = AC.SOLS
    pasv = [("Sem filtro", s0, "—"), ("5ª: 3 × 75 kvar (filtro original)", pas, "225"), ("5ª (2 estágios) + 7ª", S["T_5x2_7"], "225"), ("5ª (1 estágio) + 7ª + 11ª", S["T_5x1_7_11"], "225"),
            ("5ª (2 estágios) + 7ª + 11ª", S["T_5x2_7_11"], "300"), ("5ª (3 estágios) + 7ª + 11ª", S["T_5x3_7_11"], "375"),
            ("5ª + ramo amortecido na 25ª", S["E1_P5_HP25"], "—"), ("5ª + ramo amortecido na 30ª", S["E2_P5_HP30"], "—")]
    D.tab("Filtros passivos no modelo completo, três inversores (meta: DHTv ≤ 5 %)", ["Arranjo (75 kvar por estágio)", "kvar em 380 V", "DHTv A / B / C (%)", "Maior 5ª de tensão (%)", "5ª na rede (A)", "DHTi na rede (%)"],
          [[a, q, t3(s), v5(s), i5(s), ti(s)] for a, s, q in pasv])
    D.p("Quatro lições da tabela. (1) Filtrar só a 5ª não basta: sobram a 7ª, a 11ª e a 13ª, que juntas ficam acima de 5 %. (2) Para "
        "atingir a meta em todas as fases são necessários ramos de 5ª, 7ª e 11ª e cinco estágios: 375 kvar. A carga consome cerca de "
        f"{n(next(x for x in R['pontos']['M1']['etapas'][1]['estat'] if x['grandeza'].startswith('Potência reativa'))['fases']['total'][1], 0)} kvar; "
        "com tudo ligado a instalação fica capacitiva, e os estágios precisam acompanhar as bombas. (3) Acrescentar um ramo amortecido "
        "ao filtro de 5ª piorou o resultado: o capacitor do ramo amortecido forma com o ramo de 5ª e com a rede uma ressonância paralela "
        "perto das ordens 11 a 13, onde o inversor emite. Filtro passivo não se soma: cada ramo novo muda a impedância vista pelos "
        "outros, e a varredura de impedância com todos os ramos é obrigatória. (4) A margem na fase A é pequena em todos os arranjos.")
    # ---- ativos
    D.sec("9.3 Filtros ativos e arranjo misto")
    N = AC.NC; ih = np.sqrt(sum(np.mean(q["IA"]) ** 2 for q in R["pontos"]["M1"]["etapas"][1]["principais"]))
    D.p(f"O filtro ativo mede a corrente da carga e injeta as harmônicas em oposição. Não acrescenta reativo capacitivo, acompanha a carga e "
        f"não cria ressonância paralela nas ordens baixas. A corrente harmônica a compensar, pelas dez maiores ordens medidas com três "
        f"inversores, é de {n(ih, 0)} A eficazes. O modelo usa seis módulos de 150 A em paralelo, com o transformador de corrente no lado da "
        "rede, e foi rodado para dois tipos de semicondutor (módulos com transistores de carbeto de silício, de chaveamento mais rápido, "
        "e com IGBT) e para três larguras de faixa de compensação.")
    atv = [("Ativo SiC, compensando até a 50ª", N["sic50"]), ("Ativo SiC, até a 25ª", N["sic25"]), ("Ativo SiC, até a 13ª", N["sic13"]),
           ("Ativo SiC, com 80 % de compensação", N["sic_eta80"]), ("Ativo IGBT, até a 50ª (valor conservador)", N["igbt50"]), ("Ativo IGBT, até a 25ª", N["igbt25"]),
           ("Misto: passivo + ativo", N["hibrido"])]
    D.tab("Filtros ativos e misto no modelo completo, três inversores (meta: DHTv ≤ 5 %)", ["Alternativa", "DHTv A / B / C (%)", "Atende 5 % nas três fases"],
          [[a, t3(s), "sim" if max(s[f]["THDv"] for f in "ABC") <= 5 else "não"] for a, s in atv])
    D.fig(os.path.join(FAC, "fig_alternativas_pt.png"), "DHTv das alternativas nas três fases, contra a meta de 5 %.", 14)
    D.p("A largura de faixa decide. Compensando só até a 13ª o filtro ativo não atinge a meta, porque as ordens 17 a 49 somadas ainda "
        "pesam; até a 25ª atende com pouca folga; até a 50ª atende com folga. Na compra, a capacidade em ampères por ordem alta (e não só "
        "a corrente nominal) é o dado a exigir do fabricante. O resultado do módulo com IGBT é apresentado como faixa: o valor da tabela "
        "é o conservador, e o modelo desse tipo de módulo ainda será calibrado com medições de uma unidade real.")
    D.fig(os.path.join(FAC, "fig_hf_alternativas.png"), "Efeito de cada alternativa na faixa de 1,5 a 5,5 kHz (oscilação da seção 7.7).", 12)
    # ---- trafo
    D.sec("9.4 O que cada solução devolve aos transformadores")
    alt = [("Sem filtro", s0), ("5ª: 3 × 75 kvar (filtro original)", pas), ("5ª (3 estágios) + 7ª + 11ª", S["T_5x3_7_11"])] + [(a, s) for a, s in (("Ativo SiC até a 50ª", N["sic50"]), ("Misto", N["hibrido"])) if "Ih" in s["A"]]
    base = fhl_sim(s0)[1]
    D.tab("Fator de perda harmônica e capacidade admissível dos transformadores por alternativa (ordens 5 a 37 do modelo; PEC-R = 0,15, PREMISSA)",
          ["Alternativa", "FHL (pior fase)", "Capacidade admissível (kVA)", "Ganho sobre a situação sem filtro (kVA)"],
          [[a, n(fhl_sim(s)[0], 2), n(fhl_sim(s)[1], 0), "—" if s is s0 else n(fhl_sim(s)[1] - base, 0)] for a, s in alt])
    D.p(f"O estudo original, pela mesma norma, estimou o fator de perda em {n(PTW_K['sem'], 1)} sem filtro e {n(PTW_K['com'], 1)} com o filtro de 5ª, "
        "e uma liberação de 168 kVA nos transformadores. O modelo completo dá a mesma ordem de grandeza para o filtro de 5ª e mostra "
        "quanto cada alternativa acrescenta.")
    # ---- comparação
    D.sec("9.5 Comparação final")
    D.tab("Alternativas lado a lado", ["Critério", "Sintonizado só na 5ª (original)", "Sintonizado 5ª + 7ª + 11ª", "Ativo até a 50ª", "Misto"],
          [["DHTv na pior fase (%)", n(max(pas[f]["THDv"] for f in "ABC"), 2), n(max(S["T_5x3_7_11"][f]["THDv"] for f in "ABC"), 2), n(max(N["sic50"][f]["THDv"] for f in "ABC"), 2), n(max(N["hibrido"][f]["THDv"] for f in "ABC"), 2)],
           ["Atende 5 %", "não", "sim, com pouca margem", "sim", "sim"],
           ["Reativo capacitivo em 60 Hz", "225 kvar", "375 kvar (acima do consumo da carga)", "nenhum", "o do ramo passivo"],
           ["Acompanha a variação de carga", "por estágios", "por estágios", "continuamente", "continuamente nas ordens do ativo"],
           ["Risco de ressonância com a rede", "pico abaixo da sintonia", "um pico abaixo de cada sintonia", "não cria nas ordens baixas; interage com a faixa de 2 a 3 kHz", "o do ramo passivo"],
           ["Sensível à 5ª e 7ª da distribuidora", "sim, absorve", "sim, absorve", "depende de onde fica o transformador de corrente: no lado da rede, compensa também o que a distribuidora provoca", "no ramo passivo"],
           ["Efeito do envelhecimento", "perde sintonia com a perda de capacitância", "idem, em três ramos", "não se aplica", "no ramo passivo"]])
    D.p("Perdas, espaço em painel e custo relativo de cada alternativa entram no capítulo 10, junto com o projeto físico.")
