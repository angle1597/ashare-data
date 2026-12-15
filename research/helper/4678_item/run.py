"""4678: W4 pool recomputed with single-industry <=30% cap (local subset).

Industry: SW L1 F004V static latest-VARYDATE map, local canonical recipe
(2672 recipe as reused in 2892: 2565 fetch_cache + 2582 csv + local
helper*/sw_rows_*.csv + 1560/1565 F004V_menlei). VARYDATE semantics
unverified, static classification not strict PIT. Unmapped = UNMAPPED
category, capped the same way.

W4 definition identical to 4668 base cell: prior-day limit-up
(close>=prev_close*1.098), no limit-up prior 2/3 days, gap=open/prev_close-1
in [-0.04,-0.03], rp60<=0.5, open>=3, isST==0 (NaN fail-closed).
Buy at open, sell next-day close (T+1), 0.5% cost per trade.

Cap口径 (same-day multi-signal): each signal day forms an equal-weight
basket (1/n per stock). Industry weight = sum of its stocks. Water-filling
truncation: any industry >30% is scaled down proportionally to exactly 30%,
freed weight redistributed pro-rata to stocks in uncapped industries;
iterate until no industry >30%. If every industry is capped and weight
remains (<=3 industries that day), residual stays cash at 0% return.
Daily basket return = sum(w_i * net_i) + cash*0. Uncapped comparator =
plain same-day equal-weight basket. Per-trade equal-weight shown as ref.
"""
import csv, glob, json, os
from collections import defaultdict

import numpy as np
import pandas as pd

WS = os.path.expanduser("~/workspace")
DATA = os.environ.get("ASHARE_DAILY",
                      f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CAP = 0.30
COST = 0.005

# ---------- industry map (2892 recipe) ----------
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]

sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
                                        "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items())
                                       for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local:
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))

rows_by_code = defaultdict(list); seen = set()
for label, rows in sw_sources:
    codes = set(r["code"] for r in rows)
    print(f"SW_SOURCE {label} rows={len(rows)} uniq={len(codes)} new={len(codes-seen)}")
    seen |= codes
    for r in rows:
        if r["F004V"]:
            rows_by_code[r["code"]].append(r)
industry = {}
for code, rows in rows_by_code.items():
    best = rows[0]
    for r in rows[1:]:
        if r["VARYDATE"] >= best["VARYDATE"]:  # ties: last in file order (2892口径)
            best = r
    industry[code] = best["F004V"]
print(f"SW_SOURCES n={len(sw_sources)} local_csv={len(_local)} union_codes={len(seen)} "
      f"mapped_codes={len(industry)} industries={len(set(industry.values()))}")
print("note=static_latest_VARYDATE_F004V_not_strict_PIT_VARYDATE_semantics_unverified")

# ---------- W4 pool (4668 base cell) ----------
if not os.path.exists(DATA):
    print("HOLD data_missing=" + DATA + " formal_pass=0"); raise SystemExit(0)
df = pd.read_csv(DATA, usecols=["date", "code", "open", "close", "prev_close", "isST"],
                 dtype={"code": str})
df = df.sort_values(["code", "date"])
g = df.groupby("code")
df["lu"] = (df["close"] >= df["prev_close"] * 1.098).astype(int)
df["lu1"] = g["lu"].shift(1); df["lu2"] = g["lu"].shift(2); df["lu3"] = g["lu"].shift(3)
df["gap"] = df["open"] / df["prev_close"] - 1
df["cmin60"] = g["close"].transform(lambda s: s.shift(1).rolling(60).min())
df["cmax60"] = g["close"].transform(lambda s: s.shift(1).rolling(60).max())
df["cprev"] = g["close"].shift(1)
df["rp60"] = (df["cprev"] - df["cmin60"]) / (df["cmax60"] - df["cmin60"])
df["exit1"] = g["close"].shift(-1)
print(f"universe_codes={df.code.nunique()} dates={df.date.min()}..{df.date.max()} rows={len(df)} "
      f"isST_NaN_rows={int(df.isST.isna().sum())}")
print("note=local_subset_only_not_2021_full sealed_limitup_unverified rp60_approx")

m = ((df.lu1 == 1) & (df.lu2 == 0) & (df.lu3 == 0) & (df.gap >= -0.04) & (df.gap <= -0.03)
     & (df.rp60 <= 0.5) & (df.open >= 3) & (df.isST.astype(str).isin(["0", "0.0"])))
t = df[m].copy()
t["net"] = t["exit1"] / t["open"] - 1 - COST
t = t.dropna(subset=["net"])
t["ind"] = t["code"].map(industry).fillna("UNMAPPED")
print(f"W4_trades n={len(t)} signal_days={t.date.nunique()} uniq_codes={t.code.nunique()} "
      f"mapped_trades={int((t.ind != 'UNMAPPED').sum())} unmapped_trades={int((t.ind == 'UNMAPPED').sum())} "
      f"mapped_share={(t.ind != 'UNMAPPED').mean():.4f}")

