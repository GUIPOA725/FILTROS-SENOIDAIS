"""Modelo BIM da instalação no local – v1.56.1 (geometria construtiva, todos os tipos de filtro).

A partir do layout de `instalacao_local.calcular` monta a geometria que os desenhos 2D/3D usam (fonte única):
  • canaleta (existente + prolongamento novo) com paredes, fundo e tampas xadrez – tampas da rota retiradas na vista;
  • um leito por alimentador (longarinas + travessas a cada 0,3 m), curvas horizontais e verticais com raio ≥ 12 × Ø do cabo,
    suportes a cada `vao_suporte_m` e a `suporte_curva_m` de cada curva (na canaleta: perfilado na parede; aéreo: tirante + trapézio);
  • cabos unipolares em trifólio com o Ø real (painel3d._d_cabo) e o PE encostado;
  • eletroduto de aço dos TCs com curvas;
  • QGBT e painéis em colunas com portas; painel do filtro com IHM, manopla, faixa perfurada e porta traseira DUPLA;
    giro de 90° de cada porta no piso (zona de manutenção / abertura de porta);
  • vistas no estilo de catálogo/BIM: fundo branco, axonometria paralela, sala recortada (caixa de corte), arestas pretas
    e rótulos com linha de chamada; isométrica geral, detalhe da canaleta, planta superior e corredor com portas abertas;
  • opção B (saída do QGBT a confirmar): o mesmo modelo com o leito aéreo.
Dados que a planta não dá (ocupação da canaleta, colunas do QGBT, pé-direito, fixação na estrutura) são PREMISSA nos rótulos."""
from __future__ import annotations

import math

from . import instalacao_local as IL

COR = dict(chapa="#e8e7e1", porta="#efeee8", base="#3a3a3a", concreto="#c9c5bb", piso="#f3f2ee", parede="#f6f5f1",
           tampa="#9aa0a6", leito="#b4bac1", suporte="#8a9097", tirante="#6b7178", fase=("#2f2f2f", "#6b4a2b", "#8a8a8a"),
           pe="#2e8b57", tc="#2f6fd6", existente="#7b7b7b", filtro="#ddd7bf", ihm="#1c2833", manopla="#c0392b",
           giro_q="#f1c40f", giro_f="#27ae60", giro_t="#e74c3c", ar_f="#27ae60", ar_t="#e74c3c", jumper="#1e8449", tc_cabo="#1f4fbf")
LARG_LEITO = (0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60)     # larguras comerciais de leito (m)
ALT_LEITO = (0.05, 0.075, 0.10)                             # alturas comerciais da longarina (m)
H_LEITO = 0.075


# ------------------------------------------------------------------ utilidades geométricas
def _limpa(pts):
    """Tira pontos repetidos e colineares de uma polilinha 2D/3D."""
    out = []
    for p in pts:
        if out and math.dist(out[-1], p) < 1e-6:
            continue
        out.append(tuple(p))
    k = 1
    while 0 < k < len(out) - 1:
        a, b, c = out[k - 1], out[k], out[k + 1]
        u = [b[i] - a[i] for i in range(len(a))]
        v = [c[i] - b[i] for i in range(len(a))]
        nu, nv = math.sqrt(sum(x * x for x in u)), math.sqrt(sum(x * x for x in v))
        if nu > 1e-9 and nv > 1e-9 and sum(u[i] * v[i] for i in range(len(a))) / (nu * nv) > 1 - 1e-9:
            out.pop(k)
        else:
            k += 1
    return out


