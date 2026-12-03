"""Compensação mínima para atender IEEE 519-2022 (TDD/individuais de corrente e THDv/individuais de tensão) no QGBT do TR05."""
import math, json, sys
R = json.load(open(sys.argv[1]))
ORD = R["espectros"]["Chiller (01/02/04) fase B"]["ordens"]
PCT = R["espectros"]["Chiller (01/02/04) fase B"]["pct"]
V, S, Z = 380.0, 2000e3, 0.06
Vph = V / math.sqrt(3); Zb = V ** 2 / S; X = Z * Zb
In = S / (math.sqrt(3) * V); Isc = In / Z


def lim_i(h, r):          # IEEE 519-2022 tabela 2 (120 V–69 kV), % de IL, harmônicas ímpares
    faixas = [(20, (4.0, 2.0, 1.5, 0.6, 0.3, 5.0)), (50, (7.0, 3.5, 2.5, 1.0, 0.5, 8.0)), (100, (10.0, 4.5, 4.0, 1.5, 0.7, 12.0)),
              (1000, (12.0, 5.5, 5.0, 2.0, 1.0, 15.0)), (1e9, (15.0, 7.0, 6.0, 2.5, 1.4, 20.0))]
    t = next(v for lim, v in faixas if r < lim)
    if h == 0: return t[5]
    return t[0] if h < 11 else t[1] if h < 17 else t[2] if h < 23 else t[3] if h < 35 else t[4]


def thdv(ih):  # ih: {h: A}
    vh = {h: i * h * X / Vph * 100 for h, i in ih.items()}
    return math.sqrt(sum(v * v for v in vh.values())), vh


def caso(i1, nome, k=1.0):
    IL = i1; r = Isc / IL
    ih = {h: i1 * p / 100 for h, p in zip(ORD[1:], PCT[1:]) if p > 1.3}
    thv0, vh0 = thdv(ih)
    tdd0 = math.sqrt(sum(i * i for i in ih.values())) / IL * 100
    # residual permitido por ordem: menor entre limite de corrente e limite de tensão individual (5 %), × k (margem)
    res = {h: min(i, k * lim_i(h, r) / 100 * IL, k * 5.0 / 100 * Vph / (h * X)) for h, i in ih.items()}
    # ajusta para TDD ≤ k·limite e THDv ≤ k·8 %
    for _ in range(200):
        tdd = math.sqrt(sum(i * i for i in res.values())) / IL * 100; thv, _ = thdv(res)
        f = min(1.0, k * lim_i(0, r) / tdd if tdd else 1, k * 8.0 / thv if thv else 1)
        if f >= 0.999: break
        res = {h: i * f for h, i in res.items()}
    ic = math.sqrt(sum((ih[h] - res[h]) ** 2 for h in ih))
    tdd = math.sqrt(sum(i * i for i in res.values())) / IL * 100; thv, vh = thdv(res)
    ih_tot = math.sqrt(sum(i * i for i in ih.values()))
    out = dict(caso=nome, k=k, i1=round(i1), isc_il=round(r, 1), lim_tdd=lim_i(0, r), ih_a=round(ih_tot), tdd_antes=round(tdd0, 1), thdv_antes=round(thv0, 1),
               v5_antes=round(vh0[5], 1), icomp_a=round(ic), tdd_depois=round(tdd, 1), thdv_depois=round(thv, 1), v5_depois=round(vh[5], 1),
               icomp_5pct=round(math.sqrt(sum(i * i for i in ih.values())) - 0.05 * i1))
    for f in (0.5, 0.8):
        n = math.ceil(ic / f / 100); cab = math.ceil(n / 6); por = math.ceil(n / cab)
        out[f"mod_{int(f*100)}"] = f"{cab*por} ({cab}×{por}) {ic/(cab*por*100)*100:.0f}%"
    return out


print(f"X = {X*1000:.2f} mΩ, Isc = {Isc/1000:.1f} kA, In = {In:.0f} A")
# validação com a medição: 2 chillers
v = caso(R["i1_tr_a"], "validação M2")
print("THDv calculado M2 sem filtro:", v["thdv_antes"], "% (medido 6,5–6,9 %)")
res = []
for i1, nome in ((R["casos"][0]["i1_a"], "M2 – 2 chillers (medido)"), (R["casos"][1]["i1_a"], "M3 – 3 chillers"), (R["casos"][2]["i1_a"], "M4 – 4 chillers")):
    for k in (1.0, 0.8):
        c = caso(i1, nome, k); res.append(c); print(c)
json.dump(dict(X_mohm=X * 1000, isc_ka=Isc / 1000, casos=res), open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
