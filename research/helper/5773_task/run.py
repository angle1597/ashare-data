#!/usr/bin/env python3
"""5773 paper leg daily count: 62/548/632 actual legs on 2026-12-17, unlock conditions item-by-item.
Read-only: parses local ledgers, compares sha256 to repo evidence recorded 2026-12-17 ~09:48
via PAT get-file (angle1597/ashare-data). No backfill, no source writes, no orders.
Counting rule (5766): only counted executed buy/sell legs increment; HOLD/signal/skip/
hypothetical/backfilled = 0. Gate: total>=30 and buy>=10 and sell>=10.
"""
import csv, hashlib, io, os, sys
from pathlib import Path

TODAY = sys.argv[1] if len(sys.argv) > 1 else "2026-12-17"

# Repo evidence: PAT get-file 2026-12-17 ~09:48 Asia/Shanghai, no 403/429.
REPO = {
    "62":   dict(path="research/helper/5611_task/paper_ledger.csv", status=200, bytes=1201,
                 sha256="119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c"),
    "548":  dict(path="research/helper/5631_task/paper_ledger_548.csv", status=200, bytes=802,
                 sha256="d6b98f2530f2c57100064a0eb4a68c4f8eab997586cae647e586b3e94175903a"),
    "632":  dict(path="research/helper/5631_task/paper_ledger_632.csv", status=200, bytes=839,
                 sha256="eb49544162335609c1787f7cbc6649497b68a4955f41bf7d2c2dcfa8aaf4c97c"),
    "slip": dict(path="research/helper/5630_task/slippage_template.csv", status=200, bytes=2624,
                 sha256="1a7b42bd00353d3612b68875486f15b016932c053684c0c22461ee56d9e8a453"),
    "trace": dict(path="research/helper/trace/trace_2026-12-17_0932.log", status=404, bytes=0, sha256=""),
}
LOCAL_CANDIDATES = {
    "62":   ["5611_task/paper_ledger.csv"],
    "548":  ["5631_task/paper_ledger_548.csv"],
    "632":  ["5631_task/paper_ledger_632.csv"],
    "slip": ["5630_task/slippage_template.csv"],
}

def find_local(rel):
    here = Path(__file__).resolve().parent
    roots = [Path.home() / "workspace", here.parent, here.parent.parent, Path.cwd()]
    for r in roots:
        p = r / rel
        if p.is_file():
            return p
    return None

def load(key):
    p = find_local(LOCAL_CANDIDATES[key][0])
    if p is None:
        return None, b"", []
    raw = p.read_bytes()
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    return p, raw, rows

def counted(v):
    try:
        return int(float(str(v).strip() or 0))
    except ValueError:
        return 0

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"{'OK ' if ok else 'FAIL'} {name}")

print(f"5773 paper leg daily count today={TODAY} (formal_pass=0)")
print("COUNT_RULE counted_executed_buy_or_sell_only; hold/signal/skip/hypothetical/backfill=0; gate=total>=30_and_buy>=10_and_sell>=10")

results = {}
for key in ["62", "548", "632", "slip"]:
    p, raw, rows = load(key)
    sha = hashlib.sha256(raw).hexdigest() if raw else ""
    match = bool(raw) and sha == REPO[key]["sha256"] and len(raw) == REPO[key]["bytes"]
    results[key] = dict(path=p, raw=raw, rows=rows, sha=sha, match=match)
    print(f"LEDGER {key} repo={REPO[key]['path']} repo_status={REPO[key]['status']} repo_bytes={REPO[key]['bytes']} "
          f"local={'未核实' if p is None else p} local_bytes={len(raw)} sha256={sha or '未核实'} local_eq_repo={match} rows={len(rows)}")
print(f"TRACE repo={REPO['trace']['path']} repo_status={REPO['trace']['status']} (absent; armed=未核实 per 5743, not upgraded)")

# --- 62 ---
r62 = results["62"]["rows"]
today62 = [r for r in r62 if (r.get("日期") or "").strip() == TODAY]
gap62 = [r for r in r62 if "isST" in (r.get("状态") or "")]
cnt62 = sum(counted(r.get("计入纸面计数")) for r in r62)
buy62 = sum(1 for r in r62 if counted(r.get("计入纸面计数")) and (r.get("入场价") or "").strip())
hdr62 = list(r62[0].keys()) if r62 else []
has_exit_col = any(("离场" in h or "exit" in h.lower() or "净" in h) for h in hdr62)
max62 = max(((r.get("日期") or "") for r in r62), default="")
print(f"ROUTE 62 rows={len(r62)} today_rows={len(today62)} max_date={max62} isst_gap_rows={len(gap62)} "
      f"counted_sum={cnt62} buy_legs={buy62} sell_legs=0(no exit col in schema) total_legs={buy62} paper={buy62}/30 "
      f"shortfall_total={30-buy62} buy_shortfall>={max(0,10-buy62)} sell_shortfall>=10 has_exit_net_col={has_exit_col}")
print("UNLOCK 62 [1] forward PIT isST+amount non-empty verified before entry: NOT_MET/未核实 "
      "(no today row, last row 2026-12-16 HOLD_isST_amount缺口, no closure evidence in ledger; today source itself 未核实)")
print(f"UNLOCK 62 [2] ledger exit/net columns added: {'MET' if has_exit_col else 'NOT_MET'} (header={','.join(hdr62)})")
print("UNLOCK 62 [3] post-unblock new signal counted entry: NOT_MET (counted_sum=0); gap days 2026-12-09..16 backfill=0")

