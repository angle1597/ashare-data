#!/usr/bin/env python3
"""4929: top20 winners' ex-ante amount percentile, lookback-neighbourhood grid (cont. 4910).
Descriptive only: winner ex-ante feature, chasing already falsified, NOT a buy signal.
Grid (pre-specified, no best-cell picking): lookback L in {1,3,5,10} trading days
  x statistic {median pct, share pct>=80, share pct<50} = 12 cells.
Question is only whether the 4910 conclusion (winners' ex-ante amount is HIGH,
not low/cold) is stable across L. No threshold scan to revive anything.
Definitions identical to 4910:
  top20 = main-board top20 by gain10 = close(E)/close(base)-1, base = 10 trading
  days before end date E; excl. missing (fail-closed), point-in-time isST=1 on
  base or E, close<3 on base or E.
  pre-L days = L trading days ending at base inclusive (4910 pre5 ends at base).
  pool = union of codes over pre-L days, present all L days, fail-closed on
  missing isST/amount any day, excl. point-in-time isST=1 any day; price filter
  NOT applied to pool. pct = 100*(#pool mean-amount < own + 0.5*#equal)/pool_N,
  own amount = mean amount over pre-L days.
Samples:
  (a) recent: E = latest usable date (fail-closed vs isST/amount gap tail).
  (b) historical: E = last trading day of each ISO week (usually Friday),
      common sample for all L (index >= 19 so L=10 pre-window exists),
      E <= latest usable date; weeks with <20 eligible are skipped and counted.
Post-seat returns / terminal value / return t: NOT recomputed here (duplicates
4771, cited in report). The only t printed is a naive descriptive t of weekly
median pct vs 50 across weeks (overlapping 10d windows => dependence, not a
significance claim, not a return).
"""
import gzip, csv, math, bisect, hashlib
from collections import defaultdict
from datetime import date

SRC = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
LOOKBACKS = [1, 3, 5, 10]

