#!/usr/bin/env python3
"""2147 记录器失败归属对齐干跑: 2140三种失败 x 2143 C1/C2a/C2b.
只核查不真抓取. 唯一归属优先级写死(见 classify), 每腿恰一终类.
2140: F1=09:25竞价源失败403/429或竞价价缺失 missing_auction
      F2=09:31首分钟缺失 missing_first_min / 口径误标 HF start硬拒exit2零落盘
      F3=封板/停牌/未执行/异常价, 2140内优先级 sealed/suspended/not_executed
         > missing_auction > missing_first_min > anomaly_price
2143: C1=issued未知不编分母记missing_days; C2a=已知issued事前核查记录缺失打可执行;
      C2b=已证可执行填充记录缺失打填充; B=事前失败(含源数据缺口如isST留空)只打可执行;
      A=无信号须心跳+评估证据否则C1; 403/429已知按阶段C2a/C2b未知C1.
冲突裁决(本项写死, 不改2140/2143原文):
 R1 证据阶段优先于失败表象: 同一F1/F2, 事前未证->C2a, 已证可执行填充未证->C2b,
    已证填充->C2b_slip_only(只缺滑点样本, 两率均不打; 防把滑点价缺失误打填充率).
 R2 市场/事前终态已证优先于记录器缺失: 封板/停牌在尝试前已证->B(非C);
    已证可执行后封板/未执行有市场证据->GENUINE_UNFILLED(真未填, 打填充但非记录器C2b);
    与F1/F2并发只记此一终类(承2140 sealed>missing_* 与2143双失败事前优先).
 R3 HF start硬拒零落盘 != issued未知: 上游信号清单在->按R1阶段归C2a/C2b/C2b_slip_only
    并标config_error审计, 不降级missing_first_min(2140), 不记C1; 清单亦失->C1.
 R4 源缺口按用途分: 资格源缺口(isST等,2143明文)->B; 记录器价格源403/429/缺价->C族;
    同一故障兼致两者时取最早未证门: 资格未证->B单计, 不再叠C.
 R5 not_executed无市场原因证据->按记录缺失处理(C2a/C2b按阶段); anomaly_price同R1;
    signal_price/close缺失、未知源end警告留痕(2140非失败)->VALID/VALID_WARN不入C;
    capture_ts缺失/迟抓冒充: 价格已证填充->C2b_slip_only, 否则按R1.
 R6 计数粒度=腿: C2a/C2b/C2b_slip_only逐腿计, missing_days只在C1计;
    同腿不得既计missing_day又计C2(防双计); A须证据否则C1(2143).
"""
from collections import Counter

def classify(c):
    """返回 (terminal, rate_hit, audit). rate_hit in none/executable/fill/slip_only."""
    # R6/A证据门: 无信号主张无心跳+评估证据 -> C1
    if c.get("claim_no_signal") and not c.get("evidence"):
        return "C1", "none", "recorder"
    if c.get("claim_no_signal") and c.get("evidence"):
        return "A", "none", "none"
    # 1 issued未知 -> C1 (不编分母), 无论F1/F2/F3表象
    if not c.get("issued_known"):
        return "C1", "none", "recorder"
    # 2/R2/R4 事前已证失败(含资格源缺口/尝试前封板停牌) -> B, 压过并发记录器缺失
    if c.get("precheck_fail_proven"):
        return "B", "executable", "pipeline" if c.get("eligibility_source_gap") else "none"
    # 3/R1 已证填充: 价格/口径/时刻问题只伤滑点样本
    if c.get("fill_proven"):
        if c.get("recorder_failure") or c.get("capture_bad"):
            return "C2b_slip_only", "slip_only", "recorder"
        if c.get("warn_only"):
            return "VALID_WARN", "none", "none"
        return "VALID", "none", "none"
    # 4/R2 已证可执行 + 市场证据真未填 -> 非记录器
    if c.get("executable_proven") and c.get("market_unfilled_proven"):
        return "GENUINE_UNFILLED", "fill", "none"
    # 5 已证可执行 + 填充记录缺失(任一F/无原因not_executed) -> C2b
    if c.get("executable_proven"):
        return "C2b", "fill", "recorder"
    # 6 已知issued + 事前核查未证(记录缺失/价格源先挂/配置硬拒) -> C2a
    return "C2a", "executable", "recorder"

