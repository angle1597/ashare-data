# 2239: 2234十四门证据采集动作表校验（只动作表，不改生产代码）
# 依据2234原文(PAT实拉, blob c689193b): A1-A10+B sha+C生产重演+D验收人+E口径=14门, 全过才落地
from itertools import product

# 每门: (门, 对象/分母, 采集人角色, 命令/动作, 落点, 时刻/时序)
GATES = [
 ("A1","L59 pct c[-2]","实施人","改后逐字摘guard调用+行号; grep -n guard_price research/scripts/backtest.py 核对该处","research/helper/2234_任务/evidence/A1.md","T1实施完成即采, B门sha固定前"),
 ("A2","L64 ret20 c[-21]","实施人","同A1逐处摘录, 禁以A1代替; 核无return[]/continue/clamp/默认值/吞错","research/helper/2234_任务/evidence/A2.md","T1, 与A1同批逐处采"),
 ("A3","L65 upper x.c","实施人","同A1逐处摘录+违例中止该票该日特征并计数落点","research/helper/2234_任务/evidence/A3.md","T1"),
 ("A4","L68 night k[j-1].c","实施人","同A1逐处摘录+计数落点","research/helper/2234_任务/evidence/A4.md","T1"),
 ("A5","L69 intra k[j].o","实施人","同A1逐处摘录+计数落点","research/helper/2234_任务/evidence/A5.md","T1"),
 ("A6","L80 mom5 c[-6]","实施人","同A1逐处摘录+计数落点","research/helper/2234_任务/evidence/A6.md","T1"),
 ("A7","L82 atrp c[-1]","实施人","同A1逐处摘录+计数落点","research/helper/2234_任务/evidence/A7.md","T1"),
 ("A8","L83 vol10 c[j-1]","实施人","同A1逐处摘录+计数落点","research/helper/2234_任务/evidence/A8.md","T1"),
 ("A9","L93-99 outcome b(T+1开盘)","实施人","摘guard调用; 违例中止该轮收益计算并报告, 禁只跳单票改样本","research/helper/2234_任务/evidence/A9.md","T1"),
 ("A10","L120 rotation peak(权益倍数)","实施人","摘guard调用; 违例中止该轮回撤计算并报告","research/helper/2234_任务/evidence/A10.md","T1"),
 ("B","替换前/后blob sha+commit sha+diff范围","实施人","采纳时PAT实拉替换前sha(禁沿用2234快照a8c021c1冒充); 提交后实拉替换后sha; diff仅守卫定义+10处调用, 其它改动逐项列","research/helper/2234_任务/evidence/B_sha.md","T2=A1-A10齐后提交时; C门开跑前冻结"),
 ("C","180例生产重演(10处x11异常+7正常)","实施人采集/验收人复跑","import生产模块守卫(禁抄2229原型)跑180例; 异常110全拒泄漏0(含静默40转响亮), 正常70全过误拒0变形0, 0.01接受/0.009拒绝, 错误带站点字段; 记命令+退出码","research/helper/2234_任务/evidence/C_replay_output.txt","T3=B冻结后, 所跑内容与替换后sha逐字一致否则作废"),
 ("D","验收人证据位","验收人(须非实施人)","逐门判定A1-A10/B/C/E+每门证据落点(路径/sha/行号)+签字; 口头已改不算","research/helper/2234_任务/evidence/D_signoff.md","T4=C/E证据齐后, 判定宣称前; 含时区时刻"),
 ("E","MIN_PRICE=0.01口径核实","数据口径核实人","以数据口径证据核复权价/退市整理期低价可否合法<0.01; 若可, 按口径重定下界并重跑C; 异常价出现率只记录不作门槛","research/helper/2234_任务/evidence/E_min_price.md","T0实施前先核(决定下界), 最迟T4判定前; 未核实不得判落地"),
]
FIELDS = ["gate","object","collector","command","landing","timing"]

def verdict(evidence):  # evidence: 14个bool, 证据是否已采齐且过
    return "GUARD_LANDED" if all(evidence) else "NOT_LANDED_SILENT_RISK_MAINTAINED"

checks=[]
def ck(name, cond, detail=""):
    checks.append((name,bool(cond),detail)); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

ck("14门齐全 A1-A10/B/C/D/E", [g[0] for g in GATES]==[f"A{i}" for i in range(1,11)]+["B","C","D","E"])
ck("逐门六字段(门/对象/采集人/命令/落点/时刻)全非空", all(len(g)==6 and all(str(x).strip() for x in g) for g in GATES), f"rows={len(GATES)} fields={FIELDS}")
ck("落点逐门唯一", len({g[4] for g in GATES})==14)
ck("采集人角色明示且D非实施人", "非实施人" in GATES[12][2] and all(g[2] for g in GATES))
ck("时序T0(E先核)<T1(A)<T2(B)<T3(C)<T4(D)齐备", all(any(t in g[5] for t in ["T0","T1","T2","T3","T4"]) for g in GATES))
# 动作表定义齐 != 证据采齐: 当前证据0/14 (2234实拉: 生产无守卫)
ck("动作已定义14/14但证据采齐0/14, 当前维持未落地", verdict([False]*14)=="NOT_LANDED_SILENT_RISK_MAINTAINED")
# 任一门无动作/无证据 -> 未落地 (逐门删一)
ck("任一单门缺失14种逐一均维持未落地", all(verdict([i!=j for i in range(14)])=="NOT_LANDED_SILENT_RISK_MAINTAINED" for j in range(14)))
combos=list(product([False,True],repeat=14)); landed=sum(verdict(c)=="GUARD_LANDED" for c in combos)
ck("16384组合仅1组全齐判落地", len(combos)==16384 and landed==1, f"landed={landed}/{len(combos)} maintained={len(combos)-landed}")
ck("13/14不给部分分", verdict([True]*13+[False])=="NOT_LANDED_SILENT_RISK_MAINTAINED")
for g in GATES: print(" | ".join(g))
print(f"checks {sum(c for _,c,_ in checks)}/{len(checks)}")
print("结论: 十四门动作表已定义(采集人/命令/落点/时刻逐门齐), 证据当前0/14, 任一门无动作/无证据守卫维持未落地, 静默错值风险维持; 正式过线0, 无策略候选。")
assert all(c for _,c,_ in checks)
