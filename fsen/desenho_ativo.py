"""Desenhos do SVG / AHF – v1.39.0: painel (frontal, lateral, planta, isométrica) em PDF/PNG/DXF e diagrama unifilar."""
import math
import os

COR_MOD = "#2E6F95"
COR_DISJ = "#444444"
COR_BARRA = "#B87333"
COR_EST = "#7d8286"


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _rect(ax, x, y, w, h, fc="none", ec="k", lw=0.8, txt=None, fs=6, cor_txt="k", **kw):
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, **kw))
    if txt:
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, color=cor_txt)


def _cota(ax, x1, y1, x2, y2, txt, off=0, fs=6):
    ax.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text((x1 + x2) / 2 + (off if x1 == x2 else 0), (y1 + y2) / 2 + (off if y1 == y2 else 0), txt, fontsize=fs,
            ha="center", va="center", rotation=90 if x1 == x2 else 0, bbox=dict(fc="white", ec="none", pad=0.5))


def _layout_frente(pn):
    """Retângulos (x, y, w, h, tipo, rótulo) da vista frontal, origem no chão (sem a base)."""
    from . import painel_ativo as PA
    alt = pn["dim_mm"]["altura"]
    w, d, h = pn["modulo"]["dim"]
    out = []
    x0 = 0
    for ci, c in enumerate(pn["colunas"]):
        L = c["largura"]
        out.append((x0, 0, L, alt, "coluna", f"+C{ci + 1}"))
        topo = alt - PA.ESTRUTURA / 2
        out.append((x0 + 40, topo - PA.ZONA_BARRA + 30, L - 80, 40, "barra", ""))
        y = topo - PA.ZONA_BARRA
        if c["tipo"] == "entrada":
            out.append((x0 + (L - 440) / 2, alt / 2 - 200, 440, 430, "disj", "-Q0\nACB"))
        else:
            if c.get("geral"):
                out.append((x0 + (L - 140) / 2, y - PA.ZONA_GERAL_MCCB + 40, 140, 255, "disj", "-Q0"))
                y -= PA.ZONA_GERAL_MCCB
            por = max(1, int((L - PA.FOLGA_LARG) // (105 + 20)))
            for f in range(c["fileiras"]):
                mods = c["modulos"][f * por:(f + 1) * por]
                for k, mi in enumerate(mods):
                    xx = x0 + 45 + k * ((L - 90) / max(len(mods), 1)) + ((L - 90) / max(len(mods), 1) - 105) / 2
                    out.append((xx, y - PA.FILEIRA_DISJ + 30, 105, 161, "disj", f"-Q{mi + 1}"))
                y -= PA.FILEIRA_DISJ
            ym = PA.ESTRUTURA / 2 + PA.ZONA_BASE
            for k, mi in enumerate(c["modulos"]):
                out.append((x0 + (L - w) / 2, ym + k * (h + PA.GAP_MOD), w, h, "mod", f"-U{mi + 1}  {pn['modulo']['modelo']}"))
        out.append((x0 + 40, PA.ESTRUTURA / 2 + 30, L - 80, 30, "pe", "PE"))
        x0 += L
    return out


def vistas_painel(pn, ped, res, cod, arq_pdf, arq_png=None, versao=""):
    plt = _plt()
    fig = plt.figure(figsize=(16.5, 11.7))        # A3 paisagem
    L, A, P = pn["dim_mm"]["largura"], pn["dim_mm"]["altura"], pn["dim_mm"]["profundidade"]
    w, d, h = pn["modulo"]["dim"]
    ax = fig.add_axes([0.03, 0.30, 0.46, 0.64])
    ax.set_title("Vista frontal (portas removidas)", fontsize=9)
    if pn["tipo"] == "rack":
        for x, y, ww, hh, t, r in _layout_frente(pn):
            if t == "coluna":
                _rect(ax, x, 0, ww, hh, ec=COR_EST, lw=1.4)
                ax.text(x + ww / 2, hh + 25, r, ha="center", fontsize=7)
            elif t == "mod":
                _rect(ax, x, y, ww, hh, fc="#d6e6f2", ec=COR_MOD, lw=1, txt=r, fs=6)
            elif t == "disj":
                _rect(ax, x, y, ww, hh, fc="#e6e6e6", ec=COR_DISJ, txt=r, fs=5.5)
            elif t == "barra":
                _rect(ax, x, y, ww, hh, fc=COR_BARRA, ec=COR_BARRA, lw=0.3)
            elif t == "pe":
                _rect(ax, x, y, ww, hh, fc="#7ab648", ec="#4d7f2a", lw=0.3, txt=r, fs=5)
        _rect(ax, 0, -100, L, 100, fc="#333333", ec="k")
        _cota(ax, 0, A + 90, L, A + 90, f"{L:.0f}")
        _cota(ax, -90, -100, -90, A, f"{A:.0f} + 100", off=0)
        ax.set_xlim(-250, L + 150)
        ax.set_ylim(-250, A + 200)
    elif pn["tipo"] == "armario":
        x0 = 0
        for c in pn["colunas"]:
            hh = h if c["tipo"] == "armario" else h
            _rect(ax, x0, 0, c["largura"], hh, fc="#d6e6f2" if c["tipo"] == "armario" else "#eeeeee",
                  ec=COR_MOD if c["tipo"] == "armario" else "k", lw=1.2,
                  txt=(f"-U{c['modulos'][0] + 1}\n{pn['modulo']['modelo']}" if c["tipo"] == "armario" else "Entrada\n-Q0"), fs=6.5)
            x0 += c["largura"]
        _cota(ax, 0, h + 90, L, h + 90, f"{L:.0f}")
        _cota(ax, -90, 0, -90, h, f"{h:.0f}")
        ax.set_xlim(-250, L + 150)
        ax.set_ylim(-150, h + 200)
    else:
        n = pn["modulo"]["n"]
        for k in range(n):
            _rect(ax, k * (w + 200), 0, w, h, fc="#d6e6f2", ec=COR_MOD, txt=f"-U{k + 1}\n{pn['modulo']['modelo']}", fs=6)
        _rect(ax, 0, h + 300, 600, 500, fc="#eeeeee", ec="k", txt="Quadro de proteção\n-Q0 + -Q1…", fs=7)
        _cota(ax, 0, -60, pn["dim_mm"]["largura"], -60, f"{pn['dim_mm']['largura']:.0f}")
        ax.set_xlim(-200, max(pn["dim_mm"]["largura"], 600) + 200)
        ax.set_ylim(-250, h + 1000)
    ax.set_aspect("equal")
    ax.axis("off")

    if pn["tipo"] == "rack":
        from . import painel_ativo as PA
        # lateral
        ax2 = fig.add_axes([0.50, 0.30, 0.17, 0.64])
        ax2.set_title("Vista lateral (corte)", fontsize=9)
        _rect(ax2, 0, 0, P, A, ec=COR_EST, lw=1.4)
        _rect(ax2, 0, -100, P, 100, fc="#333333")
        c0 = next(c for c in pn["colunas"] if c["modulos"])
        for k in range(len(c0["modulos"])):
            _rect(ax2, 50, PA.ESTRUTURA / 2 + PA.ZONA_BASE + k * (h + PA.GAP_MOD), d, h, fc="#d6e6f2", ec=COR_MOD)
        ar_teto = pn["termica"].get("exaustao") == "teto"
        for k in range(len(c0["modulos"])):
            yy = PA.ESTRUTURA / 2 + PA.ZONA_BASE + k * (h + PA.GAP_MOD) + h / 2
            ax2.annotate("", (60, yy), (-120, yy), arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=1.2))
            if not ar_teto:
                ax2.annotate("", (P + 150, yy), (P - 20, yy), arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.2))
        if ar_teto:
            ax2.annotate("", (P / 2, A + 220), (P / 2, A - 80), arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.6))
        ax2.text(-130, A * 0.05, "ar frio\n(frente)", fontsize=6, color="#1f77b4")
        ax2.text(P + 20, A * 0.05 if not ar_teto else A + 60, "ar quente\n" + ("(trás)" if not ar_teto else "(teto)"), fontsize=6, color="#d62728")
        _cota(ax2, 0, A + 90, P, A + 90, f"{P:.0f}")
        ax2.set_xlim(-250, P + 250)
        ax2.set_ylim(-250, A + 300)
        ax2.set_aspect("equal")
        ax2.axis("off")
        # planta
        ax3 = fig.add_axes([0.70, 0.62, 0.28, 0.32])
        ax3.set_title("Planta (entrada de cabos " + ("por baixo" if getattr(ped, "entrada_cabos", "baixo") != "cima" else "por cima") + ")", fontsize=9)
        x0 = 0
        for c in pn["colunas"]:
            _rect(ax3, x0, 0, c["largura"], P, ec=COR_EST, lw=1.2)
            _rect(ax3, x0 + 60, 40, c["largura"] - 120, 120, fc="#f2e6c9", ec="#a08040", txt="passagem", fs=5)
            x0 += c["largura"]
        ax3.text(L / 2, -120, "FRENTE", ha="center", fontsize=7)
        _cota(ax3, 0, P + 80, L, P + 80, f"{L:.0f}")
        ax3.set_xlim(-100, L + 100)
        ax3.set_ylim(-220, P + 200)
        ax3.set_aspect("equal")
        ax3.axis("off")
        # isométrica
        ax4 = fig.add_axes([0.70, 0.30, 0.28, 0.32])
        _iso(ax4, pn)
    # quadro de dados + carimbo
    axt = fig.add_axes([0.03, 0.03, 0.94, 0.24])
    axt.axis("off")
    pr, tm = pn["protecao"], pn["termica"]
    lin = [("Equipamento", f"{ped.tipo.upper()} – {pn['modulo']['n']} × {pn['modulo']['modelo']} = {res['escolha']['I_total']:.0f} A / "
                           f"{res['escolha']['kvar_total']:.0f} kvar – {ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}"),
           ("Dimensões (L × A × P)", f"{L:.0f} × {A:.0f} × {P:.0f} mm" + (" + base 100 mm" if pn["tipo"] == "rack" else "")
            + f" – {len(pn['colunas'])} coluna(s) – peso ≈ {pn['peso_kg']} kg" + (" (estimado)" if pn["peso_estimado"] else "")),
           ("Proteção", f"-Q0 {pr['geral']['In']} A {pr['geral']['tipo']} / módulos {pr['modulo']['In']} A – Icu ≥ {pr['geral']['Icu_ka']} kA – "
                        f"barramento Cu {pr['barramento']['barra']} mm"),
           ("Alimentação", pr["alimentacao"]["cabos"] + f" – entrada por {'cima' if getattr(ped, 'entrada_cabos', 'baixo') == 'cima' else 'baixo'}"),
           ("Térmica", f"perdas {tm['perdas_w']['total'] / 1000:.1f} kW – ar " + ("frente → trás (portas perfuradas)" if tm.get("exaustao") != "teto"
                                                                                 else f"exaustores no teto ({tm.get('exaustores_por_coluna')} por coluna)")
                       + f" – {tm.get('vazao_total_m3h', '–')} m³/h – {pn['ip']}"),
           ("TC (lado da fonte)", f"{pn['tc']['qtd']} × {pn['tc']['relacao']} cl. {pn['tc']['classe']} – {pn['tc']['local']}")]
    for i, (a, b) in enumerate(lin):
        axt.text(0.0, 0.92 - i * 0.15, a, fontsize=8, weight="bold", transform=axt.transAxes)
        axt.text(0.16, 0.92 - i * 0.15, b, fontsize=8, transform=axt.transAxes)
    axt.text(0.80, 0.30, f"{ped.cliente or ''}\n{ped.projeto or ''}\nDesenho: Painel {cod}\nFSEN {versao} – Electric Service\n"
                         "Medidas em mm – orientativo para cotação", fontsize=8, transform=axt.transAxes,
             bbox=dict(fc="#f4f4f4", ec="k"))
    from . import marca as _MARCA; _MARCA.logo_fig(fig, [0.835, 0.935, 0.14, 0.045])
    fig.savefig(arq_pdf)
    if arq_png:
        fig.savefig(arq_png, dpi=110)
    plt.close(fig)
    return arq_pdf


