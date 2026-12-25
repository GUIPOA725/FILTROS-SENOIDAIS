"""v1.50.0 – PDF ao fabricante (revisão + orçamento) no padrão RTM da PlataformaQEE (GeradorQEE 3.11, relatórios de 12/2026).

Pedido do engenheiro (23/12/2026): "deixar no nosso padrão de relatório de QEE ... o padrão anterior fica muito manjado de IA".
O conteúdo NÃO muda: é o mesmo da parte A (pacote_fabricante) e do documento mestre (doc_mestre) – aqui só a forma:
  * modelo Word RTM-QEE (dados/modelo_RTM_QEE.docx, cópia do MODELO_RTM-QEE.docm da QEE): capa colorida, cabeçalho Electric com
    tipo/título/cliente/documento/revisão/data, "Folha nº", índice de revisões e sumário;
  * parágrafos, listas e tabelas com os helpers XML da QEE (fsen/rtm_docxlib.py, cópia de qee/docxlib.py);
  * quadros de uma coluna do mestre (ex.: temperatura do local) no formato "constatação-chave" da QEE;
  * EN: rótulos fixos do modelo traduzidos (nunca português e inglês no mesmo relatório).
Os anexos (desenhos e estudo ATP, já em PDF) entram depois, com marcadores. Só Word (Windows) ou LibreOffice convertem; sem eles
o pacote_fabricante mantém o PDF anterior.
"""
from __future__ import annotations

import datetime as _dt
import html
import os
import re

from docx.oxml import parse_xml
from docx.shared import Cm

from . import rtm_docxlib as DX

MODELO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "modelo_RTM_QEE.docx")
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ULTIMO = {}                                     # lang -> história do documento mestre (snapshot, ver doc_mestre.gerar)

MESES_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
            "December"]
ROTULOS_EN = [  # texto fixo do modelo RTM-QEE → inglês
    ("RELATÓRIO TÉCNICO", "TECHNICAL REPORT"), ("Preparado para:", "Prepared for:"), ("Preparado por:", "Prepared by:"),
    ("ÍNDICE DE REVISÕES", "REVISION INDEX"), ("DESCRIÇÃO E/OU FOLHAS ATINGIDAS", "DESCRIPTION AND/OR SHEETS AFFECTED"),
    ("EMISSÃO ORIGINAL", "ORIGINAL ISSUE"), ("DATA", "DATE"), ("ESTUDO", "STUDY"), ("RELATÓRIO", "REPORT"),
    ("VERIFICAÇÃO", "CHECK"), ("APROVAÇÃO", "APPROVAL"), ("TIPO:", "TYPE:"),
    ("DOCUMENTO Nº:", "DOCUMENT No.:"), ("TÍTULO:", "TITLE:"), ("REVISÃO:", "REVISION:"), ("CLIENTE/LOCAL:", "CLIENT/SITE:"),
    ("DATA:", "DATE:"), ("Folha nº:", "Sheet no.:"),
]
_ENFASE = {"NOT", "ONLY", "ONE", "READ", "THIS", "NÃO", "SÓ", "APENAS", "LER", "ESTE", "SHELTERED", "ABRIGADA", "MODULES",
           "MÓDULOS", "APPROVE", "APROVAR", "ALL", "TODOS", "TODAS", "ANY", "WITHOUT", "SEM", "MUST", "DEVE"}


# --------------------------------------------------------------------------------------------- 1. retrato da história reportlab
def snapshot(story):
    """História reportlab → lista neutra: ('p', estilo, texto, bullet) | ('t', linhas, larguras_pt) | ('img', arquivo, w_pt, h_pt)
    | ('pb',). Chamado ANTES do doc.build (o build pode partir os flowables)."""
    out = []

    def cel(c):
        if hasattr(c, "text") and hasattr(c, "style"):
            return _limpar(c.text)
        if isinstance(c, (list, tuple)):
            return " ".join(cel(x) for x in c)
        return _limpar(str(c if c is not None else ""))

    def vai(f):
        n = type(f).__name__
        if n == "Paragraph":
            out.append(("p", getattr(f.style, "name", ""), _limpar(f.text), getattr(f, "bulletText", None)))
        elif n in ("Table", "LongTable"):
            out.append(("t", [[cel(c) for c in ln] for ln in f._cellvalues], list(f._colWidths or [])))
        elif n == "Image":
            out.append(("img", getattr(f, "filename", None), float(f.drawWidth), float(f.drawHeight)))
        elif n == "PageBreak":
            out.append(("pb",))
        elif n == "KeepTogether":
            for x in f._content:
                vai(x)
        elif hasattr(f, "_content"):
            for x in f._content:
                vai(x)
    for f in story:
        vai(f)
    return out


