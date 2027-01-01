"""Cópia (v1.50.0) de PlataformaQEE/qee/docxlib.py 3.11.0a70 – helpers WordprocessingML do padrão RTM-QEE. NÃO editar a QEE; atualizar copiando."""
"""Helpers para gerar WordprocessingML no padrao do template RTM-QEE."""
from xml.sax.saxutils import escape as _esc_xml
import re as _re_xml
_CTRL = _re_xml.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]')


_MENOS = _re_xml.compile(r'(?<![\w/.,:])-(?=\d)')
_NBSP_UN = _re_xml.compile(r'(?<=\d) (?=(?:V|A|W|VA|var|Wh|VAh|varh|Hz|kHz|MHz|s|ms|µs|min|h|pu|kV|kA|kW|kVA|kvar|kWh|kvarh|MW|MWh|MVA|GWh|rpm|kg|m|mm|cm|km|°C|%|pp|dias?|horas?|ciclos?|amostras?|registros?|intervalos?)\b)')


def escape(t):
    """3.10.65: escape XML sem caracteres de controle (nome de medicao lido do .emb com \x01 corrompia o document.xml).
    3.11a24: hifen antes de numero (sinal) vira sinal de menos (U+2212); espaco entre numero e unidade vira inseparavel (U+00A0),
    para a unidade nao cair sozinha na linha seguinte ("10↵min", "920↵A")."""
    t = _CTRL.sub('', str(t))
    t = _MENOS.sub('\u2212', t)
    t = _NBSP_UN.sub('\u00a0', t)
    return _esc_xml(t)
import re

def br(x, d=2):
    try:
        if round(float(x), d) == 0:
            x = 0.0
    except (TypeError, ValueError):
        pass
    s = f'{x:,.{d}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')

def iv_ext(v_min, curto=False):
    """3.7.9: intervalo por extenso a partir de minutos (0,5 -> '30 segundos'; 10 -> '10 minutos'; 1 -> '1 minuto').
    curto=True: '30 s', '10 min'."""
    try:
        v = float(v_min)
    except (TypeError, ValueError):
        v = 10.0
    if v < 1 - 1e-6:
        s = round(v * 60, 1)
        return f'{s:g} s' if curto else (f'{s:g} segundo' + ('' if abs(s - 1) < 1e-6 else 's'))
    m = round(v, 1)
    return f'{m:g} min' if curto else (f'{m:g} minuto' + ('' if abs(m - 1) < 1e-6 else 's'))

def _rpr(bold=False, italic=False, size=None, color=None, font=None, extra=''):
    s = ''
    if font:
        s += f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
    if bold:
        s += '<w:b/><w:bCs/>'
    if italic:
        s += '<w:i/><w:iCs/>'
    if color:
        s += f'<w:color w:val="{color}"/>'
    if size:
        s += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    s += extra
    return f'<w:rPr>{s}</w:rPr>' if s else ''

