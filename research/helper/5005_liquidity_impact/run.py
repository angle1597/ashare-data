#!/usr/bin/env python3
"""5005 liquidity impact: 548 ledger (only ledger available; 62/632/W4 HOLD,
no reconstruction). Entry/exit-day amount from bs_aligned_v2 amt (yuan,
aligned on cache_full5_v2 days/syms). Impact model (assumption, unverified):
square-root, one-sided impact = eta * sigma20 * sqrt(participation),
sigma20 = stdev of log closes over 20 trading days before entry (cache C),
eta base 0.5, sensitivity 0.25/1.0. Buy amount Q = p * amt_entry for
p in 1/2/5%; sell participation = Q / amt_exit; round-trip impact =
eta*sigma20*(sqrt(p)+sqrt(Q/amt_exit)). Net r' = r - cost - impact_rt.
Basket = original 548 rule (sequential non-overlap, one pick/signal day,
seeds 0-29, lot f from open; f unchanged, capital scale absorbed in p)."""
import csv, datetime as dt, json
import numpy as np

W = "/home/hatch/workspace/18w-work"
d = np.load(f"{W}/data/cache_full5_v2.npz"); b = np.load(f"{W}/bs_aligned_v2.npz")
days = [str(x)[:10] for x in d["days"]]; syms = list(d["syms"]); C = d["C"]
assert [str(x)[:10] for x in b["days"]] == days and list(b["syms"]) == syms
amt = b["amt"]
rows = list(csv.DictReader(open(f"{W}/548b_qturn_events.csv")))
ev = []
for r in rows:
    en = days.index(r["date"]); j = syms.index(r["sym"]); o = float(r["open"])
    ex = en + 4 + int(r["defer_days"])
    c = C[en - 21:en, j]; c = c[np.isfinite(c)]
    sig = float(np.std(np.diff(np.log(c)), ddof=1)) if len(c) > 10 else np.nan
    ev.append(dict(date=r["date"], sym=r["sym"], code=r["sym"][-6:], en=en, ex=ex,
                   r=float(r["r"]), f=(int(10000 // (o * 100)) * 100) * o / 10000.0,
                   amt_en=float(amt[en, j]), amt_ex=float(amt[ex, j]), sigma20=sig,
                   amt_approx=float(r["amt_approx"])))
print(f"FUNNEL ledgers usable: 548={len(ev)} {ev[0]['date']}..{max(e['date'] for e in ev)}; 632=HOLD(aggregate only); W4=HOLD(no ledger); 62=HOLD(aggregate only)")
ae = np.array([e["amt_en"] for e in ev]); ax = np.array([e["amt_ex"] for e in ev])
sg = np.array([e["sigma20"] for e in ev])
print(f"FUNNEL events={len(ev)} amt_entry_finite={int(np.isfinite(ae).sum())} amt_exit_finite={int(np.isfinite(ax).sum())} sigma20_finite={int(np.isfinite(sg).sum())}")
for label, v in [("amt_entry_yuan", ae), ("amt_exit_yuan", ax), ("sigma20", sg)]:
    q = np.nanpercentile(v, [10, 25, 50, 75, 90])
    print(f"{label} p10={q[0]:.6g} p25={q[1]:.6g} median={q[2]:.6g} p75={q[3]:.6g} p90={q[4]:.6g} mean={np.nanmean(v):.6g}")
ratio = ae / np.array([e["amt_approx"] for e in ev])
print(f"amt_bs_over_ledger_amt_approx median={np.median(ratio):.4f} (ledger amt_approx ~ amt/100, not used)")
for nav in (10000, 100000, 1000000):
    part = nav * np.array([e["f"] for e in ev]) / ae
    print(f"FIXED_NAV nav={nav} buy_participation_pct median={np.median(part)*100:.4f} p90={np.percentile(part,90)*100:.4f} max={part.max()*100:.4f} frac_gt1pct={np.mean(part>0.01):.4f} frac_gt5pct={np.mean(part>0.05):.4f}")

def basket(events, cost, impacts=None):
    by = {}
    for i, e in enumerate(events): by.setdefault(e["en"], []).append(i)
    terms, dds, ntr = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0; path = [1.0]; n = 0
        for t in sorted(by):
            if t <= free: continue
            i = by[t][int(rng.integers(len(by[t])))]; e = events[i]
            imp = 0.0 if impacts is None else impacts[i]
            free = e["ex"]; cap *= 1 + e["f"] * (e["r"] - cost - imp); path.append(cap); n += 1
        p = np.array(path); terms.append(cap); ntr.append(n)
        dds.append(float(np.min(p / np.maximum.accumulate(p) - 1)))
    return dict(term_median=round(float(np.median(terms)), 4),
                term_p10=round(float(np.percentile(terms, 10)), 4),
                term_p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median_pct=round(float(np.median(dds)) * 100, 2),
                trades_median=float(np.median(ntr)))

def weekly(events, nets):
    wk = {}
    for e, nr in zip(events, nets):
        y, w, _ = dt.date.fromisoformat(e["date"]).isocalendar()
        wk.setdefault((y, w), []).append(nr)
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    return len(m), round(float(m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))), 2), round(float(m.mean()) * 100, 3)

