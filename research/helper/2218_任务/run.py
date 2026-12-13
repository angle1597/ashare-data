# 2218 09:00宣告解除条件证据位表（2213解除条件逐项，只判据不下单）
# 依据: 2213宣告解除条件原文: P1/P2/P3逐位真实命令核实+2207的28项采纳验收全过, 或人工裁决落记; 缺一不解除, 解除后须重判不自动落GO
# 2209: 补D04-D06后28/28文本层可采纳, 原文未改执行层未采纳降级 -> 采纳验收证据仍缺执行层落点
conds = [
 # id, 条件, 证据来源(应), 证据时刻(应), 缺失落点, 当前证据态
 ("C1","P1逐行分类真实命令核实","真实数据源命令+实抓输出落盘文件","09:00宣告前","首窗不可判,filled_verified=None","缺失(2206:无已核实命令)"),
 ("C2","P2 main_counted真实命令核实","真实数据源命令+实抓输出落盘文件","09:00宣告前","同C1","缺失(2206:无已核实命令)"),
 ("C3","P3对账PASS真实命令核实","真实数据源命令+对账PASS落盘记录","09:00宣告前","同C1","缺失(2206:无已核实命令)"),
 ("C4","2207的28项采纳验收全过(执行层)","2186/2183原文替换后sha+28项逐项验收记录","09:00宣告前","R1-R4未生效,以原文为准","缺失(2209:文本层28/28可采纳,原文未改执行层未采纳)"),
 ("C5","人工裁决落记(替代路径,与C1-C4二选一)","裁决原文+落记文件路径+时刻","09:00宣告前","维持宣告","缺失(未核实有裁决落记)"),
]
def released(ev):
    # ev: dict id->bool ; 解除 = (C1&C2&C3&C4) or C5
    return (ev["C1"] and ev["C2"] and ev["C3"] and ev["C4"]) or ev["C5"]
def after_release(ev):
    # 解除后不自动落GO: 终态恒为重判
    return "REJUDGE_REQUIRED_NOT_AUTO_GO" if released(ev) else "NO_GO_REFUSE_DENOM"
checks=[]
cur={c[0]:False for c in conds}
checks.append(("当前态不解除", released(cur)==False and after_release(cur)=="NO_GO_REFUSE_DENOM"))
# 缺一不解除: C1-C4任一缺(且无C5)不解除
for miss in ["C1","C2","C3","C4"]:
    ev={"C1":True,"C2":True,"C3":True,"C4":True,"C5":False}; ev[miss]=False
    checks.append((f"缺{miss}不解除", released(ev)==False))
ev={"C1":True,"C2":True,"C3":True,"C4":True,"C5":False}
checks.append(("C1-C4齐备解除", released(ev)==True))
checks.append(("解除后不自动GO", after_release(ev)=="REJUDGE_REQUIRED_NOT_AUTO_GO"))
ev2={"C1":False,"C2":False,"C3":False,"C4":False,"C5":True}
checks.append(("人工裁决替代路径解除", released(ev2)==True and after_release(ev2)=="REJUDGE_REQUIRED_NOT_AUTO_GO"))
checks.append(("五条件证据位齐(来源/时刻/缺失落点)", all(c[2] and c[3] and c[4] for c in conds) and len(conds)==5))
checks.append(("当前五位全缺失明示", all(c[5].startswith("缺失") for c in conds)))
for c in conds:
    print(c[0], c[1], "|来源:",c[2],"|时刻:",c[3],"|缺失落点:",c[4],"|当前:",c[5])
print("当前态终态:", after_release(cur))
for name,ok in checks: print(("PASS" if ok else "FAIL"), name)
print(f"checks {sum(ok for _,ok in checks)}/{len(checks)}")
assert all(ok for _,ok in checks)
