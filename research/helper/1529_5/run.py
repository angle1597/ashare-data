#!/usr/bin/env python3
"""1529 R2 ann narrow (ctrl_change/earn_up) event-after 1/3/5/10d return distribution incl delisted.
Entry: signal_date open (PIT from classify), buyable filters as #46. Exit Hh = close en+h,
defer if no close or limit-down close (R<=-9.5%) up to 60d; void counted.
Delist sensitivity: last available close within defer window included instead of void.
Control: same-day mainboard equal-weight (buyable, ffill close) + random 1/event/day seed0-29 (ffill).
Cross-check: 3y daily csv.gz subset H5 vs cache.
Trials: 2 cats x 4 horizons = 8 distributions (descriptive re-cut of #46 hold5; no new param search).
"""
import glob, json
import numpy as np, pandas as pd
WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
ANN='/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
DAILY3Y='/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
H=[1,3,5,10]; COSTS=[0.0025,0.005,0.01]
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C=d['O'].astype(float),d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,s in enumerate(syms): code_idx.setdefault(s[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
last_trade=np.array([np.max(np.where(np.isfinite(C[:,i]))[0]) if np.isfinite(C[:,i]).any() else -1 for i in range(N)])
print(f'panel T={T} N={N} days {days[0]}..{days[-1]} stocks_last_trade_before_panel_end={int((last_trade<T-1).sum())}')

cls=pd.concat([pd.read_csv(f,dtype={'code':str}) for f in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv'))],ignore_index=True)
print('classified rows',len(cls),cls.category.value_counts().to_dict())

def exit_ret(en,i,h):
    """(ret,deferred_days,void,lastclose_ret) main defer/void; lastclose sensitivity"""
    ex=en+h; start=ex; last=None
    for k in range(61):
        if ex>=T: break
        if np.isfinite(C[ex,i]):
            last=C[ex,i]/O[en,i]-1
            if R[ex,i]>-0.095: return last,ex-start,False,last
        ex+=1
    return None,None,True,last

def stats(vals):
    v=np.array([x for x in vals if x is not None and np.isfinite(x)],float)
    if len(v)==0: return dict(n=0)
    return dict(n=int(len(v)),mean=round(float(v.mean()),4),med=round(float(np.median(v)),4),
        win=round(float((v>0).mean()),4),p10=round(float(np.percentile(v,10)),4),
        p25=round(float(np.percentile(v,25)),4),p75=round(float(np.percentile(v,75)),4),
        p90=round(float(np.percentile(v,90)),4),min=round(float(v.min()),4),max=round(float(v.max()),4))

def weekly_t(pairs):
    # pairs (date, net); weekly mean then t
    s=pd.Series([p[1] for p in pairs],index=pd.to_datetime([p[0] for p in pairs]))
    w=s.groupby([s.index.isocalendar().year.values,s.index.isocalendar().week.values]).mean()
    if len(w)<3 or w.std(ddof=1)==0: return dict(weeks=int(len(w)),t=None)
    return dict(weeks=int(len(w)),t=round(float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))),3),wk_mean=round(float(w.mean()),4))

# control matrices: buyable mask and ffill horizon returns
prev=np.vstack([np.full((1,N),np.nan),C[:-1]])
rel=O/prev-1
buyable=np.isfinite(prev)&(prev>=3)&(~isST)&np.isfinite(O)&(O>0)&(rel>-0.095)&(rel<0.095)
buyable[0]=False
ctrl_mean={}; ctrl_pool={}
for h in H:
    Rh=np.full((T,N),np.nan)
    Rh[:T-h]=Cf[h:]/O[:T-h]-1
    m=buyable&np.isfinite(Rh)
    cnt=m.sum(1); ssum=np.where(m,Rh,0).sum(1)
    ctrl_mean[h]=np.where(cnt>0,ssum/np.maximum(cnt,1),np.nan)
    ctrl_pool[h]=(Rh,m)

results={}
for cat in ['ctrl_change','earn_up']:
    sub=cls[cls.category==cat].copy(); raw=len(sub)
    sub['code6']=sub.code.astype(str).str.zfill(6)
    sub=sub.dropna(subset=['signal_date']).drop_duplicates(['code6','signal_date'],keep='first')
    skips={}; events=[]
    for _,row in sub.iterrows():
        sd=str(row.signal_date)[:10]
        if sd not in day_idx: skips['signal_not_in_calendar']=skips.get('signal_not_in_calendar',0)+1; continue
        if row.code6 not in code_idx: skips['code_not_in_universe']=skips.get('code_not_in_universe',0)+1; continue
        en=day_idx[sd]; i=code_idx[row.code6]
        if en<1 or en+10>=T: skips['window']=skips.get('window',0)+1; continue
        p=C[en-1,i]; o=O[en,i]
        if not np.isfinite(p) or p<3: skips['price_lt3_or_missing']=skips.get('price_lt3_or_missing',0)+1; continue
        if isST[en,i]: skips['st']=skips.get('st',0)+1; continue
        if not np.isfinite(o) or o<=0: skips['no_open']=skips.get('no_open',0)+1; continue
        r=o/p-1
        if r>=0.095: skips['limup_open']=skips.get('limup_open',0)+1; continue
        if r<=-0.095: skips['limdown_open']=skips.get('limdown_open',0)+1; continue
        ev=dict(en=en,i=i,date=sd,yr=int(sd[:4]),code=row.code6,
                gone_before_h10=bool(last_trade[i]<en+10))
        for h in H:
            ret,defd,void,last=exit_ret(en,i,h)
            ev[f'r{h}']=ret; ev[f'def{h}']=defd; ev[f'void{h}']=void; ev[f'last{h}']=last
        events.append(ev)
    funnel=dict(raw=int(raw),dedup=int(len(sub)),skips=skips,buyable=len(events),
                signal_days=len(set(e['date'] for e in events)),
                gone_before_h10=int(sum(e['gone_before_h10'] for e in events)))
    print(f'\n== {cat} funnel {json.dumps(funnel)}')
    out=dict(funnel=funnel,horizons={})
    for h in H:
        gross=[e[f'r{h}'] for e in events]; net=[None if x is None else x-0.005 for x in gross]
        pairs=[(e['date'],x) for e,x in zip(events,net) if x is not None]
        seg={}
        for name,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
            seg[name]=stats([x for e,x in zip(events,net) if cond(e['yr'])])
        yearly={str(y):stats([x for e,x in zip(events,net) if e['yr']==y]) for y in range(2021,2027)}
        costs={str(c):stats([None if x is None else x-c for x in gross])['mean'] if any(x is not None for x in gross) else None for c in COSTS}
        # equal-weight control, event-weighted + weekly diff t
        diffs=[(e['date'],x-(ctrl_mean[h][e['en']]-0.005)) for e,x in zip(events,net)
               if x is not None and np.isfinite(ctrl_mean[h][e['en']])]
        ctrl_ev=[ctrl_mean[h][e['en']]-0.005 for e,x in zip(events,net) if x is not None and np.isfinite(ctrl_mean[h][e['en']])]
        # random control 30 seeds
        Rh,m=ctrl_pool[h]; rnd_means=[]
        ev_ok=[e for e in events if e[f'r{h}'] is not None]
        for seed in range(30):
            rng=np.random.default_rng(seed); vals=[]
            for e in ev_ok:
                pool=np.where(m[e['en']])[0]
                if len(pool): vals.append(Rh[e['en'],pool[rng.integers(0,len(pool))]]-0.005)
            rnd_means.append(float(np.mean(vals)))
        hh=dict(gross=stats(gross),net05=stats(net),cost_means=costs,
                deferred=int(sum(1 for e in events if e[f'def{h}'] not in (None,0))),
                void=int(sum(e[f'void{h}'] for e in events)),
                lastclose_incl_net05=stats([None if e[f'last{h}'] is None else e[f'last{h}']-0.005 for e in events]),
                weekly=weekly_t(pairs),segments=seg,yearly_mean={y:v.get('mean') for y,v in yearly.items()},
                yearly_n={y:v.get('n',0) for y,v in yearly.items()},
                ctrl_ew_mean_net=round(float(np.mean(ctrl_ev)),4) if ctrl_ev else None,
                diff_mean=round(float(np.mean([x for _,x in diffs])),4) if diffs else None,
                diff_weekly=weekly_t(diffs),
                random_ctrl_mean_net_median30=round(float(np.median(rnd_means)),4))
        out['horizons'][str(h)]=hh
        print(f'H{h} {json.dumps(hh)}')
    # basket hold5 sequential single-stock, seeds 0-29 (P2 terminal), cost sweep
    by_day={}
    for e in events:
        if e['r5'] is not None: by_day.setdefault(e['en'],[]).append(e)
    basket={}
    for c in COSTS:
        terms=[]; dds=[]; segt={'21-23':[],'24-26':[]}; yeart={y:[] for y in range(2021,2027)}; ntr=[]
        for seed in range(30):
            rng=np.random.default_rng(seed); free=-1; cap=1.0; eq=[1.0]; taken=[]
            for en in sorted(by_day):
                if en<=free: continue
                e=by_day[en][int(rng.integers(0,len(by_day[en])))]
                # exit day approx en+5+deferred
                free=en+5+(e['def5'] or 0); cap*=1+(e['r5']-c); eq.append(cap); taken.append(e)
            terms.append(cap); ntr.append(len(taken))
            eq=np.array(eq); dds.append(float((eq/np.maximum.accumulate(eq)-1).min()))
            for name,cond in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
                segt[name].append(float(np.prod([1+(e['r5']-c) for e in taken if cond(e['yr'])])) if any(cond(e['yr']) for e in taken) else np.nan)
            for y in yeart:
                yeart[y].append(float(np.prod([1+(e['r5']-c) for e in taken if e['yr']==y])) if any(e['yr']==y for e in taken) else np.nan)
        basket[str(c)]=dict(terminal_median=round(float(np.median(terms)),4),
            p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4),
            maxdd_median=round(float(np.median(dds)),4),n_trades_median=int(np.median(ntr)),
            segments_median={k:round(float(np.nanmedian(v)),4) for k,v in segt.items()},
            yearly_median={str(y):round(float(np.nanmedian(v)),4) for y,v in yeart.items()})
    out['basket_hold5']=basket
    print(f'{cat} basket_hold5 {json.dumps(basket)}')
    results[cat]=out

