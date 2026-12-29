"""v1.59.0 – RFQ da INSTALAÇÃO NO LOCAL do banco dessintonizado, do filtro sintonizado e do filtro senoidal (em caixa), em português,
no mesmo padrão do RFQ de instalação do filtro ativo (fsen/rfq_instalacao.py).

Pedido do engenheiro (27/12/2026): "a proposta de instalação com os painéis em 3D e demais alterações como você fez para o AHF, fez
para todos os outros tipos de filtros?" → "Sim, pode fazer". Regra da casa (26/12/2026): o RFQ de instalação mostra onde o painel fica,
os espaços livres, as rotas de força + PE e o sinal separado – vale para todos os tipos de filtro.

Fonte única: posição, rotas, comprimentos e verificações vêm de fsen/instalacao_local.py (planta do cliente no campo `instalacao` do
pedido; sem planta, LOCAL ILUSTRATIVO marcado como PREMISSA); cabo de entrada e disjuntor geral do banco de fsen/banco.py; caixa, perdas
e cabo do senoidal do arranjo e do estudo do sistema. A instaladora recebe só o que precisa para cotar.
"""
from __future__ import annotations

import datetime as _dt
import os

from . import instalacao_local as IL
from . import rfq_instalacao as RI
from . import rfq_montadora as RM
from . import rtm_rfq as RR

_v, _dec = RI._v, RI._dec


def _g(ped, k, d=None):
    """Campo do pedido (dataclass do banco ou dict do senoidal)."""
    if isinstance(ped, dict):
        return ped.get(k, d)
    return getattr(ped, k, d)


def layout(ped, res, pn, pasta, cod, eq, fonte, tag, tc, porta_traseira, log=print):
    """Gera a localização (planta do cliente, se houver; senão local ilustrativo) e devolve o layout."""
    cfg = IL.cfg_de(ped) or IL.cfg_generico(eq, fonte=fonte, tag=tag, tc=tc, porta_traseira=porta_traseira)
    try:
        return IL.gerar(ped, res, pn, pasta, cod, log, eq=eq, cfg=cfg)
    except Exception as ex:                             # noqa: BLE001
        import traceback
        log(f"   (localização da instalação não gerada: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-600:]}")
        return None


def _secao_local(D, lay, fonte):
    a, cfg = lay["arquivos"], lay["cfg"]
    if cfg.get("generico"):
        D.quadro(["LOCAL ILUSTRATIVO – PREMISSA",
                  f"A planta do local não foi informada. Os desenhos abaixo mostram uma sala típica, com o {fonte} numa parede, só para "
                  "explicar o que a instalação inclui (posição, espaços livres, rota dos cabos e do sinal). A posição real, a saída dos "
                  f"cabos do {fonte} e os comprimentos são confirmados na vistoria, antes da proposta."])
    D.titulo(2, "3.1", "Posição do painel e rota dos cabos (planta)")
    D.par(f"Coordenadas em metros a partir do canto do {lay['qgbt'].get('id', fonte)}. A posição atende aos afastamentos de frente e de "
          f"trás e ao corredor do {fonte} e dá o menor comprimento de cabo + obra civil nova.")
    D.figura(a["planta_png"], 470)
    D.titulo(2, "3.2", "Corte")
    D.figura(a["corte_png"], 470)
    if a.get("bim_iso") or a.get("iso_png"):
        D.titulo(2, "3.3", "Modelo 3D da instalação (BIM)")
        D.par("Vista geral: painel, espaços livres de frente e de trás, giro das portas no piso, leito com os cabos e o PE"
              + (" e eletroduto do sinal." if lay.get("rota_tc") else "."), pequeno=True)
        D.figura(a.get("bim_iso") or a["iso_png"], 470)
        if a.get("bim_canaleta"):
            D.par("Detalhe do leito: saída dos cabos, trifólios com o PE encostado, suportes e entrada pela base do painel.", pequeno=True)
            D.figura(a["bim_canaleta"], 470)
    D.titulo(2, "3.4", "Rotas, comprimentos e verificações")
    rows = [["Circuito", "Rota", "Comprimento"]]
    for r in lay["rotas"]:
        cb = next((c for c in lay["eq"].get("cabos") or [] if c.get("tag") == r["tag"]), {})
        rota = ("canaleta no piso até a base do painel" if lay["tipo_rota"] == "piso" else f"leito aéreo a {r['pts'][1][2]:.1f} m")
        rows.append([f"Alimentador {fonte} → painel" + (f" – {cb['texto']}" if cb.get("texto") else ""),
                     rota + "; PE junto, na mesma rota", f"≈ {r['L_cabo']:.1f} m por condutor"])
    if lay.get("rota_tc"):
        rows.append([f"Sinal do TC ({fonte} → controlador do painel)", "eletroduto de aço galvanizado próprio, aterrado nas 2 pontas "
                     "(IEC 60364-4-44 tab. 444.1)", f"≈ {lay['rota_tc']['L']:.1f} m"])
    D.tabela(rows, [170, 220, 90])
    D.tabela([["Verificação", "Valor", "Critério", "Situação", "Fonte"]]
             + [[v["item"], v["valor"], v["criterio"], v["st"], v["fonte"]] for v in lay["verificacoes"]], [85, 105, 90, 45, 155])
    D.par("Comprimentos = percurso × 1,05 + 1,0 m por ponta (PREMISSA). Arquivos para sobrepor ao projeto do cliente: "
          f"{os.path.basename(a['dxf'])} (DXF) e {os.path.basename(a['ifc'])} (IFC4, visualizador BIM).", pequeno=True)


