"""Caminho declarado para o caso SEM medição de campo (v1.64.0, REQ-SIM-044).

Três níveis de dados, do mais forte ao mais fraco:
  A – arquivo do analisador com formas de onda e carga variando: a rede é identificada (fsen/identificacao_medicao.py) – MEDIDO;
  B – só amplitudes (relatório em PDF, arquivo sem capturas ou com poucas): a carga é medida, a rede continua de placa – PREMISSA com faixa;
  C – sem medição: carga de projeto e rede de placa – tudo PREMISSA com faixa.
Nos níveis B e C cada parâmetro que a medição daria entra com um valor adotado e uma FAIXA, cada extremo da faixa vira um caso
simulado, e o resultado sai em faixa (pior e melhor caso), não em número único. A situação máxima do estudo é
VERIFICADO NUMERICAMENTE: os motores conferem entre si, mas nada foi comparado com o campo.

Os números da faixa têm a fonte ao lado. Os valores de norma foram escritos de memória e estão marcados "conferir no texto":
não são citação literal.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List

CASOS_FAIXA = ("Rz", "Rw", "Rh", "Ru")          # extremos de rede rodados automaticamente sem medição (ids de atp_ativo.CASOS_EXTRA)
CASO_CONDICAO = "P0"                             # entrada do inversor sem reator: condição de compra, não entra na faixa
SITUACAO_MAXIMA = "VERIFICADO NUMERICAMENTE"

PREMISSAS: List[Dict[str, str]] = [
    dict(parametro="Impedância do transformador (e da rede até a barra)", adotado="placa", faixa="−10 % a +15 %", casos="Rz, Rw",
         fonte="−10 %: tolerância de impedância da IEC 60076-1 na derivação principal para Z < 10 % (±10 %; ±7,5 % para Z ≥ 10 %) – conferido em fonte secundária em 30/12/2026, falta o texto da norma; +15 %: tolerância +10 % mais a reatância "
               "real acima da placa encontrada na calibração da CASAN (6 a 14 % nas ordens 5 a 19) – PREMISSA Electric",
         pedir="folha de ensaio do transformador (Z % e perdas em curto na derivação em uso); medição com formas de onda em duas cargas"),
    dict(parametro="Curto-circuito da concessionária no ponto de entrega", adotado="valor informado, ou barra infinita se não houver",
         faixa="mínimo e máximo da concessionária", casos="entra na impedância (Rz, Rw)",
         fonte="barra infinita é o pior caso para o curto e o melhor para a distorção de tensão: sem o dado, a faixa de impedância acima cobre",
         pedir="curto trifásico mínimo e máximo e X/R no ponto de entrega, por escrito da concessionária"),
    dict(parametro="Distorção de tensão de fundo da rede", adotado="zero (rede senoidal)", faixa="zero até 5ª 5 %, 7ª 4 %, 11ª 3 %, 13ª 2,5 %",
         casos="Rh",
         fonte="níveis de planejamento indicativos de MT da IEC/TR 61000-3-6 (conferir no texto); ângulo 0° – PREMISSA (o ângulo real muda "
               "o resultado e só a medição dá)",
         pedir="medição de tensão por ordem com as cargas não lineares desligadas, ou com a carga em duas etapas"),
    dict(parametro="Desequilíbrio da tensão de alimentação", adotado="zero", faixa="zero a 2 % de sequência negativa", casos="Ru",
         fonte="nível de compatibilidade de desequilíbrio da IEC 61000-2-2 para BT (conferir no texto); ângulo 0° – PREMISSA",
         pedir="medição das três tensões (fator de desequilíbrio) no ponto de ligação"),
    dict(parametro="Entrada dos inversores (reator CA ou indutor CC)", adotado="manual do fabricante do inversor", faixa="com e sem reator",
         casos="P0 (condição de compra)",
         fonte="sem placa nem manual a entrada é PREMISSA; sem reator o di/dt não é coberto por mais módulos",
         pedir="foto da placa e código completo de cada inversor; confirmação do reator ou indutor instalado"),
    dict(parametro="Tensão a vazio na barra", adotado="nominal pela derivação cadastrada do transformador", faixa="não variada",
         casos="–", fonte="derivação e tensão de MT informadas; sem informação, tensão nominal – PREMISSA",
         pedir="derivação em uso no comutador e tensão de MT medida ou contratada"),
    dict(parametro="Carga (potência e número de inversores em serviço)", adotado="carga de projeto (placa)", faixa="não variada",
         casos="–", fonte="lista de cargas do projeto; a distorção relativa de um inversor de 6 pulsos cresce em carga parcial",
         pedir="medição de corrente por ordem em regime, com o número de inversores ligados anotado"),
]


def nivel_de_dados(usa_medicao: bool, n_capturas: int = 0, rede_identificada: bool = False) -> Dict[str, str]:
    """Nível A, B ou C (ver o cabeçalho) e o que ele permite afirmar."""
    if usa_medicao and rede_identificada:
        return dict(nivel="A", nome="medição com formas de onda", rede="MEDIDO (ordens identificadas) e placa nas demais",
                    situacao_maxima="VALIDADO COM MEDIÇÃO, se a medição não tiver entrado no ajuste; senão CALIBRADO")
    if usa_medicao:
        return dict(nivel="B", nome="medição só com amplitudes" + (f" ({n_capturas} capturas: insuficiente para a rede)" if n_capturas else ""),
                    rede="PREMISSA de placa com faixa", situacao_maxima=SITUACAO_MAXIMA)
    return dict(nivel="C", nome="sem medição", rede="PREMISSA de placa com faixa", situacao_maxima=SITUACAO_MAXIMA)


def _m(c: Dict[str, Any], lado: str, k: str):
    v = (c.get(lado) or {}).get(k)
    return None if v is None else float(v)


def faixa(casos: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Resultado em faixa a partir dos casos simulados (dicts com id, sem, com e I_nec ou I_necessaria): mínimo, máximo e o caso de
    cada extremo, entre o caso de projeto (R) e os casos de faixa que rodaram. O caso sem reator fica à parte (condição)."""
    cs = {c["id"]: c for c in casos}
    uso = [k for k in ("R",) + CASOS_FAIXA if k in cs]
    out: Dict[str, Any] = dict(casos=uso, faltam=[k for k in CASOS_FAIXA if k not in cs], situacao_maxima=SITUACAO_MAXIMA, grandezas={})
    if "R" not in cs:
        out["erro"] = "sem o caso de projeto (R)"
        return out
    G = (("THDi_rede_com", "com", "THDi_rede_%", "THDi da rede com o filtro (%)"), ("THDv_com", "com", "THDv_%", "THDv na barra com o filtro (%)"),
         ("THDi_rede_sem", "sem", "THDi_rede_%", "THDi da rede sem o filtro (%)"), ("THDv_sem", "sem", "THDv_%", "THDv na barra sem o filtro (%)"))
    for nome, lado, k, rot in G:
        v = [(x, i) for x, i in ((_m(cs[i], lado, k), i) for i in uso) if x is not None]
        if v:
            out["grandezas"][nome] = dict(rotulo=rot, projeto=_m(cs["R"], lado, k), min=min(v)[0], caso_min=min(v)[1], max=max(v)[0], caso_max=max(v)[1])
    v = [(float(cs[i].get("I_nec", cs[i].get("I_necessaria")) or 0), i) for i in uso]
    out["grandezas"]["I_filtro"] = dict(rotulo="corrente harmônica necessária do filtro (A)", projeto=v[0][0], min=min(v)[0], caso_min=min(v)[1],
                                        max=max(v)[0], caso_max=max(v)[1])
    if CASO_CONDICAO in cs:
        c = cs[CASO_CONDICAO]
        out["condicao"] = dict(caso=CASO_CONDICAO, THDi_rede_com=_m(c, "com", "THDi_rede_%"), I_filtro=float(c.get("I_nec", c.get("I_necessaria")) or 0))
    out["completa"] = not out["faltam"]
    return out


