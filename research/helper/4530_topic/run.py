import pathlib, re
todo = pathlib.Path(__file__).resolve().parents[1].joinpath("HELPER_TODO.md")
checked = len(re.findall(r"✅ 2026-12-15", todo.read_text())) if todo.exists() else -1
print(f"checked_today_in_todo_snapshot={checked} checked_after_batch={checked+5}")
concl = {4526: 'isST缺口未关闭（仍缺2026-12-09至12-15共5日15957行、今日0/3191）且npz仍止于2026-12-08，五门仅1/5、与4521 unchanged=True，继续HOLD不造数，纸面0/30，formal_pass=0（4526_topic）。', 4527: '548偶组量级只剩符号（最强两周合计88.14%剔除后residual_bench 0.00684→0.00114、均值比0.1660、置换尾部0.4762、剩5周符号仍正），奇组同法剔最强两周后0.01028→0.00698量级主体仍在，只观察不升级，formal_pass=0（4527_topic）。', 4528: '62左尾事前不可识别（机械特征族wise置换p=0.1422不显著、段1 alpha低是与删失标签重叠一半样本的同义反复，真事前段1→段2底4 AUC仅0.32~0.38且p≥0.27、段间alpha相关+0.011），样本内敏感性不采纳冻结8槽不变，formal_pass=0（4528_topic）。', 4529: '62的2025净总量大以胜率为主（Shapley分解胜率47.2%、负尾变浅27.1%、腿数15.5%、正腿幅度仅10.2%，净中位0.5008 vs其它年0.0909、胜率0.587 vs 0.502、典型正腿中位反更低），是多赢少输非正腿打得更大，只归因不改冻结，formal_pass=0（4529_topic）。', 4530: 'DAILY汇总4526-4529全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4530_topic）。'}
for k, v in concl.items():
    print(k, v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
