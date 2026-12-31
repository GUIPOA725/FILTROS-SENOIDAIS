"""Casos de base do artigo da CASAN (sem filtro, passivos, híbridos e filtro ativo no modelo simples) refeitos na rede do CADASTRO
(dados/casos_campo/casan_erab_chapeco.yaml: dois trafos separados, cabos por fase, fundo e desequilíbrio da MT, derivação real).

Substitui casan_casos.py, casan_solucao.py e os casos s_* de casan_ahf.py, que usavam casan_atp.base (rede anterior à auditoria de
29–30/12/2026; aquele módulo nem importa mais – o cadastro não tem `fase_tr`). Mesmas definições de caso, outra rede.
uso: python casan_base_cadastro.py [nome,nome,...] [--esperar ARQUIVO]      (um ATP por vez)
Saída: gestao/saida/casan_erab/base_cadastro/<nome>.json (formato de casan_atp.medir + extra/regime/convergência); os .pl4 são apagados.
"""
import json
import math
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fsen import atp_ativo as aa, casos_campo as CC
from casan_ahf_cadastro import medir

OUT = os.path.join(RAIZ, "gestao", "saida", "casan_erab", "base_cadastro")
IT_AHF = 5                                  # iterações da referência do filtro ativo no modelo simples (convergência gravada)
P5 = [dict(kvar=75, h=4.8, q=50)] * 3
S = lambda h, kvar=75, q=50: dict(kvar=kvar, h=h, q=q)
HP = lambda kvar, h, q: dict(kvar=kvar, h=h, q=q, tipo="passa_alta")
AHF = lambda n=6, hm=None, **k: dict(dict(ahf=True, n_mod=n, I_mod=150.0, fs=40e3, niveis=3, Vdc_ahf=750.0, **({"hmax": hm} if hm else {})), **k)
CASOS = {
    # validação e projeto original
    "S0_C200": {}, "PAS_C200": dict(passivo=P5), "AHF_C200": AHF(),
    "S0_C0": dict(C_mt_nf=0.0), "PAS_C0": dict(C_mt_nf=0.0, passivo=P5), "AHF_C0": AHF(C_mt_nf=0.0),
    # sintonizados
    "T_5x3_7_11": dict(passivo=P5 + [S(6.72), S(10.56)]),
    "T_5x2_7": dict(passivo=[S(4.8)] * 2 + [S(6.72)]),
    "T_5x1_7_11": dict(passivo=[S(4.8), S(6.72), S(10.56)]),
    "T_5x2_7_11": dict(passivo=[S(4.8)] * 2 + [S(6.72), S(10.56)]),
    "D1_5x3_7_11q5": dict(passivo=P5 + [S(6.72), HP(75, 10.56, 5.0)]),
    "D4_5x2_7q5": dict(passivo=[S(4.8)] * 2 + [HP(75, 6.72, 5.0)]),
    "D5_5x2_7_11q5": dict(passivo=[S(4.8)] * 2 + [S(6.72), HP(75, 10.56, 5.0)]),
    "D6_5_7_11q5": dict(passivo=[S(4.8), S(6.72), HP(75, 10.56, 5.0)]),
    "F1_so_11": dict(passivo=[S(10.56)]),
    "F2_7_11_sem5": dict(passivo=[S(6.72), S(10.56)]),
    "R1_HP11_35_q1": dict(passivo=[HP(35, 11.0, 1.0)]),
    "E1_P5_HP25": dict(passivo=P5 + [HP(75, 25, 1.0)]),
    "E2_P5_HP30": dict(passivo=P5 + [HP(100, 30, 1.0)]),
    # filtro ativo no modelo simples (referência calculada e refeita até convergir)
    "s_h25": AHF(hm=25), "s_h13": AHF(hm=13), "s_eta80": AHF(eta_comp=0.80), "s_eta50": AHF(eta_comp=0.50),
    "A1_AHF6_h31": AHF(6, 31),
    "A4_AHF6_h31_g10": AHF(6, 31, g_tensao_s=10.0),
    "A6_AHF6_h25_g10": AHF(6, 25, g_tensao_s=10.0),
    "A7_AHF6_h13_g10": AHF(6, 13, g_tensao_s=10.0),
    "A9_AHF8_h25_g10": AHF(8, 25, g_tensao_s=10.0),
    "A11_AHF6_h25_g15": AHF(6, 25, g_tensao_s=15.0),
    "A12_AHF6_h19_g10": AHF(6, 19, g_tensao_s=10.0),
    # híbridos no modelo simples
    "E3_P5_AHF13": AHF(3, 13, passivo=P5),
    "E10_P5_P7_HP11_AHF": AHF(2, 13, passivo=P5 + [S(6.8), HP(75, 10.5, 2.0)]),
}


def rodar(nome):
    kw = CASOS[nome]
    r = CC.rede("casan_erab_chapeco", **kw)
    t0 = time.time()
    out = aa.caso_completo(r, nome, OUT, log=lambda *a: None, iteracoes=IT_AHF, tmax=0.40)
    pl = out.get("com") or out["sem"]
    sim = medir(pl, out["r"])
    t, D = pl["t"], pl["dados"]
    extra = {}
    for j in range(len(kw.get("passivo", []))):
        f, A, _ = aa.espectro(t, aa._ser(D, f"I:BUSA-PF{j}A"), 60)
        extra[f"pas{j}_I1"], extra[f"pas{j}_I5"] = A[2] / math.sqrt(2), A[10] / math.sqrt(2)
        extra[f"pas{j}_Irms"] = math.sqrt(float((A[2:] ** 2).sum()) / 2)
    if kw.get("ahf"):
        f, A, _ = aa.espectro(t, aa._ser_ahf(D, 0), 60)
        extra["ahf_Irms"], extra["ahf_I1"] = math.sqrt(float((A[2:] ** 2).sum()) / 2), A[2] / math.sqrt(2)
    sim.update(extra=extra, regime=out.get("regime") or aa.regime(pl, out["r"]), convergencia_THDi=[float(x) for x in out.get("convergencia", [])],
               z_mot_fator=out["r"].z_mot_fator, tempo_s=round(time.time() - t0), caso={k: v for k, v in kw.items()})
    json.dump(sim, open(os.path.join(OUT, nome + ".json"), "w", encoding="utf-8"), indent=1, default=float)
    for a in out["arquivos"]:
        try:
            os.remove(os.path.splitext(a)[0] + ".pl4")
        except OSError:
            pass
    print("%-20s %4d s | regime %s | conv %s | THDv %s | THDi %s" % (
        nome, sim["tempo_s"], sim["regime"].get("ok"), [round(x, 2) for x in sim["convergencia_THDi"]],
        " / ".join("%.2f" % sim[k]["THDv"] for k in "ABC"), " / ".join("%.2f" % sim[k]["THDi"] for k in "ABC")), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--esperar" in a:
        arq = a[a.index("--esperar") + 1]
        a = [x for x in a if x not in ("--esperar", arq)]
        t0 = time.time()
        while os.path.getsize(arq) == 0 and time.time() - t0 < 7200:
            time.sleep(10)
    os.makedirs(OUT, exist_ok=True)
    for n in (a[0].split(",") if a else list(CASOS)):
        if os.path.exists(os.path.join(OUT, n + ".json")):
            continue                                         # já feito: a fila pode ser retomada
        try:
            rodar(n)
        except Exception as e:                               # noqa: BLE001 – um caso que falha não derruba a fila
            import traceback
            print("%-20s FALHOU: %s: %s | %s" % (n, type(e).__name__, str(e)[:200], traceback.format_exc().strip().splitlines()[-3][:160]), flush=True)
