"""v1.49.9 – PDF único para o fabricante dos módulos (filtro ativo AHF/SVG), em inglês E em português (pacotes separados).

Monta  EN_English/00_Review_and_RFQ_<Fab>_<cod>_EN.pdf  e  PT_Portugues/00_Revisao_e_Orcamento_<Fab>_<cod>_PT.pdf:
  Parte A – pedido de revisão e orçamento (capa, o que pedimos, conteúdo, dados do projeto, estudo ATP e TODAS as perguntas –
            o texto vem do e-mail gerado em 03_Manufacturer/Email_<Fab>_<cod>_EN.txt, fonte única);
  Parte B – documento mestre (cálculos, arranjo do rack, unifilar e estudo ATP); v1.49.11: sem esquema de comando e etiquetas
            do painel, que é nosso (o 3D fica: o fabricante aprova o painel).
Marcadores (índice do PDF) por seção do mestre e por anexo; os anexos são achados comparando a 1ª página de cada PDF do pacote
com as páginas do mestre. Imagens recomprimidas (150 dpi) para caber num e-mail.
Só lê arquivos do projeto – não inventa dado: o que não está no e-mail/mestre não entra.
"""
from __future__ import annotations

import datetime as _dt
import glob
import os
import re

ANEXOS = {  # (padrão no pacote do idioma, título do marcador, vai ao fabricante?)
    # v1.49.11: o painel (gabinete, comando, fiação, etiquetas, montagem) é NOSSO – o fabricante só recebe o que precisa para
    # validar, aprovar o nosso painel e cotar os módulos: unifilar, vistas, montagem 2D cotada, 3D e o estudo ATP.
    "en": [("05_Drawings/Single_Line_*.pdf", "Single-line diagram", True),
           ("05_Drawings/Panel_*.pdf", "Panel views and arrangement", True),
           ("05_Drawings/Panel_3D/Panel_2D_Assembly_*.pdf", "Panel 2D assembly (dimensioned)", True),
           ("05_Drawings/Panel_3D/Panel_3D_*.pdf", "Panel 3D views", True),
           ("05_Drawings/Schematics/Electrical_Schematic_*.pdf", "Electrical schematic (CT, power and communication wiring for approval)", False),
           ("05_Drawings/Schematics/Labels_*.pdf", "Identification labels", False),
           ("01_Engineering/ATP_High_Frequency_Study/HF_Interaction_Study_*_EN.pdf", "ATP high-frequency study (active filter × drives × transformer)", True)],
    "pt": [("05_Desenhos/Unifilar_*.pdf", "Unifilar", True),
           ("05_Desenhos/Painel_*.pdf", "Painel – vistas e arranjo", True),
           ("05_Desenhos/Painel_3D/Painel_2D_Montagem_*.pdf", "Painel – montagem 2D cotada", True),
           ("05_Desenhos/Painel_3D/Painel_3D_*.pdf", "Painel – vistas 3D", True),
           ("05_Desenhos/Esquema_Eletrico/Esquema_Eletrico_*.pdf", "Esquema elétrico (ligação de TC, força e comunicação para aprovação)", False),
           ("05_Desenhos/Esquema_Eletrico/Etiquetas_*.pdf", "Etiquetas de identificação", False),
           ("01_Engenharia/Estudo_ATP_Alta_Frequencia/Estudo_Alta_Frequencia_*_PT.pdf", "Estudo ATP de alta frequência (filtro ativo × inversores × trafo)", True)],
}
PASTA = {"en": "EN_English", "pt": "PT_Portugues"}
MESTRE = {"en": "Master_Design_Document_*_EN.pdf", "pt": "Documento_Mestre_*_PT.pdf"}
EMAIL = {"en": ("03_Manufacturer/Email_*_EN.txt", "PROJECT DATA", "PLEASE CONFIRM / INFORM", "Attached:"),
         "pt": ("03_Fabricante/Consulta_Fabricante_*.txt", "DADOS DO PROJETO", "POR FAVOR, CONFIRME / INFORME", "Anexos:")}
MAI = "A-ZÁÉÍÓÚÂÊÔÃÕÇ"


