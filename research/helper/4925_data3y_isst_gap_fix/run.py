#!/usr/bin/env python3
"""4925: data-3y 2026-12-09~12-15 isST gap audit.
Routes: (a) 12-08 forward-fill risk measured on pre-gap history,
(b) 12-15 name snapshot vs 12-08 isST cross-check, (c) fail-closed HOLD.
Audit only: no strategy, no trades, formal_pass=0, trials=0. No network.
"""
import hashlib
import os

import numpy as np
import pandas as pd

W = os.path.expanduser("~/workspace")
DATA = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SNAP = f"{W}/4033_task/snapshot_2026-12-15.csv"
GAP = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15"]
ANCHOR = "2026-12-08"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


print("== A. input ==")
print(f"data={DATA} exists={int(os.path.exists(DATA))} size={os.path.getsize(DATA)} sha256={sha256(DATA)}")
print(f"snap={SNAP} exists={int(os.path.exists(SNAP))} size={os.path.getsize(SNAP)} sha256={sha256(SNAP)}")
df = pd.read_csv(DATA, usecols=["date", "code", "symbol", "amount", "isST", "turnover", "source"],
                 dtype={"code": str, "symbol": str})
print(f"columns={list(df.columns)} total_rows={len(df)} date_min={df.date.min()} date_max={df.date.max()} "
      f"trading_days={df.date.nunique()} distinct_symbols={df.symbol.nunique()}")
print(f"symbol_prefix_counts={df.symbol.str[:2].value_counts().sort_index().to_dict()}")
print(f"code_prefix3_counts={df.drop_duplicates('symbol').code.str[:3].value_counts().sort_index().to_dict()}")
print(f"isST_value_counts={df.isST.value_counts(dropna=False).to_dict()}")
pre = df[df.date <= ANCHOR]
gap = df[df.date.isin(GAP)]
print(f"funnel: total={len(df)} pre_gap_rows<={ANCHOR}={len(pre)} pre_gap_isST_missing={int(pre.isST.isna().sum())} "
      f"gap_rows={len(gap)} gap_isST_missing={int(gap.isST.isna().sum())} "
      f"gap_amount_missing={int(gap.amount.isna().sum())} gap_turnover_missing={int(gap.turnover.isna().sum())}")

print("== B. daily rows / isST around gap ==")
for d, g in df[df.date >= "2026-12-01"].groupby("date"):
    print(f"{d} rows={len(g)} isST_nn={int(g.isST.notna().sum())} isST_1={int((g.isST == 1).sum())} "
          f"isST_0={int((g.isST == 0).sum())} amount_missing={int(g.amount.isna().sum())} "
          f"sources={g.source.value_counts().to_dict()}")

print("== C. anchor 12-08 vs gap-day code overlap / ffill coverage ==")
anchor = df[df.date == ANCHOR]
a_map = dict(zip(anchor.symbol, anchor.isST))
a_set = set(anchor.symbol)
print(f"anchor_rows={len(anchor)} anchor_isST_1={int((anchor.isST == 1).sum())} anchor_isST_0={int((anchor.isST == 0).sum())}")
gap_union = set()
for d in GAP:
    g = df[df.date == d]
    s = set(g.symbol)
    gap_union |= s
    covered = s & a_set
    ffill_st = sum(1 for x in covered if a_map[x] == 1)
    print(f"{d} rows={len(g)} overlap_anchor={len(covered)} gap_only={sorted(s - a_set)} "
          f"anchor_only_n={len(a_set - s)} anchor_only={sorted(a_set - s)[:10]} "
          f"ffill_covered_rows={len(covered)} ffill_uncovered_rows={len(s - a_set)} ffill_assigned_ST1={ffill_st}")
print(f"gap_union_symbols={len(gap_union)} gap_union_in_anchor={len(gap_union & a_set)} "
      f"gap_union_not_in_anchor={sorted(gap_union - a_set)}")
ffill_covered_rows = int(gap.symbol.isin(a_set).sum())
print(f"ffill_total_gap_rows={len(gap)} ffill_covered_rows={ffill_covered_rows} "
      f"ffill_uncovered_rows={len(gap) - ffill_covered_rows}")

print("== D. historical isST transitions (pre-gap, adjacent trading days) ==")
days = sorted(pre.date.unique())
day_idx = {d: i for i, d in enumerate(days)}
p = pre[["date", "symbol", "isST"]].copy()
p["t"] = p.date.map(day_idx)
p = p.sort_values(["symbol", "t"])
p["prev_isST"] = p.groupby("symbol").isST.shift(1)
p["prev_t"] = p.groupby("symbol").t.shift(1)
adj = p[(p.t - p.prev_t == 1) & p.prev_isST.notna() & p.isST.notna()].copy()
adj["trans"] = adj.prev_isST.astype(int).astype(str) + "->" + adj.isST.astype(int).astype(str)
tc = adj.trans.value_counts().to_dict()
n01, n10 = tc.get("0->1", 0), tc.get("1->0", 0)
print(f"adjacent_pairs={len(adj)} transitions={tc} total_changes={n01 + n10} "
      f"change_rate_per_10000_pairs={10000 * (n01 + n10) / len(adj):.4f} "
      f"leak_0to1_per_10000={10000 * n01 / len(adj):.4f} exit_1to0_per_10000={10000 * n10 / len(adj):.4f}")
