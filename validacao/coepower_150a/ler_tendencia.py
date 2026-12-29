"""Registros periódicos (tendência) dos .ddbx da Ecoplan → _dados/<nome>_tend.pkl. Só leitura. uso: python ler_tendencia.py [nome ...]"""
import os, pickle, sys, time
sys.path.insert(0, r"C:/PlataformaQEE"); sys.argv, nomes = sys.argv[:1], sys.argv[1:]
from qee import dranetz_ddb as dd
M = r"G:/Drives compartilhados/Engenharia/5 - FILTROS-BANCOS-SINE WAVE - FORNECEDORES/8 - FILTRO ATIVO/COEPOWER/teste ecoplan"
ARQ = {"r1_filtro_reativo": "1ª rodada/filtro modo reativo_session117.ddbx", "r1_trafo_reativo": "1ª rodada/trafo modo reativo ahf_session140.ddbx",
       "r2_filtro": "2ª rodada/medicao_filtro_ativ.ddbx", "r2_trafo": "2ª rodada/medicao_trafo.ddbx",
       "r3_filtro": "3ª rodada/filtro.ddbx", "r3_trafo": "3ª rodada/HDPQ1_session142.ddbx"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
for k in (nomes or ARQ):
    t = time.time()
    try:
        D = dd.grandezas(os.path.join(M, ARQ[k]), log=lambda *a: None)
    except Exception as e:
        print(k, "ERRO", repr(e)[:300], flush=True); continue
    pickle.dump(D, open(os.path.join(OUT, k + "_tend.pkl"), "wb"))
    d = D[0] if isinstance(D, tuple) else D
    print("PRONTO", k, type(d).__name__, getattr(d, "shape", ""), str(d["t"].iloc[0]), str(d["t"].iloc[-1]), "%.0f s" % (time.time() - t), [c for c in d.columns][:60], flush=True)
