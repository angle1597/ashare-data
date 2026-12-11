#!/usr/bin/env python3
"""416 lookahead self-check: signal-timing audit + truncation & future-perturbation tests for retained candidates W4_h1/W4_h2/cold62/cold62_finNP/cold62_Q1, clean T+1 calibre (decision s close, buy s+1 open; W4 open band/fill = execution fields). Paper only."""
import hashlib, os, sys, time, datetime as dt, math
try:
    import pyarrow  # noqa
except Exception:
    v = os.path.expanduser("~/workspace/expert-lane-B/venv/bin/python")
    if os.path.exists(v) and not os.environ.get("_REEXEC415"):
        os.environ["_REEXEC415"] = "1"; os.execv(v, [v] + sys.argv)
import numpy as np, pandas as pd
# scipy unavailable in pyarrow venv: minimal stats shim (F/chi2/t p-values)
from statistics import NormalDist as _ND
class _T:
    @staticmethod
    def sf(x, df):
        # P(T>x) via incomplete beta
        xb = df / (df + x * x)
        ib = _betainc(df / 2, 0.5, xb)
        return 0.5 * ib if x >= 0 else 1 - 0.5 * ib
def _betacf(a, b, x):
    MAXIT, eps, fpmin = 200, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c = 1.0; d = 1 - qab * x / qap
    if abs(d) < fpmin: d = fpmin
    d = 1 / d; h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        if abs(d) < fpmin: d = fpmin
        c = 1 + aa / c
        if abs(c) < fpmin: c = fpmin
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        if abs(d) < fpmin: d = fpmin
        c = 1 + aa / c
        if abs(c) < fpmin: c = fpmin
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < eps: break
    return h
def _betainc(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b
def _gammainc_reg(a, x):
    # regularized lower incomplete gamma P(a,x), series/continued fraction
    if x <= 0: return 0.0
    if x < a + 1:
        ap = a; s = 1.0 / a; de = s
        for _ in range(500):
            ap += 1; de *= x / ap; s += de
            if abs(de) < abs(s) * 1e-14: break
        return s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    # Q via continued fraction
    tiny = 1e-300; b = x + 1 - a; c = 1 / tiny; d = 1 / b; h = d
    for i in range(1, 500):
        an = -i * (i - a); b += 2
        d = an * d + b
        if abs(d) < tiny: d = tiny
        c = b + an / c
        if abs(c) < tiny: c = tiny
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < 1e-14: break
    return 1 - math.exp(-x + a * math.log(x) - math.lgamma(a)) * h
class _Stats:
    t = _T()
    @staticmethod
    def norm_ppf(p): return _ND().inv_cdf(p)
    class norm:
        @staticmethod
        def ppf(p): return _ND().inv_cdf(p)
    @staticmethod
    def f_oneway(*gs):
        gs = [np.asarray(g, float) for g in gs]
        k = len(gs); n = sum(len(g) for g in gs)
        grand = np.concatenate(gs).mean()
        ssb = sum(len(g) * (g.mean() - grand) ** 2 for g in gs)
        ssw = sum(((g - g.mean()) ** 2).sum() for g in gs)
        if ssw == 0: return float("nan"), float("nan")
        F = (ssb / (k - 1)) / (ssw / (n - k))
        x = (k - 1) * F / ((k - 1) * F + (n - k))
        return float(F), float(1 - _betainc((k - 1) / 2, (n - k) / 2, x))
    @staticmethod
    def kruskal(*gs):
        gs = [np.asarray(g, float) for g in gs]
        allv = np.concatenate(gs); n = len(allv)
        order = np.argsort(allv, kind="mergesort"); ranks = np.empty(n, float)
        sv = allv[order]; i = 0; tie = 0.0
        while i < n:
            j = i
            while j + 1 < n and sv[j + 1] == sv[i]: j += 1
            ranks[order[i:j+1]] = (i + j) / 2 + 1
            t_ = j - i + 1; tie += t_ ** 3 - t_
            i = j + 1
        H = 0.0; pos = 0
        for g in gs:
            r = ranks[pos:pos+len(g)].sum(); pos += len(g)
            H += r * r / len(g)
        H = 12 / (n * (n + 1)) * H - 3 * (n + 1)
        if tie > 0: H /= (1 - tie / (n ** 3 - n))
        df = len(gs) - 1
        return float(H), float(1 - _gammainc_reg(df / 2, H / 2))
stats = _Stats()
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
         f"{W}/turn_aligned_v2.npz", f"{W}/data/fin_bs.parquet"]