def _ler_email(en_dir, lang="en"):
    pad, ini, _, fim = EMAIL[lang]
    fs = sorted(glob.glob(os.path.join(en_dir, *pad.split("/"))))
    if not fs:
        return None, []
    linhas = open(fs[0], encoding="utf-8").read().splitlines()
    i0 = next((i for i, l in enumerate(linhas) if l.strip() == ini), None)
    i1 = next((i for i, l in enumerate(linhas) if l.startswith(fim)), len(linhas))
    return fs[0], (linhas[i0:i1] if i0 is not None else [])


def _norm(t):
    return re.sub(r"\s+", " ", t or "").strip()[:400]


def _achar_paginas(mestre, en_dir, lang="en"):
    """Página inicial de cada seção (título 'N. ...' no topo) e de cada anexo dentro do mestre."""
    secoes, anexos = [], []
    txt = [mestre[i].get_text() for i in range(mestre.page_count)]
    vistos = set()
    for i, pg_ in enumerate(mestre.pages(0, min(40, mestre.page_count))):     # títulos de seção: fonte ≥ 12 pt, "N. Título"
        for b in pg_.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(sp["text"] for sp in l["spans"]).strip()
                m = re.match(rf"^(\d{{1,2}})\. ([{MAI}].{{3,90}})$", t)
                if m and max(sp["size"] for sp in l["spans"]) >= 12 and m.group(1) not in vistos:
                    vistos.add(m.group(1))
                    secoes.append((f"{m.group(1)}. {m.group(2).strip()}", i))
    import pymupdf
    for pad, tit, vai in ANEXOS[lang]:
        for f in sorted(glob.glob(os.path.join(en_dir, *pad.split("/")))):
            try:
                p1 = _norm(pymupdf.open(f)[0].get_text())
            except Exception:                                   # noqa: BLE001
                continue
            if len(p1) < 30:
                continue
            ref = p1[:160]
            pg = next((i for i, t in enumerate(txt) if ref and ref in _norm(t)), None)
            if pg is None:                                      # comparação mais frouxa: 6 palavras seguidas
                ws = p1.split(" ")
                chave = " ".join(ws[min(3, len(ws)):min(3, len(ws)) + 6])
                pg = next((i for i, t in enumerate(txt) if chave and chave in _norm(t)), None)
            if pg is not None:
                anexos.append((tit, pg, vai))
            break
    anexos.sort(key=lambda x: x[1])
    return sorted(secoes, key=lambda x: x[1]), anexos


