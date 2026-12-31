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
import math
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
    ("Sala abrigada não climatizada", "Sheltered room, not air-conditioned"),
    ("ar dos módulos acompanha o ar externo", "module air follows the outdoor air"), ("com amortecimento", "with damping"),
    ("fabricante garante até", "manufacturer guarantees up to"), ("acima vale a curva dele (pedida)", "above that, its curve applies (requested)"),
    ("Simulação anual 8760 h (estudo ATP, seção 3.5) – horas acima da faixa e filtragem entregue",
     "Annual simulation, 8760 h (ATP study, section 3.5) – hours above the range and filtering delivered"),
    ("Sala abrigada não climatizada: tomada de ar dos painéis na parte BAIXA da sala (ar mais frio) e saída do ar quente "
     "pelo alto ou por duto para fora da sala – o calor do filtro não pode voltar à frente dos painéis;",
     "Sheltered room, not air-conditioned: panel air intake at the LOW part of the room (cooler air) and hot-air outlet at high "
     "level or ducted outside the room – the filter heat must not return to the front of the panels;"),
    ("Venezianas/ventilação da sala desobstruídas; alarme de temperatura do ar dos painéis e dos módulos integrado ao "
     "supervisório; registrador de temperatura na sala no primeiro verão (calibra a simulação anual);",
     "Room louvres/ventilation unobstructed; panel-air and module temperature alarm integrated into the SCADA; temperature "
     "logger in the room during the first summer (calibrates the annual simulation);"),
    ("Nas horas mais quentes do verão os módulos reduzem a corrente (curva do fabricante): a filtragem cai dentro do previsto "
     "na simulação anual – não é defeito.",
     "In the hottest summer hours the modules derate their current (manufacturer's curve): filtering drops within what the "
     "annual simulation predicts – this is not a defect."),
    ("dia mais quente (abrigada)", "hottest day (sheltered room)"),
    ("Ar na entrada dos módulos ao longo do ano (sala não climatizada)", "Module inlet air over the year (room not air-conditioned)"),
    ("vale a curva do fabricante (pedida)", "the manufacturer's curve applies (requested)"), ("TDD máx. no ano", "max TDD over the year"),
    ("ano típico + ano extremo de 20 anos – estudo ATP 3.5", "typical year + 20-year extreme year – ATP study 3.5"),
    ("(condição especial acordada)", "(special condition, agreed)"), ("h/ano", "h/year"),
    ("PREMISSA Electric: vida longa sem capital parado", "Electric ASSUMPTION: long life without idle capital"),
    ("referência 35 °C", "reference 35 °C"), ("máxima anual média", "mean annual extreme maximum"),
    ("o curto máximo pode passar do Icw do barramento existente", "the maximum short circuit may exceed the existing busbar Icw"),
    ("condição existente do cliente; o filtro ativo não aumenta o curto de forma relevante",
     "existing client condition; the active filter does not raise the short circuit significantly"),
    ("ajuste: memória elétrica", "setting: electrical calculations"),
    ("PREMISSA sem a placa", "ASSUMPTION, nameplate not received"),
    ("barramento infinito (pior caso para o curto; para a IEEE 519 é a maior Isc/IL)",
     "infinite bus (worst case for short circuit; for IEEE 519 it gives the highest Isc/IL)"),
    ("dimensionamento espectral; o resultado detalhado é o do estudo ATP", "spectral sizing; the detailed result is the ATP study one"),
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
    ("fornecimento do fabricante dos módulos", "supplied by the module manufacturer"),
    ("dado do projeto", "project data"), ("furo quadrado", "square hole"), ("com abertura", "with opening"), ("abertura", "opening"),
    ("maior individual", "highest individual"), ("faixas desenhadas", "drawn strips"), ("1 coluna", "1 column"),
    ("de reserva, todos ligados", "spare, all running"),
    ("mm de ar + chapa", "mm of air + sheet"), ("mm of ar + chapa", "mm of air + sheet"),
    ("N+1 ativo, todos ligados", "active N+1, all running"), ("N+1 ativo", "active N+1"), ("todos ligados", "all running"),
    ("Módulos redundantes", "Redundant modules"), ("redundante", "redundant"), ("necessários", "required"),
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
    # v1.53.1 (auditoria RFQ, I3): esquema, plaquetas e listas do EN
    ("GERAL ALIMENTADOR ESQUERDO", "MAIN – LEFT FEEDER"), ("GERAL ALIMENTADOR DIREITO", "MAIN – RIGHT FEEDER"),
    ("ALIMENTADOR ESQUERDO", "LEFT FEEDER"), ("ALIMENTADOR DIREITO", "RIGHT FEEDER"), ("ALIMENTADOR", "FEEDER"),
    ("ESTRUTURA DO GABINETE", "CABINET FRAME"), ("ESTRUTURA DOS GABINETES", "CABINET FRAMES"), ("GABINETE", "CABINET"),
    ("BMS do cliente", "client BMS"), ("do cliente", "of the client"), ("cliente", "client"), ("Cliente", "Client"),
    ("porta 2 da IHM", "port 2 of the HMI"), ("porta 1 da IHM", "port 1 of the HMI"), ("IHM do painel", "Panel HMI"),
    ("IHM", "HMI"), ("Fl. DE", "Sheet FROM"), ("Fl. PARA", "Sheet TO"), ("DE", "FROM"), ("PARA", "TO"),
    ("mestre (TC)", "master (CT)"), ("(mestre)", "(master)"), ("MESTRE (TC)", "MASTER (CT)"), ("MESTRE", "MASTER"),
    ("módulo mestre", "master module"), ("mestre", "master"), ("escravo", "slave"), ("escravos", "slaves"),
    ("120 Ω nas 2 pontas", "120 Ω at both ends"), ("120 Ω nas pontas", "120 Ω at both ends"), ("nas pontas", "at both ends"),
    ("pontas", "ends"), ("compensam juntos", "compensate together"),
    ("fornecimento Electric (não cotar)", "module manufacturer scope – item of this RFQ"),
    ("fornecimento Electric (módulos e IHM)", "supplied by Electric Service (modules and HMI)"),
    ("fornecimento Electric", "supplied by Electric Service"), ("(não cotar)", "(not to be quoted)"), ("não cotar", "not to be quoted"),
    ("fornecimento do fabricante do", "supplied by the manufacturer"), ("fornecimento", "supply"),
    ("fornecido e instalado pela instaladora", "supplied and installed by the installer"), ("instaladora", "installer"),
    ("montadora", "panel builder"), ("NOVO no chassi reserva existente", "NEW in the existing spare chassis"),
    ("ajustar", "set"), ("comparativo do fabricante", "manufacturer's comparison"), ("comparativo", "comparison"),
    ("regra do fabricante dos módulos", "module manufacturer's rule"), ("peso", "weight"), ("Peso", "Weight"),
    ("manopla na porta inferior", "handle on the lower door"), ("porta inferior", "lower door"), ("porta superior", "upper door"),
    ("Porta CAN do módulo", "Module CAN port"), ("cada um", "each"), ("cada uma", "each"), ("topo", "top"),
    ("do(s) disjuntor(es) geral(is)", "of the main breaker(s)"), ("disjuntor(es) geral(is)", "main breaker(s)"),
    ("da(s) manopla(s) rotativa(s)", "of the rotary handle(s)"), ("manopla(s) rotativa(s)", "rotary handle(s)"), ("CAN de paralelo módulo a módulo", "module-to-module parallel CAN"),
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
    (r"Painel (AHF|SVG)  (\S+)  –  (\d+) gabinete\(s\), total (.+?) mm(?:  –  (\d+) módulos necessários \+ (\d+) redundante \(N\+(\d+) ativo, todos ligados\))?",
     lambda m: f"{m[1]} panel  {m[2]}  –  {m[3]} cabinet(s), total {m[4]} mm"
               + (f"  –  {m[5]} modules required + {m[6]} redundant (active N+{m[7]}, all running)" if m[5] else "")),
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
    (r"(\d+) × (.+) – medidas da ficha do fabricante    FSEN v(\S+)",                     # v1.51.0: SiC sem desenho de rack
     lambda m: f"{m[1]} × {m[2]} – dimensions from the manufacturer data sheet    FSEN v{m[3]}"),
    (r'IHM (\d+)" do fabricante dos módulos \((.+?)\) – (.+?) \+ porta para BMS(, 24 Vcc de um módulo)?',       # v1.53.1: cauda 24 Vcc
     lambda m: f'{m[1]}" HMI from the module manufacturer ({m[2]}) – {m[3]} + port for BMS' + (", 24 VDC from one module" if m[4] else "")),
    # v1.53.1 (auditoria RFQ, achado 5): grupo/alimentador do esquema ("Cabinet 1 – feeder esquerdo" saía misturado)
    (r"Disjuntor de saída do QGBT para o gabinete (\d+)(?: – alimentador (esquerdo|direito))? \(reserva existente\) – ajustar Ir = (\d+) A",
     lambda m: f"MDB outgoing breaker for cabinet {m[1]}" + (f" – {_LADO_EN[m[2]]} feeder" if m[2] else "")
               + f" (client MDB spare position) – set Ir = {m[3]} A"),
    (r"[Gg]abinete (\d+) – alimentador (esquerdo|direito)", lambda m: f"Cabinet {m[1]} – {_LADO_EN[m[2]]} feeder"),
    (r"[Aa]limentador (esquerdo|direito)", lambda m: f"{_LADO_EN[m[1]].capitalize()} feeder"),
    (r"SiC: menor perda por comutação permite chavear alto; filtro de saída menor e ondulação mais longe das harmônicas",
     lambda m: "SiC: lower loss per commutation allows high switching; smaller output filter and ripple further from the harmonics"),
    (r"(\d+) kHz \(SiC: menor perda por comutação permite chavear alto; filtro de saída menor e ondulação mais longe das harmônicas\)",
     lambda m: f"{m[1]} kHz (SiC: lower loss per commutation allows high switching; smaller output filter and ripple further from the harmonics)"),
    (r"THDv na barra \(cálculo espectral, só pela carga; o estudo ATP no domínio do tempo dá o valor com amortecimento\)",
     lambda m: "THDv at the busbar (spectral estimate, load contribution only; the time-domain ATP study gives the damped value)"),
    (r"saída QGBT Ir (=|≥) (\d+) A", lambda m: f"MDB outgoing breaker Ir {m[1]} {m[2]} A"),       # v1.53.1 unifilar
    (r"\(memória elétrica\)", lambda m: "(electrical calculation)"),
    (r"\(ajuste: memória elétrica\)", lambda m: "(setting: electrical calculation)"),
    (r"(.+?) – (.+?) \((.+)\)", None),   # 'grandeza – valor (critério)': cada parte pela tabela (ver abaixo)
]
_LADO_EN = {"esquerdo": "left", "direito": "right"}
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
NOMES = []               # v1.64.0: nome do projeto/local e do cliente (doc_ativo.gerar): nome próprio não se traduz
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
     r"ABB −3[.,]5 %/°C; AccuSine −2 %/°C", r"active-filter manufacturers' manuals: \1, then −3 %/°C up to 50 °C (used; published values −2 to −3.5 %/°C)"),
    (r"assumption \(Sinexcel states (\d+) °C\)", r"assumption (typical published IGBT limit \1 °C)"),
    (r"min\. 3 % AC reactor or DC choke on all loads \(AccuSine\); “AC coils” on diode loads \(Danfoss AAF\)",
     "min. 3 % AC reactor or DC choke on all loads; “AC coils” on diode-rectifier loads (active-filter manufacturers' manuals)"),
    (r"Manuais de instalação de filtros ativos de mercado \(dois produtos\) – mínimo 3 % de reator CA ou indutor CC nas cargas\.",
     "Active-filter installation manuals (two market products) – minimum 3 % AC reactor or DC choke on the loads."),
    (r"Instruções de operação de filtro ativo de mercado – bobinas CA nas cargas com retificador a diodos\.",
     "Active-filter operating instructions (market product) – AC coils on diode-rectifier loads."),
    (r"mín\. 3 % de reator CA ou CC em todas as cargas; “bobinas CA” nas cargas a diodo \(manuais de filtros ativos de mercado\)",
     "min. 3 % AC reactor or DC choke on all loads; “AC coils” on diode-rectifier loads (active-filter manufacturers' manuals)"),
    (r"Schneider Electric, AccuSine PCSn Installation Manual PHA57270-03, p\. 14; AccuSine PCS\+ NHA41798-02, p\. 14\.",
     "Active-filter installation manuals (two market products) – minimum 3 % AC reactor or DC choke on the loads."),
    (r"Danfoss, VLT Active Filter AAF006 Operating Instructions MG90V302, p\. 4–5\.",
     "Active-filter operating instructions (market product) – AC coils on diode-rectifier loads."),
    (r"manual Sinexcel V4\.0 anexo VI / Schaffner \(canal traseiro livre\)",
     "rack-module manufacturers' manuals (rear channel kept free)"),
]


# v1.50.0 (engenheiro, 23/12/2026: "revisão profunda no PDF em inglês do RFQ para a CoePower – tem outros fabricantes") – o
# pacote EN vai ao fabricante escolhido: além dos fabricantes de filtro ativo, NENHUMA outra marca (ABB, Siemens, Schneider,
# Danfoss e WEG também fazem filtro ativo/inversor; as marcas de componentes do painel são escolha da montadora). Fica só o
# equipamento existente do cliente que o fabricante precisa conhecer (inversor VACON, chiller Carrier, modelos do QGBT).
OUTRAS_MARCAS = ["Schneider Electric", "Schneider", "ABB", "Siemens", "Danfoss", "WEG", "Rittal", "Phoenix Contact", "Phoenix",
                 "Clamper", "Rasatronic", "Mean Well", "Finder", "Conexel", "Cemar", "Taunus", "Hellermann", "Brady", "TDK",
                 "Epcos", "Electronicon", "Eaton", "Legrand", "Steck", "Weidmüller", "Wago", "Wise", "Ultra AHF", "Flexi"]
_MARCA_RX = r"(?:Schneider Electric|Schneider|ABB|Siemens|Danfoss|WEG|Rittal|Phoenix Contact|Phoenix|Clamper|Rasatronic|Wise|" \
            r"Mean Well|Finder|Conexel|Cemar|Taunus|Hellermann|Brady|TDK|Epcos|Electronicon|Eaton|Legrand|Steck|Weidmüller|Wago)"
