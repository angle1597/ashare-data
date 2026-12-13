#!/usr/bin/env python3
"""2070 2023-W49/W50 precedent segment vs 2026-W42 daily-path contrast (descriptive only).
Frozen 2055/2060/2065口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&
Cf[s]>=3&rp60 finite; low=U&rp60<=0.5; cand=fresh LU (LU[s]>=9.5%, no LU
s-1/s-2)&low; ISO week of entry t, pooled stock-days: share=LU_low/LU_U,
r_low=cand/low, rpLow=pooled rp60 mean over low.
Question: is the sole 2065 precedent (2023-W49/W50, share<=W42) the same-type
mismatch as W42, or adjacent-week repeat counting of one segment?
Pre-specified description, no scan/selection/no returns, trials=0:
  segments PRE10=W49+W50, W49, W50, W42; context pooled W47+W48, W51+W52,
  W40+W41, W43+W44; daily share/r_low/LU supply path; boundary continuity
  W49->W50; low-pool/cand/LU_low stock-set overlap (Jaccard, unique vs summed);
  day-concentration. Anchors from 2065 must reproduce or stop.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
(daily_bs.parquet columns unverified: no pyarrow/fastparquet in this env;
 npz is the 2065 source panel, used for anchor reproducibility.)
"""
import os, hashlib, time, datetime
import numpy as np, pandas as pd
t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet")):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive only, frozen 2055/2060/2065口径, segments PRE10/W49/W50/W42 + context W47+W48/W51+W52/W40+W41/W43+W44 pre-specified, no scan/no selection/no returns")
print("MANIFEST parquet_columns=unverified_no_pyarrow_fastparquet_engine; panel=npz_2065_source")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
def iso_week(ds):
    y, w, _ = datetime.date.fromisoformat(ds).isocalendar(); return f"{y}-W{w:02d}"
def q(x, p): return float(np.quantile(x, p)) if len(x) else float('nan')

# daily rows for all entry days >=2021, plus stock sets only for focus weeks
FOCUS = ["2023-W47","2023-W48","2023-W49","2023-W50","2023-W51","2023-W52",
         "2026-W40","2026-W41","2026-W42","2026-W43","2026-W44"]
rows = []; rp_by_week = {}; sets = {}  # (wk,entry) -> dict of index arrays
start = di[[x for x in days if x >= "2021-01-01"][0]]
for t in range(start, T):
    s = t - 1; wk = iso_week(days[t])
    base = main & valid[s] & ~ISST[s] & (Cf[s] >= 3) & np.isfinite(rp60[s])
    low = base & (rp60[s] <= 0.5)
    fresh = LU[s] & ~LU[s-1] & ~LU[s-2]; cand = fresh & low
    lulow = low & LU[s]
    rp_low = rp60[s][low]
    rows.append(dict(entry=days[t], signal=days[s], year=int(days[t][:4]), wk=wk,
        U=int(base.sum()), low=int(low.sum()), LU_U=int((base & LU[s]).sum()),
        LU_low=int(lulow.sum()), cand=int(cand.sum()),
        LU_main=int((main & LU[s]).sum()), LU_main_fresh=int((main & fresh).sum()),
        fresh_U=int((base & fresh).sum()),
        share_d=(lulow.sum()/(base & LU[s]).sum() if (base & LU[s]).sum() else np.nan),
        r_low_d=cand.sum()/low.sum(), low_share_U=low.sum()/base.sum(),
        rpLow_mean_d=float(rp_low.mean()), rpLow_med_d=q(rp_low,.5),
        rpLow_le02_d=float((rp_low <= 0.2).mean())))
    rp_by_week.setdefault(wk, []).append(rp_low)
    if wk in FOCUS:
        sets[(wk, days[t])] = dict(low=np.flatnonzero(low), cand=np.flatnonzero(cand),
                                   lulow=np.flatnonzero(lulow), signal=days[s])
