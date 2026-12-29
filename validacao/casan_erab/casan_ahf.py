import sys, json, os, time, dataclasses, ast
sys.path.insert(0, "."); sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import casan_atp as ca
from fsen import atp_ativo as aa
nome = sys.argv[1]; n = int(sys.argv[2]); kw = ast.literal_eval(sys.argv[3])
r = ca.base(n, **kw)
t0 = time.time()
out = aa.caso_completo(r, nome, ca.OUT, iteracoes=ca.IT_AHF, tmax=0.40)
sim = ca.medir(out["com"], out["r"]); sim["convergencia_THDi"] = [float(x) for x in out.get("convergencia", [])]; sim["regime"] = out.get("regime") or aa.regime(out["com"], out["r"]); sim["conferencias"] = out.get("conferencias")
json.dump(sim, open(os.path.join(ca.OUT, nome + ".json"), "w"), indent=1, default=float)
print("regime", sim["regime"], "| conf", sim["conferencias"])
print(f"== {nome} ({time.time()-t0:.0f} s) conv THDi {out.get('convergencia')} Iharm nec {out.get('I_harm_necessaria'):.0f} A lim {out.get('fator_limite')}")
ca.comparar(sim, ca.ALVO["DJ_3inv" if n == 3 else "DJ_2inv"])
for k in "ABC": print(" bandas", k, " ".join(f"{int(lo)/1000:.1f}k:{v:.1f}" for lo, v in list(sim[k]["bandas"].items())[:12]))
