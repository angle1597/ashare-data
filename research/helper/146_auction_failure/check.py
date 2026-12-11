#!/usr/bin/env python3
"""146: crawl-auction 2026-12-11 manual-run failure check (read-only).
Uses PAT helper only; no dispatch/rerun, no workflow edit.
Stops and records on 403/429. Prints sanitized summary (no emails/tokens).
"""
import difflib, json, os, subprocess, sys
from datetime import datetime

HELPER = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO = "angle1597", "ashare-data"
RUN_ID = "48721798911"  # from 144 report / list-runs

def call(*args):
    r = subprocess.run([sys.executable, HELPER, *args], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(f"CALL {' '.join(args)} exit={r.returncode} unparseable_stdout_len={len(r.stdout)}")
        raise SystemExit(2)
    status = d.get("status")
    print(f"CALL {' '.join(args)} status={status} exit={r.returncode}")
    if status in (403, 429):
        print("STOP 403/429 recorded, no retry/bypass")
        raise SystemExit(3)
    return d

def dur(a, b):
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return int((datetime.strptime(b, fmt) - datetime.strptime(a, fmt)).total_seconds())

# 144 context
d144 = call("get-file", OWNER, REPO, "research/helper/144_workflow_check/report.md")
print("144_sha", d144.get("sha"))
for line in d144.get("content", "").splitlines():
    if "48721798911" in line:
        print("144_line:", line.strip())

runs = call("list-runs", OWNER, REPO)["payload"]
print("list_runs_total_count", runs.get("total_count"), "returned", len(runs.get("workflow_runs", [])))
for r in runs.get("workflow_runs", []):
    print("run", r["id"], r["name"], r["event"], r["status"], r["conclusion"],
          r["created_at"], r["updated_at"], "run_number", r.get("run_number"),
          "attempt", r.get("run_attempt"))

run = call("get-run", OWNER, REPO, RUN_ID)["payload"]
print("target_run", {k: run.get(k) for k in
      ["id", "name", "event", "status", "conclusion", "created_at", "updated_at",
       "run_started_at", "run_number", "run_attempt", "head_branch", "head_sha"]})
print("target_run_duration_s", dur(run["created_at"], run["updated_at"]))

jobs = call("run-jobs", OWNER, REPO, RUN_ID)["payload"]
print("jobs_total_count", jobs.get("total_count"))
for j in jobs.get("jobs", []):
    print("job", j["id"], j["name"], j["status"], j["conclusion"],
          j.get("started_at"), j.get("completed_at"),
          "duration_s", dur(j["started_at"], j["completed_at"]))
    for s in j.get("steps", []):
        print(" step", s.get("number"), s.get("name"), s.get("status"), s.get("conclusion"),
              s.get("started_at"), s.get("completed_at"),
              "duration_s", dur(s["started_at"], s["completed_at"]) if s.get("started_at") and s.get("completed_at") else None)

head = run["head_sha"]
yml_run = call("get-file", "--ref", head, OWNER, REPO, ".github/workflows/crawl-auction.yml")
yml_now = call("get-file", OWNER, REPO, ".github/workflows/crawl-auction.yml")
print("yml_at_run_sha", yml_run.get("sha"), "yml_now_sha", yml_now.get("sha"),
      "same_content", yml_run.get("content") == yml_now.get("content"))

py_run = call("get-file", "--ref", head, OWNER, REPO, "crawl/auction.py")
py_now = call("get-file", OWNER, REPO, "crawl/auction.py")
print("auction_py_at_run_sha", py_run.get("sha"), "auction_py_now_sha", py_now.get("sha"),
      "same_content", py_run.get("content") == py_now.get("content"))
print("auction_py_diff_at_run_to_now:")
for line in difflib.unified_diff(py_run.get("content", "").splitlines(),
                                 py_now.get("content", "").splitlines(),
                                 fromfile="crawl/auction.py@run_head",
                                 tofile="crawl/auction.py@now", lineterm="", n=1):
    print(line)

rel = call("get-release", OWNER, REPO, "auction")["payload"]
print("release_tag", rel.get("tag_name"), "assets_total", len(rel.get("assets", []) or []))
for a in rel.get("assets", []) or []:
    if a.get("name") in ("auc_202612.parquet", "aucseries_202612.parquet"):
        print("release_asset", a.get("name"), "size", a.get("size"),
              "created_at", a.get("created_at"), "updated_at", a.get("updated_at"))
print("note: helper has no logs subcommand; exact stderr/exit line in Actions log = unverified")