D = pd.DataFrame(rows)
print(f"DAYS entry {D.entry.iloc[0]}..{D.entry.iloc[-1]} n_entry_days={len(D)}")

def pooled(g, rp=None):
    return dict(days=len(g), first=g.entry.iloc[0], last=g.entry.iloc[-1],
        sig_first=g.signal.iloc[0], sig_last=g.signal.iloc[-1],
        U=int(g.U.sum()), low=int(g.low.sum()), LU_U=int(g.LU_U.sum()),
        LU_low=int(g.LU_low.sum()), cand=int(g.cand.sum()),
        share=g.LU_low.sum()/g.LU_U.sum(), r_low=g.cand.sum()/g.low.sum(),
        LU_U_day=g.LU_U.sum()/len(g), LU_main_day=g.LU_main.sum()/len(g),
        LU_main_fresh_day=g.LU_main_fresh.sum()/len(g),
        cand_day=g.cand.sum()/len(g), LU_low_day=g.LU_low.sum()/len(g),
        low_share_U=g.low.sum()/g.U.sum(), LU_U_rate=g.LU_U.sum()/g.U.sum(),
        LU_low_rate=g.LU_low.sum()/g.low.sum(),
        rpLow_mean=float(rp.mean()) if rp is not None else np.nan,
        share_d_med=g.share_d.median(), share_d_min=g.share_d.min(), share_d_max=g.share_d.max(),
        r_low_d_med=g.r_low_d.median(), LU_U_d_med=g.LU_U.median(),
        LU_U_d_min=int(g.LU_U.min()), LU_U_d_max=int(g.LU_U.max()))

wk_rows = []
for wk, g in D.groupby("wk", sort=True):
    rp = np.concatenate(rp_by_week[wk]); p = pooled(g, rp)
    wk_rows.append(dict(wk=wk, year=int(g.year.iloc[0]), **p))
WK = pd.DataFrame(wk_rows).set_index("wk")
print(f"WEEKS n={len(WK)} {WK.index[0]}..{WK.index[-1]}")

# 2065 anchors: W49/W50/W42 weekly pooled
anchors = [("2023-W49", 0.050000, 0.001384), ("2023-W50", 0.043716, 0.001008),
           ("2026-W42", 0.052174, 0.001333)]
checks = []
for wk, sh, rl in anchors:
    r = WK.loc[wk]
    checks += [(f"anchor_{wk}_share", round(float(r.share),6)==sh),
               (f"anchor_{wk}_r_low", round(float(r.r_low),6)==rl)]
checks += [("weeks_304", len(WK)==304),
           ("w42_rpLow_0.2443", round(float(WK.loc['2026-W42'].rpLow_mean),4)==0.2443),
           ("w49_rpLow_0.2538", round(float(WK.loc['2023-W49'].rpLow_mean),4)==0.2538),
           ("w50_rpLow_0.2524", round(float(WK.loc['2023-W50'].rpLow_mean),4)==0.2524)]
for n, ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _, ok in checks), "anchor mismatch - stop"

SEG = [("PRE10_W49W50", ["2023-W49","2023-W50"]), ("W49", ["2023-W49"]),
       ("W50", ["2023-W50"]), ("W42", ["2026-W42"]),
       ("CTX23_PRE_W47W48", ["2023-W47","2023-W48"]),
       ("CTX23_POST_W51W52", ["2023-W51","2023-W52"]),
       ("CTX26_PRE_W40W41", ["2026-W40","2026-W41"]),
       ("CTX26_POST_W43W44", ["2026-W43","2026-W44"])]
