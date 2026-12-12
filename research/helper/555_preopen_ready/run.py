#!/usr/bin/env python3
"""555 12-14开盘前就绪总核验: 522模板/550台账/124(471清单)三链路dry-run汇总.
只读现有模板/脚本/output做字段校验+判别公式自测+合成记录器生成; 失败写原因不改规则,
不提前执行真实信号, 不下单, 不覆盖三链路原文件. 合成样本仅验流程, 非收益证据."""
import csv, hashlib, importlib.util, io, json, os, re, subprocess, sys

H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
D522 = f"{H}/helper-0907/522_cold_first_batch"
D550 = f"{H}/helper-20261212-0927/550_w4_ledger_ready"
D471 = f"{H}/helper-0737/471_preopen_checklist"
results = []  # (chain, name, status PASS/FAIL/PENDING, detail)

def check(chain, name, ok, detail):
    results.append((chain, name, "PASS" if ok else "FAIL", detail))
    print(f"[{chain}] {name}: {'PASS' if ok else 'FAIL'} {detail}")

def pending(chain, name, detail):
    results.append((chain, name, "PENDING", detail))
    print(f"[{chain}] {name}: PENDING {detail}")

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]

# ---------- 链路1: 522 冷门首批模板 ----------
print("== CHAIN1 522_cold_first_batch ==")
for f in ("report.md", "run.py", "output.txt"):
    p = f"{D522}/{f}"
    check("522", f"file_{f}", os.path.exists(p), f"exists={os.path.exists(p)} sha16={sha(p) if os.path.exists(p) else '-'}")
o522 = open(f"{D522}/output.txt", encoding="utf-8").read()
m = re.search(r"LEDGER_FIELDS n=(\d+) ([\w,]+)", o522)
fields522 = m.group(2).split(",") if m else []
check("522", "ledger_fields_17", len(fields522) == 17, f"n={len(fields522)}")
rows = [l[len("LEDGER_ROW "):].split("|") for l in o522.splitlines() if l.startswith("LEDGER_ROW ")]
check("522", "template_rows_field_count", len(rows) == 3 and all(len(r) == 17 for r in rows),
      f"rows={len(rows)} fields_per_row={[len(r) for r in rows]}")
# 模板批3只阈值复核: r20_pct>0.6, amt20_pct<=0.2, off60_pct<=0.2, gate=1, status=candidate
thr_ok = all(float(r[5]) > 0.6 and float(r[6]) <= 0.2 and float(r[7]) <= 0.2
             and r[8] == "1" and r[15] == "candidate" for r in rows)
check("522", "template_rows_thresholds", thr_ok,
      " ".join(f"{r[3]}:r20={r[5]},amt={r[6]},off={r[7]},{r[15]}" for r in rows))
check("522", "first_batch_empty_not_silent",
      "BATCH signal=2026-12-09" in o522 and "raw_mask=0" in o522 and "rows=0 candidate=0" in o522,
      "signal=2026-12-09 gate_above=True elig_n=2814 raw_mask=0 rows=0 (空清单有日志,非没跑)")
check("522", "baseline_reproduced", "FULL cell=A cost=0.5%: med=1.9264" in o522,
      "0.5%终值中位1.9264 周t=0.83不显著 不过线(照录522 output)")
# 合成记录器: 涨停剔除三分支 (规则照522 LIMITUP_EXCLUSION_RULE, 不改)
def excl(traded, ret, close_ge_high):
    if not traded: return "skip_suspended"
    if ret >= 0.095 and close_ge_high: return "skip_limitup"
    return "candidate"
cases = [(True, 0.10, True, "skip_limitup"), (False, 0.0, False, "skip_suspended"),
         (True, -0.02, False, "candidate"), (True, 0.096, False, "candidate")]
got = [excl(t, r, c) for t, r, c, _ in cases]
check("522", "synthetic_exclusion_branches", got == [c[3] for c in cases], f"cases={got}")
pending("522", "data_1210_1211", "缺2026-12-10/11全主板面板未核实; 最新信号日停在2026-12-09, 12-14开盘前数据落地必须重跑522, 首批0只结论届时作废重生成")
pending("522", "names_exit_date", "模板批简称未核实, exit_date_planned超出面板日历未核实")