def _lat(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    return (-dy / n, dx / n) if n > 1e-9 else None


def offset_plano(pts, d, limpa=True):
    """Polilinha 2D ortogonal deslocada d à esquerda (cantos pela interseção das paralelas)."""
    pts = _limpa(pts) if limpa else [tuple(p) for p in pts]
    if len(pts) < 2:
        return pts
    lats = [_lat(a, b) for a, b in zip(pts[:-1], pts[1:])]
    out = []
    for i, p in enumerate(pts):
        li = lats[i - 1] if i > 0 else lats[0]
        lo = lats[i] if i < len(lats) else lats[-1]
        if abs(li[0] * lo[0] + li[1] * lo[1]) > 0.99:
            out.append((p[0] + d * lo[0], p[1] + d * lo[1]))
        else:
            out.append((p[0] + d * (li[0] + lo[0]), p[1] + d * (li[1] + lo[1])))
    return out


def concordancia(pts, r, n=8):
    """Arredonda os cantos de uma polilinha 3D (Bézier quadrática com raio ≈ r)."""
    pts = _limpa(pts)
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
        lab, lbc = math.dist(a, b), math.dist(b, c)
        re = min(r, 0.45 * lab, 0.45 * lbc)
        p1 = tuple(b[i] - (b[i] - a[i]) / lab * re for i in range(3))
        p2 = tuple(b[i] + (c[i] - b[i]) / lbc * re for i in range(3))
        for k in range(n + 1):
            t = k / n
            out.append(tuple((1 - t) ** 2 * p1[i] + 2 * (1 - t) * t * b[i] + t ** 2 * p2[i] for i in range(3)))
    out.append(pts[-1])
    return out


def _segs_h(pts):
    return [(a, b) for a, b in zip(pts[:-1], pts[1:]) if math.dist(a, b) > 1e-6]


def _caixa_seg(a, b, w, z0, z1, ext=0.0):
    """Caixa axis-aligned de largura w centrada no segmento a→b (horizontal), entre z0 e z1."""
    if abs(a[0] - b[0]) >= abs(a[1] - b[1]):
        return (min(a[0], b[0]) - ext, max(a[0], b[0]) + ext, a[1] - w / 2, a[1] + w / 2, z0, z1)
    return (a[0] - w / 2, a[0] + w / 2, min(a[1], b[1]) - ext, max(a[1], b[1]) + ext, z0, z1)


def _grupos(pts):
    """Agrupa vértices 3D consecutivos de mesmo (x, y): [(xy, [z...])] – trechos verticais viram um vértice em planta."""
    g = []
    for p in pts:
        xy = (float(p[0]), float(p[1]))
        if g and math.dist(g[-1][0], xy) < 1e-6:
            if abs(g[-1][1][-1] - p[2]) > 1e-6:
                g[-1][1].append(float(p[2]))
        else:
            g.append((xy, [float(p[2])]))
    # tira vértices em planta colineares sem trecho vertical
    k = 1
    while 0 < k < len(g) - 1:
        a, b, c = g[k - 1][0], g[k][0], g[k + 1][0]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-9 and len(g[k][1]) == 1 and abs(g[k][1][0] - g[k - 1][1][-1]) < 1e-9:
            g.pop(k)
        else:
            k += 1
    return g


def desloca_rota(pts, dl, zfun):
    """Rota 3D deslocada dl à esquerda em planta; zfun(z, extremo) dá a nova cota de cada vértice."""
    g = _grupos(pts)
    if len(g) < 2:
        return [tuple(p) for p in pts]
    xy = offset_plano([a for a, _ in g], dl, limpa=False)
    out = []
    for i, ((_, zs), p) in enumerate(zip(g, xy)):
        for j, z in enumerate(zs):
            ext = (i == 0 and j == 0) or (i == len(g) - 1 and j == len(zs) - 1)
            out.append((p[0], p[1], zfun(z, ext)))
    return out


def _box2(r):
    from shapely.geometry import box
    return box(*r)


def _dist_min(a, b):
    """Menor distância entre duas polilinhas 3D densificadas (aproximação)."""
    def dens(p, step=0.05):
        out = []
        for u, v in zip(p[:-1], p[1:]):
            n = max(int(math.dist(u, v) / step), 1)
            out += [tuple(u[i] + (v[i] - u[i]) * k / n for i in range(3)) for k in range(n)]
        return out + [p[-1]]
    A, B = dens(a), dens(b)
    return min(math.dist(p, q) for p in A[::2] for q in B[::2])


def _pos_suportes(pl, vao, d_curva):
    """Pontos de suporte num caminho em planta: a d_curva de cada curva/ponta e no máximo a cada vão (retos)."""
    out = []
    for a, b in _segs_h(pl):
        L_ = math.dist(a, b)
        ao_x = abs(a[0] - b[0]) >= abs(a[1] - b[1])
        if L_ < 2 * d_curva:
            ts = [0.5]
        else:
            n = max(math.ceil((L_ - 2 * d_curva) / vao - 1e-9), 1)
            ts = [(d_curva + k * (L_ - 2 * d_curva) / n) / L_ for k in range(n + 1)]
        out += [((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), ao_x) for t in ts]
    return out


# ------------------------------------------------------------------ geometria construtiva
def geometria(lay):
    """Dicionário com tudo o que os desenhos 2D/3D usam (fonte única)."""
    from .painel3d import _d_cabo
    eq, q, cfg = lay["eq"], lay["qgbt"], lay["cfg"]
    can = lay["can"] or {}
    cabos = eq.get("cabos") or []
    piso = lay["tipo_rota"] == "piso"
    prof = float(can.get("prof") or IL._v("prof_canaleta_m", "rota"))
    larg_c = float(can.get("largura") or 0.6)
    k_raio = float(IL._v("raio_curva_xD", "rota") or 12)
    d_curva = float(IL._v("suporte_curva_m", "rota") or 0.3)
    vao = IL._v("vao_suporte_m", "rota")
    feeders = []
    for k, r in enumerate(lay["rotas"]):
        cb = next((c for c in cabos if c.get("tag") == r["tag"]), cabos[k] if k < len(cabos) else {}) or {}
        sec = float(cb.get("secao") or 120)
        npar = int(cb.get("paralelos") or 1)
        pe = float(cb.get("pe") or sec / 2)
        D = _d_cabo(sec) / 1000
        Dpe = _d_cabo(pe) / 1000
        larg_util = 1.1 * (npar * 2 * D + (npar - 1) * D + (Dpe + D))   # v1.64.0: a MESMA conta do texto do pedido de instalação
        #                                                                 (trifólio ≈ 2 Ø; 1 Ø entre trifólios; PE ao lado; + 10 %)
        W = next((w for w in LARG_LEITO if w >= larg_util), LARG_LEITO[-1])
        H = next((h for h in ALT_LEITO if h >= 1.87 * D + 0.004), ALT_LEITO[-1])
        feeders.append(dict(tag=r["tag"], sec=sec, npar=npar, pe=pe, D=D, Dpe=Dpe, W=W, H=H, R=max(0.30, k_raio * D), rota=r,
                            texto=cb.get("texto", "")))
    gap = 0.03                                            # leitos lado a lado, conjunto centrado no eixo da rota
    tot = sum(f["W"] for f in feeders) + gap * (len(feeders) - 1)
    pos = -tot / 2
    for f in feeders:
        f["off"] = pos + f["W"] / 2
        pos += f["W"] + gap
    base = lay["rotas"][0]["pts"] if lay["rotas"] else []
    gb = _grupos(base) if base else []
    eixo = [a for a, _ in gb[1:-1]] if piso else [a for a, _ in gb[:-1]] if gb else []
    z_aereo = max((p[2] for p in base), default=3.0)
    z_leito = (-prof + 0.15) if piso else z_aereo
    if piso:
        larg_c = max(larg_c, tot + 0.10)
    for f in feeders:
        D = f["D"]
        offs = []
        x0 = f["off"] - f["W"] / 2 + 0.02 + D / 2
        for j in range(f["npar"]):
            xa = x0 + j * 3 * D
            offs += [(xa, D / 2, 0), (xa + D, D / 2, 1), (xa + D / 2, D / 2 + D * 0.866, 2)]
        f["pe_off"] = (x0 + (f["npar"] - 1) * 3 * D + 2 * D + f["Dpe"] / 2 - D / 2 + 0.005, z_leito + 0.004 + f["Dpe"] / 2)
        rp = f["rota"]["pts"]

        def zf(z, ext, dz):
            if ext:
                return z
            return (z_leito if piso else z) + 0.004 + dz
        f["cabos"] = [dict(fase=fa, D=D, pts=concordancia(desloca_rota(rp, dl, lambda z, e, dz=dz: zf(z, e, dz)), f["R"], 10))
                      for (dl, dz, fa) in offs]
        f["cabo_pe"] = dict(D=f["Dpe"], pts=concordancia(desloca_rota(rp, f["pe_off"][0], lambda z, e: zf(z, e, f["Dpe"] / 2)),
                                                         f["R"], 10))
        cl = desloca_rota(rp, f["off"], lambda z, e: z if e else (z_leito if piso else z))
        cl = cl[1:-1] if piso else cl[:-1]                # na canaleta: só o trecho horizontal; aéreo: do topo do QGBT à descida
        if not piso and len(cl) >= 2:                     # termina no piso, junto à base do painel
            cl[-1] = (cl[-1][0], cl[-1][1], 0.0)
        f["leito3d"] = _limpa(cl)
        f["leito"] = [a for a, _ in _grupos(cl)] if len(cl) >= 2 else []
    # eletroduto dos TCs
    tc = None
    rtc = lay.get("rota_tc")
    if rtc:
        d_tc = 0.0334                                      # eletroduto 1" (Ø ext. 33,4 mm)
        tcp = q.get("tc")
        if piso and eixo:                                  # pela canaleta, encostado na parede (lado livre)
            z_tc = -0.06 - d_tc / 2
            pl2 = offset_plano(_limpa([(tcp[0], tcp[1])] + eixo), larg_c / 2 - 0.05)
            pts = [(tcp[0], tcp[1], float(tcp[2]) if len(tcp) > 2 else 1.8), (pl2[0][0], pl2[0][1], 0.2)] \
                + [(x, y, z_tc) for x, y in pl2] + [(pl2[-1][0], pl2[-1][1], 0.25)]
        elif not piso and gb and len(gb) >= 3:             # aéreo: no mesmo trapézio, ao lado dos leitos, e desce junto
            z_tc = z_leito + 0.004 + d_tc / 2
            ref_a = [a_ for a_, _ in gb[:-1]]
            pl2 = offset_plano(_limpa([(tcp[0], tcp[1])] + ref_a[1:]), -(tot / 2 + 0.07))
            E_ = gb[-1][0]
            pts = [(tcp[0], tcp[1], float(tcp[2]) if len(tcp) > 2 else 1.8), (tcp[0], tcp[1], z_tc)] \
                + [(x, y, z_tc) for x, y in pl2[1:]] + [(pl2[-1][0], pl2[-1][1], 0.3), (E_[0] + 0.15, E_[1] + 0.15, 0.3)]
        else:
            pts = [tuple(p) for p in rtc["pts"]]
            z_tc = max(p[2] for p in pts)
        pts = concordancia(pts, 0.15)
        dmin = min((_dist_min(pts, c["pts"]) - c["D"] / 2 - d_tc / 2 for f in feeders for c in f["cabos"]), default=None)
        tc = dict(pts=pts, d=d_tc, dmin=dmin, z=z_tc, L=rtc["L"])
    # trechos de canaleta
    trechos = []
    if piso and eixo:
        from shapely.geometry import LineString
        ex = LineString(can["eixo"]).buffer(larg_c / 2 + 0.01, cap_style=2) if can.get("eixo") else None
        qb = _box2(q["ret"]).buffer(0.01)
        for a, b in _segs_h(_limpa(eixo)):
            ls = LineString([a, b])
            if ex is not None and ex.contains(ls):
                tipo = "existente"
            elif qb.intersects(ls) and qb.intersection(ls).length > 0.5 * ls.length:
                tipo = "sob_qgbt"
            else:
                tipo = "nova"
            trechos.append(dict(a=a, b=b, tipo=tipo))
        if can.get("eixo"):
            for a, b in _segs_h(_limpa([tuple(p) for p in can["eixo"]])):
                trechos.append(dict(a=a, b=b, tipo="existente_fundo"))
    # suportes: a d_curva das curvas e no máximo a cada vão
    ref = _limpa(eixo) if piso else (offset_plano(feeders[0]["leito"], -feeders[0]["off"]) if feeders and feeders[0]["leito"] else [])
    suportes = _pos_suportes(ref, vao, d_curva) if ref else []
    # colunas e portas do QGBT e dos existentes
    colunas = []
    for o in [dict(q, id=q.get("id", "QGBT"), frente=q.get("frente", "+x"), _q=True)] + [dict(x) for x in lay["obst"]]:
        x0, y0, x1, y1 = o["ret"]
        fr = o.get("frente") or ("+x" if (x1 - x0) < (y1 - y0) else "+y")
        comp = (y1 - y0) if fr in ("+x", "-x") else (x1 - x0)
        armario = o.get("_q") or "ainel" in str(o.get("id", "")) or "uadro" in str(o.get("id", ""))
        n = max(int(round(comp / IL._v("porta_qgbt_m"))), 1) if armario else 1
        colunas.append(dict(id=o.get("id", ""), ret=o["ret"], h=float(o.get("h", 2.2)), frente=fr, n=n, armario=armario,
                            cor=o.get("cor", COR["chapa"]), q=bool(o.get("_q"))))
    # região da caixa de corte: QGBT + painel com zonas + rotas + TCs, com margem
    xs, ys = list(q["ret"][0::2]), list(q["ret"][1::2])
    for gg in (lay["pegada"], lay["zona_frente"], lay["zona_tras"]):
        b = gg.bounds
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
    for f in feeders:
        xs += [p[0] for p in f["leito3d"]]; ys += [p[1] for p in f["leito3d"]]
    if tc:
        xs += [p[0] for p in tc["pts"]]; ys += [p[1] for p in tc["pts"]]
    m = 0.7
    regiao = (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)
    teto = float(cfg.get("pe_direito_m") or IL._v("pe_direito_m", "rota") or 4.0)
    return dict(feeders=feeders, tc=tc, trechos=trechos, suportes=suportes, colunas=colunas, z_leito=z_leito, prof=prof,
                larg_c=larg_c, piso=piso, eixo=eixo, tot=tot, regiao=regiao, teto=teto, d_curva=d_curva, vao=vao)


# ------------------------------------------------------------------ malhas
def malha_leito(cl, W, H, R, passo=0.3):
    """Leito em escada ao longo de uma polilinha 3D: 2 longarinas (chapa) + travessas a cada `passo`; curvas com raio R."""
    import numpy as np
    import pyvista as pv
    pts = concordancia(cl, R, 10)
    P = [np.array(pts[0], float)]
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(int(np.linalg.norm(b - a) / 0.04), 1)
        P += [a + (b - a) * k / n for k in range(1, n + 1)]
    P = np.array(P)
    if len(P) < 2:
        return None, []
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    Z = np.array([0.0, 0.0, 1.0])
    lat, last = [], None
    for t in T:
        th = np.array([t[0], t[1], 0.0])
        if np.linalg.norm(th) > 0.3:
            last = np.cross(Z, th) / np.linalg.norm(np.cross(Z, th))
        lat.append(last)
    i0 = next((i for i, l_ in enumerate(lat) if l_ is not None), None)
    if i0 is None:
        lat = [np.array([1.0, 0, 0])] * len(lat)
    else:
        lat = [lat[i0] if l_ is None else l_ for l_ in lat]
    L = np.array(lat)
    N = np.cross(T, L)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    partes = []
    for s in (-1, 1):                                      # longarinas: faixa entre base e topo
        bse = P + s * L * W / 2
        top = bse + N * H
        v = np.empty((2 * len(P), 3))
        v[0::2], v[1::2] = bse, top
        f = []
        for i in range(len(P) - 1):
            f += [4, 2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]
        partes.append(pv.PolyData(v, np.array(f)))
        lip = bse + N * 0.004 - s * L * 0.012              # aba inferior da longarina
        v2 = np.empty((2 * len(P), 3))
        v2[0::2], v2[1::2] = bse, lip
        partes.append(pv.PolyData(v2, np.array(f)))
    s_acum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    emendas = []
    for sk in np.arange(0.06, s_acum[-1], passo):
        i = int(np.searchsorted(s_acum, sk))
        i = min(i, len(P) - 1)
        c = pv.Cube(center=(0, 0, 0), x_length=0.028, y_length=W, z_length=0.012)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2] = T[i], L[i], N[i]
        M[:3, 3] = P[i] + N[i] * 0.01
        partes.append(c.transform(M, inplace=False))
    for sk in np.arange(3.0, s_acum[-1], 3.0):            # emendas a cada barra de 3 m – jumper de equipotencialização
        i = min(int(np.searchsorted(s_acum, sk)), len(P) - 1)
        emendas.append(tuple(P[i] + L[i] * (W / 2 + 0.01) + N[i] * H / 2))
    return pv.merge(partes), emendas


