#!/usr/bin/env python3
"""2065 W42 mismatch-type low-share historical peers (descriptive only).
Frozen 2055/2060口径: entry t, signal s=t-1; U=main&valid[s]&PIT non-ST&
Cf[s]>=3&rp60 finite; low=U&rp60<=0.5; cand=fresh LU (LU[s]>=9.5%, no LU
s-1/s-2)&low; ISO week of entry t, pooled stock-days: share=LU_low/LU_U,
r_low=cand/low, rpLow=pooled rp60 mean over low.
Band (2060, fixed): weeks with |rpLow_mean - W42 rpLow_mean| <= 0.01 (40 wk).
Pre-specified descriptive low-share groups inside band, no scan/selection:
  LOW_LE_W42: share <= W42 share (mismatch-type, at least as extreme as W42)
  LOW_Q1:     share <= band share p25 (bottom quartile of band)
  REST_Q234:  share >  band share p25
Yearly distribution / r_low / signal-day LU supply (LU_U/day, LU_U_rate,
LU_main/day, LU_main_fresh/day) contrasted across groups; judge whether
mismatch-type low share is 2026-only. No returns, no threshold search.
trials=0. Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
"""
import os, hashlib, time, datetime
import numpy as np, pandas as pd
t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive only, frozen 2055/2060口径, band=rpLow_mean+-0.01 around 2026-W42, groups LOW_LE_W42/LOW_Q1/REST_Q234 pre-specified, no scan/no selection/no returns")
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

rows = []; rp_by_week = {}
start = di[[x for x in days if x >= "2021-01-01"][0]]
for t in range(start, T):
    s = t - 1; wk = iso_week(days[t])
    base = main & valid[s] & ~ISST[s] & (Cf[s] >= 3) & np.isfinite(rp60[s])
    low = base & (rp60[s] <= 0.5)
    fresh = LU[s] & ~LU[s-1] & ~LU[s-2]; cand = fresh & low
    rows.append(dict(entry=days[t], signal=days[s], ym=days[t][:7], year=int(days[t][:4]), wk=wk,
        U=int(base.sum()), low=int(low.sum()), LU_U=int((base & LU[s]).sum()),
        LU_low=int((low & LU[s]).sum()), cand=int(cand.sum()),
        LU_main=int((main & LU[s]).sum()), LU_main_fresh=int((main & fresh).sum()),
        fresh_U=int((base & fresh).sum())))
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

w42 = WK[WK.wk == "2026-W42"].iloc[0]
band = WK[(WK.rpLow_mean >= w42.rpLow_mean - 0.01) & (WK.rpLow_mean <= w42.rpLow_mean + 0.01)].copy()
p25 = float(band.share.quantile(.25))
band["grp_le"] = np.where(band.share <= w42.share, "LOW_LE_W42", "ABOVE_W42")
band["grp_q"] = np.where(band.share <= p25, "LOW_Q1", "REST_Q234")
print(f"ANCHOR W42 share={w42.share:.6f} r_low={w42.r_low:.6f} rpLow_mean={w42.rpLow_mean:.6f} "
      f"low={int(w42.low)} cand={int(w42.cand)} LU_low={int(w42.LU_low)} LU_U={int(w42.LU_U)} days={int(w42.days)}")
print(f"BAND rpLow_mean={w42.rpLow_mean:.4f} +-0.01 range={w42.rpLow_mean-0.01:.4f}..{w42.rpLow_mean+0.01:.4f} "
      f"n_weeks={len(band)} share_med={band.share.median():.6f} share_p10={band.share.quantile(.1):.6f} "
      f"share_p25={p25:.6f} share_p90={band.share.quantile(.9):.6f} W42_pct_le_in_band={100*(band.share<=w42.share).mean():.2f}")
checks = [("anchor_W42_share_0.0522", round(float(w42.share), 4) == 0.0522),
          ("anchor_W42_r_low_0.001333", round(float(w42.r_low), 6) == 0.001333),
          ("anchor_band_n_40", len(band) == 40),
          ("anchor_band_share_med_0.123413", round(float(band.share.median()), 6) == 0.123413),
          ("anchor_band_share_p10_0.056170", round(float(band.share.quantile(.1)), 6) == 0.056170),
          ("anchor_band_share_p90_0.258716", round(float(band.share.quantile(.9)), 6) == 0.258716),
          ("anchor_W42_pct_le_band_7.50", round(100*float((band.share <= w42.share).mean()), 2) == 7.50),
          ("weeks_304", len(WK) == 304)]
