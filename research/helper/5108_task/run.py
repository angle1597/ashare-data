#!/usr/bin/env python3
"""5108 audit: monthly composition of 5103 机械设备 after dropping top1
(25 trades) and top3 (23 trades), month concentration (continuation of 5103).

Method/data front section reused verbatim from 5103 run.py (itself 5088/
5073/5004 SW L1 static map + 5062 seed0 ledger copy): peer benchmark = EW
gross close-to-close return of all OTHER mapped panel stocks in same SW L1
industry over identical entry->exit window; excess_net = net_r_05 - peer_EW
(peer bears no cost). Assertions reconcile 5103: 26/+1.0849, ex-top1
25/+0.5415, ex-top3 23/+0.3277, top1 sz002871 +0.5434 (50.09%).
New here: entry-month composition (n/sum/mean/share) of the ex-top1 and
ex-top3 subsets, top-month shares and residuals after dropping top month(s).
Audit only, NO filter (ex-post).
formal_pass=0.
Weekly t: entry ISO-week means, single-sample t; overlapping holds =>
descriptive only. Static SW map NOT strict PIT (VARYDATE unverified);
panel has no isST field, peer ST filtering unverified/not applied."""
import csv, datetime as dt, glob, json, os
from collections import defaultdict
import numpy as np

WS = os.path.expanduser("~/workspace")
LEDGER = f"{WS}/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"

def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]

sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
    "F004V": r.get("F004V", "")} for c, v in sorted(_cache.items())
    for r in v.get("sw_rows") or []]))
sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local:
    sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
by_code = defaultdict(list); seen = set()
for label, rows_ in sources:
    codes = set(r["code"] for r in rows_)
    seen |= codes
    for r in rows_:
        if r["F004V"]:
            by_code[r["code"]].append(r)
static = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
          for c, rs in by_code.items()}
print(f"SW_FUNNEL sources={len(sources)} local_csv={len(_local)} union_codes={len(seen)} "
      f"codes_with_F004V={len(by_code)} industries={len(set(static.values()))} "
      f"codes_multi_F004V={sum(1 for rs in by_code.values() if len(set(r['F004V'] for r in rs))>1)}")

d = np.load(f"{WS}/18w-work/data/cache_full5_v2.npz")
days = [str(x)[:10] for x in d["days"]]; syms = [str(x) for x in d["syms"]]; C = d["C"]
di = {x: i for i, x in enumerate(days)}; si = {x: i for i, x in enumerate(syms)}
print(f"PANEL days={days[0]}..{days[-1]} n_days={len(days)} n_syms={len(syms)}")
ind_of_sym = {s: static.get(s[-6:]) for s in syms}
peers_by_ind = defaultdict(list)
for s in syms:
    if ind_of_sym[s]:
        peers_by_ind[ind_of_sym[s]].append(si[s])
print(f"PANEL mapped_syms={sum(1 for s in syms if ind_of_sym[s])} "
      f"unmapped_syms={sum(1 for s in syms if not ind_of_sym[s])} "
      f"industries_in_panel={len(peers_by_ind)}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)} "
      f"entry={min(r['entry_date'] for r in closed)}..{max(r['entry_date'] for r in closed)} "
      f"uniq_codes={len(set(r['code'] for r in closed))}")

trades = []
max_gross_err = 0.0
for r in closed:
    code6 = r["code"][-6:]; ind = static.get(code6)
    en, ex = di[r["entry_date"]], di[r["exit_date"]]; j = si[r["code"]]
    calc = C[ex, j] / C[en, j] - 1
    max_gross_err = max(max_gross_err, abs(calc - float(r["gross_r"])))
    t = dict(code=r["code"], entry=r["entry_date"], exit=r["exit_date"], ind=ind,
             gross=float(r["gross_r"]), net=float(r["net_r_05"]))
    if ind:
        idx = np.array([k for k in peers_by_ind[ind] if k != j])
        a, b = C[en, idx], C[ex, idx]
        ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
        t["peer_n"] = int(ok.sum())
        t["peer_ew"] = float(np.mean(b[ok] / a[ok] - 1)) if ok.sum() else np.nan
    trades.append(t)
