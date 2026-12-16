#!/usr/bin/env python3
"""5113 audit: single-trade concentration within 5108 ex-top1 机械设备
25 trades (new top1/top3/top5 shares + residuals, continuation of 5108).

Method/data front section reused verbatim from 5103 run.py (itself 5088/
5073/5004 SW L1 static map + 5062 seed0 ledger copy): peer benchmark = EW
gross close-to-close return of all OTHER mapped panel stocks in same SW L1
industry over identical entry->exit window; excess_net = net_r_05 - peer_EW
(peer bears no cost). Assertions reconcile 5103: 26/+1.0849, ex-top1
25/+0.5415, ex-top3 23/+0.3277, top1 sz002871 +0.5434 (50.09%).
New here: re-ranked new top1/top3/top5 within the 25, shares on sum25 and
original sum26 denominators, residuals, pos/neg split.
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


# ---- 5113: single-trade concentration within ex-top1 25 (cont. 5108) ----
# Definitions (ex-post, audit only, NO filter): base = 2025 机械设备 26
# minus original top1 sz002871 => 25 trades, ex_net sum anchor +0.5415.
# New topK = K largest ex_net trades WITHIN those 25 (re-ranked).
# Shares reported on two denominators: sum25 (+0.5415) and original
# sum26 (+1.0849); also share of positive-trades-only sum (neg drag note).
# Residual = 25 minus new topK, recomputed (mean/median/win/weekly t/cost).
items = sorted([t for t in y2025 if t["ind"] == TARGET], key=lambda t: -t["ex_net"])
base25 = items[1:]  # already sorted desc by ex_net
sum26 = sum(t["ex_net"] for t in items)
sum25 = sum(t["ex_net"] for t in base25)
print("== 5113 ASSERT vs 5108/5103: all26 n=26 ex_net_sum=1.0849; "
      "ex_top1 n=25 ex_net_sum=0.5415 ex_net_mean_pct=2.166 weekly_t=2.03 "
      "win=0.6000 median_pct=1.523; removed top1 sz002871 ex_net=0.5434 "
      "share_of_26=0.5009 ==")
assert len(items) == 26 and round(sum26, 4) == 1.0849, sum26
assert len(base25) == 25 and round(sum25, 4) == 0.5415, sum25
assert items[0]["code"] == "sz002871" and round(items[0]["ex_net"], 4) == 0.5434
assert round(items[0]["ex_net"] / sum26, 4) == 0.5009
print(f"ASSERT_OK all26_n={len(items)} all26_sum={sum26:.4f} "
      f"base25_n={len(base25)} base25_sum={sum25:.4f} "
      f"removed_code={items[0]['code']} removed_entry={items[0]['entry']} "
      f"removed_ex_net={items[0]['ex_net']:.4f}")
stats_line(f"IND_{TARGET}_ALL26", items)
stats_line(f"IND_{TARGET}_EX_TOP1_25_BASE", base25)

pos = [t for t in base25 if t["ex_net"] > 0]
neg = [t for t in base25 if t["ex_net"] < 0]
zero = [t for t in base25 if t["ex_net"] == 0]
pos_sum = sum(t["ex_net"] for t in pos); neg_sum = sum(t["ex_net"] for t in neg)
assert abs(pos_sum + neg_sum - sum25) < 1e-12
print(f"SIGN_SPLIT base25 n={len(base25)} pos_n={len(pos)} pos_sum={pos_sum:.4f} "
      f"pos_mean_pct={pos_sum/len(pos)*100:.3f} neg_n={len(neg)} neg_sum={neg_sum:.4f} "
      f"neg_mean_pct={neg_sum/len(neg)*100:.3f} zero_n={len(zero)} "
      f"win_rate={len(pos)/len(base25):.4f} neg_rate={len(neg)/len(base25):.4f} "
      f"check_pos_plus_neg={pos_sum+neg_sum:.4f} "
      f"neg_drag_vs_pos_sum={neg_sum/pos_sum:.4f}")
for rank, t in enumerate(base25, 1):
    cum = sum(x["ex_net"] for x in base25[:rank])
    print(f"TRADE_RANK rank={rank} code={t['code']} entry={t['entry']} "
          f"ex_net={t['ex_net']:.4f} ex_net_pct={t['ex_net']*100:.3f} "
          f"share_of_25={t['ex_net']/sum25:.4f} share_of_26={t['ex_net']/sum26:.4f} "
          f"cum_sum={cum:.4f} cum_share_of_25={cum/sum25:.4f} cum_share_of_26={cum/sum26:.4f}")

for k in (1, 3, 5):
    topk = base25[:k]; topk_sum = sum(t["ex_net"] for t in topk)
    residual = base25[k:]; res_sum = sum(t["ex_net"] for t in residual)
    assert abs(topk_sum + res_sum - sum25) < 1e-12
    rpos = [t for t in residual if t["ex_net"] > 0]
    rneg = [t for t in residual if t["ex_net"] < 0]
    print(f"CONC new_top{k} codes={','.join(t['code']+'@'+t['entry'] for t in topk)} "
          f"each_ex_net={','.join(f'{t['ex_net']:.4f}' for t in topk)} "
          f"top{k}_sum={topk_sum:.4f} share_of_25={topk_sum/sum25:.4f} "
          f"share_of_26={topk_sum/sum26:.4f} share_of_pos_sum={topk_sum/pos_sum:.4f} "
          f"residual_n={len(residual)} residual_sum={res_sum:.4f} "
          f"residual_share_of_25={res_sum/sum25:.4f} "
          f"residual_share_of_26={res_sum/sum26:.4f} "
          f"residual_pos_n={len(rpos)} residual_neg_n={len(rneg)} "
          f"residual_win_rate={len(rpos)/len(residual):.4f} "
          f"residual_pos_sum={sum(t['ex_net'] for t in rpos):.4f} "
          f"residual_neg_sum={sum(t['ex_net'] for t in rneg):.4f}")
    stats_line(f"BASE25_EX_NEW_TOP{k}", residual)

# context: how many top trades to reach half of sum25 / sum26; bottom tail
for frac, denom, name in [(0.5, sum25, "half_of_25"), (0.5, sum26, "half_of_26")]:
    cum, need = 0.0, None
    for rank, t in enumerate(base25, 1):
        cum += t["ex_net"]
        if cum >= frac * denom:
            need = rank; break
    print(f"CONTEXT {name} threshold={frac*denom:.4f} trades_needed={need} "
          f"cum_at_need={cum:.4f}")
bot5 = base25[-5:]; bot5_sum = sum(t["ex_net"] for t in bot5)
print(f"CONTEXT bottom5 codes={','.join(t['code']+'@'+t['entry'] for t in bot5)} "
      f"each_ex_net={','.join(f'{t['ex_net']:.4f}' for t in bot5)} "
      f"bottom5_sum={bot5_sum:.4f} share_of_25={bot5_sum/sum25:.4f}")
print("formal_pass=0 (5113 single-trade concentration audit within ex-top1 "
      "25 trades of 5103/5108 机械设备, seed0 ledger; static SW not strict "
      "PIT; peer ST filter unverified; ex-post re-ranking, audit only, "
      "no filter proposed, no five-line claim)")
