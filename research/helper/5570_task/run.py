#!/usr/bin/env python3
"""5570 纸面HOLD进出7只逐只构成复核(续5565): 只读本地, 不联网/不前填/不推仓.
先 assert 复现 5565 关键数, 再逐只列 7 只缺席日/返回日/prev_close接续(数值),
4只未回末次出现; 原因未核实不下断言, HOLD维持, formal_pass=0."""
import csv, gzip, os
from collections import Counter, defaultdict
from datetime import datetime, date

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE = "2026-12-08"
GAP_DAYS = ["2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"]
WATCH = [BASE] + GAP_DAYS
CHURN7 = ["000972","002305","002717","600180","603183","603359","603778"]
st = os.stat(DATA)
print("file", DATA)
print("size_bytes", st.st_size, "mtime", datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"))
for d in WATCH:
    print("weekday", d, date.fromisoformat(d).strftime("%a"))

total = 0; min_date = "9999"; max_date = ""
all_dates = set()
per_day_codes = {d: set() for d in WATCH}
per_day_rows = Counter()
first_date = {}; last_date = {}; n_rows = Counter()
recent = defaultdict(dict)  # code -> date -> row dict, dates>=2026-12-01
FIELDS = ["date","code","symbol","open","high","low","close","volume","amount","prev_close","isST","turnover","source"]
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    assert r.fieldnames == FIELDS, r.fieldnames
    for row in r:
        total += 1; d = row["date"]; c = row["code"]
        all_dates.add(d)
        min_date = min(min_date, d); max_date = max(max_date, d)
        if c not in first_date or d < first_date[c]: first_date[c] = d
        if c not in last_date or d > last_date[c]: last_date[c] = d
        n_rows[c] += 1
        if d >= "2026-12-01":
            recent[c][d] = row
        if d in per_day_codes:
            per_day_codes[d].add(c); per_day_rows[d] += 1

gap_rows = sum(per_day_rows[d] for d in GAP_DAYS)
print("total_rows", total, "date_range", min_date, max_date)
print("per_day_rows", {d: per_day_rows[d] for d in WATCH})

# ---- assert 复现 5565 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16")
assert gap_rows == 19146
assert dict(per_day_rows) == {"2026-12-08":3192,"2026-12-09":3192,"2026-12-10":3192,
    "2026-12-11":3191,"2026-12-14":3191,"2026-12-15":3191,"2026-12-16":3189}
exp_churn = {("2026-12-08","2026-12-09"): ({"603778"}, {"002717"}),
             ("2026-12-09","2026-12-10"): (set(), set()),
             ("2026-12-10","2026-12-11"): (set(), {"000972"}),
             ("2026-12-11","2026-12-14"): ({"000972"}, {"002305"}),
             ("2026-12-14","2026-12-15"): ({"002305"}, {"600180"}),
             ("2026-12-15","2026-12-16"): (set(), {"603183","603359"})}
churn_codes = set()
for (a, b), (ea, er) in exp_churn.items():
    added = per_day_codes[b] - per_day_codes[a]
    removed = per_day_codes[a] - per_day_codes[b]
    assert (added, removed) == (ea, er), (a, b, added, removed)
    churn_codes |= added | removed
    print(f"churn {a}->{b} added={sorted(added)} removed={sorted(removed)}")
union_gap = set().union(*(per_day_codes[d] for d in GAP_DAYS))
inter_gap = set.intersection(*(per_day_codes[d] for d in GAP_DAYS))
assert len(union_gap) == 3192 and len(inter_gap) == 3187
assert per_day_codes[BASE] - union_gap == {"002717"}
assert sorted(churn_codes) == CHURN7
print(f"gap_union={len(union_gap)} gap_all_six={len(inter_gap)} churn_codes={sorted(churn_codes)}")

# 面板末日 + close_nan 少2只 (5565: 255/252/140, minus2=603213/603778)
import numpy as np
z = np.load(os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz"), allow_pickle=True)
days = [str(x) for x in z["days"]]; syms = [str(x) for x in z["syms"]]
def bare(s): return s[2:] if s[:2] in ("sh","sz") else s
panel_codes = [bare(s) for s in syms]
panel_idx = {c: i for i, c in enumerate(panel_codes)}
amt_nan = int(np.isnan(z["amt"][-1]).sum()); close_nan = int(np.isnan(z["close_bs"][-1]).sum())
isst_true = int(z["isST"][-1].sum())
print(f"panel bs_aligned_9y days {days[0]}..{days[-1]} syms_n={len(syms)} amt_nan_last={amt_nan} close_nan_last={close_nan} isST_true_last={isst_true}")
assert days[-1] == BASE and len(syms) == 3446 and (amt_nan, close_nan, isst_true) == (255, 252, 140)
no_row = [c for c in panel_codes if c not in per_day_codes[BASE]]
minus2 = [c for c in no_row if not np.isnan(z["close_bs"][-1][panel_idx[c]])]
print(f"panel_no_daily_row_2026-12-08={len(no_row)} close_nan_minus2={minus2}")
assert len(no_row) == 254 and minus2 == ["603213", "603778"]
print("assertions_vs_5565 OK")

trading = sorted(d for d in all_dates if d >= "2026-12-01")
assert trading == ["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-07",
                   "2026-12-08","2026-12-09","2026-12-10","2026-12-11","2026-12-14",
                   "2026-12-15","2026-12-16"]
print("trading_days_2026-12-01..16", trading)

def fnum(s):
    return float(s) if s is not None and str(s).strip() != "" else None

# ---- 7只逐只构成 ----
print("\n== churn7_per_code ==")
returned, unreturned = [], []
for c in CHURN7:
    rows = recent[c]
    present = [d for d in trading if d in rows]
    absent = [d for d in trading if d not in rows]
    pat = "".join("1" if d in rows else "0" for d in trading)
    # 返回事件: 缺席段后首个有行日
    events = []
    for i, d in enumerate(trading):
        if d in rows and i > 0 and trading[i-1] not in rows:
            prev_present = [x for x in present if x < d][-1]
            absent_seg = [x for x in absent if prev_present < x < d]
            close_before = rows[prev_present]["close"]
            prev_close_ret = rows[d]["prev_close"]
            diff = fnum(prev_close_ret) - fnum(close_before)
            events.append((absent_seg, prev_present, close_before, d, prev_close_ret, diff))
    last_present = present[-1] if present else None
    lr = rows[last_present] if last_present else None
    is_returned = bool(events) and last_present == trading[-1]
    # 603778 缺席在对照日12-08、六日内全在, 亦为返回; 其余返回者末日亦在
    (returned if is_returned else unreturned).append(c)
    print(f"\n-- {c} whole_file first={first_date[c]} last={last_date[c]} rows={n_rows[c]}")
    print(f"  presence_pattern={pat} present={present}")
    print(f"  absent_in_window={absent} absent_in_gap6={[d for d in absent if d in GAP_DAYS]}")
    if events:
        for absent_seg, pp, cb, rd, pcr, diff in events:
            print(f"  return absent_days={absent_seg} last_before={pp} close_before={cb} "
                  f"return_day={rd} prev_close_on_return={pcr} numeric_diff={diff:.6f} "
                  f"consistent={abs(diff) < 1e-9} string_equal={cb == pcr} "
                  f"return_row O={rows[rd]['open']} H={rows[rd]['high']} L={rows[rd]['low']} "
                  f"C={rows[rd]['close']} vol={rows[rd]['volume']} source={rows[rd]['source']}")
    else:
        print("  return none_in_window")
    print(f"  last_appearance={last_present} O={lr['open']} H={lr['high']} L={lr['low']} C={lr['close']} "
          f"vol={lr['volume']!r} amount={lr['amount']!r} prev_close={lr['prev_close']} "
          f"isST={lr['isST']!r} source={lr['source']}")
    # 末次出现 prev_close 与其前一有行日 close 接续 (未回股亦查)
    if len(present) >= 2:
        pp = present[-2]
        diff = fnum(lr["prev_close"]) - fnum(rows[pp]["close"])
        print(f"  last_row_prev_close_vs_prior_close prior_day={pp} prior_close={rows[pp]['close']} "
              f"prev_close={lr['prev_close']} numeric_diff={diff:.6f} consistent={abs(diff) < 1e-9}")
    print(f"  class={'returned' if is_returned else 'unreturned_in_window'}")

print(f"\nreturned={sorted(returned)} n={len(returned)} unreturned={sorted(unreturned)} n={len(unreturned)}")
assert sorted(returned) == ["000972", "002305", "603778"]
assert sorted(unreturned) == ["002717", "600180", "603183", "603359"]

# 期望值硬断言 (以5565文件为准, 数值口径)
exp_return = {  # code: (absent, last_before, close_before_num, return_day, prev_close_num)
    "603778": (["2026-12-08"], "2026-12-07", 5.03, "2026-12-09", 5.030),
    "000972": (["2026-12-11"], "2026-12-10", 3.580, "2026-12-14", 3.580),
    "002305": (["2026-12-14"], "2026-12-11", 1.860, "2026-12-15", 1.860),
}
for c, (absent_exp, pp, cb, rd, pcr) in exp_return.items():
    rows = recent[c]
    assert [d for d in trading if d not in rows] == absent_exp, c
    assert fnum(rows[pp]["close"]) == cb and fnum(rows[rd]["prev_close"]) == pcr, c
    assert abs(fnum(rows[rd]["prev_close"]) - fnum(rows[pp]["close"])) < 1e-9, c
exp_last = {  # code: (last_day, close_num, absent_gap6)
    "002717": ("2026-12-08", 0.45, GAP_DAYS),
    "600180": ("2026-12-14", 0.560, ["2026-12-15", "2026-12-16"]),
    "603183": ("2026-12-15", 4.590, ["2026-12-16"]),
    "603359": ("2026-12-15", 0.500, ["2026-12-16"]),
}
for c, (ld, cl, absent_exp) in exp_last.items():
    assert last_date[c] == ld and fnum(recent[c][ld]["close"]) == cl, c
    assert [d for d in GAP_DAYS if d not in recent[c]] == absent_exp, c
# 603213 仅作 minus2 对照 (不在7只内, 窗内未回)
print(f"\nminus2_crosscheck 603213 last={last_date['603213']} rows={n_rows['603213']} "
      f"absent_in_window={[d for d in trading if d not in recent['603213']]} "
      f"last_close={recent['603213'][last_date['603213']]['close']}")
assert last_date["603213"] == "2026-12-03"
print("per_code_assertions OK")

print("\nconclusion: churn7 = 3 returned (603778/000972/002305, each 1 absent day, "
      "return-day prev_close numerically equal to pre-absence close, diff=0) + "
      "4 unreturned in window (002717 last 2026-12-08, 600180 last 2026-12-14, "
      "603183/603359 last 2026-12-15); cause unverified, HOLD maintained, formal_pass=0")
print("unverified: suspension/delisting/listing status of the 7 codes and 603213 "
      "(no listings table checked locally), whether unreturned codes return after 2026-12-16 "
      "(no 2026-12-17 rows in file), Baostock availability/isST calibre, true seal/auction volume")
