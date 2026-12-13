#!/usr/bin/env python3
"""2151 2147归属规则(R1-R6)并入2144生成器失败分支规格 + 26例干跑复现.

2144生成器终类: NOT_ISSUED / PRECHECK_FAIL / ATTEMPT_UNFILLED / FILLED
                 + 日级 A(zero_days) / C1(missing_days) / B(issued>0,attempts=0派生)
2147终类: A/B/C1/C2a/C2b/C2b_slip_only/GENUINE_UNFILLED/VALID/VALID_WARN
并入原则: 2147终类不另设账本, 一一落到2144终类+原因码+账本增量;
          决定归属的是证据阶段, 不是F1/F2/F3失败表象(R1).
纯本地构造干跑, 不联网、不抓取、不下单、不改2144/2147原文.
"""
from collections import Counter

# ---------- 失败分支规格 (顺序即优先级, 先命中先终类, 恰一终类) ----------
# (branch_id, 2147规则, 条件, 2147终类, 2144终类, 原因码, rate_hit, 账本增量)
BRANCH_SPEC = [
 ("G0", "2144保留", "gate_closed已知未发出", "-", "NOT_ISSUED", "GATE_CLOSED", "none",
  dict(issued=0, precheck=0, attempts=0, filled=0, zero_days=0, missing_days=0, slip_missing=0)),
 ("F0a", "R6", "claim_no_signal且有心跳+评估证据", "A", "A(day)", "ZERO_DAY_EVIDENCED", "none",
  dict(issued=0, precheck=0, attempts=0, filled=0, zero_days=1, missing_days=0, slip_missing=0)),
 ("F0b", "R6", "claim_no_signal且无证据", "C1", "C1(day)", "NO_SIGNAL_NO_EVIDENCE", "none",
  dict(issued=0, precheck=0, attempts=0, filled=0, zero_days=0, missing_days=1, slip_missing=0)),
 ("F1", "R1/R3", "issued未知(含HF硬拒且清单亦失)", "C1", "C1(day)", "ISSUED_UNKNOWN", "none",
  dict(issued=0, precheck=0, attempts=0, filled=0, zero_days=0, missing_days=1, slip_missing=0)),
 ("F2", "R2/R4", "事前失败已证(资格源缺口/尝试前封板停牌), 压过并发记录器缺失",
  "B", "PRECHECK_FAIL", "PRECHECK_PROVEN", "executable",
  dict(issued=1, precheck=1, attempts=0, filled=0, zero_days=0, missing_days=0, slip_missing=0)),
 ("F3a", "R1/R5", "填充已证且记录器价格/口径/capture_ts坏 -> 只缺滑点样本",
  "C2b_slip_only", "FILLED", "SLIP_SAMPLE_MISSING", "slip_only",
  dict(issued=1, precheck=0, attempts=1, filled=1, zero_days=0, missing_days=0, slip_missing=1)),
 ("F3b", "R5", "填充已证且仅未知源end警告留痕", "VALID_WARN", "FILLED", "WARN_ONLY", "none",
  dict(issued=1, precheck=0, attempts=1, filled=1, zero_days=0, missing_days=0, slip_missing=0)),
 ("F3c", "R5", "填充已证(signal/close缺失不失效)", "VALID", "FILLED", "-", "none",
  dict(issued=1, precheck=0, attempts=1, filled=1, zero_days=0, missing_days=0, slip_missing=0)),
 ("F4", "R2", "已证可执行+市场证据真未填(封板/未执行)", "GENUINE_UNFILLED",
  "ATTEMPT_UNFILLED", "MARKET_UNFILLED", "fill",
  dict(issued=1, precheck=0, attempts=1, filled=0, zero_days=0, missing_days=0, slip_missing=0)),
 ("F5", "R1/R3/R5", "已证可执行+填充未证(任一F/无原因not_executed/HF硬拒清单在)",
  "C2b", "ATTEMPT_UNFILLED", "RECORDER_C2B", "fill",
  dict(issued=1, precheck=0, attempts=1, filled=0, zero_days=0, missing_days=0, slip_missing=0)),
 ("F6", "R1/R3/R5", "issued已知+事前核查未证(记录缺失/价格源先挂/HF硬拒清单在)",
  "C2a", "PRECHECK_FAIL", "RECORDER_C2A", "executable",
  dict(issued=1, precheck=1, attempts=0, filled=0, zero_days=0, missing_days=0, slip_missing=0)),
]
SPEC = {b[0]: b for b in BRANCH_SPEC}

def emit(branch_id, audit):
    _, rule, cond, t47, t44, reason, rate_hit, delta = SPEC[branch_id]
    return dict(branch=branch_id, rule=rule, terminal_2147=t47, terminal_2144=t44,
                reason=reason, rate_hit=rate_hit, audit=audit, delta=dict(delta))

