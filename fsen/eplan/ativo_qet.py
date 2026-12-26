"""Esquema elétrico do painel de FILTRO ATIVO AHF/SVG (v1.46.0) – mesmo motor do banco dessintonizado: projeto QElectroTech
(.qet editável) + PDF A3 com carimbo Electric + DXF + planilha + lista DE/PARA e etiquetas.

Folhas: capa | índice | alimentação (QGBT do cliente: trafo, geral, TC principal, saídas reserva, TC auxiliares, cabos) |
força de cada gabinete (geral MCCB com bobina de mínima tensão, DPS, fusíveis do comando, MCCB por módulo, módulos, PE) |
comando de cada gabinete (trafo de comando, emergência → mínima tensão do geral, sinaleiro, fonte 24 Vcc, IHM) | sinalização e
alarmes (operando, falha, relé para o BMS) | laço de TC (TC principal → bornes com curto → TC auxiliares em oposição → entrada
de TC de TODOS os módulos em série → retorno) | comunicação RS485 (IHM → módulos, endereços) | listas (bornes, conexões, cabos,
peças). Identificação IEC 81346; símbolos IEC 60617. Números dos cálculos: fsen/ativo_eletrico.py (fonte única).
"""
import math
import datetime as _dt

from .qet import ProjetoQet, W_PX

PE_COR = "#2e7d32"




def _ka_cima(x):
    """kA com 1 casa arredondando PARA CIMA, vírgula decimal (4ª auditoria: 55,2 kA não pode virar 55 kA num requisito mínimo)."""
    return f"{math.ceil(float(x) * 10 - 1e-9) / 10:.1f}".replace(".", ",")


def _t_projeto(ped, res):
    """Ar de projeto de cabos, gerais e barramento: a mesma regra do ativo_eletrico (I6) – máx(ambiente, ar máx. do ano extremo)."""
    T = float(ped.amb_c)
    try:
        from ..doc_ativo import temperatura_local
        _tl = temperatura_local(ped, res) or {}
        return max(T, float(_tl.get("ar_max_ext") or 0))
    except Exception:                                      # noqa: BLE001
        return T


def _placas_seguranca(ped, calc, pn):
    """v1.53.1 (4ª auditoria): placas pedidas no item de etiquetas do RFQ – arco elétrico (valores do cálculo IEEE 1584) e duas
    alimentações (quando há mais de um alimentador no mesmo gabinete)."""
    from .. import painel_ativo as _PAp
    gu = (calc.get("curto") or {}).get("geral_unico") or {}
    _d = lambda x, n: f"{float(x):.{n}f}".replace(".", ",")   # noqa: E731
    out = []
    if gu.get("E_linha") is not None:
        # v1.54.0 (banca H14): a porta traseira também dá acesso a partes energizadas → etiqueta também nela (2 etiquetas)
        out.append(dict(titulo="ATENÇÃO – RISCO DE ARCO ELÉTRICO", cor=(0.95, 0.55, 0.0),
                        local="porta da frente, parte de cima, e porta traseira (2 etiquetas)", qtd=2,
                        formato="etiqueta de poliéster/vinil 150 × 100 mm (IEEE 1584-2018 / NR-10)",
                        linhas=[f"Tensão nominal {float(ped.tensao_v):g} V – trabalho só com o painel desligado e bloqueado (NR-10)",
                                f"Lado de linha dos gerais (terminais de entrada): {_d(gu['E_linha'], 1)} cal/cm² a 455 mm – "
                                f"eliminado pela proteção a montante ({float(gu.get('t_montante_ms') or 500):.0f} ms)",
                                f"Barramento e módulos (lado de carga): {_d(gu['E_carga'], 2)} cal/cm² a 455 mm – eliminado pelo geral",
                                f"Ajuste do instantâneo dos gerais: Ii ≤ {_d(gu['Ii_max_ka'], 1)} kA"]))
    if _PAp.mesmo_gabinete(pn) or len(calc.get("gabinetes") or []) > 1:
        qf = [f"-QF{j}" for j in range(1, len(calc.get("gabinetes") or []) + 1)]
        out.append(dict(titulo="PERIGO – DUAS ALIMENTAÇÕES", cor=(0.85, 0.1, 0.1),
                        local="porta da frente de cima, porta da frente de baixo e porta traseira (3 placas)", qtd=3,
                        formato="placa de acrílico/poliéster gravada 150 × 60 mm, fundo vermelho",
                        linhas=[f"Este painel tem {len(qf)} alimentadores independentes.",
                                f"Antes de abrir: desligar e bloquear {' e '.join(qf)} no QGBT e conferir ausência de tensão.",
                                "Desligar só o geral do painel não basta: os terminais de entrada continuam energizados."]))
    return out

def _ng(g, jj):
    """v1.52.0 (REQ-ATV-029): nome do alimentador – "gabinete N" ou, com 2 alimentadores no mesmo gabinete,
    "gabinete C – alimentador esquerdo/direito"."""
    if g.get("lado"):
        return f"gabinete {g.get('coluna', jj)} – alimentador {g['lado']}"
    return f"gabinete {jj}"


def _oculta(ped):
    """v1.53.1 (auditoria RFQ 2ª rodada, achado 11): documentos locais sem a marca do módulo – os módulos e a IHM são
    "fornecimento Electric", nunca "Fabricante: Electric"."""
    return bool(getattr(ped, "marca_oculta", False))


def _fab_mod(ped):
    return "fornecimento Electric" if _oculta(ped) else ped.fabricante


def _desc_mod(ped, m, jj, i):
    """Descrição do módulo na lista de peças; o mestre do SiC (TC só nele) vem marcado (achado 8)."""
    fam = "" if str(m["modelo"]).upper().startswith(str(m.get("familia", "AHF")).upper()) else f"{m.get('familia', 'AHF')} "
    base = (f"Módulo {fam}{m['modelo']} ({m.get('tecnologia') or 'IGBT'}) em rack – fornecimento Electric (não cotar)"
            if _oculta(ped) else
            f"Módulo {m.get('familia', 'AHF')} {ped.fabricante} {m['modelo']} ({m.get('tecnologia') or 'IGBT'}) {m['corrente_a']:g} A em rack")
    if m.get("tc_so_mestre") and jj == 1 and i == 0:
        base += " – MESTRE: recebe o TC e comanda os demais pela CAN (endereço 1)"
    return base


def _ajuste_geral(g, calc, curto=False):
    """v1.53.1 (3ª auditoria M8): ajuste do disjuntor geral do alimentador – Ir ≥ 1,25 × IB e ≤ In (IEC 60364-4-43 §433.1) e
    Ii ≤ o limite da energia incidente (memória elétrica, grupo do disjuntor geral)."""
    In_ = float(g["geral"]["In"])
    IB = float(g.get("I_B") or g.get("I") or 0)
    Ir = In_                                        # mesmo ajuste do RFQ da montadora (Ir = In), conferido: ≥ 1,25 × IB
    ii = (((calc or {}).get("curto") or {}).get("geral_unico") or {}).get("Ii_max_ka")
    if curto:
        return f"Ir {Ir:.0f} A" + (f", Ii ≤ {ii:.1f} kA" if ii else "")
    return (f"ajustar Ir = {Ir:.0f} A (= In; ≥ 1,25 × IB {IB:.0f} A = {1.25 * IB:.0f} A)" if IB else f"ajustar Ir = {Ir:.0f} A") + (f", Ii ≤ {ii:.1f} kA" if ii else "")


def _pe_tag(pn, g, jj):
    """v1.53.1 (achado 22): uma barra PE por gabinete FÍSICO – 2 alimentadores no mesmo gabinete usam a mesma -PE1."""
    from .. import painel_ativo as _PA
    return f"-PE{g.get('coluna') or 1}" if _PA.mesmo_gabinete(pn) else f"-PE{jj}"


def _ihm_aqui(gabs, jj):
    """Só o 1º alimentador de cada gabinete físico leva a IHM (uma IHM por gabinete)."""
    g = gabs[jj - 1]
    return not (g.get("lado") == "direito")

_RX_DEC = __import__("re").compile(r"(?<![§\w./-])(\d+)\.(\d+)(?![\w./])")   # não mexe em códigos (E-AHF/150-0.4)


def _v(t):
    """v1.53.1 (auditoria RFQ 24): vírgula decimal em texto PT; preserva tags (-U1.2), códigos de modelo (E-AHF/150-0.4),
    itens de norma (§10.11, 8.4.3.2, NR-10 10.5) e versões (V1.5.3)."""
    if not isinstance(t, str):
        return t
    guard = {}
    def _g(m):                                     # itens de norma citados sem § (ex.: "NR-10 10.5", "cl. 8.4") ficam com ponto
        guard[f"\x00{len(guard)}\x00"] = m.group(0)
        return f"\x00{len(guard) - 1}\x00"
    t = __import__("re").sub(r"(?:NR-\d+|cl\.|item|seção|tabela)\s+\d+(?:\.\d+)+", _g, t)
    t = _RX_DEC.sub(r"\1,\2", t)
    for k, v in guard.items():
        t = t.replace(k, v)
    return t


def _virgula(Q, P=None):
    """Aplica a vírgula decimal em todos os textos das folhas, nos dados dos elementos e nas listas (peças, bornes, cabos)."""
    for f in Q.folios:
        f.textos = [(x, y, _v(t), sz, c) for (x, y, t, sz, c) in f.textos]
        f.retangulos = [(x, y, w, h, _v(rt)) for (x, y, w, h, rt) in f.retangulos]
        for e in f.elems:
            for k in ("dados", "designation"):
                if isinstance(e.info.get(k), str):
                    e.info[k] = _v(e.info[k])
    if P is not None:
        for d in P.disp.values():
            d["descr"] = _v(d["descr"])
        for c in P.cabos:
            for k in ("secao", "funcao", "tipo", "de", "para"):
                if isinstance(c.get(k), str):
                    c[k] = _v(c[k])
        for b in P.bornes:
            b["funcao"] = _v(b.get("funcao", ""))


def _f(x, n=1):
    return f"{float(x):.{n}f}".replace(".", ",")


def _pe_de(s):
    s = float(s)
    v = s if s <= 16 else 16 if s <= 35 else s / 2
    return f"{min(x for x in (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240) if x >= v):g}"


def _pe_r(calc, s):
    """PE do ramal do módulo: o da memória elétrica (maior entre tab. 54.2 e adiabático – v1.56.1); sem ela, a tab. 54.2."""
    v = ((calc or {}).get("ramal") or {}).get("pe")
    return f"{float(v):g}" if v else _pe_de(s)