def fnum(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None

h = hashlib.sha256()
with open(SRC, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""):
        h.update(chunk)
print(f"source={SRC}")
print(f"source_sha256={h.hexdigest()}")

rows_by_date = defaultdict(dict)
total = 0
miss_isst = miss_amount = 0
dates = set()
with gzip.open(SRC, "rt", newline="") as f:
    for r in csv.DictReader(f):
        total += 1
        d, code = r["date"], r["code"].zfill(6)
        dates.add(d)
        isst, amount, close = fnum(r.get("isST")), fnum(r.get("amount")), fnum(r.get("close"))
        if isst is None: miss_isst += 1
        if amount is None: miss_amount += 1
        rows_by_date[d][code] = dict(close=close, amount=amount, isST=isst)

all_dates = sorted(dates)
print(f"total_rows={total}")
print(f"min_date={all_dates[0]} max_date={all_dates[-1]} n_dates={len(all_dates)}")
print(f"missing_isST_rows={miss_isst} missing_amount_rows={miss_amount}")
for d in all_dates[-15:]:
    day = rows_by_date[d]
    print(f"date={d} rows={len(day)} miss_isST={sum(1 for v in day.values() if v['isST'] is None)} "
          f"miss_amount={sum(1 for v in day.values() if v['amount'] is None)} "
          f"isST1={sum(1 for v in day.values() if v['isST']==1)}")

usable = [d for d in all_dates
          if all(v["isST"] is not None for v in rows_by_date[d].values())
          and sum(1 for v in rows_by_date[d].values() if v["amount"] is None) < len(rows_by_date[d]) / 2]
assert usable
latest_usable = usable[-1]
print(f"latest_usable_date={latest_usable} max_date_in_file={all_dates[-1]} "
      f"unusable_tail={[d for d in all_dates if d > latest_usable]}")
date_idx = {d: i for i, d in enumerate(all_dates)}

def quantile(sorted_vals, q):
    i = (len(sorted_vals) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return sorted_vals[lo] if lo == hi else sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)

def pct_rank(sorted_vals, amount):
    less = bisect.bisect_left(sorted_vals, amount)
    eq = bisect.bisect_right(sorted_vals, amount) - less
    return 100.0 * (less + 0.5 * eq) / len(sorted_vals)

def top20_for(end):
    ei = date_idx[end]
    base = all_dates[ei - 10]
    base_day, end_day = rows_by_date[base], rows_by_date[end]
    funnel = dict(both_days=0, excl_missing=0, excl_st=0, excl_price_lt3=0, eligible=0)
    cands = []
    for code, b in base_day.items():
        e = end_day.get(code)
        if e is None: continue
        funnel["both_days"] += 1
        if b["isST"] is None or e["isST"] is None or b["amount"] is None \
           or b["close"] is None or e["close"] is None or b["close"] <= 0:
            funnel["excl_missing"] += 1; continue
        if b["isST"] == 1 or e["isST"] == 1:
            funnel["excl_st"] += 1; continue
        if b["close"] < 3 or e["close"] < 3:
            funnel["excl_price_lt3"] += 1; continue
        funnel["eligible"] += 1
        cands.append((code, e["close"] / b["close"] - 1))
    assert funnel["both_days"] == funnel["excl_missing"] + funnel["excl_st"] \
        + funnel["excl_price_lt3"] + funnel["eligible"]
    cands.sort(key=lambda x: (-x[1], x[0]))
    return base, funnel, cands[:20]

def pool_pcts(end, L, top_codes):
    """Return (pool_funnel, {code: pct for top codes in pool})."""
    ei = date_idx[end]
    base_i = ei - 10
    pre_dates = all_dates[base_i - L + 1: base_i + 1]
    assert len(pre_dates) == L and pre_dates[-1] == all_dates[base_i]
    union_codes = set()
    for d in pre_dates:
        union_codes |= set(rows_by_date[d].keys())
    pf = dict(union_codes=len(union_codes), excl_not_present_all=0,
              excl_missing_failclosed=0, excl_isST_any=0, pool_N=0)
    pool = []
    for code in sorted(union_codes):
        recs = [rows_by_date[d].get(code) for d in pre_dates]
        if any(r is None for r in recs):
            pf["excl_not_present_all"] += 1; continue
        if any(r["isST"] is None or r["amount"] is None for r in recs):
            pf["excl_missing_failclosed"] += 1; continue
        if any(r["isST"] == 1 for r in recs):
            pf["excl_isST_any"] += 1; continue
        pf["pool_N"] += 1
        pool.append((code, sum(r["amount"] for r in recs) / L))
    assert pf["union_codes"] == pf["excl_not_present_all"] + pf["excl_missing_failclosed"] \
        + pf["excl_isST_any"] + pf["pool_N"]
    pool_amounts = sorted(a for _, a in pool)
    pool_map = dict(pool)
    pcts = {c: pct_rank(pool_amounts, pool_map[c]) for c in top_codes if c in pool_map}
    return pre_dates, pf, pcts

def stats3(pcts):
    """Grid statistics for one set of top20 pcts."""
    sp = sorted(pcts)
    n = len(pcts)
    return dict(n=n, median=quantile(sp, 0.5),
                share_ge80=sum(1 for p in pcts if p >= 80) / n,
                share_lt50=sum(1 for p in pcts if p < 50) / n,
                cnt_ge80=sum(1 for p in pcts if p >= 80),
                cnt_lt50=sum(1 for p in pcts if p < 50))

# ---------- (a) recent day grid ----------
end = latest_usable
base, funnel, top20 = top20_for(end)
assert len(top20) == 20
print(f"recent_end_date={end} recent_base_date={base} window_start={all_dates[date_idx[end]-9]}")
print("recent_top20_funnel " + " ".join(f"{k}={v}" for k, v in funnel.items()))
print(f"recent_top20_codes={[c for c, _ in top20]}")
recent = {}
for L in LOOKBACKS:
    pre_dates, pf, pcts = pool_pcts(end, L, [c for c, _ in top20])
    s = stats3(list(pcts.values()))
    recent[L] = s
    print(f"recent_grid L={L} pre_dates={pre_dates} pool_N={pf['pool_N']} "
          f"union_codes={pf['union_codes']} excl_not_present_all={pf['excl_not_present_all']} "
          f"excl_missing_failclosed={pf['excl_missing_failclosed']} excl_isST_any={pf['excl_isST_any']} "
          f"top20_in_pool={s['n']} median_pct={s['median']:.2f} "
          f"share_ge80={s['share_ge80']:.4f} cnt_ge80={s['cnt_ge80']} "
          f"share_lt50={s['share_lt50']:.4f} cnt_lt50={s['cnt_lt50']}")
# reproduce 4910 / 4905 headlines
assert abs(recent[1]["median"] - 81.66) < 0.01, recent[1]
assert abs(recent[5]["median"] - 86.16) < 0.01, recent[5]
print("recent_reproduces_4905_L1_median81.66_and_4910_L5_median86.16=1")

# ---------- (b) historical weekly grid ----------
# last trading day of each ISO week, common sample ei>=19, E<=latest_usable
week_last = {}
for d in all_dates:
    if d > latest_usable:
        continue
    iso = date.fromisoformat(d).isocalendar()
    week_last[(iso[0], iso[1])] = d  # dates ascending, last write = last trading day
week_ends_all = sorted(week_last.values())
week_ends = [d for d in week_ends_all if date_idx[d] >= 19]
print(f"weekly_last_trading_days_total={len(week_ends_all)} "
      f"excl_insufficient_history_ei_lt19={len(week_ends_all)-len(week_ends)} "
      f"weekly_candidate_weeks={len(week_ends)} first={week_ends[0]} last={week_ends[-1]}")

weekly = {L: [] for L in LOOKBACKS}      # per-week stats3 dicts (+end)
pooled = {L: [] for L in LOOKBACKS}      # all seat pcts
skipped = []
seats_total = 0
for end_w in week_ends:
    _, fw, top_w = top20_for(end_w)
    if len(top_w) < 20:
        skipped.append((end_w, fw["eligible"]))
        continue
    seats_total += 20
    for L in LOOKBACKS:
        _, pf, pcts = pool_pcts(end_w, L, [c for c, _ in top_w])
        s = stats3(list(pcts.values()))
        s["end"] = end_w
        s["pool_N"] = pf["pool_N"]
        weekly[L].append(s)
        pooled[L].extend(pcts.values())
print(f"weekly_weeks_used={len(weekly[LOOKBACKS[0]])} weekly_weeks_skipped_lt20eligible={len(skipped)} "
      f"skipped={skipped} seats_total={seats_total}")
assert all(len(weekly[L]) == len(weekly[LOOKBACKS[0]]) for L in LOOKBACKS)
n_weeks = len(weekly[LOOKBACKS[0]])
print(f"weekly_end_range={weekly[LOOKBACKS[0]][0]['end']}..{weekly[LOOKBACKS[0]][-1]['end']}")

def mean_sd_t(vals, mu0):
    n = len(vals)
    m = sum(vals) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1)) if n > 1 else 0.0
    t = (m - mu0) / (sd / math.sqrt(n)) if sd > 0 else float("nan")
    return m, sd, t

