# 6688 评分榜次版登记与积累账本逐日对账（合成，副本只打印，不采集）
def reconcile(reg_dates, ledger_dates): return set(reg_dates)==set(ledger_dates)
A=["2026-12-16","2026-12-18"]
cases=[
 (reconcile(A,A),"登记账本逐日一致"),
 (not reconcile(A,A[:1]),"登记单边多出INVALID"),
 (not reconcile(A[:1],A),"账本单边多出INVALID"),
 (reconcile([],[]),"空集不采集"),
 (not reconcile(["2026-12-18"],["2026-12-17"]),"date错配INVALID"),
 (reconcile(A,list(reversed(A))),"顺序无关一致"),
 (reconcile(A,A+["2026-12-18"]),"重复date集合对账不增日"),
 (not reconcile(A+["2026-12-21"],A),"次版未入账本INVALID"),
]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
