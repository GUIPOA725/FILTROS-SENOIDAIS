"""Ondas do ramal do AHF CoePower 150 A, ligado × parado (Ecoplan, 09/04/2025)."""
import os, pickle
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
A = os.path.dirname(os.path.abspath(__file__)); W = pickle.load(open(os.path.join(A, "_dados", "r2_filtro.pkl"), "rb")); N = W["spc"]
caps = W["caps"]; on = [c for c in caps if "04-09 14:02:45" in str(c["t0"])][0]; off = [c for c in caps if "14:04:42" in str(c["t0"])][0]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})
f, ax = plt.subplots(2, 2, figsize=(12, 7.2)); t = np.arange(2 * N) / N / 60 * 1e3
cor = ("#1f5fa8", "#d9822b", "#3a8f5c"); br = lambda s: s.replace(".", ",")
for j, (c, ti) in enumerate(((on, "Filtro ligado"), (off, "Filtro parado (sobra a corrente do capacitor de saída)"))):
    for k, q in zip("ABC", cor):
        x = np.asarray(c["I" + k], float)[:2 * N]
        ax[0, j].plot(t, x, color=q, lw=1.1, label=br("fase %s: %.1f A" % (k, np.sqrt(np.nanmean(np.asarray(c["I" + k], float) ** 2)))))
    ax[0, j].set_title(ti + " – " + str(c["t0"])[11:19], fontsize=11); ax[0, j].set_xlabel("ms"); ax[0, j].set_ylabel("corrente do ramal (A)"); ax[0, j].legend(fontsize=8, loc="upper right")
ax[1, 0].set_title("Tensão fase A na entrada do filtro", fontsize=11)
for c, l, q in ((on, "ligado", "#1f5fa8"), (off, "parado", "#999999")):
    v = np.asarray(c["VA"], float); i0 = np.where((v[:-1] < 0) & (v[1:] >= 0))[0][0]; ax[1, 0].plot(t, v[i0:i0 + 2 * N], lw=1, color=q, label=l)
ax[1, 0].set_xlabel("ms"); ax[1, 0].set_ylabel("V"); ax[1, 0].legend(fontsize=8)
for c, l, q in ((on, "ligado", "#1f5fa8"), (off, "parado", "#999999")):
    n = (c["n"] // N) * N; X = np.abs(np.fft.rfft(np.nan_to_num(np.asarray(c["IA"], float)[:n]))) / n * np.sqrt(2); fr = np.arange(len(X)) * 60 * N / n
    b = np.arange(1000, 15000, 250); ax[1, 1].step(b / 1e3, [np.sqrt((X[(fr >= x) & (fr < x + 250)] ** 2).sum()) for x in b], where="post", color=q, label=l)
ax[1, 1].set_title("Alta frequência da corrente, fase A (faixas de 250 Hz)", fontsize=11); ax[1, 1].set_xlabel("kHz"); ax[1, 1].set_ylabel("A eficaz"); ax[1, 1].legend(fontsize=8)
for a in ax.flat: a.xaxis.set_major_formatter(lambda v, _: br("%g" % v)); a.yaxis.set_major_formatter(lambda v, _: br("%g" % v))
f.suptitle("CoePower 150 A na Ecoplan: medição Dranetz na entrada do filtro, 09/04/2025, modo reativo", fontsize=12, weight="bold")
f.tight_layout(); f.savefig(os.path.join(A, "..", "..", "gestao", "saida", "coepower_150a", "ondas_filtro_ecoplan.png"), dpi=130)