def _limpar(t):
    t = str(t or "")
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"</?b>", "**", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    return t.replace("****", "").strip()


def suavizar(t):
    """Tira a ênfase em caixa alta ("NOT", "ONLY", "NÃO"…) – soa impositivo a quem lê de outra cultura (engenheiro, 23/12/2026)."""
    def f(m):
        w = m.group(0)
        return w.lower() if w in _ENFASE else w
    return re.sub(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}\b", f, t)


# --------------------------------------------------------------------------------------------- 2. escrita no modelo
class _Doc:
    def __init__(self, d, lang, neutro):
        self.d, self.lang, self.neutro = d, lang, neutro
        self.body = d.element.body
        self.toc = []                           # (nível, número, título)

    def _txt(self, t):
        t = suavizar(t)
        return self.neutro(t) if self.neutro else t

    def xml(self, frag):
        frag = re.sub(r"^<w:(p|tbl)>", lambda m: f'<w:{m.group(1)} xmlns:w="{W_NS}">', frag, count=1)
        el = parse_xml(frag)
        self.body.sectPr.addprevious(el) if self.body.sectPr is not None else self.body.append(el)

    def titulo(self, nivel, num, texto, quebra=False):
        texto = self._txt(texto)
        self.toc.append((nivel, num, texto))
        st = "Ttulo1" if nivel == 1 else "Ttulo2"
        ind = {1: '<w:ind w:left="-277" w:hanging="432"/>', 2: '<w:ind w:left="-133" w:hanging="576"/>',
               3: '<w:ind w:left="11" w:hanging="720"/>'}[nivel]
        sp = '<w:spacing w:after="240"/>' if nivel == 1 else '<w:spacing w:before="240" w:after="120"/>'
        rpr = '<w:rPr><w:caps w:val="0"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>' if nivel == 3 else ""
        pb = "<w:pageBreakBefore/>" if quebra else ""
        t = f"{num}\t{texto}" if num else texto
        self.xml(f'<w:p><w:pPr><w:pStyle w:val="{st}"/><w:keepNext/>{pb}<w:numPr><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>'
                 f'{sp}{ind}<w:outlineLvl w:val="{nivel - 1}"/></w:pPr><w:r>{rpr}<w:t xml:space="preserve">{DX.escape(t)}</w:t></w:r></w:p>')

    def par(self, t, pequeno=False, negrito=False, recuo=None):
        t = self._txt(t)
        for ln in [x for x in t.split("\n") if x.strip()] or [""]:
            if pequeno:
                self.xml(DX.P(ln, ind='<w:ind w:left="-709" w:right="-142" w:firstLine="0"/>', size=17, color="404040",
                              spacing='<w:spacing w:before="0" w:after="80"/>'))
            elif recuo:
                self.xml(DX.P(ln, ind=f'<w:ind w:left="{recuo}" w:right="-142" w:hanging="284"/>',
                              spacing='<w:spacing w:before="0" w:after="60"/>', bold=negrito))
            else:
                self.xml(DX.P(ln, bold=negrito, keep_next=negrito))

    def item(self, t):
        self.xml(DX.BULLET(self._txt(t)))

    def quadro(self, linhas):
        """Quadro de uma coluna (ex.: temperatura do local) no formato 'constatação-chave' da QEE."""
        ps = []
        for i, ln in enumerate(x for x in linhas if x.strip()):
            r = DX.runs(("**" + self._txt(ln) + "**") if i == 0 else self._txt(ln), size=19)
            ps.append('<w:p><w:pPr><w:pStyle w:val="Texto"/><w:spacing w:before="0" w:after="80" w:line="264" w:lineRule="auto"/>'
                      f'<w:ind w:left="0" w:right="0" w:firstLine="0"/><w:jc w:val="both"/></w:pPr>{r}</w:p>')
        self.xml('<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblInd w:w="-709" w:type="dxa"/>'
                 '<w:tblBorders><w:top w:val="nil"/><w:left w:val="single" w:sz="36" w:space="0" w:color="1F3864"/><w:bottom w:val="nil"/>'
                 '<w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders>'
                 '<w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="140" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/>'
                 '<w:right w:w="140" w:type="dxa"/></w:tblCellMar><w:tblLook w:val="0000"/></w:tblPr><w:tblGrid><w:gridCol w:w="9800"/>'
                 '</w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="5000" w:type="pct"/>'
                 f'<w:shd w:val="clear" w:color="auto" w:fill="EAF0F7"/></w:tcPr>{"".join(ps)}</w:tc></w:tr></w:tbl>')
        self.xml(DX.EMPTY())

    def tabela(self, linhas, larg_pt):
        if not linhas:
            return
        nc = max(len(r) for r in linhas)
        larg = [float(w) if w else 0 for w in (larg_pt or [])][:nc]
        if len(larg) < nc or not all(larg):
            larg = [1.0] * nc
        tw = [max(400, int(w * 20)) for w in larg]                 # pt → twips
        tam = 16 if nc <= 4 else (15 if nc <= 6 else 14)
        rows = []
        for i, ln in enumerate(linhas):
            r = []
            for j in range(nc):
                t = self._txt(ln[j]) if j < len(ln) else ""
                c = DX.cell(t, size=tam, align="left" if (j == 0 or len(t) > 18) else "center", valign="top" if len(t) > 60 else "center")
                if i == 0:
                    c["fill"] = "F2F2F2"
                else:
                    c["fill"] = _cor_situacao(t)
                r.append(c)
            rows.append(r)
        self.xml(DX.table(rows, tw, header_rows=1, font_size=tam))
        self.xml(DX.EMPTY())

    def figura(self, arq, w_pt):
        if not arq or not os.path.exists(arq):
            return
        p = self.d.add_paragraph()
        p.alignment = 1
        p.add_run().add_picture(arq, width=Cm(min(16.5, w_pt / 72 * 2.54)))

    def quebra(self):
        self.xml('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')


