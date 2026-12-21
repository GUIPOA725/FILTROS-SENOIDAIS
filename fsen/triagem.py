"""Triagem dos arquivos recebidos ANTES da leitura pela IA (v1.43.0).

Caso real (Fraport POA, dez/2026): a pasta trazia um .zip com os desenhos da subestação, outro .zip repetindo os relatórios,
6 relatórios de QEE (4 chillers, o trafo da CAG e a SE 69 kV) e a planta com 5 transformadores. A leitura mandava o .zip
como texto cru e misturava os 6 relatórios sem perguntar qual era o do ponto de ligação.

Aqui:
- `expandir()` abre .zip (também .zip dentro de .zip), sem sair da pasta temporária, tira repetidos (mesmo nome e tamanho)
  e limita as fotos enviadas à IA;
- `classificar()` separa os relatórios de QEE (com um resumo de cada: ponto, período, corrente, potência, THDi, THDv, trafo),
  os transformadores citados (tag, número e kVA, juntando os nomes do mesmo trafo) e as folhas de desenho;
- `folhas_desenho()` vira imagem as folhas grandes de desenho (unifilar em CAD tem o texto em traços: sem imagem a IA não lê
  "2.000 kVA – 380/220 V");
- `nota_engenheiro()` escreve o comando que vai no INÍCIO do e-mail (o início vale sobre os documentos na instrução da IA).
"""
import os
import re
import zipfile

EXT_IMAGEM = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".heic")
MAX_ZIP_BYTES = 400 * 1024 * 1024        # descompactado, por arquivo .zip
MAX_FOTOS_IA = 24                        # fotos de campo enviadas à IA (v1.44.0: placas, inversores, medidor do painel e
#                                          tela de supervisão entram na conferência da medição)


# ---------------------------------------------------------------- números no formato brasileiro
def num_br(s):
    """'1.350' → 1350; '2.000' → 2000; '107,44' → 107.44; '758,304' → 758.304; '4,093' → 4.093."""
    s = str(s).strip().replace(" ", "")
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") == 1 and len(s.split(".")[1]) == 3:
        s = s.replace(".", "")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------- ZIP
def _nome_membro(info):
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            return info.filename.encode("cp437").decode("cp850")
        except Exception:
            return info.filename


def _seguro(nome):
    nome = os.path.basename(nome.replace("\\", "/"))
    nome = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nome).strip(" .")
    return nome[:120] or "arquivo"


