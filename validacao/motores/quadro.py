"""Quadro que cruza os motores para os dois casos fixos: CASAN (com medição) e Fraport (projeto, sem medição).

uso: python quadro.py <pasta 'casan' do estudo do PTW> <pl4 CASAN sem filtro> <pl4 Fraport sem filtro>
Saída: gestao/saida/motores/<caso>.json (lida pela tela e pelo relatório).
"""
import contextlib
import io
import json
import os
import runpy
import sys

sys.path.insert(0, "C:/PlataformaFILTROS")
import numpy as np
from fsen import atp, atp_ativo as aa, emt, motores as M

RAIZ = "C:/PlataformaFILTROS"
pasta, pl_c, pl_f = sys.argv[1:4]
sai = RAIZ + "/gestao/saida/motores"
os.makedirs(sai, exist_ok=True)


def do_pl4(arq):
    q = atp.ler_pl4(arq)
    t = np.asarray(q["t"], float)
    m = t > t[-1] - 0.2 - 1e-9
    o = {f: emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], "V:BUS" + f), float)[m][1:]) for f in "ABC"}
    return media(o)


def media(o):
    """Média das três fases, em V eficaz por ordem."""
    V = {h: float(np.mean([abs(o[f][h]) for f in o])) / 2 ** .5 for h in o["A"]}
    return dict(V=V, V1=V[1], dht=float(np.mean([emt.dht(o[f]) for f in o])))


def roda(script, *a):
    sys.argv = [script, *a]
    with contextlib.redirect_stdout(io.StringIO()):
        return runpy.run_path(f"{RAIZ}/validacao/motores/{script}")


def grava(nome, caso, tipo, res, **k):
    q = M.comparar(res, tipo, **k)
    q.update(caso=caso, tipo=tipo, motores={m: dict(nome=M.MOTORES[m]["nome"], dht=x["dht"]) for m, x in res.items()})
    json.dump(q, open(f"{sai}/{nome}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print("==", caso, "→", q["situacao"], q["faltas"])
    print("  DHT %", {m: round(x["dht"], 2) for m, x in res.items()})
    for x in q["linhas"]:
        print("  %-9s × %-9s pior ordem %s: %s | DHT %s | %s" % (
            x["a"], x["b"], x["pior_ordem"], "–" if x["pior_pct"] is None else "%.1f %%" % x["pior_pct"],
            "–" if x["dht_pct"] is None else "%.1f %%" % x["dht_pct"], ("OK" if x["ok"] else "FORA") + " (%s ≤ %g %%)" % (x["criterio"], x["limite"])))


c = roda("casan_ptw_hiwave.py", pasta)["CASOS"]
alvo = json.load(open(RAIZ + "/validacao/casan_erab/alvo_medido.json", encoding="utf-8"))
med = next(alvo[k] for k in alvo if k.endswith("3inv"))
sem = dict(c["sem filtro"], atp=do_pl4(pl_c), medicao=dict(V={}, dht=float(np.mean([med[f]["THDv"] for f in "ABC"]))))
grava("casan_sem_filtro", "CASAN – sem filtro", "sem_filtro", sem, mesma_corrente=False)
grava("casan_passivo_ptw", "CASAN – passivo do estudo de 2024", "sintonizado", c["3 filtros passivos"])
f = roda("fraport_emt.py", "2", "0.4")
fr = dict(atp=do_pl4(pl_f), python_t=media({k: v[0] for k, v in f["r"].items()}))
# grupo da frequência: as correntes dos inversores calculadas no tempo entram na rede do trafo (placa: 2000 kVA, 6 %, X/R 8)
q = atp.ler_pl4(pl_f)
t = np.asarray(q["t"], float)
m = t > t[-1] - 0.2 - 1e-9
zb = 380 ** 2 / 2e6
Rt = 0.06 * zb / 65 ** .5
Lt = 8 * Rt / (2 * np.pi * 60)
vf = {x: {} for x in ("python_f", "opendss")}
for fase in "ABC":
    i = emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], f"I:BUS{fase}-FD{fase}"), float)[m][1:])
    r = M.Rede()
    r.ramo("P", "", 1e-7, 380 ** 2 / 1e11 / (2 * np.pi * 60))
    r.ramo("P", "BUS", Rt, Lt)
    r.ramo("P", "BUS", 40 * 8 * Rt)                              # resistor de alta frequência do trafo, o mesmo do ATP (PREMISSA)
    r.ramo("BUS", "", C=11e-9)
    r.corrente("BUS", {h: -x / 2 ** .5 for h, x in i.items() if h > 1})
    for x, v in (("python_f", r.python()), ("opendss", r.opendss())):
        vf[x][fase] = {h: abs(y) for h, y in v["BUS"].items()}
for x, v in vf.items():
    V = {h: float(np.mean([v[a][h] for a in "ABC"])) for h in v["A"]}
    fr[x] = dict(V=V, V1=fr["atp"]["V1"], dht=M.dht(V, fr["atp"]["V1"]))
grava("fraport_sem_filtro", "Fraport – sem filtro", "sem_filtro", fr)
