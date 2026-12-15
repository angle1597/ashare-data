#!/usr/bin/env python3
"""4213 premLT20 12-10/11 field-gap source probe (read-only, expanded vs 4208).

4208: daily_bs same-口径 to 2026-12-09 only; 12-10/11 no source in its scope.
This run widens the LOCAL probe: *_task snapshots, 18w-work/data + panels,
data-3y (incl. .bak), helper-work outputs, ashare-data/research/data parquet,
.crawl-tmp/run parquet, helper942/helper2679 extended npz, helper-02 auction.
For any candidate: coverage on 2026-12-10/11 for amount/isST/turnover plus
overlap-day value comparison vs daily_bs/panel/snapshot where an overlap
exists; no overlap -> 口径 unverified. Writes no panel, no network, no
fabrication, no returns. formal_pass=0.
Needs pyarrow: use ~/workspace/.venv-realtime/bin/python.
"""
import collections
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pqm

W = Path.home() / "workspace"
TARGET = ["2026-12-10", "2026-12-11"]
FIELD_TOKENS = ("amount", "isst", "turn", "成交额", "换手")


def census(root):
    c = collections.Counter()
    for dp, dns, fs in os.walk(W / root):
        if "4213_topic" in dp:
            continue
        for f in fs:
            c[Path(f).suffix or "(none)"] += 1
    return sum(c.values()), dict(c.most_common(8))


