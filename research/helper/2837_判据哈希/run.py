#!/usr/bin/env python3
"""2837 判据版本哈希冻结：2821-v1 / 2743-v1 / 2743-v1.1(2773) / 2834裁定 原文 sha256
+ 2826台账 criteria_version 对照。文件清单写死；缺失报 MISSING 不编造。
只读本地文件，不改判据、不看收益。formal_pass=0。"""
import hashlib, os, re, sys

HOME = os.path.expanduser("~")
# (判据版本, 角色, 绝对路径) —— 清单写死，增删须另开新项并说明
FILES = [
    ("2821-v1", "2821 report", f"{HOME}/workspace/helper2821_2825/2821_冷门预注册补遗/report.md"),
    ("2821-v1", "2821 run.py", f"{HOME}/workspace/helper2821_2825/2821_冷门预注册补遗/run.py"),
    ("2821-v1", "2821 output", f"{HOME}/workspace/helper2821_2825/2821_冷门预注册补遗/output.txt"),
    ("2743-v1", "2743 report", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-1927-1214/2743_中盘预注册/report.md"),
    ("2743-v1", "2743 run.py", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-1927-1214/2743_中盘预注册/run.py"),
    ("2743-v1", "2743 output", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-1927-1214/2743_中盘预注册/output.txt"),
    ("2743-v1.1", "2773补遗 report", f"{HOME}/workspace/helper2771_2775/2773_预注册补遗/report.md"),
    ("2743-v1.1", "2773补遗 run.py", f"{HOME}/workspace/helper2771_2775/2773_预注册补遗/run.py"),
    ("2743-v1.1", "2773补遗 output", f"{HOME}/workspace/helper2771_2775/2773_预注册补遗/output.txt"),
    ("2834裁定", "2834 report", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2207-1214/work/out/2834_判据冲突裁定/report.md"),
    ("2834裁定", "2834 run.py", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2207-1214/work/out/2834_判据冲突裁定/run.py"),
    ("2834裁定", "2834 output", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2207-1214/work/out/2834_判据冲突裁定/output.txt"),
    ("2826台账", "2826 ledger_template.csv", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/ledger_template.csv"),
    ("2826台账", "2826 report", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/report.md"),
    ("2826台账", "2826 run.py", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/run.py"),
    ("2826台账", "2826 output", f"{HOME}/workspace/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/output.txt"),
]
# 台账 criteria_version 期望对照（2826 run.py TRACKS 原值；2834 VERSION 应一致）
EXPECTED_TRACKS = {"COLD62": "2821-v1", "W4_MID": "2743-v1.1", "W4_ALL": "2743-v1.1对照"}
# 各判据 report 内必须出现的版本自称字符串
VERSION_MARK = {
    "2821 report": "2821-v1", "2743 report": "2743-v1",
    "2773补遗 report": "2743-v1.1", "2834 report": "2821-v1",
}

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    checks = []
    print("== 2837 判据哈希表 (sha256, 原始字节) ==")
    texts = {}
    for ver, role, path in FILES:
        if not os.path.isfile(path):
            print(f"{ver}\t{role}\tMISSING\t{path}")
            checks.append((f"exists:{role}", False))
            continue
        data_len = os.path.getsize(path)
        print(f"{ver}\t{role}\t{data_len}\t{sha256(path)}\t{path}")
        checks.append((f"exists:{role}", True))
        if role in VERSION_MARK or "2826" in role or "2834" in role:
            texts[role] = open(path, encoding="utf-8", errors="replace").read()

    print("\n== 版本自称核对 ==")
    for role, mark in VERSION_MARK.items():
        ok = mark in texts.get(role, "")
        print(f"{role} contains {mark!r}: {ok}")
        checks.append((f"mark:{role}:{mark}", ok))
    ok = "2743-v1.1" in texts.get("2834 report", "")
    print(f"2834 report contains '2743-v1.1': {ok}")
    checks.append(("mark:2834 report:2743-v1.1", ok))

    print("\n== 台账 criteria_version 对照 (2826) ==")
    hdr = texts.get("2826 ledger_template.csv", "").strip().splitlines()
    fields = hdr[0].split(",") if hdr else []
    print(f"ledger_fields={len(fields)} criteria_version_in_header={'criteria_version' in fields} data_rows={max(len(hdr)-1,0)}")
    checks.append(("ledger 19 fields", len(fields) == 19))
    checks.append(("ledger has criteria_version", "criteria_version" in fields))
    checks.append(("ledger 0 data rows", len(hdr) == 1))
    for src in ("2826 run.py", "2834 run.py"):
        for track, ver in EXPECTED_TRACKS.items():
            ok = (f'"{track}": "{ver}"' in texts.get(src, "")
                  or f'"{track}":"{ver}"' in texts.get(src, ""))
            print(f"{src} {track}={ver}: {ok}")
            checks.append((f"{src}:{track}={ver}", ok))
    # 已知口径差：2826 report 正文把 W4_ALL 简写为 2743-v1.1，代码原值带「对照」后缀
    prose_simplified = "W4_MID/W4_ALL=2743-v1.1" in texts.get("2826 report", "")
    print(f"note_2826_report_prose_W4_ALL_simplified_to_2743-v1.1={prose_simplified} "
          f"(canonical exact value = run.py TRACKS '2743-v1.1对照'; prose is shorthand, flag串版风险)")

    passed = sum(1 for _, ok in checks if ok)
    print(f"\nchecks={passed}/{len(checks)}")
    for name, ok in checks:
        if not ok:
            print(f"FAIL {name}")
    print("formal_pass=0")
    print("note=哈希只冻结本地原文字节; 仓库research/helper/对应文件是否同字节未核实(本项只写本地不推送)")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
