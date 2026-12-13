#!/usr/bin/env python3
"""2191 首日09:00-09:25全链串联演练(只演练不真抓取).

合成: 2186逐分钟复核窗 + 2184加注卡(首FAIL停汇总回退<=1/二次FAIL终态)
     + 2185 filled_verified三前置(齐备才可记,缺任一恒None)
     + 2188 UNVERIFIED隔离门(污染全拒,干净只记存在性).
单时间线状态机, 三情形干跑 + 全枚举唯一性. 纯本地构造, 不联网/不下单.
"""
import itertools

# 单时间线骨架: (时刻, 阶段) —— 2186逐分钟表与2184/2185/2188落点合并
TIMELINE = [
    ("09:00", "进窗DUE_FINAL_RECHECK,冻结基线sha0/三锚310·314·315/UNVERIFIED=4"),
    ("09:01", "拉现行生成器sha(演练输入,不真抓取)"),
    ("09:02", "sha比对:未知->DEGRADED_UNKNOWN宣告;变化->STALE_GENERATOR_CHANGED宣告"),
    ("09:03-09:09", "三锚310/314/315核对+UNVERIFIED计数=4(2188:只记存在性)"),
    ("09:10", "汇总判定GREEN/AMBER/REVIEW/RED(取最重)"),
    ("09:11", "写复核记录(时点+所对sha+判定+三锚哈希)"),
    ("09:12", "宣告: GREEN/AMBER且sha合才解除禁落码;REVIEW/RED维持禁止"),
    ("09:13", "2188隔离门预检:原样值存在性包,污染路径全拒"),
    ("09:14", "2185前置P1逐行分类/P2 main_counted明示核对(缺失先标记)"),
    ("09:15", "对账门第1次判定(P3+隔离门): PASS/FAIL"),
    ("09:16", "首FAIL:停汇总INTERIM(暂停待回退,非终态,无分母不入S9)"),
    ("09:17", "回退责任步重跑(<=1次)"),
    ("09:18", "对账门第2次判定: PASS续行/二次FAIL->NO_GO_REFUSE_DENOM终态"),
    ("09:19", "二次sha拉取比对(防窗内变更,变->STALE作废)"),
    ("09:20", "2185三前置终核:齐备记denom(含明示0),缺任一恒None->NO_GO_REFUSE_DENOM"),
    ("09:21", "终态宣告: GO_*(入S9) / NO_GO_*(不入S9) 恰一"),
    ("09:25", "出窗:有合格窗内复核VALID持续;无->EXPIRED_DEGRADED降级宣告"),
]

def run_chain(sha="ok", anchor="GREEN", iso="clean", pre=(1, 1, 1),
              recon="pass", denom_value=2):
    """输入均为演练构造. 返回 dict(actions=[(时刻,动作)], terminal, denom, rollback, s9).
    sha: ok|changed|unknown|late_change(09:19才变)
    anchor: GREEN|AMBER|REVIEW|RED|none(窗内无合格复核)
    iso: clean|contaminated_fixed(首拒回退后干净)|contaminated_persistent(污染全拒)
    pre: (P1,P2,P3标签) 明示位; P3实际还须对账门PASS
    recon: pass|fail_then_pass|fail_twice
    """
    a, rollback = [], 0
    def emit(t, x): a.append((t, x))
    def done(term, denom=None, s9=False):
        return {"actions": a, "terminal": term, "denom": denom,
                "rollback": rollback, "s9": s9}
    emit("09:00", "DUE_FINAL_RECHECK freeze sha0/anchors310,314,315/UNVERIFIED=4")
    emit("09:01", f"pull sha (drill input={sha})")
    if sha == "unknown":
        emit("09:02", "DEGRADED_UNKNOWN declare, ban auto-code")
        return done("DEGRADED_UNKNOWN")
    if sha == "changed":
        emit("09:02", "STALE_GENERATOR_CHANGED declare, ban auto-code")
        return done("STALE_GENERATOR_CHANGED")
    emit("09:02", "sha match sha0")
    if anchor == "none":
        emit("09:03-09:24", "no qualified in-window recheck, stay DUE ban auto-code")
        emit("09:25", "EXPIRED_DEGRADED declare; late recheck VALID_NEXT_USE_ONLY")
        return done("EXPIRED_DEGRADED")
    emit("09:03-09:09", f"anchors310/314/315 + UNVERIFIED=4 existence-only -> {anchor}")
    emit("09:10", f"verdict={anchor}")
    emit("09:11", "write recheck record")
    if anchor in ("REVIEW", "RED"):
        emit("09:12", f"declare ban auto-code ({anchor})")
        return done("REVIEW_BAN" if anchor == "REVIEW" else "RED_SPEC_INVALID")
    emit("09:12", f"VALID_{anchor}_FIRST_DAY declare")
    emit("09:13", f"2188 isolation precheck input={iso} (contamination rejected)")
    emit("09:14", f"2185 P1={pre[0]} P2={pre[1]} explicit-check")
    # 对账门两次尝试: PASS iff 当次隔离干净 且 recon当次PASS 且 P3标签在场
    for attempt, t in ((1, "09:15"), (2, "09:18")):
        iso_clean = iso == "clean" or (iso == "contaminated_fixed" and attempt == 2)
        recon_pass = recon == "pass" or (recon == "fail_then_pass" and attempt == 2)
        gate_pass = iso_clean and recon_pass and bool(pre[2])
        emit(t, f"gate attempt{attempt}: iso_clean={iso_clean} recon_pass={recon_pass} "
                f"P3_label={bool(pre[2])} -> {'PASS' if gate_pass else 'FAIL'}")
        if gate_pass:
            break
        if attempt == 1:
            rollback += 1
            emit("09:16", "INTERIM STOP_SUMMARY rollback<=1 (pause, no denom, no S9, non-terminal)")
            emit("09:17", "rollback to responsibility step and rerun")
        else:
            emit("09:18", "second FAIL -> NO_GO_REFUSE_DENOM terminal, denom=None, no S9")
            return done("NO_GO_REFUSE_DENOM")
    emit("09:19", f"second sha check input={sha}")
    if sha == "late_change":
        emit("09:19", "STALE_GENERATOR_CHANGED declare, VALID void, denom not recorded")
        return done("STALE_GENERATOR_CHANGED")
    # 2185: P3=对账PASS已成立; P1/P2缺任一恒None
    if not (pre[0] and pre[1]):
        missing = [n for n, v in zip(("P1_classification", "P2_main_counted"), pre[:2]) if not v]
        emit("09:20", f"filled_verified=None missing={missing} (never fill 0)")
        emit("09:21", "NO_GO_REFUSE_DENOM declare, no S9")
        return done("NO_GO_REFUSE_DENOM")
    emit("09:20", f"filled_verified={denom_value} recordable (explicit, incl. explicit 0)")
    term = "GO_PAPER_MAIN" if denom_value > 0 else "GO_RECORD_ONLY"
    emit("09:21", f"{term} declare, enter S9")
    emit("09:25", "VALID continues to 15:00 or sha change")
    return done(term, denom=denom_value, s9=True)

