#!/usr/bin/env python3
"""1209 sector-concentration (proxy only). Descriptive, trials=1, 0 new params.
Industry evidence: panel npz has only O/C/H/L/V/days/syms (+isST/amt in bs npz);
no industry field. A local cache_bk_members.pkl exists (Sina board snapshot,
no PIT date in filename/script bk_members.py) - NOT loaded here: pickle is
code-bearing and a current-membership snapshot applied to 2021-2026 would be
lookahead/survivorship. So NO industry claim. Proxy groups, labelled proxy:
code prefix3 (600/601/603/605/000/001/002/003) and exchange (sh/sz).
Legs frozen as 1203: epscold (maskA & PIT epsTTM>0, 8 slots hold10 lag1 close,
gate t-1) + panic (LD>=50, 3 slots hold10 t+1 close), two-leg sleeve 1/2
monthly rebalance prior close drift tau*c. 30 paired seeds, panic deterministic.
Concentration: candidate cells/days and actual trades (count + entry-capital
weighted) and daily held-slot snapshots; max share, HHI=sum share^2, effN=1/HHI.
Exclusion rerun: drop largest proxy group (chosen by full-sample actual-trade
count - lookahead in group choice, descriptive only) from candidate pool of
BOTH legs (cold via mask, panic via replicated run_panic with exclusion,
asserted identical to engine when no exclusion), rerun same seeds/costs.
Contrast: drop smallest group at 0.5% only. Anchors asserted 4dp:
epscold 2.3912/1.9868/1.3652, panic 2.4369/2.2082/1.8118,
two-leg 2.5198/2.1780/1.6293 (0.25/0.5/1%). Panel 942 ext to 2026-12-11
(12-09..11 isST placeholder False, amt NaN, unverified). Paper only."""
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

