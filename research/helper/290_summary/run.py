#!/usr/bin/env python3
"""290 summary: parse HELPER_TODO 266-289 lines (embedded verbatim fallback) -> SUMMARY.md"""
import re, pathlib, sys
EMBEDDED = ['266. 62 信号的日内可成交性：入场日开盘/收盘价位置、涨幅距涨停空间分布，估算买不进比例。交付 research/helper/266_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:18 62入场日离涨停远、封板2.32%为尾部事件，摩擦是收盘位置偏高与成交额偏薄非涨停排队（266_intraday_fill）。', '267. 62 持仓天数 5/10/15/20 邻域对比（固定其他参数，三档成本，两段）。交付 research/helper/267_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:18 补15日终值1.844，持有期呈10日2.535→15日1.844→20日2.387凹形非平坦平台，维持10日（267_hold_neighborhood）。', '268. 62 门控（主板等权20日线）换 10/20/60 日线邻域稳健性。交付 research/helper/268_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:18 门邻域10日终值3.043但回撤−30.1%且滚动反转，优势集中2022单年，不换门维持20日（268_gate_neighborhood）。', '269. 62 在不同市值分层（小/中/大）下的收益与回撤。交付 research/helper/269_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:18 市值三分位无单调梯度、两段排序翻转，不加市值过滤倾斜，238容量结论不变（269_size_tercile）。', '270. 62 按行业（申万一级）分层，剔除单一行业占比>30%的周，看结果是否依赖某行业。交付 research/helper/270_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:24 申万一级未核实，代理映射仅37%事件、收益主体在未映射63%，行业依赖既不能证实也不能排除，不加行业过滤（270_industry）。', '271. 62 加入「最近财报不亏」过滤前后对比，及对退市股命中的影响。交付 research/helper/271_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:24 财报过滤降退市命中（候选2.053%→1.402%）不降退市风险，困仓本就0，不能写防退市（271_fin_filter_delist）。', '272. 62 与 W4 信号组合：同日重叠比例、相关性、合并曲线（扣0.5%）。交付 research/helper/272_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:24 242组合复核通过3.348，逐年六年全正但2026近乎原地且路径最差，两腿定级不变（272_combo_recheck）。', '273. 62 的 2021 年近零收益原因拆解：门关天数、候选数、逐月。交付 research/helper/273_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:24 2021近零三因：面板预热假象压低约7.8pp、门关错时点、单笔边际≈成本，不据单年改规则（273_2021_decomp）。', '274. 62 空仓周占比与现金拖累：门关时持国债/货基假设的敏感性（只作假设，不编利率，用明确输入）。交付 research/helper/274_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:24 现金权重41.4%、整周全空22.1%，假设年化1%仅终值+2.49%，现金停放救不了选股证据弱（274_cash_drag）。', '275. W4 滚动样本外（逐年固定参数）与 62 同口径重报。交付 research/helper/275_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:28 W4逐年固定连乘2.0488与62相近系路径巧合，2026尾部更厚，参数全样本发现属伪样本外，维持观察（275_w4_rolling_oos）。', '276. W4 开盘区间 [0.96,0.97] 邻域（0.95–0.98 网格）平台性检查。交付 research/helper/276_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:28 W4事件层宽平台、篮子终值尖峰，±0.005带宽三邻居腰斩，不改带宽维持观察（276_w4_band_grid）。', '277. W4 容量与买入可成交性：低开买入的成交量占比上限。交付 research/helper/277_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:28 W4容量上限在竞价不在全天，≤10万无碍、50万起取决于未核实竞价占比、1000万不可行（277_w4_capacity）。', '278. 41 股权激励事件：按激励规模/行权价折价分层。交付 research/helper/278_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:28 41规模/折价字段标题双缺分档未核实未做，工具类期权均值高但中位负类间差不稳，维持观察（278_incentive_tiers）。', '279. 41 与大盘同期对照：事件窗口内主板等权超额，剔除重叠事件。交付 research/helper/279_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:28 41剔同股重叠超额几乎不变，但独立窗口t全不过2，维持观察未过线（279_incentive_excess）。', '280. 随机安慰剂总检：对 62/W4/41 各做 1000 次随机同形信号，报告真实终值所处分位。交付 research/helper/280_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:33 安慰剂1000次：62 p=0.0010、W4同低开带p=0.0040、41篮子p=0.012/0.074/0.033，身份非噪声但搜索未校正定级不变（280_placebo1000）。', '281. 多重检验校正：本轮全部策略候选数、Bonferroni/BH 校正后的显著性表。交付 research/helper/281_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:33 小家族BH仅41存活不能替代252搜索分母校正，N≥1866全灭，无候选过线（281_multiple_testing）。', '282. 数据质量抽查：随机抽 50 只股票 20 个交易日，与第二数据源核对复权价。交付 research/helper/282_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:33 cache短窗收益可信但复权价水平不可用（仅42%格±0.1%内），水平过滤须preclose精确重建（282_data_quality）。', '283. 涨跌停判定口径审计：新股、注册制、ST 摘帽日的涨跌幅限制是否正确。交付 research/helper/283_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:33 非ST统一9.5%口径基本正确，ST在2026-07-06前5%限幅真涨跌停漏判近100%，含ST判定须年代×身份查表（283_limit_rules_audit）。', '284. 停牌/复牌顺延卖出逻辑审计：顺延期间的跌幅分布，对 62 终值的影响。交付 research/helper/284_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:33 顺延卖出68笔收益100%为负是拖累非注水，冻结价卖出会高估终值约0.07，62方向保守（284_halt_exit）。', '285. 交易成本现实性：印花税、佣金、最低佣金对小资金（5万/20万）的影响。交付 research/helper/285_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:36 显性费用往返0.102%（假设未核实），回测0.5%给滑点留0.398pp缓冲，成败取决于真实滑点与换手（285_cost_realism）。', '286. 62 纸面跟踪脚本：每日 09:32 输出候选名称（不含代码以外要求）与门开状态，保存 research/helper/paper/ 日志。交付 research/helper/286_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:36 纸面脚本落地试跑信号日2026-12-08候选3只门暂定OPEN，09:32门为暂定待入场收盘确认，未设cron（286_paper_script）。', '287. 62 纸面跟踪：2026-12 起每日候选清单与次日实际可买性回填模板。交付 research/helper/287_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:36 纸面两模板+校验器交付，示例3行校验0错误、自测13/13（287_paper_template）。', '288. 冷门池候选的「买前检查清单」：ST、涨停、财报、价格、停牌，一页自动化脚本。交付 research/helper/288_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:36 买前五关脚本落地，首批两只五关全过、反例拦截有效，数据止12-08（288_prebuy_checklist）。', '289. 最长连续亏损周数与资金曲线压力测试：62 在 2022、2024-02 极端段的表现。交付 research/helper/289_<主题>/（report.md 含 P2 固定表＋run.py＋output.txt）。 ✅ 2026-12-12 03:36 最长连亏5周约−6.3%，但非盈利最长12周、水下269日，耐心预算须按一年做（289_loss_streak_stress）。']
ALIVE = [266, 272, 280, 284, 285, 286, 287, 288, 289]
WHY = {266: '可成交性未被涨停排队杀死', 267: '改持有期死，维持10日', 268: '换门死，维持20日', 269: '市值倾斜死', 270: '行业过滤未核实/不加', 271: '防退市说法死', 272: '组合曲线活但定级不变', 273: '据2021改规则死', 274: '现金停放救选股死', 275: 'W4伪样本外、维持观察', 276: '改带宽死、维持观察', 277: '大资金容量死', 278: '分档未核实、维持观察', 279: '41未过线', 280: '安慰剂下身份活但定级不变', 281: '多重校正后无候选过线', 282: '复权价水平不可用', 283: '含ST涨跌停旧口径死', 284: '62终值方向保守、活', 285: '0.5%成本缓冲活（滑点未核实）', 286: '纸面脚本落地', 287: '纸面模板落地', 288: '买前清单落地', 289: '62未被连亏杀死但耐心预算一年'}
def load_lines():
    p = pathlib.Path("/tmp/HELPER_TODO.md")
    if p.exists():
        txt = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        sel = [l for l in txt if re.match(r"^(26[6-9]|27\d|28\d)\. ", l)]
        if len(sel) == 24:
            return sel, "/tmp/HELPER_TODO.md"
    return EMBEDDED, "embedded verbatim 266-289 lines"