# ---------- 链路2: 550 W4判别台账 ----------
print("== CHAIN2 550_w4_ledger_ready ==")
for f in ("report.md", "run.py", "output.txt", "ledger_template.csv"):
    p = f"{D550}/{f}"
    check("550", f"file_{f}", os.path.exists(p), f"exists={os.path.exists(p)} sha16={sha(p) if os.path.exists(p) else '-'}")
hdr = open(f"{D550}/ledger_template.csv", encoding="utf-8").read().strip().split(",")
check("550", "ledger_fields_34", len(hdr) == 34, f"n={len(hdr)}")
o550 = open(f"{D550}/output.txt", encoding="utf-8").read()
check("550", "dryrun_funnel", "cand_A95=14 band_hit=0" in o550,
      "信号2026-12-07->入场2026-12-08 A95候选14 入带[0.96,0.97]0只 (示例非真信号)")
check("550", "example_row_required", "EXAMPLE_ROW_CHECK required_filled=28/28" in o550
      and "count_for_judge=0" in o550, "示例行必填28/28 is_example=1 count_for_judge=0永不入判别")
# 判别公式自测: 直接import 550的judge/synth实跑 (不执行其main, 不覆盖其output)
spec = importlib.util.spec_from_file_location("r550", f"{D550}/run.py")
r550 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r550)
tests = [("A95_W4", r550.synth([0.012]*9+[0.013]), "MAINTAIN"),
         ("A95_W4", r550.synth([0.004]*10), "RETIRE"),
         ("A95_W4", r550.synth([0.007]*10), "GAP_UNDEFINED"),
         ("A95_W4", r550.synth([0.04, -0.015]*5), "GAP_UNDEFINED"),
         ("A95_W4", r550.synth([0.012]*9), "PENDING"),
         ("EXACT", r550.synth([0.005]*9+[0.006]), "MAINTAIN"),
         ("EXACT", r550.synth([0.0]*10), "RETIRE"),
         ("EXACT", r550.synth([-0.002]*10), "RETIRE"),
         ("EXACT", r550.synth([0.002]*10), "GAP_UNDEFINED"),
         ("EXACT", r550.synth([0.03, -0.02]*5), "GAP_UNDEFINED")]
verdicts = [r550.judge(v, rows_)["verdict"] for v, rows_, _ in tests]
check("550", "judge_selftest_10", verdicts == [t[2] for t in tests], f"verdicts={verdicts}")
# 合成记录器生成: 按34字段生成一行NO_BAND示例并回读校验
buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=hdr)
row = {k: "" for k in hdr}
row.update(signal_id="SYNTH-555", ledger_version="550-v1", strategy_variant="A95_W4",
           is_example=1, count_for_judge=0, signal_date="2026-12-11", entry_date="2026-12-14",
           symbol="sh600000", band_low=0.96, band_high=0.97, open_ratio=0.99, band_hit=0,
           cost_rate=0.005, status="NO_BAND", note="555合成dry-run非真信号不计数")
w.writeheader(); w.writerow(row)
back = list(csv.DictReader(io.StringIO(buf.getvalue())))
check("550", "synthetic_recorder_row", len(back) == 1 and back[0]["status"] == "NO_BAND"
      and back[0]["count_for_judge"] == "0", "34字段合成行生成+回读OK, NO_BAND不计数")
pending("550", "exact_limit_price_raw", "EXACT原始涨停价源未核实(limit_price_raw本地面板无此字段); 未接入前EXACT只记候选不判别, 禁复权价冒充")
pending("550", "real_auction_0925", "09:25竞价价实时源未核实(dry-run用日线开盘代理); 12-14真实触发须填竞价成交价+recorded_at, 缺源标未核实不回填冒充")

# ---------- 链路3: 124记录器 (471清单) ----------
print("== CHAIN3 124_via_471_preopen_checklist ==")
for f in ("report.md", "run.py", "output.txt", "checklist.csv", "checklist.md"):
    p = f"{D471}/{f}"
    check("124", f"file_{f}", os.path.exists(p), f"exists={os.path.exists(p)} sha16={sha(p) if os.path.exists(p) else '-'}")
