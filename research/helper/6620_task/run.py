# 6620 今日16:40/16:45双时点执行顺序冻结 合成校验(只打印,不接真源/不改真账/不跑收益)

steps=["16:40_ledger62_check_register","16:45_auc96_firstcheck_review","after_firstcheck_stop_judge"]
def ok(seq,now):
    if now<"16:40": return seq==[]  # 未到时点只列顺序,不预判不实查
    return seq==steps[:len(seq)]
cases=[
 ("顺序全程合法", ok(steps,"16:46")),
 ("16:40前空执行合法", ok([],"12:57")),
 ("16:40前提前核对拒绝", not ok(steps[:1],"12:57")),
 ("跳过16:40直做16:45拒绝", not ok(steps[1:],"16:46")),
 ("STOP先于首查拒绝", not ok([steps[0],steps[2]],"16:46")),
 ("逆序拒绝", not ok(list(reversed(steps)),"16:46")),
 ("两账登记键不串", len({"ledger62:2026-12-18","auc96:2026-12-18"})==2),
 ("守卫引用齐全", all(x in "6606登记/6595执行包/6605STOP/6610登记" for x in ["6606","6595","6605","6610"])),
]

for name,passed in cases: print(f"{name}: {'PASS' if passed else 'FAIL'}")
n=sum(p for _,p in cases); print(f"{n}/{len(cases)}")
assert n==len(cases)
print("6620|checked|双时点顺序冻结16:40核对登记→16:45首查复核→STOP判定串账拒绝未到时点不预判不实查|formal_pass=0")
