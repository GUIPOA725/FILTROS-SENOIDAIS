"""DOCUMENTO MESTRE do filtro ativo AHF / SVG (v1.47.0) – a referência única do projeto, em INGLÊS (fabricante na China,
Europa, EUA) e em PORTUGUÊS (montadora e cliente no Brasil), gerados dos MESMOS dados.

Conteúdo (ordem de um projeto executivo internacional):
  1 Controle do documento e escopo · 2 Normas aplicáveis · 3 Condições do local · 4 Sistema elétrico do cliente (resumo do
  unifilar: trafo, entrada, barramento, TC, medidor, alimentadores e cargas, ponto de ligação do filtro) · 5 Medições de campo
  (corrente e tensão harmônica por ordem, com a estatística e a fonte) · 6 Folha de dados para o fabricante dos módulos ·
  7 Base de projeto e dimensionamento · 8 Memória de cálculo elétrica · 9 TC, medição e comunicação · 10 Painel: arranjo rack,
  ventilação (entrada/saída de ar), térmica e afastamentos · 11 Lista de desenhos e listas · 12 Montagem, ensaios e
  comissionamento · 13 PONTOS DE ESPERA (o que precisa ser confirmado antes de fabricar) · Anexos: desenhos.

Regra: nada é inventado. Todo valor de campo leva a FONTE (ped.unifilar_cliente["fontes"], ped.origem_dados); o que não tem
fonte aparece como "a confirmar / to be confirmed" e entra nos pontos de espera. Os textos que vêm dos cálculos (em português)
passam por traduzir(); o que não tiver tradução é listado por nao_traduzidos() – conferência antes de publicar.
"""
from __future__ import annotations

import datetime as _dt
import os
import re

# ------------------------------------------------------------------------------------------------ tradução
# glossário técnico PT → EN, aplicado da frase mais longa para a mais curta (termos de engenharia elétrica, IEC/IEEE)
GLOSS = [
    ("PRODIST Módulo", "PRODIST Module"), ("e série", "and series"), ("relatório", "report"), ("Relatório", "Report"), ("desenho", "drawing"), ("Desenho", "Drawing"), ("questionário", "questionnaire"),
    ("pág.", "p."), ("unifilar básico", "basic single-line"), ("unifilar", "single-line"), ("não é placa", "not a nameplate"),
    ("não informado em", "not provided at"), ("qual reserva", "which spare"), ("só", "only"), ("foto", "photo"), ("fotos", "photos"),
    ("extraível motorizado", "drawout, motorised"), ("forma", "form"), ("colunas", "columns"), ("chassi", "chassis"),
    ("retirado após a enchente de", "removed after the flood of"), ("neutro solidamente aterrado", "solidly earthed neutral"),
    ("secundário", "secondary"), ("inversor", "drive"), ("Inversor", "Drive"), ("adotado o medido", "measured value adopted"),
    ("lado do trafo", "transformer side"), ("classe", "class"), ("Medição Geral", "General Metering"),
    ("a confirmar", "to be confirmed"), ("não informado", "not provided"), ("premissa", "assumption"),
    ("Temperatura de projeto do ar", "Design air temperature"), ("Densidade do ar (ventilação)", "Air density (ventilation)"),
    ("módulos, cabos e disjuntores dimensionados nesta temperatura", "modules, cables and breakers sized at this temperature"),
    ("sem redução de tensão de isolamento nem de corrente", "no derating of insulation voltage or current"),
    ("vazão de ar dos módulos sem correção", "module airflow without correction"), ("× nível do mar", "× sea level"),
    ("atmosfera padrão", "standard atmosphere"), ("média 24 h", "24 h average"), ("acima disso, projeto especial", "above that, special design"),
    ("Corrente de curto-circuito", "Short-circuit current"), ("Curto-circuito", "Short circuit"), ("curto-circuito", "short circuit"),
    ("Corrente de pico", "Peak current"), ("corrente de pico", "peak current"), ("Fator de pico", "Peak factor"),
    ("Capacidade de interrupção", "Breaking capacity"), ("capacidade de interrupção", "breaking capacity"),
    ("Capacidade de estabelecimento", "Making capacity"), ("Alimentador", "Feeder"), ("alimentador", "feeder"),
    ("Ramal do módulo", "Module branch"), ("ramal do módulo", "module branch"), ("Proteção", "Protection"), ("proteção", "protection"),
    ("Comando", "Control"), ("comando", "control"), ("Ambiente", "Environment"), ("Gabinete", "Cabinet"), ("gabinete", "cabinet"),
    ("Queda de tensão", "Voltage drop"), ("queda de tensão", "voltage drop"), ("Seção", "Cross-section"), ("seção", "cross-section"),
    ("condutores por fase", "conductors per phase"), ("por fase", "per phase"), ("trifólio", "trefoil"), ("bandeja", "cable tray"),
    ("agrupamento", "grouping"), ("Agrupamento", "Grouping"), ("temperatura", "temperature"), ("Temperatura", "Temperature"),
    ("efeito pelicular", "skin effect"), ("harmônicas", "harmonics"), ("harmônica", "harmonic"), ("Harmônicas", "Harmonics"),
    ("Coordenação", "Coordination"), ("coordenação", "coordination"), ("seletividade", "selectivity"), ("Seletividade", "Selectivity"),
    ("ajuste", "setting"), ("Ajuste", "Setting"), ("disjuntor de saída do QGBT", "MDB outgoing breaker"), ("QGBT", "MDB"),
    ("disjuntor geral", "main breaker"), ("Disjuntor geral", "Main breaker"), ("disjuntores", "breakers"), ("Disjuntores", "Breakers"),
    ("disjuntor", "breaker"), ("Disjuntor", "Breaker"), ("barramento", "busbar"), ("Barramento", "Busbar"),
    ("fusíveis", "fuses"), ("fusível", "fuse"), ("Fusível", "Fuse"), ("transformador de comando", "control transformer"),
    ("Transformador de comando", "Control transformer"), ("trafo de comando", "control transformer"),
    ("transformador", "transformer"), ("Transformador", "Transformer"), ("trafo", "transformer"), ("Trafo", "Transformer"),
    ("TC auxiliares", "auxiliary CTs"), ("TC auxiliar", "auxiliary CT"), ("TC principal", "main CT"), ("TC", "CT"),
    ("Carga do TC", "CT burden"), ("carga do TC", "CT burden"), ("comprimento", "length"), ("Comprimento", "Length"),
    ("cabo", "cable"), ("Cabo", "Cable"), ("cabos", "cables"), ("Cabos", "Cables"), ("módulos", "modules"), ("Módulos", "Modules"),
    ("módulo", "module"), ("Módulo", "Module"), ("reserva", "spare"), ("Reserva", "Spare"), ("painel", "panel"), ("Painel", "Panel"),
    ("portas perfuradas", "perforated doors"), ("porta perfurada", "perforated door"), ("área livre", "free area"),
    ("Área livre", "Free area"), ("vazão", "airflow"), ("Vazão", "Airflow"), ("perdas", "losses"), ("Perdas", "Losses"),
    ("ventilação", "ventilation"), ("Ventilação", "Ventilation"), ("sala climatizada", "air-conditioned room"),
    ("ar-condicionado", "air conditioning"), ("Falha do AC", "AC failure"), ("sala", "room"), ("Sala", "Room"),
    ("fabricante", "manufacturer"), ("Fabricante", "Manufacturer"), ("catálogo", "catalogue"), ("manual", "manual"),
    ("frente", "front"), ("Frente", "Front"), ("trás", "rear"), ("Trás", "Rear"), ("teto", "roof"), ("acima", "above"),
    ("entrada", "inlet"), ("saída", "outlet"), ("ar frio", "cold air"), ("ar quente", "hot air"),
    ("Corrente instalada", "Installed current"), ("corrente instalada", "installed current"), ("Corrente", "Current"),
    ("corrente", "current"), ("Tensão", "Voltage"), ("tensão", "voltage"), ("Potência", "Power"), ("potência", "power"),
    ("Módulos em paralelo", "Modules in parallel"), ("por sistema", "per system"), ("laço de TC", "CT loop"),
    ("TDD na barra", "TDD at the bus"), ("depois", "after"), ("antes", "before"), ("necessário", "required"),
    ("Dimensionamento", "Sizing"), ("dimensionamento", "sizing"), ("margem", "margin"), ("confirmar", "confirm"),
    ("Medição", "Measurement"), ("medição", "measurement"), ("medido", "measured"), ("Medido", "Measured"),
    ("estimado", "estimated"), ("estimada", "estimated"), ("calculado", "calculated"), ("aprovado", "approved"),
    ("APROVADO", "APPROVED"), ("ATENÇÃO", "ATTENTION"), ("REPROVADO", "REJECTED"), ("Aterramento", "Earthing"),
    ("aterramento", "earthing"), ("barra PE", "PE bar"), ("Separação força × sinal", "Power × signal segregation"),
    ("Ar frio × quente", "Cold × hot air"), ("tampas cegas", "blanking plates"), ("tampa cega", "blanking plate"),
    ("montantes", "uprights"), ("montante", "upright"), ("trilhos", "rails"), ("trilho", "rail"), ("Peso nos trilhos", "Load on rails"),
    ("Acesso", "Access"), ("Câmara fria (frente)", "Cold chamber (front)"), ("Câmara quente (trás)", "Hot chamber (rear)"),
    ("Coluna – largura", "Column – width"), ("Canaletas laterais", "Side cable ducts"), ("canaleta", "cable duct"),
    ("Disjuntores × módulos", "Breakers × modules"), ("Portas perfuradas", "Perforated doors"),
    ("Cabo de força do módulo", "Module power cable"), ("uma bitola", "one size"), ("bitola", "size"),
    ("lados opostos", "opposite sides"), ("boas práticas", "good practice"), ("sem obstrução", "unobstructed"),
    ("todas as massas", "all exposed conductive parts"), ("ligações", "connections"), ("estrutura", "structure"),
    ("placas", "plates"), ("portas", "doors"), ("porta", "door"), ("cordoalha", "braid"),
    ("de cada", "of each"), ("cada", "each"), ("todos", "all"), ("todas", "all"), ("até", "up to"), ("pela", "by the"),
    ("pelo", "by the"), ("para", "for"), ("com", "with"), ("sem", "without"), ("entre", "between"), ("lado", "side"),
    ("na", "at the"), ("no", "at the"), ("nos", "at the"), ("nas", "at the"), ("e", "and"), ("ou", "or"), ("de", "of"),
    ("do", "of the"), ("da", "of the"), ("dos", "of the"), ("das", "of the"), ("em", "in"), ("por", "per"), ("é", "is"),
    ("não", "not"), ("mín.", "min."), ("máx.", "max."), ("Rede", "Network"), ("rede", "network"), ("carga", "load"),
    ("Carga", "Load"), ("cargas", "loads"), ("Cargas", "Loads"), ("Ligação", "Connection"), ("ligação", "connection"),
]
_GL = sorted(GLOSS, key=lambda kv: -len(kv[0]))
_FALTA = set()


_NUM = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:[.,]\d+)*")
_TRAD = None
_TODOS = set()
_SAIDAS = set()          # textos já traduzidos (reportlab/matplotlib podem desenhar de novo o que já passou por traduzir)
_TAG = re.compile(r"(?<!\w)[=+][A-Z][A-Z0-9_]*")   # designações IEC 81346 (=FORCA1, +PAINEL) não se traduzem


