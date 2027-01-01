"""Identidade Electric nos documentos gerados: logo + dados da Electric Consultoria / Electric Service.

Um lugar só para o cabeçalho/rodapé de TODOS os documentos da plataforma (filtro senoidal, banco dessintonizado,
filtro sintonizado, AHF e SVG):
  • Word  – cabecalho_docx(): quadro no padrão RTM (logo | tipo, título, cliente | documento, revisão, data) e rodapé
            com site, e-mail, telefone, endereços e "Folha x/y";
  • PDF   – pagina_pdf(): logo + título/código no topo e dados da empresa + página no rodapé (reportlab);
  • Excel – xlsx(): cabeçalho/rodapé de impressão com as marcas, título, código e página.
Os dados vêm de dados/catalogo.yaml → empresa (editável)."""
from __future__ import annotations

import datetime as _dt
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(RAIZ, "dados", "marca", "logo_electric.png")
LOGO_PROP = 909 / 209                        # largura / altura do logo_electric.png

PADRAO = dict(nome="Electric Service", marcas=["Electric Consultoria", "Electric Service"], site="electricservice.com.br",
              email_geral="contato@electricservice.com.br", telefone_geral="(51) 3095-8200", cnpj="",
              enderecos=["Porto Alegre/RS – Av. Palmeira, 18, 2º andar, Petrópolis",
                         "São Paulo/SP – Av. Eng. Luís Carlos Berrini, 1140, 7º andar, Brooklin"])

_TIPOS = (("parecer", "PARECER TÉCNICO"), ("memorial", "MEMORIAL DE CÁLCULO"), ("proposta", "PROPOSTA TÉCNICO-COMERCIAL"),
          ("folha de dados", "FOLHA DE DADOS"), ("especifica", "ESPECIFICAÇÃO TÉCNICA"), ("lista de material", "LISTA DE MATERIAL"),
          ("question", "QUESTIONÁRIO TÉCNICO"), ("solicita", "SOLICITAÇÃO DE ORÇAMENTO"), ("caderno", "CADERNO DE MONTAGEM E ENSAIOS"),
          ("estudo", "ESTUDO TÉCNICO"), ("relatório", "RELATÓRIO TÉCNICO"), ("verifica", "VERIFICAÇÃO DE PROJETO"))


def empresa(cat=None) -> dict:
    """Dados da empresa: catalogo.yaml → empresa sobre os valores padrão."""
    emp = (cat or {}).get("empresa") if isinstance(cat, dict) else None
    if not emp:
        try:
            import yaml
            with open(os.path.join(RAIZ, "dados", "catalogo.yaml"), encoding="utf-8") as fh:
                emp = (yaml.safe_load(fh) or {}).get("empresa") or {}
        except Exception:
            emp = {}
    out = dict(PADRAO)
    out.update({k: v for k, v in emp.items() if v not in (None, "")})
    return out


def marcas(cat=None) -> str:
    return " · ".join(empresa(cat)["marcas"])


def contato(cat=None) -> str:
    e = empresa(cat)
    partes = [e["site"], e["email_geral"], e["telefone_geral"]] + ([f"CNPJ {e['cnpj']}"] if e.get("cnpj") else [])
    return " · ".join(p for p in partes if p)


def enderecos(cat=None) -> str:
    return "   |   ".join(empresa(cat)["enderecos"])


def tipo_doc(titulo: str) -> str:
    t = (titulo or "").lower()
    for chave, nome in _TIPOS:
        if chave in t:
            return nome
    return "DOCUMENTO TÉCNICO"


# ---------------------------------------------------------------------------------------------------------- Word
def _campo(par, instr):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    r = par.add_run()
    for tipo, txt in (("begin", None), (None, instr), ("separate", None), (None, "1"), ("end", None)):
        if tipo:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tipo)
        elif txt == instr:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = f" {instr} "
        else:
            el = OxmlElement("w:t"); el.text = txt
        r._r.append(el)
    return r


