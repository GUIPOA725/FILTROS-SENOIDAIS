"""Motor de transitórios eletromagnéticos em Python (REQ-SIM-025) – segunda opinião independente do ATP.

Método: análise nodal com os modelos de companhia de Dommel (regra trapezoidal), passo fixo. Diodo = resistência Ron/Roff com estado
achado por iteração dentro do passo. Na troca de estado, dois meios-passos de Euler implícito (CDA) evitam a oscilação numérica da
regra trapezoidal. Não lê nem usa nada do ATP: recebe só os dados elétricos do circuito.

Unidades: ohm, henry, farad, volt, ampere, segundo. Nó "" ou "0" = terra.
"""
import math

import numpy as np


class CargaPWM:
    """Inversor de 2 níveis com chaves ideais + cabo + motor (R-L e força eletromotriz), visto do barramento CC (REQ-SIM-025).

    Devolve a corrente CC no instante t. PWM regular com triangular e injeção de sequência zero (mín-máx); a referência é corrigida pela
    tensão CC filtrada (tau). E, fe: pico e ângulo da fem; angulo: defasagem do motor; portadora: (atraso, amostragem) em períodos.
    """

    def __init__(self, q, n, f1, fc, Vref, L, R, E, fe, tau=0.010, vmin=359.1, vcc0=510.0, angulo=0.0, portadora=(0.0, 0.5), liga=0.024, rampa=(0.025, 0.01)):
        self.q, self.n, self.w, self.fc, self.Vref, self.L, self.R, self.E, self.fe = q, n, 2 * np.pi * f1, fc, Vref, L, R, E, fe
        self.tau, self.vmin, self.vf, self.ang, self.port, self.liga, self.rampa = tau, vmin, vcc0, angulo, portadora, liga, rampa
        self.t, self.ifase, self.i, self.dif = 0.0, [0.0, 0.0, 0.0], 0.0, [0.0, 0.0, 0.0]
        self.F = (0.0, -2 * np.pi / 3, 2 * np.pi / 3)

    def __call__(self, t, x):
        h = t - self.t
        if h <= 0:                                                    # repetição do mesmo instante (troca de estado dos diodos)
            return self.i
        self.t = t
        v = x[self.q] - x[self.n]
        self.vf += (v - self.vf) * min(1.0, h / self.tau)
        if t < self.liga:
            return 0.0
        en = min(1.0, max(0.0, (t - self.rampa[0]) / self.rampa[1]))
        c = t * self.fc + self.port[0]
        T = math.floor(c)
        tc, tri = (T + self.port[1]) / self.fc, abs(2 * (c - T) - 1) * 2 - 1
        m = en * self.Vref / max(self.vf, self.vmin)
        u = [m * math.sin(self.w * tc + self.ang + a) for a in self.F]
        z = (max(u) + min(u)) / 2
        dif = [y - z - tri for y in u]                                   # fração do passo com a chave de cima ligada
        s = [1.0 if a > 0 and b > 0 else 0.0 if a <= 0 and b <= 0 else max(a, b) / (abs(a) + abs(b)) for a, b in zip(self.dif, dif)]
        self.dif = dif
        med, i = sum(s) / 3, 0.0
        for j, a in enumerate(self.F):
            e = en * self.E * math.sin(self.w * t + self.fe + self.ang + a)
            self.ifase[j] = (self.ifase[j] + h / self.L * (v * (s[j] - med) - e)) / (1 + h * self.R / self.L)
            i += s[j] * self.ifase[j]
        self.i = i
        return i


class Nucleo:
    """Núcleo do trafo com saturação: corrente de magnetização pela curva fluxo × corrente (picos); fluxo = integral da tensão do enrolamento."""

    def __init__(self, a, b, curva):
        self.a, self.b, self.i, self.fl = a, b, [0.0] + [q for q, _ in curva], [0.0] + [q for _, q in curva]
        self.t = self.psi = self.v = self.c = 0.0

    def __call__(self, t, x):
        h = t - self.t
        if h <= 0:
            return self.c
        v = (x[self.a] if self.a >= 0 else 0.0) - (x[self.b] if self.b >= 0 else 0.0)
        self.psi += h * (v + self.v) / 2
        self.t, self.v = t, v
        a, k = abs(self.psi), 1
        while k < len(self.fl) - 1 and a > self.fl[k]:
            k += 1
        i = self.i[k - 1] + (a - self.fl[k - 1]) * (self.i[k] - self.i[k - 1]) / (self.fl[k] - self.fl[k - 1])
        self.c = math.copysign(i, self.psi)
        return self.c


