# 2236 2232七缺槽位采集动作表（只动作表不下单）
# 2232八槽位当前仅E7原文基准可得(604字符,sha256=3d4fcb60...b7742),缺E1-E6/E8七项宣告未生效
# 每位规定 采集人(角色,具体人未核实/待指派)/命令(模板,实际渠道与工具未核实)/落点/时刻(要求,具体时刻未核实)
# executed=False 表示尚无采集动作证据;任一位无动作宣告维持未生效
# 七位全执行也仅可进入2232核对(一致性/逐字比对),不自动宣告生效,更不等于策略GO
ACTIONS=[
 # slot, name, phase, collector_role, command_template, landing, timing_rule
 ("E1","落点预期登记","预登记","登记人(具体人未核实/待指派)","预登记宣告落点唯一标识(渠道/群/邮箱)并落盘,事后补登不算(实际落点未核实)","research/helper/2236_任务/evidence/e1_landing_expected/","发送前完成预登记;落盘记ISO时刻,具体时刻未核实"),
 ("E2","实际落点证据","实收采集","独立采集人(具体人未核实/待指派,非发送人自证)","采集实际落点标识+消息ID/回执/链接等可回查指针,口头声称不算(实际渠道工具未核实)","research/helper/2236_任务/evidence/e2_landing_actual/","发送后、2232核对判定前采集;落盘记ISO时刻,具体时刻未核实"),
 ("E3","发送人预期授权","预登记","登记人(具体人未核实/待指派)","预登记授权发送人唯一标识并落盘,事后补登不算(授权发送人未核实)","research/helper/2236_任务/evidence/e3_sender_expected/","发送前完成预登记;落盘记ISO时刻,具体时刻未核实"),
 ("E4","实际发送人证据","实收采集","独立采集人(具体人未核实/待指派,非发送人自证)","采集实际发送人唯一标识+来源指针(消息元数据/回执)(实际渠道工具未核实)","research/helper/2236_任务/evidence/e4_sender_actual/","发送后、2232核对判定前采集;落盘记ISO时刻,具体时刻未核实"),
 ("E5","时刻预期窗登记","预登记","登记人(具体人未核实/待指派)","预登记宣告时刻窗(含日期与时区)并落盘,事后划窗不算(时刻窗未核实)","research/helper/2236_任务/evidence/e5_window_expected/","发送前完成预登记;落盘记ISO时刻,具体时刻未核实"),
 ("E6","实际时刻证据","实收采集","独立采集人(具体人未核实/待指派,非发送人自证)","采集实际发送时刻(日期+时分秒+时区)+来源指针,无时区/格式不全判缺(实际渠道工具未核实)","research/helper/2236_任务/evidence/e6_time_actual/","发送后、2232核对判定前采集(采集时刻≠发送时刻);落盘记ISO时刻,具体时刻未核实"),
 ("E8","实收原文证据","实收采集","独立采集人(具体人未核实/待指派,非发送人自证)","采集落点处实收全文+来源指针,摘要/转述不替代,供与E7逐字比对(实际渠道工具未核实)","research/helper/2236_任务/evidence/e8_received_text/","发送后、2232核对判定前采集;落盘记ISO时刻,具体时刻未核实"),
]
E7_AVAILABLE=True  # 2232已取得原文基准,不在本表七位内,不计采集动作
executed={a[0]:False for a in ACTIONS}
def verdict(ex):
    return "ELIGIBLE_FOR_2232_CHECK_ONLY" if (all(ex.values()) and E7_AVAILABLE) else "宣告未生效"
checks=[]
def ck(n,c): checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
for slot,name,phase,who,cmd,land,when in ACTIONS:
    print(f"ACTION {slot} {name} phase={phase} 采集人={who} 命令={cmd} 落点={land} 时刻={when} executed={executed[slot]}")
print("E7原文基准 available=",E7_AVAILABLE,"(不计入七位动作)")
print("CURRENT",verdict(executed))
ck("slots_7_E1_E6_E8",[a[0] for a in ACTIONS]==["E1","E2","E3","E4","E5","E6","E8"])
ck("phase_split_pre3_post4",sum(a[2]=="预登记" for a in ACTIONS)==3 and sum(a[2]=="实收采集" for a in ACTIONS)==4)
ck("pairs_E1E2_E3E4_E5E6",all(ACTIONS[i][2]=="预登记" and ACTIONS[i+1][2]=="实收采集" for i in (0,2,4)))
ck("each_slot_4_fields",all(all(a[i].strip() for i in (3,4,5,6)) for a in ACTIONS))
ck("landings_unique_under_helper",len({a[5] for a in ACTIONS})==7 and all(a[5].startswith("research/helper/2236_任务/evidence/") for a in ACTIONS))
ck("unverified_marked",all("未核实" in a[3] and "未核实" in a[4] and "未核实" in a[6] for a in ACTIONS))
ck("pre_before_send_post_before_check",all("发送前" in a[6] for a in ACTIONS if a[2]=="预登记") and all("发送后" in a[6] and "核对判定前" in a[6] for a in ACTIONS if a[2]=="实收采集"))
ck("post_collectors_not_sender_selfcert",all("非发送人自证" in a[3] for a in ACTIONS if a[2]=="实收采集"))
ck("current_no_action_not_effective",verdict(executed)=="宣告未生效" and not any(executed.values()))
for k in executed:
    ex=dict.fromkeys(executed,True); ex[k]=False
    ck(f"missing_only_{k}_not_effective",verdict(ex)=="宣告未生效")
ck("all_executed_check_only_not_auto_effective",verdict(dict.fromkeys(executed,True))=="ELIGIBLE_FOR_2232_CHECK_ONLY")
p=sum(checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