def _iso(ax, pn):
    """Isométrica simples (projeção oblíqua 30°) do conjunto de colunas com os módulos."""
    from . import painel_ativo as PA
    A, P = pn["dim_mm"]["altura"], pn["dim_mm"]["profundidade"]
    w, d, h = pn["modulo"]["dim"]
    c30, s30 = math.cos(math.radians(30)), math.sin(math.radians(30))

    def pr(x, y, z):
        return (x - y * c30 * 0.6, z + y * s30 * 0.6)

    def caixa(x, y, z, dx, dy, dz, fc, ec, alpha=1.0):
        from matplotlib.patches import Polygon
        faces = [[(x, y, z), (x, y + dy, z), (x, y + dy, z + dz), (x, y, z + dz)],                      # lateral esquerda
                 [(x, y, z + dz), (x + dx, y, z + dz), (x + dx, y + dy, z + dz), (x, y + dy, z + dz)],  # topo
                 [(x, y, z), (x + dx, y, z), (x + dx, y, z + dz), (x, y, z + dz)]]                      # frente
        for f in faces:
            ax.add_patch(Polygon([pr(*p) for p in f], closed=True, fc=fc, ec=ec, lw=0.5, alpha=alpha))
    x0 = 0
    for c in pn["colunas"]:                         # estrutura (transparente) primeiro, módulos por dentro, de trás p/ frente
        caixa(x0, 0, -100, c["largura"], P, 100, "#333333", "k")
        caixa(x0, 0, 0, c["largura"], P, A, "#cfd3d6", COR_EST, alpha=0.18)
        x0 += c["largura"]
    x0 = 0
    for c in pn["colunas"]:
        for k in range(len(c["modulos"])):
            caixa(x0 + (c["largura"] - w) / 2, 50, PA.ESTRUTURA / 2 + PA.ZONA_BASE + k * (h + PA.GAP_MOD), w, d, h, "#9cc3de", COR_MOD)
        if c["tipo"] == "entrada":
            caixa(x0 + (c["largura"] - 440) / 2, 80, A / 2 - 200, 440, 400, 430, "#e0e0e0", COR_DISJ)
        x0 += c["largura"]
    pts = [pr(x, y, z) for x in (0, x0) for y in (0, P) for z in (-100, A)]
    ax.set_xlim(min(p[0] for p in pts) - 50, max(p[0] for p in pts) + 50)
    ax.set_ylim(min(p[1] for p in pts) - 50, max(p[1] for p in pts) + 50)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Isométrica", fontsize=9)


