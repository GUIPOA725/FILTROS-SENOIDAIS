"""Localização do painel no local e rotas de instalação – v1.56.0 (padrão para todos os tipos de filtro).

Entrada (pedido): `instalacao` = dicionário em METROS no sistema da planta do cliente (x para a direita, y para cima):
  planta:  {origem (pdf ou zip), membro (pdf dentro do zip), pagina, escala (1:N), origem_pt [x, y] (ponto da página, em pt, que é
            o (0, 0) do projeto), titulo, janela_m [x0, y0, x1, y1]}
  area_livre_m:  polígono do piso onde o painel pode ficar (medido na planta/vistoria)
  paredes_m:     segmentos [[x1, y1], [x2, y2]] (só para cotas e para o 3D)
  obstaculos:    [{id, ret [x0, y0, x1, y1], h, cor}] – equipamentos existentes (QGBT, trafo, quadros)
  qgbt:          {id, ret, h, frente '+x'|'-x'|'+y'|'-y', saidas [{tag, y|x}], tc [x, y, z], saida_cabos 'baixo'|'cima', alteravel}
  canaleta_existente: {eixo [[x, y], ...], largura, prof}
  painel:        {pos [x, y] (centro) | 'auto', frente '+x'|... | 'auto', porta_traseira true}
  rota:          {tipo 'piso'|'aerea'|'auto', altura_leito_m}
  foto:          {arquivo, pontos [[u, v, x, y, z], ...]} – fotomontagem só com ≥ 4 pontos medidos (senão: foto anotada)
Saída: posição, zonas livres, rotas 3D com comprimentos, verificações com fonte, desenhos (PDF/PNG), DXF, IFC e 3D.
Nada aqui altera o cálculo elétrico: os comprimentos voltam ao pedido (dist_qgbt_m / dist_tc_m) por `aplicar_distancias`.
"""
from __future__ import annotations

import io
import math
import os
import zipfile

import yaml

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REGRAS = None


def regras():
    global _REGRAS
    if _REGRAS is None:
        with open(os.path.join(_BASE, "dados", "instalacao_regras.yaml"), encoding="utf-8") as fh:
            _REGRAS = yaml.safe_load(fh)
    return _REGRAS


def _v(k, grupo="afastamentos"):
    return float(regras()[grupo][k]["valor"])


def _f(k, grupo="afastamentos"):
    return str(regras()[grupo][k]["fonte"]).strip()


def texto_afastamentos(porta_tras=True, ar="frente_tras", modulos=True):
    """Frase única dos afastamentos do painel (com a cláusula), usada em todos os documentos."""
    f, ta, tr, ac = (_v("frente_m") * 1000, _v("tras_m_acesso") * 1000, _v("tras_m_ar") * 1000, _v("acima_m") * 1000)
    t = (f"frente ≥ {f:.0f} mm (portas a 90° e {'retirada dos módulos' if modulos else 'manutenção'} – IEC 60364-7-729 §729.513.2); "
         + (f"trás ≥ {ta:.0f} mm (porta traseira – IEC 60364-7-729 §729.513.2.1 b; só para o ar ≥ {tr:.0f} mm)" if porta_tras
            else f"trás ≥ {tr:.0f} mm (saída do ar quente)")
         + f"; acima ≥ {ac:.0f} mm")
    if ar == "frente_tras":
        t += "; laterais sem afastamento (ar frente → trás)"
    return t


def _folha_frente(eq):
    """Folha da porta da frente do painel (uma por coluna)."""
    return float(eq.get("porta_frente_m") or eq.get("L_col") or min(eq["L"], 0.8))


def _folha_tras(eq):
    """Folha da porta traseira: dupla (padrão) = metade da coluna."""
    n = int(_v("porta_traseira") or 1)
    return float(eq.get("L_col") or min(eq["L"], 0.8)) / max(n, 1)


def _corredor_qgbt(eq):
    """Corredor mínimo painel ↔ QGBT frente a frente: portas abertas juntas sem bater e passagem com uma aberta."""
    pf, pq = _folha_frente(eq), _v("porta_qgbt_m")
    return max(_v("frente_m"), _v("qgbt_frente_m"), pf + pq, max(pf, pq) + _v("passagem_porta_aberta_m"))


def cfg_de(ped):
    c = ((ped.get("local_instalacao") or ped.get("instalacao")) if isinstance(ped, dict)
         else (getattr(ped, "local_instalacao", None) or getattr(ped, "instalacao", None))) or {}
    if not isinstance(c, dict):                          # senoidal: "instalacao" = "abrigada" / "ao tempo" (texto)
        return None
    return c if (c.get("area_livre_m") and c.get("qgbt")) else None


# ------------------------------------------------------------------ geometria
_DIR = {"+x": (1, 0), "-x": (-1, 0), "+y": (0, 1), "-y": (0, -1)}


def rotulo(eq):
    """v1.59.0: rótulo curto do equipamento nos desenhos ("Filtro", "Banco", "Filtro sintonizado", "Filtro senoidal")."""
    r = str((eq or {}).get("nome") or "Filtro").split(" do ", 1)[-1]
    return r[:1].upper() + r[1:]


def _ret_dir(cx, cy, L, P, frente, d_frente, d_tras):
    """Pegada do painel (L = largura ao longo da frente, P = profundidade) e as zonas livres da frente e de trás."""
    from shapely.geometry import box
    dx, dy = _DIR[frente]
    if dx:                                   # frente em x: profundidade ao longo de x
        hw, hd = L / 2, P / 2
        pe = box(cx - hd, cy - hw, cx + hd, cy + hw)
        xf = cx + dx * hd
        zf = box(min(xf, xf + dx * d_frente), cy - hw, max(xf, xf + dx * d_frente), cy + hw)
        xt = cx - dx * hd
        zt = box(min(xt, xt - dx * d_tras), cy - hw, max(xt, xt - dx * d_tras), cy + hw)
    else:
        hw, hd = L / 2, P / 2
        pe = box(cx - hw, cy - hd, cx + hw, cy + hd)
        yf = cy + dy * hd
        zf = box(cx - hw, min(yf, yf + dy * d_frente), cx + hw, max(yf, yf + dy * d_frente))
        yt = cy - dy * hd
        zt = box(cx - hw, min(yt, yt - dy * d_tras), cx + hw, max(yt, yt - dy * d_tras))
    return pe, zf, zt


def _manhattan(a, b, proibido=None):
    """Caminho em L (x depois y, ou y depois x) – o que não cruza os obstáculos proibidos e é mais curto."""
    from shapely.geometry import LineString
    c1 = [a, (b[0], a[1]), b]
    c2 = [a, (a[0], b[1]), b]
    for c in (c1, c2):
        if proibido is None or not LineString(c).intersects(proibido):
            return c
    return c1


def _comp(pts):
    return sum(math.dist(p, q) for p, q in zip(pts[:-1], pts[1:]))


def _proj_eixo(eixo, p):
    from shapely.geometry import LineString, Point
    ln = LineString(eixo)
    d = ln.project(Point(p))
    q = ln.interpolate(d)
    return (q.x, q.y), d, ln


def _sub_eixo(ln, d0, d1):
    """Trecho do eixo entre as distâncias d0 e d1 (pontos do eixo incluídos)."""
    from shapely.geometry import Point  # noqa: F401
    a, b = sorted((d0, d1))
    pts = [ln.interpolate(a).coords[0]]
    acc = 0.0
    cs = list(ln.coords)
    for p, q in zip(cs[:-1], cs[1:]):
        acc += math.dist(p, q)
        if a < acc < b:
            pts.append(q)
    pts.append(ln.interpolate(b).coords[0])
    return pts if d0 <= d1 else pts[::-1]


# ------------------------------------------------------------------ cálculo
def equipamento_ahf(ped, res, pn):
    """O painel do AHF/SVG para o layout (largura total, profundidade, altura com base, ar, entrada de cabos, cabos)."""
    dim = (pn or {}).get("dim_mm") or {}
    cols = (pn or {}).get("colunas") or []
    L = (sum(float(c.get("largura") or 0) for c in cols) or float(dim.get("largura") or 800)) / 1000
    el = (res or {}).get("eletrico") or {}
    gabs = [g for g in (el.get("gabinetes") or []) if g.get("cabo")]
    tm = (pn or {}).get("termica") or {}
    import re
    afb = None
    m_ = re.search(r"barramento e módulos.{0,200}?fronteira\s*([\d.]+)\s*m", str(el), re.S)
    if m_:
        afb = float(m_.group(1))
    ncol = max(len(cols), 1)
    return dict(nome="Painel do filtro", L=L, L_col=L / ncol, n_col=ncol, P=float(dim.get("profundidade") or 800) / 1000,
                H=(float(dim.get("altura") or 2200) + float(dim.get("base") or 100)) / 1000,
                ar=str(getattr(ped, "exaustao", "frente_tras") or "frente_tras"),
                entrada=str(getattr(ped, "entrada_cabos", "baixo") or "baixo"),
                vazao_m3h=float(tm.get("vazao_total_m3h") or 0), perdas_kw=float((tm.get("perdas_w") or {}).get("total") or 0) / 1000,
                arco_m=afb, peso_kg=(pn or {}).get("peso_kg"),
                cabos=[dict(tag=(g.get("geral") or {}).get("tag", ""), secao=float(g["cabo"].get("secao") or 0),
                            paralelos=int(g["cabo"].get("paralelos") or 1), pe=float(g["cabo"].get("pe") or 0),
                            n_pe=int(g["cabo"].get("n_pe") or 1), texto=g["cabo"].get("texto", "")) for g in gabs])


def _pe_nbr5410(secao):
    """Seção do PE por condutor de fase (NBR 5410 tab. 58 / IEC 60364-5-54 tab. 54.2)."""
    if secao <= 16:
        return secao
    if secao <= 35:
        return 16
    return next(x for x in (25, 35, 50, 70, 95, 120, 150, 185, 240) if x >= secao / 2)