print("\n== SEGMENT POOLED ==")
seg_p = {}
for lab, wks in SEG:
    g = D[D.wk.isin(wks)]; rp = np.concatenate([np.concatenate(rp_by_week[w]) for w in wks])
    p = pooled(g, rp); seg_p[lab] = p
    print(f"SEG {lab} wks={'+'.join(wks)} entry={p['first']}..{p['last']} signal={p['sig_first']}..{p['sig_last']} "
          f"days={p['days']} share={p['share']:.6f} r_low={p['r_low']:.6f} cand={p['cand']} cand_day={p['cand_day']:.2f} "
          f"LU_low={p['LU_low']} LU_U={p['LU_U']} LU_U_day={p['LU_U_day']:.2f} LU_U_rate={p['LU_U_rate']:.6f} "
          f"LU_low_rate={p['LU_low_rate']:.6f} LU_main_day={p['LU_main_day']:.2f} LU_main_fresh_day={p['LU_main_fresh_day']:.2f} "
          f"low/U={p['low_share_U']:.4f} rpLow_mean={p['rpLow_mean']:.4f} "
          f"share_d_med={p['share_d_med']:.6f} share_d_range={p['share_d_min']:.6f}..{p['share_d_max']:.6f} "
          f"r_low_d_med={p['r_low_d_med']:.6f} LU_U_d_med={p['LU_U_d_med']:.1f} LU_U_d_range={p['LU_U_d_min']}..{p['LU_U_d_max']}")

print("\n== WEEKLY CONTEXT (focus weeks) ==")
for wk in FOCUS:
    r = WK.loc[wk]
    print(f"WEEK {wk} entry={r['first']}..{r['last']} days={int(r.days)} share={r.share:.6f} r_low={r.r_low:.6f} "
          f"cand_day={r.cand_day:.2f} LU_U_day={r.LU_U_day:.2f} LU_main_day={r.LU_main_day:.2f} "
          f"low/U={r.low_share_U:.4f} rpLow_mean={r.rpLow_mean:.4f} share_d_med={r.share_d_med:.6f} "
          f"share_d_range={r.share_d_min:.6f}..{r.share_d_max:.6f}")

print("\n== DAILY PATH (focus weeks; share_d/r_low_d are signal-day ratios) ==")
for wk in FOCUS:
    g = D[D.wk==wk]
    for r in g.itertuples():
        print(f"DAY {wk} entry={r.entry} signal={r.signal} share_d={r.share_d:.6f} r_low_d={r.r_low_d:.6f} "
              f"cand={r.cand} LU_low={r.LU_low} LU_U={r.LU_U} LU_main={r.LU_main} LU_main_fresh={r.LU_main_fresh} "
              f"U={r.U} low={r.low} low/U={r.low_share_U:.4f} rpLow_mean_d={r.rpLow_mean_d:.4f} "
              f"rpLow_med_d={r.rpLow_med_d:.4f} rpLow_le02_d={r.rpLow_le02_d:.4f}")

# day counts vs frozen anchors (2065: W42 share, band p25) - descriptive only
W42SH = float(WK.loc["2026-W42"].share); BANDP25 = 0.075134
print("\n== DAY COUNTS vs frozen 2065 anchors ==")
for lab, wks in SEG:
    g = D[D.wk.isin(wks)]
    print(f"DAYCOUNT {lab} days={len(g)} share_d_le_W42wk={int((g.share_d<=W42SH).sum())} "
          f"share_d_le_bandp25={int((g.share_d<=BANDP25).sum())} "
          f"share_d_gt_0.10={int((g.share_d>0.10).sum())} "
          f"r_low_d_le_W42wk={int((g.r_low_d<=float(WK.loc['2026-W42'].r_low)).sum())} "
          f"cand_d_le2={int((g.cand<=2).sum())} LU_U_d_le46={int((g.LU_U<=46).sum())}")

# boundary continuity + within-segment variability / lag1
def lag1(x):
    x = np.asarray(x, float)
    return float(np.corrcoef(x[:-1], x[1:])[0,1]) if len(x)>2 and x.std()>0 else float('nan')
