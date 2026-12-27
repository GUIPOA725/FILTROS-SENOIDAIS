import sys, os, pickle, json
sys.path.insert(0, r"C:/PlataformaQEE")
import numpy as np
from qee import formas_onda as fo
M = r"G:/Drives compartilhados/Engenharia/1 - SERVIÇOS/9 - QUALIDADE DE ENERGIA ELÉTRICA/5 - SERVIÇO PÚBLICO/CASAN/2-RELATÓRIO MEDICAO/MEDIÇÕES"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
os.makedirs(OUT, exist_ok=True)
for f in sorted(os.listdir(M)):
    if not f.endswith(".ddbx"): continue
    print("=====", f, flush=True)
    W = fo.ler_ondas(os.path.join(M, f))
    if not W or not W.get("caps"):
        print("  sem capturas"); continue
    print("  capturas:", len(W["caps"]), "spc", W["spc"], "fs", W["fs"], flush=True)
    R = fo.analisar_ondas(W, 220.0)
    pickle.dump({"W": W, "R": R}, open(os.path.join(OUT, f.split("_")[0].replace(" ", "_") + ".pkl"), "wb"))
    resumo = {k: (v if isinstance(v, (int, float, str, dict)) else str(type(v))) for k, v in R.items() if not isinstance(v, (list,))}
    for k, v in R.items():
        if isinstance(v, list): resumo[k] = f"lista[{len(v)}]"
    print(json.dumps(resumo, ensure_ascii=False, default=str, indent=0)[:3000], flush=True)
