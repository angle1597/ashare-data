#!/usr/bin/env python3
"""5163 audit: 7-trade LOO critical-cost composition audit (cont. 5158). Object: double-band ex-top3, ex-sh603739, ex-2025-neg2 = 7 trades, S(tc)=0.0416-7tc, tc*=0.5941%, sums @0.25/0.5/1% +0.0241/+0.0066/-0.0284. Front section verbatim from 5158 run.py; assertions reconcile 5158. 5163 section: per-trade LOO (rest6 gross sum, tc*=gross/6, @0.5/@1 net sums, win-count change), pos/neg contribution decomposition (gross/net sums and shares), LOO tc* ranking and which removal pushes tc* below 0.5%/above 1%. Audit only, NO filter. formal_pass=0."""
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


# ---- 5128: residual20 top3 right-tail entry-feature audit (cont. 5123) ----
# Object: top3 = 3 largest ex_net in residual20; rest17 = other 17.
# Entry features: ledger fields first (cap_ent/burst_signal_day/cand_prev_day/
# hold_days/defer_days, semantics as field names, not redefined here), plus
# data-3y daily bars (unadjusted, manifest 2026-12-12): entry close, entry-day
# pct vs prev_close (derived prev close, not official preclose), pre-entry
# returns ending the trading day before entry (retK_pre = C[e-1]/C[e-1-K]-1),
# 60d close relative position ending e-1, entry amount vs prior-20d mean
# amount, entry turnover/isST raw, prior-20d daily-return std ending e-1.
# Descriptive comparison only: NO filter, NO threshold scan. formal_pass=0.
ranked_res = sorted(res20, key=lambda t: -t["ex_net"])
top3, rest17 = ranked_res[:3], ranked_res[3:]
top3_sum = sum(t["ex_net"] for t in top3); rest_sum = sum(t["ex_net"] for t in rest17)
print("== 5128 ASSERT vs 5123: residual20 sum=0.0853; both11 top3 "
      "sz001400@2025-12-04 +0.0583, sz001332@2025-12-26 +0.0511, "
      "sz002633@2025-05-06 +0.0483, top3_sum=0.1577 share_res20=1.8481 "
      "share_both11=1.0387; residual ex-top3 17 sum=-0.0724 win 7/17 ==")
assert [(t["code"], t["entry"]) for t in top3] == [
    ("sz001400", "2025-12-04"), ("sz001332", "2025-12-26"),
    ("sz002633", "2025-05-06")]
assert [(t["code"], t["entry"]) for t in top3] == \
       [(t["code"], t["entry"]) for t in both[:3]]
assert len(rest17) == 17 and round(top3_sum, 4) == 0.1577, top3_sum
assert round(rest_sum, 4) == -0.0724, rest_sum
assert round(top3_sum / res_sum, 4) == 1.8481
assert round(top3_sum / both_sum, 4) == 1.0387
assert sum(1 for t in rest17 if t["ex_net"] > 0) == 7
assert abs(top3_sum + rest_sum - res_sum) < 1e-12
print(f"ASSERT_OK_5128 top3_sum={top3_sum:.4f} rest17_sum={rest_sum:.4f} "
      f"top3_share_res20={top3_sum/res_sum:.4f} top3_share_both11={top3_sum/both_sum:.4f} "
      f"rank3_ex={ranked_res[2]['ex_net']:.4f} rank4={ranked_res[3]['code']}@"
      f"{ranked_res[3]['entry']} rank4_ex={ranked_res[3]['ex_net']:.4f} "
      f"gap_rank3_rank4={ranked_res[2]['ex_net']-ranked_res[3]['ex_net']:.4f}")
audit("TOP3_RIGHT_TAIL", top3, "res20", res_sum)
audit("REST17", rest17, "res20", res_sum)
print("RES20_RANKED " + ",".join(
    f"{i+1}:{t['code']}@{t['entry']}={t['ex_net']:.4f}"
    for i, t in enumerate(ranked_res)))
overlap = sorted(set(t["code"] for t in top3) & set(t["code"] for t in rest17))
print(f"CODE_OVERLAP top3_codes={sorted(set(t['code'] for t in top3))} "
      f"rest17_uniq={len(set(t['code'] for t in rest17))} overlap={overlap} "
      f"top3_months={sorted(t['entry'][:7] for t in top3)} "
      f"rest17_months={sorted(t['entry'][:7] for t in rest17)}")

# ledger entry fields
led = {(r["code"], r["entry_date"]): r for r in csv.DictReader(open(LEDGER))}
for t in ranked_res:
    r = led[(t["code"], t["entry"])]
    t["seq"] = int(r["seq"]); t["hold_days"] = int(r["hold_days"])
    t["defer_days"] = int(r["defer_days"]); t["cap_ent"] = float(r["cap_ent"])
    t["burst"] = int(r["burst_signal_day"]); t["cand_prev"] = int(r["cand_prev_day"])
print(f"LEDGER_FIELDS top3_burst1={sum(t['burst'] for t in top3)}/3 "
      f"rest17_burst1={sum(t['burst'] for t in rest17)}/17 "
      f"top3_defer_gt0={sum(1 for t in top3 if t['defer_days']>0)}/3 "
      f"rest17_defer_gt0={sum(1 for t in rest17 if t['defer_days']>0)}/17 "
      f"hold_days_values={sorted(set(t['hold_days'] for t in ranked_res))}")

# data-3y daily bars for all mapped-pool symbols (5133: full pool, not only residual20)
import gzip
DAILY = f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
want = set(t["code"] for t in mapped)
bars = defaultdict(list)
with gzip.open(DAILY, "rt", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        if r["symbol"] in want:
            bars[r["symbol"]].append(r)
for s in bars:
    bars[s].sort(key=lambda r: r["date"])
print(f"DAILY_FUNNEL file={os.path.basename(DAILY)} symbols_want={len(want)} "
      f"symbols_found={len(bars)} rows_kept={sum(len(v) for v in bars.values())} "
      f"span={min(v[0]['date'] for v in bars.values())}.."
      f"{max(v[-1]['date'] for v in bars.values())}")

def fnum(x):
    return float(x) if x not in ("", None) else float("nan")

missing = []
for t in ranked_res:
    series = bars[t["code"]]
    idx = {r["date"]: i for i, r in enumerate(series)}.get(t["entry"])
    if idx is None or idx < 61:
        missing.append((t["code"], t["entry"], idx)); continue
    closes = [fnum(r["close"]) for r in series]
    amounts = [fnum(r["amount"]) for r in series]
    e = series[idx]; pre = closes[idx - 1]
    t["entry_close"] = closes[idx]
    t["entry_pct"] = (closes[idx] / fnum(e["prev_close"]) - 1) * 100 \
        if fnum(e["prev_close"]) > 0 else float("nan")
    for k in (5, 10, 20, 60):
        t[f"ret{k}_pre_pct"] = (pre / closes[idx - 1 - k] - 1) * 100
    win60 = closes[idx - 60:idx]
    t["pos60_pre"] = (pre - min(win60)) / (max(win60) - min(win60))
    t["dist_high60_pre_pct"] = (pre / max(win60) - 1) * 100
    t["amt_entry_yi"] = amounts[idx] / 1e8
    amt20 = amounts[idx - 20:idx]
    t["amt20_pre_yi"] = float(np.nanmean(amt20)) / 1e8
    t["amt_ratio"] = amounts[idx] / float(np.nanmean(amt20))
    t["amt20_pre_missing"] = int(sum(1 for a in amt20 if not np.isfinite(a)))
    t["turnover_entry"] = fnum(e["turnover"]); t["isST_entry"] = e["isST"]
    rets20 = [closes[i] / closes[i - 1] - 1 for i in range(idx - 20, idx)]
    t["vol20_pre_pct"] = float(np.std(rets20, ddof=1)) * 100
    t["prior_rows"] = idx
print(f"DAILY_MATCH matched={len(ranked_res)-len(missing)}/{len(ranked_res)} "
      f"missing={missing} amt20_pre_missing_total="
      f"{sum(t.get('amt20_pre_missing', 0) for t in ranked_res)} "
      f"isST_entry_values={sorted(set(t.get('isST_entry','?') for t in ranked_res))}")
assert not missing

for i, t in enumerate(ranked_res):
    print(f"FEAT rank={i+1} group={'TOP3' if i<3 else 'REST17'} code={t['code']} "
          f"entry={t['entry']} exit={t['exit']} ex_net={t['ex_net']:.4f} "
          f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f} "
          f"seq={t['seq']} cap_ent={t['cap_ent']:.4f} cand_prev={t['cand_prev']} "
          f"burst={t['burst']} defer={t['defer_days']} "
          f"entry_close={t['entry_close']:.2f} entry_pct={t['entry_pct']:.3f} "
          f"ret5_pre_pct={t['ret5_pre_pct']:.3f} ret10_pre_pct={t['ret10_pre_pct']:.3f} "
          f"ret20_pre_pct={t['ret20_pre_pct']:.3f} ret60_pre_pct={t['ret60_pre_pct']:.3f} "
          f"pos60_pre={t['pos60_pre']:.4f} dist_high60_pre_pct={t['dist_high60_pre_pct']:.3f} "
          f"amt_entry_yi={t['amt_entry_yi']:.4f} amt20_pre_yi={t['amt20_pre_yi']:.4f} "
          f"amt_ratio={t['amt_ratio']:.4f} turnover_entry={t['turnover_entry']:.4f} "
          f"isST_entry={t['isST_entry']} vol20_pre_pct={t['vol20_pre_pct']:.3f}")

FEATURES = ["cap_ent", "cand_prev", "entry_close", "entry_pct", "ret5_pre_pct",
            "ret10_pre_pct", "ret20_pre_pct", "ret60_pre_pct", "pos60_pre",
            "dist_high60_pre_pct", "amt_entry_yi", "amt20_pre_yi", "amt_ratio",
            "turnover_entry", "vol20_pre_pct"]
for f in FEATURES:
    a = np.array([t[f] for t in top3], dtype=float)
    b = np.array([t[f] for t in rest17], dtype=float)
    print(f"FEATURE_CMP {f} top3_values={','.join(f'{x:.4f}' for x in a)} "
          f"top3_mean={a.mean():.4f} top3_median={np.median(a):.4f} "
          f"top3_min={a.min():.4f} top3_max={a.max():.4f} "
          f"rest17_mean={b.mean():.4f} rest17_median={np.median(b):.4f} "
          f"rest17_min={b.min():.4f} rest17_max={b.max():.4f} "
          f"diff_mean_top3_minus_rest17={a.mean()-b.mean():.4f} "
          f"top3_above_rest17_median={int((a > np.median(b)).sum())}/3 "
          f"top3_within_rest17_range={int(((a >= b.min()) & (a <= b.max())).sum())}/3")
# ---- 5133: same-band (ret5_pre / turnover) full-pool对照 audit (cont. 5128) ----
# Bands fixed ex-post from top3 only, before pool returns are grouped:
#   primary  同档 = within top3 [min, max] on the feature
#   secondary 高特征 = >= top3 min on the feature (no upper bound)
# No other cut is tried. Feature pool = mapped trades where data-3y gives
# both ret5_pre (needs entry row + 6 prior closes) and turnover_entry.
top3_keys = {(t["code"], t["entry"]) for t in top3}
r5_vals = sorted(t["ret5_pre_pct"] for t in top3)
to_vals = sorted(t["turnover_entry"] for t in top3)
print("== 5133 ASSERT vs 5128: top3 ret5_pre_pct=6.1718,6.2154,3.9827 "
      "mean=5.4566; turnover_entry=5.2687,3.4525,7.8121 mean=5.5111; "
      "top3_sum=0.1577 rest17_sum=-0.0724 residual20_sum=0.0853; "
      "ALL_MAPPED n=864 ex_net_sum=1.6849 ==")
assert [round(x, 4) for x in r5_vals] == [3.9827, 6.1718, 6.2154], r5_vals
assert [round(x, 4) for x in to_vals] == [3.4525, 5.2687, 7.8121], to_vals
assert round(float(np.mean(r5_vals)), 4) == 5.4566
assert round(float(np.mean(to_vals)), 4) == 5.5111
assert round(top3_sum, 4) == 0.1577 and round(rest_sum, 4) == -0.0724
assert round(res_sum, 4) == 0.0853
assert len(mapped) == 864 and round(res["ALL"]["ex_net_sum"], 4) == 1.6849
R5_LO, R5_HI = r5_vals[0], r5_vals[-1]
TO_LO, TO_HI = to_vals[0], to_vals[-1]
print(f"BAND_FIXED ret5_pre_pct_band=[{R5_LO:.4f},{R5_HI:.4f}] "
      f"turnover_band=[{TO_LO:.4f},{TO_HI:.4f}] "
      f"ret5_top3_mean={np.mean(r5_vals):.4f} turnover_top3_mean={np.mean(to_vals):.4f}")

