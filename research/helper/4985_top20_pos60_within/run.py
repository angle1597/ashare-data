#!/usr/bin/env python3
"""4985: Top20 pos60 within-group near-low mechanism description (cont. 4980).
2024 vs 2026 weekly distribution of P(pos60<0.3|r60<0) and P(pos60<0.3|r60>=0):
is the within-sign-group tightening (4980 pooled 0.6192->0.7341 and 0.0464->0.1273)
weekly-universal or driven by a few weeks? Descriptive only, no threshold scan
(fixed 0.3/sign inherited, pooled anchors only as reference), NOT a buy signal, formal_pass=0.
4980 orig: low-pos pool thickening state description. 4975 orig: Top20 exclusion-share rise factor decomposition (cont. 4970). Reuses 4970 verbatim + per-stock amt_pct/pos60 four-cell counts. Descriptive only, NOT a buy signal.
4970 orig:  Top20 exclusion year-gradient cause description (cont. 4965). Reuses 4965 weekly decomposition verbatim; adds per-year distribution only. Descriptive only, NOT a buy signal.
Weekly decomposition of the SAME pre-specified cell; no new rule, no threshold scan.
Mechanism (one line, hypothesis layer): if winners rarely come from the low-amount x low-pos60
cell relative to the same-week pool, removing that one pre-specified cell should retain most
winner seats while removing a larger share of the pool, i.e. raise winner density in the
retained pool -- an ex-post seat description only; exclusion != buy signal, chasing is falsified.
Pre-specified exclusion cell (fixed before running, bins inherited from 4951, NO threshold scan):
  amt_pct5 < 100/3 (33.3333) AND pos60 < 0.3. Exactly 1 exclusion rule tested.
All definitions identical to 4951 (reused logic): winners = main-board top20 by
gain10=close(E)/close(base)-1, base=E-10td, E=last trading day of ISO week, excl missing
fail-closed / point-in-time isST=1 / close<3 on base/E; amt_pct5 = percentile of mean amount
over 5 trading days ending at base inclusive within same-week pool; pos60 = (close-min)/(max-min)
over 60 closes ending at base inclusive; joint eligibility = in 4929 amount pool (present all
pre5, isST/amount non-missing fail-closed, isST=0 all pre5) AND pos60 computable (present all
60d, close/isST non-missing fail-closed, isST=0 all 60d, max>min). Control = same-week full
joint-eligible pool pooled (stock-weeks, winners included ~20/~3000). No returns computed.
Density = winner seats / control stock-weeks (winners included in control, as in 4951).
"""
import gzip, csv, math, bisect, hashlib
from collections import defaultdict, Counter
from datetime import date

SRC = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
EXPECTED_SHA_PREFIX = "64e1b169"

def fnum(x):
    try:
        v = float(x); return v if math.isfinite(v) else None
    except (TypeError, ValueError): return None

h = hashlib.sha256()
with open(SRC, "rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
sha = h.hexdigest()
print(f"source={SRC}\nsource_sha256={sha}")
assert sha.startswith(EXPECTED_SHA_PREFIX), "source sha mismatch vs 4951 anchor"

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
    cands = []
    for code, b in bd.items():
        e = ed.get(code)
        if e is None: continue
        if b["isST"] is None or e["isST"] is None or b["amount"] is None or b["close"] is None or e["close"] is None or b["close"] <= 0:
            continue
        if b["isST"] == 1 or e["isST"] == 1: continue
        if b["close"] < 3 or e["close"] < 3: continue
        cands.append((code, e["close"] / b["close"] - 1))
    cands.sort(key=lambda x: (-x[1], x[0]))
    return cands[:20]

def joint_pool(end):
    ei = date_idx[end]; base_i = ei - 10
    pre_dates = all_dates[base_i - 4: base_i + 1]; assert len(pre_dates) == 5
    union = set()
    for d in pre_dates: union |= set(rows_by_date[d].keys())
    pf = Counter(union_codes=len(union)); pool = []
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
        pool.append((code, sum(r["amount"] for r in recs) / 5, (closes[-1] - lo) / (hi - lo), closes[-1]/closes[0]-1))
    amounts = sorted(a for _, a, _, _ in pool); out = {}
    for code, amt, pos, r60 in pool:
        less = bisect.bisect_left(amounts, amt); eq = bisect.bisect_right(amounts, amt) - less
        out[code] = (100.0 * (less + 0.5 * eq) / len(amounts), pos)
    r60s=sorted(p[3] for p in pool); poss=sorted(p[2] for p in pool)
    # 4980: per-week pos60/r60 quantiles + r60-sign conditional counts (sign only, no scan)
    neg=[p for p in pool if p[3]<0]; nonneg=[p for p in pool if p[3]>=0]
    wk=dict(r60_median=quantile(r60s,0.5), r60_mean=sum(r60s)/len(r60s),
            r60_share_pos=sum(1 for v in r60s if v>0)/len(r60s),
            pos60_median=quantile(poss,0.5), pos60_lt03_share=sum(1 for v in poss if v<0.3)/len(poss),
            pos_q10=quantile(poss,0.10), pos_q25=quantile(poss,0.25),
            pos_q75=quantile(poss,0.75), pos_q90=quantile(poss,0.90),
            pos_mean=sum(poss)/len(poss),
            r60_q10=quantile(r60s,0.10), r60_q25=quantile(r60s,0.25),
            r60_q75=quantile(r60s,0.75), r60_q90=quantile(r60s,0.90),
            r60_share_neg=len(neg)/len(pool),
            n_r60neg=len(neg), n_r60nonneg=len(nonneg),
            poslow_r60neg=sum(1 for p in neg if p[2]<0.3),
            poslow_r60nonneg=sum(1 for p in nonneg if p[2]<0.3))
    return pf, out, wk, poss, r60s

def is_excluded(amt_pct, pos):
    return amt_pct < 100/3 and pos < 0.3

week_last = {}
for d in all_dates:
    if d > latest_usable: continue
    iso = date.fromisoformat(d).isocalendar(); week_last[(iso[0], iso[1])] = d
cand = [d for d in sorted(week_last.values()) if date_idx[d] >= 19]
used = [d for d in cand if date_idx[d] - 10 >= 59]
print(f"weekly_candidate_weeks_4929={len(cand)} first={cand[0]} last={cand[-1]}")
print(f"excl_pos60_insufficient_history={len(cand)-len(used)} weeks_used={len(used)} first={used[0]} last={used[-1]}")

# agg[scope] = [win_n, win_excl, ctl_n, ctl_excl]
agg = defaultdict(lambda: [0, 0, 0, 0])
seats = seats_joint = 0; funnel_tot = Counter()
pool_ns, retained_ns, excluded_ns = [], [], []
weekly = []  # (end, win_n, win_excl, ctl_n, ctl_excl)
pooled_pos = defaultdict(list); pooled_r60 = defaultdict(list)  # 4980 pooled distributions
for end_w in used:
    top_w = top20_for(end_w); assert len(top_w) == 20
    pf, pool, wkstate, poss_w, r60s_w = joint_pool(end_w); funnel_tot.update(pf)
    pooled_pos[end_w[:4]].extend(poss_w); pooled_pos["ALL"].extend(poss_w)
    pooled_r60[end_w[:4]].extend(r60s_w); pooled_r60["ALL"].extend(r60s_w)
    seats += 20
    wk_excl = sum(1 for pct, pos in pool.values() if is_excluded(pct, pos))
    # 4975: four cells from per-stock amt_pct/pos60 (amt_low=amt_pct<100/3, pos_low=pos60<0.3)
    cA=sum(1 for pct,pos in pool.values() if pct<100/3 and pos<0.3)
    cB=sum(1 for pct,pos in pool.values() if pct<100/3 and pos>=0.3)
    cC=sum(1 for pct,pos in pool.values() if pct>=100/3 and pos<0.3)
    cD=sum(1 for pct,pos in pool.values() if pct>=100/3 and pos>=0.3)
    assert cA==wk_excl and cA+cB+cC+cD==len(pool)
    wkstate=dict(wkstate, cellA=cA, cellB=cB, cellC=cC, cellD=cD)
    pool_ns.append(len(pool)); excluded_ns.append(wk_excl); retained_ns.append(len(pool) - wk_excl)
    for scope in ("ALL", end_w[:4]):
        agg[scope][2] += len(pool); agg[scope][3] += wk_excl
    wk_win_n = wk_win_excl = 0
    for code, _ in top_w:
        if code not in pool: continue
        seats_joint += 1; pct, pos = pool[code]
        wk_win_n += 1
        if is_excluded(pct, pos): wk_win_excl += 1
        for scope in ("ALL", end_w[:4]):
            agg[scope][0] += 1
            if is_excluded(pct, pos): agg[scope][1] += 1
    weekly.append((end_w, wk_win_n, wk_win_excl, len(pool), wk_excl, wkstate))
print(f"seats_total={seats} seats_in_joint={seats_joint} seats_not_in_joint={seats-seats_joint} coverage={seats_joint/seats:.4f}")
print("pool_funnel_pooled_stockweeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["union_codes","excl_not_present_pre5","excl_missing_pre5_failclosed","excl_isST_pre5","amount_pool_N",
       "excl_not_present_60d","excl_missing_60d_failclosed","excl_isST_60d","excl_pos60_flat","joint_pool_N"]))

