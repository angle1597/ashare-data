# 6596: 62 ledger 16:40 check-result row format (synthetic)
FIELDS=["date"]+[f"c{i}" for i in range(1,9)]+["row_count","hash_prefix","verdict","rule_version"]
def validate(row, seen):
    if list(row)!=FIELDS: return "REJECT fields"
    if row["rule_version"]!="ledger62-check-v1": return "REJECT version"
    cs=[row[f"c{i}"] for i in range(1,9)]
    if any(c not in ("PASS","FAIL","NA") for c in cs): return "REJECT c value"
    if row["verdict"]=="NOT_DUE" and any(c!="NA" for c in cs): return "REJECT prejudged before due"
    if row["verdict"]=="PASS" and any(c!="PASS" for c in cs): return "REJECT pass with non-pass"
    if row["verdict"]=="FAIL" and "FAIL" not in cs: return "REJECT fail without fail item"
    if row["verdict"] not in ("NOT_DUE","PASS","FAIL"): return "REJECT verdict"
    if len(row["hash_prefix"])!=12: return "REJECT hash prefix len"
    if row["date"] in seen: return "REJECT duplicate date"
    return "PASS"
base={"date":"2026-12-18",**{f"c{i}":"NA" for i in range(1,9)},"row_count":7,"hash_prefix":"0123456789ab","verdict":"NOT_DUE","rule_version":"ledger62-check-v1"}
allpass={**base,**{f"c{i}":"PASS" for i in range(1,9)},"row_count":8,"verdict":"PASS"}
onefail={**allpass,"c3":"FAIL","verdict":"FAIL"}
cases=[
 ("not due all NA",dict(base),set(),"PASS"),
 ("all pass",dict(allpass),set(),"PASS"),
 ("one fail verdict fail",dict(onefail),set(),"PASS"),
 ("prejudged not-due",{**base,"c1":"PASS"},set(),"REJECT"),
 ("pass with NA item",{**allpass,"c8":"NA"},set(),"REJECT"),
 ("fail without fail item",{**allpass,"verdict":"FAIL"},set(),"REJECT"),
 ("duplicate date",dict(base),{"2026-12-18"},"REJECT"),
]
ok=0
for name,row,seen,exp in cases:
    got=validate(row,seen); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print(f"6596 ledger62 check row {ok}/{len(cases)}")
print("formal_pass=0")
