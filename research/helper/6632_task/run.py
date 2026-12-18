"""合成守卫校验，只打印，不碰真账/真源。"""

def judge(invalid_day, rows):
    seen=set()
    for row in rows:
        key=(row["date"],row["valid_n"],row["invalid_n"])
        if key in seen: return "REJECT_DUP"
        seen.add(key)
        if row.get("backfill"): return "REJECT_BACKFILL"
        if row["date"]==invalid_day and row.get("rejudge"): return "REJECT_REJUDGE"
        if row["date"]<invalid_day: return "REJECT_PAST"
    return "VALID"
R=lambda d,v,i,**kw: dict(date=d,valid_n=v,invalid_n=i,**kw)
cases=[
 ("次日新行合法", judge("2026-12-18",[R("2026-12-21",2,1)]), "VALID"),
 ("次日键不同计数", judge("2026-12-18",[R("2026-12-21",0,3)]), "VALID"),
 ("同日原行留痕", judge("2026-12-18",[R("2026-12-18",1,1)]), "VALID"),
 ("同日改判", judge("2026-12-18",[R("2026-12-18",2,0,rejudge=True)]), "REJECT_REJUDGE"),
 ("回填标记", judge("2026-12-18",[R("2026-12-21",2,1,backfill=True)]), "REJECT_BACKFILL"),
 ("重复键", judge("2026-12-18",[R("2026-12-21",2,1)]*2), "REJECT_DUP"),
 ("过去日期新行", judge("2026-12-18",[R("2026-12-17",2,1)]), "REJECT_PAST"),
 ("次日加再下一日", judge("2026-12-18",[R("2026-12-21",2,1),R("2026-12-22",1,0)]), "VALID"),
]

ok=0
for name,got,want in cases:
    passed = got==want; ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"cases={ok}/{len(cases)} formal_pass=0")
assert ok==len(cases)
