"""Perda e reativo do módulo pelos registros do Dranetz no ramal (P e Q fundamentais por intervalo). Erro de ângulo de 1° no TC = 1,6 kW a 92 kvar."""
import os, pickle
import numpy as np
d = pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados", "r1_filtro_reativo_tend.pkl"), "rb"))
P = d["TOTP-Fnd(kW)Max[kW]"].to_numpy(float); Q = -d["TOTQFnd(kVAR)Max[kVAR]"].to_numpy(float); I = d[["AIrms1sMax[Amps]", "BIrms1sMax[Amps]", "CIrms1sMax[Amps]"]].mean(axis=1).to_numpy(float)
ok = np.isfinite(P) & np.isfinite(Q) & np.isfinite(I); P, Q, I = P[ok], Q[ok], I[ok]
for lo, hi in ((0, 10), (10, 50), (50, 80), (80, 110), (110, 135), (135, 150)):
    s = (I >= lo) & (I < hi); print("%3d-%3d A: n %4d" % (lo, hi, s.sum()), "" if not s.any() else "I %.0f A Q %.1f kvar P %.2f kW = %.1f %%" % (I[s].mean(), Q[s].mean(), P[s].mean(), 100 * P[s].mean() / Q[s].mean()))
s = I > 20; c = np.polyfit(I[s], P[s], 2); print("P(I) = %.3f + %.4f I + %.6f I² kW" % (c[2], c[1], c[0]), "| I max", I.max())
