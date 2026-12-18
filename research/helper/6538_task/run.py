#!/usr/bin/env python3
"""6538 评分榜逐日采集接线清单: 只列最小接线, 不改定时任务, 不采集.
账本=6533_task/scoreboard_ledger.csv (首建3行: 12-16在册/12-17缺版/12-18在册)."""

STEPS = [
    "S1 时点: 每个交易日版次日约09:00榜更新后采集(更新时刻以当日实查为准, 未更新不采旧版冒充当日版)",
    "S2 采集: 只读采集当日全榜落盘 score-board-YYYYMMDD.md, 记录采集时刻/T日/行数; 采不到记失败原因不沿用旧版",
    "S3 计算: 按6533口径现算行数/<60/<60主板(600/601/603/605/000/001/002/003)/与上一在册版重叠, 不手填",
    "S4 落行: 单写者经6522日期级守卫append一行到scoreboard_ledger.csv(版次日期唯一, 旧字节精确前缀)",
    "S5 缺版判定: 当日无版=落缺版行(计数留空未核实), 不补采不回填不跨日沿用排除清单",
    "S6 守卫拒绝: 重放/同日改/回填缺版日/未来日/09:00更新前落行五拒绝, 只在副本自测不碰真账本",
    "S7 失败留痕: 采集或落行失败写当日失败行/日志(时刻+原因), 次日不回填, 排除线当日HOLD明说",
    "S8 用途边界: 评分只作排除不作买入信号; 样本版数少不估留存/迁移率, 只报构成",
]

def main():
    lines = []
    lines.append("ledger=research/helper/6533_task/scoreboard_ledger.csv rows=3 (2026-12-16在册/2026-12-17缺版/2026-12-18在册)")
    lines.append("calendar_note=2026-12-19周六/2026-12-20周日非交易日, 12-19起接线首个适用版次日=2026-12-21周一(榜是否更新当日实查, 未核实)")
    for s in STEPS:
        lines.append(f"wiring {s}")
    lines.append("single_writer=one scheduled collector only; manual runs read-only or via same guard")
    lines.append("no_cron_change_in_this_task=True collection_not_run=True")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    open(os.path.join(here, "output.txt"), "w", encoding="utf-8").write(out)
    print(out, end="")

if __name__ == "__main__":
    main()
