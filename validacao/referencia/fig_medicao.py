"""Figuras de medição do documento de referência (REQ-DOC-022), no padrão dos artigos da Electric: tendências do analisador
(tensão, corrente, DHTv, DHTi, potências, fator de potência, harmônicas individuais) e espectros por etapa de carga.
Lê só os recortes em validacao/casan_erab/_dados (extraídos dos .ddbx com a leitura da PlataformaQEE). Sem nome de cliente.
uso: python fig_medicao.py"""
import json, os, pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(A, "..", ".."))
DAD = os.path.join(RAIZ, "validacao", "casan_erab", "_dados"); FIG = os.path.join(A, "figuras"); os.makedirs(FIG, exist_ok=True)
COR = {"A": "#c0392b", "B": "#1f3b73", "C": "#2e8b57"}
PONTOS = {"M1": ("tend_dj_geral_casan_session92", "M1 – disjuntor geral de 380 V (dois transformadores em paralelo)"),
          "M2": ("tend_inversor_500cv_session10", "M2 – entrada de um inversor de 500 cv")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 7})


def carregar(k):
    d = pickle.load(open(os.path.join(DAD, PONTOS[k][0] + ".pkl"), "rb"))
    return d[d["AVrmsAvg[Volts]"].notna()].reset_index(drop=True)


def _fmt(ax):
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=range(0, 60, 15)))


def painel(d, linhas, titulo, arq, alt=1.55):
    """linhas: [(rótulo do eixo, [(coluna, legenda, cor)], limite opcional)] – um painel por linha, eixo de tempo comum."""
    fig, axs = plt.subplots(len(linhas), 1, figsize=(7.2, alt * len(linhas) + 0.5), dpi=200, sharex=True)
    axs = np.atleast_1d(axs)
    for ax, (yl, series, lim) in zip(axs, linhas):
        for col, leg, cor in series:
            if col in d.columns:
                ax.plot(d["t"], d[col], color=cor, lw=1.1, label=leg)
        if lim is not None:
            ax.axhline(lim[0], color="#b5452b", ls="--", lw=.9); ax.text(d["t"].iloc[2], lim[0], " " + lim[1], color="#b5452b", fontsize=6.5, va="bottom")
        ax.set_ylabel(yl); ax.legend(ncol=4, loc="lower right", bbox_to_anchor=(1.0, 0.98), borderaxespad=0); _fmt(ax)
    axs[0].set_title(titulo, fontsize=8.5, loc="left"); axs[-1].set_xlabel("hora (05/03/2024)")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return arq


def f3(fmt, leg="fase {}"):
    return [(fmt.format(f), leg.format(f), COR[f]) for f in "ABC"]


def espectro(d, k, arq, etapas):
    """Barras por ordem (tensão em % e corrente em A), média das três fases, uma cor por etapa de carga."""
    H = [3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49]
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.2), dpi=200)
    cores = ["#9aa9c4", "#1f3b73", "#c0392b"]; w = 0.8 / len(etapas)
    for j, (nome, m) in enumerate(etapas):
        for ax, tpl, yl in ((axs[0], "{}V HG{:02d}Avg[%]", "tensão harmônica (% da fundamental)"), (axs[1], "{}I HG{:02d}Avg[Amps]", "corrente harmônica (A)")):
            v = [float(np.nanmean([d.loc[m, tpl.format(f, h)].mean() for f in "ABC" if tpl.format(f, h) in d.columns])) for h in H]
            ax.bar(np.arange(len(H)) + (j - (len(etapas) - 1) / 2) * w, v, w, color=cores[j], label=nome); ax.set_ylabel(yl)
    for ax in axs:
        ax.set_xticks(range(len(H))); ax.set_xticklabels([str(h) for h in H]); ax.legend(loc="upper right")
    axs[0].axhline(3, color="#b5452b", ls="--", lw=.9); axs[0].text(len(H) - 6, 3.1, "limite contratado por ordem: 3 %", color="#b5452b", fontsize=6.5)
    axs[0].set_title(PONTOS[k][1] + " – espectro por etapa (média das fases)", fontsize=8, loc="left"); axs[1].set_xlabel("ordem harmônica")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return arq


def etapas_carga(d):
    """Separa o registro pelas etapas de carga (corrente média das fases): patamares detectados pelos saltos, sem horário fixo."""
    i = d[["AIrmsAvg[Amps]", "BIrmsAvg[Amps]", "CIrmsAvg[Amps]"]].mean(axis=1)
    v = np.sort(i.values); g = np.diff(v); cortes = [(v[j] + v[j + 1]) / 2 for j in np.where(g > 0.12 * v.max())[0]]   # saltos > 12 % da maior corrente
    lim = [-np.inf] + cortes + [np.inf]
    return i, [(float(i[(i > a) & (i <= b)].mean()), (i > a) & (i <= b)) for a, b in zip(lim[:-1], lim[1:])]


