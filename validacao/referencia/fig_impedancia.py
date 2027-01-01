"""Figura didática da apostila (cap. 3): impedância vista da barra × frequência para as famílias passivas, na mesma rede.
Exemplo declarado na própria figura (não é o projeto de nenhum caso): rede 380 V com 24 µH (ordem de grandeza do caso
principal, cap. 7) e X/R = 5 em 60 Hz; banco de 300 kvar. Circuito: Z = Z_rede ∥ Z_filtro, Z_rede = R + jωL."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

V, F1, L_REDE, XR, Q_KVAR, P_DESS, H_SINT, Q_SINT, Q_AMORT = 380.0, 60.0, 24e-6, 5.0, 300.0, 0.07, 4.7, 30.0, 3.0


def curvas(h):
    w = 2 * np.pi * F1 * h; w1 = 2 * np.pi * F1
    zr = w1 * L_REDE / XR + 1j * w * L_REDE
    C = Q_KVAR * 1e3 / (w1 * V ** 2); zc = 1 / (1j * w * C)
    Ld = P_DESS / (w1 ** 2 * C)                                   # reator de dessintonia: XL = p·XC em 60 Hz
    Ls = 1 / ((w1 * H_SINT) ** 2 * C); X0 = w1 * H_SINT * Ls       # sintonia na ordem H_SINT
    par = lambda a, b: a * b / (a + b)
    return {"só a rede (sem capacitor)": zr,
            f"banco puro de {Q_KVAR:.0f} kvar": par(zr, zc),
            f"banco dessintonizado (reator {P_DESS * 100:.0f} %, q = {Q_SINT:.0f})": par(zr, zc + 1j * w * Ld + w1 * Ld / Q_SINT),
            f"filtro sintonizado na ordem {str(H_SINT).replace('.', ',')} (q = {Q_SINT:.0f})": par(zr, zc + 1j * w * Ls + X0 / Q_SINT),
            f"filtro amortecido, mesma sintonia (q = {Q_AMORT:.0f})": par(zr, zc + par(1j * w * Ls, Q_AMORT * X0 + 0j))}


def gerar(arq):
    h = np.linspace(1, 25, 4000); cv = curvas(h)
    fig, ax = plt.subplots(figsize=(7.4, 3.9), dpi=200)
    for (nome, z), cor, ls in zip(cv.items(), ("#888888", "#c0392b", "#e08a1e", "#1f3b73", "#2e8b57"), (":", "-", "-", "-", "--")):
        ax.semilogy(h, np.abs(z) * 1e3, color=cor, ls=ls, lw=1.3, label=nome)
    for o in (5, 7, 11, 13):
        ax.axvline(o, color="#bbbbbb", lw=.6, zorder=0)
    ax.set_xticks([1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25]); ax.set_xlabel("ordem harmônica"); ax.set_ylabel("|Z| vista da barra (mΩ)")
    ax.grid(alpha=.3, which="both"); ax.legend(fontsize=7, frameon=False, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.22))
    ax.text(0.99, 0.03, f"Exemplo: 380 V, rede {L_REDE * 1e6:.0f} µH, X/R = {XR:.0f}".replace(".", ","), transform=ax.transAxes, ha="right", fontsize=6.5, color="#555555")
    fig.tight_layout(); fig.savefig(arq); plt.close(fig); return arq


if __name__ == "__main__":
    import os
    print(gerar(os.path.join(os.path.dirname(os.path.abspath(__file__)), "figuras", "impedancia_familias.png")))
    h = np.linspace(1, 25, 24001); z = np.abs(list(curvas(h).values())[1]); print("pico do banco puro na ordem", round(float(h[z.argmax()]), 2))
