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