def _extruda_topo(poly, z):
    """Face superior (z) de um polígono shapely com furos – triangulação."""
    import numpy as np
    import pyvista as pv
    from shapely.ops import triangulate
    pol = poly.segmentize(0.25) if hasattr(poly, "segmentize") else poly
    tris = [t for t in triangulate(pol) if pol.buffer(1e-6).contains(t.centroid)]
    if not tris:
        return None
    verts, faces = [], []
    for t in tris:
        cs = list(t.exterior.coords)[:3]
        i = len(verts)
        verts += [(x, y, z) for x, y in cs]
        faces += [3, i, i + 1, i + 2]
    return pv.PolyData(np.array(verts), np.array(faces))


def _clip_seg(a, b, reg):
    from shapely.geometry import LineString
    ls = LineString([a, b]).intersection(_box2(reg))
    if ls.is_empty or ls.geom_type != "LineString" or ls.length < 1e-3:
        return None
    c = list(ls.coords)
    return c[0], c[-1]


def _clip_ret(r, reg):
    x0, y0, x1, y1 = max(r[0], reg[0]), max(r[1], reg[1]), min(r[2], reg[2]), min(r[3], reg[3])
    return (x0, y0, x1, y1) if x1 - x0 > 0.02 and y1 - y0 > 0.02 else None


