#!/usr/bin/env python3
"""2123 纸面执行对账全链路干跑:2117三指标+2115记录器+模拟一日信号清单。
只干跑:构造信号/构造价,非真实行情;不联网、不真抓取、不装工作流、不下单。
链路:信号清单->可执行判定(2117)->2115 recorder.build_leg入账20字段
     ->填充率/滑点/可执行率(分腿+合并仅描述)->2117判停线检查。
判停只在里程碑n=30/43/97/385;一日样本未达里程碑只触发审计线、不判停/不判过。
另用独立构造的累计计数fixture验判停触发逻辑(与模拟日账本分开标注)。
口径注:2117填充分母原文「可执行且到达意向时点的腿;封死/停牌/整手不可行计未填充」
两分句有张力;本干跑取与不变量 filled<=executable<=issued 一致的读法:
尝试腿=可执行腿,封死/停牌/资格误纳/带外记不可执行(不入填充分母),
结果不可核实(缺竞价快照)记尝试未填充(2117保守口径)。此读法未核实,待预注册澄清。
"""
import ast
import importlib.util
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REC_PATH = os.path.join(HERE, "..", "2115_任务", "recorder.py")
spec = importlib.util.spec_from_file_location("recorder2115", REC_PATH)
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)

DAY = "2026-12-14"  # 构造模拟日,非真实交易记录

# ---- 模拟一日信号清单(构造数;code为构造示例,非真实行情) ----
# executable/filled/reason 按2117定义预先标注;recorder字段喂2115 build_leg。
# slip目标(%):买 first=auction*(1+slip/100);卖 first=auction*(1-slip/100),auction统一10.00便于手算。
def leg(sid, stratum, side, code, executable, filled, reason, status=None,
        auction=10.0, first=None, notes=""):
    return dict(sid=sid, stratum=stratum, side=side, code=code,
                executable=executable, filled=filled, reason=reason,
                status=status, auction=auction, first=first, notes=notes)

SIGNALS = [
    # 62入场 x3:1成交 / 1封死涨停 / 1资格误纳(ST)
    leg("S01", "62_entry", "buy", "600001", 1, 1, "filled", first=10.008),          # slip +0.08
    leg("S02", "62_entry", "buy", "600002", 0, 0, "sealed_limit", status="sealed_limit", first=10.0),
    leg("S03", "62_entry", "buy", "600003", 0, 0, "ineligible_ST_misinclusion", status="not_executed"),
    # W4 x4:2成交 / 1成交但首分钟缺失(填充、滑点缺失) / 1开盘落带外[0.96,0.97]
    leg("S04", "W4", "buy", "600004", 1, 1, "filled", first=10.02),                 # slip +0.20
    leg("S05", "W4", "buy", "600005", 1, 1, "filled", first=9.995),                 # slip -0.05(有利)
    leg("S06", "W4", "buy", "600006", 1, 1, "filled_missing_first_min", first=None),
    leg("S07", "W4", "buy", "600007", 0, 0, "band_outside_0.96_0.97", status="not_executed"),
    # 恐慌入场 x2:1成交 / 1停牌
    leg("S08", "PANIC_entry", "buy", "600008", 1, 1, "filled", first=10.018),       # slip +0.18
    leg("S09", "PANIC_entry", "buy", "600009", 0, 0, "suspended", status="suspended", auction=None),
    # 正式09:32 x2:1成交 / 1缺竞价快照不可核实(尝试未填充,保守口径)
    leg("S10", "formal0932", "buy", "600010", 1, 1, "filled", first=10.004),        # slip +0.04
    leg("S11", "formal0932", "buy", "600011", 1, 0, "unverifiable_missing_auction", auction=None, first=10.01),
    # 62离场 x1:卖成交
    leg("S12", "62_exit", "sell", "600012", 1, 1, "filled", first=9.988),           # 卖 slip +0.12
]

# ---- 2115记录器入账(全部12信号逐腿20字段) ----
rows = []
for s in SIGNALS:
    inp = dict(trade_id=f"SIM2123-{s['sid']}", leg_id=f"SIM2123-{s['sid']}-{s['side']}",
               strategy_id=s["stratum"], signal_date="2026-12-11", leg_date=DAY,
               side=s["side"], code=s["code"], signal_price=10.0,
               auction_price=s["auction"], auction_source="sim_snapshot 09:25:00",
               close_price=10.05, price_source="sim_daily_raw",
               notes=f"simulated dry-run only; stratum={s['stratum']} reason={s['reason']}")
    if s["first"] is not None:
        inp["first_min"] = {"definition": "bar_close", "bar_label": "end",
                            "bars": [{"time": "09:31", "close": s["first"]}]}
    if s["status"]:
        inp["status"] = s["status"]
    rows.append(rec.build_leg(inp))

