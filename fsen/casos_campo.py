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


def _caso(nome_ou_caso):
    return carregar(nome_ou_caso) if isinstance(nome_ou_caso, str) else nome_ou_caso


def rede(nome, n_drv=None, alternativa=None, **sobrepor):
    """RedeHF calibrada do caso (nome do arquivo ou o dicionário já carregado/editado).
    alternativa: chave de 'alternativas' (ex.: 'passivo_ET133') ou um dicionário com os campos da RedeHF."""
    from fsen import atp_ativo as aa
    c = _caso(nome)
    inv = c["cargas"]["inversores"]
    n = int(n_drv or inv["n"])
    campos = {f.name for f in aa.dataclasses.fields(aa.RedeHF)}
    p = dict(V=c["rede"]["V"], f1=c["rede"].get("f1", 60.0), P_drv=inv["P_kw_cada"] * 1e3 * n, n_drv=n, lac_pct=0.0, ahf=False)
    tf = c["rede"].get("trafos") or {}
    if c["rede"].get("V_nom_bt"):                         # auditoria 29/12/2026: tensão a vazio pela derivação do trafo, não a medida sob carga
        p["V_nom_bt"] = float(c["rede"]["V_nom_bt"])
        p["V"] = p["V_nom_bt"] / (1 + float(tf.get("tap_pct", 0.0)) / 100) * float(c["rede"].get("V_mt_pu", 1.0))
    p.update(copy.deepcopy(c.get("calibracao_atp") or {}))
    if alternativa:
        alt = c["alternativas"][alternativa] if isinstance(alternativa, str) else alternativa
        p.update(copy.deepcopy({k: v for k, v in alt.items() if k in campos}))
    p.update(sobrepor)
    if p.get("v_fundo"):                                  # o YAML/JSON pode trazer as ordens como texto
        p["v_fundo"] = {int(k): v for k, v in p["v_fundo"].items()}
    return aa.RedeHF(**{k: v for k, v in p.items() if k in campos})


# ---------------------------------------------------------------- v1.62.0: banco de casos editável (telas_estudo.py)
SECOES_EDITAVEIS = ("rede", "cargas", "calibracao_atp")   # viram tabela campo | valor | fonte na tela
CAMPOS_ALT_PASSIVO = ("kvar", "h", "q", "tipo")            # um ramo por linha; tipo: sintonizado | passa_alta (amortecido, q = R/Xn)
CAMPOS_ALT_ATIVO = ("n_mod", "I_mod", "fs", "niveis", "Vdc_ahf", "hmax", "g_tensao_s", "comp_harm", "comp_reativo", "modelo_ahf")


def slug(texto):
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:60] or "caso"


def protegido(nome):
    """Caso de referência (validado em campo, com as fontes nos comentários do arquivo): a tela não sobrescreve, salva como cópia."""
    try:
        return not bool(carregar(nome).get("editavel"))
    except OSError:
        return False


def salvar(nome, caso, sobrescrever=False):
    """Grava dados/casos_campo/<nome>.yaml. Não sobrescreve caso de referência (sem 'editavel: true') nem arquivo existente sem pedir."""
    nome = slug(nome)
    arq = os.path.join(PASTA, nome + ".yaml")
    if os.path.exists(arq) and (protegido(nome) or not sobrescrever):
        raise FileExistsError(f"O caso '{nome}' já existe" + (" e é de referência (protegido)" if protegido(nome) else "") +
                              ": salve com outro nome.")
    c = copy.deepcopy(caso)
    c["editavel"] = True
    os.makedirs(PASTA, exist_ok=True)
    with open(arq, "w", encoding="utf-8") as fh:
        yaml.safe_dump(c, fh, allow_unicode=True, sort_keys=False, width=140)
    return nome


def duplicar(origem, novo_nome, titulo=None):
    c = copy.deepcopy(carregar(origem))
    c["nome"] = titulo or novo_nome
    c["derivado_de"] = origem
    for k in ("validacao", "resultados"):                 # a validação e os resultados eram do caso de origem
        c.pop(k, None)
    for a in (c.get("alternativas") or {}).values():
        for k in [k for k in a if k.startswith(("THDv", "V5", "I_", "I5", "V_2k"))]:
            a.pop(k)
    return salvar(novo_nome, c)