def _cor_situacao(t):
    s = t.strip().upper()
    if not s or len(s) > 28:
        return None
    if re.match(r"^(OK|APROVADO|APPROVED|ADEQUADO|ADEQUATE|ATENDE|MEETS|CONFORME|COMPLIANT)\b", s):
        return "E2EFDA"
    if re.match(r"^(ATENÇÃO|ATTENTION|CHECK|VERIFICAR|PONTO DE ATENÇÃO|PREMISSA|ASSUMPTION|PENDENTE|OPEN|ABERTO)\b", s):
        return "FFF2CC"
    if re.match(r"^(REPROVADO|REJECTED|NOK|NÃO ATENDE|NÃO CONFORME|NOT MET|NON-COMPLIANT)\b", s):
        return "F8CBAD"
    return None


# --------------------------------------------------------------------------------------------- 3. montagem
def _parte(D, itens, origem, lang):
    """Escreve uma parte (história retratada). origem 'A' (pedido) ou 'B' (mestre)."""
    T = (lambda p_, e_: e_) if lang == "en" else (lambda p_, e_: p_)  # noqa: E731
    pular = False
    n_a = 0
    capa = origem == "B"                                        # o mestre começa pela capa dele: só o essencial fica
    capa_a = origem == "A"                                      # parte A: capa própria (título, tabela De/Para) – a capa RTM substitui
    for it in itens:
        k = it[0]
        if k == "pb":
            capa = False if origem == "B" and capa else capa
            capa_a = False
            continue
        if capa_a:
            continue
        if k == "p":
            _, st, tx, bul = it
            if not tx:
                continue
            if origem == "A":                                    # parte A renumerada (A.1 pedido, A.2 resumo, A.3 perguntas)
                tx = re.sub(r"\b(section|seção) 4\b", r"\1 A.3", tx)
            if origem == "B" and capa and st in ("c", "c2"):
                continue
            m = re.match(r"^(\d+(?:\.\d+)*)\.?\s+(.+)$", tx, flags=re.S)
            if st == "h1":
                if origem == "A":
                    if m and m.group(1) == "2":                  # 'Conteúdo': o sumário do modelo substitui
                        pular = True
                        continue
                    pular = False
                    n_a += 1
                    D.titulo(2, f"A.{n_a}", m.group(2) if m else tx, quebra=n_a > 1)
                else:
                    capa = False
                    D.titulo(2, m.group(1) if m else "", m.group(2) if m else tx, quebra=True)
                continue
            if pular:
                continue
            if st == "h2":
                if origem == "B" and m and "." in m.group(1):
                    D.titulo(3, m.group(1), m.group(2))
                else:
                    D.par(tx, negrito=True)
                continue
            if bul:
                D.item(tx)
            elif st in ("s", "p", "peq"):
                D.par(tx, pequeno=True)
            elif st == "q":
                D.par(tx, recuo=-142)
            else:
                D.par(tx)
        elif pular:
            continue
        elif k == "t":
            _, linhas, larg = it
            if origem == "B" and capa and linhas and linhas[0] and linhas[0][0] in ("Rev.",):
                continue                                         # revisões: o índice do modelo RTM substitui
            if len(larg) == 1 or (linhas and max(len(r) for r in linhas) == 1):
                D.quadro([r[0] for r in linhas if r])
            else:
                D.tabela(linhas, larg)
        elif k == "img":
            _, arq, w, h = it
            if origem == "B" and capa and arq and "logo" in os.path.basename(str(arq)).lower():
                continue
            D.figura(arq, w)


