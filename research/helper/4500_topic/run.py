import pathlib, re
B=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-2007-1215"
todo=(B/"HELPER_TODO.md").read_text()
concl={4496: 'isST缺口未关闭五门1/5继续HOLD（缺12-09至12-15共5日15957行、npz止12-08、影子3只未核实），booked=0纸面0/30，formal_pass=0（4496_topic）。', 4497: '62供给未结构性衰减（候选日占比两段0.8281→0.8250、槽位占用率0.7781→0.8197后段反升，可用候选/入场日4.4993→4.2489仅-5.6%），2026枯竭回升0.1927仍在历史区间，formal_pass=0（4497_topic）。', 4498: '548取舍运气决定点估计不决定方向（随机取一2000种子终值中位2.1012 p10 1.7472/p90 2.6264 min1.5234，基线1.9259仅居0.356分位；全取等权篮子2.3352、整手调整2.1709），formal_pass=0（4498_topic）。', 4499: '62深且久（最大回撤-0.2610、最长水下399日、水下占比0.873）、548浅但久（-0.0866、最长水下种子中位400日、暴露0.101），两者常态即水下，formal_pass=0（4499_topic）。', 4500: 'DAILY汇总4496-4500全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4500_topic）。'}
checked=len(re.findall(r"✅ 2026-12-15",todo))
print(f"checked_today_before={checked} after_batch={checked+5}")
for k,v in concl.items(): print(k,v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
