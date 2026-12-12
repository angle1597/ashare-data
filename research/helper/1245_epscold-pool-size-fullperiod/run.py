#!/usr/bin/env python3
"""1245 eps-cold signal-pool size, full period. Descriptive, trials=1, 0 new params, no filter.
Context: 1240 found sh605058 signal-day maskA&eps pools of only 7/3/3. Question: how typical is
that over the full period, and how does pool size relate to pick concentration?
Frozen leg (981 engine via 1235/1237/1240): eps-cold = maskA & PIT epsTTM>0 (pubDate<=signal
day t-1), 8 slots, hold10, lag1 close entry, gate above[t-1] (mainboard EW > MA20), panel 942
ext to 2026-12-11, 30 seeds. Anchors asserted first: POOL cells 8450/5287 kept 0.6257 signal
days 1235/1143; 3-cost terminal medians 2.3912/1.9868/1.3652; 1240 signal pools 7/3/3;
1237 deterministic diag sel_days=334 bind=107 pool_le_free=227 pool_mean=3.49 pool_max=55
picks=607, det term(0.5%)=1.6774.
Three pool layers, all descriptive:
 (1) raw pool on gate-open entry days t in [a,b): n_raw=|maskA&eps at t-1|,
     n_exec=|maskA&eps at t-1 & traded[t] & ~luS[t]| (engine candidate set before held exclusion);
 (2) actual selection events in 30 seeds (instrumented copy of run_cold, eq+trades asserted
     identical to engine for every seed): cl = exec pool minus currently held, free slots;
     binding = |cl|>free (random subset taken), non-binding = |cl|<=free (all taken, incl. prob 1);
 (3) concentration: per-seed pick-count HHI / max-code share / repeat-pick share (a pick whose
     code was already picked earlier in the same seed), pooled-across-seeds versions (seeds share
     the same pool and overlap -- pooled counts are NOT independent samples), by cl-size bucket,
     by entry year and by entry month; month-level correlations are descriptive only.
Histogram/bucket edges are presentation bins only, not parameters and not a proposed filter.
Paper only, offline, no orders."""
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
def corr(x, y, method='pearson'):
    x = pd.Series(np.asarray(x, float)); y = pd.Series(np.asarray(y, float))
    m = x.notna() & y.notna()
    if m.sum() < 3: return float('nan'), int(m.sum())
    return float(x[m].corr(y[m], method=method)), int(m.sum())

