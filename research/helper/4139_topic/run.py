#!/usr/bin/env python3
"""4139 评分板排除记录实跑（续）（按4107预注册口径，模板承4088/4067）。

口径（4107冻结）：仅首板进分母；首板评分严格<60排除（=60保留），阈值60不扫邻域；
缺分标未核实不计排除/保留；非首板忽略；陈旧板（板版本日期≠记录日）整行未核实；
评分只作排除、禁用作买入信号/排序选股；421本地代理评分禁用冒充真实板分。
实跑输入：同目录 board_YYYY-MM-DD.json（浏览器只读取板后落盘，格式
{"board_version_time": "2026-12-15 09:05", "rows": [{"code","name","score","is_first_board"}]}）。
输入缺失/不可核实 -> fail-closed，整行标「未核实」，不造数、不拿旧板顶替。
"""
import glob
import json
import os
import sys
from dataclasses import dataclass, field

THRESHOLD = 60.0
RECORD_DATE = "2026-12-15"
FIELDS = ["日期", "时段", "板版本时间", "数据状态", "首板数", "<60排除数", "保留数",
          "缺分未核实数", "排除占比", "排除名单(代码:评分)", "次日结果(待填)"]
NEXT_DAY_FIELDS = ["次日涨跌幅%", "次日是否封板", "次日开盘涨幅%", "备注"]


@dataclass
class BoardRow:
    code: str
    name: str
    score: float | None
    is_first_board: bool


@dataclass
class DailyRecord:
    date: str
    board_version_time: str
    rows: list = field(default_factory=list)

    def summarize(self) -> dict:
        if self.board_version_time == "未核实" or \
                not self.board_version_time.startswith(self.date):
            return {"日期": self.date, "时段": "续跑", "板版本时间": self.board_version_time,
                    "数据状态": "未核实", "首板数": "未核实", "<60排除数": "未核实",
                    "保留数": "未核实", "缺分未核实数": "未核实", "排除占比": "未核实",
                    "排除名单(代码:评分)": "未核实", "次日结果(待填)": "待填"}
        first = [r for r in self.rows if r.is_first_board]
        codes = [r.code for r in first]
        assert len(codes) == len(set(codes)), f"同日首板代码重复: {codes}"
        excluded = [r for r in first if r.score is not None and r.score < THRESHOLD]
        kept = [r for r in first if r.score is not None and r.score >= THRESHOLD]
        missing = [r for r in first if r.score is None]
        assert len(first) == len(excluded) + len(kept) + len(missing), "计数不平"
        return {
            "日期": self.date, "时段": "续跑", "板版本时间": self.board_version_time,
            "数据状态": "已核实" if not missing else "部分未核实(缺分)",
            "首板数": len(first), "<60排除数": len(excluded),
            "保留数": len(kept), "缺分未核实数": len(missing),
            "排除占比": (f"{len(excluded)/len(first):.1%}" if first else "未核实(首板0)"),
            "排除名单(代码:评分)": ";".join(f"{r.code}:{r.score:g}" for r in excluded) or "无",
            "次日结果(待填)": "待填:" + "/".join(NEXT_DAY_FIELDS),
        }


def render(records):
    lines = ["| " + " | ".join(FIELDS) + " |", "|" + "---|" * len(FIELDS)]
    for rec in records:
        s = rec.summarize()
        lines.append("| " + " | ".join(str(s[f]) for f in FIELDS) + " |")
    return "\n".join(lines)


def load_board(path):
    """返回 (DailyRecord, 漏斗说明)。任何一步不可核实都 fail-closed。"""
    if not os.path.exists(path):
        return DailyRecord(RECORD_DATE, "未核实", []), \
            f"输入文件不存在: {os.path.basename(path)}（今日板未取/未落盘）"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rows = [BoardRow(str(r["code"]), str(r.get("name", "")),
                         None if r.get("score") is None else float(r["score"]),
                         bool(r["is_first_board"])) for r in data["rows"]]
        version = str(data["board_version_time"])
    except Exception as e:  # 解析失败不猜，整行未核实
        return DailyRecord(RECORD_DATE, "未核实", []), f"输入解析失败: {e!r}"
    return DailyRecord(RECORD_DATE, version, rows), \
        f"输入行数={len(rows)} 板版本时间={version}"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    board_path = sys.argv[1] if len(sys.argv) > 1 else \
        os.path.join(here, f"board_{RECORD_DATE}.json")
    record, funnel = load_board(board_path)
    s = record.summarize()

    # 4134 核实延续：本地真实评分板历史候选（剔除代理产物与爬虫草稿）
    ws = os.path.expanduser("~/workspace")
    patterns = [f"{ws}/board_*.json", f"{ws}/*/board_*.json",
                f"{ws}/*score*board*.csv", f"{ws}/*评分板*.csv", f"{ws}/*评分板*.json"]
    found = sorted({p for pat in patterns for p in glob.glob(pat)
                    if "18w-work" not in p and ".crawl-tmp" not in p})
    o4134 = f"{ws}/4134_task/output.txt"
    s4134 = open(o4134).read() if os.path.exists(o4134) else ""

    print(f"4139 评分板排除记录实跑（续） 记录日={RECORD_DATE} 时段=续跑")
    print(f"口径(4107预注册): 仅首板进分母; 评分<{THRESHOLD:g}排除(=60保留,阈值冻结不扫); "
          "缺分标未核实不计排除/保留; 非首板忽略; 陈旧板整行未核实; "
          "评分只作排除禁用作买入信号; 421代理评分禁用冒充")
    print(f"漏斗: {funnel}")
    print(f"漏斗: 本地真实评分板历史文件候选={len(found)}")
    for p in found:
        print("  FOUND", p)
    print(f"4134核实: output存在={os.path.exists(o4134)} "
          f"含'真实积累仍0日'={'真实积累仍0日' in s4134} "
          f"含'无可核实当日数据'={'无可核实当日数据' in s4134}")
    print()
    print("## 续跑排除记录（4067/4088模板字段+时段）")
    print(render([record]))
    print()
    if s["数据状态"] == "未核实":
        print("结果: 今日评分板无可核实当日数据, fail-closed整行未核实, 无计数不造数; "
              "真实积累仍0日; formal_pass=0")
    else:
        print(f"结果: 首板{s['首板数']} 排除{s['<60排除数']} 保留{s['保留数']} "
              f"缺分{s['缺分未核实数']} 排除占比{s['排除占比']}; 次日结果待次日填; formal_pass=0")
    print("TRIALS configs=0 (单日记录无参数扫描; 阈值60为4107预注册冻结)")


if __name__ == "__main__":
    main()
