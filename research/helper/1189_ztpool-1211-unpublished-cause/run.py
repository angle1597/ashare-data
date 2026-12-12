#!/usr/bin/env python3
"""1189: zt_pool 12-11 unpublished cause, read-only evidence check.
- crawl/zt.py + crawl/common.py skip-publish trigger (repo version via PAT)
- .github/workflows/crawl-zt.yml cron / triggers (full text)
- list-runs latest 5: crawl-zt event/time/conclusion; run-jobs steps for those
- Release ztpool asset updated_at
- local .crawl-tmp zt log + local zt_2026.parquet counts (1184 baseline)
No dispatch, no push, no market-data fetch. 403/429 -> stop, record, no retry.
"""
import json, os, re, subprocess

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
    # 1) skip-publish trigger: zt.py publish call site + common.py publish()
    _, zt = getfile("crawl/zt.py")
    for i, line in enumerate(zt.splitlines(), 1):
        print(f"  zt.py:{i}: {re.sub(chr(34)+'[0-9a-f]{16,}'+chr(34), chr(34)+'<redacted>'+chr(34), line)[:220]}")
    _, common = getfile("crawl/common.py")
    for i, line in enumerate(common.splitlines(), 1):
        print(f"  common.py:{i}: {line[:220]}")

    # 2) crawl-zt workflow: full text (cron / triggers / env / run cmd)
    _, wf = getfile(".github/workflows/crawl-zt.yml")
    for i, line in enumerate(wf.splitlines(), 1):
        print(f"  crawl-zt.yml:{i}: {line[:220]}")

    # 3) latest runs (helper returns latest 5) + crawl-zt steps
    d = pat("list-runs", "angle1597", "ashare-data")
    runs = (d.get("payload") or {}).get("workflow_runs") or []
    print(f"list_runs status={d.get('status')} total={(d.get('payload') or {}).get('total_count')} returned={len(runs)}")
    zt_runs = []
    for r in runs:
        print(f"  run name={r['name']} number={r['run_number']} event={r['event']} "
              f"conclusion={r['conclusion']} created_at={r['created_at']} "
              f"updated_at={r.get('updated_at')} head_branch={r.get('head_branch')} id={r['id']}")
        if r["name"] == "crawl-zt":
            zt_runs.append(r)
    print(f"crawl_zt_in_latest5={len(zt_runs)}")
    for r in zt_runs:
        dj = pat("run-jobs", "angle1597", "ashare-data", str(r["id"]))
        jobs = (dj.get("payload") or {}).get("jobs") or []
        print(f"run_jobs crawl-zt#{r['run_number']} id={r['id']} status={dj.get('status')} jobs={len(jobs)}")
        for job in jobs:
            print(f"  job name={job.get('name')} conclusion={job.get('conclusion')} "
                  f"started_at={job.get('started_at')} completed_at={job.get('completed_at')}")
            for st in job.get("steps") or []:
                print(f"    step name={st.get('name')} conclusion={st.get('conclusion')} "
                      f"started_at={st.get('started_at')} completed_at={st.get('completed_at')}")

    # 4) Release ztpool assets
    d = pat("get-release", "angle1597", "ashare-data", "ztpool")
    p = d.get("payload") or {}
    assets = p.get("assets") or []
    print(f"release tag=ztpool status={d.get('status')} updated_at={p.get('updated_at')} assets={len(assets)}")
    for a in assets:
        print(f"  asset name={a['name']} size={a['size']} created_at={a.get('created_at')} updated_at={a['updated_at']}")

    # 5) local evidence (1184): log lines + parquet counts
    for log in ("zt.2026-12-11.log", "zt.2026-12-12.log"):
        lp = os.path.expanduser(f"~/workspace/.crawl-tmp/run/{log}")
        if os.path.exists(lp):
            tail = [x for x in open(lp, errors="replace").read().splitlines()
                    if "2026-12" in x or "skip publish" in x or "rows" in x]
            print(f"zt_log {log} mtime={os.path.getmtime(lp):.0f}: {tail}")
        else:
            print(f"zt_log {log} MISSING")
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

    print("summary zt_local_1211=see_counts skip_publish=see_common_py crawl_zt_schedule=see_yml_and_runs "
          "zt_release_asset_updated=see_release no_dispatch=True")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
