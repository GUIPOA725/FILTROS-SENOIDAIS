"""Par forma de onda + espectro (tensão e corrente) de cada ponto medido e de cada etapa de carga – documento de referência
(REQ-DOC-022/023; arranjo das figuras no molde de artigos de campo: onda e espectro lado a lado, V em cima, I embaixo).
Lê os recortes de captura em validacao/casan_erab/_dados (512 amostras por ciclo). uso: python fig_onda_espectro.py"""
import json, os, pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(A, "..", ".."))
DAD = os.path.join(RAIZ, "validacao", "casan_erab", "_dados"); FIG = os.path.join(A, "figuras"); os.makedirs(FIG, exist_ok=True)
COR = {"A": "#c0392b", "B": "#1f3b73", "C": "#2e8b57"}; SPC = 512; NC = 12
PONTOS = {"M1": ("dj_geral_casan", "M1 – disjuntor geral de 380 V"), "M2": ("inversor_500cv", "M2 – entrada de um inversor de 500 cv")}
plt.rcParams.update({"font.size": 8, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 7})


def esp(x):
    """Módulos eficazes das ordens 1..50 (janela retangular de 12 ciclos = 200 ms, como a IEC 61000-4-7)."""
    X = np.abs(np.fft.rfft(np.asarray(x[:SPC * NC], float))) / (SPC * NC / 2) / np.sqrt(2)
    return np.array([X[NC * h] for h in range(1, 51)])


def figura(c, titulo, arq):
    fs = c["fs"]; n = SPC * 2; t = np.arange(n) / fs * 1e3; H = np.arange(2, 51); out = {}
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 4.6), dpi=200, gridspec_kw={"width_ratios": [1, 1.15]})
    for lin, (g, un, yl) in enumerate((("V", "V", "tensão fase-neutro (V)"), ("I", "A", "corrente (A)"))):
        w = 0.27; thd = []
        for j, f in enumerate("ABC"):
            x = c[g + f]; ax[lin, 0].plot(t, x[:n], color=COR[f], lw=.8, label="fase " + f)
            E = esp(x); thd.append(100 * np.sqrt((E[1:] ** 2).sum()) / E[0])
            y = 100 * E[1:] / E[0] if g == "V" else E[1:]
            ax[lin, 1].bar(H + (j - 1) * w, y, w, color=COR[f])
            out[g + f] = dict(fund=round(float(E[0]), 1), thd=round(float(thd[-1]), 2), h5=round(float(E[4]), 2), h7=round(float(E[6]), 2), h11=round(float(E[10]), 2), h13=round(float(E[12]), 2))
        ax[lin, 0].set_ylabel(yl); ax[lin, 1].set_ylabel("% da fundamental" if g == "V" else "A eficazes")
        ax[lin, 1].set_xticks([5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49]); ax[lin, 1].tick_params(axis="x", labelsize=6)
        ax[lin, 1].set_title(("DHTv" if g == "V" else "DHTi") + " = " + " / ".join(("%.1f" % v).replace(".", ",") for v in thd) + " % (A / B / C)", fontsize=7.5, loc="right")
    ax[0, 0].legend(ncol=3, loc="lower right", bbox_to_anchor=(1, 1), borderaxespad=0); ax[1, 0].set_xlabel("t (ms)"); ax[1, 1].set_xlabel("ordem harmônica")
    ax[0, 0].set_title(titulo, fontsize=8.5, loc="left", pad=14)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return out


if __name__ == "__main__":
    res = {}
    for k, (arq, nome) in PONTOS.items():
        W = pickle.load(open(os.path.join(DAD, arq + ".pkl"), "rb"))["W"]
        caps = [dict(c, fs=W["fs"]) for c in W["caps"] if c["n"] >= SPC * NC and all(g + f in c for g in "VI" for f in "ABC")]
        if k == "M1":                       # etapas pela corrente fundamental no geral: menor = 2 inversores, maior = 3
            i1 = np.array([esp(c["IA"])[0] for c in caps]); sel = {"2inv": caps[int(np.argsort(i1)[len(i1) // 6])], "3inv": caps[int(np.argsort(i1)[-len(i1) // 6])]}
            T = {e: c.get("t") or c.get("t0") for e, c in sel.items()}
        else:                               # no inversor a corrente quase não muda: escolhe pela tensão mais/menos distorcida
            d = np.array([np.sqrt((esp(c["VA"])[1:] ** 2).sum()) for c in caps]); sel = {"2inv": caps[int(np.argsort(d)[len(d) // 6])], "3inv": caps[int(np.argsort(d)[-len(d) // 6])]}
        for e, c in sel.items():
            nm = f"{k}_onda_espectro_{e}.png"
            res[f"{k}_{e}"] = dict(figura=nm, capturas=len(caps), **figura(c, f"{nome} – {'dois' if e == '2inv' else 'três'} inversores de 500 cv na barra", nm))
            print(k, e, len(caps), res[f"{k}_{e}"]["VA"], res[f"{k}_{e}"]["IA"])
    json.dump(res, open(os.path.join(A, "onda_espectro_resumo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