def equipamento_banco(ped, res, pn):
    """v1.59.0: painel do banco dessintonizado / filtro sintonizado para o layout (mesmos campos de equipamento_ahf).
    Dimensões, perdas e ventilação do gabinete (painel_gabinete); cabo de entrada e disjuntor geral do banco (banco.py)."""
    from . import banco as B
    g = pn.get("gabinete") or {}
    D = g.get("dimensoes_mm") or {}
    cols = g.get("colunas") or [{}]
    djg = pn.get("disjuntor_geral") or B.disjuntor_geral(ped, res)
    cb = B.cabos_entrada(ped, djg["In"])
    L = float(D.get("largura") or (pn.get("dim") or (2000, 800, 800))[1]) / 1000
    ar = "teto" if str(getattr(ped, "exaustao", "teto")) == "teto" else "porta_tras"
    return dict(nome="Painel do banco" if ped.tipo != "sintonizado" else "Painel do filtro sintonizado",
                tipo="banco", L=L, L_col=L / max(len(cols), 1), n_col=max(len(cols), 1),
                P=float(D.get("profundidade") or 800) / 1000, H=float(D.get("altura") or 2000) / 1000,   # v1.61.0: altura do banco JÁ inclui a base (painel_gabinete/painel3d)
                ar=ar, entrada=str(getattr(ped, "entrada_cabos", "baixo") or "baixo"),
                vazao_m3h=float((g.get("ventilacao") or {}).get("vazao_instalada_m3h") or 0),
                perdas_kw=float((g.get("perdas_w") or {}).get("total") or 0) / 1000, arco_m=None, peso_kg=None,
                disjuntor=djg, cabo=cb,
                cabos=[dict(tag="-QF1", secao=float(cb["secao"]), paralelos=int(cb["paralelos"]), pe=float(_pe_nbr5410(cb["secao"])),
                            n_pe=int(cb["paralelos"]), texto=cb["texto"])])


def equipamento_senoidal(proj, arr):
    """v1.59.0: caixa do filtro senoidal (forma em caixa) para o layout – a fonte é o painel do inversor."""
    ped = proj.pedido
    sis = getattr(proj, "sistema", None) or {}
    I = float(ped.get("corrente_a") or 0)
    np_ = int(sis.get("cabo_paralelos") or 1)
    sec = float(sis.get("cabo_secao_mm2") or 0)
    txt = (f"{np_} × {sec:g} mm² por fase + PE (o mesmo cabo do inversor ao motor, conforme o estudo)" if sec else
           "mesmo cabo do inversor ao motor (seção do projeto do cliente)")
    return dict(nome="Caixa do filtro senoidal", tipo="senoidal", L=float(arr.caixa_l) / 1000, L_col=float(arr.caixa_l) / 1000, n_col=1,
                P=float(arr.caixa_p) / 1000, H=float(arr.caixa_a) / 1000, ar="porta_tras", entrada="baixo",
                vazao_m3h=0.0, perdas_kw=float(arr.perda_total_w) / 1000, arco_m=None, peso_kg=None,
                cabos=[dict(tag="INV", secao=sec, paralelos=np_, pe=float(_pe_nbr5410(sec)) if sec else 0, n_pe=np_, texto=txt)],
                cabo_motor_m=float(ped.get("cabo_m") or sis.get("cabo_m") or 0), corrente_a=I)


def cfg_generico(eq, fonte="QGBT", tag="-QF1", tc=True, porta_traseira=True):
    """v1.59.0: LOCAL ILUSTRATIVO (PREMISSA) quando o pedido não traz a planta do cliente: sala retangular com o quadro de origem
    numa parede e o resto livre. Serve para mostrar no RFQ e na proposta o que a instaladora vai fazer; a posição e os comprimentos
    são substituídos pelos da planta/vistoria (campo instalacao do pedido)."""
    W = round(max(6.0, eq["L"] + 4.5), 1)
    Dp = round(max(6.0, eq["P"] + 4.5), 1)
    return dict(generico=True, janela_m=[-0.5, -0.5, W + 0.5, Dp + 0.5],
                area_livre_m=[[1.2, 0.3], [W - 0.3, 0.3], [W - 0.3, Dp - 0.3], [1.2, Dp - 0.3]],
                paredes_m=[[[0, 0], [W, 0]], [[W, 0], [W, Dp]], [[0, Dp], [W, Dp]], [[0, 0], [0, Dp]]],
                obstaculos=[],
                qgbt=dict(id=fonte, ret=[0.0, 0.5, 0.8, 3.3], h=2.2, frente="+x", saidas=[dict(tag=tag, y=1.5)],
                          tc=([0.4, 3.0, 1.8] if tc else None), saida_cabos="baixo", alteravel=False,
                          premissas=f"LOCAL ILUSTRATIVO: posição do {fonte}, saída dos cabos e espaço livre não informados – "
                                    "substituir pela planta do cliente e confirmar na vistoria"),
                painel=dict(pos="auto", frente="auto", porta_traseira=porta_traseira), rota=dict(tipo="auto"),
                planta=dict(titulo="LOCAL ILUSTRATIVO (PREMISSA – sem planta do cliente)"),
                fonte="PREMISSA – local ilustrativo (sem planta do cliente)")


