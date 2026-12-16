#!/usr/bin/env python3
"""5123 audit: per-trade audit of May+Dec 11 trades inside residual20 (cont. 5118). Audit only, NO filter. Front section reused verbatim from 5118 (SW static map + 5062 seed0 ledger); excess_net = net_r_05 - peer_EW same-industry other stocks same window. Assertions reconcile 5118 residual20 sum +0.0853, May+Dec 11 sum +0.1518 share 1.7792, other 9 sum -0.0665. formal_pass=0."""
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


# ---- 5123: May+Dec 11 per-trade audit inside residual20 (cont. 5118) ----
# Definitions verbatim from 5118: base25 = 2025 机械设备 26 minus orig top1;
# new top5 = 5 largest ex_net in base25; residual20 = base25 minus new top5.
# Object here: residual20 trades with entry month 2025-05 or 2025-12 (11).
# ex-topK reported two ways: (a) within the 11 (or within each month),
# (b) residual20 minus those topK trades. Ex-post ranking, audit only.
items = sorted([t for t in y2025 if t["ind"] == TARGET], key=lambda t: -t["ex_net"])
base25 = items[1:]; new_top5 = base25[:5]; res20 = base25[5:]
sum26 = sum(t["ex_net"] for t in items); sum25 = sum(t["ex_net"] for t in base25)
top5_sum = sum(t["ex_net"] for t in new_top5); res_sum = sum(t["ex_net"] for t in res20)
may = sorted([t for t in res20 if t["entry"][:7] == "2025-05"], key=lambda t: -t["ex_net"])
dec = sorted([t for t in res20 if t["entry"][:7] == "2025-12"], key=lambda t: -t["ex_net"])
both = sorted(may + dec, key=lambda t: -t["ex_net"])
other = [t for t in res20 if t["entry"][:7] not in ("2025-05", "2025-12")]
may_sum = sum(t["ex_net"] for t in may); dec_sum = sum(t["ex_net"] for t in dec)
both_sum = sum(t["ex_net"] for t in both); other_sum = sum(t["ex_net"] for t in other)
print("== 5123 ASSERT vs 5118: residual20 n=20 sum=0.0853 win=0.5000; "
      "2025-05 n=6 sum=0.0807 share=0.9459 pos4/neg2 pos_sum=0.0987 neg_sum=-0.0179; "
      "2025-12 n=5 sum=0.0711 share=0.8333 pos3/neg2 pos_sum=0.1510 neg_sum=-0.0798; "
      "may+dec n=11 sum=0.1518 share=1.7792; other n=9 sum=-0.0665 ==")
assert len(items) == 26 and round(sum26, 4) == 1.0849
assert len(base25) == 25 and round(sum25, 4) == 0.5415
assert len(new_top5) == 5 and round(top5_sum, 4) == 0.4562
assert len(res20) == 20 and round(res_sum, 4) == 0.0853, res_sum
assert len(may) == 6 and round(may_sum, 4) == 0.0807, may_sum
assert len(dec) == 5 and round(dec_sum, 4) == 0.0711, dec_sum
assert len(both) == 11 and round(both_sum, 4) == 0.1518, both_sum
assert round(both_sum / res_sum, 4) == 1.7792, both_sum / res_sum
assert round(may_sum / res_sum, 4) == 0.9459 and round(dec_sum / res_sum, 4) == 0.8333
assert len(other) == 9 and round(other_sum, 4) == -0.0665, other_sum
assert abs(both_sum + other_sum - res_sum) < 1e-12
assert sum(1 for t in res20 if t["ex_net"] > 0) == 10
print(f"ASSERT_OK residual20_sum={res_sum:.4f} may_n={len(may)} may_sum={may_sum:.4f} "
      f"may_share_of_res20={may_sum/res_sum:.4f} dec_n={len(dec)} dec_sum={dec_sum:.4f} "
      f"dec_share_of_res20={dec_sum/res_sum:.4f} both_n={len(both)} both_sum={both_sum:.4f} "
      f"both_share_of_res20={both_sum/res_sum:.4f} other_n={len(other)} other_sum={other_sum:.4f}")
stats_line("RESIDUAL20_EX_NEW_TOP5", res20)

