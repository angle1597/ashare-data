#!/usr/bin/env python3
"""1713 missing_reason承接字段补齐设计完整性校验（只记录待冻结，不判定就绪）"""
# gap: (1708缺口, 承接字段, 类型, 取值域, 缺失标注, 1703四码映射, 1681同步改法)
GAPS = [
 (1,"script_not_ready无字段","script_ready_at+missing_reason","timestamp|null / enum","脚本未盘前就绪记missing_first_min+script_not_ready，数据未到记not_captured，两者不塌缩","script_not_ready(主);not_captured(对照区分)","1681残余文字改为字段：first_min行增script_ready_at，first_min_source为空时必填missing_reason"),
 (2,"upstream_missing无字段(slippage_pct)","slippage_status+missing_reason+upstream_ref","enum / enum / ref|null","竞价或首分钟任一缺失：slippage_pct留空、slippage_status=missing、missing_reason=upstream_missing、upstream_ref引缺失腿","upstream_missing(主)","1681 slippage_pct定义后增状态三字段；print_slippage_pct不得填入(沿1681)"),
 (3,"missing_reason/substitute_used无承接","missing_reason+substitute_used+status","enum[] / bool / enum","status=missing|missing_first_min时missing_reason必填非空；正常时missing_reason留空；substitute_used恒false","四码全承接:not_captured/route_unverified/script_not_ready/upstream_missing","1681每腿行增三公共字段(或确认1672的20字段已含，未核实则冻结时二选一留痕)，散文纪律改为布尔留痕"),
 (4,"price_source=prev_close_raw替代源无码","substitute_used+substitute_kind+price_source","bool / enum|null / enum","已用替代源非缺失：status不记missing，substitute_used=true、substitute_kind=prev_close_raw、price_source=prev_close_raw；官方到源后=false/official_preclose","无新码：route_unverified不套用(只表未验证)；与1703恒false通则冲突待冻结对齐","1681 signal_price行：price_source二选一保留，增substitute_kind与之联动校验"),
 (5,"close_price缺失记法未给","close_status+missing_reason","enum / enum","close_price留空、close_status=missing、missing_reason=not_captured(源未到)或upstream_missing(引上游)；空不填0，notes标签仍必填","not_captured(主);upstream_missing(传导时)","1681 close_price逐腿行增close_status；side+strategy_id+notes entry_close/exit_close不变"),
 (6,"notes标签属口径标注无码(正常)","(无新增字段)notes","enum标签","不记missing、不填missing_reason；entry_close/exit_close/morning_proxy必填校验缺失才记not_captured于notes本身","四码不覆盖(正常无码，不新增码)","1681 notes纪律不变，仅冻结校验清单增必填检查"),
 (7,"dev_close_first_pct上游缺失记法","dev_close_first_status+missing_reason+upstream_ref","enum / enum / ref|null","close或first_min任一缺失：dev_close_first_pct留空、status=missing、missing_reason=upstream_missing、upstream_ref指明缺哪腿；只记录不判死沿1665","upstream_missing(主)","1681 dev_close_first_pct旁增状态三字段，定义/不判死口径不改"),
]
CODES = ["not_captured","route_unverified","script_not_ready","upstream_missing"]
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name}")
ck("7条缺口全覆盖(编号1-7)", [g[0] for g in GAPS]==list(range(1,8)))
ck("每条含字段名/类型/取值域/缺失标注/1703映射/1681同步", all(all(str(x).strip() for x in g[1:]) for g in GAPS))
mapped=" ".join(g[5] for g in GAPS)
ck("1703四码全映射", all(c in mapped for c in CODES))
ck("缺口3承接四码", all(c in GAPS[2][5] for c in CODES))
ck("缺口1区分script_not_ready与not_captured", "script_not_ready" in GAPS[0][4] and "not_captured" in GAPS[0][4])
ck("缺口2/7 upstream_missing且数值留空", all("upstream_missing" in GAPS[i][4] and "留空" in GAPS[i][4] for i in (1,6)))
ck("缺口4替代源不误记missing且不套route_unverified", "不记missing" in GAPS[3][4] and "不套用" in GAPS[3][5])
ck("缺口5 close_price空不填0", "不填0" in GAPS[4][4])
ck("缺口6正常无码不新增字段/码", "无新增" in GAPS[5][2] and "不新增码" in GAPS[5][5])
ck("substitute_used恒false与缺口4冲突已明标待冻结", "恒false" in GAPS[2][4] and "冲突待冻结" in GAPS[3][5])
for g in GAPS: print(f"gap{g[0]} field={g[2]} type={g[3]} codes={g[5]}")
print(f"checks {sum(v for _,v in checks)}/{len(checks)} {'PASS' if all(v for _,v in checks) else 'FAIL'}")
print("note: 设计只记录待12-14前冻结，不判定就绪；1672的20字段是否已含公共三字段未核实")
