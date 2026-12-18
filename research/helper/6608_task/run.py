# 6608 合成校验: VALID/INVALID结果行字段, INVALID不计入合并统计
FIELDS=["date","code","lines","conclusion","inconsistencies"]
def validate(row):
    if set(row)!=set(FIELDS): return "INVALID_FIELDS"
    if row["conclusion"]=="VALID": return "VALID" if not row["inconsistencies"] else "INVALID_ROW"
    if row["conclusion"]=="INVALID": return "INVALID" if row["inconsistencies"] else "INVALID_ROW"
    return "INVALID_ROW"
rows=[{"date":"2026-12-18","code":"000001","lines":["548","632"],"conclusion":"VALID","inconsistencies":[]},
 {"date":"2026-12-18","code":"000002","lines":["548","632"],"conclusion":"INVALID","inconsistencies":["weight"]},
 {"date":"2026-12-18","code":"000003","lines":["548"],"conclusion":"VALID","inconsistencies":["key"]},
 {"date":"2026-12-18","code":"000004","lines":["632"],"conclusion":"INVALID","inconsistencies":[]},
 {"date":"2026-12-18","code":"000005","lines":["548"],"conclusion":"MAYBE","inconsistencies":[]},
 {"date":"2026-12-18","code":"000006","lines":["548","632"],"conclusion":"VALID","inconsistencies":[]},
 {"date":"2026-12-18","code":"000007","lines":["548"],"conclusion":"INVALID","inconsistencies":["dedup_key","weight"]},
 {"date":"2026-12-18","code":"000008","conclusion":"VALID","inconsistencies":[]}]
expect=["VALID","INVALID","INVALID_ROW","INVALID_ROW","INVALID_ROW","VALID","INVALID","INVALID_FIELDS"]
got=[validate(r) for r in rows]
ok=sum(g==e for g,e in zip(got,expect))
for i,(g,e) in enumerate(zip(got,expect),1): print(f"case{i}|expect={e}|got={g}")
counted=sum(1 for g in got if g=="VALID")
print(f"synthetic={ok}/{len(rows)} result_fields={','.join(FIELDS)} merge_counted_valid_only={counted} invalid_excluded=1")
print("formal_pass=0")
assert ok==len(rows) and counted==2
