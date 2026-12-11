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
    def signals(self,rp_thr,lo,hi,t0,t1):
        """entry day t in [t0,t1); returns dict t->[idx], allpool dict"""
        sig={}; pool={}
        for t in range(max(t0,2),min(t1,self.T)):
            cand=np.where(self.LU[t-1]&~self.LU[t-2]&self.main&self.valid[t-1]&~self.ISST[t-1]
                          &(self.Cf[t-1]>=3)&np.isfinite(self.rp60[t-1])&(self.rp60[t-1]<=rp_thr))[0]
            if len(cand):
                op=self.O[t,cand]/self.Cf[t-1,cand]
                keep=cand[(op>=lo)&(op<=hi)]
                if len(keep): sig[t]=[int(i) for i in keep]
            U=np.where(self.main&self.valid[t-1]&~self.ISST[t-1]&(self.Cf[t-1]>=3))[0]
            pool[t]=[int(i) for i in U]
        return sig,pool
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

# ===== 118: W4 parameter neighbourhood grid =====
# band [0.95,0.96]/[0.96,0.97]/[0.97,0.98] x rp60 0.4/0.5/0.6 x hold 1/2/3
# =27 cells. Data v2 (116口径), entries 2021-01-04..2026-11-30 (en<e).
# Costs 0.25/0.5/1% each cell; random control 0.5% each cell.
import csv
D=Data(f'{WORK}/data/cache_full5_v2.npz',f'{WORK}/bs_aligned_v2.npz')
s=D.didx['2021-01-04']; e=D.didx['2026-11-30']
bands=[(0.95,0.96),(0.96,0.97),(0.97,0.98)]; rps=[0.4,0.5,0.6]; holds=[1,2,3]
cells=[]; rows=[]; trials=0
ewf,ewd=D.ew(s,e)
print('EW 2021-01-04..2026-11-30',round(ewf,4),flush=True)
center_runs=None; center_rr=None
for band in bands:
    for rp in rps:
        sig,pool=D.signals(rp,band[0],band[1],s,e)
        for hold in holds:
            cell=dict(band=list(band),rp=rp,hold=hold,n_signals=sum(len(v) for v in sig.values()),
                      n_days=len(sig),event=D.event_stats(sig,hold),costs={})
            for cost in (0.0025,0.005,0.01):
                runs=D.run_single(sig,hold,cost,s,e); trials+=1
                sm=summarize(runs); cell['costs'][str(cost)]=sm
                rows.append(dict(band_lo=band[0],band_hi=band[1],rp=rp,hold=hold,cost=cost,
                    n_signals=cell['n_signals'],n_days=cell['n_days'],
                    terminal_median=sm['terminal_median'],terminal_p10=sm['terminal_p10'],
                    terminal_p90=sm['terminal_p90'],n_trades_median=sm['n_trades_median'],
                    seg_21_23=sm['seg_21_23'],seg_24_26=sm['seg_24_26'],
                    max_drawdown=sm['max_drawdown_median_seed'],
                    event_mean=cell['event'].get('mean'),event_t=cell['event'].get('t')))
                if band==(0.96,0.97) and rp==0.5 and hold==1 and cost==0.005:
                    center_runs=runs
            rr=D.random_runs(sig,pool,hold,0.005,s,e)
            cell['random_05']=summarize(rr)
            cell['random_increment_05']=round(cell['costs']['0.005']['terminal_median']-cell['random_05']['terminal_median'],4)
            if band==(0.96,0.97) and rp==0.5 and hold==1: center_rr=rr
            cells.append(cell)
            c=cell['costs']
            print(f"CELL band{band} rp{rp} hold{hold} sig{cell['n_signals']} days{cell['n_days']} "
                  f"med025 {c['0.0025']['terminal_median']} med05 {c['0.005']['terminal_median']} "
                  f"p10_05 {c['0.005']['terminal_p10']} med1 {c['0.01']['terminal_median']} "
                  f"seg05 {c['0.005']['seg_21_23']}/{c['0.005']['seg_24_26']} rand05 {cell['random_05']['terminal_median']} "
                  f"ev_mean {cell['event'].get('mean')} ev_t {cell['event'].get('t')}",flush=True)
def get(band,rp,hold):
    return [c for c in cells if tuple(c['band'])==band and c['rp']==rp and c['hold']==hold][0]
center=get((0.96,0.97),0.5,1)
neighbors=[('band_down',(0.95,0.96),0.5,1),('band_up',(0.97,0.98),0.5,1),
           ('rp_down',(0.96,0.97),0.4,1),('rp_up',(0.96,0.97),0.6,1),
           ('hold2',(0.96,0.97),0.5,2),('hold3',(0.96,0.97),0.5,3)]
# hold3 is two steps; face neighbours are first 5, report both sets
flat={}
for cost in ('0.0025','0.005','0.01'):
    cen=center['costs'][cost]['terminal_median']
    face=[get(b,r,h)['costs'][cost]['terminal_median'] for _,b,r,h in neighbors[:5]]
    allv=[c['costs'][cost]['terminal_median'] for c in cells]
    flat[cost]=dict(center=cen,face_neighbors=face,
        face_median=round(float(np.median(face)),4),face_min=min(face),face_max=max(face),
        face_median_over_center=round(float(np.median(face))/cen,4) if cen else None,
        face_gt1=sum(1 for v in face if v>1),face_n=len(face),
        all27_median=round(float(np.median(allv)),4),all27_min=min(allv),all27_max=max(allv),
        all27_gt1=sum(1 for v in allv if v>1),all27_gt144=sum(1 for v in allv if v>1.44))
    print('FLATNESS cost',cost,json.dumps(flat[cost]),flush=True)
print('NEIGHBORS 0.5%',[(n,get(b,r,h)['costs']['0.005']['terminal_median']) for n,b,r,h in neighbors],flush=True)
wk=weekly_t(D,center_runs,center_rr,ewd)
print('CENTER weekly',json.dumps(wk),flush=True)
terms=np.array([r['terminal'] for r in center_runs]); mrun=center_runs[int(np.argsort(terms)[15])]
bw_best,bw_worst=best_worst(mrun['trades'])
print('CENTER median seed',mrun['seed'],'terminal',round(mrun['terminal'],4),'trades',len(mrun['trades']),flush=True)
print('BEST10',json.dumps(bw_best,ensure_ascii=False),flush=True)
print('WORST10',json.dumps(bw_worst,ensure_ascii=False),flush=True)
print('TRIALS cells 27 x costs 3 =',trials,'+ random 27',flush=True)
out=dict(meta=dict(task='118 W4 grid',data='cache_full5_v2.npz+bs_aligned_v2.npz (116口径)',
    window=[D.days[s],D.days[e]],trials_cells=27,trials_cost_evals=trials),
  ew_terminal=round(ewf,4),cells=cells,flatness=flat,center_weekly=wk,
  center_median_seed=dict(seed=int(mrun['seed']),terminal=round(float(mrun['terminal']),4),
    n_trades=len(mrun['trades']),best10=bw_best,worst10=bw_worst))
here=os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here,'118_results.json'),'w') as f: json.dump(out,f,indent=2,ensure_ascii=False)
with open(os.path.join(here,'118_grid.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(os.path.join(here,'118_center_trades.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['sym','entry_date','exit_date','r','f','cost','hold','yr']); w.writeheader()
    for t in mrun['trades']: w.writerow({k:t[k] for k in ['sym','entry_date','exit_date','r','f','cost','hold','yr']})
print('DONE 118',flush=True)
