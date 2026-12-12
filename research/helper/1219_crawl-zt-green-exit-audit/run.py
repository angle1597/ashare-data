#!/usr/bin/env python3
"""1219 read-only audit: green-exit (SystemExit(0) on non-trading day) blast radius
across other crawl workflows. PAT get-file only; never dispatch. 403/429 = stop."""
import json, re, subprocess, sys
GH = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
OWNER, REPO = "angle1597", "ashare-data"

def get_file(path):
    r = subprocess.run([sys.executable, GH, "get-file", OWNER, REPO, path],
                       capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(f"GET_FAIL path={path} rc={r.returncode} out={r.stdout[:200]!r} err={r.stderr[:200]!r}")
        return None
    st = d.get("status")
    if st in (403, 429):
        print(f"STOP status={st} path={path} (403/429 stop, no retry)")
        sys.exit(2)
    if st != 200:
        print(f"GET_NON200 path={path} status={st}")
        return None
    return d

# 1194 baseline reference
d = get_file("research/helper/1194_crawl-zt-backfill-criteria/report.md")
print(f"ref1194 status={d.get('status') if d else None} sha={(d.get('sha') or '')[:12] if d else ''} "
      f"mentions_SystemExit0={('SystemExit(0)' in d.get('content','')) if d else False}")

listing = get_file(".github/workflows")
files = listing.get("payload") or []
print(f"workflows_total={len(files)}")
for f in files:
    print(f"wf_list name={f['name']} size={f['size']} sha={f['sha'][:12]}")

scripts = {}   # path -> content
def fetch_script(path):
    if path in scripts:
        return scripts[path]
    d = get_file(path)
    c = d.get("content") if d else None
    scripts[path] = c
    print(f"script path={path} fetched={c is not None} sha={(d.get('sha') or '')[:12] if d else ''} lines={len(c.splitlines()) if c else 0}")
    return c

PAT = ["exit_if_not_trading", "SystemExit(0)", "SystemExit(1)", "sys.exit(0)", "sys.exit(1)",
       "target_date", "today_cn", "is_trading", "FORCE", "BACKFILL", "max_date", "gap",
       "missing", "backfill", "publish", "skip"]
rows = []
for f in files:
    name = f["name"]
    d = get_file(f".github/workflows/{name}")
    y = d.get("content", "") if d else ""
    cron = re.findall(r"cron:\s*'([^']+)'|cron:\s*\"([^\"]+)\"", y)
    cron = [a or b for a, b in cron]
    has_sched = "schedule:" in y
    has_dispatch = "workflow_dispatch" in y
    inputs = re.findall(r"^\s{6}(\w+):\s*$", y, re.M)
    # python scripts invoked: 'python x.py' possibly after cd dir &&
    resolved, cur = [], None
    for ln in y.splitlines():
        m = re.search(r"\bcd\s+([\w./-]+)", ln)
        if m: cur = m.group(1)
        for s in re.findall(r"python3?\s+([\w./-]+\.py)", ln):
            resolved.append(s if "/" in s else (f"{cur}/{s}" if cur else s))
    resolved = list(dict.fromkeys(resolved))
    steps = len(re.findall(r"^\s*-\s+(?:name:|uses:|run:)", y, re.M))
    verify_kw = {k: len(re.findall(k, y, re.I)) for k in
                 ["verify", "alert", "notify", "max_date", "fail"]}
    print(f"\nWF {name} sha={f['sha'][:12]} schedule={has_sched} cron={cron} dispatch={has_dispatch} "
          f"inputs_guess={inputs} steps_markers={steps} invokes={resolved} verify_kw={verify_kw}")
    for ln in y.splitlines():
        if re.search(r"cron:|DATE|FORCE|BACKFILL|python3?\s+\S+\.py|concurrency|group:|timeout", ln):
            print(f"  yml| {ln.strip()}")
    for s in resolved:
        c = fetch_script(s)
        if c is None:
            rows.append((name, s, "UNFETCHED"))
            continue
        counts = {p: c.count(p) for p in PAT}
        print(f"  script {s} counts={ {k:v for k,v in counts.items() if v} }")
        for i, ln in enumerate(c.splitlines(), 1):
            if re.search(r"exit_if_not_trading|SystemExit|sys\.exit|target_date|today_cn|is_trading|START|timedelta|days =|days=|\.empty|raise|return [0-9]", ln):
                print(f"    {s}:{i}: {ln.strip()}")
        rows.append((name, s, counts))

# common.py shared gate (1194: SystemExit(0) at common.py:50)
for p in ["crawl/common.py", "research/crawl_draft/common.py"]:
    c = fetch_script(p)
    if c:
        print(f"\nCOMMON {p} counts={ {k:c.count(k) for k in PAT if c.count(k)} }")
        for i, ln in enumerate(c.splitlines(), 1):
            if re.search(r"def |SystemExit|sys\.exit|FORCE|today_cn|is_trading|weekday", ln):
                print(f"  {p}:{i}: {ln.rstrip()}")

# summary classification: scheduled wf whose script (or common via exit_if_not_trading) can green-exit
print("\nSUMMARY")
for name, s, counts in rows:
    print(f"summary wf={name} script={s} counts={counts if counts=='UNFETCHED' else {k:v for k,v in counts.items() if v}}")
print("dispatch_executed=0 pushes=0")
