#!/usr/bin/env python3
"""5000 diagnostic buckets. Signal close t (non-ST point-in-time),
buy t+1 open (sealed limit-up O>=1.099*C[t] excluded), exit close entry+h
(h=holding trading days after entry day, T+1-executable). Exit sealed
limit-down/suspended: defer <=5d; still missing -> last finite close in
[entry, exit+5] (delisted path to last trade, flagged). Costs round-trip.
Cohort = one signal day equal-weight; overlapping portfolio terminal approx
prod(1+cohort_net/h) (1/h capital per daily cohort). Weekly t on cohort
means by ISO week. No loss-making filter (no fin field in cache, unverified).
Data cache_full5_v2+bs_aligned_v2 2020-09-28..2026-12-08, main board, incl delisted."""
import datetime as dt, hashlib, json
import numpy as np
TASK = "5000"
W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()[:16]
print('task', TASK, 'cache sha', sha(f'{W}/data/cache_full5_v2.npz'), 'bs sha', sha(f'{W}/bs_aligned_v2.npz'))
d = np.load(f'{W}/data/cache_full5_v2.npz'); O,C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool); amt = b['amt'].astype(float)
T,N = C.shape; years = np.array([int(x[:4]) for x in days])
week_id = np.array([dt.date.fromisoformat(x).isocalendar()[0]*100+dt.date.fromisoformat(x).isocalendar()[1] for x in days])
fin = np.isfinite(C)
first = np.argmax(fin,axis=0); last = T-1-np.argmax(fin[::-1],axis=0)
age = np.arange(T)[:,None]-first[None,:]
print(f'days {days[0]}..{days[-1]} T={T} N={N} first_day_syms={(first==0).sum()} first>20={(first>20).sum()} disappeared_last<T-1={(last<T-1).sum()}')

if TASK=='5000':
    BUCKETS=[('<3',0,3),('3-5',3,5),('5-10',5,10),('10-20',10,20),('>=20',20,1e18)]
    HOLDS=[1,5,10]
    def bucket_mask(t_slice, lo, hi):
        return fin[t_slice]&(C[t_slice]>=lo)&(C[t_slice]<hi)
    CTRL=('>=3_all',3,1e18)
else:
    BUCKETS=[('age<60',0,60),('age60-119',60,120),('age120-249',120,250),('age>=250',250,10**9)]
    HOLDS=[5,10]
    def bucket_mask(t_slice, lo, hi):
        # left-censoring excluded: only syms first appearing >20 trading days after sample start
        return fin[t_slice]&(C[t_slice]>=3)&(first[None,:]>20)&(age[t_slice]>=lo)&(age[t_slice]<hi)
    CTRL=None

def exit_prices(h):
    """exit close matrix aligned to signal t=0..T-2-h, plus flags."""
    n = T-1-h
    ex = C[1+h:1+h+n].copy()          # exit day index t+1+h
    prev = C[h:h+n].copy()
    deferred = np.zeros_like(ex,dtype=bool); truncated=np.zeros_like(ex,dtype=bool)
    for k in range(1,6):
        bad = (~np.isfinite(ex)) | (np.isfinite(ex)&np.isfinite(prev)&(ex<=prev*0.901))
        if not bad.any(): break
        src = C[1+h+k:1+h+k+n] if 1+h+k+n<=T else np.pad(C[1+h+k:],((0,1+h+k+n-T),(0,0)),constant_values=np.nan)
        srcp = C[h+k:h+k+n] if h+k+n<=T else np.pad(C[h+k:],((0,h+k+n-T),(0,0)),constant_values=np.nan)
        ex = np.where(bad, src, ex); prev = np.where(bad, srcp, prev); deferred |= bad
    # still missing: last finite close in [entry, exit+5]
    for k in range(5,-1,-1):
        bad = ~np.isfinite(ex)
        if not bad.any(): break
        src = C[1+h+k:1+h+k+n] if 1+h+k+n<=T else np.pad(C[1+h+k:],((0,1+h+k+n-T),(0,0)),constant_values=np.nan)
        fill = bad & np.isfinite(src)
        ex = np.where(fill, src, ex); truncated |= fill
    return ex, deferred, truncated

