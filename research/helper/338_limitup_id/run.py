#!/usr/bin/env python3
"""338: limit-up 'unbuyable' identification - daily-line rules vs minute/seal proxy.

Estimand (pre-declared): after the FIRST intraday touch of the limit-up price,
could a buyer still get filled in an opened window? Minute proxy truth from
helper-35 minute extraction (HF vessel888 1-min bars, helper-301/302 scope):
  truth_k1 unbuyable := lu_open_min == 0   (never opened after first touch)
  truth_k5 unbuyable := lu_open_min <  5   (opened <5 min; helper-35 conservative
                                            executable window)
  lu_open_min = minutes after first touch with low < limit_up-0.001.
  NOTE: minutes BEFORE first touch are not counted, so this is 'buyable after
  it first seals', not 'was ever buyable that day'. Queue position / seal fund
  are NOT observed locally (helper-302: zt_pool seal fields only 2026-12-09/10,
  zero overlap with this sample) -> truth is a proxy, labelled as such.

Daily-line rules predicting 'unbuyable' (all pre-declared, no search; 8 rules):
  D1_seal_close     close return >= +9.5%                 (common backtest rule)
  D2_touch          high/prev_close-1 >= +9.5%            (touched = unbuyable)
  D3_oneword_daily  seal_close & (H-L)/prev_close <= 0.001
  D4_open_limit_seal open/prev_close-1 >= +9.5% & seal_close
  D5_lowgap_1pct    seal_close & L/C-1 >= -0.01
  D6_amp_2pct       seal_close & (H-L)/prev_close <= 0.02
  D7_amp_5pct       seal_close & (H-L)/prev_close <= 0.05
  D8_seal_at_high   return>=+9.5% & C>=H*0.999 (helper-35 lu_seal_close)
Universes: (a) minute lu_touch_min>0 covered stock-days [primary],
(b) seal-close subset, (c) all covered. Sample is helper-35 target stock-days
(W4 signal/entry/exit + cold seed0 touch days) - ENRICHED, not all-market;
rates do not extrapolate to all limit-up days without reweighting (unverified).
Trials: 8 fixed rules x 2 truth thresholds x 3 universes, descriptive only.
No new crawling, no orders, no parameter search.
"""
import os, glob, json
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace")
H35 = f"{W}/goals/goal-4/hidden_files/helper-35/35_limit_fill/results"

# ---------- local minute / seal data inventory ----------
hf_top = glob.glob(f"{W}/expert-lane-B/hfdata/*.parquet")
hf_nested = glob.glob(f"{W}/expert-lane-B/hfdata/data/stock_1m/**/*.parquet", recursive=True)
hf_all = glob.glob(f"{W}/expert-lane-B/hfdata/**/*.parquet", recursive=True)
print(f"INVENTORY hf_parquet total={len(hf_all)} top={len(hf_top)} nested_stock_1m={len(hf_nested)} "
      f"bytes={sum(os.path.getsize(p) for p in hf_all)} (per-stock 1-min files, not full market; "
      f"pyarrow absent in this env -> contents not re-read here, UNVERIFIED beyond helper-35/301 extracts)")
for p in [f"{H35}/minute_limit_extract.csv", f"{H35}/limit_day_detail.csv",
          f"{W}/goals/goal-4/hidden_files/helper-119/119_w4_slip/results/minute_extract.csv"]:
    print(f"INVENTORY {p.split('hidden_files/')[1]} exists={os.path.exists(p)} bytes={os.path.getsize(p) if os.path.exists(p) else 0}")
zt = sorted(glob.glob(f"{W}/ashare-data/research/data/zt_pool_*.parquet"))
print(f"INVENTORY zt_pool_seal_files={[os.path.basename(p) for p in zt]} "
      f"(seal_fund/first_seal_time schema per helper-302; only 2026-12-09/10, after sample end -> "
      f"seal-fund calibration IMPOSSIBLE locally, UNVERIFIED)")

det = pd.read_csv(f"{H35}/limit_day_detail.csv")
mex = pd.read_csv(f"{H35}/minute_limit_extract.csv")
cov = det[det.covered == 1].copy(); unc = det[det.covered == 0]
print(f"SAMPLE target_stock_days={len(det)} covered={len(cov)} uncovered={len(unc)} "
      f"covered_range={cov.date.min()}..{cov.date.max()} covered_syms={cov.sym.nunique()}")