for n, ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _, ok in checks), "anchor mismatch - stop"

GROUPS = [("BAND_ALL", band),
          ("LOW_LE_W42", band[band.grp_le == "LOW_LE_W42"]),
          ("LOW_LE_W42_exW42", band[(band.grp_le == "LOW_LE_W42") & (band.wk != "2026-W42")]),
          ("ABOVE_W42", band[band.grp_le == "ABOVE_W42"]),
          ("LOW_Q1", band[band.grp_q == "LOW_Q1"]),
          ("LOW_Q1_exW42", band[(band.grp_q == "LOW_Q1") & (band.wk != "2026-W42")]),
          ("REST_Q234", band[band.grp_q == "REST_Q234"])]

print("\n== BAND WEEKS sorted by share asc (all 40) ==")
for r in band.sort_values("share").itertuples():
    print(f"BANDWK {r.wk} {r.first_day}..{r.last_day} year={r.year} days={r.days} share={r.share:.6f} "
          f"r_low={r.r_low:.6f} cand={r.cand} cand_day={r.cand_day:.2f} LU_low={r.LU_low} LU_U={r.LU_U} "
          f"LU_U_day={r.LU_U_day:.2f} LU_U_rate={r.LU_U_rate:.6f} LU_main_day={r.LU_main_day:.2f} "
          f"LU_main_fresh_day={r.LU_main_fresh_day:.2f} low/U={r.low_share_U:.4f} "
          f"rpLow_mean={r.rpLow_mean:.4f} rpLow_med={r.rpLow_med:.4f} rpLow_le02={r.rpLow_le02:.4f} "
          f"grp_le={r.grp_le} grp_q={r.grp_q}")

print("\n== GROUP SUMMARY (weekly median [min,max] + pooled) ==")
for lab, g in GROUPS:
    if len(g) == 0:
        print(f"GROUP {lab} n_weeks=0"); continue
    print(f"GROUP {lab} n_weeks={len(g)} days={int(g.days.sum())} "
          f"share_med={g.share.median():.6f} share_range={g.share.min():.6f}..{g.share.max():.6f} "
          f"pooled_share={g.LU_low.sum()/g.LU_U.sum():.6f} "
          f"r_low_med={g.r_low.median():.6f} r_low_range={g.r_low.min():.6f}..{g.r_low.max():.6f} "
          f"pooled_r_low={g.cand.sum()/g.low.sum():.6f} cand_day_med={g.cand_day.median():.2f} "
          f"LU_U_day_med={g.LU_U_day.median():.2f} LU_U_day_range={g.LU_U_day.min():.2f}..{g.LU_U_day.max():.2f} "
          f"LU_U_rate_med={g.LU_U_rate.median():.6f} pooled_LU_U_rate={g.LU_U.sum()/g.U.sum():.6f} "
          f"LU_main_day_med={g.LU_main_day.median():.2f} LU_main_day_range={g.LU_main_day.min():.2f}..{g.LU_main_day.max():.2f} "
          f"LU_main_fresh_day_med={g.LU_main_fresh_day.median():.2f} "
          f"low/U_med={g.low_share_U.median():.4f} rpLow_mean_med={g.rpLow_mean.median():.4f} "
          f"rpLow_mean_range={g.rpLow_mean.min():.4f}..{g.rpLow_mean.max():.4f} rpLow_le02_med={g.rpLow_le02.median():.4f}")

print("\n== YEARLY DISTRIBUTION inside band ==")
years = sorted(WK.year.unique())
for y in years:
    bw = band[band.year == y]; aw = WK[WK.year == y]
    le = bw[bw.grp_le == "LOW_LE_W42"]; lq = bw[bw.grp_q == "LOW_Q1"]
    print(f"YEAR {y} all_weeks={len(aw)} band_weeks={len(bw)} band_share_of_year={len(bw)/len(aw):.4f} "
          f"LOW_LE_W42={len(le)} LOW_LE_rate_in_band={len(le)/len(bw) if len(bw) else float('nan'):.4f} "
          f"LOW_Q1={len(lq)} LOW_Q1_rate_in_band={len(lq)/len(bw) if len(bw) else float('nan'):.4f} "
          f"band_share_med={bw.share.median() if len(bw) else float('nan'):.6f} "
          f"band_pooled_share={bw.LU_low.sum()/bw.LU_U.sum() if len(bw) else float('nan'):.6f} "
          f"band_pooled_r_low={bw.cand.sum()/bw.low.sum() if len(bw) else float('nan'):.6f} "
          f"band_LU_U_day_pooled={bw.LU_U.sum()/bw.days.sum() if len(bw) else float('nan'):.2f} "
          f"band_LU_main_day_pooled={bw.LU_main.sum()/bw.days.sum() if len(bw) else float('nan'):.2f}")