def report(scope, a):
    wn, we, cn, ce = a
    wr, cr = wn - we, cn - ce
    dens_full, dens_ret, dens_excl = wn / cn, wr / cr, we / ce
    print(f"scope={scope} win_n={wn} win_excluded={we} win_retained={wr} "
          f"win_excl_share={we/wn:.4f} winner_retention={wr/wn:.4f}")
    print(f"scope={scope} ctl_n={cn} ctl_excluded={ce} ctl_retained={cr} "
          f"ctl_excl_share={ce/cn:.4f} control_retention={cr/cn:.4f}")
    print(f"scope={scope} excl_share_diff_pp={100*(we/wn - ce/cn):+.2f} excl_share_ratio={(we/wn)/(ce/cn):.3f} "
          f"retention_gap_pp={100*(wr/wn - cr/cn):+.2f}")
    print(f"scope={scope} density_full={dens_full:.6f} ({100*dens_full:.4f}%) "
          f"density_retained={dens_ret:.6f} ({100*dens_ret:.4f}%) "
          f"density_excluded_cell={dens_excl:.6f} ({100*dens_excl:.4f}%)")
    print(f"scope={scope} density_lift_ratio={dens_ret/dens_full:.4f} "
          f"density_lift_pct={100*(dens_ret/dens_full - 1):+.2f}% density_diff_pp={100*(dens_ret-dens_full):+.4f}")

print("exclusion_rule_prespecified amt_pct5<33.3333 AND pos60<0.3 rules_tested=1 threshold_scan=0")
for scope in ["ALL"] + sorted(s for s in agg if s != "ALL"):
    report(scope, agg[scope])

print(f"funnel_pool_per_week before median={quantile(sorted(pool_ns),0.5):.0f} min={min(pool_ns)} max={max(pool_ns)} mean={sum(pool_ns)/len(pool_ns):.1f}")
print(f"funnel_pool_per_week excluded median={quantile(sorted(excluded_ns),0.5):.0f} min={min(excluded_ns)} max={max(excluded_ns)} mean={sum(excluded_ns)/len(excluded_ns):.1f}")
print(f"funnel_pool_per_week retained median={quantile(sorted(retained_ns),0.5):.0f} min={min(retained_ns)} max={max(retained_ns)} mean={sum(retained_ns)/len(retained_ns):.1f}")
wn, we, cn, ce = agg["ALL"]
print(f"funnel_pooled before={cn} excluded={ce} ({ce/cn:.4f}) retained={cn-ce} ({(cn-ce)/cn:.4f}) weeks={len(used)}")
# cross-check against 4951 published counts (same source sha asserted above)
print(f"crosscheck_4951 win_n={wn} (4951:2740) ctl_n={cn} (4951:424514) win_excl={we} (4951:248) ctl_excl={ce} (4951:68406)")
assert (wn, cn, we, ce) == (2740, 424514, 248, 68406)
assert seats_joint == wn and cn == funnel_tot["joint_pool_N"]
assert sum(agg[y][0] for y in agg if y != "ALL") == wn
assert sum(agg[y][2] for y in agg if y != "ALL") == cn
print("assertions=all_pass")

# ---- 4961 weekly stability (same cell, decomposition only) ----
assert len(weekly) == len(used) == 141
assert sum(w[1] for w in weekly) == wn and sum(w[2] for w in weekly) == we
assert sum(w[3] for w in weekly) == cn and sum(w[4] for w in weekly) == ce
# reconcile 4956 pooled anchors
assert f"{(wn-we)/wn:.4f}" == "0.9095" and f"{(cn-ce)/cn:.4f}" == "0.8389"
assert f"{100*(((wn-we)/(cn-ce))/(wn/cn)-1):+.2f}" == "+8.42"
print(f"reconcile_4956 winner_retention={(wn-we)/wn:.4f} (90.95%) control_retention={(cn-ce)/cn:.4f} (83.89%) density_lift_pct={100*(((wn-we)/(cn-ce))/(wn/cn)-1):+.2f}% weeks={len(weekly)}")

rows=[]
for end_w, wn_w, we_w, cn_w, ce_w, wkstate in weekly:
    assert wn_w>0 and cn_w>ce_w>=0
    wret=(wn_w-we_w)/wn_w; cret=(cn_w-ce_w)/cn_w
    dens_f=wn_w/cn_w; dens_r=(wn_w-we_w)/(cn_w-ce_w)
    lift=dens_r/dens_f-1  # == wret/cret-1
    assert abs(lift-(wret/cret-1))<1e-12
    rows.append(dict(end=end_w, win_n=wn_w, win_excl=we_w, ctl_n=cn_w, ctl_excl=ce_w,
                     wret=wret, cret=cret, gap_pp=100*(wret-cret), lift=lift,
                     dens_f=dens_f, dens_r=dens_r, **wkstate))