idx_of = {s: {r["date"]: i for i, r in enumerate(v)} for s, v in bars.items()}
closes_of = {s: [fnum(r["close"]) for r in v] for s, v in bars.items()}
reason = defaultdict(int)
pool = []
for t in mapped:
    s = t["code"]
    if s not in bars:
        reason["symbol_not_in_daily"] += 1; continue
    idx = idx_of[s].get(t["entry"])
    if idx is None:
        reason["entry_date_not_in_series"] += 1; continue
    if idx < 6:
        reason["prior_rows_lt6"] += 1; continue
    cl = closes_of[s]
    if not (np.isfinite(cl[idx - 1]) and np.isfinite(cl[idx - 6]) and cl[idx - 6] > 0):
        reason["close_missing_or_nonpos"] += 1; continue
    turn = fnum(bars[s][idx]["turnover"])
    if not np.isfinite(turn):
        reason["turnover_missing"] += 1; continue
    u = dict(t)
    u["ret5_pre_pct"] = (cl[idx - 1] / cl[idx - 6] - 1) * 100
    u["turnover_entry"] = turn
    u["is_top3"] = (t["code"], t["entry"]) in top3_keys
    u["in_r5_band"] = R5_LO <= u["ret5_pre_pct"] <= R5_HI
    u["in_to_band"] = TO_LO <= turn <= TO_HI
    u["ge_r5_min"] = u["ret5_pre_pct"] >= R5_LO
    u["ge_to_min"] = turn >= TO_LO
    pool.append(u)
print(f"POOL_FUNNEL mapped={len(mapped)} feature_pool={len(pool)} "
      f"excluded={len(mapped)-len(pool)} reasons={dict(sorted(reason.items()))} "
      f"pool_entry_span={min(t['entry'] for t in pool)}..{max(t['entry'] for t in pool)} "
      f"pool_uniq_codes={len(set(t['code'] for t in pool))} "
      f"pool_years={ {y: sum(1 for t in pool if t['year']==y) for y in sorted(set(t['year'] for t in pool))} } "
      f"excluded_years={ {y: sum(1 for t in mapped if t['year']==y)-sum(1 for t in pool if t['year']==y) for y in sorted(set(t['year'] for t in mapped))} }")
# cross-check: pool copy of top3 features must equal 5128 feature values
pool_top3 = [t for t in pool if t["is_top3"]]
assert len(pool_top3) == 3
for t in pool_top3:
    ref = [x for x in top3 if x["code"] == t["code"] and x["entry"] == t["entry"]][0]
    assert abs(t["ret5_pre_pct"] - ref["ret5_pre_pct"]) < 1e-9
    assert abs(t["turnover_entry"] - ref["turnover_entry"]) < 1e-9
    assert t["in_r5_band"] and t["in_to_band"]
print(f"POOL_TOP3_CHECK n={len(pool_top3)} both_in_band=3/3 "
      f"ex_net_sum={sum(t['ex_net'] for t in pool_top3):.4f}")

def dist_line(label, items):
    if not items:
        print(f"{label} n=0"); return None
    ex = np.array([t["ex_net"] for t in items]) * 100
    net = np.array([t["net"] for t in items]) * 100
    peer = np.array([t["peer_ew"] for t in items]) * 100
    r5 = np.array([t["ret5_pre_pct"] for t in items])
    to = np.array([t["turnover_entry"] for t in items])
    wk_n, wk_t, wk_m = weekly_t(items, "ex_net")
    q = lambda a, p: float(np.percentile(a, p))
    print(f"{label} n={len(items)} share_of_pool={len(items)/len(pool):.4f} "
          f"uniq_codes={len(set(t['code'] for t in items))} weeks={wk_n} "
          f"entry={min(t['entry'] for t in items)}..{max(t['entry'] for t in items)} "
          f"ex_net_mean_pct={ex.mean():.3f} ex_net_median_pct={np.median(ex):.3f} "
          f"ex_net_p10_pct={q(ex,10):.3f} ex_net_p25_pct={q(ex,25):.3f} "
          f"ex_net_p75_pct={q(ex,75):.3f} ex_net_p90_pct={q(ex,90):.3f} "
          f"ex_net_min_pct={ex.min():.3f} ex_net_max_pct={ex.max():.3f} "
          f"ex_net_win={np.mean(ex>0):.4f} ex_net_sum={ex.sum()/100:.4f} "
          f"net_mean_pct={net.mean():.3f} net_median_pct={np.median(net):.3f} "
          f"net_p10_pct={q(net,10):.3f} net_p90_pct={q(net,90):.3f} "
          f"net_win={np.mean(net>0):.4f} peer_ew_mean_pct={peer.mean():.3f} "
          f"ret5_mean={r5.mean():.4f} ret5_median={np.median(r5):.4f} "
          f"turnover_mean={to.mean():.4f} turnover_median={np.median(to):.4f} "
          f"weekly_t_ex_net={wk_t:.2f} weekly_mean_ex_net_pct={wk_m*100:.3f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"  {label} cost={c} ex_mean_pct="
              f"{np.mean([t['gross']-c-t['peer_ew'] for t in items])*100:.3f} "
              f"ex_sum={sum(t['gross']-c-t['peer_ew'] for t in items):.4f}")
    return dict(n=len(items), ex_mean=float(ex.mean()), ex_median=float(np.median(ex)),
                ex_sum=float(ex.sum() / 100), win=float(np.mean(ex > 0)),
                weeks=wk_n, weekly_t=wk_t)

def welch(a_items, b_items):
    a = np.array([t["ex_net"] for t in a_items]); b = np.array([t["ex_net"] for t in b_items])
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else float("nan")

GROUPS = [
    ("POOL_ALL", pool),
    ("TOP3_ITSELF", pool_top3),
    ("BAND_RET5_ONLY", [t for t in pool if t["in_r5_band"]]),
    ("BAND_TURNOVER_ONLY", [t for t in pool if t["in_to_band"]]),
    ("BAND_BOTH", [t for t in pool if t["in_r5_band"] and t["in_to_band"]]),
    ("BAND_BOTH_EX_TOP3", [t for t in pool if t["in_r5_band"] and t["in_to_band"]
                           and not t["is_top3"]]),
    ("NOT_BOTH_BAND", [t for t in pool if not (t["in_r5_band"] and t["in_to_band"])]),
    ("BAND_RET5_NOT_TURNOVER", [t for t in pool if t["in_r5_band"] and not t["in_to_band"]]),
    ("BAND_TURNOVER_NOT_RET5", [t for t in pool if t["in_to_band"] and not t["in_r5_band"]]),
    ("BAND_NEITHER", [t for t in pool if not t["in_r5_band"] and not t["in_to_band"]]),
    ("GE_MIN_BOTH", [t for t in pool if t["ge_r5_min"] and t["ge_to_min"]]),
    ("GE_MIN_BOTH_EX_TOP3", [t for t in pool if t["ge_r5_min"] and t["ge_to_min"]
                             and not t["is_top3"]]),
    ("NOT_GE_MIN_BOTH", [t for t in pool if not (t["ge_r5_min"] and t["ge_to_min"])]),
    ("POOL_EX_TOP3", [t for t in pool if not t["is_top3"]]),
]
g = {}
for label, items in GROUPS:
    g[label] = (items, dist_line(label, items))
# 2x2 reconciliation
assert (len(g["BAND_BOTH"][0]) + len(g["BAND_RET5_NOT_TURNOVER"][0])
        + len(g["BAND_TURNOVER_NOT_RET5"][0]) + len(g["BAND_NEITHER"][0]) == len(pool))
assert len(g["BAND_BOTH"][0]) + len(g["NOT_BOTH_BAND"][0]) == len(pool)
assert len(g["GE_MIN_BOTH"][0]) + len(g["NOT_GE_MIN_BOTH"][0]) == len(pool)
print(f"DIFF BAND_BOTH_minus_NOT_BOTH_BAND ex_mean_diff_pct="
      f"{g['BAND_BOTH'][1]['ex_mean']-g['NOT_BOTH_BAND'][1]['ex_mean']:.3f} "
      f"welch_t_descriptive={welch(g['BAND_BOTH'][0], g['NOT_BOTH_BAND'][0]):.2f}")
print(f"DIFF BAND_BOTH_EX_TOP3_minus_NOT_BOTH_BAND ex_mean_diff_pct="
      f"{g['BAND_BOTH_EX_TOP3'][1]['ex_mean']-g['NOT_BOTH_BAND'][1]['ex_mean']:.3f} "
      f"welch_t_descriptive={welch(g['BAND_BOTH_EX_TOP3'][0], g['NOT_BOTH_BAND'][0]):.2f}")
print(f"DIFF GE_MIN_BOTH_EX_TOP3_minus_NOT_GE_MIN_BOTH ex_mean_diff_pct="
      f"{g['GE_MIN_BOTH_EX_TOP3'][1]['ex_mean']-g['NOT_GE_MIN_BOTH'][1]['ex_mean']:.3f} "
      f"welch_t_descriptive={welch(g['GE_MIN_BOTH_EX_TOP3'][0], g['NOT_GE_MIN_BOTH'][0]):.2f}")
print(f"DIFF BAND_RET5_ONLY_minus_rest ex_mean_diff_pct="
      f"{g['BAND_RET5_ONLY'][1]['ex_mean']-dist_line('NOT_BAND_RET5', [t for t in pool if not t['in_r5_band']])['ex_mean']:.3f}")
print(f"DIFF BAND_TURNOVER_ONLY_minus_rest ex_mean_diff_pct="
      f"{g['BAND_TURNOVER_ONLY'][1]['ex_mean']-dist_line('NOT_BAND_TURNOVER', [t for t in pool if not t['in_to_band']])['ex_mean']:.3f}")

for label in ("POOL_ALL", "BAND_BOTH", "BAND_BOTH_EX_TOP3", "NOT_BOTH_BAND",
              "GE_MIN_BOTH_EX_TOP3"):
    items = g[label][0]
    for y in sorted(set(t["year"] for t in pool)):
        dist_line(f"{label}_YEAR_{y}", [t for t in items if t["year"] == y])
    dist_line(f"{label}_ONLY2025", [t for t in items if t["year"] == "2025"])
    dist_line(f"{label}_EX2025", [t for t in items if t["year"] != "2025"])

# industry mix of joint band (descriptive; static SW, not strict PIT)
for label in ("BAND_BOTH", "BAND_BOTH_EX_TOP3", "POOL_ALL"):
    cnt = defaultdict(int)
    for t in g[label][0]:
        cnt[t["ind"]] += 1
    top_ind = sorted(cnt.items(), key=lambda kv: -kv[1])[:5]
    print(f"INDUSTRY_MIX {label} n_industries={len(cnt)} top5={top_ind} "
          f"mech_equip_n={cnt.get(TARGET, 0)}")
# extremes inside joint band ex-top3 (descriptive audit trail)
bbx = sorted(g["BAND_BOTH_EX_TOP3"][0], key=lambda t: -t["ex_net"])
for tag, sel in (("BAND_BOTH_EX_TOP3_TOP5", bbx[:5]),
                 ("BAND_BOTH_EX_TOP3_BOTTOM5", bbx[-5:])):
    for t in sel:
        print(f"{tag} code={t['code']} entry={t['entry']} ind={t['ind']} "
              f"ex_net={t['ex_net']:.4f} net_pct={t['net']*100:.3f} "
              f"peer_ew_pct={t['peer_ew']*100:.3f} ret5_pre_pct={t['ret5_pre_pct']:.4f} "
              f"turnover_entry={t['turnover_entry']:.4f}")
print("formal_pass=0 (5133 same-band ret5_pre/turnover full-pool audit cont. 5128, "
      "seed0 ledger + data-3y bars; bands ex-post from top3 min-max / >=min, "
      "no threshold scan, no filter proposed; static SW not strict PIT; "
      "peer ST filter unverified; feature pool limited by data-3y start "
      "2023-12-12; no five-line claim)")

# ---- 5138: 双同档负笔构成审计 (cont. 5133) ----
# Split口径 (primary, fixed): sign of ex_net (0.5% cost, net_r_05 - peer EW),
# pos = ex_net>0, neg = ex_net<0 (zero counted separately if any).
# Net-sign cross-tab also printed for reference; feature comparison uses
# ex_net split only. Features = 5128 FEATURES set recomputed for the 13
# band trades from ledger + data-3y bars with same formulas; where prior
# rows insufficient (data-3y starts 2023-12-12) value = nan and n_avail
# printed, never imputed. Audit only: NO filter, NO threshold scan.
print("== 5138 ASSERT vs 5133: BAND_BOTH n=13 ex_net_mean_pct=-0.564 "
      "ex_net_sum=-0.0733 win=0.6154; BAND_BOTH_EX_TOP3 n=10 "
      "ex_net_mean_pct=-2.310 ex_net_sum=-0.2310 win=0.5000; "
      "ret5 band=[3.9827,6.2154] turnover band=[3.4525,7.8121] ==")
