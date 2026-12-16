#!/usr/bin/env python3
"""5580 纸面HOLD未回4只平盘量额构成复核(续5575): 只读本地, 不联网/不前填/不推仓.
先 assert 复现 5575 关键数(未回4只末次收盘0.45/0.560/4.590/0.500、缺席共10日、HOLD 0/30沿前置),
再深化: 3/4只<1元末行平盘与量额空缺逐只构成——末20/60/120有行日及全文件平盘/量空/量零/额空/换手空,
末60平盘x量状态x额状态交叉, amount/turnover最后非空日与最后正量日, 收盘<1/<3连串,
按source分层空缺, 并以全市场2026-12-01..16按日x源空缺率区分结构性空缺与个股空缺.
原因未核实不下断言, HOLD 0/30 维持, formal_pass=0."""
import csv, gzip, os, statistics
from collections import Counter, defaultdict
from datetime import datetime

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
GAP_DAYS = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]
UNRET4 = ["002717", "600180", "603183", "603359"]
st = os.stat(DATA)
print("file", DATA)
print("size_bytes", st.st_size, "mtime", datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"))

def fnum(s):
    return float(s) if s is not None and str(s).strip() != "" else None

total = 0; min_date = "9999"; max_date = ""
all_dates = set(); per_day_rows = Counter()
rows_by_code = defaultdict(dict)
mkt = defaultdict(Counter)  # (date,source) -> 全市场空缺/平盘计数, 2026-12-01..
FIELDS = ["date", "code", "symbol", "open", "high", "low", "close", "volume",
          "amount", "prev_close", "isST", "turnover", "source"]
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    assert r.fieldnames == FIELDS, r.fieldnames
    for row in r:
        total += 1; d = row["date"]; c = row["code"]
        all_dates.add(d); min_date = min(min_date, d); max_date = max(max_date, d)
        if d in ["2026-12-08"] + GAP_DAYS:
            per_day_rows[d] += 1
        if c in UNRET4:
            rows_by_code[c][d] = row
        if d >= "2026-12-01":
            a = mkt[(d, row["source"])]; a["n"] += 1
            a["amtE"] += row["amount"].strip() == ""
            a["volE"] += row["volume"].strip() == ""
            a["vol0"] += fnum(row["volume"]) == 0
            a["isstE"] += row["isST"].strip() == ""
            a["toE"] += row["turnover"].strip() == ""
            a["flat"] += len({fnum(row[k]) for k in ("open", "high", "low", "close")}) == 1
            a["close_lt1"] += fnum(row["close"]) < 1

calendar = sorted(all_dates)
print("total_rows", total, "date_range", min_date, max_date, "global_trading_days", len(calendar))
print("per_day_rows", {d: per_day_rows[d] for d in ["2026-12-08"] + GAP_DAYS})

# ---- assert 复现 5575 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16")
assert dict(per_day_rows) == {"2026-12-08": 3192, "2026-12-09": 3192, "2026-12-10": 3192,
    "2026-12-11": 3191, "2026-12-14": 3191, "2026-12-15": 3191, "2026-12-16": 3189}
exp = {"002717": ("2026-12-08", 0.45, 6), "600180": ("2026-12-14", 0.560, 2),
       "603183": ("2026-12-15", 4.590, 1), "603359": ("2026-12-15", 0.500, 1)}
absent_total = 0
for c, (ld, cl, nab) in exp.items():
    assert max(rows_by_code[c]) == ld, c
    assert fnum(rows_by_code[c][ld]["close"]) == cl, c
    assert len([d for d in GAP_DAYS if d not in rows_by_code[c]]) == nab, c
    absent_total += nab
assert absent_total == 10
lt1 = [c for c in UNRET4 if fnum(rows_by_code[c][max(rows_by_code[c])]["close"]) < 1]
assert lt1 == ["002717", "600180", "603359"]
print("assertions_vs_5575 OK (total/per_day_rows/4只末次日+末次收盘0.45/0.560/4.590/0.500/"
      "缺席6+2+1+1=10日/<1元3只002717,600180,603359; HOLD 0/30沿5575未重查台账)")

def is_flat(row):
    return len({fnum(row[k]) for k in ("open", "high", "low", "close")}) == 1

for c in UNRET4:
    R = rows_by_code[c]; ds = sorted(R); lr = R[ds[-1]]
    print(f"\n-- {c} symbol={lr['symbol']} rows={len(ds)} last={ds[-1]} "
          f"last_close={lr['close']} last_flat={is_flat(lr)} last_vol={lr['volume']!r} "
          f"last_amount={lr['amount']!r} last_isST={lr['isST']!r} last_source={lr['source']}")
    for W in (20, 60, 120, len(ds)):
        w = ds[-W:]
        print(f"  W{W} {w[0]}..{w[-1]} flat={sum(is_flat(R[d]) for d in w)}/{W} "
              f"vol_empty={sum(R[d]['volume'].strip() == '' for d in w)} "
              f"vol_zero={sum(fnum(R[d]['volume']) == 0 for d in w)} "
              f"amount_empty={sum(R[d]['amount'].strip() == '' for d in w)} "
              f"turnover_empty={sum(R[d]['turnover'].strip() == '' for d in w)} "
              f"source={dict(Counter(R[d]['source'] for d in w))}")
    cross = Counter()
    for d in ds[-60:]:
        v = fnum(R[d]["volume"])
        vs = "vol_empty" if v is None else ("vol_zero" if v == 0 else "vol_pos")
        cross[("flat" if is_flat(R[d]) else "nonflat", vs,
               "amt_empty" if R[d]["amount"].strip() == "" else "amt_present")] += 1
    print(f"  cross_last60 flat_x_vol_x_amount={dict(sorted(cross.items()))}")
    for fld in ("amount", "turnover"):
        ne = [d for d in ds if R[d][fld].strip() != ""]
        print(f"  last_nonempty_{fld}={ne[-1] if ne else None} value={R[ne[-1]][fld] if ne else None} "
              f"n_nonempty={len(ne)}/{len(ds)} empty_streak_to_last={len(ds) - 1 - ds.index(ne[-1]) if ne else len(ds)}")
    vp = [d for d in ds if (fnum(R[d]["volume"]) or 0) > 0]
    print(f"  last_vol_positive={vp[-1]} value={R[vp[-1]]['volume']} n_vol_pos={len(vp)}/{len(ds)}")
    for thr in (1, 3):
        streak = 0
        for d in reversed(ds):
            if fnum(R[d]["close"]) < thr: streak += 1
            else: break
        below = [d for d in ds if fnum(R[d]["close"]) < thr]
        print(f"  close_lt{thr} streak_ending_last={streak} total_days={len(below)} "
              f"first_below={below[0] if below else None}")
    for src in sorted({R[d]["source"] for d in ds}):
        w = [d for d in ds if R[d]["source"] == src]
        print(f"  source={src} n={len(w)} {w[0]}..{w[-1]} flat={sum(is_flat(R[d]) for d in w)} "
              f"vol_empty={sum(R[d]['volume'].strip() == '' for d in w)} "
              f"amount_empty={sum(R[d]['amount'].strip() == '' for d in w)} "
              f"isST_dist={dict(Counter(R[d]['isST'] for d in w))}")

print("\nmarket_wide 2026-12-01..16 by date_x_source (n/amtE/volE/vol0/isstE/toE/flat/close_lt1):")
for k in sorted(mkt):
    a = mkt[k]
    print(f"  {k[0]} {k[1]} n={a['n']} amtE={a['amtE']} volE={a['volE']} vol0={a['vol0']} "
          f"isstE={a['isstE']} toE={a['toE']} flat={a['flat']} close_lt1={a['close_lt1']}")
# 结构性空缺断言: sina段amount/isST/turnover全空; 12-08 local仅1只量额空(即002717, 其末行)
for d in GAP_DAYS:
    a = mkt[(d, "sina_kline")]
    assert a["amtE"] == a["isstE"] == a["toE"] == a["n"] and a["volE"] == 0, d
assert mkt[("2026-12-08", "local_v2_cache")]["amtE"] == 1
assert mkt[("2026-12-15", "sina_kline")]["vol0"] == 1  # 全市场唯一vol=0即603359末行
print("structural_assertions OK (12-09..16 sina amount/isST/turnover 100% empty market-wide; "
      "12-08 local amount_empty=1 market-wide; 12-15 vol_zero=1 market-wide)")

print("\nconclusion: lt1_3of4 flat/volume-amount composition recomputed per code; "
      "amount emptiness after 2026-12-09 is market-wide structural (sina source), "
      "002717 emptiness predates it (local source, from 2026-10-13); cause unverified, "
      "HOLD 0/30 maintained, formal_pass=0")
print("unverified: suspension/delisting/listing status and absence/flat cause of the 4 codes "
      "(no listings/announcement table checked locally), whether they return after "
      "2026-12-16 (no 2026-12-17 rows in file), isST/amount truth for gap days, "
      "true seal/auction volume")

# ================= 5585 追加段 =================
# 5585 纸面HOLD 002717量额连空构成复核(续5580): 002717自2026-10-13起41个有行日
# volume/amount/turnover连空的逐日构成——逐日价格字段(open/high/low/close/prev_close)
# 是否冻结/平盘、量字段逐个空/非空、连空起点前后对照(10-13前最后有量日2026-10-12)、
# 与同窗其他未回股及全市场结构性空(12-09起)的区别; 能否区分停牌/退市整理/数据源
# 缺失——本地字段不能区分就明说未核实, 不下断言. 只读本地, 不联网/不前填/不推仓.
print("\n=== 5585 002717 volume/amount/turnover empty-streak daily composition ===")

R = rows_by_code["002717"]; ds = sorted(R)
# ---- assert 复现 5580 关键数 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16") and len(calendar) == 730
assert len(ds) == 724 and ds[-1] == "2026-12-08" and fnum(R[ds[-1]]["close"]) == 0.45
assert [sum(is_flat(R[d]) for d in ds[-W:]) for W in (20, 60, 120, 724)] == [20, 46, 47, 74]
for fld in ("volume", "amount", "turnover"):
    assert [sum(R[d][fld].strip() == "" for d in ds[-W:]) for W in (20, 60, 120, 724)] == [20, 41, 41, 43], fld
assert max(d for d in ds if R[d]["amount"].strip() != "") == "2026-10-12"
assert R["2026-10-12"]["amount"] == "2163645.0" and R["2026-10-12"]["volume"] == "4808100.0"
assert max(d for d in ds if (fnum(R[d]["volume"]) or 0) > 0) == "2026-10-12"
cross60 = Counter()
for d in ds[-60:]:
    v = fnum(R[d]["volume"])
    cross60[("flat" if is_flat(R[d]) else "nonflat",
             "vol_empty" if v is None else ("vol_zero" if v == 0 else "vol_pos"),
             "amt_empty" if R[d]["amount"].strip() == "" else "amt_present")] += 1
assert cross60 == Counter({("flat", "vol_empty", "amt_empty"): 41,
                            ("flat", "vol_pos", "amt_present"): 5,
                            ("nonflat", "vol_pos", "amt_present"): 14}), cross60
assert mkt[("2026-12-08", "local_v2_cache")]["amtE"] == 1
assert mkt[("2026-12-15", "sina_kline")]["vol0"] == 1
for d in GAP_DAYS:
    a = mkt[(d, "sina_kline")]
    assert a["amtE"] == a["isstE"] == a["toE"] == a["n"] and a["volE"] == 0, d
print("assertions_vs_5580 OK (total=2322809/calendar=730/002717 rows=724 last=2026-12-08 "
      "close=0.45/flat W20,60,120,all=20,46,47,74/vol=amount=turnover empty "
      "W20,60,120,all=20,41,41,43/last nonempty+last vol_pos=2026-10-12 "
      "amount=2163645.0 volume=4808100.0/cross_last60 41+5+14/12-08 amtE=1/12-15 vol0=1/"
      "sina structural 100% empty; HOLD 0/30沿5580未重查台账)")

# ---- 连空段定义与逐日构成 ----
i0 = ds.index("2026-10-12")
streak = ds[i0 + 1:]
assert streak[0] == "2026-10-13" and streak[-1] == "2026-12-08" and len(streak) == 41
cal_win = [d for d in calendar if streak[0] <= d <= streak[-1]]
print(f"streak row_days={len(streak)} {streak[0]}..{streak[-1]} "
      f"global_trading_days_in_span={len(cal_win)} missing_global_days="
      f"{[d for d in cal_win if d not in R]} consecutive_in_calendar={streak == cal_win}")
print("daily (date open high low close prev_close flat volE amtE toE isST source):")
for d in streak:
    r = R[d]
    print(f"  {d} {r['open']} {r['high']} {r['low']} {r['close']} pc={r['prev_close']} "
          f"flat={is_flat(r)} volE={r['volume'].strip() == ''} amtE={r['amount'].strip() == ''} "
          f"toE={r['turnover'].strip() == ''} isST={r['isST']!r} source={r['source']}")
for fld in ("open", "high", "low", "close", "prev_close", "volume", "amount",
            "turnover", "isST", "source"):
    vals = Counter(R[d][fld] for d in streak)
    print(f"streak_field {fld} distinct={len(vals)} values={dict(vals)} "
          f"empty={sum(R[d][fld].strip() == '' for d in streak)}/41")
ohlc_tuples = Counter(tuple(R[d][k] for k in ("open", "high", "low", "close", "prev_close"))
                      for d in streak)
print(f"streak_ohlc_prevclose_tuples distinct={len(ohlc_tuples)} {dict(ohlc_tuples)}")
# 价格变动/prev_close一致性(含10-12->10-13过渡日)
seq = ["2026-10-12"] + streak
chg = Counter()
for a, b in zip(seq, seq[1:]):
    ca, cb = fnum(R[a]["close"]), fnum(R[b]["close"])
    chg["up" if cb > ca else ("down" if cb < ca else "same")] += 1
print(f"close_change_vs_prev_row over 41 transitions from 2026-10-12: {dict(chg)}")
print(f"prev_close_eq_own_close={sum(fnum(R[d]['prev_close']) == fnum(R[d]['close']) for d in streak)}/41 "
      f"prev_close_eq_prev_row_close={sum(fnum(R[b]['prev_close']) == fnum(R[a]['close']) for a, b in zip(seq, seq[1:]))}/41 "
      f"flat_OHLC={sum(is_flat(R[d]) for d in streak)}/41")
# 全文件更早的量额空日(43-41=2日)构成
early_empty = [d for d in ds if R[d]["volume"].strip() == "" and d not in streak]
print(f"earlier_vol_empty_days_outside_streak n={len(early_empty)}")
for d in early_empty:
    r = R[d]
    print(f"  {d} O={r['open']} H={r['high']} L={r['low']} C={r['close']} pc={r['prev_close']} "
          f"flat={is_flat(r)} vol={r['volume']!r} amount={r['amount']!r} "
          f"turnover={r['turnover']!r} isST={r['isST']!r} source={r['source']}")

# ---- 连空起点前后对照: 最后有量日及此前10个有行日 ----
print("pre_streak last 11 row-days ending 2026-10-12 (last volume day):")
for d in ds[i0 - 10:i0 + 1]:
    r = R[d]
    print(f"  {d} O={r['open']} H={r['high']} L={r['low']} C={r['close']} pc={r['prev_close']} "
          f"flat={is_flat(r)} vol={r['volume']} amount={r['amount']} "
          f"turnover={r['turnover']} isST={r['isST']!r} source={r['source']}")
pre10 = ds[i0 - 9:i0 + 1]
print(f"pre10 {pre10[0]}..{pre10[-1]} flat={sum(is_flat(R[d]) for d in pre10)}/10 "
      f"vol_pos={sum((fnum(R[d]['volume']) or 0) > 0 for d in pre10)}/10 "
      f"close_first={R[pre10[0]]['close']} close_last={R[pre10[-1]]['close']} "
      f"vol_min={min(fnum(R[d]['volume']) for d in pre10)} vol_max={max(fnum(R[d]['volume']) for d in pre10)}")
a, b = R["2026-10-12"], R["2026-10-13"]
print("transition 2026-10-12 -> 2026-10-13 field_by_field:")
for fld in FIELDS:
    print(f"  {fld}: {a[fld]!r} -> {b[fld]!r} same={a[fld] == b[fld]}")

# ---- 同窗其他未回股对照(2026-10-13..2026-12-08) ----
print("same_window 2026-10-13..2026-12-08 other unreturned codes:")
for c in UNRET4:
    Rc = rows_by_code[c]; w = [d for d in sorted(Rc) if "2026-10-13" <= d <= "2026-12-08"]
    print(f"  {c} rows={len(w)} {w[0]}..{w[-1]} flat={sum(is_flat(Rc[d]) for d in w)}/{len(w)} "
          f"vol_empty={sum(Rc[d]['volume'].strip() == '' for d in w)} "
          f"vol_zero={sum(fnum(Rc[d]['volume']) == 0 for d in w)} "
          f"vol_pos={sum((fnum(Rc[d]['volume']) or 0) > 0 for d in w)} "
          f"amount_empty={sum(Rc[d]['amount'].strip() == '' for d in w)} "
          f"turnover_empty={sum(Rc[d]['turnover'].strip() == '' for d in w)} "
          f"close_first={Rc[w[0]]['close']} close_last={Rc[w[-1]]['close']} "
          f"distinct_close={len({Rc[d]['close'] for d in w})} "
          f"isST_dist={dict(Counter(Rc[d]['isST'] for d in w))} "
          f"source={dict(Counter(Rc[d]['source'] for d in w))}")

# ---- 全市场第二遍: 连空窗内逐日量额空行数与个股空缺分布 ----
mkt2 = defaultdict(Counter); empty_dates_by_code = defaultdict(set)
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    assert r.fieldnames == FIELDS, r.fieldnames
    for row in r:
        d = row["date"]
        if "2026-10-12" <= d <= "2026-12-08":
            a = mkt2[d]; a["n"] += 1
            a["volE"] += row["volume"].strip() == ""
            a["amtE"] += row["amount"].strip() == ""
            a["toE"] += row["turnover"].strip() == ""
            a["isstE"] += row["isST"].strip() == ""
            a["src_" + row["source"]] += 1
            if row["volume"].strip() == "" and d >= "2026-10-13":
                empty_dates_by_code[row["code"]].add(d)
print("market_wide 2026-10-12..2026-12-08 daily (n/volE/amtE/toE/isstE/sources):")
for d in sorted(mkt2):
    a = mkt2[d]
    print(f"  {d} n={a['n']} volE={a['volE']} amtE={a['amtE']} toE={a['toE']} "
          f"isstE={a['isstE']} sources={ {k[4:]: v for k, v in a.items() if k.startswith('src_')} }")
win_days = [d for d in calendar if "2026-10-13" <= d <= "2026-12-08"]
volE_series = [mkt2[d]["volE"] for d in win_days]
print(f"streak_window market volE per day: min={min(volE_series)} max={max(volE_series)} "
      f"median={statistics.median(volE_series)} days_volE_eq_1={sum(x == 1 for x in volE_series)}/41 "
      f"2026-10-12 volE={mkt2['2026-10-12']['volE']} n={mkt2['2026-10-12']['n']}")
def longest_run(dates):
    best = cur = 0
    for d in win_days:
        cur = cur + 1 if d in dates else 0
        best = max(best, cur)
    return best
rank = sorted(((len(v), longest_run(v), c) for c, v in empty_dates_by_code.items()),
              reverse=True)
print(f"codes_with_any_vol_empty_in_streak_window={len(rank)} "
      f"top_by_empty_days(count,longest_run,code)={rank[:10]}")
print(f"002717 empty_days={len(empty_dates_by_code['002717'])} "
      f"longest_run={longest_run(empty_dates_by_code['002717'])}")
# 12-09起结构性空与002717关系: 其在sina段无行, 连空全在local段
print(f"002717 rows_in_gap_days_2026-12-09..16={sum(d in R for d in GAP_DAYS)}/6 "
      f"streak_source_dist={dict(Counter(R[d]['source'] for d in streak))} "
      f"sina_segment_market_volE=0 amount/isST/turnover 100% empty (asserted above)")

print("\nconclusion_5585: 002717 41 row-days 2026-10-13..2026-12-08 all fields frozen/flat "
      "with volume/amount/turnover empty every day, idiosyncratic vs same-window peers and "
      "market (not the 2026-12-09 sina structural emptiness); suspension vs delisting-"
      "arrangement vs data-source missingness cannot be distinguished from local fields "
      "alone - unverified, no assertion; HOLD 0/30 maintained, formal_pass=0")
print("unverified_5585: 002717 suspension/delisting-arrangement/listing status and the cause "
      "of frozen price + empty volume/amount/turnover (no listings/announcement/suspension "
      "table checked locally), whether it returns after 2026-12-16 (no rows after 2026-12-08 "
      "for this code, no 2026-12-17 rows in file), isST/amount truth for gap days, "
      "true seal/auction volume")

# ================= 5590 追加段 =================
# 5590 纸面HOLD 000016次长连空构成复核(续5585): 同窗(2026-10-13..2026-12-08)
# 次长连空8日(000016)与002717的逐日价格/量字段对照; 未核实明说.
# 只读本地, 不联网/不前填/不推仓. 先 assert 复现 5585 关键数.
print("\n=== 5590 000016 second-longest empty streak vs 002717 daily field comparison ===")

# ---- assert 复现 5585 关键数 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16") and len(calendar) == 730
assert st.st_size == 88107735
assert streak[0] == "2026-10-13" and streak[-1] == "2026-12-08" and len(streak) == 41
assert streak == win_days  # 连空段与全文件交易日历同窗完全重合
for fld in ("open", "high", "low", "close", "prev_close"):
    assert Counter(R[d][fld] for d in streak) == Counter({"0.45": 41}), fld
for fld in ("volume", "amount", "turnover"):
    assert Counter(R[d][fld] for d in streak) == Counter({"": 41}), fld
assert Counter(R[d]["isST"] for d in streak) == Counter({"1": 41})
assert Counter(R[d]["source"] for d in streak) == Counter({"local_v2_cache": 41})
assert sum(is_flat(R[d]) for d in streak) == 41
assert [sum(is_flat(R[d]) for d in ds[-W:]) for W in (20, 60, 120, 724)] == [20, 46, 47, 74]
assert R["2026-10-12"]["volume"] == "4808100.0" and R["2026-10-12"]["amount"] == "2163645.0"
assert max(d for d in ds if R[d]["amount"].strip() != "") == "2026-10-12"
assert len(early_empty) == 2 and early_empty == ["2025-04-29", "2026-04-29"]
assert min(volE_series) == 1 and max(volE_series) == 3 and statistics.median(volE_series) == 1
assert sum(x == 1 for x in volE_series) == 26
assert len(rank) == 8
assert rank == [(41, 41, "002717"), (8, 8, "000016"), (3, 3, "600180"),
                (1, 1, "603398"), (1, 1, "000972"), (1, 1, "000892"),
                (1, 1, "000877"), (1, 1, "000820")], rank
assert sum(d in R for d in GAP_DAYS) == 0
print("assertions_vs_5585 OK (total=2322809/size=88107735/calendar=730/002717 streak "
      "2026-10-13..2026-12-08 41d price5 frozen 0.45 vol=amount=turnover empty 41/41 "
      "isST='1' local 41/41 flat 41/41/flat W20,60,120,all=20,46,47,74/"
      "last nonempty 2026-10-12 vol=4808100.0 amount=2163645.0/earlier empty 2d/"
      "market volE min1 max3 median1 eq1 26/41/codes_with_empty=8 rank 41,8,3,1x5/"
      "002717 gap rows 0/6; HOLD 0/30沿5585未重查台账)")

# ---- 第三遍扫描: 取 000016 全文件行(基底只收 UNRET4) ----
R16 = {}
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    assert r.fieldnames == FIELDS, r.fieldnames
    for row in r:
        if row["code"] == "000016":
            R16[row["date"]] = row
ds16 = sorted(R16)
print(f"000016 symbol={R16[ds16[-1]]['symbol']} rows={len(ds16)} {ds16[0]}..{ds16[-1]} "
      f"last_close={R16[ds16[-1]]['close']} last_vol={R16[ds16[-1]]['volume']!r} "
      f"last_amount={R16[ds16[-1]]['amount']!r} last_isST={R16[ds16[-1]]['isST']!r} "
      f"last_source={R16[ds16[-1]]['source']}")
print(f"000016 full-file flat={sum(is_flat(R16[d]) for d in ds16)}/{len(ds16)} "
      f"vol_empty={sum(R16[d]['volume'].strip() == '' for d in ds16)} "
      f"vol_zero={sum(fnum(R16[d]['volume']) == 0 for d in ds16)} "
      f"amount_empty={sum(R16[d]['amount'].strip() == '' for d in ds16)} "
      f"turnover_empty={sum(R16[d]['turnover'].strip() == '' for d in ds16)} "
      f"isST_dist={dict(Counter(R16[d]['isST'] for d in ds16))} "
      f"source={dict(Counter(R16[d]['source'] for d in ds16))}")
print(f"000016 vol_empty_dates_full={ [d for d in ds16 if R16[d]['volume'].strip() == ''] }")
print(f"000016 rows_in_gap_days_2026-12-09..16={sum(d in R16 for d in GAP_DAYS)}/6 "
      f"gap_dates_present={[d for d in GAP_DAYS if d in R16]}")

# ---- 同窗构成与次长连空定位 ----
win16 = [d for d in ds16 if "2026-10-13" <= d <= "2026-12-08"]
empty16 = [d for d in win16 if R16[d]["volume"].strip() == ""]
print(f"000016 same_window rows={len(win16)} {win16[0]}..{win16[-1]} "
      f"missing_global_days={[d for d in win_days if d not in R16]} "
      f"flat={sum(is_flat(R16[d]) for d in win16)}/{len(win16)} "
      f"vol_empty={len(empty16)} vol_zero={sum(fnum(R16[d]['volume']) == 0 for d in win16)} "
      f"vol_pos={sum((fnum(R16[d]['volume']) or 0) > 0 for d in win16)} "
      f"amount_empty={sum(R16[d]['amount'].strip() == '' for d in win16)} "
      f"turnover_empty={sum(R16[d]['turnover'].strip() == '' for d in win16)} "
      f"close_first={R16[win16[0]]['close']} close_last={R16[win16[-1]]['close']} "
      f"distinct_close={len({R16[d]['close'] for d in win16})} "
      f"isST_dist={dict(Counter(R16[d]['isST'] for d in win16))} "
      f"source={dict(Counter(R16[d]['source'] for d in win16))}")
print(f"000016 empty8_dates={empty16} longest_run={longest_run(set(empty16))} "
      f"subset_of_002717_streak={set(empty16) <= set(streak)} "
      f"consecutive_in_calendar={empty16 == [d for d in win_days if empty16[0] <= d <= empty16[-1]]}")
# 与 5585 第二遍扫描的 empty_dates_by_code 交叉核对
assert set(empty16) == empty_dates_by_code["000016"]
print("cross_check empty16 == 5585 empty_dates_by_code['000016'] OK")

# ---- 逐日对照: 000016 连空8日 + 前一有行日 + 后一有行日, 同日 002717 并列 ----
i_first = ds16.index(empty16[0]); i_last = ds16.index(empty16[-1])
ctx16 = ds16[max(0, i_first - 1):i_last + 2]
print("daily_comparison (date | 000016 O H L C pc flat vol amount turnover isST source "
      "| 002717 same-date O H L C pc flat vol amount turnover isST source | market volE/n):")
for d in ctx16:
    a = R16[d]
    b = R.get(d)
    btxt = (f"O={b['open']} H={b['high']} L={b['low']} C={b['close']} pc={b['prev_close']} "
            f"flat={is_flat(b)} vol={b['volume']!r} amount={b['amount']!r} "
            f"turnover={b['turnover']!r} isST={b['isST']!r} source={b['source']}"
            if b else "NO_ROW")
    mtxt = f"volE={mkt2[d]['volE']} n={mkt2[d]['n']}" if d in mkt2 else "volE=n/a(not in 10-12..12-08 scan)"
    tag = "EMPTY8" if d in empty16 else ("PRE" if d == ctx16[0] else "POST")
    print(f"  {d} [{tag}] 000016 O={a['open']} H={a['high']} L={a['low']} C={a['close']} "
          f"pc={a['prev_close']} flat={is_flat(a)} vol={a['volume']!r} amount={a['amount']!r} "
          f"turnover={a['turnover']!r} isST={a['isST']!r} source={a['source']} "
          f"|| 002717 {btxt} || market {mtxt}")

# ---- 连空8日字段构成 vs 002717 连空41日签名 ----
for code, Rc, days in (("000016", R16, empty16), ("002717", R, streak)):
    print(f"signature {code} ndays={len(days)} {days[0]}..{days[-1]}:")
    for fld in ("open", "high", "low", "close", "prev_close", "volume", "amount",
                "turnover", "isST", "source"):
        vals = Counter(Rc[d][fld] for d in days)
        print(f"  {fld} distinct={len(vals)} values={dict(vals)} "
              f"empty={sum(Rc[d][fld].strip() == '' for d in days)}/{len(days)}")
    tuples = Counter(tuple(Rc[d][k] for k in ("open", "high", "low", "close", "prev_close"))
                     for d in days)
    print(f"  ohlc_prevclose_tuples distinct={len(tuples)} {dict(tuples)} "
          f"flat={sum(is_flat(Rc[d]) for d in days)}/{len(days)} "
          f"prev_close_eq_own_close={sum(fnum(Rc[d]['prev_close']) == fnum(Rc[d]['close']) for d in days)}/{len(days)}")

# ---- 000016 连空前后过渡与恢复 ----
pre16, post16 = ds16[i_first - 1], ds16[i_last + 1] if i_last + 1 < len(ds16) else None
print(f"000016 pre_empty_day={pre16} vol={R16[pre16]['volume']!r} amount={R16[pre16]['amount']!r} "
      f"close={R16[pre16]['close']} flat={is_flat(R16[pre16])}")
print(f"000016 post_empty_day={post16} " +
      (f"vol={R16[post16]['volume']!r} amount={R16[post16]['amount']!r} "
       f"turnover={R16[post16]['turnover']!r} close={R16[post16]['close']} "
       f"flat={is_flat(R16[post16])} isST={R16[post16]['isST']!r} source={R16[post16]['source']}"
       if post16 else "none"))
for a_d, b_d in ((pre16, empty16[0]), (empty16[-1], post16)):
    if b_d is None:
        continue
    print(f"transition 000016 {a_d} -> {b_d} field_by_field:")
    for fld in FIELDS:
        print(f"  {fld}: {R16[a_d][fld]!r} -> {R16[b_d][fld]!r} same={R16[a_d][fld] == R16[b_d][fld]}")
# 连空后至同窗末的恢复构成
after16 = [d for d in win16 if d > empty16[-1]]
before16 = [d for d in win16 if d < empty16[0]]
for label, w in (("before_empty_in_window", before16), ("after_empty_in_window", after16)):
    if w:
        print(f"000016 {label} n={len(w)} {w[0]}..{w[-1]} flat={sum(is_flat(R16[d]) for d in w)}/{len(w)} "
              f"vol_pos={sum((fnum(R16[d]['volume']) or 0) > 0 for d in w)} "
              f"vol_empty={sum(R16[d]['volume'].strip() == '' for d in w)} "
              f"close_first={R16[w[0]]['close']} close_last={R16[w[-1]]['close']} "
              f"distinct_close={len({R16[d]['close'] for d in w})}")
    else:
        print(f"000016 {label} n=0")
# 同窗逐日并列汇总: 000016 有量日 vs 002717 全空
print(f"same_window_overlap: 000016 vol_pos_days={sum((fnum(R16[d]['volume']) or 0) > 0 for d in win16)}/41 "
      f"on all of which 002717 vol_empty={sum(R[d]['volume'].strip() == '' for d in win16 if (fnum(R16[d]['volume']) or 0) > 0)}"
      f"/{sum((fnum(R16[d]['volume']) or 0) > 0 for d in win16)}; "
      f"both_empty_days={sum(R16[d]['volume'].strip() == '' and R[d]['volume'].strip() == '' for d in win16)}")

print("\nconclusion_5590: see report.md (000016 8-day empty streak daily composition vs "
      "002717 41-day frozen signature); cause cannot be distinguished from local fields "
      "alone - unverified, no assertion; HOLD 0/30 maintained, formal_pass=0")
print("unverified_5590: 000016 and 002717 suspension/delisting-arrangement/listing status "
      "and empty-streak cause (no listings/announcement/suspension table checked locally), "
      "whether either returns/changes after 2026-12-16 (no 2026-12-17 rows in file), "
      "isST/amount truth for gap days, true seal/auction volume")

# ---- 5590b: 000016 全文件量空段/缺行段定位(同窗8日是否为截断) ----
print("\n--- 5590b 000016 full-file empty/no-row runs ---")
def day_state(Rc, d):
    if d not in Rc:
        return "no_row"
    v = fnum(Rc[d]["volume"])
    return "vol_empty" if v is None else ("vol_zero" if v == 0 else "vol_pos")
for code, Rc in (("000016", R16), ("002717", R)):
    runs = []
    for d in calendar:
        s = day_state(Rc, d)
        if runs and runs[-1][0] == s:
            runs[-1][2] = d; runs[-1][3] += 1
        else:
            runs.append([s, d, d, 1])
    print(f"{code} calendar_runs_non_vol_pos={[(s, a, b, n) for s, a, b, n in runs if s != 'vol_pos']}")
    vp = [d for d in sorted(Rc) if (fnum(Rc[d]["volume"]) or 0) > 0]
    print(f"{code} last_vol_pos={vp[-1]} vol={Rc[vp[-1]]['volume']} amount={Rc[vp[-1]]['amount']} "
          f"close={Rc[vp[-1]]['close']} flat={is_flat(Rc[vp[-1]])} n_vol_pos={len(vp)}/{len(Rc)}")
    print(f"{code} missing_calendar_days={len([d for d in calendar if d not in Rc])} "
          f"first_missing={[d for d in calendar if d not in Rc][:3]} "
          f"last_row={max(Rc)} rows_after_last_vol_pos={len([d for d in Rc if d > vp[-1]])}")
# 000016 最后有量日前后逐日 + 价格冻结起点
vp16 = [d for d in ds16 if (fnum(R16[d]["volume"]) or 0) > 0]
j = ds16.index(vp16[-1])
print("000016 around last_vol_pos (last 3 vol_pos row-days + following 5 row-days):")
for d in ds16[j - 2:j + 6]:
    a = R16[d]
    print(f"  {d} O={a['open']} H={a['high']} L={a['low']} C={a['close']} pc={a['prev_close']} "
          f"flat={is_flat(a)} vol={a['volume']!r} amount={a['amount']!r} "
          f"turnover={a['turnover']!r} isST={a['isST']!r} source={a['source']}")
tail16 = ds16[j + 1:]
print(f"000016 rows_after_last_vol_pos n={len(tail16)} {tail16[0]}..{tail16[-1]} "
      f"all_vol_empty={all(R16[d]['volume'].strip() == '' for d in tail16)} "
      f"flat={sum(is_flat(R16[d]) for d in tail16)}/{len(tail16)} "
      f"distinct_close={sorted({R16[d]['close'] for d in tail16})} "
      f"isST_dist={dict(Counter(R16[d]['isST'] for d in tail16))} "
      f"missing_calendar_days_in_span={[d for d in calendar if tail16[0] <= d <= tail16[-1] and d not in R16]}")
for fld in ("open", "high", "low", "close", "prev_close", "volume", "amount", "turnover"):
    vals = Counter(R16[d][fld] for d in tail16)
    print(f"000016 tail_field {fld} distinct={len(vals)} values={dict(vals)}")
# 000016 消失后同窗剩余日: 002717 仍逐日有行连空
gone16 = [d for d in win_days if d > ds16[-1]]
print(f"after 000016 last row {ds16[-1]}: same_window_remaining_days={len(gone16)} "
      f"{gone16[0] if gone16 else None}..{gone16[-1] if gone16 else None} "
      f"002717 rows_present={sum(d in R for d in gone16)}/{len(gone16)} "
      f"002717 vol_empty={sum(R[d]['volume'].strip() == '' for d in gone16 if d in R)}")
print(f"market volE on 000016 empty8 days={[mkt2[d]['volE'] for d in empty16]} "
      f"(002717+000016 both empty those days, so volE>=2; volE==2 means exactly these two)")

# ---- 5590c: 锁定本项关键数(实跑复现后 assert) ----
assert len(ds16) == 691 and ds16[-1] == "2026-10-22" and R16[ds16[-1]]["close"] == "2.46"
assert empty16 == ["2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16",
                   "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22"]
assert len(win16) == 8 and len(gone16) == 33
assert vp16[-1] == "2026-09-03" and R16[vp16[-1]]["volume"] == "191728479.0"
assert len(tail16) == 29 and tail16[0] == "2026-09-04" and tail16[-1] == "2026-10-22"
assert all(R16[d]["close"] == "2.46" and R16[d]["volume"] == "" for d in tail16)
assert [mkt2[d]["volE"] for d in empty16] == [2] * 8
print("assertions_5590_locked OK (000016 rows=691 last=2026-10-22 close=2.46/"
      "empty8=2026-10-13..10-22/same_window rows=8 gone_after=33/"
      "last_vol_pos=2026-09-03 vol=191728479.0/tail_empty=29 2026-09-04..10-22 frozen 2.46/"
      "market volE=2 on all empty8 days)")


# ================= 5595 追加段 =================
# 5595 纸面HOLD 000016更早量空段恢复构成复核(续5590): 2024-12-30起10日等三段
# 量空后恢复有量的逐段构成; 未核实明说. 只读本地, 不联网/不前填/不推仓.
# 先 assert 复现 5590 关键数, 再逐段审计更早三段并与2026尾段对照.
print("\n=== 5595 000016 earlier vol-empty segments and recovery composition ===")

# ---- assert 复现 5590 关键数 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16") and len(calendar) == 730
assert st.st_size == 88107735
assert len(ds16) == 691 and ds16[0] == "2023-12-12" and ds16[-1] == "2026-10-22"
assert R16[ds16[-1]]["close"] == "2.46" and R16[ds16[-1]]["volume"] == ""
assert sum(is_flat(R16[d]) for d in ds16) == 54
for fld in ("volume", "amount", "turnover"):
    assert sum(R16[d][fld].strip() == "" for d in ds16) == 44, fld
assert sum(fnum(R16[d]["volume"]) == 0 for d in ds16) == 0
assert Counter(R16[d]["isST"] for d in ds16) == Counter({"0": 575, "1": 116})
assert Counter(R16[d]["source"] for d in ds16) == Counter({"local_v2_cache": 691})
assert vp16[-1] == "2026-09-03" and R16[vp16[-1]]["volume"] == "191728479.0"
assert R16[vp16[-1]]["amount"] == "471007520.0" and R16[vp16[-1]]["close"] == "2.46"
assert len(tail16) == 29 and tail16[0] == "2026-09-04" and tail16[-1] == "2026-10-22"
for fld in ("open", "high", "low", "close", "prev_close"):
    assert Counter(R16[d][fld] for d in tail16) == Counter({"2.46": 29}), fld
for fld in ("volume", "amount", "turnover"):
    assert Counter(R16[d][fld] for d in tail16) == Counter({"": 29}), fld
assert Counter(R16[d]["isST"] for d in tail16) == Counter({"1": 29})
assert empty16 == ["2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16",
                   "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22"]
assert sum(d in R16 for d in GAP_DAYS) == 0
print("assertions_vs_5590 OK (total=2322809/size=88107735/calendar=730/000016 rows=691 "
      "2023-12-12..2026-10-22 last close=2.46 vol empty/flat=54/691 vol=amount=turnover "
      "empty=44 each vol_zero=0/isST 0x575 1x116/local 691/last_vol_pos=2026-09-03 "
      "vol=191728479.0 amount=471007520.0 close=2.46/tail 29d 2026-09-04..10-22 "
      "price5 frozen 2.46 vol/amount/turnover empty 29/29 isST='1' 29/29/"
      "empty8 subset/gap rows 0/6; HOLD 0/30沿5590未重查台账)")

# ---- 全文件量空段定位(按交易日历连续) ----
def vol_empty_runs(Rc):
    runs = []
    for d in calendar:
        if d in Rc and Rc[d]["volume"].strip() == "":
            if runs and calendar.index(d) == calendar.index(runs[-1][-1]) + 1:
                runs[-1].append(d)
            else:
                runs.append([d])
    return runs

# calendar.index in loop is O(n^2) but n=730, fine; rebuild with position map for clarity
pos = {d: i for i, d in enumerate(calendar)}
runs16 = []
for d in calendar:
    if d in R16 and R16[d]["volume"].strip() == "":
        if runs16 and pos[d] == pos[runs16[-1][-1]] + 1:
            runs16[-1].append(d)
        else:
            runs16.append([d])
print(f"000016 vol_empty_runs n={len(runs16)} "
      f"{[(r[0], r[-1], len(r)) for r in runs16]} total_empty_days={sum(len(r) for r in runs16)}")
earlier = runs16[:-1]; tail_run = runs16[-1]
print(f"earlier_runs n={len(earlier)} {[(r[0], r[-1], len(r)) for r in earlier]} "
      f"tail_run={tail_run[0]}..{tail_run[-1]} n={len(tail_run)} tail_eq_tail16={tail_run == tail16}")

def show_row(tag, d):
    r = R16[d]
    print(f"    {tag} {d} O={r['open']} H={r['high']} L={r['low']} C={r['close']} "
          f"pc={r['prev_close']} flat={is_flat(r)} vol={r['volume']!r} "
          f"amount={r['amount']!r} turnover={r['turnover']!r} "
          f"isST={r['isST']!r} source={r['source']} symbol={r['symbol']}")

seg_summary = []
for si, seg in enumerate(earlier, 1):
    i_first, i_last = ds16.index(seg[0]), ds16.index(seg[-1])
    pre = ds16[i_first - 1] if i_first > 0 else None
    rec = ds16[i_last + 1] if i_last + 1 < len(ds16) else None
    print(f"\n-- earlier_segment_{si} {seg[0]}..{seg[-1]} row_days={len(seg)} "
          f"calendar_span_days={pos[seg[-1]] - pos[seg[0]] + 1} "
          f"missing_calendar_in_span={[d for d in calendar[pos[seg[0]]:pos[seg[-1]] + 1] if d not in R16]}")
    for fld in ("open", "high", "low", "close", "prev_close", "volume", "amount",
                "turnover", "isST", "source", "symbol"):
        vals = Counter(R16[d][fld] for d in seg)
        print(f"   field {fld} distinct={len(vals)} values={dict(vals)} "
              f"empty={sum(R16[d][fld].strip() == '' for d in seg)}/{len(seg)}")
    tuples = Counter(tuple(R16[d][k] for k in ("open", "high", "low", "close", "prev_close"))
                     for d in seg)
    print(f"   ohlc_prevclose_tuples distinct={len(tuples)} {dict(tuples)} "
          f"flat={sum(is_flat(R16[d]) for d in seg)}/{len(seg)} "
          f"prev_close_eq_own_close={sum(fnum(R16[d]['prev_close']) == fnum(R16[d]['close']) for d in seg)}/{len(seg)} "
          f"close_first={R16[seg[0]]['close']} close_last={R16[seg[-1]]['close']}")
    print("   daily:")
    if pre: show_row("PRE ", pre)
    for d in seg: show_row("SEG ", d)
    if rec: show_row("REC ", rec)
    # 恢复后5个有行日(含恢复首日)
    post5 = ds16[i_last + 1:i_last + 6]
    print(f"   post_recovery_5_row_days={post5}")
    for d in post5: show_row("POST", d)
    if pre:
        print(f"   pre_to_seg_first: pre_close={R16[pre]['close']} seg_first_close={R16[seg[0]]['close']} "
              f"chg_pct={(fnum(R16[seg[0]]['close']) / fnum(R16[pre]['close']) - 1) * 100:.4f} "
              f"pre_vol={R16[pre]['volume']} pre_amount={R16[pre]['amount']} "
              f"pre_flat={is_flat(R16[pre])} calendar_gap_pre_to_seg={pos[seg[0]] - pos[pre]}")
    if rec:
        seg_c = fnum(R16[seg[-1]]["close"]); rec_r = R16[rec]
        print(f"   recovery: date={rec} calendar_gap_seg_last_to_rec={pos[rec] - pos[seg[-1]]} "
              f"vol={rec_r['volume']} amount={rec_r['amount']} turnover={rec_r['turnover']} "
              f"vol_pos={fnum(rec_r['volume']) > 0} amount_pos={fnum(rec_r['amount']) > 0} "
              f"open_vs_seg_close_pct={(fnum(rec_r['open']) / seg_c - 1) * 100:.4f} "
              f"close_vs_seg_close_pct={(fnum(rec_r['close']) / seg_c - 1) * 100:.4f} "
              f"close_vs_rec_prev_close_pct={(fnum(rec_r['close']) / fnum(rec_r['prev_close']) - 1) * 100:.4f} "
              f"rec_prev_close={rec_r['prev_close']} rec_prev_close_eq_seg_close={fnum(rec_r['prev_close']) == seg_c} "
              f"rec_flat={is_flat(rec_r)} rec_isST={rec_r['isST']!r}")
        # 恢复后至下一量空段/尾段前的有量连续段长度
        nxt_empty = None
        for r_ in runs16:
            if r_[0] > seg[-1]:
                nxt_empty = r_[0]; break
        between = [d for d in ds16 if seg[-1] < d and (nxt_empty is None or d < nxt_empty)]
        print(f"   vol_pos_run_after_recovery_until_next_empty: n_row_days={len(between)} "
              f"{between[0]}..{between[-1]} next_empty_start={nxt_empty} "
              f"all_vol_pos={all((fnum(R16[d]['volume']) or 0) > 0 for d in between)} "
              f"close_first={R16[between[0]]['close']} close_last={R16[between[-1]]['close']}")
    seg_summary.append((seg[0], seg[-1], len(seg), pre, rec))

# ---- 与2026尾段对照 ----
print("\n-- tail_segment_contrast 2026-09-04..2026-10-22")
print(f"   tail row_days={len(tail_run)} calendar_span={pos[tail_run[-1]] - pos[tail_run[0]] + 1} "
      f"missing_in_span={[d for d in calendar[pos[tail_run[0]]:pos[tail_run[-1]] + 1] if d not in R16]} "
      f"flat={sum(is_flat(R16[d]) for d in tail_run)}/{len(tail_run)} "
      f"distinct_close={sorted({R16[d]['close'] for d in tail_run})} "
      f"vol_empty={sum(R16[d]['volume'].strip() == '' for d in tail_run)} "
      f"amount_empty={sum(R16[d]['amount'].strip() == '' for d in tail_run)} "
      f"turnover_empty={sum(R16[d]['turnover'].strip() == '' for d in tail_run)} "
      f"isST_dist={dict(Counter(R16[d]['isST'] for d in tail_run))}")
after_tail_cal = [d for d in calendar if d > tail_run[-1]]
print(f"   after_tail: next_row_day={None} calendar_days_after_last_row={len(after_tail_cal)} "
      f"{after_tail_cal[0]}..{after_tail_cal[-1]} rows_present={sum(d in R16 for d in after_tail_cal)} "
      f"recovered_in_file={any(d in R16 and (fnum(R16[d]['volume']) or 0) > 0 for d in after_tail_cal)}")
show_row("PRE ", vp16[-1]); show_row("SEG1", tail_run[0]); show_row("SEGL", tail_run[-1])
print(f"   earlier_segments_all_recovered_next_calendar_day="
      f"{[pos[rec] - pos[seg[-1]] for seg, (_, _, _, _, rec) in zip(earlier, seg_summary)]} "
      f"(calendar-day gaps seg_last->recovery; 1 = next trading day)")
print(f"seg_summary (start,end,n,pre,recovery)={seg_summary}")

print("\nconclusion_5595: see report.md (earlier three vol-empty segments of 000016 and "
      "their recovery composition vs unrecovered 2026 tail); cause cannot be "
      "distinguished from local fields alone - unverified, no assertion; "
      "HOLD 0/30 maintained, formal_pass=0")
print("unverified_5595: 000016 suspension/delisting-arrangement/listing status and "
      "vol-empty/recovery cause for each segment (no listings/announcement/suspension "
      "table checked locally), whether tail recovers after 2026-12-16 (no rows after "
      "2026-10-22 for this code, no 2026-12-17 rows in file), isST/amount truth for "
      "gap days, true seal/auction volume")


# ---- 5595b: 锁定本项关键数(实跑复现后 assert) ----
assert [(r[0], r[-1], len(r)) for r in runs16] == [
    ("2024-12-30", "2025-01-13", 10), ("2026-04-29", "2026-04-29", 1),
    ("2026-08-24", "2026-08-27", 4), ("2026-09-04", "2026-10-22", 29)]
assert seg_summary == [("2024-12-30", "2025-01-13", 10, "2024-12-27", "2025-01-14"),
                       ("2026-04-29", "2026-04-29", 1, "2026-04-28", "2026-04-30"),
                       ("2026-08-24", "2026-08-27", 4, "2026-08-21", "2026-08-28")]
_exp_seg = [("5.52", "0", "2025-01-14", "6.07", "10040299.0", "60944616.0"),
            ("3.41", "0", "2026-04-30", "3.24", "22094500.0", "71586176.0"),
            ("2.33", "1", "2026-08-28", "2.45", "372481726.0", "910789888.0")]
for seg, (px, isst, rec, rec_c, rec_v, rec_a) in zip(earlier, _exp_seg):
    for fld in ("open", "high", "low", "close", "prev_close"):
        assert Counter(R16[d][fld] for d in seg) == Counter({px: len(seg)}), (seg[0], fld)
    for fld in ("volume", "amount", "turnover"):
        assert Counter(R16[d][fld] for d in seg) == Counter({"": len(seg)}), (seg[0], fld)
    assert Counter(R16[d]["isST"] for d in seg) == Counter({isst: len(seg)})
    assert sum(is_flat(R16[d]) for d in seg) == len(seg)
    assert R16[rec]["close"] == rec_c and R16[rec]["volume"] == rec_v
    assert R16[rec]["amount"] == rec_a and R16[rec]["prev_close"] == px
    assert pos[rec] - pos[seg[-1]] == 1  # 恢复首日均为段末次一交易日
assert R16["2026-04-30"]["isST"] == "1"  # 段2 isST 段内'0'->恢复日'1'
assert len(after_tail_cal) == 39 and sum(d in R16 for d in after_tail_cal) == 0
print("assertions_5595_locked OK (runs 10/1/4/29=44/seg1 frozen 5.52 isST'0' rec "
      "2025-01-14 close6.07 vol10040299.0/seg2 frozen 3.41 isST'0' rec 2026-04-30 "
      "close3.24 vol22094500.0 isST->'1'/seg3 frozen 2.33 isST'1' rec 2026-08-28 "
      "close2.45 vol372481726.0/all rec next trading day, prev_close=frozen px/"
      "tail unrecovered, 39 calendar days after last row with 0 rows)")
