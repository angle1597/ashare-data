#!/usr/bin/env python3
"""5073 industry-neutralized excess of 62 cold-pool ledger (seed0, 5062 copy).

Industry map: reuse 5004 recipe verbatim (local SW L1 F004V, 19 sources,
static = max-VARYDATE row per code; VARYDATE semantics unverified, NOT strict
PIT). No map invented; unmapped trades excluded from excess (fail-closed).

Primary benchmark (same industry, same entry month/window): for each closed
trade, EW mean gross close-to-close return over the IDENTICAL entry->exit
window of all other mapped panel stocks in the same SW L1 industry with valid
closes at both dates (self excluded). Ledger gross_r verified = C_exit/C_entry-1.
excess_net = net_r_05 - peer_EW (peer bears no cost); excess_gross likewise.
Sensitivity (literal calendar month): industry EW return of entry calendar
month (last trading day close / prev month last trading day close - 1, self
excluded) subtracted from trade net; horizon mismatch (~20d vs 10d) noted.
Peer universe = cache_full5_v2 panel syms with SW map; panel has no isST field,
so peer ST filtering is unverified/not applied. Weekly t: entry ISO-week means,
single-sample t; overlapping holds => descriptive only. formal_pass=0."""
import csv, datetime as dt, glob, json, os
from collections import Counter, defaultdict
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
      f"industries_in_panel={len(peers_by_ind)} peer_n_min={min(len(v) for v in peers_by_ind.values())} "
      f"peer_n_max={max(len(v) for v in peers_by_ind.values())}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)} "
      f"entry={min(r['entry_date'] for r in closed)}..{max(r['entry_date'] for r in closed)} "
      f"uniq_codes={len(set(r['code'] for r in closed))}")

# calendar-month boundaries for sensitivity
month_last = {}
for i, day in enumerate(days):
    month_last[day[:7]] = i
months_sorted = sorted(month_last)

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
        # literal calendar-month sensitivity
        m = r["entry_date"][:7]; mi = months_sorted.index(m)
        if mi > 0:
            e_i = month_last[m]; s_i = month_last[months_sorted[mi - 1]]
            a2, b2 = C[s_i, idx], C[e_i, idx]
            ok2 = np.isfinite(a2) & np.isfinite(b2) & (a2 > 0) & (b2 > 0)
            t["peer_month_n"] = int(ok2.sum())
            t["peer_month_ew"] = float(np.mean(b2[ok2] / a2[ok2] - 1)) if ok2.sum() else np.nan
    trades.append(t)
print(f"VERIFY gross_r_vs_panel_close_ratio max_abs_err={max_gross_err:.3e}")
mapped = [t for t in trades if t["ind"] and np.isfinite(t.get("peer_ew", np.nan))]
unmapped = [t for t in trades if not t["ind"]]
print(f"FUNNEL closed={len(trades)} mapped_with_peer={len(mapped)} "
      f"mapped_rate={len(mapped)/len(trades):.4f} unmapped={len(unmapped)} "
      f"unmapped_uniq={len(set(t['code'] for t in unmapped))} "
      f"industries_present={len(set(t['ind'] for t in mapped))}")