def ajustar_capa(d, fab, lang="pt", hoje=None):
    """Capa RTM de RFQ: destinatário em "Preparado para", índice de revisões em folha própria, SIMULAÇÃO → ESTUDO."""
    hoje = hoje or _dt.date.today()
    from docx.oxml.ns import qn
    # "Preparado para": o fabricante (destinatário); o cliente final está no título
    paras = d.paragraphs
    for i, p in enumerate(paras[:40]):
        if p.text.strip() == "Preparado para:":
            alvo = paras[i + 1]
            for r in alvo.runs:
                r.text = ""
            alvo.runs[0].text = fab if alvo.runs else fab
            break
    for i, p in enumerate(paras[:40]):                           # v1.53.1 (auditoria RFQ, achado 19): "Preparado por" preenchido
        if p.text.strip() in ("Preparado por:", "Prepared by:") and i + 1 < len(paras):
            alvo = paras[i + 1]
            if alvo.text.strip():
                break
            txt = "Electric Service – Engenharia" if lang == "pt" else "Electric Service – Engineering"
            if alvo.runs:
                alvo.runs[0].text = txt
            else:
                alvo.add_run(txt)
            break
    import copy as _cp
    from docx.shared import Pt as _Pt
    for p in d.paragraphs[:40]:                                  # nome do fabricante na fonte do modelo
        if p.text.strip() == fab:
            for r in p.runs:
                r.font.name = "Roboto"
                r.font.size = _Pt(16)
                r.bold = True
    tr = d.tables[1]                                             # índice de revisões: folha própria, como nos relatórios QEE
    tr._tbl.addprevious(parse_xml(f'<w:p xmlns:w="{W_NS}"><w:r><w:br w:type="page"/></w:r></w:p>'))
    ref = None
    for row in tr.rows:
        c0 = row.cells[0]
        if c0.text.strip() == "RELATÓRIO":
            ref = c0.paragraphs[0]._p.pPr
    for row in tr.rows:
        c0 = row.cells[0]
        if c0.text.strip() == "SIMULAÇÃO":
            for t_ in c0._tc.iter(qn("w:t")):
                if t_.text == "SIMULAÇÃO":
                    t_.text = "ESTUDO"
            if ref is not None:
                pp = c0.paragraphs[0]._p
                if pp.pPr is not None:
                    pp.remove(pp.pPr)
                pp.insert(0, _cp.deepcopy(ref))
    if lang == "en":
        _traduzir_modelo(d, hoje)
    try:                                                         # v1.53.1 (auditoria RFQ, M12): metadados do .docx sem os do modelo
        cp = d.core_properties
        tit = next((p.text.strip() for p in d.paragraphs[:40]
                    if re.match(r"^(PEDIDO|REQUEST|RFQ|ESPECIFICA)", p.text.strip().upper())), "")
        cp.title = tit or ("Pedido de cotação" if lang == "pt" else "Request for quotation")
        cp.author = cp.last_modified_by = "Electric Service – Engenharia" if lang == "pt" else "Electric Service – Engineering"
        cp.subject = fab or ""
        cp.keywords = ""
        cp.category = ""
    except Exception:
        pass
    limpar_metadados(d)