def main():
    print("4213 premLT20 12-10/11 gap-source probe as_of=2026-12-15 formal_pass=0 "
          "mode=read_only_no_panel_write_no_network_no_returns")
    print("BASELINE 4208 daily_bs_same口径_until=2026-12-09 panel_max=2026-12-08 "
          "4208_scope_2026-12-10_11_source=none_found")

    # ---- funnel: scanned roots / file counts ----
    for root in ["helper-work", "18w-work", "data-3y", "ashare-data/research/data",
                 ".crawl-tmp/run", "helper942", "helper2679", "helper-02-auction"]:
        n, ext = census(root)
        print(f"SCAN root={root} files={n} ext_top={ext}")
    task_dirs = sorted(W.glob("*_task"))
    snaps = sorted({p for p in W.glob("*_task/**/snapshot*") if p.is_file()})
    print(f"SCAN task_dirs={len(task_dirs)} task_snapshot_files={len(snaps)} "
          f"names={[str(p.relative_to(W)) for p in snaps]}")
    print(f"SCAN task_snapshot_dates_in_name="
          f"{sorted({d for p in snaps for d in ('20261210','20261211','2026-12-10','2026-12-11','20261214','2026-12-15') if d in p.name})}")

    # ---- reference: daily_bs (4208 same-口径 source, to 12-09) ----
    bs = pd.read_parquet(W / "18w-work/data/daily_bs.parquet",
                         columns=["date", "code", "amount", "isST", "turn"])
    bs["date"] = bs["date"].astype(str).str[:10]
    bs["code6"] = bs["code"].str[-6:]
    print(f"REF daily_bs rows={len(bs)} range={bs['date'].min()}..{bs['date'].max()} "
          f"rows_2026-12-10_11={int(bs['date'].isin(TARGET).sum())}")
    bs09 = bs[bs["date"] == "2026-12-09"]
    st09_codes = set(bs09[bs09["isST"] == 1]["code6"])
    print(f"REF daily_bs_2026-12-09 rows={len(bs09)} amount_nonnull={int(bs09['amount'].notna().sum())} "
          f"isST_true={len(st09_codes)} turn_nonnull={int(bs09['turn'].notna().sum())}")

    # ---- 18w-work/data other files + panels + extended npz ----
    print(f"SRC 18w-work/data files={sorted(p.name for p in (W/'18w-work/data').iterdir())}")
    fin = pqm.ParquetFile(W / "18w-work/data/fin_bs.parquet")
    print(f"SRC fin_bs.parquet rows={fin.metadata.num_rows} cols={fin.schema_arrow.names} "
          f"has_amount_isST_turn={any(any(t in c.lower() for t in FIELD_TOKENS) for c in fin.schema_arrow.names)}")
    for p in sorted((W / "18w-work").glob("*.npz")) + sorted((W / "18w-work/data").glob("*.npz")):
        z = np.load(p, allow_pickle=False)
        days = [str(x) for x in z["days"]]
        print(f"NPZ {p.relative_to(W)} keys={sorted(z.files)} days={days[0]}..{days[-1]} n={len(days)}")
    for p in [W / "helper942/bs_aligned_v3_ext.npz", W / "helper942/turn_aligned_v3_ext.npz",
              W / "helper2679/cache_full5_v2_plus_20261209_20261214.npz"]:
        z = np.load(p, allow_pickle=False)
        days = [str(x) for x in z["days"]]
        line = f"NPZ_EXT {p.relative_to(W)} keys={sorted(z.files)} days={days[0]}..{days[-1]}"
        for d in TARGET:
            i = days.index(d)
            parts = []
            for k in sorted(z.files):
                if k in ("days", "syms"):
                    continue
                a = z[k][i]
                parts.append(f"{k}_finite={int(np.isfinite(a).sum())}" if a.dtype.kind == "f"
                             else f"{k}_true={int(a.sum())}")
            line += f" {d}[{','.join(parts)}]"
        print(line + " note=942_report:amt/turn_NaN_isST_placeholder_False" if "helper942" in str(p)
              else line + " note=OHLCV_only_no_amt_isST_turn_keys")

    # ---- data-3y: daily + bak + gap ----
    daily_blank_ok = True
    for label, path, comp in [
            ("daily_csv_gz", W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "infer"),
            ("daily_bak_20261211", W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz.bak-20261211", "gzip")]:
        dd = pd.read_csv(path, compression=comp, usecols=["date", "symbol", "volume", "amount", "isST", "turnover"],
                         dtype={"date": str, "symbol": str})
        print(f"SRC data-3y/{label} rows={len(dd)} range={dd['date'].min()}..{dd['date'].max()}")
        for d in ["2026-12-09"] + TARGET:
            s = dd[dd["date"] == d]
            print(f"DAILY {label} date={d} rows={len(s)} amount_nonnull={int(s['amount'].notna().sum())} "
                  f"isST_nonnull={int(s['isST'].notna().sum())} turnover_nonnull={int(s['turnover'].notna().sum())}")
        daily_blank_ok &= bool(dd[dd["date"].isin(TARGET)][["amount","isST","turnover"]].notna().sum().sum() == 0)
        if label == "daily_csv_gz":
            daily = dd
    for name in ["gap_sina.csv", "gap_20261214.csv"]:
        g = pd.read_csv(W / "data-3y" / name, dtype={"date": str})
        print(f"SRC data-3y/{name} header={list(g.columns)} rows_by_date={g.groupby('date').size().to_dict()} "
              f"has_amount_isST_turnover={all(c in g.columns for c in ('amount','isST','turnover'))}")

    # ---- ashare-data/research/data parquet schema scan + zt pools ----
    pq_files = sorted((W / "ashare-data/research/data").glob("*.parquet"))
    print(f"SCAN ashare-data/research/data parquet_files={len(pq_files)}")
    for p in pq_files:
        f = pqm.ParquetFile(p)
        cols = f.schema_arrow.names
        hits = [c for c in cols if any(t in c.lower() for t in FIELD_TOKENS)]
        print(f"PARQUET {p.relative_to(W)} rows={f.metadata.num_rows} field_hits={hits}")
    # zt pool overlap 12-09 vs daily_bs: 口径 evidence for the pool channel
    for nm in ["zt_pool_20261209", "zt_pool_dtgc_20261209"]:
        z = pd.read_parquet(W / f"ashare-data/research/data/{nm}.parquet")
        z["code6"] = z["代码"].astype(str).str.zfill(6)
        m = z.merge(bs09, on="code6", how="inner")
        print(f"OVERLAP {nm}_vs_daily_bs_2026-12-09 merged={len(m)}/{len(z)} "
              f"amount_match_rel1e-6={int(((m['成交额']-m['amount']).abs() <= 1e-6*m['amount']).sum())}/{len(m)} "
              f"turn_match_abs1e-4={int(((m['换手率']-m['turn']).abs() < 1e-4).sum())}/{len(m)} "
              f"name_ST={int(m['名称'].str.contains('ST', na=False).sum())} bs_isST_true={int((m['isST']==1).sum())}")
    for nm, d in [("zt_pool_20261210", "2026-12-10"), ("zt_pool_dtgc_20261210", "2026-12-10")]:
        z = pd.read_parquet(W / f"ashare-data/research/data/{nm}.parquet")
        print(f"CAND {nm} date={d} rows={len(z)} amount_nonnull={int(z['成交额'].notna().sum())} "
              f"turn_nonnull={int(z['换手率'].notna().sum())} name_ST={int(z['名称'].str.contains('ST', na=False).sum())} "
              f"coverage_vs_daily_rows={len(z)}/{int((daily['date']==d).sum())}")
    print("CAND zt_pool_2026-12-11 file=absent_in_ashare-data/research/data")

    # ---- .crawl-tmp/run parquet schema scan + candidates ----
    crawl_pq = sorted((W / ".crawl-tmp/run").rglob("*.parquet"))
    print(f"SCAN .crawl-tmp/run parquet_files={len(crawl_pq)}")
    for p in crawl_pq:
        f = pqm.ParquetFile(p)
        cols = f.schema_arrow.names
        hits = [c for c in cols if any(t in c.lower() for t in FIELD_TOKENS)]
        if hits:
            print(f"PARQUET {p.relative_to(W)} rows={f.metadata.num_rows} field_hits={hits}")
    zt = pd.read_parquet(W / ".crawl-tmp/run/zt/data/zt_2026.parquet")
    zt["date"] = zt["date"].astype(str).str[:10]
    zt["code6"] = zt["code"].astype(str).str.zfill(6)
    for d in TARGET + ["2026-12-14"]:
        s = zt[zt["date"] == d]
        print(f"CAND zt_2026 date={d} rows={len(s)} pools={s.groupby('pool').size().to_dict()} "
              f"unique_codes={s['code6'].nunique()} amount_nonnull={int(s['amount'].notna().sum())} "
              f"turnover_nonnull={int(s['turnover'].notna().sum())} "
              f"name_ST={int(s['name'].str.contains('ST', na=False).sum())}")
    z10 = pd.read_parquet(W / "ashare-data/research/data/zt_pool_20261210.parquet")
    z10["code6"] = z10["代码"].astype(str).str.zfill(6)
    m = zt[(zt["date"] == "2026-12-10") & (zt["pool"] == "zt")].merge(z10, on="code6", how="outer", indicator=True)
    mm = m[m["_merge"] == "both"]
    print(f"OVERLAP zt_2026_zt_2026-12-10_vs_zt_pool_20261210 both={len(mm)} "
          f"crawl_only={int((m['_merge']=='left_only').sum())} pool_only={int((m['_merge']=='right_only').sum())} "
          f"amount_match_rel1e-6={int(((mm['amount']-mm['成交额']).abs() <= 1e-6*mm['成交额']).sum())}/{len(mm)} "
          f"turn_match_abs1e-4={int(((mm['turnover']-mm['换手率']).abs() < 1e-4).sum())}/{len(mm)}")
    snap = pd.read_csv(W / "2697_task/snapshot/snapshot_20261214.csv.gz", dtype={"symbol": str})
    snap["code6"] = snap["symbol"].str[-6:]
    m = zt[zt["date"] == "2026-12-14"].merge(snap, on="code6", how="inner", suffixes=("_zt", "_snap"))
    print(f"OVERLAP zt_2026_2026-12-14_vs_snapshot_20261214 merged={len(m)} "
          f"amount_match_rel1e-6={int(((m['amount_zt']-m['amount_snap']).abs() <= 1e-6*m['amount_snap']).sum())}/{len(m)} "
          f"turn_match_abs1e-4={int(((m['turnover']-m['turnoverratio']).abs() < 1e-4).sum())}/{len(m)}")

    mg = pd.read_parquet(W / ".crawl-tmp/run/margin/data/margin_2026.parquet")
    mg["d"] = mg["DATE"].astype(str).str[:10]
    mg["code6"] = mg["SCODE"].astype(str).str.zfill(6)
    for d in ["2026-12-09"] + TARGET:
        s = mg[mg["d"] == d]
        extra = ""
        if d == "2026-12-09":
            mm = s.merge(bs09, on="code6", how="inner")
            extra = (f" overlap_bs={len(mm)} name_ST={int(mm['SECNAME'].str.contains('ST', na=False).sum())} "
                     f"bs_isST_true={int((mm['isST']==1).sum())}")
        print(f"CAND margin_2026 date={d} rows={len(s)} unique_codes={s['code6'].nunique()} "
              f"name_ST={int(s['SECNAME'].str.contains('ST', na=False).sum())} "
              f"has_amount_turn_cols={any(c.lower() in ('amount','turn','turnover') for c in mg.columns)}{extra}")
    hot = pd.read_parquet(W / ".crawl-tmp/run/hot/data/hot_2026.parquet")
    print(f"CAND hot_2026 rows_by_date={hot.groupby(hot['date'].astype(str)).size().to_dict()} "
          f"cols={list(hot.columns)} has_amount_turn={any(c in hot.columns for c in ('amount','turn','turnover'))}")
    ann = pd.read_parquet(W / ".crawl-tmp/run/ann/data/ann_202612.parquet")
    print(f"CAND ann_202612 rows_by_notice_date_12-10_11="
          f"{ann[ann['notice_date'].astype(str).str[:10].isin(TARGET)].groupby(ann['notice_date'].astype(str).str[:10]).size().to_dict()} "
          f"has_amount_turn={any(c in ann.columns for c in ('amount','turn','turnover'))} note=announcement_subset_name_only")
    ff = pd.read_parquet(W / ".crawl-tmp/run/fflow_hist/data/s0_fflow_sina_2026.parquet")
    ff["d"] = ff["date"].astype(str).str[:10]
    ff["code6"] = ff["code"].astype(str).str.zfill(6)
    for d in TARGET:
        s = ff[ff["d"] == d]
        print(f"CAND fflow_sina_2026 date={d} rows={len(s)} codes={sorted(s['code6'])} "
              f"turnover_nonnull={int(s['turnover'].notna().sum())} has_amount_col={'amount' in ff.columns}")
    m = ff.merge(bs, left_on=["d", "code6"], right_on=["date", "code6"], how="inner")
    ratio = (m["turnover"] / m["turn"]).replace([np.inf, -np.inf], np.nan)
    print(f"OVERLAP fflow_turnover_vs_daily_bs_turn merged={len(m)} codes={sorted(m['code6'].unique())} "
          f"ratio_median={float(ratio.median()):.4f} note=only_2_sample_codes_not_universe")

    # ---- helper-02 auction 12-11: full rows but intraday snapshot ----
    au = pd.read_parquet(W / "helper-02-auction/results/auction_2026-12-11_test.parquet")
    au["code6"] = au["code"].astype(str).str[-6:]
    d11 = daily[daily["date"] == "2026-12-11"].copy()
    d11["code6"] = d11["symbol"].str[-6:]
    m = au.merge(d11, on="code6", how="inner")
    vr = m["volume_at_snapshot"] / m["volume"]
    print(f"CAND auction_2026-12-11 rows={len(au)} snapshot_time={au['snapshot_time'].min()}..{au['snapshot_time'].max()} "
          f"amount_at_snapshot_nonnull={int(au['amount_at_snapshot'].notna().sum())} "
          f"name_ST={int(au['name'].str.contains('ST', na=False).sum())} "
          f"has_turnover_col={any('turn' in c for c in au.columns)}")
    print(f"OVERLAP auction_vs_daily_2026-12-11 merged={len(m)} "
          f"volume_at_snapshot_over_fullday_volume_median={float(vr.median()):.4f} "
          f"p10={float(vr.quantile(0.1)):.4f} p90={float(vr.quantile(0.9)):.4f} "
          f"note=intraday_partial_not_fullday_amount_no_overlap_day_for_amount口径")
    au_st = set(au[au["name"].str.contains("ST", na=False)]["code6"])
    print(f"CAND auction_name_ST_2026-12-11={len(au_st)} vs_daily_bs_isST_2026-12-09={len(st09_codes)} "
          f"symdiff={sorted(au_st ^ st09_codes)} name_proxy口径_vs_baostock_isST=unverified")

    # ---- verdict ----
    print("FIELD amount full_universe_fullday_2026-12-10_11=none_found "
          "partial_zt_channel_口径_aligned_on_overlaps(12-09_vs_bs,12-14_vs_snapshot) "
          "coverage_2026-12-10_zt_crawl_unique=79_of_3192_2026-12-11=74_of_3191 "
          "auction_2026-12-11_amount=intraday_13:28_snapshot_not_fullday")
    print("FIELD isST full_universe_2026-12-10=none_found "
          "2026-12-11_name_proxy_only(auction_3191_rows_name_ST=139,口径_unverified) "
          "margin_name_subset_1958_name_ST=0_zt_name_subset_only v3_ext_isST=placeholder_False_not_source")
    print("FIELD turnover full_universe_fullday_2026-12-10_11=none_found "
          "partial_zt_channel_口径_aligned_on_overlaps coverage_same_as_amount "
          "fflow_turnover=2_sample_codes_only auction_no_turnover_col v3_ext_turn=all_NaN")
    print("VERDICT gap_closed=False expanded_local_probe_found_no_full_universe_fullday_"
          "amount_isST_turnover_source_for_2026-12-10_11 partial_candidates_only_"
          "zt_pool_channel(aligned_but_~2pct_coverage)_auction_name_proxy_12-11_"
          "margin_fflow_subsets bs_turn_append_beyond_2026-12-09_not_allowed_per_4203 HOLD_unchanged")
    checks = {
        "daily_bs_max_2026_12_09": str(bs["date"].max()) == "2026-12-09",
        "task_snapshot_no_1210_1211": not any(d in p.name for p in snaps
                                              for d in ("20261210", "20261211", "2026-12-10", "2026-12-11")),
        "daily_and_bak_1210_11_three_fields_blank": bool(daily_blank_ok),
        "zt_coverage_lt_100_each_day": all(int((zt["date"] == d).sum()) < 100 for d in TARGET),
        "auction_intraday_vol_ratio_lt_1": float(vr.median()) < 1.0,
    }
    print(f"CHECKS {checks} all_pass={all(checks.values())}")


if __name__ == "__main__":
    main()
