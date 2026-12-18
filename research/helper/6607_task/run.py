# 6607 合成校验: 判定登记键date单行, trigger与在册/缺版一致, 不采集
def check(registry, row):
    if row["date"] in registry: return "REJECT_DOUBLE_JUDGE"
    if row["trigger"]=="in_register" and row["status"]!="present": return "INVALID_TRIGGER"
    if row["trigger"]=="missing_edition" and row["status"]!="missing": return "INVALID_TRIGGER"
    if row["trigger"] not in ("in_register","missing_edition","http_403_stop"): return "INVALID_TRIGGER"
    if row["trigger"]=="http_403_stop" and row["status"]!="stopped": return "INVALID_TRIGGER"
    return "VALID"
reg={"2026-12-18"}
cases=[({"date":"2026-12-21","trigger":"in_register","status":"present"},"VALID"),
 ({"date":"2026-12-21","trigger":"missing_edition","status":"missing"},"VALID"),
 ({"date":"2026-12-21","trigger":"http_403_stop","status":"stopped"},"VALID"),
 ({"date":"2026-12-18","trigger":"in_register","status":"present"},"REJECT_DOUBLE_JUDGE"),
 ({"date":"2026-12-21","trigger":"in_register","status":"missing"},"INVALID_TRIGGER"),
 ({"date":"2026-12-21","trigger":"missing_edition","status":"present"},"INVALID_TRIGGER"),
 ({"date":"2026-12-21","trigger":"http_403_stop","status":"present"},"INVALID_TRIGGER"),
 ({"date":"2026-12-21","trigger":"unknown","status":"present"},"INVALID_TRIGGER")]
ok=sum(check(reg,r)==e for r,e in cases)
for i,(r,e) in enumerate(cases,1): print(f"case{i}|expect={e}|got={check(reg,r)}")
print(f"synthetic={ok}/{len(cases)} registry_key=date double_judge_rejected=1 no_collection=1")
print("formal_pass=0")
assert ok==len(cases)
