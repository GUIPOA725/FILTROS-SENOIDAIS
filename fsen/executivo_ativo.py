"""v1.53.2 (REQ-PNL-035) – PROJETO EXECUTIVO DE MONTAGEM do painel do filtro ativo (AHF/SVG em rack).

Pedido do engenheiro (24/12/2026): "Precisamos de um detalhamento minucioso para a montagem do painel com os módulos comunicação
força terra painel equipamentos DJ barras terminais, com desenhos reais detalhados" + "Usa como ideia do stoll, mas o seu precisa
ser melhor, no do stoll o pessoal da montagem na época ficou com muitas dúvidas".

Tudo sai do MESMO modelo do 3D/2D (painel3d_ativo.modelo / geo_barramento) e da MESMA lista DE/PARA do esquema (ativo_qet) – nada
é desenhado ou contado à parte. O que o fabricante dos módulos não publicou fica marcado PREMISSA, e o que depende de componente
que a montadora escolhe (terminal do disjuntor, linha do gabinete) vira PONTO DE ESPERA (H) com os requisitos que ele tem de cumprir.

Saídas (pasta da montadora): Projeto_Executivo_Montagem_<cod>.pdf (folhas próprias + desenhos anexados com índice único) e
Executivo_Listas_<cod>.xlsx (corte de barras, furação, suportes, cabos, fiação, aterramento, material) para a oficina.
"""
import datetime as _dt
import math
import os

from . import painel3d_ativo as P3A

FOLGA_CABO_MM = 150          # sobra de corte por cabo de força (preparo das 2 pontas + acomodação) – PREMISSA de oficina
PASSO_CORTE_MM = 10          # comprimentos de corte arredondados para cima a cada 10 mm
TORQUE_M10_NM = 40           # DIN 43673 (já usado na folha do barramento): uniões barra × terminal M10 classe 8.8
FURO_M10 = 11.0              # ISO 273 série média (furo de passagem M10)
from .ativo_eletrico import FERRAGEM_DERIV_MM, TORQUE_DERIV_NM, DIST_ISOL_MM
PINO = ("pino roscado M8 × 25 prensado de cabeça embutida (autocravante, aço inox endurecido série 400 ou aço temperado zincado "
        "próprio para autocravar – torque máximo de catálogo ≥ 25 N·m)")
BORDA_MIN_MM = 22            # centro do furo ≥ 2 × Ø furo da ponta da barra (mesma regra do geo_barramento)


def _v(x, n=0):
    return f"{float(x):.{n}f}".replace(".", ",")


def _corte(L):
    return int(math.ceil(float(L) / PASSO_CORTE_MM) * PASSO_CORTE_MM)


# ----------------------------------------------------------------------------------------------------------- dados
def dados(ped, res, pn, cod, versao=""):
    """Reúne o que as folhas usam: geometria das barras, derivações, suportes, cabos com comprimento real da rota do 3D,
    fiação DE/PARA do esquema, aterramento, torques e a lista de material."""
    from . import painel_ativo as PA
    from .eplan import ativo_qet as AQ, etiquetas as ET
    PA.sincronizar_calculo(pn, res)                    # v1.54.0 (banca H11): barra e cabo escolhidos pelo cálculo
    m = P3A.modelo(ped, res, pn)
    geo = P3A.geo_barramento(ped, pn) or {}
    calc = res.get("eletrico") or {}
    mt = PA.montagem_fab(ped)
    esc = res["escolha"]
    md = esc["modulo"]
    sic = str(md.get("tecnologia") or "").upper() == "SIC"
    lin = []
    try:
        P = AQ.dispositivos(ped, res, pn, calc, cod, versao)
        Q = AQ.construir(ped, res, pn, calc, cod, versao, P)
        lin = AQ._fios_com(ET.de_para(Q), calc.get("gabinetes") or [], bool(md.get("tc_so_mestre")), mt.get("bornes_modulo") or {})
    except Exception:                                    # noqa: BLE001 – sem esquema: o executivo sai só com a parte física
        lin = []
    fio_de = {l["de"]: l for l in lin}
    # ---- barras (um registro por barra vertical) e furos
    nome_lado = {"E": "esquerdo (-Q01)", "D": "direito (-Q02)"} if any(c.get("alim2") for c in pn.get("colunas") or []) else {"E": "", "D": ""}
    barras = []
    for b in geo.get("barras", []):
        bid = f"B-{b['lado']}-{b['fase']}"
        furos = []
        ds = sorted((d for d in geo.get("derivs", []) if d["col"] == b["col"] and d["lado"] == b["lado"] and d["fase"] == b["fase"]),
                    key=lambda d: -d["z"])
        for k, d in enumerate(ds, start=1):
            tag = PA.tag_modulo(pn, d["im"])
            furos.append(dict(id=f"{bid}-{k:02d}", z=d["z"] - b["z_lo"], z_abs=d["z"], uso=f"derivação {tag} {b['fase']}",
                              face=f"face voltada para {d['face']}", mod=tag))
        barras.append(dict(id=bid, lado=b["lado"], fase=b["fase"], L=round(b["z_hi"] - b["z_lo"]), z_lo=b["z_lo"], z_hi=b["z_hi"],
                           x=b["x"], y=b["y"], link=b["link"], furos=furos, nome=nome_lado.get(b["lado"], "")))
    apoios = [dict(lado=a["lado"], zs=a["zs"], z0=min(b["z_lo"] for b in geo["barras"] if b["lado"] == a["lado"]))
              for a in geo.get("apoios", [])]
    # ---- cabos de força e PE dos módulos (rota real do 3D)
    furo_de = {(f["mod"], b["fase"]): (b, f) for b in barras for f in b["furos"]}
    cabos = []
    for c in m.get("cabos_ex", []):
        if c["tipo"] == "F":
            b, f = furo_de.get((c["mod"], c["fase"]), (None, None))
            l_ = fio_de.get(f"{c['mod']}:{c['fase']}") or {}
            cabos.append(dict(fio=l_.get("fio", ""), de=f"{c['mod']}:{c['fase']}", para=(f"{b['id']} furo {f['id'][-2:]}" if b else "barra"),
                              secao=c["secao"], L=_corte(c["L"] + FOLGA_CABO_MM), tipo="Força", cor="preto + anilha da fase",
                              face=(f["face"] if f else ""), z=c["z"]))
        else:
            l_ = fio_de.get(f"{c['mod']}:PE") or {}
            cabos.append(dict(fio=l_.get("fio", ""), de=f"{c['mod']}:PE", para=l_.get("para") or "-PE1", secao=l_.get("secao") or "",
                              L=_corte(c["L"] + FOLGA_CABO_MM), tipo="PE", cor="verde-amarelo", face="", z=c["z"]))
    sinal = [l for l in lin if l.get("escopo", "").startswith("montadora") and l.get("tipo") not in ("PE",)
             and not (l.get("tipo") == "Força" and str(l.get("secao") or "").replace(",", ".").replace("×", "").strip() not in ("", "0,5"))
             and not any(f"{c['mod']}:{c['fase']}" == l["de"] for c in m.get("cabos_ex", []))
             and not any(str(l.get(k_) or "").startswith(("-W1:", "-W2:", "-W1 ", "-W2 ")) for k_ in ("de", "para"))]
    for l in sinal:                                      # v1.53.2 (reauditoria): porta 2 da IHM é comunicação; GND sem "blindagem"
        if str(l.get("de", "")).endswith((":4A", ":9B", ":G2")):
            l["tipo"] = "Comunicação"
            l["potencial"] = "RS485-2 da IHM → supervisório (" + {"4A": "A", "9B": "B", "G2": "GND"}[str(l["de"]).split(":")[-1]] + ")"
        if "GND / blindagem" in str(l.get("potencial") or ""):
            l["potencial"] = str(l["potencial"]).replace("GND / blindagem", "GND (par 2)")
    externos = [l for l in lin if l.get("escopo", "").startswith("instaladora")]
    B = m.get("barr") or {}
    # ---- v1.53.4 (pendência): anteparos IP2X atrás de cada barramento e barreira entre os 2 gerais – mesmas cotas do 3D
    _bg = P3A.barra_geo(pn, res)                        # v1.54.0 (banca H11): largura e pacote da barra REAL
    bb, pk = float(_bg["larg"]), float(_bg["pacote"])
    Wp, Dp = float(m["W"]), float(m["D"])
    ar_, e_ = P3A.ANTEPARO_AR, P3A.ANTEPARO_E
    anteparos = []
    for lado in sorted({b["lado"] for b in barras}):
        bs = [b for b in barras if b["lado"] == lado]
        x0, x1 = min(b["x"] for b in bs), max(b["x"] for b in bs) + pk
        y0 = float(bs[0]["y"]); y1 = y0 + bb
        sup_tras = lado == "E"                           # E: suportes atrás da barra; D: na frente (o montante do rack fica na frente)
        yv = y1 + (14 if sup_tras else 0)
        # ramais (rota do 3D) que passam por trás das barras deste lado: o anteparo fica ATRÁS deles (cabo isolado – sem distância de ar)
        _yc = [q[1] + float(t_["D"]) / 2 for t_ in m.get("pecas", []) if t_.get("t") == "tubo" and t_.get("cor") == P3A.C_FORCA
               for q in t_["pts"] if x0 - 30 <= q[0] <= x1 + 30 and q[1] > y1]
        yi = max(yv + ar_, (max(_yc) + 2) if _yc else 0)
        xa, xb = x0 - ar_ - e_, x1 + ar_ + e_
        aba_d = not (xb > Wp - P3A.PERFIL and yi + e_ > Dp - P3A.PERFIL)
        aba_e = not (xa < P3A.PERFIL and yi + e_ > Dp - P3A.PERFIL)   # coluna do canto no caminho: ela fecha o lado
        y_aba = (y0 - ar_) if sup_tras else y0     # D: os ramais chegam pela FRENTE – a aba começa na face da barra (cabos livres)
        anteparos.append(dict(lado=lado, nome=nome_lado.get(lado, ""), x0=x0, x1=x1, y0=y0, y1=y1, yv=yv, yi=yi, ye=yi + e_, xa=(xa if aba_e else max(P3A.PERFIL, x0 - ar_)),
                              xb=(xb if aba_d else min(Wp - P3A.PERFIL, x1 + ar_)), aba_d=aba_d, aba_e=aba_e, y_aba=y_aba, sup_tras=sup_tras,
                              z0=min(b["z_lo"] for b in bs) - 20, z1=max(b["z_hi"] for b in bs) + 20,
                              folga_porta=(Dp - P3A.CHAPA) - (yi + e_)))
    barreira = None
    if any(c.get("alim2") for c in pn.get("colunas") or []):
        nf_ = 4 if getattr(ped, "fios", "3P3W") == "3P4W" else 3
        _eg = geo.get("entrada") or {}
        if _eg.get("reversa"):     # v1.54.0 (banca H15): alimentação reversa – H1 acima dos gerais; barreira do borne de cima à H1
            z_b0, z_b1 = _eg["zq"] + _eg["A"] - 20, _eg["z_top_h1"] + 20
        else:
            z_b0, z_b1 = P3A.BASE + 40, P3A.BASE + 70 + 20 + (nf_ - 1) * 40 + 60
        barreira = dict(x=Wp / 2 - 2, e=4.0, y0=P3A.Y_BARRA_DISJ - 120, y1=P3A.Y_BARRA_DISJ + 40, z0=z_b0, z1=z_b1,
                        acima=bool(_eg.get("reversa")))
    return dict(m=m, geo=geo, calc=calc, mt=mt, md=md, sic=sic, lin=lin, barras=barras, apoios=apoios, cabos=cabos, sinal=sinal,
                externos=externos, B=B, anteparos=anteparos, barreira=barreira, Wp=Wp, Dp=Dp, bb=bb,
                sec_ramal=PA.secao_ramal(ped, res, md), orc=PA.lista_orcamento(ped, res, pn) or [], pn=pn, ped=ped, res=res, cod=cod, versao=versao)