def dados_a_pedir() -> List[str]:
    return [f"{p['parametro']}: {p['pedir']}" for p in PREMISSAS]


def texto(fx: Dict[str, Any], lang: str = "pt") -> List[str]:
    """Linhas para as conclusões do estudo (PT ou EN)."""
    if fx.get("erro") or not fx.get("grandezas"):
        return []
    g = fx["grandezas"]
    n = lambda x: f"{x:.1f}" if lang == "en" else f"{x:.1f}".replace(".", ",")
    a, v, i = g.get("THDi_rede_com"), g.get("THDv_com"), g["I_filtro"]
    if lang == "en":
        L = [("⚠ " if not fx["completa"] else "ℹ ") + f"No field measurement: the grid is an ASSUMPTION and the result is a RANGE over the cases "
             f"{', '.join(fx['casos'])}"
             + (f" – grid THDi with the filter {n(a['min'])} to {n(a['max'])} % (worst: {a['caso_max']})" if a else "")
             + (f", bus THDv {n(v['min'])} to {n(v['max'])} % (worst: {v['caso_max']})" if v else "")
             + f", filter harmonic current {i['min']:.0f} to {i['max']:.0f} A (worst: {i['caso_max']}). Highest status of this study: "
               "NUMERICALLY VERIFIED – not validated in the field."]
        if fx["faltam"]:
            L.append(f"⚠ Range cases not run: {', '.join(fx['faltam'])} – the range is incomplete.")
        return L
    L = [("⚠ " if not fx["completa"] else "ℹ ") + f"Sem medição de campo: a rede é PREMISSA e o resultado é uma FAIXA entre os casos {', '.join(fx['casos'])}"
         + (f" – THDi da rede com o filtro de {n(a['min'])} a {n(a['max'])} % (pior: {a['caso_max']})" if a else "")
         + (f", THDv na barra de {n(v['min'])} a {n(v['max'])} % (pior: {v['caso_max']})" if v else "")
         + f", corrente harmônica do filtro de {i['min']:.0f} a {i['max']:.0f} A (pior: {i['caso_max']}). Situação máxima deste estudo: "
           f"{SITUACAO_MAXIMA} – não validado em campo."]
    if fx["faltam"]:
        L.append(f"⚠ Casos de faixa não rodados: {', '.join(fx['faltam'])} – a faixa está incompleta.")
    return L


def resumo(casos: Iterable[Dict[str, Any]], usa_medicao: bool = False, n_capturas: int = 0, rede_identificada: bool = False) -> Dict[str, Any]:
    """Tudo o que o relatório e a tela precisam: nível de dados, premissas com faixa e fonte, resultado em faixa e dados a pedir."""
    fx = faixa(casos)
    return dict(nivel=nivel_de_dados(usa_medicao, n_capturas, rede_identificada), premissas=PREMISSAS, faixa=fx,
                dados_a_pedir=dados_a_pedir(), texto_pt=texto(fx, "pt"), texto_en=texto(fx, "en"))
