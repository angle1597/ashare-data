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
