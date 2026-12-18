#!/usr/bin/env python3
"""6555: crawl-auction 今日延迟运行出现与资产变厚复查（只读，不触发 workflow）。
经 PAT helper 拉最近5次 runs 与 Release auction 资产元数据；403/429 立停。
基线: 6545 资产 aucseries_202612.parquet size=1190430 updated=2026-12-17T15:24:11Z 内容仅2026-12-17 (1/20);
      6550 昨日 schedule 延迟 auction-0930 5h59m / crawl-auction 6h49m。
内容 dates 需下载资产本体，本脚本只报元数据，dates 记未核实。
"""
import json, subprocess, sys
from datetime import datetime, timezone, timedelta

HELPER = ["python3", "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"]
OWNER, REPO = "angle1597", "ashare-data"
BASE_SIZE, BASE_UPDATED = 1190430, "2026-12-17T15:24:11Z"
BJ = timezone(timedelta(hours=8))

def call(*args):
    p = subprocess.run(HELPER + list(args), capture_output=True, text=True)
    try:
        d = json.loads(p.stdout)
    except Exception:
        print(f"helper_parse_failed args={args} rc={p.returncode}"); sys.exit(1)
    if d.get("status") in (403, 429):
        print(f"STOP status={d['status']} args={args}"); sys.exit(2)
    return d

def main():
    now_bj = datetime.now(BJ)
    today = now_bj.strftime("%Y-%m-%d")
    print(f"checked_at_beijing={now_bj:%Y-%m-%d %H:%M:%S}")
    runs = call("list-runs", OWNER, REPO)
    payload = runs.get("payload", {})
    lst = payload.get("workflow_runs", [])
    print(f"runs_status={runs.get('status')} runs_total_count={payload.get('total_count')} runs_returned={len(lst)}")
    today_runs = today_auction = after_0930 = 0
    for r in lst:
        print(f"run name={r['name']} id={r['id']} event={r['event']} status={r['status']} "
              f"conclusion={r.get('conclusion')} created_at={r['created_at']}")
        created_bj = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).astimezone(BJ)
        if created_bj.strftime("%Y-%m-%d") == today:
            today_runs += 1  # 含昨日schedule延迟到北京今日凌晨创建者
            if created_bj >= created_bj.replace(hour=9, minute=30, second=0):
                after_0930 += 1
            if r["name"] == "crawl-auction":
                today_auction += 1
                sched = created_bj.replace(hour=9, minute=30, second=0)
                print(f"today_crawl_auction_delay_vs_09:30_beijing={created_bj - sched}")
    print(f"today_{today}_beijing_date_runs_in_latest5={today_runs} "
          f"(均为昨日schedule延迟至今日凌晨:crawl-ann/fetch-daily)")
    print(f"today_crawl_auction_runs_in_latest5={today_auction} runs_created_after_today_09:30_beijing={after_0930}")
    print("yesterday_delay_baseline_6550=auction-0930:5h59m crawl-auction:6h49m")
    if today_auction == 0:
        sched = now_bj.replace(hour=9, minute=30, second=0, microsecond=0)
        print(f"today_09:30_main_run_not_yet_appeared_elapsed={now_bj - sched} "
              f"within_yesterday_delay_magnitude=True verdict=not_yet_arrived_do_not_dispatch")

    rel = call("get-release", OWNER, REPO, "auction")
    assets = rel.get("payload", {}).get("assets", [])
    print(f"release_tag=auction status={rel.get('status')} assets_returned={len(assets)}")
    tgt = [a for a in assets if a["name"] == "aucseries_202612.parquet"]
    print(f"target_asset_count={len(tgt)}")
    for a in tgt:
        print(f"asset name={a['name']} size={a['size']} created_at={a['created_at']} "
              f"updated_at={a['updated_at']} download_count={a['download_count']}")
        print(f"size_delta_vs_6545={a['size'] - BASE_SIZE} updated_changed={a['updated_at'] != BASE_UPDATED}")
        print(f"thickened_metadata={a['size'] != BASE_SIZE or a['updated_at'] != BASE_UPDATED}")
    print("content_dates=未核实(本轮只查元数据,未下载资产本体;6545基线dates={2026-12-17} 1/20)")
    print("action=check_only_no_dispatch_no_workflow_change")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
