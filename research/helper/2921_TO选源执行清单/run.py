#!/usr/bin/env python3
"""2921 TO选源硬门执行清单自包含校验。

只校验清单结构（7源×6门=42格、留痕字段、report.md要素），
不抓取外部数据、不接通任一源、不启动纸面、不算收益。
数字只引2916报告（2916引2911/2906），本脚本不新增实测数。
"""
from pathlib import Path
import re
import sys

# S1-S7：2916候选池原样转述；S0新浪已证无字段排除，不在本表。
# special = 该源桌面核对时的源特异关注点（引2916，未核实事项不预设可用）。
SOURCES = [
    ("S1", "local_v2_cache原渠道续供", "turnover（历史字段）",
     "原渠道是否可查明、是否与历史同渠道均未核实；口径风险最低仅为梯队理由，非可用断言"),
    ("S2", "Tushare daily_basic turnover_rate", "turnover_rate",
     "权限/积分与限速边界未核实"),
    ("S3", "BaoStock turn", "turn",
     "接通状态与限速边界未核实"),
    ("S4", "东财push2系换手字段", "换手字段（具体字段名未核实）",
     "有沙箱阻断前科（2916引2911）；重试须先守G5，阻断不绕过"),
    ("S5", "交易所/行情商日线接口换手字段", "换手字段（具体接口未定）",
     "具体接口未定，先定接口再逐门核对；未定接口前各门均为未核实"),
    ("S6", "自算volume/流通股本×100", "自算TO（volume/流通股本×100）",
     "问题转移到逐日流通股本源，该源同样未接通；分母时点须单独核对"),
    ("S7", "伴随isST/amount逐日源", "isST/amount（非TO字段）",
     "不是TO替代源，是与任一TO源绑定的伴随必备项；未通则TO全过也不启动"),
]

# G1-G6：2916选源硬门原样转述。模板占位符 {sid}/{name}/{field}/{special}。
# 每格四要素：核对问题 / 所需证据 / 留痕字段 / 未核实默认判定。
GATES = [
    ("G1", "可得性",
     "{sid}（{name}）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：{special}。",
     "接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→{field}有限）；403/429停并记录。文档宣称不算证据。",
     "source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict",
     "未核实=fail-closed：该源不得进入影子"),
    ("G2", "口径可对齐",
     "{sid}字段「{field}」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：{special}。",
     "字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。",
     "source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict",
     "未核实=fail-closed：口径未查明不得进入影子"),
    ("G3", "重叠段可回补",
     "{sid}能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「{field}」？不能回补的降级理由是否已书面留痕？",
     "重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。",
     "source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict",
     "未核实=fail-closed：无重叠段证据默认不进影子/不启动"),
    ("G4", "时点可留痕",
     "{sid}每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。",
     "拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。",
     "source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict",
     "未核实=fail-closed：无时刻证据该日不过、整轮重新计数"),
    ("G5", "合规纪律",
     "{sid}核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：{special}。",
     "403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。",
     "source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict",
     "未核实/违规=fail-closed：立即停，该源本轮不得继续"),
    ("G6", "伴随同步",
     "与{sid}绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。",
     "S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。",
     "source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict",
     "未核实=fail-closed：S7未通不启动纸面"),
]

# 证据留痕格式模板字段清单：(字段, 含义, 必填条件)
TRACE_FIELDS = [
    ("record_id", "留痕记录唯一编号（源-门-日期-序号）", "每条必填"),
    ("source_id", "S1-S7之一", "每条必填"),
    ("gate_id", "G1-G6之一", "每条必填"),
    ("check_date", "桌面核对日期", "每条必填"),
    ("check_time_asia_shanghai", "核对时刻（Asia/Shanghai，到分钟）", "每条必填"),
    ("checker", "核对执行者", "每条必填"),
    ("question_version", "核对问题版本（本清单2921/2916门定义版本）", "每条必填"),
    ("evidence_type", "证据类型：接通记录/定义原文/原始文件/比对结果/时刻记录/报错记录", "每条必填"),
    ("evidence_path_or_url", "证据文件路径或出处链接", "有证据时必填；无证据写「无」"),
    ("evidence_snapshot_time", "证据存档/快照时刻", "有证据时必填"),
    ("raw_file_path", "原始数据文件路径（只增不改）", "涉及拉取时必填"),
    ("raw_file_hash", "原始文件哈希（防事后改动）", "涉及拉取时必填"),
    ("request_count", "单次/单日请求数", "涉及拉取时必填"),
    ("http_status_or_error_code", "HTTP状态或报错码；403/429单列", "涉及拉取时必填；无报错写「无」"),
    ("fetch_start_time", "拉取开始时刻（Asia/Shanghai）", "涉及拉取时必填"),
    ("fetch_end_time", "拉取结束时刻（Asia/Shanghai）", "涉及拉取时必填"),
    ("file_landing_time", "原始文件落盘时刻（到货判定依据）", "涉及拉取时必填"),
    ("signal_date_s", "信号日s（s=t-1，2916冻结口径）", "影子/时点记录必填"),
    ("trade_date_t", "交易日t（14:30线所在日）", "影子/时点记录必填"),
    ("coverage_funnel", "覆盖漏斗：宇宙3446→有行→volume>0→TO有限（S7同漏斗）", "覆盖类证据必填"),
    ("field_name", "核对字段名（如turnover_rate/turn/isST/amount）", "口径类证据必填"),
    ("definition_source", "字段定义原文出处", "G2必填"),
    ("unit", "单位（百分数/小数，未查明写未核实）", "G2必填"),
    ("denominator_definition", "分母/流通股本定义（未查明写未核实）", "G2必填"),
    ("overlap_range", "重叠段区间（2026-12-01..08，引2916）", "G3必填"),
    ("rel_diff_gt1pct_ratio", "重叠段逐股相对差>1%占比", "G3必填"),
    ("verdict", "判定：pass/fail/unverified（三选一）", "每条必填"),
    ("unverified_reason", "未核实原因（verdict=unverified时）", "未核实时必填"),
    ("next_action", "下一步：补证据/换源/停/进影子（须六门全pass）", "每条必填"),
    ("reviewer", "复核者（与checker分开时填）", "复核时必填"),
    ("freeze_version", "通过线/判据冻结版本（2916建议值，抓取前冻结）", "每条必填"),
]