def expandir(caminhos, destino, profundidade=2):
    """Abre os .zip da lista em `destino`. Devolve (arquivos, notas, fotos_fora) – fotos_fora são as fotos que não vão à IA."""
    os.makedirs(destino, exist_ok=True)
    saida, notas, vistos = [], [], set()

    def _add(cam, origem=""):
        import hashlib
        with open(cam, "rb") as fh:                    # pelo CONTEÚDO: zip às vezes troca acentos do nome ("MEDI__O")
            chave = (os.path.getsize(cam), hashlib.sha1(fh.read()).hexdigest())
        if chave in vistos:
            notas.append(f"{os.path.basename(cam)}{origem} repetido (mesmo conteúdo de outro arquivo) – usado uma vez só.")
            return
        vistos.add(chave)
        saida.append(cam)

    def _abrir(z_cam, nivel):
        base = os.path.splitext(os.path.basename(z_cam))[0]
        pasta = os.path.join(destino, _seguro(base)[:50])
        os.makedirs(pasta, exist_ok=True)
        try:
            z = zipfile.ZipFile(z_cam)
        except zipfile.BadZipFile:
            notas.append(f"{os.path.basename(z_cam)}: não é um .zip válido – ignorado.")
            return
        total, n = 0, 0
        for info in z.infolist():
            if info.is_dir():
                continue
            total += info.file_size
            if total > MAX_ZIP_BYTES:
                notas.append(f"{os.path.basename(z_cam)}: passou de {MAX_ZIP_BYTES // 2**20} MB descompactado – o resto foi ignorado.")
                break
            nome = _seguro(_nome_membro(info))
            alvo = os.path.join(pasta, nome)
            k = 1
            while os.path.exists(alvo):
                r, e = os.path.splitext(nome)
                alvo = os.path.join(pasta, f"{r}_{k}{e}")
                k += 1
            with z.open(info) as src, open(alvo, "wb") as dst:
                dst.write(src.read())
            n += 1
            if alvo.lower().endswith(".zip") and nivel < profundidade:
                _abrir(alvo, nivel + 1)
            elif not alvo.lower().endswith(".zip"):
                _add(alvo, f" (de {os.path.basename(z_cam)})")
        notas.insert(0, f"{os.path.basename(z_cam)} aberto: {n} arquivo(s).")

    for c in caminhos or []:                       # soltos primeiro: na repetição vale o nome original, não o do zip
        if not c.lower().endswith(".zip"):
            _add(c)
    for c in caminhos or []:
        if c.lower().endswith(".zip"):
            _abrir(c, 1)
    fotos = [c for c in saida if c.lower().endswith(EXT_IMAGEM)]
    if len(fotos) > MAX_FOTOS_IA:                # espalhadas pela sequência: placas e telas costumam estar no fim
        passo = len(fotos) / MAX_FOTOS_IA
        usar = {fotos[int(i * passo)] for i in range(MAX_FOTOS_IA)} | {fotos[-1]}
    else:
        usar = set(fotos)
    fora = [f for f in fotos if f not in usar]
    if fora:
        notas.append(f"{len(fotos)} fotos: {len(fotos) - len(fora)} vão para a IA (espalhadas pela sequência); {len(fora)} ficam só "
                     "listadas – fotografe placas e telas de medidor com nitidez.")
    saida = [c for c in saida if c not in fora]
    return saida, notas, fora


# ---------------------------------------------------------------- texto
def texto(cam, max_pag=40):
    ext = os.path.splitext(cam)[1].lower()
    try:
        if ext == ".pdf":
            import pypdf
            r = pypdf.PdfReader(cam)
            return "\n".join((pg.extract_text() or "") for pg in r.pages[:max_pag])
        if ext == ".docx":
            from docx import Document
            d = Document(cam)
            t = "\n".join(p.text for p in d.paragraphs)
            for tb in d.tables:
                for row in tb.rows:
                    t += "\n" + " | ".join(c.text for c in row.cells)
            return t
        if ext in (".txt", ".eml", ".csv"):
            return open(cam, encoding="utf-8", errors="ignore").read()[:200000]
        if ext in (".xlsx", ".xlsm"):
            import openpyxl
            wb = openpyxl.load_workbook(cam, read_only=True, data_only=True)
            out = []
            for ws in wb.worksheets[:6]:
                out.append(f"[aba {ws.title}]")
                for i, row in enumerate(ws.iter_rows(values_only=True)):
                    if i > 300:
                        break
                    v = [str(x) for x in row if x not in (None, "")]
                    if v:
                        out.append(" | ".join(v))
            return "\n".join(out)
    except Exception:
        return ""
    return ""


def _primeiro(rx, t, conv=num_br):
    m = re.search(rx, t, re.I | re.S)
    if not m:
        return None
    return conv(m.group(1)) if conv else m.group(1).strip()


# ---------------------------------------------------------------- relatórios de QEE
def _eh_qee(t, nome):
    tl = (t or "").lower()
    n = nome.lower()
    pontos = sum((
        "qualidade de energia" in tl or "qualidade da energia" in tl or "qee" in n or "aqen" in n or "anqen" in n,
        "harmônic" in tl or "harmonic" in tl or "dht" in tl or "thd" in tl,
        "medição" in tl or "registrador" in tl or "analisador" in tl or "medicao" in n or "medição" in n,
    ))
    return pontos >= 2


def _ponto(t, nome):
    p = _primeiro(r"Dados do circuito medido\s*\n?\s*(.{5,140}?)(?:\.\s|\n\s*\d|\n2\.)", t, conv=None)
    if not p:
        m = re.search(r"MEDI[ÇC][ÃA]O\s+(.+?)(?:_|\.pdf|$)", nome, re.I)
        p = m.group(1) if m else os.path.splitext(nome)[0]
    return re.sub(r"\s+", " ", p).strip(" .")[:110]


