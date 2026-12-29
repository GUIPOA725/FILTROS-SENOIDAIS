"""Impedância vista no ramal com o AHF parado (ponte bloqueada, contator fechado): I_h/V_h por ordem → C e L série do lado da rede.
Convenção: ângulo de I − V; capacitor = +90° (ou −90° se o TC estiver invertido)."""
import os, pickle
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados")
W = pickle.load(open(os.path.join(D, "r2_filtro.pkl"), "rb")); N = W["spc"]
caps = [c for c in W["caps"] if np.nanstd(c["IA"]) < 20]; print("capturas paradas", [str(c["t0"])[:19] for c in caps])
H = [1, 5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49, 53, 55, 59, 61]
pts = []
for ph in "ABC":
    print("fase", ph)
    for h in H:
        ys, vs, is_ = [], [], []
        for c in caps:
            nc = c["n"] // N; g = lambda x: np.fft.rfft(np.nan_to_num(np.asarray(c[x], float))[:nc * N])[h * nc] / (nc * N) * np.sqrt(2)
            v, i = g("V" + ph), g("I" + ph); ys.append(i / v); vs.append(abs(v)); is_.append(abs(i))
        y = np.mean(ys); esp = np.std(ys) / abs(y); w = 2 * np.pi * 60 * h
        print("  h%-2d V %.3f I %.3f |Y| %.4f S ang %6.1f disp %.0f%% Ceq %.1f uF" % (h, np.mean(vs), np.mean(is_), abs(y), np.degrees(np.angle(y)), 100 * esp, abs(y) / w * 1e6))
        if esp < 0.2 and np.mean(vs) > 0.15 and np.mean(is_) > 0.1: pts.append((w, y))
w = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts]); s = np.sign(np.median(y.imag)); X = (s / y).imag   # X = wL - 1/(wC)
A = np.c_[w, -1 / w]; q = np.abs(y)                       # pondera pela admitância
sol, *_ = np.linalg.lstsq(A * q[:, None], X * q, rcond=None)
print("sinal", s, "pontos", len(pts), "L serie %.1f uH  C %.1f uF" % (sol[0] * 1e6, 1e6 / sol[1]))
# ajuste por fase, com R série, em faixas de ordem diferentes (estabilidade do resultado) – cada ponto = (fase, h, Y)
print("--- por faixa de ordens")
for hmx in (25, 37, 49, 59):
    for phs in ("A", "B", "C", "ABC"):
        P = []
        for ph in phs:
            for h in H:
                if h > hmx: continue
                ys, vs, is_ = [], [], []
                for c in caps:
                    nc = c["n"] // N; g = lambda x: np.fft.rfft(np.nan_to_num(np.asarray(c[x], float))[:nc * N])[h * nc] / (nc * N) * np.sqrt(2)
                    v, i = g("V" + ph), g("I" + ph); ys.append(i / v); vs.append(abs(v)); is_.append(abs(i))
                y_ = np.mean(ys)
                if np.std(ys) / abs(y_) < 0.1 and np.mean(vs) > 0.1 and np.mean(is_) > 0.1: P.append((2 * np.pi * 60 * h, y_))
        ww = np.array([p[0] for p in P]); yy = np.array([p[1] for p in P]); Z = 1 / yy; qq = np.abs(yy)
        s_, *_ = np.linalg.lstsq(np.c_[ww, -1 / ww] * qq[:, None], Z.imag * qq, rcond=None)
        print("h<=%d fase %-3s n %2d L %.1f uH C %.1f uF R %.3f ohm" % (hmx, phs, len(P), s_[0] * 1e6, 1e6 / s_[1], np.average(Z.real, weights=qq ** 2)))
