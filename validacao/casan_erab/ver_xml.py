"""Imagem (PNG) de um .xml do ATPDraw, para conferir a disposição sem abrir o programa. Uso: ver_xml.py rede.xml saida.png"""
import sys
import xml.etree.ElementTree as ET
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
r = ET.parse(sys.argv[1]).getroot()
xs, ys = [], []
fig, ax = plt.subplots(figsize=(26, 16))
for c in r.iter("conn_content"):
    p = [int(c.get(k)) for k in ("Pos1X", "Pos1Y", "Pos2X", "Pos2Y")]
    ax.plot(p[::2], p[1::2], "-", color="k", lw=1.6 if c.get("NumPhases", "1") == "3" else 0.6); xs += p[::2]; ys += p[1::2]
cor = dict(RLC3="tab:blue", RLCY3="tab:cyan", RLC="tab:blue", SW_TACS="tab:red", DIODE="tab:orange", FORTRAN1="0.7", AC1PH="tab:green")
for c in r.iter("comp"):
    k = c.find("comp_content"); x, y = int(k.get("PosX")), int(k.get("PosY")); xs.append(x); ys.append(y)
    ax.add_patch(plt.Rectangle((x - 18, y - 9), 36, 18, fc="w", ec=cor.get(c.get("Name"), "tab:purple")))
    ax.text(x, y - 14, c.get("Caption") or c.get("Name"), ha="center", fontsize=5)
ax.set_xlim(min(xs) - 60, max(xs) + 60); ax.set_ylim(max(ys) + 60, min(ys) - 60); ax.set_aspect("equal"); ax.axis("off")
print("largura", max(xs) - min(xs), "altura", max(ys) - min(ys))
fig.savefig(sys.argv[2], dpi=110, bbox_inches="tight")