pn = np.array([t["peer_n"] for t in mapped], dtype=float)
print(f"PEER_N min={pn.min():.0f} p10={np.percentile(pn,10):.0f} median={np.median(pn):.0f} "
      f"p90={np.percentile(pn,90):.0f} max={pn.max():.0f}")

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
        print(f"{label} n=0"); return
    for t in items:
        t["ex_gross"] = t["gross"] - t["peer_ew"]
        t["ex_net"] = t["net"] - t["peer_ew"]
    g = np.array([t["gross"] for t in items]); n = np.array([t["net"] for t in items])
    p = np.array([t["peer_ew"] for t in items])
    eg = np.array([t["ex_gross"] for t in items]); en_ = np.array([t["ex_net"] for t in items])
    wk_n, wk_t, wk_m = weekly_t(items, "ex_net")
    wk_ng, wk_tg, _ = weekly_t(items, "ex_gross")
    _, wk_tn, _ = weekly_t(items, "net")
    print(f"{label} n={len(items)} gross_mean_pct={g.mean()*100:.3f} net_mean_pct={n.mean()*100:.3f} "
          f"peer_ew_mean_pct={p.mean()*100:.3f} ex_gross_mean_pct={eg.mean()*100:.3f} "
          f"ex_net_mean_pct={en_.mean()*100:.3f} ex_net_median_pct={np.median(en_)*100:.3f} "
          f"ex_net_win={np.mean(en_>0):.4f} ex_net_sum={en_.sum():.4f} "
          f"weeks={wk_n} weekly_t_ex_net={wk_t:.2f} weekly_mean_ex_net_pct={wk_m*100:.3f} "
          f"weekly_t_ex_gross={wk_tg:.2f} weekly_t_net_raw={wk_tn:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"  {label} cost={c} ex_mean_pct={(g-c-p).mean()*100:.3f}")

summ("ALL_MAPPED", mapped)
# raw all-closed (incl unmapped) for reconciliation with 5062
allnet = np.array([t["net"] for t in trades])
for t in trades:
    t["ex_net"] = t["net"]
wk_n, wk_t, wk_m = weekly_t(trades, "ex_net")
print(f"ALL_CLOSED n={len(trades)} net_mean_pct={allnet.mean()*100:.3f} "
      f"net_median_pct={np.median(allnet)*100:.3f} win={np.mean(allnet>0):.4f} "
      f"weeks={wk_n} weekly_t_net={wk_t:.2f}")
if unmapped:
    un = np.array([t["net"] for t in unmapped])
    print(f"UNMAPPED n={len(unmapped)} net_mean_pct={un.mean()*100:.3f} win={np.mean(un>0):.4f}")

summ("SEG_2021_2023", [t for t in mapped if t["entry"] <= "2023-12-31"])
summ("SEG_2024_2026", [t for t in mapped if t["entry"] >= "2024-01-01"])
for y in sorted(set(t["entry"][:4] for t in mapped)):
    summ(f"YEAR_{y}", [t for t in mapped if t["entry"][:4] == y])
summ("ODD_LASTDIGIT", [t for t in mapped if int(t["code"][-1]) % 2 == 1])
summ("EVEN_LASTDIGIT", [t for t in mapped if int(t["code"][-1]) % 2 == 0])

# literal calendar-month sensitivity
mm = [t for t in mapped if np.isfinite(t.get("peer_month_ew", np.nan))]
for t in mm:
    t["ex_month_net"] = t["net"] - t["peer_month_ew"]
em = np.array([t["ex_month_net"] for t in mm]); pm = np.array([t["peer_month_ew"] for t in mm])
wk_n, wk_t, wk_m = weekly_t(mm, "ex_month_net")
print(f"MONTH_SENS n={len(mm)} peer_month_ew_mean_pct={pm.mean()*100:.3f} "
      f"ex_month_net_mean_pct={em.mean()*100:.3f} ex_month_net_median_pct={np.median(em)*100:.3f} "
      f"win={np.mean(em>0):.4f} weeks={wk_n} weekly_t={wk_t:.2f} "
      f"(horizon mismatch: ~20d month vs 10d hold)")

print("IND_TABLE industry n net_mean_pct peer_mean_pct ex_net_mean_pct ex_net_win")
for ind, cnt in Counter(t["ind"] for t in mapped).most_common():
    es = [t for t in mapped if t["ind"] == ind]
    print(f"{ind} n={cnt} net_mean_pct={np.mean([t['net'] for t in es])*100:.3f} "
          f"peer_mean_pct={np.mean([t['peer_ew'] for t in es])*100:.3f} "
          f"ex_net_mean_pct={np.mean([t['net']-t['peer_ew'] for t in es])*100:.3f} "
          f"ex_net_win={np.mean([t['net']-t['peer_ew']>0 for t in es]):.4f}")
print("formal_pass=0 (industry-neutralization diagnostic on seed0 ledger; static SW not strict PIT; "
      "peer ST filter unverified; no five-line claim)")