def _bordas(tab, cor="7F7F7F"):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tblPr = tab._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), cor)
        b.append(e)
    tblPr.append(b)


def cabecalho_docx(d, titulo: str, codigo: str, cliente: str = "", cat=None, tipo: str = "", rev: str = "0", data=None):
    """Cabeçalho (quadro RTM com logo) e rodapé Electric em todas as seções do documento Word."""
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt, RGBColor
    cinza = RGBColor(0x55, 0x55, 0x55)
    data = data or _dt.date.today()
    tipo = tipo or tipo_doc(titulo)
    for sec in d.sections:
        sec.top_margin = max(sec.top_margin or 0, Cm(3.4))
        sec.header_distance = Cm(0.7)
        sec.footer_distance = Cm(0.6)
        larg = (sec.page_width - sec.left_margin - sec.right_margin) if sec.page_width else Cm(17)
        hd = sec.header
        hd.is_linked_to_previous = False
        for p in hd.paragraphs:
            p.text = ""
        tab = hd.add_table(3, 3, larg)
        _bordas(tab)
        tab.autofit = False
        cols = (Cm(4.6), larg - Cm(4.6) - Cm(4.4), Cm(4.4))
        for row in tab.rows:
            for c, w in zip(row.cells, cols):
                c.width = w
        lg = tab.cell(0, 0).merge(tab.cell(2, 0))
        p = lg.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if os.path.exists(LOGO):
            p.add_run().add_picture(LOGO, width=Cm(3.9))
        q = lg.add_paragraph(marcas(cat))
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in q.runs:
            r.font.size = Pt(6.5); r.font.color.rgb = cinza
        celulas = ((0, 1, "TIPO:", tipo), (1, 1, "TÍTULO:", titulo), (2, 1, "CLIENTE/LOCAL:", cliente or "–"),
                   (0, 2, "DOCUMENTO Nº:", codigo or "–"), (1, 2, "REVISÃO:", str(rev)), (2, 2, "DATA:", f"{data:%d/%m/%Y}"))
        for i, j, rot, val in celulas:
            c = tab.cell(i, j)
            pr = c.paragraphs[0]
            a = pr.add_run(rot); a.font.size = Pt(6.5); a.font.color.rgb = cinza
            pv = c.add_paragraph()
            b = pv.add_run(str(val)); b.font.size = Pt(8.5); b.bold = True
            for pp in (pr, pv):
                pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.space_before = Pt(0)
        ft = sec.footer
        ft.is_linked_to_previous = False
        for p in ft.paragraphs:
            p.text = ""
        f1 = ft.paragraphs[0]
        f1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = f1.add_run(f"{marcas(cat)}  ·  {contato(cat)}     Folha nº: "); r.font.size = Pt(7.5)
        for instr, sep in (("PAGE", "/"), ("NUMPAGES", "")):
            k = _campo(f1, instr); k.font.size = Pt(7.5)
            if sep:
                s = f1.add_run(sep); s.font.size = Pt(7.5)
        f2 = ft.add_paragraph(enderecos(cat))
        f2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in f2.runs:
            r.font.size = Pt(6.5); r.font.color.rgb = cinza
    try:
        d.core_properties.author = empresa(cat)["nome"]
        d.core_properties.title = titulo
    except Exception:
        pass
    return d


# ---------------------------------------------------------------------------------------------------------- PDF
MARGEM_TOPO_MM = 24          # espaço que o cabeçalho ocupa: use topMargin >= isto
MARGEM_BASE_MM = 16


def ajustar_margens_pdf(doc):
    """Garante espaço para o cabeçalho/rodapé num SimpleDocTemplate/BaseDocTemplate ainda não construído."""
    from reportlab.lib.units import mm
    doc.topMargin = max(doc.topMargin, MARGEM_TOPO_MM * mm)
    doc.bottomMargin = max(doc.bottomMargin, MARGEM_BASE_MM * mm)
    return doc


