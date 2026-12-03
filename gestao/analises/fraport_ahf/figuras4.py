import json, sys, glob, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from PIL import Image, ImageOps

R = json.load(open(sys.argv[1])); OUT = sys.argv[2]; FOT = sys.argv[3]
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#dddddd", "grid.linewidth": 0.6, "axes.axisbelow": True})
C1, C2, C3 = "#1F4E79", "#C55A11", "#7F7F7F"
E = R["espectros"]; ORD = E["TR05 fase B (1350 A)"]["ordens"]

for lang in ("pt", "en"):
    L = (lambda pt, en: pt if lang == "pt" else en)
    # 1) espectros
    keep = [h for h in ORD if h in (3, 5, 7, 11, 13, 17, 19, 23, 25)]
    idx = [ORD.index(h) for h in keep]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    w = 0.27
    ser = [("TR05 fase B (1350 A)", L("TR05 fase B – THDi do RE7000 (descartado)", "TR05 phase B – RE7000 THDi (discarded)"), C2),
           ("TR05 fase A (09/12 11:00, 1180 A)", L("TR05 fase A – RE7000 (descartado)", "TR05 phase A – RE7000 (discarded)"), "#E6A26B"),
           ("Chiller (01/02/04) fase B", L("Inversores dos chillers – forma do espectro (base)", "Chiller drives – spectrum shape (basis)"), C1)]
    for k, (key, lab, col) in enumerate(ser):
        v = [E[key]["pct"][i] for i in idx]
        ax.bar([i + (k - 1) * w for i in range(len(keep))], v, w * 0.92, color=col,
               label=f"{lab} – THD {E[key]['thd_pct']:.0f} %")
    ax.set_xticks(range(len(keep))); ax.set_xticklabels([f"{h}ª" if lang == "pt" else f"h{h}" for h in keep])
    ax.set_ylabel(L("% da fundamental", "% of fundamental")); ax.legend(frameon=False, fontsize=8)
    ax.set_title(L("Espectro de corrente harmônica – medições Dicel dez/2025", "Harmonic current spectrum – Dicel measurements Dec/2025"), loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{OUT}/espectro_{lang}.png", dpi=200); plt.close(fig)

    # 2) casos
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    cs = R["casos"]; prj = R["projeto"]
    nomes = [L("M2 – medido no TR05\n(2 chillers)", "M2 – measured at TR05\n(2 chillers)"), L("M3 – 3 chillers\n(PROJETO ≤ 70 %)", "M3 – 3 chillers\n(DESIGN ≤ 70 %)"), L("M4 – 4 chillers plena\ncarga (≤ 100 %)", "M4 – 4 chillers full\nload (≤ 100 %)")]
    y = range(len(cs))
    ax.barh(list(y), [c["icomp_a"] for c in cs], 0.5, color=C2, label=L("Corrente a compensar (A)", "Current to compensate (A)"))
    ax.axvline(prj["instalado_a"], color=C1, lw=2); ax.text(prj["instalado_a"] - 15, 1.5, ha="right", s=None, x=None, y=None) if False else ax.text(prj["instalado_a"] - 15, 1.5, L(f"instalado: {prj['modulos']} × 100 A = {prj['instalado_a']} A", f"installed: {prj['modulos']} × 100 A = {prj['instalado_a']} A"), color=C1, fontsize=8, ha="right")
    ax.axvline(prj["instalado_a"] * 0.7, color=C1, lw=1, ls="--"); ax.text(prj["instalado_a"] * 0.7 + 20, 0.5, L("70 % da capacidade", "70 % of rating"), color=C1, fontsize=8)
    for i, c in enumerate(cs):
        ax.text(c["icomp_a"] + 30, i, f"{c['icomp_a']} A  ({c['icomp_a'] / prj['instalado_a'] * 100:.0f} %)", va="center", fontsize=8)
    ax.set_yticks(list(y)); ax.set_yticklabels(nomes); ax.invert_yaxis(); ax.set_xlim(0, 1450); ax.set_xlabel("A")
    ax.set_title(L(f"Ocupação do filtro de {prj['instalado_a']} A (compensação até a IEEE 519)", f"Loading of the {prj['instalado_a']} A filter (compensation to IEEE 519)"), loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{OUT}/casos_{lang}.png", dpi=200); plt.close(fig)

    # 2b) conferência pela potência
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    vals = [(L("Medido pelo RE7000", "Measured by the RE7000"), 758.3, C3),
            (L("THDi corrigido 47,8 %\n(PROJETO)", "Corrected THDi 47.8 %\n(DESIGN)"), 758.3, C1),
            (L("THDi típico do inversor\n6 pulsos c/ indutor (40 %)", "Typical drive THDi\n6-pulse with choke (40 %)"), 780, "#5B9BD5"),
            (L("THDi medido nos chillers (52 %)", "THDi measured on chillers (52 %)"), 745, "#9DC3E6"),
            (L("THDi do RE7000 no TR05 (91 %)", "RE7000 THDi at TR05 (91 %)"), R["p_se_re_kw"], C2)]
    ax.barh(range(len(vals)), [v[1] for v in vals], 0.55, color=[v[2] for v in vals])
    for i, v in enumerate(vals): ax.text(v[1] + 8, i, f"{v[1]:.0f} kW", va="center", fontsize=8)
    ax.set_yticks(range(len(vals))); ax.set_yticklabels([v[0] for v in vals], fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 900); ax.set_xlabel("kW")
    ax.set_title(L("TR05, 1350 A: potência ativa que cada THDi exige", "TR05, 1350 A: active power required by each THDi"), loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{OUT}/conferencia_{lang}.png", dpi=200); plt.close(fig)

    # 3) unifilar
    fig, ax = plt.subplots(figsize=(7.2, 4.0)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 60); ax.grid(False)
    def box(x, y, w, h, t, fc="#F2F2F2", ec="#333"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", fc=fc, ec=ec, lw=1)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7.5)
    box(3, 46, 16, 9, L("TR05\n2000 kVA\nMT/380-220 V", "TR05\n2000 kVA\nMV/380-220 V"))
    ax.plot([19.5, 27], [50.5, 50.5], "k", lw=2)
    box(27, 46, 14, 9, L("Disj. geral\nNW40 4000 A", "Main breaker\nNW40 4000 A"))
    ax.plot([41.5, 47], [50.5, 50.5], "k", lw=2)
    ax.add_patch(Rectangle((47, 49.6), 8, 1.8, fc="#FFD966", ec="k")); ax.text(51, 53.5, L("TCs 4000/5\n(lado fonte)", "CTs 4000/5\n(source side)"), ha="center", fontsize=7)
    ax.plot([55, 97], [50.5, 50.5], "k", lw=3); ax.text(97, 52, L("Barramento QGBT 380 V", "LV switchboard busbar 380 V"), ha="right", fontsize=7.5)
    for i, x in enumerate((62, 72.5, 83, 93.5)):
        ax.plot([x - 2, x - 2], [50.5, 40], "k", lw=1.2)
        box(x - 6.5, 31, 9.5, 8, f"Chiller 0{i+1}\n410 kW\n2×Vacon NXP", fc="#DEEBF7")
    NP = R['projeto']['paineis']; NM = R['projeto']['por_painel']
    xs = [5 + i * 11 for i in range(NP)]
    ax.plot([xs[0] + 4, 55], [24.5, 24.5], color=C2, lw=1.8)
    ax.plot([55, 55], [24.5, 50.5], color=C2, lw=1.8)
    ax.text(30, 26.2, L(f"{NP} saídas do QGBT ou QD-AHF (projeto executivo)", f"{NP} LV feeders or AHF board (detailed design)"), ha="center", fontsize=6.8, color=C2)
    for i, x in enumerate(xs):
        ax.plot([x + 4, x + 4], [24.5, 19], color=C2, lw=1.1)
        box(x, 5, 8, 12.5, f"AHF {i+1}\n{NM}×100 A", fc="#FBE5D6", ec=C2)
        ax.text(x + 4, 20, "800 A", ha="center", fontsize=6, color=C2)
    ax.plot([51, 51], [49.6, 38], color="#BF9000", lw=0.8, ls="--"); ax.plot([30, 51], [38, 38], color="#BF9000", lw=0.8, ls="--"); ax.text(29, 38.5, L(f"sinal dos TCs p/ os {NP} painéis\n(controlador mestre)", f"CT signal to the {NP} cabinets\n(master controller)"), fontsize=6.5, color="#7F6000", ha="right")
    ax.set_title(L("Unifilar simplificado – filtro ativo em derivação no secundário do TR05", "Simplified single-line – shunt active filter at TR05 LV side"), loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{OUT}/unifilar_{lang}.png", dpi=200); plt.close(fig)

# 4) fotos
fs = sorted(glob.glob(f"{FOT}/*.jpg"))
sel = {"foto_disjuntor": 2, "foto_reserva": 9, "foto_qgbt": 0, "foto_inversores": 18, "foto_scada": 19, "foto_barras": 14}
for nome, i in sel.items():
    im = ImageOps.exif_transpose(Image.open(fs[i])).convert("RGB"); im.thumbnail((1400, 1400)); im.save(f"{OUT}/{nome}.jpg", quality=82)
print("ok", os.listdir(OUT))