def _bus(f, ys, xs, nomes, cor=None):
    """Barramento de 3 fases nas alturas ys, com nós nas posições xs (cada fase com seu x). Devolve {(k, x): nó}."""
    nos = {}
    for k, (y, nm) in enumerate(zip(ys, nomes)):
        pts = sorted({30, W_PX - 20} | {x for (kk, x) in xs if kk == k})
        prev = None
        for x in pts:
            n_ = f.no(x, y, barra=nm)
            nos[(k, x)] = n_
            if prev is not None:
                f.fio(prev.term("n"), n_.term("n"), potencia=True, marca="PT")
            prev = n_
        f.texto(4, y - 3, nm, 7, cor or "#1f4e8c")
    return nos


def _trilho(f, y, xs, pot, nome, marca):
    nos, prev = {}, None
    for x in sorted(set(xs)):
        n_ = f.no(x, y, pot=pot)
        nos[x] = n_
        if prev is not None:
            f.fio(prev.term("n"), n_.term("n"), marca=marca, secao="1,5")
        prev = n_
    f.texto(4, y - 4, nome, 7, "#c62828")
    return nos


def construir(ped, res, pn, calc, cod, versao, P):
    esc = res["escolha"]
    m = esc["modulo"]
    V = ped.tensao_v
    tc = pn["tc"]
    pr = pn["protecao"]
    gabs = calc["gabinetes"]
    ng = len(gabs)
    titulo = (f"Filtro ativo {m.get('familia', 'AHF')} {esc['I_total']:.0f} A {V:g} V – {esc['n']} módulos {m['modelo']}" if _oculta(ped) else
              f"Filtro ativo {m.get('familia', 'AHF')} {esc['I_total']:.0f} A {V:g} V – {ped.fabricante} {m['modelo']} × {esc['n']}")
    Q = ProjetoQet(titulo, ped.cliente or "–", f"ESQ-{cod}", f"{_dt.date.today():%d/%m/%Y}", versao)

    def inf(tag, dados=""):
        d = P.disp.get(tag) or {}
        return dict(designation=d.get("descr", ""), manufacturer=d.get("fab", ""), manufacturer_reference=d.get("cod", ""),
                    quantity=d.get("qtd", 1), dados=dados or d.get("dados", ""))

    sic = bool(m.get("tc_so_mestre"))       # v1.51.0 (REQ-ATV-028): SiC – CAN entre os módulos, TC só no mestre
    cmd_ext = bool(getattr(ped, "comando_externo", False))      # v1.50.0 (REQ-ATV-025): False = só geral + IHM (padrão do fabricante)
    Q.sem_comando = not cmd_ext                                    # v1.53.1: legenda de cores sem "trafo de comando"
    s_mod = f"{calc['ramal']['secao']:g}"
    s_tc = f"{calc['tc']['secao']:g}".replace(".", ",")
    # ------------------------------------------------------------------ capa e índice
    capa = Q.folio("Capa", "GERAL")
    capa.texto(80, 170, "ESQUEMA ELÉTRICO – FORÇA, COMANDO E MEDIÇÃO", 22)
    capa.texto(80, 215, titulo, 14)
    capa.texto(80, 250, f"Cliente: {ped.cliente or '–'}    Projeto/local: {ped.projeto or '–'}", 12)
    from .. import painel_ativo as _PA0
    _nf = _PA0.n_fisicos(pn)
    _ng_txt = f"{_nf} {'gabinete' if (_nf) == 1 else 'gabinetes'}" + (f" com {ng} alimentadores" if _PA0.mesmo_gabinete(pn) else "")
    capa.texto(80, 278, f"{_ng_txt} · {esc['n']} módulos ({esc.get('n_necessario', esc['n'])} + {esc.get('n_reserva', 0)} redundante, N+{esc.get('n_reserva', 0)} ativo) · "
                        f"{V:g} V {ped.freq_hz:g} Hz · Ik3 QGBT {calc['curto']['Ik_ka']:g} kA · altitude {ped.altitude_m:g} m", 10)
    _Ts = _t_projeto(ped, res)                  # v1.53.1 (4ª auditoria, 5): mesma regra do ativo_eletrico (ar máx. do ano extremo)
    capa.texto(80, 291, (f"Ar na entrada dos módulos até {_Ts:.0f} °C (cabos, gerais e barramento verificados a {_Ts:.0f} °C)"
                         if _Ts > float(ped.amb_c) + 0.5 else f"Ambiente {ped.amb_c:g} °C"), 10)
    capa.texto(80, 310, f"TC {tc['relacao']} ({tc['posicao_txt']})" + (f" + TC auxiliares {tc['relacao_aux']} em oposição" if tc.get("auxiliar") else ""), 10)
    capa.texto(80, 340, "Identificação IEC 81346 · símbolos IEC 60617 · conjunto IEC 61439-1/2 · cabos IEC 60364-5-52 · curto IEC 60909 · "
                        "TC IEC 61869-2", 8, "#555555")
    capa.texto(80, 356, "Projeto QElectroTech (.qet) editável · DXF para EPLAN/AutoCAD Electrical · memória de cálculo no memorial", 8, "#555555")
    ind = Q.folio("Índice", "GERAL")

    # ------------------------------------------------------------------ alimentação (QGBT do cliente)
    fa = Q.folio("Alimentação – QGBT do cliente, TC e alimentadores", "ALIM")
    fa.texto(30, 22, f"TR {ped.trafo_kva:g} kVA {V:g} V Z {ped.trafo_z_pct:g} % (cliente)", 8, "#555555")
    xi = 130
    ni = [fa.no(xi + 20 * (k - 1), 50, pot="TRAFO") for k in range(3)]
    qi = fa.el("disjonct-m_3f", xi, 110, "-QF0", dict(designation="Disjuntor de entrada do QGBT (existente – cliente)",
                                                       dados="existente"))
    for k in range(3):
        fa.fio(ni[k].term("n"), qi.term("n", k), potencia=True, marca="PT")
    xs_tc = [60, 130, 200]
    tcs = []
    for k in range(3):
        t = fa.el("tore1", xs_tc[k], 190, f"-T{k + 1}", inf(f"-T{k + 1}", tc["relacao"]))
        tcs.append(t)
        fa.fio(qi.term("s", k), t.term("n"), potencia=True, marca="PT", ym=150)
        for j_, (lado, nm) in enumerate((("e", "S1"), ("e", "S2"))):
            tt = t.term("e", j_)
            nn = fa.no(tt[1] + 18, tt[2], pot=f"TC-L{k + 1}-{nm}")
            fa.fio(tt, nn.term("n"), marca="PT", secao=s_tc)
    fa.texto(250, 186, f"TC principal 3 × {tc['relacao']} cl. 0,5 FS5 – no barramento do QGBT → laço de TC (folha MEDIÇÃO)", 6.5, "#00a000")
    ys_bus = (250, 262, 274)
    feeds = [g for g in gabs if g.get("cabo")]
    x0s = [380 + 300 * j for j in range(len(feeds))] if len(feeds) <= 2 else [330 + 220 * j for j in range(len(feeds))]
    taps = {(k, xs_tc[k]) for k in range(3)} | {(k, x0 + 20 * (k - 1)) for x0 in x0s for k in range(3)}
    bus = _bus(fa, ys_bus, taps, ("L1 QGBT", "L2 QGBT", "L3 QGBT"))
    for k in range(3):
        fa.fio(tcs[k].term("s"), bus[(k, xs_tc[k])].term("n"), potencia=True, marca="PT")
    fa.texto(200, 244, f"BARRAMENTO DO QGBT {V:g} V – Ik3 {calc['curto']['Ik_ka']:g} kA, ip {calc['curto']['ip_ka']:g} kA (existente)", 7, "#555555")
    for j, (g, x0) in enumerate(zip(feeds, x0s)):
        c = g["cabo"]
        jj = gabs.index(g) + 1
        qf = fa.el("disjonct-m_3f", x0, 330, f"-QF{jj}", inf(f"-QF{jj}", f"Ir {g['Ir_qgbt']:.0f} A"))
        for k in range(3):
            fa.fio(bus[(k, x0 + 20 * (k - 1))].term("n"), qf.term("n", k), potencia=True, marca="PT")
        ult = [qf.term("s", k) for k in range(3)]
        if tc.get("auxiliar"):
            for k in range(3):
                xa = x0 - 70 + 70 * k
                ta = fa.el("tore1", xa, 420, f"-TA{jj}.{k + 1}", inf(f"-TA{jj}.{k + 1}", tc["relacao_aux"]))
                fa.fio(ult[k], ta.term("n"), potencia=True, marca="PT", ym=385)
                for j_, nm in enumerate(("S1", "S2")):
                    tt = ta.term("e", j_)
                    nn = fa.no(tt[1] + 14, tt[2], pot=f"TCA{jj}-L{k + 1}-{nm}")
                    fa.fio(tt, nn.term("n"), marca="PT", secao="2,5")
                ult[k] = ta.term("s")
            fa.texto(x0 - 90, 470, f"TC auxiliares {tc['relacao_aux']} (oposição)", 6, "#00a000")
        cb = fa.el("cabo3", x0, 520, f"-W1{jj}", dict(designation=f"Alimentador do {_ng(gabs[jj - 1], jj)}", dados=""))
        for k in range(3):
            fa.fio(ult[k], cb.term("n", k), potencia=True, marca="PT", ym=490)
        npe = fa.no(x0 + 40, 480, barra="PE QGBT")
        fa.fio(npe.term("n"), cb.term("n", 3), cor=PE_COR, marca="VD/AM", potencia=True)
        for k in range(3):
            nn = fa.no(x0 + 20 * (k - 1), 590, pot=f"ALIM{jj}-L{k + 1}")
            fa.fio(cb.term("s", k), nn.term("n"), potencia=True, marca="PT", secao=f"{c['paralelos']}×{c['secao']}")
        nn = fa.no(x0 + 40, 590, pot=f"ALIM{jj}-PE")
        fa.fio(cb.term("s", 3), nn.term("n"), cor=PE_COR, marca="VD/AM", secao=f"{c['pe']:g}", potencia=True)
        fa.texto(x0 - 60, 606, f"{c['paralelos']} × {c['secao']} mm² + PE {c['pe']:g} – {c['L_m']:g} m – ΔU {_f(c['dU_pct'], 2)} %", 6.5, "#555555")
        fa.texto(x0 - 60, 616, f"→ {_ng(g, jj).upper()} ({g['geral']['tag']} {g['geral']['In']} A)", 7, "#00a000")
    fa.ret(20, 60, W_PX - 40, 420, "+QGBT (cliente – existente)")

    # ------------------------------------------------------------------ força, comando e sinalização por gabinete
    alim_de = {}
    for jj, g in enumerate(gabs, start=1):
        alim_de[jj] = jj if g.get("cabo") else 1
    mod_tags = []
    from .. import painel_ativo as _PA
    bm = _PA.montagem_fab(ped).get("bornes_modulo") or {}          # v1.49.7 (auditoria C2/C3): nomes reais dos bornes do módulo
    b_run = dict(zip(("13", "14"), bm.get("operando") or ("13", "14")))
    b_flt = dict(zip(("13", "14"), bm.get("falha") or ("23", "24")))
    for jj, g in enumerate(gabs, start=1):
        n = g["n"]
        q0 = g["geral"]["tag"]
        tags_mod = [f"-U{jj}.{i + 1}" for i in range(n)]
        mod_tags += [(jj, t) for t in tags_mod]
        grupos = [list(range(i, min(i + 5, n))) for i in range(0, n, 5)]
        for gi, grp in enumerate(grupos):
            ff = Q.folio(f"Força – {_ng(g, jj)}" + (f" ({gi + 1})" if len(grupos) > 1 else ""), f"FORCA{jj}")
            ys = (190, 202, 214)
            nomes = (f"-W{jj}:L1", f"-W{jj}:L2", f"-W{jj}:L3")
            xs_m = [430 + 125 * k for k in range(len(grp))]
            taps = {(k, x + 20 * (k - 1)) for x in xs_m for k in range(3)}
            if gi == 0:
                taps |= {(k, 80 + 20 * (k - 1)) for k in range(3)} | {(k, 200 + 20 * (k - 1)) for k in range(3)}
            bus = _bus(ff, ys, taps, nomes)
            pe_x = []
            if gi == 0:
                a = alim_de[jj]
                q = ff.el("disjonct-m_3f", 80, 100, q0, inf(q0, f"{g['geral']['In']} A Icu {pr['geral']['Icu_ka']} kA, " + _ajuste_geral(g, calc, curto=True) + (" + MN" if cmd_ext else "")))
                fu = ff.el("sectionneur_3_fusibles", 330, 100, f"-F{jj}2", inf(f"-F{jj}2", "3 × 2 A gG")) if cmd_ext else None
                for k in range(3):
                    na = ff.no(60 + 20 * k, 40, pot=f"ALIM{a}-L{k + 1}")
                    ff.fio(na.term("n"), q.term("n", k), potencia=True, marca="PT")
                    ff.fio(q.term("s", k), bus[(k, 60 + 20 * k)].term("n"), potencia=True, marca="PT")
                    # v1.49.7 (auditoria B3): comando tirado ANTES do geral – a bobina de mínima precisa de tensão para o geral fechar
                    if not cmd_ext:
                        continue
                    nl = ff.no(310 + 20 * k, 58 - 6 * k)
                    ff.fio(na.term("n"), nl.term("n"), marca="VM", secao="2,5")
                    ff.fio(nl.term("n"), fu.term("n", k), marca="VM", secao="2,5")
                    nn = ff.no(310 + 20 * k, 165, pot=f"CMD{jj}-L{k + 1}")
                    ff.fio(fu.term("s", k), nn.term("n"), marca="VM", secao="1,5")
                if cmd_ext:
                  ff.texto(380, 90, "comando e bobina de mínima alimentados ANTES do geral: continuam energizados com o geral aberto –", 5.5, "#c62828")
                  ff.texto(380, 100, "placa de advertência na porta e nos bornes (IEC 60204-1 §5.3.5, circuitos excetuados)", 5.5, "#c62828")
                  ff.texto(380, 150, "→ comando (L3: reserva / medição de tensão)", 6, "#00a000")
                else:
                  ff.texto(380, 90, "sem comando externo: liga/desliga, alarmes e comunicação pela IHM do fabricante", 6, "#555555")
                ff.texto(4, 24, f"← alimentador -W1{a} (folha ALIM)", 6.5, "#00a000")
                npe = ff.no(150, 40, pot=f"ALIM{a}-PE")
                pe_x.append((150, npe))
                # v1.49.7 (auditoria B4): DPS com fusível de retaguarda (IEC 61643-12) – o cabo de 16 mm² fica protegido
                if cmd_ext:
                    fd = ff.el("sectionneur_3_fusibles", 200, 290, f"-F{jj}4", inf(f"-F{jj}4", "gG – máx. do fabricante do DPS"))
                    dps = ff.el("dps3", 200, 420, f"-F{jj}1", inf(f"-F{jj}1"))
                    for k in range(3):
                        ff.fio(bus[(k, 180 + 20 * k)].term("n"), fd.term("n", k), marca="PT", secao="16", potencia=True)
                        ff.fio(fd.term("s", k), dps.term("n", k), marca="PT", secao="16", potencia=True)
                    pe_x.append((200, dps.term("s")))
            for k_, i in enumerate(grp):
                x = xs_m[k_]
                u = ff.el("ahf_mod", x, 470, tags_mod[i], inf(tags_mod[i], f"{m['corrente_a']:g} A"))          # v1.53.1: N+1 ativo – nenhum módulo é "reserva"
                if pr.get("por_modulo", True):
                    tq = f"-Q{jj}.{i + 1}"
                    qm = ff.el("disjonct-m_3f", x, 300, tq, inf(tq, f"{pr['modulo']['In']} A"))
                    for k in range(3):
                        ff.fio(bus[(k, x + 20 * (k - 1))].term("n"), qm.term("n", k), potencia=True, marca="PT", secao=s_mod)
                        ff.fio(qm.term("s", k), u.term("n", k), potencia=True, marca="PT", secao=s_mod)
                else:                       # v1.49.6: sem disjuntor por módulo – ramal direto do barramento (fusível interno do módulo)
                    for k in range(3):
                        ff.fio(bus[(k, x + 20 * (k - 1))].term("n"), u.term("n", k), potencia=True, marca="PT", secao=s_mod)
                pe_x.append((x + 56, u.term("n", 3)))
            xs_pe = sorted({x for x, _ in pe_x})
            prev, nos_pe = None, {}
            for x in sorted({30, W_PX - 20} | set(xs_pe)):
                n_ = ff.no(x, 600, barra=_pe_tag(pn, g, jj))
                nos_pe[x] = n_
                if prev is not None:
                    ff.fio(prev.term("n"), n_.term("n"), cor=PE_COR, marca="VD/AM", potencia=True)
                prev = n_
            ff.texto(4, 596, f"{_pe_tag(pn, g, jj)} BARRA PE", 7, PE_COR)
            for x, t in pe_x:
                tt = t.term("n") if hasattr(t, "term") else t
                ff.fio(tt, nos_pe[x].term("n"), cor=PE_COR, marca="VD/AM", secao=_pe_r(calc, s_mod) if x > 400 else "", potencia=True)
            ff.texto(430, 580, f"Ramal: {s_mod} mm² Cu flexível 90 °C (PE {_pe_r(calc, s_mod)} mm²) · "
                               + (f"MCCB {pr['modulo']['In']} A Icu {pr['modulo']['Icu_ka']} kA · " if pr.get("por_modulo", True) else
                                  f"sem disjuntor por módulo (fusível interno; curto protegido pelo geral {q0}) · ")
                               + f"Ik3 no barramento {g.get('Ik_gab_ka', '–')} kA", 6.5, "#555555")
        # ---------------- comando
        if not cmd_ext and not _ihm_aqui(gabs, jj):
            continue                                # v1.52.0: 2º alimentador do mesmo gabinete – a IHM é a do 1º
        if not cmd_ext:                             # v1.50.0 (REQ-ATV-025): só a IHM, alimentada em 24 Vcc por um módulo
            from .. import painel_ativo as _PAi
            fc = Q.folio("IHM do painel" if _PAi.n_fisicos(pn) == 1 else f"IHM – gabinete {g.get('coluna', jj)}", f"COMANDO{jj}")
            p24, m24 = fc.no(330, 300, pot=f"24V-{jj}+"), fc.no(350, 300, pot=f"24V-{jj}-")
            fc.texto(250, 280, f"← 24 Vcc do módulo {tags_mod[0]} (um módulo só, sem paralelar fontes – manual do fabricante; geral dele aberto → IHM apaga)", 6.5, "#00a000")
            a1 = fc.el("ihm", 380, 420, f"-A{jj}1", inf(f"-A{jj}1"))
            fc.fio(p24.term("n"), a1.term("n", 0), marca="VM", secao="0,75")
            fc.fio(m24.term("n"), a1.term("n", 1), marca="AZ", secao="0,75")
            for k_, nm in enumerate(("A", "B", "G")):
                nn = fc.no(a1.term("s", k_)[1], 585, pot=f"RS485-{jj}-{nm}")
                fc.fio(a1.term("s", k_), nn.term("n"), marca="BR", secao="0,5")
            fc.texto(250, 605, "→ RS485-1 (7A/8B) para os módulos (folha COMUNICAÇÃO)", 6, "#00a000")
            if _ihm_aqui(gabs, jj):                 # v1.53.2 (auditoria executivo): porta 2 da IHM → bornes -X?4 (supervisório)
                for k_ in range(3):
                    bx = fc.el("borne_continuite", 380 + 40 + 20 * k_, 650, f"-X{jj}4:{k_ + 1}", inf(f"-X{jj}4"))
                    fc.fio(a1.term("s", 3 + k_), bx.term("n"), marca="BR", secao="0,5")
            fc.texto(250, 520, f"RS485-2 (4A/9B) Modbus RTU escravo, endereço {10 + jj} → -X{jj}4 → supervisório (opção: Ethernet Modbus TCP → -X{jj}6)", 6.5, "#00a000")
            _uma = _PA0.n_fisicos(pn) == 1
            # a folha da IHM é desenhada antes de todos os módulos entrarem em mod_tags → conta pelo cálculo dos alimentadores
            _mods_aqui = [None] * (sum(g_["n"] for g_ in gabs) if _uma else sum(g_["n"] for g_ in gabs if g_.get("coluna") == g.get("coluna")))
            if sic:
                _lin = [f"Módulos SiC: compensam juntos pela CAN (TC só no módulo mestre {mod_tags[0][1]}, regra do fabricante dos módulos).",
                        (f"Uma IHM ({f'-A{jj}1'}) para os {len(_mods_aqui)} módulos do painel (RS485-1 em cadeia única, folha COMUNICAÇÃO);"
                         if _uma else "Uma IHM por gabinete físico (RS485-1 aos módulos do gabinete);"),
                        ("o supervisório lê a IHM pela RS485-2 ou Ethernet (Modbus)." if _uma else
                         "o supervisório lê as IHMs pela RS485-2 ou Ethernet, cada uma num endereço."),
                        "PREMISSA: a IHM fica só na RS485-1 e a CAN só entre os módulos (a confirmar com o fabricante)."]
            else:
                _lin = [("Uma IHM para todos os módulos do painel" if _uma else "Uma IHM por gabinete físico")
                        + " (até 8 módulos por IHM, conforme o manual do módulo), RS485-1 em cadeia;",
                        ("o supervisório lê a IHM pela RS485-2 ou Ethernet (Modbus)." if _uma else
                         "o supervisório lê todas as IHMs pela RS485-2/Ethernet, cada uma num endereço; as IHMs não são ligadas entre si."),
                        "Todos os módulos compensam juntos pelo mesmo jogo de TC."]
            for k_l, t_l in enumerate(_lin):
                fc.texto(60, 140 + 11 * k_l, t_l, 6.5, "#555555")
            fc.texto(60, 110, "Sem comando externo (padrão do fabricante): liga/desliga, alarmes, falhas e comunicação com o supervisório", 7, "#555555")
            _gs = [g_["geral"]["tag"] for g_ in gabs]
            fc.texto(60, 120, "pela IHM; isolamento de cada alimentador pela manopla do seu disjuntor geral ("
                     + (" e ".join([", ".join(_gs[:-1]), _gs[-1]]) if len(_gs) > 1 else _gs[0]) + ").", 7, "#555555")
            fc.ret(300, 330, 200, 160, "+PORTA")
            continue
        fc = Q.folio(f"Comando – {_ng(g, jj)}", f"COMANDO{jj}")
        n1 = fc.no(60, 40, pot=f"CMD{jj}-L1")
        n2 = fc.no(100, 40, pot=f"CMD{jj}-L2")
        fc.texto(4, 24, f"← fusíveis -F{jj}2 (folha força)", 6.5, "#00a000")
        trc = fc.el("transfo_mono", 80, 120, f"-T{jj}1", inf(f"-T{jj}1"))
        fc.fio(n1.term("n"), trc.term("n", 0), marca="VM", secao="1,5")
        fc.fio(n2.term("n"), trc.term("n", 1), marca="VM", secao="1,5")
        f3 = fc.el("disjonct-m_2f", 85, 230, f"-F{jj}3", inf(f"-F{jj}3", f"{calc['comando']['dj_sec_a']} A C"))
        fc.fio(trc.term("s", 0), f3.term("n", 0), marca="VM", secao="1,5")
        fc.fio(trc.term("s", 1), f3.term("n", 1), marca="AZ", secao="1,5")
        xs_c = [75, 180, 280, 340, 360, W_PX - 20]
        rL = _trilho(fc, 300, xs_c, f"L230-{jj}", f"L 230 V (-T{jj}1)", "VM")
        rN = _trilho(fc, 620, [95, 180, 280, 340, W_PX - 20], f"N230-{jj}", f"N 230 V (-T{jj}1)", "AZ")
        fc.fio(f3.term("s", 0), rL[75].term("n"), marca="VM", secao="1,5")
        fc.fio(f3.term("s", 1), rN[95].term("n"), marca="AZ", secao="1,5")
        s0 = fc.el("arret_urgence_verrou", 180, 380, f"-S{jj}0", inf(f"-S{jj}0"))
        fc.fio(rL[180].term("n"), s0.term("n"), marca="VM", secao="1,5")
        mn = fc.el("bobine3", 180, 510, q0 + ":MN", dict(designation=f"Bobina de mínima tensão do {q0}", dados="MN 230 V"))
        fc.fio(s0.term("s"), mn.term("n"), marca="VM", secao="1,5", num=f"{jj}01")
        fc.fio(mn.term("s"), rN[180].term("n"), marca="AZ", secao="1,5")
        fc.texto(110, 605, "emergência abre o geral pela bobina de mínima tensão (falha segura – IEC 60204-1 §10.7)", 6, "#555555")
        h1 = fc.el("lampe2", 280, 450, f"-H{jj}1", inf(f"-H{jj}1"))
        fc.fio(rL[280].term("n"), h1.term("n"), marca="VM", secao="1,5")
        fc.fio(h1.term("s"), rN[280].term("n"), marca="AZ", secao="1,5")
        g1 = fc.el("fonte24", 380, 400, f"-G{jj}1", inf(f"-G{jj}1"))
        fc.fio(rL[360].term("n"), g1.term("n", 0), marca="VM", secao="1,5")
        fc.fio(rN[340].term("n"), g1.term("n", 1), marca="AZ", secao="1,5", ym=350)
        a1 = fc.el("ihm", 380, 520, f"-A{jj}1", inf(f"-A{jj}1"))
        fc.fio(g1.term("s", 0), a1.term("n", 0), marca="VM", secao="0,75")
        fc.fio(g1.term("s", 1), a1.term("n", 1), marca="AZ", secao="0,75")
        for k_, nm in enumerate(("A", "B", "G")):
            nn = fc.no(a1.term("s", k_)[1], 585, pot=f"RS485-{jj}-{nm}")
            fc.fio(a1.term("s", k_), nn.term("n"), marca="BR", secao="0,5")
        fc.texto(430, 590, "→ RS485 para os módulos (folha COMUNICAÇÃO)", 6, "#00a000")
        fc.ret(140, 330, 330, 245, "+PORTA")
        # ---------------- sinalização e alarmes
        fs = Q.folio(f"Sinalização e alarmes – {_ng(g, jj)}", f"COMANDO{jj}")
        sp = 46 if n <= 4 else 38
        xr = [60 + sp * i for i in range(n)]
        xh2 = xr[-1] + 60
        x0f = xh2 + 70
        n_sd = n if pr.get("por_modulo", True) else 0          # v1.49.6: sem disjuntor por módulo, sem contato SD por módulo
        xf = [x0f + sp * i for i in range(2 + n_sd + n)]          # v1.49.7: + contato SD do geral (desarme do geral = falha)
        xh3, xk1, xc = xf[-1] + 50, xf[-1] + 110, xf[-1] + 170
        rL = _trilho(fs, 40, xr + xf + [xh2, xh3, xk1, xc, 30, W_PX - 20], f"L230-{jj}", "L 230 V", "VM")
        rN = _trilho(fs, 620, [xh2, xh3, xk1, 30, W_PX - 20], f"N230-{jj}", "N 230 V", "AZ")
        jr = []
        for i, x in enumerate(xr):
            ct = fs.el("con_simple", x, 150, tags_mod[i], dict(contato="-".join(b_run.values()), dados="operando"), chave="run")
            ct.bornes = b_run
            fs.fio(rL[x].term("n"), ct.term("n"), marca="VM", secao="1,5")
            nd = fs.no(x, 230)
            fs.fio(ct.term("s"), nd.term("n"), marca="VM", secao="1,5")
            jr.append(nd)
        ndh2 = fs.no(xh2, 230)
        jr.append(ndh2)
        for a_, b_ in zip(jr, jr[1:]):
            fs.fio(a_.term("n"), b_.term("n"), marca="VM", secao="1,5", num=f"{jj}10")
        h2 = fs.el("lampe2", xh2, 400, f"-H{jj}2", inf(f"-H{jj}2"))
        fs.fio(ndh2.term("n"), h2.term("n"), marca="VM", secao="1,5", num=f"{jj}10")
        fs.fio(h2.term("s"), rN[xh2].term("n"), marca="AZ", secao="1,5")
        fs.texto(40, 280, f"operando: contato {'-'.join(b_run.values())} de cada módulo (em paralelo)", 6, "#555555")
        jf = []
        bt = fs.el("thermostat_01", xf[0], 150, f"-B{jj}1", inf(f"-B{jj}1", "50 °C"))
        sd0 = fs.el("con_simple", xf[1], 150, q0, dict(contato="SD 91-94", dados="disparo do geral"), chave="sd0")
        sd0.bornes = {"13": "91", "14": "94"}
        lst = [bt, sd0] + [fs.el("con_simple", xf[2 + i], 150, f"-Q{jj}.{i + 1}", dict(contato="SD 91-94", dados="disparo"), chave="sd")
                           for i in range(n_sd)] + \
              [fs.el("con_simple", xf[2 + n_sd + i], 150, tags_mod[i], dict(contato="-".join(b_flt.values()), dados="falha"), chave="flt")
               for i in range(n)]
        for ct in lst[2:2 + n_sd]:
            ct.bornes = {"13": "91", "14": "94"}
        for ct in lst[2 + n_sd:]:
            ct.bornes = b_flt
        for x, ct in zip(xf, lst):
            fs.fio(rL[x].term("n"), ct.term("n"), marca="VM", secao="1,5")
            nd = fs.no(x, 230)
            fs.fio(ct.term("s"), nd.term("n"), marca="VM", secao="1,5")
            jf.append(nd)
        nd3, ndk = fs.no(xh3, 230), fs.no(xk1, 230)
        jf += [nd3, ndk]
        for a_, b_ in zip(jf, jf[1:]):
            fs.fio(a_.term("n"), b_.term("n"), marca="VM", secao="1,5", num=f"{jj}20")
        h3 = fs.el("lampe2", xh3, 400, f"-H{jj}3", inf(f"-H{jj}3"))
        fs.fio(nd3.term("n"), h3.term("n"), marca="VM", secao="1,5", num=f"{jj}20")
        fs.fio(h3.term("s"), rN[xh3].term("n"), marca="AZ", secao="1,5")
        k1 = fs.el("bobine3", xk1, 400, f"-K{jj}1", inf(f"-K{jj}1"))
        fs.fio(ndk.term("n"), k1.term("n"), marca="VM", secao="1,5", num=f"{jj}20")
        fs.fio(k1.term("s"), rN[xk1].term("n"), marca="AZ", secao="1,5")
        fs.texto(x0f - 10, 280, "falha: termostato 50 °C, disparo do geral (SD)" + (", dos MCCB dos módulos (SD)" if n_sd else "")
                 + f" e falha dos módulos ({'-'.join(b_flt.values())}), em paralelo", 6, "#555555")
        kc = fs.el("con_simple", xc, 400, f"-K{jj}1", dict(contato="13-14", dados="alarme BMS"), chave="aux")
        Q.ligar(kc, k1)
        x31 = fs.el("borne_continuite", xc, 320, f"-X{jj}3:1", inf(f"-X{jj}3"))
        x32 = fs.el("borne_continuite", xc, 480, f"-X{jj}3:2", inf(f"-X{jj}3"))
        fs.fio(x31.term("s"), kc.term("n"), marca="CZ", secao="1,5")
        fs.fio(kc.term("s"), x32.term("n"), marca="CZ", secao="1,5")
        fs.texto(xc - 40, 300, "→ BMS (contato seco)", 6, "#00a000")

    # ------------------------------------------------------------------ laço de TC (medição)
    todos = mod_tags[:1] if sic else mod_tags       # v1.51.0: SiC – o laço de TC entra só no módulo mestre
    chunks = [todos[i:i + 8] for i in range(0, len(todos), 8)]
    for ci, ch in enumerate(chunks):
        fm = Q.folio("Medição – laço de TC dos módulos" + (f" ({ci + 1}/{len(chunks)})" if len(chunks) > 1 else ""), "MEDICAO")
        for p in range(3):
            yf, yr = 70 + 190 * p, 70 + 190 * p + 90
            if ci == 0:
                n_s1 = fm.no(40, yf, pot=f"TC-L{p + 1}-S1")
                n_s2 = fm.no(40, yr, pot=f"TC-L{p + 1}-S2")
                fm.texto(4, yf - 8, f"-T{p + 1} {tc['relacao']} (QGBT) L{p + 1}", 6.5, "#00a000")
                xa = fm.el("borne_continuite", 110, yf, f"-X1:{2 * p + 1}", inf("-X1"), ori=1)
                xb = fm.el("borne_continuite", 110, yr, f"-X1:{2 * p + 2}", inf("-X1"), ori=1)
                fm.fio(n_s1.term("n"), xa.term("w"), marca="PT", secao=s_tc)
                fm.fio(n_s2.term("n"), xb.term("w"), marca="PT", secao=s_tc)
                prev_f, prev_r = xa.term("e"), xb.term("e")
                xk = 170
                if tc.get("auxiliar"):
                    for jj, g in enumerate(gabs, start=1):
                        if not g.get("cabo"):
                            continue
                        nf, nr = fm.no(xk, yf), fm.no(xk, yr)
                        fm.fio(prev_f, nf.term("n"), marca="PT", secao=s_tc)
                        fm.fio(prev_r, nr.term("n"), marca="PT", secao=s_tc)
                        ta = fm.el("tc_sec", xk, (yf + yr) / 2, f"-TA{jj}.{p + 1}", dict(designation="TC auxiliar (secundário)",
                                                                                         dados=tc["relacao_aux"]))
                        fm.fio(nf.term("n"), ta.term("n"), marca="PT", secao="2,5")
                        fm.fio(ta.term("s"), nr.term("n"), marca="PT", secao="2,5")
                        prev_f, prev_r = nf.term("n"), nr.term("n")
                        xk += 55
                    fm.texto(160, yr + 18, "TC auxiliares em OPOSIÇÃO: S2 no fio que sai do S1 do principal", 5.5, "#c62828")
            else:
                prev_f = fm.no(40, yf, pot=f"LACO{ci}-L{p + 1}-F").term("n")
                prev_r = fm.no(40, yr, pot=f"LACO{ci}-L{p + 1}-R").term("n")
                xk = 120
            step = min(95, (W_PX - 80 - xk - 40) / max(len(ch), 1))
            for i, (jj, tg) in enumerate(ch):
                x = xk + 40 + step * i
                ci_ = fm.el("ct_in", x, yf, tg, dict(designation="Entrada de TC do módulo", dados=f"I{'abc'[p]} S1→S2"), chave=f"ct{p}")
                ci_.bornes = dict(zip(("S1", "S2"), (bm.get("ct") or [])[p] if len(bm.get("ct") or []) > p
                                      else (f"S1-L{p + 1}", f"S2-L{p + 1}")))
                fm.fio(prev_f, ci_.term("w"), marca="PT", secao=s_tc)
                prev_f = ci_.term("e")
            if ci < len(chunks) - 1:
                nf = fm.no(W_PX - 40, yf, pot=f"LACO{ci + 1}-L{p + 1}-F")
                nr = fm.no(W_PX - 40, yr, pot=f"LACO{ci + 1}-L{p + 1}-R")
                fm.fio(prev_f, nf.term("n"), marca="PT", secao=s_tc)
                fm.fio(nr.term("n"), prev_r, marca="PT", secao=s_tc)
            else:
                xe = min(W_PX - 40, xk + 40 + step * len(ch))
                ne = fm.no(xe, yf)
                nr = fm.no(xe, yr)
                fm.fio(prev_f, ne.term("n"), marca="PT", secao=s_tc)
                fm.fio(ne.term("n"), nr.term("n"), marca="PT", secao=s_tc)
                fm.fio(nr.term("n"), prev_r, marca="PT", secao=s_tc)
        fm.texto(40, 620, (f"SiC: TC SÓ no módulo mestre {todos[0][1]}; os outros {len(mod_tags) - 1} recebem a referência pela CAN (folha COMUNICAÇÃO) "
                           f"(regra do fabricante dos módulos) – cabo par trançado blindado " if sic else
                           f"Laço único de TC passando por TODOS os {len(todos)} módulos (S1 → S2 em série) – cabo par trançado blindado ")
                          + 
                          f"2 × {s_tc} mm², blindagem aterrada só no painel; -X1 bornes seccionáveis com curto (nunca abrir o secundário "
                          f"com carga). Carga {calc['tc']['va']} VA → TC {calc['tc']['va_n']} VA.", 6, "#555555")

    # ------------------------------------------------------------------ comunicação RS485
    fr = Q.folio("Comunicação RS485 / Modbus e endereços", "COMUNICACAO")
    from .. import painel_ativo as PA
    mt_ = PA.montagem_fab(ped)
    # v1.53.1 (auditoria RFQ 3/14): UMA cadeia RS485 por gabinete FÍSICO, começando na IHM do 1º alimentador desse gabinete;
    # endereços 1…N contínuos com as chaves DIP do catálogo (rotulo_endereco), iguais ao 2D/3D
    cadeias = {}
    for jj, g in enumerate(gabs, start=1):
        cadeias.setdefault(g.get("coluna") or jj, []).append(jj)
    k_end = 0
    for ic, (col, jjs) in enumerate(cadeias.items()):
        j0 = jjs[0]
        mods_c = [(jj, i) for jj in jjs for i in range(gabs[jj - 1]["n"])]
        y = 90 + 150 * ic
        nA = fr.no(40, y, pot=f"RS485-{j0}-A")
        fr.texto(4, y - 8, f"IHM -A{j0}1 (A/B/G)", 6.5, "#00a000")
        prev = nA.term("n")
        stp_r = min(120, (W_PX - 220) / max(len(mods_c), 1))
        for k_, (jj, i) in enumerate(mods_c):
            x = 140 + stp_r * k_
            r = fr.el("rs485", x, y, f"-U{jj}.{i + 1}", dict(designation="Porta RS485 do módulo",
                                                            dados=f"end. {PA.rotulo_endereco(mt_, k_end + 1)}"), chave="485")
            r.bornes = {"IN": "485-IN", "OUT": "485-OUT"}   # v1.53.1 (achado 9): RS485 ≠ CAN na lista de conexões
            fr.fio(prev, r.term("w"), marca="BR", secao="0,5")
            prev = r.term("e")
            k_end += 1
        fr.texto(140 + stp_r * len(mods_c) - 70, y + 24, "120 Ω no último", 6, "#c62828")
        fr.texto(56, y + 64, f"-A{j0}1 porta 2 (Modbus RTU/TCP) → -X{j0}4 (folha da IHM) → BMS do cliente", 6.5, "#00a000")
    if sic:                                          # v1.51.0: barramento CAN de paralelo entre TODOS os módulos (todos os gabinetes)
        yc = 90 + 150 * len(cadeias)
        fr.texto(4, yc - 8, "CAN (paralelo SiC)", 6.5, "#00a000")
        prev = fr.no(40, yc, pot="CAN-H/L").term("n")
        stp = min(110, (W_PX - 200) / max(len(mod_tags), 1))
        for i, (jj, tg) in enumerate(mod_tags):
            r = fr.el("rs485", 120 + stp * i, yc, tg, dict(designation="Porta CAN do módulo", dados=("mestre (TC)" if i == 0 else "escravo")),
                      chave="can")
            r.bornes = {"IN": "CAN-IN", "OUT": "CAN-OUT"}
            fr.fio(prev, r.term("w"), marca="BR", secao="0,5")
            prev = r.term("e")
        fr.texto(120 + stp * len(mod_tags) - 60, yc + 24, "120 Ω nas pontas", 6, "#c62828")
        fr.texto(40, yc + 44, ("CAN em cadeia única por todos os módulos, inclusive entre gabinetes" if len(cadeias) > 1 else
                               f"CAN em cadeia única pelos {len(mod_tags)} módulos, dentro do gabinete")
                 + " (2 pares trançados com blindagem geral 0,5 mm², 120 Ω nas pontas); o TC entra só no mestre", 6.5, "#555555")
        # v1.53.4 (auditoria): nomes das portas do desenho = bornes das listas/etiquetas
        fr.texto(40, yc + 68, "Bornes: 485-IN/485-OUT = borne 7A/8B do módulo (mesmo borne, ponteira dupla); CAN-IN = CAN1, CAN-OUT = CAN2 "
                 "(PREMISSA até o manual). Nesta linha o símbolo de porta serial é a porta CAN.", 6.5, "#555555")
        fr.texto(40, yc + 55, "(pinagem e terminação conforme o manual do módulo; terminação na porta CAN livre de cada ponta).", 6.5, "#555555")
    # v1.54.0 (banca 06 8.1/8.2): blindagem nas 2 pontas dentro do painel (critério único com o executivo) e terminação RS485 nas 2 pontas
    fr.texto(40, 600, "Par trançado blindado 2 × 0,5 mm² + GND (RS485), em canaleta separada da força; dentro do painel a blindagem vai às "
                      "2 pontas de cada trecho (abraçadeira 360°, PREMISSA até o manual do módulo); 120 Ω nas 2 pontas (último módulo e "
                      "porta da IHM). Endereço não pode repetir no mesmo sistema (manual do fabricante).", 6.5, "#555555")
    _virgula(Q)                                       # v1.53.1: vírgula decimal em todos os textos PT do esquema
    for k, f in enumerate(Q.folios):
        ind.texto(80, 70 + 20 * k, f"{f.n:>3}   {f.titulo}", 10)
        ind.texto(640, 70 + 20 * k, "=" + f.funcao + " +PAINEL", 8, "#555555")
    return Q


