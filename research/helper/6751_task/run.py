#!/usr/bin/env python3
"""6751: DAILY 2026-12-18 定稿前完整性对账 (read-only).
Pull DAILY via PAT helper, check ticked/unresolved items mentioned in tail.
Tail defined as last 200 lines (also report full-text hits for context).
formal_pass=0 always: completeness check, not a strategy candidate.
"""
import json, subprocess, sys, re

HELPER = "/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
cmd = ["python3", HELPER, "get-file", "angle1597", "ashare-data",
       "research/helper/DAILY_2026-12-18.md"]
r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
print(f"pull_exit={r.returncode}")
if r.returncode != 0:
    print("pull_stderr:", r.stderr[:500]); sys.exit(1)
data = json.loads(r.stdout)
content = data.get("content", "")
# content is plain text per task spec; guard base64 just in case
if content and "# DAILY" not in content[:200]:
    import base64
    try:
        dec = base64.b64decode(content).decode("utf-8")
        if "# DAILY" in dec[:200]:
            content = dec
    except Exception:
        pass
lines = content.splitlines()
tail_lines = lines[-200:]
tail = "\n".join(tail_lines)
print(f"status={data.get('status')} sha={data.get('sha')}")
print(f"content_chars={len(content)} content_lines={len(lines)} tail_lines={len(tail_lines)} tail_chars={len(tail)}")
print(f"tail_first_line={tail_lines[0][:120] if tail_lines else ''}")
print(f"tail_last_line={tail_lines[-1][:120] if tail_lines else ''}")

ticked = ["6740", "6742", "6743", "6744", "6747", "6748", "6749"]
unresolved_nums = ["6712", "6714", "6725", "6726", "6729", "6741", "6745", "6746"]
# special unresolved: (label, [alternative keyword groups; hit if any group all-present])
specials = [
    ("62单写者授权", [["单写者"], ["62", "授权"]]),
    ("isST缺口25526", [["25526"], ["25,526"], ["isST", "缺口"]]),
    ("aucseries收盘段缺失", [["aucseries", "收盘"], ["aucseries"]]),
]

def check(label, groups, text):
    for g in groups:
        if all(k in text for k in g):
            return True, "+".join(g)
    return False, ""

results = []
for n in ticked:
    th, tk = check(n, [[n]], tail); fh, _ = check(n, [[n]], content)
    results.append(("ticked", n, th, fh, tk))
for n in unresolved_nums:
    th, tk = check(n, [[n]], tail); fh, _ = check(n, [[n]], content)
    results.append(("unresolved", n, th, fh, tk))
for label, groups in specials:
    th, tk = check(label, groups, tail); fh, _ = check(label, groups, content)
    results.append(("unresolved_special", label, th, fh, tk))

for kind, label, th, fh, tk in results:
    print(f"{kind} {label}: tail={'HIT' if th else 'MISS'} full={'HIT' if fh else 'MISS'} key={tk}")

def counts(kind):
    sub = [x for x in results if x[0] == kind]
    return sum(1 for x in sub if x[2]), sum(1 for x in sub if not x[2]), len(sub)

for kind in ["ticked", "unresolved", "unresolved_special"]:
    h, m, t = counts(kind)
    print(f"count {kind}: tail_hit={h} tail_miss={m} total={t}")
all_h = sum(1 for x in results if x[2]); all_m = len(results) - all_h
full_h = sum(1 for x in results if x[3])
print(f"count ALL: tail_hit={all_h} tail_miss={all_m} total={len(results)} full_hit={full_h}")
miss_tail = [x[1] for x in results if not x[2]]
miss_full = [x[1] for x in results if not x[3]]
print("tail_miss_items:", ",".join(miss_tail) if miss_tail else "none")
print("full_miss_items:", ",".join(miss_full) if miss_full else "none")
print("formal_pass=0")