def gerar(pasta, cod, ped, versao="", log=print, lang="en", res=None):
    """Gera o PDF único do idioma para o fabricante. Devolve o caminho ou None (sem pacote/mestre do idioma)."""
    import pymupdf
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from . import marca as MARCA
    from .consolidado import _fonte, _limpa

    T = (lambda p_, e_: e_) if lang == "en" else (lambda p_, e_: p_)  # noqa: E731
    en_dir = os.path.join(pasta, PASTA[lang])
    ms = sorted(glob.glob(os.path.join(en_dir, MESTRE[lang])))
    if not os.path.isdir(en_dir) or not ms:
        return None
    arq_mail, corpo = _ler_email(en_dir, lang)
    q_ini = EMAIL[lang][2]
    fab_cod = str(getattr(ped, "fabricante", "") or "")
    try:
        from . import ativo_catalogo as AC
        fab = (AC.carregar().get(fab_cod) or {}).get("nome") or fab_cod.title()
    except Exception:                                           # noqa: BLE001
        fab = fab_cod.title()
    fab = {"COEPOWER": "CoePower", "Coepower": "CoePower"}.get(fab, fab)
    mestre = pymupdf.open(ms[0])
    secoes, anexos = _achar_paginas(mestre, en_dir, lang)
    # tira do mestre os anexos que são só do nosso painel (comando, etiquetas, 3D): cada anexo vai até o início do próximo
    inicios = sorted(p_ for _, p_, _ in anexos)
    fora = set()
    for t_, p_, vai in anexos:
        if not vai:
            fim_ = next((q for q in inicios if q > p_), mestre.page_count)
            fora.update(range(p_, fim_))
    omitidos = [t_ for t_, _, vai in anexos if not vai]
    if fora:
        manter = [i for i in range(mestre.page_count) if i not in fora]
        novo = {i: k for k, i in enumerate(manter)}
        mestre.select(manter)
        secoes = [(t_, novo[p_]) for t_, p_ in secoes if p_ in novo]
        anexos = [(t_, novo[p_], vai) for t_, p_, vai in anexos if vai and p_ in novo]
    anexos = [(t_, p_) for t_, p_, *_ in anexos]

    f, fb = _fonte()
    AZ = colors.HexColor("#1F3A5F")
    base = ParagraphStyle("b", fontName=f, fontSize=9.5, leading=13)
    E = dict(base=base,
             peq=ParagraphStyle("p", parent=base, fontSize=8, leading=10.5, textColor=colors.HexColor("#444444")),
             h1=ParagraphStyle("h1", parent=base, fontName=fb, fontSize=14, leading=18, textColor=AZ, spaceBefore=4, spaceAfter=6),
             h2=ParagraphStyle("h2", parent=base, fontName=fb, fontSize=11, leading=14, textColor=AZ, spaceBefore=8, spaceAfter=3, keepWithNext=1),
             cap=ParagraphStyle("c", parent=base, fontName=fb, fontSize=20, leading=26, alignment=TA_CENTER, textColor=AZ),
             capsub=ParagraphStyle("cs", parent=base, fontSize=12, leading=16, alignment=TA_CENTER),
             bul=ParagraphStyle("bu", parent=base, leftIndent=12, bulletIndent=2),
             q=ParagraphStyle("q", parent=base, fontSize=9, leading=12, leftIndent=16, firstLineIndent=-12, spaceAfter=2),
             cel=ParagraphStyle("ce", parent=base, fontSize=8.5, leading=11))
    titulo = T(f"Pedido de revisão do projeto e orçamento – módulos {fab}", f"Request for design review and quotation – {fab} modules")
    n_a = {}                                                    # páginas da parte A (para o índice)

    def cab(c, doc):
        W, H = doc.pagesize
        x0, x1 = doc.leftMargin, W - doc.rightMargin
        c.saveState()
        if os.path.exists(MARCA.LOGO):
            c.drawImage(MARCA.LOGO, x0, H - 16.5 * mm, width=8.5 * mm * MARCA.LOGO_PROP, height=8.5 * mm, mask="auto",
                        preserveAspectRatio=True)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawRightString(x1, H - 11 * mm, titulo[:95])
        c.setFont("Helvetica", 7.5)
        c.drawRightString(x1, H - 15 * mm, f"{cod}  ·  {_dt.date.today():%Y-%m-%d}")
        c.setStrokeColor(colors.HexColor("#7F7F7F"))
        c.setLineWidth(0.5)
        c.line(x0, H - 21 * mm, x1, H - 21 * mm)
        c.line(x0, 12 * mm, x1, 12 * mm)
        c.setFont("Helvetica", 6.5)
        c.setFillColor(colors.HexColor("#555555"))
        c.drawString(x0, 8.5 * mm, f"Electric Service – FSEN {versao}  ·  " + T("Parte A – pedido de revisão e perguntas",
                                                                                  "Part A – review request and questions"))
        c.drawRightString(x1, 8.5 * mm, T("pág. ", "page ") + str(doc.page))
        c.restoreState()

    def tab(linhas, larg):
        t = Table([[Paragraph(_limpa(x), E["cel"]) for x in r] for r in linhas], colWidths=larg)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F1")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    _esc = (res or {}).get("escolha") or {}
    _mm = (_esc.get("modulo") or {}).get("modelo", "")
    _svg = str(getattr(ped, "tipo", "")).lower() == "svg"
    _tp = "SVG" if _svg else "AHF"
    _qtd_pt = f": {_esc['n']} × {_mm} em rack" if _esc.get("n") and _mm else ""
    _qtd_en = f": {_esc['n']} × rack-mounted {_mm}" if _esc.get("n") and _mm else ""
    try:                                   # v1.53.1 (auditoria 2, achado 15): nº real de IHM (1 por gabinete físico)
        from . import painel_ativo as _PA
        _nihm = _PA.n_fisicos((res or {}).get("painel") or {}) if (res or {}).get("painel") else 0
    except Exception:
        _nihm = 0
    _ihm_pt = (f"{_nihm} IHM" + (" (uma por gabinete físico)" if _nihm > 1 else " para o painel inteiro") if _nihm else
               "a IHM que controla os módulos em paralelo (quantidade conforme a sua recomendação para o nosso arranjo de gabinetes)")
    _ihm_en = (f"{_nihm} HMI" + (" (one per physical cabinet)" if _nihm > 1 else " for the whole panel") if _nihm else
               "the HMI that controls the modules in parallel (quantity as you recommend for our cabinet arrangement)")

    def historia(nA):
        h = [Spacer(1, 30 * mm), Paragraph(_limpa(titulo.upper()), E["cap"]), Spacer(1, 6 * mm),
             Paragraph(_limpa((T("Compensador estático de reativos (SVG)", "Static var generator (SVG)") if _svg else
                               T("Filtro ativo de harmônicas (AHF)", "Active harmonic filter (AHF)"))
                              + f" – {getattr(ped, 'tensao_v', ''):g} V {getattr(ped, 'freq_hz', ''):g} Hz"), E["capsub"]),
             Paragraph(_limpa(T("Nossa referência ", "Our reference ") + cod), E["capsub"]), Spacer(1, 14 * mm),
             tab([[T("Item", "Item"), T("Valor", "Value")],
                  [T("De", "From"), T("Electric Service – Engenharia (Brasil)", "Electric Service – Engineering (Brazil)")],
                  [T("Para", "To"), f"{fab} – " + T("comercial e engenharia", "sales and engineering")],
                  [T("Cliente final / local", "End customer / site"), f"{getattr(ped, 'cliente', '') or '–'} – {getattr(ped, 'projeto', '') or '–'}"],
                  [T("Data", "Date"), f"{_dt.date.today():%Y-%m-%d}"],
                  [T("Este documento", "This document"),
                   T(f"Parte A (págs. 1–{nA}): o que pedimos, conteúdo, resumo do projeto e todas as perguntas. Parte B (a partir da "
                     f"pág. {nA + 1}): o documento mestre, com cálculos, unifilar, o painel (vistas, montagem 2D cotada e 3D) e o "
                     "estudo ATP de alta frequência." + (" O comando, a fiação e as etiquetas do painel são nossos e não vão neste "
                     "PDF: " + ", ".join(omitidos).lower() + "." if omitidos else ""),
                     f"Part A (pages 1–{nA}): what we ask you, contents, project summary and all our questions. "
                     f"Part B (from page {nA + 1}): our master design document with calculations, single-line diagram, the panel "
                     "(views, dimensioned 2D assembly and 3D) and the ATP high-frequency study." + (" The panel control, wiring "
                     "and labels are ours and are not included: " + ", ".join(omitidos).lower()
                     + "." if omitidos else ""))]], [45 * mm, 125 * mm]),
             PageBreak(),
             Paragraph(_limpa(T(f"Prezada equipe {fab},", f"Dear {fab} team,")), E["base"]), Spacer(1, 2 * mm),
             Paragraph(_limpa(T(
                 f"Agradecemos desde já o apoio de vocês neste projeto. Este documento reúne tudo o que preparamos para o filtro ativo de "
                 f"{getattr(ped, 'cliente', '') or 'nosso cliente'}, para que a sua engenharia possa analisar tudo num só lugar. Procuramos "
                 "deixar cada premissa clara; onde os seus dados ou a sua experiência indicarem outro caminho, a orientação de vocês é muito "
                 "bem-vinda e atualizamos o estudo.",
                 f"Thank you in advance for your support on this project. This document gathers everything we have prepared for the active "
                 f"filter of {getattr(ped, 'cliente', '') or 'our client'}, so that your engineers can review it all in one place. We have "
                 "tried to state every assumption clearly; wherever your data or experience point another way, your guidance is very "
                 "welcome and we will update the study accordingly.")), E["base"]), Spacer(1, 4 * mm),
             Paragraph(T("1. Escopo da revisão e do orçamento", "1. Requested review and quotation scope"), E["h1"])]
        h += [tab([[T(f"Fornecimento {fab}", f"Supplied by {fab}"), T("Fornecido e feito no Brasil pela Electric", "Supplied and built in Brazil by Electric")],
                   [T(f"Os módulos {_tp}{_qtd_pt} e {_ihm_pt}, que controla os módulos em paralelo, com os acessórios dos módulos e da IHM (kit de montagem em rack, cabos de "
                      "comunicação entre a IHM e os módulos, conectores de sinal), o manual, a curva de temperatura "
                      "e os documentos de importação. Opcional, cotado à parte: peças de reposição.",
                      f"The {_tp} modules{_qtd_en} and {_ihm_en}, which controls the modules in parallel, with the module and HMI accessories "
                      "(rack mounting kit, communication cables between the modules and to the HMI – CAN / RS485 as your design – "
                      "signal connectors), the manual, the temperature curve and the import documents. "
                      "Optional, quoted separately: spare parts."),
                    T("Gabinetes, disjuntores, barramentos, TCs, cabos e fiação, comando e sinalização, montagem, ensaios e "
                      "comissionamento. Pedimos a sua revisão e aprovação técnica do painel, não a cotação dele.",
                      "Cabinets, breakers, busbars, CTs, cables and wiring, control and signalling, assembly, tests and commissioning. "
                      "We ask for your technical review and approval of the panel, not a quotation for it.")]],
                  [80 * mm, 90 * mm]), Spacer(1, 3 * mm)]
        h += [Paragraph(_limpa(x), E["bul"], bulletText="•") for x in (
            T("Revisar a simulação (estudo ATP-EMTP) e as premissas que usamos para o módulo – principalmente a entrada dos inversores "
              "(reator/indutor CC), o chaveamento, o filtro de saída e os dados térmicos. Onde os seus dados reais forem diferentes, "
              "basta nos informar que atualizamos o estudo.",
              "Review the simulation (ATP-EMTP study) and the assumptions we used for your module – especially the drive input "
              "(reactor/DC choke), switching frequency, output filter and thermal data. Wherever your real data differ, please let "
              "us know and we will update the study."),
            T("Aprovar o painel que vamos montar no Brasil para os seus módulos (vistas, montagem 2D cotada e 3D: arranjo em rack, "
              "espaçamentos, entrada e saída de ar, disjuntores, ligação dos TC e comunicação), ou nos dizer o que ajustar "
              "para que atenda plenamente às suas recomendações e condições de garantia. O comando e a fiação do painel são nossos.",
              "Approve the panel we will build in Brazil for your modules (views, dimensioned 2D assembly and 3D: rack arrangement, "
              "clearances, air inlet and outlet, breakers, CT wiring and communication), or let us know what to adjust so that "
              "it fully meets your recommendations and warranty conditions. The panel control and wiring are supplied by us."),
            T("Confirmar a seleção dos módulos ou nos dar a sua recomendação.", "Confirm the module selection, or give us your recommendation."),
            T(f"Cotar os módulos{_qtd_pt}, a IHM e os acessórios dos módulos e da IHM. Nada do painel precisa ser cotado.",
              f"Quote the modules{_qtd_en}, the HMI and the module and HMI accessories. Nothing of the panel needs to be quoted."),
            T("Para a cotação bastam as perguntas da parte A da seção 4; as da parte B podem vir depois, no projeto executivo, quando "
              "for conveniente para a sua equipe. Nada aqui é definitivo antes da confirmação de vocês.",
              "For the quotation, only part A of section 4 is needed; part B can follow later, during the detailed design, whenever "
              "convenient for your team. Nothing in this document is final until you have confirmed it."))]
        h.append(Paragraph(T("2. Conteúdo", "2. Contents"), E["h1"]))
        lin = [[T("Parte / seção", "Part / section"), T("Página", "Page")],
               [T("Parte A – pedido de revisão e perguntas", "Part A – review request and questions"), "1"]]
        lin += [[T("Parte B – documento mestre do projeto", "Part B – master design document"), str(nA + 1)]]
        lin += [[f"    {t}", str(nA + 1 + p)] for t, p in secoes]
        lin += [[f"    {T('Anexo', 'Annex')} – {t}", str(nA + 1 + p)] for t, p in anexos]
        h.append(tab(lin, [145 * mm, 25 * mm]))
        h.append(Paragraph(T("As páginas são as deste PDF; os marcadores do PDF abrem cada seção.",
                             "The page numbers are those of this PDF; the PDF bookmarks open each section."), E["peq"]))
        if omitidos:
            h.append(Paragraph(_limpa(T("Não estão neste PDF (o painel é nosso): ", "Not in this PDF (the panel is ours): ")
                                      + ", ".join(omitidos).lower() + T(" – citados na lista de anexos da seção 11.",
                                                                        " – listed in the annex table of section 11.")), E["peq"]))
        h += [PageBreak(), Paragraph(T("3. Resumo do projeto e premissas",
                                       "3. Project summary and assumptions"), E["h1"])]
        if not corpo:
            h.append(Paragraph(T("(texto da consulta ao fabricante não encontrado – ver parte B)",
                                 "(the manufacturer e-mail of the project was not found – see Part B)"), E["base"]))
        sec_q = False
        for l in corpo:
            s = l.rstrip()
            if not s.strip():
                continue
            if s.strip() == q_ini:
                sec_q = True
                h += [PageBreak(), Paragraph(T("4. Perguntas técnicas para a sua confirmação", "4. Technical questions for your confirmation"), E["h1"])]
                continue
            if re.match(rf"^[{MAI}][{MAI}0-9 \-–()/,.×]+$", s.strip()) and not sec_q:
                h.append(Paragraph(_limpa(s.strip().capitalize()), E["h2"]))
            elif re.match(r"^(\d+|[AB]\d)\. ", s.strip()):
                h.append(Paragraph(_limpa(s.strip()), E["h2"]))
            elif s.lstrip().startswith("- "):
                h.append(Paragraph(_limpa(s.strip()[2:]), E["bul"], bulletText="•"))
            elif re.match(r"^\s+[a-z]\) ", s):
                h.append(Paragraph(_limpa(s.strip()), E["q"]))
            else:
                h.append(Paragraph(_limpa(s.strip()), E["base"]))
        h += [Spacer(1, 6 * mm), Paragraph(T(
            "Os dados marcados como PREMISSA no documento mestre (entrada dos inversores, capacitância do trafo, filtro de saída, modelo térmico) "
            "não são dados do fabricante; se puderem nos enviar os seus valores, rodamos o estudo de novo.",
            "Data marked as ASSUMPTION in the master design document (drive input, transformer capacitance, output filter, thermal model) are not "
            "manufacturer data; if you can send us your values, we will rerun the study."), E["peq"])]
        return h

    nome = T(f"00_Revisao_e_Orcamento_{fab.replace(' ', '')}_{cod}_PT.pdf", f"00_Review_and_RFQ_{fab.replace(' ', '')}_{cod}_EN.pdf")
    saida = os.path.join(en_dir, nome)
    tmp = os.path.join(en_dir, "_parteA.pdf")
    nA = 0
    # v1.50.0 (engenheiro, 23/12/2026): padrão do relatório RTM da PlataformaQEE (modelo Word) – o reportlab fica de reserva
    feito = False
    from . import rtm_rfq as RR
    if RR.ULTIMO.get(lang) and os.path.exists(RR.MODELO) and os.name == "nt":
        try:
            an_ = sorted(anexos, key=lambda x: x[1])
            lista = [(t_, mestre, p_, (an_[k + 1][1] - 1) if k + 1 < len(an_) else mestre.page_count - 1)
                     for k, (t_, p_) in enumerate(an_)]
            RR.gerar_pdf(saida, lang, ped, cod, fab, RR.snapshot(historia(0)), RR.ULTIMO[lang], lista, versao, log)
            feito = True
        except Exception as ex:                                 # noqa: BLE001
            log(f"   (RFQ no padrão RTM não gerado – {type(ex).__name__}: {ex}; segue o PDF anterior)")
    if not feito:
        tmp = os.path.join(en_dir, "_parteA.pdf")
        nA = 4
        for _ in range(3):                                          # nº de páginas da parte A entra no índice
            doc = SimpleDocTemplate(tmp, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=26 * mm, bottomMargin=18 * mm,
                                    title=titulo, author="Electric Service")
            doc.build(historia(nA), onFirstPage=cab, onLaterPages=cab)
            n = pymupdf.open(tmp).page_count
            if n == nA:
                break
            nA = n
        out = pymupdf.open(tmp)
        out.insert_pdf(mestre)
        pq = next((i + 1 for i in range(out.page_count) if T("4. Perguntas", "4. Questions") in out[i].get_text()), max(3, nA))
        p3 = next((i + 1 for i in range(out.page_count) if T("3. Resumo do projeto", "3. Project summary") in out[i].get_text()), 3)
        toc = [[1, T("Parte A – pedido de revisão e perguntas", "Part A – review request and questions"), 1],
               [2, T("O que pedimos", "What we ask you"), 2], [2, T("Conteúdo", "Contents"), 2],
               [2, T("Resumo do projeto", "Project summary"), p3], [2, T("Perguntas", "Questions"), pq],
               [1, T("Parte B – documento mestre do projeto", "Part B – master design document"), nA + 1]]
        toc += sorted([[2, t, nA + 1 + p] for t, p in secoes] + [[2, f"{T('Anexo', 'Annex')} – {t}", nA + 1 + p] for t, p in anexos],
                      key=lambda x: x[2])
        out.set_toc(toc)
        try:
            out.rewrite_images(dpi_threshold=160, dpi_target=150, quality=80)
        except Exception:                                           # noqa: BLE001  (pymupdf antigo)
            pass
        out.set_metadata({"title": f"{titulo} – {cod}", "author": "Electric Service", "subject": "Design review and RFQ"})
        out.save(saida, garbage=4, deflate=True)
        out.close()
    # v1.50.0 (engenheiro, 23/12/2026): o PDF vai ao fabricante escolhido – em EN e em PT nenhum outro fabricante e nenhuma outra
    # marca. O texto já sai neutro na origem (EN); o que sobrar (PT, anexos) é tarjado e trocado por "fabricante"/"manufacturer".
    from . import doc_mestre as DM
    _alvo_ant = DM.FAB_ALVO
    DM.FAB_ALVO = DM.FAB_ALVO or fab_cod
    try:
        doc_ = pymupdf.open(saida)
        sobra = DM.marcas_citadas(" ".join(p_.get_text() for p_ in doc_), fab_cod)
        n_tar = 0
        if sobra:
            rep = "manufacturer" if lang == "en" else "fabricante"
            for p_ in doc_:
                for f in sobra:
                    for r_ in p_.search_for(f):
                        p_.add_redact_annot(r_, text=rep, fontname="helv", fontsize=max(4.0, min(r_.height * 0.72, 8.0)), align=0)
                        n_tar += 1
                p_.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
            doc_.save(saida + ".tmp", garbage=4, deflate=True)
            doc_.close()
            os.replace(saida + ".tmp", saida)
        else:
            doc_.close()
        resto = DM.marcas_citadas(" ".join(p_.get_text() for p_ in pymupdf.open(saida)), fab_cod)
    finally:
        DM.FAB_ALVO = _alvo_ant
    if resto:
        log(f"   ATENÇÃO: o PDF ao fabricante ainda cita: {', '.join(resto)}")
    else:
        log(f"   PDF ao fabricante neutro ({lang.upper()}): só {fab} citado"
            + (f" – {n_tar} citação(ões) tarjada(s): {', '.join(sobra)}" if sobra else ""))
    if os.path.exists(tmp):
        os.remove(tmp)
    log(f"   PDF único para o fabricante ({lang.upper()}): {nome} – {pymupdf.open(saida).page_count} páginas, "
        f"{os.path.getsize(saida) / 1e6:.1f} MB (parte A {nA} págs. + mestre; {len(secoes)} seções, {len(anexos)} anexos marcados"
        + (f"; fora, por serem do nosso painel: {', '.join(omitidos)}" if omitidos else "") + ")")
    return saida
