"""Teste do caminho sem medição (fsen/sem_medicao.py): níveis de dados, faixa e casos automáticos.  uso: python teste_sem_medicao.py"""
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import atp_ativo as HF, sem_medicao as SM  # noqa: E402

falhas = []


def conf(nome, ok):
    print(("  ok    " if ok else "  FALHA ") + nome)
    if not ok:
        falhas.append(nome)


c = lambda i, ti, tv, inec, ts=28.0, vs=8.5: dict(id=i, sem={"THDi_rede_%": ts, "THDv_%": vs}, com={"THDi_rede_%": ti, "THDv_%": tv}, I_nec=inec)
casos = [c("R", 1.3, 1.1, 909), c("Rz", 1.3, 1.0, 909), c("Rw", 1.2, 1.3, 880), c("Rh", 1.6, 7.8, 836), c("Ru", 2.4, 1.5, 960), c("P0", 21.0, 6.0, 1702)]
f = SM.faixa(casos)
g = f["grandezas"]
conf("faixa completa com os 4 casos", f["completa"] and not f["faltam"])
conf("pior THDi é o caso Ru", g["THDi_rede_com"]["caso_max"] == "Ru" and g["THDi_rede_com"]["max"] == 2.4)
conf("pior THDv é o caso Rh", g["THDv_com"]["caso_max"] == "Rh")
conf("corrente do filtro: máximo no Ru, mínimo no Rh", g["I_filtro"]["caso_max"] == "Ru" and g["I_filtro"]["caso_min"] == "Rh")
conf("o caso sem reator fica fora da faixa, como condição", g["THDi_rede_com"]["max"] < 21 and f["condicao"]["caso"] == "P0")
f2 = SM.faixa(casos[:2])
conf("faixa incompleta é declarada", not f2["completa"] and set(f2["faltam"]) == {"Rw", "Rh", "Ru"} and any("incompleta" in x for x in SM.texto(f2)))
conf("sem o caso de projeto não há faixa", "erro" in SM.faixa(casos[1:]))
conf("nível C sem medição", SM.nivel_de_dados(False)["nivel"] == "C" and SM.nivel_de_dados(False)["situacao_maxima"] == "VERIFICADO NUMERICAMENTE")
conf("nível B com medição sem rede identificada", SM.nivel_de_dados(True, 4, False)["nivel"] == "B")
conf("nível A com rede identificada", SM.nivel_de_dados(True, 189, True)["nivel"] == "A")
conf("texto PT com vírgula e EN com ponto", "1,2 a 2,4" in SM.texto(f, "pt")[0] and "1.2 to 2.4" in SM.texto(f, "en")[0])
conf("toda premissa tem fonte e dado a pedir", all(p["fonte"] and p["pedir"] for p in SM.PREMISSAS))
conf("casos de faixa existem no motor do ATP", all(k in HF.CASOS_EXTRA for k in SM.CASOS_FAIXA))
r = HF.RedeHF()
base = dict(r=r, P_med=0, drv={"simula": True}, extras=list(SM.CASOS_FAIXA))
cp = {x["id"]: x["r"] for x in HF.casos_padrao(base)}
conf("Rw aumenta a impedância em 15 %", abs(cp["Rw"].z_pct / r.z_pct - 1.15) < 1e-3)
conf("Rz reduz a impedância em 10 %", abs(cp["Rz"].z_pct / r.z_pct - 0.90) < 1e-3)
conf("Ru aplica 2 % de sequência negativa", cp["Ru"].deseq_pct == 2.0)
conf("Rh aplica o fundo de planejamento", cp["Rh"].v_fundo == dict(HF.FUNDO_PIOR))
print("falhas:", len(falhas), falhas)
sys.exit(1 if falhas else 0)