# 梯队执行顺序（2916：仅流程优先级、非可用性断言）；S7为绑定伴随项、不入梯队。
TIERS = [
    ("第一梯队", ["S1"]),
    ("第二梯队", ["S2", "S3"]),
    ("第三梯队", ["S5"]),
    ("第四梯队", ["S6"]),
    ("第五梯队", ["S4"]),
]
BOUND_COMPANION = "S7"


def build_cells():
    """生成42格：每格 dict(source, gate, question, evidence, trace_fields, default)。"""
    cells = []
    for sid, name, field, special in SOURCES:
        for gid, gname, q, ev, tf, default in GATES:
            fmt = dict(sid=sid, name=name, field=field, special=special)
            cells.append({
                "source": sid, "source_name": name,
                "gate": gid, "gate_name": gname,
                "question": q.format(**fmt),
                "evidence": ev.format(**fmt),
                "trace_fields": tf,
                "default": default,
            })
    return cells


def main():
    cells = build_cells()
    keys = [(c["source"], c["gate"]) for c in cells]
    assert len(SOURCES) == 7, len(SOURCES)
    assert len(GATES) == 6, len(GATES)
    assert len(cells) == 42, len(cells)
    assert len(set(keys)) == 42, "42格不得重复/缺格"
    for c in cells:
        for part in ("question", "evidence", "trace_fields", "default"):
            assert c[part].strip(), (c["source"], c["gate"], part)
        assert "fail-closed" in c["default"], (c["source"], c["gate"])
    trace_names = [f[0] for f in TRACE_FIELDS]
    assert len(trace_names) == len(set(trace_names)), "留痕字段不得重复"
    for name, meaning, required in TRACE_FIELDS:
        assert name.strip() and meaning.strip() and required.strip(), name
    tier_sources = [s for _, ss in TIERS for s in ss]
    assert sorted(tier_sources) == ["S1", "S2", "S3", "S4", "S5", "S6"], tier_sources
    assert BOUND_COMPANION == "S7"

    # report.md 要素校验（与脚本同目录；推送后路径不变）
    report = Path(__file__).resolve().parent / "report.md"
    assert report.exists(), f"report.md缺失: {report}"
    text = report.read_text(encoding="utf-8")
    rows = re.findall(r"^\| (S[1-7]) \| (G[1-6]) \|", text, flags=re.M)
    assert len(rows) == 42 and len(set(rows)) == 42, f"report核对表行数={len(rows)}"
    for marker in ("P2固定表", "formal_pass=0", "fail-closed",
                   "python research/helper/2921_TO选源执行清单/run.py",
                   "证据留痕格式", "梯队执行顺序"):
        assert marker in text, f"report缺要素: {marker}"
    for field in trace_names:
        assert field in text, f"report缺留痕字段: {field}"

    print("task=2921_TO选源执行清单")
    print(f"sources={len(SOURCES)}")
    print(f"gates={len(GATES)}")
    print(f"cells={len(cells)}")
    print(f"report_table_rows={len(rows)}")
    print(f"trace_fields={len(TRACE_FIELDS)}")
    print("tiers=" + ">".join("+".join(ss) for _, ss in TIERS) + f" (bound:{BOUND_COMPANION})")
    print("verified_usable_sources=0")
    print("shadow_started=0")
    print("paper_started=0")
    print("formal_pass=0")
    print("check=OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
