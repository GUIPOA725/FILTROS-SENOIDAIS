"""Análise de campo do documento de referência (REQ-DOC-022/025): tudo o que um relatório de medição feito à mão traz
(mínimo/médio/máximo por fase, espectros máximos por configuração, formas de onda anotadas, capacidade do transformador
pela IEEE C57.110) e o que vai além dele (teoria × medido, distorção × carga, alta frequência por captura, desequilíbrio).
Lê só os recortes em validacao/casan_erab/_dados. Sem nome de cliente. uso: python fig_campo.py"""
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
TEND = {"M1": "tend_dj_geral_casan_session92", "M2": "tend_inversor_500cv_session10", "M3": "tend_inversor_300cv_gerad_ses"}
ONDA = {"M1": "dj_geral_casan", "M2": "inversor_500cv", "M3": "inversor_300cv_gerad"}
NOME = {"M1": "M1 – disjuntor geral de 380 V", "M2": "M2 – entrada de um inversor de 500 cv", "M3": "M3 – inversor de 300 cv alimentado pelo gerador"}
SN_TRAFO = 2000.0; VN = 380.0; IN_TRAFO = SN_TRAFO / (np.sqrt(3) * VN / 1000)   # 2 × 1000 kVA em paralelo → 3039 A
IN_DJ = 2000.0                                                                  # disjuntor geral (relatório de campo)
PEC_R = 0.15      # PREMISSA: perda por correntes parasitas no enrolamento em pu (C57.110 indica 0,05 a 0,15 sem ensaio)
TEORIA_6P = {5: 37.6, 7: 12.6, 11: 7.0, 13: 3.4, 17: 2.9, 19: 1.7, 23: 1.1, 25: 0.7}   # % típico de 6 pulsos (tabela do relatório de campo)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "legend.fontsize": 7})


def tend(k):
    d = pickle.load(open(os.path.join(DAD, TEND[k] + ".pkl"), "rb"))
    return d[d["AVrmsAvg[Volts]"].notna()].reset_index(drop=True)


def ondas(k):
    return pickle.load(open(os.path.join(DAD, ONDA[k] + ".pkl"), "rb"))["W"]


def troca_etapa(d1):
    """Instante em que o terceiro inversor entra (salto da corrente no M1)."""
    i = d1[["AIrmsAvg[Amps]", "BIrmsAvg[Amps]", "CIrmsAvg[Amps]"]].mean(axis=1)
    return d1["t"][i > (i.min() + i.max()) / 2].iloc[0]


def etapas(k, d, t3):
    if k == "M3":
        i = d[["AIrmsAvg[Amps]", "BIrmsAvg[Amps]", "CIrmsAvg[Amps]"]].mean(axis=1)
        return [("gerador, inversor em carga", i > 0.5 * i.max())]
    return [("2 inversores de 500 cv", d["t"] < t3), ("3 inversores de 500 cv", d["t"] >= t3)]


# ---------------------------------------------------------------- tabelas mínimo / médio / máximo
GRAND = [("Tensão fase-neutro (V)", "{f}Vrms{s}[Volts]", "ABC", 1), ("Tensão fase-fase (V)", "{f}Vrms{s}[Volts]", ["A-B", "B-C", "C-A"], 1),
         ("Corrente (A)", "{f}Irms{s}[Amps]", "ABC", 0), ("DHTv (%)", "{f}VThd{s}[%]", "ABC", 2), ("DHTi (%)", "{f}IThd{s}[%]", "ABC", 1),
         ("Fator K", "{f}KFact{s}[]", "ABC", 2), ("Fator de crista da corrente", "{f}ICF{s}[]", "ABC", 2),
         ("Fator de potência", "{f}PF{s}[pu]", "ABC", 3), ("Fator de deslocamento (60 Hz)", "{f}DPF{s}[pu]", "ABC", 3)]
TOTAIS = [("Potência ativa (kW)", "TOTP(kW){s}[kW]", 0), ("Potência reativa 60 Hz (kvar)", "TOTQFnd(kVAR){s}[kVAR]", 0), ("Potência aparente (kVA)", "TOTS-arit(kVA){s}[kVA]", 0),
          ("Fator de potência total", "TOTPF{s}[pu]", 3), ("Desequilíbrio de tensão, seq. negativa (%)", "TOTVunb(NegSeq){s}[%]", 2),
          ("Desequilíbrio de corrente, seq. negativa (%)", "TOTIunb(NegSeq){s}[%]", 2)]


