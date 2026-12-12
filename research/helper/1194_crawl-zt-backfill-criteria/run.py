#!/usr/bin/env python3
"""1194: crawl-zt backfill criteria + late-schedule prevention, read-only check.
Premise (1189): 2026-12-11 zt_pool unpublished, dual cause (local skip publish
by design + schedule run late to Sat 2026-12-12, exited as non-trading day).
This run only verifies, from current repo code / runs / release metadata:
  1) dispatch parameters for date=20261211 (date/force/backfill semantics)
  2) post-publish acceptance criteria (baselines available now)
  3) late-schedule recurrence paths in current code/workflow (absence checks)
NEVER dispatch, never push. PAT read-only get-file/list-runs/run-jobs/get-release
plus local --help text. 403/429 -> stop, record, no retry.
"""
import datetime as dt
import json
import os
import re
import subprocess

PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
STOP = False
TARGET = dt.date(2026, 12, 11)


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
    return c


def show(name, text, keys):
    for i, line in enumerate(text.splitlines(), 1):
        if any(k in line for k in keys):
            print(f"  {name}:{i}: {re.sub(chr(34)+'[0-9a-f]{16,}'+chr(34), chr(34)+'<redacted>'+chr(34), line)[:220]}")


def main():
    # ---- 1) workflow inputs / cron / env / steps (full text, short file) ----
    wf = getfile(".github/workflows/crawl-zt.yml")
    for i, line in enumerate(wf.splitlines(), 1):
        print(f"  crawl-zt.yml:{i}: {line[:220]}")
    steps = [ln.strip() for ln in wf.split("steps:", 1)[-1].splitlines()
             if ln.strip().startswith("- ")]
    print(f"workflow_steps={len(steps)} {steps}")
    for kw in ("verify", "check", "max_date", "alert", "notify", "fail"):
        print(f"workflow_keyword {kw} count={wf.lower().count(kw)}")

    # dispatch CLI shape only (--help is local argparse, no dispatch performed)
    h = subprocess.run(["python3", PAT, "dispatch", "--help"],
                       capture_output=True, text=True, timeout=60)
    print("dispatch_help_lines=" + repr([ln.strip() for ln in h.stdout.splitlines() if ln.strip()]))
    h2 = subprocess.run(["python3", PAT, "--help"], capture_output=True, text=True, timeout=60)
    m = re.search(r"\{([a-z,-]+)\}", h2.stdout)
    print(f"pat_subcommands={m.group(1) if m else 'UNVERIFIED'}")

    # ---- 2) code paths deciding date/force/backfill/publish/upsert ----
    zt = getfile("crawl/zt.py")
    show("zt.py", zt, ("保留约", "BACKFILL", "target_date", "exit_if_not_trading",
                       "fetch_asset", "days = ", "weekday", "all pools empty",
                       "upsert", "publish", "time.sleep", "POOLS ="))
    common = getfile("crawl/common.py")
    show("common.py", common, ("ON_GH", "def target_date", "DATE", "today_cn()",
                               "def exit_if_not_trading", "FORCE", "不是交易日",
                               "SystemExit", "def fetch_asset", "def publish",
                               "skip publish", "release\", \"upload", "published",
                               "def upsert", "drop_duplicates"))
    for kw in ("max_date", "gap", "missing", "alert", "last_trading", "prev_trading"):
        print(f"code_keyword {kw} zt={zt.lower().count(kw)} common={common.lower().count(kw)}")

    # ---- 3) parameter arithmetic for date=20261211 (pure local simulation) ----
    print(f"target={TARGET} weekday={TARGET.weekday()} (0=Mon..4=Fri, >=5 weekend-skip in zt.py loop)")
    for label, backfill in (("date=20261211,force=0,backfill=0", False),
                            ("date=20261211,force=0,backfill=1", True)):
        days = [TARGET - dt.timedelta(days=i) for i in range(40, -1, -1)] if backfill else [TARGET]
        fetched = [d for d in days if d.weekday() < 5]
        print(f"params {label}: window={days[0]}..{days[-1]} calendar_days={len(days)} "
              f"weekdays_fetched={len(fetched)} pool_requests={len(fetched)*3} "
              f"sleep_s={len(fetched)*0.3:.1f}")
    print("force_semantics: FORCE=1 bypasses exit_if_not_trading; 2026-12-11 is Friday "
          "so weekday fallback in is_trading passes even if calendars fail")
    print("empty_date_semantics: DATE='' -> today_cn() execution day (schedule late-cross-midnight trap, 1189)")
    print("asset_missing_semantics: fetch_asset None -> 40d window even with backfill=0 (zt.py BACKFILL or not have)")

    # ---- 4) current runs: any crawl-zt dispatch / new run since 1189? ----
    d = pat("list-runs", "angle1597", "ashare-data")
    runs = (d.get("payload") or {}).get("workflow_runs") or []
    print(f"list_runs status={d.get('status')} total={(d.get('payload') or {}).get('total_count')} returned={len(runs)}")
    zt_runs = []
    for r in runs:
        print(f"  run name={r['name']} number={r['run_number']} event={r['event']} "
              f"conclusion={r['conclusion']} created_at={r['created_at']} id={r['id']}")
        if r["name"] == "crawl-zt":
            zt_runs.append(r)
    print(f"crawl_zt_in_latest5={len(zt_runs)} "
          f"dispatch_in_latest5={sum(1 for r in runs if r['event']=='workflow_dispatch')}")
    for r in zt_runs:
        dj = pat("run-jobs", "angle1597", "ashare-data", str(r["id"]))
        jobs = (dj.get("payload") or {}).get("jobs") or []
        print(f"run_jobs crawl-zt#{r['run_number']} id={r['id']} status={dj.get('status')} jobs={len(jobs)}")
        for job in jobs:
            for st in job.get("steps") or []:
                print(f"    step name={st.get('name')} conclusion={st.get('conclusion')} "
                      f"started_at={st.get('started_at')} completed_at={st.get('completed_at')}")

    # ---- 5) release baseline for post-publish acceptance ----
    d = pat("get-release", "angle1597", "ashare-data", "ztpool")
    p = d.get("payload") or {}
    assets = p.get("assets") or []
    print(f"release tag=ztpool status={d.get('status')} updated_at={p.get('updated_at')} assets={len(assets)}")
    for a in assets:
        print(f"  asset name={a['name']} size={a['size']} created_at={a.get('created_at')} "
              f"updated_at={a['updated_at']} download_count={a.get('download_count')}")
    print("release_content_baseline=UNVERIFIED pat_helper_has_no_release_asset_download_or_run_log_command")

    # ---- 6) local 12-11 reference counts (1184/1189 local parquet) ----
    zt_local = os.path.expanduser("~/workspace/.crawl-tmp/run/zt/data/zt_2026.parquet")
    print(f"local_zt_2026 exists={os.path.exists(zt_local)} "
          f"size={os.path.getsize(zt_local) if os.path.exists(zt_local) else None}")
    if os.path.exists(zt_local):
        try:
            import pandas as pd
            df = pd.read_parquet(zt_local)
            sub = df[df["date"] == "2026-12-11"]
            counts = {str(k): int(v) for k, v in sub.groupby("pool").size().items()}
            dup = int(sub.duplicated(["date", "pool", "code"]).sum())
            print(f"local_1211 rows={len(sub)} counts={counts} dup_keys={dup} "
                  f"local_total_rows={len(df)} local_max_date={df['date'].max()}")
        except Exception as e:
            print(f"local_1211 read=UNVERIFIED err={type(e).__name__}:{e}")

    print("summary no_dispatch=True params_and_criteria=see_above late_path=see_code_keywords")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
