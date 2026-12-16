#!/usr/bin/env python3
"""5530 62冷门池纸面跟踪周度净值(含0.5%成本/T+1/涨停买不进剔除)与同期主板等权对照.

只记录,不入账不改冻结,formal_pass=0.
口径沿5398/5417: 62/548/632纸面HOLD 0/30; 62最新可判定信号2026-12-07仅sz001234,
T+1=12-08收盘假设入场(未涨停封死luS=False,冻结口径可成交)仅假设盯市不计入纸面;
信号12-08的3只入场落入2026-12-09..12-16 isST/amount缺口不可判定HOLD未入账.
纸面入账0笔 => 周度净值恒1.0000,三档成本均无成交不扣成本.
对照=本地面板~/workspace/data-3y主板等权: 每日等权收益=当日有效行(close/prev_close-1)均值,
逐日复利; prev_close为上一交易日close非官方preclose(除权日差异未核实),不复权价;
12-09起isST全空无法PIT剔ST,故对照为价格行等权(含ST状态未知行),与冻结宇宙不完全同口径,明示.
观察窗=5398近11个信号日2026-11-24起至数据止2026-12-16,基准净值以2026-11-23收盘=1.0000.
此前各周纸面亦0入账(5417)净值恒1.0000,但逐周信号数本项未回溯,未核实.
"""
import csv, datetime, gzip, math, os, re, statistics
from collections import defaultdict

W = os.path.expanduser("~/workspace")
# --- 沿用核对: 5398/5417 报告与 output 实读断言 ---
r5398 = open(f"{W}/5398_task/report.md", encoding="utf-8").read()
o5398 = open(f"{W}/5398_task/output.txt", encoding="utf-8").read()
r5417 = open(f"{W}/5417_task/report.md", encoding="utf-8").read()
assert "sz001234" in r5398 and "62 纸面仍 0/30" in r5398
assert "三线纸面均 0/30" in r5417 or "62/548/632 三线纸面均 0/30" in r5417
sig = {}  # date -> (elig, cand, burst)
for m in re.finditer(r"signal (\d{4}-\d{2}-\d{2}) elig=(\d+) cand=(\d+) burst=(True|False)", o5398):
    sig[m.group(1)] = (int(m.group(2)), int(m.group(3)), m.group(4) == "True")
assert len(sig) == 11 and sig["2026-12-07"][1] == 1 and sig["2026-12-08"][1] == 3, sig
assert "LATEST_JUDGEABLE signal=2026-12-07 entry=2026-12-08 cand=1" in o5398
assert "luS=False" in o5398 and "executable=True" in o5398  # 涨停买不进剔除: 入场未封死
print(f"signal_days_from_5398={len(sig)} " + " ".join(f"{d}:{v[1]}" for d, v in sorted(sig.items())))
print("paper_entries=0 paper_tracked=0/30 (62/548/632 HOLD, per 5398/5417)")

# --- data-3y: 缺口审计 + 每日等权 + sz001234 盯市 ---
path = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
daily = defaultdict(list)       # date -> list of returns (all valid rows)
daily_nonst = defaultdict(list) # date -> returns where isST=='0' (known only <=12-08)
rows_day = defaultdict(int); gap_rows = gap_isst = gap_amt = 0; gap_dates = set()
sz = {}
with gzip.open(path, "rt") as f:
    for row in csv.DictReader(f):
        d = row["date"]
        if d >= "2026-12-09":
            gap_rows += 1; gap_dates.add(d)
            if row["isST"] == "": gap_isst += 1
            if row["amount"] == "": gap_amt += 1
        if row["symbol"] == "sz001234" and d >= "2026-12-08":
            sz[d] = row
        if d < "2026-11-24":
            continue
        rows_day[d] += 1
        try:
            c, pc = float(row["close"]), float(row["prev_close"])
        except (ValueError, TypeError):
            continue
        if c > 0 and pc > 0:
            r = c / pc - 1
            if abs(r) <= 0.35:  # 防脏行; 超限行数另计
                daily[d].append(r)
                if row["isST"] == "0":
                    daily_nonst[d].append(r)
            else:
                daily[d + "|excl"] = daily.get(d + "|excl", []) + [r]
print(f"GAP rows={gap_rows} isST_empty={gap_isst} amount_empty={gap_amt} dates={sorted(gap_dates)}")
assert gap_rows == 19146 and gap_isst == 19146 and len(gap_dates) == 6

