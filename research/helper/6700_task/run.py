#!/usr/bin/env python3
"""6700 aucseries 12-18行数偏少核查: 只读Release tag auction资产
aucseries_202612.parquet, 按date/code/time计数对账12-17(222333行) vs
12-18(143175行, 6696实查), 判定12-18是否残缺日、防残缺日计入20日.
不改工作流, 不跑收益. 经gh_pat.py拉元数据(403/429立停), 资产本体经公开
Release链接下载. 需pandas+pyarrow (PYTHONPATH=~/workspace/.pylibs)."""
import json, os, subprocess, sys, tempfile, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
NAME = "aucseries_202612.parquet"
BASE = "https://github.com/angle1597/ashare-data/releases/download/auction/"
D17, D18 = "2026-12-17", "2026-12-18"

def gh(*args):
    r = subprocess.run([sys.executable, GH, *args], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(f"gh_pat_parse_fail args={args} rc={r.returncode}"); sys.exit(1)
    if d.get("status") in (403, 429):
        print(f"STOP status={d['status']} args={args}"); sys.exit(1)
    return d

def main():
    L = []
    rel = gh("get-release", "angle1597", "ashare-data", "auction")
    p = rel.get("payload", rel); assets = p.get("assets", [])
    L.append(f"release_tag=auction status={rel.get('status')} assets_returned={len(assets)}")
    tgt = [a for a in assets if a.get("name") == NAME]
    L.append(f"target_asset_count={len(tgt)}")
    if len(tgt) != 1:
        L += ["verdict=asset_missing_or_duplicate_unverified", "formal_pass=0"]
        out = "\n".join(L) + "\n"
        open(os.path.join(HERE, "output.txt"), "w").write(out); print(out, end=""); return
    a = tgt[0]
    L.append(f"asset name={a['name']} size={a['size']} created_at={a['created_at']} "
             f"updated_at={a['updated_at']} download_count={a.get('download_count')}")
    # 最近runs: 12-18 crawl-auction 时点 (资产更新时点 vs 收盘竞价14:57-15:00)
    runs = gh("list-runs", "angle1597", "ashare-data")
    rp = runs.get("payload", runs); wr = rp.get("workflow_runs", [])
    L.append(f"runs_total_count={rp.get('total_count')} runs_returned={len(wr)}")
    for r in wr:
        L.append(f"run name={r.get('name')} id={r.get('id')} event={r.get('event')} "
                 f"status={r.get('status')} conclusion={r.get('conclusion')} created_at={r.get('created_at')}")
    import pandas as pd
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, NAME)
        urllib.request.urlretrieve(BASE + NAME, path)
        L.append(f"downloaded_bytes={os.path.getsize(path)} size_match_metadata={os.path.getsize(path)==a['size']}")
        df = pd.read_parquet(path)
    L.append(f"rows={len(df)} cols={','.join(df.columns)}")
    df["date"] = df["date"].astype(str); df["code"] = df["code"].astype(str)
    df["time"] = df["time"].astype(str)
    dates = sorted(df["date"].unique())
    L.append(f"dates={','.join(dates)} n_days={len(dates)}")
    L.append(f"nulls=" + ",".join(f"{c}:{int(df[c].isna().sum())}" for c in df.columns))
    L.append(f"dup_keys_date_code_time={int(df.duplicated(['date','code','time']).sum())}")
    subs = {}
    for d in dates:
        s = df[df["date"] == d]; subs[d] = s
        open_s = s[s["time"] <= "09:25:00"]; close_s = s[s["time"] > "09:25:00"]
        per_code = s.groupby("code").size()
        per_code_open = open_s.groupby("code").size()
        hhmm = Counter(t[:5] for t in s["time"])
        L.append(f"date={d} rows={len(s)} codes={s['code'].nunique()} "
                 f"open_rows_le_092500={len(open_s)} open_codes={open_s['code'].nunique()} "
                 f"close_rows_gt_092500={len(close_s)} close_codes={close_s['code'].nunique()}")
        L.append(f"date={d} time_min={s['time'].min()} time_max={s['time'].max()} "
                 f"distinct_times={s['time'].nunique()} "
                 f"open_time_max={open_s['time'].max() if len(open_s) else 'NA'} "
                 f"close_time_min={close_s['time'].min() if len(close_s) else 'NA'} "
                 f"close_time_max={close_s['time'].max() if len(close_s) else 'NA'}")
        L.append(f"date={d} rows_per_code min={int(per_code.min())} p10={per_code.quantile(.1):.1f} "
                 f"p50={per_code.quantile(.5):.1f} p90={per_code.quantile(.9):.1f} max={int(per_code.max())} mean={per_code.mean():.2f}")
        if len(per_code_open):
            L.append(f"date={d} open_rows_per_code min={int(per_code_open.min())} p10={per_code_open.quantile(.1):.1f} "
                     f"p50={per_code_open.quantile(.5):.1f} p90={per_code_open.quantile(.9):.1f} max={int(per_code_open.max())} mean={per_code_open.mean():.2f}")
        L.append(f"date={d} hhmm_top=" + ",".join(f"{k}:{v}" for k, v in sorted(hhmm.items())))
        # 末快照覆盖 (6530口径: 每code time<=09:25:00最大time一行)
        if len(open_s):
            idx = open_s.sort_values("time").groupby("code").tail(1)
            L.append(f"date={d} last_snapshot_codes={len(idx)} last_time_mode={idx['time'].mode().iloc[0]} "
                     f"last_time_min={idx['time'].min()} last_time_max={idx['time'].max()} "
                     f"matched_vol_median={idx['matched_vol'].median():.1f} unmatched_vol_median={idx['unmatched_vol'].median():.1f}")
    if D17 in subs and D18 in subs:
        s17, s18 = subs[D17], subs[D18]
        c17, c18 = set(s17["code"]), set(s18["code"])
        o17 = s17[s17["time"] <= "09:25:00"]; o18 = s18[s18["time"] <= "09:25:00"]
        cl17 = s17[s17["time"] > "09:25:00"]; cl18 = s18[s18["time"] > "09:25:00"]
        L.append(f"diff_total_rows_18_minus_17={len(s18)-len(s17)} ratio_18_over_17={len(s18)/len(s17):.4f}")
        L.append(f"diff_open_rows={len(o18)-len(o17)} ratio_open={len(o18)/max(len(o17),1):.4f} "
                 f"diff_close_rows={len(cl18)-len(cl17)} ratio_close={len(cl18)/max(len(cl17),1):.4f}")
        L.append(f"codes_both={len(c17 & c18)} only_17={len(c17-c18)} only_18={len(c18-c17)} "
                 f"only_17_sample={','.join(sorted(c17-c18)[:10])} only_18_sample={','.join(sorted(c18-c17)[:10])}")
        oc17, oc18 = set(o17["code"]), set(o18["code"])
        L.append(f"open_codes_both={len(oc17 & oc18)} open_only_17={len(oc17-oc18)} open_only_18={len(oc18-oc17)}")
        # 同code开盘行数差分布 (两日都有开盘快照者)
        n17 = o17.groupby("code").size(); n18 = o18.groupby("code").size()
        both = sorted(oc17 & oc18)
        delta = (n18[both] - n17[both])
        L.append(f"open_rows_per_code_delta_both n={len(both)} min={int(delta.min())} p10={delta.quantile(.1):.1f} "
                 f"p50={delta.quantile(.5):.1f} p90={delta.quantile(.9):.1f} max={int(delta.max())} mean={delta.mean():.2f} "
                 f"share_abs_delta_le2={(delta.abs()<=2).mean():.4f}")
        # 时点集合差: 开盘distinct time
        t17, t18 = set(o17["time"]), set(o18["time"])
        L.append(f"open_distinct_times 17={len(t17)} 18={len(t18)} both={len(t17&t18)} only17={len(t17-t18)} only18={len(t18-t17)}")
        ct17, ct18 = set(cl17["time"]), set(cl18["time"])
        L.append(f"close_distinct_times 17={len(ct17)} 18={len(ct18)} both={len(ct17&ct18)} only17={len(ct17-ct18)} only18={len(ct18-ct17)}")
        # 判定: 缺口是否集中在收盘段
        total_gap = len(s17) - len(s18); close_gap = len(cl17) - len(cl18); open_gap = len(o17) - len(o18)
        L.append(f"gap_total={total_gap} gap_close={close_gap} gap_open={open_gap} "
                 f"close_share_of_gap={close_gap/total_gap:.4f}" if total_gap else "gap_total=0")
        open_intact = len(o18) >= 0.95 * len(o17) and len(oc18) >= 0.99 * len(oc17)
        close_missing = len(cl18) < 0.5 * len(cl17)
        L.append(f"open_segment_intact_ge95pct_rows={open_intact} close_segment_lt50pct_of_17={close_missing}")
        if open_intact and close_missing:
            verdict = "gap_concentrated_in_close_segment_open_segment_intact"
        elif not open_intact:
            verdict = "open_segment_also_short_incomplete_day_suspected"
        else:
            verdict = "other_pattern_unverified"
        L.append(f"verdict={verdict}")
    L.append("note=only_counts_no_workflow_change; returns_not_run; cause_beyond_counts_unverified")
    L.append("formal_pass=0")
    out = "\n".join(L) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")

if __name__ == "__main__":
    main()
