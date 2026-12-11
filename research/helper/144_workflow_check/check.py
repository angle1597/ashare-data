#!/usr/bin/env python3
"""144: verify two 9:30 auction workflows via PAT helper (read-only, no dispatch).
Stops immediately on 403/429. Prints name/cron/inputs/trigger only."""
import json, re, subprocess, sys
GH = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
FILES = [".github/workflows/auction-0930.yml", ".github/workflows/crawl-auction.yml"]
def call(*args):
    out = subprocess.run([sys.executable, GH, *args], capture_output=True, text=True)
    try: d = json.loads(out.stdout)
    except Exception: print("UNPARSEABLE", args, out.stdout[:200], out.stderr[:200]); sys.exit(2)
    if d.get("status") in (403, 429):
        print(f"STOP status={d['status']} args={args} (no retry)"); sys.exit(3)
    return d
for p in FILES:
    d = call("get-file", "angle1597", "ashare-data", p)
    c = d.get("content", "")
    print(f"== {p} status={d.get('status')} sha={d.get('sha')}")
    m = re.search(r"^name:\s*(.+)$", c, re.M); print(" name:", m.group(1).strip() if m else "未核实")
    print(" crons(UTC):", re.findall(r'cron:\s*"([^"]+)"', c) or "none")
    print(" workflow_dispatch:", "workflow_dispatch" in c)
    inputs = re.findall(r'^\s{6}(\w+):\s*\{description:', c, re.M)
    print(" dispatch_inputs:", inputs or "none")
    print(" timeout:", re.findall(r"timeout-minutes:\s*(\d+)", c))
    runs = [l.strip() for l in c.splitlines() if re.search(r"^\s+-?\s*run:.*python", l) or "cd crawl" in l]
    print(" python_steps:", runs)
d = call("list-runs", "angle1597", "ashare-data")
runs = d.get("payload", {}).get("workflow_runs", [])
print(f"== list-runs status={d.get('status')} total={d.get('payload',{}).get('total_count')} returned={len(runs)}")
for r in runs:
    print(f" {r['name']} event={r['event']} status={r['status']} conclusion={r['conclusion']} created={r['created_at']} id={r['id']}")
print("auction-0930 in latest returned:", any(r['name']=='auction-0930' for r in runs))