print("weekly_rows end win_n win_excl ctl_n ctl_excl winner_retention control_retention gap_pp density_lift_pct")
for r in rows:
    print(f"week {r['end']} {r['win_n']} {r['win_excl']} {r['ctl_n']} {r['ctl_excl']} {r['wret']:.4f} {r['cret']:.4f} {r['gap_pp']:+.2f} {100*r['lift']:+.2f}")

def dist(name, vals, fmt="{:.4f}"):
    sv=sorted(vals); n=len(sv)
    print(f"dist {name} n={n} mean={fmt.format(sum(sv)/n)} median={fmt.format(quantile(sv,0.5))} "
          f"p10={fmt.format(quantile(sv,0.10))} p25={fmt.format(quantile(sv,0.25))} "
          f"p75={fmt.format(quantile(sv,0.75))} p90={fmt.format(quantile(sv,0.90))} "
          f"min={fmt.format(sv[0])} max={fmt.format(sv[-1])}")
    return sv

dist("weekly_winner_retention", [r["wret"] for r in rows])
dist("weekly_control_retention", [r["cret"] for r in rows])
dist("weekly_retention_gap_pp", [r["gap_pp"] for r in rows], "{:+.2f}")
dist("weekly_density_lift_pct", [100*r["lift"] for r in rows], "{:+.2f}")
dist("weekly_win_n_in_joint", [r["win_n"] for r in rows], "{:.2f}")
dist("weekly_win_excl", [r["win_excl"] for r in rows], "{:.2f}")
dist("weekly_ctl_excl_share", [r["ctl_excl"]/r["ctl_n"] for r in rows])

n=len(rows)
def share(name, pred):
    k=sum(1 for r in rows if pred(r)); print(f"share {name} weeks={k}/{n} share={k/n:.4f} ({100*k/n:.2f}%)"); return k
share("density_lift_positive", lambda r: r["lift"]>0)
share("density_lift_zero", lambda r: r["lift"]==0)
share("density_lift_negative", lambda r: r["lift"]<0)
share("winner_retention_eq_1", lambda r: r["wret"]==1.0)
share("winner_retention_ge_0.90", lambda r: r["wret"]>=0.90)
share("winner_retention_lt_0.80", lambda r: r["wret"]<0.80)
share("winner_retention_gt_control", lambda r: r["wret"]>r["cret"])
share("density_lift_ge_8.42pct_pooled", lambda r: 100*r["lift"]>=8.42)
# pooled vs weekly-equal-weight contrast (descriptive identity check, not significance)
print(f"weekly_equal_weight mean_winner_retention={sum(r['wret'] for r in rows)/n:.4f} pooled_winner_retention={(wn-we)/wn:.4f}")
print(f"weekly_equal_weight mean_density_lift_pct={100*sum(r['lift'] for r in rows)/n:+.2f} pooled_density_lift_pct={100*(((wn-we)/(cn-ce))/(wn/cn)-1):+.2f}")
# by year weekly medians (same cell, stability description)
for y in sorted({r["end"][:4] for r in rows}):
    yr=[r for r in rows if r["end"].startswith(y)]
    print(f"year_weekly {y} weeks={len(yr)} median_winner_retention={quantile(sorted(r['wret'] for r in yr),0.5):.4f} "
          f"median_density_lift_pct={100*quantile(sorted(r['lift'] for r in yr),0.5):+.2f} "
          f"lift_positive_weeks={sum(1 for r in yr if r['lift']>0)}/{len(yr)} "
          f"retention_eq_1_weeks={sum(1 for r in yr if r['wret']==1.0)}/{len(yr)}")
# worst/best weeks by lift (audit anchors)
for tag, r in [("min_lift_week", min(rows,key=lambda x:x["lift"])), ("max_lift_week", max(rows,key=lambda x:x["lift"])),
               ("min_winner_retention_week", min(rows,key=lambda x:x["wret"]))]:
    print(f"{tag} end={r['end']} win_n={r['win_n']} win_excl={r['win_excl']} ctl_n={r['ctl_n']} ctl_excl={r['ctl_excl']} "
          f"winner_retention={r['wret']:.4f} control_retention={r['cret']:.4f} density_lift_pct={100*r['lift']:+.2f}")
print("assertions_weekly=all_pass")

# ---- 4965 negative-lift weeks features (descriptive only, no threshold scan) ----
# r60 state prespecified: weekly median stock r60 = close(base)/close(base-59td)-1 over joint pool
# (60 closes ending at base, same window as pos60); state = sign only (neg/pos), zero counted separately.
neg=[r for r in rows if r["lift"]<0]; pos=[r for r in rows if r["lift"]>0]; zero=[r for r in rows if r["lift"]==0]
assert len(neg)==27 and len(pos)==114 and len(zero)==0, (len(neg),len(pos),len(zero))
print(f"groups negative_weeks={len(neg)} positive_weeks={len(pos)} zero_weeks={len(zero)} total={len(rows)}")
for y in sorted({r["end"][:4] for r in rows}):
    yr=[r for r in rows if r["end"].startswith(y)]; yn=[r for r in yr if r["lift"]<0]
    print(f"year_neg {y} weeks={len(yr)} negative={len(yn)} neg_share={len(yn)/len(yr):.4f} ({100*len(yn)/len(yr):.2f}%) "
          f"neg_of_all_neg={len(yn)/len(neg):.4f} positive={len(yr)-len(yn)}")
for tag, grp in [("negative",neg),("positive",pos),("all",rows)]:
    k=sum(1 for r in grp if r["r60_median"]<0); kp=sum(1 for r in grp if r["r60_median"]>0)
    print(f"r60_state {tag} n={len(grp)} r60_median_neg_weeks={k} ({100*k/len(grp):.2f}%) r60_median_pos_weeks={kp} ({100*kp/len(grp):.2f}%) zero={len(grp)-k-kp}")
for state, pred in [("r60_neg",lambda r:r["r60_median"]<0),("r60_pos",lambda r:r["r60_median"]>0)]:
    g=[r for r in rows if pred(r)]; gn=[r for r in g if r["lift"]<0]
    print(f"neg_rate_by_r60 {state} weeks={len(g)} negative_lift={len(gn)} neg_rate={len(gn)/len(g):.4f} ({100*len(gn)/len(g):.2f}%)")
def gdist(tag, key, fmt="{:.4f}", scale=1.0):
    for gname, grp in [("negative",neg),("positive",pos)]:
        vals=sorted(r[key]*scale for r in grp)
        print(f"gdist {tag} {gname} n={len(vals)} mean={fmt.format(sum(vals)/len(vals))} median={fmt.format(quantile(vals,0.5))} "
              f"p25={fmt.format(quantile(vals,0.25))} p75={fmt.format(quantile(vals,0.75))} min={fmt.format(vals[0])} max={fmt.format(vals[-1])}")
