#!/usr/bin/env python3
"""5631: 按5626协议v1建548/632纸面账本模板(schema+HOLD示例行), 纸面0/30不回填.

5626协议§8台账字段原文: 候选编号、代码、信号日、披露时点、入场日/价、离场日/价、
顺延天数、买卖滑点、跳过或HOLD原因、毛/净收益.
另依5626 §2/§4/§5/§6补: 离场规则、滑点kill线、滑点警告线、状态、计入纸面计数、备注.
不新扫阈值, 不回填历史信号, 示例行不计入. 已存在的账本不覆盖(防抹真实追加行), 只校验.
"""
import csv, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent

SCHEMA = [
    "candidate_id",            # 候选编号 (5626§8)
    "code",                    # 代码
    "signal_date",             # 信号日
    "disclosure_time",         # 披露时点 (632必记, 防开盘后披露前视)
    "entry_date",              # 入场日
    "entry_price",             # 入场价(开盘纸面成交)
    "exit_rule",               # 离场规则 (5626§2 A持5日主判)
    "exit_date",               # 离场日
    "exit_price",              # 离场价(收盘)
    "exit_defer_days",         # 顺延天数(跌停/停牌, 上限60交易日)
    "buy_slippage_pct",        # 买入单边滑点% (参照入场开盘)
    "sell_slippage_pct",       # 卖出单边滑点% (参照离场收盘)
    "slippage_kill_line_pct",  # 滑点kill线% (5626§4 中位单边>0.15降级)
    "slippage_warning_line",   # 滑点警告线 (632专有; 548无既有警告线不新设)
    "skip_or_hold_reason",     # 跳过或HOLD原因
    "status",                  # 状态 HOLD/OPEN/CLOSED/SKIPPED
    "counted_in_paper",        # 计入纸面计数(腿) 0/1; >=30腿且买卖各>=10才判滑点
    "gross_return_pct",        # 毛收益%
    "net_return_pct_cost0p5",  # 净收益%(扣0.5%主判成本)
    "note",                    # 备注
]

EXIT_RULE = "A持5日:入场日为第1日,第5个交易日收盘卖;跌停/停牌/无价顺延至下一可卖日收盘记顺延天数,上限60交易日超限exit_void未核实"

HOLD_ROWS = {
    "548": {
        "candidate_id": "548",
        "code": "", "signal_date": "", "disclosure_time": "",
        "entry_date": "", "entry_price": "",
        "exit_rule": EXIT_RULE,
        "exit_date": "", "exit_price": "", "exit_defer_days": "",
        "buy_slippage_pct": "", "sell_slippage_pct": "",
        "slippage_kill_line_pct": "0.15",
        "slippage_warning_line": "无(548无既有警告线,5626不新设)",
        "skip_or_hold_reason": "HOLD:fin_bs最新pubDate=2026-11-02,新鲜披露源未接通,账本冻结至下一合格窗2027Q1(5626§5);不以旧披露补信号",
        "status": "HOLD", "counted_in_paper": "0",
        "gross_return_pct": "", "net_return_pct_cost0p5": "",
        "note": "示例行(5631模板):纸面0/30,不回填历史信号,不计入计数;真实信号出现后另行append新行,本示例行保留作HOLD留痕",
    },
    "632": {
        "candidate_id": "632",
        "code": "", "signal_date": "", "disclosure_time": "",
        "entry_date": "", "entry_price": "",
        "exit_rule": EXIT_RULE,
        "exit_date": "", "exit_price": "", "exit_defer_days": "",
        "buy_slippage_pct": "", "sell_slippage_pct": "",
        "slippage_kill_line_pct": "0.15",
        "slippage_warning_line": "中位单边>0.035%或仅买入中位>0.070%只标记警告不kill(5626§4)",
        "skip_or_hold_reason": "HOLD:本项未核实当日新信号与公告披露时点,fail-closed不入纸面仓(5626§6);不回填历史信号",
        "status": "HOLD", "counted_in_paper": "0",
        "gross_return_pct": "", "net_return_pct_cost0p5": "",
        "note": "示例行(5631模板):纸面0/30,不回填历史信号,不计入计数;真实信号须记披露时点,若披露在开盘后记不可执行-时点只入信号台账",
    },
}

