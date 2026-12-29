"""Compara, canal a canal, o .pl4 gerado pelo ATPDraw com o da plataforma (REQ-SIM-013)."""
import sys

import numpy as np

from .atp import ler_pl4


def comparar(pl4_plataforma: str, pl4_atpdraw: str) -> dict:
    """{canal: (rms plataforma, rms ATPDraw, maior diferença ponto a ponto, diferença rms em %)} + resumo."""
    a, b = ler_pl4(pl4_plataforma), ler_pl4(pl4_atpdraw)
    A, B = ({k.replace(" ", ""): np.asarray(v, float) for k, v in q["dados"].items()} for q in (a, b))
    ta, tb = np.asarray(a["t"], float), np.asarray(b["t"], float)
    out = {}
    for k in A:
        k2, s = k, 1
        if k not in B and k[1] == ":" and "-" in k:                 # chave desenhada no sentido contrário: sinal trocado
            n1, n2 = k[2:].split("-", 1)
            k2, s = f"{k[:2]}{n2}-{n1}", -1
        if k2 in B:
            y = s * (B[k2] if len(tb) == len(ta) and np.allclose(ta, tb, atol=1e-9) else np.interp(ta, tb, B[k2]))
            r = float(np.sqrt(np.mean(A[k] ** 2)))
            out[k] = (r, float(np.sqrt(np.mean(y ** 2))), float(np.max(np.abs(A[k] - y))), 100 * float(np.sqrt(np.mean((A[k] - y) ** 2))) / (r or 1))
    return dict(canais=out, so_plataforma=sorted(set(A) - set(out)), so_atpdraw=sorted(set(B) - set(A)), pontos=(len(ta), len(tb)),
                pior_pct=max((v[3] for v in out.values()), default=None))


if __name__ == "__main__":
    r = comparar(sys.argv[1], sys.argv[2])
    for k, v in sorted(r["canais"].items(), key=lambda kv: -kv[1][3]):
        print(f"{k:18s} rms {v[0]:12.5f} {v[1]:12.5f}  max|dif| {v[2]:.3g}  dif {v[3]:.4f} %")
    print({k: v for k, v in r.items() if k != "canais"}, len(r["canais"]), "canais comparados")
