from itertools import product
# 2260: 四名单采集动作表;任一名单无动作/未核实 -> 冲突不可判维持NO_GO+STOP
LISTS=("executor","adjudicator","collector","acceptor")
ACTIONS={"executor":("名单采集人待指派","登记执行人名单","research/helper/2260_任务/evidence_executor","08:10:00"),
"adjudicator":("名单采集人待指派","登记裁决人名单","research/helper/2260_任务/evidence_adjudicator","08:10:00"),
"collector":("名单采集人待指派","登记采集人名单","research/helper/2260_任务/evidence_collector","08:10:00"),
"acceptor":("名单采集人待指派","登记验收人名单","research/helper/2260_任务/evidence_acceptor","08:20:00")}
for k in LISTS: print(k,*ACTIONS[k])
def judge(mask, verified=True):
    if not verified: return "KEEP_NO_GO_STOP_UNVERIFIED_CONFLICT_UNJUDGEABLE"
    if mask!="1111": return "KEEP_NO_GO_STOP_CONFLICT_UNJUDGEABLE"
    return "CONFLICT_JUDGEABLE_NOT_AUTO_GO"  # 名单齐也只可判冲突,不自动GO
rows={}
for bits in product("01",repeat=4):
    m="".join(bits); rows[m]=judge(m)
    print(m,"missing="+(",".join(LISTS[i] for i,b in enumerate(m) if b=="0") or "-"),rows[m])
print(("1111",False),judge("1111",False))
checks=[len(rows)==16,[m for m,s in rows.items() if s.startswith("CONFLICT_JUDGEABLE")]==["1111"],
 sum(s.startswith("KEEP") for s in rows.values())==15,
 all(rows[m].startswith("KEEP") for m in ("0111","1011","1101","1110")),
 judge("1111",False).startswith("KEEP"),
 all(s.endswith("NOT_AUTO_GO") or s.startswith("KEEP") for s in rows.values())]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 四名单逐项采集人/动作/落点/时刻定版,任一名单无动作或未核实则冲突不可判维持NO_GO+STOP;齐备也仅可判冲突不自动GO、不下单。")