def dispositivos(ped, res, pn, calc, cod, versao):
    """Lista de peças, bornes e cabos (ProjetoEletrico) – descrições pelos cálculos (fonte única)."""
    from .folha import ProjetoEletrico
    esc, m, pr, tc = res["escolha"], res["escolha"]["modulo"], pn["protecao"], pn["tc"]
    V = ped.tensao_v
    gabs = calc["gabinetes"]
    from .. import painel_ativo as _PAd
    P = ProjetoEletrico(ped.cliente or "–", f"Filtro ativo {esc['I_total']:.0f} A {V:g} V", f"ESQ-{cod}",
                        f"{_dt.date.today():%d/%m/%Y}", versao)
    icu = pr["geral"]["Icu_ka"]
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    P.dispositivo("-QF0", "Disjuntor de entrada do QGBT (existente – cliente)", "cliente", "não cotar", 1, grupo="Cliente / instalação (não cotar)")
    for k in range(3):
        P.dispositivo(f"-T{k + 1}", f"TC {tc['relacao']} classe 0,5 FS5 {calc['tc']['va_n']} VA, Ith ≥ {_ka_cima(calc['curto']['Ik_ka'])} kA 1 s, "
                                    f"Idyn ≥ {math.ceil(float(calc['curto']['ip_ka']) - 1e-9):.0f} kA, "
                                    f"núcleo partido/janela p/ barramento do QGBT (fase L{k + 1})", "instaladora", "não cotar", 1,
                      grupo="Cliente / instalação (não cotar)")
    for jj, g in enumerate(gabs, start=1):
        if g.get("cabo"):
            _pl = str((getattr(ped, "unifilar_cliente", None) or {}).get("ponto_ligacao", "")).lower()
            if "retirad" in _pl or "sem disjuntor" in _pl:      # v1.53.1: gaveta reserva sem disjuntor → disjuntor novo (instaladora)
                P.dispositivo(f"-QF{jj}", f"Disjuntor de saída do QGBT para o {_ng(g, jj)} – NOVO no chassi reserva existente, "
                                          f"fornecido e instalado pela instaladora; ajustar Ir = {g['Ir_qgbt']:.0f} A",
                              "instaladora", "não cotar", 1, grupo="Cliente / instalação (não cotar)")
            else:
                P.dispositivo(f"-QF{jj}", f"Disjuntor de saída do QGBT para o {_ng(g, jj)} (reserva existente) – ajustar Ir = "
                                          f"{g['Ir_qgbt']:.0f} A", "cliente", "não cotar", 1, grupo="Cliente / instalação (não cotar)")
            if tc.get("auxiliar"):
                for k in range(3):
                    P.dispositivo(f"-TA{jj}.{k + 1}", f"TC auxiliar {tc['relacao_aux']} classe 0,5 ≥ 5 VA ({_ng(g, jj)}, "
                                                      f"fase L{k + 1}) – secundário em OPOSIÇÃO", "instaladora", "não cotar", 1,
                                  grupo="Cliente / instalação (não cotar)")
    P.dispositivo("-X1", "Bornes seccionáveis com curto-circuito para TC (6 vias) – Phoenix URTK/S ou equiv.", "Phoenix (equiv.)",
                  "URTK/S", 6, grupo="Medição")
    s_mod = calc["ramal"]["secao"]
    for jj, g in enumerate(gabs, start=1):
        grp = _ng(g, jj)[0].upper() + _ng(g, jj)[1:]
        q0 = g["geral"]["tag"]
        P.dispositivo(q0, f"Disjuntor geral caixa moldada 3P {g['geral']['In']} A disparador eletrônico, Icu ≥ {icu} kA @ {V:g} V, "
                          + _ajuste_geral(g, calc) + ", "
                          + ("manopla rotativa na porta, bobina de mínima tensão MN 230 V, contatos OF + SD" if cmd_ext else
                             "manopla rotativa na porta"), "ABB/Schneider/WEG", "", 1, grupo=grp)
        if not cmd_ext and _ihm_aqui(gabs, jj):     # v1.50.0 (REQ-ATV-025): padrão do fabricante – só geral + IHM
            P.dispositivo(f"-A{jj}1", ("IHM 7\" dos módulos – fornecimento Electric (não cotar)" if _oculta(ped) else
                                       f"IHM 7\" do fabricante dos módulos ({ped.fabricante})")
                          + " – RS485 + porta para BMS, 24 Vcc de um módulo", _fab_mod(ped), "não cotar", 1, grupo=grp)
            P.dispositivo(f"-X{jj}4", "Bornes de passagem 2,5 mm² (Modbus BMS: A, B, GND)", "Phoenix (equiv.)", "", 3, grupo=grp)
            P.dispositivo(f"-X{jj}6", "Tomada RJ45 de passagem para trilho DIN, blindada (Modbus TCP da IHM para a supervisão)", "Phoenix (equiv.)", "", 1, grupo=grp)
        if not cmd_ext:
            for i in range(g["n"]):
                if pr.get("por_modulo", True):
                    P.dispositivo(f"-Q{jj}.{i + 1}", f"Disjuntor caixa moldada 3P {pr['modulo']['In']} A, Icu ≥ {pr['modulo']['Icu_ka']} kA",
                                  "ABB/Schneider/WEG", "", 1, grupo=grp)
                P.dispositivo(f"-U{jj}.{i + 1}", _desc_mod(ped, m, jj, i), _fab_mod(ped), m["modelo"], 1, grupo=grp)
            continue
        P.dispositivo(f"-F{jj}1", f"DPS classe II 3P+PE {V:g} V, In 20 kA, Imax 40 kA, Up ≤ 1,8 kV (IEC 61643-11)", "Phoenix/Clamper (equiv.)",
                      "", 1, grupo=grp)
        P.dispositivo(f"-F{jj}4", "Seccionador-fusível 3P com fusíveis gG de retaguarda do DPS, no valor MÁXIMO indicado pelo fabricante "
                                  "do DPS (IEC 61643-12)", "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-F{jj}2", "Seccionador-fusível 3P 10×38 com fusíveis 2 A gG (comando e medição de tensão), ligado ANTES do geral",
                      "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-T{jj}1", f"Transformador de comando {V:g}/230 V {calc['comando']['trafo_va']} VA isolador", "Rasatronic/Wise",
                      "", 1, grupo=grp)
        P.dispositivo(f"-F{jj}3", f"Disjuntor 2P {calc['comando']['dj_sec_a']} A curva C (230 V comando)", "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-S{jj}0", "Botão de emergência cogumelo Ø40 com trava, 1NF, Ø22 mm", "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-H{jj}1", "Sinaleiro LED branco 230 V Ø22 – PAINEL ENERGIZADO", "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-H{jj}2", "Sinaleiro LED verde 230 V Ø22 – FILTRO OPERANDO", "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-H{jj}3", "Sinaleiro LED vermelho 230 V Ø22 – FALHA", "WEG/Schneider (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-K{jj}1", "Relé de interface 230 Vca 1 reversível (alarme para o BMS)", "Finder/Phoenix (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-B{jj}1", "Termostato NA ajustável 0–60 °C (alarme 50 °C no topo do gabinete)", "Rittal/Finder (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-G{jj}1", "Fonte chaveada 230 Vca / 24 Vcc 2,5 A trilho DIN", "Phoenix/Mean Well (equiv.)", "", 1, grupo=grp)
        P.dispositivo(f"-A{jj}1", ("IHM 7\" dos módulos – fornecimento Electric (não cotar)" if _oculta(ped) else
                                   f"IHM 7\" do fabricante dos módulos ({ped.fabricante})") + " – RS485 + porta para BMS",
                      _fab_mod(ped), "não cotar", 1, grupo=grp)
        P.dispositivo(f"-X{jj}3", "Bornes de passagem 2,5 mm² (alarme BMS)", "Phoenix (equiv.)", "", 2, grupo=grp)
        P.dispositivo(f"-X{jj}4", "Bornes de passagem 2,5 mm² (Modbus BMS: A, B, GND)", "Phoenix (equiv.)", "", 3, grupo=grp)
        for i in range(g["n"]):
            if pr.get("por_modulo", True):
                P.dispositivo(f"-Q{jj}.{i + 1}", f"Disjuntor caixa moldada 3P {pr['modulo']['In']} A, Icu ≥ {pr['modulo']['Icu_ka']} kA, contato SD",
                              "ABB/Schneider/WEG", "", 1, grupo=grp)
            P.dispositivo(f"-U{jj}.{i + 1}", _desc_mod(ped, m, jj, i), _fab_mod(ped), m["modelo"], 1, grupo=grp)
    _ct = [list(x) for x in (_PAd.montagem_fab(ped).get("bornes_modulo") or {}).get("ct") or []] or [[f"S1-L{p + 1}", f"S2-L{p + 1}"] for p in range(3)]
    _mods = [f"-U{jj}.{i + 1}" for jj, g in enumerate(gabs, start=1) for i in range(g["n"])]
    _sic = bool(m.get("tc_so_mestre"))
    _aux = bool(tc.get("auxiliar"))
    for k in range(6):                              # v1.53.1 (auditoria RFQ 2ª rodada): destino real do borne (mestre ou 1º/último do laço)
        p_, s2 = k // 2, k % 2
        if _sic:
            para = f"{_mods[0]}:{_ct[p_][s2]} (mestre)"
        elif not s2:
            para = ("TC auxiliares → " if _aux else "") + f"{_mods[0]}:{_ct[p_][0]} (início do laço)"
        else:
            para = f"{_mods[-1]}:{_ct[p_][1]} (retorno do laço)"
        P.bornes.append(dict(regua="-X1", n=k + 1, fio="", de=f"-T{p_ + 1}:{('S1', 'S2')[s2]}", para=para,
                             funcao=f"TC fase L{p_ + 1} – seccionável com curto", folha=""))
    for jj, g in enumerate(gabs, start=1):
        if cmd_ext:
          P.bornes += [dict(regua=f"-X{jj}3", n=1, fio=f"{jj}30", de=f"-K{jj}1:13", para="BMS", funcao="alarme (contato seco NA)", folha=""),
                       dict(regua=f"-X{jj}3", n=2, fio=f"{jj}31", de=f"-K{jj}1:14", para="BMS", funcao="alarme (contato seco NA)", folha="")]
        for k, nm in (enumerate(("A", "B", "GND")) if _ihm_aqui(gabs, jj) else ()):
            P.bornes.append(dict(regua=f"-X{jj}4", n=k + 1, fio="", de=f"-A{jj}1:{('4A', '9B', 'G2')[k]}", para="BMS",
                                 funcao=f"Modbus RS485 {nm} (porta 2 da IHM)", folha=""))
        if not cmd_ext and _ihm_aqui(gabs, jj):     # v1.53.1 (3ª auditoria M2): RJ45 de passagem na régua e no DE/PARA
            P.bornes.append(dict(regua=f"-X{jj}6", n=1, fio="", de=f"-A{jj}1:ETH", para="BMS (Modbus TCP – opção)",
                                 funcao="Ethernet da IHM – tomada RJ45 de passagem (opção ao RS485)", folha=""))
        c = g.get("cabo")
        if c:
            P.cabos.append(dict(id=f"-W1{jj}", de=f"-QF{jj} (QGBT)", para=g["geral"]["tag"], tipo=f"0,6/1 kV XLPE 90 °C unipolar Cu, {c['paralelos']} por fase + PE",
                                secao=f"{c['secao']} (PE {c['pe']:g})", n_cond=3 * c["paralelos"] + c.get("n_pe", 1), comp_m=c["L_m"],
                                funcao=f"Alimentação do {_ng(gabs[jj - 1], jj)} – Iz {c['Iz']} A, ΔU {c['dU_pct']} %"))
            if tc.get("auxiliar"):
                P.cabos.append(dict(id=f"-W3{jj}", de=f"-TA{jj}.1…3 (QGBT)", para="-X1 (painel)", tipo="par trançado blindado",
                                    secao="2,5", n_cond=6, comp_m=calc["tc"]["L"], funcao="Secundários dos TC auxiliares"))
        if not cmd_ext and not _ihm_aqui(gabs, jj):
            continue                                # v1.53.1: 2º alimentador do mesmo gabinete – sem IHM, sem cabo ao BMS
        P.cabos.append(dict(id=f"-W5{jj}", de=(f"-X{jj}3/-X{jj}4" if cmd_ext else f"-X{jj}4"), para="BMS do cliente", tipo="blindado 0,6/1 kV",
                            secao=("1,5 / 0,5" if cmd_ext else "0,5"), n_cond=(5 if cmd_ext else 3), comp_m=50.0,
                            funcao=("alarme + Modbus" if cmd_ext else f"Modbus RTU da IHM -A{jj}1 (RS485-2, endereço {10 + jj})") + " (comprimento a confirmar)"))
    P.cabos.append(dict(id="-W20", de="-T1…T3 (QGBT)", para="-X1 (painel)", tipo="par trançado blindado 300/500 V", secao=f"{calc['tc']['secao']:g}",
                        n_cond=6, comp_m=calc["tc"]["L"], funcao=f"Secundários dos TC principais – carga {calc['tc']['va']} VA"))
    if not cmd_ext:                                 # v1.53.1 (achado 9): cabos INTERNOS de comunicação especificados (não "a especificar")
        _n = sum(g["n"] for g in gabs)
        P.cabos.append(dict(id="-W40", de="-A11", para=f"-U1.1 … -U{len(gabs)}.{gabs[-1]['n']}", tipo="2 pares trançados com blindagem geral 0,5 mm², 120 Ω (par 1 = A/B, "
                            "1 condutor do par 2 = GND)", secao="0,5", n_cond=3,
                            comp_m=round(1.5 + 0.6 * _n, 1), funcao="RS485-1 IHM → módulos, cadeia mão a mão (7A/8B), 120 Ω no último"))
        if m.get("tc_so_mestre"):
            P.cabos.append(dict(id="-W41", de=f"-U1.1", para=f"-U{len(gabs)}.{gabs[-1]['n']}", tipo="2 pares trançados com blindagem geral 0,5 mm², 120 Ω "
                                "(par 1 = H/L, 1 condutor do par 2 = GND) – ou o cabo que vier com os módulos",
                                secao="0,5", n_cond=3, comp_m=round(0.6 * _n, 1),
                                funcao="CAN de paralelo módulo a módulo (CAN1 → CAN2), 120 Ω nas 2 pontas"))
    from .. import painel_ativo as _PA1
    if _PA1.n_fisicos(pn) > 1:                       # v1.53.1: cabos ENTRE gabinetes só se houver mais de 1 gabinete físico
        if esc["modulo"].get("tc_so_mestre"):        # v1.51.0: SiC – entre gabinetes vai a CAN, não o laço de TC
            P.cabos.append(dict(id="-W21", de="gabinete 1", para="gabinete 2…", tipo="par trançado blindado", secao="0,5",
                                n_cond=2, comp_m=3.0, funcao="CAN de paralelo dos módulos SiC entre gabinetes"))
        else:
            P.cabos.append(dict(id="-W21", de="gabinete 1", para="gabinete 2…", tipo="par trançado blindado", secao=f"{calc['tc']['secao']:g}",
                                n_cond=6, comp_m=3.0, funcao="laço de TC entre gabinetes"))
        P.cabos.append(dict(id="-W22", de="-PE1", para="-PE2…", tipo="cabo Cu verde-amarelo 0,6/1 kV", secao=_pe_r(calc, calc["ramal"]["secao"]),
                            n_cond=1, comp_m=3.0, funcao="equipotencialização das barras PE dos gabinetes (IEC 61439-1 §8.4.3.2)"))
    _virgula(_QDummy(), P)
    return P