print(f"VERIFY gross_r_vs_panel_close_ratio max_abs_err={max_gross_err:.3e}")
mapped = [t for t in trades if t["ind"] and np.isfinite(t.get("peer_ew", np.nan))]
unmapped = [t for t in trades if not t["ind"]]
print(f"FUNNEL closed={len(trades)} mapped_with_peer={len(mapped)} "
      f"mapped_rate={len(mapped)/len(trades):.4f} unmapped={len(unmapped)} "
      f"unmapped_uniq={len(set(t['code'] for t in unmapped))} "
      f"industries_present={len(set(t['ind'] for t in mapped))}")
for t in mapped:
    t["ex_gross"] = t["gross"] - t["peer_ew"]
    t["ex_net"] = t["net"] - t["peer_ew"]
    t["year"] = t["entry"][:4]

def weekly_t(items, key):
    wk = defaultdict(list)
    for t in items:
        y, w, _ = dt.date.fromisoformat(t["entry"]).isocalendar()
        wk[(y, w)].append(t[key])
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    if len(m) < 2 or m.std(ddof=1) == 0:
        return len(m), float("nan"), float(m.mean()) if len(m) else float("nan")
    return len(m), float(m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))), float(m.mean())

def summ(label, items):
    if not items:
        print(f"{label} n=0"); return None
    g = np.array([t["gross"] for t in items]); n = np.array([t["net"] for t in items])
    p = np.array([t["peer_ew"] for t in items])
    eg = np.array([t["ex_gross"] for t in items]); en_ = np.array([t["ex_net"] for t in items])
    wk_n, wk_t, wk_m = weekly_t(items, "ex_net")
    _, wk_tg, _ = weekly_t(items, "ex_gross")
    _, wk_tn, _ = weekly_t(items, "net")
    print(f"{label} n={len(items)} gross_mean_pct={g.mean()*100:.3f} net_mean_pct={n.mean()*100:.3f} "
          f"peer_ew_mean_pct={p.mean()*100:.3f} ex_gross_mean_pct={eg.mean()*100:.3f} "
          f"ex_net_mean_pct={en_.mean()*100:.3f} ex_net_median_pct={np.median(en_)*100:.3f} "
          f"ex_net_win={np.mean(en_>0):.4f} ex_net_sum={en_.sum():.4f} "
          f"weeks={wk_n} weekly_t_ex_net={wk_t:.2f} weekly_mean_ex_net_pct={wk_m*100:.3f} "
          f"weekly_t_ex_gross={wk_tg:.2f} weekly_t_net_raw={wk_tn:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"  {label} cost={c} ex_mean_pct={(g-c-p).mean()*100:.3f}")
    return dict(n=len(items), ex_net_sum=float(en_.sum()), ex_net_mean=float(en_.mean()),
                weeks=wk_n, weekly_t=wk_t)

print("== RECONCILE vs 5088 output.txt: ALL_MAPPED n=864 ex_net_mean_pct=0.195 "
      "ex_net_sum=1.6849 weeks=261 weekly_t=0.33; ONLY_2025 n=177 "
      "ex_net_mean_pct=1.414 ex_net_sum=2.5032 weekly_t=1.74; EX_2025 n=687 "
      "ex_net_mean_pct=-0.119 ex_net_sum=-0.8183 weekly_t=-1.04 ==")
res = {}
res["ALL"] = summ("ALL_MAPPED", mapped)
years = sorted(set(t["year"] for t in mapped))
for y in years:
    res[f"YEAR_{y}"] = summ(f"YEAR_{y}", [t for t in mapped if t["year"] == y])
y2025 = [t for t in mapped if t["year"] == "2025"]
res["ONLY2025"] = summ("ONLY_2025", y2025)
res["EX2025"] = summ("EX_2025", [t for t in mapped if t["year"] != "2025"])
print(f"RECONCILE_CHECK all_sum={res['ALL']['ex_net_sum']:.4f} "
      f"y2025_sum={res['ONLY2025']['ex_net_sum']:.4f} "
      f"ex2025_sum={res['EX2025']['ex_net_sum']:.4f} "
      f"sum_parts={res['ONLY2025']['ex_net_sum']+res['EX2025']['ex_net_sum']:.4f}")

# ---- shared stats_line from 5103 (verbatim) ----
TARGET = "机械设备"
tot25 = res["ONLY2025"]["ex_net_sum"]

def stats_line(label, items):
    if not items:
        print(f"{label} n=0 ex_net_sum=0.0000 ex_net_mean_pct=nan")
        return dict(n=0, ex_sum=0.0, ex_mean=float("nan"))
    en_ = np.array([t["ex_net"] for t in items])
    wk_n, wk_t, _ = weekly_t(items, "ex_net")
    print(f"{label} n={len(items)} uniq_codes={len(set(t['code'] for t in items))} "
          f"net_mean_pct={np.mean([t['net'] for t in items])*100:.3f} "
          f"peer_ew_mean_pct={np.mean([t['peer_ew'] for t in items])*100:.3f} "
          f"ex_net_mean_pct={en_.mean()*100:.3f} ex_net_median_pct={np.median(en_)*100:.3f} "
          f"ex_net_win={np.mean(en_>0):.4f} ex_net_sum={en_.sum():.4f} "
          f"share_of_2025_sum={en_.sum()/tot25:.4f} weeks={wk_n} weekly_t_ex_net={wk_t:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"  {label} cost={c} ex_mean_pct="
              f"{np.mean([t['gross']-c-t['peer_ew'] for t in items])*100:.3f}")
    return dict(n=len(items), ex_sum=float(en_.sum()), ex_mean=float(en_.mean()),
                weeks=wk_n, weekly_t=wk_t)

# ---- 5108: monthly composition after dropping top1 / top3 (cont. 5103) ----
# Definitions (ex-post, audit only, NO filter): topK = K largest ex_net trades
# within 2025 机械设备 26; entry month = entry_date[:7]. Month share =
# month ex_net sum / subset ex_net sum. Concentration: months ranked by
# ex_net sum desc; residual = subset minus top month(s). formal_pass=0.
items = sorted([t for t in y2025 if t["ind"] == TARGET], key=lambda t: -t["ex_net"])
ex_top1, ex_top3 = items[1:], items[3:]
sums = {k: sum(t["ex_net"] for t in v) for k, v in
        [("all26", items), ("ex_top1_25", ex_top1), ("ex_top3_23", ex_top3)]}
print("== 5108 ASSERT vs 5103: all26 n=26 ex_net_sum=1.0849; "
      "ex_top1 n=25 ex_net_sum=0.5415 ex_net_mean_pct=2.166 weekly_t=2.03; "
      "ex_top3 n=23 ex_net_sum=0.3277; top1 sz002871 ex_net=0.5434 "
      "share_of_ind_sum=0.5009 ==")
assert len(items) == 26 and round(sums["all26"], 4) == 1.0849, sums
assert len(ex_top1) == 25 and round(sums["ex_top1_25"], 4) == 0.5415, sums
assert len(ex_top3) == 23 and round(sums["ex_top3_23"], 4) == 0.3277, sums
assert items[0]["code"] == "sz002871" and round(items[0]["ex_net"], 4) == 0.5434
assert round(items[0]["ex_net"] / sums["all26"], 4) == 0.5009
print(f"ASSERT_OK all26_n={len(items)} all26_sum={sums['all26']:.4f} "
      f"ex_top1_n={len(ex_top1)} ex_top1_sum={sums['ex_top1_25']:.4f} "
      f"ex_top3_n={len(ex_top3)} ex_top3_sum={sums['ex_top3_23']:.4f} "
      f"top1_code={items[0]['code']} top1_entry={items[0]['entry']} "
      f"top1_ex_net={items[0]['ex_net']:.4f}")
for rank, t in enumerate(items[:3], 1):
    print(f"REMOVED_TOP3 rank={rank} code={t['code']} entry={t['entry']} "
          f"entry_month={t['entry'][:7]} ex_net={t['ex_net']:.4f} "
          f"ex_net_pct={t['ex_net']*100:.3f}")
stats_line(f"IND_{TARGET}_ALL26", items)
stats_line(f"IND_{TARGET}_EX_TOP1_25", ex_top1)
stats_line(f"IND_{TARGET}_EX_TOP3_23", ex_top3)

def monthly_audit(label, subset):
    total = sum(t["ex_net"] for t in subset)
    by_month = defaultdict(list)
    for t in subset:
        by_month[t["entry"][:7]].append(t)
    months = []
    for m in sorted(by_month):
        v = by_month[m]; s = sum(t["ex_net"] for t in v)
        months.append(dict(month=m, n=len(v), ex_sum=s, items=v))
        print(f"MONTH {label} month={m} n={len(v)} "
              f"uniq_codes={len(set(t['code'] for t in v))} "
              f"ex_net_sum={s:.4f} ex_net_mean_pct={s/len(v)*100:.3f} "
              f"ex_net_median_pct={np.median([t['ex_net'] for t in v])*100:.3f} "
              f"pos_n={sum(1 for t in v if t['ex_net']>0)} "
              f"neg_or_zero_n={sum(1 for t in v if t['ex_net']<=0)} "
              f"share_of_subset_sum={s/total:.4f} "
              f"codes={','.join(t['code']+'@'+t['entry'] for t in sorted(v, key=lambda x: x['entry']))}")
    month_total = sum(m["ex_sum"] for m in months)
    assert abs(month_total - total) < 1e-12, (label, month_total, total)
    ranked = sorted(months, key=lambda m: -m["ex_sum"])
    pos_months = [m for m in months if m["ex_sum"] > 0]
    neg_months = [m for m in months if m["ex_sum"] <= 0]
    pos_sum = sum(m["ex_sum"] for m in pos_months)
    neg_sum = sum(m["ex_sum"] for m in neg_months)
    print(f"MONTH_SUMMARY {label} n={len(subset)} ex_net_sum={total:.4f} "
          f"ex_net_mean_pct={total/len(subset)*100:.3f} n_months={len(months)} "
          f"month_range={months[0]['month']}..{months[-1]['month']} "
          f"pos_months={len(pos_months)} pos_month_sum={pos_sum:.4f} "
          f"neg_or_zero_months={len(neg_months)} neg_or_zero_month_sum={neg_sum:.4f} "
          f"check_month_sum={month_total:.4f} "
          f"check_pos_plus_neg={pos_sum+neg_sum:.4f}")
    for k in (1, 2, 3):
        if k > len(ranked):
            break
        top = ranked[:k]; top_sum = sum(m["ex_sum"] for m in top)
        print(f"MONTH_CONC {label} top{k}_months={','.join(m['month'] for m in top)} "
              f"top{k}_n={sum(m['n'] for m in top)} top{k}_ex_net_sum={top_sum:.4f} "
              f"top{k}_share_of_subset_sum={top_sum/total:.4f} "
              f"top{k}_share_of_pos_month_sum={top_sum/pos_sum:.4f}")
        residual = [t for t in subset if t["entry"][:7] not in {m["month"] for m in top}]
        stats_line(f"{label}_EX_TOP{k}_MONTH", residual)
        print(f"MONTH_RESIDUAL {label} ex_top{k}_month n={len(residual)} "
              f"ex_net_sum={sum(t['ex_net'] for t in residual):.4f} "
              f"share_of_subset_sum={sum(t['ex_net'] for t in residual)/total:.4f} "
              f"months_left={len(months)-k}")
    # largest single trade left in subset, for scale vs top month
    tmax = max(subset, key=lambda t: t["ex_net"])
    print(f"MONTH_CONTEXT {label} max_trade_code={tmax['code']} "
          f"max_trade_entry={tmax['entry']} max_trade_ex_net={tmax['ex_net']:.4f} "
          f"max_trade_share_of_subset_sum={tmax['ex_net']/total:.4f} "
          f"top_month={ranked[0]['month']} top_month_n={ranked[0]['n']} "
          f"top_month_ex_net_sum={ranked[0]['ex_sum']:.4f}")
    return months, ranked

monthly_audit("EX_TOP1_25", ex_top1)
monthly_audit("EX_TOP3_23", ex_top3)
print("formal_pass=0 (5108 monthly-composition audit after dropping top1/top3 "
      "of 5103 机械设备 26 trades, seed0 ledger; static SW not strict PIT; "
      "peer ST filter unverified; ex-post trade/month ranking, audit only, "
      "no filter proposed, no five-line claim)")
