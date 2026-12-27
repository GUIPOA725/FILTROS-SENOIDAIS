import sys, os, pickle, re
sys.path.insert(0, r"C:/PlataformaQEE")
from qee import dranetz_ddb as dd
M = r"G:/Drives compartilhados/Engenharia/1 - SERVIÇOS/9 - QUALIDADE DE ENERGIA ELÉTRICA/5 - SERVIÇO PÚBLICO/CASAN/2-RELATÓRIO MEDICAO/MEDIÇÕES"
for f in sorted(os.listdir(M)):
    if f.endswith(".ddbx"):
        df = dd.grandezas(os.path.join(M, f), log=lambda *a: None)
        pickle.dump(df, open("G_" + f.split("_")[0].replace(" ", "_") + ".pkl", "wb"))
        print(f, df.shape); print([c for c in df.columns][:40])