def classify_v2(c):
    """2144生成器+2147失败分支. 输入=证据字段(非失败表象定归属)."""
    if c.get("gate_closed"):                                   # G0 已知未发出 != issued未知
        return emit("G0", "none")
    if c.get("claim_no_signal"):                               # F0/R6 A证据门
        return emit("F0a", "none") if c.get("evidence") else emit("F0b", "recorder")
    if not c.get("issued_known"):                              # F1/R1/R3
        return emit("F1", "recorder")
    if c.get("precheck_fail_proven"):                          # F2/R2/R4 最早未证门单计
        return emit("F2", "pipeline" if c.get("eligibility_source_gap") else "none")
    if c.get("fill_proven"):                                   # F3/R1 必须在F5(C2b)之前
        if c.get("recorder_failure") or c.get("capture_bad"):
            return emit("F3a", "recorder")
        if c.get("warn_only"):
            return emit("F3b", "none")
        return emit("F3c", "none")
    if c.get("executable_proven") and c.get("market_unfilled_proven"):  # F4/R2
        return emit("F4", "none")
    if c.get("executable_proven"):                             # F5/R1
        r = emit("F5", "recorder")
        if c.get("recorder_failure") == "F2_hf_start_config":
            r["audit"] = "recorder+config_error"               # R3 不降级missing_first_min
        return r
    r = emit("F6", "recorder")                                 # F6/R1
    if c.get("recorder_failure") == "F2_hf_start_config":
        r["audit"] = "recorder+config_error"
    return r

# 2147的26例原样复现: (name, 2140失败, case, 期望2147终类, 期望rate_hit)
CASES = [
 ("F1_403_issued未知", "F1", dict(issued_known=False, recorder_failure="F1_403"), "C1", "none"),
 ("F1_403_事前未证", "F1", dict(issued_known=True, recorder_failure="F1_403"), "C2a", "executable"),
 ("F1_缺竞价价_已证可执行填充未证", "F1", dict(issued_known=True, executable_proven=True, recorder_failure="F1_missing_auction"), "C2b", "fill"),
 ("F1_缺竞价价_已证填充", "F1", dict(issued_known=True, executable_proven=True, fill_proven=True, recorder_failure="F1_missing_auction"), "C2b_slip_only", "slip_only"),
 ("F2_缺首分钟_事前未证", "F2", dict(issued_known=True, recorder_failure="F2_missing_first_min"), "C2a", "executable"),
 ("F2_缺首分钟_已证可执行", "F2", dict(issued_known=True, executable_proven=True, recorder_failure="F2_missing_first_min"), "C2b", "fill"),
 ("F2_缺首分钟_已证填充", "F2", dict(issued_known=True, executable_proven=True, fill_proven=True, recorder_failure="F2_missing_first_min"), "C2b_slip_only", "slip_only"),
 ("F2_HFstart硬拒_清单在_事前未证", "F2", dict(issued_known=True, recorder_failure="F2_hf_start_config"), "C2a", "executable"),
 ("F2_HFstart硬拒_清单在_已证可执行", "F2", dict(issued_known=True, executable_proven=True, recorder_failure="F2_hf_start_config"), "C2b", "fill"),
 ("F2_HFstart硬拒_清单亦失", "F2", dict(issued_known=False, recorder_failure="F2_hf_start_config"), "C1", "none"),
 ("F2_未知源end警告_已证填充", "F2", dict(issued_known=True, executable_proven=True, fill_proven=True, warn_only=True), "VALID_WARN", "none"),
 ("F3_封板尝试前已证", "F3", dict(issued_known=True, precheck_fail_proven=True, recorder_failure="F3_sealed"), "B", "executable"),
 ("F3_停牌尝试前已证", "F3", dict(issued_known=True, precheck_fail_proven=True, recorder_failure="F3_suspended"), "B", "executable"),
 ("F3_封板并发F1缺竞价价", "F3+F1", dict(issued_known=True, precheck_fail_proven=True, recorder_failure="F1_missing_auction"), "B", "executable"),
 ("F3_已证可执行后封板市场证据", "F3", dict(issued_known=True, executable_proven=True, market_unfilled_proven=True, recorder_failure="F3_sealed"), "GENUINE_UNFILLED", "fill"),
 ("F3_未执行无原因_已证可执行", "F3", dict(issued_known=True, executable_proven=True, recorder_failure="F3_not_executed_unknown"), "C2b", "fill"),
 ("F3_未执行无原因_事前未证", "F3", dict(issued_known=True, recorder_failure="F3_not_executed_unknown"), "C2a", "executable"),
 ("F3_异常价_已证填充", "F3", dict(issued_known=True, executable_proven=True, fill_proven=True, recorder_failure="F3_anomaly"), "C2b_slip_only", "slip_only"),
 ("F3_异常价_已证可执行填充未证", "F3", dict(issued_known=True, executable_proven=True, recorder_failure="F3_anomaly"), "C2b", "fill"),
 ("F3_异常价_事前未证", "F3", dict(issued_known=True, recorder_failure="F3_anomaly"), "C2a", "executable"),
 ("资格源isST缺口", "-", dict(issued_known=True, precheck_fail_proven=True, eligibility_source_gap=True), "B", "executable"),
 ("同故障资格未证兼竞价源挂", "F1", dict(issued_known=True, precheck_fail_proven=True, eligibility_source_gap=True, recorder_failure="F1_403"), "B", "executable"),
 ("signal或close缺失_已证填充", "-", dict(issued_known=True, executable_proven=True, fill_proven=True), "VALID", "none"),
 ("capture_ts缺失_已证填充", "-", dict(issued_known=True, executable_proven=True, fill_proven=True, capture_bad=True), "C2b_slip_only", "slip_only"),
 ("A_有心跳评估证据", "-", dict(claim_no_signal=True, evidence=True), "A", "none"),
 ("A_无证据改C1", "-", dict(claim_no_signal=True, evidence=False), "C1", "none"),
]
# 2147终类 -> 2144终类 期望映射(并入规格核心)
EXPECT_2144 = {"A": "A(day)", "B": "PRECHECK_FAIL", "C1": "C1(day)", "C2a": "PRECHECK_FAIL",
               "C2b": "ATTEMPT_UNFILLED", "C2b_slip_only": "FILLED",
               "GENUINE_UNFILLED": "ATTEMPT_UNFILLED", "VALID": "FILLED", "VALID_WARN": "FILLED"}

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

