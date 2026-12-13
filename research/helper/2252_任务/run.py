# 无监督时每项须有独立证据位，否则该项检测缺位
items=[f"B{i}" for i in range(1,9)]
def judge(evidence): # dict item->bool independent evidence
    missing=[i for i in items if not evidence.get(i)]
    return ("FAIL_CLOSED_MISSING:"+",".join(missing)) if missing else "ALL_DETECTED_REJUDGE_NOT_AUTO_GO"
for n in (0,4,8):
    ev={items[i]:True for i in range(n)}; print("evidence",n,judge(ev))
checks=[judge({}).startswith("FAIL_CLOSED"),judge({i:True for i in items}).startswith("ALL"),"B8" in judge({i:True for i in items[:7]})]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 无监督时B1-B8逐项须独立证据位，任一缺位维持fail-closed；当前证据未核实，按全缺位。")
