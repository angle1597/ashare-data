#!/usr/bin/env python3
"""275: W4 rolling OOS (yearly fixed params), re-reported in 62 caliber (236).
W4 fixed (116_deep engine口径): signal day t-1 limit-up (ret>=9.5%), t-2 not limit-up,
rp60<=0.5, main-board, point-in-time non-ST, price>=3, valid; entry t open with
open/prevclose in [0.96,0.97]; exit close en+1 (defer missing/limit-down), T+1 executable.
Single stock 1万, 100-share lot, two-pass, 30 seeds. Cost = roundtrip fraction.
Rolling caliber = 236 baseline_62: params frozen, each calendar year 2023-2026
standalone (capital reset), 0.5% median/p10/p90/mdd/ntr, cum = product of medians.
Also printed: 2021-2022 standalone (supplement), 0.25%/1% yearly, per-seed stitched
product (same seed across years) as cross-check. No refit, no parameter search;
params were discovered on full sample historically, so this is pseudo-OOS stability,
not selection OOS."""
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
    mdds = []  # 62/236 caliber: median of per-seed max drawdown
    for r_ in runs:
        e2 = p2 = 1.0; m2 = 0.0
        for t in r_['trades']:
            e2 *= 1 + t['f']*(t['r']-t['cost']); p2 = max(p2, e2); m2 = min(m2, e2/p2-1)
        mdds.append(m2)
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
                mdd_med_across_seeds=round(float(np.median(mdds)), 4),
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

# ---------- 275 main: v2 baseline replication + yearly fixed-param standalone ----------
D = Data(f'{WORK}/data/cache_full5_v2.npz', f'{WORK}/bs_aligned_v2.npz')
t0 = D.didx['2021-01-04']; t1 = D.didx['2026-11-30']
sig, pool = D.signals(0.5, 0.96, 0.97, t0, t1)
print('SIGNALS', sum(len(v) for v in sig.values()), 'days', len(sig),
      '(241/116_deep: 247 signals / 186 days)', flush=True)

ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = D.exit_day(en, i, 1)
        if x and x > en and np.isfinite(D.O[en, i]):
            ev.append(dict(en=en, yr=int(D.yrs[en]),
                           r=float(D.C[x, i]/D.O[en, i]-1)))
print('EVENT_ALL', json.dumps(stats([e['r'] for e in ev])),
      '(241: n 247 mean 0.0126 median 0.0067 win 0.547 t 3.06)', flush=True)
for y in range(2021, 2027):
    sub = [e for e in ev if e['yr'] == y]
    print(f'EVENT_YEAR {y}', json.dumps(stats([e['r'] for e in sub])), flush=True)

runs_by_cost = {}
for c in (0.0025, 0.005, 0.01):
    runs_by_cost[c] = D.run_single(sig, 1, c, t0, t1)
    print(f'BASE_COST {c}', json.dumps(summarize(runs_by_cost[c])), flush=True)
ewf, ewd = D.ew(t0, t1)
print('EW 2021-2026-11-30 no cost', round(ewf, 4), '(241: 1.3009)', flush=True)
rr = D.random_runs(sig, pool, 1, 0.005, t0, t1)
print('RANDOM 0.5', json.dumps(summarize(rr)), flush=True)
print('WEEKLY_T', json.dumps(weekly_t(D, runs_by_cost[0.005], rr, ewd)), flush=True)

# yearly standalone, fixed params, capital reset each year (62/236 caliber)
def year_bounds(y):
    idx = [i for i in range(t0, t1) if D.yrs[i] == y]
    return idx[0], idx[-1] + 1

yearly_terms = {}   # (year,cost) -> [terminal per seed]
for y in range(2021, 2027):
    y0, y1 = year_bounds(y)
    ysig = {en: v for en, v in sig.items() if y0 <= en < y1}
    print(f'YEAR_STANDALONE {y} window {D.days[y0]}..{D.days[y1-1]} signals',
          sum(len(v) for v in ysig.values()), 'days', len(ysig), flush=True)
    for c in (0.0025, 0.005, 0.01):
        runs = D.run_single(ysig, 1, c, y0, y1)
        yearly_terms[(y, c)] = [r['terminal'] for r in runs]
        print(f'YEAR_STANDALONE {y} cost {c}', json.dumps(summarize(runs)), flush=True)

for label, years in [('2023-2026_62caliber', range(2023, 2027)),
                     ('2021-2026_supplement', range(2021, 2027))]:
    for c in (0.0025, 0.005, 0.01):
        meds = [float(np.median(yearly_terms[(y, c)])) for y in years]
        cum_med = float(np.prod(meds))
        per_seed = [float(np.prod([yearly_terms[(y, c)][sd] for y in years]))
                    for sd in range(30)]
        print(f'ROLLING {label} cost {c} yearly_medians',
              json.dumps({str(y): round(m, 4) for y, m in zip(years, meds)}),
              'cum_product_of_medians', round(cum_med, 4),
              'stitched_per_seed median', round(float(np.median(per_seed)), 4),
              'p10', round(float(np.percentile(per_seed, 10)), 4),
              'p90', round(float(np.percentile(per_seed, 90)), 4), flush=True)

print('REF_62_236 rolling fixed-param yearly standalone 0.5%: '
      '2023 med 1.08 p10 1.044 p90 1.129 mdd_med -0.1 ntr 106; '
      '2024 med 1.239 p10 1.172 p90 1.359 mdd_med -0.207 ntr 99; '
      '2025 med 1.639 p10 1.429 p90 1.876 mdd_med -0.108 ntr 147; '
      '2026 med 0.989 p10 0.903 p90 1.06 mdd_med -0.147 ntr 90; '
      'cum_product_of_medians 2.169 (copied from helper-236 output.txt)', flush=True)
print('TRIALS: 1 fixed parameter set, no search; baseline 3 costs + random 1 + '
      'yearly standalone 6 years x 3 costs, each 30 seeds', flush=True)
print('DONE 275', flush=True)