def gerar(tipo, ped, eq, lay, pasta, cod, dados, versao="", anexos=None, log=print):
    """tipo: 'banco' | 'sintonizado' | 'senoidal'. dados: textos do equipamento (titulo, linha_capa, painel [linhas], circuitos
    [linhas], sinal [itens], ensaios_extra [itens], fonte (nome do quadro de origem)). Devolve o PDF (ou o docx)."""
    from . import relatorio_final as RF
    fonte = dados.get("fonte", "QGBT")
    nome_eq = dados["nome_eq"]
    cli = str(_g(ped, "cliente", "") or "").upper()
    local = str(_g(ped, "cidade_uf", "") or _g(ped, "local", "") or "").upper()
    hoje = _dt.date.today()
    cod_doc = dados.get("cod_doc") or f"RFQ-INST-{cod}"[:24]
    inst = "Empresa de instalações elétricas"
    RF_mod = RF.MODELO
    RF.MODELO = RR.MODELO
    try:
        d = RF._preparar_modelo(cod_doc, "INSTALAÇÃO NO LOCAL", cli, local, hoje,
                                ["PEDIDO DE COTAÇÃO – INSTALAÇÃO NO LOCAL", cli + (f" – {local}" if local else ""), dados["linha_capa"]])
    finally:
        RF.MODELO = RF_mod
    RR.ajustar_capa(d, inst, "pt", hoje)
    for _i, _p in enumerate(d.paragraphs[:40]):
        if _p.text.strip() == "Preparado por:" and _i + 1 < len(d.paragraphs):
            _a = d.paragraphs[_i + 1]
            for _r in _a.runs:
                _r.text = ""
            (_a.runs[0] if _a.runs else _a.add_run("")).text = "Electric Service – Engenharia"
            break
    D = RR._Doc(d, "pt", lambda s: s)
    _par0, _item0, _tab0 = D.par, D.item, D.tabela                  # vírgula decimal em todo o texto PT
    D.par = lambda t, *a, **k: _par0(_dec(t), *a, **k)              # noqa: E731
    D.item = lambda t, *a, **k: _item0(_dec(t), *a, **k)            # noqa: E731
    D.tabela = lambda L, *a, **k: _tab0([[_dec(c) if isinstance(c, str) else c for c in row] for row in L], *a, **k)   # noqa: E731

    D.titulo(1, "1", "Apresentação")
    D.par(f"Prezada equipe, pedimos a sua cotação para a instalação no local do {nome_eq} do projeto {cli}, com o fornecimento de todo "
          "o material de instalação. Este documento reúne o escopo, o local, o equipamento, os circuitos a instalar e os ensaios. Onde a "
          "sua experiência indicar um caminho melhor, a sugestão é bem-vinda – basta registrar na proposta.")
    D.par("Contato para dúvidas, agendamento da vistoria e envio da proposta: Electric Service – Engenharia, pelo e-mail que encaminha "
          "este pedido (Email_Instalacao.txt, nesta pasta). Prazo de resposta: 10 dias úteis do recebimento.")

    D.titulo(1, "2", "Escopo de fornecimento", quebra=True)
    D.tabela([["Instaladora (esta cotação)", "Electric", "Cliente"],
              [dados["escopo_inst"], dados["escopo_electric"],
               f"Liberação do local e dos desligamentos; reserva ou espaço no {fonte}; acompanhamento da equipe de manutenção."]],
             [200, 150, 130])

    D.titulo(1, "3", "Local da instalação", quebra=True)
    if lay and lay.get("ok"):
        _secao_local(D, lay, fonte)
    else:
        D.par(f"Local a definir na vistoria (planta do local não informada): posição do equipamento, rota dos cabos a partir do {fonte} e "
              "espaços livres conforme a seção 4.")

    D.titulo(1, "4", "Equipamento a instalar", quebra=True)
    D.tabela([["Item", "Valor"]] + dados["painel"], [150, 330])

    D.titulo(1, "5", "Circuitos de força")
    D.tabela([["Item", "Valor"]] + dados["circuitos"], [150, 330])
    for t in dados.get("circuitos_notas", []):
        D.item(t)

    if dados.get("sinal"):
        D.titulo(1, "6", dados.get("titulo_sinal", "Sinal e comando"))
        for t in dados["sinal"]:
            D.item(t)

    n = 7 if dados.get("sinal") else 6
    D.titulo(1, str(n), "Sequência de execução e desligamentos", quebra=True)
    for t in [f"Sem desligamento: vistoria, plano de trabalho para aprovação do cliente, leitos/canaletas, posicionamento e fixação do "
              f"equipamento, lançamento dos cabos até o {fonte} sem conectar.",
              f"Com o {fonte} desligado e bloqueado (janela aprovada pelo cliente): ligação dos cabos de força"
              + (" e do sinal" if dados.get("sinal") else "") + ", reaperto e conferência.",
              "Religação; energização e comissionamento pela Electric, com a instaladora de apoio."]:
        D.item(t)

    D.titulo(1, str(n + 1), "Ensaios da instalação")
    for t in (["Resistência de isolamento dos cabos de força (1000 V cc) entre fases e fase-terra, antes da ligação.",
               "Continuidade do PE e da ligação à malha; sequência de fases igual à da origem.",
               "Torque dos terminais (com marcação) e termografia na energização, com carga."]
              + dados.get("ensaios_extra", [])
              + ["Relatório dos ensaios assinado pelo responsável técnico, com os instrumentos e a calibração."]):
        D.item(t)

    D.titulo(1, str(n + 2), "Segurança, meio ambiente e documentação")
    for t in ["NR-10 (bloqueio e etiquetagem), NR-35 quando houver trabalho em altura, análise de risco por atividade e EPI/EPC.",
              "Recolher e destinar resíduos e embalagens em local licenciado, com comprovante; área limpa ao final.",
              "Entregar: as built (rotas, circuitos, identificação), relatório de ensaios, fotos e ART."]:
        D.item(t)

    D.titulo(1, str(n + 3), "O que pedimos na proposta", quebra=True)
    for t in ["Preço por grupo: movimentação e posicionamento; leitos/canaletas e suportes; cabos de força e terminações"
              + ("; sinal" if dados.get("sinal") else "") + "; ensaios e documentação; mobilização.",
              "Itens opcionais em separado: obra civil (canaleta nova), disjuntor de saída na origem (se não houver reserva) e horas extras.",
              "Prazo dos serviços no local, número de desligamentos, condições de pagamento, validade e garantia da instalação."]:
        D.item(t)

    an = list(anexos or [])
    if an:
        D.titulo(1, "A", "Anexos", quebra=True)
        for i, (t, _) in enumerate(an, 1):
            D.item(f"A.{i} – {t}")
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, f"RFQ_Instalacao_{cod}.docx")
    d.save(arq)
    try:
        em = [f"Assunto: Pedido de cotação – instalação no local – {nome_eq} – {cli}", "", "Prezada equipe,", "",
              f"Encaminhamos o pedido de cotação {cod_doc} para a instalação no local do {nome_eq} do projeto {cli}, com o fornecimento de "
              "todo o material de instalação (escopo na seção 2 do RFQ).", "", "Prazo para a proposta: 10 dias úteis do recebimento.",
              "Vistoria: favor agendar conosco antes de enviar a proposta.", "", "Anexos:",
              f"- RFQ_Instalacao_{cod}.pdf"] + [f"- A.{i} – {t}" for i, (t, _) in enumerate(an, 1)] + \
             ["", "Ficamos à disposição para dúvidas.", "", "Electric Service – Engenharia"]
        with open(os.path.join(pasta, "Email_Instalacao.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(em) + "\n")
    except OSError as e:
        log(f"Email_Instalacao.txt não gravado: {e}")
    return RM.finalizar(D, arq, an, cod_doc, "Pedido de cotação – instalação no local", "RFQ da instalação", log)


# ------------------------------------------------------------------ dados por tipo de filtro
def banco(ped, res, pn, pasta, cod, anexos=None, log=print):
    """Instalação do banco dessintonizado / filtro sintonizado. Devolve (layout, arquivo do RFQ)."""
    sint = ped.tipo == "sintonizado"
    eq = IL.equipamento_banco(ped, res, pn)
    lay = layout(ped, res, pn, pasta, cod, eq, "QGBT", "-QF1", True, True, log)
    djg, cb = eq["disjuntor"], eq["cabo"]
    g = pn.get("gabinete") or {}
    Dm = g.get("dimensoes_mm") or {}
    L_al = (lay or {}).get("rotas", [{}])[0].get("L_cabo") if lay and lay.get("ok") else None
    nome_eq = (f"filtro de harmônicas sintonizado de {res['Q_total_kvar']:.0f} kvar" if sint else
               f"banco de capacitores dessintonizado de {res['Q_total_kvar']:.0f} kvar")
    pe = eq["cabos"][0]["pe"]
    dados = dict(
        fonte="QGBT", nome_eq=nome_eq, cod_doc=f"RFQ-INST-{res['Q_total_kvar']:.0f}-{ped.tensao_v:.0f}",
        linha_capa=f"{'Filtro sintonizado' if sint else 'Banco dessintonizado'} – {res['Q_total_kvar']:.0f} kvar – {ped.tensao_v:g} V {ped.freq_hz:g} Hz",
        escopo_inst=("Recebimento, descarga, movimentação e posicionamento do painel; fixação e nivelamento; canaleta/leito e suportes; "
                     "cabos de força QGBT → painel com terminais e PE; disjuntor de saída no QGBT (se não houver reserva); TC no QGBT e "
                     "cabo do TC até o controlador; aterramento; identificação; ensaios; limpeza, resíduos, documentação e ART."),
        escopo_electric="Projeto; painel montado e ensaiado; parametrização do controlador, energização assistida e comissionamento.",
        painel=[["Painel", f"{Dm.get('largura', 0):.0f} × {Dm.get('altura', 0):.0f} × {Dm.get('profundidade', 0):.0f} mm (L × A × P) "
                           f"+ base 100 mm (PREMISSA), {len(g.get('colunas') or [1])} coluna(s)"],
                ["Arranjo", "capacitores e manobra na frente, reatores atrás: acesso pela frente e pela porta traseira"],
                ["Ventilação", f"exaustão {'pelo teto' if eq['ar'] == 'teto' else 'na porta traseira'} – "
                               f"{eq['vazao_m3h']:.0f} m³/h instalados; não obstruir as entradas de ar"],
                ["Perdas (calor na sala)", f"{eq['perdas_kw']:.1f} kW"],
                ["Afastamentos", IL.texto_afastamentos(porta_tras=True, ar=eq["ar"])],
                ["Entrada de cabos", f"por {eq['entrada']}, placa de passagem não magnética com prensa-cabos"],
                ["Peso", "informado na entrega (painel com reatores de núcleo de ferro – prever meio de içamento)"]],
        circuitos=[["Disjuntor geral do painel", djg["texto"]],
                   ["Cabo QGBT → painel", f"{cb['texto']}; PE {cb['paralelos']} × {pe:g} mm² (NBR 5410 tab. 58)"
                                          + (f"; ≈ {L_al:.1f} m por condutor" if L_al else "")],
                   ["Critério do cabo", f"Iz = {cb.get('Iz_total') or '—'} A ≥ ajuste Ir do disjuntor geral {djg['Ir']} A (IEC 60364-4-43 §433.1), cabo 0,6/1 kV 90 °C, "
                                        f"{cb['T']:.0f} °C ambiente, cabos em paralelo ≤ 240 mm² (NBR 5410 §6.2.5)"],
                   ["Disjuntor de saída no QGBT", f"ajuste Ir entre {djg['Ir']} A e o Iz do cabo, ajuste bloqueado; Icu ≥ {djg['Icu_kA']} kA (Icc estimada "
                                                  f"{djg['Icc_kA']} kA); confirmar a reserva na vistoria"]],
        circuitos_notas=["Cabos unipolares em trifólio com o PE encostado; espaçados entre circuitos (≥ 1 diâmetro), nunca na canaleta de comando.",
                         "A seção e o comprimento são confirmados na vistoria; com comprimento real maior que o do desenho, avisar para "
                         "rever a queda de tensão."],
        titulo_sinal="TC do controlador",
        sinal=["TC na fase de referência do QGBT, a montante de todas as cargas e do banco (o controlador mede a corrente total), "
               "secundário 5 A, relação pela corrente do disjuntor geral do QGBT, classe 1, 5 VA (confirmar na vistoria).",
               "Cabo do secundário 2 × 2,5 mm² em eletroduto de aço próprio, aterrado nas 2 pontas, separado da força (IEC 60364-4-44 "
               "§444.6.2); bornes curto-circuitáveis no painel (chave de aferição).",
               "Conferir a fase do TC e a polaridade com a Electric antes da energização (a fase de referência é parametrizada no "
               "controlador)."],
        ensaios_extra=["TC: polaridade e relação; fase de referência conferida com o controlador.",
                       "Na energização (com a Electric): corrente de cada estágio e temperatura dos reatores após 1 h."])
    an = list(anexos or [])
    arq = gerar("sintonizado" if sint else "banco", ped, eq, lay, pasta, cod, dados, anexos=an, log=log)
    return lay, arq


def senoidal(proj, arr, pasta, cod, anexos=None, log=print):
    """Instalação do filtro senoidal em CAIXA (a forma aberta vai dentro do painel do cliente: sem RFQ de instalação)."""
    ped = proj.pedido
    eq = IL.equipamento_senoidal(proj, arr)
    lay = layout(ped, {}, {}, pasta, cod, eq, "painel do inversor", "INV", False, False, log)
    L_al = lay["rotas"][0]["L_cabo"] if lay and lay.get("ok") else None
    cb = eq["cabos"][0]
    dados = dict(
        fonte="painel do inversor", cod_doc=f"RFQ-INST-{ped['corrente_a']:.0f}-{ped['tensao_v']:.0f}", nome_eq=f"filtro senoidal {proj.topologia} de {ped['corrente_a']:g} A",
        linha_capa=f"Filtro senoidal {proj.topologia} – {ped['corrente_a']:g} A – {ped['tensao_v']:g} V – saída de inversor",
        escopo_inst=("Recebimento, movimentação, posicionamento e fixação da caixa do filtro; leito/canaleta e suportes; cabos de força "
                     "inversor → filtro e filtro → motor com terminais e PE; cabo do PTC do indutor até o inversor; aterramento; "
                     "identificação; ensaios; limpeza, resíduos, documentação e ART."),
        escopo_electric="Projeto e simulação; filtro ensaiado; orientação da parametrização do inversor e comissionamento.",
        painel=[["Caixa", f"{arr.caixa_l} × {arr.caixa_a} × {arr.caixa_p} mm (L × A × P), IP{arr.caixa_ip}, ventilação forçada"],
                ["Perdas (calor na sala)", f"{eq['perdas_kw']:.2f} kW"],
                ["Posição", "o mais perto possível do inversor (o cabo longo fica entre o filtro e o motor)"],
                ["Afastamentos", IL.texto_afastamentos(porta_tras=False, ar="porta_tras", modulos=False)],
                ["Entrada de cabos", "por baixo, placa de passagem com prensa-cabos"]],
        circuitos=[["Cabo inversor → filtro", cb["texto"] + (f"; ≈ {L_al:.1f} m por condutor" if L_al else "")],
                   ["Cabo filtro → motor", f"{cb['texto']}; ≈ {eq['cabo_motor_m']:g} m – o comprimento do estudo"
                                           if eq["cabo_motor_m"] else cb["texto"]],
                   ["PE", f"{cb['n_pe']} × {cb['pe']:g} mm² por circuito (NBR 5410 tab. 58)" if cb["pe"] else "conforme NBR 5410 tab. 58"]],
        circuitos_notas=["Outro cabo ou outro comprimento até o motor muda o modo comum e a tensão no mancal: avisar a Electric antes de "
                         "instalar para refazer o estudo.",
                         "Blindagem do cabo (se blindado) aterrada nas 2 pontas com prensa-cabos EMC 360°."],
        titulo_sinal="PTC do indutor",
        sinal=["Cabo 2 × 1,5 mm² do borne do PTC do filtro até a entrada de termistor do inversor (ou relé de PTC), em eletroduto ou "
               "leito separado da força (IEC 60364-4-44 §444.6.2)."],
        ensaios_extra=["Antes de energizar: frequência de chaveamento do inversor FIXA no valor do projeto (redução automática desligada) – "
                       "conferir com a Electric.",
                       "Atuação do PTC (abrir o laço e conferir o alarme/desligamento do inversor)."])
    arq = gerar("senoidal", ped, eq, lay, pasta, cod, dados, anexos=list(anexos or []), log=log)
    return lay, arq
