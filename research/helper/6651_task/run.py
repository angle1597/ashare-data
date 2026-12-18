def reconcile(reg, rev):
    if len(reg)!=len(set(reg)) or len(rev)!=len(set(rev)): return "INVALID_DUP"
    return "VALID" if set(reg)==set(rev) else "INVALID"
a=[("96","2026-12-21"),("96","2026-12-22")]
cases=[("全一致",reconcile(a,a),"VALID"),("登记单边多出",reconcile(a,a[:1]),"INVALID"),
("复核单边多出",reconcile(a[:1],a),"INVALID"),("双空",reconcile([],[]),"VALID"),
("登记重复",reconcile(a+[a[0]],a),"INVALID_DUP"),("复核重复",reconcile(a,a+[a[0]]),"INVALID_DUP"),
("line错位",reconcile(a,[a[0],("62","2026-12-22")]),"INVALID"),
("review_date错位",reconcile(a,[a[0],("96","2026-12-23")]),"INVALID")]

ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
assert ok==len(cases)
