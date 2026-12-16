#!/usr/bin/env python3
"""5565 纸面HOLD缺口代码集进出构成复核(续5560): 只读本地, 不联网/不前填/不推仓.
5560 未核实项逐日构成: (1)六日代码集进出 7 只逐只构成+原始gap文件/done/failures对账;
(2)面板末日 close_nan=252 比无日线行254少2只, 定位该2只并逐只构成;
(3)12-08 amount/volume/turnover 空1行、12-15 vol_zero 1行定位.
先 assert 复现 5560 关键数."""
import csv, gzip, os
from collections import Counter, defaultdict
from datetime import datetime, date

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
GAPDIR = os.path.expanduser("~/workspace/data-3y")
GAP_DAYS = ["2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"]
BASE = "2026-12-08"
WATCH = [BASE] + GAP_DAYS
st = os.stat(DATA)
print("file", DATA)
print("size_bytes", st.st_size, "mtime", datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"))
for d in WATCH:
    print("weekday", d, date.fromisoformat(d).strftime("%a"))

total = 0; min_date = "9999"; max_date = ""
all_dates = set()
per_day_codes = {d: set() for d in WATCH}
per_day_rows = Counter()
# per-code history summary over whole file
first_date = {}; last_date = {}; n_rows = Counter()
last_le_base = {}      # last row with date<=2026-12-08 (tuple)
recent = defaultdict(dict)  # code -> date -> row tuple, dates>=2026-11-20
special = []           # (tag, row tuple)
FIELDS = ["date","code","symbol","open","high","low","close","volume","amount","prev_close","isST","turnover","source"]
with gzip.open(DATA, "rt", newline="") as f:
    r = csv.DictReader(f)
    assert r.fieldnames == FIELDS, r.fieldnames
    for row in r:
        total += 1; d = row["date"]; c = row["code"]
        all_dates.add(d)
        if d < min_date: min_date = d
        if d > max_date: max_date = d
        if c not in first_date or d < first_date[c]: first_date[c] = d
        if c not in last_date or d > last_date[c]: last_date[c] = d
        n_rows[c] += 1
        if d <= BASE and (c not in last_le_base or d > last_le_base[c][0]):
            last_le_base[c] = tuple(row[k] for k in FIELDS)
        if d >= "2026-11-20":
            recent[c][d] = tuple(row[k] for k in FIELDS)
        if d in per_day_codes:
            per_day_codes[d].add(c); per_day_rows[d] += 1
            if d == BASE and row["amount"].strip() == "":
                special.append(("base_amount_empty", recent[c][d]))
            if d in GAP_DAYS:
                try:
                    if float(row["volume"]) == 0: special.append(("gap_vol_zero", recent[c][d]))
                except ValueError:
                    special.append(("gap_vol_unparseable", recent[c][d]))

gap_rows = sum(per_day_rows[d] for d in GAP_DAYS)
print("total_rows", total, "date_range", min_date, max_date, "distinct_codes_whole_file", len(n_rows))
print("per_day_rows", {d: per_day_rows[d] for d in WATCH})

# ---- assert 复现 5560 ----
assert total == 2322809 and (min_date, max_date) == ("2023-12-12", "2026-12-16")
assert gap_rows == 19146
exp_rows = {"2026-12-08":3192,"2026-12-09":3192,"2026-12-10":3192,"2026-12-11":3191,
            "2026-12-14":3191,"2026-12-15":3191,"2026-12-16":3189}
assert dict(per_day_rows) == exp_rows, dict(per_day_rows)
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
    print(f"churn {a}->{b} added={sorted(added)} removed={sorted(removed)} common={len(per_day_codes[a]&per_day_codes[b])}")
union_gap = set().union(*(per_day_codes[d] for d in GAP_DAYS))
inter_gap = set.intersection(*(per_day_codes[d] for d in GAP_DAYS))
assert len(union_gap) == 3192 and len(inter_gap) == 3187
assert per_day_codes[BASE] - union_gap == {"002717"}
print(f"gap_union={len(union_gap)} gap_all_six={len(inter_gap)} churn_codes={sorted(churn_codes)}")
print("assertions_vs_5560 OK")

trading_recent = sorted(d for d in all_dates if d >= "2026-12-01")
print("trading_days_in_file_from_2026-12-01", trading_recent)

# ---- 原始 gap 文件对账: raw csv 代码集 vs 日线六日; done/failures 覆盖 ----
print("\n== raw_gap_files_reconciliation ==")
raw_files = {"2026-12-09":"gap_sina.csv","2026-12-10":"gap_sina.csv","2026-12-11":"gap_sina.csv",
             "2026-12-14":"gap_20261214.csv","2026-12-15":"gap_20261215.csv","2026-12-16":"gap_20261216.csv"}
done_files = {"2026-12-09":"gap_done.txt","2026-12-10":"gap_done.txt","2026-12-11":"gap_done.txt",
              "2026-12-14":"gap_20261214_done.txt","2026-12-15":"gap_20261215_done.txt","2026-12-16":"gap_20261216_done.txt"}
fail_files = {"2026-12-09":"gap_failures.txt","2026-12-10":"gap_failures.txt","2026-12-11":"gap_failures.txt",
              "2026-12-14":"gap_20261214_failures.txt","2026-12-15":"gap_20261215_failures.txt","2026-12-16":"gap_20261216_failures.txt"}
def bare(sym): return sym[2:] if sym[:2] in ("sh","sz") else sym
raw_cache = {}
for d in GAP_DAYS:
    fn = raw_files[d]
    if fn not in raw_cache:
        by_day = defaultdict(set); n = Counter()
        with open(os.path.join(GAPDIR, fn)) as fh:
            for line in fh:
                parts = line.strip().split(",")
                if len(parts) < 2: continue
                by_day[parts[0]].add(bare(parts[1])); n[parts[0]] += 1
        raw_cache[fn] = (by_day, n)
    by_day, n = raw_cache[fn]
    done = {bare(x.strip()) for x in open(os.path.join(GAPDIR, done_files[d])) if x.strip()}
    fails = [x.split("\t")[0].strip() for x in open(os.path.join(GAPDIR, fail_files[d])) if x.strip()]
    fail_codes = {bare(x) for x in fails}
    print(f"day {d} raw_file={fn} raw_rows={n[d]} raw_codes={len(by_day[d])} "
          f"raw_eq_daily={by_day[d]==per_day_codes[d]} raw_minus_daily={sorted(by_day[d]-per_day_codes[d])} "
          f"daily_minus_raw={sorted(per_day_codes[d]-by_day[d])} done_n={len(done)} "
          f"churn_in_done={sorted(churn_codes & done)} fail_lines={len(fails)} fail_codes={sorted(fail_codes)} "
          f"churn_in_fail={sorted(churn_codes & fail_codes)} fail_codes_present_in_daily_that_day={sorted(fail_codes & per_day_codes[d])}")

# ---- 面板 ----
print("\n== panel_check ==")
import numpy as np
panels = {}
for name in ["bs_aligned_9y.npz", "bs_aligned_v2.npz"]:
    z = np.load(os.path.expanduser(f"~/workspace/18w-work/{name}"), allow_pickle=True)
    days = [str(x) for x in z["days"]]; syms = [str(x) for x in z["syms"]]
    panels[name] = (z, days, syms)
    print(f"{name} days {days[0]}..{days[-1]} n={len(days)} syms_n={len(syms)} "
          f"amt_nan_last={int(np.isnan(z['amt'][-1]).sum())} close_nan_last={int(np.isnan(z['close_bs'][-1]).sum())} "
          f"isST_true_last={int(z['isST'][-1].sum())}")
    assert days[-1] == BASE and int(np.isnan(z["amt"][-1]).sum()) == 255
    assert int(np.isnan(z["close_bs"][-1]).sum()) == 252 and int(z["isST"][-1].sum()) == 140
z9, days9, syms9 = panels["bs_aligned_9y.npz"]
z2, days2, syms2 = panels["bs_aligned_v2.npz"]
print("panels_syms_identical_order", syms9 == syms2)
for k in ["amt","close_bs","isST"]:
    a, b = z9[k][-1], z2[k][-1]
    same = bool(np.array_equal(a, b, equal_nan=True)) if a.dtype != bool else bool((a == b).all())
    print(f"panels_last_row_{k}_identical", same)
panel_codes = [bare(s) for s in syms9]
panel_idx = {c: i for i, c in enumerate(panel_codes)}
assert len(panel_codes) == 3446 and len(set(panel_codes)) == 3446

print("\n== per_day_codes_vs_panel ==")
for d in WATCH:
    codes = per_day_codes[d]
    print(f"day {d} codes={len(codes)} in_panel={len(codes & set(panel_codes))} "
          f"not_in_panel={sorted(codes - set(panel_codes))} panel_absent_that_day={len(set(panel_codes)-codes)}")

def fmt_row(tup):
    d,c,sym,o,h,l,cl,vol,amt,prev,isst,turn,src = tup
    return (f"{d} {c} symbol={sym} O={o} H={h} L={l} C={cl} vol={vol} amount={amt} "
            f"prev_close={prev} isST={isst!r} turnover={turn} source={src}")

def panel_dossier(code, ndays=15):
    if code not in panel_idx:
        print(f"  panel: {code} NOT in panel syms"); return
    i = panel_idx[code]
    print(f"  panel sym={syms9[i]} last{ndays}d (date close amt isST):")
    for j in range(len(days9)-ndays, len(days9)):
        print(f"    {days9[j]} close={float(z9['close_bs'][j,i]):.4f} amt={float(z9['amt'][j,i]):.1f} isST={bool(z9['isST'][j,i])}")
    for k in ["close_bs","amt"]:
        col = z9[k][:, i]; ok = np.where(~np.isnan(col))[0]
        print(f"  panel {k} non_nan_days={len(ok)}/{len(days9)} last_non_nan={days9[ok[-1]] if len(ok) else None} "
              f"value={float(col[ok[-1]]):.4f}" if len(ok) else f"  panel {k} all_nan")

def dossier(code, title):
    print(f"\n-- {title} {code} --")
    print(f"  whole_file first={first_date.get(code)} last={last_date.get(code)} rows={n_rows.get(code,0)}")
    pat = "".join("1" if d in recent.get(code, {}) else "0" for d in trading_recent)
    print(f"  presence {trading_recent[0]}..{trading_recent[-1]} trading_days={trading_recent}")
    print(f"  presence_pattern={pat} (1=row in daily file)")
    if code in last_le_base:
        print("  last_row_le_2026-12-08:", fmt_row(last_le_base[code]))
    else:
        print("  last_row_le_2026-12-08: NONE")
    syms_recent = Counter(t[2] for t in recent.get(code, {}).values())
    print(f"  symbols_since_2026-11-20 {dict(syms_recent)}")
    for d in trading_recent:
        if d in recent.get(code, {}):
            print("   ", fmt_row(recent[code][d]))
    # prev_close continuity across each absence->return in recent window
    ds = sorted(recent.get(code, {}))
    for a, b in zip(ds, ds[1:]):
        gap_td = [x for x in trading_recent if a < x < b]
        if gap_td:
            print(f"  return_after_absence {a}->{b} absent_trading_days={gap_td} "
                  f"close_before={recent[code][a][6]} prev_close_on_return={recent[code][b][9]} "
                  f"equal={recent[code][a][6]==recent[code][b][9]}")
    panel_dossier(code)

print("\n== churn_code_dossiers ==")
for c in sorted(churn_codes):
    dossier(c, "churn")

# ---- close_nan 少2只定位 ----
print("\n== close_nan_minus2_locating (panel last day 2026-12-08) ==")
amt_last = z9["amt"][-1]; close_last = z9["close_bs"][-1]; isst_last = z9["isST"][-1]
base_codes = per_day_codes[BASE]
no_row = [c for c in panel_codes if c not in base_codes]
has_row = [c for c in panel_codes if c in base_codes]
print(f"panel_codes={len(panel_codes)} has_daily_row_2026-12-08={len(has_row)} no_daily_row={len(no_row)}")
print(f"daily_base_codes_not_in_panel={sorted(base_codes - set(panel_codes))}")
def nan_stats(codes, label):
    idx = [panel_idx[c] for c in codes]
    print(f"{label} n={len(codes)} amt_nan={int(np.isnan(amt_last[idx]).sum())} amt_zero={int((amt_last[idx]==0).sum())} "
          f"close_nan={int(np.isnan(close_last[idx]).sum())} close_zero={int((close_last[idx]==0).sum())} "
          f"isST_true={int(isst_last[idx].sum())}")
nan_stats(has_row, "has_row")
nan_stats(no_row, "no_row")
minus2 = [c for c in no_row if not np.isnan(close_last[panel_idx[c]])]
print(f"no_row_but_panel_close_non_nan (the minus2) = {minus2}")
for c in minus2:
    i = panel_idx[c]
    print(f"  {c} panel_close_last={float(close_last[i]):.4f} panel_amt_last={float(amt_last[i]):.1f} panel_isST_last={bool(isst_last[i])}")
has_row_close_nan = [c for c in has_row if np.isnan(close_last[panel_idx[c]])]
has_row_amt_nan = [c for c in has_row if np.isnan(amt_last[panel_idx[c]])]
print(f"has_row_but_close_nan={has_row_close_nan} has_row_but_amt_nan={has_row_amt_nan}")
assert len(no_row) == 254 and len(minus2) == 2
assert int(np.isnan(amt_last).sum()) == len(no_row) + len(has_row_amt_nan)
assert int(np.isnan(close_last).sum()) == len(no_row) - len(minus2) + len(has_row_close_nan)
print("identity amt_nan=255=254_no_row+has_row_amt_nan; close_nan=252=254-2+has_row_close_nan OK")

print("\n== no_row_254_composition ==")
lastd = Counter(last_le_base[c][0] if c in last_le_base else "NEVER_IN_DAILY_FILE" for c in no_row)
print("last_daily_date_le_base distribution (top15):", lastd.most_common(15))
print("never_in_daily_file", sum(1 for c in no_row if c not in n_rows),
      "in_daily_but_no_row_le_base", sum(1 for c in no_row if c in n_rows and c not in last_le_base))
print("last_row_isST distribution", Counter(last_le_base[c][10] if c in last_le_base else "NONE" for c in no_row))
print("no_row_present_in_gap_union", sorted(set(no_row) & union_gap))
yr = Counter((last_le_base[c][0][:4] if c in last_le_base else "NONE") for c in no_row)
print("last_daily_year distribution", dict(sorted(yr.items())))

rec = []
for c in no_row:
    i = panel_idx[c]; ok = np.where(~np.isnan(z9["amt"][:, i]))[0]
    rec.append((days9[ok[-1]] if len(ok) else "NEVER", c, bool(np.isnan(close_last[i]))))
dated = sorted([x for x in rec if x[0] != "NEVER"], reverse=True)
print("no_row_panel_amt_last_non_nan_top12 (date, code, close_nan_last):", dated[:12])
print("no_row_panel_amt_never_non_nan", sum(1 for x in rec if x[0] == "NEVER"))
for c in minus2:
    i = panel_idx[c]; carry = 0
    for j in range(len(days9)-1, -1, -1):
        if np.isnan(z9["amt"][j, i]) and not np.isnan(z9["close_bs"][j, i]): carry += 1
        else: break
    print(f"minus2 {c} trailing_panel_days_close_carried_amt_nan={carry}")

for c in minus2:
    dossier(c, "close_nan_minus2")

print("\n== special_rows ==")
for tag, tup in special:
    print(tag, fmt_row(tup))
    dossier(tup[1], tag)

print("\nconclusion: churn 7 codes and close_nan minus2 located with per-day composition above; "
      "raw gap csv code sets equal daily gap sets, churn codes in done lists and not in failure lists "
      "(fetch-failure not supported by local logs); suspension/delisting/new-listing cause still unverified; "
      "HOLD maintained, formal_pass=0")
print("unverified: listing/suspension/delisting status of churn and minus2 codes (no listings table locally checked), "
      "Baostock availability/isST calibre, ann feed end, 2026-12-17 rows (none in file), true seal/auction volume")
