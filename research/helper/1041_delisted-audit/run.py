#!/usr/bin/env python3
"""1041 delisted-stock handling audit (paper only, no orders, trials=1).

Offline panel audit only: reads ~/workspace/helper942 two npz
(cache_full5_v3_ext.npz + bs_aligned_v3_ext.npz), imports engine/Panel from
~/workspace/helper981/run.py. No network, no external delisting list;
external truth (true delisting vs long suspension vs merger absorption vs
code change) is UNVERIFIED and stated as such.

Suspected-delisted definition (declared, not searched): main-board symbol
(panel is all main-board prefixes), at least one traded day
(traded = finite close & volume>0, engine definition), last traded day
< 2026-12-11 (panel end) and no traded day after it. This cannot separate
delisting from long suspension / merger / recent halt; gap-to-panel-end
tiers are reported instead of a claim. Sample: 10 names drawn without
replacement from the suspected set, numpy default_rng(1041), in draw order.

Per sampled name: last-20-traded-day close/volume path, last price, last-day
return, 20/60-traded-day returns, limit-down-style ending (last return
<= -9.5%, or <= -4.5% if PIT isST that day; count of such days in last
20/5 traded days with close at low), frozen-quote tail after last trade
(finite close, no volume), EW weight at exit, cold eligibility/maskA in
last 60 calendar days, whether cold 30-seed trades ever held it.

Cf forward-fill impact: engine Cf freezes at last finite close forever
(R=0 after); EW (mret) drops non-traded names, so any post-last-trade
decline to terminal value is missing from EW. Scenario arithmetic
(declared, not an estimate): if each suspected name instead fell to
recovery fraction rho of last price the day after its last trade, EW
factor multiplier = prod(1-(1-rho)/N_traded(last day)). rho=0 is an upper
bound on optimism, rho=0.5 a milder scenario; mergers/OTC recovery make
true bias smaller, magnitude unverified. Cold leg: direct check of
30-seed 0.5% trades for exits after a name's last traded day (frozen Cf/P).
Baseline P2 terminals are copied from helper1005 report (not recomputed
except 0.5% EW/legs/combo asserted here)."""
import os, hashlib, warnings, importlib.util, collections
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine_attr, mdd, stats = h.combine_attr, h.mdd, h.stats
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(x, ps=(0, 10, 25, 50, 75, 90, 100)):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return " ".join(f"p{p}={np.percentile(x, p):.4f}" for p in ps) if len(x) else "n=0"

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
    print("CONV1041 suspected=main & >=1 traded day (finite C & V>0) & last traded <2026-12-11 & none after; "
          "cannot separate delisting/long-suspension/merger/code-change offline, external truth UNVERIFIED, gap tiers reported; "
          "sample10=default_rng(1041) choice without replacement from suspected in symbol order, draw order kept; "
          "r20/r60 over traded days (close vs 20/60 traded days earlier); limit-down-style: ret<=-0.095 or (isST & ret<=-0.045), "
          "counted with close<=low*1.001; V unit derived amt/(C*V)~100 => V in lots(100sh), reported wan-lots; "
          "EW scenario multiplier=prod(1-(1-rho)/Ntraded(last day)), rho=recovery fraction of last price, scenario not estimate; trials=1")
    # volume unit check
    m = p.traded & np.isfinite(p.AMT) & (p.AMT > 0)
    ratio = (p.AMT[m] / (p.C[m] * p.V[m]))
    print(f"VUNIT amt/(C*V) median={np.median(ratio):.2f} p10={np.percentile(ratio,10):.2f} p90={np.percentile(ratio,90):.2f} n={int(m.sum())}")
    # last/first traded
    last = np.full(p.N, -1); first = np.full(p.N, -1); ntr = p.traded.sum(0)
    for i in range(p.N):
        idx = np.where(p.traded[:, i])[0]
        if len(idx): first[i], last[i] = idx[0], idx[-1]
    never = np.where(last < 0)[0]
    never_finite = [i for i in never if np.isfinite(p.C[:, i]).any()]
    sus = np.array([i for i in range(p.N) if p.main[i] and 0 <= last[i] < p.T - 1])
    gap = (p.T - 1) - last[sus]
    print(f"COUNT1041 universe={p.N} main={int(p.main.sum())} traded_final_day={int(p.traded[-1].sum())} "
          f"never_traded={len(never)} never_but_finiteC={len(never_finite)} suspected={len(sus)} "
          f"suspected_in_window_last>=2021-01-04={int((last[sus]>=a).sum())}")
    for i in never_finite:
        idx = np.where(np.isfinite(p.C[:, i]))[0]
        print(f"NEVER1041 {p.syms[i]} finiteC {p.days[idx[0]]}..{p.days[idx[-1]]} n={len(idx)} C={p.C[idx[0],i]:.2f}..{p.C[idx[-1],i]:.2f} Vfinite={int(np.isfinite(p.V[:,i]).sum())} Vpos={int((np.nan_to_num(p.V[:,i])>0).sum())} isSTdays={int(p.ISST[:,i].sum())}")
    print("BYYEAR1041 " + " ".join(f"{y}={c}" for y, c in sorted(collections.Counter(p.days[last[i]][:4] for i in sus).items())))
    for lo, hi, nm in [(1, 59, "gap1-59"), (60, 249, "gap60-249"), (250, 10**9, "gap>=250")]:
        print(f"GAP1041 {nm} n={int(((gap>=lo)&(gap<=hi)).sum())}")
    print(f"GAPQ1041 gap_trading_days {q(gap)}")
    lp = np.array([p.C[last[i], i] for i in sus]); st = np.array([p.ISST[last[i], i] for i in sus])
    tail = np.array([int(np.isfinite(p.C[last[i]+1:, i]).sum()) for i in sus])
    print(f"LASTPX1041 {q(lp)} lt1={int((lp<1).sum())} 1to3={int(((lp>=1)&(lp<3)).sum())} ge3={int((lp>=3).sum())} "
          f"isST_last={int(st.sum())} nonST_last={int((~st).sum())} ge3_nonST={int(((lp>=3)&(~st)).sum())}")
    print(f"TAIL1041 frozen_finiteC_after_last n={int((tail>0).sum())} of_suspected={len(sus)} tail_len_q {q(tail[tail>0])} "
          f"tail_and_isSTlast={int(((tail>0)&st).sum())} tail_and_nonST={int(((tail>0)&(~st)).sum())} "
          f"isSTlast_no_tail={int(((tail==0)&st).sum())}")
    # population path stats
    lastret, r20, r60, vr, span20, ld20, ld_end = [], [], [], [], [], [], []
    for i in sus:
        tr = np.where(p.traded[:last[i]+1, i])[0]
        rets = p.C[tr[1:], i] / p.C[tr[:-1], i] - 1
        lastret.append(rets[-1])
        if len(tr) > 20: r20.append(p.C[last[i], i] / p.C[tr[-21], i] - 1)
        if len(tr) > 60: r60.append(p.C[last[i], i] / p.C[tr[-61], i] - 1)
        if len(tr) >= 80: vr.append(np.median(p.V[tr[-20:], i]) / np.median(p.V[tr[-80:-20], i]))
        if len(tr) >= 20: span20.append(tr[-1] - tr[-20] + 1)
        thr = np.where(p.ISST[tr[1:], i], -0.045, -0.095)
        ld = (rets <= thr) & (p.C[tr[1:], i] <= np.nan_to_num(p.L[tr[1:], i], nan=1e18) * 1.001)
        ld20.append(int(ld[-20:].sum())); ld_end.append(bool(ld[-1]))
    print(f"POP1041 lastret n={len(lastret)} {q(lastret)} mean={np.mean(lastret):.4f}")
    print(f"POP1041 r20traded n={len(r20)} {q(r20)} mean={np.mean(r20):.4f}")
    print(f"POP1041 r60traded n={len(r60)} {q(r60)} mean={np.mean(r60):.4f} share_r60<=-0.5={np.mean(np.array(r60)<=-0.5):.4f}")
    print(f"POP1041 vol20med/prior60med n={len(vr)} {q(vr)}")
    print(f"POP1041 span_last20traded_calendardays n={len(span20)} {q(span20)}")
    print(f"POP1041 limitdown_days_last20 {q(ld20)} share_lastday_limitdownstyle={np.mean(ld_end):.4f} n_lastday_ld={int(np.sum(ld_end))}")
    for nm, sel in [("STlast", st), ("nonSTlast", ~st)]:
        idx = sus[sel]
        lr = [p.C[last[i], i] / p.C[np.where(p.traded[:last[i]+1, i])[0][-2], i] - 1 for i in idx]
        r6 = [p.C[last[i], i] / p.C[np.where(p.traded[:last[i]+1, i])[0][-61], i] - 1
              for i in idx if len(np.where(p.traded[:last[i]+1, i])[0]) > 60]
        print(f"POP1041 {nm} n={len(idx)} lastpx_med={np.median([p.C[last[i],i] for i in idx]):.4f} "
              f"lastret_med={np.median(lr):.4f} r60_med={np.median(r6):.4f} r60_n={len(r6)}")
    # bad-return clipping in last 60 traded
    bad = tot = 0
    for i in sus:
        tr = np.where(p.traded[:last[i]+1, i])[0][-61:]
        r = p.C[tr[1:], i] / p.C[tr[:-1], i] - 1; bad += int((np.abs(r) > 0.25).sum()); tot += len(r)
    print(f"BAD1041 |ret|>0.25 in last60 traded intervals {bad}/{tot} (engine Rc clips these to 0 in P/EW)")
    # EW baseline + scenarios
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    print(f"EW1041 term={ew[-1]:.4f} mdd={mdd(ew):.4f} expected1005 term1.3572 mdd-0.3080")
    assert abs(ew[-1] - 1.3572) < 5e-5
    Ntr = p.traded.sum(1)
    def scen(name, idx):
        idx = [i for i in idx if last[i] >= a]
        s = sum(1.0 / Ntr[last[i]] for i in idx)
        f0 = float(np.prod([1 - 1.0 / Ntr[last[i]] for i in idx])) if idx else 1.0
        f5 = float(np.prod([1 - 0.5 / Ntr[last[i]] for i in idx])) if idx else 1.0
        print(f"SCEN1041 {name} n={len(idx)} sum1/N={s:.5f} mult_rho0={f0:.5f} mult_rho0.5={f5:.5f} "
              f"ew_term_rho0={ew[-1]*f0:.4f} ew_term_rho0.5={ew[-1]*f5:.4f}")
        return f0, f5
    scen("all_suspected_in_window", sus)
    scen("gap>=60", [i for i in sus if (p.T-1-last[i]) >= 60])
    scen("gap>=250", [i for i in sus if (p.T-1-last[i]) >= 250])
    scen("lastpx<3", [i for i in sus if p.C[last[i], i] < 3])
    scen("lastpx<1", [i for i in sus if p.C[last[i], i] < 1])
    scen("isST_last", [i for i in sus if p.ISST[last[i], i]])
    scen("lastpx>=3_nonST", [i for i in sus if p.C[last[i], i] >= 3 and not p.ISST[last[i], i]])
    # cold eligibility near exit, population
    elig60 = mask60 = 0
    for i in sus:
        lo = max(0, last[i] - 59)
        elig60 += int(p.elig[lo:last[i]+1, i].any()); mask60 += int(p.maskA[lo:last[i]+1, i].any())
    print(f"COLD1041 suspected_ever_elig_last60cal={elig60}/{len(sus)} ever_maskA_last60cal={mask60}/{len(sus)}")
    # legs at 0.5% only: assert baseline + frozen-exit check
    by = w4_events(p, a, b); cost = 0.005; legs = {}; legs_tr = {}
    for leg in ("cold", "w4", "panic"):
        seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []; trs_all = []
        for sd in seeds:
            if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
            elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
            else: eq, tr, _ = run_panic(p, a, b, cost, sd)
            eqs.append(eq); trs_all.append(tr)
        legs[leg] = np.array(eqs); legs_tr[leg] = trs_all
        print(f"LEG1041 {leg} cost=0.500% term_med={np.median(legs[leg][:,-1]):.4f} ntr_seed0={len(trs_all[0])}")
    eqs_net = []
    for sd in range(30):
        lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                       legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                       legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
        eqs_net.append(combine_attr(lr, dates, cost)[0])
    combo_med = float(np.median(np.array(eqs_net)[:, -1]))
    print(f"COMBO1041 eq3net cost=0.500% term_med={combo_med:.4f} expected1005 2.6656")
    assert abs(combo_med - 2.6656) < 5e-5 and abs(np.median(legs['cold'][:, -1]) - 1.9978) < 5e-5
    assert abs(np.median(legs['w4'][:, -1]) - 3.4146) < 5e-5 and abs(legs['panic'][0, -1] - 2.2082) < 5e-5
    print("BASELINE1041 copied_from_1005_not_recomputed_except_0.5pct_asserted: combo_costs_0.25/0.5/1=3.3397/2.6656/1.6991 "
          "cold=2.4714/1.9978/1.3029 w4=4.8644/3.4146/1.6782 panic=2.4369/2.2082/1.8118 ew=1.3572")
    sus_set = set(int(i) for i in sus)
    for leg in ("cold", "w4", "panic"):
        ntr_all = n_sus = n_frozen_exit = n_exit_after_last = 0; frozen_ex = []
        for trs in legs_tr[leg]:
            for tr in trs:
                en, x, i = tr[0], tr[1], tr[2]; ntr_all += 1
                if i in sus_set: n_sus += 1
                if last[i] < x:  # exit booked after name's last traded day: Cf/P frozen
                    n_exit_after_last += 1
                    if len(frozen_ex) < 5: frozen_ex.append(f"{p.syms[i]} entry={p.days[en]} exit={p.days[x]} lasttraded={p.days[last[i]]} r={tr[3]:.4f}")
        print(f"FROZEN1041 {leg} trades_pooled={ntr_all} trades_in_suspected={n_sus} exits_after_last_traded={n_exit_after_last} "
              + ("examples=" + ";".join(frozen_ex) if frozen_ex else "examples=none"))
    cold_held = collections.Counter()
    for trs in legs_tr["cold"]:
        for tr in trs: cold_held[tr[2]] += 1
    # sample 10
    rng = np.random.default_rng(1041)
    pick = rng.choice(sus, size=10, replace=False)
    print("SAMPLE1041 seed=1041 draw_order=" + ",".join(p.syms[i] for i in pick))
    for k, i in enumerate(pick):
        tr = np.where(p.traded[:last[i]+1, i])[0]
        rets = p.C[tr[1:], i] / p.C[tr[:-1], i] - 1
        thr = np.where(p.ISST[tr[1:], i], -0.045, -0.095)
        ld = (rets <= thr) & (p.C[tr[1:], i] <= np.nan_to_num(p.L[tr[1:], i], nan=1e18) * 1.001)
        lo = max(0, last[i] - 59)
        r20v = p.C[last[i], i] / p.C[tr[-21], i] - 1 if len(tr) > 20 else float('nan')
        r60v = p.C[last[i], i] / p.C[tr[-61], i] - 1 if len(tr) > 60 else float('nan')
        v20 = np.median(p.V[tr[-20:], i]); vprior = np.median(p.V[tr[-80:-20], i]) if len(tr) >= 80 else float('nan')
        tailn = int(np.isfinite(p.C[last[i]+1:, i]).sum())
        print(f"ONE1041 #{k+1} {p.syms[i]} first={p.days[first[i]]} last={p.days[last[i]]} gap_to_end={(p.T-1)-int(last[i])} "
              f"ntraded={int(ntr[i])} isST_last={bool(p.ISST[last[i],i])} lastpx={p.C[last[i],i]:.4f} lastret={rets[-1]:.4f} "
              f"r20={r20v:.4f} r60={r60v:.4f} ld_lastday={bool(ld[-1])} ld_last5={int(ld[-5:].sum())} ld_last20={int(ld[-20:].sum())} "
              f"span20={int(tr[-1]-tr[-20]+1)} tail_frozen_days={tailn} ew_weight_at_exit={1.0/Ntr[last[i]]:.6f} Ntr_exit={int(Ntr[last[i]])} "
              f"elig_last60cal={bool(p.elig[lo:last[i]+1,i].any())} maskA_last60cal={bool(p.maskA[lo:last[i]+1,i].any())} "
              f"cold_trades_pooled30={int(cold_held.get(i,0))} vol_last_wanlots={p.V[last[i],i]/1e4:.2f} "
              f"vol20med_wanlots={v20/1e4:.2f} vol_prior60med_wanlots={vprior/1e4:.2f} vol_ratio={v20/vprior:.4f}")
        closes = ",".join(f"{p.C[t,i]:.2f}" for t in tr[-20:])
        vols = ",".join(f"{p.V[t,i]/1e4:.1f}" for t in tr[-20:])
        dts = ",".join(p.days[t][5:] for t in tr[-20:])
        print(f"PATH1041 {p.syms[i]} dates20={dts}")
        print(f"PATH1041 {p.syms[i]} closes20={closes}")
        print(f"PATH1041 {p.syms[i]} vol_wanlots20={vols}")
    print("NOTE1041 external delisting truth UNVERIFIED (offline, no external list checked); suspected set mixes delisting, "
          "long suspension, merger absorption, code change, recent halt; post-last-trade terminal/OTC recovery UNVERIFIED; "
          "frozen tail = finite close & no volume, whether delisting-consolidation trades are missing from panel UNVERIFIED; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment unverified; "
          "EW scenario is arithmetic upper bound, not an estimate; combo needs 3 sleeves, conflicts single-stock decision, research only. Paper only, no orders.")
    print("TRIALS1041 trials=1; audit only, 0 new parameters, 0 search, sample seed fixed 1041; engine imported 981, panel 942 two npz")
    print("DONE1041")

if __name__ == "__main__":
    main()