gdist("r60_median_pct","r60_median","{:+.2f}",100)
gdist("r60_share_pos","r60_share_pos")
gdist("pos60_median","pos60_median")
gdist("pos60_lt03_share","pos60_lt03_share")
gdist("ctl_n_pool_size","ctl_n","{:.1f}")
gdist("ctl_excl_n","ctl_excl","{:.1f}")
# retained / excl share derived
for gname, grp in [("negative",neg),("positive",pos)]:
    for tag, vals in [("retained_n",sorted(r["ctl_n"]-r["ctl_excl"] for r in grp)),
                      ("ctl_excl_share",sorted(r["ctl_excl"]/r["ctl_n"] for r in grp)),
                      ("win_excl",sorted(r["win_excl"] for r in grp)),
                      ("winner_retention",sorted(r["wret"] for r in grp)),
                      ("control_retention",sorted(r["cret"] for r in grp)),
                      ("density_lift_pct",sorted(100*r["lift"] for r in grp))]:
        fmt="{:+.2f}" if tag=="density_lift_pct" else ("{:.1f}" if tag in("retained_n","win_excl") else "{:.4f}")
        print(f"gdist {tag} {gname} n={len(vals)} mean={fmt.format(sum(vals)/len(vals))} median={fmt.format(quantile(vals,0.5))} "
              f"p25={fmt.format(quantile(vals,0.25))} p75={fmt.format(quantile(vals,0.75))} min={fmt.format(vals[0])} max={fmt.format(vals[-1])}")
print("negative_weeks_list " + " ".join(f"{r['end']}:{100*r['lift']:+.2f}%:r60med{100*r['r60_median']:+.2f}%:ctl{r['ctl_n']}:win_excl{r['win_excl']}/{r['win_n']}:ctl_excl_share{r['ctl_excl']/r['ctl_n']:.4f}" for r in neg))
# clustering: consecutive negative weeks in weekly sequence
runs=[]; cur=0
for r in rows:
    if r["lift"]<0: cur+=1
    elif cur: runs.append(cur); cur=0
if cur: runs.append(cur)
print(f"negative_runs count={len(runs)} lengths={runs} max_run={max(runs) if runs else 0}")
print("assertions_4965=all_pass")
# ---- 4970 year-gradient cause description (cont. 4965, descriptive only) ----
# Per year: weeks, negative-lift weeks/rate, win_excl (4965 def: winner seats in joint pool
# falling in exclusion cell that week) weekly dist + pooled share, winner retention,
# ctl_excl_share (excluded pool share) weekly dist + pooled. No threshold scan, no returns.
assert len(neg)==27
years=sorted({r["end"][:4] for r in rows})
assert years==["2024","2025","2026"], years
def ydist(y, tag, vals, fmt="{:.4f}"):
    sv=sorted(vals)
    print(f"ydist {y} {tag} n={len(sv)} mean={fmt.format(sum(sv)/len(sv))} median={fmt.format(quantile(sv,0.5))} "
          f"p25={fmt.format(quantile(sv,0.25))} p75={fmt.format(quantile(sv,0.75))} min={fmt.format(sv[0])} max={fmt.format(sv[-1])}")
    return dict(mean=sum(sv)/len(sv), median=quantile(sv,0.5), p25=quantile(sv,0.25), p75=quantile(sv,0.75), min=sv[0], max=sv[-1])
ysum={}
for y in years:
    yr=[r for r in rows if r["end"].startswith(y)]
    yn=[r for r in yr if r["lift"]<0]
    wn_y=sum(r["win_n"] for r in yr); we_y=sum(r["win_excl"] for r in yr)
    cn_y=sum(r["ctl_n"] for r in yr); ce_y=sum(r["ctl_excl"] for r in yr)
    # reconcile pooled year agg from 4965 scope lines
    assert (wn_y,we_y,cn_y,ce_y)==tuple(agg[y]), (y,wn_y,we_y,cn_y,ce_y,agg[y])
    pooled_lift=((wn_y-we_y)/(cn_y-ce_y))/(wn_y/cn_y)-1
    print(f"year4970 {y} weeks={len(yr)} negative_weeks={len(yn)} neg_rate={len(yn)/len(yr):.4f} ({100*len(yn)/len(yr):.2f}%) "
          f"positive_weeks={len(yr)-len(yn)} neg_of_all_neg={len(yn)/len(neg):.4f}")
    print(f"year4970 {y} pooled win_n={wn_y} win_excl={we_y} win_excl_share={we_y/wn_y:.4f} winner_retention={(wn_y-we_y)/wn_y:.4f} "
          f"ctl_n={cn_y} ctl_excl={ce_y} ctl_excl_share={ce_y/cn_y:.4f} control_retention={(cn_y-ce_y)/cn_y:.4f} pooled_density_lift_pct={100*pooled_lift:+.2f}")
    d={}
    d["win_excl"]=ydist(y,"win_excl_per_week",[r["win_excl"] for r in yr],"{:.4f}")
    d["win_excl_share_wk"]=ydist(y,"win_excl_share_weekly",[r["win_excl"]/r["win_n"] for r in yr])
    d["wret"]=ydist(y,"winner_retention_weekly",[r["wret"] for r in yr])
    d["ctl_excl_share"]=ydist(y,"ctl_excl_share_weekly",[r["ctl_excl"]/r["ctl_n"] for r in yr])
    d["cret"]=ydist(y,"control_retention_weekly",[r["cret"] for r in yr])
    d["lift_pct"]=ydist(y,"density_lift_pct_weekly",[100*r["lift"] for r in yr],"{:+.2f}")
    d["ctl_n"]=ydist(y,"ctl_n_pool_size",[r["ctl_n"] for r in yr],"{:.1f}")
    d["pos60_lt03"]=ydist(y,"pos60_lt03_share_weekly",[r["pos60_lt03_share"] for r in yr])
    d["pos60_med"]=ydist(y,"pos60_median_weekly",[r["pos60_median"] for r in yr])
    d["r60_med_pct"]=ydist(y,"r60_median_pct_weekly",[100*r["r60_median"] for r in yr],"{:+.2f}")
    ysum[y]=dict(weeks=len(yr),neg=len(yn),neg_rate=len(yn)/len(yr),wn=wn_y,we=we_y,cn=cn_y,ce=ce_y,
                 win_share=we_y/wn_y,ctl_share=ce_y/cn_y,wret_p=(wn_y-we_y)/wn_y,cret_p=(cn_y-ce_y)/cn_y,
                 pooled_lift_pct=100*pooled_lift,dist=d)
# anchors from 4965
assert (ysum["2024"]["weeks"],ysum["2024"]["neg"])==(40,12)
assert (ysum["2025"]["weeks"],ysum["2025"]["neg"])==(53,10)
assert (ysum["2026"]["weeks"],ysum["2026"]["neg"])==(48,5)
assert f"{100*ysum['2024']['neg_rate']:.2f}"=="30.00" and f"{100*ysum['2026']['neg_rate']:.2f}"=="10.42"
a,b=ysum["2024"],ysum["2026"]
print(f"contrast_2026_minus_2024 neg_rate_pp={100*(b['neg_rate']-a['neg_rate']):+.2f} "
      f"neg_weeks_diff={b['neg']-a['neg']} weeks_diff={b['weeks']-a['weeks']}")
