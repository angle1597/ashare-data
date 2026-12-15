#!/usr/bin/env python3
"""4841 62 canonical建置待批状态复核（续4788/4783/4773）：只读核对，不创建目录、不改cron、不联网。
三项：S1 canonical目录 ~/workspace/data-3y/name-snapshot/（4773冻结定名）
      S2 08:30调度（本地cron定义文件扫描；cron.list只读结果由report另记）
      S3 失败告警机制（cron定义+data-3y顶层文件名/内容关键词扫描）
"""
import os, pathlib, re
HOME = pathlib.Path.home()
CANON = HOME / "workspace/data-3y/name-snapshot"
DATA3Y = HOME / "workspace/data-3y"
CRON_ROOTS = [HOME / "workspace/cron.d", HOME / "workspace/system-cron.d"] + \
             sorted((HOME / "workspace/goals").glob("*/crons"))

print("=== 4841 canonical build pending-status recheck (check only) ===")
print("why_10d50: 62 cold low-position non-ST, low attention/float base; "
      "capital return/theme ignition can compound limit-up days to +50% in 10d (hypothesis, unverified); "
      "burst-day no-slot avoids crowded chase; prerequisite=pre-09:25 point-in-time ST exclusion snapshot")
# S1
print(f"[S1_dir] canonical_path={CANON}")
print(f"[S1_dir] exists={int(CANON.exists())} is_dir={int(CANON.is_dir())}")
files = sorted(p.name for p in CANON.iterdir()) if CANON.is_dir() else []
print(f"[S1_dir] file_count={len(files)} files={files[:10]}")
canon_csv = [f for f in files if re.fullmatch(r"snapshot_\d{4}-\d{2}-\d{2}\.csv", f)]
print(f"[S1_dir] canonical_csv_count={len(canon_csv)}")
print(f"[S1_dir] parent_exists={int(DATA3Y.exists())} parent_writable={int(os.access(DATA3Y, os.W_OK))}")
# S2/S3 scan cron definition files (exclude _archive)
defs = []
for root in CRON_ROOTS:
    if root.exists():
        defs += [p for p in root.rglob("*.md") if "_archive" not in p.parts]
print(f"[scan] cron_roots={[str(r) for r in CRON_ROOTS if r.exists()]}")
print(f"[scan] cron_definition_files={len(defs)}")
def hits(pattern, in_name=True, in_content=True):
    rx = re.compile(pattern, re.I); out = []
    for p in defs:
        ok = bool(rx.search(p.name)) if in_name else False
        if not ok and in_content:
            try: ok = bool(rx.search(p.read_text(errors="ignore")))
            except OSError: ok = False
        if ok: out.append(str(p.relative_to(HOME)))
    return out
for label, pat in [("time_0830", r"08:30"), ("name_snapshot", r"name-snapshot"),
                   ("snapshot_word", r"snapshot"), ("alert_word", r"alert|告警")]:
    h = hits(pat); print(f"[scan] {label}_hits={len(h)} {h[:5]}")
sched0830 = [p.name for p in defs if "08:30" in p.name]
print(f"[S2_sched] filename_0830_count={len(sched0830)} {sched0830}")
top = sorted(p.name for p in DATA3Y.iterdir()) if DATA3Y.exists() else []
print(f"[scan] data3y_toplevel_count={len(top)}")
print(f"[S3_alert] data3y_toplevel_alert_name_hits={sum(1 for n in top if re.search(r'alert|告警', n, re.I))}")
print(f"[S3_alert] data3y_toplevel_snapshot_name_hits={sum(1 for n in top if 'snapshot' in n.lower())}")
s1 = int(CANON.is_dir() and len(canon_csv) > 0)
s2 = int(len(sched0830) > 0)
s3 = int(len(hits(r"alert|告警")) > 0)
print(f"[status] S1_dir_ready={s1} S2_0830_sched={s2} S3_alert={s3} approved_or_built={s1+s2+s3}/3")
print("paper=0/30")
print("formal_pass=0")
print("action_taken=none_check_only_no_create_no_cron_change_no_push")
print("unverified=alert_channel_outside_checked_dirs,62_mechanism,approval_decision_itself")
