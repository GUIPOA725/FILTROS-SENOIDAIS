"""CASAN – identificação da rede pela medição, pela função da plataforma (fsen/identificacao_medicao.py, REQ-INT-005).

uso: python casan_identificacao.py [arquivo .ddbx]
Sem argumento usa as capturas já guardadas (validacao/casan_erab/_dados, fora do repositório). Com o arquivo, lê pela PlataformaQEE
e cruza com a atribuição harmônica dela. Compara o resultado com o que está no cadastro do caso."""
import os
import pickle
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import casos_campo as CC, identificacao_medicao as IM  # noqa: E402

L_IDENT = 2.02e-6                                   # parte da série que veio da identificação de 29/12/2026
r = CC.rede("casan_erab_chapeco")
Z1 = IM.z1_placa(r, desconto_L=L_IDENT)
print(f"Z1 de placa {Z1.real * 1e3:.2f} + j{Z1.imag * 1e3:.2f} mΩ")
trab = RAIZ + "/gestao/saida/identificacao/casan"
if len(sys.argv) > 1:
    ident = IM.do_arquivo(sys.argv[1], Z1, trab, vn_ff=380.0, serie_L_placa=r.serie_L - L_IDENT)
else:
    W = pickle.load(open(RAIZ + "/validacao/casan_erab/_dados/dj_geral_casan.pkl", "rb"))["W"]
    ident = IM.identificar(W, Z1)
    ident["cadastro"] = IM.para_cadastro(ident, r.serie_L - L_IDENT)
print(IM.texto(ident))
c = ident["cadastro"]
print("cadastro pela medição:", c["campos"])
print("no cadastro hoje:     ", dict(deseq_pct=r.deseq_pct, deseq_graus=r.deseq_graus, serie_L=r.serie_L, v_fundo=r.v_fundo))
print("tensão a vazio: medida", c["conferir"]["E_ff_V"], "V | cadastro", round(r.V, 2), "V")
for p in c["premissa"]:
    print("PREMISSA:", p)
