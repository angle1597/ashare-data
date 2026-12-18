# 6657 冲突统计次日新行登记去重守卫（合成，只打印）

def reg(rows):
 seen=set();out=[]
 for r in rows:
  if r in seen: out.append("REJECT_DUP")
  else: seen.add(r);out.append("OK")
 return out
def valid(stats,regs): return set(stats)<=set(regs)
a=("2026-12-19",2,1)
cases=[(reg([a])==["OK"],"次日新行合法"),(reg([a,a])==["OK","REJECT_DUP"],"同键重复拒绝"),(reg([a,("2026-12-19",3,1)])==["OK","OK"],"valid_n不同合法"),(reg([a,("2026-12-19",2,2)])==["OK","OK"],"invalid_n不同合法"),(valid([a],[a]),"有登记有效"),(not valid([a],[]),"缺登记无效"),(not valid([("2026-12-19",2,0)],[a]),"键错配无效"),(valid([],[]),"空集不跑收益")]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
