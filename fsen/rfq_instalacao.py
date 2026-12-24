"""v1.50.0 (REQ-ATV-024) – RFQ da INSTALAÇÃO NO LOCAL do painel do filtro ativo (AHF ou SVG), em português, padrão RTM-QEE.

Pedido do engenheiro (23/12/2026): "uma rfq em pt para a instalação ... instalação no local, posicionamento, cabos de força, djs no
qgbt da fraport, leitos, tcs, cabos dos tcs, tudo que envolver a instalação ... fornecendo todo o material de instalação ... nesse
projeto fraport é turnkey ... separar em 3 rfqs" (fabricante dos módulos × montadora do painel × instaladora).

Fonte única: os valores vêm da memória elétrica (res['eletrico']: alimentadores, disjuntor do QGBT, curto, TC), do painel (pn), do
pedido (distâncias – PREMISSA até a vistoria –, requisitos da ET do cliente com para='instalacao'|'ambos', fotos e documentos do
cliente). Nenhum fabricante de filtro ativo além do escolhido é citado.
"""
from __future__ import annotations

import datetime as _dt
import io
import os
import re
import zipfile

from . import rtm_rfq as RR
from . import rfq_montadora as RM


def _so_filtros(s):
    """Instaladora: tira só os OUTROS fabricantes de filtro ativo (e as linhas de produto deles); marcas de componentes e do
    equipamento existente do cliente (ex.: disjuntores do QGBT) ficam, porque a instaladora precisa delas para cotar."""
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


def fotos_pdf(ped, arq_pdf):
    """Fotos de campo (pasta ou .zip, só leitura) → PDF com 2 fotos por folha e legenda. ped.fotos_campo = {origem, legendas}."""
    import pymupdf
    from PIL import Image, ImageOps
    fc = getattr(ped, "fotos_campo", None) or {}
    org, leg = fc.get("origem", ""), fc.get("legendas") or {}
    if not org or not os.path.exists(org) or not leg:
        return None
    imgs = []
    if org.lower().endswith(".zip"):
        z = zipfile.ZipFile(org)
        for n in leg:
            if n in z.namelist():
                imgs.append((n, z.read(n)))
    else:
        for n in leg:
            f = os.path.join(org, n)
            if os.path.exists(f):
                imgs.append((n, open(f, "rb").read()))
    if not imgs:
        return None
    doc = pymupdf.open()
    W, H = 595, 842
    ff = next((f for f in (r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if os.path.exists(f)), None)
    fk = dict(fontname="F0", fontfile=ff) if ff else dict(fontname="helv")
    for k in range(0, len(imgs), 2):
        pg = doc.new_page(width=W, height=H)
        pg.insert_text((40, 40), "Levantamento de campo – fotos do local", fontsize=11, **fk)
        for j, (n, b) in enumerate(imgs[k:k + 2]):
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGB")
            im.thumbnail((1400, 1400))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=72)
            y0 = 55 + j * 390
            esc_ = min((W - 80) / im.width, 340 / im.height)
            w_, h_ = im.width * esc_, im.height * esc_
            r = pymupdf.Rect((W - w_) / 2, y0, (W + w_) / 2, y0 + h_)
            pg.insert_image(r, stream=buf.getvalue())
            pg.insert_textbox(pymupdf.Rect(40, y0 + h_ + 4, W - 40, y0 + h_ + 34), f"{n}: {leg[n]}", fontsize=8.5,
                              align=1, **fk)
    doc.save(arq_pdf, garbage=4, deflate=True)
    return arq_pdf


def docs_cliente(ped, pasta):
    """Documentos do cliente (ex.: unifilar do QGBT) copiados de pasta/zip (só leitura). ped.anexos_cliente = [{titulo, origem, membro}]."""
    out = []
    for a in (getattr(ped, "anexos_cliente", None) or []):
        org, mb, tit = a.get("origem", ""), a.get("membro", ""), a.get("titulo", "Documento do cliente")
        if not org or not os.path.exists(org):
            continue
        dst = os.path.join(pasta, "_" + re.sub(r"[^\w.-]", "_", os.path.basename(mb or org)))
        if mb:
            with zipfile.ZipFile(org) as z, open(dst, "wb") as fh:
                fh.write(z.read(mb))
        else:
            with open(org, "rb") as fi, open(dst, "wb") as fh:
                fh.write(fi.read())
        out.append((tit, dst))
    return out