def calcular(cfg, eq):
    """Posição do painel, zonas livres, rotas e verificações. eq = equipamento_ahf(...) ou o equivalente de outro tipo de filtro."""
    from shapely.geometry import Polygon, box, LineString, Point
    from shapely.ops import unary_union
    area = Polygon(cfg["area_livre_m"])
    obst = [dict(o) for o in (cfg.get("obstaculos") or [])]
    q = dict(cfg["qgbt"])
    qbox = box(*q["ret"])
    obst_geo = unary_union([box(*o["ret"]) for o in obst] + [qbox])
    df = _v("frente_m")
    porta_tras = bool((cfg.get("painel") or {}).get("porta_traseira", True))
    dt = max(_v("tras_m_acesso"), _folha_tras(eq)) if porta_tras else _v("tras_m_ar")
    if eq["ar"] != "frente_tras":
        dt = max(dt, _v("tras_m_ar")) if porta_tras else (_v("tras_m_ar") if eq["ar"] == "porta_tras" else 0.0)   # v1.59.0: ar sai por trás
    # zona livre na frente do QGBT existente (portas e extraíveis)
    qf = _DIR[q.get("frente", "+x")]
    dq = _v("qgbt_frente_m")
    x0, y0, x1, y1 = q["ret"]
    zq = (box(x1, y0, x1 + dq, y1) if qf == (1, 0) else box(x0 - dq, y0, x0, y1) if qf == (-1, 0)
          else box(x0, y1, x1, y1 + dq) if qf == (0, 1) else box(x0, y0 - dq, x1, y0))
    pc = cfg.get("painel") or {}
    saidas = q.get("saidas") or [{}]

    def ponto_saida(s):
        cx_, cy_ = (x0 + x1) / 2, (y0 + y1) / 2
        if "y" in s:
            cy_ = float(s["y"])
        if "x" in s:
            cx_ = float(s["x"])
        return (cx_, cy_)

    O = [ponto_saida(s) for s in saidas]
    can = cfg.get("canaleta_existente") or {}
    rt = cfg.get("rota") or {}
    tipo_rota = rt.get("tipo", "auto")
    if tipo_rota == "auto":
        tipo_rota = "aerea" if (q.get("saida_cabos") == "cima" or (eq["entrada"] == "cima" and q.get("saida_cabos") != "baixo")) else "piso"
    z_desc = 0.10                                         # cota dos cabos ao entrar pela base vindo de leito aéreo (PREMISSA)

    def ponto_descida(o, pe_, fr_, folga=0.25):
        """Descida vertical do leito aéreo junto à lateral do painel (laterais sem afastamento exigido; fora das portas)."""
        b_ = pe_.bounds
        cxp, cyp = (b_[0] + b_[2]) / 2, (b_[1] + b_[3]) / 2
        cs = [(cxp, b_[1] - folga), (cxp, b_[3] + folga)] if fr_ in ("+x", "-x") else [(b_[0] - folga, cyp), (b_[2] + folga, cyp)]
        cs = [c for c in cs if area.buffer(0.05).contains(Point(c))] or cs
        return min(cs, key=lambda c: abs(c[0] - o[0]) + abs(c[1] - o[1]))

    def rota_forca(o, E, tipo, pe_=None, fr_=None):
        """Polilinha 3D da saída do QGBT o até a entrada do painel E. Devolve (pts3d, comprimento novo de canaleta, trechos)."""
        z_l = float(rt.get("altura_leito_m") or _v("altura_leito_m", "rota"))
        hq = float(q.get("h", 2.2))
        if tipo == "aerea":
            if eq["entrada"] != "cima" and pe_ is not None:   # painel com entrada pela base: desce ao lado e entra por baixo
                S = ponto_descida(o, pe_, fr_)
                plano = _manhattan(o, S)
                pts = [(o[0], o[1], hq)] + [(p[0], p[1], z_l) for p in plano] + [(S[0], S[1], z_desc), (E[0], E[1], z_desc)]
                return pts, 0.0, dict(leito=_comp(plano) + (z_l - z_desc), nova=0.0, descida=S)
            plano = _manhattan(o, E)
            pts = [(o[0], o[1], hq)] + [(p[0], p[1], z_l) for p in plano] + [(E[0], E[1], eq["H"])]
            return pts, 0.0, dict(leito=_comp(plano), nova=0.0)
        zc = -float(can.get("prof") or _v("prof_canaleta_m", "rota"))
        if can.get("eixo"):
            p1, d1, ln = _proj_eixo(can["eixo"], o)
            p2, d2, _ = _proj_eixo(can["eixo"], E)
            a = _manhattan(o, p1)
            b = _sub_eixo(ln, d1, d2)
            c = _manhattan(p2, E, proibido=obst_geo)
            plano = a + b[1:] + c[1:]
            nova = _comp(c)
            ex = _comp(a) + _comp(b)
        else:
            plano = _manhattan(o, E, proibido=obst_geo)
            nova, ex = _comp(plano), 0.0
        pts = [(o[0], o[1], 0.0)] + [(p[0], p[1], zc) for p in plano] + [(E[0], E[1], 0.0)]
        return pts, nova, dict(existente=ex, nova=nova)

    def entrada(pe_geo, frente):
        c = pe_geo.centroid
        return (c.x, c.y)

    cands = []
    frentes = [pc["frente"]] if pc.get("frente") not in (None, "auto") else ["+x", "-x", "+y", "-y"]
    if isinstance(pc.get("pos"), (list, tuple)):
        pos_list = [tuple(pc["pos"])]
    else:
        bx0, by0, bx1, by1 = area.bounds
        pos_list = [(bx0 + i * 0.05, by0 + j * 0.05) for i in range(int((bx1 - bx0) / 0.05) + 1)
                    for j in range(int((by1 - by0) / 0.05) + 1)]
    for fr in frentes:
        for (cx, cy) in pos_list:
            pe, zf, zt = _ret_dir(cx, cy, eq["L"], eq["P"], fr, df, dt)
            if not area.buffer(1e-6).contains(pe.union(zt)):
                continue
            # a saída de ar quente (trás) não pode soprar no corredor de operação do QGBT existente
            if pe.intersects(zq) or zt.intersects(zq) or pe.intersects(obst_geo) or zf.intersects(obst_geo) or zt.intersects(obst_geo):
                continue
            if not area.buffer(1e-6).contains(zf) and not zf.difference(area).difference(zq).is_empty:
                continue
            if zf.intersects(zq):                         # frente a frente com o QGBT: porta aberta + corredor
                gap = pe.distance(qbox)
                if gap < _corredor_qgbt(eq) - 1e-6:
                    continue
            E = entrada(pe, fr)
            L_tot, nova = 0.0, 0.0
            for o in O:
                pts, nv, _ = rota_forca(o, E, tipo_rota)
                L_tot += _comp([p[:2] for p in pts])
                nova = max(nova, nv)
            custo = L_tot + 2.0 * nova + 0.001 * cy           # cabo + obra civil nova (peso 2 – PREMISSA de custo relativo)
            cands.append((custo, cx, cy, fr))
    if not cands:
        return dict(ok=False, motivo="nenhuma posição na área livre atende aos afastamentos")
    cands.sort()
    _, cx, cy, fr = cands[0]
    pe, zf, zt = _ret_dir(cx, cy, eq["L"], eq["P"], fr, df, dt)
    E = entrada(pe, fr)
    folga = _v("folga_ponta_m", "rota")
    fp = _v("fator_percurso", "rota")
    def rotas_de(tipo):
        out = []
        for s, o in zip(saidas, O):
            pts, nova, tr = rota_forca(o, E, tipo, pe, fr)
            Lh = _comp([p[:2] for p in pts])
            Lv = sum(abs(p[2] - q_[2]) for p, q_ in zip(pts[:-1], pts[1:]))
            out.append(dict(tag=s.get("tag", ""), pts=pts, L_plano=Lh, L_vert=Lv,
                            L_cabo=round((Lh + Lv) * fp + 2 * folga, 1), nova=nova, trechos=tr))
        return out
    rotas = rotas_de(tipo_rota)
    # alternativa (o outro tipo de rota) – só comprimento, para comparação
    alt_tipo = "aerea" if tipo_rota == "piso" else "piso"
    alt = []
    for o in O:
        pts, nova, tr = rota_forca(o, E, alt_tipo, pe, fr)
        Lh = _comp([p[:2] for p in pts])
        Lv = sum(abs(p[2] - q_[2]) for p, q_ in zip(pts[:-1], pts[1:]))
        alt.append(dict(L_cabo=round((Lh + Lv) * fp + 2 * folga, 1), nova=nova))
    # sinal dos TCs: eletroduto de aço, afastado da força (IEC 60364-4-44 §444.6.2)
    tc = q.get("tc")
    sep = float(regras()["separacao_sinal"]["distancia_m"])

    def rota_tc_de(tipo_rota):
      rota_tc = None
      if tc:
        tcp = (float(tc[0]), float(tc[1]))
        ztc = float(tc[2]) if len(tc) > 2 else 1.8
        E2 = (E[0] + sep * (1 if fr in ("+y", "-y") else 0), E[1] + sep * (1 if fr in ("+x", "-x") else 0))
        if tipo_rota == "aerea":
            z_l = float(rt.get("altura_leito_m") or _v("altura_leito_m", "rota")) - sep - 0.1
            if eq["entrada"] != "cima":
                S = ponto_descida(tcp, pe, fr, folga=0.25 + sep + 0.1)
                plano = _manhattan(tcp, S)
                pts = [(tcp[0], tcp[1], ztc), (tcp[0], tcp[1], z_l)] + [(p[0], p[1], z_l) for p in plano[1:]] \
                    + [(S[0], S[1], 0.3), (E2[0], E2[1], 0.3)]
            else:
                plano = _manhattan(tcp, E2)
                pts = [(tcp[0], tcp[1], ztc), (tcp[0], tcp[1], z_l)] + [(p[0], p[1], z_l) for p in plano[1:]] + [(E2[0], E2[1], eq["H"])]
        else:
            zc = -float(can.get("prof") or _v("prof_canaleta_m", "rota")) + 0.15
            if can.get("eixo"):
                p1, d1, ln = _proj_eixo(can["eixo"], tcp)
                p2, d2, _ = _proj_eixo(can["eixo"], E2)
                plano = _manhattan(tcp, p1) + _sub_eixo(ln, d1, d2)[1:] + _manhattan(p2, E2, proibido=obst_geo)[1:]
            else:
                plano = _manhattan(tcp, E2, proibido=obst_geo)
            off = [(p[0] + sep * 0.0, p[1] + sep * 0.0) for p in plano]
            pts = [(tcp[0], tcp[1], ztc)] + [(p[0], p[1], zc) for p in off] + [(E2[0], E2[1], 0.3)]
        Lh = _comp([p[:2] for p in pts])
        Lv = sum(abs(p[2] - q_[2]) for p, q_ in zip(pts[:-1], pts[1:]))
        rota_tc = dict(pts=pts, L=round((Lh + Lv) * fp + 2 * folga, 1))
      return rota_tc
    rota_tc = rota_tc_de(tipo_rota)
    # saída dos cabos do QGBT a confirmar na vistoria: opção B (o outro tipo de rota), desenhada e comparada
    opcao_b = None
    if str(q.get("saida_cabos", "")).lower() in ("confirmar", "vistoria", "a_confirmar"):
        opcao_b = dict(tipo_rota=alt_tipo, rotas=rotas_de(alt_tipo), rota_tc=rota_tc_de(alt_tipo))
    # distâncias medidas para as verificações
    dx, dy = _DIR[fr]
    b = pe.bounds

    def livre(dirv, ini):
        """Distância livre da face do painel até o primeiro obstáculo/parede na direção dirv (raio pelo centro da face)."""
        far = Point(ini[0] + dirv[0] * 30, ini[1] + dirv[1] * 30)
        ray = LineString([ini, far])
        par = [LineString(sg) for sg in (cfg.get("paredes_m") or [])]
        lim = unary_union(par + [obst_geo.boundary])
        it = ray.intersection(lim)
        if it.is_empty:
            return None
        pts = [it] if it.geom_type == "Point" else [g for g in getattr(it, "geoms", [])] if hasattr(it, "geoms") else []
        ds = [math.dist(ini, (g.x, g.y)) for g in pts if g.geom_type == "Point"]
        return min(ds) if ds else None

    cfx = ((b[2] if dx > 0 else b[0]) if dx else cx, (b[3] if dy > 0 else b[1]) if dy else cy)
    ctx = ((b[0] if dx > 0 else b[2]) if dx else cx, (b[1] if dy > 0 else b[3]) if dy else cy)
    d_frente = livre((dx, dy), (cfx[0] + dx * 1e-4, cfx[1] + dy * 1e-4))
    d_tras = livre((-dx, -dy), (ctx[0] - dx * 1e-4, ctx[1] - dy * 1e-4))
    gap_q = pe.distance(qbox) if zf.intersects(zq) else None
    return dict(ok=True, gap_qgbt=gap_q, centro=(cx, cy), frente=fr, pegada=pe, zona_frente=zf, zona_tras=zt, zona_qgbt=zq, area=area,
                obst=obst, qgbt=q, saidas=O, entrada=E, rotas=rotas, rota_tc=rota_tc, tipo_rota=tipo_rota, alt_tipo=alt_tipo,
                alt=alt, d_frente=d_frente, d_tras=d_tras, df=df, dt=dt, porta_tras=porta_tras, eq=eq, cfg=cfg,
                can=can, n_cands=len(cands), opcao_b=opcao_b)


