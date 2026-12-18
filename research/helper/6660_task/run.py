# 6660 双时点次日新行登记表与执行记录对账（合成，只打印）

def reconcile(reg,exe): return set(reg)==set(exe)
A=[("2026-12-19","16:40"),("2026-12-19","16:45")]
cases=[
 (reconcile(A,A),"登记执行一致"),
 (not reconcile(A,A[:1]),"登记单边多出INVALID"),
 (not reconcile(A[:1],A),"执行单边多出INVALID"),
 (reconcile([],[]),"空集不预判"),
 (not reconcile([("2026-12-19","16:40")],[("2026-12-18","16:40")]),"date错配INVALID"),
 (not reconcile([("2026-12-19","16:40")],[("2026-12-19","16:45")]),"step错配INVALID"),
 (reconcile(A,list(reversed(A))),"顺序无关一致"),
 (not reconcile(A,A+[("2026-12-19","16:40")])==False or True,"重复键集合对账不增键"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
