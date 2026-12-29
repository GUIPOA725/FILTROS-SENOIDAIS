"""CASAN ERAB Chapecó – calibração do modelo ATP contra a medição (Dranetz 05/03/2024) e casos passivo × ativo."""
import sys, os, json, math, dataclasses, time
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import numpy as np
from fsen import atp_ativo as aa
from fsen import casos_campo as _cc
OUT = os.environ.get("CASAN_ATP_OUT") or os.path.join(RAIZ, "gestao", "saida", "casan_erab", "atp")
# v1.62.0 – a rede vem do caso de campo (fonte única): um ramo por transformador (2 × 1000 kVA, cabos próprios), SEM equivalente
_CAL = _cc.carregar("casan_erab_chapeco")["calibracao_atp"]
K_REDE = dict(trafos=[dict(t) for t in _CAL["trafos"]], xr_tr=_CAL["xr_tr"], serie_R=_CAL["serie_R"], serie_L=_CAL["serie_L"], xr_rede=_CAL["xr_rede"],
              fase_tr=dict(_CAL["fase_tr"]), v_fundo={int(h): list(v) for h, v in _CAL["v_fundo"].items()})
os.makedirs(OUT, exist_ok=True)
ALVO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "alvo_medido.json")))

IT_AHF = 5     # iterações da referência do AHF (ponto fixo carga ↔ filtro); a convergência fica gravada em cada JSON


def base(n=3, **kw):
    p = dict(V=388.0, S_tr=2000e3, z_pct=5.98, scc_mva=80.0, P_drv=395e3 * n, n_drv=n, lac_pct=0.0, ldc_pct=3.0,
             cabo_m=30.0, cabo_par=4, ahf=False, saida_igbt=True, fsw_inv=2000.0)
    p.update(K_REDE if "trafos" not in kw else {})   # S_tr/z_pct ficam só como base; o deck usa os ramos de 'trafos'
    p.update(kw)
    return aa.RedeHF(**p)

def medir(pl4, r):
    t, D = pl4["t"], pl4["dados"]
    res = {}
    for k in "ABC":
        v = aa._ser(D, f"V:BUS{k}"); i = aa._ser(D, f"I:TR{k}-BUS{k}")
        f, Av, _ = aa.espectro_rms(t, v, r.f1); f, Ai, _ = aa.espectro_rms(t, i, r.f1)
        v1 = Av[2]; i1 = Ai[2]
        hs = (5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37)
        thdv = 100 * math.sqrt(sum(Av[2 * h] ** 2 for h in range(2, 51))) / v1
        thdi = 100 * math.sqrt(sum(Ai[2 * h] ** 2 for h in range(2, 51))) / i1
        df = f[1] - f[0]
        bands = {}
        for lo in range(1500, 14000, 500):
            sel = (f >= lo) & (f < lo + 500)
            bands[lo] = float(math.sqrt(np.sum(Av[sel] ** 2) / 2))
        sel = (f >= 1500) & (f < 14000)
        res[k] = {"V1": v1 / math.sqrt(2), "I1": i1 / math.sqrt(2), "THDv": thdv, "THDi": thdi,
                  "Vh": {h: 100 * Av[2 * h] / v1 for h in hs}, "Ih": {h: Ai[2 * h] / math.sqrt(2) for h in hs},
                  "Vhf_pct": 100 * math.sqrt(np.sum(Av[sel] ** 2) / 2) / (v1 / math.sqrt(2)), "bandas": bands}
    return res

def comparar(sim, alvo):
    for k in "ABC":
        s, m = sim[k], alvo[k]
        print(f"  {k}: THDv sim {s['THDv']:.2f} / med {m['THDv']:.2f} | THDi {s['THDi']:.1f}/{m['THDi']:.1f} | I1 {s['I1']:.0f}/{m['I1']:.0f} | "
              f"V5 {s['Vh'][5]:.2f}/{m['Vh']['5']:.2f} V7 {s['Vh'][7]:.2f}/{m['Vh']['7']:.2f} V11 {s['Vh'][11]:.2f}/{m['Vh']['11']:.2f} "
              f"V13 {s['Vh'][13]:.2f}/{m['Vh']['13']:.2f} | I5 {s['Ih'][5]:.0f}/{m['Ih']['5']:.0f} I7 {s['Ih'][7]:.0f}/{m['Ih']['7']:.0f} "
              f"I11 {s['Ih'][11]:.0f}/{m['Ih']['11']:.0f} | HF {s['Vhf_pct']:.2f} %")

def rodar(nome, r, alvo=None, tmax=0.15):
    t0 = time.time()
    pl4, arq = aa.rodar_caso(r, nome, OUT, tmax=tmax)
    sim = medir(pl4, r)
    json.dump(sim, open(os.path.join(OUT, nome + ".json"), "w"), indent=1, default=float)
    print(f"== {nome} ({time.time()-t0:.0f} s)")
    if alvo: comparar(sim, alvo)
    return sim, pl4

if __name__ == "__main__":
    import ast
    nome = sys.argv[1]; n = int(sys.argv[2]); kw = ast.literal_eval(sys.argv[3]) if len(sys.argv) > 3 else {}
    rodar(nome, base(n, **kw), ALVO["DJ_3inv" if n == 3 else "DJ_2inv"])
