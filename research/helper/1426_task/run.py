#!/usr/bin/env python3
"""1426 市值代理阶跃时点对齐 (diagnostic/registry only, paper, no orders).

Reuses 1421 definitions exactly: helper981 Panel (helper942
cache_full5_v3_ext + bs_aligned_v3_ext) + turn_aligned_v3_ext;
mask = main & traded & finite AMT & finite turn & turn>0 & V>0;
imp = V/(turn/100); cap = AMT/(turn/100); window 2024-01-01..2026-12-08,
cnt>=400, CV = std/median (ddof=0); right tail CV>0.18.
Max step per stock = argmax |dlog imp| over adjacent window days; its date
is the arrival day (second day of the pair). Quintile misclassification
follows 1421: daily universe main & traded & ~ISST & Cf>=3 & finite cap &
finite cap2, cap2 = Cf*median(imp over full window) (lookahead, diagnostic
only, NOT point-in-time, external float shares unverified); also cap20 =
trailing 20d median of cap ending t-1 (1408-style per 1421), same universe
plus finite cap20. Relative-time buckets and post-step registry bins are
fixed descriptive bins stated in code, not searched/optimised.
Trials: 1 descriptive diagnostic, 0 new parameters searched.
Offline local npz only."""
import importlib.util, os, warnings
from collections import Counter
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
p = eng.Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
              os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
turn = np.load(os.path.expanduser(
    "~/workspace/helper942/turn_aligned_v3_ext.npz"))["turn"].astype(float)
assert turn.shape == p.C.shape

mask = p.main[None, :] & p.traded & np.isfinite(p.AMT) & np.isfinite(turn) \
    & (turn > 0) & (p.V > 0)
imp = np.where(mask, p.V / (turn / 100.0), np.nan)
cap = np.where(mask, p.AMT / (turn / 100.0), np.nan)
sel = [i for i, d in enumerate(p.days) if "2024-01-01" <= d <= "2026-12-08"]
sub = imp[sel]
cnt = np.isfinite(sub).sum(0)
med = np.nanmedian(sub, axis=0)
cv = np.nanstd(sub, axis=0) / med
ok = cnt >= 400
right = ok & (cv > 0.18)
non = ok & (cv <= 0.18)
print(f"FUNNEL1426 panel_days={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} "
      f"main={int(p.main.sum())} window={p.days[sel[0]]}..{p.days[sel[-1]]} "
      f"ndays={len(sel)} ok_cnt_ge400={int(ok.sum())} right_cv_gt018={int(right.sum())} "
      f"right_share={right.sum()/ok.sum():.6f} non={int(non.sum())}")

# ---- max step per right-tail stock ----
dl = np.diff(np.log(sub), axis=0)          # dl[k] = log imp[k+1]-log imp[k]
adl = np.abs(dl)
big_k = np.nanargmax(np.where(np.isfinite(adl), adl, -np.inf), axis=0)
big_signed = dl[big_k, np.arange(p.N)]
big_abs = adl[big_k, np.arange(p.N)]
step_t = np.array([sel[k + 1] for k in big_k])      # global panel index, arrival day
step_date = np.array([p.days[t] for t in step_t])
ridx = np.where(right)[0]
print(f"STEP1426 right_n={len(ridx)} bigstep_gt018={int((big_abs[ridx]>0.18).sum())} "
      f"up_gt018={int((big_signed[ridx]>0.18).sum())} "
      f"down_lt_m018={int((big_signed[ridx]<-0.18).sum())} "
      f"abs_med={np.median(big_abs[ridx]):.6f} abs_p25={np.percentile(big_abs[ridx],25):.6f} "
      f"abs_p75={np.percentile(big_abs[ridx],75):.6f}")
sd = sorted(step_date[ridx])
for q in (0, 10, 25, 50, 75, 90, 100):
    print(f"STEPDATE1426 q{q}={sd[min(len(sd)-1, int(round(q/100*(len(sd)-1))))]}")
for y in ("2024", "2025", "2026"):
    n = int(sum(d[:4] == y for d in step_date[ridx]))
    print(f"STEPYEAR1426 year={y} n={n} share={n/len(ridx):.6f}")
months = Counter(d[:7] for d in step_date[ridx])
tot_m = sum(months.values())
hhi = sum((c / tot_m) ** 2 for c in months.values())
top = months.most_common()
for rank in (1, 3, 6, 12):
    print(f"STEPMONTH1426 top{rank}_share={sum(c for _,c in top[:rank])/tot_m:.6f}")
print(f"STEPMONTH1426 n_months_with_step={len(months)} hhi={hhi:.6f} "
      f"uniform_hhi_36m={1/36:.6f} max_month={top[0][0]} max_n={top[0][1]} "
      f"max_share={top[0][1]/tot_m:.6f}")