def arcos_portas(lay, g):
    """(cx, cy, raio, ângulo inicial, final, cor) do giro de 90° de cada porta: colunas do QGBT/armários, frente e traseira do filtro."""
    out = []
    for c in g["colunas"]:
        if not c["armario"]:
            continue
        x0, y0, x1, y1 = c["ret"]
        fr, n = c["frente"], c["n"]
        if fr in ("+x", "-x"):
            w = (y1 - y0) / n
            xf = x1 if fr == "+x" else x0
            for k in range(n):
                a0, a1 = (0, math.pi / 2) if fr == "+x" else (math.pi / 2, math.pi)
                out.append((xf, y0 + k * w, w, a0, a1, COR["giro_q"]))
        else:
            w = (x1 - x0) / n
            yf = y1 if fr == "+y" else y0
            for k in range(n):
                a0, a1 = (0, math.pi / 2) if fr == "+y" else (-math.pi / 2, 0)
                out.append((x0 + k * w, yf, w, a0, a1, COR["giro_q"]))
    eq = lay["eq"]
    b = lay["pegada"].bounds
    dx, dy = IL._DIR[lay["frente"]]
    ncol = int(eq.get("n_col") or 1)
    if dx:
        xf = b[2] if dx > 0 else b[0]
        xt = b[0] if dx > 0 else b[2]
        w = (b[3] - b[1]) / ncol
        for k in range(ncol):
            yh = b[1] + k * w
            out.append((xf, yh, w) + ((0, math.pi / 2) if dx > 0 else (math.pi / 2, math.pi)) + (COR["giro_f"],))
            out.append((xt, yh, w / 2) + ((math.pi / 2, math.pi) if dx > 0 else (0, math.pi / 2)) + (COR["giro_t"],))
            out.append((xt, yh + w, w / 2) + ((math.pi, 1.5 * math.pi) if dx > 0 else (-math.pi / 2, 0)) + (COR["giro_t"],))
    else:
        yf = b[3] if dy > 0 else b[1]
        yt = b[1] if dy > 0 else b[3]
        w = (b[2] - b[0]) / ncol
        for k in range(ncol):
            xh = b[0] + k * w
            out.append((xh, yf, w) + ((0, math.pi / 2) if dy > 0 else (-math.pi / 2, 0)) + (COR["giro_f"],))
            out.append((xh, yt, w / 2) + ((-math.pi / 2, 0) if dy > 0 else (0, math.pi / 2)) + (COR["giro_t"],))
            out.append((xh + w, yt, w / 2) + ((math.pi, 1.5 * math.pi) if dy > 0 else (math.pi / 2, math.pi)) + (COR["giro_t"],))
    return out


