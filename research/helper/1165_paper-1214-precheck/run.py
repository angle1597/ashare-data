#!/usr/bin/env python3
"""1165: paper-candidate 2026-12-14 precheck (read-only).

PAT get-file pulls 1152 + 1160 report.md/run.py/output.txt from
angle1597/ashare-data, parses 63-recorder holdings/free slots and the
12-14 candidate-generation preconditions. No rule change, no orders,
no repo writes, no TODO edits. Real 09:25 auction = unverified.
"""
import hashlib, json, os, re, subprocess, sys

PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
DIRS = ["1152_recorder-venv-rerun", "1160_1214-auction-checklist-script"]
FILES = [f"research/helper/{d}/{f}" for d in DIRS for f in ("report.md", "run.py", "output.txt")]

checks = []
def check(name, ok, detail):
    """ok True=PASS, False=FAIL, None=UNVERIFIED/blocker-unverified."""
    checks.append((name, ok, detail))
    mark = "PASS" if ok is True else ("FAIL" if ok is False else "UNVERIFIED")
    print(f"[{mark}] {name}: {detail}")
    return ok

def pat_get(path):
    r = subprocess.run(["python3", PAT, "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return None, ""
    d = json.loads(r.stdout)
    return d, d.get("content", "")

def main():
    src = {}
    for p in FILES:
        d, content = pat_get(p)
        src[p] = content
        print(f"fetch path={p} status={d.get('status') if d else 'ERR'} "
              f"sha={str(d.get('sha'))[:12] if d else '-'} chars={len(content)} "
              f"sha256={hashlib.sha256(content.encode()).hexdigest()[:16]}")
    check("fetch_all_6", all(src[p] for p in FILES),
          f"{sum(bool(src[p]) for p in FILES)}/6 files non-empty (1152+1160 x report/run/output)")

    out1152 = src["research/helper/1152_recorder-venv-rerun/output.txt"]
    rep1152 = src["research/helper/1152_recorder-venv-rerun/report.md"]
    out1160 = src["research/helper/1160_1214-auction-checklist-script/output.txt"]
    rep1160 = src["research/helper/1160_1214-auction-checklist-script/report.md"]
    run1160 = src["research/helper/1160_1214-auction-checklist-script/run.py"]

    # --- 63 recorder: holdings / free slots (from 1152 rerun stdout) ---
    positions = [json.loads(m) for m in
                 re.findall(r"63_original_venv_stdout: POSITION (\{.*\})", out1152)]
    for p in positions:
        print(f"position code={p['code']} name={p['name']} signal={p['signal_date']} "
              f"entry={p['entry_date']}@{p['entry_price']} sell={p['sell_date']} "
              f"status={p['status']} latest={p['latest_date']}@{p['latest_close']} "
              f"mtm_ret={p['mtm_ret']} days_held={p['days_held']}")
    m = re.search(r"CANDIDATES signal=(\S+) pool=(\d+) earnings_excluded=(\d+) kept=(\d+) free_slots=(\d+)", out1152)
    signal, pool, earn_ex, kept, free = (m.group(1), *map(int, m.groups()[1:])) if m else (None,)*5
    print(f"candidates_line signal={signal} pool={pool} earnings_excluded={earn_ex} kept={kept} free_slots={free}")
    m = re.search(r"FUNNEL (\S+): main=(\d+) traded=(\d+) eligible=(\d+) r20>0\.6=(\d+) \+amt<=0\.2=(\d+) \+off<=0\.2=(\d+); gate\(signal day, info only\) above20=(\w+)", out1152)
    print(f"funnel signal={m.group(1)} main={m.group(2)} traded={m.group(3)} eligible={m.group(4)} "
          f"r20={m.group(5)} amt={m.group(6)} off={m.group(7)} gate_above20={m.group(8)}" if m else "funnel=unparsed")
    m = re.search(r"CUMULATIVE (\{.*\})", out1152)
    cum = json.loads(m.group(1)) if m else {}
    print(f"cumulative closed_n={cum.get('closed_n')} open_n={cum.get('open_n')} "
          f"equity_latest={cum.get('equity_latest')} equity_max_drawdown={cum.get('equity_max_drawdown')} "
          f"cost_assumed={cum.get('cost_assumed')}")
    exits = dict(re.findall(r"^(\d+_original_venv) exit=(\d+)$", out1152, re.M))
    gaps = re.findall(r"DATA GAPS: \[(.*)\]", out1152)
    print(f"recorder_exits={exits} data_gaps={gaps}")
    m = re.search(r"real_0925=(\d+) proxy_gap=(\d+) missing_gap=(\d+)", out1152)
    print(f"auction_1152 real_0925/proxy_gap/missing_gap={m.groups() if m else None}")
    print(f"verdict_1152_present={'fastparquet_fix=PASS_both_exit0' in out1152} "
          f"identical_except_run_date={'identical_except_run_date=True' in out1152} "
          f"compare64_identical={'compare64 identical=True' in out1152}")
    print(f"verdict_1160_present={'dry_checker=PASS' in out1160} "
          f"live_mode_in_1160_run={'--mode' in run1160 and 'live' in run1160} "
          f"checklist_items_1160={len(re.findall(r'^\d+\. ', rep1160, re.M))}")

    # --- 12-14 preconditions checklist ---
    print("--- 2026-12-14 candidate-generation preconditions ---")
    check("1.recorders_runnable_venv",
          exits == {"63_original_venv": "0", "64_original_venv": "0"},
          f"63/64 exit={exits} via venv-paper (1152); trigger/cron switched to venv: unverified (1152 report)")
    check("2.holdings_open_not_due",
          len(positions) == 2 and all(p["status"] == "open" and p["sell_date"] > "2026-12-14" for p in positions),
          f"open={len(positions)} codes={[p['code'] for p in positions]} sell={[p['sell_date'] for p in positions]} (>2026-12-14, none due)")
    check("3.free_slots_capacity",
          free == 6 and cum.get("open_n") == 2,
          f"free_slots={free} open_n={cum.get('open_n')} (8-slot ledger, empty slots cash; capacity not blocking)")
    check("4.last_signal_no_pending_candidate",
          signal == "2026-12-09" and pool == 0 and kept == 0,
          f"last formal signal={signal} pool={pool} kept={kept}: no pending candidate carried into 12-14")
    check("5.latest_close_data_for_new_signal", None,
          "BLOCKER-unverified: 1152 DATA GAPS 2026-12-10/2026-12-11 close not in local data, "
          "daily_bs max 2026-12-09; a 12-14 entry needs the prior trading day (2026-12-11) signal, "
          "whose close/pool/gate are not in 1152/1160 evidence -- do not fabricate candidates")
    check("6.new_signal_cold_json", None,
          "unverified: no cold_<2026-12-11>.json in 1152/1160 evidence; 1160 live mode needs it as --cold-json")
    check("7.real_0925_auction_snapshot", None,
          "unverified: real_0925=0 proxy_gap=2 (1152/1160); 12-14 live needs auction parquet + "
          "n_real_0925==n_rows>0 (1160 checklist), proxy_open must not pose as 09:25 price")
    check("8.trigger_owner_and_timing", None,
          "unverified: 12-14 trigger/owner and recorder interpreter switch not stated in 1152/1160")
    check("9.no_rule_change_no_order",
          "no_rule_change=True" in out1152 and "no_rule_change=True" in out1160,
          "1152/1160 both no_rule_change=True; this precheck is read-only, paper only")

    n_pass = sum(c[1] is True for c in checks)
    n_fail = sum(c[1] is False for c in checks)
    n_unv = sum(c[1] is None for c in checks)
    print(f"summary checks={len(checks)} pass={n_pass} fail={n_fail} unverified={n_unv}")
    print("verdict precheck=NOT_READY_UNVERIFIED holdings=2_open free_slots=6 last_signal=2026-12-09_pool0 "
          "blockers=data_2026-12-11_signal+real_0925_auction+trigger real_0925=unverified "
          "no_rule_change=True repo_writes=none")
    return 0 if n_fail == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
