"""Memorial de cálculo e pasta de projeto de SVG/AHF – v1.38.0."""
import datetime as _dt
import json
import math
import os


def _f(x, n=1):
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def titulo(ped):
    return ("AHF – Filtro ativo de harmônicas" if ped.tipo == "ahf" else "SVG – Compensador estático de reativos")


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


def memorial(ped, res, arq, fig=None, cat=None):
    from .doc_banco import _novo
    from docx.shared import Cm
    cod = os.path.splitext(os.path.basename(arq))[0]
    cg, rd, nec, esc = res["carga"], res["rede"], res["necessidade"], res["escolha"]
    d = _novo(f"Memorial de cálculo – {titulo(ped)}", f"{ped.cliente} – {ped.projeto}".strip(" –"), cod, cat)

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
         ("Transformador", f"{ped.trafo_kva:g} kVA, Z = {_f(ped.trafo_z_pct)} %"),
         ("Rede a montante", f"{ped.scc_rede_mva:g} MVA" if ped.scc_rede_mva else "barramento infinito"),
         ("Origem dos dados da carga", cg["origem"]),
         ("Ambiente / altitude", f"{ped.amb_c:g} °C / {ped.altitude_m:g} m"),
         ("Fabricante / catálogo", f"{ped.fabricante} – revisão {res['catalogo'].get('revisao')} ({res['catalogo'].get('origem')})")],
        ["Item", "Valor"])
    if cg["linhas"]:
        d.add_paragraph("Cargas consideradas na estimativa (espectros típicos, soma pela IEC 61000-3-6):")
        tab([(l["tipo"], _f(l["kw"], 0), _f(l["fp"], 2), _f(l["i1"], 0)) for l in cg["linhas"]],
            ["Carga", "kW (× qtd × fu)", "FP desl.", "I1 (A)"])

    d.add_heading("2. Carga e rede", 1)
    tab([("Potência ativa", f"{_f(cg['P_kw'], 0)} kW"), ("Reativo", f"{_f(cg['Q_kvar'], 0)} kvar (FP desl. {_f(cg['fp_desl'], 3)})"),
         ("Corrente fundamental IL", f"{_f(cg['I1'], 0)} A"), ("Corrente harmônica total", f"{_f(cg['Ih'], 0)} A (THDi {_f(cg['thdi'])} %)"),
         ("Curto-circuito na barra", f"{_f(rd['Isc_a'] / 1000, 1)} kA ({_f(rd['Scc_mva'], 1)} MVA)"),
         ("Isc / IL", f"{_f(nec['isc_il'], 0)} → TDD máx. {nec['tdd_lim']:g} % (IEEE 519-2014)")], ["Grandeza", "Valor"])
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
             ("Perdas totais", f"{_f(esc['perdas_kw'], 2)} kW → ventilação ≈ {_f(esc['vazao_m3h'], 0)} m³/h (ΔT 10 K)"),
             ("Proteção por módulo", f"disjuntor {esc['disjuntor_a']} A ({esc.get('disjuntor_fonte', '')})"
                                     + (f", cabo {esc['modulo']['cabo_mm2']} mm²" if esc["modulo"].get("cabo_mm2") else "")),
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

    d.add_heading("5. Conferências", 1)
    tab([(c["item"], c["valor"], c["limite"], c["resultado"], c["ref"]) for c in res["conferencias"]],
        ["Item", "Valor", "Limite", "Resultado", "Referência"])

    d.add_heading("6. Alternativa passiva (comparação)", 1)
    for t in res["passivo"] or ["—"]:
        d.add_paragraph(t, style="List Bullet")
    d.add_heading("7. Premissas e pendências", 1)
    for t in ["TC no lado da FONTE (malha fechada), abraçando toda a corrente da barra (carga + AHF/SVG).",
              "Banco de capacitores na mesma barra só dessintonizado (com reator); banco sem reator deve ser retirado ou trocado.",
              "Medição recomendada antes da compra: 7 dias, intervalos de 10 min, espectro até a 50ª (PRODIST Módulo 8 / IEC 61000-4-30).",
              "Dados dos módulos conforme o catálogo do fabricante na revisão indicada – conferir com o fabricante antes da proposta."]:
        d.add_paragraph(t, style="List Bullet")
    d.save(arq)
    return arq


def gerar(ped, res, pasta_base, cat=None, log=print):
    """Cria a pasta do projeto (nome curto) com memorial, figura e JSON."""
    from .pipeline import _achar_pasta_cliente, pasta_cliente
    from . import ativo as A
    t0 = _dt.datetime.now()
    cod = A.codigo(ped, res)
    pasta_cli = os.path.join(pasta_base, _achar_pasta_cliente(pasta_base, ped.cliente) if ped.cliente else pasta_cliente(""))
    pasta = os.path.join(pasta_cli, f"{cod}_{t0:%Y%m%d_%H%M}")
    os.makedirs(pasta, exist_ok=True)
    fig = figura_espectro(res, os.path.join(pasta, "Espectro_antes_depois.png"))
    arq = memorial(ped, res, os.path.join(pasta, f"Memorial_{cod}.docx"), fig, cat)
    with open(os.path.join(pasta, "pedido_ativo.json"), "w", encoding="utf-8") as fh:
        json.dump(ped.to_dict(), fh, ensure_ascii=False, indent=1)
    with open(os.path.join(pasta, "resultado_ativo.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    log(f"Projeto gravado em {pasta}")
    return dict(pasta=pasta, memorial=arq, figura=fig)
