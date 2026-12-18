# 6613 合成校验: 合并统计行字段冻结, 只打印不跑收益
FIELDS=["date","valid_n","invalid_n","included_codes"]
def validate(row, results):
    if set(row)!=set(FIELDS): return "INVALID_FIELDS"
    valid={r["code"] for r in results if r["conclusion"]=="VALID"}
    invalid={r["code"] for r in results if r["conclusion"]=="INVALID"}
    inc=set(row["included_codes"])
    if len(row["included_codes"])!=len(inc): return "INVALID_DUP_CODE"
    if inc & invalid: return "INVALID_INCLUDED"
    if row["valid_n"]!=len(inc): return "INVALID_VALID_N"
    if inc!=valid: return "INVALID_INCLUDED_SET"
    if row["invalid_n"]!=len(invalid): return "INVALID_INVALID_N"
    return "OK"
res=[{"code":"000001","conclusion":"VALID"},{"code":"600000","conclusion":"INVALID"}]
row=lambda **kw: {**{"date":"2026-12-18","valid_n":1,"invalid_n":1,"included_codes":["000001"]},**kw}
cases=[(row(),"OK"),(row(valid_n=2),"INVALID_VALID_N"),
 (row(included_codes=["600000"]),"INVALID_INCLUDED"),
 (row(invalid_n=0),"INVALID_INVALID_N"),
 (row(included_codes=[]),"INVALID_VALID_N"),
 (row(included_codes=["000001","000001"],valid_n=2),"INVALID_DUP_CODE"),
 ({k:v for k,v in row().items() if k!="date"},"INVALID_FIELDS"),
 (row(included_codes=["000002"]),"INVALID_INCLUDED_SET")]
ok=0
for i,(r,e) in enumerate(cases,1):
    g=validate(r,res); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} stats_fields={','.join(FIELDS)} valid_n_equals_included=1 invalid_excluded=1 no_return_run=1")
print("formal_pass=0"); assert ok==len(cases)