def achatar(caso, secoes=SECOES_EDITAVEIS):
    """Linhas (campo, valor em YAML de uma linha, fonte) das seções editáveis. Listas e mapas folha ficam numa célula só."""
    fontes = caso.get("fontes_campos") or {}
    linhas = []

    def anda(pref, v):
        if isinstance(v, dict) and v and all(isinstance(k, str) for k in v) and not pref.endswith(("fase_tr", "v_fundo")):
            for k, x in v.items():
                anda(f"{pref}.{k}", x)
        else:
            txt = yaml.safe_dump(v, allow_unicode=True, default_flow_style=True, width=10000).strip()
            if txt.endswith("\n..."):
                txt = txt[:-4]
            linhas.append(dict(campo=pref, valor=txt.replace("\n...", "").strip(), fonte=fontes.get(pref, "")))

    for s in secoes:
        if s in caso:
            anda(s, caso[s])
    return linhas


def remontar(caso, linhas):
    """Aplica as linhas editadas (campo, valor, fonte) sobre uma cópia do caso. Devolve (caso_novo, erros)."""
    c = copy.deepcopy(caso)
    erros = []
    for s in SECOES_EDITAVEIS:
        if any(str(l.get("campo") or "").startswith(s + ".") for l in linhas):
            c[s] = {}
    fontes = {}
    for l in linhas:
        campo = str(l.get("campo") or "").strip()
        if not campo or campo.split(".")[0] not in SECOES_EDITAVEIS:
            if campo:
                erros.append(f"{campo}: o campo deve começar por {', '.join(SECOES_EDITAVEIS)}")
            continue
        try:
            v = yaml.safe_load(str(l.get("valor") if l.get("valor") is not None else ""))
        except yaml.YAMLError as e:
            erros.append(f"{campo}: valor ilegível ({str(e).splitlines()[0]})")
            continue
        d = c
        partes = campo.split(".")
        for k in partes[:-1]:
            d = d.setdefault(k, {})
            if not isinstance(d, dict):
                erros.append(f"{campo}: conflito com um valor já definido em '{k}'")
                break
        else:
            d[partes[-1]] = v
        if str(l.get("fonte") or "").strip():
            fontes[campo] = str(l["fonte"]).strip()
    c["fontes_campos"] = fontes
    return c, erros


def validar(caso):
    """Problemas que impedem a simulação e campos sem fonte (que valem como PREMISSA)."""
    from fsen import atp_ativo as aa
    prob, sem_fonte = [], []
    for caminho in ("rede.V", "cargas.inversores.n", "cargas.inversores.P_kw_cada", "calibracao_atp.S_tr", "calibracao_atp.z_pct"):
        d = caso
        for k in caminho.split("."):
            d = d.get(k) if isinstance(d, dict) else None
        if not isinstance(d, (int, float)) or d <= 0:
            prob.append(f"{caminho}: falta ou não é um número positivo")
    campos = {f.name for f in aa.dataclasses.fields(aa.RedeHF)}
    for k in (caso.get("calibracao_atp") or {}):
        if k not in campos:
            prob.append(f"calibracao_atp.{k}: não é parâmetro do modelo ATP (RedeHF) – será ignorado")
    if (caso.get("calibracao_atp") or {}).get("C_mt_nf") and not (caso.get("calibracao_atp") or {}).get("scc_mva"):
        prob.append("calibracao_atp.C_mt_nf exige calibracao_atp.scc_mva > 0")
    fontes = caso.get("fontes_campos") or {}
    for l in achatar(caso):
        if not fontes.get(l["campo"]):
            sem_fonte.append(l["campo"])
    return dict(problemas=prob, sem_fonte=sem_fonte)


def alternativas_em_linhas(caso):
    """Duas tabelas editáveis: ramos passivos (um por linha) e filtros ativos (um por linha)."""
    pas, atv = [], []
    for nome, a in (caso.get("alternativas") or {}).items():
        for r in a.get("passivo") or []:
            pas.append(dict(alternativa=nome, kvar=r.get("kvar"), h=r.get("h"), q=r.get("q"), tipo=r.get("tipo") or "sintonizado"))
        if a.get("ahf"):
            atv.append(dict(alternativa=nome, **{k: a.get(k) for k in CAMPOS_ALT_ATIVO}))
    return pas, atv


