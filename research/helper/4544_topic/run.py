#!/usr/bin/env python3
"""4544 62信号滑点0.1/0.3/0.5%下终值与回撤(梯度审计,不救活).
62冻结规则同4533/4539: 主板,点时isST<0.5,含面板内退市,上市>=120日,bad60=0,价>=3,
信号t-1: r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2, 爆发日候选>20弃权,
t收盘入场(封涨停剔除)->t+10收盘离场(跌停封死/停牌顺延),8槽等权30种子随机抽取.
滑点口径(写清防双计):
 主报 STACKED: 单边额外滑点s(买价x(1+s),卖价x(1-s)) 叠加在既有0.5%往返打包成本之上,
   每腿净因子 = 毛因子*(1-s)/(1+s) - 0.005. 与1773单边额外滑点口径一致.
 附报 REPLACE: 滑点替代打包成本(不叠加), 净因子 = 毛因子*(1-s)/(1+s) - 0.
   显性费率未另计,故REPLACE为下限摩擦参照,非真实成本.
 持仓市值按买入滑点后成本标记(cap*P/(ent*(1+s))),回撤含入场滑点.
 对照=PIT主板等权(0.5%档月换手成本,终值1.2434;毛1.3380),对照不另收滑点(对策略保守).
formal_pass=0. 复跑: python3 run.py > output.txt (只读本地18w-work面板)
"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} K=8 frozen seeds=30 slip_oneway=0.1/0.3/0.5% modes=STACKED(+0.5%cost)/REPLACE(no_cost) no_new_rule_search")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
assert days[t23]=='2023-12-29'
print(f"WINDOW {days[s]}..{days[e]} days={L_} entry_days={e-s} seg_split={days[t23]} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
print(f"FUNNEL panel_stocks={N} mainboard={int(main.sum())} window_stockdays_main={int(main.sum())*L_}")

# PIT equal-weight benchmark (4533 canonical)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
print(f"BENCH_FUNNEL elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f} min={int(cnt_b[s:e+1].min())} max={int(cnt_b[s:e+1].max())}")
months={}
for t in range(s,e):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r_b[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def bench_nav(rate):
    nav=np.zeros(L_); eq=1.0
    for k,t in enumerate(range(s,e+1)):
        eq*=(1+r_b[t])
        if t==e or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
        nav[k]=eq
    return nav
bench={r:bench_nav(r) for r in (0.0,0.005)}
for rate,b in bench.items():
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380)<0.00005 and abs(bench[0.005][-1]-1.2434)<0.00005
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# 62 frozen candidate pool
def pct_mats(price_floor=3.0):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
elig,pr,pa,po=pct_mats()
print(f"FUNNEL elig_stockdays_window={int(elig[s:e].sum())} per_day_mean={elig[s:e].sum(1).mean():.1f}")
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
print(f"FUNNEL mask62_stockdays_window={int(mask[s:e].sum())} burst_days_raw_gt20={int((mask[s:e].sum(1)>20).sum())}")
cv={}
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
cand_total=sum(len(v) for v in cv.values())
print(f"CAND62 total={cand_total} cand_days={len(cv)} cand_per_day_mean={np.mean([len(v) for v in cv.values()]):.2f}")
assert cand_total==6258 and len(cv)==1182

def run62(seed,slip,base_cost,K=8):
    w0=1.0/K; rng=np.random.default_rng(seed)
    cap=np.full(K,w0); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; occ=np.zeros(L_); deferred=0
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j]:
                if (traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e:
                    cap[j]*=float(P[t,hold_i[j]]/ent_f[j]*(1-slip)/(1+slip)-base_cost); legs+=1; hold_i[j]=-1
                else: deferred+=1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]/(1+slip)
        eq[t-s]=v.sum(); occ[t-s]=float((hold_i>=0).sum())
    return eq,legs,occ,deferred

# weekly
wk_keys=[]; wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen:
        seen[key]=len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk); wk_end_dates=[days[s+k] for k in wk_endk]
wk_yr=np.array([int(x[:4]) for x in wk_end_dates[1:]])
print(f"WEEKS n_nav={len(wk_endk)} n_ret={len(wk_endk)-1} seg1_weeks={int((wk_yr<=2023).sum())} seg2_weeks={int((wk_yr>=2024).sum())}")
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
def tstat(v): return float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
bench_wk=weekly_log(bench[0.005]); bench_wk_gross=weekly_log(bench[0.0])

def report(mode,slip,base_cost):
    rr=[run62(sd,slip,base_cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); legs=np.array([x[1] for x in rr],float)
    dds=np.array([np.min(q/np.maximum.accumulate(q)-1) for q in eqs])
    seg1=eqs[:,t23-s]; seg2=eqs[:,-1]/eqs[:,t23-s]
    med=np.median(eqs,axis=0); y=weekly_log(med)
    seed_wt=np.array([tstat(weekly_log(q)) for q in eqs])
    seed_xt=np.array([tstat(weekly_log(q)-bench_wk) for q in eqs])
    yr_end={yr:max(i for i,dd in enumerate(days) if dd<=f'{yr}-12-31') for yr in range(2021,2026)}; yr_end[2026]=e
    yrf={}; prev=np.ones(30)
    for yr in range(2021,2027):
        cur=eqs[:,yr_end[yr]-s]; yrf[yr]=float(np.median(cur/prev)); prev=cur
    eff_drag=1-(1-slip)/(1+slip)  # roundtrip slip drag on gross factor ~2s
    print(f"SLIP mode={mode} slip_oneway={slip:.4f} base_cost={base_cost:.4f} eff_roundtrip_slip_drag={eff_drag:.4f} total_drag_approx={eff_drag+base_cost:.4f} "
          f"term_med={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f} dd_medcurve={np.min(med/np.maximum.accumulate(med)-1):.4f} "
          f"seg1_term_med={np.median(seg1):.4f} seg2_term_med={np.median(seg2):.4f} "
          f"medcurve_week_t={tstat(y):.3f} excess_t_vs_bench05={tstat(y-bench_wk):.3f} seed_week_t_med={np.median(seed_wt):.3f} seed_excess_t_med={np.median(seed_xt):.3f} "
          f"legs_med={np.median(legs):.0f} occ_mean={np.mean([x[2].mean()/8 for x in rr]):.4f} deferred_med={np.median([x[3] for x in rr]):.0f} "
          +" ".join(f"y{yr}={yrf[yr]:.4f}" for yr in range(2021,2027)))
    # segment weekly t (median curve)
    for lab,m in (("seg1",wk_yr<=2023),("seg2",wk_yr>=2024)):
        print(f"SLIPSEG mode={mode} slip_oneway={slip:.4f} {lab} medcurve_week_t={tstat(y[m]):.3f} excess_t={tstat(y[m]-bench_wk[m]):.3f} n_weeks={int(m.sum())}")
    return eqs,legs

# replica: slip0 + base0.5% must equal 4533 term 2.7307
eq0,legs0=report("BASE",0.0,0.005)
assert abs(np.median(eq0[:,-1])-2.7307)<0.00005, np.median(eq0[:,-1])
print(f"REPLICA_OK slip0_base05 term_med={np.median(eq0[:,-1]):.4f} (4533/4539)")
results={}
for slip in (0.001,0.003,0.005):
    results[("STACKED",slip)]=report("STACKED",slip,0.005)
for slip in (0.001,0.003,0.005):
    results[("REPLACE",slip)]=report("REPLACE",slip,0.0)
# legs identical across all (slip does not affect picks)
for k,(eqs,legs) in results.items():
    assert np.array_equal(legs,legs0), k
print("LEGS_IDENTICAL all_modes_slips=1 (picks unchanged, only friction differs)")
print("NOTE STACKED total approx drag/leg: slip0.1%->0.70%, 0.3%->1.10%, 0.5%->1.50% (eff slip drag 0.20/0.60/1.00% + base 0.5%); REPLACE drag = eff slip only, explicit fees not counted")
print("NOTE bench charged 0.5% monthly-turnover cost only, no slippage: excess t conservative for strategy; weekly t descriptive (overlap/autocorr/in-sample rule)")
print("NOTE known background: 62 already fails at 0.2% one-way extra slippage / kill line median one-way >0.15%; this audit only grades 0.1/0.3/0.5, does not revive")
print("formal_pass=0 (slippage gradient audit only; frozen 8-slot unchanged, 62 remains paper-only, no split-half pass claimed)")
