#!/usr/bin/env python3
"""254: market-timing overlay, one cell only: index below 60d MA -> no new entries.
Index = main-board equal-weight proxy (original CSI All Share / 中证全指 未核实, no local data).
62 (engine of 236): baseline already has entry-day t main-EW > 20d MA gate.
  Variants: base20 / stack20+60 (above20[t] & above60[t]) / replace60 (above60[t] only).
  Same entry-day-t convention as the existing 20d gate for comparability.
W4 (engine of 241): no existing gate. Variant gate60: EW level at signal day en-1
  > 60d MA at en-1 (known before entry open en, executable).
'Empty' = no NEW entries while below; existing holdings are NOT force-liquidated
(62 holds 10d to schedule, W4 holds 1d). No parameter search: 60 is the single cell.
EW construction follows each original engine (62: main&traded&~bad, clipped returns;
W4: prev-day eligible non-ST price>=3), so baselines replicate 236/241 exactly."""
import json, math, datetime as dt
from collections import Counter, defaultdict
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

W = "/home/hatch/workspace/18w-work"
COSTS = (0.0025, 0.005, 0.01)

# ================= 62 part (236 engine, gate parameterised) =================
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL62 T={T} N={N} {days[0]}..{days[-1]} prefixes={dict(Counter(s[:5] for s in syms))}", flush=True)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig62 = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
         & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
mask62 = make_mask(elig62)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = pd.Series(lvl).rolling(20).mean().values; above20 = lvl > ma20
ma60 = pd.Series(lvl).rolling(60).mean().values; above60 = lvl > ma60
s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
win = slice(s0, e0+1)
print(f"GATE62 window_days={e0-s0+1} above20_days={int(above20[win].sum())} "
      f"above60_days={int(above60[win].sum())} both={int((above20&above60)[win].sum())} "
      f"above20_only={int((above20&~above60)[win].sum())} above60_only={int((~above20&above60)[win].sum())} "
      f"neither={int((~above20&~above60)[win].sum())}", flush=True)
for y in range(2021, 2027):
    idx = [t for t in range(s0, e0+1) if int(days[t][:4]) == y]
    print(f"GATE62 year{y} days={len(idx)} above20={int(above20[idx].sum())} above60={int(above60[idx].sum())} both={int((above20&above60)[idx].sum())}", flush=True)

def run62(mask_, elig, gate, K=8, Hd=10, lag=1, start="2021-01-04", end="2026-11-30", nsim=30):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not gate[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        curves.append(eq)
    return dict(fin=fin_, mdd=mdd, ntr=ntr, s=s, e=e, curves=np.array(curves))

def summ62(o, ci):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),3), ntr=int(np.median(o["ntr"])))

def yearly62(o):
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    return yr

def weekly62(o):
    cur = o["curves"][:,:,1]; dts = np.array(days[o["s"]:o["e"]+1])
    lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,dd in enumerate(dts[1:]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
        wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),4),
                t=round(float(tt),2), p=round(float(pp),4))

