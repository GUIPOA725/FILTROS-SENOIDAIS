"""Figura do unifilar para os relatórios (REQ-REL-050), tirada do mesmo .xml que abre no ATPDraw: não há segundo desenho."""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from typing import Optional


def _cor(v) -> str:
    n = int(v)                                               # ATPDraw grava BGR
    return f"#{n & 255:02x}{n >> 8 & 255:02x}{n >> 16 & 255:02x}"


def figura(xml: str, png: Optional[str] = None, dpi: int = 200, largura_pol: float = 10.0) -> Optional[str]:
    """Grava o .png do unifilar. Devolve None se a rede não for em blocos (esquema antigo, sem GROUP)."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    from matplotlib.patches import Ellipse, Rectangle
    objs = ET.parse(xml).getroot().find("objects")
    if objs is None or not any(c.get("Name") == "GROUP" for c in objs):
        return None
    px, py, L, T = [], [], [], []
    for c in objs:
        if c.tag == "conn":
            k = c.find("conn_content")
            x, y = [float(k.get(f"Pos{i}X")) for i in (1, 2)], [float(k.get(f"Pos{i}Y")) for i in (1, 2)]
            L.append((x, y)); px += x; py += y
        elif c.tag == "text":
            k = c.find("text_content")
            t = (k.text or "").strip("\n")
            if not t.startswith(("Dois cliques", "Double-click", "Para rodar", "To run")):
                T.append((float(k.get("PosX")), float(k.get("PosY")), t, float(k.get("FontSize")), k.get("FontStyle") == "1", _cor(k.get("Color"))))
    grupos = [c.find("comp_content") for c in objs if c.get("Name") == "GROUP"]
    for g in grupos:
        i, x, y = g.find("icon"), float(g.get("PosX")), float(g.get("PosY"))
        px += [x + float(i.get("BRectLeft")), x + float(i.get("BRectRight"))]
        py += [y + float(i.get("BRectTop")), y + float(i.get("BRectBottom"))]
    for x, y, t, fs, _b, _c in T:
        ls = t.split("\n")
        px += [x, x + 0.72 * fs * max(map(len, ls)) * 1.05]
        py += [y, y + 1.6 * fs * len(ls)]
    x0, x1, y0, y1 = min(px) - 20, max(px) + 20, min(py) - 15, max(py) + 15
    esc = largura_pol * 72 / (x1 - x0)                       # pontos por unidade do desenho
    fig = Figure(figsize=(largura_pol, largura_pol * (y1 - y0) / (x1 - x0)))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.axis("off")
    for x, y in L:
        ax.plot(x, y, color="black", lw=2.0 * esc, solid_capstyle="projecting", zorder=1)
    for c in objs:                                            # medidores: TC no fio, sonda de tensão na ponta da barra
        if c.get("Name") in ("PROBE_I", "PROBE_V"):
            k = c.find("comp_content")
            x, y = float(k.get("PosX")), float(k.get("PosY"))
            if c.get("Name") == "PROBE_I":
                ax.plot([x, x], [y - 20, y + 20], color="black", lw=2.0 * esc, zorder=1)
                ax.add_patch(Ellipse((x, y), 18, 12, fill=False, ec="#c00000", lw=1.6 * esc, zorder=3))
            else:
                ax.plot([x, x], [y + 8, y + 20], color="#c00000", lw=1.2 * esc, zorder=2)
                ax.add_patch(Rectangle((x - 7, y - 8), 14, 16, fc="white", ec="#c00000", lw=1.2 * esc, zorder=3))
                ax.text(x, y, "V", color="#c00000", fontsize=9 * esc, ha="center", va="center", family="Arial", zorder=4)
    for g in grupos:
        X, Y = float(g.get("PosX")), float(g.get("PosY"))
        for z, s in enumerate(g.find("icon")):
            if s.tag == "icon_text":
                fs = float(s.get("FontSize"))
                ax.text(X + float(s.get("PosX")), Y + float(s.get("PosY")), s.text or "", fontsize=max(fs, 8) * 1.15 * esc, color=_cor(s.get("FontColor")),
                        ha="center", va="center", family="Arial", zorder=20)
                continue
            p = [(X + float(q.get("X")), Y + float(q.get("Y"))) for q in s.findall("point")]
            lw = max(1.0, float(s.get("PenWidth"))) * 0.9 * esc
            pen, fundo = _cor(s.get("PenColor")), "none" if s.get("BrushStyle") == "1" else _cor(s.get("BrushColor"))
            if s.get("Kind") == "6" and len(p) == 4:          # curva de Bézier (bobinas e senoide dos símbolos do ATPDraw)
                k_ = [i / 12 for i in range(13)]
                p = [tuple((1 - u) ** 3 * p[0][j] + 3 * u * (1 - u) ** 2 * p[1][j] + 3 * u * u * (1 - u) * p[2][j] + u ** 3 * p[3][j] for j in (0, 1)) for u in k_]
            if s.get("Kind") in ("0", "3", "6"):
                ax.plot([q[0] for q in p], [q[1] for q in p], color=pen, lw=lw * (1 if lw > esc else 1.4), zorder=5 + z * 0.1)
            else:
                (a, b), (c_, d) = p[0], p[1]
                kw = dict(fc=fundo, ec=pen, lw=lw, zorder=5 + z * 0.1)
                ax.add_patch(Rectangle((min(a, c_), min(b, d)), abs(c_ - a), abs(d - b), **kw) if s.get("Kind") == "1"
                             else Ellipse(((a + c_) / 2, (b + d) / 2), abs(c_ - a), abs(d - b), **kw))
    for x, y, t, fs, b, cor in T:
        ax.text(x, y, t, fontsize=fs * 1.4 * esc, weight="bold" if b else "normal", color=cor, ha="left", va="top", family="Arial", zorder=30)
    png = png or os.path.splitext(xml)[0] + ".png"
    fig.savefig(png, dpi=dpi, facecolor="white")
    return png
