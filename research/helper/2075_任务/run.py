#!/usr/bin/env python3
"""2075 W47-W50 (2023) low-share long segment full picture vs W42 (descriptive only).
Frozen 2065口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&Cf[s]>=3&
rp60 finite; low=U&rp60<=0.5; cand=fresh LU (LU[s]>=9.5%, no LU s-1/s-2)&low;
ISO week of entry t, pooled stock-days: share=LU_low/LU_U, r_low=cand/low,
rpLow=pooled rp60 mean over low. rpLow higher = low pool shallower (closer to
0.5 cap), lower = deeper.
Target weeks pre-specified: 2023-W47/W48/W49/W50 vs 2026-W42 single week.
Reference distributions (descriptive, pre-specified): all 304 weeks and 2023
weeks medians/percentiles. No threshold scan, no selection, no returns.
trials=0. Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
"""
import os, hashlib, time, datetime
import numpy as np, pandas as pd
t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive only, frozen 2065口径, target=2023-W47..W50 vs 2026-W42, no scan/no selection/no returns")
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

rows = []; rp_by_week = {}; rp_day = {}
start = di[[x for x in days if x >= "2021-01-01"][0]]
for t in range(start, T):
    s = t - 1; wk = iso_week(days[t])
    base = main & valid[s] & ~ISST[s] & (Cf[s] >= 3) & np.isfinite(rp60[s])
    low = base & (rp60[s] <= 0.5)
    fresh = LU[s] & ~LU[s-1] & ~LU[s-2]; cand = fresh & low
    rows.append(dict(entry=days[t], signal=days[s], year=int(days[t][:4]), wk=wk,
        U=int(base.sum()), low=int(low.sum()), LU_U=int((base & LU[s]).sum()),
        LU_low=int((low & LU[s]).sum()), cand=int(cand.sum()),
        LU_main=int((main & LU[s]).sum()), LU_main_fresh=int((main & fresh).sum()),
        fresh_U=int((base & fresh).sum()), rpLow_day=float(rp60[s][low].mean())))
    rp_by_week.setdefault(wk, []).append(rp60[s][low])
D = pd.DataFrame(rows)
print(f"DAYS entry {D.entry.iloc[0]}..{D.entry.iloc[-1]} n_entry_days={len(D)}")

wk_rows = []
for wk, g in D.groupby("wk", sort=True):
    rp = np.concatenate(rp_by_week[wk])
    wk_rows.append(dict(wk=wk, year=int(g.year.iloc[0]), first_day=g.entry.iloc[0], last_day=g.entry.iloc[-1],
        days=len(g), U=int(g.U.sum()), low=int(g.low.sum()), LU_U=int(g.LU_U.sum()),
        LU_low=int(g.LU_low.sum()), cand=int(g.cand.sum()),
        LU_main=int(g.LU_main.sum()), LU_main_fresh=int(g.LU_main_fresh.sum()), fresh_U=int(g.fresh_U.sum()),
        share=g.LU_low.sum()/g.LU_U.sum() if g.LU_U.sum() else np.nan,
        r_low=g.cand.sum()/g.low.sum(), low_share_U=g.low.sum()/g.U.sum(),
        LU_U_rate=g.LU_U.sum()/g.U.sum(), LU_U_day=g.LU_U.sum()/len(g),
        LU_main_day=g.LU_main.sum()/len(g), LU_main_fresh_day=g.LU_main_fresh.sum()/len(g),
        cand_day=g.cand.sum()/len(g), LU_low_day=g.LU_low.sum()/len(g),
        rpLow_mean=float(rp.mean()), rpLow_med=q(rp, .5),
        rpLow_le02=float((rp <= 0.2).mean())))
WK = pd.DataFrame(wk_rows)
print(f"WEEKS n={len(WK)} {WK.wk.iloc[0]}..{WK.wk.iloc[-1]} weeks_days_lt3={int((WK.days<3).sum())}")

TARGET = ["2023-W47", "2023-W48", "2023-W49", "2023-W50", "2026-W42"]
def wkrow(w): return WK[WK.wk == w].iloc[0]
w42 = wkrow("2026-W42")
def pct_le(col, x): return 100*float((WK[col] <= x).mean())

