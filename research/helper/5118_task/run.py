#!/usr/bin/env python3
"""5118 audit: yearly/monthly and sign composition of the 20 residual
trades after dropping original top1 + new top5 within 2025 机械设备
(continuation of 5113). Audit only, NO filter (ex-post ranking).
Method/data front section reused verbatim from 5113 run.py (itself 5103/
5088/5073/5004 SW L1 static map + 5062 seed0 ledger copy): peer benchmark
= EW gross close-to-close return of all OTHER mapped panel stocks in same
SW L1 industry over identical entry->exit window; excess_net = net_r_05 -
peer_EW (peer bears no cost). Assertions reconcile 5113: 26/+1.0849,
ex-orig-top1 25/+0.5415, new top5 +0.4562 (84.24% of sum25), residual
20/+0.0853 mean +0.427% median +0.213% win 0.5000 weeks=16 weekly_t=0.28.
New here: residual-20 composition by entry year, entry month (2025-01..12
incl. zero months) and sign; exit-year split shown only as supplement.
formal_pass=0. Weekly t: entry ISO-week means, overlapping holds =>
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


# ---- 5118: residual-20 composition (cont. 5113) ----
# Definitions (ex-post, audit only, NO filter): base25 = 2025 机械设备 26
# minus original top1 sz002871; new top5 = 5 largest ex_net within base25;
# residual20 = base25 minus new top5. Grouping by entry year/month
# (entry_date[:4]/[:7], same as 5108); exit-year only as supplement.
items = sorted([t for t in y2025 if t["ind"] == TARGET], key=lambda t: -t["ex_net"])
base25 = items[1:]
new_top5 = base25[:5]
res20 = base25[5:]
sum26 = sum(t["ex_net"] for t in items)
sum25 = sum(t["ex_net"] for t in base25)
top5_sum = sum(t["ex_net"] for t in new_top5)
res_sum = sum(t["ex_net"] for t in res20)
print("== 5118 ASSERT vs 5113: all26 n=26 ex_net_sum=1.0849; ex_orig_top1 "
      "n=25 ex_net_sum=0.5415; new_top5_sum=0.4562 share_of_25=0.8424; "
      "residual20 n=20 ex_net_sum=0.0853 ex_net_mean_pct=0.427 "
      "median_pct=0.213 win=0.5000 weeks=16 weekly_t=0.28 ==")
assert len(items) == 26 and round(sum26, 4) == 1.0849, sum26
assert len(base25) == 25 and round(sum25, 4) == 0.5415, sum25
assert items[0]["code"] == "sz002871" and round(items[0]["ex_net"], 4) == 0.5434
assert len(new_top5) == 5 and round(top5_sum, 4) == 0.4562, top5_sum
assert round(top5_sum / sum25, 4) == 0.8424
assert len(res20) == 20 and round(res_sum, 4) == 0.0853, res_sum
assert abs(top5_sum + res_sum - sum25) < 1e-12
print(f"ASSERT_OK all26_sum={sum26:.4f} base25_sum={sum25:.4f} "
      f"new_top5_codes={','.join(t['code']+'@'+t['entry'] for t in new_top5)} "
      f"new_top5_sum={top5_sum:.4f} share_of_25={top5_sum/sum25:.4f} "
      f"residual20_n={len(res20)} residual20_sum={res_sum:.4f} "
      f"residual_share_of_25={res_sum/sum25:.4f} "
      f"residual_share_of_26={res_sum/sum26:.4f}")
stats_line(f"IND_{TARGET}_ALL26", items)
stats_line(f"IND_{TARGET}_EX_ORIG_TOP1_25", base25)
stats_line("RESIDUAL20_EX_NEW_TOP5", res20)

def group_audit(label, subset, keyfn, keys=None):
    by = defaultdict(list)
    for t in subset:
        by[keyfn(t)].append(t)
    if keys is None:
        keys = sorted(by)
    total = sum(t["ex_net"] for t in subset)
    pos_total = sum(t["ex_net"] for t in subset if t["ex_net"] > 0)
    rows_out = []
    for k in keys:
        v = by.get(k, [])
        s = sum(t["ex_net"] for t in v)
        pos = [t for t in v if t["ex_net"] > 0]
        neg = [t for t in v if t["ex_net"] < 0]
        zero = [t for t in v if t["ex_net"] == 0]
        wk_n, wk_t, _ = weekly_t(v, "ex_net") if v else (0, float("nan"), float("nan"))
        mean_pct = s / len(v) * 100 if v else float("nan")
        med_pct = float(np.median([t["ex_net"] for t in v])) * 100 if v else float("nan")
        print(f"{label} key={k} n={len(v)} uniq_codes={len(set(t['code'] for t in v))} "
              f"pos_n={len(pos)} neg_n={len(neg)} zero_n={len(zero)} "
              f"pos_sum={sum(t['ex_net'] for t in pos):.4f} "
              f"neg_sum={sum(t['ex_net'] for t in neg):.4f} "
              f"ex_net_sum={s:.4f} ex_net_mean_pct={mean_pct:.3f} "
              f"ex_net_median_pct={med_pct:.3f} "
              f"share_of_residual20_sum={s/total:.4f} "
              f"share_of_residual20_pos_sum={s/pos_total:.4f} "
              f"weeks={wk_n} weekly_t_ex_net={wk_t:.2f} "
              f"codes={','.join(t['code']+'@'+t['entry'] for t in sorted(v, key=lambda x: x['entry']))}")
        rows_out.append(dict(key=k, n=len(v), ex_sum=s, pos_n=len(pos), neg_n=len(neg)))
    chk = sum(r["ex_sum"] for r in rows_out)
    assert abs(chk - total) < 1e-12, (label, chk, total)
    nonempty = [r for r in rows_out if r["n"] > 0]
    pos_g = [r for r in nonempty if r["ex_sum"] > 0]
    neg_g = [r for r in nonempty if r["ex_sum"] < 0]
    ranked = sorted(nonempty, key=lambda r: -r["ex_sum"])
    print(f"{label}_SUMMARY n={len(subset)} ex_net_sum={total:.4f} "
          f"groups_nonempty={len(nonempty)} groups_total={len(rows_out)} "
          f"pos_groups={len(pos_g)} pos_group_sum={sum(r['ex_sum'] for r in pos_g):.4f} "
          f"neg_groups={len(neg_g)} neg_group_sum={sum(r['ex_sum'] for r in neg_g):.4f} "
          f"top_group={ranked[0]['key']} top_group_n={ranked[0]['n']} "
          f"top_group_sum={ranked[0]['ex_sum']:.4f} "
          f"top_group_share_of_residual20_sum={ranked[0]['ex_sum']/total:.4f} "
          f"bottom_group={ranked[-1]['key']} bottom_group_n={ranked[-1]['n']} "
          f"bottom_group_sum={ranked[-1]['ex_sum']:.4f} "
          f"check_group_sum={chk:.4f}")
    return rows_out

# yearly (entry year; supplement: exit year)
group_audit("RES20_BY_ENTRY_YEAR", res20, lambda t: t["entry"][:4])
group_audit("RES20_BY_EXIT_YEAR_SUPPLEMENT", res20, lambda t: t["exit"][:4])
# monthly: full 2025 calendar incl. zero months
group_audit("RES20_BY_ENTRY_MONTH", res20, lambda t: t["entry"][:7],
            keys=[f"2025-{m:02d}" for m in range(1, 13)])
# half-year context within 2025
group_audit("RES20_BY_ENTRY_HALF", res20,
            lambda t: "2025H1" if int(t["entry"][5:7]) <= 6 else "2025H2",
            keys=["2025H1", "2025H2"])

# sign composition
pos = sorted([t for t in res20 if t["ex_net"] > 0], key=lambda t: -t["ex_net"])
neg = sorted([t for t in res20 if t["ex_net"] < 0], key=lambda t: t["ex_net"])
zero = [t for t in res20 if t["ex_net"] == 0]
pos_sum = sum(t["ex_net"] for t in pos); neg_sum = sum(t["ex_net"] for t in neg)
assert abs(pos_sum + neg_sum - res_sum) < 1e-12
for name, v in [("POS", pos), ("NEG", neg), ("ZERO", zero)]:
    if v:
        arr = np.array([t["ex_net"] for t in v]); s = float(arr.sum())
        print(f"SIGN_{name} n={len(v)} share_n={len(v)/len(res20):.4f} "
              f"ex_net_sum={s:.4f} ex_net_mean_pct={arr.mean()*100:.3f} "
              f"ex_net_median_pct={np.median(arr)*100:.3f} "
              f"max_ex_net={arr.max():.4f} min_ex_net={arr.min():.4f} "
              f"share_of_residual20_sum={s/res_sum:.4f} "
              f"share_of_25={s/sum25:.4f} share_of_26={s/sum26:.4f} "
              f"uniq_codes={len(set(t['code'] for t in v))} "
              f"entry_range={min(t['entry'] for t in v)}..{max(t['entry'] for t in v)}")
    else:
        print(f"SIGN_{name} n=0 share_n=0.0000 ex_net_sum=0.0000")
print(f"SIGN_SUMMARY residual20_n={len(res20)} pos_n={len(pos)} neg_n={len(neg)} "
      f"zero_n={len(zero)} win_rate={len(pos)/len(res20):.4f} "
      f"pos_sum={pos_sum:.4f} neg_sum={neg_sum:.4f} "
      f"neg_drag_vs_pos_sum={neg_sum/pos_sum:.4f} "
      f"pos_to_abs_neg_ratio={pos_sum/abs(neg_sum):.4f} "
      f"check_pos_plus_neg={pos_sum+neg_sum:.4f}")
for rank, t in enumerate(sorted(res20, key=lambda x: -x["ex_net"]), 1):
    print(f"RES20_TRADE rank_in_res20={rank} code={t['code']} entry={t['entry']} "
          f"exit={t['exit']} entry_month={t['entry'][:7]} "
          f"sign={'pos' if t['ex_net']>0 else ('neg' if t['ex_net']<0 else 'zero')} "
          f"ex_net={t['ex_net']:.4f} ex_net_pct={t['ex_net']*100:.3f} "
          f"share_of_residual20_sum={t['ex_net']/res_sum:.4f} "
          f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f}")
# tail context inside residual (descriptive, no new filter)
for k in (1, 3, 5):
    tp = pos[:k]; bt = neg[:k]
    print(f"TAIL_CONTEXT k={k} residual_pos_top{k}_sum={sum(t['ex_net'] for t in tp):.4f} "
          f"share_of_pos_sum={sum(t['ex_net'] for t in tp)/pos_sum:.4f} "
          f"codes={','.join(t['code']+'@'+t['entry'] for t in tp)} "
          f"residual_neg_bottom{k}_sum={sum(t['ex_net'] for t in bt):.4f} "
          f"share_of_neg_sum={sum(t['ex_net'] for t in bt)/neg_sum:.4f} "
          f"codes={','.join(t['code']+'@'+t['entry'] for t in bt)}")
may_dec = [t for t in res20 if t["entry"][:7] in ("2025-05", "2025-12")]
md_sum = sum(t["ex_net"] for t in may_dec)
print(f"MONTH_CONTEXT may_plus_dec n={len(may_dec)} ex_net_sum={md_sum:.4f} "
      f"share_of_residual20_sum={md_sum/res_sum:.4f} "
      f"other_months_n={len(res20)-len(may_dec)} "
      f"other_months_sum={res_sum-md_sum:.4f}")
print("formal_pass=0 (5118 residual-20 yearly/monthly/sign composition "
      "audit after dropping original top1 + new top5, seed0 ledger; static "
      "SW not strict PIT; peer ST filter unverified; ex-post ranking, "
      "audit only, no filter proposed, no five-line claim)")
