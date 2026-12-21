"""DXF → DWG (AutoCAD) pelo ODA File Converter gratuito (Open Design Alliance) – v1.46.1.

A plataforma desenha em DXF (ezdxf); quando o ODA File Converter está instalado na máquina, cada DXF do projeto ganha um
.dwg ao lado (versão AutoCAD 2018, abre no AutoCAD/LT 2018 ou mais novo). Sem o conversor nada quebra: fica só o DXF, que o
AutoCAD também abre, e o log diz como instalar.
"""
from __future__ import annotations

import glob
import os

LINK = "https://www.opendesign.com/guestfiles/oda_file_converter"
VERSAO = "R2018"


def exe() -> str:
    """Caminho do ODAFileConverter.exe (variável FSEN_ODAFC ou pastas padrão de instalação), ou "" se não houver."""
    cand = [os.environ.get("FSEN_ODAFC", "")]
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        cand += sorted(glob.glob(os.path.join(base, "ODA", "ODAFileConverter*", "ODAFileConverter.exe")), reverse=True)
    cand += sorted(glob.glob(os.path.join(os.path.expanduser("~"), "FSEN_ferramentas", "ODA*", "**", "ODAFileConverter.exe"),
                             recursive=True))                     # extraído sem administrador (msiexec /a)
    return next((c for c in cand if c and os.path.isfile(c)), "")


def disponivel() -> bool:
    return bool(exe())


def converter_pasta(pasta: str, log=print) -> list[str]:
    """Gera um .dwg ao lado de cada .dxf da pasta (e subpastas). Devolve a lista de DWG gerados."""
    dxfs = [os.path.join(r, f) for r, _, fs in os.walk(pasta) for f in fs if f.lower().endswith(".dxf")]
    if not dxfs:
        return []
    caminho = exe()
    if not caminho:
        log(f"   (DWG não gerado: ODA File Converter não instalado – os {len(dxfs)} DXF abrem no AutoCAD; "
            f"para sair também em DWG instale o conversor gratuito: {LINK})")
        return []
    import ezdxf
    from ezdxf.addons import odafc
    ezdxf.options.set("odafc-addon", "win_exec_path", f'"{caminho}"')
    feitos, erros = [], []
    for f in dxfs:
        alvo = os.path.splitext(f)[0] + ".dwg"
        try:
            odafc.convert(f, alvo, version=VERSAO, audit=True, replace=True)
            feitos.append(alvo)
        except Exception as ex:                                     # um arquivo com problema não derruba o projeto
            erros.append(f"{os.path.basename(f)}: {type(ex).__name__}")
    log(f"   DWG (AutoCAD {VERSAO[1:]}): {len(feitos)} de {len(dxfs)} desenhos convertidos pelo ODA File Converter"
        + (f" – falharam: {', '.join(erros)}" if erros else ""))
    return feitos
