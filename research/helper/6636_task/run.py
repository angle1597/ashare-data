def reconcile(reg, rev):
    if len(reg)!=len(set(reg)) or len(rev)!=len(set(rev)): return "INVALID_DUP"
    return "VALID" if set(reg)==set(rev) else "INVALID"
a=[("auc96","2026-12-18"),("auc96","2026-12-21")]
cases=[("全一致",reconcile(a,a),"VALID"),
("登记单边多出",reconcile(a,a[:1]),"INVALID"),
("复核单边多出",reconcile(a[:1],a),"INVALID"),
("双空集合",reconcile([],[]),"VALID"),
("登记重复键",reconcile(a+[a[0]],a),"INVALID_DUP"),
("复核重复键",reconcile(a,a+[a[0]]),"INVALID_DUP"),
("line错位",reconcile(a,[("w4","2026-12-18"),a[1]]),"INVALID"),
("review_date错位",reconcile(a,[("auc96","2026-12-17"),a[1]]),"INVALID")]
ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
