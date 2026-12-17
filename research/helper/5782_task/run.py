#!/usr/bin/env python3
"""5782 632联合分位稳定性: 5776的26笔池/22笔成交 bootstrap + 删top1-3后分位区间,只报告。
机制: 26笔池/22笔成交小样本,单笔log贡献占终值比例大,分位对单笔极敏感;量化不稳定,不立过滤不扫阈值。
口径逐字沿用5776(5770联合池): 主板PIT isST含退市,信号日开盘买持5日T+1可执行,封涨停不可买剔除,
联合门=市值>elig20分位 & amt20>=5000万,容量A=100万r=2%,成本0.25/0.5/1.0%(1.0=0.5冻结+0.5滑点并入,5776主口径;0.5为冻结成本敏感性)。
Bootstrap A(主): 中位种子22笔成交有放回重抽22笔,按抽样顺序逐笔重算容量frac后复利,10000次固定seed;
  每boot终值映射到5776同种子B broad随机1000分布得boot分位分布(分位区间)。
Bootstrap B(敏感性): 26笔池事件有放回重抽26笔,按入场日排序后同顺序非重叠引擎执行(同日/重叠跳过),10000次;
  成交笔数可变,终值区间只作池层敏感性,不与22笔随机作同口径分位。
删top k=1/2/3: 每张30种子成交表内按cost0.5%单笔log(fac)贡献排序删top k,终值取30表med;
  随机同5776 B主臂口径: 1000次分配到30张删后表(同alloc seed),broad主池+joint_elig敏感性,同持仓数/换手(删后笔数)。
formal_pass=0: 只量化小样本不稳定,不报过线,不触发分半报过线流程;632累计trial=632沿用未重算。
"""
import bisect, csv, datetime as dt, glob, gzip, hashlib, math, pathlib, time
from collections import defaultdict
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

