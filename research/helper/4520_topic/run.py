import pathlib, re
todo = pathlib.Path(__file__).resolve().parents[1].joinpath("HELPER_TODO.md")
checked = len(re.findall(r"✅ 2026-12-15", todo.read_text())) if todo.exists() else -1
print(f"checked_today_in_todo_snapshot={checked} checked_after_batch={checked+5}")
concl = {
4516: 'isST缺口未关闭五门1/5继续HOLD（缺12-09至12-15共5日15957行、npz止12-08、与4511 unchanged、影子3只未核实），booked=0纸面0/30，formal_pass=0（4516_topic）。',
4517: '548独有周残差两半同向为正且单周量级高于重叠周（奇独有17周residual_bench=+0.01028尾部4.76%、偶独有7周+0.00684尾部24.20%、重叠25周+0.00493），同向不只靠重叠但偶独有仅7周不可靠、偶半残差总量72.00%仍在重叠周，只观察不升级，formal_pass=0（4517_topic）。',
4518: '62逐种子断点中位8槽0.455%/12槽0.571%/16槽0.623%（p90约0.73%基本不动），右移多数种子一致非全一致（配对12槽>8槽0.667、16槽0.833）且靠左尾消失与分布压缩，样本内敏感性不采纳冻结8槽，formal_pass=0（4518_topic）。',
4519: '62的2025显著以alpha大为主（年化0.3506为其它五年中位0.1016的3.450倍、对数分解占85.7%，换alpha为其它年中位t由2.34塌到0.68）、残差波动偏小为辅（占14.3%），只归因不改冻结，formal_pass=0（4519_topic）。',
4520: 'DAILY汇总4516-4520全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4520_topic）。',
}
for k, v in concl.items():
    print(k, v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
