# 6666 STOP次查登记表与复核行对账（合成，只打印；未到16:45不实查）
def reconcile(reg,rev): return set(reg)==set(rev)
A=[("auc96","2026-12-21"),("auc96","2026-12-22")]
cases=[
 (reconcile(A,A),"登记复核一致"),
 (not reconcile(A,A[:1]),"登记单边多出INVALID"),
 (not reconcile(A[:1],A),"复核单边多出INVALID"),
 (reconcile([],[]),"空集不实查不预判"),
 (not reconcile([("auc96","2026-12-21")],[("auc96","2026-12-22")]),"review_date错配INVALID"),
 (not reconcile([("auc96","2026-12-21")],[("other","2026-12-21")]),"line错配INVALID"),
 (reconcile(A,list(reversed(A))),"顺序无关一致"),
 (len(set(A+[A[0]]))==2,"重复键集合不增键"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
