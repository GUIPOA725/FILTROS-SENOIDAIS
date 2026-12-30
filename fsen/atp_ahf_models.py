"""Filtro ativo / SVG como CONVERSOR REAL no ATP, com o controle em MODELS (v1.63.0) – nível "completo".

Circuito de potência (por grupo de módulos): ponte de 3 níveis (três chaves por fase: +, ponto médio, −) ou 2 níveis, com
diodos em antiparalelo, barramento CC com dois capacitores e pré-carga, filtro LCL de saída (o mesmo do nível "referência").

Controle (um MODEL por grupo, executado a cada passo; a parte de cálculo roda só nos instantes de amostragem – controle
digital com um período de atraso de cálculo, como num DSP):
  1. sincronismo e fundamental pela DFT deslizante de um ciclo da tensão da barra;
  2. detecção das harmônicas:  "seletiva"    – DFT deslizante por ordem da corrente do TC (lado da carga = malha aberta; lado
                                               da rede = malha fechada, com integrador por ordem), avanço de fase por ordem
                                               para compensar o atraso digital, limite de corrente por ordem;
                               "banda_larga" – corrente do TC menos a fundamental, sem previsão;
  3. modo TENSÃO por ordem (absorve g·Vh), opcional;
  4. malha de tensão do barramento CC (PI) → corrente ativa fundamental;
  5. reativo: compensa o reativo fundamental da carga e/ou injeta um valor fixo (SVG);
  6. limite da corrente total (escala a parte harmônica) e limite de pico;
  7. malha de corrente: tensão da barra (feed-forward) + L·di*/dt + Kp·erro, com correção pela tensão CC medida;
  8. PWM por portadoras (empilhadas em 3 níveis), intercaladas entre grupos.

FONTES do que é declarado pelo fabricante × PREMISSA: gestao/analises/2026-12-29_pesquisa_AHF_fabricantes_e_literatura.md.
Ganhos das malhas, LCL e capacitor CC não são publicados por nenhum fabricante → PREMISSA (campos de RedeHF).
Conferência PARCIAL com uma unidade real (CoePower 150 A IGBT, validacao/coepower_150a): LCL do lado da rede, tensão CC e 5ª
harmônica. A emissão acima de 2 kHz NÃO é reproduzida (o filtro real emite muito mais) – não usar para afirmar essa faixa.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

FASES = "ABC"


def ordens_controle(r) -> List[int]:
    """Ordens que o controle seletivo compensa: lista explícita (ordens_ahf), ou as características de 6 pulsos (6k ± 1)
    até a ordem efetiva (faixa em Hz incluída); com limite de N ordens simultâneas ficam as N primeiras.

    Por que a 3ª e as demais triplas NÃO entram por padrão (verificado em simulação, 29/12/2026, sem validação de campo):
    com carga de retificadores de 6 pulsos, a oscilação do barramento CC dos inversores (ressonância indutor–capacitor,
    ≈ 126 Hz no caso de teste) aparece no lado CA em ≈ 66 e ≈ 186 Hz. A janela de um ciclo da ordem 3 (180 Hz) enxerga os
    186 Hz com fase errada e o filtro passa a realimentar essa oscilação: a corrente da carga ficou oscilando entre as
    fases (1100 a 2700 A) e não houve regime. Só com as ordens características o caso é estável. Quem precisar da 3ª
    informa a lista em ordens_ahf e confere a estabilidade no resultado."""
    if getattr(r, "ordens_ahf", None):
        hs = sorted(int(h) for h in r.ordens_ahf if 2 <= int(h) <= r.h_ef)
    else:
        hs = [h for h in range(5, r.h_ef + 1) if h % 6 in (1, 5)]
    nmax = int(getattr(r, "ordens_max", 0) or 0)
    if nmax and len(hs) > nmax:
        car = [h for h in hs if h % 6 in (1, 5)]
        hs = sorted((car + [h for h in hs if h not in car])[:nmax])
    return hs


def amostragem(r, dt):
    """(N amostras por ciclo, Ts, razão amostragem/portadora, fs efetiva). A amostragem é coerente com a fundamental
    (N inteiro) e a portadora é submúltipla da amostragem; tudo arredondado ao passo de cálculo."""
    razao = max(1, int(round(r.fsa / r.fs)))
    n_port = max(1, int(round(r.fs / r.f1)))            # portadoras por ciclo
    N = n_port * razao
    Ts = 1.0 / (N * r.f1)
    return N, Ts, razao, n_port * r.f1


def dizimacao(r, N):
    """(Di, Dv): amostras somadas em cada posição da memória de um ciclo da DFT (corrente e tensão). (1, 1) = uma posição por amostra.

    Só entra quando os módulos simulados um a um não cabem na memória do MODELS (6 × 666 ou 3 × 1334 posições cabem; 6 × 1334 não),
    ou com dft_reduzida = True. Cada bloco guarda a média das amostras; o ganho e o atraso da média são corrigidos ordem a ordem, então
    em regime o valor é o mesmo. A tensão só precisa da fundamental e aceita blocos maiores."""
    G = max(1, int(r.grupos))
    quer = getattr(r, "dft_reduzida", None)
    if quer is False or (quer is None and G * N <= 4002):
        return 1, 1
    div = [d for d in range(1, N + 1) if N % d == 0]
    Di = max(d for d in div if N / d >= 10 * max(r.h_ef, 25))      # 10 posições por período da maior ordem
    Dv = Di if r.g_tensao_s else max(d for d in div if N / d >= 46)
    return Di, Dv


def _bloco(D, N, h):
    """(ganho a corrigir, atraso em amostras) da média de D amostras na ordem h."""
    if D == 1:
        return 1.0, 0.0
    x = math.pi * h / N
    return D * math.sin(x) / math.sin(D * x), (D - 1) / 2.0


def ganhos_vcc(r, Cdc_tot):
    """PI da tensão CC para banda de ≈ 15 Hz, amortecimento 0,7: planta C·dV/dt = 1,5·Vp·Ip/Vcc (Ip = pico da corrente ativa)."""
    Vp = r.V * math.sqrt(2 / 3)
    w = 2 * math.pi * float(getattr(r, "f_malha_vcc", 15.0))
    k = Cdc_tot * r.Vdc_ahf / (1.5 * Vp)
    return 2 * 0.7 * w * k, w * w * k


def queda_ponte(r, fs_ef) -> float:
    """Erro médio de tensão por fase (V) que o tempo morto residual e a condução das chaves causam, com o sinal da corrente:
    ΔV = degrau·t_morto·(1 − compensação)·fs + v_cond (degrau = Vcc/2 em 3 níveis, Vcc em 2 níveis). Entra como valor médio
    porque o tempo morto não é representável com o diodo ideal do ATP."""
    deg = r.Vdc_ahf / (2.0 if r.niveis == 3 else 1.0)
    return deg * r.t_morto_us * 1e-6 * (1.0 - r.comp_morto) * fs_ef + r.v_cond


# Defasagem (fração do período) da portadora e da amostragem de cada módulo sem sincronismo entre módulos. PREMISSA: valores
# fixos e irregulares, para o caso ser repetível; o manual não descreve sincronismo de PWM entre módulos.
FASES_SEM_SINCRONISMO = (0.0, 0.13, 0.71, 0.42, 0.05, 0.58, 0.87, 0.33)


def fase_modulo(r, g) -> float:
    """Defasagem da portadora do módulo g: intercalada (ideal) ou sem sincronismo (independente e mestre_can)."""
    G = max(1, int(r.grupos))
    if G > 1 and getattr(r, "paralelo", "ideal") != "ideal":
        return FASES_SEM_SINCRONISMO[g % len(FASES_SEM_SINCRONISMO)]
    return g / G


def corrente_carga_modulo(r, g, k) -> str:
    """Corrente total dos filtros que o módulo g soma à da rede para achar a da carga (TC do lado da rede).

    ideal: soma medida de todos os módulos (também vale para TC do lado da carga);
    independente (IGBT: TC em série por todos os módulos, RS485 só com a IHM a 19200 bit/s): nº de módulos × a própria corrente;
    mestre_can (SiC: TC só no mestre, CAN entre módulos): nº de módulos × a corrente do mestre, igual para todos."""
    G = max(1, int(r.grupos))
    par = getattr(r, "paralelo", "ideal")
    if getattr(r, "tc_lado", "rede") == "carga":
        par = "ideal"                                    # o TC já mede só a carga: nada a estimar
    if G > 1 and par in ("independente", "mestre_can"):
        x = g if par == "independente" else 0
        return f"{G} * MA{k}{'' if x == 0 else x}"
    return " + ".join(f"MA{k}{'' if x == 0 else x}" for x in range(G))


def fator_carga_modulo(r, g) -> int:
    """nmod do MODEL: por quanto o módulo g multiplica a corrente que mede (1 quando recebe a soma de todos)."""
    x = corrente_carga_modulo(r, g, "A")
    return int(x.split("*")[0]) if "*" in x else 1


def relogio(r, g, G, fs_ef):
    """(tn0, fr0) do módulo g; tn0 em fração do período de chaveamento. Sem sincronismo, o relógio do módulo (amostragem e portadora) é deslocado por inteiro."""
    desl = fase_modulo(r, g) if getattr(r, "paralelo", "ideal") != "ideal" and G > 1 else 0.0
    desl = round(desl, 4)                                   # fração do período: o ATPDraw grava o dado do MODEL em 8 caracteres (REQ-SIM-048)
    return desl, (1.0 - desl) if desl else round(fase_modulo(r, g), 4)


def _parametros(r, G, hs, lg, ga, tx, t_ahf, rampa, Kp, kpv, kivs, lim_pico, Itot, fs_ef, Ts, N) -> List[str]:
    """Parâmetros principais do controle, juntos no começo do MODEL e comentados (REQ-SIM-020). Quem abre no ATPDraw edita aqui."""
    c = lambda n, v, d: f"  {n} {{VAL: {v}}}".ljust(28) + " -- " + d
    o = ["-- ===== PARAMETROS DO CONTROLE: EDITAR AQUI =====", "CONST",
         c("Vcc", f"{r.Vdc_ahf:.2f}", "tensao CC de referencia (V)"),
         c("Taxa", f"{tx:.4f}", "taxa de compensacao (1 = 100 %)")]
    if ga > 0:
        o.append(c("Gam", f"{ga:.5f}", "amortecimento da ressonancia (S por fase)"))
    o += [c("Itot", f"{Itot:.4f}", "limite rms, soma dos modulos (A)"),
          c("Ipico", f"{lim_pico:.3f}", "limite de pico de cada modulo (A)"),
          c("Tlig", f"{t_ahf:.5f}", "instante em que o filtro liga (s)"),
          c("Tramp", f"{max(rampa, Ts):.5f}", "duracao da rampa de entrada (s)"),
          "-- ganhos (calculados pela plataforma)",
          c("Kcor", f"{Kp:.5f}", "malha de corrente (V/A)"),
          c("KpVcc", f"{kpv:.6E}", "tensao CC, proporcional (A/V)"),
          c("KiVcc", f"{kivs:.6E}", "tensao CC, integral por amostra (A/V)")]
    if hs and lg:
        nh = len(hs)
        o.append("-- ordens harmonicas compensadas")
        o += _lista("hh", [str(h) for h in hs])
        o.append("-- limite de cada ordem, soma dos modulos (A pico; 0 desliga a ordem)")
        o += _lista("gl", [f"{x:.6G}" if x < 1e8 else "1.0E9" for x in lg])
    o += ["-- fixos: dependem do passo do ATP; mudar so pela plataforma",
          c("Fpwm", f"{fs_ef:.6f}", "frequencia de chaveamento (Hz)"),
          c("Tam", f"{Ts:.10E}", f"amostragem (s), {N} por ciclo"),
          "-- ===== FIM DOS PARAMETROS ====="]
    return o


def _lista(nome, v) -> List[str]:
    o, lin = [], f"  {nome}[1..{len(v)}] {{VAL: ["
    for i, x in enumerate(v):
        p = x + ("," if i < len(v) - 1 else "]}")
        if len(lin) + len(p) > 76:
            o.append(lin)
            lin = "    "
        lin += p
    return o + [lin]


def modelo(r, G, dt, t_ahf, rampa, nome) -> List[str]:
    """Texto do MODEL do controle de um módulo (linhas ≤ 80 colunas). Um texto só, usado por todos: repetido por módulo, 8 não cabiam
    na memória do MODELS (KILL 642)."""
    N, Ts, razao, fs_ef = amostragem(r, dt)
    hs = ordens_controle(r) if r.comp_harm else []
    sel = getattr(r, "deteccao", "seletiva") == "seletiva"
    fechada = getattr(r, "malha", "aberta") == "fechada"
    hv = sorted(int(h) for h in (getattr(r, "ordens_tensao", None) or [])) if r.g_tensao_s else []
    if hv:
        hs = [h for h in hs if h not in hv]
    nh, nv = len(hs), len(hv)
    Di, Dv = dizimacao(r, N)
    Mi, Mv = N // Di, N // Dv
    gi1, di = _bloco(Di, N, 1)
    gv1, dv_ = _bloco(Dv, N, 1)
    L1, Cf, Rd, L2 = r.lcl()
    Lc = (L1 + L2) * G                                  # indutância série do grupo (n/G módulos)
    Kp = r.k_corrente * Lc / Ts                         # escala com a indutância do grupo (nº de módulos)
    Lm = Lc * (1.0 + r.erro_L)                          # indutância que o controle supõe
    Inom = r.n_mod * r.I_mod / G                        # A rms do grupo
    Cdc_tot = r.Cdc_ahf_uf_mod * 1e-6 * r.n_mod / G
    kpv, kiv = ganhos_vcc(r, Cdc_tot)
    # avanço de fase por ordem: a tensão calculada na amostra n é aplicada de n+1 a n+2 e leva a corrente de i*(n+1) a
    # i*(n+2) (atraso total de 1,5 período até o centro do pulso). Por isso a referência é calculada para n+2 e a diferença
    # ir − irp vale exatamente i*(n+2) − i*(n+1). Sobra o resíduo td_res (eta_comp, o mesmo do nível "referência")
    adv = 2.0 - r.td_res() / Ts
    lim_pico = float(getattr(r, "pico_fator", 2.0)) * math.sqrt(2) * Inom
    dv_p = queda_ponte(r, fs_ef)
    Iq_fix = float(getattr(r, "q_var_ref", 0.0)) / (math.sqrt(3) * r.V) * math.sqrt(2) / G    # A pico (+ = capacitivo)
    o = []
    a = o.append
    a(f"MODEL {nome}")
    a("DATA tn0, fr0, nmod")                                   # início do relógio (fração do período de chaveamento) e defasagem da portadora: só isto muda entre módulos; nmod: fator da corrente medida
    tx = float(getattr(r, "taxa_comp", 1.0))
    ga = float(getattr(r, "g_amort_s", 0.0)) * r.n_mod * r.I_mod / 150.0 / G      # S por fase do grupo
    lg = [(lambda x: x * math.sqrt(2) if x is not None else 1e9)(r.lim_ordem(h)) for h in hs]
    o += _parametros(r, G, hs, lg, ga, tx, t_ahf, rampa, Kp, kpv, kiv * Ts, lim_pico, 0.98 * Inom * G, fs_ef, Ts, N)
    a("INPUT vb[1..3], ig[1..3], ia[1..3], ic[1..3], vp, vn, vo")
    n6 = max(1, int(round(N / 6)))                      # média de 1/6 de ciclo: tira a ondulação de 360 Hz da tensão CC
    a("OUTPUT gp[1..3], go[1..3], gn[1..3]")
    a("VAR gp[1..3], go[1..3], gn[1..3], m[1..3], ir[1..3], irp[1..3]")
    a("  irq[1..3]" + (", vh[1..3], vz[1..3]" if ga > 0 else ""))
    a("  un[1..3], uo[1..3], hm[1..3], es[1..3], va1[1..3], vb1[1..3]")
    a("  ia1[1..3], ib1[1..3], s2[1..3]")
    a(f"  bi[1..{3 * Mi}], bv[1..{3 * Mv}]")
    if Di > 1 or Dv > 1:
        a("  xs[1..3], vs[1..3], qi, qv, pi1, pv1")
    if nh:
        a(f"  ca[1..{3 * nh}], cb[1..{3 * nh}]" + (f", gq[1..{nh}]" if Di > 1 else ""))
        if fechada:
            a(f"  ra[1..{3 * nh}], rb[1..{3 * nh}]")
    if nv:
        a(f"  wa[1..{3 * nv}], wb[1..{3 * nv}], hw[1..{nv}]")
    a("  ns, tnx, p, k, q, j, jj, x, dx, dv, w, c, s, y, f, am, aa, bb")
    a("  vdc, vf, vrf, ev, xi, ipk, v1, pk, fr, tri, mx, mi, mz, en, rmp")
    a("  vd2, d1, lim, tot, ds, zs, dq, qs, dvo, sd, pd, vm")
    a(f"  bd[1..{n6}]")
    a("INIT")
    a("  ns := 0")
    a("  tnx := tn0 / Fpwm")
    a("  p := 0")
    a("  vf := 0")
    a("  xi := 0")
    a("  ipk := 0")
    a("  en := 0")
    a("  rmp := 0")
    a("  vrf := 0")
    a("  vdc := 0")
    a("  ev := 0")
    a("  mz := 0")
    a("  tri := 0")
    a("  fr := 0")
    a(f"  bi[1..{3 * Mi}] := 0")
    a(f"  bv[1..{3 * Mv}] := 0")
    if Di > 1 or Dv > 1:
        for v in ("xs[1..3]", "vs[1..3]", "qi", "qv", "pi1", "pv1"):
            a(f"  {v} := 0")
    for v in ("gp", "go", "gn", "m", "ir", "irp", "irq", "un", "uo", "hm", "es", "va1", "vb1", "ia1", "ib1"):
        a(f"  {v}[1..3] := 0")
    a("  s2[1..3] := 0")
    if ga > 0:
        a("  vh[1..3] := 0")
        a("  vz[1..3] := 0")
    a("  ds := 0")
    a("  zs := 0")
    a("  dq := 0")
    a("  qs := 0")
    a("  lim := 0")
    a("  dvo := 0")
    a("  sd := 0")
    a("  pd := 0")
    a("  vm := 0")
    a(f"  bd[1..{n6}] := 0")
    if nh:
        a(f"  ca[1..{3 * nh}] := 0")
        a(f"  cb[1..{3 * nh}] := 0")
        if fechada:
            a(f"  ra[1..{3 * nh}] := 0")
            a(f"  rb[1..{3 * nh}] := 0")
        for i, h in enumerate(hs, 1):
            if Di > 1:
                a(f"  gq[{i}] := {_bloco(Di, N, h)[0]:.8f}")
    if nv:
        a(f"  wa[1..{3 * nv}] := 0")
        a(f"  wb[1..{3 * nv}] := 0")
        for i, h in enumerate(hv, 1):
            a(f"  hw[{i}] := {h}")
    a("ENDINIT")
    a("EXEC")
    # ------------------------------------------------ instante de amostragem: todo o cálculo do controle digital
    a("IF t >= tnx THEN")
    a("  tnx := tnx + Tam")
    a("  ns := ns + 1")
    a("  p := p + 1")
    a(f"  IF p > {N} THEN p := 1 ENDIF")
    a("  vdc := vp - vn")
    a("  dvo := vp + vn - 2 * vo")
    # sem esta média a ondulação de 360 Hz do barramento passa pelo PI e vira 5ª e 7ª na referência (≈ 13 A no caso CASAN)
    a("  pd := pd + 1")
    a(f"  IF pd > {n6} THEN pd := 1 ENDIF")
    a("  sd := sd + vdc - bd[pd]")
    a("  bd[pd] := vdc")
    a(f"  vm := sd / {n6}")
    a(f"  vf := vf + {min(1.0, Ts * 2 * math.pi * 200.0):.6E} * (vm - vf)")
    a("  IF t >= Tlig THEN")
    a("    IF en = 0 THEN")
    a("      en := 1")
    a("      vrf := vf")
    a("    ENDIF")
    a(f"    vrf := min(Vcc, vrf + Vcc * Tam / Tramp)")
    a(f"    rmp := min(1, max(0, (t - Tlig - Tramp) / Tramp))")
    a("    ev := vrf - vf")
    a("    xi := xi + KiVcc * ev")
    a("    xi := min(Ipico / 2, max(-Ipico / 2, xi))")
    a("    ipk := KpVcc * ev + xi")
    a("    ipk := min(Ipico / 2, max(-Ipico / 2, ipk))")
    a("  ENDIF")
    if Di > 1 or Dv > 1:
        for q_, p_, D_, M_ in (("qi", "pi1", Di, Mi), ("qv", "pv1", Dv, Mv)):
            a(f"  {q_} := {q_} + 1")
            a(f"  IF {q_} > {D_} THEN {q_} := 1 ENDIF")
            a(f"  IF {q_} = {D_} THEN")
            a(f"    {p_} := {p_} + 1")
            a(f"    IF {p_} > {M_} THEN {p_} := 1 ENDIF")
            a("  ENDIF")
    a("  FOR k := 1 TO 3 DO")
    a("    uo[k] := un[k]")                                   # a tensão calculada na amostra anterior entra agora (atraso de cálculo)
    if fechada:
        a(f"    x := {1.0 + r.erro_tc:.5f} * ig[k]")
    else:
        a(f"    x := {1.0 + r.erro_tc:.5f} * (ig[k] + nmod * ia[k])")
    if Di > 1 or Dv > 1:
        for x_, s_, q_, p_, b_, d_, D_, M_ in (("x", "xs", "qi", "pi1", "bi", "dx", Di, Mi), ("vb[k]", "vs", "qv", "pv1", "bv", "dv", Dv, Mv)):
            a(f"    {s_}[k] := {s_}[k] + {x_}")
            a(f"    {d_} := 0")
            a(f"    IF {q_} = {D_} THEN")
            a(f"      j := (k - 1) * {M_} + {p_}")
            a(f"      {d_} := {s_}[k] - {b_}[j]")               # soma do bloco (o 1/D já está em 2/N)
            a(f"      {b_}[j] := {s_}[k]")
            a(f"      {s_}[k] := 0")
            a("    ENDIF")
    else:
        a(f"    j := (k - 1) * {N} + p")
        a("    dx := x - bi[j]")
        a("    bi[j] := x")
        a("    dv := vb[k] - bv[j]")
        a("    bv[j] := vb[k]")
    K2, A1 = 2.0 / N, 2 * math.pi / N
    if Di > 1 or Dv > 1:
        a(f"    w := {A1:.12E} * (ns - {dv_:.1f})")
        a("    c := cos(w)")
        a("    s := sin(w)")
        a(f"    va1[k] := va1[k] + {K2 * gv1:.10E} * dv * c")
        a(f"    vb1[k] := vb1[k] + {K2 * gv1:.10E} * dv * s")
        a(f"    w := {A1:.12E} * (ns - {di:.1f})")
        a(f"    ia1[k] := ia1[k] + {K2 * gi1:.10E} * dx * cos(w)")
        a(f"    ib1[k] := ib1[k] + {K2 * gi1:.10E} * dx * sin(w)")
    a(f"    w := {A1:.12E} * ns")
    a("    c := cos(w)")
    a("    s := sin(w)")
    if Di == 1 and Dv == 1:
        a(f"    va1[k] := va1[k] + {K2:.10E} * dv * c")
        a(f"    vb1[k] := vb1[k] + {K2:.10E} * dv * s")
        a(f"    ia1[k] := ia1[k] + {K2:.10E} * dx * c")
        a(f"    ib1[k] := ib1[k] + {K2:.10E} * dx * s")
    a("    y := 0")
    a("    tot := 0")
    if nh and sel:
        a(f"    FOR q := 1 TO {nh} DO")
        a(f"      jj := (k - 1) * {nh} + q")
        a(f"      w := {A1:.12E} * hh[q] * " + (f"(ns - {di:.1f})" if Di > 1 else "ns"))
        gq = " * gq[q]" if Di > 1 else ""
        a(f"      ca[jj] := ca[jj] + {K2:.10E} * dx * cos(w){gq}")
        a(f"      cb[jj] := cb[jj] + {K2:.10E} * dx * sin(w){gq}")
        if fechada:
            kc = float(getattr(r, "ki_malha", 0.3)) / N
            a(f"      ra[jj] := ra[jj] + {kc:.6E} * ca[jj] * rmp")
            a(f"      rb[jj] := rb[jj] + {kc:.6E} * cb[jj] * rmp")
            a("      aa := ra[jj]")
            a("      bb := rb[jj]")
        else:
            a("      aa := ca[jj]")
            a("      bb := cb[jj]")
        a("      am := sqrt(aa * aa + bb * bb)")
        a("      f := 1")
        a("      IF am > gl[q] THEN f := gl[q] / am ENDIF")
        a(f"      w := {A1:.12E} * hh[q] * (ns + {adv:.6f})")
        a("      y := y + f * (aa * cos(w) + bb * sin(w))")
        a("      tot := tot + f * f * am * am / 2")
        a("    ENDFOR")
    elif r.comp_harm:                                           # banda larga: tudo menos a fundamental, sem previsão
        a("    y := x - (ia1[k] * c + ib1[k] * s)")
    if nv:                                                      # modo tensão: absorve g·Vh nessas ordens
        gS = r.g_tensao_s / G
        a(f"    FOR q := 1 TO {nv} DO")
        a(f"      jj := (k - 1) * {nv} + q")
        if Dv > 1:
            raise ValueError("modo por tensão com memória reduzida da DFT ainda não implementado")
        a(f"      w := {A1:.12E} * hw[q] * ns")
        a(f"      wa[jj] := wa[jj] + {K2:.10E} * dv * cos(w)")
        a(f"      wb[jj] := wb[jj] + {K2:.10E} * dv * sin(w)")
        a(f"      w := {A1:.12E} * hw[q] * (ns + {adv:.6f})")
        a(f"      y := y - {gS * G:.6f} * (wa[jj] * cos(w) + wb[jj] * sin(w))")
        a("    ENDFOR")
    # reativo da fundamental (pico, soma dos grupos, + = capacitivo): o da carga e/ou o valor fixo, limitado à nominal
    a("    v1 := sqrt(va1[k] * va1[k] + vb1[k] * vb1[k])")
    reat = bool(r.comp_reativo or Iq_fix)
    if reat:
        a("    qs := 0")
        if r.comp_reativo:
            a("    IF v1 > 1 THEN")
            a("      qs := (ib1[k] * va1[k] - ia1[k] * vb1[k]) / v1")
            a("      qs := qs * Taxa")
            a("    ENDIF")
        if Iq_fix:
            a(f"    qs := qs + {Iq_fix * G:.4f}")
        a("    qs := min(Itot * sqrt(2), max(-Itot * sqrt(2), qs))")
        a("    lim := sqrt(max(0, Itot * Itot - qs * qs / 2))")
    # limite da corrente total: o reativo tem prioridade (PREMISSA) e a parte harmônica é escalada para caber no que sobra
    # da nominal, com 2 % de folga
    a("    f := 1")
    a(f"    IF tot > {'lim * lim' if reat else 'Itot * Itot'} THEN")
    a(f"      f := {'lim' if reat else 'Itot'} / sqrt(tot)")
    a("    ENDIF")
    a(f"    hm[k] := f * y / {G} * Taxa")
    a("    s2[k] := tot")
    # fundamental: ativa (tensão CC) e reativa
    a("    d1 := 0")
    a("    IF v1 > 1 THEN")
    a(f"      w := {A1:.12E} * (ns + {adv:.6f})")
    a("      c := cos(w)")
    a("      s := sin(w)")
    a("      d1 := -ipk * (va1[k] * c + vb1[k] * s) / v1")
    if reat:
        a(f"      d1 := d1 + rmp * qs / {G} * (va1[k] * s - vb1[k] * c) / v1")
    a("    ENDIF")
    a("    irq[k] := irp[k]")                                  # referência que valia para o instante atual (n)
    a("    irp[k] := ir[k]")
    a("    ir[k] := rmp * hm[k] + d1")
    if ga > 0:                                                  # resistor virtual: passa-alta de 1ª ordem da tensão da barra
        tau = 1.0 / (2 * math.pi * float(getattr(r, "f_amort_hz", 1000.0)))
        a(f"    vh[k] := {tau / (tau + Ts):.6f} * (vh[k] + vb[k] - vz[k])")
        a("    vz[k] := vb[k]")
        a(f"    ir[k] := ir[k] - rmp * Gam * vh[k]")
    a("    ir[k] := min(Ipico, max(-Ipico, ir[k]))")
    a("  ENDFOR")
    # 3 fases 3 fios: a ponte não tem caminho de neutro, então a referência não pode ter sequência zero (num filtro real
    # o controle trabalha em duas coordenadas e ela nem existe). Retirada aqui, depois dos limites.
    a("  zs := (ir[1] + ir[2] + ir[3]) / 3")
    a("  FOR k := 1 TO 3 DO")
    a("    ir[k] := ir[k] - zs")
    # erro no mesmo instante: corrente medida agora × referência calculada duas amostras atrás para agora. Comparar com a
    # referência adiantada somava um erro falso que crescia com a ordem (15 a 45 % de corrente a mais da 23a à 49a).
    a("    es[k] := irq[k] - ic[k]")
    a(f"    un[k] := vb[k] + {Lm / Ts:.6E} * (ir[k] - irp[k]) + Kcor * es[k]")
    a("  ENDFOR")
    a("ENDIF")
    # ------------------------------------------------ a cada passo: modulação e PWM
    a(f"vd2 := max(vp - vn, {0.5 * 1.35 * r.V:.1f}) / 2")
    a("mx := max(uo[1], max(uo[2], uo[3]))")
    a("mi := min(uo[1], min(uo[2], uo[3]))")
    a("mz := (mx + mi) / 2")
    a("fr := t * Fpwm + fr0")
    a("fr := fr - trunc(fr)")
    a("tri := abs(2 * fr - 1)")
    a("FOR k := 1 TO 3 DO")
    if dv_p > 0:                                                # tempo morto residual + condução: tira tensão no sentido da corrente
        a(f"  dq := {dv_p:.4f} * min(1, max(-1, ic[k] / {0.02 * math.sqrt(2) * Inom:.3f}))")
        a("  m[k] := min(1, max(-1, (uo[k] - mz - dq) / vd2))")
    else:
        a("  m[k] := min(1, max(-1, (uo[k] - mz) / vd2))")
    a("  gp[k] := 0")
    a("  go[k] := 0")
    a("  gn[k] := 0")
    a("  IF en > 0 THEN")
    if r.niveis == 3:
        a("    IF m[k] > tri THEN")
        a("      ds := 1")
        a("    ELSIF m[k] < tri - 1 THEN")
        a("      ds := -1")
        a("    ELSE")
        a("      ds := 0")
        a("    ENDIF")
    else:
        a("    IF m[k] > 2 * tri - 1 THEN")
        a("      ds := 1")
        a("    ELSE")
        a("      ds := -1")
        a("    ENDIF")
    # Exatamente uma chave fechada por fase, trocadas no mesmo passo. Verificado passo a passo: com o resistor próprio de
    # cada chave não há passo com capacitor em curto nem com a fase aberta. Sem tempo morto: o diodo ideal do ATP leva um
    # passo para conduzir, e a corrente do indutor ficaria esse passo sem caminho. Os diodos em antiparalelo só atuam na
    # pré-carga e são desligados quando o controle habilita (chaves_conversor).
    a("    IF ds > 0.5 THEN")
    a("      gp[k] := 1")
    a("    ELSIF ds < -0.5 THEN")
    a("      gn[k] := 1")
    a("    ELSE")
    a("      go[k] := 1")
    a("    ENDIF")
    a("  ENDIF")
    a("ENDFOR")
    a("ENDEXEC")
    a("ENDMODEL")
    for ln in o:
        if len(ln) > 80:
            raise ValueError("Linha de MODELS com mais de 80 colunas: " + ln)
    return o


def secao_models(r, dt, t_ahf, rampa) -> List[str]:
    """Seção MODELS … ENDMODELS do deck (vai depois de BLANK TACS)."""
    G = max(1, int(r.grupos))
    L = ["MODELS", "INPUT"]
    for k in FASES:
        L.append(f"  MVB{k} {{v(BUS{k})}}")
        L.append(f"  MIG{k} {{i(TR{k})}}")
    for g in range(G):
        sg = "" if g == 0 else str(g)
        for k in FASES:
            L.append(f"  MA{k}{sg} {{i(AO{sg}{k})}}")
            L.append(f"  MC{k}{sg} {{i(IM{sg}{k})}}")
        L.append(f"  MVP{sg} {{v(YQ{sg})}}")
        L.append(f"  MVN{sg} {{v(YN{sg})}}")
        if r.niveis == 3:
            L.append(f"  MVO{sg} {{v(YO{sg})}}")
    L.append("OUTPUT")
    for g in range(G):
        sg = "" if g == 0 else str(g)
        for k in FASES:
            L += [f"  GP{sg}{k}", f"  GO{sg}{k}", f"  GN{sg}{k}"]
    L += modelo(r, G, dt, t_ahf, rampa, "AHFC")
    fs_ef = amostragem(r, dt)[3]
    for g in range(G):
        sg = "" if g == 0 else str(g)
        tn0, fr0 = relogio(r, g, G, fs_ef)
        L.append(f"USE AHFC AS AHFC{g}")
        L += ["DATA", f"  tn0 := {tn0:.4f}", f"  fr0 := {fr0:.4f}",
              f"  nmod := {fator_carga_modulo(r, g)}"]
        L.append("INPUT")
        for i, k in enumerate(FASES, 1):
            L.append(f"  vb[{i}] := MVB{k}")
            L.append(f"  ig[{i}] := MIG{k}")
            L.append(f"  ia[{i}] := " + corrente_carga_modulo(r, g, k).split("* ")[-1])
            L.append(f"  ic[{i}] := MC{k}{sg}")
        L.append(f"  vp := MVP{sg}")
        L.append(f"  vn := MVN{sg}")
        L.append(f"  vo := MVO{sg}" if r.niveis == 3 else "  vo := 0")
        L.append("OUTPUT")
        for i, k in enumerate(FASES, 1):
            L += [f"  GP{sg}{k} := gp[{i}]", f"  GO{sg}{k} := go[{i}]", f"  GN{sg}{k} := gn[{i}]"]
        L.append("ENDUSE")
    L.append("RECORD")
    L += ["  AHFC0.ir[1] AS IRA", "  AHFC0.ir[2] AS IRB", "  AHFC0.ir[3] AS IRC", "  AHFC0.m[1] AS MA", "  AHFC0.vf AS VDCF",
          "  AHFC0.ipk AS IPK", "  AHFC0.gp[1] AS GPA0", "  AHFC0.go[1] AS GOA0", "  AHFC0.gn[1] AS GNA0", "  AHFC0.en AS ENA",
          "  AHFC0.dvo AS DVO"]
    L.append("ENDMODELS")
    return L


def ramos_conversor(r, ramo) -> List[str]:
    """Barramento CC e ramos auxiliares da ponte de cada grupo (os ramos do LCL são os do deck)."""
    G = max(1, int(r.grupos))
    C = r.Cdc_ahf_uf_mod * 1e-6 * r.n_mod / G           # capacitância total do barramento do grupo
    out = []
    # resistência de condução por chave: 1 mΩ por grupo (ordem de grandeza de módulos em paralelo; PREMISSA). Também é o
    # "resistor mínimo" que o ATP exige para chaves controladas não ficarem ligadas ao mesmo nó (Aredes et al., IPST 2003).
    Ron = float(getattr(r, "Ron_ahf", 1e-3))
    for g in range(G):
        sg = "" if g == 0 else str(g)
        out.append(ramo(f"YP{sg}", f"YQ{sg}", R=float(getattr(r, "R_pre_ahf", 1.0))))     # pré-carga (curto-circuitada depois)
        if r.niveis == 3:
            out.append(ramo(f"YQ{sg}", f"YO{sg}", R=1e-3, C=2 * C))
            out.append(ramo(f"YO{sg}", f"YN{sg}", R=1e-3, C=2 * C))
            out.append(ramo(f"YQ{sg}", f"YO{sg}", R=20e3))                                # resistores de equalização/descarga
            out.append(ramo(f"YO{sg}", f"YN{sg}", R=20e3))
            out.append(ramo(f"YO{sg}", "", R=1e6))
        else:
            out.append(ramo(f"YQ{sg}", f"YN{sg}", R=1e-3, C=C))
            out.append(ramo(f"YQ{sg}", f"YN{sg}", R=40e3))
            out.append(ramo(f"YN{sg}", "", R=1e6))
        if getattr(r, "Cy_ahf_uf", 0.0) > 0:                                              # capacitor Y do filtro EMC do AHF (PREMISSA)
            out.append(ramo(f"YO{sg}" if r.niveis == 3 else f"YN{sg}", "", R=0.01, C=r.Cy_ahf_uf * 1e-6 * r.n_mod / G))
        for k in FASES:
            out.append(ramo(f"YP{sg}", f"SP{sg}{k}", R=Ron))                               # resistência de condução da chave
            if r.niveis == 3:
                out.append(ramo(f"SO{sg}{k}", f"YO{sg}", R=Ron))
            out.append(ramo(f"SN{sg}{k}", f"YN{sg}", R=Ron))
            # cada diodo tem a sua chave de tempo em série (chaves_conversor); 1 MΩ em paralelo com ela só para o nó
            # do diodo não ficar solto depois que a chave abre
            out.append(ramo(f"VAF{sg}{k}", f"XU{sg}{k}", R=1e6))
            out.append(ramo(f"YN{sg}", f"XL{sg}{k}", R=1e6))
            out.append(ramo(f"VAF{sg}{k}", f"YP{sg}", R=500.0, C=0.01e-6))                # amortecimento das chaves
            out.append(ramo(f"YN{sg}", f"VAF{sg}{k}", R=500.0, C=0.01e-6))
    return out


def chaves_conversor(r, no, f, t_pre, t_dio) -> List[str]:
    """Chaves da ponte (tipo 13 comandadas pelo MODELS), diodos em antiparalelo (tipo 11) e chave da pré-carga."""
    G = max(1, int(r.grupos))
    out = []
    for g in range(G):
        sg = "" if g == 0 else str(g)
        for k in FASES:
            # cada chave tem o seu resistor em série (ramos_conversor): chaves controladas não dividem nó entre si
            out.append(("13" + no(f"SP{sg}{k}") + no(f"VAF{sg}{k}")).ljust(70) + f"GP{sg}{k}".ljust(6) + "   0")
            if r.niveis == 3:
                out.append(("13" + no(f"VAF{sg}{k}") + no(f"SO{sg}{k}")).ljust(70) + f"GO{sg}{k}".ljust(6) + "   0")
            out.append(("13" + no(f"VAF{sg}{k}") + no(f"SN{sg}{k}")).ljust(70) + f"GN{sg}{k}".ljust(6) + "   0")
            out.append(("11" + no(f"XU{sg}{k}") + no(f"YP{sg}")).ljust(79) + "0")
            out.append(("11" + no(f"XL{sg}{k}") + no(f"VAF{sg}{k}")).ljust(79) + "0")
            # Diodos em antiparalelo: ligados só até o controle habilitar. Uma chave de tempo POR DIODO: com um nó comum
            # aos três diodos (versão anterior) o diodo que estava fechado levava um passo para abrir quando outra fase
            # comutava, e duas fases ficavam ligadas por 2 mΩ nesse passo (85 kA por 0,2 µs, ~100 kW de perda falsa).
            out.append("  " + no(f"VAF{sg}{k}") + no(f"XU{sg}{k}") + f(-1.0, 10) + f(t_dio, 10) + f(1e9, 10))
            out.append("  " + no(f"YN{sg}") + no(f"XL{sg}{k}") + f(-1.0, 10) + f(t_dio, 10) + f(1e9, 10))
        out.append("  " + no(f"YP{sg}") + no(f"YQ{sg}") + f(t_pre, 10) + f(100.0, 10) + f(0.0, 10))
    return out


def descricao(r, dt=2e-7) -> Dict[str, Any]:
    """Resumo auditável do que o nível completo está usando (para o relatório e o documento de base do modelo)."""
    N, Ts, razao, fs_ef = amostragem(r, dt)
    G = max(1, int(r.grupos))
    C = r.Cdc_ahf_uf_mod * 1e-6 * r.n_mod
    kpv, kiv = ganhos_vcc(r, C / G)
    return dict(nivel="completo", ordens=ordens_controle(r), amostras_por_ciclo=N, amostras_por_bloco_dft=dizimacao(r, N), f_amostragem=1 / Ts, f_portadora=fs_ef,
                avanco_amostras=2.0 - r.td_res() / Ts, Cdc_total_mF=C * 1e3, Kp_vcc=kpv, Ki_vcc=kiv, grupos=G, paralelo=getattr(r, "paralelo", "ideal") if G > 1 else "um conversor equivalente",
                deteccao=getattr(r, "deteccao", "seletiva"), malha=getattr(r, "malha", "aberta"),
                premissas=["LCL por módulo (L1_mod, C_mod, Rd_mod, L2_mod)", "capacitor do barramento CC por módulo (Cdc_ahf_uf_mod)",
                           "ganhos das malhas (k_corrente, banda da malha de Vcc)", "erros do controle (erro_L, erro_tc, eta_comp)", "tensão CC de trabalho (Vdc_ahf)",
                           "fator de pico de corrente (pico_fator)", "pré-carga acelerada (R_pre_ahf) – só para encurtar a simulação",
                           "tempo morto, sua compensação e queda de condução (t_morto_us, comp_morto, v_cond), aplicados como erro médio de tensão",
                           "3 fases 3 fios: sem caminho de neutro; referência sem sequência zero"])