def alternativas_de_linhas(caso, pas, atv):
    """Reconstrói 'alternativas' das tabelas, preservando resultados e observações das que continuam iguais em nome."""
    ant = caso.get("alternativas") or {}
    out = {}

    def _n(v):
        return v is None or (isinstance(v, float) and v != v) or v == ""

    for l in pas:
        nome = str(l.get("alternativa") or "").strip()
        if not nome or _n(l.get("kvar")) or _n(l.get("h")):
            continue
        ramo = dict(kvar=float(l["kvar"]), h=float(l["h"]), q=float(l["q"]) if not _n(l.get("q")) else 50.0)
        if str(l.get("tipo") or "").strip() == "passa_alta":
            ramo["tipo"] = "passa_alta"
        out.setdefault(nome, {}).setdefault("passivo", []).append(ramo)
    for l in atv:
        nome = str(l.get("alternativa") or "").strip()
        if not nome:
            continue
        a = out.setdefault(nome, {})
        a["ahf"] = True
        for k in CAMPOS_ALT_ATIVO:
            if not _n(l.get(k)):
                v = l[k]
                a[k] = str(v) if k == "modelo_ahf" else bool(v) if k.startswith("comp_") else (int(v) if k in ("n_mod", "niveis", "hmax") else float(v))
    for nome, a in out.items():
        for k, v in (ant.get(nome) or {}).items():
            if k == "obs":
                a.setdefault(k, v)
    return out


def medir(pl4, r):
    """THDv, V5, I5, THDi, V1 e I1 por fase na barra (mesma definição da medição: fase-neutro, até a 50ª) e tensão por banda
    de 500 Hz de 1,5 a 14 kHz."""
    import math
    import numpy as np
    from fsen import atp_ativo as aa
    t, D = pl4["t"], pl4["dados"]
    res = {}
    for k in "ABC":
        v = aa._ser(D, f"V:BUS{k}")
        i = aa._ser(D, f"I:TR{k}-BUS{k}")
        f, Av, _ = aa.espectro_rms(t, v, r.f1)
        f, Ai, _ = aa.espectro_rms(t, i, r.f1)
        bandas = {lo: float(math.sqrt(np.sum(Av[(f >= lo) & (f < lo + 500)] ** 2) / 2)) for lo in range(1500, 14000, 500)}
        res[k] = dict(V1=float(Av[2] / math.sqrt(2)), I1=float(Ai[2] / math.sqrt(2)),
                      THDv=float(100 * math.sqrt(sum(Av[2 * h] ** 2 for h in range(2, 51))) / Av[2]),
                      THDi=float(100 * math.sqrt(sum(Ai[2 * h] ** 2 for h in range(2, 51))) / Ai[2]),
                      V5=float(100 * Av[10] / Av[2]), I5=float(Ai[10] / math.sqrt(2)), bandas_V=bandas)
    return res


def simular(nome_ou_caso, alternativa=None, pasta=None, rotulo=None, n_drv=None, tmax=0.40, log=print):
    """Roda o ATP do caso (sem filtro, ou com a alternativa) e devolve as grandezas por fase. pasta: onde ficam os arquivos do ATP."""
    from fsen import atp_ativo as aa
    c = _caso(nome_ou_caso)
    r = rede(c, n_drv=n_drv, alternativa=alternativa)
    rot = slug(rotulo or (alternativa if isinstance(alternativa, str) else "sem_filtro") or "sem_filtro")[:24]
    pasta = pasta or os.path.join(os.path.dirname(PASTA), "..", "gestao", "saida", "estudos_rede", slug(c.get("nome", "caso")))
    out = aa.caso_completo(r, rot, os.path.abspath(pasta), log=log, tmax=tmax)   # auditoria 29/12/2026: itera até convergir (até 5)
    pl = out.get("com") or out["sem"]
    m = medir(pl, out["r"])
    des = aa.desenhar_atpdraw(out, f"{c.get('nome', 'caso')} {rot}"[:60], aa.metricas(out["sem"], out["r"]),
                              aa.metricas(out["com"], out["r"]) if out.get("com") else None, log)
    return dict(rotulo=rot, fases=m, THDv_max=max(m[k]["THDv"] for k in "ABC"), arquivos=out["arquivos"], atpdraw=des, regime=out.get("regime"), conferencias=out.get("conferencias"),
                convergencia=out.get("convergencia"), convergiu=out.get("convergiu"))


def comparar_medicao(caso, fases):
    """Linhas grandeza | fase | simulado | medido | erro, usando 'validacao' (formato {grandeza: {fase: [simulado, medido]}})
    ou 'medicao' ({grandeza: {fase: medido}})."""
    med = {}
    for g, d in (caso.get("validacao") or {}).items():
        for k, v in d.items():
            med[(g, k)] = v[1] if isinstance(v, (list, tuple)) else v
    for g, d in (caso.get("medicao") or {}).items():
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, (int, float)):
                    med[(g, k)] = v
    linhas = []
    for (g, k), v in med.items():
        s = (fases.get(k) or {}).get(g)
        if s is not None:
            linhas.append(dict(grandeza=g, fase=k, simulado=round(s, 2), medido=v, erro=round(s - v, 2)))
    return linhas
