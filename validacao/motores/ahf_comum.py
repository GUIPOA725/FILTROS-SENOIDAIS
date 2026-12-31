"""Funções comuns do quadro dos cinco motores COM filtro ativo (REQ-SIM-052): leitura do caso do ATP, linha do quadro e gravação.

Usado por fraport_ahf_quadro.py e casan_ahf_quadro.py. Ordens comparadas: as características de 6 pulsos, da 5ª à 49ª.
"""
import json
import math
import sys

sys.path.insert(0, "C:/PlataformaFILTROS")
import numpy as np
from fsen import atp, atp_ativo as aa, emt, motores as M

H = [h for h in range(5, 50) if h % 6 in (1, 5)]                  # ordens que o filtro compensa


def espectros(arq):
    """Do .pl4: por fase, amplitude complexa de pico por ordem de V da barra, I da rede (Ig), I da carga (Ic) e I do filtro (If, soma dos módulos)."""
    q = atp.ler_pl4(arq)
    t = np.asarray(q["t"], float)
    m = t > t[-1] - 0.2 - 1e-9
    o = lambda n: emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], n), float)[m][1:])
    s = lambda a, b: {h: a[h] + b[h] for h in a}
    out, nmod = {}, 0
    for f in "ABC":
        filt, g = o(f"I:AO{f}-XB{f}"), 1
        while True:                                               # módulos 1, 2, … até acabar
            try:
                filt = s(filt, o(f"I:AO{g}{f}-XB{f}"))
            except KeyError:
                break
            g += 1
        nmod = g
        out[f] = dict(V=o("V:BUS" + f), Ig=o(f"I:TR{f}-BUS{f}"), Ic=o(f"I:BUS{f}-FD{f}"), If=filt)
    out["n_mod"] = nmod
    return out


def sem_filtro(arq):
    """Do .pl4 sem filtro: V da barra e I da carga por fase (para a parcela que já existia antes do filtro)."""
    q = atp.ler_pl4(arq)
    t = np.asarray(q["t"], float)
    m = t > t[-1] - 0.2 - 1e-9
    o = lambda n: emt.ordens(t[m][1:], np.asarray(aa._ser(q["dados"], n), float)[m][1:])
    return {f: dict(V=o("V:BUS" + f), Ig=o(f"I:TR{f}-BUS{f}"), Ic=o(f"I:BUS{f}-FD{f}")) for f in "ABC"}


def linha(nome, V, I, origem, chave=""):
    """V, I = {fase: {ordem: pico (complexo ou módulo)}}. DHT só com as ordens características (5ª a 49ª), igual em todos os motores."""
    d = lambda x: {f: 100 * math.sqrt(sum(abs(x[f][h]) ** 2 for h in H)) / abs(x[f][1]) for f in "ABC"}
    dv, di = d(V), d(I)
    return dict(nome=nome, chave=chave, _fases={f: {h: V[f][h] for h in [1] + H} for f in "ABC"}, origem=origem, dht_v=float(np.mean(list(dv.values()))), dht_i=float(np.mean(list(di.values()))), dht_v_fases=dv, dht_i_fases=di,
                V={h: float(np.mean([abs(V[f][h]) for f in "ABC"])) / 2 ** .5 for h in [1] + H},
                I={h: float(np.mean([abs(I[f][h]) for f in "ABC"])) / 2 ** .5 for h in [1] + H})


def fechar(caso, res, arq, extra=None, deck=""):
    """Compara cada motor com o primeiro (ATP), imprime o quadro, grava o .json e passa o caso pela trava de confiança (tipo 'ahf')."""
    ref = res[0]
    print("%-30s %8s %8s | pior ordem em V (dif. %% do ATP) | pior ordem em I" % ("motor", "DHT V %", "DHT I %"))
    for x in res:
        pv = max(H, key=lambda h: abs(x["V"][h] - ref["V"][h]))
        pi = max(H, key=lambda h: abs(x["I"][h] - ref["I"][h]))
        x["pior_v"] = dict(ordem=pv, dif_pct_V1=100 * (x["V"][pv] - ref["V"][pv]) / ref["V"][1])
        x["pior_i"] = dict(ordem=pi, dif_pct_I1=100 * (x["I"][pi] - ref["I"][pi]) / ref["I"][1])
        print("%-30s %8.2f %8.2f | %2dª %+.3f %% de V1 | %2dª %+.3f %% de I1" % (x["nome"], x["dht_v"], x["dht_i"], pv, x["pior_v"]["dif_pct_V1"], pi, x["pior_i"]["dif_pct_I1"]))
    R = {x["chave"]: dict(fases=x.pop("_fases"), dht=x["dht_v"], dht_fases=x["dht_v_fases"], origem=x["origem"]) for x in res if x.get("chave")}
    for x in res:
        x.pop("_fases", None)
    json.dump(dict(dict(caso=caso, ordens=H, motores=res), **(extra or {})), open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    q = M.comparar(R, "ahf")
    q.update(caso=caso, tipo="ahf", motores={m: dict(nome=M.MOTORES[m]["nome"], dht=x["dht"], dht_fases=x["dht_fases"], origem=x["origem"],
                                               V1=float(np.mean([abs(v[1]) for v in x["fases"].values()]))) for m, x in R.items()})
    json.dump(q, open(arq.replace(".json", "_trava.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    print("trava:", q["situacao"], q["faltas"])
    if deck:                                    # o projeto que gerar este mesmo deck recebe o selo (fsen/doc_ativo.py)
        print("conferência registrada:", M.registrar_conferencia(deck, q))
    for y in q["linhas"]:
        print("  %-9s x %-9s pior ordem %s fase %s: %s | %s" % (y["a"], y["b"], y["pior_ordem"], y["pior_fase"],
              "-" if y["pior_pct"] is None else "%.1f %%" % y["pior_pct"], ("OK" if y["ok"] else "FORA") + " (%s <= %g %%)" % (y["criterio"], y["limite"])))
        for z in y["fora"][:5]:
            print("        ", z)
    return q
