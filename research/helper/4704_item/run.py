#!/usr/bin/env python3
"""4704: announcement-catalyst fingerprint change recheck (continuation of 4664).
Why it could rise 50% in 10d: announcement catalyst = information gap + follow-on buying chasing,
but local 4684 proved post-announcement open-buy is negative expectancy, so this is narrow-gate
observation only, not a buy signal. No new parameter scan. Stat only, no pickle load.
Reuse 4664 fingerprint algorithm exactly for comparability, then per-file compare vs baseline."""
import glob, hashlib, os, time

BASELINE_OUTPUT = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-0107-1216/4664_topic/output.txt"
)
BASELINE_FP_EXPECTED = "39973b805aed59117d64ec1f07e5cc1b448b50038025229ea6b2a8d0881f4dd1"

# --- parse baseline (4664 output.txt) ---
baseline = {}  # rel_path -> line
baseline_fp = None
with open(BASELINE_OUTPUT, encoding="utf-8") as f:
    for raw in f:
        line = raw.rstrip("\n")
        if line.startswith("~/") and " size=" in line and " mtime=" in line:
            rel = line.split(" size=")[0]
            baseline[rel] = line
        elif line.startswith("fingerprint_sha256_size_mtime="):
            baseline_fp = line.split("=", 1)[1].strip()

print(f"baseline_files={len(baseline)}")
print(f"baseline_fingerprint_sha256_size_mtime={baseline_fp}")
print(f"baseline_fingerprint_matches_task={baseline_fp == BASELINE_FP_EXPECTED}")

# --- current inventory: exact 4664 algorithm ---
roots = [os.path.expanduser("~/workspace/ashare-data/research/data"),
         os.path.expanduser("~/workspace/18w-work")]
hits = []
for root in roots:
    for p in glob.glob(root + "/*_ann_*") + glob.glob(root + "/*anncatalyst*") + glob.glob(root + "/cache_events5.pkl"):
        if os.path.isfile(p):
            hits.append(p)
lines = []
current = {}
for p in sorted(set(hits)):
    st = os.stat(p)
    rel = p.replace(os.path.expanduser("~"), "~")
    line = f"{rel} size={st.st_size} mtime={time.strftime('%Y-%m-%d %H:%M', time.localtime(st.st_mtime))}"
    lines.append(line)
    current[rel] = line
    print(line)

fp = hashlib.sha256("\n".join(lines).encode()).hexdigest()
print("files_inventoried=", len(lines))
print("fingerprint_sha256_size_mtime=" + fp)
print(f"fingerprint_same_as_baseline={fp == baseline_fp}")

added = sorted(set(current) - set(baseline))
deleted = sorted(set(baseline) - set(current))
changed = sorted(r for r in set(current) & set(baseline) if current[r] != baseline[r])
unchanged = sorted(r for r in set(current) & set(baseline) if current[r] == baseline[r])

print(f"added_count={len(added)}")
for r in added:
    print(f"added {current[r]}")
print(f"deleted_count={len(deleted)}")
for r in deleted:
    print(f"deleted {baseline[r]}")
print(f"changed_count={len(changed)}")
for r in changed:
    print(f"changed_baseline {baseline[r]}")
    print(f"changed_current  {current[r]}")
print(f"unchanged_count={len(unchanged)}")

if fp == baseline_fp and not added and not deleted and not changed:
    print("verdict=HOLD_no_change_no_narrow_gate_recheck trial_count_this_run=0 formal_pass=0")
else:
    print("verdict=CHANGE_detected_trigger_narrow_gate_recheck trial_count_this_run=0 formal_pass=0")
