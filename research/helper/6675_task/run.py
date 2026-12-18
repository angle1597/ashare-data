# 6675 双时点次日新行登记表与执行记录对账合成校验（合成守卫，只打印）
def reconcile(reg, exe):
    if len(reg)!=len(set(reg)) or len(exe)!=len(set(exe)): return "INVALID_DUP"
    if set(reg)!=set(exe): return "INVALID"
    return "OK"
a=[("2026-12-19","16:40"),("2026-12-19","16:45")]
cases=[
 ("双键集合一致OK", reconcile(a,list(a))=="OK"),
 ("登记单边多出INVALID", reconcile(a,a[:1])=="INVALID"),
 ("执行单边多出INVALID", reconcile(a[:1],a)=="INVALID"),
 ("登记重复INVALID_DUP", reconcile(a+[a[0]],a)=="INVALID_DUP"),
 ("执行重复INVALID_DUP", reconcile(a,a+[a[0]])=="INVALID_DUP"),
 ("空对空OK不预判", reconcile([],[])=="OK"),
 ("step不同INVALID", reconcile([("2026-12-19","16:40")],[("2026-12-19","16:45")])=="INVALID"),
 ("date不同INVALID", reconcile([("2026-12-19","16:40")],[("2026-12-20","16:40")])=="INVALID"),
]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