def _papel(ponto, nome, t):
    s = f"{ponto} {nome}".lower()
    if re.search(r"\b(69|88|138|230|13[,.]8|23|34[,.]5)\s*kv\b", s) or "entrada de energia" in s or "cabine primária" in s:
        return "entrada"
    if re.search(r"trafo|transformador|qgbt|barramento|geral|ccm|tr\s*\d", s):
        return "barra"
    return "carga"


PAPEL_TXT = {"barra": "barra / trafo (ponto de ligação provável)", "carga": "carga individual", "entrada": "entrada / PAC"}


def resumo_qee(cam, t=None):
    t = t if t is not None else texto(cam)
    nome = os.path.basename(cam)
    ponto = _ponto(t, nome)
    per = re.search(r"(\d{2}/\d{2}/\d{4})\s*(?:a|até|ate)\s*(\d{2}/\d{2}/\d{4})", t)
    if not per:
        per = re.search(r"dia\s+(\d{2}/\d{2}/\d{4}).{0,40}?dia\s+(\d{2}/\d{2}/\d{4})", t, re.S)
    imax = _primeiro(r"Corrente m[áa]xima:\s*([\d.,]+)\s*A", t)
    pmax = _primeiro(r"Pot[êe]ncia ativa m[áa]xima:\s*([\d.,]+)\s*kW", t)
    if pmax is None:
        mw = _primeiro(r"Pot[êe]ncia ativa m[áa]xima:\s*([\d.,]+)\s*MW", t)
        pmax = mw * 1000 if mw is not None else None
    thdi = (_primeiro(r"forma de onda da corrente com\s*([\d.,]+)\s*%", t)
            or _primeiro(r"(?:Distor[çc][ãa]o harm[ôo]nica total da corrente|THDi|DHTi|TDD)[^\d%]{0,40}([\d.,]+)\s*%", t))
    thdv = (_primeiro(r"forma de onda da tens[ãa]o com[^\d]{0,30}([\d.,]+)\s*%", t)
            or _primeiro(r"(?:Distor[çc][ãa]o harm[ôo]nica total da tens[ãa]o|THDv|DHTu|DTT)[^\d%]{0,40}([\d.,]+)\s*%", t))
    kva = _primeiro(r"Pot[êe]ncia do Transformador\s*([\d.,]+)\s*kVA", t)
    fp = _primeiro(r"Fator de pot[êe]ncia m[ée]dio:\s*([\d.,]+)", t)
    dias = None
    if per:
        try:
            import datetime as dt
            a, b = (dt.datetime.strptime(x, "%d/%m/%Y") for x in per.groups())
            dias = max((b - a).days, 1)
        except ValueError:
            pass
    return dict(arquivo=nome, caminho=cam, ponto=ponto, papel=_papel(ponto, nome, t),
                periodo=f"{per.group(1)} a {per.group(2)}" if per else "", dias=dias,
                i_max_a=imax, p_max_kw=pmax, thdi_pct=thdi, thdv_pct=thdv, fp_medio=fp, trafo_kva=kva,
                trafo_id=_id_trafo(f"{ponto} {nome}"))


# ---------------------------------------------------------------- transformadores
def _id_trafo(s):
    m = re.search(r"(?:\bTRF[- ]?|\btrafo\s*|\btransformador\s*|\bTR[- ]?)0*(\d{1,3})\b(?![.,]\d)", s or "", re.I)
    return int(m.group(1)) if m else None


