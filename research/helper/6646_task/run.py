def check(reg, rev):
    if len(reg)!=len(set(reg)): return "REJECT_DUP"
    if len(rev)!=len(set(rev)): return "REJECT_DUP"
    if set(rev)-set(reg): return "INVALID_NO_REG"
    return "ALLOW"
inv=[("auc96_stop","2026-12-18")]
nxt=[("auc96_stop","2026-12-21")]
cases=[("次查新行登记复核",check(inv+nxt,inv+nxt),"ALLOW"),
("次查同键重复登记",check(inv+nxt+nxt,inv+nxt),"REJECT_DUP"),
("复核缺登记",check(inv,inv+nxt),"INVALID_NO_REG"),
("INVALID日键与次查隔离",check(inv+nxt,nxt),"ALLOW"),
("复核重复行",check(inv+nxt,inv+nxt+nxt),"REJECT_DUP"),
("不同line不冲突",check(inv+[("w4_stop","2026-12-21")],inv+[("w4_stop","2026-12-21")]),"ALLOW"),
("空登记空复核",check([],[]),"ALLOW"),
("登记未复核不无效",check(inv+nxt,inv),"ALLOW")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
