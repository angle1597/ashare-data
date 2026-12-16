#!/usr/bin/env python3
"""4951: top20 winners ex-ante joint distribution (cont. 4929/4910). Descriptive only, NOT a buy signal.
Pre-specified bins (fixed before running, no scan):
  amount_pct5 (4929/4910 def: mean amount over 5 trading days ending at base inclusive,
    percentile within same-week pool) tertiles: <33.3333 / [33.3333,66.6667) / >=66.6667
  pos60 at base: (close_base-min)/(max-min) of closes over 60 trading days ending at base
    inclusive; bins <0.3 / [0.3,0.5) / [0.5,0.7) / >=0.7. max==min -> pos60 undefined, excl+count.
  Joint = 3x4 = 12 cells.
Winners: identical to 4929 (main-board top20 by gain10=close(E)/close(base)-1, base=E-10td;
  excl missing fail-closed, point-in-time isST=1 on base/E, close<3 on base/E; E = last trading
  day of each ISO week, E<=latest usable, ei>=19 => 151 candidate weeks).
Joint eligibility (winners and control alike): in 4929 amount pool (present all pre5 days,
  isST/amount non-missing fail-closed, isST=0 all pre5; price filter not applied to pool)
  AND pos60 computable (present all 60 days, close/isST non-missing fail-closed all 60,
  isST=0 all 60). Weeks with base index <59 cannot form pos60: excluded and counted.
Control: same-week full joint-eligible pool pooled over weeks (stock-weeks; winners included,
  ~20/~3000 per week), same bins. No returns computed.
"""
import gzip, csv, math, bisect, hashlib
from collections import defaultdict, Counter
from datetime import date

SRC = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
AMT_BINS = [(0, 100/3, "amt<33.3"), (100/3, 200/3, "amt33.3-66.7"), (200/3, 100.0001, "amt>=66.7")]
POS_BINS = [(0, 0.3, "pos<0.3"), (0.3, 0.5, "pos0.3-0.5"), (0.5, 0.7, "pos0.5-0.7"), (0.7, 1.0001, "pos>=0.7")]

def fnum(x):
    try:
        v = float(x); return v if math.isfinite(v) else None
    except (TypeError, ValueError): return None

