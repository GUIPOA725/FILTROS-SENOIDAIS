"""Desenhos do SVG / AHF – v1.39.0: painel (frontal, lateral, planta, isométrica) em PDF/PNG/DXF e diagrama unifilar."""
import math
import os

from . import painel_ativo as PA          # v1.49.7: tag_modulo (tags iguais às do esquema)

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


def _y_mods(pn, c):
    """v1.46.1 – cota de baixo de cada módulo (vista frontal, origem no chão sem a base): módulos de CIMA para BAIXO logo abaixo
    dos disjuntores, como nos gabinetes rack CoePower/Sinexcel (espaço livre embaixo = tampas cegas / reserva)."""
    from . import painel_ativo as PA
    alt = pn["dim_mm"]["altura"]
    w, d, h = pn["modulo"]["dim"]
    y = alt - PA.ESTRUTURA / 2 - PA.ZONA_BARRA
    if c.get("geral") or c.get("geral_dados"):
        y -= PA.ZONA_GERAL_MCCB
    y -= c.get("fileiras", 0) * PA.FILEIRA_DISJ
    k = len(c.get("modulos") or [])
    ys = [y - 60 - (j + 1) * h - j * PA.GAP_MOD for j in range(k)]
    piso = PA.ESTRUTURA / 2 + PA.ZONA_BASE
    if ys and min(ys) < piso:                                   # não cabe de cima para baixo: empilha a partir da base
        ys = [piso + (k - 1 - j) * (h + PA.GAP_MOD) for j in range(k)]
    return ys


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
            if c.get("geral") or c.get("geral_dados"):
                gd = c.get("geral_dados") or {}
                out.append((x0 + (L - 210) / 2, y - PA.ZONA_GERAL_MCCB + 40, 210, 300, "disj",
                            f"{gd.get('tag', '-Q0')}\n{gd.get('In', '')} A"))
                y -= PA.ZONA_GERAL_MCCB
            por = max(1, int((L - PA.FOLGA_LARG) // (105 + 20)))
            for f in range(c["fileiras"]):
                mods = c["modulos"][f * por:(f + 1) * por]
                for k, mi in enumerate(mods):
                    xx = x0 + 45 + k * ((L - 90) / max(len(mods), 1)) + ((L - 90) / max(len(mods), 1) - 105) / 2
                    out.append((xx, y - PA.FILEIRA_DISJ + 30, 105, 161, "disj", PA.tag_modulo(pn, mi, "-Q")))
                y -= PA.FILEIRA_DISJ
            for k, (mi, ym) in enumerate(zip(c["modulos"], _y_mods(pn, c))):
                out.append((x0 + (L - w) / 2, ym, w, h, "mod", f"{PA.tag_modulo(pn, mi)}  {pn['modulo']['modelo']}"))
        out.append((x0 + 40, PA.ESTRUTURA / 2 + 30, L - 80, 30, "pe", "PE"))
        x0 += L
    return out


def _plural(txt):
    """'2 alimentador(es)' → '2 alimentadores'; '1 gabinete(s)' → '1 gabinete' (v1.53.1, auditoria RFQ)."""
    import re as _re
    def f(m_):
        n_, pal, suf = m_.group(1), m_.group(2), m_.group(3)
        return f"{n_} {pal}" if n_ == "1" else f"{n_} {pal}{suf}"
    return _re.sub(r"\b(\d+) (\w+)\((es|s)\)", f, str(txt))


def _vistas_modelo(fig, ped, res, pn, axs):
    """v1.53.1 (auditoria RFQ, achado C1): frontal, lateral e planta desenhadas do MESMO modelo do 2D/3D (painel3d_ativo.modelo):
    gerais embaixo, barramentos laterais, IHM e manoplas na porta (tracejado), tags dos módulos com o MESTRE marcado."""
    from matplotlib.patches import Rectangle
    from . import painel3d_ativo as P3
    from . import painel2d as P2
    m = P3.modelo(ped, res, pn)
    W, H, D = m["W"], m["H"], m["D"]
    esc = res["escolha"]
    so_mestre = bool((esc.get("modulo") or {}).get("tc_so_mestre"))
    tag1 = PA.tag_modulo(pn, 0)
    cores = {"estrutura": "#6b6b6b", "base": "#333333", "placa": "#c0631e", "frente": "#1F3A5F", "tras": "#555555"}
    axf, axl, axp = axs

    def caixas(ax, grupos, eixo, filtro=None, fill_frente=True):
        bx, tubos = P2._caixas(m, grupos)
        ordem = {"estrutura": 0, "base": 0, "placa": 1, "tras": 2, "frente": 3}
        for b in sorted(bx, key=lambda b: ordem.get(b[6], 2)):
            if filtro and not filtro(b):
                continue
            u0, u1, w0, w1 = P2._proj(b, eixo)
            g, cor = b[6], (b[7] or "")
            fc = "none"
            if fill_frente and g == "frente" and cor.startswith("#"):
                fc = cor
            ax.add_patch(Rectangle((u0, w0), u1 - u0, w1 - w0, fc=fc, alpha=(0.35 if fc != "none" else 1),
                                   ec=cores.get(g, "#222222"), lw=(0.9 if g in ("estrutura", "base") else 0.45)))
        k0, k1 = P2._IDX[eixo[0]][0] // 2, P2._IDX[eixo[1]][0] // 2
        for pts, g, cor, Dt in tubos:
            ax.plot([q[k0] for q in pts], [q[k1] for q in pts], color=(cor if (cor or "").startswith("#") else "#444444"), lw=0.6)

    # frontal (sem porta) + IHM/manoplas da porta tracejadas
    caixas(axf, {"estrutura", "base", "placa", "frente"}, ("x", "z"))
    ocup = []
    for pc in m["pecas"]:
        if pc.get("t") != "rotulo" or pc.get("g") not in ("frente", "porta_f"):
            continue
        txt = str(pc["txt"])
        if pc["g"] == "porta_f":
            if "GABINETE" in txt.upper():
                continue
            axf.add_patch(Rectangle((pc["x"] - 110, pc["z"] - 70), 220, 140, fill=False, ls="--", ec="#7b1fa2", lw=0.9))
            txt = txt + (" (porta superior)" if "IHM" in txt.upper() else "\nmanopla na porta inferior")
            cor = "#7b1fa2"
        else:
            cor = "#0d0d6b"
            if so_mestre and txt.startswith(tag1 + " "):
                txt = txt + " – MESTRE (TC)"
        if len(txt) > 30 and "\n" not in txt:                  # rótulo longo em 2 linhas (não invade o vizinho)
            _sp = [i for i, ch in enumerate(txt) if ch == " "]
            if _sp:
                _i = min(_sp, key=lambda i: abs(i - len(txt) / 2))
                txt = txt[:_i] + "\n" + txt[_i + 1:]
        x, y = pc["x"], pc["z"]
        _hw = 6.5 * max(len(l_) for l_ in txt.split("\n")) + 5       # meia largura do rótulo em mm (fonte 4,6 pt ≈ 13 mm/letra)
        _hh = 14 * (txt.count("\n") + 1) + 4
        _y0 = y
        for _dy in (0, -40, 40, -80, 80, -120, 120):             # rótulos sem sobreposição (v1.53.1: pela largura real do texto),
            y = _y0 + _dy                                          # perto do lugar original – nunca fora do desenho
            if not any(abs(y - yy) < (_hh + hh) and abs(x - xx) < (_hw + hw) for xx, yy, hw, hh in ocup):
                break
        else:
            y = _y0
        ocup.append((x, y, _hw, _hh))
        axf.text(x, y, txt, ha="center", va="center", fontsize=4.6, color=cor,
                 bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))
    _cota(axf, 0, H + 90, W, H + 90, f"{W:.0f}")
    _cota(axf, -110, 0, -110, H, f"{H - m['base']:.0f} + {m['base']:.0f}")
    axf.set_xlim(-280, W + 160)
    axf.set_ylim(-200, H + 220)
    # lateral (corte)
    caixas(axl, {"estrutura", "base", "placa", "frente", "tras"}, ("y", "z"),
           filtro=lambda b: (b[1] - b[0] < W * 0.95) or b[6] in ("placa", "estrutura", "base"), fill_frente=False)
    axl.annotate("", (60, H * 0.55), (-160, H * 0.55), arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=1.2))
    axl.annotate("", (D + 170, H * 0.55), (D - 20, H * 0.55), arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.2))
    axl.text(-170, H * 0.50, "ar frio\n(frente)", fontsize=6, color="#1f77b4")
    axl.text(D + 20, H * 0.50, "ar quente\n(trás)", fontsize=6, color="#d62728")
    _cota(axl, 0, H + 90, D, H + 90, f"{D:.0f}")
    axl.set_xlim(-260, D + 260)
    axl.set_ylim(-200, H + 220)
    # planta
    caixas(axp, {"estrutura", "base", "placa", "frente", "tras"}, ("x", "y"), fill_frente=False)
    axp.text(W / 2, -110, "FRENTE", ha="center", fontsize=7)
    _cota(axp, 0, D + 80, W, D + 80, f"{W:.0f}")
    axp.set_xlim(-100, W + 100)
    axp.set_ylim(-200, D + 180)
    for a in axs:
        a.set_aspect("equal")
        a.axis("off")
    return m