GATES62 = {"base20": above20, "stack20_60": above20 & above60, "replace60": above60}
res62 = {}
for name, gate in GATES62.items():
    o = run62(mask62, elig62, gate)
    seg1 = summ62(run62(mask62, elig62, gate, end="2023-12-29"),1)
    seg2 = summ62(run62(mask62, elig62, gate, start="2024-01-02"),1)
    orc = run62(elig62, elig62, gate)
    roll = {}; cum = 1.0
    for y in range(2023,2027):
        oy = run62(mask62, elig62, gate, start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
        roll[y] = summ62(oy,1); cum *= roll[y]["med"]
    r = dict(costs={f"cost{c}": summ62(o,ci) for ci,c in enumerate(COSTS)},
             seg2021_23=seg1, seg2024_26=seg2, yearly=yearly62(o), weekly=weekly62(o),
             random_costs={f"cost{c}": summ62(orc,ci) for ci,c in enumerate(COSTS)},
             rolling_yearly=roll, rolling_cum_product_medians=round(float(cum),3),
             gate_open_days=int(gate[win].sum()), window_days=int(e0-s0+1))
    res62[name] = r
    print(f"62 {name}: {json.dumps(r)}", flush=True)
bench = float(lvl[e0]/lvl[s0-1]); bpk=np.maximum.accumulate(lvl[win]); bmdd=float((lvl[win]/bpk-1).min())
print(f"BENCH62 mainEQW terminal_from_prev_close={bench:.3f} mdd={bmdd:.3f} alt_lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f} (236: 1.363 / -0.308, alt 1.346)", flush=True)
bm = res62["base20"]["costs"]["cost0.005"]
for name, r in res62.items():
    c = r["costs"]["cost0.005"]
    print(f"DELTA62 {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) "
          f"mdd {c['mdd_med']} ({c['mdd_med']-bm['mdd_med']:+.3f}) ntr {c['ntr']} gate_open {r['gate_open_days']}", flush=True)

# ================= W4 part (241 engine, 60d gate on signal day en-1) =================
CAPITAL = 10000.0
class Data:
    def __init__(self, cache, bsf):
        dd = np.load(cache, allow_pickle=False)
        self.O, self.C, self.H, self.L, self.V = (dd[k].astype(float) for k in 'OCHLV')
        self.days = [str(x)[:10] for x in dd['days']]; self.syms = [str(s) for s in dd['syms']]
        self.T, self.N = self.C.shape
        b = np.load(bsf, allow_pickle=False); self.ISST = b['isST'].astype(bool)
        assert list(b['days']) == self.days and list(b['syms']) == self.syms
        self.main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in self.syms])
        assert self.main.all()
        Cf2 = self.C.copy()
        for t in range(1, self.T):
            mm = ~np.isfinite(Cf2[t]); Cf2[t, mm] = Cf2[t-1, mm]
        self.Cf = Cf2
        R2 = np.zeros_like(self.C); R2[1:] = Cf2[1:]/Cf2[:-1]-1
        R2[~np.isfinite(R2)] = 0; R2[0] = 0
        self.R = R2; self.valid = np.isfinite(self.C) & (np.abs(R2) <= 0.25)
        self.LU = self.valid & (R2 >= 0.095)
        self.yrs = np.array([int(x[:4]) for x in self.days])
        self.didx = {x: i for i, x in enumerate(self.days)}
        H60 = pd.DataFrame(self.H).rolling(60, min_periods=1).max().to_numpy()
        L60 = pd.DataFrame(self.L).rolling(60, min_periods=1).min().to_numpy()
        H60[:60] = np.nan; L60[:60] = np.nan
        with np.errstate(invalid='ignore', divide='ignore'):
            self.rp60 = (Cf2 - L60) / (H60 - L60)
        elig = np.zeros_like(self.valid)
        elig[1:] = self.main & self.valid[:-1] & ~self.ISST[:-1] & (Cf2[:-1] >= 3) & self.valid[1:]
        cnt = elig.sum(axis=1)
        self.ew_r = np.where(cnt > 0, np.where(elig, R2, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0)
        self.ew_r[0] = 0.0
        self.ew_cum = np.cumprod(1 + self.ew_r)
        ma60w = pd.Series(self.ew_cum).rolling(60).mean().values
        self.above60 = self.ew_cum > ma60w   # at day t, using closes up to t
        print(f'dataW4 {cache} T={self.T} N={self.N} {self.days[0]}..{self.days[-1]}', flush=True)
    def pool(self, t0, t1):
        if not hasattr(self, '_pool'):
            self._pool = {}
            for t in range(1, self.T):
                U = np.where(self.main & self.valid[t-1] & ~self.ISST[t-1] & (self.Cf[t-1] >= 3))[0]
                self._pool[t] = [int(i) for i in U]
        return {t: self._pool[t] for t in range(max(t0, 1), min(t1, self.T))}
    def signals(self, t0, t1):
        sig = {}
        for t in range(2, self.T):
            if t < t0 or t >= t1: continue
            cand = np.where(self.LU[t-1] & ~self.LU[t-2] & self.main & self.valid[t-1]
                            & ~self.ISST[t-1] & (self.Cf[t-1] >= 3)
                            & np.isfinite(self.rp60[t-1]) & (self.rp60[t-1] <= 0.5))[0]
            if len(cand):
                op = self.O[t, cand] / self.Cf[t-1, cand]
                keep = cand[(op >= 0.96) & (op <= 0.97)]
                if len(keep): sig[t] = [int(i) for i in keep]
        return sig, self.pool(t0, t1)
    def exit_day(self, en, i, hold=1):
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
    def run_single(self, sig, cost, s_period, e_period, seeds=range(30)):
        runs = []
        for sd in seeds:
            rng = np.random.default_rng(sd); tl = []; free = s_period
            for en in sorted(sig):
                if en < s_period or en >= e_period or en < free: continue
                idx = [i for i in sig[en] if np.isfinite(self.O[en, i])]
                if not idx: continue
                i = int(rng.choice(idx)); x = self.exit_day(en, i)
                if x is None or x <= en: continue
                tl.append(dict(en=en, ex=x, i=int(i))); free = x + 1
            eq, taken = self._finish(tl, cost)
            runs.append(dict(seed=int(sd), terminal=float(eq), trades=taken))
        return runs
    def random_runs(self, sig, pool, cost, s_period, e_period):
        runs = []
        for sd in range(30):
            rng = np.random.default_rng(1000+sd); tl = []; free = s_period
            for en in sorted(sig):
                if en < s_period or en >= e_period or en < free: continue
                idx = [i for i in pool.get(en, []) if np.isfinite(self.O[en, i])]
                if not idx: continue
                i = int(rng.choice(idx)); x = self.exit_day(en, i)
                if x is None or x <= en: continue
                tl.append(dict(en=en, ex=x, i=int(i))); free = x + 1
            eq, taken = self._finish(tl, cost)
            runs.append(dict(seed=1000+sd, terminal=float(eq), trades=taken))
        return runs

def summarizeW(runs):
    terms = np.array([r['terminal'] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2]); mrun = runs[med_i]
    tr = mrun['trades']; rs = np.array([t['r'] for t in tr]) if tr else np.array([])
    def mdd_of(trades):
        eq = peak = 1.0; md = 0.0
        for t in trades:
            eq *= 1 + t['f']*(t['r']-t['cost']); peak = max(peak, eq); md = min(md, eq/peak-1)
        return md
    def seg_prod(years):
        vals = []
        for r in runs:
            fac = [1+t['f']*(t['r']-t['cost']) for t in r['trades'] if t['yr'] in years]
            vals.append(float(np.prod(fac)) if fac else 1.0)
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)),4),
                terminal_p10=round(float(np.percentile(terms,10)),4),
                terminal_p90=round(float(np.percentile(terms,90)),4),
                n_trades_median=int(np.median([len(r['trades']) for r in runs])),
                median_seed=int(mrun['seed']),
                max_drawdown_median_seed=round(float(mdd_of(tr)),4),
                max_drawdown_median_seeds=round(float(np.median([mdd_of(r['trades']) for r in runs])),4),
                win_gross=round(float(np.mean(rs > 0)),3) if len(rs) else None,
                mean_trade_gross=round(float(np.mean(rs)),4) if len(rs) else None,
                seg_21_23=seg_prod({2021,2022,2023}), seg_24_26=seg_prod({2024,2025,2026}),
                per_year_median={str(y): seg_prod({y}) for y in range(2021,2027)})

