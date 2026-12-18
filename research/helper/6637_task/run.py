def check(reg, stat):
    # reg/stat: list of keys (date,valid_n,invalid_n)
    if len(reg)!=len(set(reg)): return "REJECT_DUP"
    if set(stat)-set(reg): return "INVALID_NO_REG"
    if len(stat)!=len(set(stat)): return "REJECT_DUP"
    return "ALLOW"
k1=("2026-12-19",2,1); k2=("2026-12-18",0,1)
cases=[("次日新行登记",check([k2,k1],[k2,k1]),"ALLOW"),
("同键重复登记",check([k1,k1],[k1]),"REJECT_DUP"),
("统计缺登记",check([k2],[k2,k1]),"INVALID_NO_REG"),
("同日改数新键",check([k1,("2026-12-19",3,0)],[k1]),"ALLOW"),
("统计重复行",check([k1],[k1,k1]),"REJECT_DUP"),
("空登记空统计",check([],[]),"ALLOW"),
("仅登记未统计",check([k1],[]),"ALLOW"),
("INVALID日键隔离",check([k2,k1],[k1]),"ALLOW")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