def trafos(textos, qee=None):
    """textos: {arquivo: texto}. Junta pelo número (TRF-0005 = Trafo 05 = transformador 05). Devolve lista de dicts."""
    por_id = {}

    def _put(i, nome=None, kva=None, v=None, origem=None, existente=False):
        d = por_id.setdefault(i, dict(id=i, nomes=[], kva=None, tensao=None, origens=[], existente=False))
        if nome and nome not in d["nomes"]:
            d["nomes"].append(nome)
        if kva and not d["kva"]:
            d["kva"] = kva
        if v and not d["tensao"]:
            d["tensao"] = v
        if origem and origem not in d["origens"]:
            d["origens"].append(origem)
        d["existente"] = d["existente"] or existente

    for arq, t in textos.items():
        t = t or ""
        for m in re.finditer(r"\b((?:\d{3}-)?(?:[A-Z]{2,5}\d{0,3}-)?TRF-?0*(\d{1,3}))\b", t):
            i = int(m.group(2))
            depois = re.split(r"TRF-?\d", t[m.end(): m.end() + 60])[0]          # sem passar para a tag seguinte
            antes = t[max(0, m.start() - 15): m.start()]
            _put(i, m.group(1), num_br(_primeiro(r"([\d.,]+)\s*kVA", depois, conv=None) or "") or None,
                 _primeiro(r"(\d{3,5}\s*/\s*\d{3}\s*V)", depois, conv=None), arq, "EXISTENTE" in (antes + depois).upper())
        for m in re.finditer(r"\b(?:transformador|trafo)\s*0*(\d{1,3})\b(?![.,]\d)", t, re.I):
            i = int(m.group(1))
            _put(i, f"Trafo {i:02d}", _primeiro(r"^\s*(?:de\s*)?([\d.,]+)\s*kVA", t[m.end(): m.end() + 30]), None, arq)
    for q in qee or []:                       # o relatório do trafo traz o kVA ("Potência do Transformador 2.000 kVA")
        if q.get("trafo_id") is not None:
            _put(q["trafo_id"], f"Trafo {q['trafo_id']:02d}", q.get("trafo_kva"), None, q["arquivo"])
    out = sorted(por_id.values(), key=lambda d: d["id"])
    for d in out:
        d["rotulo"] = (" / ".join(d["nomes"][:3]) + (f" – {d['kva']:,.0f} kVA".replace(",", ".") if d["kva"] else " – kVA não lido")
                       + (f" – {d['tensao']}" if d["tensao"] else "") + (" (existente)" if d["existente"] else ""))
    return out


# ---------------------------------------------------------------- desenhos
def _eh_desenho(cam):
    if not cam.lower().endswith(".pdf"):
        return False
    try:
        import pypdf
        r = pypdf.PdfReader(cam)
        if len(r.pages) > 6:
            return False
        w, h = float(r.pages[0].mediabox.width), float(r.pages[0].mediabox.height)
        return max(w, h) >= 1600          # A2 ou maior (A3 = 1191 pt)
    except Exception:
        return False


def folhas_desenho(pdfs, destino, lado_px=3000):
    """Folhas grandes de desenho → PNG (o texto de CAD costuma vir em traços, sem texto extraível). Precisa do PyMuPDF;
    sem ele devolve [] e a nota avisa."""
    try:
        import pymupdf as fz
    except ImportError:
        try:
            import fitz as fz
        except ImportError:
            return []
    out = []
    os.makedirs(destino, exist_ok=True)
    for p in pdfs:
        try:
            d = fz.open(p)
        except Exception:
            continue
        for i, pg in enumerate(d):
            esc = lado_px / max(pg.rect.width, pg.rect.height)
            cam = os.path.join(destino, f"{os.path.splitext(os.path.basename(p))[0][:50]}_folha{i + 1}.png")
            pg.get_pixmap(matrix=fz.Matrix(esc, esc)).save(cam)
            out.append(cam)
    return out