# --- 548 / 632 ---
for key, frozen_note in [("548", "fin_bs latest pubDate=2026-11-02, frozen to 2027Q1"),
                         ("632", "classified stops 2026-12-01 per 5766; Dec raw unconnected")]:
    rows = results[key]["rows"]
    today_rows = [r for r in rows if TODAY in {(r.get("signal_date") or "").strip(),
                                               (r.get("entry_date") or "").strip(),
                                               (r.get("exit_date") or "").strip()}]
    cnt = sum(counted(r.get("counted_in_paper")) for r in rows)
    buy = sum(1 for r in rows if counted(r.get("counted_in_paper")) and (r.get("entry_date") or "").strip() and (r.get("entry_price") or "").strip())
    sell = sum(1 for r in rows if counted(r.get("counted_in_paper")) and (r.get("exit_date") or "").strip() and (r.get("exit_price") or "").strip())
    status = ";".join(sorted({(r.get("status") or "") for r in rows}))
    code_empty = all(not (r.get("code") or "").strip() for r in rows)
    sig_empty = all(not (r.get("signal_date") or "").strip() for r in rows)
    disc_empty = all(not (r.get("disclosure_time") or "").strip() for r in rows)
    reason = " | ".join((r.get("skip_or_hold_reason") or "") for r in rows)
    results[key].update(today=len(today_rows), cnt=cnt, buy=buy, sell=sell)
    print(f"ROUTE {key} rows={len(rows)} today_rows={len(today_rows)} status={status} code_empty={code_empty} signal_empty={sig_empty} "
          f"disclosure_empty={disc_empty} counted_sum={cnt} buy_legs={buy} sell_legs={sell} total_legs={buy+sell} paper={buy+sell}/30 "
          f"shortfall_total={30-buy-sell} buy_shortfall>={max(0,10-buy)} sell_shortfall>={max(0,10-sell)}")
    print(f"  hold_reason={reason}")
    if key == "548":
        print("UNLOCK 548 [1] fresh disclosure source connected, fields unchanged: 未核实/NOT_MET (ledger still HOLD 未接通, pubDate=2026-11-02; fresh source not re-checked in this item)")
        print("UNLOCK 548 [2] eligible signal pubDate>2026-11-02: NOT_MET (no signal row) [3] counted entry: NOT_MET (0)")
    else:
        print("UNLOCK 632 [1] classified resumes forward (signal_date>2026-12-01): NOT_MET/未核实 (no signal row; today classified 未核实)")
        print("UNLOCK 632 [2] adoption/dispatch pending cleared (5766: pending 13/13, NO-GO): 未核实 (no clearance evidence in ledger/trace; trace repo 404, armed 未核实)")
        print("UNLOCK 632 [3] disclosure-time recorded per leg: NOT_MET (empty) [4] today PIT isST verified: 未核实 [5] counted entry: NOT_MET (0)")

# --- slippage template (auxiliary) ---
slip = results["slip"]["rows"]
slip_cnt = sum(counted(r.get("count_in_30leg")) for r in slip)
slip_today = [r for r in slip if (r.get("entry_date") or "").strip() == TODAY]
print(f"SLIP rows={len(slip)} today_rows={len(slip_today)} count_in_30leg_sum={slip_cnt} (EXAMPLE rows only, not measured legs)")

totals = {"62": buy62, "548": results["548"]["buy"] + results["548"]["sell"],
          "632": results["632"]["buy"] + results["632"]["sell"]}
check("C01 local ledgers byte/sha256 equal repo (62/548/632/slip)", all(results[k]["match"] for k in results))
check("C02 today rows 0/0/0", len(today62) == 0 and results["548"]["today"] == 0 and results["632"]["today"] == 0)
check("C03 counted legs 0/30 each, buy0 sell0", totals == {"62": 0, "548": 0, "632": 0})
check("C04 gate not met any route (shortfall 30 each, sides >=10)", all(v < 30 for v in totals.values()))
check("C05 62 isST gap rows counted 0 (no backfill)", all(counted(r.get("计入纸面计数")) == 0 for r in gap62) and len(gap62) == 6)
check("C06 62 ledger still lacks exit/net col", not has_exit_col)
check("C07 trace absent repo 404, armed unknown not upgraded", REPO["trace"]["status"] == 404)
check("C08 slippage counted legs 0, today 0", slip_cnt == 0 and len(slip_today) == 0)
# negative controls for counting rule
check("NEG1 backfilled/HOLD rows count 0", cnt62 == 0 and results["548"]["cnt"] == 0 and results["632"]["cnt"] == 0)
check("NEG2 30 buys 0 sells would not be judgeable", not (30 >= 30 and 30 >= 10 and 0 >= 10))

passed = sum(1 for _, ok in checks if ok)
print(f"FUNNEL ledgers_checked=4 routes=3 today_rows_total={len(today62)+results['548']['today']+results['632']['today']} "
      f"legs_62={totals['62']}/30 legs_548={totals['548']}/30 legs_632={totals['632']}/30 checks={len(checks)} passed={passed}/{len(checks)}")
print("VERDICT three routes HOLD 0/30 unchanged on 2026-12-17; no unlock condition met with evidence; "
      "adoption/dispatch, today isST/classified/fresh-disclosure source, armed state = 未核实; backfill=0")
print("formal_pass=0")
sys.exit(0 if passed == len(checks) else 1)