base_nets = np.array([e["r"] - 0.005 for e in ev])
print(json.dumps({"set": "548_base_no_impact", "events": len(ev),
    "event_mean_net_pct": round(float(base_nets.mean()) * 100, 3),
    "weekly_weeks_t_meanpct": weekly(ev, base_nets),
    **{f"cost{c}": basket(ev, c) for c in (0.0025, 0.005, 0.01)}}, ensure_ascii=False))
for name, sel in [("seg_2021-2023", [i for i, e in enumerate(ev) if e["date"] <= "2023-12-31"]),
                  ("seg_2024-2026", [i for i, e in enumerate(ev) if e["date"] >= "2024-01-01"]),
                  ("odd_lastdigit", [i for i, e in enumerate(ev) if int(e["code"][-1]) % 2 == 1]),
                  ("even_lastdigit", [i for i, e in enumerate(ev) if int(e["code"][-1]) % 2 == 0])]:
    sub = [ev[i] for i in sel]
    print(f"BASE {name} n={len(sub)} basket@0.5%={basket(sub, 0.005)} weekly={weekly(sub, base_nets[sel])}")

for p in (0.01, 0.02, 0.05):
    Q = p * ae; p_sell = Q / ax
    print(f"PARTICIPATION p={p:.0%} buy_amount_yuan median={np.median(Q):.0f} p10={np.percentile(Q,10):.0f} p90={np.percentile(Q,90):.0f} implied_NAV_median={np.median(Q/np.array([e['f'] for e in ev])):.0f} sell_participation_pct median={np.median(p_sell)*100:.4f} p90={np.percentile(p_sell,90)*100:.4f}")
    for eta in (0.25, 0.5, 1.0):
        imp = eta * sg * (np.sqrt(p) + np.sqrt(p_sell))
        nets = base_nets - imp
        print(f"IMPACT p={p:.0%} eta={eta} impact_rt_pct mean={imp.mean()*100:.4f} median={np.median(imp)*100:.4f} p90={np.percentile(imp,90)*100:.4f} max={imp.max()*100:.4f} event_mean_net_pct={nets.mean()*100:.3f} weekly={weekly(ev, nets)} basket@0.5%+impact={basket(ev, 0.005, imp)}")
        if eta == 0.5:
            for name, sel in [("seg_2021-2023", [i for i, e in enumerate(ev) if e["date"] <= "2023-12-31"]),
                              ("seg_2024-2026", [i for i, e in enumerate(ev) if e["date"] >= "2024-01-01"]),
                              ("odd", [i for i, e in enumerate(ev) if int(e["code"][-1]) % 2 == 1]),
                              ("even", [i for i, e in enumerate(ev) if int(e["code"][-1]) % 2 == 0])]:
                sub = [ev[i] for i in sel]
                print(f"  IMPACT_SEG p={p:.0%} eta=0.5 {name} n={len(sub)} basket={basket(sub, 0.005, imp[sel])} weekly={weekly(sub, nets[sel])}")
yr = {}
for e, nr in zip(ev, base_nets): yr.setdefault(e["date"][:4], []).append(nr)
print("yearly events/mean_net_pct_base:", {y: (len(v), round(float(np.mean(v)) * 100, 3)) for y, v in sorted(yr.items())})
print("model_note: eta/sigma square-root impact is an assumption, not calibrated on minute fills (unverified); participation uses full entry-day amount incl. own trade")
print("formal_pass=0 (impact sensitivity diagnostic on 1/4 ledgers; no five-line claim)")
