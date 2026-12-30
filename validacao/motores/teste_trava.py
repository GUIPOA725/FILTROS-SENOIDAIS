"""Tentativas de enganar a trava (as do revisor A5 e outras). Cada linha: esperado × obtido."""
import sys
sys.path.insert(0, "C:/PlataformaFILTROS")
from fsen import motores as M

C = M.comparar
B = dict(V={5: 8., 7: 4., 11: 3., 13: 2.}, V1=220., dht=4.39)
def m(**k):
    x = dict(B, V=dict(B["V"]))
    x.update(k)
    return x
def tempo(x=B, y=B, z=B):
    return dict(atp=x, atpdraw=y, python_t=z)
def freq(x=B, y=B):
    return dict(python_f=dict(x, origem="rede A"), ptw=dict(y, origem="relatório"))
ok = dict(**tempo(), **freq())
T = [
    ("vazio", {}, "sem_filtro", "NÃO CONFERIDO"),
    ("um motor", dict(atp=B), "sem_filtro", "NÃO CONFERIDO"),
    ("tipo errado", ok, "sem_filtr", "NÃO CONFERIDO"),
    ("tudo igual, sem medição", ok, "sem_filtro", "VERIFICADO NUMERICAMENTE"),
    ("sem ATPDraw", {k: v for k, v in ok.items() if k != "atpdraw"}, "sem_filtro", "NÃO CONFERIDO"),
    ("ordens trocadas na medição", dict(ok, medicao=dict(V={5: 4., 7: 8., 11: 3., 13: 2.}, V1=220., dht=4.39, papel="validacao")), "sem_filtro", "BLOQUEADO"),
    ("ordem ausente num motor", dict(ok, python_t=dict(V={5: 8.}, V1=220., dht=3.64)), "sem_filtro", "BLOQUEADO"),
    ("ressonância só num motor", dict(ok, python_t=m(V={**B["V"], **{41: 6.6}}, dht=5.3)), "sem_filtro", "BLOQUEADO"),
    ("fundamental diferente", dict(ok, python_t=m(V1=180., dht=5.37)), "sem_filtro", "BLOQUEADO"),
    ("distorção declarada baixa", dict(ok, python_t=m(dht=3.0)), "sem_filtro", "BLOQUEADO"),
    ("dois motores 10 % entre si", dict(ok, atpdraw=m(V={h: 1.05 * v for h, v in B["V"].items()}, dht=4.61), python_t=m(V={h: 0.95 * v for h, v in B["V"].items()}, dht=4.17)), "sem_filtro", "BLOQUEADO"),
    ("frequência 17 % abaixo da medição", dict(tempo(), **freq(m(V={h: .83 * v for h, v in B["V"].items()}, dht=3.64), m(V={h: .83 * v for h, v in B["V"].items()}, dht=3.64)),
                                             medicao=dict(B, papel="validacao")), "sem_filtro", "BLOQUEADO"),
    ("fase A +30 %, fase B −30 %", dict(ok, python_t=dict(fases={"A": {1: 220., 5: 10.4, 7: 4., 11: 3., 13: 2.}, "B": {1: 220., 5: 5.6, 7: 4., 11: 3., 13: 2.}, "C": {1: 220., 5: 8., 7: 4., 11: 3., 13: 2.}}, dht=4.39),
                                        atp=dict(fases={f: {1: 220., 5: 8., 7: 4., 11: 3., 13: 2.} for f in "ABC"}, dht=4.39)), "sem_filtro", "BLOQUEADO"),
    ("fasores opostos", dict(ok, atp=dict(fases={"A": {1: 220 + 0j, 5: 8 + 0j, 7: 4 + 0j, 11: 3 + 0j, 13: 2 + 0j}}, dht=4.39),
                             python_t=dict(fases={"A": {1: 220 + 0j, 5: -8 + 0j, 7: 4 + 0j, 11: 3 + 0j, 13: 2 + 0j}}, dht=4.39)), "sem_filtro", "BLOQUEADO"),
    ("frequência só com mesma entrada", dict(tempo(), python_f=dict(B, origem="x"), opendss=dict(B, origem="x")), "sem_filtro", "NÃO CONFERIDO"),
    ("medição de ajuste confere", dict(ok, medicao=dict(B, papel="calibracao")), "sem_filtro", "CALIBRADO"),
    ("medição sem papel", dict(ok, medicao=dict(B)), "sem_filtro", "CALIBRADO"),
    ("medição independente confere", dict(ok, medicao=dict(B, papel="validacao")), "sem_filtro", "VALIDADO COM MEDIÇÃO"),
    ("medição sem ordens", dict(ok, medicao=dict(V={}, dht=4.39, papel="validacao")), "sem_filtro", "BLOQUEADO"),
    ("senoidal só no tempo", tempo(), "senoidal", "VERIFICADO NUMERICAMENTE"),
    ("ordem pequena pelo absoluto", dict(python_t=m(V={**B["V"], **{49: 0.5}}, dht=4.40), atp=m(V={**B["V"], **{49: 0.45}}, dht=4.40), atpdraw=m(V={**B["V"], **{49: 0.45}}, dht=4.40)), "senoidal", "VERIFICADO NUMERICAMENTE"),
    ("nan", dict(ok, python_t=m(V={**B["V"], **{5: float("nan")}})), "sem_filtro", "BLOQUEADO"),
]
falhou = 0
for nome, res, tipo, esp in T:
    q = C(res, tipo)
    falhou += q["situacao"] != esp
    print("%-4s %-36s esperado %-26s obtido %s" % ("ok" if q["situacao"] == esp else "ERRO", nome, esp, q["situacao"]))
    if q["situacao"] != esp:
        print("     ", q["faltas"][:3])
print("falhas:", falhou, "| registro:", sorted(C(ok)["registro"]))
sys.exit(1 if falhou else 0)