t0=time.time()
W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
ANN=str(W/"goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
CAP=10000.0
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2',flush=True)
d=np.load(DATA/'cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
bs=np.load(WORK/'bs_aligned_v2.npz',allow_pickle=False)
isST=bs['isST'].astype(bool); ISST=bs['isST'].astype(float)
assert list(bs['days'])==days and list(bs['syms'])==syms
print(f'v2 T={T} N={N} window 2021-01-04..2026-11-30',flush=True)
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); e=days.index('2026-11-30')

# ---- elig_base / amt20 / MCAP: 5765 verbatim calibers ----
main=np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sliding_window_view(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig_base=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
fin=defaultdict(list)
with gzip.open(DATA/'fin_bs.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        code=row['code'].replace('.','')
        try: ts=float(row['totalShare'])
        except Exception: continue
        if ts>0 and row['pubDate']: fin[code].append((row['pubDate'],ts))
for k in fin: fin[k].sort()
print(f'FIN codes_with_totalShare={len(fin)} syms={N} syms_without_fin={sum(1 for x in syms if x not in fin)}',flush=True)
TS=np.full((T,N),np.nan)
for i,x in enumerate(syms):
    rec=fin.get(x)
    if not rec: continue
    pubs=[r[0] for r in rec]; vals=[r[1] for r in rec]
    idx=np.searchsorted(np.array(pubs),np.array(days),side='right')-1
    ok=idx>=0; TS[ok,i]=np.array(vals)[idx[ok]]
MCAP=Cf*TS
print(f'MCAP elig_coverage={np.isfinite(MCAP[s:e][elig_base[s:e]]).mean():.4f} elig_mcap_med_yi={np.nanmedian(MCAP[s:e][elig_base[s:e]])/1e8:.1f}',flush=True)
_thr={}
def thr_q20(t):
    if t not in _thr:
        v=MCAP[t][elig_base[t]]; v=v[np.isfinite(v)]
        _thr[t]=float(np.percentile(v,20)) if len(v) else np.nan
    return _thr[t]

# ---- shared event build (548/4950 verbatim logic, hold=5) ----
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
    ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
    return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build(sig,hold=5):
    by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0)
    for t in range(s,e+1):
        if not sig[t].any(): continue
        en=t; ex_tgt=en+hold-1
        if ex_tgt>=T: continue
        sel=np.where(sig[t])[0]
        ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
        for i in sel:
            o=O[en,i]
            if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
            if isST[en,i]: sk['st_en']+=1; continue
            if Cf[t-1,i]<3: sk['lowprice']+=1; continue
            if o>=1.095*Cf[t-1,i]: sk['sealed']+=1; continue
            sh=int(CAP//(o*100))*100
            if sh<=0: sk['lot0']+=1; continue
            if not ok[i]: sk['exit_void']+=1; continue
            lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],
                            f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
        if lst: by[t]=lst
    return by,sk
def pos60_lowcold(sig,cf_pos=False):
    # 548: pos60 on C, lowcold[61:]=(pos60[60:-1]<=.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
    # 632(4950): pos60 on Cf, per-event pos60[t-1]<=.40 & Cf[t-1]/Cf[t-21]-1<=0, t>=61
    base=Cf if cf_pos else C
    pos60=np.full((T,N),np.nan)
    for j0 in range(0,N,512):
        w=sliding_window_view(base[:,j0:j0+512],60,axis=0)
        mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
        pos60[59:,j0:j0+512]=np.where(mx>mn,(base[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
    if cf_pos:
        out=np.zeros((T,N),bool)
        tt,ii=np.where(sig)
        for t,i in zip(tt,ii):
            if t>=61 and np.isfinite(pos60[t-1,i]) and pos60[t-1,i]<=0.40 and Cf[t-1,i]/Cf[t-21,i]-1<=0:
                out[t,i]=True
        return out
    lowcold=np.zeros((T,N),bool)
    lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
    return sig&lowcold


# ---- 632 signal (4950 verbatim, via 5770) ----
rows=[]
for fpath in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
    rows.append(pd.read_csv(fpath,usecols=['code','signal_date','category','stage','title'],dtype={'code':str}))
allann=pd.concat(rows,ignore_index=True)
allann['code']=allann.code.astype(str).str.zfill(6); allann['signal_date']=allann.signal_date.astype(str).str[:10]
prior=allann[(allann.category=='contract')&(allann.title.str.contains('中标',na=False))&(~allann.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))]
pmap={}
for c,sd in zip(prior.code,prior.signal_date): pmap.setdefault(c,[]).append(dt.date.fromisoformat(sd))
trig=allann[(allann.category=='increase')&(allann.stage=='plan')&(~allann.title.str.contains('终止|取消',na=False))].sort_values(['code','signal_date']).drop_duplicates(['code','signal_date'])
seq=[]
for _,row in trig.iterrows():
    dd=dt.date.fromisoformat(row.signal_date)
    if any(31<=(dd-d0).days<=365 for d0 in pmap.get(row.code,[])): seq.append((row.code,row.signal_date))
keep632=[]; last={}
for c,sd in seq:
    dd=dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep632.append((c,sd)); last[c]=dd
inc632=np.zeros((T,N),bool)
for code,sd in keep632:
    if sd in day_idx and code in code_idx: inc632[day_idx[sd],code_idx[code]]=True
sig632raw=inc632.copy(); sig632raw[:s]=False; sig632raw[e+1:]=False
sig632=pos60_lowcold(sig632raw,cf_pos=True)
print(f'632 FUNNEL inc_plan_raw={len(trig)} sequence={len(seq)} dedup={len(keep632)} signal_before_lowcold={int(sig632raw.sum())} signal={int(sig632.sum())} signal_days={int((sig632.sum(1)>0).sum())}',flush=True)
by632,sk632=build(sig632)
print(f'632 buyable={sum(len(v) for v in by632.values())} days={len(by632)} skips={sk632}',flush=True)


# ---- constraints predicates (5765 calibers, en=entry day) ----
def keep_mcap(ev): return bool(np.isfinite(MCAP[ev['en'],ev['i']]) and MCAP[ev['en'],ev['i']]>thr_q20(ev['en']))
def keep_amt(ev,thr=5e7): return bool(100.0*amt20[ev['en']-1,ev['i']]>=thr)
def filt(by,pred):
    out={}
    for t,lst in by.items():
        k=[ev for ev in lst if pred(ev)]
        if k: out[t]=k
    return out
def pool_n(by): return sum(len(v) for v in by.values())

def basket(by,seed,cost=0.005,A_wan=None,r=None,slip_open=None):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        lst=by[t]; tr=dict(lst[int(rng.integers(len(lst)))])
        gross=(1+tr['r'])/(1+slip_open)-1 if slip_open is not None else tr['r']
        frac=1.0
        if r is not None and A_wan:
            intended=A_wan*1e4*cap*tr['f']
            frac=min(1.0,r*100.0*AMT[tr['en'],tr['i']]/intended) if intended>0 else 0.0
        tr['frac']=frac; tr['fac']=1+tr['f']*frac*(gross-cost)
        taken.append(tr); free=tr['ex']; cap*=tr['fac']
    return cap,taken
def daily_dd(taken,cost,slip_open):
    # mark-to-market daily equity s..e: idle=cap, in-hold cap_before*(1+f*frac*((Cf/O_en)/(1+slip)-1-cost_mark0))
    # cost charged at exit only (fac at ex); intra-hold mark excludes cost, exit day = post-cost cap.
    eq=np.ones(e-s+1); cap=1.0; ti=0
    taken=sorted(taken,key=lambda x:x['en'])
    for t in range(s,e+1):
        while ti<len(taken) and taken[ti]['ex']<t:
            cap*=taken[ti]['fac']; ti+=1
        cur=cap
        if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
            tr=taken[ti]
            if t==tr['ex']: cur=cap*tr['fac']
            else:
                g=(Cf[t,tr['i']]/O[tr['en'],tr['i']])/(1+slip_open if slip_open else 1.0)-1
                cur=cap*(1+tr['f']*tr['frac']*g)
        eq[t-s]=cur
    return float(np.min(eq/np.maximum.accumulate(eq)-1)) if len(eq) else float('nan')
def stats(cand,label,by,cost=0.005,A_wan=None,r=None,slip_open=None,yearly=False):
    terms=[];dds=[];ntr=[];trunc=[];invf=[];runs=[]
    for sd in range(30):
        cap,tr=basket(by,sd,cost,A_wan,r,slip_open)
        terms.append(cap);runs.append(tr);ntr.append(len(tr));dds.append(daily_dd(tr,cost,slip_open))
        fr=np.array([x['frac'] for x in tr]) if tr else np.array([1.0])
        trunc.append(float(np.mean(fr<1-1e-12))); invf.append(float(np.mean(fr)))
    terms=np.array(terms); ms=int(np.argsort(terms)[15])
    wk={}
    for x in runs[ms]:
        y,w,_=dt.date.fromisoformat(x['date']).isocalendar()
        wk[(y,w)]=wk.get((y,w),0.0)+(math.log(x['fac']) if x['fac']>0 else 0.0)
    xv=np.array(list(wk.values()))
    wt=float(xv.mean()/(xv.std(ddof=1)/math.sqrt(len(xv)))) if len(xv)>2 and xv.std(ddof=1)>0 else float('nan')
    def segmed(mask):
        vals=[float(np.prod([x['fac'] for x in tr if mask(x['yr'])])) if any(mask(x['yr']) for x in tr) else np.nan for tr in runs]
        return float(np.nanmedian(vals)) if not all(np.isnan(vals)) else float('nan')
    seg1,seg2=segmed(lambda y:y<=2023),segmed(lambda y:y>=2024)
    print(f'STAT {cand} {label} pool_n={pool_n(by)} entry_days={len(by)} cost={cost:.4f} A_wan={A_wan} r={r} slip_open={slip_open} '
          f'term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} trades_med={np.median(ntr):.0f} '
          f'dd_med={np.median(dds):.4f} trunc_share_med={np.median(trunc):.4f} invested_frac_med={np.median(invf):.4f} '
          f'seg21-23={seg1:.4f} seg24-26={seg2:.4f} weeks={len(xv)} weekly_t={wt:.2f} median_seed={ms}',flush=True)
    if yearly:
        ys=[]
        for y in range(2021,2027):
            ys.append(f'{y}:{segmed(lambda yy,y=y:yy==y):.4f}')
        print(f'YEARLY {cand} {label} '+' '.join(ys),flush=True)
    return float(np.median(terms))


# ---- 5776: 632 joint pool (5770) + random control (5772/5755 caliber) ----
by0=by632
by_m=filt(by0,keep_mcap); by_a=filt(by0,keep_amt)
by_j=filt(by0,lambda ev: keep_mcap(ev) and keep_amt(ev))
evs=[ev for v in by0.values() for ev in v]
bp=sum(keep_mcap(ev) and keep_amt(ev) for ev in evs)
omf=sum((not keep_mcap(ev)) and keep_amt(ev) for ev in evs)
oaf=sum(keep_mcap(ev) and (not keep_amt(ev)) for ev in evs)
bf=sum((not keep_mcap(ev)) and (not keep_amt(ev)) for ev in evs)
print(f'FUNNEL 632 stage0_base n={pool_n(by0)} entry_days={len(by0)}',flush=True)
print(f'FUNNEL 632 stage1_+mcap n={pool_n(by_m)} stage2_+amt5000w_joint n={pool_n(by_j)} entry_days={len(by_j)} keep_vs_base={pool_n(by_j)/pool_n(by0):.4f}',flush=True)
print(f'FUNNEL 632 alt_order_amt_first n={pool_n(by_a)} then_mcap_n={pool_n(by_j)}',flush=True)
print(f'OVERLAP 632 both_pass={bp} only_mcap_fail={omf} only_amt_fail={oaf} both_fail={bf} sum={bp+omf+oaf+bf}',flush=True)
assert pool_n(by0)==35 and pool_n(by_j)==26 and len(by_j)==24
a0=stats('632','ANCHOR_base_cost0.5',by0,0.005); assert abs(a0-1.5274)<5e-5
print('ASSERT 632 baseline anchor 1.5274 reproduced OK',flush=True)
# joint close arm A=100wan r=2%, costs 0.25/0.5/1.0 (1.0 = 0.5 frozen + 0.5 slip-as-cost, 5770 L4)
JOINT_ANCHOR={0.0025:1.4586,0.005:1.3852,0.01:1.2482}
scheds={}; terms={}
for cost in (0.0025,0.005,0.01):
    med=stats('632',f'JOINT_close_A100_r2_cost{cost:.4f}',by_j,cost,100.0,0.02,yearly=True)
    assert abs(med-JOINT_ANCHOR[cost])<5e-5,(cost,med)
    terms[cost]={}
    for sd in range(30):
        cap,tr=basket(by_j,sd,cost,100.0,0.02)
        terms[cost][sd]=cap
        if cost==0.01: scheds[sd]=tr
    assert abs(float(np.median(list(terms[cost].values())))-med)<1e-12
print('ASSERT joint anchors 1.4586/1.3852/1.2482 reproduce 5770 OK',flush=True)
stats('632','JOINT_open_slip0.5+cost0.5_A100_r2',by_j,0.005,100.0,0.02,slip_open=0.005,yearly=True)
med={c:float(np.median(list(terms[c].values()))) for c in terms}
ms=int(np.argsort([terms[0.01][i] for i in range(30)])[15])
for c in (0.0025,0.005,0.01):
    v=np.array([terms[c][i] for i in range(30)])
    print(f'STRAT joint_close cost={c:.4f} med30={med[c]:.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} median_seed_cost1.0={ms} median_seed_term={terms[c][ms]:.4f}',flush=True)
tr_ms=scheds[ms]
print(f"SCHED median_seed={ms} trades={len(tr_ms)} entry_days={len(set(x['en'] for x in tr_ms))} first_entry={days[min(x['en'] for x in tr_ms)]} last_entry={days[max(x['en'] for x in tr_ms)]}",flush=True)
ntr=np.array([len(scheds[i]) for i in range(30)],float)
print(f'HOLD_TURN 30sched trades min={ntr.min():.0f} med={np.median(ntr):.0f} max={ntr.max():.0f} entry_days_med={np.median([len(set(x["en"] for x in scheds[i])) for i in range(30)]):.0f} distinct_schedules={len(set(tuple((x["en"],x["i"]) for x in scheds[i]) for i in range(30)))}',flush=True)
dh=np.zeros(e-s+1,int)
for x in tr_ms: dh[x['en']-s:x['ex']-s+1]+=1
print(f"HOLD_TURN median_sched daily_hold_mean={dh.mean():.3f} max={dh.max()} hold_ge1_share={(dh>=1).mean():.4f} entries_per_year={len(tr_ms)/((e-s+1)/252):.1f}",flush=True)
print(f"SMALL_SAMPLE joint_pool=26 entry_days=24 trades_med={np.median(ntr):.0f} note=percentile_unstable_small_n",flush=True)

# random pools (open-buy buyable caliber of 632 build; joint_elig adds the two joint gates)
def pool_mask(t,kind):
    o=O[t]
    broad=(main & np.isfinite(o) & (o>0) & (o<=100.0) & ~isST[t] & (Cf[t-1]>=3)
           & (o<1.095*Cf[t-1]) & np.isfinite(C[t]))
    if kind=='broad': return broad
    if kind=='joint_elig':
        return broad & np.isfinite(MCAP[t]) & (MCAP[t]>thr_q20(t)) & (100.0*amt20[t-1]>=5e7)
    raise ValueError(kind)

def run_random_sched(tr,reps,seed,kind):
    """Same entry days / trade count / turnover as schedule tr (single-stock sequential,
    non-overlapping by construction of tr; random exit defer may differ per stock).
    Per rep sequential: f=lot fraction at CAP=10000, frac=capacity A=100wan r=2% on
    running capital, fac=1+f*frac*(C[ex]/O[en]-1-cost), ex=defer(en+4) same defer logic.
    Same draws evaluated at costs 0.25/0.5/1.0%."""
    rng=np.random.default_rng(seed)
    picks=np.empty((reps,len(tr)),dtype=int); pool_sizes=[]
    for c,x in enumerate(tr):
        pool=np.where(pool_mask(x['en'],kind))[0]; pool_sizes.append(len(pool))
        assert len(pool)>=1
        picks[:,c]=pool[rng.integers(0,len(pool),size=reps)]
    out={}
    for cost in (0.0025,0.005,0.01):
        cap=np.ones(reps)
        for c,x in enumerate(tr):
            en=x['en']; ii=picks[:,c]; o=O[en,ii]
            sh=np.floor(CAP/(o*100))*100; f=sh*o/CAP
            intended=100.0*1e4*cap*f
            frac=np.minimum(1.0,0.02*100.0*AMT[en,ii]/np.where(intended>0,intended,np.inf))
            ex=np.minimum(_next[min(en+4,T-1),ii],min(en+64,T-1))
            gross=C[ex,ii]/o-1
            cap=cap*(1+f*frac*(gross-cost))
        out[cost]=cap
    return out,pool_sizes

def pct_report(name,rand,strat):
    rand=np.asarray(rand,float)
    if np.isscalar(strat): n_ge=int((rand>=strat).sum()); ss=f"{strat:.4f}"
    else: n_ge=int((rand>=np.asarray(strat)).sum()); ss="paired"
    n=len(rand); pctile=(n-n_ge)/n*100; p_raw=n_ge/n; p_adj=(n_ge+1)/(n+1)
    se_pp=math.sqrt(p_adj*(1-p_adj)/n)*100
    from math import comb,log
    def cdf_le(k,n,p):
        if p<=0: return 1.0
        if p>=1: return 0.0 if k<n else 1.0
        ts=[log(comb(n,i))+i*log(p)+(n-i)*log(1-p) for i in range(k+1)]; mx=max(ts)
        return math.exp(mx)*sum(math.exp(x-mx) for x in ts)
    if n_ge==0: p_lo=0.0
    else:
        lo,hi=0.0,1.0
        for _ in range(50):
            mid=(lo+hi)/2
            if cdf_le(n_ge-1,n,mid)>0.975: lo=mid
            else: hi=mid
        p_lo=(lo+hi)/2
    lo,hi=0.0,1.0
    for _ in range(50):
        mid=(lo+hi)/2
        if cdf_le(n_ge,n,mid)>0.025: lo=mid
        else: hi=mid
    p_hi=(lo+hi)/2; half=n//2
    if np.isscalar(strat): ph=[float((rand[:half]<strat).mean()*100),float((rand[half:]<strat).mean()*100)]
    else:
        st=np.asarray(strat); ph=[float((rand[:half]<st[:half]).mean()*100),float((rand[half:]<st[half:]).mean()*100)]
    res=dict(n_ge=n_ge,pctile=pctile,p_raw=p_raw,p_adj=p_adj)
    print(f"PCT {name} strat={ss} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} p90={np.percentile(rand,90):.4f} p99={np.percentile(rand,99):.4f} max={rand.max():.4f} n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.3f} cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={ph[0]:.2f}/{ph[1]:.2f}",flush=True)
    return res

# ---- 5782: bootstrap + delete-top stability (5776 caliber frozen) ----
COSTS=(0.0025,0.005,0.01)
def seq_term(trades,cost):
    """Sequential recompute with capacity frac on running capital (A=100wan,r=2%)."""
    cap=1.0; facs=[]
    for x in trades:
        intended=100.0*1e4*cap*x['f']
        frac=min(1.0,0.02*100.0*AMT[x['en'],x['i']]/intended) if intended>0 else 0.0
        fac=1+x['f']*frac*(x['r']-cost); facs.append(fac); cap*=fac
    return cap,facs
# anchor: median schedule sequential recompute == 5776 med30 (median seed term)
for c in COSTS:
    tt,_=seq_term(tr_ms,c); assert abs(tt-med[c])<1e-9,(c,tt,med[c])
print('ASSERT median-sched seq_term == med30 anchors OK',flush=True)
# top contributors in median schedule, ranked by log fac at cost 0.5%
_,fac05=seq_term(tr_ms,0.005); _,fac10=seq_term(tr_ms,0.01)
order=np.argsort([-math.log(f) for f in fac05])
totlog05=sum(math.log(f) for f in fac05); totlog10=sum(math.log(f) for f in fac10)
for rank,j in enumerate(order[:5],1):
    x=tr_ms[j]
    print(f"TOP rank={rank} date={x['date']} sym={x['sym']} r={x['r']:.4f} f={x['f']:.4f} "
          f"fac_cost0.005={fac05[j]:.4f} logfac={math.log(fac05[j]):.4f} logshare05={math.log(fac05[j])/totlog05:.4f} "
          f"fac_cost0.01={fac10[j]:.4f} logshare10={math.log(fac10[j])/totlog10:.4f}",flush=True)
for k in (1,2,3):
    print(f"CONC top{k} logshare_cost0.005={sum(math.log(fac05[j]) for j in order[:k])/totlog05:.4f} "
          f"logshare_cost0.01={sum(math.log(fac10[j]) for j in order[:k])/totlog10:.4f} "
          f"n_trades={len(tr_ms)} pool_n=26",flush=True)
# leave-one-out on median schedule
for c in COSTS:
    loo=[seq_term([x for jj,x in enumerate(tr_ms) if jj!=j],c)[0] for j in range(len(tr_ms))]
    jw=int(np.argmin(loo))
    print(f"LOO cost={c:.4f} term_min={min(loo):.4f} term_med={np.median(loo):.4f} term_max={max(loo):.4f} "
          f"full={med[c]:.4f} worst_delete={tr_ms[jw]['date']}/{tr_ms[jw]['sym']}",flush=True)

def reduced_sched(tr,k):
    if k==0: return list(tr)
    _,fc=seq_term(tr,0.005)
    drop=set(int(j) for j in np.argsort([-math.log(f) for f in fc])[:k])
    return [x for j,x in enumerate(tr) if j not in drop]

REPS=1000
randB={}   # (kind,k,cost) -> array ; k=0 broad reused for bootstrap percentile mapping
deltop={}
for k in (0,1,2,3):
    red={sd:reduced_sched(scheds[sd],k) for sd in range(30)}
    ntr_k=[len(red[sd]) for sd in range(30)]
    terms_k={c:np.array([seq_term(red[sd],c)[0] for sd in range(30)]) for c in COSTS}
    med_k={c:float(np.median(terms_k[c])) for c in COSTS}
    medsched_k={c:seq_term(reduced_sched(tr_ms,k),c)[0] for c in COSTS}
    deltop[k]=(med_k,medsched_k)
    for c in COSTS:
        print(f"DELTOP k={k} cost={c:.4f} trades_med={np.median(ntr_k):.0f} trades_min={min(ntr_k)} trades_max={max(ntr_k)} "
              f"term_med30={med_k[c]:.4f} p10={np.percentile(terms_k[c],10):.4f} p90={np.percentile(terms_k[c],90):.4f} "
              f"term_median_sched={medsched_k[c]:.4f} drop_vs_k0_med30={med_k[c]/med[c]-1:.4f}",flush=True)
    for kind,seedB in (('broad',57760102),('joint_elig',57760202)):
        alloc=np.random.default_rng(seedB).integers(0,30,size=REPS)
        tb={c:np.empty(REPS) for c in COSTS}
        for sd in range(30):
            pos=np.where(alloc==sd)[0]
            if len(pos)==0: continue
            o,_ps=run_random_sched(red[sd],len(pos),57761000+sd+(0 if kind=='broad' else 1000),kind)
            for c in COSTS: tb[c][pos]=o[c]
        for c in COSTS:
            randB[(kind,k,c)]=tb[c]
            res=pct_report(f"B_{kind}_deltop{k}_cost{c:.4f}_vs_med30",tb[c],med_k[c])
            if k==0 and c==0.01:
                exp=81.20 if kind=='broad' else 82.50
                assert abs(res['pctile']-exp)<1e-9,(kind,res)
                print(f'ASSERT k0 B_{kind} cost0.01 pctile {exp} reproduces 5776 OK',flush=True)
        pct_report(f"B_{kind}_deltop{k}_cost0.0100_vs_paired",tb[0.01],
                   np.array([terms_k[0.01][i] for i in alloc]))

# Bootstrap A: executed-trade bootstrap, median schedule 22 trades, 10000 reps
BOOT=10000; BSEED_A=57820101
f_arr=np.array([x['f'] for x in tr_ms]); r_arr=np.array([x['r'] for x in tr_ms])
amt_arr=np.array([AMT[x['en'],x['i']] for x in tr_ms])
idx=np.random.default_rng(BSEED_A).integers(0,len(tr_ms),size=(BOOT,len(tr_ms)))
QS=(2.5,5,10,25,50,75,90,95,97.5)
for c in COSTS:
    cap=np.ones(BOOT)
    for j in range(len(tr_ms)):
        jj=idx[:,j]
        frac=np.minimum(1.0,0.02*100.0*amt_arr[jj]/(100.0*1e4*cap*f_arr[jj]))
        cap=cap*(1+f_arr[jj]*frac*(r_arr[jj]-c))
    q=np.percentile(cap,QS)
    rand_sorted=np.sort(randB[('broad',0,c)])
    bpct=np.searchsorted(rand_sorted,cap,side='left')/REPS*100.0
    bq=np.percentile(bpct,QS)
    print(f"BOOT_A trades n={len(tr_ms)} reps={BOOT} seed={BSEED_A} cost={c:.4f} full_term={med[c]:.4f} "
          f"term_q="+'/'.join(f"p{qq:g}:{v:.4f}" for qq,v in zip(QS,q))+
          f" ci95_width_ratio={q[-1]/q[0]:.4f} share_le1={(cap<=1).mean():.4f} share_lt_full={(cap<med[c]).mean():.4f}",flush=True)
    print(f"BOOT_A_PCTILE vs_B_broad_random1000 cost={c:.4f} full_pctile={(randB[('broad',0,c)]<med[c]).mean()*100:.2f} "
          f"pctile_q="+'/'.join(f"p{qq:g}:{v:.2f}" for qq,v in zip(QS,bq))+
          f" ci95_width_pp={bq[-1]-bq[0]:.2f} share_pctile_ge95={(bpct>=95).mean():.4f} "
          f"share_pctile_ge90={(bpct>=90).mean():.4f} share_pctile_lt50={(bpct<50).mean():.4f}",flush=True)

# Bootstrap B: pool-event bootstrap, 26 joint events resampled, sequential engine
pool_evs=[ev for t in sorted(by_j) for ev in by_j[t]]
assert len(pool_evs)==26
BSEED_B=57820201
idxb=np.random.default_rng(BSEED_B).integers(0,26,size=(BOOT,26))
terms_b={c:np.empty(BOOT) for c in COSTS}; ntr_b=np.empty(BOOT,int)
for rep in range(BOOT):
    samp=sorted((pool_evs[j] for j in idxb[rep]),key=lambda x:x['en'])
    caps={c:1.0 for c in COSTS}; free=-1; n=0
    for x in samp:
        if x['en']<=free: continue
        for c in COSTS:
            intended=100.0*1e4*caps[c]*x['f']
            frac=min(1.0,0.02*100.0*AMT[x['en'],x['i']]/intended) if intended>0 else 0.0
            caps[c]*=1+x['f']*frac*(x['r']-c)
        free=x['ex']; n+=1
    ntr_b[rep]=n
    for c in COSTS: terms_b[c][rep]=caps[c]
print(f"BOOT_B pool_n=26 reps={BOOT} seed={BSEED_B} trades_med={np.median(ntr_b):.0f} "
      f"trades_p10={np.percentile(ntr_b,10):.0f} trades_p90={np.percentile(ntr_b,90):.0f} "
      f"trades_min={ntr_b.min()} trades_max={ntr_b.max()}",flush=True)
for c in COSTS:
    cap=terms_b[c]; q=np.percentile(cap,QS)
    print(f"BOOT_B cost={c:.4f} full_med30={med[c]:.4f} term_q="+
          '/'.join(f"p{qq:g}:{v:.4f}" for qq,v in zip(QS,q))+
          f" ci95_width_ratio={q[-1]/q[0]:.4f} share_le1={(cap<=1).mean():.4f} "
          f"note=variable_trades_not_like_for_like_vs_22trade_random",flush=True)
print("NOTE stability only, no pass claim; raw p not multiple-testing corrected; 632 cumulative trials=632 (not recomputed); "
      "bootstrap resamples in-sample trades/events (no OOS); delete-top is diagnostic, not a filter; "
      "26-pool/22-trade small sample: percentile interval width + delete-top drops above quantify instability")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5782')