bb13 = sorted(g["BAND_BOTH"][0], key=lambda t: -t["ex_net"])
bb10 = sorted(g["BAND_BOTH_EX_TOP3"][0], key=lambda t: -t["ex_net"])
assert len(bb13) == 13 and len(bb10) == 10
assert round(float(np.mean([t["ex_net"] for t in bb13])) * 100, 3) == -0.564
assert round(sum(t["ex_net"] for t in bb13), 4) == -0.0733
assert round(float(np.mean([t["ex_net"] for t in bb10])) * 100, 3) == -2.310
assert round(sum(t["ex_net"] for t in bb10), 4) == -0.2310
assert sum(1 for t in bb13 if t["ex_net"] > 0) == 8
assert sum(1 for t in bb10 if t["ex_net"] > 0) == 5
assert all(R5_LO <= t["ret5_pre_pct"] <= R5_HI for t in bb13)
assert all(TO_LO <= t["turnover_entry"] <= TO_HI for t in bb13)
print(f"ASSERT_OK_5138 bb13_n=13 bb13_ex_mean_pct="
      f"{np.mean([t['ex_net'] for t in bb13])*100:.3f} "
      f"bb13_ex_sum={sum(t['ex_net'] for t in bb13):.4f} "
      f"bb10_n=10 bb10_ex_mean_pct={np.mean([t['ex_net'] for t in bb10])*100:.3f} "
      f"bb10_ex_sum={sum(t['ex_net'] for t in bb10):.4f}")

# recompute 5128 feature set for the 13 (same formulas, nan if short history)
for t in bb13:
    r = led[(t["code"], t["entry"])]
    t["seq"] = int(r["seq"]); t["hold_days"] = int(r["hold_days"])
    t["defer_days"] = int(r["defer_days"]); t["cap_ent"] = float(r["cap_ent"])
    t["burst"] = int(r["burst_signal_day"]); t["cand_prev"] = int(r["cand_prev_day"])
    series = bars[t["code"]]; idx = idx_of[t["code"]][t["entry"]]
    closes = closes_of[t["code"]]
    amounts = [fnum(x["amount"]) for x in series]
    e = series[idx]; pre = closes[idx - 1]
    t["prior_rows"] = idx
    t["entry_close"] = closes[idx]
    t["entry_pct"] = (closes[idx] / fnum(e["prev_close"]) - 1) * 100 \
        if fnum(e["prev_close"]) > 0 else float("nan")
    for k in (5, 10, 20, 60):
        t[f"ret{k}_pre_pct"] = (pre / closes[idx - 1 - k] - 1) * 100 \
            if idx - 1 - k >= 0 else float("nan")
    if idx >= 60:
        win60 = closes[idx - 60:idx]
        t["pos60_pre"] = (pre - min(win60)) / (max(win60) - min(win60))
        t["dist_high60_pre_pct"] = (pre / max(win60) - 1) * 100
    else:
        t["pos60_pre"] = float("nan"); t["dist_high60_pre_pct"] = float("nan")
    t["amt_entry_yi"] = amounts[idx] / 1e8
    if idx >= 20:
        amt20 = amounts[idx - 20:idx]
        t["amt20_pre_yi"] = float(np.nanmean(amt20)) / 1e8
        t["amt_ratio"] = amounts[idx] / float(np.nanmean(amt20))
        rets20 = [closes[i] / closes[i - 1] - 1 for i in range(idx - 20, idx)]
        t["vol20_pre_pct"] = float(np.std(rets20, ddof=1)) * 100
    else:
        t["amt20_pre_yi"] = float("nan"); t["amt_ratio"] = float("nan")
        t["vol20_pre_pct"] = float("nan")
    t["isST_entry"] = e["isST"]
# cross-check ret5/turnover unchanged vs 5133 pool values
for t in bb13:
    assert R5_LO <= t["ret5_pre_pct"] <= R5_HI

def fmtv(x):
    return "nan" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.4f}"

for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10)):
    pos = [t for t in items if t["ex_net"] > 0]
    neg = [t for t in items if t["ex_net"] < 0]
    zero = [t for t in items if t["ex_net"] == 0]
    print(f"SPLIT_{tag} n={len(items)} pos_n={len(pos)} neg_n={len(neg)} zero_n={len(zero)} "
          f"pos_ex_sum={sum(t['ex_net'] for t in pos):.4f} "
          f"pos_ex_mean_pct={np.mean([t['ex_net'] for t in pos])*100:.3f} "
          f"neg_ex_sum={sum(t['ex_net'] for t in neg):.4f} "
          f"neg_ex_mean_pct={np.mean([t['ex_net'] for t in neg])*100:.3f} "
          f"pos_net_mean_pct={np.mean([t['net'] for t in pos])*100:.3f} "
          f"neg_net_mean_pct={np.mean([t['net'] for t in neg])*100:.3f} "
          f"pos_peer_mean_pct={np.mean([t['peer_ew'] for t in pos])*100:.3f} "
          f"neg_peer_mean_pct={np.mean([t['peer_ew'] for t in neg])*100:.3f} "
          f"net_sign_cross ex_pos_net_pos={sum(1 for t in pos if t['net']>0)} "
          f"ex_pos_net_neg={sum(1 for t in pos if t['net']<0)} "
          f"ex_neg_net_pos={sum(1 for t in neg if t['net']>0)} "
          f"ex_neg_net_neg={sum(1 for t in neg if t['net']<0)}")
    for grp, sel in (("POS", pos), ("NEG", neg)):
        for t in sorted(sel, key=lambda x: -x["ex_net"]):
            print(f"TRADE_{tag}_{grp} code={t['code']} entry={t['entry']} ind={t['ind']} "
                  f"is_top3={int(t['is_top3'])} ex_net={t['ex_net']:.4f} "
                  f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f} "
                  f"prior_rows={t['prior_rows']} cap_ent={t['cap_ent']:.4f} "
                  f"cand_prev={t['cand_prev']} burst={t['burst']} defer={t['defer_days']} "
                  f"entry_close={t['entry_close']:.2f} entry_pct={t['entry_pct']:.3f} "
                  f"ret5_pre_pct={t['ret5_pre_pct']:.4f} ret10_pre_pct={fmtv(t['ret10_pre_pct'])} "
                  f"ret20_pre_pct={fmtv(t['ret20_pre_pct'])} ret60_pre_pct={fmtv(t['ret60_pre_pct'])} "
                  f"pos60_pre={fmtv(t['pos60_pre'])} dist_high60_pre_pct={fmtv(t['dist_high60_pre_pct'])} "
                  f"amt_entry_yi={t['amt_entry_yi']:.4f} amt20_pre_yi={fmtv(t['amt20_pre_yi'])} "
                  f"amt_ratio={fmtv(t['amt_ratio'])} turnover_entry={t['turnover_entry']:.4f} "
                  f"isST_entry={t['isST_entry']} vol20_pre_pct={fmtv(t['vol20_pre_pct'])}")
    # feature comparison pos vs neg: median/IQR/range + overlap diagnostics
    for f in FEATURES:
        a = np.array([t[f] for t in pos], dtype=float); a = a[np.isfinite(a)]
        b = np.array([t[f] for t in neg], dtype=float); b = b[np.isfinite(b)]
        if len(a) == 0 or len(b) == 0:
            print(f"FEATCMP_{tag} {f} pos_n_avail={len(a)} neg_n_avail={len(b)} insufficient")
            continue
        qa = np.percentile(a, [25, 50, 75]); qb = np.percentile(b, [25, 50, 75])
        iqr_overlap = max(qa[0], qb[0]) <= min(qa[2], qb[2])
        neg_in_pos_range = int(((b >= a.min()) & (b <= a.max())).sum())
        pos_in_neg_range = int(((a >= b.min()) & (a <= b.max())).sum())
        print(f"FEATCMP_{tag} {f} pos_n={len(a)} pos_median={qa[1]:.4f} "
              f"pos_q1={qa[0]:.4f} pos_q3={qa[2]:.4f} pos_min={a.min():.4f} pos_max={a.max():.4f} "
              f"neg_n={len(b)} neg_median={qb[1]:.4f} neg_q1={qb[0]:.4f} neg_q3={qb[2]:.4f} "
              f"neg_min={b.min():.4f} neg_max={b.max():.4f} "
              f"median_diff_neg_minus_pos={qb[1]-qa[1]:.4f} "
              f"iqr_overlap={int(iqr_overlap)} neg_in_pos_range={neg_in_pos_range}/{len(b)} "
              f"pos_in_neg_range={pos_in_neg_range}/{len(a)}")
    for grp, sel in (("POS", pos), ("NEG", neg)):
        cnt = defaultdict(int)
        for t in sel: cnt[t["ind"]] += 1
        yrs = defaultdict(int)
        for t in sel: yrs[t["year"]] += 1
        print(f"MIX_{tag}_{grp} industries={dict(sorted(cnt.items()))} "
              f"years={dict(sorted(yrs.items()))} "
              f"burst1={sum(t['burst'] for t in sel)}/{len(sel)} "
              f"defer_gt0={sum(1 for t in sel if t['defer_days']>0)}/{len(sel)} "
              f"isST_values={sorted(set(t['isST_entry'] for t in sel))}")
    # rank correlation ex_net vs each feature within items (descriptive only)
    for f in FEATURES:
        pairs = [(t[f], t["ex_net"]) for t in items if np.isfinite(t[f])]
        if len(pairs) < 4:
            print(f"RANKCORR_{tag} {f} n={len(pairs)} insufficient"); continue
        x = np.array([p[0] for p in pairs]); y = np.array([p[1] for p in pairs])
        rx = np.argsort(np.argsort(x)).astype(float)
        ry = np.argsort(np.argsort(y)).astype(float)
        rho = float(np.corrcoef(rx, ry)[0, 1]) if rx.std() > 0 and ry.std() > 0 else float("nan")
        print(f"RANKCORR_{tag} {f} n={len(pairs)} spearman_rho={rho:.3f}")
print("formal_pass=0 (5138 双同档负笔构成审计 cont. 5133, ex_net sign split, "
      "5128 feature set recomputed for 13 band trades, nan where data-3y "
      "history short, no filter proposed, no threshold scan, no five-line claim)")

# ---- 5143: 双同档负和单笔主导审计 (cont. 5138) ----
# Object: sh603739, the worst of the 5 negative ex_net trades in the
# double-band (BAND_BOTH, ret5_pre & turnover both in top3 min-max band).
# Audit only: share of negative sum, composition, and before/after
# (excluding this one trade) pos/neg/net contrasts in BB13 and
# BB10_EX_TOP3, plus within-band year/industry cells and leave-one-out
# for all 13. NO filter proposed, NO threshold scan; exclusion is a
# counterfactual decomposition, not a rule. formal_pass=0.
print("== 5143 ASSERT vs 5138: BB13 pos8 sum=0.2144 neg5 sum=-0.2877; "
      "BB10 pos5 sum=0.0567 neg5 sum=-0.2877; sh603739@2024-03-26 "
      "ex_net=-0.1633 net_pct=-12.740 peer_ew_pct=3.595 ==")
neg13 = [t for t in bb13 if t["ex_net"] < 0]
pos13 = [t for t in bb13 if t["ex_net"] > 0]
neg10 = [t for t in bb10 if t["ex_net"] < 0]
pos10 = [t for t in bb10 if t["ex_net"] > 0]
assert round(sum(t["ex_net"] for t in pos13), 4) == 0.2144
assert round(sum(t["ex_net"] for t in neg13), 4) == -0.2877
assert round(sum(t["ex_net"] for t in pos10), 4) == 0.0567
assert round(sum(t["ex_net"] for t in neg10), 4) == -0.2877
assert [t["code"] for t in neg13] == [t["code"] for t in neg10]
_hits = [t for t in bb13 if t["code"] == "sh603739"]
if len(_hits) != 1:
    print(f"TARGET_5143 code=sh603739 hits_in_bb13={len(_hits)} NA fail-closed")
    raise SystemExit(1)
tgt = _hits[0]
assert tgt["entry"] == "2024-03-26" and tgt["ind"] == "基础化工"
assert int(tgt["is_top3"]) == 0 and tgt["ex_net"] == min(t["ex_net"] for t in bb13)
assert round(tgt["ex_net"], 4) == -0.1633
assert round(tgt["net"] * 100, 3) == -12.740
assert round(tgt["peer_ew"] * 100, 3) == 3.595
print(f"ASSERT_OK_5143 pos13_sum={sum(t['ex_net'] for t in pos13):.4f} "
      f"neg13_sum={sum(t['ex_net'] for t in neg13):.4f} "
      f"pos10_sum={sum(t['ex_net'] for t in pos10):.4f} "
      f"neg10_sum={sum(t['ex_net'] for t in neg10):.4f} "
      f"tgt_ex_net={tgt['ex_net']:.4f}")

def _s(items):
    return sum(t["ex_net"] for t in items)

def _m(items):
    return float(np.mean([t["ex_net"] for t in items])) * 100 if items else float("nan")

def _med(items):
    return float(np.median([t["ex_net"] for t in items])) * 100 if items else float("nan")