def weekly_t(vals, wk):
    u, inv = np.unique(wk, return_inverse=True)
    means = np.bincount(inv, weights=vals)/np.bincount(inv)
    if len(means)<3: return len(means), float('nan'), means, u
    t = means.mean()/(means.std(ddof=1)/np.sqrt(len(means)))
    return len(means), float(t), means, u

def cohort_series(mask, gross, cost):
    """mask/gross aligned signal rows; returns cohort net mean per signal day with >=5 members."""
    cnt = mask.sum(axis=1)
    s = np.where(mask, gross-cost, 0.0).sum(axis=1)
    ok = cnt>=5
    return np.where(ok, s/np.maximum(cnt,1), np.nan), cnt, ok

def terminal(cohort_net, h):
    v = cohort_net[np.isfinite(cohort_net)]
    eq = np.cumprod(1+v/h); eq = np.concatenate([[1.0],eq])
    dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
    return float(eq[-1]), dd

def boot_terminal(cohort_net, wk, h, seeds=200):
    ok=np.isfinite(cohort_net); v=cohort_net[ok]; w=wk[ok]
    u,inv=np.unique(w,return_inverse=True)
    groups=[v[inv==i] for i in range(len(u))]
    rng=np.random.default_rng(0); terms=[]
    for _ in range(seeds):
        pick=rng.integers(0,len(u),len(u))
        vv=np.concatenate([groups[i] for i in pick])
        terms.append(np.prod(1+vv/h))
    terms=np.array(terms)
    return [round(float(np.percentile(terms,q)),4) for q in (10,50,90)]