print(f"contrast_2026_minus_2024 win_excl_per_week median_diff={b['dist']['win_excl']['median']-a['dist']['win_excl']['median']:+.4f} "
      f"mean_diff={b['dist']['win_excl']['mean']-a['dist']['win_excl']['mean']:+.4f} "
      f"pooled_win_excl_share_diff_pp={100*(b['win_share']-a['win_share']):+.2f} "
      f"weekly_win_excl_share_median_diff_pp={100*(b['dist']['win_excl_share_wk']['median']-a['dist']['win_excl_share_wk']['median']):+.2f} "
      f"weekly_win_excl_share_mean_diff_pp={100*(b['dist']['win_excl_share_wk']['mean']-a['dist']['win_excl_share_wk']['mean']):+.2f}")
print(f"contrast_2026_minus_2024 pooled_winner_retention_diff_pp={100*(b['wret_p']-a['wret_p']):+.2f} "
      f"weekly_winner_retention_median_diff_pp={100*(b['dist']['wret']['median']-a['dist']['wret']['median']):+.2f} "
      f"weekly_winner_retention_mean_diff_pp={100*(b['dist']['wret']['mean']-a['dist']['wret']['mean']):+.2f}")
print(f"contrast_2026_minus_2024 ctl_excl_share pooled_diff_pp={100*(b['ctl_share']-a['ctl_share']):+.2f} "
      f"weekly_median_diff_pp={100*(b['dist']['ctl_excl_share']['median']-a['dist']['ctl_excl_share']['median']):+.2f} "
      f"weekly_mean_diff_pp={100*(b['dist']['ctl_excl_share']['mean']-a['dist']['ctl_excl_share']['mean']):+.2f} "
      f"pooled_control_retention_diff_pp={100*(b['cret_p']-a['cret_p']):+.2f}")
print(f"contrast_2026_minus_2024 pooled_density_lift_pct_diff_pp={b['pooled_lift_pct']-a['pooled_lift_pct']:+.2f} "
      f"weekly_lift_median_diff_pp={b['dist']['lift_pct']['median']-a['dist']['lift_pct']['median']:+.2f} "
      f"weekly_lift_mean_diff_pp={b['dist']['lift_pct']['mean']-a['dist']['lift_pct']['mean']:+.2f}")
print(f"contrast_2026_minus_2024 pos60_lt03_share weekly_median_diff_pp={100*(b['dist']['pos60_lt03']['median']-a['dist']['pos60_lt03']['median']):+.2f} "
      f"weekly_mean_diff_pp={100*(b['dist']['pos60_lt03']['mean']-a['dist']['pos60_lt03']['mean']):+.2f} "
      f"ctl_n_median_diff={b['dist']['ctl_n']['median']-a['dist']['ctl_n']['median']:+.1f} ctl_n_mean_diff={b['dist']['ctl_n']['mean']-a['dist']['ctl_n']['mean']:+.1f}")
# identity decomposition note: pooled lift = wret_p/cret_p-1 each year (check)
for y in years:
    s=ysum[y]; assert abs((s["wret_p"]/s["cret_p"]-1)*100-s["pooled_lift_pct"])<1e-9
print("assertions_4970=all_pass")

# ---- 4975 exclusion-share rise factor decomposition (cont. 4970, descriptive only) ----
# Cells: A=amt_low&pos_low(=excl) B=amt_low&pos_high C=amt_high&pos_low D=amt_high&pos_high
# NOTE amt_pct is within-week percentile => P(amt_low) ~1/3 by construction every week/year.
for r in rows:
    A,B,C,D=r["cellA"],r["cellB"],r["cellC"],r["cellD"]; N=A+B+C+D
    assert N==r["ctl_n"] and A==r["ctl_excl"]
    r.update(p_pos=(A+C)/N, p_amt=(A+B)/N, p_excl=A/N,
             p_amt_given_pos=A/(A+C), p_pos_given_amt=A/(A+B),
             cellA_share=A/N, cellB_share=B/N, cellC_share=C/N, cellD_share=D/N)
    assert abs(r["p_excl"]-r["p_pos"]*r["p_amt_given_pos"])<1e-12
    assert abs(r["p_excl"]-r["p_amt"]*r["p_pos_given_amt"])<1e-12
# anchors 4970
assert len(rows)==141 and cn==424514
assert f"{ysum['2024']['ctl_share']:.4f}"=="0.1397", ysum['2024']['ctl_share']
assert f"{ysum['2026']['ctl_share']:.4f}"=="0.2002", ysum['2026']['ctl_share']
assert f"{100*ysum['2024']['neg_rate']:.2f}"=="30.00" and f"{100*ysum['2026']['neg_rate']:.2f}"=="10.42"
print(f"anchor4970 weeks=141 ctl_total={cn} excl_share_2024={ysum['2024']['ctl_share']:.4f} excl_share_2026={ysum['2026']['ctl_share']:.4f} neg_rate_2024=30.00% neg_rate_2026=10.42%")
print("note_amt_pct=within-week percentile => P(amt_low) approx 1/3 by construction")
pooled={}
for y in years+["ALL"]:
    yr=rows if y=="ALL" else [r for r in rows if r["end"].startswith(y)]
    A=sum(r["cellA"] for r in yr); B=sum(r["cellB"] for r in yr); C=sum(r["cellC"] for r in yr); D=sum(r["cellD"] for r in yr); N=A+B+C+D
    d=dict(weeks=len(yr),N=N,A=A,B=B,C=C,D=D,p_pos=(A+C)/N,p_amt=(A+B)/N,p_excl=A/N,
           p_amt_given_pos=A/(A+C),p_pos_given_amt=A/(A+B),
           A_share=A/N,B_share=B/N,C_share=C/N,D_share=D/N)
    pooled[y]=d
    print(f"pooled4975 {y} weeks={d['weeks']} N={N} A={A} B={B} C={C} D={D}")
    print(f"pooled4975 {y} P_pos_low={d['p_pos']:.4f} P_amt_low={d['p_amt']:.4f} P_excl={d['p_excl']:.4f} "
          f"P_amt_low_given_pos_low={d['p_amt_given_pos']:.4f} P_pos_low_given_amt_low={d['p_pos_given_amt']:.4f}")
    print(f"pooled4975 {y} cells A_amtlow_poslow={d['A_share']:.4f} B_amtlow_poshigh={d['B_share']:.4f} "
          f"C_amthigh_poslow={d['C_share']:.4f} D_amthigh_poshigh={d['D_share']:.4f} sum={d['A_share']+d['B_share']+d['C_share']+d['D_share']:.4f}")
    for tag,key in [("P_pos_low","p_pos"),("P_amt_low","p_amt"),("P_excl","p_excl"),
                    ("P_amt_low_given_pos_low","p_amt_given_pos"),("P_pos_low_given_amt_low","p_pos_given_amt"),
                    ("cellA_share","cellA_share"),("cellB_share","cellB_share"),("cellC_share","cellC_share"),("cellD_share","cellD_share")]:
        vals=sorted(r[key] for r in yr)
        print(f"weekly4975 {y} {tag} median={quantile(vals,0.5):.4f} mean={sum(vals)/len(vals):.4f} "
              f"p25={quantile(vals,0.25):.4f} p75={quantile(vals,0.75):.4f} min={vals[0]:.4f} max={vals[-1]:.4f}")
    # independence benchmark descriptive: P_pos*P_amt vs actual excl (correlation sign)
    print(f"pooled4975 {y} indep_benchmark_Ppos_x_Pamt={d['p_pos']*d['p_amt']:.4f} excl_minus_indep={d['p_excl']-d['p_pos']*d['p_amt']:+.4f} "
          f"cond_minus_marginal_amt={d['p_amt_given_pos']-d['p_amt']:+.4f}")