_NEUTRO_ESTRITO = [   # (regex, EN, PT) – só no que vai ao fabricante
    # v1.50.0: nomes de LINHA de produto de outro fabricante de filtro (não só a marca)
    (r"[Gg]abinete fabricante Flexi / manual Ultra AHF V4\.0", "reference manufacturer's cabinet manual", "manual de gabinete de fabricante de referência"),
    (r"(?:[Mm]anual )?fabricante Ultra AHF", "reference manufacturer's manual", "manual de fabricante de referência"),
    (r"\bUltra AHF\b", "reference manufacturer", "fabricante de referência"),
    (r"\bFlexi\b", "reference", "de referência"),
    (r"^a cotar$", "local supply (Brazil)", "fornecimento local (Brasil)"),
    (r"^fornecimento do fabricante dos módulos$", "supplied by the module manufacturer", "fornecimento do fabricante dos módulos"), (r"^cliente$", "client", "cliente"), (r"^a definir$", "to be defined", "a definir"),
    (r"Siemens, Harmonics in power systems – whitepaper,", "Drive-manufacturer whitepaper – harmonics in power systems,",
     "Whitepaper de fabricante de inversores – harmônicas em sistemas de potência,"),
    (r"ABB, Harmonics in HVAC applications – application guide", "Drive-manufacturer application guide – harmonics in HVAC applications",
     "Guia de aplicação de fabricante de inversores – harmônicas em HVAC"),
    (r"Danfoss, VLT HVAC Drive FC102 355–1400 kW Design Guide MG16C322,", "Large HVAC drive (355–1400 kW) design guide,",
     "Guia de projeto de inversor HVAC de grande porte (355–1400 kW),"),
    (r"Schneider Electric, Altivar Process ATV600 Programming Manual EAV64318", "Process-drive programming manual",
     "Manual de programação de inversor de processo"),
    (r"\(Danfoss FC102 355–1400 kW\)", "(large HVAC drives 355–1400 kW)", "(inversores HVAC de grande porte, 355–1400 kW)"),
    (r"\(ATV600\)", "(process drives)", "(inversores de processo)"),
    (r"Danfoss FC102 grande", "large HVAC drive", "inversor HVAC de grande porte"),
    (r"Schneider ATV600", "process drive", "inversor de processo"),
    (r"\((?:ABB|Siemens)(, [^)]*)?\)", r"(literature\1)", r"(literatura\1)"),
    (r"Active Harmonic Mitigation: What the Manufacturers Don't Tell You", "Active harmonic mitigation", "Active harmonic mitigation"),
    (r"Active-filter installation manuals \(two market products\) – minimum 3 % AC reactor or DC choke on the loads\.",
     "Installation practice for active filters on drive loads: minimum 3 % AC reactor or DC choke on the loads (please confirm your requirement).",
     "Prática de instalação de filtro ativo com inversores: reator CA ou indutor CC de no mínimo 3 % nas cargas (confirmar o requisito do fabricante)."),
    (r"Active-filter operating instructions \(market product\) – AC coils on diode-rectifier loads\.",
     "Diode-rectifier loads: AC coils recommended (please confirm your requirement).",
     "Cargas com retificador a diodo: reator CA recomendado (confirmar o requisito do fabricante)."),
    (r"\(active-filter manufacturers' manuals\)", "(please confirm your requirement)", "(confirmar o requisito do fabricante)"),
    (r"active-filter manufacturers' manuals: ", "typical published derating: ", "redução típica publicada: "),
    (r"the European manufacturers' rule", "the typical published derating rule", "a regra típica publicada de redução"),
    (r"European manufacturers' rule", "typical published derating rule", "regra típica publicada de redução"),
    (r"Adm\. I European rule", "Adm. I typical rule", "I adm. regra típica"),
    (r"a regra dos fabricantes europeus", "the typical published derating rule", "a regra típica publicada de redução"),
    (r"I adm\. regra europeia", "Adm. I typical rule", "I adm. regra típica"),
    (r"Os chineses, em geral, não publicam regra: a Sinexcel reduz a corrente pela temperatura do IGBT com o equipamento já operando "
     r"\(([^)]*)\); a CoePower não publica regra nem limiares\.",
     r"Many rack-module manufacturers publish no derating rule; some reduce the current by IGBT temperature while running (\1). Please send us your rule and thresholds.",
     r"Muitos fabricantes de módulos em rack não publicam regra de redução; alguns reduzem a corrente pela temperatura do IGBT com o "
     r"equipamento operando (\1). Pedimos a sua regra e os limiares."),
    (r"\(premissas – a Schaffner mostra que o mesmo módulo perde (\d+) °C de folga dentro do gabinete\)",
     r"(assumptions – published manufacturer data show a module can lose \1 °C of margin inside the cabinet)",
     r"(premissas – dados publicados de fabricante mostram que um módulo pode perder \1 °C de folga dentro do gabinete)"),
    (r"Schaffner Ecosine Sync e Danfoss AAF007: (100 % até 40 °C), −3 %/°C até 50 °C \(manuais\); ABB −3,5 %/°C; AccuSine −2 %/°C",
     r"typical published derating: \1, then −3 %/°C up to 50 °C (used; published values −2 to −3.5 %/°C)",
     r"redução típica publicada: \1, depois −3 %/°C até 50 °C (usado; valores publicados −2 a −3,5 %/°C)"),
    (r"manual Sinexcel V4\.0 anexo VI / Schaffner \(canal traseiro livre\)", "rack-module manufacturers' manuals (rear channel kept free)",
     "manuais de módulos em rack (canal traseiro livre)"),
    (r"interior de painel recomendado 35 °C – Rittal", "recommended panel interior 35 °C", "interior de painel recomendado 35 °C"),
    (r"recommended panel interior 35 °C – Rittal", "recommended panel interior 35 °C", "interior de painel recomendado 35 °C"),
    (r"linha tipo Rittal VX25, Schneider PanelSeT SFN, Cemar/Taunus modular ou", "modular enclosure line or", "linha modular ou"),
    # listas de marcas de componentes ("ABB/Schneider/ WEG", "Phoenix/Clamper (equiv.)") → escolha da montadora
    (_MARCA_RX + r"(?:\s*/\s*" + _MARCA_RX + r")*\s*\((?:equiv\.?|equivalente)\)", "to be defined (Electric Service)",
     "a definir (Electric Service)"),
    (_MARCA_RX + r"(?:\s*/\s*" + _MARCA_RX + r")+", "to be defined (Electric Service)", "a definir (Electric Service)"),
    (r"Danfoss/Vacon", "Vacon", "Vacon"),
    (r"\bDanfoss\s+(?=VACON|Vacon)", "", ""),
    (r"\bSchneider\s+(?=Masterpact|PowerLogic|Micrologic|Prisma)", "", ""),
    (r"\b(?:Phoenix|Finder|Rittal|Clamper|Rasatronic|Mean Well|Conexel|WEG|Wise)\s+(?=URTK|[A-Z0-9]{3,})", "", ""),
]


def neutro(s, lang="en"):
    """v1.50.0 – texto que vai ao fabricante escolhido (FAB_ALVO): nenhum outro fabricante de filtro ativo e nenhuma outra marca
    (inversores, componentes, painéis) – só o equipamento existente do cliente. EN e PT."""
    if not FAB_ALVO or not s or not isinstance(s, str):
        return s
    s = neutro_en(s) if lang == "en" else s
    if lang == "en":                                   # v1.50.0 (auditoria): restos de português que não passaram pelo traduzir()
        for rx, rp_ in _POS_EN:
            s = re.sub(rx, rp_, s, flags=re.M)
    for rx, en, pt in _NEUTRO_ESTRITO:
        s = re.sub(rx, en if lang == "en" else pt, s)
    alvo = re.sub(r"\W", "", FAB_ALVO).lower()
    for f in FABRICANTES_FILTRO:
        if re.sub(r"\W", "", f).lower() != alvo and f.lower() in s.lower():
            s = re.sub(re.escape(f), "manufacturer" if lang == "en" else "fabricante", s, flags=re.I)
    for m in OUTRAS_MARCAS:
        s = re.sub(r"\b" + re.escape(m) + r"\b", "manufacturer" if lang == "en" else "fabricante", s)
    return s


def marcas_citadas(txt, alvo=None):
    """Conferência final do PDF ao fabricante: fabricantes de filtro e outras marcas que sobraram (palavra inteira)."""
    a = re.sub(r"\W", "", alvo or FAB_ALVO).lower()
    out = set()
    for f in FABRICANTES_FILTRO + OUTRAS_MARCAS:
        if re.sub(r"\W", "", f).lower() == a:
            continue
        if re.search(r"\b" + re.escape(f) + r"\b", txt, flags=re.I if f not in ("WEG", "Wise", "Finder", "Brady") else 0):
            out.add(f)
    return sorted(out)


class neutralizando:
    """Contexto: todo texto desenhado por reportlab/matplotlib passa por neutro() – usado na geração dos documentos que vão ao
    fabricante (documento mestre e estudo ATP de alta frequência, EN e PT)."""

    def __init__(self, lang="en"):
        self.lang = lang
        self.orig = []

    def __enter__(self):
        if not FAB_ALVO:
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
                        self_._text = neutro(t0, lg)
                    return orig(self_, renderer)
                finally:
                    self_._text = t0
            return draw

        def p_str(orig, pos):
            def f(self_, *a, **k):
                a = list(a)
                if len(a) > pos and isinstance(a[pos], str):
                    a[pos] = neutro(a[pos], lg)
                return orig(self_, *a, **k)
            return f

        def p_par(orig):
            def f(self_, text, *a, **k):
                return orig(self_, neutro(text, lg) if isinstance(text, str) else text, *a, **k)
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


# v1.50.0: rótulos do 3D (pyvista) na versão EN – não passam pelo reportlab/matplotlib
LANG_ATIVO = "pt"
_ROT_EN = [(r"\bend\. ", "addr. "), (r"mm²/fase", "mm²/phase"), (r"canaleta", "duct"), (r"\(um por gabinete\)", "(one per cabinet)"), (r"barramento vertical", "vertical busbar"),
           (r"\bBarramento\b", "Busbar"), (r"-PE barra de terra", "-PE earth bar"), (r"tampa cega", "blanking plate"),
           (r"canaleta FORÇA", "POWER duct"), (r"canaleta SINAL", "SIGNAL duct"), (r"\bAlimentador\b", "Feeder"),
           (r"mm²/fase", "mm²/phase"), (r"por BAIXO \(sobe atrás\)", "from BELOW (rises at the rear)"), (r"por BAIXO", "from BELOW"),
           (r"por CIMA", "from ABOVE"), (r"\bIHM\b", "HMI"), (r"\bGABINETE\b", "CABINET"), (r"TC aux\.", "aux. CT"),
           (r"(?<=\s)TC\b", "CT"), (r"\bEntrada\b", "Incoming"), (r"-X0 entrada", "-X0 incoming"), (r"ESTÁGIO", "STAGE")]


def rotulos(s):
    """Rótulo do 3D no idioma ativo (EN só dentro de traduzindo('en'))."""
    if LANG_ATIVO != "en" or not isinstance(s, str):
        return s
    for rx, rp_ in _ROT_EN:
        s = re.sub(rx, rp_, s)
    return neutro(s, "en")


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


_POS_EN = [  # v1.50.0: palavras de rótulo que o glossário deixava em português nos desenhos 2D/3D do pacote EN
    (r"\(per dentro of the columns( of the cabinet)?\)", "(inside the cabinet uprights)"), (r"per dentro of the columns", "inside the cabinet uprights"),
    (r"3F \+ PE \((?:without|sem) neutro\)", "3 ph + PE (no neutral)"),        # v1.53.1 (auditoria 5)
    (r"\b1 (\w+?)\((?:s|es)\)", r"1 \1"), (r"\b([02-9]|\d{2,}) (\w+?)\((?:s|es)\)", r"\1 \2s"),   # v1.53.1 (M22): plural resolvido
    (r"\b(\w+)\(es\)", r"\1(s)"), (r"\bof the\(s\)", "of the"),
    (r"\s*[–-]?\s*photos?\s+IMG_\d+(?:_\d+)?(?:/\d+)*\s*\+?", ""), (r"\s*\(\s*\)", ""),        # v1.53.1 (M19): sem nomes de foto
    (r"(-Q\d+) GERAL\b", r"\1 MAIN"),
    (r"(?<![\d.,])\b1 (module|cabinet|feeder|system|breaker|unit|column)s\b", r"1 \1"),          # v1.53.1 (auditoria 4): singular
    (r"\bTrafo (\d+)", r"Transformer \1"), (r"\bgerais\b", "main breakers"), (r"\bmain breaker a (\d+)", r"main breaker at \1"),
    (r"\bbusbar a (\d+)", r"busbar at \1"), (r"\(orientativo\)", "(indicative)"), (r"\bfolga (\d+)", r"gap \1"),
    (r"\bfornecimento Electric(?: Service)?\b", "supplied by Electric Service"), (r"\binstaladora\b", "installer"),
    (r"\bum per (feeder|cabinet|module)", r"one per \1"),                                        # v1.53.1 (auditoria)
    (r";\s*chassis \w+ existente, breaker removed after the flood of \d{4}", ""),                 # dado interno do cliente
    (r"\(ar = ", "(air = "), (r"\(valor (?:of the|da) razão Isc/IL (?:of the|da) IEEE 519\)", "(value of the IEEE 519 Isc/IL ratio)"),
    (r"\bseria\b", "would be"), (r"limitação \(instalado (\d+)\s*mm², suporta", r"limitation (installed \1 mm², withstands"),
    (r"\bsem limitação\b", "without limitation"),
    (r"Ik3 máximo calculated", "maximum Ik3 calculated"), (r"c_max 1,10", "c_max 1.10"), (r"\bPRESUMIDO\b", "ASSUMED"),
    (r"without o fator c", "without factor c"), (r"of the placa of the transformer", "of the transformer nameplate"),
    (r"\band o Icw/Ipk\b", "and the Icw/Ipk"),
    (r"cable tray perfurada / leito, cables unipolares in trefoil \(método F\)", "perforated tray / ladder, single-core cables in trefoil (method F)"),
    (r"\binlet per baixo\b", "entry from below"), (r"\(método F\)", "(method F)"), (r"\babove of\b", "above"), (r"^ATTENTION$", "CHECK"), (r"neutro solidamente\s+aterrado", "solidly earthed neutral"), (r"neutro solidamente", "solidly earthed neutral"),
    (r"barras (\d+) mm, afastamento", r"\1 mm bars, clearance"), (r"\bafastamento\b", "clearance"), (r"R in paralelo", "parallel R"),
    (r"capacidade of the transformer with correntes not senoidais", "transformer capability with non-sinusoidal load currents"),
    (r"\bar (\d+(?:[.,]\d+)? °C)", r"air \1"), (r"Barra AHF", "AHF busbar"), (r"\bler\.txt\b", "field notes"),
    (r"\bcl\. 0,(\d)", r"cl. 0.\1"),
    (r"mm²/fase\b", "mm²/phase"), (r"\b(?:per|por) BAIXO \(sobe atrás\)", "from BELOW (rises at the rear)"),
    (r"\b(?:per|por) BAIXO\b", "from BELOW"), (r"\b(?:per|por) CIMA\b", "from ABOVE"), (r"(?<=\d)  end\. ", "  addr. "),
    (r"(?<=\S) end\. (?=\d)", " addr. "), (r"cable duct SINAL", "SIGNAL cable duct"), (r"cable duct FORÇA", "POWER cable duct"), (r"duct SINAL", "SIGNAL duct"), (r"duct FORÇA", "POWER duct"), (r"\((?:um|one) per cabinet\)", "(one per cabinet)"),
    (r"canaleta SINAL", "SIGNAL duct"), (r"canaleta FORÇA", "POWER duct"), (r"^a cotar$", "local supply (Brazil)"),
    (r"\(um por gabinete\)", "(one per cabinet)"), (r"-PE barra de terra", "-PE earth bar"), (r"^tampa cega$", "blanking plate"),
    # v1.53.1 (auditoria RFQ, achado 5): restos em PT vistos no EN e termo local QGBT → MDB (designação IEC +QGBT/=QGBT fica)
    (r"(?<![+=\w])QGBT\b", "MDB"), (r"\+ door for BMS", "+ port for BMS"), (r"\bof um module\b", "of one module"),
    (r"manuais (?:of|de) fabricantes (?:of|de) filtro ativo (?:in|em) rack \(canal traseiro livre\)",
     "rack-type active filter manufacturers' manuals (rear channel kept free)"),
    (r"barreira isolante (?:between|entre) os 2 alimentadores", "insulating barrier between the 2 feeders"),
    (r"\b2 alimentadores\b", "2 feeders"), (r"\bGABINETE (\d+) ESQUERDO\b", r"CABINET \1 LEFT"), (r"\bGABINETE (\d+) DIREITO\b", r"CABINET \1 RIGHT"),
    (r"\bGABINETE (\d+)\b", r"CABINET \1"), (r"\bESQUERDO\b", "LEFT"), (r"\bDIREITO\b", "RIGHT"),
    (r"\bfeeder esquerdo\b", "left feeder"), (r"\bfeeder direito\b", "right feeder"),
    (r"instalados (?:and|e) ligados", "installed and running"), (r"\ball dividem a load\b|todos dividem a carga", "all share the load"),
    (r"\bof the Dicel transformer\b", "of the transformer"), (r"\bThe Dicel field measurement\b", "The previous field measurement"),
    (r"\bDicel measurement\b", "previous field measurement"), (r"\bDicel\b", "previous survey"),   # achado 31: sem a empresa terceira
    # v1.53.1 (auditoria 2, achado 18): EN ao fabricante sem a medição descartada, sem nome de terceiros, sem duplicação
    (r"\s*\(previous field measurement discarded\)", ""),
    (r"\bAHF/SVG CTs\b", "CTs"), (r"active filter \(AHF/SVG\)", "active filter"),     # achado 18: resto do código interno
    # v1.53.1 (auditoria 2, achado 7): carimbo dos anexos 3D/2D do pacote EN
    (r"\(L × P × A, (?:with a|com a) base\)", "(W × D × H, incl. base)"), (r"\(L × P × A\)", "(W × D × H)"),
    (r"\b(\d+) coluna\(s\)", r"\1 column(s)"), (r"\brack galvanizado\b", "galvanised rack"),
    (r"\bmedidas d[ao] (?:desenho|ficha) do fabricante\b", "dimensions from the manufacturer data sheet"),
    (r"(?<![\d,])(\d),(\d{2}) m\b", r"\1.\2 m"),
    (r"\s*–\s*previous field measurement \(\d+/\d+\) discarded by the engineer – not representative", ""),
    (r"nameplate data – nameplate data, field measurement not used", "nameplate data (load list and converter type)"),
    (r"\s*–\s*\d+ physical inconsistenc(?:y|ies|y\(ies\)) in the measurement: size by nameplate – the field measurement is not used", ""),
    (r",\s*Eletrorio rev \w+", ""), (r"\bEletrorio rev \w+", "customer drawing"), (r"\bEletrorio\b", "customer"),
    (r"\bprevious survey p\. ", "site survey report p. "), (r"\bprevious survey (?=\w)", ""),
    (r"\(alta: menos losses and menos ar\)", "(SiC: lower loss per commutation allows high switching; smaller output filter)")]


