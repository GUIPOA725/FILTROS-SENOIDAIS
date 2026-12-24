"""Painel 3D / 2D do filtro ativo (AHF/SVG em rack) no padrão Electric – v1.45.0; ESTRUTURA RACK dos fabricantes v1.46.2.

Mesmo motor e mesma sequência de folhas do banco dessintonizado (painel3d / painel2d): UM modelo de peças com posição e medida
→ renders 3D (pyvista) + vistas 2D cotadas + DXF, nunca divergentes. Concepção (manual + desenho dimensional do fabricante e
boas práticas de painel de eletrônica de potência):
  • coluna autoportante modular, base 100 mm, porta frontal e traseira PERFURADAS (ar frente → trás pelos ventiladores do módulo);
  • v1.46.2 – SEM placa de montagem (padrão rack CoePower / Yingtong / Sinexcel / Aktif): estrutura de perfis com MONTANTES
    PERFURADOS na frente e atrás de cada lado do módulo; o módulo entra pela frente, apoia nos TRILHOS laterais (cantoneiras
    frente → trás) e as orelhas são aparafusadas nos montantes (4 × M6 em porca gaiola); TAMPAS CEGAS nos vãos sem módulo
    (o ar quente não volta para a frente);
  • topo: disjuntores dos módulos e o geral em TRAVESSAS horizontais de montagem, barramento principal à frente delas;
  • trás: canaleta vertical de FORÇA de um lado (cabos disjuntor → borne traseiro do módulo) e de SINAL do outro (TC em série,
    RS485, 24 V) – separados; barra PE embaixo; entrada de cabos por baixo na coluna de entrada (ACB, TC auxiliares, comando).
Medidas: desenho do fabricante (catálogo) e tabela orientativa de disjuntores; o que não tem medida confirmada vai para "faltam".
"""
from __future__ import annotations

import math
import os

from . import checagem as CK
from . import painel_ativo as PA          # v1.49.7: tag_modulo (tags iguais às do esquema)
from .painel3d import (BASE, C_BARRA, C_PERFIL, C_PLACA, C_PORTA, C_TETO, C_VERM, PERFIL, _cl, _cx, _d_cabo, _portas_abertas,
                       _terra, _tubo, _tubo_va, renders)

CHAPA = 2
# v1.46.3 – cores claras do painel de filtro ativo: gabinete RAL 7035 (cinza claro), rack galvanizado, módulos cinza claro
C_PORTA = "#cfd3d1"          # RAL 7035 – portas, laterais (só neste painel; o banco segue com as cores dele)
C_PERFIL = "#dde0e3"         # estrutura do gabinete (perfil galvanizado / zincado)
C_MOD, C_MOD_F, C_GRADE = "#d9dcdf", "#8a9096", "#eef0f2"
C_DISJ, C_ACB, C_CANAL, C_TAMPA = "#3a3d41", "#34373a", "#c4c8cc", "#e2e5e8"
C_FORCA, C_SINAL, C_485 = "#1c1c1c", "#3a6ea5", "#7b1fa2"
Y_BARRA_DISJ = 330          # face da placa de montagem dos disjuntores (recuada)

TITULOS = {
    "fechado_f": "Painel fechado – frente", "fechado_t": "Painel fechado – fundo",
    "aberto_f": "Portas frontais abertas", "aberto_t": "Portas traseiras abertas",
    "estrutura_f": "Sem chapas – frente", "estrutura_t": "Sem chapas – fundo",
    "placa_f": "Rack: módulos nos trilhos e disjuntores", "placa_t": "Câmara traseira: bornes, cabos e canaletas",
    "frontal": "Vista frontal", "lateral": "Vista lateral", "traseira": "Vista traseira",
}


def _rot(p, g, x, y, z, txt):
    """Plaqueta de identificação (acrílico preto) + texto da tag."""
    s = -1 if g != "tras" else 1
    _cx(p, g, x - 30, y + (s * 2 if s > 0 else -2), z, 60, 2, 16, "#111111")
    p.append(dict(t="rotulo", g=g, x=x, y=y + s * 6, z=z + 8, txt=txt))


C_GALV = "#e4e7ea"           # aço galvanizado (montantes, travessas, tampas cegas)