def _mmm(d, m, tpl, f):
    c = {s: tpl.format(f=f, s=s) for s in ("Min", "Avg", "Max")}
    if c["Avg"] not in d.columns:
        return None
    x = d.loc[m]
    mn = float(x[c["Min"]].min()) if c["Min"] in d.columns else float(x[c["Avg"]].min())
    mx = float(x[c["Max"]].max()) if c["Max"] in d.columns else float(x[c["Avg"]].max())
    return [mn, float(x[c["Avg"]].mean()), mx]


def estatistica(d, m):
    """[{grandeza, casas, fases:{A:[mín, méd, máx], …}}] de uma etapa."""
    out = []
    for nome, tpl, fases, casas in GRAND:
        v = {str(f): _mmm(d, m, tpl, f) for f in fases}
        if any(x is not None for x in v.values()):
            out.append({"grandeza": nome, "casas": casas, "fases": v})
    for nome, tpl, casas in TOTAIS:
        v = _mmm(d, m, tpl, "")
        if v is not None:
            out.append({"grandeza": nome, "casas": casas, "fases": {"total": v}})
    return out


# ---------------------------------------------------------------- espectros máximos por configuração
def espectro_max(d, m, hmax=50):
    """Máximo de cada ordem na etapa (como o relatório de campo): tensão em % e corrente em A e em % da fundamental máxima."""
    H = list(range(2, hmax + 1)); x = d.loc[m]; out = {"h": H}
    for f in "ABC":
        i1 = float(x[f"{f}I HG01Avg[Amps]"].max())
        out[f] = {"I1": i1, "Vpct": [float(x[f"{f}V HG{h:02d}Max[%]"].max()) for h in H], "IA": [float(x[f"{f}I HG{h:02d}Max[Amps]"].max()) for h in H],
                  "IA_med": [float(x[f"{f}I HG{h:02d}Avg[Amps]"].mean()) for h in H], "I1_med": float(x[f"{f}I HG01Avg[Amps]"].mean()),
                  "DHTv_max": float(x[f"{f}VThdMax[%]"].max()), "DHTi_max": float(x[f"{f}IThdMax[%]"].max())}
        out[f]["Ipct"] = [100 * a / i1 for a in out[f]["IA"]]
    return out


def fig_espectro(e, titulo, arq, teoria=False):
    H = e["h"]; x = np.arange(len(H)); w = 0.27
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 4.6), dpi=200)
    for j, f in enumerate("ABC"):
        axs[0].bar(x + (j - 1) * w, e[f]["Vpct"], w, color=COR[f], label=f"fase {f} (DHTv máx. {e[f]['DHTv_max']:.1f} %)".replace(".", ","))
        axs[1].bar(x + (j - 1) * w, e[f]["Ipct"], w, color=COR[f], label=f"fase {f} (DHTi máx. {e[f]['DHTi_max']:.1f} %; I1 = {e[f]['I1']:.0f} A)".replace(".", ","))
    if teoria:
        hh = [h for h in H if h in TEORIA_6P]
        axs[1].plot([H.index(h) for h in hh], [TEORIA_6P[h] for h in hh], "k_", ms=11, mew=1.6, label="6 pulsos típico (tabela)")
        hi = [h for h in H if h % 6 in (1, 5)]
        axs[1].plot([H.index(h) for h in hi], [100 / h for h in hi], "x", color="#888", ms=4, label="6 pulsos ideal (100/h)")
    axs[0].axhline(3, color="#b5452b", ls="--", lw=.8); axs[0].text(len(H) - 1, 3.1, "3 % por ordem (requisito do caso)", color="#b5452b", fontsize=6.3, ha="right")
    for ax, yl in zip(axs, ("tensão harmônica (% de V1)", "corrente harmônica (% de I1)")):
        ax.set_xticks(x[::1]); ax.set_xticklabels([str(h) if (h % 2 or h < 12) else "" for h in H], fontsize=5.6); ax.set_ylabel(yl); ax.legend(loc="upper right"); ax.set_xlim(-1, len(H))
    axs[0].set_title(titulo + " – máximos por ordem (registros de 30 s)", fontsize=8.3, loc="left"); axs[1].set_xlabel("ordem harmônica")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return arq


