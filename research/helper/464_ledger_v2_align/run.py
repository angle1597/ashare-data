#!/usr/bin/env python3
"""464 记录器v2(459)与455单槽账字段对齐复核. 判别以442为准. 只读源模板,生成alignment.csv. paper only."""
import csv, os
HERE=os.path.dirname(os.path.abspath(__file__))
BASE=os.path.normpath(os.path.join(HERE,"..",".."))
SRC459=os.path.join(BASE,"helper-0717","459_ledger_v2")
SRC455=os.path.join(BASE,"helper-20261212-0707","455_cold_1slot_ledger")
def hdr(p):
    with open(p,newline="") as f: return next(csv.reader(f))
T459=hdr(os.path.join(SRC459,"trades_v2_template.csv"))
W459=hdr(os.path.join(SRC459,"weekly_v2_template.csv"))
J459=hdr(os.path.join(SRC459,"judge_snapshot_v2_template.csv"))
L455=hdr(os.path.join(SRC455,"ledger_template.csv"))

# 455 field -> (459 counterpart or '', relation, merge rule)
# relation: exact=同名同义 semantic=异名近义 conflict=同名/近义但口径冲突 ext=459无,合并须扩展列
MAP={
"ledger_id":("trade_id","conflict","H5键构成不同(book+signal_date+code vs 459 trade_id/signal_id=entry_date+code);导入加COLD62_前缀作trade_id,原值留raw_source"),
"book":("","ext","A/B双账无对应;扩展列book保留,禁止用arm冒充(arm只EXACT/A95)"),
"signal_date":("lu_date","conflict","H4冷门信号日≠涨停日;仅作legacy信号日扩展列,禁填lu_date"),
"code":("code","exact","同为sh/sz前缀canonical,直接合并"),
"name":("name","exact","直接合并,永不作键(459 R01)"),
"status":("status","conflict","H1枚举不交叠:filled/pending_entry/occupied_skip/dedup_skip/unfilled_lot vs candidate/selected/open/closed/skipped_busy/not_selected;按状态映射表转,原值入raw_status"),
"entry_date":("entry_date","conflict","H4/H6:455为信号+1且示例行留空(日期藏price_kind字符串),459为涨停+1且为合并键必填;空值禁猜,须回源核实后填"),
"entry_price":("entry_price","conflict","H6:455可为信号收盘代理价,459为真实开盘价;代理价只能入signal_close,entry_price留空"),
"price_kind":("","ext","459无此列;扩展列保留,是区分代理价的唯一依据,禁丢弃"),
"exit_date_plan":("planned_exit_date","semantic","异名同义(计划离场日);改名合并,但455为入场+10日、459为en+1,持有期不同须靠legacy_strategy区分"),
"exit_price":("exit_price","exact","同义(实际离场价,未到期留空);455示例全空,卖出假设额不得回填此列"),
"book_capital":("","ext","H3:459固定1万无此列;扩展列保留,B账100000禁与459净值混算"),
"slots_total":("","ext","H3:扩展列保留(1|8),459单仓顺序free=exit+1无槽概念"),
"slots_filled":("","ext","扩展列保留,占用率证据459无对应"),
"slot_capital":("","ext","H3:扩展列保留;B账12500>459校验上限notional<=10000,导入行须豁免该校验并标注"),
"hands":("shares","semantic","hands=shares/100可推导,不单独合并,校验shares%100==0"),
"shares":("shares","exact","同义整手股数,直接合并"),
"buy_notional":("notional","semantic","异名同义(买入成交额);改名合并,B账可>10000见slot_capital注"),
"buy_commission":("","ext","459成本为平档率无费用分项;扩展列保留,禁折入net_ret_05"),
"buy_transfer":("","ext","同buy_commission"),
"idle_cash":("","ext","459无闲置概念;扩展列保留,闲置≠成本禁并入成本率"),
"use_slot_pct":("","ext","扩展列保留;单位为百分数值(80.92)非459的小数口径,合并须标注单位"),
"idle_pct":("","ext","同use_slot_pct"),
"capital_exposure_pct":("","ext","扩展列保留,账本层敞口459无对应"),
"sell_notional":("","conflict","H9:455回算假设=buy_notional且exit_price为空时此列有值;导入须置空或标sell_assumed,禁推导exit_price/gross_ret"),
"sell_commission":("","ext","扩展列保留,假设卖出额下的费用禁入442净收益"),
"stamp_tax":("","ext","同sell_commission"),
"sell_transfer":("","ext","同sell_commission"),
"explicit_cost":("","ext","H2:显性费用元与459平档0.5%不同口径;扩展列保留,双口径并列不互换"),
"impact_reserve":("","ext","H2:冲击预留(k/ADV/f假设未核实)459无;扩展列保留,禁扣入net_ret_05"),
"total_cost":("","ext","H2:同explicit_cost"),
"total_per_slot_pct":("","ext","H2:分母为槽资金,459净收益分母为成交额;扩展列保留禁互换"),
"total_per_notional_pct":("","ext","H2:虽同为成交额分母但含最低佣金/冲击,≠459的0.5%平档;扩展列保留"),
"explicit_exempt_sens":("","ext","免五敏感性,扩展列保留,只列不入账"),
"stock_return_pct":("gross_ret","semantic","近义:个股涨幅,但455为百分数值、459为小数;合并除以100并由entry/exit价全精度重算校验"),
"nav_return_cash_pct":("","conflict","H2:槽净值收益(含闲置稀释)≠net_ret_05(成交额口径平档成本);禁填net_ret_*,扩展列保留"),
"nav_return_econ_pct":("","conflict","H2:同nav_return_cash_pct且另扣冲击;禁填net_ret_*"),
"cash_drag_pp":("","ext","拖累pp扩展列保留,459无对应"),
"fee_terms_verified":("","ext","扩展列保留(no=费率假设未核实),459无费率核实标记"),
"note":("skip_reason","semantic","近义备注;占用/去重/顺延原因入skip_reason,原文留raw_source,禁丢弃sell_assumed标注"),
}
# 459-only fields (no 455 counterpart): judge-critical gaps
ONLY459={
"arm":"455无臂概念,冷门行arm留空+legacy_strategy=COLD62,count_for_judge=0",
"signal_id":"455无;entry_date空时无法生成,禁以signal_date冒充",
"prev_close":"455无(信号收盘代理价禁填此列,459 C03);442开盘带校验无法由455行完成",
"open_ratio":"455无;无法校验[0.96,0.97]开盘带",
"rp60":"455无;无法校验rp60<=0.5",
"is_st_tminus1":"455无逐笔ST标记(424宇宙口径转述);PIT非ST无法逐笔复核",
"lu_def":"455无涨停定义;冷门行留空,禁填EXACT/A95定义",
"seed":"455无抽选种子;冷门无随机抽选,留空",
"n_candidates":"455无同日候选数;留空",
"selected":"455无此布尔;filled≠selected(无抽选环节),导入置0防误计",
"shared_signal":"455无两臂共享标记;留空/0",
"a95_only":"455无;置0",
"exact_only":"455无;置0",
"exit_date":"455只有计划日无实际离场日;实际日未核实前留空,禁以exit_date_plan冒充",
"exit_deferred_days":"455顺延只记note;无结构化天数,留空",
"net_ret_025":"455无平档成本净收益;禁由nav_return_*换算填充",
"net_ret_05":"442主判字段,455无;禁由total_per_*或nav_return_*填充",
"net_ret_1":"同net_ret_025",
"in_band":"455无开盘带标记;冷门行留空,禁由filled推导",
"raw_status":"455无;导入时写入455原status",
"raw_source":"455无;导入时写入455 ledger_id/来源",
"legacy_strategy":"455无;导入统一填COLD62",
"signal_close":"455代理价(price_kind=signal_close_proxy_pending_entry时entry_price)迁入此列",
"ledger_layer":"455无;按459规则COLD62强制event层",
"count_for_judge":"455无;冷门行恒0,A/B双行禁双计入满50",
"schema_version":"455无版本列;导入标v2+来源455,合并扩展须升v3",
}
STATUS_MAP={"filled":"open或closed(须看exit_price/实际离场日,455示例exit_price全空->open,禁默认closed)",
"pending_entry":"candidate(459映射;但455已算整手/闲置,候选豁免校验下保留扩展列)",
"occupied_skip":"skipped_busy(近义:槽占用跳过)",
"dedup_skip":"candidate+skip_reason=dedup_skip(459无去重枚举,禁映射not_selected)",
"unfilled_lot":"candidate+skip_reason=unfilled_lot(459 unfilled映射先例)"}
CONFLICTS_HARD=[
"H1 status枚举不交叠,filled的open/closed歧义直接决定count_for_judge",
"H2 成本/收益口径:459平档0.25/0.5/1%(442主判0.5%) vs 455显性费用(最低5元)+冲击预留+闲置稀释的槽净值,不可互换填充",
"H3 资本结构:459固定1万单仓notional<=10000校验 vs 455 B账10万八槽单槽12500,导入B行触发459校验失败",
"H4 时点语义:459涨停t-1->入场t->en+1卖 vs 455信号t->入场t+1->+10日卖,同名字段持有期不同",
"H5 身份/计数:455同信号A/B双行+无arm/ledger_layer/count_for_judge,直接并入会双计且可能污染442满50计数",
"H6 代理价:455 entry_price可为信号收盘代理且entry_date示例留空,459 entry_price须真实开盘、entry_date为合并键",
"H7 选择语义:459 selected/seed随机抽选+not_selected vs 455 occupied/dedup占用去重(优先级dedup>occupied),无对应枚举",
"H8 判别关键字段缺失:455无prev_close/open_ratio/rp60/is_st_tminus1/lu_def/seed/net_ret_05及周账/判别表,442判读无法由455账单独完成",
"H9 假设卖出额:sell_notional=buy_notional假设与exit_price留空并存,误用会虚构gross_ret/closed",
]
CONFLICTS_SOFT=[
"S1 单位:455 *_pct为百分数值(80.92),459收益为小数(0.0085量级),合并须换算并标注",
"S2 命名:exit_date_plan/planned_exit_date、buy_notional/notional、ledger_id/trade_id异名近义,改名须留映射表",
"S3 实际离场日缺失:455只有计划日,459 exit_date与planned_exit_date并存,顺延天数无法结构化对齐",
"S4 hands可由shares/100推导,冗余列不合并",
"S5 出处字段:455无schema_version/raw_status/raw_source,导入时补齐",
"S6 price_kind字符串内嵌日期(entry_open_2026-12-04)与entry_date留空并存,解析须回源核实禁猜",
"S7 note自由文本承载sell_assumed/顺延/去重原因,结构化程度低于459 skip_reason+raw_status",
]
def main():
    assert len(T459)==39 and len(W459)==13 and len(J459)==20, (len(T459),len(W459),len(J459))
    assert len(L455)==40, len(L455)
    assert set(MAP)==set(L455), (set(L455)^set(MAP))
    exact=sorted(set(T459)&set(L455))
    rel={}
    for f in L455: rel[MAP[f][1]]=rel.get(MAP[f][1],0)+1
    only459=sorted(set(T459)-{v[0] for v in MAP.values() if v[0]})
    assert set(only459)==set(ONLY459), (set(only459)^set(ONLY459))
    with open(os.path.join(HERE,"alignment.csv"),"w",newline="") as f:
        w=csv.writer(f); w.writerow(["field_455","field_459","relation","merge_rule"])
        for fld in L455: w.writerow([fld,MAP[fld][0],MAP[fld][1],MAP[fld][2]])
        for fld in only459: w.writerow(["",fld,"459_only",ONLY459[fld]])
    print(f"FIELD_COUNT trades_v2_459={len(T459)} weekly_v2_459={len(W459)} judge_v2_459={len(J459)} ledger_455={len(L455)}")
    print(f"EXACT_NAME_MATCH n={len(exact)} fields={','.join(exact)}")
    print(f"RELATION_455 exact={rel.get('exact',0)} semantic={rel.get('semantic',0)} conflict={rel.get('conflict',0)} ext_only_in_455={rel.get('ext',0)} total={sum(rel.values())}")
    print(f"ONLY_459 n={len(only459)} fields={','.join(only459)}")
    print(f"STATUS_MAP n={len(STATUS_MAP)} "+" | ".join(f"{k}->{v}" for k,v in STATUS_MAP.items()))
    print(f"CONFLICTS hard={len(CONFLICTS_HARD)} soft={len(CONFLICTS_SOFT)} total={len(CONFLICTS_HARD)+len(CONFLICTS_SOFT)}")
    for c in CONFLICTS_HARD: print("HARD "+c)
    for c in CONFLICTS_SOFT: print("SOFT "+c)
    print("JUDGE_442 maintain=net_mean_05>=+0.40%&weekly_t>=1.00 retire=net<=0|t<=0 count_basis=single_selected_closed_only cold62_count_for_judge=0")
    print("MERGE canonical=459_trades_v2_judge_ledger 455_import=legacy_strategy=COLD62,arm=blank,ledger_layer=event,count_for_judge=0 ext_cols_require_schema_v3 no_net_ret_fill_from_nav_or_total")
    print(f"ALL_TESTS PASS alignment_csv_rows=40+{len(only459)}={40+len(only459)} paper_only=1 no_orders=1 no_repo_push=1")
if __name__=="__main__": main()