def _chave(txt):
    """Modelo do texto com os números trocados por '#' (o mesmo texto com outros valores usa a mesma tradução)."""
    return _NUM.sub("#", str(txt)).strip()


def _trad():
    global _TRAD
    if _TRAD is None:
        import json
        arq = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "traducao_en.json")
        try:
            _TRAD = {_chave(k): v for k, v in json.load(open(arq, encoding="utf-8")).items()}
        except (OSError, ValueError):
            _TRAD = {}
    return _TRAD


# modelos com nomes variáveis (código do projeto, cliente, modelo do módulo): o resto passa de novo por traduzir()
_RX = [
    (r"Projeto (.+?) – (.+?) – painel (.+?) – cotas em mm", lambda m: f"Project {m[1]} – {m[2]} – panel {m[3]} – dimensions in mm"),
    (r"Painel (AHF|SVG)  (\S+)  –  (\d+) gabinete\(s\), total (.+?) mm(?:  –  (\d+) módulos necessários \+ (\d+) reserva \(N\+(\d+)\))?",
     lambda m: f"{m[1]} panel  {m[2]}  –  {m[3]} cabinet(s), total {m[4]} mm"
               + (f"  –  {m[5]} modules required + {m[6]} spare (N+{m[7]})" if m[5] else "")),
    (r"Desenho: Painel (.+)", lambda m: f"Drawing: Panel {m[1]}"),
    (r"(\d+) × (.+?) instalados: (\d+) ligados \((\d+) A\) e (\d+) desligados \(reserva fria\)",       # v1.49.8
     lambda m: f"{m[1]} × {m[2]} installed: {m[3]} running ({m[4]} A) and {m[5]} switched off (cold spare)"),
    (r"(\d+) × (\d+) kW, ponte de diodos 6 pulsos(?: – (.+))?",
     lambda m: f"{m[1]} × {m[2]} kW, 6-pulse diode bridge" + (f" – {m[3]}" if m[3] else "")),
    (r"Diagrama unifilar (.+)", lambda m: f"Single-line diagram {m[1]}"),
    (r"Cliente: (.+?)    Projeto/local: (.+)", lambda m: f"Client: {m[1]}    Project/site: {m[2]}"),
    (r"Projeto: (.+?)    Cliente: (.+)", lambda m: f"Project: {m[1]}    Client: {m[2]}"),
    (r"Cliente: (.+)", lambda m: f"Client: {m[1]}"),
    (r"Filtro ativo (.+)", lambda m: f"Active filter {m[1]}"),
    (r"Módulo (AHF|SVG) (.+?) (\d+(?:[.,]\d+)?) A em rack(?: \(reserva N\+(\d+)\))?",
     lambda m: f"{m[1]} module {m[2]} {m[3]} A rack type" + (f" (spare N+{m[4]})" if m[4] else "")),
    (r"Dados do módulo (.+?)(?: – (.+))?", lambda m: f"Module data {m[1]}" + (f" – {traduzir(m[2])}" if m[2] else "")),
    (r"(\d+) × (.+) – medidas do desenho do fabricante    FSEN v(\S+)",
     lambda m: f"{m[1]} × {m[2]} – dimensions from the manufacturer drawing    FSEN v{m[3]}"),
    (r'IHM (\d+)" do fabricante dos módulos \((.+?)\) – (.+?) \+ porta para BMS',
     lambda m: f'{m[1]}" HMI from the module manufacturer ({m[2]}) – {m[3]} + port for BMS'),
    (r"(.+?) – (.+?) \((.+)\)", None),   # 'grandeza – valor (critério)': cada parte pela tabela (ver abaixo)
]
_RXC = [(re.compile(r"^" + p + r"$", re.S), fn) for p, fn in _RX]


def _rx(s):
    for rx, fn in _RXC:
        m = rx.match(s)
        if not m:
            continue
        if fn is None:                                    # composição de três textos que já têm tradução própria
            d = _trad()
            if all(_chave(x) in d for x in m.groups()):
                return f"{traduzir(m[1])} – {traduzir(m[2])} ({traduzir(m[3])})"
            continue
        return fn(m)
    return None


# v1.49.9 – o pacote EN vai ao fabricante escolhido na plataforma: nenhum OUTRO fabricante de filtro ativo é citado nele.
FAB_ALVO = ""            # definido por doc_ativo.gerar (ped.fabricante); vazio = sem neutralização (senoidal, banco)
FABRICANTES_FILTRO = ["CoePower", "Sinexcel", "Schaffner", "Ecosine", "AccuSine", "Danfoss AAF", "VLT Active Filter", "Comsys",
                      "Merus", "Elspec", "Yingtong", "Aktif", "Mirus", "ABB PQF"]
_NEUTRO = [   # frases conhecidas → texto genérico (EN e PT que sobra sem tradução)
    (r"\(assumptions – Schaffner shows the same module loses (\d+) °C of margin inside the cabinet\)",
     r"(assumptions – published manufacturer data show a module can lose \1 °C of margin inside the cabinet)"),
    (r"Chinese manufacturers generally publish no rule: Sinexcel derates by IGBT temperature while running \(([^)]*)\); "
     r"CoePower publishes neither rule nor thresholds\.",
     r"Many rack-module manufacturers publish no derating rule; some reduce the current by IGBT temperature while running (for example \1). Please send us your rule and thresholds."),
    (r"Schaffner Ecosine Sync (?:and|e) Danfoss AAF007: (100 % (?:up to|até) 40 °C), −3 %/°C (?:up to|até) 50 °C \((?:manuals|manuais)\); "
     r"ABB −3[.,]5 %/°C; AccuSine −2 %/°C", r"active-filter manufacturers' manuals: \1, then −2 to −3.5 %/°C up to 50 °C"),
    (r"assumption \(Sinexcel states (\d+) °C\)", r"assumption (typical published IGBT limit \1 °C)"),
    (r"min\. 3 % AC reactor or DC choke on all loads \(AccuSine\); “AC coils” on diode loads \(Danfoss AAF\)",
     "min. 3 % AC reactor or DC choke on all loads; “AC coils” on diode-rectifier loads (active-filter manufacturers' manuals)"),
    (r"Schneider Electric, AccuSine PCSn Installation Manual PHA57270-03, p\. 14; AccuSine PCS\+ NHA41798-02, p\. 14\.",
     "Active-filter installation manuals (two market products) – minimum 3 % AC reactor or DC choke on the loads."),
    (r"Danfoss, VLT Active Filter AAF006 Operating Instructions MG90V302, p\. 4–5\.",
     "Active-filter operating instructions (market product) – AC coils on diode-rectifier loads."),
    (r"manual Sinexcel V4\.0 anexo VI / Schaffner \(canal traseiro livre\)",
     "rack-module manufacturers' manuals (rear channel kept free)"),
]


def neutro_en(s):
    """Tira do texto EN os fabricantes de filtro ativo que NÃO são o escolhido no projeto (FAB_ALVO)."""
    if not FAB_ALVO or not s or not isinstance(s, str):
        return s
    for rx, rp in _NEUTRO:
        s = re.sub(rx, rp, s)
    alvo = re.sub(r"\W", "", FAB_ALVO).lower()
    for f in FABRICANTES_FILTRO:
        if re.sub(r"\W", "", f).lower() != alvo and f.lower() in s.lower():
            s = re.sub(re.escape(f), "manufacturer", s, flags=re.I)
    return s


def traduzir(txt, lang="en"):
    if lang != "en" or not txt:
        return txt
    s = _traduzir(txt, lang)
    if FAB_ALVO and isinstance(s, str):
        n = neutro_en(s)
        if n != s:
            _SAIDAS.add(n)
        return n
    return s


def _traduzir(txt, lang="en"):
    """Texto dos cálculos (PT) → EN: 1º tradução revisada de dados/traducao_en.json (modelo com '#' no lugar dos números,
    números reinseridos na ordem); 2º glossário técnico (palavra inteira) – o que sobrar em português é listado."""
    if lang != "en" or not txt:
        return txt
    s = str(txt)
    if s in _SAIDAS:
        return s
    _TODOS.add(_chave(s))
    t = _trad().get(_chave(s))
    if t is not None:
        nums = iter(_NUM.findall(s))
        dec = lambda n_: n_.replace(",", ".") if re.fullmatch(r"[-+]?\d+,\d+", n_) else n_  # noqa: E731  vírgula decimal → ponto
        out = re.sub("#", lambda m_: dec(next(nums, "#")), t)
        out = re.sub(r"(\d{1,3}(?:\.\d{3})+)(?= BTU)", lambda m_: m_.group(1).replace(".", ","), out)
        _SAIDAS.add(out)
        return out
    r_ = _rx(s)
    if r_ is not None:
        _SAIDAS.add(r_)
        return r_
    if "\n" in s:                                     # carimbo de várias linhas: traduz linha a linha
        out = "\n".join(traduzir(x, lang) for x in s.split("\n"))
        _SAIDAS.add(out)
        return out
    tags = _TAG.findall(s)
    s = _TAG.sub("\x00", s)
    for pt, en in _GL:
        s = re.sub(r"(?<![\wÀ-ÿ])" + re.escape(pt) + r"(?![\wÀ-ÿ])", en, s)
    s = re.sub(r"(?<![\d.])(\d+),(\d+)(?![\d,])", r"\1.\2", s)            # vírgula decimal → ponto
    for tg in tags:
        s = s.replace("\x00", tg, 1)
    s = re.sub(r"(\d{1,3}(?:\.\d{3})+)(?= BTU)", lambda m_: m_.group(1).replace(".", ","), s)   # milhar PT → EN
    _SAIDAS.add(s)
    if re.search(r"[ãõçáéíóúâêôàÃÕÇÁÉÍÓÚÂÊÔ]", s):
        _FALTA.add(str(txt)[:140])
    return s


def nao_traduzidos():
    return sorted(_FALTA)


def todos_textos():
    return sorted(_TODOS)


def nome_carga(tipo, lang):
    if lang == "en":
        return traduzir(tipo, lang)
    try:
        from .ativo import ESPECTROS as CARGAS
        return CARGAS.get(tipo, {}).get("nome", tipo).split(" (")[0]
    except Exception:
        return tipo


def T(lang, pt, en):
    return en if lang == "en" else pt


# ------------------------------------------------------------------------------------------------ dados de campo
CONF = {"pt": "a confirmar", "en": "to be confirmed"}


def _v(lang, val, fmt="{}", unid=""):
    if val in (None, "", 0, 0.0, [], {}):
        return CONF[lang]
    try:
        out = fmt.format(val) + (f" {unid}" if unid else "")
    except (ValueError, TypeError):
        out = f"{val}{(' ' + unid) if unid else ''}"
    return traduzir(out, lang) if isinstance(val, str) else out