results={}
for h in HOLDS:
    n=T-1-h; sl=slice(0,n)
    ex,defr,trunc = exit_prices(h)
    entry_O=O[1:1+n]
    gross = ex/entry_O-1
    sealed = np.isfinite(entry_O)&fin[sl]&(entry_O>=C[sl]*1.099)
    base = fin[sl]&(~isST[sl])&np.isfinite(entry_O)&(~sealed)&np.isfinite(ex)
    print(f'\n== hold h={h} funnel: signal_stockdays={n*N} finiteC={fin[sl].sum()} nonST_finite={(fin[sl]&~isST[sl]).sum()} '
          f'entry_finite_nonsealed_exitfinite_base={base.sum()} sealed_excluded={(fin[sl]&~isST[sl]&sealed).sum()} '
          f'deferred_exit={(base&defr).sum()} truncated_exit={(base&trunc).sum()}')
    # control cohort
    if TASK=='5000':
        cmask = base&(C[sl]>=3)
    else:
        cmask = base&(C[sl]>=3)
    ctrl_cohort,_,_ = cohort_series(cmask, gross, 0.005)
    cells = BUCKETS+[('CTRL>=3',None,None)]
    for name,lo,hi in cells:
        if name=='CTRL>=3': mask=cmask
        else: mask = base & bucket_mask(sl,lo,hi)
        r = gross[mask]
        if len(r)==0: print(name,'n=0'); continue
        cohort,cnt,ok = cohort_series(mask,gross,0.005)
        wk = week_id[:n][ok]; cv = cohort[ok]
        nw,wt,_,_ = weekly_t(cv,wk)
        # paired diff vs control by week
        _,_,cmeans,cu = weekly_t(ctrl_cohort[ok],wk) if False else (0,0,None,None)
        # control weekly means on same weeks
        cok=np.isfinite(ctrl_cohort)
        _,_,ctrl_wm,ctrl_u = weekly_t(ctrl_cohort[cok], week_id[:n][cok])
        _,_,buck_wm,buck_u = weekly_t(cv,wk)
        common=np.intersect1d(buck_u,ctrl_u)
        bd=dict(zip(buck_u,buck_wm)); cd=dict(zip(ctrl_u,ctrl_wm))
        diff=np.array([bd[u]-cd[u] for u in common])
        diff_t=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))) if len(diff)>2 and diff.std(ddof=1)>0 else float('nan')
        seg={}
        for sname,ys in [('2021-23',(2021,2023)),('2024-26',(2024,2026))]:
            m=ok&(years[:n]>=ys[0])&(years[:n]<=ys[1])
            seg[sname]=dict(cohort_net_mean_pct=round(float(np.nanmean(cohort[m]))*100,4),
                            terminal=round(terminal(cohort[m],h)[0],4), cohorts=int(m.sum()))
        yr={}
        for y in range(2020,2027):
            m=ok&(years[:n]==y)
            if m.sum()>=10: yr[y]=dict(net_mean_pct=round(float(np.nanmean(cohort[m]))*100,3),terminal=round(terminal(cohort[m],h)[0],4),cohorts=int(m.sum()))
        terms={}
        for cost in (0.0025,0.005,0.01):
            cc,_,_=cohort_series(mask,gross,cost); terms[str(cost)]=round(terminal(cc[ok],h)[0],4)
        term05,dd05=terminal(cv,h)
        boot=boot_terminal(cohort,week_id[:n],h)
        top5 = r[r<=np.percentile(r,95)]
        out=dict(bucket=name,hold=h,events=int(len(r)),cohorts=int(ok.sum()),weeks=int(nw),
            members_per_cohort_median=float(np.median(cnt[ok])),
            event_gross_mean_pct=round(float(r.mean())*100,4),
            event_net_mean_pct={str(c):round(float((r-c).mean())*100,4) for c in (0.0025,0.005,0.01)},
            event_net_median_pct=round(float(np.median(r-0.005))*100,4),
            win_net=round(float((r>0.005).mean()),4), event_std_pct=round(float(r.std())*100,3),
            event_p10_net_pct=round(float(np.percentile(r-0.005,10))*100,3),
            event_p90_net_pct=round(float(np.percentile(r-0.005,90))*100,3),
            mean_abs_gross_pct=round(float(np.abs(r).mean())*100,3),
            excl_top5pct_gross_mean_pct=round(float(top5.mean())*100,4),
            cohort_net_mean_pct=round(float(cv.mean())*100,4), weekly_t=round(wt,3),
            diff_vs_ctrl_weekly_mean_pct=round(float(diff.mean())*100,4), diff_t=round(diff_t,3),
            terminal_by_cost=terms, terminal05=round(term05,4), maxdd05=round(dd05,4),
            boot_terminal_p10_p50_p90=boot, segments=seg, yearly=yr,
            deferred_frac=round(float((mask&defr).sum()/max(len(r),1)),5),
            truncated_frac=round(float((mask&trunc).sum()/max(len(r),1)),5))
        # five lines (operational): term>=2, both seg net>0, weekly t>2, diff t>2, maxDD>-30%
        lines=[boot[1]>=2, seg['2021-23']['cohort_net_mean_pct']>0 and seg['2024-26']['cohort_net_mean_pct']>0,
               wt>2, diff_t>2, dd05>-0.30]
        out['five_lines']=lines; out['five_pass']=bool(all(lines))
        results[f'{name}|h{h}']=out
        print(json.dumps(out,ensure_ascii=False))

# task-specific extras
if TASK=='5000':
    print('\n== disappearance / liquidity / ST share by bucket (signal t<=T-251, disappeared within 250d: last<t+250)')
    n=T-250; sl=slice(0,n)
    gone = last[None,:] < (np.arange(n)[:,None]+250)
    for name,lo,hi in BUCKETS:
        m = fin[sl]&(~isST[sl])&(C[sl]>=lo)&(C[sl]<hi)
        mall = fin[sl]&(C[sl]>=lo)&(C[sl]<hi)
        syms_in = np.where(m.any(axis=0))[0]
        print(json.dumps(dict(bucket=name,events=int(m.sum()),gone_within250_frac=round(float(gone[m].mean()),5),
            unique_syms=int(len(syms_in)),unique_gone_by_Tminus1_frac=round(float((last[syms_in]<T-1).mean()),4) if len(syms_in) else None,
            median_amt_yuan=float(np.nanmedian(amt[sl][m])), st_share_of_finite=round(float(isST[sl][mall].mean()),4)),ensure_ascii=False))
    print('note: right-censoring handled by t<=T-251 for 250d window; unique_gone is right-censored (recent entrants had less time), diagnostic only')
