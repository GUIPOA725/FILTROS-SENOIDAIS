"""Proposta técnica e comercial no layout novo da Electric (v1.57.0).

O layout vem de uma proposta real da Electric (P4144, 15/12/2026), usada como MODELO: capa com o quadro de dados,
cabeçalho com o logo, rodapé com número/revisão/título/cliente, títulos numerados, tabelas com cabeçalho vinho,
quadros de destaque, cronograma por etapas, dados para cadastro e aceite. O código copia os elementos do modelo
(estilos, cores, larguras) e troca só o texto – nada de formatação inventada.

O modelo NÃO vai ao GitHub (tem dados bancários da empresa): procura-se em dados/modelos_local/ e na pasta MODELOS
da plataforma no Drive. Sem modelo, devolve None e quem chamou gera a proposta antiga.

Dados específicos da proposta vêm de ped.proposta (dict, todos opcionais):
  numero, rev, ac, cliente_nome, validade_dias, referencias [str], escopo_nota, local,
  itens [{item, descricao, und, qtd}], opcionais [{descricao, und, qtd, obs}], marcos [{marco, evento, itens, pct}],
  cabe_cliente [str], nao_incluso [str], observacoes [str], pagamento, seguros, contato_aceite.
"""
import copy
import datetime as _dt
import os
import re

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRIVE_MODELOS = r"G:\Drives compartilhados\Engenharia\15 - TEMPLATES-PLANILHA ESTUDOS\PlataformaFILTROS\MODELOS"
NOME_MODELO = "proposta_modelo.docx"

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]


def modelo():
    for d in (os.path.join(RAIZ, "dados", "modelos_local"), DRIVE_MODELOS):
        a = os.path.join(d, NOME_MODELO)
        if os.path.isfile(a):
            return a
    return None


