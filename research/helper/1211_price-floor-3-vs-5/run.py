#!/usr/bin/env python3
"""1211 price floor 3/5/8 yuan comparison (paper only, no orders).
Only the price gate changes; everything else frozen from 1203 eps system:
eps-cold (maskA & PIT epsTTM>0, 8 slots hold10 lag1 close, gate t-1) +
panic (LD>=50, 3 slots hold10 t+1 close); two-leg sleeve 1/2, monthly
rebalance prior close, drift, tau*c. Floor F in {3,5,8} replaces Cf>=3 in
(a) elig (maskA percentiles recomputed inside elig_F, verbatim 981 build),
(b) panic_picks universe. W4 leg not in this system, untouched/not run.
30 paired seeds, panic deterministic, costs 0.25/0.5/1%.
Panel 942 ext to 2026-12-11 (12-09..11 isST placeholder False, unverified).
Window 2021-01-04..2026-12-11. Anchor F=3 asserted 4dp: epscold
2.3912/1.9868/1.3652, panic 2.4369/2.2082/1.8118, two 2.5198/2.1780/1.6293,
rand-two 0.5% 1.1660; maskA_F3 == engine maskA exactly.
Descriptive only, trials=3 floor values, no selection/search."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.append('/tmp/pylibs')  # append: /tmp numpy 2.x breaks pyarrow vs system numpy 1.26
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def combine_k(leg_rets, dates, rebal_cost):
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

def elig_maskA(p, F):
    """981 Panel.build elig/maskA verbatim except Cf>=F."""
    C, H, V, Cf = p.C, p.H, p.V, p.Cf
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
        out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(p.bad, 61)
    AMTc = np.where(p.traded, Cf*np.nan_to_num(V), 0.0)
    amt20 = rsum(AMTc, 20)/20
    from numpy.lib.stride_tricks import sliding_window_view as sw
    Hf = np.where(np.isfinite(H), H, Cf)
    hi60 = np.full_like(C, np.nan)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60-1; nhist = np.cumsum(p.traded, 0)
    elig = p.main & p.traded & (nhist >= 120) & (Cf >= F) & (~p.ISST) & (bad60 == 0) \
           & np.isfinite(p.r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(p.T):
            idx = np.where(el[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
        return P_
    pr, pa, po = pct(p.r20, elig), pct(amt20, elig), pct(off60, elig)
    return elig, elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)

def panic_picks_F(p, t, F):
    U = p.main & p.valid[t] & ~p.ISST[t] & (p.Cf[t] >= F) & np.isfinite(p.r20[t]) & np.isfinite(p.vr[t])
    def qr(X):
        out = np.full(p.N, np.nan); idx = np.where(U & np.isfinite(X))[0]
        if len(idx): out[idx] = (np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    score = np.where(U, qr(p.r20[t])+qr(p.vr[t]), np.inf)
    return [int(i) for i in np.argsort(score) if np.isfinite(score[i])]

def run_panic_F(p, a, b, cost, F, seed=0, rand=False):
    """981 run_panic verbatim except Cf>=F (picks + rand pool)."""
    rng = np.random.default_rng(seed); K = 3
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
                if rand:
                    pool = [int(i) for i in np.where(p.main & p.valid[t] & ~p.ISST[t] & (p.Cf[t] >= F)
                            & (p.R[t] < 0.095))[0] if i not in {h for h in hold if h >= 0}]
                    pick = list(rng.choice(pool, min(len(free), len(pool)), replace=False)) if pool else []
                else:
                    pool = [i for i in panic_picks_F(p, t-1, F) if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                            and i not in {h for h in hold if h >= 0}]
                    pick = pool[:len(free)]
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

def paired_weekly_t(eqs_a, eqs_b, dates):
    ts = []
    for k in range(len(eqs_a)):
        lw = eng.weekly_log(eqs_a[k], dates)
        rw = eng.weekly_log(eqs_b[k if len(eqs_b) > 1 else 0], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0]-df.iloc[:, 1]).values
        ts.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))))
    return med(ts), float(np.percentile(ts, 10)), float(np.percentile(ts, 90)), len(d)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1211 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1211 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1211 floor F in {3,5,8} replaces Cf>=3 in elig(maskA pct recomputed in elig_F)+panic_picks; "
          "rest frozen 1203 epscold+panic two-leg 1/2 monthly tau*c; 30 paired seeds panic deterministic; "
          "trials=3 descriptive no selection")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right')-1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    eps_pos = np.isfinite(eps) & (eps > 0)

    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1211 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp = {3: dict(epscold=[2.3912, 1.9868, 1.3652], panic=[2.4369, 2.2082, 1.8118],
                   two=[2.5198, 2.1780, 1.6293])}
    store = {}   # (F,cost) -> dict curves/ntr
    pools = {}
    for F in (3, 5, 8):
        elig_F, mask_F = elig_maskA(p, F)
        if F == 3:
            assert (elig_F == p.elig).all() and (mask_F == p.maskA).all()
            print("ASSERT1211 elig_F3==engine elig and maskA_F3==engine maskA exact")
        mask_eps = mask_F & eps_pos
        sl = slice(a, b+1)
        pools[F] = (elig_F, mask_F, mask_eps)
        # funnel: elig cells/day, mask cells, eps cells, signal days, panic universe size on panic days
        pdays = [t for t in range(a, b) if p.nDN[t] >= 50]
        puniv = [int((p.main & p.valid[t] & ~p.ISST[t] & (p.Cf[t] >= F)
                      & np.isfinite(p.r20[t]) & np.isfinite(p.vr[t])).sum()) for t in pdays]
        print(f"POOL1211 F={F} elig_cells={int(elig_F[sl].sum())} elig_per_day_med={med(elig_F[sl].sum(1)):.1f} "
              f"maskA_cells={int(mask_F[sl].sum())} eps_cells={int(mask_eps[sl].sum())} "
              f"eps_kept_of_maskA={mask_eps[sl].sum()/max(mask_F[sl].sum(),1):.4f} "
              f"signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())} cand_per_signal_day_med="
              f"{med(mask_eps[sl].sum(1)[mask_eps[sl].sum(1)>0]):.1f} "
              f"panic_univ_per_panicday_med={med(puniv):.1f} panic_days={len(pdays)}")
        if F > 3:
            e3, m3, me3 = pools[3]
            print(f"OVERLAP1211 F={F} elig_retained_vs_F3={int((elig_F&e3)[sl].sum())/int(e3[sl].sum()):.4f} "
                  f"maskA_retained_vs_F3={int((mask_F&m3)[sl].sum())/int(m3[sl].sum()):.4f} "
                  f"eps_retained_vs_F3={int((mask_eps&me3)[sl].sum())/int(me3[sl].sum()):.4f} "
                  f"eps_new_cells_vs_F3={int((mask_eps&~me3)[sl].sum())}")
        for ci, cost in enumerate(eng.COSTS):
            curves, ntrs, entry_px = {}, {}, {}
            p.maskA = mask_eps; p.elig = elig_F
            eqs, ntr, pxs = [], [], []
            for sd in range(30):
                eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntr.append(len(tr))
                pxs += [float(p.Cf[tr_[0], tr_[2]]) for tr_ in tr]
            curves['epscold'] = np.array(eqs); ntrs['epscold'] = ntr; entry_px['epscold'] = pxs
            eq, tr = run_panic_F(p, a, b, cost, F)
            curves['panic'] = eq[None, :]; ntrs['panic'] = [len(tr)]
            entry_px['panic'] = [float(p.Cf[tr_[0], tr_[2]]) for tr_ in tr]
            two, turns = [], []
            for sd in range(30):
                lr = np.array([curves['epscold'][sd][1:]/curves['epscold'][sd][:-1]-1,
                               curves['panic'][0][1:]/curves['panic'][0][:-1]-1])
                e2, tn = combine_k(lr, dates, cost); two.append(e2); turns += tn
            curves['two'] = np.array(two)
            store[(F, cost)] = (curves, ntrs)
            for name in ('epscold', 'panic', 'two'):
                eqs_ = curves[name]
                tm, t10, t90 = q(eqs_[:, -1])
                dm, d10, d90 = q([eng.mdd(e) for e in eqs_])
                if F == 3:
                    assert abs(tm-exp[3][name][ci]) < 5e-5, (name, cost, tm)
                ntr_s = (f"ntr_med={np.median(ntrs[name]):.1f} ntr_seed0={ntrs[name][0]}"
                         if name in ntrs else f"ntr_legs_med={np.median(ntrs['epscold'])+ntrs['panic'][0]:.1f}")
                print(f"LEG1211 F={F} {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                      f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} {ntr_s} "
                      f"seeds_ge2={int((eqs_[:,-1]>=2).sum())}/{len(eqs_)}"
                      + (f" turn_mean={np.mean(turns):.4f}" if name == 'two' else ""))
            if cost == 0.005:
                for name in ('epscold', 'panic'):
                    px = np.array(entry_px[name])
                    print(f"ENTRY1211 F={F} {name} cost=0.500% n_entries_allseeds={len(px)} "
                          f"entry_px_med={np.median(px):.4f} p10={np.percentile(px,10):.4f} p90={np.percentile(px,90):.4f} "
                          f"share_lt5={float((px<5).mean()):.4f} share_5to8={float(((px>=5)&(px<8)).mean()):.4f} "
                          f"share_ge8={float((px>=8).mean()):.4f}")
                for name in ('epscold', 'panic', 'two'):
                    eqs_ = np.repeat(curves[name], 30, axis=0) if name == 'panic' else curves[name]
                    eng.summarize(f"F{F} {name} cost=0.500%", eqs_, dates, ret_yrs, ew_w)
    print("ASSERT1211 F=3 epscold 2.3912/1.9868/1.3652 panic 2.4369/2.2082/1.8118 two 2.5198/2.1780/1.6293 all match 4dp")

    # paired vs F=3 (same seed)
    for F in (5, 8):
        for cost in eng.COSTS:
            for name in ('epscold', 'two'):
                A = store[(F, cost)][0][name]; B = store[(3, cost)][0][name]
                ratio = A[:, -1]/B[:, -1]
                mdd_d = np.array([eng.mdd(e) for e in A])-np.array([eng.mdd(e) for e in B])
                tm_, t10_, t90_, nw_ = paired_weekly_t(A, B, dates)
                print(f"PAIR1211 F{F}_vs_F3 {name} cost={cost:.3%} term_ratio_med={med(ratio):.4f} "
                      f"ratio_p10={np.percentile(ratio,10):.4f} ratio_p90={np.percentile(ratio,90):.4f} "
                      f"seeds_ge={int((ratio>=1).sum())}/30 mdd_diff_med={med(mdd_d):+.4f} "
                      f"mdd_diff_p10={np.percentile(mdd_d,10):+.4f} mdd_diff_p90={np.percentile(mdd_d,90):+.4f} "
                      f"seeds_mdd_shallower={int((mdd_d>0).sum())}/30 weekly_logdiff_t_med={tm_:.2f} "
                      f"t_p10={t10_:.2f} t_p90={t90_:.2f} nweeks={nw_}")
            pa = store[(F, cost)][0]['panic'][0, -1]; pb = store[(3, cost)][0]['panic'][0, -1]
            print(f"PAIR1211 F{F}_vs_F3 panic cost={cost:.3%} term_ratio={pa/pb:.4f} "
                  f"mdd_F{F}={eng.mdd(store[(F,cost)][0]['panic'][0]):.4f} mdd_F3={eng.mdd(store[(3,cost)][0]['panic'][0]):.4f} "
                  f"ntr_F{F}={store[(F,cost)][1]['panic'][0]} ntr_F3={store[(3,cost)][1]['panic'][0]}")

    # random two-leg control 0.5% per floor (elig_F rand cold + rand panic_F)
    for F in (3, 5, 8):
        elig_F, mask_F, _ = pools[F]
        p.maskA = mask_F; p.elig = elig_F
        rc, rp = [], []
        for sd in range(30):
            eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True); rc.append(eq)
        for sd in range(30):
            eq, _ = run_panic_F(p, a, b, 0.005, F, seed=sd, rand=True); rp.append(eq)
        reqs = []
        for sd in range(30):
            lr = np.array([rc[sd][1:]/rc[sd][:-1]-1, rp[sd][1:]/rp[sd][:-1]-1])
            reqs.append(combine_k(lr, dates, 0.005)[0])
        req = np.array(reqs)
        if F == 3:
            assert abs(med(req[:, -1])-1.1660) < 5e-5, med(req[:, -1])
        tm_, t10_, t90_, nw_ = paired_weekly_t(store[(F, 0.005)][0]['two'], req, dates)
        print(f"RAND1211 F={F} rand-two cost=0.500% term_med={med(req[:,-1]):.4f} p10={np.percentile(req[:,-1],10):.4f} "
              f"p90={np.percentile(req[:,-1],90):.4f} mdd_med={med([eng.mdd(e) for e in req]):.4f} "
              f"two_vs_rand_weekly_t_med={tm_:.2f} t_p10={t10_:.2f} t_p90={t90_:.2f} "
              f"term_ratio_medfac={med(store[(F,0.005)][0]['two'][:,-1])/med(req[:,-1]):.4f}")
        eng.summarize(f"F{F} rand-two cost=0.500%", req, dates, ret_yrs, ew_w)

    print("TRIALS1211 trials=3 floor values {3,5,8} descriptive only, 0 selection, no other parameter changed; "
          "eps filter frozen 1132, legs/rebalance via 981/1203, panel 942 ext; hist ~15000 param sets bias not removed")
    print("NOTE1211 floor applied at signal-day close Cf (elig t-1 for cold, panic picks t-1; entry t close price can "
          "differ/cross floor, entry_px distribution reported); maskA percentiles recomputed inside smaller elig_F so "
          "candidate set is not a pure subset (new cells reported); panic deterministic p10/p90=point; legs selected "
          "knowing 2021-2026 in-sample/pseudo-OOS true OOS unverified; 2026 incomplete to 2026-12-11, 2021 from 01-04; "
          "fin PIT pubDate<=signal same-day timing unverified; 2026-12-09..11 isST placeholder False/amount NaN "
          "unverified (942); delisted final-crash, dividend adjustment, slippage beyond fixed cost, tau*c convention "
          "unverified; random control inherits engine rand pools not tradable; two sleeves conflicts single-stock "
          "decision research only. Paper only, no orders.")
    print("DONE1211")

if __name__ == "__main__":
    main()