for lab, g in GROUPS:
    cnt = {int(y): int((g.year == y).sum()) for y in years}
    print(f"YEARCOUNT {lab} n={len(g)} " + " ".join(f"{y}={cnt[int(y)]}" for y in years) +
          f" seg2021-23={int((g.year<=2023).sum())} seg2024-26={int((g.year>=2024).sum())} "
          f"share2026={cnt[2026]/len(g) if len(g) else float('nan'):.4f}")

print("\n== YEARLY r_low / SUPPLY within LOW_Q1 and REST (pooled; nan if no week) ==")
for lab, g in [("LOW_LE_W42", band[band.grp_le == "LOW_LE_W42"]),
               ("LOW_Q1", band[band.grp_q == "LOW_Q1"]),
               ("REST_Q234", band[band.grp_q == "REST_Q234"])]:
    for y in years:
        gy = g[g.year == y]
        if len(gy) == 0:
            print(f"YEARGRP {lab} {y} n_weeks=0"); continue
        print(f"YEARGRP {lab} {y} n_weeks={len(gy)} pooled_share={gy.LU_low.sum()/gy.LU_U.sum():.6f} "
              f"pooled_r_low={gy.cand.sum()/gy.low.sum():.6f} r_low_med={gy.r_low.median():.6f} "
              f"LU_U_day_pooled={gy.LU_U.sum()/gy.days.sum():.2f} LU_U_rate_pooled={gy.LU_U.sum()/gy.U.sum():.6f} "
              f"LU_main_day_pooled={gy.LU_main.sum()/gy.days.sum():.2f} cand_day_pooled={gy.cand.sum()/gy.days.sum():.2f}")

print("\n== W42 vs group medians (ratios) ==")
for lab, g in GROUPS[1:]:
    if len(g) == 0: continue
    print(f"W42VS {lab} share_ratio={w42.share/g.share.median():.4f} r_low_ratio={w42.r_low/g.r_low.median():.4f} "
          f"LU_U_day_ratio={w42.LU_U_day/g.LU_U_day.median():.4f} LU_main_day_ratio={w42.LU_main_day/g.LU_main_day.median():.4f} "
          f"cand_day_ratio={w42.cand_day/g.cand_day.median():.4f}")

print("\n== SUPPLY RANK of W42 inside band (pct_le) ==")
for col in ["share", "r_low", "LU_U_day", "LU_U_rate", "LU_main_day", "LU_main_fresh_day", "cand_day", "low_share_U", "rpLow_mean"]:
    v = band[col].to_numpy(); x = float(w42[col])
    print(f"BANDPCT {col} W42={x:.6f} pct_le={100*(v<=x).mean():.2f} band_med={np.median(v):.6f} n={len(v)}")

checks2 = [("band_groups_partition_q", int((band.grp_q == 'LOW_Q1').sum() + (band.grp_q == 'REST_Q234').sum()) == len(band)),
           ("band_groups_partition_le", int((band.grp_le == 'LOW_LE_W42').sum() + (band.grp_le == 'ABOVE_W42').sum()) == len(band)),
           ("w42_in_band_low", bool(((band.wk == '2026-W42') & (band.grp_le == 'LOW_LE_W42')).any())),
           ("yearcount_band_sum", int(sum((band.year == y).sum() for y in years)) == len(band)),
           ("weekly_days_sum", int(WK.days.sum()) == len(D)),
           ("share_bounds", bool(WK.share.between(0, 1).all()))]
for n, ok in checks2: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _, ok in checks2)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; band/groups are accounting description of historical peers, not causal, no threshold selection; no returns/pass claim; paper only.")