print("\n== CONTINUITY / VARIABILITY ==")
for lab, wks in [("PRE10", ["2023-W49","2023-W50"]), ("W42", ["2026-W42"]),
                 ("CTX23_6WK", FOCUS[:6]), ("CTX26_5WK", FOCUS[6:])]:
    g = D[D.wk.isin(wks)]
    print(f"CONT {lab} days={len(g)} share_d_mean={g.share_d.mean():.6f} share_d_sd={g.share_d.std(ddof=1):.6f} "
          f"share_d_lag1={lag1(g.share_d):.4f} r_low_d_mean={g.r_low_d.mean():.6f} r_low_d_sd={g.r_low_d.std(ddof=1):.6f} "
          f"r_low_d_lag1={lag1(g.r_low_d):.4f} LU_U_mean={g.LU_U.mean():.2f} LU_U_sd={g.LU_U.std(ddof=1):.2f} "
          f"LU_U_lag1={lag1(g.LU_U):.4f} rpLow_d_range={g.rpLow_mean_d.min():.4f}..{g.rpLow_mean_d.max():.4f} "
          f"rpLow_d_sd={g.rpLow_mean_d.std(ddof=1):.4f} lowU_d_range={g.low_share_U.min():.4f}..{g.low_share_U.max():.4f}")
g49 = D[D.wk=="2023-W49"]; g50 = D[D.wk=="2023-W50"]
for col in ["share_d","r_low_d","LU_U","LU_main","rpLow_mean_d","low_share_U","cand"]:
    print(f"BOUNDARY {col} W49_last2_mean={g49[col].tail(2).mean():.6f} W50_first2_mean={g50[col].head(2).mean():.6f} "
          f"jump={g50[col].head(2).mean()-g49[col].tail(2).mean():+.6f} "
          f"W49_mean={g49[col].mean():.6f} W50_mean={g50[col].mean():.6f} "
          f"PRE10_daily_sd={D[D.wk.isin(['2023-W49','2023-W50'])][col].std(ddof=1):.6f}")
# signal-day disjointness (literal double counting?)
for lab, wks in [("PRE10", ["2023-W49","2023-W50"]), ("W42", ["2026-W42"])]:
    g = D[D.wk.isin(wks)]
    print(f"DISJOINT {lab} entry_days={len(g)} entry_unique={g.entry.nunique()} signal_days={len(g)} signal_unique={g.signal.nunique()}")

# stock-set overlap
def jac(a, b):
    a, b = set(a.tolist()), set(b.tolist())
    return len(a & b)/len(a | b) if a | b else float('nan')
print("\n== STOCK-SET OVERLAP ==")
for lab, wks in SEG:
    g = D[D.wk.isin(wks)]
    low_u, cand_u, lulow_u = set(), set(), set()
    for r in g.itertuples():
        s = sets[(r.wk, r.entry)]
        low_u |= set(s["low"].tolist()); cand_u |= set(s["cand"].tolist()); lulow_u |= set(s["lulow"].tolist())
    print(f"UNIQUE {lab} days={len(g)} low_stockdays={int(g.low.sum())} low_unique={len(low_u)} "
          f"cand_sum={int(g.cand.sum())} cand_unique={len(cand_u)} cand_repeat_ratio={len(cand_u)/g.cand.sum() if g.cand.sum() else float('nan'):.4f} "
          f"LU_low_sum={int(g.LU_low.sum())} LU_low_unique={len(lulow_u)} LU_low_repeat_ratio={len(lulow_u)/g.LU_low.sum() if g.LU_low.sum() else float('nan'):.4f}")