print("\n== REFERENCE distributions (304 weeks; 2023 weeks) ==")
for lab, g in [("ALL304", WK), ("Y2023", WK[WK.year == 2023])]:
    print(f"REF {lab} n_weeks={len(g)} share_med={g.share.median():.6f} share_p10={g.share.quantile(.1):.6f} "
          f"share_p25={g.share.quantile(.25):.6f} rpLow_mean_med={g.rpLow_mean.median():.6f} "
          f"rpLow_mean_p25={g.rpLow_mean.quantile(.25):.6f} rpLow_mean_p75={g.rpLow_mean.quantile(.75):.6f} "
          f"r_low_med={g.r_low.median():.6f} low/U_med={g.low_share_U.median():.4f} "
          f"LU_U_day_med={g.LU_U_day.median():.2f} LU_main_day_med={g.LU_main_day.median():.2f} cand_day_med={g.cand_day.median():.2f}")

print("\n== TARGET WEEKS (2023-W47..W50 vs 2026-W42) ==")
for w in TARGET:
    r = wkrow(w)
    print(f"WEEK {r.wk} {r.first_day}..{r.last_day} days={r.days} share={r.share:.6f} share_pct304={pct_le('share', r.share):.2f} "
          f"rpLow_mean={r.rpLow_mean:.6f} rpLow_pct304={pct_le('rpLow_mean', r.rpLow_mean):.2f} rpLow_med={r.rpLow_med:.4f} rpLow_le02={r.rpLow_le02:.4f} "
          f"r_low={r.r_low:.6f} r_low_pct304={pct_le('r_low', r.r_low):.2f} cand={r.cand} cand_day={r.cand_day:.2f} "
          f"LU_low={r.LU_low} LU_U={r.LU_U} LU_U_day={r.LU_U_day:.2f} LU_U_day_pct304={pct_le('LU_U_day', r.LU_U_day):.2f} "
          f"LU_U_rate={r.LU_U_rate:.6f} LU_main_day={r.LU_main_day:.2f} LU_main_fresh_day={r.LU_main_fresh_day:.2f} "
          f"low={r.low} U={r.U} low/U={r.low_share_U:.4f} low/U_pct304={pct_le('low_share_U', r.low_share_U):.2f}")

print("\n== DIFF vs W42 (target - W42; ratios target/W42) ==")
for w in TARGET[:-1]:
    r = wkrow(w)
    print(f"DIFF {w} share_diff={r.share-w42.share:+.6f} share_ratio={r.share/w42.share:.4f} "
          f"rpLow_diff={r.rpLow_mean-w42.rpLow_mean:+.6f} r_low_diff={r.r_low-w42.r_low:+.6f} r_low_ratio={r.r_low/w42.r_low:.4f} "
          f"LU_U_day_diff={r.LU_U_day-w42.LU_U_day:+.2f} low/U_diff={r.low_share_U-w42.low_share_U:+.4f} cand_day_diff={r.cand_day-w42.cand_day:+.2f}")

print("\n== WEEK-TO-WEEK evolution W47->W48->W49->W50 ==")
seg = [wkrow(w) for w in TARGET[:4]]
for a, b in zip(seg, seg[1:]):
    print(f"STEP {a.wk}->{b.wk} share_delta={b.share-a.share:+.6f} rpLow_delta={b.rpLow_mean-a.rpLow_mean:+.6f} "
          f"r_low_delta={b.r_low-a.r_low:+.6f} LU_U_day_delta={b.LU_U_day-a.LU_U_day:+.2f} low/U_delta={b.low_share_U-a.low_share_U:+.4f}")
print(f"STEP W47->W50 share_delta={seg[-1].share-seg[0].share:+.6f} rpLow_delta={seg[-1].rpLow_mean-seg[0].rpLow_mean:+.6f} "
      f"r_low_delta={seg[-1].r_low-seg[0].r_low:+.6f} LU_U_day_delta={seg[-1].LU_U_day-seg[0].LU_U_day:+.2f} low/U_delta={seg[-1].low_share_U-seg[0].low_share_U:+.4f}")

