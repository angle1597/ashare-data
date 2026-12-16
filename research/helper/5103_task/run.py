#!/usr/bin/env python3
"""5103 audit: right tail of 5093 rank-1 industry 机械设备
(2025, 26 trades), per-trade decomposition (continuation of 5098).

Method/data reused verbatim from 5088_task/run.py (itself 5073/5004 SW L1
static map + 5062 seed0 ledger copy): peer benchmark = EW gross close-to-close
return of all OTHER mapped panel stocks in same SW L1 industry over identical
entry->exit window; excess_net = net_r_05 - peer_EW (peer bears no cost).
Per-trade excess recomputed by identical logic, reconciled vs 5088 output.txt
(ALL 864/+1.6849, 2025 177/+2.5032, ex-2025 687/-0.8183).
New here: per-trade table for all 26 机械设备 trades, drop-top1 / drop-top3 /
drop-top5 / drop-right-tail (ex_net>0), share of 2025 excess sum and 2025
remainder after each removal. Audit only, NO filter (ex-post).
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

# ---- 5103: 机械设备 26 trades right-tail audit (5093 rank1, cont. 5098) ----
# Definitions (ex-post, audit only): topK = K largest ex_net trades;
# right tail = all ex_net>0 trades. No filter proposed. formal_pass=0.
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

items = sorted([t for t in y2025 if t["ind"] == TARGET], key=lambda t: -t["ex_net"])
ind_sum = sum(t["ex_net"] for t in items)
pos = [t for t in items if t["ex_net"] > 0]
neg = [t for t in items if t["ex_net"] <= 0]
pos_sum = sum(t["ex_net"] for t in pos); neg_sum = sum(t["ex_net"] for t in neg)
print(f"== 5103 IND {TARGET} 2025 n={len(items)} (5093/5098 reconcile: "
      f"机械设备 n=26 ex_net_sum=1.0849) ==")
stats_line(f"IND_{TARGET}_ALL", items)
print(f"IND_{TARGET}_SPLIT pos_n={len(pos)} pos_sum={pos_sum:.4f} "
      f"neg_or_zero_n={len(neg)} neg_or_zero_sum={neg_sum:.4f} "
      f"check_pos_plus_neg={pos_sum+neg_sum:.4f} vs_ind_sum={ind_sum:.4f} "
      f"n_share_of_2025={len(items)/len(y2025):.4f}")
en_all = np.array([t["ex_net"] for t in items])
for q in (0, 10, 25, 50, 75, 90, 100):
    print(f"IND_{TARGET}_QUANTILE q={q} ex_net_pct={np.percentile(en_all, q)*100:.3f}")
# repeated codes / entry months
from collections import Counter
cc = Counter(t["code"] for t in items)
print(f"IND_{TARGET}_REPEATED codes_with_ge2={sum(1 for v in cc.values() if v>=2)} "
      f"max_trades_per_code={max(cc.values())} detail="
      + ",".join(f"{c}:{n}" for c, n in sorted(cc.items()) if n >= 2))
mc = Counter(t["entry"][:7] for t in items)
print(f"IND_{TARGET}_ENTRY_MONTHS " + ",".join(f"{m}:{mc[m]}" for m in sorted(mc)))
cum = 0.0
for rank, t in enumerate(items, 1):
    cum += t["ex_net"]
    print(f"TRADE ind={TARGET} rank_by_ex_net={rank} code={t['code']} "
          f"entry={t['entry']} exit={t['exit']} gross_pct={t['gross']*100:.3f} "
          f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f} "
          f"peer_n={t['peer_n']} ex_net_pct={t['ex_net']*100:.3f} "
          f"ex_net={t['ex_net']:.4f} share_of_ind_sum={t['ex_net']/ind_sum:.4f} "
          f"share_of_pos_sum={t['ex_net']/pos_sum:.4f} "
          f"share_of_2025_sum={t['ex_net']/tot25:.4f} "
          f"cum_ex_net={cum:.4f} cum_share_of_ind_sum={cum/ind_sum:.4f}")
for k in (1, 3, 5):
    topk = items[:k]; topk_sum = sum(t["ex_net"] for t in topk)
    print(f"IND_{TARGET}_TOP{k} codes={','.join(t['code'] for t in topk)} "
          f"ex_net_sum={topk_sum:.4f} share_of_ind_sum={topk_sum/ind_sum:.4f} "
          f"share_of_pos_sum={topk_sum/pos_sum:.4f} "
          f"share_of_2025_sum={topk_sum/tot25:.4f}")
    stats_line(f"IND_{TARGET}_EX_TOP{k}", items[k:])
    stats_line(f"Y2025_EX_{TARGET}_TOP{k}", [t for t in y2025 if t not in topk])
stats_line(f"IND_{TARGET}_POS_ONLY", pos)
stats_line(f"IND_{TARGET}_EX_RIGHT_TAIL_POS", neg)
stats_line(f"Y2025_EX_{TARGET}_RIGHT_TAIL_POS",
           [t for t in y2025 if not (t["ind"] == TARGET and t["ex_net"] > 0)])
stats_line(f"Y2025_EX_{TARGET}_ALL", [t for t in y2025 if t["ind"] != TARGET])
# context: 5098 two industries removed as well (reconcile 167/+1.5270)
stats_line("Y2025_EX_MECH_PLUS_5098_TWO",
           [t for t in y2025 if t["ind"] not in (TARGET, "公用事业", "计算机")])
print("formal_pass=0 (5103 right-tail audit of 5093 rank-1 机械设备 26 trades, "
      "seed0 ledger; static SW not strict PIT; peer ST filter unverified; "
      "ex-post industry/trade ranking, audit only, no filter proposed, "
      "no five-line claim)")