def verificacoes(lay):
    """Itens (item, valor, critério, situação, fonte) da localização e das rotas."""
    eq = lay["eq"]
    out = []

    def c(item, valor, crit, ok, fonte, st=None):
        out.append(dict(item=item, valor=valor, criterio=crit, st=st or ("OK" if ok else "ATENÇÃO"), fonte=fonte))
    dfm, dtm = lay["d_frente"], lay["d_tras"]
    c("Espaço livre na frente do painel", f"{dfm:.2f} m" if dfm is not None else "livre", f"≥ {lay['df']:.2f} m",
      dfm is None or dfm >= lay["df"] - 1e-3, _f("frente_m"))
    c("Espaço livre atrás do painel", f"{dtm:.2f} m" if dtm is not None else "livre", f"≥ {lay['dt']:.2f} m",
      dtm is None or dtm >= lay["dt"] - 1e-3, _f("tras_m_acesso") if lay["porta_tras"] else _f("tras_m_ar"))
    if lay["porta_tras"] and dtm:
        ft = _folha_tras(eq)
        c("Porta traseira aberta a 90°", f"folha {ft:.2f} m ({int(_v('porta_traseira'))} folhas): sobram {dtm - ft:.2f} m até a parede",
          "a folha cabe no espaço de trás", dtm >= ft - 1e-3, _f("porta_traseira"))
    if eq.get("vazao_m3h") and dtm:
        v = eq["vazao_m3h"] / 3600 / (min(dtm, 3.0) * eq["L"])
        c("Ar quente atrás do painel", f"{v:.2f} m/s com {eq['vazao_m3h']:.0f} m³/h no espaço de {min(dtm, 3.0):.2f} × {eq['L']:.2f} m",
          f"≤ {_v('v_ar_tras_max_ms'):g} m/s (sem retorno do ar quente para a frente)", v <= _v("v_ar_tras_max_ms"), _f("v_ar_tras_max_ms"))
    if lay.get("gap_qgbt") is not None:
        need = _corredor_qgbt(eq)
        pf, pq = _folha_frente(eq), _v("porta_qgbt_m")
        c("Portas do painel e do QGBT abertas ao mesmo tempo", f"corredor {lay['gap_qgbt']:.2f} m",
          f"≥ {need:.2f} m (folha do painel {pf:.2f} + folha do QGBT {pq:.2f} m, sem bater; uma aberta + passagem "
          f"{_v('passagem_porta_aberta_m'):.2f} m)", lay["gap_qgbt"] >= need - 1e-3,
          _f("portas_simultaneas") + "; " + _f("porta_qgbt_m"))
    c("Corredor em frente ao QGBT existente", f"{_v('qgbt_frente_m'):.2f} m mantidos livres", "portas e extraíveis do QGBT operáveis",
      True, _f("qgbt_frente_m"), st="OK")
    if eq.get("arco_m"):
        c("Fronteira de arco do painel", f"{eq['arco_m']:.2f} m da frente (desenhada na planta)", "dentro da área de acesso restrito",
          eq["arco_m"] <= lay["df"] + (lay["d_frente"] or 0), "IEEE 1584-2018; NR-10 10.8", st="INFO")
    r0 = lay["rotas"][0] if lay["rotas"] else None
    if r0:
        txt = "; ".join(f"{r['tag'] or 'alimentador'} ≈ {r['L_cabo']:.1f} m" for r in lay["rotas"])
        c("Comprimento dos alimentadores (medido na planta)", txt,
          f"percurso × {_v('fator_percurso', 'rota'):g} + {_v('folga_ponta_m', 'rota'):g} m por ponta",
          True, _f("fator_percurso", "rota") + "; " + _f("folga_ponta_m", "rota"), st="INFO")
        q = lay["qgbt"]
        if lay["tipo_rota"] == "aerea" and q.get("saida_cabos") != "cima":
            c("Saída dos cabos no QGBT", "rota aérea: sair por cima do QGBT", "QGBT do cliente sem alteração",
              bool(q.get("alteravel")), "descrição do local (QGBT não pode ser alterado)")
        if lay["tipo_rota"] == "piso":
            nova = max(r["nova"] for r in lay["rotas"])
            c("Canaleta nova no piso", f"≈ {nova:.1f} m (prolongamento até a base do painel)", "obra civil a cotar",
              nova <= 0.05, "planta do cliente + vistoria", st="ATENÇÃO" if nova > 0.05 else "OK")
    if lay["cfg"].get("generico"):                       # v1.59.0: sem planta – tudo a confirmar
        for v in out:
            v["fonte"] = v["fonte"].replace("planta do cliente", "local ilustrativo (PREMISSA)")
            v["item"] = v["item"].replace("(medido na planta)", "(local ilustrativo)")
        c("Local da instalação", "ilustrativo – a planta do cliente não foi informada",
          "posição, saída dos cabos e comprimentos confirmados na vistoria", False, "PREMISSA", st="ATENÇÃO")
    c("Condutor de proteção (PE)", "na mesma rota, encostado aos trifólios", "laço fase-PE do cálculo de seccionamento",
      True, _f("pe_mesma_rota", "rota"), st="OK")
    if lay["rota_tc"]:
        _dm = ((lay.get("g") or {}).get("tc") or {}).get("dmin")
        c("Cabos dos TCs e comunicação", f"≈ {lay['rota_tc']['L']:.1f} m em {regras()['separacao_sinal']['conduto']}"
          + (f"; menor distância aos cabos de força ≈ {_dm * 1000:.0f} mm" if _dm is not None else ""),
          "separação força × sinal: 0 mm em eletroduto de aço; 200 mm se ao ar", True,
          str(regras()["separacao_sinal"]["fonte"]).strip(), st="OK")
    c("Entrada dos cabos unipolares no painel", "pela base, placa de alumínio (não magnética); fases e PE de cada circuito juntos",
      "sem material ferromagnético envolvendo condutores de fase isolados", True,
      "IEC 60364-5-52 §521.5 (efeitos eletromagnéticos em invólucros ferromagnéticos)", st="OK")
    c("Suportes do leito", f"a cada ≤ {_n(_v('vao_suporte_m', 'rota'), 1)} m e a {_n(_v('suporte_curva_m', 'rota'), 2)} m de cada curva; "
      f"curvas com raio ≥ {_v('raio_curva_xD', 'rota'):g} × Ø do cabo", "carga do leito e raio de curvatura do cabo", True,
      "PREMISSA – catálogos do leito (IEC 61537) e do cabo", st="OK")
    if lay.get("opcao_b"):
        c("Saída dos cabos do QGBT", "não confirmada: opção A (por baixo, canaleta) e opção B (por cima, leito aéreo) desenhadas",
          "confirmar na vistoria antes da proposta", False, "planta do cliente + fotos de campo", st="ATENÇÃO")
    return out


def aplicar_distancias(ped, eq=None):
    """Grava no pedido os comprimentos medidos (alimentador e TC) antes do cálculo elétrico. Devolve o layout ou None."""
    cfg = cfg_de(ped)
    if not cfg:
        return None
    eq = eq or dict(nome="Painel do filtro", L=float((cfg.get("painel") or {}).get("L_m") or 0.8),
                    P=float((cfg.get("painel") or {}).get("P_m") or 0.8), H=2.3,
                    ar=str(getattr(ped, "exaustao", "frente_tras") or "frente_tras"),
                    entrada=str(getattr(ped, "entrada_cabos", "baixo") or "baixo"), vazao_m3h=0, cabos=[])
    lay = calcular(cfg, eq)
    if not lay.get("ok"):
        return lay
    od = dict(getattr(ped, "origem_dados", None) or {})
    tit = (cfg.get("planta") or {}).get("titulo", "planta do cliente")
    if lay["rotas"]:
        ob = lay.get("opcao_b")
        LA = max(r["L_cabo"] for r in lay["rotas"])
        LB = max(r["L_cabo"] for r in ob["rotas"]) if ob and ob["rotas"] else 0.0
        ped.dist_qgbt_m = max(LA, LB)                     # saída a confirmar: dimensiona e compra pelo maior percurso
        od["dist_qgbt_m"] = (f"medido na planta {tit} – rota {'no piso' if lay['tipo_rota'] == 'piso' else 'aérea'} "
                             + (f"(opção A {_n(LA, 1)} m; opção B {'aérea' if ob['tipo_rota'] == 'aerea' else 'no piso'} "
                                f"{_n(LB, 1)} m – vale a maior até a vistoria) " if ob else "")
                             + f"(percurso × {_v('fator_percurso', 'rota'):g} + {_v('folga_ponta_m', 'rota'):g} m por ponta) – "
                             "confirmar na vistoria")
    if lay["rota_tc"]:
        ob = lay.get("opcao_b")
        ped.dist_tc_m = max(lay["rota_tc"]["L"], (ob["rota_tc"] or {}).get("L", 0) if ob else 0)
        od["dist_tc_m"] = f"medido na planta {tit} – eletroduto separado da força – confirmar na vistoria"
    ped.origem_dados = od
    return lay


# ------------------------------------------------------------------ desenhos
def planta_raster(cfg, dpi=160):
    """Recorte da planta do cliente na janela (m) → (imagem RGB, extent [x0, x1, y0, y1]) ou (None, None)."""
    pl = cfg.get("planta") or {}
    try:
        import pymupdf as fz
    except Exception:                                    # noqa: BLE001
        import fitz as fz
    try:
        if pl.get("membro"):
            with zipfile.ZipFile(pl["origem"]) as z:
                doc = fz.open(stream=z.read(pl["membro"]), filetype="pdf")
        else:
            doc = fz.open(pl["origem"])
    except Exception:                                    # noqa: BLE001
        return None, None
    pg = doc[int(pl.get("pagina", 0))]
    K = 25.4 / 72 * float(pl.get("escala", 50)) / 1000
    ox, oy = pl["origem_pt"]
    x0, y0, x1, y1 = pl.get("janela_m") or cfg.get("janela_m")
    clip = fz.Rect(ox + x0 / K, oy - y1 / K, ox + x1 / K, oy - y0 / K)
    pm = pg.get_pixmap(dpi=dpi, clip=clip)
    from PIL import Image
    im = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
    return im, [x0, x1, y0, y1]


_COR = dict(painel="#c9c2a8", qgbt="#e8e4d8", forca="#c0392b", pe="#2e8b57", tc="#1f4fbf", nova="#e67e22", exist="#7f8c8d",
            frente="#27ae60", tras="#e74c3c", arco="#8e44ad")


def _n(v, d=1):
    """Número com vírgula decimal (desenhos em português)."""
    return f"{float(v):.{d}f}".replace(".", ",")


