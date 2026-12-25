"""v1.50.0 (REQ-ATV-023) – RFQ à MONTADORA do painel do filtro ativo (AHF ou SVG em rack), em português, no padrão RTM-QEE.

Pedido do engenheiro (23/12/2026): "um rfq em pt para a empresa que fará a montagem no Brasil do painel com os módulos chineses de
ahf ou sgv e ihm e demais itens, ... seguindo a et que a fraport enviaram ... essa et de montagem do painel pode e deve virar padrão".

Conteúdo (fonte única – nada é reescrito à mão):
  * escopo em três colunas: montadora × Electric × fabricante dos módulos (módulos + IHM + acessórios, entregues pela Electric);
  * dados do projeto e do local (res, pn, clima da sala);
  * matriz dos requisitos da ET do cliente (ped.req_cliente: item, requisito, referência) com o que a montadora deve atender;
  * especificação do painel, montagem dos módulos, TC/comunicação e ensaios: as MESMAS seções da ET de painel (doc_ativo.secao_painel
    e secao_montagem), capturadas e escritas no modelo RTM;
  * lista de material (painel_ativo.lista_material), documentação (data book), embalagem/transporte, prazo, garantia, instalação
    em campo (opcional), conteúdo da proposta e pontos em aberto;
  * anexos: unifilar, vistas, montagem 2D cotada, 3D, esquema elétrico e etiquetas (PDF), com marcadores.
Nenhum outro fabricante de filtro ativo é citado (doc_mestre.neutro com o fabricante do projeto).
"""
from __future__ import annotations

import datetime as _dt
import os

from . import rtm_rfq as RR


# --------------------------------------------------------------------------------------------- captura das seções da ET
def _capturar(fn, *args, **kw):
    """Roda uma seção escrita para python-docx (d.add_heading / _bullets / _tabela) e devolve os itens neutros:
    ('h', nível, texto) | ('p', texto) | ('b', texto) | ('t', linhas)."""
    from . import documentos as DOC
    rec = []

    class _Run:
        def __getattr__(self, _n):
            return lambda *a, **k: self

    class _Par:
        def add_run(self, *a, **k):
            return _Run()

        def __getattr__(self, _n):
            return _Run()

    class _D:
        def add_heading(self, t, level=1):
            rec.append(("h", level, str(t)))
            return _Par()

        def add_paragraph(self, t="", style=None):
            if str(t).strip():
                rec.append(("b" if style and "Bullet" in str(style) else "p", str(t)))
            return _Par()

    b0, t0 = DOC._bullets, DOC._tabela
    DOC._bullets = lambda d, itens, *a, **k: rec.extend(("b", str(x)) for x in itens)
    DOC._tabela = lambda d, cab, linhas, larg=None, *a, **k: rec.append(("t", [list(map(str, cab))] + [list(map(str, l)) for l in linhas]))
    try:
        out = fn(_D(), *args, **kw)
    finally:
        DOC._bullets, DOC._tabela = b0, t0
    return rec, out


def _escrever(D, rec, num0):
    """Itens capturados → modelo RTM, renumerando os títulos de nível 1 a partir de num0. Devolve o próximo número."""
    import re
    n = num0 - 1
    pula = False
    for it in rec:
        # memória de engenharia (decisões e verificações) fica no memorial; a montadora recebe a especificação
        if it[0] == "p" and it[1].strip().lower().startswith("verificações do painel"):
            pula = True
            continue
        if it[0] == "t" and (pula or (it[1] and it[1][0] and it[1][0][0].strip() == "Decisão")):
            pula = False
            continue
        if it[0] == "h":
            n += 1
            tx = re.sub(r"^\d+\.\s*", "", it[2])
            D.titulo(2, str(n), tx, quebra=False)
        elif it[0] == "p":
            D.par(it[1], negrito=it[1].rstrip().endswith(":"))
        elif it[0] == "b":
            D.item(it[1])
        elif it[0] == "t":
            linhas = it[1]
            nc = max(len(r) for r in linhas)
            D.tabela(linhas, [480 / nc] * nc)
    return n + 1