def pooled(wks, lab):
    g = WK[WK.wk.isin(wks)]
    rp = np.concatenate([np.concatenate(rp_by_week[w]) for w in wks])
    share = g.LU_low.sum()/g.LU_U.sum(); r_low = g.cand.sum()/g.low.sum()
    print(f"POOLED {lab} weeks={','.join(wks)} days={int(g.days.sum())} share={share:.6f} "
          f"share_diff_vs_W42={share-w42.share:+.6f} rpLow_mean={rp.mean():.6f} rpLow_diff_vs_W42={rp.mean()-w42.rpLow_mean:+.6f} "
          f"rpLow_med={q(rp,.5):.4f} rpLow_le02={float((rp<=0.2).mean()):.4f} r_low={r_low:.6f} r_low_ratio_vs_W42={r_low/w42.r_low:.4f} "
          f"cand={int(g.cand.sum())} cand_day={g.cand.sum()/g.days.sum():.2f} LU_low={int(g.LU_low.sum())} LU_U={int(g.LU_U.sum())} "
          f"LU_U_day={g.LU_U.sum()/g.days.sum():.2f} LU_main_day={g.LU_main.sum()/g.days.sum():.2f} "
          f"low/U={g.low.sum()/g.U.sum():.4f} share_weekly_med={g.share.median():.6f} rpLow_weekly_med={g.rpLow_mean.median():.6f} "
          f"r_low_weekly_med={g.r_low.median():.6f} LU_U_day_weekly_med={g.LU_U_day.median():.2f}")
    return share, float(rp.mean()), r_low
print("\n== POOLED segments ==")
p4 = pooled(TARGET[:4], "W47-W50_4wk")
p47_48 = pooled(TARGET[:2], "W47-W48_2wk")
p49_50 = pooled(TARGET[2:4], "W49-W50_2wk")

print("\n== DAILY detail target weeks (entry day; signal=s=t-1 counts) ==")
for w in TARGET:
    g = D[D.wk == w]
    for r in g.itertuples():
        print(f"DAY {w} entry={r.entry} signal={r.signal} share_day={r.LU_low/r.LU_U if r.LU_U else float('nan'):.6f} "
              f"LU_low={r.LU_low} LU_U={r.LU_U} cand={r.cand} r_low_day={r.cand/r.low:.6f} "
              f"rpLow_day={r.rpLow_day:.6f} low={r.low} U={r.U} low/U={r.low/r.U:.4f} LU_main={r.LU_main}")

# ---- anchor checks (2060/2065/2070) ----
band = WK[(WK.rpLow_mean >= w42.rpLow_mean - 0.01) & (WK.rpLow_mean <= w42.rpLow_mean + 0.01)].copy()
p25 = float(band.share.quantile(.25))
lowq1 = band[band.share <= p25]; rest = band[band.share > p25]
w49, w50 = wkrow("2023-W49"), wkrow("2023-W50")
checks = [
    ("weeks_304", len(WK) == 304),
    ("anchor_W42_share_0.052174", round(float(w42.share), 6) == 0.052174),
    ("anchor_W42_share_pct304_21.71", round(pct_le('share', w42.share), 2) == 21.71),
    ("anchor_share_med304_0.1318", round(float(WK.share.median()), 4) == 0.1318),
    ("anchor_W42_rpLow_0.2443", round(float(w42.rpLow_mean), 4) == 0.2443),
    ("anchor_W42_rpLow_pct304_45.07", round(pct_le('rpLow_mean', w42.rpLow_mean), 2) == 45.07),
    ("anchor_band_rpLow_pm001_n40", len(band) == 40),
    ("anchor_band_share_le_W42_n3", int((band.share <= w42.share).sum()) == 3),
    ("anchor_W49_share_0.050000", round(float(w49.share), 6) == 0.050000),
    ("anchor_W50_share_0.043716", round(float(w50.share), 6) == 0.043716),
    ("anchor_W49W50_pooled_share_0.046997", round(p49_50[0], 6) == 0.046997),
    ("anchor_LOWQ1_pooled_r_low_0.001625", round(float(lowq1.cand.sum()/lowq1.low.sum()), 6) == 0.001625),
    ("anchor_REST_pooled_r_low_0.004197", round(float(rest.cand.sum()/rest.low.sum()), 6) == 0.004197),
    ("anchor_LOWQ1_LU_U_day_med_47.90", round(float(lowq1.LU_U_day.median()), 2) == 47.90),
    ("anchor_REST_LU_U_day_med_54.60", round(float(rest.LU_U_day.median()), 2) == 54.60),
    ("target_weeks_present_days5", all(int(wkrow(w).days) == 5 for w in TARGET)),
    ("weekly_days_sum", int(WK.days.sum()) == len(D)),
    ("share_bounds", bool(WK.share.between(0, 1).all())),
]
print("\n== CHECKS ==")
for n, ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS_SUMMARY {sum(ok for _, ok in checks)}/{len(checks)} PASS")
assert all(ok for _, ok in checks), "anchor mismatch - stop"
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; rpLow higher=shallower low pool; no causal claim, no threshold selection; no returns/pass claim; paper only.")