def _montante(p, g, x, y, z, A, face_y, larg=30):
    """v1.46.2 – montante de rack em perfil perfurado (furação quadrada a cada 50 mm na face)."""
    _cx(p, g, x, y, z, larg, 30, A, "#d2d6da")
    for k in range(int((A - 30) // 50)):
        _cx(p, g, x + larg / 2 - 4.5, face_y, z + 20 + k * 50, 9, 1, 9, "#7a8086")


def _perfurado(p, g, x, y, z, L, A, esp=3, passo=30, furo=20, y_in=None):
    """v1.46.1 – chapa PERFURADA de porta de rack (furos quadrados em malha, padrão dos gabinetes de módulos AHF/SVG):
    fundo escuro (o interior visto pelos furos) + malha da chapa na cor da porta."""
    if L <= 40 or A <= 40:
        return
    if g in ("porta_f", "porta_t"):                       # v1.49.5: posição para desenhar a porta ABERTA furada (painel3d)
        p.append(dict(t="furo_porta", lado="f" if g == "porta_f" else "t", x0=x, x1=x + L, z0=z, z1=z + A))
    _cx(p, g, x, y, z, L, 1, A, "#6a7075")
    yb = y - esp if g != "porta_t" else y + 1             # malha do lado de fora da porta (frente: y menor; trás: y maior)
    barra = passo - furo
    nx, nz = max(1, int(L // passo)), max(1, int(A // passo))
    mx, mz = (L - nx * passo + barra) / 2, (A - nz * passo + barra) / 2
    for k in range(nx + 1):
        _cx(p, g, x + mx - barra + k * passo, yb, z, barra, esp, A, C_PORTA)
    for k in range(nz + 1):
        _cx(p, g, x, yb, z + mz - barra + k * passo, L, esp, barra, C_PORTA)
    if y_in is not None:                                  # v1.49.5: furos dos dois lados – a porta aberta mostra a face interna furada
        _cx(p, g, x, y_in, z, L, 1, A, "#6a7075")
        yb2 = y_in + 1 if g != "porta_t" else y_in - esp
        for k in range(nx + 1):
            _cx(p, g, x + mx - barra + k * passo, yb2, z, barra, esp, A, C_PORTA)
        for k in range(nz + 1):
            _cx(p, g, x, yb2, z + mz - barra + k * passo, L, esp, barra, C_PORTA)


def _modulo(p, x, z, ped, md, tag, ender, i_sis, faltam, y_pl):
    """Módulo em rack com a forma do desenho do fabricante: frente perfurada com LEDs e alças, orelhas com 4 × M6 nos
    montantes, cantoneiras laterais M4 sobre os trilhos, borne de força e saída de ar atrás. Devolve pontos dos bornes."""
    w, d, h = md["w"], md["d"], md["h"]
    wo = md["wo"]
    y0 = y_pl + CHAPA                                     # corpo atrás da placa frontal
    _cx(p, "frente", x, y0, z, w, d, h, C_MOD)            # corpo
    _cx(p, "frente", x, y_pl - 3, z, w, 3, h, C_MOD_F)    # tampa frontal
    for k in range(int((h - 70) // 14)):                  # grade de entrada de ar (furos)
        _cx(p, "frente", x + 25, y_pl - 4, z + 22 + k * 14, w - 50, 1, 7, C_GRADE)
    for k in range(2):                                    # LEDs RUN / FAULT
        _cl(p, "frente", x + w - 70 + k * 22, y_pl - 4, z + h - 28, 8, 3, ("#2e7d32", "#c62828")[k], eixo="y")
    ea = (wo - w) / 2
    for xe in (x - ea, x + w):                            # orelhas + alças
        _cx(p, "frente", xe, y_pl - 3, z, ea, 3, h, "#c4c8cc")
    for xa in (x + 6, x + w - 26):
        _cx(p, "frente", xa, y_pl - 3 - (md.get("alca", 36) or 36), z + h * 0.2, 20, md.get("alca", 36) or 36, 14, "#222222")
        _cx(p, "frente", xa, y_pl - 3 - (md.get("alca", 36) or 36), z + h * 0.8 - 14, 20, md.get("alca", 36) or 36, 14, "#222222")
        _cx(p, "frente", xa, y_pl - 3 - (md.get("alca", 36) or 36) - 6, z + h * 0.2, 20, 6, h * 0.6, "#222222")
    fx, fz = md["furos"]
    xc, zc = x + w / 2, z + h / 2
    for sx in (-1, 1):                                    # 4 × M6 nas porcas flutuantes da placa
        for sz in (-1, 1):
            _cl(p, "frente", xc + sx * fx / 2, y_pl - 3, zc + sz * fz / 2, 11, 5, "#9e9e9e", eixo="y")
    for yy in (y0 + 100, y0 + d - 85):                    # cantoneiras do módulo (M4 × 8) – lados
        for xx in (x - 28, x + w):
            _cx(p, "tras", xx, yy - 20, z + 40, 28, 40, 4, "#c4c8cc")
            _cx(p, "tras", xx + (24 if xx < x else 0), yy - 20, z + 40, 4, 40, 30, "#c4c8cc")
    for xx in (x - 38, x + w + 8):                        # trilhos (cantoneiras de apoio) frente → trás
        _cx(p, "tras", xx, y0 + 5, z + 10, 30, d - 10, 30, "#c3c8cd")
    ya = y0 + d                                           # traseira: saída de ar quente (alto) + borne de força
    for k in range(int((h * 0.45) // 14)):
        _cx(p, "tras", x + 230, ya, z + h - 30 - k * 14, w - 260, 1, 7, C_GRADE)
    xb = x + md.get("borne_x", 42)
    lb = md.get("borne_L", 165)
    _cx(p, "tras", xb, ya, z + h - 75, lb, 38, 55, "#2b2b2b")
    pts = {}
    for k, f in enumerate(("L1", "L2", "L3", "N" if getattr(ped, "fios", "3P3W") == "3P4W" else "PE")):
        xx = xb + 20 + k * (lb - 40) / 3
        _cl(p, "tras", xx, ya + 38, z + h - 48, 16, 10, "#c9a227" if f != "PE" else "#2e7d32", eixo="y")
        pts[f] = (xx, ya + 50, z + h - 48)
    if getattr(ped, "fios", "3P3W") == "3P4W":
        pts["PE"] = (xb + lb + 15, ya + 50, z + h - 48)
        _cl(p, "tras", xb + lb + 15, ya + 38, z + h - 48, 12, 10, "#2e7d32", eixo="y")
    xs_ = x + w - 42 - 90                                 # bornes de sinal (CT1..CT3N, 24 V, RS485): posição a confirmar
    _cx(p, "tras", xs_, ya, z + h - 75, 90, 30, 40, C_VERM, 0.55)
    if "posição dos bornes de sinal do módulo (o desenho V1.1 só mostra o de força)" not in faltam:
        faltam.append("posição dos bornes de sinal do módulo (o desenho V1.1 só mostra o de força)")
    pts["SIG"] = (xs_ + 45, ya + 40, z + h - 55)
    _rot(p, "frente", xc, y_pl - 40, z + h + 6, f"{tag}  end. {ender}" if ender else tag)
    _rot(p, "tras", xc, ya + 60, z - 20, tag)
    return pts


def _disjuntor(p, x, y_face, z, L, A, P, tag, g="frente"):
    """Disjuntor caixa moldada (medidas da tabela orientativa): corpo, frente com manopla, protetores de terminais."""
    _cx(p, g, x, y_face - P, z, L, P, A, C_DISJ)
    _cx(p, g, x + L * 0.15, y_face - P - 8, z + A * 0.3, L * 0.7, 8, A * 0.4, "#43474b")
    _cx(p, g, x + L * 0.42, y_face - P - 30, z + A * 0.44, L * 0.16, 22, A * 0.12, "#e6e6e6")     # manopla
    for zz in (z - 18, z + A):                                                                       # protetores de bornes
        _cx(p, g, x + 4, y_face - P * 0.8, zz, L - 8, P * 0.7, 18, "#55595e")
    _rot(p, g, x + L / 2, y_face - P - 4, z - 40, tag)
    return dict(sup=[(x + L * (0.2 + 0.3 * k), y_face - P * 0.45, z + A + 18) for k in range(3)],
                inf=[(x + L * (0.2 + 0.3 * k), y_face - P * 0.45, z - 18) for k in range(3)])


def modelo(ped, res, pn):
    """Arranjo físico do painel do filtro ativo (mm; x largura, y profundidade 0 = frente, z altura a partir do piso)."""
    esc = res["escolha"]
    m = esc["modulo"]
    mt = {}
    try:
        from . import painel_ativo as PA
        mt = PA.montagem_fab(ped)
        c_man, c_rec = PA.cabo_modulo(ped, m)
    except Exception:
        c_man = c_rec = m.get("cabo_mm2") or 50
    cabo_estimado = not c_rec
    if not c_rec:                                   # catálogo sem bitola: estimativa pela corrente do módulo (a confirmar)
        In_m = float(m.get("corrente_a") or 100)
        c_rec = next(b_ for lim, b_ in ((50, 16), (75, 25), (100, 35), (150, 70), (200, 95), (10 ** 6, 120)) if In_m <= lim)
    ar = pn.get("arranjo") or {}
    dim = pn["dim_mm"]
    W, D = float(dim["largura"]), float(dim["profundidade"])
    H = float(dim["altura"]) + BASE
    dr = (pn["modulo"].get("desenho") or {})
    w, d, h = pn["modulo"]["dim"]
    md = dict(w=w, d=d, h=h, wo=pn["modulo"].get("largura_orelhas") or w,
              furos=(dr.get("furos_mm") or [w + 26, h / 2]), recorte=(dr.get("recorte_mm") or [w + 8, h + 5]),
              alca=(dr.get("profundidade_alcas_mm", d + 36) - d) if dr else 36)
    y_pl = float(ar.get("pleno_frente", 120))
    gap = float(ar.get("gap_mod", 50))
    z_base = BASE + float(ar.get("zona_base", 200))
    dj = ar.get("disj_mod") or dict(L=105, A=161)
    dg = ar.get("disj_geral") or dict(In=pn["protecao"]["geral"]["In"], tipo=pn["protecao"]["geral"]["tipo"], L=280, A=320)
    p, faltam, ver = [], [], []
    if cabo_estimado:
        faltam.append(f"bitola do cabo do módulo (catálogo sem dado – desenhado com {c_rec} mm²)")
    cols = pn["colunas"]
    xs = [0.0]
    for c in cols:
        xs.append(xs[-1] + c["largura"])
    D_f = _d_cabo(c_rec or 50)
    n = int(esc["n"])
    dips = list(mt.get("enderecos_dip_400v") or [])
    n_sis = int(esc.get("n_sistemas", 1) or 1)
    n_por = math.ceil(n / n_sis)
    zt = H - 40
    zona_geral = float(ar.get("zona_geral", 0) or 0)
    so_geral = bool(ar.get("so_geral"))
    # ---------- estrutura, base, teto, laterais, portas (perfuradas)
    _cx(p, "base", 0, 0, 0, W, D, BASE, "#1e1e1e")
    for x in xs:
        xx = min(max(x - PERFIL / 2, 0), W - PERFIL)
        for y in (0, D - PERFIL):
            _cx(p, "estrutura", xx, y, BASE, PERFIL, PERFIL, H - BASE, C_PERFIL)
    for z in (BASE, zt):
        for y in (0, D - PERFIL):
            _cx(p, "estrutura", 0, y, z, W, PERFIL, PERFIL, C_PERFIL)
        for x in xs:
            xx = min(max(x - PERFIL / 2, 0), W - PERFIL)
            _cx(p, "estrutura", xx, 0, z, PERFIL, D, PERFIL, C_PERFIL)
    _cx(p, "teto", 0, 0, H, W, D, 3, C_TETO)
    for xl in (-3, W):
        _cx(p, "lateral", xl, 0, BASE, 3, D, H - BASE, C_PORTA)
    # v1.46.1 – módulos de CIMA para BAIXO logo abaixo dos disjuntores (gabinete rack CoePower "Rack Mount Cabinet" / Sinexcel
    # Flexi): o espaço que sobra fica embaixo (tampas cegas, reserva). Se não couber, empilha a partir da base.
    zb = H - 60 - 150 - zona_geral
    por_f = max(1, int(ar.get("por_fileira", 5)))
    fil_d = float(ar.get("fileira_disj", 220))
    Ad0 = float((ar.get("disj_mod") or dict(A=161))["A"])
    z_top_mod, z_ini = {}, {}
    for i, c in enumerate(cols):
        k = len(c.get("modulos") or [])
        if so_geral:
            z_low = zb - 150
        else:
            z_low = zb - 90 - Ad0 - (math.ceil(k / por_f) - 1) * fil_d - 18 if k else zb
        zi_ = z_low - 80 - 120 - (k * (h + gap) - gap) - 20
        z_ini[i] = zi_ if (k and zi_ >= z_base) else z_base
        z_top_mod[i] = z_ini[i] + 20 + k * (h + gap) - gap if k else z_base
    # v1.49.5 – PADRÃO VERTICAL (gabinete Sinexcel Flexi / CoePower): módulos empilhados logo abaixo do barramento, barramento
    # vertical na faixa lateral traseira (fora da saída de ar), um disjuntor geral por painel – em cima (cabos por cima) ou embaixo
    # (cabos por baixo, como o gabinete Sinexcel)
    vert = bool(ar.get("barramento_vertical"))
    cima = getattr(ped, "entrada_cabos", "baixo") == "cima"
    nf_ = 4 if getattr(ped, "fios", "3P3W") == "3P4W" else 3
    z_geral0 = None
    if vert:
        if not cima:
            zb = BASE + 70                                    # barramento do geral embaixo; geral logo acima dele
            z_geral0 = zb + 40 * nf_ + 60
        z_alvo = (zb - 60) if cima else (H - 60 - 300)        # topo da pilha de módulos
        for i, c in enumerate(cols):
            k = len(c.get("modulos") or [])
            z_ini[i] = z_alvo - 20 - (k * (h + gap) - gap) if k else z_base
            z_top_mod[i] = z_alvo if k else z_base
    for i, c in enumerate(cols):
        x0, Lc = xs[i], c["largura"]
        k = len(c.get("modulos") or [])
        # v1.46.1 – portas no padrão "Rack Mount Cabinet" (CoePower) / Flexi (Sinexcel): FRENTE em duas – porta de cima lisa
        # (IHM 7", sinaleiros, emergência, manopla do geral) e porta de baixo com uma faixa PERFURADA em frente a cada módulo
        # (furos voltados para a grade de entrada do módulo); TRÁS uma porta de altura total com faixas perfuradas em frente à
        # saída de ar de cada módulo e uma no alto (disjuntores). Rodapé com rasgo de ventilação.
        zs_c = [z_ini[i] + 20 + j_ * (h + gap) for j_ in range(k)]
        z_div = z_top_mod[i] + 100 if k else H - 700
        for lado, y_p in (("porta_f", -18), ("porta_t", D)):
            yv = y_p - 1 if lado == "porta_f" else y_p + 19
            yi = 0.5 if lado == "porta_f" else D - 1.5
            if lado == "porta_f" and c["tipo"] == "modulos":
                _cx(p, lado, x0 + 4, y_p, BASE + 6, Lc - 8, 18, z_div - BASE - 10, C_PORTA)
                _cx(p, lado, x0 + 4, y_p, z_div + 4, Lc - 8, 18, H - 6 - z_div - 4, C_PORTA)
            else:
                _cx(p, lado, x0 + 4, y_p, BASE + 6, Lc - 8, 18, H - BASE - 12, C_PORTA)
            if c["tipo"] == "modulos":
                for zz_ in zs_c:
                    _perfurado(p, lado, x0 + 45, yv, zz_ - 10, Lc - 90, h + 20, y_in=yi)
                if lado == "porta_t":
                    _perfurado(p, lado, x0 + 45, yv, z_div + 100, Lc - 90, min(360, H - 200 - z_div - 100), y_in=yi)
            else:                                             # coluna de entrada: perfurada embaixo e em cima (ACB no meio)
                for zg, ag in ((BASE + 60, 500), (H - 560, 480)):
                    _perfurado(p, lado, x0 + 45, yv, zg, Lc - 90, ag, y_in=yi)
        for y_r in (-2, D):                                   # rodapé: rasgo de ventilação frente e trás
            _cx(p, "base", x0 + 80, y_r, 30, Lc - 160, 2, 40, "#0b0b0b")
        xm = x0 + Lc - 80 if i % 2 == 0 else x0 + 50           # v1.50.0: puxador com fecho nas portas da FRENTE e de TRÁS
        for lado_, yv_ in (("porta_f", -19 - 14), ("porta_t", D + 18 + 4)):
            _cx(p, lado_, xm, yv_, BASE + (H - BASE) * 0.5 - 100, 30, 14, 200, "#2a2a2a")
    # ---------- barramento principal (à frente da placa recuada, no topo, todas as colunas)
    fases = ["L1", "L2", "L3"] + (["N"] if getattr(ped, "fios", "3P3W") == "3P4W" else [])
    zbar = {f: zb + 20 + k * 40 for k, f in enumerate(fases)}
    por_gab = bool(ar.get("por_gab_feed"))
    for f, zz in zbar.items():
        if por_gab:                                           # barramento de cada gabinete (alimentadores separados)
            for i_, c_ in enumerate(cols):
                if c_.get("alim2"):                           # v1.52.0: 2 alimentadores – barra dividida (esquerda / direita)
                    Lh = c_["largura"] / 2
                    _cx(p, "frente", xs[i_] + 40, Y_BARRA_DISJ - 95, zz, Lh - 70, 10, 30, C_BARRA)
                    _cx(p, "frente", xs[i_] + Lh + 30, Y_BARRA_DISJ - 95, zz, Lh - 70, 10, 30, C_BARRA)
                else:
                    _cx(p, "frente", xs[i_] + 40, Y_BARRA_DISJ - 95, zz, c_["largura"] - 80, 10, 30, C_BARRA)
        else:
            _cx(p, "frente", 40, Y_BARRA_DISJ - 95, zz, W - 80, 10, 30, C_BARRA)
    for x in [xs[0] + 80] + [xs[i] + cols[i]["largura"] / 2 for i in range(len(cols))] + [xs[-1] - 80]:
        for zz in zbar.values():
            _cl(p, "frente", x, Y_BARRA_DISJ - 45, zz + 15, 26, 85, "#7a1d1d", eixo="y")
    p.append(dict(t="rotulo", g="frente", x=W / 2, y=Y_BARRA_DISJ - 110, z=zb + 20 + 40 * len(fases) + 10,
                  txt=f"Barramento {pn['protecao']['barramento']['barra']} mm Cu" + (" (um por gabinete)" if por_gab else "")))
    # ---------- v1.49.5: barramento VERTICAL traseiro de cada painel (faixa lateral esquerda, fora da saída de ar dos módulos)
    y_vb = y_pl + CHAPA + d + 15
    xv = {}
    if vert:
        passo_b = 30 if nf_ == 3 else 24
        for i, c in enumerate(cols):
            if not c.get("modulos"):
                continue
            x0c = xs[i]
            for k, f in enumerate(fases):
                xk = x0c + PERFIL / 2 + 8 + k * passo_b
                xv[(i, f)] = xk
                zf = zbar[f]
                z_lo, z_hi = min(z_ini[i], zf), max(z_top_mod[i], zf + 30)
                _cx(p, "tras", xk, y_vb, z_lo, 10, 40, z_hi - z_lo, C_BARRA)                                   # barra vertical
                _cx(p, "tras", xk, Y_BARRA_DISJ - 95, zf, 10, y_vb - (Y_BARRA_DISJ - 95), 30, C_BARRA)          # ligação ao geral
            for zz in range(int(z_ini[i]), int(z_top_mod[i]), 300):                                            # isoladores
                _cx(p, "tras", x0c + PERFIL / 2 + 2, y_vb + 40, zz, passo_b * nf_ + 8, 14, 30, "#7a1d1d")
            p.append(dict(t="rotulo", g="tras", x=x0c + PERFIL / 2 + 50, y=y_vb + 70, z=z_top_mod[i] + 50,
                          txt=f"barramento vertical {pn['protecao']['barramento']['barra']} mm Cu" + (" – ESQUERDO (-Q01)" if c.get("alim2") else "")))
            if c.get("alim2"):                                # v1.52.0: 2º barramento vertical (lado direito, mais atrás) + barreira
                y_vb2 = D - 62
                for k, f in enumerate(fases):
                    xk = x0c + c["largura"] - PERFIL / 2 - 18 - (nf_ - 1 - k) * passo_b
                    xv[(i, f, 2)] = xk
                    zf = zbar[f]
                    z_lo, z_hi = min(z_ini[i], zf), max(z_top_mod[i], zf + 30)
                    _cx(p, "tras", xk, y_vb2, z_lo, 10, 40, z_hi - z_lo, C_BARRA)
                    _cx(p, "tras", xk, Y_BARRA_DISJ - 95, zf, 10, y_vb2 - (Y_BARRA_DISJ - 95), 30, C_BARRA)
                for zz in range(int(z_ini[i]), int(z_top_mod[i]), 300):
                    _cx(p, "tras", x0c + c["largura"] - PERFIL / 2 - 26 - passo_b * nf_, y_vb2 - 14, zz, passo_b * nf_ + 8, 14, 30, "#7a1d1d")
                _cx(p, "frente", x0c + c["largura"] / 2 - 2, Y_BARRA_DISJ - 120, BASE + 40, 4, 160, zbar[fases[-1]] + 60 - BASE - 40, "#e0e0e0")
                p.append(dict(t="rotulo", g="tras", x=x0c + c["largura"] - 120, y=y_vb2 + 50, z=z_top_mod[i] + 90,
                              txt=f"barramento vertical {pn['protecao']['barramento']['barra']} mm Cu – DIREITO (-Q02)"))
                p.append(dict(t="rotulo", g="frente", x=x0c + c["largura"] / 2, y=Y_BARRA_DISJ - 150, z=zbar[fases[-1]] + 90,
                              txt="barreira isolante entre os 2 alimentadores"))
    # ---------- barra PE embaixo, atrás
    y_pe = D - 45 if vert else D - 150
    _cx(p, "tras", 60, y_pe, BASE + 70, W - 120, 10, 40, C_BARRA)
    for x in (90, W / 2, W - 90):
        _cl(p, "tras", x, y_pe + 40, BASE + 90, 22, 40, "#2e7d32", eixo="y")
    p.append(dict(t="rotulo", g="tras", x=W / 2, y=y_pe + 20, z=BASE + 130, txt="-PE barra de terra"))
    # ---------- colunas
    i_mod = 0
    pe_pts = []
    sig_pts = []
    zrs = []
    for i, c in enumerate(cols):
        x0, Lc = xs[i], c["largura"]
        xa, xb = x0 + PERFIL / 2 + 4, x0 + Lc - PERFIL / 2 - 4
        _terra(p, "estrutura", x0 + 60, PERFIL + 12, BASE + 160, nome=f"estrutura coluna {i + 1}")
        _cx(p, "frente", (xa + xb) / 2 - 40, 200, H - 70, 80, 60, 25, "#f5f5f5")         # luminária
        if c["tipo"] == "entrada":
            _entrada(p, ped, pn, x0, Lc, xa, xb, H, zbar, dg, faltam, ver, D)
            continue
        if zona_geral:
            _geral_gab(p, ped, pn, c, i, x0, Lc, xa, xb, H, zbar, zona_geral, faltam, D, z_top_mod[i], z0_=z_geral0, vert=vert)
        # v1.46.2 – rack sem placa: montantes perfurados frente/trás, trilhos (no módulo), tampas cegas nos vãos livres
        zA1 = z_top_mod[i] + 80
        k = len(c["modulos"])
        xm = x0 + (Lc - w) / 2
        zs = [z_ini[i] + 20 + j * (h + gap) for j in range(k)][::-1]     # de cima para baixo: -U1 no alto
        y_mt = y_pl + CHAPA + d - 20
        for xx in (xm - 38, xm + w + 8):
            _montante(p, "placa", xx, y_pl, BASE + 30, zt - BASE - 30, y_pl - 1)          # frente: orelhas do módulo
            _montante(p, "tras", xx, y_mt, BASE + 30, zt - BASE - 30, y_mt + 30)          # trás: fim dos trilhos
        livres, zprev = [], BASE + 40                            # vãos sem módulo entre os montantes → tampas cegas
        for zz in sorted(zs):
            if zz - zprev > 5:
                livres.append((zprev, zz))
            zprev = zz + h
        livres.append((zprev, zA1))
        for z0_, z1_ in livres:
            _cx(p, "placa", xm - 8, y_pl, z0_, w + 16, CHAPA, z1_ - z0_, C_GALV)
            if z1_ - z0_ > 150:
                p.append(dict(t="rotulo", g="placa", x=xm + w / 2, y=y_pl - 10, z=(z0_ + z1_) / 2, txt="tampa cega"))
        # canaletas verticais: força (lado do borne do módulo) e sinal (lado oposto), atrás
        y_can = D - 135
        x_f, x_s = xa + 6, xb - 6 - 80
        for xx, tampa in ((x_f, "força"), (x_s, "sinal")):
            if vert and tampa == "força":                    # padrão vertical: sem canaleta de força (ligação direta à barra)
                continue
            _cx(p, "tras", xx, y_can, z_base, 80, 60, H - 60 - z_base - 40, C_CANAL)
            _cx(p, "tras", xx + 4, y_can + 60, z_base, 72, 3, H - 60 - z_base - 40, C_TAMPA)
        if not vert:
            p.append(dict(t="rotulo", g="tras", x=x_f + 40, y=y_can + 70, z=zA1 + 60, txt="canaleta FORÇA"))
        p.append(dict(t="rotulo", g="tras", x=x_s + 40, y=y_can + 70, z=zA1 + 60, txt="canaleta SINAL"))
        # disjuntores dos módulos em travessas horizontais (sem placa), numa ou mais fileiras abaixo do barramento
        por = max(1, int(ar.get("por_fileira", 5)))
        Ld, Ad, Pd = dj["L"], dj["A"], 90
        for fil in range(math.ceil(k / por)):
            if not so_geral:
                zd_ = zb - 90 - Ad - fil * float(ar.get("fileira_disj", 220))
                for zt_ in (zd_ + 25, zd_ + Ad - 65):
                    _cx(p, "placa", xa, Y_BARRA_DISJ, zt_, xb - xa, 30, 40, C_GALV)
            if vert:
                continue
            zh = zb - 90 - Ad - fil * float(ar.get("fileira_disj", 220)) - 18 - 90 - 40
            _cx(p, "tras", x_f, y_can, zh, xb - 6 - x_f, 60, 80, C_CANAL)
            _cx(p, "tras", x_f, y_can + 60, zh + 4, xb - 6 - x_f, 3, 72, C_TAMPA)
        for j, im in enumerate(c["modulos"]):
            fil, pos = divmod(j, por)
            nfil = min(por, k - fil * por)
            passo = (xb - xa - 40) / max(nfil, 1)
            xd = xa + 20 + passo * (pos + 0.5) - Ld / 2
            zd = zb - 90 - Ad - fil * float(ar.get("fileira_disj", 220))
            if not vert:
                zrs.append(zd)
            tag = PA.tag_modulo(pn, im, "-Q")
            if vert:                                             # v1.49.5: borne traseiro do módulo → barra vertical (cabo curto)
                zm = zs[j]
                ender = dips[(im % n_por)] if dips and (im % n_por) < len(dips) else ""
                pts = _modulo(p, xm, zm, ped, md, PA.tag_modulo(pn, im), ender, im // n_por, faltam, y_pl)
                for kf, f in enumerate(fases):
                    if f not in pts:
                        continue
                    xt, yt, zt_ = pts[f]
                    zc_ = zt_ + 25 + kf * (D_f + 4)
                    yc_ = y_vb + 58
                    if c.get("alim2") and j >= int(c["partes"][0]) and (i, f, 2) in xv:      # v1.52.0: metade direita
                        yc2 = D - 70
                        _tubo(p, "tras", [(xt, yt - 8, zt_), (xt, yt + 6, zt_), (xt, yc2, zc_), (xv[(i, f, 2)] + 5, yc2, zc_),
                                          (xv[(i, f, 2)] + 5, D - 62 + 2, zc_)], D_f, C_FORCA)
                        continue
                    _tubo(p, "tras", [(xt, yt - 8, zt_), (xt, yt + 6, zt_), (xt, yc_, zc_), (xv[(i, f)] + 5, yc_, zc_),
                                      (xv[(i, f)] + 5, y_vb + 40, zc_)], D_f, C_FORCA)
                xt, yt, zt_ = pts["PE"]
                x_pe = x0 + PERFIL / 2 + 150
                _tubo_va(p, "tras", [(xt, yt - 8, zt_), (xt, yt + 25, zt_), (x_pe, D - 70, zt_ - 20), (x_pe, D - 70, BASE + 112),
                                     (x_pe, y_pe - 2, BASE + 112)], max(8.0, D_f * 0.7))
                pe_pts.append(tag)
                sig_pts.append((i, pts["SIG"], x_s))
                i_mod += 1
                continue
            if so_geral:                                         # sem MCCB por módulo: derivação direta da barra (cotação CoePower)
                bd = dict(inf=[(xd + Ld * (0.2 + 0.3 * k_), Y_BARRA_DISJ - 50, zbar[fases[k_]] - 10) for k_ in range(3)])
            else:
                bd = _disjuntor(p, xd, Y_BARRA_DISJ, zd, Ld, Ad, Pd, tag)
                for kf, f in enumerate(fases[:3]):               # ligação barra → disjuntor (cabo flexível curto)
                    xq, yq, zq = bd["sup"][kf]
                    _tubo(p, "frente", [(xq, yq, zq), (xq, yq, zbar[f] - 5)], 12, "#b87333", arred=False)
            # módulo
            zm = zs[j]
            ender = dips[(im % n_por)] if dips and (im % n_por) < len(dips) else ""
            pts = _modulo(p, xm, zm, ped, md, PA.tag_modulo(pn, im), ender, im // n_por, faltam, y_pl)
            # cabos de força: borne inferior do disjuntor → passa-cabo na placa → canaleta de força → borne traseiro do módulo
            for kf, f in enumerate(fases[:3]):
                xq, yq, zq = bd["inf"][kf]
                xt, yt, zt_ = pts[f]
                xc = x_f + 18 + kf * 22
                rota = [(xq, yq, zq), (xq, yq, zq - 40), (xq, Y_BARRA_DISJ + 40, zq - 70), (xc, y_can + 25, zq - 90),
                        (xc, y_can + 25, zt_ + 40), (xc, yt + 30, zt_ + 40), (xt, yt + 30, zt_), (xt, yt - 8, zt_)]
                _tubo(p, "tras", rota, D_f, C_FORCA)
            xt, yt, zt_ = pts["PE"]                              # PE do módulo → barra PE (verde-amarelo)
            _tubo_va(p, "tras", [(xt, yt - 8, zt_), (xt, yt + 25, zt_), (x_f + 60, y_can + 25, zt_ - 20),
                                 (x_f + 60, y_can + 25, BASE + 120), (x_f + 60, y_pe + 5, BASE + 112)], max(8.0, D_f * 0.7))
            pe_pts.append(tag)
            sig_pts.append((i, pts["SIG"], x_s))
            i_mod += 1
        _cx(p, "frente", xa + 10, Y_BARRA_DISJ - 40, zA1 + 30, xb - xa - 20, 40, 40, C_CANAL)          # canaleta horizontal (comando)
    # ---------- sinal: TC em série e RS485 em cadeia, módulo a módulo (canaleta de SINAL), saindo dos bornes -X1/-X2 da entrada
    y_s = D - 30 if vert else D - 105
    z_tr = BASE + 200
    if sig_pts:
        x_ent = xs[1] - 120 if cols[0]["tipo"] == "entrada" else sig_pts[0][2] + 40
        z_x1 = H - 60 - zona_geral + 60 if zona_geral else BASE + 600
        _tubo(p, "tras", [(x_ent, y_s, z_x1), (x_ent, y_s, z_tr), (sig_pts[-1][2] + 40, y_s, z_tr)], 9, C_SINAL)
        for (ic, (xg, yg, zg), x_s) in sig_pts:
            _tubo(p, "tras", [(x_s + 40, y_s, z_tr), (x_s + 40, y_s, zg - 10), (xg, yg + 10, zg - 10), (xg, yg - 4, zg)], 8, C_SINAL)
            _tubo(p, "tras", [(x_s + 30, y_s - 14, z_tr + 20), (x_s + 30, y_s - 14, zg - 24), (xg - 20, yg + 4, zg - 24),
                              (xg - 20, yg - 4, zg - 16)], 6, C_485)
    # ---------- verificações do arranjo
    _verificacoes(ver, ped, pn, md, cols, xs, y_pl, D, W, H, D_f, c_rec, c_man, zrs, z_top_mod, mt, vert=vert, z_ini=z_ini,
                  z_geral0=z_geral0)
    terra = [pc["nome"] for pc in p if pc.get("t") == "terra"]
    ver.append(["Aterramento", f"PE de cada módulo direto à barra PE ({len(pe_pts)} módulos), estrutura, portas (cordoalha) e placas",
                f"{len(terra) + len(pe_pts)} ligações", "todas as massas (NBR IEC 61439-1 8.4.3, NBR 5410 6.4)",
                CK.texto(CK.check(len(pe_pts) == n, 60))])
    furos_ = [f_ for f_ in p if f_.get("t") == "furo_porta"]
    p = [f_ for f_ in p if f_.get("t") != "furo_porta"]         # só para as portas abertas (não é peça do modelo)
    return dict(H=H, W=W, D=D, base=BASE, pecas=p, faltam=faltam, verificacoes=ver, colunas=cols, xs=xs, terra=terra,
                y_placa=y_pl, md=md, n=n, fases=fases, z_ini=z_ini, gap=gap, vertical=vert,
                furos_porta=[dict(f_, col=next((k for k in range(len(cols)) if xs[k] <= f_["x0"] < xs[k + 1]), 0))
                             for f_ in furos_])


def _manopla(p, xc, zc, tag, y_disj=Y_BARRA_DISJ - 160.0):
    """v1.50.0 – manopla rotativa EXTERNA do disjuntor geral na porta (padrão de mercado para MCCB com manopla prolongada):
    espelho quadrado amarelo com moldura preta, aro preto, base e alavanca vermelhas tipo pistola (posição I/ON = vertical),
    tampa central, aba de cadeado e marcas O/I; por dentro, o eixo prolongado até o disjuntor."""
    _cx(p, "frente", xc - 7, 0, zc - 7, 14, y_disj, 14, "#9aa0a6")                       # eixo prolongado porta → disjuntor
    _cx(p, "porta_f", xc - 66, -21, zc - 66, 132, 3, 132, "#1f1f1f")                     # moldura preta
    _cx(p, "porta_f", xc - 60, -25, zc - 60, 120, 4, 120, "#f2c200")                     # espelho amarelo
    _cx(p, "porta_f", xc - 3, -26, zc + 48, 6, 1.5, 10, "#1f1f1f")                       # marca I (ON) em cima
    _cx(p, "porta_f", xc - 52, -26, zc - 5, 10, 1.5, 10, "#1f1f1f")                      # marca O (OFF) à esquerda
    _cl(p, "porta_f", xc, -25, zc, 96, 5, "#2b2b2b", eixo="y")                          # aro preto
    _cl(p, "porta_f", xc, -30, zc, 64, 10, "#b71c1c", eixo="y")                         # base vermelha
    _cx(p, "porta_f", xc - 13, -52, zc - 22, 26, 22, 82, "#d32f2f")                      # alavanca (pega)
    _cl(p, "porta_f", xc, -30, zc + 60, 26, 22, "#d32f2f", eixo="y")                    # ponta arredondada
    _cl(p, "porta_f", xc, -52, zc, 22, 4, "#7f0000", eixo="y")                          # tampa central
    _cx(p, "porta_f", xc - 16, -36, zc - 80, 32, 11, 26, "#8d949a")                      # aba de cadeado
    _cx(p, "porta_f", xc - 5, -37, zc - 72, 10, 1.5, 10, "#1f1f1f")                      # furo do cadeado
    p.append(dict(t="rotulo", g="porta_f", x=xc, y=-70, z=zc - 105, txt=tag))


def _geral_gab(p, ped, pn, c, i, x0, Lc, xa, xb, H, zbar, zona_geral, faltam, D, z_mod_top, z0_=None, vert=False):
    """v1.45.0 – topo de cada gabinete (padrão CoePower): disjuntor geral MCCB com manopla rotativa na porta, ligado por barras
    ao barramento logo abaixo; alimentador do cliente por cima (ou subindo pela traseira), TC auxiliares no alimentador;
    trilho com DPS, fusíveis de comando e bornes -X1 (TC) / -X2 (RS485, 24 V, contatos); porta de cima lisa com IHM 7",
    manopla e sinaleiros."""
    g = c.get("geral_dados") or {}
    z0 = H - 60 - zona_geral if z0_ is None else z0_                 # base da zona do geral (v1.49.5: embaixo no padrão vertical)
    xc = x0 + Lc / 2
    for zt_ in (z0 + 55, z0 + 270, z0 + 330):                       # v1.46.2: travessas de montagem (geral + trilhos DIN)
        _cx(p, "placa", xa, Y_BARRA_DISJ, zt_, xb - xa, 30, 40, C_GALV)
    gl = c.get("gerais") or [g]                                      # v1.52.0: 2 alimentadores no gabinete → 2 gerais lado a lado
    for i_g, g in enumerate(gl if c.get("geral") else []):
        L, A, P = float(g.get("L", 210)), float(g.get("A", 327)), 160.0
        xq, zq = (xa + 30) if i_g == 0 else (x0 + Lc / 2 + 40), z0 + 25      # 2º geral na metade direita (barra direita)
        try:
            n_feed = int(str(g.get("tag", "-Q01"))[3:] or 1) - 1
        except ValueError:
            n_feed = i
        _disjuntor(p, xq, Y_BARRA_DISJ, zq, L, A, P, f"{g.get('tag', '-Q0')} {g.get('In', '')} A")
        _manopla(p, xq + L / 2, zq + A * 0.4 + 35, f"{g.get('tag', '-Q0')} GERAL")
        if "disjuntor geral: medidas orientativas (marca/modelo da montadora)" not in faltam:
            faltam.append("disjuntor geral: medidas orientativas (marca/modelo da montadora)")
        for k, (f, zz) in enumerate(list(zbar.items())[:3]):                                   # geral → barramento (barras)
            xx = xq + L * (0.2 + 0.3 * k)
            _cx(p, "frente", xx - 15, Y_BARRA_DISJ - 110, zz + 30, 30, 10, zq - zz - 30 + 5, C_BARRA)
        # alimentador do cliente até os bornes de cima do geral; TC auxiliares em volta de cada fase
        if g.get("tag") and (pn.get("protecao") or {}).get("gabinetes") is not None:
            ncab = int(pn["protecao"]["alimentacao"].get("n_por_fase", 1))
            Dc = _d_cabo(240)
            cima = getattr(ped, "entrada_cabos", "baixo") == "cima"
            tc = pn.get("tc") or {}
            for k in range(3):
                xf = xq + L * (0.2 + 0.3 * k)
                for j in range(ncab):
                    xx = xf + (j - (ncab - 1) / 2) * (Dc + 4) * 0.6
                    if cima:
                        rota = [(xx, Y_BARRA_DISJ - 80, H + 60), (xx, Y_BARRA_DISJ - 80, zq + A + 20)]
                    elif vert:                                    # v1.49.5: geral embaixo, cabos sobem do piso atrás da barra
                        yy_ = Y_BARRA_DISJ + 150 + (j % 2) * (Dc + 4)
                        rota = [(xx, yy_, BASE - 40), (xx, yy_, zq + A + 70), (xx, Y_BARRA_DISJ - 80, zq + A + 70),
                                (xx, Y_BARRA_DISJ - 80, zq + A + 20)]
                    else:                                                                     # sobe pela traseira
                        xr = xa + 15 + (k * ncab + j) * (Dc + 6)
                        rota = [(xr, D - 45, BASE - 40), (xr, D - 45, H - 90), (xx, Y_BARRA_DISJ - 80, H - 90),
                                (xx, Y_BARRA_DISJ - 80, zq + A + 20)]
                    _tubo(p, "frente", rota, Dc, C_FORCA)
                if tc.get("auxiliar"):
                    z_tc = H - 110 if cima else BASE + 260
                    y_tc = Y_BARRA_DISJ - 80 if cima else (Y_BARRA_DISJ + 190 if vert else D - 45)
                    x_tc = xf if (cima or vert) else xa + 15 + (k * ncab + (ncab - 1) / 2) * (Dc + 6)
                    _cx(p, "frente" if cima else "tras", x_tc - 55, y_tc - 40, z_tc, 110, 80, 45, "#2b2b2b")
                    _rot(p, "frente" if cima else "tras", x_tc, y_tc - 50, z_tc - 30, f"-T{3 * (n_feed if len(gl) > 1 else i) + 4 + k}")
            p.append(dict(t="rotulo", g="frente", x=xq + L / 2, y=Y_BARRA_DISJ - 200, z=zq + A + 60 if cima else zq - 60,
                          txt=f"Alimentador {ncab} × {int(pn['protecao']['alimentacao'].get('secao_mm2', 240))} mm²/fase por {'CIMA' if cima else ('BAIXO' if vert else 'BAIXO (sobe atrás)')}"))
    # trilho de comando à direita do geral: DPS, fusíveis, bornes de TC e de comunicação
    xr0 = (xa + 30 + 230) if len(gl) == 1 else (x0 + Lc / 2 + 40 + float(gl[-1].get("L", 210)) + 10)
    larg_r = xb - 10 - xr0
    # v1.49.7 (auditoria C4): tags iguais às do esquema – DPS -F?1, retaguarda do DPS -F?4, fusíveis do comando -F?2
    cmd_ext = bool(getattr(ped, "comando_externo", False))      # v1.50.0 (REQ-ATV-025): sem comando externo, só bornes TC/RS485
    for kz, (zr, itens) in enumerate((((z0 + 230, [(f"-F{i + 1}1", 72, 90), (f"-F{i + 1}4", 54, 85), (f"-F{i + 1}2", 54, 85)]),)
                                      if cmd_ext else ()) + ((z0 + 80, None),)):
        _cx(p, "frente", xr0, Y_BARRA_DISJ - 8, zr + 25, larg_r, 8, 35, "#c0c4c8")
        if itens:
            xx = xr0 + 10
            for tg, l_, a_ in itens:
                _cx(p, "frente", xx, Y_BARRA_DISJ - 75, zr, l_, 75, a_, "#ffcc80" if l_ > 50 else "#f2f2f2")
                _rot(p, "frente", xx + l_ / 2, Y_BARRA_DISJ - 77, zr - 30, tg)
                xx += l_ + 14
        else:
            for k in range(min(20, int((larg_r - 20) // 8))):
                _cx(p, "frente", xr0 + 10 + k * 8, Y_BARRA_DISJ - 47, zr, 6.2, 47, 85, "#d9b300" if k < 8 else "#7d8a96")
            _rot(p, "frente", xr0 + larg_r / 2, Y_BARRA_DISJ - 50, zr - 35, f"-X{i + 1}.1 TC  -X{i + 1}.2 485/24V" if cmd_ext else f"-X1 TC  -X{i + 1}4 RS485/Modbus")
    _terra(p, "frente", xb - 40, Y_BARRA_DISJ - 4, z0 - 120, nome=f"placa do gabinete {i + 1}")
    # porta de cima: IHM 7", sinaleiros (a manopla já está acima)
    zi = max(z_mod_top + 180, z0 - 40)
    _cx(p, "porta_f", xc + 60, -24, zi, 200, 6, 130, "#20384e")
    _cx(p, "porta_f", xc + 72, -27, zi + 12, 176, 3, 100, "#3fa7d6")
    p.append(dict(t="rotulo", g="porta_f", x=xc + 160, y=-40, z=zi - 20, txt=f"-A{i + 1} IHM 7\""))
    if cmd_ext:
        for k, (tg, cor) in enumerate(((f"-H{i + 1}1", "#2e7d32"), (f"-H{i + 1}2", "#c62828"))):
            _cl(p, "porta_f", xc - 200 + 60 * k, -30, zi + 60, 22, 12, cor, eixo="y")
            p.append(dict(t="rotulo", g="porta_f", x=xc - 200 + 60 * k, y=-40, z=zi + 25, txt=tg))
        _cl(p, "porta_f", xc - 60, -28, zi + 60, 60, 8, "#f2c200", eixo="y")          # emergência (cogumelo vermelho, anel amarelo)
        _cl(p, "porta_f", xc - 60, -50, zi + 60, 40, 22, "#c62828", eixo="y")
        p.append(dict(t="rotulo", g="porta_f", x=xc - 60, y=-40, z=zi + 15, txt=f"-S{i + 1}0"))
    p.append(dict(t="rotulo", g="porta_f", x=xc, y=-40, z=H - 30, txt=f"GABINETE {c.get('gabinete', i + 1)}"))


def _entrada(p, ped, pn, x0, Lc, xa, xb, H, zbar, dg, faltam, ver, D):
    """Coluna de entrada: disjuntor geral (ACB) com manopla/frente na porta, cabos do cliente por baixo, TC auxiliares,
    DPS, comando e bornes de TC/RS485."""
    for zt_ in range(int(BASE + 160), int(H - 160), 260):          # v1.46.3: travessas de montagem (sem placa)
        _cx(p, "placa", xa, Y_BARRA_DISJ, zt_, xb - xa, 30, 40, C_GALV)
    L, A, P = float(dg.get("L", 280)), float(dg.get("A", 320)), 300.0
    xq = xa + 25
    zq = min(zbar.values()) - 140 - A
    xr0 = xq + L + 30                                                                            # faixa de comando (direita)
    _cx(p, "frente", xq, Y_BARRA_DISJ - P, zq, L, P, A, C_ACB)
    _cx(p, "frente", xq + 20, Y_BARRA_DISJ - P - 6, zq + 30, L - 40, 6, A - 60, "#3d4146")
    _cx(p, "frente", xq + L * 0.35, Y_BARRA_DISJ - P - 12, zq + A * 0.45, L * 0.3, 6, 40, "#e0e0e0")
    if "disjuntor geral -Q0: medidas orientativas (marca/modelo da montadora)" not in faltam:
        faltam.append("disjuntor geral -Q0: medidas orientativas (marca/modelo da montadora)")
    _rot(p, "frente", xq + L / 2, Y_BARRA_DISJ - P - 4, zq - 40, f"-Q0 {dg['In']} A {dg['tipo']}")
    _cx(p, "porta_f", xq - 20, -26, zq - 20, L + 40, 8, A + 40, "#3a3f44")                      # moldura (espelho) na porta
    for k, (f, zz) in enumerate(list(zbar.items())[:3]):                                        # ACB → barramento (barras)
        xx = xq + L * (0.2 + 0.3 * k)
        _cx(p, "frente", xx - 20, Y_BARRA_DISJ - 160, zq + A, 40, 10, zz - zq - A + 30, C_BARRA)
    # cabos do cliente por baixo: n por fase, até os bornes inferiores do ACB; TC auxiliares em volta de cada fase
    ncab = int(pn["protecao"]["alimentacao"].get("n_por_fase", 1))
    Dc = _d_cabo(240)
    _cx(p, "base", xa, 60, BASE - 3, xb - xa, D - 120, 3, "#9a9a9a")                           # placa de passagem
    tc = pn.get("tc") or {}
    for k in range(3):
        xf = xq + L * (0.2 + 0.3 * k)
        for j in range(ncab):
            xx = xf + (j - (ncab - 1) / 2) * (Dc + 4) * 0.55
            yy = Y_BARRA_DISJ - 150 + (j % 2) * (Dc + 4)
            _tubo(p, "frente", [(xx, yy, BASE - 40), (xx, yy, zq - 60), (xf, Y_BARRA_DISJ - 150, zq - 5)], Dc, C_FORCA)
        if tc.get("auxiliar"):                                                                   # TC auxiliar (núcleo partido)
            _cx(p, "frente", xf - 70, Y_BARRA_DISJ - 150 - 55, BASE + 520, 140, 110 + Dc, 70, "#2b2b2b")
            _rot(p, "frente", xf, Y_BARRA_DISJ - 210, BASE + 470, f"-T{4 + k} TC aux.")
    p.append(dict(t="rotulo", g="frente", x=x0 + Lc / 2, y=Y_BARRA_DISJ - 240, z=BASE + 330,
                  txt=f"Entrada {pn['protecao']['alimentacao']['cabos']} por BAIXO"))
    # comando e bornes: faixa da direita, separada dos cabos de força (canaleta vertical entre eles)
    _cx(p, "frente", xr0 - 25, Y_BARRA_DISJ - 60, BASE + 200, 20, 60, zq - BASE - 260, C_CANAL)
    larg_r = xb - 10 - xr0
    trilhos = ([(zq - 260, [("-F11", 72, 90), ("-F14", 54, 85)]), (zq - 480, [("-F12", 54, 85), ("-F13", 18, 85), ("-B11", 33, 67)])]
               if getattr(ped, "comando_externo", False) else [])          # v1.50.0 (REQ-ATV-025)
    for zr, itens in trilhos:
        _cx(p, "frente", xr0, Y_BARRA_DISJ - 8, zr + 25, larg_r, 8, 35, "#c0c4c8")              # trilho DIN
        xx = xr0 + 10
        for tg, l_, a_ in itens:
            _cx(p, "frente", xx, Y_BARRA_DISJ - 75, zr, l_, 75, a_, "#f2f2f2" if tg != "-F11" else "#ffcc80")
            _rot(p, "frente", xx + l_ / 2, Y_BARRA_DISJ - 77, zr - 35 - (20 if tg in ("-F14", "-F13") else 0), tg)
            xx += l_ + 14
    for kz, (zr, txt, n_, cor0) in enumerate(((zq - 700, "-X1 TC", 12, "#d9b300"), (zq - 900, "-X2 485/24V/K", 16, "#7d8a96"))):
        _cx(p, "frente", xr0, Y_BARRA_DISJ - 8, zr + 25, larg_r, 8, 35, "#c0c4c8")
        for k in range(min(n_, int((larg_r - 20) // 8))):                                       # bornes (TC: seccionáveis c/ curto)
            _cx(p, "frente", xr0 + 10 + k * 8, Y_BARRA_DISJ - 47, zr, 6.2, 47, 85, cor0 if k % 4 else "#2e7d32")
        _rot(p, "frente", xr0 + larg_r / 2, Y_BARRA_DISJ - 50, zr - 45, txt)
    _terra(p, "frente", xb - 40, Y_BARRA_DISJ - 4, BASE + 200, nome="placa de entrada")
    # porta: IHM central, multimedidor, sinaleiros
    xc = x0 + Lc / 2
    _cx(p, "porta_f", xc - 110, -24, zq - 330, 220, 6, 150, "#20384e")
    _cx(p, "porta_f", xc - 95, -27, zq - 315, 190, 3, 120, "#3fa7d6")
    p.append(dict(t="rotulo", g="porta_f", x=xc, y=-40, z=zq - 350, txt="-A1 IHM"))
    _cx(p, "porta_f", xc - 48, -24, zq - 520, 96, 6, 96, "#263238")
    p.append(dict(t="rotulo", g="porta_f", x=xc, y=-40, z=zq - 540, txt="-P1"))
    for k, (tg, cor) in enumerate((("-H1", "#2e7d32"), ("-H2", "#c62828")) if getattr(ped, "comando_externo", False) else ()):
        _cl(p, "porta_f", xc - 30 + 60 * k, -30, zq - 600, 22, 12, cor, eixo="y")
        p.append(dict(t="rotulo", g="porta_f", x=xc - 30 + 60 * k, y=-40, z=zq - 630, txt=tg))


def _verificacoes(ver, ped, pn, md, cols, xs, y_pl, D, W, H, D_f, c_rec, c_man, zrs, z_top_mod, mt, vert=False, z_ini=None,
                  z_geral0=None):
    w, d, h, wo = md["w"], md["d"], md["h"], md["wo"]

    def add(item, desc, valor, limite, ok, nivel=None):
        st = CK.check(ok, 60) if nivel is None else nivel
        ver.append([item, desc, valor, limite, CK.texto(st)])
    for i, c in enumerate(cols):
        if c["tipo"] != "modulos":
            continue
        Lc = c["largura"]
        livre = Lc - PERFIL - 8
        add("Coluna – largura", f"coluna {i + 1}: vão livre entre montantes para o módulo com as orelhas", f"{livre:.0f} mm",
            f"≥ {wo:.0f} mm (orelhas) + 20", livre >= wo + 20)
        lat = (Lc - PERFIL - w) / 2
        if vert:
            add("Faixa lateral do barramento", f"coluna {i + 1}: espaço ao lado do módulo para o barramento vertical (um lado) e a "
                "canaleta de sinal (outro lado)", f"{lat:.0f} mm", "≥ 100 mm (barras 10 mm, afastamento ≥ 8 mm – IEC 61439-1 tab. 1)",
                lat >= 100)
        else:
            add("Canaletas laterais", f"coluna {i + 1}: espaço de cada lado do corpo do módulo (força / sinal)", f"{lat:.0f} mm",
                "≥ 100 mm (canaleta 80 mm)", lat >= 100)
        break
    add("Câmara fria (frente)", "porta → face dos montantes: alças do módulo + ar de entrada", f"{y_pl:.0f} mm",
        f"≥ alças {md['alca']:.0f} mm + 50", y_pl >= md["alca"] + 50)
    tras = D - (y_pl + CHAPA + d)
    rc = 6 * D_f
    add("Câmara quente (trás)", f"traseira do módulo → porta traseira: saída do ar + curvatura do cabo {c_rec:g} mm² (raio 6 × Ø {D_f:.0f})",
        f"{tras:.0f} mm", f"≥ {max(150, rc + 40):.0f} mm", tras >= max(150, rc + 40))
    if zrs:
        zmax = max(z_top_mod.values())
        folga = min(zrs) - 18 - (zmax + 80)
        add("Disjuntores × módulos", "folga entre a tampa cega sobre os módulos e a fileira de disjuntores (cabos descendo)",
            f"{folga:.0f} mm", "≥ 100 mm", folga >= 100)
    if vert:
        add("Separação força × sinal", "barramento vertical de um lado, TC/RS485 na canaleta do outro lado do módulo (> 400 mm)",
            "lados opostos", "boas práticas EMC (IEC 61000-5-2) / manual: longe dos cabos de sinal", True)
        add("Câmara traseira livre", "nenhum cabo atrás da saída de ar dos módulos: barramento na faixa lateral, ligação curta "
            "borne traseiro → barra", "livre", "manuais de fabricantes de filtro ativo em rack (canal traseiro livre)", True)
        if z_geral0 is not None and z_ini:
            folga_g = min(v for v in z_ini.values()) - (z_geral0 + 400)
            add("Geral × módulos", "folga entre o disjuntor geral (embaixo) e o módulo mais baixo", f"{folga_g:.0f} mm", "≥ 0 mm",
                folga_g >= 0)
    else:
        add("Separação força × sinal", "cabos de força na canaleta de um lado, TC/RS485 na canaleta do outro lado (> 300 mm)",
            "lados opostos", "boas práticas EMC (IEC 61000-5-2) / manual: longe dos cabos de sinal", True)
    add("Ar frio × quente", "tampas cegas em todos os vãos sem módulo entre os montantes: o ar quente não volta para a frente",
        "tampas cegas", "manual: dutos de ar livres, sem obstrução; furos da porta em frente ao módulo", True)
    term = pn.get("termica") or {}
    if term.get("area_livre_m2"):
        add("Portas perfuradas", f"área livre necessária {term['area_livre_m2']:.2f} m² ({term.get('vazao_coluna_m3h', 0):.0f} m³/h a 2 m/s)",
            f"{term.get('area_porta_m2', 0):.2f} m²", "≥ necessária", term.get("area_porta_m2", 0) >= term["area_livre_m2"])
    if c_man and c_rec != c_man:
        add("Cabo de força do módulo", f"{c_rec:g} mm² (manual {c_man:g} mm² + uma bitola: corrente de alta frequência)",
            f"{c_rec:g} mm²", f"≥ {c_man:g} mm² + 1 bitola", True)
    add("Peso nos trilhos", f"módulo ≈ {pn['modulo']['peso_kg']:.0f} kg" + (" (estimado – pedir o peso ao fabricante)"
                                                                            if pn["modulo"].get("peso_estimado") else ""),
        "trilhos + 4 × M6 frontais", "apoio lateral nos trilhos, não só nas orelhas", True,
        CK.ATENCAO if pn["modulo"].get("peso_estimado") else CK.APROVADO)
    add("Acesso", "frente: módulos, disjuntores e IHM; trás: bornes, canaletas e barra PE (portas com 90° livres)",
        "frente ≥ 1000 / trás ≥ 800 / acima ≥ 500 mm", "manutenção (NBR 5410 / NR-10)", True)


# ----------------------------------------------------------------------------------------------- folhas A3
def _topo(c, m, x0, y0, w, h, mm):
    """Vista de topo: corpo, colunas, placa frontal, módulos, portas com abertura e o caminho do ar."""
    W, D = m["W"], m["D"]
    Lmax = max(cc["largura"] for cc in m["colunas"])
    tot_y = D + 2 * Lmax
    esc = min(w / (W * 1.25), h / (tot_y * 1.1))
    ox = x0 + (w - W * esc) / 2
    oy = y0 + (h - tot_y * esc) / 2 + Lmax * esc

    def X(v):
        return ox + v * esc

    def Y(v):                                        # frente (y = 0) embaixo no papel
        return oy + (D - v) * esc
    c.setLineWidth(1.2)
    c.rect(X(0), Y(D), W * esc, D * esc)
    md = m["md"]
    for i, cc in enumerate(m["colunas"]):
        xa = m["xs"][i]
        c.setLineWidth(0.5)
        if i:
            c.line(X(xa), Y(0), X(xa), Y(D))
        if cc["tipo"] == "modulos":
            xm = xa + (cc["largura"] - md["w"]) / 2
            c.setFillColor("#8d939a")
            for xx in (xm - 38, xm + md["w"] + 8):                  # montantes perfurados frente e trás
                for yy in (m["y_placa"], m["y_placa"] + 2 + md["d"] - 20):
                    c.rect(X(xx), Y(yy + 30), 30 * esc, 30 * esc, fill=1, stroke=0)
            c.setFillColor("#d5dade")
            c.rect(X(xm), Y(m["y_placa"] + 2 + md["d"]), md["w"] * esc, md["d"] * esc, fill=1)
            c.setFillColor("#1565c0")
            for k in range(3):                                         # ar frio entrando
                xx = X(xm + md["w"] * (0.25 + 0.25 * k))
                c.line(xx, Y(-Lmax * 0.35), xx, Y(m["y_placa"] - 10))
                c.line(xx, Y(m["y_placa"] - 10), xx - 3, Y(m["y_placa"] - 10) - 6)
                c.line(xx, Y(m["y_placa"] - 10), xx + 3, Y(m["y_placa"] - 10) - 6)
            c.setStrokeColor("#c62828")
            for k in range(3):                                         # ar quente saindo
                xx = X(xm + md["w"] * (0.25 + 0.25 * k))
                c.line(xx, Y(m["y_placa"] + md["d"] + 10), xx, Y(D + Lmax * 0.35))
                c.line(xx, Y(D + Lmax * 0.35), xx - 3, Y(D + Lmax * 0.35) + 6)
                c.line(xx, Y(D + Lmax * 0.35), xx + 3, Y(D + Lmax * 0.35) + 6)
            c.setStrokeColor("black")
        c.setFillColor("black")
    c.setDash(3, 2)
    c.setLineWidth(0.6)
    for i, cc in enumerate(m["colunas"]):
        xa, Lc = m["xs"][i], cc["largura"]
        esq = (i % 2 == 0)
        xh = xa if esq else xa + Lc
        for lado in ("f", "t"):
            yb = 0 if lado == "f" else D
            r = Lc * esc
            # frente fica embaixo no papel (porta abre para baixo); trás em cima
            if lado == "f":                      # frente em cima no papel: a porta abre para cima
                ini = 0 if esq else 90
            else:
                ini = 270 if esq else 180
            c.arc(X(xh) - r, Y(yb) - r, X(xh) + r, Y(yb) + r, startAng=ini, extent=90)
    c.setDash()
    c.setFont("Helvetica", 9)
    c.drawCentredString(X(W / 2), Y(-Lmax) - 14, "FRENTE – portas perfuradas (entrada do ar frio)")
    c.drawCentredString(X(W / 2), Y(D + Lmax) + 6, "TRÁS – portas perfuradas (saída do ar quente)")
    c.setFont("Helvetica", 8)
    c.drawString(X(0), Y(-Lmax) - 30, f"Rack sem placa: montantes perfurados a {m['y_placa']:.0f} mm da porta, módulos nos trilhos, tampas cegas nos vãos. "
                                     "Não encostar a traseira na parede: deixar ≥ 800 mm atrás, ≥ 1000 mm na frente e ≥ 500 mm acima (ar e retirada de módulo).")


def _detalhe(c, m, ped, pn, x0, y0, w, h, mm):
    """Folha de detalhe: fixação do módulo nos montantes, corte lateral com o caminho do ar e tabela dos módulos."""
    md = m["md"]
    rx, rz = md["recorte"]
    fx, fz = md["furos"]
    # (a) recorte na placa – escala 1:4
    e = mm / 4
    ax, ay = x0 + 20 * mm, y0 + h - 95 * mm
    c.setLineWidth(0.4)
    xc, yc = ax + rx * e / 2, ay + 10 * mm + rz * e / 2
    c.setFillColor("#c9cdd1")                                             # montantes perfurados (esquerdo / direito)
    for sx in (-1, 1):
        c.rect(xc + sx * fx * e / 2 - 15 * e, ay - 10 * mm, 30 * e, (rz + 160) * e, fill=1, stroke=1)
    c.setFillColor("black")
    for sx in (-1, 1):
        for sz in (-1, 1):
            c.rect(xc + sx * fx * e / 2 - 9 * e / 2, yc + sz * fz * e / 2 - 9 * e / 2, 9 * e, 9 * e, fill=1)
    c.setDash(2, 2)
    c.rect(xc - md["wo"] * e / 2, yc - md["h"] * e / 2, md["wo"] * e, md["h"] * e)
    c.setDash()
    c.setFont("Helvetica", 7)
    c.drawCentredString(xc, ay + 10 * mm + rz * e + 3 * mm, f"vão entre montantes ≥ {md['wo'] + 20:.0f} mm")
    c.drawCentredString(xc, yc - fz * e / 2 - 6 * mm, f"furos {fx:.0f} × {fz:.0f} mm – porca gaiola M6 no montante (quadrado 9 × 9)")
    c.drawCentredString(xc, ay - 7 * mm, f"tracejado: orelhas do módulo {md['wo']:.0f} × {md['h']:.0f} mm")
    c.setFont("Helvetica-Bold", 10)
    c.drawString(ax - 20 * mm, ay - 10 * mm + (rz + 160) * e + 3 * mm, "A – Fixação do módulo nos montantes perfurados – esc. 1:4")
    # (b) corte lateral de uma coluna – escala ~1:10
    D, H = m["D"], m["H"]
    e2 = min((w * 0.42) / (D + 300), (h * 0.80) / H)
    bx, by = x0 + w * 0.52, y0 + 18 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(bx, by + H * e2 + 6 * mm, "B – Corte lateral de uma coluna de módulos: ar, apoio e cabos")
    c.setLineWidth(1)
    c.rect(bx, by, D * e2, H * e2)
    c.setFillColor("#1e1e1e"); c.rect(bx, by, D * e2, BASE * e2, fill=1); c.setFillColor("black")
    y_pl = m["y_placa"]
    c.setStrokeColor("#8d939a"); c.setLineWidth(2)                       # montante da frente (sem placa)
    c.line(bx + y_pl * e2, by + (BASE + 30) * e2, bx + y_pl * e2, by + (H - 60) * e2)
    c.setStrokeColor("black"); c.setLineWidth(0.6)
    cc = next((k for k in m["colunas"] if k["tipo"] == "modulos"), None)
    k = len(cc["modulos"]) if cc else 1
    ic = m["colunas"].index(cc) if cc else 0
    zs = [m.get("z_ini", {}).get(ic, BASE + 200) + 20 + j * (md["h"] + m.get("gap", 50)) for j in range(k)]
    for zz in zs:
        c.setFillColor("#d5dade")
        c.rect(bx + (y_pl + 2) * e2, by + zz * e2, md["d"] * e2, md["h"] * e2, fill=1)
        c.setFillColor("#6f757b")
        c.rect(bx + (y_pl + 2) * e2, by + (zz + 10) * e2, md["d"] * e2, 3 * e2 + 0.5, fill=1, stroke=0)     # trilho
        c.setFillColor("#2b2b2b")
        c.rect(bx + (y_pl + 2 + md["d"]) * e2, by + (zz + md["h"] - 75) * e2, 38 * e2, 55 * e2, fill=1)
        c.setStrokeColor("#1565c0"); c.setLineWidth(1.2)
        c.line(bx - 10 * mm, by + (zz + md["h"] * 0.35) * e2, bx + (y_pl - 5) * e2, by + (zz + md["h"] * 0.35) * e2)
        c.setStrokeColor("#c62828")
        c.line(bx + (y_pl + md["d"] + 50) * e2, by + (zz + md["h"] * 0.75) * e2, bx + D * e2 + 10 * mm, by + (zz + md["h"] * 0.75) * e2)
        c.setStrokeColor("black"); c.setLineWidth(0.6)
    zA1 = zs[-1] + md["h"] + 80
    c.setStrokeColor("#888888"); c.line(bx + y_pl * e2, by + zA1 * e2, bx + Y_BARRA_DISJ * e2, by + zA1 * e2)
    c.setStrokeColor("#8d939a"); c.setLineWidth(2)                       # travessas dos disjuntores
    for zz_ in (H - 60 - 150 - 90 - 161 + 25, H - 60 - 150 - 90 - 65):
        c.line(bx + Y_BARRA_DISJ * e2, by + zz_ * e2, bx + (Y_BARRA_DISJ + 30) * e2, by + zz_ * e2)
    c.setStrokeColor("black"); c.setLineWidth(0.6)
    c.setFillColor(C_DISJ)
    c.rect(bx + (Y_BARRA_DISJ - 90) * e2, by + (H - 60 - 150 - 90 - 161) * e2, 90 * e2, 161 * e2, fill=1)
    c.setFillColor(C_BARRA)
    for f in range(3):
        c.rect(bx + (Y_BARRA_DISJ - 95) * e2, by + (H - 190 + f * 40) * e2, 10 * e2 + 0.5, 30 * e2, fill=1, stroke=0)
    c.setFillColor("black")
    c.setFont("Helvetica", 6.5)
    lbl = [(y_pl / 2, -4, f"{y_pl:.0f}"), (y_pl + md["d"] / 2, -4, f"módulo {md['d']:.0f}"),
           ((y_pl + md["d"] + D) / 2, -4, f"{D - y_pl - md['d']:.0f}")]
    for yy, dz, t in lbl:
        c.drawCentredString(bx + yy * e2, by - 4 * mm, t)
    c.drawCentredString(bx + D * e2 / 2, by - 8 * mm, f"profundidade {D:.0f} mm (frente à esquerda)")
    c.setFillColor("#1565c0"); c.drawString(bx - 22 * mm, by + (zs[0] + md["h"] * 0.35) * e2 + 2, "ar frio")
    c.setFillColor("#c62828"); c.drawString(bx + D * e2 + 2 * mm, by + (zs[0] + md["h"] * 0.75) * e2 + 2, "ar quente")
    c.setFillColor("black")
    c.drawString(bx + (Y_BARRA_DISJ + 10) * e2, by + (H - 260) * e2, "disjuntores + barramento")
    c.drawString(bx + (y_pl + 10) * e2, by + (zA1 + 15) * e2, "tampa cega")
    # (c) texto de montagem + tabela dos módulos
    tx, ty = x0 + 20 * mm, y0 + h - 115 * mm
    mt = {}
    try:
        from . import painel_ativo as PA
        mt = PA.montagem_fab(ped)
    except Exception:
        pass
    linhas = [
        "C – Sequência de montagem do módulo",
        "1. Fixar os trilhos laterais (cantoneira 30 × 30) nos montantes perfurados da frente e de trás, no nível de cada módulo.",
        "2. Entrar com o módulo pela frente entre os montantes e apoiar nos trilhos (o peso não fica nas orelhas).",
        "3. Aparafusar as orelhas nos montantes: 4 × M6 em porca gaiola; cantoneiras laterais do módulo M4 × 8 nos trilhos.",
        "4. Atrás: cabos L1/L2/L3 e PE no borne traseiro" + (f" (aperto {', '.join(f'{a} {b} N·m' for a, b in (mt.get('torque_nm') or {}).items())})"
                                                         if mt.get("torque_nm") else "") + "; marcar os parafusos.",
        "5. Sinal: TC em série módulo a módulo (S1 → CT1…CT3 → CT1N…CT3N → próximo → S2), RS485 em cadeia, 24 V de UM módulo.",
        "6. Ajustar o endereço DIP de cada módulo pela tabela; tampa cega em todo vão sem módulo (reserva) entre os montantes.",
        "7. Antes de energizar: lista do item 'Antes de energizar' da ET; ensaio de tensão aplicada SEM os módulos ligados.",
    ]
    c.setFont("Helvetica-Bold", 9)
    c.drawString(tx, ty, linhas[0])
    c.setFont("Helvetica", 7.2)
    for k, t in enumerate(linhas[1:]):
        c.drawString(tx, ty - (5 + 4 * k) * mm, t[:135])
    ty2 = ty - 44 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(tx, ty2, "D – Tabela dos módulos (etiqueta na frente e atrás)")
    cab = ("Módulo", "Coluna", "Posição", "Disjuntor", "Endereço DIP", "Sistema")
    xcol = [tx + v * mm for v in (0, 22, 40, 62, 86, 114)]
    c.setFont("Helvetica-Bold", 7.2)
    for xx, t in zip(xcol, cab):
        c.drawString(xx, ty2 - 5 * mm, t)
    c.setFont("Helvetica", 7.2)
    dips = list(mt.get("enderecos_dip_400v") or [])
    esc = (pn.get("tc") or {}).get("n_por_sistema") or m["n"]
    r = 0
    for i, cc in enumerate(m["colunas"]):
        for j, im in enumerate(cc.get("modulos") or []):
            pos_ = im % esc
            vals = (PA.tag_modulo(pn, im), f"+C{i + 1}", f"{j + 1}ª de cima", "geral" if not pn["protecao"].get("por_modulo", True) else PA.tag_modulo(pn, im, "-Q"), dips[pos_] if pos_ < len(dips) else "a definir",
                    f"{im // esc + 1}")
            for xx, t in zip(xcol, vals):
                c.drawString(xx, ty2 - (9 + 3.6 * r) * mm, t)
            r += 1


ESCALA_RENDER = 2.0


def janelas_detalhe(m):
    """v1.48.0 – janelas de detalhe ampliado do 2D (1ª coluna): parte de cima (disjuntores, barramento, bornes) e parte de
    baixo (módulos no rack), na frente e atrás."""
    xa, Lc, W, H = m["xs"][0], m["colunas"][0]["largura"], m["W"], m["H"]
    zu = [pc["z"] for pc in m["pecas"] if pc.get("t") == "rotulo" and pc.get("g") == "frente" and str(pc.get("txt", "")).startswith("-U")]
    zs = (max(zu) + 260) if zu else H * 0.55
    zs = min(max(zs, H * 0.35), H * 0.8)
    m_ = 40
    jan = [dict(vista="frontal", janela=(xa - m_, xa + Lc + m_, zs - 120, H + 30),
                titulo="DETALHE A – FRENTE, PARTE SUPERIOR: disjuntores, barramento, alimentação e comando"),
           dict(vista="frontal", janela=(xa - m_, xa + Lc + m_, 0, zs + 40),
                titulo="DETALHE B – FRENTE, PARTE INFERIOR: módulos no rack, tampas cegas e endereços"),
           dict(vista="lateral", janela=(-m_, m["D"] + m_, zs - 120, H + 30),
                titulo="DETALHE C – CORTE LATERAL, PARTE SUPERIOR: profundidade de disjuntores, barramento e cabos (frente à esquerda)"),
           dict(vista="traseira", janela=(W - xa - Lc - m_, W - xa + m_, 0, zs + 40),
                titulo="DETALHE D – FUNDO, PARTE INFERIOR: cabos de força dos módulos, barra PE e entrada de cabos")]
    return jan


def gerar(ped, res, pn, pasta, cod, versao="", log=print):
    """7 folhas A3 (mesma sequência do banco + detalhe do módulo) + 2D cotado + DXF + PNGs. Devolve dict(pdf, pngs, d2, ...)."""
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from . import painel2d as P2
    from . import painel3d as P3
    m = modelo(ped, res, pn)
    os.makedirs(pasta, exist_ok=True)
    try:
        m["_2d"] = P2.gerar(m, pasta, cod, ped, versao, log=log, titulos={
            "frontal": "VISTA FRONTAL (sem porta) – rack: montantes, módulos, tampas cegas e disjuntores",
            "traseira": "VISTA TRASEIRA (sem porta) – bornes, canaletas, cabos e barra PE",
            "lateral": "VISTA LATERAL (corte) – frente à esquerda", "topo": "VISTA DE TOPO (sem teto)"},
            rotulos=True, detalhes=janelas_detalhe(m))
    except Exception as ex:
        log(f"   (2D de montagem não gerado: {type(ex).__name__}: {ex})")
    tit_ant = dict(P3.TITULOS)
    P3.TITULOS.update(TITULOS)
    esc_ant = (P3.ESCALA, P3.ESCALA_FONTE)
    P3.ESCALA, P3.ESCALA_FONTE = ESCALA_RENDER, ESCALA_RENDER * 1.25     # v1.48.0: renders 2× (3400 × 2500 px), tags maiores
    try:
        png = renders(m, os.path.join(pasta, "vistas"), cod)
    finally:
        P3.TITULOS.clear()
        P3.TITULOS.update(tit_ant)
        P3.ESCALA, P3.ESCALA_FONTE = esc_ant
    arq = os.path.join(pasta, f"Painel_3D_{cod}.pdf")
    W_, H_ = landscape(A3)
    c = canvas.Canvas(arq, pagesize=(W_, H_))
    c.setTitle(f"Painel {cod}")
    N = 7
    try:
        from .marca import LOGO
        logo = LOGO if os.path.exists(LOGO) else None
    except Exception:
        logo = None

    def moldura(folha, titulo):
        c.setLineWidth(0.4)
        c.rect(5 * mm, 5 * mm, W_ - 10 * mm, H_ - 10 * mm)
        c.setLineWidth(1.0)
        c.rect(10 * mm, 10 * mm, W_ - 20 * mm, H_ - 20 * mm)
        x0, y0, lw, lh = W_ - 200 * mm, 10 * mm, 190 * mm, 30 * mm
        c.setFillColor("white"); c.rect(x0, y0, lw, lh, fill=1); c.setFillColor("black")
        c.setFillColor(C_PLACA); c.rect(x0, y0 + lh - 7 * mm, lw, 7 * mm, fill=1, stroke=0); c.setFillColor("white")
        c.setFont("Helvetica-Bold", 10); c.drawString(x0 + 3 * mm, y0 + lh - 5.2 * mm, "ELECTRIC SERVICE – Plataforma FSEN")
        c.drawRightString(x0 + lw - 3 * mm, y0 + lh - 5.2 * mm, f"Folha {folha}/{N}")
        c.setFillColor("black")
        c.setFont("Helvetica-Bold", 9); c.drawString(x0 + 3 * mm, y0 + 16.5 * mm, titulo)
        c.setFont("Helvetica", 7.5)
        c.drawString(x0 + 3 * mm, y0 + 11.5 * mm, f"Projeto: {cod}    Cliente: {getattr(ped, 'cliente', '') or '-'}")
        c.drawString(x0 + 3 * mm, y0 + 7 * mm, f"Painel {m['W']:.0f} × {m['H']:.0f} × {m['D']:.0f} mm (L × A com base × P) – "
                                               f"{len(m['colunas'])} coluna(s) – RAL 7035, rack galvanizado")
        c.drawString(x0 + 3 * mm, y0 + 2.5 * mm, f"{m['n']} × {res['escolha']['modulo']['modelo']} – "
                     + ("medidas do desenho do fabricante" if res['escolha']['modulo'].get("desenho_rack") else "medidas da ficha do fabricante")
                     + f"    {versao}")
        if logo:
            try:
                c.drawImage(logo, x0 - 45 * mm, y0 + 2 * mm, width=40 * mm, height=14 * mm, preserveAspectRatio=True, mask="auto")
            except Exception:
                pass

    def imagens(vs, y_top, alt):
        n = len(vs)
        lw = (W_ - 30 * mm) / n
        for i, v in enumerate(vs):
            x = 15 * mm + i * lw
            c.drawImage(png[v], x, y_top - alt, width=lw - 6 * mm, height=alt - 10 * mm, preserveAspectRatio=True, anchor="c", mask="auto")
            c.setFont("Helvetica", 12)
            c.drawCentredString(x + (lw - 6 * mm) / 2, y_top - alt - 2 * mm, TITULOS[v])

    alt_full = H_ - 60 * mm
    pares = [(1, ("fechado_f", "fechado_t"), "PAINEL FECHADO – FRENTE E FUNDO (PORTAS PERFURADAS)"),
             (2, ("aberto_f", "aberto_t"), "PORTAS ABERTAS – FRENTE E FUNDO"),
             (4, ("estrutura_f", "estrutura_t"), "SEM CHAPAS – ESTRUTURA RACK, MONTANTES, TRILHOS E MÓDULOS"),
             (5, ("placa_f", "placa_t"), "RACK (MÓDULOS NOS TRILHOS E DISJUNTORES) E CÂMARA TRASEIRA (BORNES E CABOS)")]
    for folha, vs, tit in pares[:2]:
        imagens(vs, H_ - 15 * mm, alt_full)
        moldura(folha, tit); c.showPage()
    c.setFont("Helvetica-Bold", 16); c.drawString(20 * mm, H_ - 25 * mm, "Vista de topo – caminho do ar")
    _topo(c, m, 20 * mm, 45 * mm, W_ - 40 * mm, H_ - 80 * mm, mm)
    moldura(3, "VISTA DE TOPO – PORTAS E VENTILAÇÃO FRENTE → TRÁS"); c.showPage()
    for folha, vs, tit in pares[2:]:
        imagens(vs, H_ - 15 * mm, alt_full)
        moldura(folha, tit); c.showPage()
    imagens(("frontal", "lateral", "traseira"), H_ - 15 * mm, (H_ - 60 * mm) * 0.62)
    y = H_ - 15 * mm - (H_ - 60 * mm) * 0.62 - 10 * mm
    c.setFont("Helvetica-Bold", 10); c.drawString(15 * mm, y, "Verificações do arranjo físico (Check)"); y -= 5 * mm
    cols_x = (15, 50, 205, 245, 290)
    c.setFont("Helvetica-Bold", 7.5)
    for x, hh in zip(cols_x, ("Item", "Verificação", "Valor", "Limite", "Check")):
        c.drawString(x * mm, y, hh)
    y -= 4 * mm
    for v in m["verificacoes"]:
        for x, t in zip(cols_x, v):
            if x == 290:
                st = CK.de_texto(t)
                c.setFillColor(CK.COR.get(st, "black")); c.setFont("Helvetica-Bold", 7.5)
            else:
                c.setFont("Helvetica", 7.5)
            c.drawString(x * mm, y, (str(t).replace("✔", "").replace("⚠", "").replace("✖", "").strip())[:110])
            c.setFillColor("black")
        y -= 3.8 * mm
    if m["faltam"]:
        c.setFillColor(C_VERM)
        c.drawString(15 * mm, y - 2 * mm, "A confirmar (vermelho translúcido ou medida orientativa): " + "; ".join(m["faltam"]))
        c.setFillColor("black")
    moldura(6, "VISTAS FRONTAL, LATERAL E TRASEIRA – VERIFICAÇÕES")
    c.showPage()
    _detalhe(c, m, ped, pn, 10 * mm, 45 * mm, W_ - 20 * mm, H_ - 60 * mm, mm)
    moldura(7, "DETALHE DE MONTAGEM DO MÓDULO – FIXAÇÃO NO RACK, APOIO, AR E ENDEREÇOS")
    c.save()
    log(f"   Painel 3D do filtro ativo: {arq} ({N} folhas" + (f"; a confirmar: {'; '.join(m['faltam'])}" if m["faltam"] else "") + ")")
    return dict(pdf=arq, pngs=list(png.values()), png=png, verificacoes=m["verificacoes"], faltam=m["faltam"], d2=m.get("_2d"), modelo=m)
