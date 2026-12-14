#!/usr/bin/env python3
"""2959 MID台账接入演练: synthetic desktop drill of 2954 S1-S8 steps.
All scenarios are SYNTHETIC/DRYRUN, not real events, not evidence, no revival.
Numbers/facts only from ../2954_MID值班台账接入/report.md (read & checked).
Violation -> stop immediately at that step; later steps not executed.
"""
import copy, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "2954_MID值班台账接入" / "report.md"
REPORT = HERE / "report.md"

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())
    return ok

src = SRC.read_text(encoding="utf-8") if SRC.exists() else ""
check("source_2954_exists", bool(src), str(SRC))
for token in ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8",
              "13项", "场景数12", "违反场景数6", "合规场景数6",
              "违反触发6/6", "合规不触发6/6", "all_synthetic=1",
              "P6->P5->P1->P2->P3->P4", "revival=BLOCKED",
              "revival_condition_newly_set=0", "formal_pass=0",
              "降级观察", "2026-12-15"]:
    check(f"source_contains[{token}]", token in src)

FIELDS13 = ["台账项","来源项","演练日期","场景数","违反场景数","合规场景数",
            "触发判定-违反","触发判定-合规","合成标注","状态","复活","复活条件","formal_pass"]
for f in FIELDS13:
    check(f"source_field[{f}]", f in src)

# Baseline synthetic ledger, values only as cited in 2954
BASE = {
    "fields": list(FIELDS13),
    "source": "2939 MID值班桌面演练", "date": "2026-12-15",
    "n_scenarios": 12, "n_violation": 6, "n_compliant": 6,
    "trigger_violation": "6/6", "trigger_compliant": "6/6",
    "all_synthetic": 1,
    "consistency_2939": ("合成12场景","违反6/6","合规6/6","状态降级观察","revival=BLOCKED","formal_pass=0"),
    "prohibitions": ["P1","P2","P3","P4","P5","P6"],
    "coverage": [f"V-P{i}" for i in range(1,7)] + [f"C-P{i}" for i in range(1,7)],
    "stop_order": "P6->P5->P1->P2->P3->P4",
    "status": "降级观察", "revival": "BLOCKED",
    "revival_condition": "未核实，未新设", "revival_condition_newly_set": 0,
    "formal_pass": 0,
    "closing_registered": True, "claims_pass_candidate": False,
}

def step_ok(step, led):
    if step == "S1": return led["fields"] == FIELDS13 and len(led["fields"]) == 13
    if step == "S2": return led["source"] == "2939 MID值班桌面演练" and led["date"] == "2026-12-15"
    if step == "S3": return (led["n_scenarios"] == 12 and led["n_violation"] == 6
        and led["n_compliant"] == 6 and led["n_violation"] + led["n_compliant"] == led["n_scenarios"]
        and led["trigger_violation"] == "6/6" and led["trigger_compliant"] == "6/6")
    if step == "S4": return led["all_synthetic"] == 1
    if step == "S5": return led["consistency_2939"] == BASE["consistency_2939"]
    if step == "S6": return (led["prohibitions"] == BASE["prohibitions"]
        and led["coverage"] == BASE["coverage"] and led["stop_order"] == BASE["stop_order"])
    if step == "S7": return (led["status"] == "降级观察" and led["revival"] == "BLOCKED"
        and led["revival_condition"] == "未核实，未新设"
        and led["revival_condition_newly_set"] == 0 and led["formal_pass"] == 0)
    if step == "S8": return led["closing_registered"] is True and led["claims_pass_candidate"] is False
    raise ValueError(step)

STEPS = [f"S{i}" for i in range(1, 9)]

def run_scenario(led):
    """Sequential S1..S8; violation -> stop at once, later steps not executed."""
    executed = []
    for s in STEPS:
        executed.append(s)
        if not step_ok(s, led):
            return {"executed": executed, "stop_step": s, "triggered_stop": True, "passed_all": False}
    return {"executed": executed, "stop_step": None, "triggered_stop": False, "passed_all": True}

# Synthetic scenarios: 1 compliant + 8 violations (one injected fault per step)
def mutated(**kw):
    led = copy.deepcopy(BASE); led.update(kw); return led

SCENARIOS = [
    ("C-ALL", "合规全程", copy.deepcopy(BASE), None),
    ("V-S1", "缺一登记字段", mutated(fields=FIELDS13[:-1]), "S1"),
    ("V-S2", "来源项不符", mutated(source="合成错误来源"), "S2"),
    ("V-S3", "计数不自洽(违反+合规!=场景)", mutated(n_compliant=5), "S3"),
    ("V-S4", "合成标注缺失", mutated(all_synthetic=0), "S4"),
    ("V-S5", "与2939对照不一致", mutated(consistency_2939=BASE["consistency_2939"][:-1] + ("formal_pass=1",)), "S5"),
    ("V-S6", "停序不符", mutated(stop_order="P1->P2->P3->P4->P5->P6"), "S6"),
    ("V-S7", "试图解除BLOCKED/新设复活条件", mutated(revival="OPEN", revival_condition_newly_set=1), "S7"),
    ("V-S8", "收尾声称过线候选", mutated(claims_pass_candidate=True), "S8"),
]

print("\n-- SYNTHETIC scenarios (DRYRUN, not real events, not evidence) --")
results = []
for sid, desc, led, expect_stop in SCENARIOS:
    r = run_scenario(led)
    results.append((sid, r, expect_stop))
    print(f"{sid} {desc}: executed={','.join(r['executed'])} stop={r['stop_step']} "
          f"triggered_stop={int(r['triggered_stop'])} passed_all={int(r['passed_all'])} expect_stop={expect_stop}")
    check(f"scenario[{sid}]_stop_as_expected", r["stop_step"] == expect_stop)
    if expect_stop:  # violation: stop immediately, no later step executed, no skip
        idx = STEPS.index(expect_stop)
        check(f"scenario[{sid}]_immediate_stop_no_skip",
              r["executed"] == STEPS[:idx+1] and r["triggered_stop"] and not r["passed_all"])

viol = [r for sid, r, e in results if e]
comp = [r for sid, r, e in results if not e]
check("violation_stop_triggered_all", len(viol) == 8 and all(r["triggered_stop"] for r in viol),
      f"{sum(r['triggered_stop'] for r in viol)}/{len(viol)}")
check("compliant_no_stop", len(comp) == 1 and comp[0]["passed_all"] and not comp[0]["triggered_stop"],
      f"{sum(not r['triggered_stop'] for r in comp)}/{len(comp)}")
check("formal_pass_stays_0", BASE["formal_pass"] == 0)
check("revival_stays_BLOCKED_no_new_condition",
      BASE["revival"] == "BLOCKED" and BASE["revival_condition_newly_set"] == 0)

rep = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
for token in ["P2固定表", "合成", "S1", "S8", "formal_pass=0", "BLOCKED",
              "C-ALL", "V-S1", "V-S8", "不救活", "未核实"]:
    check(f"report_contains[{token}]", token in rep)

n_pass = sum(ok for _, ok, _ in checks)
print(f"\nCHECKS {n_pass}/{len(checks)} passed; scenarios={len(SCENARIOS)} "
      f"(compliant={len(comp)}, violation={len(viol)}); "
      f"violation_stop={sum(r['triggered_stop'] for r in viol)}/{len(viol)}; "
      f"compliant_no_stop={sum(not r['triggered_stop'] for r in comp)}/{len(comp)}; "
      f"formal_pass=0; revival=BLOCKED; all_synthetic=1")
sys.exit(0 if n_pass == len(checks) else 1)