def principais(e, n=10):
    """As n ordens de maior corrente (média das fases): ordem, Hz, V% por fase, I em A e em %."""
    H = e["h"]; im = np.mean([e[f]["IA"] for f in "ABC"], axis=0); ordem = np.argsort(im)[::-1][:n]
    return [{"h": H[j], "hz": 60 * H[j], "V": [e[f]["Vpct"][j] for f in "ABC"], "IA": [e[f]["IA"][j] for f in "ABC"],
             "Ipct": float(np.mean([e[f]["Ipct"][j] for f in "ABC"])), "teoria": TEORIA_6P.get(H[j]), "ideal": (100 / H[j] if H[j] % 6 in (1, 5) else None)}
            for j in sorted(ordem, key=lambda j: H[j])]


# ---------------------------------------------------------------- transformador (IEEE C57.110)
def c57110(e, pec=PEC_R):
    """Fator de perda harmônica FHL, fator K (UL 1561, base = nominal do trafo) e corrente máxima admissível (C57.110, trafo seco)."""
    out = {}
    for f in "ABC":
        h = np.array([1] + e[f.upper()]["h"] if False else [1] + e["h"], float); i = np.array([e[f]["I1"]] + e[f]["IA"], float)
        fhl = float(np.sum((i / i[0]) ** 2 * h ** 2) / np.sum((i / i[0]) ** 2)); k_ul = float(np.sum((i / IN_TRAFO) ** 2 * h ** 2))
        imax = float(np.sqrt((1 + pec) / (1 + fhl * pec)))
        out[f] = {"FHL": fhl, "K_UL": k_ul, "Imax_pu": imax, "kVA": imax * SN_TRAFO, "contrib": ((i / i[0]) ** 2 * h ** 2).tolist(), "h": h.tolist()}
    pior = max("ABC", key=lambda f: out[f]["FHL"]); out["pior"] = pior
    out["faixa"] = {str(p): float(np.sqrt((1 + p) / (1 + out[pior]["FHL"] * p))) for p in (0.03, 0.08, 0.15)}
    return out


