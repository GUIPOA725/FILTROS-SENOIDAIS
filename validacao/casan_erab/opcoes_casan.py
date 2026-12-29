"""CASAN ERAB – opções de filtro sintonizado do artigo: topologias da plataforma (fsen/opcoes_sintonizado.py) com o DTT de cada
uma vindo do ATP validado (pior fase), não do cálculo do banco. Grava gestao/saida/artigo_casan/opcoes_sintonizado_casan.json.
Uso: python opcoes_casan.py [pasta_dos_json_das_solucoes pasta_dos_json_do_artigo]   (padrão: os resultados atuais)"""
import sys, os, json
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ); sys.path.insert(0, AQUI)
import projetos_fisicos as PF
from fsen import banco as B, opcoes_sintonizado as OS
SOL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "gestao", "saida", "casan_erab", "conf_v164")
ART = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "gestao", "saida", "casan_erab", "conf_v164")
CASO_ATP = {"5ª (3 estágios)": (ART, "PAS_C200"), "5ª + 7ª (2 + 1)": (SOL, "T_5x2_7"),
            "5ª + 7ª + 11ª (1 + 1 + 1)": (SOL, "T_5x1_7_11"), "5ª + 7ª + 11ª (2 + 1 + 1)": (SOL, "T_5x2_7_11"),
            "5ª + 7ª + 11ª (3 + 1 + 1)": (SOL, "T_5x3_7_11"), "5ª + 7ª (2 + 1) – última amortecida q 5": (SOL, "D4_5x2_7q5"),
            "5ª + 7ª + 11ª (1 + 1 + 1) – última amortecida q 5": (SOL, "D6_5_7_11q5"),
            "5ª + 7ª + 11ª (2 + 1 + 1) – última amortecida q 5": (SOL, "D5_5x2_7_11q5"),
            "5ª + 7ª + 11ª (3 + 1 + 1) – última amortecida q 5": (SOL, "D1_5x3_7_11q5")}


def thd(pasta, nome):
    s = json.load(open(os.path.join(pasta, nome + ".json")))
    return max(s[k]["THDv"] for k in "ABC")


def main(saida=None):
    ped = B.PedidoBanco.from_dict(dict(PF.COMUM, tipo="sintonizado", estagios_kvar=[75.0] * 3, ordens=[5.0] * 3, fator_sintonia=0.96,
                                       harm_tensao_pct=PF.VF, harm_carga_a=PF.Ih, entrada_cabos="baixo"))
    op = OS.gerar(ped, alvo_thdv=5.0, thdv_externo={k: thd(*v) for k, v in CASO_ATP.items()})
    out = dict(alvo=op["alvo"], escolha_topologia=op["escolha_topologia"], escolha_construcao=op["escolha_construcao"],
               recomendacao=op["recomendacao"],
               tabela=[dict(nome=t["nome"], thd=t["thd"], Q=t["Q"], pior_I_cap=t["pior_I_cap"], perdas_kw=t["perdas_kw"],
                            atende=t["atende"], antirressonancias=t["antirressonancias"], amort_q=t["amort_q"], thd_banco=t["thd_com"])
                       for t in op["topologias"]])
    arq = saida or os.path.join(RAIZ, "gestao", "saida", "artigo_casan", "opcoes_sintonizado_casan.json")
    json.dump(out, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for t in out["tabela"]:
        print(f"{t['nome']:55s} DTT {t['thd']:.2f} % (banco {t['thd_banco']:.2f}) Q {t['Q']:.0f} I {t['pior_I_cap']:.2f} {'atende' if t['atende'] else '-'}")
    print(out["escolha_topologia"])
    return out


if __name__ == "__main__":
    main()