def _v(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def _loc(local):
    """PORTO ALEGRE - RS → Porto Alegre – RS."""
    c, _, uf = str(local).partition(" - ")
    return c.title() + (f" – {uf.upper()}" if uf else "")


def gerar(ped, res, pn, pasta, cod, versao="", anexos=None, log=print):
    from . import doc_ativo as DA, relatorio_final as RF
    esc = res["escolha"]
    m = esc["modulo"]
    el = res.get("eletrico") or {}
    cc = el.get("curto") or {}
    tipo = "SVG" if str(getattr(ped, "tipo", "")).lower() == "svg" else "AHF"
    nome_eq = "compensador estático de reativos (SVG)" if tipo == "SVG" else "filtro ativo de harmônicas (AHF)"
    cli = (getattr(ped, "cliente", "") or "").upper()
    local = (getattr(ped, "local", "") or getattr(ped, "cidade", "") or "PORTO ALEGRE - RS").upper()
    hoje = _dt.date.today()
    _I = int(round(float(esc.get("I_total") or 0)))
    cod_doc = f"RFQ-INST-{tipo}-{_I}-{ped.tensao_v:g}"
    inst_nome = (getattr(ped, "instaladora", "") or "").strip()
    inst = inst_nome or "Empresa de instalações elétricas"
    from . import doc_mestre as DM
    fab_ant = DM.FAB_ALVO
    DM.FAB_ALVO = ped.fabricante
    RF_mod = RF.MODELO
    RF.MODELO = RR.MODELO
    try:
        d = RF._preparar_modelo(cod_doc, "INSTALAÇÃO NO LOCAL", cli, local, hoje,
                                ["PEDIDO DE COTAÇÃO – INSTALAÇÃO NO LOCAL", f"{cli} – {local.replace(' - ', '/')}",
                                 f"{tipo} – {esc['n']} × {m['modelo']} – {ped.tensao_v:g} V {ped.freq_hz:g} Hz"])
    finally:
        RF.MODELO = RF_mod
    RR.ajustar_capa(d, inst, "pt", hoje)
    from . import doc_mestre as DM
    D = RR._Doc(d, "pt", _so_filtros)
    dim, pr = pn["dim_mm"], pn["protecao"]
    tc = pn["tc"]
    gabs = [g for g in (el.get("gabinetes") or []) if g.get("cabo")]
    n_gab = len([c for c in (pn.get("colunas") or []) if c.get("tipo") == "modulos"]) or len(pn.get("gabinetes") or [1])   # v1.52.0: gabinetes FÍSICOS
    alim2 = any(c.get("alim2") for c in (pn.get("colunas") or []))
    Lal, Ltc = float(getattr(ped, "dist_qgbt_m", 0) or 0), float(getattr(ped, "dist_tc_m", 0) or 0)
    od = getattr(ped, "origem_dados", None) or {}
    prem = lambda k: "" if od.get(k) else " (PREMISSA – confirmar na vistoria)"            # noqa: E731
    turn = bool(getattr(ped, "turnkey", False))

    D.titulo(1, "1", "Apresentação")
    D.par(f"Prezada equipe{(' ' + inst) if inst_nome else ''}, agradecemos desde já a atenção. Pedimos a sua cotação para a instalação no local do painel do "
          f"{nome_eq} do projeto {cli} ({_loc(local)}), com o fornecimento de todo o material de instalação. "
          + ("O contrato com o cliente final é turnkey (a Electric responde pelo conjunto), por isso a instalação precisa seguir à risca "
             "os requisitos do cliente da seção 4. " if turn else "")
          + "Este documento reúne o escopo, as condições do local (com fotos), os requisitos do cliente, os circuitos a instalar e os "
          "ensaios. Onde a sua experiência indicar um caminho melhor, a sugestão é bem-vinda – basta registrar na proposta.")
    if getattr(ped, "et_cliente", ""):
        D.par(f"Documento de referência do cliente: {ped.et_cliente}.")

    D.titulo(1, "2", "Escopo de fornecimento", quebra=True)
    D.tabela([["Instaladora (esta cotação)", "Electric", "Montadora / fabricante dos módulos"],
              ["Recebimento, descarga, movimentação e posicionamento do painel; fixação e nivelamento; leitos/eletrocalhas e suportes; "
               "cabos de força QGBT → painel com terminais; disjuntores de saída do QGBT; TCs no QGBT e cabos dos TCs; cabo de "
               "comunicação até a supervisão; instalação do medidor; aterramento; identificação; ensaios da instalação; limpeza, "
               "resíduos, documentação e ART. Todo o material de instalação é fornecido pela instaladora.",
               "Projeto executivo e aprovação com o cliente; painel montado com os módulos e a IHM; parametrização, energização assistida "
               "e comissionamento; relação com a fiscalização do cliente.",
               "Montadora: entrega do painel completo no local. Fabricante: módulos e IHM (já no painel)."]],
             [180, 150, 150])

    D.titulo(1, "3", "Local da instalação", quebra=True)
    for t in (getattr(ped, "descricao_local", None) or []):
        D.item(t)
    D.par("As fotos do levantamento de campo estão no anexo; distâncias, rota dos cabos e estado dos chassis do QGBT precisam ser "
          "confirmados na vistoria antes da proposta (vistoria recomendada).", pequeno=True)

    D.titulo(1, "4", "Requisitos do cliente final para a instalação", quebra=True)
    D.par("Cada linha precisa de resposta na proposta: atende, atende com alternativa (descrever) ou não atende.")
    reqs = [r for r in (getattr(ped, "req_cliente", None) or []) if RM._para(r, "instalacao")]
    D.tabela([["#", "Requisito do cliente", "O que a instaladora deve atender", "Referência"]]
             + [[str(k), r.get("item", ""), r.get("requisito", ""), r.get("ref", "")] for k, r in enumerate(reqs, 1)]
             if reqs else [["#", "Requisito"], ["1", "NR-10, NR-35, NBR 5410 e as normas do local."]], [20, 110, 270, 80])

    D.titulo(1, "5", "Painel a instalar", quebra=True)
    D.tabela([["Item", "Valor"],
              ["Painel", f"{n_gab} gabinete(s) lado a lado, {dim['largura']:.0f} × {dim['altura']:.0f} × {dim['profundidade']:.0f} mm "
                         f"(L × A × P) + base {dim.get('base', 100)} mm"],
              ["Peso", f"≈ {pn['peso_kg']} kg com os módulos (olhais de içamento no topo)"],
              ["Ar de refrigeração", "entra pela frente e sai por trás (portas perfuradas): não encostar o fundo na parede"],
              ["Afastamentos", "frente ≥ 1000 mm (retirada de módulo), trás ≥ 800 mm, acima ≥ 500 mm"],
              ["Entrada de cabos", "por baixo, pelas placas de passagem com prensa-cabos"],
              *([["Duas alimentações no mesmo gabinete", "cada gabinete recebe 2 alimentadores (um por disjuntor geral, cada um de uma "
                  "reserva do QGBT); identificar os cabos e as 2 reservas com o nome do disjuntor do painel; para qualquer intervenção, "
                  "abrir e bloquear (cadeado e etiqueta) AS DUAS reservas do QGBT – NR-10 10.5"]] if alim2 else []),
              ["Perdas (calor na sala)", f"{_v(pn['termica']['perdas_w']['total'] / 1000, 1)} kW"]], [150, 330])
    for t in ["Movimentar em pé, sem inclinar, com os módulos montados (mais de 40 kg cada): içamento pelos olhais ou paleteira na base; "
              "prever o caminho até a sala (portas, rampas, piso) e informar o equipamento de movimentação na proposta.",
              "Fixar a base no piso (chumbadores) e nivelar; ligar a barra PE do painel à malha de terra da subestação.",
              "Não furar nem soldar no painel sem autorização: as aberturas de cabos já vêm nas placas de passagem."]:
        D.item(t)

    D.titulo(1, "6", "Circuitos de força QGBT → painel")
    lin = [["Circuito", "Origem", "Destino", "Cabo (por circuito)", "Comprimento", "Critérios atendidos"]]
    for g in gabs:
        c = g["cabo"]
        lin.append([g["geral"]["tag"], "gaveta reserva do QGBT", f"gabinete {g.get('id', '') or (gabs.index(g) + 1)}", c["texto"],
                    f"≈ {Lal:g} m{prem('dist_qgbt_m')}",
                    f"Iz {c['Iz']} A; queda {_v(c['dU_pct'], 2)} %; curto S ≥ {c['S_cc_min']:g} mm²"])
    if len(lin) > 1:
        D.tabela(lin, [55, 75, 60, 150, 65, 75])
    for t in ["Cabos unipolares Cu 0,6/1 kV XLPE/EPR 90 °C, lançados em leito perfurado em trifólio, espaçados (método F da "
              "NBR 5410/IEC 60364-5-52, o da memória de cálculo). Outro método de instalação muda a seção: consultar a Electric antes.",
              "Terminais de compressão estanhados com ferramenta e matriz do fabricante do terminal; torque conforme o disjuntor e o "
              "painel, marcado após o aperto; identificação de fase nas duas pontas.",
              "Medir os comprimentos reais na vistoria e informar na proposta: o comprimento muda a queda de tensão e o curto no cabo."]:
        D.item(t)

    D.titulo(1, "7", "Disjuntores de saída do QGBT")
    Ik, In_q = float(cc.get("Ik_ka") or 0), float(getattr(ped, "disj_qgbt_a", 0) or 0)
    _fq, _mq = (getattr(ped, "disj_qgbt_fabricante", "") or "").strip(), (getattr(ped, "disj_qgbt_modelo", "") or "").strip()
    ir = sorted({round(float(g.get("Ir_qgbt") or 0)) for g in gabs if g.get("Ir_qgbt")})
    D.tabela([["Item", "Valor"],
              ["Fornecimento", "da instaladora (disjuntores novos): as gavetas reserva do QGBT estão sem disjuntor"],
              ["Quantidade", f"{len(gabs) or 1} (um por painel do filtro / alimentador)"],
              ["Fabricante e modelo", (f"{_fq} {_mq}".strip() + " – o mesmo do chassi existente, para encaixar sem adaptação"
                                       if (_fq or _mq) else "o mesmo fabricante e linha do chassi existente")],
              ["Tipo", "extraível, compatível com os chassis (berços) existentes nas gavetas reserva do QGBT"
                       + (f", corrente nominal {In_q:g} A" if In_q else "")],
              ["Unidade de proteção", "eletrônica com funções L, S e I (longo, curto retardo e instantâneo)"
                                      + (f"; ajuste Ir = {', '.join(f'{x:g}' for x in ir)} A" if ir else "")],
              ["Capacidade de interrupção", f"Icu ≥ {_v(Ik, 1)} kA em {ped.tensao_v:g} V (Ik3 máximo calculado na barra do QGBT, IEC 60909)"
                                            if Ik else "conforme o curto do QGBT"],
              ["Acessórios", "bloqueio por cadeado; entre o QGBT e o filtro vão SÓ as 3 fases e o PE (nenhum contato, comando ou sinal "
                              "do disjuntor do QGBT para o filtro); contatos auxiliares só se o cliente pedir para a supervisão dele"],
              ["Ligação ao filtro", "somente 3 fases + PE por alimentador (sem neutro, sem cabo de comando)"]],
             [150, 330])
    D.item("Confirmar na vistoria, pela plaqueta do chassi, o modelo, a corrente nominal, a versão de capacidade de interrupção e o "
           "tipo de unidade de proteção compatíveis; a capacidade de interrupção do disjuntor não pode ser menor que o curto da barra.")
    D.item("Inspecionar os chassis antes de cotar (a ET do cliente informa possível oxidação): cotar à parte a troca do chassi, com o "
           "preço e o prazo, caso necessário.")
    D.item("Ajustes finais de proteção conforme o estudo de seletividade da Electric com o disjuntor de entrada do QGBT.")

    D.titulo(1, "8", "TCs e cabos dos TCs")
    tce = el.get("tc") or {}
    D.tabela([["Item", "Valor"],
              ["TCs", f"{tc['qtd']} × {tc['relacao']} classe {tc['classe']}, {tc['tipo']}, {tc['carga_va']}"],
              ["Posição", tc["local"]],
              ["Cabo dos TCs", f"{tc['cabo']}" + (f" – ≈ {Ltc:g} m{prem('dist_tc_m')}" if Ltc else "")],
              ["Ligação", tc.get("serie", "secundários em série por todos os módulos, retornando ao S2")]], [150, 330])
    for t in ["Instalar com o barramento desligado e aterrado temporariamente; P1 voltado para a fonte (transformador); a mesma "
              "polaridade nas três fases.",
              "Bornes seccionáveis com curto em cada TC: o secundário nunca pode ficar aberto com o barramento energizado.",
              "Cabo dos TCs em eletroduto ou eletrocalha separados da força (≥ 200 mm), blindagem aterrada só no painel do filtro."]:
        D.item(t)

    D.titulo(1, "9", "Leitos, eletrocalhas e encaminhamento")
    for t in ["Fornecer e instalar leito perfurado (força) e eletrocalha ou eletroduto (sinal e comunicação), com suportes, curvas, "
              "tampas e aterramento contínuo, pela rota definida na vistoria (canaleta de piso existente ou leito aéreo).",
              "Dimensionar a ocupação pela NBR 5410 e manter os cabos de força em uma só camada, espaçados (método F).",
              "Vedar as passagens por paredes e pisos com material corta-fogo e recompor o acabamento."]:
        D.item(t)

    D.titulo(1, "10", "Comunicação e medidor")
    D.item("Toda a monitoração do filtro (estado, alarmes, falhas, medições) é feita pela IHM do filtro: Modbus RTU pela RS485 ou "
           "Modbus TCP pela Ethernet – sem nenhum contato ou comando por fio. Cabo de comunicação blindado (RS485: par trançado "
           "blindado; Ethernet: Cat6 F/UTP) da IHM até o ponto da rede de supervisão indicado pelo cliente, com eletroduto/eletrocalha "
           "e identificação; onde o sistema do cliente não aceitar Modbus diretamente, cotar à parte um gateway (protocolo a confirmar "
           "com o cliente).")
    if getattr(ped, "medidor_fixo", False):      # v1.50.0 (REQ-ATV-026): medidor permanente pedido pela ET do cliente
        cl = (getattr(ped, "medidor_classe", "A") or "A").upper()
        loc = getattr(ped, "medidor_local", "") or "entrada do QGBT, junto ao disjuntor geral do transformador"
        integ = getattr(ped, "medidor_integracao", "") or "supervisão do cliente"
        D.tabela([["Item", "Valor"],
                  ["Fornecimento", "da instaladora: medidor, TCs, proteção da tensão, caixa/porta, comunicação e configuração"],
                  ["Medidor", f"analisador de qualidade de energia fixo, classe {cl} da IEC 61000-4-30 (certificado do fabricante), registro "
                              "de THD e harmônicas de tensão e corrente, fator de potência, potências e energia, com memória interna"],
                  ["Ponto de medição", f"{loc} – mede a carga + o filtro (o mesmo ponto da avaliação IEEE 519 / PRODIST)"],
                  ["TCs do medidor", f"3 × {tc['relacao']} classe 0,5S ou melhor (IEC 61869-2), próprios do medidor – não em série com o "
                                     "laço dos TCs do filtro"],
                  ["Tensão", "tomada no barramento do QGBT com seccionador-fusível 3 × 2 A gG (ou conforme o fabricante do medidor)"],
                  ["Integração", f"dados no {integ}; licença de dispositivo, se necessária, é do contratado"],
                  ["Montagem", "na porta ou em caixa junto à coluna do disjuntor geral do QGBT, com bornes de aferição (TC e tensão)"]],
                 [150, 330])
        D.item("Informar fabricante, modelo e o certificado classe " + cl + " do medidor na proposta (a ET pede o modelo na planilha). "
               "Preferir medidor nativamente compatível com o " + integ.split(" ")[0] + " do cliente.")
        D.item("Instalar o medidor ANTES de ligar o filtro: os registros sem e com o filtro formam o relatório \"antes × depois\" e a "
               "base dos relatórios periódicos da garantia.")
    else:
        D.item("Instalação e ligação do medidor do sistema (tensão e corrente), com os dados disponíveis na supervisão do cliente; "
               "cotar o fornecimento do medidor como item separado.")

    D.titulo(1, "11", "Sequência de execução e desligamentos", quebra=True)
    for t in ["Sem desligamento: vistoria, plano de trabalho para aprovação do cliente, montagem de leitos e eletrocalhas, "
              "posicionamento e fixação do painel, lançamento dos cabos até o QGBT sem conectar.",
              "Com o QGBT desligado (janela noturna aprovada, com a equipe do cliente): inspeção dos chassis, instalação dos TCs no "
              "barramento, ligação dos cabos de força aos chassis e dos cabos dos TCs, reaperto e conferência.",
              "Religação do QGBT; inserção dos disjuntores; energização do painel e comissionamento pela Electric, com a instaladora "
              "de apoio."]:
        D.item(t)

    D.titulo(1, "12", "Ensaios da instalação")
    for t in ["Resistência de isolamento dos cabos de força (1000 V cc) entre fases e fase-terra, antes da ligação.",
              "Continuidade do PE e da ligação à malha; sequência de fases no painel igual à do QGBT.",
              "TCs: polaridade e relação (injeção ou método da bateria), carga do laço e conferência dos bornes de curto.",
              "Torque dos terminais (com marcação) e termografia na energização, com carga.",
              "Relatório dos ensaios assinado pelo responsável técnico, com os instrumentos e a calibração."]:
        D.item(t)

    D.titulo(1, "13", "Segurança, meio ambiente e documentação")
    for t in ["NR-10 (inclusive bloqueio e etiquetagem), NR-35, análise de risco por atividade e EPI/EPC; equipe com os documentos e "
              "treinamentos exigidos pelo cliente.",
              "Recolher e destinar resíduos e embalagens em local licenciado, com comprovante; área limpa ao final.",
              "Entregar: as built da instalação (rotas, circuitos, identificação), relatório de ensaios, fotos, ART e certificado de "
              "garantia, organizados para o data book do cliente."]:
        D.item(t)

    D.titulo(1, "14", "Prazo e garantia")
    pz, gm = int(getattr(ped, "prazo_cliente_dias", 0) or 0), int(getattr(ped, "garantia_meses", 0) or 0)
    D.item("Informar o prazo dos serviços no local e quantas janelas noturnas serão necessárias."
           + (f" O prazo total da obra pelo cliente é de {pz} dias." if pz else ""))
    D.item(f"Garantia da instalação de no mínimo {gm} meses a partir do aceite do cliente final, cobrindo materiais e serviços."
           if gm else "Garantia da instalação: informar o prazo e as condições.")

    D.titulo(1, "15", "O que pedimos na proposta", quebra=True)
    for t in ["Preço por grupo: movimentação e posicionamento; leitos e eletrocalhas; cabos de força e terminações; disjuntores do "
              "QGBT; TCs e cabos dos TCs; comunicação" + ("; medidor classe A fixo com TCs" if getattr(ped, "medidor_fixo", False) else
              " e medidor") + "; ensaios e documentação; mobilização e janelas noturnas.",
              "Itens opcionais em separado: troca de chassi do QGBT" + ("" if getattr(ped, "medidor_fixo", False) else
              ", fornecimento do medidor") + ", horas extras de janela.",
              "Resposta à matriz da seção 4, desvios e marcas propostas; prazo, condições de pagamento, validade e garantia."]:
        D.item(t)

    pend = [p_ for p_ in (getattr(ped, "pendencias", None) or []) if isinstance(p_, str)]
    if pend:
        D.titulo(1, "16", "Pontos em aberto do projeto")
        for t in pend:
            D.item(t)

    an = list(anexos or [])
    DM.FAB_ALVO = fab_ant
    fp = fotos_pdf(ped, os.path.join(pasta, f"_Fotos_Campo_{cod}.pdf"))
    if fp:
        an.append(("Fotos do levantamento de campo", fp))
    an = docs_cliente(ped, pasta) + an
    if an:
        D.titulo(1, "A", "Anexos", quebra=True)
        D.par("Os documentos a seguir fazem parte desta especificação; os marcadores do PDF abrem cada um.")
        for i, (t, _) in enumerate(an, 1):
            D.item(f"A.{i} – {t}")
    arq = os.path.join(pasta, f"RFQ_Instalacao_{cod}.docx")
    d.save(arq)
    out = RM.finalizar(D, arq, an, cod_doc, "Pedido de cotação – instalação no local", "RFQ da instalação", log)
    for _, f in an:                                     # cópias temporárias (fotos e documentos do cliente) – já estão no PDF
        if os.path.basename(f).startswith("_") and os.path.dirname(f) == pasta:
            try:
                os.remove(f)
            except OSError:
                pass
    return out
