"""Casos do filtro ativo da CASAN no modelo completo, TODOS a partir do cadastro do caso (dados/casos_campo/casan_erab_chapeco.yaml,
alternativa ahf_sic_completo) – a mesma rede validada contra a medição (dois trafos separados, cabos por fase, fundo da MT).

Substitui os casos de 29/12/2026 (gestao/saida/casan_erab/nivel_v164), que usavam a rede antiga do artigo (casan_atp.base).
uso: python casan_ahf_cadastro.py [nome,nome,...] [--esperar ARQUIVO]     (um ATP por vez; --esperar: só começa quando ARQUIVO tiver conteúdo)
Saída: gestao/saida/casan_erab/nivel_cadastro/<nome>.json (mesmo formato de casan_ahf.py) + deck; o .pl4 só fica no caso sic50.
"""
import json
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fsen import atp_ativo as aa, casos_campo as CC

OUT = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "nivel_cadastro")
# linha IGBT do mesmo fabricante: 20 kHz, tempo morto 2 µs, filtro de saída MEDIDO na unidade de 150 A (validacao/coepower_150a),
# módulos independentes (cada um lê o TC) com taxa de compensação 0,95 – PREMISSA, como no estudo da Fraport
IGBT = dict(fs=20e3, t_morto_us=2.0, C_mod=32.3e-6, L2_mod=51e-6, Rd_mod=0.06, paralelo="independente", taxa_comp=0.95)
P5 = [dict(kvar=75, h=4.8, q=50)] * 3
CASOS = {
    "sic50": {},
    "sic25": dict(f_max_hz=1500.0),
    "sic13": dict(f_max_hz=780.0),
    "sic_eta80": dict(eta_comp=0.80),
    "igbt50": IGBT,
    "sic50_err": dict(erro_L=-0.2, erro_tc=-0.01),             # controle supõe indutância 20 % menor; TC com −1 % de relação
    "igbt50_err": dict(IGBT, erro_L=-0.2, erro_tc=-0.01),
    "hibrido": dict(n_mod=2, grupos=2, f_max_hz=780.0, passivo=P5 + [dict(kvar=75, h=6.8, q=50), dict(kvar=75, h=10.5, q=2.0, tipo="passa_alta")]),
}


def medir(pl4, r):
    import casan_atp as ca                                   # mesma medida do artigo (THD até a 50ª, bandas de 500 Hz)
    return ca.medir(pl4, r)


def rodar(nome):
    r = CC.rede("casan_erab_chapeco", alternativa="ahf_sic_completo", **CASOS[nome])
    t0 = time.time()
    out = aa.caso_completo(r, nome, OUT, log=lambda *a: None, tmax=0.40)
    sim = medir(out["com"], out["r"])
    sim["sem"] = {k: {g: v[g] for g in ("V1", "I1", "THDv", "THDi")} for k, v in medir(out["sem"], out["r"]).items()}
    sim["convergencia_THDi"] = [float(x) for x in out.get("convergencia", [])]
    sim["regime"] = out.get("regime") or aa.regime(out["com"], out["r"])
    sim["conferencias"] = out.get("conferencias")
    sim["I_harm_necessaria"], sim["fator_limite"], sim["tempo_s"] = out.get("I_harm_necessaria"), out.get("fator_limite"), round(time.time() - t0)
    sim["campos"] = {k: v for k, v in CASOS[nome].items() if k != "passivo"}
    json.dump(sim, open(os.path.join(OUT, nome + ".json"), "w", encoding="utf-8"), indent=1, default=float)
    if nome != "sic50":                                      # .pl4 grande (120 a 340 MB): fica só o do caso principal
        for a in out["arquivos"]:
            try:
                os.remove(os.path.splitext(a)[0] + ".pl4")
            except OSError:
                pass
    print("%-11s %4d s | regime %s | THDv %s | THDi %s | limite %.2f" % (
        nome, sim["tempo_s"], sim["regime"].get("ok"), " / ".join("%.2f" % sim[k]["THDv"] for k in "ABC"),
        " / ".join("%.2f" % sim[k]["THDi"] for k in "ABC"), sim["fator_limite"] or 0), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--esperar" in a:
        arq = a[a.index("--esperar") + 1]
        a = [x for x in a if x not in ("--esperar", arq)]
        t0 = time.time()
        while os.path.getsize(arq) == 0 and time.time() - t0 < 3600:
            time.sleep(10)
    os.makedirs(OUT, exist_ok=True)
    for n in (a[0].split(",") if a else list(CASOS)):
        try:
            rodar(n)
        except Exception as e:                               # noqa: BLE001 – um caso que falha não derruba a fila
            print("%-11s FALHOU: %s: %s" % (n, type(e).__name__, str(e)[:300]), flush=True)