def limpar_metadados(d, titulo=None, lang="pt"):
    """v1.53.1 (auditoria RFQ 4, achado 17): o modelo .dotx traz em docProps/app.xml a empresa de terceiros (Company) e o
    python-docx grava 'generated by python-docx' na descrição – os documentos saem com a Electric Service."""
    try:
        cp = d.core_properties
        if titulo:
            cp.title = titulo
            cp.author = cp.last_modified_by = "Electric Service – Engenharia" if lang == "pt" else "Electric Service – Engineering"
        if "python-docx" in (cp.comments or "") or titulo:
            cp.comments = ""
    except Exception:                                            # noqa: BLE001
        pass
    try:
        for rel in d.part.package.rels.values():
            if str(rel.reltype).endswith("/extended-properties"):
                pt = rel.target_part
                b = pt.blob.decode("utf-8")
                b2 = re.sub(r"<Company>.*?</Company>", "<Company>Electric Service</Company>", b, flags=re.S)
                b2 = re.sub(r"<Manager>.*?</Manager>", "<Manager></Manager>", b2, flags=re.S)
                if b2 != b:
                    pt._blob = b2.encode("utf-8")
    except Exception:                                            # noqa: BLE001
        pass


def gerar_docx(saida, lang, ped, cod, fab, parte_a, parte_b, anexos_tit, versao="", log=print):
    """Monta o .docx RTM (capa, índice de revisões, sumário, parte A, parte B, lista de anexos). Devolve (arquivo, toc)."""
    from . import relatorio_final as RF
    from . import doc_mestre as DM
    T = (lambda p_, e_: e_) if lang == "en" else (lambda p_, e_: p_)  # noqa: E731
    RF_mod = RF.MODELO
    RF.MODELO = MODELO
    try:
        hoje = _dt.date.today()
        cli = (getattr(ped, "cliente", "") or "").upper()
        local = (getattr(ped, "local", "") or getattr(ped, "cidade", "") or "PORTO ALEGRE - RS").upper()
        tipo = "SVG" if getattr(ped, "tipo", "") == "svg" else "AHF"
        sub = (f"{T('COMPENSADOR ESTÁTICO', 'STATIC VAR GENERATOR') if tipo == 'SVG' else T('FILTRO ATIVO', 'ACTIVE FILTER')} {tipo} – {getattr(ped, 'tensao_v', 0):g} V {getattr(ped, 'freq_hz', 0):g} Hz – "
               + T("COTAÇÃO DOS MÓDULOS E DA IHM", "QUOTATION OF THE MODULES AND HMI"))
        _I = int(round(float(getattr(ped, "corrente_a", 0) or 0) or 0)) or re.sub(r"\D", "", cod.split("-")[1] if "-" in cod else cod)
        d = RF._preparar_modelo(f"RFQ-{tipo}-{_I}-{getattr(ped, 'tensao_v', 0):g}", T("REVISÃO E ORÇAMENTO", "REVIEW AND RFQ"), f"{cli}", local, hoje,
                                [T("PEDIDO DE REVISÃO DO PROJETO E ORÇAMENTO", "REQUEST FOR DESIGN REVIEW AND QUOTATION"),
                                 f"{cli} – {local.replace(' - ', '/')}", sub])
    finally:
        RF.MODELO = RF_mod
    ajustar_capa(d, fab, lang, hoje)
    neutro = (lambda s: DM.neutro(s, lang)) if DM.FAB_ALVO else None
    D = _Doc(d, lang, neutro)
    D.titulo(1, "A", T("Pedido de revisão e perguntas", "Review request and questions"))
    _parte(D, parte_a, "A", lang)
    D.titulo(1, "B", T("Documento mestre do projeto", "Master design document"), quebra=True)
    _parte(D, parte_b, "B", lang)
    if anexos_tit:
        D.titulo(1, "C", T("Anexos", "Annexes"), quebra=True)
        D.par(T("Os anexos a seguir são os desenhos e o estudo ATP em PDF, na ordem abaixo; os marcadores do PDF abrem cada um.",
                "The following annexes are the drawings and the ATP study in PDF, in the order below; the PDF bookmarks open each one."))
        for i, t in enumerate(anexos_tit, 1):
            D.item(f"C.{i} – {t}")
    d.save(saida)
    return saida, D.toc


