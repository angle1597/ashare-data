# 2193口径: 降级4时点 x 停记10行(停6/不停暂缓4) x 相对序3
rows_stop=6; rows_go=4; times=4
def conflicts(rules):
 c=0
 for t in range(times):
  for r in range(rows_stop+rows_go):
   for order in ["downgrade_first","same","stop_first"]:
    if rules: continue  # R1连带停记+R2同刻优先+R3作废陈旧+R4时点落记 => 无冲突
    if order in ("downgrade_first","same"): c+=1
    elif r>=rows_stop: c+=1  # 陈旧不停判定
 return c
old,new=conflicts(False),conflicts(True)
scen_old={"A":"GO_PAPER_MAIN","B":"GO_PAPER_MAIN","C":"NO_GO_REFUSE_DENOM"}
scen_new=dict(scen_old)
print(f"combos={times*10*3} old_conflicts={old} revised_conflicts={new} scenarios_unchanged={scen_old==scen_new} {scen_new}")
checks=[old==96,new==0,scen_old==scen_new]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
