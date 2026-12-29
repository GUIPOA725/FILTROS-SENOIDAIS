"""CASAN ERAB – projeto físico dos filtros do artigo pela plataforma (mesmo código dos projetos reais):
passivo sintonizado (pipeline_banco) e AHF SiC (ativo + doc_ativo). Entradas = medição e caso de campo salvos.
Uso: python projetos_fisicos.py [banco] [ahf]"""
import sys, os, json
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
import yaml
SAIDA = os.path.join(RAIZ, "gestao", "saida", "artigo_casan", "fisico")
CASO = yaml.safe_load(open(os.path.join(RAIZ, "dados", "casos_campo", "casan_erab_chapeco.yaml"), encoding="utf-8"))
MED = json.load(open(os.path.join(AQUI, "alvo_medido.json"), encoding="utf-8"))["DJ_3inv"]
HS = (5, 7, 11, 13, 17, 19, 23, 25)
Vh = {h: max(MED[f]["Vh"][str(h)] for f in "ABC") for h in HS}          # pior fase (medido)
Ih = {h: max(MED[f]["Ih"][str(h)] for f in "ABC") for h in HS}
TH = json.load(open(os.path.join(AQUI, "thevenin.json"), encoding="utf-8"))
# fundo da rede (Thévenin medido, média das fases) – o banco separa fundo da Celesc e corrente da carga (IEC/TR 61000-3-6)
VF = {int(h): round(sum(TH[f][h]["Vbg_pct"] for f in "ABC") / 3, 2) for h in TH["A"]}
COMUM = dict(cliente="CASAN", projeto="ERAB São José – Chapecó/SC (artigo CBQEE)", tensao_v=380.0, freq_hz=60.0,
             trafo_kva=2000.0, trafo_qtd=2, trafo_z_pct=5.98, scc_rede_mva=80.0, amb_c=40.0,
             t_protecao_montante_ms=100.0)   # tempo da proteção da CASAN a montante: 100 ms (definido pelo Guilherme, 28/12/2026)


def banco(construcao="padrao", verificar=True, amort=False):
    """amort=True: 11ª amortecida q 5 (ATP D1, 4,94 %); senão toda sintonizada (4,98 %).
    Solução que atende o TR da CASAN (DHT ≤ 5 %, caso ATP E14): 3 × 75 kvar 5ª + 75 kvar 7ª + 75 kvar 11ª, sintonia 0,96·h."""
    from fsen import banco as B, pipeline_banco as PB
    _, mono, diel = B.CONSTRUCOES_SINT[construcao]
    ped = B.PedidoBanco.from_dict(dict(COMUM, tipo="sintonizado", estagios_kvar=[75.0] * 5, ordens=[5.0, 5.0, 5.0, 7.0, 11.0],
                                       monofasico=mono, capacitor_dieletrico=diel,
                                       fator_sintonia=0.96, amort_q=([0, 0, 0, 0, 5.0] if amort else []), harm_tensao_pct=VF, harm_carga_a=Ih, entrada_cabos="baixo",
                                       origem_dados={"estagios_kvar": "ATP validado, caso E14 (casan_solucao.py): 5ª 3 × 75 + 7ª 75 + 11ª 75 kvar",
                                                     "harm": "RT-QEE-131 – DJ geral, 3 inversores (pior fase)"}))
    return PB.processar_banco(ped, SAIDA, zipar=False, verificar_ind=verificar)


def ahf():
    from fsen import ativo as A, doc_ativo as DA
    from fsen.dimensionamento import carregar_catalogo
    d = dict(COMUM, tipo="ahf", fios="3P3W", modo_carga="medicao", base_carga="medicao", p_kw=1184.0, fp_atual=0.97,
             harm_a=Ih, harm_v_pct=Vh, med_ponto="DJ geral do CCM (barramento 380 V)", med_periodo="05/03/2024 09:37–11:07",
             med_estatistica="média da janela, pior fase", med_thdv_pct=12.5, med_thdi_pct=27.6, med_cargas_ligadas=3, med_cargas_total=3,
             cargas=[{"tipo": "vfd6_com_reator", "kw": 395, "qtd": 3, "fu": 1.0}], drv_entrada="indutor_cc",
             drv_modelo="WEG CFW-11 0720 T4 (tamanho G, indutor CC interno)", corrigir_fp=False,
             n_modulos_total=6, modulo_modelo="E-AHF/150-0.4", modulos_desligados=0, tecnologia="SiC", sala="abrigada", dist_qgbt_m=15.0, dist_tc_m=20.0,
             estudo_hf="nao", atp_v_mt=23100.0, destino_entrega="Chapecó – SC")
    ped = A.PedidoAtivo(**{k: v for k, v in d.items() if k in A.PedidoAtivo.__dataclass_fields__})
    cat = carregar_catalogo()
    res = A.dimensionar(ped)
    return DA.gerar(ped, res, SAIDA, cat)


if __name__ == "__main__":
    for q in (sys.argv[1:] or ["banco", "ahf"]):
        r = (banco(q.split(":")[1], verificar=not q.endswith(":rapido")) if q.startswith("banco:") and q.count(":") == 1 else
             banco(q.split(":")[1], verificar=False) if q.startswith("banco:") else
             banco(amort=True, verificar=not q.endswith(":rapido")) if q.startswith("banco_q5") else {"banco": banco, "ahf": ahf}[q]())
        print(q, "→", (r or {}).get("pasta") if isinstance(r, dict) else r)
