#!/usr/bin/env python3
"""4475 ST/退市前后60日行为: 避雷规则回测 (排除/避雷描述, 非买入信号).
数据: cache_full5_v2.npz (OHLCV) + bs_aligned_v2.npz (point-in-time isST, 同轴断言)
      + meta.csv outDate (退市日, 语义未独立核实).
ST事件: isST 0->1 日 t. 持仓参照价 p0 = [t-60,t-1] 最后有限收盘 (停牌常见).
避雷: t+1 起首个有限且非封死跌停日收盘卖出 (封死/停牌顺延, 上限 t+60), 之后现金.
对照: 持有至 t+60 最后有限收盘. 两者各扣一次卖出成本.
退市: 仅描述退市前60日 (退市后终值无字段, 未核实, 不假设归零, 不与ST段合并).
formal_pass=0 固定: 未做奇偶分半, 不报过线.
"""
import numpy as np, pandas as pd, collections, datetime

W='/home/hatch/workspace/18w-work'
d=np.load(f'{W}/data/cache_full5_v2.npz',allow_pickle=False)
b=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=False)
O,C,H,L=d['O'].astype(float),d['C'].astype(float),d['H'].astype(float),d['L'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
isST=b['isST']
assert b['days'].tolist()==days and b['syms'].tolist()==syms
T,N=C.shape
print(f'panel T={T} N={N} {days[0]}..{days[-1]} prefixes={dict(collections.Counter(s[:5] for s in syms))}')
print(f'isST cells={int(isST.sum())} (bs_aligned_v2, point-in-time)')

def last_finite(j,a,bnd):
    """last index in [a,bnd] with finite C"""
    idx=[i for i in range(bnd,a-1,-1) if np.isfinite(C[i,j])]
    return idx[0] if idx else None

def sealed_down(i,j):
    if not (np.isfinite(C[i,j]) and np.isfinite(H[i,j]) and np.isfinite(L[i,j])): return False
    if not (abs(H[i,j]-L[i,j])<1e-9 and abs(H[i,j]-C[i,j])<1e-9): return False
    p=last_finite(j,max(0,i-10),i-1)
    if p is None: return False
    thr=-0.048 if isST[i,j] else -0.095
    return C[i,j]/C[p,j]-1<=thr

# ---- ST events funnel ----
on=np.zeros_like(isST); on[1:]=isST[1:]&~isST[:-1]
ts,js=np.where(on)
print(f'FUNNEL st_onsets_raw={len(ts)} stocks={len(set(js.tolist()))}')
ev=[]
n_win=n_p0=n_pend=0
for t,j in zip(ts,js):
    if not (60<=t<T-60): continue
    n_win+=1
    i0=last_finite(j,t-60,t-1)
    if i0 is None: continue
    n_p0+=1
    iend=last_finite(j,t,t+60)
    if iend is None: continue
    n_pend+=1
    # avoidance sale: first finite non-sealed-down in [t+1,t+60]
    sale=None; defer=0
    for i in range(t+1,t+61):
        if np.isfinite(C[i,j]) and not sealed_down(i,j):
            sale=i; break
        defer+=1
    unsold = sale is None
    if unsold: sale=iend
    ipre=last_finite(j,t-75,t-60)
    pre_ret = C[i0,j]/C[ipre,j]-1 if ipre is not None else np.nan
    # per-event max DD on finite closes in [t-60,t+60]
    seg=C[t-60:t+61,j]; seg=seg[np.isfinite(seg)]
    rm=np.maximum.accumulate(seg); mdd=float(np.min(seg/rm-1)) if len(seg) else np.nan
    ev.append(dict(t=int(t),j=int(j),date=days[t],sym=syms[j],p0=C[i0,j],i0=i0,
                   p_end=C[iend,j],iend=iend,sale=sale,p_sale=C[sale,j],
                   defer=defer,unsold=unsold,pre_ret=pre_ret,mdd=mdd,
                   stale_end=int(t+60-iend), susp_pre=int(t-1-i0)))
print(f'FUNNEL full_window_t60={n_win} has_p0={n_p0} has_p_end={n_pend} events={len(ev)}')
E=pd.DataFrame(ev)
print(f"unsold_by_t60={int(E.unsold.sum())} defer_days median={E.defer.median():.0f} p90={E.defer.quantile(.9):.0f} max={E.defer.max()} defer>0:{int((E.defer>0).sum())}")
print(f"susp_pre_days median={E.susp_pre.median():.0f} p90={E.susp_pre.quantile(.9):.0f}; stale_end>0:{int((E.stale_end>0).sum())}")
print(f"pre60_ret median={E.pre_ret.median():.4f} p10={E.pre_ret.quantile(.1):.4f} p90={E.pre_ret.quantile(.9):.4f} n={E.pre_ret.notna().sum()}")
print(f"event_mdd_[-60,+60] median={E.mdd.median():.4f} p10={E.mdd.quantile(.1):.4f}")

def stats(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return f"n={len(x)} mean={x.mean():.4f} median={np.median(x):.4f} p10={np.quantile(x,.1):.4f} p90={np.quantile(x,.9):.4f}"

for cost in (0.0025,0.005,0.01):
    av=E.p_sale/E.p0*(1-cost); ct=E.p_end/E.p0*(1-cost); diff=av-ct
    print(f'cost={cost:.4f} avoidance_terminal {stats(av)}')
    print(f'cost={cost:.4f} control_terminal   {stats(ct)}')
    print(f'cost={cost:.4f} diff_avoid_minus_control {stats(diff)} frac_diff>0={float((diff>0).mean()):.4f}')

cost=0.005
E['av']=E.p_sale/E.p0*(1-cost); E['ct']=E.p_end/E.p0*(1-cost); E['diff']=E.av-E.ct
# weekly t on diff
E['week']=[datetime.date.fromisoformat(x).isocalendar()[:2] for x in E.date]
wk=E.groupby('week')['diff'].mean()
tstat=wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))) if len(wk)>1 else np.nan
print(f'weekly_diff weeks={len(wk)} mean_weekly={wk.mean():.4f} t={tstat:.3f}')
# two segments
for name,sub in [('seg1_<=2023',E[E.date<='2023-12-31']),('seg2_>=2024',E[E.date>='2024-01-01'])]:
    w=sub.groupby('week')['diff'].mean()
    tt=w.mean()/(w.std(ddof=1)/np.sqrt(len(w))) if len(w)>1 else np.nan
    print(f'{name} n={len(sub)} diff_mean={sub["diff"].mean():.4f} diff_median={sub["diff"].median():.4f} '
          f'av_median={sub.av.median():.4f} ct_median={sub.ct.median():.4f} weekly_t={tt:.3f} weeks={len(w)}')
