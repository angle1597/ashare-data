#!/usr/bin/env python3
"""HELPER 6733 预查: 只读 list-runs, 不 dispatch、不改工作流。
时间换算: 北京时间 = UTC+8。
403/429: 停记, 不重试。
"""
import json, subprocess, sys
from datetime import datetime, timezone, timedelta

HELPER = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
# 若 home 不同, 上面路径按任务给定 ~/workspace/... 展开; 保留可复跑性检查
import os
HELPER = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
BJ = timezone(timedelta(hours=8))

def bj(iso):
    if not iso:
        return "-"
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return dt.astimezone(BJ).strftime("%Y-%m-%d %H:%M:%S")

def main():
    now_utc = datetime.now(timezone.utc)
    print(f"check_utc={now_utc.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print(f"check_beijing={now_utc.astimezone(BJ).strftime('%Y-%m-%d %H:%M:%S')} CST (UTC+8)")
    print("command=python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py list-runs angle1597 ashare-data")
    p = subprocess.run([sys.executable, HELPER, "list-runs", "angle1597", "ashare-data"],
                       capture_output=True, text=True)
    print(f"helper_exit={p.returncode}")
    if p.returncode != 0:
        print("helper_stderr_tail=" + (p.stderr or "")[-500:])
        print("verdict=helper_failed_stop")
        return
    try:
        data = json.loads(p.stdout)
    except Exception as e:
        print(f"parse_error={e}")
        print("stdout_head=" + p.stdout[:500])
        return
    status = data.get("status")
    print(f"api_status={status}")
    if status in (403, 429):
        print("verdict=403_429_stop_no_retry")
        return
    payload = data.get("payload") or {}
    runs = payload.get("workflow_runs") or []
    print(f"total_count={payload.get('total_count')}")
    print(f"returned_runs={len(runs)}")
    today_bj = now_utc.astimezone(BJ).strftime("%Y-%m-%d")
    print(f"today_beijing={today_bj}")
    for i, r in enumerate(runs):
        print(f"run[{i}] name={r.get('name')} id={r.get('id')} run_number={r.get('run_number')} "
              f"event={r.get('event')} status={r.get('status')} conclusion={r.get('conclusion')} "
              f"created_at_utc={r.get('created_at')} created_beijing={bj(r.get('created_at'))} "
              f"updated_beijing={bj(r.get('updated_at'))} path={r.get('path')}")
    for target in ("fetch-daily", "crawl-auction"):
        hits = [r for r in runs if target in (r.get("name") or "") or target in (r.get("path") or "")]
        today_hits = [r for r in hits if bj(r.get("created_at")).startswith(today_bj)]
        print(f"target={target} hits_in_returned={len(hits)} today_hits={len(today_hits)}")
        for r in hits:
            print(f"  hit name={r.get('name')} id={r.get('id')} created_beijing={bj(r.get('created_at'))} "
                  f"status={r.get('status')} conclusion={r.get('conclusion')}")
        if not today_hits:
            print(f"  verdict_{target}=not_seen_in_returned_list_today_not_yet_or_beyond_window")
    print("note=list-runs only returns recent runs (task says recent 5); absence in window != proof of no run today if window truncated")
    # 只读确认 cron (get-file), 不 dispatch、不改工作流
    for wf in (".github/workflows/fetch-daily.yml", ".github/workflows/crawl-auction.yml"):
        q = subprocess.run([sys.executable, HELPER, "get-file", "angle1597", "ashare-data", wf],
                           capture_output=True, text=True)
        print(f"get_file={wf} exit={q.returncode}")
        if q.returncode != 0:
            print("  get_file_failed_stop")
            continue
        try:
            d = json.loads(q.stdout)
        except Exception as e:
            print(f"  parse_error={e}")
            continue
        print(f"  api_status={d.get('status')}")
        if d.get("status") in (403, 429):
            print("  verdict=403_429_stop_no_retry")
            continue
        for line in (d.get("content") or "").splitlines():
            if "cron:" in line:
                print(f"  {line.strip()}")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
