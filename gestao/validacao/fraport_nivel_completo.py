"""Fraport (8 × 150 A SiC, 4 × 400 kW, indutor CC 3 % PREMISSA) no nível "completo" do AHF, 3 fases 3 fios.

Uso: python fraport_nivel_completo.py PASTA_DO_PROJETO SAIDA [caso] ["{campos extras de RedeHF}"]
Lê pedido_ativo.json e resultado_ativo.json do projeto (somente leitura) e monta a mesma RedeHF do estudo do projeto.
"""
import ast
import dataclasses
import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
from fsen import ativo as AT, ativo_catalogo as AC, atp_ativo as aa

proj, saida = sys.argv[1], sys.argv[2]
nome = sys.argv[3] if len(sys.argv) > 3 else "fraport_completo"
extra = ast.literal_eval(sys.argv[4]) if len(sys.argv) > 4 else {}
cls = next(getattr(AT, n) for n in dir(AT) if n.startswith("Pedido") and hasattr(getattr(AT, n), "from_dict"))
ped = cls.from_dict(json.load(open(os.path.join(proj, "pedido_ativo.json"), encoding="utf-8")))
res = json.load(open(glob.glob(os.path.join(proj, "PT_*", "01_Engenharia", "resultado_ativo.json"))[0], encoding="utf-8"))
base = aa.premissas(ped, res, AC.carregar().get(ped.fabricante) or {})
r = dataclasses.replace(base["r"], ahf=True, modelo_ahf="completo", **extra)     # tempo morto por tecnologia: premissas()
print(f"V {r.V:g} trafo {r.S_tr / 1e3:g} kVA Z {r.z_pct:g} % | {r.n_drv} inv {r.P_drv / 1e3:g} kW CA {r.lac_pct:g} CC {r.ldc_pct:g} % | "
      f"{r.n_mod} x {r.I_mod:g} A {r.niveis}N {r.fs / 1e3:g} kHz Vcc {r.Vdc_ahf:g} grupos {r.grupos}", flush=True)
os.makedirs(saida, exist_ok=True)
# caso: R (padrão), RI, Rz, Rh, P0 … = os casos do estudo da plataforma; outro nome roda o R com os campos extras
casos = {c["id"]: c["r"] for c in aa.casos_padrao(base, ["P0", "Rz", "Rh"])}
if nome in casos:
    r = dataclasses.replace(casos[nome], ahf=True, modelo_ahf="completo", **extra)
t0 = time.time()
o = aa.caso_completo(r, nome, saida, tmax=0.40)
m = {k: aa.metricas(o[k], o["r"]) for k in ("sem", "com")}
j = dict(caso=nome, THDv={k: m[k]["THDv_%"] for k in m}, THDi={k: m[k]["THDi_rede_%"] for k in m}, I_filtro_A=m["com"].get("I AHF saída (A rms)"),
         I_harm_necessaria_A=o["I_harm_necessaria"], nominal_A=r.n_mod * r.I_mod, fator_limite=o["fator_limite"], regime=o["regime"],
         conferencias=o["conferencias"], arquivos=o["arquivos"])
json.dump(j, open(os.path.join(saida, nome + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"== {nome} ({time.time() - t0:.0f} s)", json.dumps(j, ensure_ascii=False, default=float), flush=True)
