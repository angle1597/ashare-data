# 2228 09:00宣告文案v2终版（只判据不下单）
ANNOUNCE='[首窗fail-closed宣告 v2 09:00唯一宣告] 首窗不可判: 三前置明示位P1逐行分类/P2 main_counted/P3对账PASS均无真实已核实数据源命令(2206, 未核实不编命令), filled_verified=None不填0, 落NO_GO_REFUSE_DENOM; 2200的R1-R4修订稿未通过采纳验收(2207: 2186/2183原文未替换, 逐字替换仍漏D04-D06), R1-R4未生效, 以原文为准, 120组合冲突96未清零, 不得宣称时序一致; 首日记录模板校验31穿透全放行(2216), 22例可致GO误判、回填五列全列污染, STOP停汇总复核不入S9(2222), 加层稿可采纳但生产未采纳(2220)、C6加层验收未满足(2223/2224), 五证据位采集人全待指派、09:00前齐备必缺(2221/2226); 按2208动作表, 前置缺位fail-closed覆盖一切GO, A/B不得落GO_PAPER_MAIN、D不得落GO_RECORD_ONLY; 冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用; 只判据不下单, 正式过线0。解除条件(缺一不解除, 解除后须重判不自动落GO): P1/P2/P3逐位真实命令核实+2207的28项采纳验收全过+C6加层验收全过+STOP五列清零与22例全拒重演, 或人工裁决落记且C6满足。'
must=["NO_GO_REFUSE_DENOM","filled_verified=None","STOP","不入S9","C6","31穿透","22例","采集人全待指派","覆盖一切GO","只判据不下单","正式过线0","缺一不解除","不自动落GO"]
checks=[]
def ck(n,c): checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
print("ANNOUNCE_BEGIN"); print(ANNOUNCE); print("ANNOUNCE_END")
for m in must: ck(f"contains_{m}", m in ANNOUNCE)
# 五情形当前态唯一终态
scen={"A":"GO_PAPER_MAIN","B":"GO_PAPER_MAIN","C":"NO_GO_REFUSE_DENOM","D":"GO_RECORD_ONLY","E":"NO_GO_REFUSE_DENOM"}
gates=dict(C1=False,C2=False,C3=False,C4=False,C5=False,C6=False,STOP_cleared=False)
def terminal(dry,g):
    ok=(g["C1"] and g["C2"] and g["C3"] and g["C4"] and g["C6"] and g["STOP_cleared"]) or (g["C5"] and g["C6"] and g["STOP_cleared"])
    return dry if ok else "NO_GO_REFUSE_DENOM"
for s,dry in scen.items():
    t=terminal(dry,gates); print(f"SCENARIO {s} dry={dry} current={t}")
    ck(f"scenario_{s}_unique_no_go", t=="NO_GO_REFUSE_DENOM")
ck("no_go_claim_in_announce", "不得落GO_PAPER_MAIN" in ANNOUNCE)
p=sum(checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
