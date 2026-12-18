# 6682 冲突统计登记与统计行逐键对账合成校验（合成守卫，只打印）
def reconcile(reg, stat):
    if len(reg)!=len(set(reg)) or len(stat)!=len(set(stat)): return "INVALID_DUP"
    return "OK" if set(reg)==set(stat) else "INVALID"
a=[("2026-12-19",3,1),("2026-12-20",2,0)]
cases=[("双键集合一致OK",reconcile(a,list(a))=="OK"),("登记单边多出INVALID",reconcile(a,a[:1])=="INVALID"),
("统计单边多出INVALID",reconcile(a[:1],a)=="INVALID"),("登记重复INVALID_DUP",reconcile(a+[a[0]],a)=="INVALID_DUP"),
("统计重复INVALID_DUP",reconcile(a,a+[a[0]])=="INVALID_DUP"),("空对空OK",reconcile([],[])=="OK"),
("valid_n不同INVALID",reconcile([("2026-12-19",3,1)],[("2026-12-19",4,1)])=="INVALID"),
("invalid_n不同INVALID",reconcile([("2026-12-19",3,1)],[("2026-12-19",3,2)])=="INVALID")]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