def partida(U, w, a, t, T=0.02):
    """Tensão U·cos(wt + a) com subida em T sem deixar fluxo residual no trafo: derivada de U/w·r(t)·sen(wt + a)."""
    if t >= T:
        return U * math.cos(w * t + a)
    r, dr = (1 - math.cos(math.pi * t / T)) / 2, math.pi / (2 * T) * math.sin(math.pi * t / T)
    return U * (r * math.cos(w * t + a) + dr * math.sin(w * t + a) / w)


class Circuito:
    def __init__(self):
        self.nos, self.R, self.L, self.C, self.D, self.J, self.E = {}, [], [], [], [], [], []
        self.K = {}                                               # elementos ligados através da relação do trafo: (lista, posição) → {nó: coeficiente}
        self.eq, self._b = [], None                               # equipamentos do desenho (REQ-SIM-035)

    def no(self, n):
        if n in ("", "0", None):
            return -1
        return self.nos.setdefault(n, len(self.nos))

    def bloco(self, a, b, tipo, nome, dados=()):
        """Os elementos criados a partir daqui pertencem a este equipamento (é o que o desenho e a tabela mostram)."""
        self._b = dict(a=a, b=b, tipo=tipo, nome=nome, dados=list(dados), calc="", calcula=True, elementos=[])
        self.eq.append(self._b)

    def _anota(self, tipo, a, b, valor):
        if self._b is None:
            self.bloco("", "", "", "sem equipamento")
        self._b["elementos"].append((tipo, a or "terra", b or "terra", valor))

    def r(self, a, b, R):
        self._anota("R", a, b, R)
        self.R.append((self.no(a), self.no(b), 1.0 / R))

    def l(self, a, b, L, i0=0.0, nome=""):
        self._anota("L", a, b, L)
        self.L.append((self.no(a), self.no(b), L, i0, nome))

    def c(self, a, b, C, v0=0.0):
        self._anota("C", a, b, C)
        self.C.append((self.no(a), self.no(b), C, v0))

    def diodo(self, anodo, catodo, Ron=1e-3, Roff=1e5):
        self._anota("D", anodo, catodo, Ron)
        self.D.append((self.no(anodo), self.no(catodo), 1.0 / Ron, 1.0 / Roff))

    def fonte_i(self, a, b, f):
        """Corrente f(t, v) que sai do nó a e entra no nó b; v = função que devolve a tensão de um nó no passo anterior."""
        self._anota("I", a, b, None)
        self.J.append((self.no(a), self.no(b), f))

    def fonte_v(self, a, f, Rs=1e-6):
        """Fonte de tensão f(t) do nó a para a terra, atrás de Rs."""
        self._anota("V", a, "", None)
        self.E.append((self.no(a), f, 1.0 / Rs))

    def trafo_dyn(self, nome, mt, bt, V1, V2, R1, L1, R2, L2, curva=(), Rm=0.0, Rp=0.0, Cab=0.0):
        """Trafo de dois enrolamentos por fase, triângulo na MT (A-B, B-C, C-A) e estrela aterrada na BT.

        V1 = tensão do enrolamento de MT, V2 = de fase da BT; R1, L1 por enrolamento de MT; R2, L2 na BT; curva = [(A, V·s)] do núcleo na MT;
        R, L e Rp aceitam {fase: valor}; Rp (na BT) em paralelo com a dispersão inteira; Cab = capacitância MT–BT por fase. mt, bt = prefixo dos nós (mt + 'A' ...)."""
        n = V1 / V2
        dados = (R1, L1, R2, L2, Rp)
        for f, g in zip("ABC", "BCA"):
            R1, L1, R2, L2, Rp = (q[f] if isinstance(q, dict) else q for q in dados)      # valor único ou por fase
            h1, h2, e1, e2, y = mt + f, mt + g, nome + "e" + f, nome + "s" + f, bt + f
            self.l(h1, nome + "h" + f, L1)
            self.r(nome + "h" + f, e1, R1)
            if curva:
                self.fonte_i(e1, h2, Nucleo(self.no(e1), self.no(h2), curva))
            if Rm:
                self.r(e1, h2, Rm)
            self.l(e1, e2, L2)                                        # acoplamento: (v_MT)/n − v_BT na dispersão do secundário
            self.K["L", len(self.L) - 1] = {self.no(e1): 1 / n, self.no(h2): -1 / n, self.no(e2): -1.0}
            self.r(e2, y, R2)
            if Rp:
                self.r(h1, y, Rp)
                self.K["R", len(self.R) - 1] = {self.no(h1): 1 / n, self.no(h2): -1 / n, self.no(y): -1.0}
            if Cab:
                self.c(h1, y, Cab)

    # ------------------------------------------------------------------------------------------------ solução
    @staticmethod
    def _inc(ramos, n):
        A = np.zeros((len(ramos), n))
        for k, x in enumerate(ramos):
            if x[0] >= 0:
                A[k, x[0]] += 1
            if x[1] >= 0:
                A[k, x[1]] -= 1
        return A

    def simular(self, tmax, dt, medir_v=(), medir_i=(), t_ini=0.0, passo_saida=1):
        """medir_v: nomes de nó; medir_i: nomes dados aos indutores. Devolve (t, {nome: vetor}, info)."""
        n = len(self.nos)
        AR, AL, AC, AD = (self._inc(x, n) for x in (self.R, self.L, self.C, self.D))
        for (tp, k), q in self.K.items():
            A = AR if tp == "R" else AL
            A[k] = 0
            for a, x in q.items():
                A[k, a] = x
        gR = np.array([x[2] for x in self.R])
        Lv, iL = np.array([x[2] for x in self.L]), np.array([x[3] for x in self.L], float)
        Cv, vC = np.array([x[2] for x in self.C]), np.array([x[3] for x in self.C], float)
        gon, goff = np.array([x[2] for x in self.D]), np.array([x[3] for x in self.D])
        G0 = AR.T @ (gR[:, None] * AR)
        for a, _, g in self.E:
            G0[a, a] += g
        vL, iC = np.zeros(len(Lv)), np.zeros(len(Cv))
        est = np.zeros(len(self.D), bool)
        base = {}
        for m, h, k in (("T", dt, 0.5), ("E", dt / 2, 1.0)):              # trapezoidal no passo; Euler implícito em meio passo
            gL, gC = h * k / Lv, Cv / (h * k)
            base[m] = (G0 + AL.T @ (gL[:, None] * AL) + AC.T @ (gC[:, None] * AC), gL, gC)
        cache, x = {}, np.zeros(n)

        def inv(m, e):
            ch = (m, e.tobytes())
            if ch not in cache:
                if len(cache) > 6000:
                    cache.clear()
                g = np.where(e, gon, goff)
                cache[ch] = np.linalg.inv(base[m][0] + AD.T @ (g[:, None] * AD))
            return cache[ch]

        def passo(m, t, e):
            _, gL, gC = base[m]
            hL = iL + gL * vL if m == "T" else iL
            hC = gC * vC + iC if m == "T" else gC * vC
            b = -AL.T @ hL + AC.T @ hC
            for a, f, g in self.E:
                b[a] += g * f(t)
            for a, c, f in self.J:
                i = f(t, x)
                if a >= 0:
                    b[a] -= i
                if c >= 0:
                    b[c] += i
            for _ in range(30):
                y = inv(m, e) @ b
                novo = (AD @ y) > 0                                      # condução: tensão direta (corrente = g·v, mesmo sinal)
                if (novo == e).all():
                    return y, e, gL, gC, hL, hC, True
                e = novo
            return y, e, gL, gC, hL, hC, False

        def tabela(h, k):
            """Matriz e condutâncias para um passo de tamanho qualquer (só na comutação)."""
            gL, gC = h * k / Lv, Cv / (h * k)
            return G0 + AL.T @ (gL[:, None] * AL) + AC.T @ (gC[:, None] * AC), gL, gC

        def resolve(tab, m, t, e):
            Gm, gL, gC = tab
            hL = iL + gL * vL if m == "T" else iL
            hC = gC * vC + iC if m == "T" else gC * vC
            b = -AL.T @ hL + AC.T @ hC
            for a, f, g in self.E:
                b[a] += g * f(t)
            for a, c, f in self.J:
                i = f(t, x)
                if a >= 0:
                    b[a] -= i
                if c >= 0:
                    b[c] += i
            return np.linalg.solve(Gm + AD.T @ (np.where(e, gon, goff)[:, None] * AD), b), hL, hC

        N = int(round(tmax / dt))
        iv = [self.nos[a] for a in medir_v]
        nl = [z[4] for z in self.L]
        ii = [nl.index(a) for a in medir_i]
        S, T, nconv, ntroca = [], [], 0, 0
        for k in range(1, N + 1):
            t = k * dt
            y, e, gL, gC, hL, hC, ok = passo("T", t, est)
            if (e != est).any():
                # instante exato da comutação: interpola entre o ponto anterior e a solução com o estado antigo (como nos programas EMT com interpolação)
                ntroca += 1
                rest, t0 = dt, t - dt
                for ev in range(8):
                    vd0 = AD @ x
                    tab = tabela(rest, 0.5)
                    y, hL, hC = resolve(tab, "T", t, est)
                    vd = AD @ y
                    muda = (vd > 0) != est
                    if not muda.any():
                        alfa = 1.0
                    else:
                        q0, q1 = np.where(est, vd0, -vd0)[muda], np.where(est, vd, -vd)[muda]          # positivo = estado ainda válido
                        alfa = float(min(1.0, max(0.0, np.min(np.where(q0 > 0, q0 / np.maximum(q0 - q1, 1e-30), 0.0)))))
                    vL1, vC1 = AL @ y, AC @ y
                    iL1, iC1 = hL + tab[1] * vL1, tab[2] * vC1 - hC
                    iL, vC = iL + alfa * (iL1 - iL), vC + alfa * (vC1 - vC)
                    vL, iC, x = vL + alfa * (vL1 - vL), iC + alfa * (iC1 - iC), x + alfa * (y - x)
                    rest *= 1 - alfa
                    if alfa >= 1.0 or rest < 1e-3 * dt:
                        ok = True
                        break
                    hm = min(rest, 0.05 * dt)                          # passo curto de Euler implícito logo após a troca: tira a oscilação numérica
                    tab = tabela(hm, 1.0)
                    e = est
                    for _ in range(30):
                        y, hL, hC = resolve(tab, "E", t, e)
                        novo = (AD @ y) > 0
                        if (novo == e).all():
                            break
                        e = novo
                    else:
                        ok = False
                    est = e
                    vL, vCn = AL @ y, AC @ y
                    iL, iC, vC, x = hL + tab[1] * vL, tab[2] * vCn - hC, vCn, y
                    rest -= hm
                    if rest < 1e-3 * dt:
                        break
                y = x
            else:
                v = AL @ y
                iL, vL = hL + gL * v, v
                v = AC @ y
                iC, vC = gC * v - hC, v
                x = y
            nconv += not ok
            if t >= t_ini and k % passo_saida == 0:
                T.append(t)
                S.append([x[a] for a in iv] + [iL[a] for a in ii])
        S = np.array(S)
        return np.array(T), {a: S[:, j] for j, a in enumerate(list(medir_v) + list(medir_i))}, dict(passos=N, trocas=ntroca, sem_convergir=nconv)