def runs(text, bold=False, size=None, color=None, font=None, italic=False):
    """Converte texto com marcacao **negrito**, ^sobrescrito^ e _{subscrito} em runs. 3.11a24: subscrito/sobrescrito tambem
    dentro do negrito e do texto colorido (antes '**P_{h}**' saia literal)."""
    out = []
    for part in re.split(r'(\{\{M:[A-Za-z0-9_]+:[abe]\}\}|\{\{C:[0-9A-Fa-f]{6}\|.+?\}\}|\*\*.+?\*\*|\^.+?\^|_\{.+?\})', text):
        if not part:
            continue
        if part.startswith('{{M:') and part.endswith('}}'):      # a66 (ADR 0300): marcador invisível da prévia – onde entra o texto do campo
            k_, t_ = part[4:-2].rsplit(':', 1)
            out.append(f'<w:r><w:rPr><w:color w:val="FFFFFF"/><w:sz w:val="2"/><w:szCs w:val="2"/></w:rPr><w:t xml:space="preserve">ZQX{k_}_{t_}XQZ</w:t></w:r>')
            continue
        b, extra, t = bold, '', part
        cor_ = color
        if part.startswith('{{C:') and part.endswith('}}'):        # 3.10.23: {{C:RRGGBB|texto}} = negrito colorido
            b, cor_, t = True, part[4:10], part[11:-2]
            out.append(_runs_sub(t, b, size, cor_, font, italic))
            continue
        if part.startswith('**') and part.endswith('**'):
            out.append(_runs_sub(part[2:-2], True, size, color, font, italic))
            continue
        elif part.startswith('^') and part.endswith('^') and len(part) > 2:
            extra, t = '<w:vertAlign w:val="superscript"/>', part[1:-1]
        elif part.startswith('_{') and part.endswith('}'):
            extra, t = '<w:vertAlign w:val="subscript"/>', part[2:-1]
        out.append(f'<w:r>{_rpr(b, italic, size, color, font, extra)}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return ''.join(out)


def _runs_estilo(text, rstyle, size):
    """3.11a24: legenda de figura com a marcacao de subscrito/sobrescrito resolvida (antes saia 'P_{h}' literal), no estilo de caractere dado."""
    out = []
    for part in re.split(r'(\^.+?\^|_\{.+?\})', str(text)):
        if not part:
            continue
        extra, t = '', part
        if part.startswith('^') and part.endswith('^') and len(part) > 2:
            extra, t = '<w:vertAlign w:val="superscript"/>', part[1:-1]
        elif part.startswith('_{') and part.endswith('}'):
            extra, t = '<w:vertAlign w:val="subscript"/>', part[2:-1]
        out.append(f'<w:r><w:rPr>{rstyle}<w:sz w:val="{size}"/>{extra}</w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return ''.join(out)


def _runs_sub(text, bold, size, color, font, italic):
    """Runs de um trecho ja em negrito/cor: so resolve ^sobrescrito^ e _{subscrito}."""
    out = []
    for part in re.split(r'(\^.+?\^|_\{.+?\})', text):
        if not part:
            continue
        extra, t = '', part
        if part.startswith('^') and part.endswith('^') and len(part) > 2:
            extra, t = '<w:vertAlign w:val="superscript"/>', part[1:-1]
        elif part.startswith('_{') and part.endswith('}'):
            extra, t = '<w:vertAlign w:val="subscript"/>', part[2:-1]
        out.append(f'<w:r>{_rpr(bold, italic, size, color, font, extra)}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return ''.join(out)

IND_TXT = '<w:ind w:left="-709" w:right="-142" w:firstLine="425"/>'


def com_keeplines(xml):
    """3.11a28: <w:keepLines/> no primeiro <w:pPr> do parágrafo, na posição do esquema (depois de w:pStyle e w:keepNext) – no início
    do pPr o XML fica fora da ordem do esquema (o Word aceita, mas um leitor estrito pode recusar ou perder propriedades)."""
    if '<w:keepLines/>' in xml:
        return xml
    return re.sub(r'(<w:pPr>(?:<w:pStyle [^>]*/>)?(?:<w:keepNext/>)?)', r'\1<w:keepLines/>', xml, count=1)

def P(text, style='Texto', jc='both', ind=IND_TXT, bold=False, size=None, color=None, spacing=None, keep_next=False, italic=False, keep_lines=False):
    ppr = f'<w:pStyle w:val="{style}"/>' if style else ''
    if keep_next:
        ppr += '<w:keepNext/>'
    if keep_lines:
        ppr += '<w:keepLines/>'      # 3.11a26: paragrafo curto que nao se parte entre folhas (2 linhas sozinhas na folha seguinte)
    if spacing:
        ppr += spacing
    ppr += ind or ''
    if jc:
        ppr += f'<w:jc w:val="{jc}"/>'
    return f'<w:p><w:pPr>{ppr}</w:pPr>{runs(text, bold, size, color, italic=italic)}</w:p>'

def MARCA(cfg, k, t):
    """a66: marcador da prévia ao vivo ('a' início, 'b' fim do texto do campo, 'e' lugar do campo vazio); fora da prévia = ''."""
    return '{{M:%s:%s}}' % (k, t) if (cfg or {}).get('_previa') else ''


def P_MARCA(cfg, k):
    """a66: parágrafo de ~1 pt só com o marcador 'e' (campo vazio) – só na prévia."""
    if not (cfg or {}).get('_previa'):
        return ''
    return P(MARCA(cfg, k, 'e'), ind='', jc=None, spacing='<w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>')


def EMPTY(size=None):
    sz = f'<w:rPr><w:sz w:val="{size}"/></w:rPr>' if size else ''
    return f'<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/>{sz}</w:pPr></w:p>'

def BULLET(text, numId=11, style='Texto'):
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{numId}"/></w:numPr>'
            f'<w:spacing w:after="60"/><w:ind w:left="-142" w:right="-142" w:hanging="284"/><w:jc w:val="both"/></w:pPr>{runs(text)}</w:p>')

def LISTITEM(text, numId=37):
    """Item no estilo PargrafodaLista do template (usado nas conclusoes)."""
    f = 'Roboto Light'
    return (f'<w:p><w:pPr><w:pStyle w:val="PargrafodaLista"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{numId}"/></w:numPr>'
            f'<w:spacing w:after="120" w:line="300" w:lineRule="auto"/><w:ind w:left="0" w:right="-142" w:hanging="284"/>'
            f'<w:contextualSpacing w:val="0"/><w:jc w:val="both"/>'
            f'<w:rPr><w:rFonts w:ascii="{f}" w:hAnsi="{f}"/></w:rPr></w:pPr>{runs(text, font=f)}</w:p>')

class Doc:
    """Corpo do relatorio. Partes podem ser adiadas para os anexos (defer); a numeracao de itens do sumario,
    tabelas e figuras e calculada no fim, pela ordem final do documento."""
    def __init__(self):
        self.parts = []
        self.toc = []        # (level, number, text, bookmark)
        self.annex_parts = []; self.annex_toc = []
        self._defer = False
        self.cnt = [0, 0, 0]
        self.bm = 9000
        self.tab = 0; self.fig = 0
        self.labels = {}
        self.hbm = {}
        self.img_id = 5000
        self._last = None
        self._mudo = False        # capitulo fora do perfil do relatorio: calculado, mas nao escrito
        self.fluxo_continuo = False   # 3.11a26: relatorio curto (estudo de FP pela memoria de massa) – capitulos seguem o texto
        self.omitidos = set()     # chaves [[H:]] de titulos omitidos
        self.hmeta = []           # metadados de cada titulo (para reorganizar o documento por blocos no fim)

    def calar(self, on=True):
        self._mudo = bool(on)

    def active(self):
        return self.annex_parts if self._defer else self.parts

    def add(self, x):
        if self._mudo:
            return
        L = self.active()
        # 3.11a24: paragrafo de texto (nota ou comentario) logo depois de uma tabela: a ultima linha da tabela segue com ele (keepNext),
        # para o paragrafo nao ficar sozinho na folha seguinte (Tab. 53 em Bree: 2 linhas orfas numa folha quase vazia). Nao vale para
        # titulos, legendas e paragrafos com figura (uma figura grande arrastaria a tabela inteira para a folha seguinte)
        if (L and isinstance(x, str) and x.startswith('<w:p>') and '<w:t' in x and '<w:drawing' not in x and L[-1].startswith('<w:tbl>')
                and not re.search(r'<w:pStyle w:val="(?:Ttulo|Legenda|Ttulo\d)', x)):
            i_ = L[-1].rfind('<w:tr>')
            if i_ > 0:
                ult = L[-1][i_:]
                if '<w:keepNext/>' not in ult:
                    L[-1] = L[-1][:i_] + ult.replace('<w:p><w:pPr>', '<w:p><w:pPr><w:keepNext/>')
            # 3.11a26: a nota curta (ate ~600 caracteres) nao se parte entre folhas – a nota da Tab. 25 da Lamiecco deixava 2 linhas
            # sozinhas na folha seguinte (Word); notas longas continuam podendo partir
            if '<w:keepLines/>' not in x and len(re.sub(r'<[^>]+>', '', x)) <= 600:
                x = com_keeplines(x)
        L.append(x)

    def defer(self, on=True):
        self._defer = bool(on)

    def flush_annex(self):
        self.parts.extend(self.annex_parts); self.toc.extend(self.annex_toc)
        self.annex_parts = []; self.annex_toc = []; self._defer = False

    def mark(self, key):
        """Associa a chave [[H:key]] ao ultimo titulo criado."""
        if self._mudo:
            self.omitidos.add(key); self.hbm.pop(key, None)
            return
        self.hbm[key] = self._last

    def numerar(self):
        c = [0, 0, 0]; out = []
        for (lv, _, tx, nm) in self.toc:
            if lv == 1:
                c = [c[0] + 1, 0, 0]; n = f'{c[0]}'
            elif lv == 2:
                c[1] += 1; c[2] = 0; n = f'{c[0]}.{c[1]}'
            else:
                c[2] += 1; n = f'{c[0]}.{c[1]}.{c[2]}'
            out.append((lv, n, tx, nm))
        self.toc = out
        return {nm: n for (_, n, _, nm) in out}

    def heading(self, text, level=1, page_break=None):
        if self._mudo:
            self._last = None
            return None
        if level == 1:
            self.cnt = [self.cnt[0] + 1, 0, 0]; num = f'{self.cnt[0]}'
        elif level == 2:
            self.cnt[1] += 1; self.cnt[2] = 0; num = f'{self.cnt[0]}.{self.cnt[1]}'
        else:
            self.cnt[2] += 1; num = f'{self.cnt[0]}.{self.cnt[1]}.{self.cnt[2]}'
        # 3.11a24: só os capítulos (1º nível, e as seções de anexo que eram capítulos) começam em folha nova; títulos de 2º/3º nível
        # seguem o texto, com "manter com o próximo" (a revisão da alfa 23 contou ≈ 20 folhas meio vazias por quebras forçadas).
        # page_break='forcar' mantém a quebra quando ela é necessária.
        if page_break == 'forcar':
            page_break = True
        elif level >= 2 and page_break:
            page_break = False
        elif self.fluxo_continuo and level == 1 and page_break is not False:
            # 3.11a26: estudo de FP pela memoria de massa (≈ 20 folhas): os capitulos 4 a 7 em folha nova deixavam 3 a 4 folhas
            # com 1 paragrafo ou meia figura (revisao gs15/pana5); os capitulos 1 a 3 ja seguiam o texto
            page_break = False
        pb0 = page_break if page_break is not None else (level == 1)
        nivel_orig = level
        if self._defer:
            # anexos: um capitulo ANEXOS e as secoes adiadas um nivel abaixo
            if not getattr(self, '_anexos_aberto', False):
                self._anexos_aberto = True
                self.bm += 1; nm0 = f'_TocRTM{self.bm}'
                self.annex_toc.append((1, '', 'ANEXOS', nm0))
                self.hmeta.append({'lst': 'annex', 'idx': len(self.annex_parts), 'level': 1, 'text': 'ANEXOS', 'name': nm0, 'pb': True, 'bm': self.bm, 'toc_i': len(self.annex_toc) - 1})
                _pbA = '' if self.fluxo_continuo else '<w:pageBreakBefore/>'     # 3.11a26: estudo de FP – ANEXOS segue o texto
                self.annex_parts.append(f'<w:p><w:pPr><w:pStyle w:val="Ttulo1"/>{_pbA}<w:spacing w:after="240"/><w:ind w:left="-277" w:hanging="432"/></w:pPr><w:bookmarkStart w:id="{self.bm}" w:name="{nm0}"/>'
                                        f'<w:r><w:t>ANEXOS</w:t></w:r><w:bookmarkEnd w:id="{self.bm}"/></w:p>')
                pb0 = False if level == 1 else pb0
            level = min(level + 1, 3)
            page_break = pb0
        self.bm += 1
        name = f'_TocRTM{self.bm}'
        self._last = name
        (self.annex_toc if self._defer else self.toc).append((level, num, text, name))
        pb = page_break if page_break is not None else (level == 1)
        self.hmeta.append({'lst': 'annex' if self._defer else 'body', 'idx': len(self.active()), 'level': level, 'text': text, 'name': name, 'pb': bool(pb),
                           'bm': self.bm, 'toc_i': len(self.annex_toc if self._defer else self.toc) - 1, 'nivel_orig': nivel_orig})
        self.add(self._hxml(text, level, pb, self.bm, name))
        return name

    @staticmethod
    def _hxml(text, level, pb, bm, name):
        ppr = {1: '<w:pStyle w:val="Ttulo1"/>', 2: '<w:pStyle w:val="Ttulo2"/>',
               3: '<w:pStyle w:val="Ttulo2"/><w:numPr><w:ilvl w:val="2"/><w:numId w:val="22"/></w:numPr><w:outlineLvl w:val="2"/>'}[level]
        if pb:
            ppr = ppr.replace('<w:pStyle w:val="Ttulo2"/>', '<w:pStyle w:val="Ttulo2"/><w:pageBreakBefore/>') if level == 3 else ppr + '<w:pageBreakBefore/>'
        _sp = '<w:spacing w:before="240" w:after="120"/>' if level > 1 else '<w:spacing w:after="240"/>'
        # 3.11a39: o numero do titulo comeca onde comeca o texto (Texto/Legenda com recuo -709); a numeracao do modelo o punha 1,25 cm a direita
        _sp += {1: '<w:ind w:left="-277" w:hanging="432"/>', 2: '<w:ind w:left="-133" w:hanging="576"/>', 3: '<w:ind w:left="11" w:hanging="720"/>'}[level]
        ppr = ppr.replace('<w:outlineLvl', _sp + '<w:outlineLvl') if level == 3 else ppr + _sp
        rpr = '<w:rPr><w:caps w:val="0"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>' if level == 3 else ''
        return (f'<w:p><w:pPr>{ppr}</w:pPr><w:bookmarkStart w:id="{bm}" w:name="{name}"/>'
                f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r><w:bookmarkEnd w:id="{bm}"/></w:p>')

    def novo_titulo(self, text, level=1, pb=True):
        """Titulo sintetico (sem conteudo proprio) para a reorganizacao por blocos: (meta, xml)."""
        self.bm += 1
        name = f'_TocRTM{self.bm}'
        return {'lst': 'body', 'idx': None, 'level': level, 'text': text, 'name': name, 'pb': pb, 'bm': self.bm}, self._hxml(text, level, pb, self.bm, name)

    def _seq(self, kind, num, rsty, size=20):
        r = f'<w:rPr>{rsty}<w:b/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>'
        return (f'<w:r>{r}<w:t xml:space="preserve">{kind} </w:t></w:r>'
                f'<w:r>{r}<w:fldChar w:fldCharType="begin"/></w:r>'
                f'<w:r>{r}<w:instrText xml:space="preserve"> SEQ {kind} \\* ARABIC </w:instrText></w:r>'
                f'<w:r>{r}<w:fldChar w:fldCharType="separate"/></w:r>'
                f'<w:r>{r}<w:t>{num}</w:t></w:r>'
                f'<w:r>{r}<w:fldChar w:fldCharType="end"/></w:r>'
                f'<w:r>{r}<w:t xml:space="preserve"> –</w:t></w:r>')      # 3.11a24: travessão (NBR 10719), antes hífen

    def table_caption(self, label, text):
        if self._mudo:
            return
        self.tab += 1; self.labels['T:' + label] = self.tab
        self.add(f'<w:p><w:pPr><w:pStyle w:val="Legenda"/><w:keepNext/><w:spacing w:before="200" w:after="60"/><w:ind w:left="-709" w:right="-142"/>'
                 f'<w:rPr><w:b w:val="0"/><w:sz w:val="20"/></w:rPr></w:pPr>{self._seq("Tabela", f"§TAB{self.tab}§", "")}'
                 f'{runs(" " + text, size=20)}</w:p>')

    def fig_caption(self, label, text):
        if self._mudo:
            return
        self.fig += 1; self.labels['F:' + label] = self.fig
        rs = '<w:rStyle w:val="RefernciaSutil"/>'
        self.add(f'<w:p><w:pPr><w:pStyle w:val="Texto"/><w:spacing w:before="60" w:after="200"/><w:ind w:left="-709" w:right="-142"/><w:jc w:val="center"/></w:pPr>'
                 f'{self._seq("Figura", f"§FIG{self.fig}§", rs)}' + _runs_estilo(' ' + text, rs, 20) + '</w:p>')

    def reuse_fig(self, label):
        if self._mudo:
            return
        self.fig += 1; self.labels['F:' + label] = self.fig

    def reuse_tab(self, label):
        if self._mudo:
            return
        self.tab += 1; self.labels['T:' + label] = self.tab

    def image(self, rid, cx_cm, cy_cm, name='fig', keep_next=True, spacing='<w:spacing w:before="120" w:after="0" w:line="240" w:lineRule="auto"/>', ind='<w:ind w:left="-709" w:right="-142"/>'):
        if self._mudo:
            return
        self.img_id += 1
        cx, cy = int(cx_cm * 360000), int(cy_cm * 360000)
        kn = '<w:keepNext/>' if keep_next else ''
        self.add(f'<w:p><w:pPr>{kn}{spacing}{ind}<w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
                 f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
                 f'<wp:docPr id="{self.img_id}" name="{name}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                 f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                 f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{self.img_id}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
                 f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                 f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
                 f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def cell(text='', span=1, vmerge=None, fill=None, bold=False, color=None, align='center', size=16, w=None, valign='center'):
    return dict(text=text, span=span, vmerge=vmerge, fill=fill, bold=bold, color=color, align=align, size=size, w=w, valign=valign)

def _cabe(txt, size, bold, larg_dxa, minimo=13):
    """Tamanho (meios-pontos) em que a maior palavra do texto cabe na largura util da celula, sem cair abaixo de 6,5 pt."""
    try:
        from .metricas import maior_palavra_pt
    except Exception:
        return size
    limpo = re.sub(r'\{\{C:[0-9A-Fa-f]{6}\|(.+?)\}\}', r'\1', txt)
    neg = bool(bold) or limpo.strip().startswith('**')
    limpo = limpo.replace('**', '').replace('^', '').replace('_{', '').replace('}', '')
    disp = larg_dxa / 20.0 - 0.6                  # pt (folga para o arredondamento do Word)
    s_ = int(size)
    while s_ > minimo and maior_palavra_pt(limpo, s_ / 2.0, neg) > disp:
        s_ -= 1
    return s_


def table(rows, widths, header_rows=1, border='808080', total=None, font_size=16, header_fill=None, header_color=None,
          ind=None, cell_mar=(40, 70, 40, 70), repeat_header=True):
    """rows: lista de listas de dict(cell) ou str. widths em twips."""
    W = sum(widths)
    # 3.11a24: tabela mais larga que a área útil ampliada (10 207 twips = 18,0 cm: texto de 16,5 cm + recuos de 1,25 e 0,25 cm)
    # é reduzida proporcionalmente – na Bree as tabelas 12, 14, 68, 69 e 71 passavam de 4 a 8 mm das margens
    if W > 10207 and ind is None:     # 3.11a26: so nas folhas A4 (as tabelas das folhas A3 passam ind=0 e usam 21.000 twips)
        _f = 10207.0 / W
        widths = [int(round(w * _f)) for w in widths]
        W = sum(widths)
    if ind is None:
        ind = int(-709 + (10207 - W) / 2)
    b = f'w:val="single" w:sz="4" w:space="0" w:color="{border}"'
    tblpr = (f'<w:tblPr><w:tblW w:w="{W}" w:type="dxa"/><w:tblInd w:w="{ind}" w:type="dxa"/>'
             f'<w:tblBorders><w:top {b}/><w:left {b}/><w:bottom {b}/><w:right {b}/><w:insideH {b}/><w:insideV {b}/></w:tblBorders>'
             f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="{cell_mar[0]}" w:type="dxa"/><w:left w:w="{cell_mar[1]}" w:type="dxa"/>'
             f'<w:bottom w:w="{cell_mar[2]}" w:type="dxa"/><w:right w:w="{cell_mar[3]}" w:type="dxa"/></w:tblCellMar>'
             f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>')
    grid = '<w:tblGrid>' + ''.join(f'<w:gridCol w:w="{x}"/>' for x in widths) + '</w:tblGrid>'
    out = [f'<w:tbl>{tblpr}{grid}']
    # 3.11a24: tabela curta (ate 8 linhas) nao se parte entre folhas – keepNext em todas as linhas menos a ultima (revisao: Tab. 6 com
    # titulo + 2 linhas no pe da folha, Tab. 10 com 2 linhas sozinhas); nas longas, as 2 primeiras linhas de dados ficam com o cabecalho
    # 3.11a26 (revisão Bree): tabela curta so fica inteira quando o texto total tambem e curto – a Tab. 31 (2 linhas de ~700 caracteres)
    # ia sozinha para a folha seguinte deixando 70% da anterior vazia; e a tabela de 9–10 linhas curtas (Tab. 5 do resumido) nao se parte
    _nch = sum(len(str(c if isinstance(c, str) else c.get('text', ''))) for row in rows for c in row)
    _junta = (len(rows) <= 8 and _nch <= 1500) or (len(rows) <= 10 and _nch <= 700)
    for ri, row in enumerate(rows):
        hdr = ri < header_rows
        trpr = '<w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if hdr and repeat_header else '') + '</w:trPr>'
        # 3.11a24: linha de grupo (uma celula sobre todas as colunas, ex.: "TRANSITÓRIOS E FORMAS DE ONDA" na Tab. 35) nunca fica
        # sozinha no pe da folha – segue com a linha seguinte
        _grp = (len(row) == 1 and len(widths) > 1 and not isinstance(row[0], str) and row[0].get('span', 1) >= len(widths) and ri < len(rows) - 1)
        # 3.11a24: a penultima linha segue com a ultima – a tabela longa nunca deixa uma linha sozinha na folha seguinte (Tab. 33 em Bree)
        _viuva = (not _junta and ri == len(rows) - 2 and len(rows) > header_rows + 3)
        _kn = '<w:keepNext/>' if ((_junta and ri < len(rows) - 1) or (not _junta and ri < header_rows + 2) or _grp or _viuva) else ''
        out.append(f'<w:tr>{trpr}')
        ci = 0
        for c in row:
            if isinstance(c, str):
                c = cell(c, size=font_size)
            if hdr:
                c.setdefault('fill', None)
                if header_fill and not c['fill']:
                    c['fill'] = header_fill
                if header_color and not c['color']:
                    c['color'] = header_color
                if not c.get('_nb'):
                    c['bold'] = True
            wcell = sum(widths[ci:ci + c['span']]); ci += c['span']
            tcpr = f'<w:tcW w:w="{wcell}" w:type="dxa"/>'
            if c['span'] > 1:
                tcpr += f'<w:gridSpan w:val="{c["span"]}"/>'
            if c['vmerge'] == 'restart':
                tcpr += '<w:vMerge w:val="restart"/>'
            elif c['vmerge'] == 'cont':
                tcpr += '<w:vMerge/>'
            if c['fill']:
                tcpr += f'<w:shd w:val="clear" w:color="auto" w:fill="{c["fill"]}"/>'
            tcpr += f'<w:vAlign w:val="{c["valign"]}"/>'
            paras = []
            txt = c['text'] if c['vmerge'] != 'cont' else ''
            if txt and c['size']:                    # 3.11a24: palavra maior que a celula -> fonte menor (o Word quebrava "Adequad/o")
                c['size'] = _cabe(str(txt), c['size'], c['bold'], wcell - cell_mar[1] - cell_mar[3])
            for line in str(txt).split('\n'):
                paras.append(f'<w:p><w:pPr>{_kn}<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="0" w:right="0" w:firstLine="0"/>'
                             f'<w:jc w:val="{c["align"]}"/></w:pPr>{runs(line, c["bold"], c["size"], c["color"])}</w:p>')
            out.append(f'<w:tc><w:tcPr>{tcpr}</w:tcPr>{"".join(paras)}</w:tc>')
        out.append('</w:tr>')
    out.append('</w:tbl>')
    return ''.join(out)
