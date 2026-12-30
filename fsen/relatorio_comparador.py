"""v1.50.0 (REQ-SOL-001) – relatório da rodada técnica do comparador de soluções, no padrão RTM-QEE.

Uma tabela por assunto, cada informação num lugar só:
  1 dados de entrada (rede e condições medidas)   2 rodada técnica (todas as opções, mesmos dados)
  3 ano típico (temperatura do ar: AHF/SVG com N e N−1 módulos; capacitor pela IEC 60831-1)
  4 técnico-financeiro (só preços com fonte)       5 comparação com a solução de referência (estudo manual), se houver
  6 conclusão (a opção que segue para o projeto detalhado)
Normas citadas = as que o cálculo usa: IEEE 519-2022 (tab. 1 e 2) e IEC 60831-1 §4.1.
"""
from __future__ import annotations

import datetime as _dt
import os
import re

from . import rtm_rfq as RR
from . import rfq_montadora as RM


def _v(x, nd=1):
    if x is None or x == "":
        return "–"
    if isinstance(x, (int, float)):
        return f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(x)


def _ativo_txt(r):
    xs = [f"{x['n']} × {x['modelo']}" for x in (r.get("ativo") or []) if x.get("modelo")]
    return " + ".join(xs) or "–"


def _passivo_txt(r):
    if not r.get("n_estagios"):
        return "–"
    return f"{r['n_estagios']} estágios, {_v(r.get('Q_passivo_kvar'), 0)} kvar"


