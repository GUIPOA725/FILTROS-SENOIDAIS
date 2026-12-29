"""Lê as formas de onda do teste do AHF CoePower 150 A 3P3W na Ecoplan (abr/2025, Dranetz HDPQ, 512 amostras/ciclo).
Só leitura na pasta de campo; o recorte vai para _dados (fora do repositório).  uso: python ler_ondas.py [nome ...]"""
import os, pickle, sys, time
sys.path.insert(0, r"C:/PlataformaQEE")
from qee import formas_onda as fo
M = r"G:/Drives compartilhados/Engenharia/5 - FILTROS-BANCOS-SINE WAVE - FORNECEDORES/8 - FILTRO ATIVO/COEPOWER/teste ecoplan"
ARQ = {"r1_filtro_reativo": "1ª rodada/filtro modo reativo_session117.ddbx",
       "r1_trafo_reativo": "1ª rodada/trafo modo reativo ahf_session140.ddbx",
       "r2_filtro": "2ª rodada/medicao_filtro_ativ.ddbx", "r2_trafo": "2ª rodada/medicao_trafo.ddbx",
       "r3_filtro": "3ª rodada/filtro.ddbx", "r3_trafo": "3ª rodada/HDPQ1_session142.ddbx"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
for k in (sys.argv[1:] or ARQ):
    t = time.time()
    try:
        W = fo.ler_ondas(os.path.join(M, ARQ[k]))
    except Exception as e:
        print(k, "ERRO", repr(e)[:300], flush=True); continue
    if not W or not W.get("caps"):
        print(k, "sem capturas", flush=True); continue
    pickle.dump(W, open(os.path.join(OUT, k + ".pkl"), "wb"))
    print("PRONTO", k, "capturas", len(W["caps"]), "spc", W["spc"], "fs", W["fs"], "%.0f s" % (time.time() - t), flush=True)
