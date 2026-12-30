"""Situação dos dados de um projeto e caminho de cálculo – para TODOS os tipos de filtro (v1.64.0, REQ-INT-006 e REQ-USO-006).

O engenheiro recebe de tudo: medição com formas de onda, medição sem formas de onda, só o relatório em PDF, só planilha ou TXT,
nenhuma medição (só a lista de equipamentos), com ou sem diagrama unifilar, com ou sem estudo de proteção, com ou sem a
PlataformaQEE instalada. Este módulo:

  1. `reconhecer(pasta)` – olha a pasta e diz o que há (sem alterar nada nela);
  2. `caminho(sit, tipo)` – para o tipo de filtro, diz de onde sai cada dado necessário, se é MEDIDO, CALCULADO ou PREMISSA,
     que casos de faixa rodam sozinhos, o que falta pedir e qual a situação máxima do resultado;
  3. `decidir(...)` / `gravar(...)` – o engenheiro troca qualquer item pela tela; a decisão fica gravada com data e motivo
     (conducao.json na pasta de trabalho) e vale sobre o que a plataforma reconheceu.

As regras (critérios, faixas, casos e o que cada filtro precisa) ficam em dados/conducao.yaml, editável pela tela.
"""
from __future__ import annotations

import copy
import datetime as _dt
import json
import os
from typing import Any, Dict, List, Optional

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ_REGRAS = os.path.join(RAIZ, "dados", "conducao.yaml")
TIPOS = ("senoidal", "banco", "sintonizado", "amortecido", "ahf", "svg", "hibrido")
NIVEIS_MEDICAO = {                    # do mais forte ao mais fraco
    "ondas": "arquivo do analisador com formas de onda",
    "analisador": "arquivo do analisador sem formas de onda suficientes (registros periódicos)",
    "pdf": "só o relatório de medição em PDF",
    "planilha": "só dados em planilha ou texto",
    "nenhuma": "sem medição (só a lista de equipamentos)",
}
EXT_PLANILHA = (".xlsx", ".xls", ".xlsm", ".csv", ".txt")
EXT_DESENHO = (".dwg", ".dxf")
PALAVRAS_MED = ("harm", "thd", "dht", "medic", "medição", "espectro", "qee", "dranetz", "fluke", "analisador")
PALAVRAS_UNIF = ("unifilar", "single line", "single-line", "sld", "diagrama")

_PADRAO = dict(
    identificacao=dict(n_min=20, var_min=0.15, res_max_pct=10.0, fundo_min_pct=0.10, seq_zero_max_pct=1.0),
    faixas=dict(z_menos_pct=10.0, z_mais_pct=15.0, fundo_pct={5: 5.0, 7: 4.0, 11: 3.0, 13: 2.5}, deseq_pct=2.0),
    casos=dict(rede_impedancia=["Rz", "Rw"], fundo_tensao=["Rh"], desequilibrio=["Ru"], entrada_inversor=["P0"]),
    necessidades={t: ["demanda_fp", "carga_harmonica", "rede_impedancia", "fundo_tensao", "curto", "ponto_ligacao"] for t in TIPOS})

NOMES = dict(carga_harmonica="Corrente harmônica da carga (por ordem)", demanda_fp="Demanda e fator de potência",
             rede_impedancia="Impedância da rede até a barra", fundo_tensao="Distorção de tensão de fundo da rede",
             desequilibrio="Desequilíbrio da tensão", entrada_inversor="Entrada dos inversores (reator ou indutor CC)",
             curto="Curto-circuito na barra (proteção do painel)", ponto_ligacao="Ponto de ligação do filtro",
             inversor="Dados do inversor (manual do fabricante)", cabo_motor="Cabo entre o inversor e o motor", motor="Dados do motor")


def regras(arq: Optional[str] = None) -> Dict[str, Any]:
    """Regras em vigor: dados/conducao.yaml por cima do padrão do código (arquivo ausente ou ilegível = padrão)."""
    r = copy.deepcopy(_PADRAO)
    try:
        import yaml
        with open(arq or ARQ_REGRAS, encoding="utf-8") as fh:
            y = yaml.safe_load(fh) or {}
        for k, v in y.items():
            if isinstance(v, dict) and isinstance(r.get(k), dict):
                r[k].update(v)
            else:
                r[k] = v
    except Exception:                                   # noqa: BLE001
        pass
    r["faixas"]["fundo_pct"] = {int(h): float(v) for h, v in (r["faixas"].get("fundo_pct") or {}).items()}
    return r