# decomposition 2024->2026 pooled: excl = P_pos * P_amt|pos
x,z=pooled["2024"],pooled["2026"]
for k in ["p_pos","p_amt","p_excl","p_amt_given_pos","p_pos_given_amt","A_share","B_share","C_share","D_share"]:
    print(f"change2024_2026 {k} 2024={x[k]:.4f} 2026={z[k]:.4f} diff_pp={100*(z[k]-x[k]):+.2f} ratio={z[k]/x[k]:.4f}")
import math as _m
ln_excl=_m.log(z["p_excl"]/x["p_excl"]); ln_pos=_m.log(z["p_pos"]/x["p_pos"]); ln_cond=_m.log(z["p_amt_given_pos"]/x["p_amt_given_pos"])
print(f"log_decomp excl_ratio={z['p_excl']/x['p_excl']:.4f} ln_excl={ln_excl:.4f} ln_Ppos={ln_pos:.4f} ln_Pamt_given_pos={ln_cond:.4f} "
      f"sum_check={ln_pos+ln_cond:.4f} share_Ppos_pct={100*ln_pos/ln_excl:.2f} share_cond_pct={100*ln_cond/ln_excl:.2f}")
# Bennet (symmetric) absolute decomposition, exact
d_excl=z["p_excl"]-x["p_excl"]
contrib_pos=(x["p_amt_given_pos"]+z["p_amt_given_pos"])/2*(z["p_pos"]-x["p_pos"])
contrib_cond=(x["p_pos"]+z["p_pos"])/2*(z["p_amt_given_pos"]-x["p_amt_given_pos"])
print(f"bennet_decomp delta_excl_pp={100*d_excl:+.2f} contrib_Ppos_pp={100*contrib_pos:+.2f} contrib_cond_pp={100*contrib_cond:+.2f} "
      f"sum_pp={100*(contrib_pos+contrib_cond):+.2f} share_Ppos_pct={100*contrib_pos/d_excl:.2f} share_cond_pct={100*contrib_cond/d_excl:.2f}")
# alternative factorisation via amt marginal (constructed ~1/3)
ln_amt=_m.log(z["p_amt"]/x["p_amt"]); ln_posamt=_m.log(z["p_pos_given_amt"]/x["p_pos_given_amt"])
print(f"log_decomp_alt excl=P_amt*P_pos_given_amt ln_Pamt={ln_amt:.4f} ln_Ppos_given_amt={ln_posamt:.4f} "
      f"share_Pamt_pct={100*ln_amt/ln_excl:.2f} share_Ppos_given_amt_pct={100*ln_posamt/ln_excl:.2f}")
# counterfactuals pooled
print(f"counterfactual excl_if_only_Ppos_changed={z['p_pos']*x['p_amt_given_pos']:.4f} excl_if_only_cond_changed={x['p_pos']*z['p_amt_given_pos']:.4f} "
      f"actual_2024={x['p_excl']:.4f} actual_2026={z['p_excl']:.4f}")
# weekly-median factor check (medians need not multiply exactly)
for y in years:
    yr=[r for r in rows if r["end"].startswith(y)]
    med=lambda k: quantile(sorted(r[k] for r in yr),0.5)
    print(f"weekly_median_identity {y} med_Ppos={med('p_pos'):.4f} med_cond={med('p_amt_given_pos'):.4f} product={med('p_pos')*med('p_amt_given_pos'):.4f} med_excl={med('p_excl'):.4f}")
print("assertions_4975=all_pass")

# ---- 4980 low-pos pool thickening state description (cont. 4975, descriptive only) ----
# Question: P(pos60<0.3) pooled 0.3550 (2024) -> 0.5010 (2026): mechanical result of the
# whole pool's 60d position shifting down? Evidence layers, all prespecified, no scan:
#  (1) pooled pos60 quantiles by year (whole distribution shift vs only near 0.3);
#  (2) pooled r60 quantiles/share-neg by year + weekly r60 state (median sign, share_pos);
#  (3) r60-sign composition decomposition: P(pos_low)=s*q_neg+(1-s)*q_nonneg,
#      s=P(r60<0), q=P(pos_low|r60 sign); Bennet split into composition (s moves)
#      vs within-group (q moves). Sign only; quantiles descriptive, not thresholds.
assert f"{pooled['2024']['p_pos']:.4f}"=="0.3550" and f"{pooled['2026']['p_pos']:.4f}"=="0.5010"
print(f"anchor4980 P_pos_low_2024={pooled['2024']['p_pos']:.4f} P_pos_low_2026={pooled['2026']['p_pos']:.4f} weeks=141")
def qline(tag, vals, fmt="{:.4f}"):
    sv=sorted(vals)
    print(f"{tag} n={len(sv)} mean={fmt.format(sum(sv)/len(sv))} q10={fmt.format(quantile(sv,0.10))} "
          f"q25={fmt.format(quantile(sv,0.25))} median={fmt.format(quantile(sv,0.5))} "
          f"q75={fmt.format(quantile(sv,0.75))} q90={fmt.format(quantile(sv,0.90))} "
          f"min={fmt.format(sv[0])} max={fmt.format(sv[-1])}")
    return sv