def campo(ped, res, pn, lang):
    """Tabelas do sistema elétrico do cliente: (seção, [(grandeza, valor, fonte)]). Valor sem fonte → 'a confirmar'."""
    u = dict(getattr(ped, "unifilar_cliente", {}) or {})
    fx = dict(u.get("fontes") or {})
    od = dict(getattr(ped, "origem_dados", {}) or {})
    tr = dict(u.get("trafo") or {})
    en = dict(u.get("entrada") or {})
    br = dict(u.get("barramento") or {})
    tc = dict(u.get("tc_principal") or {})
    me = dict(u.get("medidor") or {})
    rd = dict(u.get("rede") or {})
    F = lambda k, alt="": traduzir(fx.get(k) or od.get(k) or alt, lang) or CONF[lang]  # noqa: E731
    secs = []
    secs.append((T(lang, "Rede a montante", "Upstream network"), [
        (T(lang, "Tensão de fornecimento", "Supply voltage"), _v(lang, rd.get("v_kv"), "{:g}", "kV"), F("rede.v_kv")),
        (T(lang, "Potência de curto-circuito no primário", "Primary short-circuit power"),
         _v(lang, rd.get("scc_mva") or getattr(ped, "scc_rede_mva", 0), "{:g}", "MVA") if (rd.get("scc_mva") or ped.scc_rede_mva)
         else T(lang, "barramento infinito (premissa conservadora)", "infinite bus (conservative assumption)"), F("rede.scc_mva", F("scc_rede_mva"))),
    ]))
    secs.append((T(lang, "Transformador", "Transformer"), [
        (T(lang, "Identificação", "Tag"), _v(lang, tr.get("tag")), F("trafo.tag")),
        (T(lang, "Potência nominal", "Rated power"), _v(lang, tr.get("kva") or ped.trafo_kva, "{:g}", "kVA"), F("trafo.kva", F("trafo_kva"))),
        (T(lang, "Tensões", "Voltages"), _v(lang, tr.get("tensoes") or (f"{rd.get('v_kv', '?')} kV / {ped.tensao_v:g} V" if rd.get("v_kv") else "")),
         F("trafo.tensoes")),
        (T(lang, "Impedância", "Impedance"), _v(lang, tr.get("z_pct") or ped.trafo_z_pct, "{:g}", "%"), F("trafo.z_pct", F("trafo_z_pct"))),
        (T(lang, "Grupo de ligação", "Vector group"), _v(lang, tr.get("grupo")), F("trafo.grupo")),
        (T(lang, "Fabricante / resfriamento", "Manufacturer / cooling"), _v(lang, tr.get("fabricante")), F("trafo.fabricante")),
    ]))
    secs.append((T(lang, "Quadro geral (QGBT) – entrada e barramento", "Main LV switchboard (MDB) – incomer and busbar"), [
        (T(lang, "Disjuntor de entrada", "Incoming breaker"), _v(lang, en.get("descricao") or (f"{en['In_a']:g} A" if en.get("In_a") else "")), F("entrada")),
        (T(lang, "Capacidade de interrupção (Icu)", "Breaking capacity (Icu)"), _v(lang, en.get("Icu_ka"), "{:g}", "kA"), F("entrada.Icu_ka")),
        (T(lang, "Barramento", "Busbar"), _v(lang, br.get("descricao") or (f"{br['In_a']:g} A" if br.get("In_a") else "")), F("barramento")),
        (T(lang, "Sistema / aterramento", "System / earthing"), f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}" + (f" – {u['aterramento']}" if u.get("aterramento") else ""),
         F("aterramento", T(lang, "pedido", "order"))),
        (T(lang, "TC principal (medição da rede)", "Main CTs (network metering)"), _v(lang, tc.get("descricao") or tc.get("relacao")), F("tc_principal")),
        (T(lang, "Posição do TC principal", "Main CT location"), _v(lang, tc.get("posicao")), F("tc_principal.posicao")),
        (T(lang, "Multimedidor existente", "Existing power meter"), _v(lang, me.get("descricao")), F("medidor", F("painel"))),
        (T(lang, "Disjuntor reservado para o filtro", "Breaker reserved for the filter"), _v(lang, ped.disj_qgbt_a, "{:g}", "A"), F("disj_qgbt_a")),
        (T(lang, "Ponto de ligação do filtro", "Filter point of connection"), _v(lang, u.get("ponto_ligacao")), F("ponto_ligacao")),
    ]))
    alim = list(u.get("alimentadores") or [])
    if not alim and ped.cargas:
        for c in ped.cargas:
            alim.append(dict(tag="", descricao=f"{int(c.get('qtd', 1))} × {nome_carga(c.get('tipo', ''), lang)}", carga_kw=c.get("kw"),
                             fonte=od.get("cargas", "")))
    linhas = []
    for a in alim:
        linhas.append((_v(lang, (a.get("tag", "") + " " + traduzir(a.get("descricao", ""), lang)).strip()),
                       ", ".join(x for x in [f"{a['disj_a']:g} A" if a.get("disj_a") else "",
                                             f"{a['carga_kw']:g} kW" if a.get("carga_kw") else "",
                                             traduzir(a.get("tipo_carga", ""), lang)] if x) or CONF[lang],
                       traduzir(a.get("fonte") or od.get("cargas") or CONF[lang], lang)))
    secs.append((T(lang, "Alimentadores e cargas do QGBT", "MDB outgoing feeders and loads"), linhas))
    return secs


def pendencias_campo(secs, lang):
    out = []
    for tit, ls in secs:
        for g, v, f in ls:
            if CONF[lang] in str(v) or CONF[lang] in str(f):
                out.append(f"{tit}: {g}")
    return out