# ------------------------------------------------------------------ cena 3D (pyvista)
def _cena(lay, g, vista, arcos=True):
    import numpy as np
    import pyvista as pv
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    eq, q = lay["eq"], lay["qgbt"]
    reg = g["regiao"]
    p = pv.Plotter(off_screen=True, window_size=(1800, 1200))
    p.set_background("white")
    try:
        p.enable_anti_aliasing("ssaa")
    except Exception:                                    # noqa: BLE001
        pass
    lotes = {}
    tags = []

    def add(m, cor, op=1.0, ar=True):
        if m is not None:
            lotes.setdefault((cor, op, ar), []).append(m)

    def caixa(b, cor, op=1.0, ar=True):
        add(pv.Box(bounds=b), cor, op, ar)

    def tag(anc, off, txt):
        tags.append((tuple(anc), off, txt))

    planta = vista == "planta"
    cdir = _dir_camera(lay, g, vista)
    # ---- piso recortado (caixa de corte) com os furos da canaleta
    lc, pr = g["larg_c"], g["prof"]
    furos = [LineString([t["a"], t["b"]]).buffer(lc / 2, cap_style=2, join_style=2) for t in g["trechos"]]
    piso = _box2(reg).difference(unary_union(furos)) if furos else _box2(reg)
    for poly in (getattr(piso, "geoms", None) or [piso]):
        add(_extruda_topo(poly, 0.0), COR["piso"], 1.0, False)
    for (a, b) in ((reg[0], reg[1]), (reg[2], reg[1])), ((reg[2], reg[1]), (reg[2], reg[3])), ((reg[2], reg[3]), (reg[0], reg[3])), \
            ((reg[0], reg[3]), (reg[0], reg[1])):
        caixa(_caixa_seg(a, b, 0.004, -pr - 0.08, 0.0), COR["concreto"])        # face cortada da laje
    # ---- paredes atrás da câmera (as do lado da câmera ficam cortadas no piso)
    fx, fy = (reg[0] + reg[2]) / 2, (reg[1] + reg[3]) / 2
    for (a, b) in (lay["cfg"].get("paredes_m") or []):
        cs = _clip_seg(tuple(a), tuple(b), (reg[0] - 0.3, reg[1] - 0.3, reg[2] + 0.3, reg[3] + 0.3))
        if not cs:
            continue
        a, b = cs
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        atras = (mx - fx) * cdir[0] + (my - fy) * cdir[1] < 0
        h = 3.0 if (atras and vista in ("iso", "portas")) else 0.12
        hz = abs(b[1] - a[1]) < abs(b[0] - a[0])
        sgn = -1 if ((my < fy) if hz else (mx < fx)) else 1
        if hz:
            bb = (min(a[0], b[0]), max(a[0], b[0]), a[1], a[1] + sgn * 0.2, 0.0, h)
        else:
            bb = (a[0], a[0] + sgn * 0.2, min(a[1], b[1]), max(a[1], b[1]), 0.0, h)
        caixa((min(bb[0], bb[1]), max(bb[0], bb[1]), min(bb[2], bb[3]), max(bb[2], bb[3]), bb[4], bb[5]), COR["parede"])
    # ---- canaleta
    for t in g["trechos"]:
        cs = _clip_seg(t["a"], t["b"], reg)
        if not cs:
            continue
        a, b = cs
        caixa(_caixa_seg(a, b, lc + 0.1, -pr - 0.06, -pr, ext=lc / 2 + 0.05), COR["concreto"])
        for s_ in (-1, 1):
            if abs(a[0] - b[0]) >= abs(a[1] - b[1]):
                y_ = a[1] + s_ * (lc / 2 + 0.025)
                caixa((min(a[0], b[0]) - lc / 2, max(a[0], b[0]) + lc / 2, y_ - 0.025, y_ + 0.025, -pr, 0.0), COR["concreto"])
            else:
                x_ = a[0] + s_ * (lc / 2 + 0.025)
                caixa((x_ - 0.025, x_ + 0.025, min(a[1], b[1]) - lc / 2, max(a[1], b[1]) + lc / 2, -pr, 0.0), COR["concreto"])
        if t["tipo"] == "existente_fundo":
            caixa(_caixa_seg(a, b, lc - 0.04, -pr, -pr + 0.07), COR["existente"], 1.0, False)
            L_ = math.dist(a, b)
            n = max(int(L_ / 0.5), 1)
            for k in range(n):
                if _perto_rota(a, b, k, n, g):
                    continue
                ta = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                tb = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n)
                caixa(_caixa_seg(ta, tb, lc + 0.04, -0.008, 0.0, ext=-0.004), COR["tampa"])
    if g["piso"] and g["trechos"]:
        tn = next((t for t in g["trechos"] if t["tipo"] == "nova"), None)
        te = next((t for t in g["trechos"] if t["tipo"] == "existente_fundo"), None)
        if te:
            cs = _clip_seg(te["a"], te["b"], reg)
            if cs:
                a = (cs[0][0] * 0.75 + cs[1][0] * 0.25, cs[0][1])
                tag((a[0], a[1], 0.0), (-0.4, -0.6, 0.9), f"Canaleta existente {lc * 1000:.0f} × {pr * 1000:.0f} mm, tampa xadrez "
                    "(cabos existentes no fundo – ocupação a confirmar)")
        if tn:
            m_ = ((tn["a"][0] + tn["b"][0]) / 2, (tn["a"][1] + tn["b"][1]) / 2)
            tag((m_[0], m_[1], 0.0), (0.6, -0.5, 1.1), "Prolongamento NOVO da canaleta (obra civil) – mesma seção")
    # ---- suportes
    zl = g["z_leito"]
    tot = g["tot"]
    for (pt, ao_x) in g["suportes"]:
        if g["piso"]:
            if ao_x:
                caixa((pt[0] - 0.019, pt[0] + 0.019, pt[1] - lc / 2, pt[1] + lc / 2, zl - 0.038, zl), COR["suporte"])
                for s_ in (-1, 1):
                    yy = pt[1] + s_ * (lc / 2 - 0.019)
                    caixa((pt[0] - 0.019, pt[0] + 0.019, yy - 0.019, yy + 0.019, -pr, -0.02), COR["suporte"])
            else:
                caixa((pt[0] - lc / 2, pt[0] + lc / 2, pt[1] - 0.019, pt[1] + 0.019, zl - 0.038, zl), COR["suporte"])
                for s_ in (-1, 1):
                    xx = pt[0] + s_ * (lc / 2 - 0.019)
                    caixa((xx - 0.019, xx + 0.019, pt[1] - 0.019, pt[1] + 0.019, -pr, -0.02), COR["suporte"])
        else:
            w2 = tot / 2 + 0.06
            if ao_x:
                caixa((pt[0] - 0.019, pt[0] + 0.019, pt[1] - w2, pt[1] + w2, zl - 0.038, zl), COR["suporte"])
                rods = [(pt[0], pt[1] - w2 + 0.02), (pt[0], pt[1] + w2 - 0.02)]
            else:
                caixa((pt[0] - w2, pt[0] + w2, pt[1] - 0.019, pt[1] + 0.019, zl - 0.038, zl), COR["suporte"])
                rods = [(pt[0] - w2 + 0.02, pt[1]), (pt[0] + w2 - 0.02, pt[1])]
            for (rx, ry) in rods:
                add(pv.Cylinder(center=(rx, ry, (zl - 0.038 + g["teto"]) / 2), direction=(0, 0, 1), radius=0.0048,
                                height=g["teto"] - zl + 0.038, resolution=10), COR["tirante"], 1.0, False)
    if g["suportes"]:
        pt, ao_x = g["suportes"][min(2, len(g["suportes"]) - 1)]
        if g["piso"]:
            tag((pt[0], pt[1], zl - 0.02), (0.5, 0.6, 1.3), f"Suporte: perfilado 38 × 38 na parede + travessa, a cada ≤ "
                f"{IL._n(g['vao'], 1)} m e a {IL._n(g['d_curva'], 2)} m de cada curva")
        else:
            tag((pt[0], pt[1], (zl + g["teto"]) / 2), (0.6, 0.5, 0.4), f"Tirante Ø 3/8\" + trapézio (perfilado 38 × 38) a cada ≤ "
                f"{IL._n(g['vao'], 1)} m e a {IL._n(g['d_curva'], 2)} m das curvas; fixação na estrutura do teto "
                f"(pé-direito {IL._n(g['teto'], 1)} m – PREMISSA)")
    # ---- leitos, cabos, PE, jumpers
    emendas = []
    for k, f in enumerate(g["feeders"]):
        m, em = malha_leito(f["leito3d"], f["W"], f["H"], f["R"] + abs(f["off"]) * 0)
        add(m, COR["leito"], 1.0, True)
        emendas += em
        for c in f["cabos"]:
            p.add_mesh(pv.Spline(c["pts"], max(len(c["pts"]) * 3, 80)).tube(radius=c["D"] / 2, n_sides=14),
                       color=COR["fase"][c["fase"]], smooth_shading=True, ambient=0.3)
        p.add_mesh(pv.Spline(f["cabo_pe"]["pts"], max(len(f["cabo_pe"]["pts"]) * 3, 80)).tube(radius=f["Dpe"] / 2, n_sides=14),
                   color=COR["pe"], smooth_shading=True, ambient=0.3)
        cl = f["leito3d"]
        if len(cl) >= 2:
            i = max(len(cl) // 2 - (1 if k else 0), 0)
            a, b = cl[i], cl[min(i + 1, len(cl) - 1)]
            anc = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + f["H"])
            tag(anc, (0.3 + 0.5 * k, 0.9 - 0.25 * k, 1.0 + 0.35 * k),
                f"LEITO {f['W'] * 1000:.0f} × {f['H'] * 1000:.0f} mm ({f['tag']}) – EL. {IL._n(cl[i][2], 2).replace('-', '−')} m\n"
                f"{f['npar']} × trifólio {f['sec']:g} mm² + PE {f['pe']:g} mm²; curvas R ≥ {IL._n(f['R'], 2)} m")
    for e in emendas:
        caixa((e[0] - 0.012, e[0] + 0.012, e[1] - 0.012, e[1] + 0.012, e[2] - 0.012, e[2] + 0.012), COR["jumper"], 1.0, False)
    if emendas:
        tag(emendas[0], (-0.5, 0.6, 0.8), "Emendas: jumper de equipotencialização 16 mm² (continuidade do leito ao PE – PREMISSA)")
    if g["tc"]:
        tc = g["tc"]
        p.add_mesh(pv.Spline(tc["pts"], max(len(tc["pts"]) * 3, 80)).tube(radius=tc["d"] / 2, n_sides=16), color=COR["tc"],
                   smooth_shading=True, specular=0.5, specular_power=20, ambient=0.3)
        mid = tc["pts"][len(tc["pts"]) // 3]
        tag(mid, (-0.6, 0.7, 1.2), "Eletroduto de aço galvanizado 1\" aterrado – cabos dos TCs e comunicação "
            "(tab. 444.1 IEC 60364-4-44: 0 mm da força)")
    # ---- armários existentes e QGBT (cortados na caixa)
    for c in g["colunas"]:
        r = _clip_ret(c["ret"], reg)
        if r:
            _armario(dict(c, ret=r, n=max(int(round(((r[3] - r[1]) if c["frente"] in ("+x", "-x") else (r[2] - r[0]))
                                                      / IL._v("porta_qgbt_m"))), 1) if c["armario"] else 1), caixa, tag, c["ret"] != r)
    # ---- filtro
    if vista == "canaleta":                              # detalhe: painel translúcido para ver a chegada dos leitos
        _filtro(lay, lambda b_, cor, op=1.0, ar=True: caixa(b_, cor, 0.28, False),
                lambda m_, cor, op=1.0, ar=True: add(m_, cor, 0.28, False), tag, False)
    else:
        _filtro(lay, caixa, add, tag, vista == "portas")
    # ---- giros de porta e zonas livres
    for (cx, cy, r, a0, a1, cor) in (arcos_portas(lay, g) if arcos else ()):   # arcos=False: planta limpa (artigo)
        if reg[0] - 0.5 <= cx <= reg[2] + 0.5 and reg[1] - 0.5 <= cy <= reg[3] + 0.5:
            _setor(p, cx, cy, r, a0, a1, cor)
    if vista in ("iso", "planta"):
        for gg, cor in ((lay["zona_frente"], COR["ar_f"]), (lay["zona_tras"], COR["ar_t"])):
            zb = gg.bounds
            bx = pv.Box(bounds=(zb[0], zb[2], zb[1], zb[3], 0.004, 2.0))
            p.add_mesh(bx, color=cor, opacity=0.07)
            p.add_mesh(bx.extract_feature_edges(), color=cor, line_width=1.5)
        dx, dy = IL._DIR[lay["frente"]]
        b = lay["pegada"].bounds
        cx_, cy_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        for z in (0.6, 1.2):
            p.add_mesh(pv.Arrow(start=(cx_ + dx * (eq["P"] / 2 + 0.6), cy_ + dy * (eq["P"] / 2 + 0.6), z), direction=(-dx, -dy, 0),
                                scale=0.4, tip_length=0.3, shaft_radius=0.035, tip_radius=0.08), color=COR["ar_f"])
            p.add_mesh(pv.Arrow(start=(cx_ - dx * (eq["P"] / 2 + 0.03), cy_ - dy * (eq["P"] / 2 + 0.03), z + 0.2),
                                direction=(-dx, -dy, 0.35), scale=0.4, tip_length=0.3, shaft_radius=0.035, tip_radius=0.08),
                       color=COR["ar_t"])
        zf_ = lay["zona_frente"].bounds
        tag(((zf_[0] + zf_[2]) / 2, (zf_[1] + zf_[3]) / 2, 2.0), (0.2, 0.5, 0.7), "Espaço livre da frente (entrada de ar, operação)")
        zt_ = lay["zona_tras"].bounds
        tag(((zt_[0] + zt_[2]) / 2, (zt_[1] + zt_[3]) / 2, 2.0), (0.5, 0.4, 0.6), (("Espaço livre de trás (saída de ar quente" + (", porta dupla)" if lay.get("porta_tras", True) else ")"))
                                                                   if lay["eq"].get("ar") in (None, "frente_tras", "porta_tras")
                                                                   else "Espaço livre de trás (porta traseira – acesso)" if lay.get("porta_tras", True)
                                                                   else "Espaço livre de trás"))
    # ---- lotes com arestas pretas
    for (cor, op, ar), ms in lotes.items():
        m = pv.merge(ms) if len(ms) > 1 else ms[0]
        amb = 0.75 if cor == COR["parede"] else 0.5
        p.add_mesh(m, color=cor, opacity=op, ambient=amb, diffuse=0.55, specular=0.05, smooth_shading=False)
        if ar and op > 0.5:
            try:
                p.add_mesh(m.extract_feature_edges(feature_angle=35, boundary_edges=True, non_manifold_edges=False,
                                                   manifold_edges=False), color="#262626", line_width=1)
            except Exception:                            # noqa: BLE001
                pass
    return p, tags


def _perto_rota(a, b, k, n, g):
    """Tampa da canaleta existente sobre a rota nova (retirada na vista)."""
    from shapely.geometry import LineString, Point
    ta = (a[0] + (b[0] - a[0]) * (k + 0.5) / n, a[1] + (b[1] - a[1]) * (k + 0.5) / n)
    if not g["eixo"] or len(g["eixo"]) < 2:
        return False
    return LineString(g["eixo"]).distance(Point(ta)) < 0.35


def _setor(p, cx, cy, r, a0, a1, cor):
    import numpy as np
    import pyvista as pv
    n = 24
    pts = [(cx, cy, 0.006)] + [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n), 0.006)
                               for k in range(n + 1)]
    faces = []
    for k in range(1, n + 1):
        faces += [3, 0, k, k + 1]
    p.add_mesh(pv.PolyData(np.array(pts), np.array(faces)), color=cor, opacity=0.22)
    p.add_mesh(pv.lines_from_points(np.array(pts[1:] + [pts[0], pts[1]])), color=cor, line_width=2)


