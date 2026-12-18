# 6658 评分榜次版对账INVALID处置合成演练（合成，只打印）

def judge(reg_dates,ledger,trigger,status):
 if set(reg_dates)!=set(ledger): return "INVALID"
 if trigger!=status: return "INVALID"
 return "VALID"
def act(k): return {"next_new":"OK","backfill":"REJECT","manual":"REJECT"}.get(k,"REJECT")
cases=[(judge(["2026-12-21"],["2026-12-21"],"在册","在册")=="VALID","一致VALID"),(judge(["2026-12-21"],[],"在册","在册")=="INVALID","登记单边多出INVALID"),(judge([],["2026-12-21"],"缺版","缺版")=="INVALID","账本单边多出INVALID"),(judge(["2026-12-21"],["2026-12-21"],"在册","缺版")=="INVALID","trigger不一致INVALID"),(act("next_new")=="OK","次版新行合法"),(act("backfill")=="REJECT","补登记回填拒绝"),(act("manual")=="REJECT","手工补判拒绝"),(act("collect")=="REJECT","不采集")]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