else:
    print('\n== age universe: left-censored excluded (first<=20), included syms by first-appearance year')
    inc=np.where(first>20)[0]
    print('included_syms',len(inc),'excluded_left_censored',int((first<=20).sum()))
    print('first_year_counts', {int(y):int((years[first[inc]]==y).sum()) for y in sorted(set(years[first[inc]]))})
    print('included disappeared last<T-1',int((last[inc]<T-1).sum()),'of',len(inc))
    # variant: stricter first>60, h=5/10 age<60 and >=250
    for h in HOLDS:
        n=T-1-h; sl=slice(0,n); ex,_,_=exit_prices(h); entry_O=O[1:1+n]; gross=ex/entry_O-1
        sealed=np.isfinite(entry_O)&fin[sl]&(entry_O>=C[sl]*1.099)
        base=fin[sl]&(~isST[sl])&np.isfinite(entry_O)&(~sealed)&np.isfinite(ex)&(C[sl]>=3)
        for name,lo,hi in BUCKETS:
            m=base&(first[None,:]>60)&(age[sl]>=lo)&(age[sl]<hi)
            r=gross[m]
            print(json.dumps(dict(variant='first>60',bucket=name,hold=h,events=int(len(r)),
                gross_mean_pct=round(float(r.mean())*100,4) if len(r) else None,
                std_pct=round(float(r.std())*100,3) if len(r) else None),ensure_ascii=False))
        # left-censored >=250-age comparison (age understated, diagnostic)
        m=base&(first[None,:]<=20)
        r=gross[m]
        print(json.dumps(dict(variant='left_censored_all_ages_diag',hold=h,events=int(len(r)),
            gross_mean_pct=round(float(r.mean())*100,4),std_pct=round(float(r.std())*100,3)),ensure_ascii=False))

# split-half for any five-pass cell (code last digit odd/even), else formal_pass=0
passing=[k for k,v in results.items() if v['five_pass'] and not k.startswith('CTRL')]
print('\nfive_pass_cells',passing)
formal=0
if passing:
    last_digit=np.array([int(s[-1])%2 for s in syms])
    for key in passing:
        name=key.split('|')[0]; h=int(key.split('|h')[1])
        lo,hi=[(l,hh) for nm,l,hh in BUCKETS if nm==name][0]
        n=T-1-h; sl=slice(0,n); ex,_,_=exit_prices(h); entry_O=O[1:1+n]; gross=ex/entry_O-1
        sealed=np.isfinite(entry_O)&fin[sl]&(entry_O>=C[sl]*1.099)
        base=fin[sl]&(~isST[sl])&np.isfinite(entry_O)&(~sealed)&np.isfinite(ex)
        cmask=base&(C[sl]>=3)
        halves=[]
        for parity in (0,1):
            pm=(last_digit[None,:]==parity)
            mask=base&bucket_mask(sl,lo,hi)&pm
            cohort,cnt,ok=cohort_series(mask,gross,0.005)
            ctrl,_,_=cohort_series(cmask&pm,gross,0.005)
            nw,wt,wm,wu=weekly_t(cohort[ok],week_id[:n][ok])
            cok=np.isfinite(ctrl); _,_,cwm,cu=weekly_t(ctrl[cok],week_id[:n][cok])
            common=np.intersect1d(wu,cu); bd=dict(zip(wu,wm)); cd=dict(zip(cu,cwm))
            diff=np.array([bd[u]-cd[u] for u in common])
            diff_t=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
            seg_ok=all(np.nanmean(cohort[ok&(years[:n]>=a)&(years[:n]<=bb)])>0 for a,bb in [(2021,2023),(2024,2026)])
            boot=boot_terminal(cohort,week_id[:n],h); term,dd=terminal(cohort[ok],h)
            lines=[boot[1]>=2,seg_ok,wt>2,diff_t>2,dd>-0.30]
            halves.append(lines)
            print(json.dumps(dict(split_half=key,parity=parity,events=int(mask.sum()),boot=boot,terminal=round(term,4),
                maxdd=round(dd,4),weekly_t=round(wt,3),diff_t=round(diff_t,3),five_lines=lines),ensure_ascii=False))
        if all(all(x) for x in halves): formal=1
print(f'formal_pass={formal}')