for lab, wks in [("PRE10", ["2023-W49","2023-W50"]), ("W42", ["2026-W42"]),
                 ("CTX23_PRE", ["2023-W47","2023-W48"]), ("CTX23_POST", ["2023-W51","2023-W52"]),
                 ("CTX26_PRE", ["2026-W40","2026-W41"]), ("CTX26_POST", ["2026-W43","2026-W44"])]:
    g = D[D.wk.isin(wks)]; keys = [(r.wk, r.entry) for r in g.itertuples()]
    jl = [jac(sets[keys[i]]["low"], sets[keys[i+1]]["low"]) for i in range(len(keys)-1)]
    print(f"JACCARD_LOW_CONSEC {lab} n_pairs={len(jl)} mean={np.mean(jl):.4f} min={np.min(jl):.4f} max={np.max(jl):.4f} "
          f"pairs=" + ",".join(f"{x:.4f}" for x in jl))
u49 = {k: set() for k in ("low","cand","lulow")}; u50 = {k: set() for k in ("low","cand","lulow")}
for wk, u in (("2023-W49", u49), ("2023-W50", u50)):
    for r in D[D.wk==wk].itertuples():
        s = sets[(wk, r.entry)]
        for k in u: u[k] |= set(s[k].tolist())
for k in ("low","cand","lulow"):
    print(f"JACCARD_W49_vs_W50 {k} n49={len(u49[k])} n50={len(u50[k])} inter={len(u49[k]&u50[k])} "
          f"jaccard={len(u49[k]&u50[k])/len(u49[k]|u50[k]):.4f}")

# day concentration
print("\n== DAY CONCENTRATION ==")
for lab, wks in SEG[:4]:
    g = D[D.wk.isin(wks)]
    for col in ["LU_low","cand","LU_U"]:
        srt = np.sort(g[col].to_numpy())[::-1]
        print(f"CONC {lab} {col} total={int(srt.sum())} top1_share={srt[0]/srt.sum():.4f} top2_share={srt[:2].sum()/srt.sum():.4f} "
              f"days_zero={int((g[col]==0).sum())}")

# decomposition ratios PRE vs W42 (accounting identity, descriptive)
print("\n== DECOMP PRE10 vs W42 (pooled ratios) ==")
a, b = seg_p["PRE10_W49W50"], seg_p["W42"]
for k in ["share","r_low","LU_U_day","LU_main_day","LU_U_rate","LU_low_rate","low_share_U","rpLow_mean","cand_day"]:
    print(f"RATIO {k} PRE10={a[k]:.6f} W42={b[k]:.6f} PRE10/W42={a[k]/b[k]:.4f}")
print(f"IDENTITY share=(LU_low_rate/LU_U_rate)*(low/U) PRE10_check={a['LU_low_rate']/a['LU_U_rate']*a['low_share_U']:.6f} vs share={a['share']:.6f} "
      f"W42_check={b['LU_low_rate']/b['LU_U_rate']*b['low_share_U']:.6f} vs share={b['share']:.6f}")

checks2 = [("pre10_days_10", seg_p["PRE10_W49W50"]["days"]==10),
           ("w42_days_5", seg_p["W42"]["days"]==5),
           ("signal_disjoint_pre10", D[D.wk.isin(['2023-W49','2023-W50'])].signal.nunique()==10),
           ("pre10_pooled_between_w49_w50_share",
            min(float(WK.loc['2023-W49'].share), float(WK.loc['2023-W50'].share)) <= seg_p["PRE10_W49W50"]["share"]
            <= max(float(WK.loc['2023-W49'].share), float(WK.loc['2023-W50'].share))),
           ("identity_pre10", abs(a['LU_low_rate']/a['LU_U_rate']*a['low_share_U']-a['share'])<1e-9),
           ("identity_w42", abs(b['LU_low_rate']/b['LU_U_rate']*b['low_share_U']-b['share'])<1e-9),
           ("daily_sums_match_seg", int(D[D.wk.isin(['2023-W49','2023-W50'])].LU_U.sum())==seg_p["PRE10_W49W50"]["LU_U"])]
for n, ok in checks2: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _, ok in checks2)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; daily-path/overlap description, not causal, no threshold selection; no returns/pass claim; paper only.")
