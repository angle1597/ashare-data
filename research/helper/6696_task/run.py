#!/usr/bin/env python3
"""6696 16:45后96项/STOP首查实查: 12-18 16:45后查Release tag auction
资产 aucseries_202612.parquet 元数据+内容日期集合, 判定是否由1日(6535:仅2026-12-17,
1190430B,222333行)变2日、fetch静默失败(6540)是否发生. 只报计数不改工作流.
经 gh_pat.py 拉元数据与最近workflow runs(403/429立停); 资产本体经公开Release
下载链接拉取(不带凭据)只数日期/行数. 需pandas+pyarrow(本地 PYTHONPATH=~/workspace/.pylibs)."""
import json, os, subprocess, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
NAME = "aucseries_202612.parquet"
BASE = "https://github.com/angle1597/ashare-data/releases/download/auction/"
PREV = dict(size=1190430, dates="2026-12-17", rows=222333,
            updated="2026-12-17T15:24:11Z")  # 6535/6540 实查基线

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
    lines = []
    rel = gh("get-release", "angle1597", "ashare-data", "auction")
    p = rel.get("payload", rel)
    assets = p.get("assets", [])
    lines.append(f"release_tag=auction status={rel.get('status')} assets_returned={len(assets)}")
    tgt = [a for a in assets if a.get("name") == NAME]
    lines.append(f"target_asset_count={len(tgt)}")
    if len(tgt) != 1:
        lines.append("verdict=asset_missing_or_duplicate_unverified")
        lines.append("formal_pass=0")
        out = "\n".join(lines) + "\n"
        open(os.path.join(HERE, "output.txt"), "w").write(out); print(out, end=""); return
    a = tgt[0]
    lines.append(f"asset name={a['name']} size={a['size']} created_at={a['created_at']} "
                 f"updated_at={a['updated_at']} download_count={a.get('download_count')}")
    lines.append(f"prev_6535 size={PREV['size']} updated_at={PREV['updated']} dates={PREV['dates']} rows={PREV['rows']}")
    lines.append(f"size_delta={a['size']-PREV['size']} updated_changed={a['updated_at']!=PREV['updated']}")
    # 最近 workflow runs: 今日 crawl-auction 是否出现(16:45首查)
    runs = gh("list-runs", "angle1597", "ashare-data")
    rp = runs.get("payload", runs)
    wr = rp.get("workflow_runs", [])
    lines.append(f"runs_total_count={rp.get('total_count')} runs_returned={len(wr)}")
    for r in wr:
        lines.append(f"run name={r.get('name')} id={r.get('id')} event={r.get('event')} "
                     f"status={r.get('status')} conclusion={r.get('conclusion')} created_at={r.get('created_at')}")
    today_auction = [r for r in wr if r.get("name") == "crawl-auction"
                     and str(r.get("created_at", "")).startswith("2026-12-18")]
    lines.append(f"today_2026-12-18_crawl_auction_runs_in_latest5={len(today_auction)}")
    # 下载资产本体数日期集合(只报计数)
    import pandas as pd
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, NAME)
        urllib.request.urlretrieve(BASE + NAME, path)
        lines.append(f"downloaded_bytes={os.path.getsize(path)} size_match_metadata={os.path.getsize(path)==a['size']}")
        df = pd.read_parquet(path, columns=["date", "code"])
    dates = sorted(df["date"].astype(str).unique())
    lines.append(f"rows={len(df)} dates={','.join(dates)} n_days={len(dates)}")
    for d in dates:
        sub = df[df["date"].astype(str) == d]
        lines.append(f"date={d} rows={len(sub)} codes={sub['code'].nunique()}")
    lines.append(f"accumulated_days={len(dates)}/20 short_of_20={20-len(dates)}")
    thickened = len(dates) >= 2 and "2026-12-17" in dates and "2026-12-18" in dates
    history_wiped = "2026-12-17" not in dates
    lines.append(f"thickened_1_to_2={thickened} history_2026-12-17_present={'2026-12-17' in dates} "
                 f"fetch_silent_wipe_evidence={history_wiped}")
    if thickened:
        verdict = "thickened_to_2_days_append_ok_no_wipe"
    elif dates == ["2026-12-17"]:
        verdict = "still_1_day_no_new_publish_yet_no_wipe"
    elif history_wiped:
        verdict = "history_wiped_fetch_silent_failure_suspected"
    else:
        verdict = "other_date_set_unverified"
    lines.append(f"verdict={verdict}")
    lines.append("stop96_judgement=not_schedulable_until_20_days; first_check_only_no_stop_conclusion")
    lines.append("note=only_counts_no_workflow_change; returns_not_run; cost_assumption_unchanged")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")

if __name__ == "__main__":
    main()