def rotulos(et, t):
    """[(corrente média, máscara)] do ponto M1 → [(rótulo, início, fim)] no tempo (serve para os outros pontos)."""
    n0 = 3 - (len(et) - 1)                      # a maior etapa é a de três inversores (relatório de medição)
    return [("%d inversores de 500 cv (≈ %.0f A no geral)" % (n0 + j, im), t[m].iloc[0], t[m].iloc[-1]) for j, (im, m) in enumerate(et)]


if __name__ == "__main__":
    out = {}
    for k, (_, nome) in PONTOS.items():
        d = carregar(k); g = {}
        g["v_i"] = painel(d, [("tensão fase-fase (V)", [("A-BVrmsAvg[Volts]", "A-B", COR["A"]), ("B-CVrmsAvg[Volts]", "B-C", COR["B"]), ("C-AVrmsAvg[Volts]", "C-A", COR["C"])], None),
                              ("corrente eficaz (A)", f3("{}IrmsAvg[Amps]"), None)], nome + " – tensão e corrente", f"{k}_tensao_corrente.png")
        g["thd"] = painel(d, [("DHTv (%)", f3("{}VThdAvg[%]"), (5.0, "meta contratada 5 %")), ("DHTi (%)", f3("{}IThdAvg[%]"), None),
                              ("corrente harmônica total (A)", f3("{}ITHDRssAvg[Amps]"), None)], nome + " – distorção total de tensão e de corrente", f"{k}_distorcao.png")
        g["pot"] = painel(d, [("potência ativa (kW)", [("TOTP(kW)Avg[kW]", "total", "#1f3b73")], None), ("reativa fundamental (kvar)", [("TOTQFnd(kVAR)Avg[kVAR]", "total", "#c0392b")], None),
                              ("fator de potência", [("TOTPFAvg[pu]", "verdadeiro", "#1f3b73"), ("TOTDPFAvg[pu]", "de deslocamento", "#2e8b57")], None)],
                          nome + " – potências e fator de potência", f"{k}_potencias.png")
        hc = [("5", "#c0392b"), ("7", "#1f3b73"), ("11", "#2e8b57"), ("13", "#8e6bbf")]
        g["harm"] = painel(d, [("tensão harmônica, fase A (%)", [(f"AV HG{int(h):02d}Avg[%]", h + "ª", c) for h, c in hc], (3.0, "limite por ordem 3 %")),
                               ("corrente harmônica, fase A (A)", [(f"AI HG{int(h):02d}Avg[Amps]", h + "ª", c) for h, c in hc], None)],
                           nome + " – harmônicas individuais no tempo", f"{k}_harmonicas_tempo.png")
        g["kfat"] = painel(d, [("fator K da corrente", f3("{}KFactAvg[]"), None)], nome + " – fator K", f"{k}_fator_k.png", alt=1.7)
        if k == "M1":
            ROT = rotulos(etapas_carga(d)[1], d["t"])
        et = [(nm, (d["t"] >= a) & (d["t"] <= b)) for nm, a, b in ROT]
        g["esp"] = espectro(d, k, f"{k}_espectro_etapas.png", et)
        # resumo numérico por etapa (vai para a tabela do documento; sempre da medição, nunca digitado)
        res = []
        for nm, m in et:
            res.append(dict(etapa=nm, n=int(m.sum()), I=[round(float(d.loc[m, f"{f}IrmsAvg[Amps]"].mean()), 0) for f in "ABC"],
                            DHTv=[round(float(d.loc[m, f"{f}VThdAvg[%]"].mean()), 2) for f in "ABC"], DHTi=[round(float(d.loc[m, f"{f}IThdAvg[%]"].mean()), 1) for f in "ABC"],
                            P=round(float(d.loc[m, "TOTP(kW)Avg[kW]"].mean()), 0), Q=round(float(d.loc[m, "TOTQFnd(kVAR)Avg[kVAR]"].mean()), 0),
                            FP=round(float(d.loc[m, "TOTPFAvg[pu]"].mean()), 3), K=[round(float(d.loc[m, f"{f}KFactAvg[]"].mean()), 2) for f in "ABC"],
                            V5=[round(float(d.loc[m, f"{f}V HG05Avg[%]"].mean()), 2) for f in "ABC"], I5=[round(float(d.loc[m, f"{f}I HG05Avg[Amps]"].mean()), 0) for f in "ABC"]))
        out[k] = dict(nome=nome, figuras=g, etapas=res, inicio=str(d["t"].iloc[0])[:16], fim=str(d["t"].iloc[-1])[:16], n=len(d))
        print(k, len(d), [(r["etapa"], r["n"], r["DHTv"], r["P"]) for r in res])
    json.dump(out, open(os.path.join(A, "medicao_resumo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
