#!/usr/bin/env python3
"""861 冷门/W4纸面首周判别台账预检:92/99判别计数口径 vs 记录器字段对齐核查。
只核查不改规则,不伪造纸面数据。清单内嵌,证据源:
92/99原文(HELPER_TODO 147/154行)、846_item(21列tracking)、63 cold_2026-12-09.json、
120 W4记录器(TODO原文,json文件未拉到=未核实)、763_w4_paper_log(20列paper_log.csv表头)、
287两模板(候选52+每日21)、340 paper/README 31字段、812_cold_template21(21列)。
status: covered=字段齐可直算 / partial=字段在但口径未写死或需拼接 / gap=无字段或判别定义缺失。
"""
# (编号, 判别所需计数/口径, 记录器证据字段, status)
CHECK_92 = [
 ("92-1","只记2026-12-14起新信号(起始过滤)","763 signal_date可过滤;无起始守卫/冻结标记列","partial"),
 ("92-2","信号定义:T-1涨停且此前未涨停","763 signal_pct+lu_t_1+lu_t_2;但763口径t-1,t-2双未涨停严于120的T-2未涨停,92原文未写明取哪版","partial"),
 ("92-3","rp60<=0.5","763 rp60列","covered"),
 ("92-4","开盘带[0.96,0.97]落带判定","763 entry_open/entry_open_chg_pct/in_band_3_4pct;120称9:26竞价价判带,763用日线开盘代理,actual_buy_price=未核实","partial"),
 ("92-5","满50笔计数(笔=落带成交且已完成?)","763 status=completed_sim可数;92未定义笔是信号/落带/成交/完成,未完成与顺延是否计入未写","partial"),
 ("92-6","扣0.5%净收益逐笔","763 net_ret_pct_cost0p5+gross_ret_pct","covered"),
 ("92-7","净均值<0.005退役 / >=0.01维持(均值可算)","由92-6逐笔直算","covered"),
 ("92-8","周t>2(周分组键+周聚合+t公式)","signal/entry/sell三日期都在可分组;但按哪日归周、周内均值还是求和、t对0还是对基准,92未预注册","partial"),
 ("92-9","中间区[0.005,0.01)及>=0.01但t<=2的处置","92原文无此格处置","gap"),
 ("92-10","期间禁调参(参数版本留痕)","763日志无参数版本/哈希列(437有指纹但非92台账列)","gap"),
 ("92-11","禁延迟追价(入场时点证据)","entry_date=信号次日可核;无9:25/9:26竞价快照时间戳列,120的竞价价未核实","partial"),
 ("92-12","同日多只落带如何计数(全记/单票)","763全记逐只;92未定单票选择或全记等权,763报告亦注未定","gap"),
 ("92-13","卖出顺延(跌停/停牌)实际卖出日","763仅sell_date一列+status,无计划/实际双列","partial"),
]
CHECK_99 = [
 ("99-1","12-14起纸面3个月(起止日)","812模板12-14首记;846记录器START=2026-12-15且拒绝更早行,与99的12-14差1日;3个月到期日(自然月/交易日)未写","partial"),
 ("99-2","逐日候选数","812 formal_candidates清单/287 candidates_n/63 funnel.pool;846仅逐只行、零入选日无行须靠日志注明","covered"),
 ("99-3","逐日门状态","812 signal/entry/and_gate_open三列;287 gate_entry;846 gate_open单列且来源未核实","covered"),
 ("99-4","扣0.5%净收益逐日/累计<=0判别","812 formal_nav_0.5pct逐日NAV(未平仓预扣全额成本);累计指NAV-1还是逐笔净和,99未写","partial"),
 ("99-5","候选枯竭日定义","99未定义:零候选?候选<空槽?门关日算不算?287 zero_candidate_yn/812空清单只能算零候选一种","gap"),
 ("99-6","枯竭占比分母(3个月交易日/缺数据日)","812无候选/双关日照常记行可作分母;缺数据日计入与否未写","partial"),
 ("99-7","成交/买入数与可买性","812 formal_buys;287 buyable_yn+unbuyable_reason;846 buyable+reason","covered"),
 ("99-8","持有10日退出与顺延实际日","812 exits_due_today+notes自由文本actual_exit;287 actual_exit_date/price双列;846 exit=T+2描述列非62持10日口径,单独用846不够","partial"),
 ("99-9","62规则全冻结留痕(版本/哈希)","812冻结哈希在报告不在逐行;340 strategy_version逐日;846无版本列","partial"),
 ("99-10","禁叠过滤(被过滤留痕)","287 exclude_reason+漏斗;63 earnings_excluded;812无逐只排除列","partial"),
 ("99-11","期满未平仓估值","812逐日标记NAV含未平仓;63 equity未扣未平仓成本与812预扣口径不一致","partial"),
 ("99-12","12-14前存量仓(首批2只卖12-23)是否计入累计","99未写;63 prior_positions单列、812起始NAV=1.0","gap"),
]
def tally(name, rows):
    from collections import Counter
    c = Counter(r[3] for r in rows); n = len(rows)
    print(f"{name} items={n} covered={c['covered']} partial={c['partial']} gap={c['gap']} "
          f"covered_rate={c['covered']/n:.4f} covered_or_partial_rate={(c['covered']+c['partial'])/n:.4f}")
    for r in rows:
        print(f"{r[0]} status={r[3]} need={r[1]} evidence={r[2]}")
    return c, n
def main():
    print("item=861_paper_ledger_precheck date=2026-12-12 paper_start_92_99=2026-12-14 formal_paper_rows=0")
    print("sources=HELPER_TODO:92,99,63,120,846; 846_item/tracking21col; 763_w4_paper_log/20col; 287(52+21); 340_paper_README31; 812_template21; 63_cold_2026-12-09.json; 120_w4_json=未核实(404未拉到)")
    c1,n1 = tally("check92", CHECK_92)
    c2,n2 = tally("check99", CHECK_99)
    n=n1+n2; cov=c1['covered']+c2['covered']; par=c1['partial']+c2['partial']; gap=c1['gap']+c2['gap']
    print(f"total items={n} covered={cov} partial={par} gap={gap} covered_rate={cov/n:.4f} covered_or_partial_rate={(cov+par)/n:.4f}")
    print("key_conflicts=846_START_2026-12-15_vs_99_2026-12-14; 763_lu_t1t2_stricter_than_120; 846_exit_T+2_vs_62_hold10; 63_equity_no_open_cost_vs_812_prededuct")
    print("verdict=NOT_READY_AS_IS_字段大体在但5项gap+多项口径未预注册,首记前须写死(本项只核查不改规则)")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