def _traduzir_modelo(d, hoje):
    from docx.oxml.ns import qn
    partes = [d.element.body]
    for s in d.sections:
        for hf in (s.header, s.footer, s.first_page_header, s.first_page_footer, s.even_page_header, s.even_page_footer):
            try:
                partes.append(hf._element)
            except Exception:                                   # noqa: BLE001
                pass
    mes_pt = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro",
              "Dezembro"][hoje.month - 1] + f" de {hoje.year}"
    regras = dict(ROTULOS_EN)
    regras[mes_pt] = f"{MESES_EN[hoje.month - 1]} {hoje.year}"
    for el in partes:
        for p in el.iter(qn("w:p")):
            ts = list(p.iter(qn("w:t")))
            tx = "".join(t.text or "" for t in ts)
            st = tx.strip()
            novo = regras.get(st)
            if novo is None:
                for a, b in ROTULOS_EN:                          # rótulo no começo (ex.: "Folha nº: 2/23" tem campo depois)
                    if st.startswith(a) and a.endswith(":"):
                        for t in ts:
                            if t.text and a in t.text:
                                t.text = t.text.replace(a, b)
                        break
                continue
            if ts:
                ts[0].text = tx.replace(st, novo)
                for t in ts[1:]:
                    t.text = ""


def _paginas(pdf, toc):
    import pymupdf
    doc = pymupdf.open(pdf)
    linhas = []
    for pg in doc:
        ls = []
        for b in pg.get_text("dict")["blocks"]:
            for l_ in b.get("lines", []):
                t = re.sub(r"\s+", " ", "".join(sp["text"] for sp in l_["spans"])).strip().upper()
                if t and ".." not in t and "…" not in t:
                    ls.append(t)
        linhas.append(ls + [a + " " + b for a, b in zip(ls, ls[1:])])     # número e título em linhas separadas (tabulação)
    res = {}
    ini = 2
    for nv, num, tit in toc:
        chave = re.sub(r"\s+", " ", f"{num} {tit}" if num else tit).upper()[:38].strip()
        for i in range(ini, len(linhas)):
            if any(l_.startswith(chave) or (num and l_ == num.upper() and False) for l_ in linhas[i]):
                res[(nv, num, tit)] = i + 1
                ini = i
                break
    return res, doc.page_count


def _pdf_word(docx_, pdf):
    import win32com.client                                      # pywin32
    w = win32com.client.DispatchEx("Word.Application")
    w.Visible = False
    try:
        doc = w.Documents.Open(os.path.abspath(docx_))
        doc.Fields.Update()
        doc.ExportAsFixedFormat(os.path.abspath(pdf), 17, CreateBookmarks=1)
        doc.Close(False)
    finally:
        w.Quit()
    return pdf


