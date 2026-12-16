#!/usr/bin/env python3
"""5550 纸面跟踪日志核对: DAILY每日信号与次日实际可成交价对账.
来源: ~/workspace/DAILY_2026-12-16.md, DAILY_2026-12-17.md (只记HOLD/无新信号),
5530 stage report/output (纸面0/30, sz001234假设盯市), 5398 output (11信号日候选清单, 5530所引),
本地 data-3y 日线 (次日开/收/封死代理/isST/amount 实读).
口径: 62 T信号 T+1收盘买(冻结); 封死代理 luS=单日涨幅>=9.5%且收盘>=最高*0.999 (沿5530/5398);
isST/amount整日全空日 fail-closed 不可判定, 价格行存在也不用作可成交判定.
只对账不入账不改冻结, formal_pass=0."""
import csv, gzip, os, re, statistics
W = os.path.expanduser("~/workspace")
d16 = open(f"{W}/DAILY_2026-12-16.md", encoding="utf-8").read()
d17 = open(f"{W}/DAILY_2026-12-17.md", encoding="utf-8").read()
r5530 = open(f"{W}/goals/goal-4/hidden_files/helper-20261217-0317/stage/5530_task/report.md", encoding="utf-8").read()
o5398 = open(f"{W}/5398_task/output.txt", encoding="utf-8").read()
# DAILY 侧: 纸面状态与无新信号断言
assert "62/548/632 纸面 HOLD 0/30" in d17 and "无新过线" in d17
assert "548无新披露" in d16 and "632无新候选" in d16
assert "纸面入账 0 笔" in r5530 and "sz001234" in r5530
print(f"DAILY_2026-12-16 HOLD_lines={len(re.findall(r'纸面.*0/30', d16))} "
      f"DAILY_2026-12-17 HOLD_lines={len(re.findall(r'纸面 HOLD 0/30', d17))} "
      f"new_signal_lines_1217=0 (仅批次汇总+HOLD, 无逐日信号清单)")
print("548_latest_pubDate=2026-11-02 new_signals=0 (DAILY16 4886); 632_new_candidates=0 (DAILY16 4887)")
# 信号清单 (5398, 5530所引)
sig = []
for m in re.finditer(r"signal (\d{4}-\d{2}-\d{2}) elig=(\d+) cand=(\d+) burst=(True|False) \[([^\]]*)\]", o5398):
    cands = re.findall(r"'([^']+)'", m.group(5))
    assert len(cands) == int(m.group(3))
    sig.append((m.group(1), cands))
assert len(sig) == 11 and sum(len(c) for _, c in sig) == 18, sig
print(f"signal_days={len(sig)} cand_instances={sum(len(c) for _, c in sig)} "
      + " ".join(f"{d}:{len(c)}" for d, c in sig))
want = {(d, s) for d, cs in sig for s in cs}
syms = {s for _, s in want}
# data-3y: 交易日历 + 候选行 + 缺口
rows = {}; dates = set(); gap = {}
path = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
with gzip.open(path, "rt") as f:
    for row in csv.DictReader(f):
        d = row["date"]
        if d < "2026-11-24":
            continue
        dates.add(d)
        if d >= "2026-12-09":
            g = gap.setdefault(d, [0, 0, 0]); g[0] += 1
            g[1] += row["isST"] == ""; g[2] += row["amount"] == ""
        if row["symbol"] in syms:
            rows[(d, row["symbol"])] = row
cal = sorted(dates)
nxt = {cal[i]: cal[i + 1] for i in range(len(cal) - 1)}
print(f"data_end={cal[-1]} trading_days_from_1124={len(cal)}")
for d in sorted(gap):
    print(f"GAP {d} rows={gap[d][0]} isST_empty={gap[d][1]} amount_empty={gap[d][2]}")
assert sum(g[0] for g in gap.values()) == 19146
print("reconcile (signal_date cand entry_date entry_open entry_close entry_ret% sealed_proxy isST amount_present booked status):")
n_judge = n_gap = n_sealed_j = n_sealed_gap_priceonly = 0
rets_j, oc_j = [], []
for d, cs in sig:
    e = nxt.get(d)
    if not cs:
        print(f"  {d} cand=0 entry={e} booked=0 status=no_signal")
        continue
    for s in cs:
        r = rows.get((e, s))
        assert r is not None, (e, s)
        o, h, c, pc = float(r["open"]), float(r["high"]), float(r["close"]), float(r["prev_close"])
        ret = c / pc - 1
        sealed = ret >= 0.095 and c >= h * 0.999
        judgeable = r["isST"] != "" and r["amount"] != ""
        if judgeable:
            n_judge += 1; n_sealed_j += sealed; rets_j.append(ret); oc_j.append(c / o - 1)
            status = "judgeable_price+isST_but_NOT_booked(ledger_not_started/slot_unverified)"
        else:
            n_gap += 1; n_sealed_gap_priceonly += sealed
            status = "UNJUDGEABLE_isST_amount_gap_HOLD_not_booked(price_row_exists_not_used)"
        print(f"  {d} {s} entry={e} open={o:.2f} close={c:.2f} ret={ret:+.4%} sealed_proxy={sealed} "
              f"isST='{r['isST']}' amount_present={r['amount'] != ''} booked=0 status={status}")
print(f"summary cand_instances=18 judgeable={n_judge} gap_unjudgeable={n_gap} booked=0 paper=0/30")
print(f"sealed_proxy judgeable={n_sealed_j}/{n_judge} gap_price_only={n_sealed_gap_priceonly}/{n_gap} (gap不作判定)")
print(f"judgeable_entry_ret mean={statistics.fmean(rets_j):+.4%} median={statistics.median(rets_j):+.4%} "
      f"close_vs_open mean={statistics.fmean(oc_j):+.4%} (仅对账描述, 非收益: 未入账/未选槽)")
# sz001234 假设盯市复核 (5530)
r = rows[("2026-12-08", "sz001234")]
assert float(r["close"]) == 19.96
end = rows[("2026-12-16", "sz001234")]
gross = float(end["close"]) / 19.96 - 1
print(f"hypo sz001234 signal=2026-12-07 entry=2026-12-08 open={r['open']} close=19.96 "
      f"end=2026-12-16 close={end['close']} gross={gross:+.4%} net@0.5%={gross-0.005:+.4%} counted_in_paper=False")
assert abs((gross - 0.005) - (-0.007004)) < 1e-6
print("signal_unknown_days=2026-12-09..2026-12-16 (6 trading days, isST/amount gap, DAILY无信号清单) "
      "2026-12-17=no_data_no_signal (DAILY17仅HOLD汇总)")
print("diff: DAILY逐日信号清单缺失(只有HOLD汇总行) vs 5398候选清单18只次; 入账0与DAILY/5530一致; "
      "次日价15只次可核实/3只次价格行在但isST+amount缺不可判定")
print("formal_pass=0 (只对账, 不入账不立过滤不报过线)")
print("ALL_ASSERTIONS_PASS")
