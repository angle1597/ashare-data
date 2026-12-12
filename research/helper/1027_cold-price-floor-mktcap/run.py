#!/usr/bin/env python3
"""1027 cold-pool v2 parameter neighbourhood: price floor 3/4/5 yuan and
market-cap tiers (paper only, no orders).

Frozen cold rule inherited verbatim from helper981 Panel/run_cold (945 P1):
maskA = elig & (pr20>0.6) & (poff60<=0.2) & (pamt20<=0.2); elig = main-board
& traded & listed>=120d & Cf>=3 & PIT non-ST & bad60==0 & finite r20/off60
& amt20>0. Gate above[t-1] (main-board EW > MA20), entry t close, 8 slots,
hold 10d close sell, sealed limit-up excluded at entry, limit-down/suspended
exit deferred. Panel 942 ext 2021-01-04..2026-12-11 (2026-12-09..11 isST
placeholder False, amount/turnover missing, unverified). 30 seeds, costs
0.25%/0.5%/1% roundtrip deducted at exit (engine convention).

Variants (trials=6 configurations: 1 baseline replication + 5 neighbourhood;
3 cost tiers are reporting tiers, not searched parameters):
  base_p3   : maskA as frozen (Cf>=3 inside elig)
  price4    : maskA & (Cf>=4) applied at candidate layer, i.e. Cf[t-1]>=4
  price5    : maskA & (Cf>=5) at candidate layer, Cf[t-1]>=5
  amt_pa005 : maskA & (pa<=0.05)
  amt_pa0510: maskA & (0.05<pa<=0.10)
  amt_pa1020: maskA & (0.10<pa<=0.20)
Price floors are candidate-layer filters on the frozen maskA: the pr20/poff60/
pamt20 percentiles are NOT recomputed on a Cf>=4/5 elig universe. Recomputing
elig would also shift percentile denominators and thresholds for every stock,
so it is a different rule; it is not run here and numbers must not be mixed.
Market cap: panel npz files contain only O/C/H/L/V/days/syms and isST/amt
(verified by listing keys below); there is no shares-outstanding / market-cap
field, so true market-cap tiers are unverified / not constructible from this
panel. amt tiers above are an amt20 (20d mean of Cf*V, Panel construction;
V unit unverified) percentile proxy pa among elig, NOT market cap.
Neighbourhood is descriptive only: no parameter selection, no pass claim.
Pass bar (for labelling only): 0.5% terminal median>=2, both segments>1,
rolling OOS holds. Offline, local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, summarize, weekly_log, mdd, stats = h.Panel, h.run_cold, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    for f in (f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"):
        d = np.load(f, allow_pickle=False)
        print(f"FIELDS1027 {os.path.basename(f)} keys={sorted(d.files)} mktcap_field=none")
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1027 cold frozen maskA=elig&(pr20>0.6)&(poff60<=0.2)&(pamt20<=0.2), elig incl Cf>=3/PIT non-ST/listed>=120/bad60==0; gate above[t-1], entry t close, 8 slots hold10 close sell, sealed-LU excluded, LD/susp exit deferred; price4/5=candidate-layer Cf[t-1]>=4/5 on frozen maskA, percentiles NOT recomputed on new elig; no mktcap field in panel (keys above), amt tiers=pa percentile proxy of amt20=20d mean Cf*V among elig, NOT mktcap, V unit unverified; 30 seeds paired across variants, costs 0.25/0.5/1% at exit; descriptive neighbourhood, no selection")
    # replicate Panel amt20 + pa exactly (Panel.build local variables)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    amt20 = rsum(AMTc, 20) / 20
    pa = np.full_like(p.C, np.nan)
    for t in range(p.T):
        idx = np.where(p.elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(amt20[t, idx])); pa[t, idx] = (o + 0.5) / len(idx)
    pa_max_maskA = float(np.nanmax(pa[p.maskA]))
    assert pa_max_maskA <= 0.2, pa_max_maskA
    print(f"REPLICA1027 pa_max_on_maskA={pa_max_maskA:.6f} (<=0.2, amt20/pa replication consistent with Panel maskA)")
    maskA0 = p.maskA.copy()
    variants = [
        ("base_p3",    maskA0),
        ("price4",     maskA0 & (p.Cf >= 4)),
        ("price5",     maskA0 & (p.Cf >= 5)),
        ("amt_pa005",  maskA0 & (pa <= 0.05)),
        ("amt_pa0510", maskA0 & (pa > 0.05) & (pa <= 0.10)),
        ("amt_pa1020", maskA0 & (pa > 0.10) & (pa <= 0.20)),
    ]
    # funnel: candidate layer is t-1 for entry t in [a, b-1]; gate above[t-1]
    gate = p.above[a-1:b]
    print(f"FUNNEL1027 elig_mean_per_day={p.elig[a-1:b].sum(1).mean():.2f} gate_open_days={int(gate.sum())}/{len(gate)}")
    for name, mask in variants:
        cnt = mask[a-1:b].sum(1)
        cand = mask[a-1:b]
        print(f"FUNNEL1027 {name} cand_stock_days={int(cand.sum())} mean_per_day={cnt.mean():.2f} "
              f"gateopen_mean_per_day={cnt[gate].mean():.2f} gateopen_days_cand_lt8={int(((cnt<8)&gate).sum())}/{int(gate.sum())} "
              f"distinct_stocks_ever_cand={int((cand.sum(0)>0).sum())} "
              f"Cf_med_cand={np.median(p.Cf[a-1:b][cand]):.2f} amt20_med_cand={np.nanmedian(amt20[a-1:b][cand]):.4e} "
              f"share_of_base_cand={cand.sum()/maskA0[a-1:b].sum():.4f}")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1027 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    store = {}
    for name, mask in variants:
        p.maskA = mask  # same frozen engine; only candidate mask swapped
        for cost in COSTS:
            eqs = []; ntr = []
            for sd in range(30):
                eq, tr = run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntr.append(len(tr))
            eqs = np.array(eqs); store[(name, cost)] = eqs
            tm, t10, t90 = stats(eqs[:, -1])
            print(f"LEG1027 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} ntr_seed0={ntr[0]} ntr_med={np.median(ntr):.1f} "
                  f"seeds_term_gt1={int((eqs[:,-1]>1).sum())}/30 seeds_term_ge2={int((eqs[:,-1]>=2).sum())}/30")
        summarize(f"{name} cost=0.500%", store[(name, 0.005)], dates, ret_yrs, ew_w)
    p.maskA = maskA0
    # baseline reconciliation vs helper1005 cold leg
    base = store[("base_p3", 0.005)]
    base_med = float(np.median(base[:, -1]))
    assert abs(base_med - 1.9978) < 5e-5, base_med
    print(f"ASSERT1027 base_p3 cost=0.500% term_med={base_med:.4f} expected1005=1.9978 p10={np.percentile(base[:,-1],10):.4f} p90={np.percentile(base[:,-1],90):.4f} match=1")
    # paired vs base at 0.5% (same seeds)
    for name, _ in variants[1:]:
        v = store[(name, 0.005)][:, -1]; ratio = v / base[:, -1]
        print(f"PAIRED1027 {name}_vs_base_p3 cost=0.500% term_ratio_med={np.median(ratio):.4f} "
              f"ratio_p10={np.percentile(ratio,10):.4f} ratio_p90={np.percentile(ratio,90):.4f} "
              f"seeds_variant_gt_base={int((v>base[:,-1]).sum())}/30")
    print("TRIALS1027 trials=6 configurations (1 baseline replication + price4 + price5 + 3 amt20-proxy pa bins); cost tiers 0.25/0.5/1% reporting only; neighbourhood descriptive, no parameter selection, no pass claim; hist selection ~15000 param sets (LESSONS) not undone by this scan")
    print("NOTE1027 2026-12-09..11 isST placeholder False, amount/turnover missing, unverified (942); true mktcap tiers unverified/not constructible (no shares/mktcap field), amt pa bins are turnover-amount proxy NOT mktcap; amt bins are slot-starved (gate-open cand/day in FUNNEL lines <<8) so cash drag is part of their numbers; price floors candidate-layer only, elig-percentile recompute not run; delisted final-crash completeness unverified; Cf dividend adjustment unverified; slippage beyond fixed cost unverified; rolling 24m in CURVE lines is median-curve pseudo-OOS (rule selected on full sample), true OOS unverified; Dec2026 partial to 12-11. Paper only, no orders.")
    print("DONE1027")

if __name__ == "__main__":
    main()
