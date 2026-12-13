#!/usr/bin/env python3
"""2240: C5人工裁决落记格式规格校验器（只规格不下单）。

依据（2235 report.md 原文，gh_pat get-file 核实，sha 34f506cd）:
- 2213: (C1&C2&C3&C4) 或 C5人工裁决落记；解除后须重判、不自动落GO。
- 2223: (C1&C2&C3&C4&C6) 或 (C5&C6)；C5未明示豁免C6时不豁免。
- 2233: 门一且STOP七位全齐 -> REJUDGE_ONLY（不自动GO/不入S9）；否则 NO_GO+STOP。
- 2235 未核实缺口: C5落记格式/落点/范围/逐项豁免明示要求均未规定；
  未逐项明示所豁免缺项不得默认全豁免。本项只定格式规格，不产生C5=1。

校验语义:
- 必填字段缺失/空白/占位/类型错/取值非法 -> 落记 INVALID，须重新裁决落记（无效重演），
  不得默认补齐、不得事后口头补字段。
- 落记有效也只把C5置为可用替代分支：仍须C6=1且STOP七位全齐，且每个实际缺失的
  Ci被逐项明示豁免，才进 REJUDGE_ONLY；永不输出 GO/S9/下单。
- 无效落记不阻断主路径：C1-C4&C6&STOP全齐时仍可经主路径进 REJUDGE_ONLY，
  但落记本身仍标 INVALID。
纯本地构造枚举，不联网、不下单、不动真钱。
"""
import copy
import itertools
import json
from datetime import datetime, timezone

# ---- 规格: 必填字段 ----
REQUIRED_FIELDS = [
    "record_id",          # 落记唯一编号（非空字符串）
    "applies_to",         # 裁决对象/判据版本，须与重演时预期一致
    "state_snapshot",     # 裁决时状态快照 {C1..C4,C6,STOP[7]}，须与重演状态一致
    "per_item_exemption", # 逐项豁免明示 {C1..C4: EXEMPT|NOT_EXEMPT}，恰四键
    "adjudicator",        # 裁决人姓名（具名真人；占位词无效；授权名单未核实）
    "adjudicator_role",   # 裁决人角色/身份说明（非空）
    "adjudicated_at",     # 裁决时刻 ISO8601 且带时区偏移
    "snapshot_at",        # 状态快照时刻 ISO8601 带时区，<= adjudicated_at
    "c6_relation",        # 与C6关系，须恰为 NOT_EXEMPT_C6_STILL_REQUIRED
    "stop_relation",      # 与STOP关系，须恰为 NOT_EXEMPT_STOP_STILL_REQUIRED
    "reason",             # 裁决理由（非空）
    "conclusion_cap",     # 结论上限，须恰为 REJUDGE_ONLY_NOT_GO_NOT_S9
]
EXPECTED_APPLIES_TO = "2233_two_gate_C5"  # 本规格示例对象标识；实际落记须写明其对象
C6_OK = "NOT_EXEMPT_C6_STILL_REQUIRED"
STOP_OK = "NOT_EXEMPT_STOP_STILL_REQUIRED"
CAP_OK = "REJUDGE_ONLY_NOT_GO_NOT_S9"
PLACEHOLDERS = {"", "tbd", "todo", "unknown", "n/a", "待定", "未核实", "未知", "-", "null", "none"}
REPLAY_NOW = datetime(2026, 12, 14, 5, 0, tzinfo=timezone.utc)  # 重演时刻（构造）


def parse_ts(v):
    if not isinstance(v, str) or not v.strip():
        return None
    try:
        dt = datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:  # 无时区偏移 -> 无效（时刻不可重演对齐）
        return None
    return dt


def is_nonempty_str(v):
    return isinstance(v, str) and v.strip().lower() not in PLACEHOLDERS and bool(v.strip())


