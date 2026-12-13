"""1858 falsified-directions list: semi-auto extraction from HELPER_TODO.md + manual families.

Usage:
  python3 run.py [path/to/HELPER_TODO.md] > output.txt 2>&1
TODO lookup order: argv[1], $TODO_PATH, ./HELPER_TODO.md, /tmp/HELPER_TODO.md,
../HELPER_TODO.md, ../../HELPER_TODO.md. Pull latest first, e.g.
  python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py get-file \
    angle1597 ashare-data research/HELPER_TODO.md   (save .content to /tmp/HELPER_TODO.md)
Generates falsified_list.md next to this script (merge-ready for 00_index.md;
does NOT edit 00_index.md itself). No new backtest, no passing verdict (292 gate).
Base: 1785 (1777 checked, 85 falsified-wording) + 1786 (A-layer 21 items <1.2 @0.5%).
"""
import os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
cands = [sys.argv[1]] if len(sys.argv) > 1 else []
cands += [os.environ.get("TODO_PATH", ""), os.path.join(HERE, "HELPER_TODO.md"),
          "/tmp/HELPER_TODO.md", os.path.join(HERE, "..", "HELPER_TODO.md"),
          os.path.join(HERE, "..", "..", "HELPER_TODO.md")]
src = next((p for p in cands if p and os.path.exists(p)), None)
assert src, "HELPER_TODO.md not found; pass path as argv[1] or set TODO_PATH"
lines = open(src, encoding="utf-8").read().splitlines()

items = []  # (num, title, conclusion or None) per numbered line
for l in lines:
    m = re.match(r"^(\d+)\.\s(.*)", l)
    if not m:
        continue
    body = m.group(2)
    if "✅" in body:
        title, concl = body.split("✅", 1)
        concl = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2}\s*", "", concl).strip()
    else:
        title, concl = body, None
    items.append((int(m.group(1)), title.strip(), concl))
checked = [(n, t, c) for n, t, c in items if c is not None]
checked_nums = {n for n, _, _ in checked}
dup = sorted(k for k, v in Counter(n for n, _, _ in items).items() if v > 1)

KW = ["证伪", "全灭", "关闭", "淘汰", "放弃", "不进纸"]
raw_f = [(n, t, c) for n, t, c in checked if any(k in c for k in KW)]
# Meta/summary items (conclusion counts falsified items, not a direction) and
# false positives (negated / process / execution-rule wording), excluded by hand:
META = {102: "清单本身", 122: "阶段总结计数", 521: "批次汇总计数", 545: "批次汇总计数",
        570: "批次汇总计数", 860: "清单本身", 941: "索引计数", 1338: "总览计数",
        1619: "总结计数", 1785: "索引计数"}
FALSE_POS = {116: "结论为维持观察不证伪", 119: "放弃=09:31后执行纪律",
             126: "关闭=台账分类", 457: "连接被远端关闭", 812: "缺口关闭=补列落地",
             1497: "关闭条件=流程字段", 1559: "关闭清单=流程", 1564: "关闭执行单=流程",
             1605: "放弃=口径名(顺延vs放弃)"}
falsified = [(n, t, c) for n, t, c in raw_f if n not in META and n not in FALSE_POS]
warn = [n for n, t, c in checked if any(k in c for k in
        ["未过线", "不过线", "无过线", "不报过线", "降级", "观察", "不升级"])]

def evidence(n, concl):
    """Delivery dir named at end of conclusion, else TODO anchor."""
    m = [x for x in re.findall(r"[（(](\d[\w\-\u4e00-\u9fff]*)[）)]", concl or "")
         if "_" in x or "-" in x]
    if m:
        return f"research/helper/{m[-1]}/report.md"
    return f"research/HELPER_TODO.md 第{n}项结论"