state={}
for y in years+["ALL"]:
    yr=rows if y=="ALL" else [r for r in rows if r["end"].startswith(y)]
    pos=pooled_pos[y]; r60=pooled_r60[y]
    assert len(pos)==len(r60)==pooled[y]["N"]
    # pooled P(pos<0.3) from raw list must equal 4975 four-cell pooled
    assert abs(sum(1 for v in pos if v<0.3)/len(pos)-pooled[y]["p_pos"])<1e-12
    qline(f"pooled4980 {y} pos60", pos)
    qline(f"pooled4980 {y} r60_pct", [100*v for v in r60], "{:+.2f}")
    n_neg=sum(r["n_r60neg"] for r in yr); n_non=sum(r["n_r60nonneg"] for r in yr)
    pl_neg=sum(r["poslow_r60neg"] for r in yr); pl_non=sum(r["poslow_r60nonneg"] for r in yr)
    assert n_neg+n_non==pooled[y]["N"] and pl_neg+pl_non==pooled[y]["A"]+pooled[y]["C"]
    s=n_neg/(n_neg+n_non); qn=pl_neg/n_neg; qo=pl_non/n_non
    assert abs(s*qn+(1-s)*qo-pooled[y]["p_pos"])<1e-12
    print(f"pooled4980 {y} P_r60_neg={s:.4f} P_r60_pos={sum(1 for v in r60 if v>0)/len(r60):.4f} "
          f"P_pos_low_given_r60neg={qn:.4f} (n={n_neg}) P_pos_low_given_r60nonneg={qo:.4f} (n={n_non}) "
          f"P_pos_low={pooled[y]['p_pos']:.4f}")
    # weekly state: median-of-weekly quantiles + r60 median sign weeks
    for tag,key,fmt,scale in [("weekly_pos_q10","pos_q10","{:.4f}",1),("weekly_pos_q25","pos_q25","{:.4f}",1),
                              ("weekly_pos_median","pos60_median","{:.4f}",1),("weekly_pos_q75","pos_q75","{:.4f}",1),
                              ("weekly_pos_q90","pos_q90","{:.4f}",1),("weekly_pos_mean","pos_mean","{:.4f}",1),
                              ("weekly_r60_q10_pct","r60_q10","{:+.2f}",100),("weekly_r60_q25_pct","r60_q25","{:+.2f}",100),
                              ("weekly_r60_median_pct","r60_median","{:+.2f}",100),("weekly_r60_q75_pct","r60_q75","{:+.2f}",100),
                              ("weekly_r60_q90_pct","r60_q90","{:+.2f}",100),("weekly_r60_mean_pct","r60_mean","{:+.2f}",100),
                              ("weekly_r60_share_pos","r60_share_pos","{:.4f}",1),("weekly_r60_share_neg","r60_share_neg","{:.4f}",1),
                              ("weekly_P_pos_low","p_pos","{:.4f}",1)]:
        vals=sorted(r[key]*scale for r in yr)
        print(f"weekly4980 {y} {tag} median={fmt.format(quantile(vals,0.5))} mean={fmt.format(sum(vals)/len(vals))} "
              f"p25={fmt.format(quantile(vals,0.25))} p75={fmt.format(quantile(vals,0.75))} "
              f"min={fmt.format(vals[0])} max={fmt.format(vals[-1])}")
    k_neg=sum(1 for r in yr if r["r60_median"]<0); k_pos=sum(1 for r in yr if r["r60_median"]>0)
    print(f"weekly4980 {y} r60_median_neg_weeks={k_neg}/{len(yr)} ({100*k_neg/len(yr):.2f}%) "
          f"r60_median_pos_weeks={k_pos}/{len(yr)} ({100*k_pos/len(yr):.2f}%)")
    state[y]=dict(s=s,qn=qn,qo=qo,p=pooled[y]["p_pos"],n_neg=n_neg,n_non=n_non)
# 2024->2026 contrasts + Bennet composition/within decomposition (exact)
x,z=state["2024"],state["2026"]
for tag,key in [("P_pos_low","p"),("P_r60_neg","s"),("P_pos_low_given_r60neg","qn"),("P_pos_low_given_r60nonneg","qo")]:
    print(f"contrast4980 {tag} 2024={x[key]:.4f} 2026={z[key]:.4f} diff_pp={100*(z[key]-x[key]):+.2f}")
dp=z["p"]-x["p"]
# Bennet: dp = ds*(qn+qo avg gap) + s_avg*dqn + (1-s_avg)*dqo  (exact symmetric form)
comp=(z["s"]-x["s"])*(((x["qn"]+z["qn"])/2)-((x["qo"]+z["qo"])/2))
within_neg=((x["s"]+z["s"])/2)*(z["qn"]-x["qn"])
within_non=(1-(x["s"]+z["s"])/2)*(z["qo"]-x["qo"])
assert abs(comp+within_neg+within_non-dp)<1e-12
print(f"bennet4980 delta_P_pos_low_pp={100*dp:+.2f} composition_r60neg_share_pp={100*comp:+.2f} ({100*comp/dp:.2f}%) "
      f"within_r60neg_pp={100*within_neg:+.2f} ({100*within_neg/dp:.2f}%) "
      f"within_r60nonneg_pp={100*within_non:+.2f} ({100*within_non/dp:.2f}%) sum_pp={100*(comp+within_neg+within_non):+.2f}")
print(f"counterfactual4980 P_pos_low_if_only_r60neg_share_changed={z['s']*x['qn']+(1-z['s'])*x['qo']:.4f} "
      f"P_pos_low_if_only_within_changed={x['s']*z['qn']+(1-x['s'])*z['qo']:.4f} actual_2024={x['p']:.4f} actual_2026={z['p']:.4f}")
# weekly co-movement (descriptive; weeks overlap in 60d window, no significance claim)
def pearson(xs,ys):
    n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
    cov=sum((a-mx)*(b-my) for a,b in zip(xs,ys))
    return cov/math.sqrt(sum((a-mx)**2 for a in xs)*sum((b-my)**2 for b in ys))
def ranks(v):
    order=sorted(range(len(v)),key=lambda i:v[i]); rk=[0.0]*len(v); i=0
    while i<len(v):
        j=i
        while j+1<len(v) and v[order[j+1]]==v[order[i]]: j+=1
        for k in range(i,j+1): rk[order[k]]=(i+j)/2+1
        i=j+1
    return rk
for y in years+["ALL"]:
    yr=rows if y=="ALL" else [r for r in rows if r["end"].startswith(y)]
    pp=[r["p_pos"] for r in yr]; rm=[r["r60_median"] for r in yr]; sp=[r["r60_share_pos"] for r in yr]; pm=[r["pos60_median"] for r in yr]
    print(f"weekly_corr4980 {y} weeks={len(yr)} pearson_Pposlow_vs_r60median={pearson(pp,rm):+.4f} "
          f"spearman={pearson(ranks(pp),ranks(rm)):+.4f} pearson_Pposlow_vs_r60sharepos={pearson(pp,sp):+.4f} "
          f"spearman={pearson(ranks(pp),ranks(sp)):+.4f} pearson_posmedian_vs_r60median={pearson(pm,rm):+.4f}")
# pooled quantile shifts 2024->2026 (whole-distribution check)
for tag,src,fmt,scale in [("pos60",pooled_pos,"{:.4f}",1),("r60_pct",pooled_r60,"{:+.2f}",100)]:
    a=sorted(v*scale for v in src["2024"]); b=sorted(v*scale for v in src["2026"])
    for q in (0.10,0.25,0.5,0.75,0.90):
        print(f"qshift4980 {tag} q{int(q*100)} 2024={fmt.format(quantile(a,q))} 2026={fmt.format(quantile(b,q))} "
              f"diff={fmt.format(quantile(b,q)-quantile(a,q))}")
    print(f"qshift4980 {tag} mean 2024={fmt.format(sum(a)/len(a))} 2026={fmt.format(sum(b)/len(b))} diff={fmt.format(sum(b)/len(b)-sum(a)/len(a))}")
print("assertions_4980=all_pass")

