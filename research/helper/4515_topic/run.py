import pathlib, re
todo=pathlib.Path(__file__).resolve().parents[1].joinpath("HELPER_TODO.md")
# 仓库内无此文件时用已打勾数占位说明
checked=len(re.findall(r"✅ 2026-12-15", todo.read_text())) if todo.exists() else -1
print(f"checked_today_in_todo_snapshot={checked}")
concl={4511: 'isST缺口未关闭五门1/5继续HOLD（缺12-09至12-15共5日15957行、npz止12-08、与4506 unchanged、影子3只未核实），booked=0纸面0/30，formal_pass=0（4511_topic）。', 4512: '扩槽把t_alpha=1.96成本断点0.505%右移至12槽0.638%/16槽0.632%，源于残差波动压缩与beta下降的暴露摊薄非alpha变强（终值2.7307→2.6968/2.4702仍降），不采纳冻结8槽，formal_pass=0（4512_topic）。', 4513: '548残差两半同向为正（奇半残差市场项49.19pp尾部2.87%、偶半33.19pp尾部11.92%），但暴露周重叠25周非独立、偶半尾部不极端，只观察不升级，formal_pass=0（4513_topic）。', 4514: '62 alpha断点由2025单年主导（2025 t=2.34断点0.761%份额约42.6%，剔2025 t降至1.16断点约0.109%，两段断点0.060%/0.275%均低于0.5%基线），显著性非跨年稳健，formal_pass=0（4514_topic）。', 4515: 'DAILY汇总4511-4515全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4515_topic）。'}
for k,v in concl.items(): print(k,v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