def gerar_pdf(saida_pdf, lang, ped, cod, fab, parte_a, parte_b, anexos, versao="", log=print):
    """anexos: [(título, pymupdf.Document fonte, pág. inicial, pág. final)] – páginas já prontas (desenhos, estudo ATP).
    Devolve o caminho do PDF (sem os anexos tarjados – a trava de neutralidade roda depois, no pacote_fabricante)."""
    import pymupdf
    from . import relatorio_final as RF
    base = os.path.splitext(saida_pdf)[0]
    arq = base + ".docx"
    tit_an = [t for t, *_ in anexos]
    _, toc = gerar_docx(arq, lang, ped, cod, fab, parte_a, parte_b, tit_an, versao, log)
    tmp = base + "._corpo.pdf"
    _pdf_word(arq, tmp)
    pags, _ = _paginas(tmp, toc)
    # sumário com páginas (2ª passada: o sumário ocupa ~1 folha a mais)
    import docx
    d = docx.Document(arq)
    ent = [(1 if nv == 1 else 2, (f"{num}  {tit}" if num else tit).upper(), pags.get((nv, num, tit), "")) for nv, num, tit in toc
           if nv <= 2]
    RF._sumario_estatico(d, ent)
    _refazer_sumario(d, ent)
    d.save(arq)
    _pdf_word(arq, tmp)
    pags, n_corpo = _paginas(tmp, toc)
    d = docx.Document(arq)                                       # números finais
    ent = [(1 if nv == 1 else 2, (f"{num}  {tit}" if num else tit).upper(), pags.get((nv, num, tit), "")) for nv, num, tit in toc
           if nv <= 2]
    _refazer_sumario(d, ent)
    if lang == "en":
        from docx.oxml.ns import qn as _qn
        for p_ in d.paragraphs[:80]:
            if p_.text.replace(" ", "").upper() == "SUMÁRIO" and p_.runs:
                p_.runs[0].text = "CONTENTS"
                for r_ in p_.runs[1:]:
                    r_.text = ""
    d.save(arq)
    _pdf_word(arq, tmp)
    pags, n_corpo = _paginas(tmp, toc)
    out = pymupdf.open(tmp)
    marc = [[min(nv, 3), (f"{num} {tit}" if num else tit)[:90], p] for (nv, num, tit), p in
            sorted(pags.items(), key=lambda x: x[1])]
    for t, src, p0, p1 in anexos:
        ini = out.page_count + 1
        out.insert_pdf(src, from_page=p0, to_page=p1)
        marc.append([2, t[:90], ini])
    out.set_toc(marc)
    try:
        out.rewrite_images(dpi_threshold=160, dpi_target=150, quality=80)
    except Exception:                                           # noqa: BLE001
        pass
    out.set_metadata({"title": f"RFQ-{cod}", "author": "Electric Service", "subject": "Design review and RFQ" if lang == "en"
                      else "Revisão do projeto e orçamento"})
    out.save(saida_pdf, garbage=4, deflate=True)
    out.close()
    os.remove(tmp)
    log(f"   RFQ no padrão RTM-QEE ({lang.upper()}): {os.path.basename(saida_pdf)} – corpo {n_corpo} folhas + {len(anexos)} anexos; "
        f"Word editável: {os.path.basename(arq)}")
    return saida_pdf


def _refazer_sumario(d, ent):
    """Reescreve o sumário estático já inserido (mesma ordem de entradas): texto, tabulação com pontilhado e página."""
    from docx.shared import Pt
    ps = [p for p in d.paragraphs if p.style is not None and p.style.name in ("toc 1", "toc 2")]
    for p, (nv, texto, pag) in zip(ps, ent):
        for r in list(p.runs):
            r._r.getparent().remove(r._r)
        r = p.add_run(f"{texto}\t{pag}")
        r.font.name = "Roboto Light" if nv == 1 else "Roboto"
        r.font.size = Pt(11 if nv == 1 else 9.5)
