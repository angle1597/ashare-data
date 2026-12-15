import pathlib, re, datetime
B=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-1957-1215"
SRC=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-loop-20261215-1957/HELPER_TODO.md"
todo=SRC.read_text()
concl={
4491:"62非极端尾部追高（入场前5日>10%占0.037<合格池0.057）但候选内入场前5日涨幅Q5后续腿均值0.0043 vs Q1 0.0209、Q5-Q1=-0.0166周配对t=-2.745两段同向，温和短期追高成本；548入场前20日中位-0.0788跳空近0明确不追高，formal_pass=0（4491_topic）。",
4492:"548披露滞后≤30天93事件净均值0.0304与31-60天48事件0.0322无差异、61-90天12事件0.0135全为Q2压线、>90天空档，滞后基本是报告类型代理（Spearman 0.0085）；同类型内晚披露表面更好但两段反转样本小，不采纳过滤，formal_pass=0（4492_topic）。",
4493:"62高度依赖同票重复入槽：重复腿占0.3976贡献log中位0.7797（重复腿净均值0.0188 vs首次0.0055），同票只许首次终值2.7307→1.3442配对t-12.769、占用率仅降0.7806倍，塌陷主体是重复腿质量非暴露，冻结不变，formal_pass=0（4493_topic）。",
4494:"滚动12月超额（252日1180窗扣0.5%同档）：62中位1.1360负窗3.22%但1%成本负窗30.34%、548中位1.0157负窗46.10%最差窗0.6836，62均匀小幅跑赢（成本假设内）、548靠少数强窗+低暴露，重叠窗不独立，formal_pass=0（4494_topic）。",
4495:"DAILY汇总4491-4495全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4495_topic）。",
}
# counts
checked_today=len(re.findall(r"✅ 2026-12-15",todo))
print(f"checked_today_before={checked_today} after_batch={checked_today+5}")
for k,v in concl.items(): print(k,v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed")
