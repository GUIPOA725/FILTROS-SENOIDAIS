"""Diagrama da CASAN ERAB: rede CA (Celesc + MT + trafos + cabos) e o barramento CC do CFW-11 0720 T4 (tamanho G),
com as malhas ressonantes e os pontos de medição Dranetz. Gera figuras/diagrama_link_cc.png"""
import os, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
AQUI = os.path.dirname(os.path.abspath(__file__))
V, Vmt, Smva, xr, Cmt = 388.0, 23100.0, 80.0, 8.0, 200e-9
Ls = V**2 / (Smva * 1e6) / math.sqrt(1 + 1/xr**2) / (2*math.pi*60)
Cbt = Cmt * (Vmt / V)**2
f_mt = 1 / (2*math.pi*math.sqrt(Ls * Cbt))
fig, ax = plt.subplots(figsize=(16, 8.6)); ax.set_xlim(0, 160); ax.set_ylim(0, 86); ax.axis("off")
def box(x, y, w, h, txt, cor="#eef3fb", ec="#2c4f8c", fs=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=cor, ec=ec, lw=1.3))
    ax.text(x + w/2, y + h/2, txt, ha="center", va="center", fontsize=fs)
def fio(xs, ys, c="k", lw=1.6, ls="-"): ax.plot(xs, ys, c=c, lw=lw, ls=ls)
def med(x, y, txt):
    ax.add_patch(plt.Circle((x, y), 2.0, fc="#ffd84d", ec="#8a6d00", lw=1.2)); ax.text(x, y, "M", ha="center", va="center", fontsize=8, weight="bold")
    ax.text(x, y + 3.2, txt, ha="center", fontsize=7.5, color="#6b5400")
Y = 60
box(2, Y-6, 16, 12, f"Celesc 23,1 kV\nScc ≈ {Smva:g} MVA, X/R {xr:g}\n(PTW: 2000 A)\nL ≈ " + f"{Ls*1e6:.1f}".replace(".", ",") + " µH ref. BT")
fio([18.8, 26], [Y, Y])
fio([26, 26], [Y, Y-10]); ax.text(19, Y-19, f"C rede MT\n{Cmt*1e9:g} nF (PREMISSA)\n= " + f"{Cbt*1e3:.2f}".replace(".", ",") + " mF ref. BT", fontsize=7.5)
ax.plot([24, 28], [Y-10, Y-10], "k", lw=2); ax.plot([24, 28], [Y-11.2, Y-11.2], "k", lw=2)
fio([26, 34], [Y, Y])
box(34, Y-6, 15, 12, "2 × trafo 1000 kVA\n23,1/0,38 kV Dyn\nZ 1,03 + j5,89 %\ntap −4,85 % (PTW)")
fio([49.8, 58], [Y, Y]); med(53.5, Y+5, "saída trafo")
box(58, Y-6, 12, 12, "cabos BT\n5/6 × 150 mm²\n5 m + 50 m\n(GPS: 39 m reta)")
fio([70.8, 76], [Y, Y]); ax.plot([76, 76], [Y-20, Y+10], "k", lw=4); ax.text(76, Y+11.5, "barra BT 380 V\n(DJ geral 3WT 2000 A)", ha="center", fontsize=8)
med(80.5, Y+7, "DJ geral (Dranetz)")
# derivações opcionais
fio([76, 82], [Y-18, Y-18]); box(82, Y-22, 17, 8, "passivo ET-133\n3 × 75 kvar, h 4,8 (288 Hz)", cor="#eef8ee", ec="#2f7d32", fs=7.8)
fio([76, 82], [Y-8, Y-8]); box(82, Y-12, 17, 8, "AHF SiC 6 × 150 A\nLCL ~7,8 kHz, 40 kHz", cor="#fdf0ee", ec="#a33a2a", fs=7.8)
# inversor (alimentador)
fio([76, 103], [Y+4, Y+4]); box(103, Y-1, 9, 10, "cabo\n5 × 185\n10 m", fs=7.8)
fio([112.8, 116], [Y+4, Y+4])
# CFW-11 interno
ax.add_patch(Rectangle((116, 20), 42, 52, fc="none", ec="#555", lw=1.2, ls="--"))
ax.text(137, 75, "WEG CFW-11 0720 T4 (tamanho G) × 3  –  brochura WEG 50019076", ha="center", fontsize=8.5, weight="bold")
box(117, Y-1, 8, 10, "filtro\nRFI\n(Cx, Cy)", fs=7.5)
fio([125.8, 128], [Y+4, Y+4]); box(128, Y-1, 9, 10, "ponte de\ndiodos\n6 pulsos", fs=7.5)
fio([137.8, 141], [Y+7, Y+7]); box(141, Y+3, 9, 7, "Ldc interno\n(≈3 %)", cor="#fff4e0", ec="#b36b00", fs=7.5)
fio([150.8, 154], [Y+7, Y+7]); fio([154, 154], [Y+7, 40]); fio([137.8, 140], [Y+1, Y+1]); fio([140, 140], [Y+1, 40])
box(141, 46, 9, 8, "pré-carga\n+ Cdc", cor="#fff4e0", ec="#b36b00", fs=7.5)
fio([140, 141], [50, 50]); fio([150.8, 154], [50, 50])
box(132, 26, 22, 10, "inversor IGBT 2 kHz (tamanho G)\n→ cabo → motor 500 cv", fs=7.5)
fio([140, 140], [40, 36.8]); fio([154, 154], [40, 36.8])
med(114.5, Y-6, "")
ax.text(114.5, Y-11, "entrada\nINV500", ha="center", fontsize=7.5, color="#6b5400")
# malhas ressonantes
ax.annotate("", xy=(25, Y-24), xytext=(10, Y-24), arrowprops=dict(arrowstyle="<->", color="#a33a2a", lw=1.6))
ax.text(4, Y-32, f"① L Celesc × C da MT → ressonância paralela\n   vista da BT ≈ " + f"{f_mt/1000:.1f}".replace(".", ",") + " kHz (medida 2–3 kHz)\n   excitada pelos notches de comutação dos diodos", fontsize=8, color="#a33a2a")
ax.text(117, 14.5, "② Ldc + L da rede (×2) com Cdc → ressonância do link CC (dezenas a ~150 Hz)\n    define a forma do pulso de corrente: I5, I7 e o THDi do inversor", fontsize=8, color="#b36b00")
ax.text(80, 30, "③ passivo: série 288 Hz; paralelo com a rede\n    abaixo de 288 Hz (não amortece 2–3 kHz)", fontsize=8, color="#2f7d32")
ax.text(80, 22, "④ AHF: injeção até a 50ª sobre ① amplifica\n    2–2,5 kHz (4,5 → 9,5 V no ATP)", fontsize=8, color="#a33a2a")
ax.text(2, 4, "M = pontos de medição Dranetz (05/03/2024). Rede e cabos do PTW (PlataformaPROTECAO, só leitura); medição lida pela PlataformaQEE; "
        "simulação ATP (PlataformaFILTROS v1.60.0).", fontsize=7.5, color="#444")
ax.set_title("CASAN ERAB Chapecó – rede CA + barramento CC do CFW-11 e malhas ressonantes", fontsize=12, weight="bold")
os.makedirs(os.path.join(AQUI, "figuras"), exist_ok=True)
out = os.path.join(AQUI, "figuras", "diagrama_link_cc.png"); fig.savefig(out, dpi=150, bbox_inches="tight"); print(out, round(f_mt), round(Ls*1e6, 2), round(Cbt*1e3, 3))
