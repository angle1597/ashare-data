def check(reg, exe):
    # reg/exe: list of (date, step); step in {1640,1645,stop}
    if any(s not in ("1640","1645","stop") for _,s in reg+exe): return "REJECT_BAD_STEP"
    if len(reg)!=len(set(reg)): return "REJECT_DUP"
    if len(exe)!=len(set(exe)): return "REJECT_DUP"
    if set(exe)-set(reg): return "INVALID_NO_REG"
    return "ALLOW"
inv=[("2026-12-18","1640"),("2026-12-18","1645")]
nxt=[("2026-12-21","1640"),("2026-12-21","1645")]
cases=[("次日新行登记执行",check(inv+nxt,inv+nxt),"ALLOW"),
("次日同键重复登记",check(inv+nxt+nxt[:1],inv+nxt),"REJECT_DUP"),
("执行缺登记",check(inv,inv+nxt[:1]),"INVALID_NO_REG"),
("同日不同step不冲突",check(inv,inv),"ALLOW"),
("INVALID日键与次日隔离",check(inv+nxt,nxt),"ALLOW"),
("执行重复行",check(inv,inv+inv[:1]),"REJECT_DUP"),
("未知step拒绝",check([("2026-12-21","1700")],[]),"REJECT_BAD_STEP"),
("空登记空执行",check([],[]),"ALLOW")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
