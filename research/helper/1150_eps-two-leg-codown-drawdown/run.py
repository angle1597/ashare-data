#!/usr/bin/env python3
"""1150 eps two-leg drawdown co-down-day composition (descriptive, trials=1).
Question (1137 leftover): eps-cold leg alone MDD med -0.1923 vs orig cold
-0.2458 (0.5% cost), yet eps two-leg combo MDD med -0.2332 is DEEPER than
orig two-leg -0.2286. Why did the leg-level drawdown improvement not
transmit to the combo? Timing attribution only, no rule change/search.
Convention = 1137/1142/1145 verbatim: eps-cold (maskA & PIT epsTTM>0,
pubDate<=signal t-1) + panic, sleeve 1/2 each, monthly rebalance at prior
close first trading day, drift intra-month, rebalance cost tau*c; orig
two-leg = orig cold + panic same. 30 paired seeds (cold-variant s + panic
deterministic). Window 2021-01-04..2026-12-11, panel 942 ext.
New computation (definitions fixed here, not searched):
- Deep-drawdown segment = per-seed max-drawdown peak->trough segment of
  the combo curve (trough=argmin eq/runmax-1, peak=argmax eq up to trough;
  segment return-days = peak..trough-1, dated dates[peak+1..trough]).
- Co-down day = cold-leg daily simple return <0 AND panic-leg <0 (leg
  curves net of leg trade costs). Four classes: both<0 / cold-only<0 /
  panic-only<0 / both>=0.
- Exact log attribution per day: combo log ret = log(1-tau*c if rebal)
  + log(1+r), r=w_c*r_c+w_p*r_p with drift weights w from combine_k
  arithmetic; leg log contrib = log(1+r)*(w_leg*r_leg)/r (0 if r=0).
  Segment sums asserted = log(eq[trough]/eq[peak]).
- Counterpart check: in eps-combo segment, eps-cold factor vs orig-cold
  factor (same seed, same dates), and vice versa; own-leg MDD segments
  and their overlap with combo segment; co-down share inside vs outside
  segment vs full window.
Anchors asserted 4dp: eps-two 2.5198/2.1780/1.6293, orig-two
2.5765/2.2019/1.6043, eps-cold leg 2.3912/1.9868/1.3652, 0.5% MDD med
eps-two -0.2332 / orig-two -0.2286 / eps-cold -0.1923 / orig cold -0.2458
/ panic -0.3672, random two-leg 0.5% 1.1660 (1134/1137).
Offline, paper only, no orders. Requires pyarrow (/tmp/pylibs auto)."""
import os, sys, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))
YEARS = list(range(2021, 2027))