def validate_record(rec, state, expected_applies_to=EXPECTED_APPLIES_TO, replay_now=REPLAY_NOW):
    """返回 (record_valid: bool, errors: list[str])。state={C1..C4,C6,STOP:[7个0/1]}"""
    errs = []
    if not isinstance(rec, dict):
        return False, ["record_not_object"]
    for f in REQUIRED_FIELDS:
        if f not in rec or rec[f] is None:
            errs.append(f"missing_field:{f}")
    if errs:
        return False, errs
    if not is_nonempty_str(rec["record_id"]):
        errs.append("bad:record_id")
    if rec["applies_to"] != expected_applies_to:
        errs.append("bad:applies_to_mismatch")
    # 状态快照：结构 + 与重演状态一致（不一致=陈旧落记，须重演）
    snap = rec["state_snapshot"]
    if not isinstance(snap, dict) or set(snap) != {"C1", "C2", "C3", "C4", "C6", "STOP"}:
        errs.append("bad:state_snapshot_keys")
    else:
        if any(snap[k] not in (0, 1) for k in ("C1", "C2", "C3", "C4", "C6")):
            errs.append("bad:state_snapshot_bits")
        if (not isinstance(snap["STOP"], list) or len(snap["STOP"]) != 7
                or any(b not in (0, 1) for b in snap["STOP"])):
            errs.append("bad:state_snapshot_stop")
        elif snap != state:
            errs.append("stale:state_snapshot_mismatch_replay_required")
    # 逐项豁免明示：恰C1-C4四键，值恰为EXEMPT/NOT_EXEMPT；多键（含C6/STOP）即试图越界豁免
    pie = rec["per_item_exemption"]
    if not isinstance(pie, dict) or set(pie) != {"C1", "C2", "C3", "C4"}:
        errs.append("bad:per_item_exemption_keys_must_be_exactly_C1_C4")
    elif any(v not in ("EXEMPT", "NOT_EXEMPT") for v in pie.values()):
        errs.append("bad:per_item_exemption_value_ambiguous")
    if not is_nonempty_str(rec["adjudicator"]):
        errs.append("bad:adjudicator_unnamed_or_placeholder")
    if not is_nonempty_str(rec["adjudicator_role"]):
        errs.append("bad:adjudicator_role")
    adj_at, snap_at = parse_ts(rec["adjudicated_at"]), parse_ts(rec["snapshot_at"])
    if adj_at is None:
        errs.append("bad:adjudicated_at_not_iso8601_with_tz")
    if snap_at is None:
        errs.append("bad:snapshot_at_not_iso8601_with_tz")
    if adj_at and snap_at and adj_at < snap_at:
        errs.append("bad:adjudicated_before_snapshot")
    if adj_at and adj_at > replay_now:
        errs.append("bad:adjudicated_at_in_future")
    if rec["c6_relation"] != C6_OK:
        errs.append("bad:c6_relation_must_state_not_exempt")
    if rec["stop_relation"] != STOP_OK:
        errs.append("bad:stop_relation_must_state_not_exempt")
    if not is_nonempty_str(rec["reason"]):
        errs.append("bad:reason_empty")
    if rec["conclusion_cap"] != CAP_OK:
        errs.append("bad:conclusion_cap_must_be_rejudge_only")
    return (not errs), errs


def gate_outcome(rec, state):
    """返回 (outcome, record_valid, errors)。outcome ∈ {REJUDGE_ONLY, NO_GO+STOP}，永不GO。"""
    valid, errs = validate_record(rec, state)
    main_path = all(state[k] == 1 for k in ("C1", "C2", "C3", "C4", "C6")) and all(state["STOP"])
    c5_path = False
    if valid:
        pie = rec["per_item_exemption"]
        covered = all(state[k] == 1 or pie[k] == "EXEMPT" for k in ("C1", "C2", "C3", "C4"))
        c5_path = covered and state["C6"] == 1 and all(state["STOP"])
    return ("REJUDGE_ONLY" if (main_path or c5_path) else "NO_GO+STOP"), valid, errs