def parse(line):
    m = re.match(r"^(\d+)\. (.*?) ✅ ([^ ]+ [^ ]+) (.*)$", line)
    if not m: raise ValueError(line)
    num, task, when, concl = int(m.group(1)), m.group(2), m.group(3), m.group(4)
    # strip delivery boilerplate from task title
    task = re.split(r"。交付 ", task)[0]
    return num, task, when, concl
def main():
    lines, src = load_lines()
    items = [parse(l) for l in lines]
    assert [i[0] for i in items] == list(range(266, 290)), [i[0] for i in items]
    alive = [i for i in items if i[0] in ALIVE]
    dead = [i for i in items if i[0] not in ALIVE]
    out = []
    out.append("# 266–289 结论汇总（290）")
    out.append("")
    out.append(f"数据源：HELPER_TODO.md 第266–289行原文结论（原文行内嵌于run.py，本地有/tmp/HELPER_TODO.md时优先解析该文件）；本项无新回测，数字全部引自原文，未核实处保留原文标注。")
    out.append(f"计数：共{len(items)}项，活着{len(alive)}项，死掉/未过线/不改{len(dead)}项。")
    out.append("")
    out.append("口径：『活着』=该检查未杀死对象、或工具落地、或身份非噪声（不等于过线/可实盘）；『死掉』=改法/说法/过滤/口径被否、未过线、或未核实不能用。定级以各原文结论为准，本汇总不升级任何候选。")
    for title, group in [("## 活着", alive), ("## 死掉 / 未过线 / 不改", dead)]:
        out.append("")
        out.append(f"{title}（{len(group)}项）")
        out.append("")
        for num, task, when, concl in group:
            out.append(f"- **{num} {task}**（{WHY[num]}）：{concl}")
    out.append("")
    out.append("## 一句总判")
    out.append("")
    out.append(f"266–289共{len(items)}项中活着{len(alive)}、死掉{len(dead)}：62/W4/41身份非噪声（280安慰剂p=0.0010/0.0040/0.012–0.074）但多重校正后无候选过线（281，N≥1866全灭），纸面工具（286–288）已落地，所有改门/改持有/加过滤的改法（267–271、273–274、276）均未获支持。")
    text = "\n".join(out) + "\n"
    dest = pathlib.Path(__file__).with_name("SUMMARY.md")
    dest.write_text(text, encoding="utf-8")
    print(f"source={src}")
    print(f"items={len(items)} alive={len(alive)} dead={len(dead)}")
    print("alive_nums=" + ",".join(str(i[0]) for i in alive))
    print("dead_nums=" + ",".join(str(i[0]) for i in dead))
    print(f"wrote {dest} bytes={len(text.encode())}")
if __name__ == "__main__":
    main()