# ------------------------------------------------------------------------------------------------ unifilar do cliente
def grafico_espectro(ords, harm, resid, I1, hv, nec, arq, lang="pt"):
    """Corrente harmônica por ordem antes/depois (% de I1) com o limite IEEE 519 e, se houver, a tensão harmônica medida."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    hs = [h for h in ords if h > 1]
    antes = [100 * float(harm.get(h, harm.get(str(h), 0)) or 0) / I1 for h in hs]
    depois = [100 * float(resid.get(h, 0) or 0) / I1 for h in hs]
    from .ativo import _faixa, limites_ieee519
    fx_, _ = limites_ieee519(nec.get("isc_il", 0) or 0)
    lim = {h: fx_[_faixa(h)] * (0.25 if h % 2 == 0 else 1.0) for h in hs}      # IL = I1 (IEEE 519, como em necessidade())
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = range(len(hs))
    ax.bar([i - 0.2 for i in x], antes, 0.4, color="#c62828", label=T(lang, "corrente antes", "current before"))
    ax.bar([i + 0.2 for i in x], depois, 0.4, color="#1565c0", label=T(lang, "corrente depois (calculado)", "current after (calculated)"))
    if lim:
        ax.step(list(x), [float(lim.get(h, lim.get(str(h), 0)) or 0) for h in hs], where="mid", color="black", ls="--", lw=1,
                label=T(lang, "limite IEEE 519 (% IL)", "IEEE 519 limit (% IL)"))
    if hv:
        ax2 = ax.twinx()
        xv = [i for i, h in enumerate(hs) if h in hv]
        ax2.plot(xv, [float(hv[hs[i]]) for i in xv], "o", ms=8, color="#ef6c00", label=T(lang, "tensão medida (% U1)", "measured voltage (% U1)"))
        ax2.set_ylabel("% U1")
        ax2.legend(loc="upper center", fontsize=8)
    ax.set_xticks(list(x)); ax.set_xticklabels([str(h) for h in hs])
    ax.set_xlabel(T(lang, "ordem harmônica", "harmonic order")); ax.set_ylabel("% I1")
    ax.grid(axis="y", alpha=0.3); ax.legend(fontsize=8)
    fig.savefig(arq, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return arq


def unifilar_cliente(ped, res, pn, arq, lang="pt"):
    """Resumo do unifilar do cliente com o filtro: rede → trafo → disjuntor de entrada (TC principal, medidor) → barramento →
    alimentadores/cargas e o disjuntor reservado → painel do filtro (gabinetes, TC auxiliares). Rótulos com 'a confirmar'."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    u = dict(getattr(ped, "unifilar_cliente", {}) or {})
    tr, en, tc, me = (dict(u.get(k) or {}) for k in ("trafo", "entrada", "tc_principal", "medidor"))
    rd = dict(u.get("rede") or {})
    C = CONF[lang]
    import textwrap
    n_al = len(u.get("alimentadores") or []) or sum(int(c.get("qtd", 1)) for c in (ped.cargas or []))
    n_f = sum(1 for g in (pn.get("gabinetes") or []) if g.get("alimentador")) or 1
    W = max(165.0, 36 + 13 * n_al + 22 + 16 * n_f + 40)
    fig, ax = plt.subplots(figsize=(16.5 * W / 165, 11.0))
    ax.set_xlim(0, W); ax.set_ylim(0, 110); ax.axis("off")
    wr = lambda t, n=70: "\n".join(textwrap.wrap(str(t), n))  # noqa: E731
    k = dict(color="black", lw=1.4)
    # rede e trafo
    ax.text(20, 106, T(lang, "Rede", "Network") + f" {rd.get('v_kv', '?')} kV" + (f" – Scc {rd['scc_mva']:g} MVA" if rd.get("scc_mva") else ""),
            ha="center", fontsize=9)
    ax.plot([20, 20], [104, 97], **k)
    for yy in (94, 90):
        ax.add_patch(plt.Circle((20, yy), 3.2, fill=False, lw=1.4))
    ax.plot([20, 20], [86.8, 82], **k)
    ax.text(25, 92, f"{traduzir(tr.get('tag', 'TR'), lang)}  {_v(lang, tr.get('kva') or ped.trafo_kva, '{:g}', 'kVA')}\n"
                    f"{_v(lang, tr.get('tensoes'))}\nZ = {_v(lang, tr.get('z_pct') or ped.trafo_z_pct, '{:g}', '%')}"
                    f"   {_v(lang, tr.get('grupo'))}", fontsize=8.5, va="center")
    # disjuntor de entrada + TC + medidor
    ax.add_patch(plt.Rectangle((17.5, 74), 5, 7, fill=False, lw=1.4))
    ax.plot([17.5, 22.5], [74, 81], color="black", lw=1)
    ax.text(25, 78.5, T(lang, "Entrada ", "Incomer ") + _v(lang, en.get("descricao") or (f"{en['In_a']:g} A" if en.get("In_a") else "")),
            fontsize=8.5, va="center")
    ax.plot([20, 20], [74, 66], **k)
    ax.add_patch(plt.Circle((20, 69.5), 1.8, fill=False, lw=1.2, color="#1565c0"))
    ax.text(25, 69.5, T(lang, "TC principal ", "Main CT ") + _v(lang, tc.get("descricao") or tc.get("relacao")) +
            ("\n→ " + T(lang, "medidor ", "meter ") + traduzir(me["descricao"], lang) if me.get("descricao") else ""), fontsize=8.5, va="center", color="#1565c0")
    # barramento
    ax.plot([8, W - 6], [62, 62], color="black", lw=4)
    ax.text(24, 63.5, T(lang, "Barramento QGBT ", "MDB busbar ") + f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}" +
            (f" – {traduzir((u.get('barramento') or {}).get('descricao', ''), lang)}" if (u.get("barramento") or {}).get("descricao") else ""), fontsize=8.5)
    ax.plot([20, 20], [66, 62], **k)
    # alimentadores
    alim = list(u.get("alimentadores") or [])
    if not alim and ped.cargas:
        for c in ped.cargas:
            for q in range(int(c.get("qtd", 1))):
                alim.append(dict(tag=f"C{q + 1}", descricao=nome_carga(c.get("tipo", ""), lang), carga_kw=c.get("kw")))
    passo = 13.0
    xs = [36 + passo * i for i in range(len(alim))]
    for x, a in zip(xs, alim):
        ax.plot([x, x], [62, 55], **k)
        ax.add_patch(plt.Rectangle((x - 2.5, 48), 5, 7, fill=False, lw=1.2))
        reserva = str(a.get("descricao", "")).strip().lower().startswith(("reserva", "spare"))
        if reserva:
            ax.plot([x, x], [48, 44], **k)
            ax.text(x, 42.5, "×", ha="center", va="top", fontsize=10)
            y0 = 38
        else:
            ax.plot([x, x], [48, 30], **k)
            if a.get("carga_kw") and "inversor" in str(a.get("tipo_carga", "")) + str(a.get("descricao", "")).lower():
                ax.add_patch(plt.Circle((x, 27), 3, fill=False, lw=1.2))
                ax.text(x, 27, "M", ha="center", va="center", fontsize=9)
            else:
                ax.add_patch(plt.Rectangle((x - 3, 24), 6, 6, fill=False, lw=1.2))
            y0 = 22.5
        ax.text(x, y0, f"{a.get('tag', '')}\n" + "\n".join(textwrap.wrap(traduzir(a.get('descricao', ''), lang), 15)[:4])
                + (f"\n{a['carga_kw']:g} kW" if a.get("carga_kw") else "") + (f"\n{a['disj_a']:g} A" if a.get("disj_a") else ""),
                ha="center", va="top", fontsize=7.2)
    # filtro
    xf = max(xs + [36]) + 22
    gabs = (pn.get("gabinetes") or [])
    n_alim = sum(1 for g in gabs if g.get("alimentador")) or 1
    esc = res.get("escolha") or {}
    for j in range(n_alim):
        x = xf + 16 * j
        ax.plot([x, x], [62, 55], color="#c62828", lw=1.6)
        ax.add_patch(plt.Rectangle((x - 2.5, 48), 5, 7, fill=False, lw=1.4, ec="#c62828"))
        ax.plot([x, x], [48, 38], color="#c62828", lw=1.6)
        if (pn.get("tc") or {}).get("auxiliar"):
            ax.add_patch(plt.Circle((x, 44), 1.6, fill=False, lw=1.1, color="#1565c0"))
        ax.add_patch(plt.Rectangle((x - 6, 22), 12, 16, fc="#fdecea", ec="#c62828", lw=1.4))
        ax.text(x, 30, f"AHF\n{T(lang, 'gabinete', 'cabinet')} {j + 1}", ha="center", va="center", fontsize=8, color="#c62828")
    ax.text(xf - 4, 18, T(lang, "FILTRO ATIVO (este projeto)", "ACTIVE FILTER (this project)") +
            f"\n{esc.get('n', '?')} × {(esc.get('modulo') or {}).get('modelo', '')} = {esc.get('I_total', 0):.0f} A" +
            f"\n{T(lang, 'disjuntor reservado', 'reserved breaker')}: {_v(lang, ped.disj_qgbt_a, '{:g}', 'A')}"
            "\n" + wr(f"{T(lang, 'ponto de ligação', 'point of connection')}: {_v(lang, u.get('ponto_ligacao'))}", 60),
            fontsize=8, color="#c62828", va="top")
    ax.text(3, 4, T(lang, "Resumo do unifilar do cliente para o projeto do filtro – valores com fonte na seção 4; 'a confirmar' = ponto de espera.",
                    "Summary of the client single-line diagram for the filter design – values with source in section 4; "
                    "'to be confirmed' = hold point."), fontsize=8, style="italic")
    fig.savefig(arq, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return arq


# ------------------------------------------------------------------------------------------------ documento
NORMAS = [
    ("IEEE 519-2022", "Harmonic control in electric power systems – current (TDD) and voltage (THD) limits at the PCC",
     "Controle de harmônicas – limites de corrente (TDD) e de tensão (THD) no PAC"),
    ("IEC 61000-2-4 / 61000-3-6 / 61000-3-12", "EMC – compatibility levels, emission limits and summation of harmonics",
     "EMC – níveis de compatibilidade, limites de emissão e soma de harmônicas"),
    ("IEC 61000-4-7 / 61000-4-30", "Harmonic measurement methods and power-quality measurement (class A)",
     "Métodos de medição de harmônicas e de qualidade de energia (classe A)"),
    ("IEC 61439-1/-2 (NBR IEC 61439)", "LV switchgear assemblies – design verification, temperature rise, short circuit",
     "Conjuntos de manobra BT – verificação de projeto, elevação de temperatura, curto-circuito"),
    ("IEC 60909-0", "Short-circuit currents in three-phase AC systems", "Correntes de curto-circuito em sistemas trifásicos"),
    ("IEC 60947-1/-2", "LV switchgear – circuit-breakers (Icu, Ics, Icm)", "Disjuntores BT (Icu, Ics, Icm)"),
    ("IEC 60364-5-52 / NBR 5410", "Selection of wiring systems – current-carrying capacity, derating, voltage drop",
     "Seleção de linhas – capacidade de condução, fatores de correção, queda de tensão"),
    ("IEC 60287-1-1", "Cable current rating – AC resistance, skin effect at harmonic frequencies",
     "Capacidade de cabos – resistência CA e efeito pelicular nas harmônicas"),
    ("IEC 61869-2", "Instrument transformers – current transformers (accuracy class, burden)", "TC – classe de exatidão e carga"),
    ("IEC 62477-1 / IEC 61000-6-2/-4", "Power electronic converters safety; EMC immunity/emission (module manufacturer)",
     "Segurança de conversores; EMC imunidade/emissão (fabricante dos módulos)"),
    ("IEC/TR 60890 · IEC 60529", "Temperature-rise calculation of assemblies · degrees of protection (IP)",
     "Cálculo de elevação de temperatura de conjuntos · graus de proteção (IP)"),
    ("VDE 0660-600 · NR-10", "German adoption of IEC 61439 · Brazilian electrical safety regulation",
     "Adoção alemã da IEC 61439 · norma regulamentadora brasileira de segurança em eletricidade"),
    ("UL 508A / NEC (USA only)", "NOT covered by this design – a UL/NEC version requires a separate review",
     "NÃO coberto por este projeto – versão UL/NEC exige revisão própria"),
]


def gerar(ped, res, pn, pasta, cod, arqs, versao, lang="en", log=print, desenhos=None):
    """Gera o documento mestre (PDF) no idioma pedido e anexa os desenhos (EN: desenhos_en(), gerados aqui se não vierem
    prontos em 'desenhos'). Devolve o caminho."""
    from pypdf import PdfReader, PdfWriter
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)
    from . import ativo_eletrico as AE
    L = lang
    if L == "en":
        if desenhos is None:
            desenhos = desenhos_en(ped, res, pn, pasta, cod, versao, log)
        arqs = {**arqs, **{k: v for k, v in desenhos.items() if v}}
    calc = res.get("eletrico") or AE.calcular(ped, res, pn)
    esc = res.get("escolha") or {}
    nec = res.get("necessidade") or {}
    cg = res.get("carga") or {}
    rd = res.get("rede") or {}
    term = pn.get("termica") or {}
    tcd = pn.get("tc") or {}
    try:
        from . import painel3d_ativo as P3A
        m3d = P3A.modelo(ped, res, pn)
    except Exception:
        m3d = dict(verificacoes=[], faltam=[])
    nome = (f"Master_Design_Document_{cod}_EN.pdf" if L == "en" else f"Documento_Mestre_{cod}_PT.pdf")
    saida = os.path.join(pasta, nome)
    corpo = saida + ".corpo.pdf"
    ss = getSampleStyleSheet()
    sN = ParagraphStyle("n", parent=ss["Normal"], fontName="Helvetica", fontSize=8.6, leading=11)
    sS = ParagraphStyle("s", parent=sN, fontSize=7.4, leading=9)
    sH1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=13, spaceBefore=6, spaceAfter=5,
                         textColor=colors.HexColor("#c8641e"))
    sH2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=10, spaceBefore=5, spaceAfter=3)
    P = lambda t, st=sN: Paragraph(str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), st)  # noqa: E731
    cor_st = {"OK": "#2e7d32", "APROVADO": "#2e7d32", "APPROVED": "#2e7d32", "ATENÇÃO": "#ef6c00", "ATTENTION": "#ef6c00",
              "REPROVADO": "#c62828", "REJECTED": "#c62828"}

    def tab(cab, linhas, larg, st_col=None, rep=1):
        dados = [[P(c, sS) for c in cab]] + [[P(c, sS) for c in ln] for ln in linhas]
        t = Table(dados, colWidths=[w * mm for w in larg], repeatRows=rep)
        estilo = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9e9e9e")),
                  ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eceff1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                  ("LEFTPADDING", (0, 0), (-1, -1), 2.5), ("RIGHTPADDING", (0, 0), (-1, -1), 2.5)]
        if st_col is not None:
            for i, ln in enumerate(linhas, 1):
                for k_, c_ in cor_st.items():
                    if k_ in str(ln[st_col]).upper():
                        estilo.append(("TEXTCOLOR", (st_col, i), (st_col, i), colors.HexColor(c_)))
                        break
        t.setStyle(TableStyle(estilo))
        return t

    hoje = _dt.date.today()
    tit_doc = T(L, "DOCUMENTO MESTRE DO PROJETO – FILTRO ATIVO", "MASTER DESIGN DOCUMENT – ACTIVE FILTER")
    tipo = "SVG" if ped.tipo == "svg" else "AHF"
    hp = []                                                          # pontos de espera (hold points)
    st = []
    # ---------------- capa
    try:
        from .marca import LOGO
        st.append(Image(LOGO, width=60 * mm, height=20 * mm, kind="proportional"))
    except Exception:
        pass
    st += [Spacer(1, 14 * mm), Paragraph(f"<b>{tit_doc}</b>", ParagraphStyle("c", parent=sH1, fontSize=18)),
           Paragraph(f"<b>{tipo} {esc.get('I_total', 0):.0f} A – {ped.tensao_v:g} V {ped.freq_hz:g} Hz – "
                     f"{esc.get('n', '?')} × {ped.fabricante} {(esc.get('modulo') or {}).get('modelo', '')}</b>",
                     ParagraphStyle("c2", parent=sH2, fontSize=12)), Spacer(1, 6 * mm)]
    capa = [[T(L, "Cliente", "Client"), ped.cliente or "–"], [T(L, "Projeto / local", "Project / site"), ped.projeto or "–"],
            [T(L, "Documento nº", "Document no."), f"MDD-{cod}"], [T(L, "Revisão", "Revision"), f"0 – {hoje:%Y-%m-%d}"],
            [T(L, "Idioma", "Language"), T(L, "Português (versão de referência no Brasil; a versão em inglês tem o mesmo conteúdo)",
                                             "English (master for manufacturers abroad; the Portuguese version has the same content)")],
            [T(L, "Gerado por", "Generated by"), f"Plataforma FSEN v{versao} – Electric Service / Electric Consultoria"],
            [T(L, "Status", "Status"), T(L, "PARA APROVAÇÃO – fabricar só depois de fechar os pontos de espera (seção 13)",
                                          "FOR APPROVAL – manufacture only after the hold points (section 13) are closed")]]
    st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description")], capa, [45, 125]))
    st.append(Spacer(1, 6 * mm))
    st.append(tab([T(L, "Rev.", "Rev."), T(L, "Data", "Date"), T(L, "Descrição", "Description"), T(L, "Elaborado", "Prepared"),
                   T(L, "Verificado", "Checked"), T(L, "Aprovado", "Approved")],
                  [["0", f"{hoje:%Y-%m-%d}", T(L, "Emissão para análise do fabricante e da montadora", "Issued for manufacturer and assembler review"),
                    "Electric", "", ""]], [12, 22, 70, 22, 22, 22]))
    st.append(Spacer(1, 6 * mm))
    st.append(P(T(L, "Este é o documento mestre do filtro: fabricante dos módulos, montadora local e cliente usam ESTE documento como "
                     "referência. Em caso de divergência com qualquer outro documento, vale este, depois de esclarecida a divergência por escrito. "
                     "Nada aqui foi assumido sem fonte: o que falta aparece como 'a confirmar' e está listado na seção 13.",
                  "This is the master document of the filter: the module manufacturer, the local assembler and the client use THIS document as "
                  "the reference. If any other document conflicts with it, this one prevails once the conflict is clarified in writing. "
                  "Nothing here was assumed without a source: missing data appears as 'to be confirmed' and is listed in section 13.")))
    st.append(PageBreak())
    # ---------------- 1 escopo
    st.append(P(T(L, "1. Escopo e responsabilidades", "1. Scope and responsibilities"), sH1))
    escopo = [[T(L, "Electric (engenharia)", "Electric (engineering)"),
               T(L, "Dados de campo, dimensionamento, cálculos, esquemas, projeto do painel, especificação, comissionamento.",
                 "Field data, sizing, calculations, schematics, panel design, specification, commissioning.")],
              [T(L, "Fabricante dos módulos", "Module manufacturer") + f" ({ped.fabricante})",
               T(L, "Confirmar a seleção dos módulos (seção 6), o laço de TC, endereços, ventilação e parâmetros; fornecer módulos, IHM e software.",
                 "Confirm the module selection (section 6), CT loop, addressing, ventilation and parameters; supply modules, HMI and software.")],
              [T(L, "Montadora local (Brasil)", "Local assembler (Brazil)"),
               T(L, "Fabricar o gabinete e montar o rack conforme seções 9–12 e anexos; ensaios de rotina IEC 61439 (FAT).",
                 "Build the enclosure and the rack per sections 9–12 and annexes; IEC 61439 routine tests (FAT).")],
              [T(L, "Cliente", "Client"),
               T(L, "Confirmar os dados do sistema elétrico (seções 4–5), disponibilizar o disjuntor/ponto de ligação, sala e infraestrutura.",
                 "Confirm the electrical system data (sections 4–5), provide the breaker/point of connection, room and infrastructure.")]]
    st.append(tab([T(L, "Parte", "Party"), T(L, "Responsabilidade", "Responsibility")], escopo, [45, 125]))
    # ---------------- 2 normas
    st.append(P(T(L, "2. Normas aplicáveis (a mais exigente prevalece)", "2. Applicable standards (the most stringent prevails)"), sH1))
    st.append(tab([T(L, "Norma", "Standard"), T(L, "Aplicação", "Application")],
                  [[n, en if L == "en" else pt] for n, en, pt in NORMAS], [50, 120]))
    st.append(P(T(L, "Também valem o manual de instalação e o desenho dimensional do fabricante dos módulos; quando o manual for mais exigente que a norma, vale o manual.",
                  "The installation manual and dimensional drawings of the module manufacturer also apply; where the manual is more stringent than the standard, the manual prevails."), sS))
    # ---------------- 3 local
    st.append(P(T(L, "3. Condições do local e da instalação", "3. Site and installation conditions"), sH1))
    loc = [[T(L, "Temperatura de projeto do ar (entrada dos módulos)", "Design air temperature (module inlet)"), f"{ped.amb_c:g} °C"],
           [T(L, "Temperatura externa máxima", "Maximum outdoor temperature"), f"{ped.temp_externa_max_c:g} °C"],
           [T(L, "Altitude", "Altitude"), f"{ped.altitude_m:g} m"],
           [T(L, "Sala", "Room"), traduzir({"climatizada": "sala climatizada", "ventilada": "sala ventilada"}.get(ped.sala, ped.sala), L)
            + (T(L, " – ar-condicionado N+1", " – air conditioning N+1") if getattr(ped, "ac_redundante", False) else "")],
           [T(L, "Poeira / condensação", "Dust / condensation"), f"{traduzir(ped.poeira, L)} / " + (T(L, "sim", "yes") if ped.umidade_condensacao else T(L, "não", "no"))],
           [T(L, "Grau de proteção do painel", "Panel degree of protection"), traduzir(pn.get("ip", "IP20/21"), L)],
           [T(L, "Entrada de cabos", "Cable entry"), T(L, "por baixo", "bottom") if ped.entrada_cabos == "baixo" else T(L, "por cima", "top")],
           [T(L, "Afastamentos mínimos", "Minimum clearances"), T(L, "frente ≥ 1000 mm, trás ≥ 800 mm, acima ≥ 500 mm (ar e retirada de módulo)",
                                                                   "front ≥ 1000 mm, rear ≥ 800 mm, above ≥ 500 mm (air and module removal)")]]
    st.append(tab([T(L, "Grandeza", "Parameter"), T(L, "Valor", "Value")], loc, [80, 90]))
    req = dict(getattr(ped, "requisitos_cliente", {}) or {})
    if req:
        st.append(P(T(L, "Requisitos do cliente (especificação / RFQ)", "Client requirements (specification / RFQ)"), sH2))
        lr = []
        for k_, v_ in req.items():
            val, fon = (v_[0], v_[1] if len(v_) > 1 else "") if isinstance(v_, (list, tuple)) else (v_, "")
            lr.append([traduzir(k_, L), traduzir(val, L), traduzir(fon, L) or CONF[L]])
        st.append(tab([T(L, "Requisito", "Requirement"), T(L, "Valor", "Value"), T(L, "Fonte", "Source")], lr, [45, 75, 50]))
    # ---------------- 4 sistema do cliente
    st.append(PageBreak())
    st.append(P(T(L, "4. Sistema elétrico do cliente – resumo do unifilar", "4. Client electrical system – single-line summary"), sH1))
    os.makedirs(os.path.join(pasta, "01_Engenharia"), exist_ok=True)
    png = os.path.join(pasta, "01_Engenharia", f"Unifilar_cliente_{L.upper()}.png")
    try:
        unifilar_cliente(ped, res, pn, png, L)
        st.append(Image(png, width=175 * mm, height=117 * mm, kind="proportional"))
    except Exception as ex:
        st.append(P(f"(diagram not generated: {type(ex).__name__}: {ex})", sS))
    secs = campo(ped, res, pn, L)
    for tit, ls in secs:
        st.append(P(tit, sH2))
        st.append(tab([T(L, "Grandeza", "Parameter"), T(L, "Valor", "Value"), T(L, "Fonte", "Source")],
                      [list(x) for x in ls] or [[CONF[L], CONF[L], CONF[L]]], [55, 55, 60]))
    hp += [T(L, "Dado de campo: ", "Field data: ") + x for x in pendencias_campo(secs, L)]
    obs = list((getattr(ped, "unifilar_cliente", {}) or {}).get("pendencias") or [])
    if obs:
        st.append(P(T(L, "Divergências e lacunas nos documentos de campo", "Discrepancies and gaps in the field documents"), sH2))
        for k_, o_ in enumerate(obs, 1):
            st.append(P(f"{k_}. {traduzir(o_, L)}"))
            hp.append(T(L, "Campo: ", "Field: ") + traduzir(o_, L))
    st.append(P(T(L, f"Corrente de curto-circuito no barramento (IEC 60909, trafo + rede): Ik3 = {rd.get('Isc_a', 0) / 1000:.1f} kA; "
                     f"Isc/IL = {nec.get('isc_il', 0):.0f}.",
                  f"Short-circuit current at the busbar (IEC 60909, transformer + network): Ik3 = {rd.get('Isc_a', 0) / 1000:.1f} kA; "
                  f"Isc/IL = {nec.get('isc_il', 0):.0f}."), sN))
    # ---------------- 5 medições
    st.append(PageBreak())
    st.append(P(T(L, "5. Medições de campo", "5. Field measurements"), sH1))
    from .ativo_medicao import usa_medicao
    um = usa_medicao(ped)                          # v1.48.2: 'Dados de placa' → medição descartada, não entra no projeto
    if not um:
        st.append(P(T(L, "A medição de campo NÃO foi usada neste projeto: a base da carga são os dados de placa (lista de cargas e "
                         "tipo de conversor). Motivo: ", "The field measurement was NOT used in this design: the load basis is the "
                         "nameplate data (load list and converter type). Reason: ")
                    + traduzir((ped.origem_dados or {}).get("base_carga", ""), L), sN))
        hp.append(T(L, "Medição: nova medição classe A (IEC 61000-4-30) com todas as cargas em operação antes de fabricar",
                    "Measurement: new class A measurement (IEC 61000-4-30) with all loads running before manufacturing"))
    med = [[T(L, "Ponto de medição", "Measurement point"), _v(L, getattr(ped, "med_ponto", ""))],
           [T(L, "Período", "Period"), _v(L, getattr(ped, "med_periodo", ""))],
           [T(L, "Estatística das tabelas", "Statistic of the tables"), _v(L, getattr(ped, "med_estatistica", ""))],
           [T(L, "Tensão de linha média", "Average line voltage"), _v(L, ped.med_v_linha_v, "{:.1f}", "V")],
           [T(L, "Corrente por fase (maior carga)", "Phase currents (highest load)"),
            " / ".join(f"{x:.0f}" for x in ped.med_i_fases_a) + " A" if ped.med_i_fases_a else CONF[L]],
           [T(L, "FP verdadeiro", "True power factor"), _v(L, ped.med_fp_real, "{:.3f}")],
           [T(L, "FP de deslocamento (cos φ)", "Displacement power factor (cos φ)"), f"{ped.fp_atual:.3f}"],
           [T(L, "THDi medido", "Measured THDi"), _v(L, ped.med_thdi_pct, "{:.1f}", "%")],
           [T(L, "THDv medido", "Measured THDv"), _v(L, ped.med_thdv_pct, "{:.2f}", "%")],
           [T(L, "Cargas ligadas na medição / total", "Loads running during measurement / total"),
            f"{ped.med_cargas_ligadas} / {ped.med_cargas_total}" if ped.med_cargas_total else CONF[L]],
           [T(L, "Multimedidor do painel (V / I / P)", "Panel meter (V / I / P)"),
            f"{ped.painel_v_linha_v:.1f} V / {ped.painel_i_a:.0f} A / {ped.painel_p_kw:.0f} kW" if ped.painel_i_a else CONF[L]]]
    if um:
        st.append(tab([T(L, "Grandeza", "Parameter"), T(L, "Valor", "Value")], med, [80, 90]))
    for x in ("med_ponto", "med_periodo", "med_estatistica"):
        if um and not getattr(ped, x, ""):
            hp.append(T(L, "Medição: ", "Measurement: ") + {"med_ponto": T(L, "ponto de medição", "measurement point"),
                                                           "med_periodo": T(L, "período", "period"),
                                                           "med_estatistica": T(L, "estatística (máx./P95/média)", "statistic (max/P95/average)")}[x])
    conf_m = (res.get("medicao") or {})
    if um and conf_m.get("itens"):
        st.append(P(T(L, "Conferência da medição (consistência física)", "Measurement cross-check (physical consistency)"), sH2))
        st.append(tab([T(L, "Item", "Item"), T(L, "Valor", "Value"), T(L, "Resultado", "Result")],
                      [[traduzir(i.get("item", ""), L), traduzir(i.get("valor", ""), L), traduzir(i.get("resultado", ""), L)]
                       for i in conf_m["itens"]], [70, 70, 30], st_col=2))
    st.append(P(T(L, "Espectro de corrente usado no projeto (por ordem)", "Current spectrum used for the design (per order)"), sH2))
    I1 = cg.get("I1") or 1
    harm_proj = cg.get("harm") or {}
    harm_med = (getattr(ped, "harm_a_medido", {}) or {}) if um else {}
    hv = (getattr(ped, "harm_v_pct", {}) or {}) if um else {}
    harm_inf = (ped.harm_a or {}) if um else {}
    ords = sorted(set(int(h) for h in list(harm_proj) + list(harm_inf) + list(hv)))
    comp = nec.get("comp") or {}
    resid = nec.get("harm_res") or {}
    lin = []
    for h in ords:
        Ih = float(harm_proj.get(h, harm_proj.get(str(h), 0)) or 0)
        lin.append([str(h), f"{float(harm_inf.get(h, 0) or 0):.0f}" if harm_inf.get(h) else "–",
                    f"{float(harm_med.get(h, 0)):.0f}" if harm_med.get(h) else "–",
                    f"{Ih:.0f}", f"{100 * Ih / I1:.1f}", f"{float(comp.get(h, 0) or 0):.0f}", f"{float(resid.get(h, 0) or 0):.0f}",
                    f"{float(hv[h]):.2f}" if h in hv else "–"])
    st.append(tab(["h", T(L, "Informado (A)", "Input (A)"), T(L, "Medido orig. (A)", "Measured orig. (A)"),
                   T(L, "Projeto (A)", "Design (A)"), "% I1", T(L, "Compensado (A)", "Compensated (A)"),
                   T(L, "Residual (A)", "Residual (A)"), T(L, "Tensão (% U1)", "Voltage (% U1)")], lin, [12, 22, 24, 22, 16, 26, 24, 24]))
    st.append(P(T(L, f"I1 (fundamental de projeto) = {I1:.0f} A; THDi de projeto = {cg.get('thdi', 0):.1f} %. Base da carga: "
                     f"{traduzir(ped.base_carga, L)} – {traduzir((ped.origem_dados or {}).get('base_carga', ''), L)}",
                  f"I1 (design fundamental) = {I1:.0f} A; design THDi = {cg.get('thdi', 0):.1f} %. Load basis: "
                  f"{traduzir(ped.base_carga, L)} – {traduzir((ped.origem_dados or {}).get('base_carga', ''), L)}"), sS))
    if not hv:
        hp.append(T(L, "Medição: tensões harmônicas por ordem (% U1) no ponto de ligação", "Measurement: harmonic voltages per order (% U1) at the point of connection"))
    esp = os.path.join(pasta, "01_Engenharia", f"Espectro_documento_mestre_{L.upper()}.png")
    try:
        grafico_espectro(ords, harm_proj, resid, I1, hv, nec, esp, L)
        st.append(Image(esp, width=170 * mm, height=78 * mm, kind="proportional"))
    except Exception as ex:
        st.append(P(f"(chart not generated: {type(ex).__name__}: {ex})", sS))
    # ---------------- 6 folha de dados para o fabricante
    st.append(PageBreak())
    st.append(P(T(L, "6. Folha de dados para o fabricante dos módulos (confirmar a seleção)",
                  "6. Data sheet for the module manufacturer (please confirm the selection)"), sH1))
    mod = esc.get("modulo") or {}
    fd = [[T(L, "Sistema", "System"), f"{ped.tensao_v:g} V ±10 %, {ped.freq_hz:g} Hz, {ped.fios}"],
          [T(L, "Transformador / Ik3 no barramento", "Transformer / Ik3 at busbar"), f"{ped.trafo_kva:g} kVA, Z {ped.trafo_z_pct:g} % / {rd.get('Isc_a', 0) / 1000:.1f} kA"],
          [T(L, "Cargas", "Loads"), "; ".join(f"{int(c.get('qtd', 1))} × {c.get('kw', 0):g} kW {nome_carga(c.get('tipo', ''), L)}" for c in ped.cargas) or CONF[L]],
          [T(L, "Corrente fundamental de projeto", "Design fundamental current"), f"{I1:.0f} A"],
          [T(L, "Espectro de corrente (A)", "Current spectrum (A)"), ", ".join(f"h{h}: {float(harm_proj[h]):.0f}" for h in sorted(harm_proj, key=int))],
          [T(L, "Funções", "Functions"), T(L, "harmônicas", "harmonics") + (T(L, " + reativo", " + reactive") if ped.corrigir_fp else "")
           + (T(L, " + desequilíbrio", " + unbalance") if ped.compensar_deseq else "")],
          [T(L, "Meta", "Target"), f"TDD ≤ {nec.get('tdd_lim', 0):g} % (IEEE 519, Isc/IL {nec.get('isc_il', 0):.0f})"
           + (f"; THDi ≤ {ped.thdi_alvo_pct:g} %" if ped.thdi_alvo_pct else "") + (f"; PF ≥ {ped.fp_alvo:g}" if ped.corrigir_fp else "")],
          [T(L, "Corrente de compensação requerida", "Required compensation current"),
           f"{nec.get('I_req', 0):.0f} A × {T(L, 'margem', 'margin')} {ped.margem:g} = {nec.get('I_proj', 0):.0f} A"],
          [T(L, "Seleção proposta", "Proposed selection"), f"{esc.get('n', 0)} × {mod.get('modelo', '')} ({esc.get('n_necessario', 0)} + "
           f"{esc.get('n_reserva', 0)} {T(L, 'reserva', 'spare')}) = {esc.get('I_total', 0):.0f} A, {esc.get('n_sistemas', 1)} "
           + T(L, "sistema(s)", "system(s)")],
          [T(L, "Posição dos TC", "CT position"), traduzir(tcd.get("local", ""), L)],
          [T(L, "TC principal / auxiliares", "Main / auxiliary CTs"), f"{tcd.get('qtd', 3)} × {tcd.get('relacao', '')} cl. {tcd.get('classe', '')}"
           + (f" + {tcd.get('qtd_aux')} × {tcd.get('relacao_aux')}" if tcd.get("auxiliar") else "")],
          [T(L, "Condições", "Conditions"), f"{ped.amb_c:g} °C, {ped.altitude_m:g} m, " + traduzir(pn.get("ip", ""), L)],
          [T(L, "Montagem", "Mounting"), T(L, "módulos em rack, gabinete autoportante (montadora local), ar frente → trás",
                                            "rack modules, free-standing enclosure (local assembler), front → rear airflow")]]
    st.append(tab([T(L, "Dado", "Data"), T(L, "Valor", "Value")], fd, [60, 110]))
    perg = [T(L, "Confirmar que a seleção atende o espectro e a meta acima, com a temperatura e a altitude do local.",
              "Confirm the selection meets the spectrum and target above at the site temperature and altitude."),
            T(L, f"Confirmar se os {esc.get('n', 0)} módulos podem operar num único laço de TC ou em {esc.get('n_sistemas', 1)} sistemas; coeficiente de compensação e endereços.",
              f"Confirm whether the {esc.get('n', 0)} modules can run on a single CT loop or as {esc.get('n_sistemas', 1)} systems; compensation coefficient and addressing."),
            (T(L, "Confirmar o esquema dos TC auxiliares (relação, oposição de polaridade) e a carga máxima em VA da entrada de TC do módulo.",
               "Confirm the auxiliary CT scheme (ratio, opposite polarity) and the maximum VA burden of the module CT input.")
             if tcd.get("auxiliar") else      # v1.49.7 (auditoria E1): sem TC auxiliar – um jogo de TC passando por todos os módulos
             T(L, "Confirmar o laço único de TC passando por todos os módulos (" + traduzir(tcd.get("posicao_txt", ""), L)
               + ") e a carga máxima em VA do laço.",
               "Confirm the single CT loop through all modules (" + traduzir(tcd.get("posicao_txt", ""), "en")
               + ") and the maximum VA burden of the loop.")),
            (T(L, "Informar vazão de ar, perdas e peso reais do módulo; fusível interno do módulo (corrente, tipo, I²t) e aceite de UM "
                  "disjuntor geral por gabinete sem disjuntor por módulo; seção de cabo.",
               "State actual module airflow, losses and weight; internal fuse of the module (rating, type, I²t) and acceptance of ONE "
               "main breaker per cabinet with no breaker per module; cable size.")
             if not (pn.get("protecao") or {}).get("por_modulo", True) else
             T(L, "Informar vazão de ar, perdas e peso reais do módulo; recomendação de disjuntor/fusível por módulo e seção de cabo.",
               "State actual module airflow, losses and weight; recommended breaker/fuse per module and cable size.")),
            T(L, "Informar a posição dos bornes de sinal do módulo e o torque dos bornes de força.",
              "State the position of the module signal terminals and the torque of the power terminals.")]
    st.append(P(T(L, "Perguntas ao fabricante", "Questions to the manufacturer"), sH2))
    for k_, q in enumerate(perg, 1):
        st.append(P(f"{k_}. {q}"))
        hp.append(T(L, "Fabricante: ", "Manufacturer: ") + q)
    # ---------------- 7 base de projeto
    st.append(PageBreak())
    st.append(P(T(L, "7. Base de projeto e dimensionamento", "7. Design basis and sizing"), sH1))
    st.append(P(T(L, f"Corrente de compensação I = √(I_harm² + I_q² + I_deseq²) = √({nec.get('I_harm', 0):.0f}² + {nec.get('I_q', 0):.0f}² + "
                     f"{nec.get('I_d', 0):.0f}²) = {nec.get('I_req', 0):.0f} A; × margem {ped.margem:g} = {nec.get('I_proj', 0):.0f} A. "
                     f"TDD antes {nec.get('tdd_antes', 0):.1f} % → depois {nec.get('tdd_depois', 0):.1f} % (limite {nec.get('tdd_lim', 0):g} %).",
                  f"Compensation current I = √(I_harm² + I_q² + I_unbal²) = √({nec.get('I_harm', 0):.0f}² + {nec.get('I_q', 0):.0f}² + "
                  f"{nec.get('I_d', 0):.0f}²) = {nec.get('I_req', 0):.0f} A; × margin {ped.margem:g} = {nec.get('I_proj', 0):.0f} A. "
                  f"TDD before {nec.get('tdd_antes', 0):.1f} % → after {nec.get('tdd_depois', 0):.1f} % (limit {nec.get('tdd_lim', 0):g} %).")))
    confs = res.get("conferencias") or []
    st.append(tab([T(L, "Verificação", "Check"), T(L, "Valor", "Value"), T(L, "Limite", "Limit"), T(L, "Resultado", "Result"),
                   T(L, "Referência", "Reference")],
                  [[traduzir(c_.get("item", ""), L), traduzir(c_.get("valor", ""), L), traduzir(c_.get("limite", ""), L),
                    traduzir(c_.get("resultado", ""), L), traduzir(c_.get("ref", ""), L)] for c_ in confs], [34, 34, 34, 18, 50], st_col=3))
    for c_ in confs:
        if str(c_.get("resultado", "")).upper() not in ("OK", "APROVADO"):
            hp.append(T(L, "Verificação: ", "Check: ") + traduzir(f"{c_.get('item')} – {c_.get('valor')} ({c_.get('ref', '')})", L))
    # ---------------- 8 cálculo elétrico
    st.append(PageBreak())
    st.append(P(T(L, "8. Memória de cálculo elétrica", "8. Electrical design calculations"), sH1))
    grupos = {}
    for it in calc.get("itens", []):
        grupos.setdefault(it["grupo"], []).append(it)
    for g, its in grupos.items():
        st.append(KeepTogether([P(traduzir(g, L), sH2),
                                tab([T(L, "Grandeza", "Quantity"), T(L, "Valor", "Value"), T(L, "Critério", "Criterion"),
                                     T(L, "Norma", "Standard"), T(L, "Status", "Status")],
                                    [[traduzir(i["grandeza"], L), traduzir(i["valor"], L), traduzir(i["criterio"], L),
                                      traduzir(i["norma"], L), traduzir(i["status"], L)] for i in its], [34, 30, 52, 38, 16], st_col=4)]))
        for i in its:
            if str(i["status"]).upper() not in ("OK", "APROVADO"):
                hp.append(T(L, "Cálculo: ", "Calculation: ") + traduzir(f"{i['grandeza']} – {i['valor']} ({i['criterio']})", L))
    # ---------------- 9 TC, medição e comunicação
    ehf = res.get("estudo_hf") or {}
    if ehf.get(f"conclusoes_{L}"):                    # v1.48.0: estudo ATP de interação em alta frequência
        st.append(P(T(L, "8.1 Interação em alta frequência – filtro ativo × inversores × transformador (ATP-EMTP)",
                      "8.1 High-frequency interaction – active filter × drives × transformer (ATP-EMTP)"), sH2))
        for t_ in ehf[f"conclusoes_{L}"]:
            st.append(P("• " + t_.replace("✔", "OK –").replace("✖", "NOK –").replace("⚠", T(L, "ATENÇÃO –", "WARNING –")), sN))
        st.append(P(T(L, "Detalhes, formas de onda, espectros até 150 kHz e premissas: anexo H.",
                      "Details, waveforms, spectra up to 150 kHz and assumptions: annex H."), sS))
    st.append(P(T(L, "9. TC, medição e comunicação", "9. CTs, measurement and communication"), sH1))
    tcl = [[T(L, "TC principal", "Main CTs"), f"{tcd.get('qtd', 3)} × {tcd.get('relacao', '')} cl. {tcd.get('classe', '')}, {tcd.get('carga_va', '')}, "
            + traduzir(tcd.get("tipo", ""), L)],
           [T(L, "Posição", "Location"), traduzir(tcd.get("local", ""), L)],
           [T(L, "TC auxiliares", "Auxiliary CTs"), (f"{tcd.get('qtd_aux')} × {tcd.get('relacao_aux')}" if tcd.get("auxiliar") else T(L, "não", "no"))
            + (" – " + traduzir((tcd.get("decisao_aux") or {}).get("texto", ""), L) if tcd.get("decisao_aux") else "")],
           [T(L, "Ligação dos secundários", "Secondary wiring"), traduzir(tcd.get("serie", ""), L)],
           [T(L, "Cabo dos TC", "CT cable"), traduzir(tcd.get("cabo", ""), L)],
           [T(L, "Carga calculada", "Calculated burden"), traduzir(f"{(calc.get('tc') or {}).get('va', 0):.1f} VA → {(calc.get('tc') or {}).get('va_n', '')} VA "
                                                                   f"({(calc.get('tc') or {}).get('secao', '')} mm², {(calc.get('tc') or {}).get('L', '')} m)", L)],
           [T(L, "Referência", "Reference"), traduzir(tcd.get("ref", ""), L)],
           [T(L, "Comunicação", "Communication"), T(L, "RS485 Modbus RTU entre módulos e IHM (par trançado blindado, 120 Ω no último); IHM → BMS do cliente",
                                                    "RS485 Modbus RTU between modules and HMI (shielded twisted pair, 120 Ω at the last one); HMI → client BMS")]]
    st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description")], tcl, [40, 130]))
    # ---------------- 10 painel e ventilação
    st.append(PageBreak())
    st.append(P(T(L, "10. Painel: arranjo rack, ventilação e térmica", "10. Panel: rack arrangement, ventilation and thermal design"), sH1))
    dimm = pn.get("dim_mm") or {}
    pl = [[T(L, "Dimensões (L × A × P)", "Dimensions (W × H × D)"), f"{dimm.get('largura', 0):.0f} × {dimm.get('altura', 0):.0f} (+100 base) × {dimm.get('profundidade', 0):.0f} mm"],
          [T(L, "Gabinetes / colunas", "Cabinets / columns"), str(len(pn.get("colunas") or []))],
          [T(L, "Peso estimado", "Estimated weight"), f"{pn.get('peso_kg', 0):.0f} kg"],
          [T(L, "Construção", "Construction"), T(L, "gabinete autoportante RAL 7035; estrutura rack galvanizada sem placa de montagem: montantes perfurados frente/trás, "
                                                   "módulos em trilhos laterais, orelhas nos montantes (4 × M6 porca gaiola), tampas cegas nos vãos livres; disjuntores no alto em travessas",
                                                   "free-standing enclosure RAL 7035; galvanized rack structure without mounting plate: perforated uprights front/rear, "
                                                   "modules on side rails, ears bolted to uprights (4 × M6 cage nuts), blanking plates in empty slots; breakers on top cross-members")],
          [T(L, "Portas", "Doors"), T(L, "frente em duas: superior lisa (IHM, sinaleiros, emergência, manopla do geral), inferior perfurada em frente a cada módulo; "
                                          "traseira perfurada (saída de ar); rodapé ventilado",
                                          "front in two: upper plain (HMI, pilot lights, emergency stop, main breaker handle), lower perforated in front of each module; "
                                          "rear perforated (air outlet); ventilated plinth")]]
    st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description")], pl, [40, 130]))
    st.append(P(T(L, "Ventilação e térmica (IEC/TR 60890, manual do fabricante)", "Ventilation and thermal (IEC/TR 60890, manufacturer manual)"), sH2))
    pw = term.get("perdas_w") or {}
    tl = [[T(L, "Perdas – módulos", "Losses – modules"), f"{pw.get('modulos', 0):,.0f} W"],
          [T(L, "Perdas – disjuntores / barramento / comando", "Losses – breakers / busbar / control"), f"{pw.get('disjuntores', 0):,.0f} / {pw.get('barramento', 0):,.0f} / {pw.get('comando', 0):,.0f} W"],
          [T(L, "Perdas totais (carga térmica na sala)", "Total losses (heat load to the room)"), f"{pw.get('total', 0):,.0f} W"],
          [T(L, "Vazão por módulo", "Airflow per module"), f"{term.get('vazao_modulo_m3h', 0):.0f} m³/h ({traduzir(term.get('vazao_fonte', ''), L)})"],
          [T(L, "Vazão da coluna mais carregada / total", "Airflow of the most loaded column / total"), f"{term.get('vazao_coluna_m3h', 0):.0f} / {term.get('vazao_total_m3h', 0):.0f} m³/h"],
          [T(L, "Área livre necessária na porta (2 m/s)", "Required door free area (2 m/s)"), f"{term.get('area_livre_m2', 0):.2f} m²"],
          [T(L, "Área livre disponível (chapa perfurada ≈ 45 %)", "Available free area (perforated sheet ≈ 45 %)"), f"{term.get('area_porta_m2', 0):.2f} m²"],
          [T(L, "Caminho do ar", "Air path"), T(L, "entra pela porta frontal perfurada → ventiladores dos módulos → sai pela porta traseira perfurada; "
                                                  "tampas cegas impedem a recirculação", "enters through the perforated front door → module fans → leaves through the "
                                                  "perforated rear door; blanking plates prevent recirculation")],
          [T(L, "Sala (ar-condicionado)", "Room (air conditioning)"), f"{term.get('carga_termica_sala_kw', 0):.1f} kW " + T(L, "a remover pelo ar-condicionado da sala", "to be removed by the room air conditioning")]]
    st.append(tab([T(L, "Grandeza", "Quantity"), T(L, "Valor", "Value")], tl, [80, 90]))
    vv = [[traduzir(x[0], L), traduzir(x[1], L), traduzir(x[2], L), traduzir(x[3], L), traduzir(x[4], L)] for x in (m3d.get("verificacoes") or [])]
    if vv:
        st.append(P(T(L, "Verificações do arranjo físico", "Physical arrangement checks"), sH2))
        st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description"), T(L, "Valor", "Value"), T(L, "Limite", "Limit"), T(L, "Status", "Status")],
                      vv, [28, 62, 26, 36, 18], st_col=4))
    for f_ in m3d.get("faltam") or []:
        hp.append(T(L, "Painel: ", "Panel: ") + traduzir(f_, L))
    for f_ in (pn.get("verificacoes") or []):
        try:
            if str(f_[-1]).upper().startswith(("ATEN", "REPROV")):
                hp.append(T(L, "Painel: ", "Panel: ") + traduzir(" – ".join(str(x) for x in f_[:3]), L))
        except Exception:
            pass
    # ---------------- 11 desenhos e listas
    st.append(PageBreak())
    st.append(P(T(L, "11. Desenhos e listas (anexos)", "11. Drawings and lists (annexes)"), sH1))
    anexos = [(T(L, "A – Resumo do unifilar do cliente", "A – Client single-line summary"), None),
              (T(L, "B – Unifilar do filtro", "B – Filter single-line diagram"), arqs.get("unifilar_pdf")),
              (T(L, "C – Esquema elétrico: alimentação, força, comando, sinalização, medição (TC), comunicação, bornes, cabos, peças",
                 "C – Electrical schematics: supply, power, control, signalling, measurement (CTs), communication, terminals, cables, parts"), arqs.get("esquema_pdf")),
              (T(L, "D – Painel: vistas e arranjo", "D – Panel: views and arrangement"), arqs.get("painel_pdf")),
              (T(L, "E – Painel: montagem 2D cotada", "E – Panel: dimensioned 2D assembly"), arqs.get("painel2d_pdf")),
              (T(L, "F – Painel 3D (fechado, aberto, rack, câmara traseira, ar, detalhe do módulo)",
                 "F – Panel 3D (closed, open, rack, rear chamber, airflow, module detail)"), arqs.get("painel3d_pdf")),
              (T(L, "G – Etiquetas de identificação", "G – Identification labels"), arqs.get("etiquetas_pdf")),
              (T(L, "H – Estudo de alta frequência no ATP (filtro ativo × inversores × trafo)",
                 "H – ATP high-frequency study (active filter × drives × transformer)"), arqs.get(f"estudo_hf_{L}"))]
    anexos = [a_ for a_ in anexos if a_[1] or a_[0][:1] == "A"]
    edit = T(L, "Editáveis na pasta do projeto: .qet (QElectroTech), .dxf/.dwg (AutoCAD/EPLAN), .xlsx (lista de material, bornes, cabos, "
                "DE/PARA e etiquetas).", "The editable files (.qet QElectroTech, .dxf/.dwg AutoCAD/EPLAN, .xlsx bill of materials, terminals, "
                "cables, cross-reference and labels) stay with the local panel builder in Brazil; this English package has the PDFs.")
    st.append(tab([T(L, "Anexo", "Annex"), T(L, "Arquivo", "File")],
                  [[t_, _nome_arq(a_ or png, L)] for t_, a_ in anexos], [110, 60]))
    st.append(P(edit, sS))
    st.append(P(T(L, "As designações IEC 81346 ficam iguais nas duas versões (desenhos, etiquetas e painel físico batem): "
                     "=ALIM alimentação, =FORCA força, =COMANDO comando, =MEDICAO medição, =COMUNICACAO comunicação, =GERAL geral, "
                     "=BORNES / =CABOS / =CONEXOES / =MATERIAL listas; +PAINEL painel, +PORTA porta, +QGBT quadro geral do cliente.",
                  "IEC 81346 designations are identical in both versions, so drawings, labels and the physical panel match: "
                  "=ALIM supply, =FORCA power, =COMANDO control, =MEDICAO measurement, =COMUNICACAO communication, =GERAL general, "
                  "=BORNES / =CABOS / =CONEXOES / =MATERIAL terminal, cable, connection and parts lists; +PAINEL panel, +PORTA door, "
                  "+QGBT client main LV switchboard (MDB)."), sS))
    bom = _bom(arqs.get("esquema_xlsx"))
    if bom:
        st.append(P(T(L, "Lista de material", "Bill of materials"), sH2))
        st.append(tab(["#", "Tag", T(L, "Descrição", "Description"), T(L, "Fabricante", "Make"), T(L, "Código", "Code"), T(L, "Qtd", "Qty"),
                       T(L, "Grupo", "Group")], [[str(r[0]), str(r[1]), traduzir(r[2], L), str(r[3] or ""), traduzir(r[4] or "", L), str(r[5]),
                                                  traduzir(r[7] or "", L)] for r in bom], [8, 18, 66, 22, 24, 10, 22]))
        if any(str(r[4] or "").lower().startswith("a cotar") for r in bom):
            hp.append(T(L, "Lista de material: itens 'a cotar' – marca/código a definir pela montadora e aprovar",
                        "Bill of materials: items 'to be quoted' – make/code to be defined by the assembler and approved"))
    # ---------------- 12 montagem e ensaios
    st.append(P(T(L, "12. Montagem, ensaios e comissionamento", "12. Assembly, tests and commissioning"), sH1))
    ens = [T(L, "Montagem do rack e dos módulos conforme o anexo F (detalhe) e o manual do fabricante; torque dos bornes conforme o fabricante.",
             "Rack and module assembly per annex F (detail) and the manufacturer manual; terminal torque per manufacturer."),
           T(L, "FAT (montadora, IEC 61439-1 §11): inspeção visual, fiação ponto a ponto contra o DE/PARA, continuidade do PE, isolamento e tensão aplicada SEM os módulos ligados, funcionamento do comando, sinalização e emergência.",
             "FAT (assembler, IEC 61439-1 §11): visual inspection, point-to-point wiring against the cross-reference, PE continuity, insulation and dielectric test WITHOUT modules connected, control, signalling and emergency stop function."),
           T(L, "Antes de energizar: polaridade e relação dos TC, laço de TC fechado (bornes de curto abertos só com o laço completo), endereços DIP, sequência de fases.",
             "Before energizing: CT polarity and ratio, closed CT loop (shorting terminals opened only with the loop complete), DIP addresses, phase sequence."),
           T(L, "SAT / comissionamento: parametrização, teste com carga, medição antes/depois (IEC 61000-4-30 classe A) por no mínimo 7 dias; relatório comparando com a meta da seção 6.",
             "SAT / commissioning: parameterization, on-load test, before/after measurement (IEC 61000-4-30 class A) for at least 7 days; report against the target of section 6.")]
    for k_, e_ in enumerate(ens, 1):
        st.append(P(f"{k_}. {e_}"))
    # ---------------- 13 pontos de espera
    st.append(PageBreak())
    st.append(P(T(L, "13. PONTOS DE ESPERA – fechar antes de fabricar", "13. HOLD POINTS – to be closed before manufacturing"), sH1))
    st.append(P(T(L, "Cada item abaixo precisa de resposta por escrito (fonte) antes da liberação para fabricação. Responsável: Electric (coordenação).",
                  "Each item below needs a written answer (source) before release for manufacturing. Owner: Electric (coordination).")))
    vistos = []
    for x in hp:
        if x not in vistos:
            vistos.append(x)
    st.append(tab(["#", T(L, "Ponto de espera", "Hold point"), T(L, "Resposta / fonte", "Answer / source"), T(L, "Data", "Date")],
                  [[str(k_), x, "", ""] for k_, x in enumerate(vistos, 1)], [8, 112, 36, 14]))

    def rodape(c, d):
        c.saveState()
        c.setFont("Helvetica", 7)
        c.drawString(15 * mm, 8 * mm, f"MDD-{cod} rev. 0 – {ped.cliente} – {tit_doc}")
        c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"{T(L, 'pág.', 'page')} {d.page}")
        c.restoreState()
    doc = SimpleDocTemplate(corpo, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
                            title=tit_doc, author="Electric Service – FSEN")
    doc.build(st, onFirstPage=rodape, onLaterPages=rodape)
    w = PdfWriter()
    for p_ in PdfReader(corpo).pages:
        w.add_page(p_)
    for _, a_ in anexos:
        if a_ and os.path.exists(a_):
            for p_ in PdfReader(a_).pages:
                w.add_page(p_)
    with open(saida, "wb") as fh:
        w.write(fh)
    os.remove(corpo)
    n = len(PdfReader(saida).pages)
    log(f"   {T(L, 'Documento mestre (PT)', 'Master design document (EN)')}: {os.path.basename(saida)} – {n} "
        f"{T(L, 'páginas', 'pages')}, {len(vistos)} {T(L, 'pontos de espera', 'hold points')}")
    return saida