def make_record(state, pie=None):
    return {
        "record_id": "C5-EXAMPLE-0001",
        "applies_to": EXPECTED_APPLIES_TO,
        "state_snapshot": copy.deepcopy(state),
        "per_item_exemption": pie or {k: "EXEMPT" for k in ("C1", "C2", "C3", "C4")},
        "adjudicator": "示例裁决人甲",  # 构造示例，非真实落记
        "adjudicator_role": "示例角色（构造）",
        "adjudicated_at": "2026-12-14T04:30:00+08:00",
        "snapshot_at": "2026-12-14T04:00:00+08:00",
        "c6_relation": C6_OK,
        "stop_relation": STOP_OK,
        "reason": "构造示例理由：逐项明示豁免C1-C4缺项，仅进重判。",
        "conclusion_cap": CAP_OK,
    }


CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond), detail))
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")


def main():
    print("== 2240 C5人工裁决落记格式规格：真实枚举校验 ==")
    print(f"必填字段({len(REQUIRED_FIELDS)}): {REQUIRED_FIELDS}")

    # 基准：最深绕过组 000011（C1-C4全缺、C6齐、STOP全齐）+ 齐全落记 -> 仅重判
    deep = {"C1": 0, "C2": 0, "C3": 0, "C4": 0, "C6": 1, "STOP": [1] * 7}
    out, valid, errs = gate_outcome(make_record(deep), deep)
    check("complete_record_deepest_bypass_only_rejudge",
          valid and out == "REJUDGE_ONLY", f"valid={valid} outcome={out} errs={errs}")

    # 1) 逐一缺失必填字段 -> 无效 + NO_GO+STOP（缺字段无效重演）
    for f in REQUIRED_FIELDS:
        rec = make_record(deep); del rec[f]
        out, valid, errs = gate_outcome(rec, deep)
        check(f"missing_field_invalid:{f}", not valid and out == "NO_GO+STOP", f"errors={errs}")
    # 逐一置空/None -> 无效
    for f in REQUIRED_FIELDS:
        for bad in (None, "", "   "):
            rec = make_record(deep); rec[f] = bad
            _, valid, _ = gate_outcome(rec, deep)
            if valid:
                check(f"blank_field_invalid:{f}={bad!r}", False)
    check("blank_or_none_any_required_field_invalid",
          all(not gate_outcome({**make_record(deep), f: bad}, deep)[1]
              for f in REQUIRED_FIELDS for bad in (None, "", "   ")),
          f"cases={len(REQUIRED_FIELDS)*3}")

    # 2) 逐项豁免明示：缺任一键/多键(含C6,STOP)/含糊值 -> 无效；缺项标NOT_EXEMPT -> 不覆盖
    for k in ("C1", "C2", "C3", "C4"):
        pie = {x: "EXEMPT" for x in ("C1", "C2", "C3", "C4")}; del pie[k]
        out, valid, _ = gate_outcome(make_record(deep, pie), deep)
        check(f"per_item_missing_key_invalid:{k}", not valid and out == "NO_GO+STOP")
    for extra in ("C5", "C6", "STOP"):
        pie = {x: "EXEMPT" for x in ("C1", "C2", "C3", "C4")}; pie[extra] = "EXEMPT"
        out, valid, _ = gate_outcome(make_record(deep, pie), deep)
        check(f"per_item_extra_key_invalid:{extra}", not valid and out == "NO_GO+STOP")
    for badv in ("豁免", "yes", "ALL", "", None, True):
        pie = {x: "EXEMPT" for x in ("C1", "C2", "C3", "C4")}; pie["C2"] = badv
        _, valid, _ = gate_outcome(make_record(deep, pie), deep)
        check(f"per_item_ambiguous_value_invalid:{badv!r}", not valid)
    for k in ("C1", "C2", "C3", "C4"):
        pie = {x: "EXEMPT" for x in ("C1", "C2", "C3", "C4")}; pie[k] = "NOT_EXEMPT"
        out, valid, _ = gate_outcome(make_record(deep, pie), deep)
        check(f"missing_item_not_exempt_not_covered:{k}",
              valid and out == "NO_GO+STOP", f"valid={valid} outcome={out}")

    # 3) 2235的17组REJUDGE逐组重演：齐全落记覆盖缺项 -> REJUDGE_ONLY；
    #    15组缺失组把任一缺项改NOT_EXEMPT -> NO_GO+STOP
    rejudge17, missing15, flip_blocked = 0, 0, 0
    for bits in itertools.product((0, 1), repeat=6):  # C1C2C3C4C5C6, STOP全齐
        c1, c2, c3, c4, c5, c6 = bits
        state = {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "C6": c6, "STOP": [1] * 7}
        gate1 = (c1 and c2 and c3 and c4 and c6) or (c5 and c6)  # 2223公式
        if not gate1:
            continue
        rejudge17 += 1
        missing = [k for k in ("C1", "C2", "C3", "C4") if state[k] == 0]
        if missing:
            missing15 += 1
            pie = {k: ("EXEMPT" if k in missing else "NOT_EXEMPT") for k in ("C1", "C2", "C3", "C4")}
            out, valid, _ = gate_outcome(make_record(state, pie), state)
            assert valid and out == "REJUDGE_ONLY", (bits, out, valid)
            pie2 = dict(pie); pie2[missing[0]] = "NOT_EXEMPT"
            out2, valid2, _ = gate_outcome(make_record(state, pie2), state)
            if valid2 and out2 == "NO_GO+STOP":
                flip_blocked += 1
    check("2235_17_rejudge_groups_replayed", rejudge17 == 17, f"rejudge={rejudge17}")
    check("2235_15_missing_groups_covered_only_by_explicit_exemption",
          missing15 == 15 and flip_blocked == 15, f"missing15={missing15} flip_blocked={flip_blocked}")

    # 4) 裁决人/时刻规格
    for bad in ("", "待定", "未核实", "unknown", "TBD", None):
        rec = make_record(deep); rec["adjudicator"] = bad
        _, valid, _ = gate_outcome(rec, deep)
        check(f"adjudicator_placeholder_invalid:{bad!r}", not valid)
    for bad_ts, label in [("2026-12-14 04:30:00", "naive_no_tz"),
                          ("2026-12-14T04:30:00", "naive_iso_no_tz"),
                          ("not-a-time", "garbage"),
                          ("2026-12-15T04:30:00+08:00", "future_vs_replay"),
                          ("2026-12-14T03:00:00+08:00", "before_snapshot")]:
        rec = make_record(deep); rec["adjudicated_at"] = bad_ts
        _, valid, errs = gate_outcome(rec, deep)
        check(f"timestamp_invalid:{label}", not valid, f"errors={errs}")
    rec = make_record(deep); rec["adjudicated_at"] = "2026-12-13T20:30:00Z"  # Z形式合法
    _, valid, _ = gate_outcome(rec, deep)
    check("timestamp_z_form_valid", valid)

    # 5) 与C6/STOP关系：声称豁免/含糊/缺失 -> 无效；齐全落记也不豁免C6与STOP任一位
    for field, bad in [("c6_relation", "EXEMPT_C6"), ("c6_relation", "视情况"),
                       ("c6_relation", ""), ("stop_relation", "EXEMPT_STOP"),
                       ("stop_relation", "部分豁免")]:
        rec = make_record(deep); rec[field] = bad
        out, valid, _ = gate_outcome(rec, deep)
        check(f"relation_field_invalid:{field}={bad}", not valid and out == "NO_GO+STOP")
    state_c6_0 = {**deep, "C6": 0}
    out, valid, _ = gate_outcome(make_record(state_c6_0), state_c6_0)
    check("valid_record_does_not_exempt_c6", valid and out == "NO_GO+STOP", f"outcome={out}")
    stop_blocked = 0
    for i in range(7):
        st = copy.deepcopy(deep); st["STOP"][i] = 0
        out, valid, _ = gate_outcome(make_record(st), st)
        if valid and out == "NO_GO+STOP":
            stop_blocked += 1
    check("valid_record_does_not_exempt_any_stop_bit", stop_blocked == 7, f"blocked={stop_blocked}/7")

    # 6) 结论上限/对象/快照陈旧
    for bad in ("GO", "ENTER_S9", "PLACE_ORDER", "REJUDGE_OR_GO"):
        rec = make_record(deep); rec["conclusion_cap"] = bad
        out, valid, _ = gate_outcome(rec, deep)
        check(f"conclusion_cap_overreach_invalid:{bad}", not valid and out == "NO_GO+STOP")
    rec = make_record(deep); rec["applies_to"] = "some_other_gate"
    _, valid, _ = gate_outcome(rec, deep)
    check("applies_to_mismatch_invalid", not valid)
    stale = 0
    for k in ("C1", "C2", "C3", "C4", "C6"):
        rec = make_record(deep); rec["state_snapshot"][k] = 1 - deep[k]
        _, valid, _ = gate_outcome(rec, deep)
        stale += (not valid)
    rec = make_record(deep); rec["state_snapshot"]["STOP"][0] = 0
    _, valid, _ = gate_outcome(rec, deep); stale += (not valid)
    check("stale_snapshot_any_bit_invalid_replay_required", stale == 6, f"stale={stale}/6")

    # 7) 无效落记不阻断主路径，但落记仍标无效
    full = {"C1": 1, "C2": 1, "C3": 1, "C4": 1, "C6": 1, "STOP": [1] * 7}
    rec = make_record(full); del rec["adjudicator"]
    out, valid, _ = gate_outcome(rec, full)
    check("invalid_record_main_path_still_rejudge_but_record_invalid",
          (not valid) and out == "REJUDGE_ONLY", f"valid={valid} outcome={out}")

    # 8) 全枚举8192组（C1-C6六位 × STOP七位，同2233口径）：
    #    C5=1 表示有齐全有效落记（逐项全EXEMPT，快照随状态构造），C5=0 表示无落记。
    #    期望 REJUDGE_ONLY 17组（主路径无C5的1组 + C5路径16组）、NO_GO+STOP 8175组。
    total = rejudge = rejudge_c5 = rejudge_main_only = 0
    outcomes = set()
    for cbits in itertools.product((0, 1), repeat=6):       # C1 C2 C3 C4 C5 C6
        for stop in itertools.product((0, 1), repeat=7):    # STOP七位
            state = {"C1": cbits[0], "C2": cbits[1], "C3": cbits[2], "C4": cbits[3],
                     "C6": cbits[5], "STOP": list(stop)}
            rec = make_record(state) if cbits[4] == 1 else {}
            out, valid, _ = gate_outcome(rec, state)
            outcomes.add(out)
            assert valid == (cbits[4] == 1)
            total += 1
            if out == "REJUDGE_ONLY":
                rejudge += 1
                if cbits[4] == 1:
                    rejudge_c5 += 1
                else:
                    rejudge_main_only += 1
    print(f"funnel: total_states={total} rejudge_only={rejudge} "
          f"(with_valid_C5_record={rejudge_c5} main_path_no_C5={rejudge_main_only}) "
          f"no_go_stop={total-rejudge}")
    check("full_enumeration_8192_17_rejudge_8175_no_go",
          total == 8192 and rejudge == 17 and rejudge_c5 == 16
          and rejudge_main_only == 1 and total - rejudge == 8175,
          f"rejudge={rejudge} c5={rejudge_c5} main_only={rejudge_main_only}")
    check("outcome_never_go_s9_or_order", outcomes == {"REJUDGE_ONLY", "NO_GO+STOP"},
          f"outcomes={sorted(outcomes)}")

    # 当前态：无真实C5落记核实（本项只定规格，不产生C5=1）-> 维持NO_GO+STOP
    cur = {"C1": 0, "C2": 0, "C3": 0, "C4": 0, "C6": 0, "STOP": [0] * 7}
    out, valid, _ = gate_outcome({}, cur)
    check("current_state_no_record_maintains_no_go_stop",
          out == "NO_GO+STOP" and not valid, f"outcome={out}（当前态据2235转引，未独立核实生产证据位）")

    print(json.dumps({"example_valid_record": make_record(deep)}, ensure_ascii=False, indent=2))
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    print(f"checks: {passed}/{len(CHECKS)} passed")
    print("conclusion: 缺任一必填字段落记无效须重演；齐全落记也只进REJUDGE_ONLY，"
          "不豁免C6/STOP、不自动GO/不入S9/不下单；当前无真实落记维持NO_GO+STOP，正式过线0。")
    assert passed == len(CHECKS), "some checks failed"


if __name__ == "__main__":
    main()
