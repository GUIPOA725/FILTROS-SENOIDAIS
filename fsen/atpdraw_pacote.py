"""Pacote da rede para o ATPDraw (REQ-SIM-012/013/015): uma ação só, na tela ou por comando, monta tudo.

  python -m fsen.atpdraw_pacote PASTA_OU_DECK.atp [--destino PASTA] [--rodar] [--terceiros --termo NOME]
  python -m fsen.atpdraw_pacote --comparar PASTA_DO_PACOTE

<destino>/<caso>/<caso>.xml        rede em unifilar: abrir no ATPDraw e apertar F2 (o ATPDraw grava o .atp/.pl4 dele aqui)
<destino>/<caso>/plataforma/       deck e .pl4 que a plataforma rodou (referência da comparação)
<destino>/<caso>/LEIA-ME.txt       como abrir, rodar e comparar"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from typing import Any, Dict, List

from . import atp as A
from . import atpdraw_unifilar as U

LEIA = """REDE DO ATPDRAW - {caso}

1. Abrir {caso}.xml no ATPDraw (File > Open).
2. Na aba Simulation, marcar "Skip 'Same node name' test" (o ATPDraw não guarda esta marca: marcar a cada abertura).
   Se aparecer "Same name on different nodes. Accept?", NÃO aceitar: fechar, marcar a caixa e apertar F2 de novo. Aceitar junta as fases.
3. Apertar F2 (ATP > run ATP).
4. O resultado ({caso}.pl4) sai nesta pasta. A referência, rodada pela plataforma com o mesmo solver, está em "plataforma".

Para comparar canal a canal: botão "Comparar" da plataforma ou  python -m fsen.atpdraw_pacote --comparar "<esta pasta>"
"""

LEIA_T = """ATPDRAW NETWORK - {caso}

1. Open {caso}.xml in ATPDraw (File > Open).
2. Simulation tab: tick "Skip 'Same node name' test" (ATPDraw does not store it: tick it each time the file is opened).
   If "Same name on different nodes. Accept?" appears, do NOT accept: close it, tick the box and press F2 again. Accepting merges the phases.