print("== 2123 simulated trading day (constructed signals/prices, NOT market data) ==")
print(f"day={DAY} signals={len(SIGNALS)} recorder=2115 build_leg 20fields metrics=2117 preregistered")
print("\n[LEDGER signal -> executable/filled -> recorder]")
for s, r in zip(SIGNALS, rows):
    slip = f"{float(r['slippage_pct']):+.4f}" if r["slippage_pct"] != "" else "  blank"
    print(f"{s['sid']} {s['stratum']:<12} {s['side']:<4} code={s['code']} "
          f"executable={s['executable']} filled={s['filled']} reason={s['reason']:<32} "
          f"valid_flag={r['valid_flag']} missing_reason={r['missing_reason']:<18} slippage_pct={slip}")

# ---- 2117三指标(分腿判定层;合并仅描述) ----
def metrics(sub):
    issued = len(sub)
    exe = sum(s["executable"] for s in sub)
    filled = sum(s["filled"] for s in sub)
    attempted = exe  # 本干跑读法:尝试=可执行(见docstring,未核实)
    slips = sorted(float(r["slippage_pct"]) for s, r in zip(SIGNALS, rows)
                   if s in sub and r["slippage_pct"] != "")
    unverifiable = sum(1 for s in sub if s["executable"] and
                       s["reason"].startswith(("unverifiable", "filled_missing")))
    return dict(issued=issued, executable=exe, filled=filled, attempted=attempted,
                exec_rate=exe / issued if issued else None,
                fill_rate=filled / attempted if attempted else None,
                slips=slips,
                slip_median=statistics.median(slips) if slips else None,
                slip_gt015=sum(1 for x in slips if x > 0.15),
                unverifiable=unverifiable,
                unverifiable_rate=unverifiable / attempted if attempted else None)

strata = ["62_entry", "W4", "PANIC_entry", "formal0932", "62_exit"]
print("\n[METRICS 2117 three indicators, per stratum; ALL descriptive only, no pooled judgment]")
M = {}
for st in strata + ["ALL"]:
    sub = SIGNALS if st == "ALL" else [s for s in SIGNALS if s["stratum"] == st]
    m = metrics(sub)
    M[st] = m
    med = f"{m['slip_median']:+.4f}" if m["slip_median"] is not None else "n/a"
    print(f"{st:<12} issued={m['issued']} executable={m['executable']} exec_rate={m['exec_rate']:.4f} "
          f"attempted={m['attempted']} filled={m['filled']} fill_rate={m['fill_rate']:.4f} "
          f"slip_n={len(m['slips'])} slip_median%={med} slip_gt0.15={m['slip_gt015']} "
          f"unverifiable={m['unverifiable']}/{m['attempted']}={m['unverifiable_rate']:.4f}")
summ = rec.summarize(rows)
print(f"recorder_summarize n_legs={summ['n_legs']} n_valid={summ['n_valid']} "
      f"missing_rate={summ['missing_rate']:.4f} slippage_median={summ['slippage_median']:.4f} "
      f"verdict={summ['verdict']}")

# ---- 2117判停线检查 ----
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))

MILESTONES = (30, 43, 97, 385)

def judge_rate(k, n, thr=0.90):
    """2117:只在里程碑判定;Wilson上界<thr判停,下界>=thr执行达标,否则未判定。"""
    if n not in MILESTONES:
        return "not_milestone_no_verdict"
    lo, hi = wilson(k, n)
    if hi < thr:
        return "STOP_wilson_upper_lt_0.90"
    if lo >= thr:
        return "EXEC_OK_wilson_lower_ge_0.90"
    return "inconclusive_continue"

def audit_rate(k, n):
    """点估计<95%触发审计(任何n);不等于判停。"""
    return "AUDIT_point_lt_0.95" if n and k / n < 0.95 else "no_audit"

def judge_slippage(slips, n_buy, n_sell, unverifiable_rate=0.0):
    """2117/1665:缺失>30%不判定;>10%审计;有效>=30且买卖各>=10才判中位。"""
    if unverifiable_rate > 0.30:
        return "NO_JUDGMENT_missing_gt_0.30"
    if len(slips) < 30 or n_buy < 10 or n_sell < 10:
        return "not_enough_valid_legs_no_verdict"
    med = statistics.median(slips)
    if med > 0.15:
        return "DOWNGRADE_median_gt_0.15"
    if med > 0.10:
        return "WARNING_median_in_0.10_0.15"
    return "CONSISTENT_median_le_0.10_proxy_only"

