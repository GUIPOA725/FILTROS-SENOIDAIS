"""Dados do componente de transformador Δ-Y do ATP/ATPDraw (trafo saturável, 3 unidades) a partir da placa.

Método da planilha "Cálculo de parametros para ATPDraw.xlsx" (UFU, Núcleo de Qualidade da Energia Elétrica), indicada pelo engenheiro em
29/12/2026: dispersão metade em cada enrolamento, corrente a vazio na bobina do primário e curva B-H do aço silício GO com 1,60 T na
tensão nominal. Rmag aqui sai das perdas a vazio de placa; Io, Po e o ponto de 1,60 T são PREMISSA quando não vierem do fabricante.
"""
import math

# B [T], H [A/m] – aço silício de grãos orientados (curva da planilha)
CURVA_BH = [(0.4, 11.099), (0.8, 17.729), (1.2, 23.805), (1.4, 31.495), (1.6, 64.166), (1.7, 136.311), (1.85, 946.842), (2.0, 7419.427), (2.1, 30000.0)]


def delta_y(s_kva, v1_kv, v2_kv, z_pct, r_pct, io_pct, po_w, f=60.0, b_nom=1.6):
    """Campos do componente: tensões em V, R em ohm, L em mH, curva (I de pico A, fluxo de pico Wb)."""
    w, S, V1, V2 = 2 * math.pi * f, s_kva * 1e3, v1_kv * 1e3, v2_kv * 1e3 / math.sqrt(3)
    zb1, zb2, x = 3 * V1 ** 2 / S, 3 * V2 ** 2 / S, math.sqrt(z_pct ** 2 - r_pct ** 2)
    i0, f0 = math.sqrt(2) * io_pct / 100 * S / (3 * V1), math.sqrt(2) * V1 / w
    hn = dict(CURVA_BH)[b_nom]
    return dict(v_prim=V1, v_sec=V2, r_prim=zb1 * r_pct / 200, r_sec=zb2 * r_pct / 200, l_prim=zb1 * x / 200 / w * 1e3, l_sec=zb2 * x / 200 / w * 1e3,
                i0=i0, f0=f0, rmag=3 * V1 ** 2 / po_w, curva=[(i0 * h / hn, f0 * b / b_nom) for b, h in CURVA_BH])


# ------------------------------------------------------------------------------------------------ trafo pronto do ATP no deck
def _f6(x):
    """Número em 6 colunas (cartões do TRANSFORMER)."""
    for d in range(6, -1, -1):
        s = f"{x:.{d}f}".lstrip("0")
        if len(s) <= 6 and "." in s:
            return s.rjust(6)
    s = f"{x:.2E}".replace("E+0", "E").replace("E-0", "E-")
    if len(s) <= 6:
        return s.rjust(6)
    raise ValueError(x)


def _banco(nome, h, x, R, Lh, v_mt, v_bt, vazio=None):
    """Banco Dyn de 3 unidades: primário entre fases (k, k+1), secundário fase-neutro aterrado. R [ohm] e Lh [mH] por fase na BT."""
    n, F = v_mt / (v_bt / math.sqrt(3)), "ABC"
    o = ["$VINTAGE,0"]
    for i, a in enumerate(F):
        c = "  TRANSFORMER".ljust(26)
        c += (_f6(vazio["i0"]) + _f6(vazio["f0"])) if vazio else " " * 12
        c += f"{nome}{a}".ljust(6) + (_f6(vazio["rmag"]) if vazio else "")
        o.append(c.rstrip())
        o += [f"{ii:16.8f}{ff:16.8f}" for ii, ff in vazio["curva"]] if vazio else []
        o.append("9999".rjust(16))
        o.append(f" 1{h + a:<6}{h + F[(i + 1) % 3]:<6}".ljust(26) + _f6(R[a] / 2 * n * n) + _f6(Lh[a] / 2 * n * n) + _f6(v_mt))
        o.append(f" 2{x + a:<6}".ljust(26) + _f6(R[a] / 2) + _f6(Lh[a] / 2) + _f6(v_bt / math.sqrt(3)))
    return o + ["$VINTAGE,1"]


def nativo(texto: str, v_mt: float, v_bt: float, vazio=None) -> str:
    """Deck com cada trafo (MT-Tn em R-L por fase) trocado pelo TRANSFORMER Dyn do ATP, com a MT na tensão real.

    vazio: {n do trafo: dict de delta_y()} liga a saturação e as perdas a vazio. O R de alta frequência em paralelo com a dispersão entra
    por uma segunda unidade de mesma relação e dispersão desprezável: sem ele o passo fixo cria oscilação falsa (CASAN, 29/12/2026).
    Fonte: V'k = (n/3)(Fk - F(k-1)), que devolve no secundário, a vazio, a mesma tensão do modelo por fase."""
    import cmath
    import re

    from .atp import _fonte, _ramo
    F, k2 = "ABC", (v_mt / v_bt) ** 2
    n = v_mt / (v_bt / math.sqrt(3))
    val = lambda c: tuple(float(c[a:a + 16].strip() or 0) for a in (26, 42, 58))
    novo, tr, fontes, pos = [], {}, {}, None
    for c in texto.splitlines():
        a, b = c[2:8].strip(), c[8:14].strip()
        if c.startswith("  ") and a in ("MTA", "MTB", "MTC") and re.fullmatch(r"T\d[ABC]", b):
            R, Li, C = val(c)
            d = tr.setdefault(b[:2], dict(R={}, L={}, Rp={}, Cs={}))
            if Li:
                d["R"][b[2]], d["L"][b[2]] = R, Li
            elif C:
                d["Cs"][b[2]] = (R, C)                       # capacitância série do enrolamento: também em paralelo com a dispersão
            else:
                d["Rp"][b[2]] = R
            if pos is None:
                pos = len(novo)
            continue
        if c.startswith("  ") and re.fullmatch(r"(SRC|MT)[ABC]", a) and (not b or re.fullmatch(r"MT[ABC]", b)):
            R, Li, C = val(c)
            novo.append(_ramo(a, b, R=R * k2, L=Li * k2 / 1e3, C=C / k2 / 1e6))
            continue
        if re.match(r"14SRC[ABC]", c):
            ch = (float(c[20:30]), c[5])
            fontes[ch] = fontes.get(ch, 0) + cmath.rect(float(c[10:20]), math.radians(float(c[30:40])))
            novo.append(ch)
            continue
        novo.append(c)
    if not tr:
        raise ValueError("deck sem trafo MT-Tn: nada a converter")
    bl = []
    for t, d in tr.items():
        bl += _banco(t + "X", "MT", t, d["R"], d["L"], v_mt, v_bt, (vazio or {}).get(int(t[1])))
        if d["Rp"]:
            mini = {a: 1e-5 for a in F}
            bl += _banco(t + "Y", "MT", t + "P", mini, mini, v_mt, v_bt) + [_ramo(t + "P" + a, t + a, R=d["Rp"][a]) for a in F]
            bl += [_ramo(t + "P" + a, t + a, R=r, C=c / 1e6) for a, (r, c) in d["Cs"].items()]
        elif d["Cs"]:
            raise ValueError(f"trafo {t}: capacitancia serie sem o resistor de perdas em alta frequencia")
    novo[pos:pos] = bl
    for j, c in enumerate(novo):
        if isinstance(c, tuple):
            v = n / 3 * (fontes[c] - fontes.get((c[0], F[(F.index(c[1]) + 2) % 3]), 0))
            novo[j] = _fonte(14, "SRC" + c[1], abs(v), c[0], math.degrees(cmath.phase(v)))
    return "\n".join(novo) + "\n"