# target decomposition: ex_net = net - peer_ew; net = gross - 0.005 (ledger)
print(f"TARGET code={tgt['code']} entry={tgt['entry']} exit={tgt['exit']} "
      f"ind={tgt['ind']} is_top3={int(tgt['is_top3'])} year={tgt['year']} "
      f"gross_pct={tgt['gross']*100:.3f} net_pct={tgt['net']*100:.3f} "
      f"cost_pp={(tgt['gross']-tgt['net'])*100:.3f} "
      f"peer_ew_pct={tgt['peer_ew']*100:.3f} ex_net={tgt['ex_net']:.4f} "
      f"ex_net_pct={tgt['ex_net']*100:.3f} "
      f"net_share_of_abs_ex={abs(tgt['net'])/abs(tgt['ex_net']):.4f} "
      f"peer_share_of_abs_ex={abs(tgt['peer_ew'])/abs(tgt['ex_net']):.4f} "
      f"ret5_pre_pct={tgt['ret5_pre_pct']:.4f} turnover_entry={tgt['turnover_entry']:.4f} "
      f"cand_prev={tgt['cand_prev']} amt_ratio={fmtv(tgt['amt_ratio'])} "
      f"entry_pct={tgt['entry_pct']:.3f} cap_ent={tgt['cap_ent']:.4f}")

# negative-sum composition, sorted by |ex_net| desc, cumulative share
neg_sorted = sorted(neg13, key=lambda t: t["ex_net"])
neg_sum = _s(neg13)
cum = 0.0
for i, t in enumerate(neg_sorted, 1):
    cum += t["ex_net"]
    print(f"NEGCOMP rank_by_abs={i} code={t['code']} entry={t['entry']} ind={t['ind']} "
          f"ex_net={t['ex_net']:.4f} net_pct={t['net']*100:.3f} "
          f"peer_ew_pct={t['peer_ew']*100:.3f} "
          f"share_of_neg_sum={t['ex_net']/neg_sum:.4f} "
          f"cum_share_of_neg_sum={cum/neg_sum:.4f} is_target={int(t is tgt)}")
others_neg = [t for t in neg13 if t is not tgt]
print(f"DOMINANCE tgt_share_of_neg_sum={tgt['ex_net']/neg_sum:.4f} "
      f"others4_neg_sum={_s(others_neg):.4f} others4_share={_s(others_neg)/neg_sum:.4f} "
      f"tgt_over_others4_abs={abs(tgt['ex_net'])/abs(_s(others_neg)):.4f} "
      f"tgt_over_next_worst={abs(tgt['ex_net'])/abs(neg_sorted[1]['ex_net']):.4f} "
      f"next_worst={neg_sorted[1]['code']}@{neg_sorted[1]['entry']} "
      f"next_worst_ex={neg_sorted[1]['ex_net']:.4f} "
      f"neg_median_pct={_med(neg13):.3f} neg_mean_pct={_m(neg13):.3f} "
      f"others4_mean_pct={_m(others_neg):.3f} others4_median_pct={_med(others_neg):.3f} "
      f"tgt_over_neg_median_abs={abs(tgt['ex_net'])/abs(_med(neg13)/100):.4f} "
      f"tgt_abs_over_pos13_sum={abs(tgt['ex_net'])/_s(pos13):.4f} "
      f"tgt_abs_over_pos10_sum={abs(tgt['ex_net'])/_s(pos10):.4f} "
      f"tgt_abs_over_bb13_abs_net_sum={abs(tgt['ex_net'])/abs(_s(bb13)):.4f} "
      f"tgt_abs_over_bb10_abs_net_sum={abs(tgt['ex_net'])/abs(_s(bb10)):.4f} "
      f"bb13_abs_sum={sum(abs(t['ex_net']) for t in bb13):.4f} "
      f"tgt_share_of_bb13_abs_sum={abs(tgt['ex_net'])/sum(abs(t['ex_net']) for t in bb13):.4f}")

# rank of target within band / pool (ascending ex_net, 1 = worst)
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10), ("POOL442", pool)):
    asc = sorted(items, key=lambda t: t["ex_net"])
    rank = [i for i, t in enumerate(asc, 1)
            if t["code"] == tgt["code"] and t["entry"] == tgt["entry"]]
    print(f"RANK_{tag} n={len(items)} tgt_rank_ascending={rank[0] if rank else 'NA'} "
          f"worst_ex={asc[0]['ex_net']:.4f} worst_code={asc[0]['code']}@{asc[0]['entry']}")

# before/after excluding target, both band calibers, cost variants
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10)):
    for lab, sel in (("WITH_TGT", items),
                     ("EX_TGT", [t for t in items if t is not tgt])):
        p = [t for t in sel if t["ex_net"] > 0]
        n_ = [t for t in sel if t["ex_net"] < 0]
        nw, wt, wm = weekly_t(sel, "ex_net")
        costs = " ".join(
            f"cost{c}_mean_pct={_m(sel)+(0.005-c)*100:.3f} "
            f"cost{c}_sum={_s(sel)+len(sel)*(0.005-c):.4f}"
            for c in (0.0025, 0.005, 0.01))
        print(f"CONTRAST_{tag}_{lab} n={len(sel)} pos_n={len(p)} neg_n={len(n_)} "
              f"pos_sum={_s(p):.4f} pos_mean_pct={_m(p):.3f} "
              f"neg_sum={_s(n_):.4f} neg_mean_pct={_m(n_):.3f} "
              f"net_sum={_s(sel):.4f} mean_pct={_m(sel):.3f} "
              f"median_pct={_med(sel):.3f} win={len(p)/len(sel):.4f} "
              f"pos_over_abs_neg={_s(p)/abs(_s(n_)):.4f} "
              f"weeks={nw} weekly_t={wt:.2f} {costs}")

# within-band cells containing target: entry year 2024, industry 基础化工
for tag, sel in (("YEAR2024_BB13", [t for t in bb13 if t["year"] == "2024"]),
                 ("IND_BASICCHEM_BB13", [t for t in bb13 if t["ind"] == "基础化工"])):
    ex = [t for t in sel if t is not tgt]
    print(f"CELL_{tag} n={len(sel)} codes={','.join(t['code']+'@'+t['entry'] for t in sel)} "
          f"sum={_s(sel):.4f} mean_pct={_m(sel):.3f} "
          f"tgt_share_of_cell_abs_sum={abs(tgt['ex_net'])/sum(abs(t['ex_net']) for t in sel):.4f} "
          f"tgt_share_of_cell_sum={tgt['ex_net']/_s(sel):.4f} "
          f"ex_tgt_n={len(ex)} ex_tgt_sum={_s(ex):.4f} ex_tgt_mean_pct={_m(ex):.3f}")

# leave-one-out over all 13: resulting net sum / mean (dominance uniqueness)
loo = []
for t in bb13:
    rest = [x for x in bb13 if x is not t]
    loo.append((t, _s(rest), _m(rest)))
for t, s_rest, m_rest in sorted(loo, key=lambda z: -z[1]):
    print(f"LOO_BB13 removed={t['code']}@{t['entry']} removed_ex={t['ex_net']:.4f} "
          f"rest12_sum={s_rest:.4f} rest12_mean_pct={m_rest:.3f} "
          f"is_target={int(t is tgt)}")
print("formal_pass=0 (5143 双同档负和单笔主导审计 cont. 5138, sh603739 share of "
      "negative sum + ex-target counterfactual decomposition only, no filter "
      "proposed, no threshold scan, no five-line claim)")

# ---- 5148: sh603739剔后2024格残余审计 (cont. 5143) ----
# Object: 2024 cell of double-band (BAND_BOTH, entry year 2024, n=3 all
# negative) after removing sh603739 -> remaining 2 trades. Per-trade
# contrast vs same-band positive trades (BB13 pos8 incl. top3, and
# BB10_EX_TOP3 pos5 as primary caliber), plus composition of the
# residual negative sum (neg5 minus sh603739 = 4 trades). Audit only:
# NO filter proposed, NO threshold scan; removal is ex-post
# decomposition, not a rule. formal_pass=0.
print("== 5148 ASSERT vs 5143: CELL_YEAR2024_BB13 n=3 sum=-0.2135 "
      "mean_pct=-7.117 tgt_share=0.7650 ex_tgt_n=2 ex_tgt_sum=-0.0502 "
      "ex_tgt_mean_pct=-2.508; others4_neg_sum=-0.1244 "
      "others4_mean_pct=-3.110 others4_median_pct=-2.780; "
      "pos13_sum=0.2144 pos10_sum=0.0567 neg_sum=-0.2877 ==")
cell24 = [t for t in bb13 if t["year"] == "2024"]
rem2 = sorted([t for t in cell24 if t is not tgt], key=lambda t: t["entry"])
resid_neg = sorted(others_neg, key=lambda t: t["ex_net"])  # by |ex| desc
assert len(cell24) == 3 and round(_s(cell24), 4) == -0.2135
assert round(_m(cell24), 3) == -7.117
assert round(abs(tgt["ex_net"]) / sum(abs(t["ex_net"]) for t in cell24), 4) == 0.7650
assert [(t["code"], t["entry"]) for t in rem2] == [
    ("sh603163", "2024-01-16"), ("sh605155", "2024-12-09")]
assert round(_s(rem2), 4) == -0.0502 and round(_m(rem2), 3) == -2.508
assert len(resid_neg) == 4 and round(_s(resid_neg), 4) == -0.1244
assert round(_m(resid_neg), 3) == -3.110 and round(_med(resid_neg), 3) == -2.780
assert all(t["ex_net"] < 0 for t in cell24)
assert sum(1 for t in pos13 if t["year"] == "2024") == 0
assert sum(1 for t in pos10 if t["year"] == "2024") == 0
print(f"ASSERT_OK_5148 cell24_n=3 cell24_sum={_s(cell24):.4f} "
      f"rem2_n=2 rem2_sum={_s(rem2):.4f} rem2_mean_pct={_m(rem2):.3f} "
      f"resid_neg_n=4 resid_neg_sum={_s(resid_neg):.4f} "
      f"pos13_2024_n=0 pos10_2024_n=0")

def _line5148(label, items):
    p = [t for t in items if t["ex_net"] > 0]
    n_ = [t for t in items if t["ex_net"] < 0]
    nw, wt, wm = weekly_t(items, "ex_net")
    costs = " ".join(
        f"cost{c}_mean_pct={_m(items)+(0.005-c)*100:.3f} "
        f"cost{c}_sum={_s(items)+len(items)*(0.005-c):.4f}"
        for c in (0.0025, 0.005, 0.01))
    print(f"{label} n={len(items)} pos_n={len(p)} neg_n={len(n_)} "
          f"uniq_codes={len(set(t['code'] for t in items))} "
          f"entry={min(t['entry'] for t in items)}..{max(t['entry'] for t in items)} "
          f"pos_sum={_s(p):.4f} neg_sum={_s(n_):.4f} net_sum={_s(items):.4f} "
          f"mean_pct={_m(items):.3f} median_pct={_med(items):.3f} "
          f"min_pct={min(t['ex_net'] for t in items)*100:.3f} "
          f"max_pct={max(t['ex_net'] for t in items)*100:.3f} "
          f"win={len(p)/len(items):.4f} "
          f"net_mean_pct={np.mean([t['net'] for t in items])*100:.3f} "
          f"peer_ew_mean_pct={np.mean([t['peer_ew'] for t in items])*100:.3f} "
          f"gross_mean_pct={np.mean([t['gross'] for t in items])*100:.3f} "
          f"weeks={nw} weekly_t={wt:.2f} {costs}")

_line5148("CELL2024_WITH_TGT", cell24)
_line5148("REM2_2024_EX_TGT", rem2)
_line5148("RESID_NEG4_EX_TGT", resid_neg)
_line5148("POS13_BB13", pos13)
_line5148("POS10_BB10_EX_TOP3", pos10)
neg25 = sorted([t for t in resid_neg if t["year"] == "2025"],
               key=lambda t: t["ex_net"])
_line5148("RESID_NEG_2025_2", neg25)
print(f"REM2_VS_NEG2025 rem2_sum={_s(rem2):.4f} rem2_mean_pct={_m(rem2):.3f} "
      f"neg2025_sum={_s(neg25):.4f} neg2025_mean_pct={_m(neg25):.3f} "
      f"mean_diff_rem2_minus_neg2025_pp={_m(rem2)-_m(neg25):.3f} "
      f"rem2_share_of_resid_neg={_s(rem2)/_s(resid_neg):.4f} "
      f"neg2025_share_of_resid_neg={_s(neg25)/_s(resid_neg):.4f} "
      f"rem2_share_of_orig_neg5={_s(rem2)/neg_sum:.4f} "
      f"resid_neg_share_of_orig_neg5={_s(resid_neg)/neg_sum:.4f} "
      f"rem2_abs_over_pos10_sum={abs(_s(rem2))/_s(pos10):.4f} "
      f"rem2_abs_over_pos13_sum={abs(_s(rem2))/_s(pos13):.4f} "
      f"resid_neg_abs_over_pos10_sum={abs(_s(resid_neg))/_s(pos10):.4f} "
      f"resid_neg_abs_over_pos13_sum={abs(_s(resid_neg))/_s(pos13):.4f} "
      f"pos10_over_resid_neg_abs={_s(pos10)/abs(_s(resid_neg)):.4f} "
      f"pos13_over_resid_neg_abs={_s(pos13)/abs(_s(resid_neg)):.4f}")

