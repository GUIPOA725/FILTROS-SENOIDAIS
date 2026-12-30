"""Trabalhador da ponte com a PlataformaQEE – atribuição harmônica (v1.64.0, REQ-INT-005). Roda num PROCESSO SEPARADO.

Uso:  python ponte_qee_atribuicao_worker.py <pasta_da_QEE> <arquivo_do_analisador> <saida.json> [ficha.json]

Usa a análise da própria PlataformaQEE, sem alterar nem copiar o código dela: lê o arquivo (qee.leitura), roda qee.analise.analisar
e qee.diagnostico.atribuicao_harmonica (regressão Vh × Ih por ordem e fase nos registros de 10 min; origem da corrente – emitida,
imposta ou mista – pelo método do CIGRE/CIRED JWG C4.42 citado no código dela) e grava o resultado em JSON. O cache da QEE fica
desligado; nada é gravado na pasta dela nem na do cliente. Este arquivo não importa nada da FSEN.
"""
import json
import os
import sys
import traceback


def _f(x):
    try:
        x = float(x)
        return None if x != x else round(x, 6)
    except Exception:
        return None


def main(qee, arq, saida, ficha=None):
    sys.path.insert(0, qee)
    out = dict(ok=False, arquivo=arq)
    try:
        from qee import leitura as L, analise as AN, diagnostico as DG
        f = dict(arquivo=arq, arquivo_txt=arq, analisador="Dranetz", tipo_carga="carga", vn_ff=380.0, vn_fn=380.0 / 3 ** 0.5)
        if ficha and os.path.isfile(ficha):
            f.update(json.load(open(ficha, encoding="utf-8")))
        if "vn_fn" not in (json.load(open(ficha, encoding="utf-8")) if ficha and os.path.isfile(ficha) else {}):
            f["vn_fn"] = float(f["vn_ff"]) / 3 ** 0.5
        try:
            df = L.ler_txt(arq, usar_cache=False, log=lambda *a: None)
        except TypeError:
            df = L.ler_txt(arq, log=lambda *a: None)
        R = AN.analisar(df, f, log=lambda *a: None)
        ordens = tuple(h for h in (3, 5, 7, 9, 11, 13, 15, 17, 19, 23, 25) if h <= R.get("NV", 49))
        itens = DG.atribuicao_harmonica(R, ordens=ordens, cfg=f)
        lst = []
        for it in itens:
            ci = it.get("corr_I") or {}
            lst.append(dict(ordem=int(it["ordem"]), fase=str(it["fase"]), vh95_pct=_f(it.get("vh95")), ih95_A=_f(it.get("ih95")),
                            r=_f(it.get("r")), Z_ohm=_f(it.get("Z")), fundo_V=_f(it.get("fundo_V")), contrib=_f(it.get("contrib")),
                            conclusao=it.get("conclusao"), origem_corrente=ci.get("classe"), r2_origem=_f(ci.get("r2")),
                            ressonancia=bool(it.get("ressonancia")), obs=it.get("obs")))
        z1 = None
        try:
            z1 = _f(DG._z_rede(R))
        except Exception:
            pass
        out.update(ok=True, itens=lst, z_rede_60hz_ohm=z1, n_registros=int(len(R["h"])), intervalo_harm_min=_f(R.get("int_harm")),
                   metodo="qee.diagnostico.atribuicao_harmonica (regressão Vh × Ih, registros agregados)")
    except Exception as ex:                                     # noqa: BLE001
        out.update(erro=f"{type(ex).__name__}: {ex}", rastro=traceback.format_exc()[-1500:])
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:5])
