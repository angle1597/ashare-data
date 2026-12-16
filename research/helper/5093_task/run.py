#!/usr/bin/env python3
"""5093 audit: industry composition of the 2025 industry-neutralized excess
(+2.5032 sum, 5088 continuation) and what remains after dropping top industry.

Method/data reused verbatim from 5088_task/run.py (itself 5073/5004 SW L1
static map + 5062 seed0 ledger copy): peer benchmark = EW gross close-to-close
return of all OTHER mapped panel stocks in same SW L1 industry over identical
entry->exit window; excess_net = net_r_05 - peer_EW (peer bears no cost).
Per-trade excess recomputed by identical logic, reconciled vs 5088 output.txt
(ALL 864/+1.6849, 2025 177/+2.5032, ex-2025 687/-0.8183).
New here: 2025 (entry year) trades split by SW L1 industry, ranked by
excess_net sum; concentration (top1/2/3/5 share, positive/negative industry
sums, HHI); leave-top-k-industry-out within 2025 (k=1,2,3,5), all
leave-one-industry-out, and all-period variants. Audit only, NO industry
filter proposed (ranking is ex-post). formal_pass=0.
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

# ---- 5093: 2025 split by industry, ranked by excess_net sum desc ----
by_ind = defaultdict(list)
for t in y2025:
    by_ind[t["ind"]].append(t)
tot25 = res["ONLY2025"]["ex_net_sum"]
ind_rows = []
for ind, items in by_ind.items():
    en_ = np.array([t["ex_net"] for t in items])
    wk_n, wk_t, _ = weekly_t(items, "ex_net")
    ind_rows.append(dict(ind=ind, items=items, n=len(items),
                         uniq=len(set(t["code"] for t in items)),
                         net=float(np.mean([t["net"] for t in items])),
                         peer=float(np.mean([t["peer_ew"] for t in items])),
                         ex_mean=float(en_.mean()), ex_med=float(np.median(en_)),
                         win=float(np.mean(en_ > 0)), ex_sum=float(en_.sum()),
                         weeks=wk_n, weekly_t=wk_t))
ind_rows.sort(key=lambda r: -r["ex_sum"])
print(f"== 5093 2025 BY INDUSTRY (entry year 2025, n={len(y2025)}, "
      f"industries_present={len(ind_rows)}, ex_net_sum_total={tot25:.4f}) ==")
cum = 0.0
for rank, r in enumerate(ind_rows, 1):
    cum += r["ex_sum"]
    r["rank"] = rank; r["cum_sum"] = cum
    print(f"IND rank={rank} ind={r['ind']} n={r['n']} n_share={r['n']/len(y2025):.4f} "
          f"uniq_codes={r['uniq']} net_mean_pct={r['net']*100:.3f} "
          f"peer_ew_mean_pct={r['peer']*100:.3f} ex_net_mean_pct={r['ex_mean']*100:.3f} "
          f"ex_net_median_pct={r['ex_med']*100:.3f} ex_net_win={r['win']:.4f} "
          f"ex_net_sum={r['ex_sum']:.4f} share_of_2025_sum={r['ex_sum']/tot25:.4f} "
          f"cum_sum={cum:.4f} cum_share={cum/tot25:.4f} "
          f"weeks={r['weeks']} weekly_t_ex_net={r['weekly_t']:.2f}")
print(f"IND_SUM_CHECK sum_ind_ex_net={sum(r['ex_sum'] for r in ind_rows):.4f} "
      f"vs_2025_total={tot25:.4f} sum_ind_n={sum(r['n'] for r in ind_rows)}")

pos = [r for r in ind_rows if r["ex_sum"] > 0]
neg = [r for r in ind_rows if r["ex_sum"] <= 0]
pos_sum = sum(r["ex_sum"] for r in pos); neg_sum = sum(r["ex_sum"] for r in neg)
abs_tot = sum(abs(r["ex_sum"]) for r in ind_rows)
hhi_abs = sum((abs(r["ex_sum"]) / abs_tot) ** 2 for r in ind_rows)
hhi_pos = sum((r["ex_sum"] / pos_sum) ** 2 for r in pos) if pos_sum else float("nan")
print(f"CONCENTRATION industries={len(ind_rows)} pos_ind={len(pos)} neg_or_zero_ind={len(neg)} "
      f"pos_sum={pos_sum:.4f} neg_sum={neg_sum:.4f} abs_sum={abs_tot:.4f} "
      f"hhi_abs_share={hhi_abs:.4f} hhi_pos_only={hhi_pos:.4f} "
      f"eff_n_pos={1/hhi_pos:.2f}")
for k in (1, 2, 3, 5):
    topk = ind_rows[:k]; s = sum(r["ex_sum"] for r in topk)
    print(f"TOP{k} inds={[r['ind'] for r in topk]} n={sum(r['n'] for r in topk)} "
          f"n_share={sum(r['n'] for r in topk)/len(y2025):.4f} ex_net_sum={s:.4f} "
          f"share_of_2025_sum={s/tot25:.4f} share_of_pos_sum={s/pos_sum:.4f}")
bot = ind_rows[-1]
print(f"BOTTOM1 ind={bot['ind']} n={bot['n']} ex_net_sum={bot['ex_sum']:.4f} "
      f"share_of_2025_sum={bot['ex_sum']/tot25:.4f}")

print("== LEAVE-TOP-K-INDUSTRY-OUT WITHIN 2025 (ex-post ranking, audit only) ==")
for k in (1, 2, 3, 5):
    drop = set(r["ind"] for r in ind_rows[:k])
    summ(f"Y2025_EX_TOP{k}", [t for t in y2025 if t["ind"] not in drop])

print("== LEAVE-ONE-INDUSTRY-OUT WITHIN 2025 (all, by remaining sum asc) ==")
loio = []
for r in ind_rows:
    rest = [t for t in y2025 if t["ind"] != r["ind"]]
    en_ = np.array([t["ex_net"] for t in rest])
    wk_n, wk_t, _ = weekly_t(rest, "ex_net")
    loio.append((float(en_.sum()), r, len(rest), float(en_.mean()), wk_n, wk_t))
for s, r, n_rest, mean_rest, wk_n, wk_t in sorted(loio, key=lambda x: x[0]):
    print(f"LOIO drop_ind={r['ind']} drop_rank={r['rank']} drop_n={r['n']} "
          f"drop_ex_net_sum={r['ex_sum']:.4f} rest_n={n_rest} "
          f"rest_ex_net_mean_pct={mean_rest*100:.3f} rest_ex_net_sum={s:.4f} "
          f"rest_weeks={wk_n} rest_weekly_t={wk_t:.2f} rest_sign_pos={s>0}")
print(f"LOIO_SUMMARY sign_flip_count={sum(1 for s,*_ in loio if s<=0)}/{len(loio)} "
      f"(dropping any single industry leaves 2025 ex_net_sum<=0)")

top1 = ind_rows[0]["ind"]
print("== ALL-PERIOD VARIANTS (audit only) ==")
summ("ALL_EX_2025_TOP1_TRADES",
     [t for t in mapped if not (t["year"] == "2025" and t["ind"] == top1)])
summ("ALL_EX_TOP1_IND_ALL_YEARS", [t for t in mapped if t["ind"] != top1])
summ("TOP1_IND_2025", [t for t in y2025 if t["ind"] == top1])
summ("TOP1_IND_OTHER_YEARS",
     [t for t in mapped if t["ind"] == top1 and t["year"] != "2025"])
summ("TOP1_IND_ALL_YEARS", [t for t in mapped if t["ind"] == top1])
print(f"TOP1 ind={top1} 2025_ex_net_sum={ind_rows[0]['ex_sum']:.4f} "
      f"share_of_2025_sum={ind_rows[0]['ex_sum']/tot25:.4f} "
      f"share_of_all_sum={ind_rows[0]['ex_sum']/res['ALL']['ex_net_sum']:.4f}")
print("formal_pass=0 (2025 industry-composition audit of 5088/5073 "
      "industry-neutralized excess, seed0 ledger; static SW not strict PIT; "
      "peer ST filter unverified; ex-post industry ranking, audit only, "
      "no filter proposed, no five-line claim)")