adj["year"] = adj.date.str[:4]
adj["month"] = adj.date.str[5:7]
for y, g in adj.groupby("year"):
    c = g.trans.value_counts().to_dict()
    print(f"year {y}: pairs={len(g)} 0->1={c.get('0->1', 0)} 1->0={c.get('1->0', 0)}")
for m, g in adj.groupby("month"):
    c = g.trans.value_counts().to_dict()
    print(f"month {m}: pairs={len(g)} 0->1={c.get('0->1', 0)} 1->0={c.get('1->0', 0)} "
          f"changes_per_10000={10000 * (c.get('0->1', 0) + c.get('1->0', 0)) / len(g):.4f}")
nonadj = p[(p.t - p.prev_t > 1) & p.prev_isST.notna()]
print(f"nonadjacent_observed_pairs(suspension_gap)={len(nonadj)} "
      f"of_which_isST_changed={int((nonadj.isST != nonadj.prev_isST).sum())}")

print("== E. ffill 5-trading-day window error, measured on pre-gap history ==")
# pivot: rows=trading days (pre-gap), cols=symbols; NaN = no row that day
piv = pre.pivot_table(index="date", columns="symbol", values="isST", aggfunc="first").reindex(days)
M = piv.to_numpy(dtype=float)  # (T, N)
T, N = M.shape
print(f"pivot_days={T} pivot_symbols={N} window_len=5 windows_evaluated={T - 5}")
recs = []
for t in range(T - 5):
    base = M[t]                       # ffill source value
    win = M[t + 1:t + 6]              # next 5 trading days
    valid = ~np.isnan(win) & ~np.isnan(base)[None, :]
    wrong = valid & (win != base[None, :])
    leak = valid & (base[None, :] == 0) & (win == 1)      # ffill says non-ST, truth ST
    false_excl = valid & (base[None, :] == 1) & (win == 0)  # ffill says ST, truth non-ST
    recs.append(dict(start=days[t], year=days[t][:4], month=days[t][5:7],
                     valid_rows=int(valid.sum()), wrong_rows=int(wrong.sum()),
                     leak_rows=int(leak.sum()), false_excl_rows=int(false_excl.sum()),
                     stocks_any_wrong=int((wrong.sum(axis=0) > 0).sum()),
                     stocks_any_leak=int((leak.sum(axis=0) > 0).sum()),
                     stocks_any_false_excl=int((false_excl.sum(axis=0) > 0).sum())))
win_df = pd.DataFrame(recs)


def summ(label, g):
    if len(g) == 0:
        print(f"{label}: windows=0")
        return
    q = g.wrong_rows.quantile([0.5, 0.9, 0.99])
    print(f"{label}: windows={len(g)} valid_rows_mean={g.valid_rows.mean():.1f} "
          f"wrong_rows_mean={g.wrong_rows.mean():.3f} wrong_median={q.iloc[0]:.1f} wrong_p90={q.iloc[1]:.1f} "
          f"wrong_p99={q.iloc[2]:.1f} wrong_max={int(g.wrong_rows.max())} "
          f"leak_rows_mean={g.leak_rows.mean():.3f} leak_max={int(g.leak_rows.max())} "
          f"false_excl_rows_mean={g.false_excl_rows.mean():.3f} false_excl_max={int(g.false_excl_rows.max())} "
          f"stocks_any_wrong_mean={g.stocks_any_wrong.mean():.3f} stocks_any_leak_mean={g.stocks_any_leak.mean():.3f} "
          f"windows_with_any_leak={int((g.leak_rows > 0).sum())} ({100 * (g.leak_rows > 0).mean():.2f}%) "
          f"windows_with_any_wrong={int((g.wrong_rows > 0).sum())} ({100 * (g.wrong_rows > 0).mean():.2f}%)")


summ("ALL pre-gap windows", win_df)
for y, g in win_df.groupby("year"):
    summ(f"year {y}", g)
summ("December-start windows", win_df[win_df.month == "12"])
summ("2026 windows", win_df[win_df.year == "2026"])
summ("last60 windows", win_df.tail(60))
worst = win_df.nlargest(5, "wrong_rows")
for _, r in worst.iterrows():
    print(f"worst_window start={r.start} wrong_rows={int(r.wrong_rows)} leak_rows={int(r.leak_rows)} "
          f"false_excl_rows={int(r.false_excl_rows)} stocks_any_wrong={int(r.stocks_any_wrong)}")
# horizon profile: mismatch at t+k
for k in range(1, 6):
    base, fut = M[:-k], M[k:]
    valid = ~np.isnan(base) & ~np.isnan(fut)
    wrong = valid & (base != fut)
    leak = valid & (base == 0) & (fut == 1)
    print(f"horizon t+{k}: pairs={int(valid.sum())} mismatch_stocks_mean={wrong.sum() / (T - k):.3f} "
          f"leak_stocks_mean={leak.sum() / (T - k):.3f} mismatch_rate={wrong.sum() / valid.sum():.6f}")