def run_cold_diag(p, a, b, cost, seed):
    """Verbatim copy of eng.run_cold plus selection-event recording (no behaviour change)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; events = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                events.append(dict(seed=seed, t=t, entry=p.days[t], signal=p.days[t - 1],
                                   n_raw=int(p.maskA[t - 1].sum()), n_exec=int(len(cand)),
                                   n_cl=len(cl), n_free=len(free), n_pick=len(pick),
                                   binding=bool(len(cl) > len(free)),
                                   picks=[int(i) for i in pick], cl=list(cl)))
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades, events

def run_cold_det(p, a, b, cost):
    """1237 deterministic path (1232 hash rule), copied to re-assert its diag anchors."""
    K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []
    diag = dict(sel_days=0, bind_days=0, pool_le_free_days=0, pool_sum=0, pool_max=0, picks=0)
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t - 1]:
            cand = np.where(p.maskA[t - 1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                signal_date = p.days[t - 1]
                ordered = sorted(cl, key=lambda i: (
                    hashlib.sha256(f"eps_twoleg_det_v1|eps_cold|{signal_date}|{p.syms[i]}".encode("utf-8")).hexdigest(),
                    p.syms[i]))
                pick = ordered[:len(free)]
                diag['sel_days'] += 1; diag['pool_sum'] += len(cl)
                diag['pool_max'] = max(diag['pool_max'], len(cl)); diag['picks'] += len(pick)
                if len(cl) > len(free): diag['bind_days'] += 1
                else: diag['pool_le_free_days'] += 1
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades, diag

def distline(tag, name, v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    print(f"{tag} {name} n={len(v)} mean={v.mean():.4f} sd={v.std(ddof=1) if len(v)>1 else float('nan'):.4f} "
          f"min={v.min():.1f} p10={np.percentile(v,10):.1f} p25={np.percentile(v,25):.1f} "
          f"med={np.median(v):.1f} p75={np.percentile(v,75):.1f} p90={np.percentile(v,90):.1f} "
          f"p95={np.percentile(v,95):.1f} p99={np.percentile(v,99):.1f} max={v.max():.1f} "
          f"share_eq0={(v==0).mean():.4f} share_le3={(v<=3).mean():.4f} share_le8={(v<=8).mean():.4f} "
          f"share_gt8={(v>8).mean():.4f} share_gt20={(v>20).mean():.4f}")

def conc(counter):
    tot = sum(counter.values())
    if tot == 0: return dict(n=0, distinct=0, hhi=float('nan'), eff_n=float('nan'),
                              max_share=float('nan'), max_code='', top5_share=float('nan'))
    shares = sorted((c / tot for c in counter.values()), reverse=True)
    hhi = sum(s * s for s in shares)
    mc, mcnt = max(counter.items(), key=lambda kv: kv[1])
    return dict(n=tot, distinct=len(counter), hhi=hhi, eff_n=1.0 / hhi,
                max_share=mcnt / tot, max_code=mc, top5_share=sum(shares[:5]))

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1245 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1245 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} entry_days_t_in_[a,b)={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1245 epscold=maskA&PIT_epsTTM>0 8slots hold10 lag1close gate_t-1 30seeds; "
          "raw_pool=|maskA&eps at signal t-1| on gate-open entry days t in [a,b); "
          "exec_pool=raw & traded[t] & ~luS[t]; cl=exec minus held (seed-dependent); "
          "binding=|cl|>free_slots nonbinding=|cl|<=free (all cl taken); "
          "HHI=sum(pick_count_share^2) effN=1/HHI repeat_pick=code already picked earlier in same seed; "
          "pooled30seeds counts overlap, not independent; bins are presentation only; "
          "trials=1 descriptive 0 new params no filter")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1245 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1245 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy(); mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1); n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    sd0 = int((mask_orig[sl].sum(1) > 0).sum()); sd1 = int((mask_eps[sl].sum(1) > 0).sum())
    print(f"POOL1245 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"signal_days_orig={sd0} signal_days_eps={sd1}")
    assert (n0, n1, sd0, sd1) == (8450, 5287, 1235, 1143), (n0, n1, sd0, sd1)
    # 1240 signal-pool anchors: entries 2026-09-04/08/10 -> signals 09-03/07/09, pools 7/3/3
    for sig, exp_n in [("2026-09-03", 7), ("2026-09-07", 3), ("2026-09-09", 3)]:
        got = int(mask_eps[p.di[sig]].sum())
        print(f"ANCHOR1245 signal={sig} n_maskA_eps={got} expected1240={exp_n} gate_above={bool(p.above[p.di[sig]])}")
        assert got == exp_n and bool(p.above[p.di[sig]])

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1245 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1245 epscold cost={cost:.3%} term_med={tm:.4f} expected={exp[cost]:.4f} "
              f"term_p10={pct(eqs[:,-1],10):.4f} term_p90={pct(eqs[:,-1],90):.4f} "
              f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} mdd_p10={pct([eng.mdd(e) for e in eqs],10):.4f} "
              f"mdd_p90={pct([eng.mdd(e) for e in eqs],90):.4f} ntr_seed0={len(trs[0])} "
              f"ntr_med={np.median([len(t) for t in trs]):.1f} nseeds=30")
    print("ASSERT1245 anchors epscold 2.3912/1.9868/1.3652 all match 4dp (1235/1237/1240)")
    eqs, trades = store[0.005]
    eng.summarize("epscold cost=0.500%", eqs, dates, ret_yrs, ew_w)

    p.maskA = mask_orig
    reqs = []
    for sd in range(30):
        eq, tr = eng.run_cold(p, a, b, 0.005, sd, rand=True); reqs.append(eq)
    reqs = np.array(reqs)
    print(f"RAND1245 rand-cold cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in reqs]):.4f}")
    eng.summarize("rand-cold cost=0.500%", reqs, dates, ret_yrs, ew_w)
    p.maskA = mask_eps

    # 1237 deterministic diag anchor
    deq, dtr, diag = run_cold_det(p, a, b, 0.005)
    pool_mean = diag['pool_sum'] / diag['sel_days']
    print(f"DET1245 cost=0.500% term={deq[-1]:.4f} expected1237=1.6774 sel_days={diag['sel_days']} "
          f"bind_days_pool_gt_free={diag['bind_days']} pool_le_free_days={diag['pool_le_free_days']} "
          f"pool_mean={pool_mean:.2f} pool_max={diag['pool_max']} picks={diag['picks']}")
    assert abs(deq[-1] - 1.6774) < 5e-5
    assert (diag['sel_days'], diag['bind_days'], diag['pool_le_free_days'], diag['pool_max'], diag['picks']) == (334, 107, 227, 55, 607)
    assert abs(pool_mean - 3.49) < 0.005
    print("ASSERT1245 det diag anchors sel334/bind107/le_free227/mean3.49/max55/picks607 match 1237")

    # ---- (1) raw/exec pool on entry days, gate split ----
    rows = []
    for t in range(a, b):
        s = t - 1
        rows.append(dict(entry=p.days[t], signal=p.days[s], entry_year=int(p.days[t][:4]),
                         entry_month=p.days[t][:7], gate_open=bool(p.above[s]),
                         n_maskA=int(mask_orig[s].sum()), n_raw=int(mask_eps[s].sum()),
                         n_exec=int((mask_eps[s] & p.traded[t] & ~p.luS[t]).sum())))
    daily = pd.DataFrame(rows)
    go = daily[daily.gate_open]; gc = daily[~daily.gate_open]
    print(f"GATE1245 entry_days={len(daily)} gate_open={len(go)} share={len(go)/len(daily):.4f} gate_closed={len(gc)}")
    distline("DIST1245", "gateopen_n_raw", go.n_raw.values)
    distline("DIST1245", "gateopen_n_raw_pos_only", go.loc[go.n_raw > 0, 'n_raw'].values)
    distline("DIST1245", "gateopen_n_exec", go.n_exec.values)
    distline("DIST1245", "gateopen_n_maskA", go.n_maskA.values)
    distline("DIST1245", "gateclosed_n_raw", gc.n_raw.values)
    distline("DIST1245", "alldays_n_raw", daily.n_raw.values)
    # histogram, gate-open raw
    bins = [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (7, 7), (8, 8),
            (9, 12), (13, 20), (21, 40), (41, 10**9)]
    for lo, hi in bins:
        c = int(((go.n_raw >= lo) & (go.n_raw <= hi)).sum())
        lab = f"{lo}" if lo == hi else (f"{lo}+" if hi > 10**8 else f"{lo}-{hi}")
        print(f"HIST1245 gateopen_n_raw bin={lab} days={c} share={c/len(go):.4f}")
    for thr in (1, 2, 3, 5, 8, 12, 20):
        print(f"SHARE1245 gateopen_n_raw le{thr} days={int((go.n_raw<=thr).sum())}/{len(go)} "
              f"share={(go.n_raw<=thr).mean():.4f} gt{thr}_share={(go.n_raw>thr).mean():.4f} "
              f"le{thr}_share_pos_only={(go.loc[go.n_raw>0,'n_raw']<=thr).mean():.4f}")
    print(f"SHARE1245 gateopen_n_exec le8 days={int((go.n_exec<=8).sum())}/{len(go)} share={(go.n_exec<=8).mean():.4f} "
          f"le8_share_pos_only={(go.loc[go.n_exec>0,'n_exec']<=8).mean():.4f} eq0_days={int((go.n_exec==0).sum())}")
    top = go.nlargest(10, 'n_raw')
    for _, r in top.iterrows():
        print(f"TOPPOOL1245 entry={r.entry} signal={r.signal} n_raw={int(r.n_raw)} n_exec={int(r.n_exec)} n_maskA={int(r.n_maskA)}")
    # where do the 1240 pools sit in the gate-open distribution?
    for v in (7, 3):
        print(f"POS1245 pool={v} gateopen_days_le={int((go.n_raw<=v).sum())}/{len(go)} share_le={(go.n_raw<=v).mean():.4f} "
              f"days_eq={int((go.n_raw==v).sum())} share_eq={(go.n_raw==v).mean():.4f} "
              f"share_le_pos_only={(go.loc[go.n_raw>0,'n_raw']<=v).mean():.4f}")

    # yearly (by entry year)
    yr_rows = []
    for y in range(2021, 2027):
        dy = daily[daily.entry_year == y]; gy = dy[dy.gate_open]; pos = gy[gy.n_raw > 0]
        row = dict(year=y, entry_days=len(dy), gate_open=len(gy),
                   gate_share=len(gy) / len(dy) if len(dy) else np.nan,
                   raw_mean=gy.n_raw.mean(), raw_med=gy.n_raw.median(),
                   raw_p90=np.percentile(gy.n_raw, 90) if len(gy) else np.nan,
                   raw_max=int(gy.n_raw.max()) if len(gy) else 0,
                   zero_days=int((gy.n_raw == 0).sum()),
                   le8_days=int((gy.n_raw <= 8).sum()),
                   le8_share=(gy.n_raw <= 8).mean() if len(gy) else np.nan,
                   le8_share_pos=(pos.n_raw <= 8).mean() if len(pos) else np.nan,
                   gt8_days=int((gy.n_raw > 8).sum()),
                   exec_le8_share=(gy.n_exec <= 8).mean() if len(gy) else np.nan)
        yr_rows.append(row)
        print(f"YEARPOOL1245 year={y} entry_days={row['entry_days']} gate_open={row['gate_open']} "
              f"gate_share={row['gate_share']:.4f} raw_mean={row['raw_mean']:.4f} raw_med={row['raw_med']:.1f} "
              f"raw_p90={row['raw_p90']:.1f} raw_max={row['raw_max']} zero_days={row['zero_days']} "
              f"le8_days={row['le8_days']} le8_share={row['le8_share']:.4f} "
              f"le8_share_pos={row['le8_share_pos']:.4f} gt8_days={row['gt8_days']} "
              f"exec_le8_share={row['exec_le8_share']:.4f}" + (" partial_year_to_2026-12-11" if y == 2026 else ""))
    ydf = pd.DataFrame(yr_rows)

    # pool membership persistence / appearance concentration (gate-open raw pools)
    appear = Counter(); prev_set = None; jac, retain = [], []
    go_idx = [t for t in range(a, b) if p.above[t - 1]]
    for t in go_idx:
        cur = set(int(i) for i in np.where(mask_eps[t - 1])[0])
        for i in cur: appear[p.syms[i]] += 1
        if prev_set is not None and (cur or prev_set):
            jac.append(len(cur & prev_set) / len(cur | prev_set) if (cur | prev_set) else np.nan)
            if prev_set: retain.append(len(cur & prev_set) / len(prev_set))
        prev_set = cur
    ac = conc(appear)
    app_vals = np.array(list(appear.values()), float)
    print(f"APPEAR1245 gateopen_pool distinct_codes={ac['distinct']} total_appearances={ac['n']} "
          f"appear_per_code_mean={app_vals.mean():.4f} med={np.median(app_vals):.1f} "
          f"p90={np.percentile(app_vals,90):.1f} max={app_vals.max():.0f} max_code={ac['max_code']} "
          f"max_share={ac['max_share']:.4f} top5_share={ac['top5_share']:.4f} HHI={ac['hhi']:.4f} effN={ac['eff_n']:.1f} "
          f"codes_appear_once={int((app_vals==1).sum())} share_once={(app_vals==1).mean():.4f}")
    for code, c in appear.most_common(10):
        print(f"APPEARTOP1245 code={code} appearances={c} share={c/ac['n']:.4f}")
    print(f"PERSIST1245 consecutive_gateopen_entry_days pairs={len(jac)} jaccard_mean={np.mean(jac):.4f} "
          f"jaccard_med={np.median(jac):.4f} retain_prev_share_mean={np.mean(retain):.4f} "
          f"retain_med={np.median(retain):.4f} note=consecutive_in_gateopen_sequence_not_calendar_adjacent")

    # ---- (2)+(3) actual selection events, 30 seeds, instrumented == engine ----
    all_events = []
    seed_rows = []
    for sd in range(30):
        eq2, tr2, ev = run_cold_diag(p, a, b, 0.005, sd)
        assert np.allclose(eq2, eqs[sd]) and tr2 == trades[sd], sd
        seen = set(); pick_counter = Counter(); n_repeat = 0
        for e in ev:
            e['repeat_flags'] = []
            for i in e['picks']:
                code = p.syms[i]
                e['repeat_flags'].append(code in seen)
                if code in seen: n_repeat += 1
                seen.add(code); pick_counter[code] += 1
        all_events.extend(ev)
        cc = conc(pick_counter)
        n_cl = np.array([e['n_cl'] for e in ev], float)
        seed_rows.append(dict(
            seed=sd, sel_days=len(ev), picks=cc['n'], distinct=cc['distinct'],
            bind_days=sum(e['binding'] for e in ev),
            nonbind_days=sum(not e['binding'] for e in ev),
            pool_cl_mean=n_cl.mean(), pool_cl_med=np.median(n_cl), pool_cl_max=int(n_cl.max()),
            cl_le8_days=int((n_cl <= 8).sum()), cl_le8_share=float((n_cl <= 8).mean()),
            cl_le3_share=float((n_cl <= 3).mean()),
            picks_from_nonbind=sum(e['n_pick'] for e in ev if not e['binding']),
            picks_from_cl_le8=sum(e['n_pick'] for e in ev if e['n_cl'] <= 8),
            picks_from_cl_le3=sum(e['n_pick'] for e in ev if e['n_cl'] <= 3),
            repeat_picks=n_repeat, repeat_share=n_repeat / cc['n'],
            hhi=cc['hhi'], eff_n=cc['eff_n'], max_share=cc['max_share'],
            max_code=cc['max_code'], top5_share=cc['top5_share']))
    print("ASSERT1245 instrumented run_cold_diag eq+trades identical to engine for all 30 seeds (cost=0.500%)")
    sdf = pd.DataFrame(seed_rows)
    for col in ['sel_days', 'picks', 'distinct', 'bind_days', 'nonbind_days', 'pool_cl_mean',
                'pool_cl_med', 'pool_cl_max', 'cl_le8_share', 'cl_le3_share', 'repeat_share',
                'hhi', 'eff_n', 'max_share', 'top5_share']:
        v = sdf[col].values.astype(float)
        print(f"SEEDDIST1245 {col} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} mean={v.mean():.4f}")
    tot_picks = int(sdf.picks.sum())
    print(f"SEEDSUM1245 pooled30 picks={tot_picks} picks_from_nonbind={int(sdf.picks_from_nonbind.sum())} "
          f"share={sdf.picks_from_nonbind.sum()/tot_picks:.4f} "
          f"picks_from_cl_le8={int(sdf.picks_from_cl_le8.sum())} share={sdf.picks_from_cl_le8.sum()/tot_picks:.4f} "
          f"picks_from_cl_le3={int(sdf.picks_from_cl_le3.sum())} share={sdf.picks_from_cl_le3.sum()/tot_picks:.4f} "
          f"sel_events_pooled={int(sdf.sel_days.sum())} bind_events={int(sdf.bind_days.sum())} "
          f"bind_share={sdf.bind_days.sum()/sdf.sel_days.sum():.4f}")
    pooled_counter = Counter()
    for e in all_events:
        for i in e['picks']: pooled_counter[p.syms[i]] += 1
    pc = conc(pooled_counter)
    print(f"POOLED1245 picks={pc['n']} distinct_codes={pc['distinct']} HHI={pc['hhi']:.4f} effN={pc['eff_n']:.1f} "
          f"max_code={pc['max_code']} max_share={pc['max_share']:.4f} top5_share={pc['top5_share']:.4f} "
          f"note=30seeds_overlap_not_independent")
    for code, c in pooled_counter.most_common(10):
        print(f"POOLEDTOP1245 code={code} pooled_picks={c} share={c/pc['n']:.4f}")
    # cross-seed correlation (descriptive, seeds overlap)
    for ycol in ['hhi', 'max_share', 'repeat_share']:
        r1, n1 = corr(sdf.cl_le8_share, sdf[ycol]); r2, _ = corr(sdf.cl_le8_share, sdf[ycol], 'spearman')
        print(f"SEEDCORR1245 x=cl_le8_share y={ycol} pearson={r1:.4f} spearman={r2:.4f} n_seeds={n1} "
              f"note=seeds_share_pool_overlap_descriptive_only")

    # bucket by cl size (pooled seed-events) and binding split
    def bucket_of(n):
        if n == 1: return '1'
        if n == 2: return '2'
        if n == 3: return '3'
        if n <= 8: return '4-8'
        if n <= 20: return '9-20'
        return '21+'
    bucket_rows = []
    for lab in ['1', '2', '3', '4-8', '9-20', '21+']:
        ev = [e for e in all_events if bucket_of(e['n_cl']) == lab]
        cnt = Counter(); rep = 0; pk = 0
        for e in ev:
            for i, rf in zip(e['picks'], e['repeat_flags']):
                cnt[p.syms[i]] += 1; pk += 1; rep += int(rf)
        cc = conc(cnt)
        row = dict(bucket=lab, events=len(ev), event_share=len(ev) / len(all_events),
                   picks=pk, pick_share=pk / tot_picks,
                   picks_per_event=pk / len(ev) if ev else np.nan,
                   distinct=cc['distinct'], hhi=cc['hhi'], eff_n=cc['eff_n'],
                   max_share=cc['max_share'], max_code=cc['max_code'],
                   repeat_share=rep / pk if pk else np.nan,
                   bind_share=np.mean([e['binding'] for e in ev]) if ev else np.nan)
        bucket_rows.append(row)
        print(f"BUCKET1245 cl={lab} events={row['events']} event_share={row['event_share']:.4f} "
              f"picks={pk} pick_share={row['pick_share']:.4f} picks_per_event={row['picks_per_event']:.4f} "
              f"distinct={cc['distinct']} HHI={cc['hhi']:.4f} effN={cc['eff_n']:.1f} "
              f"max_code={cc['max_code']} max_share={cc['max_share']:.4f} "
              f"repeat_share={row['repeat_share']:.4f} bind_share={row['bind_share']:.4f}")
    for lab, ev in [('nonbinding_cl_le_free', [e for e in all_events if not e['binding']]),
                    ('binding_cl_gt_free', [e for e in all_events if e['binding']])]:
        cnt = Counter(); rep = 0; pk = 0
        for e in ev:
            for i, rf in zip(e['picks'], e['repeat_flags']):
                cnt[p.syms[i]] += 1; pk += 1; rep += int(rf)
        cc = conc(cnt)
        print(f"BIND1245 {lab} events={len(ev)} event_share={len(ev)/len(all_events):.4f} picks={pk} "
              f"pick_share={pk/tot_picks:.4f} picks_per_event={pk/len(ev):.4f} distinct={cc['distinct']} "
              f"HHI={cc['hhi']:.4f} effN={cc['eff_n']:.1f} max_code={cc['max_code']} "
              f"max_share={cc['max_share']:.4f} repeat_share={rep/pk:.4f} "
              f"cl_mean={np.mean([e['n_cl'] for e in ev]):.4f} free_mean={np.mean([e['n_free'] for e in ev]):.4f}")

    # yearly concentration (pooled seeds, by entry year) next to pool<=8 share
    yr_conc = []
    for y in range(2021, 2027):
        ev = [e for e in all_events if int(e['entry'][:4]) == y]
        cnt = Counter(); rep = 0; pk = 0
        for e in ev:
            for i, rf in zip(e['picks'], e['repeat_flags']):
                cnt[p.syms[i]] += 1; pk += 1; rep += int(rf)
        cc = conc(cnt)
        le8 = float(ydf.loc[ydf.year == y, 'le8_share'].iloc[0])
        yr_conc.append(dict(year=y, le8_share=le8, picks=pk, distinct=cc['distinct'],
                            hhi=cc['hhi'], max_share=cc['max_share'],
                            repeat_share=rep / pk if pk else np.nan))
        print(f"YEARCONC1245 year={y} gateopen_le8_share={le8:.4f} pooled_picks={pk} distinct={cc['distinct']} "
              f"HHI={cc['hhi']:.4f} effN={cc['eff_n']:.1f} max_code={cc['max_code']} max_share={cc['max_share']:.4f} "
              f"repeat_share={rep/pk if pk else float('nan'):.4f}" + (" partial_year" if y == 2026 else ""))
    ycdf = pd.DataFrame(yr_conc)
    for ycol in ['hhi', 'max_share', 'repeat_share']:
        r1, n1 = corr(ycdf.le8_share, ycdf[ycol]); r2, _ = corr(ycdf.le8_share, ycdf[ycol], 'spearman')
        print(f"YEARCORR1245 x=gateopen_le8_share y={ycol} pearson={r1:.4f} spearman={r2:.4f} n_years={n1} "
              f"note=n6_2026partial_descriptive_only_not_evidence")

    # monthly concentration vs pool size (entry month, pooled seeds)
    m_rows = []
    for mth, gm in daily.groupby('entry_month'):
        gom = gm[gm.gate_open]
        ev = [e for e in all_events if e['entry'][:7] == mth]
        cnt = Counter(); rep = 0; pk = 0
        for e in ev:
            for i, rf in zip(e['picks'], e['repeat_flags']):
                cnt[p.syms[i]] += 1; pk += 1; rep += int(rf)
        cc = conc(cnt)
        m_rows.append(dict(month=mth, gate_open=len(gom),
                           raw_mean=gom.n_raw.mean() if len(gom) else np.nan,
                           le8_share=(gom.n_raw <= 8).mean() if len(gom) else np.nan,
                           picks=pk, distinct=cc['distinct'], hhi=cc['hhi'],
                           max_share=cc['max_share'],
                           repeat_share=rep / pk if pk else np.nan))
    mdf = pd.DataFrame(m_rows)
    mact = mdf[(mdf.picks > 0) & (mdf.gate_open > 0)]
    print(f"MONTH1245 months_total={len(mdf)} months_with_picks_and_gateopen={len(mact)} "
          f"le8_share_med={mact.le8_share.median():.4f} hhi_med={mact.hhi.median():.4f} "
          f"max_share_med={mact.max_share.median():.4f} repeat_share_med={mact.repeat_share.median():.4f}")
    for xcol in ['le8_share', 'raw_mean']:
        for ycol in ['hhi', 'max_share', 'repeat_share']:
            r1, n1 = corr(mact[xcol], mact[ycol]); r2, _ = corr(mact[xcol], mact[ycol], 'spearman')
            print(f"MONTHCORR1245 x={xcol} y={ycol} pearson={r1:.4f} spearman={r2:.4f} n_months={n1} "
                  f"note=pooled_seeds_overlap_months_not_independent_descriptive_only")
    # extreme months by le8_share (descriptive listing)
    for _, r in mact.nlargest(5, 'le8_share').iterrows():
        print(f"MONTHEX1245 side=le8_high month={r.month} gate_open={int(r.gate_open)} raw_mean={r.raw_mean:.4f} "
              f"le8_share={r.le8_share:.4f} picks={int(r.picks)} distinct={int(r.distinct)} HHI={r.hhi:.4f} "
              f"max_share={r.max_share:.4f} repeat_share={r.repeat_share:.4f}")
    for _, r in mact.nsmallest(5, 'le8_share').iterrows():
        print(f"MONTHEX1245 side=le8_low month={r.month} gate_open={int(r.gate_open)} raw_mean={r.raw_mean:.4f} "
              f"le8_share={r.le8_share:.4f} picks={int(r.picks)} distinct={int(r.distinct)} HHI={r.hhi:.4f} "
              f"max_share={r.max_share:.4f} repeat_share={r.repeat_share:.4f}")

    daily.to_csv(os.path.join(here, "pool_daily.csv"), index=False, float_format="%.6f")
    ydf.to_csv(os.path.join(here, "pool_yearly.csv"), index=False, float_format="%.6f")
    sdf.to_csv(os.path.join(here, "seed_concentration.csv"), index=False, float_format="%.6f")
    pd.DataFrame(bucket_rows).to_csv(os.path.join(here, "bucket_concentration.csv"), index=False, float_format="%.6f")
    mdf.to_csv(os.path.join(here, "monthly_concentration.csv"), index=False, float_format="%.6f")
    print(f"CSV1245 wrote pool_daily.csv rows={len(daily)} pool_yearly.csv rows={len(ydf)} "
          f"seed_concentration.csv rows={len(sdf)} bucket_concentration.csv rows={len(bucket_rows)} "
          f"monthly_concentration.csv rows={len(mdf)}")
    print("TRIALS1245 trials=1; descriptive pool-size/concentration only, 0 new parameters, 0 search, "
          "no rule/filter/weight change; eps filter frozen 1132, engine 981 via 1235, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1245 raw pool counts maskA&eps at signal day regardless of entry-day tradability; "
          "exec/cl additionally require traded[t] & ~luS[t] and cl excludes held (seed-dependent slot state), "
          "so gate-open raw distribution and actual selection-event distribution are different populations; "
          "30 seeds share the same pool and overlap, pooled pick counts/HHI/correlations are not independent "
          "samples and month/year correlations (n_months as printed, n_years=6, 2026 partial) are descriptive "
          "association only, not causal and not a filter basis; repeat_share depends on pick order within seed; "
          "fin PIT pubDate<=t-1 same-day timing unverified; 2026-12-09..11 isST placeholder/amount NaN "
          "unverified; delisted final-crash and slippage beyond fixed cost unverified. "
          "Descriptive only, no filter, paper only, no orders.")
    print("DONE1245")

if __name__ == "__main__":
    main()