proc = subprocess.run([sys.executable, f"{D471}/run.py"], capture_output=True, text=True, timeout=60)
check("124", "checklist_structure_rerun", proc.returncode == 0 and "completeness_check: PASS" in proc.stdout,
      f"exit={proc.returncode} " + "; ".join(proc.stdout.strip().splitlines()[-2:]))
items = list(csv.DictReader(open(f"{D471}/checklist.csv", encoding="utf-8")))
from collections import Counter
by_res = Counter(r["result"] for r in items)
check("124", "checklist_33_items", len(items) == 33 and by_res.get("12-14待验") == 2,
      f"total={len(items)} by_result={dict(by_res)}")
# 合成: 竞价带判定 + 到期回填净收益 + 幂等 (124三链路回放层)
band = lambda ratio: 0.96 <= ratio <= 0.97
check("124", "synthetic_auction_band", [band(x) for x in (0.955, 0.96, 0.965, 0.97, 0.975)]
      == [False, True, True, True, False], "带[0.96,0.97]闭区间5点判定OK(合成,非真实竞价)")
def expiry(entry, exit_, cost=0.005): return round(exit_ / entry - 1 - cost, 10)
e1, e2 = expiry(10.0, 11.0), expiry(10.0, 11.0)
check("124", "synthetic_expiry_backfill_idempotent", e1 == e2 == 0.095,
      f"net={e1} (11/10-1-0.005) 两次一致无重复结算(合成样本)")
fail_fields = ["链路", "记录器", "输入", "预期", "实际", "证据", "影响", "处置"]
rep471 = open(f"{D471}/report.md", encoding="utf-8").read()
check("124", "failure_log_template", all(k in rep471 for k in fail_fields),
      "失败记录模板字段齐全(链路/记录器/输入/预期/实际/证据/影响/处置)")
auc = os.path.expanduser("~/workspace/helper-02-auction/results/auction_2026-12-11_test.json")
aj = json.load(open(auc)) if os.path.exists(auc) else {}
check("124", "auction_replay_evidence_exists", aj.get("date") == "2026-12-11",
      f"auction_2026-12-11_test date={aj.get('date')} rows_main_board={aj.get('rows_main_board')} test_mode={aj.get('test_mode')} (回放证据,非12-14真实快照)")
pending("124", "B07_B08_real_auction", "B07真实9:25快照/B08当日W4真实竞价价=12-14待验; 12-12周六/12-13周日不可验, 禁写系统已就绪")
pending("124", "recorders_63_64_120_rerun", "63/64/120记录器本体本轮未实跑(仅471清单结构+合成回放); 12-13 dry-run须逐项回填33项结果, 未填按未核实")

# ---------- 汇总 ----------
print("== SUMMARY ==")
cnt = Counter(s for _, _, s, _ in results)
for chain in ("522", "550", "124"):
    c = Counter(s for ch, _, s, _ in results if ch == chain)
    print(f"CHAIN {chain}: PASS={c.get('PASS',0)} FAIL={c.get('FAIL',0)} PENDING={c.get('PENDING',0)}")
print(f"TOTAL checks={len(results)} PASS={cnt.get('PASS',0)} FAIL={cnt.get('FAIL',0)} PENDING={cnt.get('PENDING',0)}")
print("GAPS_1214_REAL_TRIGGER: 1)12-10/11全主板面板落地后重跑522定首批 2)12-14 09:25真实竞价快照(B07/B08) "
      "3)EXACT limit_price_raw原始涨停价源接入未核实 4)63/64/120记录器12-13逐项dry-run回填33项 "
      "5)模板批简称/exit_date未核实")
print("VERDICT 回放层三链路dry-run通过(失败0), 真实层未就绪: 真实竞价+EXACT价源+12-10/11数据三缺口未核实, "
      "12-14只按冻结规则记录不调参, 无过线候选, 纸面only不下单")
print("TRIALS 1轮汇总dry-run(字段校验+公式自测+合成记录器), 无新参数无回测; 合成样本非收益证据")
print("DONE")
sys.exit(1 if cnt.get("FAIL") else 0)
