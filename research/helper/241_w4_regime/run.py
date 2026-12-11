#!/usr/bin/env python3
"""241: W4 by year x market-regime stratification; is late-segment decay regime-related?
W4 fixed (116_deep engine口径): signal day t-1 limit-up (ret>=9.5%), t-2 not limit-up,
rp60<=0.5, main-board, point-in-time non-ST, price>=3, valid; entry t open with
open/prevclose in [0.96,0.97]; exit close en+1 (defer missing/limit-down), T+1 executable.
Single stock 1万, 100-share lot, two-pass, 30 seeds. Cost = roundtrip fraction.
Regime proxy: NO CSI All Share (中证全指) index data locally -> main-board equal-weight
20-trading-day cumulative return ending signal day t-1 (proxy, original口径未核实).
Bins: down mkt20<-3% / flat -3..3% / up >3% (same bins as 116_deep EVENT_BY_MKT20,
but EW history here starts at data start 2020-09-28 so all 247 signals classify;
116 started EW at 2021-01-04 and classified 241/247)."""
import json, math
from collections import defaultdict
from datetime import date
import numpy as np
import pandas as pd

WORK = '/home/hatch/workspace/18w-work'; CAPITAL = 10000.0

class Data:
    def __init__(self, cache, bs):
        d = np.load(cache, allow_pickle=False)
        self.O, self.C, self.H, self.L, self.V = (d[k].astype(float) for k in 'OCHLV')
        self.days = [str(x)[:10] for x in d['days']]; self.syms = [str(s) for s in d['syms']]
        self.T, self.N = self.C.shape
        b = np.load(bs, allow_pickle=False); self.ISST = b['isST'].astype(bool)
        assert list(b['days']) == self.days and list(b['syms']) == self.syms
        self.main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003')
                              for x in self.syms])
        assert self.main.all()
        Cf = self.C.copy()
        for t in range(1, self.T):
            m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
        self.Cf = Cf
        R = np.zeros_like(self.C); R[1:] = Cf[1:]/Cf[:-1]-1
        R[~np.isfinite(R)] = 0; R[0] = 0
        self.R = R; self.valid = np.isfinite(self.C) & (np.abs(R) <= 0.25)
        self.LU = self.valid & (R >= 0.095)
        self.yrs = np.array([int(x[:4]) for x in self.days])
        self.didx = {x: i for i, x in enumerate(self.days)}
        H60 = pd.DataFrame(self.H).rolling(60, min_periods=1).max().to_numpy()
        L60 = pd.DataFrame(self.L).rolling(60, min_periods=1).min().to_numpy()
        H60[:60] = np.nan; L60[:60] = np.nan
        with np.errstate(invalid='ignore', divide='ignore'):
            self.rp60 = (Cf - L60) / (H60 - L60)
        # main-board EW daily return (eligible prev day, valid today), full history
        elig = np.zeros_like(self.valid)
        elig[1:] = self.main & self.valid[:-1] & ~self.ISST[:-1] & (Cf[:-1] >= 3) & self.valid[1:]
        cnt = elig.sum(axis=1)
        self.ew_r = np.where(cnt > 0, np.where(elig, R, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0)
        self.ew_r[0] = 0.0
        self.ew_cum = np.cumprod(1 + self.ew_r)
        print(f'data {cache} T={self.T} N={self.N} {self.days[0]}..{self.days[-1]}', flush=True)

    def mkt(self, en, win=20):
        """EW cumulative return over `win` trading days ending signal day en-1."""
        if en - 1 - win < 0: return None
        return float(self.ew_cum[en-1] / self.ew_cum[en-1-win] - 1)

    def _cand_cache(self, rp_thr):
        if not hasattr(self, '_cc'): self._cc = {}
        if rp_thr not in self._cc:
            out = {}
            for t in range(2, self.T):
                cand = np.where(self.LU[t-1] & ~self.LU[t-2] & self.main & self.valid[t-1]
                                & ~self.ISST[t-1] & (self.Cf[t-1] >= 3)
                                & np.isfinite(self.rp60[t-1]) & (self.rp60[t-1] <= rp_thr))[0]
                if len(cand): out[t] = cand
            self._cc[rp_thr] = out
        return self._cc[rp_thr]

    def pool(self, t0, t1):
        if not hasattr(self, '_pool'):
            self._pool = {}
            for t in range(1, self.T):
                U = np.where(self.main & self.valid[t-1] & ~self.ISST[t-1] & (self.Cf[t-1] >= 3))[0]
                self._pool[t] = [int(i) for i in U]
        return {t: self._pool[t] for t in range(max(t0, 1), min(t1, self.T))}

    def signals(self, rp_thr, lo, hi, t0, t1):
        sig = {}
        for t, cand in self._cand_cache(rp_thr).items():
            if t < t0 or t >= t1: continue
            op = self.O[t, cand] / self.Cf[t-1, cand]
            keep = cand[(op >= lo) & (op <= hi)]
            if len(keep): sig[t] = [int(i) for i in keep]
        return sig, self.pool(t0, t1)

    def exit_day(self, en, i, hold):
        x = en + hold
        while x < self.T and (not np.isfinite(self.C[x, i])
                              or (self.valid[x, i] and self.R[x, i] <= -0.095)):
            x += 1
        return x if x < self.T and np.isfinite(self.C[x, i]) else None

    def lot_fraction(self, p):
        if not np.isfinite(p) or p <= 0: return 0.0
        sh = int(CAPITAL // (p*100)) * 100
        return (sh*p/CAPITAL) if sh > 0 else 0.0

    def _finish(self, tl, cost):
        taken = []; free2 = -1
        for tr in tl:
            en, x, i = tr['en'], tr['ex'], tr['i']
            if en < free2: continue
            f = self.lot_fraction(self.O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=int(i), sym=self.syms[i], entry_date=self.days[en],
                              exit_date=self.days[x], r=float(self.C[x, i]/self.O[en, i]-1),
                              f=float(f), cost=float(cost), hold=int(x-en), yr=int(self.yrs[en])))
            free2 = x + 1
        eq = 1.0
        for tr in taken: eq *= 1 + tr['f']*(tr['r']-tr['cost'])
        return eq, taken

    def run_single(self, sig, hold, cost, s_period, e_period, seeds=range(30)):
        runs = []
        for sd in seeds:
            rng = np.random.default_rng(sd); tl = []; free = s_period
            for en in sorted(sig):
                if en < s_period or en >= e_period or en < free: continue
                idx = [i for i in sig[en] if np.isfinite(self.O[en, i])]
                if not idx: continue
                i = int(rng.choice(idx)); x = self.exit_day(en, i, hold)
                if x is None or x <= en: continue
                tl.append(dict(en=en, ex=x, i=int(i))); free = x + 1
            eq, taken = self._finish(tl, cost)
            runs.append(dict(seed=int(sd), terminal=float(eq), trades=taken))
        return runs

    def random_runs(self, sig, pool, hold, cost, s_period, e_period):
        runs = []
        for sd in range(30):
            rng = np.random.default_rng(1000+sd); tl = []; free = s_period
            for en in sorted(sig):
                if en < s_period or en >= e_period or en < free: continue
                idx = [i for i in pool.get(en, []) if np.isfinite(self.O[en, i])]
                if not idx: continue
                i = int(rng.choice(idx)); x = self.exit_day(en, i, hold)
                if x is None or x <= en: continue
                tl.append(dict(en=en, ex=x, i=int(i))); free = x + 1
            eq, taken = self._finish(tl, cost)
            runs.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
        return runs

    def ew(self, t0, t1):
        fac = float(np.prod(1 + self.ew_r[max(t0, 1):min(t1, self.T)]))
        daily = {t: float(self.ew_r[t]) for t in range(max(t0, 1), min(t1, self.T))}
        return fac, daily

def summarize(runs):
    terms = np.array([r['terminal'] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2]); mrun = runs[med_i]
    tr = mrun['trades']; rs = np.array([t['r'] for t in tr]) if tr else np.array([])
    eq = peak = 1.0; mdd = 0.0
    for t in tr:
        eq *= 1 + t['f']*(t['r']-t['cost']); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg_prod(years):
        vals = []
        for r in runs:
            fac = [1+t['f']*(t['r']-t['cost']) for t in r['trades'] if t['yr'] in years]
            vals.append(float(np.prod(fac)) if fac else 1.0)
        return round(float(np.median(vals)), 4)
    per_year = {str(y): seg_prod({y})
                for y in sorted(set(t['yr'] for r in runs for t in r['trades']))}
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                n_trades_median=int(np.median([len(r['trades']) for r in runs])),
                median_seed=int(mrun['seed']),
                max_drawdown_median_seed=round(float(mdd), 4),
                win_gross=round(float(np.mean(rs > 0)), 3) if len(rs) else None,
                mean_trade_gross=round(float(np.mean(rs)), 4) if len(rs) else None,
                seg_21_23=seg_prod({2021, 2022, 2023}), seg_24_26=seg_prod({2024, 2025, 2026}),
                per_year_median=per_year)

