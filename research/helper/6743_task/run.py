#!/usr/bin/env python3
"""6743 周末静默清单: 生成/校验静默线与 12-21 判定点时序表。

只排表, 不判定、不联网、不读行情。输入事实来自主控背景 (2026-12-18 18:17),
未在本脚本内复核的数字在 report.md 中标注来源。
"""
from datetime import date
from pathlib import Path

# 周末静默线: (检查项, 周末动作, 理由, 恢复点)
SILENCE = [
    ("评分榜新鲜度", "不逐轮查", "周末无新版, 查到的只能是 12-18 旧版, stale 不可用", "12-21 09:05"),
    ("竞价 aucseries 积累", "不查积累数", "无开盘段, 积累停在 1/20 (12-17 开盘段; 12-18 收盘段缺失)", "12-21 09:25"),
    ("isST 三证/缺口复查", "不重复计数", "无新交易日行, 缺口 25526 行不会因复查变化", "12-21 16:40 前"),
    ("62/548/632 纸面落行", "不落行、不重判", "纸面 HOLD 0/30, 无新行可落, 空行不回填", "12-21 16:40"),
    ("W4 原式 16 只重算", "不重算", "输入不变, 重算只会得到同一名单", "12-21 09:25"),
    ("09:27/09:32 纸面判定", "不触发", "非交易日无判定点", "12-21 09:27/09:32"),
    ("fetch-daily 18:30 判定", "今晚收口后不重判", "6712/6725 今晚收口, 结论周末不逐轮复议", "有新事件才打破"),
    ("16:40/16:45 收盘核对", "不跑", "无收盘、无日线增量", "12-21 16:40/16:45"),
]

# 打破静默条件: (触发, 动作)
BREAKS = [
    ("403/429 新事件", "记录并停, 不绕过、不重试风暴; 无新数据不提交"),
    ("资产异常 (文件消失/行数倒退/无对应提交的 sha 变化)", "单次核实并记录, 不自动修复、不回填"),
    ("周末意外新数据落盘 (新交易日行/新版评分榜)", "单次核实来源与日期, 不提前判定, 留到 12-21 对应时点"),
    ("cron 失败告警/仓库推送失败", "记录原因一次, 不逐轮重试"),
    ("用户新指令", "按新指令执行, 静默线让位"),
    ("安全/令牌事件", "立即记录并上报主控, 不在仓库写任何令牌"),
]

# 12-21 判定点时序 (6713 四线 + 6728 七时点合并): (时点, 判定点, 输入, 判定/输出, fail-closed)
SCHEDULE = [
    ("09:05", "评分榜采集", "当日新版评分榜", "新版才入排除名单; 只作排除不作买入信号", "stale/缺版整日弃用, 不拿旧版凑"),
    ("09:25", "竞价第3日 + W4 原式 16 只", "竞价开盘段、W4 原式名单", "核 aucseries 是否新增开盘段; W4 仅观察/纸面", "竞价段缺失记缺失, 不补造; 12-18 收盘段缺失不回填"),
    ("09:27", "听风纸面判定", "竞价结果、排除名单", "纸面一票或空仓, 一句话结论", "输入不全则纸面空仓"),
    ("09:32", "强制纸面判定", "前10日涨幅榜、排除名单", "按既有强制规则纸面一票或空仓, 写明退出规则", "触发既有空仓护栏则空仓, 不顺延凑票"),
    ("16:40前", "isST 三证 (前置门)", "isST 三项证据", "三证齐才放行 62 落行判定", "任一证缺失则 HOLD, 不猜、不以当前 ST 名删历史"),
    ("16:40", "62 落行判定", "isST 三证结论、当日日线行", "三证齐才落行并计数; 548/632 同步核对", "不齐则继续 HOLD 0/30, 空行不回填"),
    ("16:45", "收盘核对", "日线增量、auc 收盘段、isST 缺口", "核对增量行数与缺口变化, 记录当日结论", "增量缺失/403/429 记原因并停, 不重试风暴"),
]


def main() -> None:
    assert date(2026, 12, 19).weekday() == 5, "12-19 应为周六"
    assert date(2026, 12, 20).weekday() == 6, "12-20 应为周日"
    assert date(2026, 12, 21).weekday() == 0, "12-21 应为周一"
    assert len(SCHEDULE) == 7, f"判定点应为 7, 实际 {len(SCHEDULE)}"
    clock = [s[0] for s in SCHEDULE if len(s[0]) == 5 and s[0][2] == ":"]
    assert clock == sorted(clock), f"时点未排序: {clock}"
    assert len(SILENCE) >= 8 and len(BREAKS) >= 6

    print("6743 周末静默清单 (2026-12-19 周六 / 12-20 周日, 无交易日判定点)")
    print(f"formal_pass=0  静默项={len(SILENCE)}  打破静默条件={len(BREAKS)}  12-21判定点={len(SCHEDULE)}")
    print()
    print("== 周末静默线 ==")
    for item, action, reason, resume in SILENCE:
        print(f"- {item}: {action}; 理由={reason}; 恢复={resume}")
    print()
    print("== 打破静默条件 ==")
    for trigger, action in BREAKS:
        print(f"- {trigger}: {action}")
    print()
    print("== 2026-12-21 (周一) 判定点时序表 ==")
    for when, point, inp, verdict, fail_closed in SCHEDULE:
        print(f"- {when} {point}: 输入={inp}; 判定={verdict}; fail-closed={fail_closed}")

    report = Path(__file__).with_name("report.md")
    if report.exists():
        text = report.read_text(encoding="utf-8")
        for when, point, *_ in SCHEDULE:
            assert when in text and point.split(" (")[0] in text, f"report.md 缺 {when} {point}"
        assert "formal_pass=0" in text, "report.md 缺 formal_pass=0"
        print()
        print("校验: report.md 含全部 7 判定点与 formal_pass=0, 时点有序, 周末日期正确")


if __name__ == "__main__":
    main()
