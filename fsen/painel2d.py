"""Painel 2D de montagem (v1.25.0) – vistas ortogonais vetoriais COTADAS geradas do MESMO modelo do painel 3D
(painel3d.modelo): frontal sem porta, traseira sem porta, lateral em corte e topo. PDF A3 + DXF (camadas por função).
O 2D e o 3D nunca divergem: são a mesma lista de peças (medidas de catálogo / FEM). Cotas de posição de cada fileira e
de cada coluna para o montador conferir (REQ-PNL-011/016).
"""
from __future__ import annotations

import math
import os

COR_2D = {"estrutura": (0.45, 0.45, 0.45), "placa": (0.78, 0.39, 0.12), "frente": (0.1, 0.1, 0.1), "tras": (0.1, 0.1, 0.1),
          "base": (0.2, 0.2, 0.2), "teto": (0.5, 0.5, 0.5)}


def _bbox_malha(pc):
    pts = [q for f, _h in pc["faces"] for q in f]
    return [min(q[k] for q in pts) for k in range(3)], [max(q[k] for q in pts) for k in range(3)]


def _caixas(m, grupos):
    """Peças como retângulos 3D (x0,x1,y0,y1,z0,z1,grupo,cor) – cilindros e malhas pelo envelope, tubos como polilinhas."""
    bx, tubos = [], []
    for pc in m["pecas"]:
        g = pc.get("g")
        if g not in grupos:
            continue
        t = pc["t"]
        if t == "caixa":
            bx.append((pc["x"], pc["x"] + pc["L"], pc["y"], pc["y"] + pc["P"], pc["z"], pc["z"] + pc["A"], g, pc.get("cor"), "r"))
        elif t == "cil":
            r = pc["D"] / 2
            if pc.get("eixo", "z") == "z":
                bx.append((pc["x"] - r, pc["x"] + r, pc["y"] - r, pc["y"] + r, pc["z"], pc["z"] + pc["A"], g, pc.get("cor"), "cz"))
            else:
                bx.append((pc["x"] - r, pc["x"] + r, pc["y"] - pc["A"], pc["y"], pc["z"] - r, pc["z"] + r, g, pc.get("cor"), "cy"))
        elif t == "malha":
            mn, mx = _bbox_malha(pc)
            bx.append((mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], g, pc.get("cor"), "r"))
        elif t == "tubo":
            tubos.append((pc["pts"], g, pc.get("cor"), pc["D"]))
    return bx, tubos


VISTAS2D = {
    "frontal": dict(eixo=("x", "z"), grupos={"estrutura", "base", "placa", "frente"}, titulo="VISTA FRONTAL (sem porta) – placa: frente"),
    "traseira": dict(eixo=("x", "z"), grupos={"estrutura", "base", "placa", "tras"}, titulo="VISTA TRASEIRA (sem porta) – reatores e barramento",
                     espelho=True),
    "lateral": dict(eixo=("y", "z"), grupos={"estrutura", "base", "placa", "frente", "tras"}, titulo="VISTA LATERAL (corte) – frente à esquerda"),
    "topo": dict(eixo=("x", "y"), grupos={"estrutura", "base", "placa", "frente", "tras", "teto"}, titulo="VISTA DE TOPO (sem teto)"),
}
_IDX = {"x": (0, 1), "y": (2, 3), "z": (4, 5)}


def _proj(b, eixo):
    (a0, a1), (b0, b1) = _IDX[eixo[0]], _IDX[eixo[1]]
    return b[a0], b[a1], b[b0], b[b1]


def desenhar_vista(c, m, vista, ox, oy, esc, mm):
    v = VISTAS2D[vista]
    bx, tubos = _caixas(m, v["grupos"])
    W = m["W"]
    ordem = {"estrutura": 0, "base": 0, "placa": 1, "tras": 2, "frente": 3, "teto": 4}
    if vista == "lateral":
        bx = [b for b in bx if b[1] - b[0] < m["W"] * 0.95 or b[6] in ("placa", "estrutura", "base")]
    for b in sorted(bx, key=lambda b: ordem.get(b[6], 2)):
        u0, u1, w0, w1 = _proj(b, v["eixo"])
        if v.get("espelho"):
            u0, u1 = W - u1, W - u0
        c.setStrokeColorRGB(*COR_2D.get(b[6], (0.1, 0.1, 0.1)))
        c.setLineWidth(0.35 if b[6] in ("frente", "tras") else 0.6)
        x, y, w, h = ox + u0 * esc, oy + w0 * esc, (u1 - u0) * esc, (w1 - w0) * esc
        if (b[8] == "cz" and vista == "topo") or (b[8] == "cy" and vista in ("frontal", "traseira")):
            c.circle(x + w / 2, y + h / 2, min(w, h) / 2, stroke=1, fill=0)
        else:
            c.rect(x, y, w, h, stroke=1, fill=0)
    c.setLineWidth(0.5)
    for pts, g, cor, D in tubos:
        k0, k1 = _IDX[v["eixo"][0]][0] // 2, _IDX[v["eixo"][1]][0] // 2
        cor_rgb = (0.75, 0.1, 0.1) if (cor or "").lower() in ("#b0201c",) else ((0.45, 0.65, 0.2) if (cor or "").lower() == "#8bc34a"
                                                                               else ((0.75, 0.46, 0.2) if (cor or "").lower() == "#b87333" else (0.15, 0.15, 0.15)))
        c.setStrokeColorRGB(*cor_rgb)
        p = c.beginPath()
        for i, q in enumerate(pts):
            u, w_ = q[k0], q[k1]
            if v.get("espelho"):
                u = W - u
            (p.moveTo if i == 0 else p.lineTo)(ox + u * esc, oy + w_ * esc)
        c.drawPath(p, stroke=1, fill=0)
    c.setStrokeColorRGB(0, 0, 0)