def fig_trafo(c, smax, arq):
    f = c["pior"]; h = np.array(c[f]["h"]); co = np.array(c[f]["contrib"]); m = (h > 1) & (co > 0.004)
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.7), dpi=200, gridspec_kw={"width_ratios": [1.5, 1]})
    axs[0].bar([str(int(x)) for x in h[m]], co[m], color="#1f3b73"); axs[0].set_xlabel("ordem harmônica"); axs[0].set_ylabel("(Ih/I1)² · h²")
    axs[0].set_title(f"Parcela de cada ordem no fator de perda FHL = {c[f]['FHL']:.2f} (fase {f})".replace(".", ","), fontsize=8, loc="left")
    axs[0].tick_params(axis="x", labelsize=6)
    nomes = ["placa\n(2 × 1000 kVA)", "admissível com\nas harmônicas", "máximo\nmedido"]; val = [SN_TRAFO, c[f]["kVA"], smax]
    b = axs[1].bar(nomes, val, color=["#9aa9c4", "#c0392b", "#2e8b57"])
    for r, v in zip(b, val):
        axs[1].text(r.get_x() + r.get_width() / 2, v + 25, f"{v:.0f} kVA", ha="center", fontsize=7)
    lo, hi = c["faixa"]["0.15"] * SN_TRAFO, c["faixa"]["0.03"] * SN_TRAFO
    axs[1].plot([1, 1], [lo, hi], color="k", lw=1.2); axs[1].text(1.08, hi, "PEC-R\n0,03", fontsize=5.8, va="center"); axs[1].set_ylim(0, 2400); axs[1].set_ylabel("kVA")
    axs[1].set_title("Capacidade (IEEE C57.110)", fontsize=8, loc="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return arq


# ---------------------------------------------------------------- teoria × medido, distorção × carga, impedância
def fig_teoria(e2, arq):
    hh = [5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37]; H = e2["h"]; x = np.arange(len(hh))
    med = [float(np.mean([e2[f]["IA_med"][H.index(h)] / e2[f]["I1_med"] * 100 for f in "ABC"])) for h in hh]
    fig, ax = plt.subplots(figsize=(7.2, 2.7), dpi=200)
    ax.bar(x - 0.27, [100 / h for h in hh], 0.27, color="#cfd6e4", label="ideal, sem indutância (100/h)")
    ax.bar(x, [TEORIA_6P.get(h, np.nan) for h in hh], 0.27, color="#9aa9c4", label="6 pulsos típico (tabela de referência)")
    ax.bar(x + 0.27, med, 0.27, color="#c0392b", label="medido na entrada do inversor de 500 cv (média)")
    for xi, v in zip(x, med):
        ax.text(xi + 0.27, v + 0.5, f"{v:.1f}".replace(".", ","), ha="center", fontsize=5.8)
    ax.set_xticks(x); ax.set_xticklabels([str(h) for h in hh]); ax.set_xlabel("ordem harmônica"); ax.set_ylabel("corrente (% da fundamental)"); ax.legend(loc="upper right")
    ax.set_title("Corrente do retificador de 6 pulsos: teoria × medição", fontsize=8.3, loc="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return dict(zip(map(str, hh), med))


def fig_carga(d1, t3, arq):
    """DHTv × corrente total (cada registro de 30 s) e tensão × corrente de 5ª ordem: a inclinação é a impedância vista pela carga."""
    i = d1[[f"{f}IrmsAvg[Amps]" for f in "ABC"]].mean(axis=1).values; thd = d1[[f"{f}VThdAvg[%]" for f in "ABC"]].mean(axis=1).values
    v1 = d1[[f"{f}V HG01Avg[Volts]" for f in "ABC"]].mean(axis=1).values if "AV HG01Avg[Volts]" in d1 else d1[[f"{f}VrmsAvg[Volts]" for f in "ABC"]].mean(axis=1).values
    out = {}; fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.8), dpi=200); m3 = (d1["t"] >= t3).values
    a, b = np.polyfit(i, thd, 1); out["dhtv_por_100A"] = float(100 * a); out["dhtv_intercepto"] = float(b)
    for m, c, l in ((~m3, "#1f3b73", "2 inversores"), (m3, "#c0392b", "3 inversores")):
        axs[0].plot(i[m], thd[m], ".", color=c, ms=3, label=l)
    xs = np.array([0, IN_DJ]); axs[0].plot(xs, a * xs + b, "k--", lw=.8, label=f"reta: {100*a:.2f} % a cada 100 A".replace(".", ","))
    axs[0].axhline(8, color="#b5452b", ls=":", lw=.8); axs[0].axhline(5, color="#b5452b", ls="--", lw=.8)
    axs[0].text(20, 8.1, "8 % (IEEE 519, barra < 1 kV)", fontsize=6, color="#b5452b"); axs[0].text(20, 5.1, "5 % (requisito do caso)", fontsize=6, color="#b5452b")
    axs[0].set_xlabel("corrente no disjuntor geral (A)"); axs[0].set_ylabel("DHTv (%) – média das fases"); axs[0].legend(loc="lower right"); axs[0].set_xlim(0, IN_DJ); axs[0].set_ylim(0, 14)
    out["corrente_para_5"] = float((5 - b) / a); out["corrente_para_8"] = float((8 - b) / a); out["dhtv_no_dj"] = float(a * IN_DJ + b)
    zs = {}
    for h, c in ((5, "#1f3b73"), (7, "#2e8b57"), (11, "#c0392b"), (13, "#8e6c1f")):
        ih = d1[[f"{f}I HG{h:02d}Avg[Amps]" for f in "ABC"]].mean(axis=1).values; vh = d1[[f"{f}V HG{h:02d}Avg[%]" for f in "ABC"]].mean(axis=1).values / 100 * v1
        z = float(np.mean(vh / ih)); zs[str(h)] = {"Z_mohm": 1000 * z, "por_ordem_mohm": 1000 * z / h}
        axs[1].plot(ih, vh, ".", color=c, ms=3, label=f"{h}ª: {1000*z:.1f} mΩ ({1000*z/h:.2f} mΩ por ordem)".replace(".", ","))
    axs[1].set_xlabel("corrente harmônica (A)"); axs[1].set_ylabel("tensão harmônica fase-neutro (V)"); axs[1].legend(loc="lower right", fontsize=6.2)
    axs[0].set_title("Distorção de tensão × carga", fontsize=8.3, loc="left"); axs[1].set_title("Vh × Ih por ordem (inclinação = impedância)", fontsize=8.3, loc="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); out["Z"] = zs; return out


# ---------------------------------------------------------------- desequilíbrio e tensão em regime
def fig_desequilibrio(d1, t3, arq):
    fig, axs = plt.subplots(2, 2, figsize=(7.4, 4.3), dpi=200); out = {}
    ax = axs[0, 0]
    for f, p in zip("ABC", ("A-B", "B-C", "C-A")):
        ax.plot(d1["t"], d1[f"{p}VrmsAvg[Volts]"], color=COR[f], lw=1, label=p)
    for y, l in ((0.93 * VN, "0,93 Vn"), (1.05 * VN, "1,05 Vn")):
        ax.axhline(y, color="#b5452b", ls="--", lw=.8); ax.text(d1["t"].iloc[1], y, " " + l, fontsize=6, color="#b5452b", va="bottom")
    ax.set_ylabel("tensão fase-fase (V)"); ax.legend(ncol=3, loc="center right"); ax.set_title("Tensão em regime e faixa adequada (PRODIST)", fontsize=8, loc="left")
    ax = axs[0, 1]
    ax.plot(d1["t"], d1["TOTVunb(NegSeq)Avg[%]"], color="#1f3b73", lw=1, label="tensão (V−/V+)"); ax.plot(d1["t"], d1["TOTIunb(NegSeq)Avg[%]"], color="#c0392b", lw=1, label="corrente (I−/I+)")
    ax.axhline(3, color="#b5452b", ls="--", lw=.8); ax.text(d1["t"].iloc[1], 3.05, " limite de tensão 3 % (PRODIST, Vn < 2,3 kV)", fontsize=6, color="#b5452b")
    ax.set_ylabel("desequilíbrio (%)"); ax.legend(loc="center right"); ax.set_title("Desequilíbrio de sequência negativa", fontsize=8, loc="left")
    for a in axs[0]:
        a.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); a.xaxis.set_major_locator(mdates.MinuteLocator(byminute=range(0, 60, 30)))
    m3 = d1["t"] >= t3; x = np.arange(3); w = 0.38
    for ax, tpl, yl, tit, ch in ((axs[1, 0], "{f}IrmsAvg[Amps]", "corrente (A)", "Corrente por fase", "I"), (axs[1, 1], "{f}VThdAvg[%]", "DHTv (%)", "DHTv por fase", "DHTv")):
        for j, (m, l, al) in enumerate(((~m3, "2 inversores", .55), (m3, "3 inversores", 1))):
            v = [float(d1.loc[m, tpl.format(f=f)].mean()) for f in "ABC"]; out[f"{ch}_{j+2}inv"] = v
            b = ax.bar(x + (j - .5) * w, v, w, color=[COR[f] for f in "ABC"], alpha=al, label=l)
            for r, vv in zip(b, v):
                ax.text(r.get_x() + r.get_width() / 2, vv, (f"{vv:.0f}" if ch == "I" else f"{vv:.2f}").replace(".", ","), ha="center", va="bottom", fontsize=6)
        ax.set_xticks(x); ax.set_xticklabels(["fase A", "fase B", "fase C"]); ax.set_ylabel(yl); ax.set_title(tit + " (claro: 2 inversores; escuro: 3)", fontsize=8, loc="left")
    out["Vunb_max"] = float(d1["TOTVunb(NegSeq)Max[%]"].max()); out["Iunb_med"] = float(d1["TOTIunb(NegSeq)Avg[%]"].mean())
    out["Vff_min"] = float(min(d1[f"{p}VrmsMin[Volts]"].min() for p in ("A-B", "B-C", "C-A"))); out["Vff_max"] = float(max(d1[f"{p}VrmsMax[Volts]"].max() for p in ("A-B", "B-C", "C-A")))
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return out


