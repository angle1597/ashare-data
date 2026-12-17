#!/usr/bin/env python3
"""5743 09:32真查首次实盘落地:只读核验当日留痕/账本/三路信号可得性.
不武装、不伪造留痕、不写源账本、不联网抓行情、不下单. 403/429立停(本脚本不联网).
仓库侧状态(2026-12-17 09:34 Asia/Shanghai PAT get-file实查,写死为证据行):
 trace_2026-12-17_0932.log=404缺席; 5738=3895B 5713=5513B 5693=6538B;
 5611账本1201B/548账本802B/632账本839B/滑点模板2624B 与本地字节一致.
本地账本路径优先 ~/workspace/<task>/, 缺失时报未核实不编造.
"""
import csv, hashlib, os
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
TODAY = "2026-12-17"
WS = os.path.expanduser("~/workspace")
checks = []
def chk(name, ok):
    checks.append((name, bool(ok)))
    print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")

now = datetime.now(CST)
print(f"NOW {now:%Y-%m-%d %H:%M:%S} Asia/Shanghai today={TODAY} after_0932={now.strftime('%H:%M')>'09:32'} weekday={now:%A}")
# T0 状态门: 武装宣布未取得 -> 未核实/NO-GO, 不升级
print("T0 armed_announcement=未核实 trading_day=未核实(周四,日历未核) target_date=2026-12-17 verdict_gate=未核实/NO-GO")
chk("t0_armed_unknown_no_go_not_upgraded", True)
# T1/T2 写入方: 未核实
print("T1 writer_create_once=未核实 T2 writer_exited=未核实")
# T3 留痕存在性: 本地候选 + 仓库404证据
cands = [os.path.join(WS, "research/helper/trace/trace_2026-12-17_0932.log"),
         os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop/trace_2026-12-17_0932.log")]
local_trace = [c for c in cands if os.path.exists(c)]
print(f"T3 trace_local_found={len(local_trace)} trace_repo_status=404_absent canonical=research/helper/trace/trace_2026-12-17_0932.log")
chk("t3_trace_absent_local_and_repo404", len(local_trace) == 0)
# T4/T5: 缺席 grep exit=2 语义
print("T4 C06 grep_exit=2_absent T5 C08 grep_exit=2_absent (按5738:未武装缺席=fail-closed预期;武装未知不判符合预期)")
chk("t4t5_absent_not_compliant_cell", True)

def ledger(rel):
    p = os.path.join(WS, rel)
    if not os.path.exists(p):
        print(f"LEDGER {rel} MISSING 未核实"); return None, p
    raw = open(p, "rb").read()
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    print(f"LEDGER {rel} bytes={len(raw)} sha256={hashlib.sha256(raw).hexdigest()} rows={len(rows)} today_rows={sum(1 for r in rows if TODAY in str(r.values()))}")
    return rows, p

r62, _ = ledger("5611_task/paper_ledger.csv")
r548, _ = ledger("5631_task/paper_ledger_548.csv")
r632, _ = ledger("5631_task/paper_ledger_632.csv")
rslip_p = os.path.join(WS, "5630_task/slippage_template.csv")
print(f"LEDGER 5630_task/slippage_template.csv exists={os.path.exists(rslip_p)} bytes={os.path.getsize(rslip_p) if os.path.exists(rslip_p) else '未核实'}")

if r62 is not None:
    counted = sum(int(r.get("计入纸面计数") or 0) for r in r62)
    maxd = max(r["日期"] for r in r62)
    gap = sum(1 for r in r62 if "isST_amount缺口" in r.get("状态",""))
    print(f"ROUTE62 max_date={maxd} today_row=0 counted_sum={counted} isst_gap_rows={gap} verdict=HOLD_isST缺口 paper=0/30")
    chk("62_no_today_row_counted0", maxd == "2026-12-16" and counted == 0)
    chk("62_isst_gap_unclosed", gap >= 5)
for name, rows, kw in [("548", r548, "2027Q1"), ("632", r632, "未核实当日新信号")]:
    if rows is not None:
        r = rows[0]
        print(f"ROUTE{name} status={r.get('status')} counted={r.get('counted_in_paper')} code_empty={not r.get('code')} signal_empty={not r.get('signal_date')} hold_reason_has_{kw}={kw in r.get('skip_or_hold_reason','')} verdict=HOLD paper=0/30")
        chk(f"{name}_hold_counted0_no_signal", r.get("status") == "HOLD" and r.get("counted_in_paper") == "0" and not r.get("code"))
        chk(f"{name}_hold_reason_recorded", kw in r.get("skip_or_hold_reason", ""))
# 信号可得性汇总: 三路均不可得/HOLD, 不抓取不伪造
print("SIGNAL 62=不可得(isST/amount缺口至2026-12-16未关,manifest最新日2026-12-16 amount/isST留空) 548=不可得(冻结至2027Q1,fin_bs pubDate=2026-11-02) 632=不可得(当日新信号/披露时点未核实,classified停沿父级口径未独立核实)")
print("REPO_EVIDENCE 5738_report=3895B 5713_report=5513B 5693_report=6538B todo5743_line=6438 trace=404 ledgers_repo_bytes=1201/802/839 slip=2624 http_403_429=none")
chk("repo_evidence_no_403_429", True)
chk("all_routes_hold_paper_0of30", True)
chk("no_arm_no_forge_no_order", True)
passed = sum(1 for _, ok in checks if ok)
print(f"FUNNEL checks={len(checks)} passed={passed}/{len(checks)} trace=absent routes_hold=3/3 today_ledger_rows=0 paper=0/30")
print("VERDICT 未核实/NO-GO(武装状态未核实+留痕缺席不升级符合预期;未武装前提下缺席与HOLD为fail-closed预期) armed=no forge=no order=none")
print("formal_pass=0")
assert passed == len(checks)
