"""Bancada da Electric com o AHF CoePower 150 A (30/09/2024): carga com 5ª harmônica, sequência positiva e negativa. Só leitura."""
import os, pickle, sys
sys.path.insert(0, r"C:/PlataformaQEE")
import numpy as np
from qee import formas_onda as fo
B = r"G:/Drives compartilhados/Engenharia/5 - FILTROS-BANCOS-SINE WAVE - FORNECEDORES/8 - FILTRO ATIVO/COEPOWER/medicao e teste electric"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
n = sys.argv[1]
f = {"01": "carga com 5 harm seq positiva/coepower_01.", "02": "carga com 5 harm seq negativa/coepower_02."}[n]
for ext in ("DDB", "dv7"):
    try:
        W = fo.ler_ondas(os.path.join(B, f + ext))
    except Exception as e:
        print(n, ext, "ERRO", repr(e)[:200]); continue
    if not W or not W.get("caps"): print(n, ext, "sem capturas"); continue
    pickle.dump(W, open(os.path.join(OUT, "bancada_%s_%s.pkl" % (n, ext)), "wb"))
    c = W["caps"]; print(n, ext, "capturas", len(c), "spc", W["spc"], "fs", W["fs"], "chaves", list(c[0].keys())[:12]); break