# ---------------------------------------------------------------- formas de onda: comutação e alta frequência
def captura(W, hora):
    alvo = pd.Timestamp(f"2024-03-05 {hora}"); ok = [c for c in W["caps"] if all(k in c for k in ("VA", "IA", "VB", "IB", "VC", "IC")) and not c.get("sem_tensao")]
    return min(ok, key=lambda c: abs((c["t0"] - alvo).total_seconds()))


def _fft_pct(x, spc):
    n = len(x); X = np.abs(np.fft.rfft(x)) * 2 / n; nc = n // spc; return X, nc


def fig_comutacao(W, hora, arq, titulo):
    """Um ciclo de tensão com os afundamentos de comutação marcados e a corrente ampliada em torno do zero."""
    c = captura(W, hora); spc = c["spc"]; fs = W["fs"]; t = np.arange(c["n"]) / fs * 1000; s = slice(0, int(1.25 * spc)); out = {"hora": str(c["t0"])[11:19]}
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 4.8), dpi=200)
    for f in "ABC":
        v = np.asarray(c["V" + f], float); axs[0].plot(t[s], v[s], color=COR[f], lw=.9, label=f"fase {f}")
        X = np.fft.rfft(v); nc = c["n"] // spc; Y = np.zeros_like(X); Y[nc] = X[nc]; v1 = np.fft.irfft(Y, len(v)); r = v - v1
        X2 = X.copy(); X2[:40 * nc] = 0; hf = np.fft.irfft(X2, len(v))      # só o que está acima da 40ª ordem
        pk = np.argsort(np.abs(hf[s]))[::-1]; sel = []
        for j in pk:
            if all(abs(j - q) > spc // 9 for q in sel):
                sel.append(int(j))
            if len(sel) == 6:
                break
        out[f] = {"afund_max_V": float(np.max(np.abs(r))), "afund_max_pct": float(100 * np.max(np.abs(r)) / (np.abs(v1).max())), "hf_pico_V": float(np.max(np.abs(hf)))}
        if f == "A":
            for j in sorted(sel):
                axs[0].annotate("", xy=(t[j], v[j]), xytext=(t[j], v[j] + (55 if v[j] < 0 else -55)), arrowprops=dict(arrowstyle="->", color="k", lw=.7))
            out["instantes_ms"] = [float(t[j]) for j in sorted(sel)]
    axs[0].set_ylabel("tensão fase-neutro (V)"); axs[0].legend(ncol=3, loc="upper right"); axs[0].set_title(titulo + f" – {out['hora']}", fontsize=8.3, loc="left")
    axs[0].text(0.01, 0.04, "setas: comutação dos diodos (fase A)", transform=axs[0].transAxes, fontsize=6.5)
    for f in "ABC":
        i = np.asarray(c["I" + f], float); axs[1].plot(t[s], i[s], color=COR[f], lw=.9, label=f"fase {f}")
    ip = max(np.abs(np.asarray(c["I" + f], float)).max() for f in "ABC"); axs[1].set_ylim(-0.16 * ip, 0.16 * ip); axs[1].axhline(0, color="k", lw=.5)
    axs[1].set_ylabel("corrente (A) – ampliada em torno do zero"); axs[1].set_xlabel("tempo (ms)"); axs[1].legend(ncol=3, loc="upper right")
    axs[1].text(0.01, 0.04, f"escala: ±16 % do pico ({ip:.0f} A)", transform=axs[1].transAxes, fontsize=6.5)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return out


def fig_alta_freq(W, hora, arq, titulo):
    """Espectro da tensão até 15 kHz (512 amostras por ciclo) em grupos de 200 Hz acima de 2 kHz (IEC 61000-4-7, anexo B)."""
    c = captura(W, hora); spc = c["spc"]; fs = W["fs"]; n = c["n"]; df = fs / n; out = {"hora": str(c["t0"])[11:19], "df_hz": float(df)}
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 4.6), dpi=200)
    for f in "ABC":
        v = np.asarray(c["V" + f], float); X, nc = _fft_pct(v, spc); fr = np.arange(len(X)) * df; p = 100 * X / X[nc]
        axs[0].semilogy(fr[nc:] / 1000, np.maximum(p[nc:], 1e-3), color=COR[f], lw=.6, label=f"fase {f}")
        bordas = np.arange(2000, 15001, 200); g = [float(np.sqrt(np.sum(p[(fr >= a) & (fr < a + 200)] ** 2))) for a in bordas[:-1]]
        axs[1].step(bordas[:-1] / 1000 + 0.1, g, where="mid", color=COR[f], lw=1, label=f"fase {f}")
        j = int(np.argmax(g)); out[f] = {"grupo_max_khz": float(bordas[j] / 1000 + 0.1), "grupo_max_pct": g[j], "soma_2a9k_pct": float(np.sqrt(np.sum(np.array(g)[bordas[:-1] < 9000] ** 2))),
                                        "soma_9a15k_pct": float(np.sqrt(np.sum(np.array(g)[bordas[:-1] >= 9000] ** 2)))}
    axs[0].set_ylim(1e-3, 20); axs[0].set_xlim(0, 15.4); axs[0].set_ylabel("tensão (% de V1), passo de 5 Hz"); axs[0].legend(ncol=3, loc="upper right")
    axs[0].axvspan(2, 9, color="#f2e9d0", alpha=.5, lw=0); axs[0].text(5.5, 9, "2 a 9 kHz", fontsize=6.5, ha="center")
    axs[0].set_title(titulo + f" – {out['hora']}", fontsize=8.3, loc="left")
    axs[1].set_xlim(0, 15.4); axs[1].set_ylabel("grupos de 200 Hz (% de V1)"); axs[1].set_xlabel("frequência (kHz)"); axs[1].legend(ncol=3, loc="upper right")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return out


