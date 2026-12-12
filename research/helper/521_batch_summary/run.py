#!/usr/bin/env python3
"""521 batch summary: parse HELPER_TODO items 497-520, one line each, classify.
Input path resolution (first existing wins):
  1) $HELPER_TODO_PATH
  2) HELPER_TODO.md next to this script (local copy if placed there)
  3) ../../HELPER_TODO.md relative to this script (repo research/HELPER_TODO.md
     when script lives in research/helper/521_batch_summary/)
  4) ../HELPER_TODO.md (local helper-0837 snapshot layout)
  5) embedded snapshot lines below (497-520 as read 2026-12-12, fallback only)
Classification rule (applied only to items carrying a check mark; unmarked =
unverified, never inferred):
  pass    = conclusion explicitly passes the line (and not "not pass")
  falsified = the item's gain/robustness claim is negated or explicitly not-pass
  watch   = neither negated nor passing: risk note / tool / no upgrade evidence
Manual map below encodes that rule per item from its checked conclusion text;
keyword guard asserts the map is consistent with the parsed text.
"""
import os, re, sys
from collections import Counter
from pathlib import Path

EMBEDDED = ['497. 冷门池逐年与分段再拆：干净口径62按年、按半年、按牛熊拆终值与周t，找收益是否只来自2024–25。交付 research/helper/497_cold_yearly/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 收益主要来自2024–25（对数收益占比中位0.8450，剔除后其余年份合计1.1237），2021–23跑输基线、逐年/半年/牛熊周超额均不显著，不过线（497_cold_yearly）。', '498. 冷门池剔极端样本：去掉每年最好5笔/最好10笔后终值，验证右尾依赖。交付 research/helper/498_cold_tail_trim/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 右尾依赖极重：每年去最好5笔终值1.9264→0.7761、去10笔→0.5036且周超额显著为负，主体笔数不赚钱（498_cold_tail_trim）。', '499. 冷门池ST边缘票拆账：收益有多少来自次年被ST/退市风险票，剔除后终值。交付 research/helper/499_cold_st_edge/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 次年退市票贡献为零，次年ST边缘票占成交4.53%却贡献净收益和21.53%，事后剔除终值→1.7541（诊断不可交易）（499_cold_st_edge）。', '500. 冷门池行业集中度：按行业拆持仓与收益，单行业占比上限30%后终值。交付 research/helper/500_cold_industry/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 行业映射覆盖仅37.24%真实集中度未核实，30%上限几乎不绑定、表观增益经CRN证伪（med_ratio=1.0000），只可作无成本风控（500_cold_industry）。', '501. 冷门池持仓数敏感：持5/10/20只与等权/市值权对比，终值、回撤、周t。交付 research/helper/501_cold_nholdings/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 持5/10/20终值1.9487/2.0066/1.9485六格周t全不显著，市值权无字段未核实（amt20代理），不改8槽（501_cold_nholdings）。', '502. 冷门池调仓频率：周/双周/月调仓对终值与成本占比。交付 research/helper/502_cold_rebalance/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 周/双周/月调仓终值0.9904/1.5187/0.9762均低于滚动持10日1.9264，现金拖累吃掉成本节省（502_cold_rebalance）。', '503. 冷门池容量：参与率5%/10%上限下1万/10万/100万账本可否成交，冲击成本估计。交付 research/helper/503_cold_capacity/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 参与率5%/10%从未触发，真约束是1万一手门槛（终值1.5297）与100万冲击未核实（1.5307），10万最轻1.7643（503_cold_capacity）。', '504. 冷门池滑点压力：买入加0.3/0.5/1%滑点叠加0.5%成本终值。交付 research/helper/504_cold_slippage/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 0.5%成本叠滑点0.3/0.5/1%终值1.4945/1.2636/0.8326，早段滑点0.3%即<1，容忍上限在0.5%以内、量级未核实（504_cold_slippage）。', '505. 冷门池滚动样本外：前3年定参、下1年检验，三窗周t。交付 research/helper/505_cold_rolling_oos/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 真滚动OOS三窗连乘1.2432、合并周t=0.31不显著，训练最优系统性衰减=选择噪声，冻结规则为伪OOS（505_cold_rolling_oos）。', '506. 冷门池纸面跟踪台账：自2026-12-14起每周记录候选、入场价、到期收益，固定字段。交付 research/helper/506_cold_paper_ledger/（report.md含P2固定表+run.py+output.txt）。 ✅ 2026-12-12 08:42 纸面台账17字段模板定版（12-14起每周记候选/入场价/到期收益，示例未核实、无买入指令），基线复算1.9264（506_cold_paper_ledger）。', '507. 冷门定义替代：成交额分位vs换手率分位vs波动率分位，三者交叉终值。交付 research/helper/507_cold_def_alt/（report.md含P2固定表+run.py+output.txt）。', '508. 冷门池与大盘beta：对沪深300回归的alpha、beta与t值，剔除beta后是否仍有超额。交付 research/helper/508_cold_alpha_beta/（report.md含P2固定表+run.py+output.txt）。', '509. 冷门池熊市表现：指数回撤超10%的区间内收益与回撤。交付 research/helper/509_cold_bear/（report.md含P2固定表+run.py+output.txt）。', '510. 冷门池与R1/R2/W4相关性与合并组合回撤。交付 research/helper/510_cold_combo/（report.md含P2固定表+run.py+output.txt）。', '511. 冷门池入场时点：次日开盘/次日收盘/次日VWAP差异，一字板顺延处理。交付 research/helper/511_cold_entry_timing/（report.md含P2固定表+run.py+output.txt）。', '512. 冷门池持有期扫描：3/5/10/20日，只报全部结果不选最优，附多重检验折扣。交付 research/helper/512_cold_holding_scan/（report.md含P2固定表+run.py+output.txt）。', '513. W4滑点与封板假设压力：封板多封1/3日叠加滑点后终值与两段。交付 research/helper/513_w4_stress/（report.md含P2固定表+run.py+output.txt）。', '514. W4滚动样本外与参数邻域：正式判定是否达标，给明确是/否。交付 research/helper/514_w4_gate/（report.md含P2固定表+run.py+output.txt）。', '515. 随机对照升级：冷门池vs同换手随机1000次分位，给p值。交付 research/helper/515_cold_mc_pvalue/（report.md含P2固定表+run.py+output.txt）。', '516. 全部已试策略总数统计与BH校正后，冷门池与W4还剩多少显著性。交付 research/helper/516_multi_test_final/（report.md含P2固定表+run.py+output.txt）。', '517. 中位数口径复核：冷门池终值中位与均值差异、30种子分布、单只票权重影响。交付 research/helper/517_cold_median_check/（report.md含P2固定表+run.py+output.txt）。', '518. 2026年以来实盘式样本外：冷门池规则冻结后2026-01至今逐周结果，不得改规则。交付 research/helper/518_cold_2026_frozen/（report.md含P2固定表+run.py+output.txt）。', '519. 数据止于2026-12-08的补数检查：列出缺失日、缺失票，补齐到最新交易日，重跑冷门池最近4周。交付 research/helper/519_data_update/（report.md含P2固定表+run.py+output.txt）。', '520. 历史涨停/退市/ST标签抽样核对：随机200个股日对照交易所公告口径，给错误率。交付 research/helper/520_label_audit/（report.md含P2固定表+run.py+output.txt）。']