# (name, 2140失败, case, 期望终类, 期望rate_hit)
CASES = [
 # F1 竞价源失败 x 三种证据阶段 (R1)
 ("F1_403_issued未知", "F1", dict(issued_known=False, recorder_failure="F1_403"), "C1", "none"),
 ("F1_403_事前未证", "F1", dict(issued_known=True, recorder_failure="F1_403"), "C2a", "executable"),
 ("F1_缺竞价价_已证可执行填充未证", "F1", dict(issued_known=True, executable_proven=True, recorder_failure="F1_missing_auction"), "C2b", "fill"),
 ("F1_缺竞价价_已证填充", "F1", dict(issued_known=True, executable_proven=True, fill_proven=True, recorder_failure="F1_missing_auction"), "C2b_slip_only", "slip_only"),
 # F2 首分钟缺失/误标
 ("F2_缺首分钟_事前未证", "F2", dict(issued_known=True, recorder_failure="F2_missing_first_min"), "C2a", "executable"),
 ("F2_缺首分钟_已证可执行", "F2", dict(issued_known=True, executable_proven=True, recorder_failure="F2_missing_first_min"), "C2b", "fill"),
 ("F2_缺首分钟_已证填充", "F2", dict(issued_known=True, executable_proven=True, fill_proven=True, recorder_failure="F2_missing_first_min"), "C2b_slip_only", "slip_only"),
 ("F2_HFstart硬拒_清单在_事前未证", "F2", dict(issued_known=True, recorder_failure="F2_hf_start_config"), "C2a", "executable"),
 ("F2_HFstart硬拒_清单在_已证可执行", "F2", dict(issued_known=True, executable_proven=True, recorder_failure="F2_hf_start_config"), "C2b", "fill"),
 ("F2_HFstart硬拒_清单亦失", "F2", dict(issued_known=False, recorder_failure="F2_hf_start_config"), "C1", "none"),
 ("F2_未知源end警告_已证填充", "F2", dict(issued_known=True, executable_proven=True, fill_proven=True, warn_only=True), "VALID_WARN", "none"),
 # F3 封板/停牌/未执行/异常价 (R2/R5)
 ("F3_封板尝试前已证", "F3", dict(issued_known=True, precheck_fail_proven=True, recorder_failure="F3_sealed"), "B", "executable"),
 ("F3_停牌尝试前已证", "F3", dict(issued_known=True, precheck_fail_proven=True, recorder_failure="F3_suspended"), "B", "executable"),
 ("F3_封板并发F1缺竞价价", "F3+F1", dict(issued_known=True, precheck_fail_proven=True, recorder_failure="F1_missing_auction"), "B", "executable"),
 ("F3_已证可执行后封板市场证据", "F3", dict(issued_known=True, executable_proven=True, market_unfilled_proven=True, recorder_failure="F3_sealed"), "GENUINE_UNFILLED", "fill"),
 ("F3_未执行无原因_已证可执行", "F3", dict(issued_known=True, executable_proven=True, recorder_failure="F3_not_executed_unknown"), "C2b", "fill"),
 ("F3_未执行无原因_事前未证", "F3", dict(issued_known=True, recorder_failure="F3_not_executed_unknown"), "C2a", "executable"),
 ("F3_异常价_已证填充", "F3", dict(issued_known=True, executable_proven=True, fill_proven=True, recorder_failure="F3_anomaly"), "C2b_slip_only", "slip_only"),
 ("F3_异常价_已证可执行填充未证", "F3", dict(issued_known=True, executable_proven=True, recorder_failure="F3_anomaly"), "C2b", "fill"),
 ("F3_异常价_事前未证", "F3", dict(issued_known=True, recorder_failure="F3_anomaly"), "C2a", "executable"),
 # B/C源缺口边界 (R4) 与非失败项 (R5)
 ("资格源isST缺口", "-", dict(issued_known=True, precheck_fail_proven=True, eligibility_source_gap=True), "B", "executable"),
 ("同故障资格未证兼竞价源挂", "F1", dict(issued_known=True, precheck_fail_proven=True, eligibility_source_gap=True, recorder_failure="F1_403"), "B", "executable"),
 ("signal或close缺失_已证填充", "-", dict(issued_known=True, executable_proven=True, fill_proven=True), "VALID", "none"),
 ("capture_ts缺失_已证填充", "-", dict(issued_known=True, executable_proven=True, fill_proven=True, capture_bad=True), "C2b_slip_only", "slip_only"),
 # A证据门 (2143)
 ("A_有心跳评估证据", "-", dict(claim_no_signal=True, evidence=True), "A", "none"),
 ("A_无证据改C1", "-", dict(claim_no_signal=True, evidence=False), "C1", "none"),
]

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