def weeklyW(data, runs_a, runs_b, ew_daily):
    def med_run(runs):
        terms = np.array([r['terminal'] for r in runs])
        return runs[int(np.argsort(terms)[len(terms)//2])]
    def wk(trades):
        out = {}
        for t in trades:
            y, mo, dd = map(int, t['entry_date'].split('-'))
            k = date(y, mo, dd).isocalendar()[:2]
            out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+t['f']*(t['r']-t['cost'])))
        return out
    A = wk(med_run(runs_a)['trades']); B = wk(med_run(runs_b)['trades'])
    E = {}
    for t, r in ew_daily.items():
        y, mo, dd = map(int, data.days[t].split('-')); k = date(y, mo, dd).isocalendar()[:2]
        E[k] = E.get(k, 0.0) + math.log1p(r)
    out = dict(weeks_a=len(A))
    for label, other in [('rand', B), ('ew', E)]:
        ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
        out[label] = dict(weeks_common=len(ks), mean_diff=round(float(np.mean(diff)),4),
                          t=round(float(np.mean(diff)/(np.std(diff,ddof=1)/np.sqrt(len(diff)))),2))
    return out

def evstats(vals):
    v = np.array(vals, dtype=float)
    if len(v) == 0: return dict(n=0)
    out = dict(n=int(len(v)), mean=round(float(np.mean(v)),4), median=round(float(np.median(v)),4),
               win=round(float(np.mean(v>0)),3), net05_mean=round(float(np.mean(v)-0.005),4))
    if len(v) > 1 and np.std(v, ddof=1) > 0:
        out['t'] = round(float(np.mean(v)/(np.std(v,ddof=1)/np.sqrt(len(v)))),2)
    return out

D = Data(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
t0 = D.didx['2021-01-04']; t1 = D.didx['2026-11-30']
sig, pool = D.signals(t0, t1)
print('SIGNALS_W4', sum(len(v) for v in sig.values()), 'days', len(sig), '(241: 247/186)', flush=True)
# gate60 judged on signal day en-1 close
sig_g = {en: v for en, v in sig.items() if D.above60[en-1]}
sig_b = {en: v for en, v in sig.items() if not D.above60[en-1]}
print(f"GATE_W4 kept_signals={sum(len(v) for v in sig_g.values())} kept_days={len(sig_g)} "
      f"blocked_signals={sum(len(v) for v in sig_b.values())} blocked_days={len(sig_b)} "
      f"above60_days_in_window={int(D.above60[t0:t1].sum())}/{t1-t0}", flush=True)
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = D.exit_day(en, i)
        if x and x > en and np.isfinite(D.O[en, i]):
            ev.append(dict(en=en, yr=int(D.yrs[en]), r=float(D.C[x,i]/D.O[en,i]-1),
                           above60=bool(D.above60[en-1])))
print('EVENT_W4 all', json.dumps(evstats([e['r'] for e in ev])),
      'above60', json.dumps(evstats([e['r'] for e in ev if e['above60']])),
      'below60', json.dumps(evstats([e['r'] for e in ev if not e['above60']])), flush=True)
for label, years in [('2021-23',{2021,2022,2023}), ('2024-26',{2024,2025,2026})]:
    sub=[e for e in ev if e['yr'] in years]
    print(f'EVENT_W4 {label} above60', json.dumps(evstats([e['r'] for e in sub if e['above60']])),
          'below60', json.dumps(evstats([e['r'] for e in sub if not e['above60']])), flush=True)
ew_daily = {t: float(D.ew_r[t]) for t in range(max(t0,1), t1)}
print('EW_W4 2021-2026-11-30 no cost', round(float(np.prod(1+D.ew_r[max(t0,1):t1])),4), '(241: 1.3009)', flush=True)
for name, s_ in [('base', sig), ('gate60', sig_g)]:
    for c in COSTS:
        runs = D.run_single(s_, c, t0, t1)
        print(f'W4 {name} cost {c}', json.dumps(summarizeW(runs)), flush=True)
        if c == 0.005:
            rr = D.random_runs(s_, pool, 0.005, t0, t1)
            print(f'W4 {name} RANDOM 0.5', json.dumps(summarizeW(rr)), flush=True)
            print(f'W4 {name} WEEKLY_T', json.dumps(weeklyW(D, runs, rr, ew_daily)), flush=True)

# rolling OOS W4: 9y, fixed all vs fixed gate60, yearly standalone 2021-26 stitched per seed
D9 = Data(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
CAP = D9.didx['2026-11-30']
def yb(y):
    idx=[i for i,dd in enumerate(D9.days) if int(dd[:4])==y]; return idx[0], idx[-1]+1
yearly = {'fixed_all': defaultdict(list), 'fixed_gate60': defaultdict(list)}
for test_y in range(2021, 2027):
    te0, te1 = yb(test_y); te1 = min(te1, CAP)
    s_all, _ = D9.signals(te0, te1)
    s_g = {en: v for en, v in s_all.items() if D9.above60[en-1]}
    line = dict(test_year=test_y, signals_all=sum(len(v) for v in s_all.values()),
                signals_gate60=sum(len(v) for v in s_g.values()))
    for label, s_ in [('fixed_all', s_all), ('fixed_gate60', s_g)]:
        for c in COSTS:
            runs = D9.run_single(s_, c, te0, te1)
            yearly[label][c].append([x['terminal'] for x in runs])
            if c == 0.005: line[label+'_med05'] = summarizeW(runs)['terminal_median']
    print('ROLLING_W4', json.dumps(line), flush=True)
for label in yearly:
    for c in COSTS:
        per_seed = [float(np.prod([yearly[label][c][y][sd] for y in range(6)])) for sd in range(30)]
        print(f'ROLLING_STITCHED_W4 {label} cost {c} median {round(float(np.median(per_seed)),4)} '
              f'p10 {round(float(np.percentile(per_seed,10)),4)} p90 {round(float(np.percentile(per_seed,90)),4)}', flush=True)
print('TRIALS: 1 cell (60d MA); 62: 3 gate variants x30 seeds x3 costs (+segments/rolling/random same gates); '
      'W4: 2 variants x30x3 + 9y rolling 2x6y x3 costs; no parameter search', flush=True)
print('DONE 254', flush=True)
