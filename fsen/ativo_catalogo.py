"""Catálogo de módulos ATIVOS (SVG e AHF) por fabricante – v1.38.0.

Os fabricantes mudam módulos, tamanhos, potências e tensões o tempo todo (engenheiro, 16/12/2026), então o catálogo é DADO,
não código: um arquivo YAML por fabricante, que a equipe atualiza sem nova versão da plataforma.

  1º Drive (compartilhado, sempre a revisão mais nova):  PlataformaFILTROS\\CATALOGO_ATIVOS\\<fabricante>.yaml
  2º Reserva que vai com o programa:                      dados/ativos/<fabricante>.yaml
Para cada fabricante vale o arquivo de REVISÃO mais nova (campo `revisao`, data AAAA-MM-DD); empate → Drive.

Formato (ver dados/ativos/MODELO_novo_fabricante.yaml):
  fabricante, revisao, fonte, max_paralelo, faixa_temperatura_c, derating_temperatura, derating_altitude, ...
  modulos: lista de {familia: AHF|SVG, modelo, tamanho, tensao_v: [...], fios: [...], corrente_a, kvar, montagens: {...},
                     perdas_pct, status: ativo|descontinuado, fonte}
O motor (fsen/ativo.py) só usa estes campos – nada de módulo fixo no código.
"""
import glob
import math
import os

import yaml

DRIVE_BASE = r"G:\Drives compartilhados\Engenharia\15 - TEMPLATES-PLANILHA ESTUDOS\PlataformaFILTROS"
PASTA_DRIVE = os.path.join(DRIVE_BASE, "CATALOGO_ATIVOS")
PASTA_LOCAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "ativos")
FAMILIAS = ("AHF", "SVG")
OBRIG_MOD = ("familia", "modelo", "tensao_v", "corrente_a")
MONTAGENS = ("rack", "parede", "armario")        # armario = gabinete completo do fabricante (v1.40.0)


def _ler(arq):
    with open(arq, encoding="utf-8") as fh:
        d = yaml.safe_load(fh) or {}
    d["_arquivo"] = arq
    return d


def _pastas():
    p = [os.environ.get("FSEN_CATALOGO_ATIVOS", "")]
    p += [PASTA_DRIVE if os.path.isdir(PASTA_DRIVE) else "", PASTA_LOCAL]
    return [x for x in p if x and os.path.isdir(x)]


def validar(d):
    """Lista de problemas do arquivo de um fabricante (vazia = ok)."""
    erros = []
    if not d.get("fabricante"):
        erros.append("falta 'fabricante'")
    if not str(d.get("revisao", "")).strip():
        erros.append("falta 'revisao' (data AAAA-MM-DD da última conferência com o fabricante)")
    mods = d.get("modulos") or []
    if not mods:
        erros.append("nenhum módulo em 'modulos'")
    vistos = set()
    for i, m in enumerate(mods):
        ref = m.get("modelo") or f"módulo {i + 1}"
        for k in OBRIG_MOD:
            if m.get(k) in (None, "", []):
                erros.append(f"{ref}: falta '{k}'")
        if m.get("familia") and str(m["familia"]).upper() not in FAMILIAS:
            erros.append(f"{ref}: familia deve ser AHF ou SVG")
        try:
            if float(m.get("corrente_a") or 0) <= 0:
                erros.append(f"{ref}: corrente_a deve ser > 0")
        except (TypeError, ValueError):
            erros.append(f"{ref}: corrente_a não é número")
        for mt, v in (m.get("montagens") or {}).items():          # v1.40.0: medidas e preço conferidos ao abrir
            if mt not in MONTAGENS:
                erros.append(f"{ref}: montagem '{mt}' desconhecida (use {', '.join(MONTAGENS)})")
            dm = (v or {}).get("dim_mm")
            if dm is not None and (len(dm) != 3 or not all(isinstance(x, (int, float)) and x > 0 for x in dm)):
                erros.append(f"{ref}: {mt}.dim_mm deve ser [largura, profundidade, altura] em mm")
        pc = m.get("preco")
        if pc is not None and (not isinstance(pc, dict) or not isinstance(pc.get("valor"), (int, float)) or not pc.get("moeda")):
            erros.append(f"{ref}: preco deve ser {{valor: número, moeda: USD|BRL|EUR, data: AAAA-MM, fonte: ...}}")
        chave = (str(m.get("familia")).upper(), ref, tuple(m.get("tensao_v") or []))
        if chave in vistos:
            erros.append(f"{ref}: repetido")
        vistos.add(chave)
    return erros


PRECOS_LOCAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "precos_local.yaml")


