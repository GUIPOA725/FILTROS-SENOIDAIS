"""Teste da situação dos dados e do caminho de cálculo (fsen/situacao_dados.py) em todas as combinações e nos 7 tipos de filtro.
uso: python teste_situacao_dados.py [pasta real 1] [pasta real 2] ...   (as pastas reais são só lidas)"""
import itertools
import os
import sys
import tempfile

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from fsen import situacao_dados as SD  # noqa: E402

falhas = []


def conf(nome, ok):
    if not ok:
        falhas.append(nome)
        print("  FALHA", nome)


n = 0
for med, unif, prot, qee, ident, inv, tipo in itertools.product(SD.NIVEIS_MEDICAO, (0, 1), (0, 1), (0, 1), (0, 1), (0, 1), SD.TIPOS):
    if ident and med != "ondas":
        continue
    s = SD.situacao_manual(med, bool(unif), bool(prot), bool(qee), bool(ident), bool(inv))
    c = SD.caminho(s, tipo)
    n += 1
    rot = f"{med}/{unif}{prot}{qee}{ident}{inv}/{tipo}"
    it = {x["item"]: x for x in c["itens"]}
    conf(rot + " tem itens, passos e situação máxima", c["itens"] and c["passos"] and c["situacao_maxima"])
    conf(rot + " todo item tem fonte e situação", all(x["fonte"] and x["situacao"] for x in c["itens"]))
    conf(rot + " nível coerente", c["nivel"] == ("A" if ident else ("C" if med == "nenhuma" else "B")))
    if not ident:
        conf(rot + " sem rede medida nunca passa de verificado", c["situacao_maxima"] == "VERIFICADO NUMERICAMENTE")
    if "rede_impedancia" in it:
        esp = "MEDIDO" if ident else ("CALCULADO" if prot else "PREMISSA")
        conf(rot + " rede " + esp, it["rede_impedancia"]["situacao"] == esp)
    if tipo in ("ahf", "hibrido"):
        conf(rot + " caso sem reator só quando o inversor não tem manual", ("P0" in c["casos"]) == (not inv))
        conf(rot + " faixa de impedância quando a rede não é medida", ("Rw" in c["casos"] and "Rz" in c["casos"]) == (not ident))
        conf(rot + " caso de fundo quando o fundo não é medido", ("Rh" in c["casos"]) == (not ident))
        conf(rot + " caso de desequilíbrio só sem medição", ("Ru" in c["casos"]) == (med == "nenhuma"))
    if tipo in ("banco", "sintonizado", "amortecido") and not ident:
        conf(rot + " passivo roda os cenários de rede", "rede mínima" in c["casos"])
    if med == "nenhuma" and tipo != "senoidal":
        conf(rot + " sem medição a carga é premissa e há o que pedir", it["carga_harmonica"]["situacao"] == "PREMISSA" and c["pedir"])
    if not unif and not prot:
        conf(rot + " sem desenho o ponto de ligação é premissa", it["ponto_ligacao"]["situacao"] == "PREMISSA")
print(f"{n} combinações × tipo de filtro conferidas")

# decisões do engenheiro valem sobre o reconhecido e ficam gravadas
s = SD.situacao_manual("pdf", True, False)
d = SD.decidir({}, "rede_impedancia", "ensaio do trafo recebido em 30/12", situacao="CATÁLOGO", fonte="folha de ensaio do fabricante")
d = SD.decidir(d, "casos", "fundo medido em outra campanha", lista=["Rz", "Rw"])
c = SD.caminho(s, "ahf", d)
it = {x["item"]: x for x in c["itens"]}
conf("decisão troca a situação e marca a origem", it["rede_impedancia"]["situacao"] == "CATÁLOGO" and it["rede_impedancia"]["origem"] == "engenheiro")
conf("decisão troca a lista de casos", c["casos"] == ["Rz", "Rw"])
tmp = tempfile.mkdtemp(prefix="fsen_cond_")
SD.gravar(tmp, s, d, "ahf")
SD.gravar(tmp, s, d, "ahf")
g = SD.carregar(tmp)
conf("gravação guarda decisões com motivo, data e histórico", g["decisoes"]["rede_impedancia"]["motivo"] and len(g["historico"]) == 2)

# regras editáveis: o arquivo vale sobre o código
arq = os.path.join(tmp, "regras.yaml")
open(arq, "w", encoding="utf-8").write("faixas:\n  z_mais_pct: 20.0\ncasos:\n  desequilibrio: []\n")
r = SD.regras(arq)
conf("regra do arquivo vale sobre o padrão", r["faixas"]["z_mais_pct"] == 20.0 and r["faixas"]["z_menos_pct"] == 10.0)
conf("caso retirado nas regras não roda", "Ru" not in SD.caminho(SD.situacao_manual("nenhuma"), "ahf", reg=r)["casos"])

# pasta sintética: reconhecimento pelos arquivos
p = tempfile.mkdtemp(prefix="fsen_sit_")
conf("pasta vazia = sem medição", SD.reconhecer(p)["medicao"]["nivel"] == "nenhuma")
open(os.path.join(p, "medicao harmonicas.csv"), "w").write("ordem;A\n5;120\n")
conf("planilha de harmônicas reconhecida", SD.reconhecer(p)["medicao"]["nivel"] == "planilha")
open(os.path.join(p, "diagrama unifilar.dwg"), "wb").write(b"AC1032")
conf("unifilar reconhecido pelo desenho", SD.reconhecer(p)["unifilar"]["tem"])

for pasta in sys.argv[1:]:
    s = SD.reconhecer(pasta)
    m = s["medicao"]
    print(f"\n{pasta}\n  medição: {m['descricao']} | analisador {len(m['arquivos_analisador'])}, PDF {len(m['relatorios_pdf'])}, planilhas {len(m['planilhas'])}"
          f" | unifilar {'sim' if s['unifilar']['tem'] else 'não'} ({len(s['unifilar']['arquivos'])}) | estudo de proteção "
          f"{'sim' if s['protecao']['tem'] else 'não'} | QEE {'instalada' if s['qee_instalada'] else 'não instalada'}")
    for a in s["avisos"]:
        print("  aviso:", a)
    c = SD.caminho(s, "ahf")
    print(f"  AHF: nível {c['nivel']} | situação máxima {c['situacao_maxima']} | casos {c['casos']}")
    for x in c["itens"]:
        print(f"    {x['nome']}: {x['situacao']} – {x['fonte']}")
print("\nfalhas:", len(falhas), falhas[:10])
sys.exit(1 if falhas else 0)
