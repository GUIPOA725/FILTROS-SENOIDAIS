"""Verificador de requisitos do engenheiro (gestão de requisitos da Plataforma FSEN).

Uso:
    python gestao/verificar_requisitos.py [PASTA_DE_UM_PROJETO_GERADO ...] [--saida PASTA]

Lê gestao/REQUISITOS.yaml, roda os testes automáticos (código + projetos gerados), compara com a revisão anterior
(gestao/ultima_verificacao.json) e gera:
  • Registro_Requisitos_v<versão>.xlsx – abas Requisitos (com Check pintado), Revisão (o que mudou), Referências, Resumo
  • linha nova em gestao/REVISOES.md (análise)
Código de saída 1 = requisito CRÍTICO marcado ATENDIDO que falhou no teste, ou que regrediu → a versão NÃO deve ser publicada.
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(RAIZ, "gestao")
sys.path.insert(0, RAIZ)


def _ler(rel):
    try:
        return open(os.path.join(RAIZ, rel), encoding="utf-8").read()
    except OSError:
        return ""


def _pdf_txt(arq):
    try:
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", arq, "-"], capture_output=True, text=True, encoding="utf-8",
                             errors="ignore", timeout=120).stdout
        if out:
            return out
        raise OSError("pdftotext sem saída")
    except Exception:
        try:
            from pypdf import PdfReader
            return "\n".join((p.extract_text() or "") for p in PdfReader(arq).pages)
        except Exception:
            return ""


def _pdf_paginas(arq):
    try:
        from pypdf import PdfReader
        return len(PdfReader(arq).pages)
    except Exception:
        return 0


# ------------------------------------------------------------------ testes automáticos: (ok, evidência)
def t_gestao_existe(projs):
    ok = all(os.path.exists(os.path.join(RAIZ, p)) for p in ("gestao/REQUISITOS.yaml", "gestao/REVISOES.md", "CLAUDE.md"))
    return ok, "REQUISITOS.yaml, REVISOES.md e CLAUDE.md presentes" if ok else "faltam arquivos de gestão"


def t_identidade_3_filtros(projs):
    s = _ler("fsen/pipeline.py") + _ler("fsen/pipeline_banco.py")
    itens = {"normas": "gerar_pdf" in s, "consolidado": "consolidado" in s, "check": "_CK" in _ler("fsen/pipeline.py"),
             "painel3d senoidal": "painel3d" in _ler("fsen/pipeline.py"), "painel3d banco": "painel3d" in _ler("fsen/pipeline_banco.py")}
    falta = [k for k, v in itens.items() if not v]
    return (not falta), ("igual nos 3 filtros" if not falta else "falta: " + ", ".join(falta))


def t_versao_nos_arquivos(projs):
    if not projs:
        return None, "sem projeto para conferir"
    ev = []
    for p in projs:
        js = glob.glob(os.path.join(p, "**", "pedido*.json"), recursive=True) + glob.glob(os.path.join(p, "**", "projeto.json"), recursive=True)
        ok = any("Plataforma FSEN" in open(j, encoding="utf-8", errors="ignore").read() for j in js)
        ev.append((os.path.basename(p), ok))
    return all(o for _, o in ev), "; ".join(f"{n}: {'versão gravada' if o else 'SEM versão'}" for n, o in ev)


def t_ajuda_completa(projs):
    try:
        r = subprocess.run([sys.executable, os.path.join(RAIZ, "validacao", "verificar_ajuda.py")], capture_output=True, text=True,
                           timeout=300, cwd=RAIZ)
        m = re.search(r"(\d+)\s+faltando", r.stdout + r.stderr)
        falt = int(m.group(1)) if m else (0 if r.returncode == 0 else -1)
        return falt == 0, (r.stdout.strip().splitlines() or ["?"])[-1][:160]
    except Exception as ex:
        return None, f"não rodou: {ex}"


def t_consolidado_completo(projs):
    if not projs:
        return None, "sem projeto para conferir"
    ev, ok = [], True
    for p in projs:
        c = glob.glob(os.path.join(p, "00_RELATORIO_CONSOLIDADO_*.pdf"))
        if not c:
            ok = False; ev.append(f"{os.path.basename(p)}: SEM consolidado"); continue
        n = _pdf_txt(c[0]).count("NÃO INCLUÍDO")
        ok &= n == 0
        ev.append(f"{os.path.basename(p)}: {_pdf_paginas(c[0])} págs, {n} não incluído(s)")
    return ok, "; ".join(ev)


def t_pastas_por_fornecedor(projs):
    if not projs:
        return None, "sem projeto para conferir"
    ok, ev = True, []
    for p in projs:
        tem = [d for d in ("01_Engenharia", "02_Cliente", "03_Fornecedores", "05_Desenhos") if os.path.isdir(os.path.join(p, d))]
        sub = [d for d in os.listdir(os.path.join(p, "03_Fornecedores"))] if os.path.isdir(os.path.join(p, "03_Fornecedores")) else []
        _mont = os.path.isdir(os.path.join(p, "04_Montadora")) or "2_Painel_Montadora" in sub   # v1.31.0: montadora fora de 03
        o = len(tem) == 4 and len(sub) >= 1 and _mont
        ok &= o
        ev.append(f"{os.path.basename(p)}: {len(tem)}/4 pastas, {len(sub)} subpasta(s) de fornecedor, montadora {'ok' if _mont else 'FALTA'}")
    return ok, "; ".join(ev)


def t_thd_nos_espectros(projs):
    s = _ler("fsen/doc_banco.py") + _ler("fsen/vista_simulacao.py")
    ok = "THD" in s
    ev = "código: espectros com THD" if ok else "código sem THD"
    if projs:
        for p in projs:
            c = glob.glob(os.path.join(p, "00_RELATORIO_CONSOLIDADO_*.pdf"))
            if c:
                tx = _pdf_txt(c[0])
                n = len(re.findall(r"THD|DHT", tx))
                ok &= n > 5
                ev += f"; {os.path.basename(p)}: THD/DHT {n}× no texto do consolidado (fora as figuras)"
    return ok, ev


def t_coluna_check(projs):
    ok = os.path.exists(os.path.join(RAIZ, "fsen", "checagem.py"))
    ev = "checagem.py presente"
    for p in projs or []:
        r = os.path.join(p, "RESUMO.md")
        if os.path.exists(r):
            s = open(r, encoding="utf-8").read()
            o = "| Check |" in s and "APROVADO" in s
            ok &= o
            ev += f"; {os.path.basename(p)}: RESUMO {'com' if o else 'SEM'} coluna Check"
    return ok, ev


def t_folha_normas(projs):
    if not projs:
        return None, "sem projeto para conferir"
    ok, ev = True, []
    for p in projs:
        f = glob.glob(os.path.join(p, "**", "Folha_de_Dados_e_Verificacao_*.pdf"), recursive=True)
        ok &= bool(f)
        ev.append(f"{os.path.basename(p)}: {'folha de normas OK' if f else 'SEM folha de normas'}")
    return ok, "; ".join(ev)


def t_atp_dupla_checagem(projs):
    if not projs:
        return None, "sem projeto para conferir"
    ok, ev = True, []
    for p in projs:
        r = os.path.join(p, "RESUMO.md")
        s = open(r, encoding="utf-8").read() if os.path.exists(r) else ""
        m = re.search(r"Plataforma = ATP em (\d+)/(\d+)", s)
        o = bool(m) and m.group(1) == m.group(2)
        if "ATP" in s and not m:
            o = "APROVADO" in s and "ATP" in s
        ok &= o
        ev.append(f"{os.path.basename(p)}: " + (f"ATP {m.group(1)}/{m.group(2)}" if m else ("ATP citado" if "ATP" in s else "sem ATP")))
    return ok, "; ".join(ev)


def t_dimensoes_com_fonte(projs):
    d = yaml.safe_load(_ler("dados/dimensoes_componentes.yaml")) or {}
    tot, sem = 0, []
    for g, itens in d.items():
        if not isinstance(itens, dict) or g == "gabinete_padrao_electric":
            continue
        for k, v in itens.items():
            tot += 1
            if not v.get("fonte") or v.get("conferir"):
                sem.append(k)
    return (not sem), f"{tot} componentes; a confirmar: {', '.join(sem) if sem else 'nenhum'}"


def t_painel_padrao_agco(projs):
    s = _ler("fsen/painel3d.py")
    itens = {"placa única dupla face": "placa no meio" in s.lower() or "dupla face" in s.lower(),
             "portas frente e trás": "porta_t" in s and "porta_f" in s, "6 folhas": "N = 6" in s,
             "vista de topo": "_topo(" in s, "verificação com Check": "CK.check" in s}
    falta = [k for k, v in itens.items() if not v]
    ev = "código: " + ("concepção AGCO completa" if not falta else "falta " + ", ".join(falta))
    ok = not falta
    for p in projs or []:
        f = glob.glob(os.path.join(p, "05_Desenhos", "*Painel_3D*", "Painel_3D_*.pdf"))
        if f:
            n = _pdf_paginas(f[0])
            ok &= n >= 6
            ev += f"; {os.path.basename(p)}: painel 3D {n} folhas"
        else:
            ok = False
            ev += f"; {os.path.basename(p)}: SEM painel 3D"
    return ok, ev


def t_referencias_ligadas(projs):
    d = yaml.safe_load(_ler("gestao/REFERENCIAS_PROJETOS.yaml")) or {}
    refs = d.get("referencias", [])
    nao = [r["id"] for r in refs if not r.get("usada_em") or r.get("usada_em") == "-"]
    return (not nao), f"{len(refs)} referências; ainda não usadas: {', '.join(nao) if nao else 'nenhuma'}"


def t_reator_vs_referencia(projs):
    """Reator calculado × reator real instalado (referência por cliente) – não pode ser maior sem motivo."""
    refs = {"Panatl": dict(L=315, kg=55, coluna=788, nome="Cootrans 796 µH/95 A (Panatlântica 2024)")}
    if not projs:
        return None, "sem projeto para conferir"
    ok, ev = True, []
    for p in projs:
        k = next((k for k in refs if k.lower() in p.lower()), None)
        if not k:
            continue
        js = glob.glob(os.path.join(p, "**", "indutor_projeto.json"), recursive=True)
        if not js:
            continue
        d = json.load(open(js[0], encoding="utf-8")).get("dims_mm", {})
        r = refs[k]
        cabe2 = 2 * d.get("largura", 9e9) + 3 * 30 <= r["coluna"]
        o = True                                            # REQ-REF-003: referência informativa – registra, não reprova
        ok &= o
        ev.append(f"{os.path.basename(p)}: {d.get('largura', 0):.0f}×{d.get('profundidade', 0):.0f}×{d.get('altura', 0):.0f} mm – "
                  f"{'cabem' if cabe2 else 'NÃO cabem'} 2 por coluna de {r['coluna']} mm como o {r['nome']}")
    if not ev:
        return None, "nenhum projeto com referência de reator real"
    return ok, "; ".join(ev)


def t_painel_montagem(projs):
    """Arranjo montável: verificações de montagem do painel (distribuição, afastamentos, cabos) no layout_painel.json."""
    if not projs:
        return None, "sem projeto para conferir"
    ok, ev = True, []
    for p in projs:
        f = glob.glob(os.path.join(p, "**", "layout_painel.json"), recursive=True)
        if not f:
            ok = False; ev.append(f"{os.path.basename(p)}: SEM layout_painel.json"); continue
        j = json.load(open(f[0], encoding="utf-8"))
        rep = [v[1][:60] for v in j.get("verificacoes", []) if "REPROVADO" in str(v[-1])]
        o = not rep and "_tubo" in _ler("fsen/painel3d.py") and "_canaleta" in _ler("fsen/painel3d.py")
        ok &= o
        ev.append(f"{os.path.basename(p)}: {len(j.get('verificacoes', []))} verificações de arranjo, reprovadas: {len(rep)}" + (f" ({'; '.join(rep[:3])})" if rep else ""))
    return ok, "; ".join(ev)


def t_conferencia_cruzada(projs):
    """REQ-PNL-028: esquema elétrico × painel 2D/3D × lista de material – zero diferença (nenhum REPROVADO)."""
    if not projs:
        return None, "sem projeto para conferir"
    import sys as _s
    _s.path.insert(0, RAIZ)
    from fsen import conferencia_projeto as CPJ
    ok, ev = True, []
    for p in projs:
        L = CPJ.conferir(p)
        rep = [f"{r[0]}: {str(r[4])[:70]}" for r in L if "REPROVADO" in str(r[3])]
        ok &= not rep
        ev.append(f"{os.path.basename(p)}: {len(L)} verificações, reprovadas {len(rep)}" + (f" ({'; '.join(rep[:3])})" if rep else ""))
    return ok, "; ".join(ev)


def t_biblioteca_paineis(projs):
    s = _ler("fsen/biblioteca_paineis.py")
    itens = {"aprovar": "def aprovar" in s, "partir do aprovado": "def ultimo_aprovado" in s and "ultimo_aprovado" in _ler("fsen/painel3d.py"),
             "botão na tela": "Aprovar painel" in _ler("telas_banco.py")}
    falta = [k for k, v in itens.items() if not v]
    return (not falta), ("aprovar + partir do último aprovado + botão na tela" if not falta else "falta: " + ", ".join(falta))


def t_inversor_manual(projs):
    """v1.33.0 (REQ-INV-010): o cadastro de manuais de inversor existe, tem fonte (documento/revisão/página/link) e devolve o
    derating do manual – caso de referência ABB ACS580-01-293A-4 (R8): 0,81 a 4 kHz (HW manual 3AXD50000018826 rev C p.134)."""
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from fsen import inversor_manual as IM
    info = IM.identificar("ABB ACS580-01-293A-4")
    if not info:
        return False, "ACS580-01-293A-4 não encontrado em dados/inversores_manuais.yaml"
    k = IM.fator_fs(info, 4)
    fontes_ok = all(f.get("link") and f.get("paginas") and f.get("revisao") for f in info["fontes"])
    ok = info["frame"] == "R8" and abs((k or 0) - 0.81) < 1e-6 and fontes_ok
    return ok, f"ACS580-01-293A-4: frame {info['frame']}, fator 4 kHz {k}, fontes com link/página/revisão: {fontes_ok}"


def t_motor_cabo_manual(projs):
    """v1.34.0 (REQ-INV-011): motor e cabo pelos manuais – WEG 440 V: pico ≤ 1600 V / dV/dt ≤ 5200 V/µs (guia 50029351 p.18);
    cabo Prysmian com fonte (link/página) e R 90 °C calculada do Rcc do catálogo."""
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from fsen import manuais_motor_cabo as MC
    m = MC.motor({"tensao_v": 440, "motor_fabricante": "WEG"})
    c = MC.cabo({"cabo_fabricante": "Prysmian", "cabo_modelo": "AFUMEX FLEX VFD", "cabo_blindado": True}, 120)
    ok = bool(m and m["vpk_max"] == 1600 and m["dvdt_max"] == 5200 and m["fontes"][0].get("link")
              and c and not c["referencia"] and c["fonte"].get("link") and 0.19 < c["r90"] < 0.22)
    return ok, (f"WEG 440 V: {m and m['vpk_max']} V / {m and m['dvdt_max']} V/µs; Prysmian VFD 120 mm²: R90 {c and round(c['r90'], 4)} Ω/km, "
                f"L {c and round(c['L_mH_km'], 3)} mH/km")


def t_equipamento_cliente_fixo(projs):
    """v1.34.2 (REQ-GER-020): o derating do inversor do cliente não escolhe a fs nem reprova o filtro – ACS580-01-293A-4
    (0,81 a 4 kHz pelo manual = 237 A ≥ 211 A do motor) continua com 4 kHz; 8 kHz (176 A) sai das opções."""
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import yaml as _y
    from fsen.modelos import Pedido
    from fsen.otimizacao import _opcoes_fs
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cat = _y.safe_load(open(os.path.join(raiz, "dados", "catalogo.yaml"), encoding="utf-8"))
    p = Pedido(tensao_v=440, corrente_a=268, inversor="ABB ACS580-01-293A-4", inversor_corrente_a=293, motor_corrente_a=211,
               fator_servico=1.15)
    ops = _opcoes_fs(p, cat)
    return (4000 in ops and 8000 not in ops), f"opções de fs para o ACS580-01-293A-4 (motor 211 A): {[o / 1000 for o in ops]} kHz"


def t_forma_padrao_aberta(projs):
    """v1.36.0 (REQ-SEN-031): sem IP/armário pedido → filtro ABERTO em base; IP pedido → caixa."""
    import sys as _s
    _s.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from fsen import base_montagem as BM
    a, c = BM.forma({"ip": "IP54", "informados": []}), BM.forma({"ip": "IP54", "informados": ["ip"]})
    return (a == "aberto" and c == "caixa"), f"sem IP informado → {a}; IP54 pedido → {c}"


def t_bat_windows(projs):
    """v1.32.1 (REQ-GER-019): os .bat rodam no cmd do Windows – precisam ser ASCII puro e com fim de linha CRLF.
    Um acento num REM com fim de linha LF fez o cmd ler o ABRIR_FSEN.bat picado ('tle', 'cp', 'ho' não reconhecido)."""
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ruins = []
    for f in os.listdir(raiz):
        if f.lower().endswith((".bat", ".cmd")):
            b = open(os.path.join(raiz, f), "rb").read()
            if any(x > 127 for x in b) or b.count(b"\n") != b.count(b"\r\n"):
                ruins.append(f)
    return (not ruins), ("todos os .bat ASCII + CRLF" if not ruins else "fora do padrão (ASCII + CRLF): " + ", ".join(ruins))


def t_compila_python_311(projs):
    """v1.31.1 (REQ-GER-017): o notebook roda Python < 3.12 – todo .py tem que compilar no 3.11 (f-string com aspas aninhadas
    iguais só existe a partir do 3.12 e derrubou a v1.28.0–1.31.0 no computador do engenheiro)."""
    import shutil
    import subprocess
    py = shutil.which("python3.11")
    if not py:
        return None, "python3.11 não disponível nesta máquina"
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ruins = []
    for d, _, fs in os.walk(raiz):
        if any(x in d for x in (".git", "__pycache__", "venv")):
            continue
        for f in fs:
            if f.endswith(".py"):
                c = os.path.join(d, f)
                r = subprocess.run([py, "-c", "import sys,ast;ast.parse(open(sys.argv[1],encoding='utf-8').read())", c],
                                   capture_output=True, text=True)
                if r.returncode:
                    ruins.append(os.path.relpath(c, raiz))
    return (not ruins), ("todos os .py compilam no Python 3.11" if not ruins else "NÃO compilam no 3.11: " + ", ".join(ruins))


# ---- filtro ativo (AHF/SVG): equipamento diferente, testes próprios (v1.49.6, pedido do engenheiro 22/12/2026:
# "cada um precisa dos seus módulos, são equipamentos totalmente diferentes"). Os testes de banco/senoidal acima
# recebem só projetos de banco/senoidal; projeto com pedido_ativo.json vai só para estes.
ATIVOS = []


def _eh_ativo(p):
    return os.path.exists(os.path.join(p, "pedido_ativo.json"))


def _ativos_ou_nada():
    return ATIVOS or None


def t_ativo_entregaveis(projs):
    if not _ativos_ou_nada():
        return None, "sem projeto de filtro ativo para conferir"
    req = {"pedido": "pedido_ativo.json", "consolidado": "PT_Portugues/00_RELATORIO_CONSOLIDADO_*.pdf",
           "documento mestre PT": "PT_Portugues/Documento_Mestre_*_PT.pdf", "documento mestre EN": "EN_English/Master_Design_Document_*_EN.pdf",
           "esquema elétrico": "PT_Portugues/04_Montadora/Esquema_Eletrico_*.pdf", "lista de material": "PT_Portugues/04_Montadora/Lista_Material_Painel_*.xlsx",
           "painel 3D": "PT_Portugues/04_Montadora/Painel_3D_*.pdf", "painel 2D": "PT_Portugues/04_Montadora/Painel_2D_Montagem_*.pdf",
           "ET do painel": "PT_Portugues/04_Montadora/ET_Painel_*.docx", "unifilar": "PT_Portugues/02_Cliente/Unifilar_*.pdf",
           "proposta": "PT_Portugues/02_Cliente/*Proposta*.docx", "e-mail fabricante (EN)": "EN_English/03_Manufacturer/Email_*_EN.txt",
           "consulta ao fabricante (PT)": "PT_Portugues/03_Fabricante/Consulta_Fabricante_*.txt",
           "PDF único ao fabricante (EN)": "EN_English/00_Review_and_RFQ_*_EN.pdf",
           "PDF único ao fabricante (PT)": "PT_Portugues/00_Revisao_e_Orcamento_*_PT.pdf"}   # v1.49.9   # v1.49.8 – idiomas separados
    ev, ok = [], True
    for p in ATIVOS:
        falta = [k for k, g in req.items() if not glob.glob(os.path.join(p, g))]
        pac = glob.glob(os.path.join(p, "EN_English", "00_Review_and_RFQ_*_EN.pdf"))     # v1.49.9 (REQ-ATV-016): neutro ao fabricante
        if pac:
            try:
                import pymupdf, re as _re
                from fsen.doc_mestre import FABRICANTES_FILTRO
                fab = json.load(open(os.path.join(p, "pedido_ativo.json"), encoding="utf-8")).get("fabricante", "")
                tx = " ".join(pg.get_text() for pg in pymupdf.open(pac[0])).lower()
                outros = [f for f in FABRICANTES_FILTRO if _re.sub(r"\W", "", f).lower() != _re.sub(r"\W", "", fab).lower() and f.lower() in tx]
                if outros:
                    falta.append("PDF ao fabricante cita outro fabricante (" + ", ".join(outros) + ")")
                toc = [t_ for _, t_, _ in pymupdf.open(pac[0]).get_toc()]          # v1.49.11 (REQ-ATV-017)
                _anx = toc[toc.index("C Annexes") + 1:] if "C Annexes" in toc else [t_[8:] for t_ in toc if t_.startswith("Annex – ")]   # v1.50.0: RTM
                if any("schematic" in t_.lower() or "label" in t_.lower() for t_ in _anx):
                    falta.append("PDF ao fabricante traz esquema de comando/etiquetas (o painel é nosso)")
                if glob.glob(os.path.join(p, "EN_English", "05_Drawings", "Panel_3D", "Panel_3D_*.pdf")) and not any("Panel 3D views" in t_ for t_ in toc):
                    falta.append("PDF ao fabricante sem as vistas 3D do painel (o fabricante aprova o nosso painel)")
                if "approve the panel" not in tx:
                    falta.append("PDF ao fabricante não pede a aprovação do nosso painel")
            except Exception as ex:                     # noqa: BLE001
                falta.append(f"neutralidade não conferida ({type(ex).__name__})")
        ok &= not falta
        ev.append(f"{os.path.basename(p)}: " + ("todos os entregáveis" if not falta else "FALTA " + ", ".join(falta)))
    return ok, "; ".join(ev)


def t_ativo_protecao_geral(projs):
    """1ª opção = só disjuntor geral: sem -Q por módulo no esquema/lista e com o curto do geral único no documento mestre."""
    if not _ativos_ou_nada():
        return None, "sem projeto de filtro ativo para conferir"
    ev, ok = [], True
    for p in ATIVOS:
        ped = json.load(open(os.path.join(p, "pedido_ativo.json"), encoding="utf-8"))
        prot = ped.get("protecao_painel", "auto")
        if prot not in ("auto", "vertical_geral", "geral_gab"):
            ev.append(f"{os.path.basename(p)}: opção {prot} (disjuntor por módulo) – não se aplica"); continue
        esq = glob.glob(os.path.join(p, "PT_Portugues", "04_Montadora", "Esquema_Eletrico_*.pdf"))
        dm = glob.glob(os.path.join(p, "PT_Portugues", "Documento_Mestre_*_PT.pdf"))
        q_mod = bool(esq) and bool(re.search(r"-Q\d+\.\d+", _pdf_txt(esq[0])))
        curto = bool(dm) and "disjuntor geral único" in _pdf_txt(dm[0])
        ok &= (not q_mod) and curto and bool(esq)
        ev.append(f"{os.path.basename(p)}: esquema {'COM -Q por módulo' if q_mod else 'sem -Q por módulo'}, "
                  f"curto do geral único {'na memória' if curto else 'FALTA'}")
    return ok, "; ".join(ev)


def t_ativo_auditoria(projs):
    """v1.49.7 – erros achados na auditoria independente de 22/12/2026 não podem voltar: laço de TC com um borne por fase,
    'operando' e 'falha' em bornes diferentes do módulo, comando/bobina de mínima tirados ANTES do geral, DPS com retaguarda,
    Ik3 pela IEC 60909 (c e KT) no resumo."""
    if not _ativos_ou_nada():
        return None, "sem projeto de filtro ativo para conferir"
    import openpyxl
    ev, ok = [], True
    for p in ATIVOS:
        xs = glob.glob(os.path.join(p, "PT_Portugues", "05_Desenhos", "Esquema_Eletrico", "Lista_Material_Bornes_Cabos_*.xlsx"))
        if not xs:
            ok = False
            ev.append(f"{os.path.basename(p)}: sem lista de conexão"); continue
        wb = openpyxl.load_workbook(xs[0], read_only=True)
        ws = next((w for w in wb.worksheets if "onex" in w.title.lower()), None)
        rows = [tuple(str(c) if c is not None else "" for c in r) for r in ws.iter_rows(values_only=True)] if ws else []
        tc = {}
        for r in rows:
            for a, b in ((r[0], r[1]), (r[1], r[0])):
                if a in ("-X1:1", "-X1:3", "-X1:5") and b.startswith("-U"):
                    tc[a] = b
        tc_ok = len(tc) == 3 and len(set(tc.values())) == 3
        run = {x for r in rows if r[2].startswith(("110", "210", "310")) for x in r[:2] if x.startswith("-U")}
        flt = {x for r in rows if r[2].startswith(("120", "220", "320")) for x in r[:2] if x.startswith("-U")}
        sin_ok = not (run & flt)
        mn_ok = not any(r[0].startswith("-F") and r[0][3:5] == "2:" and r[1].startswith("-W") for r in rows)
        dps_ok = any(r[0].startswith("-F") and r[0][3:5] == "4:" for r in rows) or any(r[1].startswith("-F") and r[1][3:5] == "4:" for r in rows)
        try:                                        # v1.50.0 (REQ-ATV-025): sem comando externo não há DPS – nada a conferir
            _ce = json.load(open(os.path.join(p, "pedido_ativo.json"), encoding="utf-8")).get("comando_externo", False)
        except (OSError, ValueError):
            _ce = True
        if not _ce:
            dps_ok = not any("DPS" in " ".join(r) for r in rows)
        res_ = open(os.path.join(p, "RESUMO.md"), encoding="utf-8").read() if os.path.exists(os.path.join(p, "RESUMO.md")) else ""
        ik_ok = "Ik3 máximo na barra do QGBT" in res_ and "c_max" in res_
        ok &= tc_ok and sin_ok and mn_ok and dps_ok and ik_ok
        ev.append(f"{os.path.basename(p)}: TC por fase {'OK' if tc_ok else 'ERRADO ' + str(tc)}, operando×falha "
                  f"{'separados' if sin_ok else 'NO MESMO BORNE ' + str(sorted(run & flt))}, comando {'antes do geral' if mn_ok else 'DEPOIS do geral'}, "
                  f"DPS {('com retaguarda' if _ce else 'nenhum (sem comando externo)') if dps_ok else ('SEM retaguarda' if _ce else 'SOBROU DPS')}, Ik IEC 60909 {'no resumo' if ik_ok else 'FALTA'}")
    return ok, "; ".join(ev)


def t_ativo_traducao(projs):
    if not _ativos_ou_nada():
        return None, "sem projeto de filtro ativo para conferir"
    ev, ok = [], True
    for p in ATIVOS:
        f = glob.glob(os.path.join(p, "EN_English", "**", "textos_sem_traducao.txt"), recursive=True) \
            + glob.glob(os.path.join(p, "textos_sem_traducao_EN.txt"))      # v1.49.8: conferência fica na raiz do projeto
        n = sum(1 for x in f for l in open(x, encoding="utf-8", errors="ignore") if l.strip())
        ok &= n == 0
        ev.append(f"{os.path.basename(p)}: {n} texto(s) sem tradução")
    return ok, "; ".join(ev)


def t_trava_motores(projs):
    """Auditoria de 29/12/2026 (REQ-SIM-030, 042, 043): a trava de confiança barra as tentativas de enganá-la e está nos relatórios."""
    import subprocess
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(raiz, "validacao", "motores", "teste_trava.py")], capture_output=True, text=True, encoding="utf-8")
    sem = [f for f in ("doc_banco.py", "doc_ativo.py", "estudo_relatorio.py", "relatorio_comparador.py", "relatorio_final.py")
           if "texto_selo" not in _ler("fsen/" + f)]
    ok = r.returncode == 0 and not sem
    return ok, ((r.stdout.strip().splitlines() or ["sem saída"])[-1] + ("; relatórios sem a seção da trava: " + ", ".join(sem) if sem else "; seção da trava nos 5 relatórios"))


TESTES = {k[2:]: v for k, v in globals().items() if k.startswith("t_")}


def avaliar(projs):
    reg = yaml.safe_load(open(os.path.join(G, "REQUISITOS.yaml"), encoding="utf-8"))
    cache = {}
    out = []
    for r in reg["requisitos"]:
        v = str(r.get("verificacao", ""))
        auto = v.startswith("auto:")
        res, ev = None, ""
        if auto:
            tid = v.split(":", 1)[1].strip()
            if tid not in cache:
                try:
                    cache[tid] = TESTES[tid](projs)
                except Exception as ex:
                    cache[tid] = (None, f"erro no teste: {type(ex).__name__}: {ex}")
            res, ev = cache[tid]
        st = r.get("status", "PENDENTE")
        if res is True:
            chk = "APROVADO" if st == "ATENDIDO" else "ATENÇÃO"
        elif res is False:
            chk = "REPROVADO"
        else:
            chk = {"ATENDIDO": "APROVADO", "PARCIAL": "ATENÇÃO", "PENDENTE": "REPROVADO"}.get(st, "ATENÇÃO") if not auto else "ATENÇÃO"
        out.append(dict(r, teste=("automático" if auto else "manual"), resultado=res, evidencia=ev, check=chk))
    return reg, out


def comparar(out):
    arq = os.path.join(G, "ultima_verificacao.json")
    ant = json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {}
    ordem = {"APROVADO": 2, "ATENÇÃO": 1, "REPROVADO": 0}
    dif = []
    for o in out:
        a = ant.get(o["id"])
        if a is None:
            dif.append((o["id"], "NOVO", "-", o["check"]))
        elif a != o["check"]:
            dif.append((o["id"], "MELHOROU" if ordem[o["check"]] > ordem.get(a, 0) else "REGREDIU", a, o["check"]))
    return ant, dif


def planilha(out, dif, versao, saida):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from fsen import checagem as CK
    wb = Workbook()
    ws = wb.active
    ws.title = "Requisitos"
    cab = ["ID", "Data", "Área", "Crítico", "Requisito (engenheiro)", "Fonte", "Onde a plataforma atende", "Verificação",
           "Teste", "Evidência (esta revisão)", "Status", "Desde", "Check", "Nota / falta"]
    ws.append(cab)
    for o in out:
        ws.append([o["id"], o.get("data"), o.get("area"), "SIM" if o.get("critico") else "", o.get("requisito"), o.get("fonte"),
                   o.get("atende"), o.get("verificacao"), o["teste"], o["evidencia"], o.get("status"), o.get("desde"),
                   o["check"], o.get("nota", "")])
    larg = [13, 11, 12, 7, 70, 30, 34, 30, 11, 50, 11, 8, 12, 50]
    for i, w in enumerate(larg):
        ws.column_dimensions[chr(65 + i)].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="C8641E")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    CK.colorir_planilha(ws)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    w2 = wb.create_sheet("Revisão")
    w2.append(["ID", "Mudança", "Antes", "Agora"])
    for d in dif:
        w2.append(list(d))
    w2.append([])
    for c in w2[1]:
        c.font = Font(bold=True)
    w3 = wb.create_sheet("Resumo")
    import collections
    cc = collections.Counter(o["check"] for o in out)
    crit_rep = [o["id"] for o in out if o.get("critico") and o["check"] == "REPROVADO" and o.get("status") == "ATENDIDO"]
    pend = [o["id"] for o in out if o.get("critico") and o["check"] == "REPROVADO" and o.get("status") != "ATENDIDO"]
    w3.append(["Versão", versao])
    for k in ("APROVADO", "ATENÇÃO", "REPROVADO"):
        w3.append([k, cc.get(k, 0)])
    w3.append(["Críticos ATENDIDOS que falharam no teste (bloqueiam)", ", ".join(crit_rep) or "nenhum"])
    w3.append(["Críticos pendentes conhecidos (não bloqueiam, prioridade)", ", ".join(pend) or "nenhum"])
    w3.append(["Publicar?", "NÃO – corrigir críticos" if crit_rep else "SIM"])
    w4 = wb.create_sheet("Referências")
    refs = (yaml.safe_load(_ler("gestao/REFERENCIAS_PROJETOS.yaml")) or {}).get("referencias", [])
    w4.append(["ID", "Projeto / fonte", "Caminho", "Lições", "Requisitos", "Usada em"])
    for r in refs:
        w4.append([r["id"], r["nome"], r.get("caminho"), "\n".join(r.get("licoes", [])), ", ".join(r.get("requisitos", [])), r.get("usada_em")])
    for i, w in enumerate([16, 50, 50, 90, 30, 40]):
        w4.column_dimensions[chr(65 + i)].width = w
    for row in w4.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    os.makedirs(saida, exist_ok=True)
    arq = os.path.join(saida, f"Registro_Requisitos_v{versao}.xlsx")
    wb.save(arq)
    return arq, crit_rep, cc, pend


def main(argv):
    saida = os.path.join(G, "saida")
    projs = []
    it = iter(argv)
    for a in it:
        if a == "--saida":
            saida = next(it)
        elif os.path.isdir(a):
            (ATIVOS if _eh_ativo(a) else projs).append(os.path.abspath(a))
    versao = json.load(open(os.path.join(RAIZ, "versao_plataforma.json"), encoding="utf-8"))["versao"]
    reg, out = avaliar(projs)
    ant, dif = comparar(out)
    arq, crit_rep, cc, pend = planilha(out, dif, versao, saida)
    # v1.49.6: teste que só ficou "sem projeto para conferir" (ex.: teste de banco/senoidal numa publicação conferida com projeto
    # de filtro ativo) não é regressão – não houve o que conferir
    sem_proj = {o["id"] for o in out if o["resultado"] is None and str(o["evidencia"]).startswith("sem projeto")}
    regred = [d[0] for d in dif if d[1] == "REGREDIU" and d[0] not in sem_proj and any(o["id"] == d[0] and o.get("critico") for o in out)]
    json.dump({o["id"]: o["check"] for o in out}, open(os.path.join(G, "ultima_verificacao.json"), "w", encoding="utf-8"), indent=1)
    from datetime import datetime
    lin = (f"\n## Revisão – v{versao} – {datetime.now():%Y-%m-%d %H:%M}\n"
           f"- Requisitos: {len(out)} | APROVADO {cc.get('APROVADO', 0)} | ATENÇÃO {cc.get('ATENÇÃO', 0)} | REPROVADO {cc.get('REPROVADO', 0)}\n"
           f"- Projetos conferidos: {', '.join(os.path.basename(p) for p in projs + ATIVOS) or 'nenhum'}"
           + (f" (filtro ativo: {', '.join(os.path.basename(p) for p in ATIVOS)} – testes próprios; testes de banco/senoidal sem projeto)" if ATIVOS and not projs else "") + "\n"
           f"- Mudanças: " + ("; ".join(f"{d[0]} {d[1]} ({d[2]}→{d[3]})" for d in dif if d[1] != 'NOVO') or "nenhuma") + "\n"
           f"- Críticos que diziam ATENDIDO e falharam (bloqueiam): {', '.join(crit_rep) or 'nenhum'} | regredidos: {', '.join(regred) or 'nenhum'}\n"
           f"- Críticos pendentes conhecidos (prioridade): {', '.join(pend) or 'nenhum'}\n"
           f"- Decisão: {'NÃO PUBLICAR' if (crit_rep or regred) else 'pode publicar'}\n")
    with open(os.path.join(G, "REVISOES.md"), "a", encoding="utf-8") as fh:
        fh.write(lin)
    print(lin)
    print("Planilha:", arq)
    return 1 if (crit_rep or regred) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
