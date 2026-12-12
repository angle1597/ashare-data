#!/usr/bin/env python3
"""1029 cold_A v2 capacity: entry-day amount cap 1%/2%/5% x total capital tiers.

Frozen cold_A selection (maskA/gate/hold10/8 slots) imported from
~/workspace/helper981/run.py (945/949/955 legs via 959/981); panel 942 ext
(cache_full5_v3_ext + bs_aligned_v3_ext) to 2026-12-11; window
2021-01-04..2026-12-11; 30 seeds; costs 0.25%/0.5%/1% roundtrip on invested
part only. 2026-12-09..11 isST placeholder False, amount NaN, unverified (942).

Capacity convention (declared, descriptive grid, no parameter selection):
total initial capital A0 in {1e4,1e5,1e6,1e7,1e8} yuan; 8 slots, slot capital
cap_j is a fraction of initial total (starts 1/8, drifts with slot P&L exactly
as frozen run_cold), so intended buy yuan = cap_j * A0 at entry close.
Buy constraint only: invested yuan <= pct * AMT[entry_day, stock] (panel AMT,
yuan), pct in {1%,2%,5%}; invested fraction f=min(1, pct*AMT/intended),
remainder (1-f) stays as idle cash inside the slot (no redistribution to other
slots/stocks, no later top-up); sell unconstrained (declared: exit liquidity
not modelled, unverified). Missing/non-positive AMT at entry: f=1 (no cap
applied) and counted separately (amt itself unverified on 2026-12-09..11).
Slot MTM = cap_j*((1-f)+f*P_t/P_entry); exit cap_j *= (1-f)+f*(1+r-cost).
Selection/picks identical to frozen run_cold for same seed (rng consumption
unchanged); only f scales exposure. Paper only, no orders. Offline."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log
COSTS = [0.0025, 0.005, 0.01]
CAPITALS = [1e4, 1e5, 1e6, 1e7, 1e8]   # yuan total initial capital
PCTS = [0.01, 0.02, 0.05]              # entry-day AMT cap fractions
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def run_cold_cap(p, a, b, cost, seed, A0, pct):
    """Copy of frozen run_cold (helper981) with ONE change: per-entry invested
    fraction f from the amount cap (see module docstring). Selection, gate,
    hold10, exit deferral, rng use unchanged."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    entcap = [0.0]*K; frac = [1.0]*K
    eq = np.zeros(b-a+1); inv_w = np.zeros(b-a+1); trades = []; entries = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t == b):
                r = p.P[t,i]/p.P[ent[j],i] - 1; f = frac[j]
                cap[j] *= (1-f) + f*(1+r-cost)          # <-- cap change (exit)
                trades.append((ent[j], t, i, float(r), float(entcap[j]), float(f)))
                hold[j] = -1; frac[j] = 1.0
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {x for x in hold if x >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    intended = cap[j]*A0; amt = float(p.AMT[t,i])   # <-- cap change (entry)
                    if np.isfinite(amt) and amt > 0:
                        f = min(1.0, pct*amt/intended); miss = 0
                    else:
                        f = 1.0; miss = 1
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]; frac[j] = f
                    entries.append((t, int(i), float(f), amt, float(intended), miss))
        v = cap.copy(); inv = 0.0
        for j in range(K):
            if hold[j] >= 0:
                ratio = p.P[t,hold[j]]/p.P[ent[j],hold[j]]
                v[j] = cap[j]*((1-frac[j]) + frac[j]*ratio)          # <-- cap change (MTM)
                inv += cap[j]*frac[j]*ratio
        eq[t-a] = v.sum(); inv_w[t-a] = inv/eq[t-a] if eq[t-a] > 0 else 0.0
    return eq, trades, entries, inv_w

def seg_year(eqs, ret_yrs):
    rets = eqs[:,1:]/eqs[:,:-1]-1
    seg = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        seg[nm] = float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))]))
    yrs = {y: float(np.median([np.prod(1+rets[k,ret_yrs==y]) for k in range(len(eqs))])) for y in range(2021,2027)}
    return seg, yrs

