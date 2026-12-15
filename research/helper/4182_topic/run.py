#!/usr/bin/env python3
"""4182 62纸面信号复核(续):按4177口径复核信号门(isST/爆发日/候选数)fail-closed记账不下单。
影子身份沿用4137(源4127/4122)未核实;本地data-3y实测isST完整性/3只字段,不重导62信号。trials=1,formal_pass=0。"""
import gzip, csv, pathlib, re
W = pathlib.Path.home() / "workspace"
today = "2026-12-15"
print(f"RUN_DATE {today} task=4182_62_paper_signal_gate_recheck trial_count=1 orders=0 real_money=0 enable=0")
# 1) 影子候选数:沿用4137 output(未核实链),与4177同口径
shadow, elig, burst, margin = [], "未核实", "未核实", "未核实"
p = W / "4137_task/output.txt"
if p.exists():
    m = re.search(r"shadow_elig1214=(\d+) shadow_cand1214=(\d+) shadow_cands=(\S+?)_UNVERIFIED burst_gt20=(\w+) burst_margin=(\d+) isST=(\S+)", p.read_text())
    if m:
        elig, n_ref, cands, burst, margin, isst_proxy = m.groups()
        shadow = cands.split(",")
        print(f"ref4137 shadow_elig1214={elig} shadow_cand1214={n_ref} shadow_cands={cands} burst_gt20={burst} burst_margin={margin} isST={isst_proxy} UNVERIFIED")
    else:
        print("ref4137 PARSE_FAIL_UNVERIFIED")
else:
    print("ref4137 MISSING_UNVERIFIED")
print(f"shadow_composition n={len(shadow)} codes={','.join(shadow) if shadow else '未核实'} signal_day=2026-12-14_UNVERIFIED isST_proxy=2026-12-08_UNVERIFIED engine_end=2026-12-08_UNVERIFIED")
# 2) 本地日线实测:isST完整性 + 影子3只字段
f = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
per_day, hist = {}, {s: [] for s in shadow}
rows = 0
with gzip.open(f, "rt", newline="") as fh:
    for row in csv.DictReader(fh):
        rows += 1
        d = row["date"][:10]
        e = per_day.setdefault(d, [0, 0]); e[0] += 1
        if row.get("isST") not in ("", None): e[1] += 1
        if row.get("symbol") in hist:
            hist[row["symbol"]].append(row)
days = sorted(per_day)
print(f"data3y max_date={days[-1]} rows={rows} days={len(days)} file={f.name}")
for d in days[-6:]:
    print(f"panel {d} rows={per_day[d][0]} isST_nonnull={per_day[d][1]}/{per_day[d][0]}")
last_ok = max([d for d in days if per_day[d][1] == per_day[d][0] and per_day[d][0] > 0], default="NONE")
missing = [d for d in days if d > last_ok]
print(f"isST last_full_day={last_ok} missing_days={','.join(missing)} n_missing={len(missing)}")
print(f"today={today} today_rows={per_day.get(today,[0,0])[0]} prev_day={days[-1]} prev_isST_nonnull={per_day[days[-1]][1]}/{per_day[days[-1]][0]} gap_20261215.csv={'EXISTS' if (W/'data-3y/gap_20261215.csv').exists() else 'MISSING_UNVERIFIED'}")
for s in shadow:
    h = sorted(hist[s], key=lambda r: r["date"])
    if not h:
        print(f"STOCK {s} present=0 UNVERIFIED"); continue
    by = {r["date"][:10]: r for r in h}
    def fld(d, k):
        r = by.get(d); return (r.get(k) or "MISSING") if r else "NO_ROW"
    print(f"STOCK {s} present=1 nhist={len(h)} close_2026-12-08={fld('2026-12-08','close')} isST_2026-12-08={fld('2026-12-08','isST')} "
          f"close_2026-12-14={fld('2026-12-14','close')} isST_2026-12-14={fld('2026-12-14','isST')}")
# 3) 信号门复核记账(4177口径):候选数/爆发日/isST,任一正式门不过=fail-closed
n = len(shadow)
signal_day = "2026-12-14"
sd_rows, sd_isst = per_day.get(signal_day, [0, 0])
isst_gate_pass = (sd_rows > 0 and sd_isst == sd_rows)
print(f"GATE_candidate_count shadow_cand={n}_UNVERIFIED shadow_elig={elig}_UNVERIFIED formal_cand=未核实 formal_cand_booked=0 reason=isST门不过前正式候选数不可核")
print(f"GATE_burst shadow_cand={n} threshold=>20 burst_gt20={burst} margin={20-n if n else '未核实'} verdict=PASS_shadow_only_UNVERIFIED formal_burst=未核实")
print(f"GATE_isST signal_day={signal_day} isST_nonnull={sd_isst}/{sd_rows} last_full_day={last_ok} n_missing={len(missing)} pass={isst_gate_pass} verdict={'PASS' if isst_gate_pass else 'FAIL_CLOSED_isST_missing'}")
print("GATE_engine engine_end=2026-12-08_UNVERIFIED verdict=FAIL_CLOSED_not_extended_to_signal_day_2026-12-14")
print(f"GATE_today_bars today={today} today_rows={per_day.get(today,[0,0])[0]} verdict=FAIL_CLOSED_today_bars_missing_UNVERIFIED")
formal_candidates = n if isst_gate_pass else 0
print(f"FUNNEL shadow_unverified={n} -> candidate_count_shadow={n} -> burst_pass_shadow=True -> isST_gate_pass={isst_gate_pass} -> formal_candidates={formal_candidates} -> formal_entries=0 -> orders=0")
print(f"LEDGER fail_closed_days={','.join(missing)} booked_entries=0 booked_exits=0 no_backfill=1 paper=0/30")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000")
print("NOTE fail-closed记账不下单;影子未核实不进槽;已fail-closed日不回填;解除=isST回填2026-12-09起PIT+引擎延伸至信号日+影子与3079对齐复核后次一信号日起恢复正式判定")
print("formal_pass=0")