# residual negative-sum composition, per trade + cumulative
cum = 0.0
for i, t in enumerate(resid_neg, 1):
    cum += t["ex_net"]
    print(f"RESIDCOMP rank_by_abs={i} code={t['code']} entry={t['entry']} "
          f"year={t['year']} ind={t['ind']} ex_net={t['ex_net']:.4f} "
          f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f} "
          f"share_of_resid_neg={t['ex_net']/_s(resid_neg):.4f} "
          f"cum_share_of_resid_neg={cum/_s(resid_neg):.4f} "
          f"share_of_orig_neg5={t['ex_net']/neg_sum:.4f} "
          f"in_rem2={int(t in rem2)}")
for y in ("2024", "2025"):
    sel = [t for t in resid_neg if t["year"] == y]
    print(f"RESID_BY_YEAR year={y} n={len(sel)} sum={_s(sel):.4f} "
          f"mean_pct={_m(sel):.3f} share_of_resid_neg={_s(sel)/_s(resid_neg):.4f} "
          f"codes={','.join(t['code']+'@'+t['entry'] for t in sel)}")
print(f"RESID_INDUSTRIES {sorted(t['ind'] for t in resid_neg)} "
      f"each_industry_n=1 rem2_industries={sorted(t['ind'] for t in rem2)}")

# per-trade lines: rem2 vs every same-band positive (primary BB10 pos5,
# reference BB13 pos8 incl. top3), full 5128 feature set
def _trade5148(tag, t):
    print(f"TRADE5148_{tag} code={t['code']} entry={t['entry']} exit={t['exit']} "
          f"ind={t['ind']} year={t['year']} is_top3={int(t['is_top3'])} "
          f"ex_net={t['ex_net']:.4f} ex_pct={t['ex_net']*100:.3f} "
          f"gross_pct={t['gross']*100:.3f} net_pct={t['net']*100:.3f} "
          f"peer_ew_pct={t['peer_ew']*100:.3f} "
          f"net_minus_peer_pp={(t['net']-t['peer_ew'])*100:.3f} "
          f"prior_rows={t['prior_rows']} cap_ent={t['cap_ent']:.4f} "
          f"cand_prev={t['cand_prev']} burst={t['burst']} defer={t['defer_days']} "
          f"entry_close={t['entry_close']:.2f} entry_pct={t['entry_pct']:.3f} "
          f"ret5_pre_pct={t['ret5_pre_pct']:.4f} ret10_pre_pct={fmtv(t['ret10_pre_pct'])} "
          f"ret20_pre_pct={fmtv(t['ret20_pre_pct'])} ret60_pre_pct={fmtv(t['ret60_pre_pct'])} "
          f"pos60_pre={fmtv(t['pos60_pre'])} dist_high60_pre_pct={fmtv(t['dist_high60_pre_pct'])} "
          f"amt_entry_yi={t['amt_entry_yi']:.4f} amt20_pre_yi={fmtv(t['amt20_pre_yi'])} "
          f"amt_ratio={fmtv(t['amt_ratio'])} turnover_entry={t['turnover_entry']:.4f} "
          f"isST_entry={t['isST_entry']} vol20_pre_pct={fmtv(t['vol20_pre_pct'])}")

for t in rem2:
    _trade5148("REM2", t)
for t in sorted(pos10, key=lambda x: -x["ex_net"]):
    _trade5148("POS10", t)
for t in sorted(pos13, key=lambda x: -x["ex_net"]):
    _trade5148("POS13", t)

# ex_net gap: each rem2 trade vs positive distribution (both calibers)
for tag, pos in (("POS10", pos10), ("POS13", pos13)):
    pex = np.array([t["ex_net"] for t in pos]) * 100
    for t in rem2:
        gaps = pex - t["ex_net"] * 100
        print(f"EXGAP_{tag} rem={t['code']}@{t['entry']} rem_ex_pct={t['ex_net']*100:.3f} "
              f"pos_n={len(pos)} pos_mean_pct={pex.mean():.3f} "
              f"pos_median_pct={np.median(pex):.3f} pos_min_pct={pex.min():.3f} "
              f"pos_max_pct={pex.max():.3f} "
              f"gap_pos_mean_minus_rem_pp={pex.mean()-t['ex_net']*100:.3f} "
              f"gap_pos_median_minus_rem_pp={np.median(pex)-t['ex_net']*100:.3f} "
              f"gap_min_pp={gaps.min():.3f} gap_max_pp={gaps.max():.3f} "
              f"rem_abs_over_pos_mean={abs(t['ex_net']*100)/pex.mean():.4f} "
              f"rem_abs_over_pos_median={abs(t['ex_net']*100)/np.median(pex):.4f} "
              f"rem_abs_over_smallest_pos={abs(t['ex_net'])/min(t2['ex_net'] for t2 in pos):.4f}")
    print(f"EXGAP_{tag}_REM2MEAN rem2_mean_pct={_m(rem2):.3f} "
          f"pos_mean_pct={pex.mean():.3f} pos_median_pct={np.median(pex):.3f} "
          f"gap_mean_pp={pex.mean()-_m(rem2):.3f} "
          f"gap_median_pp={np.median(pex)-_m(rem2):.3f} "
          f"net_mean_rem2_pct={np.mean([t['net'] for t in rem2])*100:.3f} "
          f"net_mean_pos_pct={np.mean([t['net'] for t in pos])*100:.3f} "
          f"peer_mean_rem2_pct={np.mean([t['peer_ew'] for t in rem2])*100:.3f} "
          f"peer_mean_pos_pct={np.mean([t['peer_ew'] for t in pos])*100:.3f} "
          f"net_gap_pp={np.mean([t['net'] for t in pos])*100-np.mean([t['net'] for t in rem2])*100:.3f} "
          f"peer_gap_pp={np.mean([t['peer_ew'] for t in pos])*100-np.mean([t['peer_ew'] for t in rem2])*100:.3f}")

# rank of rem2 within band / pool (ascending ex_net, 1 = worst)
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10), ("POOL442", pool)):
    asc = sorted(items, key=lambda t: t["ex_net"])
    for t in rem2:
        rank = [i for i, x in enumerate(asc, 1)
                if x["code"] == t["code"] and x["entry"] == t["entry"]][0]
        print(f"RANK5148_{tag} code={t['code']}@{t['entry']} n={len(items)} "
              f"rank_ascending={rank} ex_net={t['ex_net']:.4f}")

# feature-by-feature: rem2 values vs pos10 / pos13 median & range
feat_both_in10 = feat_both_in13 = feat_avail2 = 0
for f in FEATURES:
    rv = [t[f] for t in rem2]
    r_fin = [x for x in rv if np.isfinite(x)]
    out = [f"FEAT5148 {f} rem2_values={','.join(fmtv(x) for x in rv)} "
           f"rem2_n_avail={len(r_fin)}"]
    if r_fin:
        out.append(f"rem2_mean={np.mean(r_fin):.4f}")
    for tag, pos in (("pos10", pos10), ("pos13", pos13)):
        pv = np.array([t[f] for t in pos], dtype=float)
        pv = pv[np.isfinite(pv)]
        in_rng = sum(1 for x in r_fin if pv.min() <= x <= pv.max())
        out.append(f"{tag}_n={len(pv)} {tag}_median={np.median(pv):.4f} "
                   f"{tag}_min={pv.min():.4f} {tag}_max={pv.max():.4f} "
                   f"rem2_in_{tag}_range={in_rng}/{len(r_fin)} "
                   f"rem2_mean_minus_{tag}_median="
                   f"{(np.mean(r_fin)-np.median(pv)):.4f}" if r_fin else f"{tag}_n={len(pv)}")
        if len(r_fin) == 2 and in_rng == 2:
            if tag == "pos10":
                feat_both_in10 += 1
            else:
                feat_both_in13 += 1
    if len(r_fin) == 2:
        feat_avail2 += 1
    print(" ".join(out))
print(f"FEAT5148_SUMMARY features_total={len(FEATURES)} "
      f"features_rem2_both_avail={feat_avail2} "
      f"both_in_pos10_range={feat_both_in10} both_in_pos13_range={feat_both_in13} "
      f"nan_note=sh603163 prior_rows=24 ret60/pos60/dist_high60 nan")

# year cells after removing tgt; ex-2025 / only-2025 after removing tgt
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10)):
    ex_tgt = [t for t in items if t is not tgt]
    for y in sorted(set(t["year"] for t in items)):
        sel = [t for t in ex_tgt if t["year"] == y]
        if sel:
            _line5148(f"EX_TGT_{tag}_YEAR_{y}", sel)
        else:
            print(f"EX_TGT_{tag}_YEAR_{y} n=0")
    _line5148(f"EX_TGT_{tag}_ONLY2025", [t for t in ex_tgt if t["year"] == "2025"])
    _line5148(f"EX_TGT_{tag}_EX2025", [t for t in ex_tgt if t["year"] != "2025"])
    # dropping rem2 one at a time / both, from the ex-tgt set
    for t in rem2:
        sel = [x for x in ex_tgt if x is not t]
        print(f"DROP_{tag}_EX_TGT_MINUS_{t['code']} n={len(sel)} "
              f"net_sum={_s(sel):.4f} mean_pct={_m(sel):.3f} "
              f"pos_sum={_s([x for x in sel if x['ex_net']>0]):.4f} "
              f"neg_sum={_s([x for x in sel if x['ex_net']<0]):.4f}")
    sel = [x for x in ex_tgt if x not in rem2]
    print(f"DROP_{tag}_EX_TGT_MINUS_REM2_BOTH n={len(sel)} "
          f"net_sum={_s(sel):.4f} mean_pct={_m(sel):.3f} "
          f"pos_sum={_s([x for x in sel if x['ex_net']>0]):.4f} "
          f"neg_sum={_s([x for x in sel if x['ex_net']<0]):.4f} "
          f"years={sorted(set(x['year'] for x in sel))}")
print("formal_pass=0 (5148 sh603739剔后2024格残余审计 cont. 5143, rem2 vs "
      "same-band positives per-trade + residual negative-sum composition "
      "only, no filter proposed, no threshold scan, no five-line claim)")

# ---- 5153: 负和残余2025两笔构成审计 (cont. 5148) ----
# Object: the 2 negative ex_net trades of entry-year 2025 inside the
# double-band (ret5_pre & turnover both in top3 min-max band), i.e. the
# 2025 half of the residual negative sum (neg5 minus sh603739 = 4).
# Per-trade features/net, residual after removing these 2, residual after
# then also removing the 2024 cell remainder 2 (rem2), contrast vs rem2.
# Audit only: NO filter proposed, NO threshold scan; removal is ex-post
# decomposition, not a rule. formal_pass=0.
print("== 5153 ASSERT vs 5148: neg5_sum=-0.2877 tgt_share=0.5677 "
      "resid_neg4_sum=-0.1244 rem2_2024_sum=-0.0502 rem2_mean_pct=-2.508 "
      "neg2025_2_sum=-0.0742 neg2025_mean_pct=-3.712 "
      "pos13_sum=0.2144 pos10_sum=0.0567 ==")
neg25_e = sorted(neg25, key=lambda t: t["entry"])  # entry order
assert round(neg_sum, 4) == -0.2877
assert round(tgt["ex_net"] / neg_sum, 4) == 0.5677
assert round(_s(resid_neg), 4) == -0.1244
assert round(_s(rem2), 4) == -0.0502 and round(_m(rem2), 3) == -2.508
assert [(t["code"], t["entry"]) for t in neg25_e] == [
    ("sz003030", "2025-03-17"), ("sz000637", "2025-09-11")]
assert round(_s(neg25), 4) == -0.0742 and round(_m(neg25), 3) == -3.712
assert round(_med(neg25), 3) == -3.712
assert [round(t["ex_net"], 4) for t in neg25] == [-0.0451, -0.0291]  # |ex| desc
assert all(t["ex_net"] < 0 and t["year"] == "2025" for t in neg25)
assert sorted(t["code"] for t in resid_neg) == sorted(
    [t["code"] for t in neg25] + [t["code"] for t in rem2])
assert round(_s(pos13), 4) == 0.2144 and round(_s(pos10), 4) == 0.0567
print(f"ASSERT_OK_5153 neg5_sum={neg_sum:.4f} tgt_share={tgt['ex_net']/neg_sum:.4f} "
      f"resid_neg4_sum={_s(resid_neg):.4f} rem2_sum={_s(rem2):.4f} "
      f"neg25_n=2 neg25_sum={_s(neg25):.4f} neg25_mean_pct={_m(neg25):.3f} "
      f"neg25_share_resid={_s(neg25)/_s(resid_neg):.4f} "
      f"neg25_share_orig_neg5={_s(neg25)/neg_sum:.4f}")