# 5626协议逐项 -> schema字段 对照
PROTOCOL_MAP = [
    ("§8 候选编号", ["candidate_id"]),
    ("§8 代码", ["code"]),
    ("§8 信号日", ["signal_date"]),
    ("§8 披露时点(632必记/开盘后披露不可执行)", ["disclosure_time"]),
    ("§8 入场日/价(开盘纸面成交,单只1万100股整手)", ["entry_date", "entry_price"]),
    ("§2 离场规则(A持5日主判,顺延上限60)", ["exit_rule"]),
    ("§8 离场日/价", ["exit_date", "exit_price"]),
    ("§8 顺延天数", ["exit_defer_days"]),
    ("§8/§4 买卖滑点(单边,买参照开盘卖参照收盘)", ["buy_slippage_pct", "sell_slippage_pct"]),
    ("§4 滑点kill线(中位单边>0.15%降级)", ["slippage_kill_line_pct"]),
    ("§4 632警告线(>0.035%/买>0.070%只标记)", ["slippage_warning_line"]),
    ("§8 跳过或HOLD原因(fail-closed)", ["skip_or_hold_reason"]),
    ("§5/§6 状态与计入(0/30,>=30腿买卖各>=10才判)", ["status", "counted_in_paper"]),
    ("§4/§8 毛/净收益(净扣0.5%主判成本)", ["gross_return_pct", "net_return_pct_cost0p5"]),
    ("备注(示例行标注/不回填)", ["note"]),
]

def ensure_ledger(tag):
    path = HERE / f"paper_ledger_{tag}.csv"
    if not path.exists():
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=SCHEMA)
            w.writeheader()
            w.writerow(HOLD_ROWS[tag])
    # 已存在不覆盖(防抹真实追加行); 打印行与首建一致以保证复跑output逐字一致
    print(f"{path.name}: ready (schema + HOLD示例行; 已存在则不覆盖只校验)")
    return path

def validate(tag, path):
    with path.open(newline="", encoding="utf-8") as f:
        r = list(csv.DictReader(f))
        header = r[0].keys() if r else []
    # re-read header exactly
    with path.open(newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    assert header == SCHEMA, f"{tag} schema mismatch: {header}"
    counted = sum(int(row["counted_in_paper"]) for row in r)
    hold = [row for row in r if row["status"] == "HOLD"]
    print(f"\n== paper_ledger_{tag}.csv ==")
    print(f"fields({len(header)}): {','.join(header)}")
    print(f"data_rows={len(r)} hold_rows={len(hold)} counted_in_paper_sum={counted} paper_progress={counted}/30")
    for i, row in enumerate(r, 1):
        print(f"row{i}: candidate={row['candidate_id']} code={row['code']!r} signal_date={row['signal_date']!r} "
              f"entry={row['entry_date']!r}/{row['entry_price']!r} status={row['status']} counted={row['counted_in_paper']} "
              f"kill={row['slippage_kill_line_pct']} warning={row['slippage_warning_line']}")
        print(f"  hold_reason={row['skip_or_hold_reason']}")
        print(f"  note={row['note']}")
    # 模板期断言: 恰1行HOLD示例, 计入0, 无回填(代码/信号日/入场价全空)
    assert len(r) == 1 and len(hold) == 1, f"{tag} expected 1 HOLD example row"
    assert counted == 0, f"{tag} counted must be 0 (纸面0/30)"
    row = r[0]
    assert row["candidate_id"] == tag
    assert row["code"] == "" and row["signal_date"] == "" and row["entry_price"] == "", f"{tag} backfill detected"
    assert row["slippage_kill_line_pct"] == "0.15"
    assert "示例行" in row["note"] and "不回填" in row["note"]
    if tag == "548":
        assert "2026-11-02" in row["skip_or_hold_reason"] and "2027Q1" in row["skip_or_hold_reason"]
    if tag == "632":
        assert "0.035" in row["slippage_warning_line"] and "0.070" in row["slippage_warning_line"]
    print(f"{tag} checks: schema_ok=1 hold_ok=1 counted0_ok=1 no_backfill_ok=1 kill_line_ok=1")
    return counted

def main():
    print("5631 548/632纸面账本模板实证 (5626协议v1冻结, 不新扫阈值, formal_pass=0)")
    print("\n== schema字段与5626协议逐项对照 ==")
    covered = []
    for proto, cols in PROTOCOL_MAP:
        print(f"{proto} -> {','.join(cols)}")
        covered += cols
    assert covered == SCHEMA, f"protocol map does not cover schema exactly: {covered} vs {SCHEMA}"
    print(f"protocol_map_coverage: {len(covered)}/{len(SCHEMA)} fields, exact_order_match=1")
    total = 0
    for tag in ("548", "632"):
        total += validate(tag, ensure_ledger(tag))
    print(f"\nTOTAL counted_in_paper={total} (548 0/30 + 632 0/30, 均HOLD, 无历史回填)")
    print("判读门: >=30腿且买卖各>=10腿才判滑点/收益, 此前只记录不下结论(5626§5)")
    print("结论: 两账本schema与5626协议逐项对齐,HOLD示例行就位,纸面仍0/30;formal_pass=0,无新过线,两候选仍纸面候选非正式主线")
    return 0

if __name__ == "__main__":
    sys.exit(main())