for m, c in sorted(months.items()):
    print(f"STEPMONTH1426 month={m} n={c} share={c/tot_m:.6f}")
# non-right control: max-step year distribution (labelled control, same def)
nidx = np.where(non)[0]
for y in ("2024", "2025", "2026"):
    n = int(sum(d[:4] == y for d in step_date[nidx]))
    print(f"STEPYEAR1426_CTRL non year={y} n={n} share={n/len(nidx):.6f} "
          f"bigstep_gt018_share={(big_abs[nidx]>0.18).mean():.6f}")

# ---- quintile misclassification, pooled right/non stock-days with time tags ----
cap2 = p.Cf * med[None, :]
cap20 = pd.DataFrame(cap).rolling(20, min_periods=10).median().shift(1).values

def quintiles(vals):
    o = np.argsort(np.argsort(vals, kind="stable"), kind="stable")
    return np.minimum(o * 5 // len(vals), 4)

def collect(xmat, label):
    rec = {"right": [], "non": []}   # (t, stock, qdiff_signed)
    ndays = 0
    for t in range(sel[0], sel[-1] + 1):
        m = p.main & p.traded[t] & ~p.ISST[t] & (p.Cf[t] >= 3) \
            & np.isfinite(xmat[t]) & np.isfinite(cap2[t])
        idx = np.where(m)[0]
        if len(idx) < 500:
            continue
        ndays += 1
        qd = quintiles(xmat[t][idx]).astype(int) - quintiles(cap2[t][idx]).astype(int)
        for gname, g in (("right", right), ("non", non)):
            s = g[idx]
            rec[gname].append(np.column_stack(
                [np.full(s.sum(), t), idx[s], qd[s]]))
    out = {}
    for gname in rec:
        a = np.vstack(rec[gname]).astype(int)
        out[gname] = a
        d = np.abs(a[:, 2])
        print(f"QUINT1426 {label} group={gname} ndays={ndays} stock_days={len(a)} "
              f"same_rate={(d==0).mean():.6f} diff1_rate={(d==1).mean():.6f} "
              f"diff_ge2_rate={(d>=2).mean():.6f}")
    return out

for xmat, label in ((cap, "cap_daily"), (cap20, "cap20med_1408style")):
    rec = collect(xmat, label)
    a = rec["right"]; d = np.abs(a[:, 2])
    dates = np.array([p.days[t] for t in a[:, 0]])
    # by calendar year (right + non control rates)
    for gname in ("right", "non"):
        aa = rec[gname]; dd = np.abs(aa[:, 2])
        dt = np.array([p.days[t] for t in aa[:, 0]])
        for y in ("2024", "2025", "2026"):
            s = np.array([x[:4] == y for x in dt])
            print(f"MISYEAR1426 {label} group={gname} year={y} stock_days={int(s.sum())} "
                  f"diff_ge1_rate={(dd[s]>=1).mean():.6f} diff_ge2_rate={(dd[s]>=2).mean():.6f} "
                  f"share_of_group_diffge2={int((dd[s]>=2).sum())/max(int((dd>=2).sum()),1):.6f}")
    # monthly concentration of right diff>=2 counts
    mm = Counter(dates[d >= 2].astype(object))
    mm = Counter(x[:7] for x in dates[d >= 2])
    tot2 = int((d >= 2).sum())
    topm = mm.most_common()
    hhi_m = sum((c / tot2) ** 2 for c in mm.values()) if tot2 else float("nan")
    print(f"MISMONTH1426 {label} right diff_ge2_total={tot2} n_months={len(mm)} "
          f"hhi={hhi_m:.6f} top1_share={topm[0][1]/tot2:.6f} top1_month={topm[0][0]} "
          f"top3_share={sum(c for _,c in topm[:3])/tot2:.6f} "
          f"top6_share={sum(c for _,c in topm[:6])/tot2:.6f} "
          f"top12_share={sum(c for _,c in topm[:12])/tot2:.6f}")
    for m, c in topm[:6]:
        print(f"MISMONTH1426 {label} top month={m} diff_ge2_n={c} share={c/tot2:.6f}")
    # relative to own max-step arrival day (trading-day offset in panel)
    rel = a[:, 0] - step_t[a[:, 1]]
    edges = [(-10**9, -60, "rel_lt_m60"), (-60, -20, "rel_m60_m21"),
             (-20, 0, "rel_m20_m1"), (0, 20, "rel_0_19"),
             (20, 60, "rel_20_59"), (60, 10**9, "rel_ge60")]
    for lo, hi, lab in edges:
        s = (rel >= lo) & (rel < hi)
        if s.sum() == 0:
            print(f"MISREL1426 {label} bucket={lab} stock_days=0")
            continue
        print(f"MISREL1426 {label} bucket={lab} stock_days={int(s.sum())} "
              f"share_stock_days={s.mean():.6f} diff_ge1_rate={(d[s]>=1).mean():.6f} "
              f"diff_ge2_rate={(d[s]>=2).mean():.6f} "
              f"share_of_diffge2={int((d[s]>=2).sum())/tot2:.6f} "
              f"qdiff_mean={a[s,2].mean():.6f}")
    for lab, s in (("before_step", rel < 0), ("on_or_after_step", rel >= 0)):
        print(f"MISREL1426 {label} bucket={lab} stock_days={int(s.sum())} "
              f"diff_ge2_rate={(d[s]>=2).mean():.6f} "
              f"share_of_diffge2={int((d[s]>=2).sum())/tot2:.6f} "
              f"qdiff_mean={a[s,2].mean():.6f}")

# ---- post-step cap usability registry (internal stability only) ----
rows = []
for i in ridx:
    k = big_k[i]                       # arrival position in window = k+1
    pre, post = sub[:k + 1, i], sub[k + 1:, i]
    pre, post = pre[np.isfinite(pre)], post[np.isfinite(post)]
    after_dl = dl[k + 1:, i]           # moves strictly after arrival day
    after_dl = after_dl[np.isfinite(after_dl)]
    cv_post = post.std() / np.median(post) if len(post) >= 2 else np.nan
    cv_pre = pre.std() / np.median(pre) if len(pre) >= 2 else np.nan
    rows.append(dict(i=i, n_pre=len(pre), n_post=len(post), cv_pre=cv_pre,
                     cv_post=cv_post,
                     further18=int((np.abs(after_dl) > 0.18).sum()),
                     further05=int((np.abs(after_dl) > 0.05).sum()),
                     max_after=float(np.abs(after_dl).max()) if len(after_dl) else np.nan,
                     level_ratio=float(np.median(post) / np.median(pre))
                     if len(pre) and len(post) else np.nan))
R = pd.DataFrame(rows)
print(f"POST1426 right_n={len(R)} n_post_med={R.n_post.median():.1f} "
      f"n_post_p10={R.n_post.quantile(0.10):.1f} n_post_p90={R.n_post.quantile(0.90):.1f} "
      f"n_post_lt20={int((R.n_post<20).sum())} n_post_lt60={int((R.n_post<60).sum())} "
      f"n_pre_med={R.n_pre.median():.1f}")
print(f"POST1426 cv_post_med={R.cv_post.median():.6f} cv_post_p75={R.cv_post.quantile(0.75):.6f} "
      f"cv_post_p90={R.cv_post.quantile(0.90):.6f} cv_pre_med={R.cv_pre.median():.6f} "
      f"level_ratio_post_pre_med={R.level_ratio.median():.6f} "
      f"level_ratio_p25={R.level_ratio.quantile(0.25):.6f} "
      f"level_ratio_p75={R.level_ratio.quantile(0.75):.6f}")
print(f"POST1426 further_step18_ge1={int((R.further18>=1).sum())} "
      f"further_step18_share={(R.further18>=1).mean():.6f} "
      f"further_step05_ge1={int((R.further05>=1).sum())} "
      f"max_after_med={R.max_after.median():.6f} max_after_p90={R.max_after.quantile(0.90):.6f}")
# fixed registry bins: length vs cap20 window (20d) and further 0.18 step (1421 threshold)
catA = (R.n_post >= 20) & (R.further18 == 0)
catB = (R.n_post >= 20) & (R.further18 >= 1)
catC = R.n_post < 20
for lab, s in (("A_post_ge20_no_further18", catA), ("B_post_ge20_further18", catB),
               ("C_post_lt20_insufficient", catC)):
    sub_r = R[s]
    print(f"REGISTRY1426 cat={lab} n={int(s.sum())} share={s.mean():.6f} "
          f"cv_post_med={sub_r.cv_post.median() if len(sub_r) else float('nan'):.6f} "
          f"n_post_med={sub_r.n_post.median() if len(sub_r) else float('nan'):.1f}")
# cap20 contamination window: first 20 trading days from arrival (rel 0..19)
# already in MISREL rel_0_19 for cap20med; restate share of right stock-days
print("NOTE1426 cap_daily reflects new imp level from arrival day by construction "
      "(cap=AMT/(turn/100)); cap20 trailing median mixes pre/post levels for up to "
      "20 trading days after arrival; post-step internal stability does NOT verify "
      "external float shares (unverified); cap2/right label use full window "
      "(lookahead, diagnostic only, not PIT); max-step date is arrival day of the "
      "largest |dlog imp| pair, cause (share change/split/data) unverified; "
      "diagnostic/registry only, no candidate, paper only, no orders")
print("TRIALS1426 trials=1 descriptive; 0 parameters searched; thresholds 0.18/20d "
      "inherited from 1421/1408-style definitions, relative buckets fixed descriptive")
print("DONE1426")