def gravar_regras(r: Dict[str, Any], arq: Optional[str] = None) -> str:
    """Grava as regras editadas na tela (guarda a versão anterior ao lado, com a data)."""
    import shutil
    import yaml
    arq = arq or ARQ_REGRAS
    if os.path.isfile(arq):
        shutil.copy2(arq, arq[:-5] + f"_anterior_{_dt.datetime.now():%Y%m%d_%H%M%S}.yaml")
    with open(arq, "w", encoding="utf-8") as fh:
        fh.write("# Regras de condução – gravadas pela tela \"Condução avançada\" em " + f"{_dt.datetime.now():%d/%m/%Y %H:%M}\n")
        yaml.safe_dump({k: r[k] for k in ("identificacao", "faixas", "casos", "necessidades") if k in r}, fh, allow_unicode=True, sort_keys=False)
    return arq


# ------------------------------------------------------------------------------------------------------- reconhecer a pasta
def _planilha_de_medicao(cam: str) -> bool:
    nome = os.path.basename(cam).lower()
    if any(p in nome for p in PALAVRAS_MED):
        return True
    try:
        if cam.lower().endswith((".csv", ".txt")):
            with open(cam, "rb") as fh:
                t = fh.read(4096).decode("latin-1", "ignore").lower()
            return any(p in t for p in ("thd", "harm", "dht", "hg0", "h5", "5ª", "ordem"))
        if cam.lower().endswith((".xlsx", ".xlsm")):
            import openpyxl
            wb = openpyxl.load_workbook(cam, read_only=True, data_only=True)
            for ws in wb.worksheets[:6]:
                if any(p in ws.title.lower() for p in PALAVRAS_MED):
                    return True
                for row in ws.iter_rows(min_row=1, max_row=8, max_col=30, values_only=True):
                    if any(isinstance(x, str) and any(p in x.lower() for p in ("thd", "harm", "dht")) for x in row):
                        return True
    except Exception:                                   # noqa: BLE001
        pass
    return False


def reconhecer(pasta: str, ler_ondas: bool = False, cat=None, log=lambda *a: None) -> Dict[str, Any]:
    """O que há na pasta do cliente (só leitura). `ler_ondas=True` abre os arquivos do analisador pela PlataformaQEE para contar as
    capturas de forma de onda (demora); sem isso, arquivo de analisador conta como 'ondas a confirmar'."""
    from . import ponte_protecao as PP, ponte_qee as PQ, triagem as T
    sit: Dict[str, Any] = dict(pasta=os.path.abspath(pasta), quando=f"{_dt.datetime.now():%Y-%m-%d %H:%M}", avisos=[])
    qee = PQ.localizar(cat)
    sit["qee_instalada"] = bool(qee)
    sit["qee_versao"] = (qee or {}).get("versao", "")
    brutos = PQ.achar_medicoes(pasta)
    pdfs, plan, des, no_zip = [], [], [], []
    fechados: Dict[str, int] = {}
    base = os.path.abspath(pasta)
    for raiz, dirs, arqs in os.walk(base):
        if raiz[len(base):].count(os.sep) >= 5:
            dirs[:] = []
        dirs[:] = [d for d in dirs if not d.startswith((".", "__")) and d.upper() not in ("FILTROS_TRABALHO",)]
        for a in arqs:
            c, low = os.path.join(raiz, a), a.lower()
            if low.endswith(".zip"):
                try:
                    import zipfile
                    with zipfile.ZipFile(c) as z:
                        for n in z.namelist()[:2000]:
                            nl = os.path.basename(n).lower()
                            if nl.endswith(EXT_DESENHO) or (nl.endswith((".pdf", ".png", ".jpg", ".jpeg")) and any(p in nl for p in PALAVRAS_UNIF)):
                                des.append(c + " › " + n)
                            elif nl.endswith(tuple(PQ.EXT_ANALISADOR)):
                                no_zip.append(c + " › " + n)
                            elif nl.endswith((".pdf", ".xlsx", ".xls")):
                                fechados[a] = fechados.get(a, 0) + 1
                except Exception:                           # noqa: BLE001
                    pass
            elif low.endswith(EXT_DESENHO) or (low.endswith((".pdf", ".png", ".jpg", ".jpeg")) and any(p in low for p in PALAVRAS_UNIF)):
                des.append(c)
            elif low.endswith(".pdf"):
                pdfs.append(c)
            elif low.endswith(EXT_PLANILHA) and c not in brutos and _planilha_de_medicao(c):
                plan.append(c)
    rel = []
    for c in pdfs[:60]:
        try:
            t = T.texto(c, max_pag=6)
            if T._eh_qee(t, os.path.basename(c)):
                rel.append(c)
            elif T._eh_desenho(c):
                des.append(c)
        except Exception:                               # noqa: BLE001
            pass
    ondas = None
    if brutos and ler_ondas and qee:
        try:
            from . import estudo_calibracao as EC, identificacao_medicao as IM
            ondas = max(len(IM.capturas_validas(EC.ler_capturas(b, qee["pasta"], log=log))) for b in brutos[:3])
        except Exception as ex:                         # noqa: BLE001
            sit["avisos"].append(f"formas de onda não lidas: {type(ex).__name__}: {ex}")
    n_min = int(regras()["identificacao"]["n_min"])
    if brutos and not qee:
        nivel = "pdf" if rel else ("planilha" if plan else "nenhuma")
        sit["avisos"].append("há arquivo do analisador, mas a PlataformaQEE não está instalada neste computador: o arquivo não pode ser "
                             "lido – segue pelo relatório em PDF, pela planilha ou pela entrada manual")
    elif brutos:
        nivel = "ondas" if (ondas is None or ondas >= n_min) else "analisador"
        if ondas is None:
            sit["avisos"].append("arquivo do analisador encontrado; a quantidade de formas de onda ainda não foi conferida")
    else:
        nivel = "pdf" if rel else ("planilha" if plan else "nenhuma")
    sit["medicao"] = dict(nivel=nivel, descricao=NIVEIS_MEDICAO[nivel], arquivos_analisador=brutos, relatorios_pdf=rel, planilhas=plan,
                          capturas=ondas, ondas_conferidas=ondas is not None)
    if no_zip:
        sit["avisos"].append(f"há {len(no_zip)} arquivo(s) de analisador dentro de .zip (ex.: {os.path.basename(no_zip[0])}): extraia para a plataforma poder ler")
    for z_nome, qt in fechados.items():
        sit["avisos"].append(f"{z_nome}: {qt} documento(s) dentro do .zip não foram abertos (pode haver desenho ou relatório): extraia, ou marque à mão o que existe")
    sit["unifilar"] = dict(tem=bool(des), arquivos=des[:20])
    try:
        pr = PP.achar(pasta)
    except Exception:                                   # noqa: BLE001
        pr = dict(modelos=[], ptw=[])
    sit["protecao"] = dict(tem=bool(pr["modelos"] or pr["ptw"]), modelos=pr["modelos"], ptw=pr["ptw"])
    return sit