# group lines (reuse 5148 line format)
_line5148("NEG2025_2_5153", neg25)
_line5148("REM2_2024_5153", rem2)
_line5148("RESID_NEG4_5153", resid_neg)
_line5148("POS10_5153", pos10)
_line5148("POS13_5153", pos13)
# 2025 year cell in both calibers, with / without the 2025 negative 2
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10)):
    cell25 = [t for t in items if t["year"] == "2025"]
    _line5148(f"CELL2025_{tag}_WITH_NEG25", cell25)
    _line5148(f"CELL2025_{tag}_EX_NEG25",
              [t for t in cell25 if t not in neg25])

# per-trade composition of neg25 within resid_neg4 / orig neg5
cum = 0.0
for i, t in enumerate(neg25, 1):  # |ex| desc
    cum += t["ex_net"]
    print(f"NEG25COMP rank_by_abs={i} code={t['code']} entry={t['entry']} "
          f"exit={t['exit']} ind={t['ind']} ex_net={t['ex_net']:.4f} "
          f"ex_pct={t['ex_net']*100:.3f} gross_pct={t['gross']*100:.3f} "
          f"net_pct={t['net']*100:.3f} peer_ew_pct={t['peer_ew']*100:.3f} "
          f"share_of_neg25={t['ex_net']/_s(neg25):.4f} "
          f"cum_share_of_neg25={cum/_s(neg25):.4f} "
          f"share_of_resid_neg4={t['ex_net']/_s(resid_neg):.4f} "
          f"share_of_orig_neg5={t['ex_net']/neg_sum:.4f} "
          f"abs_over_pos10_sum={abs(t['ex_net'])/_s(pos10):.4f} "
          f"abs_over_pos13_sum={abs(t['ex_net'])/_s(pos13):.4f}")
print(f"NEG25_VS_REM2 neg25_sum={_s(neg25):.4f} neg25_mean_pct={_m(neg25):.3f} "
      f"rem2_sum={_s(rem2):.4f} rem2_mean_pct={_m(rem2):.3f} "
      f"mean_diff_neg25_minus_rem2_pp={_m(neg25)-_m(rem2):.3f} "
      f"sum_ratio_abs_neg25_over_rem2={abs(_s(neg25))/abs(_s(rem2)):.4f} "
      f"net_mean_neg25_pct={np.mean([t['net'] for t in neg25])*100:.3f} "
      f"net_mean_rem2_pct={np.mean([t['net'] for t in rem2])*100:.3f} "
      f"net_mean_diff_pp={(np.mean([t['net'] for t in neg25])-np.mean([t['net'] for t in rem2]))*100:.3f} "
      f"peer_mean_neg25_pct={np.mean([t['peer_ew'] for t in neg25])*100:.3f} "
      f"peer_mean_rem2_pct={np.mean([t['peer_ew'] for t in rem2])*100:.3f} "
      f"peer_mean_diff_pp={(np.mean([t['peer_ew'] for t in neg25])-np.mean([t['peer_ew'] for t in rem2]))*100:.3f} "
      f"gross_mean_neg25_pct={np.mean([t['gross'] for t in neg25])*100:.3f} "
      f"gross_mean_rem2_pct={np.mean([t['gross'] for t in rem2])*100:.3f} "
      f"neg25_abs_over_pos10_sum={abs(_s(neg25))/_s(pos10):.4f} "
      f"neg25_abs_over_pos13_sum={abs(_s(neg25))/_s(pos13):.4f} "
      f"rem2_abs_over_pos10_sum={abs(_s(rem2))/_s(pos10):.4f} "
      f"resid_neg4_abs_over_pos10_sum={abs(_s(resid_neg))/_s(pos10):.4f}")

# per-trade full feature lines: neg25 vs rem2 (same format as 5148)
for t in neg25_e:
    _trade5148("NEG25_5153", t)
for t in rem2:
    _trade5148("REM2_5153", t)

# ex_net gap: each neg25 trade vs positive distribution (both calibers)
for tag, pos in (("POS10", pos10), ("POS13", pos13)):
    pex = np.array([t["ex_net"] for t in pos]) * 100
    for t in neg25:
        gaps = pex - t["ex_net"] * 100
        print(f"EXGAP5153_{tag} neg25={t['code']}@{t['entry']} "
              f"neg25_ex_pct={t['ex_net']*100:.3f} pos_n={len(pos)} "
              f"pos_mean_pct={pex.mean():.3f} pos_median_pct={np.median(pex):.3f} "
              f"gap_pos_mean_minus_neg25_pp={pex.mean()-t['ex_net']*100:.3f} "
              f"gap_min_pp={gaps.min():.3f} gap_max_pp={gaps.max():.3f} "
              f"abs_over_pos_mean={abs(t['ex_net']*100)/pex.mean():.4f} "
              f"abs_over_smallest_pos={abs(t['ex_net'])/min(x['ex_net'] for x in pos):.4f}")
    print(f"EXGAP5153_{tag}_NEG25MEAN neg25_mean_pct={_m(neg25):.3f} "
          f"pos_mean_pct={pex.mean():.3f} pos_median_pct={np.median(pex):.3f} "
          f"gap_mean_pp={pex.mean()-_m(neg25):.3f} "
          f"gap_median_pp={np.median(pex)-_m(neg25):.3f} "
          f"net_mean_neg25_pct={np.mean([t['net'] for t in neg25])*100:.3f} "
          f"net_mean_pos_pct={np.mean([t['net'] for t in pos])*100:.3f} "
          f"peer_mean_neg25_pct={np.mean([t['peer_ew'] for t in neg25])*100:.3f} "
          f"peer_mean_pos_pct={np.mean([t['peer_ew'] for t in pos])*100:.3f} "
          f"net_gap_pp={np.mean([t['net'] for t in pos])*100-np.mean([t['net'] for t in neg25])*100:.3f} "
          f"peer_gap_pp={np.mean([t['peer_ew'] for t in pos])*100-np.mean([t['peer_ew'] for t in neg25])*100:.3f}")

# rank of neg25 within band / pool (ascending ex_net, 1 = worst)
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10), ("POOL442", pool)):
    asc = sorted(items, key=lambda t: t["ex_net"])
    for t in neg25:
        rank = [i for i, x in enumerate(asc, 1)
                if x["code"] == t["code"] and x["entry"] == t["entry"]][0]
        print(f"RANK5153_{tag} code={t['code']}@{t['entry']} n={len(items)} "
              f"rank_ascending={rank} ex_net={t['ex_net']:.4f}")

# feature-by-feature: neg25 values vs rem2 values vs pos10/pos13 range
feat_both_in10 = feat_both_in13 = feat_avail2 = 0
for f in FEATURES:
    nv = [t[f] for t in neg25_e]
    rv = [t[f] for t in rem2]
    n_fin = [x for x in nv if np.isfinite(x)]
    r_fin = [x for x in rv if np.isfinite(x)]
    out = [f"FEAT5153 {f} neg25_values={','.join(fmtv(x) for x in nv)} "
           f"neg25_n_avail={len(n_fin)} rem2_values={','.join(fmtv(x) for x in rv)} "
           f"rem2_n_avail={len(r_fin)}"]
    if n_fin:
        out.append(f"neg25_mean={np.mean(n_fin):.4f}")
    if r_fin:
        out.append(f"rem2_mean={np.mean(r_fin):.4f}")
    if n_fin and r_fin:
        out.append(f"neg25_mean_minus_rem2_mean={np.mean(n_fin)-np.mean(r_fin):.4f}")
    for tag, pos in (("pos10", pos10), ("pos13", pos13)):
        pv = np.array([t[f] for t in pos], dtype=float)
        pv = pv[np.isfinite(pv)]
        in_rng = sum(1 for x in n_fin if pv.min() <= x <= pv.max())
        out.append(f"{tag}_median={np.median(pv):.4f} {tag}_min={pv.min():.4f} "
                   f"{tag}_max={pv.max():.4f} "
                   f"neg25_in_{tag}_range={in_rng}/{len(n_fin)}")
        if len(n_fin) == 2 and in_rng == 2:
            if tag == "pos10":
                feat_both_in10 += 1
            else:
                feat_both_in13 += 1
    if len(n_fin) == 2:
        feat_avail2 += 1
    print(" ".join(out))
print(f"FEAT5153_SUMMARY features_total={len(FEATURES)} "
      f"features_neg25_both_avail={feat_avail2} "
      f"both_in_pos10_range={feat_both_in10} both_in_pos13_range={feat_both_in13}")

# residual ladder on the negative side only (order both ways, must agree)
def _neg_ladder(label, stages):
    for lab, sel in stages:
        print(f"NEGLADDER_{label}_{lab} n={len(sel)} "
              f"codes={','.join(t['code']+'@'+t['entry'] for t in sorted(sel, key=lambda x: x['entry'])) or 'none'} "
              f"neg_sum={_s(sel):.4f} "
              f"mean_pct={_m(sel):.3f}" if sel else
              f"NEGLADDER_{label}_{lab} n=0 codes=none neg_sum=0.0000 mean_pct=nan")
_neg_ladder("A_EX_TGT_THEN_NEG25_THEN_REM2", [
    ("S0_NEG5", neg13),
    ("S1_EX_TGT_RESID4", resid_neg),
    ("S2_EX_NEG25_LEFT_REM2", [t for t in resid_neg if t not in neg25]),
    ("S3_EX_REM2_LEFT_NONE", [t for t in resid_neg
                              if t not in neg25 and t not in rem2])])
_neg_ladder("B_EX_TGT_THEN_REM2_THEN_NEG25", [
    ("S1_EX_TGT_RESID4", resid_neg),
    ("S2_EX_REM2_LEFT_NEG25", [t for t in resid_neg if t not in rem2]),
    ("S3_EX_NEG25_LEFT_NONE", [t for t in resid_neg
                               if t not in rem2 and t not in neg25])])
assert round(_s([t for t in resid_neg if t not in neg25]), 4) == -0.0502
assert round(_s([t for t in resid_neg if t not in rem2]), 4) == -0.0742
assert [t for t in resid_neg if t not in neg25 and t not in rem2] == []

# residual ladder inside BB13 / BB10 contexts (pos+neg net), stepwise
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10)):
    s0 = list(items)
    s1 = [t for t in s0 if t is not tgt]
    s2 = [t for t in s1 if t not in neg25]
    s3 = [t for t in s2 if t not in rem2]
    _line5148(f"LADDER5153_{tag}_S0_WITH_TGT", s0)
    _line5148(f"LADDER5153_{tag}_S1_EX_TGT", s1)
    _line5148(f"LADDER5153_{tag}_S2_EX_TGT_EX_NEG25", s2)
    _line5148(f"LADDER5153_{tag}_S3_EX_TGT_EX_NEG25_EX_REM2_POS_ONLY", s3)
    # single drops of each neg25 trade from the ex-tgt set
    for t in neg25:
        sel = [x for x in s1 if x is not t]
        print(f"DROP5153_{tag}_EX_TGT_MINUS_{t['code']} n={len(sel)} "
              f"net_sum={_s(sel):.4f} mean_pct={_m(sel):.3f} "
              f"pos_sum={_s([x for x in sel if x['ex_net']>0]):.4f} "
              f"neg_sum={_s([x for x in sel if x['ex_net']<0]):.4f}")
    # year split at S2 (after removing 2025 negative 2)
    for y in sorted(set(t["year"] for t in s2)):
        _line5148(f"LADDER5153_{tag}_S2_YEAR_{y}",
                  [t for t in s2 if t["year"] == y])
    _line5148(f"LADDER5153_{tag}_S2_ONLY2025",
              [t for t in s2 if t["year"] == "2025"])
    _line5148(f"LADDER5153_{tag}_S2_EX2025",
              [t for t in s2 if t["year"] != "2025"])
print("formal_pass=0 (5153 负和残余2025两笔构成审计 cont. 5148, neg2025_2 "
      "per-trade + ex-neg25 / ex-rem2 residual ladder + vs 2024 rem2 "
      "contrast only, no filter proposed, no threshold scan, "
      "no five-line claim)")

# ---- 5158: 剔top3口径净和成本临界审计 (cont. 5153) ----
# Object: double-band ex-top3 (bb10), ex-sh603739 (tgt), ex-2025-neg2
# (neg25) = 7 trades, excess net sum at 0.5% cost +0.0066. Contrast:
# incl-top3 (bb13) same removals = 10 trades, sum +0.1643.
# Cost accounting: ex_net(tc) = ex_gross - tc per trade, where
# ex_gross = gross - peer_ew = ex_net(0.5%) + 0.005 (peer leg carries
# no cost, unchanged across tiers). Hence S(tc) = S_gross - n*tc is
# linear in tc with slope -n; break-even tc* = S_gross/n = mean
# ex_gross, identical point for sum=0 and mean=0. Per-trade flip
# cost = its own ex_gross (ex_net(tc)>0 iff tc<ex_gross).
# Audit only: NO filter proposed, NO threshold scan; tc* is an
# accounting identity of this ex-post 7-trade set, not a rule and
# not a claim about achievable costs. formal_pass=0.
print("== 5158 ASSERT vs 5153: neg5_sum=-0.2877 resid_neg4_sum=-0.1244 "
      "neg2025_2_sum=-0.0742 rem2_sum=-0.0502 pos10_sum=0.0567 "
      "pos13_sum=0.2144 set7_n=7 sum_cost0.0025=0.0241 "
      "sum_cost0.005=0.0066 sum_cost0.01=-0.0284 mean_pct=0.094 "
      "median_pct=0.231 weekly_t=0.12 set10_n=10 sum=0.1643 "
      "mean_pct=1.643 weekly_t=1.72 ==")
