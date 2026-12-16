#!/usr/bin/env python3
"""5004 industry exposure: 548 ledger (only ledger available; 62/632/W4 HOLD,
no reconstruction) x SW L1 (F004V) local canonical map (2892 recipe: 2565
fetch_cache + 2582 csv + helper*/sw_rows_*.csv + 1560/1565 F004V_menlei).
Static = max-VARYDATE row per code (VARYDATE semantics unverified, NOT strict
PIT); sensitivity = latest VARYDATE <= entry date. Basket = original 548 rule
(sequential non-overlap, one pick/signal day, seeds 0-29, lot f from open)."""
import csv, datetime as dt, glob, json, os
from collections import Counter, defaultdict
import numpy as np

WS = os.path.expanduser("~/workspace"); W = f"{WS}/18w-work"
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
    print(f"SW_SOURCE {label} rows={len(rows_)} uniq={len(codes)} new={len(codes-seen)}")
    seen |= codes
    for r in rows_:
        if r["F004V"]:
            by_code[r["code"]].append(r)
print(f"FUNNEL sw_sources={len(sources)} local_csv={len(_local)} union_codes={len(seen)} codes_with_F004V={len(by_code)}")
static = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
          for c, rs in by_code.items()}
print(f"SW_STATIC industries={len(set(static.values()))} codes_multi_F004V={sum(1 for rs in by_code.values() if len(set(r['F004V'] for r in rs))>1)}")

d = np.load(f"{W}/data/cache_full5_v2.npz"); days = [str(x)[:10] for x in d["days"]]
rows = list(csv.DictReader(open(f"{W}/548b_qturn_events.csv")))
ev = []
for r in rows:
    en = days.index(r["date"]); o = float(r["open"]); code = r["sym"][-6:]
    pit_rows = [x for x in by_code.get(code, []) if x["VARYDATE"] <= r["date"]]
    pit = sorted(pit_rows, key=lambda x: x["VARYDATE"])[-1]["F004V"] if pit_rows else "UNMAPPED"
    ev.append(dict(date=r["date"], sym=r["sym"], code=code, en=en,
                   ex=en + 4 + int(r["defer_days"]), r=float(r["r"]),
                   f=(int(10000 // (o * 100)) * 100) * o / 10000.0,
                   ind=static.get(code, "UNMAPPED"), ind_pit=pit))
print(f"FUNNEL ledgers usable: 548={len(ev)} {ev[0]['date']}..{max(e['date'] for e in ev)}; 632=HOLD(aggregate only); W4=HOLD(no ledger); 62=HOLD(aggregate only)")
mapped = [e for e in ev if e["ind"] != "UNMAPPED"]
print(f"FUNNEL 548_events={len(ev)} mapped_static={len(mapped)} unmapped={len(ev)-len(mapped)} mapped_rate={len(mapped)/len(ev):.4f} uniq_syms={len(set(e['sym'] for e in ev))} uniq_mapped_syms={len(set(e['sym'] for e in mapped))}")
diff = [e for e in ev if e["ind"] != e["ind_pit"]]
print(f"PIT_SENSITIVITY static_vs_entrydate_latest_VARYDATE differ={len(diff)}/{len(ev)} (incl pit_unmapped={sum(1 for e in ev if e['ind_pit']=='UNMAPPED')})")

def basket(events, cost):
    by = {}
    for e in events: by.setdefault(e["en"], []).append(e)
    terms, dds, ntr = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0; path = [1.0]; n = 0
        for t in sorted(by):
            if t <= free: continue
            e = by[t][int(rng.integers(len(by[t])))]
            free = e["ex"]; cap *= 1 + e["f"] * (e["r"] - cost); path.append(cap); n += 1
        p = np.array(path); terms.append(cap); ntr.append(n)
        dds.append(float(np.min(p / np.maximum.accumulate(p) - 1)))
    return dict(term_median=round(float(np.median(terms)), 4),
                term_p10=round(float(np.percentile(terms, 10)), 4),
                term_p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median_pct=round(float(np.median(dds)) * 100, 2),
                trades_median=float(np.median(ntr)))

def weekly(events, cost):
    wk = {}
    for e in events:
        y, w, _ = dt.date.fromisoformat(e["date"]).isocalendar()
        wk.setdefault((y, w), []).append(e["r"] - cost)
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    return len(m), round(float(m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))), 2), round(float(m.mean()) * 100, 3)

