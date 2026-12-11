#!/usr/bin/env python3
"""HELPER_TODO 119: W4 slippage & capacity (minute VWAP repricing).

Frozen definitions (written before running):
- W4 fixed params, verbatim 116/116-deep: t-1 limit-up (>=+9.5%), t-2 not,
  rp60<=0.5, main-board, point-in-time non-ST, price>=3; entry t open with
  open/prevclose in [0.96,0.97], entry in [2021-01-04,2026-11-30);
  exit en+1 close (defer missing/limit-down), T+1 executable.
  Selection: two-pass, 30 seeds, single stock (same trades as 116).
- Minute data: HF vessel888/china-a-share-1min-ohlcv (ends 2026-08-07),
  ONLY W4 signal stocks, streamed per stock (extract signal dates, delete
  raw). Local pilot files reused when present. 403/429: stop, no bypass.
- VWAP_k = sum(turnover)/sum(volume) over first k 1-min bars from 09:30,
  k=1,3,5. Daily cache prices are forward-adjusted, minute prices raw:
  slip_k = VWAP_k/minute_open - 1 (signed, same-day basis), repriced entry
  in adjusted terms = daily_open*VWAP_k/minute_open, gross return =
  exit_close/entry_adj - 1. Lot/share counts use raw VWAP price. Uncovered signals keep open price in the
  hybrid terminal (coverage disclosed) + imputation sensitivity at covered
  mean/p90 slip. Clean comparison = covered subset only.
- Explicit fee c (commission+stamp+exit-side, assumption) subtracted on top
  of VWAP entry; breakeven c* by bisection on 30-seed median terminal
  (full) / segment factor median (2024-26), vs 116-deep total-cost
  breakeven 1.462% full / 0.912% late. Exit-side auction slip not measured.
- Capacity: capital 100k/500k/2M CNY, single position, buy amount capped at
  1% of prior-5-day mean amount (baostock amt, days en-5..en-1, known at
  entry), 100-share lot at VWAP_5 (open if uncovered), rest cash.
  Participation = buy amount / first-5-min turnover (covered only);
  buy > 5-min turnover = cannot fill within 5 min even at 100%.
- Trial count: no parameter search; repricing scenarios only
  (3 VWAP x costs, 3 capitals). Rerun uses results/minute_extract.csv
  cache if present (no re-download).
"""
import csv, json, math, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import numpy as np

WORK = '/home/hatch/workspace/18w-work'
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_CSV = os.path.join(HERE, 'results', 'minute_extract.csv')
HF_LOCAL = '/home/hatch/workspace/expert-lane-B/hfdata'
TMP = '/tmp/hf119'

