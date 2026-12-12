#!/usr/bin/env python3
"""1263 cold-pool (maskA v2, no eps) amt20 tercile stratification, descriptive only.
Frozen: main-board 3446 incl delisted, PIT isST excl, price>=3, listed>=120d,
bad60==0; elig r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2 (maskA, 62);
gate main-board EW>MA20 judged t-1, entry t close, 8 slots hold10 close sell,
sealed limit-up excl / limit-down & suspension defer, pool>free slots random
pick (981 run_cold). Window 2021-01-04..2026-12-11, 30 seeds, costs
0.25/0.5/1%. Panel 942 ext (2026-12-09..11 isST placeholder False, amount
missing, unverified). amt20 = engine caliber: 20d mean of Cf*V on traded days
(0 else); V in lots so approx yuan = 100*engine value (median amt/(C*V)=100.12
checked separately; report in wan-yuan approx = engine/100).
Stratification: selected closed trades by signal-day (t-1) amt20, tercile
thresholds from pooled selected sample across 30 seeds (ex-post descriptive,
must not be used as a filter). Per-seed layer stats, median across seeds.
t = per-trade net mean/(sd/sqrt(n)); overlapping holdings not independent,
t descriptive only. Contribution share = sum(entcap*(gross-0.005)) layer /
total per seed. 0 new parameters, no search. Paper only, no orders. Offline."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, mdd, stats, weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(5,10,25,33.333,50,66.667,75,90,95)):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return np.percentile(v, list(ps))
def fmtq(v):  # engine units -> wan yuan approx
    return " ".join(f"p{p:g}={x/100:.1f}" for p, x in zip((5,10,25,33.333,50,66.667,75,90,95), q(v)))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)}")
    # amt20 exact engine caliber (981 Panel.build)
    AMTc = np.where(p.traded, p.Cf*np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy()
    amt20[20:] = cs[20:] - cs[:-20]; amt20 = amt20/20
    # same-day elig amt20 percentile (for context), signal days only
    pa = np.full_like(amt20, np.nan)
    for t in range(a-1, b):
        idx = np.where(p.elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(amt20[t, idx])); pa[t, idx] = (o+0.5)/len(idx)

    def run_cold_meta(cost, seed):
        """981 run_cold verbatim + metadata (amt20 at signal day ent-1, pool, free)."""
        rng = np.random.default_rng(seed); K = 8
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
        meta = [None]*K
        eq = np.zeros(b-a+1); trades = []
        for t in range(a, b+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                    r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                    trades.append((ent[j], t, i, float(r), float(entcap[j])) + meta[j]); hold[j] = -1
            if t < b and p.above[t-1]:
                cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
                free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
                cl = [int(i) for i in cand if i not in held]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
                        meta[j] = (float(amt20[t-1, i]), float(pa[t-1, i]), len(cl), len(free))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
            eq[t-a] = v.sum()
        return eq, trades

    # anchor + engine identity
    eq0_orig, tr0_orig = run_cold(p, a, b, 0.005, 0)
    eq0_meta, tr0_meta = run_cold_meta(0.005, 0)
    assert np.array_equal(eq0_orig, eq0_meta), "seed0 eq differs"
    assert [t[:5] for t in tr0_orig] == [t[:5] for t in tr0_meta], "seed0 trades differ"
    print(f"ASSERT1263 meta_engine seed0 eq identical maxdiff={np.max(np.abs(eq0_orig-eq0_meta)):.2e} trades identical n={len(tr0_orig)}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    def curve_stats(name, eqs):
        eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
        roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)])) for y0 in range(2021, 2025)}
        print(f"CURVE1263 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        return eqs

    store = {}; meta_trades = None
    for cost in (0.0025, 0.005, 0.01):
        eqs, ntrs, alltr = [], [], []
        for sd in range(30):
            if cost == 0.005:
                eq, tr = run_cold_meta(cost, sd); alltr.append(tr)
            else:
                eq, tr = run_cold(p, a, b, cost, sd)
            eqs.append(eq); ntrs.append(len(tr))
        store[cost] = curve_stats(f"cold cost={cost:.3%}", eqs)
        print(f"NTR1263 cost={cost:.3%} closed_med={np.median(ntrs):.1f} min={min(ntrs)} max={max(ntrs)} seed0={ntrs[0]}")
        if cost == 0.005: meta_trades = alltr
    term05 = float(np.median(store[0.005][:, -1]))
    print(f"ANCHOR1263 cost=0.500% term_med={term05:.4f} expected~1.9978 diff={term05-1.9978:+.4f} closed_med={np.median([len(t) for t in meta_trades]):.1f} expected~687")
    assert abs(term05 - 1.9978) < 5e-4
    # controls
    print(f"EW1263 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    ew_rets = ew[1:]/ew[:-1]-1
    print("EWYEAR1263 " + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027))
          + f" seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f}"
          + f" weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    eqs_rand = [run_cold(p, a, b, 0.005, sd, rand=True)[0] for sd in range(30)]
    curve_stats("rand_elig cost=0.500%", eqs_rand)

    # ---- stratification ----
    # trade tuple: ent, exit, i, gross, entcap, amt20_sig, pa_sig, pool, free
    pooled_amt = np.array([t[5] for tr in meta_trades for t in tr])
    q1, q2 = np.quantile(pooled_amt, [1/3, 2/3])
    print(f"THRESH1263 pooled_selected n={len(pooled_amt)} q33_engine={q1:.1f} q67_engine={q2:.1f} "
          f"q33_wan={q1/100:.1f} q67_wan={q2/100:.1f} (ex-post terciles of pooled 30-seed selected sample)")
    def layer_of(x): return 0 if x <= q1 else (1 if x <= q2 else 2)
    names = ("low", "mid", "high")
    per_seed = {L: [] for L in range(3)}   # dicts per seed
    diffs = []
    for sd, tr in enumerate(meta_trades):
        tot_contrib = sum(t[4]*(t[3]-0.005) for t in tr)
        tot_eqw = sum(t[3]-0.005 for t in tr)
        row = {}
        for L in range(3):
            sub = [t for t in tr if layer_of(t[5]) == L]
            g = np.array([t[3] for t in sub]); net = g-0.005
            d = dict(n=len(sub), gmean=g.mean(), gmed=np.median(g), netmean=net.mean(),
                     win=(net > 0).mean(),
                     t=net.mean()/(net.std(ddof=1)/np.sqrt(len(net))) if len(net) > 2 and net.std(ddof=1) > 0 else np.nan,
                     contrib=sum(t[4]*(t[3]-0.005) for t in sub)/tot_contrib if tot_contrib != 0 else np.nan,
                     eqwshare=net.sum()/tot_eqw if tot_eqw != 0 else np.nan,
                     amtmed=np.median([t[5] for t in sub])/100, pamed=np.median([t[6] for t in sub]))
            per_seed[L].append(d); row[L] = d
        diffs.append(dict(gmean_hl=row[2]['gmean']-row[0]['gmean'], win_hl=row[2]['win']-row[0]['win'],
                          gmean_ml=row[1]['gmean']-row[0]['gmean'], gmean_hm=row[2]['gmean']-row[1]['gmean']))
    for L in range(3):
        ds = per_seed[L]
        def med(k): return float(np.median([d[k] for d in ds]))
        def pc(k, qq): return float(np.percentile([d[k] for d in ds], qq))
        print(f"LAYER1263 {names[L]} n_med={med('n'):.1f} n_p10={pc('n',10):.1f} n_p90={pc('n',90):.1f} "
              f"amtmed_wan_med={med('amtmed'):.1f} pa_med={med('pamed'):.4f} "
              f"gross_mean_med={med('gmean'):.4f} gross_mean_p10={pc('gmean',10):.4f} gross_mean_p90={pc('gmean',90):.4f} "
              f"gross_med_med={med('gmed'):.4f} net_mean_med={med('netmean'):.4f} win_med={med('win'):.4f} "
              f"win_p10={pc('win',10):.4f} win_p90={pc('win',90):.4f} t_net_med={med('t'):.2f} t_p10={pc('t',10):.2f} t_p90={pc('t',90):.2f} "
              f"contrib_share_med={med('contrib'):.4f} contrib_p10={pc('contrib',10):.4f} contrib_p90={pc('contrib',90):.4f} "
              f"eqw_share_med={med('eqwshare'):.4f}")
    # pooled stacked (repeated across seeds, descriptive)
    alltr = [t for tr in meta_trades for t in tr]
    for L in range(3):
        sub = [t for t in alltr if layer_of(t[5]) == L]
        g = np.array([t[3] for t in sub]); net = g-0.005
        print(f"POOLED1263 {names[L]} n_stacked={len(sub)} gross_mean={g.mean():.4f} gross_med={np.median(g):.4f} "
              f"net_mean={net.mean():.4f} win={(net>0).mean():.4f} "
              f"t_net_stacked={net.mean()/(net.std(ddof=1)/np.sqrt(len(net))):.2f} amt_wan {fmtq([t[5] for t in sub])}")
    g_all = np.array([t[3] for t in alltr])
    print(f"POOLED1263 all n_stacked={len(alltr)} gross_mean={g_all.mean():.4f} gross_med={np.median(g_all):.4f} "
          f"net_mean={g_all.mean()-0.005:.4f} win={(g_all>0.005).mean():.4f}")
    for k in ("gmean_hl", "gmean_ml", "gmean_hm", "win_hl"):
        v = np.array([d[k] for d in diffs])
        print(f"DIFF1263 {k} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
              f"seeds_pos={int((v>0).sum())}/30")
    # yearly layer gross mean (pooled stacked, n per seed avg)
    for y in range(2021, 2027):
        parts = []
        for L in range(3):
            sub = [t for t in alltr if layer_of(t[5]) == L and int(p.days[t[0]][:4]) == y]
            g = np.array([t[3] for t in sub]) if sub else np.array([np.nan])
            parts.append(f"{names[L]}_nseed={len(sub)/30:.1f} {names[L]}_gmean={np.nanmean(g):.4f} {names[L]}_win={(g>0.005).mean():.4f}")
        print(f"YEARLAYER1263 {y} " + " ".join(parts))
    # entry-year counts overall
    print("ENTRYEAR1263 " + " ".join(
        f"{y}={np.median([sum(int(p.days[t[0]][:4])==y for t in tr) for tr in meta_trades]):.1f}" for y in range(2021, 2027)))

    # ---- candidate pool distributions ----
    sig = slice(a-1, b-1)  # signal days a-1..b-2
    mask_cells = amt20[sig][p.maskA[sig]]
    elig_cells = amt20[sig][p.elig[sig]]
    print(f"POOL1263 maskA_all cells={len(mask_cells)} amt_wan {fmtq(mask_cells)} mean_wan={mask_cells.mean()/100:.1f}")
    print(f"POOL1263 elig_all cells={len(elig_cells)} amt_wan {fmtq(elig_cells)} mean_wan={elig_cells.mean()/100:.1f}")
    cand_amt, cand_days, pool_sizes = [], 0, []
    for t in range(a, b):
        if p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            if len(cand):
                cand_days += 1; pool_sizes.append(len(cand)); cand_amt.extend(amt20[t-1, cand].tolist())
    cand_amt = np.array(cand_amt)
    print(f"POOL1263 gateopen_cand cells={len(cand_amt)} days={cand_days} pool_mean={np.mean(pool_sizes):.2f} pool_med={np.median(pool_sizes):.1f} pool_max={max(pool_sizes)} "
          f"amt_wan {fmtq(cand_amt)} mean_wan={cand_amt.mean()/100:.1f}")
    print(f"POOL1263 selected_pooled cells={len(pooled_amt)} amt_wan {fmtq(pooled_amt)} mean_wan={pooled_amt.mean()/100:.1f}")
    pa_sel = np.array([t[6] for t in alltr])
    print(f"POOL1263 selected_pa quantiles " + " ".join(f"p{qq:g}={np.percentile(pa_sel,qq):.4f}" for qq in (5,25,50,75,95))
          + f" frac_pa_le_0.2={(pa_sel<=0.2).mean():.4f}")
    pa_mask = pa[sig][p.maskA[sig]]
    print(f"POOL1263 maskA_pa max={np.nanmax(pa_mask):.4f} med={np.nanmedian(pa_mask):.4f}")
    print("TRIALS1263 trials=1; descriptive amt20 tercile stratification only, 0 new parameters, 0 search, "
          "thresholds ex-post from pooled selected sample, no filter/rule change; maskA frozen (62), engine 981, panel 942 ext; "
          "historical ~15000 param-set selection bias not removed")
    print("NOTE1263 amt20 engine=Cf*V 20d mean (traded else 0), wan-yuan approx=engine/100 (V lots, ratio amt/(C*V) median 100.12, "
          "close-vs-VWAP diff unverified per stock); maskA already requires amt20 elig pct<=0.2 so layers are relative within cold pool; "
          "per-trade t descriptive (overlapping 10d holdings, same-day entries, seeds share history, not independent); "
          "2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness, dividend adjustment, "
          "slippage beyond fixed cost unverified; pseudo-OOS (rule selected knowing 2021-2026). Paper only, no orders, no passing candidate claimed.")
    print("DONE1263")

if __name__ == "__main__":
    main()
