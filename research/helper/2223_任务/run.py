# 2223 首窗宣告终核v2: 2213宣告+2216须加层+2218证据位
# 2218解除: (C1&C2&C3&C4) or C5人工裁决; 2216: 4处放行穿透31/31, 模板校验须加层
# 判定: 加层验收列为新增解除前置C6(31穿透全拒+合法不误拒, 证据落盘); C5人工裁决亦须明示是否豁免C6, 未明示不豁免
def released(ev):
    base=(ev["C1"] and ev["C2"] and ev["C3"] and ev["C4"] and ev["C6"])
    manual=ev["C5"] and ev["C6"]  # 裁决未明示豁免C6时不豁免
    return base or manual
def terminal(ev,scenario):
    if not released(ev): return "NO_GO_REFUSE_DENOM"
    return "REJUDGE_REQUIRED_NOT_AUTO_GO"  # 解除后重判, 五情形均不自动GO
cur={k:False for k in ["C1","C2","C3","C4","C5","C6"]}
scen=["A全顺","B首FAIL回退成功","C二次FAIL","D污染","E同刻"]
checks=[]
checks.append(("当前态不解除",released(cur)==False))
checks.append(("五情形当前全NO_GO",all(terminal(cur,s)=="NO_GO_REFUSE_DENOM" for s in scen)))
ev={"C1":True,"C2":True,"C3":True,"C4":True,"C5":False,"C6":False}
checks.append(("旧条件齐但无C6不解除(新增前置生效)",released(ev)==False))
ev["C6"]=True
checks.append(("含C6齐备解除",released(ev)==True))
checks.append(("解除后五情形全重判不自动GO",all(terminal(ev,s)=="REJUDGE_REQUIRED_NOT_AUTO_GO" for s in scen)))
ev2={"C1":False,"C2":False,"C3":False,"C4":False,"C5":True,"C6":False}
checks.append(("人工裁决未豁免C6不解除",released(ev2)==False))
ev2["C6"]=True
checks.append(("人工裁决+C6解除",released(ev2)==True))
for s in scen: print(s,"当前终态",terminal(cur,s))
print("解除条件v2: (C1逐行分类&C2 main_counted&C3对账PASS&C4 28项执行层&C6加层验收31全拒) 或 (C5人工裁决落记&C6); 缺一不解除, 解除后重判不自动GO")
print("当前: C1-C6全缺失(2218五位全缺+2216加层未实施未验收), 宣告维持NO_GO_REFUSE_DENOM, 只判据不下单")
for n,ok in checks: print(("PASS" if ok else "FAIL"),n)
print(f"checks {sum(o for _,o in checks)}/{len(checks)}")
assert all(o for _,o in checks)