dates = sorted(d for d in daily if "|" not in d)
ew = {d: statistics.fmean(daily[d]) for d in dates}
ew_ns = {d: statistics.fmean(v) for d, v in daily_nonst.items() if v}
print("daily_equal_weight (date rows valid_n ew_ret ew_nonST_ret_or_NA):")
for d in dates:
    ns = f"{ew_ns[d]:+.6f}" if d in ew_ns else "NA_isST_gap"
    print(f"  {d} rows={rows_day[d]} n={len(daily[d])} excl_gt35pct={len(daily.get(d+'|excl',[]))} ew={ew[d]:+.6f} ew_nonST={ns}")

def wk(d):
    y, w, _ = datetime.date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"

# --- 周度表: 纸面净值恒1 + 基准周收益/净值 + 假设盯市 ---
weeks = []
for d in dates:
    if not weeks or weeks[-1][0] != wk(d):
        weeks.append((wk(d), []))
    weeks[-1][1].append(d)
bench_nav = 1.0; bench_peak = 1.0; bench_mdd = 0.0
for d in dates:  # 逐日盯市回撤
    bench_nav *= 1 + ew[d]; bench_peak = max(bench_peak, bench_nav)
    bench_mdd = min(bench_mdd, bench_nav / bench_peak - 1)
base_close = float(sz["2026-12-08"]["close"])
assert abs(base_close - 19.96) < 1e-9
print("weekly (week dates signal_cand_known entries paper_NAV bench_week_ret bench_NAV_end hypo_sz001234_net@0.5%_end):")
bench_nav = 1.0; bench_week_rets = []
for wlabel, ds in weeks:
    wr = math.prod(1 + ew[d] for d in ds) - 1
    bench_nav *= 1 + wr; bench_week_rets.append(wr)
    known = [(d, sig[d][1]) for d in ds if d in sig]
    cand_known = sum(c for _, c in known)
    unknown_sig = [d for d in ds if d not in sig]
    last = ds[-1]
    hypo = (float(sz[last]["close"]) / base_close - 1 - 0.005) if last in sz and last >= "2026-12-08" else None
    hypo_s = f"{hypo:+.4%}" if hypo is not None else "NA_no_hypo_position"
    print(f"  {wlabel} {ds[0]}..{ds[-1]} trading_days={len(ds)} signal_cand_known={cand_known} "
          f"signal_unknown_days={unknown_sig} entries=0 paper_NAV=1.0000 "
          f"bench_week_ret={wr:+.6f} bench_NAV={bench_nav:.6f} hypo_net@0.5%={hypo_s}")
print(f"bench_window 2026-11-23close=1.0000 -> 2026-12-16 NAV={bench_nav:.6f} cum_ret={bench_nav-1:+.6f} daily_MDD={bench_mdd:+.6f}")
if len(bench_week_rets) > 1 and statistics.pstdev(bench_week_rets) > 0:
    t = statistics.fmean(bench_week_rets) / (statistics.stdev(bench_week_rets) / math.sqrt(len(bench_week_rets)))
    print(f"bench_weekly n_weeks={len(bench_week_rets)} mean={statistics.fmean(bench_week_rets):+.6f} t={t:+.4f} (含首尾残周,仅描述)")
print("paper_weekly_ret all=0.000000 t=NA_zero_variance_no_entries diff_vs_bench_t=NA random_control=NA_no_entries")

# --- 同期对照: 假设入场 12-08 收盘 -> 12-16 ---
hypo_dates = sorted(sz)
gross = float(sz[hypo_dates[-1]]["close"]) / base_close - 1
bench_same = math.prod(1 + ew[d] for d in dates if d > "2026-12-08") - 1
bench_same_ns_note = "NA_isST_gap_from_2026-12-09"
print(f"hypo sz001234 entry=2026-12-08 close={base_close:.2f} end={hypo_dates[-1]} close={sz[hypo_dates[-1]]['close']} "
      f"gross={gross:+.6f} net@0.25/0.5/1%={gross-0.0025:+.6f}/{gross-0.005:+.6f}/{gross-0.01:+.6f} counted_in_paper=False")
assert abs(gross - (-0.002004008016032064)) < 1e-9 or abs(gross + 0.002) < 0.0001
print(f"bench_same_period 2026-12-09..2026-12-16 ew_cum_ret={bench_same:+.6f} NAV={1+bench_same:.6f} nonST_version={bench_same_ns_note}")
print(f"hypo_minus_bench_net@0.5%={gross-0.005-bench_same:+.6f} paper_NAV_minus_bench_same_period={0-bench_same:+.6f} (纸面现金恒1,非策略收益)")
print("costs paper_NAV@0.25/0.5/1%=1.0000/1.0000/1.0000 (0笔无成交不扣) terminal_median_p10_p90=NA_no_trades paper_MDD=0.0000")
print("formal_pass=0 (只记录周度净值与对照,不立过滤不改冻结不报过线)")
print("ALL_ASSERTIONS_PASS")