def desenhar_rotulos(c, m, vista, ox, oy, esc, fs=5.5, lim=None):
    """v1.48.0 – tags (-Q1, -U1, X1…) das plaquetas do modelo 3D na vista frontal/traseira (fundo branco)."""
    v = VISTAS2D[vista]
    lado = "tras" if vista == "traseira" else "frente"
    W = m["W"]
    c.setFont("Helvetica-Bold", fs)
    ocup = []                                        # v1.53.1 (auditoria RFQ, achado 12): rótulos não se sobrepõem nem se cortam
    for pc in m["pecas"]:
        if pc.get("t") != "rotulo" or pc.get("g") != lado:
            continue
        u, w_ = pc["x"], pc["z"]
        if v.get("espelho"):
            u = W - u
        x, y = ox + u * esc, oy + w_ * esc
        txt = str(pc["txt"])
        lw = c.stringWidth(txt, "Helvetica-Bold", fs)
        x0_, x1_ = lim or (ox - 30, ox + W * esc + 30)                     # dentro da vista (ou da janela do detalhe)
        x = min(max(x, x0_ + lw / 2 + 2), x1_ - lw / 2 - 2)
        for k in range(12):
            r_ = (x - lw / 2 - 1, y - 1.2, x + lw / 2 + 1, y + fs + 0.4)
            if not any(r_[0] < q[2] and q[0] < r_[2] and r_[1] < q[3] and q[1] < r_[3] for q in ocup):
                break
            y -= fs + 2
        ocup.append((x - lw / 2 - 1, y - 1.2, x + lw / 2 + 1, y + fs + 0.4))
        c.setFillColorRGB(1, 1, 1)
        c.rect(x - lw / 2 - 1, y - 1.2, lw + 2, fs + 1.6, stroke=0, fill=1)
        c.setFillColorRGB(0.05, 0.05, 0.45)
        c.drawCentredString(x, y, txt)
    c.setFillColorRGB(0, 0, 0)


def _t2d(pt, en):
    """Texto no idioma do contexto (doc_mestre.LANG_ATIVO)."""
    try:
        from . import doc_mestre as _DM
        return en if getattr(_DM, "LANG_ATIVO", "pt") == "en" else pt
    except Exception:                                   # noqa: BLE001
        return pt


def _z_modulos(m):
    """Base (z) de cada módulo da vista frontal – corpo do módulo do modelo 3D (largura e altura do catálogo)."""
    md = m.get("md") or {}
    if not md.get("w"):
        return []
    zz = sorted({round(pc["z"]) for pc in m["pecas"] if pc.get("t") == "caixa" and pc.get("g") == "frente"
                 and abs(pc.get("L", 0) - md["w"]) < 1 and abs(pc.get("A", 0) - md["h"]) < 1 and pc.get("P", 0) > 100})
    return zz


def _n1(v):
    """Cota com 1 casa só quando há fração (578,5), vírgula no PT e ponto no EN."""
    t = f"{float(v):.1f}".rstrip("0").rstrip(".")
    try:
        from . import doc_mestre as _DM
        if getattr(_DM, "LANG_ATIVO", "pt") == "en":
            return t
    except Exception:
        pass
    return t.replace(".", ",")


def _cota(c, x0, y0, x1, y1, txt, off, mm, vertical=False):
    c.setLineWidth(0.3)
    if vertical:
        xx = x0 + off
        c.line(xx, y0, xx, y1); c.line(x0, y0, xx + 2, y0); c.line(x0, y1, xx + 2, y1)
        for yy, s in ((y0, 1), (y1, -1)):
            c.line(xx, yy, xx - 1.2, yy + 3 * s); c.line(xx, yy, xx + 1.2, yy + 3 * s)
        c.saveState(); c.translate(xx - 2, (y0 + y1) / 2); c.rotate(90); c.setFont("Helvetica", 6.5)
        c.drawCentredString(0, 0, txt); c.restoreState()
    else:
        yy = y0 + off
        c.line(x0, yy, x1, yy); c.line(x0, y0, x0, yy - 2); c.line(x1, y0, x1, yy - 2)
        for xx, s in ((x0, 1), (x1, -1)):
            c.line(xx, yy, xx + 3 * s, yy + 1.2); c.line(xx, yy, xx + 3 * s, yy - 1.2)
        c.setFont("Helvetica", 6.5)
        c.drawCentredString((x0 + x1) / 2, yy + 1.5, txt)


