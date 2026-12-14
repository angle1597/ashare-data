#!/usr/bin/env python3
"""2994 MID一致性台账二复核: 2989台账字段与2984结论一致性复核, 只核对不救活."""
from pathlib import Path

base = Path(__file__).resolve().parents[2]  # hidden_files/
p2989 = Path(__file__).resolve().parent.parent / "2989_MID一致性台账二/report.md"
if not p2989.exists(): p2989 = base / "helper-20261215-0157/2989_MID一致性台账二/report.md"
p2984 = Path(__file__).resolve().parent.parent / "2984_MID台账一致性二/report.md"
if not p2984.exists(): p2984 = base / "helper-0147-1215/2984_MID台账一致性二/report.md"
t2989 = p2989.read_text(encoding="utf-8")
t2984 = p2984.read_text(encoding="utf-8")

# field, token_in_2989, token_in_2984, ledger_value
checks = [
    ("2939批计数", "12场景、违反6/6、合规6/6不触发", "12场景、违反6/6、合规6/6不触发", "12场景、违反6/6、合规6/6不触发"),
    ("2959批计数", "9场景、违反8/8、合规1/1不触发", "9场景、违反8/8、合规1/1不触发", "9场景、违反8/8、合规1/1不触发"),
    ("两批计数一致性", "两批计数一致", "逐项一致", "两批计数一致"),
    ("冲突", "冲突=0", "冲突0", "0"),
    ("复活状态", "BLOCKED", "BLOCKED", "BLOCKED"),
    ("场景性质", "合成演练/DRYRUN、不作证据", "合成/DRYRUN、不作证据", "合成演练/DRYRUN、不作证据"),
    ("处置", "只台账不救活", "只核对不救活", "只核对不救活"),
    ("formal_pass", "formal_pass=0", "formal_pass=0", "0"),
]

rows = []
for field, tok89, tok84, value in checks:
    ok89 = tok89 in t2989
    ok84 = tok84 in t2984
    conflict = 0 if (ok89 and ok84) else 1
    rows.append((field, value, ok89, ok84, conflict))

total_conflict = sum(r[4] for r in rows)
revive = [r[1] for r in rows if r[0] == "复活状态"][0]
assert len(rows) == 8
assert total_conflict == 0, rows
assert revive == "BLOCKED", revive
for field, value, ok89, ok84, conflict in rows:
    print(f"{field} | 2989台账值={value} | 2989命中={ok89} | 2984命中={ok84} | 冲突={conflict}")
print(f"字段数={len(rows)} 冲突合计={total_conflict} 复活={revive}")
print("只核对不救活 formal_pass=0")
print("SELF-CHECK OK")
