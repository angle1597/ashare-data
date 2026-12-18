# 6605 合成校验: STOP告警行字段冻结, 未到16:45不实查
FIELDS=["line","dates","missing","disposition","review_ref"]
def validate(row, expected):
    if set(row)!=set(FIELDS): return "INVALID_FIELDS"
    missing=sorted(set(expected)-set(row["dates"]))
    if row["missing"]!=missing: return "INVALID_MISSING"
    if missing:
        if row["disposition"]!="STOP_NO_DEFER": return "REJECT_DEFER"
        if not row["review_ref"]: return "INVALID_REF"
        return "STOP"
    return "OK" if row["disposition"]=="NONE" else "INVALID_DISPOSITION"
exp=["2026-12-17"]
cases=[
 ({"line":"96","dates":["2026-12-17"],"missing":[],"disposition":"NONE","review_ref":"r1"},"OK"),
 ({"line":"96","dates":[],"missing":["2026-12-17"],"disposition":"STOP_NO_DEFER","review_ref":"r1"},"STOP"),
 ({"line":"96","dates":[],"missing":["2026-12-17"],"disposition":"DEFER_12-21","review_ref":"r1"},"REJECT_DEFER"),
 ({"line":"96","dates":[],"missing":[],"disposition":"STOP_NO_DEFER","review_ref":"r1"},"INVALID_MISSING"),
 ({"line":"96","dates":[],"missing":["2026-12-17"],"disposition":"STOP_NO_DEFER","review_ref":""},"INVALID_REF"),
 ({"line":"96","dates":["2026-12-17"],"missing":[],"disposition":"STOP_NO_DEFER","review_ref":"r1"},"INVALID_DISPOSITION"),
 ({"line":"96","dates":["2026-12-17","2026-12-18"],"missing":[],"disposition":"NONE","review_ref":"r2"},"OK"),
 ({"line":"96","dates":["2026-12-18"],"missing":["2026-12-17"],"disposition":"STOP_NO_DEFER","review_ref":"r2"},"STOP"),
]
ok=sum(validate(r,exp)==e for r,e in cases)
for i,(r,e) in enumerate(cases,1): print(f"case{i}|expect={e}|got={validate(r,exp)}")
print(f"synthetic={ok}/{len(cases)} stop_alert_fields={','.join(FIELDS)} defer_rejected=1 not_yet_1645_no_live_check=1")
print("formal_pass=0")
assert ok==len(cases)
