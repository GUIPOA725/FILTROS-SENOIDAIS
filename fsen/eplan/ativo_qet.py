"""Esquema elétrico do painel de FILTRO ATIVO AHF/SVG (v1.46.0) – mesmo motor do banco dessintonizado: projeto QElectroTech
(.qet editável) + PDF A3 com carimbo Electric + DXF + planilha + lista DE/PARA e etiquetas.

Folhas: capa | índice | alimentação (QGBT do cliente: trafo, geral, TC principal, saídas reserva, TC auxiliares, cabos) |
força de cada gabinete (geral MCCB com bobina de mínima tensão, DPS, fusíveis do comando, MCCB por módulo, módulos, PE) |
comando de cada gabinete (trafo de comando, emergência → mínima tensão do geral, sinaleiro, fonte 24 Vcc, IHM) | sinalização e
alarmes (operando, falha, relé para o BMS) | laço de TC (TC principal → bornes com curto → TC auxiliares em oposição → entrada
de TC de TODOS os módulos em série → retorno) | comunicação RS485 (IHM → módulos, endereços) | listas (bornes, conexões, cabos,
peças). Identificação IEC 81346; símbolos IEC 60617. Números dos cálculos: fsen/ativo_eletrico.py (fonte única).
"""
import datetime as _dt

from .qet import ProjetoQet, W_PX

PE_COR = "#2e7d32"



def _ng(g, jj):
    """v1.52.0 (REQ-ATV-029): nome do alimentador – "gabinete N" ou, com 2 alimentadores no mesmo gabinete,
    "gabinete C – alimentador esquerdo/direito"."""
    if g.get("lado"):
        return f"gabinete {g.get('coluna', jj)} – alimentador {g['lado']}"
    return f"gabinete {jj}"


def _ihm_aqui(gabs, jj):
    """Só o 1º alimentador de cada gabinete físico leva a IHM (uma IHM por gabinete)."""
    g = gabs[jj - 1]
    return not (g.get("lado") == "direito")

def _f(x, n=1):
    return f"{float(x):.{n}f}".replace(".", ",")


