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
from . import instalacao_local as IL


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


def _dec(t):
    """v1.53.1 (auditoria 24): vírgula decimal no texto PT (12.5 → 12,5; não mexe em datas/versões com 2 pontos)."""
    # só número com unidade (não mexe em itens de norma como "NR-10 10.5" nem em versões "1.53.0")
    return re.sub(r"(?<![\d.,])(\d+)\.(\d+)(?![\d.])(?=\s?(?:k?W|kVA|MVA|kvar|k?A|VA|V|%|mm²|mm|m²|m|kg|Hz|kHz|cal|Ω|mΩ|µH|µF|°C|s|ms)\b|\s?(?:mm²|m²|Ω|°C|%))",
                  r"\1,\2", re.sub(r"\b(FP|cos ?φ|fator de potência) (\d)\.(\d+)", r"\1 \2,\3", str(t)))


def _ajusta_pedido(t, pn):
    """v1.53.1 (auditoria 2): textos do pedido escritos antes da decisão de 1 gabinete com 2 alimentadores."""
    from . import painel_ativo as PA
    t = str(t)
    if PA.mesmo_gabinete(pn):
        t = re.sub(r"(\d+) painéis de (\d+) módulos", lambda m_: f"1 gabinete com {m_.group(1)} alimentadores de {m_.group(2)} módulos", t)
        t = re.sub(r"(um|uma) por painel do filtro", r"\1 por alimentador do filtro", t)
        t = t.replace("por painel do filtro", "por alimentador do filtro")
        if len(pn.get("gabinetes") or []) >= 2:            # auditoria 15: as duas reservas são usadas, uma por alimentador
            t = re.sub(r"definir qual reserva \((DJ[\w-]+) ou (DJ[\w-]+)\)", r"confirmar as reservas \1 e \2 (uma por alimentador)", t)
            t = re.sub(r"\((DJ[\w-]+) ou (DJ[\w-]+)( – a confirmar)?\)", r"(\1 e \2, uma por alimentador)", t)
            t = t.replace("disjuntor reserva 1000 A (", "disjuntores reserva 1000 A (")
    t = t.replace("turnkey", "chave na mão")
    if len(pn.get("gabinetes") or []) >= 2:            # v1.53.1 (3ª auditoria M13): 2 alimentadores = 2 gavetas reserva
        t = t.replace("por uma gaveta reserva do QGBT", "pelas 2 gavetas reserva do QGBT (uma por alimentador)")
    t = re.sub(r"as (\d+) reservas extraíveis de (\d+) A existentes",
               r"as \1 gavetas reserva de \2 A (chassi NT10 existente, sem disjuntor)", t)
    return _dec(t)


def _item_el(el, grupo, grandeza):
    """Valor de um item da memória elétrica (res['eletrico']['itens']) – a mesma fonte do documento ao fabricante e da lista
    da montadora (v1.53.1, 2ª auditoria 14/24)."""
    for i in (el.get("itens") or []):
        if i.get("grupo", "").startswith(grupo) and i.get("grandeza") == grandeza:
            return str(i.get("valor") or "")
    return ""


def _esquema(ped, res, pn, cod, versao=""):
    """v1.53.1 (3ª auditoria I9): tags de cabos, disjuntores e réguas pela MESMA fonte do esquema elétrico
    (fsen.eplan.ativo_qet.dispositivos) – a RFQ cita os tags que a instaladora encontra no anexo."""
    try:
        from . import ativo_eletrico as AE
        from .eplan import ativo_qet as AQ
        P = AQ.dispositivos(ped, res, pn, AE.calcular(ped, res, pn), cod, versao)
        return {c["id"]: c for c in P.cabos}, dict(P.disp), list(P.bornes)
    except Exception:                                   # noqa: BLE001 – sem esquema, a RFQ sai sem os tags
        return {}, {}, []


def _fca_txt(c):
    """v1.54.0 (banca M cabos): referência do FCA pelo suporte (NBR 5410 tab. 42: ref. 4 bandeja perfurada, ref. 5 leito)."""
    sp = str((c or {}).get("suporte") or "")
    return {"bandeja": "NBR 5410 tab. 42 ref. 4 – bandeja perfurada", "leito": "NBR 5410 tab. 42 ref. 5 – leito"}.get(
        sp, "NBR 5410 tab. 42 – o menor entre bandeja perfurada (ref. 4) e leito (ref. 5): vale para os dois suportes")


def _ka_cima(x):
    """kA com 1 casa arredondando PARA CIMA (3ª auditoria M15: 55,2 kA não pode virar 55 kA num requisito mínimo)."""
    import math
    return _v(math.ceil(float(x) * 10 - 1e-9) / 10, 1)


