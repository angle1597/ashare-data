# 6685 双时点次日新行合法性（合成，只打印，未到16:40不预判）
def valid(row, registered, invalid_dates):
    date, step = row
    return row not in registered and step in {"16:40","16:45"} and date not in invalid_dates and all(date>d for d in invalid_dates)
reg={("2026-12-18","16:40"),("2026-12-18","16:45")}; inv={"2026-12-18"}
cases=[
 (valid(("2026-12-19","16:40"),reg,inv),"次日16:40新行合法"),
 (valid(("2026-12-19","16:45"),reg,inv),"次日16:45新行合法"),
 (not valid(("2026-12-18","16:40"),reg,inv),"INVALID日隔离拒绝"),
 (not valid(("2026-12-19","09:32"),reg,inv),"非法时点拒绝"),
 (not valid(("2026-12-19","16:40"),reg|{("2026-12-19","16:40")},inv),"已登记键拒绝"),
 (valid(("2026-12-19","16:45"),reg|{("2026-12-19","16:40")},inv),"同日另一时点独立合法"),
 (not valid(("2026-12-17","16:40"),reg,inv),"INVALID日前回填拒绝"),
 (valid(("2026-12-21","16:40"),set(),set()),"空登记空INVALID合法"),
]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
