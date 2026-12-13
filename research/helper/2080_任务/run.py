#!/usr/bin/env python3
"""2080 W47/W48 shallow-pool low-share historical analogues (descriptive only).
Frozen 2065口径 (via 2075): entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&
Cf[s]>=3&rp60 finite; low=U&rp60<=0.5; cand=fresh LU&low; ISO week of entry t,
pooled stock-days: share=LU_low/LU_U, r_low=cand/low, rpLow=pooled rp60 mean
over low (higher=shallower). Pre-specified single cell only: A=rpLow>=0.27 &
share<=0.045 vs B=rpLow>=0.27 & share>0.045. No threshold scan, no selection,
no returns. trials=0. Data ~/workspace/18w-work/data/cache_full5_v2.npz +
bs_aligned_v2.npz
"""
import os, hashlib, time, datetime
import numpy as np, pandas as pd
t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive only, frozen 2065口径, cell A rpLow>=0.27&share<=0.045 vs B rpLow>=0.27&share>0.045, no scan/no selection/no returns")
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

rows = []; rp_by_week = {}
start = di[[x for x in days if x >= "2021-01-01"][0]]
for t in range(start, T):
    s = t - 1; wk = iso_week(days[t])
    base = main & valid[s] & ~ISST[s] & (Cf[s] >= 3) & np.isfinite(rp60[s])
    low = base & (rp60[s] <= 0.5)
    fresh = LU[s] & ~LU[s-1] & ~LU[s-2]; cand = fresh & low
    rows.append(dict(entry=days[t], signal=days[s], year=int(days[t][:4]), wk=wk,
        U=int(base.sum()), low=int(low.sum()), LU_U=int((base & LU[s]).sum()),
        LU_low=int((low & LU[s]).sum()), cand=int(cand.sum()),
        LU_main=int((main & LU[s]).sum())))
    rp_by_week.setdefault(wk, []).append(rp60[s][low])
D = pd.DataFrame(rows)
print(f"DAYS entry {D.entry.iloc[0]}..{D.entry.iloc[-1]} n_entry_days={len(D)}")

wk_rows = []
for wk, g in D.groupby("wk", sort=True):
    rp = np.concatenate(rp_by_week[wk])
    wk_rows.append(dict(wk=wk, year=int(g.year.iloc[0]), first_day=g.entry.iloc[0], last_day=g.entry.iloc[-1],
        days=len(g), U=int(g.U.sum()), low=int(g.low.sum()), LU_U=int(g.LU_U.sum()),
        LU_low=int(g.LU_low.sum()), cand=int(g.cand.sum()), LU_main=int(g.LU_main.sum()),
        share=g.LU_low.sum()/g.LU_U.sum() if g.LU_U.sum() else np.nan,
        r_low=g.cand.sum()/g.low.sum(), low_share_U=g.low.sum()/g.U.sum(),
        LU_U_day=g.LU_U.sum()/len(g), LU_main_day=g.LU_main.sum()/len(g),
        cand_day=g.cand.sum()/len(g), rpLow=float(rp.mean())))
WK = pd.DataFrame(wk_rows).reset_index(drop=True)
print(f"WEEKS n={len(WK)} {WK.wk.iloc[0]}..{WK.wk.iloc[-1]} weeks_days_lt3={int((WK.days<3).sum())}")

def wkrow(w): return WK[WK.wk == w].iloc[0]
# pre-specified single cell, no scan
A = WK[(WK.rpLow >= 0.27) & (WK.share <= 0.045)].copy()
B = WK[(WK.rpLow >= 0.27) & (WK.share > 0.045)].copy()
SHALLOW = WK[WK.rpLow >= 0.27].copy()
print(f"\nCELL shallow_rpLow_ge027 n={len(SHALLOW)}/304 ({100*len(SHALLOW)/len(WK):.2f}%) "
      f"A_lowshare_le0045 n={len(A)} ({100*len(A)/len(WK):.2f}% of 304, {100*len(A)/len(SHALLOW):.2f}% of shallow) "
      f"B_share_gt0045 n={len(B)} ({100*len(B)/len(SHALLOW):.2f}% of shallow)")

