# 2230 2225五列清零证据采集动作表（只动作表不下单）
# 2225七位:五列(时刻3/宣告8/终态28/分母10/与干跑一致17,合计66)+DIRECT22+POTENTIAL4
# 每位规定 采集人(角色,具体人未核实/待指派)/命令(模板,生产入口未核实)/落点/时刻(要求,具体时刻未核实)
# executed=False 表示尚无采集动作证据;任一位未执行维持STOP_MAINTAINED
ACTIONS=[
 # slot, hits, collector_role, command_template, landing, timing_rule
 ("COL_时刻",3,"校验器维护者(具体人未核实/待指派)","生产校验重演命中3例时刻列全拒(生产入口未核实)","research/helper/2230_任务/evidence/col_time/","生产版本冻结后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
 ("COL_宣告",8,"校验器维护者(具体人未核实/待指派)","生产校验重演命中8例宣告列全拒(生产入口未核实)","research/helper/2230_任务/evidence/col_announce/","生产版本冻结后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
 ("COL_终态",28,"校验器维护者(具体人未核实/待指派)","生产校验重演命中28例终态列全拒(生产入口未核实)","research/helper/2230_任务/evidence/col_terminal/","生产版本冻结后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
 ("COL_分母",10,"校验器维护者(具体人未核实/待指派)","生产校验重演命中10例分母列全拒(生产入口未核实)","research/helper/2230_任务/evidence/col_denom/","生产版本冻结后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
 ("COL_与干跑一致",17,"校验器维护者(具体人未核实/待指派)","生产校验重演命中17例一致列全拒,含consistent=N不得落主码(生产入口未核实)","research/helper/2230_任务/evidence/col_consistent/","生产版本冻结后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
 ("DIRECT22",22,"独立复核者(具体人未核实/待指派)","22例GO误判逐例全拒重演,errs落盘并绑生产sha(生产入口未核实)","research/helper/2230_任务/evidence/direct22/","五列采集后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
 ("POTENTIAL4",4,"独立复核者(具体人未核实/待指派)","4例potential逐例处置:全拒或证明不可达GO(生产入口未核实)","research/helper/2230_任务/evidence/potential4/","五列采集后、汇总复核前;落盘记ISO时刻,具体时刻未核实"),
]
executed={a[0]:False for a in ACTIONS}
def verdict(ex): return "STOP_LIFTABLE_REJUDGE" if all(ex.values()) else "STOP_MAINTAINED"
checks=[]
def ck(n,c): checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
for slot,hits,who,cmd,land,when in ACTIONS:
    print(f"ACTION {slot} hits={hits} 采集人={who} 命令={cmd} 落点={land} 时刻={when} executed={executed[slot]}")
print("CURRENT",verdict(executed))
ck("slots_7",len(ACTIONS)==7)
ck("col_hits_total_66",sum(a[1] for a in ACTIONS[:5])==66)
ck("direct22_potential4",ACTIONS[5][1]==22 and ACTIONS[6][1]==4)
ck("each_slot_4_fields",all(all(a[i].strip() for i in (2,3,4,5)) for a in ACTIONS))
ck("landings_unique_under_helper",len({a[4] for a in ACTIONS})==7 and all(a[4].startswith("research/helper/2230_任务/evidence/") for a in ACTIONS))
ck("unverified_marked",all("未核实" in a[2] and "未核实" in a[3] and "未核实" in a[5] for a in ACTIONS))
ck("current_no_action_stop",verdict(executed)=="STOP_MAINTAINED" and not any(executed.values()))
for k in executed:
    ex=dict.fromkeys(executed,True); ex[k]=False
    ck(f"missing_only_{k}",verdict(ex)=="STOP_MAINTAINED")
ck("all_executed_liftable_rejudge_only",verdict(dict.fromkeys(executed,True))=="STOP_LIFTABLE_REJUDGE")
p=sum(checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