def _aplicar_precos(cat):
    """v1.52.1: preços de cotação ficam fora do código publicado (GitHub) – em CATALOGO_ATIVOS/_PRECOS.yaml (Drive) ou
    dados/precos_local.yaml (PC). Estrutura: FAB: {modulos: {modelo: preco}, campos: {caminho.com.pontos: valor}}."""
    arqs = [os.path.join(PASTA_DRIVE, "_PRECOS.yaml"), PRECOS_LOCAL]
    P = None
    for a in arqs:
        if os.path.isfile(a):
            try:
                P = _ler(a) or {}
                break
            except Exception:                                  # noqa: BLE001 – sem preço não derruba a plataforma
                continue
    if not P:
        return
    for fab, d in cat.items():
        pf = P.get(fab) or {}
        for m in d.get("modulos") or []:
            if m.get("modelo") in (pf.get("modulos") or {}) and not m.get("preco"):
                m["preco"] = pf["modulos"][m["modelo"]]
        for cam, v in (pf.get("campos") or {}).items():
            ks = cam.split("."); alvo = d
            for k in ks[:-1]:
                if not isinstance(alvo.get(k), dict):
                    alvo[k] = {}
                alvo = alvo[k]
            alvo.setdefault(ks[-1], v)


def carregar(incluir_descontinuados=False):
    """{fabricante: dados} – revisão mais nova de cada fabricante entre Drive e reserva local; `_erros` e `_origem` anotados."""
    melhor = {}
    for pasta in _pastas():
        for arq in sorted(glob.glob(os.path.join(pasta, "*.yaml"))):
            if os.path.basename(arq).upper().startswith(("MODELO", "_")):     # _PRECOS.yaml: preços locais (v1.52.1)
                continue
            try:
                d = _ler(arq)
            except Exception as e:                       # arquivo quebrado não derruba a plataforma
                melhor.setdefault(f"(erro) {os.path.basename(arq)}", {"fabricante": os.path.basename(arq), "modulos": [],
                                                                       "_erros": [f"YAML inválido: {e}"], "_arquivo": arq})
                continue
            fab = str(d.get("fabricante") or os.path.splitext(os.path.basename(arq))[0])
            d["_origem"] = "Drive" if os.path.normcase(pasta) == os.path.normcase(PASTA_DRIVE) else "programa"
            atual = melhor.get(fab)
            if atual is None or str(d.get("revisao", "")) > str(atual.get("revisao", "")):
                melhor[fab] = d
    _aplicar_precos(melhor)
    for fab, d in melhor.items():
        d.setdefault("_erros", validar(d))
        if not incluir_descontinuados:
            d["modulos"] = [m for m in d.get("modulos") or [] if str(m.get("status", "ativo")).lower() != "descontinuado"]
    return melhor


def modulos_para(cat_fab, familia, tensao_v, fios="3P3W"):
    """Módulos do fabricante que servem a esta família, tensão (±10 % da nominal declarada) e ligação."""
    out = []
    for m in cat_fab.get("modulos") or []:
        if str(m.get("familia", "")).upper() != familia.upper():
            continue
        tens = [float(v) for v in (m.get("tensao_v") or [])]
        # a tensão NOMINAL do sistema deve estar a ±10 % da nominal do módulo (a faixa -20/+15 % do fabricante é para a
        # variação da rede, não para escolher módulo de 480 V numa rede de 380 V)
        tol = float(m.get("tol_nominal_pct") or cat_fab.get("tol_nominal_pct") or 10) / 100
        if not any(abs(tensao_v / v - 1) <= tol + 1e-9 for v in tens if v):
            continue
        if m.get("fios") and fios not in m["fios"]:
            continue
        out.append(m)
    return out


def derating(cat_fab, m, amb_c, altitude_m):
    """Fator (≤ 1) pela temperatura e altitude, pelas regras declaradas no catálogo (módulo sobrepõe fabricante)."""
    f, notas = 1.0, []
    dt = m.get("derating_temperatura") or cat_fab.get("derating_temperatura") or {}
    if dt and amb_c > float(dt.get("acima_de_c", 40)):
        k = float(dt.get("pct_por_c", 0)) / 100 * (amb_c - float(dt["acima_de_c"]))
        f *= max(0.0, 1 - k)
        notas.append(f"temperatura {amb_c:g} °C: −{k * 100:.1f} % ({dt.get('fonte', 'catálogo')})")
    tmax = (m.get("faixa_temperatura_c") or cat_fab.get("faixa_temperatura_c") or [None, None])[1]
    if tmax is not None and amb_c > float(tmax) and not dt:
        notas.append(f"ATENÇÃO: ambiente {amb_c:g} °C acima da faixa do fabricante ({tmax} °C) e sem regra de derating no catálogo")
    da = m.get("derating_altitude") or cat_fab.get("derating_altitude") or {}
    if da and altitude_m > float(da.get("acima_de_m", 2000)):
        k = float(da.get("pct_por_100m", 1)) / 100 * (altitude_m - float(da["acima_de_m"])) / 100
        f *= max(0.0, 1 - k)
        notas.append(f"altitude {altitude_m:g} m: −{k * 100:.1f} % ({da.get('fonte', 'catálogo')})")
    return f, notas


def kvar_de(m, tensao_v):
    """kvar do módulo na tensão de operação: declarado no catálogo, senão √3·U·I (corrente constante)."""
    if m.get("kvar") and m.get("tensao_v"):
        vn = min((float(v) for v in m["tensao_v"]), key=lambda v: abs(v - tensao_v))
        return float(m["kvar"]) * tensao_v / vn
    return math.sqrt(3) * tensao_v * float(m["corrente_a"]) / 1000