def combine_k(leg_rets, dates, rebal_cost):
    """1137/1203 verbatim."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def run_panic_excl(p, a, b, cost, excl):
    """eng.run_panic verbatim + excl boolean[N] removed from pick pool."""
    K = 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in eng.panic_picks(p, t-1)
                        if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and not excl[i]
                        and i not in {h for h in hold if h >= 0}]
                for j, i in zip(free, pool[:len(free)]):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

def conc(shares):
    s = np.asarray(list(shares.values()), float)
    return float(s.max()), float((s**2).sum()), float(1.0/(s**2).sum())

def share_str(counter, total):
    return " ".join(f"{k}={counter[k]/total:.4f}({counter[k]})"
                    for k in sorted(counter, key=lambda k: -counter[k]))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    bk_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_bk_members.pkl')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1209 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    print(f"INDUSTRY1209 panel_fields=O/C/H/L/V/days/syms+isST/amt no_industry_field=1 "
          f"bk_members_pkl_exists={int(os.path.exists(bk_path))} bytes={os.path.getsize(bk_path) if os.path.exists(bk_path) else -1} "
          f"loaded=0 reason=pickle_code_bearing+snapshot_no_PIT_date_lookahead_if_applied_historically "
          f"industry_conclusion=UNVERIFIED proxy=prefix3+exchange_only")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1209 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1209 proxy_not_industry; epscold+panic frozen 1203; concentration=candidate cells/days + "
          "actual trades count/entrycap-weighted + daily held snapshots; HHI=sum share^2 effN=1/HHI; "
          "exclusion=rerun same seeds/costs with largest-full-sample-trade-count proxy group removed from "
          "both legs candidate pools (group choice lookahead, descriptive); trials=1 0 new params")

    pref = np.array([s[-6:][:3] for s in p.syms])
    exch = np.array([s[:2] for s in p.syms])
    for name, g in (("prefix3", pref), ("exchange", exch)):
        c = Counter(g[p.main]); tot = sum(c.values())
        mx, hhi, eff = conc({k: v/tot for k, v in c.items()})
        print(f"UNIVERSE1209 {name} n={tot} max_share={mx:.4f} HHI={hhi:.4f} effN={eff:.4f} shares: {share_str(c, tot)}")

    # eps PIT panel verbatim 1203
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    print(f"POOL1209 fin_codes_matched={matched}/{fin['code'].nunique()} maskA_cells={int(mask_orig[a:b+1].sum())} "
          f"eps_cells={int(mask_eps[a:b+1].sum())}")

    # ---- candidate concentration ----
    # epscold entry-day candidates: gate above[t-1], mask_eps[t-1], traded[t], not sealed LU[t]
    cand_days = []
    cell_pref, cell_exch = Counter(), Counter()
    for t in range(a, b):
        if not p.above[t-1]: continue
        cand = np.where(mask_eps[t-1] & p.traded[t] & ~p.luS[t])[0]
        if len(cand) == 0: continue
        cand_days.append((t, cand))
        cell_pref.update(pref[cand]); cell_exch.update(exch[cand])
    for name, cell, g in (("prefix3", cell_pref, pref), ("exchange", cell_exch, exch)):
        tot = sum(cell.values()); mx, hhi, eff = conc({k: v/tot for k, v in cell.items()})
        day_max, day_hhi, day_n = [], [], []
        for t, cand in cand_days:
            c = Counter(g[cand]); sh = {k: v/len(cand) for k, v in c.items()}
            m_, h_, _ = conc(sh); day_max.append(m_); day_hhi.append(h_); day_n.append(len(cand))
        print(f"CAND1209 epscold {name} entry_days={len(cand_days)} cells={tot} cand_per_day_med={med(day_n):.1f} "
              f"cell_max_share={mx:.4f} cell_HHI={hhi:.4f} cell_effN={eff:.4f} "
              f"day_max_share_med={med(day_max):.4f} day_max_p90={pct(day_max,90):.4f} day_HHI_med={med(day_hhi):.4f} "
              f"shares: {share_str(cell, tot)}")
    # panic candidate pool U on trigger days (t-1 with LD>=50, entry t)
    trig = [t for t in range(a, b) if p.nDN[t-1] >= 50]
    for name, g in (("prefix3", pref), ("exchange", exch)):
        cell = Counter(); day_max, day_n = [], []
        for t in trig:
            s = t-1
            U = p.main & p.valid[s] & ~p.ISST[s] & (p.Cf[s] >= 3) & np.isfinite(p.r20[s]) & np.isfinite(p.vr[s])
            idx = np.where(U)[0]; cell.update(g[idx]); day_n.append(len(idx))
            c = Counter(g[idx]); day_max.append(max(v/len(idx) for v in c.values()))
        tot = sum(cell.values()); mx, hhi, eff = conc({k: v/tot for k, v in cell.items()})
        print(f"CAND1209 panic_poolU {name} trigger_entry_days={len(trig)} cells={tot} pool_per_day_med={med(day_n):.1f} "
              f"cell_max_share={mx:.4f} cell_HHI={hhi:.4f} cell_effN={eff:.4f} day_max_share_med={med(day_max):.4f} "
              f"shares: {share_str(cell, tot)}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1209 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")

    exp_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_leg = {0.0025: dict(epscold=2.3912, panic=2.4369),
               0.005: dict(epscold=1.9868, panic=2.2082),
               0.01: dict(epscold=1.3652, panic=1.8118)}

    def run_all(cost, excl):
        """excl boolean[N] or None. Returns curves dict + trades dict."""
        curves, trades = {}, {}
        p.maskA = mask_eps if excl is None else (mask_eps & ~excl[None, :])
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        curves['epscold'] = np.array(eqs); trades['epscold'] = trs
        p.maskA = mask_orig
        if excl is None:
            eq, tr, _ = eng.run_panic(p, a, b, cost, 0)
            eq2, tr2 = run_panic_excl(p, a, b, cost, np.zeros(p.N, bool))
            assert np.max(np.abs(eq-eq2)) < 1e-12 and len(tr) == len(tr2)
        else:
            eq, tr = run_panic_excl(p, a, b, cost, excl)
        curves['panic'] = eq[None, :]; trades['panic'] = [tr]
        two, turns = [], []
        for sd in range(30):
            lr = np.array([curves['epscold'][sd][1:]/curves['epscold'][sd][:-1]-1,
                           curves['panic'][0][1:]/curves['panic'][0][:-1]-1])
            e2, tn = combine_k(lr, dates, cost); two.append(e2); turns += tn
        curves['two'] = np.array(two)
        return curves, trades, float(np.mean(turns))

    # ---- original legs all costs (anchors) + actual-holdings concentration at 0.5% ----
    orig, orig_tr = {}, {}
    for cost in eng.COSTS:
        curves, trades, turn = run_all(cost, None)
        orig[cost], orig_tr[cost] = curves, trades
        for leg in ('epscold', 'panic'):
            tm = med(curves[leg][:, -1])
            assert abs(tm-exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
        tm = med(curves['two'][:, -1])
        assert abs(tm-exp_two[cost]) < 5e-5, (cost, tm)
        print(f"ANCHOR1209 cost={cost:.3%} epscold={med(curves['epscold'][:,-1]):.4f} exp={exp_leg[cost]['epscold']:.4f} "
              f"panic={curves['panic'][0,-1]:.4f} exp={exp_leg[cost]['panic']:.4f} "
              f"two={tm:.4f} exp={exp_two[cost]:.4f} turn_mean={turn:.4f} "
              f"ntr_eps_seed0={len(trades['epscold'][0])} ntr_panic={len(trades['panic'][0])}")
    print("ASSERT1209 anchors epscold 2.3912/1.9868/1.3652 panic 2.4369/2.2082/1.8118 two 2.5198/2.1780/1.6293 all match 4dp; "
          "panic replica identical to engine when excl=None")

    def holdings_conc(leg, trades_list, g, gname):
        # pooled trades across seeds (panic 1 run), count + entrycap weighted
        cnt, capw = Counter(), Counter(); tot_c = 0.0
        per_seed_max, per_seed_hhi = [], []
        for trs in trades_list:
            c = Counter(g[tr[2]] for tr in trs); cnt.update(c)
            for tr in trs: capw[g[tr[2]]] += tr[4]; tot_c += tr[4]
            sh = {k: v/len(trs) for k, v in c.items()}
            m_, h_, _ = conc(sh); per_seed_max.append(m_); per_seed_hhi.append(h_)
        tot = sum(cnt.values()); mx, hhi, eff = conc({k: v/tot for k, v in cnt.items()})
        mxw, hhiw, effw = conc({k: v/tot_c for k, v in capw.items()})
        top = max(cnt, key=lambda k: cnt[k]); bot = min(cnt, key=lambda k: cnt[k])
        print(f"HOLD1209 {leg} {gname} pooled_trades={tot} nseeds={len(trades_list)} top={top} top_share={mx:.4f} "
              f"HHI={hhi:.4f} effN={eff:.4f} capw_top_share={mxw:.4f} capw_HHI={hhiw:.4f} capw_effN={effw:.4f} "
              f"per_seed_max_med={med(per_seed_max):.4f} per_seed_max_p10={pct(per_seed_max,10):.4f} "
              f"per_seed_max_p90={pct(per_seed_max,90):.4f} per_seed_HHI_med={med(per_seed_hhi):.4f} "
              f"smallest={bot} smallest_share={cnt[bot]/tot:.4f} shares: {share_str(cnt, tot)}")
        return top, bot, cnt

    tops = {}
    for leg in ('epscold', 'panic'):
        for gname, g in (("prefix3", pref), ("exchange", exch)):
            tops[(leg, gname)] = holdings_conc(leg, orig_tr[0.005][leg], g, gname)
    # combined actual (epscold pooled + panic x30 weight? report raw pooled both, labelled)
    for gname, g in (("prefix3", pref), ("exchange", exch)):
        cnt = Counter()
        for trs in orig_tr[0.005]['epscold']: cnt.update(g[tr[2]] for tr in trs)
        cnt_p = Counter(g[tr[2]] for tr in orig_tr[0.005]['panic'][0])
        cnt30 = cnt + Counter({k: v*30 for k, v in cnt_p.items()})
        for lab, cc in (("eps_pooled_plus_panic_x1", cnt+cnt_p), ("eps_pooled_plus_panic_x30seedpaired", cnt30)):
            tot = sum(cc.values()); mx, hhi, eff = conc({k: v/tot for k, v in cc.items()})
            print(f"HOLD1209 combined {gname} {lab} pooled={tot} top={max(cc,key=lambda k:cc[k])} "
                  f"top_share={mx:.4f} HHI={hhi:.4f} effN={eff:.4f} shares: {share_str(cc, tot)}")

    # daily held-slot snapshot concentration (0.5% trades; intervals [ent,exit))
    def snapshot(leg, trades_list, g, gname):
        day_max_all, day_hhi_all, held_n = [], [], []
        frac_ge_half = []
        for trs in trades_list:
            by_day = {}
            for tr in trs:
                for t in range(tr[0], tr[1]):
                    by_day.setdefault(t, []).append(tr[2])
            dm, dh = [], []
            for t, idxs in by_day.items():
                c = Counter(g[idxs]); sh = {k: v/len(idxs) for k, v in c.items()}
                m_, h_, _ = conc(sh); dm.append(m_); dh.append(h_); held_n.append(len(idxs))
            day_max_all.append(med(dm)); day_hhi_all.append(med(dh))
            frac_ge_half.append(float(np.mean(np.array(dm) >= 0.5)))
        print(f"SNAP1209 {leg} {gname} held_slots_med={med(held_n):.1f} day_max_share_med_of_seed_meds={med(day_max_all):.4f} "
              f"day_HHI_med_of_seed_meds={med(day_hhi_all):.4f} frac_held_days_max_ge_0.5_med={med(frac_ge_half):.4f}")
    for leg in ('epscold', 'panic'):
        for gname, g in (("prefix3", pref), ("exchange", exch)):
            snapshot(leg, orig_tr[0.005][leg], g, gname)

    # per-year actual top share (epscold pooled, prefix3)
    for y in range(2021, 2027):
        cnt = Counter(); cntp = Counter()
        for trs in orig_tr[0.005]['epscold']:
            cnt.update(pref[tr[2]] for tr in trs if p.days[tr[0]][:4] == str(y))
        cntp.update(pref[tr[2]] for tr in orig_tr[0.005]['panic'][0] if p.days[tr[0]][:4] == str(y))
        def fmt(cc):
            if not cc: return "n=0"
            tot = sum(cc.values()); top = max(cc, key=lambda k: cc[k])
            return f"n={tot} top={top} share={cc[top]/tot:.4f} HHI={sum((v/tot)**2 for v in cc.values()):.4f}"
        print(f"YEARHOLD1209 yr={y} epscold_prefix3 {fmt(cnt)} | panic_prefix3 {fmt(cntp)}")

    # ---- exclusion reruns ----
    # primary: largest prefix3 by combined seed-paired pooled trades; also per-leg tops reported above.
    cnt_comb = Counter()
    for trs in orig_tr[0.005]['epscold']: cnt_comb.update(pref[tr[2]] for tr in trs)
    for tr in orig_tr[0.005]['panic'][0]: cnt_comb[pref[tr[2]]] += 30
    big_pref = max(cnt_comb, key=lambda k: cnt_comb[k])
    small_pref = min(cnt_comb, key=lambda k: cnt_comb[k])
    cnt_ex = Counter()
    for trs in orig_tr[0.005]['epscold']: cnt_ex.update(exch[tr[2]] for tr in trs)
    for tr in orig_tr[0.005]['panic'][0]: cnt_ex[exch[tr[2]]] += 30
    big_exch = max(cnt_ex, key=lambda k: cnt_ex[k])
    print(f"EXCLCHOICE1209 combined_seedpaired prefix3 largest={big_pref} share={cnt_comb[big_pref]/sum(cnt_comb.values()):.4f} "
          f"smallest={small_pref} share={cnt_comb[small_pref]/sum(cnt_comb.values()):.4f} "
          f"exchange_largest={big_exch} share={cnt_ex[big_exch]/sum(cnt_ex.values()):.4f} "
          f"epscold_top_prefix={tops[('epscold','prefix3')][0]} panic_top_prefix={tops[('panic','prefix3')][0]} "
          f"choice_uses_full_sample=lookahead_descriptive_only")

    def report_curves(tag, curves, cost, base):
        for name in ('epscold', 'panic', 'two'):
            eqs = curves[name]; beqs = base[name]
            if name == 'panic':
                ratio = eqs[0, -1]/beqs[0, -1]
                print(f"EXCL1209 {tag} {name} cost={cost:.3%} term={eqs[0,-1]:.4f} base={beqs[0,-1]:.4f} "
                      f"ratio={ratio:.4f} mdd={eng.mdd(eqs[0]):.4f} base_mdd={eng.mdd(beqs[0]):.4f}")
            else:
                ratio = eqs[:, -1]/beqs[:, -1]
                print(f"EXCL1209 {tag} {name} cost={cost:.3%} term_med={med(eqs[:,-1]):.4f} "
                      f"p10={pct(eqs[:,-1],10):.4f} p90={pct(eqs[:,-1],90):.4f} base_med={med(beqs[:,-1]):.4f} "
                      f"paired_ratio_med={med(ratio):.4f} ratio_p10={pct(ratio,10):.4f} ratio_p90={pct(ratio,90):.4f} "
                      f"seeds_ge_base={int((ratio>=1).sum())}/30 seeds_ge2={int((eqs[:,-1]>=2).sum())}/30 "
                      f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} base_mdd_med={med([eng.mdd(e) for e in beqs]):.4f}")

    excl_big = (pref == big_pref)
    print(f"EXCL1209 universe_removed prefix3={big_pref} n_main={int((excl_big & p.main).sum())}/{int(p.main.sum())}")
    store_ex = {}
    for cost in eng.COSTS:
        curves, trades, turn = run_all(cost, excl_big)
        store_ex[cost] = curves
        print(f"EXCLNTR1209 ex_{big_pref} cost={cost:.3%} ntr_eps_seed0={len(trades['epscold'][0])} "
              f"ntr_eps_med={med([len(t) for t in trades['epscold']]):.1f} ntr_panic={len(trades['panic'][0])} turn_mean={turn:.4f}")
        report_curves(f"ex_prefix{big_pref}", curves, cost, orig[cost])
    # exchange largest + smallest prefix contrasts at 0.5%
    for tag, excl in ((f"ex_exchange_{big_exch}", exch == big_exch),
                      (f"ex_prefix{small_pref}_smallest", pref == small_pref)):
        curves, trades, turn = run_all(0.005, excl)
        print(f"EXCLNTR1209 {tag} cost=0.500% ntr_eps_seed0={len(trades['epscold'][0])} "
              f"ntr_eps_med={med([len(t) for t in trades['epscold']]):.1f} ntr_panic={len(trades['panic'][0])} turn_mean={turn:.4f} "
              f"universe_removed_main={int((excl & p.main).sum())}")
        report_curves(tag, curves, 0.005, orig[0.005])
        if tag.startswith("ex_exchange"):
            store_ex['exch'] = curves
        else:
            store_ex['small'] = curves

    # P2 detail at 0.5%: summarize original vs ex-big (seg/yearly/weekly t/rolling)
    for tag, src in (("orig", orig[0.005]), (f"ex{big_pref}", store_ex[0.005])):
        for name in ('two', 'epscold', 'panic'):
            eqs = np.repeat(src[name], 30, axis=0) if name == 'panic' else src[name]
            eng.summarize(f"{tag}-{name} cost=0.500%", eqs, dates, ret_yrs, ew_w)
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    print("TRIALS1209 trials=1; descriptive concentration+exclusion rerun only, 0 new parameters, 0 search, "
          "no rule/filter/weight change proposed; proxy groups fixed by code, largest chosen full-sample "
          "(lookahead in choice); hist ~15000 param sets selection bias not removed")
    print("NOTE1209 NO industry data in panel; bk_members snapshot not loaded (pickle/PIT unverified) so industry "
          "concentration UNVERIFIED - prefix3/exchange are listing-board proxies, NOT sectors, a prefix can span "
          "many industries and one industry spans prefixes, so proxy HHI bounds nothing about industry HHI; "
          "exclusion rerun replaces picks from remaining pool (slots refill, panic next-ranked), not ex-post P&L "
          "deletion; group choice full-sample lookahead; candidate cells count repeated days; pooled trades across "
          "30 seeds are not independent observations; panic deterministic; legs selected knowing 2021-2026 "
          "pseudo-OOS true OOS unverified; 2026 to 12-11 incomplete; fin PIT pubDate<=signal same-day timing "
          "unverified; 2026-12-09..11 isST placeholder/amt NaN unverified; delisted final-crash, dividend adj, "
          "slippage beyond fixed cost, rebalance tau*c convention unverified; two sleeves conflicts single-stock "
          "decision, research only. Paper only, no orders.")
    print("DONE1209")

if __name__ == "__main__":
    main()
