# 6692_task 冲突统计INVALID次日新行与统计行衔接合成校验（合成副本，只打印，真账未碰）

rows={}  # key -> status
def add(date,v,i,status="VALID"):
    k=(date,v,i)
    if k in rows: return "REJECT_DUP"
    if any(d==date and s=="INVALID" for (d,_,_),s in rows.items()) and status=="VALID" and date=="2026-12-18":
        return "REJECT_BACKFILL_INVALID_DAY"
    rows[k]=status; return "OK"
def counted():
    return sum(v for (d,v,i),s in rows.items() if s=="VALID")
cases=[
 ("INVALID日统计行留痕", add("2026-12-18",3,1,"INVALID"), "OK"),
 ("INVALID日回填改判拒绝", add("2026-12-18",4,0,"VALID"), "REJECT_BACKFILL_INVALID_DAY"),
 ("次日新行登记", add("2026-12-21",2,1,"VALID"), "OK"),
 ("次日同键重放拒绝", add("2026-12-21",2,1,"VALID"), "REJECT_DUP"),
 ("次日不同计数新键", add("2026-12-22",1,2,"VALID"), "OK"),
 ("INVALID不计入valid合计", counted(), 3),
 ("INVALID日键隔离保留", rows[("2026-12-18",3,1)], "INVALID"),
 ("次日行状态VALID", rows[("2026-12-21",2,1)], "VALID"),
]

ok=0
for name,got,want in cases:
    passed = got==want
    ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"synthetic={ok}/{len(cases)}")
print("formal_pass=0")
