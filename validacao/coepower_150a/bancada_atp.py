"""Injeção da bancada (30/09/2024) no modelo completo: 1 A de fundamental + 7 A de 5ª no TC, 1 módulo IGBT. uso: bancada_atp.py nome ["{campos}"]
Diferenças para a bancada: rede de 1000 kVA (a da bancada era bem mais fraca) e injeção sincronizada com a rede."""
import ast, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comparar_atp as ca
aa = ca.aa; nome = sys.argv[1]; kw = ast.literal_eval(sys.argv[2]) if len(sys.argv) > 2 else {}
p = dict(V=375.0, S_tr=1000e3, z_pct=5.0, P_drv=650.0, n_drv=1, saida_igbt=False, Cx_uf=0.0, ahf=True, n_mod=1, I_mod=150.0, niveis=3, Vdc_ahf=739.8,
         fs=20e3, t_morto_us=2.0, modelo_ahf="completo", comp_harm=True, C_mod=32.3e-6, L2_mod=51e-6, Rd_mod=0.06,
         carga_med={5: (7.0, 0.0)}, P_med_w=np.sqrt(3) * 375.0 * 1.0, Q_med_var=0.0)
p.update(kw); r = aa.RedeHF(**p); t0 = time.time(); o = aa.caso_completo(r, nome, ca.OUT, tmax=0.40); q = o["com"]; D = q["dados"]
fs = 1 / float(np.median(np.diff(q["t"]))); g = lambda c, h: (lambda x: np.fft.rfft(x)[h * 12] / len(x) * np.sqrt(2))(np.asarray(aa._ser(D, c), float)[-int(round(12 * fs / 60)):])
res = {}
for k in "ABC":
    i5, l5 = g(f"I:AO{k}-BUS{k}", 5), g(f"I:BUS{k}-FD{k}", 5); res[k] = dict(carga=abs(l5), filtro=abs(i5), ganho_pct=100 * abs(i5) / abs(l5), erro_fase=float(np.degrees(np.angle(i5 / l5))), sobra_pct=100 * abs(l5 - i5) / abs(l5), I1=abs(g(f"I:AO{k}-BUS{k}", 1)))
json.dump(dict(campos=kw, r=res, regime=o["regime"]), open(os.path.join(ca.OUT, nome + ".json"), "w"), indent=1, default=float)
print("==", nome, "%.0f s regime %s" % (time.time() - t0, o["regime"]["ok"]), {k: {a: round(b, 2) for a, b in v.items()} for k, v in res.items()})
