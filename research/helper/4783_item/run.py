#!/usr/bin/env python3
"""4783: 62 snapshot canonical dir pre-build permission & scheduling checklist (续4778).
Only checks local status; creates nothing, changes no cron."""
import os
from pathlib import Path

HOME = Path.home()
CANON = HOME / "workspace/data-3y/name-snapshot"
PARENT = CANON.parent
CRONS = HOME / "workspace/goals/goal-4/crons"
DATA3Y = HOME / "workspace/data-3y"

def list_names(d, depth=1):
    if not d.exists():
        return []
    out = []
    try:
        for p in sorted(d.rglob("*")):
            # limit depth relative
            if len(p.relative_to(d).parts) <= depth + 1:
                out.append(str(p.relative_to(d)))
    except Exception as e:
        out.append(f"ERROR:{e}")
    return out

print("=== 4783 canonical pre-build checklist (check only, no create, no cron change) ===")
print(f"canonical_path={CANON}")
print(f"canonical_exists={int(CANON.exists())}")
print(f"canonical_is_dir={int(CANON.is_dir()) if CANON.exists() else 0}")
files = []
if CANON.is_dir():
    files = [p for p in CANON.rglob("*") if p.is_file()]
print(f"canonical_file_count={len(files)}")
for p in files[:20]:
    print(f"  file={p.name}")

print(f"parent_path={PARENT}")
print(f"parent_exists={int(PARENT.exists())}")
print(f"parent_writable_os_access={int(os.access(PARENT, os.W_OK)) if PARENT.exists() else 0}")
print(f"parent_readable_os_access={int(os.access(PARENT, os.R_OK)) if PARENT.exists() else 0}")
print(f"parent_executable_os_access={int(os.access(PARENT, os.X_OK)) if PARENT.exists() else 0}")
# Note: writable parent does NOT mean we create; permission check only.

print(f"crons_dir={CRONS}")
print(f"crons_exists={int(CRONS.exists())}")
cron_entries = list_names(CRONS, depth=2)
print(f"crons_entry_count={len(cron_entries)}")
for e in cron_entries:
    print(f"  cron_entry={e}")

# 08:30 related traces: filenames only in crons/ and data-3y top level (no full grep)
def filename_hits(d, keywords, recursive=False):
    hits = []
    if not d.exists():
        return hits
    it = d.rglob("*") if recursive else d.iterdir()
    for p in it:
        low = p.name.lower()
        if any(k.lower() in low for k in keywords):
            hits.append(str(p.relative_to(d)))
    return sorted(hits)

snap_crons = filename_hits(CRONS, ["snapshot", "name", "0830", "08:30", "08-30"], recursive=True)
snap_data = filename_hits(DATA3Y, ["snapshot", "name"], recursive=False)
print(f"snapshot_name_hits_in_crons={len(snap_crons)}")
for h in snap_crons:
    print(f"  hit_crons={h}")
print(f"snapshot_name_hits_in_data3y_toplevel={len(snap_data)}")
for h in snap_data:
    print(f"  hit_data3y={h}")

# Also check crons file contents shallowly for 08:30 / snapshot only in crons dir (small, bounded)
content_hits = []
if CRONS.exists():
    for p in sorted(CRONS.rglob("*")):
        if p.is_file() and p.stat().st_size < 200_000:
            try:
                t = p.read_text(errors="ignore")
            except Exception:
                continue
            for kw in ["08:30", "name-snapshot", "snapshot"]:
                if kw in t:
                    content_hits.append(f"{p.relative_to(CRONS)}:{kw}")
print(f"content_hits_0830_snapshot_in_crons={len(content_hits)}")
for h in content_hits:
    print(f"  content_hit={h}")

alert_crons = filename_hits(CRONS, ["alert", "告警"], recursive=True)
alert_data = filename_hits(DATA3Y, ["alert", "告警"], recursive=False)
print(f"alert_filename_hits_in_crons={len(alert_crons)}")
for h in alert_crons:
    print(f"  alert_crons={h}")
print(f"alert_filename_hits_in_data3y_toplevel={len(alert_data)}")
for h in alert_data:
    print(f"  alert_data3y={h}")

alert_content = []
if CRONS.exists():
    for p in sorted(CRONS.rglob("*")):
        if p.is_file() and p.stat().st_size < 200_000:
            try:
                t = p.read_text(errors="ignore")
            except Exception:
                continue
            for kw in ["alert", "告警"]:
                if kw.lower() in t.lower():
                    alert_content.append(f"{p.relative_to(CRONS)}:{kw}")
print(f"alert_content_hits_in_crons={len(alert_content)}")
for h in alert_content:
    print(f"  alert_content_hit={h}")

# Checklist verdict (no creation)
ready_dir = CANON.is_dir() and len(files) > 0
ready_sched = len(content_hits) > 0 or len(snap_crons) > 0
ready_alert = len(alert_crons) + len(alert_data) + len(alert_content) > 0
print(f"checklist_dir_ready={int(ready_dir)}")
print(f"checklist_0830_sched_trace={int(ready_sched)}")
print(f"checklist_alert_trace={int(ready_alert)}")
print("paper=0/30")
print("formal_pass=0")
print("action_taken=none_check_only_no_create_no_cron_change")
print("unverified=real_0830_cron_outside_crons_dir,alert_channel_outside_checked_dirs,62_mechanism")
