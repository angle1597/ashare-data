#!/usr/bin/env python3
"""HELPER_TODO #80 Chip profit-ratio extremes: PR<5% vs PR>95% subsequent performance.

Local cyq cache check (2026-12-11): ~/workspace/ashare-data/research/data/cache_cyq5.npz
exists with PR/CONC/PEAK (1500x3223) but embeds NO days/syms axes and its universe
(3223) != v2 panel (3446); alignment unverified -> NOT used. Profit ratio is
self-estimated here; estimate != vendor CYQ (see limitations in report).

Pre-declared estimator (fixed before running):
 PR_t = sum_{a=0}^{119} 0.99^a * V_{t-a} * 1[typical_{t-a} < Close_t]
        / sum_{a=0}^{119} 0.99^a * V_{t-a},
 typical=(H+L+C)/3 (coarse-adjusted panel prices), V=volume (shares/lots as in panel;
 only within-stock relative weights matter). Chips traded on day t-a are assumed held
 at that day's typical price; exponential decay 0.99/day (half-life ~69d) proxies chip
 turnover/survival. Untraded old chips are NOT modelled (no float-share series in v2
 panel) -- this is a traded-volume-weighted cost CDF, not true CYQ.
 Sensitivity (pre-declared): window 60 / 250 (same decay); window120 no decay;
 window120 decay 0.98. Threshold variants: <2%/<10% and >98%/>90%.
Mechanism: PR<5% = almost all recent buyers underwater: capitulation/oversold rebound
 (money from bargain hunters / short covering) vs falling-knife (fundamental
 deterioration, trapped holders sell into rallies). PR>95% = almost all holders in
 profit: no overhead supply, momentum/chip-lockup continuation (money from chasers)
 vs profit-taking distribution at highs. Failure regimes: bear tape (low PR keeps
 falling), blow-off tops (high PR reverses), persistent states (signal repeats daily,
 overlapping trades, cost drag).
Arms: LOW5 PR<0.05, HIGH95 PR>0.95, MID 0.45<=PR<=0.55 (middle control); PR bins
 5-20/20-45/55-80/80-95 (event h10 monotonicity); first-crossing variants LOW5X/
 HIGH95X (PR crosses threshold today, was not beyond it yesterday); cold cross
 LOW5_COLD/HIGH95_COLD (cold = amt20 in bottom 30% cross-section of elig that day;
 own definition, equivalence to prior cold pool unverified).
Universe (signal day t): main board, traded, real PIT non-ST, close>=3, no |ret|>25%
 in prior 61d, amt20>0, traded>=50 of last 60d and >=100 of last 120d (estimator
 window support), history>=120d. Entry T+1 open; unfillable if untraded/one-word
 limit-up at entry. Exit close H trading days after entry (H=5/10/20, primary 10);
 limit-down-close/untraded exit defers day by day (max20, forced at window end in
 portfolio layer). Costs roundtrip 0.25/0.5/1%. Signals 2021-01-04..2026-11-30.
Portfolio: 8 slots equal capital, random fill, 30 seeds, no duplicate holding.
Controls: main-board equal-weight; matched random (same entry dates/counts, random
 elig non-signal, same slot engine). Data cache_full5_v2 + bs_aligned_v2 1500x3446.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
print("CYQ-CACHE: cache_cyq5.npz PR/CONC/PEAK 1500x3223, no days/syms axes, universe!=3446 -> alignment unverified, NOT used; PR self-estimated")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
code6 = [s[-6:] for s in syms]
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
oneword_lu = traded & (R >= 0.095) & (np.nan_to_num(O) >= Hf*0.999) & (Lf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
nhist = np.cumsum(traded, 0); tr60 = rsum(traded.astype(float), 60); tr120 = rsum(traded.astype(float), 120)
elig = (main & traded & (Cf >= 3) & (~ISST) & (bad60 == 0) & (amt20 > 0)
        & (tr60 >= 50) & (tr120 >= 100) & (nhist >= 120))
P = np.cumprod(1+Rc, axis=0)
Popen = np.full_like(P, np.nan)
Popen[1:] = P[:-1] * (np.where(np.isfinite(O[1:]), O[1:], Cf[1:]) / Cf[:-1]); Popen[0] = P[0]
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW signals {days[s]}..{days[e]} ({e-s+1} trading days) elig_cells={int(elig[s:e+1].sum())} elig_per_day={elig[s:e+1].sum()/(e-s+1):.1f}")

# ---------- profit-ratio estimator ----------
TYP = (Hf + Lf + Cf)/3.0
VOL = np.where(traded, np.nan_to_num(V), 0.0)
def profit_ratio(win, decay):
    num = np.zeros((T, N)); den = np.zeros((T, N))
    for a in range(win):
        w = (decay**a) * VOL
        if a == 0:
            num += w * (TYP < Cf); den += w
        else:
            num[a:] += w[:-a] * (TYP[:-a] < Cf[a:]); den[a:] += w[:-a]
    with np.errstate(invalid="ignore", divide="ignore"):
        pr = np.where(den > 0, num/np.maximum(den, 1e-12), np.nan)
    return pr
PR = profit_ratio(120, 0.99)
pr_elig = PR[s:e+1][elig[s:e+1]]
print(f"PR-DIST elig: q01={np.nanquantile(pr_elig,.01):.4f} q05={np.nanquantile(pr_elig,.05):.4f} "
      f"q25={np.nanquantile(pr_elig,.25):.4f} med={np.nanmedian(pr_elig):.4f} q75={np.nanquantile(pr_elig,.75):.4f} "
      f"q95={np.nanquantile(pr_elig,.95):.4f} q99={np.nanquantile(pr_elig,.99):.4f} "
      f"share<5%={(pr_elig<0.05).mean():.4f} share>95%={(pr_elig>0.95).mean():.4f} "
      f"share45-55={((pr_elig>=0.45)&(pr_elig<=0.55)).mean():.4f}")

# cold: amt20 bottom 30% cross-section among elig
cold = np.zeros_like(elig)
for t in range(T):
    idx = np.where(elig[t])[0]
    if len(idx) < 10: continue
    thr = np.quantile(amt20[t, idx], 0.30)
    cold[t, idx] = amt20[t, idx] <= thr

def sig_from(pr, lo=None, hi=None):
    g = elig & np.isfinite(pr)
    if lo is not None: g &= pr < lo
    if hi is not None: g &= pr > hi
    return g
SIGNALS = {
    "LOW5": sig_from(PR, lo=0.05), "HIGH95": sig_from(PR, hi=0.95),
    "MID": elig & (PR >= 0.45) & (PR <= 0.55),
    "LOW2": sig_from(PR, lo=0.02), "LOW10": sig_from(PR, lo=0.10),
    "HIGH98": sig_from(PR, hi=0.98), "HIGH90": sig_from(PR, hi=0.90),
    "BIN5_20": elig & (PR >= 0.05) & (PR < 0.20), "BIN20_45": elig & (PR >= 0.20) & (PR < 0.45),
    "BIN55_80": elig & (PR > 0.55) & (PR <= 0.80), "BIN80_95": elig & (PR > 0.80) & (PR <= 0.95),
    "LOW5_COLD": sig_from(PR, lo=0.05) & cold, "HIGH95_COLD": sig_from(PR, hi=0.95) & cold,
}
for tag, base, cmp_ in (("LOW5X", PR < 0.05, PR >= 0.05), ("HIGH95X", PR > 0.95, PR <= 0.95)):
    g = np.zeros_like(elig); g[1:] = elig[1:] & base[1:] & cmp_[:-1]; SIGNALS[tag] = g
EST_VARIANTS = {"W60": (60, 0.99), "W250": (250, 0.99), "NODECAY": (120, 1.0), "D98": (120, 0.98)}
for tag, (win, dec) in EST_VARIANTS.items():
    pr = profit_ratio(win, dec)
    SIGNALS[f"LOW5_{tag}"] = sig_from(pr, lo=0.05)
    SIGNALS[f"HIGH95_{tag}"] = sig_from(pr, hi=0.95)
    pe = pr[s:e+1][elig[s:e+1]]
    print(f"PR-DIST {tag}: share<5%={(pe<0.05).mean():.4f} share>95%={(pe>0.95).mean():.4f} med={np.nanmedian(pe):.4f}")
for tag, sg in SIGNALS.items():
    idx = np.argwhere(sg[s:e+1])
    print(f"FUNNEL {tag}: signal_cells={len(idx)} per_day={len(idx)/(e-s+1):.2f} "
          f"first={days[s+idx[:,0].min()] if len(idx) else None} last={days[s+idx[:,0].max()] if len(idx) else None} "
          f"uniq_stocks={len(np.unique(idx[:,1])) if len(idx) else 0}")
print(f"PERSISTENCE approx mean run days: LOW5 cells/first-cross={SIGNALS['LOW5'][s:e+1].sum()/max(SIGNALS['LOW5X'][s:e+1].sum(),1):.2f} "
      f"HIGH95={SIGNALS['HIGH95'][s:e+1].sum()/max(SIGNALS['HIGH95X'][s:e+1].sum(),1):.2f}")

# ---------- event layer (vectorised) ----------
def events(sig, Hd):
    ts, js = np.where(sig[s:e+1]); ts = ts + s
    en = ts + 1
    keep = en <= T-1
    dropped = dict(no_entry=int((~keep).sum()), oneword=0, exit_beyond=0)
    ts, js, en = ts[keep], js[keep], en[keep]
    ok = traded[en, js]; dropped["no_entry"] += int((~ok).sum())
    ts, js, en = ts[ok], js[ok], en[ok]
    ok = ~oneword_lu[en, js]; dropped["oneword"] = int((~ok).sum())
    ts, js, en = ts[ok], js[ok], en[ok]
    ex = en + Hd
    ok = ex <= T-1; dropped["exit_beyond"] = int((~ok).sum())
    ts, js, en, ex = ts[ok], js[ok], en[ok], ex[ok]
    defer = np.zeros(len(ts), dtype=int)
    for _ in range(20):
        badex = (ex < T-1) & (dnS[ex, js] | ~traded[ex, js])
        if not badex.any(): break
        ex = np.where(badex, ex+1, ex); defer = defer + badex
    gross = P[ex, js]/Popen[en, js] - 1
    bench = lvl[ex]/lvl[en-1] - 1
    df = pd.DataFrame(dict(sig_day=[days[t] for t in ts], entry_day=[days[t] for t in en],
                           exit_day=[days[t] for t in ex], code=[code6[j] for j in js],
                           t=ts, en=en, ex=ex, j=js, gross=gross, bench=bench, defer=defer,
                           pr=PR[ts, js],
                           entry_px=np.where(np.isfinite(O[en, js]), O[en, js], Cf[en, js])))
    return df, dropped

def wk_t(df, col):
    if not len(df): return dict(n_weeks=0, mean=None, t=None, p=None)
    wk = df.groupby(df.entry_day.map(lambda x: dt.date.fromisoformat(x).isocalendar()[:2]))[col].mean()
    if len(wk) < 3 or wk.std(ddof=1) == 0: return dict(n_weeks=len(wk), mean=round(float(wk.mean()),5), t=None, p=None)
    tt, pp = stats.ttest_1samp(wk, 0)
    return dict(n_weeks=len(wk), mean=round(float(wk.mean()),5), t=round(float(tt),3), p=round(float(pp),4))

def ev_stats(df):
    if not len(df): return dict(n=0)
    df = df.copy(); df["yr"] = df.entry_day.str[:4].astype(int)
    out = dict(n=len(df), uniq_stocks=int(df.code.nunique()),
               gross_mean=round(float(df.gross.mean()),5), gross_med=round(float(df.gross.median()),5),
               net025_mean=round(float((df.gross-0.0025).mean()),5),
               net05_mean=round(float((df.gross-0.005).mean()),5),
               net10_mean=round(float((df.gross-0.01).mean()),5),
               win05=round(float(((df.gross-0.005) > 0).mean()),4),
               bench_mean=round(float(df.bench.mean()),5),
               excess05_mean=round(float((df.gross-0.005-df.bench).mean()),5),
               defer_share=round(float((df.defer > 0).mean()),4),
               wk_net05=wk_t(df.assign(v=df.gross-0.005), "v"),
               wk_excess05=wk_t(df.assign(v=df.gross-0.005-df.bench), "v"))
    for lab, sel in (("seg21_23", df.yr <= 2023), ("seg24_26", df.yr >= 2024)):
        sub = df[sel]
        out[lab] = dict(n=len(sub), net05_mean=round(float((sub.gross-0.005).mean()),5) if len(sub) else None,
                        wk=wk_t(sub.assign(v=sub.gross-0.005), "v") if len(sub) else None)
    out["yearly"] = {int(y): dict(n=len(g), net05_mean=round(float((g.gross-0.005).mean()),5))
                     for y, g in df.groupby("yr")}
    k = int(np.floor(0.05*len(df)))
    tr = df.nsmallest(len(df)-k, "gross") if k else df
    out["trim_best5_net05_mean"] = round(float((tr.gross-0.005).mean()),5)
    out["breakeven_cost_mean"] = round(float(df.gross.mean()),5)
    return out

RES = {"event": {}, "portfolio": {}}
summary_rows = []; main_trades = {}
EVENT_PLAN = [(t, h) for t in ("LOW5","HIGH95","MID") for h in (5,10,20)] + \
             [(t, 10) for t in SIGNALS if t not in ("LOW5","HIGH95","MID")]
for tag, Hd in EVENT_PLAN:
    df, dropped = events(SIGNALS[tag], Hd)
    st = ev_stats(df); st["dropped"] = dropped
    RES["event"][f"{tag}_h{Hd}"] = st
    print(f"EVENT {tag} h{Hd}: {st}", flush=True)
    summary_rows.append(dict(arm=tag, hold=Hd, n=st.get("n"), gross_mean=st.get("gross_mean"),
                             net05_mean=st.get("net05_mean"), win05=st.get("win05"),
                             wk_t=(st.get("wk_net05") or {}).get("t"),
                             wk_excess_t=(st.get("wk_excess05") or {}).get("t"),
                             seg21_23=(st.get("seg21_23") or {}).get("net05_mean"),
                             seg24_26=(st.get("seg24_26") or {}).get("net05_mean")))
    if Hd == 10 and tag in ("LOW5","HIGH95"):
        main_trades[tag] = df
        slim = df[["sig_day","entry_day","exit_day","code","gross","bench","defer","pr","entry_px"]].copy()
        for c in ("gross","bench","pr","entry_px"): slim[c] = slim[c].round(4)
        slim.to_csv(f"{OUT}/trades_{tag}_h10.csv.gz", index=False, compression="gzip")

rng = np.random.default_rng(80)
for tag in ("LOW5","HIGH95"):
    df = main_trades[tag]; means = []; sig = SIGNALS[tag]
    by_day = df.groupby("en").size()
    for rep in range(20):
        vals = []
        for en, cnt in by_day.items():
            pool = np.where(elig[en-1] & ~sig[en-1] & traded[en] & ~oneword_lu[en])[0]
            if not len(pool): continue
            pick = rng.choice(pool, min(cnt, len(pool)), replace=False)
            ex = min(en+10, T-1)
            vals.extend((P[ex, pick]/Popen[en, pick]-1-0.005).tolist())
        means.append(float(np.mean(vals)))
    rec = dict(reps=20, rand_net05_mean=round(float(np.mean(means)),5),
               rand_net05_sd=round(float(np.std(means)),5),
               signal_net05_mean=round(float((df.gross-0.005).mean()),5),
               diff=round(float((df.gross-0.005).mean()-np.mean(means)),5))
    RES["event"][f"{tag}_h10_random_control"] = rec
    print(f"RANDOM-EVENT {tag} h10: {rec}")

lvl_ma20 = pd.Series(lvl).rolling(20).mean().values
for tag in ("LOW5","HIGH95"):
    df = main_trades[tag].copy(); df["net05"] = df.gross-0.005
    df["regime"] = np.where(lvl[df.t.values] > lvl_ma20[df.t.values], "bench_above_ma20", "bench_below_ma20")
    reg = {k: dict(n=len(g), net05_mean=round(float(g.net05.mean()),5)) for k, g in df.groupby("regime")}
    RES["event"][f"{tag}_h10_regime"] = reg
    print(f"REGIME {tag} h10: {reg}")
    for lab, sub in (("best10", df.nlargest(10, "gross")), ("worst10", df.nsmallest(10, "gross"))):
        recs = [dict(entry=r.entry_day, exit=r.exit_day, code=r.code, gross=round(float(r.gross),4),
                     pr=round(float(r.pr),4), defer=int(r.defer)) for r in sub.itertuples()]
        RES["event"][f"{tag}_h10_{lab}"] = recs
        print(f"{lab.upper()} {tag} h10: {recs}")

# ---------- portfolio layer (8 slots, 30 seeds) ----------
def cand_lists(sig, start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = {}
    for t in range(s0, e0):
        en = t+1
        idx = np.where(sig[t] & traded[en] & ~oneword_lu[en])[0]
        if len(idx): cands[en] = idx
    return s0, e0, cands
def run_port(cands, s0, e0, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, K=8, curve=False):
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves, expos = [], []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); exd_daily = np.zeros(e0-s0+1); n_t = 0
        for t in range(s0, e0+1):
            for jj in range(K):
                i = hold[jj]
                if i >= 0 and t >= exd[jj] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/Popen[ent[jj], i]-1
                    cap[jj] *= (1 + r - np.array(costs)); hold[jj] = -1; n_t += 1
            if t in cands and t < e0:
                free = [jj for jj in range(K) if hold[jj] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, min(len(free), len(cl)), replace=False))
                        for jj, i in zip(free, pick):
                            hold[jj] = i; ent[jj] = t; exd[jj] = t+Hd
            v = cap.copy()
            for jj in range(K):
                if hold[jj] >= 0: v[jj] = cap[jj]*(P[t, hold[jj]]/Popen[ent[jj], hold[jj]])
            eq[t-s0] = v.sum(0); exd_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = n_t
        if curve: curves.append(eq); expos.append(exd_daily)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expos)
    return out
def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4),
                mdd_med=round(float(np.median(o["mdd"][:, ci])),4), ntr_med=int(np.median(o["ntr"])))
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),4); prev = v
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), by_year=by)
def weekly_series(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(np.maximum(vals, 1e-9))); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, other=None, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    tt, pp = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),5), t=round(float(tt),3), p=round(float(pp),4))
def yearly_curve(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0 = max(idx[0]-1, 0)
        yr[y] = round(float(cur[idx[-1]]/cur[i0]-1) if y > 2021 else float(cur[idx[-1]]-1), 4)
    return yr

print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
RES["bench"] = bench_stats(); RES["bench_21_23"] = bench_stats(end="2023-12-29"); RES["bench_24_26"] = bench_stats(start="2024-01-02")

PORT_PLAN = [(t, h) for t in ("LOW5","HIGH95") for h in (5,10,20)] + \
            [(t, 10) for t in ("MID","LOW2","LOW10","HIGH98","HIGH90","LOW5X","HIGH95X",
                               "LOW5_COLD","HIGH95_COLD")] + \
            [(f"{a}_{v}", 10) for v in EST_VARIANTS for a in ("LOW5","HIGH95")]
for tag, Hd in PORT_PLAN:
    sig = SIGNALS[tag]
    s0, e0, cands = cand_lists(sig)
    o = run_port(cands, s0, e0, Hd=Hd, curve=True)
    key = f"{tag}_h{Hd}"
    rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
    rec["expo_mean"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    rec["cand_days"] = len(cands); rec["cand_total"] = int(sum(len(v) for v in cands.values()))
    if Hd == 10 and tag in ("LOW5","HIGH95","MID"):
        rec["yearly_05"] = yearly_curve(o)
        rec["weekly_t_vs_bench"] = weekly_ttest(o)
        for lab, a, b in (("seg21_23","2021-01-04","2023-12-29"), ("seg24_26","2024-01-02","2026-11-30")):
            ss, ee, cc = cand_lists(sig, a, b)
            rec[lab] = summ(run_port(cc, ss, ee, Hd=10), 1)
        if tag in ("LOW5","HIGH95"):
            rngc = np.random.default_rng(1234); rcands = {}
            for en, idx in cands.items():
                pool = np.where(elig[en-1] & ~sig[en-1] & traded[en] & ~oneword_lu[en])[0]
                if len(pool): rcands[en] = rngc.choice(pool, min(len(idx), len(pool)), replace=False)
            ro = run_port(rcands, s0, e0, Hd=10, curve=True)
            rec["random_control_cost05"] = summ(ro, 1)
            rec["weekly_t_vs_random"] = weekly_ttest(o, other=ro)
            grid = tuple(round(0.001*i,4) for i in range(0,31))
            og = run_port(cands, s0, e0, Hd=10, costs=grid)
            vals = np.array([np.median(og["fin"][:,ci]) for ci in range(len(grid))])
            be = None
            for i in range(len(grid)-1):
                if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
                    be = round(float(grid[i]+(1-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4); break
            rec["breakeven_cost_port_med1"] = be
            cur = np.median(o["curves"][:, :, 1], axis=0); dd = np.array(days[s0:e0+1])
            months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
            for mo in months:
                idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(max(cur[idx[-1]],1e-9)/prev)); prev = cur[idx[-1]]
            top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
            rec["concentration"] = dict(total_log=round(tot,4), top3=[(a, round(b,4)) for a,b in top3],
                share=(round(sum(b for _,b in top3)/tot,4) if tot > 0 else None),
                terminal_wo_top3=round(float(np.exp(tot-sum(b for _,b in top3))),4),
                pos_months=f"{sum(1 for v in lm.values() if v>0)}/{len(months)}",
                worst_month=(min(lm.items(), key=lambda kv: kv[1])[0], round(min(lm.values()),4)))
            rec["rolling_years"] = {}
            for y in (2024,2025,2026):
                ss, ee, cc = cand_lists(sig, f"{y}-01-01", f"{y}-12-31" if y < 2026 else "2026-11-30")
                rec["rolling_years"][y] = summ(run_port(cc, ss, ee, Hd=10), 1)
    RES["portfolio"][key] = rec
    print(f"PORT {key}: {rec}", flush=True)

print("TRIALS: primary 3 arms x hold5/10/20 event (9 cells); variants event h10: 4 threshold + 4 PR bins "
      "+ 2 first-cross + 2 cold-cross + 8 estimator-variant arms (20 cells); trim-best5% on all event cells; "
      "portfolio 23 arms (LOW5/HIGH95 x h5/10/20 + 17 x h10) x 3 costs same sims, 30 seeds; "
      "segments/years/regime/breakeven/concentration are re-slices. No parameter search beyond pre-declared variants.")
RES["trials"] = "event 29 cells (3 primary x3 holds + 20 variant h10) + trim5; portfolio 23 arms x3 costs, 30 seeds"
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
pd.DataFrame(summary_rows).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
