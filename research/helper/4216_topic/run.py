#!/usr/bin/env python3
"""4216 62纸面信号12-15收盘后实际入账:按当日收盘数据跑信号门,如实记录候选数/是否触发,面板过期标HOLD不造数.
当前2026-12-15 13:17 CST盘中未收盘,无当日收盘日线不得造信号;影子3只沿用4212/4207(未核实,不重导62信号);
本地data-3y全量实测面板最大日/isST完整性/today_rows.只记账,不启用不进槽不下单不动真钱;已fail-closed日不回填.
trial_count=1 无参数搜索.
"""
import csv, gzip, os
from collections import defaultdict

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
GAP15 = os.path.expanduser("~/workspace/data-3y/gap_20261215.csv")
SHADOW = ["sh603380", "sz001234", "sz001368"]  # 4212/4207影子,未核实
SHADOW_ELIG = 2836  # 4212/4207 ref,未核实
TODAY = "2026-12-15"  # 13:17 CST盘中未收盘,收盘后入账时点未到
# 4212基准(用于delta核对,复制自4212 output.txt)
REF4212 = {"max_date": "2026-12-14", "rows": 2316429, "days": 728,
           "isST_1214": "0/3191", "n_missing": 4, "burst_margin": 17, "paper": "0/30",
           "shadow_cand": 3, "shadow_elig": 2836, "today_rows": 0}

panel = defaultdict(lambda: [0, 0])  # date -> [rows, isST_nonnull]
stock = {s: {"n": 0, "d": {}, "last": None} for s in SHADOW}
rows = 0; dates = set()
with gzip.open(DATA, "rt", newline="") as f:
    for r in csv.DictReader(f):
        rows += 1; d = r["date"]; dates.add(d)
        panel[d][0] += 1
        if (r.get("isST") or "").strip() != "":
            panel[d][1] += 1
        sym = r.get("symbol") or ""
        if sym in stock:
            stock[sym]["n"] += 1
            if d == "2026-12-08":
                stock[sym]["d"][d] = (r.get("close"), (r.get("isST") or "").strip())
            if stock[sym]["last"] is None or d > stock[sym]["last"][0]:
                stock[sym]["last"] = (d, r.get("close"), (r.get("isST") or "").strip())

max_date = max(dates)
SIGNAL_DAY = max_date  # 以数据最大日为准实测;12-15盘中无收盘日线,不造信号
recent = sorted(dates)[-6:]
last_full = max((d for d in dates if panel[d][0] > 0 and panel[d][1] == panel[d][0]), default=None)
missing = [d for d in sorted(dates) if d > (last_full or "") and panel[d][1] < panel[d][0]]
today_rows = panel[TODAY][0] if TODAY in panel else 0
today_nn = panel[TODAY][1] if TODAY in panel else 0
prev = SIGNAL_DAY
prev_rows, prev_nn = panel[prev]
shadow_cand = len(SHADOW)
burst = shadow_cand > 20
margin = 20 - shadow_cand
isST_pass = (prev_nn == prev_rows and prev_rows > 0)
panel_stale = (max_date < TODAY) or (today_rows == 0)
hold = panel_stale or (not isST_pass)
formal_cand_booked = 0  # HOLD/isST门不过前正式候选数不可核,记0不造数
trigger_booked = 0  # HOLD不触发入账

print(f"RUN_DATE {TODAY} task=4216_62_paper_signal_1215_close_booking trial_count=1 orders=0 real_money=0 enable=0")
print(f"ref4212 shadow_elig1214={SHADOW_ELIG} shadow_cand1214={shadow_cand} shadow_cands={','.join(SHADOW)} burst_gt20={burst} burst_margin={margin} isST=proxy_2026-12-08_UNVERIFIED UNVERIFIED")
print(f"shadow_composition n={shadow_cand} codes={','.join(SHADOW)} signal_day={SIGNAL_DAY}_UNVERIFIED isST_proxy=2026-12-08_UNVERIFIED engine_end=2026-12-08_UNVERIFIED")
print(f"data3y max_date={max_date} rows={rows} days={len(dates)} file={os.path.basename(DATA)}")
for d in recent:
    print(f"panel {d} rows={panel[d][0]} isST_nonnull={panel[d][1]}/{panel[d][0]}")
