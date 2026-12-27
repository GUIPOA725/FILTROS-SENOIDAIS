import sys, json, math, ast
sys.path.insert(0, ".")
import casan_atp as ca
from fsen import atp_ativo as aa
nome = sys.argv[1]; kw = ast.literal_eval(sys.argv[2])
r = ca.base(3, **kw)
pl4, _ = aa.rodar_caso(r, nome, ca.OUT)
t, D = pl4["t"], pl4["dados"]
m = ca.ALVO["INV500"]
for k in "A":
    i = aa._ser(D, f"I:BUS{k}-FD{k}") / 3
    v = aa._ser(D, f"V:BUS{k}")
    f, A, _ = aa.espectro(t, i, r.f1); f, Av, _ = aa.espectro(t, v, r.f1)
    i1 = A[2]
    print(f"{nome} {k}: I1 {i1/math.sqrt(2):.0f}/{m[k]['I1']:.0f} THDi {100*math.sqrt(sum(A[2*h]**2 for h in range(2,51)))/i1:.1f}/{m[k]['THDi']:.1f} THDv {100*math.sqrt(sum(Av[2*h]**2 for h in range(2,51)))/Av[2]:.2f} | " +
          " ".join(f"I{h} {100*A[2*h]/i1:.1f}/{100*m[k]['Ih'][str(h)]/m[k]['I1']:.1f}" for h in (5, 7, 11, 13, 17, 19, 23, 25)))