def traduzir(txt, lang="en"):
    if lang != "en" or not txt:
        return txt
    s = _traduzir(txt, lang)
    if isinstance(s, str):
        for rx, rp_ in _POS_EN:
            s = re.sub(rx, rp_, s)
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
    m_ = re.match(r"^Barra (.+?)  (\S+ V \S+ Hz) (.+?)  –  Ik3 máx\. (.+)$", s)
    if m_:                                            # v1.64.0: rótulo da barra do unifilar
        s = f"Busbar {m_[1]}  {m_[2]} {traduzir(m_[3])}  –  Ik3 max {m_[4]}"
        _SAIDAS.add(s)
        return s                                      # o que já é inglês não passa no glossário ("no" viraria "at the")
    nomes = [n for n in NOMES if n and n in s]
    for i_, n in enumerate(nomes):
        s = s.replace(n, chr(0xE000 + i_))
    tags = _TAG.findall(s)
    s = _TAG.sub("\x00", s)
    for pt, en in _GL:
        s = re.sub(r"(?<![\wÀ-ÿ])" + re.escape(pt) + r"(?![\wÀ-ÿ])", en, s)
    s = re.sub(r"(?<![\d.])(\d+),(\d+)(?![\d,])", r"\1.\2", s)            # vírgula decimal → ponto
    for tg in tags:
        s = s.replace("\x00", tg, 1)
    s = re.sub(r"(\d{1,3}(?:\.\d{3})+)(?= BTU)", lambda m_: m_.group(1).replace(".", ","), s)   # milhar PT → EN
    resto = s
    for i_, n in enumerate(nomes):
        s = s.replace(chr(0xE000 + i_), n)
    _SAIDAS.add(s)
    if re.search(r"[ãõçáéíóúâêôàÃÕÇÁÉÍÓÚÂÊÔ]", resto) or _PT_RESTO.search(resto):
        _FALTA.add(str(txt))            # v1.50.0: texto inteiro (a chave da tradução precisa dele)
    return s


# v1.53.1 (auditoria RFQ, achado 5): palavras portuguesas SEM acento que sobram depois do glossário ("manuais of fabricantes of
# filtro", "for o cabinet") – só palavras que não existem em inglês; o texto vai para textos_sem_traducao_EN.txt
_PT_RESTO = re.compile(r"(?<![\w\-/])(?:o|os|dos|das|um|uma|uns|para|com|pelo|pela|pelos|pelas|ao|aos|nos|nas|todos|todas|cada|"
                       r"entre|sem|mesmo|menos|mais|manuais|fabricantes?|filtros?|ligados?|desligados?|esquerdo|direito|existente|"
                       r"ajustar|alimentadores?|dividem|carga|gabinetes?|painel|barramento|disjuntor(?:es)?|cabos?|saida|entrada|"
                       r"alta|baixa|canal|traseiro|livre|barreira|isolante|instalados?|corrente|tensao|placa|porta|ou|seu|sua|"
                       r"apenas|tambem|quando|onde|ainda|sobre|ate|mestre|escravos?|pontas|fornecimento|fornecido|cotar|compensam|"
                       r"juntos|comparativo|cliente|peso|estrutura|instaladora|montadora|novo|chassi)(?![\w\-/])")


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