def situacao_manual(medicao: str = "nenhuma", unifilar: bool = False, protecao: bool = False, qee_instalada: bool = True,
                    rede_identificada: bool = False, inversor_manual: bool = False, capturas: Optional[int] = None) -> Dict[str, Any]:
    """Situação informada à mão (sem pasta) – para a tela e para os testes."""
    assert medicao in NIVEIS_MEDICAO, medicao
    return dict(pasta="", quando=f"{_dt.datetime.now():%Y-%m-%d %H:%M}", avisos=[], qee_instalada=qee_instalada,
                medicao=dict(nivel=medicao, descricao=NIVEIS_MEDICAO[medicao], arquivos_analisador=[], relatorios_pdf=[], planilhas=[],
                             capturas=capturas, ondas_conferidas=capturas is not None),
                unifilar=dict(tem=unifilar, arquivos=[]), protecao=dict(tem=protecao, modelos=[], ptw=[]),
                rede_identificada=rede_identificada, inversor_manual=inversor_manual)


# ------------------------------------------------------------------------------------------------------- caminho de cálculo
def _item(k, situacao, fonte, obs="", pedir=""):
    return dict(item=k, nome=NOMES.get(k, k), situacao=situacao, fonte=fonte, obs=obs, pedir=pedir, origem="plataforma")