def _armario(c, caixa, tag, cortado):
    x0, y0, x1, y1 = c["ret"]
    h = c["h"]
    caixa((x0, x1, y0, y1, 0, 0.1), COR["base"])
    caixa((x0, x1, y0, y1, 0.1, h), COR["chapa"] if c["armario"] else c["cor"])
    if c["armario"]:
        fr, n = c["frente"], c["n"]
        if fr in ("+x", "-x"):
            w = (y1 - y0) / n
            xf = x1 if fr == "+x" else x0
            s = 1 if fr == "+x" else -1
            for k in range(n):
                ya, yb = y0 + k * w + 0.01, y0 + (k + 1) * w - 0.01
                caixa((min(xf, xf + s * 0.01), max(xf, xf + s * 0.01), ya, yb, 0.12, h - 0.03), COR["porta"])
                caixa((min(xf, xf + s * 0.035), max(xf, xf + s * 0.035), yb - 0.07, yb - 0.045, 1.0, 1.25), "#333333")
        else:
            w = (x1 - x0) / n
            yf = y1 if fr == "+y" else y0
            s = 1 if fr == "+y" else -1
            for k in range(n):
                xa, xb = x0 + k * w + 0.01, x0 + (k + 1) * w - 0.01
                caixa((xa, xb, min(yf, yf + s * 0.01), max(yf, yf + s * 0.01), 0.12, h - 0.03), COR["porta"])
                caixa((xb - 0.07, xb - 0.045, min(yf, yf + s * 0.035), max(yf, yf + s * 0.035), 1.0, 1.25), "#333333")
    if c["q"]:
        tag(((x0 + x1) / 2, (y0 + y1) / 2, h), (0.0, 0.3, 0.6), f"{c['id']} – existente, não alterar (colunas de "
            f"{IL._n(IL._v('porta_qgbt_m'), 2)} m – PREMISSA)")
    elif not cortado:
        tag(((x0 + x1) / 2, (y0 + y1) / 2, h), (0.0, 0.3, 0.5), c["id"])


def _filtro(lay, caixa, add, tag, abertas):
    import pyvista as pv
    eq = lay["eq"]
    b = lay["pegada"].bounds
    H = eq["H"]
    caixa((b[0], b[2], b[1], b[3], 0, 0.1), COR["base"])
    caixa((b[0], b[2], b[1], b[3], 0.1, H), COR["filtro"])
    dx, dy = IL._DIR[lay["frente"]]
    zc = 0.1 + (H - 0.1) * 0.55
    ex = bool(dx)
    sf = dx if dx else dy

    def face(sgn, z0, z1, perf, cor):
        if ex:
            xf = b[2] if sgn > 0 else b[0]
            pl = pv.Plane(center=(xf + sgn * 0.004, (b[1] + b[3]) / 2, (z0 + z1) / 2), direction=(sgn, 0, 0),
                          i_size=z1 - z0 - 0.02, j_size=b[3] - b[1] - 0.03, i_resolution=16 if perf else 1, j_resolution=10 if perf else 1)
        else:
            yf = b[3] if sgn > 0 else b[1]
            pl = pv.Plane(center=((b[0] + b[2]) / 2, yf + sgn * 0.004, (z0 + z1) / 2), direction=(0, sgn, 0),
                          i_size=b[2] - b[0] - 0.03, j_size=z1 - z0 - 0.02, i_resolution=10 if perf else 1, j_resolution=16 if perf else 1)
        add(pl, cor, 1.0, True)
        if perf:                                          # furação (malha) da faixa de ventilação
            add(pl.extract_all_edges(), "#8f8a70", 1.0, False)
    face(sf, zc, H, False, COR["porta"])
    face(sf, 0.1, zc, True, "#cfc8ab")
    face(-sf, 0.1, H, True, "#cfc8ab")
    if ex:
        xf = (b[2] if sf > 0 else b[0]) + sf * 0.008
        yc = (b[1] + b[3]) / 2
        caixa((min(xf, xf + sf * 0.01), max(xf, xf + sf * 0.01), yc - 0.11, yc + 0.11, zc + 0.45, zc + 0.6), COR["ihm"])
        caixa((min(xf, xf + sf * 0.05), max(xf, xf + sf * 0.05), yc - 0.05, yc + 0.05, zc + 0.12, zc + 0.24), COR["manopla"])
        xt = b[0] if sf > 0 else b[2]
        caixa((xt - 0.006, xt + 0.006, yc - 0.004, yc + 0.004, 0.12, H - 0.03), "#444444")
        ent = (xf - sf * eq["P"] / 2, yc, 0.05)
    else:
        yf = (b[3] if sf > 0 else b[1]) + sf * 0.008
        xc = (b[0] + b[2]) / 2
        caixa((xc - 0.11, xc + 0.11, min(yf, yf + sf * 0.01), max(yf, yf + sf * 0.01), zc + 0.45, zc + 0.6), COR["ihm"])
        caixa((xc - 0.05, xc + 0.05, min(yf, yf + sf * 0.05), max(yf, yf + sf * 0.05), zc + 0.12, zc + 0.24), COR["manopla"])
        yt = b[1] if sf > 0 else b[3]
        caixa((xc - 0.004, xc + 0.004, yt - 0.006, yt + 0.006, 0.12, H - 0.03), "#444444")
        ent = (xc, yf - sf * eq["P"] / 2, 0.05)
    tag(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, H), (0.3, 0.4, 0.5), f"{str(eq.get('nome') or 'Painel do filtro').upper()} {eq['L'] * 1000:.0f} × {eq['P'] * 1000:.0f} × "
        f"{H * 1000:.0f} mm" + (" – porta traseira dupla" if lay.get("porta_tras", True) else ""))
    tag(ent, (0.7, -0.4, 0.5), "Entrada dos cabos pela base: placa de alumínio, fases do circuito juntas "
        "(IEC 60364-5-52 §521.5)")
    if abertas and ex:
        xf = b[2] if sf > 0 else b[0]
        w = b[3] - b[1]
        caixa((min(xf, xf + sf * w), max(xf, xf + sf * w), b[1], b[1] + 0.02, 0.12, H - 0.03), COR["porta"])


