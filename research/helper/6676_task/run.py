# 6676 STOP次查登记表与复核行对账合成校验（合成守卫，只打印）
def reconcile(reg, rev):
    if len(reg)!=len(set(reg)) or len(rev)!=len(set(rev)): return "INVALID_DUP"
    if set(reg)!=set(rev): return "INVALID"
    return "OK"
a=[("62","2026-12-19"),("548","2026-12-19"),("632","2026-12-19")]
cases=[
 ("三线键集合一致OK", reconcile(a,list(a))=="OK"),
 ("登记单边多出INVALID", reconcile(a,a[:2])=="INVALID"),
 ("复核单边多出INVALID", reconcile(a[:2],a)=="INVALID"),
 ("登记重复INVALID_DUP", reconcile(a+[a[0]],a)=="INVALID_DUP"),
 ("复核重复INVALID_DUP", reconcile(a,a+[a[0]])=="INVALID_DUP"),
 ("空对空OK不实查", reconcile([],[])=="OK"),
 ("line不同INVALID", reconcile([("62","2026-12-19")],[("548","2026-12-19")])=="INVALID"),
 ("review_date不同INVALID", reconcile([("62","2026-12-19")],[("62","2026-12-20")])=="INVALID"),
]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