E['year']=E.date.str[:4].astype(int)
for y,sub in E.groupby('year'):
    print(f'year {y} n={len(sub)} diff_mean={sub["diff"].mean():.4f} diff_median={sub["diff"].median():.4f} '
          f'av_median={sub.av.median():.4f} ct_median={sub.ct.median():.4f} pre60_median={sub.pre_ret.median():.4f}')
for a in (2021,2022,2023,2024):
    sub=E[(E.year>=a)&(E.year<=a+2)]
    print(f'rolling3y {a}-{a+2} n={len(sub)} diff_mean={sub["diff"].mean():.4f} diff_median={sub["diff"].median():.4f}')

# (no calendar NAV: overlapping event cohorts compounding is not a portfolio; event MDD above is the DD metric)
# ---- delisting (descriptive only) ----
m=pd.read_csv(f'{W}/data/meta.csv'); m['sym']=m['code'].str.replace('.','',regex=False)
sym_idx={s:i for i,s in enumerate(syms)}
od=m[m.outDate.notna()&(m.outDate>=days[0])&(m.outDate<=days[-1])].copy()
print(f'FUNNEL delist_outDate_in_panel={len(od)}')
rows=[]
for _,r in od.iterrows():
    j=sym_idx.get(r.sym)
    if j is None: continue
    # first panel day >= outDate
    cand=[i for i,x in enumerate(days) if x>=r.outDate]
    if not cand: continue
    iend=last_finite(j,0,cand[0])
    if iend is None or iend<60: continue
    ipre=last_finite(j,iend-75,iend-60)
    sealed=sum(1 for i in range(iend-59,iend+1) if sealed_down(i,j))
    rows.append(dict(sym=r.sym,outDate=r.outDate,last_day=days[iend],last_close=C[iend,j],
                     pre60_ret=(C[iend,j]/C[ipre,j]-1 if ipre is not None else np.nan),
                     sealed_down_60=sealed,isST_last=bool(isST[iend,j])))
D=pd.DataFrame(rows)
print(f'FUNNEL delist_with_last_trade_and_60d={len(D)}')
if len(D):
    print(f"delist pre60_ret {stats(D.pre60_ret)}")
    print(f"delist sealed_down_days_last60 median={D.sealed_down_60.median():.0f} mean={D.sealed_down_60.mean():.2f} max={D.sealed_down_60.max()}")
    print(f"delist isST_at_last_trade={int(D.isST_last.sum())}/{len(D)} last_close_median={D.last_close.median():.3f}")
    D['year']=D.outDate.str[:4]
    for y,sub in D.groupby('year'):
        print(f'delist_year {y} n={len(sub)} pre60_median={sub.pre60_ret.median():.4f}')
print('delist_post_terminal=UNVERIFIED (no post-delist price field; not assumed zero; not pooled)')
print('formal_pass=0 (no odd/even split-half run; avoidance/exclusion description only, not a buy signal)')
