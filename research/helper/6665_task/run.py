# 6665 双时点对账INVALID处置（合成，只打印；未到16:40不预判）
# 规则: INVALID日原行不可改/不可补登记; 次日新行(新date+step)合法; 重放同键拒绝; 回填改判拒绝
def can_append(existing, new, invalid_dates):
    key=(new["date"],new["step"])
    if key in {(r["date"],r["step"]) for r in existing}: return False
    if new["date"] in invalid_dates: return False  # INVALID日不补登记/不回填
    return True
def can_mutate(row, invalid_dates):
    return row["date"] not in invalid_dates and False  # 已落行一律不可改，只留痕
inv={"2026-12-18"}
rows=[{"date":"2026-12-18","step":"16:40","result":"INVALID"}]
cases=[
 (can_append(rows,{"date":"2026-12-21","step":"16:40"},inv),"INVALID后次日新行合法"),
 (not can_append(rows,{"date":"2026-12-18","step":"16:45"},inv),"INVALID日补登记拒绝"),
 (not can_append(rows,{"date":"2026-12-18","step":"16:40"},inv),"重放同键拒绝"),
 (not can_mutate(rows[0],inv),"INVALID行回填改判拒绝"),
 (can_append(rows,{"date":"2026-12-21","step":"16:45"},inv),"次日另一step新行合法"),
 (not can_append(rows+[{"date":"2026-12-21","step":"16:40"}],{"date":"2026-12-21","step":"16:40"},inv),"次日新行重放拒绝"),
 (len(rows)==1 and rows[0]["result"]=="INVALID","INVALID只留痕原行不变"),
 (can_append([],{"date":"2026-12-21","step":"16:40"},inv),"空账次日首行合法不预判今日"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
