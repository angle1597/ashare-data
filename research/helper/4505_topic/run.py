import pathlib, re
B=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-2017-1215"
todo=(B/"HELPER_TODO.md").read_text()
concl={4501: 'isST缺口未关闭五门1/5继续HOLD（缺12-09至12-15共5日15957行、npz止12-08、与4496 unchanged、影子3只未核实），booked=0纸面0/30，formal_pass=0（4501_topic）。', 4502: '62供给浪费在数量不在质量（错过占可行动候选76.98%、每入槽错过3.34条、错过腿均值0.0134 vs入槽0.0109），但同日配对入槽-错过差≈0（周t-0.136），八槽成本是容量上限非选票质量损失，formal_pass=0（4502_topic）。', 4503: '548超额收益第5日已兑现至第10日的0.982（差值均值0.0140→0.0142）超额口径持5日基本平台，但绝对峰值在第7日且两段时点相反，不据此改持有期，formal_pass=0（4503_topic）。', 4504: '62/548均非纯市场暴露但市场成分不可忽略（62 beta0.706/corr0.640/alpha年化0.144 t=1.97、1%成本alpha t降至0.79；548仅暴露周beta0.817、市场项占暴露周均值47.0%），formal_pass=0（4504_topic）。', 4505: 'DAILY汇总4501-4505全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4505_topic）。'}
checked=len(re.findall(r"✅ 2026-12-15",todo))
print(f"checked_today_before={checked} after_batch={checked+5}")
for k,v in concl.items(): print(k,v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