def weekly_t(eqs, dates, ew_w):
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:,0]-df.iloc[:,1]).values
        te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
    return float(np.median(ts)), float(np.median(te))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} maskA_days={(p.maskA[a:b+1].sum(1)>0).sum()}")
    print("CONV1029 cold_A frozen (maskA t-1, gate above[t-1], 8 slots hold10 close entry/exit, luS excluded, dnS/suspension defer); "
          "capacity: A0 total initial yuan in {1e4,1e5,1e6,1e7,1e8}, slot intended=cap_j*A0 (cap_j fraction of initial total, drifts), "
          "buy-only cap invested<=pct*AMT[entry] pct in {1%,2%,5%}, f=min(1,pct*AMT/intended), (1-f) idle cash in slot, no redistribution/top-up, "
          "sell unconstrained (declared), cost on invested part only, missing AMT f=1 counted; 30 seeds, costs 0.25/0.5/1%; panel 942 ext (12-09..11 amt NaN unverified)")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1029 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # sanity: pct huge => identical to frozen run_cold, seed 0, 0.5%
    eq0, _ = run_cold(p, a, b, 0.005, 0)
    eqc, _, _, _ = run_cold_cap(p, a, b, 0.005, 0, 1e6, 10.0)
    assert np.max(np.abs(eq0-eqc)) < 1e-12
    print(f"SANITY1029 pct=1000% A0=1e6 seed0 max|eq-cap_eq|={np.max(np.abs(eq0-eqc)):.2e} (cap engine reduces to frozen run_cold)")
    base_med = {}
    for cost in COSTS:
        eqs = []; ntr0 = None; pooled = 0
        for sd in range(30):
            eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); pooled += len(tr)
            if sd == 0: ntr0 = len(tr)
        eqs = np.array(eqs); tm, t10, t90 = stats(eqs[:,-1]); base_med[cost] = tm
        seg, yrs = seg_year(eqs, ret_yrs); wt, we = weekly_t(eqs, dates, ew_w)
        print(f"BASE1029 cold_unconstrained cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021,2027))
              + f" weekly_t_self_med={wt:.2f} vsEW_t_med={we:.2f} ntr_seed0={ntr0} pooled_trades30={pooled}")
    exp = {0.0025: 2.4714, 0.005: 1.9978, 0.01: 1.3029}
    for cost in COSTS:
        assert abs(base_med[cost]-exp[cost]) < 5e-5, (cost, base_med[cost])
    print(f"ASSERT1029 baseline cold term_med 0.25/0.5/1% = {base_med[0.0025]:.4f}/{base_med[0.005]:.4f}/{base_med[0.01]:.4f} "
          f"expected1005=2.4714/1.9978/1.3029 match4dp=1")
    # entry AMT / intended distribution at 0.5% baseline picks (entries, pooled seeds)
    amts = []; caps_frac = []
    for sd in range(30):
        _, _, entries, _ = run_cold_cap(p, a, b, 0.005, sd, 1e4, 0.01)
        amts += [e[3] for e in entries]; caps_frac += [e[4]/1e4 for e in entries]
    amts = np.array(amts); caps_frac = np.array(caps_frac)
    print(f"AMT1029 entries_pooled30={len(amts)} amt_nan={int(np.isnan(amts).sum())} amt_le0={int(np.nansum(amts<=0))} "
          + " ".join(f"amt_p{q}={np.nanpercentile(amts,q):.0f}" for q in (5,10,25,50,75,90))
          + " yuan; " + " ".join(f"slotfrac_p{q}={np.percentile(caps_frac,q):.4f}" for q in (10,50,90,99)))
    for A0 in CAPITALS:
        intended = caps_frac*A0
        print(f"SLOT1029 A0={A0:.0f} intended_yuan_p10={np.percentile(intended,10):.0f} p50={np.percentile(intended,50):.0f} "
              f"p90={np.percentile(intended,90):.0f} vs median_entry_amt_1pct={0.01*np.nanmedian(amts):.0f} 2pct={0.02*np.nanmedian(amts):.0f} 5pct={0.05*np.nanmedian(amts):.0f}")
    for cost in COSTS:
        for A0 in CAPITALS:
            for pct in PCTS:
                eqs = []; fs = []; bind_seed = []; miss = 0; nent = 0; inv_means = []
                for sd in range(30):
                    eq, tr, entries, inv_w = run_cold_cap(p, a, b, cost, sd, A0, pct)
                    eqs.append(eq); inv_means.append(float(inv_w.mean()))
                    f_sd = np.array([e[2] for e in entries]); fs.append(f_sd)
                    bind_seed.append(float((f_sd < 1-1e-12).mean()) if len(f_sd) else 0.0)
                    miss += sum(e[5] for e in entries); nent += len(entries)
                eqs = np.array(eqs); fall = np.concatenate(fs)
                assert (fall >= 0).all() and (fall <= 1).all()
                tm, t10, t90 = stats(eqs[:,-1]); seg, yrs = seg_year(eqs, ret_yrs)
                print(f"CAP1029 A0={A0:.0f} pct={pct:.0%} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                      f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                      f"decay_vs_base={tm/base_med[cost]:.4f} bind_frac_pooled={float((fall<1-1e-12).mean()):.4f} "
                      f"bind_frac_seedmed={float(np.median(bind_seed)):.4f} mean_f={fall.mean():.4f} med_f={np.median(fall):.4f} "
                      f"mean_daily_invested_w={np.median(inv_means):.4f} entries_pooled30={nent} missing_amt_entries={miss}")
                if cost == 0.005:
                    wt, we = weekly_t(eqs, dates, ew_w)
                    print(f"YR1029 A0={A0:.0f} pct={pct:.0%} cost=0.500% "
                          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021,2027))
                          + f" weekly_t_self_med={wt:.2f} vsEW_t_med={we:.2f}")
    print(f"TRIALS1029 grid={len(CAPITALS)} capital tiers x {len(PCTS)} pct tiers = {len(CAPITALS)*len(PCTS)} capacity combos x 3 costs = "
          f"{len(CAPITALS)*len(PCTS)*3} configurations + 3 baseline, 30 seeds each; descriptive capacity grid declared in advance, "
          "no parameter selection / no best-tier claim; frozen cold_A inherited (hist ~15000 param sets selection bias unchanged)")
    print("NOTE1029 buy-only cap, sell liquidity unmodelled unverified; idle cash earns 0, no redistribution/top-up (declared convention, other conventions unverified); "
          "AMT is entry-day full-day amount incl. own hypothetical volume (lookahead in cap denominator: real intraday participation unverified); "
          "2026-12-09..11 amt NaN/isST placeholder unverified (missing_amt_entries counted above); lot-size/100-share rounding not modelled at any A0 (unverified, matters most at 1e4); "
          "price impact beyond participation cap unverified; pooled-seed entry stats not independent (same candidate pool); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "8-slot cold conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1029")

if __name__ == "__main__":
    main()
