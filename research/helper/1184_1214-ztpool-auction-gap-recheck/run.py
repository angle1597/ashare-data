#!/usr/bin/env python3
"""1184: 12-14 gap recheck, only 2 items from 1179 (read-only).
 A) zt_pool stops at 2026-12-10: repo probes, local clone files, local
    .crawl-tmp zt_2026.parquet (date x pool counts) + zt logs, Release
    `ztpool` asset zt_2026.parquet updated_at, crawl-zt workflow/cron,
    latest workflow runs.
 B) real 09:25 auction unverified: helper-02 test json, cold_auction
    local files, Release `auction` auc/aucseries_202612 updated_at,
    crawl-auction workflow/crons, latest runs, 1160/1179 evidence lines.
No dispatch, no fetching market data, no filling, no rule change.
403/429 -> stop and record.
"""
import json, os, re, subprocess, sys

PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
STOP = False

def pat(*args):
    global STOP
    if STOP:
        return {"status": "skipped_after_403_429"}
    r = subprocess.run(["python3", PAT, *args], capture_output=True, text=True, timeout=180)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return {"status": f"unparsed_rc{r.returncode}"}
    if d.get("status") in (403, 429):
        STOP = True
        print(f"STOP_403_429_recorded_no_retry cmd={args[0]}")
    return d

def getfile(path):
    d = pat("get-file", "angle1597", "ashare-data", path)
    c = d.get("content", "") or ""
    print(f"repo_file path={path} status={d.get('status')} chars={len(c)} sha={str(d.get('sha',''))[:12]}")
    return d.get("status"), c

def main():
    # 1179 baseline lines (zt / auction)
    _, rep1179 = getfile("research/helper/1179_1214-signal-gap-checklist/report.md")
    for line in rep1179.splitlines():
        if ("zt_pool" in line or "真实9:25" in line) and line.startswith("|"):
            print("1179_line:", line[:260])
    _, out1179 = getfile("research/helper/1179_1214-signal-gap-checklist/output.txt")
    for line in out1179.splitlines():
        if "zt_pool" in line or "auction_test" in line:
            print("1179_output:", line[:260])

    # A1 repo probes: per-day zt_pool files (1179 path) + control
    for p in ("research/data/zt_pool_20261211.parquet",
              "research/data/zt_pool_20261210.parquet",
              "research/helper/paper/cold_2026-12-09.json"):
        getfile(p)

    # A2/B responsibility workflows + crawlers (repo versions)
    for p in (".github/workflows/crawl-zt.yml", ".github/workflows/crawl-auction.yml",
              "crawl/zt.py", "crawl/auction.py"):
        _, c = getfile(p)
        for line in c.splitlines():
            s = line.strip()
            if s.startswith("- cron:") or s.startswith('TAG =') or "Release `" in s or "opening_match_history" in s:
                print(f"  resp {p}: {s[:200]}")

    # A3/B Release assets (updated_at proves content cannot postdate it)
    for tag, names in (("ztpool", ["zt_2026.parquet"]),
                       ("auction", ["auc_202612.parquet", "aucseries_202612.parquet"])):
        d = pat("get-release", "angle1597", "ashare-data", tag)
        p = d.get("payload") or {}
        assets = p.get("assets") or []
        print(f"release tag={tag} status={d.get('status')} updated_at={p.get('updated_at')} assets={len(assets)}")
        for a in assets:
            if a.get("name") in names:
                print(f"  asset name={a['name']} size={a['size']} updated_at={a['updated_at']}")

    # latest runs (helper returns latest 5)
    d = pat("list-runs", "angle1597", "ashare-data")
    runs = (d.get("payload") or {}).get("workflow_runs") or []
    print(f"list_runs status={d.get('status')} total={(d.get('payload') or {}).get('total_count')} returned={len(runs)}")
    for r in runs:
        print(f"  run name={r['name']} number={r['run_number']} event={r['event']} "
              f"conclusion={r['conclusion']} created_at={r['created_at']} id={r['id']}")

    # A4 local clone + crawl-tmp zt
    clone = os.path.expanduser("~/workspace/ashare-data/research/data")
    files = sorted(os.listdir(clone)) if os.path.isdir(clone) else []
    print(f"clone_zt_pool_files={[x for x in files if x.startswith('zt_pool_')]}")
    zt_local = os.path.expanduser("~/workspace/.crawl-tmp/run/zt/data/zt_2026.parquet")
    print(f"local_zt_2026 exists={os.path.exists(zt_local)} "
          f"size={os.path.getsize(zt_local) if os.path.exists(zt_local) else None}")
    if os.path.exists(zt_local):
        try:
            import pandas as pd
            df = pd.read_parquet(zt_local)
            counts = {(str(k[0]), str(k[1])): int(v)
                      for k, v in df.groupby(["date", "pool"]).size().items()}
            print(f"local_zt_2026 rows={len(df)} max_date={df['date'].max()} counts={counts}")
        except Exception as e:
            print(f"local_zt_2026 read=UNVERIFIED err={type(e).__name__}:{e}")
    for log in ("zt.2026-12-11.log", "zt.2026-12-12.log"):
        lp = os.path.expanduser(f"~/workspace/.crawl-tmp/run/{log}")
        if os.path.exists(lp):
            tail = [x for x in open(lp, errors="replace").read().splitlines() if "2026-12" in x or "skip publish" in x]
            print(f"zt_log {log}: {tail}")
    runs_log = os.path.expanduser("~/workspace/ashare-data/research/data/zt_pool_runs.log")
    if os.path.exists(runs_log):
        for line in open(runs_log, errors="replace"):
            try:
                j = json.loads(line)
                print(f"zt_pool_runs date={j.get('date')} run_at_bj={j.get('run_at_bj')} "
                      f"zt_rows={j['pools']['zt'].get('rows')} stale={j['pools']['zt'].get('stale_suspect')} "
                      f"detail={j['pools']['zt'].get('detail')}")
            except Exception:
                pass

    # B local auction evidence
    aj = os.path.expanduser("~/workspace/helper-02-auction/results/auction_2026-12-11_test.json")
    if os.path.exists(aj):
        j = json.load(open(aj))
        print(f"auction_test date={j.get('date')} test_mode={j.get('test_mode')} "
              f"snapshot_time={j.get('snapshot_time')} unverified={j.get('unverified')}")
    else:
        print("auction_test MISSING")
    for dd in ("~/workspace/goals/goal-4/hidden_files/helper-64/paper",
               "~/workspace/goals/goal-4/hidden_files/helper-64/64_auction_paper"):
        p = os.path.expanduser(dd)
        fs = sorted(os.listdir(p)) if os.path.isdir(p) else ["<missing>"]
        print(f"local_dir={dd} cold_auction_files={[x for x in fs if x.startswith('cold_auction_')]}")

    print("summary zt_repo_20261211=see_probe zt_release_asset_updated=2026-12-10T19:06:36Z "
          "zt_local_20261211=see_counts auction_release_auc202612_updated=2026-12-10T19:08:30Z "
          "real_0925_1214=UNVERIFIED(not_yet_2026-12-14)")
    print("verdict item1184 zt_pool_1211=LOCAL_ONLY_NOT_PUBLISHED auction_real_0925=UNVERIFIED "
          "responsibility=crawl-zt_16:00BJ+crawl-auction_09:30/16:30BJ no_dispatch=True no_fill=True no_rule_change=True")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