set7 = [t for t in bb10 if t is not tgt and t not in neg25]
set10 = [t for t in bb13 if t is not tgt and t not in neg25]
assert round(neg_sum, 4) == -0.2877
assert round(_s(resid_neg), 4) == -0.1244
assert round(_s(neg25), 4) == -0.0742
assert round(_s(rem2), 4) == -0.0502
assert round(_s(pos10), 4) == 0.0567 and round(_s(pos13), 4) == 0.2144
assert len(set7) == 7 and len(set10) == 10
assert sorted(t["code"] for t in set7) == sorted(
    [t["code"] for t in pos10] + [t["code"] for t in rem2])
assert sum(1 for t in set7 if t["ex_net"] > 0) == 5
assert sum(1 for t in set7 if t["ex_net"] < 0) == 2
assert round(_s(set7), 4) == 0.0066 and round(_m(set7), 3) == 0.094
assert round(_med(set7), 3) == 0.231
for _c, _exp in ((0.0025, 0.0241), (0.005, 0.0066), (0.01, -0.0284)):
    assert round(_s(set7) + len(set7) * (0.005 - _c), 4) == _exp
assert round(_s(set10), 4) == 0.1643 and round(_m(set10), 3) == 1.643
for _c, _exp in ((0.0025, 0.1893), (0.005, 0.1643), (0.01, 0.1143)):
    assert round(_s(set10) + len(set10) * (0.005 - _c), 4) == _exp
# cost identity: net = gross - 0.005, ex_gross = ex_net + 0.005
_max_id_err = max(abs(t["net"] - (t["gross"] - 0.005)) for t in set10)
_max_eg_err = max(abs(t["ex_gross"] - (t["ex_net"] + 0.005)) for t in set10)
assert _max_id_err < 1e-9 and _max_eg_err < 1e-9
print(f"ASSERT_OK_5158 neg5_sum={neg_sum:.4f} resid_neg4_sum={_s(resid_neg):.4f} "
      f"set7_n=7 set7_sum05={_s(set7):.4f} set7_mean05_pct={_m(set7):.3f} "
      f"set10_n=10 set10_sum05={_s(set10):.4f} set10_mean05_pct={_m(set10):.3f} "
      f"max_net_minus_gross_plus005_err={_max_id_err:.3e} "
      f"max_exgross_minus_exnet_plus005_err={_max_eg_err:.3e}")

def _crit(label, items):
    """S(tc)=S_gross-n*tc; tc*=S_gross/n=mean ex_gross; wins/t at tiers."""
    n = len(items)
    eg = np.array([t["ex_gross"] for t in items])
    en = np.array([t["ex_net"] for t in items])
    s_gross = float(eg.sum()); tc_star = s_gross / n
    # weekly t at cost tc: each entry week holds 1 trade here, shifting
    # every trade by the same constant leaves sd unchanged
    nw, wt05, _ = weekly_t(items, "ex_net")
    wk = defaultdict(list)
    for t in items:
        y, w, _ = dt.date.fromisoformat(t["entry"]).isocalendar()
        wk[(y, w)].append(t["ex_gross"])
    wk_m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    wk_sd = wk_m.std(ddof=1) if len(wk_m) > 1 else float("nan")
    def _t_at(tc):
        if len(wk_m) < 2 or wk_sd == 0:
            return float("nan")
        return float((wk_m.mean() - tc) / (wk_sd / np.sqrt(len(wk_m))))
    tiers = " ".join(
        f"tc{c}_sum={s_gross - n * c:.4f} tc{c}_mean_pct={(tc_star - c) * 100:.3f} "
        f"tc{c}_wins={int((eg > c).sum())}/{n} tc{c}_weekly_t={_t_at(c):.2f}"
        for c in (0.0, 0.0025, 0.005, 0.01))
    print(f"CRIT5158_{label} n={n} uniq_codes={len(set(t['code'] for t in items))} "
          f"entry={min(t['entry'] for t in items)}..{max(t['entry'] for t in items)} "
          f"S_gross={s_gross:.4f} slope_dS_dtc={-n} "
          f"dS_per_plus0.1pp_cost={-n * 0.001:.4f} "
          f"tc_star={tc_star:.6f} tc_star_pct={tc_star * 100:.4f} "
          f"mean_ex_gross_pct={eg.mean() * 100:.4f} "
          f"check_S_at_tc_star={s_gross - n * tc_star:.2e} "
          f"dist_tc_star_minus_0.25pp={(tc_star - 0.0025) * 100:.4f} "
          f"dist_tc_star_minus_0.5pp={(tc_star - 0.005) * 100:.4f} "
          f"dist_1pp_minus_tc_star={(0.01 - tc_star) * 100:.4f} "
          f"tc_star_over_0.5pct={tc_star / 0.005:.4f} "
          f"median_ex_gross_pct={np.median(eg) * 100:.3f} "
          f"median_ex_net05_pct={np.median(en) * 100:.3f} "
          f"p10_ex_net05_pct={np.percentile(en, 10) * 100:.3f} "
          f"p90_ex_net05_pct={np.percentile(en, 90) * 100:.3f} "
          f"min_ex_gross_pct={eg.min() * 100:.3f} max_ex_gross_pct={eg.max() * 100:.3f} "
          f"weeks={nw} weekly_t05={wt05:.2f} {tiers}")
    return tc_star

tc7 = _crit("SET7_BB10_EX_TGT_EX_NEG25", set7)
tc10 = _crit("SET10_BB13_EX_TGT_EX_NEG25", set10)
print(f"CRIT5158_CONTRAST tc_star7_pct={tc7 * 100:.4f} tc_star10_pct={tc10 * 100:.4f} "
      f"diff_pp={(tc10 - tc7) * 100:.4f} ratio={tc10 / tc7:.4f} "
      f"S_gross7={sum(t['ex_gross'] for t in set7):.4f} "
      f"S_gross10={sum(t['ex_gross'] for t in set10):.4f} "
      f"top3_S_gross={sum(t['ex_gross'] for t in set10) - sum(t['ex_gross'] for t in set7):.4f}")

# per-trade: ex_gross / ex_net at 3 tiers / flip cost, ex_gross desc
for i, t in enumerate(sorted(set7, key=lambda x: -x["ex_gross"]), 1):
    eg = t["ex_gross"]
    print(f"TRADE5158_SET7 rank_ex_gross_desc={i} code={t['code']} entry={t['entry']} "
          f"exit={t['exit']} year={t['year']} ind={t['ind']} is_top3={int(t['is_top3'])} "
          f"ex_gross={eg:.4f} ex_gross_pct={eg * 100:.3f} "
          f"ex_net_tc0.0025={eg - 0.0025:.4f} ex_net_tc0.005={eg - 0.005:.4f} "
          f"ex_net_tc0.01={eg - 0.01:.4f} "
          f"gross_pct={t['gross'] * 100:.3f} net05_pct={t['net'] * 100:.3f} "
          f"peer_ew_pct={t['peer_ew'] * 100:.3f} "
          f"flip_tc_pct={eg * 100:.3f} flip_minus_0.5pp={(eg - 0.005) * 100:.3f} "
          f"sign_tc0={int(eg > 0)} sign_tc0.0025={int(eg > 0.0025)} "
          f"sign_tc0.005={int(eg > 0.005)} sign_tc0.01={int(eg > 0.01)} "
          f"share_of_S_gross7={eg / sum(x['ex_gross'] for x in set7):.4f} "
          f"share_of_net_sum05={t['ex_net'] / _s(set7):.4f}")
for i, t in enumerate(sorted(set10, key=lambda x: -x["ex_gross"]), 1):
    eg = t["ex_gross"]
    print(f"TRADE5158_SET10 rank_ex_gross_desc={i} code={t['code']} entry={t['entry']} "
          f"year={t['year']} ind={t['ind']} is_top3={int(t['is_top3'])} "
          f"ex_gross_pct={eg * 100:.3f} ex_net_tc0.0025={eg - 0.0025:.4f} "
          f"ex_net_tc0.005={eg - 0.005:.4f} ex_net_tc0.01={eg - 0.01:.4f} "
          f"flip_tc_pct={eg * 100:.3f} sign_tc0.01={int(eg > 0.01)}")

# win count as a step function of tc (fixed audit points only):
# wins(tc) = #{ex_gross > tc}; flip points are the sorted ex_gross
for label, items in (("SET7", set7), ("SET10", set10)):
    flips = sorted((t["ex_gross"] for t in items), reverse=True)
    print(f"WINS5158_{label} flip_tc_pct_desc="
          f"{','.join(f'{f * 100:.3f}' for f in flips)} "
          + " ".join(f"wins_tc{c}={sum(1 for f in flips if f > c)}/{len(items)}"
                     for c in (0.0, 0.0025, 0.005, 0.01, 0.02)))

# leave-one-out tc* on set7 (and set10 range), sorted by tc*_loo asc
def _loo(label, items, tc_full):
    rows = []
    for t in items:
        rest = [x for x in items if x is not t]
        tc_loo = float(np.mean([x["ex_gross"] for x in rest]))
        rows.append((t, rest, tc_loo))
    for t, rest, tc_loo in sorted(rows, key=lambda z: z[2]):
        print(f"LOO5158_{label} removed={t['code']}@{t['entry']} "
              f"removed_ex_gross_pct={t['ex_gross'] * 100:.3f} "
              f"removed_ex_net05={t['ex_net']:.4f} rest_n={len(rest)} "
              f"rest_S_gross={sum(x['ex_gross'] for x in rest):.4f} "
              f"tc_star_loo_pct={tc_loo * 100:.4f} "
              f"delta_vs_tc_star_pp={(tc_loo - tc_full) * 100:.4f} "
              f"rest_sum_tc0.0025={sum(x['ex_gross'] for x in rest) - len(rest) * 0.0025:.4f} "
              f"rest_sum_tc0.005={_s(rest):.4f} "
              f"rest_sum_tc0.01={sum(x['ex_gross'] for x in rest) - len(rest) * 0.01:.4f} "
              f"rest_pos_at_0.5pct={int(_s(rest) > 0)} "
              f"tc_star_loo_above_0.5pct={int(tc_loo > 0.005)}")
    tcs = [r[2] for r in rows]
    print(f"LOO5158_{label}_SUMMARY tc_star_full_pct={tc_full * 100:.4f} "
          f"loo_min_pct={min(tcs) * 100:.4f} loo_max_pct={max(tcs) * 100:.4f} "
          f"loo_range_pp={(max(tcs) - min(tcs)) * 100:.4f} "
          f"n_loo_tc_star_below_0.5pct={sum(1 for x in tcs if x < 0.005)}/{len(tcs)} "
          f"n_loo_rest_sum05_negative={sum(1 for _, rest, _ in rows if _s(rest) < 0)}/{len(rows)}")
_loo("SET7", set7, tc7)
_loo("SET10", set10, tc10)

# tc* ladder across the 5153 removal stages (both calibers) + year cells
for tag, items in (("BB13", bb13), ("BB10_EX_TOP3", bb10)):
    _crit(f"LADDER_{tag}_S0_WITH_TGT", list(items))
    _crit(f"LADDER_{tag}_S1_EX_TGT", [t for t in items if t is not tgt])
    _crit(f"LADDER_{tag}_S2_EX_TGT_EX_NEG25",
          [t for t in items if t is not tgt and t not in neg25])
    _crit(f"LADDER_{tag}_S3_POS_ONLY",
          [t for t in items if t is not tgt and t not in neg25 and t not in rem2])
for y in sorted(set(t["year"] for t in set7)):
    _crit(f"SET7_YEAR_{y}", [t for t in set7 if t["year"] == y])
_crit("SET7_ONLY2025", [t for t in set7 if t["year"] == "2025"])
_crit("SET7_EX2025", [t for t in set7 if t["year"] != "2025"])
_crit("SET10_ONLY2025", [t for t in set10 if t["year"] == "2025"])
_crit("SET10_EX2025", [t for t in set10 if t["year"] != "2025"])
print("formal_pass=0 (5158 剔top3口径净和成本临界审计 cont. 5153, "
      "S(tc)=S_gross-n*tc break-even tc* + per-trade flip cost + "
      "incl-top3 contrast + leave-one-out tc* only, no filter proposed, "
      "no threshold scan, no five-line claim)")