def desenhar_planta(lay, arq_pdf, arq_png, titulo, lang="pt", retrato=False):
    """A3 paisagem (planta inteira) ou, com retrato=True, página A4 em pé ampliada no QGBT, painel e rotas (para o RFQ)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP, Rectangle, Circle  # noqa: F401
    cfg, eq = lay["cfg"], lay["eq"]
    im, ext = planta_raster(cfg)
    if retrato:
        fig = plt.figure(figsize=(8.27, 11.0))
        ax = fig.add_axes([0.04, 0.37, 0.92, 0.61])
    else:
        fig = plt.figure(figsize=(16.54, 11.69))            # A3 paisagem
        ax = fig.add_axes([0.03, 0.07, 0.68, 0.88])
    if im is not None:
        import numpy as np
        a = np.asarray(im).astype(float) / 255.0
        a = 1 - (1 - a) * 0.45                           # planta do cliente clareada (fundo)
        ax.imshow(a, extent=ext, origin="upper", zorder=0)
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])

    def poly(g, **k):
        ax.add_patch(MP(list(g.exterior.coords), closed=True, **k))
    poly(lay["zona_qgbt"], facecolor="#f1c40f", alpha=0.18, edgecolor="#b7950b", hatch="..", lw=0.8, zorder=2)
    poly(lay["zona_frente"], facecolor=_COR["frente"], alpha=0.22, edgecolor=_COR["frente"], hatch="//", lw=1, zorder=3)
    poly(lay["zona_tras"], facecolor=_COR["tras"], alpha=0.22, edgecolor=_COR["tras"], hatch="\\\\", lw=1, zorder=3)
    if im is None:                                           # v1.59.0: sem planta do cliente o QGBT é desenhado aqui
        _q = lay["qgbt"]["ret"]
        ax.add_patch(Rectangle((_q[0], _q[1]), _q[2] - _q[0], _q[3] - _q[1], facecolor=_COR["qgbt"], edgecolor="black", lw=1.5, zorder=5))
        ax.text((_q[0] + _q[2]) / 2, (_q[1] + _q[3]) / 2, lay["qgbt"].get("id", "QGBT"), ha="center", va="center", fontsize=8,
                weight="bold", zorder=6, rotation=90 if (_q[3] - _q[1]) > (_q[2] - _q[0]) else 0)
    poly(lay["pegada"], facecolor=_COR["painel"], edgecolor="black", lw=2, zorder=5)
    c = lay["pegada"].centroid
    ax.text(c.x, c.y, rotulo(eq).upper(), ha="center", va="center", fontsize=8, weight="bold", zorder=9,
            rotation=90 if lay["frente"] in ("+x", "-x") else 0, bbox=dict(fc="white", ec="none", alpha=0.75, pad=1.5))
    dx, dy = _DIR[lay["frente"]]
    ax.annotate("", xy=(c.x + dx * (eq["P"] / 2 + 0.55), c.y + dy * (eq["P"] / 2 + 0.55)),
                xytext=(c.x + dx * (eq["P"] / 2 + 0.05), c.y + dy * (eq["P"] / 2 + 0.05)),
                arrowprops=dict(arrowstyle="-|>", color=_COR["frente"], lw=2), zorder=6)
    ax.annotate("", xy=(c.x - dx * (eq["P"] / 2 + 0.55), c.y - dy * (eq["P"] / 2 + 0.55)),
                xytext=(c.x - dx * (eq["P"] / 2 + 0.05), c.y - dy * (eq["P"] / 2 + 0.05)),
                arrowprops=dict(arrowstyle="-|>", color=_COR["tras"], lw=2), zorder=6)
    if eq.get("arco_m"):
        b = lay["pegada"].bounds
        if dx:
            xf = b[2] if dx > 0 else b[0]
            ax.plot([xf + dx * eq["arco_m"]] * 2, [b[1] - 0.3, b[3] + 0.3], ls="--", color=_COR["arco"], lw=1.3, zorder=4)
        else:
            yf = b[3] if dy > 0 else b[1]
            ax.plot([b[0] - 0.3, b[2] + 0.3], [yf + dy * eq["arco_m"]] * 2, ls="--", color=_COR["arco"], lw=1.3, zorder=4)
    can = lay["can"]
    if can.get("eixo"):
        from shapely.geometry import LineString
        g = LineString(can["eixo"]).buffer(float(can.get("largura", 0.6)) / 2, cap_style=2)
        poly(g, facecolor=_COR["exist"], alpha=0.25, edgecolor=_COR["exist"], lw=0.8, zorder=2)
    g_ = lay.get("g")
    from matplotlib.patches import Wedge
    if g_:
        from shapely.geometry import LineString as _LS
        for t in g_["trechos"]:                          # canaleta da rota (nova = laranja tracejado)
            if t["tipo"] in ("nova", "sob_qgbt"):
                poly(_LS([t["a"], t["b"]]).buffer(g_["larg_c"] / 2, cap_style=2, join_style=2), facecolor="none",
                     edgecolor=_COR["nova"], lw=1.2, ls="--", zorder=4)
        for f in g_["feeders"]:
            if len(f["leito"]) >= 2:
                band = _LS(f["leito"]).buffer(f["W"] / 2, cap_style=2, join_style=2)
                poly(band, facecolor="#d5d8dc", edgecolor="#566573", lw=0.8, zorder=6, hatch="||")
            for cb_ in f["cabos"][:3]:
                ax.plot([p[0] for p in cb_["pts"]], [p[1] for p in cb_["pts"]], color=_COR["forca"], lw=1.0, zorder=7)
            ax.plot([p[0] for p in f["cabo_pe"]["pts"]], [p[1] for p in f["cabo_pe"]["pts"]], color=_COR["pe"], lw=1.0, zorder=7)
        for (cx_, cy_, r_, a0, a1, cor_) in __import__("fsen.instalacao_bim", fromlist=["x"]).arcos_portas(lay, g_):
            ax.add_patch(Wedge((cx_, cy_), r_, math.degrees(a0), math.degrees(a1), facecolor=cor_, alpha=0.18, edgecolor=cor_,
                               lw=0.9, zorder=5))
        if g_["tc"]:
            pts = g_["tc"]["pts"]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=_COR["tc"], lw=2.2, zorder=8)
    else:
        for k, r in enumerate(lay["rotas"]):
            off = (k - (len(lay["rotas"]) - 1) / 2) * 0.12
            xs = [p[0] + (off if dy else 0) for p in r["pts"]]
            ys = [p[1] + (off if dx else 0) for p in r["pts"]]
            ax.plot(xs, ys, color=_COR["forca"], lw=3, zorder=7, solid_capstyle="round")
            ax.plot([x + 0.05 for x in xs], [y + 0.05 for y in ys], color=_COR["pe"], lw=1.2, zorder=7)
    if lay["rota_tc"]:
        pts = (lay.get("g") or {}).get("tc", {}) and lay["g"]["tc"]["pts"] or lay["rota_tc"]["pts"]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=_COR["tc"], lw=1.6, ls=(0, (4, 2)), zorder=8)
        ax.plot([pts[0][0]], [pts[0][1]], marker="s", color=_COR["tc"], ms=7, zorder=9)
        ax.text(pts[0][0] + 0.12, pts[0][1] + 0.12, "TCs", color=_COR["tc"], fontsize=8, weight="bold", zorder=9)
    for o, s in zip(lay["saidas"], lay["qgbt"].get("saidas") or []):
        ax.plot([o[0]], [o[1]], marker="o", color=_COR["forca"], ms=7, zorder=9)
        ax.text(o[0] - 0.1, o[1] + 0.12, s.get("tag", ""), color=_COR["forca"], fontsize=7, ha="right", zorder=9)
    # cotas
    b = lay["pegada"].bounds

    def cota(p, q_, txt, off=(0, 0)):
        ax.annotate("", xy=q_, xytext=p, arrowprops=dict(arrowstyle="<->", color="black", lw=0.9), zorder=10)
        ax.text((p[0] + q_[0]) / 2 + off[0], (p[1] + q_[1]) / 2 + off[1], txt, fontsize=7.5, ha="center", va="center",
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5), zorder=11)
    if lay["d_frente"] is not None:
        if dx:
            xf = b[2] if dx > 0 else b[0]
            cota((xf, c.y - 0.25), (xf + dx * lay["d_frente"], c.y - 0.25), f"{_n(lay['d_frente'], 2)} m (≥ {_n(lay['df'], 2)})", (0, -0.15))
        else:
            yf = b[3] if dy > 0 else b[1]
            cota((c.x - 0.25, yf), (c.x - 0.25, yf + dy * lay["d_frente"]), f"{_n(lay['d_frente'], 2)} m (≥ {_n(lay['df'], 2)})", (-0.45, 0))
    if lay["d_tras"] is not None:
        if dx:
            xt = b[0] if dx > 0 else b[2]
            cota((xt, c.y + 0.25), (xt - dx * lay["d_tras"], c.y + 0.25), f"{_n(lay['d_tras'], 2)} m (≥ {_n(lay['dt'], 2)})", (0, 0.15))
        else:
            yt = b[1] if dy > 0 else b[3]
            cota((c.x + 0.25, yt), (c.x + 0.25, yt - dy * lay["d_tras"]), f"{_n(lay['d_tras'], 2)} m (≥ {_n(lay['dt'], 2)})", (0.45, 0))
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    # escala gráfica e norte
    if retrato:                                          # janela: QGBT + painel + zonas + rotas, com 1,2 m de margem
        xs_, ys_ = [], []
        for g in (lay["pegada"], lay["zona_frente"], lay["zona_tras"]):
            b_ = g.bounds; xs_ += [b_[0], b_[2]]; ys_ += [b_[1], b_[3]]
        qr = lay["qgbt"]["ret"]; xs_ += [qr[0], qr[2]]; ys_ += [qr[1], qr[3]]
        for r in lay["rotas"] + ([lay["rota_tc"]] if lay["rota_tc"] else []):
            xs_ += [p[0] for p in r["pts"]]; ys_ += [p[1] for p in r["pts"]]
        a0, a1, b0, b1 = min(xs_) - 1.2, max(xs_) + 1.2, min(ys_) - 1.2, max(ys_) + 1.2
        if ext:
            a0, a1, b0, b1 = max(a0, ext[0]), min(a1, ext[1]), max(b0, ext[2]), min(b1, ext[3])
        ax.set_xlim(a0, a1); ax.set_ylim(b0, b1)
    x0_, x1_, y0_, y1_ = ax.get_xlim()[0], ax.get_xlim()[1], ax.get_ylim()[0], ax.get_ylim()[1]
    for i in range(5):
        ax.add_patch(Rectangle((x0_ + 0.4 + i, y0_ + 0.3), 1, 0.12, facecolor="black" if i % 2 == 0 else "white", edgecolor="black", zorder=12))
    ax.text(x0_ + 0.4, y0_ + 0.55, "0", fontsize=7); ax.text(x0_ + 5.4, y0_ + 0.55, "5 m", fontsize=7)
    ax.annotate("N", xy=(x1_ - 0.6, y1_ - 0.4), xytext=(x1_ - 0.6, y1_ - 1.4), ha="center", fontsize=10, weight="bold",
                arrowprops=dict(arrowstyle="-|>", lw=1.5), zorder=12)
    # legenda e notas
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    leg = [Patch(fc=_COR["painel"], ec="black", label=f"{eq.get('nome') or 'Painel do filtro'} {_n(eq['L'] * 1000, 0)} × {_n(eq['P'] * 1000, 0)} mm, H {_n(eq['H'] * 1000, 0)} mm"),
           Patch(fc=_COR["frente"], alpha=0.35, hatch="//", label=f"Livre na frente (entrada de ar, porta{'' if eq.get('tipo') == 'senoidal' else ', retirada de módulo'}) ≥ {_n(lay['df'], 2)} m"),
           Patch(fc=_COR["tras"], alpha=0.35, hatch="\\\\", label=f"Livre atrás ({'saída de ar quente' if eq.get('ar') in (None, 'frente_tras', 'porta_tras') else 'acesso'}{', porta traseira' if lay['porta_tras'] else ''}) ≥ {_n(lay['dt'], 2)} m"),
           Patch(fc="#f1c40f", alpha=0.3, hatch="..", label=f"Corredor do {lay['qgbt'].get('id', 'QGBT')} existente mantido livre ({_n(_v('qgbt_frente_m'), 2)} m)"),
           Line2D([], [], color=_COR["forca"], lw=3, label=f"Alimentadores de força ({'canaleta no piso' if lay['tipo_rota'] == 'piso' else 'leito aéreo'})"),
           Line2D([], [], color=_COR["pe"], lw=1.2, label="Condutor de proteção PE (mesma rota)"),
           Line2D([], [], color=_COR["tc"], lw=1.6, ls="--", label="Cabos dos TCs/comunicação (eletroduto de aço separado)")]
    if eq.get("arco_m"):
        leg.append(Line2D([], [], color=_COR["arco"], ls="--", label=f"Fronteira de arco {_n(eq['arco_m'], 2)} m (IEEE 1584)"))
    if lay["can"].get("eixo"):
        leg.append(Patch(fc=_COR["exist"], alpha=0.35, label="Canaleta existente (planta do cliente)"))
    axl = fig.add_axes([0.04, 0.01, 0.92, 0.34] if retrato else [0.72, 0.07, 0.26, 0.88]); axl.axis("off")
    axl.legend(handles=leg, loc="upper left", fontsize=7 if retrato else 8, frameon=True, title="Legenda", title_fontsize=8 if retrato else 9)
    linhas = [titulo, "", "Fundo: " + str((cfg.get("planta") or {}).get("titulo", "planta do cliente")) + " (clareada)",
              f"Sistema de coordenadas do projeto em m; origem no canto do {lay['qgbt'].get('id', 'QGBT')}.", ""]
    for r in lay["rotas"]:
        linhas.append(f"{r['tag'] or 'Alimentador'}: ≈ {_n(r['L_cabo'], 1)} m de cabo"
                      + (f"; canaleta nova ≈ {_n(r['nova'], 1)} m" if r["nova"] > 0.05 else ""))
    if lay["rota_tc"]:
        linhas.append(f"TCs → painel: ≈ {_n(lay['rota_tc']['L'], 1)} m")
    if lay["alt"]:
        linhas.append(f"Alternativa {'aérea' if lay['alt_tipo'] == 'aerea' else 'no piso'}: ≈ {_n(max(a['L_cabo'] for a in lay['alt']), 1)} m")
    linhas += ["", "Comprimentos medidos na planta – confirmar na vistoria.", "Afastamentos: IEC 60364-7-729; separação força ×",
               "sinal: IEC 60364-4-44 §444.6.2; fronteira de arco: IEEE 1584."]
    if retrato:
        axl.text(0.0, 0.42, "\n".join(linhas[2:]), fontsize=7, va="top", family="DejaVu Sans")
    else:
        axl.text(0.0, 0.40, "\n".join(linhas), fontsize=8, va="top", family="DejaVu Sans")
    if arq_pdf:
        fig.savefig(arq_pdf)
    fig.savefig(arq_png, dpi=150 if retrato else 110)
    plt.close(fig)
    return arq_pdf, arq_png


def desenhar_corte(lay, arq_png):
    """Corte transversal pelo centro do painel, perpendicular à frente: QGBT, painel, parede, rota e zonas livres."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    eq, q = lay["eq"], lay["qgbt"]
    dx, dy = _DIR[lay["frente"]]
    b = lay["pegada"].bounds
    eixo = 0 if dx else 1                                     # coordenada ao longo do corte
    s0, s1 = (b[0], b[2]) if eixo == 0 else (b[1], b[3])
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.add_patch(Rectangle((s0, 0), s1 - s0, eq["H"], fc=_COR["painel"], ec="black", lw=1.5))
    ax.text((s0 + s1) / 2, eq["H"] / 2, rotulo(eq), ha="center", va="center", rotation=90, fontsize=9, weight="bold")
    qr = q["ret"]
    qs0, qs1 = (qr[0], qr[2]) if eixo == 0 else (qr[1], qr[3])
    _cc = lay["pegada"].centroid                               # v1.59.0: o QGBT está na linha do corte?
    _no_corte = (qr[1] <= _cc.y <= qr[3]) if eixo == 0 else (qr[0] <= _cc.x <= qr[2])
    if _no_corte:
        ax.add_patch(Rectangle((qs0, 0), qs1 - qs0, float(q.get("h", 2.2)), fc=_COR["qgbt"], ec="black", lw=1.2, zorder=1))
        ax.text((qs0 + qs1) / 2, float(q.get("h", 2.2)) / 2, q.get("id", "QGBT"), ha="center", va="center", rotation=90, fontsize=7)
    else:                                                      # fora do corte (ao lado): só o contorno, ao fundo
        ax.add_patch(Rectangle((qs0, 0), qs1 - qs0, float(q.get("h", 2.2)), fc="none", ec="#7f8c8d", lw=0.9, ls="--", zorder=0))
        ax.text((qs0 + qs1) / 2, float(q.get("h", 2.2)) + 0.12, f"{q.get('id', 'QGBT')} (ao lado, fora do corte)", ha="center",
                va="bottom", fontsize=7, color="#7f8c8d")
    fr = s1 if (dx > 0 or dy > 0) else s0
    tr = s0 if (dx > 0 or dy > 0) else s1
    sgn = 1 if (dx > 0 or dy > 0) else -1
    ax.add_patch(Rectangle((min(fr, fr + sgn * lay["df"]), 0), lay["df"], 2.0, fc=_COR["frente"], alpha=0.18, hatch="//", ec=_COR["frente"]))
    ax.add_patch(Rectangle((min(tr, tr - sgn * lay["dt"]), 0), lay["dt"], 2.0, fc=_COR["tras"], alpha=0.18, hatch="\\\\", ec=_COR["tras"]))
    _xw = tr - sgn * lay["d_tras"] if lay["d_tras"] is not None else None
    if _xw is not None and not (_no_corte and qs0 - 0.05 <= _xw <= qs1 + 0.05):   # v1.59.0: o obstáculo atrás é o próprio quadro
        xw = _xw
        ax.add_patch(Rectangle((xw - sgn * 0.0 - (0.25 if sgn > 0 else 0), -0.6), 0.25, 4.5, fc="#bdc3c7", ec="black", hatch="xx"))
    for k in range(3):                                       # setas do ar
        z = 0.6 + k * 0.6
        ax.annotate("", xy=(fr - sgn * 0.02, z), xytext=(fr + sgn * 0.45, z), arrowprops=dict(arrowstyle="-|>", color=_COR["frente"], lw=1.5))
        if eq.get("ar") != "teto":                           # v1.59.0: exaustão pelo teto não sai por trás
            ax.annotate("", xy=(tr - sgn * 0.45, z + 0.15), xytext=(tr - sgn * 0.02, z), arrowprops=dict(arrowstyle="-|>", color=_COR["tras"], lw=1.5))
    _xs = (s0 + s1) / 2 if eq.get("ar") == "teto" else tr - sgn * 0.3
    ax.annotate("", xy=(_xs, eq["H"] + 0.6), xytext=(_xs, eq["H"] - 0.2),
                arrowprops=dict(arrowstyle="-|>", color=_COR["tras"], lw=1.2 if eq.get("ar") != "teto" else 2, ls="--"))
    r = lay["rotas"][0] if lay["rotas"] else None
    if r:
        if lay["tipo_rota"] == "aerea":
            zl = r["pts"][1][2]
            ax.add_patch(Rectangle((min(qs0, s0) - 0.3, zl - 0.05), abs(max(qs1, s1) - min(qs0, s0)) + 0.6, 0.1, fc=_COR["forca"], alpha=0.5))
            ax.text(min(qs0, s0), zl + 0.12, f"leito de força + PE a {_n(zl, 1)} m", fontsize=8, color=_COR["forca"])
            if lay["rota_tc"]:
                zt = lay["rota_tc"]["pts"][1][2]
                ax.plot([min(qs0, s0) - 0.3, max(qs1, s1) + 0.3], [zt, zt], color=_COR["tc"], lw=2, ls="--")
                ax.text(max(qs1, s1), zt - 0.2, "eletroduto de aço – TCs", fontsize=8, color=_COR["tc"], ha="right")
        else:
            zc = r["pts"][1][2]
            ax.add_patch(Rectangle((min(qs0, s0) - 0.2, zc - 0.05), abs(max(qs1, s1) - min(qs0, s0)) + 0.4, abs(zc) + 0.05,
                                   fc=_COR["exist"], alpha=0.3, ec="black"))
            ax.text(min(qs0, s0), zc - 0.15, f"canaleta no piso (prof. {_n(abs(zc), 1)} m): força + PE; {'PTC' if eq.get('tipo') == 'senoidal' else 'TCs'} em eletroduto de aço", fontsize=8)
    xs_ = [qs0, qs1, s0, s1, fr + sgn * lay["df"], tr - sgn * (lay["d_tras"] or lay["dt"])]
    ax.set_xlim(min(xs_) - 0.6, max(xs_) + 0.6)
    ax.axhline(0, color="black", lw=1.5)
    ax.set_xlabel("m (planta)"); ax.set_ylabel("altura (m)")
    ax.set_aspect("equal"); ax.set_ylim(-0.8, 4.0)
    ax.set_title("Corte pelo centro do painel – espaços livres e circulação do ar", fontsize=10)
    fig.tight_layout(); fig.savefig(arq_png, dpi=120); plt.close(fig)
    return arq_png


