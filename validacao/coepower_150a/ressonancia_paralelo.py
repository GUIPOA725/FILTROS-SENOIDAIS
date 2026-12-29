"""Corrente do CONVERSOR controlada: quanto da corrente chega ao barramento (|H| = I_rede_do_filtro / I_conversor) com n módulos.
O capacitor do LCL fica em paralelo com L2 + rede; ali a corrente injetada é amplificada."""
import numpy as np

LG = 2.29e-5      # H por fase: 2 trafos de 1000 kVA + rede, calibrado (1,5 x placa) no caso CASAN
RG = 1e-3
F = np.array([300, 660, 780, 1140, 1500, 1740, 2100, 2340, 2580, 2940])
for nome, C, L2, Rd in (("LCL medido (IGBT)", 32.3e-6, 51e-6, 0.06), ("LCL premissa (SiC)", 10e-6, 50e-6, 0.7)):
    for n in (1, 6):
        w = 2 * np.pi * F
        zc = (Rd + 1 / (1j * w * C)) / n
        zs = 1j * w * (L2 / n + LG) + RG
        h = np.abs(zc / (zc + zs))
        f0 = 1 / (2 * np.pi * np.sqrt((L2 / n + LG) * n * C))
        print(f"{nome}, {n} mód.: f0 {f0:.0f} Hz |", "  ".join(f"{a / 60:.0f}ª {b:.1f}" for a, b in zip(F, h)))