class _QDummy:
    folios = ()


def _fios_com(lin, gabs, sic, bm):
    """v1.53.1 (auditoria RFQ 2ª rodada, achado 9): o desenho traça a RS485 e a CAN em linha única (par blindado); a lista de
    conexões e as etiquetas saem CONDUTOR A CONDUTOR (A/B/GND, H/L/GND), com as terminações de 120 Ω e os 2 fios de 24 Vcc da IHM.
    Bornes do módulo: RS485-1 = 7A/8B (manual AHF V1.5.3 pág 149); CAN×2 por módulo (brochura SiC pág. 9-10) – nomes H/L/GND
    dos bornes CAN e o GND da RS485 conforme o manual do módulo (a confirmar no recebimento)."""
    import re as _re
    v24 = list(bm.get("v24") or ("24V", "GND"))
    out, uso = [], {}
    pin485 = lambda tg, c: ({"A": "A", "B": "B", "G": "G"} if tg.startswith("-A") else {"A": "7A", "B": "8B", "G": "GND-485"})[c]
    for l in lin:
        a, b = l["de"] or "", l["para"] or ""
        ihm = [x for x in (a, b) if _re.match(r"-A\d+1:A$", x)]
        is485 = bool(ihm) or any(":485-" in x for x in (a, b))
        iscan = any(":CAN-" in x for x in (a, b))
        if not (is485 or iscan) or ":" not in a or ":" not in b:
            out.append(l)
            continue
        ta, tb = a.split(":")[0], b.split(":")[0]
        for x in (a, b):
            uso.setdefault(("can" if iscan else "485", x.split(":")[0]), set()).add(x.split(":")[1])
        if iscan:
            pa = "CAN2" if a.endswith("OUT") else "CAN1"
            pb = "CAN2" if b.endswith("OUT") else "CAN1"
            conds = [("H", f"{pa}-H", f"{pb}-H", "CAN H"), ("L", f"{pa}-L", f"{pb}-L", "CAN L"), ("G", f"{pa}-GND", f"{pb}-GND", "CAN GND / blindagem")]
        else:
            conds = [(c_, pin485(ta, c_), pin485(tb, c_), f"RS485-1 {nm_}") for c_, nm_ in (("A", "A (D+)"), ("B", "B (D−)"), ("G", "GND / blindagem"))]
        for suf, p1, p2, pot in conds:
            out.append(dict(l, fio=f"{l['fio']}{suf}", de=f"{ta}:{p1}", para=f"{tb}:{p2}", secao="0,5", cor="BR", tipo="Comunicação",
                            potencial=pot + " – 2 pares trançados blindados 0,5 mm²"))
    k = 0
    for rede, ab in (("485", ("A", "B")), ("can", ("H", "L"))):
        for (r_, tg), ps in uso.items():
            if r_ != rede or tg.startswith("-A"):
                continue
            if len({p.split("-")[-1] for p in ps}) == 1:          # só entrada ou só saída usada → ponta da cadeia
                k += 1
                _livre = "CAN2" if "CAN-IN" in ps else "CAN1"           # v1.53.1 (3ª auditoria M1): terminação na porta LIVRE da ponta
                pp = ("7A", "8B") if rede == "485" else (f"{_livre}-H", f"{_livre}-L")
                out.append(dict(fio=f"TR.{k}", de=f"{tg}:{pp[0]}", para=f"{tg}:{pp[1]}", secao="", cor="", tipo="Terminação",
                                folha_de="", folha_para="",
                                potencial=("120 Ω ¼ W entre A e B (último módulo RS485)" if rede == "485" else
                                           f"120 Ω ¼ W entre H e L (porta livre {_livre})")
                                + " ou chave do módulo (manual)"))
    # v1.54.0 (banca 06 8.2): RS485 é terminada nas DUAS pontas (TIA/EIA-485) – a outra ponta da cadeia é a porta RS485-1 da IHM
    for (r_, tg), ps in list(uso.items()):
        if r_ == "485" and tg.startswith("-A"):
            k += 1
            out.append(dict(fio=f"TR.{k}", de=f"{tg}:A", para=f"{tg}:B", secao="", cor="", tipo="Terminação", folha_de="", folha_para="",
                            potencial="120 Ω ¼ W entre A e B na porta RS485-1 da IHM (ponta da cadeia) ou chave/resistor interno da "
                                      "IHM (manual)"))
    ja = {(l["de"], l["para"]) for l in out}
    for jj, g in enumerate(gabs, start=1):
        if g.get("lado") == "direito":
            continue
        tg_ihm, tg_mod = f"-A{jj}1", f"-U{jj}.1"
        if not any(x.startswith(tg_ihm + ":") for l in out for x in (l["de"], l["para"])):
            continue
        for k_, (pm, pi, cor) in enumerate(((v24[0], "+", "VM"), (v24[1], "-", "AZ")), start=1):
            if (f"{tg_mod}:{pm}", f"{tg_ihm}:{pi}") not in ja:
                out.append(dict(fio=f"IHM{jj}.{k_}", de=f"{tg_mod}:{pm}", para=f"{tg_ihm}:{pi}", secao="0,75", cor=cor, tipo="Comando",
                                folha_de="", folha_para="", potencial=f"24 Vcc da IHM tirado só do módulo {tg_mod} (manual do fabricante) – "
                                          "geral desse módulo aberto: IHM apaga e a supervisão vê perda de comunicação"))   # v1.54.0 (banca 06 8.4)
        out.append(dict(fio=f"ETH{jj}", de=f"{tg_ihm}:ETH", para=f"-X{jj}6:1", secao="", cor="", tipo="Comunicação",
                        folha_de="", folha_para="", potencial="cabo patch RJ45 Cat 5e blindado (Modbus TCP – opção ao RS485)"))
    # v1.53.1 (3ª auditoria M10): sem fio repetido; fios do lado do QGBT/cabos do cliente marcados como da INSTALADORA
    vis, uni = set(), []
    for l in out:
        ch = (l["fio"], l["de"], l["para"])
        if ch in vis:
            continue
        vis.add(ch)
        # v1.53.2 (executivo): -W1/-W2 são os BARRAMENTOS internos (ramais e geral → barra = montadora); externos só os cabos
        # -W1x/-W2x/-W3x do QGBT (-W40/-W41 = comunicação interna)
        ext = any(_re.match(r"^(-QF\d|-T\d:|-TA\d|-W[123]\d(?!\d)|PE QGBT|L\d QGBT)", str(x or "")) for x in (l["de"], l["para"]))
        _tp = l.get("tipo")
        if _tp == "Força" and any(_re.search(r"(:CT\d|:S[12]$|^-X1:)", str(x or "")) for x in (l["de"], l["para"])):
            _tp = "Medição (TC)"                       # v1.53.2 (executivo): circuito de TC não é "Força" para o montador
        uni.append(dict(l, tipo=_tp, escopo=("instaladora (externo)" if ext else "montadora (interno)")))
    uni.sort(key=lambda l: l["escopo"].startswith("instaladora"))
    return uni