print(f"UNCOVERED range={unc.date.min()}..{unc.date.max()} after_2026-08-07={int((unc.date>'2026-08-07').sum())} "
      f"on_or_before={unc[unc.date<='2026-08-07'][['sym','date']].values.tolist()} (HF end 2026-08-07 per helper-301/35)")
print("LABELS covered", cov.labels.str.split(';').explode().value_counts().to_dict())
# consistency detail vs minute extract
j = cov.merge(mex[['sym','date','lu_open_min','lu_sealed_min','lu_first_touch_idx','lu_sealed_vol_share']],
              on=['sym','date'], suffixes=('','_mex'), how='left')
print(f"CONSISTENCY minute_extract_join={j.lu_open_min_mex.notna().sum()}/{len(j)} "
      f"open_min_match={bool((j.lu_open_min==j.lu_open_min_mex).all())}")

# ---------- daily panel join ----------
d = np.load(f"{W}/18w-work/data/cache_full5_v2.npz", allow_pickle=True)
O,C,H,L,V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/18w-work/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); T,N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
didx = {x:i for i,x in enumerate(days)}; sidx = {s:i for i,s in enumerate(syms)}
rows = []
for _, r in cov.iterrows():
    t, i = didx[r.date], sidx[r.sym]; pc = C[t-1,i]
    rows.append(dict(o_gap=O[t,i]/pc-1, h_gap=H[t,i]/pc-1, l_gap_c=L[t,i]/C[t,i]-1,
                     amp=(H[t,i]-L[t,i])/pc, daily_r_panel=C[t,i]/pc-1, isST_panel=bool(ISST[t,i]),
                     prev_close_panel=pc))