# --------------------------------------------------------------------------------------------- conteúdo
def _req_padrao(ped):
    """Requisitos que valem para todo painel de filtro ativo (quando a ET do cliente não diz nada diferente)."""
    return [
        dict(item="Normas", requisito="Painel conforme NBR IEC 61439-1/-2, instalação conforme NBR 5410 e segurança conforme NR-10.",
             ref="padrão Electric"),
        dict(item="Grau de proteção", requisito="Compatível com o local de instalação (ver dados do projeto); IP2X nas partes vivas com "
             "as portas abertas.", ref="padrão Electric"),
        dict(item="Comunicação", requisito="Bornes e cabo para a interface de comunicação dos módulos/IHM com o supervisório do cliente "
             "(protocolo conforme o fabricante dos módulos).", ref="padrão Electric"),
        # v1.54.0 (banca H9/H10): verificações de projeto que NÃO podem ser por cálculo neste painel
        dict(item="Verificação de projeto – temperatura", requisito="Elevação de temperatura (§10.10) por ensaio (§10.10.2) ou derivação de "
             "projeto ensaiado (§10.10.3); o cálculo do §10.10.4 não se aplica (ventilação forçada pelos módulos, circuitos > 630 A). "
             "RDF 1,0.", ref="NBR IEC 61439-1 §10.10"),
        dict(item="Verificação de projeto – curto-circuito", requisito="Sistema de barras e suportes com ensaio declarado ou comparação "
             "com projeto de referência ensaiado (tab. 13); I²t e crista deixados passar pelos gerais ≤ os do ensaio de referência.",
             ref="NBR IEC 61439-1 §10.11"),
    ]


def _para(r, quem):
    """Requisito da ET do cliente vale para quem? campo 'para': montadora | instalacao | ambos (padrão ambos)."""
    p = str(r.get("para", "") or ("instalacao" if str(r.get("campo", "")).lower() in ("1", "sim", "true") else "ambos")).lower()
    return p in ("ambos", quem)


def _matriz(ped):
    lin = [["#", "Requisito do cliente", "O que a montadora deve atender", "Referência"]]
    reqs = [r for r in (getattr(ped, "req_cliente", None) or []) if _para(r, "montadora")] or _req_padrao(ped)
    for k, r in enumerate(reqs, 1):
        lin.append([str(k), r.get("item", ""), r.get("requisito", ""), r.get("ref", "")])
    return lin


def _so_filtros(s):
    """Montadora: tira só os fabricantes de filtro ativo e as linhas de produto deles; marcas de componentes ficam (referência
    de mercado para o orçamento)."""
    import re
    from . import doc_mestre as DM
    if not s or not isinstance(s, str) or not DM.FAB_ALVO:
        return s
    for rx, _en, pt in DM._NEUTRO_ESTRITO[:4]:
        s = re.sub(rx, pt, s)
    alvo = re.sub(r"\W", "", DM.FAB_ALVO).lower()
    for f in DM.FABRICANTES_FILTRO:
        if re.sub(r"\W", "", f).lower() != alvo and f.lower() in s.lower():
            s = re.sub(re.escape(f), "fabricante", s, flags=re.I)
    return s


def _pt(t):
    """Texto livre do pedido num documento em português: Brazil → Brasil (v1.53.1, auditoria RFQ)."""
    import re
    return re.sub(r"(?i)\bbrazil\b", "Brasil", str(t or ""))


def _loc(local):
    """PORTO ALEGRE - RS → Porto Alegre – RS (documento em português: Brazil → Brasil)."""
    import re
    c, _, uf = str(local).partition(" - ")
    uf = re.sub(r"(?i)\bbrazil\b", "Brasil", uf)
    uf = uf[:2].upper() + uf[2:] if len(uf) > 2 else uf.upper()
    return c.title() + (f" – {uf}" if uf else "")


