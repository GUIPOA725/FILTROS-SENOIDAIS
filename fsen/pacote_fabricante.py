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
           ("05_Drawings/Schematics/Electrical_Schematic_*.pdf", "Electrical schematic", False),
           ("05_Drawings/Schematics/Labels_*.pdf", "Identification labels", False),
           ("01_Engineering/ATP_High_Frequency_Study/HF_Interaction_Study_*_EN.pdf", "ATP high-frequency study (AHF × drives × transformer)", True)],
    "pt": [("05_Desenhos/Unifilar_*.pdf", "Unifilar", True),
           ("05_Desenhos/Painel_*.pdf", "Painel – vistas e arranjo", True),
           ("05_Desenhos/Painel_3D/Painel_2D_Montagem_*.pdf", "Painel – montagem 2D cotada", True),
           ("05_Desenhos/Painel_3D/Painel_3D_*.pdf", "Painel – vistas 3D", True),
           ("05_Desenhos/Esquema_Eletrico/Esquema_Eletrico_*.pdf", "Esquema elétrico", False),
           ("05_Desenhos/Esquema_Eletrico/Etiquetas_*.pdf", "Etiquetas de identificação", False),
           ("01_Engenharia/Estudo_ATP_Alta_Frequencia/Estudo_Alta_Frequencia_*_PT.pdf", "Estudo ATP de alta frequência (AHF × inversores × trafo)", True)],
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


def gerar(pasta, cod, ped, versao="", log=print, lang="en"):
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

    def historia(nA):
        h = [Spacer(1, 30 * mm), Paragraph(_limpa(titulo.upper()), E["cap"]), Spacer(1, 6 * mm),
             Paragraph(_limpa(T("Filtro ativo de harmônicas", "Active harmonic filter")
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
             Paragraph(T("1. O que pedimos", "1. What we ask you"), E["h1"])]
        h += [Paragraph(_limpa(x), E["bul"], bulletText="•") for x in (
            T("Revisar a simulação (estudo ATP-EMTP) e as premissas usadas para o módulo – principalmente a entrada dos inversores "
              "(reator/indutor CC), o chaveamento, o filtro de saída e os dados térmicos – e corrigir com os dados reais.",
              "Review the simulation (ATP-EMTP study) and the assumptions we used for your module – especially the drive input "
              "(reactor/DC choke), switching frequency, output filter and thermal data – and correct any value with your real data."),
            T("APROVAR o painel que vamos montar no Brasil para os seus módulos (vistas, montagem 2D cotada e 3D: arranjo em rack, "
              "espaçamentos, entrada e saída de ar, disjuntor de cada módulo, ligação dos TC e comunicação) – ou dizer o que precisa "
              "mudar para manter a garantia. O comando e a fiação do painel são nossos.",
              "APPROVE the panel we will build in Brazil for your modules (views, dimensioned 2D assembly and 3D: rack arrangement, "
              "clearances, air inlet and outlet, breaker per module, CT wiring and communication) – or tell us what must change to "
              "keep your warranty. The panel control and wiring are ours."),
            T("Confirmar a seleção dos módulos ou dar a sua recomendação.", "Confirm the module selection, or give your recommendation."),
            T("Cotar SÓ OS MÓDULOS (gabinete, disjuntores, barramentos, TC, fiação e montagem são feitos no Brasil pela nossa montadora).",
              "Quote the MODULES ONLY (cabinet, breakers, busbars, CTs, wiring and assembly are made in Brazil by our panel builder)."),
            T("Responder as perguntas da seção 4 – estão todas aqui para que uma resposta feche o projeto. Para o ORÇAMENTO bastam "
              "a 1a (seleção) e a seção 7 (comercial); as demais podem vir depois, para o projeto executivo.",
              "Answer the questions in section 4 – we put all of them here so that one reply closes the design. For the QUOTATION "
              "only question 1a (selection) and section 7 (commercial) are needed; the others may follow for the detailed design."))]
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
        h += [PageBreak(), Paragraph(T("3. Resumo do projeto – o que simulamos e consideramos",
                                       "3. Project summary – what we simulated and considered"), E["h1"])]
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
                h += [PageBreak(), Paragraph(T("4. Perguntas – por favor, confirme / informe", "4. Questions – please confirm / inform"), E["h1"])]
                continue
            if re.match(rf"^[{MAI}][{MAI}0-9 \-–()/,.×]+$", s.strip()) and not sec_q:
                h.append(Paragraph(_limpa(s.strip().capitalize()), E["h2"]))
            elif re.match(r"^\d+\. ", s.strip()):
                h.append(Paragraph(_limpa(s.strip()), E["h2"]))
            elif s.lstrip().startswith("- "):
                h.append(Paragraph(_limpa(s.strip()[2:]), E["bul"], bulletText="•"))
            elif re.match(r"^\s+[a-z]\) ", s):
                h.append(Paragraph(_limpa(s.strip()), E["q"]))
            else:
                h.append(Paragraph(_limpa(s.strip()), E["base"]))
        h += [Spacer(1, 6 * mm), Paragraph(T(
            "Os dados marcados como PREMISSA na parte B (entrada dos inversores, capacitância do trafo, filtro de saída, modelo térmico) "
            "não são dados do fabricante; substitua pelos seus valores para rodarmos o estudo de novo.",
            "Data marked as ASSUMPTION in Part B (drive input, transformer capacitance, output filter, thermal model) are not "
            "manufacturer data; please replace them with your values so that we can rerun the study."), E["peq"])]
        return h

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
    nome = T(f"00_Revisao_e_Orcamento_{fab.replace(' ', '')}_{cod}_PT.pdf", f"00_Review_and_RFQ_{fab.replace(' ', '')}_{cod}_EN.pdf")
    saida = os.path.join(en_dir, nome)
    out.set_metadata({"title": f"{titulo} – {cod}", "author": "Electric Service", "subject": "Design review and RFQ"})
    out.save(saida, garbage=4, deflate=True)
    out.close()
    if lang == "en":                                            # o PDF vai ao fabricante escolhido: nenhum outro citado
        from . import doc_mestre as DM
        alvo = re.sub(r"\W", "", fab_cod).lower()
        txt_ = " ".join(p_.get_text() for p_ in pymupdf.open(saida))
        outros = sorted({f for f in DM.FABRICANTES_FILTRO if re.sub(r"\W", "", f).lower() != alvo and f.lower() in txt_.lower()})
        log(f"   ATENÇÃO: o PDF ao fabricante cita outro(s) fabricante(s): {', '.join(outros)}" if outros else
            f"   PDF ao fabricante neutro: nenhum outro fabricante de filtro citado (só {fab})")
    os.remove(tmp)
    log(f"   PDF único para o fabricante ({lang.upper()}): {nome} – {pymupdf.open(saida).page_count} páginas, "
        f"{os.path.getsize(saida) / 1e6:.1f} MB (parte A {nA} págs. + mestre; {len(secoes)} seções, {len(anexos)} anexos marcados"
        + (f"; fora, por serem do nosso painel: {', '.join(omitidos)}" if omitidos else "") + ")")
    return saida
