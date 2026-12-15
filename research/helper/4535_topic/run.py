import pathlib, re
todo = pathlib.Path(__file__).resolve().parents[1].joinpath("HELPER_TODO.md")
checked = len(re.findall(r"✅ 2026-12-15", todo.read_text())) if todo.exists() else -1
print(f"checked_today_in_todo_snapshot={checked} checked_after_batch={checked+5}")
concl = {4531: 'isST缺口未关闭（仍缺2026-12-09至12-15共5日15957行、今日0/3191）且npz仍止于2026-12-08，五门仅1/5、与4526 unchanged=True，继续HOLD不造数，纸面0/30，formal_pass=0（4531_topic）。', 4532: '548独有24周合并量级仍在但靠奇组主导（合并residual_bench=0.00928、剔最强两周0.00693均值比0.7473、剔四周0.00474比0.5104，最强四周全为奇组占和57.47%、偶组仅占21.50%未被触及），合并掩盖偶组集中度，只观察不升级，formal_pass=0（4532_topic）。', 4533: '62种子段间无持续性三档一致（0.25/0.5/1%×alpha/t/段终值9组合Pearson -0.047~+0.038、Spearman +0.013~+0.076、置换p全≥0.68，4528的+0.011精确复现），样本内敏感性不采纳冻结不变，formal_pass=0（4533_topic）。', 4534: '62的2025高胜率月份广谱叠加重复票放大（9/12月胜率>0.5且净为正、top3月占净53.5%为六年最分散，重复票占腿54.7%占净74.4%胜率0.607 vs首次0.552、第2次入选占净49.1%），非单月或少数票独撑，只归因不改冻结，formal_pass=0（4534_topic）。', 4535: 'DAILY汇总4531-4534全formal_pass=0无新单票过线、62/548纸面0/30，DAILY_2026-12-15.md已推，次日第一优先isST缺口关闭后重跑62五门+评分板09:00首采，formal_pass=0（4535_topic）。'}
for k, v in concl.items():
    print(k, v)
print("formal_pass_all=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("next_priority=isST缺口(12-09至12-15)关闭后重跑62五门; 2026-12-16 09:00-09:25评分板<60首采fail-closed; premLT20面板>=2026-12-15才扫描; 548 fin_bs pubDate止2026-11-02 HOLD")
