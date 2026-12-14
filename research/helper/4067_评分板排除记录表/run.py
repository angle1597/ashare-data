#!/usr/bin/env python3
"""4067 评分板排除过滤纸面记录表：模板 + 校验干跑。

口径（来自评分板复制结论，背景给定）：
- 评分只作排除过滤，禁用作买入信号（>=65池hold-5中位0.25x、0/5）；
- E-tier净均值-2.38%、避开首板评分<60有数据支持。
本脚本只建逐日记录模板并用合成用例干跑校验，不取真实当日板、不造数。
真实当日板未取时一律标「未核实」。
"""
from dataclasses import dataclass, field

THRESHOLD = 60.0  # 首板评分 < 60 排除；=60 保留（严格小于）

# 逐日记录表字段（固定顺序，逐日追加一行；排除名单为子表/分号分隔）
FIELDS = ["日期", "板版本时间", "数据状态", "首板数", "<60排除数", "保留数",
          "缺分未核实数", "排除占比", "排除名单(代码:评分)", "次日结果(待填)"]
# 次日结果待填子字段：次日才填，当日留空，禁止当日预填/回填改写当日行
NEXT_DAY_FIELDS = ["次日涨跌幅%", "次日是否封板", "次日开盘涨幅%", "备注"]


@dataclass
class BoardRow:
    code: str
    name: str
    score: float | None   # None = 板上缺分，标未核实，不计入排除也不计入保留
    is_first_board: bool  # 仅首板进分母；非首板整行忽略（不论评分多低）


@dataclass
class DailyRecord:
    date: str             # YYYY-MM-DD，记录日
    board_version_time: str  # 板版本时间，如 2026-12-15 09:05；取不到写「未核实」
    rows: list = field(default_factory=list)

    def summarize(self) -> dict:
        # 陈旧板拦截：板版本日期 != 记录日 -> 未核实，不产出计数（不拿旧板选/排除）
        if self.board_version_time == "未核实" or \
                not self.board_version_time.startswith(self.date):
            return {"日期": self.date, "板版本时间": self.board_version_time,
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
            "日期": self.date, "板版本时间": self.board_version_time,
            "数据状态": "已核实" if not missing else "部分未核实(缺分)",
            "首板数": len(first), "<60排除数": len(excluded),
            "保留数": len(kept), "缺分未核实数": len(missing),
            "排除占比": (f"{len(excluded)/len(first):.1%}" if first else "未核实(首板0)"),
            "排除名单(代码:评分)": ";".join(f"{r.code}:{r.score:g}" for r in excluded) or "无",
            "次日结果(待填)": "待填:" + "/".join(NEXT_DAY_FIELDS),
        }


def render(records):
    lines = ["| " + " | ".join(FIELDS) + " |",
             "|" + "---|" * len(FIELDS)]
    for rec in records:
        s = rec.summarize()
        lines.append("| " + " | ".join(str(s[f]) for f in FIELDS) + " |")
    return "\n".join(lines)


def main():
    # ---- 合成干跑用例（非真实数据，代码为占位）----
    # 用例1：6首板(72.5/65/60/59.9/45/缺分) + 1非首板30分(应忽略)
    case1 = DailyRecord("2026-01-05", "2026-01-05 09:05", [
        BoardRow("SYN001", "合成甲", 72.5, True), BoardRow("SYN002", "合成乙", 65, True),
        BoardRow("SYN003", "合成丙", 60, True),    # =60 保留，验严格小于
        BoardRow("SYN004", "合成丁", 59.9, True),  # <60 排除
        BoardRow("SYN005", "合成戊", 45, True),    # <60 排除
        BoardRow("SYN006", "合成己", None, True),  # 缺分未核实
        BoardRow("SYN007", "合成庚", 30, False),   # 非首板，忽略
    ])
    s1 = case1.summarize()
    assert (s1["首板数"], s1["<60排除数"], s1["保留数"], s1["缺分未核实数"]) == (6, 2, 3, 1), s1
    assert s1["排除名单(代码:评分)"] == "SYN004:59.9;SYN005:45", s1

    # 用例2：全<60
    case2 = DailyRecord("2026-01-06", "2026-01-06 09:03", [
        BoardRow("SYN101", "合成辛", 50, True), BoardRow("SYN102", "合成壬", 59, True)])
    s2 = case2.summarize()
    assert (s2["首板数"], s2["<60排除数"], s2["排除占比"]) == (2, 2, "100.0%"), s2

    # 用例3：首板0（占比不除零，标未核实）
    s3 = DailyRecord("2026-01-07", "2026-01-07 09:04", []).summarize()
    assert s3["首板数"] == 0 and "未核实" in s3["排除占比"], s3

    # 用例4：陈旧板（板版本为前一日）-> 整行未核实，不产出计数
    s4 = DailyRecord("2026-01-08", "2026-01-07 09:05",
                     [BoardRow("SYN201", "合成癸", 40, True)]).summarize()
    assert s4["数据状态"] == "未核实" and s4["<60排除数"] == "未核实", s4

    # 用例5：同日首板代码重复 -> 报错拦截
    try:
        DailyRecord("2026-01-09", "2026-01-09 09:05", [
            BoardRow("SYN301", "合成子", 70, True),
            BoardRow("SYN301", "合成子", 55, True)]).summarize()
        raise SystemExit("FAIL: 重复代码未拦截")
    except AssertionError:
        pass

    # 真实今日行：本项未取当日板（无浏览器取板），标未核实，不造数
    today = DailyRecord("2026-12-15", "未核实", [])

    print("4067 评分板排除过滤纸面记录表 干跑")
    print(f"口径: 仅首板进分母; 评分<{THRESHOLD:g}排除(=60保留); 缺分标未核实不计排除/保留; "
          "非首板忽略; 陈旧板整行未核实; 评分禁用作买入信号")
    print()
    print("## 合成干跑（占位代码，非真实数据）")
    print(render([case1, case2,
                  DailyRecord("2026-01-07", "2026-01-07 09:04", []),
                  DailyRecord("2026-01-08", "2026-01-07 09:05",
                              [BoardRow("SYN201", "合成癸", 40, True)])]))
    print()
    print("## 真实逐日记录（自今日起逐日追加；次日结果次日填）")
    print(render([today]))
    print()
    print("校验: 用例1计数6=排除2+保留3+缺分1 OK; =60保留 OK; 非首板忽略 OK; "
          "全<60占比100% OK; 首板0不除零 OK; 陈旧板拦截 OK; 重复代码拦截 OK")
    print("真实今日板: 未取, 未核实, 无计数; formal_pass=0")


if __name__ == "__main__":
    main()