def _folha_barramento(c, m, mm, W_, H_):
    """v1.53.1 (auditoria RFQ, achado 12): corte e elevação do barramento vertical, cotados, com os números da memória de cálculo
    (IEC 60865-1 / NBR IEC 61439-1 §10.11) – passo entre fases, vão entre suportes, força no apoio, torques do catálogo."""
    B = m["barr"]
    b, e, nf, a, l = B["b"], B["e"], B["nf"], B["passo"], B["vao"]
    try:                                                   # idioma do contexto (doc_mestre.traduzindo('en') para o EN)
        from . import doc_mestre as _DM
        en = getattr(_DM, "LANG_ATIVO", "pt") == "en"
    except Exception:
        en = False
    T = (lambda pt, en_: en_ if en else pt)                # noqa: E731
    fases = ["L1", "L2", "L3", "N"][:nf]
    cores = {"L1": (0.45, 0.25, 0.1), "L2": (0.1, 0.1, 0.1), "L3": (0.5, 0.5, 0.5), "N": (0.2, 0.4, 0.8)}
    # ---- corte A-A (planta): barras com as faces largas voltadas, suporte isolante, distâncias
    s = 1.0 * mm                                           # escala 1:1
    X0, Y0 = 40 * mm, H_ - 115 * mm
    c.setFont("Helvetica-Bold", 10); c.drawString(X0, H_ - 30 * mm, T("CORTE A-A – barramento vertical visto de cima (escala 1:1)",
                                                                  "SECTION A-A – vertical busbar seen from above (scale 1:1)"))
    gw = (nf - 1) * a + e
    c.setFillColorRGB(0.48, 0.11, 0.11)
    c.rect(X0 - 4 * s, Y0 - 14 * s, gw * s + 8 * s, 14 * s, fill=1, stroke=0)          # suporte isolante (atrás das barras)
    c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica", 7)
    c.drawCentredString(X0 + gw * s / 2, Y0 - 9 * s, T("suporte isolante tripolar", "three-pole insulating support"))
    for k, f in enumerate(fases):
        xk = X0 + k * a * s
        c.setFillColorRGB(0.78, 0.47, 0.2); c.rect(xk, Y0, e * s, b * s, fill=1, stroke=1)
        c.setFillColorRGB(*cores[f]); c.setFont("Helvetica-Bold", 8); c.drawCentredString(xk + e * s / 2, Y0 + b * s + 3 * mm, f)
    c.setFillColorRGB(0, 0, 0)
    for k in range(nf - 1):
        _cota(c, X0 + (k * a + e / 2) * s, Y0 + b * s, X0 + ((k + 1) * a + e / 2) * s, Y0 + b * s, f"{a:.0f}", 9 * mm, mm)
    _cota(c, X0, Y0, X0 + e * s, Y0, f"{e:.0f}", -5 * mm, mm)
    _cota(c, X0, Y0, X0, Y0 + b * s, f"{b:.0f}", -6 * mm, mm, vertical=True)
    _cota(c, X0 + e * s, Y0 + b * s / 2, X0 + a * s, Y0 + b * s / 2, f"{a - e:.0f} " + T("livre", "clear"), 0, mm)
    # ---- elevação: suportes a cada l
    X1, Y1 = 200 * mm, 60 * mm
    hh = H_ - 110 * mm
    n_ap = 6
    e2 = min(hh / ((n_ap - 1) * l + 60), 0.9)
    c.setFont("Helvetica-Bold", 10); c.drawString(X1, H_ - 30 * mm, T(f"ELEVAÇÃO – suportes isolantes a cada {l:.0f} mm (máximo)",
                                                                  f"ELEVATION – insulating supports every {l:.0f} mm (maximum)"))
    for k, f in enumerate(fases):
        c.setFillColorRGB(0.78, 0.47, 0.2)
        c.rect(X1 + k * 14 * mm, Y1, 6 * mm, ((n_ap - 1) * l + 60) * e2, fill=1, stroke=1)
    c.setFillColorRGB(0.48, 0.11, 0.11)
    for j in range(n_ap):
        zz = Y1 + (30 + j * l) * e2
        c.rect(X1 - 4 * mm, zz - 1.5 * mm, (nf - 1) * 14 * mm + 14 * mm, 3 * mm, fill=1, stroke=0)
    c.setFillColorRGB(0, 0, 0)
    _cota(c, X1 + (nf - 1) * 14 * mm + 10 * mm, Y1 + 30 * e2, X1 + (nf - 1) * 14 * mm + 10 * mm, Y1 + (30 + l) * e2,
          f"{l:.0f}", 6 * mm, mm, vertical=True)
    # ---- quadro de dados (memória de cálculo)
    def v(x, n=1):
        return "–" if x is None else (f"{float(x):.{n}f}" if en else f"{float(x):.{n}f}".replace(".", ","))
    nb_ = B["n_barr"]
    if en:
        L = [("Bar", f"Cu-ETP {B['barra']} mm per phase" + (f", {B['I_adm']} A" if B.get("I_adm") else "")
              + (f"; {nb_} vertical busbars (one per feeder, insulating barrier between them)" if nb_ > 1 else "; 1 vertical busbar")),
             ("Phase spacing", f"{a:.0f} mm centre to centre, wide faces ({b:.0f} mm) facing each other; {a - e:.0f} mm clear"),
             ("Clearance", "≥ 8 mm to any earthed metal part (IEC 61439-1 table 1, Uimp 8 kV)"),
             ("Insulating supports", f"every {l:.0f} mm maximum; bending strength > {v(B['F_apoio'])} kN per support"),
             ("Short circuit at the panel", f"Isc {v(B['Ik'])} kA, peak {v(B['ip'], 0)} kA, cleared by the main breaker in {v(B['t_ms'], 0)} ms"),
             ("Stress in the bar", f"σ {v(B['sigma'], 0)} N/mm² ≤ {v(B['sigma_lim'], 0)} N/mm² – permissible peak {v(B['ip_adm'], 0)} kA "
              "(IEC 60865-1; Rp0.2 180 N/mm² ASSUMPTION – confirm on the bar certificate)"),
             ("Main breaker", (f"long-time setting Ir = {v(B['In_geral'], 0)} A (= In); " if B.get("In_geral") else "") + f"instantaneous setting Ii ≤ {v(B['Ii'])} kA" + (f"; CURRENT-LIMITING, peak ≤ {v(B['ip_adm'], 0)} kA" if B.get("limitador") else "")),
             ("Module power terminals", ("tightening " + ", ".join(f"{k_} {v_} N·m" for k_, v_ in B["torque"].items())
              + (" (manufacturer's IGBT-line manual – ASSUMPTION for the SiC module; final value in the module manual sent by Electric before "
                 "assembly)" if B.get("sic") else " (manufacturer manual)"))
              if B.get("torque") else "tightening per the module manufacturer manual"),
             ("Bar × bar / bar × lug joints", "module tap-offs: M8 × 25 flush-head press-in stud + M8 serrated flange nut DIN 6923, 20 N·m (assembly drawings); other joints: "
              "class 8.8 bolt with plain + conical washer DIN 6796; torque per DIN 43673 (M8 20 N·m, M10 40 N·m, "
              "M12 70 N·m) or the support/lug manufacturer's value – record in the routine test report and mark the bolt (IEC 61439-2 clause 11)"),
             ("Protection against contact", "insulating IP2X (IPXXB) cover over the full height, removable only with a tool (IEC 61439-1 §8.4.2)")]
    L = [("Barra", f"Cu-ETP {B['barra']} mm por fase" + (f", {B['I_adm']} A" if B.get("I_adm") else "")
          + (f"; {nb_} barramentos verticais (um por alimentador, barreira isolante entre eles)" if nb_ > 1 else "; 1 barramento vertical")),
         ("Afastamento entre fases", f"{a:.0f} mm centro a centro, faces largas ({b:.0f} mm) voltadas uma para a outra; {a - e:.0f} mm livres"),
         ("Distância de isolação", "≥ 8 mm de qualquer parte metálica aterrada (NBR IEC 61439-1 tab. 1, Uimp 8 kV)"),
         ("Suportes isolantes", f"a cada {l:.0f} mm no máximo; resistência à flexão > {v(B['F_apoio'])} kN por suporte"),
         ("Curto no ponto do painel", f"Icc {v(B['Ik'])} kA, crista {v(B['ip'], 0)} kA, eliminada pelo geral em {v(B['t_ms'], 0)} ms"),
         ("Esforço na barra", f"σ {v(B['sigma'], 0)} N/mm² ≤ {v(B['sigma_lim'], 0)} N/mm² – crista admissível {v(B['ip_adm'], 0)} kA "
          "(IEC 60865-1; Rp0,2 180 N/mm² PREMISSA – confirmar no certificado da barra)"),
         ("Disjuntor geral", (f"ajuste Ir = {v(B['In_geral'], 0)} A (= In); " if B.get("In_geral") else "") + f"ajuste do instantâneo Ii ≤ {v(B['Ii'])} kA" + (f"; LIMITADOR com crista ≤ {v(B['ip_adm'], 0)} kA" if B.get("limitador") else "")),
         ("Bornes de força do módulo", ("aperto " + ", ".join(f"{k_} {v_} N·m" for k_, v_ in B["torque"].items())
          + (" (manual da linha IGBT do fabricante – PREMISSA para o módulo SiC; valor final no manual do módulo, que a Electric envia antes "
             "da montagem)" if B.get("sic") else " (manual do fabricante)"))
          if B.get("torque") else "aperto conforme o manual do fabricante do módulo"),
         ("Uniões barra × barra / barra × terminal", "derivações aos módulos: pino M8 × 25 prensado de cabeça embutida + porca flangeada serrilhada M8 DIN 6923, 20 N·m (projeto "
          "executivo); demais uniões: parafuso classe 8.8 com arruela lisa + cônica DIN 6796; torque pela DIN 43673 (M8 20 N·m, "
          "M10 40 N·m, M12 70 N·m) ou o valor do fabricante do isolador/terminal – registrar no relatório de ensaio de rotina e marcar o "
          "parafuso (NBR IEC 61439-2 cap. 11)"),
         ("Proteção contra contato", "anteparo isolante IP2X (IPXXB) na altura toda, removível só com ferramenta (NBR IEC 61439-1 §8.4.2)")] \
        if not en else L
    yq = 120 * mm
    c.setFont("Helvetica-Bold", 9); c.drawString(X0 - 10 * mm, yq + 8 * mm, T("DADOS DO BARRAMENTO (cálculo Electric)", "BUSBAR DATA (Electric calculation)"))
    for k, (g, t) in enumerate(L):
        y_ = yq - k * 6.5 * mm
        c.setFont("Helvetica-Bold", 7.2); c.drawString(X0 - 10 * mm, y_, g)
        c.setFont("Helvetica", 7.2)
        t_ = t
        while c.stringWidth(t_, "Helvetica", 7.2) > 105 * mm and " " in t_:
            corte = t_.rfind(" ", 0, len(t_) - 1)
            t_ = t_[:corte]
        c.drawString(X0 + 42 * mm, y_, t_)
        if t_ != t:
            c.drawString(X0 + 42 * mm, y_ - 3 * mm, t[len(t_):].strip())