def ordens(t, y, f1=60.0, hmax=50, ciclos=12):
    """Amplitude complexa de pico por ordem, em janela de 12 ciclos (IEC 61000-4-7 em 60 Hz). y amostrado em passo fixo."""
    dt = (t[-1] - t[0]) / (len(t) - 1)                               # passo médio: o tempo do .pl4 vem em precisão simples e dois pontos vizinhos erram até 2 %
    n = int(round(ciclos / f1 / dt))
    y, tt = np.asarray(y)[-n:], np.asarray(t)[-n:]
    return {h: 2 / n * np.sum(y * np.exp(-2j * np.pi * h * f1 * tt)) for h in range(1, hmax + 1)}


def dht(o):
    return 100 * np.sqrt(sum(abs(a) ** 2 for h, a in o.items() if h > 1)) / abs(o[1])


def inversor6p(c, d, barra, *, cabo, rfi, Lcc, Rcc, Ccc, Rdes, Lm, Rm, E, fe, Vref, vmin, fc, portadora, angulo, f1=60.0, ron=1e-4, notas=None):
    """Um inversor de 6 pulsos inteiro: cabo, filtro RFI, 6 diodos com amortecedor, indutor e capacitor CC, PWM, cabo do motor e motor.

    d = número; cabo = (L1, R1, L2, Rp2) em H e ohm (L2 = None: só R-L); rfi = (C estrela, C terra); Lm, Rm = motor + cabo do motor."""
    notas = notas or {}
    v = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")
    iv, cc, lk = f"INV {d}", f"CC {d}", f"LINK {d}"
    c.bloco(barra, iv, "cabo", f"Cabo {d}", notas.get("cabo", []))
    L1, R1, L2, Rp2 = cabo
    for f in "ABC":
        c.l("BUS" + f, "a" + d + f, L1, nome="I" + d + f)
        c.r("a" + d + f, ("b" if L2 else "R") + d + f, R1)
        if L2:
            c.l("b" + d + f, "R" + d + f, L2)
            c.r("b" + d + f, "R" + d + f, Rp2)
    c.bloco(iv, "", "rc", f"Filtro RFI {d}", [f"{v(rfi[0] * 1e6)} µF em estrela + {v(rfi[1] * 1e6)} µF à terra", "(PREMISSA)"])
    for f in "ABC":
        c.r("R" + d + f, "x" + d + f, 0.01)
        c.c("x" + d + f, "nx" + d, rfi[0])
        c.c("R" + d + f, "", rfi[1])
    c.r("nx" + d, "", 1e6)
    c.bloco(iv, cc, "diodos", f"Retificador {d}", [f"6 diodos, Ron {v(ron * 1e3)} mΩ", "amortecedor 50 Ω + 20 nF por diodo"])
    for f in "ABC":
        c.diodo("R" + d + f, "p" + d, ron)
        c.diodo("n" + d, "R" + d + f, ron)
        for o in ("p", "n"):
            c.r("R" + d + f, "s" + o + d + f, 50.0)
            c.c("s" + o + d + f, o + d, 0.02e-6)
    c.bloco(cc, lk, "indutor", f"Indutor CC {d}", [f"{v(Lcc * 1e6)} µH"] + notas.get("cc", []))
    c.l("p" + d, "m" + d, Lcc)
    c.r("m" + d, "q" + d, Rcc)
    c.bloco(lk, "", "capacitor", f"Capacitor CC {d}", [f"{v(Ccc * 1e3)} mF, 1 mΩ; {v(Rdes)} Ω em paralelo"])
    c.r("q" + d, "k" + d, 1e-3)
    c.c("k" + d, "n" + d, Ccc)
    c.r("n" + d, "", 1e6)
    c.r("q" + d, "n" + d, Rdes)
    c.bloco(lk, "", "motor", f"PWM + motor {d}", [f"{fc:.0f} Hz, 2 níveis, chaves ideais", f"cabo + motor {v(Lm * 1e6)} µH, {v(Rm * 1e3, 2)} mΩ", f"fem {v(E)} V pico"])
    c.fonte_i("q" + d, "n" + d, CargaPWM(c.no("q" + d), c.no("n" + d), f1, fc, Vref, Lm, Rm, E, fe, vmin=vmin, angulo=angulo, portadora=portadora))