def summarize(g, lab):
    if len(g) == 0:
        print(f"GROUP {lab} n=0"); return None
    pooled_share = g.LU_low.sum()/g.LU_U.sum(); pooled_r = g.cand.sum()/g.low.sum()
    pooled_supply = g.LU_U.sum()/g.days.sum()
    # pooled rpLow needs rp arrays
    rp = np.concatenate([np.concatenate(rp_by_week[w]) for w in g.wk])
    out = dict(n=len(g), days=int(g.days.sum()), pooled_share=float(pooled_share),
               pooled_r_low=float(pooled_r), pooled_LU_U_day=float(pooled_supply),
               pooled_rpLow=float(rp.mean()),
               share_med=float(g.share.median()), rpLow_med=float(g.rpLow.median()),
               r_low_med=float(g.r_low.median()), LU_U_day_med=float(g.LU_U_day.median()),
               lowU_med=float(g.low_share_U.median()), cand_day_med=float(g.cand_day.median()))
    print(f"GROUP {lab} n_weeks={out['n']} days={out['days']} pooled_share={out['pooled_share']:.6f} "
          f"pooled_rpLow={out['pooled_rpLow']:.6f} pooled_r_low={out['pooled_r_low']:.6f} "
          f"pooled_LU_U_day={out['pooled_LU_U_day']:.2f} share_med={out['share_med']:.6f} "
          f"rpLow_med={out['rpLow_med']:.6f} r_low_med={out['r_low_med']:.6f} "
          f"LU_U_day_med={out['LU_U_day_med']:.2f} low/U_med={out['lowU_med']:.4f} cand_day_med={out['cand_day_med']:.2f} "
          f"cand={int(g.cand.sum())} LU_low={int(g.LU_low.sum())} LU_U={int(g.LU_U.sum())}")
    return out

print("\n== GROUP A vs B (both rpLow>=0.27) ==")
sa = summarize(A, "A_rpLow_ge027_share_le0045")
sb = summarize(B, "B_rpLow_ge027_share_gt0045")
ss = summarize(SHALLOW, "SHALLOW_all")
print(f"DIFF A-B pooled_share={sa['pooled_share']-sb['pooled_share']:+.6f} pooled_rpLow={sa['pooled_rpLow']-sb['pooled_rpLow']:+.6f} "
      f"pooled_r_low={sa['pooled_r_low']-sb['pooled_r_low']:+.6f} r_low_ratio={sa['pooled_r_low']/sb['pooled_r_low']:.4f} "
      f"pooled_LU_U_day={sa['pooled_LU_U_day']-sb['pooled_LU_U_day']:+.2f} LU_U_day_med_diff={sa['LU_U_day_med']-sb['LU_U_day_med']:+.2f} "
      f"r_low_med_diff={sa['r_low_med']-sb['r_low_med']:+.6f} rpLow_med_diff={sa['rpLow_med']-sb['rpLow_med']:+.6f}")

print("\n== YEAR distribution (entry year; A / B / shallow / all) ==")
for y in sorted(WK.year.unique()):
    gy = WK[WK.year == y]; ay = A[A.year == y]; by = B[B.year == y]; shy = SHALLOW[SHALLOW.year == y]
    def med(g, c): return f"{g[c].median():.6f}" if len(g) else "nan"
    def med2(g, c): return f"{g[c].median():.2f}" if len(g) else "nan"
    print(f"YEAR {y} weeks={len(gy)} shallow={len(shy)} A={len(ay)} B={len(by)} "
          f"A_share_of_year={100*len(ay)/len(gy):.2f}% A_share_of_shallow={100*len(ay)/len(shy) if len(shy) else float('nan'):.2f}% "
          f"A_r_low_med={med(ay,'r_low')} B_r_low_med={med(by,'r_low')} "
          f"A_LU_U_day_med={med2(ay,'LU_U_day')} B_LU_U_day_med={med2(by,'LU_U_day')} "
          f"A_share_med={med(ay,'share')} B_share_med={med(by,'share')} "
          f"A_rpLow_med={med(ay,'rpLow')} B_rpLow_med={med(by,'rpLow')} "
          f"A_weeks={','.join(ay.wk) if len(ay) else '-'}")

print("\n== SEGMENTS 2021-23 vs 2024-26 ==")
for lab, yrs in [("2021-23", [2021, 2022, 2023]), ("2024-26", [2024, 2025, 2026])]:
    gy = WK[WK.year.isin(yrs)]; ay = A[A.year.isin(yrs)]; by = B[B.year.isin(yrs)]
    print(f"SEGMENT {lab} weeks={len(gy)} shallow={len(ay)+len(by)} A={len(ay)} B={len(by)} "
          f"A_share_of_segment={100*len(ay)/len(gy):.2f}% A_share_of_shallow={100*len(ay)/(len(ay)+len(by)):.2f}%")

