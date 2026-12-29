"""Ganho do AHF na 5ª (bancada 30/09/2024). A mala não é sincronizada com a rede: na referência da tensão, a 5ª do filtro descreve um
círculo  I5 = fundo + G·7,00 A·e^(jφ).  Raio/7 = ganho; centro = 5ª que o LCL e a rede já trocam sem injeção."""
import os, pickle
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_dados"); a = np.exp(2j * np.pi / 3); INJ = 7.0
def F(c, ch, h, N, nc): return np.fft.rfft(np.nan_to_num(np.asarray(c[ch], float))[:nc * N])[h * nc] / (nc * N) * np.sqrt(2)
for n in ("01", "02"):
    W = pickle.load(open(os.path.join(D, f"bancada_{n}_DDB.pkl"), "rb")); N = W["spc"]; Z = {p: [] for p in "ABC"}; T = []; S1 = []; FR = []
    c0 = W["caps"][0]; print("==", n, "V por canal", [round(abs(F(c0, "V" + p, 1, N, c0["n"] // N)), 1) for p in "ABC"], [round(np.degrees(np.angle(F(c0, "V" + p, 1, N, c0["n"] // N) / F(c0, "VA", 1, N, c0["n"] // N)))) for p in "ABC"])
    for c in W["caps"]:
        nc = c["n"] // N; th = np.angle(F(c, "VA", 1, N, nc)); T.append(c["t0"]); FR.append(c.get("f_cap"))
        for p in "ABC": Z[p].append(F(c, "I" + p, 5, N, nc) * np.exp(-5j * th))
        i = [F(c, "I" + p, 1, N, nc) for p in "ABC"]; S1.append([abs(i[0] + a * i[1] + a * a * i[2]) / 3, abs(i[0] + a * a * i[1] + a * i[2]) / 3])
    Z = {p: np.array(v) for p, v in Z.items()}; q = (abs(Z["A"]) + abs(Z["B"]) + abs(Z["C"])) / 3; inj = q > 4
    print("  capturas com injeção", inj.sum(), "sem", (q < 1.6).sum(), "| fundamental sequência +/−", np.round(np.mean(np.array(S1)[~inj] if (~inj).any() else S1, axis=0), 2), "| f", np.nanmin(FR), np.nanmax(FR))
    for p in "ABC":
        z = Z[p][inj]; M = np.c_[2 * z.real, 2 * z.imag, np.ones(len(z))]; s, *_ = np.linalg.lstsq(M, abs(z) ** 2, rcond=None); cen = s[0] + 1j * s[1]; r = np.sqrt(s[2] + abs(cen) ** 2)
        res = abs(z - cen) - r; semi = Z[p][q < 1.6]
        print("  fase %s: raio %.2f A → ganho %.1f %% | centro %.2f A ∠%.0f° | desvio %.2f A | sem injeção %s" % (p, r, 100 * r / INJ, abs(cen), np.degrees(np.angle(cen)), res.std(), ("%.2f A ∠%.0f°" % (abs(semi.mean()), np.degrees(np.angle(semi.mean())))) if len(semi) else "-"))
    f = np.unwrap(np.angle(Z["A"][inj])); print("  giro total da fase da 5ª: %.1f voltas" % (abs(f[-1] - f[0]) / 2 / np.pi))
