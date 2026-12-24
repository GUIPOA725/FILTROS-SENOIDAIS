"""Trabalhador da ponte com a PlataformaQEE (v1.50.0, REQ-INT-001) – roda num PROCESSO SEPARADO, nunca dentro da FSEN.

Uso:  python ponte_qee_worker.py <pasta_da_QEE> <arquivo_do_analisador> <saida.json>

Importa os LEITORES da PlataformaQEE instalada (somente leitura – nada é alterado, copiado ou gravado na pasta dela; o cache da
QEE é desligado) e grava um resumo padronizado da medição em JSON: período, séries (P, Q, FP, I, THD), estatísticas (média,
P95, máximo), espectro de corrente (A) e de tensão (%) por ordem e as condições de carga encontradas na série (patamares de P).
Este arquivo não importa nada da FSEN: assim a QEE roda no Python dela, com as bibliotecas dela.
"""
import json
import os
import re
import sys
import time


def _f(x):
    try:
        x = float(x)
        return None if x != x else round(x, 6)
    except Exception:
        return None


def _stats(s):
    s = s.dropna()
    if not len(s):
        return None
    return dict(media=_f(s.mean()), p95=_f(s.quantile(0.95)), p05=_f(s.quantile(0.05)), max=_f(s.max()), min=_f(s.min()), n=int(len(s)))


def _col(cols, *pats):
    for p in pats:
        r = re.compile(p, re.I)
        for c in cols:
            if r.search(c):
                return c
    return None


def _ler(qee, arq):
    sys.path.insert(0, qee)
    ext = os.path.splitext(arq)[1].lower()
    from qee import leitura as L                       # leitor genérico da QEE (escolhe o formato pelo arquivo)
    try:
        return L.ler_txt(arq, usar_cache=False, log=lambda *a: None), "leitura.ler_txt"
    except TypeError:
        pass
    if ext in (".ddbx", ".ddb", ".px5"):
        from qee import dranetz_ddb as D
        return D.grandezas(arq, log=lambda *a: None), "dranetz_ddb.grandezas"
    if ext in (".dv7", ".dv6"):
        from qee import dranview_dv7 as D
        return D.grandezas(arq, log=lambda *a: None), "dranview_dv7.grandezas"
    raise ValueError(f"formato não suportado pela ponte: {ext}")


def _harm(df, cols, X, unid):
    """Espectro por ordem: P95 das médias e máximo dos máximos – o maior entre as fases A, B e C."""
    out = {}
    for h in range(2, 64):
        p95 = mx = None
        for f in "ABC":
            ca, cm = f"{f}{X} HG{h:02d}Avg[{unid}]", f"{f}{X} HG{h:02d}Max[{unid}]"
            if ca in cols:
                v = _f(df[ca].dropna().quantile(0.95)) if df[ca].notna().any() else None
                p95 = v if p95 is None or (v is not None and v > p95) else p95
            if cm in cols:
                v = _f(df[cm].max())
                mx = v if mx is None or (v is not None and v > mx) else mx
        if p95 is not None or mx is not None:
            out[h] = dict(p95=p95, max=mx)
    return out


def _patamares(p, faixa=0.04, min_frac=0.05):
    """Condições de carga = PATAMARES da potência ativa (ex. CASAN: 2 inversores ≈ 825 kW até 10:40, 3 inversores ≈ 1183 kW
    depois). Histograma da P em faixas de 2 % da máxima; cada pico com ≥ 5 % dos registros é um patamar; cada registro vai
    para o patamar mais próximo se estiver a menos de 4 % da P máxima dele – a rampa entre patamares (partida de motor)
    fica fora. Devolve uma lista de máscaras booleanas, do menor patamar para o maior."""
    import numpy as np
    v = np.asarray(p, dtype=float)
    ok = ~np.isnan(v)
    ref = float(np.nanmax(np.abs(v))) if ok.any() else 0.0
    if ref <= 0 or ok.sum() < 8:
        return [ok]
    larg = 0.02 * ref
    bins = np.arange(np.nanmin(v[ok]) - larg, np.nanmax(v[ok]) + 2 * larg, larg)
    cnt, ed = np.histogram(v[ok], bins=bins)
    cen = (ed[:-1] + ed[1:]) / 2
    modos = []
    for i in np.argsort(-cnt):
        if cnt[i] < min_frac * ok.sum():
            break
        if all(abs(cen[i] - m) > 2 * faixa * ref for m in modos):
            modos.append(cen[i])
    modos = sorted(modos) or [float(np.nanmedian(v[ok]))]
    mascaras = []
    for m in modos:
        mk = ok & (np.abs(v - m) <= faixa * ref)
        if mk.sum():
            c = float(np.nanmedian(v[mk]))                  # recentra no patamar real
            mascaras.append(ok & (np.abs(v - c) <= faixa * ref))
    return mascaras or [ok]


