"""Casos do filtro ativo da CASAN no modelo completo, TODOS a partir do cadastro do caso (dados/casos_campo/casan_erab_chapeco.yaml,
alternativa ahf_sic_completo) – a mesma rede validada contra a medição (dois trafos separados, cabos por fase, fundo da MT).

Substitui os casos de 29/12/2026 (gestao/saida/casan_erab/nivel_v164), que usavam a rede antiga do artigo (casan_atp.base).
uso: python casan_ahf_cadastro.py [nome,nome,...] [--esperar ARQUIVO] [--ler]    (--ler: refaz o .json dos .pl4 já calculados)
         (um ATP por vez; --esperar: só começa quando ARQUIVO tiver conteúdo)
Saída: gestao/saida/casan_erab/nivel_cadastro/<nome>.json (mesmo formato de casan_ahf.py) + deck; o .pl4 só fica no caso sic50.
"""
import json
import math
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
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
    # investigação da linha IGBT (31/12/2026): uso normal até a 25ª; e até a 50ª com o filtro de saída do SiC (separa filtro de saída × controle)
    "igbt25": dict(IGBT, f_max_hz=1500.0),
    "igbt50_lcl_sic": dict(fs=20e3, t_morto_us=2.0, paralelo="independente", taxa_comp=0.95),
    # HIPÓTESE (31/12/2026): na Ecoplan o pico de ressonância do módulo real sobe de 3,75 kHz (sem carga) para 6,25 kHz (144 A);
    # se for queda de indutância com a corrente, L1 e L2 valem ≈ 0,23 do valor de pequeno sinal. Caso de sensibilidade, não é resultado.
    "igbt50_sat": dict(IGBT, L1_mod=57.5e-6, L2_mod=11.7e-6),
    "hibrido": dict(n_mod=2, grupos=2, f_max_hz=780.0, passivo=P5 + [dict(kvar=75, h=6.8, q=50), dict(kvar=75, h=10.5, q=2.0, tipo="passa_alta")]),
}


def medir(pl4, r):
    """Mesma medida do artigo (casan_atp.medir, copiada: aquele módulo monta a rede antiga ao ser importado): por fase, fundamental,
    THD até a 50ª, ordens em % (V) e em A (I), bandas de 500 Hz de 1,5 a 14 kHz. Janela de 12 ciclos no fim."""
    t, D = pl4["t"], pl4["dados"]
    res = {}
    for k in "ABC":
        f, Av, _ = aa.espectro_rms(t, aa._ser(D, f"V:BUS{k}"), r.f1)
        f, Ai, _ = aa.espectro_rms(t, aa._ser(D, f"I:TR{k}-BUS{k}"), r.f1)
        v1, i1 = Av[2], Ai[2]
        hs = (5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37)
        bandas = {str(lo): float(math.sqrt(np.sum(Av[(f >= lo) & (f < lo + 500)] ** 2) / 2)) for lo in range(1500, 14000, 500)}
        sel = (f >= 1500) & (f < 14000)
        res[k] = {"V1": v1 / math.sqrt(2), "I1": i1 / math.sqrt(2),
                  "THDv": 100 * math.sqrt(sum(Av[2 * h] ** 2 for h in range(2, 51))) / v1,
                  "THDi": 100 * math.sqrt(sum(Ai[2 * h] ** 2 for h in range(2, 51))) / i1,
                  "Vh": {str(h): 100 * Av[2 * h] / v1 for h in hs}, "Ih": {str(h): Ai[2 * h] / math.sqrt(2) for h in hs},
                  "Vhf_pct": 100 * math.sqrt(np.sum(Av[sel] ** 2) / 2) / (v1 / math.sqrt(2)), "bandas": bandas}
    return res


def i_modulos(pl4, r):
    """Corrente eficaz de cada módulo (fase A, último ciclo de 60 Hz × 12) em A – para ver quem está no limite de corrente."""
    t, D = pl4["t"], pl4["dados"]
    m = t > t[-1] - 12 / r.f1
    out = []
    for g in range(max(1, int(r.grupos))):
        try:
            out.append(float(np.sqrt(np.mean(np.asarray(aa._ser_ahf(D, g), float)[m] ** 2))))
        except KeyError:
            pass
    return out


def gravar(nome, r, p_sem, p_com, extra):
    sim = medir(p_com, r)
    sim["sem"] = {k: {g: v[g] for g in ("V1", "I1", "THDv", "THDi")} for k, v in medir(p_sem, r).items()}
    sim["regime"] = extra.pop("regime", None) or aa.regime(p_com, r)
    sim["I_modulo_A"] = i_modulos(p_com, r)
    sim["I_mod_nominal_A"] = float(r.I_mod) * int(r.n_mod) / max(1, int(r.grupos))
    sim.update(extra)
    sim["campos"] = {k: v for k, v in CASOS[nome].items() if k != "passivo"}
    json.dump(sim, open(os.path.join(OUT, nome + ".json"), "w", encoding="utf-8"), indent=1, default=float)
    print("%-11s %4s s | regime %s | THDv %s | THDi %s | módulo %s A de %.0f" % (
        nome, sim.get("tempo_s", "-"), sim["regime"].get("ok"), " / ".join("%.2f" % sim[k]["THDv"] for k in "ABC"),
        " / ".join("%.2f" % sim[k]["THDi"] for k in "ABC"), " ".join("%.0f" % x for x in sim["I_modulo_A"]), sim["I_mod_nominal_A"]), flush=True)


def ler(nome):
    """Refaz o .json de um caso a partir dos .pl4 que já estão na pasta (sem rodar o ATP)."""
    from fsen import atp
    r = CC.rede("casan_erab_chapeco", alternativa="ahf_sic_completo", **CASOS[nome])
    gravar(nome, r, atp.ler_pl4(os.path.join(OUT, nome + "_0.pl4")), atp.ler_pl4(os.path.join(OUT, nome + "_1.pl4")), {})


def rodar(nome):
    r = CC.rede("casan_erab_chapeco", alternativa="ahf_sic_completo", **CASOS[nome])
    t0 = time.time()
    out = aa.caso_completo(r, nome, OUT, log=lambda *a: None, tmax=0.40)
    gravar(nome, out["r"], out["sem"], out["com"], dict(
        regime=out.get("regime"), convergencia_THDi=[float(x) for x in out.get("convergencia", [])], conferencias=out.get("conferencias"),
        I_harm_necessaria=out.get("I_harm_necessaria"), fator_limite=out.get("fator_limite"), tempo_s=round(time.time() - t0)))
    if nome != "sic50":                                      # .pl4 grande (120 a 340 MB): fica só o do caso principal
        for a in out["arquivos"]:
            try:
                os.remove(os.path.splitext(a)[0] + ".pl4")
            except OSError:
                pass


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--esperar" in a:
        arq = a[a.index("--esperar") + 1]
        a = [x for x in a if x not in ("--esperar", arq)]
        t0 = time.time()
        while os.path.getsize(arq) == 0 and time.time() - t0 < 3600:
            time.sleep(10)
    os.makedirs(OUT, exist_ok=True)
    fz = rodar
    if "--ler" in a:                                         # só relê os .pl4 já calculados
        a, fz = [x for x in a if x != "--ler"], ler
    for n in (a[0].split(",") if a else list(CASOS)):
        try:
            fz(n)
        except Exception as e:                               # noqa: BLE001 – um caso que falha não derruba a fila
            print("%-11s FALHOU: %s: %s" % (n, type(e).__name__, str(e)[:300]), flush=True)
