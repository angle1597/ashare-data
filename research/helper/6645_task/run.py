def reconcile(reg, exe):
    if len(reg)!=len(set(reg)) or len(exe)!=len(set(exe)): return "INVALID_DUP"
    return "VALID" if set(reg)==set(exe) else "INVALID"
a=[("2026-12-21","1640"),("2026-12-21","1645"),("2026-12-21","stop")]
cases=[("全一致",reconcile(a,a),"VALID"),
("登记单边多出",reconcile(a,a[:2]),"INVALID"),
("执行单边多出",reconcile(a[:2],a),"INVALID"),
("双空集合",reconcile([],[]),"VALID"),
("登记重复键",reconcile(a+[a[0]],a),"INVALID_DUP"),
("执行重复键",reconcile(a,a+[a[0]]),"INVALID_DUP"),
("step错位",reconcile(a,[a[0],a[1],("2026-12-21","1640")]),"INVALID_DUP"),
("date错位",reconcile(a,[a[0],a[1],("2026-12-22","stop")]),"INVALID")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