print("\n== A weeks list (chronological) ==")
for r in A.itertuples():
    print(f"A_WEEK {r.wk} {r.first_day}..{r.last_day} days={r.days} rpLow={r.rpLow:.6f} share={r.share:.6f} "
          f"r_low={r.r_low:.6f} LU_U_day={r.LU_U_day:.2f} LU_main_day={r.LU_main_day:.2f} "
          f"cand={r.cand} cand_day={r.cand_day:.2f} LU_low={r.LU_low} LU_U={r.LU_U} low/U={r.low_share_U:.4f}")

# consecutive runs in A by position in 304-week sequence (adjacent ISO weeks in sample)
print("\n== A consecutive runs (adjacent in 304-week sequence) ==")
idx = list(A.index); runs = []
if idx:
    cur = [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1: cur.append(i)
        else: runs.append(cur); cur = [i]
    runs.append(cur)
for run in runs:
    wks = [WK.wk.iloc[i] for i in run]
    print(f"RUN len={len(run)} weeks={','.join(wks)}")
print(f"RUNS_SUMMARY n_runs={len(runs)} max_len={max((len(r) for r in runs), default=0)} "
      f"runs_len_ge2={sum(1 for r in runs if len(r)>=2)} singleton_runs={sum(1 for r in runs if len(r)==1)} "
      f"A_weeks_in_len_ge2_runs={sum(len(r) for r in runs if len(r)>=2)}")
# exclude 2023-W47/W48
A_ex = A[~A.wk.isin(["2023-W47", "2023-W48"])]
print(f"A_EX_W47W48 n={len(A_ex)} years={','.join(str(y)+':'+str(int((A_ex.year==y).sum())) for y in sorted(A_ex.year.unique())) if len(A_ex) else '-'} "
      f"weeks={','.join(A_ex.wk) if len(A_ex) else '-'}")

print("\n== ANCHOR weeks ==")
for w in ["2023-W47", "2023-W48", "2026-W42"]:
    r = wkrow(w)
    print(f"WEEK {r.wk} {r.first_day}..{r.last_day} days={r.days} rpLow={r.rpLow:.6f} share={r.share:.6f} "
          f"r_low={r.r_low:.6f} LU_U_day={r.LU_U_day:.2f} in_A={bool((r.rpLow>=0.27) and (r.share<=0.045))} "
          f"in_shallow={bool(r.rpLow>=0.27)}")

w47, w48, w42 = wkrow("2023-W47"), wkrow("2023-W48"), wkrow("2026-W42")
checks = [
    ("weeks_304", len(WK) == 304),
    ("anchor_W47_rpLow_0.290893", round(float(w47.rpLow), 6) == 0.290893),
    ("anchor_W47_share_0.044843", round(float(w47.share), 6) == 0.044843),
    ("anchor_W48_rpLow_0.271364", round(float(w48.rpLow), 6) == 0.271364),
    ("anchor_W48_share_0.019868", round(float(w48.share), 6) == 0.019868),
    ("anchor_W42_rpLow_0.244268", round(float(w42.rpLow), 6) == 0.244268),
    ("anchor_W42_share_0.052174", round(float(w42.share), 6) == 0.052174),
    ("W47W48_in_A", bool(((w47.rpLow>=0.27) and (w47.share<=0.045)) and ((w48.rpLow>=0.27) and (w48.share<=0.045)))),
    ("W42_not_in_shallow", bool(w42.rpLow < 0.27)),
    ("partition_A_plus_B_eq_shallow", len(A) + len(B) == len(SHALLOW)),
    ("A_bounds", bool(((A.rpLow >= 0.27) & (A.share <= 0.045)).all()) if len(A) else True),
    ("B_bounds", bool(((B.rpLow >= 0.27) & (B.share > 0.045)).all()) if len(B) else True),
    ("year_A_sum", int(A.groupby('year').size().sum()) == len(A) if len(A) else len(A) == 0),
    ("weekly_days_sum", int(WK.days.sum()) == len(D)),
    ("share_bounds", bool(WK.share.between(0, 1).all())),
]
print("\n== CHECKS ==")
for n, ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS_SUMMARY {sum(ok for _, ok in checks)}/{len(checks)} PASS")
assert all(ok for _, ok in checks), "anchor mismatch - stop"
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; pre-specified cell only, no threshold scan; no causal claim; no returns/pass claim; paper only.")