def dxf_painel(pn, ped, cod, arq):
    """Vista frontal + lateral em DXF (camadas por tipo) para a montadora."""
    import ezdxf
    doc = ezdxf.new("R2010", setup=True)
    msp = doc.modelspace()
    for nm, cor in (("ESTRUTURA", 8), ("MODULOS", 5), ("DISJUNTORES", 7), ("BARRAMENTO", 30), ("PE", 3), ("COTAS", 1), ("TEXTO", 7)):
        doc.layers.add(nm, color=cor)

    def ret(x, y, w, h, lay, txt=None, alt=35):
        msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], close=True, dxfattribs={"layer": lay})
        if txt:
            msp.add_text(txt, height=alt, dxfattribs={"layer": "TEXTO"}).set_placement((x + w / 2, y + h / 2), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    L, A, P = pn["dim_mm"]["largura"], pn["dim_mm"]["altura"], pn["dim_mm"]["profundidade"]
    if pn["tipo"] == "rack":
        lay = {"coluna": "ESTRUTURA", "mod": "MODULOS", "disj": "DISJUNTORES", "barra": "BARRAMENTO", "pe": "PE"}
        for x, y, w, h, t, r in _layout_frente(pn):
            ret(x, y, w, h, lay[t], (r.replace("\n", " ") or None) if t != "coluna" else None, 30 if t == "mod" else 25)
            if t == "coluna":
                msp.add_text(r, height=40, dxfattribs={"layer": "TEXTO"}).set_placement((x + w / 2, A + 40), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        ret(0, -100, L, 100, "ESTRUTURA")
        xs = L + 600
        ret(xs, 0, P, A, "ESTRUTURA", None)
        ret(xs, -100, P, 100, "ESTRUTURA")
        from . import painel_ativo as PA
        w, d, h = pn["modulo"]["dim"]
        c0 = next(c for c in pn["colunas"] if c["modulos"])
        for k in range(len(c0["modulos"])):
            ret(xs + 50, PA.ESTRUTURA / 2 + PA.ZONA_BASE + k * (h + PA.GAP_MOD), d, h, "MODULOS")
        for (a, b, txt) in (((0, A + 150), (L, A + 150), f"{L:.0f}"), ((xs, A + 150), (xs + P, A + 150), f"{P:.0f}")):
            msp.add_linear_dim(base=(a[0], a[1]), p1=(a[0], A), p2=(b[0], A), dimstyle="EZDXF", override={"dimtxt": 40},
                               dxfattribs={"layer": "COTAS"}).render()
        msp.add_linear_dim(base=(-200, 0), p1=(0, -100), p2=(0, A), angle=90, dimstyle="EZDXF", override={"dimtxt": 40},
                           dxfattribs={"layer": "COTAS"}).render()
        msp.add_text(f"VISTA FRONTAL (sem portas) / VISTA LATERAL – {cod} – {ped.cliente or ''}", height=60,
                     dxfattribs={"layer": "TEXTO"}).set_placement((0, -400))
    else:                                           # armário do fabricante ou módulos de parede: vista frontal simples
        w, d, h = pn["modulo"]["dim"]
        if pn["tipo"] == "armario":
            x0 = 0
            for c in pn["colunas"]:
                ret(x0, 0, c["largura"], h, "MODULOS" if c["tipo"] == "armario" else "ESTRUTURA",
                    f"-U{c['modulos'][0] + 1}" if c["tipo"] == "armario" else "-Q0", 40)
                x0 += c["largura"]
        else:
            for k in range(pn["modulo"]["n"]):
                ret(k * (w + 200), 0, w, h, "MODULOS", f"-U{k + 1}", 30)
        msp.add_text(f"VISTA FRONTAL – {cod} – {ped.cliente or ''}", height=60, dxfattribs={"layer": "TEXTO"}).set_placement((0, -300))
    doc.saveas(arq)
    return arq


def unifilar(ped, res, pn, cod, arq_pdf, arq_png=None, versao=""):
    """Diagrama unifilar: trafo → TC (lado da fonte) → barra → cargas / bancos existentes / painel AHF-SVG (−Q0 → módulos)."""
    plt = _plt()
    from matplotlib.patches import Circle, Rectangle
    esc = res["escolha"]
    n = esc["n"]
    fig, ax = plt.subplots(figsize=(16.5, 11.7))
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 115)
    ax.axis("off")
    lw = 1.4
    # trafo
    ax.add_patch(Circle((30, 103), 3.2, fill=False, lw=lw))
    ax.add_patch(Circle((30, 98.5), 3.2, fill=False, lw=lw))
    ax.text(35, 100.5, f"TR  {ped.trafo_kva:g} kVA\nZ = {ped.trafo_z_pct:g} %\n– / {ped.tensao_v:g} V", fontsize=8, va="center")
    ax.plot([30, 30], [95.3, 80], "k", lw=lw)
    # TC no lado da fonte
    ax.add_patch(Circle((30, 88), 1.6, fill=False, lw=1.0))
    ax.add_patch(Circle((30, 88), 2.3, fill=False, lw=0.6))
    tc = pn["tc"]
    ax.text(33.5, 88, f"TC {tc['relacao']} cl. {tc['classe']} (3×)\n{tc.get('posicao_txt', 'lado da rede')}" + (" + TC auxiliar" if tc.get("auxiliar") else "") + f" – sinal ao {ped.tipo.upper()}", fontsize=7.5, va="center")
    # barra
    ax.plot([8, 150], [80, 80], "k", lw=3)
    ax.text(9, 81.5, f"Barra {ped.projeto or 'QGBT'}  {ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}  –  Icc {res['rede']['Isc_a'] / 1000:.1f} kA",
            fontsize=8)
    # cargas
    cg = res["carga"]
    ax.plot([18, 18], [80, 66], "k", lw=lw)
    ax.add_patch(Rectangle((12, 58), 12, 8, fill=False, lw=lw))
    ax.text(18, 62, f"Cargas\n{cg['P_kw']:.0f} kW\nFP {cg['fp_desl']:.2f}  THDi {cg['thdi']:.0f} %", ha="center", va="center", fontsize=7)
    xb = 40
    for b in ped.bancos_existentes or []:
        ax.plot([xb, xb], [80, 60], "k", lw=lw)
        if b.get("reator"):
            for k in range(3):
                ax.add_patch(plt.matplotlib.patches.Arc((xb, 72 - k * 2), 2, 2, theta1=-90, theta2=90, lw=1))
        ax.plot([xb - 3, xb + 3], [60, 60], "k", lw=lw)
        ax.plot([xb - 3, xb + 3], [58.5, 58.5], "k", lw=lw)
        ax.text(xb + 3.5, 64, f"Banco existente\n{b.get('kvar', 0):g} kvar " + (f"FD {b.get('fd_pct')} %" if b.get("reator") else "SEM reator ✗"),
                fontsize=7, color="k" if b.get("reator") else "#C62828")
        xb += 16
    # alimentador do painel
    xp = max(xb + 6, 62)
    ax.plot([xp, xp], [80, 70], "k", lw=lw)
    _disj_sym(ax, xp, 70, f"-Q0 {pn['protecao']['geral']['In']} A\nIcu {pn['protecao']['geral']['Icu_ka']} kA")
    ax.plot([xp, xp], [66, 60], "k", lw=lw)
    ax.text(xp + 2, 63, pn["protecao"]["alimentacao"]["cabos"], fontsize=6.5)
    # painel tracejado
    nd = min(n, 8)
    passo = 11
    x_ini = xp
    larg_p = max(passo * (nd - 1) + 24, 40)
    ax.add_patch(Rectangle((x_ini - 8, 18), larg_p, 44, fill=False, ls="--", lw=1, ec="#1F3A5F"))
    ax.text(x_ini - 7, 59.5, f"Painel {ped.tipo.upper()}  {cod}  –  {pn['dim_mm']['largura']:.0f} × {pn['dim_mm']['altura']:.0f} × "
                             f"{pn['dim_mm']['profundidade']:.0f} mm", fontsize=7.5, color="#1F3A5F")
    ax.plot([x_ini, x_ini + passo * (nd - 1)], [56, 56], "k", lw=2.2)
    ax.plot([xp, xp], [60, 56], "k", lw=lw)
    idx = list(range(n)) if n <= 8 else list(range(6)) + [None, n - 1]
    for k, mi in enumerate(idx):
        x = x_ini + k * passo
        if mi is None:
            ax.text(x, 40, "…", fontsize=16, ha="center")
            continue
        ax.plot([x, x], [56, 50], "k", lw=lw)
        _disj_sym(ax, x, 50, f"-Q{mi + 1}\n{pn['protecao']['modulo']['In']} A", fs=6)
        ax.plot([x, x], [46, 38], "k", lw=lw)
        ax.add_patch(Rectangle((x - 3.5, 26), 7, 12, fc="#d6e6f2", ec=COR_MOD, lw=1.2))
        ax.text(x, 32, f"-U{mi + 1}\n{esc['modulo']['modelo'].split('/')[0]}\n{esc['modulo']['corrente_a']:g} A", ha="center", va="center", fontsize=6)
        ax.plot([x, x], [26, 22], color="#888", lw=0.8, ls=":")
    ax.plot([x_ini, x_ini + passo * (len(idx) - 1)], [22, 22], color="#888", lw=0.8, ls=":")
    ax.annotate("", (30, 85.5), (x_ini - 8, 22), arrowprops=dict(arrowstyle="-", color="#888", lw=0.8, ls=":",
                                                                  connectionstyle="angle,angleA=0,angleB=90"))
    ax.text(x_ini - 7, 19.5, "secundários dos TC em série pelos módulos + RS485 (linha pontilhada)", fontsize=6.5, color="#666")
    # quadro
    ax.text(100, 12, f"{ped.cliente or ''} – {ped.projeto or ''}\nDiagrama unifilar {cod}\n{n} × {esc['modulo']['modelo']} = {esc['I_total']:.0f} A / "
                     f"{esc['kvar_total']:.0f} kvar\nFSEN {versao} – Electric Service", fontsize=8, bbox=dict(fc="#f4f4f4", ec="k"))
    from . import marca as _MARCA; _MARCA.logo_fig(fig, [0.835, 0.935, 0.14, 0.045])
    fig.savefig(arq_pdf)
    if arq_png:
        fig.savefig(arq_png, dpi=110)
    plt.close(fig)
    return arq_pdf


def _disj_sym(ax, x, y, txt, fs=7):
    ax.plot([x, x + 1.8], [y, y - 3], "k", lw=1.3)
    ax.plot([x - 0.7, x + 0.7], [y + 0.7, y - 0.7], "k", lw=1.0)
    ax.plot([x - 0.7, x + 0.7], [y - 0.7, y + 0.7], "k", lw=1.0)
    ax.plot([x, x], [y - 3, y - 4], "k", lw=1.3)
    ax.text(x + 2.2, y - 1.5, txt, fontsize=fs, va="center")
