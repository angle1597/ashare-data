#!/usr/bin/env python3
"""6537 62账本16:40真落行核对标准冻结: 只冻结清单+实查当前账本状态, 不提前落行.
真账本默认 ~/workspace/5611_task/paper_ledger.csv (6527/6532同源), 可用环境变量
PAPER_LEDGER覆盖; 找不到则当前状态未核实, 清单仍冻结. 本脚本从不写真账本."""
import csv, hashlib, io, os
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.environ.get("PAPER_LEDGER", os.path.expanduser("~/workspace/5611_task/paper_ledger.csv"))
EXPECTED_ROW = '2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"'

CHECKLIST = [
    "C1 时点: 核对执行时刻>=2026-12-18 16:40 Asia/Shanghai, 未到只报未到不落行不预判",
    "C2 行存在: 账本含且仅含一行日期=2026-12-18 (append-if-absent, 重复即FAIL)",
    "C3 行内容: 与6532预检行逐字一致(信号日/代码/名称/入场价空白, 是否涨停买不进=未核实, 状态=HOLD_isST_amount缺口)",
    "C4 counted=0: 该行计入纸面计数=0, 全账counted合计仍0, 纸面HOLD 0/30不变",
    "C5 旧字节前缀: 落行前账本字节为落行后精确前缀(旧行零改动), 行数=落行前+1",
    "C6 重放拒绝: 对副本重放2026-12-18行守卫REJECT duplicate_date; 回填2026-12-17 REJECT backfill",
    "C7 缺行不回填: 2026-12-17仍不在账(若在账须单独销账说明来源, 不得默认接受)",
    "C8 判定: C1-C7全过=PASS真落行成立; 任一不过=FAIL写明哪条, 不手工改账救活, 失败入修正队列",
]

def main():
    lines = []
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    lines.append(f"now_shanghai={now:%Y-%m-%d %H:%M:%S} decision_time=2026-12-18 16:40")
    lines.append(f"decision_reached={now >= datetime(2026,12,18,16,40,tzinfo=ZoneInfo('Asia/Shanghai'))}")
    lines.append(f"expected_row={EXPECTED_ROW}")
    if os.path.exists(LEDGER):
        raw = open(LEDGER, "rb").read()
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8"))))
        body = rows[1:]
        dates = [r[0] for r in body]
        lines.append(f"ledger_found=True sha256_16={hashlib.sha256(raw).hexdigest()[:16]} rows={len(body)} last={dates[-1] if dates else 'none'}")
        lines.append(f"counted_sum={sum(int(r[7]) for r in body)}")
        lines.append(f"date_2026-12-17_in_ledger={'2026-12-17' in dates} date_2026-12-18_in_ledger={'2026-12-18' in dates}")
        lines.append("baseline_for_C5=record sha256_16+rows above before 16:40 append; after append old bytes must be exact prefix")
    else:
        lines.append("ledger_found=False current_state=未核实 (checklist still frozen)")
    for c in CHECKLIST:
        lines.append(f"checklist {c}")
    lines.append("action=freeze_only_no_append_no_backfill; verify after 16:40 against C1-C8")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write(out)
    print(out, end="")

if __name__ == "__main__":
    main()
