#!/usr/bin/env python3
"""4172 62纸面信号复核（续）：按4141台账口径复核信号门(isST/爆发日/候选数)，fail-closed记账不下单。
isST缺失不得启用信号；影子候选未核实不进槽；trials=1，无参数搜索，formal_pass=0。"""
import gzip, csv, pathlib, re
W = pathlib.Path.home() / "workspace"
today = "2026-12-15"
print(f"RUN_DATE {today} task=4172_62_paper_signal_gate_recheck trial_count=1 orders=0 real_money=0")
gap = W / "data-3y/gap_20261215.csv"
print(f"gap_20261215.csv {'EXISTS' if gap.exists() else 'MISSING_UNVERIFIED'}")
f = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
per_day = {}
rows = 0
with gzip.open(f, "rt", newline="") as fh:
    for row in csv.DictReader(fh):
        rows += 1
        d = row["date"][:10]
        e = per_day.setdefault(d, [0, 0])
        e[0] += 1
        if row.get("isST") not in ("", None):
            e[1] += 1
days = sorted(per_day)
print(f"data3y max_date={days[-1]} rows={rows} days={len(days)} file={f.name}")
for d in days[-6:]:
    print(f"panel {d} rows={per_day[d][0]} isST_nonnull={per_day[d][1]}/{per_day[d][0]}")
last_ok = max([d for d in days if per_day[d][1] == per_day[d][0] and per_day[d][0] > 0], default="NONE")
missing = [d for d in days if d > last_ok]
print(f"isST last_full_day={last_ok} missing_days={','.join(missing)} n_missing={len(missing)}")
print(f"today={today} today_rows={per_day.get(today,[0,0])[0]} prev_day={days[-1]} prev_isST_nonnull={per_day[days[-1]][1]}/{per_day[days[-1]][0]}")
# 影子候选/爆发门沿用4137（未核实，不在本项重导）
shadow_n = shadow = burst = margin = "未核实"
p4137 = W / "4137_task/output.txt"
if p4137.exists():
    m = re.search(r"shadow_cand1214=(\d+) shadow_cands=(\S+) burst_gt20=(\w+) burst_margin=(\d+)", p4137.read_text())
    if m:
        shadow_n, shadow, burst, margin = m.groups()
    print(f"ref4137 shadow_cand={shadow_n} shadow_cands={shadow} burst_gt20={burst} burst_margin={margin} UNVERIFIED")
else:
    print("ref4137 MISSING_UNVERIFIED")
# 三道门漏斗
gate_isst = "FAIL_CLOSED_isST_missing" if per_day[days[-1]][1] == 0 else "PASS"
gate_burst = f"burst_gt20={burst} margin={margin} UNVERIFIED"  # 爆发门>20不进槽
gate_cand = f"shadow_candidates={shadow_n} UNVERIFIED formal_candidates=0"
print(f"GATE1_isST {gate_isst} prev_day={days[-1]} isST_nonnull={per_day[days[-1]][1]}/{per_day[days[-1]][0]}")
print(f"GATE2_burst_day {gate_burst} threshold=>20")
print(f"GATE3_candidate_count {gate_cand}")
blockers = []
if days[-1] < today: blockers.append("today_bars_missing_unverified")
if per_day[days[-1]][1] == 0: blockers.append("prev_day_isST_missing")
formal = 0 if blockers else "未核实"
print(f"blockers={','.join(blockers) if blockers else 'none'}")
print(f"FUNNEL shadow_unverified={shadow_n} -> burst_gate_pass={burst=='False'} -> isST_gate_pass={gate_isst=='PASS'} -> formal_candidates={formal} -> formal_entries=0")
print("LEDGER_HEADER date,formal_candidates,shadow_candidates_unverified,burst_gate_gt20,isST_gate,formal_entries,paper_net_ret_cost0.5pct,nav,paper_legs")
print(f"LEDGER {today},{formal},{shadow_n},{burst},{gate_isst},0,0.000000,1.000000,0/30")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000")
print("NOTE isST缺失不得启用信号;影子未核实不进槽;已fail-closed日不回填;62爆发日变体in-sample候选滑点未核实无真OOS paper-only;解除=isST回填+引擎延伸至信号日后次日起恢复")
print("formal_pass=0")