CLASS = {497:"falsified",498:"falsified",499:"watch",500:"falsified",
         501:"watch",502:"falsified",503:"watch",504:"watch",
         505:"falsified",506:"watch"}
GUARD = {497:"不过线",498:"主体笔数不赚钱",499:"诊断不可交易",500:"证伪",
         501:"不改8槽",502:"均低于",503:"未核实",504:"容忍上限",
         505:"选择噪声",506:"模板定版"}
LABEL = {"falsified":"证伪","watch":"观察","pass":"过线","unverified":"未核实"}

def load():
    here = Path(__file__).resolve().parent
    cands = []
    if os.environ.get("HELPER_TODO_PATH"):
        cands.append(Path(os.environ["HELPER_TODO_PATH"]))
    cands += [here/"HELPER_TODO.md", here/".."/".."/"HELPER_TODO.md",
              here/".."/"HELPER_TODO.md"]
    for c in cands:
        if c.is_file():
            return c.read_text(encoding="utf-8").splitlines(), "HELPER_TODO.md"
    return EMBEDDED, "embedded_snapshot_497_520"

def main():
    lines, src = load()
    print(f"521 BATCH SUMMARY items=497-520 source={src}")
    rows = {}
    for ln in lines:
        m = re.match(r"^(\d+)\.\s*(.*)$", ln.strip())
        if m and 497 <= int(m.group(1)) <= 520:
            rows[int(m.group(1))] = m.group(2).strip()
    counts = Counter()
    for n in range(497, 521):
        body = rows.get(n, "")
        if not body:
            cls, concl = "unverified", "未核实（HELPER_TODO无此行）"
        elif "✅" in body:
            concl = body.split("✅", 1)[1].strip()
            # strip leading timestamp
            concl = re.sub(r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", concl)
            if n in CLASS:
                assert GUARD[n] in concl, f"guard mismatch item {n}"
                cls = CLASS[n]
            elif "过线" in concl and not any(x in concl for x in ("不过线","未过线","无过线","不构成")):
                cls = "pass"
            elif any(x in concl for x in ("证伪","不过线","无过线")):
                cls = "falsified"
            else:
                cls = "watch"
        else:
            cls, concl = "unverified", "未核实（HELPER_TODO未标✅，不推断结论）"
        counts[cls] += 1
        title = re.split(r"[：。]", body)[0] if body else "未核实"
        print(f"{n} [{LABEL[cls]}] {title} :: {concl}")
    print(f"COUNTS total={sum(counts.values())} checked={sum(counts.values())-counts['unverified']} "
          f"falsified={counts['falsified']} watch={counts['watch']} "
          f"pass={counts['pass']} unverified={counts['unverified']}")
    print("BASELINE cold_clean_0.5%_term_med=1.9264 src=TODO478/498/502/506 checked lines; "
          "seg2021-23/2024-26=1.0942/1.7523 weekly_t_vs_EW=0.99 src=TODO478; "
          "rolling_oos_3win=1.2432 t=0.31 src=TODO505; other P2 cells unverified in checked 497-506 lines")
    print("NOTE classification: pass requires explicit pass without negation; unmarked items unverified")

if __name__ == "__main__":
    main()
