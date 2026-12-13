# -*- coding: utf-8 -*-
"""1790 62单票真实滑点纸面实测就绪核对：记录器字段/判死线1665复核清单。
只做就绪核对，不判定、不报过线。数字为上游已交付结论的嵌入快照（1665/1672/1681/1773
及冻结链1733-1768的TODO勾选结论），脚本校验其内部一致性与清单计数，不拉外部数据。
"""
FIELDS = ("trade_id,leg_id,strategy_id,signal_date,leg_date,side,code,signal_price,"
          "auction_price,auction_source,first_min_price,first_min_source,close_price,"
          "price_source,dev_auction_signal_pct,dev_close_first_pct,slippage_pct,"
          "valid_flag,missing_reason,notes").split(",")
# 清单: (编号, 状态, 事项, 证据)
CHECKLIST = [
 ("R1","READY","1665预注册20字段表固定","1665_task checks67/67"),
 ("R2","READY","主判滑点公式买=(first_min-auction)/auction*100卖反号,有利记负","1665/1672"),
 ("R3","READY","判死线中位>0.15%严格大于才降级,=0.15%不降级","1665"),
 ("R4","READY","判定门槛有效腿>=30且买>=10且卖>=10且缺失率<=30%,此前只记录","1665/1672"),
 ("R5","READY","1672记录器骨架模板/append校验/汇总,MOCK2腿dry-run后删","1672 checks24/24"),
 ("R6","READY","1681四错位映射修复4->0(close完全消除,余3残余明标)","1681 checks23/23"),
 ("P1","PENDING","1681修复稿12-14开盘前冻结+1668执行单v3/附注同步","1681待冻结,执行人未核实"),
 ("P2","PENDING","冻结链九项A/B待裁定全待勾选(signal_price一系分歧)","1733/1743/1748/1753-1768"),
 ("P3","PENDING","1681填表纪律(price_source二选一/first_min_source时间戳/notes标签)强制校验","1672报告所列校验未含,未核实是否另有"),
 ("U1","UNVERIFIED","竞价价09:25源可达性(仅12-11非09:25测试快照)","1663/1665/1668"),
 ("U2","UNVERIFIED","首分钟价源与抽取脚本(无数据无脚本)","1663/1665/1681"),
 ("U3","UNVERIFIED","官方preclose字段与除权日差异","1663/1681"),
 ("U4","UNVERIFIED","真实记录文件路径与每日填写人","1672/1681"),
 ("U5","UNVERIFIED","62收盘窗口真实滑点/全仓冲击(晨间代理不测,单向证伪门)","1665/1681"),
]
# 1773 62单票1万精确复跑(引用,非本项跑): 额外单边滑点->终值中位
SLIP = {0.1: 2.4260, 0.3: 1.6144, 0.5: 1.1532}
P10P90 = (1.1156, 4.3814); DD = -39.22; SEG = (1.4068, 1.8167)
YEARLY = [0.9801,1.0427,1.2578,1.2364,1.3351,0.9780]
FLAT = (2.9899, 2.3442, 1.4380)  # 成本0.25/0.5/1% flat终值中位(1773锚点)
checks = []
def ck(name, cond): checks.append((name, bool(cond)))
ck("fields_20_unique", len(FIELDS)==20 and len(set(FIELDS))==20)
ck("kill_line_is_midpoint_0.1_0.2", abs((0.1+0.2)/2 - 0.15) < 1e-12)
ck("thresholds_30_10_10", 30>=10+10)
from collections import Counter
c = Counter(s for _,s,_,_ in CHECKLIST)
ck("checklist_total_14", len(CHECKLIST)==14)
ck("ready6_pending3_unverified5", (c["READY"],c["PENDING"],c["UNVERIFIED"])==(6,3,5))
ck("checklist_ids_unique", len({i for i,_,_,_ in CHECKLIST})==14)
ck("1773_slip_monotonic_down", SLIP[0.1]>SLIP[0.3]>SLIP[0.5])
ck("1773_0.3pct_below2", SLIP[0.3] < 2)
ck("1773_0.5pct_above1_1wan", SLIP[0.5] > 1)
ck("p10_lt_median_lt_p90", P10P90[0] < SLIP[0.1] < P10P90[1])
ck("flat_cost_monotonic_down", FLAT[0]>FLAT[1]>FLAT[2])
ck("yearly_6_values", len(YEARLY)==6)
ck("mock_median_0.15_no_verdict", abs((0.2+0.1)/2-0.15)<1e-12)  # 1672 MOCK构造值,不判定
for i,s,item,ev in CHECKLIST:
    print(f"{i} [{s}] {item} | 证据:{ev}")
print(f"COUNTS ready={c['READY']} pending={c['PENDING']} unverified={c['UNVERIFIED']} total={len(CHECKLIST)}")
print(f"KILL_LINE median>0.15% (midpoint of 0.1% pass / 0.2% fail evidence band, 1665)")
print(f"1773_62_1wan slip0.1/0.3/0.5 terminal={SLIP[0.1]}/{SLIP[0.3]}/{SLIP[0.5]} p10p90={P10P90} dd={DD}% seg={SEG}")
print(f"FLAT_COST 0.25/0.5/1% = {FLAT} (1773引用)")
for n,ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
print(f"SUMMARY checks={len(checks)} pass={sum(ok for _,ok in checks)} fail={sum(not ok for _,ok in checks)}")
print("VERDICT readiness=PARTIAL record_with_missing_discipline_only not_ready_to_claim not_judged sample_legs=0")