def render_3d(lay, arq_png, vista="iso"):
    """Vista 3D realista (pyvista, sem janela): piso, paredes, QGBT, obstáculos, painel, rotas e zonas livres."""
    import pyvista as pv
    from shapely.geometry import box
    pv.OFF_SCREEN = True
    eq, q = lay["eq"], lay["qgbt"]
    p = pv.Plotter(off_screen=True, window_size=(1600, 1100))
    p.set_background("white")
    ar = lay["area"]
    bx0, by0, bx1, by1 = ar.bounds
    for o in lay["obst"] + [dict(q, id=q.get("id", "QGBT"))]:
        x0, y0, x1, y1 = o["ret"]
        h = float(o.get("h", 2.2))
        p.add_mesh(pv.Box(bounds=(x0, x1, y0, y1, 0, h)), color=o.get("cor", "#e8e4d8"), show_edges=True, edge_color="#777777")
        p.add_point_labels([((x0 + x1) / 2, (y0 + y1) / 2, h + 0.15)], [o.get("id", "")], font_size=14, text_color="black",
                           shape_opacity=0.0, show_points=False, always_visible=True)
    gx0, gy0, gx1, gy1 = [min(bx0, *(o["ret"][0] for o in lay["obst"] + [q])) - 0.5, min(by0, *(o["ret"][1] for o in lay["obst"] + [q])) - 0.5,
                          max(bx1, *(o["ret"][2] for o in lay["obst"] + [q])) + 0.5, max(by1, *(o["ret"][3] for o in lay["obst"] + [q])) + 0.5]
    p.add_mesh(pv.Box(bounds=(gx0, gx1, gy0, gy1, -0.05, 0)), color="#d5d8dc", opacity=0.45)
    for seg in (lay["cfg"].get("paredes_m") or []):
        (a, b_) = seg
        ln = math.dist(a, b_)
        if ln < 0.05:
            continue
        cx, cy = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
        horiz = abs(b_[1] - a[1]) < abs(b_[0] - a[0])
        p.add_mesh(pv.Box(bounds=((min(a[0], b_[0]), max(a[0], b_[0]), cy - 0.1, cy + 0.1, 0, 3.5) if horiz else
                                  (cx - 0.1, cx + 0.1, min(a[1], b_[1]), max(a[1], b_[1]), 0, 3.5))), color="#f2f3f4", opacity=0.35)
    pb = lay["pegada"].bounds
    p.add_mesh(pv.Box(bounds=(pb[0], pb[2], pb[1], pb[3], 0, eq["H"])), color="#c9c2a8", show_edges=True, edge_color="#333333")
    p.add_point_labels([((pb[0] + pb[2]) / 2, (pb[1] + pb[3]) / 2, eq["H"] + 0.25)], [rotulo(eq).upper()], font_size=18, text_color="#7b241c",
                       shape_opacity=0.0, show_points=False, always_visible=True)
    for g, cor in ((lay["zona_frente"], _COR["frente"]), (lay["zona_tras"], _COR["tras"])):
        zb = g.bounds
        p.add_mesh(pv.Box(bounds=(zb[0], zb[2], zb[1], zb[3], 0, 2.0)), color=cor, opacity=0.18)
    for k, r in enumerate(lay["rotas"]):
        pts = [(x, y + 0.12 * k, z) for x, y, z in r["pts"]]
        p.add_mesh(pv.Spline(pts, 200).tube(radius=0.05), color=_COR["forca"])
        p.add_mesh(pv.Spline([(x + 0.07, y + 0.07, z) for x, y, z in pts], 200).tube(radius=0.015), color=_COR["pe"])
    if lay["rota_tc"]:
        p.add_mesh(pv.Spline(lay["rota_tc"]["pts"], 200).tube(radius=0.02), color=_COR["tc"])
    if lay["can"].get("eixo"):
        from shapely.geometry import LineString
        g = LineString(lay["can"]["eixo"]).buffer(float(lay["can"].get("largura", 0.6)) / 2, cap_style=2)
        zb = g.bounds
        p.add_mesh(pv.Box(bounds=(zb[0], zb[2], zb[1], zb[3], -0.42, -0.02)), color="#7f8c8d", opacity=0.5)
    c = lay["pegada"].centroid
    if vista == "iso":
        # de dentro da sala: do ponto da área livre mais longe do painel, no alto, olhando o meio entre o painel e o QGBT
        qc = box(*q["ret"]).centroid
        far = max(ar.exterior.coords, key=lambda p_: math.dist(p_, (c.x, c.y)))
        fx, fy = (c.x + qc.x) / 2, (c.y + qc.y) / 2
        ux, uy = far[0] - fx, far[1] - fy
        k_ = 10.0 / max(math.hypot(ux, uy), 1e-6)
        p.camera_position = [(fx + ux * k_ + 1.5, fy + uy * k_, 7.0), (fx, fy, 0.4), (0, 0, 1)]
    else:
        p.camera_position = [(c.x - 0.3, c.y + 0.1, 14), (c.x - 0.3, c.y + 0.1, 0), (0, 1, 0)]
    p.add_axes()
    p.screenshot(arq_png)
    p.close()
    return arq_png


