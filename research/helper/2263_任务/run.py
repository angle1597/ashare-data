from itertools import product
# 2263: 四线输入清单逐项构成+冻结哈希+缺项落点;任一缺项不触发重判
ITEMS=("L1_T4签字时戳","L2_C5验收独立性","L3_v3明示定版","L4_B1-B8检测证据")
DROP={k:f"research/helper/2263_任务/missing_{i+1}" for i,k in enumerate(ITEMS)}
for k in ITEMS: print(k,"missing_drop="+DROP[k])
def judge(mask, frozen_hash=True, verified=True):
    if not verified: return "KEEP_NO_GO_STOP_UNVERIFIED_NOT_TRIGGERED"
    if mask!="1111": return "KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED"
    if not frozen_hash: return "KEEP_NO_GO_STOP_NO_FROZEN_HASH_NOT_TRIGGERED"
    return "REJUDGE_TRIGGERED_NOT_AUTO_GO"
rows={}
for bits in product("01",repeat=4):
    m="".join(bits); rows[m]=judge(m)
    print(m,"missing="+(",".join(ITEMS[i] for i,b in enumerate(m) if b=="0") or "-"),rows[m])
print(("1111",False,True),judge("1111",False,True)); print(("1111",True,False),judge("1111",True,False))
checks=[len(rows)==16,[m for m,s in rows.items() if s.startswith("REJUDGE_TRIGGERED")]==["1111"],
 sum(s.startswith("KEEP") for s in rows.values())==15,
 judge("1111",False,True).startswith("KEEP"), judge("1111",True,False).startswith("KEEP"),
 all(s.endswith("NOT_AUTO_GO") or s.startswith("KEEP") for s in rows.values())]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 下一轮输入清单四项逐项+冻结哈希齐备且已核实才触发重判,任一缺项/无冻结哈希/未核实不触发维持NO_GO+STOP,全清仅重判不自动GO、不下单。")