def gerar(m, pasta, cod, ped, versao="", log=print, titulos=None, rotulos=False, detalhes=None):
    """PDF A3 (2 folhas) + DXF das vistas cotadas. Devolve dict(pdf, dxf). titulos: {vista: título} (v1.45.0 – filtro ativo).
    v1.48.0 (filtro ativo): rotulos=True escreve as tags nas vistas; detalhes = [dict(vista, janela=(u0, u1, w0, w1) em mm
    no desenho, titulo)] → folhas extras de DETALHE ampliado (2 por folha). Sem esses argumentos o desenho é o mesmo de antes."""
    detalhes = detalhes or []
    n_folhas = 2 + (len(detalhes) + 1) // 2 + (1 if m.get("barr") else 0)
    tit = {k: (titulos or {}).get(k) or v["titulo"] for k, v in VISTAS2D.items()}
    from reportlab.lib.pagesizes import A3, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, f"Painel_2D_Montagem_{cod}.pdf")
    W_, H_ = landscape(A3)
    c = canvas.Canvas(arq, pagesize=(W_, H_))
    W, H, D = m["W"], m["H"], m["D"]

    def moldura(folha, tit):
        c.setLineWidth(1); c.rect(10 * mm, 10 * mm, W_ - 20 * mm, H_ - 20 * mm)
        x0, y0, lw, lh = W_ - 200 * mm, 10 * mm, 190 * mm, 26 * mm
        c.rect(x0, y0, lw, lh)
        c.setFillColorRGB(0.78, 0.39, 0.12); c.rect(x0, y0 + lh - 7 * mm, lw, 7 * mm, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 10)
        c.drawString(x0 + 3 * mm, y0 + lh - 5.2 * mm, "ELECTRIC SERVICE – Plataforma FSEN")
        c.drawRightString(x0 + lw - 3 * mm, y0 + lh - 5.2 * mm, f"Folha {folha}/{n_folhas}")
        c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica-Bold", 9); c.drawString(x0 + 3 * mm, y0 + 13 * mm, tit)
        c.setFont("Helvetica", 7.5)
        c.drawString(x0 + 3 * mm, y0 + 8 * mm, f"Projeto {cod} – {getattr(ped, 'cliente', '')} – painel {W:.0f} × {H:.0f} × {D:.0f} mm – cotas em mm")
        try:
            from . import doc_mestre as _DM
            _en = getattr(_DM, "LANG_ATIVO", "pt") == "en"
        except Exception:
            _en = False
        c.drawString(x0 + 3 * mm, y0 + 3.5 * mm, (f"Generated from the same model as the 3D panel (catalogue dimensions / FEM) – {versao}" if _en
                                                  else f"Gerado do mesmo modelo do Painel 3D (medidas de catálogo / FEM) – {versao}"))

    # folha 1: frontal + traseira (mesma escala)
    ox1, oy = 58 * mm, 48 * mm
    esc = min((W_ - ox1 - 30 * mm - 45 * mm) / (2 * W), (H_ - 80 * mm) / H)
    ox2 = ox1 + W * esc + 45 * mm
    for vista, ox in (("frontal", ox1), ("traseira", ox2)):
        desenhar_vista(c, m, vista, ox, oy, esc, mm)
        if rotulos:
            desenhar_rotulos(c, m, vista, ox, oy, esc, fs=4.2)
        _fs = 9.0
        while _fs > 5.5 and c.stringWidth(tit[vista], "Helvetica-Bold", _fs) > W * esc + 38 * mm:
            _fs -= 0.5
        c.setFont("Helvetica-Bold", _fs); c.drawString(ox, oy + H * esc + 8 * mm, tit[vista])
        _cota(c, ox, oy, ox + W * esc, oy, f"{W:.0f}", -8 * mm, mm)
        _cota(c, ox + W * esc, oy, ox + W * esc, oy + H * esc, f"{H:.0f}", 8 * mm, mm, vertical=True)
        xa = 0
        for cc in m["colunas"]:                                         # cota de cada coluna
            _cota(c, ox + xa * esc, oy + H * esc, ox + (xa + cc["largura"]) * esc, oy + H * esc, f"{cc['largura']:.0f}", 4 * mm, mm)
            xa += cc["largura"]
    # cotas verticais das fileiras na vista frontal (posição de montagem)
    md_ = m.get("md") or {}
    z_mod = _z_modulos(m)                                # v1.53.1 (auditoria 3, I7): TODAS as fileiras de módulo, em ordenadas
    zs = sorted({round(pc["z"]) for pc in m["pecas"] if pc.get("g") == "frente" and pc["t"] == "caixa" and pc.get("A", 0) > 80})
    zs = [z for i, z in enumerate(zs) if (i == 0 or z - zs[i - 1] > 60) and not any(abs(z - q) < 30 for q in z_mod)][:4]
    for k, z in enumerate(zs):
        _cota(c, ox1, oy, ox1, oy + z * esc, f"{z:.0f}", -(14 + 5 * k) * mm, mm, vertical=True)
    if z_mod:                                            # cota por ordenadas: linha de referência no piso, um traço por fileira
        xo = ox1 - 7 * mm
        c.setLineWidth(0.3)
        c.line(xo, oy, xo, oy + max(z_mod) * esc)
        c.setFont("Helvetica", 5.6)
        for z in z_mod:
            c.line(xo - 1.2 * mm, oy + z * esc, ox1, oy + z * esc)
            c.drawRightString(xo - 1.6 * mm, oy + z * esc - 1.8, f"{z:.0f}")
        c.drawRightString(xo - 1.6 * mm, oy - 1.8, "0")
    for ih in (m.get("ihm") or []):                      # recorte da IHM na porta superior (porta não aparece na vista: tracejado)
        if ih.get("lado") == "movel":                    # v1.53.2 (REQ-PNL-036): IHM móvel – posição de guarda + prensa-cabo
            c.saveState(); c.setDash(2, 2); c.setLineWidth(0.5); c.setStrokeColorRGB(0.1, 0.3, 0.7)
            c.rect(ox1 + ih["x"] * esc, oy + ih["z"] * esc, ih["L"] * esc, ih["A"] * esc, stroke=1, fill=0)
            c.setDash()
            c.circle(ox1 + ih["xg"] * esc, oy + ih["zg"] * esc, 10 * esc, stroke=1, fill=0)
            c.restoreState()
            c.setFont("Helvetica", 5.6); c.setFillColorRGB(0.1, 0.3, 0.7)
            for k_, l_ in enumerate((_t2d(f"IHM 7\" MÓVEL – caixa {ih['L']:.0f} × {ih['A']:.0f} mm, base magnética (PREMISSA)",
                                          f"7\" MOVABLE HMI – {ih['L']:.0f} × {ih['A']:.0f} mm housing, magnetic base (ASSUMPTION)"),
                                     _t2d(f"guarda: base a {ih['z']:.0f} mm; prende na porta a ≈ 1,6 m ou na mão",
                                          f"parking: bottom {ih['z']:.0f} mm; attaches to the door at ≈ 1.6 m or hand-held"),
                                     _t2d(f"círculo = furo da tomada M12 8 polos a {ih['zg']:.0f} mm (cabo espiralado)",
                                          f"circle = M12 8-pole socket hole at {ih['zg']:.0f} mm (coiled cable)"))):
                c.drawString(ox1 + ih["x"] * esc, oy + ih["z"] * esc - 6 - k_ * 2.4 * mm, l_)
            c.setFillColorRGB(0, 0, 0)
            continue
        c.saveState(); c.setDash(2, 2); c.setLineWidth(0.5); c.setStrokeColorRGB(0.1, 0.3, 0.7)
        c.rect(ox1 + ih["x"] * esc, oy + ih["z"] * esc, ih["L"] * esc, ih["A"] * esc, stroke=1, fill=0)
        c.restoreState()
        _cota(c, ox1 + ih["x"] * esc, oy + (ih["z"] + ih["A"]) * esc, ox1 + (ih["x"] + ih["L"]) * esc, oy + (ih["z"] + ih["A"]) * esc,
              f"{ih['L']:.0f}", 3 * mm, mm)
        _cota(c, ox1 + (ih["x"] + ih["L"]) * esc, oy + ih["z"] * esc, ox1 + (ih["x"] + ih["L"]) * esc, oy + (ih["z"] + ih["A"]) * esc,
              f"{ih['A']:.0f}", 4 * mm, mm, vertical=True)
        c.setFont("Helvetica", 5.6); c.setFillColorRGB(0.1, 0.3, 0.7)
        c.drawString(ox1 + ih["x"] * esc, oy + ih["z"] * esc - 6,
                     _t2d(f"recorte IHM {ih['L']:.0f} × {ih['A']:.0f} mm (PREMISSA – conferir no manual da IHM): base a {ih['z']:.0f} mm do "
                          f"piso, {ih['x']:.0f} mm da borda esquerda",
                          f"HMI cut-out {ih['L']:.0f} × {ih['A']:.0f} mm (ASSUMPTION – check the HMI manual): bottom {ih['z']:.0f} mm above "
                          f"floor, {ih['x']:.0f} mm from the left edge"))
        c.setFillColorRGB(0, 0, 0)
    if rotulos and md_.get("w"):                       # v1.53.1: cadeia de cotas horizontais – faixa lateral | módulo | faixa lateral
        xa = 0
        for cc in m["colunas"]:
            if cc.get("modulos"):
                xm_ = xa + (cc["largura"] - md_["w"]) / 2
                for u0_, u1_ in ((xa, xm_), (xm_, xm_ + md_["w"]), (xm_ + md_["w"], xa + cc["largura"])):
                    _cota(c, ox1 + u0_ * esc, oy, ox1 + u1_ * esc, oy, f"{u1_ - u0_:.0f}", -3.5 * mm, mm)
            xa += cc["largura"]
    c.setFont("Helvetica", 7)
    c.drawString(ox1, oy - 16 * mm, _t2d(f"Escala ≈ 1:{1 / (esc / mm):.0f}. Ordenadas à esquerda = altura da BASE de cada módulo a partir do "
                 "piso; cotas verticais = demais peças; embaixo: faixa lateral | módulo | faixa lateral; tracejado azul = IHM na porta (recorte, ou posição de guarda da IHM móvel).",
                 f"Scale ≈ 1:{1 / (esc / mm):.0f}. Ordinates on the left = height of the BOTTOM of each module above the floor; vertical "
                 "dimensions = other parts; below: side strip | module | side strip; blue dashed = HMI on the door (cut-out, or parking position of the movable HMI)."))
    moldura(1, "PAINEL 2D DE MONTAGEM – VISTAS FRONTAL E TRASEIRA (sem portas)")
    c.showPage()
    # folha 2: lateral + topo
    esc2 = min((W_ - ox1 - 100 * mm) / (D + W), (H_ - 80 * mm) / max(H, D + 200))
    desenhar_vista(c, m, "lateral", ox1, oy, esc2, mm)
    c.setFont("Helvetica-Bold", 9); c.drawString(ox1, oy + H * esc2 + 8 * mm, tit["lateral"])
    _cota(c, ox1, oy, ox1 + D * esc2, oy, f"{D:.0f}", -8 * mm, mm)
    _cota(c, ox1 + D * esc2, oy, ox1 + D * esc2, oy + H * esc2, f"{H:.0f}", 8 * mm, mm, vertical=True)
    if rotulos and md_.get("d") and m.get("y_placa") is not None:   # v1.53.1: câmara fria | módulo | câmara quente
        y0_, y1_ = float(m["y_placa"]), float(m["y_placa"]) + 2 + float(md_["d"])
        for u0_, u1_ in ((0, y0_), (y0_, y1_), (y1_, D)):               # v1.53.1 (auditoria 4): ,5 sem arredondar (576,5 + 2 de chapa)
            _cota(c, ox1 + u0_ * esc2, oy, ox1 + u1_ * esc2, oy, _n1(u1_ - u0_), -3.5 * mm, mm)
    ox3 = ox1 + D * esc2 + 60 * mm
    desenhar_vista(c, m, "topo", ox3, oy + 40 * mm, esc2, mm)
    c.setFont("Helvetica-Bold", 9); c.drawString(ox3, oy + 40 * mm + D * esc2 + 8 * mm, tit["topo"])
    _cota(c, ox3, oy + 40 * mm, ox3 + W * esc2, oy + 40 * mm, f"{W:.0f}", -8 * mm, mm)
    _cota(c, ox3 + W * esc2, oy + 40 * mm, ox3 + W * esc2, oy + 40 * mm + D * esc2, f"{D:.0f}", 8 * mm, mm, vertical=True)
    moldura(2, "PAINEL 2D DE MONTAGEM – VISTA LATERAL (CORTE) E TOPO")
    # v1.48.0 – folhas de detalhe ampliado (2 janelas por folha, mesma geometria do 3D)
    for i0 in range(0, len(detalhes), 2):
        c.showPage()
        par = detalhes[i0:i0 + 2]
        larg_j = (W_ - 40 * mm - 15 * mm * (len(par) - 1)) / len(par)
        alt_j = H_ - 95 * mm
        for j, dt in enumerate(par):
            u0, u1, w0, w1 = dt["janela"]
            e = min(larg_j / (u1 - u0), alt_j / (w1 - w0))
            X0 = 20 * mm + j * (larg_j + 15 * mm)
            Y0 = 50 * mm
            wj, hj = (u1 - u0) * e, (w1 - w0) * e
            c.saveState()
            pth = c.beginPath()
            pth.rect(X0, Y0, wj, hj)
            c.clipPath(pth, stroke=1, fill=0)
            desenhar_vista(c, m, dt["vista"], X0 - u0 * e, Y0 - w0 * e, e, mm)
            if rotulos:
                desenhar_rotulos(c, m, dt["vista"], X0 - u0 * e, Y0 - w0 * e, e, fs=7, lim=(X0, X0 + wj))
            c.restoreState()
            c.setLineWidth(0.8)
            c.rect(X0, Y0, wj, hj)
            _fs = 10.0
            while _fs > 6 and c.stringWidth(dt["titulo"], "Helvetica-Bold", _fs) > larg_j:
                _fs -= 0.5
            c.setFont("Helvetica-Bold", _fs)
            c.drawString(X0, Y0 + hj + 4 * mm, dt["titulo"])
            c.setFont("Helvetica", 7.5)
            c.drawString(X0, Y0 - 6 * mm, f"Escala ≈ 1:{1 / (e / mm):.0f} – janela X {u0:.0f}–{u1:.0f} mm, altura {w0:.0f}–{w1:.0f} mm a partir do piso")
            _cota(c, X0, Y0, X0 + wj, Y0, f"{u1 - u0:.0f}", -12 * mm, mm)
        moldura(3 + i0 // 2, "PAINEL 2D DE MONTAGEM – DETALHES AMPLIADOS")
    if m.get("barr"):
        c.showPage()
        _folha_barramento(c, m, mm, W_, H_)
        try:
            from . import doc_mestre as _DM
            _en = getattr(_DM, "LANG_ATIVO", "pt") == "en"
        except Exception:
            _en = False
        moldura(n_folhas, "2D ASSEMBLY DRAWING – VERTICAL BUSBAR DETAIL" if _en else "PAINEL 2D DE MONTAGEM – DETALHE DO BARRAMENTO VERTICAL")
    c.save()
    dxf = None
    try:                                                                 # DXF 1:1 em mm, uma vista ao lado da outra, camadas
        import ezdxf
        doc = ezdxf.new("R2010")
        ms = doc.modelspace()
        from ezdxf.enums import TextEntityAlignment
        for nome in ("ESTRUTURA", "PLACA", "COMPONENTES", "CABOS", "COTAS", "TAGS"):
            doc.layers.add(nome)
        x_off = 0
        for vista in ("frontal", "traseira", "lateral", "topo"):
            v = VISTAS2D[vista]
            bx, tubos = _caixas(m, v["grupos"])
            for b in bx:
                u0, u1, w0, w1 = _proj(b, v["eixo"])
                if v.get("espelho"):
                    u0, u1 = W - u1, W - u0
                lay = "ESTRUTURA" if b[6] in ("estrutura", "base", "teto") else ("PLACA" if b[6] == "placa" else "COMPONENTES")
                ms.add_lwpolyline([(x_off + u0, w0), (x_off + u1, w0), (x_off + u1, w1), (x_off + u0, w1)], close=True,
                                  dxfattribs={"layer": lay})
            for pts, g, cor, Dd in tubos:
                k0, k1 = _IDX[v["eixo"][0]][0] // 2, _IDX[v["eixo"][1]][0] // 2
                ms.add_lwpolyline([(x_off + ((W - q[k0]) if v.get("espelho") else q[k0]), q[k1]) for q in pts], dxfattribs={"layer": "CABOS"})
            ms.add_text(tit[vista], dxfattribs={"layer": "COTAS", "height": 40}).set_placement((x_off, (H if vista != "topo" else D) + 80))
            # v1.53.1 (auditoria 3, I7): cotas (entidades DIMENSION) e tags das plaquetas no DXF
            _wv, _hv = (W, H) if vista in ("frontal", "traseira") else ((D, H) if vista == "lateral" else (W, D))
            ms.add_linear_dim(base=(x_off, -150), p1=(x_off, 0), p2=(x_off + _wv, 0), dimstyle="EZDXF",
                              dxfattribs={"layer": "COTAS"}).render()
            ms.add_linear_dim(base=(x_off + _wv + 150, 0), p1=(x_off + _wv, 0), p2=(x_off + _wv, _hv), angle=90, dimstyle="EZDXF",
                              dxfattribs={"layer": "COTAS"}).render()
            if vista == "frontal":
                for k_, z_ in enumerate(_z_modulos(m)):
                    ms.add_linear_dim(base=(x_off - 120 - 60 * (k_ % 2), 0), p1=(x_off, 0), p2=(x_off, z_), angle=90, dimstyle="EZDXF",
                                      dxfattribs={"layer": "COTAS"}).render()
                for ih in (m.get("ihm") or []):
                    ms.add_lwpolyline([(x_off + ih["x"], ih["z"]), (x_off + ih["x"] + ih["L"], ih["z"]), (x_off + ih["x"] + ih["L"], ih["z"] + ih["A"]),
                                       (x_off + ih["x"], ih["z"] + ih["A"])], close=True, dxfattribs={"layer": "COTAS"})
                    # v1.53.1 (auditoria 4): as MESMAS cotas do PDF – recorte da IHM (L × A e posição)
                    ms.add_linear_dim(base=(x_off, ih["z"] + ih["A"] + 40), p1=(x_off + ih["x"], ih["z"] + ih["A"]),
                                      p2=(x_off + ih["x"] + ih["L"], ih["z"] + ih["A"]), dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
                    ms.add_linear_dim(base=(x_off + ih["x"] + ih["L"] + 40, 0), p1=(x_off + ih["x"] + ih["L"], ih["z"]),
                                      p2=(x_off + ih["x"] + ih["L"], ih["z"] + ih["A"]), angle=90, dimstyle="EZDXF",
                                      dxfattribs={"layer": "COTAS"}).render()
                    ms.add_linear_dim(base=(x_off, ih["z"] - 40), p1=(x_off, ih["z"]), p2=(x_off + ih["x"], ih["z"]), dimstyle="EZDXF",
                                      dxfattribs={"layer": "COTAS"}).render()
                    if ih.get("lado") == "movel":                # v1.53.2: furo da tomada M12 da IHM móvel (ø 20)
                        ms.add_circle((x_off + ih["xg"], ih["zg"]), 10, dxfattribs={"layer": "COTAS"})
                        ms.add_text("IHM MOVEL - TOMADA M12 8P", dxfattribs={"layer": "COTAS", "height": 18}).set_placement(
                            (x_off + ih["xg"] + 20, ih["zg"] + 20))
                for k_, z_ in enumerate(zs):                     # demais cotas verticais da frontal (peças fora dos módulos)
                    ms.add_linear_dim(base=(x_off - 300 - 60 * k_, 0), p1=(x_off, 0), p2=(x_off, z_), angle=90, dimstyle="EZDXF",
                                      dxfattribs={"layer": "COTAS"}).render()
                if md_.get("w"):                                  # faixa lateral | módulo | faixa lateral
                    xa_ = 0
                    for cc in m["colunas"]:
                        if cc.get("modulos"):
                            xm_ = xa_ + (cc["largura"] - md_["w"]) / 2
                            for u0_, u1_ in ((xa_, xm_), (xm_, xm_ + md_["w"]), (xm_ + md_["w"], xa_ + cc["largura"])):
                                ms.add_linear_dim(base=(x_off, -80), p1=(x_off + u0_, 0), p2=(x_off + u1_, 0), dimstyle="EZDXF",
                                                  dxfattribs={"layer": "COTAS"}).render()
                        xa_ += cc["largura"]
            if vista == "lateral" and md_.get("d") and m.get("y_placa") is not None:   # câmara fria | chapa + módulo | câmara quente
                y0_, y1_ = float(m["y_placa"]), float(m["y_placa"]) + 2 + float(md_["d"])
                for u0_, u1_ in ((0, y0_), (y0_, y1_), (y1_, D)):
                    ms.add_linear_dim(base=(x_off, -80), p1=(x_off + u0_, 0), p2=(x_off + u1_, 0), dimstyle="EZDXF",
                                      dxfattribs={"layer": "COTAS"}).render()
            if vista in ("frontal", "traseira"):
                _lado = "tras" if vista == "traseira" else "frente"
                for pc in m["pecas"]:
                    if pc.get("t") == "rotulo" and pc.get("g") == _lado:
                        u_ = (W - pc["x"]) if v.get("espelho") else pc["x"]
                        ms.add_text(str(pc["txt"]), dxfattribs={"layer": "TAGS", "height": 14}).set_placement(
                            (x_off + u_, pc["z"]), align=TextEntityAlignment.MIDDLE_CENTER)
            x_off += (W if vista in ("frontal", "traseira", "topo") else D) + 600
        if m.get("barr"):                                 # v1.53.1 (auditoria 4): corte A-A do barramento (folha 5 do PDF), 1:1
            B = m["barr"]
            b_, e_, nf_, a_, l_ = float(B["b"]), float(B["e"]), int(B["nf"]), float(B["passo"]), float(B["vao"])
            X0, Y0 = x_off, 0.0
            ms.add_text("CORTE A-A – barramento vertical visto de cima (1:1)", dxfattribs={"layer": "COTAS", "height": 12}).set_placement(
                (X0, Y0 + b_ + 60))
            gw_ = (nf_ - 1) * a_ + e_
            ms.add_lwpolyline([(X0 - 4, Y0 - 14), (X0 + gw_ + 4, Y0 - 14), (X0 + gw_ + 4, Y0), (X0 - 4, Y0)], close=True,
                              dxfattribs={"layer": "COMPONENTES"})
            for k_ in range(nf_):
                xk_ = X0 + k_ * a_
                ms.add_lwpolyline([(xk_, Y0), (xk_ + e_, Y0), (xk_ + e_, Y0 + b_), (xk_, Y0 + b_)], close=True,
                                  dxfattribs={"layer": "COMPONENTES"})
                ms.add_text(["L1", "L2", "L3", "N"][k_], dxfattribs={"layer": "TAGS", "height": 6}).set_placement(
                    (xk_ + e_ / 2, Y0 + b_ + 8), align=TextEntityAlignment.MIDDLE_CENTER)
                if k_ < nf_ - 1:
                    ms.add_linear_dim(base=(X0, Y0 + b_ + 25), p1=(xk_ + e_ / 2, Y0 + b_), p2=(xk_ + a_ + e_ / 2, Y0 + b_),
                                      dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
            ms.add_linear_dim(base=(X0, Y0 - 30), p1=(X0, Y0), p2=(X0 + e_, Y0), dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
            ms.add_linear_dim(base=(X0 - 25, Y0), p1=(X0, Y0), p2=(X0, Y0 + b_), angle=90, dimstyle="EZDXF",
                              dxfattribs={"layer": "COTAS"}).render()
            X1 = X0 + gw_ + 200                           # elevação: suportes a cada l_
            ms.add_text(f"ELEVAÇÃO – suportes isolantes a cada {l_:.0f} mm (máximo)", dxfattribs={"layer": "COTAS", "height": 12}).set_placement(
                (X1, 5 * l_ + 60))
            ms.add_lwpolyline([(X1, 0), (X1 + e_, 0), (X1 + e_, 5 * l_), (X1, 5 * l_)], close=True, dxfattribs={"layer": "COMPONENTES"})
            for j_ in range(6):
                ms.add_lwpolyline([(X1 - 20, j_ * l_ - 7), (X1 + e_ + 20, j_ * l_ - 7), (X1 + e_ + 20, j_ * l_ + 7), (X1 - 20, j_ * l_ + 7)],
                                  close=True, dxfattribs={"layer": "COMPONENTES"})
                if j_ < 5:
                    ms.add_linear_dim(base=(X1 + e_ + 60, 0), p1=(X1 + e_, j_ * l_), p2=(X1 + e_, (j_ + 1) * l_), angle=90,
                                      dimstyle="EZDXF", dxfattribs={"layer": "COTAS"}).render()
        dxf = os.path.join(pasta, f"Painel_2D_Montagem_{cod}.dxf")
        doc.saveas(dxf)
    except Exception as ex:
        log(f"   (DXF do 2D não gerado: {type(ex).__name__}: {ex})")
    log(f"   Painel 2D de montagem: {arq}")
    return dict(pdf=arq, dxf=dxf)