# ---- 5163: 7笔LOO临界成本构成审计 (cont. 5158) ----
# Object: set7 as in 5158. Per-trade LOO + pos/neg contribution.
# Pos/neg primary split: ex_net(0.5%) sign; here identical to
# ex_gross sign (asserted). Wins(tc)=#{ex_gross>tc}.
# Audit only: NO filter, NO threshold scan; LOO is ex-post
# decomposition, tc* accounting identity. formal_pass=0.
print("== 5163 ASSERT vs 5158: set7 S_gross=0.0416 S(tc)=0.0416-7tc "
      "tc_star_pct=0.5941 sums 0.0025/0.005/0.01=0.0241/0.0066/-0.0284 "
      "wins 5/7,5/7,2/7 LOO tc_star range [0.0933,1.0512] "
      "n_below_0.5pct=2/7 ==")
S7g = sum(t["ex_gross"] for t in set7)
assert len(set7) == 7 and round(S7g, 4) == 0.0416
assert round(tc7 * 100, 4) == 0.5941
for _c, _exp in ((0.0025, 0.0241), (0.005, 0.0066), (0.01, -0.0284)):
    assert round(S7g - 7 * _c, 4) == _exp
assert [sum(1 for t in set7 if t["ex_gross"] > c) for c in (0.0025, 0.005, 0.01)] == [5, 5, 2]
pos7 = [t for t in set7 if t["ex_net"] > 0]
neg7 = [t for t in set7 if t["ex_net"] < 0]
assert len(pos7) == 5 and len(neg7) == 2
assert all(t["ex_gross"] > 0 for t in pos7) and all(t["ex_gross"] < 0 for t in neg7)
print(f"ASSERT_OK_5163 S_gross={S7g:.4f} tc_star_pct={tc7*100:.4f} "
      f"sum05={S7g-7*0.005:.4f} sum10={S7g-7*0.01:.4f} pos_n=5 neg_n=2 "
      f"pos_neg_split_exnet_eq_exgross=1")

def _wins(items, c):
    return sum(1 for t in items if t["ex_gross"] > c)

# pos/neg contribution decomposition (full 7)
for lab, sel in (("POS5", pos7), ("NEG2", neg7), ("ALL7", set7)):
    g_ = sum(t["ex_gross"] for t in sel); n05 = sum(t["ex_net"] for t in sel)
    n10 = g_ - len(sel) * 0.01; abs_g = sum(abs(t["ex_gross"]) for t in set7)
    abs_n = sum(abs(t["ex_net"]) for t in set7)
    print(f"CONTRIB5163_{lab} n={len(sel)} gross_sum={g_:.4f} "
          f"gross_mean_pct={g_/len(sel)*100:.3f} share_of_S_gross={g_/S7g:.4f} "
          f"share_of_abs_gross={abs(g_)/abs_g:.4f} net05_sum={n05:.4f} "
          f"net05_mean_pct={n05/len(sel)*100:.3f} share_of_net05_sum={n05/_s(set7):.4f} "
          f"share_of_abs_net05={abs(n05)/abs_n:.4f} net10_sum={n10:.4f} "
          f"share_of_net10_sum={n10/(S7g-0.07):.4f} "
          f"codes={','.join(t['code']+'@'+t['entry'] for t in sorted(sel, key=lambda x:-x['ex_gross']))}")
pos_g = sum(t["ex_gross"] for t in pos7); neg_g = sum(t["ex_gross"] for t in neg7)
pos_n05 = _s(pos7); neg_n05 = _s(neg7)
ranked7 = sorted(set7, key=lambda x: -x["ex_gross"])
print(f"CONTRIB5163_RATIOS pos_gross={pos_g:.4f} neg_gross={neg_g:.4f} "
      f"abs_neg_over_pos_gross={abs(neg_g)/pos_g:.4f} "
      f"pos_over_abs_neg_gross={pos_g/abs(neg_g):.4f} "
      f"pos_net05={pos_n05:.4f} neg_net05={neg_n05:.4f} "
      f"abs_neg_over_pos_net05={abs(neg_n05)/pos_n05:.4f} "
      f"top1_pos_gross_share_S={ranked7[0]['ex_gross']/S7g:.4f} "
      f"top1_pos_gross_share_pos={ranked7[0]['ex_gross']/pos_g:.4f} "
      f"top2_pos_gross={ranked7[0]['ex_gross']+ranked7[1]['ex_gross']:.4f} "
      f"top2_pos_gross_share_S={(ranked7[0]['ex_gross']+ranked7[1]['ex_gross'])/S7g:.4f} "
      f"top2_pos_gross_share_pos={(ranked7[0]['ex_gross']+ranked7[1]['ex_gross'])/pos_g:.4f} "
      f"worst_neg_gross_share_S={ranked7[-1]['ex_gross']/S7g:.4f} "
      f"worst_neg_share_neg_gross={ranked7[-1]['ex_gross']/neg_g:.4f} "
      f"abs_gross_sum={sum(abs(t['ex_gross']) for t in set7):.4f} "
      f"S_gross_over_abs_gross={S7g/sum(abs(t['ex_gross']) for t in set7):.4f}")
# per-trade contribution shares, ex_gross desc, cumulative gross
cum = 0.0
for i, t in enumerate(ranked7, 1):
    cum += t["ex_gross"]
    grp = "POS" if t["ex_net"] > 0 else "NEG"
    grp_g = pos_g if grp == "POS" else neg_g
    grp_n = pos_n05 if grp == "POS" else neg_n05
    print(f"CONTRIB5163_TRADE rank={i} grp={grp} code={t['code']} entry={t['entry']} "
          f"ind={t['ind']} ex_gross={t['ex_gross']:.4f} ex_gross_pct={t['ex_gross']*100:.3f} "
          f"ex_net05={t['ex_net']:.4f} ex_net10={t['ex_gross']-0.01:.4f} "
          f"share_S_gross={t['ex_gross']/S7g:.4f} cum_gross={cum:.4f} "
          f"cum_share_S_gross={cum/S7g:.4f} share_grp_gross={t['ex_gross']/grp_g:.4f} "
          f"share_grp_net05={t['ex_net']/grp_n:.4f} share_net05_sum={t['ex_net']/_s(set7):.4f}")

# LOO per trade
loo_rows = []
for t in set7:
    rest = [x for x in set7 if x is not t]
    rg = sum(x["ex_gross"] for x in rest); tc_loo = rg / 6
    # identity: tc_loo-tc_full = (tc_full-ex_gross_i)/6
    assert abs((tc_loo - tc7) - (tc7 - t["ex_gross"]) / 6) < 1e-12
    loo_rows.append((t, rest, rg, tc_loo))
loo_sorted = sorted(loo_rows, key=lambda z: z[3])  # tc* asc
full_wins = {c: _wins(set7, c) for c in (0.0, 0.0025, 0.005, 0.01)}
for rank_asc, (t, rest, rg, tc_loo) in enumerate(loo_sorted, 1):
    rpos = [x for x in rest if x["ex_net"] > 0]; rneg = [x for x in rest if x["ex_net"] < 0]
    w = {c: _wins(rest, c) for c in (0.0, 0.0025, 0.005, 0.01)}
    print(f"LOO5163 rank_tc_asc={rank_asc} rank_tc_desc={8-rank_asc} "
          f"removed={t['code']}@{t['entry']} removed_grp={'POS' if t['ex_net']>0 else 'NEG'} "
          f"removed_ex_gross={t['ex_gross']:.4f} removed_ex_gross_pct={t['ex_gross']*100:.3f} "
          f"removed_ex_net05={t['ex_net']:.4f} removed_share_S_gross={t['ex_gross']/S7g:.4f} "
          f"rest_n=6 rest_gross={rg:.4f} rest_gross_mean_pct={rg/6*100:.4f} "
          f"tc_star_loo={tc_loo:.6f} tc_star_loo_pct={tc_loo*100:.4f} "
          f"delta_pp={(tc_loo-tc7)*100:.4f} tc_loo_over_full={tc_loo/tc7:.4f} "
          f"rest_sum025={rg-6*0.0025:.4f} rest_sum05={rg-6*0.005:.4f} "
          f"rest_mean05_pct={(tc_loo-0.005)*100:.3f} rest_sum10={rg-6*0.01:.4f} "
          f"rest_mean10_pct={(tc_loo-0.01)*100:.3f} "
          f"wins_full_025_05_10={full_wins[0.0025]}/7,{full_wins[0.005]}/7,{full_wins[0.01]}/7 "
          f"wins_rest_0_025_05_10={w[0.0]}/6,{w[0.0025]}/6,{w[0.005]}/6,{w[0.01]}/6 "
          f"win_rate05_full={full_wins[0.005]/7:.4f} win_rate05_rest={w[0.005]/6:.4f} "
          f"win_rate05_delta={w[0.005]/6-full_wins[0.005]/7:.4f} "
          f"win_rate10_full={full_wins[0.01]/7:.4f} win_rate10_rest={w[0.01]/6:.4f} "
          f"win_rate10_delta={w[0.01]/6-full_wins[0.01]/7:.4f} "
          f"rest_pos_n={len(rpos)} rest_neg_n={len(rneg)} "
          f"rest_pos_gross={sum(x['ex_gross'] for x in rpos):.4f} "
          f"rest_neg_gross={sum(x['ex_gross'] for x in rneg):.4f} "
          f"rest_pos_net05={_s(rpos):.4f} rest_neg_net05={_s(rneg):.4f} "
          f"rest_pos_share_gross={(sum(x['ex_gross'] for x in rpos)/rg if rg!=0 else float('nan')):.4f} "
          f"tc_below_025={int(tc_loo<0.0025)} tc_below_05={int(tc_loo<0.005)} "
          f"tc_above_05={int(tc_loo>0.005)} tc_above_10={int(tc_loo>0.01)} "
          f"rest_sum05_pos={int(rg-6*0.005>0)} rest_sum10_pos={int(rg-6*0.01>0)}")
tcs = [r[3] for r in loo_rows]
assert round(min(tcs)*100, 4) == 0.0933 and round(max(tcs)*100, 4) == 1.0512
def _codes(pred):
    sel = [r for r in loo_sorted if pred(r[3])]
    return f"{len(sel)}/7 codes={','.join(r[0]['code']+'@'+r[0]['entry']+':'+format(r[3]*100,'.4f')+'%' for r in sel) or 'none'}"
print(f"LOO5163_SUMMARY tc_full_pct={tc7*100:.4f} loo_min_pct={min(tcs)*100:.4f} "
      f"loo_max_pct={max(tcs)*100:.4f} loo_range_pp={(max(tcs)-min(tcs))*100:.4f} "
      f"loo_median_pct={float(np.median(tcs))*100:.4f} "
      f"below_025={_codes(lambda x: x<0.0025)} below_05={_codes(lambda x: x<0.005)} "
      f"between_05_10={_codes(lambda x: 0.005<x<0.01)} above_10={_codes(lambda x: x>0.01)} "
      f"above_05={_codes(lambda x: x>0.005)}")
print(f"LOO5163_ORDER_ASC " + " < ".join(
    f"{r[0]['code']}:{r[3]*100:.4f}%" for r in loo_sorted))
print(f"LOO5163_ORDER_DESC " + " > ".join(
    f"{r[0]['code']}:{r[3]*100:.4f}%" for r in reversed(loo_sorted)))
# crossing detail vs full position (full tc* between 0.5 and 1)
for lab, pred in (("DROP_BELOW_05", lambda x: x < 0.005),
                  ("DROP_BELOW_025", lambda x: x < 0.0025),
                  ("RISE_ABOVE_10", lambda x: x > 0.01),
                  ("STAY_05_TO_10", lambda x: 0.005 < x < 0.01)):
    sel = [r for r in loo_sorted if pred(r[3])]
    print(f"CROSS5163_{lab} n={len(sel)}/7 "
          f"detail={','.join(r[0]['code']+'@'+r[0]['entry']+' tc_loo_pct='+format(r[3]*100,'.4f')+' delta_pp='+format((r[3]-tc7)*100,'.4f')+' rest05='+format(r[2]-0.03,'.4f')+' rest10='+format(r[2]-0.06,'.4f') for r in sel) or 'none'}")
# wins-change summary: removing a win at tier c drops count by1, rate effect
for c in (0.0025, 0.005, 0.01):
    dec = [r[0]['code'] for r in loo_rows if _wins(r[1], c) == full_wins[c]-1]
    same = [r[0]['code'] for r in loo_rows if _wins(r[1], c) == full_wins[c]]
    print(f"WINS5163 tc={c} full={full_wins[c]}/7 rate={full_wins[c]/7:.4f} "
          f"loo_count_minus1_n={len(dec)} codes={','.join(dec)} "
          f"loo_count_same_n={len(same)} codes={','.join(same)} "
          f"rest_rates={','.join(r[0]['code']+':'+str(_wins(r[1],c))+'/6='+format(_wins(r[1],c)/6,'.4f') for r in loo_sorted)}")
print("formal_pass=0 (5163 7笔LOO临界成本构成审计 cont. 5158, per-trade "
      "LOO tc*/net sums/win change + pos/neg contribution + tc* ranking/"
      "crossing only, no filter proposed, no threshold scan, "
      "no five-line claim)")
