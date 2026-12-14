# 2720 fail-closed打分表二更与明日预检: 2705八项以2711-2714证据逐项更新 + 2700明日09:32出具条件C1-C6复核
# 只汇总不解除不出信号; 数据为2705/2700/2711/2712/2713/2714 report.md转录锚点, 不联网不改面板, trials=1零调参
items=[
 # (no, name, status_2705, status_2720, new_evidence_2711_2714, still_missing)
 (1,"amount/turnover延段全空","未清(部分进展)","未清(部分进展,本轮无新进展)","2711-2714均未补12-09/10/11历史三日、未做新浪与baostock逐值等价核对;2713仅用12-14快照amount做观察层界校验","历史三日补源;等价核对;落盘入面板"),
 (2,"历史逐日名称集不可得/公告枚举覆盖完整性未核实","未清","未清(部分进展+新增盲区)","2712:2026-01~09判别15条/事件11全命中生效日全等误报0、FN股日218->81;2714:候选+marked16+变体6词+窗前11月候选7四层样本内无漏检pending、仍仅002305;2711:终止上市/退市整理标题不含风险警示为结构性盲区","历史逐日名称集仍不可得;全局完备性/未测变体/退市整理词族漏检率未核实(2714明示不得宣称全局完备)"),
 (3,"名称ST前缀=isST语义仅本窗验证","未清","未清(风险已坐实,未清)","2711:sz002731退市整理简称萃华退不含ST、面板isST=0但仍风险警示板交易注定摘牌,isST=0不等于干净摘帽;2713:名称集140与重构集141交集140差集仅缺席sz002717未解释0/0,但明示等价仅本窗、退市整理类名称过滤可能漏检","退市整理/终止上市状态单列口径未立;非风险警示路径枚举未核实;全史等价未核实"),
 (4,"历史已知段重构对账未做(全量前必过门)","未清","未清(部分进展)","2712已做2026-01~09已知段逐月重构对账:stock_days=577095 transitions=152 修正规则hits=132/152 exact=132 false_events=6 FP=120 FN=81 err_rate=0.000348","残余漏检20次与误报6个逐条成因未核实;非全史逐日逐只差集PDF闭环;重构集未落盘known掩码未更新"),
 (5,"PDF字段抽取失败率未统计","未清","未清(部分进展)","2712:判别15条中4条预警标题eff=None被生效日门挡住(标题层精度11/15);2714:marked16中13例无起始日字段靠标题+现名互证、603398 name_after抽不出以现名互证","历史抽样抽取失败率仍未系统统计;人工兜底量未核实;无字段不等于无未来安排(2714明示)"),
 (6,"窗前公告生效残留只核候选2只","未清","未清(部分进展)","2714:窗前2026-11月候选7例生效日全<=11-30 pending=0 unknown=0 eff-ann 1-3天;同窗marked16逐条读PDF hidden_pending=0;待生效仍仅002305(12-15生效isST仍1)","11月marked33只计数未读PDF;10月及更早长滞后pending未扫未核实;2705所指14条是否与2714 marked16完全同集未核实"),
 (7,"baostock原通道恢复后交叉核对未做","未清","未清(本轮无新进展)","2711-2714均未做baostock原通道延段isST逐只交叉核对","原通道恢复后覆盖100%+重叠日逐值一致等验收门"),
 (8,"停牌无行股isST格处理口径未定","未清","未清(部分进展)","2711:sz002731长停牌53天基线陈旧为放大器非根因;2713:sz002717缺席快照解释重构差集、sz002305快照内零量双重覆盖;2712:06月FP=120为长停牌复牌已摘帽基线陈旧","无行不填与规则层缺行处理口径仍未裁定未写入正式管线(未核实)"),
]
conds=[
 ("C1","OHLCV止日>=mask日(2026-12-14)","PASS","2700:csv/npz止2026-12-14;2713快照2026-12-14主板3193行,无反证"),
 ("C2","mask日isST覆盖=100%(面板known掩码)","FAIL","2700:0/3191=0.0000;2713名称集140/重构集141仅观察层对账未落盘,不改面板覆盖"),
 ("C3","elig日(2026-12-15)isST盘前可核","FAIL","2714待生效四层样本内核过仍仅002305(12-15生效isST仍1),但全局完备性未核实、elig日全集盘前仍未得"),
 ("C4","amount/turnover止日>=mask日","FAIL","2700:面板有值止2026-12-08延段0;2713单日快照未落盘等价性未核实"),
 ("C5","整日门+漏斗打印已移植正式管线","FAIL(未核实)","2713仅观察名单本地副本试接(占位4->1沿用1->1),正式管线移植状态仍未核实"),
 ("C6","观察/正式名单分离标注在位","PASS","2700分离标注在位;2713统一标OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL且剔3只ST漏检"),
]
cleared=sum(1 for i in items if i[3].startswith("已清"))
partial=sum(1 for i in items if "部分进展" in i[3] or "风险已坐实" in i[3])
passed=sum(1 for c in conds if c[2]=="PASS")
print("2720 fail-closed scoreboard v2 + tomorrow 2026-12-15 09:32 precheck (summary only, no release, no signal)")
print(f"items_total={len(items)} cleared={cleared} partial_or_characterized={partial} uncleared={len(items)-cleared} trials=1")
for n,name,s0,s1,ev,miss in items:
    print(f"ITEM {n} | {name} | 2705={s0} | 2720={s1} | evidence={ev} | still_missing={miss}")
print(f"formal_signal_conditions={passed}/6 PASS formal_signal_issued=0 formal_pass=0 status=UNVERIFIED_NO_FORMAL_SIGNAL tomorrow_0932=HALT")
for cid,name,verdict,basis in conds:
    print(f"COND {cid} | {name} | {verdict} | {basis}")
print("observation_only: 2713 placeholder 4->1 retained=[sz001234] dropped_ST=[sh603378,sz002743,sz002816]; formal=[]")
assert len(items)==8 and cleared==0 and passed==2
print("assertions=3/3 PASS (items=8, cleared=0, conditions_pass=2/6)")
