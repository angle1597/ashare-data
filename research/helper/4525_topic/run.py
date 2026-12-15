import pathlib, re
todo = pathlib.Path(__file__).resolve().parents[1].joinpath("HELPER_TODO.md")
checked = len(re.findall(r"✅ 2026-12-15", todo.read_text())) if todo.exists() else -1
print(f"checked_today_in_todo_snapshot={checked} checked_after_batch={checked+5}")
concl = {
4521: 'isST缺口未关闭（仍缺2026-12-09至12-15共5日15957行、今日0/3191）且npz仍止于2026-12-08，五门仅1/5、与4516 unchanged=True，继续HOLD不造数，纸面0/30，formal_pass=0（4521_topic）。',
4522: '548偶独有7周逐一剔除后residual_bench 7/7为正（+0.414~+1.176%/周）、奇独有17周17/17为正，独有周同向符号不靠单周；但偶组量级集中（最强两周份额合计88.14%）且置换尾部LOO后12.43%~35.99%从未低于10%，证据仍弱，只观察不升级，formal_pass=0（4522_topic）。',
4523: '62左尾是选票运气非结构——删失4种子alpha约为顶四分位一半（扣0.5% 0.0966 vs 0.1944、t 1.24 vs 2.42、终值2.0592 vs 3.6533）而SE几乎相等（0.0776 vs 0.0773）、残差波动/beta/腿数/占用无系统差，同4种子扩到12/16槽断点中位恢复0.630%/0.636%，无事前可识别信号，样本内敏感性不采纳、冻结8槽不变，formal_pass=0（4523_topic）。',
4524: '62的2025大alpha绝对量靠少数腿但集中度不异常——184腿top5占净log贡献0.505、剔top5后2025 alpha年化0.3506→0.1036、t 2.34→0.74，重复入选票贡献占净0.342；但top5占正比0.276与其它年0.253–0.299无异，属62固有肥尾依赖，2025特殊在净贡献总量大（0.5008 vs 其它年≤0.1711），只归因不改冻结，formal_pass=0（4524_topic）。',
4525: 'DAILY汇总4521-4524全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4525_topic）。',
}
for k, v in concl.items():
    print(k, v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