cov = pd.concat([cov.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
print(f"JOIN daily_r_match_max_abs_diff={float((cov.daily_r-cov.daily_r_panel).abs().max()):.6f} "
      f"D1_vs_D8_diff_days={int((cov.lu_seal_close!=(cov.daily_r_panel>=0.095).astype(int)).sum())} "
      f"isST_covered={int(cov.isST_panel.sum())}")

# ---------- rules & truth ----------
cov['D1_seal_close'] = cov.daily_r_panel >= 0.095
cov['D2_touch'] = cov.h_gap >= 0.095
cov['D3_oneword_daily'] = cov.D1_seal_close & (cov.amp <= 0.001)
cov['D4_open_limit_seal'] = (cov.o_gap >= 0.095) & cov.D1_seal_close
cov['D5_lowgap_1pct'] = cov.D1_seal_close & (cov.l_gap_c >= -0.01)
cov['D6_amp_2pct'] = cov.D1_seal_close & (cov.amp <= 0.02)
cov['D7_amp_5pct'] = cov.D1_seal_close & (cov.amp <= 0.05)
cov['D8_seal_at_high'] = cov.lu_seal_close.astype(bool)
RULES = [c for c in cov.columns if c[:2] in ('D1','D2','D3','D4','D5','D6','D7','D8')]
touch = cov[cov.lu_touch_min > 0].copy()
print(f"FUNNEL covered={len(cov)} minute_touch={len(touch)} seal_close={int(cov.D1_seal_close.sum())} "
      f"touch_and_seal={int((touch.D1_seal_close).sum())} daily_touch_D2={int(cov.D2_touch.sum())}")
print(f"TRUTH touch_universe k1_unbuyable(open=0)={int((touch.lu_open_min==0).sum())}/{len(touch)}="
      f"{(touch.lu_open_min==0).mean():.4f} k5_unbuyable(open<5)={int((touch.lu_open_min<5).sum())}/{len(touch)}="
      f"{(touch.lu_open_min<5).mean():.4f} open_min_median={touch.lu_open_min.median():.1f} "
      f"oneword_lu_minute={int(touch.oneword_lu.sum())}")

def confusion(df, pred_col, truth):
    p = df[pred_col].astype(bool); y = truth.astype(bool)
    tp = int((p & y).sum()); fp = int((p & ~y).sum()); fn = int((~p & y).sum()); tn = int((~p & ~y).sum())
    n = len(df)
    return dict(n=n, pred_pos=int(p.sum()), truth_pos=int(y.sum()), TP=tp, FP=fp, FN=fn, TN=tn,
                err_rate=round((fp+fn)/n,4) if n else None,
                fp_share_of_pred=round(fp/(tp+fp),4) if tp+fp else None,
                fn_share_of_truth=round(fn/(tp+fn),4) if tp+fn else None,
                precision=round(tp/(tp+fp),4) if tp+fp else None,
                recall=round(tp/(tp+fn),4) if tp+fn else None)

for uname, df in [('touch', touch), ('seal_close', cov[cov.D1_seal_close]), ('all_covered', cov)]:
    for kname, truth in [('k1', df.lu_open_min == 0), ('k5', df.lu_open_min < 5)]:
        # in all_covered, non-touch days: open_min=0 by construction but never sealed ->
        # truth must require touch, else trivially mislabelled; fix explicitly:
        if uname != 'touch':  # non-touch days: open_min=0 by construction, not unbuyable
            truth = (df.lu_touch_min > 0) & truth
        for rule in RULES:
            print(f"CONF universe={uname} truth={kname} rule={rule} " +
                  json.dumps(confusion(df, rule, truth)))

# D1 by year (primary universe, both truths)
touch['yr'] = touch.date.str[:4].astype(int)
for y, g in touch.groupby('yr'):
    print(f"YEAR {y} touch_n={len(g)} seal_close={int(g.D1_seal_close.sum())} "
          f"k1_unbuyable={int((g.lu_open_min==0).sum())} k5_unbuyable={int((g.lu_open_min<5).sum())} "
          f"D1_err_k1={confusion(g,'D1_seal_close',g.lu_open_min==0)['err_rate']} "
          f"D1_err_k5={confusion(g,'D1_seal_close',g.lu_open_min<5)['err_rate']} "
          f"open_min_median={g.lu_open_min.median():.1f}")

# minute seal-proxy sanity: sealed minutes / open volume share by truth class
jj = touch.merge(mex[['sym','date','lu_sealed_vol_share','lu_first_touch_idx']],
                 on=['sym','date'], how='left')
for kname, y in [('k1', jj.lu_open_min==0), ('k5', jj.lu_open_min<5)]:
    for cls, g in [('unbuyable', jj[y]), ('buyable', jj[~y])]:
        print(f"SEALPROXY truth={kname} class={cls} n={len(g)} sealed_min_median={g.lu_sealed_min.median():.1f} "
              f"sealed_vol_share_median={g.lu_sealed_vol_share.median():.4f} "
              f"open_vol_share_median={g.lu_open_vol_share.median():.4f} "
              f"first_touch_idx_median={g.lu_first_touch_idx.median():.1f} amp_median={g.amp.median():.4f}")

# ---------- full-market daily prevalence (context only, no minute truth) ----------
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
t0, t1 = didx["2021-01-04"], didx["2026-11-30"]
elig = np.zeros_like(valid)
elig[t0:t1] = main & valid[t0:t1] & ~ISST[t0:t1] & (Cf[t0:t1] >= 3)
seal = elig & (R >= 0.095)
with np.errstate(invalid='ignore', divide='ignore'):
    amp_all = (H-L)/np.vstack([np.full((1,N),np.nan), Cf[:-1]])
    ogap_all = O/np.vstack([np.full((1,N),np.nan), Cf[:-1]])-1
print(f"MARKET_DAILY 2021-01-04..2026-11-30 elig_stock_days={int(elig.sum())} seal_close={int(seal.sum())} "
      f"seal_share_of_elig={seal.sum()/elig.sum():.4f} oneword_daily_amp<=0.001={int((seal&(amp_all<=0.001)).sum())} "
      f"open_limit_seal={int((seal&(ogap_all>=0.095)).sum())} amp<=0.02_seal={int((seal&(amp_all<=0.02)).sum())} "
      f"amp<=0.05_seal={int((seal&(amp_all<=0.05)).sum())} "
      f"(minute truth covers {len(touch)} enriched touch days only; market misjudgement rate UNVERIFIED)")

print("GAP seal_fund/first_seal_time/open_times: no overlap sample (2026-12-09/10 only) -> UNVERIFIED; "
      "queue position & auction fill: no local data -> UNVERIFIED; post-2026-08-07 minute: absent -> UNVERIFIED")
print("TRIALS 8 fixed daily rules x 2 truth thresholds x 3 universes, descriptive, no parameter search")
print("DONE 338")
