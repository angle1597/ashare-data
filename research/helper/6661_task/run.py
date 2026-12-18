# 6661 STOP对账INVALID次查新行登记去重守卫（合成，只打印）

def reg(rows):
 seen=set();out=[]
 for line,d in rows:
  k=(line,d)
  out.append("REJECT_DUP" if k in seen else "OK");seen.add(k)
 return out
def valid(rev,regs): return set(rev)<=set(regs)
cases=[
 (reg([("96","2026-12-19")])==["OK"],"次查新行合法"),
 (reg([("96","2026-12-19")]*2)==["OK","REJECT_DUP"],"同键重复拒绝"),
 (reg([("96","2026-12-19"),("96","2026-12-22")])==["OK","OK"],"不同review_date合法"),
 (reg([("96","2026-12-19"),("62","2026-12-19")])==["OK","OK"],"不同line合法"),
 (valid([("96","2026-12-19")],[("96","2026-12-19")]),"有登记复核有效"),
 (not valid([("96","2026-12-19")],[]),"缺登记复核无效"),
 (not valid([("96","2026-12-22")],[("96","2026-12-19")]),"日期错配无效"),
 (valid([],[]),"空集不实查"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