# ---- 4985 within-group weekly distribution (cont. 4980, descriptive only) ----
# Per week: qn_w=poslow_r60neg/n_r60neg, qo_w=poslow_r60nonneg/n_r60nonneg (4980 wkstate).
# Question: pooled within-group rises qn 0.6192->0.7341, qo 0.0464->0.1273 (4980):
# weekly-universal (whole weekly distribution/floor lifts) or few-week driven?
# Prespecified descriptives: weekly dist by year, 2026-2024 quantile contrasts,
# share of weeks above fixed pooled anchors (reference only, no scan), split by
# weekly r60_median sign (sign only), denominator sizes. No returns, no new rule.
assert f"{state['2024']['qn']:.4f}"=="0.6192" and f"{state['2026']['qn']:.4f}"=="0.7341"
assert f"{state['2024']['qo']:.4f}"=="0.0464" and f"{state['2026']['qo']:.4f}"=="0.1273"
print(f"anchor4985 qn_pooled 2024={state['2024']['qn']:.4f} 2026={state['2026']['qn']:.4f} "
      f"qo_pooled 2024={state['2024']['qo']:.4f} 2026={state['2026']['qo']:.4f} weeks=141")
for r in rows:
    assert r["n_r60neg"]>0 and r["n_r60nonneg"]>0 and r["n_r60neg"]+r["n_r60nonneg"]==r["ctl_n"]
    r["qn_w"]=r["poslow_r60neg"]/r["n_r60neg"]; r["qo_w"]=r["poslow_r60nonneg"]/r["n_r60nonneg"]
    assert abs(r["r60_share_neg"]*r["qn_w"]+(1-r["r60_share_neg"])*r["qo_w"]-r["p_pos"])<1e-12
def wdist4985(y, tag, vals, fmt="{:.4f}"):
    sv=sorted(vals)
    print(f"weekly4985 {y} {tag} n={len(sv)} mean={fmt.format(sum(sv)/len(sv))} median={fmt.format(quantile(sv,0.5))} "
          f"p10={fmt.format(quantile(sv,0.10))} p25={fmt.format(quantile(sv,0.25))} p75={fmt.format(quantile(sv,0.75))} "
          f"p90={fmt.format(quantile(sv,0.90))} min={fmt.format(sv[0])} max={fmt.format(sv[-1])}")
    return sv
wk4985={}
for y in years+["ALL"]:
    yr=rows if y=="ALL" else [r for r in rows if r["end"].startswith(y)]
    assert abs(sum(r["poslow_r60neg"] for r in yr)/sum(r["n_r60neg"] for r in yr)-state[y]["qn"])<1e-12
    assert abs(sum(r["poslow_r60nonneg"] for r in yr)/sum(r["n_r60nonneg"] for r in yr)-state[y]["qo"])<1e-12
    wk4985[y]=dict(qn=wdist4985(y,"qn_P_poslow_given_r60neg",[r["qn_w"] for r in yr]),
                   qo=wdist4985(y,"qo_P_poslow_given_r60nonneg",[r["qo_w"] for r in yr]),
                   n_neg=wdist4985(y,"n_r60neg_per_week",[r["n_r60neg"] for r in yr],"{:.1f}"),
                   n_non=wdist4985(y,"n_r60nonneg_per_week",[r["n_r60nonneg"] for r in yr],"{:.1f}"))
    print(f"weekly4985 {y} unweighted_mean_qn={sum(r['qn_w'] for r in yr)/len(yr):.4f} pooled_qn={state[y]['qn']:.4f} "
          f"unweighted_mean_qo={sum(r['qo_w'] for r in yr)/len(yr):.4f} pooled_qo={state[y]['qo']:.4f}")
for tag in ("qn","qo"):
    a,b=wk4985["2024"][tag],wk4985["2026"][tag]
    parts=[]
    for q in (0.10,0.25,0.5,0.75,0.90):
        parts.append(f"p{int(q*100)}_diff_pp={100*(quantile(b,q)-quantile(a,q)):+.2f}")
    print(f"contrast4985 {tag} mean_diff_pp={100*(sum(b)/len(b)-sum(a)/len(a)):+.2f} "+" ".join(parts)+
          f" min_diff_pp={100*(b[0]-a[0]):+.2f} max_diff_pp={100*(b[-1]-a[-1]):+.2f} "
          f"iqr_2024={quantile(a,0.75)-quantile(a,0.25):.4f} iqr_2026={quantile(b,0.75)-quantile(b,0.25):.4f}")
for tag,key in (("qn","qn_w"),("qo","qo_w")):
    for y,ref_y in (("2026","2024"),("2024","2026"),("2025","2024")):
        yr=[r for r in rows if r["end"].startswith(y)]; ref=state[ref_y][tag]
        k=sum(1 for r in yr if r[key]>ref)
        print(f"exceed4985 {tag} weeks_{y}_above_pooled_{ref_y}({ref:.4f})={k}/{len(yr)} ({100*k/len(yr):.2f}%)")
    med24=quantile(wk4985["2024"][tag],0.5)
    yr26=[r for r in rows if r["end"].startswith("2026")]
    k=sum(1 for r in yr26 if r[key]>med24)
    print(f"exceed4985 {tag} weeks_2026_above_weekly_median_2024({med24:.4f})={k}/{len(yr26)} ({100*k/len(yr26):.2f}%)")
yr26=[r for r in rows if r["end"].startswith("2026")]; yr24=[r for r in rows if r["end"].startswith("2024")]
for y,yr in (("2024",yr24),("2026",yr26)):
    k=sum(1 for r in yr if r["qn_w"]>state["2024"]["qn"] and r["qo_w"]>state["2024"]["qo"])
    print(f"joint4985 weeks_{y}_both_above_pooled_2024={k}/{len(yr)} ({100*k/len(yr):.2f}%)")
for y in ("2024","2026"):
    yr=[r for r in rows if r["end"].startswith(y)]
    for sname,pred in (("r60med_neg",lambda r:r["r60_median"]<0),("r60med_nonneg",lambda r:r["r60_median"]>=0)):
        g=[r for r in yr if pred(r)]
        if not g: print(f"state4985 {y} {sname} weeks=0"); continue
        print(f"state4985 {y} {sname} weeks={len(g)} qn_weekly_median={quantile(sorted(r['qn_w'] for r in g),0.5):.4f} "
              f"qn_weekly_mean={sum(r['qn_w'] for r in g)/len(g):.4f} qo_weekly_median={quantile(sorted(r['qo_w'] for r in g),0.5):.4f} "
              f"qo_weekly_mean={sum(r['qo_w'] for r in g)/len(g):.4f} "
              f"qn_pooled_in_state={sum(r['poslow_r60neg'] for r in g)/sum(r['n_r60neg'] for r in g):.4f} "
              f"qo_pooled_in_state={sum(r['poslow_r60nonneg'] for r in g)/sum(r['n_r60nonneg'] for r in g):.4f}")
for y in ("2024","2026"):
    yr=[r for r in rows if r["end"].startswith(y)]
    for tag,key in (("qn","qn_w"),("qo","qo_w")):
        lo=min(yr,key=lambda r:r[key]); hi=max(yr,key=lambda r:r[key])
        print(f"extreme4985 {y} {tag} min_week={lo['end']} {key}={lo[key]:.4f} r60med_pct={100*lo['r60_median']:+.2f} "
              f"max_week={hi['end']} {key}={hi[key]:.4f} r60med_pct={100*hi['r60_median']:+.2f}")
print("assertions_4985=all_pass")
print("formal_pass=0 descriptive_only=1 return_tested=0 buy_signal=0 exclusion_only=1 threshold_scan=0 rules_tested=1")