def n(x, d=0):
    """Número no padrão brasileiro (vírgula decimal, ponto de milhar)."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


# ---------------------------------------------------------------- manipulação do XML do modelo
def _runs(p):
    return [r for r in p.iter(qn("w:r"))]


def _texto_par(p, txt):
    """Põe txt no 1º run com texto do parágrafo (mantém a formatação dele) e apaga os outros runs."""
    rs = [r for r in _runs(p) if r.find(qn("w:t")) is not None] or _runs(p)
    if not rs:
        r = p.makeelement(qn("w:r"), {})
        p.append(r)
        rs = [r]
    r0 = rs[0]
    for t in r0.findall(qn("w:t"))[1:]:
        r0.remove(t)
    for br in r0.findall(qn("w:br")):
        r0.remove(br)
    t = r0.find(qn("w:t"))
    if t is None:
        t = r0.makeelement(qn("w:t"), {})
        r0.append(t)
    t.text = txt
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for r in _runs(p):
        if r is not r0 and r.getparent() is not None:
            r.getparent().remove(r)
    return p


def _rico(p, partes):
    """Parágrafo com trechos em negrito: partes = [(texto, negrito)]. Usa o 1º run como base."""
    _texto_par(p, partes[0][0] if partes else "")
    r0 = _runs(p)[0]
    _bold(r0, partes[0][1] if partes else False)
    ant = r0
    for txt, b in partes[1:]:
        r = copy.deepcopy(r0)
        r.find(qn("w:t")).text = txt
        _bold(r, b)
        ant.addnext(r)
        ant = r
    return p


def _bold(r, on):
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        rpr = r.makeelement(qn("w:rPr"), {})
        r.insert(0, rpr)
    for tag in ("w:b", "w:bCs"):
        e = rpr.find(qn(tag))
        if on and e is None:
            rpr.append(rpr.makeelement(qn(tag), {}))
        elif not on and e is not None:
            rpr.remove(e)


def _cel(tc, valor):
    """Preenche uma célula: valor str ou lista (um item por parágrafo do modelo; repete o último formato)."""
    vals = valor if isinstance(valor, (list, tuple)) else [valor]
    ps = tc.findall(qn("w:p"))
    while len(ps) < len(vals):
        novo = copy.deepcopy(ps[-1])
        ps[-1].addnext(novo)
        ps.append(novo)
    for p, v in zip(ps, vals):
        _texto_par(p, "" if v is None else str(v))
    for p in ps[len(vals):]:
        tc.remove(p)


def _linhas(tbl):
    return tbl.findall(qn("w:tr"))


def _tabela(proto, linhas, cab=None, n_cab=1):
    """Copia a tabela-modelo; mantém n_cab linhas de cabeçalho (texto trocado por cab) e usa as linhas seguintes
    do modelo como formato das linhas de dados (alternando, se o modelo alterna)."""
    t = copy.deepcopy(proto)
    trs = _linhas(t)
    cabs, dados = trs[:n_cab], trs[n_cab:] or trs[-1:]
    if cab is not None:
        for tc, v in zip(cabs[0].findall(qn("w:tc")), cab):
            _cel(tc, v)
    for tr in dados:
        t.remove(tr)
    protos = dados[:2] if len(dados) >= 2 else dados
    for i, lin in enumerate(linhas):
        tr = copy.deepcopy(protos[i % len(protos)])
        tcs = tr.findall(qn("w:tc"))
        for k, tc in enumerate(tcs):                # células sem valor ficam vazias (nada do texto do modelo)
            _cel(tc, lin[k] if k < len(lin) else "")
        t.append(tr)
    return t


def _del_cols(tbl, idxs):
    """Remove colunas da tabela e redistribui a largura nas que ficam (proporcional)."""
    grid = tbl.find(qn("w:tblGrid"))
    cols = grid.findall(qn("w:gridCol"))
    tot = sum(int(c.get(qn("w:w"))) for c in cols)
    for i in sorted(idxs, reverse=True):
        grid.remove(cols[i])
        for tr in _linhas(tbl):
            tcs = tr.findall(qn("w:tc"))
            if i < len(tcs):
                tr.remove(tcs[i])
    rest = grid.findall(qn("w:gridCol"))
    soma = sum(int(c.get(qn("w:w"))) for c in rest)
    for c in rest:
        c.set(qn("w:w"), str(int(int(c.get(qn("w:w"))) * tot / soma)))
    for tr in _linhas(tbl):
        for tc, c in zip(tr.findall(qn("w:tc")), rest):
            w = tc.find(qn("w:tcPr") + "/" + qn("w:tcW"))
            if w is not None:
                w.set(qn("w:w"), c.get(qn("w:w")))
                w.set(qn("w:type"), "dxa")
    return tbl


def _add_cols(tbl, k):
    """Acrescenta k colunas copiando a última (grade e células)."""
    grid = tbl.find(qn("w:tblGrid"))
    for _ in range(k):
        grid.append(copy.deepcopy(grid.findall(qn("w:gridCol"))[-1]))
        for tr in _linhas(tbl):
            tcs = tr.findall(qn("w:tc"))
            tcs[-1].addnext(copy.deepcopy(tcs[-1]))
    return tbl


def _larguras(tbl, pesos):
    """Redistribui as larguras das colunas pelos pesos dados (mesma largura total)."""
    grid = tbl.find(qn("w:tblGrid"))
    cols = grid.findall(qn("w:gridCol"))
    tot = sum(int(c.get(qn("w:w"))) for c in cols)
    ws = [int(tot * p / sum(pesos)) for p in pesos]
    for c, w in zip(cols, ws):
        c.set(qn("w:w"), str(w))
    for tr in _linhas(tbl):
        for tc, w in zip(tr.findall(qn("w:tc")), ws):
            e = tc.find(qn("w:tcPr") + "/" + qn("w:tcW"))
            if e is not None:
                e.set(qn("w:w"), str(w))
                e.set(qn("w:type"), "dxa")
    return tbl


def _quebra(proto_vazio):
    p = copy.deepcopy(proto_vazio)
    for r in _runs(p):
        p.remove(r)
    r = p.makeelement(qn("w:r"), {})
    br = r.makeelement(qn("w:br"), {qn("w:type"): "page"})
    r.append(br)
    p.append(r)
    return p


# ---------------------------------------------------------------- montagem
class _Doc:
    def __init__(self, arq):
        self.d = Document(arq)
        body = self.d.element.body
        els = list(body.iterchildren())
        self.sect = els[-1]
        ps = [e for e in els if e.tag == qn("w:p")]
        tbs = [e for e in els if e.tag == qn("w:tbl")]
        st = lambda e: (e.find(qn("w:pPr") + "/" + qn("w:pStyle")).get(qn("w:val"))
                        if e.find(qn("w:pPr") + "/" + qn("w:pStyle")) is not None else "")
        txt = lambda e: "".join(t.text or "" for t in e.iter(qn("w:t")))
        h1 = [p for p in ps if st(p) in ("Heading1", "Ttulo1") and txt(p).strip()]
        h2 = [p for p in ps if st(p) in ("Heading2", "Ttulo2")]
        li = [p for p in ps if st(p) in ("ListParagraph", "PargrafodaLista") and txt(p).strip()]
        corpo = [p for p in ps if not st(p) and len(txt(p)) > 120]
        self.P = dict(h1=copy.deepcopy(h1[0]), h2=copy.deepcopy(h2[0]), li=copy.deepcopy(li[0]),
                      txt=copy.deepcopy(corpo[0]), vazio=copy.deepcopy(next(p for p in ps if not txt(p).strip() and p.find(".//" + qn("w:drawing")) is None)),
                      sub=copy.deepcopy(next(p for p in ps if re.match(r"^[a-z]\) ", txt(p)))),
                      nota=copy.deepcopy(next(p for p in ps if txt(p).startswith("O orçamento apresentado"))))
        self.T = dict(chips=tbs[1], card=tbs[2], kv=copy.deepcopy(tbs[3]), cab3=copy.deepcopy(tbs[7]),
                      cab2=copy.deepcopy(tbs[10]), defin=copy.deepcopy(tbs[6]), etapas=copy.deepcopy(tbs[11]),
                      imp=copy.deepcopy(tbs[12]), preco=copy.deepcopy(tbs[13]), cond=copy.deepcopy(tbs[14]),
                      cadastro=copy.deepcopy(tbs[15]), assin=copy.deepcopy(tbs[16]), deacordo=copy.deepcopy(tbs[17]),
                      grand=copy.deepcopy(tbs[8]))
        self.capa = ps[1:4]
        self.rot_capa = next(p for p in ps if txt(p).strip().startswith("EMPREENDIMENTO"))
        self.aceite_txt = next(p for p in ps if txt(p).startswith("O aceite pode"))
        # corpo a substituir: do 1º título até o fim
        ini = els.index(h1[0])
        for e in els[ini:-1]:
            body.remove(e)
        self.body = body

    def add(self, e):
        self.sect.addprevious(e)
        return e

    def h1(self, t):
        return self.add(_texto_par(copy.deepcopy(self.P["h1"]), t))

    def h2(self, t):
        return self.add(_texto_par(copy.deepcopy(self.P["h2"]), t))

    def p(self, t):
        return self.add(_texto_par(copy.deepcopy(self.P["txt"]), t))

    def prico(self, partes):
        return self.add(_rico(copy.deepcopy(self.P["txt"]), partes))

    def nota(self, t):
        return self.add(_texto_par(copy.deepcopy(self.P["nota"]), t))

    def sub(self, t):
        return self.add(_texto_par(copy.deepcopy(self.P["sub"]), t))

    def li(self, itens):
        for t in itens:
            self.add(_texto_par(copy.deepcopy(self.P["li"]), t))

    def vazio(self):
        return self.add(copy.deepcopy(self.P["vazio"]))

    def quebra(self):
        return self.add(_quebra(self.P["vazio"]))

    def tab(self, nome, linhas, cab=None, pesos=None, del_cols=None, n_cab=1):
        proto = copy.deepcopy(self.T[nome])
        if del_cols:                                # tira as colunas ANTES de preencher
            _del_cols(proto, del_cols)
        nc = len(proto.find(qn("w:tblGrid")).findall(qn("w:gridCol")))
        want = max([len(cab or [])] + [len(x) for x in linhas])
        if want > nc:
            proto = _add_cols(proto, want - nc)
        t = _tabela(proto, linhas, cab, n_cab=n_cab)
        if pesos:
            _larguras(t, pesos)
        self.add(t)
        self.vazio()
        return t

    def kv(self, linhas, pesos=None):
        t = _tabela(self.T["kv"], linhas, n_cab=0)
        if pesos:
            _larguras(t, pesos)
        self.add(t)
        self.vazio()
        return t

    def quadro(self, titulo, textos, tipo="imp"):
        t = copy.deepcopy(self.T[tipo])
        _cel(t.find(qn("w:tr")).find(qn("w:tc")), [titulo] + list(textos))
        self.add(t)
        self.vazio()

    def figura(self, arq, larg_cm=16.5, legenda=None):
        par = copy.deepcopy(self.P["vazio"])
        self.add(par)
        from docx.text.paragraph import Paragraph
        pp = Paragraph(par, self.d._body)
        pp.alignment = 1
        pp.add_run().add_picture(arq, width=Cm(larg_cm))
        if legenda:
            self.nota(legenda)


def _rodape(d, texto):
    """Troca o texto do rodapé (antes do tab/número de página), sem mexer no campo PAGE."""
    for s in d.sections:
        for p in s.footer._element.iter(qn("w:p")):
            em_campo, primeiro = False, None
            for r in list(p.iter(qn("w:r"))):
                fc = r.find(qn("w:fldChar"))
                if fc is not None:
                    em_campo = fc.get(qn("w:fldCharType")) != "end"
                    continue
                if em_campo or r.find(qn("w:tab")) is not None:
                    if r.find(qn("w:tab")) is not None:
                        break
                    continue
                t = r.find(qn("w:t"))
                if t is None:
                    continue
                if primeiro is None:
                    primeiro = t
                    t.text = texto
                    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                else:
                    t.text = ""


def _data_ext(dt=None):
    dt = dt or _dt.date.today()
    return f"{dt.day} de {MESES[dt.month - 1]} de {dt.year}"



# ---------------------------------------------------------------- partes comuns a todas as propostas
_DEC = re.compile(r"(?:(?<=FP )|(?<![\d.,]))(\d+)\.(\d+)(?=\s?(?:V|A|%|kV|µs|Hz|kHz|W|K|mm|°C|kvar)\b|\s?%|(?<=FP \d\.\d\d))")


def pt(txt):
    """Vírgula decimal nos números com unidade que vêm de textos em formato inglês (ex.: "750.0 V" → "750,0 V").
    Números de parâmetro de inversor ("30.17"), NCM e normas ficam como estão."""
    return _DEC.sub(r"\1,\2", str(txt)) if txt is not None else txt

CHIPS = ("BANCO / FILTRO PASSIVO", "FILTRO ATIVO / SVG", "FILTRO SENOIDAL")


def _cab(P, cli):
    """Número, revisão e validade da proposta (do pedido; sem número = P____)."""
    return (P.get("numero") or "P____", int(P.get("rev", 0) or 0), int(P.get("validade_dias", 30) or 30))


def _capa(D, P, cli_nome, titulo, sub2, chip, rodape):
    """Capa do modelo: título, solução destacada (chip 0 banco, 1 ativo, 2 senoidal), quadro de dados e rodapé."""
    num, rev, val = _cab(P, cli_nome)
    _texto_par(D.capa[0], "PROPOSTA TÉCNICA E COMERCIAL")
    _texto_par(D.capa[1], titulo)
    _texto_par(D.capa[2], sub2)
    _texto_par(D.rot_capa, "SOLUÇÃO PROPOSTA")
    tr = D.T["chips"].find(qn("w:tr"))
    tcs = tr.findall(qn("w:tc"))
    normal, destaque = copy.deepcopy(tcs[0]), copy.deepcopy(tcs[2])     # no modelo o destacado é o do meio
    for i, k in enumerate((0, 2, 4)):
        novo = copy.deepcopy(destaque if i == chip else normal)
        w_old = tcs[k].find(qn("w:tcPr") + "/" + qn("w:tcW"))
        w_new = novo.find(qn("w:tcPr") + "/" + qn("w:tcW"))
        if w_old is not None and w_new is not None:
            w_new.attrib.update(w_old.attrib)
        _cel(novo, CHIPS[i])
        tcs[k].addprevious(novo)
        tr.remove(tcs[k])
    vals = [("CLIENTE", cli_nome), ("A/C", P.get("ac") or "—"), ("PROPOSTA", f"{num} – Rev. {rev}"),
            ("DATA", _dt.date.today().strftime("%d/%m/%Y")), ("VALIDADE", f"{val} dias")]
    for tr_, (k, v) in zip(_linhas(D.T["card"]), vals):
        c = tr_.findall(qn("w:tc"))
        _cel(c[0], k)
        _cel(c[1], v)
    _rodape(D.d, rodape)


def _sobre(D, nsec):
    D.h1(f"{nsec}.   Sobre a Electric")
    D.p("Desde 1985, a Electric presta serviços de engenharia ao setor elétrico em todo o Brasil, com medições e diagnóstico "
        "de qualidade de energia, estudos elétricos e soluções de correção do fator de potência e de mitigação de harmônicas "
        "– bancos de capacitores, filtros passivos, filtros senoidais e filtros ativos – do estudo ao comissionamento, com "
        "equipe própria treinada em NR-10 Básico e SEP.")


def _fim(D, nsec, cli, pasta, nome_arq):
    """Dados para cadastro e aceite (do modelo), grava o .docx e o PDF. Devolve o caminho do .docx."""
    D.h1(f"{nsec}.   Dados para cadastro")
    D.add(copy.deepcopy(D.T["cadastro"]))
    D.vazio()
    D.quebra()
    D.h1(f"{nsec + 1}.   Aceite")
    D.add(copy.deepcopy(D.aceite_txt))
    D.vazio()
    D.add(copy.deepcopy(D.T["assin"]))
    D.vazio()
    t = copy.deepcopy(D.T["deacordo"])
    _texto_par(t.find(qn("w:tr")).find(qn("w:tc")).find(qn("w:p")), f"DE ACORDO – {cli}")
    D.add(t)
    arq = os.path.join(pasta, nome_arq)
    try:                                            # v1.64.0: título do arquivo = o desta proposta (o do modelo era de outro serviço)
        D.d.core_properties.title = os.path.splitext(nome_arq)[0]
        D.d.core_properties.subject = ""
    except Exception:
        pass
    D.d.save(arq)
    try:                                            # a proposta vai ao cliente em PDF (Word instalado ou LibreOffice)
        from .relatorio_final import _pdf
        _pdf(arq, lambda *a: None)
    except Exception:
        pass
    return arq


def _nome_arq(P, cli, sigla, padrao):
    num, rev, _ = _cab(P, cli)
    return f"{num} - {cli} - Proposta Tecnica e Comercial {sigla} - Rev.{rev}.docx" if P.get("numero") else padrao


def _sec_instalacao(D, num, pasta, cod, ped, linhas, origem="QGBT"):
    """v1.59.0: seção "Instalação no local" com o modelo 3D (07_Instalacao/_bim_iso_<cod>.png, gerado antes da proposta)."""
    from . import instalacao_local as IL
    fig = os.path.join(os.path.dirname(pasta), "07_Instalacao", f"_bim_iso_{cod}.png")
    if not os.path.isfile(fig):
        return False
    D.h2(f"{num}   Instalação no local")
    gen = IL.cfg_de(ped) is None
    D.p(f"Posição do equipamento, espaços livres e rota dos cabos de força (com o PE) a partir do {origem}"
        + (" – local ILUSTRATIVO: a planta do local não foi informada; a posição e os comprimentos são confirmados na vistoria."
           if gen else " conforme a planta do local; rotas e comprimentos finais confirmados na vistoria."))
    if linhas:
        D.kv(linhas, [1, 3.2])
    D.figura(fig, 16.5, "Modelo 3D da instalação (estudo Electric)" + (" – local ilustrativo (PREMISSA)." if gen else "."))
    return True


def _cronograma(D, num, et, notas=None):
    """Tabela de etapas do modelo (5 colunas)."""
    D.h1(f"{num}.   Cronograma")
    t = copy.deepcopy(D.T["etapas"])
    for tc_, v in zip(t.find(qn("w:tr")).findall(qn("w:tc")), list(et)[:5]):
        _cel(tc_, list(v))
    D.add(t)
    D.vazio()
    if notas:
        D.quadro("IMPORTANTE", notas)

# ---------------------------------------------------------------- campanha de medição (ativo/SVG)
def _campanha(D, c, sec, esc, mod, ped):
    """Campanha de medição classe A antes da compra: como é feita, como é analisada e a regra de confirmação."""
    nn, dias, inst = int(c.get("n", 1)), int(c.get("dias", 7)), c.get("instrumento", "analisador de qualidade de energia")
    D.h2(f"3.{sec}   Nova campanha de medição, análise e simulação")
    D.p("Um filtro ativo é dimensionado pela corrente harmônica que ele tem de injetar, ordem por ordem, no pior regime de "
        "operação. Para isso não basta a THD num instante: é preciso o espectro de corrente e de tensão por ordem, a forma de "
        "onda e como os dois variam com a carga ao longo de vários dias. "
        f"A Electric fará uma campanha com {nn} analisador{'es' if nn > 1 else ''} {inst} próprio{'s' if nn > 1 else ''}, classe A "
        f"(IEC 61000-4-30), instalado{'s' if nn > 1 else ''} {'simultaneamente ' if nn > 1 else ''}"
        f"{'em ' + str(nn) + ' pontos ' if nn > 1 else ''}durante {dias} dias corridos, cobrindo todos os regimes de operação.")
    if c.get("pontos"):
        D.tab("cab3", [(p["ponto"], p["local"], p["objetivo"]) for p in c["pontos"]],
              cab=["Ponto", "Local", "Objetivo"], pesos=[0.6, 2.6, 3.4])
    D.sub("Como as medições são feitas")
    D.li([("Analisadores instalados ao mesmo tempo, com os relógios sincronizados, para comparar os pontos no mesmo instante;"
           if nn > 1 else "Analisador instalado no ponto de conexão do filtro;"),
          "Agregação conforme IEC 61000-4-30 classe A: valores de 10/12 ciclos (200 ms), 150/180 ciclos (3 s), 10 min e 2 h;",
          "Harmônicas e inter-harmônicas de tensão e de corrente por ordem, até no mínimo a 50ª, pelo método da IEC 61000-4-7 "
          "(grupos e subgrupos), em cada fase;",
          "Registro de formas de onda de tensão e corrente: capturas periódicas e por gatilho (variação de corrente, de distorção "
          "e eventos de tensão), para ver a forma real da corrente dos inversores, os cortes na tensão (notching) e as componentes "
          "de alta frequência;",
          "Eventos de tensão (afundamentos, elevações, interrupções, transitórios) e flutuação de tensão (Pst/Plt, IEC 61000-4-15);",
          "Desequilíbrio de tensão pelo fator de sequência negativa (IEC 61000-4-30, PRODIST Mód. 8) e desequilíbrio de corrente;",
          "Potências e fatores de potência total e de deslocamento separados (IEEE 1459);",
          "No início: conferência da sequência de fases, da polaridade e da relação dos sensores e comparação com o medidor do "
          "quadro; durante a semana: registro da condição de operação das cargas (quantas em operação e com que carga);",
          "Arquivos brutos da medição entregues ao cliente com o relatório."])
    D.sub("Formas de onda em alta resolução – por que são registradas")
    D.p("Além dos valores agregados, os analisadores gravam a forma de onda de tensão e de corrente ciclo a ciclo, na maior "
        "taxa de amostragem do equipamento, em todos os regimes (carga baixa, média e plena, partidas e paradas). É isso que "
        "permite construir e validar os modelos do estudo:")
    D.li(["Modelo real de cada carga: o formato do pulso de corrente mostra o tipo de retificador dos inversores e se há "
          "reator de entrada (pulso duplo e estreito sem reator; arredondado com reator) – o que define o espectro e a premissa "
          "de impedância ≥ 3 % desta proposta;",
          "Ângulo de fase de cada harmônica: só a forma de onda dá a fase, e é a fase que decide quanto as harmônicas de "
          "cargas diferentes se somam ou se cancelam no quadro; com módulos (porcentagens), como em relatórios que só trazem a THD, a "
          "soma não pode ser feita corretamente;",
          "Validação do modelo: a simulação no domínio do tempo (ATP) é comparada com a forma de onda medida no mesmo ponto e na "
          "mesma carga; o modelo só é usado para dimensionar depois de reproduzir a medição;",
          "Cortes na tensão (notching), ringing e componentes de alta frequência dos inversores, que interagem com o "
          "chaveamento e com o filtro de saída do filtro ativo;",
          "Degraus de carga e partidas: a velocidade de variação da corrente define a exigência de tempo de resposta do filtro;",
          "Distorção de fundo da tensão da rede, para o modelo da fonte."])
    D.sub("Como os dados são analisados")
    D.li(["Estatística da IEEE 519-2022 (seção 5): percentil 99 dos valores de 3 s e percentis 95 e 99 dos valores de 10 min, dia "
          "a dia;",
          "TDD e harmônicas individuais em relação à corrente de demanda máxima IL e à relação Isc/IL do ponto de conexão "
          "(IEEE 519-2022, tab. 2);",
          "Distorção de tensão comparada com a IEEE 519 (8 % até 1 kV) e com o PRODIST Mód. 8 (DTT95 % de 10 % até 1 kV);",
          "Corrente harmônica a compensar, ordem por ordem, no pior regime medido, com a margem e o derating do fabricante;",
          "Distorção de fundo da tensão da rede e risco de ressonância com capacitores existentes;",
          "Atualização do modelo do estudo com o espectro medido e nova simulação no domínio do tempo (ATP), com o filtro, para "
          "verificar se a solução desta proposta atende."])
    D.quadro("IMPORTANTE", [
        f"A solução desta proposta ({esc['n']} módulos × {n(mod['corrente_a'])} A = {n(esc['I_total'])} A) é um "
        "pré-dimensionamento pela carga de projeto. Ela só é confirmada depois da campanha de medição, da análise e da nova "
        "simulação (Etapa 2), antes da compra dos equipamentos.",
        "Se o resultado indicar outra quantidade de módulos ou outra configuração, a Electric apresenta a revisão técnica e "
        "comercial (quantidade, prazo e preço), com o relatório da medição e da simulação, para aprovação do cliente antes da "
        "compra. Nenhuma alteração de dimensionamento é feita sem essa medição e essa análise."])


# ---------------------------------------------------------------- conteúdo: filtro ativo / SVG
def gerar_ativo(ped, res, pn, pasta, cod, cat=None, figs=None):
    """Proposta do filtro ativo/SVG no layout novo. Devolve o caminho do .docx ou None (sem modelo)."""
    arq_mod = modelo()
    if not arq_mod:
        return None
    from . import ativo as A
    P = dict(getattr(ped, "proposta", None) or {})
    figs = figs or {}
    esc, nec, cg = res["escolha"], res["necessidade"], res["carga"]
    mod = esc["modulo"]
    ahf = ped.tipo == "ahf"
    conf = {c["item"]: c["valor"] for c in res.get("conferencias", [])}
    D = _Doc(arq_mod)
    d = D.d

    num = P.get("numero") or "P____"
    rev = int(P.get("rev", 0) or 0)
    cli = ped.cliente or "Cliente"
    cli_nome = P.get("cliente_nome") or cli
    val = int(P.get("validade_dias", 30) or 30)
    equip = "Filtro Harmônico Ativo" if ahf else "Compensador Estático (SVG)"
    sig = "AHF" if ahf else "SVG"
    titulo = f"{equip} ({sig})"
    sub2 = "Fornecimento e instalação" if getattr(ped, "turnkey", False) else "Fornecimento"
    gabs = pn.get("gabinetes") or []
    n_pain = max(1, len({g.get("coluna", i) for i, g in enumerate(gabs)}))     # painéis = colunas físicas
    grupos = (f"; {len(gabs)} grupos de {'/'.join(str(g['n']) for g in gabs)} módulos, cada um com disjuntor geral e "
              "alimentador próprios") if len(gabs) > 1 else ""
    alim = [g for g in pn.get("protecao", {}).get("gabinetes", []) if g.get("alimentador")]
    n_alim = len(alim) or 1
    tm = (res.get("estudo_hf") or {}).get("termico") or {}
    perdas_kw = pn["termica"]["perdas_w"]["total"] / 1000
    prazo = int(getattr(ped, "prazo_cliente_dias", 0) or 0)
    gar = int(getattr(ped, "garantia_meses", 12) or 12)

    # --- capa
    _capa(D, P, cli_nome, titulo, sub2, 1, f"{num} – Rev. {rev}  ·  Proposta Técnica e Comercial – {titulo} |  {cli}")

    # --- 1. resumo
    D.h1("1.   Resumo da proposta")
    D.p(f"A Electric apresenta à {cli} sua proposta técnica e comercial para "
        + ("o estudo, o dimensionamento, o fornecimento, o projeto executivo, a instalação e o comissionamento "
           if getattr(ped, "turnkey", False) else "o fornecimento ")
        + f"de {equip.lower()} ({sig}) para a mitigação das correntes harmônicas"
        + (f" {P['local']}" if P.get("local") else "")
        + ". Os principais pontos estão resumidos abaixo e detalhados nas seções seguintes.")
    kv = [("Objeto", f"{equip} {n(esc['I_total'])} A / {n(ped.tensao_v)} V – {esc['n']} módulos de "
                     f"{n(mod['corrente_a'])} A ({mod['modelo']}, {ped.fabricante.title()}), em {n_pain} painel"
                     f"{'is' if n_pain > 1 else ''} {n(pn['dim_mm']['largura'])} × {n(pn['dim_mm']['profundidade'])} × "
                     f"{n(pn['dim_mm']['altura'])} mm")]
    if P.get("referencias"):
        kv.append(("Referência", "; ".join(P["referencias"])))
    if P.get("local"):
        kv.append(("Local", P["local"][:1].upper() + P["local"][1:]))
    if ahf:
        kv.append(("Resultado previsto", f"distorção de corrente (TDD) de {n(nec['tdd_antes'], 1)} % para "
                                         f"{n(nec['tdd_depois'], 1)} % no ponto de ligação (limite IEEE 519: "
                                         f"{n(nec['tdd_lim'], 0)} %)"))
    if prazo:
        kv.append(("Prazo", f"{prazo} dias corridos a partir da mobilização"))
    camp = P.get("campanha") or {}
    if camp:
        kv.append(("Dimensionamento", f"pré-dimensionamento pela carga de projeto; confirmado somente após a campanha de "
                                      f"medição ({camp.get('n', 1)} analisador{'es' if camp.get('n', 1) > 1 else ''} classe A, "
                                      f"{camp.get('dias', 7)} dias), a análise e nova simulação, antes da compra (seção 3)"))
    kv.append(("Garantia", f"{gar} meses a partir do Termo de Aceite"))
    D.kv(kv, [1, 3.2])
    if P.get("escopo_nota"):
        D.quadro("ESCOPO DESTA PROPOSTA", [P["escopo_nota"]], "defin")

    # --- 2. sobre
    _sobre(D, 2)

    # --- 3. diagnóstico e solução
    D.h1("3.   Diagnóstico e solução")
    D.h2("3.1   Situação atual")
    car = "; ".join(f"{float(c.get('qtd', 1)):g} × {n(c['kw'])} kW" for c in (getattr(ped, "cargas", None) or []))
    D.p(f"Carga principal: {car or n(cg['P_kw']) + ' kW'} ({n(cg['P_kw'])} kW de projeto), alimentada em "
        f"{n(ped.tensao_v)} V / {n(ped.freq_hz)} Hz por transformador de {f'{ped.trafo_n} × ' if ped.trafo_n > 1 else ''}{n(ped.trafo_un_kva)} kVA. "
        f"Base do dimensionamento: {cg['origem']}.")
    lin = []
    if ahf:
        lin.append(("Distorção de corrente (TDD)", f"{n(nec['tdd_antes'], 1)} %", f"{n(nec['tdd_depois'], 1)} %",
                    f"{n(nec['tdd_lim'], 0)} % (IEEE 519-2022)"))
    thv = next((v for k, v in conf.items() if k.startswith("THDv")), None)
    if thv:
        m = re.match(r"([\d.]+) % \(antes ([\d.]+) %\)", thv)
        if m:
            lin.append(("Distorção de tensão (THDv)", f"{n(float(m.group(2)), 1)} %", f"{n(float(m.group(1)), 1)} %",
                        "8 % (IEEE 519) / 10 % (PRODIST Mód. 8)"))
    if lin:
        D.tab("cab3", lin, cab=["Grandeza", "Antes", "Depois (previsto)", "Limite"], pesos=[2.2, 1, 1.2, 1.8])
    _c0 = next((c_ for c_ in ((res.get("estudo_hf") or {}).get("casos") or []) if c_.get("id") == "R"), None)
    if ahf and _c0 and _c0.get("sem") and _c0.get("com"):     # v1.64.0: o resultado da simulação aparece, com o que ele significa
        D.p(f"Na simulação no domínio do tempo (ATP), com o filtro seguindo a referência sem atraso de medição, a distorção de "
            f"tensão na barra vai de {n(_c0['sem']['THDv_%'], 1)} % para {n(_c0['com']['THDv_%'], 1)} % e a de corrente da rede de "
            f"{n(_c0['sem']['THDi_rede_%'], 1)} % para {n(_c0['com']['THDi_rede_%'], 1)} %. Esse é o limite superior de desempenho; "
            "os valores da tabela acima usam a distorção residual típica declarada pelo fabricante e são os adotados como previsão.")
    premissa = "PREMISSA" in str(cg.get("origem", "")) or bool(P.get("medicoes_existentes"))
    D.nota(("Pré-dimensionamento da Electric com o espectro típico da carga de projeto (PREMISSA) e simulação no domínio do "
            "tempo (ATP); confirmado pela campanha de medição e nova simulação (seção 3.3). " if premissa else
            "Valores do estudo da Electric (espectro da carga e simulação no domínio do tempo – ATP). ")
           + "O residual depois do filtro é o típico do fabricante; a garantia de desempenho vale nas condições da seção 6.")
    sec = 2
    me = P.get("medicoes_existentes") or {}
    if me:
        D.h2(f"3.{sec}   Medições existentes – não utilizadas")
        sec += 1
        if me.get("intro"):
            D.p(me["intro"])
        if me.get("erros"):
            D.tab("cab3", [(str(k + 1), e["constatacao"], e["motivo"]) for k, e in enumerate(me["erros"])],
                  cab=["Nº", "Constatação nos relatórios", "Por que não pode ser usada"], pesos=[0.4, 3.2, 3.4])
        if me.get("nao_medido"):
            D.sub("O que não foi medido nem consta nos relatórios")
            D.li(me["nao_medido"])
        if me.get("conclusao"):
            D.quadro("CONCLUSÃO", [me["conclusao"]], "defin")
    if camp:
        _campanha(D, camp, sec, esc, mod, ped)
        sec += 1
    D.h2(f"3.{sec}   Solução ofertada (pré-dimensionamento)" if camp else f"3.{sec}   Solução ofertada")
    sec += 1
    tc = pn["tc"]
    sol = [("Equipamento", f"{equip} – {ped.fabricante.title()} {mod['modelo']} ({mod.get('tecnologia', '')})"),
           ("Quantidade", f"{esc['n']} módulos × {n(mod['corrente_a'])} A = {n(esc['I_total'])} A"
                          + (f" ({esc['n_necessario']} necessários + {esc['n_reserva']} reserva)" if esc.get("n_reserva") else "")),
           ("Tensão / ligação", f"{n(ped.tensao_v)} V, {n(ped.freq_hz)} Hz, {ped.fios}"),
           ("Painel", f"{n_pain} × {n(pn['dim_mm']['largura'])} × {n(pn['dim_mm']['profundidade'])} × "
                      f"{n(pn['dim_mm']['altura'])} mm (L × P × A), {pn['ip']}, montado e ensaiado conforme ABNT NBR IEC 61439"
                      + grupos),
           ("Proteção", f"disjuntor geral {n(pn['protecao']['geral']['In'])} A, Icu ≥ {n(pn['protecao']['geral']['Icu_ka'])} kA"
                        + (" por gabinete" if pn["protecao"]["geral"].get("por_gabinete") else "")),
           ("Alimentação", f"{n_alim} alimentador{'es' if n_alim > 1 else ''} a partir de "
                           + (f"disjuntor{'es' if n_alim > 1 else ''} reserva de {n(ped.disj_reserva_a)} A do QGBT"
                              if getattr(ped, "disj_reserva_a", 0) else "disjuntor do QGBT")),
           ("TC", f"{tc['qtd']} × {tc['relacao']} classe {tc['classe']}, {tc['tipo']}, {tc['posicao_txt']}"),
           ("Perdas", f"{n(perdas_kw, 1)} kW a plena carga (calor dissipado na sala)")]
    tr_ = conf.get("Tempo de resposta × requisito do cliente")
    if tr_:
        sol.append(("Tempo de resposta", tr_.split(" (")[0].replace("catálogo: ", "") + " (catálogo do fabricante)"))
    if getattr(ped, "supervisorio", ""):
        from .doc_ativo import _medidor_sup
        sol.append(("Medição e supervisão", _medidor_sup(ped.supervisorio)))
    D.kv(sol, [1, 3.2])
    if figs.get("bim_iso") and os.path.isfile(figs["bim_iso"]):
        D.h2(f"3.{sec}   Instalação no local")
        D.p("Posição do painel, rotas dos alimentadores e dos cabos dos TCs conforme o levantamento de campo; o projeto "
            "executivo detalha a instalação e é submetido à aprovação do cliente antes da montagem.")
        D.figura(figs["bim_iso"], 16.5, "Modelo 3D da instalação (estudo Electric). Rotas e comprimentos finais "
                                        "confirmados na vistoria e no projeto executivo.")
    cond_proj = P.get("condicoes_tecnicas") or []
    if cond_proj:
        D.quadro("IMPORTANTE", cond_proj)

    # --- 4. escopo
    D.h1("4.   Escopo de fornecimento")
    itens = P.get("itens") or ([
        ("1", "Mobilização, desmobilização e credenciamento da equipe"),
        ("2", "Estudo de qualidade de energia: análise das medições existentes, campanha de medição classe A "
              "(IEC 61000-4-30) e confirmação do dimensionamento"),
        ("3", "Projeto executivo de instalação, com ART de projeto"),
        ("4", f"Fornecimento do{'s' if n_pain > 1 else ''} painel{'is' if n_pain > 1 else ''} {sig} montado"
              f"{'s' if n_pain > 1 else ''} e ensaiado{'s' if n_pain > 1 else ''} (ABNT NBR IEC 61439), com módulos, "
              "proteção, TCs e documentação"),
        ("5", "Materiais de instalação: cabos, leitos, eletrodutos, terminais e adequações correlatas"),
        ("6", "Instalação e montagem (mão de obra), com ART de execução"),
        ("7", "Sistema de leitura e aferição: medidor classe A, comunicação e integração ao supervisório"),
        ("8", "Comissionamento, testes de aceitação e relatório antes × depois"),
        ("9", "Treinamento técnico de operação e manutenção"),
        ("10", "Data book: estudo, projeto, relatórios, manuais, catálogos, certificados, ART e lista de peças de reposição"),
        ("11", f"Relatórios {getattr(ped, 'relatorios_garantia', '') or 'periódicos'} de funcionamento durante a garantia"),
    ] if getattr(ped, "turnkey", False) else [
        ("1", f"Painel {sig} montado e ensaiado (ABNT NBR IEC 61439), com módulos, proteção, TCs e documentação"),
        ("2", "Parametrização, comissionamento e treinamento da operação"),
        ("3", "Medição de qualidade de energia antes × depois, com relatório")])
    itens = [i if isinstance(i, dict) else dict(item=i[0], descricao=i[1]) for i in itens]
    D.tab("cab2", [(i["item"], i["descricao"]) for i in itens], cab=["Item", "Descrição"], pesos=[0.5, 5])
    D.h2("4.1   Equipe técnica")
    D.tab("cab3", [("Engenheiro eletricista – responsável técnico", "Registro no CREA; ART de projeto e de execução",
                    "Estudo, projeto executivo, coordenação, comissionamento e relatórios"),
                   ("Técnico em eletrotécnica", "NR-10 Básico e SEP, NR-35",
                    "Medições, montagem, testes e apoio ao comissionamento"),
                   ("Equipe de montagem", "NR-10 Básico e SEP, NR-35", "Instalação do painel, dos cabos e dos TCs")],
          cab=["Função", "Habilitação", "Atuação"], pesos=[1.7, 1.5, 3])

    # --- 5. cronograma
    D.h1("5.   Cronograma")
    et = P.get("etapas") or [
        ("ETAPA 1", "Mobilização", "Credenciamento, documentação de SST e plano de trabalho", "Até 10 dias"),
        ("ETAPA 2", "Estudo e projeto", "Medição classe A, revisão do dimensionamento e projeto executivo", "Aprovação do cliente"),
        ("ETAPA 3", "Fornecimento", "Importação dos módulos, montagem e ensaio do painel", "Após aprovação do projeto"),
        ("ETAPA 4", "Instalação", "Montagem, ligação na janela do cliente e comissionamento", "Recebimento provisório"),
        ("ETAPA 5", "Aceite e garantia", "Treinamento, data book e relatórios de funcionamento", f"{gar} meses")]
    t = copy.deepcopy(D.T["etapas"])
    for tc_, v in zip(t.find(qn("w:tr")).findall(qn("w:tc")), et):
        _cel(tc_, list(v))
    D.add(t)
    D.vazio()
    if prazo:
        D.p(f"Prazo total: {prazo} dias corridos contados a partir da mobilização, incluindo o estudo, o projeto executivo, o "
            "fornecimento, a instalação e o comissionamento. O cronograma físico detalhado é entregue na mobilização.")
    if P.get("cronograma_notas"):
        D.quadro("IMPORTANTE", P["cronograma_notas"])

    # --- 6. premissas e exclusões
    D.h1("6.   Premissas e exclusões")
    D.h2("6.1   Cabe ao cliente")
    D.li(P.get("cabe_cliente") or [
        "Emitir o pedido de compra correspondente ao escopo ofertado;",
        "Fornecer a documentação técnica existente (unifilares, plantas, dados dos equipamentos) e o acesso às instalações;",
        "Programar os desligamentos necessários"
        + (f" na janela informada ({ped.janela_intervencao})" if getattr(ped, "janela_intervencao", "") else "")
        + ", com acompanhamento da equipe do cliente;",
        "Manter a sala do filtro nas condições ambientais da seção 6.3."])
    D.h2("6.2   Não incluso na proposta")
    D.li(P.get("nao_incluso") or ["Obras civis não descritas no escopo;", "Climatização da sala;",
                                  "Seguro garantia e outros seguros não citados nesta proposta."])
    D.h2("6.3   Condições para a garantia de desempenho")
    cond = []
    if tm:
        cond.append(f"Ar na entrada dos módulos até {n(tm['T_ar_max_proj'])} °C (estudo térmico com "
                    f"{tm['n_sim']} módulos a {n(tm['carga_proj'])} % da nominal); acima disso o módulo reduz a corrente "
                    "ou desarma por proteção própria;")
    cond += ["Ar sem pó condutivo e sem condensação, com limpeza periódica dos filtros de ar;",
             "Banco de capacitores na mesma barra somente dessintonizado (com reator);"]
    cond += P.get("condicoes_garantia") or []
    D.li(cond)
    if ahf:
        D.h2("6.4   Consumo de energia")
        D.p("O filtro ativo não reduz o consumo de energia e esta proposta não garante redução de consumo. Ele reduz as "
            "correntes harmônicas e parte das perdas que elas causam no transformador e nos cabos, mas tem perdas próprias "
            f"(até {n(perdas_kw, 1)} kW a plena carga, conforme o fabricante); o balanço tende a ser nulo ou de leve aumento. "
            "O sistema de leitura e aferição registra o consumo antes e depois para a verificação do cliente.")

    # --- 7. comercial
    D.quebra()
    D.h1("7.   Proposta comercial")
    linhas = [(i["item"], i["descricao"], i.get("und", "vb"), str(i.get("qtd", 1)), "R$ ______") for i in itens]
    for o in P.get("opcionais") or []:
        linhas.append(("Opc.", o["descricao"], o.get("und", "cj"), str(o.get("qtd", 1)), "R$ ______"))
    linhas.append(("", "Total (sem os itens opcionais)", "", "", "R$ ______"))
    D.tab("preco", linhas, cab=["ITEM", "DESCRIÇÃO", "UND", "QTD", "PREÇO TOTAL (R$)"],
          del_cols=[1, 2, 7], pesos=[0.6, 6, 0.7, 0.6, 1.6])
    for o in P.get("opcionais") or []:
        if o.get("obs"):
            D.nota(o["obs"])
    if P.get("marcos"):
        D.sub("Marcos de medição e pagamento")
        D.tab("cab3", [(m["marco"], m["evento"], m.get("pct", "")) for m in P["marcos"]],
              cab=["Marco", "Evento", "% dos itens"], pesos=[0.6, 5, 1.2])
    D.sub("Condições comerciais")
    D.tab("cond", [("Pagamento", P.get("pagamento") or "A definir."),
                   ("Composição do preço", "Inclui mão de obra, materiais, equipamentos, deslocamentos, hospedagem, "
                                           "alimentação, impostos e taxas."),
                   ("Garantia", f"{gar} meses a partir do Termo de Aceite: equipamento, instalação e desempenho harmônico "
                                "(não inclui redução de consumo)."),
                   ("Seguros", P.get("seguros") or "Não incluídos."),
                   ("Atraso", "Correção e compensação financeira de 3% a.m., pro rata die."),
                   ("Alterações", "A alteração do cronograma e dos prazos apresentados e/ou acordados implicará despesas "
                                  "adicionais, que serão de responsabilidade do CONTRATANTE."),
                   ("Validade da proposta", f"{val} dias")], n_cab=0)

    # --- 8/9 cadastro e aceite (do modelo)
    return _fim(D, 8, cli, pasta, f"{num} - {cli} - Proposta Tecnica e Comercial {sig} - Rev.{rev}.docx"
                if P.get("numero") else f"Proposta_Tecnica_Comercial_{cod}.docx")


# ---------------------------------------------------------------- conteúdo: banco dessintonizado / filtro sintonizado
def gerar_banco(ped, res, pasta, cod, cat=None, inds=None, n_banco=1):
    """Proposta do banco dessintonizado (módulos) ou do filtro sintonizado (painel FHSBT) no layout novo. Preços em branco.
    Devolve o caminho do .docx ou None (sem modelo)."""
    arq_mod = modelo()
    if not arq_mod:
        return None
    from . import banco as B
    from .doc_banco import _cap_txt
    P = dict(getattr(ped, "proposta", None) or {})
    sint = ped.tipo == "sintonizado"
    E = res["estagios"]
    grupos = B.reatores_distintos(res)
    D = _Doc(arq_mod)
    cli = ped.cliente or "Cliente"
    cli_nome = P.get("cliente_nome") or cli
    num, rev, val = _cab(P, cli)
    val = int(P.get("validade_dias", 15) or 15)
    P.setdefault("validade_dias", val)
    q = res["Q_total_kvar"]
    if sint:
        hs = "/".join(f"{h:g}ª" for h in sorted(set(ped.ordens)))
        titulo, sig = "Filtro de Harmônicas Sintonizado", "FHSBT"
        sub2 = f"{n(q)} kvar / {n(ped.tensao_v)} V – {hs} harmônica"
    else:
        fd = E[0]["p_pct"]
        titulo, sig = "Banco de Capacitores Dessintonizado", "BCD"
        sub2 = f"{n(q)} kvar / {n(ped.tensao_v)} V – FD {n(fd, 2)} %"
    _capa(D, P, cli_nome, titulo, sub2, 0, f"{num} – Rev. {rev}  ·  Proposta Técnica e Comercial – {titulo} |  {cli}")
    pn = B.painel(ped, res) if sint else None
    gar = int(P.get("garantia_meses", 12) or 12)
    n_est = sum(len(g) for g in grupos)
    est_txt = " + ".join(f"{len(g)} × {n(E[g[0]]['Q_alvo'])} kvar" for g in grupos)

    # 1. resumo
    D.h1("1.   Resumo da proposta")
    D.p(f"A Electric apresenta à {cli} sua proposta técnica e comercial para o fornecimento de "
        + (f"filtro de harmônicas sintonizado na {hs} harmônica, em painel, para correção do fator de potência e absorção das "
           "correntes harmônicas da carga." if sint else
           f"módulos de banco de capacitores dessintonizado (fator de dessintonia {n(fd, 2)} %), para correção do fator de "
           "potência sem ressonância com o sistema.")
        + " Os principais pontos estão resumidos abaixo e detalhados nas seções seguintes.")
    kv = [("Objeto", f"{titulo} – {n(q)} kvar efetivos em {n(ped.tensao_v)} V / {n(ped.freq_hz)} Hz, {est_txt}"
                     + (f" ({n_banco} bancos iguais)" if n_banco > 1 else ""))]
    if ped.projeto:
        kv.append(("Referência", ped.projeto))
    if P.get("local") or getattr(ped, "barra_ligacao", ""):
        kv.append(("Local", P.get("local") or ped.barra_ligacao))
    if res.get("thd"):
        _eq = "o filtro" if sint else "o banco"
        kv.append(("Resultado previsto", f"distorção de tensão na barra de {n(res['thd']['sem'], 2)} % sem {_eq} para "
                                         f"{n(res['thd']['com'], 2)} % com {_eq} (estudo Electric)"))
    kv.append(("Garantia", f"{gar} meses"))
    D.kv(kv, [1, 3.2])
    _sobre(D, 2)

    # 3. solução
    D.h1("3.   Solução")
    D.h2("3.1   Como funciona")
    if sint:
        D.p("O filtro sintonizado tem a frequência de ressonância próxima da harmônica perturbadora e absorve grande parte da "
            "corrente dessa harmônica. Cada estágio também corrige o fator de potência, ao mesmo tempo que filtra.")
    else:
        D.p("O reator em série com os capacitores desloca a ressonância do banco para baixo da 5ª harmônica. Assim o banco não "
            "entra em ressonância com o sistema, não amplifica as harmônicas existentes e os capacitores não sobrecarregam. "
            "Dependendo do fator de dessintonia e da impedância do sistema, parte das harmônicas também é absorvida.")
        D.li(["Evita ressonância com o sistema;", "Reduz a distorção harmônica do sistema;", "Aumenta a vida útil do capacitor;",
              "Diminui o desgaste dos componentes de manobra;", "Funciona com o controlador automático existente."])
    D.h2("3.2   Dados de entrada do estudo")
    hv = getattr(ped, "harm_tensao_pct", {}) or {}
    ent = [("Rede", f"{n(ped.tensao_v)} V / {n(ped.freq_hz)} Hz; transformador de {f'{ped.trafo_n} × ' if ped.trafo_n > 1 else ''}{n(ped.trafo_un_kva)} kVA, Z = {n(ped.trafo_z_pct, 1)} %"),
           ("Harmônicas de tensão consideradas", "; ".join(f"h{h}: {n(v, 1)} %" for h, v in sorted(hv.items())) or "—")]
    if sint:
        ent.append(("Distorção de corrente da carga (DHTi)", f"{n(ped.dhti_carga_pct, 1)} %"))
    ent.append(("Origem dos dados", P.get("origem_dados") or "Dados informados pelo cliente (e-mail e anexos)"))
    D.kv(ent, [1, 3.2])
    D.h2("3.3   Solução ofertada")
    if sint:
        sol = [("TAG", "FHSBT#1"), ("Potência efetiva", f"{n(q)} kvar em {n(ped.tensao_v)} V"),
               ("Harmônica(s) sintonizada(s)", hs), ("Estágios", est_txt),
               ("Equipamento", "Filtro sintonizado com reatores de núcleo de ferro"
                               + (" (3 monofásicos de 2 colunas por ramo)" if ped.monofasico else " (trifásicos)")),
               ("Proteção geral", "Chave seccionadora-fusível geral"),
               ("Painel", "{} × {} × {} mm (A × L × P, orientativo)".format(*pn["dim"]))]
        D.kv(sol, [1, 3.2])
        D.sub("Componentes")
        D.li([("Reatores monofásicos de 2 colunas (3 por ramo)" if ped.monofasico else "Reatores trifásicos")
              + f", núcleo de ferro, classe {ped.classe}, isolação 1 kV;",
              f"Capacitores {B.texto_capacitor(ped)}, especiais para filtros, tensão nominal de {E[0]['U_cap_nom']} V;",
              "Contatoras de manobra dimensionadas para a corrente efetiva e a distorção prevista;",
              "Chave desconectora tripolar com base NH e fusíveis para a proteção de cada estágio;",
              "Chave seccionadora-fusível geral, botoeira de 3 posições e controlador automático;",
              "Multimedidores por estágio, CLP, comando e ventilação."])
    lin = []
    for g in grupos:
        e = E[g[0]]
        lin.append((e.get("codigo") or "—", f"{len(g) * n_banco}", f"{n(e['Q_alvo'])} kvar ({n(e['Q_kvar'], 1)} calc.)",
                    _cap_txt(e), f"{n(e['p_pct'], 2)} % / {n(e['nr'], 2)} ({e['f_sintonia']:.0f} Hz)",
                    f"{e['L_uH']:.0f} µH / {e['requisitos']['In']:.0f} A"))
    D.tab("cab3", lin, cab=["Código", "Qtd", "Potência efetiva", "Capacitor", "Sintonia (p / Nr)", "Reator"],
          pesos=[1.6, 0.6, 1.6, 1.8, 1.6, 1.4])
    D.quadro("IMPORTANTE", P.get("condicoes_tecnicas") or [
        "O dimensionamento usa os dados de rede da seção 3.2. Outro transformador, outra carga ou outros capacitores na mesma "
        "barra mudam a ressonância e exigem revisão do estudo.",
        "Na mesma barra, só bancos dessintonizados (com reator); capacitores sem reator podem entrar em ressonância com "
        + ("o filtro." if sint else "o banco."),
        f"Ambiente até {n(ped.amb_c)} °C, abrigado, sem pó condutivo."])
    _inst = res.get("instalacao") or {}
    from . import instalacao_local as _IL
    _eqi = _IL.equipamento_banco(ped, res, pn or B.painel(ped, res))
    tem_inst = _sec_instalacao(D, "3.4", pasta, cod, ped, [
        ("Alimentador QGBT → painel", _eqi["cabo"]["texto"]
         + (f"; ≈ {n(_inst['L_alimentador_m'], 1)} m por condutor" if _inst.get("L_alimentador_m") else "")),
        ("Disjuntor de saída no QGBT", f"≥ {_eqi['disjuntor']['In']} A, Icu ≥ {_eqi['disjuntor']['Icu_kA']} kA (reserva a confirmar)"),
        ("TC do controlador", "na fase de referência do QGBT, a montante das cargas; cabo 2 × 2,5 mm² em eletroduto de aço"),
        ("Afastamentos", _IL.texto_afastamentos(porta_tras=True, ar=_eqi["ar"]))])

    # 4. escopo
    D.h1("4.   Escopo de fornecimento")
    if sint:
        itens = [dict(item="1", descricao=f"Painel do filtro sintonizado FHSBT de {n(q)} kvar / {n(ped.tensao_v)} V, montado e "
                                          "ensaiado (ABNT NBR IEC 61439), com reatores, capacitores, manobra, proteção e "
                                          "controle", und="cj", qtd=n_banco),
                 dict(item="2", descricao="Medição de qualidade de energia após a entrada em operação, com relatório",
                      und="vb", qtd=1),
                 dict(item="3", descricao="Termografia do filtro em operação", und="vb", qtd=1)]
    else:
        itens = [dict(item=str(k + 1), descricao=f"Módulo de banco dessintonizado {n(E[g[0]]['Q_alvo'])} kvar / "
                                                 f"{n(ped.tensao_v)} V, FD {n(E[g[0]]['p_pct'], 2)} % – código "
                                                 f"{E[g[0]].get('codigo') or '—'}", und="pç", qtd=len(g) * n_banco)
                 for k, g in enumerate(grupos)]
    itens = P.get("itens") or itens
    D.tab("cab2", [(i["item"], i["descricao"]) for i in itens], cab=["Item", "Descrição"], pesos=[0.5, 5])

    # 5. cronograma
    _cronograma(D, 5, P.get("etapas") or [
        ("ETAPA 1", "Pedido e projeto", "Confirmação dos dados de rede, projeto executivo e aprovação", "Até 10 dias"),
        ("ETAPA 2", "Fabricação", ("Reatores, montagem e ensaio do painel" if sint else "Reatores e montagem dos módulos"),
         P.get("prazo") or ("120 a 150 dias" if sint else "45 a 60 dias")),
        ("ETAPA 3", "Entrega", "Transporte até o local", "A combinar"),
        ("ETAPA 4", "Instalação", "Posicionamento, cabos, TC e ensaios (opcional – RFQ de instalação)" if tem_inst
         else "Pela contratada do cliente", "Janela do cliente"),
        ("ETAPA 5", "Comissionamento", "Parametrização do controlador, energização e medição", f"Garantia {gar} meses")],
        P.get("cronograma_notas"))

    # 6. premissas
    D.h1("6.   Premissas e exclusões")
    D.h2("6.1   Cabe ao cliente")
    D.li(P.get("cabe_cliente") or ["Emitir o pedido de compra correspondente ao escopo ofertado;",
                                   "Confirmar os dados de rede e de carga usados no estudo (seção 3.2);",
                                   "Instalação, cabos de alimentação e proteção a montante, se não incluídos;",
                                   "Programar o desligamento para a ligação."])
    D.h2("6.2   Não incluso na proposta")
    D.li(P.get("nao_incluso") or ["Instalação e ligação em campo, salvo se contratada como opcional;", "Frete, salvo se indicado;",
                                  "Obras civis e adequações do quadro existente."])

    # 7. comercial
    D.quebra()
    D.h1("7.   Proposta comercial")
    linhas = [(i["item"], i["descricao"], i.get("und", "pç"), str(i.get("qtd", 1)), "R$ ______", "R$ ______") for i in itens]
    _opc = P.get("opcionais")
    if _opc is None and tem_inst:
        _opc = [dict(descricao="Instalação no local: posicionamento, alimentador QGBT → painel com PE, TC do controlador, "
                               "ensaios e documentação (seção 3.4)", und="vb", qtd=1)]
    for o in _opc or []:
        linhas.append(("Opc.", o["descricao"], o.get("und", "cj"), str(o.get("qtd", 1)), "R$ ______", "R$ ______"))
    linhas.append(("", "Total", "", "", "", "R$ ______"))
    D.tab("preco", linhas, cab=["ITEM", "DESCRIÇÃO", "UND", "QTD", "PREÇO UNIT. (R$)", "PREÇO TOTAL (R$)"],
          del_cols=[1, 2], pesos=[0.6, 5.2, 0.7, 0.6, 1.4, 1.5])
    D.sub("Condições comerciais")
    D.tab("cond", [("Prazo de entrega", P.get("prazo") or ("A definir (referência: 120 a 150 dias para painéis)" if sint else
                                                           "A definir (referência: 45 a 60 dias para módulos)")),
                   ("Pagamento", P.get("pagamento") or "A definir."),
                   ("Frete", P.get("frete") or "A definir."),
                   ("Garantia", f"{gar} meses contra defeitos de fabricação e de funcionamento."),
                   ("Atraso", "Correção e compensação financeira de 3% a.m., pro rata die."),
                   ("Validade da proposta", f"{val} dias")], n_cab=0)
    return _fim(D, 8, cli, pasta, _nome_arq(P, cli, sig, f"Proposta_Tecnica_Comercial_{cod}.docx"))


# ---------------------------------------------------------------- conteúdo: filtro senoidal (saída de inversor)
def gerar_senoidal(proj, arr, orc, cat, pasta):
    """Proposta do filtro senoidal no layout novo, com os preços do orçamento da plataforma (como a proposta antiga).
    Devolve o caminho do .docx ou None (sem modelo)."""
    arq_mod = modelo()
    if not arq_mod:
        return None
    from . import documentos as DC
    ped = proj.pedido
    P = dict(ped.get("proposta") or {})
    com = cat["comercial"]
    D = _Doc(arq_mod)
    cli = ped["cliente"] or "Cliente"
    cli_nome = P.get("cliente_nome") or cli
    P.setdefault("ac", ped.get("contato") or "")
    P.setdefault("validade_dias", com.get("validade_dias", 30))
    num, rev, val = _cab(P, cli)
    titulo = f"Filtro Senoidal {proj.topologia}"
    sub2 = f"{ped['corrente_a']:g} A / {ped['tensao_v']:g} V – saída de inversor de frequência"
    _capa(D, P, cli_nome, titulo, sub2, 2, f"{num} – Rev. {rev}  ·  Proposta Técnica e Comercial – {titulo} |  {cli}")
    obs, formas, fim_txt = DC.observacoes_proposta(proj, arr, orc, cat)
    rs = lambda v: "R$ " + n(v, 2)

    # 1. resumo
    D.h1("1.   Resumo da proposta")
    D.p(f"A Electric agradece a consulta e apresenta à {cli} sua proposta para o fornecimento de filtro senoidal "
        f"{proj.topologia}, projetado e simulado especificamente para a aplicação informada"
        + (f" ({ped['referencia']})" if ped.get("referencia") else "") + ".")
    kv = [("Objeto", DC.descricao_fornecimento(proj, arr)), ("Quantidade", f"{orc.quantidade} pç")]
    if ped.get("inversor"):
        kv.append(("Inversor", ped["inversor"] + (f" – {ped['inversor_corrente_a']:g} A" if ped.get("inversor_corrente_a") else "")))
    if ped.get("motor_corrente_a") or ped.get("motor_cv"):
        kv.append(("Motor", ", ".join(x for x in (f"{ped['motor_cv']:g} cv" if ped.get("motor_cv") else "",
                                                  f"{ped['motor_corrente_a']:g} A" if ped.get("motor_corrente_a") else "") if x)))
    kv.append(("Frequência de chaveamento", f"{proj.fs_hz / 1000:g} kHz fixa no inversor (seção 3.2)"))
    kv.append(("Prazo de entrega", com["prazo_entrega"]))
    D.kv(kv, [1, 3.2])
    _sobre(D, 2)

    # 3. técnico
    D.h1("3.   Solução")
    D.h2("3.1   Características técnicas garantidas")
    D.tab("cab3", [tuple(pt(c) for c in r) for r in DC.linhas_garantidas(proj, arr, cat)], cab=["Requisito do cliente", "Solicitado", "Ofertado (simulado)"],
          pesos=[2.2, 1.6, 3.6])
    D.h2("3.2   Condições de aplicação")
    D.quadro("IMPORTANTE", [pt(x) for x in obs + [fim_txt]])
    D.h2("3.3   Documentos que acompanham a proposta")
    D.li(["Folha de dados técnica do filtro;", "Memorial de cálculo e relatório de simulação;",
          "Desenho dimensional e diagrama elétrico;", "Relatório de ensaios de rotina, emitido na entrega de cada unidade."])
    tem_inst = False
    if getattr(proj, "forma", "caixa") != "aberto":
        from . import instalacao_local as _IL
        _eqs = _IL.equipamento_senoidal(proj, arr)
        tem_inst = _sec_instalacao(D, "3.4", pasta, DC.proj_codigo(proj), ped, [
            ("Posição", "o mais perto possível do inversor; o cabo longo fica entre o filtro e o motor"),
            ("Cabos", _eqs["cabos"][0]["texto"] + (f"; filtro → motor ≈ {n(_eqs['cabo_motor_m'])} m (o do estudo)"
                                                   if _eqs["cabo_motor_m"] else "")),
            ("PTC do indutor", "cabo 2 × 1,5 mm² até a entrada de termistor do inversor, separado da força"),
            ("Afastamentos", _IL.texto_afastamentos(porta_tras=False, ar="porta_tras", modulos=False))], origem="painel do inversor")

    # 4. cronograma
    _cronograma(D, 4, P.get("etapas") or [
        ("ETAPA 1", "Pedido", "Confirmação da aplicação (inversor, cabo e motor) e aprovação dos desenhos", "Até 5 dias"),
        ("ETAPA 2", "Fabricação", "Indutor, montagem e ensaios de rotina", com["prazo_entrega"]),
        ("ETAPA 3", "Entrega", "FOB Porto Alegre/RS (CIF sob consulta)", "A combinar"),
        ("ETAPA 4", "Instalação", "Caixa, cabos e PTC (opcional – RFQ de instalação)" if tem_inst else "No painel do cliente",
         "Janela do cliente"),
        ("ETAPA 5", "Partida", "Inversor com fs fixa; medição no motor no comissionamento", com["garantia"])],
        P.get("cronograma_notas"))

    # 5. comercial
    D.quebra()
    D.h1("5.   Proposta comercial")
    linhas = [("01", DC.descricao_fornecimento(proj, arr), "pç", str(orc.quantidade), rs(orc.preco_unit), rs(orc.preco_total))]
    if formas:
        if formas["aberto"]:
            linhas.append(("Opc.", f"Opção: em caixa metálica própria {formas['caixa']}, com ventilação", "pç",
                           str(orc.quantidade), rs(formas["caixa_preco"]), rs(formas["caixa_preco"] * orc.quantidade)))
        else:
            linhas.append(("Opc.", f"Opção: aberto (IP00) em base de montagem {formas['base']}, para o painel do cliente",
                           "pç", str(orc.quantidade), rs(formas["aberto_preco"]), rs(formas["aberto_preco"] * orc.quantidade)))
    if tem_inst:
        linhas.append(("Opc.", "Instalação no local: posicionamento da caixa, cabos inversor → filtro → motor com PE, PTC, ensaios "
                               "e documentação (seção 3.4)", "vb", "1", "a cotar", "a cotar"))
    D.tab("preco", linhas, cab=["ITEM", "DESCRIÇÃO", "UND", "QTD", "PREÇO UNIT. (R$)", "PREÇO TOTAL (R$)"],
          del_cols=[1, 2], pesos=[0.6, 5.2, 0.6, 0.6, 1.5, 1.5])
    if formas:
        D.nota(f"Na forma aberta, o painel do cliente deve dissipar ≈ {n(formas['perda_w'])} W e dar a proteção contra contato "
               "(guia de instalação anexo).")
    D.sub("Condições comerciais")
    D.tab("cond", [("Preço", "Valores unitários com impostos inclusos (ICMS, PIS, COFINS)"),
                   ("NCM", f"{com['ncm_sugerido']} (indutores – confirmar)"),
                   ("ICMS", f"{n(com['impostos']['icms_interestadual_pct'], 0)} % (RS → {ped['cidade_uf'][-2:] or 'UF'})"),
                   ("IPI", f"{n(com['impostos']['ipi_pct'], 0)} %"),
                   ("Frete", "FOB – Porto Alegre/RS (CIF sob consulta)"),
                   ("Prazo de entrega", com["prazo_entrega"]),
                   ("Pagamento", com["pagamento"]),
                   ("Garantia", com["garantia"] + " contra defeitos de fabricação"),
                   ("Validade da proposta", f"{val} dias")], n_cab=0)
    return _fim(D, 6, cli, pasta, _nome_arq(P, cli, "FSEN", f"{DC.proj_codigo(proj)}_Proposta_Comercial.docx"))
