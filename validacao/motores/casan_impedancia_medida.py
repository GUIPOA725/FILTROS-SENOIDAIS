"""CASAN – impedância da rede vista do DJ geral, tirada da própria medição, por ordem.

Para cada ordem h e cada captura: V_h e I_h em componente de sequência (5ª e 11ª negativa; 7ª e 13ª positiva), com o ângulo referido
à fundamental da tensão a vazio (E1 = V1 + Z1·I1). Ajuste por mínimos quadrados de V_h = Vf_h − Z_h·I_h em todas as capturas (as duas
etapas de carga dão a variação de corrente). Compara Z_h com o modelo de placa (rede + 2 trafos + cabos)."""
import os
import pickle
import sys

import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import sequencias as S  # noqa: E402

caps = [x for x in pickle.load(open(RAIZ + "/validacao/casan_erab/_dados/dj_geral_casan.pkl", "rb"))["W"]["caps"] if not x["ff_only"]]
a = np.exp(2j * np.pi / 3)
Z1 = 1.81e-3 + 8.46e-3j                                   # 60 Hz: rede + 2 trafos em paralelo + cabos até o CCM (placa e PTW)
HS = {5: -1, 7: 1, 11: -1, 13: 1, 17: -1, 19: 1}
dados = {h: [] for h in HS}
for x in caps:
    F = {g: [S.fasores(x[g + f], x["spc"], [1] + list(HS)) for f in "ABC"] for g in "VI"}
    seq = lambda g, h, s: (F[g][0][h] + a ** s * F[g][1][h] + a ** (2 * s) * F[g][2][h]) / 3
    e1 = seq("V", 1, 1) + Z1 * seq("I", 1, 1)
    i1 = abs(seq("I", 1, 1))
    for h, s in HS.items():
        r = np.exp(-1j * h * np.angle(e1))                # deslocamento no tempo: fundamental da tensão a vazio da fase A em 0°
        dados[h].append((seq("V", h, s) * r, seq("I", h, s) * r, i1))
print(f"{len(caps)} capturas | ordem | Z medida (mΩ) | Z de placa (mΩ) | X medida / X placa | fundo (% de 230 V) | resíduo do ajuste (%)")
for h in HS:
    V, I, i1 = (np.array(q) for q in zip(*dados[h]))
    A = np.column_stack([np.ones(len(V)), -I])
    (vf, z), *_ = np.linalg.lstsq(A, V, rcond=None)
    res = np.sqrt(np.mean(abs(A @ np.array([vf, z]) - V) ** 2)) / np.mean(abs(V)) * 100
    zp = Z1.real + 1j * h * Z1.imag
    print(f"  {h:2d} | {z.real * 1e3:6.2f} + j{z.imag * 1e3:6.2f} | {zp.real * 1e3:5.2f} + j{zp.imag * 1e3:6.2f} | {z.imag / zp.imag:5.2f} | "
          f"{abs(vf) / 230.6 * 100:5.2f} ∠{np.degrees(np.angle(vf)):6.1f}° | {res:4.1f}")
    for nome, m in (("3 inv", i1 > .9 * i1.max()), ("2 inv", (i1 > .55 * i1.max()) & (i1 < .8 * i1.max()))):
        print(f"       {nome}: |V| {np.mean(abs(V[m])):6.2f} V  |I| {np.mean(abs(I[m])):6.1f} A  |V|/|I| {np.mean(abs(V[m])) / np.mean(abs(I[m])) * 1e3:6.2f} mΩ  "
              f"ângulo V−I {np.degrees(np.angle(np.mean(V[m] / I[m]))):6.1f}°")
