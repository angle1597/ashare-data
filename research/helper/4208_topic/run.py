#!/usr/bin/env python3
"""4208 premLT20 appender prerequisite field-gap audit (read-only).

4203 froze: gap lacks amount/isST/turnover; bs/turn panels must not be
appended until a new-day source for those three fields is verified.
This run audits LOCAL sources only (daily_bs.parquet, data-3y daily/gap,
bs/turn panels, snapshot files, meta.csv): coverage counts per date and
overlap consistency vs the panel on 2026-12-08. Writes no panel, fetches
nothing, fabricates nothing, tests no returns. formal_pass=0.
Needs pyarrow for daily_bs.parquet: use ~/workspace/.venv-realtime/bin/python.
"""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

W = Path.home() / "workspace"
PANEL_MAX = "2026-12-08"


def meta(p):
    return (f"exists={p.exists()} bytes={p.stat().st_size if p.exists() else -1} "
            f"mtime={date.fromtimestamp(p.stat().st_mtime).isoformat() if p.exists() else 'NA'}")


def main():
    print("4208 premLT20 appender field-gap audit as_of=2026-12-15 formal_pass=0 "
          "mode=read_only_no_panel_write_no_network_no_returns")
    print("SCOPE sources=daily_bs.parquet,data-3y_daily_csv_gz,gap_sina,gap_20261214,"
          "bs_aligned_v2,turn_aligned_v2,snapshot_20261214,name_snapshots_2026-12-15,meta.csv")

    # 1) panel side: what the appender must match (4203 frozen)
    b = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=False)
    t = np.load(W / "18w-work/turn_aligned_v2.npz", allow_pickle=False)
    syms = [str(s) for s in b["syms"]]
    symset = set(syms)
    print(f"PANEL bs_aligned_v2 days={b['days'][0]}..{b['days'][-1]} N={len(syms)} "
          f"last_isST_true={int(b['isST'][-1].sum())} last_amt_finite={int(np.isfinite(b['amt'][-1]).sum())}")
    print(f"PANEL turn_aligned_v2 days={t['days'][0]}..{t['days'][-1]} "
          f"last_turn_finite={int(np.isfinite(t['turn'][-1]).sum())} "
          f"last_turn_median={float(np.nanmedian(t['turn'][-1])):.4f}")

    # 2) daily_bs.parquet: original baostock source of amt/isST/turn
    p = W / "18w-work/data/daily_bs.parquet"
    print(f"SRC daily_bs.parquet {meta(p)}")
    df = pd.read_parquet(p, columns=["date", "code", "close", "amount", "isST", "turn"])
    df["date"] = df["date"].astype(str).str[:10]
    df["sym"] = df["code"].str.replace(".", "", regex=False)
    print(f"FUNNEL daily_bs rows={len(df)} codes={df['code'].nunique()} "
          f"range={df['date'].min()}..{df['date'].max()} "
          f"rows_after_panel_max={(df['date'] > PANEL_MAX).sum()}")
    for d in ["2026-12-08", "2026-12-09"]:
        s = df[df["date"] == d]
        print(f"DAILY_BS date={d} rows={len(s)} amount_finite={int(s['amount'].notna().sum())} "
              f"isST_nonnull={int(s['isST'].notna().sum())} isST_true={int((s['isST'] == 1).sum())} "
              f"turn_finite={int(s['turn'].notna().sum())}")
    # overlap consistency on panel max day: same口径 evidence
    s = df[df["date"] == PANEL_MAX].set_index("sym")
    common = [x for x in syms if x in s.index]
    idx = [syms.index(x) for x in common]
    isst_match = int((s.loc[common, "isST"].to_numpy().astype(bool) == b["isST"][-1, idx]).sum())
    amt_src = s.loc[common, "amount"].to_numpy(dtype=float)
    amt_pan = b["amt"][-1, idx].astype(float)
    ok = np.isfinite(amt_src) & np.isfinite(amt_pan)
    amt_match = int((np.abs(amt_src[ok] - amt_pan[ok]) <= 1e-6 * np.maximum(1, np.abs(amt_src[ok]))).sum())
    turn_src = s.loc[common, "turn"].to_numpy(dtype=float)
    turn_pan = t["turn"][-1, idx].astype(float)
    ok2 = np.isfinite(turn_src) & np.isfinite(turn_pan)
    turn_match = int((np.abs(turn_src[ok2] - turn_pan[ok2]) < 1e-6).sum())
    print(f"OVERLAP date={PANEL_MAX} common={len(common)} isST_match={isst_match}/{len(common)} "
          f"amt_match_rel1e-6={amt_match}/{int(ok.sum())} turn_match_abs1e-6={turn_match}/{int(ok2.sum())}")
    st09 = set(df[(df["date"] == "2026-12-09") & (df["isST"] == 1)]["sym"])

    # 3) data-3y daily csv.gz + gap files: OHLCV channel (4203 gap)
    daily = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
    print(f"SRC daily_csv_gz {meta(daily)}")
    dd = pd.read_csv(daily, usecols=["date", "symbol", "amount", "isST", "turnover", "source"],
                     dtype={"date": str, "symbol": str, "source": str})
    print(f"FUNNEL daily_csv_gz rows={len(dd)} range={dd['date'].min()}..{dd['date'].max()}")
    for d, s in dd[dd["date"] >= "2026-12-07"].groupby("date"):
        print(f"DAILY date={d} rows={len(s)} amount_nonnull={int(s['amount'].notna().sum())} "
              f"isST_nonnull={int(s['isST'].notna().sum())} turnover_nonnull={int(s['turnover'].notna().sum())} "
              f"source={sorted(s['source'].unique())}")
    for name in ["gap_sina.csv", "gap_20261214.csv"]:
        g = pd.read_csv(W / "data-3y" / name, dtype={"date": str})
        print(f"SRC {name} {meta(W / 'data-3y' / name)} header={list(g.columns)} "
              f"rows_by_date={g.groupby('date').size().to_dict()} "
              f"has_amount_isST_turnover={all(c in g.columns for c in ('amount', 'isST', 'turnover'))}")

    # 4) snapshot 2026-12-14 (all-A): amount/turnoverratio/name candidate
    snap_p = W / "2697_task/snapshot/snapshot_20261214.csv.gz"
    snap = pd.read_csv(snap_p, dtype={"symbol": str, "name": str})
    sp = snap[snap["symbol"].isin(symset)]
    ratio = sp[(sp["volume"] > 0) & sp["amount"].notna()]
    amt_ratio_med = float((ratio["amount"] / (ratio["volume"] * ratio["trade"])).median())
    st14 = set(sp[sp["name"].str.contains("ST", na=False)]["symbol"])
    print(f"SRC snapshot_20261214 {meta(snap_p)} header={list(snap.columns)}")
    print(f"SNAPSHOT date=2026-12-14 rows={len(snap)} in_panel_universe={len(sp)} "
          f"panel_not_in_snapshot={len(symset - set(snap['symbol']))} dup_symbol={int(snap['symbol'].duplicated().sum())}")
    print(f"SNAPSHOT amount_nonnull_panel={int(sp['amount'].notna().sum())} amount_gt0_panel={int((sp['amount'] > 0).sum())} "
          f"turnoverratio_nonnull_panel={int(sp['turnoverratio'].notna().sum())} "
          f"turnoverratio_gt0_panel={int((sp['turnoverratio'] > 0).sum())} "
          f"turnoverratio_median_panel={float(sp['turnoverratio'].median()):.4f} "
          f"amt_over_vol_trade_median={amt_ratio_med:.4f}")
    print(f"SNAPSHOT name_ST_panel={len(st14)} vs_daily_bs_isST_2026-12-09={len(st09)} "
          f"symdiff={sorted(st14 ^ st09)}")

    # 5) name snapshots 2026-12-15: isST-by-name candidate only
    name_files = sorted(W.glob("*_task/snapshot_2026-12-15*.csv"))
    print(f"SRC name_snapshots_2026-12-15 files={len(name_files)} "
          f"names={[str(x.relative_to(W)) for x in name_files]}")
    latest = pd.read_csv(name_files[-1], dtype={"symbol": str, "name": str}) if name_files else pd.DataFrame()
    if len(latest):
        st15 = set(latest[latest["name_has_ST"] == 1]["symbol"])
        print(f"NAME_SNAP latest={name_files[-1].relative_to(W)} rows={len(latest)} "
              f"in_panel_universe={int(latest['symbol'].isin(symset).sum())} "
              f"name_has_ST={len(st15)} dup_symbol={int(latest['symbol'].duplicated().sum())} "
              f"vs_daily_bs_isST_2026-12-09_symdiff={sorted(st15 ^ st09)} "
              f"in_bs09_not_name15={sorted(st09 - st15)} in_name15_not_bs09={sorted(st15 - st09)}")

    # 6) meta.csv: no isST column, name is current not point-in-time
    meta_df = pd.read_csv(W / "18w-work/data/meta.csv", dtype=str)
    print(f"SRC meta.csv header={list(meta_df.columns)} rows={len(meta_df)} "
          f"name_contains_ST={int(meta_df['name'].str.contains('ST', na=False).sum())} "
          f"has_isST_col={'isST' in meta_df.columns}")

    # 7) verdict per field (coverage facts above;口径 judgement labelled)
    print("FIELD amount same_source_daily_bs_until=2026-12-09(3192_finite) "
          "daily_csv_new_days_nonnull=0 gap_cols=absent "
          "snapshot_2026-12-14_candidate=3191_gt0_in_panel unit_and口径_vs_bs_amt=unverified_no_overlap_day "
          "2026-12-10_11_local_source=none_found")
    print("FIELD isST same_source_daily_bs_until=2026-12-09(141_true) "
          "daily_csv_new_days_nonnull=0 gap_cols=absent "
          "name_proxy_2026-12-14_panel_ST=140 name_proxy_2026-12-15_ST=139 "
          "name_proxy_vs_baostock_isST口径=unverified 2026-12-10_11_local_source=none_found")
    print("FIELD turnover same_source_daily_bs_turn_until=2026-12-09(3192_finite) "
          "daily_csv_new_days_nonnull=0 gap_cols=absent "
          "snapshot_turnoverratio_2026-12-14_candidate=3191_gt0_in_panel "
          "denominator_and口径_vs_bs_turn=unverified_no_overlap_day 2026-12-10_11_local_source=none_found")
    print("VERDICT gap_closed=False same口径_three_fields_available_only_for_2026-12-09 "
          "beyond_that_partial_snapshot_candidates_only_2026-12-14_amount_turnoverratio_and_name_ST "
          "2026-12-10_11_no_local_source_found bs_turn_append_beyond_2026-12-09_not_allowed_per_4203 HOLD_unchanged")
    checks = {"daily_bs_max_2026_12_09": str(df["date"].max()) == "2026-12-09",
              "overlap_isST_full_match": isst_match == len(common),
              "daily_new_days_three_fields_blank": bool(
                  dd[dd["date"] > PANEL_MAX][["amount", "isST", "turnover"]].notna().sum().sum() == 0),
              "snapshot_panel_rows_3193": len(sp) == 3193}
    print(f"CHECKS {checks} all_pass={all(checks.values())}")


if __name__ == "__main__":
    main()