def _pe_de(s):
    s = float(s)
    v = s if s <= 16 else 16 if s <= 35 else s / 2
    return f"{min(x for x in (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240) if x >= v):g}"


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
    titulo = f"Filtro ativo {m.get('familia', 'AHF')} {esc['I_total']:.0f} A {V:g} V – {ped.fabricante} {m['modelo']} × {esc['n']}"
    Q = ProjetoQet(titulo, ped.cliente or "–", f"ESQ-{cod}", f"{_dt.date.today():%d/%m/%Y}", versao)

    def inf(tag, dados=""):
        d = P.disp.get(tag) or {}
        return dict(designation=d.get("descr", ""), manufacturer=d.get("fab", ""), manufacturer_reference=d.get("cod", ""),
                    quantity=d.get("qtd", 1), dados=dados or d.get("dados", ""))

    sic = bool(m.get("tc_so_mestre"))       # v1.51.0 (REQ-ATV-028): SiC – CAN entre os módulos, TC só no mestre
    cmd_ext = bool(getattr(ped, "comando_externo", False))      # v1.50.0 (REQ-ATV-025): False = só geral + IHM (padrão do fabricante)
    s_mod = f"{calc['ramal']['secao']:g}"
    s_tc = f"{calc['tc']['secao']:g}".replace(".", ",")
    # ------------------------------------------------------------------ capa e índice
    capa = Q.folio("Capa", "GERAL")
    capa.texto(80, 170, "ESQUEMA ELÉTRICO – FORÇA, COMANDO E MEDIÇÃO", 22)
    capa.texto(80, 215, titulo, 14)
    capa.texto(80, 250, f"Cliente: {ped.cliente or '–'}    Projeto/local: {ped.projeto or '–'}", 12)
    capa.texto(80, 278, f"{ng} gabinete(s) · {esc['n']} módulos ({esc.get('n_necessario', esc['n'])} + {esc.get('n_reserva', 0)} redundante, N+1 ativo) · "
                        f"{V:g} V {ped.freq_hz:g} Hz · Ik3 QGBT {calc['curto']['Ik_ka']:g} kA · ambiente {ped.amb_c:g} °C · "
                        f"altitude {ped.altitude_m:g} m", 10)
    capa.texto(80, 304, f"TC {tc['relacao']} ({tc['posicao_txt']})" + (f" + TC auxiliares {tc['relacao_aux']} em oposição" if tc.get("auxiliar") else ""), 10)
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
        fa.texto(x0 - 60, 616, f"→ GABINETE {jj} ({g['geral']['tag']} {g['geral']['In']} A)", 7, "#00a000")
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
                q = ff.el("disjonct-m_3f", 80, 100, q0, inf(q0, f"{g['geral']['In']} A Icu {pr['geral']['Icu_ka']} kA" + (" + MN" if cmd_ext else "")))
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
                u = ff.el("ahf_mod", x, 470, tags_mod[i], inf(tags_mod[i], f"{m['corrente_a']:g} A" + (f" (reserva N+{esc['n_reserva']})" if (jj == ng and i == n - 1 and esc.get("n_reserva")) else "")))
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
                n_ = ff.no(x, 600, barra=f"-PE{jj}")
                nos_pe[x] = n_
                if prev is not None:
                    ff.fio(prev.term("n"), n_.term("n"), cor=PE_COR, marca="VD/AM", potencia=True)
                prev = n_
            ff.texto(4, 596, f"-PE{jj} BARRA PE", 7, PE_COR)
            for x, t in pe_x:
                tt = t.term("n") if hasattr(t, "term") else t
                ff.fio(tt, nos_pe[x].term("n"), cor=PE_COR, marca="VD/AM", secao=_pe_de(s_mod) if x > 400 else "", potencia=True)
            ff.texto(430, 580, f"Ramal: {s_mod} mm² Cu flexível 90 °C (PE {_pe_de(s_mod)} mm²) · "
                               + (f"MCCB {pr['modulo']['In']} A Icu {pr['modulo']['Icu_ka']} kA · " if pr.get("por_modulo", True) else
                                  f"sem disjuntor por módulo (fusível interno; curto protegido pelo geral {q0}) · ")
                               + f"Ik3 no barramento {g.get('Ik_gab_ka', '–')} kA", 6.5, "#555555")
        # ---------------- comando
        if not cmd_ext and not _ihm_aqui(gabs, jj):
            continue                                # v1.52.0: 2º alimentador do mesmo gabinete – a IHM é a do 1º
        if not cmd_ext:                             # v1.50.0 (REQ-ATV-025): só a IHM, alimentada em 24 Vcc por um módulo
            fc = Q.folio(f"IHM – gabinete {g.get('coluna', jj)}", f"COMANDO{jj}")
            p24, m24 = fc.no(330, 300, pot=f"24V-{jj}+"), fc.no(350, 300, pot=f"24V-{jj}-")
            fc.texto(250, 280, f"← 24 Vcc do módulo {tags_mod[0]} (um módulo só, sem paralelar fontes – manual do fabricante)", 6.5, "#00a000")
            a1 = fc.el("ihm", 380, 420, f"-A{jj}1", inf(f"-A{jj}1"))
            fc.fio(p24.term("n"), a1.term("n", 0), marca="VM", secao="0,75")
            fc.fio(m24.term("n"), a1.term("n", 1), marca="AZ", secao="0,75")
            for k_, nm in enumerate(("A", "B", "G")):
                nn = fc.no(a1.term("s", k_)[1], 585, pot=f"RS485-{jj}-{nm}")
                fc.fio(a1.term("s", k_), nn.term("n"), marca="BR", secao="0,5")
            fc.texto(430, 590, "→ RS485-1 (7A/8B) para os módulos deste gabinete (folha COMUNICAÇÃO)", 6, "#00a000")
            fc.texto(250, 520, f"RS485-2 (4A/9B) Modbus RTU escravo, endereço {10 + jj} – ou Ethernet Modbus TCP – → -X{jj}4 → supervisório", 6.5, "#00a000")
            if sic:
                fc.texto(60, 140, f"Módulos SiC: compensam juntos pela CAN (TC só no módulo mestre {mod_tags[0][1]} – comparativo do fabricante); "
                                  "uma IHM por gabinete para operação e leitura (RS485-1 aos módulos do gabinete); o supervisório lê as IHMs "
                                  "pela RS485-2/Ethernet, cada uma num endereço. Arranjo da IHM com CAN a confirmar com o fabricante.", 6.5, "#555555")
            else:
                fc.texto(60, 140, f"Uma IHM por gabinete (até 8 módulos por IHM – manual AHF V1.5.3 pág. 149/267): cada IHM comanda os módulos do seu "
                                  "gabinete pela RS485-1; o supervisório do cliente lê todas as IHMs pela RS485-2/Ethernet, cada uma num endereço; "
                                  "as IHMs não são ligadas entre si. Os módulos de todos os gabinetes compensam juntos pelo mesmo jogo de TC.", 6.5, "#555555")
            fc.texto(60, 120, "Sem comando externo (padrão do fabricante): liga/desliga, alarmes, falhas e comunicação com o supervisório "
                              "pela IHM; isolamento do painel pela manopla do disjuntor geral " + q0 + ".", 7, "#555555")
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
                           f"– comparativo do fabricante 24/12/2026 – cabo par trançado blindado " if sic else
                           f"Laço único de TC passando por TODOS os {len(todos)} módulos (S1 → S2 em série) – cabo par trançado blindado ")
                          + 
                          f"2 × {s_tc} mm², blindagem aterrada só no painel; -X1 bornes seccionáveis com curto (nunca abrir o secundário "
                          f"com carga). Carga {calc['tc']['va']} VA → TC {calc['tc']['va_n']} VA.", 6, "#555555")

    # ------------------------------------------------------------------ comunicação RS485
    fr = Q.folio("Comunicação RS485 / Modbus e endereços", "COMUNICACAO")
    from .. import painel_ativo as PA
    dip = PA.montagem_fab(ped).get("enderecos_dip_400v") or []
    k_end = 0
    for jj, g in enumerate(gabs, start=1):
        y = 90 + 150 * (jj - 1)
        nA = fr.no(40, y, pot=f"RS485-{jj}-A")
        fr.texto(4, y - 8, f"IHM -A{jj}1 (A/B/G)", 6.5, "#00a000")
        prev = nA.term("n")
        for i in range(g["n"]):
            x = 140 + 120 * i
            r = fr.el("rs485", x, y, f"-U{jj}.{i + 1}", dict(designation="Porta RS485 do módulo",
                                                            dados=f"end. {k_end + 1}" + (f" DIP {dip[k_end]}" if k_end < len(dip) else "")),
                      chave="485")
            fr.fio(prev, r.term("w"), marca="BR", secao="0,5")
            prev = r.term("e")
            k_end += 1
        fr.texto(140 + 120 * g["n"] - 70, y + 24, "120 Ω no último", 6, "#c62828")
        b1 = fr.el("borne_continuite", 40, y + 60, f"-X{jj}4:1", inf(f"-X{jj}4"))
        fr.texto(56, y + 64, f"-A{jj}1 porta 2 (Modbus RTU/TCP) → BMS do cliente", 6.5, "#00a000")
    if sic:                                          # v1.51.0: barramento CAN de paralelo entre TODOS os módulos (todos os gabinetes)
        yc = 90 + 150 * len(gabs)
        fr.texto(4, yc - 8, "CAN (paralelo SiC)", 6.5, "#00a000")
        prev = fr.no(40, yc, pot="CAN-H/L").term("n")
        stp = min(110, (W_PX - 200) / max(len(mod_tags), 1))
        for i, (jj, tg) in enumerate(mod_tags):
            r = fr.el("rs485", 120 + stp * i, yc, tg, dict(designation="Porta CAN do módulo", dados=("mestre (TC)" if i == 0 else "escravo")),
                      chave="can")
            fr.fio(prev, r.term("w"), marca="BR", secao="0,5")
            prev = r.term("e")
        fr.texto(120 + stp * len(mod_tags) - 60, yc + 24, "120 Ω nas pontas", 6, "#c62828")
        fr.texto(40, yc + 44, "CAN entre todos os módulos, inclusive entre gabinetes (par trançado blindado 2 × 0,5 mm²); o TC entra só no "
                              "mestre (comparativo do fabricante 24/12/2026 – pinagem e terminação conforme o manual do SiC).", 6.5, "#555555")
    fr.texto(40, 600, "Par trançado blindado 2 × 0,5 mm² + GND (RS485), em canaleta separada da força; blindagem aterrada num só ponto. "
                      "Endereço não pode repetir no mesmo sistema (manual do fabricante).", 6.5, "#555555")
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
    P = ProjetoEletrico(ped.cliente or "–", f"Filtro ativo {esc['I_total']:.0f} A {V:g} V", f"ESQ-{cod}",
                        f"{_dt.date.today():%d/%m/%Y}", versao)
    icu = pr["geral"]["Icu_ka"]
    cmd_ext = bool(getattr(ped, "comando_externo", False))
    P.dispositivo("-QF0", "Disjuntor de entrada do QGBT (existente – cliente)", "cliente", "", 1, grupo="Existente (cliente)")
    for k in range(3):
        P.dispositivo(f"-T{k + 1}", f"TC {tc['relacao']} classe 0,5 FS5 {calc['tc']['va_n']} VA, Ith ≥ {calc['curto']['Ik_ka']:.0f} kA 1 s, "
                                    f"núcleo partido/janela p/ barramento do QGBT (fase L{k + 1})", "a cotar", "", 1, grupo="Medição")
    for jj, g in enumerate(gabs, start=1):
        if g.get("cabo"):
            P.dispositivo(f"-QF{jj}", f"Disjuntor de saída do QGBT para o {_ng(g, jj)} (reserva existente) – ajustar Ir = "
                                      f"{g['Ir_qgbt']:.0f} A", "cliente", "", 1, grupo="Existente (cliente)")
            if tc.get("auxiliar"):
                for k in range(3):
                    P.dispositivo(f"-TA{jj}.{k + 1}", f"TC auxiliar {tc['relacao_aux']} classe 0,5 ≥ 5 VA ({_ng(g, jj)}, "
                                                      f"fase L{k + 1}) – secundário em OPOSIÇÃO", "a cotar", "", 1, grupo="Medição")
    P.dispositivo("-X1", "Bornes seccionáveis com curto-circuito para TC (6 vias) – Phoenix URTK/S ou equiv.", "Phoenix (equiv.)",
                  "URTK/S", 6, grupo="Medição")
    s_mod = calc["ramal"]["secao"]
    for jj, g in enumerate(gabs, start=1):
        grp = _ng(g, jj)[0].upper() + _ng(g, jj)[1:]
        q0 = g["geral"]["tag"]
        P.dispositivo(q0, f"Disjuntor geral caixa moldada 3P {g['geral']['In']} A disparador eletrônico, Icu ≥ {icu} kA @ {V:g} V, "
                          + ("manopla rotativa na porta, bobina de mínima tensão MN 230 V, contatos OF + SD" if cmd_ext else
                             "manopla rotativa na porta"), "ABB/Schneider/WEG", "", 1, grupo=grp)
        if not cmd_ext and _ihm_aqui(gabs, jj):     # v1.50.0 (REQ-ATV-025): padrão do fabricante – só geral + IHM
            P.dispositivo(f"-A{jj}1", f"IHM 7\" do fabricante dos módulos ({ped.fabricante}) – RS485 + porta para BMS, 24 Vcc de um módulo",
                          ped.fabricante, "fornecimento do fabricante dos módulos", 1, grupo=grp)
            P.dispositivo(f"-X{jj}4", "Bornes de passagem 2,5 mm² (Modbus BMS: A, B, GND)", "Phoenix (equiv.)", "", 3, grupo=grp)
            P.dispositivo(f"-X{jj}6", "Tomada RJ45 de passagem para trilho DIN, blindada (Modbus TCP da IHM para a supervisão)", "Phoenix (equiv.)", "", 1, grupo=grp)
        if not cmd_ext:
            for i in range(g["n"]):
                if pr.get("por_modulo", True):
                    P.dispositivo(f"-Q{jj}.{i + 1}", f"Disjuntor caixa moldada 3P {pr['modulo']['In']} A, Icu ≥ {pr['modulo']['Icu_ka']} kA",
                                  "ABB/Schneider/WEG", "", 1, grupo=grp)
                P.dispositivo(f"-U{jj}.{i + 1}", f"Módulo {m.get('familia', 'AHF')} {ped.fabricante} {m['modelo']} ({m.get('tecnologia') or 'IGBT'}) {m['corrente_a']:g} A em rack",
                              ped.fabricante, m["modelo"], 1, grupo=grp)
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
        P.dispositivo(f"-A{jj}1", f"IHM 7\" do fabricante dos módulos ({ped.fabricante}) – RS485 + porta para BMS", ped.fabricante, "fornecimento do fabricante dos módulos", 1, grupo=grp)
        P.dispositivo(f"-X{jj}3", "Bornes de passagem 2,5 mm² (alarme BMS)", "Phoenix (equiv.)", "", 2, grupo=grp)
        P.dispositivo(f"-X{jj}4", "Bornes de passagem 2,5 mm² (Modbus BMS: A, B, GND)", "Phoenix (equiv.)", "", 3, grupo=grp)
        for i in range(g["n"]):
            if pr.get("por_modulo", True):
                P.dispositivo(f"-Q{jj}.{i + 1}", f"Disjuntor caixa moldada 3P {pr['modulo']['In']} A, Icu ≥ {pr['modulo']['Icu_ka']} kA, contato SD",
                              "ABB/Schneider/WEG", "", 1, grupo=grp)
            P.dispositivo(f"-U{jj}.{i + 1}", f"Módulo {m.get('familia', 'AHF')} {ped.fabricante} {m['modelo']} ({m.get('tecnologia') or 'IGBT'}) {m['corrente_a']:g} A em rack",
                          ped.fabricante, m["modelo"], 1, grupo=grp)
    for k in range(6):
        P.bornes.append(dict(regua="-X1", n=k + 1, fio="", de=f"-T{k // 2 + 1}:{('S1', 'S2')[k % 2]}",
                             para=("-TA/-U (laço)" if k % 2 == 0 else "retorno do laço"), funcao=f"TC fase L{k // 2 + 1} – seccionável com curto",
                             folha=""))
    for jj, g in enumerate(gabs, start=1):
        if cmd_ext:
          P.bornes += [dict(regua=f"-X{jj}3", n=1, fio=f"{jj}30", de=f"-K{jj}1:13", para="BMS", funcao="alarme (contato seco NA)", folha=""),
                       dict(regua=f"-X{jj}3", n=2, fio=f"{jj}31", de=f"-K{jj}1:14", para="BMS", funcao="alarme (contato seco NA)", folha="")]
        for k, nm in (enumerate(("A", "B", "GND")) if _ihm_aqui(gabs, jj) else ()):
            P.bornes.append(dict(regua=f"-X{jj}4", n=k + 1, fio="", de=f"-A{jj}1:{nm}", para="BMS", funcao=f"Modbus RS485 {nm}", folha=""))
        c = g.get("cabo")
        if c:
            P.cabos.append(dict(id=f"-W1{jj}", de=f"-QF{jj} (QGBT)", para=g["geral"]["tag"], tipo=f"0,6/1 kV XLPE 90 °C unipolar Cu, {c['paralelos']} por fase + PE",
                                secao=f"{c['secao']} (PE {c['pe']:g})", n_cond=3 * c["paralelos"] + c.get("n_pe", 1), comp_m=c["L_m"],
                                funcao=f"Alimentação do {_ng(gabs[jj - 1], jj)} – Iz {c['Iz']} A, ΔU {c['dU_pct']} %"))
            if tc.get("auxiliar"):
                P.cabos.append(dict(id=f"-W3{jj}", de=f"-TA{jj}.1…3 (QGBT)", para="-X1 (painel)", tipo="par trançado blindado",
                                    secao="2,5", n_cond=6, comp_m=calc["tc"]["L"], funcao="Secundários dos TC auxiliares"))
        P.cabos.append(dict(id=f"-W5{jj}", de=(f"-X{jj}3/-X{jj}4" if cmd_ext else f"-X{jj}4"), para="BMS do cliente", tipo="blindado 0,6/1 kV",
                            secao=("1,5 / 0,5" if cmd_ext else "0,5"), n_cond=(5 if cmd_ext else 3), comp_m=50.0,
                            funcao=("alarme + Modbus" if cmd_ext else f"Modbus RTU da IHM -A{jj}1 (RS485-2, endereço {10 + jj})") + " (comprimento a confirmar)"))
    P.cabos.append(dict(id="-W20", de="-T1…T3 (QGBT)", para="-X1 (painel)", tipo="par trançado blindado (RVVSP)", secao=f"{calc['tc']['secao']:g}",
                        n_cond=6, comp_m=calc["tc"]["L"], funcao=f"Secundários dos TC principais – carga {calc['tc']['va']} VA"))
    if len(gabs) > 1:
        if esc["modulo"].get("tc_so_mestre"):        # v1.51.0: SiC – entre gabinetes vai a CAN, não o laço de TC
            P.cabos.append(dict(id="-W21", de="gabinete 1", para="gabinete 2…", tipo="par trançado blindado", secao="0,5",
                                n_cond=2, comp_m=3.0, funcao="CAN de paralelo dos módulos SiC entre gabinetes"))
        else:
            P.cabos.append(dict(id="-W21", de="gabinete 1", para="gabinete 2…", tipo="par trançado blindado", secao=f"{calc['tc']['secao']:g}",
                                n_cond=6, comp_m=3.0, funcao="laço de TC entre gabinetes"))
        P.cabos.append(dict(id="-W22", de="-PE1", para="-PE2…", tipo="cabo Cu verde-amarelo 0,6/1 kV", secao=_pe_de(calc["ramal"]["secao"]),
                            n_cond=1, comp_m=3.0, funcao="equipotencialização das barras PE dos gabinetes (IEC 61439-1 §8.4.3.2)"))
    return P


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
    arq_qet = Q.salvar_qet(os.path.join(pasta, f"Esquema_Eletrico_{cod}.qet"))
    con = [(l["de"], l["para"], l["fio"], l["cor"], l["secao"], str(l["folha_de"])) for l in ET.de_para(Q)]
    P.folhas = []
    _orig = BE.lista_material                       # lista de peças do filtro ativo (grupos por gabinete) sem mexer no banco
    BE.lista_material = lista_material
    try:
        BE.listas_folhas(P, conexoes=con)
        arq_xlsx = BE.planilha(P, os.path.join(pasta, f"Lista_Material_Bornes_Cabos_{cod}.xlsx"), conexoes=con)
    finally:
        BE.lista_material = _orig
    for f in P.folhas:
        f.n += len(Q.folios)
    total = len(Q.folios) + len(P.folhas)
    tmp = os.path.join(pasta, "_listas.pdf")
    P.pdf(tmp, total_override=total)
    arq_pdf = render_pdf(Q, os.path.join(pasta, f"Esquema_Eletrico_{cod}.pdf"), pdf_extra=tmp, png_dir=pasta)
    os.remove(tmp)
    arq_dxf = render_dxf(Q, os.path.join(pasta, f"Esquema_Eletrico_{cod}.dxf"))
    funcoes = {}
    for jj, g in enumerate(calc["gabinetes"], start=1):
        funcoes.update({g["geral"]["tag"]: f"GERAL GABINETE {jj}", f"-S{jj}0": "EMERGÊNCIA", f"-H{jj}1": "PAINEL ENERGIZADO",
                        f"-H{jj}2": "FILTRO OPERANDO", f"-H{jj}3": "FALHA", f"-A{jj}1": "IHM DO FILTRO"})
        for i in range(g["n"]):
            if pn["protecao"].get("por_modulo", True):
                funcoes[f"-Q{jj}.{i + 1}"] = f"MÓDULO {jj}.{i + 1}"
            funcoes[f"-U{jj}.{i + 1}"] = f"MÓDULO {jj}.{i + 1}"
    et = ET.gerar(Q, pasta, cod, cabos_externos=[dict(tag=c["id"], de=c["de"], para=c["para"], formacao=f"{c['secao']} mm² – {c['tipo']}",
                                                      funcao=c["funcao"]) for c in P.cabos],
                  versao=versao, titulo=Q.titulo, funcoes=funcoes,
                  pe_massas=[t for jj, g in enumerate(calc["gabinetes"], start=1) for t in [f"-U{jj}.{i + 1}" for i in range(g["n"])]]
                  + ["PORTAS", "ESTRUTURA DOS GABINETES"], secao_pe=_pe_de(calc["ramal"]["secao"]),
                  extra_componentes=[(f"=FILTRO {cod}", Q.titulo, "Porta (placa de identificação)")])
    log(f"   Esquema elétrico (força, comando, medição, comunicação): {total} folhas – .qet + PDF + DXF + planilha; "
        f"DE/PARA {et['n_fios']} fios; cálculos {calc['status']}")
    return dict(pdf=arq_pdf, dxf=arq_dxf, xlsx=arq_xlsx, qet=arq_qet, calc=calc, etq_xlsx=et["xlsx"], etq_pdf=et["pdf"], folhas=total)
