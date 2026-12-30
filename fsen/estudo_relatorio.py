"""Relatório do estudo de rede (DOCX, PT) gerado do caso (v1.62.0).

Tudo vem do caso e dos resultados das simulações: nenhum número é digitado aqui. Valor sem fonte aparece como PREMISSA.
"""
from __future__ import annotations

import datetime as dt
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from . import casos_campo as CC

FASES = "ABC"


def _n(v, d=2):
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "sim" if v else "não"
    if isinstance(v, (int, float)):
        s = f"{v:.{d}f}" if isinstance(v, float) and v != int(v) else f"{int(v)}"
        return s.replace(".", ",")
    return str(v)


def _tab(doc, cab, linhas, larg=None):
    t = doc.add_table(rows=1, cols=len(cab))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(cab):
        t.rows[0].cells[i].text = str(h)
    for l in linhas:
        cs = t.add_row().cells
        for i, v in enumerate(l):
            cs[i].text = v if isinstance(v, str) else _n(v)
    for r in t.rows:
        for c in r.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(8.5)
    doc.add_paragraph()
    return t


def gerar(caso, resultados=None, pasta=".", nome_arquivo=None, autor="Electric Consultoria e Serviços"):
    """resultados: {rótulo: dict(n_drv, fases={A: {THDv, V5, I5, THDi, V1, I1}})} das simulações; se faltar, usa caso['resultados'].
    Devolve o caminho do DOCX."""
    res = resultados or {}
    if not res:
        for rot, r in (caso.get("resultados") or {}).items():
            res[rot] = dict(n_drv=r.get("n_drv"), fases={k: dict(THDv=v) for k, v in (r.get("THDv_pct") or {}).items()})
    meta = float((caso.get("meta") or {}).get("THDv_pct", 5.0))
    fontes = caso.get("fontes_campos") or {}
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)
    h = doc.add_heading("Estudo de distorção harmônica e alternativas de filtragem", 0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(f"{caso.get('nome', '')}\n{autor} – {dt.date.today().strftime('%d/%m/%Y')}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("1 Objetivo", 1)
    doc.add_paragraph(f"Avaliar a distorção harmônica de tensão na barra de {_n(caso['rede'].get('V'), 0)} V e comparar alternativas de "
                      f"filtragem contra a meta de DTT de {_n(meta, 1)} %. O modelo foi simulado no domínio do tempo (ATP), com os "
                      "inversores representados pelo circuito (ponte retificadora, barramento CC e saída chaveada) e não por fontes de "
                      "corrente fixas.")

    doc.add_heading("2 Dados da instalação", 1)
    linhas = [[l["campo"], l["valor"][:110], fontes.get(l["campo"]) or "PREMISSA"] for l in CC.achatar(caso, ("rede", "cargas"))
              if not l["campo"].endswith((".fonte", ".premissa", ".obs", ".identificacao_link_cc", ".referencia_similar"))]
    _tab(doc, ["Campo", "Valor", "Fonte"], linhas)
    for k, v in (caso.get("fontes") or {}).items():
        doc.add_paragraph(f"{k}: {v}", style="List Bullet")

    alvo = {}
    for g, d in (caso.get("validacao") or {}).items():
        alvo[g] = {k: (v[1] if isinstance(v, (list, tuple)) else v) for k, v in d.items()}
    for g, d in (caso.get("medicao") or {}).items():
        if isinstance(d, dict) and g != "bandas_V":
            alvo[g] = d
    doc.add_heading("3 Medição", 1)
    if alvo:
        gs = [g for g in ("THDv", "V5", "I5", "THDi", "V1", "I1") if g in alvo]
        _tab(doc, ["Fase"] + gs, [[k] + [alvo[g].get(k) for g in gs] for k in FASES])
        doc.add_paragraph("THDv, V5 e THDi em %; I5, I1 em A; V1 em V. Valores por fase na barra, até a 50ª ordem.")
    else:
        doc.add_paragraph("Não há medição registrada no caso: os resultados abaixo não foram validados em campo.")

    doc.add_heading("4 Modelo e calibração", 1)
    _tab(doc, ["Parâmetro do modelo", "Valor", "Fonte"],
         [[l["campo"].split(".", 1)[1], l["valor"][:90], fontes.get(l["campo"]) or "PREMISSA"] for l in CC.achatar(caso, ("calibracao_atp",))])
    tr = caso["rede"].get("trafos") or {}
    if tr.get("n", 1) > 1 and tr.get("kva"):
        sep = bool((caso.get("calibracao_atp") or {}).get("trafos"))
        doc.add_paragraph(f"A instalação tem {_n(tr['n'], 0)} transformadores de {_n(tr['kva'], 0)} kVA em paralelo. " +
                          ("No modelo cada um é um ramo próprio, com a sua impedância, as suas capacitâncias e os seus cabos até o "
                           "ponto comum (parâmetro trafos); serie_R e serie_L são só o trecho comum até a barra." if sep else
                           "ATENÇÃO: o modelo deste caso ainda usa um transformador equivalente (S_tr e z_pct); informar o parâmetro "
                           "trafos para representar cada um separadamente."))
    for r in caso.get("calibracao_registro") or []:
        if r.get("tipo") == "thevenin":
            doc.add_paragraph(f"Impedância da rede e tensão de fundo obtidas da medição pelo método de duas etapas de carga "
                              f"({' e '.join(_n(x, 0) for x in r.get('etapas_A', []))} A), arquivo {r.get('arquivo', '')}.")
        elif r.get("tipo") == "varredura":
            doc.add_paragraph("Parâmetros sem dado de placa ajustados por varredura no ATP contra a medição; grade testada: " +
                              "; ".join(f"{k} = {', '.join(_n(x) for x in v)}" for k, v in (r.get("grade") or {}).items()) + ".")
    sf = res.get("sem_filtro")
    if sf and alvo:
        cmp = CC.comparar_medicao(dict(medicao=alvo), sf["fases"])
        if cmp:
            doc.add_paragraph("Sem filtro, simulado × medido:")
            _tab(doc, ["Grandeza", "Fase", "Simulado", "Medido", "Diferença"],
                 [[c["grandeza"], c["fase"], c["simulado"], c["medido"], c["erro"]] for c in cmp])

    doc.add_heading("5 Alternativas", 1)
    alts = caso.get("alternativas") or {}
    lin = []
    for nome, a in alts.items():
        desc = []
        for r in a.get("passivo") or []:
            desc.append(f"{_n(r.get('kvar'), 0)} kvar h {_n(r.get('h'))}" + (f" amortecido q {_n(r.get('q'), 1)}" if r.get("tipo") == "passa_alta" else ""))
        if a.get("ahf"):
            desc.append(f"ativo {_n(a.get('n_mod'), 0)} × {_n(a.get('I_mod'), 0)} A" + (f" até a {int(a['hmax'])}ª" if a.get("hmax") else ""))
        lin.append([nome, " + ".join(desc) or "–"])
    if lin:
        _tab(doc, ["Alternativa", "Composição"], lin)
    if res:
        ordem = sorted(res.items(), key=lambda kv: max(kv[1]["fases"][k]["THDv"] for k in kv[1]["fases"]))
        _tab(doc, ["Caso", "Inversores", "DTT A (%)", "DTT B (%)", "DTT C (%)", "Pior fase (%)", f"Atende {_n(meta, 1)} %"],
             [[rot, r.get("n_drv")] + [r["fases"].get(k, {}).get("THDv") for k in FASES] +
              [max(r["fases"][k]["THDv"] for k in r["fases"]), "sim" if max(r["fases"][k]["THDv"] for k in r["fases"]) <= meta else "não"]
              for rot, r in ordem])
    else:
        doc.add_paragraph("Nenhuma alternativa foi simulada ainda.")

    doc.add_heading("6 Premissas", 1)
    sem = [x for x in CC.validar(caso)["sem_fonte"]
           if not x.endswith((".fonte", ".premissa", ".obs", ".identificacao_link_cc", ".referencia_similar", ".nome"))]
    doc.add_paragraph(f"{len(sem)} valor(es) do caso não têm fonte informada e valem como PREMISSA, a confirmar antes do projeto executivo:")
    for s in sem[:60]:
        doc.add_paragraph(s, style="List Bullet")
    for pnd in caso.get("pendencias") or []:
        doc.add_paragraph(f"Pendência: {pnd}", style="List Bullet")

    from . import motores as _MT
    doc.add_heading("7 Conferência entre motores de cálculo", 1)
    for _t in _MT.texto_selo(_MT.selo(pasta)):
        doc.add_paragraph(_t)

    doc.add_heading("8 Conclusão", 1)
    if res:
        ok = [rot for rot, r in res.items() if rot != "sem_filtro" and max(r["fases"][k]["THDv"] for k in r["fases"]) <= meta]
        if sf:
            doc.add_paragraph(f"Sem filtro, a DTT simulada na pior fase é {_n(max(sf['fases'][k]['THDv'] for k in sf['fases']))} %.")
        doc.add_paragraph((f"Atendem a meta de {_n(meta, 1)} %: {', '.join(ok)}." if ok else
                           f"Nenhuma das alternativas simuladas atende a meta de {_n(meta, 1)} %.") +
                          " A escolha entre as que atendem depende de perdas, custo, espaço e margem, que este relatório não avalia.")
    else:
        doc.add_paragraph("Sem simulações, não há conclusão.")
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, nome_arquivo or f"Estudo_rede_{CC.slug(caso.get('nome', 'caso'))}.docx")
    doc.save(arq)
    return arq