def comparar_pl4(arq, r, ordens_=(1, 5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37, 41, 43, 47, 49)):
    """r = {fase: (tensão, corrente) por ordem} do Python × .pl4 do ATP com BUS e BUS-FD. Imprime e devolve o ATP no mesmo formato."""
    from . import atp, atp_ativo as aa
    p = atp.ler_pl4(arq)
    t, Q = np.asarray(p["t"], float), p["dados"]
    m = t > t[-1] - 0.2 - 1e-9
    g = {f: [ordens(t[m][1:], np.asarray(aa._ser(Q, s), float)[m][1:]) for s in ("V:BUS" + f, f"I:BUS{f}-FD{f}")] for f in "ABC"}
    md = lambda x, j, h: float(np.mean([abs(x[f][j][h]) for f in "ABC"])) / 2 ** .5
    print("média ABC | ordem | V ATP  V Python  dif% | I ATP  I Python  dif%")
    for h in ordens_:
        print("%3d | " % h + " | ".join("%8.3f %8.3f %+6.1f" % (md(g, j, h), md(r, j, h), 100 * (md(r, j, h) / md(g, j, h) - 1)) for j in (0, 1)))
    for f in "ABC":
        print(f, "DHTv ATP %.2f Python %.2f | DHTi ATP %.2f Python %.2f" % (dht(g[f][0]), dht(r[f][0]), dht(g[f][1]), dht(r[f][1])))
    return g