def audit(label, v, denom_label, denom):
    """Print sum/mean/median/win/pos/neg/cost lines for a subset."""
    if not v:
        print(f"{label} n=0"); return
    arr = np.array([t["ex_net"] for t in v]); s = float(arr.sum())
    pos = [t for t in v if t["ex_net"] > 0]; neg = [t for t in v if t["ex_net"] < 0]
    wk_n, wk_t, _ = weekly_t(v, "ex_net")
    print(f"{label} n={len(v)} uniq_codes={len(set(t['code'] for t in v))} "
          f"pos_n={len(pos)} neg_n={len(neg)} win_rate={len(pos)/len(v):.4f} "
          f"pos_sum={sum(t['ex_net'] for t in pos):.4f} neg_sum={sum(t['ex_net'] for t in neg):.4f} "
          f"ex_net_sum={s:.4f} ex_net_mean_pct={arr.mean()*100:.3f} "
          f"ex_net_median_pct={np.median(arr)*100:.3f} "
          f"net_mean_pct={np.mean([t['net'] for t in v])*100:.3f} "
          f"peer_ew_mean_pct={np.mean([t['peer_ew'] for t in v])*100:.3f} "
          f"share_of_{denom_label}={s/denom:.4f} share_of_res20={s/res_sum:.4f} "
          f"weeks={wk_n} weekly_t_ex_net={wk_t:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"  {label} cost={c} ex_mean_pct="
              f"{np.mean([t['gross']-c-t['peer_ew'] for t in v])*100:.3f} "
              f"ex_sum={sum(t['gross']-c-t['peer_ew'] for t in v):.4f}")

audit("MAY_2025_05", may, "both11", both_sum)
audit("DEC_2025_12", dec, "both11", both_sum)
audit("BOTH_MAY_DEC_11", both, "both11", both_sum)
audit("OTHER_MONTHS_9", other, "res20", res_sum)

# per-trade listing: chronological within month, rank within month & within 11
rank_both = {id(t): i + 1 for i, t in enumerate(both)}
for name, v, msum in [("MAY", may, may_sum), ("DEC", dec, dec_sum)]:
    rank_m = {id(t): i + 1 for i, t in enumerate(v)}
    for t in sorted(v, key=lambda x: x["entry"]):
        print(f"TRADE_{name} code={t['code']} entry={t['entry']} exit={t['exit']} "
              f"rank_in_month={rank_m[id(t)]} rank_in_both11={rank_both[id(t)]} "
              f"sign={'pos' if t['ex_net']>0 else 'neg'} "
              f"ex_net={t['ex_net']:.4f} ex_net_pct={t['ex_net']*100:.3f} "
              f"share_of_month_sum={t['ex_net']/msum:.4f} "
              f"share_of_both11_sum={t['ex_net']/both_sum:.4f} "
              f"share_of_res20_sum={t['ex_net']/res_sum:.4f} "
              f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f} "
              f"peer_n={t['peer_n']}")
print("BOTH11_RANKED " + ",".join(
    f"{i+1}:{t['code']}@{t['entry']}({t['entry'][:7]})={t['ex_net']:.4f}"
    for i, t in enumerate(both)))

# ex-topK: within month, within both11, and residual20 minus those trades
for name, v in [("MAY", may), ("DEC", dec), ("BOTH11", both)]:
    vsum = sum(t["ex_net"] for t in v)
    for k in (1, 3):
        topk = v[:k]; rest = v[k:]
        tk = sum(t["ex_net"] for t in topk)
        res_rest = [t for t in res20 if t not in topk]
        print(f"EX_TOPK {name} k={k} topk_codes={','.join(t['code']+'@'+t['entry'] for t in topk)} "
              f"topk_sum={tk:.4f} topk_share_of_{name}_sum={tk/vsum:.4f} "
              f"topk_share_of_res20_sum={tk/res_sum:.4f}")
        audit(f"EX_TOPK_{name}_REST", rest, f"{name}", vsum)
        audit(f"EX_TOPK_{name}_RES20_MINUS_TOPK", res_rest, "res20", res_sum)
# cross-check: both11 ex-top1/top3 + other9 == res20 ex-top1/top3
for k in (1, 3):
    lhs = sum(t["ex_net"] for t in both[k:]) + other_sum
    rhs = res_sum - sum(t["ex_net"] for t in both[:k])
    assert abs(lhs - rhs) < 1e-12
    print(f"CROSSCHECK k={k} both11_rest_plus_other9={lhs:.4f} res20_minus_topk={rhs:.4f}")
print("formal_pass=0 (5123 May+Dec 11 per-trade audit inside residual20, "
      "seed0 ledger; static SW not strict PIT; peer ST filter unverified; "
      "ex-post ranking, audit only, no filter proposed, no five-line claim)")
