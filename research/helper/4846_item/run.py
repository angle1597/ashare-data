#!/usr/bin/env python3
"""4846 62 canonical待批决策包清单（续4841/4788）：只读核对三项现状，不创建目录、不改cron、不联网、不推仓库。
三项：S1 canonical目录 ~/workspace/data-3y/name-snapshot/（4773冻结定名）
      S2 08:30调度（本地cron定义文件扫描）
      S3 失败告警（cron定义+data-3y顶层关键词扫描）
输出 approved/built 计数与默认HOLD判定；决策清单本身在report.md。
"""
import os, pathlib, re
HOME = pathlib.Path.home()
CANON = HOME / "workspace/data-3y/name-snapshot"
DATA3Y = HOME / "workspace/data-3y"
CRON_ROOTS = [HOME / "workspace/cron.d", HOME / "workspace/system-cron.d"] + \
             sorted((HOME / "workspace/goals").glob("*/crons"))
REF4841 = HOME / "workspace/goals/goal-4/hidden_files/helper-0637-1216/4841_item/report.md"
REF4788 = HOME / "workspace/goals/goal-4/hidden_files/helper-20261216-0507/out/4788_item/report.md"

print("=== 4846 canonical pending-decision package (check only, list only) ===")
print("why_10d50: 62 cold low-position non-ST, low attention/float base; capital return/theme ignition "
      "can compound limit-up days to +50% in 10d (hypothesis, unverified); honest label: positive-drift "
      "basket, 10d+50% hit rate low, paper 0/30, slippage-fragile; prerequisite=pre-09:25 point-in-time "
      "ST exclusion snapshot")
print(f"[ref] 4841_report_exists={int(REF4841.exists())} 4788_report_exists={int(REF4788.exists())}")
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
def hits(pattern):
    rx = re.compile(pattern, re.I); out = []
    for p in defs:
        ok = bool(rx.search(p.name))
        if not ok:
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
s2 = int(len(hits(r"08:30")) > 0 and len(hits(r"name-snapshot|snapshot")) > 0)
s3 = int(len(hits(r"alert|告警")) > 0)
approved = s1 + s2 + s3
print(f"[status] S1_dir_ready={s1} S2_0830_sched={s2} S3_alert={s3} approved_or_built={approved}/3")
print(f"[decision] default={'BUILD_ALLOWED' if approved == 3 else 'HOLD'} pending_items={3-approved}")
print("paper=0/30")
print("formal_pass=0")
print("action_taken=none_list_only_no_create_no_cron_change_no_push")
print("unverified=approval_decision_itself,alert_channel_outside_checked_dirs,62_mechanism,"
      "name_has_ST_vs_baostock_isST_equivalence")