# Manual families: (tier, direction, [item nums], key numbers verbatim from TODO conclusions)
# A=direction falsified/closed (pre-1787)  B=improvement/filter/execution variant falsified
# C=new since 1787 (1787-1854)  D=not proven (insignificant) != falsified, listed separately
FAM = [
 ("A", "R1 观察池+分流（前40日涨停≥6续涨小仓）", [9, 104, 542, 1325, 1394, 1395],
  "0.5%终值中位0.0037、回撤-0.9969、周t=-3.048；邻域9格0.0035-0.0115全灭"),
 ("A", "R2 公告窄口（控股权变更/业绩预增次日买）", [7, 8, 103, 1326, 1398, 1529],
  "合并5227笔持5净-1.16%周t=-5.42两段皆负；终值中位0.0136@0.5%"),
 ("A", "尾盘30分钟放量拉升跟随（含冷门交叉）", [14, 53],
  "跟随组合0.5%终值0.0094（285只分钟样本，全主板未核实）；交叉跟随版1.005两段1.027/0.975"),
 ("A", "龙虎榜机构专用席位净买入跟随（含冷门/恐慌交叉）", [15, 12, 52],
  "12088笔H5超额-1.2772%周t=-6.414、组合0.5%终值0.0047两段皆亏；交叉六年仅6候选日"),
 ("A", "情绪指标择时（涨停家数/炸板率/连板高度等）", [48],
  "10条主规则0.5%终值0.2851-0.7269，0/10胜持有1.2362"),
 ("A", "日历效应（周内/月内/节前节后）", [49],
  "46桶校正后0显著，22条择时规则全跑输买入持有（1849再确认见C层）"),
 ("A", "ML打分选股（LightGBM/ridge前10组合）", [55],
  "LightGBM meanIC=-0.0729五年全负、终值0.1031@0.5%；ridge IC=+0.0979终值1.1258未过线"),
 ("A", "打分模型作排雷器（剔低分10-30%降回撤）", [19, 56, 88, 114],
  "四版本回撤无一改善（冷门三档均-21.6%、W4 -0.3247→-0.4022~-0.4202），低分候选实为赢家；四次证伪"),
 ("A", "获利盘比例两端选股（<5%/>95%）", [80],
  "<5%组合0.5%终值0.5973两段皆亏，>95%毛均值即负"),
 ("A", "爆发周换股三来源（同板块补涨/新板块首板/稳涨池）", [107],
  "0.5%终值0.0019/0.0033/0.0097全跑输随机0.1516"),
 ("A", "板块轮动（行业20日动量前3/后3月度轮动）", [45],
  "前3动量0.5%终值0.4571、后3 0.7959均跑输等权（申万PIT分类未核实）"),
 ("A", "板块内龙头/跟风次日开盘买", [46],
  "持5净均值-1.63%/-1.20%/-1.38%，组合终值0.028/0.025/0.019"),
 ("A", "融资余额5日激增/暴跌反向信号", [18],
  "暴跌组63410笔持5净-0.43% t=-2.493篮子0.1891，激增组亦负（仅两融2134只）"),
 ("A", "增持跟随（大股东/高管）", [40],
  "plan持20超额+0.66% t=0.611、高管+1.33% t=0.897，未涨过滤无alpha"),
 ("A", "高送转/除权交易", [43],
  "主板每10送转≥10六年仅5笔，预案季节性非信号、边际薄于成本税"),
 ("A", "公告事件研究选股（合同/重组/业绩预告标题口径）", [37, 258],
  "六类无一过线，contract/restructure负超额；预增/预亏持1/5全负、差值t全不显著"),
 ("A", "机构调研次数突增跟随", [82],
  "披露后毛均值-0.131%、超额周t=-2.617"),
 ("A", "人气榜排名跃升追买", [84],
  "信号日已均涨+8.49%、T+1显著跑输随机；排名历史仅120日历日"),
 ("A", "长期横盘放量突破", [78],
  "4107笔持10净-1.427%周t=-3.73、组合0.2875，三持有/全变体/两段/0成本均亏"),
 ("A", "均线粘合发散 / 布林带收窄突破", [79],
  "持10净-0.484%/-0.428%周t≈-3.59、组合0.3235/0.2044，毛均值≈0"),
 ("A", "公开策略复测（聪明动量/reversal_5/failed-squeeze/低PE高ROE等）", [20, 58],
  "聪明动量降级版0.9513；reversal_5 0.0969、failed-squeeze 0.0198、低PE高ROE 0.7696均未复现"),
 ("A", "含R2三袖等权组合（W4+冷门+R2）", [859],
  "0.5%终值0.6484/回撤-0.5076，远逊去R2两袖3.3372"),
 ("A", "三新假设预注册（锤子线/缩量新高/低MAX）", [316],
  "各跑一次全判死，终值0.1204/0.3617/0.8125（成本口径结论未明示，未核实）"),
 ("A", "北向资金方向（日频不可构造）", [1352],
  "日频不可构造/季度交叉过薄/整季标记时滞错配，关闭入账，重开条件见1352"),
 ("A", "互动易/e互动热度、新闻标题情绪（无全期面板）", [83, 85, 97],
  "互动易仅近88-163天、新闻仅约6个月滚动窗，2021-2026面板拼不出，直接关闭不再重试"),
 ("B", "冷门定义替代（换手/波动分位替成交额分位）", [25, 507, 530],
  "换手腿最高1.065、交叉最高1.322；T/V终值0.7801/0.7967，换手10-30分位全邻域0.7801-1.0313"),
 ("B", "超跌过滤叠加冷门池（跌幅/RSI/连阴等154配置）", [26],
  "代表格1.874<基线2.535，峰值格不采纳"),
 ("B", "紧卖出/提前离场（移动止盈止损/破线/爆发周内早卖）", [27, 109],
  "trail10样本内2.762但差值t=0.65不显著且滚动从未选它；提前离场全显著跑输周五收盘卖"),
 ("B", "冷门池单票满仓执行版（8槽口径下）", [28],
  "单票满仓1.837/回撤-43.6% vs K8平台2.535（不推翻单票决策，2.535不能当单票预期）"),
 ("B", "降调仓节拍（每2/3/5/10日、周/双周/月调仓）", [29, 502],
  "F≥3单调掉至1.775；周/双周/月0.9904/1.5187/0.9762均低于滚动持10日1.9264"),
 ("B", "滚动重选参数（冷门2年训/W4前3年定参）", [33, 379],
  "冷门4段累计1.648<固定2.153；W4拼接0.9523<固定原参1.4020（1840再确认见C层）"),
 ("B", "大盘状态/市值分档救活已证伪项", [23, 24],
  "121状态格校正后33格存活全负超额；56市值格存活11格全负超额"),
 ("B", "风格择时开关 / 宏观流动性开关叠加冷门池", [69, 70],
  "风格A格1.497周t=-2.09、滚动1.478<固定1.974；宏观32检验Holm校正均不显著、成交额开关1.6574<2.5350"),
 ("B", "爆雷剔除（预亏/立案/问询/减持）叠加冷门池", [73],
  "四类合并剔除终值2.535→2.300、回撤不改善"),
 ("B", "优先填充/独立篮子（高股息/国企/低价3-5元/次新1-3年）", [74, 75, 76, 77],
  "独立篮子1.133/1.3734/1.0742/1.0288证伪；优先填充增益周t=0.132-0.695全不显著"),
 ("B", "统一打分滚动估计权重（六袖线性组合）", [87],
  "主格0.5%终值2.8311/OOS连乘1.8878，跑输等权6袖3.3069"),
 ("B", "波动率倒数加权（替等权）/ 行业30%上限表观增益", [535, 500],
  "波动加权1.8350<等权1.9264仅1/30种子胜；行业上限med_ratio=1.0000增益证伪"),
 ("B", "封死买不进顺延买入（替放弃）", [511, 1605],
  "顺延单调降终值恶化回撤；62顺延中位2.2479<放弃2.3468@0.5%"),
 ("B", "W4延迟追价（错过竞价/首分钟后追）", [36, 119, 924, 1597],
  "延迟15/30分钟VWAP终值0.9719/0.8665<1；额外单边滑点0.5%终值0.9378，盈亏平衡单边约0.48%（近端0.3133%）——执行变体证伪，W4本身维持观察未证伪"),
 ("B", "恐慌腿3槽组合版（稳涨冷门+恐慌切超跌）", [11],
  "v2重跑1.828复现、回撤-47.9%，阈值50局部高点不平坦，3槽组合版证伪（恐慌腿本身未证伪）"),
 ("C", "R1最新10日复盘（1787后维持证伪）", [1835],
  "最新10日信号5笔可成交4/5，已完成3笔扣0.5%净均值-0.1588全负，全史锚0.0037复现"),
 ("C", "固定百分比止损-8%/-12%（62冻结持10日，T+1次日收盘卖）", [1854],
  "0.5%终值中位1.8504/2.1844均低于无止损2.3442，回撤中位仅浅约0.2pp、配对口径不成立"),
 ("C", "周内效应入场日选择（去重后）", [1849],
  "2940笔仅115独立日，去重五组t无一显著、ANOVA p=0.8554，系种子重复假象"),
 ("C", "信号拥挤度过滤（同日信号>10衰减假设）", [1848],
  "拥挤档篮子净均值0.62% vs稀疏1.20%但中位反高、分段翻转、配对t=-1.076，无稳健衰减"),
 ("C", "gate事前月度预测 / gate挑选股超额", [1852, 1796, 1801, 1811],
  "gate开月次月等权-0.15% vs关月+1.99%差-2.14pp t=-1.398不显著；关日篮子超额+0.0077≥开日+0.0068，gate只挑beta时点不当月度预测"),
 ("C", "滑点/容量下仍>1.5倍假设（62单票）", [1838, 1793, 1802, 1807],
  "成本1%终值中位1.4380已<1.5，叠吃一档/次日开盘各格1.11-1.28无一>1.5；终值=2交叉滑点1万0.195%/10万0.263%，尾盘冲击中位0.255%已越交叉（覆盖2.12%未核实）"),
 ("C", "滚动选参增益（前3年定参下一年检验，1787后复测）", [1840],
  "27格/162训练格，拼接2.1711低于固定参2.2725，选中参跳变、r20恒顶上界"),
 ("C", "信号延迟1日执行 / 采日相位平移", [1791, 1795, 1805],
  "延迟1日终值腰斩（信号过期/入场漂移约各半但含相位噪声）；整梳平移δ1-9终值中位为基线0.4442-0.8899倍——执行脆弱，非方向证伪"),
 ("D", "行业中性后超额显著性（未证实≠证伪）", [1851],
  "行业中性后超额+0.91%/笔t=1.466、扣0.5%后t=0.660不显著；行业标签仅覆盖40%非PIT未核实"),
 ("D", "财报不亏过滤增益（未证实≠证伪）", [1846],
  "加过滤终值2.3442→2.8828、回撤-42.15%→-32.32%，但周配对t仅0.298、增益集中2021-23，未做分半只描述"),
]