def vistas_painel(pn, ped, res, cod, arq_pdf, arq_png=None, versao=""):
    plt = _plt()
    dxf_painel._res = res                          # v1.53.1: o DXF usa o mesmo modelo 3D (precisa do res)
    fig = plt.figure(figsize=(16.5, 11.7))        # A3 paisagem
    L, A, P = pn["dim_mm"]["largura"], pn["dim_mm"]["altura"], pn["dim_mm"]["profundidade"]
    w, d, h = pn["modulo"]["dim"]
    ax = fig.add_axes([0.03, 0.30, 0.46, 0.64])
    ax.set_title("Vista frontal (portas removidas)", fontsize=9)
    from . import painel_ativo as PA
    _mod3d = None
    if pn["tipo"] == "rack" and (pn.get("arranjo") or {}).get("barramento_vertical"):
        ax.set_title("Vista frontal (portas removidas; IHM e manoplas da porta em tracejado)", fontsize=9)
        ax2 = fig.add_axes([0.50, 0.30, 0.17, 0.64])
        ax2.set_title("Vista lateral (corte)", fontsize=9)
        ax3 = fig.add_axes([0.70, 0.62, 0.28, 0.28])
        ax3.set_title("Planta (entrada de cabos " + ("por baixo" if getattr(ped, "entrada_cabos", "baixo") != "cima" else "por cima") + ")",
                      fontsize=9)
        try:
            _mod3d = _vistas_modelo(fig, ped, res, pn, (ax, ax2, ax3))
        except Exception:
            _mod3d = None
            for a_ in (ax2, ax3):
                a_.remove()
    if _mod3d is not None:
        pass
    elif pn["tipo"] == "rack":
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
                  txt=(f"{PA.tag_modulo(pn, c['modulos'][0])}\n{pn['modulo']['modelo']}" if c["tipo"] == "armario" else "Entrada\n-Q0"), fs=6.5)
            x0 += c["largura"]
        _cota(ax, 0, h + 90, L, h + 90, f"{L:.0f}")
        _cota(ax, -90, 0, -90, h, f"{h:.0f}")
        ax.set_xlim(-250, L + 150)
        ax.set_ylim(-150, h + 200)
    else:
        n = pn["modulo"]["n"]
        for k in range(n):
            _rect(ax, k * (w + 200), 0, w, h, fc="#d6e6f2", ec=COR_MOD, txt=f"{PA.tag_modulo(pn, k)}\n{pn['modulo']['modelo']}", fs=6)
        _rect(ax, 0, h + 300, 600, 500, fc="#eeeeee", ec="k", txt="Quadro de proteção\n-Q0 + -Q1…", fs=7)
        _cota(ax, 0, -60, pn["dim_mm"]["largura"], -60, f"{pn['dim_mm']['largura']:.0f}")
        ax.set_xlim(-200, max(pn["dim_mm"]["largura"], 600) + 200)
        ax.set_ylim(-250, h + 1000)
    ax.set_aspect("equal")
    ax.axis("off")

    if _mod3d is not None:
        ax4 = fig.add_axes([0.70, 0.30, 0.28, 0.30])
        _iso(ax4, pn)
    elif pn["tipo"] == "rack":
        # lateral
        ax2 = fig.add_axes([0.50, 0.30, 0.17, 0.64])
        ax2.set_title("Vista lateral (corte)", fontsize=9)
        _rect(ax2, 0, 0, P, A, ec=COR_EST, lw=1.4)
        _rect(ax2, 0, -100, P, 100, fc="#333333")
        c0 = next(c for c in pn["colunas"] if c["modulos"])
        ys0 = _y_mods(pn, c0)
        for y_ in ys0:
            _rect(ax2, 50, y_, d, h, fc="#d6e6f2", ec=COR_MOD)
        ar_teto = pn["termica"].get("exaustao") == "teto"
        for y_ in ys0:
            yy = y_ + h / 2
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
        ax3 = fig.add_axes([0.70, 0.62, 0.28, 0.28])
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
                           f"{res['escolha']['kvar_total']:.0f} kvar – {ped.tensao_v:g} V {ped.freq_hz:g} Hz {_fios_pt(ped)}"),
           ("Dimensões (L × A × P)", f"{L:.0f} × {A:.0f} × {P:.0f} mm" + (" + base 100 mm" if pn["tipo"] == "rack" else "")
            + f" – {len(pn['colunas'])} {'gabinete' if (len(pn['colunas'])) == 1 else 'gabinetes'} – peso ≈ {pn['peso_kg']} kg" + (" (estimado)" if pn["peso_estimado"] else "")),
           ("Proteção", (" + ".join(f"{g['geral']['tag']} {g['geral']['In']} A" for g in pn.get("gabinetes") or [] if g.get("alimentador"))
                         or f"-Q0 {pr['geral']['In']} A") + f" {pr['geral']['tipo']}"
                        + (f" / módulos {pr['modulo']['In']} A" if pr.get("por_modulo", True) else " / sem disjuntor por módulo")
                        + f" – Icu ≥ {pr['geral']['Icu_ka']} kA – barramento Cu nu {pr['barramento']['barra']} mm"),   # v1.54.0 (banca H11)
           ("Alimentação", pr["alimentacao"]["cabos"] + f" – entrada por {'cima' if getattr(ped, 'entrada_cabos', 'baixo') == 'cima' else 'baixo'}"),
           ("Térmica", f"perdas {tm['perdas_w']['total'] / 1000:.1f} kW – ar " + ("frente → trás (portas perfuradas)" if tm.get("exaustao") != "teto"
                                                                                 else f"exaustores no teto ({tm.get('exaustores_por_coluna')} por coluna)")
                       + f" – {tm.get('vazao_total_m3h', '–')} m³/h" + (" (mínima por balanço – PREMISSA)" if tm.get("vazao_minima") else "")
                       + f" – {pn['ip']}"),   # v1.54.0 (banca 05 1.2)
           (f"TC ({pn['tc'].get('posicao_txt', 'lado da rede')})", f"{pn['tc']['qtd']} × {pn['tc']['relacao']} cl. {pn['tc']['classe']}"
            + (f" + {pn['tc']['qtd_aux']} auxiliares {pn['tc'].get('relacao_aux')} no(s) alimentador(es) do filtro, em oposição"
               if pn["tc"].get("auxiliar") else "") + " – " + (f"só no módulo mestre {PA.tag_modulo(pn, 0)} (os demais pela CAN)"
                       if (res["escolha"].get("modulo") or {}).get("tc_so_mestre")
                       else (pn["tc"].get("serie") or "secundários em série por todos os módulos")))]
    lin = [(a, _plural(b)) for a, b in lin]
    for i, (a, b) in enumerate(lin):
        axt.text(0.0, 0.92 - i * 0.15, a, fontsize=8, weight="bold", transform=axt.transAxes)
        _fs = 8 if len(b) <= 120 else max(5.5, 8 * 120 / len(b))      # v1.53.1 (auditoria 4): linha longa não invade o carimbo
        axt.text(0.16, 0.92 - i * 0.15, b, fontsize=_fs, transform=axt.transAxes)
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
        for y_ in sorted(_y_mods(pn, c)):
            caixa(x0 + (c["largura"] - w) / 2, 50, y_, w, d, h, "#9cc3de", COR_MOD)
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
    _m3 = None
    if pn["tipo"] == "rack" and (pn.get("arranjo") or {}).get("barramento_vertical") and getattr(dxf_painel, "_res", None):
        try:                                        # v1.53.1 (auditoria RFQ, C1): o MESMO modelo do 2D/3D
            from . import painel3d_ativo as P3
            from . import painel2d as P2
            _m3 = P3.modelo(ped, dxf_painel._res, pn)
        except Exception:
            _m3 = None
    if _m3 is not None:
        so_m = bool(((dxf_painel._res.get("escolha") or {}).get("modulo") or {}).get("tc_so_mestre"))
        lay_g = {"estrutura": "ESTRUTURA", "base": "ESTRUTURA", "placa": "ESTRUTURA", "frente": "MODULOS", "tras": "BARRAMENTO"}
        W3, H3, D3 = _m3["W"], _m3["H"], _m3["D"]
        for vista, eixo, dx, grupos in (("F", ("x", "z"), 0, {"estrutura", "base", "placa", "frente"}),
                                        ("L", ("y", "z"), W3 + 600, {"estrutura", "base", "placa", "frente", "tras"})):
            bx, tubos = P2._caixas(_m3, grupos)
            for b in bx:
                if vista == "L" and not ((b[1] - b[0] < W3 * 0.95) or b[6] in ("placa", "estrutura", "base")):
                    continue
                u0, u1, w0, w1 = P2._proj(b, eixo)
                ret(dx + u0, w0, u1 - u0, w1 - w0, lay_g.get(b[6], "ESTRUTURA"))
        from . import painel_ativo as PA
        t1 = PA.tag_modulo(pn, 0)
        for pc in _m3["pecas"]:
            if pc.get("t") == "rotulo" and pc.get("g") in ("frente", "porta_f") and "GABINETE" not in str(pc["txt"]).upper():
                txt = str(pc["txt"]) + (" - MESTRE (TC)" if so_m and str(pc["txt"]).startswith(t1 + " ") else "") \
                    + (" (porta)" if pc["g"] == "porta_f" else "")
                msp.add_text(txt, height=22, dxfattribs={"layer": "TEXTO"}).set_placement(
                    (pc["x"], pc["z"]), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
        for (a, b) in (((0, H3 + 150), (W3, H3 + 150)), ((W3 + 600, H3 + 150), (W3 + 600 + D3, H3 + 150))):
            msp.add_linear_dim(base=a, p1=(a[0], H3), p2=(b[0], H3), dimstyle="EZDXF", override={"dimtxt": 40},
                               dxfattribs={"layer": "COTAS"}).render()
        msp.add_linear_dim(base=(-200, 0), p1=(0, 0), p2=(0, H3), angle=90, dimstyle="EZDXF", override={"dimtxt": 40},
                           dxfattribs={"layer": "COTAS"}).render()
        msp.add_text(f"VISTA FRONTAL (sem portas) / VISTA LATERAL – {cod} – {ped.cliente or ''}", height=60,
                     dxfattribs={"layer": "TEXTO"}).set_placement((0, -400))
    elif pn["tipo"] == "rack":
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
        for y_ in _y_mods(pn, c0):
            ret(xs + 50, y_, d, h, "MODULOS")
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
                    PA.tag_modulo(pn, c['modulos'][0]) if c["tipo"] == "armario" else "-Q0", 40)
                x0 += c["largura"]
        else:
            for k in range(pn["modulo"]["n"]):
                ret(k * (w + 200), 0, w, h, "MODULOS", PA.tag_modulo(pn, k), 30)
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
    _uc = getattr(ped, "unifilar_cliente", None) or {}
    _vp = ((_uc.get("trafo") or {}).get("tensoes") if isinstance(_uc.get("trafo"), dict) else None)
    if not _vp:
        _vk = (_uc.get("rede") or {}).get("v_kv") if isinstance(_uc.get("rede"), dict) else None
        _vp = (f"{_vk:g} kV / {ped.tensao_v:g} V" if _vk else f"AT / {ped.tensao_v:g} V")
    ax.text(35, 100.5, f"TR  {ped.trafo_kva:g} kVA\nZ = {ped.trafo_z_pct:g} %\n{_vp}", fontsize=8, va="center")
    ax.plot([30, 30], [95.3, 80], "k", lw=lw)
    # TC no lado da fonte
    ax.add_patch(Circle((30, 88), 1.6, fill=False, lw=1.0))
    ax.add_patch(Circle((30, 88), 2.3, fill=False, lw=0.6))
    tc = pn["tc"]
    ax.text(33.5, 88, f"TC {tc['relacao']} cl. {tc['classe']} (3×)\n{tc.get('posicao_txt', 'lado da rede')}" + (f" + {tc['qtd_aux']} TC auxiliares" if tc.get("auxiliar") else "") + f" – sinal ao {ped.tipo.upper()}", fontsize=7.5, va="center")
    # barra
    ax.plot([8, 150], [80, 80], "k", lw=3)
    ax.text(31.5, 83.2, "-QF0 entrada do QGBT (existente)", fontsize=5.6, va="center")       # v1.53.1 (auditoria 4)
    ax.text(9, 81.5, f"Barra {ped.projeto or 'QGBT'}  {ped.tensao_v:g} V {ped.freq_hz:g} Hz {_fios_pt(ped)}  –  Ik3 máx. {(res['rede'].get('Ik_iec_a') or res['rede']['Isc_a']) / 1000:.1f} kA (IEC 60909)",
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
    # alimentador(es) do painel – v1.45.0: um por gabinete (geral em cada um) ou um só com gabinetes acoplados
    xp = max(xb + 6, 52)
    pr = pn["protecao"]
    gabs = pn.get("gabinetes") or [dict(n=n, I=n * float(esc["modulo"]["corrente_a"]),
                                        geral=dict(In=pr["geral"]["In"], tipo=pr["geral"]["tipo"], tag="-Q0"), alimentador=True)]
    por_mod = pr.get("por_modulo", True)
    passo = 11 if n <= 9 else 8
    gap_g = 6
    x = xp
    mi = 0
    x_mods = []
    n_al = sum(1 for g in gabs if g["alimentador"])
    for j, g in enumerate(gabs):
        q = g["n"]
        x0g = x
        x1g = x + passo * (q - 1)
        xg = x0g
        if g["alimentador"]:
            I_al = g["I"] if n_al > 1 else sum(gg["I"] for gg in gabs)
            ax.plot([xg, xg], [80, 77.5], "k", lw=lw)
            _ge = [x for x in ((res.get("eletrico") or {}).get("gabinetes") or []) if x.get("alimentador") and x.get("Ir_qgbt")]
            _ir = (_ge[min(j, len(_ge) - 1)]["Ir_qgbt"] if _ge else None)     # v1.53.1 (auditoria RFQ, achado 11): o Ir da memória
            _jq = len([gg for gg in gabs[:j + 1] if gg["alimentador"]])
            _djs = __import__("re").findall(r"DJ\d+[A-Z]?-\d+", str((getattr(ped, "unifilar_cliente", {}) or {}).get("ponto_ligacao", "")))
            _dj = (f" ({_djs[_jq - 1]})" if len(_djs) >= _jq else "")
            _disj_sym(ax, xg, 77.5, (f"-QF{_jq}{_dj} saída QGBT\nIr = {_ir:.0f} A" if _ir else
                                     f"-QF{_jq}{_dj} saída QGBT\nIr ≥ {1.25 * I_al:.0f} A"), fs=5.6)
            ax.plot([xg, xg], [73.5, 62.5], "k", lw=lw)
            if tc.get("auxiliar"):
                ax.add_patch(Circle((xg, 68), 1.3, fill=False, lw=1.0))
                ax.add_patch(Circle((xg, 68), 1.9, fill=False, lw=0.6))
                t0 = 4 + 3 * j
                ax.text(xg + 2.4, 68.6, f"-T{t0}…T{t0 + 2} TC aux. {tc.get('relacao_aux') or tc['relacao']}"
                        + (f"\n+ interm. {tc['intermediario']}" if tc.get("intermediario") else "") + "\nem OPOSIÇÃO aos principais",
                        fontsize=5.6, va="center", color="#7b1fa2")
            _disj_sym(ax, xg, 62.5, f"{g['geral']['tag']} {g['geral']['In']} A\nIcu {pr['geral']['Icu_ka']} kA", fs=6)
            ax.plot([xg, xg], [58.5, 56], "k", lw=lw)
        ax.plot([x0g - 1, max(x1g, x0g) + 1], [56, 56], "k", lw=2.2)
        if j and not g["alimentador"]:                              # acoplamento por barramento ao gabinete anterior
            ax.plot([x0g - gap_g - passo * 0 - 1, x0g - 1], [56, 56], "k", lw=2.2, ls="--")
        for k in range(q):
            xm = x0g + k * passo
            if por_mod:
                ax.plot([xm, xm], [56, 50], "k", lw=lw)
                _disj_sym(ax, xm, 50, f"{PA.tag_modulo(pn, mi, '-Q')}\n{pr['modulo']['In']} A", fs=5.6)
                ax.plot([xm, xm], [46, 38], "k", lw=lw)
            else:
                ax.plot([xm, xm], [56, 38], "k", lw=lw)
            ax.add_patch(Rectangle((xm - 3.5, 26), 7, 12, fc="#d6e6f2", ec=COR_MOD, lw=1.2))
            res_ = ""                                 # v1.50.0: N+1 ativo – nenhum módulo é "o reserva"
            ax.text(xm, 32, f"{PA.tag_modulo(pn, mi)}\n{esc['modulo']['modelo'].split('/')[0]}\n{esc['modulo']['corrente_a']:g} A{res_}", ha="center",
                    va="center", fontsize=5.6)
            if not (esc["modulo"].get("tc_so_mestre") and mi > 0):        # v1.53.1: TC só ao mestre
                ax.plot([xm, xm], [26, 22], color="#888", lw=0.8, ls=":")
            x_mods.append(xm)
            mi += 1
        _mg = PA.mesmo_gabinete(pn)
        ax.add_patch(Rectangle((x0g - 7, 19), max(x1g - x0g, 0) + 14, 48 if _mg else 47, fill=False, ls=(":" if _mg else "--"),
                               lw=(0.8 if _mg else 1), ec="#1F3A5F"))
        ax.text(x0g + 1.2 if _mg else x0g - 6, 65 if _mg else 63.5,
                ((f"ALIMENTADOR {g['lado'].upper()}" if _mg else f"GABINETE {g.get('coluna')} – {g['lado'].upper()}")
                 if g.get("lado") else f"GABINETE {j + 1}"), fontsize=6.2 if _mg else 6.5, color="#1F3A5F", weight="bold")
        x = x1g + passo + gap_g + 8
    _n_fis = len({g.get("coluna") or k for k, g in enumerate(gabs)})            # v1.52.0: gabinetes físicos
    if PA.mesmo_gabinete(pn) and _n_fis == 1:                                  # v1.53.1: 1 gabinete com os 2 alimentadores
        ax.add_patch(Rectangle((xp - 9, 17), (x - passo - gap_g - 8) - xp + 18, 53, fill=False, ls="--", lw=1.2, ec="#1F3A5F"))
        ax.text(xp - 8, 68.2, "GABINETE 1", fontsize=7, color="#1F3A5F", weight="bold")
    ax.text(xp - 6, 15.5, f"Painel {ped.tipo.upper()}  {cod}  –  {_n_fis} {'gabinete' if (_n_fis) == 1 else 'gabinetes'}"
            + (f" com {len(gabs)} alimentadores" if _n_fis < len(gabs) else "") + ", total " + f"{pn['dim_mm']['largura']:.0f} × "
                          f"{pn['dim_mm']['altura']:.0f} × {pn['dim_mm']['profundidade']:.0f} mm"
            + (f"  –  {esc['n_necessario']} módulos necessários + {esc['n_reserva']} redundante (N+{esc['n_reserva']} ativo, todos ligados)" if esc.get("n_reserva") else ""),
            fontsize=7.2, color="#1F3A5F")
    if esc["modulo"].get("tc_so_mestre"):                     # v1.53.1: TC só no mestre; CAN entre os módulos (traço-ponto)
        ax.plot([x_mods[0], x_mods[-1]], [24, 24], color="#2e7d32", lw=0.8, ls="-.")
        ax.text(x_mods[-1] + 1, 24, "CAN", fontsize=5.6, color="#2e7d32", va="center")
        ax.plot([xp - 7, x_mods[0]], [22, 22], color="#888", lw=0.8, ls=":")
    else:
        ax.plot([x_mods[0], x_mods[-1]], [22, 22], color="#888", lw=0.8, ls=":")
    ax.annotate("", (30, 85.5), (xp - 7, 22), arrowprops=dict(arrowstyle="-", color="#888", lw=0.8, ls=":",
                                                              connectionstyle="angle,angleA=0,angleB=90"))
    ax.text(xp - 6, 19.5 if not esc["modulo"].get("tc_so_mestre") else 18, (f"TC só no módulo mestre {PA.tag_modulo(pn, 0)} (pontilhado); CAN entre todos os módulos (traço-ponto)" if esc["modulo"].get("tc_so_mestre")
                           else "secundários dos TC em série por TODOS os módulos (um laço) + RS485 (linha pontilhada)"), fontsize=6.3, color="#666")
    # quadro
    ax.text(118, 2, f"{ped.cliente or ''} – {ped.projeto or ''}\nDiagrama unifilar {cod}\n{n} × {esc['modulo']['modelo']} = {esc['I_total']:.0f} A / "
                     f"{esc['kvar_total']:.0f} kvar\nFSEN {versao} – Electric Service", fontsize=8, bbox=dict(fc="#f4f4f4", ec="k"))
    from . import marca as _MARCA; _MARCA.logo_fig(fig, [0.835, 0.935, 0.14, 0.045])
    fig.savefig(arq_pdf)
    if arq_png:
        fig.savefig(arq_png, dpi=110)
    plt.close(fig)
    return arq_pdf


def _fios_pt(ped):
    """v1.53.1 (auditoria 4): '3P3W' é sigla em inglês – no PT, '3F + PE (sem neutro)' (o EN traduz de volta)."""
    f = str(getattr(ped, "fios", "") or "")
    return {"3P3W": "3F + PE (sem neutro)", "3P4W": "3F + N + PE"}.get(f.upper(), f)


def _disj_sym(ax, x, y, txt, fs=7):
    ax.plot([x, x + 1.8], [y, y - 3], "k", lw=1.3)
    ax.plot([x - 0.7, x + 0.7], [y + 0.7, y - 0.7], "k", lw=1.0)
    ax.plot([x - 0.7, x + 0.7], [y - 0.7, y + 0.7], "k", lw=1.0)
    ax.plot([x, x], [y - 3, y - 4], "k", lw=1.3)
    ax.text(x + 2.2, y - 1.5, txt, fontsize=fs, va="center")
