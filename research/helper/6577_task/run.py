#!/usr/bin/env python3
"""6577: 548/632 同 code 同日双信号计数口径冻结 + 合成校验。

只定口径, 不跑收益, 不接真实公告源。合成信号仅验证计数/留痕/仓位/去重规则。

冻结口径 (事前定死, 禁事后挑):
R1 双线各自计数: 548 与 632 各有独立信号账本与分母; 同 code 同日两线
   各计 1 笔信号 (信号总数=2), 但独立 code-日 = 1, 不得把同一 code-日
   在合并口径里算成 2 个独立样本。
R2 同日冲突留痕: 同 code 同日两线齐中 -> 必生成 1 行冲突留痕
   (date, code, lines, signal_ids, rule), 留痕缺失即该日合并统计无效。
R3 单票仓位不叠加: 合并资金账本单票上限 = 1.0 单位; 双信号只开 1.0,
   禁 2.0 叠加; 合并归因两线各 0.5 (事前等分, 禁按事后收益分配),
   各线信号账本仍各记 1 笔 (R1), 资金账本只记 1 笔仓位。
R4 不同日不冲突: 同 code 不同日两线信号不生成冲突留痕, 各按本线计数;
   若前仓未平, 后信号只计数不加仓 (单票上限仍 1.0), 记 overlap 不记 conflict。
R5 重复信号去重拒绝: 去重键 = (line, code, signal_date); 同键第二次
   到达一律拒绝 (不论来源 id 是否相同), 保留首条, 生成拒绝留痕,
   计数与仓位均不变。
R6 优先级禁用: 不设 548/632 谁优先; 禁事后按哪条收益好改计数/归因/仓位。
"""
from dataclasses import dataclass, field

SINGLE_TICKET_CAP = 1.0  # 合并资金账本单票上限 (单位)


@dataclass(frozen=True)
class Signal:
    line: str        # "548" | "632"
    code: str
    date: str        # signal_date, YYYY-MM-DD (合成)
    source_id: str


@dataclass
class Ledger:
    accepted: list = field(default_factory=list)          # 已接受信号
    rejected: list = field(default_factory=list)          # 拒绝留痕行 (dict)
    conflicts: list = field(default_factory=list)         # 冲突留痕行 (dict)
    overlaps: list = field(default_factory=list)          # 不同日重叠留痕 (dict)
    position: dict = field(default_factory=dict)          # code -> 仓位单位 (合并资金账本)
    attribution: dict = field(default_factory=dict)       # (line, code, date) -> 归因权重

    def line_count(self, line):
        return sum(1 for s in self.accepted if s.line == line)

    def independent_code_days(self):
        return len({(s.code, s.date) for s in self.accepted})


def process(signals, open_codes=frozenset()):
    """按冻结口径处理信号序列。open_codes: 处理前已持仓的 code 集合。"""
    led = Ledger()
    led.position = {c: SINGLE_TICKET_CAP for c in open_codes}
    seen_keys = set()
    for sig in signals:
        key = (sig.line, sig.code, sig.date)
        # R5 去重拒绝
        if key in seen_keys:
            led.rejected.append({
                "type": "duplicate_rejected", "line": sig.line,
                "code": sig.code, "date": sig.date,
                "source_id": sig.source_id, "rule": "R5_dedup_key_line_code_date",
            })
            continue
        seen_keys.add(key)

        # R2 同日冲突: 已有另一线同 code 同日
        same_day_other = [s for s in led.accepted
                          if s.code == sig.code and s.date == sig.date
                          and s.line != sig.line]
        # R4 不同日重叠: 已有同 code 不同日信号且仓位仍在
        other_day = [s for s in led.accepted
                     if s.code == sig.code and s.date != sig.date]

        led.accepted.append(sig)  # R1 各线各自计数

        if same_day_other:
            lines = sorted({same_day_other[0].line, sig.line})
            ids = sorted([same_day_other[0].source_id, sig.source_id])
            led.conflicts.append({
                "type": "same_code_same_day_dual_signal",
                "date": sig.date, "code": sig.code,
                "lines": "+".join(lines), "signal_ids": ",".join(ids),
                "rule": "R1_each_line_counts_1;R3_position_cap_1.0;attribution_0.5_each",
            })
            # R3 仓位不叠加 + 归因等分 (回改首条归因为 0.5)
            led.position[sig.code] = SINGLE_TICKET_CAP
            for s in same_day_other + [sig]:
                led.attribution[(s.line, s.code, s.date)] = 0.5
        elif other_day or sig.code in open_codes:
            # R4: 不冲突, 只计数不加仓
            led.overlaps.append({
                "type": "different_day_overlap_no_conflict",
                "date": sig.date, "code": sig.code, "line": sig.line,
                "rule": "R4_no_conflict;no_add_position_cap_1.0",
            })
            led.position[sig.code] = SINGLE_TICKET_CAP
            led.attribution[(sig.line, sig.code, sig.date)] = 0.0  # 无新增资金归因
        else:
            led.position[sig.code] = SINGLE_TICKET_CAP
            led.attribution[(sig.line, sig.code, sig.date)] = 1.0
    return led


