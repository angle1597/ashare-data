#!/usr/bin/env python3
"""2936 S3桌面核对判定表硬编码校验：只桌面、不抓取、不算收益。"""
# 判定表：(gate, evidence_present, verdict) 证据缺失一律 unverified（2921 fail-closed）
ROWS = [
    ("G1", 0, "unverified"),
    ("G2", 0, "unverified"),
    ("G3", 0, "unverified"),
    ("G4", 0, "unverified"),
    ("G5", 0, "unverified"),
    ("G6", 0, "unverified"),
]
SOURCE, FIELD, TIER = "S3", "turn", 2

assert [r[0] for r in ROWS] == [f"G{i}" for i in range(1, 7)], "门不齐/重格"
assert all(v in ("pass", "fail", "unverified") for _, _, v in ROWS)
assert all(v != "pass" for _, e, v in ROWS if e == 0), "无证据不得pass"
n_pass = sum(v == "pass" for _, _, v in ROWS)
n_fail = sum(v == "fail" for _, _, v in ROWS)
n_unv = sum(v == "unverified" for _, _, v in ROWS)
ev_present = sum(e for _, e, _ in ROWS)
ev_missing = len(ROWS) - ev_present
shadow_eligible = int(n_pass == 6)
formal_pass = 0
assert (n_pass, n_fail, n_unv, ev_present, ev_missing) == (0, 0, 6, 0, 6)
assert shadow_eligible == 0 and formal_pass == 0

print(f"source={SOURCE}")
print(f"field={FIELD}")
print(f"tier={TIER}")
print(f"gates={len(ROWS)}")
print(f"pass={n_pass}")
print(f"fail={n_fail}")
print(f"unverified={n_unv}")
print(f"evidence_present={ev_present}")
print(f"evidence_missing={ev_missing}")
print(f"verified_usable_sources=0")
print(f"shadow_eligible={shadow_eligible}")
print(f"shadow_started=0")
print(f"paper_started=0")
print(f"paper_status=BLOCKED")
print(f"mid_status=BLOCKED")
print(f"formal_pass={formal_pass}")
print("ok=1")