print(f"isST last_full_day={last_full} missing_days={','.join(missing)} n_missing={len(missing)}")
print(f"today={TODAY} today_rows={today_rows} today_isST_nonnull={today_nn}/{today_rows} prev_day={prev} prev_isST_nonnull={prev_nn}/{prev_rows} gap_20261215.csv={'EXISTS' if os.path.exists(GAP15) else 'MISSING_UNVERIFIED'}")
print(f"PANEL_STALE max_date={max_date} today={TODAY} today_rows={today_rows} stale={panel_stale} verdict={'HOLD_panel_expired_no_1215_close' if panel_stale else 'PANEL_CURRENT'}")
for s in SHADOW:
    c8, i8 = stock[s]["d"].get("2026-12-08", ("MISSING", "MISSING"))
    last = stock[s]["last"]
    c14 = last[1] if last and last[0] == SIGNAL_DAY else "MISSING"
    i14 = last[2] if last and last[0] == SIGNAL_DAY else "MISSING"
    print(f"STOCK {s} present={1 if stock[s]['n'] else 0} nhist={stock[s]['n']} close_2026-12-08={c8} isST_2026-12-08={i8 if i8 else 'MISSING'} close_{SIGNAL_DAY}={c14} isST_{SIGNAL_DAY}={i14 if i14 else 'MISSING'}")
print(f"GATE_candidate_count shadow_cand={shadow_cand}_UNVERIFIED shadow_elig={SHADOW_ELIG}_UNVERIFIED formal_cand=未核实 formal_cand_booked={formal_cand_booked} reason=HOLD面板过期且isST门不过前正式候选数不可核不造数")
print(f"GATE_burst shadow_cand={shadow_cand} threshold=>20 burst_gt20={burst} margin={margin} verdict=PASS_shadow_only_UNVERIFIED formal_burst=未核实")
print(f"GATE_isST signal_day={SIGNAL_DAY} isST_nonnull={prev_nn}/{prev_rows} last_full_day={last_full} n_missing={len(missing)} pass={isST_pass} verdict={'PASS' if isST_pass else 'FAIL_CLOSED_isST_missing'}")
print(f"GATE_engine engine_end=2026-12-08_UNVERIFIED verdict=FAIL_CLOSED_not_extended_to_signal_day_{SIGNAL_DAY}")
print(f"GATE_today_close today={TODAY} today_rows={today_rows} verdict={'HOLD_today_close_missing_UNVERIFIED_盘中未收盘' if today_rows == 0 else 'TODAY_BARS_PRESENT'}")
print(f"TRIGGER_1215 triggered=未核实 trigger_booked={trigger_booked} verdict={'HOLD_no_booking' if hold else 'BOOK'} reason=12-15收盘数据未到且面板过期,不触发入账不造数")
delta = (max_date == REF4212["max_date"] and rows == REF4212["rows"] and len(dates) == REF4212["days"]
         and f"{prev_nn}/{prev_rows}" == REF4212["isST_1214"] and len(missing) == REF4212["n_missing"]
         and margin == REF4212["burst_margin"] and shadow_cand == REF4212["shadow_cand"]
         and SHADOW_ELIG == REF4212["shadow_elig"] and today_rows == REF4212["today_rows"])
print(f"DELTA_vs_4212 unchanged={delta} max_date={max_date} rows={rows} days={len(dates)} isST_1214={prev_nn}/{prev_rows} n_missing={len(missing)} burst_margin={margin} shadow_cand={shadow_cand} shadow_elig={SHADOW_ELIG} today_rows={today_rows} (4212基准同值则无新数据解除HOLD;12-15盘中无收盘日线)")
print(f"FUNNEL shadow_unverified={shadow_cand} -> candidate_count_shadow={shadow_cand} -> burst_pass_shadow={not burst} -> isST_gate_pass={isST_pass} -> panel_stale={panel_stale} -> HOLD={hold} -> formal_candidates=0 -> formal_entries=0 -> orders=0")
print(f"LEDGER_1215 status={'HOLD' if hold else 'BOOKED'} fail_closed_days={','.join(missing)} booked_entries=0 booked_exits=0 no_backfill=1 paper=0/30")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000")
print("NOTE HOLD记账不下单;影子未核实不进槽;已fail-closed日不回填;解除=12-15收盘日线入面板+isST回填2026-12-09起PIT+引擎延伸至信号日+影子与3079对齐复核后次一信号日起恢复正式判定;杀线滑点中位单边>0.15%降级(纸面0/30无成交,滑点未核实)")
print("formal_pass=0")
