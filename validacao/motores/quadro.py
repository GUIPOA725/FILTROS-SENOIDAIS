"""Quadro que cruza os motores para os dois casos fixos: CASAN (com medição) e Fraport (projeto, sem medição).

uso: python quadro.py <pasta 'casan' do estudo do PTW> <pl4 CASAN sem filtro> <pl4 Fraport sem filtro> [pasta dos pacotes do ATPDraw da CASAN]
A pasta dos pacotes (fsen.atpdraw_pacote) traz, por caso, o .pl4 que o ATPDraw gravou pelo F2 e o da plataforma em "plataforma" (REQ-SIM-048).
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
pac = sys.argv[4] if len(sys.argv) > 4 else ""
sai = RAIZ + "/gestao/saida/motores"
os.makedirs(sai, exist_ok=True)


def do_pl4(arq, origem="caso do ATP"):
    q = atp.ler_pl4(arq)
    t = np.asarray(q["t"], float)
    m = t > t[-1] - 0.2 - 1e-9
    o = {f: emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], "V:BUS" + f), float)[m][1:]) for f in "ABC"}
    return media(o, origem)


def do_pacote(caso):
    """(ATP da plataforma, ATPDraw pelo F2) de um pacote, ou (None, None) se o ATPDraw ainda não rodou ou está mais antigo que a rede."""
    d = os.path.join(pac, caso)
    a, b, x = os.path.join(d, "plataforma", caso + ".pl4"), os.path.join(d, caso + ".pl4"), os.path.join(d, caso + ".xml")
    if not (pac and os.path.exists(a) and os.path.exists(b) and os.path.getmtime(b) >= os.path.getmtime(x)):
        return None, None
    return do_pl4(a), do_pl4(b, "mesma rede, rodada no ATPDraw pelo F2")


def media(o, origem=""):
    """Por fase, fasor eficaz por ordem (a trava compara fase a fase); "V" e "V1" são a média, para as contas de apoio."""
    V = {h: float(np.mean([abs(o[f][h]) for f in o])) / 2 ** .5 for h in o["A"]}
    return dict(V=V, V1=V[1], fases={f: {h: complex(x) / 2 ** .5 for h, x in o[f].items()} for f in o},
                dht=float(np.mean([emt.dht(o[f]) for f in o])), dht_fases={f: float(emt.dht(o[f])) for f in o}, origem=origem)


def medicao_casan():
    """Medição no DJ geral com os 3 inversores: uma só definição (média das capturas de onda, por fase e por ordem, tensão fase-neutro
    eficaz) e a faixa de 5 a 95 % das capturas. Esta medição entrou no ajuste do modelo (impedância por fase e 5ª/7ª de fundo)."""
    import pickle
    from fsen import sequencias as S
    caps = [x for x in pickle.load(open(RAIZ + "/validacao/casan_erab/_dados/dj_geral_casan.pkl", "rb"))["W"]["caps"] if not x["ff_only"]]
    i1 = np.array([abs(S.fasores(x["IA"], x["spc"], [1])[1]) for x in caps])
    caps = [x for x, i in zip(caps, i1) if i > .9 * i1.max()]
    E = {f: [S.fasores(x["V" + f], x["spc"], range(1, 51)) for x in caps] for f in "ABC"}
    fases = {f: {h: float(np.mean([abs(q[h]) for q in E[f]])) for h in range(1, 51)} for f in "ABC"}
    faixa = {f: {h: tuple(float(v) for v in np.percentile([abs(q[h]) for q in E[f]], [5, 95])) for h in range(1, 51)} for f in "ABC"}
    d = {f: 100 * float(np.sqrt(sum(v ** 2 for h, v in fases[f].items() if h > 1))) / fases[f][1] for f in "ABC"}
    return dict(fases=fases, faixa=faixa, dht=float(np.mean(list(d.values()))), dht_fases=d, papel="calibracao", capturas=len(caps),
                origem="Dranetz no DJ geral, capturas de onda com 3 inversores")


def fase_neutro(x, origem):
    """Resultado da frequência em tensão de linha → fase-neutro, para ficar na mesma base do tempo e da medição."""
    return dict(x, V={h: v / 3 ** .5 for h, v in x["V"].items()}, V1=x["V1"] / 3 ** .5, origem=origem)


def roda(script, *a):
    sys.argv = [script, *a]
    with contextlib.redirect_stdout(io.StringIO()):
        return runpy.run_path(f"{RAIZ}/validacao/motores/{script}")


def grava(nome, caso, tipo, res, **k):
    q = M.comparar(res, tipo, **k)
    q.update(caso=caso, tipo=tipo, motores={m: dict(nome=M.MOTORES[m]["nome"], dht=x["dht"], dht_fases=x.get("dht_fases"), origem=x.get("origem", ""),
                                                 V1=x.get("V1") or float(np.mean([abs(v[1]) for v in x["fases"].values()]))) for m, x in res.items()})
    json.dump(q, open(f"{sai}/{nome}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print("==", caso, "→", q["situacao"], q["faltas"])
    print("  DHT %", {m: round(x["dht"], 2) for m, x in res.items()})
    for x in q["linhas"]:
        print("  %-9s × %-9s pior ordem %s fase %s: %s | V1 %s | DHT %s | %s" % (
            x["a"], x["b"], x["pior_ordem"], x["pior_fase"], "–" if x["pior_pct"] is None else "%.1f %%" % x["pior_pct"],
            "–" if x["fundamental_pct"] is None else "%.1f %%" % x["fundamental_pct"],
            "–" if x["dht_pct"] is None else "%.1f %%" % x["dht_pct"], ("OK" if x["ok"] else "FORA") + " (%s ≤ %g %%)" % (x["criterio"], x["limite"])))
        for y in x["fora"][:6]:
            print("        ", y)


c = roda("casan_ptw_hiwave.py", pasta)["CASOS"]
fc, f = roda("casan_emt.py", "2", "0.4"), roda("fraport_emt.py", "2", "0.4")
alvo = json.load(open(RAIZ + "/validacao/casan_erab/alvo_medido.json", encoding="utf-8"))
med = next(alvo[k] for k in alvo if k.endswith("3inv"))
OT = "mesmos parâmetros do caso do ATP (mesma rede e premissas; integrador próprio)"
t_ = {n: media({k: v[0] for k, v in f["r"].items()}, OT) for n, f in (("casan", fc), ("fraport", f))}
OF = {"ptw": "relatório gravado do PTW (estudo de 2024)", "python_f": "rede lida da entrada do PTW", "opendss": "rede lida da entrada do PTW"}
c = {k: {m: fase_neutro(x, OF[m]) for m, x in v.items()} for k, v in c.items()}
sem = dict(c["sem filtro"], atp=do_pl4(pl_c), python_t=t_["casan"], medicao=medicao_casan())
_a, _d = do_pacote("sem_filtro_0")
if _d:
    sem["atpdraw"] = _d
grava("casan_sem_filtro", "CASAN – sem filtro", "sem_filtro", sem, mesma_corrente=False)
pas = dict(c["3 filtros passivos"])
_a, _d = do_pacote("passivo_et133_0")
if _d:                                                           # com filtro no tempo: ATP, ATPDraw e Python com o mesmo ramo do cadastro
    os.environ["ALT"] = "passivo_ET133"
    try:
        _fp = roda("casan_emt.py", "2", "0.4")
    finally:
        os.environ.pop("ALT", None)
    pas.update(atp=_a, atpdraw=_d, python_t=media({k: v[0] for k, v in _fp["r"].items()}, OT))
grava("casan_passivo_ptw", "CASAN – passivo do estudo de 2024", "sintonizado", pas, mesma_corrente=False)
ef = lambda x: [float(x.real) / 2 ** .5, float(x.imag) / 2 ** .5]
json.dump(dict(V=t_["fraport"]["V"], I={d: {h: [ef(emt.ordens(f["T"], f["D"][f"I{d}{k}"])[h]) for k in "ABC"] for h in range(1, 50, 2)} for d in "1234"}),
          open(sai + "/fraport_correntes.dat", "w"))
fr = dict(atp=do_pl4(pl_f), python_t=t_["fraport"])
OFR = "corrente tirada do ATP, na rede do trafo (mesma entrada: confere só a conta)"
# grupo da frequência: as correntes dos inversores calculadas no tempo entram na rede do trafo (2000 kVA, 6 %)
q = atp.ler_pl4(pl_f)
t = np.asarray(q["t"], float)
m = t > t[-1] - 0.2 - 1e-9
zb = 380 ** 2 / 2e6
Rt = 0.00888 * zb                                                # R e X do caso do ATP
Xt = 0.05932 * zb
Lt = Xt / (2 * np.pi * 60)
vf = {x: {} for x in ("python_f", "opendss")}
for fase in "ABC":
    i = emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], f"I:BUS{fase}-FD{fase}"), float)[m][1:])
    r = M.Rede()
    r.ramo("P", "", 1e-7, 380 ** 2 / 1e11 / (2 * np.pi * 60))
    r.ramo("P", "BUS", Rt, Lt)
    r.ramo("P", "BUS", 40 * Xt)                              # resistor de alta frequência do trafo, o mesmo do ATP (PREMISSA)
    r.ramo("BUS", "", C=11e-9)
    r.corrente("BUS", {h: -x / 2 ** .5 for h, x in i.items() if h > 1})
    for x, v in (("python_f", r.python()), ("opendss", r.opendss())):
        vf[x][fase] = {h: abs(y) for h, y in v["BUS"].items()}
for x, v in vf.items():
    V = {h: float(np.mean([v[a][h] for a in "ABC"])) for h in v["A"]}
    fr[x] = dict(V=V, V1=fr["atp"]["V1"], dht=M.dht(V, fr["atp"]["V1"]), origem=OFR,
                 fases={a: {**{1: abs(fr["atp"]["fases"][a][1])}, **v[a]} for a in "ABC"})
grava("fraport_sem_filtro", "Fraport – sem filtro", "sem_filtro", fr)