def _fonte(k: str, sit: Dict[str, Any]) -> Dict[str, Any]:
    med = sit["medicao"]["nivel"]
    tem_med = med != "nenhuma"
    ident = bool(sit.get("rede_identificada"))
    prot, unif = sit["protecao"]["tem"], sit["unifilar"]["tem"]
    if k == "carga_harmonica":
        if med == "ondas":
            return _item(k, "MEDIDO", "formas de onda do analisador: espectro por fase, com ângulo")
        if tem_med:
            return _item(k, "MEDIDO", f"{NIVEIS_MEDICAO[med]}: amplitudes por ordem", "ângulo das harmônicas não medido – PREMISSA",
                         "arquivo do analisador com formas de onda")
        return _item(k, "PREMISSA", "lista de equipamentos: espectro pelo tipo de conversor e pelo manual do fabricante",
                     "a distorção real depende da carga e da rede", "medição de corrente por ordem em regime")
    if k == "demanda_fp":
        return _item(k, "MEDIDO", NIVEIS_MEDICAO[med]) if tem_med else \
            _item(k, "PREMISSA", "potência de placa e fator de carga informado", "", "medição de 7 dias ou fatura de energia")
    if k == "rede_impedancia":
        if ident:
            return _item(k, "MEDIDO", "identificada pelas formas de onda com a carga variando (ordens aceitas); placa nas demais")
        if prot:
            return _item(k, "CALCULADO", "estudo de proteção (rede do PTW ou da PlataformaPROTECAO): concessionária, trafos e cabos",
                         "tolerância de placa não removida: roda a faixa", "medição com formas de onda em duas cargas")
        if unif:
            return _item(k, "PREMISSA", "placa do transformador lida do diagrama unifilar; concessionária como barra infinita",
                         "roda a faixa de impedância", "curto mínimo e máximo da concessionária; folha de ensaio do trafo")
        return _item(k, "PREMISSA", "transformador informado pelo engenheiro (kVA e Z %); concessionária como barra infinita",
                     "sem unifilar nem estudo: conferir o ponto e o trafo", "diagrama unifilar; curto da concessionária; placa do trafo")
    if k == "fundo_tensao":
        if ident:
            return _item(k, "MEDIDO", "termo independente do ajuste pelas formas de onda (módulo e ângulo)")
        if tem_med:
            return _item(k, "ESTIMADO", "tensão por ordem medida com a carga ligada, descontada a parte da carga (IEC/TR 61000-3-6)",
                         "ângulo 0° – PREMISSA; roda também o caso de fundo alto", "medição com as cargas não lineares desligadas")
        return _item(k, "PREMISSA", "rede senoidal no caso de projeto", "roda o caso de fundo no nível de planejamento",
                     "medição de tensão por ordem no ponto de ligação")
    if k == "desequilibrio":
        if med == "ondas":
            return _item(k, "MEDIDO", "sequência negativa da tensão a vazio pelas formas de onda")
        if tem_med:
            return _item(k, "MEDIDO", "fator de desequilíbrio do registro do analisador ou do relatório", "ângulo não medido – PREMISSA")
        return _item(k, "PREMISSA", "tensão equilibrada no caso de projeto", "roda o caso de 2 % de sequência negativa",
                     "medição das três tensões")
    if k == "entrada_inversor":
        if sit.get("inversor_manual"):
            return _item(k, "CATÁLOGO", "manual do fabricante do inversor (código completo)")
        return _item(k, "PREMISSA", "entrada típica da tecnologia", "roda o caso sem reator como condição de compra",
                     "foto da placa e código completo de cada inversor")
    if k == "curto":
        if prot:
            return _item(k, "CALCULADO", "estudo de proteção: curto na barra de ligação")
        return _item(k, "PREMISSA", "transformador com barra infinita a montante (pior caso para o curto)", "",
                     "estudo de curto-circuito ou curto da concessionária")
    if k == "ponto_ligacao":
        if unif or prot:
            return _item(k, "CONFIRMADO", "diagrama unifilar" if unif else "rede do estudo de proteção")
        return _item(k, "PREMISSA", "ponto declarado pelo engenheiro", "sem desenho para conferir a barra, o disjuntor e o espaço",
                     "diagrama unifilar atualizado e fotos do painel")
    if k in ("inversor", "cabo_motor", "motor"):
        return _item(k, "CATÁLOGO" if sit.get("inversor_manual") or k != "inversor" else "PREMISSA",
                     "manual do fabricante e dados de placa informados", "equipamento do cliente é fixo: nunca ajustado",
                     "" if sit.get("inversor_manual") else "código completo do inversor, comprimento e seção do cabo, placa do motor")
    return _item(k, "PREMISSA", "não previsto nas regras", "", "")


