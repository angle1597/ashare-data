#!/usr/bin/env python3
"""4109 纸面跟踪周报模板 + 本周干跑一行。
口径: 4016日报/成本与滑点判据, 4023判据台账(18条,S/E/F/P), 4028逐腿滑点表(0/30), 4094候选数/门状态时序。
只记账不下单不造收益; 无交易周净收益=0为全现金记账, 非策略收益。
成本公式4016 vs 3079差0.000500未裁定(4023缺口9): 有平仓前须裁定, 模板并列登记两式, 本周0平仓不受影响。
"""
import csv, pathlib
HERE = pathlib.Path(__file__).resolve().parent

# 13列固定表头 (周报一行/周)
HEADER = ["周次","周区间","候选数(影子/正式)","门状态","正式信号数","本周进槽/平仓",
          "本周毛收益","扣0.5%后本周净收益","累计净收益_NAV","纸面腿数进度",
          "已平仓进度","判别进度(滑点/评估)","结论_缺口"]
assert len(HEADER) == 13

# 本周真实状态 (来源: 4094 output 2026-12-14/15; 4023/4028 0/30; 4023 0/80,NAV)
# 周定义: 周一2026-12-14起, 干跑时点2026-12-15盘前, 周未结束标PARTIAL
row = {
 "周次":"2026-W51_PARTIAL",
 "周区间":"2026-12-14..2026-12-15(干跑,周未结束)",
 "候选数(影子/正式)":"影子3(12-14:sh603380,sz001234,sz001368未核实;12-15无数据未核实)/正式0",
 "门状态":"isST缺失fail-closed(12-14 0/3191,12-15延续);爆发门未触发(3<=20,余量17)",
 "正式信号数":0,
 "本周进槽/平仓":"0/0",
 "本周毛收益":"0.000000(无交易全现金)",
 "扣0.5%后本周净收益":"0.000000(0平仓,成本扣减0)",
 "累计净收益_NAV":"NAV=1.000000 累计0.000000 现金槽8/8",
 "纸面腿数进度":"0/30(买0/10卖0/10)",
 "已平仓进度":"0/80",
 "判别进度(滑点/评估)":"滑点中位未核实 NOT_JUDGEABLE(S1未满);评估NOT_JUDGEABLE(E1未满80笔)",
 "结论_缺口":"正式信号0 fail-closed,纸面0/30不下单;缺口=isST未补齐+成本公式未裁定",
}
assert row["正式信号数"] == 0 and "0/30" in row["纸面腿数进度"]

# 模板文件: csv(表头+干跑行) + md(表头+干跑行+填法)
with open(HERE/"weekly_template.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=HEADER); w.writeheader(); w.writerow(row)
md = ["# 纸面跟踪周报模板(13列固定, 一行/周, 4109)","",
 "| "+" | ".join(HEADER)+" |","|"+"|".join(["---"]*13)+"|",
 "| "+" | ".join(str(row[h]) for h in HEADER)+" |","",
 "填法: 候选数分影子(未核实)/正式, 不合并; 门状态逐项写isST fail-closed与爆发门(>20不进槽,余量=20-候选数);",
 "净收益仅对已平仓按扣0.5%往返成本计(4016式 卖/买*(1-0.005)-1; 3079式 持有收益-0.005, 差0.000500未裁定见4023缺口9, 首笔平仓前须裁定并在此注明所用式);",
 "无交易周毛/净=0.000000并注全现金, 不得写成策略收益; 累计列写NAV与累计净收益双数;",
 "判别进度: 滑点S1>=30腿且买>=10卖>=10才判S2(中位>0.0015降级), 未满写未核实/NOT_JUDGEABLE; 评估E1满80平仓才判, 未满NOT_JUDGEABLE;",
 "影子候选不进槽不计腿不计净值不回填(4023 P2); 空仓周照记一行, 不跳周。","formal_pass=0"]
(HERE/"weekly_template.md").write_text("\n".join(md)+"\n",encoding="utf-8")

print("ITEM=4109 纸面跟踪周报模板+本周干跑一行")
print("SOURCES 4016日报/成本/滑点判据 4023台账18条 4028逐腿表0/30 4094候选数门状态(12-14 elig=2836影子3爆发余量17 isST 0/3191正式0;12-15无数据正式0)")
print(f"HEADER_N={len(HEADER)}")
print("HEADER="+"|".join(HEADER))
print("DRYRUN_ROW="+"|".join(str(row[h]) for h in HEADER))
print("WEEK=2026-W51_PARTIAL RANGE=2026-12-14..2026-12-15 FORMAL_SIGNALS=0 GATE=isST_fail_closed BURST=False margin=17")
print("CANDIDATES shadow_1214=3(sh603380,sz001234,sz001368未核实) shadow_1215=未核实 formal=0")
print("TRADES enter=0 close=0 gross=0.000000 net_after_0.5pct=0.000000 NAV=1.000000 cum_net=0.000000 cash_slots=8/8")
print("COST_FORMULA 4016=sell/buy*(1-0.005)-1 3079=hold_ret-0.005 diff=0.000500 UNRESOLVED(4023缺口9,本周0平仓不受影响)")
print("PROGRESS paper_legs=0/30 buy=0/10 sell=0/10 closed=0/80 slippage_median=未核实 slippage_verdict=NOT_JUDGEABLE eval_verdict=NOT_JUDGEABLE")
print("WROTE weekly_template.csv rows=1 weekly_template.md")
print("PARAM_CHANGES=0 NEW_TRIALS=0 orders=0 real_money=0")
print("formal_pass=0")
