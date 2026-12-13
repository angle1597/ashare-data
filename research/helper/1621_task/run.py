#!/usr/bin/env python3
"""1621: 62 qfq-level correction. Price>=3 and amt20 moved from forward-
adjusted (qfq) levels to point-in-time raw levels; terminal diff rerun.

Background (1615): elig price Cf>=3 uses qfq close (future adj factor baked
in, 12684 stock-days wrongly excluded); amt20=mean(Cf*V) understates amount
for 798 syms with >1% qfq deviation, distorting cross-sectional percentile.
bs_aligned_v2 carries raw close_bs and amt (yuan; amt/(100*close_bs*V)~1,
V in lots, residual = VWAP vs close). daily_bs.parquet schema (footer):
date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,
isST,pctChg -> raw close/amount exist at source too.

Variants (everything else frozen = 1596 cold leg, incl. gate above[t]
same-day timing, to isolate this item; stacking with 1620 gate-lag NOT
tested here):
  orig : price Cf>=3,      amt20 = mean(Cf*V)
  price: price close_bs>=3, amt20 = mean(Cf*V)
  amt  : price Cf>=3,      amt20 = mean(amt_bs/100)  (0 on non-traded)
  both : price close_bs>=3, amt20 = mean(amt_bs/100)
  both_rc (sensitivity): price close_bs>=3, amt20 = mean(close_bs*V)
    (raw-close approx instead of true amount field)
Percentiles recomputed inside each variant's own elig (elig itself moves).
Entry recheck elig[t] uses the variant's elig, as in orig. Seeds 0-29,
costs 0.25/0.5/1% roundtrip, 8 slots, hold 10d, defer LD/halt.
Trials this item: 5 variants x 3 costs (1 anchor replication + 3 fixes
+ 1 sensitivity); no parameter search.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")

# --- field audit: raw close / amount availability and units ---
with np.errstate(all="ignore"):
    ratio_amt = AMTBS/(100*RAW*V); ratio_qfq = C/RAW
ra = ratio_amt[traded & np.isfinite(ratio_amt)]
print(f"FIELDS bs_files={sorted(bs.files)} raw_close_finite_traded={np.isfinite(RAW[traded]).mean():.6f} "
      f"amt_gt0_traded={(AMTBS[traded]>0).mean():.6f} amt_nan_or_nonpos_traded={int((~np.isfinite(AMTBS[traded])|(AMTBS[traded]<=0)).sum())}")
print(f"FIELDS amt/(100*close_bs*V) pct1/10/50/90/99=" +
      "/".join(f"{x:.4f}" for x in np.percentile(ra, [1,10,50,90,99])) +
      f" within1pct_of_1={np.mean(np.abs(ra-1)<0.01):.4f} (V in lots, amt in yuan, resid=VWAP vs close)")
dev = np.nanmax(np.abs(ratio_qfq-1), axis=0)
print(f"FIELDS qfq C/close_bs syms_maxdev_gt1pct={int((dev>0.01).sum())}/{N} "
      f"parquet_schema=date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg "
      f"(footer read; no pyarrow locally, values via bs_aligned_v2)")

amt_qfq = rsum(np.where(traded, Cf*np.nan_to_num(V), 0.0), 20)/20
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
amt_rc = rsum(np.where(traded & np.isfinite(RAW), RAW*np.nan_to_num(V), 0.0), 20)/20
base = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
VARIANTS = {
    "orig":    (Cf >= 3, amt_qfq),
    "price":   (np.isfinite(RAW) & (RAW >= 3), amt_qfq),
    "amt":     (Cf >= 3, amt_raw),
    "both":    (np.isfinite(RAW) & (RAW >= 3), amt_raw),
    "both_rc": (np.isfinite(RAW) & (RAW >= 3), amt_rc),
}
def build(price_ok, amt20):
    elig = base & price_ok & (amt20 > 0)
    def pct(x):
        Pp = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
        return Pp
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    return elig, mask

def cold_run(mask_, elig_, K=8, Hd=10, nsim=30):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntl = 0
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    ncand = sum(len(c) for c in cands if c is not None)
    return dict(curves=np.array(curves), ntr=ntr, ncand=ncand)

def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return fin, mdd
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base_ = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base_
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups] for k in range(len(curves))])
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(we)}")

res = {}
for name, (pok, a20) in VARIANTS.items():
    elig, mask = build(pok, a20)
    r = cold_run(mask, elig); res[name] = (elig, mask, r)
    elig_sd = int(elig[s0:e0].sum()); mask_sd = int(mask[s0:e0].sum())
    print(f"FUNNEL {name} elig_stockdays_win={elig_sd} mask_stockdays_win={mask_sd} "
          f"final_cand_stockdays_gate={r['ncand']} trades_med={int(np.median(r['ntr']))}")
    for ci, cost in enumerate(COSTS):
        fin, mdd = st(r["curves"][:, :, ci])
        print(f"RESULT {name} cost{cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
    cc = r["curves"][:, :, 1]
    print(f"SEG {name} 2021-23 med={np.median(seg(cc,2021,2023)):.4f} 2024-26 med={np.median(seg(cc,2024,2026)):.4f} " +
          " ".join(f"{y}={np.median(seg(cc,y,y)):.4f}" for y in range(2021, 2027)))
    w = weekly(cc); ts = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    tw = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    print(f"WEEKT {name} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f} "
          f"weekly_mean_t_med={np.median(tw):.3f}")
    prod = np.ones(30)
    for y in range(2023, 2027): prod *= seg(cc, y, y)
    print(f"ROLL {name} pseudoOOS_2023-26_yearly_fixed med={np.median(prod):.4f} "
          f"p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f} (params full-sample, pseudo only)")

# mask overlap + paired-seed diffs vs orig
mo = res["orig"][1][s0:e0]
for name in VARIANTS:
    if name == "orig": continue
    mm = res[name][1][s0:e0]
    inter, union = int((mo & mm).sum()), int((mo | mm).sum())
    print(f"OVERLAP {name} vs orig mask_win orig={int(mo.sum())} var={int(mm.sum())} inter={inter} "
          f"added={int((mm & ~mo).sum())} removed={int((mo & ~mm).sum())} jaccard={inter/max(union,1):.4f}")
    for ci, cost in enumerate(COSTS):
        fo = res["orig"][2]["curves"][:, -1, ci]; fv = res[name][2]["curves"][:, -1, ci]
        print(f"PAIRED {name}-orig cost{cost} med_diff={np.median(fv)-np.median(fo):+.4f} "
              f"paired_ratio_med={np.median(fv/fo):.4f} p10={np.percentile(fv/fo,10):.4f} p90={np.percentile(fv/fo,90):.4f} "
              f"seeds_var_gt_orig={int((fv>fo).sum())}/30")
print("NOTE gate=above[t] same-day kept as orig to isolate qfq fix; stacking with 1620 gate-lag not tested")
print("DONE")