def gerar(E, R, pasta, cliente, local, referencia=None, anual=None, versao="", log=print):
    """E = estudo_base, R = comparar(E) (com anual_opcoes(E, R, ...) já rodado, se houver clima).
    referencia = dict(titulo, documento, descricao, linhas=[(grandeza, valor_referencia, chave_plataforma)]) – opcional.
    Devolve o PDF (ou o .docx sem o Word)."""
    from . import relatorio_final as RF
    os.makedirs(pasta, exist_ok=True)
    hoje = _dt.date.today()
    cli, loc = (cliente or "").upper(), (local or "").upper()
    cod_doc = f"ET-CMP-{int(round(E['V']))}V"
    RF_mod = RF.MODELO
    RF.MODELO = RR.MODELO
    try:
        d = RF._preparar_modelo(cod_doc, "COMPARAÇÃO DE SOLUÇÕES", cli, loc, hoje,
                                ["COMPARAÇÃO DE SOLUÇÕES – HARMÔNICAS E FATOR DE POTÊNCIA", f"{cli} – {loc.replace(' - ', '/')}",
                                 f"{E['V']:g} V {E['f']:g} Hz – passivo, AHF, SVG e combinações"])
    finally:
        RF.MODELO = RF_mod
    RR.ajustar_capa(d, cli, "pt", hoje)
    D = RR._Doc(d, "pt", None)
    ops = [r for r in R["opcoes"]]
    por = {r["chave"]: r for r in ops}
    ordem = [por[k] for k in R["ordem_tecnica"] if k in por]
    apr = [r for r in ordem if r.get("aprovado")]
    rede = R.get("rede") or {}

    # 1 ---------------------------------------------------------------- dados
    D.titulo(1, "1", "Dados de entrada")
    D.par("Todas as opções foram calculadas com os mesmos dados: a impedância da rede no ponto de ligação e as condições de carga "
          "medidas. Cada opção passa pelos limites da IEEE 519-2022 (tensão, tab. 1; corrente, tab. 2) em todas as condições e pela "
          "verificação de ressonância paralela do passivo.")
    lin = [["Dado", "Valor"],
           ["Tensão / frequência", f"{_v(E['V'], 0)} V / {_v(E['f'], 0)} Hz"],
           ["Impedância da rede (60 Hz)", f"R {_v(rede.get('R'), 4)} Ω · X {_v(rede.get('X'), 4)} Ω"],
           ["Isc/IL (IEEE 519-2022 tab. 2)", f"{_v(rede.get('isc_il'), 1)} → TDD ≤ {_v(_lim_tdd(E), 0)} %"],
           ["Meta de fator de potência", _v(E.get("fp_alvo"), 2)]]
    if rede.get("cal_h"):
        lin.append(["Calibração harmônica pela medição", ", ".join(f"{h}ª × {_v(k, 2)}" for h, k in sorted(rede["cal_h"].items()))])
    D.tabela(lin, [170, 310])
    cs = (ordem[0] if ordem else {}).get("casos") or []
    if cs:
        D.par("Condições de carga consideradas (medição):", negrito=True)
        D.tabela([["Condição", "THDv medido (%)", "THDv sem filtro (%)", "TDD sem filtro (%)"]] +
                 [[c["caso"], _v(c.get("thdv_med")), _v(_sem(por, c["caso"], "thdv")), _v(_sem(por, c["caso"], "tdd"))] for c in cs],
                 [200, 90, 95, 95])

    # 2 ---------------------------------------------------------------- rodada técnica
    D.titulo(1, "2", "Rodada técnica", quebra=True)
    D.par(f"{len(apr)} de {len(ops)} opções atendem a todos os limites. A tabela mostra o pior caso de cada opção, na ordem técnica "
          "(primeiro as que atendem, depois as de menos reprovações).")
    t = [["Opção", "Resultado", "THDv (%)", "TDD (%)", "FP", "Passivo", "Ativo", "Perdas (kW)"]]
    for r in ordem:
        p = r.get("pior") or {}
        t.append([r["nome"], "Atende" if r.get("aprovado") else "Não atende", _v(p.get("thdv")), _v(p.get("tdd")), _v(p.get("fp"), 3),
                  _passivo_txt(r), _ativo_txt(r), _v(r.get("perdas_kw"), 1)])
    D.tabela(t, [120, 52, 40, 38, 36, 70, 74, 40])
    rep = [r for r in ordem if not r.get("aprovado")]
    iguais = []
    if rep:
        D.par("Por que as outras não atendem (primeira reprovação de cada uma):", negrito=True)
        for r in rep:
            if r.get("erro"):
                D.item(f"{r['nome']}: erro no cálculo ({r['erro']}).")
                continue
            x = (r.get("reprovacoes") or [("", "", "", "", False)])[0]
            txt = re.sub(r"(\d)\.(\d)", r"\1,\2", str(x[0]).rstrip("."))
            val = f" – {_v(x[2], 1)} %" if isinstance(x[2], float) and isinstance(x[3], (int, float)) and x[3] else ""
            D.item(f"{r['nome']}: {txt}{val} (condição {x[1]}).")
    iguais = [r for r in apr[1:] if _ativo_txt(r) == _ativo_txt(apr[0]) and not r.get("n_estagios")]
    if iguais:
        D.par(f"{', '.join(r['nome'] for r in iguais)}: resultado igual ao da primeira opção – o fator de potência de deslocamento já "
              f"atende à meta de {_v(E.get('fp_alvo'), 2)} sem compensação, então a parte de FP (SVG ou banco) não entra.")

    # 3 ---------------------------------------------------------------- ano típico
    an = R.get("anual")
    if an:
        D.titulo(1, "3", "Ano típico – temperatura do ar", quebra=True)
        _sl = {"ventilada": "ventilada – ar da sala = ar externo + 5 °C (PREMISSA, sem dados da sala)",
               "fechada": "fechada – ar da sala = ar externo + 10 °C (PREMISSA, sem dados da sala)",
               "climatizada": f"climatizada – {_v((an.get('p_sala') or {}).get('setpoint_c', 25), 0)} °C",
               "abrigada": "abrigada não climatizada (massa térmica, calor interno e ventilação)"}.get(an.get("sala"), an.get("sala", ""))
        _cg = {"constante": "100 % o ano todo (conservador)"}.get(an.get("carga"), an.get("carga", ""))
        st_ = an.get("stat") or {}
        _pj = (f" Dados de projeto do local: TBS 0,4 % = {_v(st_['tbs_04'])} °C, 1 % = {_v(st_['tbs_1'])} °C, mínima 99,6 % = "
               f"{_v(st_.get('aq_996'))} °C ({'ASHRAE Handbook Fundamentals 2025, cap. 14' if not st_.get('so_arquivo') else 'calculados só do ano típico da estação, que não tem tabela ASHRAE'})."
               if st_.get("tbs_04") else "")
        D.par(f"Clima horário de {an['clima'].get('local', '')} (ano típico TMYx, 8760 h, arquivo {an['clima'].get('arquivo', '')}).{_pj} "
              f"Sala {_sl}; carga {_cg}. "
              "No AHF e no SVG a corrente admissível do módulo cai com o ar de entrada (curva do fabricante e −3 %/°C acima de 40 °C); "
              "N−1 = um módulo em falha. No passivo o limite é a categoria de temperatura do capacitor (IEC 60831-1 §4.1).")
        t = [["Opção", "Equip.", "Ar máx. (°C)", "Horas limitado (N)", "Cobertura mín. (N)", "Horas limitado (N−1)", "Cobertura mín. (N−1)"]]
        tp = [["Opção", "Categoria", "Ar máx. (°C)", "Média 24 h máx. (°C)", "Média anual (°C)", "Resultado"]]
        for r in ordem:
            a = r.get("anual") or {}
            for k in ("ahf", "svg"):
                x = a.get(k)
                if x:
                    t.append([r["nome"], k.upper(), _v(x.get("T_ar_max")), _v(x.get("h_limitado"), 0), f"{_v(100 * x.get('cob_min', 1), 0)} %",
                              _v(x.get("h_n1"), 0), f"{_v(100 * x['cob_n1_min'], 0)} %" if x.get("cob_n1_min") is not None else "–"])
            x = a.get("passivo")
            if x:
                tp.append([r["nome"], x["categoria"], _v(x["T_max"]), _v(x["T_24h_max"]), _v(x["T_ano"]),
                           "Atende" if x["ok"] else "Não atende"])
        if len(t) > 1:
            D.tabela(t, [130, 40, 50, 62, 62, 62, 62])
        if len(tp) > 1:
            D.par("Capacitores (IEC 60831-1 §4.1, ar em volta do capacitor = ar do painel):", negrito=True)
            D.tabela(tp, [150, 55, 60, 75, 70, 60])
    n_ = 4 if an else 3

    # 4 ---------------------------------------------------------------- financeiro
    D.titulo(1, str(n_), "Técnico-financeiro")
    D.par("Só entram preços com fonte (cotação ou catálogo); painel, montagem e instalação são da mesma ordem nas opções e ficam fora. "
          "Sem preço, a opção aparece como \"a cotar\".")
    t = [["Opção (atende)", "Equipamento principal", "Observação"]]
    for r in apr:
        c = r.get("custo") or {}
        pm = c.get("por_moeda") or {}
        val = " + ".join(f"{m} {_v(v, 0)}" for m, v in pm.items()) or "a cotar"
        if pm and not c.get("completo"):
            val += " (parcial)"
        t.append([r["nome"], val, "; ".join(c.get("notas") or []) or "–"])
    D.tabela(t, [130, 100, 250])

    # 5 ---------------------------------------------------------------- referência
    if referencia:
        n_ += 1
        D.titulo(1, str(n_), "Comparação com a solução de referência", quebra=True)
        D.par(f"{referencia.get('descricao', '')} (documento {referencia.get('documento', '')}).")
        D.tabela([["Grandeza", referencia.get("titulo", "Referência"), "Plataforma – opção recomendada"]] +
                 [[g, vr, vp] for g, vr, vp in referencia.get("linhas", [])], [140, 170, 170])
        for t_ in referencia.get("notas", []):
            D.item(t_)

    from . import motores as _MT
    n_ += 1
    D.titulo(1, str(n_), "Conferência entre motores de cálculo")
    for _t in _MT.texto_selo(_MT.selo(pasta)):
        D.par(_t)
    # 6 ---------------------------------------------------------------- conclusão
    n_ += 1
    D.titulo(1, str(n_), "Conclusão")
    if apr:
        b = apr[0]
        p = b.get("pior") or {}
        D.par(f"Opção recomendada na rodada técnica: {b['nome']} – {_ativo_txt(b) if b.get('ativo') else _passivo_txt(b)}; pior caso "
              f"THDv {_v(p.get('thdv'))} %, TDD {_v(p.get('tdd'))} % e FP {_v(p.get('fp'), 3)}. "
              + (f"Também atendem: {', '.join(r['nome'] for r in apr[1:] if r not in iguais)}. "
                 if any(r not in iguais for r in apr[1:]) else "")
              + "A opção escolhida pelo engenheiro segue para o projeto detalhado da plataforma (dimensionamento, painel, esquema, "
              "estudo ATP e documentos de compra).")
    else:
        D.par("Nenhuma opção atende a todos os limites com os dados atuais: rever as condições de carga, a impedância da rede ou "
              "ampliar as opções.")
    arq = os.path.join(pasta, f"Comparacao_Solucoes_{cod_doc}.docx")
    d.save(arq)
    return RM.finalizar(D, arq, [], cod_doc, "Comparação de soluções", "Comparação de soluções", log)


def _sem(por, caso, k):
    """Valor sem filtro da condição: o SVG puro não filtra harmônicas → a sua THDv/TDD é a da rede sem filtro."""
    r = por.get("svg")
    for c in (r or {}).get("casos") or []:
        if c["caso"] == caso:
            return c.get(k)
    return None


def _lim_tdd(E):
    from . import ativo as A
    return A.limites_ieee519(E["isc_a"] / E["IL"])[1]