def lista_material(P):
    """Peças por grupo, na ordem em que foram cadastradas (cliente, medição, gabinete 1, gabinete 2…)."""
    linhas, k = [], 1
    for g in dict.fromkeys(d["grupo"] for d in P.disp.values()):
        for d in P.disp.values():
            if d["grupo"] == g:
                linhas.append((k, d["tag"], d["descr"], d["fab"], d["cod"] or "a cotar", d["qtd"], d["unid"], g))
                k += 1
    return linhas


def gerar(ped, res, pn, pasta, cod, versao, log=print):
    """Gera .qet + PDF (folhas + listas) + DXF + XLSX + DE/PARA e etiquetas, e a memória de cálculo elétrica."""
    import os
    from .. import ativo_eletrico as AE
    from . import banco_eletrico as BE, etiquetas as ET
    from .qet import render_pdf, render_dxf
    os.makedirs(pasta, exist_ok=True)
    calc = AE.calcular(ped, res, pn)
    P = dispositivos(ped, res, pn, calc, cod, versao)
    Q = construir(ped, res, pn, calc, cod, versao, P)
    _sic = bool(res["escolha"]["modulo"].get("tc_so_mestre"))
    from .. import painel_ativo as _PAb
    _bm = _PAb.montagem_fab(ped).get("bornes_modulo") or {}
    _com = lambda lin_: _fios_com(lin_, calc["gabinetes"], _sic, _bm)
    con = [(l["de"], l["para"], l["fio"], l["cor"], l["secao"], str(l["folha_de"])) for l in _com(ET.de_para(Q))]
    # v1.53.4 (pendência da auditoria do executivo): geral → barramento é ligação em BARRA (executivo, união H1), não fio
    con = [(de_, pa_, fio_, "–", "barra Cu (executivo H1)", fl_) if (str(de_).startswith("-Q0") and str(pa_).startswith("-W") and not sec_)
           else (de_, pa_, fio_, cor_, sec_, fl_) for (de_, pa_, fio_, cor_, sec_, fl_) in con]
    _fio_de = {}                                    # v1.53.4: coluna "Fio" da régua = número do fio que chega no borne (lista de conexão)
    for de_, pa_, fio_, *_r in con:
        for t_ in (de_, pa_):
            _fio_de.setdefault(str(t_), []).append(str(fio_))
    for b_ in P.bornes:
        if not b_.get("fio"):
            b_["fio"] = " / ".join(dict.fromkeys(_fio_de.get(f"{b_['regua']}:{b_['n']}", []) + _fio_de.get(str(b_.get("de")), []))) or "cabo do cliente"
    P.folhas = []
    _orig = BE.lista_material                       # lista de peças do filtro ativo (grupos por gabinete) sem mexer no banco
    BE.lista_material = lista_material
    try:
        BE.listas_folhas(P, conexoes=con)
        _orc = _PAb.lista_orcamento(ped, res, pn)   # v1.53.1 (achado 10): a cotação é o escopo da MONTADORA (mesma lista do RFQ)
        def _quem(d):
            if d["fab"] == "cliente":
                return "cliente (existente)"
            if d["fab"] == "instaladora":
                return "instaladora (QGBT do cliente)"
            if d["tag"].startswith(("-U", "-A")):
                return "fornecimento Electric (módulos e IHM)" if _oculta(ped) else f"fabricante dos módulos ({ped.fabricante}) via Electric"
            if d["tag"].startswith(("-T1", "-T2", "-T3", "-TA")):
                return "instalação (TC no barramento do QGBT do cliente)"
            return ""
        _nc = [(d["tag"], d["descr"], _quem(d)) for d in P.disp.values() if _quem(d)]
        arq_xlsx = BE.planilha(P, os.path.join(pasta, f"Lista_Material_Bornes_Cabos_{cod}.xlsx"), conexoes=con,
                               cotacao=([tuple(r) for r in _orc] if _orc else None), nao_cotar=_nc)
    finally:
        BE.lista_material = _orig
    for f in P.folhas:
        f.n += len(Q.folios)
    _ind = next((f for f in Q.folios if f.titulo == "Índice"), None)   # v1.53.1 (4ª auditoria): índice com TODAS as folhas
    if _ind is not None:
        for f in P.folhas:
            _ind.texto(80, 70 + 20 * (f.n - 1), f"{f.n:>3}   {f.titulo}", 10)
            _ind.texto(640, 70 + 20 * (f.n - 1), (f.funcao or "") + " +PAINEL", 8, "#555555")
    arq_qet = Q.salvar_qet(os.path.join(pasta, f"Esquema_Eletrico_{cod}.qet"))
    total = len(Q.folios) + len(P.folhas)
    tmp = os.path.join(pasta, "_listas.pdf")
    with ET.literal_pt():                           # v1.53.1 (achado 21): nº de fio "3.01" igual na planilha e no PDF
        P.pdf(tmp, total_override=total)
    arq_pdf = render_pdf(Q, os.path.join(pasta, f"Esquema_Eletrico_{cod}.pdf"), pdf_extra=tmp, png_dir=pasta)
    os.remove(tmp)
    arq_dxf = render_dxf(Q, os.path.join(pasta, f"Esquema_Eletrico_{cod}.dxf"))
    funcoes = {}
    from .. import painel_ativo as _PAE
    for jj, g in enumerate(calc["gabinetes"], start=1):
        funcoes.update({g["geral"]["tag"]: f"GERAL {_PAE.rotulo_grupo(pn, jj - 1, maiusc=True)}", f"-S{jj}0": "EMERGÊNCIA", f"-H{jj}1": "PAINEL ENERGIZADO",
                        f"-H{jj}2": "FILTRO OPERANDO", f"-H{jj}3": "FALHA", f"-A{jj}1": "IHM DO FILTRO"})
        for i in range(g["n"]):
            if pn["protecao"].get("por_modulo", True):
                funcoes[f"-Q{jj}.{i + 1}"] = f"MÓDULO {jj}.{i + 1}"
            funcoes[f"-U{jj}.{i + 1}"] = f"MÓDULO {jj}.{i + 1}" + (" – MESTRE" if _sic and jj == 1 and i == 0 else "")
    et = ET.gerar(Q, pasta, cod, cabos_externos=[dict(tag=c["id"], de=c["de"], para=c["para"], formacao=f"{c['secao']} mm² – {c['tipo']}",
                                                      funcao=c["funcao"]) for c in P.cabos],
                  versao=versao, titulo=Q.titulo, funcoes=funcoes,
                  pe_massas=[t for jj, g in enumerate(calc["gabinetes"], start=1) for t in [f"-U{jj}.{i + 1}" for i in range(g["n"])]]
                  # v1.53.4 (auditoria): igual ao executivo (aterramento) – porta por cordoalha à estrutura; barra PE aparafusada nela
                  + [dict(tag="PORTAS", para="ESTRUTURA (cordoalha por porta)", secao="16 – cordoalha Cu estanhado 300 mm", cor="cordoalha"),
                     dict(tag=("ESTRUTURA DO GABINETE" if _PAE.n_fisicos(pn) == 1 else "ESTRUTURA DOS GABINETES"),
                          secao="contato direto – 2 parafusos M8 da barra PE na estrutura", cor="–")],
                  secao_pe=_pe_r(calc, calc["ramal"]["secao"]).replace(".", ","),
                  local_interno="Interior do painel – rack",
                  porta=("-A",),                 # v1.53.1: só a IHM (-A11) fica na porta; os módulos -U ficam no rack
                  sem_plaqueta=["-QF0"] + [f"-QF{j_}" for j_ in range(1, len(calc["gabinetes"]) + 1)]
                               + [f"-W1{j_}" for j_ in range(1, len(calc["gabinetes"]) + 1)]   # cabo do cliente: etiqueta de cabo, não plaqueta
                               + [f"-T{k_}" for k_ in (1, 2, 3)],   # QGBT do cliente: não leva plaqueta do painel
                  extra_componentes=[(f"=FILTRO {cod}", Q.titulo, "Porta (placa de identificação)")]
                  + ([("-X16", P.disp["-X16"]["descr"], "Interior do painel – rack")] if "-X16" in P.disp else []),
                  extra_fios=_com, placas=_placas_seguranca(ped, calc, pn),
                  com_comando=bool(getattr(ped, "comando_externo", False)))
    log(f"   Esquema elétrico (força, comando, medição, comunicação): {total} folhas – .qet + PDF + DXF + planilha; "
        f"DE/PARA {et['n_fios']} fios; cálculos {calc['status']}")
    return dict(pdf=arq_pdf, dxf=arq_dxf, xlsx=arq_xlsx, qet=arq_qet, calc=calc, etq_xlsx=et["xlsx"], etq_pdf=et["pdf"], folhas=total)
