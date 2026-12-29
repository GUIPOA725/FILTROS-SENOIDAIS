"""CASAN sem filtro: onda e espectro MEDIDOS (Dranetz no DJ geral, 3 inversores) × ATP × Python de transitórios, por fase.

uso: python casan_onda_espectro.py <pl4 do ATP>   (saída em gestao/saida/motores/redes/casan_onda_espectro.pdf/.png/.json)
"""
import contextlib
import io
import json
import pickle
import runpy
import sys

sys.path.insert(0, "C:/PlataformaFILTROS")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from fsen import atp, atp_ativo as aa, sequencias as S

RAIZ = "C:/PlataformaFILTROS"
pl4 = sys.argv[1]
HS = [5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49]
N = 1024                                                              # pontos por ciclo na comparação
v_ = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")

# ---- medição: capturas com os 3 inversores; onda = a captura de distorção mediana (nada de média, que alisa a onda)
caps = [x for x in pickle.load(open(RAIZ + "/validacao/casan_erab/_dados/dj_geral_casan.pkl", "rb"))["W"]["caps"] if not x["ff_only"]]
i1 = np.array([abs(S.fasores(x["IA"], x["spc"], [1])[1]) for x in caps])
caps = [x for x, i in zip(caps, i1) if i > .9 * i1.max()]
dht = lambda q: 100 * np.sqrt(sum(abs(q[h]) ** 2 for h in range(2, 51))) / abs(q[1])
R = range(1, 51)
E = {c: [S.fasores(x[c], x["spc"], R) for x in caps] for c in ("VA", "VB", "VC", "IA", "IB", "IC")}
dv = np.array([np.mean([dht(E["V" + f][k]) for f in "ABC"]) for k in range(len(caps))])
k0 = int(np.argsort(dv)[len(dv) // 2])


def ciclo(t, y, f, fase1):
    """Um ciclo com a fundamental de VA começando em seno zero (fase1 = ângulo cosseno da fundamental de VA em t = 0)."""
    w = 2 * np.pi * f
    t0 = (-np.pi / 2 - fase1) / w
    while t0 < t[0]:
        t0 += 1 / f
    return np.interp(t0 + np.arange(N) / N / f, t, y)


def espectro(t, y):
    m = (t > t[-1] - .2 - 1e-9)
    t, y = t[m][1:], y[m][1:]
    return {h: 2 ** .5 * np.mean(y * np.exp(-2j * np.pi * 60 * h * t)) for h in R}


onda, esp = {}, {}
x = caps[k0]
t = np.arange(len(x["VA"])) / x["spc"] / 60
onda["Medido"] = {c: ciclo(t, np.asarray(x[c], float), 60, np.angle(E["VA"][k0][1])) for c in E}
esp["Medido"] = {c: {h: np.mean([abs(q[h]) for q in E[c]]) for h in R} for c in E}
faixa = {c: {h: np.percentile([abs(q[h]) for q in E[c]], [5, 95]) for h in R} for c in E}
q = atp.ler_pl4(pl4)
t = np.asarray(q["t"], float)
D = {**{"V" + f: np.asarray(aa._ser(q["dados"], "V:BUS" + f), float) for f in "ABC"}, **{"I" + f: np.asarray(aa._ser(q["dados"], f"I:BUS{f}-FD{f}"), float) for f in "ABC"}}
sys.argv = ["casan_emt.py", "2", "0.4"]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(RAIZ + "/validacao/motores/casan_emt.py")
Dp = {**{"V" + f: g["D"]["BUS" + f] for f in "ABC"}, **{"I" + f: sum(g["D"][f"I{d}{f}"] for d in "123") for f in "ABC"}}
for nome, tt, d in (("ATP", t, D), ("Python", np.asarray(g["T"]), Dp)):
    e = {c: espectro(tt, d[c]) for c in d}
    m = tt > tt[-1] - 4 / 60
    onda[nome] = {c: ciclo(tt[m], d[c][m], 60, np.angle(e["VA"][1])) for c in d}
    esp[nome] = {c: {h: abs(e[c][h]) for h in R} for c in d}

# ---- números: distorção, correlação e desvio da onda
res = {}
for c in E:
    a = onda["Medido"][c]
    res[c] = dict(dht={n: float(dht(esp[n][c])) for n in esp})
    for n in ("ATP", "Python"):
        b = onda[n][c]
        res[c][n] = dict(correlacao=float(np.corrcoef(a, b)[0, 1]), desvio_pct=float(100 * np.sqrt(np.mean((a - b) ** 2)) / np.sqrt(np.mean(a ** 2))))
# variação da própria medição: cada captura contra a mediana
var = {c: float(np.median([100 * np.sqrt(np.mean((ciclo(np.arange(len(y[c])) / y["spc"] / 60, np.asarray(y[c], float), 60, np.angle(E["VA"][k][1])) - onda["Medido"][c]) ** 2))
                           / np.sqrt(np.mean(onda["Medido"][c] ** 2)) for k, y in enumerate(caps) if k != k0])) for c in E}

COR = {"Medido": "#111111", "ATP": "#c0392b", "Python": "#2471a3"}
with PdfPages(RAIZ + "/gestao/saida/motores/redes/casan_onda_espectro.pdf") as pdf:
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.2), sharex=True)
    ms = np.arange(N) / N * 1000 / 60
    for j, f in enumerate("ABC"):
        for i, p in enumerate("VI"):
            for n, lw in (("Medido", 2.2), ("ATP", 1.2), ("Python", 1.0)):
                ax[i, j].plot(ms, onda[n][p + f], color=COR[n], lw=lw, ls="--" if n == "Python" else "-", label=n)
            ax[i, j].grid(alpha=.3)
            ax[i, j].set_title(f"{'Tensão' if p == 'V' else 'Corrente'} fase {f}: DHT " + " | ".join(f"{n} {v_(res[p + f]['dht'][n], 2)} %" for n in COR), fontsize=9)
        ax[1, j].set_xlabel("ms")
    ax[0, 0].set_ylabel("V fase-neutro")
    ax[1, 0].set_ylabel("A")
    ax[0, 0].legend(fontsize=9)
    fig.suptitle(f"CASAN sem filtro, 3 inversores: um ciclo medido (captura de distorção mediana, {x['t0']:%d/%m/%Y %H:%M}) × simulado", fontweight="bold")
    fig.tight_layout()
    pdf.savefig(fig)
    fig.savefig(RAIZ + "/gestao/saida/motores/redes/casan_onda.png", dpi=110)
    fig, ax = plt.subplots(2, 3, figsize=(16, 8.2), sharex=True)
    X = np.arange(len(HS))
    for j, f in enumerate("ABC"):
        for i, p in enumerate("VI"):
            c = p + f
            for k, n in enumerate(COR):
                y = [100 * esp[n][c][h] / esp[n][c][1] for h in HS]
                er = np.array([[100 * abs(faixa[c][h][s] - esp[n][c][h]) / esp[n][c][1] for h in HS] for s in (0, 1)]) if n == "Medido" else None
                ax[i, j].bar(X + (k - 1) * .27, y, .27, color=COR[n], label=n + (" (traço: 5 a 95 % das capturas)" if n == "Medido" else ""), yerr=er, ecolor="#888888", capsize=2)
            ax[i, j].set_title(f"{'Tensão' if p == 'V' else 'Corrente'} fase {f}, % da fundamental", fontsize=9)
            ax[i, j].set_xticks(X, HS)
            ax[i, j].grid(axis="y", alpha=.3)
            if p == "I":
                ax[i, j].set_yscale("log")
        ax[1, j].set_xlabel("ordem")
    ax[0, 0].legend(fontsize=8)
    fig.suptitle(f"CASAN sem filtro: espectro medido (média de {len(caps)} capturas) × simulado", fontweight="bold")
    fig.tight_layout()
    pdf.savefig(fig)
    fig.savefig(RAIZ + "/gestao/saida/motores/redes/casan_espectro.png", dpi=110)
mt = {p: {h: [float(np.mean([esp[n][p + f][h] for f in "ABC"])) for n in COR] for h in [1, 3] + HS} for p in "VI"}
json.dump(dict(resumo=res, variacao_da_medicao_pct=var, media={p: {str(h): x for h, x in v.items()} for p, v in mt.items()}, capturas=len(caps)),
          open(RAIZ + "/gestao/saida/motores/redes/casan_onda_espectro.dados", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for c, r in res.items():
    print(c, {k: (v if k == "dht" else {a: round(b, 3) for a, b in v.items()}) for k, v in r.items()}, "variação da medição %.1f %%" % var[c])
for p in "VI":
    print(p, "ordem: medido ATP Python")
    for h, y in mt[p].items():
        print("%3d %9.2f %9.2f %9.2f  ATP/medido %+.0f %%" % (h, *y, 100 * (y[1] / y[0] - 1)))