by_num = {}
for n, t, c in checked:
    by_num.setdefault(n, (t, c))
missing = [(d, n) for _, d, ns, _ in FAM for n in ns if n not in by_num]
tiers = Counter(t for t, *_ in FAM)
post = [(n, t, c) for n, t, c in checked if 1787 <= n <= 1854]

print(f"SOURCE {src} lines={len(lines)} numbered_lines={len(items)} checked_lines={len(checked)} "
      f"checked_unique_nums={len(checked_nums)} dup_nums={dup}")
print(f"BASE 1785: checked1777 falsified_wording85 warn1187 | 1786: A21(A1 13+A2 8) B25 C74")
print(f"NOW falsified_wording_raw={len(raw_f)} meta_excluded={len(META)} false_pos_excluded={len(FALSE_POS)} "
      f"falsified_wording_net={len(falsified)} warn_wording={len(warn)}")
print(f"POST1787 checked_1787_1854={len(post)} (1835-1839 duplicate batch unchecked, first occurrence counted)")
print(f"FAMILIES total={len(FAM)} A={tiers['A']} B={tiers['B']} C={tiers['C']} D_not_proven={tiers['D']} "
      f"falsified_families_ABC={tiers['A']+tiers['B']+tiers['C']}")
print(f"CHECKS missing_items={missing} appendix_rows={len(falsified)}")

