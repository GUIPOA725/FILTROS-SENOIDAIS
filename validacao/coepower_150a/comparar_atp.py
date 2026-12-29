"""Modelo completo × medição do AHF CoePower 150 A IGBT 3P3W (Ecoplan, 03/04/2025): 1 módulo, só reativo, 144 A por fase.
uso: python comparar_atp.py nome ["{campos de RedeHF}"]
Da medição/IHM: 377 V, corrente de saída, barramento CC 738 V. PREMISSAS: trafo 1000 kVA com Z 5 %, carga da planta não representada
(1 inversor de 5 kW só para manter a topologia do deck), distorção de fundo = harmônicas medidas na barra com o filtro ligado, fase 0."""
import ast, json, os, pickle, sys, time
import numpy as np
A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(A, "..", "..")); sys.path.insert(0, RAIZ)
from fsen import atp_ativo as aa
OUT = os.path.join(RAIZ, "gestao", "saida", "coepower_150a"); os.makedirs(OUT, exist_ok=True)
BANDAS = [(120, 780), (780, 1500), (1500, 3000), (3000, 5000), (5000, 7000), (7000, 9000), (9000, 15000)]
def esp(x, fs, f1, nc=12):
    n = int(round(nc * fs / f1)); x = np.asarray(x, float)[-n:]
    X = np.abs(np.fft.rfft(x)) / n * np.sqrt(2); return np.arange(len(X)) * f1 / nc, X
def tab(x, fs, f1):
    f, X = esp(x, fs, f1); h = lambda k: float(X[k * 12])
    return dict(I1=h(1), h={k: round(h(k), 2) for k in (3, 5, 7, 11, 13, 17, 19, 23, 25, 35, 37, 41, 43, 47, 49)},
                bandas={"%g-%g kHz" % (a / 1e3, b / 1e3): round(float(np.sqrt((X[(f >= a) & (f < b)] ** 2).sum())), 2) for a, b in BANDAS})
def medido(arq="r1_filtro_reativo", caps=(0, 1, 2, 3)):
    W = pickle.load(open(os.path.join(A, "_dados", arq + ".pkl"), "rb")); N = W["spc"]; R = {}
    for ch in ("IA", "IB", "IC", "VA"):
        L = [tab(np.nan_to_num(W["caps"][k][ch]), N * 60.0, 60.0) for k in caps]
        R[ch] = dict(I1=round(float(np.mean([q["I1"] for q in L])), 1), h={h: round(float(np.sqrt(np.mean([q["h"][h] ** 2 for q in L]))), 2) for h in L[0]["h"]},
                     bandas={b: round(float(np.sqrt(np.mean([q["bandas"][b] ** 2 for q in L]))), 2) for b in L[0]["bandas"]})
    return R
if __name__ == "__main__":
    nome = sys.argv[1]; kw = ast.literal_eval(sys.argv[2]) if len(sys.argv) > 2 else {}
    M = medido(); Vm = M["VA"]
    fundo = {h: round(100 * v / Vm["I1"], 3) for h, v in Vm["h"].items() if h != 3}
    I = np.mean([M[c]["I1"] for c in ("IA", "IB", "IC")]); V = Vm["I1"] * np.sqrt(3)
    p = dict(V=float(round(V, 1)), S_tr=1000e3, z_pct=5.0, P_drv=5e3, n_drv=1, ldc_pct=3.0, saida_igbt=False, Cx_uf=0.0, ahf=True, n_mod=1, I_mod=150.0,
             niveis=3, Vdc_ahf=738.0, fs=20e3, t_morto_us=2.0, modelo_ahf="completo", comp_harm=False, comp_reativo=False,
             q_var_ref=float(round(np.sqrt(3) * V * I)), v_fundo=fundo)
    p.update(kw); r = aa.RedeHF(**p); t0 = time.time()
    if os.environ.get("SO_LER"):
        q = aa.ler_pl4(os.path.join(OUT, nome + "_1.pl4")); o = dict(regime=aa.regime(q, r), conferencias=aa.conferencias_completo(q, r))
    else:
        o = aa.caso_completo(r, nome, OUT, tmax=0.40); q = o["com"]
    t = q["t"]; fs = 1 / float(np.median(np.diff(t))); S = {}
    for k in "ABC":
        S["I" + k] = tab(aa._ser(q["dados"], f"I:AO{k}-BUS{k}"), fs, 60.0)
    S["VA"] = tab(aa._ser(q["dados"], "V:BUSA"), fs, 60.0)
    json.dump(dict(caso=nome, campos=kw, medido=M, simulado=S, regime=o["regime"], conferencias=o["conferencias"]),
              open(os.path.join(OUT, nome + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
    print("==", nome, "%.0f s" % (time.time() - t0), "regime", o["regime"]["ok"], o["conferencias"])
    for c in ("IA", "VA"):
        for n, d in (("medido  ", M[c]), ("simulado", S[c])):
            print(" ", c, n, "fund %.1f" % d["I1"], {h: d["h"][h] for h in (5, 7, 11, 13, 41)}, d["bandas"], flush=True)