cnt = t.groupby("date").size()
print("signals_per_day dist: " + " ".join(
    f"{k}sig={int(v)}d" for k, v in cnt.value_counts().sort_index().items())
    + f" max={cnt.max()} mean={cnt.mean():.2f} median={cnt.median():.0f}")
print("top_industries_by_trades: " + ", ".join(
    f"{k}={v}({v/len(t):.2%})" for k, v in t.ind.value_counts().head(8).items()))

# ---------- daily baskets: uncapped vs industry-capped ----------
def capped_weights(inds):
    """Water-filling: equal start, industry cap CAP, residual cash."""
    n = len(inds)
    w = np.full(n, 1.0 / n)
    inds = np.array(inds)
    for _ in range(100):
        over = [ind for ind in set(inds) if w[inds == ind].sum() > CAP + 1e-12]
        if not over:
            break
        freed = 0.0
        for ind in over:
            sel = inds == ind
            s = w[sel].sum()
            w[sel] *= CAP / s
            freed += s - CAP
        uncapped = ~np.isin(inds, over)
        # only redistribute to industries still below cap after this round;
        # simple pro-rata to all uncapped, loop re-checks
        if uncapped.sum() == 0 or w[uncapped].sum() <= 0:
            break  # residual = cash
        w[uncapped] *= (w[uncapped].sum() + freed) / w[uncapped].sum()
    return w

days = []
for date, grp in t.groupby("date"):
    inds = grp["ind"].tolist(); nets = grp["net"].to_numpy()
    w_cap = capped_weights(inds)
    ind_w = pd.Series(1.0 / len(grp), index=inds).groupby(level=0).sum()
    days.append({
        "date": date, "n": len(grp), "n_ind": grp.ind.nunique(),
        "max_ind_share_uncapped": ind_w.max(),
        "cap_binds": bool((ind_w > CAP + 1e-12).any()),
        "cash_residual": 1.0 - w_cap.sum(),
        "ret_uncapped": nets.mean(),
        "ret_capped": float((w_cap * nets).sum()),
    })
D = pd.DataFrame(days)
D["date"] = pd.to_datetime(D["date"])
print(f"basket_days={len(D)} cap_binds_days={int(D.cap_binds.sum())} "
      f"cap_binds_share={D.cap_binds.mean():.4f} "
      f"max_ind_share_uncapped_median={D.max_ind_share_uncapped.median():.4f} "
      f"max={D.max_ind_share_uncapped.max():.4f} "
      f"cash_residual_mean={D.cash_residual.mean():.4f} max={D.cash_residual.max():.4f} "
      f"days_with_cash={int((D.cash_residual > 1e-9).sum())}")

def summ(name, r):
    r = pd.Series(r).dropna()
    print(f"{name} n={len(r)} mean_net={r.mean():.4%} median_net={r.median():.4%} "
          f"win={(r > 0).mean():.3f} std={r.std():.4%}")

def weekly_t(dates, r):
    s = pd.Series(np.asarray(r), index=pd.to_datetime(dates))
    wk = s.groupby(s.index.to_period("W")).mean()
    tstat = wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))) if len(wk) > 1 and wk.std(ddof=1) > 0 else float("nan")
    return len(wk), tstat

summ("per_trade_equal_ref", t["net"])
summ("daily_basket_uncapped", D["ret_uncapped"])
summ("daily_basket_industry_cap30", D["ret_capped"])
for col in ("ret_uncapped", "ret_capped"):
    nw, tt = weekly_t(D["date"], D[col])
    print(f"weekly_equal_{col} weeks={nw} t={tt:.3f}")
diff = D["ret_capped"] - D["ret_uncapped"]
print(f"diff_capped_minus_uncapped_daily mean={diff.mean():.4%} median={diff.median():.4%} "
      f"days_changed={int((diff.abs() > 1e-12).sum())}/{len(D)}")
nw, tt = weekly_t(D["date"], diff)
print(f"weekly_equal_diff weeks={nw} t={tt:.3f}")

for y, grp in D.groupby(D.date.dt.year):
    print(f"year={y} days={len(grp)} trades={int(grp.n.sum())} "
          f"uncapped_mean={grp.ret_uncapped.mean():.4%} capped_mean={grp.ret_capped.mean():.4%} "
          f"cap_binds_days={int(grp.cap_binds.sum())}")

bind = D[D.cap_binds]
if len(bind):
    print(f"on_cap_binds_days uncapped_mean={bind.ret_uncapped.mean():.4%} "
          f"capped_mean={bind.ret_capped.mean():.4%} n_days={len(bind)}")
print("trial_cells_this_run=1 (single frozen W4 cell x cap30 diagnostic; no cap/threshold scan)")
print("formal_pass=0 observation_only_W4_previously_failed_split_half cap_is_diagnostic_not_a_rule")
