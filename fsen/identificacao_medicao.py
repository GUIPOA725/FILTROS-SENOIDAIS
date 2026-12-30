"""Identificação da rede e da carga a partir do arquivo do analisador (v1.64.0, REQ-INT-005).

Entrada: as capturas de forma de onda (tensão e corrente das 3 fases) lidas pela PlataformaQEE (fsen.estudo_calibracao.ler_capturas,
só leitura do código dela) e a impedância de placa em 60 Hz do caminho rede → ponto de medição.

Saída, com a situação de cada item (MEDIDO, ou NÃO IDENTIFICADO = continua PREMISSA de placa):
  * tensão a vazio E1 = V1 + Z1·I1 (sequência positiva) e sequência negativa da tensão a vazio (%, graus);
  * por ordem harmônica, na sequência natural da ordem: impedância complexa da rede Z_h e tensão de fundo Vf_h pelo ajuste por
    mínimos quadrados de V_h = Vf_h − Z_h·I_h em todas as capturas (a variação da carga entre as capturas é o que identifica).
    É o método não invasivo de variação da carga (IEC/TR 61000-3-6, anexo sobre a impedância harmônica; CIGRE/CIRED JWG C4.42),
    aqui com fasores, por isso dá resistência e reatância separadas e o ângulo do fundo;
  * indutância em série a acrescentar ao modelo de placa (média das ordens identificadas);
  * etapas de carga (patamares da corrente fundamental) com espectro de corrente e de tensão por fase;
  * indício de erro das sondas: sequência zero da corrente num circuito a 3 fios.

Critério para chamar de MEDIDO (PREMISSA Electric, declarada no resultado): pelo menos 20 capturas, corrente da ordem variando
pelo menos 15 % entre as capturas, resíduo do ajuste até 10 % da tensão da ordem, R ≥ 0 e X > 0. Fora disso a ordem fica de fora
e o modelo mantém a placa.

A atribuição harmônica da PlataformaQEE (registros de 10 min, regressão Vh × Ih em módulo, origem da corrente emitida / imposta)
entra como conferência cruzada em `cruzar_qee` – são dados e método diferentes dos fasores das capturas.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from typing import Any, Dict, Iterable, Optional

import numpy as np

from . import sequencias as S

FASES = "ABC"
_A = np.exp(2j * np.pi / 3)
CRITERIO = dict(n_min=20, var_min=0.15, res_max_pct=10.0, fundo_min_pct=0.10, seq_zero_max_pct=1.0)
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ponte_qee_atribuicao_worker.py")


def seq_natural(h: int) -> int:
    """Sequência de uma harmônica em sistema equilibrado: +1 (h = 3k+1), −1 (h = 3k+2), 0 (h = 3k)."""
    return {1: 1, 2: -1, 0: 0}[h % 3]


def _seq(F, h, s):
    return (F[0][h] + _A ** s * F[1][h] + _A ** (2 * s) * F[2][h]) / 3


def z1_placa(r, desconto_L: float = 0.0) -> complex:
    """Impedância de placa em 60 Hz (Ω) entre a fonte e a barra de BT de uma RedeHF: rede a montante (Scc, X/R) + transformadores em
    paralelo (cada um com os seus cabos) + trecho em série. `desconto_L` (H) tira da série a parte que já veio de uma identificação
    anterior, para não contar duas vezes."""
    w = r.w1
    z = 0j
    if getattr(r, "scc_mva", 0):
        xq = r.V ** 2 / (r.scc_mva * 1e6)          # referida à BT pela relação real (tensão a vazio com a derivação), como em trafo_RL
        z += xq / r.xr_rede + 1j * xq
    ramos = r.trafo_ramos() if getattr(r, "trafos", None) else []
    if ramos:
        z += 1 / sum(1 / complex(t[0] + t[2], w * (t[1] + t[3])) for t in ramos)
    else:
        R, X = r._trafo_RX()
        z += complex(R, X)
    return z + complex(r.serie_R, w * (r.serie_L - desconto_L))


def capturas_validas(W) -> list:
    out = []
    for c in W["caps"]:
        if c.get("ff_only"):
            continue
        spc = c.get("spc") or W.get("spc")
        if any(k not in c or c[k] is None or len(c[k]) < spc or not np.all(np.isfinite(c[k])) for k in ("VA", "VB", "VC", "IA", "IB", "IC")):
            continue
        out.append(c)
    return out


def identificar(W, Z1: complex, ordens: Iterable[int] = (5, 7, 11, 13, 17, 19, 23, 25), hmax: int = 49, f1: float = 60.0,
                tres_fios: bool = True, criterio: Optional[dict] = None, arquivo: str = "") -> Dict[str, Any]:
    """Ver o cabeçalho do módulo. W = dict(caps=[...], spc); Z1 = impedância de placa em 60 Hz (Ω) até o ponto de medição."""
    try:                                                # v1.64.0 (REQ-USO-006): critério editável em dados/conducao.yaml
        from .situacao_dados import regras as _regras
        _cr = _regras()["identificacao"]
    except Exception:                                   # noqa: BLE001
        _cr = {}
    cr = dict(CRITERIO, **_cr, **(criterio or {}))
    caps = capturas_validas(W)
    out: Dict[str, Any] = dict(ok=False, arquivo=arquivo or str(W.get("arquivo") or ""), n_capturas=len(caps), criterio=cr,
                               Z1_placa_mohm=[round(Z1.real * 1e3, 3), round(Z1.imag * 1e3, 3)])
    if len(caps) < 3:
        out["erro"] = "menos de 3 capturas de forma de onda completas (tensão e corrente das 3 fases)"
        return out
    hs = sorted(set([1] + [int(h) for h in ordens] + list(range(2, hmax + 1))))
    linhas = []
    for c in caps:
        spc = c.get("spc") or W["spc"]
        F = {g: [S.fasores(c[g + f], spc, hs) for f in FASES] for g in "VI"}
        e1 = _seq(F["V"], 1, 1) + Z1 * _seq(F["I"], 1, 1)
        linhas.append(dict(F=F, e1=e1, rot=np.angle(e1), i1=abs(_seq(F["I"], 1, 1)), t0=c.get("t0")))
    i1 = np.array([x["i1"] for x in linhas])
    e1 = np.array([abs(x["e1"]) for x in linhas])
    E = float(np.median(e1))
    # --- tensão a vazio e sequência negativa (60 Hz): fundamental da tensão a vazio da fase A em 0°
    e2 = np.array([(_seq(x["F"]["V"], 1, -1) + Z1 * _seq(x["F"]["I"], 1, -1)) * np.exp(-1j * x["rot"]) / abs(x["e1"]) for x in linhas])
    m2 = complex(np.median(e2.real), np.median(e2.imag))
    out["tensao_vazio"] = dict(E_fn_V=round(E, 2), E_ff_V=round(E * math.sqrt(3), 2), p05_ff_V=round(float(np.percentile(e1, 5)) * math.sqrt(3), 2),
                               p95_ff_V=round(float(np.percentile(e1, 95)) * math.sqrt(3), 2), situacao="MEDIDO",
                               nota="E1 = V1 + Z1·I1 em sequência positiva; depende pouco de Z1 (queda de alguns por cento)")
    out["sequencia_negativa"] = dict(pct=round(abs(m2) * 100, 3), graus=round(float(np.degrees(np.angle(m2))), 1),
                                     dispersao_pct=round(float(np.std(abs(e2))) * 100, 3), situacao="MEDIDO",
                                     nota="tensão a vazio; inclui o erro de ganho entre as sondas de tensão")
    # --- etapas de carga pela corrente fundamental
    ordem = np.argsort(i1)
    grupos, atual = [], [ordem[0]]
    for a, b in zip(ordem, ordem[1:]):
        if i1[b] - i1[a] > 0.15 * i1.max():
            grupos.append(atual)
            atual = []
        atual.append(b)
    grupos.append(atual)
    etapas = []
    for g in grupos:
        if len(g) < 5 or np.median(i1[g]) < 0.05 * i1.max():
            continue
        Fm = lambda q, f, h: float(np.median([abs(linhas[k]["F"][q][f][h]) for k in g]))
        P = float(np.median([sum((linhas[k]["F"]["V"][f][1] * np.conj(linhas[k]["F"]["I"][f][1])).real for f in range(3)) for k in g]))
        i0 = float(np.median([abs(_seq(linhas[k]["F"]["I"], 1, 0)) / max(abs(_seq(linhas[k]["F"]["I"], 1, 1)), 1e-9) for k in g])) * 100
        i2 = float(np.median([abs(_seq(linhas[k]["F"]["I"], 1, -1)) / max(abs(_seq(linhas[k]["F"]["I"], 1, 1)), 1e-9) for k in g])) * 100
        et = dict(n=len(g), P_kW=round(P / 1e3, 1), I1_A=[round(Fm("I", f, 1), 1) for f in range(3)],
                  V1_fn_V=[round(Fm("V", f, 1), 2) for f in range(3)], I_seq_zero_pct=round(i0, 2), I_seq_neg_pct=round(i2, 2),
                  harm_I_A={h: [round(Fm("I", f, h), 2) for f in range(3)] for h in range(2, hmax + 1)},
                  harm_V_pct={h: [round(Fm("V", f, h) / Fm("V", f, 1) * 100, 3) for f in range(3)] for h in range(2, hmax + 1)},
                  indices=[int(k) for k in g])
        for q, nome in (("I", "THDi_pct"), ("V", "THDv_pct")):
            et[nome] = [round(100 * math.sqrt(sum(Fm(q, f, h) ** 2 for h in range(2, hmax + 1))) / Fm(q, f, 1), 2) for f in range(3)]
        etapas.append(et)
    out["etapas"] = etapas
    if tres_fios and etapas:
        pior = max(e["I_seq_zero_pct"] for e in etapas)
        out["sondas"] = dict(I_seq_zero_pct=pior, situacao="ATENÇÃO" if pior > cr["seq_zero_max_pct"] else "OK",
                             nota="circuito a 3 fios não tem sequência zero de corrente: o que aparece é erro de ganho ou de fase das "
                                  "sondas, e contamina na mesma medida o desequilíbrio e a 3ª harmônica medidos")
    # --- impedância e fundo por ordem
    tab = {}
    for h in [int(x) for x in ordens]:
        s = seq_natural(h)
        if s == 0:
            continue
        V = np.array([_seq(x["F"]["V"], h, s) * np.exp(-1j * h * x["rot"]) for x in linhas])
        I = np.array([_seq(x["F"]["I"], h, s) * np.exp(-1j * h * x["rot"]) for x in linhas])
        Am = np.column_stack([np.ones(len(V)), -I])
        (vf, z), *_ = np.linalg.lstsq(Am, V, rcond=None)
        res = float(np.sqrt(np.mean(abs(Am @ np.array([vf, z]) - V) ** 2)) / max(np.mean(abs(V)), 1e-12) * 100)
        var = float((np.percentile(abs(I), 95) - np.percentile(abs(I), 5)) / max(np.median(abs(I)), 1e-12))
        zp = complex(Z1.real, h * Z1.imag)
        motivos = []
        if len(V) < cr["n_min"]:
            motivos.append(f"só {len(V)} capturas")
        if var < cr["var_min"]:
            motivos.append(f"corrente da ordem varia só {var * 100:.0f} % entre as capturas")
        if res > cr["res_max_pct"]:
            motivos.append(f"resíduo do ajuste {res:.1f} %")
        if z.real < 0 or z.imag <= 0:
            motivos.append("R negativa ou X não indutiva")
        tab[h] = dict(sequencia=s, R_mohm=round(z.real * 1e3, 3), X_mohm=round(z.imag * 1e3, 3), L_uH=round(z.imag / (2 * math.pi * f1 * h) * 1e6, 3),
                      X_sobre_placa=round(z.imag / zp.imag, 3) if zp.imag else None, X_placa_mohm=round(zp.imag * 1e3, 3),
                      fundo_pct=round(abs(vf) / E * 100, 3), fundo_graus=round(float(np.degrees(np.angle(vf))), 1),
                      V_mediana_pct=round(float(np.median(abs(V))) / E * 100, 3), I_mediana_A=round(float(np.median(abs(I))), 2),
                      residuo_pct=round(res, 2), variacao_I_pct=round(var * 100, 1), n=len(V),
                      situacao="MEDIDO" if not motivos else "NÃO IDENTIFICADO", motivo="; ".join(motivos))
    out["ordens"] = tab
    okh = [h for h, d in tab.items() if d["situacao"] == "MEDIDO"]
    L1 = Z1.imag / (2 * math.pi * f1)
    if okh:
        dL = float(np.mean([tab[h]["L_uH"] for h in okh])) * 1e-6 - L1
        xr = [tab[h]["X_mohm"] / tab[h]["R_mohm"] for h in okh if tab[h]["R_mohm"] > 0]
        out["serie"] = dict(L_adicional_uH=round(dL * 1e6, 3), L_placa_uH=round(L1 * 1e6, 3), ordens=okh, situacao="MEDIDO",
                            X_sobre_R_mediano=round(float(np.median(xr)), 2) if xr else None,
                            nota="a medição no secundário não diz onde está a diferença (curto real da concessionária, tolerância do "
                                 "trafo ou cabos): entra como indutância em série")
    out["v_fundo"] = {h: [tab[h]["fundo_pct"], tab[h]["fundo_graus"]] for h in okh if tab[h]["fundo_pct"] >= cr["fundo_min_pct"]}
    out["nao_identificado"] = {h: d["motivo"] for h, d in tab.items() if d["situacao"] != "MEDIDO"}
    out["ok"] = True
    return out


def para_cadastro(ident: Dict[str, Any], serie_L_placa: float = 0.0) -> Dict[str, Any]:
    """Campos da seção `rede` do cadastro do caso (dados/casos_campo/*.yaml) que saem da medição, cada um com a origem.
    Não grava nada: devolve dict(campos=..., origem=..., premissa=[...]) para a tela e para casos_campo.salvar."""
    if not ident.get("ok"):
        return dict(campos={}, origem={}, premissa=["medição sem capturas completas: tudo fica de placa (PREMISSA)"])
    base = f"MEDIDO – {os.path.basename(ident.get('arquivo') or 'arquivo do analisador')}, {ident['n_capturas']} capturas de forma de onda"
    campos, origem, premissa = {}, {}, []
    sn = ident["sequencia_negativa"]
    campos["deseq_pct"], campos["deseq_graus"] = round(sn["pct"], 2), sn["graus"]
    origem["deseq_pct"] = origem["deseq_graus"] = base + " (tensão a vazio, sequência negativa)"
    if ident.get("serie"):
        campos["serie_L"] = round(serie_L_placa + ident["serie"]["L_adicional_uH"] * 1e-6, 9)
        origem["serie_L"] = (f"{base}: {serie_L_placa * 1e6:.2f} µH de placa + {ident['serie']['L_adicional_uH']:.2f} µH identificados "
                             f"nas ordens {', '.join(str(h) for h in ident['serie']['ordens'])}")
    else:
        premissa.append("impedância harmônica não identificada: fica a de placa (PREMISSA) – avaliar a faixa de placa a +15 %")
    if ident.get("v_fundo"):
        campos["v_fundo"] = {int(h): [round(float(v[0]), 2), float(v[1])] for h, v in ident["v_fundo"].items()}
        origem["v_fundo"] = base + " (termo independente do ajuste V_h = Vf_h − Z_h·I_h; % da fase-neutro a vazio, fase A em 0°)"
    for h, m in (ident.get("nao_identificado") or {}).items():
        premissa.append(f"ordem {h}: não identificada ({m}) – impedância de placa e fundo zero são PREMISSA")
    tv = ident["tensao_vazio"]
    return dict(campos=campos, origem=origem, premissa=premissa,
                conferir=dict(E_ff_V=tv["E_ff_V"], nota="tensão a vazio medida: comparar com a tensão nominal pela derivação do trafo; "
                                                        "diferença acima de 1 % = derivação ou tensão de MT diferente do cadastro"))


# ------------------------------------------------------------------------------------------- conferência com a PlataformaQEE
def atribuicao_qee(arquivo: str, pasta_trabalho: str, vn_ff: float = 380.0, ficha: Optional[dict] = None, cat=None, timeout: int = 1800,
                   log=print) -> Dict[str, Any]:
    """Atribuição harmônica da PlataformaQEE para o arquivo (processo separado; resultado guardado em pasta_trabalho/qee/)."""
    from . import ponte_qee as PQ
    q = PQ.localizar(cat)
    if not q:
        return dict(ok=False, erro="PlataformaQEE não encontrada neste computador")
    d = os.path.join(os.path.abspath(pasta_trabalho), "qee")
    os.makedirs(d, exist_ok=True)
    arquivo = os.path.abspath(arquivo)
    st = os.stat(arquivo)
    nome = f"{os.path.splitext(os.path.basename(arquivo))[0][:50]}_atribuicao_{st.st_size}_{int(st.st_mtime)}"
    saida, fj = os.path.join(d, nome + ".json"), os.path.join(d, nome + "_ficha.json")
    if not os.path.isfile(saida):
        with open(fj, "w", encoding="utf-8") as fh:
            json.dump(dict(dict(vn_ff=vn_ff, vn_fn=vn_ff / math.sqrt(3)), **(ficha or {})), fh, ensure_ascii=False)
        log(f"   PlataformaQEE ({q['versao'] or q['pasta']}): atribuição harmônica de {os.path.basename(arquivo)}...")
        try:
            subprocess.run([q["python"], WORKER, q["pasta"], arquivo, saida, fj], cwd=d, timeout=timeout, capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        except Exception as ex:                                 # noqa: BLE001
            return dict(ok=False, erro=f"QEE não rodou: {type(ex).__name__}: {ex}")
    try:
        r = json.load(open(saida, encoding="utf-8"))
    except Exception as ex:                                     # noqa: BLE001
        return dict(ok=False, erro=f"resultado da QEE ilegível: {ex}")
    r["qee"] = dict(pasta=q["pasta"], versao=q["versao"])
    return r


def cruzar_qee(ident: Dict[str, Any], atr: Dict[str, Any], tol_pct: float = 25.0) -> Dict[str, Any]:
    """Compara, por ordem, o módulo da impedância identificada pelas capturas com a inclinação Vh × Ih da QEE (registros de 10 min,
    em módulo e por fase). São dados e métodos diferentes: concordância em ±25 % (PREMISSA Electric) reforça o valor; fora disso,
    ATENÇÃO com os dois números. A origem da corrente (emitida pela carga ou imposta pela rede) vem só da QEE."""
    if not atr.get("ok"):
        return dict(ok=False, situacao="NÃO CONFERIDO", motivo=atr.get("erro") or "QEE sem resultado")
    if not atr.get("itens"):
        return dict(ok=False, situacao="NÃO CONFERIDO",
                    motivo=f"a QEE não deu atribuição: precisa de pelo menos 50 registros de harmônicas válidos com variação de carga "
                           f"(medição com {atr.get('n_registros', 'poucos')} registros de {atr.get('intervalo_harm_min') or 10:g} min)")
    L = []
    for it in atr["itens"]:
        h = int(it["ordem"])
        d = (ident.get("ordens") or {}).get(h)
        lin = dict(ordem=h, fase_qee=it.get("fase"), Z_qee_mohm=round((it.get("Z_ohm") or 0) * 1e3, 3), r_qee=it.get("r"),
                   conclusao_qee=it.get("conclusao"), origem_corrente=it.get("origem_corrente"), ressonancia_qee=it.get("ressonancia"))
        if d and d["situacao"] == "MEDIDO" and it.get("Z_ohm"):
            zc = math.hypot(d["R_mohm"], d["X_mohm"])
            lin.update(Z_capturas_mohm=round(zc, 3), dif_pct=round((lin["Z_qee_mohm"] / zc - 1) * 100, 1))
            lin["resultado"] = "OK" if abs(lin["dif_pct"]) <= tol_pct else "ATENÇÃO"
        else:
            lin["resultado"] = "sem par"
        L.append(lin)
    comp = [x for x in L if x["resultado"] in ("OK", "ATENÇÃO")]
    sit = "NÃO CONFERIDO" if not comp else ("CONFERE" if all(x["resultado"] == "OK" for x in comp) else "ATENÇÃO")
    return dict(ok=True, situacao=sit, linhas=L, tolerancia_pct=tol_pct)


def do_arquivo(arquivo: str, Z1: complex, pasta_trabalho: str, vn_ff: float = 380.0, serie_L_placa: float = 0.0, com_qee: bool = True,
               log=print, **kw) -> Dict[str, Any]:
    """Caminho inteiro: arquivo do analisador → capturas pela QEE → identificação → cadastro → conferência com a atribuição da QEE.
    Grava o resultado em pasta_trabalho/identificacao_medicao.json (sem as amostras)."""
    from . import estudo_calibracao as EC
    W = EC.ler_capturas(arquivo)
    W["arquivo"] = arquivo
    ident = identificar(W, Z1, arquivo=arquivo, **kw)
    ident["cadastro"] = para_cadastro(ident, serie_L_placa)
    if com_qee:
        atr = atribuicao_qee(arquivo, pasta_trabalho, vn_ff=vn_ff, log=log)
        ident["qee"] = dict(atribuicao=atr, cruzamento=cruzar_qee(ident, atr))
    os.makedirs(pasta_trabalho, exist_ok=True)
    with open(os.path.join(pasta_trabalho, "identificacao_medicao.json"), "w", encoding="utf-8") as fh:
        json.dump(ident, fh, ensure_ascii=False, indent=1, default=str)
    return ident


def texto(ident: Dict[str, Any]) -> str:
    """Resumo em texto simples para a tela e para o registro."""
    if not ident.get("ok"):
        return "Identificação não feita: " + str(ident.get("erro"))
    tv, sn = ident["tensao_vazio"], ident["sequencia_negativa"]
    L = [f"{ident['n_capturas']} capturas | tensão a vazio {tv['E_ff_V']:.1f} V | sequência negativa {sn['pct']:.2f} % ∠{sn['graus']:.0f}°"]
    for e in ident["etapas"]:
        L.append(f"  etapa {e['P_kW']:.0f} kW ({e['n']} capturas): I1 {e['I1_A']} A | THDi {e['THDi_pct']} % | THDv {e['THDv_pct']} % | "
                 f"I seq. zero {e['I_seq_zero_pct']:.1f} %")
    L.append("  ordem | R + jX (mΩ) | X / X placa | fundo | resíduo | situação")
    for h, d in ident["ordens"].items():
        L.append(f"  {h:5d} | {d['R_mohm']:6.2f} + j{d['X_mohm']:6.2f} | {d['X_sobre_placa']} | {d['fundo_pct']:.2f} % ∠{d['fundo_graus']:.0f}° | "
                 f"{d['residuo_pct']:.1f} % | {d['situacao']}{(' – ' + d['motivo']) if d['motivo'] else ''}")
    if ident.get("serie"):
        L.append(f"  indutância em série a acrescentar: {ident['serie']['L_adicional_uH']:.2f} µH (placa {ident['serie']['L_placa_uH']:.2f} µH)")
    if ident.get("sondas"):
        L.append(f"  sondas de corrente: {ident['sondas']['situacao']} (sequência zero {ident['sondas']['I_seq_zero_pct']:.1f} %)")
    q = (ident.get("qee") or {}).get("cruzamento")
    if q:
        L.append(f"  conferência com a atribuição da QEE: {q['situacao']}" + (f" – {q['motivo']}" if q.get("motivo") else ""))
        for x in q.get("linhas") or []:
            L.append(f"    ordem {x['ordem']}: QEE {x['Z_qee_mohm']} mΩ (fase {x['fase_qee']}, r {x['r_qee']}), capturas {x.get('Z_capturas_mohm', '–')} mΩ, "
                     f"{x['resultado']}; {x['conclusao_qee']}; corrente {x['origem_corrente']}")
    return "\n".join(L)
