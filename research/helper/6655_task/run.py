# 6655 双时点INVALID次日新行登记去重守卫（合成，只打印）

def reg(rows):
 seen=set(); out=[]
 for d,s in rows:
  k=(d,s)
  if k in seen: out.append("REJECT_DUP")
  else: seen.add(k); out.append("OK")
 return out
def valid(exec_rows,reg_rows): return set(exec_rows)<=set(reg_rows)
cases=[
 (reg([("2026-12-19","16:40")])==["OK"],"次日新行合法"),
 (reg([("2026-12-19","16:40"),("2026-12-19","16:40")])==["OK","REJECT_DUP"],"同键重复拒绝"),
 (reg([("2026-12-19","16:40"),("2026-12-19","16:45")])==["OK","OK"],"不同step合法"),
 (reg([("2026-12-18","16:40"),("2026-12-19","16:40")])==["OK","OK"],"不同date合法"),
 (valid([("2026-12-19","16:40")],[("2026-12-19","16:40")]),"有登记执行有效"),
 (not valid([("2026-12-19","16:40")],[]),"缺登记执行无效"),
 (not valid([("2026-12-19","16:45")],[("2026-12-19","16:40")]),"step错配无效"),
 (valid([],[]),"空集不预判"),
]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