# ---- generate falsified_list.md (merge-ready section for 00_index.md) ----
out = []
out.append("## 已证伪/已关闭方向清单（1858，截至 HELPER_TODO 第1854项已✅）\n")
out.append(f"> 口径：1785/1786 为底（1785：1777条已✅、证伪措辞85；1786：扣0.5%终值<1.2的A层21项），"
           f"补1787–1854新增。本次解析已✅{len(checked)}行（唯一编号{len(checked_nums)}，重复号{dup}），"
           f"证伪措辞原始{len(raw_f)}条，剔除汇总元项{len(META)}与误报{len(FALSE_POS)}后净{len(falsified)}条（附录逐条）。"
           f"人工归类方向族{len(FAM)}条：A方向证伪/关闭{tiers['A']}、B改进/过滤/执行变体证伪{tiers['B']}、"
           f"C 1787后新增{tiers['C']}、D未证实（不显著≠证伪）{tiers['D']}。"
           f"未过线/观察措辞{len(warn)}条不等于证伪，不入本表。数字原样引TODO结论，未核实明标；不报过线（292分半门槛不变）。\n")
for tier, head in [("A", "### A 方向本身已证伪/已关闭（1786及以前）"),
                   ("B", "### B 改进/过滤/执行变体已证伪（主方向未因此证伪）"),
                   ("C", "### C 1787后新增证伪/不支持（1787–1854）"),
                   ("D", "### D 未证实（显著性不成立，不作证伪论）")]:
    out.append(head + "\n")
    out.append("| 方向 | 工单 | 证据路径 | 关键数字（TODO结论原文口径） |")
    out.append("|---|---|---|---|")
    for t, d, ns, nums in FAM:
        if t != tier:
            continue
        ev = "；".join(evidence(n, by_num[n][1]) if n in by_num else f"第{n}项未核实" for n in ns[:3])
        if len(ns) > 3:
            ev += f"；等{len(ns)}项见附录/TODO"
        out.append(f"| {d} | {','.join(map(str, ns))} | {ev} | {nums} |")
    out.append("")
out.append("### 附录 证伪措辞净清单逐条（半自动抽取，含子臂/子集证伪，须读结论原文）\n")
out.append("| 工单 | 标题 | 证据路径 | 结论一句（原文） |")
out.append("|---|---|---|---|")
for n, t, c in falsified:
    out.append(f"| {n} | {t[:60]} | {evidence(n, c)} | {c[:220]} |")
out.append("")
out.append(f"附录共{len(falsified)}条；剔除的汇总元项{sorted(META)}与误报{sorted(FALSE_POS)}理由见 run.py META/FALSE_POS。"
           "同族多项重复计数（如R1/R2多次复核），方向族计数以A/B/C表为准。")
open(os.path.join(HERE, "falsified_list.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print(f"WROTE falsified_list.md bytes={os.path.getsize(os.path.join(HERE,'falsified_list.md'))}")
print("OVERLINE 本项新宣称过线=0; 只列证伪侧, 292分半门槛不变")
assert not missing
print("checks=PASS")
