"""Teste da identificação pela medição (fsen/identificacao_medicao.py) com capturas sintéticas de resposta conhecida.

Rede inventada só para o teste: E = 400 V, Z1 = 2 + j9 mΩ, reatância harmônica 12 % acima da placa, R crescendo com a ordem,
fundo de 5ª 1,5 % ∠170° e de 7ª 1,0 % ∠−150°, sequência negativa 0,6 % ∠−160°; carga em duas etapas com ruído de 1 %.
A função tem de devolver esses valores e recusar a ordem cuja corrente não varia.  uso: python teste_identificacao.py"""
import os
import sys

import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import identificacao_medicao as IM  # noqa: E402

rng = np.random.default_rng(7)
SPC, NC, W1 = 256, 4, 2 * np.pi * 60
Z1 = complex(2e-3, 9e-3)
E = 400 / np.sqrt(3) * np.sqrt(2)
ZH = {h: complex(1.2e-3 * h, 1.12 * 9e-3 * h) for h in (5, 7, 11, 13)}
FUNDO = {5: 0.015 * np.exp(1j * np.radians(170)), 7: 0.010 * np.exp(1j * np.radians(-150))}
NEG = 0.006 * np.exp(1j * np.radians(-160))
IH = {5: 0.30, 7: 0.12, 11: 0.07, 13: 0.04}          # fração da fundamental
t = np.arange(SPC * NC) / (SPC * 60.0)
caps = []
for k in range(60):
    I1 = (1200 if k % 2 else 1800) * (1 + 0.01 * rng.standard_normal()) * np.sqrt(2)
    th0 = rng.uniform(0, 2 * np.pi)                   # instante da captura
    c = dict(spc=SPC, ff_only=False)
    for j, f in enumerate("ABC"):
        d = -2 * np.pi * j / 3
        fi = np.radians(-25)
        e = E * np.cos(W1 * t + th0 + d) + abs(NEG) * E * np.cos(W1 * t + th0 - d + np.angle(NEG))
        i = I1 * np.cos(W1 * t + th0 + d + fi)
        v = e - abs(Z1) * I1 * np.cos(W1 * t + th0 + d + fi + np.angle(Z1))
        for h, z in ZH.items():
            s = IM.seq_natural(h)
            # a 13ª não acompanha a carga (corrente fixa): a função tem de recusar
            a = (IH[h] * 1800 * np.sqrt(2) if h == 13 else IH[h] * I1) * (1 + 0.01 * rng.standard_normal())
            ph = h * th0 + s * d + np.radians(40 * h)
            i = i + a * np.cos(h * W1 * t + ph)
            v = v - abs(z) * a * np.cos(h * W1 * t + ph + np.angle(z))
            if h in FUNDO:
                v = v + abs(FUNDO[h]) * E * np.cos(h * W1 * t + h * th0 + s * d + np.angle(FUNDO[h]))
        c["V" + f], c["I" + f] = v, i
    caps.append(c)
r = IM.identificar(dict(caps=caps, spc=SPC), Z1, ordens=(5, 7, 11, 13), hmax=15)
print(IM.texto(r))
falhas = []


def conf(nome, val, esp, tol):
    ok = abs(val - esp) <= tol
    print(f"  {'ok  ' if ok else 'FALHA'} {nome}: {val:.3f} (esperado {esp:.3f} ± {tol})")
    if not ok:
        falhas.append(nome)


conf("tensão a vazio (V)", r["tensao_vazio"]["E_ff_V"], 400.0, 0.5)
conf("sequência negativa (%)", r["sequencia_negativa"]["pct"], 0.6, 0.03)
conf("sequência negativa (graus)", r["sequencia_negativa"]["graus"], -160.0, 2.0)
for h in (5, 7, 11):
    d = r["ordens"][h]
    conf(f"X da {h}ª / placa", d["X_sobre_placa"], 1.12, 0.01)
    conf(f"R da {h}ª (mΩ)", d["R_mohm"], 1.2 * h, 0.4)
    if d["situacao"] != "MEDIDO":
        falhas.append(f"ordem {h} deveria ser MEDIDO")
conf("fundo da 5ª (%)", r["ordens"][5]["fundo_pct"], 1.5, 0.05)
conf("fundo da 5ª (graus)", r["ordens"][5]["fundo_graus"], 170.0, 2.0)
conf("fundo da 7ª (%)", r["ordens"][7]["fundo_pct"], 1.0, 0.05)
conf("fundo da 7ª (graus)", r["ordens"][7]["fundo_graus"], -150.0, 2.0)
conf("indutância a acrescentar (µH)", r["serie"]["L_adicional_uH"], 0.12 * 9e-3 / W1 * 1e6, 0.15)
if r["ordens"][13]["situacao"] == "MEDIDO":
    falhas.append("ordem 13 (corrente fixa) deveria ser recusada")
else:
    print("  ok   ordem 13 recusada:", r["ordens"][13]["motivo"])
if 11 in r["v_fundo"]:
    falhas.append("fundo da 11ª não existe e não pode ir para o cadastro")
print("falhas:", len(falhas), falhas)
sys.exit(1 if falhas else 0)
