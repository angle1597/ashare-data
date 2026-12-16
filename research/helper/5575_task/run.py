#!/usr/bin/env python3
"""5575 纸面HOLD未回4只末次价构成复核(续5570): 只读本地, 不联网/不前填/不推仓.
先 assert 复现 5570 关键数(未回4只末次日/末次收盘/六日缺席), 再逐只扩展:
末次价构成(末行OHLC/量/额/isST/source/prev_close接续/末20有行日轨迹/平盘与量空构成)
与缺席日数构成(六日内/窗内/末次后至文件末日交易日+日历日/全文件历史缺席段).
缺席原因未核实不下断言, HOLD 0/30 维持, formal_pass=0."""
import csv, gzip, os, statistics
from collections import Counter, defaultdict
from datetime import datetime, date

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE = "2026-12-08"
GAP_DAYS = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]
WATCH = [BASE] + GAP_DAYS
UNRET4 = ["002717", "600180", "603183", "603359"]
st = os.stat(DATA)
print("file", DATA)
print("size_bytes", st.st_size, "mtime", datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"))

total = 0; min_date = "9999"; max_date = ""
all_dates = set()
per_day_rows = Counter()
rows_by_code = defaultdict(dict)   # only UNRET4 kept in full
recent = defaultdict(dict)         # UNRET4, dates>=2026-12-01 (5570口径)
FIELDS = ["date", "code", "symbol", "open", "high", "low", "close", "volume",
          "amount", "prev_close", "isST", "turnover", "source"]
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    assert r.fieldnames == FIELDS, r.fieldnames
    for row in r:
        total += 1; d = row["date"]; c = row["code"]
        all_dates.add(d)
        min_date = min(min_date, d); max_date = max(max_date, d)
        if d in WATCH:
            per_day_rows[d] += 1
        if c in UNRET4:
            rows_by_code[c][d] = row
            if d >= "2026-12-01":
                recent[c][d] = row

calendar = sorted(all_dates)  # 全文件交易日历(有任一行之日)
cal_idx = {d: i for i, d in enumerate(calendar)}
print("total_rows", total, "date_range", min_date, max_date,
      "global_trading_days", len(calendar))
print("per_day_rows", {d: per_day_rows[d] for d in WATCH})

# ---- assert 复现 5570 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16")
assert dict(per_day_rows) == {"2026-12-08": 3192, "2026-12-09": 3192, "2026-12-10": 3192,
    "2026-12-11": 3191, "2026-12-14": 3191, "2026-12-15": 3191, "2026-12-16": 3189}
exp_last = {  # 5570: code -> (last_day, close_num, absent_gap6)
    "002717": ("2026-12-08", 0.45, GAP_DAYS),
    "600180": ("2026-12-14", 0.560, ["2026-12-15", "2026-12-16"]),
    "603183": ("2026-12-15", 4.590, ["2026-12-16"]),
    "603359": ("2026-12-15", 0.500, ["2026-12-16"]),
}

def fnum(s):
    return float(s) if s is not None and str(s).strip() != "" else None

for c, (ld, cl, absent_exp) in exp_last.items():
    assert max(rows_by_code[c]) == ld, (c, max(rows_by_code[c]))
    assert fnum(rows_by_code[c][ld]["close"]) == cl, c
    assert [d for d in GAP_DAYS if d not in recent[c]] == absent_exp, c
print("assertions_vs_5570 OK (total/per_day_rows/4只末次日+末次收盘+六日缺席)")

trading_win = [d for d in calendar if d >= "2026-12-01"]
assert trading_win == ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07",
                       "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14",
                       "2026-12-15", "2026-12-16"]
print("trading_days_2026-12-01..16", trading_win, "n=", len(trading_win))

def episodes(absent_dates):
    """absent_dates 为全文件日历下标连续段 -> [(start,end,len)]"""
    eps = []
    for d in absent_dates:
        if eps and cal_idx[d] == cal_idx[eps[-1][1]] + 1:
            eps[-1] = (eps[-1][0], d, eps[-1][2] + 1)
        else:
            eps.append((d, d, 1))
    return eps