def desenhar_pdf(c, doc, titulo: str = "", codigo: str = "", cat=None):
    """Desenha logo + título/código no topo e dados da empresa + página no rodapé (callback onPage do reportlab)."""
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    W, H = doc.pagesize
    x0, x1 = doc.leftMargin, W - doc.rightMargin
    c.saveState()
    h_logo = 8.5 * mm
    y_logo = H - 8 * mm - h_logo
    if os.path.exists(LOGO):
        c.drawImage(LOGO, x0, y_logo, width=h_logo * LOGO_PROP, height=h_logo, mask="auto", preserveAspectRatio=True)
    c.setFillColor(colors.HexColor("#555555"))
    c.setFont("Helvetica", 6.5)
    c.drawString(x0, y_logo - 3.2 * mm, marcas(cat))
    c.setFillColor(colors.HexColor("#222222"))
    c.setFont("Helvetica-Bold", 8.5)
    c.drawRightString(x1, H - 11 * mm, (titulo or "")[:95])
    c.setFont("Helvetica", 7.5)
    c.drawRightString(x1, H - 15 * mm, f"{codigo}  ·  {_dt.date.today():%d/%m/%Y}" if codigo else f"{_dt.date.today():%d/%m/%Y}")
    c.setStrokeColor(colors.HexColor("#7F7F7F"))
    c.setLineWidth(0.5)
    c.line(x0, H - 21 * mm, x1, H - 21 * mm)
    c.line(x0, 12 * mm, x1, 12 * mm)
    c.setFillColor(colors.HexColor("#555555"))
    c.setFont("Helvetica", 6.5)
    c.drawString(x0, 8.5 * mm, f"{marcas(cat)}  ·  {contato(cat)}")
    c.drawString(x0, 5.5 * mm, enderecos(cat))
    c.setFont("Helvetica", 7)
    c.drawRightString(x1, 8.5 * mm, f"pág. {doc.page}")
    c.restoreState()


def pagina_pdf(titulo: str = "", codigo: str = "", cat=None, extra=None):
    """Callback onPage pronto: cabeçalho/rodapé Electric (+ função extra(c, doc), se dada)."""
    def _cb(c, doc):
        desenhar_pdf(c, doc, titulo, codigo, cat)
        if extra:
            extra(c, doc)
    return _cb


# ---------------------------------------------------------------------------------------------------------- Excel
def _xl(txt):
    return str(txt).replace("&", "&&")


def xlsx(wb, titulo: str = "", codigo: str = "", cat=None):
    """Cabeçalho/rodapé de impressão Electric em todas as abas (o conteúdo das planilhas não muda)."""
    for ws in wb.worksheets:
        try:
            ws.oddHeader.left.text = _xl(marcas(cat)); ws.oddHeader.left.size = 8
            ws.oddHeader.center.text = _xl(titulo or ws.title); ws.oddHeader.center.size = 8
            ws.oddHeader.right.text = _xl(codigo) + ("  ·  " if codigo else "") + "&D"; ws.oddHeader.right.size = 8
            ws.oddFooter.left.text = _xl(contato(cat)); ws.oddFooter.left.size = 7
            ws.oddFooter.right.text = "Folha &P/&N"; ws.oddFooter.right.size = 7
        except Exception:
            pass
    try:
        wb.properties.creator = empresa(cat)["nome"]
        if titulo:
            wb.properties.title = titulo
    except Exception:
        pass
    return wb


# ---------------------------------------------------------------------------------------------------------- desenhos
def logo_fig(fig, rect, texto=True, cat=None):
    """Logo Electric (e, abaixo, as marcas) numa área da figura matplotlib: rect = [x, y, larg, alt] em fração da figura."""
    if not os.path.exists(LOGO):
        return None
    import matplotlib.image as mpimg
    ax = fig.add_axes(rect, zorder=6)
    ax.imshow(mpimg.imread(LOGO))
    ax.set_anchor("W")
    ax.axis("off")
    if texto:
        ax.text(0.0, -0.08, marcas(cat), transform=ax.transAxes, fontsize=5.5, color="#555", va="top")
    return ax