def _icw_aviso(lang, br, res):
    """v1.53.1 (auditoria 2, achado 6): barramento do cliente com kA abaixo do Ik3 máx. calculado – registrar, não esconder."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*kA", str(br.get("descricao") or ""))
    ik = ((res.get("rede") or {}).get("Ik_iec_a") or 0) / 1000
    if not m or not ik:
        return ""
    ka = float(m[1].replace(",", "."))
    if ka >= ik:
        return ""
    return T(lang, f" – ATENÇÃO: {ka:g} kA < Ik3 máx. {str(round(ik, 1)).replace('.', ',')} kA (IEC 60909-0, c 1,10): confirmar Icw do barramento e Z% do trafo com o cliente",
             f" – note: {ka:g} kA < calculated Ik3 max {ik:.1f} kA (IEC 60909-0, c 1.10) – client's busbar, being checked by the client; "
             "it does not change the module selection")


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
    F = lambda k, alt="": _fonte_cli(traduzir(fx.get(k) or od.get(k) or alt, lang), lang) or CONF[lang]  # noqa: E731
    secs = []
    secs.append((T(lang, "Rede a montante", "Upstream network"), [
        (T(lang, "Tensão de fornecimento", "Supply voltage"), _v(lang, rd.get("v_kv"), "{:g}", "kV"), F("rede.v_kv")),
        (T(lang, "Potência de curto-circuito no primário", "Primary short-circuit power"),
         _v(lang, rd.get("scc_mva") or getattr(ped, "scc_rede_mva", 0), "{:g}", "MVA") if (rd.get("scc_mva") or ped.scc_rede_mva)
         else T(lang, "não informada – barramento infinito: conservador para o curto (disjuntores); para a IEEE 519 dá a maior Isc/IL – "
                      "no dimensionamento vale a classe de TDD mais severa até o dado da concessionária (ponto de espera)",
                      "not provided – infinite bus: conservative for short-circuit (breakers); for IEEE 519 it gives the highest Isc/IL – "
                      "the design uses the most severe TDD class until the utility data (hold point)"), F("rede.scc_mva", F("scc_rede_mva"))),
    ]))
    secs.append((T(lang, "Transformador", "Transformer"), [
        (T(lang, "Identificação", "Tag"), _v(lang, tr.get("tag")), F("trafo.tag")),
        (T(lang, "Potência nominal", "Rated power"), (_v(lang, tr.get("kva"), "{:g}", "kVA") if tr.get("kva") else ped.trafo_txt), F("trafo.kva", F("trafo_kva"))),
        (T(lang, "Tensões", "Voltages"), _v(lang, tr.get("tensoes") or (f"{rd.get('v_kv', '?')} kV / {ped.tensao_v:g} V" if rd.get("v_kv") else "")),
         F("trafo.tensoes")),
        (T(lang, "Impedância", "Impedance"), _v(lang, tr.get("z_pct") or ped.trafo_z_pct, "{:g}", "%"), F("trafo.z_pct", F("trafo_z_pct"))),
        (T(lang, "Grupo de ligação", "Vector group"), _v(lang, tr.get("grupo")), F("trafo.grupo")),
        (T(lang, "Fabricante / resfriamento", "Manufacturer / cooling"), _v(lang, tr.get("fabricante")), F("trafo.fabricante")),
    ]))
    secs.append((T(lang, "Quadro geral (QGBT) – entrada e barramento", "Main LV switchboard (MDB) – incomer and busbar"), [
        (T(lang, "Disjuntor de entrada", "Incoming breaker"), _v(lang, en.get("descricao") or (f"{en['In_a']:g} A" if en.get("In_a") else "")), F("entrada")),
        (T(lang, "Capacidade de interrupção (Icu)", "Breaking capacity (Icu)"), _v(lang, en.get("Icu_ka"), "{:g}", "kA"), F("entrada.Icu_ka")),
        (T(lang, "Barramento", "Busbar"), _v(lang, br.get("descricao") or (f"{br['In_a']:g} A" if br.get("In_a") else ""))
         + _icw_aviso(lang, br, res), F("barramento")),
        (T(lang, "Sistema / aterramento", "System / earthing"), f"{ped.tensao_v:g} V {ped.freq_hz:g} Hz {ped.fios}" + (f" – {u['aterramento']}" if u.get("aterramento") else ""),
         F("aterramento", T(lang, "pedido", "order"))),
        (T(lang, "TC principal (medição da rede)", "Main CTs (network metering)"), _v(lang, tc.get("descricao") or tc.get("relacao")), F("tc_principal")),
        (T(lang, "Posição do TC principal", "Main CT location"), _v(lang, tc.get("posicao")), F("tc_principal.posicao")),
        (T(lang, "Multimedidor existente", "Existing power meter"), _v(lang, me.get("descricao")), F("medidor", F("painel"))),
        ((T(lang, "Gavetas reserva para o filtro", "Spare cubicles for the filter"),          # v1.53.1 (auditoria RFQ, I2)
          T(lang, f"{_n_al_(pn)} × {ped.disj_qgbt_a:g} A, sem disjuntor (chassi NT10 existente); {_n_al_(pn)} Masterpact NT10 novos "
                  "fornecidos no local", f"{_n_al_(pn)} spare drawout cubicles {ped.disj_qgbt_a:g} A (NT10 chassis in place, breakers "
                  f"removed); {_n_al_(pn)} new Masterpact NT10 supplied locally"), F("disj_qgbt_a"))
         if _sem_disj_(u) and ped.disj_qgbt_a else
         (T(lang, "Disjuntor reservado para o filtro", "Breaker reserved for the filter"), _v(lang, ped.disj_qgbt_a, "{:g}", "A"), F("disj_qgbt_a"))),
        (T(lang, "Ponto de ligação do filtro", "Filter point of connection"), _v(lang, _reservas_2alim(u.get("ponto_ligacao"), pn) or None),
         F("ponto_ligacao")),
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
    if lang == "en":
        secs = _campo_fabricante(secs, pn, alim)
    return secs


def _campo_fabricante(secs, pn, alim):
    """v1.53.1 (auditoria RFQ 4, achado 14): o EN vai ao fabricante dos módulos – do QGBT do cliente fica só o que muda a
    seleção ou a ligação (sistema, ponto de ligação) e, dos alimentadores, só as cargas (drives); fora o modelo do disjuntor de
    entrada, o medidor, os TCs de medição do cliente, as gavetas/chassis, as reservas sem carga e a nota do barramento do QGBT."""
    n_al = len([g for g in ((pn or {}).get("gabinetes") or []) if g.get("alimentador", True)]) or 1
    out = []
    for tit, ls in secs:
        if tit == "Main LV switchboard (MDB) – incomer and busbar":
            keep = [x for x in ls if x[0] == "System / earthing"]
            keep.append(("Filter point of connection",
                         (f"{n_al} spare feeders of the client MDB (one per filter feeder), transformer secondary" if n_al > 1
                          else "1 spare feeder of the client MDB, transformer secondary"),
                         "client single-line drawing"))
            out.append(("Main LV switchboard (MDB) – filter connection", keep))
        elif tit == "MDB outgoing feeders and loads":
            ls2 = [ls[k] for k, a in enumerate(alim) if k < len(ls) and a.get("carga_kw")]
            out.append((tit if ls2 else tit, ls2 or ls))
        else:
            out.append((tit, ls))
    return out


_REQ_SO_LOCAL = re.compile(r"^(?:Entregáveis|Janela de trabalho|Folha de dados do proponente|Prazo)$", re.I)
_SO_CLIENTE = re.compile(r"enchente|PM5300|medidor|Micrologic|seletividade|[Bb]arramento do QGBT|[Dd]isjuntores reserva|Dicel|"
                         r"medição.{0,40}(?:descartada|não foi usada|não usada)|tens(?:ão|oes|ões) harmônicas? de fundo|fundo harmônico")


def _fonte_cli(t, lang):
    """v1.53.1 (auditoria RFQ, M19): no EN as fontes dos dados do cliente sem nomes de foto (IMG_…) nem páginas de relatórios
    de terceiros – só o documento do cliente (desenho/questionário)."""
    if lang != "en" or not t:
        return t
    t = str(t)
    t = re.sub(r"\s*\+?\s*photos?\s+IMG_\d+(?:_\d+)?(?:\s*/\s*IMG_\d+(?:_\d+)?)*\s*\+?\s*", " ", t)
    t = re.sub(r"\s*\([^()]*\breport\b[^()]*\)", "", t)
    t = re.sub(r"\s*[;/]\s*[^;/()]*\breport\b,?\s*p\.\s*\d+(?:\s*-\s*\d+)?", "", t)
    t = re.sub(r"^[^;()]*\breport\b,?\s*p\.\s*\d+(?:\s*-\s*\d+)?\s*(?:\([^()]*\))?", "client documentation", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" +;/–-")
    return t or "client documentation"


def _sem_disj_(u):
    """v1.53.1: as gavetas reserva do QGBT estão sem disjuntor (ponto_ligacao diz 'retirado' / 'sem disjuntor')."""
    t = str((u or {}).get("ponto_ligacao") or "").lower()
    return "retirad" in t or "sem disjuntor" in t


def _n_al_(pn):
    return len([g for g in ((pn or {}).get("gabinetes") or []) if g.get("alimentador")]) or 1


def _reservas_2alim(t, pn):
    """v1.53.1 (auditoria RFQ, achado 15): com 2 alimentadores as DUAS reservas do QGBT são usadas, uma por alimentador."""
    t = str(t or "")
    if len([g for g in ((pn or {}).get("gabinetes") or []) if g.get("alimentador", True)]) < 2:
        return t
    t = re.sub(r"disjuntor reserva (\d+) A \((DJ[\w-]+) ou (DJ[\w-]+)( – a confirmar)?\)",
               r"2 disjuntores reserva \1 A (\2 e \3, um por alimentador\4)", t)
    return re.sub(r"definir qual reserva \((DJ[\w-]+) ou (DJ[\w-]+)\)", r"confirmar as reservas \1 e \2 (uma por alimentador)", t)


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
    ax.text(25, 92, f"{traduzir(tr.get('tag', 'TR'), lang)}  {_v(lang, tr.get('kva'), '{:g}', 'kVA') if tr.get('kva') else ped.trafo_txt}\n"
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
            "\n" + wr(f"{T(lang, 'ponto de ligação', 'point of connection')}: {_v(lang, _reservas_2alim(u.get('ponto_ligacao'), pn) or None)}", 60),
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
    ("IEC 61000-2-2", "EMC – compatibility levels in public LV networks (voltage distortion, 2–9 kHz) – used in the ATP study",
     "EMC – níveis de compatibilidade em redes BT públicas (distorção de tensão, 2–9 kHz) – usada no estudo ATP"),
    ("IEC TR 61000-3-6", "Summation of harmonics (α exponents) and grid background – used in the ATP study",
     "Soma de harmônicas (expoentes α) e fundo da rede – usada no estudo ATP"),
    ("IEEE C57.110", "Transformer capability with non-sinusoidal currents (eddy-current loss factor) – used in the ATP study",
     "Capacidade do transformador com correntes não senoidais (fator de perdas parasitas) – usada no estudo ATP"),
    ("IEC 61000-4-7 / 61000-4-30", "Harmonic measurement methods and power-quality measurement (class A)",
     "Métodos de medição de harmônicas e de qualidade de energia (classe A)"),
    ("IEC 61439-1/-2 (NBR IEC 61439)", "LV switchgear assemblies – design verification, temperature rise, short circuit",
     "Conjuntos de manobra BT – verificação de projeto, elevação de temperatura, curto-circuito"),
    ("IEC 60909-0", "Short-circuit currents in three-phase AC systems", "Correntes de curto-circuito em sistemas trifásicos"),
    ("IEC 60865-1", "Short-circuit currents – electromagnetic effects on rigid busbars (stress, support forces)",
     "Correntes de curto – efeitos eletrodinâmicos em barramentos rígidos (tensão, força nos apoios)"),
    ("IEEE 1584-2018", "Arc-flash incident energy calculation", "Cálculo da energia incidente de arco elétrico"),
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
    ("NR-10", "Brazilian electrical safety regulation", "Norma regulamentadora brasileira de segurança em eletricidade"),
]                                                   # v1.53.1 (auditoria RFQ, M18): só normas aplicadas (sem VDE 0660-600 nem UL/NEC)


def _comunic_txt(L, pn, esc):
    """v1.53.1 (auditoria 2, achado 15): comunicação conforme o módulo (CAN entre módulos no SiC) e nº real de IHM."""
    from . import painel_ativo as PA
    n_ihm = PA.n_fisicos(pn)
    can = bool((esc.get("modulo") or {}).get("tc_so_mestre"))
    if L == "en":
        return (("CAN between all modules (single daisy chain, 120 Ω at both ends) for paralleling; " if can else "")
                + "RS485-1 from the modules to the HMI (shielded twisted pair, 120 Ω at the last one); RS485-2 or Ethernet "
                  "(Modbus RTU / TCP) from the HMI to the client BMS – "
                + ("one HMI for the panel" if n_ihm == 1 else f"one HMI per physical cabinet ({n_ihm})"))
    return (("CAN entre todos os módulos (cadeia única, 120 Ω nas pontas) para o paralelo; " if can else "")
            + "RS485-1 dos módulos para a IHM (par trançado blindado, 120 Ω no último); RS485-2 ou Ethernet (Modbus RTU / TCP) "
              "da IHM para o BMS do cliente – "
            + ("uma IHM só para o painel" if n_ihm == 1 else f"uma IHM por gabinete físico ({n_ihm})"))


def tc_ref_ok(s, esc):
    """v1.53.1 (auditoria 2, achado 2): com módulo de TC só no mestre (SiC/CAN), a referência antiga da linha IGBT
    ('um jogo de TC … em série por todos os módulos') não vale – troca pela regra do comparativo do fabricante."""
    if not s or not (esc.get("modulo") or {}).get("tc_so_mestre"):
        return s
    t = str(s)
    if "em série por todos" in t or "passando por todos os módulos" in t:
        return ("comparativo do fabricante IGBT × SiC (24/12/2026): TC só no módulo mestre; os demais módulos recebem a "
                "referência pela CAN")
    return t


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
            [T(L, "Idioma", "Language"), T(L, "Português (versão interna de referência; ao fabricante vai a versão em inglês, sem os dados internos)",
                                             "English (version for the module manufacturer)")],
            [T(L, "Gerado por", "Generated by"), f"Plataforma FSEN v{versao} – Electric Service / Electric Consultoria"],
            [T(L, "Status", "Status"), T(L, "Para análise – a fabricação começa depois de acertados os pontos em aberto (seção 13)",
                                          "For your review – manufacturing starts once the open points (section 13) are agreed")]]
    st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description")], capa, [45, 125]))
    st.append(Spacer(1, 6 * mm))
    st.append(tab([T(L, "Rev.", "Rev."), T(L, "Data", "Date"), T(L, "Descrição", "Description"), T(L, "Elaborado", "Prepared"),
                   T(L, "Verificado", "Checked"), T(L, "Aprovado", "Approved")],
                  [["0", f"{hoje:%Y-%m-%d}", T(L, "Emissão para análise do fabricante e da montadora", "Issued for manufacturer and assembler review"),
                    "Electric", "", ""]], [12, 22, 70, 22, 22, 22]))
    st.append(Spacer(1, 6 * mm))
    st.append(P(T(L, "Este é o documento mestre do filtro, de uso interno da Electric e base da consulta ao fabricante dos módulos. A montadora e a "
                     "instaladora recebem pacotes próprios (pastas 04 e 07), sem a identificação do fabricante dos módulos. Se outro documento mostrar um valor diferente, esclarecemos juntos, "
                     "por escrito. Cada valor tem a fonte declarada (seção 14); o que ainda não tem fonte aparece como PREMISSA e os pontos em "
                     "aberto estão na seção 13.",
                  "This is the master document of the filter: the module manufacturer, the local assembler and the client work from this same "
                  "document, so that everyone starts from the same data. Should another document show a different value, we will clarify it "
                  "together in writing. Every value has its source (section 14); values still without a source are marked ASSUMPTION and the "
                  "open points are in section 13.")))
    try:                                                     # v1.50.0 (REQ-ATV-020): temperatura anual em destaque, na capa
        from .doc_ativo import temperatura_local, declaracao_temperatura, _ret20
        _tl = temperatura_local(ped, res)
    except Exception:                                        # noqa: BLE001
        _tl = {}
    if _tl:
        _Tm = max(55, int(math.ceil(_tl["ar_max_ext"] / 5.0) * 5) + 5)
        _q = [[P(T(L, "Temperatura do local – sala abrigada, sem climatização",
                       "Site temperature – sheltered room without air-conditioning"), sH2)],
              [P(T(L, f"{_tl['local']}: ar externo de {_tl['ext_min']:.1f} °C (inverno) a {_tl['ext_max']:.1f} °C (verão) no ano típico; "
                      f"{_ret20(_tl.get('ext_20'), 'pt')}. Ar na entrada dos módulos de ≈ {_tl['ar_min']:.0f} a ≈ {_tl['ar_max']:.0f} °C; "
                      f"acima de {_tl['Ta_max']:g} °C em {_tl['h_fora']} h/ano (tardes de verão). Considerado no dimensionamento (estudo ATP, "
                      "seção 3.5).",
                      f"{_tl['local']}: outdoor air from {_tl['ext_min']:.1f} °C (winter) to {_tl['ext_max']:.1f} °C (summer) in the typical "
                      f"year; {_ret20(_tl.get('ext_20'), 'en')}. Air at the module inlet from ≈ {_tl['ar_min']:.0f} to ≈ {_tl['ar_max']:.0f} °C; "
                      f"above {_tl['Ta_max']:g} °C for {_tl['h_fora']} h/year (summer afternoons). Taken into account in the sizing (ATP study, "
                      "section 3.5)."))],
              [P(T(L, f"Pedimos, por gentileza, que a cotação traga a corrente do módulo com ar de entrada de 0 a {_Tm} °C (a cada 5 °C) "
                      f"e, se for conveniente, a confirmação técnica abaixo: “{declaracao_temperatura(_tl, lambda a, b: a)}” Se a curva ainda "
                      "não estiver disponível, não há problema: mantemos a premissa conservadora do estudo e atualizamos o projeto assim que "
                      "recebermos os dados de vocês.",
                      f"We would kindly ask that the quotation includes the module current with inlet air from 0 to {_Tm} °C (5 °C steps) "
                      f"and, if convenient, the technical confirmation below: “{declaracao_temperatura(_tl, lambda a, b: b)}” If the curve "
                      "is not available yet, that is no problem: we will keep the conservative assumption of our study and update the "
                      "design as soon as we receive your data."))],
              [P(T(L, "Uma breve confirmação por e-mail é suficiente para nós.",
                      "A short confirmation by e-mail is perfectly sufficient for us."))]]
        _tq = Table(_q, colWidths=[170 * mm])
        _tq.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#1F3A5F")),
                                 ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#fde8e8")),
                                 ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5)]))
        st += [Spacer(1, 5 * mm), _tq]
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
    st.append(P(T(L, "2. Normas aplicáveis e precedência", "2. Applicable standards and precedence"), sH1))
    st.append(tab([T(L, "Norma", "Standard"), T(L, "Aplicação", "Application")],
                  [[n, en if L == "en" else pt] for n, en, pt in NORMAS], [50, 120]))
    st.append(P(T(L, "Precedência: (1) requisitos legais e de segurança aplicáveis no Brasil (NR-10, NBR 5410); (2) as normas desta "
                     "tabela; (3) o manual de instalação e os desenhos do fabricante dos módulos, para tudo que diz respeito ao módulo. "
                     "Quando dois documentos divergirem, registramos a divergência na lista de pontos em aberto e decidimos juntos.",
                  "Precedence: (1) legal and safety requirements applicable in Brazil (NR-10, NBR 5410); (2) the standards in this table; "
                  "(3) the module manufacturer's installation manual and drawings, for everything concerning the module. Where two "
                  "documents differ, the difference is recorded in the open-points list and decided together."), sS))
    # ---------------- 3 local
    st.append(P(T(L, "3. Condições do local e da instalação", "3. Site and installation conditions"), sH1))
    _an = (((res.get("estudo_hf") or {}).get("termico") or {}).get("anual") or {})      # v1.50.0 (REQ-ATV-020)
    _pr, _st = _an.get("principal") or {}, _an.get("stat") or {}
    _clim = (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada"
    loc = [[T(L, "Temperatura de projeto do ar (entrada dos módulos)", "Design air temperature (module inlet)"),
            f"{ped.amb_c:g} °C" if _clim or not _pr else
            T(L, f"varia com o ar externo (sala não climatizada): > {_pr['Ta_max']:g} °C em {_pr['h_fora']} h/ano, máx. ≈ {_pr['T_ar_max']:.0f} °C "
                 "(ano típico – estudo ATP, seção 3.5)",
                 f"varies with the outdoor air (room not air-conditioned): > {_pr['Ta_max']:g} °C for {_pr['h_fora']} h/year, max ≈ "
                 f"{_pr['T_ar_max']:.0f} °C (typical year – ATP study, section 3.5)")],
           [T(L, "Temperatura externa máxima", "Maximum outdoor temperature"),
            f"{ped.temp_externa_max_c:g} °C" if not _st.get("tbs_04") else
            T(L, f"TBS de projeto 0,4 % = {_st['tbs_04']:.1f} °C, calculada do ano típico ({_an['clima']['local']}; a estação não "
                 "tem tabela do ASHRAE Handbook, sem extremos de retorno)",
                 f"design dry bulb 0.4 % = {_st['tbs_04']:.1f} °C, calculated from the typical year ({_an['clima']['local']}; the station "
                 "has no ASHRAE Handbook table, no return-period extremes)") if _st.get("ext_20anos") is None else
            T(L, f"TBS de projeto 0,4 % = {_st['tbs_04']:.1f} °C; máxima anual média {_st['ext_max_media']:.1f} °C; retorno 20 anos "
                 f"{_st['ext_20anos']:.1f} °C ({_an['clima']['local']}, ASHRAE 2025)",
                 f"design dry bulb 0.4 % = {_st['tbs_04']:.1f} °C; mean annual extreme {_st['ext_max_media']:.1f} °C; 20-year return "
                 f"{_st['ext_20anos']:.1f} °C ({_an['clima']['local']}, ASHRAE 2025)")],
           [T(L, "Altitude", "Altitude"), f"{ped.altitude_m:g} m"],
           [T(L, "Sala", "Room"), (traduzir({"climatizada": "sala climatizada", "ventilada": "sala ventilada"}.get(ped.sala, ped.sala), L)
            if ped.sala != "abrigada" else T(L, "ABRIGADA, não climatizada – subestação grande, pé-direito alto",
                                               "SHELTERED, not air-conditioned – large substation, high ceiling"))
            + (T(L, " – ar-condicionado N+1", " – air conditioning N+1") if _clim and getattr(ped, "ac_redundante", False) else "")],
           [T(L, "Poeira / condensação", "Dust / condensation"), f"{traduzir(ped.poeira, L)} / " + (T(L, "sim", "yes") if ped.umidade_condensacao else T(L, "não", "no"))],
           [T(L, "Grau de proteção do painel", "Panel degree of protection"), traduzir(pn.get("ip", "IP20/21"), L)],
           [T(L, "Entrada de cabos", "Cable entry"), T(L, "por baixo", "bottom") if ped.entrada_cabos == "baixo" else T(L, "por cima", "top")],
           [T(L, "Afastamentos mínimos", "Minimum clearances"), T(L, "frente ≥ {:.0f} mm, trás ≥ {:.0f} mm, acima ≥ {:.0f} mm (ar e retirada de módulo)",
                                                                   "front ≥ {:.0f} mm, rear ≥ {:.0f} mm, above ≥ {:.0f} mm (air and module removal)").format(
               *[1000 * __import__("fsen.instalacao_local", fromlist=["_v"])._v(k) for k in ("frente_m", "tras_m_acesso", "acima_m")])]]
    st.append(tab([T(L, "Grandeza", "Parameter"), T(L, "Valor", "Value")], loc, [80, 90]))
    req = dict(getattr(ped, "requisitos_cliente", {}) or {})
    if req:
        st.append(P(T(L, "Requisitos do cliente (especificação / RFQ)", "Client requirements (specification / RFQ)"), sH2))
        lr = []
        for k_, v_ in req.items():
            val, fon = (v_[0], v_[1] if len(v_) > 1 else "") if isinstance(v_, (list, tuple)) else (v_, "")
            if L == "en" and _REQ_SO_LOCAL.search(str(k_)):     # v1.53.1 (auditoria 2, achado 18): requisito da obra/instalação,
                continue                                        # não do fabricante (janela, ART, folha do proponente, prazo de obra)
            if L == "en":
                val = re.sub(r"\s*\((?:licenças|licences)[^)]*\)", "", str(val))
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
    obs = [_reservas_2alim(x, pn) for x in ((getattr(ped, "unifilar_cliente", {}) or {}).get("pendencias") or [])]
    if L == "en":                    # v1.53.1 (auditoria RFQ, achado 31): o pacote EN vai ao fabricante – fora as condições do cliente
        obs = [x for x in obs if not _SO_CLIENTE.search(str(x))]       # que não mudam o módulo (QGBT, medidor, enchente, medição)
    if obs:
        st.append(P(T(L, "Divergências e lacunas nos documentos de campo", "Discrepancies and gaps in the field documents"), sH2))
        for k_, o_ in enumerate(obs, 1):
            st.append(P(f"{k_}. {traduzir(o_, L)}"))
            hp.append(T(L, "Campo: ", "Field: ") + traduzir(o_, L))
    st.append(P(T(L, f"Curto-circuito no barramento (IEC 60909-0:2016): Ik3 máx. = {(rd.get('Ik_iec_a') or rd.get('Isc_a', 0)) / 1000:.1f} kA "
                     f"com c_max {rd.get('c_max', 1.1):g} (disjuntores); sem o fator c = {rd.get('Isc_a', 0) / 1000:.1f} kA, base da "
                     f"Isc/IL = {nec.get('isc_il', 0):.1f} da IEEE 519.",
                  f"Busbar short circuit (IEC 60909-0:2016): Ik3 max = {(rd.get('Ik_iec_a') or rd.get('Isc_a', 0)) / 1000:.1f} kA "
                  f"with c_max {rd.get('c_max', 1.1):g} (breakers); without factor c = {rd.get('Isc_a', 0) / 1000:.1f} kA, basis of the "
                  f"IEEE 519 Isc/IL = {nec.get('isc_il', 0):.1f}.")
                 + ((" " + T(L, (nec.get("classe") or {}).get("motivo", ""), "Isc/IL close to a Table 2 boundary: the stricter class "
                    f"is applied (TDD {(nec.get('classe') or {}).get('tdd', 0):g} %).")) if (nec.get("classe") or {}).get("severa") else ""), sN))
    # ---------------- 5 medições
    st.append(PageBreak())
    from .ativo_medicao import usa_medicao
    um = usa_medicao(ped)                          # v1.48.2: 'Dados de placa' → medição descartada, não entra no projeto
    _so_proj = (L == "en" and not um)              # v1.53.1 (auditoria RFQ, M19): ao fabricante só o espectro de projeto
    st.append(P(T(L, "5. Medições de campo", "5. Design current spectrum" if _so_proj else "5. Field measurements"), sH1))
    if not um and not _so_proj:
        st.append(P(T(L, "A medição de campo NÃO foi usada neste projeto: a base da carga são os dados de placa (lista de cargas e "
                         "tipo de conversor).", "The field measurement was NOT used in this design: the load basis is the "
                         "nameplate data (load list and converter type).")
                    + (" " + T(L, "Motivo: ", "") + traduzir((ped.origem_dados or {}).get("base_carga", ""), L) if L != "en" else ""), sN))
        if L != "en":                              # v1.53.1 (auditoria 2, achado 18): nova medição é assunto do cliente
            hp.append(T(L, "Medição: nova medição classe A (IEC 61000-4-30) com todas as cargas em operação antes de fabricar",
                        "Measurement: new class A measurement (IEC 61000-4-30) with all loads running before manufacturing"))
    if not getattr(ped, "scc_rede_mva", 0):                     # v1.50.0: Isc/IL só pelo trafo – faixa da IEEE 519 a confirmar
        hp.append(T(L, f"Rede: nível de curto-circuito da concessionária no ponto de entrega – Isc/IL = {nec.get('isc_il', 0):.1f} foi "
                       "calculado só pelo trafo; se a Isc/IL real ficar < 20, o limite de TDD da IEEE 519-2022 tab. 2 passa de 8 % para 5 %",
                       f"Grid: utility short-circuit level at the point of delivery – Isc/IL = {nec.get('isc_il', 0):.1f} was computed from the "
                       "transformer only; if the real Isc/IL is < 20, the IEEE 519-2022 Table 2 TDD limit changes from 8 % to 5 %"))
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
    if not _so_proj:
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
    if _so_proj:
        st.append(tab(["h", "Design (A)", "% I1", "Compensated (A)", "Residual (A)"], [[r_[0], r_[3], r_[4], r_[5], r_[6]] for r_ in lin],
                      [16, 30, 24, 34, 30]))
    else:
        st.append(tab(["h", T(L, "Informado (A)", "Input (A)"), T(L, "Medido orig. (A)", "Measured orig. (A)"),
                       T(L, "Projeto (A)", "Design (A)"), "% I1", T(L, "Compensado (A)", "Compensated (A)"),
                       T(L, "Residual (A)", "Residual (A)"), T(L, "Tensão (% U1)", "Voltage (% U1)")], lin, [12, 22, 24, 22, 16, 26, 24, 24]))
    st.append(P(T(L, f"I1 (fundamental de projeto) = {I1:.0f} A; THDi de projeto = {cg.get('thdi', 0):.1f} %. Base da carga: "
                     f"{traduzir(ped.base_carga, L)} – {traduzir((ped.origem_dados or {}).get('base_carga', ''), L)}",
                  f"I1 (design fundamental) = {I1:.0f} A; design THDi = {cg.get('thdi', 0):.1f} %. Load basis: "
                  f"{traduzir(ped.base_carga, L)} – {traduzir((ped.origem_dados or {}).get('base_carga', ''), L)}"), sS))
    if not hv and not _so_proj:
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
          [T(L, "Transformador / Ik3 no barramento", "Transformer / Ik3 at busbar"), f"{ped.trafo_txt}, Z {ped.trafo_z_pct:g} % / "
           + T(L, f"Ik3 máx. {(rd.get('Ik_iec_a') or rd.get('Isc_a', 0)) / 1000:.1f} kA (IEC 60909-0, c 1,1); Isc {rd.get('Isc_a', 0) / 1000:.1f} kA (base da Isc/IL)",
               f"Ik3 max {(rd.get('Ik_iec_a') or rd.get('Isc_a', 0)) / 1000:.1f} kA (IEC 60909-0, c 1.1); Isc {rd.get('Isc_a', 0) / 1000:.1f} kA (Isc/IL basis)")],
          [T(L, "Cargas", "Loads"), "; ".join(f"{int(c.get('qtd', 1))} × {c.get('kw', 0):g} kW {nome_carga(c.get('tipo', ''), L)}" for c in ped.cargas) or CONF[L]],
          [T(L, "Corrente fundamental de projeto", "Design fundamental current"), f"{I1:.0f} A"],
          [T(L, "Espectro de corrente (A)", "Current spectrum (A)"), ", ".join(f"h{h}: {float(harm_proj[h]):.0f}" for h in sorted(harm_proj, key=int))],
          [T(L, "Funções", "Functions"), T(L, "harmônicas", "harmonics") + (T(L, " + reativo", " + reactive") if ped.corrigir_fp else "")
           + (T(L, " + desequilíbrio", " + unbalance") if ped.compensar_deseq else "")],
          [T(L, "Meta", "Target"), f"TDD ≤ {nec.get('tdd_lim', 0):g} % (IEEE 519, Isc/IL {nec.get('isc_il', 0):.1f})"
           + (f"; THDi ≤ {ped.thdi_alvo_pct:g} %" if ped.thdi_alvo_pct else "") + (f"; PF ≥ {ped.fp_alvo:g}" if ped.corrigir_fp else "")],
          [T(L, "Corrente de compensação requerida", "Required compensation current"),
           f"{nec.get('I_req', 0):.0f} A × {T(L, 'margem', 'margin')} {ped.margem:g} = {nec.get('I_proj', 0):.0f} A"],
          [T(L, "Seleção proposta", "Proposed selection"), f"{esc.get('n', 0)} × {mod.get('modelo', '')} ({esc.get('n_necessario', 0)} + "
           f"{esc.get('n_reserva', 0)} " + (T(L, 'redundante, N+1 ativo, todos ligados', 'redundant, active N+1, all running') if esc.get('n_reserva')
                                         else T(L, 'de reserva, todos ligados', 'spare, all running')) + ") = "
           f"{esc.get('I_total', 0):.0f} A {T(L, 'nominal', 'rated')}, {esc.get('n_sistemas', 1)} "
           + (T(L, "sistema", "system") if int(esc.get("n_sistemas", 1) or 1) == 1 else T(L, "sistemas", "systems"))],
          [T(L, "Posição dos TC", "CT position"), traduzir(tcd.get("local", ""), L)],
          [(T(L, "TC principal / auxiliares", "Main / auxiliary CTs") if tcd.get("auxiliar") else T(L, "TC principal", "Main CTs")),
           f"{tcd.get('qtd', 3)} × {tcd.get('relacao', '')} cl. {tcd.get('classe', '')}"
           + (f" + {tcd.get('qtd_aux')} × {tcd.get('relacao_aux')}" if tcd.get("auxiliar") else "")],
          [T(L, "Condições", "Conditions"), (f"{ped.amb_c:g} °C, " if not _tl else
           T(L, f"{ped.amb_c:g} °C nominal; ar no local {_tl['ar_min']:.0f} … {_tl['ar_max']:.0f} °C (capa e estudo ATP 3.5), ",
                f"{ped.amb_c:g} °C rated; site inlet air {_tl['ar_min']:.0f} … {_tl['ar_max']:.0f} °C (cover and ATP study 3.5), "))
           + f"{ped.altitude_m:g} m, " + traduzir(pn.get("ip", ""), L)],
          [T(L, "Montagem", "Mounting"), T(L, "módulos em rack, gabinete autoportante (montadora local), ar frente → trás",
                                            "rack modules, free-standing enclosure (local assembler), front → rear airflow")]]
    st.append(tab([T(L, "Dado", "Data"), T(L, "Valor", "Value")], fd, [60, 110]))
    perg = [T(L, "Confirmar que a seleção atende o espectro e a meta acima, com a temperatura e a altitude do local.",
              "Confirm the selection meets the spectrum and target above at the site temperature and altitude."),
            (T(L, "Confirmar a ligação do jogo de TC só no módulo mestre e a CAN entre os módulos (pinagem, cabo, terminação, endereços); "
                  "carga máxima em VA da entrada de TC do mestre.",
               "Confirm the CT set connected only to the master unit and the CAN link between the modules (pinout, cable, termination, "
               "addressing); maximum VA burden of the master CT input.") if (esc.get("modulo") or {}).get("tc_so_mestre") else None),
            (None if (esc.get("modulo") or {}).get("tc_so_mestre") else
             T(L, f"Confirmar se os {esc.get('n', 0)} módulos podem operar num único laço de TC (um sistema) ou se precisam ser divididos; coeficiente de compensação e endereços.",
              f"Confirm whether the {esc.get('n', 0)} modules can run on a single CT loop (one system) or must be split; compensation coefficient and addressing.")),
            (None if (esc.get("modulo") or {}).get("tc_so_mestre") else T(L, "Confirmar o esquema dos TC auxiliares (relação, oposição de polaridade) e a carga máxima em VA da entrada de TC do módulo.",
               "Confirm the auxiliary CT scheme (ratio, opposite polarity) and the maximum VA burden of the module CT input.")
             if tcd.get("auxiliar") else      # v1.49.7 (auditoria E1): sem TC auxiliar – um jogo de TC passando por todos os módulos
             T(L, "Confirmar o laço único de TC passando por todos os módulos (" + traduzir(tcd.get("posicao_txt", ""), L)
               + ") e a carga máxima em VA do laço.",
               "Confirm the single CT loop through all modules (" + traduzir(tcd.get("posicao_txt", ""), "en")
               + ") and the maximum VA burden of the loop.")),
            (T(L, "Informar vazão de ar, perdas e peso reais do módulo; fusível interno do módulo (corrente, tipo, I²t) e aceite de UM "
                  "disjuntor geral por gabinete sem disjuntor por módulo; seção de cabo.",
               "State actual module airflow, losses and weight; internal fuse of the module (rating, type, I²t) and acceptance of ONE "
               "main breaker per group of modules with no breaker per module; cable size.")
             if not (pn.get("protecao") or {}).get("por_modulo", True) else
             T(L, "Informar vazão de ar, perdas e peso reais do módulo; recomendação de disjuntor/fusível por módulo e seção de cabo.",
               "State actual module airflow, losses and weight; recommended breaker/fuse per module and cable size.")),
            T(L, "Informar a posição dos bornes de sinal do módulo e o torque dos bornes de força.",
              "State the position of the module signal terminals and the torque of the power terminals.")]
    _ng = sum(1 for c_ in (pn.get("colunas") or []) if c_.get("tipo") == "modulos")     # v1.50.0: IHM por gabinete
    if _ng > 1:
        _kp = -(-int(esc.get("n", 0) or 0) // _ng)
        perg.append(T(L, f"Propomos uma IHM por gabinete ({_ng} IHMs): cada IHM comanda os módulos do seu gabinete pela RS485-1 e o "
                         "supervisório do cliente lê todas as IHMs pela RS485-2 (Modbus RTU) ou Ethernet, cada uma num endereço, sem ligar "
                         "uma IHM na outra. Está correto? Se precisarem ser ligadas, por qual porta, protocolo e cabo? Se uma IHM falhar, "
                         "os módulos desse gabinete continuam compensando?",
                      f"We propose one HMI per cabinet ({_ng} HMIs): each HMI controls the modules of its own cabinet through RS485-1 "
                      "and the customer's BMS reads all HMIs through RS485-2 (Modbus RTU) or Ethernet, each at its own address, without "
                      "linking the HMIs together. Is this correct? If they must be linked, through which port, protocol and cable? If one "
                      "HMI fails, do the modules of that cabinet keep compensating?"))
        perg.append(T(L, f"Confirmar {_kp} módulos por gabinete 800 × 800 × 2200 como a quantidade recomendada para este modelo (ventilação).",
                      f"Confirm {_kp} modules per 800 × 800 × 2200 cabinet as the recommended quantity for this model (cooling)."))
    if str((esc.get("modulo") or {}).get("tecnologia") or "IGBT") == "SiC":      # v1.51.0 (REQ-ATV-028): perguntas do SiC
        for _pt, _en in [('Módulo SiC em paralelo: pelo comparativo, os módulos falam pela CAN e o TC entra só no módulo mestre. Confirme a pinagem, o cabo, a terminação e o comprimento máximo da CAN, inclusive entre gabinetes, e como fica a IHM nesse arranjo (uma por gabinete ou uma para todos).', 'SiC modules in parallel: per your comparison, the modules communicate over CAN and the CT goes only to the master unit. Please confirm the CAN pinout, cable, termination and maximum length, including between cabinets, and the HMI arrangement (one per cabinet or one for all).'), ('A brochura SiC Edge (pág. 3) indica mais de 8 módulos de 150 A num gabinete 800 × 800 × 2200: confirme o máximo por gabinete e por IHM para este modelo SiC e a vazão de ar do módulo.', 'Your SiC Edge brochure (p. 3) states more than eight 150 A units in one 800 × 800 × 2200 cabinet: please confirm the maximum per cabinet and per HMI for this SiC model and the module airflow.'), ('Envie o manual do E-AHF/E-SVG e a curva de corrente × temperatura do ar de 0 a 55 °C (a partir de qual temperatura reduz e quanto).', 'Please send the E-AHF/E-SVG manual and the current × inlet air temperature curve from 0 to 55 °C (from which temperature it derates and how much).'), ('Sistema 380 V 60 Hz 3 fios (3P3W): confirme que o mesmo módulo é ajustado para 3P3W no software (a cotação diz 3P4W).', '380 V 60 Hz 3-wire system (3P3W): please confirm the same module is set to 3P3W by software (the quotation states 3P4W).'), ('Há instalações do SiC em operação que possam servir de referência?', 'Are there SiC installations in operation that we could use as a reference?')]:
            perg.append(T(L, _pt, _en))
    st.append(P(T(L, "Perguntas ao fabricante", "Questions to the manufacturer"), sH2))
    perg = [x for x in perg if x and not str(x).startswith(("SiC modules in parallel", "Módulo SiC em paralelo"))]   # v1.52.0
    if L == "en":                    # v1.53.1 (auditoria RFQ, achado 31): o pacote EN vai com o RFQ – uma lista só, separada em A/B
        st.append(P("All questions to the manufacturer are consolidated in the RFQ: part A (needed to quote) and part B (detailed "
                    "design, after the order). They are not repeated in this document or in its hold points."))
    else:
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
    # v1.50.0 (auditoria 23/12/2026): reconciliação das correntes e capacidade N / N−1 × temperatura do ar
    _sg = (res.get("estudo_hf") or {}).get("sugestao") or {}
    _cg = res.get("carga") or {}
    _In = float(mod.get("corrente_a") or 0)
    if _sg and _In:
        from . import atp_ativo as _AT
        st.append(P(T(L, "Reconciliação das correntes do projeto", "Reconciliation of the project currents"), sH2))
        _rc = [[T(L, "Corrente", "Current"), "A", T(L, "O que é / como se obtém", "What it is / how it is obtained")]]
        if _cg.get("Ih"):
            _rc.append([T(L, "Harmônica total da carga", "Total load harmonic current"), f"{_cg['Ih']:.0f}",
                        T(L, f"√Σ Ih² do espectro de projeto (THDi {_cg.get('thdi', 0):.1f} % × I1 {_cg.get('I1', 0):.0f} A)",
                          f"√Σ Ih² of the design spectrum (THDi {_cg.get('thdi', 0):.1f} % × I1 {_cg.get('I1', 0):.0f} A)")])
        _rc.append([T(L, "A compensar (espectral)", "To be compensated (spectral)"), f"{nec.get('I_req', 0):.0f}",
                    T(L, "√(I_harm² + I_q² + I_deseq²): só a parte acima do limite da IEEE 519 em cada ordem",
                      "√(I_harm² + I_q² + I_unbal²): only the share above the IEEE 519 limit at each order")])
        _rc.append([T(L, "Projeto espectral", "Spectral design"), f"{nec.get('I_proj', 0):.0f}",
                    T(L, f"a compensar × margem {ped.margem:g}", f"to be compensated × margin {ped.margem:g}")])
        _rc.append([T(L, "Pior caso do estudo ATP (governa)", "ATP study worst case (governs)"), f"{_sg['I']:.0f}",
                    T(L, f"corrente que o filtro precisa entregar no domínio do tempo (caso {_sg.get('caso', '')})",
                      f"current the filter must deliver in the time domain (case {_sg.get('caso', '')})")])
        _rc.append([T(L, "Capacidade instalada", "Installed capacity"), f"{_sg['n_sim'] * _sg['I_mod_ef']:.0f}",
                    T(L, f"{_sg['n_sim']} × {_In:g} A × 0,98 (limite da referência no modelo – PREMISSA) com ar ≤ 40 °C",
                      f"{_sg['n_sim']} × {_In:g} A × 0.98 (reference limit in the model – ASSUMPTION) with inlet air ≤ 40 °C")])
        st.append(tab(_rc[0], _rc[1:], [50, 18, 102]))
        _q = _AT.n1_temperatura(_sg, {"base": {"I_mod": _In}})
        st.append(P(T(L, "Capacidade com N e N−1 módulos × ar na entrada", "Capacity with N and N−1 modules × inlet air"), sH2))
        _ln = [[T(L, "Ar na entrada (°C)", "Inlet air (°C)"), T(L, "Fator (−3 %/°C > 40 °C)", "Factor (−3 %/°C > 40 °C)"),
                T(L, f"{_q['n']} ligados (A)", f"{_q['n']} running (A)"), T(L, f"{_q['n'] - 1} ligados – 1 em falha (A)", f"{_q['n'] - 1} running – 1 failed (A)"),
                T(L, "Necessário (A)", "Needed (A)"), T(L, "Situação", "Status")]]
        for T_, cN, cN1 in _q["linhas"]:
            sit = (T(L, "atende, com redundância", "met, with redundancy") if cN1 >= _q["I"] else
                   T(L, "atende, sem redundância", "met, no redundancy") if cN >= _q["I"] else T(L, "abaixo do necessário", "below the need"))
            _ln.append([f"{T_:g}", f"{cN / (_q['n'] * _In * 0.98):.2f}", f"{cN:.0f}", f"{cN1:.0f}", f"{_q['I']:.0f}", sit])
        st.append(tab(_ln[0], _ln[1:], [24, 30, 26, 34, 24, 32]))
        _tN1 = f"{_q['T_N1']:.1f}" if _q["T_N1"] else "–"
        _tN = f"{_q['T_N']:.1f}" if _q["T_N"] else "–"
        st.append(P(T(L,
            f"Com ar até ≈ {_tN1} °C na entrada, um módulo pode falhar e os outros entregam 100 % do necessário. Entre ≈ {_tN1} °C e "
            f"≈ {_tN} °C a corrente necessária exige os {_q['n']} módulos. A redução de −3 %/°C acima de 40 °C é a regra publicada nos manuais de "
            "filtros ativos do mercado, usada aqui como PREMISSA conservadora até recebermos a curva do fabricante dos "
            "módulos (pergunta B1 – curva corrente × temperatura). A curva real substitui esta tabela.",
            f"With inlet air up to ≈ {_tN1} °C, one module may fail and the others still deliver 100 % of the need. Between ≈ {_tN1} °C "
            f"and ≈ {_tN} °C the required current needs all {_q['n']} modules. The −3 %/°C derating above 40 °C is the rule published "
            "in active-filter manuals on the market, used here as a conservative ASSUMPTION until we receive the module "
            "manufacturer's curve (question B1 – current × temperature curve). The real curve replaces this table."), sS))
    confs = res.get("conferencias") or []
    if L == "en":                                  # v1.53.1 (auditoria 2, achado 18): a medição descartada não vai ao fabricante
        confs = [c_ for c_ in confs if not re.match(r"\s*(Base da carga|Conferência da medição)", str(c_.get("item", "")))]
    st.append(tab([T(L, "Verificação", "Check"), T(L, "Valor", "Value"), T(L, "Limite", "Limit"), T(L, "Resultado", "Result"),
                   T(L, "Referência", "Reference")],
                  [[traduzir(c_.get("item", ""), L), traduzir(c_.get("valor", ""), L), traduzir(c_.get("limite", ""), L),
                    traduzir(c_.get("resultado", ""), L), traduzir(tc_ref_ok(c_.get("ref", ""), esc), L)] for c_ in confs], [34, 34, 34, 18, 50], st_col=3))
    for c_ in confs:
        if str(c_.get("resultado", "")).upper() not in ("OK", "APROVADO"):
            hp.append(T(L, "Verificação: ", "Check: ") + traduzir(f"{c_.get('item')} – {c_.get('valor')} ({tc_ref_ok(c_.get('ref', ''), esc)})", L))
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
                if L == "en" and re.match(r"\s*Energia incidente", str(i["grandeza"])):
                    continue                       # v1.53.1 (auditoria 2, achado 18): energia incidente é da instalação/NR-10, não do fabricante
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
           [T(L, "TC auxiliares", "Auxiliary CTs"),
            (T(L, "não usados (TC só no módulo mestre)", "not used (CTs only at the master module)")      # v1.53.1 (M21)
             if (not tcd.get("auxiliar") and (esc.get("modulo") or {}).get("tc_so_mestre")) else
             (f"{tcd.get('qtd_aux')} × {tcd.get('relacao_aux')}" if tcd.get("auxiliar") else T(L, "não", "no"))
             + (" – " + traduzir((tcd.get("decisao_aux") or {}).get("texto", ""), L) if tcd.get("decisao_aux") else ""))],
           [T(L, "Ligação dos secundários", "Secondary wiring"), traduzir(tcd.get("serie", ""), L)],
           [T(L, "Cabo dos TC", "CT cable"), traduzir(tcd.get("cabo", ""), L)],
           [T(L, "Carga calculada", "Calculated burden"), traduzir(f"{(calc.get('tc') or {}).get('va', 0):.1f} VA → {(calc.get('tc') or {}).get('va_n', '')} VA "
                                                                   f"({(calc.get('tc') or {}).get('secao', '')} mm², {(calc.get('tc') or {}).get('L', '')} m)", L)],
           [T(L, "Referência", "Reference"), traduzir(tc_ref_ok(tcd.get("ref", ""), esc), L)],
           [T(L, "Comunicação", "Communication"), _comunic_txt(L, pn, esc)]]
    st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description")], tcl, [40, 130]))
    # ---------------- 10 painel e ventilação
    st.append(PageBreak())
    st.append(P(T(L, "10. Painel: arranjo rack, ventilação e térmica", "10. Panel: rack arrangement, ventilation and thermal design"), sH1))
    dimm = pn.get("dim_mm") or {}
    # v1.53.1 (auditoria 2, achado 3): posição do geral igual à do 3D – padrão vertical com cabos por baixo = geral EMBAIXO
    _vert = bool((pn.get("arranjo") or {}).get("barramento_vertical"))
    _baixo = _vert and getattr(ped, "entrada_cabos", "baixo") != "cima"
    from . import painel_ativo as PA_
    _2g = PA_.mesmo_gabinete(pn)
    _dj_pt = (("disjuntores gerais" if _2g else "disjuntor geral") + (" embaixo, logo acima do barramento de entrada (cabos por baixo)"
              if _baixo else " no alto, em travessas"))
    _dj_en = (("main breakers" if _2g else "main breaker") + (" at the bottom, just above the incoming busbar (bottom cable entry)"
              if _baixo else " at the top, on cross-members"))
    _mn_pt = ("manoplas" if _2g else "manopla") + (" do geral na parte inferior lisa da porta" if _baixo else " do geral na parte superior")
    _mn_en = ("main breaker handles" if _2g else "main breaker handle") + (" on the lower plain part of the door" if _baixo else " on the upper part")
    pl = [[T(L, "Dimensões (L × A × P)", "Dimensions (W × H × D)"), f"{dimm.get('largura', 0):.0f} × {dimm.get('altura', 0):.0f} (+100 base) × {dimm.get('profundidade', 0):.0f} mm"],
          [T(L, "Gabinetes / colunas", "Cabinets / columns"), str(len(pn.get("colunas") or []))],
          [T(L, "Peso estimado", "Estimated weight"), f"{pn.get('peso_kg', 0):.0f} kg"],
          [T(L, "Construção", "Construction"), T(L, "gabinete autoportante RAL 7035; estrutura rack galvanizada sem placa de montagem: montantes perfurados frente/trás, "
                                                   "módulos em trilhos laterais, orelhas nos montantes (4 × M6 porca gaiola), tampas cegas nos vãos livres; " + _dj_pt,
                                                   "free-standing enclosure RAL 7035; galvanized rack structure without mounting plate: perforated uprights front/rear, "
                                                   "modules on side rails, ears bolted to uprights (4 × M6 cage nuts), blanking plates in empty slots; " + _dj_en)],
          [T(L, "Portas", "Doors"), T(L, "frente: porta superior lisa (com dobradiças) com a IHM" + (", sinaleiros e emergência" if getattr(ped, "comando_externo", False) else " (sem comando externo)")
                                          + "; porta perfurada em frente aos módulos; " + _mn_pt + "; traseira perfurada (saída de ar); rodapé ventilado",
                                          "front: plain upper door (hinged) with the HMI" + (", pilot lights and emergency stop" if getattr(ped, "comando_externo", False) else " (no external control)")
                                          + "; perforated door in front of the modules; " + _mn_en + "; rear perforated (air outlet); ventilated plinth")]]
    st.append(tab([T(L, "Item", "Item"), T(L, "Descrição", "Description")], pl, [40, 130]))
    st.append(P(T(L, "Ventilação e térmica (IEC/TR 60890, manual do fabricante)", "Ventilation and thermal (IEC/TR 60890, manufacturer manual)"), sH2))
    pw = term.get("perdas_w") or {}
    tl = [[T(L, "Perdas – módulos", "Losses – modules"), f"{(pw.get('módulos') if pw.get('módulos') is not None else pw.get('modulos', 0)):.0f} W"],
          [T(L, "Perdas – disjuntores / barramento / comando", "Losses – breakers / busbar / control"), f"{pw.get('disjuntores', 0):.0f} / {pw.get('barramento', 0):.0f} / {pw.get('comando', 0):.0f} W"],
          [T(L, "Perdas totais (carga térmica na sala)", "Total losses (heat load to the room)"), f"{pw.get('total', 0):.0f} W"],
          [T(L, "Vazão por módulo", "Airflow per module"), f"{term.get('vazao_modulo_m3h', 0):.0f} m³/h ({traduzir(term.get('vazao_fonte', ''), L)})"],
          [T(L, "Vazão da coluna mais carregada / total", "Airflow of the most loaded column / total"), f"{term.get('vazao_coluna_m3h', 0):.0f} / {term.get('vazao_total_m3h', 0):.0f} m³/h"],
          [T(L, "Área livre necessária na porta (2 m/s)", "Required door free area (2 m/s)"), f"{term.get('area_livre_m2', 0):.2f} m²"],
          [T(L, f"Área livre disponível (chapa perfurada ≈ {100 * term.get('abertura_perf', 0.45):.0f} %, frente / trás)",
               f"Available free area (perforated sheet ≈ {100 * term.get('abertura_perf', 0.45):.0f} %, front / rear)"),
           f"{term.get('area_porta_frente_m2', term.get('area_porta_m2', 0)):.2f} / {term.get('area_porta_tras_m2', term.get('area_porta_m2', 0)):.2f} m²"],
          [T(L, "Caminho do ar", "Air path"), T(L, "entra pela porta frontal perfurada → ventiladores dos módulos → sai pela porta traseira perfurada; "
                                                  "tampas cegas impedem a recirculação", "enters through the perforated front door → module fans → leaves through the "
                                                  "perforated rear door; blanking plates prevent recirculation")],
          ([T(L, "Sala (ar-condicionado)", "Room (air conditioning)"), f"{term.get('carga_termica_sala_kw', 0):.1f} kW " + T(L, "a remover pelo ar-condicionado da sala", "to be removed by the room air conditioning")]
           if (getattr(ped, "sala", "climatizada") or "climatizada") == "climatizada" else
           [T(L, "Sala (abrigada, não climatizada)", "Room (sheltered, not air-conditioned)"), f"{term.get('carga_termica_sala_kw', 0):.1f} kW "
            + T(L, "liberados na sala a plena carga – saída do ar quente pelo alto ou por duto para fora (seção 3.5 do estudo ATP)",
                "released into the room at full load – hot air out at high level or ducted outside (ATP study, section 3.5)")])]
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
    if bom and not getattr(ped, "marca_oculta", False):        # v1.53.1 (auditoria RFQ, achado 6): a planilha do esquema é a da
        _m = (res.get("escolha") or {}).get("modulo") or {}    # montadora (sem a marca); no documento ao fabricante volta o real
        _fab, _mod = str(getattr(ped, "fabricante", "") or ""), str(_m.get("modelo") or "")
        _neu = (f"SVG {float(_m.get('kvar') or 0):g} kvar" if str(_m.get("familia", "")).upper() == "SVG" and _m.get("kvar")
                else f"{_m.get('familia', 'AHF')} {float(_m.get('corrente_a') or 0):g} A")
        def _dm(t):
            t = str(t or "")
            if not (_fab and _mod):
                return t
            t = re.sub(r"\bElectric\s+" + re.escape(_neu) + r"\b", f"{_fab} {_mod}", t)
            t = re.sub(r"\(Electric\)", f"({_fab})", t)
            return _mod if t.strip() == _neu else (_fab if t.strip() == "Electric" else t)
        bom = [[r[0], r[1], _dm(r[2]), _dm(r[3]), _dm(r[4]), r[5], r[6], r[7]] for r in bom]
    if bom:
        st.append(P(T(L, "Lista de material", "Bill of materials"), sH2))
        st.append(tab(["#", "Tag", T(L, "Descrição", "Description"), T(L, "Fabricante", "Make"), T(L, "Código", "Code"), T(L, "Qtd", "Qty"),
                       T(L, "Grupo", "Group")], [[str(r[0]), str(r[1]), traduzir(r[2], L), str(r[3] or ""), traduzir(r[4] or "", L), str(r[5]),
                                                  traduzir(r[7] or "", L)] for r in bom], [8, 18, 66, 22, 24, 10, 22]))
        if any(str(r[4] or "").lower().startswith("a cotar") for r in bom):
            hp.append(T(L, "Lista de material: itens de fornecimento local (Brasil) – marca/código a definir pela Electric",
                        "Bill of materials: local-supply items (Brazil) – make/code to be defined by Electric"))
    # ---------------- 12 montagem e ensaios
    st.append(P(T(L, "12. Montagem, ensaios e comissionamento", "12. Assembly, tests and commissioning"), sH1))
    ens = [T(L, "Montagem do rack e dos módulos conforme o anexo F (detalhe) e o manual do fabricante; torque dos bornes conforme o fabricante.",
             "Rack and module assembly per annex F (detail) and the manufacturer manual; terminal torque per manufacturer."),
           T(L, "FAT (montadora, IEC 61439-1 §11): inspeção visual, fiação ponto a ponto contra o DE/PARA, continuidade do PE, isolamento e tensão aplicada SEM os módulos ligados" + (", funcionamento do comando, sinalização e emergência." if getattr(ped, "comando_externo", False) else ", IHM ligada aos módulos (RS485) e comunicação com o supervisório."),
             "FAT (assembler, IEC 61439-1 §11): visual inspection, point-to-point wiring against the cross-reference, PE continuity, insulation and dielectric test WITHOUT modules connected" + (", control, signalling and emergency stop function." if getattr(ped, "comando_externo", False) else ", HMI linked to the modules (RS485) and communication to the supervisory system.")),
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

    # ---------------- 14 base técnica e rastreabilidade (v1.50.0, REQ-ATV-021)
    st.append(PageBreak())
    st.append(P(T(L, "14. Base técnica e rastreabilidade de cada valor do projeto",
                     "14. Technical basis and traceability of every design value"), sH1))
    st.append(P(T(L, "Esta tabela lista o que FOI USADO nos cálculos e simulações deste documento (não é lista de referência). Cada valor tem a sua origem declarada: NORMA (cláusula), DADO (estatístico ou medido, com a "
                     "fonte), FABRICANTE (manual e página) ou PREMISSA (decisão de engenharia ainda não confirmada). Toda PREMISSA traz o "
                     "limite conservador que a cobre ou o ensaio que a confirma. Agradecemos se o fabricante dos módulos puder apontar, de "
                     "preferência antes da cotação, qualquer item que veja de forma diferente.",
                     "This table lists what WAS USED in the calculations and simulations of this document (it is not a reference list). Every value has its origin declared: STANDARD (clause), DATA (statistical or measured, with "
                     "its source), MANUFACTURER (manual and page) or ASSUMPTION (engineering decision not yet confirmed). Every ASSUMPTION "
                     "states the conservative bound that covers it or the test that confirms it. We would be grateful if the module "
                     "manufacturer could point out, preferably before quoting, any item it sees differently.")))
    st += base_tecnica(ped, res, L, T, P, tab, sH2)

    def rodape(c, d):
        c.saveState()
        c.setFont("Helvetica", 7)
        c.drawString(15 * mm, 8 * mm, f"MDD-{cod} rev. 0 – {ped.cliente} – {tit_doc}")
        c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"{T(L, 'pág.', 'page')} {d.page}")
        c.restoreState()
    try:                                                     # v1.50.0: retrato para o RFQ no padrão RTM-QEE (fsen/rtm_rfq.py)
        from . import rtm_rfq as _RR
        _RR.ULTIMO[L] = _RR.snapshot(st)
    except Exception as _ex:                                 # noqa: BLE001
        log(f"   (retrato do mestre para o padrão RTM não feito: {_ex})")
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
_DEC_PT = re.compile(r"(?<![\d.,§/\-\w=\"'#:])(\d+)\.(\d+)(?![\d.])")


def virgula_pt(t):
    """v1.53.1 (auditoria RFQ, achado 24): desenhos em PT com vírgula decimal ('55.2 kA' → '55,2 kA'); versões (v1.53.0),
    normas (IEC 61000-2-2), seções (§10.10), códigos com hífen/barra (150-0.4) e datas ficam como estão."""
    if not isinstance(t, str) or "." not in t:
        return t
    def _fica(m):
        a, d = t[:m.start()], t[m.end():]
        return bool(_REF_PT.search(a[-14:]) or (m.group(0) in ("8.8", "10.9", "12.9") and re.search(r"class[e]?\s*$", a[-8:], re.I))
                    or (re.fullmatch(r"(?:\s|<[^>]*>)*", a) and re.match(r"\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ]", d))      # título de seção
                    or re.search(r"(?:\bver|\bGB|§[\d.]+\s*[–-])\s*$", a) or "Micrologic" in a[-28:]
                    or (len(m[2]) == 3 and m[1] != "0" and re.match(r" (?:BTU|m³/h)", d)))                # milhar
    return _DEC_PT.sub(lambda m: m.group(0) if _fica(m) else f"{m[1]},{m[2]}", t)


def virgula_txt(t):
    """v1.64.0: vírgula decimal em texto corrido PT (RESUMO.md, memorial, consulta) – como virgula_pt, mas o milhar com ponto
    ('1.600 kW', '2.498 m³/h') fica: 3 casas depois do ponto com parte inteira diferente de 0 é milhar."""
    if not isinstance(t, str) or "." not in t:
        return t
    return "\n".join(_DEC_PT.sub(lambda m: m.group(0) if ((len(m[2]) == 3 and m[1] != "0") or re.search(r"\bGB\s*$", m.string[:m.start()])) else f"{m[1]},{m[2]}", virgula_pt_milhar(x)) for x in t.split("\n"))


def virgula_pt_milhar(x):
    """Protege o milhar ('1.600') antes de virgula_pt e devolve com o ponto."""
    p = re.sub(r"(?<![\d.,])([1-9]\d{0,2})\.(\d{3})(?![\d])", "\\1\uE0FF\\2", x)
    return virgula_pt(p).replace("\uE0FF", ".")


# números de seção/item/tabela/figura/norma ficam com ponto ("seção 3.5", "NBR 5410 6.2", "tab. B.52")
_REF_PT = re.compile(r"(?:seç(?:ão|ões)|section|subseção|item|itens|tab\.|tabela|figura|fig\.|anexo|cláusula|capítulo|Micrologic|fio|fios|borne|condutor|NR-\d+|NBR \d+|IEC \d+(?:-\d+)*) $",
                     re.I)


class traduzindo:
    """Contexto: todo texto desenhado por matplotlib (unifilar, esquema QElectroTech renderizado) e por reportlab (painel 2D/3D,
    etiquetas) passa por traduzir() – os geradores dos desenhos não mudam; só a versão EN dos PDFs é gerada dentro deste contexto."""

    def __init__(self, lang="en"):
        self.lang = lang
        self.orig = []

    def __enter__(self):
        if self.lang not in ("en", "pt", "pt_par"):     # pt_par: PT com Paragraph (documento mestre PT)
            return self
        global LANG_ATIVO
        if self.lang == "en":
            LANG_ATIVO = "en"
        import matplotlib.text as mt
        from reportlab.pdfgen import canvas as rc
        from reportlab.platypus import paragraph as rp
        from reportlab.pdfgen import textobject as rt
        lg = "pt" if self.lang == "pt_par" else self.lang
        cv = (lambda t_: traduzir(t_, lg)) if lg == "en" else virgula_pt     # v1.53.1 (auditoria, achado 24): PT = vírgula decimal

        def p_draw(orig):
            def draw(self_, renderer):
                t0 = self_._text
                try:
                    if t0:
                        self_._text = cv(t0)
                    return orig(self_, renderer)
                finally:
                    self_._text = t0
            return draw

        def p_str(orig, pos):
            def f(self_, *a, **k):
                a = list(a)
                if len(a) > pos and isinstance(a[pos], str):
                    a[pos] = cv(a[pos])
                return orig(self_, *a, **k)
            return f

        def p_par(orig):
            def f(self_, text, *a, **k):
                return orig(self_, cv(text) if isinstance(text, str) else text, *a, **k)
            return f
        alvos = [(mt.Text, "draw", p_draw)]
        for nome in ("drawString", "drawRightString", "drawCentredString", "drawAlignedString"):
            if hasattr(rc.Canvas, nome):
                alvos.append((rc.Canvas, nome, lambda o: p_str(o, 2)))
        alvos.append((rt.PDFTextObject, "textLine", lambda o: p_str(o, 0)))
        alvos.append((rt.PDFTextObject, "textOut", lambda o: p_str(o, 0)))
        if lg == "en" or self.lang == "pt_par":                  # no PT o Paragraph fica de fora (marcação <font size="8.5"> não pode virar vírgula)
            alvos.append((rp.Paragraph, "__init__", p_par))
        for cls, nome, fab in alvos:
            o = getattr(cls, nome)
            self.orig.append((cls, nome, o))
            setattr(cls, nome, fab(o))
        return self

    def __exit__(self, *exc):
        global LANG_ATIVO
        LANG_ATIVO = "pt"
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
                for _k, _t in (("painel3d_pdf", "Panel 3D"), ("painel2d_pdf", "Panel 2D assembly")):   # v1.53.1 (auditoria 4):
                    try:                                                          # metadados do PDF EN em inglês
                        import fitz as _fz
                        _d = _fz.open(out[_k])
                        _md = dict(_d.metadata or {})
                        _md.update(title=f"{_t} {cod}", author="Electric Service – Engineering", subject=f"{_t} {cod}")
                        _d.set_metadata(_md)
                        _d.saveIncr()
                        _d.close()
                    except Exception:                                             # noqa: BLE001
                        pass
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



# ------------------------------------------------------------------ v1.50.0 (REQ-ATV-021): base técnica / rastreabilidade
def base_tecnica(ped, res, L, T, P, tab, sH2=None):
    """Tabela 'valor → fonte → classificação → como é coberto', por disciplina. Só fontes reais: norma com cláusula, arquivo de
    dados, manual com página. O que não tem fonte é PREMISSA e diz o limite conservador ou o ensaio que fecha."""
    nec = res.get("necessidade") or {}
    ehf = res.get("estudo_hf") or {}
    an = ((ehf.get("termico") or {}).get("anual")) or {}
    pr, st_ = an.get("principal") or {}, an.get("stat") or {}
    cv = (an.get("variantes") or {}).get("ventilada_20a|constante") or (an.get("variantes") or {}).get("ventilada|constante") or {}
    N, D, F, PR = T(L, "NORMA", "STANDARD"), T(L, "DADO", "DATA"), T(L, "FABRICANTE", "MANUFACTURER"), T(L, "PREMISSA", "ASSUMPTION")
    secoes = []
    el = [
        (T(L, "Limites de distorção na rede", "Grid distortion limits"),
         f"TDD ≤ {nec.get('alvo_thd', 0):g} %; THDv ≤ 8 %", "IEEE Std 519-2022, " + T(L, "tab. 1 (tensão ≤ 1 kV) e tab. 2 (corrente, por Isc/IL)",
         "Table 1 (voltage ≤ 1 kV) and Table 2 (current, by Isc/IL)"), N, T(L, "medição antes/depois no comissionamento (seção 12)",
         "before/after measurement at commissioning (section 12)")),
        (T(L, "Corrente de curto-circuito no barramento", "Bus short-circuit current"), f"Ik3 = {((res.get('rede') or {}).get('Ik_iec_a') or (res.get('rede') or {}).get('Isc_a', 0)) / 1000:.1f} kA",
         "IEC 60909-0:2016 (" + T(L, "trafo pela placa: kVA e Z %", "transformer from nameplate: kVA and Z %") + ")", N,
         T(L, "calculado com o fator de tensão c_max = 1,10 (IEC 60909-0 tab. 1) – corrente máxima, usada nas proteções",
           "computed with voltage factor c_max = 1.10 (IEC 60909-0 Table 1) – maximum current, used for the protections")),
        (T(L, "Corrente de compensação", "Compensation current"), f"√(Ih² + Iq² + Id²) = {nec.get('I_req', 0):.0f} A",
         T(L, "soma quadrática de componentes ortogonais – IEEE Std 1459-2010 (definições de potência em regime não senoidal)",
           "quadratic sum of orthogonal components – IEEE Std 1459-2010 (power definitions under non-sinusoidal conditions)"), N, "—"),
        (T(L, "Margem de projeto", "Design margin"), f"× {ped.margem:g} = {nec.get('I_proj', 0):.0f} A", T(L, "decisão Electric",
         "Electric decision"), PR, T(L, "verificado no estudo ATP: com 1 módulo fora (N−1) a corrente restante cobre a necessária com ar até o limite "
            "da tabela N / N−1 da seção 7 (redução de −3 %/°C acima de 40 °C, PREMISSA até a curva do fabricante)",
         "checked in the ATP study: with one module out (N−1) the remaining current covers the need with inlet air up to the "
            "limit in the N / N−1 table of section 7 (−3 %/°C above 40 °C, ASSUMPTION until the manufacturer's curve)")),
        (T(L, "Simulação harmônica e de transitórios", "Harmonic and transient simulation"), T(L, "casos da seção do estudo ATP", "cases of the ATP study"),
         T(L, "ATP-EMTP (Alternative Transients Program, licenciado pelo EEUG/CAUE), método de Dommel – IEEE Trans. PAS-88, 1969; "
              "trafo, cabos, inversores de 6 pulsos e módulos chaveando modelados no domínio do tempo",
              "ATP-EMTP (Alternative Transients Program, licensed through EEUG/CAUE), Dommel method – IEEE Trans. PAS-88, 1969; "
              "transformer, cables, 6-pulse drives and switching modules modelled in the time domain"),
         T(L, "FERRAMENTA", "TOOL"), T(L, "comparação com a medição no comissionamento", "comparison with the commissioning measurement")),
        (T(L, "Entrada dos inversores (reator CA / indutor CC)", "Drive input (AC reactor / DC choke)"), T(L, "simulado: sem reator CA, reator CC 3 %",
         "simulated: no AC reactor, 3 % DC choke"), T(L, "plaqueta e manual do inversor – a confirmar em campo; CONDIÇÃO de fornecimento: "
         "reator ≥ 3 % (CA ou CC) em cada inversor", "drive nameplate and manual – to be confirmed on site; supply CONDITION: reactor ≥ 3 % "
         "(AC or DC) on every drive"), PR, T(L, "sem nenhum reator o filtro satura (caso \"inversores sem reator\" do estudo ATP) – por isso o reator ≥ 3 % é condição; "
              "reator maior só reduz a necessidade",
         "with no reactor at all the filter saturates (case \"drives without reactor\" of the ATP study) – hence the ≥ 3 % reactor is a condition; a "
         "larger reactor only reduces the need")),
        (T(L, "Base de carga", "Load basis"), T(L, "dados de placa (medição de campo descartada)", "nameplate data (load list and converter type)"),
         T(L, "seção 5: inconsistências físicas da medição registradas", "section 5 (design by nameplate data)"), D,      # v1.53.1 achado 18
         T(L, "nova medição classe A (IEC 61000-4-30, harmônicas IEC 61000-4-7) recomendada", "new class A measurement (IEC 61000-4-30, "
         "harmonics IEC 61000-4-7) recommended")),
    ]
    if getattr(ped, "corrigir_fp", False):
        el.append((T(L, "Fator de potência", "Power factor"), f"≥ {ped.fp_alvo:g}", T(L, "mínimo regulatório 0,92 (ANEEL PRODIST Módulo 8); "
         f"{ped.fp_alvo:g} = meta de projeto da Electric com margem", f"regulatory minimum 0.92 (ANEEL PRODIST Module 8); {ped.fp_alvo:g} = "
         "Electric design target with margin"), N + " / " + PR, "—"))
    secoes.append((T(L, "Elétrica", "Electrical"), el))
    pn_ = [
        (T(L, "Painel – verificação de projeto", "Panel – design verification"), T(L, "conjunto PSC", "PSC assembly"),
         "IEC 61439-1:2020 / IEC 61439-2:2020 (NBR IEC 61439) §10", N, T(L, "ensaios de rotina §11 na fábrica da montadora", "routine tests §11 at the assembler")),
        (T(L, "Condições normais de serviço", "Normal service conditions"), T(L, "ar ≤ 40 °C; média 24 h ≤ 35 °C", "air ≤ 40 °C; 24 h mean ≤ 35 °C"),
         "IEC 61439-1:2020 §7.1.1", N, T(L, "acima disso = condição especial §7.2, acordada por escrito (esta seção e a declaração de temperatura)",
         "above that = special condition §7.2, agreed in writing (this section and the temperature statement)")),
        (T(L, "Elevação de temperatura no painel", "Temperature rise inside the panel"), f"+{getattr(ped, 'dT_painel_c', 5.0):g} °C " +
         T(L, "até a entrada dos módulos (valor adotado – premissa)", "to the module inlet (adopted value – assumption)"),
         T(L, "método IEC TR 60890 (seção 10)", "IEC TR 60890 method (section 10)"), N + " / " + PR,
         T(L, "ensaio de elevação de temperatura IEC 61439-1 §10.10 ou registro no comissionamento", "temperature-rise verification "
         "IEC 61439-1 §10.10 or record at commissioning")),
        (T(L, "Cabos de força", "Power cables"), T(L, "seção 8", "section 8"), T(L, "NBR 5410 tab. 40 (fator de temperatura, EPR/XLPE) e IEC 61439-1 anexo H; +1 bitola por "
         "corrente de alta frequência", "NBR 5410 Table 40 (temperature factor, EPR/XLPE) and IEC 61439-1 Annex H; +1 size for high-frequency "
         "current"), N + " / " + F, T(L, "manual AHF pág. 46-47", "AHF manual p. 46-47")),
        (T(L, "Grau de proteção", "Degree of protection"), T(L, "seção 3", "section 3"), "IEC 60529", N, "—"),
        (T(L, "Fluxo de ar", "Airflow"), T(L, "frente → trás, sem obstrução", "front → back, unobstructed"), T(L, "manual AHF pág. 49-50; densidade do ar "
         "pela atmosfera padrão ISO 2533", "AHF manual p. 49-50; air density by ISO 2533 standard atmosphere"), F + " / " + N, "—"),
        (T(L, "Torques dos bornes", "Terminal torques"), "M6 5 N·m; M8 6 N·m", T(L, "manual AHF pág. 52", "AHF manual p. 52"), F, T(L, "registro na "
         "inspeção de montagem", "record at assembly inspection")),
    ]
    secoes.append((T(L, "Painel, montagem e ventilação", "Panel, assembly and ventilation"), pn_))
    _sic = str(((res.get("escolha") or {}).get("modulo") or {}).get("tecnologia") or "IGBT") == "SiC"   # v1.51.0 (REQ-ATV-028)
    te = ([
        (T(L, "Faixa de temperatura do módulo (SiC)", "Module temperature range (SiC)"), T(L, "100 % até 40 °C (PREMISSA); operação até 55 °C",
         "100 % up to 40 °C (ASSUMPTION); operation up to 55 °C"), T(L, "comparativo do fabricante IGBT × SiC (24/12/2026): operação abaixo de 55 °C "
         "(IGBT 50 °C); sem manual do SiC – 100 % até 40 °C adotado como no IGBT", "manufacturer's IGBT × SiC comparison (24/12/2026): operation "
         "below 55 °C (IGBT 50 °C); no SiC manual yet – 100 % up to 40 °C assumed as for the IGBT"), F, T(L, "curva 0–55 °C do SiC pedida ao fabricante",
         "SiC 0–55 °C curve requested from the manufacturer")),
        (T(L, "Modelo térmico do módulo (SiC)", "Module thermal model (SiC)"), T(L, "perdas 1,5 % (rendimento 98,5 %)", "losses 1.5 % (98.5 % efficiency)"),
         T(L, "comparativo do fabricante: rendimento 98,5–99 % (adotado o menor); o ponto de campo medido no IGBT não vale para o SiC",
           "manufacturer's comparison: 98.5–99 % efficiency (lower value used); the field point measured on the IGBT does not apply to the SiC"),
         F, T(L, "substituir pela curva do fabricante", "to be replaced by the manufacturer's curve")),
    ] if _sic else [
        (T(L, "Faixa de temperatura do módulo", "Module temperature range"), "−10 … 40 °C", T(L, "manual AHF pág. 7 / SVG pág. 8 – sem curva acima de 40 °C",
         "AHF manual p. 7 / SVG manual p. 8 – no curve above 40 °C"), F, T(L, "curva 0–55 °C e declaração assinada pedidas ao fabricante",
         "0–55 °C curve and signed statement requested from the manufacturer")),
        (T(L, "Modelo térmico do módulo (IGBT)", "Module thermal model (IGBT)"), T(L, "IGBT 82 °C a 94,6 % de carga", "IGBT 82 °C at 94.6 % load"),
         T(L, "leitura na IHM de um módulo AHF/150 em ensaio de campo (Temp1 82 °C); perdas ≤ 3 % (manual)", "HMI reading of an AHF/150 module in a "
         "field test (Temp1 82 °C); losses ≤ 3 % (manual)"), D, T(L, "ar ambiente do ensaio (22 °C) é PREMISSA – não foi medido; substituir pela "
         "curva do fabricante", "test ambient (22 °C) is an ASSUMPTION – not measured; to be replaced by the manufacturer's curve")),
    ]) + [
        (T(L, "Redução de corrente acima de 40 °C", "Current derating above 40 °C"), T(L, "−3 %/°C de 40 a 50 °C; 0 acima de 50 °C",
         "−3 %/°C from 40 to 50 °C; 0 above 50 °C"),
         T(L, "regra publicada nos manuais de fabricantes de AHF (valores publicados entre −2 e −3,5 %/°C; usado −3 %/°C)",
           "rule published in AHF manufacturers' manuals (published values between −2 and −3.5 %/°C; −3 %/°C used)"),
         F, T(L, "vale a menor entre esta regra e o modelo térmico; substituída pela curva do fabricante", "the lower of this rule and the thermal "
         "model applies; replaced by the manufacturer's curve")),
        (T(L, "Vida de capacitores e ventiladores", "Capacitor and fan life"), T(L, "Arrhenius, relativa a 35 °C", "Arrhenius, relative to 35 °C"),
         T(L, "regra de Arrhenius dos 10 °C (vida cai à metade a cada +10 °C) das notas de aplicação dos fabricantes de capacitores "
              "eletrolíticos; referência 35 °C = média de 24 h da IEC 61439-1 §7.1.1",
           "Arrhenius 10 °C rule (life halves every +10 °C) from electrolytic capacitor manufacturers' application notes; "
              "reference 35 °C = 24 h mean of IEC 61439-1 §7.1.1"), T(L, "LITERATURA", "LITERATURE"), T(L, "valor relativo (comparação entre salas), não vida absoluta", "relative value (comparison between rooms), not "
         "absolute life")),
    ]
    if st_:
        te += [
            (T(L, "Clima do local", "Site climate"), f"{pr.get('T_ext_min', 0):.1f} … {pr.get('T_ext_max', 0):.1f} °C; 0,4 % = {st_.get('tbs_04', 0):.1f} °C"
             if L == "pt" else f"{pr.get('T_ext_min', 0):.1f} … {pr.get('T_ext_max', 0):.1f} °C; 0.4 % = {st_.get('tbs_04', 0):.1f} °C",
             T(L, f"arquivo {an['clima'].get('arquivo', '')} (TMYx 2011–2025, climate.onebuilding.org); ASHRAE Handbook – Fundamentals 2025 cap. 14; "
                  "ABNT NBR 16401-1", f"file {an['clima'].get('arquivo', '')} (TMYx 2011–2025, climate.onebuilding.org); ASHRAE Handbook – "
                  "Fundamentals 2025 ch. 14; ABNT NBR 16401-1"), D + " / " + N, "—"),
            (T(L, "Extremos de retorno", "Return-period extremes"), (f"20 a: {st_['ext_20anos']:.1f} °C; 50 a: {st_['ext_50anos']:.1f} °C"
             if L == "pt" else f"20 y: {st_['ext_20anos']:.1f} °C; 50 y: {st_['ext_50anos']:.1f} °C")
             if st_.get("ext_20anos") is not None else T(L, "não disponível (estação sem tabela do ASHRAE Handbook)",
                                                            "not available (station without ASHRAE Handbook table)"),
             T(L, "distribuição de Gumbel sobre os extremos anuais – ASHRAE Handbook – Fundamentals 2025 cap. 14",
               "Gumbel distribution of annual extremes – ASHRAE Handbook – Fundamentals 2025 ch. 14"), D, "—"),
            (T(L, "Sala abrigada: inércia, calor interno, insolação", "Sheltered room: inertia, internal heat, solar gain"),
             f"τ {pr['p_sala']['tau_h']:g} h; ΔT {pr['p_sala']['dT_interno_c']:g} °C; {pr['p_sala']['ganho_solar_c']:g} °C @ 1000 W/m²" if pr.get("p_sala") else "—",
             T(L, "modelo de 1ª ordem (atraso e amortecimento pela massa térmica da sala) – parâmetros de engenharia, sem medição",
               "first-order model (lag and damping by the room thermal mass) – engineering parameters, not measured"), PR,
             T(L, f"limite conservador sem essas premissas (ano extremo de 20 anos, ar = externo + 5 °C, sem massa térmica, carga 100 %): ar até {cv.get('T_ar_max', 0):.0f} °C; "
                  + (f"TDD máx. {cv.get('tdd_max', 0):.1f} % ≤ {nec.get('alvo_thd', 0):g} %" if cv.get('h_atende') == cv.get('n') else
                     f"TDD acima de {nec.get('alvo_thd', 0):g} % em {cv.get('n', 0) - cv.get('h_atende', 0)} h/ano (ar ≥ 50 °C: a regra publicada zera a corrente)")
                  + "; registrador na sala no 1º verão calibra o modelo",
               f"conservative bound without these assumptions (20-year extreme year, air = outdoor + 5 °C, no thermal mass, 100 % load): air up to "
               f"{cv.get('T_ar_max', 0):.0f} °C; "
               + (f"max TDD {cv.get('tdd_max', 0):.1f} % ≤ {nec.get('alvo_thd', 0):g} %" if cv.get('h_atende') == cv.get('n') else
                  f"TDD above {nec.get('alvo_thd', 0):g} % for {cv.get('n', 0) - cv.get('h_atende', 0)} h/year (air ≥ 50 °C: the published rule gives zero current)")
               + "; room logger in the 1st summer calibrates the model")),
            (T(L, "TDD hora a hora no ano", "Hourly TDD over the year"), T(L, "interpolação entre casos do ATP", "interpolation between ATP cases"),
             T(L, "estimativa – o valor de projeto é o do ATP", "estimate – the design value is the ATP one"), PR,
             T(L, "o pior caso (cobertura mínima) também está dentro do limite", "the worst hour (minimum coverage) is also within the limit")),
        ]
    secoes.append((T(L, "Térmica e clima", "Thermal and climate"), te))
    out = []
    from reportlab.platypus import Spacer
    from reportlab.lib.units import mm
    for tit, linhas in secoes:
        out.append(P(tit, sH2) if sH2 is not None else P(tit))
        out.append(tab([T(L, "Item", "Item"), T(L, "Valor usado", "Value used"), T(L, "Fonte", "Source"), T(L, "Tipo", "Type"),
                        T(L, "Cobertura / confirmação", "Coverage / confirmation")], [list(x) for x in linhas], [30, 28, 48, 22, 42]))
        out.append(Spacer(1, 3 * mm))
    return out