def _bom(xlsx):
    """Linhas da lista de material da planilha do esquema (aba 'Lista de material')."""
    if not xlsx or not os.path.exists(xlsx):
        return []
    try:
        import openpyxl
        wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
        ws = wb["Lista de material"]
        out = []
        for r in ws.iter_rows(min_row=4, values_only=True):
            if r and isinstance(r[0], (int, float)):
                out.append(list(r[:8]) + [None] * (8 - len(r[:8])))
        return out
    except Exception:
        return []


# ------------------------------------------------------------------------------------------------ desenhos em inglês
class traduzindo:
    """Contexto: todo texto desenhado por matplotlib (unifilar, esquema QElectroTech renderizado) e por reportlab (painel 2D/3D,
    etiquetas) passa por traduzir() – os geradores dos desenhos não mudam; só a versão EN dos PDFs é gerada dentro deste contexto."""

    def __init__(self, lang="en"):
        self.lang = lang
        self.orig = []

    def __enter__(self):
        if self.lang != "en":
            return self
        import matplotlib.text as mt
        from reportlab.pdfgen import canvas as rc
        from reportlab.platypus import paragraph as rp
        from reportlab.pdfgen import textobject as rt
        lg = self.lang

        def p_draw(orig):
            def draw(self_, renderer):
                t0 = self_._text
                try:
                    if t0:
                        self_._text = traduzir(t0, lg)
                    return orig(self_, renderer)
                finally:
                    self_._text = t0
            return draw

        def p_str(orig, pos):
            def f(self_, *a, **k):
                a = list(a)
                if len(a) > pos and isinstance(a[pos], str):
                    a[pos] = traduzir(a[pos], lg)
                return orig(self_, *a, **k)
            return f

        def p_par(orig):
            def f(self_, text, *a, **k):
                return orig(self_, traduzir(text, lg) if isinstance(text, str) else text, *a, **k)
            return f
        alvos = [(mt.Text, "draw", p_draw)]
        for nome in ("drawString", "drawRightString", "drawCentredString", "drawAlignedString"):
            if hasattr(rc.Canvas, nome):
                alvos.append((rc.Canvas, nome, lambda o: p_str(o, 2)))
        alvos.append((rt.PDFTextObject, "textLine", lambda o: p_str(o, 0)))
        alvos.append((rt.PDFTextObject, "textOut", lambda o: p_str(o, 0)))
        alvos.append((rp.Paragraph, "__init__", p_par))
        for cls, nome, fab in alvos:
            o = getattr(cls, nome)
            self.orig.append((cls, nome, o))
            setattr(cls, nome, fab(o))
        return self

    def __exit__(self, *exc):
        for cls, nome, o in reversed(self.orig):
            setattr(cls, nome, o)
        self.orig = []
        return False