h = hashlib.sha256()
with open(SRC, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
print(f"source={SRC}\nsource_sha256={h.hexdigest()}")

rows_by_date = defaultdict(dict); total = miss_isst = miss_amount = 0; dates = set()
with gzip.open(SRC, "rt", newline="") as f:
    for r in csv.DictReader(f):
        total += 1; d, code = r["date"], r["code"].zfill(6); dates.add(d)
        isst, amount, close = fnum(r.get("isST")), fnum(r.get("amount")), fnum(r.get("close"))
        if isst is None: miss_isst += 1
        if amount is None: miss_amount += 1
        rows_by_date[d][code] = dict(close=close, amount=amount, isST=isst)
all_dates = sorted(dates); date_idx = {d: i for i, d in enumerate(all_dates)}
print(f"total_rows={total}\nmin_date={all_dates[0]} max_date={all_dates[-1]} n_dates={len(all_dates)}")
print(f"missing_isST_rows={miss_isst} missing_amount_rows={miss_amount}")
usable = [d for d in all_dates if all(v["isST"] is not None for v in rows_by_date[d].values())
          and sum(1 for v in rows_by_date[d].values() if v["amount"] is None) < len(rows_by_date[d]) / 2]
latest_usable = usable[-1]
print(f"latest_usable_date={latest_usable} unusable_tail={[d for d in all_dates if d > latest_usable]}")

# per-code aligned series for pos60
codes_all = sorted({c for d in all_dates for c in rows_by_date[d]})
series = {c: [None] * len(all_dates) for c in codes_all}
for d in all_dates:
    i = date_idx[d]
    for c, v in rows_by_date[d].items(): series[c][i] = (v["close"], v["isST"])

def quantile(sv, q):
    i = (len(sv) - 1) * q; lo, hi = int(math.floor(i)), int(math.ceil(i))
    return sv[lo] if lo == hi else sv[lo] + (sv[hi] - sv[lo]) * (i - lo)

def top20_for(end):
    ei = date_idx[end]; base = all_dates[ei - 10]
    bd, ed = rows_by_date[base], rows_by_date[end]
    funnel = dict(both_days=0, excl_missing=0, excl_st=0, excl_price_lt3=0, eligible=0); cands = []
    for code, b in bd.items():
        e = ed.get(code)
        if e is None: continue
        funnel["both_days"] += 1
        if b["isST"] is None or e["isST"] is None or b["amount"] is None or b["close"] is None or e["close"] is None or b["close"] <= 0:
            funnel["excl_missing"] += 1; continue
        if b["isST"] == 1 or e["isST"] == 1: funnel["excl_st"] += 1; continue
        if b["close"] < 3 or e["close"] < 3: funnel["excl_price_lt3"] += 1; continue
        funnel["eligible"] += 1; cands.append((code, e["close"] / b["close"] - 1))
    cands.sort(key=lambda x: (-x[1], x[0]))
    return base, funnel, cands[:20]

def joint_pool(end):
    """Return (funnel, {code:(amt_pct,pos60)} for joint-eligible pool)."""
    ei = date_idx[end]; base_i = ei - 10
    pre_dates = all_dates[base_i - 4: base_i + 1]; assert len(pre_dates) == 5
    union = set()
    for d in pre_dates: union |= set(rows_by_date[d].keys())
    pf = Counter(union_codes=len(union))
    pool = []
    for code in sorted(union):
        recs = [rows_by_date[d].get(code) for d in pre_dates]
        if any(r is None for r in recs): pf["excl_not_present_pre5"] += 1; continue
        if any(r["isST"] is None or r["amount"] is None for r in recs): pf["excl_missing_pre5_failclosed"] += 1; continue
        if any(r["isST"] == 1 for r in recs): pf["excl_isST_pre5"] += 1; continue
        pf["amount_pool_N"] += 1
        win = series[code][base_i - 59: base_i + 1]; assert len(win) == 60
        if any(w is None for w in win): pf["excl_not_present_60d"] += 1; continue
        if any(w[0] is None or w[1] is None for w in win): pf["excl_missing_60d_failclosed"] += 1; continue
        if any(w[1] == 1 for w in win): pf["excl_isST_60d"] += 1; continue
        closes = [w[0] for w in win]; lo, hi = min(closes), max(closes)
        if hi <= lo: pf["excl_pos60_flat"] += 1; continue
        pf["joint_pool_N"] += 1
        pool.append((code, sum(r["amount"] for r in recs) / 5, (closes[-1] - lo) / (hi - lo)))
    amounts = sorted(a for _, a, _ in pool)
    out = {}
    for code, amt, pos in pool:
        less = bisect.bisect_left(amounts, amt); eq = bisect.bisect_right(amounts, amt) - less
        out[code] = (100.0 * (less + 0.5 * eq) / len(amounts), pos)
    return pf, out

def cell(amt_pct, pos):
    ai = 0 if amt_pct < 100/3 else (1 if amt_pct < 200/3 else 2)
    pi = 0 if pos < 0.3 else (1 if pos < 0.5 else (2 if pos < 0.7 else 3))
    return ai, pi

week_last = {}
for d in all_dates:
    if d > latest_usable: continue
    iso = date.fromisoformat(d).isocalendar(); week_last[(iso[0], iso[1])] = d
week_ends_all = sorted(week_last.values())
cand = [d for d in week_ends_all if date_idx[d] >= 19]           # 4929 sample
used = [d for d in cand if date_idx[d] - 10 >= 59]               # pos60 needs base_i>=59
print(f"weekly_candidate_weeks_4929={len(cand)} first={cand[0]} last={cand[-1]}")
print(f"excl_pos60_insufficient_history={len(cand)-len(used)} weeks_used={len(used)} first={used[0]} last={used[-1]}")

win_cells, ctl_cells = Counter(), Counter()
win_amt, win_pos, ctl_amt, ctl_pos = [], [], [], []
seats = seats_joint = 0; funnel_tot = Counter(); pool_ns = []
by_year = defaultdict(lambda: [Counter(), Counter(), 0, 0])  # win, ctl, win_n, ctl_n
for end_w in used:
    _, fw, top_w = top20_for(end_w); assert len(top_w) == 20
    pf, pool = joint_pool(end_w); funnel_tot.update(pf); pool_ns.append(pf["joint_pool_N"])
    seats += 20
    for code, (pct, pos) in pool.items():
        ctl_cells[cell(pct, pos)] += 1; ctl_amt.append(pct); ctl_pos.append(pos)
        by_year[end_w[:4]][1][cell(pct, pos)] += 1; by_year[end_w[:4]][3] += 1
    for code, _ in top_w:
        if code not in pool: continue
        seats_joint += 1; pct, pos = pool[code]
        win_cells[cell(pct, pos)] += 1; win_amt.append(pct); win_pos.append(pos)
        by_year[end_w[:4]][0][cell(pct, pos)] += 1; by_year[end_w[:4]][2] += 1
print(f"seats_total={seats} seats_in_joint={seats_joint} seats_not_in_joint={seats-seats_joint} coverage={seats_joint/seats:.4f}")
print("pool_funnel_pooled_stockweeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["union_codes","excl_not_present_pre5","excl_missing_pre5_failclosed","excl_isST_pre5","amount_pool_N",
       "excl_not_present_60d","excl_missing_60d_failclosed","excl_isST_60d","excl_pos60_flat","joint_pool_N"]))