def paginas_espectro(pdf, destino, max_pag=6, lado_px=1800):
    """Páginas do relatório de QEE com gráfico de harmônicas (barras por ordem, tendência de THD) → PNG. Os gráficos de
    analisador costumam ser vetoriais ou imagens pequenas: sem isto a IA não vê o espectro e a plataforma ADOTA um."""
    try:
        import pymupdf as fz
    except ImportError:
        try:
            import fitz as fz
        except ImportError:
            return []
    out = []
    os.makedirs(destino, exist_ok=True)
    try:
        d = fz.open(pdf)
    except Exception:
        return out
    nota = []
    for i, pg in enumerate(d):
        t = re.sub(r"\s+", " ", (pg.get_text() or "").lower())
        if "harm" not in t or "distor" not in t or not pg.get_images() and len(pg.get_drawings()) < 30:
            continue                                   # página só de texto (escopo, glossário) não ajuda
        n = (3 * ("forma de barra" in t or "espectro" in t) + 2 * ("maior corrente" in t)
             + ("harmônica da corrente" in t or "harmonica da corrente" in t))
        if n:
            nota.append((-n, i, pg))
    for _, i, pg in sorted(nota, key=lambda x: (x[0], x[1]))[:max_pag]:
        esc = lado_px / max(pg.rect.width, pg.rect.height)
        cam = os.path.join(destino, f"{os.path.splitext(os.path.basename(pdf))[0][:40]}_pag{i + 1}.png")
        pg.get_pixmap(matrix=fz.Matrix(esc, esc)).save(cam)
        out.append(cam)
    return out


# ---------------------------------------------------------------- tudo junto
def classificar(arquivos, destino):
    """Devolve dict(qee=[resumos], trafos=[...], desenhos=[pdf], imagens_desenho=[png], textos={arq: texto})."""
    textos, qee, desenhos = {}, [], []
    for c in arquivos:
        if c.lower().endswith(EXT_IMAGEM):
            continue
        t = texto(c)
        textos[os.path.basename(c)] = t
        if _eh_desenho(c):
            desenhos.append(c)
        elif c.lower().endswith((".pdf", ".docx")) and _eh_qee(t, os.path.basename(c)):
            r = resumo_qee(c, t)
            if r["periodo"] or r["i_max_a"] or r["p_max_kw"]:     # relatório com medição (um TR que só cita QEE fica de fora)
                qee.append(r)
    ordem = {"barra": 0, "carga": 1, "entrada": 2}
    qee.sort(key=lambda r: (ordem.get(r["papel"], 9), r["arquivo"]))
    imgs = folhas_desenho(desenhos, os.path.join(destino, "_folhas_desenho")) if desenhos else []
    return dict(qee=qee, trafos=trafos(textos, qee), desenhos=desenhos, imagens_desenho=imgs, textos=textos)


def base_sugerida(qee):
    """Relatório do ponto de ligação sugerido: o primeiro do papel 'barra' (trafo/QGBT); se não houver, o de maior corrente."""
    if not qee:
        return None
    b = [r for r in qee if r["papel"] == "barra"]
    if b:
        return b[0]["arquivo"]
    return max(qee, key=lambda r: r.get("i_max_a") or 0)["arquivo"]


def trafo_sugerido(tr, qee_base=None):
    if qee_base and qee_base.get("trafo_id") is not None:
        for d in tr:
            if d["id"] == qee_base["trafo_id"]:
                return d["id"]
    com_kva = [d for d in tr if d["kva"]]
    return com_kva[0]["id"] if len(com_kva) == 1 else None


def nota_engenheiro(base, apoio, trafo, qee):
    """Comando no INÍCIO do e-mail – a instrução da IA diz que o início vale sobre os documentos."""
    linhas = []
    r = {q["arquivo"]: q for q in qee}
    if base:
        linhas.append(f"TRIAGEM DO ENGENHEIRO: o ponto de ligação do equipamento é o do relatório '{base}' "
                      f"({r[base]['ponto'] if base in r else ''}). Use os números DELE (demanda, FP, corrente e harmônicas por "
                      "ordem, desequilíbrio) para dimensionar.")
    if apoio:
        linhas.append("Relatórios de apoio, só como referência (espectro de cada carga, entrada/PAC), NÃO somar com o "
                      "ponto de ligação: " + "; ".join(f"'{a}' ({r[a]['ponto'] if a in r else ''})" for a in apoio) + ".")
    if trafo:
        linhas.append(f"Transformador do ponto de ligação: {trafo['rotulo']}"
                      + (f" → trafo_kva = {trafo['kva']:g}." if trafo.get("kva") else
                         " – kVA não lido no texto: leia na imagem do unifilar ou na placa."))
    return "\n".join(linhas)