def _secao_localizacao(D, lay, ajp=lambda t: t):
    """3.1 a 3.4: planta com o painel, as zonas livres e as rotas; corte; vista 3D; foto; verificações; arquivos BIM."""
    a, eq, cfg = lay["arquivos"], lay["eq"], lay["cfg"]
    tit = (cfg.get("planta") or {}).get("titulo", "planta do cliente")
    D.titulo(2, "3.1", "Posição do painel e rotas dos cabos (planta)")
    D.par(f"Desenho sobre a planta do cliente {tit}. Coordenadas em metros a partir do canto do {lay['qgbt'].get('id', 'QGBT')}. "
          "A posição foi escolhida pela plataforma entre todas as que cabem na área livre: atende aos afastamentos de "
          "frente, trás e corredor do QGBT e dá o menor comprimento de cabo + obra civil nova.")
    D.figura(a["planta_png"], 470)
    D.titulo(2, "3.2", "Corte e circulação do ar")
    D.figura(a["corte_png"], 470)
    if a.get("bim_corte_canaleta"):
        D.par("Corte B-B: arranjo na canaleta – um leito por alimentador (FCA sem agrupamento entre alimentadores), cabos em trifólio "
              "com o PE encostado, suportes a cada vão e o eletroduto de aço dos TCs na parede da canaleta.", pequeno=True)
        D.figura(a["bim_corte_canaleta"], 470)
    if a.get("bim_iso") or a.get("iso_png"):
        D.titulo(2, "3.3", "Modelo 3D da instalação (BIM)")
        if a.get("bim_iso"):
            D.par("Vista geral: painel do filtro de frente para o QGBT, espaços livres de frente (entrada de ar) e de trás (saída de "
                  "ar quente), arcos de abertura das portas no piso, leitos na canaleta e eletroduto dos TCs.", pequeno=True)
            D.figura(a["bim_iso"], 470)
            for k_, t_ in (("bim_canaleta", "Detalhe da canaleta sem as tampas: saída dos alimentadores sob o QGBT, leitos com travessas e "
                            "suportes, trifólios + PE e subida na base do painel; eletroduto dos TCs encostado na parede."),
                           ("bim_portas", "Corredor com a porta da coluna do QGBT e a porta da frente do filtro abertas a 90° ao mesmo tempo: "
                            "não batem (corredor ≥ soma das folhas)."),
                           ("bim_planta", "Planta superior do modelo (projeção paralela): arcos de abertura das portas do QGBT (amarelo), "
                            "da frente do filtro (verde) e da porta traseira dupla (vermelho).")):
                if a.get(k_):
                    D.par(t_, pequeno=True)
                    D.figura(a[k_], 470)
        else:
            D.figura(a["iso_png"], 430)
    if a.get("foto_png"):
        D.par("Foto do local (" + a.get("foto_msg", "") + ").", pequeno=True)
        D.figura(a["foto_png"], 300)
    ob = lay.get("opcao_b")
    if ob and a.get("bim_iso_b"):
        D.titulo(2, "3.4", "Opção B – saída dos cabos por cima do QGBT (confirmar na vistoria)")
        D.par("A saída dos cabos do QGBT existente não está confirmada: a planta e as fotos indicam canaleta no piso (opção A, "
              "desenhada acima), mas o QGBT pode ter saída por cima. Na opção B os alimentadores saem pelo topo do QGBT em leito "
              "aéreo sobre tirantes, descem em curva vertical junto à lateral do painel do filtro e entram pela base (o painel tem "
              "entrada por baixo). A instaladora confirma a saída na vistoria e cota a opção válida; os cabos são comprados pelo maior "
              "comprimento das duas opções.", pequeno=True)
        D.figura(a["bim_iso_b"], 470)
        if a.get("bim_canaleta_b"):
            D.par("Detalhe da opção B: leitos sobre trapézios, descida vertical ao lado do painel e eletroduto dos TCs no mesmo "
                  "trapézio, ao lado dos leitos.", pequeno=True)
            D.figura(a["bim_canaleta_b"], 470)
    D.titulo(2, "3.5" if (ob and a.get("bim_iso_b")) else "3.4", "Rotas, comprimentos e verificações")
    rows = [["Circuito", "Rota", "Comprimento"]]
    for r in lay["rotas"]:
        cb = next((c for c in eq.get("cabos") or [] if c.get("tag") == r["tag"]), None)
        rota = ("canaleta existente no piso + prolongamento novo até a base do painel" if lay["tipo_rota"] == "piso"
                else f"leito aéreo a {r['pts'][1][2]:.1f} m")
        rows.append([f"Alimentador {r['tag']}" + (f" – {cb['texto']}" if cb and cb.get("texto") else ""),
                     rota + "; condutor PE junto, na mesma rota", f"≈ {r['L_cabo']:.1f} m por condutor"])
    if lay["rota_tc"]:
        rows.append(["TCs e comunicação (QGBT → painel)", "eletroduto de aço galvanizado 1\" próprio, aterrado nas 2 pontas, na parede da "
                     "canaleta (IEC 60364-4-44 tab. 444.1: separação 0 mm em eletroduto de aço)",
                     f"≈ {lay['rota_tc']['L']:.1f} m"])
    if ob:
        for r in ob["rotas"]:
            rows.append([f"Opção B – alimentador {r['tag']}", "saída por cima do QGBT, leito aéreo sobre tirantes, descida junto ao painel e "
                         "entrada pela base", f"≈ {r['L_cabo']:.1f} m por condutor"])
        if ob.get("rota_tc"):
            rows.append(["Opção B – TCs e comunicação", "eletroduto de aço 1\" no trapézio, ao lado dos leitos",
                         f"≈ {ob['rota_tc']['L']:.1f} m"])
    elif lay.get("alt"):
        rows.append([f"Alternativa ({'aérea' if lay['alt_tipo'] == 'aerea' else 'no piso'})",
                     "exige abrir o teto do QGBT existente – não adotada" if lay["alt_tipo"] == "aerea" and not lay["qgbt"].get("alteravel")
                     else "para comparação", f"≈ {max(x['L_cabo'] for x in lay['alt']):.1f} m"])
    D.tabela(rows, [150, 240, 90])
    D.tabela([["Verificação", "Valor", "Critério", "Situação", "Fonte"]]
             + [[v["item"], v["valor"], v["criterio"], v["st"], v["fonte"]] for v in lay["verificacoes"]], [85, 105, 90, 45, 155])
    D.par("Comprimentos = percurso medido na planta × 1,05 + 1,0 m por ponta (PREMISSA). A instaladora confirma na vistoria a "
          "posição das gavetas reserva, dos TCs e da saída de cabos do QGBT e informa qualquer diferença antes da proposta. "
          f"Arquivos para sobrepor ao projeto do cliente: {os.path.basename(a['dxf'])} (DXF, camadas por sistema) e "
          f"{os.path.basename(a['ifc'])} (IFC4, para visualizador BIM).", pequeno=True)
    for p_ in (lay["qgbt"].get("premissas"),):
        if p_:
            D.item("PREMISSA: " + ajp(p_))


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
    _V = int(round(float(getattr(ped, "tensao_v", 0) or 0)))
    cod_doc = f"RFQ-INST-{_I}-{_V}"                           # v1.53.1 (2ª auditoria 19): mesmo padrão do RFQ-MONT-1200-380 (cabe no cabeçalho)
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
    _ps = d.paragraphs                                   # v1.53.1 (auditoria 23): "Preparado por" preenchido
    for _i, _p in enumerate(_ps[:40]):
        if _p.text.strip() == "Preparado por:" and _i + 1 < len(_ps):
            _a = _ps[_i + 1]
            if _a.runs:
                for _r in _a.runs:
                    _r.text = ""
                _a.runs[0].text = "Electric Service – Engenharia"
            else:
                _a.add_run("Electric Service – Engenharia")
            break
    from . import doc_mestre as DM
    D = RR._Doc(d, "pt", _so_filtros)
    _par0, _item0, _tab0 = D.par, D.item, D.tabela                 # v1.53.1 (auditoria 24): vírgula decimal em todo texto PT
    D.par = lambda t, *a, **k: _par0(_dec(t), *a, **k)             # noqa: E731
    D.item = lambda t, *a, **k: _item0(_dec(t), *a, **k)           # noqa: E731
    D.tabela = lambda L, *a, **k: _tab0([[_dec(c) if isinstance(c, str) else c for c in row] for row in L], *a, **k)   # noqa: E731
    dim, pr = pn["dim_mm"], pn["protecao"]
    tc = pn["tc"]
    gabs = [g for g in (el.get("gabinetes") or []) if g.get("cabo")]
    n_gab = len([c for c in (pn.get("colunas") or []) if c.get("tipo") == "modulos"]) or len(pn.get("gabinetes") or [1])   # v1.52.0: gabinetes FÍSICOS
    alim2 = any(c.get("alim2") for c in (pn.get("colunas") or []))
    Lal, Ltc = float(getattr(ped, "dist_qgbt_m", 0) or 0), float(getattr(ped, "dist_tc_m", 0) or 0)
    od = getattr(ped, "origem_dados", None) or {}
    prem = lambda k: "" if od.get(k) else " (PREMISSA – confirmar na vistoria)"            # noqa: E731
    turn = bool(getattr(ped, "turnkey", False))
    from . import painel_ativo as PA
    um_gab = PA.mesmo_gabinete(pn)
    ajp = lambda t: _ajusta_pedido(t, pn)                                                # noqa: E731
    cab, disp, bor = _esquema(ped, res, pn, cod, versao)
    _tg_qf = [k for k in sorted(disp) if re.fullmatch(r"-QF[1-9]\d*", k)]
    _tg_t = [k for k in sorted(disp) if re.fullmatch(r"-T\d", k)]
    _cb_tc = next((c for c in cab.values() if str(c.get("de", "")).startswith("-T1")), None)
    _cb_bms = next((c for c in cab.values() if "BMS" in str(c.get("para", ""))), None)
    _rj45 = next((k for k, d_ in disp.items() if "RJ45" in str(d_.get("descr", ""))), "")
    _rg_tc = sorted({b["regua"] for b in bor if str(b.get("de", "")).startswith("-T")})

    D.titulo(1, "1", "Apresentação")
    D.par(f"Prezada equipe{(' ' + inst) if inst_nome else ''}, agradecemos desde já a atenção. Pedimos a sua cotação para a instalação no local do painel do "
          f"{nome_eq} do projeto {cli} ({_loc(local)}), com o fornecimento de todo o material de instalação. "
          + ("O contrato com o cliente final é na modalidade chave na mão (a Electric responde pelo conjunto), por isso a instalação precisa seguir à risca "
             "os requisitos do cliente da seção 4. " if turn else "")
          + "Este documento reúne o escopo, as condições do local (com fotos), os requisitos do cliente, os circuitos a instalar e os "
          "ensaios. Onde a sua experiência indicar um caminho melhor, a sugestão é bem-vinda – basta registrar na proposta.")
    if getattr(ped, "et_cliente", ""):
        D.par(f"Documento de referência do cliente: {ped.et_cliente}.")
    _pz_resp = int(getattr(ped, "prazo_resposta_dias", 0) or 0)       # v1.53.1 (4ª auditoria): prazo autossuficiente
    D.par("Contato para dúvidas, agendamento da vistoria e envio da proposta: Electric Service – Engenharia, pelo e-mail que "
          "encaminha este pedido (texto em Email_Instalacao.txt, nesta pasta). Prazo de resposta: "
          + (f"{_pz_resp} dias úteis do recebimento." if _pz_resp else
             "10 dias úteis do recebimento."))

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
        D.item(ajp(t))
    D.par("As fotos do levantamento de campo estão no anexo; distâncias, rota dos cabos e estado dos chassis do QGBT precisam ser "
          "confirmados na vistoria antes da proposta (vistoria recomendada).", pequeno=True)
    lay = None
    try:                                                # v1.56.0: localização do painel e rotas sobre a planta do cliente
        lay = IL.gerar(ped, res, pn, pasta, cod, log)
    except Exception as ex:                             # noqa: BLE001
        import traceback
        log(f"   (localização do painel não gerada: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-600:]}")
    if lay and lay.get("ok"):
        _secao_localizacao(D, lay, ajp)

    D.titulo(1, "4", "Requisitos do cliente final para a instalação", quebra=True)
    D.par("Cada linha precisa de resposta na proposta: atende, atende com alternativa (descrever) ou não atende.")
    reqs = [r for r in (getattr(ped, "req_cliente", None) or []) if RM._para(r, "instalacao")]
    D.tabela([["#", "Requisito do cliente", "O que a instaladora deve atender", "Referência"]]
             + [[str(k), ajp(r.get("item", "")), ajp(r.get("requisito", "")), r.get("ref", "")] for k, r in enumerate(reqs, 1)]
             if reqs else [["#", "Requisito"], ["1", "NR-10, NR-35, NBR 5410 e as normas do local."]], [20, 110, 270, 80])

    D.titulo(1, "5", "Painel a instalar", quebra=True)
    D.tabela([["Item", "Valor"],
              ["Painel", (f"{n_gab} gabinete com {len(pn.get('gabinetes') or [])} alimentadores (esquerdo e direito), " if um_gab and n_gab == 1
                          else f"{n_gab} gabinete(s) lado a lado, ") + f"{dim['largura']:.0f} × {dim['altura']:.0f} × {dim['profundidade']:.0f} mm "
                         f"(L × A × P) + base {dim.get('base', 100)} mm"],
              ["Peso", f"≈ {pn['peso_kg']} kg com os módulos (olhais de içamento no topo)"],
              ["Ar de refrigeração", "entra pela frente e sai por trás (portas perfuradas): não encostar o fundo na parede"],
              ["Afastamentos", IL.texto_afastamentos()],
              ["Entrada de cabos", "por baixo, pelas placas de passagem com prensa-cabos"],
              *([["Duas alimentações no mesmo gabinete", "o gabinete recebe 2 alimentadores, esquerdo e direito (um por disjuntor geral, cada um de uma "
                  "reserva do QGBT); identificar os cabos e as 2 reservas com o nome do disjuntor do painel; para qualquer intervenção, "
                  "abrir e bloquear (cadeado e etiqueta) AS DUAS reservas do QGBT – NR-10 10.5"]] if alim2 else []),
              ["Perdas (calor na sala)", f"{_v(pn['termica']['perdas_w']['total'] / 1000, 1)} kW"]], [150, 330])
    _pm = float((pn.get("modulo") or {}).get("peso_kg") or 0)
    _pm_txt = (f"≈ {_v(_pm, 0)} kg cada, pelo catálogo do fabricante" + (" – estimado" if (pn.get("modulo") or {}).get("peso_estimado") else "")
               if _pm else "peso conforme o fabricante")
    D.item("O painel chega ao local COMPLETO, com os módulos e a IHM montados e ligados (ensaiado na montadora com os módulos). "
           "A instaladora não desmonta nem remonta módulos: só movimenta, posiciona, fixa e faz as ligações externas desta cotação.")
    for t in [f"Movimentar em pé, sem inclinar, com os módulos montados ({_pm_txt}): içamento pelos olhais ou paleteira na base; "
              "prever o caminho até a sala (portas, rampas, piso) e informar o equipamento de movimentação na proposta.",
              "Fixar a base no piso (chumbadores) e nivelar; ligar a barra PE do painel à malha de terra da subestação. Furação dos "
              "chumbadores e posição/cotas da abertura de passagem de cabos na base: conforme o desenho de base da montadora, "
              "entregue antes da obra – PONTO DE ESPERA: não furar o piso nem abrir a canaleta/eletroduto de chegada antes de "
              "receber esse desenho aprovado pela Electric.",
              "Não furar nem soldar no painel sem autorização: as aberturas de cabos já vêm nas placas de passagem."]:
        D.item(t)

    D.titulo(1, "6", "Circuitos de força QGBT → painel")
    lin = [["Circuito", "Origem", "Destino", "Cabo (por circuito)", "Comprimento", "Critérios atendidos"]]
    for g in gabs:
        c = g["cabo"]
        _j = gabs.index(g)
        _res = (getattr(ped, "reservas_qgbt", None)
                or re.findall(r"DJ\d+-\d+", str(getattr(ped, "ponto_ligacao", "") or "")
                              + " " + str((getattr(ped, "unifilar_cliente", None) or {}).get("ponto_ligacao", ""))))
        _orig = f"gaveta reserva do QGBT {_res[_j]}" if _j < len(_res) else "gaveta reserva do QGBT"
        _cw = next((k for k, c_ in cab.items() if c_.get("para") == g["geral"]["tag"] and str(c_.get("de", "")).startswith("-QF")), "")
        _qf = str(cab.get(_cw, {}).get("de", "")).split(" ")[0]
        if _qf:
            _orig = f"{_qf} – " + _orig
        lin.append([_cw or g["geral"]["tag"], _orig, f"{PA.rotulo_grupo(pn, _j)} – geral do painel {g['geral']['tag']}", c["texto"],
                    f"≈ {Lal:g} m{prem('dist_qgbt_m')}",
                    f"Iz {c['Iz']} A; queda {_v(c['dU_pct'], 2)} % (fundamental)"          # v1.54.0 (banca M cabos): queda do AHF
                    + (f", tensão harmônica {_v(c['dUh_pct'], 2)} %" if c.get("dUh_pct") else "")
                    + f"; curto S ≥ {c['S_cc_min']:g} mm²"])
    if len(lin) > 1:
        D.tabela(lin, [45, 85, 70, 140, 65, 75])
        if cab:
            D.par("Tags do esquema elétrico (anexo): cabos -W1x (fases + PE no mesmo circuito), disjuntores do QGBT -QFx, gerais do "
                  "painel -Q0x – identificar os cabos com esses tags nas duas pontas.", pequeno=True)
    _tar = _item_el(el, "Ambiente", "Temperatura de projeto do ar") or ""
    _mt = re.search(r"(\d+(?:[.,]\d+)?)\s*°C\s*\(cabos", _tar)
    _T_cabo = (_mt.group(1) if _mt else (re.search(r"(\d+(?:[.,]\d+)?)\s*°C", _tar) or [None, f"{getattr(ped, 'amb_c', 40):g}"])[1])
    _c0 = (gabs[0].get("cabo") or {}) if gabs else {}
    _ntrif = sum(int((g.get("cabo") or {}).get("paralelos") or 1) for g in gabs) if getattr(ped, "bandeja_compartilhada", True) else \
        int(_c0.get("paralelos") or 1)
    if _c0:
        from .painel3d import _d_cabo
        _Dc = _d_cabo(float(_c0.get("secao") or 0))
        _Dpe = _d_cabo(float(_c0.get("pe") or 0))
        _npe = sum(int((g.get("cabo") or {}).get("n_pe") or 1) for g in gabs)
        _larg = _ntrif * 2 * _Dc + (_ntrif - 1) * _Dc + _npe * (_Dpe + _Dc)       # trifólio ≈ 2 Ø; 1 Ø entre trifólios; PE ao lado
        _lw = next((w for w in (200, 300, 400, 500, 600, 800) if w >= _larg * 1.1), None)
        D.tabela([["Base do dimensionamento do cabo", "Valor"],
                  ["Temperatura do ar no percurso", f"{_T_cabo} °C (ar máximo do ano extremo na sala; FCT {_v(float(_c0.get('FCT') or 0), 2)}, "
                                                    "IEC 60364-5-52 tab. B.52.14, isolação 90 °C)"],
                  ["Método de instalação", "F – leito/bandeja perfurada, cabos unipolares em trifólio, em UMA só camada "
                                            "(IEC 60364-5-52 / NBR 5410)"],
                  (["Agrupamento", f"{_ntrif} trifólios no mesmo leito ({len(gabs)} alimentadores × "
                                  f"{int(_c0.get('paralelos') or 1)} por fase): FCA {_v(float(_c0.get('FCA') or 0), 2)} "
                                  f"({_fca_txt(_c0)})"]
                   if getattr(ped, "bandeja_compartilhada", True) else
                   ["Agrupamento", f"UM LEITO POR ALIMENTADOR ({len(gabs)} leitos): {_ntrif} trifólios por leito, FCA "
                                   f"{_v(float(_c0.get('FCA') or 0), 2)} ({_fca_txt(_c0)}); "
                                   "os leitos afastados entre si ≥ 300 mm ou separados por septo – não juntar os alimentadores no mesmo leito"]),
                  # v1.54.0 (banca M cabos): a tab. 42 vale para cabos encostados – o espaçamento é folga, não condição do FCA
                  ["Espaçamento", "≥ 1 diâmetro de cabo entre trifólios (folga: os fatores da NBR 5410 tab. 42 valem para cabos "
                                  "encostados); PE ao lado, fora dos trifólios"],
                  ["Arranjo dos paralelos", "cada trifólio com L1-L2-L3; comprimentos iguais (± 1 %) e a mesma ordem de fases nas duas "
                                            "pontas (divisão igual da corrente – NBR 5410 §6.2.5.7)"],
                  ["Largura do leito", f"≈ {_larg:.0f} mm ocupados (Ø do cabo ≈ {_Dc:.0f} mm, estimado) → leito de "
                                       + (f"{_lw} mm ou maior" if _lw else "largura a definir (dividir em 2 leitos)")
                                       + " – ESTIMATIVA: conferir com o Ø do cabo ofertado"]], [150, 330])
        _alt = (gabs[0].get("cabo_alt") or {}) if gabs else {}
        if getattr(ped, "alimentador_sem_sobrecarga", False):
            # v1.54.0 (banca M cabos): o ajuste real (Ir 800 A num disjuntor de 1000 A), não "Ir = In"
            _irs = sorted({round(float(g_.get("Ir_qgbt") or 0)) for g_ in gabs if g_.get("Ir_qgbt")})
            _inq = float(getattr(ped, "disj_qgbt_a", 0) or 0)
            _ir_txt = ((f" (ajustado em Ir = {', '.join(f'{x:g}' for x in _irs)} A" + (f" num disjuntor de {_inq:g} A)" if _inq else ")"))
                       if _irs else "")
            D.par("Critério do cabo: Iz ≥ IB (corrente máxima dos módulos), SEM proteção de sobrecarga – os módulos limitam a própria "
                  "corrente à nominal (IEC 60364-4-43 §433.3.1 b), base da NBR 5410); o disjuntor do QGBT"
                  + _ir_txt + " protege o cabo "
                  "contra curto-circuito (verificação adiabática acima). Por isso Ir > Iz não é erro neste circuito. PREMISSA até a "
                  "confirmação do fornecedor dos módulos: cotar como OPCIONAL o cabo para Iz ≥ In do disjuntor"
                  + (f" ({_alt.get('paralelos')} × {_alt.get('secao'):g} mm² por fase, mesmo arranjo)" if _alt.get("secao") else "")
                  + ", para o caso de ele não confirmar.")
    for t in ["Cabos unipolares Cu 0,6/1 kV XLPE/EPR 90 °C, lançados em leito perfurado em trifólio, espaçados (método F da "
              "NBR 5410/IEC 60364-5-52, o adotado no dimensionamento). Outro método, outra temperatura ou mais circuitos no mesmo "
              "leito mudam a seção: consultar a Electric antes.",
              "Terminais de compressão estanhados com ferramenta e matriz do fabricante do terminal; torque conforme o disjuntor e o "
              "painel, marcado após o aperto; identificação de fase nas duas pontas.",
              "Medir os comprimentos reais na vistoria e informar na proposta: o comprimento muda a queda de tensão e o curto no cabo.",
              # v1.54.0 (banca H15): raio mínimo de curvatura – dado do fabricante do cabo (sem valor normativo fixado aqui)
              "Raio mínimo de curvatura dos cabos de força: conforme o fabricante do cabo ofertado (informar o valor na proposta). "
              "Verificar na vistoria as curvas do leito e a chegada ao painel (placa de passagem e bornes dos disjuntores gerais) "
              "com esse raio; se não couber, avisar a Electric antes da compra do cabo (ponto de espera).",
              "PONTO DE ESPERA: a corrente de curto no painel (suportabilidade do barramento e placa) e a energia de arco da etiqueta foram "
              + (f"calculadas com o alimentador de ≈ {Lal:g} m. " if Lal else "calculadas com o comprimento estimado do alimentador. ")
              + "Informar o comprimento real à Electric ANTES de comprar o cabo; a Electric reverifica e libera por escrito. Cabo mais "
              "curto aumenta o curto no painel; mais longo pode mudar a etiqueta de arco."]:
        D.item(t)

    D.titulo(1, "7", "Disjuntores de saída do QGBT")
    Ik, In_q = float(cc.get("Ik_ka") or 0), float(getattr(ped, "disj_qgbt_a", 0) or 0)
    _fq, _mq = (getattr(ped, "disj_qgbt_fabricante", "") or "").strip(), (getattr(ped, "disj_qgbt_modelo", "") or "").strip()
    ir = sorted({round(float(g.get("Ir_qgbt") or 0)) for g in gabs if g.get("Ir_qgbt")})
    _ii_q = float(cc.get("Ii_qgbt_max_ka") or 0)                 # v1.54.0 (banca H7): Ii máximo do -QF pela memória elétrica
    _ik1 = float(cc.get("Ik1_min_fim_ka") or 0)
    _iarc = float((cc.get("geral_unico") or {}).get("I_arc_min_ka") or 0)
    _t_q = float(cc.get("t_qgbt_ms") or 50)
    D.tabela([["Item", "Valor"],
              ["Fornecimento", "da instaladora (disjuntores novos): as gavetas reserva do QGBT estão sem disjuntor"],
              *([["Tags no esquema", ", ".join(_tg_qf) + " (um por alimentador)"]] if _tg_qf else []),
              ["Quantidade", (f"{len(gabs)} (um por alimentador do filtro: esquerdo e direito, uma reserva do QGBT para cada)"
                              if um_gab else f"{len(gabs) or 1} (um por painel do filtro)")],
              ["Fabricante e modelo", (f"{_fq} {_mq}".strip() + " – o mesmo do chassi existente, para encaixar sem adaptação"
                                       if (_fq or _mq) else "o mesmo fabricante e linha do chassi existente")],
              ["Tipo", "extraível, compatível com os chassis (berços) existentes nas gavetas reserva do QGBT"
                       + (f", corrente nominal {In_q:g} A" if In_q else "")],
              # v1.54.0 (banca H7 / M cabos): um tempo só para o -QF – cabo, PE e arco do lado de linha com o MESMO ajuste; Ii máximo
              # pelo Ik1 mínimo fase-PE no fim do cabo (NBR 5410 §5.1.2.2.4) e pela corrente de arco reduzida mínima (IEEE 1584)
              ["Ajuste exigido do curto (cabo, PE, contatos indiretos e arco)",
               "INSTANTÂNEO ativo"
               + (f" com Ii ≤ {_v(_ii_q, 1)} kA" if _ii_q else "")
               + " e curto retardado (S) DESLIGADO"
               + (f"; Ii também acima da corrente de energização do filtro (valor do fornecedor dos módulos, enviado pela Electric). "
                  f"Base do Ii: menor entre a corrente mínima de falta fase-PE no fim do cabo ({_v(_ik1, 1)} kA, IEC 60909 c_min, condutores "
                  f"quentes) e a corrente de arco reduzida mínima nos terminais do painel ({_v(_iarc, 1)} kA, IEEE 1584-2018, pior "
                  f"configuração), dividida por 1,2 (tolerância do disparo): a falta cai no instantâneo (seccionamento automático, NBR 5410 "
                  f"§5.1.2.2.4). " if _ii_q and _ik1 and _iarc else "; Ii abaixo da menor corrente de falta no fim do cabo e acima da "
                  "corrente de energização do filtro (valor do fornecedor dos módulos, enviado pela Electric). ")
               + f"O cabo, o PE e a etiqueta de arco do lado de linha foram calculados com eliminação em {_t_q:.0f} ms com esse ajuste "
               "(PREMISSA – IEEE 1584, ≈ 3 ciclos): informar na proposta a faixa de ajuste do instantâneo, o tempo total de interrupção "
               "e o I²t de passagem do disjuntor ofertado; se não atender, avisar a Electric antes da compra do cabo (ponto de espera)"],
              ["Unidade de proteção", "eletrônica com funções L, S e I (longo, curto retardo e instantâneo)"
                                      + (f"; ajuste Ir = {', '.join(f'{x:g}' for x in ir)} A" if ir else "")],
              ["Capacidade de interrupção", (f"Icu ≥ Ik3 = {_ka_cima(Ik)} kA em 380/415 V (Ik3 máximo calculado na barra do QGBT, IEC 60909). "
                                             "Confirmar no catálogo do fabricante do disjuntor qual versão de poder de corte da linha "
                                             "do chassi existente atende esse valor (as versões de menor poder de corte da mesma linha "
                                             "podem não atender) e a compatibilidade dessa versão com o chassi instalado; informar na "
                                             "proposta a versão e o Icu ofertados")
                                            if Ik else "conforme o curto do QGBT"],
              ["Acessórios", "bloqueio por cadeado; entre o QGBT e o filtro vão SÓ as 3 fases e o PE (nenhum contato, comando ou sinal "
                              "do disjuntor do QGBT para o filtro); contatos auxiliares só se o cliente pedir para a supervisão dele"],
              ["Ligação ao filtro", "somente 3 fases + PE por alimentador (sem neutro, sem cabo de comando)"]],
             [150, 330])
    _bq = (getattr(ped, "unifilar_cliente", None) or {}).get("barramento") or {}
    _mk = re.search(r"(\d+(?:[.,]\d+)?)\s*kA", str(_bq.get("descricao") or ""))
    _Icw_q = float(_bq.get("Icw_ka") or (_mk.group(1).replace(",", ".") if _mk else 0) or 0)
    if _Icw_q and Ik and _Icw_q < Ik:                   # v1.53.1 (2ª auditoria 6): barramento existente abaixo do curto calculado
        D.item(f"ATENÇÃO – barramento do QGBT existente: {_v(_Icw_q, 0)} kA (desenho do cliente) contra Ik3 máximo calculado de "
               f"{_v(Ik, 1)} kA na barra (IEC 60909, c = 1,10). Antes de cotar, verificar com o fabricante do QGBT a suportabilidade "
               "do barramento e das derivações das gavetas reserva (Icw 1 s e Ipk) para esse curto, e informar na proposta o "
               "resultado; o Icu dos disjuntores novos sozinho não resolve isso. Se não suportar, a Electric define com o cliente a "
               "solução (limitação do curto a montante ou reforço) – não instalar sem essa confirmação.")
    D.item("Disponibilidade: confirmar com o fabricante do disjuntor se a linha do chassi existente ainda é fornecida nova (a linha "
           "pode ter sido substituída) e qual versão dela tem Icu ≥ "
           + (f"{_ka_cima(Ik)} kA" if Ik else "Ik3 da barra") + " em 380/415 V. Se não houver disjuntor novo compatível, propor o "
           "equivalente atual compatível com o chassi existente ou a troca do chassi, cotados à parte e com o prazo de entrega.")
    D.item("Confirmar na vistoria, pela plaqueta do chassi, o modelo, a corrente nominal, a versão de capacidade de interrupção e o "
           "tipo de unidade de proteção compatíveis; a capacidade de interrupção do disjuntor não pode ser menor que o curto da barra.")
    D.item("Inspecionar os chassis antes de cotar (a ET do cliente informa possível oxidação): cotar à parte a troca do chassi, com o "
           "preço e o prazo, caso necessário.")
    D.item("Ajustes finais de proteção conforme o estudo de seletividade da Electric com o disjuntor de entrada do QGBT.")

    D.titulo(1, "8", "TCs e cabos dos TCs")
    tce = el.get("tc") or {}
    _rc = _item_el(el, "TC", "Relação e classe") or f"{tc['relacao']} classe {tc['classe']}"
    _td = _item_el(el, "TC", "Corrente térmica / dinâmica")
    _In_bq = float(((getattr(ped, "unifilar_cliente", None) or {}).get("barramento") or {}).get("In_a") or 0)
    D.tabela([["Item", "Valor"],
              ["Fornecimento", "da instaladora: TCs novos, cabos, bornes de aferição/curto e instalação no barramento do QGBT"],
              ["TCs", f"{tc['qtd']} × {_rc.split(' (')[0]} (IEC 61869-2)"],
              ["Carga nominal", f"{tc['carga_va']} (laço calculado na memória elétrica: cabo + módulo + bornes, com folga de 1,25)"],
              *([["Tags no esquema", ", ".join(_tg_t) + (f"; cabo {_cb_tc['id']}" if _cb_tc else "")
                  + (f"; régua {', '.join(_rg_tc)} no painel" if _rg_tc else "")]] if _tg_t else []),
              *([["Suportabilidade", (f"Ith ≥ {_ka_cima(Ik)} kA 1 s" if Ik else "")
                  + (", " + re.sub(r"^.*?(Idyn[^,;]*).*$", r"\1", _td) if "Idyn" in _td else "")
                  + " – igual ou maior que o curto na barra do QGBT (IEC 61869-1)"]] if (_td or Ik) else []),
              ["Tipo construtivo", f"{tc['tipo']}, com janela para o barramento de "
                                   + (f"{_In_bq:g} A " if _In_bq else "")
                                   + "do QGBT – medir a seção das barras na vistoria e informar o modelo e a janela ofertados"],
              ["Posição", tc["local"]],
              ["Cabo dos TCs", re.sub(r"\s*\((?:[A-Z]{2,4} )?pág\.? ?[\d/\- ]+\)", "", f"{tc['cabo']}")
                               + (f" – ≈ {Ltc:g} m{prem('dist_tc_m')}" if Ltc else "")],
              ["Ligação", re.sub(r"\s*\((?:comparativo|manual|brochura)[^)]*\)", "",
                                 tc.get("serie", "secundários em série por todos os módulos, retornando ao S2"))
                          + (f" – bornes {', '.join(_rg_tc)} do painel (esquema anexo)" if _rg_tc else "")]], [150, 330])
    for t in ["Instalar com o barramento desligado e aterrado temporariamente; P1 voltado para a fonte (transformador); a mesma "
              "polaridade nas três fases.",
              "Bornes seccionáveis com curto em cada TC: o secundário nunca pode ficar aberto com o barramento energizado.",
              "Cabo dos TCs em eletroduto ou eletrocalha separados da força (≥ 200 mm), blindagem aterrada só no painel do filtro.",
              "Aterrar o S2 do circuito dos TCs num ponto só, no QGBT (pela instaladora) – nunca também no painel do filtro."]:
        D.item(t)

    D.titulo(1, "9", "Leitos, eletrocalhas e encaminhamento")
    for t in ["Fornecer e instalar leito perfurado (força) e eletrocalha ou eletroduto (sinal e comunicação), com suportes, curvas, "
              "tampas e aterramento contínuo, pela rota definida na vistoria (canaleta de piso existente ou leito aéreo).",
              "Dimensionar a ocupação pela NBR 5410 e manter os cabos de força em uma só camada, espaçados (método F).",
              "Vedar as passagens por paredes e pisos com material corta-fogo e recompor o acabamento."]:
        D.item(t)

    D.titulo(1, "10", "Comunicação e medidor")
    _x485 = str((_cb_bms or {}).get("de", "")).split("/")[-1] if _cb_bms else ""
    _l485 = float((_cb_bms or {}).get("comp_m") or 0)
    D.item("Toda a monitoração do filtro (estado, alarmes, falhas, medições) é feita pela IHM do filtro, sem nenhum contato ou "
           "comando por fio. BASE desta cotação: Modbus RTU pela RS485"
           + (f" – cabo {_cb_bms['id']}, par trançado blindado 120 Ω + GND, da régua {_x485} do painel" if _cb_bms else
              " – par trançado blindado 120 Ω + GND, da régua de comunicação do painel")
           + " até o ponto da rede de supervisão indicado pelo cliente"
           + (f" (≈ {_l485:g} m – PREMISSA, confirmar na vistoria)" if _l485 else "")
           + ", com eletroduto/eletrocalha e identificação.")
    D.item("OPCIONAL, cotado à parte: Modbus TCP pela Ethernet (cabo Cat6 F/UTP"
           + (f" a partir da tomada RJ45 {_rj45} do painel" if _rj45 else "") + "), se o cliente preferir; e um gateway, se o "
           "sistema do cliente não aceitar Modbus diretamente (protocolo a confirmar com o cliente).")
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
    _gu = (cc.get("geral_unico") or {})
    if _gu.get("E_linha"):                               # v1.53.1 (auditoria 23): energia incidente calculada pela plataforma
        from . import arco as AR
        _me = re.match(r"\s*(\d+(?:\.\d+)?)", _item_el(el, "Curto", "Energia incidente – lado de linha do geral"))
        _E_txt = (_me.group(1).replace(".", ",") if _me else _v(_gu["E_linha"] + 1e-9, 1))     # mesmo valor do documento ao fabricante
        # v1.54.0 (banca H7/H8): tempo = o do instantâneo exigido na seção 7 (o mesmo do cabo); pior configuração e fronteira de arco
        D.item(f"Energia incidente nos terminais de entrada do painel (lado de linha dos disjuntores gerais, alimentados pelo QGBT): "
               f"≈ {_E_txt} cal/cm² a 455 mm (IEEE 1584-2018, pior configuração de eletrodos"
               + (f" {_gu['EC_linha']}" if _gu.get("EC_linha") else "")
               + f", eliminação em {_v(_gu.get('t_montante_ms') or 0, 0)} ms pelo disjuntor do QGBT"
               + ("" if getattr(ped, "t_protecao_montante_ms", 0) else " com o ajuste do instantâneo exigido na seção 7")
               + (f"; fronteira de arco ≈ {_v(_gu['AFB_linha_mm'] / 1000, 2)} m" if _gu.get("AFB_linha_mm") else "")
               + f"; {AR.categoria(_gu['E_linha'])}). Todo o trabalho de ligação é feito desenergizado e bloqueado a montante (NR-10 10.5); "
               "nas atividades com risco de exposição (verificação de ausência de tensão, inserção dos disjuntores no QGBT, "
               "energização) usar vestimenta e EPI compatíveis com essa energia e respeitar a fronteira de arco, com procedimento e "
               "análise de risco aprovados pelo cliente.")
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
              ", fornecimento do medidor") + ", comunicação Modbus TCP/Ethernet (em vez da RS485) e gateway, horas extras de janela.",
              "Resposta à matriz da seção 4, desvios e marcas propostas; prazo, condições de pagamento, validade e garantia."]:
        D.item(t)

    pend = [p_ for p_ in (getattr(ped, "pendencias", None) or []) if isinstance(p_, str)]
    if pend:
        D.titulo(1, "16", "Pontos em aberto do projeto")
        for t in pend:
            D.item(ajp(t))

    an = list(anexos or [])
    DM.FAB_ALVO = fab_ant
    fp = fotos_pdf(ped, os.path.join(pasta, f"_Fotos_Campo_{cod}.pdf"))
    if fp:
        an.append(("Fotos do levantamento de campo", fp))
    an = docs_cliente(ped, pasta) + an
    _esq = os.path.join(os.path.dirname(pasta), "04_Montadora", f"Esquema_Eletrico_{cod}.pdf")
    if os.path.isfile(_esq) and not any(os.path.abspath(f) == os.path.abspath(_esq) for _, f in an):
        an.append(("Esquema elétrico – força, medição (TC), comunicação, régua de bornes -X1/-X14, lista de conexões e de cabos", _esq))
    if an:
        D.titulo(1, "A", "Anexos", quebra=True)
        D.par("Os documentos a seguir fazem parte desta especificação; os marcadores do PDF abrem cada um.")
        for i, (t, _) in enumerate(an, 1):
            D.item(f"A.{i} – {t}")
    arq = os.path.join(pasta, f"RFQ_Instalacao_{cod}.docx")
    d.save(arq)
    try:                                                # v1.53.1 (4ª auditoria): e-mail que encaminha o RFQ (o RFQ remete a ele)
        _pz_txt = f"{_pz_resp} dias úteis" if _pz_resp else "10 dias úteis do recebimento"
        _em = [f"Assunto: Pedido de cotação – instalação no local – {nome_eq} – {cli} ({_loc(local)})", "",
               f"Prezada equipe{(' ' + inst) if inst_nome else ''},", "",
               f"Encaminhamos o pedido de cotação {cod_doc} para a instalação no local do painel do {nome_eq} do projeto {cli}, "
               "com o fornecimento de todo o material de instalação (escopo na seção 2 do RFQ).", "",
               f"Prazo para a proposta: {_pz_txt}.",
               "Vistoria: favor agendar conosco antes de enviar a proposta (local descrito na seção 3 do RFQ).", "",
               "Anexos:", f"- RFQ_Instalacao_{cod}.pdf (este pedido; os anexos abaixo também estão dentro do PDF)"]
        _em += [f"- A.{i} – {t}" for i, (t, _) in enumerate(an, 1)]
        _em += ["", "Ficamos à disposição para dúvidas.", "", "Electric Service – Engenharia"]
        with open(os.path.join(pasta, "Email_Instalacao.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(_em) + "\n")
    except OSError as e:
        log(f"Email_Instalacao.txt não gravado: {e}")
    out = RM.finalizar(D, arq, an, cod_doc, "Pedido de cotação – instalação no local", "RFQ da instalação", log)
    for _, f in an:                                     # cópias temporárias (fotos e documentos do cliente) – já estão no PDF
        if os.path.basename(f).startswith("_") and os.path.dirname(f) == pasta:
            try:
                os.remove(f)
            except OSError:
                pass
    return out
