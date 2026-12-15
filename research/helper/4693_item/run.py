#!/usr/bin/env python3
"""4693: 448 scaled-code list & adjustment-factor reconstruction feasibility (续4686).
Only quantifies feasibility; does NOT modify historical close or any conclusion.
vwap = amount/volume (raw-price proxy, 未核实 as exact raw close); r = vwap/close.
If close is forward-adjusted by cumulative factor k, r ~= k * (vwap/raw_close).
"""
import numpy as np
import pandas as pd
from pathlib import Path

DATA = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUTDIR = Path(__file__).resolve().parent

df = pd.read_csv(DATA, dtype={"code": str})
print(f"[funnel] total rows={len(df)} codes={df.code.nunique()} "
      f"date {df.date.min()}..{df.date.max()} cols={list(df.columns)}")
df["vwap"] = df.amount / df.volume
df["r"] = df.vwap / df.close
valid = df.amount.notna() & (df.volume > 0) & (df.close > 0)
print(f"[funnel] valid r (amount non-null, volume>0, close>0)={valid.sum()} "
      f"({valid.mean():.4%}); amount NaN={df.amount.isna().sum()} "
      f"volume NaN/<=0={(df.volume.isna() | (df.volume <= 0)).sum()} isST NaN={df.isST.isna().sum()}")

mis = df[valid & (df.close < 3) & (df.vwap >= 3)].copy()
codes448 = sorted(mis.code.unique())
print(f"[funnel] mis-filtered close<3 & vwap>=3: rows={len(mis)} codes={len(codes448)} "
      f"r median={mis.r.median():.4f} q25={mis.r.quantile(.25):.4f} q75={mis.r.quantile(.75):.4f} "
      f"max={mis.r.max():.4f}  (4686 anchor: 6597 rows / 448 codes / median 2.0146)")
sub = df[df.code.isin(codes448)].copy()
sub_v = sub[valid.loc[sub.index]].copy()
print(f"[funnel] 448 codes all rows={len(sub)} valid-r rows={len(sub_v)} "
      f"amount NaN={sub.amount.isna().sum()} ({sub.amount.isna().mean():.4%}) "
      f"source={sub.source.value_counts().to_dict()}")

# ---- 448 classification by mis-row r median ----
g = mis.groupby("code").agg(mis_n=("r", "size"), mis_r_med=("r", "median"),
                            mis_first=("date", "min"), mis_last=("date", "max"))
def cls(x):
    return "borderline<1.05" if x < 1.05 else ("mild1.05-1.2" if x < 1.2 else "scaled>=1.2")
g["class"] = g.mis_r_med.map(cls)
print("\n[class] by mis-row r median (borderline=intraday noise near 3 yuan, not scaling evidence):")
for c, s in g.groupby("class"):
    print(f"  {c}: codes={len(s)} mis_rows={s.mis_n.sum()} ({s.mis_n.sum()/len(mis):.4%} of mis rows)")
for th in (1.05, 1.1, 1.2, 1.5, 2, 5, 10):
    s = g[g.mis_r_med >= th]
    print(f"  mis_r_med>={th}: codes={len(s)} mis_rows={s.mis_n.sum()}")
print(f"  mis rows concentrated: top5 codes share={g.mis_n.nlargest(5).sum()/len(mis):.4%} "
      f"top10={g.mis_n.nlargest(10).sum()/len(mis):.4%}; codes with mis_n=1: {(g.mis_n==1).sum()}, "
      f"mis_n<=5: {(g.mis_n<=5).sum()}")

# ---- ladder clustering: distance of r to simple grids ----
def ladder(s, label):
    print(f"\n[ladder] {label}: rows={len(s)} codes={s.code.nunique()} r median={s.r.median():.4f}")
    grids = {"int k": s.r.round(), "half k/2": (s.r * 2).round() / 2,
             "tenth k/10": (s.r * 10).round() / 10}
    for tol in (0.005, 0.01, 0.02, 0.05):
        parts = [f"{name}={(((s.r - t).abs() / s.r) <= tol).mean():.4%}"
                 for name, t in grids.items()]
        print(f"  rel tol {tol:.1%}: " + " ".join(parts))
    top = s.r.round(1).value_counts().head(12)
    print("  r rounded to 0.1 top centers: " +
          ", ".join(f"{k}:{v}" for k, v in top.items()))
    print("  note: close/vwap vs 1/k is the same relative distance; tenth grid at 5% tol "
          "is near-trivial for large r (grid spacing 0.1 << r), not evidence.")

ladder(mis, "all mis rows")
ladder(mis[mis.r >= 1.2], "mis rows r>=1.2 (scaled subset)")
ladder(sub_v[sub_v.r >= 1.2], "448 codes all rows r>=1.2")
ladder(mis[mis.r >= 2], "mis rows r>=2")

# noise floor from borderline codes (r should be ~1 if unscaled)
bord = g[g["class"] == "borderline<1.05"].index
bs = sub_v[sub_v.code.isin(bord)]
print(f"\n[noise floor] borderline codes={len(bord)} all valid rows={len(bs)}: "
      f"|r-1| median={(bs.r-1).abs().median():.4%} p90={(bs.r-1).abs().quantile(.9):.4%} "
      f"p99={(bs.r-1).abs().quantile(.99):.4%}  <- vwap/raw-close intraday noise scale (proxy, 未核实)")