for b in BRANCH_SPEC:
    print(f"SPEC {b[0]} rule={b[1]} cond={b[2]} 2147={b[3]} -> 2144={b[4]} reason={b[5]} rate_hit={b[6]}")

results = []
for name, f, case, exp_t, exp_r in CASES:
    r = classify_v2(case)
    results.append((name, f, r))
    print(f"CASE {name} 2140={f} branch={r['branch']}({r['rule']}) 2147={r['terminal_2147']} "
          f"-> 2144={r['terminal_2144']} reason={r['reason']} rate_hit={r['rate_hit']} "
          f"audit={r['audit']} expect={exp_t}/{exp_r}/{EXPECT_2144[exp_t]}")
    check(f"case:{name}", (r["terminal_2147"], r["rate_hit"], r["terminal_2144"])
          == (exp_t, exp_r, EXPECT_2144[exp_t]))

cnt47 = Counter(r["terminal_2147"] for _, _, r in results)
cnt44 = Counter(r["terminal_2144"] for _, _, r in results)
print("TERMINAL_2147", dict(sorted(cnt47.items())), "total", sum(cnt47.values()), "cases", len(CASES))
print("TERMINAL_2144", dict(sorted(cnt44.items())), "total", sum(cnt44.values()))
check("partition_2147_no_double_no_漏", sum(cnt47.values()) == 26 == len(CASES)
      and dict(cnt47) == {"A": 1, "B": 5, "C1": 3, "C2a": 5, "C2b": 5, "C2b_slip_only": 4,
                          "GENUINE_UNFILLED": 1, "VALID": 1, "VALID_WARN": 1})
check("partition_2144_no_double_no_漏", sum(cnt44.values()) == 26
      and dict(cnt44) == {"A(day)": 1, "C1(day)": 3, "FILLED": 6,
                          "PRECHECK_FAIL": 10, "ATTEMPT_UNFILLED": 6},
      str(dict(cnt44)))
check("case_names_unique", len({n for n, _, _ in results}) == 26)

# 账本增量守恒(R6): 信号例 issued=precheck+attempts, filled<=attempts; 日级例 issued=0
agg = Counter()
for _, _, r in results:
    agg.update(r["delta"])
print("LEDGER_AGG", dict(sorted(agg.items())),
      f"exec={agg['attempts']}/{agg['issued']} fill={agg['filled']}/{agg['attempts']} (构造混合仅描述)")
check("ledger_issued_eq_precheck_plus_attempts", agg["issued"] == agg["precheck"] + agg["attempts"] == 22)
check("ledger_filled_le_attempts", agg["filled"] == 6 and agg["attempts"] == 12 and agg["filled"] <= agg["attempts"])
check("ledger_day_counts", agg["zero_days"] == 1 and agg["missing_days"] == 3 and agg["slip_missing"] == 4)
check("per_case_delta_invariant", all(
    (r["delta"]["issued"] == r["delta"]["precheck"] + r["delta"]["attempts"]
     and r["delta"]["filled"] <= r["delta"]["attempts"]
     and not (r["delta"]["missing_days"] and r["delta"]["issued"])) for _, _, r in results))
