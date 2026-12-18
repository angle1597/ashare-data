# 6686 STOP次查新行合法性（合成，只打印，未到16:45不实查）
def valid(row, registered, invalid_dates):
    line, review_date = row
    return row not in registered and line in {62,548,632} and review_date not in invalid_dates and all(review_date>d for d in invalid_dates)
reg={(62,"2026-12-18"),(548,"2026-12-18")}; inv={"2026-12-18"}
cases=[
 (valid((62,"2026-12-19"),reg,inv),"62次查新行合法"),
 (valid((632,"2026-12-19"),reg,inv),"632次查新行合法"),
 (not valid((62,"2026-12-18"),reg,inv),"INVALID日隔离拒绝"),
 (not valid((999,"2026-12-19"),reg,inv),"非法line拒绝"),
 (not valid((62,"2026-12-19"),reg|{(62,"2026-12-19")},inv),"已登记键拒绝"),
 (valid((548,"2026-12-19"),reg|{(62,"2026-12-19")},inv),"同日另一line独立合法"),
 (not valid((62,"2026-12-17"),reg,inv),"INVALID日前回填拒绝"),
 (valid((548,"2026-12-21"),set(),set()),"空登记空INVALID合法"),
]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
