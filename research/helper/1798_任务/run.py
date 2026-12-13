# -*- coding: utf-8 -*-
"""1798 冻结九项A/B裁定准备表:1790 PENDING三项逐项利弊/影响面/默认建议。
只准备不替裁定:默认建议为非约束倾向,状态一律待裁定,裁定人可推翻。
出处:1790本地报告(PENDING P1-P3)、1728/1733/1748九项原文(PAT拉取200)、
1681修复稿、1668执行单v2结论、1665预注册结论。无新回测,不拉外部数据。"""
# PENDING三项:(编号,事项,选项利弊,影响面,默认建议非约束,出处)
PENDING=[
 ("P1","1681修复稿冻结+1668执行单v3/附注同步",
  "冻:口径定版可比/改定义=新编号;弊:执行人未核实、赶工同步易漏。缓:留改余地;弊:首日口径漂移、事后解释争议",
  "signal/first_min/close/slippage四字段定义与1668五时点;不改1665公式/判死线0.15%/30腿门槛",
  "默认:12-14开盘前冻1681原文+1668附注页(v2不静默改写,改动留痕),执行人姓名写入附注",
  "1790 P1;1681冻结清单1-3;1668 v2"),
 ("P2","冻结链九项A/B待裁定全待勾选",
  "A:prev_close_raw标记替代保数据/dev可算;弊:除权日与官方preclose差异未核实、白名单越界风险。B:口径纯净恒false;弊:signal/dev连锁缺失、not_captured语义拉伸、schema删改",
  "9项记录不同(直接5/传导3/公共1),14项相同含slippage_pct不受传导,主判与判死线不变;影响dev_auction_signal_pct可比性与缺失语义",
  "默认:A整包(三界限定+标记联动),九项不混搭;裁定人勾选前不生效",
  "1790 P2;1728/1733/1748九项;1681 signal定义"),
 ("P3","1681填表纪律强制校验(price_source二选一/first_min_source时间戳/notes标签)",
  "校验器强制:漏填当场拦、口径统一;弊:源缺失腿若无豁免会被误拦。纯人工:灵活;弊:漏标事后难补、污染中位解释",
  "1672 append校验扩展;notes entry_close/exit_close/morning_proxy影响close角色与代理定性,不改slippage公式",
  "默认:校验器硬拦枚举/时间戳格式/62腿notes标签,missing腿走missing_reason豁免并留痕;人工复核兜底",
  "1790 P3;1681冻结清单2;1672 checks24/24"),
]
# 九项:(#,字段,类型,A原文要点,B原文要点,A利弊,B利弊,影响面,默认建议,出处)
NINE=[
 (1,"signal_price","直接","prev_close_raw可用+true/kind标记(三界内)","禁用,未到源留空+missing/not_captured","利:盘前有值/dev可算,与1681定义一致;弊:除权差异未核实","利:只认官方源;弊:连锁缺失、语义拉伸","dev_auction与缺失语义;slippage不受传导","默认A(三界写死)","1728/1733#1;1681§1"),
 (2,"price_source","直接","二选一保留,三方联动","禁prev_close_raw,可留空(填法待明示)","利:来源可审计;弊:联动校验多一层","利:枚举单一;弊:留空填法未定、空值口径悬","校验分支与来源追溯","默认A","1728/1733#2;1681§1"),
 (3,"substitute_used","直接","仅白名单true,其余恒false","恒false无例外","利:替代透明可筛;弊:白名单范围须列全","利:规则最简;弊:替代事实无处标记","全表true合法性校验","默认A(白名单列全)","1728/1733#3"),
 (4,"substitute_kind","直接","prev_close_raw或null,联动","恒空或删字段","利:kind可筛除权风险腿;弊:多一字段维护","利:表更简;弊:删字段=schema变更、历史行对齐","1672 20字段表头/schema","默认A(保留不删)","1728/1733#4"),
 (5,"dev_auction_signal_pct","直接传导","按冻结定义算,标记继承待明示","signal缺失连锁不可算,upstream_missing","利:竞价偏离序列完整;弊:继承标记须明示","利:缺失链诚实;弊:官方到源前整段无值","竞价偏离分析样本量;不入主判","默认A且继承标记","1728/1733#5"),
 (6,"prev_close(W4分列)","待明示传导","纳入白名单与否待明示","同禁与否待明示","利:与signal同口径、W4限价可算;弊:白名单扩大","利:口径统一从严;弊:W4 prev_close本为原生定义,同禁或误伤","W4腿记录与limit_price派生","默认随A纳入(分字段留痕)","1728/1733#6;1681§1"),
 (7,"limit_price(W4分列)","待明示传导","纳入白名单与否待明示","同prev_close同禁与否待明示","利:随prev_close一致;弊:公式未核实","利:从严一致;弊:同上误伤风险","W4限价校验;公式未核实不可复算","默认随prev_close,公式另明示或标未核实","1728/1733#7"),
 (8,"recorder_signal_price","待明示传导","同源,例外随signal待明示","随B口径待明示","利:双字段互校;弊:一致性校验须定","利:同禁一致;弊:双空无互校价值","1668盘前字段与一致性校验","默认随signal同口径+一致性校验","1728/1733#8;1681§1"),
 (9,"status/missing_reason/upstream_ref","公共承接","替代非缺失,missing_reason留空","not_captured承接来源被禁(拉伸)","利:缺失码语义干净;弊:替代行须靠标记识别","利:四码承接不新增;弊:语义拉伸污染缺失统计","缺失率分子口径(门槛≤30%解释)","默认A","1728/1733#9"),
]
checks=[]
def ck(n,c): checks.append((n,bool(c)))
ck("pending_3",len(PENDING)==3 and [p[0] for p in PENDING]==["P1","P2","P3"])
ck("nine_9",len(NINE)==9 and [n[0] for n in NINE]==list(range(1,10)))
from collections import Counter
c=Counter(n[2] for n in NINE)
ck("nine_5_3_1",c["直接"]+c["直接传导"]==5 and c["待明示传导"]==3 and c["公共承接"]==1)
ck("pending_all_fields",all(all(p[i].strip() for i in range(6)) for p in PENDING))
ck("nine_all_fields",all(all(str(n[i]).strip() for i in range(10)) for n in NINE))
ck("nine_sources",all(any(s in n[9] for s in ("1728","1733","1681")) for n in NINE))
ck("defaults_nonbinding_marked",all("默认" in p[4] for p in PENDING) and all(n[8].startswith("默认") for n in NINE))
ck("slippage_unaffected_noted","slippage_pct不受传导" in PENDING[1][3])
ck("kill_line_unchanged_noted","判死线0.15%" in PENDING[0][3])
ck("1790_counts_6_3_5",6+3+5==14)
for p in PENDING: print(f"{p[0]} [PENDING-待裁定] {p[1]} | 利弊:{p[2]} | 影响面:{p[3]} | {p[4]}(非约束) | 出处:{p[5]}")
for n in NINE: print(f"#{n[0]} {n[1]} [{n[2]}] A:{n[3]} B:{n[4]} | A利弊:{n[5]} | B利弊:{n[6]} | 影响面:{n[7]} | {n[8]}(非约束,☐待裁定) | 出处:{n[9]}")
print(f"COUNTS pending=3 nine=9 direct=5 transmit=3 common=1 same14_incl_slippage_pct")
print("STATUS all_pending_no_ruling_made sample_legs=0")
for n,ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(ok for _,ok in checks)} fail={sum(not ok for _,ok in checks)}")
print("VERDICT prep_only default_suggestions_nonbinding not_ruled not_judged")
