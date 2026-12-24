"""Trabalhador da ponte com a PlataformaPROTECAO (v1.50.0, REQ-INT-002) – roda num PROCESSO SEPARADO, nunca dentro da FSEN.

Uso:  python ponte_protecao_worker.py montar <pasta_GeradorProtecao> <pasta_de_dados_COPIADA> <saida.json> [<pasta_ptw>]
      python ponte_protecao_worker.py anotar <pasta_GeradorProtecao> <modelo_rede.json> <saida.json>

Chama SÓ a montagem da rede da PlataformaPROTECAO (`protecao.estudo_automatico.montar_rede`): unifilares em PDF/DXF, listas e
folhas de ajuste e, se houver, o estudo PTW anterior (INPUT.RPT) para completar. NÃO roda o estudo completo (que lê desenhos
com IA externa, exporta para o PTW e manda aviso de celular). Avisos desligados (PLATAFORMA_AVISOS=0). Os dados de entrada são
uma CÓPIA feita pela FSEN na pasta de trabalho do projeto de filtros – a pasta do cliente e a da PROTECAO não são tocadas.
"""
import json
import os
import sys
import time

os.environ["PLATAFORMA_AVISOS"] = "0"


def _limpo(x, prof=0):
    """JSON seguro: tira objetos que não serializam e corta estruturas muito fundas."""
    if prof > 12:
        return None
    if isinstance(x, dict):
        return {str(k): _limpo(v, prof + 1) for k, v in x.items() if not str(k).startswith("_")}
    if isinstance(x, (list, tuple)):
        return [_limpo(v, prof + 1) for v in x]
    if isinstance(x, (str, int, float, bool)) or x is None:
        return x
    try:
        return float(x)
    except Exception:
        return str(x)


def _anotar_cabos(modelo):
    """Impedância de cada cabo pela MESMA conta do curto da PROTECAO (rede.z_cabo_km – base dos estudos no PTW)."""
    from protecao import rede as RD
    kv = {b.get("nome"): float(b.get("kv") or 0) for b in modelo.get("barras") or []}
    for c in modelo.get("cabos") or []:
        try:
            r1, x1, r0, x0 = RD.z_cabo_km(c, kv.get(c.get("de")) or kv.get(c.get("para")) or 0.38)
            n = float(c.get("por_fase") or 1) or 1.0
            L = float(c.get("comprimento_m") or 0) / 1000
            c["z_fsen"] = dict(r1_ohm_km=r1, x1_ohm_km=x1, r_ohm=r1 * L / n, x_ohm=x1 * L / n,
                               origem="PlataformaPROTECAO rede.z_cabo_km (mesma base do PTW)")
        except Exception as ex:
            c["z_fsen"] = dict(erro=f"{type(ex).__name__}: {ex}")
    return modelo


if __name__ == "__main__":
    # modos: montar <ger> <dados_copiados> <saida.json> [<pasta_ptw>]   |   anotar <ger> <modelo_rede.json> <saida.json>
    modo, ger, entrada, saida = sys.argv[1:5]
    ptw = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else None
    t0 = time.time()
    try:
        sys.path.insert(0, ger)
        os.chdir(os.path.dirname(saida))
        msgs, n_des, log = [], 0, None
        if modo == "anotar":
            with open(entrada, encoding="utf-8") as fh:
                modelo = json.load(fh)
        else:
            from protecao import estudo_automatico as EA
            modelo, redes, pistas, log = EA.montar_rede(entrada, progresso=msgs.append, ptw=ptw)
            n_des = len(redes or [])
        modelo = _anotar_cabos(_limpo(modelo))
        r = dict(ok=True, modo=modo, modelo=modelo, n_desenhos=n_des, mensagens=msgs[-60:],
                 log=_limpo(log)[-80:] if isinstance(log, list) else _limpo(log), segundos=round(time.time() - t0, 1))
    except Exception as ex:
        import traceback
        r = dict(ok=False, erro=f"{type(ex).__name__}: {ex}", traceback=traceback.format_exc()[-4000:])
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)
