#!/usr/bin/env python3
"""HELPER 4912: data-3y source x missingness cross-audit (continuing 4907 yearly coverage).
Coverage only: no backfill, no returns, no parameter scan. One frozen audit (trials=1).
Question: do the 15,957 isST-missing rows coincide exactly with a single source?
"""
import csv, gzip, hashlib, collections, os

P = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
MISS = {"", "na", "nan", "none", "null", "n/a", "--"}
def miss(v): return v is None or str(v).strip().lower() in MISS

h = hashlib.sha256()
with open(P, 'rb') as f:
    for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
print(f"file={P}\nbytes={os.path.getsize(P)} sha256={h.hexdigest()}")

COLS = ('isST', 'amount', 'turnover')
src = {}          # source -> stats
total = 0; dmin = None; dmax = None
seen = set(); dupn = 0
tot_miss = collections.Counter()
# cross counts
combo = collections.Counter()          # (source, isST_miss, amount_miss, turnover_miss)
miss_dates = {c: [None, None] for c in COLS}   # date range of missing rows per col
miss_by_src_date = collections.Counter()       # (source, date) for isST-missing rows

with gzip.open(P, 'rt', newline='') as f:
    r = csv.DictReader(f)
    print("columns=" + ",".join(r.fieldnames))
    for row in r:
        total += 1
        d = row['date']; sname = row.get('source', '')
        if miss(sname): sname = '<MISSING_SOURCE>'
        dmin = d if dmin is None or d < dmin else dmin
        dmax = d if dmax is None or d > dmax else dmax
        k = (d, row['symbol'])
        if k in seen: dupn += 1
        else: seen.add(k)
        s = src.setdefault(sname, dict(rows=0, codes=set(), dates=set(),
                                       isST=0, amount=0, turnover=0, close=0, volume=0,
                                       isST1=0, dmin=None, dmax=None))
        s['rows'] += 1; s['codes'].add(row['code']); s['dates'].add(d)
        s['dmin'] = d if s['dmin'] is None or d < s['dmin'] else s['dmin']
        s['dmax'] = d if s['dmax'] is None or d > s['dmax'] else s['dmax']
        m = {c: miss(row.get(c)) for c in COLS}
        for c in COLS:
            if m[c]:
                s[c] += 1; tot_miss[c] += 1
                lo, hi = miss_dates[c]
                miss_dates[c] = [d if lo is None or d < lo else lo,
                                 d if hi is None or d > hi else hi]
        for c in ('close', 'volume'):
            if miss(row.get(c)): s[c] += 1
        if not m['isST'] and str(row['isST']).strip() in ('1', '1.0', 'True', 'true'):
            s['isST1'] += 1
        combo[(sname, m['isST'], m['amount'], m['turnover'])] += 1
        if m['isST']:
            miss_by_src_date[(sname, d)] += 1

print(f"total_rows={total} date_range={dmin}..{dmax} dup_date_symbol={dupn}")
print(f"sources={sorted(src)}")
print("source rows share_pct uniq_codes trading_days date_min date_max "
      "miss_isST miss_isST_pct miss_amount miss_amount_pct miss_turnover miss_turnover_pct "
      "miss_close miss_volume isST1")
for name in sorted(src, key=lambda n: -src[n]['rows']):
    s = src[name]
    pct = lambda n, den=s['rows']: f"{100*n/den:.4f}" if den else "NA"
    print(f"{name} {s['rows']} {pct(s['rows'], total)} {len(s['codes'])} {len(s['dates'])} "
          f"{s['dmin']} {s['dmax']} {s['isST']} {pct(s['isST'])} {s['amount']} {pct(s['amount'])} "
          f"{s['turnover']} {pct(s['turnover'])} {s['close']} {s['volume']} {s['isST1']}")
pct_t = lambda n: f"{100*n/total:.4f}"
print(f"ALL {total} 100.0000 - - {dmin} {dmax} {tot_miss['isST']} {pct_t(tot_miss['isST'])} "
      f"{tot_miss['amount']} {pct_t(tot_miss['amount'])} {tot_miss['turnover']} {pct_t(tot_miss['turnover'])} "
      f"{sum(s['close'] for s in src.values())} {sum(s['volume'] for s in src.values())} "
      f"{sum(s['isST1'] for s in src.values())}")
for c in COLS:
    print(f"miss_{c}_total={tot_miss[c]} miss_{c}_date_range={miss_dates[c][0]}..{miss_dates[c][1]}")

print("combo source isST_miss amount_miss turnover_miss rows")
for key in sorted(combo):
    print(f"combo {key[0]} {int(key[1])} {int(key[2])} {int(key[3])} {combo[key]}")

# --- the 15,957 question: exact coincidence with a single source? ---
gap_n = tot_miss['isST']
src_with_isst_miss = {n: s['isST'] for n, s in src.items() if s['isST'] > 0}
print(f"isST_missing_total={gap_n}")
print(f"sources_with_isST_missing={src_with_isst_miss}")
single_source = len(src_with_isst_miss) == 1
print(f"isST_missing_in_single_source={single_source}")
exact = False; gap_source = None
if single_source:
    gap_source = next(iter(src_with_isst_miss))
    s = src[gap_source]
    # exact coincidence = every isST-missing row is in that source AND every row of that source is isST-missing
    exact = (s['isST'] == gap_n == s['rows'])
    print(f"gap_source={gap_source} gap_source_rows={s['rows']} gap_source_isST_missing={s['isST']} "
          f"gap_source_amount_missing={s['amount']} gap_source_turnover_missing={s['turnover']} "
          f"gap_source_date_range={s['dmin']}..{s['dmax']} gap_source_trading_days={len(s['dates'])} "
          f"gap_source_uniq_codes={len(s['codes'])}")
    print("isST_missing_by_date=" + str(dict(sorted(
        (d, n) for (sn, d), n in miss_by_src_date.items() if sn == gap_source))))
print(f"isST_gap_exactly_equals_single_source_rows={exact}")
# amount/turnover: how much sits outside the gap source?
for c in ('amount', 'turnover'):
    inside = src[gap_source][c] if gap_source else 0
    print(f"miss_{c}_inside_gap_source={inside} miss_{c}_outside_gap_source={tot_miss[c]-inside} "
          f"miss_{c}_outside_by_source={ {n: s[c] for n, s in src.items() if n != gap_source and s[c] > 0} }")

gap_cleared = gap_n == 0
print(f"gap_cleared={gap_cleared}")
print("conclusion=" + ("gap cleared" if gap_cleared else
      "gap NOT cleared; 62/548/632 paper HOLD continues (fail-closed)"))
print("formal_pass=0")
print("trials=1")

# assertions: internal consistency only (no assumption that gap==15957 baked in as pass/fail of data)
assert sum(s['rows'] for s in src.values()) == total
for c in COLS:
    assert sum(s[c] for s in src.values()) == tot_miss[c], c
assert sum(combo.values()) == total
assert dupn == 0
if single_source:
    assert src[gap_source]['isST'] == gap_n
print("ALL_ASSERTIONS=PASS")
