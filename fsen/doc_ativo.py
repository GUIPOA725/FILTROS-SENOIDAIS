"""Memorial de cálculo e pasta de projeto de SVG/AHF – v1.38.0."""
import datetime as _dt
import json
import math
import os


def _f(x, n=1):
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def titulo(ped):
    from . import ativo as A
    f = A.funcoes(ped)               # v1.41.1: título pelas funções marcadas
    return (f"AHF – Filtro ativo ({A._e(f)})" if ped.tipo == "ahf" else f"SVG – Compensador estático ({A._e(f)})")


def figura_espectro(res, arq):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cg, nec = res["carga"], res["necessidade"]
    hs = sorted(cg["harm"])
    if not hs:
        return None
    IL = max(cg["I1"], 1e-6)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = range(len(hs))
    ax.bar([i - 0.2 for i in x], [cg["harm"][h] / IL * 100 for h in hs], 0.4, label="antes", color="#B0413E")
    ax.bar([i + 0.2 for i in x], [nec["harm_res"].get(h, 0) / IL * 100 for h in hs], 0.4, label="depois", color="#2E6F95")
    lim = [nec["faixas"][0 if h < 11 else 1 if h < 17 else 2 if h < 23 else 3 if h < 35 else 4] for h in hs]
    ax.step([i - 0.5 for i in x] + [len(hs) - 0.5], lim + lim[-1:], where="post", color="k", lw=1, ls="--", label="limite IEEE 519")
    ax.set_xticks(list(x), [str(h) for h in hs])
    ax.set_xlabel("ordem harmônica")
    ax.set_ylabel("% de IL")
    ax.legend()
    ax.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(arq, dpi=150)
    plt.close(fig)
    return arq


def memorial(ped, res, arq, fig=None, cat=None, pn=None):
    from .doc_banco import _novo
    from docx.shared import Cm
    cod = os.path.splitext(os.path.basename(arq))[0].replace("Memorial_", "", 1)
    cg, rd, nec, esc = res["carga"], res["rede"], res["necessidade"], res["escolha"]
    d = _novo(f"Memorial de cálculo – {titulo(ped)}", f"{ped.cliente} – {ped.projeto}".strip(" –"), cod, cat, cliente=getattr(ped, "cliente", "") or "")

    def tab(linhas, cab):
        t = d.add_table(rows=1, cols=len(cab))
        t.style = "Light Grid Accent 1"
        for i, c in enumerate(cab):
            t.rows[0].cells[i].text = c
        for ln in linhas:
            r = t.add_row().cells
            for i, v in enumerate(ln):
                r[i].text = str(v)
        d.add_paragraph()

    d.add_heading("1. Dados de entrada", 1)
    tab([("Tensão / frequência / ligação", f"{ped.tensao_v:g} V / {ped.freq_hz:g} Hz / {ped.fios}"),
         ("Transformador", f"{ped.trafo_txt}, Z = {_f(ped.trafo_z_pct)} %"),
         ("Rede a montante", f"{ped.scc_rede_mva:g} MVA" if ped.scc_rede_mva else "barramento infinito"),
         ("Origem dos dados da carga", cg["origem"]),
         ("Ambiente / altitude", f"{ped.amb_c:g} °C / {ped.altitude_m:g} m"),
         ("Fabricante / catálogo", f"{ped.fabricante} – revisão {res['catalogo'].get('revisao')} ({res['catalogo'].get('origem')})")],
        ["Item", "Valor"])
    if cg["linhas"]:
        d.add_paragraph("Cargas consideradas na estimativa (espectros típicos; mesmo tipo: soma aritmética; tipos diferentes: IEC TR 61000-3-6):")
        tab([(l["tipo"], _f(l["kw"], 0), _f(l["fp"], 2), _f(l["i1"], 0)) for l in cg["linhas"]],
            ["Carga", "kW (× qtd × fu)", "FP desl.", "I1 (A)"])

    d.add_heading("2. Carga e rede", 1)
    tab([("Potência ativa", f"{_f(cg['P_kw'], 0)} kW"), ("Reativo", f"{_f(cg['Q_kvar'], 0)} kvar (FP desl. {_f(cg['fp_desl'], 3)})"),
         ("Corrente fundamental IL", f"{_f(cg['I1'], 0)} A"), ("Corrente harmônica total", f"{_f(cg['Ih'], 0)} A (THDi {_f(cg['thdi'])} %)"),
         ("Curto-circuito na barra", f"{_f(rd['Isc_a'] / 1000, 1)} kA ({_f(rd['Scc_mva'], 1)} MVA) – base da razão Isc/IL"
          + (f"; Ik3 máximo IEC 60909 (c {rd['c_max']:g}, KT {rd['KT']:.4f}) {_f(rd['Ik_iec_a'] / 1000, 1)} kA para a suportabilidade"
             if rd.get("Ik_iec_a") else "")),
         ("Isc / IL", f"{_f(nec['isc_il'], 0)} → TDD máx. {nec['tdd_lim']:g} % (IEEE 519-2022)")], ["Grandeza", "Valor"])
    if cg["harm"]:
        tab([(h, _f(a, 1), _f(a / max(cg['I1'], 1e-6) * 100), _f(nec["harm_res"].get(h, 0), 1)) for h, a in cg["harm"].items()],
            ["Ordem", "Antes (A)", "% IL", "Depois (A)"])
    if fig and os.path.isfile(fig):
        d.add_picture(fig, width=Cm(16))

    d.add_heading("3. Corrente de compensação", 1)
    d.add_paragraph("O módulo ativo é limitado pela corrente RMS total que injeta. A necessidade é a soma quadrática das parcelas: "
                    "I = √(I_harm² + I_q² + I_deseq²), multiplicada pela margem de projeto.")
    tab([("Harmônicas a compensar (I_harm)", f"{_f(nec['I_harm'], 0)} A"),
         ("Reativo a compensar", f"{_f(nec['Q_comp'], 0)} kvar → I_q = {_f(nec['I_q'], 0)} A"),
         ("Desequilíbrio (I_deseq)", f"{_f(nec['I_d'], 0)} A"), ("Necessário", f"{_f(nec['I_req'], 0)} A"),
         ("Com margem ×" + _f(ped.margem, 2), f"{_f(nec['I_proj'], 0)} A")], ["Parcela", "Valor"])

    d.add_heading("4. Módulos escolhidos", 1)
    if esc:
        m = esc["modulo"]
        tab([("Modelo", f"{m['modelo']}{' (' + m['_via'] + ')' if m.get('_via') else ''}"),
             ("Quantidade em paralelo", f"{esc['n']} (máx. {esc['nmax']})"),
             ("Corrente instalada", f"{_f(esc['I_total'], 0)} A ({_f(esc['kvar_total'], 0)} kvar) – derating {_f(esc['derating'] * 100, 0)} %"),
             ("Folga sobre o necessário com margem", f"{_f(esc['sobra_pct'], 0)} %"),
             ("Perdas dos módulos (catálogo)", f"{_f(esc['perdas_kw'], 2)} kW – perdas e vazão de ar do painel montado: seção 9"),
             ("Proteção e cabo por módulo (catálogo)", f"disjuntor {esc['disjuntor_a']} A ({esc.get('disjuntor_fonte', '')})"
                 + (f", cabo {esc['modulo']['cabo_mm2']} mm²" if esc["modulo"].get("cabo_mm2") else "")
                 + " – o adotado neste painel (com ou sem disjuntor por módulo, seção do ramal) está na seção 9"),
             ("Fonte dos dados", m.get("fonte", "catálogo"))], ["Item", "Valor"])
        for n in esc["notas_derating"]:
            d.add_paragraph(n, style="List Bullet")
        outras = [o for o in res["opcoes"] if o is not esc][:4]
        if outras:
            d.add_paragraph("Outras combinações do catálogo:")
            tab([(o["modulo"]["modelo"], o["n"], _f(o["I_total"], 0), "sim" if o["cabe"] else "não") for o in outras],
                ["Modelo", "Qtd", "I total (A)", "Cabe no paralelo"])
    else:
        d.add_paragraph("Nenhum módulo do catálogo atende esta tensão/ligação/corrente – atualizar o catálogo do fabricante.")
    secao_composicao(d, ped, res, tab)

    d.add_heading("5. Conferências", 1)
    from . import doc_mestre as _DMr
    tab([(c["item"], c["valor"], c["limite"], c["resultado"], _DMr.tc_ref_ok(c["ref"], res.get("escolha") or {})) for c in res["conferencias"]],
        ["Item", "Valor", "Limite", "Resultado", "Referência"])

    from . import ativo_operacao as OP
    OP.secao_docx(d, ped, res, 6, tab)
    d.add_heading("7. Alternativa passiva (comparação)", 1)
    for t in res["passivo"] or ["—"]:
        d.add_paragraph(t, style="List Bullet")
    d.add_heading("8. Premissas e pendências", 1)
    for t in [("TC: " + pn["tc"]["local"] + ".") if pn else "TC conforme o manual do fabricante (posição e relação).",
              "Banco de capacitores na mesma barra só dessintonizado (com reator); banco sem reator deve ser retirado ou trocado.",
              "Medição recomendada antes da compra: 7 dias, intervalos de 10 min, espectro até a 50ª (PRODIST Módulo 8 / IEC 61000-4-30).",
              "Dados dos módulos conforme o catálogo do fabricante na revisão indicada – conferir com o fabricante antes da proposta."]:
        d.add_paragraph(t, style="List Bullet")
    if pn:
        secao_painel(d, ped, res, pn, num=9)
    if len(res.get("comparacao") or []) > 1:
        secao_comparacao(d, ped, res["comparacao"], num=10)
    if res.get("eletrico"):
        secao_eletrica(d, ped, res, res["eletrico"], num=11)
    from . import motores as _MT
    d.add_heading("12. Conferência entre motores de cálculo", 1)
    for _t in _MT.texto_selo(_MT.selo(os.path.dirname(os.path.dirname(os.path.abspath(arq))))):
        d.add_paragraph(_t)
    from .doc_mestre import virgula_txt as _vt        # v1.64.0: memorial em PT com vírgula decimal
    for _p in list(d.paragraphs) + [p_ for tb_ in d.tables for r_ in tb_.rows for c_ in r_.cells for p_ in c_.paragraphs]:
        for _r in _p.runs:
            if "." in _r.text:
                _r.text = _vt(_r.text)
    d.save(arq)
    return arq


def secao_eletrica(d, ped, res, calc, num=11):
    """v1.46.0: memória de cálculo elétrica (curto, cabos, proteção, TC, ambiente, comando) – fsen/ativo_eletrico.py."""
    d.add_heading(f"{num}. Memória de cálculo elétrica (projeto executivo)", 1)
    d.add_paragraph(f"Local: {ped.projeto or ped.cliente or '–'} – ambiente {ped.amb_c:g} °C, altitude {ped.altitude_m:g} m, "
                    f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz. Normas IEC (NBR equivalente no Brasil): IEC 60909-0, IEC 60947-2, "
                    "IEC 61439-1/2, IEC 60364-4-43/5-52/5-54, IEC 60287-1-1, IEC 61869-2. Premissas do fabricante dos módulos "
                    "(manual e catálogo) respeitadas e verificadas pelas normas – vale o mais exigente.")
    grupos = list(dict.fromkeys(i["grupo"] for i in calc["itens"]))
    for g in grupos:
        d.add_heading(g, 2)
        _tab(d, ["Grandeza", "Valor", "Critério", "Norma", "Status"],
             [(i["grandeza"], i["valor"], i["criterio"], i["norma"], i["status"]) for i in calc["itens"] if i["grupo"] == g],
             [4, 4, 6, 4, 2])
    esp = calc.get("espectro") or {}
    if esp:
        d.add_paragraph("Corrente do filtro por ordem harmônica usada no efeito pelicular dos cabos (IEC 60287-1-1): "
                        + ", ".join(f"h{h} {v:.0f} A" for h, v in sorted(esp.items())) + ".")
    d.add_paragraph("Esquema elétrico completo (força, comando, sinalização, laço de TC, comunicação, bornes, cabos, peças): "
                    "05_Desenhos/Esquema_Eletrico – projeto QElectroTech (.qet) editável, PDF A3 e DXF (importável no EPLAN / "
                    "AutoCAD Electrical).")


def secao_composicao(d, ped, res, tab):
    """v1.42.0: composição dos módulos (tudo no AHF × AHF + SVG) e prioridade de limitação."""
    from . import ativo as A
    cp, pr = res.get("composicao"), res.get("prioridade")
    if cp and len(cp["opcoes"]) > 1:
        d.add_heading("4.1 Composição dos módulos", 2)
        if ped.parte:
            d.add_paragraph("Este projeto é a parte " + ("AHF (só harmônicas)" if ped.parte == "ahf_misto" else
                            "SVG (reativo e desequilíbrio)") + " de uma composição AHF + SVG: os dois leem o mesmo jogo de TCs no "
                            "lado da carga; o AHF é ajustado só para harmônicas e o SVG para reativo e desequilíbrio.")
        tab([(o["nome"] + (" – escolhida" if o["escolhida"] else ""), o["solucao"], f"{o['I_total']} A",
              f"{o['custo']['valor']} {o['custo']['moeda']}" if o["custo"] else "–", o["status"]) for o in cp["opcoes"]],
            ["Composição", "Módulos", "I instalada", "Custo", "Status"])
        d.add_paragraph("Critério: " + cp["criterio"] + "." + ("" if cp["escolhida"] == cp["automatica"] else
                        " Composição definida pelo engenheiro (a automática seria " +
                        next(o["nome"] for o in cp["opcoes"] if o["chave"] == cp["automatica"]) + ")."))
    if pr and pr.get("tabela"):
        d.add_heading("4.2 Prioridade quando faltar capacidade", 2)
        d.add_paragraph(f"Ajuste: {A.PRIORIDADES[pr['escolhida']]}. {pr['motivo']} Até a margem de projeto todas as funções recebem "
                        f"100 %; a tabela mostra o que o módulo entrega se a carga passar disso. Parametrização: {pr['ajuste']}.")
        tab([(l["cenario"], l["prioridade"] + (" (adotada)" if l["escolhida"] else ""), *[f"{l[f]} %" for f in pr["funcoes"]])
             for l in pr["tabela"]], ["Cenário", "Prioridade", *pr["funcoes"]])


def _tab(d, cab, linhas, larg=None):
    from .documentos import _tabela
    _tabela(d, cab, [tuple(str(x) for x in ln) for ln in linhas], larg)


def secao_painel(d, ped, res, pn, num=8):
    """Seção do painel no memorial (arranjo, proteção, térmica, verificações)."""
    from . import painel_ativo as PA
    from .doc_mestre import virgula_pt as _vp

    def _cel(x):                                  # v1.53.1 (auditoria 4): 'nao'/'sim' de chave interna → texto
        x = str(x)
        return {"nao": "não", "sim": "sim", "True": "sim", "False": "não"}.get(x.strip(), x)

    def _tabv(d_, cab, linhas, *a_):              # v1.53.1 (achado 24): seção em PT com vírgula decimal
        _tab(d_, cab, [tuple(_vp(_cel(x)) for x in ln) for ln in linhas], *a_)
    pr, tm = pn["protecao"], pn["termica"]
    d.add_heading(f"{num}. Painel", 1)
    if pn.get("decisoes"):                          # v1.45.0: decisões de montagem – recomendação × escolha do engenheiro
        nome = dict(reserva="Módulos redundantes (N+1 ativo)", por_gabinete="Módulos por gabinete (máx.)", protecao="Disjuntores",
                    tc_auxiliar="TC auxiliar")
        _tabv(d, ["Decisão", "Recomendado", "Adotado", "Motivo"],
             [(nome.get(k, k), str(v.get("recomendado")), str(v.get("valor")) + ("" if str(v.get("recomendado")) == str(v.get("valor"))
                                                                                  else " (escolha do engenheiro)"), v.get("motivo", ""))
              for k, v in pn["decisoes"].items()], [3, 2, 3, 8])
    _tabv(d, ["Item", "Valor"], [
        ("Montagem", "módulos em rack dentro de painel" if pn["tipo"] == "rack" else "módulos de parede + quadro de proteção"),
        ("Dimensões L × A × P", f"{pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm"
                                + (" + base 100 mm" if pn["tipo"] == "rack" else "")),
        ("Gabinetes", " | ".join(f"+C{i + 1} {float(c['largura']):.0f} mm: " + "; ".join(c["conteudo"]) for i, c in enumerate(pn["colunas"])) or "—"),
        ("Disjuntor geral", (" + ".join(f"{g['geral']['tag']} {g['geral']['In']} A {g['geral']['tipo']} ({PA.rotulo_grupo(pn, k)}, {g['n']} módulos)"
                                        for k, g in enumerate(pn.get("gabinetes") or []) if g.get("alimentador"))
                             or f"{pr['geral']['In']} A {pr['geral']['tipo']}") + f" – 1,25 × corrente dos módulos, Icu ≥ {pr['geral']['Icu_ka']} kA"),
        ("Disjuntor por módulo", (f"{pr['modulo']['In']} A MCCB, Icu ≥ {pr['modulo']['Icu_ka']} kA"
                                  + (f", cabo {pr['modulo']['cabo_mm2']} mm²" if pr["modulo"].get("cabo_mm2") else ""))
                                 if pr.get("por_modulo", True) else ("não previsto (escolha do engenheiro: só o geral de cada alimentador, no mesmo gabinete)"
                                                      if PA.mesmo_gabinete(pn) else "não previsto (escolha do engenheiro: só o geral de cada gabinete)")),
        ("Barramento", PA.texto_barramento(pn, res, "pt")),
        ("Alimentação", pr["alimentacao"]["cabos"]),
        ("TC", f"{pn['tc']['qtd']} × {pn['tc']['relacao']} classe {pn['tc']['classe']} {pn['tc']['tipo']}, carga {pn['tc']['carga_va']} – {pn['tc']['local']}"),
        ("Perdas", " + ".join(f"{dict(modulos='módulos').get(k, k)} {v / 1000:.2f} kW" for k, v in tm["perdas_w"].items() if k != "total")
                   + f" = {tm['perdas_w']['total'] / 1000:.2f} kW"),
        ("Ventilação", ("ar frente → trás pelos ventiladores dos módulos, portas perfuradas" if tm.get("exaustao") != "teto"
                        else f"{tm.get('exaustores_por_coluna')} exaustor(es) {tm.get('exaustor')} por coluna")
                       + (f"; coluna mais carregada {tm.get('coluna_pior_w', 0) / 1000:.1f} kW → {tm.get('vazao_coluna_m3h')} m³/h" if pn["tipo"] == "rack" else "")),
        ("Grau de proteção", pn["ip"]),
        ("Peso", f"≈ {pn['peso_kg']} kg" + (" (módulo sem peso no catálogo – estimado)" if pn["peso_estimado"] else ""))], [5, 12])
    d.add_paragraph("Verificações do painel:")
    _tabv(d, ["Item", "Valor", "Limite", "Resultado", "Referência"],
         [(c["item"], c["valor"], c["limite"], c["resultado"], __import__("fsen.doc_mestre", fromlist=["x"]).tc_ref_ok(c["ref"], res.get("escolha") or {}))
          for c in [_larg_coluna(c, pn) for c in pn["verificacoes"]]])