def _comp_sinal(l, D):
    """v1.53.2 (auditoria do executivo): comprimento pela ROTA do 3D – bornes de entrada (-X1/-X14/-X16) e ponto de sinal de cada
    módulo (sig_geo do modelo), percurso ortogonal pela canaleta; para a IHM na porta: subida até o centro da IHM + laço de 600 mm na
    dobradiça. Soma 300 mm de sobra (acomodação e preparo) – cortar com essa sobra; não é medida exata."""
    import re
    m, pn = D["m"], D["pn"]
    sg = m.get("sig_geo") or {}
    pts = sg.get("pts") or {}
    gabs = pn.get("gabinetes") or []
    ihm = (m.get("ihm") or [{}])[0]
    z_ihm = float(ihm.get("z", 1800)) + float(ihm.get("A", 130)) / 2

    def ponto(t):
        t = str(t or "")
        u = re.match(r"-U(\d+)\.(\d+)", t)
        if u:
            im = sum(g["n"] for g in gabs[:int(u.group(1)) - 1]) + int(u.group(2)) - 1
            return pts.get(im)
        if t.startswith("-X") and sg.get("x1"):
            return sg["x1"]
        if re.match(r"-A\d+", t) and sg.get("x1"):
            return ("IHM",)
        return None
    a, b = ponto(l["de"]), ponto(l["para"])
    if a is None or b is None:
        return _corte(800 + 300)
    if a == ("IHM",) or b == ("IHM",):
        o = b if a == ("IHM",) else a
        if o == ("IHM",):
            return _corte(600 + 300)
        L = abs(z_ihm - o[2]) + float(o[1]) + 300 + 600       # sobe pela canaleta, vem até a porta, laço na dobradiça
    else:
        L = abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) + 2 * 80
    return _corte(L + 300)


