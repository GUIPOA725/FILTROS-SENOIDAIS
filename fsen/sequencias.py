"""Fases ABC <-> componentes simétricas 0, 1, 2 em cada ordem harmônica (REQ-SIM-036).

Fortescue aplicado ordem por ordem. Só na rede equilibrada cada ordem cai numa única sequência (3k+1 positiva, 3k+2 negativa, 3k zero);
com desequilíbrio toda ordem tem as três, e por isso a simulação em ABC usa os fasores de cada fase.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable

import numpy as np

A = np.exp(2j * np.pi / 3)
T = np.array([[1, 1, 1], [1, A ** 2, A], [1, A, A ** 2]])            # abc = T · 012
Ti = np.linalg.inv(T)
NOMES = ("zero", "positiva", "negativa")


def para_012(abc) -> np.ndarray:
    return Ti @ np.asarray(abc, complex)


def para_abc(s012) -> np.ndarray:
    return T @ np.asarray(s012, complex)


def esperada(h: int) -> int:
    """Sequência da ordem h numa rede equilibrada (a única que o HI_WAVE do PTW considera: manual, cap. 2)."""
    return h % 3


def fasores(x: np.ndarray, por_ciclo: int, ordens: Iterable[int]) -> Dict[int, complex]:
    """Fasor eficaz (referência cosseno) de cada ordem, com um número inteiro de ciclos."""
    n = len(x) // por_ciclo
    X = np.fft.rfft(np.asarray(x[:n * por_ciclo], float)) * 2 ** .5 / (n * por_ciclo)
    return {h: X[h * n] for h in ordens}


def medir(caps, ordens=range(1, 51), canais=("VA", "VB", "VC", "IA", "IB", "IC")) -> Dict[str, Any]:
    """Média das capturas com o ângulo referido à fundamental de VA de cada captura: {h: vetor de 3 fasores}."""
    V, I = {h: [] for h in ordens}, {h: [] for h in ordens}
    for c in caps:
        if any(k not in c or len(c[k]) < c["spc"] for k in canais):
            continue
        f = [fasores(c[k], c["spc"], ordens) for k in canais]
        t = np.angle(f[0][1])
        for h in ordens:
            g = np.exp(-1j * h * t)
            V[h].append([x[h] * g for x in f[:3]])
            I[h].append([x[h] * g for x in f[3:]])
    n = len(V[1])
    return dict(V={h: np.mean(v, 0) for h, v in V.items()}, I={h: np.mean(v, 0) for h, v in I.items()}, n=n,
                Iabs={h: np.mean(np.abs(v), 0) for h, v in I.items()}, Vabs={h: np.mean(np.abs(v), 0) for h, v in V.items()})


def resolver(rede1, rede0, no: str, I_abc: Dict[int, Any]) -> Dict[int, np.ndarray]:
    """Tensão ABC (V fase-neutro) no nó `no` para as correntes de carga I_abc: ABC -> 012, uma rede por sequência, 012 -> ABC.

    rede1 = fsen.motores.Rede das sequências positiva e negativa (iguais em cabo, trafo e filtro); rede0 = da sequência zero.
    """
    V = {}
    hs = [h for h in I_abc if h > 1]
    z1, z0 = (dict(zip(hs, r.impedancia(no, hs, True))) for r in (rede1, rede0))
    for h in hs:
        i = para_012(I_abc[h])
        V[h] = para_abc(-np.array([z0[h], z1[h], z1[h]]) * i)          # corrente sai da barra para a carga
    return V


def dht_fases(V: Dict[int, Any], V1) -> np.ndarray:
    return 100 * np.sqrt(sum(np.abs(v) ** 2 for h, v in V.items() if h > 1)) / np.abs(V1)