for key in ("ind", "ind_pit"):
    cnt = Counter(e[key] for e in ev)
    tot = len(ev); mapped_n = tot - cnt.get("UNMAPPED", 0)
    shares = {k: v / tot for k, v in cnt.items()}
    hhi_all = sum(s * s for s in shares.values())
    hhi_map = sum((v / mapped_n) ** 2 for k, v in cnt.items() if k != "UNMAPPED")
    top = cnt.most_common()
    print(f"CONCENTRATION[{key}] industries_present={len([k for k in cnt if k!='UNMAPPED'])} HHI_incl_unmapped={hhi_all:.4f} HHI_mapped_only={hhi_map:.4f} effN_mapped={1/hhi_map:.2f} top1={top[0]} share={top[0][1]/tot:.4f} top3_share={sum(v for _, v in top[:3])/tot:.4f} top5_share={sum(v for _, v in top[:5])/tot:.4f} unmapped_share={cnt.get('UNMAPPED',0)/tot:.4f}")

tot_r = sum(e["r"] - 0.005 for e in ev)
print(f"TOTAL net_r_sum@0.5%={tot_r:.4f} event_mean_net_pct={tot_r/len(ev)*100:.3f}")
print("IND_TABLE industry n share uniq_syms mean_net_pct median_net_pct win_rate net_r_sum share_of_total_net_r_sum seg21_23_n seg24_26_n")
for ind, n in Counter(e["ind"] for e in ev).most_common():
    es = [e for e in ev if e["ind"] == ind]; net = np.array([e["r"] - 0.005 for e in es])
    print(f"{ind} n={n} share={n/len(ev):.4f} uniq={len(set(e['sym'] for e in es))} mean_net_pct={net.mean()*100:.3f} median_net_pct={np.median(net)*100:.3f} win={np.mean(net>0):.4f} net_r_sum={net.sum():.4f} share_of_total={net.sum()/tot_r:.4f} seg={sum(1 for e in es if e['date']<='2023-12-31')}/{sum(1 for e in es if e['date']>='2024-01-01')}")

for name, events in [("548_all", ev),
                     ("548_seg_2021-2023", [e for e in ev if e["date"] <= "2023-12-31"]),
                     ("548_seg_2024-2026", [e for e in ev if e["date"] >= "2024-01-01"]),
                     ("548_odd_lastdigit", [e for e in ev if int(e["code"][-1]) % 2 == 1]),
                     ("548_even_lastdigit", [e for e in ev if int(e["code"][-1]) % 2 == 0])]:
    out = {"set": name, "events": len(events),
           "event_mean_net_pct": round(float(np.mean([e["r"] - 0.005 for e in events])) * 100, 3),
           "weekly_weeks_t_meanpct": weekly(events, 0.005)}
    for c in (0.0025, 0.005, 0.01):
        out[f"cost{c}"] = basket(events, c)
    print(json.dumps(out, ensure_ascii=False))

# ex-post diagnostic: drop top industries' events from ledger (selection NOT rerun)
top_inds = [k for k, _ in Counter(e["ind"] for e in ev).most_common() if k != "UNMAPPED"]
for k in (1, 3, 5):
    drop = set(top_inds[:k]); rest = [e for e in ev if e["ind"] not in drop]
    print(f"EXCL_DIAG drop_top{k}={sorted(drop)} events_left={len(rest)} basket@0.5%={basket(rest, 0.005)} weekly={weekly(rest, 0.005)} (ex-post diagnostic, not a rule)")
yr = {}
for e in ev: yr.setdefault(e["date"][:4], []).append(e)
for y in sorted(yr):
    c = Counter(e["ind"] for e in yr[y])
    print(f"YEAR {y} n={len(yr[y])} mean_net_pct={np.mean([e['r']-0.005 for e in yr[y]])*100:.3f} top_industry={c.most_common(1)} industries={len([k for k in c if k!='UNMAPPED'])}")
print("formal_pass=0 (exposure diagnostic on 1/4 ledgers, static industry not strict PIT; no five-line claim)")
