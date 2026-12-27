"""Biblioteca de casos de campo validados (v1.60.0).

Cada caso em dados/casos_campo/*.yaml guarda a rede (PTW), a medição (Dranetz), a calibração do ATP e as alternativas
de filtro já simuladas. Serve para reaproveitar um caso igual ou parecido: listar(), carregar(), parecidos() e rede(),
que devolve a RedeHF do fsen/atp_ativo.py pronta para rodar (sem filtro, passivo ou AHF/SVG).
"""
from __future__ import annotations

import copy
import os

import yaml

PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "casos_campo")


def listar():
    if not os.path.isdir(PASTA):
        return []
    return sorted(f[:-5] for f in os.listdir(PASTA) if f.endswith(".yaml"))


def carregar(nome):
    with open(os.path.join(PASTA, nome + ".yaml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _resumo(c):
    r, cg = c.get("rede", {}), c.get("cargas", {}).get("inversores", {})
    tr = r.get("trafos", {})
    return dict(V=r.get("V"), kva_total=(tr.get("n", 1) * tr.get("kva", 0)), n_drv=cg.get("n"), cv=cg.get("cv"),
                setor=c.get("setor"), retificador=cg.get("retificador"))


def parecidos(V, kva_total, cv_total=None, setor=None, n=3):
    """Casos ordenados pela semelhança (tensão, potência do trafo, potência dos inversores, setor)."""
    out = []
    for nome in listar():
        s = _resumo(carregar(nome))
        d = abs((s["V"] or V) / V - 1) * 3 + abs((s["kva_total"] or kva_total) / kva_total - 1)
        if cv_total and s["cv"] and s["n_drv"]:
            d += abs(s["cv"] * s["n_drv"] / cv_total - 1)
        if setor and s["setor"] and s["setor"] != setor:
            d += 0.5
        out.append((round(d, 3), nome, s))
    return sorted(out)[:n]


def rede(nome, n_drv=None, alternativa=None, **sobrepor):
    """RedeHF calibrada do caso. alternativa: chave de 'alternativas' (ex.: 'passivo_ET133', 'ahf_sic_coepower')."""
    from fsen import atp_ativo as aa
    c = carregar(nome)
    inv = c["cargas"]["inversores"]
    n = n_drv or inv["n"]
    p = dict(V=c["rede"]["V"], f1=c["rede"].get("f1", 60.0), P_drv=inv["P_kw_cada"] * 1e3 * n, n_drv=n, lac_pct=0.0, ahf=False)
    p.update(copy.deepcopy(c["calibracao_atp"]))
    if alternativa:
        alt = {k: v for k, v in c["alternativas"][alternativa].items() if k in {f.name for f in aa.dataclasses.fields(aa.RedeHF)}}
        p.update(copy.deepcopy(alt))
    p.update(sobrepor)
    campos = {f.name for f in aa.dataclasses.fields(aa.RedeHF)}
    return aa.RedeHF(**{k: v for k, v in p.items() if k in campos})
