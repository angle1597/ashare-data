#!/usr/bin/env python3
"""4177 62影子候选3只身份与门余量描述:影子口径构成、与正式门差哪道,只描述不启用不下单。
身份沿用4137(源4127/4122)未核实;本地data-3y只核对3只存在性/价/isST字段/历史,不重导62信号。trials=1,formal_pass=0。"""
import gzip, csv, pathlib, re
W = pathlib.Path.home() / "workspace"
today = "2026-12-15"
print(f"RUN_DATE {today} task=4177_62_shadow3_identity_gate_margin trial_count=1 orders=0 real_money=0 enable=0")
# 1) 影子身份:沿用4137 output(未核实链)
shadow, elig, burst, margin = [], "未核实", "未核实", "未核实"
p = W / "4137_task/output.txt"
if p.exists():
    m = re.search(r"shadow_elig1214=(\d+) shadow_cand1214=(\d+) shadow_cands=(\S+?)_UNVERIFIED burst_gt20=(\w+) burst_margin=(\d+) isST=(\S+)", p.read_text())
    if m:
        elig, n, cands, burst, margin, isst_proxy = m.groups()
        shadow = cands.split(",")
        print(f"ref4137 shadow_elig1214={elig} shadow_cand1214={n} shadow_cands={cands} burst_gt20={burst} burst_margin={margin} isST={isst_proxy} UNVERIFIED")
    else:
        print("ref4137 PARSE_FAIL_UNVERIFIED")
else:
    print("ref4137 MISSING_UNVERIFIED")
print(f"shadow_composition n={len(shadow)} codes={','.join(shadow) if shadow else '未核实'} signal_day=2026-12-14_UNVERIFIED isST_proxy=2026-12-08_UNVERIFIED engine_end=2026-12-08_UNVERIFIED")
# 2) 本地日线核对3只 + 全市场isST完整性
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
    rets = []
    for r in h[-61:]:
        try: rets.append(abs(float(r["close"]) / float(r["prev_close"]) - 1))
        except Exception: pass
    close14 = fld("2026-12-14", "close")
    try: price_margin = f"{float(close14)-3:.4f}"
    except Exception: price_margin = "未核实"
    print(f"STOCK {s} present=1 nhist={len(h)} first={h[0]['date'][:10]} last={h[-1]['date'][:10]} "
          f"close_2026-12-08={fld('2026-12-08','close')} isST_2026-12-08={fld('2026-12-08','isST')} "
          f"close_2026-12-14={close14} isST_2026-12-14={fld('2026-12-14','isST')} "
          f"price_ge3_margin_1214={price_margin} nhist_ge120_margin={len(h)-120} "
          f"max_abs_ret_last61={max(rets):.6f}" if rets else f"STOCK {s} present=1 nhist={len(h)}")
# 3) 门余量:影子 vs 正式
n = len(shadow)
print(f"GATE_burst shadow_cand={n} threshold=>20 burst_gt20={burst} margin={20-n if n else '未核实'} verdict=PASS_shadow_only_UNVERIFIED")
print(f"GATE_slots shadow_cand={n} slots=8 margin={8-n if n else '未核实'} verdict=DESCRIPTIVE_ONLY_not_formal_entry")
print(f"GATE_isST_formal FAIL_CLOSED_isST_missing prev_day={days[-1]} isST_nonnull={per_day[days[-1]][1]}/{per_day[days[-1]][0]} shadow_uses_proxy_2026-12-08_UNVERIFIED diff=正式须信号日PIT_isST完整,影子只有12-08代理")
print("GATE_engine_formal engine_end=2026-12-08_UNVERIFIED diff=引擎未延伸至信号日2026-12-14,影子为代理口径未重导")
print(f"GATE_today_bars today_rows={per_day.get(today,[0,0])[0]} diff=今日行情未到未核实,正式入场日无数据")
print("GATE_62_signal_criteria UNVERIFIED diff=本项未重导62冷门信号条件,3只为何入选未核实,不作买入信号")
print(f"FUNNEL shadow_unverified={n} -> burst_pass=True -> slots_descriptive_pass=True -> isST_gate_pass=False -> engine_gate_pass=False -> formal_candidates=0 -> formal_entries=0")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000")
print("NOTE 只描述不启用不下单;影子未核实不进槽;已fail-closed日不回填;解除=isST回填2026-12-09起PIT+引擎延伸至信号日+影子与3079对齐复核后次日起恢复")
print("formal_pass=0")
