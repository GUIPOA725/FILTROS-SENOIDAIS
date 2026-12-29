"""Divisão de corrente entre os módulos (RMS e 5ª/7ª por módulo, 1º e último trecho). Uso: divisao_modulos.py <caso.pl4> [n]"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fsen import atp_ativo as aa
q = aa.ler_pl4(sys.argv[1]); G = int(sys.argv[2]) if len(sys.argv) > 2 else 6
t = q["t"]; dt = np.median(np.diff(t)); n = int(round(3 / 60 / dt)); print("tempo %.3f a %.3f s" % (t[0], t[-1]))
for nome, a in (("meio", len(t) // 2), ("fim", len(t) - n)):
    print(nome, "t=%.2f s" % t[a])
    for g in range(G):
        s = "" if g == 0 else str(g); o = []
        for k in "ABC":
            c = next((x for x in q["dados"] if x.replace(" ", "") in (f"I:AO{k}{s}-BUS{k}", f"I:BUS{k}-AO{k}{s}")), None)
            if c is None: o.append("canal ausente"); continue
            x = np.asarray(q["dados"][c], float)[a:a + n]; X = np.abs(np.fft.rfft(x)) / len(x) * 2 ** .5
            o.append("%s rms %5.1f 1ª %5.1f 5ª %5.1f 7ª %5.1f" % (k, np.sqrt((x ** 2).mean()), X[3], X[15], X[21]))
        print("  mód", g + 1, " | ".join(o))
