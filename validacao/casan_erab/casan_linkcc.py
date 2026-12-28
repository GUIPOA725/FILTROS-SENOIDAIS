"""CASAN ERAB – efeito da oscilação (ressonância da MT excitada pelos notches) no barramento CC dos inversores, com e sem filtro.

v1.61.0 (perguntas do Guilherme 28/12/2026: o inversor pode queimar? a antirressonância do filtro de 5ª excita o link CC?).
Mesmo modelo validado (casan_solucao.K). Para cada caso: tensão de linha de pico na barra (o capacitor CC carrega no pico),
tensão CC média / máxima / ondulação, corrente eficaz do capacitor CC (C·dV/dt) e a parcela acima de 1 kHz, e o espectro da
corrente do capacitor. Saída: gestao/saida/casan_erab/linkcc.json.
O modelo agrega os 3 inversores (um retificador equivalente, C e Ldc somados) – PREMISSA: inversores iguais e em fase.
"""
import json
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.path.abspath(os.path.join(AQUI, "..", "..")))
import casan_atp as ca                  # noqa: E402
from fsen import atp_ativo as aa        # noqa: E402

OUT = os.path.join(os.path.abspath(os.path.join(AQUI, "..", "..")), "gestao", "saida", "casan_erab")
K = dict(xr_tr=5.72, xr_rede=8.0, serie_R=0.82e-3, serie_L=5.9e-6, fase_tr={"A": 1.25, "B": 1.127, "C": 1.04},
         v_fundo={5: [1.85, 172], 7: [1.55, -148]}, C_mt_nf=200.0)          # = casan_solucao.K (calibração validada)
P5 = [dict(kvar=75, h=4.8, q=50)] * 3
HP = lambda kvar, h, q: dict(kvar=kvar, h=h, q=q, tipo="passa_alta")
P7 = dict(kvar=75, h=6.72, q=50)
P11 = dict(kvar=75, h=10.56, q=50)
CASOS = {
    "S0": dict(K),
    "P5x3": dict(K, passivo=P5),
    "P5x3_7_11": dict(K, passivo=P5 + [P7, P11]),
    "P5x3_7_11q5": dict(K, passivo=P5 + [P7, HP(75, 10.56, 5.0)]),
    "P5x3_7_11q2": dict(K, passivo=P5 + [P7, HP(75, 10.56, 2.0)]),
    "P5x3_7_11q1": dict(K, passivo=P5 + [P7, HP(75, 10.56, 1.0)]),
    "P5x3_7_11q5_HP30": dict(K, passivo=P5 + [P7, HP(75, 10.56, 5.0), HP(25, 30.0, 1.0)]),
    "S0_carga20": dict(K, P_drv=0.2 * 395e3 * 3),
    "P5x3_7_11q5_carga20": dict(K, P_drv=0.2 * 395e3 * 3, passivo=P5 + [P7, HP(75, 10.56, 5.0)]),
}


def analisar(p, r):
    t, D = p["t"], p["dados"]
    f1 = r.f1
    n = int(round(1 / f1 / (t[1] - t[0])))
    sl = slice(len(t) - 3 * n, len(t))                        # últimos 3 ciclos (regime)
    va, vb, vc = (aa._ser(D, f"V:BUS{k}")[sl] for k in "ABC")
    vll_pk = float(max(np.max(np.abs(va - vb)), np.max(np.abs(vb - vc)), np.max(np.abs(vc - va))))
    vll_pk_ideal = math.sqrt(2) * r.V
    vdc = (aa._ser(D, "V:DCQ") - aa._ser(D, "V:DCN"))[sl]
    tt = t[sl]
    Zb = r.V ** 2 / r.P_drv if r.P_drv else 1.0
    Cdc = r.C_dc_uf_kw * 1e-6 * r.P_drv / 1e3
    # corrente do capacitor pelo espectro da tensão CC (I = 2πf·C·V), só até 1,5 kHz – acima disso domina o chaveamento do
    # inversor do lado do motor, que o modelo agregado não representa bem
    f = np.fft.rfftfreq(len(vdc), tt[1] - tt[0]); Vf = np.abs(np.fft.rfft(vdc - np.mean(vdc))) * 2 / len(vdc)
    bx = (f > 0) & (f <= 1500)
    Ic = 2 * np.pi * f * Cdc * Vf
    k_pk = int(np.argmax(np.where(bx, Vf, 0)))
    # corrente de alta frequência na entrada dos inversores (vai aos diodos / capacitores de EMC / barramento CC)
    ihf = 0.0
    for k in "ABC":
        i = aa._ser(D, f"I:BUS{k}-FD{k}")[sl]
        fi = np.fft.rfftfreq(len(i), tt[1] - tt[0]); Ai = np.abs(np.fft.rfft(i)) * 2 / len(i)
        ihf = max(ihf, float(np.sqrt(np.sum(Ai[fi >= 1000] ** 2) / 2)))
    return dict(Vll_pico_V=vll_pk, Vll_pico_pu=vll_pk / vll_pk_ideal, Vdc_med_V=float(np.mean(vdc)), Vdc_max_V=float(np.max(vdc)),
                Vdc_pp_V=float(np.ptp(vdc)), Icap_ate1k5_rms_A=float(np.sqrt(np.sum(Ic[bx] ** 2) / 2)),
                Icap_360_A=float(Ic[np.argmin(abs(f - 360))] / math.sqrt(2)), Vdc_pico_espectro_Hz=float(f[k_pk]),
                Iinv_hf_rms_A=ihf,
                Cdc_mF=Cdc * 1e3, P_kW=r.P_drv / 1e3)


def main(nomes):
    os.makedirs(OUT, exist_ok=True)
    arq = os.path.join(OUT, "linkcc.json")
    res = json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {}
    for nm in nomes:
        r = ca.base(3, **CASOS[nm])
        out = aa.caso_completo(r, "LCC_" + nm, os.path.join(OUT, "atp"), log=lambda *a: None, iteracoes=0, tmax=0.15)
        p = out["sem"]
        res[nm] = analisar(p, out["r"])
        res[nm]["THDv_A"] = ca.medir(p, out["r"])["A"]["THDv"]
        res[nm]["banda_2k_V"] = ca.medir(p, out["r"])["A"]["bandas"][2000]
        x = res[nm]
        print(f"{nm:22s} THDv {x['THDv_A']:5.2f} | 2k {x['banda_2k_V']:4.1f} V | Vll pico {x['Vll_pico_pu']:.3f} pu | Vdc méd {x['Vdc_med_V']:.0f} "
              f"máx {x['Vdc_max_V']:.0f} pp {x['Vdc_pp_V']:.1f} V | Icap≤1,5k {x['Icap_ate1k5_rms_A']:.0f} A (360 Hz {x['Icap_360_A']:.0f} A; pico Vdc {x['Vdc_pico_espectro_Hz']:.0f} Hz) | Iinv>1k {x['Iinv_hf_rms_A']:.0f} A")
        json.dump(res, open(arq, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CASOS))