def _nome_arq(a_, L):
    """v1.49.8: nome do anexo como ele fica no pacote do idioma (EN: nomes em inglês)."""
    b = os.path.basename(a_)
    if L == "en":
        from .doc_ativo import _nome_en
        return _nome_en(b)
    return b


def desenhos_en(ped, res, pn, pasta, cod, versao, log=print):
    """Gera as versões em inglês dos desenhos anexos em 05_Desenhos/EN (os editáveis .qet/.dxf continuam em português)."""
    import copy
    from . import desenho_ativo as DW
    d = os.path.join(pasta, "05_Desenhos", "EN")
    os.makedirs(d, exist_ok=True)
    out = {}
    pn2 = copy.deepcopy(pn)
    with traduzindo("en"):
        for k, fn in (("unifilar_pdf", lambda: DW.unifilar(ped, res, pn2, cod, os.path.join(d, f"Single_Line_{cod}.pdf"),
                                                          os.path.join(d, f"Single_Line_{cod}.png"), versao)),
                      ("painel_pdf", lambda: DW.vistas_painel(pn2, ped, res, cod, os.path.join(d, f"Panel_{cod}.pdf"),
                                                             os.path.join(d, f"Panel_{cod}.png"), versao))):
            try:
                out[k] = fn()
            except Exception as ex:
                log(f"   (EN {k}: {type(ex).__name__}: {ex})")
        if pn.get("tipo") == "rack":
            try:
                from . import painel3d_ativo as P3A
                g3 = P3A.gerar(ped, res, pn2, os.path.join(d, "Panel_3D"), cod, f"FSEN v{versao}", log=lambda *a: None)
                out["painel3d_pdf"] = g3["pdf"]
                if g3.get("d2"):
                    out["painel2d_pdf"] = g3["d2"].get("pdf")
            except Exception as ex:
                log(f"   (EN painel 3D: {type(ex).__name__}: {ex})")
            try:
                from .eplan import ativo_qet as AQ
                ge = AQ.gerar(ped, res, pn2, os.path.join(d, "Schematics"), cod, f"FSEN v{versao}", log=lambda *a: None)
                out["esquema_pdf"] = ge["pdf"]
                out["etiquetas_pdf"] = ge.get("etq_pdf")
            except Exception as ex:
                log(f"   (EN esquema: {type(ex).__name__}: {ex})")
    return out