# scaled universe beyond the 448 (threshold-selected subset caveat)
big = df[valid & (df.r >= 1.2)].groupby("code").size()
print(f"[caveat] whole file codes with >=20 rows r>=1.2: {(big >= 20).sum()} "
      f"(in 448: {sum(c in codes448 for c in big[big>=20].index)}); "
      f"448 is a close<3-selected subset, NOT the full scaled universe")

# ---- per-code segmentation of log r (binary segmentation on mean, min seg 20) ----
def segment(logr, min_len=20, min_shift=0.03, max_seg=12):
    segs = [(0, len(logr))]
    while len(segs) < max_seg:
        best = None
        for a, b in segs:
            if b - a < 2 * min_len:
                continue
            x = logr[a:b]
            c = np.cumsum(x)
            n = len(x)
            left_mean = c[min_len - 1:n - min_len] / np.arange(min_len, n - min_len + 1)
            right_mean = (c[-1] - c[min_len - 1:n - min_len]) / np.arange(n - min_len, min_len - 1, -1)
            d = np.abs(left_mean - right_mean)
            i = int(np.argmax(d))
            if best is None or d[i] > best[0]:
                best = (d[i], a, b, a + min_len + i)
        if best is None or best[0] < min_shift:
            break
        _, a, b, s = best
        segs.remove((a, b)); segs += [(a, s), (s, b)]; segs.sort()
    return segs

rows, seg_rows = [], []
for code, s_all in sub.groupby("code"):
    s = s_all[valid.loc[s_all.index]].sort_values("date")
    r = s.r.to_numpy(); dates = s.date.to_numpy()
    segs = segment(np.log(r)) if len(r) >= 40 else [(0, len(r))]
    seg_info = []
    for a, b in segs:
        seg = r[a:b]
        med = float(np.median(seg))
        iqr_rel = float((np.quantile(seg, .75) - np.quantile(seg, .25)) / med)
        seg_info.append(dict(code=code, seg_start=dates[a], seg_end=dates[b - 1], n=b - a,
                             r_med=med, iqr_rel=iqr_rel))
    seg_rows += seg_info
    scaled = [x for x in seg_info if x["r_med"] >= 1.2]
    scaled_n = sum(x["n"] for x in scaled)
    w_iqr = (sum(x["iqr_rel"] * x["n"] for x in scaled) / scaled_n) if scaled_n else np.nan
    steps = [abs(np.log(seg_info[i + 1]["r_med"] / seg_info[i]["r_med"]))
             for i in range(len(seg_info) - 1)]
    dl = np.abs(np.diff(np.log(r))) if len(r) > 1 else np.array([])
    cov = len(s) / len(s_all)
    if not scaled:
        feas = "no-scaled-segment(r~1,无需重建)"
    elif cov >= 0.95 and scaled_n >= 60 and min(x["n"] for x in scaled) >= 20 \
            and w_iqr <= 0.04 and len(segs) <= 6:
        feas = "A-approx-rebuildable"
    elif cov >= 0.90 and scaled_n >= 20 and w_iqr <= 0.06:
        feas = "B-marginal"
    else:
        feas = "C-not-rebuildable/证据不足"
    rows.append(dict(
        code=code, mis_n=int(g.loc[code, "mis_n"]), mis_first=g.loc[code, "mis_first"],
        mis_last=g.loc[code, "mis_last"], mis_r_med=float(g.loc[code, "mis_r_med"]),
        **{"class": g.loc[code, "class"]},
        all_rows=len(s_all), valid_rows=len(s), amount_cov=cov,
        date_first=s_all.date.min(), date_last=s_all.date.max(),
        r_med_all=float(np.median(r)), n_segments=len(segs),
        max_seg_r_med=max(x["r_med"] for x in seg_info),
        scaled_seg_rows=scaled_n, scaled_segs=len(scaled),
        w_iqr_scaled=w_iqr, max_step_log=max(steps) if steps else 0.0,
        daily_steps_gt5pct=int((dl > np.log(1.05)).sum()),
        daily_steps_gt20pct=int((dl > np.log(1.2)).sum()),
        last_seg_r_med=seg_info[-1]["r_med"],
        splice_to_1=bool(scaled and seg_info[-1]["r_med"] < 1.05 and len(segs) > 1),
        feasibility=feas))
codes_df = pd.DataFrame(rows).sort_values(["mis_r_med"], ascending=False)
segs_df = pd.DataFrame(seg_rows)
codes_df.to_csv(OUTDIR / "codes448.csv", index=False)
segs_df.to_csv(OUTDIR / "segments448.csv", index=False)
print(f"\n[codes448.csv] rows={len(codes_df)} segments total={len(segs_df)}")
print("[feasibility] " + codes_df.feasibility.value_counts().to_dict().__str__())
sc = codes_df[codes_df.scaled_seg_rows > 0]
print(f"[scaled codes] codes with a scaled segment (seg r_med>=1.2)={len(sc)} "
      f"scaled-seg rows={sc.scaled_seg_rows.sum()} splice-to-r~1 at end={sc.splice_to_1.sum()} codes")
