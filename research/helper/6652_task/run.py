def check(invalid_date, new_key, *, backfill=False):
    if backfill: return "REJECT"
    if new_key[0]<=invalid_date: return "REJECT"
    if len(new_key)!=3 or new_key[1]<0 or new_key[2]<0: return "REJECT"
    return "ALLOW"
d="2026-12-18"
cases=[("次日新行隔离",check(d,("2026-12-21",2,1)),"ALLOW"),
("INVALID日同日新行",check(d,(d,2,1)),"REJECT"),
("回填改判",check(d,("2026-12-21",2,1),backfill=True),"REJECT"),
("过去日期",check(d,("2026-12-17",2,1)),"REJECT"),
("valid_n为0次日",check(d,("2026-12-21",0,3)),"ALLOW"),
("invalid_n为0次日",check(d,("2026-12-21",3,0)),"ALLOW"),
("负计数",check(d,("2026-12-21",-1,1)),"REJECT"),
("键字段缺失",check(d,("2026-12-21",2)),"REJECT")]

ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
assert ok==len(cases)