# missing_days只随C1, 与C2腿不重叠(R6)
c2 = sum(1 for _, _, r in results if r["terminal_2147"] in ("C2a", "C2b", "C2b_slip_only"))
print(f"LEDGER missing_day_legs={agg['missing_days']} C2_legs={c2} disjoint_total={agg['missing_days'] + c2}")
check("missing_day_disjoint_C2", agg["missing_days"] == 3 and c2 == 14)

# 规格完整性: 分支id唯一, R1-R6全被引用, 9个2147终类全有落点, 2144四终类+日级全覆盖
check("spec_branch_ids_unique", len(SPEC) == len(BRANCH_SPEC) == 11)
rules = " ".join(b[1] for b in BRANCH_SPEC)
check("spec_R1_R6_all_cited", all(f"R{i}" in rules for i in range(1, 7)), rules)
check("spec_all_2147_terminals_mapped",
      {b[3] for b in BRANCH_SPEC if b[3] != "-"} == set(EXPECT_2144))
check("spec_all_2144_terminals_covered",
      {b[4] for b in BRANCH_SPEC} == {"NOT_ISSUED", "A(day)", "C1(day)",
                                      "PRECHECK_FAIL", "ATTEMPT_UNFILLED", "FILLED"})
check("spec_every_branch_exercised_except_G0",
      {r["branch"] for _, _, r in results} == set(SPEC) - {"G0"},
      str(sorted({r["branch"] for _, _, r in results})))
# G0探针(不计入26例): gate关已知未发出 != C1, 不计分母不记missing
g0 = classify_v2(dict(gate_closed=True, issued_known=False))
print(f"PROBE G0 gate_closed -> {g0['terminal_2144']} reason={g0['reason']} delta={g0['delta']}")
check("probe_G0_not_issued_not_C1", g0["terminal_2144"] == "NOT_ISSUED"
      and g0["delta"]["missing_days"] == 0 and g0["delta"]["issued"] == 0)

# 分支顺序关键回归: 旧2144 recorder=C2b先于fill判定会把已证填充误记ATTEMPT_UNFILLED;
# 新规格F3在F5之前 -> FILLED+slip_missing, 两率不打(R1最大冲突)
slip = [r for _, _, r in results if r["terminal_2147"] == "C2b_slip_only"]
check("order_F3_before_F5_slip_only_filled", len(slip) == 4 and all(
    r["terminal_2144"] == "FILLED" and r["rate_hit"] == "slip_only"
    and r["delta"]["filled"] == 1 and r["delta"]["slip_missing"] == 1 for r in slip))
# B与C2a同落PRECHECK_FAIL但原因码可分(事前已证 vs 记录缺失), 不混账
check("B_vs_C2a_same_terminal_distinct_reason",
      {r["reason"] for _, _, r in results if r["terminal_2147"] == "B"} == {"PRECHECK_PROVEN"}
      and {r["reason"] for _, _, r in results if r["terminal_2147"] == "C2a"} == {"RECORDER_C2A"})
check("C2b_vs_genuine_same_terminal_distinct_reason_audit",
      {r["reason"] for _, _, r in results if r["terminal_2147"] == "C2b"} == {"RECORDER_C2B"}
      and all(r["audit"] == "none" for _, _, r in results if r["terminal_2147"] == "GENUINE_UNFILLED"))
# R3: HF硬拒清单在标config_error且不记C1; 清单亦失才C1
hf = {n: r for n, _, r in results if "HFstart" in n}
check("R3_hf_config_audit", all("config_error" in r["audit"] for n, r in hf.items() if "清单在" in n)
      and hf["F2_HFstart硬拒_清单亦失"]["terminal_2147"] == "C1")
# rate_hit互斥(承2147)
hit = {}
for _, _, r in results:
    hit.setdefault(r["terminal_2147"], set()).add(r["rate_hit"])
check("rate_hit_partition", hit == {"A": {"none"}, "B": {"executable"}, "C1": {"none"},
      "C2a": {"executable"}, "C2b": {"fill"}, "C2b_slip_only": {"slip_only"},
      "GENUINE_UNFILLED": {"fill"}, "VALID": {"none"}, "VALID_WARN": {"none"}}, str(hit))
for f in ("F1", "F2", "F3"):
    terms = sorted({r["terminal_2147"] for _, ff, r in results if ff == f})
    print(f"MAP {f} -> {terms}")
    check(f"map_multi:{f}", len(terms) >= 2, str(terms))

n = len(checks); p = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={n} pass={p} fail={n - p}")
print("VERDICT R1_R6_merged_into_2144_generator_failure_branches 26cases_reproduced "
      "no_double_no_漏 dry_run_only no_fetch no_pass_claim")
raise SystemExit(0 if p == n else 1)