# ----------------------------------------------------------------------------------------------------------- PDF
def gerar(ped, res, pn, pasta, cod, versao="", anexos=None, log=print, _pags=None):
    """Gera o PDF e o XLSX do executivo em `pasta`. anexos: [(título, PDF)] dos desenhos que entram no fim, com índice único."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer,
                                    Table, TableStyle)
    os.makedirs(pasta, exist_ok=True)
    D = dados(ped, res, pn, cod, versao)
    m, B, md, pnn = D["m"], D["B"], D["md"], D["pn"]
    arq = os.path.join(pasta, f"Projeto_Executivo_Montagem_{cod}.pdf")
    W_, H_ = landscape(A3)
    hoje = _dt.date.today()
    cli = (getattr(ped, "cliente", "") or "").upper()
    st = {"h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=14, leading=17, spaceAfter=6, textColor=colors.HexColor("#7a3b10")),
          "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=10.5, leading=13, spaceBefore=6, spaceAfter=3),
          "p": ParagraphStyle("p", fontName="Helvetica", fontSize=8.4, leading=10.6, spaceAfter=3),
          "t": ParagraphStyle("t", fontName="Helvetica", fontSize=7.2, leading=8.6),
          "tb": ParagraphStyle("tb", fontName="Helvetica-Bold", fontSize=7.2, leading=8.6, textColor=colors.white)}
    P_ = lambda t, s="p": Paragraph(str(t), st[s])                        # noqa: E731

    def tab(cab, linhas, larg, zebra=True):
        dados_ = [[P_(c, "tb") for c in cab]] + [[P_(x, "t") for x in r] for r in linhas]
        t = Table(dados_, colWidths=[w_ * mm for w_ in larg], repeatRows=1)
        sty = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7a3b10")), ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]
        if zebra:
            sty += [("BACKGROUND", (0, k), (-1, k), colors.HexColor("#f3ece6")) for k in range(2, len(dados_), 2)]
        t.setStyle(TableStyle(sty))
        return t

    total = {"n": 0}

    def moldura(c, doc):
        c.saveState()
        c.setLineWidth(1); c.rect(10 * mm, 10 * mm, W_ - 20 * mm, H_ - 20 * mm)
        x0, y0, lw, lh = W_ - 210 * mm, 10 * mm, 200 * mm, 22 * mm
        c.rect(x0, y0, lw, lh)
        c.setFillColorRGB(0.48, 0.23, 0.06); c.rect(x0, y0 + lh - 7 * mm, lw, 7 * mm, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 9.5)
        c.drawString(x0 + 3 * mm, y0 + lh - 5.2 * mm, "ELECTRIC SERVICE – PROJETO EXECUTIVO DE MONTAGEM")
        c.drawRightString(x0 + lw - 3 * mm, y0 + lh - 5.2 * mm, f"Folha E{doc.page:02d}")
        c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 7.5)
        c.drawString(x0 + 3 * mm, y0 + 9 * mm, f"Projeto {cod} – {cli} – painel {m['W']:.0f} × {m['H']:.0f} × {m['D']:.0f} mm – cotas em mm")
        c.drawString(x0 + 3 * mm, y0 + 4 * mm, f"Rev. 0 – {hoje:%d/%m/%Y} – gerado do mesmo modelo do 3D/2D e do esquema – FSEN {versao}")
        c.restoreState()

    pags_ = []

    class _Doc(BaseDocTemplate):
        def afterFlowable(self, fl):                     # página onde começa cada folha (índice na 2ª passada)
            if isinstance(fl, Paragraph) and fl.style.name == "h1":
                pags_.append(self.page)
    doc = _Doc(arq, pagesize=(W_, H_), leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=36 * mm,
               title=f"Projeto executivo de montagem {cod}", author="Electric Service")
    doc.addPageTemplates([PageTemplate(id="f", frames=[Frame(16 * mm, 36 * mm, W_ - 32 * mm, H_ - 52 * mm, id="c")], onPage=moldura)])
    E = []
    nf = int(B.get("nf") or 3)
    passo, vao = float(B.get("passo") or D["geo"].get("passo") or 35), float(B.get("vao") or D["geo"].get("vao") or 200)
    b_, e_ = float(B.get("b") or 50), float(B.get("e") or 10)
    tq = (D["mt"].get("torque_nm") or {})
    n_mod = int(esc_n := (res["escolha"].get("n") or 0))
    desc_mod = (f"{md.get('familia', 'AHF')} {float(md.get('corrente_a') or 0):g} A" if getattr(ped, "marca_oculta", False) else md.get("modelo"))

    # ===================== E01 – capa, índice, convenções
    E += [P_("PROJETO EXECUTIVO DE MONTAGEM DO PAINEL", "h1"),
          P_(f"<b>{cli}</b> – {res['escolha'].get('tipo', 'AHF') if False else ('SVG' if str(getattr(ped, 'tipo', '')).lower() == 'svg' else 'AHF')} "
             f"{_v(res['escolha'].get('I_total') or 0)} A – {n_mod} módulos {desc_mod} em rack (fornecimento Electric) – "
             f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz – gabinete {m['W']:.0f} × {m['D']:.0f} × {m['H'] - m['base']:.0f} mm + base {m['base']:.0f} mm"),
          P_("Este documento é o que a montadora usa na bancada: cada barra com o comprimento de corte e a furação cotada, cada derivação "
             "com a ferragem e o torque, cada cabo com origem, destino, seção, comprimento de corte, terminal e anilha, o aterramento, a "
             "sequência de montagem com os pontos de inspeção e os ensaios de rotina. Nada fica para decidir na montagem: onde o dado depende "
             "de um componente que a montadora escolhe ou que ainda não chegou, ele está marcado como <b>PONTO DE ESPERA (H)</b> – a "
             "montadora envia a proposta à Electric e só segue com a aprovação. <b>PREMISSA</b> = valor adotado até o dado do fornecedor."),
          P_("Convenções", "h2"),
          tab(["Item", "Convenção"], [
              ["Coordenadas", "x = largura (0 na lateral ESQUERDA vista pela FRENTE), y = profundidade (0 na porta da frente), z = altura a "
               f"partir do PISO (base {m['base']:.0f} mm incluída). Cotas de furo nas barras: a partir da PONTA DE BAIXO da barra."],
              ["Faces das barras", "nomeadas pela fase vizinha para a qual a face olha (ex.: “face voltada para L2”) – vale igual vista por trás "
               "ou pela frente, sem confusão de esquerda/direita."],
              ["Tags", "IEC 81346: -Q geral, -U módulo, -A IHM, -X bornes, -W cabo/barramento, -PE1 barra de terra (no 2D/3D: “-PE”); o "
               "mesmo tag no esquema, no 3D, nas etiquetas e nesta lista. Barras: B-E-L1…B-E-L3 = -W1:L1…-W1:L3 do esquema (barramento "
               "esquerdo, -Q01) e B-D-L1…B-D-L3 = -W2:L1…-W2:L3 (direito, -Q02)."],
              ["Cores", "fases: cabo preto com anilha L1/L2/L3 nas 2 pontas; PE verde-amarelo em todo o comprimento (NBR 5410 6.1.5.3); "
               "sinal: conforme a lista de fiação."],
              ["Anilha", "o número do fio (coluna “Fio”) nas DUAS pontas, legível sem tirar o cabo; o mesmo número da etiqueta do esquema."],
              ["Torque", "chave de torque calibrada; depois do aperto, marcar o parafuso com caneta (traço cabeça-peça) – evidência da "
               "verificação por amostragem do ensaio de rotina (NBR IEC 61439-2 cap. 11)."],
              ["H / W", "H = ponto de espera: parar e obter a aprovação da Electric; W = ponto de verificação: registrar e seguir."]],
              [45, 330]),
          P_("Índice", "h2")]
    idx_pos = len(E)
    E += [PageBreak()]
    folhas = []

    def folha(titulo):
        folhas.append(titulo)
        E.append(P_(titulo, "h1"))

    # ===================== E02 – barramento: corte, furação, suportes
    folha("Barramentos verticais – corte, furação e suportes")
    E.append(P_(f"Barra Cu-ETP NUA {B.get('barra', '50 × 10')} mm por fase ({B.get('I_adm', '–')} A – memória elétrica), faces largas ({b_:.0f} mm) voltadas uma "
                f"para a outra, fases a {passo:.0f} mm centro a centro ({passo - e_:.0f} mm livres), suportes isolantes a cada {vao:.0f} mm no "
                "máximo (vão do cálculo de curto, IEC 60865-1 – ver a folha do barramento do 2D). Em cada furo de derivação vai um "
                f"{PINO}, prensado na BANCADA pela face OPOSTA ao terminal (cabeça rente à face, nada sobressai) ANTES de montar as barras – "
                "Ø do furo, ferramenta e força de prensagem conforme o catálogo do pino (PREMISSA: confirmar para cobre de 10 mm). Furos "
                "centrados na largura da barra, rebarbados; superfície de contato limpa (escova de aço inox) e com pasta de contato."))
    lin_b = [[b["id"], f"{b['nome']} {b['fase']}".strip(), f"{B.get('barra', '50 × 10')}", _v(b["L"]), _v(b["z_lo"]), _v(b["z_hi"]),
              str(len(b["furos"])), "ligação ao geral: ponto de espera H1 (folha de uniões)"] for b in D["barras"]]
    E.append(tab(["Barra", "Barramento / fase", "Seção (mm)", "Corte (mm)", "Ponta de baixo z", "Ponta de cima z", "Furos de derivação", "Obs."],
                 lin_b, [22, 40, 22, 22, 26, 26, 26, 140]))
    E.append(Spacer(1, 4 * mm))
    lin_f = []
    for b in D["barras"]:
        for f in b["furos"]:
            lin_f.append([f["id"], b["id"], _v(f["z"]), _v(f["z_abs"]), f["face"], f["uso"], f"pino M8 × 25 prensado + arruela cônica DIN 6796 + porca M8 – {TORQUE_DERIV_NM:g} N·m"])
    E.append(P_("Furação das derivações (uma linha por furo)", "h2"))
    E.append(tab(["Furo", "Barra", "Cota da ponta de baixo", "Altura do piso z", "Terminal na", "Uso", "Ferragem / torque"],
                 lin_f, [26, 22, 30, 28, 40, 60, 70]))
    E.append(P_("Suportes isolantes (alturas do piso, z)", "h2"))
    E.append(tab(["Barramento", "Nº", "Alturas z (mm)", "Regra"],
                 [[a["lado"], str(len(a["zs"])), ", ".join(_v(z) for z in a["zs"]),
                   f"a cada ≤ {vao:.0f} mm, fora das derivações (≥ 33 mm do furo); o de baixo ACIMA da ponta de baixo mais alta e da união H1 "
                   f"(H1 termina ≤ 20 mm abaixo dele); o de cima com 25 mm de barra acima"] for a in D["apoios"]]
                 # v1.54.0 (banca H9): apoios da ligação H1 – a ≤ 100 mm do borne do geral e vão ≤ 200 mm até a barra vertical
                 + [[f"H1 {lado_}", str(len(q_)), "borne: z " + ", ".join(_v(q["z"]) for q in q_ if q["tipo"] == "borne")
                     + ("; trecho horizontal em y " + ", ".join(_v(q["y"]) for q in q_ if q["tipo"] == "h") if any(q["tipo"] == "h" for q in q_) else ""),
                     "1º apoio a ≤ 100 mm do borne do geral (40 mm); vão ≤ 200 mm ao longo da H1 – os bornes do disjuntor não recebem o "
                     "esforço eletrodinâmico (IEC 60865-1; ensaio de referência do §10.11)"]
                    for lado_ in sorted({q["lado"] for q in D["geo"].get("apoios_h1", [])})
                    for q_ in [[q for q in D["geo"].get("apoios_h1", []) if q["lado"] == lado_]]],
                 [30, 12, 230, 100]))
    if D["geo"].get("sem_janela"):
        E.append(P_("<b>ATENÇÃO</b>: trechos sem janela para suporte fora das derivações: " + str(D["geo"]["sem_janela"]) + " – consultar a Electric."))
    E.append(_Elevacao(D, mm))
    E.append(PageBreak())

    # ===================== E03 – uniões e derivação (detalhe)
    folha("Uniões aparafusadas – derivação dos módulos e ligação ao geral")
    E.append(_DetalheDeriv(D, mm))
    E.append(tab(["Item", "Especificação", "Fonte"], [
        ["Pino", f"{PINO}: prensado na bancada, antes de montar as barras, pela face OPOSTA ao terminal – cabeça rente (não cai e não "
         "gira: não é preciso segurar a cabeça). PONTO DE ESPERA H2: a montadora prensa 1 pino numa sobra da barra, aplica 25 N·m "
         f"(1,25 × {TORQUE_DERIV_NM:g}) na porca sobre um terminal sem o pino girar, confere a força de extração ≥ a do catálogo e a "
         "cabeça sem afundar nem trincar, registra e envia à Electric antes de prensar os "
         f"{sum(len(b['furos']) for b in D['barras'])} pinos", "catálogo do fabricante do pino (PREMISSA)"],
        # v1.54.0 (banca 06 5.1): torques da DIN 43673 pressupõem arruela cônica de mola – compensa fluência do cobre e ciclos térmicos
        ["Lado do terminal", f"terminal tubular de compressão Cu estanhado {D.get('sec_ramal') or 70} mm² furo M8 (palma ≤ 4 mm – PREMISSA, "
         "conferir o comprado) + arruela cônica de mola M8 (DIN 6796, h ≈ 2,6 mm – PREMISSA) + porca sextavada M8 classe 8 (6,5 mm) "
         "= 13,1 mm; a ponta do pino fica a 15 mm da face (a porca cobre a rosca toda)",
         "DIN 6796; ISO 4032; DIN 43673"],
        ["Torque", f"{TORQUE_DERIV_NM:g} N·m (M8, união barra × terminal), marcar. A porca fica dentro do vão de "
         f"{passo - e_:.0f} mm: chave de torque com cabeça aberta intercambiável (estrela aberta) 13 mm (corrigir o ajuste da chave "
         "pelo comprimento da cabeça, conforme o fabricante da chave); pasta de contato SÓ na face de contato barra × terminal, rosca "
         "seca e limpa (pasta ou óleo na rosca muda a relação torque × força de aperto)", "DIN 43673 (tabela de torques das uniões de barra)"],
        ["Distância de isolação", f"fases a {passo:.0f} mm − barra {e_:.0f} − ponta do pino {FERRAGEM_DERIV_MM:g} = "
         f"{passo - e_ * int(B.get('n_barra') or 1) * 2 + e_ - FERRAGEM_DERIV_MM:.0f} mm de ar até a outra fase ≥ {DIST_ISOL_MM:g} mm",
         "NBR IEC 61439-1 §8.3.2 e tab. 1 (8 mm de projeto; Uimp do conjunto pelo menor componente, a confirmar)"],
        ["Desnível", f"as 2 derivações que dividem o mesmo vão entre barras ficam {P3A.DERIV_DZ:.0f} mm desniveladas (palma ≈ 25 mm + 10 mm "
         "de ar) – nunca frente a frente; a terceira fica sozinha no outro vão", "cálculo Electric (geometria)"],
        ["Borne do módulo", "aperto " + (", ".join(f"{k} {v} N·m" for k, v in tq.items()) if tq else "conforme o manual do módulo")
         + (" – manual da linha IGBT: PREMISSA para o módulo SiC até o manual dele" if D["sic"] else ""), "manual do fabricante do módulo"],
        ["H1 – ligação geral → barra vertical", "a montadora desenha a ligação do borne "
         + ("de CIMA de cada geral (ALIMENTAÇÃO REVERSA: os cabos do QGBT entram retos pelos bornes de BAIXO – o raio de curvatura do "
            "alimentador não cabe sobre o geral; REQUISITO DE COMPRA: o disjuntor geral aceita alimentação reversa sem redução de Icu – "
            "existe no mercado, catálogo do disjuntor de referência; declarar no desenho)" if (D["geo"].get("entrada") or {}).get("reversa") else "de saída de cada geral")
         + " até a ponta de baixo da barra "
         f"vertical com a extensão de borne do disjuntor que escolheu: seção ≥ {B.get('barra', '50 × 10')} mm, sobreposição ≥ largura da barra "
         f"com 2 × M10, mesmas distâncias de isolação (≥ 8 mm de ar entre fases e até a massa), apoio isolante a ≤ 100 mm do borne e a "
         f"cada ≤ 200 mm (tabela de suportes) e torque {TORQUE_M10_NM} N·m – envia à Electric antes de cortar (PONTO DE ESPERA)",
         "NBR IEC 61439-1 §8.3.2 e §10.11; DIN 43673"]], [55, 260, 60]))
    E.append(PageBreak())

    # ===================== E03b – v1.53.4: anteparos IP2X e barreira (planta cotada, mesmas cotas do 3D)
    if D.get("anteparos"):
        folha("Anteparos IP2X dos barramentos e barreira entre os gerais")
        E.append(_PlantaAnteparo(D, mm))
        lin_a = []
        for a_ in D["anteparos"]:
            lin_a.append([f"Anteparo {a_['lado']}" + (f" {a_['nome']}" if a_["nome"] else ""),
                          f"chapa de fundo x {_v(a_['xa'])} a {_v(a_['xb'])} (largura {round(a_['xb']) - round(a_['xa'])}), face interna em y {_v(a_['yi'])}; "
                          + (f"2 abas laterais de y {_v(a_['y_aba'])} até o fundo" if a_["aba_d"] and a_["aba_e"] else
                             f"aba {'esquerda' if a_['aba_e'] else 'direita'} de y {_v(a_['y_aba'])} até o fundo; lado "
                             f"{'direito' if a_['aba_e'] else 'esquerdo'} fechado pela coluna do gabinete (fresta < dedo de ensaio 12 mm)")
                          + f"; altura z {_v(a_['z0'])} a {_v(a_['z1'])} ({_v(a_['z1'] - a_['z0'])} mm); "
                          f"suportes {'atrás' if a_['sup_tras'] else 'na frente'} da barra",
                          f"{round(a_['yi']) - round(a_['yv'])} mm de ar à parte viva mais atrás (y {_v(a_['yv'])}; mínimo {_v(P3A.ANTEPARO_AR)} mm)"
                          + (" – recuado para passar atrás dos ramais dos módulos" if a_['yi'] - a_['yv'] > P3A.ANTEPARO_AR + 1 else "")
                          + f"; sobram {_v(a_['folga_porta'])} mm até a porta traseira",
                          "policarbonato ou poliéster com fibra de vidro 3 mm, UL 94 V-0 (PREMISSA); parafusos M6 com bucha isolante na estrutura – "
                          "removível só com ferramenta"])
        if D.get("barreira"):
            br = D["barreira"]
            lin_a.append(["Barreira entre os 2 gerais", f"placa vertical {_v(br['e'])} mm em x {_v(br['x'])}, de y {_v(br['y0'])} a {_v(br['y1'])} "
                          f"({_v(br['y1'] - br['y0'])} mm), z {_v(br['z0'])} a {_v(br['z1'])} ({_v(br['z1'] - br['z0'])} mm), "
                          + ("acima" if br.get("acima") else "abaixo") + " dos disjuntores: separa as "
                          "ligações H1 de -Q01 e de -Q02, onde as 2 alimentações correm lado a lado (acima disso os barramentos ficam em faixas "
                          "laterais opostas, cada um com o seu anteparo; as H1 levam tampa IP2X própria)", "fixada na travessa dos gerais, sem tocar partes vivas",
                          "policarbonato ou poliéster com fibra de vidro 4 mm, UL 94 V-0 (PREMISSA)"])
        E.append(tab(["Peça", "Posição e medidas (mm – coordenadas do 3D)", "Distâncias", "Material e fixação"], lin_a, [38, 170, 80, 85]))
        # v1.54.0 (banca H14 / 06 6.1): porta traseira INTERTRAVADA com os gerais; passagem dos ramais pelas abas detalhada
        E.append(P_("Critério: IP2X (IPXXB) nas partes vivas com as portas abertas (exigência do cliente; NBR IEC 61439-1 §8.4.2). A frente dos "
                    "barramentos fica fechada pelos módulos, tampas cegas e chapas da faixa lateral – conferir com o dedo de ensaio no ensaio 11.2. "
                    "A porta TRASEIRA só abre com os gerais em OFF (fechadura de transferência de chave – lista de material): os bornes de força "
                    "traseiros dos módulos e os ramais não têm proteção IPXXB própria e ficam sem tensão; os anteparos são proteção adicional. "
                    "<b>Passagem dos ramais pelas abas</b>: um recorte por ramal, Ø do cabo + 2 mm, com passa-cabo de borracha (ou escova de "
                    "vedação em rasgo contínuo) – fresta final < 12 mm; dedo de prova em cada passagem no ensaio 11.2."))
        E.append(PageBreak())

    # ===================== E04 – cabos de força e PE dos módulos
    folha("Cabos de força e PE dos módulos – ponto a ponto")
    sec_pe = next((c["secao"] for c in D["cabos"] if c["tipo"] == "PE" and c["secao"]), "")
    E.append(P_(f"Cabo flexível classe 5 Cu 0,6/1 kV 90 °C (NBR NM 280). Comprimento de corte = rota do 3D + {FOLGA_CABO_MM} mm (preparo das "
                f"pontas, PREMISSA de oficina), arredondado a {PASSO_CORTE_MM} mm. Terminais de compressão com a matriz do fabricante do terminal; "
                "termocontrátil na emenda terminal-cabo. Rotas: sem tração no borne do módulo, raio de curvatura ≥ 6 × Ø do cabo, amarração "
                "a cada ≤ 200 mm, fora da saída de ar dos módulos."))
    lin_c = [[c["fio"], c["tipo"], c["de"], c["para"], str(c["secao"]) + " mm²" if c["secao"] else "–", _v(c["L"]),
              (f"tubular {c['secao']} mm²: furo M8 na barra / furo do borne do módulo (PREMISSA até o manual)" if c["tipo"] == "Força"
               else f"compressão {sec_pe} mm²: M8 na barra PE / borne PE do módulo"),
              (f"barra {TORQUE_DERIV_NM:g} N·m; módulo conforme o borne (manual: " + ", ".join(f"{k} {v}" for k, v in tq.items()) + " N·m)")
              if c["tipo"] == "Força" else "barra PE 20 N·m (M8, DIN 43673); módulo conforme o borne",
              c["face"], c["cor"]] for c in sorted(D["cabos"], key=lambda c: (c["de"].split(":")[0], c["tipo"] != "Força", c["de"]))]
    E.append(tab(["Fio", "Tipo", "De", "Para", "Seção", "Corte (mm)", "Terminais", "Torque", "Na barra", "Cor / anilha"],
                 lin_c, [16, 14, 24, 42, 16, 18, 62, 66, 36, 40]))
    tot = {}
    for c in D["cabos"]:
        tot[(c["tipo"], c["secao"])] = tot.get((c["tipo"], c["secao"]), 0) + c["L"]
    E.append(P_("Totais para compra (sem perdas): " + "; ".join(f"{t} {s} mm²: {_v(L / 1000, 1)} m" for (t, s), L in tot.items())))
    E.append(PageBreak())

    # ===================== E05 – fiação de sinal e comando
    folha("Fiação de sinal, comunicação e comando – ponto a ponto")
    E.append(P_("Mesma lista DE/PARA do esquema elétrico (etiquetas iguais). Cabo de comunicação (CAN e RS485): 2 pares trançados com "
                "blindagem geral, 0,5 mm² – par 1 = A/B (ou H/L), um condutor do par 2 = GND (o outro fica isolado, de reserva). "
                # v1.54.0 (banca 06 8.1): critério único executivo × esquema × ET – dentro do painel (massa equipotencial) a blindagem
                # da comunicação vai às 2 pontas (360°); o cabo de TC que vem do QGBT, a uma ponta só (no painel)
                "Blindagem da comunicação (CAN e RS485) DENTRO do painel: aterrada nas DUAS pontas de cada trecho com abraçadeira de malha "
                "360° (na barra PE para os trechos que saem dos bornes ou da IHM; no terra do chassi de cada módulo nos trechos módulo → "
                "módulo) – o painel é uma massa equipotencial única (IEC 61000-5-2; PREMISSA até o manual do módulo: se ele mandar uma "
                "ponta só, vale o manual). O cabo de TC que vem do QGBT tem a blindagem aterrada SÓ no painel (barra PE). Terminações: "
                "CAN – 120 Ω nas 2 pontas da cadeia (TR.2 e TR.3); RS485 – 120 Ω nas 2 pontas (TR.1 no último módulo e a terminação da "
                "porta da IHM, resistor ou chave interna conforme o manual da IHM). Dois condutores no mesmo borne do módulo (entra e sai da "
                "cadeia): ponteira DUPLA isolada 2 × 0,5 mm²; se o módulo tiver portas IN/OUT separadas, uma por porta. Circuito de TC "
                "SEMPRE fechado pelos bornes de curto antes de abrir qualquer ponto; o aterramento do S2 é feito num ponto só, no QGBT "
                "(instaladora) – nunca no painel também. Comprimento pela rota do 3D (bornes de entrada → canaleta de SINAL → módulo; "
                "IHM: até a porta com laço de 600 mm na dobradiça) + 300 mm de sobra. Ponteira tubular isolada em todo condutor "
                "flexível (exceto RJ45). Ligações geral → barra NÃO são fio: ver a união H1."))
    lin_s = [[l["fio"], l["tipo"], l["de"], l["para"], str(l.get("secao") or "–"), l.get("cor") or "–",
              "–" if l.get("tipo") == "Terminação" or str(l["fio"]).startswith("ETH") else _v(_comp_sinal(l, D)),
              ("resistor 120 Ω no borne" if l.get("tipo") == "Terminação" else "RJ45 blindado" if str(l["fio"]).startswith("ETH")
               else "ponteira tubular isolada"), str(l.get("potencial") or "")[:120]] for l in D["sinal"]]
    E.append(tab(["Fio", "Tipo", "De", "Para", "Seção", "Cor", "Compr. est. (mm)", "Terminação", "Função"],
                 lin_s, [16, 22, 30, 30, 14, 14, 22, 36, 150]))
    if D["externos"]:
        E.append(P_("Fios do lado do QGBT (instaladora – NÃO são da montadora; só os bornes de chegada no painel): "
                    + ", ".join(sorted({l['para'] for l in D['externos'] if str(l.get('para', '')).startswith(('-X', '-Q0', '-PE'))}))))
    E.append(PageBreak())

    # ===================== E06 – aterramento
    folha("Aterramento e equipotencialização")
    pe_ent = [l for l in D["externos"] if l.get("tipo") == "PE" and str(l.get("para", "")).startswith("-PE")]
    E.append(tab(["Ligação", "De", "Para", "Condutor", "Fonte / critério"], (
        [[c["fio"], c["de"], c["para"], f"{c['secao']} mm² VD/AM, corte {_v(c['L'])} mm", "PE do módulo: adiabático IEC 60364-5-54 §543.1.2 (≥ tab. 54.2) – memória elétrica"]
         for c in D["cabos"] if c["tipo"] == "PE"]
        + [[l["fio"], l["de"], l["para"], f"{l.get('secao')} mm² VD/AM (instaladora)", "PE do alimentador: cálculo adiabático no curto "
            "(IEC 60364-5-54 §543.1.2), eliminação no instantâneo do QGBT (50 ms – PREMISSA)"] for l in pe_ent]
        + [["–", "barra PE", "estrutura (perfil)", "2 parafusos M8 com arruela de contato serrilhada, pintura raspada",
            "continuidade do circuito de proteção NBR IEC 61439-1 §8.4.3.2"],
           ["–", "porta frontal de cima", "estrutura", "cordoalha Cu estanhado 16 mm², 300 mm, terminais M6 – PREMISSA de seção",
            "NBR IEC 61439-1 §8.4.3.2.2 (massa com equipamento)"],
           ["–", "porta frontal de baixo e porta traseira", "estrutura", "cordoalha Cu estanhado 16 mm², 300 mm, terminais M6 (uma por porta)",
            "NBR IEC 61439-1 §8.4.3.2.2"],
           ["–", "teto, laterais e base (aparafusados)", "estrutura", "contato pelos parafusos com arruela serrilhada, pintura raspada "
            "(sem cordoalha se o fabricante do gabinete comprovar a continuidade)", "NBR IEC 61439-1 §8.4.3.2.2"],
           ["–", "malhas dos cabos de comunicação (CAN/RS485)", "barra PE / chassi dos módulos", "abraçadeira de malha 360° nas DUAS pontas de "
            "cada trecho (dentro do painel)", "IEC 61000-5-2 (massa equipotencial) – PREMISSA até o manual do módulo"],
           ["–", "malha do cabo de TC que vem do QGBT", "barra PE", "abraçadeira de malha 360°, SÓ no painel", "boa prática EMC (cabo entre 2 quadros)"],
           ["–", "trilhos e montantes dos módulos", "estrutura", "contato metálico pelos parafusos das orelhas (sem pintura no contato)",
            "idem"]]), [16, 50, 50, 110, 150]))
    n_pe_furos = len([c for c in D["cabos"] if c["tipo"] == "PE"])
    E.append(P_(f"Barra PE: cobre 40 × 5 mm, corte {_v(40 * (n_pe_furos + 11))} mm (PREMISSA: {n_pe_furos + 10} furos a cada 40 mm + 40 mm em cada ponta), "
                "fixada sobre 2 isoladores M8 na travessa de baixo, atrás, ≥ 8 mm de ar até as pontas das barras de fase e as uniões H1. Furação (da esquerda, vista por trás, passo 40 mm a partir "
                f"de 40 mm da ponta): {n_pe_furos} furos Ø 9 (M8) para os PE dos módulos, 1 Ø 9 de reserva por porta (as cordoalhas vão da porta à estrutura, não à barra), 2 Ø 9 para a estrutura, "
                f"furos Ø 13 (M12) para os PE dos alimentadores (um por condutor – conferir o furo do terminal do cabo da instaladora), "
                "1 Ø 9 para as abraçadeiras de malha e 2 Ø 13 de reserva; um condutor por parafuso. Torques: M8 20 N·m, M12 70 N·m (DIN 43673). Verificação: resistência entre qualquer massa e a barra PE "
                "≤ 0,1 Ω (ensaio de rotina, folha de ensaios)."))
    E.append(PageBreak())

    # ===================== E07 – sequência de montagem
    folha("Sequência de montagem, torques e pontos de inspeção")
    seq = [
        ("1", "Recebimento", "Conferir gabinete, barras, disjuntores, terminais e cabos com a lista de material; módulos e IHM chegam da "
         "Electric depois (armazenar em local seco, na embalagem).", "W"),
        ("2", "Desenho da ligação geral → barra", "Entregar à Electric o desenho da ligação com o disjuntor escolhido (folha de uniões, H1).", "H"),
        ("3", "Estrutura", "Montar o gabinete, a base e os montantes perfurados; trilhos dos módulos conforme o 2D; tampas cegas e vedações; "
         "fechadura de transferência de chave da porta traseira com os gerais.", "W"),
        ("4", "Corte, furação e pinos", "Cortar e furar conforme a tabela (cotas da ponta de baixo), rebarbar; prensar 1 pino de prova "
         "numa sobra e ensaiar (H2); depois prensar os pinos de todas as derivações pela face oposta ao terminal; conferir 100 % das cotas.", "H"),
        ("5", "Suportes e barras", f"Fixar os suportes nas alturas da tabela; montar as barras; conferir {passo:.0f} mm entre fases e ≥ 8 mm "
         "até a massa em toda a altura.", "W"),
        ("6", "Gerais e ligações", f"Instalar -Q01/-Q02, ligações aprovadas (H1), aperto {TORQUE_M10_NM} N·m M10, marcar os parafusos.", "W"),
        ("7", "Barra PE e aterramento", "Barra PE, cordoalhas, raspagem da pintura nos contatos.", "W"),
        ("8", "Canaletas e bornes", "Canaleta de sinal, bornes -X1 (TC com curto), -X14, -X16, plaquetas.", "W"),
        ("9", "Cabos de força preparados", "Cortar e terminar os cabos dos módulos na bancada (comprimentos da tabela), anilhas nas 2 pontas; "
         "ligar SÓ o lado da barra agora.", "W"),
        ("10", "Anteparo e barreira", "Instalar os anteparos IP2X atrás dos barramentos e a barreira entre os 2 gerais (folha de anteparos: cotas e material).", "W"),
        ("11", "Ensaios SEM os módulos", "Tensão aplicada (11.9), isolamento, continuidade do PE (11.4) e distâncias (11.3) – com os cabos "
         "dos módulos ligados SÓ na barra e as pontas isoladas.", "W"),
        ("12", "Inspeção antes dos módulos", "Electric confere barramento, ligações, torques marcados, distâncias, aterramento e o registro "
         "dos ensaios do passo 11.", "H"),
        ("13", "Módulos", "Inserir os módulos pela frente nos trilhos (2 pessoas, ≥ 28 kg cada), 4 × M6 nas orelhas; ligar força, PE e sinal "
         "pela traseira; endereços (DIP) conforme o esquema.", "W"),
        ("14", "Comunicação", "CAN e RS485 em cadeia conforme a lista, terminações nas 2 pontas de cada barramento (CAN: TR.2/TR.3; RS485: "
         "TR.1 + terminação da porta da IHM), 24 Vcc da IHM de um módulo só (do alimentador de -Q01).", "W"),
        ("15", "Ensaios com os módulos", "Restante da folha de ensaios (11.6, 11.10); relatório assinado.", "H"),
        ("16", "TAF e embalagem", "Teste de aceitação com a Electric; embalar com os módulos montados e ligados, calçados para o transporte.", "H")]
    E.append(tab(["Passo", "Etapa", "O que fazer", "H/W"], [list(s) for s in seq], [14, 50, 290, 14]))
    E.append(PageBreak())

    # ===================== E08 – ensaios de rotina
    folha("Ensaios de rotina – NBR IEC 61439-1/-2 capítulo 11 (registro)")
    ens = [
        # v1.54.0 (banca H13/H14): IP2X verificado com a esfera de 12,5 mm e o dedo de prova, não só visual
        ("11.2", "Grau de proteção", "IP declarado, vedações, tampas cegas; portas perfuradas: esfera de 12,5 mm NÃO passa em nenhum furo "
         f"(furo {P3A.PA.FURO_PORTA_MM:g} mm ≤ {P3A.PA.ABERTURA_MAX_IP2X_MM:g} mm); com as portas abertas: dedo de prova (12 × 80 mm) não toca parte "
         "viva nos anteparos, nas passagens dos ramais pelas abas e na tampa da H1 (IEC 60529); intertravamento da porta traseira"),
        ("11.3", "Distâncias de isolação e de escoamento", f"medir entre fases e até a massa nas derivações e na ligação ao geral: ≥ 8 mm de ar (tab. 1 – 8 mm de projeto, Uimp do conjunto pelo menor componente); escoamento ≥ 12,5 mm "
         "(tab. 2, linha de 800 V para o Ui de 690 V, grau de poluição 3, grupo IIIa – PREMISSA de material)"),
        ("11.4", "Proteção contra choque / circuito de proteção", "continuidade de cada massa à barra PE (≤ 0,1 Ω com fonte de ≥ 10 A); "
         "anteparos removíveis só com ferramenta"),
        ("11.5", "Incorporação de componentes", "componentes da lista, tags e plaquetas conforme o esquema"),
        ("11.6", "Circuitos e conexões internas", f"torque com chave calibrada: 100 % das uniões de barra (derivações {TORQUE_DERIV_NM:g} N·m, H1 {TORQUE_M10_NM} N·m) e ≥ 10 % dos "
         "bornes – critério Electric (bornes do módulo "
         + (", ".join(f"{k} {v} N·m" for k, v in tq.items()) if tq else "do manual") + "); parafusos marcados"),
        ("11.7", "Terminais para condutores externos", "bornes de chegada dos alimentadores e do PE adequados à seção do cabo da instaladora"),
        ("11.8", "Operação mecânica", "manoplas, intertravamento da porta da frente e da porta TRASEIRA com os gerais (a chave só sai com os "
         "gerais em OFF; geral não liga com a chave fora), fechaduras"),
        ("11.9", "Propriedades dielétricas", "Condições: gerais -Q01/-Q02 FECHADOS, tensão nos bornes de entrada de cada geral, "
         "cada fase contra as outras fases ligadas à massa; circuitos de TC, comunicação e IHM desligados e com os bornes curto-"
         "circuitados à massa. Ui do conjunto 690 V (PREMISSA: menor Ui dos componentes – disjuntores e suportes ≥ 690 V) "
         "→ 1890 V eficazes, 50/60 Hz, 1 s (tab. 8), entre fases e fase-massa, SEM os módulos e a IHM (passo 11 da sequência); "
         "aprovado: sem descarga disruptiva. Corrente de entrada > 250 A: a medição de isolamento (500 Vcc, ≥ 1000 Ω/V) é só "
         "complementar e não substitui o ensaio"),
        ("11.10", "Fiação, desempenho operacional e função", "fiação 100 % pela lista DE/PARA (anilhas nas 2 pontas); régua -X1: "
         "sequência S1/S2 de cada fase até os bornes do módulo (continuidade – a polaridade dos TC é verificada no comissionamento, no "
         "QGBT); terminações CAN e RS485 nas 2 pontas (resistência entre H e L / A e B com a cadeia desligada: ≈ 60 Ω – 120 Ω indica "
         "terminação faltando); IHM: abrir -Q01 → a supervisão indica perda de comunicação")]
    E.append(tab(["Cl.", "Verificação", "Critério / método", "Resultado", "Responsável / data"],
                 [[a, b, c, "", ""] for a, b, c in ens], [14, 60, 200, 40, 50]))
    gu = ((D["calc"].get("curto") or {}).get("geral_unico") or {})
    E.append(P_("Placa de identificação do conjunto (NBR IEC 61439-2 §6.1) – gravada, fixada na porta da frente", "h2"))
    E.append(tab(["Dado", "Valor"], [
        ["Fabricante do conjunto / tipo / nº de série e ano", "montadora (nome, identificação do tipo, nº de série, ano de fabricação)"],
        ["Norma", "NBR IEC 61439-1 e NBR IEC 61439-2"],
        ["Tensão nominal Ue / frequência", f"{ped.tensao_v:g} V, 3F" + (" + N" if ped.fios == "3P4W" else "") + f", {ped.freq_hz:g} Hz"],
        # v1.54.0 (banca 06 7.1): Ui/Uimp pelo MENOR componente (sem dado dos módulos não se grava 8 kV); RDF, In de cada entrada,
        # forma de separação e ambiente EMC na placa / documentação (NBR IEC 61439-2 §6.1 e §6.2)
        ["Ui / Uimp", "o MENOR valor entre os componentes instalados (disjuntores, suportes, bornes e módulos – Ui e Uimp dos módulos "
         "pedidos ao fabricante dos módulos); categoria de sobretensão III (PREMISSA, NBR IEC 60664-1); distâncias de projeto ≥ 8 mm "
         "– gravar só depois de conhecidos os valores"],
        ["Corrente nominal do conjunto InA", f"{_v(res['escolha'].get('I_total') or 0)} A ({n_mod} × {float(md.get('corrente_a') or 0):g} A)"],
        ["Corrente nominal de cada entrada Inc", "; ".join(f"{(g.get('geral') or {}).get('tag', '-Q0')}: {_v(g.get('I') or 0)} A "
                                                          f"(geral {(g.get('geral') or {}).get('In', '')} A)" for g in (pnn.get('gabinetes') or [])) or "–"],
        ["Fator de diversidade nominal (RDF)", "1,0 – todos os módulos operam juntos e continuamente"],
        ["Forma de separação interna", "Forma 1 (sem separação interna; anteparos IP2X só como proteção contra contato)"],
        ["Ambiente EMC", "A (instalação industrial – rede de baixa tensão não pública)"],
        ["Corrente de curto condicional Icc", (f"{_v(gu['Ik_ka'], 1)} kA, condicionada aos disjuntores gerais -Q01/-Q02 do tipo especificado" if gu.get("Ik_ka") else
                                               "conforme o documento mestre")],
        ["Grau de proteção", f"{pnn.get('ip') or 'IP21'} externo; IP2X (IPXXB) nas partes vivas do barramento e da H1 com as portas abertas "
         "(porta traseira intertravada com os gerais: abre só sem tensão nos bornes traseiros dos módulos)"],
        ["Massa", f"{_v(pnn.get('peso_kg') or 0)} kg (com os módulos)"],
        ["Avisos", ("DUAS ALIMENTAÇÕES – desligar os 2 disjuntores do QGBT antes de intervir (placa na porta da frente E na porta "
                    "traseira)" if any(c.get("alim2") for c in pnn.get("colunas") or []) else "–")]], [90, 285]))
    E.append(PageBreak())

    # ===================== E09 – lista de material
    folha("Lista de material com código do item")
    E.append(P_("Mesma lista do RFQ da montadora; a coluna “Código do fabricante” a montadora preenche com o item que vai comprar e envia "
                "junto com o desenho H1 (ponto de espera)."))
    E.append(tab(["Item", "Grupo", "Descrição", "Referência", "Qtd", "Un.", "Código do fabricante"],
                 [[f"EX-{k:03d}", r[0], r[1], r[2], (_v(r[3], 1) if r[3] % 1 else _v(r[3])) if isinstance(r[3], float) else str(r[3]), r[4], ""]
                  for k, r in enumerate(D["orc"], start=1)], [16, 26, 190, 70, 12, 12, 40]))
    anx = [(t, f) for t, f in (anexos or []) if f and os.path.exists(f)]
    _ini = (_pags or [])[1:]                              # 1ª h1 = capa
    E[idx_pos:idx_pos] = [tab(["Folha", "Conteúdo"], [[(f"E{_ini[k]:02d}" if k < len(_ini) else "–"), t] for k, t in enumerate(folhas)]
                              + [[f"Anexo D{k}", f"{t} (folhas próprias, no fim deste documento)"] for k, (t, _) in enumerate(anx, start=1)], [30, 300])]
    doc.build(E)
    if _pags is None:                                    # 2ª passada: o índice com a folha real de início de cada parte
        return gerar(ped, res, pn, pasta, cod, versao, anexos, log, _pags=list(pags_))
    # ---- anexa os desenhos
    try:
        import pymupdf
        d0 = pymupdf.open(arq)
        for t, f in anx:
            d0.insert_pdf(pymupdf.open(f))
        d0.set_metadata({"title": f"Projeto executivo de montagem {cod}", "author": "Electric Service", "creator": "Electric Service",
                         "producer": "Electric Service"})
        tmp = arq + ".tmp"
        d0.save(tmp)
        d0.close()
        os.replace(tmp, arq)
    except Exception as ex:                              # noqa: BLE001
        log(f"   (anexos do executivo não juntados: {type(ex).__name__}: {ex})")
    x = _xlsx(D, os.path.join(pasta, f"Executivo_Listas_{cod}.xlsx"))
    log(f"   Projeto executivo de montagem: {len(D['barras'])} barras, {sum(len(b['furos']) for b in D['barras'])} furos, "
        f"{len(D['cabos'])} cabos de força/PE, {len(D['sinal'])} fios de sinal")
    return dict(pdf=arq, xlsx=x)


def _xlsx(D, arq):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Barras"
    ws.append(["Barra", "Fase", "Corte mm", "z ponta baixo", "z ponta cima"])
    for b in D["barras"]:
        ws.append([b["id"], b["fase"], b["L"], round(b["z_lo"]), round(b["z_hi"])])
    ws = wb.create_sheet("Furos")
    ws.append(["Furo", "Cota da ponta de baixo mm", "z piso mm", "Terminal na", "Uso"])
    for b in D["barras"]:
        for f in b["furos"]:
            ws.append([f["id"], round(f["z"]), round(f["z_abs"]), f["face"], f["uso"]])
    ws = wb.create_sheet("Suportes")
    ws.append(["Barramento", "z mm"])
    for a in D["apoios"]:
        for z in a["zs"]:
            ws.append([a["lado"], round(z)])
    ws = wb.create_sheet("Cabos força e PE")
    ws.append(["Fio", "Tipo", "De", "Para", "Seção mm²", "Corte mm", "Na barra"])
    for c in D["cabos"]:
        ws.append([c["fio"], c["tipo"], c["de"], c["para"], c["secao"], c["L"], c["face"]])
    ws = wb.create_sheet("Fiação sinal")
    ws.append(["Fio", "Tipo", "De", "Para", "Seção", "Cor", "Compr. estimado mm", "Função"])
    for l in D["sinal"]:
        ws.append([l["fio"], l["tipo"], l["de"], l["para"], l.get("secao"), l.get("cor"), None if l.get("tipo") == "Terminação" or str(l["fio"]).startswith("ETH") else _comp_sinal(l, D), l.get("potencial")])
    ws = wb.create_sheet("Material")
    ws.append(["Item", "Grupo", "Descrição", "Referência", "Qtd", "Un.", "Código do fabricante"])
    for k, r in enumerate(D["orc"], start=1):
        ws.append([f"EX-{k:03d}"] + list(r) + [""])
    wb.save(arq)
    return arq


# ----------------------------------------------------------------------------------------------------------- desenhos
def _base_flow():
    from reportlab.platypus import Flowable
    return Flowable


class _Elevacao(_base_flow()):
    """Elevação dos barramentos (vista por trás, sem escala de cópia – cotas valem): cada barra com a cota de cada furo a partir da
    ponta de baixo e os suportes."""

    def __init__(self, D, mm):
        super().__init__()
        self.D, self.mm = D, mm
        self.width, self.height = 380 * mm, 200 * mm

    def wrap(self, aw, ah):
        return min(self.width, aw), self.height

    def draw(self):
        c, mm, D = self.canv, self.mm, self.D
        grupos = {}
        for b in D["barras"]:
            grupos.setdefault(b["lado"], []).append(b)
        zmin = min(b["z_lo"] for b in D["barras"])
        zmax = max(b["z_hi"] for b in D["barras"])
        esc = (self.height - 20 * mm) / (zmax - zmin)
        x0 = 20 * mm
        for lado, bs in grupos.items():
            c.setFont("Helvetica-Bold", 8)
            c.drawString(x0, self.height - 6 * mm, f"Barramento {lado} {bs[0]['nome']} – fases na ordem vista pela FRENTE do painel")
            ap = next((a for a in D["apoios"] if a["lado"] == lado), None)
            for k, b in enumerate(bs):
                xb = x0 + k * 45 * mm
                y_ = lambda z: 8 * mm + (z - zmin) * esc     # noqa: E731
                c.setFillColorRGB(0.78, 0.47, 0.2)
                c.rect(xb, y_(b["z_lo"]), 4 * mm, (b["z_hi"] - b["z_lo"]) * esc, fill=1, stroke=1)
                c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica-Bold", 7)
                c.drawCentredString(xb + 2 * mm, y_(b["z_hi"]) + 2 * mm, f"{b['fase']} – {_v(b['L'])}")
                c.setFont("Helvetica", 5.5)
                for f in b["furos"]:
                    yy = y_(f["z_abs"])
                    c.circle(xb + 2 * mm, yy, 1.1 * mm, fill=0)
                    c.line(xb + 4 * mm, yy, xb + 7 * mm, yy)
                    c.drawString(xb + 7.5 * mm, yy - 1.8, f"{_v(f['z'])} {f['mod']}")
                c.drawString(xb - 1 * mm, y_(b["z_lo"]) - 3 * mm, "0")
            if ap:
                c.setStrokeColorRGB(0.48, 0.11, 0.11); c.setLineWidth(1.4)
                for z in ap["zs"]:
                    yy = 8 * mm + (z - zmin) * esc
                    c.line(x0 - 3 * mm, yy, x0 + (len(bs) - 1) * 45 * mm + 7 * mm, yy)
                c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.5)
            x0 += (len(bs)) * 45 * mm + 30 * mm
        c.setFont("Helvetica", 6.5)
        c.drawString(20 * mm, 1.5 * mm, "Traço vermelho = suporte isolante; círculo = furo do pino com a cota da ponta de baixo da barra (mm) e o módulo da derivação.")


class _PlantaAnteparo(_base_flow()):
    """v1.53.4: planta (corte horizontal) 1:5 do gabinete – barramentos, suportes, anteparos IP2X, barreira entre os gerais e portas."""

    def __init__(self, D, mm):
        super().__init__()
        self.D, self.mm = D, mm
        self.width, self.height = 380 * mm, 185 * mm

    def wrap(self, aw, ah):
        return min(self.width, aw), self.height

    def draw(self):
        c, mm, D = self.canv, self.mm, self.D
        s = mm / 5.0                                       # 1:5
        X0, Y0 = 25 * mm, 15 * mm
        W_, Dp = D["Wp"], D["Dp"]
        yy = lambda y: Y0 + (Dp - y) * s                   # noqa: E731 – frente em cima, traseira embaixo
        c.setFont("Helvetica-Bold", 9)
        c.drawString(X0, self.height - 6 * mm, "PLANTA – CORTE HORIZONTAL NA ALTURA DOS BARRAMENTOS (escala 1:5, frente em cima, traseira embaixo)")
        c.setLineWidth(0.8); c.rect(X0, Y0, W_ * s, Dp * s)
        c.setFont("Helvetica", 6)
        c.drawString(X0 + 12 * mm, yy(0) - 4 * mm, "FRENTE (porta)"); c.drawString(X0 + 12 * mm, yy(Dp) + 1.5 * mm, "TRÁS (porta traseira)")
        c.setFillColorRGB(0.85, 0.85, 0.85)
        for xc_ in (0, W_ - P3A.PERFIL):
            for yc_ in (0, Dp - P3A.PERFIL):
                c.rect(X0 + xc_ * s, yy(yc_ + P3A.PERFIL), P3A.PERFIL * s, P3A.PERFIL * s, fill=1)
        bb = D["bb"]
        for b in D["barras"]:
            c.setFillColorRGB(0.78, 0.47, 0.2)
            c.rect(X0 + b["x"] * s, yy(b["y"] + bb), float((D["B"] or {}).get("pacote") or 10) * s, bb * s, fill=1)   # v1.54.0: pacote real
        c.setFillColorRGB(0, 0, 0)
        for a_ in D["anteparos"]:
            c.setFillColorRGB(0.48, 0.11, 0.11)            # suportes
            ys_ = a_["y1"] if a_["sup_tras"] else a_["y0"] - 14
            c.rect(X0 + (a_["x0"] - 4) * s, yy(ys_ + 14), (a_["x1"] - a_["x0"] + 8) * s, 14 * s, fill=1)
            c.setStrokeColorRGB(0.1, 0.3, 0.8); c.setLineWidth(1.2)
            c.line(X0 + a_["xa"] * s, yy(a_["yi"]), X0 + a_["xb"] * s, yy(a_["yi"]))
            if a_["aba_e"]:
                c.line(X0 + a_["xa"] * s, yy(a_["yi"]), X0 + a_["xa"] * s, yy(a_["y_aba"]))
            if a_["aba_d"]:
                c.line(X0 + a_["xb"] * s, yy(a_["yi"]), X0 + a_["xb"] * s, yy(a_["y_aba"]))
            c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.5); c.setFillColorRGB(0.1, 0.3, 0.8); c.setFont("Helvetica", 5.5)
            for k_, t_ in enumerate((f"anteparo {a_['lado']}: face interna y {_v(a_['yi'])}", f"{round(a_['yi']) - round(a_['yv'])} mm de ar + 3 mm; "
                                     f"{_v(a_['folga_porta'])} mm até a porta", f"barras y {_v(a_['y0'])}–{_v(a_['y1'])}, x {_v(a_['x0'])}–{_v(a_['x1'])}")):
                y_t = yy(a_["y_aba"]) + (11 - 2.6 * k_) * mm
                if a_["lado"] == "E":
                    c.drawString(X0 + a_["xa"] * s, y_t, t_)
                else:
                    c.drawRightString(X0 + a_["xb"] * s, y_t, t_)
            c.setFillColorRGB(0, 0, 0)
        br = D.get("barreira")
        if br:
            c.setFillColorRGB(0.6, 0.6, 0.6)
            c.rect(X0 + br["x"] * s, yy(br["y1"]), br["e"] * s, (br["y1"] - br["y0"]) * s, fill=1)
            c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 5.5)
            c.drawString(X0 + (br["x"] + 10) * s, yy((br["y0"] + br["y1"]) / 2), f"barreira {_v(br['e'])} mm (z {_v(br['z0'])}–{_v(br['z1'])}) entre as H1 de -Q01 e -Q02")
        c.setFont("Helvetica", 6.5)
        c.drawString(X0 + W_ * s + 8 * mm, Y0 + 40 * mm, "Laranja = barras (fases)  |  vermelho = suportes isolantes")
        c.drawString(X0 + W_ * s + 8 * mm, Y0 + 35 * mm, "Azul = anteparo isolante IP2X (fundo + abas)  |  cinza = colunas e barreira")
        c.drawString(X0 + W_ * s + 8 * mm, Y0 + 30 * mm, "Coordenadas: x da lateral ESQUERDA vista pela frente; y da face da frente (mm)")


class _DetalheDeriv(_base_flow()):
    """Corte horizontal no furo de uma derivação, escala 2:1: barra, terminal, arruelas, porca, cabeça escareada e o ar até a outra fase."""

    def __init__(self, D, mm):
        super().__init__()
        self.D, self.mm = D, mm
        self.width, self.height = 380 * mm, 95 * mm

    def wrap(self, aw, ah):
        return min(self.width, aw), self.height

    def draw(self):
        c, mm, D = self.canv, self.mm, self.D
        B = D["B"]
        passo, e = float(B.get("passo") or 35), float(B.get("e") or 10)
        s = 2 * mm                                         # 2:1
        X0, Y0 = 30 * mm, 30 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(X0 - 15 * mm, self.height - 6 * mm, "CORTE NO FURO DA DERIVAÇÃO (escala 2:1) – vão com duas derivações desniveladas")
        for k, f in enumerate(("L2", "L3")):
            xb = X0 + k * passo * s
            c.setFillColorRGB(0.78, 0.47, 0.2); c.rect(xb, Y0, e * s, 25 * s, fill=1, stroke=1)
            c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica-Bold", 8); c.drawCentredString(xb + e * s / 2, Y0 + 26 * s, f)
        xb = X0                                            # derivação de L2 na face voltada para L3
        fe = FERRAGEM_DERIV_MM
        c.setFillColorRGB(0.85, 0.85, 0.85)
        c.rect(xb + e * s, Y0 + 7 * s, 4 * s, 11 * s, fill=1)          # palma do terminal (4)
        # v1.54.0 (banca 06 5.1): arruela cônica de mola DIN 6796 (≈ 2,6 mm – PREMISSA) + porca sextavada M8 (6,5 mm) = 13,1 mm
        c.rect(xb + (e + 4) * s, Y0 + 5 * s, 2.6 * s, 15 * s, fill=1)  # arruela cônica DIN 6796
        c.rect(xb + (e + 6.6) * s, Y0 + 7.5 * s, 6.5 * s, 10 * s, fill=1)   # porca sextavada M8
        c.setFillColorRGB(0.55, 0.55, 0.55)
        c.rect(xb, Y0 + 11 * s, (e + fe) * s, 3 * s, fill=1)           # pino M8 × 25 (ponta a 15 mm da face)
        c.rect(xb, Y0 + 9 * s, 1.5 * s, 7 * s, fill=1)                 # cabeça embutida, rente à face oposta
        c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 7)
        x_f = xb + (e + fe) * s
        x_b = X0 + passo * s
        c.line(x_f, Y0 - 4 * mm, x_b, Y0 - 4 * mm)
        c.drawCentredString((x_f + x_b) / 2, Y0 - 7.5 * mm, f"{passo - e - fe:.0f} mm de ar (≥ {DIST_ISOL_MM:g} mm)")
        c.line(xb, Y0 - 12 * mm, xb + passo * s, Y0 - 12 * mm)
        c.drawCentredString(xb + passo * s / 2, Y0 - 15.5 * mm, f"{passo:.0f} mm entre fases (centro a centro)")
        tx = X0 + 2.5 * passo * s
        for k, t in enumerate(["1 – pino M8 × 25 prensado de cabeça embutida (ver \"Pino\" na tabela), cabeça rente à face OPOSTA ao terminal",
                               "2 – barra Cu 10 mm, furo conforme o catálogo do pino (PREMISSA)",
                               f"3 – terminal tubular {D.get('sec_ramal') or 70} mm² furo M8 (palma ≤ 4 mm)",
                               f"4 – arruela cônica de mola M8 DIN 6796 (≈ 2,6 mm) + porca sextavada M8 classe 8 (6,5 mm) – torque {TORQUE_DERIV_NM:g} N·m, marcar",
                               f"Ponta do pino: {fe:g} mm acima da face da barra (≈ 1,9 mm acima da porca)", f"Derivação da outra fase do mesmo vão: {P3A.DERIV_DZ:.0f} mm "
                               "acima/abaixo (nunca frente a frente)", "Cabo chega pelo lado dos módulos (E: por trás da barra; D: pela frente), tubo voltado para o módulo, sem tração"]):
            c.drawString(tx, Y0 + 45 * mm - k * 5 * mm, t)