hist = {}
for L in LOOKBACKS:
    wk = weekly[L]
    medians = [s["median"] for s in wk]
    sm = sorted(medians)
    m_mean, m_sd, t_vs50 = mean_sd_t(medians, 50.0)
    sh80 = sorted(s["share_ge80"] for s in wk)
    sh50 = sorted(s["share_lt50"] for s in wk)
    ps = stats3(pooled[L])
    in_pool = sum(s["n"] for s in wk)
    hist[L] = dict(median_of_weekly_medians=quantile(sm, 0.5),
                   pooled_median=ps["median"], pooled_share_ge80=ps["share_ge80"],
                   pooled_share_lt50=ps["share_lt50"], t_vs50=t_vs50)
    print(f"hist_grid L={L} weeks={n_weeks} seats_total={seats_total} seats_in_pool={in_pool} "
          f"seats_not_in_pool={seats_total-in_pool} coverage={in_pool/seats_total:.4f} "
          f"weeks_top20_in_pool_lt20={sum(1 for s in wk if s['n']<20)} "
          f"pool_N_median={quantile(sorted(s['pool_N'] for s in wk),0.5):.0f}")
    print(f"hist_grid L={L} weekly_median_pct: median_of_medians={quantile(sm,0.5):.2f} "
          f"p10={quantile(sm,0.10):.2f} p90={quantile(sm,0.90):.2f} mean={m_mean:.2f} sd={m_sd:.2f} "
          f"t_naive_vs50={t_vs50:.2f} share_weeks_median_gt50={sum(1 for v in medians if v>50)/n_weeks:.4f} "
          f"share_weeks_median_ge80={sum(1 for v in medians if v>=80)/n_weeks:.4f}")
    print(f"hist_grid L={L} weekly_share_ge80: median={quantile(sh80,0.5):.4f} "
          f"p10={quantile(sh80,0.10):.4f} p90={quantile(sh80,0.90):.4f} "
          f"weekly_share_lt50: median={quantile(sh50,0.5):.4f} "
          f"p10={quantile(sh50,0.10):.4f} p90={quantile(sh50,0.90):.4f}")
    print(f"hist_grid L={L} pooled_seats: n={ps['n']} median_pct={ps['median']:.2f} "
          f"share_ge80={ps['share_ge80']:.4f} cnt_ge80={ps['cnt_ge80']} "
          f"share_lt50={ps['share_lt50']:.4f} cnt_lt50={ps['cnt_lt50']}")

# per-year (by end-date year): median of weekly medians, each L
years = sorted({s["end"][:4] for s in weekly[LOOKBACKS[0]]})
for y in years:
    parts = []
    for L in LOOKBACKS:
        meds = sorted(s["median"] for s in weekly[L] if s["end"][:4] == y)
        parts.append(f"L{L}:weeks={len(meds)},median_of_weekly_medians={quantile(meds,0.5):.2f}")
    print(f"by_year year={y} " + " ".join(parts))

# stability across L (range, no best cell)
for key in ["median_of_weekly_medians", "pooled_median", "pooled_share_ge80",
            "pooled_share_lt50", "t_vs50"]:
    vals = [hist[L][key] for L in LOOKBACKS]
    print(f"stability_across_L {key}: values={[round(v,4) for v in vals]} "
          f"min={min(vals):.4f} max={max(vals):.4f} range={max(vals)-min(vals):.4f}")
for key in ["median", "share_ge80", "share_lt50"]:
    vals = [recent[L][key] for L in LOOKBACKS]
    print(f"recent_stability_across_L {key}: values={[round(v,4) for v in vals]} "
          f"min={min(vals):.4f} max={max(vals):.4f} range={max(vals)-min(vals):.4f}")

print(f"grid_cells={len(LOOKBACKS)*3} lookbacks={LOOKBACKS} stats=median,share_ge80,share_lt50")
print("null_reference: pool pct uniform => median~50 share_ge80~0.20 share_lt50~0.50")
print("assertions=all_pass")
print("formal_pass=0 descriptive_only=1 return_tested=0 buy_signal=0 best_cell_picked=0")