for f in FILES:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
d = np.load(FILES[0], allow_pickle=True)
O0, C0, H0, L0, V0 = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C0.shape
bs = np.load(FILES[1], allow_pickle=True); assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST0 = bs["isST"].astype(bool); AMT0 = bs["amt"].astype(float)
tu = np.load(FILES[2], allow_pickle=True); assert list(tu["days"]) == days and list(tu["syms"]) == syms
TURN0 = tu["turn"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
yrs = np.array([int(x[:4]) for x in days])
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]} main={int(main.sum())} window_entry {days[S]}..{days[E]} ({E-S+1} trading days)")

def features(O, C, H, L, V, ISST, AMT_BS, TURN):
    """All features at row s use rows <=s only (trailing windows, same-day
    cross-section, forward-fill of past). Returns dict of (t,N) arrays."""
    Tn, Nn = C.shape
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, Tn):
        Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
    bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
    Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
    dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(bad, 61)
    AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(C, np.nan); lo60 = np.full_like(C, np.nan)
    if Tn >= 60:
        with np.errstate(all="ignore"):
            hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
            lo60[59:] = np.nanmin(sw(Lf, 60, axis=0), axis=2)
    off60 = Cf / hi60 - 1
    with np.errstate(invalid="ignore", divide="ignore"):
        rp60 = (Cf - lo60) / (hi60 - lo60)
    nhist = np.cumsum(traded, 0)
    elig = main[:Nn] & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P = np.full_like(x, np.nan)
        for t in range(Tn):
            idx = np.where(el[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
        return P
    pr20, pamt, poff = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
    mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)   # cold62 signal at s
    cap_ok = np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0)
    FCAP = np.where(cap_ok, AMT_BS / (TURN / 100.0), np.nan)
    cap_pct = pct(np.log(np.where(cap_ok, FCAP, np.nan)), elig & cap_ok)
    P = np.cumprod(1 + Rc, axis=0)
    m = main[:Nn] & traded & ~bad & (np.arange(Tn)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(Tn)])
    lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma20                                            # gate known at s close
    valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
    w4pre = np.zeros_like(mask)                                   # W4 pre-selection at s (=entry-1)
    w4pre[1:] = LU[1:] & ~LU[:-1] & main[:Nn] & valid[1:] & ~ISST[1:] & (Cf[1:] >= 3) \
        & np.isfinite(rp60[1:]) & (rp60[1:] <= 0.5)
    open_lu = np.zeros_like(traded)
    open_lu[1:] = traded[1:] & np.isfinite(O[1:]) & (O[1:] >= Cf[:-1] * 1.095)
    return dict(traded=traded, Cf=Cf, R=R, Rc=Rc, dnS=dnS, elig=elig, mask=mask,
                cap_pct=cap_pct, P=P, mret=mret, lvl=lvl, above=above, LU=LU,
                w4pre=w4pre, open_lu=open_lu, rp60=rp60, pr20=pr20, pamt=pamt, poff=poff)

F = features(O0, C0, H0, L0, V0, ISST0, AMT0, TURN0)
traded, Cf, dnS, elig, mask, cap_pct, P, above = (F[k] for k in
    ("traded", "Cf", "dnS", "elig", "mask", "cap_pct", "P", "above"))
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} "
      f"cold_mask_stockdays_window={int(mask[S:E].sum())} gate_open_signal_days={int(above[S-1:E-1].sum())}/{E-S} "
      f"w4pre_stockdays_window={int(F['w4pre'][S-1:E-1].sum())} isST_stockdays_main_window={int((ISST0[S:E]&main).sum())}")