print(f"  segments per scaled code: median={sc.n_segments.median():.1f} max={sc.n_segments.max()}; "
      f"weighted within-seg IQR/r_med: median={sc.w_iqr_scaled.median():.4%} "
      f"p90={sc.w_iqr_scaled.quantile(.9):.4%}")
print(f"  amount coverage scaled codes: min={sc.amount_cov.min():.4%} "
      f"codes <95%={(sc.amount_cov < .95).sum()} codes <90%={(sc.amount_cov < .90).sum()}")
print("  top scaled codes (code mis_n mis_r_med segs max_seg_r w_iqr feas):")
for _, x in sc.nlargest(12, "mis_n").iterrows():
    print(f"    {x.code} mis_n={x.mis_n} mis_r_med={x.mis_r_med:.4f} segs={x.n_segments} "
          f"max_seg_r={x.max_seg_r_med:.4f} w_iqr={x.w_iqr_scaled:.4%} {x.feasibility}")

# segment-median ladder (noise averaged out: the real simple-factor test)
ss = segs_df[(segs_df.r_med >= 1.2) & (segs_df.n >= 20)]
print(f"\n[segment ladder] scaled segments n>=20: {len(ss)} from {ss.code.nunique()} codes, "
      f"rows={ss.n.sum()}")
for name, t in [("int", ss.r_med.round()), ("half", (ss.r_med * 2).round() / 2),
                ("tenth", (ss.r_med * 10).round() / 10)]:
    for tol in (0.005, 0.01, 0.02):
        w = ss.loc[((ss.r_med - t).abs() / ss.r_med) <= tol, "n"].sum() / ss.n.sum()
        print(f"  {name} tol {tol:.1%}: segments {(((ss.r_med-t).abs()/ss.r_med)<=tol).mean():.4%} "
              f"row-weighted {w:.4%}")
print("  segment r_med values (sorted): " +
      ", ".join(f"{v:.3f}(n={n})" for v, n in zip(ss.sort_values('r_med').r_med,
                                                  ss.sort_values('r_med').n)))

print("\n[splice] C-class codes:")
for _, x in codes_df[codes_df.feasibility.str.startswith("C")].iterrows():
    print(f"  {x.code} mis_n={x.mis_n} mis_r_med={x.mis_r_med:.4f} segs={x.n_segments} "
          f"scaled_rows={x.scaled_seg_rows} w_iqr={x.w_iqr_scaled:.4%} cov={x.amount_cov:.4%}")
ss_all = segs_df[segs_df.r_med >= 1.2]
print(f"[splice] scaled segments (any n)={len(ss_all)} date span "
      f"{ss_all.seg_start.min()}..{ss_all.seg_end.max()}; seg_end year counts="
      f"{ss_all.seg_end.str[:4].value_counts().sort_index().to_dict()}")
last_segs = segs_df.sort_values("seg_start").groupby("code").tail(1)
ls = last_segs[last_segs.code.isin(sc.code)]
print(f"[splice] scaled codes' final segment: r_med median={ls.r_med.median():.4f} "
      f"start {ls.seg_start.min()}..{ls.seg_start.max()} n median={ls.n.median():.0f} "
      f"-> every scaled code ends on an r~1 (raw-price) segment; switch dates are "
      f"code-specific (未核实: splice vs corporate action cannot be distinguished in-file)")

# ---- blockers ----
scaled_rows = sub_v[sub_v.r >= 1.2]
print(f"\n[blockers] scaled rows r>=1.2 in 448: {len(scaled_rows)}; "
      f"close<1: {(scaled_rows.close < 1).sum()} ({(scaled_rows.close<1).mean():.4%}), "
      f"close<0.5: {(scaled_rows.close < 0.5).sum()} -> 0.01 tick rounding alone "
      f">=1% / >=2% relative, exact factor unrecoverable at tick level")
for col in ("open", "high", "low", "prev_close"):
    rr = scaled_rows.vwap / scaled_rows[col]
    print(f"  vwap/{col} median on scaled rows={rr.median():.4f} "
          f"(whole OHLC+prev_close scaled together, not close-only)")
print(f"  amount-missing rows in 448={sub.amount.isna().sum()}: r uncomputable there, "
      f"factor only interpolable from neighbouring segments (未核实)")
print("  no corporate-action / cash-dividend / rights-issue table in file "
      f"(cols={list(df.columns)}): 送转 vs 现金分红 vs 配股 identity of each step 未核实; "
      "non-integer segment medians are consistent with cash-dividend-adjusted factors "
      "but cannot be attributed without event data")
print("  vwap != raw close: single-day r carries intraday noise (see noise floor); "
      "only segment-median factor is estimable, raw close reconstruction error "
      "~ within-segment IQR scale, not exact")
print("\n[verdict] formal_pass=0; feasibility only, historical close/conclusions unchanged.")
