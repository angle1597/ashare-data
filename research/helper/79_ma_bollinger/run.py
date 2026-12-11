#!/usr/bin/env python3
"""HELPER_TODO #79 MA-convergence divergence & Bollinger squeeze breakout (expected weak, exclusion test).

Pre-declared definitions (fixed before running):
 Mechanism: volatility compression (MA convergence / narrow Bollinger band) stores
  energy; a directional break should follow through as sidelined money chases.
  Money from breakout chasers / stop-covering. Failure regime: compression more
  often resolves as noise/false break in range-bound A-share tape; by the time
  MA5 crosses MA20 or price closes above the upper band the move is already
  public and crowded; T+1 + limit-up queue eats the follow-through.
 Signal A (MA): spread_t=(max(MA5,MA10,MA20,MA60)-min(...))/Close_t < 3% on EACH
  of the 5 days t-5..t-1; trigger day t: MA5 crosses above MA20
  (MA5[t-1]<=MA20[t-1] and MA5[t]>MA20[t]) AND Close_t > MA60_t.
 Signal B (BOLL): BW=(Upper-Lower)/Mid = 4*SD20/MA20 (20d, 2 sigma, population SD).
  Squeeze at t-1: BW[t-1] rank <= 20th percentile among BW[t-250..t-1] (full 250
  values required). Breakout day t: Close[t-1]<=Upper[t-1] AND Close_t>Upper_t.
 Universe (signal day t): main board (600/601/603/605/000/001/002/003), traded,
  real point-in-time non-ST, panel close>=3, no |daily ret|>25% in prior 61d,
  amt20>0, traded >=50 of last 60d; history>=120 traded days for MA,
  >=270 for BOLL (20d band + full 250d BW history, all valid values; given
  panel start 2020-09-28 BOLL signals cannot start before ~2021-11, so its
  2021-23 segment is effectively 2021-11..2023 -- flagged, not hidden).
 Entry: T+1 open (t+1). Unfillable if not traded at entry or one-word limit-up
  (O=H=L at limit, ret>=9.5%). Exit: close H trading days after entry day
  (H in 5/10/20; primary 10); if exit day limit-down-close or untraded, defer
  day by day (max 20d, then last available close; forced at window end).
 Costs: roundtrip 0.25/0.5/1% subtracted from gross return. Window signals
  2021-01-04..2026-11-30 (entry/exit may spill a few days past for late signals
  only if exit <= panel end; signals whose entry or scheduled exit exceeds
  2026-12-08 panel end are dropped and counted).
 Portfolio: 8 slots, equal slot capital, candidates enter next open, random fill
  when candidates exceed free slots, 30 seeds, no duplicate holding, hold10
  primary. Controls: main-board equal-weight daily benchmark; matched random
  control = same entry dates and same candidate counts, random eligible
  non-signal stocks, same slot engine/seeds.
 Variants (counted): MA spread 2%/4%; BOLL percentile 10%/30%; hold 5/20;
  trim best 5% of trades (event layer). No other parameter search.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (1500d x 3446, incl. delisted,
 daily real isST). Prices coarse-adjusted forward-filled as in helper-74.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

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
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
code6 = [s[-6:] for s in syms]
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
Cf = np.where(np.isfinite(Cf), Cf, np.nan)
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
oneword_lu = traded & (R >= 0.095) & (np.nan_to_num(O) >= Hf*0.999) & (Lf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
def rmean(x, w):
    out = np.full_like(x, np.nan, dtype=float); out[w-1:] = rsum(x, w)[w-1:]/w; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
nhist = np.cumsum(traded, 0)
tr60 = rsum(traded.astype(float), 60)
elig_base = (main & traded & (Cf >= 3) & (~ISST) & (bad60 == 0)
        & (amt20 > 0) & (tr60 >= 50))
elig = elig_base & (nhist >= 120)          # MA universe / headline count
elig_boll = elig_base & (nhist >= 270)     # BOLL universe
P = np.cumprod(1+Rc, axis=0)                       # close level
Popen = np.full_like(P, np.nan)                    # open level on same scale
Popen[1:] = P[:-1] * (np.where(np.isfinite(O[1:]), O[1:], Cf[1:]) / Cf[:-1])
Popen[0] = P[0]
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW signals {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f}) elig_cells={int(elig[s:e+1].sum())} elig_per_day={elig[s:e+1].sum()/(e-s+1):.1f}")

# ---------- indicators ----------
MA = {w: rmean(np.nan_to_num(Cf), w) for w in (5, 10, 20, 60)}
stack = np.stack([MA[5], MA[10], MA[20], MA[60]])
spread = (np.nanmax(stack, 0) - np.nanmin(stack, 0)) / Cf
sd20 = np.sqrt(np.maximum(rmean(np.nan_to_num(Cf)**2, 20) - MA[20]**2, 0))
upper = MA[20] + 2*sd20
BW = 4*sd20 / MA[20]
# BW percentile rank of BW[t] among BW[t-249..t] (250 values incl. t)
bw_rank = np.full_like(BW, np.nan)
win = sw(np.nan_to_num(BW, nan=1e9), 250, axis=0)          # (T-249,N,250)
for k in range(win.shape[0]):
    t = k + 249
    bw_rank[t] = (win[k] <= BW[t][:, None]).mean(axis=1)
bw_rank[:269] = np.nan  # require 250 valid BW values (first BW at idx19)
print(f"BW rank first valid day idx=269 {days[269]}")

def ma_signal(thr):
    conv = spread < thr
    conv5 = np.zeros_like(conv)                              # conv on t-5..t-1
    csum = rsum(conv.astype(float), 5)
    conv5[5:] = csum[4:-1] >= 5
    cross = np.zeros_like(conv)
    cross[1:] = (MA[5][:-1] <= MA[20][:-1]) & (MA[5][1:] > MA[20][1:])
    return elig & conv5 & cross & (Cf > MA[60])
def boll_signal(pct):
    squeeze_prev = np.zeros_like(elig)
    squeeze_prev[1:] = bw_rank[:-1] <= pct
    breakout = np.zeros_like(elig)
    breakout[1:] = (Cf[:-1] <= upper[:-1]) & (Cf[1:] > upper[1:])
    return elig_boll & squeeze_prev & breakout

SIGNALS = {
    "MA3": ma_signal(0.03), "MA2": ma_signal(0.02), "MA4": ma_signal(0.04),
    "BOLL20": boll_signal(0.20), "BOLL10": boll_signal(0.10), "BOLL30": boll_signal(0.30),
}
for tag, sg in SIGNALS.items():
    idx = np.argwhere(sg[s:e+1])
    print(f"FUNNEL {tag}: signal_cells={len(idx)} per_day={len(idx)/(e-s+1):.2f} "
          f"first={days[s+idx[:,0].min()] if len(idx) else None} last={days[s+idx[:,0].max()] if len(idx) else None} "
          f"uniq_stocks={len(np.unique(idx[:,1])) if len(idx) else 0}")
# funnel components
conv3 = spread < 0.03
print(f"FUNNEL components: elig&spread<3%={int((elig[s:e+1]&conv3[s:e+1]).sum())} "
      f"elig&BWrank<=20%={int((elig[s:e+1]&(bw_rank[s:e+1]<=0.20)).sum())} "
      f"elig&close>upper={int((elig[s:e+1]&(Cf[s:e+1]>upper[s:e+1])).sum())}")

# ---------- event layer ----------
def events(sig, Hd):
    ts, js = np.where(sig[s:e+1]); ts = ts + s
    rows, dropped = [], dict(no_entry=0, oneword=0, exit_beyond=0)
    for t, j in zip(ts, js):
        en = t + 1
        if en > T - 1: dropped["no_entry"] += 1; continue
        if not traded[en, j]: dropped["no_entry"] += 1; continue
        if oneword_lu[en, j]: dropped["oneword"] += 1; continue
        ex_sched = en + Hd
        if ex_sched > T - 1: dropped["exit_beyond"] += 1; continue
        ex = ex_sched; defer = 0
        while ex < T - 1 and defer < 20 and (dnS[ex, j] or not traded[ex, j]):
            ex += 1; defer += 1
        gross = P[ex, j]/Popen[en, j] - 1
        bench = lvl[ex]/lvl[en-1] - 1
        rows.append(dict(sig_day=days[t], entry_day=days[en], exit_day=days[ex], code=code6[j],
                         t=int(t), en=int(en), ex=int(ex), j=int(j), gross=float(gross),
                         bench=float(bench), defer=defer, entry_px=float(O[en, j]) if np.isfinite(O[en, j]) else float(Cf[en, j])))
    return pd.DataFrame(rows), dropped

def wk_t(df, col):
    if not len(df): return dict(n_weeks=0, mean=None, t=None, p=None)
    wk = df.groupby(df.entry_day.map(lambda x: dt.date.fromisoformat(x).isocalendar()[:2]))[col].mean()
    if len(wk) < 3 or wk.std(ddof=1) == 0: return dict(n_weeks=len(wk), mean=round(float(wk.mean()),5), t=None, p=None)
    tt, pp = stats.ttest_1samp(wk, 0)
    return dict(n_weeks=len(wk), mean=round(float(wk.mean()),5), t=round(float(tt),3), p=round(float(pp),4))

def ev_stats(df):
    if not len(df): return dict(n=0)
    df = df.copy()
    for c in (0.0025, 0.005, 0.01): df[f"net{c}"] = df.gross - c
    df["excess05"] = df.net0_005 if "net0_005" in df else df.gross - 0.005 - df.bench
    df["yr"] = df.entry_day.str[:4].astype(int)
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
    # trim best 5%
    k = int(np.floor(0.05*len(df)))
    tr = df.nsmallest(len(df)-k, "gross") if k else df
    out["trim_best5_net05_mean"] = round(float((tr.gross-0.005).mean()),5)
    out["breakeven_cost_mean"] = round(float(df.gross.mean()),5)
    return out

RES = {"event": {}, "portfolio": {}}
summary_rows = []
main_trades = {}
for tag, sig in SIGNALS.items():
    for Hd in (5, 10, 20):
        df, dropped = events(sig, Hd)
        st = ev_stats(df); st["dropped"] = dropped
        RES["event"][f"{tag}_h{Hd}"] = st
        print(f"EVENT {tag} h{Hd}: {st}", flush=True)
        summary_rows.append(dict(arm=tag, hold=Hd, n=st.get("n"), gross_mean=st.get("gross_mean"),
                                 net05_mean=st.get("net05_mean"), win05=st.get("win05"),
                                 wk_t=(st.get("wk_net05") or {}).get("t"),
                                 wk_excess_t=(st.get("wk_excess05") or {}).get("t"),
                                 seg21_23=(st.get("seg21_23") or {}).get("net05_mean"),
                                 seg24_26=(st.get("seg24_26") or {}).get("net05_mean")))
        if Hd == 10 and tag in ("MA3", "BOLL20"):
            main_trades[tag] = df
            df.drop(columns=["t","en","ex","j"]).to_csv(f"{OUT}/trades_{tag}_h10.csv", index=False)

# matched random event control (primary hold10): same entry dates & counts, random elig non-signal
rng = np.random.default_rng(79)
for tag in ("MA3", "BOLL20"):
    df = main_trades[tag]; means = []
    sig = SIGNALS[tag]
    elig_tag = elig_boll if tag.startswith("BOLL") else elig
    by_day = df.groupby("en").size()
    for rep in range(20):
        vals = []
        for en, cnt in by_day.items():
            pool = np.where(elig_tag[en-1] & ~sig[en-1] & traded[en] & ~oneword_lu[en])[0]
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

# regime split (bench above/below its MA20 at signal day) + best/worst
lvl_ma20 = pd.Series(lvl).rolling(20).mean().values
for tag in ("MA3", "BOLL20"):
    df = main_trades[tag].copy(); df["net05"] = df.gross-0.005
    df["regime"] = np.where(lvl[df.t.values] > lvl_ma20[df.t.values], "bench_above_ma20", "bench_below_ma20")
    reg = {k: dict(n=len(g), net05_mean=round(float(g.net05.mean()),5)) for k, g in df.groupby("regime")}
    RES["event"][f"{tag}_h10_regime"] = reg
    print(f"REGIME {tag} h10: {reg}")
    for lab, sub in (("best10", df.nlargest(10, "gross")), ("worst10", df.nsmallest(10, "gross"))):
        recs = [dict(entry=r.entry_day, exit=r.exit_day, code=r.code, gross=round(float(r.gross),4), defer=int(r.defer))
                for r in sub.itertuples()]
        RES["event"][f"{tag}_h10_{lab}"] = recs
        print(f"{lab.upper()} {tag} h10: {recs}")

# ---------- portfolio layer (8 slots) ----------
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

port_runs = {}
for tag, sig in SIGNALS.items():
    for Hd in ((10,) if tag not in ("MA3","BOLL20") else (5,10,20)):
        s0, e0, cands = cand_lists(sig)
        o = run_port(cands, s0, e0, Hd=Hd, curve=True)
        key = f"{tag}_h{Hd}"; port_runs[key] = (o, cands)
        rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
        rec["expo_mean"] = round(float(np.median(o["expo"], axis=0).mean()),4)
        rec["cand_days"] = len(cands); rec["cand_total"] = int(sum(len(v) for v in cands.values()))
        if Hd == 10:
            rec["yearly_05"] = yearly_curve(o)
            rec["weekly_t_vs_bench"] = weekly_ttest(o)
            for lab, a, b in (("seg21_23","2021-01-04","2023-12-29"), ("seg24_26","2024-01-02","2026-11-30")):
                ss, ee, cc = cand_lists(sig, a, b)
                rec[lab] = summ(run_port(cc, ss, ee, Hd=10), 1)
            # matched random control portfolio (same entry dates/counts, random elig non-signal)
            rngc = np.random.default_rng(1234); rcands = {}
            elig_tag = elig_boll if tag.startswith("BOLL") else elig
            for en, idx in cands.items():
                pool = np.where(elig_tag[en-1] & ~sig[en-1] & traded[en] & ~oneword_lu[en])[0]
                if len(pool): rcands[en] = rngc.choice(pool, min(len(idx), len(pool)), replace=False)
            ro = run_port(rcands, s0, e0, Hd=10, curve=True)
            rec["random_control_cost05"] = summ(ro, 1)
            rec["weekly_t_vs_random"] = weekly_ttest(o, other=ro)
            # breakeven + concentration + rolling standalone years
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

print("TRIALS: primary 2 signals x hold5/10/20 event (6 cells) + 4 threshold variants x 3 holds (12) "
      "+ trim-best5% (6 primary cells, same trades) + portfolio 8 arms (MA3/BOLL20 x h5/10/20 + MA2/MA4/BOLL10/BOLL30 h10) "
      "x 3 costs same sims, 30 seeds; segments/years/regime/breakeven/concentration are re-slices. "
      "No parameter search beyond pre-declared variants.")
RES["trials"] = "event 18 cells (2 primary + 4 variants, x3 holds) + trim5; portfolio 8 arms x3 costs, 30 seeds"
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
pd.DataFrame(summary_rows).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
