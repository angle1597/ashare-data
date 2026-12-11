#!/usr/bin/env python3
"""153: crawl-auction 2026-12-14 first-run checklist baseline (read-only).
PAT helper only; no dispatch/rerun, no workflow edit. Stop+record on 403/429.
"""
import json, os, subprocess, sys
HELPER = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
OWNER, REPO = "angle1597", "ashare-data"

def call(*args):
    r = subprocess.run([sys.executable, HELPER, *args], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(f"CALL {' '.join(args)} exit={r.returncode} unparseable_len={len(r.stdout)}")
        raise SystemExit(2)
    print(f"CALL {' '.join(args)} status={d.get('status')} exit={r.returncode}")
    if d.get("status") in (403, 429):
        print("STOP 403/429 recorded, no retry/bypass"); raise SystemExit(3)
    return d

for label, path in [("146", "research/helper/146_auction_failure/report.md"),
                    ("144", "research/helper/144_workflow_check/report.md")]:
    d = call("get-file", OWNER, REPO, path)
    print(label + "_sha", d.get("sha"), label + "_chars", len(d.get("content", "")))
    for kw in ["48721798911", "WARN no auction rows", "auc_202612", "16:30"]:
        print(label + "_has_" + kw.split()[0], kw in d.get("content", ""))

runs = call("list-runs", OWNER, REPO)["payload"]
print("list_runs_total_count", runs.get("total_count"), "returned", len(runs.get("workflow_runs", [])))
ca = [r for r in runs.get("workflow_runs", []) if r["name"] == "crawl-auction"]
print("crawl_auction_in_returned", len(ca))
for r in ca:
    print("run", r["id"], r["event"], r["status"], r["conclusion"], r["created_at"], r["updated_at"],
          "run_number", r.get("run_number"), "attempt", r.get("run_attempt"))

rel = call("get-release", OWNER, REPO, "auction")
p = rel.get("payload", rel)
assets = p.get("assets", []) if isinstance(p, dict) else []
print("release_auction_assets", len(assets))
for a in assets:
    if a.get("name") in ("auc_202612.parquet", "aucseries_202612.parquet"):
        print("asset", a["name"], "size", a.get("size"), "updated_at", a.get("updated_at"))
print("baseline_done read_only_no_dispatch")
