"""Figura da forma de onda MEDIDA (Dranetz HDPQ, DJ geral, 3 inversores) com o notch e a oscilação – artigo CASAN.
Entrada: _dados/dj_geral_casan.pkl (gerado por ondas_casan.py, leitura do .ddbx). Saída: figuras/fig_onda_medida_{pt,en}.png
e onda_medida.json (captura usada, taxa de amostragem)."""
import pickle, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
AQUI = os.path.dirname(os.path.abspath(__file__))
W = pickle.load(open(os.path.join(AQUI, "_dados", "dj_geral_casan.pkl"), "rb"))["W"]
fs, spc = W["fs"], 512


def thd(x):
    X = np.abs(np.fft.rfft(x[:spc * 12])) / (spc * 12 / 2)
    return 100 * np.sqrt(sum(X[12 * h] ** 2 for h in range(2, 51))) / X[12], X[12] / np.sqrt(2)


best = None                                   # captura de maior corrente fundamental (3 inversores)
for k, c in enumerate(W["caps"]):
    if c["n"] < spc * 12:
        continue
    t_, _ = thd(c["VA"]); _, i1 = thd(c["IA"])
    if best is None or i1 > best[1]:
        best = (k, i1, t_)
c = W["caps"][best[0]]
n = int(spc * 1.5); t = np.arange(n) / fs * 1e3
v = c["VA"][:n]; k0 = int(np.argmax(np.abs(np.diff(v)))); a = max(0, k0 - 25); b = min(n, k0 + 135)
for lang in ("pt", "en"):
    T = lambda p, e: p if lang == "pt" else e
    fig, ax = plt.subplots(2, 1, figsize=(7.2, 5.4), dpi=200)
    ax[0].plot(t, v, color="#1f3b73", lw=0.9, label=T("Tensão fase A (V)", "Phase A voltage (V)"))
    a2 = ax[0].twinx(); a2.plot(t, c["IA"][:n], color="#c0392b", lw=0.8, alpha=0.85, label=T("Corrente fase A (A)", "Phase A current (A)"))
    ax[0].set_ylabel(T("Tensão (V)", "Voltage (V)")); a2.set_ylabel(T("Corrente (A)", "Current (A)")); ax[0].set_xlabel("t (ms)")
    ax[0].grid(alpha=0.3); ax[0].axvspan(t[a], t[b - 1], color="#f1c40f", alpha=0.25)
    h1, l1 = ax[0].get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels()
    ax[0].legend(h1 + h2, l1 + l2, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    ax[1].plot(t[a:b], v[a:b], "-o", ms=2, color="#1f3b73", lw=0.9)
    ax[1].set_xlabel("t (ms)"); ax[1].set_ylabel(T("Tensão (V)", "Voltage (V)")); ax[1].grid(alpha=0.3)
    ax[1].set_title(T("Detalhe da faixa destacada: notches de comutação e a oscilação que os segue",
                      "Detail of the highlighted span: commutation notches and the ringing that follows"), fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(AQUI, "figuras", f"fig_onda_medida_{lang}.png")); plt.close(fig)
json.dump(dict(captura=best[0], t0=str(c["t0"]), fs_Hz=round(fs, 1), amostras_por_ciclo=spc, I1_A=round(best[1], 1), THDv_A_pct=round(best[2], 2)),
          open(os.path.join(AQUI, "onda_medida.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(best)
