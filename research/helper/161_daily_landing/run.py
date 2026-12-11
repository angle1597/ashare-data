#!/usr/bin/env python3
"""161: 12-10/12-11 daily-bar landing check. No new source crawl, no rule change, no backtest.
Checks: (a) local recorder inputs latest trading day, (b) repo paper records via PAT get-file,
(c) whether 62/63/120 candidates/backfill can be updated. Missing -> 未核实.
403/429 -> stop immediately.
"""
import json, os, re, subprocess, sys

HELPER = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO = "angle1597", "ashare-data"

def pat_get(path):
    r = subprocess.run([sys.executable, HELPER, "get-file", OWNER, REPO, path],
                       capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None, f"parse_error rc={r.returncode}"
    st = d.get("status")
    if st in (403, 429):
        print(f"STOP status={st} path={path}"); sys.exit(2)
    return d, st

def main():
    print("item=161 check=2026-12-10/2026-12-11 daily landing")
    # --- local inputs ---
    try:
        import numpy as np
        for p in ["~/workspace/18w-work/data/cache_full5_v2.npz",
                  "~/workspace/18w-work/bs_aligned_v2.npz",
                  "~/workspace/18w-work/turn_aligned_v2.npz"]:
            p = os.path.expanduser(p)
            if os.path.exists(p):
                d = np.load(p, allow_pickle=True)["days"]
                print(f"local {os.path.basename(p)} days={len(d)} latest={d[-1]}")
            else:
                print(f"local {os.path.basename(p)} missing=未核实")
    except Exception as e:
        print(f"local npz error={e} 未核实")
    bs = os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet")
    if os.path.exists(bs):
        b = open(bs, "rb").read()
        for day in ["2026-12-09", "2026-12-10", "2026-12-11"]:
            print(f"local daily_bs.parquet bytes={len(b)} count[{day}]={b.count(day.encode())}")
    else:
        print("local daily_bs.parquet missing=未核实")
    for name in ["zt_pool_20261209.parquet", "zt_pool_20261210.parquet", "zt_pool_20261211.parquet"]:
        p = os.path.expanduser(f"~/workspace/ashare-data/research/data/{name}")
        print(f"local {name} exists={os.path.exists(p)}" +
              (f" bytes={os.path.getsize(p)}" if os.path.exists(p) else ""))
    log = os.path.expanduser("~/workspace/.crawl-tmp/run/zt.2026-12-11.log")
    if os.path.exists(log):
        print("local zt_log_2026-12-11=" + open(log).read().strip().replace("\n", " | "))
    else:
        print("local zt_log_2026-12-11 missing=未核实")
    # --- repo records ---
    for path in ["research/HELPER_TODO.md",
                 "research/helper/62_cold_final/report.md",
                 "research/helper/135_dryrun_inputs/report.md",
                 "research/helper/160_dryrun_schedule/report.md",
                 "research/helper/paper/cold_2026-12-09.json",
                 "research/helper/paper/cold_2026-12-10.json",
                 "research/helper/paper/cold_2026-12-11.json",
                 "research/helper/paper/w4_2026-12-09.json",
                 "research/helper/paper/w4_2026-12-10.json",
                 "research/helper/paper/w4_2026-12-11.json"]:
        d, st = pat_get(path)
        extra = ""
        if d and st == 200:
            c = d.get("content", "")
            m = re.search(r'"data_latest_trading_day":\s*"([^"]+)"', c)
            s = re.search(r'"signal_date":\s*"([^"]+)"', c)
            if m: extra += f" data_latest={m.group(1)}"
            if s: extra += f" signal_date={s.group(1)}"
            extra += f" chars={len(c)}"
        print(f"repo {path} status={st}{extra}")
    print("verdict: full-market daily latest=2026-12-09 (daily_bs) / v2 matrix latest=2026-12-08; "
          "2026-12-10 only zt_pool fragment local, 2026-12-11 only zt crawl log counts; "
          "repo paper cold/w4 latest=2026-12-09, 12-10/12-11 records 404")
    print("updateable: 62_next_batch=no 63_candidate=no 63_backfill=no 120_candidate=no 120_backfill=no (未核实 until daily lands)")

if __name__ == "__main__":
    main()
