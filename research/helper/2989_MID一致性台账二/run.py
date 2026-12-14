#!/usr/bin/env python3
"""2989 MID一致性复核二入台账自检: 2984结论转MID观察台账字段, 只台账不救活."""
ledger = [
    # field, source, value, conflict
    ("2939批计数", "2969/2979/2984", "12场景、违反6/6、合规6/6不触发", 0),
    ("2959批计数", "2969/2979/2984", "9场景、违反8/8、合规1/1不触发", 0),
    ("两批计数一致性", "2984", "两批计数一致", 0),
    ("值班复核入账", "2979", "两批计数无冲突", 0),
    ("冲突", "2969/2979/2984", "0", 0),
    ("复活状态", "2969/2979/2984", "BLOCKED", 0),
    ("场景性质", "2984", "合成演练/DRYRUN、不作证据", 0),
    ("处置", "2989", "只台账不救活", 0),
]
total_conflict = sum(r[3] for r in ledger)
revive = [r[2] for r in ledger if r[0] == "复活状态"][0]
assert total_conflict == 0, total_conflict
assert revive == "BLOCKED", revive
assert len(ledger) == 8
for f, s, v, c in ledger:
    print(f"{f} | 来源={s} | 台账值={v} | 冲突={c}")
print(f"字段数={len(ledger)} 冲突合计={total_conflict} 复活={revive}")
print("只台账不救活 formal_pass=0")
print("SELF-CHECK OK")
