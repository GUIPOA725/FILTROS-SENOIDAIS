"""09/04/2025: modos do filtro × fotos × registros, e alta frequência em V e I com o filtro ligado, parado, reativo e harmônicas."""
import os, pickle
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as md
A = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(A, "_dados"); P = lambda k: pickle.load(open(os.path.join(D, k + ".pkl"), "rb"))
br = lambda s: str(s).replace(".", ",")
def hf(c, N, ch):
    n = c["n"] // N * N; X = np.abs(np.fft.rfft(np.nan_to_num(np.asarray(c[ch], float)[:n]))) / n * 2 ** .5; f = np.arange(len(X)) * 60 * N / n; return f, X
G = {"parado": [], "reativo 142 A": [], "harmônicas 27 A": []}
for k in ("r2_filtro", "r3_filtro"):
    W = P(k); N = W["spc"]
    for c in W["caps"]:
        s = str(c["t0"])
        if "04-09" not in s: continue
        m = "parado" if np.nanstd(c["IA"]) < 10 else "reativo 142 A" if np.nanstd(c["IA"]) > 100 else "harmônicas 27 A"; G[m].append((c, N))
R = {}
for m, L in G.items():
    for ch in ("VA", "IA"):
        F = [hf(c, N, ch) for c, N in L]; f = F[0][0]; X = np.sqrt(np.mean([x[1] ** 2 for x in F], axis=0)); R[m, ch] = (f, X)
        b = lambda a, z: np.sqrt((X[(f >= a) & (f < z)] ** 2).sum()); s = (f > 9000); t = X[s]; i = np.argmax(t)
        print("%-16s %s n %d | 2-3 kHz %.2f | 3-9 kHz %.2f | 9-15 kHz %.2f | maior raia >9 kHz: %.0f Hz %.3f (mediana %.3f) | 10,72 kHz ±0,3: %.3f" % (m, ch, len(L), b(2000, 3000), b(3000, 9000), b(9000, 15000), f[s][i], t[i], np.median(t), X[abs(f - 10720) < 300].max()))
T, F = P("r3_trafo_tend").set_index("t"), P("r3_filtro_tend").set_index("t"); a, z = "2025-04-09 15:05", "2025-04-09 15:50"
h = lambda d, n: d[[f"{x}I HG{n:02d}Avg[Amps]" for x in "ABC"]].astype(float).mean(axis=1).dropna().loc[a:z]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25}); g, ax = plt.subplots(3, 1, figsize=(11, 9.5))
for n, c in ((5, "#1f5fa8"), (7, "#d9822b"), (11, "#3a8f5c")): ax[0].plot(h(T, n), color=c, marker=".", label=f"{n}ª")
q = T["TOTQFnd(kVAR)Max[kVAR]"].astype(float).dropna().loc[a:z]; ax[1].plot(q, color="#444444", marker=".", label="reativo no trafo (kvar)")
i = F[[f"{x}Irms1sMax[Amps]" for x in "ABC"]].astype(float).mean(axis=1).dropna().loc[a:z]; ax[1].plot(i, color="#b03a48", marker=".", label="corrente do filtro (A)")
for x in ax[:2]:
    for t0, t1, c, l in (("15:05", "15:06:30", "#dddddd", "parado"), ("15:06:30", "15:34:30", "#dcebf7", "modo harmônicas"), ("15:34:30", "15:36:30", "#dddddd", "parado"), ("15:36:30", "15:50", "#f9e6d2", "modo reativo")):
        u, v = pd.Timestamp("2025-04-09 " + t0), pd.Timestamp("2025-04-09 " + t1); x.axvspan(u, v, color=c, zorder=0)
        if v - u > pd.Timedelta("5min"): x.text(u + (v - u) / 2, .96, l, ha="center", va="top", transform=x.get_xaxis_transform())
    x.xaxis.set_major_formatter(md.DateFormatter("%H:%M")); x.set_xlim(pd.Timestamp(a), pd.Timestamp(z))
ax[0].set_ylim(0, 22); ax[0].set_title("Harmônicas no trafo (média das 3 fases, A) – cinza = filtro parado", fontsize=11); ax[1].set_title("Reativo no trafo e corrente do filtro", fontsize=11); ax[1].set_ylim(0, 165)
b = np.arange(1500, 15000, 250)
for m, c in (("reativo 142 A", "#d9822b"), ("harmônicas 27 A", "#1f5fa8"), ("parado", "#999999")):
    f, X = R[m, "IA"]; ax[2].step(b / 1e3, [np.sqrt((X[(f >= y) & (f < y + 250)] ** 2).sum()) for y in b], where="post", color=c, label=m)
ax[2].set_title("Alta frequência na corrente do filtro, fase A (faixas de 250 Hz)", fontsize=11); ax[2].set_xlabel("kHz"); ax[2].set_ylabel("A eficaz"); ax[2].yaxis.set_major_formatter(lambda v, _: br("%g" % v))
ax[0].legend(loc="center right", fontsize=8); ax[1].legend(loc="center left", fontsize=8); ax[2].legend(fontsize=8); g.suptitle("CoePower 150 A em campo, 09/04/2025: do modo harmônicas ao modo reativo", weight="bold"); g.tight_layout()
g.savefig(os.path.join(A, "..", "..", "gestao", "saida", "coepower_150a", "linha_tempo_0904.png"), dpi=125)