# ---------- W4 engine (verbatim口径 116/117/118) ----------
class Data:
    def __init__(self, cache, bs):
        d = np.load(cache, allow_pickle=False)
        self.O, self.C, self.H, self.L, self.V = (d[k].astype(float) for k in 'OCHLV')
        self.days = [str(x)[:10] for x in d['days']]; self.syms = [str(s) for s in d['syms']]
        self.T, self.N = self.C.shape
        b = np.load(bs, allow_pickle=False); self.ISST = b['isST'].astype(bool)
        self.amt = b['amt'].astype(float)
        assert list(b['days']) == self.days and list(b['syms']) == self.syms
        self.main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in self.syms])
        Cf = self.C.copy()
        for t in range(1, self.T):
            m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
        self.Cf = Cf
        R = np.zeros_like(self.C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
        self.R = R; self.valid = np.isfinite(self.C) & (np.abs(R) <= 0.25)
        self.LU = self.valid & (R >= 0.095)
        self.yrs = np.array([int(x[:4]) for x in self.days])
        self.didx = {x: i for i, x in enumerate(self.days)}
        H60 = np.full_like(self.C, np.nan); L60 = np.full_like(self.C, np.nan)
        for t in range(60, self.T):
            H60[t] = np.nanmax(self.H[t-59:t+1], axis=0); L60[t] = np.nanmin(self.L[t-59:t+1], axis=0)
        with np.errstate(invalid='ignore', divide='ignore'):
            self.rp60 = (Cf-L60)/(H60-L60)
        print(f'data T={self.T} N={self.N} {self.days[0]}..{self.days[-1]}', flush=True)
    def signals(self, t0, t1):
        sig = {}
        for t in range(max(t0, 2), t1):
            cand = np.where(self.LU[t-1] & ~self.LU[t-2] & self.main & self.valid[t-1]
                            & ~self.ISST[t-1] & (self.Cf[t-1] >= 3)
                            & np.isfinite(self.rp60[t-1]) & (self.rp60[t-1] <= 0.5))[0]
            if not len(cand): continue
            op = self.O[t, cand]/self.Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
        return sig
    def pool(self, t0, t1):
        out = {}
        for t in range(max(t0, 1), t1):
            U = np.where(self.main & self.valid[t-1] & ~self.ISST[t-1] & (self.Cf[t-1] >= 3))[0]
            out[t] = [int(i) for i in U]
        return out
    def exit_day(self, en, i):
        x = en+1
        while x < self.T and (not np.isfinite(self.C[x, i]) or (self.valid[x, i] and self.R[x, i] <= -0.095)):
            x += 1
        return x if x < self.T and np.isfinite(self.C[x, i]) else None
    def run_single(self, sig, t0, t1, pool=None, seed0=0):
        """Two-pass selection identical to 116; returns per-seed trade lists
        (en, ex, i). pool!=None => random control (seed0=1000)."""
        runs = []
        for sd in range(30):
            rng = np.random.default_rng(seed0+sd); tl = []; free = t0
            for en in sorted(sig):
                if en < t0 or en >= t1 or en < free: continue
                src = pool.get(en, []) if pool is not None else sig[en]
                idx = [i for i in src if np.isfinite(self.O[en, i])]
                if not idx: continue
                i = int(rng.choice(idx)); x = self.exit_day(en, i)
                if x is None or x <= en: continue
                tl.append((en, x, i)); free = x+1
            taken = []; free2 = t0
            for en, x, i in tl:
                if en < free2: continue
                p = self.O[en, i]
                if int(10000//(p*100)) <= 0: continue
                taken.append((en, x, i)); free2 = x+1
            runs.append(taken)
        return runs
    def ew(self, t0, t1):
        fac = 1.0; daily = {}
        for t in range(max(t0, 1), t1):
            m = self.main & self.valid[t-1] & ~self.ISST[t-1] & (self.Cf[t-1] >= 3) & self.valid[t]
            r = float(np.mean(self.R[t, m])) if m.sum() else 0.0
            daily[t] = r; fac *= 1+r
        return fac, daily

def lot_frac(price, capital):
    sh = int(capital//(price*100))*100
    return sh, (sh*price/capital if sh > 0 else 0.0)

# ---------- minute extraction ----------
stop_flag = threading.Event(); stop_reason = []
def extract_stock(args):
    sym, dates = args
    code = sym[-6:]; ex = 'SH' if sym.startswith('sh') else 'SZ'
    import pandas as pd
    local = None
    for cand in (os.path.join(HF_LOCAL, code+'.parquet'),
                 os.path.join(HF_LOCAL, 'data/stock_1m', ex, code+'.parquet')):
        if os.path.exists(cand): local = cand; break
    path, downloaded = local, False
    if path is None:
        if stop_flag.is_set(): return sym, [], 'skipped_stop'
        try:
            from huggingface_hub import hf_hub_download
            path = hf_hub_download('vessel888/china-a-share-1min-ohlcv',
                                   f'data/stock_1m/{ex}/{code}.parquet',
                                   repo_type='dataset', local_dir=TMP)
            downloaded = True
        except Exception as e:
            msg = f'{type(e).__name__}: {str(e)[:160]}'
            if '403' in msg or '429' in msg:
                stop_flag.set(); stop_reason.append(msg)
            return sym, [], 'download_fail '+msg
    try:
        df = pd.read_parquet(path, columns=['timestamp','open','volume','turnover'])
    except Exception as e:
        return sym, [], f'read_fail {type(e).__name__}: {str(e)[:120]}'
    finally:
        if downloaded:
            try: os.remove(path)
            except OSError: pass
    df = df[df.timestamp.dt.strftime('%Y-%m-%d').isin(dates)]
    rows = []
    if len(df):
        df = df.assign(d=df.timestamp.dt.strftime('%Y-%m-%d'),
                       hm=df.timestamp.dt.strftime('%H:%M'))
        for dstr, g in df.groupby('d'):
            g = g[g.hm.isin(['09:30','09:31','09:32','09:33','09:34'])].sort_values('hm')
            if g.empty or g.hm.iloc[0] != '09:30': continue
            rec = dict(sym=sym, date=dstr, n_bars=len(g),
                       min_open=float(g.open.iloc[0]))
            for k in (1, 3, 5):
                gg = g.head(k)
                vol = float(gg.volume.sum()); turn = float(gg.turnover.sum())
                rec[f'vwap{k}'] = turn/vol if vol > 0 else float('nan')
                rec[f'turn{k}'] = turn; rec[f'vol{k}'] = vol
            rows.append(rec)
    return sym, rows, 'ok_local' if local else 'ok_download'

def get_minutes(sig_rows):
    if os.path.exists(CACHE_CSV):
        with open(CACHE_CSV) as f:
            rows = list(csv.DictReader(f))
        for r in rows:
            for k in ('n_bars','min_open','vwap1','vwap3','vwap5','turn1','turn3','turn5','vol1','vol3','vol5'):
                r[k] = float(r[k])
        print(f'minute cache loaded {len(rows)} rows from {CACHE_CSV}', flush=True)
        return rows, {'cache': len(rows)}
    by_sym = {}
    for dstr, sym in sig_rows: by_sym.setdefault(sym, set()).add(dstr)
    print(f'downloading/streaming {len(by_sym)} signal stocks (12 workers)...', flush=True)
    os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.dirname(CACHE_CSV), exist_ok=True)
    all_rows, status = [], {}
    with ThreadPoolExecutor(12) as ex:
        for n, (sym, rows, st) in enumerate(ex.map(extract_stock, sorted(by_sym.items())), 1):
            status[sym] = st; all_rows += rows
            if n % 40 == 0: print(f'  {n}/{len(by_sym)} stocks, rows={len(all_rows)}', flush=True)
    all_rows.sort(key=lambda r: (r['date'], r['sym']))
    with open(CACHE_CSV, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['sym','date','n_bars','min_open','vwap1','vwap3','vwap5',
                                          'turn1','turn3','turn5','vol1','vol3','vol5'])
        w.writeheader(); w.writerows(all_rows)
    from collections import Counter
    print('stock status', Counter(v.split()[0] for v in status.values()), flush=True)
    for s, v in sorted(status.items()):
        if not v.startswith('ok'): print('  FAIL', s, v, flush=True)
    if stop_reason: print('STOP 403/429:', stop_reason, flush=True)
    return all_rows, status

# ---------- repricing ----------
def terminal_stats(D, runs, price_fn, cost, capital=10000.0, cap_fn=None):
    """price_fn(en,i)->entry price; cap_fn(en,i)->max buy yuan or None.
    Returns dict with median/p10/p90/segments/years/mdd(median seed)."""
    terms, seg_a, seg_b, years = [], [], [], {}
    per_run = []
    for taken in runs:
        eq = fa = fb = 1.0; yf = {}; facs = []
        for en, x, i in taken:
            p, praw = price_fn(en, i)
            budget = capital if cap_fn is None else min(capital, cap_fn(en, i))
            sh = int(budget//(praw*100))*100
            f = sh*praw/capital if sh > 0 else 0.0
            r = float(D.C[x, i]/p - 1)
            fac = 1 + f*(r - cost); facs.append(fac)
            eq *= fac
            yr = int(D.yrs[en]); yf[yr] = yf.get(yr, 1.0)*fac
            if yr <= 2023: fa *= fac
            else: fb *= fac
        terms.append(eq); seg_a.append(fa); seg_b.append(fb); per_run.append((eq, facs))
        for y, v in yf.items(): years.setdefault(y, []).append(v)
    terms = np.array(terms)
    med_i = int(np.argsort(terms)[len(terms)//2])
    eq = peak = 1.0; mdd = 0.0; uw = max_uw = 0
    for fac in per_run[med_i][1]:
        eq *= fac; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        uw = uw+1 if eq < peak else 0; max_uw = max(max_uw, uw)
    return dict(median=round(float(np.median(terms)),4),
                p10=round(float(np.percentile(terms,10)),4),
                p90=round(float(np.percentile(terms,90)),4),
                seg21_23=round(float(np.median(seg_a)),4),
                seg24_26=round(float(np.median(seg_b)),4),
                years={str(y): round(float(np.median(v)),4) for y, v in sorted(years.items())},
                mdd_median_seed=round(float(mdd),4), max_underwater_trades=int(max_uw),
                median_seed=int(med_i), n_trades_median=int(np.median([len(r) for r in runs])))

def breakeven(D, runs, price_fn, years=None):
    def med_at(c):
        vals = []
        for taken in runs:
            eq = 1.0
            for en, x, i in taken:
                if years and int(D.yrs[en]) not in years: continue
                p, praw = price_fn(en, i); _, f = lot_frac(praw, 10000.0)
                eq *= 1 + f*(float(D.C[x, i]/p - 1) - c)
            vals.append(eq)
        return float(np.median(vals))
    lo, hi = -0.02, 0.05
    for _ in range(60):
        mid = (lo+hi)/2
        if med_at(mid) > 1: lo = mid
        else: hi = mid
    return round((lo+hi)/2, 5)

def stats(a):
    a = np.array(a, dtype=float)
    if not len(a): return dict(n=0)
    return dict(n=int(len(a)), mean=round(float(np.mean(a)),5),
                median=round(float(np.median(a)),5),
                p90=round(float(np.percentile(a,90)),5),
                p10=round(float(np.percentile(a,10)),5),
                share_pos=round(float(np.mean(a > 0)),3))

def main():
    D = Data(f'{WORK}/data/cache_full5_v2.npz', f'{WORK}/bs_aligned_v2.npz')
    t0, t1 = D.didx['2021-01-04'], D.didx['2026-11-30']
    sig = D.signals(t0, t1)
    sig_rows = [(D.days[en], D.syms[i]) for en in sorted(sig) for i in sig[en]]
    print(f'SIGNALS {len(sig_rows)} days {len(sig)} unique_syms {len(set(s for _,s in sig_rows))}')
    print(f'SIGNALS after HF end 2026-08-07: {sum(1 for d,_ in sig_rows if d > "2026-08-07")}')
    mins, status = get_minutes(sig_rows)
    mmap = {(r['date'], r['sym']): r for r in mins}
    # event layer
    ev = []
    for en in sorted(sig):
        for i in sig[en]:
            x = D.exit_day(en, i)
            if x is None: continue
            dstr, sym = D.days[en], D.syms[i]
            m = mmap.get((dstr, sym))
            rec = dict(en=en, ex=x, i=i, sym=sym, entry_date=dstr, exit_date=D.days[x],
                       yr=int(D.yrs[en]), open=float(D.O[en, i]),
                       exit_close=float(D.C[x, i]),
                       r_open=float(D.C[x, i]/D.O[en, i]-1),
                       amt_entry=float(D.amt[en, i]),
                       amt_prior5=float(np.nanmean(D.amt[en-5:en, i])),
                       covered=bool(m and np.isfinite(m['vwap5'])))
            if rec['covered']:
                for k in (1, 3, 5):
                    rec[f'vwap{k}_raw'] = m[f'vwap{k}']; rec[f'turn{k}'] = m[f'turn{k}']
                    rec[f'vwap{k}'] = rec['open']*m[f'vwap{k}']/m['min_open']
                    rec[f'slip{k}'] = m[f'vwap{k}']/m['min_open']-1
                    rec[f'r_vwap{k}'] = rec['exit_close']/rec[f'vwap{k}']-1
                rec['min_open'] = m['min_open']; rec['n_bars'] = int(m['n_bars'])
            ev.append(rec)
    cov = [e for e in ev if e['covered']]
    print(f'COVERAGE events {len(cov)}/{len(ev)} = {len(cov)/len(ev):.4f}')
    for y in range(2021, 2027):
        ey = [e for e in ev if e['yr'] == y]; cy = [e for e in ey if e['covered']]
        print(f'COVERAGE {y} {len(cy)}/{len(ey)}')
    for lab, ys in [('2021-23', {2021,2022,2023}), ('2024-26', {2024,2025,2026})]:
        ey = [e for e in ev if e['yr'] in ys]; cy = [e for e in ey if e['covered']]
        print(f'COVERAGE {lab} {len(cy)}/{len(ey)} = {len(cy)/max(len(ey),1):.4f}')
    print('MIN_OPEN vs daily open diff (covered):',
          json.dumps(stats([e['min_open']/e['open']-1 for e in cov])))
    print('N_BARS<5 covered:', sum(1 for e in cov if e['n_bars'] < 5))
    for k in (1, 3, 5):
        print(f'SLIP{k} all', json.dumps(stats([e[f"slip{k}"] for e in cov])))
        for lab, ys in [('2021-23', {2021,2022,2023}), ('2024-26', {2024,2025,2026})]:
            print(f'SLIP{k} {lab}', json.dumps(stats([e[f"slip{k}"] for e in cov if e["yr"] in ys])))
        for y in range(2021, 2027):
            print(f'SLIP{k} {y}', json.dumps(stats([e[f"slip{k}"] for e in cov if e["yr"] == y])))
    print('EVENT r_open all', json.dumps(stats([e['r_open'] for e in ev])))
    print('EVENT r_open covered-subset', json.dumps(stats([e['r_open'] for e in cov])))
    for k in (1, 3, 5):
        print(f'EVENT r_vwap{k} covered-subset', json.dumps(stats([e[f"r_vwap{k}"] for e in cov])))
    # runs + repricing (hybrid: uncovered at open)
    runs = D.run_single(sig, t0, t1)
    evmap = {(e['en'], e['i']): e for e in ev}
    def price_open(en, i):
        e = evmap.get((en, i))
        return float(D.O[en, i]), (e['min_open'] if e and e['covered'] else float(D.O[en, i]))
    def mk_price(k, impute=None):
        def fn(en, i):
            e = evmap.get((en, i))
            if e and e['covered']: return e[f'vwap{k}'], e[f'vwap{k}_raw']
            if impute is not None:
                p = float(D.O[en, i])*(1+impute); return p, p
            return float(D.O[en, i]), float(D.O[en, i])
        return fn
    print('BASE open-price (replicate 116):')
    for c in (0.0025, 0.005, 0.01):
        print(f'  cost {c}', json.dumps(terminal_stats(D, runs, price_open, c)))
    slip_mean = {k: float(np.mean([e[f'slip{k}'] for e in cov])) for k in (1,3,5)}
    slip_p90 = {k: float(np.percentile([e[f'slip{k}'] for e in cov], 90)) for k in (1,3,5)}
    for k in (1, 3, 5):
        print(f'VWAP{k} hybrid (uncovered=open):')
        for c in (0.001, 0.0025, 0.005, 0.01):
            print(f'  fee {c}', json.dumps(terminal_stats(D, runs, mk_price(k), c)))
        print(f'VWAP{k} impute-uncovered-at-mean-slip {slip_mean[k]:.5f} fee0.001',
              json.dumps(terminal_stats(D, runs, mk_price(k, slip_mean[k]), 0.001)))
        print(f'VWAP{k} impute-uncovered-at-p90-slip {slip_p90[k]:.5f} fee0.001',
              json.dumps(terminal_stats(D, runs, mk_price(k, slip_p90[k]), 0.001)))
        be_full = breakeven(D, runs, mk_price(k)); be_late = breakeven(D, runs, mk_price(k), {2024,2025,2026})
        be_early = breakeven(D, runs, mk_price(k), {2021,2022,2023})
        print(f'BREAKEVEN fee-budget VWAP{k} full {be_full} early21-23 {be_early} late24-26 {be_late} '
              f'(116-deep total-cost breakeven full 0.01462 late 0.00912; mean slip {slip_mean[k]:.5f})')
    print('BREAKEVEN open-price full', breakeven(D, runs, price_open),
          'late', breakeven(D, runs, price_open, {2024,2025,2026}))
    # capacity at VWAP5
    def cap_fn(en, i):
        e = evmap.get((en, i))
        return 0.01*e['amt_prior5'] if e and np.isfinite(e['amt_prior5']) else float('inf')
    for capital in (100000.0, 500000.0, 2000000.0):
        for c in (0.001, 0.005):
            print(f'CAPACITY capital {capital:.0f} fee {c} VWAP5 cap1pct-prior5',
                  json.dumps(terminal_stats(D, runs, mk_price(5), c, capital=capital, cap_fn=cap_fn)))
        # truncation / participation over all seed trades
        trunc = tot = 0; fs = []; parts = []; unfill = 0; part_n = 0
        for taken in runs:
            for en, x, i in taken:
                e = evmap[(en, i)]; p = e['vwap5_raw'] if e['covered'] else e['open']
                budget = min(capital, 0.01*e['amt_prior5'])
                if budget < capital: trunc += 1
                tot += 1
                sh = int(budget//(p*100))*100; fs.append(sh*p/capital)
                if e['covered'] and e['turn5'] > 0:
                    parts.append(sh*p/e['turn5']); part_n += 1
                    if sh*p > e['turn5']: unfill += 1
        print(f'CAPACITY capital {capital:.0f} trunc_share {trunc/tot:.4f} mean_f {np.mean(fs):.4f} '
              f'participation5min {json.dumps(stats(parts))} unfillable5min {unfill}/{part_n}')
    print('PRIOR5 amt of signals', json.dumps(stats([e['amt_prior5'] for e in ev])))
    print('TURN5 covered', json.dumps(stats([e['turn5'] for e in cov])))
    # controls + weekly t (VWAP5 hybrid fee 0.001 vs EW / random open 0.005)
    pool = D.pool(t0, t1)
    rruns = D.run_single(sig, t0, t1, pool=pool, seed0=1000)
    print('RANDOM control open cost0.005', json.dumps(terminal_stats(D, rruns, price_open, 0.005)))
    ewf, ewd = D.ew(t0, t1); print('EW terminal no-cost', round(ewf, 4))
    def weekly(runs_, price_fn, cost):
        terms = []
        for taken in runs_:
            eq = 1.0
            for en, x, i in taken:
                p, praw = price_fn(en, i); _, f = lot_frac(praw, 10000.0)
                eq *= 1+f*(float(D.C[x, i]/p-1)-cost)
            terms.append(eq)
        taken = runs_[int(np.argsort(terms)[len(terms)//2])]
        out = {}
        for en, x, i in taken:
            y, m, d = map(int, D.days[en].split('-')); kk = date(y, m, d).isocalendar()[:2]
            p, praw = price_fn(en, i); _, f = lot_frac(praw, 10000.0)
            out[kk] = out.get(kk, 0.0)+math.log(max(1e-12, 1+f*(float(D.C[x, i]/p-1)-cost)))
        return out
    A = weekly(runs, mk_price(5), 0.001); B = weekly(rruns, price_open, 0.005)
    E = {}
    for t, r in ewd.items():
        y, m, d = map(int, D.days[t].split('-')); kk = date(y, m, d).isocalendar()[:2]
        E[kk] = E.get(kk, 0.0)+math.log1p(r)
    for lab, O in [('vs_random', B), ('vs_EW', E)]:
        ks = sorted(set(A) & set(O)); diff = np.array([A[k]-O[k] for k in ks])
        print(f'WEEKLY VWAP5fee0.001 {lab} weeks {len(ks)} mean_diff {np.mean(diff):.4f} '
              f't {np.mean(diff)/(np.std(diff,ddof=1)/np.sqrt(len(diff))):.2f}')
    # trades file: median seed VWAP5 fee0.001
    st = terminal_stats(D, runs, mk_price(5), 0.001); taken = runs[st['median_seed']]
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    with open(os.path.join(HERE, 'results', 'trades.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['sym','entry_date','exit_date','covered','open','vwap1','vwap3','vwap5',
                    'slip1','slip3','slip5','r_open','r_vwap5','amt_prior5','cap1pct_prior5',
                    'turn5','yr'])
        for en, x, i in taken:
            e = evmap[(en, i)]
            w.writerow([e['sym'], e['entry_date'], e['exit_date'], int(e['covered']),
                        round(e['open'],4),
                        round(e['vwap1'],4) if e['covered'] else '',
                        round(e['vwap3'],4) if e['covered'] else '',
                        round(e['vwap5'],4) if e['covered'] else '',
                        round(e['slip1'],5) if e['covered'] else '',
                        round(e['slip3'],5) if e['covered'] else '',
                        round(e['slip5'],5) if e['covered'] else '',
                        round(e['r_open'],5),
                        round(e['r_vwap5'],5) if e['covered'] else '',
                        round(e['amt_prior5']), round(0.01*e['amt_prior5']),
                        round(e['turn5']) if e['covered'] else '', e['yr']])
    bw = sorted(taken, key=lambda t: evmap[(t[0], t[2])]['r_vwap5'] if evmap[(t[0], t[2])]['covered']
                else evmap[(t[0], t[2])]['r_open'])
    for lab, sel in [('BEST10', bw[-10:][::-1]), ('WORST10', bw[:10])]:
        print(lab, [(evmap[(en,i)]['sym'], D.days[en],
                     round(evmap[(en,i)]['r_vwap5'] if evmap[(en,i)]['covered'] else evmap[(en,i)]['r_open'],4),
                     int(evmap[(en,i)]['covered'])) for en, x, i in sel])
    # all-signal event file
    with open(os.path.join(HERE, 'results', 'signals_event.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['sym','entry_date','exit_date','covered','open','vwap1','vwap3','vwap5',
                    'slip1','slip3','slip5','r_open','r_vwap1','r_vwap3','r_vwap5',
                    'amt_entry','amt_prior5','turn1','turn3','turn5','yr'])
        for e in ev:
            w.writerow([e['sym'], e['entry_date'], e['exit_date'], int(e['covered']),
                        round(e['open'],4)] +
                       [round(e[f'vwap{k}'],4) if e['covered'] else '' for k in (1,3,5)] +
                       [round(e[f'slip{k}'],5) if e['covered'] else '' for k in (1,3,5)] +
                       [round(e['r_open'],5)] +
                       [round(e[f'r_vwap{k}'],5) if e['covered'] else '' for k in (1,3,5)] +
                       [round(e['amt_entry']), round(e['amt_prior5'])] +
                       [round(e[f'turn{k}']) if e['covered'] else '' for k in (1,3,5)] + [e['yr']])
    print('DONE 119')

if __name__ == '__main__':
    main()
