from itertools import product
# 2262: B1-B8降级缺位项补独立证据:时限内+新证据独立+复核通过才解除该项缺位
def judge_item(within_deadline, independent, rechecked, verified=True):
    if not verified: return "KEEP_FAIL_CLOSED_UNVERIFIED"
    if not (within_deadline and independent and rechecked): return "KEEP_FAIL_CLOSED_SUPPLEMENT_INCOMPLETE"
    return "ITEM_RESTORED_NOT_AUTO_GO"
rows={}
for bits in product([False,True],repeat=3):
    rows[bits]=judge_item(*bits); print(bits,rows[bits])
# 全局:八项任一仍缺位 -> fail-closed
def judge_global(restored_mask):
    return "ALL_RESTORED_REJUDGE_ONLY_NOT_AUTO_GO" if restored_mask=="11111111" else "KEEP_FAIL_CLOSED_ANY_MISSING"
for m in ("11111111","11111110","01111111","00000000"): print(m,judge_global(m))
checks=[len(rows)==8,[k for k,v in rows.items() if v.startswith("ITEM_RESTORED")]==[(True,True,True)],
 judge_item(True,True,True,False).startswith("KEEP"),
 judge_global("11111111").endswith("NOT_AUTO_GO"),
 all(judge_global("1"*i+"0"+"1"*(7-i)).startswith("KEEP") for i in range(8)),
 all(v.endswith("NOT_AUTO_GO") or v.startswith("KEEP") for v in rows.values())]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 降级项补证须时限内(本轮08:30冻结前,逾期入下一轮)+新证据独立+复核通过三门齐备才恢复该项,八项任一未齐维持fail-closed,真实补证未核实按缺位、不下单。")