def combine_k_attr(leg_rets, dates, rebal_cost):
    """1134/1137 combine_k (k=2) + daily weights & rebalance log factor."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0 / k); val = 1.0; eq = [1.0]; turns = []
    W = np.zeros((len(R), k)); reblog = np.zeros(len(R))
    for t in range(len(R)):
        if months[t + 1] != months[t]:
            target = np.full(k, 1.0 / k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            reblog[t] = np.log(1 - turn * rebal_cost)
            val *= (1 - turn * rebal_cost)
        W[t] = w
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns, W, reblog

def leg_rets(eq): return eq[1:] / eq[:-1] - 1

def mdd_segment(eq):
    """peak idx, trough idx, depth of max drawdown."""
    pk = np.maximum.accumulate(eq); dd = eq / pk - 1
    tr = int(np.argmin(dd)); pe = int(np.argmax(eq[:tr + 1]))
    return pe, tr, float(dd[tr])

def seg_analysis(eq, rc, rp, W, reblog):
    """Per-seed combo MDD-segment co-down composition + log attribution."""
    pe, tr, depth = mdd_segment(eq)
    sl = slice(pe, tr)  # return-day indices
    c, p_, w, rb = rc[sl], rp[sl], W[sl], reblog[sl]
    r = w[:, 0] * c + w[:, 1] * p_
    lg = np.log1p(r)
    with np.errstate(divide='ignore', invalid='ignore'):
        share_c = np.where(r != 0, w[:, 0] * c / np.where(r == 0, 1, r), 0.0)
        share_p = np.where(r != 0, w[:, 1] * p_ / np.where(r == 0, 1, r), 0.0)
    contrib_c = lg * share_c; contrib_p = lg * share_p
    day_log = lg + rb
    total = float(day_log.sum())
    assert abs(total - np.log(eq[tr] / eq[pe])) < 1e-9
    cls = {
        'both_down': (c < 0) & (p_ < 0),
        'cold_only': (c < 0) & (p_ >= 0),
        'panic_only': (c >= 0) & (p_ < 0),
        'both_up': (c >= 0) & (p_ >= 0),
    }
    out = dict(peak=pe, trough=tr, depth=depth, length=tr - pe, total_log=total,
               cold_factor=float(np.prod(1 + c)), panic_factor=float(np.prod(1 + p_)),
               contrib_cold=float(contrib_c.sum()), contrib_panic=float(contrib_p.sum()),
               contrib_rebal=float(rb.sum()),
               w_cold_mean=float(w[:, 0].mean()))
    for nm, m in cls.items():
        out[nm + '_n'] = int(m.sum())
        out[nm + '_share_days'] = float(m.mean())
        out[nm + '_log'] = float(day_log[m].sum())
        out[nm + '_share_log'] = float(day_log[m].sum() / total) if total != 0 else float('nan')
    out['contrib_cold_share'] = out['contrib_cold'] / total
    out['contrib_panic_share'] = out['contrib_panic'] / total
    out['contrib_rebal_share'] = out['contrib_rebal'] / total
    m = cls['both_down']
    out['codown_mean_rc'] = float(c[m].mean()) if m.any() else float('nan')
    out['codown_mean_rp'] = float(p_[m].mean()) if m.any() else float('nan')
    out['seg_mean_rc'] = float(c.mean()); out['seg_mean_rp'] = float(p_.mean())
    return out

def mode_dates(idxs, dates, top=3):
    cnt = Counter(dates[i] for i in idxs)
    return ",".join(f"{d}x{n}" for d, n in cnt.most_common(top))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1150 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW1150 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1150 eps-two=eps-cold(1132 maskA&PIT_epsTTM>0)+panic sleeve1/2; orig-two=orig-cold+panic 1/2; "
          "monthly rebalance prior close first trading day, drift intra-month, net tau*c (1134/1137); "
          "30 paired seeds cold-variant s + panic deterministic; deep segment=per-seed combo MDD peak->trough; "
          "co-down day=cold leg daily ret<0 & panic leg daily ret<0 (net leg costs); exact log attribution "
          "leg contrib=log(1+r)*(w_leg*r_leg)/r, rebal log separate, segment sum asserted")

    # eps PIT panel, verbatim 1132/1137 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1150 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    print(f"EPS1150 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    loss = int((mask_orig[sl] & np.isfinite(eps[sl]) & (eps[sl] <= 0)).sum())
    miss = int((mask_orig[sl] & ~np.isfinite(eps[sl])).sum())
    print(f"POOL1150 to2026-12-11 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"loss_eps<=0={loss}={loss/n0:.4f} eps_missing={miss} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1150 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)
    ew_pe, ew_tr, ew_dep = mdd_segment(ew)
    print(f"EWSEG1150 peak={dates[ew_pe]} trough={dates[ew_tr]} depth={ew_dep:.4f} length_days={ew_tr-ew_pe}")

    exp_eps_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_orig_two = {0.0025: 2.5765, 0.005: 2.2019, 0.01: 1.6043}
    exp_eps_leg = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    store = {}
    for cost in eng.COSTS:
        legs, ntr0 = {}, {}
        for leg, mask in (("cold", mask_orig), ("epscold", mask_eps)):
            p.maskA = mask
            eqs = []
            for sd in range(30):
                eq, tr_ = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr0[leg] = len(tr_)
            legs[leg] = np.array(eqs)
        p.maskA = mask_orig
        eq, tr_, _ = eng.run_panic(p, a, b, cost, 0)
        legs["panic"] = np.array([eq]); ntr0["panic"] = len(tr_)
        for leg in ("epscold", "cold", "panic"):
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in legs[leg]])
            print(f"LEG1150 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={ntr0[leg]} nseeds={len(legs[leg])}")
        assert abs(med(legs["epscold"][:, -1]) - exp_eps_leg[cost]) < 5e-5
        rp = leg_rets(legs["panic"][0])
        combos = {}
        for nm, leg in (("eps-two-leg", "epscold"), ("orig-two-leg", "cold")):
            eqs, turns, Ws, rbs = [], [], [], []
            for sd in range(30):
                lr = np.array([leg_rets(legs[leg][sd]), rp])
                eq, tn, W, rb = combine_k_attr(lr, dates, cost)
                eqs.append(eq); turns += tn; Ws.append(W); rbs.append(rb)
            combos[nm] = (np.array(eqs), turns, Ws, rbs)
            dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs])
            print(f"COMBO1150 {nm} cost={cost:.3%} term_med={med(np.array(eqs)[:,-1]):.4f} "
                  f"p10={pct(np.array(eqs)[:,-1],10):.4f} p90={pct(np.array(eqs)[:,-1],90):.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"turn_mean={np.mean(turns):.4f} n_rebal_per_seed={len(turns)//30}")
            eng.summarize(f"{nm} cost={cost:.3%}", np.array(eqs), dates, ret_yrs, ew_w)
        assert abs(med(combos["eps-two-leg"][0][:, -1]) - exp_eps_two[cost]) < 5e-5
        assert abs(med(combos["orig-two-leg"][0][:, -1]) - exp_orig_two[cost]) < 5e-5
        if cost == 0.005:
            for nm, exp in (("eps-two-leg", -0.2332), ("orig-two-leg", -0.2286)):
                assert abs(eng.stats([eng.mdd(e) for e in combos[nm][0]])[0] - exp) < 5e-5, nm
            for leg, exp in (("epscold", -0.1923), ("cold", -0.2458), ("panic", -0.3672)):
                assert abs(eng.stats([eng.mdd(e) for e in legs[leg]])[0] - exp) < 5e-5, leg
        store[cost] = (legs, combos)

        # ---- deep-segment co-down composition, this cost tier ----
        for nm, leg in (("eps-two-leg", "epscold"), ("orig-two-leg", "cold")):
            eqs, _, Ws, rbs = combos[nm]
            rows = [seg_analysis(eqs[sd], leg_rets(legs[leg][sd]), rp, Ws[sd], rbs[sd])
                    for sd in range(30)]
            def M(key): return med([r[key] for r in rows])
            def P(key, q): return pct([r[key] for r in rows], q)
            print(f"SEG1150 {nm} cost={cost:.3%} depth_med={M('depth'):.4f} length_days_med={M('length'):.1f} "
                  f"length_p10={P('length',10):.1f} length_p90={P('length',90):.1f} "
                  f"peak_modes={mode_dates([r['peak'] for r in rows], dates)} "
                  f"trough_modes={mode_dates([r['trough'] for r in rows], dates)} "
                  f"peak_med_date={dates[int(round(M('peak')) )]} trough_med_date={dates[int(round(M('trough')) )]}")
            print(f"CODOWN1150 {nm} cost={cost:.3%} "
                  f"both_down_days_med={M('both_down_n'):.1f} share_days_med={M('both_down_share_days'):.4f} "
                  f"share_days_p10={P('both_down_share_days',10):.4f} share_days_p90={P('both_down_share_days',90):.4f} "
                  f"share_of_seg_log_med={M('both_down_share_log'):.4f} "
                  f"cold_only_share_days={M('cold_only_share_days'):.4f} cold_only_share_log={M('cold_only_share_log'):.4f} "
                  f"panic_only_share_days={M('panic_only_share_days'):.4f} panic_only_share_log={M('panic_only_share_log'):.4f} "
                  f"both_up_share_days={M('both_up_share_days'):.4f} both_up_share_log={M('both_up_share_log'):.4f} "
                  f"codown_mean_rc_med={M('codown_mean_rc'):.4f} codown_mean_rp_med={M('codown_mean_rp'):.4f} "
                  f"seg_mean_rc_med={M('seg_mean_rc'):.4f} seg_mean_rp_med={M('seg_mean_rp'):.4f}")
            print(f"ATTR1150 {nm} cost={cost:.3%} total_log_med={M('total_log'):.4f} "
                  f"contrib_cold_log_med={M('contrib_cold'):.4f} contrib_cold_share_med={M('contrib_cold_share'):.4f} "
                  f"contrib_panic_log_med={M('contrib_panic'):.4f} contrib_panic_share_med={M('contrib_panic_share'):.4f} "
                  f"contrib_rebal_log_med={M('contrib_rebal'):.4f} contrib_rebal_share_med={M('contrib_rebal_share'):.4f} "
                  f"cold_factor_in_seg_med={M('cold_factor'):.4f} panic_factor_in_seg_med={M('panic_factor'):.4f} "
                  f"w_cold_mean_med={M('w_cold_mean'):.4f}")
            if cost == 0.005:
                store.setdefault('seg_rows', {})[nm] = rows
    print("ASSERT1150 eps-two 2.5198/2.1780/1.6293, orig-two 2.5765/2.2019/1.6043, eps-cold leg "
          "2.3912/1.9868/1.3652 (1137); 0.5% mdd_med eps-two -0.2332 orig-two -0.2286 eps-cold -0.1923 "
          "orig-cold -0.2458 panic -0.3672: all match (4dp); segment log attribution sums exact per seed")

    # ---- 0.5% deep dive: counterpart leg in same segment, own-leg segments, overlap, baselines ----
    legs, combos = store[0.005]
    rp = leg_rets(legs["panic"][0])
    seg_rows = store['seg_rows']
    # counterpart cold factor inside each combo's segment (same seed/dates)
    for nm, leg, other in (("eps-two-leg", "epscold", "cold"), ("orig-two-leg", "cold", "epscold")):
        rows = seg_rows[nm]
        own_f, oth_f, pan_f = [], [], []
        for sd in range(30):
            pe, tr = rows[sd]['peak'], rows[sd]['trough']
            own_f.append(np.prod(1 + leg_rets(legs[leg][sd])[pe:tr]))
            oth_f.append(np.prod(1 + leg_rets(legs[other][sd])[pe:tr]))
            pan_f.append(np.prod(1 + rp[pe:tr]))
        own_f, oth_f, pan_f = map(np.array, (own_f, oth_f, pan_f))
        print(f"COUNTER1150 in_{nm}_segment own_cold={leg} factor_med={med(own_f):.4f} "
              f"counterpart_cold={other} factor_med={med(oth_f):.4f} paired_ratio_own_over_counter_med={med(own_f/oth_f):.4f} "
              f"seeds_own_ge_counter={int((own_f>=oth_f).sum())}/30 panic_factor_med={med(pan_f):.4f} "
              f"epscold_factor_med={med(own_f if leg=='epscold' else oth_f):.4f} "
              f"origcold_factor_med={med(oth_f if leg=='epscold' else own_f):.4f}")
    # own-leg MDD segments + overlap with combo segment
    pan_pe, pan_tr, pan_dep = mdd_segment(legs["panic"][0])
    print(f"OWNSEG1150 panic peak={dates[pan_pe]} trough={dates[pan_tr]} depth={pan_dep:.4f} length_days={pan_tr-pan_pe}")
    for leg, nm in (("epscold", "eps-two-leg"), ("cold", "orig-two-leg")):
        own = [mdd_segment(legs[leg][sd]) for sd in range(30)]
        rows = seg_rows[nm]
        ov_own, ov_pan, dd_at_trough = [], [], []
        for sd in range(30):
            pe, tr = rows[sd]['peak'], rows[sd]['trough']
            ope, otr, _ = own[sd]
            ov_own.append(max(0, min(tr, otr) - max(pe, ope)) / (tr - pe))
            ov_pan.append(max(0, min(tr, pan_tr) - max(pe, pan_pe)) / (tr - pe))
            eq = legs[leg][sd]
            dd_at_trough.append(eq[tr] / eq[:tr + 1].max() - 1)
        print(f"OWNSEG1150 {leg} depth_med={med([o[2] for o in own]):.4f} length_days_med={med([o[1]-o[0] for o in own]):.1f} "
              f"peak_modes={mode_dates([o[0] for o in own], dates)} trough_modes={mode_dates([o[1] for o in own], dates)} "
              f"peak_med_date={dates[int(round(med([o[0] for o in own])))]} trough_med_date={dates[int(round(med([o[1] for o in own])))]} "
              f"overlap_ownseg_with_combo_seg_share_med={med(ov_own):.4f} "
              f"overlap_panicseg_with_combo_seg_share_med={med(ov_pan):.4f} "
              f"leg_dd_at_combo_trough_med={med(dd_at_trough):.4f}")
    # combo segment date agreement eps vs orig (paired seeds)
    re_, ro = seg_rows["eps-two-leg"], seg_rows["orig-two-leg"]
    same_peak = sum(1 for sd in range(30) if re_[sd]['peak'] == ro[sd]['peak'])
    same_tr = sum(1 for sd in range(30) if re_[sd]['trough'] == ro[sd]['trough'])
    ov = [max(0, min(re_[sd]['trough'], ro[sd]['trough']) - max(re_[sd]['peak'], ro[sd]['peak']))
          / max(re_[sd]['length'], ro[sd]['length']) for sd in range(30)]
    dep_diff = [re_[sd]['depth'] - ro[sd]['depth'] for sd in range(30)]
    print(f"SEGCMP1150 eps_vs_orig same_peak_seeds={same_peak}/30 same_trough_seeds={same_tr}/30 "
          f"segment_overlap_share_med={med(ov):.4f} depth_diff_eps_minus_orig_med={med(dep_diff):.4f} "
          f"seeds_eps_deeper={int((np.array(dep_diff)<0).sum())}/30 "
          f"length_diff_med={med([re_[sd]['length']-ro[sd]['length'] for sd in range(30)]):.1f}")
    # co-down baselines: full window / outside segment, per cold variant
    for leg, nm in (("epscold", "eps-two-leg"), ("cold", "orig-two-leg")):
        rows = seg_rows[nm]
        full_share, out_share, in_share, corr_full, corr_seg = [], [], [], [], []
        for sd in range(30):
            rc = leg_rets(legs[leg][sd])
            cd = (rc < 0) & (rp < 0)
            pe, tr = rows[sd]['peak'], rows[sd]['trough']
            mask = np.zeros(len(rc), bool); mask[pe:tr] = True
            full_share.append(cd.mean()); out_share.append(cd[~mask].mean()); in_share.append(cd[mask].mean())
            corr_full.append(np.corrcoef(rc, rp)[0, 1])
            corr_seg.append(np.corrcoef(rc[pe:tr], rp[pe:tr])[0, 1])
        print(f"BASE1150 {leg} codown_share_full_med={med(full_share):.4f} codown_share_in_seg_med={med(in_share):.4f} "
              f"codown_share_outside_seg_med={med(out_share):.4f} daily_corr_cold_panic_full_med={med(corr_full):.4f} "
              f"daily_corr_in_seg_med={med(corr_seg):.4f} panic_down_day_share_full={float((rp<0).mean()):.4f}")
    # median-curve segment (illustration only)
    for nm in ("eps-two-leg", "orig-two-leg"):
        eqm = np.median(combos[nm][0], axis=0)
        pe, tr, dep = mdd_segment(eqm)
        print(f"MEDCURVE1150 {nm} peak={dates[pe]} trough={dates[tr]} depth={dep:.4f} length_days={tr-pe} (median curve, illustration)")
    # yearly factors 0.5% both combos (P2)
    for nm in ("eps-two-leg", "orig-two-leg"):
        eqs = combos[nm][0]; rets = eqs[:, 1:] / eqs[:, :-1] - 1
        facs = [med([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)]) for y in YEARS]
        prod = np.prod([np.array([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)]) for y in YEARS], axis=0)
        assert np.allclose(prod, eqs[:, -1] / eqs[:, 0], rtol=1e-9), nm
        print(f"YEAR1150 {nm} " + " ".join(f"yr{y}={f:.4f}" for y, f in zip(YEARS, facs))
              + f" prod_of_medians={np.prod(facs):.4f} term_med={med(eqs[:,-1]):.4f} per_seed_identity=True")

    # random control two-leg 0.5% (1134/1137 verbatim pools)
    p.maskA = mask_orig
    rlegs, rntr0 = {}, {}
    eqs = []
    for sd in range(30):
        eq, tr_ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        eqs.append(eq)
        if sd == 0: rntr0["cold"] = len(tr_)
    rlegs["cold"] = np.array(eqs)
    eqs = []
    for sd in range(30):
        eq, tr_, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True)
        eqs.append(eq)
        if sd == 0: rntr0["panic"] = len(tr_)
    rlegs["panic"] = np.array(eqs)
    reqs, rturns = [], []
    for sd in range(30):
        lr = np.array([leg_rets(rlegs["cold"][sd]), leg_rets(rlegs["panic"][sd])])
        eq, tn, _, _ = combine_k_attr(lr, dates, 0.005)
        reqs.append(eq); rturns += tn
    reqs = np.array(reqs)
    assert abs(med(reqs[:, -1]) - 1.1660) < 5e-5, med(reqs[:, -1])
    dm, d10, d90 = eng.stats([eng.mdd(e) for e in reqs])
    print(f"RANDCOMBO1150 rand-two-leg cost=0.500% term_med={med(reqs[:,-1]):.4f} p10={pct(reqs[:,-1],10):.4f} "
          f"p90={pct(reqs[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"turn_mean={np.mean(rturns):.4f} n_rebal_per_seed={len(rturns)//30} anchor1134=1.1660")
    eng.summarize("rand-two-leg cost=0.500%", reqs, dates, ret_yrs, ew_w)
    for nm in ("eps-two-leg", "orig-two-leg"):
        ts = []
        for sd in range(30):
            lw = eng.weekly_log(combos[nm][0][sd], dates); rw = eng.weekly_log(reqs[sd], dates)
            df = pd.concat([lw, rw], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        print(f"RANDDIFF1150 {nm}_vs_randtwo paired_weekly_logdiff_t_med={med(ts):.2f} "
              f"p10={pct(ts,10):.2f} p90={pct(ts,90):.2f} nweeks={len(d)} "
              f"term_ratio_medfac={med(combos[nm][0][:,-1])/med(reqs[:,-1]):.4f}")

    print("TRIALS1150 trials=1; descriptive co-down composition of per-seed MDD segment of 1137 eps two-leg "
          "vs orig two-leg only, 0 new parameters, 0 search, no rule change; segment/co-down/attribution "
          "definitions fixed in docstring, legs/rebalance inherited 945/955 via 981, eps filter 1132, panel 942 ext")
    print("NOTE1150 segment is ex-post (peak/trough known only after the fact): composition describes where the "
          "drawdown sat, not a tradable signal; co-down uses leg daily returns net of leg costs, flat days "
          "(ret=0, e.g. no position) count as not-down; log attribution splits log(1+r) by w*r share, exact sum "
          "but split convention is arithmetic, not causal; 30 seeds share deterministic panic leg and same market "
          "days, seed medians are not independent samples; eps filter motivated by 1125 same-sample audit, legs "
          "selected knowing 2021-2026 (hist ~15000 param sets): in-sample/pseudo-OOS, true OOS unverified; "
          "2026 incomplete to 2026-12-11, 2021 from 2021-01-04 base; fin PIT same-day pub timing unverified; "
          "12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash completeness "
          "unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; rebalance tau*c "
          "combined convention unverified; random control inherits engine rand pools, not tradable; two sleeves "
          "simultaneously conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1150")

if __name__ == "__main__":
    main()
