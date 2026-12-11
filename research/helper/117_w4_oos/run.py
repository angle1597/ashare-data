#!/usr/bin/env python3
"""W4 shared engine, verbatim口径 from 116 (44_w4_executability.py):
signal t-1 limit-up (>=9.5%), t-2 not, rp60<=thr, main-board, point-in-time
non-ST, price>=3, valid; entry t open with open/prevclose in [lo,hi];
exit close at en+hold (hold=1 => en+1, T+1 executable), defer on missing/
limit-down close. Two-pass run_single (amendment A), 1万, 100股 lot, 30 seeds.
Cost = roundtrip fraction subtracted from gross trade return, lot fraction f."""
import json, math, os, sys
import numpy as np
from datetime import date

WORK='/home/hatch/workspace/18w-work'; CAPITAL=10000.0

class Data:
    def __init__(self, cache, bs):
        d=np.load(cache,allow_pickle=False)
        self.O,self.C,self.H,self.L,self.V=(d[k].astype(float) for k in 'OCHLV')
        self.days=[str(x)[:10] for x in d['days']]; self.syms=[str(s) for s in d['syms']]
        self.T,self.N=self.C.shape
        b=np.load(bs,allow_pickle=False); self.ISST=b['isST'].astype(bool)
        assert list(b['days'])==self.days and list(b['syms'])==self.syms
        self.main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in self.syms])
        assert self.main.all()
        Cf=self.C.copy()
        for t in range(1,self.T):
            m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
        self.Cf=Cf
        R=np.zeros_like(self.C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
        self.R=R; self.valid=np.isfinite(self.C)&(np.abs(R)<=0.25)
        self.LU=self.valid&(R>=0.095)
        self.yrs=np.array([int(x[:4]) for x in self.days])
        self.didx={x:i for i,x in enumerate(self.days)}
        H60=np.full_like(self.C,np.nan); L60=np.full_like(self.C,np.nan)
        for t in range(60,self.T):
            H60[t]=np.nanmax(self.H[t-59:t+1],axis=0); L60[t]=np.nanmin(self.L[t-59:t+1],axis=0)
        with np.errstate(invalid='ignore',divide='ignore'):
            self.rp60=(Cf-L60)/(H60-L60)
        print(f'data {cache} T={self.T} N={self.N} {self.days[0]}..{self.days[-1]}',flush=True)
    def _cand_cache(self,rp_thr):
        if not hasattr(self,'_cc'): self._cc={}
        if rp_thr not in self._cc:
            out={}
            for t in range(2,self.T):
                cand=np.where(self.LU[t-1]&~self.LU[t-2]&self.main&self.valid[t-1]&~self.ISST[t-1]
                              &(self.Cf[t-1]>=3)&np.isfinite(self.rp60[t-1])&(self.rp60[t-1]<=rp_thr))[0]
                if len(cand): out[t]=cand
            self._cc[rp_thr]=out
        return self._cc[rp_thr]
    def pool(self,t0,t1):
        if not hasattr(self,'_pool'):
            self._pool={}
            for t in range(1,self.T):
                U=np.where(self.main&self.valid[t-1]&~self.ISST[t-1]&(self.Cf[t-1]>=3))[0]
                self._pool[t]=[int(i) for i in U]
        return {t:self._pool[t] for t in range(max(t0,1),min(t1,self.T))}
    def signals(self,rp_thr,lo,hi,t0,t1):
        """entry day t in [t0,t1); returns dict t->[idx], allpool dict (same口径 as 116)"""
        sig={}
        for t,cand in self._cand_cache(rp_thr).items():
            if t<t0 or t>=t1: continue
            op=self.O[t,cand]/self.Cf[t-1,cand]
            keep=cand[(op>=lo)&(op<=hi)]
            if len(keep): sig[t]=[int(i) for i in keep]
        return sig,self.pool(t0,t1)
    def exit_day(self,en,i,hold):
        x=en+hold
        while x<self.T and (not np.isfinite(self.C[x,i]) or (self.valid[x,i] and self.R[x,i]<=-0.095)):
            x+=1
        return x if x<self.T and np.isfinite(self.C[x,i]) else None
    def lot_fraction(self,p):
        if not np.isfinite(p) or p<=0: return 0.0
        sh=int(CAPITAL//(p*100))*100
        return (sh*p/CAPITAL) if sh>0 else 0.0
    def run_single(self,sig,hold,cost,s_period,e_period,seeds=range(30)):
        runs=[]
        for sd in seeds:
            rng=np.random.default_rng(sd); tl=[]; free=s_period; busy=0
            for en in sorted(sig):
                if en<s_period or en>=e_period:
                    if en<e_period: busy+=1
                    continue
                if en<free: busy+=1; continue
                idx=[i for i in sig[en] if np.isfinite(self.O[en,i])]
                if not idx: continue
                i=int(rng.choice(idx)); x=self.exit_day(en,i,hold)
                if x is None or x<=en: continue
                tl.append(dict(en=en,ex=x,i=int(i))); free=x+1
            taken=[]; free2=s_period
            for tr in tl:
                en,x,i=tr['en'],tr['ex'],tr['i']
                if en<free2: continue
                f=self.lot_fraction(self.O[en,i])
                if f<=0: continue
                taken.append(dict(en=en,ex=x,i=int(i),sym=self.syms[i],entry_date=self.days[en],
                    exit_date=self.days[x],r=float(self.C[x,i]/self.O[en,i]-1),f=float(f),
                    cost=float(cost),hold=int(x-en),yr=int(self.yrs[en])))
                free2=x+1
            eq=1.0
            for tr in taken: eq*=1+tr['f']*(tr['r']-tr['cost'])
            runs.append(dict(seed=int(sd),terminal=float(eq),trades=taken,busy_skips=int(busy)))
        return runs
    def random_runs(self,sig,pool,hold,cost,s_period,e_period):
        runs=[]
        for sd in range(30):
            rng=np.random.default_rng(1000+sd); tl=[]; free=s_period
            for en in sorted(sig):
                if en<s_period or en>=e_period or en<free: continue
                idx=[i for i in pool.get(en,[]) if np.isfinite(self.O[en,i])]
                if not idx: continue
                i=int(rng.choice(idx)); x=self.exit_day(en,i,hold)
                if x is None or x<=en: continue
                tl.append(dict(en=en,ex=x,i=int(i))); free=x+1
            taken=[]; free2=s_period
            for tr in tl:
                en,x,i=tr['en'],tr['ex'],tr['i']
                if en<free2: continue
                f=self.lot_fraction(self.O[en,i])
                if f<=0: continue
                taken.append(dict(en=en,ex=x,i=int(i),sym=self.syms[i],entry_date=self.days[en],
                    exit_date=self.days[x],r=float(self.C[x,i]/self.O[en,i]-1),f=float(f),
                    cost=float(cost),hold=int(x-en),yr=int(self.yrs[en])))
                free2=x+1
            eq=1.0
            for tr in taken: eq*=1+tr['f']*(tr['r']-tr['cost'])
            runs.append(dict(seed=1000+sd,terminal=float(eq),trades=taken))
        return runs
    def ew(self,t0,t1):
        """main-board equal weight daily, eligible prev day, valid today; no cost"""
        fac=1.0; daily={}
        for t in range(max(t0,1),min(t1,self.T)):
            m=self.main&self.valid[t-1]&~self.ISST[t-1]&(self.Cf[t-1]>=3)&self.valid[t]
            r=float(np.mean(self.R[t,m])) if m.sum() else 0.0
            daily[t]=r; fac*=1+r
        return fac,daily
    def event_stats(self,sig,hold):
        ev=[]
        for en,idxs in sig.items():
            for i in idxs:
                x=self.exit_day(en,i,hold)
                if x is not None and x>en and np.isfinite(self.C[x,i]) and np.isfinite(self.O[en,i]):
                    ev.append(float(self.C[x,i]/self.O[en,i]-1))
        ev=np.array(ev)
        if len(ev)<2: return dict(n=int(len(ev)))
        return dict(n=int(len(ev)),mean=round(float(np.mean(ev)),4),median=round(float(np.median(ev)),4),
                    win=round(float(np.mean(ev>0)),3),
                    t=round(float(np.mean(ev)/(np.std(ev,ddof=1)/np.sqrt(len(ev)))),2))

def summarize(runs):
    terms=np.array([r['terminal'] for r in runs])
    med_i=int(np.argsort(terms)[len(terms)//2]); mrun=runs[med_i]
    tr=mrun['trades']; rs=np.array([t['r'] for t in tr]) if tr else np.array([])
    eq=1.0; peak=1.0; mdd=0.0
    for t in tr:
        eq*=1+t['f']*(t['r']-t['cost']); peak=max(peak,eq); mdd=min(mdd,eq/peak-1)
    def seg_prod(years):
        vals=[]
        for r in runs:
            fac=[1+t['f']*(t['r']-t['cost']) for t in r['trades'] if t['yr'] in years]
            vals.append(float(np.prod(fac)) if fac else 1.0)
        return round(float(np.median(vals)),4)
    per_year={}
    for y in sorted(set(t['yr'] for r in runs for t in r['trades'])):
        per_year[str(y)]=seg_prod({y})
    return dict(terminal_median=round(float(np.median(terms)),4),
        terminal_p10=round(float(np.percentile(terms,10)),4),
        terminal_p90=round(float(np.percentile(terms,90)),4),
        n_trades_median=int(np.median([len(r['trades']) for r in runs])),
        median_seed=int(mrun['seed']),median_seed_terminal=round(float(mrun['terminal']),4),
        median_seed_trades=len(tr),max_drawdown_median_seed=round(float(mdd),4),
        win_gross=round(float(np.mean(rs>0)),3) if len(rs) else None,
        mean_trade_gross=round(float(np.mean(rs)),4) if len(rs) else None,
        seg_21_23=seg_prod({2021,2022,2023}),seg_24_26=seg_prod({2024,2025,2026}),
        per_year_median=per_year)

def weekly_t(data,runs_a,runs_b=None,ew_daily=None):
    """median-seed trades grouped by ISO week of entry; log factor diff t"""
    def med_run(runs):
        terms=np.array([r['terminal'] for r in runs]); return runs[int(np.argsort(terms)[len(terms)//2])]
    def wk(trades):
        out={}
        for t in trades:
            y,m,d=map(int,t['entry_date'].split('-')); k=date(y,m,d).isocalendar()[:2]
            out[k]=out.get(k,0.0)+math.log(max(1e-12,1+t['f']*(t['r']-t['cost'])))
        return out
    A=wk(med_run(runs_a)['trades']); res=dict(weeks_a=len(A))
    if runs_b is not None:
        B=wk(med_run(runs_b)['trades']); ks=sorted(set(A)&set(B))
        diff=np.array([A[k]-B[k] for k in ks])
        res.update(weeks_common=len(ks),mean_diff=round(float(np.mean(diff)),4),
            t=round(float(np.mean(diff)/(np.std(diff,ddof=1)/np.sqrt(len(diff)))),2) if len(diff)>1 else None)
    if ew_daily is not None:
        E={}
        for t,r in ew_daily.items():
            y,m,d=map(int,data.days[t].split('-')); k=date(y,m,d).isocalendar()[:2]
            E[k]=E.get(k,0.0)+math.log1p(r)
        ks=sorted(set(A)&set(E)); diff=np.array([A[k]-E[k] for k in ks])
        res.update(ew_weeks_common=len(ks),ew_mean_diff=round(float(np.mean(diff)),4),
            ew_t=round(float(np.mean(diff)/(np.std(diff,ddof=1)/np.sqrt(len(diff)))),2) if len(diff)>1 else None)
    return res

def best_worst(trades,k=10):
    s=sorted(trades,key=lambda t:t['r'])
    def fmt(t): return dict(sym=t['sym'],entry=t['entry_date'],exit=t['exit_date'],
        r_gross=round(t['r'],4),hold_days=t['hold'])
    return [fmt(t) for t in s[-k:][::-1]],[fmt(t) for t in s[:k]]

# ===== 117: rolling OOS, train prior 3y choose params, test next year =====
# Grid (predefined here, before seeing results): rp60 in {0.4,0.5,0.6};
# band lo in {0.95,0.96,0.97}, hi in {0.96,0.97,0.98}, lo<hi => 6 bands;
# 18 combos/window. Selection: train terminal_median at 0.5% cost, 30 seeds;
# tie-break: closest to base (rp0.5,[0.96,0.97]) then lexicographic.
# Hold fixed =1 (exit en+1). Data: 9y cache+bs (2018-01-02..), same vintage
# train+test. Test years 2021..2026 (2026 entries <2026-11-30, as 116).
import csv, itertools
D=Data(f'{WORK}/data/cache_full5_9y.npz',f'{WORK}/bs_aligned_9y.npz')
def year_bounds(y):
    idx=[i for i,d in enumerate(D.days) if int(d[:4])==y]
    return idx[0],idx[-1]+1
CAP=D.didx['2026-11-30']  # entries en<CAP, as 116 (e index of 2026-11-30)
bands=[(lo,hi) for lo in (0.95,0.96,0.97) for hi in (0.96,0.97,0.98) if lo<hi]
combos=[(rp,lo,hi) for rp in (0.4,0.5,0.6) for lo,hi in bands]
print('GRID combos',len(combos),combos,flush=True)
rows=[]; yearly={}; trials=0
# cache signals per (combo, period)
sig_cache={}
def get_sig(combo,t0,t1):
    k=(combo,t0,t1)
    if k not in sig_cache: sig_cache[k]=D.signals(combo[0],combo[1],combo[2],t0,t1)
    return sig_cache[k]
for test_y in range(2021,2027):
    tr0,_=year_bounds(test_y-3); _,tr1=year_bounds(test_y-1)
    te0,te1=year_bounds(test_y); te1=min(te1,CAP)
    train_res=[]
    for combo in combos:
        sig,_=get_sig(combo,tr0,tr1)
        runs=D.run_single(sig,1,0.005,tr0,tr1); trials+=1
        sm=summarize(runs)
        train_res.append(dict(combo=combo,n_signals=sum(len(v) for v in sig.values()),
                              n_days=len(sig),**sm))
    def tiekey(r):
        rp,lo,hi=r['combo']
        return (-r['terminal_median'],abs(rp-0.5)+abs(lo-0.96)+abs(hi-0.97),rp,lo,hi)
    train_res.sort(key=tiekey)
    chosen=train_res[0]['combo']; base=(0.5,0.96,0.97)
    base_rank=[r['combo'] for r in train_res].index(base)+1
    print(f'TEST {test_y} train {test_y-3}-{test_y-1} chosen {chosen} '
          f'train_med {train_res[0]["terminal_median"]} base_rank {base_rank}/18 '
          f'base_train_med {[r["terminal_median"] for r in train_res if r["combo"]==base][0]}',flush=True)
    for r in train_res:
        rows.append(dict(test_year=test_y,phase='train',rp=r['combo'][0],lo=r['combo'][1],hi=r['combo'][2],
            n_signals=r['n_signals'],n_days=r['n_days'],cost=0.005,
            terminal_median=r['terminal_median'],terminal_p10=r['terminal_p10'],
            terminal_p90=r['terminal_p90'],n_trades_median=r['n_trades_median']))
    yearly[test_y]=dict(chosen=chosen,base_train_rank=base_rank,
        train_top3=[dict(combo=r['combo'],terminal_median=r['terminal_median'],
                         n_signals=r['n_signals']) for r in train_res[:3]],
        train_base=[r for r in train_res if r['combo']==base][0],test={})
    for label,combo in (('fitted',chosen),('fixed_base',base)):
        sig,pool=get_sig(combo,te0,te1)
        yearly[test_y]['test'][label]=dict(combo=combo,n_signals=sum(len(v) for v in sig.values()),
            n_days=len(sig),event=D.event_stats(sig,1),costs={})
        for cost in (0.0025,0.005,0.01):
            runs=D.run_single(sig,1,cost,te0,te1); trials+=1
            sm=summarize(runs)
            yearly[test_y]['test'][label]['costs'][str(cost)]=dict(**sm,
                seed_terminals=[round(r['terminal'],6) for r in runs])
            rows.append(dict(test_year=test_y,phase='test_'+label,rp=combo[0],lo=combo[1],hi=combo[2],
                n_signals=sum(len(v) for v in sig.values()),n_days=len(sig),cost=cost,
                terminal_median=sm['terminal_median'],terminal_p10=sm['terminal_p10'],
                terminal_p90=sm['terminal_p90'],n_trades_median=sm['n_trades_median']))
            print(f'  {label} cost {cost} med {sm["terminal_median"]} p10 {sm["terminal_p10"]} '
                  f'p90 {sm["terminal_p90"]} trades_med {sm["n_trades_median"]} sig {sum(len(v) for v in sig.values())}',flush=True)
    # random control + EW for test year (fitted signal days, 0.5%)
    sig,pool=get_sig(chosen,te0,te1)
    rr=D.random_runs(sig,pool,1,0.005,te0,te1)
    ewf,ewd=D.ew(te0,te1)
    runs_fit=D.run_single(sig,1,0.005,te0,te1)
    yearly[test_y]['random_05']=summarize(rr)
    yearly[test_y]['ew_terminal']=round(ewf,4)
    yearly[test_y]['weekly']=weekly_t(D,runs_fit,rr,ewd)
    print(f'  random05 med {yearly[test_y]["random_05"]["terminal_median"]} EW {round(ewf,4)} weekly {yearly[test_y]["weekly"]}',flush=True)

# stitched OOS 2021-2026: per seed-index product of yearly terminals
stitched={}
for label in ('fitted','fixed_base'):
    stitched[label]={}
    for cost in ('0.0025','0.005','0.01'):
        per_seed=[]
        for sd in range(30):
            v=1.0
            for y in range(2021,2027):
                v*=yearly[y]['test'][label]['costs'][cost]['seed_terminals'][sd]
            per_seed.append(v)
        seg={}
        for nm,ys in (('21-23',(2021,2022,2023)),('24-26',(2024,2025,2026))):
            vals=[]
            for sd in range(30):
                v=1.0
                for y in ys: v*=yearly[y]['test'][label]['costs'][cost]['seed_terminals'][sd]
                vals.append(v)
            seg[nm]=round(float(np.median(vals)),4)
        stitched[label][cost]=dict(terminal_median=round(float(np.median(per_seed)),4),
            terminal_p10=round(float(np.percentile(per_seed,10)),4),
            terminal_p90=round(float(np.percentile(per_seed,90)),4),segments=seg,
            per_year_median={str(y):yearly[y]['test'][label]['costs'][cost]['terminal_median'] for y in range(2021,2027)})
        print('STITCHED',label,cost,json.dumps(stitched[label][cost]),flush=True)
# stitched median-seed trades (fitted,0.5%) for best/worst + drawdown
# rebuild per year with chosen combo, pick seed with median stitched terminal
per_seed_trades={sd:[] for sd in range(30)}
for y in range(2021,2027):
    te0,te1=year_bounds(y); te1=min(te1,CAP)
    sig,_=get_sig(yearly[y]['chosen'],te0,te1)
    runs=D.run_single(sig,1,0.005,te0,te1)
    for r in runs: per_seed_trades[r['seed']].extend(r['trades'])
terms=np.array([np.prod([1+t['f']*(t['r']-t['cost']) for t in per_seed_trades[sd]]) if per_seed_trades[sd] else 1.0 for sd in range(30)])
med_sd=int(np.argsort(terms)[15]); mtr=sorted(per_seed_trades[med_sd],key=lambda t:t['en'])
eq=peak=1.0; mdd=0.0
for t in mtr:
    eq*=1+t['f']*(t['r']-t['cost']); peak=max(peak,eq); mdd=min(mdd,eq/peak-1)
bw_best,bw_worst=best_worst(mtr)
print('STITCHED median seed',med_sd,'terminal',round(float(terms[med_sd]),4),'trades',len(mtr),'mdd',round(float(mdd),4),flush=True)
print('BEST10',json.dumps(bw_best,ensure_ascii=False),flush=True)
print('WORST10',json.dumps(bw_worst,ensure_ascii=False),flush=True)
ew_all,_=D.ew(year_bounds(2021)[0],CAP)
print('EW 2021-2026-11-30',round(ew_all,4),flush=True)
print('TRIALS train+test evals',trials,'(6 windows x18 train =108; test 6y x2 labels x3 costs =36; plus random 6)',flush=True)
out=dict(meta=dict(task='117 W4 rolling OOS',data='cache_full5_9y.npz+bs_aligned_9y.npz 2167x3446 2018-01-02..2026-12-08',
    note='9y vs v2 overlap: close diff>1% 1881/4726653 cells, 9y-only finite 11068 cells, isST identical; 117 uses 9y throughout',
    grid='rp{0.4,0.5,0.6} x lo{0.95,0.96,0.97} x hi{0.96,0.97,0.98} lo<hi =18 combos/window',
    selection='train terminal_median 0.5% 30 seeds, tie closest to base',hold=1,trials=trials),
  yearly={str(y):{k:(v if k!='train_base' else {kk:vv for kk,vv in v.items()}) for k,v in yearly[y].items()} for y in yearly},
  stitched=stitched,ew_2021_2026=round(ew_all,4),
  stitched_median_seed=dict(seed=med_sd,terminal=round(float(terms[med_sd]),4),n_trades=len(mtr),
    max_drawdown=round(float(mdd),4),best10=bw_best,worst10=bw_worst))
# strip seed_terminals? keep (small)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'117_results.json'),'w') as f:
    json.dump(out,f,indent=2,ensure_ascii=False,default=str)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'117_rows.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'117_median_seed_trades.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['sym','entry_date','exit_date','r','f','cost','hold','yr'])
    w.writeheader()
    for t in mtr: w.writerow({k:t[k] for k in ['sym','entry_date','exit_date','r','f','cost','hold','yr']})
print('DONE 117',flush=True)
