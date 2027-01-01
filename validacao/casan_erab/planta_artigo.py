"""Planta de instalacao do filtro sintonizado da CASAN sem os arcos de abertura das portas (figura do artigo)."""
import json, os, sys
R = "C:/PlataformaFILTROS"; sys.path.insert(0, R)
from fsen import instalacao_local as IL, instalacao_bim as IB
P = R + "/gestao/saida/artigo_casan/fisico/CASAN/FHSBT-H5-7-11-375kvar-380V_20261229_0952"
g = json.load(open(P + "/01_Engenharia/banco_resultado.json", encoding="utf-8"))["_gab_final"]; D = g["dimensoes_mm"]; n = len(g["colunas"])
L = D["largura"] / 1000
eq = dict(nome="Painel do filtro sintonizado", tipo="banco", L=L, L_col=L / n, n_col=n, P=D["profundidade"] / 1000, H=D["altura"] / 1000,
          ar="porta_tras", entrada="baixo", vazao_m3h=float(g["ventilacao"]["vazao_instalada_m3h"]), perdas_kw=g["perdas_w"]["total"] / 1000,
          arco_m=None, peso_kg=None, cabos=[dict(tag="-QF1", secao=240.0, paralelos=6, pe=120.0, n_pe=6, texto="6 × 240 mm² por fase + PE 120 mm²")])
lay = IL.calcular(IL.cfg_generico(eq, fonte="QGBT", tag="-QF1", tc=True, porta_traseira=True), eq); print("ok", lay.get("ok"), lay.get("motivo"))
lay["g"] = IB.geometria(lay)
print(IB.render(lay, lay["g"], R + "/validacao/casan_erab/figuras/fig_planta_instalacao.png", "planta", arcos=False))