# ---- fin PIT grid: latest pubDate<=s (403 calibre) ----
fin = pd.read_parquet(FILES[3])
print(f"FIN shape={fin.shape} pub {fin.pubDate.min()}..{fin.pubDate.max()} stat {fin.statDate.min()}..{fin.statDate.max()}")
fin["code2"] = fin.code.str.replace(".", "", regex=False); cidx = {s: i for i, s in enumerate(syms)}
fin = fin[fin.code2.isin(cidx)].copy()
print(f"FIN codes_in_panel={fin.code2.nunique()} panel_no_fin={N-fin.code2.nunique()}")
def fin_grid(fin_df, field="netProfit", strict=False):
    g = fin_df.sort_values(["pubDate", "statDate"]).groupby(["code2", "pubDate"], as_index=False).tail(1)
    val = np.full((T, N), np.nan); known = np.zeros((T, N), bool); pub_eff = np.full((T, N), -1, dtype=int)
    for code, gg in g.groupby("code2"):
        j = cidx[code]
        pos = np.searchsorted(days, gg.pubDate.astype(str).str[:10].values,
                              side="right" if strict else "left")
        ev = np.full(T, np.nan); ep = np.full(T, -1, dtype=int)
        vv = pd.to_numeric(gg[field], errors="coerce").values
        for p, v in zip(pos, vv):
            if p < T and np.isfinite(v): ev[p] = v; ep[p] = p
        idx = np.where(np.isfinite(ev), np.arange(T), 0); np.maximum.accumulate(idx, out=idx)
        val[:, j] = ev[idx]; known[:, j] = np.isfinite(ev[idx]); pub_eff[:, j] = ep[idx]
    return val, known, pub_eff
NP, KN, NP_PUB = fin_grid(fin); NP_strict, _, _ = fin_grid(fin, strict=True)
fin_keep = ~(KN & (NP < 0))

# ---- candidate lists by entry day e (decision at s=e-1 close) ----
def cold_cands(extra=None):
    out = {}
    for e in range(S, E):
        s = e - 1
        if not above[s]: continue
        m = mask[s] if extra is None else (mask[s] & extra[s])
        idx = np.where(m & traded[e] & np.isfinite(O0[e]) & (O0[e] > 0) & ~F["open_lu"][e])[0]
        if len(idx): out[e] = idx.astype(int)
    return out
def w4_cands():
    out = {}
    for e in range(S, E):
        s = e - 1
        idx = np.where(F["w4pre"][s])[0]
        if len(idx):
            op = O0[e, idx] / Cf[s, idx]
            keep = idx[np.isfinite(op) & (op >= 0.96) & (op <= 0.97)]
            if len(keep): out[e] = keep.astype(int)
    return out
def rand_cands():
    out = {}
    for e in range(S, E):
        s = e - 1
        if not above[s]: continue
        idx = np.where(elig[s] & traded[e] & np.isfinite(O0[e]) & (O0[e] > 0) & ~F["open_lu"][e])[0]
        if len(idx): out[e] = idx.astype(int)
    return out
CANDS = {  # name: (cand_by_entry, hold_days, slots)
    "W4_h1": (w4_cands(), 1, 1),
    "W4_h2": (w4_cands(), 2, 1),
    "cold62": (cold_cands(), 10, 8),
    "cold62_finNP": (cold_cands(fin_keep), 10, 8),
    "cold62_Q1": (cold_cands(cap_pct <= 0.2), 10, 8),
    "RAND_elig": (rand_cands(), 10, 8),
}
for k, (c, h, K) in CANDS.items():
    print(f"CAND {k} hold={h} slots={K} entry_days={len(c)} cand_days={sum(len(v) for v in c.values())}")

def exit_ret(e, i, hold):
    """Buy e open, sell close at e+hold, defer past suspended/sealed-limit-down.
    Return via adjusted P ratio anchored to entry open (405 calibre)."""
    x = e + hold
    while x < E and not (traded[x, i] and not dnS[x, i]):
        x += 1
    if x > E or not np.isfinite(O0[e, i]) or O0[e, i] <= 0: return None
    r = P[x, i] / P[e, i] * (Cf[e, i] / O0[e, i]) - 1
    return x, float(r)
EVENTS = {}
for name, (c, h, K) in CANDS.items():
    if name == "RAND_elig": continue
    rows = []
    for e in sorted(c):
        for i in c[e]:
            z = exit_ret(e, int(i), h)
            if z: rows.append((e, int(i), z[0], z[1]))
    EVENTS[name] = rows
    r = np.array([z[3] for z in rows])
    print(f"EVENT {name} n={len(r)} mean_gross={r.mean():+.4f} mean_net05={r.mean()-0.005:+.4f} "
          f"median={np.median(r):+.4f} win={np.mean(r>0):.3f} "
          f"t_net05={(r.mean()-0.005)/(r.std(ddof=1)/math.sqrt(len(r))):+.2f} sd={r.std(ddof=1):.4f}")

COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
def sim(name, start=S, end=E, nsim=30, seed0=0):
    c, hold, K = CANDS[name]
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim)
    curves = np.zeros((nsim, end - start + 1, 3))
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k)
        cap = np.full((K, 3), 1.0 / K); hold_i = [-1] * K; ent = [0] * K; exd = [0] * K; ratio = [1.0] * K
        eq = np.zeros((end - start + 1, 3))
        for t in range(start, end + 1):
            free_before = [j for j in range(K) if hold_i[j] < 0]
            for j in range(K):
                i = hold_i[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i] / P[ent[j], i] * ratio[j] - 1
                    cap[j] *= (1 + r - COSTS); hold_i[j] = -1; ntr[k] += 1
            if t < end and t in c:
                free = free_before
                if free:
                    held = {h for h in hold_i if h >= 0}
                    cl = [int(i) for i in c[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold_i[j] = i; ent[j] = t; exd[j] = t + hold; ratio[j] = Cf[t, i] / O0[t, i]
            vv = cap.copy()
            for j in range(K):
                if hold_i[j] >= 0:
                    vv[j] = cap[j] * P[t, hold_i[j]] / P[ent[j], hold_i[j]] * ratio[j]
            eq[t - start] = vv.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0)
        curves[k] = eq
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=curves, start=start, end=end)
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def weekly_lr(curves1d_mean, start, end):
    dd = days[start:end + 1]
    lr = np.diff(np.log(np.maximum(curves1d_mean, 1e-12)))
    out = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]; out[key] = out.get(key, 0) + lr[i]
    return np.array([out[k] for k in sorted(out)])
ew_lvl = F["lvl"][S:E + 1] / F["lvl"][S]
ew_wk = weekly_lr(ew_lvl, S, E)
print(f"BENCH_EW terminal={ew_lvl[-1]:.4f} mdd={(ew_lvl/np.maximum.accumulate(ew_lvl)-1).min():.4f} weeks={len(ew_wk)}")
def arm_report(name, o):
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} " +
          " ".join(f"fin{CLAB[i]} {q3(o['fin'][:,i])}" for i in range(3)) +
          f" MDDmed05={np.median(o['mdd'][:,1]):.4f} MDDp10_05={np.percentile(o['mdd'][:,1],10):.4f}")
    wk = weekly_lr(o["curves"][:, :, 1].mean(0), o["start"], o["end"])
    if len(wk) == len(ew_wk):
        diff = wk - ew_wk
        tt = diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff)))
        print(f"WEEKLY_T {name} vsEW weeks={len(wk)} mean_diff={diff.mean():+.5f} t={tt:+.2f} "
              f"p={2*stats.t.sf(abs(tt),len(diff)-1):.4f}")
    return wk
def period_bounds(ys):
    a = min(i for i in range(S, E) if yrs[i] in ys); b = max(i for i in range(S, E + 1) if yrs[i] in ys)
    return a, b

# ===== 416: lookahead self-check of all retained candidates =====
print("MANIFEST416 trials: 5 frozen candidates (W4_h1,W4_h2,cold62,cold62_finNP,cold62_Q1)+1 random control; "
      "tests=truncation x3 cuts + future-perturbation x3 cuts + fin-perturbation + lag sensitivities; no parameter search")
ARMS = ["W4_h1", "W4_h2", "cold62", "cold62_finNP", "cold62_Q1"]
for name in ARMS + ["RAND_elig"]:
    arm_report(name, sim(name, seed0=416000))
for lab, ys in [("2021-23", [2021, 2022, 2023]), ("2024-26", [2024, 2025, 2026])] + \
               [(str(y), [y]) for y in range(2021, 2027)]:
    a, b = period_bounds(ys)
    for name in ARMS:
        o = sim(name, start=a, end=b, seed0=416100 + ys[0])
        print(f"PERIOD_ARM {name} {lab} ntr_med={np.median(o['ntr']):.0f} fin05 {q3(o['fin'][:,1])} "
              f"MDDmed05={np.median(o['mdd'][:,1]):.4f}")
print("ROLLING_FIXED_PARAM no refit; per-year PERIOD_ARM above are rolling segments (pseudo-OOS)")