# 3y csv cross-check: events signal>=2023-12-12, H5 cache vs 3y open/close (no deferral in 3y, ffill per code)
print('\n== crosscheck 3y csv.gz H5 (signal>=2023-12-12, simple close en+5 / open en, net0.5%)')
daily=pd.read_csv(DAILY3Y,usecols=['date','code','open','close'],dtype={'code':str})
daily['code6']=daily.code.str.zfill(6)
cal=sorted(daily.date.unique()); cidx={x:i for i,x in enumerate(cal)}
piv_o=daily.pivot_table(index='date',columns='code6',values='open',aggfunc='first').reindex(cal)
piv_c=daily.pivot_table(index='date',columns='code6',values='close',aggfunc='first').reindex(cal).ffill()
for cat in ['ctrl_change','earn_up']:
    sub=cls[cls.category==cat].copy(); sub['code6']=sub.code.astype(str).str.zfill(6)
    sub=sub.dropna(subset=['signal_date']).drop_duplicates(['code6','signal_date'],keep='first')
    vals3=[]; valsc=[]
    for _,row in sub.iterrows():
        sd=str(row.signal_date)[:10]
        if sd<'2023-12-12' or sd not in cidx or row.code6 not in piv_o.columns: continue
        en=cidx[sd]
        if en+5>=len(cal): continue
        o=piv_o.iloc[en][row.code6]; c5=piv_c.iloc[en+5][row.code6]
        if not (np.isfinite(o) and o>0 and np.isfinite(c5)): continue
        # cache same event simple
        if sd not in day_idx or row.code6 not in code_idx: continue
        ei,ii=day_idx[sd],code_idx[row.code6]
        if not (np.isfinite(O[ei,ii]) and O[ei,ii]>0): continue
        vals3.append(c5/o-1-0.005); valsc.append(Cf[ei+5,ii]/O[ei,ii]-1-0.005)
    print(cat,json.dumps(dict(n=len(vals3),mean3y=round(float(np.mean(vals3)),4) if vals3 else None,
        mean_cache=round(float(np.mean(valsc)),4) if valsc else None,
        max_abs_diff=round(float(np.max(np.abs(np.array(vals3)-np.array(valsc)))),6) if vals3 else None)))
print('\nTRIALS 2 cats x 4 horizons=8 distributions + 2 basket + controls; descriptive re-cut, no param search; prior #46 hold5 already tested')
print('DONE 1529')