3. Press F2 (ATP > run ATP).
4. The result ({caso}.pl4) is written to this folder. The reference run, same ATP solver, is in "reference".
"""


def decks(alvo: str) -> List[str]:
    """Decks do alvo: o próprio .atp, ou os da pasta (sem repetir os que o ATPDraw gerou nem os que já estão num pacote)."""
    if alvo.lower().endswith(".atp"):
        return [alvo]
    out = []
    for r, d, fs in os.walk(alvo):
        d[:] = [x for x in d if x.lower() != "atpdraw"]
        for f in sorted(fs):
            if f.lower().endswith(".atp"):
                with open(os.path.join(r, f), encoding="latin-1") as h:
                    if "ATPDRAW" not in h.read(1500).upper():
                        out.append(os.path.join(r, f))
    return out


def _neutro(texto: str) -> str:
    """Tira os comentários do deck (cliente, projeto, fabricante). O MODELS fica igual; comentário de coluna não altera a simulação."""
    return "\n".join(l for l in texto.splitlines() if not re.match(r"C(\s|$)", l) or re.match(r"C\s+dT", l)) + "\n"


def proibidos(texto: str, termos) -> List[str]:
    return sorted({t for t in termos if t and re.search(re.escape(t), texto, re.I)})


def montar(alvo: str, destino: str = "", rodar: bool = False, terceiros: bool = False, termos=(), log=print) -> List[Dict[str, Any]]:
    """Monta o pacote de cada deck. rodar=True refaz a rodada do ATP; senão usa o .pl4 ao lado do deck, se não for mais velho que ele.
    terceiros=True: título neutro, sem comentários; se sobrar algum dos `termos` (cliente, fornecedor), o caso não sai."""
    base = alvo if os.path.isdir(alvo) else os.path.dirname(os.path.abspath(alvo))
    destino = destino or os.path.join(base, "ATPDraw_terceiros" if terceiros else "ATPDraw")
    lista, out, usados = decks(alvo), [], set()
    for n, arq in enumerate(lista, 1):
        caso = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(os.path.basename(arq))[0])
        if terceiros:
            caso = f"case_{n}"
        if caso in usados:                                    # mesmo nome em pastas diferentes
            caso = f"{caso}_{n}"
        usados.add(caso)
        r: Dict[str, Any] = dict(caso=caso, deck=arq, ok=False)
        out.append(r)
        try:
            with open(arq, encoding="latin-1") as h:
                texto = h.read()
            if terceiros:
                texto = _neutro(texto)
                sobra = proibidos(texto, termos)
                if sobra:
                    raise ValueError(f"o deck ainda cita {sobra}; não vai para terceiros")
            p = os.path.join(destino, caso)
            ref = os.path.join(p, "reference" if terceiros else "plataforma")
            os.makedirs(ref, exist_ok=True)
            xml, rot = os.path.join(p, caso + ".xml"), os.path.splitext(arq)[0] + "_rotulos.json"
            rj = os.path.join(p, caso + "_rotulos.json")
            if os.path.exists(rot):
                with open(rot, encoding="utf-8") as h:
                    q = json.load(h)
                if terceiros:                                 # potências e cabos podem ir; título e texto com nome proibido, não
                    q = {k: v for k, v in q.items() if k != "titulo" and not proibidos(str(v), termos)}
                with open(rj, "w", encoding="utf-8") as h:
                    json.dump(q, h, ensure_ascii=False, indent=1)
            r["desenho"] = U.ao_lado(texto, xml, caso)
            if terceiros:
                U.ingles(xml)
                if os.path.exists(rj):                        # só servia para desenhar
                    os.remove(rj)
            d2 = os.path.join(ref, caso + ".atp")
            with open(d2, "w", encoding="latin-1", newline="\r\n") as h:
                h.write(texto)
            pl4 = os.path.splitext(arq)[0] + ".pl4"
            if not rodar and os.path.exists(pl4) and os.path.getmtime(pl4) >= os.path.getmtime(arq):
                shutil.copy2(pl4, os.path.join(ref, caso + ".pl4"))
                r["pl4"] = "copiado"
            elif rodar:
                q = A.rodar_atp(d2)
                if not q["ok"]:
                    raise RuntimeError("o ATP não terminou: " + q["msg"][-300:])
                r["pl4"] = "rodado"
                for x in os.listdir(ref):                     # sobras da rodada (o .lis e o .dbg trazem caminhos deste PC)
                    if x not in (caso + ".atp", caso + ".pl4"):
                        os.remove(os.path.join(ref, x))
            else:
                r["pl4"] = "falta rodar"
            with open(os.path.join(p, "LEIA-ME.txt"), "w", encoding="utf-8") as h:
                h.write(LEIA_T.format(caso=caso) if terceiros else LEIA.format(caso=caso))
            r.update(ok=True, xml=xml, pasta=p)
        except Exception as e:                                # noqa: BLE001 – um caso com erro não para os outros
            r["erro"] = f"{type(e).__name__}: {e}"
        log(f"{caso}: " + (f"{r['desenho']}, resultado da plataforma {r['pl4']}" if r["ok"] else r["erro"]))
    return out


def comparar(pasta: str, limite_pct: float = 0.1) -> Dict[str, Any]:
    """Compara o .pl4 que o ATPDraw gravou no pacote com o da plataforma e grava Comparacao_canal_a_canal.txt."""
    from .atpdraw_compara import comparar as cmp
    caso = os.path.basename(os.path.normpath(pasta))
    a, b = os.path.join(pasta, "reference" if os.path.isdir(os.path.join(pasta, "reference")) else "plataforma", caso + ".pl4"), os.path.join(pasta, caso + ".pl4")
    for x, quem in ((a, "da plataforma"), (b, "do ATPDraw (abrir a rede e apertar F2)")):
        if not os.path.exists(x):
            return dict(ok=False, msg=f"falta o resultado {quem}")
    if os.path.getmtime(b) < os.path.getmtime(os.path.join(pasta, caso + ".xml")):
        return dict(ok=False, msg="o resultado do ATPDraw é mais antigo que a rede: rodar de novo (F2)")
    r = cmp(a, b)
    igual = bool(r["canais"]) and not r["so_plataforma"] and r["pontos"][0] == r["pontos"][1] and r["pior_pct"] <= limite_pct
    msg = (f"{'IGUAL' if igual else 'DIFERENTE'}: {len(r['canais'])} canais, {r['pontos'][0]} x {r['pontos'][1]} pontos, "
           f"maior diferença {r['pior_pct'] or 0:.5f} %" + (f"; só na plataforma: {', '.join(r['so_plataforma'])}" if r["so_plataforma"] else ""))
    with open(os.path.join(pasta, "Comparacao_canal_a_canal.txt"), "w", encoding="utf-8") as h:
        h.write(msg.replace(".", ",") + "\n\ncanal | rms plataforma | rms ATPDraw | maior diferença no ponto | diferença (%)\n")
        for k, v in sorted(r["canais"].items(), key=lambda kv: -kv[1][3]):
            h.write(f"{k} | {v[0]:.5f} | {v[1]:.5f} | {v[2]:.3g} | {v[3]:.5f}\n".replace(".", ","))
    return dict(ok=igual, msg=msg, **r)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="fsen.atpdraw_pacote", description="rede do ATPDraw pronta, do mesmo deck do ATP")
    p.add_argument("alvo")
    p.add_argument("--destino", default="")
    p.add_argument("--rodar", action="store_true")
    p.add_argument("--terceiros", action="store_true")
    p.add_argument("--termo", action="append", default=[], help="nome que não pode sair no pacote para terceiros")
    p.add_argument("--comparar", action="store_true")
    a = p.parse_args(argv)
    if a.comparar:
        r = comparar(a.alvo)
        print(r["msg"])
        return 0 if r["ok"] else 1
    r = montar(a.alvo, a.destino, a.rodar, a.terceiros, a.termo)
    return 0 if r and all(x["ok"] for x in r) else 1


if __name__ == "__main__":
    raise SystemExit(main())
