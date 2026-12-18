# 6662 冲突统计次日新行登记表与统计行对账（合成，只打印）

def reconcile(reg,stat): return set(reg)==set(stat)
A=[("2026-12-19",1,0),("2026-12-19",0,1)]
cases=[
 (reconcile(A,A),"登记统计一致"),
 (not reconcile(A,A[:1]),"登记单边多出INVALID"),
 (not reconcile(A[:1],A),"统计单边多出INVALID"),
 (reconcile([],[]),"空集不跑收益"),
 (not reconcile([("2026-12-19",1,0)],[("2026-12-18",1,0)]),"date错配INVALID"),
 (not reconcile([("2026-12-19",1,0)],[("2026-12-19",2,0)]),"valid_n错配INVALID"),
 (not reconcile([("2026-12-19",1,0)],[("2026-12-19",1,1)]),"invalid_n错配INVALID"),
 (reconcile(A,list(reversed(A))),"顺序无关一致"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