def fig_hf_tempo(Ws, t3, arq):
    """Frequência e amplitude da oscilação de alta frequência em cada captura (uma a cada 30 s), por ponto."""
    fig, axs = plt.subplots(2, 1, figsize=(7.4, 3.8), dpi=200, sharex=True); out = {}
    for k, cor in (("M1", "#1f3b73"), ("M2", "#c0392b")):
        cs = [c for c in Ws[k]["caps"] if c.get("hf_f") and not c.get("sem_tensao")]
        t = pd.to_datetime([c["t0"] for c in cs]); f = np.array([c["hf_f"] for c in cs]); a = np.array([float(c["hf_a"]) for c in cs])
        axs[0].plot(t, f / 1000, ".", color=cor, ms=3.5, label=NOME[k]); axs[1].plot(t, a, ".", color=cor, ms=3.5, label=NOME[k])
        for nome, m in (("2inv", t < t3), ("3inv", t >= t3)):
            out[f"{k}_{nome}"] = {"n": int(m.sum()), "f_mediana_hz": float(np.median(f[m])), "f_p10": float(np.percentile(f[m], 10)), "f_p90": float(np.percentile(f[m], 90)), "a_mediana": float(np.median(a[m]))}
    for ax in axs:
        ax.axvline(t3, color="k", ls=":", lw=.8); ax.legend(loc="upper left", ncol=2)
    axs[0].text(t3, axs[0].get_ylim()[1], " entra o 3º inversor", fontsize=6.5, va="top")
    axs[0].set_ylabel("frequência dominante (kHz)"); axs[1].set_ylabel("amplitude relativa"); axs[1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); axs[1].set_xlabel("hora")
    axs[0].set_title("Oscilação de alta frequência em cada captura de forma de onda", fontsize=8.3, loc="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return out


def fig_tend_m3(d, arq):
    fig, axs = plt.subplots(4, 1, figsize=(7.2, 6.2), dpi=200, sharex=True)
    for ax, tpl, yl in zip(axs, ("{f}VrmsAvg[Volts]", "{f}IrmsAvg[Amps]", "{f}VThdAvg[%]", "{f}IThdAvg[%]"), ("tensão fase-neutro (V)", "corrente (A)", "DHTv (%)", "DHTi (%)")):
        for f in "ABC":
            ax.plot(d["t"], d[tpl.format(f=f)], color=COR[f], lw=1, label=f"fase {f}")
        ax.set_ylabel(yl); ax.legend(ncol=3, loc="lower right", bbox_to_anchor=(1, .98), borderaxespad=0)
    axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M")); axs[-1].set_xlabel("hora"); axs[0].set_title(NOME["M3"], fontsize=8.3, loc="left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return arq


def fig_onda(W, hora, arq, titulo):
    c = captura(W, hora); spc = c["spc"]; t = np.arange(c["n"]) / W["fs"] * 1000; s = slice(0, 2 * spc)
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 3.8), dpi=200, sharex=True)
    for f in "ABC":
        axs[0].plot(t[s], np.asarray(c["V" + f], float)[s], color=COR[f], lw=.9, label=f"fase {f}"); axs[1].plot(t[s], np.asarray(c["I" + f], float)[s], color=COR[f], lw=.9, label=f"fase {f}")
    axs[0].set_ylabel("tensão (V)"); axs[1].set_ylabel("corrente (A)"); axs[1].set_xlabel("tempo (ms)"); axs[0].legend(ncol=3, loc="upper right")
    axs[0].set_title(titulo + f" – {str(c['t0'])[11:19]}", fontsize=8.3, loc="left"); fig.tight_layout(); fig.savefig(os.path.join(FIG, arq)); plt.close(fig); return arq