results = []
for name, f, case, exp_t, exp_r in CASES:
    t, r, audit = classify(case)
    results.append((name, f, t, r, audit))
    print(f"CASE {name} 2140={f} -> {t} rate_hit={r} audit={audit} expect={exp_t}/{exp_r}")
    check(f"case:{name}", (t, r) == (exp_t, exp_r))

cnt = Counter(t for _, _, t, _, _ in results)
print("TERMINAL_COUNTS", dict(sorted(cnt.items())), "total", sum(cnt.values()), "cases", len(CASES))
check("partition_no_double_no_漏", sum(cnt.values()) == len(CASES) and all(cnt[t] > 0 for t in
      ["A", "B", "C1", "C2a", "C2b", "C2b_slip_only", "GENUINE_UNFILLED", "VALID", "VALID_WARN"]),
      f"sum={sum(cnt.values())} n={len(CASES)}")
# 每种2140失败至少映射到2个不同2143终类(证明表象 alone 不决定归属, 须看证据阶段)
for f in ("F1", "F2", "F3"):
    terms = sorted({t for _, ff, t, _, _ in results if ff == f})
    print(f"MAP {f} -> {terms}")
    check(f"map_multi:{f}", len(terms) >= 2, str(terms))
# C族三亚型均被覆盖且rate_hit互斥: C1 none / C2a executable / C2b fill / slip_only 不打两率
hit = {}
for _, _, t, r, _ in results:
    hit.setdefault(t, set()).add(r)
check("C1_no_rate", hit["C1"] == {"none"}, str(hit["C1"]))
check("C2a_only_executable", hit["C2a"] == {"executable"}, str(hit["C2a"]))
check("C2b_only_fill", hit["C2b"] == {"fill"}, str(hit["C2b"]))
check("slip_only_no_rate", hit["C2b_slip_only"] == {"slip_only"}, str(hit["C2b_slip_only"]))
check("B_only_executable", hit["B"] == {"executable"}, str(hit["B"]))
check("genuine_not_recorder", all(a == "none" for _, _, t, _, a in results if t == "GENUINE_UNFILLED"))
# missing_days 只随C1: 构造日账, 同腿不双计
day = [classify(c)[0] for _, _, c, _, _ in CASES]
missing_days = sum(1 for t in day if t == "C1")
c2_legs = sum(1 for t in day if t in ("C2a", "C2b", "C2b_slip_only"))
print(f"LEDGER missing_day_legs={missing_days} C2_legs={c2_legs} disjoint_total={missing_days + c2_legs}")
check("missing_day_disjoint_C2", missing_days == cnt["C1"] and missing_days + c2_legs <= len(CASES))

n = len(checks); p = sum(1 for _, ok, _ in checks if ok)
print(f"SUMMARY checks={n} pass={p} fail={n-p}")
print("VERDICT mapping_aligned unique_attribution_R1_R6 dry_run_only no_fetch no_pass_claim")
raise SystemExit(0 if p == n else 1)
