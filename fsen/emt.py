"""Motor de transitórios eletromagnéticos em Python (REQ-SIM-025) – segunda opinião independente do ATP.

Método: análise nodal com os modelos de companhia de Dommel (regra trapezoidal), passo fixo. Diodo = resistência Ron/Roff com estado
achado por iteração dentro do passo. Na troca de estado, dois meios-passos de Euler implícito (CDA) evitam a oscilação numérica da
regra trapezoidal. Não lê nem usa nada do ATP: recebe só os dados elétricos do circuito.

Unidades: ohm, henry, farad, volt, ampere, segundo. Nó "" ou "0" = terra.
"""
import numpy as np


class Circuito:
    def __init__(self):
        self.nos, self.R, self.L, self.C, self.D, self.J, self.E = {}, [], [], [], [], [], []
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

        N = int(round(tmax / dt))
        iv = [self.nos[a] for a in medir_v]
        nl = [z[4] for z in self.L]
        ii = [nl.index(a) for a in medir_i]
        S, T, nconv, ntroca = [], [], 0, 0
        for k in range(1, N + 1):
            t = k * dt
            y, e, gL, gC, hL, hC, ok = passo("T", t, est)
            if (e != est).any():
                ntroca += 1
                for tt in (t - dt / 2, t):
                    y, est, gL, gC, hL, hC, ok = passo("E", tt, est)
                    v = AL @ y
                    iL, vL = hL + gL * v, v
                    v = AC @ y
                    iC, vC = gC * v - hC, v
                    x = y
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
    dt = t[1] - t[0]
    n = int(round(ciclos / f1 / dt))
    y, tt = np.asarray(y)[-n:], np.asarray(t)[-n:]
    return {h: 2 / n * np.sum(y * np.exp(-2j * np.pi * h * f1 * tt)) for h in range(1, hmax + 1)}


def dht(o):
    return 100 * np.sqrt(sum(abs(a) ** 2 for h, a in o.items() if h > 1)) / abs(o[1])
