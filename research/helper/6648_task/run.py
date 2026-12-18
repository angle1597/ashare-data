def check(reg, review_trigger, status):
    if len(reg)!=len(set(reg)): return "REJECT_DUP"
    if status not in ("present","missing"): return "REJECT_STATUS"
    want = (status=="missing")
    if review_trigger is not want: return "REJECT_TRIGGER"
    return "ALLOW"
cases=[("次版在册登记",check(["2026-12-22"],False,"present"),"ALLOW"),
("次版缺版登记",check(["2026-12-22"],True,"missing"),"ALLOW"),
("双登记拒绝",check(["2026-12-22","2026-12-22"],False,"present"),"REJECT_DUP"),
("在册却trigger",check(["2026-12-22"],True,"present"),"REJECT_TRIGGER"),
("缺版未trigger",check(["2026-12-22"],False,"missing"),"REJECT_TRIGGER"),
("状态未知",check(["2026-12-22"],False,"unknown"),"REJECT_STATUS"),
("多日各一行",check(["2026-12-21","2026-12-22"],False,"present"),"ALLOW"),
("trigger缺失",check(["2026-12-22"],None,"present"),"REJECT_TRIGGER")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