print("\n[STOP-LINE CHECK on simulated day: n far below first milestone 30]")
for st in strata:
    m = M[st]
    print(f"{st:<12} exec {m['executable']}/{m['issued']} judge={judge_rate(m['executable'], m['issued'])} "
          f"audit={audit_rate(m['executable'], m['issued'])} | "
          f"fill {m['filled']}/{m['attempted']} judge={judge_rate(m['filled'], m['attempted'])} "
          f"audit={audit_rate(m['filled'], m['attempted'])}")
allm = M["ALL"]
day_slip_verdict = judge_slippage(allm["slips"], 5, 1, allm["unverifiable_rate"])
print(f"ALL(descriptive) exec {allm['executable']}/{allm['issued']}={allm['exec_rate']:.4f} "
      f"fill {allm['filled']}/{allm['attempted']}={allm['fill_rate']:.4f} "
      f"unverifiable_rate={allm['unverifiable_rate']:.4f} (audit>0.10, no-judgment>0.30)")
print(f"slippage day verdict={day_slip_verdict} (valid={len(allm['slips'])}<30, buy=5 sell=1)")

print("\n[STOP-LINE TRIGGER FIXTURES: synthetic cumulative counters, separate from day ledger]")
fixtures = [(23, 30), (24, 30), (34, 43), (43, 43), (81, 97), (82, 97), (94, 97),
            (334, 385), (359, 385), (0, 29), (29, 29)]
F = {}
for k, n in fixtures:
    lo, hi = wilson(k, n)
    F[(k, n)] = judge_rate(k, n)
    print(f"k={k} n={n} rate={k/n:.4f} wilson95=[{lo:.4f},{hi:.4f}] judge={F[(k,n)]} audit={audit_rate(k,n)}")
slip_fix = {
    "median0.16_30legs": judge_slippage([0.16] * 30, 15, 15),
    "median0.12_30legs": judge_slippage([0.12] * 30, 15, 15),
    "median0.09_30legs": judge_slippage([0.09] * 30, 15, 15),
    "29legs": judge_slippage([0.16] * 29, 15, 14),
    "buy9": judge_slippage([0.16] * 30, 9, 21),
    "missing0.31": judge_slippage([0.16] * 30, 15, 15, unverifiable_rate=0.31),
}
for k, v in slip_fix.items():
    print(f"slippage_fixture {k} -> {v}")

# ---- checks(期望值手算写死) ----
checks = []
def chk(name, cond, detail=""):
    checks.append(bool(cond))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

chk("recorder_20fields_all_rows", all(list(r.keys()) == rec.FIELDS for r in rows), f"rows={len(rows)}")
chk("ledger_counts_handcalc", (allm["issued"], allm["executable"], allm["filled"]) == (12, 8, 7),
    f"issued/executable/filled={allm['issued']}/{allm['executable']}/{allm['filled']} expect 12/8/7")
chk("invariant_filled_le_exe_le_issued_all_strata",
    all(M[st]["filled"] <= M[st]["executable"] <= M[st]["issued"] for st in strata + ["ALL"]))
chk("exec_rate_handcalc", abs(allm["exec_rate"] - 8 / 12) < 1e-12, f"{allm['exec_rate']:.4f} expect 0.6667")
chk("fill_rate_handcalc", abs(allm["fill_rate"] - 7 / 8) < 1e-12, f"{allm['fill_rate']:.4f} expect 0.8750")
chk("per_stratum_exec_fill_handcalc",
    (M["62_entry"]["executable"], M["62_entry"]["issued"]) == (1, 3) and
    (M["W4"]["executable"], M["W4"]["filled"], M["W4"]["issued"]) == (3, 3, 4) and
    (M["formal0932"]["filled"], M["formal0932"]["attempted"]) == (1, 2) and
    (M["62_exit"]["filled"], M["62_exit"]["attempted"]) == (1, 1))
exp_slips = [-0.05, 0.04, 0.08, 0.12, 0.18, 0.20]
chk("slippage_values_handcalc", len(allm["slips"]) == 6 and
    all(abs(a - b) < 1e-9 for a, b in zip(allm["slips"], exp_slips)),
    f"slips={[round(x,4) for x in allm['slips']]}")
chk("slippage_median_handcalc", abs(allm["slip_median"] - 0.10) < 1e-9,
    f"median={allm['slip_median']:.4f} expect (0.08+0.12)/2=0.1000")
