# 6677 冲突统计次日新行登记去重守卫合成校验（合成守卫，只打印）
def register(reg, key):
    return "REJECT_DUP" if key in reg else "OK"
def stat_ok(reg, key):
    return key in reg
k=("2026-12-19",3,1); reg={k}
cases=[
 ("新键登记OK", register(reg,("2026-12-20",2,0))=="OK"),
 ("重复登记拒绝", register(reg,k)=="REJECT_DUP"),
 ("有登记统计有效", stat_ok(reg,k)),
 ("缺登记统计无效", not stat_ok(reg,("2026-12-20",2,0))),
 ("valid_n不同为新键", register(reg,("2026-12-19",4,1))=="OK"),
 ("invalid_n不同为新键", register(reg,("2026-12-19",3,2))=="OK"),
 ("date不同为新键", register(reg,("2026-12-20",3,1))=="OK"),
 ("重放同键不双计", register(reg,k)=="REJECT_DUP" and len(reg)==1),
]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
