#!/usr/bin/env python3
"""1038 paper tracking: last-20-trading-day three-leg signals, T+1 fill
simulation and deviation vs signal-price assumption; descriptive, trials=1.
Engine imported from ~/workspace/helper981/run.py (945/949/955 frozen, zero
new parameters): cold_A maskA candidates at signal day s, gate above[s]
(equal-weight>MA20), entry s+1 close, sealed-limit-up (luS) excluded;
W4 pre-candidate = limit-up s, none s-1, rp60[s]<=0.5, PIT non-ST, price>=3,
confirmed iff open[s+1]/Cf[s] in [0.96,0.97], entry open[s+1], 1wan lot f;
panic trigger nDN[s]>=50, ranked panic_picks(s), entry s+1 close, engine
filter finite C[s+1] and R[s+1]<0.095, first up-to-3 fillable (3 free slots
assumed, no held names: signal-level, slot/seed-pick state NOT simulated).
Signal days = last 20 panel days; s=last day has no T+1 in panel -> pending,
excluded from fill/deviation denominators. Deviation dev=entry_price/Cf[s]-1
(signal-price assumption = buy at signal-day close). Cold/panic f is a
hypothetical 1wan 100-share-lot gauge only (engine legs are fractional);
W4 f is the engine f (f=0 = confirmed but unbuyable at 1wan).
Panel 942 ext to 2026-12-11; 2026-12-09..11 isST placeholder False,
amount/turnover NaN, unverified: any signal/entry day in that range flagged.
Full-window three-leg backbone recomputed (3 costs, 30 seeds) for P2 anchor.
Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events, panic_picks = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events, h.panic_picks
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
UNV = {"2026-12-09", "2026-12-10", "2026-12-11"}
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def lotf(px):
    sh = int(10000 // (px * 100)) * 100
    return sh, (sh * px / 10000 if sh > 0 else 0.0)
def dstat(name, devs, fs):
    d = np.array(devs, float); f = np.array(fs, float)
    if len(d) == 0:
        print(f"DEV1038 {name} n=0"); return
    print(f"DEV1038 {name} n={len(d)} dev_mean={d.mean():.4f} dev_med={np.median(d):.4f} "
          f"dev_p10={np.percentile(d,10):.4f} dev_p90={np.percentile(d,90):.4f} dev_min={d.min():.4f} dev_max={d.max():.4f} "
          f"share_dev_pos={np.mean(d>0):.4f} mean_abs_dev={np.mean(np.abs(d)):.4f} "
          f"f_med={np.median(f):.4f} f_min={f.min():.4f} f0_n={int((f==0).sum())} idle_cash_med={1-np.median(f):.4f}")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1038 last20 signal days, T+1 fill sim signal-level (slots/held/seed-pick not simulated); "
          "cold cand=maskA[s] gate=above[s] entry Cf[s+1] excl luS[s+1]/not-traded; "
          "w4 pre=LU[s]&~LU[s-1]&rp60[s]<=0.5&nonST&px>=3 confirmed open[s+1]/Cf[s] in [0.96,0.97] entry open; "
          "panic nDN[s]>=50 ranked panic_picks(s) entry Cf[s+1] engine filter finiteC&R<0.095 first<=3 fillable (3 free assumed); "
          "dev=entry/Cf[s]-1 vs signal-close assumption; cold/panic f=hypothetical 1wan lot gauge (engine fractional), w4 f=engine; "
          "last signal day pending (no T+1 in panel) excluded from denominators; 2026-12-09..11 unverified flagged unv=1")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1038 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # ---- full-window backbone for P2 anchor (same as 1005) ----
    store = {}
    for cost in COSTS:
        legs = {}; ntr0 = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1038 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net)
        print(f"COMBO1038 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    legs05, combo05 = store[0.005]
    assert abs(np.median(combo05[:, -1]) - 2.6656) < 5e-5
    assert abs(np.median(legs05["cold"][:, -1]) - 1.9978) < 5e-5
    assert abs(np.median(legs05["w4"][:, -1]) - 3.4146) < 5e-5
    assert abs(legs05["panic"][0, -1] - 2.2082) < 5e-5
    assert sum(len(v) for v in by.values()) == 255 and int((p.nDN[a:b] >= 50).sum()) == 79
    print(f"ASSERT1038 backbone_vs1005 combo05={np.median(combo05[:,-1]):.4f} cold05={np.median(legs05['cold'][:,-1]):.4f} w4_05={np.median(legs05['w4'][:,-1]):.4f} panic05={legs05['panic'][0,-1]:.4f} ew={ew[-1]:.4f} w4_signals=255 panic_days=79 match1005")

    # ---- last 20 signal days ----
    sdays = list(range(p.T - 20, p.T))
    print(f"LAST20 {p.days[sdays[0]]}..{p.days[sdays[-1]]} ndays=20 t1_range={p.days[sdays[0]+1]}..{p.days[sdays[-1]]}+pending")
    cold_dev, cold_f, w4_dev, w4_f, pan_dev, pan_f = [], [], [], [], [], []
    cold_unv, w4_unv, pan_unv = [], [], []
    cold_cand_tot = cold_gateopen_cand = cold_fill = cold_lu = cold_nottr = cold_gateclosed_cand = cold_pending_cand = 0
    w4_pre_tot = w4_conf = w4_low = w4_high = w4_noopen = w4_pending_pre = 0
    w4_pre_ratios = []
    pan_trig = pan_fill = pan_skip_examined = pan_pending_trig = 0
    gate_open_days = 0
    for s in sdays:
        t = s + 1; has_t1 = t < p.T
        unv = int(p.days[s] in UNV or (has_t1 and p.days[t] in UNV))
        # cold
        cand = np.where(p.maskA[s])[0]; gate = bool(p.above[s])
        gate_open_days += gate; cold_cand_tot += len(cand)
        c_fill = c_lu = c_nottr = 0
        if not has_t1:
            cold_pending_cand += len(cand)
        elif not gate:
            cold_gateclosed_cand += len(cand)
        else:
            cold_gateopen_cand += len(cand)
            for i in cand:
                if not p.traded[t, i]: c_nottr += 1; continue
                if p.luS[t, i]: c_lu += 1; continue
                px = float(p.Cf[t, i]); sh, f = lotf(px)
                cold_dev.append(px / float(p.Cf[s, i]) - 1); cold_f.append(f); cold_unv.append(unv); c_fill += 1
                print(f"FILL1038 cold signal={p.days[s]} entry={p.days[t]} sym={p.syms[i]} signal_close={p.Cf[s,i]:.4f} entry_close={px:.4f} dev={cold_dev[-1]:.4f} shares1wan={sh} f={f:.4f} unv={unv}")
            cold_fill += c_fill; cold_lu += c_lu; cold_nottr += c_nottr
        # w4
        pre = np.where(p.LU[s] & ~p.LU[s-1] & p.main & p.valid[s] & ~p.ISST[s]
                       & (p.Cf[s] >= 3) & np.isfinite(p.rp60[s]) & (p.rp60[s] <= 0.5))[0]
        w_conf = w_low = w_high = w_no = 0
        if not has_t1:
            w4_pending_pre += len(pre)
        else:
            w4_pre_tot += len(pre)
            for i in pre:
                if not np.isfinite(p.O[t, i]) or p.O[t, i] <= 0: w_no += 1; continue
                ratio = float(p.O[t, i] / p.Cf[s, i]); w4_pre_ratios.append(ratio)
                if ratio < 0.96: w_low += 1; continue
                if ratio > 0.97: w_high += 1; continue
                px = float(p.O[t, i]); sh, f = lotf(px)
                w4_dev.append(ratio - 1); w4_f.append(f); w4_unv.append(unv); w_conf += 1
                print(f"FILL1038 w4 signal={p.days[s]} entry={p.days[t]} sym={p.syms[i]} signal_close={p.Cf[s,i]:.4f} entry_open={px:.4f} open_ratio={ratio:.4f} dev={ratio-1:.4f} rp60={p.rp60[s,i]:.4f} shares1wan={sh} f={f:.4f} unv={unv}")
            w4_conf += w_conf; w4_low += w_low; w4_high += w_high; w4_noopen += w_no
        # panic
        trig = int(p.nDN[s] >= 50); p_fill = p_skip = 0
        if trig and not has_t1:
            pan_pending_trig += 1
        elif trig:
            pan_trig += 1
            for i in panic_picks(p, s):
                if p_fill >= 3: break
                if not (np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095):
                    p_skip += 1
                    print(f"SKIP1038 panic signal={p.days[s]} entry={p.days[t]} sym={p.syms[i]} reason={'no_close' if not np.isfinite(p.C[t,i]) else 'R>=0.095'} R_t1={p.R[t,i]:.4f} unv={unv}")
                    continue
                px = float(p.Cf[t, i]); sh, f = lotf(px)
                pan_dev.append(px / float(p.Cf[s, i]) - 1); pan_f.append(f); pan_unv.append(unv); p_fill += 1
                print(f"FILL1038 panic signal={p.days[s]} entry={p.days[t]} sym={p.syms[i]} signal_close={p.Cf[s,i]:.4f} entry_close={px:.4f} dev={pan_dev[-1]:.4f} shares1wan={sh} f={f:.4f} unv={unv}")
            pan_fill += p_fill; pan_skip_examined += p_skip
        print(f"DAY1038 signal={p.days[s]} t1={p.days[t] if has_t1 else 'pending'} cold_cand={len(cand)} gate={int(gate)} cold_fill={c_fill} cold_luS_excl={c_lu} cold_nottraded={c_nottr} "
              f"w4_pre={len(pre)} w4_confirmed={w_conf} w4_open_low={w_low} w4_open_high={w_high} w4_noopen={w_no} "
              f"panic_nDN={int(p.nDN[s])} panic_trig={trig} panic_fill={p_fill} panic_skip_examined={p_skip} unv={unv}")
    # cross-check w4 confirmed vs engine events (entry day in t1 range, signal in last20 excl last)
    eng = sum(len(by.get(s + 1, [])) for s in sdays[:-1])
    assert eng == w4_conf, (eng, w4_conf)
    print(f"SUM1038 cold cand_total20={cold_cand_tot} gate_open_days={gate_open_days}/20 gateopen_cand_with_t1={cold_gateopen_cand} fill={cold_fill} luS_excl={cold_lu} nottraded={cold_nottr} gateclosed_cand_with_t1={cold_gateclosed_cand} pending_cand_lastday={cold_pending_cand} "
          f"buy_not_in_gateopen={(cold_lu+cold_nottr)}/{cold_gateopen_cand} buy_not_in_all_cand_with_t1={(cold_gateclosed_cand+cold_lu+cold_nottr)}/{cold_cand_tot-cold_pending_cand}")
    print(f"SUM1038 w4 pre_with_t1={w4_pre_tot} confirmed={w4_conf} open_below0.96={w4_low} open_above0.97={w4_high} noopen={w4_noopen} pending_pre_lastday={w4_pending_pre} "
          f"confirm_rate={w4_conf}/{w4_pre_tot}={w4_conf/w4_pre_tot:.4f} buy_not_in_pre={(w4_pre_tot-w4_conf)}/{w4_pre_tot}={(w4_pre_tot-w4_conf)/w4_pre_tot:.4f} engine_events_crosscheck={eng}")
    if w4_pre_ratios:
        r = np.array(w4_pre_ratios)
        print(f"W4PRE1038 open_ratio_all_pre n={len(r)} med={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f} min={r.min():.4f} max={r.max():.4f} share_in_band={np.mean((r>=0.96)&(r<=0.97)):.4f} share_below={np.mean(r<0.96):.4f} share_above={np.mean(r>0.97):.4f}")
    print(f"SUM1038 panic trig_with_t1={pan_trig} fill={pan_fill} skip_examined_before_3fills={pan_skip_examined} pending_trig_lastday={pan_pending_trig} fills_per_trig={pan_fill}/{pan_trig}")
    dstat("cold_fill", cold_dev, cold_f); dstat("w4_confirmed", w4_dev, w4_f); dstat("panic_fill", pan_dev, pan_f)
    for nm, dv, fv, uv in (("cold_fill_verified_only", cold_dev, cold_f, cold_unv),
                           ("w4_confirmed_verified_only", w4_dev, w4_f, w4_unv),
                           ("panic_fill_verified_only", pan_dev, pan_f, pan_unv)):
        idx = [k for k, u in enumerate(uv) if not u]
        dstat(nm, [dv[k] for k in idx], [fv[k] for k in idx])
        print(f"UNV1038 {nm} unverified_fills={len(uv)-len(idx)}/{len(uv)}")
    print("TRIALS1038 trials=1; descriptive last-20-day signal/T+1-fill/deviation only, 0 new parameters, 0 search, no extrapolation, no pass claim; engine 981 inherited 945/949/955, panel 942 ext; hist ~15000 param sets selection bias unchanged")
    print("NOTE1038 signal-level sim: cold 8-slot/held/seed choice, W4 single-ticket/holding block, panic slot occupancy/held names not simulated, so fill counts are candidate-level (panic assumes 3 free slots), not portfolio trades; "
          "dev vs signal-close is not a return (no exit, no cost); W4 dev in [-0.04,-0.03] by rule construction; cold/panic dev = T+1 close move; "
          "2026-12-09..11 isST placeholder False/amount-turnover NaN unverified (942) - rows unv=1 and any count touching those days unverified; "
          "sealed-limit-up queue fill, auction/slippage beyond panel prices unverified; Cf dividend adjustment unverified. Paper only, no orders.")
    print("DONE1038")

if __name__ == "__main__":
    main()