def main():
    out = []
    checks = []

    def check(name, cond, detail):
        checks.append(cond)
        out.append(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

    # 场景1: 同 code 同日双信号 -> 两线各计1, 独立code-日=1, 冲突留痕1行, 仓位1.0不叠加
    led = process([
        Signal("548", "600001", "2027-04-15", "syn-548-a"),
        Signal("632", "600001", "2027-04-15", "syn-632-a"),
    ])
    check("dual_signal_each_line_counts_1",
          led.line_count("548") == 1 and led.line_count("632") == 1
          and len(led.accepted) == 2 and led.independent_code_days() == 1,
          f"548={led.line_count('548')} 632={led.line_count('632')} "
          f"signals={len(led.accepted)} code_days={led.independent_code_days()}")
    check("conflict_trace_row_generated",
          len(led.conflicts) == 1
          and led.conflicts[0]["code"] == "600001"
          and led.conflicts[0]["lines"] == "548+632",
          f"conflicts={len(led.conflicts)} row={led.conflicts[0] if led.conflicts else None}")
    check("position_not_stacked_single_cap",
          led.position.get("600001") == SINGLE_TICKET_CAP
          and led.attribution[("548", "600001", "2027-04-15")] == 0.5
          and led.attribution[("632", "600001", "2027-04-15")] == 0.5,
          f"position={led.position.get('600001')} cap={SINGLE_TICKET_CAP} "
          f"attr548={led.attribution.get(('548','600001','2027-04-15'))} "
          f"attr632={led.attribution.get(('632','600001','2027-04-15'))}")

    # 场景2: 不同日不冲突 (同 code, 548 在前日, 632 在后日)
    led2 = process([
        Signal("548", "600002", "2027-04-15", "syn-548-b"),
        Signal("632", "600002", "2027-04-20", "syn-632-b"),
    ])
    check("different_day_no_conflict",
          len(led2.conflicts) == 0 and len(led2.overlaps) == 1
          and led2.line_count("548") == 1 and led2.line_count("632") == 1
          and led2.independent_code_days() == 2
          and led2.position.get("600002") == SINGLE_TICKET_CAP,
          f"conflicts={len(led2.conflicts)} overlaps={len(led2.overlaps)} "
          f"code_days={led2.independent_code_days()} position={led2.position.get('600002')}")

    # 场景3: 重复信号去重拒绝 (同线同code同日, 来源id不同也拒绝; 计数/仓位不变)
    led3 = process([
        Signal("548", "600003", "2027-04-15", "syn-548-c1"),
        Signal("548", "600003", "2027-04-15", "syn-548-c2"),
        Signal("632", "600003", "2027-04-15", "syn-632-c1"),
        Signal("632", "600003", "2027-04-15", "syn-632-c1"),  # 完全重复
    ])
    check("duplicate_signal_dedup_rejected",
          led3.line_count("548") == 1 and led3.line_count("632") == 1
          and len(led3.rejected) == 2 and len(led3.conflicts) == 1
          and led3.position.get("600003") == SINGLE_TICKET_CAP,
          f"548={led3.line_count('548')} 632={led3.line_count('632')} "
          f"rejected={len(led3.rejected)} conflicts={len(led3.conflicts)} "
          f"position={led3.position.get('600003')}")

    # 场景4 (附加): 顺序无关 -- 632 先到结果同场景1 (R6 无优先级)
    led4 = process([
        Signal("632", "600001", "2027-04-15", "syn-632-a"),
        Signal("548", "600001", "2027-04-15", "syn-548-a"),
    ])
    check("order_independent_no_priority",
          led4.line_count("548") == 1 and led4.line_count("632") == 1
          and len(led4.conflicts) == 1
          and led4.position.get("600001") == SINGLE_TICKET_CAP,
          f"548={led4.line_count('548')} 632={led4.line_count('632')} "
          f"conflicts={len(led4.conflicts)} position={led4.position.get('600001')}")

    # 场景5 (附加): 不同 code 同日互不影响, 各开 1.0 (上限是单票不是全组合)
    led5 = process([
        Signal("548", "600004", "2027-04-15", "syn-548-d"),
        Signal("632", "600005", "2027-04-15", "syn-632-d"),
    ])
    check("different_code_same_day_independent",
          len(led5.conflicts) == 0
          and led5.position.get("600004") == 1.0
          and led5.position.get("600005") == 1.0,
          f"conflicts={len(led5.conflicts)} positions={led5.position}")

    out.append(f"synthetic_checks={sum(checks)}/{len(checks)}")
    out.append("returns_run=none scope=counting_rules_only")
    out.append("formal_pass=0")
    print("\n".join(out))
    assert all(checks), "synthetic check failed"


if __name__ == "__main__":
    main()
