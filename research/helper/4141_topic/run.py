#!/usr/bin/env python3
"""4141 62冷门池候选数逐日台账（12-15起，只记账不下单，formal_pass=0）。
台账每行: 日期/候选数(正式)/影子候选(未核实)/爆发门(>20)/isST门/正式进槽/扣0.5%纸面收益/净值。
无新数据或PIT isST缺失 -> fail-closed 记0/未核实，不回填、不代理冒充正式信号。trials=1。"""
import gzip, csv, pathlib, re, datetime
W = pathlib.Path.home() / "workspace"
today = "2026-12-15"
print(f"RUN_DATE {today} task=4141_62_candidate_daily_ledger trial_count=1 orders=0 real_money=0")
gap = W / "data-3y/gap_20261215.csv"
print(f"gap_20261215.csv {'EXISTS' if gap.exists() else 'MISSING_UNVERIFIED'}")
f = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
per_day = {}  # date -> [rows, isST_nonnull]
rows = 0
with gzip.open(f, "rt", newline="") as fh:
    r = csv.DictReader(fh)
    for row in r:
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
# 影子候选沿用4137（未核实，不在本项重导）
shadow_n, shadow, burst, margin = "未核实", "未核实", "未核实", "未核实"
p4137 = W / "4137_task/output.txt"
if p4137.exists():
    txt = p4137.read_text()
    m = re.search(r"shadow_cand1214=(\d+) shadow_cands=(\S+) burst_gt20=(\w+) burst_margin=(\d+)", txt)
    if m:
        shadow_n, shadow, burst, margin = m.groups()
    print(f"ref4137 shadow_cand={shadow_n} shadow_cands={shadow} burst_gt20={burst} burst_margin={margin} UNVERIFIED")
else:
    print("ref4137 MISSING_UNVERIFIED")
blockers = []
if days[-1] < today: blockers.append("today_bars_missing_unverified")
if per_day[days[-1]][1] == 0: blockers.append("prev_day_isST_missing")
formal = 0 if blockers else "未核实"  # 无完整门数据不产生正式候选
print(f"blockers={','.join(blockers) if blockers else 'none'}")
print("LEDGER_HEADER date,formal_candidates,shadow_candidates_unverified,burst_gate_gt20,isST_gate,formal_entries,paper_net_ret_cost0.5pct,nav,paper_legs")
print(f"LEDGER {today},{formal},{shadow_n},{burst},FAIL_CLOSED_isST_missing,0,0.000000,1.000000,0/30")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000")
print("NOTE 候选数正式口径=0(fail-closed);影子3只未核实不进槽;已fail-closed日不回填;解除=isST回填+引擎延伸至信号日后次日起恢复")
print("formal_pass=0")