def _larg_coluna(c, pn):
    """v1.53.1 (auditoria 4, achado 7): a linha 'Largura da coluna de módulos' descreve o arranjo REAL – com barramento vertical e
    2 alimentadores no mesmo gabinete, um barramento em cada faixa lateral e a canaleta de sinal na frente da faixa direita.
    Números lidos da própria verificação e do arranjo (painel_ativo), sem texto fixo."""
    import re as _re
    from . import painel_ativo as PA
    if c.get("item") != "Largura da coluna de módulos":
        return c
    m = _re.search(r"≥\s*(\d+)\s*mm\s*\(módulo\s*(\d+)\s*mm", str(c.get("limite", "")))
    if not m:
        return c
    lmin, w = int(m[1]), int(m[2])
    larg = int(_re.search(r"\d+", str(c.get("valor", "0")))[0])
    mont = 40                                       # montante do rack (painel_ativo: corpo + 2 × (montante 40 + faixa lateral))
    fmin = max(0, (lmin - w - 2 * mont) // 2)
    freal = max(0, (larg - w - 2 * mont) // 2)
    arr = pn.get("arranjo") or {}
    if arr.get("barramento_vertical") and PA.mesmo_gabinete(pn):
        uso = "um barramento vertical em cada faixa lateral (um por alimentador); canaleta de SINAL na frente da faixa direita"
    elif arr.get("barramento_vertical"):
        uso = "barramento vertical numa faixa lateral e canaleta de SINAL na outra"
    else:
        uso = "canaleta de força de um lado e de sinal do outro"
    c = dict(c)
    c["limite"] = (f"≥ {lmin} mm (módulo {w} mm + 2 × montante {mont} mm + 2 × faixa lateral mínima {fmin} mm); "
                   f"faixa lateral real {freal} mm por lado")
    c["ref"] = f"Desenho do fabricante + arranjo: {uso}"
    return c


def _custo_txt(c):
    if not c:
        return "sem preço no catálogo"
    return f"{c['moeda']} {_f(c['valor'], 0)} ({c.get('data') or 's/ data'})"


def secao_comparacao(d, ped, linhas, num=9):
    d.add_heading(f"{num}. Comparação entre fabricantes", 1)
    d.add_paragraph("Mesmo pedido (carga, objetivo, margem, painel) dimensionado com cada fabricante do catálogo. Custo só dos "
                    "módulos e só quando o catálogo tem preço (moedas diferentes não são comparadas).")
    _tab(d, ["Fabricante (rev.)", "Solução", "I / kvar", "Painel L×A×P (mm)", "Perdas", "Custo módulos", "Status"],
         [(f"{l['fabricante']}{' – padrão' if l.get('padrao') else ' – principal' if l.get('principal') else ''} ({l['revisao']})", l["solucao"] + (f" – {l['montagem']}" if l.get("montagem") else ""),
           f"{l['I_total']} A / {l['kvar']} kvar", l["painel"], f"{l['perdas_kw']} kW" if l["perdas_kw"] is not None else "–",
           _custo_txt(l["custo"]), l["status"] + (": " + "; ".join(l["reprovados"][:2]) if l["reprovados"] else ""))
          for l in linhas], [3, 4, 2.5, 3, 1.6, 2.6, 3])
    esc = next((l for l in linhas if l["fabricante"] == ped.fabricante), None)
    if esc:
        d.add_paragraph(f"Fabricante adotado neste projeto: {ped.fabricante} ({esc['solucao']}).")


def planilha_comparacao(ped, linhas, arq):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Comparação"
    ws.append([f"Comparação entre fabricantes – {ped.tipo.upper()} {ped.tensao_v:g} V – {ped.cliente or ''}"])
    ws["A1"].font = Font(bold=True, size=12)
    cab = ["Fabricante", "Revisão catálogo", "Origem", "Solução", "Montagem", "I total (A)", "kvar", "Sistemas", "Folga (%)",
           "Painel L×A×P (mm)", "Perdas (kW)", "Peso (kg)", "Peso estimado", "Custo módulos", "Moeda", "Data preço", "Fonte preço",
           "Status", "Reprovados", "Atenção"]
    ws.append(cab)
    for c in ws[2]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3A5F")
    for l in linhas:
        cu = l["custo"] or {}
        ws.append([l["fabricante"], l["revisao"], l["origem"], l["solucao"], l["montagem"], l["I_total"], l["kvar"], l["sistemas"],
                   l["sobra_pct"], l["painel"], l["perdas_kw"], l["peso_kg"], "sim" if l["peso_estimado"] else "não",
                   cu.get("valor"), cu.get("moeda"), cu.get("data"), cu.get("fonte"), l["status"], "; ".join(l["reprovados"]),
                   "; ".join(l["atencao"])])
    for i, w in enumerate((14, 12, 9, 28, 10, 10, 8, 9, 9, 18, 10, 10, 10, 13, 7, 10, 30, 11, 50, 50)):
        ws.column_dimensions[chr(65 + i)].width = w
    from . import marca as _MARCA; _MARCA.xlsx(wb, codigo=str(locals().get('cod') or ''))
    wb.save(arq)
    return arq


_re_min = __import__("re").compile(r"\d+\s*min", __import__("re").I)


def secao_montagem(d, ped, res, pn, num):
    """v1.44.0 – montagem dos módulos, TC, comunicação, verificações antes de energizar e ensaios, pelo manual do fabricante
    (catálogo: bloco 'montagem' e 'desenho_rack' do módulo) + boas práticas de painel de filtro ativo. Devolve o próximo número."""
    from .documentos import _bullets as _b0
    _txm = getattr(ped, "_tx_marca", None)
    _bullets = (lambda d_, L_, *a, **k: _b0(d_, [_txm(x) for x in L_], *a, **k)) if _txm else _b0
    from . import painel_ativo as PA
    esc = res["escolha"]
    m = esc["modulo"]
    mt = PA.montagem_fab(ped)
    dr = m.get("desenho_rack") or {}
    tc = pn["tc"]
    c_man, c_rec = PA.cabo_modulo(ped, m)
    tq = mt.get("torque_nm") or {}
    sic = str(m.get("tecnologia") or "IGBT") == "SiC"   # v1.52.0: dados de montagem do manual IGBT não valem para o SiC
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    vert = bool((pn.get("arranjo") or {}).get("barramento_vertical"))
    cima = getattr(ped, "entrada_cabos", "baixo") == "cima"
    alim2 = any(c.get("alim2") for c in (pn.get("colunas") or []))
    if sic:
        tq = {}
    d.add_heading(f"{num}. Montagem dos módulos (manual do fabricante e boas práticas)", 1)
    L = []
    _placa = bool(dr.get("recorte_mm"))             # v1.53.1 (achado 13): placa recortada só se o desenho de rack do fabricante pedir
    _fix = (f"placa frontal (chapa 2 mm) a {(pn.get('arranjo') or {}).get('pleno_frente', 120):.0f} mm da porta, com o recorte e a "
            "furação do fabricante por módulo" if _placa else
            f"montantes perfurados a {(pn.get('arranjo') or {}).get('pleno_frente', 120):.0f} mm da porta, módulos nos trilhos, tampas "
            "cegas nos vãos (rack sem placa de montagem; placa recortada só se o desenho de rack do fabricante pedir)")
    if pn.get("tipo") == "rack":                    # v1.45.0: tipo de painel (módulos em rack, ar de frente para trás)
        dim = pn["dim_mm"]
        cols = pn["colunas"]
        L.append("Gabinete: painel autoportante modular (linha tipo Rittal VX25, Schneider PanelSeT SFN, Cemar/Taunus modular ou "
                 f"equivalente), {len(cols)} {'gabinete' if (len(cols)) == 1 else 'gabinetes'} de " + " + ".join(f"{float(c['largura']):.0f}" for c in cols) + f" mm (módulos: "
                 + " + ".join(str(len(c.get('modulos') or [])) for c in cols) + f"), altura {dim['altura']:.0f} mm "
                 f"+ base 100 mm, profundidade {dim['profundidade']:.0f} mm; chapa ≥ 1,5 mm (portas 2 mm), RAL 7035, porta frontal E "
                 "traseira por coluna com fecho e cordoalha de terra, olhais de içamento. Os módulos entram pela frente "
                 + ("numa placa frontal recortada conforme o desenho de rack do fabricante" if _placa else
                    "e ficam apoiados em trilhos presos aos montantes perfurados (rack sem placa de montagem; tampas cegas nos vãos livres)")
                 + " e o ar atravessa o painel da frente para trás.")
        # v1.54.0 (banca H13): abertura ≤ 12 mm (IP2X) e área pelas faixas desenhadas
        _tm = pn.get("termica") or {}
        L.append(f"Portas das colunas de módulos PERFURADAS com abertura máxima de {PA.ABERTURA_MAX_IP2X_MM:g} mm (furo quadrado "
                 f"{PA.FURO_PORTA_MM:g} mm em passo {PA.PASSO_PORTA_MM:g} mm = {PA.ABERTURA_PERF * 100:.0f} % de área livre"
                 + (f"; área livre das faixas: frente {_tm['area_porta_frente_m2']:.3f} m², trás {_tm['area_porta_tras_m2']:.3f} m²".replace(".", ",")
                    if _tm.get("area_porta_frente_m2") else "") + "): frente na altura dos módulos (entrada do ar "
                 "frio) e traseira com uma janela perfurada na altura da pilha de módulos (saída do ar quente). Sem exaustor no teto: quem move o ar são os ventiladores dos "
                 "módulos. " + PA.texto_portas(ped, pn, "pt")[0].upper() + PA.texto_portas(ped, pn, "pt")[1:]
                 + (" e os sinaleiros" if getattr(ped, "comando_externo", False) else "") + ". Grau de proteção resultante IP21 "
                 "(a esfera de 12,5 mm não passa nos furos – conferir no ensaio de rotina 11.2).")
        L.append("Ventilação: área livre dos furos das portas ≥ a calculada na verificação térmica do painel (vazão MÍNIMA por balanço "
                 "térmico até o fabricante informar a vazão e a curva de pressão do ventilador do módulo – PREMISSA), com os furos "
                 "ALINHADOS às entradas de ar dos módulos; não reduzir a área nem o furo das faixas desenhadas; ventilação natural (sem exaustor) é a primeira opção em IP2X/IP3X; "
                 "com exaustor (IP4X ou mais) o desenho do gabinete vai para aprovação do fabricante. Afastamentos: "
                 + __import__("fsen.instalacao_local", fromlist=["x"]).texto_afastamentos() + ".")
        if vert:                                   # v1.52.0: padrão vertical – geral embaixo (ou em cima), barramento vertical traseiro
            L.append(_fix[0].upper() + _fix[1:] + "; módulos empilhados. "
                     + ("2 disjuntores gerais MCCB lado a lado" if alim2 else "Disjuntor geral MCCB") + (" em cima" if cima else " embaixo")
                     + f" (entrada de cabos por {'cima' if cima else 'baixo'}), com manopla rotativa na porta, ligado"
                     + ("s cada um ao seu barramento vertical traseiro (esquerdo e direito, metade dos módulos em cada), com barreira "
                        "isolante entre os dois" if alim2 else " ao barramento vertical traseiro") + ", na faixa lateral fora da saída "
                     "de ar; cada módulo ligado ao barramento por ramal curto (módulos com fusível interno, sem disjuntor por módulo). "
                     + ("Trilho com DPS, fusíveis de comando e bornes de TC/RS485 ao lado do geral. " if cmd_ext else
                        "Ao lado do geral, só os bornes de TC, os bornes RS485 e a tomada RJ45 da IHM para a supervisão (sem comando, "
                        "sem contatos auxiliares: tudo pela IHM). ")
                     + "Canaleta de SINAL 60 × 40 mm (TC e comunicação) na FRENTE da faixa lateral direita, separada da força; barra PE embaixo, atrás.")
            if alim2:
                # v1.54.0 (banca H14): porta TRASEIRA também intertravada e placas também nela
                L.append("Duas alimentações no mesmo gabinete: intertravamento das 2 manoplas com a porta da frente (a porta só abre com "
                         "OS DOIS disjuntores em OFF), tampa IP2X nos bornes de entrada de cada disjuntor e placa \"DUAS ALIMENTAÇÕES – "
                         "desligar os 2 disjuntores do QGBT antes de intervir\" na porta da frente E na porta traseira.")
            _eg = {}
            try:
                from . import painel3d_ativo as _P3e
                _eg = _P3e.entrada_geral(ped, pn) or {}
            except Exception:                       # noqa: BLE001
                _eg = {}
            L.append("Porta TRASEIRA intertravada com " + ("os 2 gerais" if alim2 else "o geral") + " por fechadura de transferência de "
                     "chave: atrás ficam os bornes de força dos módulos e os ramais, sem proteção IPXXB própria – com a porta aberta eles "
                     "estão sem tensão; os anteparos IP2X do barramento ficam como proteção adicional; etiqueta de arco também na porta "
                     "traseira.")
            if _eg.get("reversa"):                  # v1.54.0 (banca H15)
                L.append(f"Entrada dos cabos no geral: ALIMENTAÇÃO REVERSA – os cabos do QGBT sobem retos do piso aos bornes de BAIXO e a "
                         f"ligação H1 sai dos bornes de CIMA para o barramento; por cima do geral não cabe o raio de curvatura do cabo "
                         f"({_eg['k']:g} × Ø ≈ {_eg['R']:.0f} mm + {_eg['reta']:.0f} mm reto > {_eg['folga']:.0f} mm livres – PREMISSA de raio "
                         "até o catálogo do cabo). REQUISITO DE COMPRA: o disjuntor geral aceita alimentação reversa sem redução de Icu "
                         "(existe no mercado – catálogo do disjuntor de referência: alimentação por cima ou por baixo sem redução de "
                         "desempenho); declarar no desenho H1.")
        else:
            L.append(_fix[0].upper() + _fix[1:] + ", da base até acima do último módulo; defletor horizontal entre o topo dos "
                     "módulos e a placa dos disjuntores. Topo de cada gabinete (de cima para baixo): disjuntor geral MCCB com manopla na porta, "
                     + ("barramento (sem disjuntor por módulo – ramais curtos do barramento a cada módulo, protegidos contra curto pelo "
                        "geral; os módulos têm fusível interno), numa placa recuada; " if not pn["protecao"].get("por_modulo", True) else
                        "barramento e a fileira de disjuntores dos módulos, numa placa recuada; ") + ("trilho com DPS, fusíveis de comando e bornes de TC/RS485 ao lado do geral; " if getattr(ped, "comando_externo", False)
                        else "trilho com os bornes de TC e de RS485/Modbus ao lado do geral (sem comando externo: tudo pela IHM; "
                        + (f"uma IHM por gabinete físico ({PA.n_fisicos(pn)}), a RS485-2 de cada IHM" if PA.n_fisicos(pn) > 1 else
                           "uma IHM só para o painel, a RS485-2 dela") + " no borne para o supervisório); ")
                     + "atrás, canaleta vertical de FORÇA de um lado e de SINAL do outro; barra PE embaixo, atrás.")
        L.append("Desenhos de montagem: Painel_3D (7 folhas: fechado, portas abertas, topo com o caminho do ar, estrutura, placa "
                 "frontal e câmara traseira, vistas com verificações, detalhe do módulo) e Painel_2D_Montagem (vistas cotadas + DXF).")
    if dr:
        L.append(f"Módulo {m['modelo']} em rack: {dr['largura_mm']} mm de largura ({dr['largura_orelhas_mm']} mm com as orelhas), frente de "
                 f"{dr['altura_frente_mm']} mm de altura, {dr['profundidade_mm']} mm de profundidade ({dr['profundidade_alcas_mm']} mm com as "
                 f"alças). Fonte: {dr.get('fonte', 'desenho do fabricante')}.")
        if _placa:
            L.append(f"Fixação: placa frontal com recorte {dr['recorte_mm'][0]} × {dr['recorte_mm'][1]} mm por módulo e furação "
                     f"{dr['furos_mm'][0]} × {dr['furos_mm'][1]} mm – {dr.get('fixacao', '')}. O peso fica nos suportes/cantoneiras laterais, "
                     "não só na frente.")
    L += [
        "Ar " + (mt.get("ar") or "frente → trás pelos ventiladores dos módulos") + ". " + ("A placa frontal de montagem" if _placa else
        "O plano dos montantes, com as tampas cegas nos vãos livres,") + " separa o ar frio "
        "(frente) do quente (trás): vedar as frestas entre módulos e nas laterais para o ar quente não voltar para a frente.",
        "Nada na frente das entradas nem atrás das saídas de ar dos módulos (cabos, canaletas, disjuntores)."
        + ("" if pn.get("arranjo", {}).get("barramento_vertical") else " Disjuntores e barramento no topo, entrada de cabos e barra PE embaixo."),
        "Distância vertical entre módulos conforme o desenho do painel.",
    ]
    if c_man:
        L.append(("Cabo de força barramento → módulo" if not pn["protecao"].get("por_modulo", True) else "Cabo de força disjuntor → módulo")
                 + f": {c_rec} mm² Cu 90 °C" + (f" (manual: {c_man:g} mm² e aumentar uma bitola pela "
                 "corrente de alta frequência)" if c_rec != c_man else "") + (" – a confirmar no manual do módulo SiC" if sic else "")
                 + "; cabos curtos, as três fases juntas, longe dos cabos de sinal.")
    if pn["protecao"].get("por_modulo", True):
        L.append(f"Disjuntor de cada módulo: {pn['protecao']['modulo']['In']} A (manual: " + (
            f"{mt['disjuntor_fator'][0]:g} a {mt['disjuntor_fator'][1]:g} × In do módulo" if mt.get("disjuntor_fator") else "catálogo")
            + "); disjuntor geral e barramento conforme o quadro do item 2.")
    else:
        L.append(("Sem disjuntor por módulo: um disjuntor geral por alimentador ("
                  + "/".join(str((g.get("geral") or {}).get("tag", "")) for g in (pn.get("gabinetes") or []) if g.get("alimentador"))
                  + ("), em cima" if cima else "), embaixo") + ", no mesmo gabinete (módulos com fusível interno)."
                  if PA.mesmo_gabinete(pn) else "Sem disjuntor por módulo: um disjuntor geral por gabinete (módulos com fusível interno).")
                 + " Ramais do barramento aos "
                 "módulos curtos (≤ 3 m), isolados e fixados, longe de material combustível; suportabilidade ao curto do barramento, "
                 "dos ramais e energia incidente verificados no cálculo Electric (ver o item do barramento e a etiqueta de arco).")
    if sic:
        L.append("Aperto dos terminais de força: torques da folha de torques do desenho 2D (valor do borne do módulo: PREMISSA até o manual do módulo SiC, que a Electric envia antes da montagem); marcar os "
                 "parafusos após o aperto (verniz/caneta).")
    if tq:
        L.append("Aperto dos terminais de força: " + ", ".join(f"{k} {v} N·m" for k, v in tq.items()) + "; marcar os parafusos "
                 "após o aperto (verniz/caneta).")
    L.append("PE de cada módulo direto à barra PE do painel; portas e estrutura com cordoalha. Ligação equipotencial com a malha "
             "da subestação.")
    if mt.get("armazenamento_max_meses"):
        L.append(f"Módulos guardados até a montagem em local seco e na embalagem: no máximo {mt['armazenamento_max_meses']} meses "
                 "(acima disso, pedir ao fabricante o procedimento de energização). Transportar sem inverter nem inclinar.")
    _bullets(d, L)

    num += 1
    d.add_heading(f"{num}. TC, comunicação e endereços", 1)
    L = [f"TC: {tc['qtd']} × {tc['relacao']} classe {tc['classe']} {tc['tipo']}, {tc['carga_va']} – {tc['local']}.",
         "Ligação dos secundários: " + tc["serie"] + ". P1 voltado para a fonte; polaridade igual nas três fases.",
         f"Cabo de sinal: {tc['cabo']}, em canaleta separada da força (≥ 300 mm em paralelo ou canaleta metálica – PREMISSA EMC); blindagem aterrada só "
         "de um lado (no painel do filtro). Cabos de comunicação DENTRO do painel (CAN/RS485): blindagem nas 2 pontas com abraçadeira "
         "360° e terminação de 120 Ω nas 2 pontas de cada barramento (PREMISSA até o manual do módulo).",
         "Bornes seccionáveis com curto em cada TC: o secundário do TC NUNCA pode ficar aberto com carga."]
    if tc.get("auxiliar"):
        L.insert(1, f"TC AUXILIAR: {tc['qtd_aux']} × {tc.get('relacao_aux') or tc['relacao']}"
                    + (f" + TC intermediário {tc['intermediario']}" if tc.get("intermediario") else "")
                    + f" no alimentador de cada gabinete do filtro (mesma corrente secundária que o principal {tc['relacao']} daria), "
                    "secundários ligados em OPOSIÇÃO aos principais – assim os módulos enxergam só a corrente da carga (CoePower AHF "
                    "6.1.2.2; Sinexcel apêndice VII: IHM em 'lado da carga'). Um só laço de TC passa por TODOS os módulos. Pedir à "
                    "CoePower o esquema de ligação assinado antes de montar.")
    if sic:
        L.append("IHM 7\" ligada aos módulos; os módulos falam entre si pela CAN (cabo, pinagem, terminação e endereços conforme o "
                 "manual do módulo SiC – a Electric envia antes da montagem).")
    elif mt.get("ihm"):
        L.append(mt["ihm"] + ".")
    if mt.get("contatos") and cmd_ext:              # v1.52.0: sem comando externo, nenhum contato seco é ligado
        L.append("Contatos secos " + mt["contatos"] + ".")
    _bullets(d, L)
    dip = mt.get("enderecos_dip_400v")
    if dip and ped.tensao_v <= 480 and not sic:
        n_s = pn["tc"].get("n_por_sistema") or esc["n"]
        _tab(d, ["Módulo", "Chave DIP (8421) ligada"], [(i + 1, dip[i] if i < len(dip) else "consultar o fabricante")
                                                       for i in range(min(n_s, max(len(dip), n_s)))], [3, 6])
        d.add_paragraph("Endereço não pode repetir no mesmo sistema (manual do fabricante). Colar esta tabela na porta.")

    num += 1
    d.add_heading(f"{num}. Antes de energizar, ensaios e entrega", 1)
    L = [x for x in (mt.get("antes_de_energizar") or [])
         if not (sic and _re_min.search(str(x)))]  # v1.52.0: tempo de descarga do IGBT não vale para o SiC
    if sic:
        L.append("Antes de mexer depois de desligar: esperar o tempo de descarga dos capacitores do barramento CC indicado no manual "
                 "do módulo SiC (a confirmar com o fabricante).")
    if mt.get("inspecao"):
        L.append(mt["inspecao"])
    L += ["Ensaios de rotina IEC 61439-2 (cap. 11): inspeção visual e de fiação, grau de proteção com a esfera de 12,5 mm nas portas "
          "perfuradas e o dedo de prova nos anteparos e passagens (11.2), continuidade do PE, torque, ensaio dielétrico "
          "COM OS MÓDULOS DESCONECTADOS (eletrônica não suporta a tensão de ensaio) e resistência de isolamento.",
          "Verificações de projeto da montadora (NBR IEC 61439-1 cap. 10): elevação de temperatura (§10.10) SÓ por ensaio ou derivação "
          "de projeto ensaiado – o cálculo não se aplica (ventilação forçada pelos módulos, > 630 A); curto-circuito (§10.11) por ensaio "
          "ou comparação com projeto de referência ensaiado (tab. 13). RDF 1,0.",
          "Entrega: diagrama as built, lista de material com marca/modelo, relatório de ensaios e fotos do interior (a polaridade "
          "dos TC e a sequência de fases são conferidas no comissionamento, no QGBT – fora do escopo da montadora)."]
    _bullets(d, L)
    return num + 1



def _sem_marca(ped, res, pn, cat=None):
    """v1.52.0 (REQ-ATV-030) – pedido do usuário 24/12/2026: "não deve ter nenhuma informação sobre a coepower no rfq de montagem
    do painel e rfq de instalação ... eles não devem saber o nome do fornecedor do módulo". Cópias de ped/res/pn/cat sem a marca
    e sem o código do módulo: fabricante → "Electric" (quem entrega módulos e IHM) e modelo → "AHF 150 A" / "SVG 100 kvar".
    Vale para desenhos, esquema, listas, ET, e-mail e RFQs da montadora e da instaladora (os documentos ao fabricante usam o real)."""
    import copy as _cp
    import re as _re
    from . import doc_mestre as DM
    m = (res.get("escolha") or {}).get("modulo") or {}
    fab = str(getattr(ped, "fabricante", "") or "")
    troca = []                                      # (regex, texto) – modelos do fabricante e o nome dele
    try:
        from . import ativo_catalogo as _AC
        mods = (_AC.carregar().get(fab) or {}).get("modulos") or []
    except Exception:                               # noqa: BLE001
        mods = []
    for x in list(mods) + [m]:
        md = str(x.get("modelo") or "")
        if md:
            neu = (f"SVG {float(x.get('kvar') or 0):g} kvar" if str(x.get("familia", "")).upper() == "SVG" and x.get("kvar")
                   else f"{x.get('familia', 'AHF')} {float(x.get('corrente_a') or 0):g} A")
            troca.append((_re.compile(_re.escape(md), _re.I), neu))
    troca.sort(key=lambda t: -len(t[0].pattern))
    # v1.53.1 (auditoria RFQ, C2): FONTES do fabricante nos locais = "dados do fabricante dos módulos" (sem manual, página,
    # código de modelo nem data de cotação) – aplicadas ANTES da troca do nome
    _fn = "|".join(_re.escape(n_) for n_ in sorted({fab, "CoEpower", "CoePower", "COEPOWER", "Coe Power"} if "coe" in fab.lower()
                                                     else {fab}, key=len, reverse=True) if n_)
    _DF = "dados do fabricante dos módulos"
    _pg = r"(?:\s*,?\s*(?:pág\.?|p\.|pp\.)\s*\d+(?:\s*[-–/]\s*\d+)*(?:\s*\([^()]*\))?)?"
    _src = []
    if _fn:
        _src += [(_re.compile(r"\b(?:" + _fn + r")\s+(?:AHF|SVG)\s+User\s+Manual(?:\s+\d+)?(?:\s+V?\d[\d.]*)?" + _pg, _re.I), _DF),
                 (_re.compile(r"\bcota[çc][ãa]o\s+(?:" + _fn + r")\s+\d{1,2}/\d{1,2}/\d{4}(?:\s*\([^()]*\))?", _re.I), _DF),
                 (_re.compile(r"\bcomparativo\s+(?:" + _fn + r")[^;()]*?\(\d{1,2}/\d{1,2}/\d{4}\)", _re.I), _DF),
                 (_re.compile(r"\bbrochura\s+(?:" + _fn + r")\s+SiC(?:\s+Edge)?" + _pg, _re.I), _DF),
                 (_re.compile(r"\b(?:" + _fn + r")\s+(?:AHF|SVG)" + r"(?:\s*,?\s*(?:pág\.?|p\.)\s*\d+(?:\s*[-–/]\s*\d+)*)", _re.I), _DF)]
    _src += [(_re.compile(r"\bbrochura\s+SiC(?:\s+Edge)?" + _pg, _re.I), _DF),
             (_re.compile(r"\bcomparativo\s+(?:do\s+fabricante\s+)?(?:IGBT\s+vs\.?\s+SiC(?:\s+MOSFET)?)?\s*\(?\d{1,2}/\d{1,2}/\d{4}\)?", _re.I), _DF),
             (_re.compile(r"\b(?:manual\s+)?(?:AHF|SVG)\s+(?:User\s+Manual\s+)?(?:\d{4}\s+)?V\d[\d.]*" + _pg, _re.I), _DF),
             (_re.compile(r"\(\s*(?:AHF|SVG)\s+(?:manual\s+)?(?:pág\.?|p\.)\s*\d+(?:\s*[-–/]\s*\d+)*\s*\)", _re.I), "(" + _DF + ")"),
             (_re.compile(r"\b(?:AHF|SVG)\s+(?:manual\s+)?(?:pág\.?|p\.)\s*\d+(?:\s*[-–/]\s*\d+)*", _re.I), _DF),
             (_re.compile(r"\b((?:AHF|SVG)\s+\d+(?:[.,]\d+)?\s*(?:A|kvar))-[A-Z]\b"), r"\1"),
             (_re.compile(r"\b(" + _re.escape(_DF) + r")(?:\s*[;,]\s*\1)+"), r"\1")]
    troca = _src + troca
    nomes = {fab} | {f for f in DM.FABRICANTES_FILTRO if _re.sub(r"\W", "", f).lower() == _re.sub(r"\W", "", fab).lower()}
    nomes |= {"CoEpower", "CoePower", "Coe Power", "COEPOWER"} if "coe" in fab.lower() else set()
    for n in sorted((n for n in nomes if n), key=len, reverse=True):
        troca.append((_re.compile(r"\b" + _re.escape(n).replace(r"\ ", r"\s*") + r"\b", _re.I), "Electric"))
    for f in sorted(DM.FABRICANTES_FILTRO, key=len, reverse=True):     # nenhum outro fabricante de filtro nos locais
        if _re.sub(r"\W", "", f).lower() != _re.sub(r"\W", "", fab).lower():
            troca.append((_re.compile(r"\b" + _re.escape(f) + r"\s*/\s*Electric\b", _re.I), "Electric"))
            troca.append((_re.compile(r"(?:\bd[ao]s?\s+)?\b" + _re.escape(f) + r"\b", _re.I), "do fabricante"))
    troca += [(_re.compile(r"\bE-(AHF|SVG)\b"), r"\1"), (_re.compile(r"\bSiC\s+Edge\b|\bEdge\s+series\b", _re.I), "SiC")]
    # v1.53.1 (auditoria 4, achado 8): o que a troca de nome deixa sem sentido nos locais
    troca += [(_re.compile(_re.escape(_DF) + r"\s+do\s+fabricante\b"), _DF),
              (_re.compile(r"\(IHM:\s*até\s*(\d+)\s*módulos por controlador\s*\([^()]*\);\s*" + _re.escape(_DF)
                           + r":\s*mais de\s*\d+\s*módulos[^()]*\)"),
               r"(até \1 módulos por gabinete e por IHM – PREMISSA, a confirmar com o fabricante)"),
              (_re.compile(_re.escape(_DF) + r":\s*mais de\s*\d+\s*módulos(?:\s+de\s+\d+\s*A)?\s+num gabinete"), _DF + ": gabinete"),
              (_re.compile(r"PREMISSA para a linha SiC até a A1\s*[a-z]\b"), "PREMISSA – a confirmar com o fabricante"),
              (_re.compile(r"\bpremissa do usuário\s+\d{1,2}/\d{1,2}/\d{4}", _re.I), "PREMISSA")]

    def tx(o, vis=None):
        if isinstance(o, str):
            for rx, t in troca:
                o = rx.sub(t, o)
            return o
        if isinstance(o, dict):
            return {k: tx(v) for k, v in o.items()}
        if isinstance(o, list):
            return [tx(v) for v in o]
        if isinstance(o, tuple):
            return tuple(tx(v) for v in o)
        return o
    pd = _cp.copy(ped)
    for k, v in list(vars(ped).items()):
        if isinstance(v, (str, dict, list, tuple)):
            setattr(pd, k, tx(v))
    pd.fabricante_cat = fab                         # catálogo continua achável (montagem, TC) – o texto passa por tx
    pd._tx_marca = tx
    pd.fabricante = "Electric"
    pd.marca_oculta = True
    rs = tx(res)
    pnn = tx(pn) if pn is not None else None
    if pnn is not None:
        rs["painel"] = pnn
    return pd, rs, pnn, (tx(cat) if cat is not None else None), tx

def _qtd_pt(q):
    """v1.53.1 (auditoria 4): quantidade na ET em PT – inteiro sem ',0', decimal com vírgula."""
    if isinstance(q, (int, float)):
        return f"{q:.0f}" if float(q).is_integer() else f"{q:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(q)


def _folha_campos(d):
    """Troca o 'Folha nº: 1/1' fixo do rodapé do modelo pelos campos PAGE / NUMPAGES do Word."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def _campo(par, instr):
        f = OxmlElement("w:fldSimple")
        f.set(qn("w:instr"), instr)
        r = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = "1"
        r.append(t)
        f.append(r)
        par._p.append(f)
    for sec in d.sections:
        for ft in (sec.footer, sec.first_page_footer, sec.even_page_footer):
            try:
                pars = list(ft.paragraphs) + [p for tb in ft.tables for row in tb.rows for ce in row.cells for p in ce.paragraphs]
            except Exception:                       # noqa: BLE001
                continue
            for par in pars:
                if "Folha nº: 1/1" not in par.text or not par.runs:
                    continue
                pre = par.text.split("Folha nº: 1/1")[0] + "Folha nº: "
                pos = par.text.split("Folha nº: 1/1", 1)[1]
                par.runs[0].text = pre
                for r_ in par.runs[1:]:
                    r_.text = ""
                _campo(par, "PAGE")
                par.add_run("/")
                _campo(par, "NUMPAGES")
                if pos:
                    par.add_run(pos)


_re_so_cliente = __import__("re").compile(
    r"Carga por ESTIMATIVA|antes da compra|redimension|medir \d+ dias|ar-condicionado|exaust|climatiza|PRODIST|"
    r"Comissionamento:|na 1ª semana|IHM/Modbus", __import__("re").I)


def et_painel(ped, res, pn, pasta, cod, cat):
    """ET + lista de material para a montadora (o fabricante dos módulos fornece os módulos via Electric)."""
    from .doc_banco import _novo
    from .documentos import _bullets
    from . import painel_ativo as PA
    esc = res["escolha"]
    d = _novo(f"ESPECIFICAÇÃO PARA FORNECIMENTO – PAINEL {ped.tipo.upper()}",
              f"{esc['n']} × {esc['modulo']['modelo']} ({esc['I_total']:.0f} A / {esc['kvar_total']:.0f} kvar) – {ped.tensao_v:g} V", cod, cat, cliente=getattr(ped, "cliente", "") or "")
    d.add_heading("1. Escopo", 1)
    _bullets(d, [f"Montadora: estrutura, proteção, barramento, fiação de força e de sinal, bornes de TC (-X1; os TCs são fornecidos pela "
                 f"instaladora), ventilação, ensaios de rotina IEC 61439-1/-2 "
                 f"(cap. 11) e documentação (as built).",
                 (f"Electric Service: {esc['n']} {'módulo' if esc['n'] == 1 else 'módulos'} {esc['modulo']['modelo']}"
                  + (f" {esc['modulo'].get('tecnologia')}" if esc["modulo"].get("tecnologia") and str(esc["modulo"].get("tecnologia")) not in str(esc["modulo"]["modelo"]) else "")
                  + (" – fornecimento Electric Service" if getattr(ped, "marca_oculta", False) else f" ({ped.fabricante})")
                  + ", entregues na montadora; parametrização e comissionamento pela Electric Service."),
                 "Módulos montados conforme o manual do fabricante: ar frente → trás, sem obstrução; "
                 + (f"TC só no módulo mestre {PA.tag_modulo(pn, 0)} (os demais recebem a referência pela CAN); CAN em cadeia entre os "
                    "módulos; RS485 da IHM em cadeia; 24 Vcc da IHM a partir de um módulo."
                    if esc["modulo"].get("tc_so_mestre") else
                    "secundários dos TC em série passando por todos os módulos e retornando ao S2; RS485 em cadeia; 24 Vcc da IHM a "
                    "partir de um módulo.")])
    secao_painel(d, ped, res, pn, num=2)
    d.add_heading("3. Lista de material (montadora)", 1)
    L = PA.lista_material(ped, res, pn)
    _tab(d, ["Item", "Descrição", "Qtd", "Un."], [(i + 1, a, _qtd_pt(q), u) for i, (a, q, u) in enumerate(L)], [1, 12, 1.5, 1.5])
    d.add_heading("4. Requisitos", 1)
    # v1.54.0 (banca H10/H9): §10.10 não pode ser por cálculo (ventilação forçada, > 630 A); §10.11 por ensaio/referência ensaiada
    _bullets(d, ["IEC 61439-1/-2: verificação de projeto da elevação de temperatura (10.10) por ensaio (10.10.2) ou derivação de projeto "
                 "ensaiado (10.10.3) – o cálculo (10.10.4) não se aplica: ventilação forçada pelos módulos e circuitos > 630 A; RDF 1,0; "
                 "curto-circuito (10.11) por ensaio ou comparação com projeto de referência ensaiado (tab. 13), com Icu dos gerais ≥ ao "
                 "valor do quadro acima e I²t e crista deixados passar ≤ os do ensaio de referência.",
                 "Chapa ≥ 1,5 mm (portas 2 mm), pintura RAL 7035, base 100 mm, olhais de içamento (o mesmo do RFQ da montadora).",
                 "Portas com fechadura e aterramento por cordoalha; barreiras IP2X nas partes vivas (NR-10).",
                 "Identificação por plaquetas conforme o diagrama; etiqueta de risco de arco na porta.",
                 "Cabos de sinal dos TC separados dos cabos de força (≥ 300 mm em paralelo ou canaleta metálica – PREMISSA EMC).",
                 "Valores de disjuntor, barra e cabo são de referência: confirmar no catálogo da marca adotada e enviar para aprovação."])
    num = secao_montagem(d, ped, res, pn, 5)                       # v1.44.0: montagem pelo manual do fabricante
    _rq = [r_ for r_ in ((res.get("operacao") or {}).get("requisitos") or [])
           if not _re_so_cliente.search(str(r_))]                 # v1.53.1 (auditoria RFQ, C2): o que é só do cliente fica no memorial
    if _rq:
        d.add_heading(f"{num}. Instalação e operação (informar ao cliente)", 1)
        _bullets(d, _rq)
    _folha_campos(d)                                # v1.53.1 (auditoria 4): 'Folha nº: 1/1' fixo do modelo → página / total
    from . import rtm_rfq as _RR
    _RR.limpar_metadados(d, f"Especificação para fornecimento – painel {ped.tipo.upper()} {cod}", "pt")
    arq = os.path.join(pasta, f"ET_Painel_{cod}.docx")
    d.save(arq)
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "Lista"
    ws["A1"] = f"Painel {ped.tipo.upper()} {cod} – {esc['n']} × {esc['modulo']['modelo']} – {ped.tensao_v:g} V"
    ws["A1"].font = Font(bold=True, size=12)
    ws.append([])
    ws.append(["Item", "Descritivo", "Quant.", "Unid.", "Preço unit.", "Total"])
    for i, (a, q, u) in enumerate(L):
        ws.append([i + 1, a, q, u, None, f"=C{i + 4}*E{i + 4}"])
    for col, w in zip("ABCDEF", (6, 100, 8, 6, 12, 12)):
        ws.column_dimensions[col].width = w
    arq2 = os.path.join(pasta, f"Lista_Material_Painel_{cod}.xlsx")
    from . import marca as _MARCA; _MARCA.xlsx(wb, codigo=str(locals().get('cod') or ''))
    wb.save(arq2)
    return arq, arq2


def _anual(res):
    return (((res.get("estudo_hf") or {}).get("termico") or {}).get("anual") or {})


def _txt_sala(ped, res, L):
    """v1.50.0 (REQ-ATV-020): condição REAL da sala no texto ao fabricante – climatizada (setpoint) ou abrigada (ano típico)."""
    an = _anual(res)
    pr = an.get("principal") or {}
    if (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada":
        return L(f"sala climatizada; ar de projeto na entrada dos módulos {ped.amb_c:g} °C",
                 f"air-conditioned room; design air temperature at the module inlet {ped.amb_c:g} °C")
    if not pr:
        return L(f"sala não climatizada; ar externo máximo {ped.temp_externa_max_c:g} °C",
                 f"room not air-conditioned; maximum outdoor air {ped.temp_externa_max_c:g} °C")
    st = an.get("stat") or {}
    return L(f"sala ABRIGADA e não climatizada (subestação grande, pé-direito alto): o ar na entrada dos módulos acompanha o ar "
             f"externo com amortecimento – ano típico de {an['clima']['local']}: passa de {pr['Ta_max']:g} °C em {pr['h_fora']} h/ano, "
             f"máximo ≈ {pr['T_ar_max']:.0f} °C (TBS de projeto ASHRAE 0,4 % = {st.get('tbs_04', 0):.1f} °C)",
             f"SHELTERED, not air-conditioned room (large substation, high ceiling): the air at the module inlet follows the "
             f"outdoor air with damping – typical year of {an['clima']['local']}: above {pr['Ta_max']:g} °C for {pr['h_fora']} h/year, "
             f"maximum ≈ {pr['T_ar_max']:.0f} °C (ASHRAE 0.4 % design dry bulb = {st.get('tbs_04', 0):.1f} °C)")


def temperatura_local(ped, res):
    """v1.50.0 (REQ-ATV-020): faixa ANUAL de temperatura (externa e na entrada dos módulos) – para o quadro 'ler antes de cotar'."""
    an = _anual(res)
    pr, st = an.get("principal") or {}, an.get("stat") or {}
    if (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada" or not pr:
        return {}
    _x = (an.get("variantes") or {}).get(pr.get("sala", "abrigada") + "_20a|constante") or {}
    return dict(local=an["clima"]["local"], ext_min=pr.get("T_ext_min"), ext_max=pr.get("T_ext_max"), ar_min=pr.get("T_ar_min"),
                ar_max=pr["T_ar_max"], ar_max_ext=max(pr["T_ar_max"], _x.get("T_ar_max") or 0), h_fora=pr["h_fora"], Ta_max=pr["Ta_max"], cob_min=pr["cob_min"], tdd_max=pr["tdd_max"],
                alvo=pr["alvo"], tbs_04=st.get("tbs_04"), ext_max_media=st.get("ext_max_media"), ext_min_media=st.get("ext_min_media"),
                ext_20=st.get("ext_20anos"), aq_996=st.get("aq_996"), h_lim=pr["h_limitado"], meses_fora=pr.get("meses_fora") or [],
                mes_tmin=pr.get("mes_tmin"), mes_tmax=pr.get("mes_tmax"), ur_inv=pr.get("ur_inverno"), ur_ver=pr.get("ur_verao"),
                arquivo=an["clima"].get("arquivo", ""), conserv=(an.get("variantes") or {}).get("ventilada_20a|constante")
                or (an.get("variantes") or {}).get("ventilada|constante"))


_MES = {"pt": "jan fev mar abr mai jun jul ago set out nov dez".split(), "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()}


def _meses(ms, lg):
    return ", ".join(_MES[lg][m - 1] for m in ms) if ms else "–"


def declaracao_temperatura(tl, L):
    Tm = max(55, int(math.ceil(tl["ar_max_ext"] / 5.0) * 5) + 5)
    # v1.50.0 (engenheiro, 23/12/2026): tom de parceria – confirmação técnica, não "declaração" imposta
    return L(f"Confirmação técnica – condições de temperatura do local (sala abrigada, sem climatização; ar na entrada "
             f"dos módulos de {tl['ar_min']:.0f} a {tl['ar_max']:.0f} °C no ano típico e até {tl['ar_max_ext']:.0f} °C no ano extremo "
             f"de 20 anos). Pedimos a gentileza de confirmar a temperatura máxima do ar na entrada com a corrente nominal, a curva de "
             f"redução de corrente (0 a {Tm} °C) e se a operação nessa faixa está coberta pela garantia padrão.",
             f"Technical confirmation – site temperature conditions (sheltered room without air-conditioning; "
             f"air at the module inlet from {tl['ar_min']:.0f} to {tl['ar_max']:.0f} °C in the typical year and up to "
             f"{tl['ar_max_ext']:.0f} °C in the 20-year extreme year). We would kindly ask you to confirm the maximum inlet-air "
             f"temperature at rated current, the current derating curve (0 to {Tm} °C) and whether operation across this range is "
             f"covered by the standard warranty.")


def _ret20(v, lg):
    """v1.55.1: retorno de 20 anos só quando o .stat traz os extremos anuais (estações sem tabela ASHRAE, ex.: Chapecó, não trazem)."""
    if v is None:
        return ("sem extremo de retorno (a estação não tem tabela do ASHRAE Handbook)" if lg == "pt" else
                "no return-period extreme (the station has no ASHRAE Handbook table)")
    return (f"retorno de 20 anos {v:.1f} °C" if lg == "pt" else f"20-year return {v:.1f} °C")


def _bloco_temperatura(ped, res, L):
    """Quadro 'ler antes de cotar' – curto; o detalhe está na seção 3.5 do estudo ATP. Só valores do arquivo climático e da simulação."""
    tl = temperatura_local(ped, res)
    if not tl:
        return []
    lg = "en" if L("pt", "en") == "en" else "pt"
    Tm = max(55, int(math.ceil(tl["ar_max_ext"] / 5.0) * 5) + 5)
    cv = tl.get("conserv") or {}
    ur = (L(f"; UR média inverno {tl['ur_inv']:.0f} %", f"; mean winter RH {tl['ur_inv']:.0f} %") if tl.get("ur_inv") else "")
    return [L("Temperatura do local – o principal ponto que gostaríamos de alinhar com vocês (sala abrigada, sem climatização; "
              "detalhes no estudo ATP, seção 3.5)",
              "Site temperature – the main point we would like to align with you (sheltered room without air-conditioning; "
              "details in the ATP study, section 3.5)"),
            L(f"- Ar externo {tl['ext_min']:.1f} … {tl['ext_max']:.1f} °C no ano típico; {_ret20(tl.get('ext_20'), 'pt')}{ur} "
              f"(arquivo {tl['arquivo']}; ASHRAE Fundamentals 2025 cap. 14 / NBR 16401-1).",
              f"- Outdoor air {tl['ext_min']:.1f} … {tl['ext_max']:.1f} °C in the typical year; {_ret20(tl.get('ext_20'), 'en')}{ur} "
              f"(file {tl['arquivo']}; ASHRAE Fundamentals 2025 ch. 14 / NBR 16401-1)."),
            L(f"- Ar na entrada dos módulos ≈ {tl['ar_min']:.0f} … {tl['ar_max']:.0f} °C; acima de {tl['Ta_max']:g} °C em {tl['h_fora']} h/ano "
              f"({_meses(tl['meses_fora'], lg)})" + (f"; pior caso sem inércia da sala: {cv['T_ar_max']:.0f} °C" if cv else "") + ".",
              f"- Air at the module inlet ≈ {tl['ar_min']:.0f} … {tl['ar_max']:.0f} °C; above {tl['Ta_max']:g} °C for {tl['h_fora']} h/year "
              f"({_meses(tl['meses_fora'], lg)})" + (f"; worst case without room inertia: {cv['T_ar_max']:.0f} °C" if cv else "") + "."),
            L(f"- Pedimos, por gentileza, a curva corrente do módulo × ar de entrada de 0 a {Tm} °C (a cada 5 °C) e, se possível, a "
              f"confirmação técnica abaixo, quando for conveniente. Uma redução nas horas mais quentes é perfeitamente aceitável para nós; "
              "só precisamos conhecê-la para incluí-la no projeto. Se a curva ainda não estiver disponível, mantemos a premissa "
              "conservadora do estudo e atualizamos assim que recebermos os dados de vocês.",
              f"- We would kindly ask for the module current × inlet air curve from 0 to {Tm} °C (5 °C steps) and, if possible, the "
              f"technical confirmation below, whenever convenient. A derating in the hottest hours is perfectly acceptable to us; we "
              "only need to know it to include it in the design. If the curve is not available yet, we will keep the conservative "
              "assumption of our study and update it as soon as we receive your data."),
            "  \"" + declaracao_temperatura(tl, L) + "\"",
            ""]


def _perg_sala(ped, res, L):
    """Perguntas de temperatura conforme a sala real (sem repetir o quadro 'ler antes de cotar')."""
    an = _anual(res)
    pr = an.get("principal") or {}
    if (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada" or not pr:
        return [L("Se o ar-condicionado da sala falhar e o ar chegar a 40–47 °C: o módulo reduz a corrente sozinho ou desliga? Em qual "
                  "temperatura do semicondutor/dissipador (limiar de proteção e de rearme)?",
                  "If the room air conditioning fails and the air reaches 40–47 °C: does the module reduce its current by itself or trip? "
                  "At which semiconductor/heatsink temperature (protection and reset thresholds)?")]
    return [L("Acima de 40 °C o módulo reduz a corrente sozinho (quanto, em quanto tempo) ou desarma? Limiares de proteção e de rearme "
              "do semicondutor/dissipador? Volta sozinho quando o ar esfria? No inverno, há temperatura ou umidade mínima "
              "para ligar o módulo (condensação), sem aquecimento no painel? Vida esperada de capacitores e ventiladores nessa faixa?",
              "Above 40 °C does the module derate by itself (how much, how fast) or trip? Semiconductor/heatsink protection and reset "
              "thresholds? Does it recover by itself when the air cools? In winter, is there a minimum temperature or humidity "
              "to start the module (condensation), with no heater in the cabinet? Expected capacitor and fan life in this range?")]


def _ik_faixa(res, lg):
    """v1.53.1 (auditoria 5): faixa de Ik3 = barramento do painel (após o cabo) … QGBT, da memória de cálculo."""
    cu = ((res.get("eletrico") or {}).get("curto") or {})
    gabs = ((res.get("eletrico") or {}).get("gabinetes") or [])
    lo = min([float(g.get("Ik_gab_ka") or 0) for g in gabs if g.get("Ik_gab_ka")] or [0])
    hi = float(cu.get("Ik_ka") or 0)
    if not (lo and hi):
        return "45–55 kA"
    return f"{int(lo)}–{hi:.1f} kA".replace(".", ",") if lg == "pt" else f"{int(lo)}–{hi:.1f} kA"


def consulta_fabricante(ped, res, pn, pasta, cod, cat):
    _TP = "SVG" if str(getattr(ped, "tipo", "")).lower() == "svg" else "AHF"   # v1.50.0: RFQ padrão AHF ou SVG
    """Consulta/cotação ao fabricante dos módulos. v1.49.8: duas versões separadas – Email_<fab>_<cod>_EN.txt (inglês, vai
    ao fabricante, pacote EN) e Consulta_Fabricante_<cod>.txt (português, pacote PT). Todas as dúvidas do projeto num só
    e-mail: seleção, térmica (sala a 40 °C), TCs (vários gabinetes), comunicação, proteção, alta frequência e importação."""
    esc, nec, cg = res["escolha"], res["necessidade"], res["carga"]
    m = esc["modulo"]
    from .doc_mestre import traduzir as _trd
    import re as _re                                  # v1.49.7 (auditoria E2): observação interna (cliente, preço) não vai ao fabricante
    so_geral = not pn["protecao"].get("por_modulo", True)
    fsw = (res.get("catalogo") or {}).get("freq_chaveamento_khz")
    fsw = (esc.get("modulo") or {}).get("freq_chaveamento_khz") or fsw      # v1.52.0: SiC 40 kHz
    sic = str((esc.get("modulo") or {}).get("tecnologia") or "IGBT") == "SiC"
    n_fis = len([c for c in (pn.get("colunas") or []) if c.get("tipo") == "modulos"]) or None   # gabinetes FÍSICOS
    alim2 = any(c.get("alim2") for c in (pn.get("colunas") or []))
    gabs = pn.get("gabinetes") or pn["protecao"].get("gabinetes") or [dict(n=esc["n"])]
    n_gab = len(gabs)
    tc = pn.get("tc") or {}
    lado_rede = str(tc.get("posicao", "rede")) == "rede"
    lim = float(getattr(ped, "limite_corrente_pct", 0) or 0)
    ehf = res.get("estudo_hf") or {}
    from .ativo_medicao import usa_medicao
    med_thd = float(getattr(ped, "med_thdi_pct", 0) or 0) if usa_medicao(ped) else 0.0
    vaz = (pn.get("termica") or {}).get("vazao_fonte", "")

    def texto(lg):
        def L(pt, en):
            return en if lg == "en" else pt
        app = L("filtro ativo de harmônicas (AHF)", "active harmonic filter (AHF)") if ped.tipo == "ahf" else \
            L("gerador estático de reativos (SVG)", "static var generator (SVG)")
        alvo = (f"TDD ≤ {nec['alvo_thd']:g} % (IEEE 519-2022)" if ped.tipo == "ahf" else "") + \
               ((L(" e ", " and ") if ped.tipo == "ahf" else "") + f"FP {ped.fp_alvo:g}" if nec["Q_comp"] else "")
        arr = " + ".join(str(g.get("n", 0)) for g in gabs)
        t = [L(f"Prezada equipe {ped.fabricante},", f"Dear {ped.fabricante} team,"), "",
             L(f"Muito obrigado pelo apoio e pelas informações que vocês já nos enviaram. Segue o nosso projeto (ref. {cod}). Para "
               "facilitar o trabalho da sua equipe, separamos as perguntas em duas partes: a parte A tem só o que precisamos para a "
               "cotação; a parte B pode vir depois, no projeto executivo, quando for conveniente para vocês. Seguiremos as "
               "recomendações de vocês em tudo o que diz respeito aos módulos.",
               f"Thank you very much for your support and for the information you have already shared with us. Please find our project "
               f"below (ref. {cod}). To make your team's work easier, we have split our questions in two parts: part A has only what we "
               "need for the quotation; part B can follow later, during the detailed design, whenever convenient for you. We will "
               "follow your recommendations in everything that concerns the modules."), "",
             *_bloco_temperatura(ped, res, L),
             L("DADOS DO PROJETO", "PROJECT DATA"),
             f"- {L('Aplicação', 'Application')}: {app}, {ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}, "
             f"{L('transformador', 'transformer')} {ped.trafo_txt} Z {ped.trafo_z_pct:g} %",
             f"- {L('Carga', 'Load')}: {cg['P_kw']:.0f} kW, {L('FP de deslocamento', 'DPF')} {cg['fp_desl']:.2f}, THDi {cg['thdi']:.0f} %, "
             f"{L('corrente harmônica', 'harmonic current')} {cg['Ih']:.0f} A "
             f"({', '.join(f'h{h} {a:.0f} A' for h, a in list(cg['harm'].items())[:8])})",
             f"- {L('Meta', 'Target')}: {alvo}",
             f"- {L('Corrente necessária', 'Required current')} {nec['I_req']:.0f} A × {L('margem', 'margin')} {ped.margem:g} = {nec['I_proj']:.0f} A "
             + (L(f"(espectral); o pior caso do estudo ATP ({_sg_I:.0f} A; × margem = {_sg_Im:.0f} A) é o que governa: no ATP o filtro compensa todas as ordens "
                  "até a 50ª (não só o necessário para a meta) e, com a tensão da barra limpa, os inversores puxam mais harmônica do "
                  "que no espectro de placa (o THDi dos inversores sobe com o filtro ligado)",
                  f"(spectral); the ATP worst case ({_sg_I:.0f} A; × margin = {_sg_Im:.0f} A) governs: in the ATP the filter compensates every order up to the "
                  "50th (not only what the target needs) and, with the busbar voltage cleaned, the drives draw more harmonic current "
                  "than in the nameplate spectrum (the drive THDi rises with the filter running)")
                if ((_sg_I := float(((res.get("estudo_hf") or {}).get("sugestao") or {}).get("I") or 0)) > nec["I_proj"]
                    and (_sg_Im := float(((res.get("estudo_hf") or {}).get("sugestao") or {}).get("I_margem") or _sg_I)) >= 0) else ""),
             f"- {L('Proposto', 'Proposed')}: {esc['n']} × {m['modelo']} ({L('montagem ' + ped.montagem, ped.montagem + ' mount')}) = {esc['I_total']:.0f} A, "
             + (L(f"em {n_fis} {'gabinete' if (n_fis) == 1 else 'gabinetes'} 800 × 800 × 2200 mm, {'com' if n_fis == 1 else 'cada um com'} 2 disjuntores gerais ({arr} módulos) e uma IHM",
                  f"in {n_fis} cabinet{'s' if (n_fis or 1) > 1 else ''} of 800 × 800 × 2200 mm, {'with' if n_fis == 1 else 'each with'} 2 main breakers ({arr} modules) and one HMI") if alim2 else
                L(f"em {n_gab} {'gabinete' if (n_gab) == 1 else 'gabinetes'} ({arr} módulos) no mesmo transformador",
                  f"in {n_gab} {'cabinet' if (n_gab) == 1 else 'cabinets'} ({arr} modules) on the same transformer")),
             f"- {L('Módulos', 'Modules')}: {esc.get('n_necessario', esc['n'])} {L('necessários', 'needed')} + "
             + (f"{esc['n'] - esc.get('n_necessario', esc['n'])} {L('redundante (N+1), todos ligados', 'redundant (N+1), all running')} – "
                if esc['n'] > esc.get('n_necessario', esc['n']) else
                L(f"0 de reserva (margem × {ped.margem:g}; leitura alternativa: {esc['n'] - 1} + 1 sem margem) – ",
                  f"no spare (margin × {ped.margem:g}; alternative reading: {esc['n'] - 1} + 1 without margin) – ")
                if esc.get('leitura_alt') == 'n1_sem_margem' else L("0 de reserva (margem incluída) – ", "no spare (margin included) – "))
             + (L(f"caso pior do {esc['fonte_n_necessario']}", "worst case of the " + _re.sub(r"^estudo ATP caso (\S+) \((\d+) A\)$",
                  r"ATP study, case \1 (\2 A)", esc['fonte_n_necessario'])) if str(esc.get('fonte_n_necessario') or '').startswith('estudo ATP')
                else L("projeto espectral", "spectral design")),
             f"- {L('Painel (total)', 'Panel (total)')} {pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × "
             f"{pn['dim_mm']['profundidade']:.0f} mm, {L('ar de frente para trás', 'air front-to-back')}; "
             f"{L('altitude', 'altitude')} {ped.altitude_m:g} m; " + _txt_sala(ped, res, L)]
        if ehf.get("casos"):
            t += ["", L("ESTUDO ATP-EMTP (AHF chaveando com os inversores de 6 pulsos e o trafo – relatório anexo)",
                        "ATP-EMTP STUDY (AHF switching with the 6-pulse drives and the transformer – report attached)")]
            for c in ehf["casos"]:
                w = c.get("com") or {}
                t.append(f"- {c['nome'] if lg == 'pt' else c['nome_en']}: "
                         + L(f"corrente harmônica a compensar {c['I_necessaria']:.0f} A × {c['I_ativa']:.0f} A ativos; THDi da rede "
                             f"{float((c.get('sem') or {}).get('THDi_rede_%', 0)):.0f} % → {float(w.get('THDi_rede_%', 0)):.1f} % com o AHF",
                             f"harmonic current to compensate {c['I_necessaria']:.0f} A vs {c['I_ativa']:.0f} A active; grid THDi "
                             f"{float((c.get('sem') or {}).get('THDi_rede_%', 0)):.0f} % -> {float(w.get('THDi_rede_%', 0)):.1f} % with the AHF"))
            try:                                    # v1.49.8 (auditoria): deixar claro quando a entrada do inversor é premissa
                from .atp_ativo import drive_real
                _dr = drive_real(ped)
                if _dr.get("premissas") or "PREMISSA" in str(_dr.get("fonte", "")).upper():
                    t.append(L("  Atenção: a entrada dos inversores (reator/indutor) é PREMISSA do engenheiro – plaqueta e manual "
                               "ainda não confirmados em campo.",
                               "  Note: the drive input (reactor/DC choke) is the engineer's ASSUMPTION – nameplate and manual not yet "
                               "confirmed on site."))
            except Exception:                       # noqa: BLE001
                pass
        if med_thd:
            h5 = (getattr(ped, "harm_a", {}) or {}).get(5)
            t += ["", L(f"Medição de campo: THDi {med_thd:g} %", f"Field measurement: THDi {med_thd:g} %")
                  + (f", h5 {h5:g} A" if h5 else "") + f", THDv {getattr(ped, 'med_thdv_pct', 0):g} %."]
        if ped.bancos_existentes:
            t += ["", L("Há bancos de capacitores na mesma barra: ", "There are capacitor banks on the same bus: ")
                  + ", ".join(f"{b.get('kvar', 0):g} kvar " + (L("com reator de dessintonia", "with detuning reactor") if b.get("reator")
                                                                 else L("SEM reator", "WITHOUT reactor")) for b in ped.bancos_existentes) + "."]
        q = []                                         # (seção, [perguntas]) – v1.52.0: parte A (cotação) × parte B (projeto)
        tc_rel = tc.get("relacao", "")
        _cl = str(tc.get("classe", "")).replace(",", ".")
        _arrA = (L(f"Prevemos os {esc['n']} módulos em {n_fis} {'gabinete' if (n_fis) == 1 else 'gabinetes'} 800 × 800 × 2200 mm, com 2 disjuntores gerais embaixo "
                   f"({arr} módulos) e uma IHM, ar de frente para trás. Esse arranjo está de acordo com as recomendações de vocês?",
                   f"We plan the {esc['n']} modules in {n_fis} cabinet{'s' if (n_fis or 1) > 1 else ''} of 800 × 800 × 2200 mm, with 2 main breakers at the bottom "
                   f"({arr} modules) and one HMI, air front-to-back. Does this arrangement suit your recommendations?") if alim2 else
                 L(f"Prevemos {arr} módulos por gabinete ({n_gab} {'gabinete' if (n_gab) == 1 else 'gabinetes'}), ar de frente para trás. Esse arranjo está de acordo com "
                   "as recomendações de vocês para este modelo?",
                   f"We plan {arr} modules per cabinet ({n_gab} {'cabinet' if (n_gab) == 1 else 'cabinets'}), air front-to-back. Does this arrangement suit your "
                   "recommendations for this model?"))
        q.append((L("A1. Para a cotação – seleção e arranjo", "A1. For the quotation – selection and arrangement"), [
            L(f"Por favor, confirmem {esc['n']} × {m['modelo']} para a meta acima, ou nos deem a sua recomendação.",
              f"Please confirm {esc['n']} × {m['modelo']} for the target above, or give us your recommendation."),
            _arrA,
            *([L("A brochura SiC Edge (pág. 3) indica mais de 8 módulos de 150 A num gabinete 800 × 800 × 2200: por favor, confirmem o "
                 "máximo por gabinete e por IHM para este modelo.",
                 "Your SiC Edge brochure (p. 3) states more than eight 150 A units in one 800 × 800 × 2200 cabinet: please confirm the "
                 "maximum per cabinet and per HMI for this model.")] if sic else []),      # v1.53.1 (achado 31): lista única A/B
            *([L("Com os TCs ligados só ao módulo mestre, o que acontece se o módulo mestre falhar – outro módulo assume como mestre "
                 "automaticamente, ou os demais param?",
                 "With the CTs connected only to the master module, what happens if the master module fails – does another module take "
                 "over as master automatically, or do the other modules stop?")]
              if sic else []),                                                        # v1.53.1 (REQ-ATV-035): parte A (cotação)
            L(f"Sistema {ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}: por favor, confirmem o ajuste do módulo para este sistema.",
              f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios} system: please confirm the module setting for this system.")]))
        com = [L("Preço unitário, prazo, garantia (início no embarque ou no comissionamento) e certificados (CE / IEC 62477-1 / "
                 "IEC 61000-6-2/-4).",
                 "Unit price, lead time, warranty (starting at shipment or commissioning) and certificates (CE / IEC 62477-1 / "
                 "IEC 61000-6-2/-4).")]
        if ped.montagem == "rack":
            com = [L(f"Escopo: os {esc['n']} módulos {m['modelo']} em rack e a IHM, com os acessórios dos módulos e da IHM. Gabinetes, "
                     "disjuntores, barramentos, TCs, cabos, montagem e ensaios são feitos no Brasil pela Electric, seguindo o manual de "
                     "vocês – não é preciso cotar nada do painel.",
                     f"Scope: the {esc['n']} rack-mounted {m['modelo']} modules and the HMI, with the module and HMI accessories. Cabinets, "
                     "breakers, busbars, CTs, cables, assembly and tests are done in Brazil by Electric, following your manual – nothing "
                     "of the panel needs to be quoted."),
                   L(f"Preço unitário do módulo, quantidade {esc['n']}, EXW e FOB porto chinês; CIF Brasil (marítimo e aéreo), se for "
                     f"possível – destino final: {getattr(ped, 'destino_entrega', '') or 'a informar'}.",
                     f"Unit price of the module, quantity {esc['n']}, EXW and FOB Chinese port; CIF Brazil (sea and air), if possible – "
                     f"final destination: {getattr(ped, 'destino_entrega', '') or 'to be informed'}."),
                   L("Kit de montagem em rack (trilhos, suportes, parafusos): incluso ou preço.",
                     "Rack mounting kit (rails, brackets, screws): included or price."),
                   L("Prazo de entrega, garantia e certificados disponíveis (CE / IEC 62477-1 / IEC 61000-6-2/-4).",
                     "Lead time, warranty terms and available certificates (CE / IEC 62477-1 / IEC 61000-6-2/-4)."),
                   L("Opcional, à parte: peças de reposição recomendadas, com preços.",
                     "Optional, quoted separately: recommended spare parts, with prices.")]
        q.append((L("A2. Para a cotação – comercial", "A2. For the quotation – commercial"), com))
        q.append(("_B_", []))
        q.append((L("B1. Projeto executivo – temperatura e ventilação", "B1. Detailed design – temperature and ventilation"), [
            L("Curva de corrente do módulo × temperatura do ar na entrada (a partir de qual temperatura reduz e quanto) e a temperatura "
              "máxima de operação" + (" – e o manual do modelo SiC." if sic else "."),
              "Module current × inlet air temperature curve (from which temperature it derates and how much) and the maximum "
              "operating temperature" + (" – and the manual of the SiC model." if sic else ".")),
            *_perg_sala(ped, res, L),
            L("Valor de fábrica do parâmetro 'Current limit' (% da nominal) e se pode ser ajustado para 100 %."
              + (f" Usamos {lim:g} % no estudo." if lim else ""),
              "Factory value of the 'Current limit' parameter (% of rated) and whether it can be set to 100 %."
              + (f" We used {lim:g} % in the study." if lim else "")),
            L(f"Perdas a plena carga, vazão de ar e peso de cada módulo (usamos: {vaz}).",
              f"Full-load losses, air flow and weight of each module (we used: {_trd(vaz, 'en') if vaz else 'n/a'}).")]))
        q.append((L("B2. Projeto executivo – aplicação", "B2. Detailed design – application"), [
            L(f"Faixa de ordens compensadas, tempo de resposta e capacidade de reativos do módulo {_TP}.",
              f"Compensated harmonic order range, response time and reactive power capability of the {_TP} module."),
            L("Inversores de 6 pulsos: qual reator CA de entrada ou indutor CC vocês recomendam (impedância mínima, %)? No nosso estudo, "
              "sem reator, a corrente pedida ao filtro ficou acima da capacidade; por isso adotamos reator ≥ 3 % como condição.",
              "6-pulse drives: which AC input reactor or DC choke do you recommend (minimum impedance, %)? In our study, without a "
              "reactor, the current requested from the filter was above its capacity; therefore we adopted a reactor ≥ 3 % as a condition."),
            L("Experiência de vocês com inversores com filtro RFI (capacitores X/Y) na mesma barra.",
              "Your experience with drives fitted with RFI filters (X/Y capacitors) on the same bus."),
            L("Com um módulo em falha, os demais continuam compensando, com a corrente dividida igualmente?",
              "With one module failed, do the others keep compensating, sharing the current equally?")]))
        if sic:
            _tcq = [L(f"Pelo comparativo de vocês, um único jogo de 3 TCs ({tc_rel}, classe {tc.get('classe', '')}) do lado da rede, ligado "
                      "só ao módulo mestre, atende a todos os módulos. Poderiam nos informar a carga (VA) da entrada de TC do mestre, a classe "
                      "recomendada e o comprimento máximo do cabo do secundário?",
                      f"As explained in your comparison, a single set of 3 CTs ({tc_rel}, class {_cl}) on the grid side, connected only to "
                      "the master unit, serves all modules. Could you please let us know the burden (VA) of the master CT input, the "
                      "recommended class and the maximum secondary cable length?"),
                    L("CAN entre os módulos: pinagem, cabo, terminação e comprimento máximo; e a ligação da IHM (uma IHM para todos).",
                      "CAN between the modules: pinout, cable, termination and maximum length; and how the HMI is connected (one HMI for all).")]
            if alim2:
                _tcq.append(L("Se um dos 2 disjuntores gerais abrir, metade dos módulos fica sem tensão. Entendemos que o sistema para "
                              "sozinho (falha) e é religado manualmente no local – está correto? Como a falha aparece na IHM e no Modbus?",
                              "If one of the 2 main breakers opens, half of the modules lose power. We understand the system stops by "
                              "itself (fault) and is restarted manually on site – is this correct? How is the fault shown on the HMI and "
                              "on Modbus?"))
        else:
            _tcq = [L(f"Um único jogo de 3 TCs ({tc_rel}, classe {tc.get('classe', '')}) pode servir aos {esc['n']} módulos, com o laço do "
                      "secundário passando em série pelos módulos? Qual o máximo de módulos num laço?",
                      f"Can a single set of 3 CTs ({tc_rel}, class {_cl}) serve all {esc['n']} modules, with the secondary loop running "
                      "in series through the modules? What is the maximum number of modules in one loop?"),
                    L(f"Posição dos TCs: " + ("usamos o lado da rede (medindo carga + filtro)" if lado_rede else "usamos o lado da carga")
                      + " – vocês recomendam outra posição ou um segundo jogo de TCs?",
                      "CT position: " + ("we used the grid side (measuring load + filter)" if lado_rede else "we used the load side")
                      + " – do you recommend another position or a second CT set?"),
                    L("Carga (VA) de cada módulo no laço do TC e comprimento máximo do cabo do secundário.",
                      "Burden (VA) of each module in the CT loop and maximum secondary cable length."),
                    (L(f"Comunicação com {n_gab} gabinetes: uma IHM por gabinete, lidas pelo supervisório pela RS485-2/Ethernet – é o arranjo "
                       "recomendado por vocês?",
                       f"Communication with {n_gab} cabinets: one HMI per cabinet, each read by the BMS through RS485-2/Ethernet – is this "
                       "your recommended arrangement?") if n_gab > 1 else
                     L("Cabo, protocolo e comprimento máximo da RS485 entre a IHM e os módulos.",
                       "Cable, protocol and maximum RS485 length between the HMI and the modules."))]
        q.append((L("B3. Projeto executivo – TCs e comunicação", "B3. Detailed design – CTs and communication"), _tcq + [
            L("Mapa Modbus da IHM (alarmes, THD, corrente por módulo) para a supervisão do cliente.",
              "Modbus map of the HMI (alarms, THD, current per module) for the customer's supervision system.")]))
        q.append((L("B4. Projeto executivo – proteção e ligação", "B4. Detailed design – protection and connection"), [
            (L("Fusível interno de cada módulo (corrente, tipo, I²t, capacidade de interrupção). Queremos seguir a recomendação de "
               "vocês para que a instalação fique plenamente coberta pela garantia: um disjuntor geral por grupo de módulos, sem "
               "disjuntor por módulo, é aceitável para vocês?",
               "Internal fuse of each module (rating, type, I²t, breaking capacity). We would like to follow your recommendation so that "
               "the installation is fully covered by your warranty: is one main breaker per group of modules, with no breaker per "
               "module, acceptable to you?") if so_geral else
             L("Disjuntor recomendado por módulo.", "Recommended breaker per module.")),
            *([L("Alimentador do gabinete: os módulos limitam a corrente de saída à nominal em qualquer condição (sobrecarga, "
                 "rede distorcida, falha de um módulo)? Com essa confirmação dimensionamos o cabo de cada alimentador de "
                 f"{max((g.get('n') or 0) for g in (pn.get('gabinetes') or [{}])) or ''} módulos pela soma das correntes nominais, sem "
                 "proteção de sobrecarga (o disjuntor a montante protege contra curto). Qual cabo de alimentador vocês recomendam?",
                 "Cabinet feeder: do the modules limit their output current to the rating under all conditions (overload, distorted "
                 "supply, failure of one module)? With this confirmation we size each feeder cable for the sum of the module "
                 f"ratings ({max((g.get('n') or 0) for g in (pn.get('gabinetes') or [{}])) or ''} modules), without overload protection "
                 "(the upstream breaker protects against short circuit). Which feeder cable do you recommend?")]
              if getattr(ped, "alimentador_sem_sobrecarga", False) else []),
            L("Cabo e terminal recomendados por módulo, torque dos bornes de força e posição dos bornes de sinal; corrente de "
              "energização (pré-carga do barramento CC); tempo de descarga dos capacitores do barramento CC.",
              "Recommended cable and terminal per module, power terminal torque and position of the signal terminals; energizing inrush "
              "current (DC-bus pre-charge); discharge time of the DC-bus capacitors."),
            L(f"Suportabilidade de curto-circuito do módulo/fusível com Ik3 da ordem de {_ik_faixa(res, 'pt')} na barra.",
              f"Short-circuit withstand of the module/fuse with Ik3 of about {_ik_faixa(res, 'en')} at the busbar."),
            L("Desenho de montagem em rack (furação, bornes de potência atrás, espaço livre atrás do módulo) e modelo 3D (STEP), se houver.",
              "Rack mounting drawing (fixing points, rear power terminals, free space behind the module) and 3D model (STEP), if available.")]))
        q.append((L("B5. Projeto executivo – alta frequência", "B5. Detailed design – high frequency"), [
            L(f"Chaveamento{' de ' + format(fsw, 'g') + ' kHz' if fsw else ''}: valores do filtro de saída (L1, C, R, L2) – "
              "simulamos com valores típicos e refazemos o estudo com os reais. A brochura e o manual da linha IGBT indicam 3 níveis NPC; "
              "a linha SiC também é 3 níveis (NPC ou T-type)? Os módulos em paralelo intercalam as portadoras?",
              f"Switching{' at ' + format(fsw, 'g') + ' kHz' if fsw else ''}: output filter values (L1, C, R, L2) – we "
              "simulated with typical values and will rerun the study with the real ones. The IGBT brochure and manual state a 3-level NPC "
              "topology; is the SiC line also 3-level (NPC or T-type)? Do paralleled modules interleave their carriers?"),
            L("Relatório de emissão conduzida (2–150 kHz e acima de 150 kHz, IEC 61000-6-4 / IEC 61800-3), se disponível.",
              "Conducted emission test report (2–150 kHz and above 150 kHz, IEC 61000-6-4 / IEC 61800-3), if available.")]))
        _imp = [L("Documentos de importação: fatura comercial, packing list, certificado de origem, código HS, pesos e dimensões da "
                  "embalagem (marítima).",
                  "Import documents: commercial invoice, packing list, certificate of origin, HS code, weights and packing dimensions "
                  "(seaworthy packing)."),
                L("Suporte remoto no comissionamento (lista de parâmetros, versão de firmware).",
                  "Remote support for commissioning (parameter list, firmware version).")]
        if sic:
            _imp.append(L("Há instalações do SiC em operação que possamos citar ao nosso cliente?",
                          "Are there SiC installations in operation that we could mention to our customer?"))
        q.append((L("B6. Importação e referências", "B6. Import and references"), _imp))
        duv = []
        if m.get("obs") and not _re.search(r"Electric|Ecoplan|client|preço|price|cotação|quotation|até o manual|IGBT", m["obs"], _re.I):
            _ob = m["obs"] if lg == "pt" else _trd(m["obs"], "en")
            if lg == "pt" or _ob != m["obs"]:            # v1.52.0: sem tradução revisada, não vai (nunca PT no texto EN)
                duv = [_ob]
        if duv:
            q.append((L("B7. Itens do manual a confirmar", "B7. Items in your manual to confirm"), duv))
        t += ["", L("POR FAVOR, CONFIRME / INFORME", "PLEASE CONFIRM / INFORM")]
        for sec, itens in q:
            if sec == "_B_":
                t += ["", L("Os itens da parte B não são necessários para a cotação; podem vir depois, quando for conveniente para a sua equipe.",
                            "The items in part B are not needed for the quotation; they can follow later, whenever convenient for your team.")]
                continue
            itens = [x for x in itens if x]
            t += ["", sec] + [f"   {chr(97 + i)}) {x}" for i, x in enumerate(itens)]
        t += ["", L("Anexos: documento mestre (inglês), unifilar, layout do gabinete, montagem 2D cotada, vistas 3D"
                    + (" e o estudo ATP de alta frequência." if ehf.get("casos") else "."),
                    "Attached: master design document, single-line diagram, cabinet layout, dimensioned 2D assembly, 3D views"
                    + (" and the ATP high-frequency study." if ehf.get("casos") else ".")),
              "", L("Atenciosamente,", "Best regards,"), L("Electric Service – Engenharia", "Electric Service – Engineering")]
        return "\n".join(t)

    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, f"Email_{ped.fabricante.title()}_{cod}_EN.txt")
    with open(arq, "w", encoding="utf-8") as fh:
        fh.write(texto("en"))
    with open(os.path.join(pasta, f"Consulta_Fabricante_{cod}.txt"), "w", encoding="utf-8") as fh:
        fh.write(__import__("fsen.doc_mestre", fromlist=["virgula_txt"]).virgula_txt(texto("pt")))
    return arq


def proposta(ped, res, pn, pasta, cod, cat, fig=None):
    """Proposta técnica e comercial ao cliente (preços em branco)."""
    try:                                            # v1.57.0: layout novo da Electric (modelo P4144); sem modelo, a antiga
        from . import proposta_electric as PE
        _bim = os.path.join(os.path.dirname(pasta), "07_Instalacao", f"_bim_iso_{cod}.png")
        _a = PE.gerar_ativo(ped, res, pn, pasta, cod, cat, {"bim_iso": _bim})
        if _a:
            return _a
    except Exception as _e:                         # nunca derruba o projeto: cai na proposta antiga e avisa
        print(f"   ⚠ proposta no layout novo falhou ({_e}) – gerada no formato antigo")
    from .doc_banco import _novo, _data_ext
    from .documentos import _bullets
    from docx.shared import Cm
    esc, nec, cg = res["escolha"], res["necessidade"], res["carga"]
    from . import ativo as A
    nome = ("FILTRO ATIVO (AHF)" if ped.tipo == "ahf" else "COMPENSADOR ESTÁTICO (SVG)") + " – " + A._e(A.funcoes(ped)).upper()
    d = _novo(f"PROPOSTA TÉCNICA E COMERCIAL – {nome}", f"{ped.cliente or 'Cliente'} – {esc['I_total']:.0f} A / {ped.tensao_v:g} V", cod, cat, cliente=getattr(ped, "cliente", "") or "")
    d.add_paragraph(f"Porto Alegre, {_data_ext()}.")
    d.add_paragraph(f"À\n{ped.cliente or '________'}")
    d.add_heading("APRESENTAÇÃO", 1)
    d.add_paragraph("Presente no mercado desde 1985, a Electric presta consultoria para diferentes áreas do setor elétrico: medições e "
                    "diagnóstico de qualidade de energia, estudos e soluções de correção de fator de potência e de harmônicas.")
    d.add_heading("1. FUNCIONAMENTO", 1)
    if ped.tipo == "ahf":
        d.add_paragraph("O filtro ativo mede a corrente da carga pelos TC e injeta, por conversor eletrônico (IGBT ou SiC), a mesma corrente harmônica em "
                        "oposição de fase, cancelando-a na rede em tempo real. Não entra em ressonância com a rede, não sobrecarrega "
                        "com o crescimento das harmônicas (limita na corrente nominal) e pode também corrigir o fator de potência e o "
                        "desequilíbrio com a capacidade que sobrar.")
    else:
        d.add_paragraph("O SVG gera reativo capacitivo ou indutivo de forma contínua (sem degraus) por conversor eletrônico (IGBT ou SiC), com resposta em "
                        "milissegundos, corrigindo o fator de potência de cargas variáveis sem risco de ressonância e sem sobrecompensar.")
    d.add_heading("2. DIAGNÓSTICO E RESULTADO ESPERADO", 1)
    lin = [("Potência ativa da carga", f"{cg['P_kw']:.0f} kW", "–"), ("Fator de potência", f"{cg['fp_desl']:.2f}",
            next((c["valor"].split(" ")[0] for c in res["conferencias"] if c["item"].startswith("Fator")), "–"))]
    if ped.tipo == "ahf":
        lin.append(("Distorção de corrente (TDD)", f"{nec['tdd_antes']:.1f} %", f"{nec['tdd_depois']:.1f} % (limite {nec['alvo_thd']:g} %)"))
    thv = next((c for c in res["conferencias"] if c["item"].startswith("THDv")), None)
    if thv:
        lin.append(("Distorção de tensão (THDv)", thv["valor"].split("(antes ")[-1].rstrip(")"), thv["valor"].split(" (")[0]))
    _tab(d, ["Grandeza", "Antes", "Depois"], lin, [7, 4, 6])
    d.add_paragraph("Base: " + cg["origem"] + ("." if cg["origem"].startswith("medição") else
                    " – valores de orçamento; recomenda-se medição de 7 dias antes da compra."))
    if fig and os.path.isfile(fig):
        d.add_picture(fig, width=Cm(15))
    etapas = bool(getattr(ped, "proposta_etapas", False))         # v1.49.2
    if etapas:
        d.add_heading("ETAPA 1 – MEDIÇÃO E ESTUDO (CONTRATAÇÃO FIRME)", 1)
        _bullets(d, ["Campanha de medição de qualidade de energia classe A (IEC 61000-4-30), 7 dias corridos (1008 intervalos de 10 min "
                     "válidos, PRODIST Módulo 8), no secundário do transformador e na entrada de pelo menos uma carga principal;",
                     "Harmônicas de tensão e corrente até a 50ª ordem, inter-harmônicas e faixa de 2 a 9 kHz; fator de potência, "
                     "desequilíbrio e corrente de neutro;",
                     "Entrega dos arquivos brutos do analisador, além do relatório;",
                     "Identificação do tipo de acionamento das cargas não lineares (placa e código dos inversores) – define o "
                     "dimensionamento;",
                     "Revisão do estudo (incluindo simulação de alta frequência no ATP) e do dimensionamento com os dados medidos."])
        d.add_heading("ETAPA 2 – FILTRO ATIVO (PROPOSTA ORIENTATIVA)", 1)
        d.add_paragraph("Quantidade de módulos e valores desta etapa são orientativos e serão confirmados ao fim da Etapa 1. Se a "
                        "medição mostrar acionamento de baixa harmônica, o filtro pode ser reduzido.")
    d.add_heading("3. SOLUÇÃO", 1)
    _tab(d, ["Item", "Valor"], [
        ("Equipamento", f"{nome.title()} – {ped.fabricante}"), ("Módulos", f"{esc['n']} × {esc['modulo']['modelo']}"),
        ("Corrente / potência", f"{esc['I_total']:.0f} A / {esc['kvar_total']:.0f} kvar"),
        ("Tensão / frequência / ligação", f"{ped.tensao_v:g} V / {ped.freq_hz:g} Hz / {ped.fios}"),
        ("Painel L × A × P (orientativo)", f"{pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm, {pn['ip']}"),
        ("Proteção geral", f"disjuntor {pn['protecao']['geral']['In']} A, Icu ≥ {pn['protecao']['geral']['Icu_ka']} kA"),
        ("TC (fornecidos)", f"{pn['tc']['qtd']} × {pn['tc']['relacao']} cl. {pn['tc']['classe']}, núcleo partido – instalação no QGBT"),
        ("Perdas a plena carga", f"{pn['termica']['perdas_w']['total'] / 1000:.1f} kW (calor na sala)")]
        + ([("Alimentação", (lambda n_: f"{n_} alimentador{'es' if n_ > 1 else ''} a partir de {'gavetas reserva' if n_ > 1 else 'gaveta reserva'} de "
             f"{ped.disj_reserva_a:.0f} A do QGBT")(len([g for g in pn.get('protecao', {}).get('gabinetes', []) if g.get('alimentador')]) or 1))]
           if getattr(ped, "disj_reserva_a", 0) else [])
        + ([("Medição e supervisão", _medidor_sup(ped.supervisorio))] if getattr(ped, "supervisorio", "") else []), [6, 11])
    d.add_heading("4. ESCOPO", 1)
    _bullets(d, ["Painel montado e ensaiado (IEC 61439), com módulos, proteção, TC e documentação;",
                 "Parametrização, comissionamento e treinamento da operação;",
                 "Medição de qualidade de energia antes/depois com relatório (PRODIST Módulo 8 / IEEE 519);",
                 "Não incluso: cabos de alimentação até o painel, obras civis, climatização da sala."]
             + (["Data book (estudo, projeto, relatórios, manuais, certificados, ART, lista de peças de reposição);",
                 f"Relatórios {ped.relatorios_garantia} de funcionamento durante a garantia, com os dados do medidor instalado;"]
                if getattr(ped, "relatorios_garantia", "") else [])
             + ([f"Intervenções no QGBT na janela informada pelo cliente ({ped.janela_intervencao}), com acompanhamento da "
                 "equipe do cliente;"] if getattr(ped, "janela_intervencao", "") else []))
    d.add_heading("CONSUMO DE ENERGIA", 2)                     # v1.49.2: sempre explícito
    d.add_paragraph("O filtro ativo não reduz o consumo de energia e esta proposta não garante redução de consumo. Ele reduz as "
                    "correntes harmônicas e, com isso, parte das perdas por harmônicas no transformador e nos cabos; mas tem perdas "
                    f"próprias (até {pn['termica']['perdas_w']['total'] / 1000:.1f} kW a plena carga, conforme fabricante), em geral "
                    "maiores que essa redução. O balanço de energia tende a ser nulo ou levemente positivo (aumento de consumo).")
    tm = (res.get("estudo_hf") or {}).get("termico")
    if tm:                                                     # v1.49.4: condição térmica calculada no estudo
        cz = {c_["sala"]: c_ for c_ in tm["cenarios"]}
        Ts = tm["T_ar_max_proj"] - tm["dT_painel"]
        d.add_heading("CONDIÇÃO TÉRMICA DA SALA DO FILTRO", 2)
        d.add_paragraph(
            f"Com {tm['n_sim']} módulos ligados, a corrente harmônica de projeto ({tm['I_proj']:.0f} A) carrega cada módulo a "
            f"{tm['carga_proj']:.0f} % da nominal. Pelo regime térmico calculado no estudo (modelo calibrado em medição de campo de "
            f"módulo do mesmo fabricante), o ar na entrada dos módulos deve ficar em até {tm['T_ar_max_proj']:.0f} °C para o semicondutor "
            f"não passar de {tm['T_lim']:.0f} °C – sala do filtro até ≈ {Ts:.0f} °C, com o painel ventilado conforme o fabricante.")
        v_, f_ = cz["ventilada"], cz["fechada"]
        _bullets(d, [
            f"Sala climatizada (por conta do cliente, ou item opcional): calor a retirar ≈ {cz['climatizada']['P_kw']:.0f} kW dos "
            "módulos, mais os demais equipamentos da sala; ar-condicionado redundante (N+1) e alarme de temperatura;",
            f"Sala só ventilada: com ar externo de {tm['T_ext']:.0f} °C o ar chega aos módulos a ≈ {v_['T_ar']:.0f} °C – "
            + (f"seriam necessários {v_['n_nec']} módulos ligados;" if v_["n_nec"] else "nenhuma quantidade de módulos atende;"),
            f"Sala fechada sem climatização: ar nos módulos ≈ {f_['T_ar']:.0f} °C – "
            + ("acima de 50 °C, nenhum fabricante garante a operação;" if f_["T_ar"] > 50 else
               (f"seriam necessários {f_['n_nec']} módulos ligados;" if f_["n_nec"] else "nenhuma quantidade de módulos atende;")),
            "Acima da temperatura admissível o módulo reduz a corrente ou desarma por proteção própria e a filtragem cai; a vida dos "
            "capacitores e ventiladores cai pela metade a cada 10 °C de ar acima de 35 °C – a garantia de desempenho vale com a sala "
            "na condição acima."])
    op = res.get("operacao") or {}
    if op.get("requisitos"):                        # v1.41.0: condições do local que o cliente precisa garantir
        a, v = op.get("ar_condicionado"), op.get("ventilacao_sala")
        _tmx = ((res.get("estudo_hf") or {}).get("termico") or {}).get("T_ar_max_proj")
        sala = (f"sala climatizada (ar na entrada dos módulos: projeto {ped.amb_c:g} °C"
                + (f", máximo {_tmx:.0f} °C" if _tmx else "") + f") com ar-condicionado de {a['kw']:.1f} kW ({a['tr']:.1f} TR), {a['unidades']}" if a
                else f"sala ventilada com {v['m3h']:.0f} m³/h de ar filtrado" if v else "sala dentro da faixa de temperatura do fabricante")
        d.add_paragraph("Condições do local (por conta do cliente) para a garantia de desempenho:")
        _bullets(d, [f"{sala[:1].upper() + sala[1:]} – o equipamento entrega a corrente nominal até a temperatura do fabricante; acima disso "
                     "limita a corrente ou desarma;",
                     "Ar sem pó condutivo (metálico, carvão) e sem condensação; plano de limpeza dos filtros de ar;",
                     "Banco de capacitores na mesma barra somente dessintonizado (com reator);",
                     "Conversores a tiristor (motores CC, fornos de indução) com reator de comutação – notches da rede informados."])
    d.add_heading("5. CONDIÇÕES COMERCIAIS", 1)
    _tab(d, ["Item", "Descrição", "Qtd", "Unitário", "Total"], [
        (1, f"Painel {ped.tipo.upper()} {esc['I_total']:.0f} A – {esc['n']} × {esc['modulo']['modelo']}", "1 cj", "R$ ______", "R$ ______"),
        (2, "Comissionamento e medição antes/depois", "1 sv", "R$ ______", "R$ ______")], [1, 9, 1.5, 2.5, 2.5])
    _bullets(d, ["Prazo de entrega: a definir (referência 90–120 dias, conforme importação dos módulos);",
                 "Pagamento, frete e instalação: a definir;",
                 f"Garantia: {int(getattr(ped, 'garantia_meses', 12) or 12)} meses (equipamento, instalação e desempenho harmônico; "
                 "não inclui redução de consumo);",
                 "Validade da proposta: 15 dias."])
    d.add_paragraph("\nEngº Guilherme Schallenberger – Engenheiro de Aplicação\nEngº Jeremias Wolff – Diretor de Engenharia")
    arq = os.path.join(pasta, f"Proposta_Tecnica_Comercial_{cod}.docx")
    d.save(arq)
    return arq


def _medidor_sup(s):
    """v1.49.2: medidor e comunicação compatíveis com o supervisório do cliente."""
    s_ = (s or "").upper()
    if "PME" in s_ or "ION" in s_ or "POWER MONITORING" in s_:
        med = "medidor classe A Schneider PowerLogic com protocolo ION (linha PM8000/ION9000), nativo no PME"
    else:
        med = "medidor classe A (IEC 61000-4-30) com Modbus TCP"
    return med + f"; filtro com Modbus TCP para {s}; licenças adicionais de dispositivo, se necessárias, incluídas"


def _email_montadora(ped, res, pn, cod, anexos):
    from . import painel_ativo as PA
    esc = res["escolha"]
    _nf = PA.n_fisicos(pn)
    _ger = [(g.get("geral") or {}).get("In") for g in (pn.get("gabinetes") or []) if g.get("alimentador")]
    return "\n".join([
        "Prezados,", "",
        f"Solicitamos cotação de montagem do painel {ped.tipo.upper()} {cod} ({ped.cliente or 'cliente'}):",
        (f"- {esc['n']} × {esc['modulo']['modelo']} – módulos e IHM de fornecimento Electric Service (não cotar);"      # v1.53.1 (C2)
         if getattr(ped, "_tx_marca", None) or getattr(ped, "marca_oculta", False) or str(ped.fabricante).strip().lower() in ("electric", "")
         else f"- {esc['n']} × {esc['modulo']['modelo']} ({ped.fabricante}) – módulos fornecidos pela Electric Service;"),
        f"- painel {pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm, {_nf} gabinete{'s' if _nf > 1 else ''}, "
        + (f"{len(_ger)} disjuntores gerais de {_ger[0]} A" if len(_ger) > 1 else f"disjuntor geral {pn['protecao']['geral']['In']} A")
        + (f", {esc['n']} disjuntores de {pn['protecao']['modulo']['In']} A"
        if pn["protecao"].get("por_modulo", True) else " (sem disjuntor por módulo)") + f", Icu ≥ {pn['protecao']['geral']['Icu_ka']} kA;",
        "- os TCs de medição ficam no QGBT do cliente e não fazem parte desta cotação (no painel: só os bornes de TC).", "",
        "Anexos: " + ", ".join(os.path.basename(a) for a in anexos), "",
        "Favor informar preço, prazo e eventuais alterações de marca/modelo para aprovação.", "", "Atenciosamente,", "Electric Service – Engenharia"])


def gerar_composto(ped, comp, pasta_base, cat=None, log=print):
    """v1.42.0: composição AHF + SVG – um projeto completo para cada parte numa pasta comum + RESUMO da composição."""
    from .pipeline import _achar_pasta_cliente, pasta_cliente
    from . import ativo as A
    t0 = _dt.datetime.now()
    partes = comp["escolhida"]["partes"]
    I = sum(r["escolha"]["I_total"] for _, r in partes)
    pasta_cli = os.path.join(pasta_base, _achar_pasta_cliente(pasta_base, ped.cliente) if ped.cliente else pasta_cliente(""))
    pasta = os.path.join(pasta_cli, f"AHF+SVG-{I:.0f}A-{ped.tensao_v:g}V_{t0:%Y%m%d_%H%M}")
    k = 2
    while os.path.exists(pasta):
        pasta = os.path.join(pasta_cli, f"AHF+SVG-{I:.0f}A-{ped.tensao_v:g}V_{t0:%Y%m%d_%H%M}_{k}")
        k += 1
    os.makedirs(pasta)
    saidas = []
    for i, (pp, rr) in enumerate(partes):
        log(f"Parte {i + 1}/{len(partes)} – {pp.tipo.upper()}")
        saidas.append(gerar(pp, rr, pasta_base, cat, log, pasta_destino=pasta))
    r = comp["resumo"]
    L = [f"# Composição AHF + SVG – {ped.cliente} – {ped.projeto or ''}", "",
         f"Funções: {A._e(A.funcoes(ped))}. Critério: {r['criterio']}.", "", "| Composição | Módulos | I (A) | Custo | Status |",
         "|---|---|---|---|---|"]
    L += [f"| {o['nome']}{' **(escolhida)**' if o['escolhida'] else ''} | {o['solucao']} | {o['I_total']} | "
          f"{(str(o['custo']['valor']) + ' ' + o['custo']['moeda']) if o['custo'] else '–'} | {o['status']} |" for o in r["opcoes"]]
    L += ["", "Partes (cada uma com memorial, desenhos, ET, consulta ao fabricante e proposta):"]
    L += [f"- {os.path.basename(s['pasta'])}" for s in saidas]
    L += ["", "Instalação: os dois leem o MESMO jogo de TCs no lado da carga; AHF ajustado só para harmônicas, SVG para reativo + "
          "desequilíbrio (manual SVG CoePower pág 137-138; Sinexcel: uma IHM de 7\" para AHF + SVG, apresentação P5 pág 12)."]
    with open(os.path.join(pasta, "RESUMO_COMPOSICAO.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(pasta, "pedido_ativo.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(tipo_filtro="ativo", **ped.to_dict()), fh, ensure_ascii=False, indent=1)
    log(f"Composição gravada em {pasta}")
    return dict(pasta=pasta, partes=saidas)


class _nada:
    """Contexto vazio (PT: documentos internos/montadora mantêm as fontes com marca)."""
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def gerar(ped, res, pasta_base, cat=None, log=print, pasta_destino=None):
    """v1.49.9: o pacote EN vai ao fabricante escolhido (ped.fabricante) – nenhum outro fabricante de filtro é citado nele."""
    from . import doc_mestre as _DM
    _DM.FAB_ALVO = str(getattr(ped, "fabricante", "") or "")
    _DM.NOMES[:] = sorted({str(x) for x in (ped.projeto, ped.cliente) if x and len(str(x)) > 2}, key=len, reverse=True)
    try:
        return _gerar(ped, res, pasta_base, cat, log, pasta_destino)
    finally:
        _DM.FAB_ALVO = ""


def _gerar(ped, res, pasta_base, cat=None, log=print, pasta_destino=None):
    """Pasta do projeto completa: memorial, desenhos (painel PDF/PNG/DXF e unifilar), ET da montadora, consulta ao fabricante,
    proposta, JSON e RESUMO. Nomes curtos (v1.37.1)."""
    import shutil
    from .pipeline import _achar_pasta_cliente, pasta_cliente
    from . import ativo as A, painel_ativo as PA, desenho_ativo as DW
    from .versao import info as _vi
    t0 = _dt.datetime.now()
    versao = _vi().get("versao", "")
    cod = A.codigo(ped, res)
    pasta_cli = pasta_destino or os.path.join(pasta_base, _achar_pasta_cliente(pasta_base, ped.cliente) if ped.cliente else pasta_cliente(""))
    pasta = os.path.join(pasta_cli, f"{cod}_{t0:%Y%m%d_%H%M}")
    k = 2
    while os.path.exists(pasta):                    # v1.40.2: mesmo código no mesmo minuto não sobrescreve o projeto anterior
        pasta = os.path.join(pasta_cli, f"{cod}_{t0:%Y%m%d_%H%M}_{k}")
        k += 1
    sub = {k: os.path.join(pasta, k) for k in ("01_Engenharia", "02_Cliente", "03_Fabricante", "04_Montadora", "05_Desenhos")}
    for p in sub.values():
        os.makedirs(p, exist_ok=True)
    arqs = {}
    # v1.49.8 (auditoria): o estudo ATP roda ANTES dos documentos – unifilar, esquema, lista, mestre e e-mail usam a mesma
    # divisão de módulos (necessários + reserva) que o estudo (antes o unifilar dizia 6 + 2 e o ATP 7 + 1)
    try:
        arqs.update(estudo_alta_frequencia(ped, res, cod, sub["01_Engenharia"], t0, log))
    except Exception as ex:
        import traceback
        log(f"   (estudo de alta frequência no ATP não feito: {type(ex).__name__}: {ex})")
        log(traceback.format_exc()[-600:])
    _sg, _esc = (res.get("estudo_hf") or {}).get("sugestao"), res.get("escolha")
    if _sg and _esc and int(_esc.get("n_necessario") or 0) < _sg["n_lig"] <= int(_esc["n"]):
        log(f"   Módulos necessários: {_esc.get('n_necessario')} (espectro) → {_sg['n_lig']} (ATP, caso {_sg['caso']}) – "
            f"reserva {int(_esc['n']) - _sg['n_lig']}")
        _esc["n_necessario"], _esc["n_reserva"] = _sg["n_lig"], int(_esc["n"]) - _sg["n_lig"]
        _esc["fonte_n_necessario"] = f"estudo ATP caso {_sg['caso']} ({_sg['I']:.0f} A)"
    if _sg and _esc:   # v1.54.0 (banca H3): leitura dos módulos com a margem (a plataforma declara uma e mostra a outra)
        _esc["leitura_modulos"], _esc["leitura_alt"] = _sg.get("leitura"), _sg.get("leitura_alt")
        _esc["I_margem_atp"] = _sg.get("I_margem")
    pn = PA.projetar(ped, res) if res.get("escolha") else None
    res["painel"] = pn
    if pn:                                          # v1.41.0: ar-condicionado/ventilação com as perdas reais do painel
        from . import ativo_operacao as OP
        OP.atualizar(ped, res, pn)
    try:                                            # v1.40.0: comparação com todos os fabricantes do catálogo
        comp = A.comparar(ped)
        arqs["comparacao"] = planilha_comparacao(ped, comp, os.path.join(sub["01_Engenharia"], f"Comparacao_Fabricantes_{cod}.xlsx"))
    except Exception as ex:
        comp = []
        log(f"   (comparação entre fabricantes não gerada: {type(ex).__name__}: {ex})")
    res["comparacao"] = comp
    if pn and res.get("escolha"):                   # v1.46.0: memória de cálculo elétrica (fonte única do esquema)
        try:
            from . import ativo_eletrico as AE
            res["eletrico"] = AE.calcular(ped, res, pn)
        except Exception as ex:
            log(f"   (cálculos elétricos não feitos: {type(ex).__name__}: {ex})")
        try:                                        # v1.54.0 (banca H11/H15): painel usa a barra e o cabo escolhidos pelo cálculo
            PA.sincronizar_calculo(pn, res)
        except Exception as ex:                     # noqa: BLE001
            log(f"   (barra/cabo do cálculo não sincronizados no painel: {type(ex).__name__}: {ex})")
    fig = figura_espectro(res, os.path.join(sub["01_Engenharia"], "Espectro_antes_depois.png"))
    arqs["memorial"] = memorial(ped, res, os.path.join(sub["01_Engenharia"], f"Memorial_{cod}.docx"), fig, cat, pn)
    log("1/4 Memorial de cálculo")
    if pn:
        _pr, _pp = ped, pn                          # v1.52.0 (REQ-ATV-030): locais sem a marca do módulo
        ped, res_r, pn, cat_r = None, res, None, cat
        ped, res, pn, cat, _tx = _sem_marca(_pr, res_r, _pp, cat_r)
        from . import doc_mestre as _DMv
        _ctx_pt = _DMv.traduzindo("pt")             # v1.53.1 (auditoria RFQ, achado 24): desenhos/PDFs locais em PT com vírgula decimal
        _ctx_pt.__enter__()
        try:
            arqs["painel_pdf"] = DW.vistas_painel(pn, ped, res, cod, os.path.join(sub["05_Desenhos"], f"Painel_{cod}.pdf"),
                                                  os.path.join(sub["05_Desenhos"], f"Painel_{cod}.png"), versao)
            arqs["painel_png"] = os.path.join(sub["05_Desenhos"], f"Painel_{cod}.png")
            try:
                arqs["painel_dxf"] = DW.dxf_painel(pn, ped, cod, os.path.join(sub["05_Desenhos"], f"Painel_{cod}.dxf"))
            except Exception as ex:
                log(f"   (DXF do painel não gerado: {type(ex).__name__}: {ex})")
            arqs["unifilar_pdf"] = DW.unifilar(ped, res, pn, cod, os.path.join(sub["05_Desenhos"], f"Unifilar_{cod}.pdf"),
                                               os.path.join(sub["05_Desenhos"], f"Unifilar_{cod}.png"), versao)
            arqs["unifilar_png"] = os.path.join(sub["05_Desenhos"], f"Unifilar_{cod}.png")
            if pn.get("tipo") == "rack":                 # v1.45.0: painel 3D/2D detalhado (mesmo motor do banco)
                try:
                    from . import painel3d_ativo as P3A
                    g3 = P3A.gerar(ped, res, pn, os.path.join(sub["05_Desenhos"], "Painel_3D"), cod, f"FSEN v{versao}", log=log)
                    arqs["painel3d_pdf"] = g3["pdf"]
                    if g3.get("d2"):
                        arqs["painel2d_pdf"], arqs["painel2d_dxf"] = g3["d2"].get("pdf"), g3["d2"].get("dxf")
                    pn["verificacoes_3d"] = g3["verificacoes"]
                    pn["faltam_3d"] = g3["faltam"]
                except Exception as ex:
                    import traceback
                    log(f"   (painel 3D não gerado: {type(ex).__name__}: {ex})\n{traceback.format_exc().strip().splitlines()[-3]}")
            log(f"2/4 Desenhos: painel {pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm e unifilar")
        except Exception as ex:
            import traceback
            log(f"   (desenhos não gerados: {type(ex).__name__}: {ex})\n{traceback.format_exc().strip().splitlines()[-3]}")
        if pn.get("tipo") == "rack":                 # v1.46.0: esquema de força, comando e medição (mesmo motor do banco)
            try:
                from .eplan import ativo_qet as AQ
                ge = AQ.gerar(ped, res, pn, os.path.join(sub["05_Desenhos"], "Esquema_Eletrico"), cod, f"FSEN v{versao}", log=log)
                arqs.update(esquema_pdf=ge["pdf"], esquema_dxf=ge["dxf"], esquema_qet=ge["qet"], esquema_xlsx=ge["xlsx"],
                            etiquetas_xlsx=ge["etq_xlsx"], etiquetas_pdf=ge.get("etq_pdf"))
            except Exception as ex:
                import traceback
                log(f"   (esquema elétrico não gerado: {type(ex).__name__}: {ex})\n{traceback.format_exc().strip().splitlines()[-3]}")
        arqs["et_painel"], arqs["lista_painel"] = et_painel(ped, res, pn, sub["04_Montadora"], cod, cat)
        anx = [arqs["et_painel"], arqs["lista_painel"]]
        for k in ("painel_pdf", "painel_dxf", "unifilar_pdf", "painel3d_pdf", "painel2d_pdf", "painel2d_dxf", "esquema_pdf",
                  "esquema_dxf", "esquema_qet", "esquema_xlsx", "etiquetas_xlsx"):
            if arqs.get(k):
                shutil.copy(arqs[k], sub["04_Montadora"])
                anx.append(arqs[k])
        if pn.get("tipo") == "rack":                 # v1.50.0 (REQ-ATV-023): RFQ da montadora no padrão RTM-QEE
            try:
                from . import rfq_montadora as RM
                _an = [(t_, arqs.get(k_)) for k_, t_ in (("unifilar_pdf", "Unifilar"), ("painel_pdf", "Painel – vistas e arranjo"),
                                                         ("painel2d_pdf", "Painel – montagem 2D cotada"), ("painel3d_pdf", "Painel – vistas 3D"),
                                                         ("esquema_pdf", "Esquema elétrico"), ("etiquetas_pdf", "Etiquetas de identificação"))
                       if arqs.get(k_)]
                arqs["rfq_montadora"] = RM.gerar(ped, res, pn, sub["04_Montadora"], cod, versao, _an, log)
                try:                                # v1.53.2 (REQ-PNL-035): projeto executivo de montagem (mesmo modelo do 3D e do esquema)
                    from . import executivo_ativo as EXA
                    _ax = [(t_, f_) for t_, f_ in _an if t_ != "Unifilar"]
                    gx = EXA.gerar(ped, res, pn, sub["04_Montadora"], cod, versao, _ax, log)
                    arqs["executivo_pdf"], arqs["executivo_xlsx"] = gx["pdf"], gx["xlsx"]
                except Exception as ex:             # noqa: BLE001
                    import traceback
                    log(f"   (projeto executivo não gerado: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-800:]}")
            except Exception as ex:                 # noqa: BLE001
                import traceback
                log(f"   (RFQ da montadora não gerado: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-800:]}")
            try:                                    # v1.50.0 (REQ-ATV-024): RFQ da instalação no local (pasta 07_Instalacao)
                from . import rfq_instalacao as RI
                _pi = os.path.join(pasta, "07_Instalacao")
                os.makedirs(_pi, exist_ok=True)
                _ai = [(t_, f_) for t_, f_ in _an if t_ in ("Unifilar", "Painel – vistas e arranjo")]
                arqs["rfq_instalacao"] = RI.gerar(ped, res, pn, _pi, cod, versao, _ai, log)
            except Exception as ex:                 # noqa: BLE001
                import traceback
                log(f"   (RFQ da instalação não gerado: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-800:]}")
        if arqs.get("rfq_montadora"):                # v1.53.1 (achado 16): o e-mail anexa o RFQ da montadora
            anx = [arqs["rfq_montadora"]] + [arqs[k_] for k_ in ("executivo_pdf", "executivo_xlsx") if arqs.get(k_)] + anx
        with open(os.path.join(sub["04_Montadora"], "Email_Montadora.txt"), "w", encoding="utf-8") as fh:
            fh.write((getattr(ped, "_tx_marca", None) or (lambda x_: x_))(_email_montadora(ped, res, pn, cod, anx)))
        _ctx_pt.__exit__(None, None, None)
        for _k, _v in pn.items():                   # o que os desenhos acrescentaram ao painel volta ao real
            if _k not in _pp:
                _pp[_k] = _v
        for _k, _v in res.items():
            if _k not in res_r:
                res_r[_k] = _v
        ped, res, pn, cat = _pr, res_r, _pp, cat_r
        res["painel"] = pn
        arqs["email_fabricante"] = consulta_fabricante(ped, res, pn, sub["03_Fabricante"], cod, cat)
        for k in ("painel_pdf", "unifilar_pdf"):
            if arqs.get(k):
                shutil.copy(arqs[k], sub["03_Fabricante"])
        log("3/4 ET e lista da montadora, consulta ao fabricante")
        arqs["proposta"] = proposta(ped, res, pn, sub["02_Cliente"], cod, cat, fig)
        for k in ("unifilar_pdf", "painel_pdf"):
            if arqs.get(k):
                shutil.copy(arqs[k], sub["02_Cliente"])
        log("4/4 Proposta ao cliente")
        if arqs.get("estudo_hf_en"):                # v1.49.8: o ATP já rodou no início (mesma divisão de módulos em tudo)
            shutil.copy(arqs["estudo_hf_en"], sub["03_Fabricante"])
        # v1.47.0: DOCUMENTO MESTRE em inglês (fabricantes no exterior) e em português (montadora/cliente), mesmos dados,
        # com o resumo do unifilar do cliente, medições, folha de dados do fabricante, cálculos, painel, anexos e pontos de espera
        from . import doc_mestre as DM
        for lg in ("en", "pt"):
            try:
                with DM.neutralizando(lg), DM.traduzindo("pt_par" if lg == "pt" else "-"):   # v1.53.1: PT com vírgula decimal
                    arqs[f"mestre_{lg}"] = DM.gerar(ped, res, pn, pasta, cod, arqs, versao, lang=lg, log=log)
            except Exception as ex:
                import traceback
                log(f"   (documento mestre {lg} não gerado: {type(ex).__name__}: {ex})")
                log(traceback.format_exc()[-800:])
        pend = DM.nao_traduzidos()
        if pend:                                     # conferência: texto que ficou em português na versão EN
            arq_p = os.path.join(pasta, "textos_sem_traducao_EN.txt")      # v1.49.8: conferência interna – fica na raiz
            os.makedirs(os.path.dirname(arq_p), exist_ok=True)
            with open(arq_p, "w", encoding="utf-8") as fh:
                fh.write("\n".join(pend))
            log(f"   ⚠ versão EN: {len(pend)} texto(s) sem tradução revisada – ver {os.path.basename(arq_p)} e dados/traducao_en.json")
        try:                                        # v1.46.1: DWG (AutoCAD) de cada DXF pelo ODA File Converter gratuito
            from . import dwg as DWG
            arqs["dwg"] = DWG.converter_pasta(pasta, log)
        except Exception as ex:
            log(f"   (DWG não gerado: {type(ex).__name__}: {ex})")
    with open(os.path.join(pasta, "pedido_ativo.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(tipo_filtro=ped.tipo, **ped.to_dict()), fh, ensure_ascii=False, indent=1)
    with open(os.path.join(sub["01_Engenharia"], "resultado_ativo.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    with open(os.path.join(pasta, "RESUMO.md"), "w", encoding="utf-8") as fh:
        fh.write(__import__("fsen.doc_mestre", fromlist=["virgula_txt"]).virgula_txt(resumo_md(ped, res, pn, cod)))
    try:                                            # v1.40.3: relatório consolidado (tudo num PDF só), como nos outros tipos
        from . import consolidado as CONS
        arqs["consolidado"] = CONS.gerar(pasta, cod, f"{titulo(ped)} – {ped.tensao_v:g} V {ped.freq_hz:g} Hz",
                                         f"FSEN v{versao}", cliente=ped.cliente, projeto=ped.projeto or "",
                                         tipo=titulo(ped), leitura=_leitura_consolidado(ped, res, pn),
                                         extras=_extras_consolidado(ped, res, pn), log=log,
                                         excluir=lambda a: _eh_en(os.path.relpath(a, pasta)))   # v1.49.8: sem nada em inglês
    except Exception as ex:
        log(f"   (relatório consolidado não gerado: {type(ex).__name__}: {ex})")
    try:                                            # v1.48.0: arquivos em inglês e em português em pastas separadas
        arqs = separar_idiomas(pasta, arqs, log)
    except Exception as ex:
        log(f"   (separação EN/PT não feita: {type(ex).__name__}: {ex})")
    from . import pacote_fabricante as PF                # v1.49.9: PDF único ao fabricante (revisão + orçamento), EN e PT
    for lg in ("en", "pt"):
        try:
            arqs[f"pacote_fabricante_{lg}"] = PF.gerar(pasta, cod, ped, f"v{versao}", log, lang=lg, res=res)
        except Exception as ex:
            log(f"   (PDF único ao fabricante {lg} não gerado: {type(ex).__name__}: {ex})")
    log(f"Projeto gravado em {pasta} ({(_dt.datetime.now() - t0).total_seconds():.0f} s)")
    return dict(pasta=pasta, memorial=arqs["memorial"], figura=fig, arquivos=arqs, painel=pn, codigo=cod)


def estudo_alta_frequencia(ped, res, cod, pasta_eng, t0, log=print):
    """v1.48.0 – roda o estudo ATP (fsen/atp_ativo.py) quando há inversores e filtro ativo de harmônicas; relatórios PT e EN."""
    from . import atp_ativo as HF, ativo_catalogo as AC
    modo = str(getattr(ped, "estudo_hf", "auto") or "auto")
    vfd = [c for c in (ped.cargas or []) if "vfd" in str(c.get("tipo", ""))]
    if modo == "nao" or str(ped.tipo) not in ("ahf", "svg") or not res.get("escolha"):    # v1.53.0: SVG também
        return {}
    from .ativo_medicao import usa_medicao
    if not vfd and not HF.modelo_carga(ped, usa_medicao(ped))["med"]:     # v1.49.7: carga medida (cargas mistas) também roda
        log("   (estudo de alta frequência: sem inversores nas cargas nem carga medida por ordem – não se aplica)")
        return {}
    if not HF.achar_tpbig():
        log("   ⚠ estudo de alta frequência: ATP (tpbig.exe) não encontrado neste PC – estudo não feito")
        return {}
    log("   Estudo ATP de alta frequência (AHF × inversores × trafo) – cerca de 15 min…")
    cat_fab = AC.carregar().get(ped.fabricante) or {}
    trab = os.path.join(r"C:\ATP\work\fsen_hf", f"{cod}_{t0:%Y%m%d_%H%M%S}")
    est = HF.estudo(ped, res, trab, cat_fab, log)
    if not est.get("ok"):
        log(f"   (estudo de alta frequência não feito: {est.get('msg')})")
        return {}
    pasta_hf = os.path.join(pasta_eng, "Estudo_ATP_Alta_Frequencia")
    from .versao import info as _vi
    out = {}
    for lg in ("pt", "en"):
        from .doc_mestre import neutralizando as _neu, traduzindo as _trz
        with _neu(lg), _trz("pt_par" if lg == "pt" else "-"):   # v1.50.0: só o fabricante citado; v1.53.1: PT com vírgula decimal
            r_ = HF.relatorio(est, ped, cod, pasta_hf, f"FSEN v{_vi().get('versao', '')}", lg, log)
        out[f"estudo_hf_{lg}"] = r_["pdf"]
    import shutil
    pasta_atp = os.path.join(pasta_hf, "ATP_decks")
    os.makedirs(pasta_atp, exist_ok=True)
    for c in est["casos"]:
        for a_ in c["decks"]:
            shutil.copy(a_, pasta_atp)
    from . import motores as _MT                         # v1.64.0 (REQ-SIM-052): selo da conferência entre motores, se este mesmo
    for c in est["casos"]:                               # caso (deck idêntico) já foi conferido nos cinco motores
        _q = _MT.conferencia_registrada(c["decks"][-1]) if c.get("decks") else None
        if _q:
            _MT.gravar(os.path.dirname(pasta_eng), _q)
            log(f"   Conferência entre motores registrada para o caso {c.get('id', '')}: {_q['situacao']}")
            break
    from .atpdraw_pacote import montar as _mp            # v1.64.0: rede do ATPDraw pronta para abrir, rodar e comparar, com a referência
    for c in est["casos"]:
        for d_ in dict.fromkeys((c["decks"][0], next((x for x in c["decks"] if c.get("atpdraw") and x[:-4] + "_ATPDraw.xml" == c["atpdraw"][-1]), c["decks"][-1]))):
            _r = _mp(d_, os.path.join(pasta_eng, "ATPDraw"), log=lambda *_: None)[0]
            if not _r["ok"]:
                log(f"   (rede do ATPDraw {os.path.basename(d_)} não gerada: {_r['erro']})")
    res["estudo_hf"] = dict(
        conclusoes_pt=HF.conclusoes(est, "pt"), conclusoes_en=HF.conclusoes(est, "en"),
        premissas=est["base"]["premissas"], pasta_atp=trab,
        casos=[dict(id=c["id"], nome=c["nome"], nome_en=c["nome_en"], I_necessaria=c["I_nec"], I_ativa=c["cap"],
                    limite=c["lim"], sem=c["sem"], com=c["com"]) for c in est["casos"]],
        sugestao=HF.sugestao(est))
    if (est.get("base") or {}).get("sem_medicao"):      # v1.64.0 (REQ-SIM-044): premissas com faixa, resultado em faixa e dados a pedir
        from . import sem_medicao as _SM
        res["estudo_hf"]["sem_medicao"] = _SM.resumo(est["casos"], usa_medicao=False)
    try:                                                # v1.49.4: condição térmica da sala para a proposta
        rt_ = HF.regime_termico(est)
        if rt_.get("cenarios"):
            res["estudo_hf"]["termico"] = {k: rt_[k] for k in ("I_proj", "carga_proj", "T_ar_max_proj", "T_ar_max", "T_ext", "dT_painel",
                                                               "n_sim", "cenarios")}
            res["estudo_hf"]["termico"]["T_lim"] = rt_["d"]["T_lim"]
            an_ = rt_.get("anual") or {}
            if an_.get("principal"):                     # v1.50.0 (REQ-ATV-020): resumo do ano típico para proposta e RFQ
                from . import clima_sala as _CS
                res["estudo_hf"]["termico"]["anual"] = dict(principal=_CS.resumo(an_["principal"]), variantes=an_["variantes"],
                                                            stat=an_.get("stat") or {}, clima=an_["clima"])
    except Exception as ex:                             # noqa: BLE001
        log(f"   (resumo térmico não gerado: {type(ex).__name__}: {ex})")
    sg = res["estudo_hf"]["sugestao"]
    if sg:
        log(f"   Módulos – sugestão do ATP (pior caso {sg['caso']}, {sg['I']:.0f} A): {sg['n_lig']} ligados + {sg['n_res']} reserva; "
            f"escolha: {sg['n_tot']} instalados, {sg['n_sim']} ligados, {sg['n_desl']} desligados – "
            + ("atende" if sg["atende"] else "NÃO atende") + (" (também com 1 em falha)" if sg["falha"] else ""))
    return out


def _eh_en(rel):
    """v1.49.8: arquivo da versão em inglês (pasta EN ou nome terminado em _EN)."""
    partes = os.path.normpath(rel).split(os.sep)
    return "EN" in partes[:-1] or os.path.splitext(partes[-1])[0].upper().endswith("_EN")


# v1.49.8: nomes em inglês no pacote EN (pastas e arquivos) – o pacote EN não leva nada em português
NOMES_EN = {"05_Desenhos": "05_Drawings", "01_Engenharia": "01_Engineering", "03_Fabricante": "03_Manufacturer",
            "Estudo_ATP_Alta_Frequencia": "ATP_High_Frequency_Study", "vistas": "views"}
ARQ_EN = [("Esquema_Eletrico_", "Electrical_Schematic_"), ("Etiquetas_", "Labels_"), ("esquema_folha_", "schematic_sheet_"),
          ("Painel_2D_Montagem_", "Panel_2D_Assembly_"), ("Painel_3D_", "Panel_3D_"), ("Painel3D_", "Panel3D_"),
          ("_placa_", "_plate_"), ("_aberto_", "_open_"), ("_fechado_", "_closed_"), ("_estrutura_", "_frame_"),
          ("_frontal_", "_front_"), ("_traseira_", "_rear_"), ("_lateral_", "_side_"), ("ATP_ondas_", "ATP_waveforms_"),
          ("ATP_impedancia", "ATP_impedance"), ("ATP_alta_freq_", "ATP_high_freq_"), ("ATP_harmonicas_", "ATP_harmonics_"),
          ("ATP_espectro_", "ATP_spectrum_"), ("ATP_termico", "ATP_thermal"), ("Unifilar_cliente", "Customer_single_line"),
          ("Espectro_documento_mestre", "Spectrum_master_document"), ("_f_", "_F_"), ("_t_", "_R_")]
# listas da montadora (brasileira) e editáveis: só no pacote PT
SO_PT_EN = (r"^Lista_.*\.xlsx$", r"^textos_sem_traducao", r"\.(qet|dxf|dwg|xlsx)$")   # editáveis: montadora (PT)


def _nome_en(f):
    import re as _re
    for a, b in ARQ_EN:
        if a in ("_f_", "_t_"):
            if _re.match(r"^Panel3D_", f):
                f = _re.sub(r"^(Panel3D_[a-z]+)_(f|t)_", lambda m: m.group(1) + ("_front_" if m.group(2) == "f" else "_back_"), f)   # v1.49.8: qualquer código
            continue
        f = f.replace(a, b)
    return f


def separar_idiomas(pasta, arqs, log=print):
    """v1.48.0 – separa a pasta do projeto: EN_English (documento mestre, desenhos e estudos em inglês) e PT_Portugues
    (todo o resto, em português). Ficam na raiz só RESUMO.md e pedido_ativo.json. Devolve arqs com os caminhos novos."""
    import shutil
    en_dir, pt_dir = os.path.join(pasta, "EN_English"), os.path.join(pasta, "PT_Portugues")
    import re as _re
    nomes_en = NOMES_EN
    mapa, descarte = {}, []
    for raiz, dirs, fs in os.walk(pasta):
        rel = os.path.relpath(raiz, pasta)
        if rel.split(os.sep)[0] in ("EN_English", "PT_Portugues"):
            continue
        for f in fs:
            if rel == "." and f in ("RESUMO.md", "pedido_ativo.json", "textos_sem_traducao_EN.txt"):
                continue
            partes = [] if rel == "." else rel.split(os.sep)
            ehen = "EN" in partes or os.path.splitext(f)[0].upper().endswith("_EN")
            if ehen:
                if any(_re.search(p, f) for p in SO_PT_EN):          # v1.49.8: cópia em português – fica só no PT
                    descarte.append(os.path.join(raiz, f))
                    continue
                partes = [nomes_en.get(x, x) for x in partes if x != "EN"]
                dest = os.path.join(en_dir, *partes, _nome_en(f))
            else:
                dest = os.path.join(pt_dir, *partes, f)
            mapa[os.path.normcase(os.path.abspath(os.path.join(raiz, f)))] = dest
    for orig, dest in mapa.items():
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.move(orig, dest)
    for a in descarte:                                 # gerados agora pela própria plataforma (o PT tem o original)
        try:
            os.remove(a)
        except OSError:
            pass
    for raiz, dirs, fs in sorted(os.walk(pasta), key=lambda x: -len(x[0])):      # remove só as pastas que ficaram vazias
        if raiz != pasta and not os.listdir(raiz) and os.path.relpath(raiz, pasta).split(os.sep)[0] not in ("EN_English", "PT_Portugues"):
            os.rmdir(raiz)

    def novo(v):
        if isinstance(v, str):
            return mapa.get(os.path.normcase(os.path.abspath(v)), v)
        if isinstance(v, list):
            return [novo(x) for x in v]
        if isinstance(v, dict):
            return {k: novo(x) for k, x in v.items()}
        return v
    n_en = sum(1 for d in mapa.values() if d.startswith(en_dir))
    log(f"   Arquivos separados por idioma: EN_English ({n_en}) e PT_Portugues ({len(mapa) - n_en})")
    return {k: novo(v) for k, v in arqs.items()}


def projeto_executivo(ped, res, pn, pasta, cod, arqs, versao, log=print):
    """PDF único na ordem de um projeto executivo: capa/índice + memorial (PDF) + esquema elétrico + unifilar + painel 2D cotado
    + painel 3D + vistas. O memorial em .docx vira PDF pelo Word (ou LibreOffice); se não der, segue sem ele."""
    from pypdf import PdfReader, PdfWriter
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    ordem = [("Memorial de cálculo (inclui a memória de cálculo elétrica)", None),
             ("Esquema elétrico – força, comando, medição, comunicação, bornes, cabos e peças", arqs.get("esquema_pdf")),
             ("Diagrama unifilar", arqs.get("unifilar_pdf")),
             ("Painel – montagem 2D cotada", arqs.get("painel2d_pdf")),
             ("Painel – 3D detalhado", arqs.get("painel3d_pdf")),
             ("Painel – vistas e arranjo", arqs.get("painel_pdf"))]
    try:
        from .relatorio_final import _pdf as _docx_pdf
        mem = _docx_pdf(arqs["memorial"], log)
    except Exception:
        mem = None
    ordem[0] = (ordem[0][0], mem)
    partes = [(t, a) for t, a in ordem if a and os.path.exists(a)]
    saida = os.path.join(pasta, f"Projeto_Executivo_{cod}.pdf")
    capa = saida + ".capa.pdf"
    c = canvas.Canvas(capa, pagesize=A4)
    W, H = A4
    try:
        from .marca import LOGO as _LOGO
        c.drawImage(_LOGO, 40, H - 110, width=180, height=60, preserveAspectRatio=True, mask="auto")
    except Exception:
        pass
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, H - 170, "PROJETO EXECUTIVO")
    c.setFont("Helvetica", 12)
    for k, t in enumerate([titulo(ped) + f" – {cod}", f"Cliente: {ped.cliente or '–'}   Local: {ped.projeto or '–'}",
                           f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz · ambiente {ped.amb_c:g} °C · altitude {ped.altitude_m:g} m",
                           f"Gerado por FSEN v{versao} – Electric Service em {_dt.datetime.now():%d/%m/%Y %H:%M}"]):
        c.drawString(40, H - 200 - 18 * k, t.replace("–", "-"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, H - 300, "Conteúdo")
    pag = 2
    linhas = []
    for t, a in partes:
        n = len(PdfReader(a).pages)
        linhas.append((t, pag, n))
        pag += n
    c.setFont("Helvetica", 10)
    for k, (t, p, n) in enumerate(linhas):
        c.drawString(50, H - 322 - 16 * k, t.replace("–", "-"))
        c.drawRightString(W - 40, H - 322 - 16 * k, f"pág. {p} ({n} pág.)")
    st = (res.get("eletrico") or {}).get("status", "–")
    c.drawString(40, 90, f"Status da memória de cálculo elétrica: {st}. Arquivos editáveis na pasta do projeto: .qet (QElectroTech), "
                         ".dxf (EPLAN/AutoCAD), .xlsx")
    c.drawString(40, 74, "(listas de material, bornes, cabos e etiquetas), .docx (memorial, ET).")
    c.save()
    w = PdfWriter()
    for a in [capa] + [a for _, a in partes]:
        for p in PdfReader(a).pages:
            w.add_page(p)
    with open(saida, "wb") as fh:
        w.write(fh)
    os.remove(capa)
    log(f"   Projeto executivo: {saida} ({pag - 1} páginas)")
    return saida


def _leitura_consolidado(ped, res, pn):
    """Seção 'Como o projeto foi decidido' do consolidado: critério, premissas/lacunas e origem dos números."""
    from . import ativo as A
    cg, rd, nec, esc = res["carga"], res["rede"], res["necessidade"], res.get("escolha") or {}
    od = ped.origem_dados or {}
    just = [f"Carga: P {cg['P_kw']:.0f} kW, Q {cg['Q_kvar']:.0f} kvar, I1 {cg['I1']:.0f} A, harmônicas {cg['Ih']:.0f} A "
            f"(THDi {cg['thdi']:.0f} %).",
            f"Rede: trafo {ped.trafo_txt} / Z {ped.trafo_z_pct:g} % → Isc {rd['Isc_a'] / 1000:.1f} kA; Isc/IL {nec['isc_il']:.0f} → "
            f"limite TDD {nec['tdd_lim']:g} % (IEEE 519)." + (f" Alvo THDi adotado {ped.thdi_alvo_pct:g} %." if ped.thdi_alvo_pct else ""),
            f"Corrente de compensação I = √(I_harm² + I_q² + I_deseq²) = √({nec['I_harm']:.0f}² + {nec['I_q']:.0f}² + {nec['I_d']:.0f}²) "
            f"= {nec['I_req']:.0f} A (I_q para FP {ped.fp_alvo:g}: {nec['Q_comp']:.0f} kvar) × margem {ped.margem:g} = {nec['I_proj']:.0f} A.",
            f"Fabricante {ped.fabricante} (padrão Electric = {A.FABRICANTE_PADRAO}); "
            + (f"escolhido {esc['n']} × {esc['modulo']['modelo']} = {esc['I_total']:.0f} A, montagem {esc.get('montagem', ped.montagem)} – "
               "menor combinação do catálogo que atende, preferindo o que cabe na profundidade do painel." if esc.get("n") else
               "nenhum módulo do catálogo atende.")]
    lac = []
    if ped.modo_carga == "estimativa":
        lac.append("Cargas por ESTIMATIVA (tipo de carga e fator de uso → espectro típico) – confirmar com medição de QEE no ponto.")
    for k, v in od.items():
        lac.append(f"{k}: {v}")
    lac += [f"{c['item']}: {c['valor']} – {c['limite']}" for c in res["conferencias"] + ((pn or {}).get("verificacoes") or [])
            if c["resultado"] in ("ATENÇÃO", "REPROVADO")]
    evid = [f"Catálogo {res['catalogo'].get('fabricante')} revisão {res['catalogo'].get('revisao')} ({res['catalogo'].get('origem')})"
            + (f" – módulo: {esc['modulo'].get('fonte')}" if esc.get("modulo", {}).get("fonte") else ""),
            "Normas: IEEE 519-2022 (TDD por Isc/IL), IEC 61000-3-6, PRODIST Módulo 8 (THDv ≤ 8 % até 1 kV).",
            "Cargas: " + "; ".join(f"{c.get('qtd', 1)} × {c.get('kw')} kW {c.get('tipo')} (fu {c.get('fu', 1)})" for c in ped.cargas)
            if ped.cargas else f"Medição: P {ped.p_kw:g} kW, FP {ped.fp_atual:g}, harmônicas {ped.harm_a}"]
    return dict(fonte=od.get("fonte", "dados digitados na tela SVG/AHF"), justificativa=just, lacunas=lac, evidencias=evid)


def _extras_consolidado(ped, res, pn):
    out = []
    if pn:
        d, t = pn["dim_mm"], pn["termica"]
        g, b = pn["protecao"].get("geral") or {}, pn["protecao"].get("barramento") or {}
        g, b = (g if isinstance(g, dict) else {"tipo": str(g)}), (b if isinstance(b, dict) else {"barra": str(b)})
        out.append(("Painel do SVG/AHF", [
            f"Dimensões {d['largura']:.0f} × {d['altura']:.0f} × {d['profundidade']:.0f} mm (L × A × P), ≈ {pn['peso_kg']} kg, "
            f"{len(pn.get('colunas') or [])} coluna(s).",
            f"Proteção geral: {g.get('tipo', '')} {g.get('In', '–')} A, Icu {g.get('Icu_ka', '–')} kA (corrente de cálculo "
            f"{g.get('I_calc', 0):.0f} A); barramento {b.get('barra', '–')} mm, {b.get('I_adm', '–')} A, Icw {b.get('Icw_ka', '–')} kA.",
            f"Perdas {t['perdas_w']['total'] / 1000:.1f} kW; ventilação "
            f"{'exaustores no teto' if ped.exaustao == 'teto' else 'ar frente → trás (portas perfuradas)'}.",
        ] + [f"[{c['resultado']}] {c['item']}: {c['valor']} ({c['limite']})" for c in pn.get("verificacoes") or []]))
    comp = res.get("comparacao") or []
    if comp:
        out.append(("Comparação entre fabricantes", [
            f"{l['fabricante']}{' (padrão)' if l.get('padrao') else ' (principal)' if l.get('principal') else ''}: {l['solucao']}"
            + (f" – {l['montagem']}, {l['I_total']:.0f} A, painel {l['painel']}, perdas {l['perdas_kw']} kW" if l.get("montagem") else "")
            + f" – {l['status']}" for l in comp]))
    return out


def resumo_md(ped, res, pn, cod):
    esc, nec = res["escolha"], res["necessidade"]
    L = [f"# {titulo(ped)} – {cod}", "", f"Cliente: {ped.cliente or '–'} – {ped.projeto or ''}", ""]
    el = [dict(item=f"{i['grupo']}: {i['grandeza']}", valor=i["valor"], limite=i["criterio"], resultado=i["status"])
          for i in (res.get("eletrico") or {}).get("itens", [])]
    rep = [c for c in res["conferencias"] + (pn["verificacoes"] if pn else []) + el if c["resultado"] == "REPROVADO"]
    at = [c for c in res["conferencias"] + (pn["verificacoes"] if pn else []) + el if c["resultado"] == "ATENÇÃO"]
    L.append(f"**Status geral: {'REPROVADO' if rep else 'ATENÇÃO' if at else 'OK'}** – {len(rep)} reprovado(s), {len(at)} atenção")
    L += ["", f"- Necessário {nec['I_req']:.0f} A × margem {ped.margem:g} = {nec['I_proj']:.0f} A"]
    if esc:
        L.append(f"- Escolhido {esc['n']} × {esc['modulo']['modelo']} = {esc['I_total']:.0f} A / {esc['kvar_total']:.0f} kvar")
    if pn:
        L.append(f"- Painel {pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm, "
                 f"perdas {pn['termica']['perdas_w']['total'] / 1000:.1f} kW, ≈ {pn['peso_kg']} kg")
    L += ["", "| Item | Valor | Limite | Resultado |", "|---|---|---|---|"]
    for c in res["conferencias"] + (pn["verificacoes"] if pn else []):
        L.append(f"| {c['item']} | {c['valor']} | {c['limite']} | {c['resultado']} |".replace("\n", " "))
    if el:
        L += ["", "## Memória de cálculo elétrica", "", "| Item | Valor | Critério | Resultado |", "|---|---|---|---|"]
        L += [f"| {c['item']} | {c['valor']} | {c['limite']} | {c['resultado']} |".replace("\n", " ") for c in el]
    return "\n".join(L) + "\n"