def gerar(ped, res, pn, pasta, cod, versao="", anexos=None, log=print):
    """Gera RFQ_Montadora_<cod>.docx e .pdf em `pasta`. anexos: [(título, arquivo PDF)]. Devolve o caminho do PDF (ou do docx)."""
    import docx
    import pymupdf
    from . import doc_ativo as DA, doc_mestre as DM, painel_ativo as PA, relatorio_final as RF
    esc = res["escolha"]
    m = esc["modulo"]
    tipo = "SVG" if str(getattr(ped, "tipo", "")).lower() == "svg" else "AHF"
    nome_eq = "compensador estático de reativos (SVG)" if tipo == "SVG" else "filtro ativo de harmônicas (AHF)"
    fab = {"COEPOWER": "CoePower"}.get(str(ped.fabricante).upper(), str(ped.fabricante).title())
    mont_nome = (getattr(ped, "montadora", "") or "").strip()
    mont = mont_nome or "Montadora de painéis"
    cli = (getattr(ped, "cliente", "") or "").upper()
    local = (getattr(ped, "local", "") or getattr(ped, "cidade", "") or "PORTO ALEGRE - RS").upper()
    hoje = _dt.date.today()
    _I = int(round(float(esc.get("I_total") or 0)))
    cod_doc = f"RFQ-MONT-{_I}-{ped.tensao_v:g}"    # v1.53.1: ≤ 17 caracteres – cabe no campo do cabeçalho RTM (antes saía cortado)
    fab_ant = DM.FAB_ALVO
    DM.FAB_ALVO = ped.fabricante
    neutro = _so_filtros                     # v1.52.0: montadora precisa das marcas de componentes; sai só fabricante de filtro
    RF_mod = RF.MODELO
    RF.MODELO = RR.MODELO
    try:
        d = RF._preparar_modelo(cod_doc, "MONTAGEM DO PAINEL", cli, local, hoje,
                                ["PEDIDO DE COTAÇÃO – MONTAGEM DO PAINEL", f"{cli} – {local.replace(' - ', '/')}",
                                 f"{tipo} – {esc['n']} × {m['modelo']} – {ped.tensao_v:g} V {ped.freq_hz:g} Hz"])
    finally:
        RF.MODELO = RF_mod
    RR.ajustar_capa(d, mont, "pt", hoje)
    D = RR._Doc(d, "pt", neutro)
    dim, pr, tm = pn["dim_mm"], pn["protecao"], pn["termica"]
    n_gab = len([c for c in (pn.get("colunas") or []) if c.get("tipo") == "modulos"]) or len(pn.get("gabinetes") or [1])   # v1.52.0: gabinetes FÍSICOS
    alim2 = any(c.get("alim2") for c in (pn.get("colunas") or []))
    tl = DA.temperatura_local(ped, res) or {}
    try:
        try:
            D.titulo(1, "1", "Apresentação")
            D.par(f"Prezada equipe{(' ' + mont) if mont_nome else ''}, agradecemos desde já a atenção. Pedimos a sua cotação para a montagem do painel do "
                  f"{nome_eq} do projeto {cli} ({_loc(local)}), com {esc['n']} módulos {m['modelo']} em rack e a IHM"
                  + ("" if getattr(ped, "marca_oculta", False) else f" do fabricante {fab}") + ", que a Electric entrega na sua fábrica. Este documento reúne o escopo, os requisitos do cliente final, a "
                  "especificação do painel, a lista de material, os ensaios e a documentação; os desenhos estão nos anexos. Onde a sua "
                  "experiência indicar um caminho melhor, a sua sugestão é bem-vinda – basta registrar na proposta como alternativa.")
            if getattr(ped, "et_cliente", ""):
                D.par(f"Documento de referência do cliente: {ped.et_cliente}. Os requisitos dele que tocam o painel estão na seção 4.")

            D.titulo(1, "2", "Escopo de fornecimento", quebra=True)
            D.tabela([["Montadora (esta cotação)", "Electric", ("Módulos e IHM (fornecimento Electric)" if getattr(ped, "marca_oculta", False) else f"Fabricante dos módulos ({fab})")],
                      ["Gabinete" + ("s" if n_gab > 1 else "") + (", estrutura, placa frontal e trilhos dos módulos, portas, barramentos, " if (m.get("desenho_rack") or {}).get("recorte_mm")
                          else ", estrutura, montantes, trilhos e tampas cegas dos módulos, portas, barramentos, ")
                       + ("disjuntores gerais (um por alimentador)" if PA.mesmo_gabinete(pn) or len(pn.get("gabinetes") or []) > 1 else "disjuntor geral")
                       + ", bornes "
                       "seccionáveis de TC e de RS485, cabos e fiação internos de força e de sinal, canaletas, portas perfuradas, identificação, montagem "
                       "mecânica e ligação dos módulos e da IHM, ensaios de rotina (IEC 61439-2 cap. 11), embalagem, transporte até o "
                       "local e documentação da montagem.",
                       f"Projeto do painel e da instalação; entrega dos {esc['n']} módulos e da IHM na montadora; acompanhamento do "
                       "ensaio de aceitação em fábrica (TAF); parametrização, comissionamento e relação com o cliente final.",
                       f"{esc['n']} módulos {m['modelo']} em rack, a IHM e os acessórios dos módulos e da IHM (kit de rack, cabos de "
                       "comunicação), com o manual de instalação. Não fazem parte desta cotação."]],
                     [160, 160, 160])
            D.par("Itens que a montadora não deve cotar: os módulos, a IHM e os acessórios do fabricante dos módulos; os TCs do QGBT, "
                  "os cabos de força e de TC entre o QGBT e o painel e a instalação no local (cotados em RFQ próprio de instalação).",
                  pequeno=True)

            D.titulo(1, "3", "Dados do projeto", quebra=True)
            _cu = ((res.get("eletrico") or {}).get("curto") or {})
            Ik3 = float(_cu.get("Ik_ka") or 0)
            c_max = float(_cu.get("c_max") or 1.1)           # v1.53.1: o mesmo fator c da memória de cálculo (antes texto fixo 1,05)
            _v = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")      # noqa: E731
            dados = [["Item", "Valor"],
                     ["Cliente / local", f"{cli} – {_loc(local)}"],
                     ["Equipamento", f"{nome_eq} – {esc['n']} × {m['modelo']} ({esc.get('I_total', 0):.0f} A)"],
                     ["Sistema elétrico", f"{ped.tensao_v:g} V, {ped.freq_hz:g} Hz, trifásico"
                      + (" sem neutro (3F + PE)" if not getattr(ped, "neutro", False) else " com neutro")],
                     ["Curto-circuito no ponto de ligação", (f"Ik3 máx. {_v(Ik3, 1)} kA (IEC 60909, c = {_v(c_max, 2)}); disjuntores do painel com Icu ≥ "
                                                             f"{pr['geral']['Icu_ka']} kA" if Ik3 else f"Icu ≥ {pr['geral']['Icu_ka']} kA")],
                     ["Painel", f"{n_gab} gabinete{'s' if n_gab > 1 else ''}, {dim['largura']:.0f} × {dim['profundidade']:.0f} × {dim['altura']:.0f} mm "
                                f"(L × P × A), mais base de {dim.get('base', 100)} mm; peso ≈ {pn['peso_kg']} kg com os módulos"],
                     *([["Alimentação do gabinete", "2 alimentadores no mesmo gabinete: 2 disjuntores gerais embaixo, lado a lado, cada um com manopla "
                         "rotativa na porta e intertravamento (a porta só abre com OS DOIS em OFF), cada um com o seu barramento vertical traseiro "
                         "(metade dos módulos), barreira isolante entre os dois barramentos, tampa IP2X nos bornes de entrada, porta "
                         "traseira intertravada com os 2 gerais e placa \"DUAS ALIMENTAÇÕES – desligar os 2 disjuntores do QGBT antes de "
                         "intervir\" na porta da frente e na traseira"]] if alim2 else []),
                     ["Perdas totais (calor para a sala)", f"{tm['perdas_w']['total'] / 1000:.2f} kW".replace(".", ",")],
                     ["Grau de proteção", pn["ip"]],
                     ["Local de instalação", ((f"sala abrigada sem climatização; ar na entrada dos módulos de {tl.get('ar_min', 0):.0f} a "
                                               f"{tl.get('ar_max', 0):.0f} °C no ano típico e até {tl.get('ar_max_ext', 0):.0f} °C no "
                                               "ano extremo") if tl else "abrigado (confirmar as condições com a Electric)")],
                     ["Entrega", _pt(getattr(ped, "destino_entrega", "")) or "a combinar"]]
            D.tabela(dados, [150, 330])

            D.titulo(1, "4", "Requisitos do cliente final que tocam o painel", quebra=True)
            D.par("Cada linha precisa de resposta na proposta: atende, atende com alternativa (descrever) ou não atende.")
            D.tabela(_matriz(ped), [20, 110, 270, 80])

            rec, _ = _capturar(DA.secao_painel, ped, res, pn, num=5)
            D.quebra()
            num = _escrever(D, rec, 5)
            rec, _ = _capturar(DA.secao_montagem, ped, res, pn, num)
            num = _escrever(D, rec, num)

            D.titulo(1, str(num), "Lista de material da montadora (para o orçamento)", quebra=True)
            LO = PA.lista_orcamento(ped, res, pn)      # v1.52.0: quantidades da geometria + referência de mercado
            if LO:
                D.par("Cotar item por item, na ordem abaixo, para as propostas serem comparáveis. Quantidades marcadas como "
                      "estimadas saem do desenho 2D/3D: a montadora confirma no 2D cotado e informa a quantidade que cotou.")
                D.tabela([["Item", "Grupo", "Especificação técnica", "Referência de mercado / norma", "Qtd", "Un."]]
                         + [[str(i + 1), g, a, rf, (f"{q:g}".replace(".", ",") if isinstance(q, (int, float)) else str(q)), u] for i, (g, a, rf, q, u) in enumerate(LO)],
                         [22, 55, 233, 110, 35, 25])
            else:
                L = [x for x in PA.lista_material(ped, res, pn)            # TCs do QGBT e cabos deles: RFQ da instalação
                     if "(instalado no QGBT)" not in x[0] and not x[0].startswith("Cabo de sinal dos TC")]
                D.tabela([["Item", "Descrição", "Qtd", "Un."]] + [[str(i + 1), a, str(q), u] for i, (a, q, u) in enumerate(L)],
                         [30, 370, 40, 40])
            D.par("Não cotar: módulos, IHM e acessórios deles (fornecimento Electric); TCs do QGBT, cabos QGBT → painel e instalação no "
                  "local (RFQ de instalação). Marcas são referência de mercado: a montadora pode propor equivalentes, indicando marca e "
                  "modelo na proposta para aprovação. A lista por tag (bornes, cabos, etiquetas) segue nas planilhas anexas.",
                  pequeno=True)
            num += 1

            # v1.54.0 (banca H9/H10): verificações de projeto exigidas – a montadora é o fabricante do conjunto (NBR IEC 61439-1 §3.10.2)
            D.titulo(1, str(num), "Verificações de projeto exigidas da montadora (NBR IEC 61439-1 cap. 10)", quebra=True)
            _P = (pn.get("termica") or {}).get("perdas_w", {}).get("total", 0) / 1000
            _amb = float(tl.get("ar_max_ext") or getattr(ped, "amb_c", 0) or 0)
            _gu = ((res.get("eletrico") or {}).get("curto") or {}).get("geral_unico") or {}
            for t in [("Elevação de temperatura (§10.10): verificação de projeto PENDENTE – só por ensaio (§10.10.2) ou derivação de "
                       "projeto ensaiado (§10.10.3). O cálculo (§10.10.4) não se aplica: a ventilação é forçada pelos ventiladores dos "
                       "módulos, os circuitos passam de 630 A e o calor não é uniforme. Condições: "
                       + f"{_P:.1f} kW de perdas internas, RDF 1,0 (todos os módulos operam juntos e continuamente)".replace(".", ",")
                       + (f", ar ambiente de projeto até {_amb:.0f} °C – acima das condições normais do §7.1 (40 °C máx., média de 24 h "
                          "≤ 35 °C): condição especial acordada pelo §7.2" if _amb > 40 else
                          f", ar ambiente de projeto até {_amb:.0f} °C (condições normais do §7.1)" if _amb else "")
                       + ". Informar na proposta qual caminho será usado e o relatório de referência."),
                      ("Suportabilidade ao curto-circuito (§10.11): verificação de projeto PENDENTE – sistema de barras e suportes com "
                       "ensaio declarado pelo fabricante do sistema ou comparação com projeto de referência ensaiado pela tab. 13 (mesmo "
                       "suporte, passo igual ou maior, vão igual ou menor, mesma seção ou maior), com I²t e crista deixados passar pelos "
                       "gerais ≤ os do ensaio de referência"
                       + (f" (Icc presumida {_gu.get('Ik_ka', 0):.1f} kA, crista {_gu.get('ip_ka', 0):.0f} kA)".replace(".", ",") if _gu.get("Ik_ka") else "")
                       + ". O cálculo Electric pela IEC 60865-1 (passo, vão, força no apoio) é pré-dimensionamento, não verificação. "
                       "Suportes especificados por Ipk ensaiado, passo, vão, CTI e escoamento (lista de material); apoio da ligação H1 a ≤ "
                       "100 mm do borne do geral e vão ≤ 200 mm."),
                      ("Demais verificações (§10.2 a §10.9, §10.12 e §10.13): materiais, grau de proteção (IP2X com a esfera de 12,5 mm e o "
                       "dedo de prova), distâncias de isolação e de escoamento, proteção contra choque (porta traseira intertravada com os "
                       "gerais), incorporação de componentes, circuitos internos, terminais externos, dielétrico, EMC (ambiente A) e "
                       "operação mecânica dos intertravamentos."),
                      "Entregar com a proposta a forma de verificação de cada item e, com o painel, os relatórios e a declaração de conformidade."]:
                D.item(t)
            num += 1

            D.titulo(1, str(num), "Ensaios e aceitação em fábrica (TAF)", quebra=True)
            for t in ["Ensaio de aceitação em fábrica com a presença da Electric, agendado com 5 dias úteis de antecedência; o cliente final "
                      "pode acompanhar.",
                      "Ensaios de rotina da NBR IEC 61439-2 (cap. 11): inspeção visual, de fiação e de identificação; grau de proteção "
                      "(esfera de 12,5 mm nas portas perfuradas, dedo de prova nos anteparos e nas passagens dos ramais – 11.2); "
                      "intertravamento da porta traseira com os gerais (11.8); continuidade do PE; "
                      "torque marcado; tensão aplicada e resistência de isolamento com os módulos desconectados.",
                      ("Conferência da fiação de TC dos bornes -X1 ao módulo mestre (S1/S2 de cada fase, sequência L1-L2-L3, ponte de "
                       "curto dos bornes fechada – a polaridade dos TCs do QGBT é conferida no comissionamento, com carga), da CAN entre "
                       "os módulos (cadeia, resistores de terminação 120 Ω nas pontas) e da RS485 da IHM (terminação nas 2 pontas: ≈ 60 Ω "
                       "entre A e B com a cadeia desligada) e dos endereços; "
                       if str(m.get("tecnologia") or "") == "SiC" else
                       "Conferência da fiação e do laço de TC pelos bornes -X1 (a polaridade dos TCs do QGBT é conferida no "
                       "comissionamento, com carga), da cadeia RS485 da IHM e dos endereços dos módulos; ")
                      + "funcionamento da IHM com todos os módulos e da comunicação Modbus (RS485 e TCP) com a supervisão (sem "
                      "comando externo: tudo pela IHM).",
                      "Relatório de ensaios assinado pelo responsável técnico da montadora, com os instrumentos usados e a calibração."]:
                D.item(t)
            num += 1

            D.titulo(1, str(num), "Documentação a entregar")
            docs = ["Desenhos as built (unifilar, esquema elétrico, vistas e montagem) em PDF e DWG/DXF.",
                    "Lista de material com marca, modelo e quantidade; catálogos e certificados dos componentes.",
                    "Relatório dos ensaios de rotina e do TAF; fotos do interior e das plaquetas.",
                    "Relatórios das verificações de projeto (§10.10 e §10.11 por ensaio, derivação ou projeto de referência ensaiado) e "
                    "declaração de conformidade com a NBR IEC 61439-1/-2.",
                    "Certificado de garantia da montagem e ART da montagem do painel.",
                    "Lista de peças de reposição recomendadas dos componentes do painel, com fornecedores."]
            if any("data book" in (r.get("requisito", "") + r.get("item", "")).lower() for r in (getattr(ped, "req_cliente", None) or [])):
                docs.append("Toda a documentação acima organizada para o data book do cliente final (índice e arquivos digitais).")
            for t in docs:
                D.item(t)
            num += 1

            D.titulo(1, str(num), "Embalagem, transporte e entrega")
            for t in [f"Entrega: {_pt(getattr(ped, 'destino_entrega', '')) or 'a combinar'}, com frete e seguro incluídos no preço "
                      "(transporte até o local faz parte do escopo da seção 2).",
                      "Transporte em pé, sobre base de madeira, com proteção contra umidade e impacto. Os módulos vão MONTADOS e "
                      "ligados no painel (o TAF é feito com eles), travados nos trilhos e nas orelhas para o transporte; a instaladora "
                      "só movimenta o painel completo no local.",
                      "Olhais de içamento e indicação do centro de gravidade e do peso na embalagem."]:
                D.item(t)
            num += 1

            D.titulo(1, str(num), "Prazo e garantia")
            pz = int(getattr(ped, "prazo_cliente_dias", 0) or 0)
            gm = int(getattr(ped, "garantia_meses", 0) or 0)
            D.item("Prazo de fabricação em dias corridos a partir da aprovação dos desenhos e da chegada dos módulos à montadora."
                   + (f" O prazo total da obra pelo cliente final é de {pz} dias, por isso o prazo de fabricação pesa na escolha." if pz else ""))
            D.item(f"Garantia da montagem de no mínimo {gm} meses a partir do aceite do cliente final, cobrindo materiais e mão de obra "
                   "do painel." if gm else "Garantia da montagem: informar o prazo e as condições.")
            num += 1

            D.titulo(1, str(num), "O que pedimos na proposta", quebra=True)
            for t in ["Preço por item da lista de material da seção acima (na mesma ordem e numeração), com marca e modelo de cada "
                      "componente, e da mão de obra de montagem, com impostos destacados.",
                      "Resposta à matriz de requisitos da seção 4 (atende / alternativa / não atende).",
                      *([f"Preço base com o gabinete de {dim['profundidade']:.0f} mm de profundidade e, como OPÇÃO, o adicional para "
                         f"{dim['profundidade'] + 100:.0f} mm (se o desenho de rack do fabricante dos módulos pedir câmara fria maior "
                         "na frente – a Electric confirma antes do pedido)."] if float(dim.get("profundidade") or 0) < 900 else []),
                      "Desvios em relação a esta especificação e marcas equivalentes propostas.",
                      "Prazo de fabricação, condições de pagamento, validade da proposta e garantia."]:
                D.item(t)
            num += 1

            pend = [p_ for p_ in (getattr(ped, "pendencias", None) or []) if isinstance(p_, str)]
            if pend:
                D.titulo(1, str(num), "Pontos em aberto do projeto")
                D.par("Estes pontos ainda estão sendo fechados com o cliente; podem ajustar a lista de material antes do pedido de compra.")
                for t in pend:
                    D.item(t)
                num += 1

            tit = [t for t, _ in (anexos or [])]
            if tit:
                D.titulo(1, "A", "Anexos", quebra=True)
                D.par("Os desenhos a seguir fazem parte desta especificação; os marcadores do PDF abrem cada um. As planilhas e os "
                      "arquivos DWG/DXF/QET seguem junto com este documento.")
                for i, t in enumerate(tit, 1):
                    D.item(f"A.{i} – {t}")
        finally:
            DM.FAB_ALVO = fab_ant
        arq = os.path.join(pasta, f"RFQ_Montadora_{cod}.docx")
        d.save(arq)
    except Exception:
        raise
    return finalizar(D, arq, anexos, cod_doc, "Pedido de cotação – montagem do painel", "RFQ da montadora", log)


