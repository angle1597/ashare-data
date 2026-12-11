#!/usr/bin/env python3
"""262: generate DEAD_ENDS_AND_LIVE.md from HELPER_TODO checked conclusions.

Numbers are copied verbatim from the TODO check-off conclusions; nothing is
recomputed. Classification (live vs dead) is an explicit editorial mapping
below, based on each conclusion's own wording (证伪/不采纳/降级/关闭 = dead;
观察/排雷/回避/基准/核查支持 = live). Later items that supersede earlier
ones are noted in SUPERSEDED and the earlier item is classed by its latest
status. Bookkeeping items (DAILY/SUMMARY/index/count/calendar/workflow
checks, paper recorders, this summary's predecessors) are excluded as
non-conclusions and counted.
Usage: python3 run.py [path/to/HELPER_TODO.md] [output.md]
Defaults: ../../HELPER_TODO.md relative to this script; DEAD_ENDS_AND_LIVE.md beside it.
"""
import re
import sys
from pathlib import Path

# Strategy/method items in scope: K1-K2, 6-20, 22-59, 62, 65-90, 93, 95, 97,
# 98, 103-119, 236-260 (checked ones only). Everything else checked is
# bookkeeping/infrastructure and excluded (counted in the header).
def in_scope(n: str) -> bool:
    if n.startswith("K"):
        return True
    i = int(n)
    return (6 <= i <= 20 or 22 <= i <= 59 or i == 62 or 65 <= i <= 90
            or i in (93, 95, 97, 98) or 103 <= i <= 119 or 236 <= i <= 260)

# Live = still observation / exclusion-filter / risk-warning / benchmark /
# audit finding that supports (or bounds) a surviving candidate.
# Formal pass line: none (per TODO conclusions themselves).
LIVE = {
    "K1", "K2", "6", "10", "12", "13", "14", "18", "20", "25", "27", "28",
    "29", "30", "31", "32", "34", "35", "36", "38", "42", "43", "44", "47",
    "50", "54", "57", "58", "59", "62", "65", "66", "67", "68", "72", "74",
    "77", "80", "81", "89", "90", "95", "98", "105", "106", "108", "111",
    "113", "115", "116", "117", "118", "119", "236", "237", "238", "239",
    "240", "241", "242", "243", "244", "245", "246", "247", "248", "249",
    "250", "251", "252", "253", "255", "256", "260",
}
# Everything else in scope is dead: falsified / not adopted / downgraded /
# closed / no tradable excess in its own conclusion.
SUPERSEDED = {
    "16": "已被257近12月样本外推翻，按最新状态归死掉",
    "88": "已被93判别失败降级，按最新状态归死掉",
    "11": "112复核同结论（恐慌腿贡献集中）",
    "112": "同11",
}

def parse(text: str):
    items = []
    for line in text.splitlines():
        m = re.match(r"^(K\d+|\d+)[.、]?\s*(.*)", line.strip())
        if not m or "✅" not in line:
            continue
        before, after = line.split("✅", 1)
        concl = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2}\s*", "", after).strip()
        title = re.sub(r"^(K\d+|\d+)[.、]?\s*", "", before.strip()).strip()
        items.append({"n": m.group(1), "title": title, "concl": concl})
    return items

def short_title(t: str) -> str:
    t = re.split(r"[：:（(；;]", t)[0].strip()
    return t[:34].rstrip("。")

def source_dir(it) -> str:
    blob = it["title"] + " " + it["concl"]
    m = re.findall(r"research/helper/[\w\-]+/?", blob)
    if m:
        return m[-1]
    m = re.findall(r"[（(](\d+[\w\-]*_[a-z0-9_]+)[）)]", it["concl"])
    if m:
        return f"research/helper/{m[-1]}/"
    m = re.findall(r"[（(](\d+-deep)[）)]", it["concl"])
    if m:
        return f"research/helper/{m[-1]}/（TODO原文标注）"
    return "TODO该项未标注目录，未核实"

def main() -> int:
    here = Path(__file__).resolve().parent
    todo = Path(sys.argv[1]) if len(sys.argv) > 1 else here / ".." / ".." / "HELPER_TODO.md"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "DEAD_ENDS_AND_LIVE.md"
    items = parse(todo.read_text(encoding="utf-8"))
    scoped = [x for x in items if in_scope(x["n"])]
    excluded = [x for x in items if not in_scope(x["n"])]
    live = [x for x in scoped if x["n"] in LIVE]
    dead = [x for x in scoped if x["n"] not in LIVE]
    assert len(live) + len(dead) == len(scoped)
    assert not (set(x["n"] for x in live) & set(x["n"] for x in dead))

    lines = [
        "# 全部有效结论一页：活着 / 死掉（262）",
        "",
        f"来源：research/HELPER_TODO.md 打勾结论原文（数字只抄已有结论，未新算）。"
        f"打勾共{len(items)}项；其中策略/方法结论{len(scoped)}项入本页"
        f"（活着{len(live)}、死掉{len(dead)}），"
        f"其余{len(excluded)}项为DAILY/SUMMARY/索引/计数/日历/工作流/纸面记录器等记账与基础设施，不入活/死清单。",
        "口径：活着＝观察/排雷/回避/风险提示/基准/核查结论（正式过线：无，见115/98）；"
        "死掉＝证伪/不采纳/降级/关闭/无可交易超额。被后续项推翻者按最新状态归类并注记。",
        "",
        f"## 活着（{len(live)}）",
        "",
    ]
    for x in live:
        note = f"［{SUPERSEDED[x['n']]}］" if x["n"] in SUPERSEDED else ""
        lines.append(f"- **{x['n']} {short_title(x['title'])}**：{x['concl']}{note} 出处：{source_dir(x)}")
    lines += ["", f"## 死掉（{len(dead)}）", ""]
    for x in dead:
        note = f"［{SUPERSEDED[x['n']]}］" if x["n"] in SUPERSEDED else ""
        lines.append(f"- **{x['n']} {short_title(x['title'])}**：{x['concl']}{note} 出处：{source_dir(x)}")
    lines += [
        "",
        "## 一句话总览",
        "",
        "- 活着的主线只有两条观察级候选：62冷门D+门lag1（2.535x/回撤-21.6%，周t=1.11不显著）与W4涨停次日低开（中心格3.7996x，窄峰、晚段衰减、边际全在竞价价）；其余活着项多为排雷/回避/核查边界，41股权激励草案维持观察（256）。",
        "- 死掉的是大多数方向：公告追买、观察池分流、龙虎榜/尾盘/融资跟随、板块轮动、情绪/日历/宏观/风格择时、打分排雷（四次证伪）、横盘突破等，数字见上表原文。",
        "- 选择校正后无一显著：已试约15000–17366组，62的Bonferroni存活上限N≤50（252），正式过线无。",
        "",
    ]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"checked={len(items)} scoped={len(scoped)} live={len(live)} dead={len(dead)} excluded_bookkeeping={len(excluded)}")
    print("live_ids=" + ",".join(x["n"] for x in live))
    print("dead_ids=" + ",".join(x["n"] for x in dead))
    print(f"wrote {out} lines={len(lines)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