def _dir_camera(lay, g, vista):
    """Direção horizontal (unitária) de onde a câmera olha: do lado da área livre mais distante (de onde o instalador chega)."""
    b = lay["pegada"].bounds
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    far = max(lay["area"].exterior.coords, key=lambda p_: math.dist(p_, (cx, cy)))
    sy = 1 if far[1] > cy else -1
    if vista == "planta":
        return (0.0, 0.0)
    # olha do lado aberto: do QGBT para o painel (o corredor fica de frente) e um pouco para o lado livre mais distante
    qr = lay["qgbt"]["ret"]
    ux, uy = cx - (qr[0] + qr[2]) / 2, cy - (qr[1] + qr[3]) / 2
    if abs(ux) >= abs(uy):
        v = (math.copysign(1.0, ux), 0.55 * sy)
    else:
        v = (0.55 * (1 if far[0] > cx else -1), math.copysign(1.0, uy))
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def render(lay, g, arq, vista, arcos=True):
    """vista: iso | canaleta | planta | portas."""
    import numpy as np
    import pyvista as pv
    p, tags = _cena(lay, g, vista, arcos)
    eq, q = lay["eq"], lay["qgbt"]
    b = lay["pegada"].bounds
    reg = g["regiao"]
    cdir = _dir_camera(lay, g, vista)
    if vista == "portas":
        _porta_qgbt_aberta(p, lay, g)
        gap = lay.get("gap_qgbt")
        qx = q["ret"][2] if lay["frente"] == "-x" else q["ret"][0]
        fx_ = b[0] if lay["frente"] == "-x" else b[2]
        tags = [((fx_, b[1] + 0.1, eq["H"] - 0.2), (0.0, 0.0, 0.35), "porta do filtro aberta 90°"),
                ((qx, b[1] + 0.1, 2.0), (0.0, 0.0, 0.5), "porta do QGBT aberta 90°")]
        if gap:
            tags.append((((qx + fx_) / 2, b[1], 0.05), (0.0, 0.3, 0.5), f"corredor {IL._n(gap, 2)} m ≥ folhas "
                         f"{IL._n(IL._folha_frente(eq), 2)} + {IL._n(IL._v('porta_qgbt_m'), 2)} m"))
    if vista == "planta":
        p.enable_parallel_projection()
        mx, my = (reg[0] + reg[2]) / 2, (reg[1] + reg[3]) / 2
        p.camera_position = [(mx, my, 30), (mx, my, 0), (0, 1, 0)]
        p.camera.parallel_scale = max((reg[3] - reg[1]) / 2 + 0.2, (reg[2] - reg[0]) / 3 + 0.2)
    elif vista in ("iso", "canaleta"):
        p.enable_parallel_projection()
        if vista == "iso":
            foc = ((reg[0] + reg[2]) / 2, (reg[1] + reg[3]) / 2, 0.6)
            el = 0.95
            esc = max(reg[2] - reg[0], reg[3] - reg[1]) * 0.42
        else:
            pts = [pt for f in g["feeders"] for pt in f["leito3d"]]
            if g["piso"]:
                tn = [t for t in g["trechos"] if t["tipo"] in ("nova", "existente", "sob_qgbt")]
                pts = [(t["a"][0], t["a"][1], 0) for t in tn] + [(t["b"][0], t["b"][1], 0) for t in tn] or pts
            xs, ys = [pt[0] for pt in pts], [pt[1] for pt in pts]
            foc = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, -0.15 if g["piso"] else 1.5)
            el = 1.25 if g["piso"] else 0.8
            esc = max(max(xs) - min(xs), max(ys) - min(ys)) * 0.45 + 0.6
        d = np.array([cdir[0], cdir[1], el])
        d /= np.linalg.norm(d)
        p.camera_position = [tuple(np.array(foc) + d * 40), foc, (0, 0, 1)]
        p.camera.parallel_scale = esc
    else:
        mxc = (q["ret"][2] + b[0]) / 2 if lay["frente"] == "-x" else (q["ret"][0] + b[2]) / 2 if lay["frente"] == "+x" else (b[0] + b[2]) / 2
        cy = (b[1] + b[3]) / 2
        sy = 1 if cdir[1] >= 0 else -1
        p.camera_position = [(mxc + 0.3, cy + sy * 4.2, 2.3), (mxc, cy, 1.0), (0, 0, 1)]
    keep = {"iso": None, "canaleta": ("LEITO", "Suporte", "Tirante", "Eletroduto", "Entrada", "Emendas", "Canaleta", "Prolong"),
            "planta": ("LEITO", "PAINEL", "QGBT", "Eletroduto"), "portas": None}[vista]
    if keep:
        tags = [t for t in tags if any(t[2].startswith(k) or k in t[2][:30] for k in keep)]
    if tags:
        ancs, ends, txts = [], [], []
        for anc, off, txt in tags:
            if vista == "planta":
                off = (off[0] * 0.8, off[1] * 0.8 + 0.3, 0.0)
                anc = (anc[0], anc[1], 3.5)
            e = (anc[0] + off[0], anc[1] + off[1], anc[2] + off[2])
            ancs.append(anc); ends.append(e); txts.append(txt)
            p.add_mesh(pv.Line(anc, e), color="#1b2631", line_width=1.2)
        p.add_points(np.array(ancs), color="#1b2631", point_size=7, render_points_as_spheres=True)
        p.add_point_labels(np.array(ends), txts, font_size=12, text_color="#1b2631", shape_color="white", shape_opacity=0.92,
                           show_points=False, always_visible=True, margin=4, font_family="arial")
    p.add_axes(line_width=2)
    p.screenshot(arq)
    p.close()
    return arq


def _porta_qgbt_aberta(p, lay, g):
    """Na vista de portas: a porta da coluna do QGBT em frente ao filtro aberta a 90° (não bate na do filtro)."""
    import pyvista as pv
    b = lay["pegada"].bounds
    for c in g["colunas"]:
        if not c["q"] or c["frente"] not in ("+x", "-x"):
            continue
        x0, y0, x1, y1 = c["ret"]
        w = (y1 - y0) / c["n"]
        k = min(max(int(((b[1] + b[3]) / 2 - y0) / w), 0), c["n"] - 1)
        yh = y0 + k * w
        xf = x1 if c["frente"] == "+x" else x0
        s = 1 if c["frente"] == "+x" else -1
        bx = pv.Box(bounds=(min(xf, xf + s * w), max(xf, xf + s * w), yh, yh + 0.02, 0.12, c["h"] - 0.03))
        p.add_mesh(bx, color=COR["porta"])
        p.add_mesh(bx.extract_feature_edges(), color="#262626", line_width=1)


def eq_h(lay):
    return float(lay["eq"]["H"])