def gerar():
    D = {k: tend(k) for k in TEND}; W = {k: ondas(k) for k in ONDA}; t3 = troca_etapa(D["M1"]); R = {"troca_3inv": str(t3), "IN_trafo_A": float(IN_TRAFO), "PEC_R": PEC_R, "pontos": {}}
    for k, d in D.items():
        R["pontos"][k] = {"nome": NOME[k], "inicio": str(d["t"].iloc[0]), "fim": str(d["t"].iloc[-1]), "registros": int(len(d)), "etapas": []}
        for j, (nome, m) in enumerate(etapas(k, d, t3)):
            e = espectro_max(d, m); arq = fig_espectro(e, f"{NOME[k]} – {nome}", f"c_{k}_espectro_max_{j}.png", teoria=(k != "M1"))
            R["pontos"][k]["etapas"].append({"nome": nome, "registros": int(m.sum()), "estat": estatistica(d, m), "principais": principais(e), "figura": arq,
                                             "c57110": ({f: {q: v for q, v in c57110(e)[f].items() if q not in ("contrib", "h")} for f in "ABC"} | {"pior": c57110(e)["pior"], "faixa": c57110(e)["faixa"]}) if k == "M1" else None})
    d1 = D["M1"]; m3 = d1["t"] >= t3; e3 = espectro_max(d1, m3); c = c57110(e3); smax = float(d1["TOTS-arit(kVA)Max[kVA]"].max())
    R["trafo"] = {"Smax_kVA": smax, "Pmax_kW": float(d1["TOTP(kW)Max[kW]"].max()), "Imax_A": float(max(d1[f"{f}IrmsMax[Amps]"].max() for f in "ABC")), "IN_DJ_A": IN_DJ,
                  "FHL": c[c["pior"]]["FHL"], "K_UL": c[c["pior"]]["K_UL"], "Imax_pu": c[c["pior"]]["Imax_pu"], "kVA_adm": c[c["pior"]]["kVA"], "faixa_pec": c["faixa"], "figura": fig_trafo(c, smax, "c_trafo_c57110.png")}
    R["teoria_medido"] = fig_teoria(espectro_max(D["M2"], D["M2"]["t"] > D["M2"]["t"].iloc[0]), "c_teoria_x_medido.png")
    R["carga"] = fig_carga(d1, t3, "c_dhtv_x_carga.png"); R["desequilibrio"] = fig_desequilibrio(d1, t3, "c_desequilibrio.png")
    R["comutacao"] = {"M1": fig_comutacao(W["M1"], "10:59:59", "c_M1_comutacao.png", "M1 – comutação e oscilação com 3 inversores"),
                      "M2": fig_comutacao(W["M2"], "10:59:59", "c_M2_comutacao.png", "M2 – comutação e oscilação na entrada do inversor")}
    R["alta_freq"] = {"M1_3inv": fig_alta_freq(W["M1"], "10:59:59", "c_M1_alta_freq_3inv.png", "M1 – tensão até 15 kHz com 3 inversores"),
                      "M1_2inv": fig_alta_freq(W["M1"], "09:52:59", "c_M1_alta_freq_2inv.png", "M1 – tensão até 15 kHz com 2 inversores")}
    R["hf_tempo"] = fig_hf_tempo(W, t3, "c_hf_tempo.png")
    fig_tend_m3(D["M3"], "c_M3_tendencia.png"); fig_onda(W["M3"], "10:40:59", "c_M3_onda.png", "M3 – formas de onda no gerador")
    json.dump(R, open(os.path.join(A, "campo_resumo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return R


if __name__ == "__main__":
    R = gerar(); t = R["trafo"]
    print("troca", R["troca_3inv"]); print("trafo", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in t.items() if k != "figura"})
    print("carga", {k: round(v, 3) for k, v in R["carga"].items() if k != "Z"}, R["carga"]["Z"]); print("deseq", R["desequilibrio"])
    print("teoria", R["teoria_medido"]); print("hf", R["hf_tempo"]); print("comut", R["comutacao"]["M1"]); print("af", R["alta_freq"])
