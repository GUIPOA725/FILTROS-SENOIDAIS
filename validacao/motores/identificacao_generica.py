"""Identificação da rede por um arquivo de analisador qualquer (fsen/identificacao_medicao.py, REQ-INT-005).

uso: python identificacao_generica.py <arquivo do analisador> <pasta de trabalho> <kVA do trafo> <z %> <V nominal> [X/R do trafo]
A impedância de placa aqui é só o transformador (rede a montante infinita – PREMISSA); serve para o segundo caso de teste."""
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import identificacao_medicao as IM  # noqa: E402

arq, trab, kva, z, V = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
xr = float(sys.argv[6]) if len(sys.argv) > 6 else 6.0
Z = z / 100 * V ** 2 / (kva * 1e3)
X = Z * xr / (1 + xr ** 2) ** 0.5
ident = IM.do_arquivo(arq, complex(X / xr, X), trab, vn_ff=V)
print(IM.texto(ident))
for p in ident["cadastro"]["premissa"]:
    print("PREMISSA:", p)
