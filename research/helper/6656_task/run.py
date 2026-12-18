# 6656 STOP次查对账INVALID处置合成演练（合成，只打印）

def act(kind):
 return {"next_new":"OK","replay":"REJECT","backfill":"REJECT","manual":"REJECT","trace_only":"OK"}.get(kind,"REJECT")
cases=[(act("next_new")=="OK","次查新行合法"),(act("replay")=="REJECT","重放对账拒绝"),(act("backfill")=="REJECT","补登记回填拒绝"),(act("manual")=="REJECT","手工改账拒绝"),(act("trace_only")=="OK","只留痕"),(act("unknown")=="REJECT","未知动作拒绝"),(act("")=="REJECT","空动作拒绝"),(act("next_new")!=act("backfill"),"新行与回填隔离")]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
