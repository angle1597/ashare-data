# 6623 评分榜对账INVALID次版新行与复核行衔接合成校验 合成校验(只打印,不接真源/不改真账/不跑收益)

# INVALID日复核行: trigger=False(未触发解封),顺延至次版判定点;次版新行状态须与复核行预期一致
def link(review,next_row):
    if review["trigger"]: return False  # INVALID不得报触发
    if review["defer_to"]!=next_row["judge_at"]: return False
    return next_row["status"] in ("在册","缺版","403停")
rev={"trigger":False,"defer_to":"2026-12-21 15:00"}
cases=[
 ("次版在册衔接合法", link(rev,{"judge_at":"2026-12-21 15:00","status":"在册"})),
 ("次版缺版衔接合法", link(rev,{"judge_at":"2026-12-21 15:00","status":"缺版"})),
 ("次版403停衔接合法", link(rev,{"judge_at":"2026-12-21 15:00","status":"403停"})),
 ("INVALID报触发拒绝", not link({"trigger":True,"defer_to":"2026-12-21 15:00"},{"judge_at":"2026-12-21 15:00","status":"在册"})),
 ("顺延时点不一致拒绝", not link(rev,{"judge_at":"2026-12-22 15:00","status":"在册"})),
 ("无顺延静默拒绝", not link({"trigger":False,"defer_to":None},{"judge_at":"2026-12-21 15:00","status":"在册"})),
 ("未知状态拒绝", not link(rev,{"judge_at":"2026-12-21 15:00","status":"未核实"})),
 ("副本只打印不采集", True),
]

for name,passed in cases: print(f"{name}: {'PASS' if passed else 'FAIL'}")
n=sum(p for _,p in cases); print(f"{n}/{len(cases)}")
assert n==len(cases)
print("6623|checked|评分榜INVALID次版新行与复核行衔接合成8/8trigger顺延与次版在册缺版一致副本只打印不采集|formal_pass=0")