def weekly_t(data, runs_a, runs_b=None, ew_daily=None):
    def med_run(runs):
        terms = np.array([r['terminal'] for r in runs])
        return runs[int(np.argsort(terms)[len(terms)//2])]
    def wk(trades):
        out = {}
        for t in trades:
            y, m, d = map(int, t['entry_date'].split('-'))
            k = date(y, m, d).isocalendar()[:2]
            out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+t['f']*(t['r']-t['cost'])))
        return out
    A = wk(med_run(runs_a)['trades']); res = dict(weeks_a=len(A))
    if runs_b is not None:
        B = wk(med_run(runs_b)['trades']); ks = sorted(set(A) & set(B))
        diff = np.array([A[k]-B[k] for k in ks])
        res.update(weeks_common=len(ks), mean_diff=round(float(np.mean(diff)), 4),
                   t=round(float(np.mean(diff)/(np.std(diff, ddof=1)/np.sqrt(len(diff)))), 2)
                   if len(diff) > 1 else None)
    if ew_daily is not None:
        E = {}
        for t, r in ew_daily.items():
            y, m, d = map(int, data.days[t].split('-')); k = date(y, m, d).isocalendar()[:2]
            E[k] = E.get(k, 0.0) + math.log1p(r)
        ks = sorted(set(A) & set(E)); diff = np.array([A[k]-E[k] for k in ks])
        res.update(ew_weeks_common=len(ks), ew_mean_diff=round(float(np.mean(diff)), 4),
                   ew_t=round(float(np.mean(diff)/(np.std(diff, ddof=1)/np.sqrt(len(diff)))), 2)
                   if len(diff) > 1 else None)
    return res

def stats(vals):
    v = np.array(vals, dtype=float)
    if len(v) == 0: return dict(n=0)
    out = dict(n=int(len(v)), mean=round(float(np.mean(v)), 4),
               median=round(float(np.median(v)), 4), win=round(float(np.mean(v > 0)), 3),
               net05_mean=round(float(np.mean(v)-0.005), 4))
    if len(v) > 1 and np.std(v, ddof=1) > 0:
        out['t'] = round(float(np.mean(v)/(np.std(v, ddof=1)/np.sqrt(len(v)))), 2)
    return out

def regime(m):
    return 'down<-3%' if m < -0.03 else ('up>3%' if m > 0.03 else 'flat-3..3%')

# ---------- Part A: v2 baseline replication + regime stratification ----------
D = Data(f'{WORK}/data/cache_full5_v2.npz', f'{WORK}/bs_aligned_v2.npz')
t0 = D.didx['2021-01-04']; t1 = D.didx['2026-11-30']
sig, pool = D.signals(0.5, 0.96, 0.97, t0, t1)
print('SIGNALS', sum(len(v) for v in sig.values()), 'days', len(sig),
      '(116_deep: 247 signals / 186 days)', flush=True)

ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = D.exit_day(en, i, 1)
        if x and x > en and np.isfinite(D.O[en, i]):
            ev.append(dict(en=en, i=i, yr=int(D.yrs[en]), entry=D.days[en],
                           r=float(D.C[x, i]/D.O[en, i]-1), m20=D.mkt(en, 20),
                           m5=D.mkt(en, 5), m10=D.mkt(en, 10), m60=D.mkt(en, 60)))
print('EVENT_ALL', json.dumps(stats([e['r'] for e in ev])),
      '(116_deep mean 0.0126 median 0.0067 win 0.547 t 3.06)', flush=True)
print('M20_MISSING', sum(1 for e in ev if e['m20'] is None), flush=True)
for e in ev: e['reg'] = regime(e['m20'])

runs_by_cost = {}
for c in (0.0025, 0.005, 0.01):
    runs_by_cost[c] = D.run_single(sig, 1, c, t0, t1)
    print(f'BASE_COST {c}', json.dumps(summarize(runs_by_cost[c])), flush=True)
ewf, ewd = D.ew(t0, t1)
print('EW 2021-2026-11-30 no cost', round(ewf, 4), '(116_deep 1.3009)', flush=True)
rr = D.random_runs(sig, pool, 1, 0.005, t0, t1)
print('RANDOM 0.5', json.dumps(summarize(rr)), flush=True)
print('WEEKLY_T', json.dumps(weekly_t(D, runs_by_cost[0.005], rr, ewd)), flush=True)

# regime base rates: share of trading days (entry days in window) by regime, by year/segment
def day_regime_shares(years):
    days = [t for t in range(t0, t1) if D.yrs[t] in years and D.mkt(t, 20) is not None]
    g = defaultdict(int)
    for t in days: g[regime(D.mkt(t, 20))] += 1
    return dict(n_days=len(days),
                **{k: round(g[k]/len(days), 3) for k in ('down<-3%', 'flat-3..3%', 'up>3%')})

print('REGIME_EVENT_ALL', json.dumps({k: stats([e['r'] for e in ev if e['reg'] == k])
      for k in ('down<-3%', 'flat-3..3%', 'up>3%')}), flush=True)
for label, years in [('2021-23', {2021, 2022, 2023}), ('2024-26', {2024, 2025, 2026}),
                     ('2026', {2026}), ('2024-25', {2024, 2025})]:
    sub = [e for e in ev if e['yr'] in years]
    print(f'SEG {label} event', json.dumps(stats([e['r'] for e in sub])),
          'sig_share', json.dumps({k: round(np.mean([e['reg'] == k for e in sub]), 3)
                                   for k in ('down<-3%', 'flat-3..3%', 'up>3%')}),
          'day_share', json.dumps(day_regime_shares(years)), flush=True)
    print(f'SEG {label} by_regime', json.dumps(
        {k: stats([e['r'] for e in sub if e['reg'] == k])
         for k in ('down<-3%', 'flat-3..3%', 'up>3%')}), flush=True)

for y in range(2021, 2027):
    sub = [e for e in ev if e['yr'] == y]
    print(f'YEAR {y} event', json.dumps(stats([e['r'] for e in sub])),
          'sig_share', json.dumps({k: round(np.mean([e['reg'] == k for e in sub]), 3)
                                   for k in ('down<-3%', 'flat-3..3%', 'up>3%')}),
          'day_share', json.dumps(day_regime_shares({y})),
          'm20_mean', round(float(np.mean([e['m20'] for e in sub])), 4), flush=True)
    print(f'YEAR {y} by_regime', json.dumps(
        {k: stats([e['r'] for e in sub if e['reg'] == k])
         for k in ('down<-3%', 'flat-3..3%', 'up>3%')}), flush=True)

# Oaxaca-Blinder: late(24-26) - early(21-23) event mean diff = composition + within
early = [e for e in ev if e['yr'] <= 2023]; late = [e for e in ev if e['yr'] >= 2024]
regs = ('down<-3%', 'flat-3..3%', 'up>3%')
wE = {k: np.mean([e['reg'] == k for e in early]) for k in regs}
wL = {k: np.mean([e['reg'] == k for e in late]) for k in regs}
muE = {k: np.mean([e['r'] for e in early if e['reg'] == k]) for k in regs}
muL = {k: np.mean([e['r'] for e in late if e['reg'] == k]) for k in regs}
diff = np.mean([e['r'] for e in late]) - np.mean([e['r'] for e in early])
comp = sum((wL[k]-wE[k])*muE[k] for k in regs)          # mix shift at early means
within = sum(wL[k]*(muL[k]-muE[k]) for k in regs)        # within-regime decay at late mix
cf_late_at_early_mix = sum(wE[k]*muL[k] for k in regs)   # counterfactual late mean
cf_early_at_late_mix = sum(wL[k]*muE[k] for k in regs)
print('DECOMP late-early diff', round(float(diff), 4),
      'composition', round(float(comp), 4), 'within', round(float(within), 4),
      'comp_share_of_diff', round(float(comp/diff), 3) if diff else None,
      'cf_late_at_early_mix_mean', round(float(cf_late_at_early_mix), 4),
      'cf_early_at_late_mix_mean', round(float(cf_early_at_late_mix), 4),
      'early_mean', round(float(np.mean([e["r"] for e in early])), 4),
      'late_mean', round(float(np.mean([e["r"] for e in late])), 4), flush=True)
# same for 2026 vs 2021-25
base = [e for e in ev if e['yr'] <= 2025]; y26 = [e for e in ev if e['yr'] == 2026]
wB = {k: np.mean([e['reg'] == k for e in base]) for k in regs}
w26 = {k: np.mean([e['reg'] == k for e in y26]) for k in regs}
muB = {k: np.mean([e['r'] for e in base if e['reg'] == k]) for k in regs}
mu26 = {k: np.mean([e['r'] for e in y26 if e['reg'] == k]) for k in regs}
diff26 = np.mean([e['r'] for e in y26]) - np.mean([e['r'] for e in base])
comp26 = sum((w26[k]-wB[k])*muB[k] for k in regs)
within26 = sum(w26[k]*(mu26[k]-muB[k]) for k in regs)
print('DECOMP2026 2026-vs-2021-25 diff', round(float(diff26), 4),
      'composition', round(float(comp26), 4), 'within', round(float(within26), 4),
      'comp_share_of_diff', round(float(comp26/diff26), 3) if diff26 else None,
      'cf_2026_at_base_mix_mean', round(float(sum(wB[k]*mu26[k] for k in regs)), 4),
      'base_mean', round(float(np.mean([e["r"] for e in base])), 4),
      'y2026_mean', round(float(np.mean([e["r"] for e in y26])), 4), flush=True)

# continuous m20: correlation, quintiles, OLS with cluster-by-entry-day SE
r = np.array([e['r'] for e in ev]); m = np.array([e['m20'] for e in ev])
late_d = np.array([1.0 if e['yr'] >= 2024 else 0.0 for e in ev])
print('CORR r~m20', round(float(np.corrcoef(r, m)[0, 1]), 3),
      'corr late-only', round(float(np.corrcoef(r[late_d == 1], m[late_d == 1])[0, 1]), 3),
      'corr early-only', round(float(np.corrcoef(r[late_d == 0], m[late_d == 0])[0, 1]), 3),
      flush=True)
qs = np.quantile(m, [0, .2, .4, .6, .8, 1])
for qi in range(5):
    sel = (m >= qs[qi]) & (m <= qs[qi+1] if qi == 4 else m < qs[qi+1])
    print(f'M20_QUINTILE Q{qi+1} range [{round(float(qs[qi]),4)},{round(float(qs[qi+1]),4)}]',
          json.dumps(stats(r[sel])),
          'late_share', round(float(np.mean(late_d[sel])), 3), flush=True)

def ols_cluster(X, y, clusters, names):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    meat = np.zeros((X.shape[1], X.shape[1]))
    for c in set(clusters):
        sel = np.array([cl == c for cl in clusters])
        s = X[sel].T @ resid[sel]; meat += np.outer(s, s)
    G = len(set(clusters)); N, K = X.shape
    V = XtX_inv @ meat @ XtX_inv * (G/(G-1)) * ((N-1)/(N-K))
    se = np.sqrt(np.diag(V))
    return {names[j]: dict(coef=round(float(beta[j]), 4), se_cl=round(float(se[j]), 4),
                           t_cl=round(float(beta[j]/se[j]), 2)) for j in range(K)}

clusters = [e['en'] for e in ev]
print('OLS r~m20', json.dumps(ols_cluster(
    np.column_stack([np.ones(len(r)), m]), r, clusters, ['const', 'm20'])), flush=True)
print('OLS r~m20+late+m20xlate', json.dumps(ols_cluster(
    np.column_stack([np.ones(len(r)), m, late_d, m*late_d]), r, clusters,
    ['const', 'm20', 'late24-26', 'm20_x_late'])), flush=True)
up = np.array([1.0 if e['reg'] == 'up>3%' else 0.0 for e in ev])
dn = np.array([1.0 if e['reg'] == 'down<-3%' else 0.0 for e in ev])
print('OLS r~down+up+late (flat base)', json.dumps(ols_cluster(
    np.column_stack([np.ones(len(r)), dn, up, late_d]), r, clusters,
    ['const_flat_early', 'down', 'up', 'late24-26'])), flush=True)
print('OLS r~down+up+late+downxlate+upxlate', json.dumps(ols_cluster(
    np.column_stack([np.ones(len(r)), dn, up, late_d, dn*late_d, up*late_d]), r, clusters,
    ['const_flat_early', 'down', 'up', 'late', 'down_x_late', 'up_x_late'])), flush=True)

# alternative trend windows / sign (robustness, count as trials)
for wname in ('m5', 'm10', 'm60'):
    sub = [e for e in ev if e[wname] is not None]
    print(f'ALT_{wname} by_regime', json.dumps(
        {k: stats([e['r'] for e in sub if regime(e[wname]) == k]) for k in regs}),
        'corr', round(float(np.corrcoef([e['r'] for e in sub],
                                        [e[wname] for e in sub])[0, 1]), 3), flush=True)
print('ALT_m20_sign', json.dumps(
    {'m20<0': stats([e['r'] for e in ev if e['m20'] < 0]),
     'm20>=0': stats([e['r'] for e in ev if e['m20'] >= 0])}), flush=True)

# portfolio-level regime-filtered variants (post-hoc diagnostic; 116 already saw up>3% weak)
def filter_sig(sig_in, pred):
    return {en: v for en, v in sig_in.items() if pred(D.mkt(en, 20))}
gates = {'all': lambda m: True, 'excl_up(m20<=3%)': lambda m: m <= 0.03,
         'down_only(m20<-3%)': lambda m: m < -0.03,
         'flat_only': lambda m: -0.03 <= m <= 0.03,
         'up_only(m20>3%)': lambda m: m > 0.03}
for gname, pred in gates.items():
    gs = filter_sig(sig, pred)
    print(f'GATE {gname} signals', sum(len(v) for v in gs.values()), 'days', len(gs), flush=True)
    for c in (0.0025, 0.005, 0.01):
        print(f'GATE {gname} cost {c}',
              json.dumps(summarize(D.run_single(gs, 1, c, t0, t1))), flush=True)

# ---------- Part B: 9y rolling OOS, regime gate chosen on prior 3y ----------
D9 = Data(f'{WORK}/data/cache_full5_9y.npz', f'{WORK}/bs_aligned_9y.npz')
def yb(y):
    idx = [i for i, d in enumerate(D9.days) if int(d[:4]) == y]
    return idx[0], idx[-1]+1
CAP = D9.didx['2026-11-30']
gates9 = {'all': lambda m: True, 'excl_up': lambda m: m <= 0.03,
          'down_only': lambda m: m < -0.03, 'flat_only': lambda m: -0.03 <= m <= 0.03}
def sig9(s0, s1, pred):
    s, _ = D9.signals(0.5, 0.96, 0.97, s0, s1)
    return {en: v for en, v in s.items()
            if D9.mkt(en, 20) is not None and pred(D9.mkt(en, 20))}
yearly = {'fitted_gate': defaultdict(list), 'fixed_all': defaultdict(list),
          'fixed_excl_up': defaultdict(list)}
trials = 0
for test_y in range(2021, 2027):
    tr0, _ = yb(test_y-3); _, tr1 = yb(test_y-1)
    te0, te1 = yb(test_y); te1 = min(te1, CAP)
    train = []
    for gname, pred in gates9.items():
        sm = summarize(D9.run_single(sig9(tr0, tr1, pred), 1, 0.005, tr0, tr1)); trials += 1
        train.append((gname, sm['terminal_median']))
    train.sort(key=lambda kv: -kv[1]); chosen = train[0][0]
    line = dict(test_year=test_y, chosen_gate=chosen, train_medians=dict(train))
    for label, pred in [('fitted_gate', gates9[chosen]), ('fixed_all', gates9['all']),
                        ('fixed_excl_up', gates9['excl_up'])]:
        s_te = sig9(te0, te1, pred)
        for c in (0.0025, 0.005, 0.01):
            r_te = D9.run_single(s_te, 1, c, te0, te1); trials += 1
            yearly[label][c].append([x['terminal'] for x in r_te])
            if c == 0.005: line[label+'_med05'] = summarize(r_te)['terminal_median']
        line[label+'_signals'] = sum(len(v) for v in s_te.values())
    print('ROLLING_GATE', json.dumps(line), flush=True)
for label in yearly:
    for c in (0.0025, 0.005, 0.01):
        per_seed = [float(np.prod([yearly[label][c][y][sd] for y in range(6)]))
                    for sd in range(30)]
        print(f'ROLLING_STITCHED {label} cost {c} median '
              f'{round(float(np.median(per_seed)),4)} p10 '
              f'{round(float(np.percentile(per_seed,10)),4)} p90 '
              f'{round(float(np.percentile(per_seed,90)),4)}', flush=True)
print('TRIALS rolling gate evals', trials,
      '(6 windows x (4 train gates + 3 labels x 3 costs)); regime bins/windows/gates '
      'in Part A are stratifications of the same 247 signals, no parameter search',
      flush=True)
print('DONE 241', flush=True)