def finalizar(D, arq, anexos, cod_doc, assunto, rotulo, log=print):
    """docx RTM → PDF (Word), sumário com páginas (3 passadas), anexos PDF com marcadores. Devolve o PDF (ou o docx sem Word)."""
    import docx
    import pymupdf
    from . import relatorio_final as RF
    if os.name != "nt":
        log(f"   {rotulo}: {os.path.basename(arq)} (PDF só com o Word no Windows)")
        return arq
    pdf = os.path.splitext(arq)[0] + ".pdf"
    tmp = os.path.splitext(arq)[0] + "._corpo.pdf"

    def _ent(pags):
        return [(1 if nv == 1 else 2, (f"{nu}  {ti}" if nu else ti).upper(), pags.get((nv, nu, ti), "")) for nv, nu, ti in D.toc
                if nv <= 2]
    try:
        RR._pdf_word(arq, tmp)
        pags, _ = RR._paginas(tmp, D.toc)
        dd = docx.Document(arq)
        RF._sumario_estatico(dd, _ent(pags))
        RR._refazer_sumario(dd, _ent(pags))
        dd.save(arq)
        for _ in range(2):
            RR._pdf_word(arq, tmp)
            pags, n_corpo = RR._paginas(tmp, D.toc)
            dd = docx.Document(arq)
            RR._refazer_sumario(dd, _ent(pags))
            dd.save(arq)
        RR._pdf_word(arq, tmp)
        pags, n_corpo = RR._paginas(tmp, D.toc)
        out = pymupdf.open(tmp)
        marc = [[min(nv, 3), (f"{nu} {ti}" if nu else ti)[:90], p] for (nv, nu, ti), p in sorted(pags.items(), key=lambda x: x[1])]
        n_an = 0
        for t, f in (anexos or []):
            if f and os.path.exists(f):
                ini = out.page_count + 1
                src = pymupdf.open(f)
                out.insert_pdf(src)
                src.close()
                marc.append([1, t[:90], ini])
                n_an += 1
        out.set_toc(marc)
        try:
            out.rewrite_images(dpi_threshold=160, dpi_target=150, quality=80)
        except Exception:                                       # noqa: BLE001
            pass
        out.set_metadata({"title": cod_doc, "author": "Electric Service", "subject": assunto})
        out.save(pdf, garbage=4, deflate=True)
        out.close()
        os.remove(tmp)
        log(f"   {rotulo} (RTM-QEE): {os.path.basename(pdf)} – corpo {n_corpo} folhas + {n_an} anexos; Word: {os.path.basename(arq)}")
        return pdf
    except Exception as ex:                                     # noqa: BLE001
        log(f"   ({rotulo} em PDF não gerado – {type(ex).__name__}: {ex}; fica o Word {os.path.basename(arq)})")
        return arq