print(f"joint_pool_N_per_week median={quantile(sorted(pool_ns),0.5):.0f} min={min(pool_ns)} max={max(pool_ns)}")
wn, cn = sum(win_cells.values()), sum(ctl_cells.values())
assert wn == seats_joint and cn == funnel_tot["joint_pool_N"]
print(f"winner_n={wn} control_stockweeks={cn}")
print(f"winner_median amt_pct={quantile(sorted(win_amt),0.5):.2f} pos60={quantile(sorted(win_pos),0.5):.4f}")
print(f"control_median amt_pct={quantile(sorted(ctl_amt),0.5):.2f} pos60={quantile(sorted(ctl_pos),0.5):.4f}")
print("joint_table rows=amt_bin cols=pos_bin winner_cnt winner_share control_cnt control_share diff_pp ratio")
max_cell = None
for ai in range(3):
    for pi in range(4):
        w, c = win_cells[(ai,pi)], ctl_cells[(ai,pi)]; ws, cs = w/wn, c/cn
        print(f"cell {AMT_BINS[ai][2]} x {POS_BINS[pi][2]}: win={w} win_share={ws:.4f} ctl={c} ctl_share={cs:.4f} diff_pp={100*(ws-cs):+.2f} ratio={ws/cs if cs else float('nan'):.3f}")
        if max_cell is None or ws > max_cell[2]: max_cell = (ai, pi, ws, cs, w)
ai, pi, ws, cs, w = max_cell
print(f"max_winner_cell {AMT_BINS[ai][2]} x {POS_BINS[pi][2]}: win={w} win_share={ws:.4f} ctl_share={cs:.4f} diff_pp={100*(ws-cs):+.2f} ratio={ws/cs:.3f}")
print("marginals winner_share vs control_share")
for ai in range(3):
    w = sum(win_cells[(ai,p)] for p in range(4)); c = sum(ctl_cells[(ai,p)] for p in range(4))
    print(f"amt_marginal {AMT_BINS[ai][2]}: win_share={w/wn:.4f} ctl_share={c/cn:.4f}")
for pi in range(4):
    w = sum(win_cells[(a,pi)] for a in range(3)); c = sum(ctl_cells[(a,pi)] for a in range(3))
    print(f"pos_marginal {POS_BINS[pi][2]}: win_share={w/wn:.4f} ctl_share={c/cn:.4f}")
for y in sorted(by_year):
    wc, cc, wyn, cyn = by_year[y]
    print(f"by_year {y} win_n={wyn} ctl_n={cyn} maxcell({AMT_BINS[ai][2]}x{POS_BINS[pi][2]}) win_share={wc[(ai,pi)]/wyn:.4f} ctl_share={cc[(ai,pi)]/cyn:.4f}")
print("bins_prespecified amt_tertiles=[<33.3333,33.3333-66.6667,>=66.6667] pos60=[<0.3,0.3-0.5,0.5-0.7,>=0.7] cells=12")
print("assertions=all_pass")
print("formal_pass=0 descriptive_only=1 return_tested=0 buy_signal=0")