# ------------------------------------------------------------------ 2D: corte B-B da canaleta
def corte_canaleta(lay, g, arq):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, Polygon as MP
    lc, pr = g["larg_c"], g["prof"]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    k = 1000.0
    W2 = lc / 2 * k
    # concreto
    for xs in ((-W2 - 80, -W2), (W2, W2 + 80)):
        ax.add_patch(Rectangle((xs[0], -pr * k - 60), xs[1] - xs[0], pr * k + 60, fc=COR["concreto"], ec="black", hatch="..", lw=0.8))
    ax.add_patch(Rectangle((-W2, -pr * k - 60), 2 * W2, 60, fc=COR["concreto"], ec="black", hatch="..", lw=0.8))
    ax.add_patch(Rectangle((-W2 - 300, -120), 300 - 80, 120, fc=COR["piso"], ec="black", lw=0.6, hatch="//"))
    ax.add_patch(Rectangle((W2 + 80, -120), 300 - 80, 120, fc=COR["piso"], ec="black", lw=0.6, hatch="//"))
    ax.add_patch(Rectangle((-W2 + 5, -8), 2 * W2 - 10, 8, fc=COR["tampa"], ec="black", lw=0.8))
    ax.text(-W2 - 150, 14, "tampa xadrez removível (aço, apoiada em cantoneira)", ha="center", fontsize=7.5)
    # cabos existentes (camada no fundo – PREMISSA)
    ax.add_patch(Rectangle((-W2 + 20, -pr * k), 2 * W2 - 40, 70, fc=COR["existente"], ec="black", alpha=0.55, lw=0.6))
    ax.text(0, -pr * k + 35, "cabos existentes do QGBT (ocupação a confirmar na vistoria – PREMISSA)", ha="center", va="center",
            fontsize=7, color="white")
    zl = g["z_leito"] * k
    # suporte: perfilado nas paredes + travessa
    for xs in (-W2 + 2, W2 - 40):
        ax.add_patch(Rectangle((xs, -pr * k + 75), 38, pr * k - 95, fc=COR["suporte"], ec="black", lw=0.6))
    ax.add_patch(Rectangle((-W2 + 40, zl - 40), 2 * W2 - 80, 40, fc=COR["suporte"], ec="black", lw=0.6))
    ax.text(W2 - 20, zl - 60, f"suporte (perfilado 38 × 38 + travessa) a cada {IL._n(IL._v('vao_suporte_m', 'rota'), 1)} m", ha="right", fontsize=7)
    for f in g["feeders"]:
        x0 = f["off"] * k - f["W"] / 2 * k
        ax.add_patch(Rectangle((x0, zl), 3, f["H"] * k, fc=COR["leito"], ec="black", lw=0.6))
        ax.add_patch(Rectangle((x0 + f["W"] * k - 3, zl), 3, f["H"] * k, fc=COR["leito"], ec="black", lw=0.6))
        ax.add_patch(Rectangle((x0, zl), f["W"] * k, 4, fc=COR["leito"], ec="black", lw=0.6))
        for c in f["cabos"]:
            pass
        D = f["D"] * k
        xa0 = x0 + 20 + D / 2
        for j in range(f["npar"]):
            xa = xa0 + j * 3 * D
            for (xx, zz, fa) in ((xa, zl + 4 + D / 2, 0), (xa + D, zl + 4 + D / 2, 1), (xa + D / 2, zl + 4 + D / 2 + D * 0.866, 2)):
                ax.add_patch(Circle((xx, zz), D / 2, fc=COR["fase"][fa], ec="black", lw=0.5))
                ax.text(xx, zz, ("L1", "L2", "L3")[fa], color="white", fontsize=5, ha="center", va="center")
        ax.add_patch(Circle((f["pe_off"][0] * k, zl + 4 + f["Dpe"] * k / 2), f["Dpe"] * k / 2, fc=COR["pe"], ec="black", lw=0.5))
        ax.text(f["pe_off"][0] * k, zl + 4 + f["Dpe"] * k / 2, "PE", color="white", fontsize=5, ha="center", va="center")
        ax.annotate("", xy=(x0, zl + f["H"] * k + 40), xytext=(x0 + f["W"] * k, zl + f["H"] * k + 40),
                    arrowprops=dict(arrowstyle="<->", lw=0.7))
        ax.text(x0 + f["W"] * k / 2, zl + f["H"] * k + 48, f"{f['tag']} – leito {f['W'] * 1000:.0f} mm\n{f['npar']} × trifólio "
                f"{f['sec']:g} + PE {f['pe']:g} mm²", ha="center", va="bottom", fontsize=6.5)
    if g["tc"]:
        d = g["tc"]["d"] * k
        xt = (W2 - 40 - d / 2 - 6) if (g["feeders"] and g["feeders"][-1]["off"] <= 0) else (-W2 + 40 + d / 2 + 6)
        xt = W2 - 40 - d / 2 - 6
        zt = g["tc"]["z"] * k
        ax.add_patch(Circle((xt, zt), d / 2, fc=COR["tc"], ec="black", lw=0.8))
        ax.add_patch(Circle((xt, zt), d / 2 - 2, fc="white", ec="none"))
        ax.add_patch(Circle((xt - 5, zt), 4, fc=COR["tc_cabo"], ec="none"))
        ax.add_patch(Circle((xt + 5, zt), 4, fc="#7f8c8d", ec="none"))
        txt = ("eletroduto de aço galvanizado 1\" (parede ≥ 1,5 mm), aterrado nas 2 pontas,\nabraçadeira tipo D na parede: cabos dos TCs "
               "(blindado) e RS485/Modbus")
        if g["tc"]["dmin"] is not None:
            txt += (f"\nmenor distância à força ≈ {g['tc']['dmin'] * 1000:.0f} mm "
                    "(IEC 60364-4-44 tab. 444.1: 0 mm exigido em eletroduto de aço)")
        ax.annotate(txt, xy=(xt - d / 2, zt + d / 3), xytext=(W2 + 120, 170), ha="right", va="bottom", fontsize=6.8,
                    color=COR["tc_cabo"], arrowprops=dict(arrowstyle="->", color=COR["tc_cabo"], lw=0.8))
    # cotas
    ax.annotate("", xy=(-W2, -pr * k - 110), xytext=(W2, -pr * k - 110), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(0, -pr * k - 140, f"{lc * 1000:.0f} mm", ha="center", fontsize=8)
    ax.annotate("", xy=(W2 + 130, 0), xytext=(W2 + 130, -pr * k), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(W2 + 145, -pr * k / 2, f"{pr * 1000:.0f} mm", rotation=90, va="center", fontsize=8)
    ax.set_xlim(-W2 - 320, W2 + 320); ax.set_ylim(-pr * k - 180, 300)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Corte B-B – canaleta (existente e prolongamento): um leito por alimentador, trifólios + PE, eletroduto dos TCs",
                 fontsize=9.5)
    fig.tight_layout(); fig.savefig(arq, dpi=150); plt.close(fig)
    return arq




def layout_b(lay):
    """Layout da opção B (saída do QGBT a confirmar): mesmas posições, rotas do outro tipo."""
    ob = lay.get("opcao_b")
    if not ob:
        return None
    return dict(lay, tipo_rota=ob["tipo_rota"], rotas=ob["rotas"], rota_tc=ob["rota_tc"], opcao_b=None)


def gerar(lay, pasta, cod, log=print):
    """Gera as vistas BIM, o corte da canaleta e (se houver) a vista da opção B; devolve {chave: arquivo}."""
    import os
    import traceback
    g = lay.get("g") or geometria(lay)
    out = {"geo": g}
    for v in ("iso", "canaleta", "planta", "portas"):
        try:
            out[v] = render(lay, g, os.path.join(pasta, f"_bim_{v}_{cod}.png"), v)
        except Exception as ex:                          # noqa: BLE001
            log(f"   (vista BIM {v} não gerada: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-600:]}")
    if g["piso"]:
        out["corte_canaleta"] = corte_canaleta(lay, g, os.path.join(pasta, f"_corte_canaleta_{cod}.png"))
    lb = layout_b(lay)
    if lb:
        try:
            gb = geometria(lb)
            lay["g_b"] = gb
            out["iso_b"] = render(lb, gb, os.path.join(pasta, f"_bim_iso_B_{cod}.png"), "iso")
            out["canaleta_b"] = render(lb, gb, os.path.join(pasta, f"_bim_detalhe_B_{cod}.png"), "canaleta")
        except Exception as ex:                          # noqa: BLE001
            log(f"   (opção B não desenhada: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-600:]}")
    return out