chk("slippage_gt015_share_handcalc", allm["slip_gt015"] == 2, "0.18/0.20 two of six")
chk("recorder_valid_missing_handcalc", (summ["n_valid"], summ["n_missing"]) == (6, 6)
    and abs(summ["missing_rate"] - 0.5) < 1e-12,
    "valid6: S01/S04/S05/S08/S10/S12; missing6: sealed/ST/notexec x2/missing_first/suspended/missing_auction")
chk("missing_reasons_coverage",
    [r["missing_reason"] for r in rows] == ["none", "sealed_limit", "not_executed", "none", "none",
    "missing_first_min", "not_executed", "none", "suspended", "none", "missing_auction", "none"])
chk("filled_but_slippage_missing_S06", SIGNALS[5]["filled"] == 1 and rows[5]["slippage_pct"] == ""
    and rows[5]["missing_reason"] == "missing_first_min",
    "fill and slippage-valid are different denominators")
chk("unverifiable_conservative_unfilled_S11", SIGNALS[10]["executable"] == 1
    and SIGNALS[10]["filled"] == 0 and rows[10]["missing_reason"] == "missing_auction")
chk("unverifiable_rate_handcalc", abs(allm["unverifiable_rate"] - 2 / 8) < 1e-12,
    f"{allm['unverifiable_rate']:.4f} expect 0.2500 audit>0.10 not>0.30")
chk("day_below_milestone_no_verdict",
    all(judge_rate(M[st]["executable"], M[st]["issued"]) == "not_milestone_no_verdict" for st in strata)
    and day_slip_verdict == "not_enough_valid_legs_no_verdict")
chk("day_audit_triggers", audit_rate(8, 12) == "AUDIT_point_lt_0.95"
    and audit_rate(7, 8) == "AUDIT_point_lt_0.95" and audit_rate(3, 3) == "no_audit")
chk("wilson_stop_n30_k23", F[(23, 30)] == "STOP_wilson_upper_lt_0.90")
chk("wilson_inconclusive_n30_k24", F[(24, 30)] == "inconclusive_continue")
chk("wilson_stop_n43_k34_ok_k43", F[(34, 43)] == "STOP_wilson_upper_lt_0.90"
    and F[(43, 43)] == "EXEC_OK_wilson_lower_ge_0.90")
chk("wilson_n97_boundaries_2117", F[(81, 97)] == "STOP_wilson_upper_lt_0.90"
    and F[(82, 97)] == "inconclusive_continue" and F[(94, 97)] == "EXEC_OK_wilson_lower_ge_0.90")
chk("wilson_n385_boundaries_2117", F[(334, 385)] == "STOP_wilson_upper_lt_0.90"
    and F[(359, 385)] == "EXEC_OK_wilson_lower_ge_0.90")
chk("no_peeking_off_milestone", F[(0, 29)] == "not_milestone_no_verdict"
    and F[(29, 29)] == "not_milestone_no_verdict", "gross failure/perfect before n=30 still no verdict")
chk("slippage_gate_downgrade_warning_consistent",
    slip_fix["median0.16_30legs"].startswith("DOWNGRADE")
    and slip_fix["median0.12_30legs"].startswith("WARNING")
    and slip_fix["median0.09_30legs"].startswith("CONSISTENT"))
chk("slippage_gate_sample_and_missing_guards",
    slip_fix["29legs"] == "not_enough_valid_legs_no_verdict"
    and slip_fix["buy9"] == "not_enough_valid_legs_no_verdict"
    and slip_fix["missing0.31"] == "NO_JUDGMENT_missing_gt_0.30")
_imports = {a.name.split(".")[0] for n in ast.walk(ast.parse(
    open(os.path.abspath(__file__), encoding="utf-8").read()))
    if isinstance(n, ast.Import) for a in n.names}
chk("no_network_imports", not (_imports & {"requests", "urllib", "socket", "http"}),
    f"imports={sorted(_imports)}")
chk("recorder_record_only_verdict", summ["verdict"] == "record_only_no_w4_kill_line_in_1665_unverified",
    "2115 recorder itself gives no verdict; judgment layer is 2117 judge_* here")

npass = sum(checks)
print(f"\nSUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass}")
print("VERDICT dry_run_only simulated_day exec=8/12 fill=7/8 slip_median=0.1000%(n=6) "
      "below_milestone_no_stop_no_pass audit_triggered real_fetch=NO workflow=NO unverified=real_rates")
assert npass == len(checks)
