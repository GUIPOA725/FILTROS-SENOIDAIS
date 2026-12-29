"""Transformador Dyn pronto do ATP (TRANSFORMER, 3 unidades monofásicas) no lugar da impedância R-L por fase – comparação na CASAN.

Reescreve o deck sem filtro: a média tensão passa a 23,1 kV reais (fonte, rede e cabos de MT com os valores × (Vmt/Vbt)²), cada trafo é
um banco Dyn com a dispersão metade em cada lado. O resistor de perdas em alta frequência, que no modelo antigo fica em paralelo com a
dispersão, entra por uma segunda unidade de relação igual e dispersão desprezável (mesmo circuito). Uso: trafo_nativo.py deck.atp saida.atp
"""
import cmath, math, re, sys
sys.path.insert(0, "C:/PlataformaFILTROS")
from fsen.atp import _ramo, _fonte
VMT, VBT = 23100.0, 380.0
n = VMT / (VBT / math.sqrt(3)); k = (VMT / VBT) ** 2
L = open(sys.argv[1], encoding="latin-1").read().splitlines()
F = "ABC"
def f6(x):
    for d in range(6, -1, -1):
        s = f"{x:.{d}f}".lstrip("0")
        if len(s) <= 6: return s.rjust(6)
    raise ValueError(x)
def trafo(nome, h, x, neutro, R, Lh, dl_h=None):
    """banco Dyn: primário entre fases (k, k+1), secundário fase–neutro; R/L por fase referidos à BT, L em mH"""
    o = ["$VINTAGE,0"]
    kp = n * n                                        # impedância do enrolamento em delta, na sua própria base
    for i, a in enumerate(F):
        o += ["  TRANSFORMER".ljust(38) + f"{nome}{a}".ljust(6), "9999".rjust(16)]
        o.append(f" 1{h+a:<6}{h+F[(i+1)%3]:<6}".ljust(26) + f6(R[a] / 2 * kp) + f6(Lh[a] / 2 * kp) + f6(VMT / 1e3))
        o.append(f" 2{x+a:<6}{neutro:<6}".ljust(26) + f6(R[a] / 2) + f6(Lh[a] / 2) + f6(VBT / math.sqrt(3) / 1e3))
    return o + ["$VINTAGE,1"]
val = lambda c: (float(c[26:42].strip() or 0), float(c[42:58].strip() or 0), float(c[58:74].strip() or 0))
novo, tr, fontes, pos = [], {}, {}, None
for c in L:
    a, b = c[2:8].strip(), c[8:14].strip()
    if c.startswith("  ") and a.startswith("MT") and re.fullmatch(r"T\d[ABC]", b):
        R, Li, C = val(c); d = tr.setdefault(b[:2], dict(R={}, L={}, Rp={}))
        if Li: d["R"][b[2]], d["L"][b[2]] = R, Li
        elif not C: d["Rp"][b[2]] = R
        pos = pos or len(novo); continue
    if c.startswith("  ") and (a.startswith("SRC") or (a in ("MTA", "MTB", "MTC") and not b)):
        R, Li, C = val(c); novo.append(_ramo(a, b, R=R * k, L=Li * k / 1e3, C=C / k / 1e6)); continue
    if c.startswith("14SRC"):
        fontes.setdefault((float(c[20:30]), c[5]), 0); fontes[(float(c[20:30]), c[5])] += cmath.rect(float(c[10:20]), math.radians(float(c[30:40])))
        novo.append(("F", float(c[20:30]), c[5])); continue
    novo.append(c)
blocos = []
for t, d in tr.items():
    blocos += trafo(t + "X", "MT", t, "", d["R"], d["L"])
    mini = {a: 1e-5 for a in F}
    blocos += trafo(t + "Y", "MT", t + "P", "", mini, {a: 1e-5 for a in F})
    blocos += [_ramo(t + "P" + a, t + a, R=d["Rp"][a]) for a in F]
novo[pos:pos] = blocos
out = []
for c in novo:
    if isinstance(c, tuple):
        i = F.index(c[2]); v = n / 3 * (fontes[(c[1], c[2])] - fontes.get((c[1], F[(i + 2) % 3]), 0))
        c = _fonte(14, "SRC" + c[2], abs(v), c[1], math.degrees(cmath.phase(v)))
    out.append(c)
open(sys.argv[2], "w", encoding="latin-1", newline="\r\n").write("\n".join(out) + "\n")
print("trafos", {t: d["L"] for t, d in tr.items()}); print("\n".join(blocos[:14]))
