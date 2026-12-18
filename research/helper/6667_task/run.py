# 6667 冲突统计对账INVALID处置（合成，只打印；不跑收益）
def can_append(existing,new,invalid_dates):
    key=(new["date"],new["valid_n"],new["invalid_n"])
    if key in {(r["date"],r["valid_n"],r["invalid_n"]) for r in existing}: return False
    if new["date"] in invalid_dates: return False
    return True
inv={"2026-12-18"}
rows=[{"date":"2026-12-18","valid_n":1,"invalid_n":1,"result":"INVALID"}]
cases=[
 (can_append(rows,{"date":"2026-12-21","valid_n":2,"invalid_n":0},inv),"INVALID后次日新行合法"),
 (not can_append(rows,{"date":"2026-12-18","valid_n":2,"invalid_n":0},inv),"INVALID日改数补行拒绝"),
 (not can_append(rows,{"date":"2026-12-18","valid_n":1,"invalid_n":1},inv),"重放同键拒绝"),
 (rows[0]["valid_n"]==1 and rows[0]["invalid_n"]==1,"INVALID只留痕不改数"),
 (can_append(rows,{"date":"2026-12-21","valid_n":0,"invalid_n":0},inv),"次日零计数新行合法"),
 (not can_append(rows+[{"date":"2026-12-21","valid_n":2,"invalid_n":0}],{"date":"2026-12-21","valid_n":2,"invalid_n":0},inv),"次日新行重放拒绝"),
 (can_append(rows,{"date":"2026-12-22","valid_n":1,"invalid_n":1},inv),"隔日同计数新键合法"),
 (not can_append(rows,{"date":"2026-12-18","valid_n":0,"invalid_n":2},inv),"回填改判拒绝"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
