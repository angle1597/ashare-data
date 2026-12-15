import pathlib, re
todo=pathlib.Path("/tmp/HELPER_TODO.md").read_text()
concl={4506: 'isST缺口未关闭五门1/5继续HOLD（缺12-09至12-15共5日15957行、npz止12-08、与4501 unchanged、影子3只未核实），booked=0纸面0/30，formal_pass=0（4506_topic）。', 4507: '62扩槽不值得改冻结8槽（12槽终值2.6968比0.9876、16槽2.4702比0.9046，回撤变浅但占用率0.7984→0.7230→0.6495暴露摊薄），样本内敏感性不采纳，formal_pass=0（4507_topic）。', 4508: '548市场项非披露日历机械效应为主（机械10.19pp/残差36.84pp合计47.04pp，月份分层置换尾部2.88%），残差择时与簇集运气不可分，formal_pass=0（4508_topic）。', 4509: '62 alpha显著性断点恰在0.5%基线（t_alpha=1.96≈0.505%成本、alpha归零外推≈1.341%，滑点杀线纸面0腿不可判），formal_pass=0（4509_topic）。', 4510: 'DAILY汇总4506-4510全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4510_topic）。'}
checked=len(re.findall(r"✅ 2026-12-15",todo))
print(f"checked_today_before={checked} after_batch={checked+5}")
for k,v in concl.items(): print(k,v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