def _ondas(qee, arq, cond, f1=60.0, ciclos=3, max_capt=8):
    """Formas de onda MEDIDAS (capturas do analisador) – v1.50.0: "forma de onda muito importante". Para cada condição de
    carga, a captura mais próxima do meio do patamar: 3 ciclos de tensão e corrente das 3 fases, em ms a partir do início, e o
    espectro da corrente pela FFT da própria captura (confere o registro de 10 min e calibra o modelo do inversor no ATP)."""
    import numpy as np
    import pandas as pd
    sys.path.insert(0, qee)
    from qee import dranetz_ddb as D
    df = D.ondas(arq, log=lambda *a: None)
    if df is None or len(df) < 10:
        return dict(tem=False, capturas=[])
    df.columns = [str(c) for c in df.columns]
    nomes = {}
    for c in df.columns[1:]:
        m = re.match(r"^([ABC])([VI])", c)
        if m and "HF" not in c.upper() and (m.group(1) + m.group(2)) not in nomes:
            nomes[m.group(1) + m.group(2)] = c
    t = pd.to_datetime(df["t"])
    ns = t.astype("int64").values
    gap = np.where(np.diff(ns) > 2e6)[0]                       # > 2 ms entre amostras = outra captura
    ini = np.r_[0, gap + 1]
    fim = np.r_[gap + 1, len(ns)]
    capts = [(a, b) for a, b in zip(ini, fim) if (ns[b - 1] - ns[a]) >= ciclos / f1 * 1e9 * 0.95 and b - a > 64]
    out = []
    alvos = [(c["n"], pd.Timestamp(c["inicio"]) + (pd.Timestamp(c["fim"]) - pd.Timestamp(c["inicio"])) / 2) for c in cond] or [(0, t.iloc[len(t) // 2])]
    usados = set()
    for n, alvo in alvos:
        if not capts:
            break
        k = min(range(len(capts)), key=lambda i: abs(ns[capts[i][0]] - alvo.value))
        if k in usados:
            continue
        usados.add(k)
        a, b = capts[k]
        tt = (ns[a:b] - ns[a]) / 1e6
        sel = tt <= ciclos / f1 * 1e3
        reg = dict(condicao=n, instante=t.iloc[a].isoformat(), ms=[round(float(x), 4) for x in tt[sel]])
        for k2, c in sorted(nomes.items()):
            reg[k2] = [_f(x) for x in df[c].values[a:b][sel]]
        ia = np.asarray([x if x is not None else 0.0 for x in reg.get("AI", [])], dtype=float)
        if len(ia) > 32:
            n1 = len(ia)
            X = np.abs(np.fft.rfft(ia * np.hanning(n1))) / (n1 / 4) / np.sqrt(2)       # RMS por ordem (janela de Hann)
            dur = (reg["ms"][-1] - reg["ms"][0]) / 1e3 if len(reg["ms"]) > 1 else ciclos / f1
            df_hz = 1.0 / max(dur, 1e-6)
            reg["fft_ia_a"] = {h: _f(X[int(round(h * f1 / df_hz))]) for h in range(1, 51) if int(round(h * f1 / df_hz)) < len(X)}
        out.append(reg)
        if len(out) >= max_capt:
            break
    return dict(tem=True, n_capturas=len(capts), canais=nomes, capturas=out)


def resumo(qee, arq):
    import pandas as pd
    t0 = time.time()
    df, leitor = _ler(qee, arq)
    cols = [str(c) for c in df.columns]
    df.columns = cols
    t = pd.to_datetime(df["t"]) if "t" in cols else None
    C = dict(
        P=_col(cols, r"^TOTP\(kW\)Avg", r"^TOT ?P\(kW\)"), Q=_col(cols, r"^TOTQFnd\(kVAR\)Avg", r"^TOT ?QFnd"),
        S=_col(cols, r"^TOTS-arit\(kVA\)Avg", r"^TOTS.*\(kVA\)Avg", r"^TOT ?S"), DPF=_col(cols, r"^TOTDPF.*Avg", r"^TOT ?DPF"),
        PF=_col(cols, r"^TOTPFAvg", r"^TOT ?PF"),
        IA=_col(cols, r"^AIrmsAvg", r"^AIrms(Value)?\["), IB=_col(cols, r"^BIrmsAvg", r"^BIrms(Value)?\["), IC=_col(cols, r"^CIrmsAvg", r"^CIrms(Value)?\["),
        VAB=_col(cols, r"^A-BVrmsAvg", r"^A-BVrms(Value)?\["), VBC=_col(cols, r"^B-CVrmsAvg", r"^B-CVrms(Value)?\["), VCA=_col(cols, r"^C-AVrmsAvg", r"^C-AVrms(Value)?\["),
        THDiA=_col(cols, r"^AIThdAvg", r"^AIThd"), THDiB=_col(cols, r"^BIThdAvg", r"^BIThd"), THDiC=_col(cols, r"^CIThdAvg", r"^CIThd"),
        THDvA=_col(cols, r"^AVThdAvg", r"^AVThd"), THDvB=_col(cols, r"^BVThdAvg", r"^BVThd"), THDvC=_col(cols, r"^CVThdAvg", r"^CVThd"))
    est = {k: _stats(df[c]) for k, c in C.items() if c}
    serie = {}
    if t is not None and C.get("P"):
        m = df[C["P"]].notna()
        tt = t[m].reset_index(drop=True)
        passo = max(1, int(m.sum()) // 1500)
        for k, c in C.items():
            if c:
                serie[k] = [_f(x) for x in df.loc[m, c].reset_index(drop=True).iloc[::passo]]
        serie["t"] = [x.isoformat() for x in tt.iloc[::passo]]
    hi = _harm(df, cols, "I", "Amps")
    hv = _harm(df, cols, "V", "%")
    cond = []
    if t is not None and C.get("P"):
        m = df[C["P"]].notna()
        dP = df.loc[m].reset_index(drop=True)
        tP = t[m].reset_index(drop=True)
        for i, mk in enumerate(_patamares(dP[C["P"]].values)):
            tm = set(tP[mk])
            janela = df[t.isin(tm)]                         # harmônicas registradas nos mesmos instantes do patamar
            cond.append(dict(n=i + 1, inicio=tP[mk].min().isoformat(), fim=tP[mk].max().isoformat(), registros=int(mk.sum()),
                             **{k: _stats(dP.loc[mk, c]) for k, c in C.items() if c},
                             harm_i=_harm(janela, cols, "I", "Amps"), harm_v_pct=_harm(janela, cols, "V", "%")))
    try:
        ondas = _ondas(qee, arq, cond)
    except Exception as ex:                                     # sem captura de forma de onda no arquivo: segue sem ela
        ondas = dict(tem=False, capturas=[], erro=f"{type(ex).__name__}: {ex}")
    return dict(ondas=ondas, arquivo=os.path.abspath(arq), tamanho=os.path.getsize(arq), modificado=os.path.getmtime(arq), leitor=leitor,
                linhas=int(len(df)), n_grandezas=len(cols) - 1,
                inicio=t.min().isoformat() if t is not None else None, fim=t.max().isoformat() if t is not None else None,
                colunas=C, estatisticas=est, harm_i=hi, harm_v_pct=hv, condicoes=cond, serie=serie, segundos=round(time.time() - t0, 1))


if __name__ == "__main__":
    qee, arq, saida = sys.argv[1:4]
    try:
        r = resumo(qee, arq)
        r["ok"] = True
    except Exception as ex:                      # erro vai no JSON – quem chamou decide (a FSEN segue com o PDF)
        import traceback
        r = dict(ok=False, erro=f"{type(ex).__name__}: {ex}", traceback=traceback.format_exc()[-3000:], arquivo=arq)
    with open(saida, "w", encoding="utf-8") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)