print("AUDIT_TABLE candidate | signal fields (all at s=entry-1 unless noted) | earliest decision | execution-only fields")
print("AUDIT W4_h1/h2 | LU[s](R[s]>=9.5%), ~LU[s-1], main, valid[s], ~isST[s], Cf[s]>=3, rp60[s]<=0.5 (H/L s-59..s) | s close | open band O[e]/Cf[s] in [0.96,0.97] at e auction (known pre-buy, NOT t-1), exit defer dnS/traded at exit")
print("AUDIT cold62 | elig[s](main,traded,nhist>=120,Cf[s]>=3,~isST[s],bad60 s-60..s), pr20/pamt/poff cross-section at s (r20 s-20..s, amt20 s-19..s, off60 hi s-59..s), gate above[s] (EW lvl/MA20 to s) | s close | fill traded[e],O[e]>0,~open_lu[e]; exit defer")
print("AUDIT cold62_finNP | cold62 + latest netProfit with pubDate<=s (effective first trading day>=pubDate) | s close | same; pubDate==s intraday timing UNVERIFIED")
print("AUDIT cold62_Q1 | cold62 + cap_pct[s]<=0.2, cap proxy amt_bs[s]/(turn[s]/100) same-day s fields, cross-section at s | s close | same; official float cap UNVERIFIED (proxy)")
print("AUDIT legacy62_NOT_RETAINED | gate above[e]+elig[e] with buy e close = same-day misalignment (348), excluded from retained set; quantified below")

def sig_sets(Fx, NPx=None):
    """Signal-day sets (s index) per candidate from a feature dict."""
    out = {}
    out["W4_pre"] = Fx["w4pre"]
    base = Fx["mask"] & Fx["above"][:, None]
    out["cold62"] = base
    out["cold62_Q1"] = base & (Fx["cap_pct"] <= 0.2)
    if NPx is not None:
        out["cold62_finNP"] = base & NPx
    return out
FULL_SETS = sig_sets(F, fin_keep)
CUTS = []
for cd in ("2021-12-31", "2023-12-29", "2025-12-31"):
    CUTS.append(max(i for i, x in enumerate(days) if x <= cd))
for cut in CUTS:
    # --- truncation: recompute on rows <=cut only ---
    Ft = features(O0[:cut+1], C0[:cut+1], H0[:cut+1], L0[:cut+1], V0[:cut+1],
                  ISST0[:cut+1], AMT0[:cut+1], TURN0[:cut+1])
    st = sig_sets(Ft)
    for k in ("W4_pre", "cold62", "cold62_Q1"):
        diff = int((st[k] != FULL_SETS[k][:cut+1]).sum())
        print(f"TRUNCATION cut={days[cut]} set={k} signal_stockdays_full={int(FULL_SETS[k][:cut+1].sum())} "
              f"diff_cells={diff} verdict={'PASS' if diff==0 else 'FAIL'}")
    print(f"TRUNCATION cut={days[cut]} gate_above diff_days={int((Ft['above']!=above[:cut+1]).sum())} "
          f"cap_pct_le02 diff_cells={int(((Ft['cap_pct']<=0.2)!=(cap_pct[:cut+1]<=0.2)).sum())}")
    # --- future perturbation: scramble every field after cut, signals <=cut must not move ---
    rng = np.random.default_rng(416000 + cut)
    Op, Cp, Hp, Lp, Vp = [a.copy() for a in (O0, C0, H0, L0, V0)]
    ISSTp, AMTp, TURNp = ISST0.copy(), AMT0.copy(), TURN0.copy()
    fut = slice(cut + 1, T)
    scale = np.exp(rng.normal(0, 0.5, size=(T - cut - 1, N)))
    for a in (Op, Cp, Hp, Lp):
        a[fut] = a[fut] * scale
    Vp[fut] = Vp[fut] * np.exp(rng.normal(0, 1, size=(T - cut - 1, N)))
    ISSTp[fut] = rng.random((T - cut - 1, N)) < 0.5
    AMTp[fut] = AMTp[fut] * np.exp(rng.normal(0, 1, size=(T - cut - 1, N)))
    TURNp[fut] = np.abs(TURNp[fut] * np.exp(rng.normal(0, 1, size=(T - cut - 1, N)))) + 0.01
    Fp = features(Op, Cp, Hp, Lp, Vp, ISSTp, AMTp, TURNp)
    sp = sig_sets(Fp)
    for k in ("W4_pre", "cold62", "cold62_Q1"):
        diff = int((sp[k][:cut+1] != FULL_SETS[k][:cut+1]).sum())
        print(f"PERTURB_FUTURE cut={days[cut]} set={k} diff_cells_le_cut={diff} "
              f"verdict={'PASS' if diff==0 else 'FAIL'}")
    # fin perturbation: flip sign of netProfit for pubDate>cut date
    finp = fin.copy()
    mfuture = finp.pubDate.astype(str).str[:10] > days[cut]
    finp.loc[mfuture, "netProfit"] = (-pd.to_numeric(finp.loc[mfuture, "netProfit"], errors="coerce")).astype(str)
    NPp, KNp, _ = fin_grid(finp)
    keep_p = ~(KNp & (NPp < 0))
    diff = int(((mask & above[:, None] & keep_p)[:cut+1] != FULL_SETS["cold62_finNP"][:cut+1]).sum())
    print(f"PERTURB_FIN cut={days[cut]} future_records_flipped={int(mfuture.sum())} "
          f"cold62_finNP diff_cells_le_cut={diff} verdict={'PASS' if diff==0 else 'FAIL'}")