def caminho(sit: Dict[str, Any], tipo: str, decisoes: Optional[Dict[str, Any]] = None, reg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Caminho de cálculo para o tipo de filtro nesta situação, já com as decisões do engenheiro aplicadas."""
    assert tipo in TIPOS, tipo
    reg = reg or regras()
    dec = decisoes or {}
    itens = []
    for k in reg["necessidades"].get(tipo, _PADRAO["necessidades"][tipo]):
        it = _fonte(k, sit)
        d = dec.get(k)
        if d:
            it.update({c: d[c] for c in ("situacao", "fonte", "obs", "pedir") if d.get(c) not in (None, "")})
            it.update(origem="engenheiro", motivo=d.get("motivo", ""), data=d.get("data", ""))
        itens.append(it)
    nao_medido = {it["item"] for it in itens if it["situacao"] not in ("MEDIDO", "CATÁLOGO", "CONFIRMADO")}
    casos: List[str] = []
    if tipo in ("ahf", "svg", "hibrido"):
        for k, lst in reg["casos"].items():
            if k in nao_medido and k in {it["item"] for it in itens}:
                casos += [c for c in lst if c not in casos]
    elif tipo != "senoidal" and "rede_impedancia" in nao_medido:
        casos = ["rede nominal", "rede mínima", "N−1 de transformador", "cantos de tolerância de C e L"]
    if isinstance(dec.get("casos"), dict) and dec["casos"].get("lista") is not None:
        casos = list(dec["casos"]["lista"])
    med = sit["medicao"]["nivel"]
    if med == "ondas" and sit.get("rede_identificada"):
        nivel, smax = "A", "VALIDADO COM MEDIÇÃO (se a medição não entrou no ajuste do modelo; senão CALIBRADO)"
    elif med != "nenhuma":
        nivel, smax = "B", "VERIFICADO NUMERICAMENTE"
    else:
        nivel, smax = "C", "VERIFICADO NUMERICAMENTE"
    if tipo == "senoidal":
        smax = "VERIFICADO NUMERICAMENTE" if nivel != "A" else smax
    passos = []
    if med in ("ondas", "analisador") and sit.get("qee_instalada", True):
        passos.append("ler o arquivo do analisador pela PlataformaQEE" + (" e identificar a rede pelas formas de onda" if med == "ondas" else ""))
    elif med == "pdf":
        passos.append("ler o relatório em PDF (triagem) e conferir os números na tela")
    elif med == "planilha":
        passos.append("importar a planilha ou o texto e conferir as colunas na tela")
    else:
        passos.append("montar a carga pela lista de equipamentos e pelo manual de cada conversor")
    passos.append("rede pelo estudo de proteção" if sit["protecao"]["tem"] else "rede pela placa do transformador" +
                  (" lida do unifilar" if sit["unifilar"]["tem"] else " informada"))
    if casos:
        passos.append("rodar o caso de projeto e os casos de faixa: " + ", ".join(casos))
    passos.append("cruzar os motores de cálculo (frequência e tempo) antes de liberar o resultado")
    return dict(tipo=tipo, nivel=nivel, situacao_maxima=smax, itens=itens, casos=casos, passos=passos,
                resultado_em_faixa=bool(casos) and nivel != "A",
                pedir=[f"{it['nome']}: {it['pedir']}" for it in itens if it.get("pedir") and it["situacao"] not in ("MEDIDO", "CONFIRMADO", "CATÁLOGO")],
                avisos=list(sit.get("avisos") or []))


# ------------------------------------------------------------------------------------------------------- decisões do engenheiro
def decidir(decisoes: Optional[Dict[str, Any]], item: str, motivo: str, **campos) -> Dict[str, Any]:
    """Acrescenta ou troca uma decisão do engenheiro (situacao=, fonte=, obs=, pedir= ou, para item 'casos', lista=[...])."""
    d = dict(decisoes or {})
    d[item] = dict(campos, motivo=motivo, data=f"{_dt.datetime.now():%Y-%m-%d %H:%M}")
    return d


def gravar(pasta_trabalho: str, sit: Dict[str, Any], decisoes: Dict[str, Any], tipo: str) -> str:
    os.makedirs(pasta_trabalho, exist_ok=True)
    arq = os.path.join(pasta_trabalho, "conducao.json")
    hist = []
    if os.path.isfile(arq):
        try:
            hist = json.load(open(arq, encoding="utf-8")).get("historico", [])
        except Exception:                               # noqa: BLE001
            pass
    hist.append(dict(quando=f"{_dt.datetime.now():%Y-%m-%d %H:%M}", tipo=tipo, decisoes=decisoes))
    with open(arq, "w", encoding="utf-8") as fh:
        json.dump(dict(situacao=sit, decisoes=decisoes, tipo=tipo, caminho=caminho(sit, tipo, decisoes), historico=hist[-50:]), fh,
                  ensure_ascii=False, indent=1, default=str)
    return arq


def carregar(pasta_trabalho: str) -> Dict[str, Any]:
    arq = os.path.join(pasta_trabalho, "conducao.json")
    return json.load(open(arq, encoding="utf-8")) if os.path.isfile(arq) else {}
