"""PDF de fundamentação técnica dos modelos do ATP/ATPDraw (REQ-SIM-022/023): por que cada modelo, com que base, o que foi conferido e o limite.

  python -m fsen.fundamentacao [arquivo.pdf]

O conteúdo fica em dados/fundamentacao_modelos.yaml (editável). Os números da medição de campo vêm do caso de campo, não são digitados."""
from __future__ import annotations

import os
import sys
from datetime import date

import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import consolidado, marca

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YAML = os.path.join(RAIZ, "dados", "fundamentacao_modelos.yaml")
CAMPO = os.path.join(RAIZ, "dados", "casos_campo", "casan_erab_chapeco.yaml")
SITUACAO = {"lido": "Lido", "parcial": "Lido em parte", "resumo": "Só resumo", "citado": "Não reaberto"}


def _campo() -> str:
    """Simulado × medido do caso de campo, por fase, sem o nome da instalação."""
    with open(CAMPO, encoding="utf-8") as f:
        v = yaml.safe_load(f)["validacao"]
    n = lambda x: f"{x:.1f}".replace(".", ",")
    par = lambda g: ", ".join(f"{fa} {n(s)}/{n(m)}" for fa, (s, m) in v[g].items())
    di5 = max(abs(s / m - 1) for s, m in v["I5"].values()) * 100
    return f"Simulado/medido, em %. THDv: {par('THDv')}. THDi: {par('THDi')}. Corrente de 5ª ordem: diferença até {n(di5)} %"


def dados() -> dict:
    with open(YAML, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    d["conferencias"] = [[_campo() if c == "@CAMPO" else c for c in l] for l in d["conferencias"]]
    for k, c in dict(componentes=5, conferencias=4, uso=3, perguntas=2, referencias=3).items():
        ruim = [l[0] for l in d[k] if len(l) != c]
        if ruim:
            raise ValueError(f"{k}: linha sem {c} colunas (texto com vírgula precisa de aspas): {ruim}")
    n = len(d["referencias"])
    import re
    for m in re.findall(r"\[(\d+(?:, \d+)*)\]", str([d[k] for k in ("metodo", "componentes", "perguntas")])):
        for x in m.split(", "):
            if not 1 <= int(x) <= n:
                raise ValueError(f"Referência [{x}] não existe na lista ({n}).")
    return d


def gerar(arq: str, versao: str = "") -> str:
    d = dados()
    f, fb = consolidado._fonte()
    tx = ParagraphStyle("t", fontName=f, fontSize=9.5, leading=13, spaceAfter=5)
    ce = ParagraphStyle("c", fontName=f, fontSize=8, leading=10)
    cb = ParagraphStyle("cb", parent=ce, fontName=fb)
    ck = ParagraphStyle("ck", parent=cb, textColor=colors.white)
    h1 = ParagraphStyle("h1", fontName=fb, fontSize=15, leading=19, spaceAfter=6)
    h2 = ParagraphStyle("h2", fontName=fb, fontSize=11.5, leading=15, spaceBefore=9, spaceAfter=4, keepWithNext=1)
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def tab(cab, linhas, larg):
        t = Table([[Paragraph(esc(c), ck) for c in cab]] + [[Paragraph(esc(c), cb if i == 0 else ce) for i, c in enumerate(l)] for l in linhas],
                  colWidths=[x * mm for x in larg], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C0CC")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        return t

    itens = lambda l: [Paragraph("• " + esc(x), tx) for x in l]
    E = [Paragraph(esc(d["titulo"]), h1), Paragraph(date.today().strftime("%d/%m/%Y") + (f" – plataforma FSEN v{versao}" if versao else ""), tx),
         Paragraph("1. Resumo", h2), *itens(d["resumo"]),
         Paragraph("2. Por que simular no tempo, com o ATP", h2), *[Paragraph(esc(x), tx) for x in d["metodo"]],
         Paragraph("3. Modelo de cada componente", h2),
         tab(["Componente", "Modelo usado", "Origem", "Por que serve", "Limite"], d["componentes"], (30, 68, 36, 70, 61)),
         Paragraph("4. Conferências feitas", h2), tab(["Conferência", "Caso", "Resultado", "Situação"], d["conferencias"], (48, 66, 87, 64)),
         Paragraph("5. O que ainda não está validado", h2), *itens(d["nao_validado"]),
         Paragraph("6. Para que usar o resultado", h2), tab(["Uso", "Pode?", "Condição"], d["uso"], (90, 40, 135)),
         Paragraph("7. Perguntas que podem ser feitas", h2), tab(["Pergunta", "Resposta"], d["perguntas"], (70, 195)),
         Paragraph("8. Referências", h2),
         Paragraph("A coluna Situação diz o que foi consultado para este documento. “Não reaberto” é norma ou obra usada no método cujo texto não foi reaberto agora.", tx),
         tab(["Nº", "Referência", "Situação", "Onde ou para quê"], [[f"[{i}]", *[SITUACAO.get(c, c) if j == 1 else c for j, c in enumerate(r)]]
                                                                     for i, r in enumerate(d["referencias"], 1)], (12, 150, 28, 75))]
    doc = SimpleDocTemplate(arq, pagesize=landscape(A4), leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=d["titulo"], author="Electric Service")
    marca.ajustar_margens_pdf(doc)
    pg = marca.pagina_pdf(d["titulo"], "FSEN-FUND-ATP")
    doc.build(E + [Spacer(1, 2)], onFirstPage=pg, onLaterPages=pg)
    return arq


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(gerar(sys.argv[1] if len(sys.argv) > 1 else "Fundamentacao_Modelos_ATP.pdf"))