# expected error scaled to the actual gap (15957 rows, 5 days)
allw = win_df
print(f"expected_ffill_error_for_gap: wrong_rows_mean={allw.wrong_rows.mean():.3f} "
      f"leak_rows_mean={allw.leak_rows.mean():.3f} false_excl_rows_mean={allw.false_excl_rows.mean():.3f} "
      f"(per 5-day window, universe ~anchor size; December-start wrong_rows_mean="
      f"{win_df[win_df.month == '12'].wrong_rows.mean():.3f} leak_rows_mean="
      f"{win_df[win_df.month == '12'].leak_rows.mean():.3f})")

print("== F. name snapshot 12-15 vs anchor 12-08 isST (NOT same-day truth) ==")
snap = pd.read_csv(SNAP, dtype={"symbol": str})
print(f"snap_columns={list(snap.columns)} snap_rows={len(snap)} snap_dates={sorted(snap.date.unique())} "
      f"name_has_ST_1={int((snap.name_has_ST == 1).sum())} name_has_ST_0={int((snap.name_has_ST == 0).sum())} "
      f"fetch_ts_min={snap.fetch_ts.min()} fetch_ts_max={snap.fetch_ts.max()} sources={snap.source.unique().tolist()}")
s_map = dict(zip(snap.symbol, snap.name_has_ST))
s_name = dict(zip(snap.symbol, snap.name))
s_set = set(snap.symbol)
both = s_set & a_set
tp = sum(1 for x in both if s_map[x] == 1 and a_map[x] == 1)
fp = sum(1 for x in both if s_map[x] == 1 and a_map[x] == 0)   # snap ST, anchor non-ST
fn = sum(1 for x in both if s_map[x] == 0 and a_map[x] == 1)   # snap non-ST, anchor ST
tn = sum(1 for x in both if s_map[x] == 0 and a_map[x] == 0)
print(f"overlap_snap_anchor={len(both)} snap_only_symbols={sorted(s_set - a_set)} "
      f"anchor_only_n={len(a_set - s_set)} anchor_only={sorted(a_set - s_set)}")
print(f"confusion_vs_anchor: both_ST={tp} snap_ST_anchor_nonST={fp} snap_nonST_anchor_ST={fn} both_nonST={tn} "
      f"agreement={(tp + tn) / len(both):.6f} agreement_pct={100 * (tp + tn) / len(both):.4f}% mismatches={fp + fn}")
for x in sorted(both):
    if s_map[x] != a_map[x]:
        print(f"  mismatch {x} name={s_name[x]} name_has_ST={s_map[x]} anchor_isST={int(a_map[x])}")
gap15 = set(df[df.date == "2026-12-15"].symbol)
print(f"snap_vs_gap1215: snap_rows={len(s_set)} gap1215_rows={len(gap15)} overlap={len(s_set & gap15)} "
      f"snap_not_in_gap1215={sorted(s_set - gap15)} gap1215_not_in_snap={sorted(gap15 - s_set)}")
print(f"snapshot_coverage_of_gap_rows={len(s_set & gap15)}/{len(gap)}={len(s_set & gap15) / len(gap):.4f} "
      f"(only 2026-12-15; 12-09/10/11/14 have no snapshot in this file)")
union_st_1215 = {x for x in gap15 if a_map.get(x) == 1 or s_map.get(x) == 1}
inter_st_1215 = {x for x in gap15 if a_map.get(x) == 1 and s_map.get(x) == 1}
print(f"shadow_union_exclusion_1215_ST_count={len(union_st_1215)} intersection_ST_count={len(inter_st_1215)} "
      f"ffill_only_ST={sum(1 for x in gap15 if a_map.get(x) == 1)} snap_only_ST={sum(1 for x in gap15 if s_map.get(x) == 1)}")
print("same_day_overlap_days_between_snapshot_and_PIT_isST=0 (snapshot 12-15, PIT isST ends 12-08) "
      "-> equivalence unverified; disagreement conflates real 5-day transitions + definition diff")

print("== G. verdict inputs ==")
print(f"gap_rows={len(gap)} gap_days={len(GAP)} pit_isST_post_1208_rows=0")
print(f"route_a_ffill: covered={ffill_covered_rows}/{len(gap)} expected_wrong_rows_mean={allw.wrong_rows.mean():.3f} "
      f"expected_leak_rows_mean={allw.leak_rows.mean():.3f} windows_with_any_leak_pct={100 * (allw.leak_rows > 0).mean():.2f}%")
print(f"route_b_name_snapshot: covers_1_of_5_gap_days agreement_vs_anchor_pct={100 * (tp + tn) / len(both):.4f}% "
      f"same_day_truth_days=0 equivalence=unverified")
print("route_c_fail_closed: HOLD formal paper 62/548/632 stays 0/30 until PIT backfill or equivalence criteria met")
print("formal_pass=0 trials=0 trades=0")