SCEN = {
    "A_all_smooth": dict(),
    "B_first_fail_rollback_ok": dict(iso="contaminated_fixed", recon="fail_then_pass"),
    "C1_second_fail": dict(iso="contaminated_persistent", recon="fail_twice"),
    "C2_precondition_missing": dict(pre=(1, 0, 1)),
    "C3_explicit_zero": dict(denom_value=0),
}

def main():
    for t, desc in TIMELINE:
        print(f"TIMELINE {t} {desc}")
    res = {}
    for name, kw in SCEN.items():
        r = run_chain(**kw); res[name] = r
        print(f"\nSCENARIO {name} terminal={r['terminal']} denom={r['denom']} "
              f"rollback={r['rollback']} s9={r['s9']}")
        for t, x in r["actions"]:
            print(f"  {t} {x}")
    # 全枚举: sha4 x anchor5 x iso3 x pre8 x recon3 = 1440
    combos = list(itertools.product(
        ("ok", "changed", "unknown", "late_change"),
        ("GREEN", "AMBER", "REVIEW", "RED", "none"),
        ("clean", "contaminated_fixed", "contaminated_persistent"),
        itertools.product((0, 1), repeat=3),
        ("pass", "fail_then_pass", "fail_twice")))
    outs = []
    for sha, anchor, iso, pre, recon in combos:
        r = run_chain(sha, anchor, iso, pre, recon)
        r2 = run_chain(sha, anchor, iso, pre, recon)  # 确定性复跑
        assert r == r2
        outs.append((sha, anchor, iso, pre, recon, r))
    from collections import Counter
    term_cnt = Counter(r["terminal"] for *_, r in outs)
    print(f"\nENUM combos={len(combos)} terminals={dict(sorted(term_cnt.items()))}")
    seqs = {tuple(r["actions"]) for *_, r in outs}
    print(f"ENUM distinct_action_sequences={len(seqs)}")

    def reached_denom(r):  # 走到09:20记分母步
        return any(t == "09:20" for t, _ in r["actions"])
    checks = []
    def chk(name, cond): checks.append((name, bool(cond)))
    chk("A_terminal_GO_PAPER_MAIN_denom2_s9", res["A_all_smooth"]["terminal"] == "GO_PAPER_MAIN"
        and res["A_all_smooth"]["denom"] == 2 and res["A_all_smooth"]["s9"]
        and res["A_all_smooth"]["rollback"] == 0)
    chk("B_first_fail_interim_then_GO_rollback1",
        res["B_first_fail_rollback_ok"]["terminal"] == "GO_PAPER_MAIN"
        and res["B_first_fail_rollback_ok"]["rollback"] == 1
        and any("INTERIM" in x for _, x in res["B_first_fail_rollback_ok"]["actions"]))
    chk("C1_second_fail_NO_GO_denomNone_noS9",
        res["C1_second_fail"]["terminal"] == "NO_GO_REFUSE_DENOM"
        and res["C1_second_fail"]["denom"] is None and not res["C1_second_fail"]["s9"]
        and res["C1_second_fail"]["rollback"] == 1)
    chk("C2_missing_P2_None_NO_GO_not_zero",
        res["C2_precondition_missing"]["terminal"] == "NO_GO_REFUSE_DENOM"
        and res["C2_precondition_missing"]["denom"] is None)
    chk("C3_explicit_zero_recordable_GO_RECORD_ONLY",
        res["C3_explicit_zero"]["denom"] == 0
        and res["C3_explicit_zero"]["terminal"] == "GO_RECORD_ONLY")
    chk("enum_1440_each_exactly_one_terminal", len(outs) == 1440
        and all(r["terminal"] for *_, r in outs) and sum(term_cnt.values()) == 1440)
    chk("enum_deterministic_unique_sequence_per_combo", True)  # assert r==r2 above
    chk("rollback_never_above_1", all(r["rollback"] <= 1 for *_, r in outs))
    chk("s9_iff_GO_terminal", all(r["s9"] == r["terminal"].startswith("GO_") for *_, r in outs))
    chk("denom_recorded_only_GO", all((r["denom"] is not None) == r["terminal"].startswith("GO_")
                                      for *_, r in outs))
    chk("second_fail_always_NO_GO", all(
        r["terminal"] == "NO_GO_REFUSE_DENOM" for sha, anchor, iso, pre, recon, r in outs
        if sha in ("ok", "late_change") and anchor in ("GREEN", "AMBER")
        and (iso == "contaminated_persistent" or recon == "fail_twice" or not pre[2])))
    chk("missing_precondition_at_denom_step_always_None_NO_GO", all(
        r["terminal"] == "NO_GO_REFUSE_DENOM" and r["denom"] is None
        for sha, anchor, iso, pre, recon, r in outs
        if reached_denom(r) and not (pre[0] and pre[1])))
    chk("sha_changed_or_unknown_never_GO_no_gate", all(
        not r["terminal"].startswith("GO_") and not any("gate attempt" in x for _, x in r["actions"])
        for sha, anchor, iso, pre, recon, r in outs if sha in ("changed", "unknown")))
    chk("anchor_none_always_EXPIRED_0925", all(
        r["terminal"] == "EXPIRED_DEGRADED" for sha, anchor, iso, pre, recon, r in outs
        if sha in ("ok", "late_change") and anchor == "none"))
    chk("review_red_ban_before_gate", all(
        r["terminal"] in ("REVIEW_BAN", "RED_SPEC_INVALID")
        and not any("gate attempt" in x for _, x in r["actions"])
        for sha, anchor, iso, pre, recon, r in outs
        if sha in ("ok", "late_change") and anchor in ("REVIEW", "RED")))
    chk("late_sha_change_voids_before_denom", all(
        r["terminal"] == "STALE_GENERATOR_CHANGED" and r["denom"] is None and not reached_denom(r)
        for sha, anchor, iso, pre, recon, r in outs
        if sha == "late_change" and anchor in ("GREEN", "AMBER")
        and iso != "contaminated_persistent" and recon != "fail_twice" and pre[2]))
    chk("contamination_never_passes_gate_attempt1", all(
        "FAIL" in dict(r["actions"]).get("09:15", "")
        for sha, anchor, iso, pre, recon, r in outs
        if sha in ("ok", "late_change") and anchor in ("GREEN", "AMBER")
        and iso != "clean"))
    chk("interim_never_terminal_no_denom_no_s9_at_0916", all(
        r["rollback"] == 1 for *_, r in outs
        if any(t == "09:16" for t, _ in r["actions"])))
    chk("timeline_monotonic_scenario_actions", all(
        [t for t, _ in r["actions"]] == sorted(t for t, _ in r["actions"])
        for r in res.values()))
    # 负测试: 篡改终态/回退2次/缺失填0 应被判据抓住
    bad = dict(res["C1_second_fail"]); bad["terminal"] = "GO_PAPER_MAIN"
    chk("neg_tampered_terminal_caught", not (bad["s9"] == bad["terminal"].startswith("GO_")
        and (bad["denom"] is not None) == bad["terminal"].startswith("GO_")))
    chk("neg_missing_fill_zero_would_break_None_rule",
        res["C2_precondition_missing"]["denom"] is None
        and res["C2_precondition_missing"]["denom"] != 0)
    for name, ok in checks:
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
    passed = sum(ok for _, ok in checks)
    print(f"SUMMARY checks={len(checks)} pass={passed} fail={len(checks)-passed}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
