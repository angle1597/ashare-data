#!/usr/bin/env python3
"""1235 eps-cold 2026-09 concentration composition across 30 seeds. Descriptive, trials=1, 0 new params, no filter.
Frozen eps-cold as 1230/1224/1132: maskA & PIT epsTTM>0 (pubDate<=signal t-1), 8 slots hold10 lag1 close,
gate t-1, 30 seeds, panel 942 ext to 2026-12-11. Anchors asserted first: full-period 3-tier medians
2.3912/1.9868/1.3652, 2026 factor med 1.1661, 2026-09 (entry month, closed trades, cost 0.5%)
HHI med 0.7183 and max single positive contrib med 0.2400 (1230).
Then Sep-only expansion: per-seed HHI / max_pos_contrib / max_pos_share(=max/pos_sum) / top5_pos_share /
n_pos / n_entry / distinct (+pos_share, pos/neg/net sums) distributions med/p10/p90/min/max across 30 seeds;
identity of each seed's max-contrib trade (code frequency across seeds, entry/exit dates, gross/net r, entcap);
ticket composition: per-code seeds_entered / total entries / pos-neg entries / times-is-max / contrib stats,
and histograms of seeds_entered and entries-per-seed duplicates. Seeds share the same candidate pool and
overlap heavily -- cross-seed frequencies are NOT independent samples. contrib_i=entcap_i*(r_i-cost),
absolute equity PnL start=1, cost=0.5% main. Paper only, offline, no orders."""
import os, sys, hashlib, warnings, importlib.util
from collections import Counter, defaultdict
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else float('nan')
def pct(v, p):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.percentile(v, p)) if len(v) else float('nan')
def dist(name, v, fmt=".4f"):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    print(f"DIST1235 {name} n={len(v)} med={np.median(v):{fmt}} p10={np.percentile(v,10):{fmt}} "
          f"p90={np.percentile(v,90):{fmt}} min={v.min():{fmt}} max={v.max():{fmt}} mean={v.mean():{fmt}}")
    return dict(metric=name, n=len(v), med=float(np.median(v)), p10=float(np.percentile(v,10)),
                p90=float(np.percentile(v,90)), min=float(v.min()), max=float(v.max()),
                mean=float(v.mean()))

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1235 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    months_arr = np.array([x[:7] for x in ret_dates])
    print(f"WINDOW1235 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} focus_month=2026-09 ndays_sep={int((months_arr=='2026-09').sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1235 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
          "group=entry_month=2026-09 closed_trades_only; contrib_i=entcap_i*(r_i-cost) abs equity PnL start=1 "
          "cost=0.5% main; HHI_pos=sum(pos_i/pos_sum)^2; max_pos_share=max_pos_contrib/pos_sum; "
          "top5_pos_share=sum_top5_positive/pos_sum (=1 iff 1<=n_pos<=5); cross-seed med/p10/p90/min/max; "
          "seeds overlap same pool, frequencies not independent; trials=1 descriptive 0 new params no filter")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1235 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1235 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    print(f"POOL1235 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1235 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    p.maskA = mask_eps
    for cost in eng.COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); store[cost] = (eqs, trs)
        tm = med(eqs[:, -1]); assert abs(tm - exp[cost]) < 5e-5, (cost, tm)
        print(f"LEG1235 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} ntr_seed0={len(trs[0])} "
              f"ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1235 anchors epscold 2.3912/1.9868/1.3652 all match 4dp")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1235 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f}")
    eng.summarize("rand-cold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    p.maskA = mask_eps

    idx26 = [t for t, x in enumerate(ret_dates) if x.startswith("2026-")]
    yr26 = eqs[:, idx26[-1] + 1] / eqs[:, idx26[0]]
    assert abs(med(yr26) - 1.1661) < 5e-5, med(yr26)
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    sep_factor = np.prod(1 + rets[:, months_arr == "2026-09"], axis=1)
    print(f"YEAR1235 yr2026_epscold_med={med(yr26):.4f} expected1230=1.1661 p10={pct(yr26,10):.4f} "
          f"p90={pct(yr26,90):.4f} min={yr26.min():.4f} max={yr26.max():.4f} seeds_neg={int((yr26<1).sum())}/30")
    for cost in (0.0025, 0.01):
        e2 = store[cost][0]; y2 = e2[:, idx26[-1] + 1] / e2[:, idx26[0]]
        print(f"YEARTIER1235 cost={cost:.3%} yr2026_epscold_med={med(y2):.4f} p10={pct(y2,10):.4f} p90={pct(y2,90):.4f}")
    print(f"SEPFACTOR1235 month=2026-09 factor_med={med(sep_factor):.4f} p10={pct(sep_factor,10):.4f} "
          f"p90={pct(sep_factor,90):.4f} min={sep_factor.min():.4f} max={sep_factor.max():.4f} "
          f"seeds_neg={int((sep_factor<1).sum())}/30 expected1230_med=1.0921")
    assert abs(med(sep_factor) - 1.0921) < 5e-5

    # ---- Sep per-seed detail ----
    cost = 0.005
    seed_rows = []
    code_agg = defaultdict(lambda: dict(seeds=set(), entries=0, pos=0, neg=0, zero=0,
                                        contribs=[], net_rs=[], entry_dates=set(), times_max=0,
                                        max_contrib=-1e18))
    max_counter = Counter()
    for sd, trs in enumerate(trades):
        sel = [tr for tr in trs if p.days[tr[0]][:7] == "2026-09"]
        items = []
        for tr in sel:
            contrib = tr[4] * (tr[3] - cost)
            items.append(dict(ent=p.days[tr[0]], exit=p.days[tr[1]], code=p.syms[tr[2]],
                              gross_r=float(tr[3]), net_r=float(tr[3] - cost),
                              entcap=float(tr[4]), contrib=float(contrib)))
        pos = sorted([x for x in items if x['contrib'] > 0], key=lambda x: -x['contrib'])
        neg = [x for x in items if x['contrib'] < 0]
        pos_sum = sum(x['contrib'] for x in pos); neg_sum = sum(x['contrib'] for x in neg)
        n = len(items); npos = len(pos)
        assert abs(pos_sum + neg_sum - sum(x['contrib'] for x in items)) < 1e-12
        hhi = sum((x['contrib'] / pos_sum) ** 2 for x in pos) if npos else float('nan')
        top5 = sum(x['contrib'] for x in pos[:5]) if npos else float('nan')
        mx = pos[0] if npos else None
        if mx:
            max_counter[mx['code']] += 1
            code_agg[mx['code']]['times_max'] += 1
        codes = [x['code'] for x in items]
        dup = n - len(set(codes))
        seed_rows.append(dict(
            seed=sd, n_entry=n, distinct=len(set(codes)), dup_entries=dup,
            n_pos=npos, n_neg=len(neg), pos_share=(npos / n if n else float('nan')),
            hhi=hhi, max_pos_contrib=(mx['contrib'] if mx else float('nan')),
            max_pos_share=(mx['contrib'] / pos_sum if mx else float('nan')),
            second_pos_contrib=(pos[1]['contrib'] if npos > 1 else float('nan')),
            top5_share=(top5 / pos_sum if npos else float('nan')),
            top5_contrib=(top5 if npos else 0.0), pos_sum=pos_sum, neg_sum=neg_sum,
            net_sum=pos_sum + neg_sum,
            max_code=(mx['code'] if mx else ''), max_entry=(mx['ent'] if mx else ''),
            max_exit=(mx['exit'] if mx else ''),
            max_gross_r=(mx['gross_r'] if mx else float('nan')),
            max_net_r=(mx['net_r'] if mx else float('nan')),
            max_entcap=(mx['entcap'] if mx else float('nan')),
            sep_factor=float(sep_factor[sd])))
        for x in items:
            g = code_agg[x['code']]
            g['seeds'].add(sd); g['entries'] += 1
            g['pos'] += x['contrib'] > 0; g['neg'] += x['contrib'] < 0; g['zero'] += x['contrib'] == 0
            g['contribs'].append(x['contrib']); g['net_rs'].append(x['net_r'])
            g['entry_dates'].add(x['ent']); g['max_contrib'] = max(g['max_contrib'], x['contrib'])
    sdf = pd.DataFrame(seed_rows)
    # anchors from 1230
    assert abs(med(sdf.hhi) - 0.7183) < 5e-5, med(sdf.hhi)
    assert abs(med(sdf.max_pos_contrib) - 0.2400) < 5e-5, med(sdf.max_pos_contrib)
    print(f"ASSERT1235 sep anchors yr2026=1.1661 hhi_med={med(sdf.hhi):.4f} expected=0.7183 "
          f"max_pos_contrib_med={med(sdf.max_pos_contrib):.4f} expected=0.2400 all match 4dp")

    dist_rows = []
    for name, fmt in [('hhi', '.4f'), ('max_pos_contrib', '.4f'), ('max_pos_share', '.4f'),
                      ('second_pos_contrib', '.4f'), ('top5_share', '.4f'), ('top5_contrib', '.4f'),
                      ('pos_sum', '.4f'), ('neg_sum', '.4f'), ('net_sum', '.4f'),
                      ('n_pos', '.1f'), ('n_entry', '.1f'), ('distinct', '.1f'),
                      ('dup_entries', '.1f'), ('n_neg', '.1f'), ('pos_share', '.4f'),
                      ('max_gross_r', '.4f'), ('max_net_r', '.4f'), ('max_entcap', '.4f'),
                      ('sep_factor', '.4f')]:
        dist_rows.append(dist(name, sdf[name].values, fmt))
    print(f"COUNT1235 seeds_npos_le5={int(((sdf.n_pos>=1)&(sdf.n_pos<=5)).sum())}/30 "
          f"seeds_top5_share_eq1={int((np.abs(sdf.top5_share-1)<1e-12).sum())}/30 "
          f"seeds_hhi_gt0.5={int((sdf.hhi>0.5).sum())}/30 seeds_maxshare_gt0.5={int((sdf.max_pos_share>0.5).sum())}/30 "
          f"seeds_maxshare_gt0.8={int((sdf.max_pos_share>0.8).sum())}/30 "
          f"seeds_net_sum_pos={int((sdf.net_sum>0).sum())}/30")
    for col in ['n_entry', 'distinct', 'n_pos', 'dup_entries']:
        c = Counter(sdf[col].astype(int))
        print(f"HIST1235 {col} " + " ".join(f"{k}:{c[k]}" for k in sorted(c)))

    # max-ticket identity across seeds
    print(f"MAXCODE1235 distinct_max_codes={len(max_counter)} total_seeds={sum(max_counter.values())}")
    for code, cnt in max_counter.most_common():
        sub = sdf[sdf.max_code == code]
        print(f"MAXCODE1235 code={code} seeds_is_max={cnt}/30 share={cnt/30:.4f} "
              f"max_contrib_med={med(sub.max_pos_contrib):.4f} min={sub.max_pos_contrib.min():.4f} "
              f"max={sub.max_pos_contrib.max():.4f} max_share_med={med(sub.max_pos_share):.4f} "
              f"gross_r_med={med(sub.max_gross_r):.4f} entcap_med={med(sub.max_entcap):.4f} "
              f"entry_dates={','.join(sorted(set(sub.max_entry)))} exit_dates={','.join(sorted(set(sub.max_exit)))}")
    for (ent, ex), sub in sorted(sdf.groupby(['max_entry', 'max_exit'])):
        print(f"MAXENTRY1235 entry={ent} exit={ex} seeds={len(sub)}/30 gross_r_med={med(sub.max_gross_r):.4f} "
              f"max_contrib_med={med(sub.max_pos_contrib):.4f} entcap_med={med(sub.max_entcap):.4f}")
    top_code, top_cnt = max_counter.most_common(1)[0]
    print(f"MAXCODE1235 top_code={top_code} seeds_is_max={top_cnt}/30 share={top_cnt/30:.4f} "
          f"same_ticket_majority={'yes' if top_cnt > 15 else 'no'}")

    # ticket composition across all Sep entries (30 seeds pooled, overlapping)
    code_rows = []
    for code, g in code_agg.items():
        code_rows.append(dict(code=code, seeds_entered=len(g['seeds']), total_entries=g['entries'],
                              pos_entries=int(g['pos']), neg_entries=int(g['neg']),
                              times_is_max=g['times_max'],
                              contrib_med=float(np.median(g['contribs'])),
                              contrib_max=float(g['max_contrib']),
                              contrib_sum_pooled=float(np.sum(g['contribs'])),
                              net_r_med=float(np.median(g['net_rs'])),
                              entry_dates=";".join(sorted(g['entry_dates']))))
    cdf = pd.DataFrame(code_rows).sort_values(
        ['seeds_entered', 'total_entries', 'contrib_max'], ascending=False).reset_index(drop=True)
    tot_entries = int(cdf.total_entries.sum()); tot_pos = int(cdf.pos_entries.sum())
    print(f"COMPOSE1235 distinct_codes_pooled={len(cdf)} total_entries_pooled30seeds={tot_entries} "
          f"pos_entries={tot_pos} neg_entries={int(cdf.neg_entries.sum())} "
          f"pos_entry_share_pooled={tot_pos/tot_entries:.4f} "
          f"codes_in_all30seeds={int((cdf.seeds_entered==30).sum())} "
          f"codes_in_ge20seeds={int((cdf.seeds_entered>=20).sum())} "
          f"codes_in_ge10seeds={int((cdf.seeds_entered>=10).sum())} "
          f"codes_in_1seed={int((cdf.seeds_entered==1).sum())} "
          f"codes_ever_pos={int((cdf.pos_entries>0).sum())} codes_always_pos_when_entered="
          f"{int(((cdf.pos_entries>0)&(cdf.neg_entries==0)).sum())} "
          f"codes_never_pos={int((cdf.pos_entries==0).sum())}")
    for col in ['seeds_entered', 'total_entries']:
        dist(f"per_code_{col}", cdf[col].values, '.1f')
    print("TOPCODES1235 by_seeds_entered:")
    for _, r in cdf.head(15).iterrows():
        print(f"CODE1235 code={r.code} seeds_entered={int(r.seeds_entered)}/30 total_entries={int(r.total_entries)} "
              f"pos={int(r.pos_entries)} neg={int(r.neg_entries)} times_is_max={int(r.times_is_max)} "
              f"contrib_med={r.contrib_med:.4f} contrib_max={r.contrib_max:.4f} net_r_med={r.net_r_med:.4f} "
              f"entry_dates={r.entry_dates}")
    print("TOPCODES1235 by_contrib_max:")
    for _, r in cdf.sort_values('contrib_max', ascending=False).head(10).iterrows():
        print(f"CODEMAX1235 code={r.code} contrib_max={r.contrib_max:.4f} seeds_entered={int(r.seeds_entered)}/30 "
              f"total_entries={int(r.total_entries)} pos={int(r.pos_entries)} neg={int(r.neg_entries)} "
              f"times_is_max={int(r.times_is_max)} contrib_med={r.contrib_med:.4f} entry_dates={r.entry_dates}")
    # entry-date composition pooled
    ent_counter = Counter()
    for trs in trades:
        for tr in trs:
            if p.days[tr[0]][:7] == "2026-09":
                ent_counter[p.days[tr[0]]] += 1
    print("ENTRYDATES1235 " + " ".join(f"{d}:{ent_counter[d]}" for d in sorted(ent_counter)) +
          f" distinct_entry_dates={len(ent_counter)}")

    sdf.to_csv(os.path.join(here, "sep2026_per_seed.csv"), index=False, float_format="%.6f")
    cdf.to_csv(os.path.join(here, "sep2026_code_composition.csv"), index=False, float_format="%.6f")
    pd.DataFrame(dist_rows).to_csv(os.path.join(here, "sep2026_distributions.csv"),
                                   index=False, float_format="%.6f")
    print(f"CSV1235 wrote sep2026_per_seed.csv rows={len(sdf)} sep2026_code_composition.csv rows={len(cdf)} "
          f"sep2026_distributions.csv rows={len(dist_rows)}")
    print("TRIALS1235 trials=1; descriptive 2026-09 concentration composition only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; eps filter frozen 1132, engine 981 via 1230, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1235 closed trades only by entry month 2026-09; 30 seeds draw from same candidate pool and overlap, "
          "cross-seed code frequencies/pooled entries are not independent samples and pooled contrib sums double-count "
          "the same ticket across seeds; top5 share denominator=sum positive contribs only, ignores losers, =1 when "
          "n_pos<=5; contrib is absolute equity PnL (start=1), entcap grows with equity so cross-seed contrib levels "
          "mix ticket return and equity scale (max_gross_r/entcap reported separately); fin PIT pubDate<=t-1 same-day "
          "timing unverified; 2026-12-09..11 isST placeholder/amount NaN unverified; delisted final-crash, dividend "
          "adjustment, slippage beyond fixed cost unverified. Descriptive only, no filter, paper only, no orders.")
    print("DONE1235")

if __name__ == "__main__":
    main()
