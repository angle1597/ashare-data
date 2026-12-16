#!/usr/bin/env python3
"""5549 已有结论证伪清单校验: 解析 HELPER_TODO 本地副本, 校验所引编号存在且已打勾, 校验所引文件存在.
不重跑任何经济量; 数字原样引自 TODO 打勾结论 / workspace 文件."""
import os, re, sys
from collections import Counter

TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-20261217-0317/HELPER_TODO_latest.md")
WS = os.path.expanduser("~/workspace")

# (类别, 原结论, 削弱/证伪证据一句, TODO编号列表, 文件列表)
ENTRIES = [
 ("作废", "R3 旧 2.363x/2.469x 可作主线依据",
  "v2宇宙重建后 trailing3%中位1.230x/fixed5d 1.534x 全失败, 旧2.363x作废(幸存者删史)",
  [], ["agent-playbook-2026-12-11-summary.md"]),
 ("作废", "62冷门定稿D+门lag1 终值中位2.535x 可执行",
  "249/326/1615: 门用入场日收盘同日信息, 156/1430天翻转; 信号门版1.9272 vs 入场门2.5349(787), 2.535含前视不可作可执行预期",
  [62, 249, 326, 1615, 787], []),
 ("削弱", "62爆发日不进槽 2.7307 formal_pass=1 过线候选",
  "3071自标样本内启发/2024单簇/2026段0.8494; 4019多重检验Bonferroni校正p=1.0000剩余显著性无; 4002周t1.3381不显著无真OOS",
  [3071, 4019, 4002], []),
 ("削弱", "W4首板低开反弹为主攻线(六年3.7996x)",
  "116: 1%成本2024-26段0.9317<1降级观察; 2120奇偶分半两半均未全过(奇卡L5/偶卡L2/L5); 2394 W4奇5/5偶3/5降级",
  [116, 2120, 2394], ["topic-w4-executability.md"]),
 ("削弱", "W4滚动样本外可支撑升级",
  "117滚动定参3.0609x<固定3.8247x且2026拟合0.6803x崩塌; 514正式判定否(2026折0.9913<1); 627真滚动选参OOS池化-1.4592%",
  [117, 514, 627], []),
 ("证伪", "评分榜≥65分可作买入信号",
  "五维复刻: ≥65池持5日中位0.2499x/持10日0.5839x五线0/5; 仅分档单调(A+1.34%/E-2.38%)作<60排除",
  [114], ["score-board-replication-backtest.md"]),
 ("证伪", "打分模型排雷叠加可降回撤",
  "56: 四好版本回撤无一改善低分候选实为赢家; 114打分排雷第四次证伪不叠加任何一袖",
  [56, 114], ["lessons-2026-12-11.md"]),
 ("证伪", "板块龙头优于跟风/龙头首板次日买",
  "46: 次日开盘买持5净均值龙头-1.63%/跟风-1.20%/-1.38%组合终值0.028/0.025/0.019; LESSONS追强势/打板六年基本全负",
  [46], ["lessons-2026-12-11.md"]),
 ("证伪", "首板次日开盘买有溢价(追涨停接力)",
  "2432: 可买53485事件持1/2/3日扣0.5%均值-0.0079/-0.0097/-0.0102周t全<-7.5两段同负",
  [2432], []),
 ("证伪", "爆发周后换同板块补涨/新板块首板/稳涨池",
  "107: 三来源0.5%终值0.0019/0.0033/0.0097全跑输随机0.1516; LESSONS板块轮动换股无正期望/爆发周后继续拿+1周中位-2.6%",
  [107], ["lessons-2026-12-11.md"]),
 ("证伪", "竞价高开追入/延迟追价",
  "LESSONS: 高开5-9.5%买入持5日平均-2.07%反向信号; 36: W4延迟15/30分钟VWAP终值0.9719/0.8665<1错过竞价不追",
  [36], ["lessons-2026-12-11.md"]),
 ("削弱", "最好3版本组合4.1775/4.3166可升级",
  "57: 事后挑袖+随机权重4.0110无增量+滚动跑输等权仅研究; 108合成K1回撤-32.2%破红线/K3中位1.875<2不过线",
  [57, 108], []),
 ("削弱", "主板等权基准K2 1.41-1.44倍为规范锚",
  "1040: 1.41-1.44只在剔消失股幸存者口径复现1.4301含退市1.3462; 5209可执行含退市毛1.3631/PIT滞后1.3524均不在带内",
  [1040, 5209], []),
 ("削弱", "62冷门样本外成立",
  "90: 冷门62 2018-20样本外1.0315不过线; 538样本外0.8831两段皆<1周t不显著; 335滚动定参连乘1.484<固定1.974",
  [90, 538, 335], []),
 ("削弱", "topic548季报负转正×低位冷票1.9259x为十天翻倍选股器",
  "topic文件自标10日≥50%命中仅0.65%正漂移复利非十天+50%选股器, 纸面0/30(注: topic548≠TODO第548项)",
  [], ["topic-qturn-lowcold.md"]),
 ("削弱", "topic632中标后增持×低位冷票1.5274x为十天翻倍选股器",
  "topic文件自标10日≥50%命中0%正漂移复利, 35笔纸面观察(注: topic632≠TODO第632项)",
  [], ["topic-bidincseq-lowcold.md"]),
]

def main():
    text = open(TODO, encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    checked_lines = sum(1 for l in lines if "✅" in l)
    items = {}
    for l in lines:
        m = re.match(r"^(\d+)\.\s", l)
        if m:
            items.setdefault(int(m.group(1)), l)
    print(f"TODO_path={TODO}")
    print(f"todo_lines={len(lines)} checked_lines={checked_lines} numbered_items={len(items)} max_item={max(items)}")
    assert 5549 in items, "5549 not in TODO"
    print(f"item_5549_present=1 checked={'✅' in items[5549]}")
    cited = sorted({n for e in ENTRIES for n in e[3]})
    missing = [n for n in cited if n not in items]
    unchecked = [n for n in cited if n in items and "✅" not in items[n]]
    print(f"cited_todo_items={len(cited)} {cited}")
    print(f"cited_missing={missing} cited_unchecked={unchecked}")
    files = sorted({f for e in ENTRIES for f in e[4]})
    fmiss = [f for f in files if not os.path.isfile(os.path.join(WS, f))]
    print(f"cited_files={len(files)} {files}")
    print(f"cited_files_missing={fmiss}")
    print(f"entries={len(ENTRIES)} by_category={dict(Counter(e[0] for e in ENTRIES))}")
    for i, (cat, orig, ev, nums, fs) in enumerate(ENTRIES, 1):
        print(f"{i:02d} [{cat}] {orig} || {ev} || TODO{nums} files{fs}")
    ok = not missing and not unchecked and not fmiss
    print(f"checks_pass={int(ok)} formal_pass=0")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