# --- timing sensitivities / known-risk quantification ---
# fin: candidates whose effective pub day == signal day s (intraday timing risk), strict lag diff
fin_cand_cells = 0; fin_same_day = 0; fin_strict_diff = 0
for e, idx in CANDS["cold62"][0].items():
    s = e - 1
    fin_cand_cells += len(idx)
    fin_same_day += int((NP_PUB[s, idx] == s).sum())
    keep_strict = ~(KN & (NP_strict < 0))
    fin_strict_diff += int((fin_keep[s, idx] != keep_strict[s, idx]).sum())
print(f"FIN_TIMING cold62_cand_days={fin_cand_cells} latest_pub_effective_eq_signal_day={fin_same_day} "
      f"({fin_same_day/max(fin_cand_cells,1):.4f}) strict_lag_keep_diff_cells={fin_strict_diff}")
# isST lag: signal if isST known only at s-1
# simpler: count cold candidates that are isST[s] (should be 0) and would-be candidates blocked only by isST[s] but not isST[s-1]
print(f"ISST_TIMING cold62_cand_isST_at_s={sum(int(ISST0[e-1,idx].sum()) for e,idx in CANDS['cold62'][0].items())} "
      f"w4_cand_isST_at_s={sum(int(ISST0[e-1,idx].sum()) for e,idx in CANDS['W4_h1'][0].items())} "
      f"note=isST effective-date announcement timing UNVERIFIED in panel")
# gate lag / legacy misalignment size
cold_sig = mask & above[:, None]
cold_sig_gatelag = mask.copy(); cold_sig_gatelag[1:] = mask[1:] & above[:-1, None]; cold_sig_gatelag[0] = False
legacy_sig = np.zeros_like(mask); legacy_sig[:-1] = mask[:-1] & above[1:, None]  # signal s, gate at e=s+1 (348)
win = slice(S - 1, E - 1)
print(f"GATE_TIMING cold_signal_stockdays_window clean_above_s={int(cold_sig[win].sum())} "
      f"gate_lag1={int(cold_sig_gatelag[win].sum())} legacy_above_e={int(legacy_sig[win].sum())} "
      f"legacy_only_cells={int((legacy_sig[win]&~cold_sig[win]).sum())} clean_only_cells={int((cold_sig[win]&~legacy_sig[win]).sum())}")
# entry-day fields are execution, quantify W4 band selectivity + cold fill exclusion
w4pre_days = sum(int(F["w4pre"][e-1].sum()) for e in range(S, E))
w4band = sum(len(v) for v in CANDS["W4_h1"][0].values())
cold_prefill = sum(int((mask[e-1] & above[e-1]).sum()) for e in range(S, E) if above[e-1])
cold_fill = sum(len(v) for v in CANDS["cold62"][0].values())
print(f"EXECUTION_FIELDS W4 preband_stockdays={w4pre_days} after_open_band={w4band} band_pass_rate={w4band/max(w4pre_days,1):.4f} "
      f"cold62 prefill={cold_prefill} after_fill_excl={cold_fill} fill_excl={cold_prefill-cold_fill}")
print("UNVERIFIED adjustment-factor construction (Cf levels use future corporate actions; ratios mostly invariant, "
      "price>=3/rp60 levels not fully; see 387) ; panel universe membership (delisted kept, listing handled by nhist>=120) ; "
      "isST/pubDate intraday effective timing ; open-auction fill/slippage ; cap proxy vs official float cap")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE perturbation/truncation prove code uses no rows >s for signal sets; they cannot prove vendor fields "
      "(isST, pubDate, adjusted prices) were knowable at s close in real time. Paper only.")
