#!/usr/bin/env python3
"""HELPER 6758: read-only reconciliation of today's workflow runs.

Calls the PAT helper twice (list-runs latest 5 + get-release data-latest).
No dispatch, no push. On 403/429: record and stop, no retry, no second call.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HELPER = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
OWNER, REPO = "angle1597", "ashare-data"
WINDOW_START = datetime(2026, 12, 18, 10, 30, tzinfo=timezone.utc)  # Beijing 18:30
EXPECTED_DAILY_BS_SIZE = 195219878
BEIJING = timezone(timedelta(hours=8))


def call_helper(*args):
    proc = subprocess.run(
        [sys.executable, HELPER, *args],
        capture_output=True, text=True, timeout=120,
    )
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"status": None, "payload": {"raw_stdout": proc.stdout[:500],
                                             "stderr": proc.stderr[:500],
                                             "returncode": proc.returncode}}


def parse_ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def main():
    print("HELPER 6758 今日全部workflow运行清单对账 (只读, latest 5)")
    print(f"window_start_utc={WINDOW_START.strftime('%Y-%m-%dT%H:%M:%SZ')} "
          f"window_start_beijing={WINDOW_START.astimezone(BEIJING).strftime('%Y-%m-%d %H:%M')}")

    runs_resp = call_helper("list-runs", OWNER, REPO)
    status = runs_resp.get("status")
    print(f"list-runs status={status}")
    if status in (403, 429):
        print(f"STOP: list-runs returned {status}; recorded, no retry, get-release not called")
        print("formal_pass=0")
        return
    runs = (runs_resp.get("payload") or {}).get("workflow_runs") or []
    print(f"runs_returned={len(runs)}")
    in_window = []
    fetch_daily_today = []
    for i, r in enumerate(runs, 1):
        created_raw = r.get("created_at") or ""
        try:
            created = parse_ts(created_raw)
            beijing = created.astimezone(BEIJING).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            created, beijing = None, "未核实"
        name = r.get("name")
        print(f"[{i}] name={name} id={r.get('id')} path={r.get('path')} "
              f"created_at_utc={created_raw} created_at_beijing={beijing} "
              f"status={r.get('status')} conclusion={r.get('conclusion')} event={r.get('event')}")
        if created is not None and created >= WINDOW_START:
            in_window.append(r)
        if (name and "fetch-daily" in str(name) and created is not None
                and created.astimezone(BEIJING).date().isoformat() == "2026-12-18"):
            fetch_daily_today.append(r)
    print(f"new_runs_in_window_count={len(in_window)}")
    for r in in_window:
        print(f"  in_window: name={r.get('name')} created_at_utc={r.get('created_at')} "
              f"status={r.get('status')} conclusion={r.get('conclusion')}")
    if runs and not in_window:
        print("window_judgment=latest5全部早于窗口起点 => 窗口内无新运行")
    elif in_window:
        print("window_judgment=latest5内有窗口内新运行(计数为下界, 更早同窗口运行可能被挤出latest5)")
    else:
        print("window_judgment=未核实(latest5为空)")
    print(f"fetch_daily_today_in_latest5={len(fetch_daily_today)}")
    for r in fetch_daily_today:
        print(f"  fetch-daily: created_at_utc={r.get('created_at')} "
              f"status={r.get('status')} conclusion={r.get('conclusion')}")

    rel_resp = call_helper("get-release", OWNER, REPO, "data-latest")
    rstatus = rel_resp.get("status")
    print(f"get-release data-latest status={rstatus}")
    if rstatus in (403, 429):
        print(f"STOP: get-release returned {rstatus}; recorded, no retry")
        print("formal_pass=0")
        return
    payload = rel_resp.get("payload") or {}
    assets = payload.get("assets") or []
    print(f"release_tag={payload.get('tag_name')} assets_returned={len(assets)}")
    daily_bs = [a for a in assets if a.get("name") == "daily_bs.parquet"]
    if daily_bs:
        a = daily_bs[0]
        print(f"daily_bs.parquet size={a.get('size')} updated_at={a.get('updated_at')} "
              f"expected={EXPECTED_DAILY_BS_SIZE} "
              f"size_unchanged={int(a.get('size') == EXPECTED_DAILY_BS_SIZE)}")
    else:
        print("daily_bs.parquet NOT_FOUND in data-latest assets; size=未核实")
        for a in assets:
            print(f"  asset name={a.get('name')} size={a.get('size')} updated_at={a.get('updated_at')}")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