summary = {}
for c in UNRET4:
    rows = rows_by_code[c]
    present = sorted(rows)
    last_day = present[-1]; lr = rows[last_day]
    absent_all = [d for d in calendar if d not in rows and present[0] <= d]
    eps = episodes(absent_all)
    absent_after_last = [d for d in calendar if d > last_day]
    absent_gap6 = [d for d in GAP_DAYS if d not in rows]
    absent_win = [d for d in trading_win if d not in rows]
    cal_days = (date.fromisoformat(max_date) - date.fromisoformat(last_day)).days
    last20 = present[-20:]
    closes20 = [fnum(rows[d]["close"]) for d in last20]
    flat20 = sum(1 for d in last20
                 if len({fnum(rows[d][k]) for k in ("open", "high", "low", "close")}) == 1)
    vol_empty20 = sum(1 for d in last20 if rows[d]["volume"].strip() == "")
    vol_zero20 = sum(1 for d in last20 if fnum(rows[d]["volume"]) == 0)
    amt_empty20 = sum(1 for d in last20 if rows[d]["amount"].strip() == "")
    isst20 = Counter(rows[d]["isST"] for d in last20)
    src20 = Counter(rows[d]["source"] for d in last20)
    # 末20内 prev_close 与前一有行日 close 数值不一致次数(首行无前行, 跳过)
    mismatch20 = []
    for i, d in enumerate(last20):
        j = present.index(d)
        if j > 0:
            diff = fnum(rows[d]["prev_close"]) - fnum(rows[present[j - 1]]["close"])
            if abs(diff) >= 1e-9:
                mismatch20.append((d, diff))
    # 末行平盘连串(自末行向前 O=H=L=C 连续有行日数)
    flat_streak = 0
    for d in reversed(present):
        if len({fnum(rows[d][k]) for k in ("open", "high", "low", "close")}) == 1:
            flat_streak += 1
        else:
            break
    # 同收盘连串(自末行向前 close 不变)
    same_close_streak = 0
    for d in reversed(present):
        if fnum(rows[d]["close"]) == fnum(lr["close"]):
            same_close_streak += 1
        else:
            break
    prior = present[-2]
    last_pct = (fnum(lr["close"]) / fnum(lr["prev_close"]) - 1) * 100 if fnum(lr["prev_close"]) else None
    chg20 = (closes20[-1] / closes20[0] - 1) * 100
    vols_prior = [fnum(rows[d]["volume"]) for d in present[-21:-1]
                  if fnum(rows[d]["volume"]) not in (None, 0)]
    vol_med_prior20 = statistics.median(vols_prior) if vols_prior else None
    summary[c] = dict(last_day=last_day, last_close=fnum(lr["close"]),
                      absent_gap6=len(absent_gap6), absent_after_last=len(absent_after_last),
                      cal_days=cal_days, flat_last=flat_streak > 0)
    print(f"\n-- {c} symbol={lr['symbol']} whole_file first={present[0]} last={last_day} rows={len(present)}")
    print(f"  absent_gap6={absent_gap6} n={len(absent_gap6)} absent_window12={absent_win} n={len(absent_win)}")
    print(f"  absent_after_last_to_{max_date} trading_days={len(absent_after_last)} {absent_after_last} "
          f"calendar_days_last_to_file_end={cal_days}")
    print(f"  history_absent_total={len(absent_all)} episodes_n={len(eps)} "
          f"max_episode_len={max((e[2] for e in eps), default=0)} "
          f"episodes_len>=2={[e for e in eps if e[2] >= 2]}")
    print(f"  last_row date={last_day} O={lr['open']} H={lr['high']} L={lr['low']} C={lr['close']} "
          f"vol={lr['volume']!r} amount={lr['amount']!r} prev_close={lr['prev_close']} "
          f"isST={lr['isST']!r} turnover={lr['turnover']!r} source={lr['source']}")
    print(f"  last_row_flat_OHLC={flat_streak > 0} flat_streak_ending_last={flat_streak} "
          f"same_close_streak_ending_last={same_close_streak} "
          f"last_close_lt1={fnum(lr['close']) < 1} last_close_lt3={fnum(lr['close']) < 3}")
    print(f"  last_pct_vs_prev_close={last_pct:.4f}% prev_close_vs_prior_close "
          f"prior_day={prior} prior_close={rows[prior]['close']} "
          f"numeric_diff={fnum(lr['prev_close']) - fnum(rows[prior]['close']):.6f}")
    print(f"  last5_present={[(d, rows[d]['close'], rows[d]['volume']) for d in present[-5:]]}")
    print(f"  last20_present {last20[0]}..{last20[-1]} close_first={closes20[0]} close_last={closes20[-1]} "
          f"chg_pct={chg20:.4f} close_min={min(closes20)} close_max={max(closes20)}")
    print(f"  last20 flat_OHLC_days={flat20} vol_empty={vol_empty20} vol_zero={vol_zero20} "
          f"amount_empty={amt_empty20} isST_dist={dict(isst20)} source_dist={dict(src20)} "
          f"prev_close_mismatch_vs_prior={mismatch20}")
    print(f"  vol_last={lr['volume']!r} vol_median_prior20_positive={vol_med_prior20}")

absent_counts = [summary[c]["absent_after_last"] for c in UNRET4]
print(f"\naggregate absent_trading_days_after_last={dict((c, summary[c]['absent_after_last']) for c in UNRET4)} "
      f"total={sum(absent_counts)} mean={statistics.mean(absent_counts):.2f} "
      f"median={statistics.median(absent_counts)}")
print(f"aggregate last_close={dict((c, summary[c]['last_close']) for c in UNRET4)} "
      f"lt1_n={sum(1 for c in UNRET4 if summary[c]['last_close'] < 1)} "
      f"flat_last_row_n={sum(1 for c in UNRET4 if summary[c]['flat_last'])}")
print("\nconclusion: unreturned4 last_close/absent composition recomputed; "
      "cause unverified, HOLD 0/30 maintained, formal_pass=0")
print("unverified: suspension/delisting/listing status and absence cause of the 4 codes "
      "(no listings/announcement table checked locally), whether they return after "
      "2026-12-16 (no 2026-12-17 rows in file), isST truth for gap days "
      "(3 of 4 last rows isST empty), true seal/auction volume")