def foto_anotada(lay, cfg_foto, origem_zip, arq_png):
    """Fotomontagem: com ≥ 4 pontos medidos ([u, v, x, y, z]) projeta o painel na foto (solvePnP); sem eles, só anota a área."""
    import numpy as np
    from PIL import Image, ImageOps, ImageDraw
    try:
        if origem_zip and origem_zip.lower().endswith(".zip"):
            with zipfile.ZipFile(origem_zip) as z:
                im = Image.open(io.BytesIO(z.read(cfg_foto["arquivo"])))
                im.load()
        else:
            im = Image.open(cfg_foto["arquivo"])
    except Exception:                                    # noqa: BLE001
        return None, "foto não encontrada"
    im = ImageOps.exif_transpose(im).convert("RGB")
    W, H = im.size
    pts = cfg_foto.get("pontos") or []
    dr = ImageDraw.Draw(im, "RGBA")
    if len(pts) >= 4:
        import cv2
        ex = im.getexif() if hasattr(im, "getexif") else {}
        f35 = float(cfg_foto.get("f35") or 26)
        f = f35 / 43.27 * math.hypot(W, H) * float(cfg_foto.get("crop", 1.0))
        K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]], float)
        obj = np.array([p[2:5] for p in pts], float)
        img = np.array([p[0:2] for p in pts], float)
        ok, rv, tv = cv2.solvePnP(obj, img, K, None, flags=cv2.SOLVEPNP_ITERATIVE)
        pr, _ = cv2.projectPoints(obj, rv, tv, K, None)
        err = float(np.sqrt(np.mean(np.sum((pr.reshape(-1, 2) - img) ** 2, axis=1))))
        b = lay["pegada"].bounds
        Hh = lay["eq"]["H"]
        V = np.array([(b[0], b[1], 0), (b[2], b[1], 0), (b[2], b[3], 0), (b[0], b[3], 0),
                      (b[0], b[1], Hh), (b[2], b[1], Hh), (b[2], b[3], Hh), (b[0], b[3], Hh)], float)
        uv, _ = cv2.projectPoints(V, rv, tv, K, None)
        uv = [tuple(map(float, u)) for u in uv.reshape(-1, 2)]
        for face in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            dr.polygon([uv[i] for i in face], fill=(201, 194, 168, 150), outline=(60, 60, 60, 255))
        msg = f"fotomontagem por {len(pts)} pontos medidos (erro médio {err:.0f} px)"
    else:
        msg = ("posição proposta conforme a planta; fotomontagem em escala exige 4 pontos de referência "
               "medidos na vistoria")
    fs = max(18, W // 45)
    try:
        from PIL import ImageFont
        fnt = ImageFont.truetype("arial.ttf", fs)
    except Exception:                                    # noqa: BLE001
        fnt = None
    for (u, v, txt) in (cfg_foto.get("rotulos") or []):
        dr.rectangle([u - 6, v - 6, u + 6, v + 6], fill=(192, 57, 43, 255))
        dr.text((u + 12, v - fs // 2), txt, fill=(192, 57, 43, 255), font=fnt,
                stroke_width=3, stroke_fill=(255, 255, 255, 255))
    dr.rectangle([0, H - fs * 2 - 10, W, H], fill=(255, 255, 255, 200))
    dr.text((10, H - fs * 2), msg, fill=(0, 0, 0, 255), font=fnt)
    im.thumbnail((1400, 1400))
    im.save(arq_png)
    return arq_png, msg


def exportar_dxf(lay, arq):
    """DXF (mm) com as camadas do layout para a instaladora sobrepor ao DWG do cliente."""
    import ezdxf
    d = ezdxf.new("R2018", setup=True)
    d.units = ezdxf.units.MM
    m = d.modelspace()
    for nome, cor in (("FILTRO", 2), ("LIVRE_FRENTE", 3), ("LIVRE_TRAS", 1), ("CORREDOR_QGBT", 50), ("ROTA_FORCA", 1),
                      ("ROTA_PE", 3), ("ROTA_SINAL", 5), ("CANALETA", 8), ("EXISTENTE", 9), ("TEXTO", 7)):
        d.layers.add(nome, color=cor)
    k = 1000.0

    def pl(g, layer):
        m.add_lwpolyline([(x * k, y * k) for x, y in g.exterior.coords], close=True, dxfattribs={"layer": layer})
    pl(lay["pegada"], "FILTRO")
    pl(lay["zona_frente"], "LIVRE_FRENTE")
    pl(lay["zona_tras"], "LIVRE_TRAS")
    pl(lay["zona_qgbt"], "CORREDOR_QGBT")
    from shapely.geometry import box
    for o in lay["obst"] + [lay["qgbt"]]:
        pl(box(*o["ret"]), "EXISTENTE")
        m.add_text(o.get("id", ""), height=120, dxfattribs={"layer": "TEXTO"}).set_placement((o["ret"][0] * k, (o["ret"][3] + 0.1) * k))
    for r in lay["rotas"]:
        m.add_polyline3d([(x * k, y * k, z * k) for x, y, z in r["pts"]], dxfattribs={"layer": "ROTA_FORCA"})
        m.add_polyline3d([((x + 0.05) * k, (y + 0.05) * k, z * k) for x, y, z in r["pts"]], dxfattribs={"layer": "ROTA_PE"})
    if lay["rota_tc"]:
        m.add_polyline3d([(x * k, y * k, z * k) for x, y, z in lay["rota_tc"]["pts"]], dxfattribs={"layer": "ROTA_SINAL"})
    if lay["can"].get("eixo"):
        m.add_lwpolyline([(x * k, y * k) for x, y in lay["can"]["eixo"]], dxfattribs={"layer": "CANALETA"})
    g_ = lay.get("g")
    if g_:                                               # v1.56.1: leitos com a largura, eletroduto dos TCs e giro das portas
        from shapely.geometry import LineString as _LS
        from . import instalacao_bim as IB
        for nm, cor in (("LEITO", 8), ("PORTAS", 30)):
            if nm not in d.layers:
                d.layers.add(nm, color=cor)
        for fd in g_["feeders"]:
            if len(fd["leito"]) >= 2:
                pl(_LS(fd["leito"]).buffer(fd["W"] / 2, cap_style=2, join_style=2), "LEITO")
                c_ = _LS(fd["leito"]).centroid
                m.add_text(f"LEITO {fd['W'] * 1000:.0f} {fd['tag']}", height=60, dxfattribs={"layer": "TEXTO"}).set_placement((c_.x * k, c_.y * k))
        if g_["tc"]:
            m.add_polyline3d([(x * k, y * k, z * k) for x, y, z in g_["tc"]["pts"]], dxfattribs={"layer": "ROTA_SINAL"})
        for (cx_, cy_, r_, a0, a1, _c) in IB.arcos_portas(lay, g_):
            m.add_arc((cx_ * k, cy_ * k), r_ * k, math.degrees(a0), math.degrees(a1), dxfattribs={"layer": "PORTAS"})
    c = lay["pegada"].centroid
    m.add_text(f"{rotulo(lay['eq']).upper()} {lay['eq']['L'] * 1000:.0f}x{lay['eq']['P'] * 1000:.0f} H{lay['eq']['H'] * 1000:.0f}", height=100,
               dxfattribs={"layer": "TEXTO"}).set_placement((c.x * k, c.y * k))
    d.saveas(arq)
    return arq


def exportar_ifc(lay, arq, projeto="Instalação do filtro"):
    """IFC4 mínimo (texto STEP): projeto/sítio/edifício/pavimento + painel, equipamentos existentes, rotas e zonas livres como
    IfcBuildingElementProxy com sólido extrudado (caixas) – abre em visualizadores BIM (BIMvision, Navisworks, Revit)."""
    import time
    import uuid
    lin = []
    n = [0]

    def e(t):
        n[0] += 1
        lin.append(f"#{n[0]}={t};")
        return f"#{n[0]}"

    def gid():
        import base64
        return "'" + base64.b64encode(uuid.uuid4().bytes, b"_$").decode()[:22] + "'"
    pers = e("IFCPERSON($,$,'Electric Service',$,$,$,$,$)")
    org = e("IFCORGANIZATION($,'Electric Service',$,$,$)")
    po = e(f"IFCPERSONANDORGANIZATION({pers},{org},$)")
    app = e(f"IFCAPPLICATION({org},'1.56.0','Plataforma FSEN','FSEN')")
    own = e(f"IFCOWNERHISTORY({po},{app},$,.ADDED.,$,$,$,{int(time.time())})")
    o0 = e("IFCCARTESIANPOINT((0.,0.,0.))")
    dz = e("IFCDIRECTION((0.,0.,1.))")
    dxx = e("IFCDIRECTION((1.,0.,0.))")
    ax0 = e(f"IFCAXIS2PLACEMENT3D({o0},{dz},{dxx})")
    ctx = e(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,{ax0},$)")
    u1 = e("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    u2 = e("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
    u3 = e("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)")
    ua = e(f"IFCUNITASSIGNMENT(({u1},{u2},{u3}))")
    prj = e(f"IFCPROJECT({gid()},{own},'{projeto}',$,$,$,$,({ctx}),{ua})")
    lp0 = e(f"IFCLOCALPLACEMENT($,{ax0})")
    site = e(f"IFCSITE({gid()},{own},'Local',$,$,{lp0},$,$,.ELEMENT.,$,$,$,$,$)")
    bld = e(f"IFCBUILDING({gid()},{own},'Subestação',$,$,{lp0},$,$,.ELEMENT.,$,$,$)")
    sto = e(f"IFCBUILDINGSTOREY({gid()},{own},'Piso',$,$,{lp0},$,$,.ELEMENT.,0.)")
    e(f"IFCRELAGGREGATES({gid()},{own},$,$,{prj},({site}))")
    e(f"IFCRELAGGREGATES({gid()},{own},$,$,{site},({bld}))")
    e(f"IFCRELAGGREGATES({gid()},{own},$,$,{bld},({sto}))")
    elems = []

    def caixa(nome, x0, y0, z0, x1, y1, z1, tipo="IFCBUILDINGELEMENTPROXY"):
        if x1 - x0 < 1e-3 or y1 - y0 < 1e-3 or z1 - z0 < 1e-3:
            return
        pc = e(f"IFCCARTESIANPOINT(({x0:.4f},{y0:.4f},{z0:.4f}))")
        a3 = e(f"IFCAXIS2PLACEMENT3D({pc},{dz},{dxx})")
        lp = e(f"IFCLOCALPLACEMENT({lp0},{a3})")
        p2 = e(f"IFCCARTESIANPOINT(({(x1 - x0) / 2:.4f},{(y1 - y0) / 2:.4f}))")
        a2 = e(f"IFCAXIS2PLACEMENT2D({p2},$)")
        prof = e(f"IFCRECTANGLEPROFILEDEF(.AREA.,$,{a2},{x1 - x0:.4f},{y1 - y0:.4f})")
        sol = e(f"IFCEXTRUDEDAREASOLID({prof},{ax0},{dz},{z1 - z0:.4f})")
        rep = e(f"IFCSHAPEREPRESENTATION({ctx},'Body','SweptSolid',({sol}))")
        ps = e(f"IFCPRODUCTDEFINITIONSHAPE($,$,({rep}))")
        el = e(f"{tipo}({gid()},{own},'{nome}',$,$,{lp},{ps},$,$)")
        elems.append(el)
    b = lay["pegada"].bounds
    caixa(lay["eq"].get("nome") or "Painel do filtro", b[0], b[1], 0, b[2], b[3], lay["eq"]["H"])
    for o in lay["obst"] + [lay["qgbt"]]:
        x0, y0, x1, y1 = o["ret"]
        caixa(str(o.get("id", "existente")).replace("'", ""), x0, y0, 0, x1, y1, float(o.get("h", 2.2)))
    for nm, g in (("Livre na frente", lay["zona_frente"]), ("Livre atrás", lay["zona_tras"])):
        zb = g.bounds
        caixa(nm, zb[0], zb[1], 0, zb[2], zb[3], 2.0)

    def tubo(nome, pts, r):
        for (x0, y0, z0), (x1, y1, z1) in zip(pts[:-1], pts[1:]):
            caixa(nome, min(x0, x1) - r, min(y0, y1) - r, min(z0, z1) - r, max(x0, x1) + r, max(y0, y1) + r, max(z0, z1) + r)
    for r in lay["rotas"]:
        tubo(f"Alimentador {r['tag']}".strip(), r["pts"], 0.05)
    g_ = lay.get("g")
    if g_:                                               # v1.56.1: leitos (caixa por trecho) e eletroduto pela geometria construtiva
        from . import instalacao_bim as IB
        for fd in g_["feeders"]:
            for a_, b_ in IB._segs_h(fd["leito"]):
                bb = IB._caixa_seg(a_, b_, fd["W"], g_["z_leito"], g_["z_leito"] + IB.H_LEITO, ext=fd["W"] / 2)
                caixa(f"Leito {fd['W'] * 1000:.0f} mm {fd['tag']}", bb[0], bb[2], bb[4], bb[1], bb[3], bb[5])
        if g_["tc"]:
            tubo("Eletroduto de aço 1\" TCs", [p for p in g_["tc"]["pts"][::3]] + [g_["tc"]["pts"][-1]], g_["tc"]["d"] / 2)
    elif lay["rota_tc"]:
        tubo("Eletroduto TCs", lay["rota_tc"]["pts"], 0.02)
    e(f"IFCRELCONTAINEDINSPATIALSTRUCTURE({gid()},{own},$,$,({','.join(elems)}),{sto})")
    cab = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');\n"
           f"FILE_NAME('{os.path.basename(arq)}','{time.strftime('%Y-%m-%dT%H:%M:%S')}',('Electric Service'),('Electric Service'),"
           "'Plataforma FSEN','Plataforma FSEN','');\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n")
    with open(arq, "w", encoding="utf-8") as fh:
        fh.write(cab + "\n".join(lin) + "\nENDSEC;\nEND-ISO-10303-21;\n")
    return arq


def gerar(ped, res, pn, pasta, cod, log=print, eq=None, cfg=None):
    """Gera os arquivos de localização/rotas em `pasta` e devolve o layout com os caminhos (ou None sem dados de planta).
    cfg: v1.59.0 – outro local (ex.: cfg_generico) quando o pedido não traz a planta."""
    cfg = cfg or cfg_de(ped)
    if not cfg:
        return None
    eq = eq or equipamento_ahf(ped, res, pn)
    lay = calcular(cfg, eq)
    if not lay.get("ok"):
        log(f"   Localização do painel: {lay.get('motivo')}")
        return lay
    os.makedirs(pasta, exist_ok=True)
    _cli = getattr(ped, "cliente", "") or (ped.get("cliente", "") if isinstance(ped, dict) else "")
    tit = (f"Localização do painel e rotas de instalação – {_cli} – {cod}"
           + (" – LOCAL ILUSTRATIVO (PREMISSA)" if cfg.get("generico") else ""))
    arqs = {}
    try:                                                 # v1.56.1: geometria construtiva (leitos, cabos, eletroduto, portas)
        from . import instalacao_bim as IB
        lay["g"] = IB.geometria(lay)
    except Exception as ex:                              # noqa: BLE001
        import traceback
        log(f"   (geometria BIM não montada: {type(ex).__name__}: {ex})\n{traceback.format_exc()[-500:]}")
    arqs["planta_pdf"], arqs["planta_png"] = desenhar_planta(lay, os.path.join(pasta, f"Instalacao_Planta_{cod}.pdf"),
                                                             os.path.join(pasta, f"_planta_A3_{cod}.png"), tit)
    _, arqs["planta_png"] = desenhar_planta(lay, None, os.path.join(pasta, f"_planta_{cod}.png"), tit, retrato=True)
    arqs["corte_png"] = desenhar_corte(lay, os.path.join(pasta, f"_corte_{cod}.png"))
    try:
        if lay.get("g"):
            for k_, v_ in IB.gerar(lay, pasta, cod, log).items():
                if k_ != "geo":
                    arqs["bim_" + k_] = v_
        else:
            arqs["iso_png"] = render_3d(lay, os.path.join(pasta, f"_3d_iso_{cod}.png"), "iso")
    except Exception as ex:                              # noqa: BLE001
        log(f"   (3D da instalação não gerado: {type(ex).__name__}: {ex})")
    if cfg.get("foto"):
        try:
            fo = (getattr(ped, "fotos_campo", None) or {}).get("origem", "")
            arqs["foto_png"], arqs["foto_msg"] = foto_anotada(lay, cfg["foto"], fo, os.path.join(pasta, f"_foto_local_{cod}.png"))
        except Exception as ex:                          # noqa: BLE001
            log(f"   (foto do local não anotada: {type(ex).__name__}: {ex})")
    arqs["dxf"] = exportar_dxf(lay, os.path.join(pasta, f"Instalacao_Layout_{cod}.dxf"))
    arqs["ifc"] = exportar_ifc(lay, os.path.join(pasta, f"Instalacao_Modelo_BIM_{cod}.ifc"), tit)
    lay["arquivos"] = arqs
    lay["verificacoes"] = verificacoes(lay)
    log(f"   Localização do painel: frente {lay['frente']}, " + "; ".join(f"{r['tag']} {r['L_cabo']:.1f} m" for r in lay["rotas"])
        + (f"; TCs {lay['rota_tc']['L']:.1f} m" if lay["rota_tc"] else "") + f" – {len(lay['verificacoes'])} verificações")
    return lay
