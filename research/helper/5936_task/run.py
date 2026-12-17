"""5866 632极端限定池分位种子敏感性:5861极端低位限定池换预写死新种子集后分位/成分分解稳定性,只报分位不立过滤,formal_pass=0。
5861引擎逐字复用(assert复现5861:极端池分位98.20/98.20/98.20、n_ge18/18/18、成分@0.25%+0.0057/+0.0007/+0.0094),5866段见文末预先写死注释:20组新种子58660001..58660020、每组1000次、全部报告不重掷挑优。
"""
"""5861 632折叠随机池成分分解:5856一般合格股随机池 vs 极端低位限定随机池对照分位与时点/选股成分分解,只报分位不立过滤,formal_pass=0。
5856引擎+随机段逐字复用(assert复现簇连乘2.4933/2.1854/1.6774、分位96.10/96.10/96.20、n_ge39/39/38、随机中位1.3764/1.2044/0.9213),5861段见文末预先写死注释。
"""
"""5856 632簇集折叠后随机对照:5851折叠58簇单元同口径随机分布与分位,只报分位不立过滤,formal_pass=0。
5851引擎逐字复用(下方原docstring起),assert复现5851锚:簇58单元/161笔,mean log@1%+0.0089,片段连乘2.4933/2.1854/1.6774,日等权篮子1.3899/1.1733/0.8369。随机口径预先写死见文末5856段注释,不扫参数/不换池/不换种子。
引擎:5836 run.py逐字复用至联合门/最远间隔分组/ew/fac_by_cost(5831/5826/5821/5811/5816,5770口径,632=中标后31-365日增持计划x低位冷票pos60<=0.40且前20日<=0,联合市值/amt20门26笔池,中位种子22笔,最远>180组12笔);锚assert:基线@0.5% 1.5274,联合1.4586/1.3852/1.2482,最远>180子乘积1.2111/1.1771/1.1118,top2 pos60=0/pre20复现5841。
主口径(预先写死,只报一个,不扫阈值):极端低位=pos60==0(632引擎Cf口径,pos60[t-1],60日窗Cf[t-60:t],入场前收盘=60日最低,与5841 top2的0.0000同类同式)且前20日涨幅Cf[t-1]/Cf[t-21]-1<=0(632低位冷票另一半);增持事件全样本=632同源trig(ann_classified category=increase,stage=plan,标题无终止/取消,code+signal_date去重1707)不要求中标序列,同632做同股>180日去重后取信号,再同632 build可买(ST/前收>=3/封涨停开盘/lot0/离场)+联合市值/amt20门,hold5信号日开盘买,整手f,容量A=100万r=2%截断,30种子篮子。
对照:远隔>180组=5836中位种子成交12笔(子乘积为组内fac连乘,非独立篮子终值);另报极端样本与632池/gt180的重叠及632池内pos60==0子集(同阈值交叉表,非第二口径)。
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

# ---- 5826: farthest qualifying bid gap grouping vs 5821 nearest, report only ----
# Gap fields identical to 5821: ann_classified signal_date for contract-bid rows (pmap) and
# increase-plan rows; qualifying iff 31<=(increase-bid).days<=365; entry=increase signal_date.
# 5821 convention: nearest (min gap). 5826 convention: farthest (max gap, still <=365).
# Fixed bins <=90/91-180/>180. announce_date gap not loaded -> unverified.
def gap_info(sym,date):
    dd=dt.date.fromisoformat(date)
    return sorted((dd-d0).days for d0 in pmap.get(sym[-6:],[]) if 31<=(dd-d0).days<=365)
def grp(g):
    return 'le90' if g<=90 else ('91_180' if g<=180 else 'gt180')
GROUPS=('le90','91_180','gt180')
pool_evs=sorted([ev for v in by_j.values() for ev in v],key=lambda x:(x['date'],x['sym']))
assert len(pool_evs)==26 and len(tr_ms)==22
for ev in pool_evs:
    gaps=gap_info(ev['sym'],ev['date'])
    ev['gaps']=gaps; ev['gap_near']=gaps[0] if gaps else None
    ev['gap_far']=gaps[-1] if gaps else None; ev['nqual']=len(gaps)
    ev['grp_near']=grp(ev['gap_near']) if gaps else 'unknown'
    ev['grp_far']=grp(ev['gap_far']) if gaps else 'unknown'
tr_keys=set((x['date'],x['sym']) for x in tr_ms)
print(f"GAP_DEF farthest_qualifying_bid_signal_date_to_increase_signal_date(=entry) groups=le90/91_180/gt180 pool_n=26 pool_unknown_gap={sum(1 for ev in pool_evs if ev['gap_far'] is None)} note=announce_date_gap_unverified_not_loaded nearest=5821_reproduction",flush=True)
for ev in pool_evs:
    print(f"POOL_GAP date={ev['date']} sym={ev['sym']} gap_nearest={ev['gap_near']} gap_farthest={ev['gap_far']} nqual_bids={ev['nqual']} all_gaps={','.join(map(str,ev['gaps']))} group_nearest={ev['grp_near']} group_farthest={ev['grp_far']} switched={ev['grp_near']!=ev['grp_far']} traded_median_seed={(ev['date'],ev['sym']) in tr_keys} r={ev['r']:+.4f} f={ev['f']:.4f} ex={days[ev['ex']]}",flush=True)
for conv in ('near','far'):
    for g in GROUPS+('unknown',):
        pe=[ev for ev in pool_evs if ev[f'grp_{conv}']==g]
        te=[ev for ev in pe if (ev['date'],ev['sym']) in tr_keys]
        gaps=[ev[f'gap_{conv}'] for ev in pe if ev[f'gap_{conv}'] is not None]
        print(f"FUNNEL_GRP conv={conv} group={g} pool_n={len(pe)} pool_entry_days={len(set(ev['date'] for ev in pe))} trades_median_seed={len(te)} not_traded_pool={len(pe)-len(te)} gap_min={min(gaps) if gaps else '未核实'} gap_med={float(np.median(gaps)) if gaps else '未核实'} gap_max={max(gaps) if gaps else '未核实'} pool_syms={','.join(ev['date']+':'+ev['sym'] for ev in pe)}",flush=True)
    assert sum(len([ev for ev in pool_evs if ev[f'grp_{conv}']==g]) for g in GROUPS)==26
# transition matrix + switchers
for scope,evs in (('pool',pool_evs),('trades',[ev for ev in pool_evs if (ev['date'],ev['sym']) in tr_keys])):
    for a in GROUPS:
        row={b:sum(1 for ev in evs if ev['grp_near']==a and ev['grp_far']==b) for b in GROUPS}
        print(f"TRANSITION scope={scope} from_nearest={a} to_farthest={row} total={sum(row.values())}",flush=True)
switch_pool=[ev for ev in pool_evs if ev['grp_near']!=ev['grp_far']]
switch_tr=[ev for ev in switch_pool if (ev['date'],ev['sym']) in tr_keys]
print(f"SWITCH pool_n={len(switch_pool)} trades_median_seed_n={len(switch_tr)} pool_multi_bid_nqual_gt1={sum(1 for ev in pool_evs if ev['nqual']>1)} trades_nqual_gt1={sum(1 for ev in pool_evs if ev['nqual']>1 and (ev['date'],ev['sym']) in tr_keys)} pool_nqual_dist={ {k:sum(1 for ev in pool_evs if ev['nqual']==k) for k in sorted(set(ev['nqual'] for ev in pool_evs))} }",flush=True)
assert len(switch_tr)==8, len(switch_tr)
# market EW proxy (5793/5811/5821 caliber)
mkt_ret=np.zeros(T); mkt_n=np.zeros(T,int)
for t in range(1,T):
    msk=main&traded[t]&traded[t-1]&~bad[t]
    mkt_n[t]=int(msk.sum()); mkt_ret[t]=float(np.mean(R[t,msk])) if msk.any() else 0.0
ew_win={(x['date'],x['sym']):float(np.prod(1+mkt_ret[x['en']:x['ex']+1])) for x in tr_ms}
print(f"EW_PROXY_ALL trades={len(tr_ms)} prod_ew_win={float(np.prod(list(ew_win.values()))):.4f} note=5793_caliber_mainboard_EW_proxy_not_index_unverified_EW_no_cost_f_frac",flush=True)
gap_of={(ev['date'],ev['sym']):ev for ev in pool_evs}
# switcher detail with fac per cost (median seed)
fac_by_cost={}
for cost in (0.0025,0.005,0.01):
    _,trc=basket(by_j,ms,cost,100.0,0.02)
    assert [(x['date'],x['sym']) for x in trc]==[(x['date'],x['sym']) for x in tr_ms]
    fac_by_cost[cost]={(x['date'],x['sym']):x for x in trc}
for ev in switch_tr:
    k=(ev['date'],ev['sym'])
    print(f"SWITCH_TRADE date={ev['date']} sym={ev['sym']} ex={days[ev['ex']]} gap_nearest={ev['gap_near']} gap_farthest={ev['gap_far']} nqual={ev['nqual']} all_gaps={','.join(map(str,ev['gaps']))} from={ev['grp_near']} to={ev['grp_far']} r={ev['r']:+.4f} f={ev['f']:.4f} frac={fac_by_cost[0.01][k]['frac']:.4f} fac_0.25pct={fac_by_cost[0.0025][k]['fac']:.4f} fac_0.5pct={fac_by_cost[0.005][k]['fac']:.4f} fac_1pct={fac_by_cost[0.01][k]['fac']:.4f} logfac_1pct={math.log(fac_by_cost[0.01][k]['fac']):+.4f} ew_win_fac={ew_win[k]:.4f} excess_r_minus_ew={ev['r']-(ew_win[k]-1):+.4f}",flush=True)
# subproduct of switchers alone / non-switchers per cost (composition accounting)
for cost in (0.0025,0.005,0.01):
    sw=[fac_by_cost[cost][(ev['date'],ev['sym'])]['fac'] for ev in switch_tr]
    nsw=[x['fac'] for x in fac_by_cost[cost].values() if gap_of[(x['date'],x['sym'])]['grp_near']==gap_of[(x['date'],x['sym'])]['grp_far']]
    print(f"SWITCH_SUBPROD cost={cost:.4f} switch8_subprod={float(np.prod(sw)):.4f} switch8_n_pos={sum(1 for v in sw if v>1)} switch8_n_neg={sum(1 for v in sw if v<1)} nonswitch14_subprod={float(np.prod(nsw)):.4f} prod_check={float(np.prod(sw)*np.prod(nsw)):.4f}",flush=True)


# ---- 5846: extreme-low (pos60==0) increase-plan full sample vs far gt180 ----
# pos60 recomputed with the verbatim formula of pos60_lowcold(cf_pos=True) branch (base=Cf).
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sliding_window_view(Cf[:,j0:j0+512],60,axis=0)
    mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(Cf[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
def pre20_of(en,i): return float(Cf[en-1,i]/Cf[en-21,i]-1)
# anchors: 5841 top2 pos60/pre20 + 5836 far-gt180 subproducts
TOP2=[('2022-04-22','sh600039',-0.1509,1.1278),('2023-08-28','sz000534',-0.1700,1.0928)]
for date,sym,pre20_anchor,fac_anchor in TOP2:
    en,i=day_idx[date],code_idx[sym[-6:]]
    assert syms[i]==sym and pos60[en-1,i]==0.0,(date,sym,pos60[en-1,i])
    assert abs(pre20_of(en,i)-pre20_anchor)<5e-5,(date,sym,pre20_of(en,i))
    assert abs(fac_by_cost[0.01][(date,sym)]['fac']-fac_anchor)<5e-5
    print(f"ANCHOR_TOP2 date={date} sym={sym} pos60={pos60[en-1,i]:.4f} pre20={pre20_of(en,i):+.4f} fac_1pct={fac_by_cost[0.01][(date,sym)]['fac']:.4f} assert_vs_5841_5836=OK",flush=True)
gt180_tr=[fac_by_cost[0.01][(ev['date'],ev['sym'])] for ev in pool_evs
          if ev['grp_far']=='gt180' and (ev['date'],ev['sym']) in tr_keys]
gt180_keys=set((x['date'],x['sym']) for x in gt180_tr)
assert len(gt180_tr)==12
GT180_ANCHOR={0.0025:1.2111,0.005:1.1771,0.01:1.1118}
for cost in (0.0025,0.005,0.01):
    sub=float(np.prod([fac_by_cost[cost][k]['fac'] for k in
                       [(x['date'],x['sym']) for x in gt180_tr]]))
    assert abs(sub-GT180_ANCHOR[cost])<5e-5,(cost,sub)
    print(f"ANCHOR_GT180 cost={cost:.4f} n=12 subprod={sub:.4f} assert_vs_5836=OK",flush=True)

# extreme-low full sample funnel (main caliber fixed above, no threshold scan)
keep_all=[]; last={}
for _,row in trig.iterrows():
    dd=dt.date.fromisoformat(row.signal_date)
    if row.code not in last or (dd-last[row.code]).days>180:
        keep_all.append((row.code,row.signal_date)); last[row.code]=dd
sig_all=np.zeros((T,N),bool); n_in_panel=0
for code,sd in keep_all:
    if sd in day_idx and code in code_idx:
        sig_all[day_idx[sd],code_idx[code]]=True; n_in_panel+=1
sig_all[:s]=False; sig_all[e+1:]=False
tt,ii=np.where(sig_all)
stage_t61=[(t,i) for t,i in zip(tt,ii) if t>=61 and np.isfinite(pos60[t-1,i])]
stage_pos0=[(t,i) for t,i in stage_t61 if pos60[t-1,i]==0.0]
stage_ext=[(t,i) for t,i in stage_pos0 if Cf[t-1,i]/Cf[t-21,i]-1<=0]
sig_ext=np.zeros((T,N),bool)
for t,i in stage_ext: sig_ext[t,i]=True
print(f"EXT_FUNNEL inc_plan_raw={len(trig)} dedup_gt180d={len(keep_all)} in_panel={n_in_panel} "
      f"signal_window={int(sig_all.sum())} signal_days={int((sig_all.sum(1)>0).sum())} "
      f"t_ge61_pos60_finite={len(stage_t61)} pos60_eq0={len(stage_pos0)} pos60_eq0_and_pre20_le0={len(stage_ext)} "
      f"ext_signal_days={int((sig_ext.sum(1)>0).sum())}",flush=True)
by_ext0,sk_ext=build(sig_ext)
by_ext=filt(by_ext0,lambda ev: keep_mcap(ev) and keep_amt(ev))
print(f"EXT_FUNNEL buyable={pool_n(by_ext0)} days={len(by_ext0)} skips={sk_ext} "
      f"joint_mcap_amt_pool={pool_n(by_ext)} entry_days={len(by_ext)}",flush=True)
ext_pool=sorted([ev for v in by_ext.values() for ev in v],key=lambda x:(x['date'],x['sym']))
for ev in ext_pool:
    assert pos60[ev['en']-1,ev['i']]==0.0 and pre20_of(ev['en'],ev['i'])<=0
    gaps=gap_info(ev['sym'],ev['date'])
    ev['gap_far']=gaps[-1] if gaps else None; ev['nqual']=len(gaps)
    ev['ew']=float(np.prod(1+mkt_ret[ev['en']:ev['ex']+1]))
pool632_keys=set((ev['date'],ev['sym']) for ev in pool_evs)
gt180_pool_keys=set((ev['date'],ev['sym']) for ev in pool_evs if ev['grp_far']=='gt180')
ext_keys=set((ev['date'],ev['sym']) for ev in ext_pool)
print(f"OVERLAP ext_joint_pool={len(ext_pool)} in_632_joint_pool={len(ext_keys&pool632_keys)} "
      f"in_gt180_pool15={len(ext_keys&gt180_pool_keys)} in_gt180_traded12={len(ext_keys&gt180_keys)} "
      f"top2_in_ext_pool={sum(1 for d_,s_,_,_ in TOP2 if (d_,s_) in ext_keys)}/2 "
      f"ext_with_qual_bid={sum(1 for ev in ext_pool if ev['nqual']>0)} ext_no_qual_bid={sum(1 for ev in ext_pool if ev['nqual']==0)} "
      f"ext_gapfar_gt180={sum(1 for ev in ext_pool if ev['gap_far'] is not None and ev['gap_far']>180)}",flush=True)
print(f"OVERLAP_KEYS in_632={sorted(ext_keys&pool632_keys)} in_gt180_traded={sorted(ext_keys&gt180_keys)}",flush=True)

def dist(label,evs,facs_by_cost,ews):
    # evs: dicts with r/date/yr; facs_by_cost[cost]=array aligned; ews aligned or None
    r=np.array([x['r'] for x in evs],float); n=len(evs)
    weeks=len(set(dt.date.fromisoformat(x['date']).isocalendar()[:2] for x in evs))
    print(f"DIST {label} n={n} entry_days={len(set(x['date'] for x in evs))} weeks={weeks} "
          f"first={min(x['date'] for x in evs)} last={max(x['date'] for x in evs)} "
          f"r_mean={r.mean():+.4f} r_med={np.median(r):+.4f} r_p10={np.percentile(r,10):+.4f} r_p90={np.percentile(r,90):+.4f} "
          f"r_min={r.min():+.4f} r_max={r.max():+.4f} win_r_pos={int((r>0).sum())}/{n} win_share={(r>0).mean():.4f}",flush=True)
    for cost in (0.0025,0.005,0.01):
        fac=np.array(facs_by_cost[cost],float); lg=np.log(fac)
        print(f"DIST_FAC {label} cost={cost:.4f} n={n} prod={float(np.prod(fac)):.4f} geo_per_trade={float(np.exp(lg.mean())):.4f} "
              f"mean_log={lg.mean():+.4f} fac_mean={fac.mean():.4f} fac_med={np.median(fac):.4f} "
              f"fac_p10={np.percentile(fac,10):.4f} fac_p90={np.percentile(fac,90):.4f} "
              f"n_pos={int((fac>1).sum())} n_neg={int((fac<1).sum())}",flush=True)
    if ews is not None:
        ew=np.array(ews,float); exc=r-(ew-1)
        print(f"DIST_EW {label} ew_win_prod={float(np.prod(ew)):.4f} ew_med={np.median(ew):.4f} "
              f"excess_med={np.median(exc):+.4f} excess_mean={exc.mean():+.4f} n_excess_pos={int((exc>0).sum())}/{n} "
              f"note=EW_local_mainboard_proxy_not_index_unverified_no_cost_f_frac",flush=True)
    for lo,hi,lab in ((2021,2023,'seg21-23'),(2024,2026,'seg24-26')):
        idx=[k for k,x in enumerate(evs) if lo<=x['yr']<=hi]
        if idx:
            fac=np.array(facs_by_cost[0.01],float)[idx]
            print(f"DIST_SEG {label} {lab} n={len(idx)} prod_1pct={float(np.prod(fac)):.4f} r_med={np.median(r[idx]):+.4f}",flush=True)
        else:
            print(f"DIST_SEG {label} {lab} n=0",flush=True)
    for y in range(2021,2027):
        idx=[k for k,x in enumerate(evs) if x['yr']==y]
        if idx:
            fac=np.array(facs_by_cost[0.01],float)[idx]
            print(f"DIST_YEAR {label} year={y} n={len(idx)} prod_1pct={float(np.prod(fac)):.4f} r_med={np.median(r[idx]):+.4f} win={int((r[idx]>0).sum())}/{len(idx)}",flush=True)
        else:
            print(f"DIST_YEAR {label} year={y} n=0",flush=True)

# event-level fac (frac=1) for ext pool; basket fac (with frac) for gt180 traded
ext_facs={c:[1+x['f']*(x['r']-c) for x in ext_pool] for c in (0.0025,0.005,0.01)}
dist('EXT_POOL_eventlevel_frac1',ext_pool,ext_facs,[x['ew'] for x in ext_pool])
gt_facs={c:[fac_by_cost[c][(x['date'],x['sym'])]['fac'] for x in gt180_tr] for c in (0.0025,0.005,0.01)}
dist('GT180_TRADED12_basketfac',gt180_tr,gt_facs,[ew_win[(x['date'],x['sym'])] for x in gt180_tr])
# 632 pool / traded pos60==0 subset (same threshold, cross-tab only)
for lab,evs0,facsrc in (('POOL632_POS0',pool_evs,None),('GT180_TRADED_POS0',
                        [ev for ev in pool_evs if (ev['date'],ev['sym']) in gt180_keys],fac_by_cost)):
    evs=[ev for ev in evs0 if pos60[ev['en']-1,ev['i']]==0.0]
    print(f"CROSSTAB {lab} n={len(evs)}/{len(evs0)} keys={[(x['date'],x['sym'],round(float(pos60[x['en']-1,x['i']]),4)) for x in evs]}",flush=True)
    if evs:
        if facsrc is None:
            fc={c:[1+x['f']*(x['r']-c) for x in evs] for c in (0.0025,0.005,0.01)}
            ew=[float(np.prod(1+mkt_ret[x['en']:x['ex']+1])) for x in evs]
        else:
            fc={c:[facsrc[c][(x['date'],x['sym'])]['fac'] for x in evs] for c in (0.0025,0.005,0.01)}
            ew=[ew_win[(x['date'],x['sym'])] for x in evs]
        dist(lab,evs,fc,ew)
for lab,evs0,facsrc in (('POOL632_NONPOS0',pool_evs,None),('GT180_TRADED_NONPOS0',
                        [ev for ev in pool_evs if (ev['date'],ev['sym']) in gt180_keys],fac_by_cost)):
    evs=[ev for ev in evs0 if pos60[ev['en']-1,ev['i']]>0.0]
    print(f"CROSSTAB {lab} n={len(evs)}/{len(evs0)} pos60_med={float(np.median([pos60[x['en']-1,x['i']] for x in evs])):.4f}",flush=True)
    if facsrc is None:
        fc={c:[1+x['f']*(x['r']-c) for x in evs] for c in (0.0025,0.005,0.01)}
        ew=[float(np.prod(1+mkt_ret[x['en']:x['ex']+1])) for x in evs]
    else:
        fc={c:[facsrc[c][(x['date'],x['sym'])]['fac'] for x in evs] for c in (0.0025,0.005,0.01)}
        ew=[ew_win[(x['date'],x['sym'])] for x in evs]
    dist(lab,evs,fc,ew)
# ext basket terminals (30 seeds, joint caliber) + median-seed detail
ext_terms={}
for cost in (0.0025,0.005,0.01):
    med=stats('EXT_POS0','JOINT_close_A100_r2',by_ext,cost,100.0,0.02,yearly=True)
    ext_terms[cost]=[basket(by_ext,sd,cost,100.0,0.02)[0] for sd in range(30)]
    v=np.array(ext_terms[cost])
    print(f"EXT_TERM cost={cost:.4f} med30={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"min={v.min():.4f} max={v.max():.4f} assert_med={abs(np.median(v)-med)<1e-12}",flush=True)
ms_ext=int(np.argsort(ext_terms[0.01])[15])
cap_ext,tr_ext=basket(by_ext,ms_ext,0.01,100.0,0.02)
print(f"EXT_SCHED median_seed_1pct={ms_ext} trades={len(tr_ext)} entry_days={len(set(x['en'] for x in tr_ext))} "
      f"term_1pct={cap_ext:.4f} daily_mtm_dd_1pct={daily_dd(tr_ext,0.01,None):.4f} "
      f"top2_traded={sum(1 for d_,s_,_,_ in TOP2 if (d_,s_) in set((x['date'],x['sym']) for x in tr_ext))}/2 "
      f"in_gt180_traded={sum(1 for x in tr_ext if (x['date'],x['sym']) in gt180_keys)}",flush=True)
for x in tr_ext:
    ev=[e for e in ext_pool if e['date']==x['date'] and e['sym']==x['sym']][0]
    print(f"EXT_TRADE date={x['date']} sym={x['sym']} ex={days[x['ex']]} pos60={pos60[x['en']-1,x['i']]:.4f} "
          f"pre20={pre20_of(x['en'],x['i']):+.4f} gap_far={ev['gap_far']} nqual={ev['nqual']} "
          f"in632pool={(x['date'],x['sym']) in pool632_keys} in_gt180traded={(x['date'],x['sym']) in gt180_keys} "
          f"r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac_1pct={x['fac']:.4f} ew_win_fac={ev['ew']:.4f} excess={x['r']-(ev['ew']-1):+.4f}",flush=True)
dist('EXT_BASKET_MEDSEED',tr_ext,
     {c:[x['fac'] for x in [basket(by_ext,ms_ext,c,100.0,0.02)[1][k] for k in range(len(tr_ext))]] for c in (0.0025,0.005,0.01)},
     [float(np.prod(1+mkt_ret[x['en']:x['ex']+1])) for x in tr_ext])
# comparison: ext pool excluding gt180-traded keys vs gt180 (Welch t on log fac@1%, descriptive)
ext_ex=[x for x in ext_pool if (x['date'],x['sym']) not in gt180_keys]
ext_ex_facs={c:[1+x['f']*(x['r']-c) for x in ext_ex] for c in (0.0025,0.005,0.01)}
dist('EXT_POOL_EX_GT180TRADED',ext_ex,ext_ex_facs,[x['ew'] for x in ext_ex])
a=np.log(np.array(ext_ex_facs[0.01],float)); b=np.log(np.array(gt_facs[0.01],float))
welch=float((a.mean()-b.mean())/math.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)))
print(f"COMPARE_LOGFAC1 ext_ex_gt180_n={len(a)} mean_log={a.mean():+.4f} gt180_n={len(b)} mean_log={b.mean():+.4f} "
      f"diff_ext_minus_gt180={a.mean()-b.mean():+.4f} welch_t_descriptive={welch:.2f} "
      f"note=overlap_removed_but_expost_clustered_no_inference",flush=True)

# ---- 5851: day-dedup + cluster-collapse (definitions FIXED here before results, no scan) ----
# D1 day-dedup: ext_pool grouped by entry date; day unit r=mean(r_i), fac_cost=mean_i(1+f_i*(r_i-cost))
#   (equal capital split across same-day events, frac=1 event level). 161 events -> 113 day units.
# D2 cluster-collapse: sort unique entry days; chain-merge entry days whose trading-day index gap
#   <=5 (one holding week: hold=5, so entries within 5 trading days share/adjacent the same market
#   episode path; same-stock repeats already >180d deduped upstream, so time-chain is the binding
#   dependence). Cluster unit r=mean(r_i), fac_cost=mean_i fac_i (equal weight per event in cluster).
#   No alternative gap scanned, no filter proposed. Cluster prod = episode accounting, NOT tradable
#   (later entries in a cluster are not known at cluster start).
# D3 day-equal basket (tradable form of D1): same non-overlapping sequential compounding as 5846
#   basket, but on a taken day invest equal split across that day's events:
#   intended_i=A*cap*f_i/k, frac_i=min(1,0.02*100*AMT[en,i]/intended_i), fac_day=mean_i(1+f_i*frac_i*(r_i-cost)),
#   exit=max ex_i. Deterministic (no seed). Cluster basket not tradable -> only episode prod reported.
# Control gt180 traded12 put through identical D1/D2 (its 12 trades are on distinct days).
from collections import OrderedDict
def collapse_units(evs, facs_by_cost, ews, mode):
    # returns unit dicts + facs + ews + membership sizes; mode='day'|'cluster'
    evs=sorted(evs,key=lambda x:(x['en'],x['sym']))
    fac_of={c:{id(x):facs_by_cost[c][k] for k,x in enumerate(evs)} for c in facs_by_cost}
    ew_of={id(x):ews[k] for k,x in enumerate(evs)} if ews is not None else {}
    if mode=='day':
        groups=[]
        for x in evs:
            if groups and groups[-1][0]['en']==x['en']: groups[-1].append(x)
            else: groups.append([x])
    else:
        groups=[]; last_en=None
        for x in evs:
            if groups and x['en']-last_en<=5: groups[-1].append(x)
            else: groups.append([x])
            last_en=x['en']
    units=[]; ufacs={c:[] for c in facs_by_cost}; uews=[]; sizes=[]
    for g in groups:
        units.append(dict(en=g[0]['en'],ex=max(x['ex'] for x in g),date=g[0]['date'],
                          yr=g[0]['yr'],r=float(np.mean([x['r'] for x in g])),
                          sym=f"{g[0]['date']}..{g[-1]['date']}_n{len(g)}",n=len(g),
                          keys=[(x['date'],x['sym']) for x in g]))
        for c in facs_by_cost: ufacs[c].append(float(np.mean([fac_of[c][id(x)] for x in g])))
        if ews is not None: uews.append(float(np.mean([ew_of[id(x)] for x in g])))
        sizes.append(len(g))
    return units,ufacs,(uews if ews is not None else None),sizes

for mode,lab in (('day','EXT_DAYDEDUP'),('cluster','EXT_CLUSTER')):
    u,uf,uew,sz=collapse_units(ext_pool,ext_facs,[x['ew'] for x in ext_pool],mode)
    print(f"COLLAPSE {lab} events={len(ext_pool)} units={len(u)} size_max={max(sz)} size_mean={np.mean(sz):.2f} "
          f"size_dist={ {k:sz.count(k) for k in sorted(set(sz))} } units_with_gt180traded={sum(1 for x in u if set(x['keys'])&gt180_keys)}",flush=True)
    dist(lab,u,uf,uew)
    if mode=='cluster':
        for x,fc in sorted(zip(u,uf[0.01]),key=lambda z:-z[0]['n'])[:8]:
            print(f"CLUSTER_BIG start={x['date']} span={x['sym']} n={x['n']} r_mean={x['r']:+.4f} fac_1pct={fc:.4f}",flush=True)
    # ex-overlap Welch vs gt180 same-mode units
    gu,guf,_,gsz=collapse_units(gt180_tr,gt_facs,[ew_win[(x['date'],x['sym'])] for x in gt180_tr],mode)
    print(f"COLLAPSE GT180_{mode.upper()} events={len(gt180_tr)} units={len(gu)} size_max={max(gsz)}",flush=True)
    dist(f'GT180_{mode.upper()}',gu,guf,[float(np.mean([ew_win[k] for k in x['keys']])) for x in gu])
    ue=[x for x in u if not (set(x['keys'])&gt180_keys)]
    uef=[uf[0.01][k] for k,x in enumerate(u) if not (set(x['keys'])&gt180_keys)]
    a=np.log(np.array(uef,float)); b=np.log(np.array(guf[0.01],float))
    wt=float((a.mean()-b.mean())/math.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))) if len(a)>1 and len(b)>1 else float('nan')
    print(f"COMPARE_{mode.upper()} ext_exoverlap_units={len(a)} mean_log1pct={a.mean():+.4f} gt180_units={len(b)} mean_log1pct={b.mean():+.4f} "
          f"diff={a.mean()-b.mean():+.4f} welch_t_descriptive={wt:.2f} note=descriptive_clustered_no_inference",flush=True)

def basket_day(by,cost,A_wan=100.0,r_cap=0.02):
    taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        lst=by[t]; k=len(lst); comps=[]
        for tr in lst:
            intended=A_wan*1e4*cap*tr['f']/k
            frac=min(1.0,r_cap*100.0*AMT[tr['en'],tr['i']]/intended) if intended>0 else 0.0
            comps.append(dict(tr,frac=frac,w=1.0/k,fac_i=1+tr['f']*frac*(tr['r']-cost)))
        fac=float(np.mean([c['fac_i'] for c in comps]))
        taken.append(dict(en=t,ex=max(c['ex'] for c in comps),date=days[t],yr=int(yrs[t]),
                          r=float(np.mean([c['r'] for c in comps])),fac=fac,comps=comps,n=k))
        free=taken[-1]['ex']; cap*=fac
    return cap,taken
def daily_dd_multi(taken):
    eq=np.ones(e-s+1); cap=1.0; ti=0
    taken=sorted(taken,key=lambda x:x['en'])
    for t in range(s,e+1):
        while ti<len(taken) and taken[ti]['ex']<t: cap*=taken[ti]['fac']; ti+=1
        cur=cap
        if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
            tr=taken[ti]
            if t==tr['ex']: cur=cap*tr['fac']
            else:
                g=np.mean([c['f']*c['frac']*(Cf[t,c['i']]/O[c['en'],c['i']]-1) for c in tr['comps']])
                cur=cap*(1+g)
        eq[t-s]=cur
    return float(np.min(eq/np.maximum.accumulate(eq)-1))
for cost in (0.0025,0.005,0.01):
    capd,trd=basket_day(by_ext,cost)
    wk={}
    for x in trd:
        y,w,_=dt.date.fromisoformat(x['date']).isocalendar(); wk[(y,w)]=wk.get((y,w),0.0)+math.log(x['fac'])
    xv=np.array(list(wk.values())); wt=float(xv.mean()/(xv.std(ddof=1)/math.sqrt(len(xv)))) if len(xv)>2 else float('nan')
    seg=lambda lo,hi: float(np.prod([x['fac'] for x in trd if lo<=x['yr']<=hi])) if any(lo<=x['yr']<=hi for x in trd) else float('nan')
    print(f"DAYBASKET cost={cost:.4f} term={capd:.4f} taken_days={len(trd)} events_taken={sum(x['n'] for x in trd)} "
          f"dd_mtm={daily_dd_multi(trd):.4f} weeks={len(xv)} weekly_t={wt:.2f} seg21-23={seg(2021,2023):.4f} seg24-26={seg(2024,2026):.4f} "
          f"r_mean={np.mean([x['r'] for x in trd]):+.4f} r_med={np.median([x['r'] for x in trd]):+.4f} win={sum(1 for x in trd if x['r']>0)}/{len(trd)}",flush=True)
    print(f"DAYBASKET_YEARLY cost={cost:.4f} "+' '.join(f"{y}:{seg(y,y):.4f}" for y in range(2021,2027)),flush=True)
    if cost==0.01:
        ew=[float(np.mean([float(np.prod(1+mkt_ret[c['en']:c['ex']+1])) for c in x['comps']])) for x in trd]
        print(f"DAYBASKET_EW ew_prod={float(np.prod(ew)):.4f} ew_med={np.median(ew):.4f} excess_med={np.median([x['r']-(v-1) for x,v in zip(trd,ew)]):+.4f} "
              f"n_excess_pos={sum(1 for x,v in zip(trd,ew) if x['r']>v-1)}/{len(trd)} note=EW_local_proxy_unverified",flush=True)
print("NOTE5851 day_dedup_and_cluster_gap_le5_fixed_no_scan_no_filter; cluster_prod_episode_accounting_not_tradable; "
      "daybasket_deterministic_single_path_no_seed_p10p90; gt180_same_collapse; rolling_OOS_not_run",flush=True)

print("NOTE report_only_no_filter_no_threshold_scan_single_main_caliber_pos60eq0; EW=local_proxy_not_index_unverified; "
      "gt180_subprod_is_group_accounting_not_standalone_basket; "
      "ext_basket_term_compounds_more_trades_than_gt180_not_same_n; 632_cumulative_trials_not_recomputed")

# ---- 5856: cluster-collapsed (58 units) same-caliber random control ----
# FIXED BEFORE RESULTS, single caliber, no pool/seed/rep scan:
# Real: 5851 ext_pool 161 events collapsed by D2 (entry-day chain gap<=5 trading days) into
#   58 cluster units; unit fac_cost = mean_i(1+f_i*(r_i-cost)) (frac=1 event level, equal
#   weight per event in cluster); stat = prod over 58 units and mean log = log(prod)/58
#   (monotone transform, same percentile/n_ge; both reported).
# Random (1000 reps, seed=58560001, same draws for all 3 costs): for EACH of the 161 real
#   event positions, on its OWN entry day, draw a random stock from that day's joint_elig
#   qualified pool (5836 pool_mask definition: main board, 0<open<=100, non-ST, prev close>=3,
#   non-sealed-limit-up open, finite close; AND mcap>elig q20 that day AND amt20(prev day)
#   >=50m) intersect exit-valid (hold5 defer exit exists, same buyable rule as build();
#   real events all pass it). Pool INCLUDES the candidate events themselves (they pass all
#   pool criteria). Within the same entry day draws are WITHOUT replacement (distinct stocks,
#   as real same-day events are distinct); across different entry days draws are independent
#   (same stock may repeat across days/clusters). Random fac_i = 1+f_rand*(r_rand-cost),
#   f_rand=lot fraction at CAP=10000 (same as real), r_rand=defer-exit close/open-1 (hold5,
#   same defer), frac=1 (no capacity truncation, matching 5851 cluster accounting).
#   Random events are folded into the SAME 58 clusters (same membership counts/dates/sizes)
#   with the same equal-weight mean, then prod/mean-log over 58 units.
# Percentile = 100*(reps-n_ge)/reps, n_ge=#{rand>=real}; p_raw=n_ge/reps;
#   p_adj=(n_ge+1)/(reps+1); MC SE (pp)=100*sqrt(p_adj*(1-p_adj)/reps) (5836 caliber).
# Bonferroni cap: cumulative trials=632 (5836 caliber, not recomputed here; 5851 also not
#   recomputed), p_bonf=min(1,632*p_adj). 3 costs share one draw set (not independent).
# Only percentile reported; no filter, no pass claim.
cu,cuf,_,csz=collapse_units(ext_pool,ext_facs,[x['ew'] for x in ext_pool],'cluster')
assert len(ext_pool)==161 and len(cu)==58 and max(csz)==28
REAL_PROD={0.0025:2.4933,0.005:2.1854,0.01:1.6774}
for cost in (0.0025,0.005,0.01):
    rp=float(np.prod(cuf[cost])); ml=float(np.mean(np.log(cuf[cost])))
    assert abs(rp-REAL_PROD[cost])<5e-5,(cost,rp)
    print(f"ANCHOR5856_CLUSTER cost={cost:.4f} units=58 events=161 prod={rp:.4f} mean_log={ml:+.4f} assert_vs_5851=OK",flush=True)
assert abs(float(np.mean(np.log(cuf[0.01])))-0.0089)<5e-5
DAYBASKET_ANCHOR={0.0025:1.3899,0.005:1.1733,0.01:0.8369}
for cost in (0.0025,0.005,0.01):
    capd,_=basket_day(by_ext,cost)
    assert abs(capd-DAYBASKET_ANCHOR[cost])<5e-5,(cost,capd)
    print(f"ANCHOR5856_DAYBASKET cost={cost:.4f} term={capd:.4f} assert_vs_5851=OK",flush=True)

def pool_mask5856(t):
    o=O[t]
    broad=(main & np.isfinite(o) & (o>0) & (o<=100.0) & ~isST[t] & (Cf[t-1]>=3)
           & (o<1.095*Cf[t-1]) & np.isfinite(C[t]))
    joint=broad & np.isfinite(MCAP[t]) & (MCAP[t]>thr_q20(t)) & (100.0*amt20[t-1]>=5e7)
    ex_all,ok=defer(np.full(N,t+4,dtype=np.int32))
    return joint & ok
REPS=1000; SEED5856=58560001
rng5856=np.random.default_rng(SEED5856)
ev_sorted=sorted(ext_pool,key=lambda x:(x['en'],x['sym']))
# cluster id per sorted event, same D2 chain rule (assert sizes match collapse_units)
cid=[]; last_en=None; cur=-1
for x in ev_sorted:
    if last_en is None or x['en']-last_en>5: cur+=1
    cid.append(cur); last_en=x['en']
cid=np.array(cid); assert cur+1==58 and [int((cid==k).sum()) for k in range(58)]==csz
picks=np.empty((REPS,len(ev_sorted)),dtype=int); pool_sizes=[]; cand_in_pool=0
by_day={}
for pos,x in enumerate(ev_sorted): by_day.setdefault(x['en'],[]).append(pos)
for en in sorted(by_day):
    poss=by_day[en]; pool=np.where(pool_mask5856(en))[0]
    pool_sizes.append(len(pool)); assert len(pool)>=len(poss)
    cand_in_pool+=sum(1 for p in poss if ev_sorted[p]['i'] in set(pool.tolist()))
    keys=rng5856.random((REPS,len(pool)))
    sel=np.argpartition(keys,len(poss)-1,axis=1)[:,:len(poss)] if len(poss)>1 else np.argmin(keys,axis=1,keepdims=True)
    picks[:,poss]=pool[sel]
assert cand_in_pool==161,cand_in_pool
pool_sizes=np.array(pool_sizes,float)
print(f"RAND5856_DEF reps={REPS} seed={SEED5856} pool=joint_elig_5836def_and_exit_valid includes_candidates={cand_in_pool}/161 "
      f"entry_days={len(by_day)} pool_size_med={np.median(pool_sizes):.0f} min={pool_sizes.min():.0f} max={pool_sizes.max():.0f} "
      f"within_day_without_replacement=1 across_days_independent_repeat_allowed=1 same_draws_3costs=1 frac=1",flush=True)
same_pos=np.array([ev_sorted[p]['i'] for p in range(len(ev_sorted))])
print(f"RAND5856_DRAW distinct_stocks_per_rep_mean={np.mean([len(set(picks[r].tolist())) for r in range(REPS)]):.1f} "
      f"self_pick_per_rep_mean={float((picks==same_pos[None,:]).sum(1).mean()):.3f}",flush=True)
# random fac per position per cost
rand_unit={c:np.empty((REPS,58)) for c in (0.0025,0.005,0.01)}
for c in rand_unit: rand_unit[c][:]=0.0
counts=np.bincount(cid,minlength=58).astype(float)
for pos,x in enumerate(ev_sorted):
    en=x['en']; ii=picks[:,pos]; o=O[en,ii]
    sh=np.floor(CAP/(o*100))*100; f=sh*o/CAP
    ex=np.minimum(_next[min(en+4,T-1),ii],min(en+64,T-1))
    gross=C[ex,ii]/o-1
    assert np.isfinite(gross).all() and (f>0).all()
    for cost in rand_unit:
        rand_unit[cost][:,cid[pos]]+=(1+f*(gross-cost))/counts[cid[pos]]
for cost in (0.0025,0.005,0.01):
    rp=float(np.prod(cuf[cost])); rml=math.log(rp)/58
    rprod=np.prod(rand_unit[cost],axis=1); rmlog=np.log(rprod)/58
    n_ge=int((rprod>=rp).sum()); pctile=100*(REPS-n_ge)/REPS
    p_raw=n_ge/REPS; p_adj=(n_ge+1)/(REPS+1)
    se_pp=100*math.sqrt(p_adj*(1-p_adj)/REPS)
    p_bonf=min(1.0,632*p_adj)
    print(f"RAND5856 cost={cost:.4f} real_prod={rp:.4f} real_mean_log={rml:+.4f} "
          f"rand_prod_med={np.median(rprod):.4f} p10={np.percentile(rprod,10):.4f} p90={np.percentile(rprod,90):.4f} p99={np.percentile(rprod,99):.4f} "
          f"rand_meanlog_med={np.median(rmlog):+.4f} p10={np.percentile(rmlog,10):+.4f} p90={np.percentile(rmlog,90):+.4f} p99={np.percentile(rmlog,99):+.4f} "
          f"percentile={pctile:.2f} n_ge={n_ge}/{REPS} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.2f} "
          f"bonf_trials=632 p_bonf_capped={p_bonf:.4f}",flush=True)
print("NOTE5856 percentile_only_no_filter_no_pass; cluster_prod_episode_accounting_not_tradable; "
      "random_same_entry_days_same_cluster_sizes_joint_elig_pool_incl_candidates; "
      "bonf_cumulative_trials_632_not_recomputed_5836_caliber; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5856')

# ---- 5861: extreme-low-restricted random pool + timing/selection decomposition ----
# FIXED BEFORE RESULTS, single caliber, no pool/seed/rep/threshold scan:
# Question: 5856 percentile (~96) mixes (a) entry-day timing/cluster structure,
#   (b) being at extreme low, (c) increase-plan event/specific-stock selection.
# Extreme pool (per entry day t) = 5856 pool (joint_elig 5836def AND exit-valid,
#   pool_mask5856(t) verbatim) INTERSECT extreme-low at t: pos60[t-1]==0 (Cf-based,
#   5846 verbatim array) AND pre20=Cf[t-1]/Cf[t-21]-1<=0 -- exactly the real events'
#   own definition, so candidates are in-pool by construction (asserted 161/161,
#   which also guarantees pool size >= same-day event count for without-replacement).
# Draws: 1000 reps, NEW seed=58610001 fixed here before results. Why new seed: pool
#   membership/sizes differ from 5856, so 5856 keys cannot pair draws across pools;
#   reusing the numeric seed would not create pairing, only false comparability.
#   Task-numbered seed, run once, never re-rolled. Same draws for 3 costs.
#   Within-day without replacement, across days independent (5856 rules verbatim);
#   fac/fold/stat identical (frac=1, same 58 clusters, prod & mean log).
# Decomposition (mean-log per cluster unit, MEAN over reps so components add exactly):
#   real = G + (X-G) + (real-X), where G=mean general-pool (5856) random mean-log
#   [timing/cluster/general-eligible level incl. cost], X=mean extreme-pool random
#   mean-log, X-G=extreme-low increment on same days, real-X=event/selection residual
#   within extreme-low. Shares=component/real (descriptive; unstable if real near 0).
#   Also P(extreme rep > general rep) by index pairing (independent seeds => valid
#   independent pairing, descriptive only).
# Percentile/p_adj/MC SE/Bonferroni(632, not recomputed) same formulas as 5856.
# Only percentile + decomposition reported; no filter, no pass claim.
# assert 5856 key numbers reproduced in THIS run before any 5861 number
EXP5856={0.0025:(96.10,39,1.3764),0.005:(96.10,39,1.2044),0.01:(96.20,38,0.9213)}
gen_mlog={}
for cost in (0.0025,0.005,0.01):
    rp=float(np.prod(cuf[cost])); assert abs(rp-REAL_PROD[cost])<5e-5
    gp=np.prod(rand_unit[cost],axis=1); gen_mlog[cost]=np.log(gp)/58
    n_ge=int((gp>=rp).sum()); pct=100*(REPS-n_ge)/REPS
    e_pct,e_nge,e_med=EXP5856[cost]
    assert abs(pct-e_pct)<1e-9 and n_ge==e_nge and abs(float(np.median(gp))-e_med)<5e-5,(cost,pct,n_ge,np.median(gp))
    print(f"ASSERT5861_REPRO5856 cost={cost:.4f} prod={rp:.4f} percentile={pct:.2f} n_ge={n_ge} rand_med={np.median(gp):.4f} OK",flush=True)
SEED5861=58610001; rng5861=np.random.default_rng(SEED5861)
def pool_mask5861(t):
    base=pool_mask5856(t)
    pre20=Cf[t-1]/Cf[t-21]-1
    ext=np.isfinite(pos60[t-1])&(pos60[t-1]==0.0)&np.isfinite(pre20)&(pre20<=0)
    return base&ext
picks_x=np.empty((REPS,len(ev_sorted)),dtype=int); pool_sizes_x=[]; cand_in_x=0; forced_days=0
for en in sorted(by_day):
    poss=by_day[en]; pool=np.where(pool_mask5861(en))[0]
    pool_sizes_x.append(len(pool)); assert len(pool)>=len(poss),(en,len(pool),len(poss))
    if len(pool)==len(poss): forced_days+=1
    cand_in_x+=sum(1 for p in poss if ev_sorted[p]['i'] in set(pool.tolist()))
    keys=rng5861.random((REPS,len(pool)))
    sel=np.argpartition(keys,len(poss)-1,axis=1)[:,:len(poss)] if len(poss)>1 else np.argmin(keys,axis=1,keepdims=True)
    picks_x[:,poss]=pool[sel]
assert cand_in_x==161,cand_in_x
pool_sizes_x=np.array(pool_sizes_x,float)
print(f"RAND5861_DEF reps={REPS} seed={SEED5861} pool=joint_elig_and_exit_valid_AND_pos60eq0_AND_pre20le0 "
      f"includes_candidates={cand_in_x}/161 entry_days={len(by_day)} pool_size_med={np.median(pool_sizes_x):.0f} "
      f"min={pool_sizes_x.min():.0f} max={pool_sizes_x.max():.0f} forced_pool_eq_events_days={forced_days} "
      f"within_day_without_replacement=1 across_days_independent_repeat_allowed=1 same_draws_3costs=1 frac=1",flush=True)
print(f"RAND5861_DRAW distinct_stocks_per_rep_mean={np.mean([len(set(picks_x[r].tolist())) for r in range(REPS)]):.1f} "
      f"self_pick_per_rep_mean={float((picks_x==same_pos[None,:]).sum(1).mean()):.3f}",flush=True)
rand_unit_x={c:np.zeros((REPS,58)) for c in (0.0025,0.005,0.01)}
for pos,x in enumerate(ev_sorted):
    en=x['en']; ii=picks_x[:,pos]; o=O[en,ii]
    sh=np.floor(CAP/(o*100))*100; f=sh*o/CAP
    ex=np.minimum(_next[min(en+4,T-1),ii],min(en+64,T-1))
    gross=C[ex,ii]/o-1
    assert np.isfinite(gross).all() and (f>0).all()
    for cost in rand_unit_x:
        rand_unit_x[cost][:,cid[pos]]+=(1+f*(gross-cost))/counts[cid[pos]]
for cost in (0.0025,0.005,0.01):
    rp=float(np.prod(cuf[cost])); rml=math.log(rp)/58
    xprod=np.prod(rand_unit_x[cost],axis=1); xmlog=np.log(xprod)/58
    n_ge=int((xprod>=rp).sum()); pctile=100*(REPS-n_ge)/REPS
    p_raw=n_ge/REPS; p_adj=(n_ge+1)/(REPS+1)
    se_pp=100*math.sqrt(p_adj*(1-p_adj)/REPS); p_bonf=min(1.0,632*p_adj)
    print(f"RAND5861_EXT cost={cost:.4f} real_prod={rp:.4f} real_mean_log={rml:+.4f} "
          f"rand_prod_med={np.median(xprod):.4f} p10={np.percentile(xprod,10):.4f} p90={np.percentile(xprod,90):.4f} p99={np.percentile(xprod,99):.4f} "
          f"rand_meanlog_med={np.median(xmlog):+.4f} p10={np.percentile(xmlog,10):+.4f} p90={np.percentile(xmlog,90):+.4f} p99={np.percentile(xmlog,99):+.4f} "
          f"percentile={pctile:.2f} n_ge={n_ge}/{REPS} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.2f} "
          f"bonf_trials=632 p_bonf_capped={p_bonf:.4f}",flush=True)
    G=float(gen_mlog[cost].mean()); X=float(xmlog.mean())
    timing=G; ext_inc=X-G; resid=rml-X
    assert abs(timing+ext_inc+resid-rml)<1e-12
    p_x_gt_g=float((xmlog>gen_mlog[cost]).mean())
    print(f"DECOMP5861 cost={cost:.4f} real_mean_log={rml:+.4f} timing_general_mean={timing:+.4f} "
          f"extreme_increment={ext_inc:+.4f} event_selection_residual={resid:+.4f} sum_check={timing+ext_inc+resid:+.4f} "
          f"share_timing_pct={100*timing/rml:+.1f} share_extreme_pct={100*ext_inc/rml:+.1f} share_residual_pct={100*resid/rml:+.1f} "
          f"gen_meanlog_med={np.median(gen_mlog[cost]):+.4f} ext_meanlog_med={np.median(xmlog):+.4f} "
          f"prob_ext_rep_gt_gen_rep={p_x_gt_g:.4f} note=mean_over_reps_additive_descriptive_shares_unstable_if_real_near0",flush=True)
print("NOTE5861 percentile_and_decomposition_only_no_filter_no_pass; extreme_pool_same_def_as_real_events_incl_candidates; "
      "new_seed_58610001_fixed_no_reroll_pool_change_breaks_5856_pairing; bonf_632_not_recomputed; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5861')


# ---- 5866: extreme-pool percentile seed sensitivity (5861 caliber, new seed set) ----
# FIXED BEFORE RESULTS, no re-roll / no cherry-picking:
# Question: is 5861's extreme-pool percentile 98.20 (seed 58610001, 1000 reps) and its
#   decomposition stable under a different seed set, i.e. how much is pure MC noise?
# Seed set PRE-WRITTEN here: 20 groups, seeds 58660001..58660020 consecutive, 1000 reps
#   each, extreme pool only rerun. ALL 20 groups reported (per-group lines + across-group
#   distribution + pooled 20000 = plain concatenation of the pre-written groups, not a
#   selected subset). No group dropped, no seed replaced, whatever the outcome.
# Everything else identical to 5861: same extreme pool per entry day (pool_mask5861
#   verbatim, precomputed once -- pool membership does not depend on seed), same draw
#   mechanics (rng=default_rng(seed); per entry day in sorted order keys=rng.random(
#   (1000,len(pool))), within-day without replacement via argpartition/argmin exactly as
#   5861, across days independent), same fac/fold/stat (frac=1, same 58 clusters,
#   prod & mean log), same draws for 3 costs within a group.
# Decomposition per group: timing G held FIXED at 5861/5856 general-pool mean (only the
#   extreme pool is re-seeded, per task), extreme_increment = X_seed - G,
#   residual = real - X_seed, X_seed = mean over reps of extreme random mean-log.
#   Hence timing is constant by construction and increment/residual move in exact
#   opposition; shares descriptive as in 5861.
# Percentile/p_adj/MC SE/Bonferroni(632 cumulative trials, not recomputed, cap as 5861)
#   same formulas. Seed groups are MC replicates of one statistic, not new strategy
#   trials; Bonferroni cap reported anyway per task. Only percentile/decomposition
#   stability reported; no filter, no pass claim.
EXP5861={0.0025:(98.20,18,1.4368,(0.0057,0.0007,0.0094)),
         0.005:(98.20,18,1.2594,(0.0034,0.0007,0.0094)),
         0.01:(98.20,18,0.9663,(-0.0012,0.0007,0.0094))}
timing5866={}; real_mlog5866={}
for cost in (0.0025,0.005,0.01):
    rp=float(np.prod(cuf[cost])); rml=math.log(rp)/58
    xp=np.prod(rand_unit_x[cost],axis=1); xml=np.log(xp)/58
    n_ge=int((xp>=rp).sum()); pct=100*(REPS-n_ge)/REPS
    G=float(gen_mlog[cost].mean()); X=float(xml.mean())
    comp=(G,X-G,rml-X)
    e_pct,e_nge,e_med,e_comp=EXP5861[cost]
    assert abs(pct-e_pct)<1e-9 and n_ge==e_nge and abs(float(np.median(xp))-e_med)<5e-5,(cost,pct,n_ge,np.median(xp))
    assert tuple(round(v,4) for v in comp)==e_comp,(cost,comp,e_comp)
    timing5866[cost]=G; real_mlog5866[cost]=rml
    print(f"ASSERT5866_REPRO5861 cost={cost:.4f} prod={rp:.4f} percentile={pct:.2f} n_ge={n_ge} "
          f"rand_med={np.median(xp):.4f} timing={comp[0]:+.4f} extreme_increment={comp[1]:+.4f} "
          f"residual={comp[2]:+.4f} OK",flush=True)
SEEDS5866=list(range(58660001,58660021)); assert len(SEEDS5866)==20 and REPS==1000
pools5866={en:np.where(pool_mask5861(en))[0] for en in sorted(by_day)}
assert [len(pools5866[en]) for en in sorted(by_day)]==[int(v) for v in pool_sizes_x]
assert cand_in_x==161 and float(np.median(pool_sizes_x))==251
print(f"RAND5866_DEF groups=20 seeds=58660001..58660020 reps_per_group={REPS} pooled_reps={20*REPS} "
      f"pool=same_as_5861_extreme includes_candidates=161/161 entry_days={len(by_day)} "
      f"pool_size_med={np.median(pool_sizes_x):.0f} min={pool_sizes_x.min():.0f} max={pool_sizes_x.max():.0f} "
      f"timing_G_fixed_from_5861=1 all_groups_reported_no_reroll_no_pick=1",flush=True)
res5866={c:[] for c in (0.0025,0.005,0.01)}          # per-group dicts
pool_xprod={c:[] for c in (0.0025,0.005,0.01)}      # pooled rep prods
for seed in SEEDS5866:
    rng=np.random.default_rng(seed)
    picks=np.empty((REPS,len(ev_sorted)),dtype=int)
    for en in sorted(by_day):
        poss=by_day[en]; pool=pools5866[en]
        assert len(pool)>=len(poss)
        keys=rng.random((REPS,len(pool)))
        sel=np.argpartition(keys,len(poss)-1,axis=1)[:,:len(poss)] if len(poss)>1 else np.argmin(keys,axis=1,keepdims=True)
        picks[:,poss]=pool[sel]
    print(f"RAND5866_DRAW seed={seed} distinct_stocks_per_rep_mean={np.mean([len(set(picks[r].tolist())) for r in range(REPS)]):.1f} "
          f"self_pick_per_rep_mean={float((picks==same_pos[None,:]).sum(1).mean()):.3f}",flush=True)
    unit={c:np.zeros((REPS,58)) for c in (0.0025,0.005,0.01)}
    for pos,x in enumerate(ev_sorted):
        en=x['en']; ii=picks[:,pos]; o=O[en,ii]
        sh=np.floor(CAP/(o*100))*100; f=sh*o/CAP
        ex=np.minimum(_next[min(en+4,T-1),ii],min(en+64,T-1))
        gross=C[ex,ii]/o-1
        assert np.isfinite(gross).all() and (f>0).all()
        for cost in unit:
            unit[cost][:,cid[pos]]+=(1+f*(gross-cost))/counts[cid[pos]]
    for cost in (0.0025,0.005,0.01):
        rp=float(np.prod(cuf[cost])); rml=real_mlog5866[cost]; G=timing5866[cost]
        xp=np.prod(unit[cost],axis=1); xml=np.log(xp)/58
        n_ge=int((xp>=rp).sum()); pct=100*(REPS-n_ge)/REPS
        p_adj=(n_ge+1)/(REPS+1); se_pp=100*math.sqrt(p_adj*(1-p_adj)/REPS)
        p_bonf=min(1.0,632*p_adj); X=float(xml.mean())
        inc=X-G; resid=rml-X
        assert abs(G+inc+resid-rml)<1e-12
        p_x_gt_g=float((xml>gen_mlog[cost]).mean())
        res5866[cost].append(dict(seed=seed,pct=pct,n_ge=n_ge,med=float(np.median(xp)),
            p10=float(np.percentile(xp,10)),p90=float(np.percentile(xp,90)),p99=float(np.percentile(xp,99)),
            mlog_med=float(np.median(xml)),X=X,inc=inc,resid=resid,p_x_gt_g=p_x_gt_g))
        pool_xprod[cost].append(xp)
        print(f"RAND5866 seed={seed} cost={cost:.4f} percentile={pct:.2f} n_ge={n_ge}/{REPS} "
              f"rand_prod_med={np.median(xp):.4f} p10={np.percentile(xp,10):.4f} p90={np.percentile(xp,90):.4f} p99={np.percentile(xp,99):.4f} "
              f"rand_meanlog_med={np.median(xml):+.4f} rand_meanlog_mean={X:+.4f} "
              f"timing_fixed={G:+.4f} extreme_increment={inc:+.4f} residual={resid:+.4f} "
              f"share_timing_pct={100*G/rml:+.1f} share_extreme_pct={100*inc/rml:+.1f} share_residual_pct={100*resid/rml:+.1f} "
              f"prob_ext_rep_gt_gen_rep={p_x_gt_g:.4f} mc_se_pp={se_pp:.2f} bonf_trials=632 p_bonf_capped={p_bonf:.4f}",flush=True)
def _dist5866(vals):
    v=np.array(vals,float)
    return (f"mean={v.mean():.4f} sd={v.std(ddof=1):.4f} min={v.min():.4f} p10={np.percentile(v,10):.4f} "
            f"med={np.median(v):.4f} p90={np.percentile(v,90):.4f} max={v.max():.4f}")
for cost in (0.0025,0.005,0.01):
    rr=res5866[cost]; assert len(rr)==20
    rp=float(np.prod(cuf[cost])); rml=real_mlog5866[cost]; G=timing5866[cost]
    print(f"SUM5866_PCT cost={cost:.4f} groups=20 percentile_dist {_dist5866([r['pct'] for r in rr])} "
          f"n_ge_mean={np.mean([r['n_ge'] for r in rr]):.2f} n_ge_sd={np.std([r['n_ge'] for r in rr],ddof=1):.2f} "
          f"n_ge_min={min(r['n_ge'] for r in rr)} n_ge_max={max(r['n_ge'] for r in rr)} "
          f"groups_pct_gt_5861_98.20={sum(1 for r in rr if r['pct']>98.20)} "
          f"eq={sum(1 for r in rr if r['pct']==98.20)} lt={sum(1 for r in rr if r['pct']<98.20)}",flush=True)
    print(f"SUM5866_MED cost={cost:.4f} rand_prod_med_dist {_dist5866([r['med'] for r in rr])} "
          f"rand_meanlog_med_dist {_dist5866([r['mlog_med'] for r in rr])}",flush=True)
    print(f"SUM5866_DECOMP cost={cost:.4f} real_mean_log={rml:+.4f} timing_fixed={G:+.4f} "
          f"X_extreme_mean_dist {_dist5866([r['X'] for r in rr])} "
          f"extreme_increment_dist {_dist5866([r['inc'] for r in rr])} "
          f"residual_dist {_dist5866([r['resid'] for r in rr])} "
          f"prob_ext_gt_gen_dist {_dist5866([r['p_x_gt_g'] for r in rr])}",flush=True)
    xp=np.concatenate(pool_xprod[cost]); xml=np.log(xp)/58; ntot=len(xp)
    n_ge=int((xp>=rp).sum()); pct=100*(ntot-n_ge)/ntot
    p_adj=(n_ge+1)/(ntot+1); se_pp=100*math.sqrt(p_adj*(1-p_adj)/ntot)
    p_bonf=min(1.0,632*p_adj); X=float(xml.mean()); inc=X-G; resid=rml-X
    # pure-MC reference: sd of one 1000-rep percentile if true exceedance prob = pooled p
    p_pool=n_ge/ntot; mc_sd_pp=100*math.sqrt(p_pool*(1-p_pool)/REPS)
    print(f"POOLED5866 cost={cost:.4f} reps={ntot} percentile={pct:.2f} n_ge={n_ge}/{ntot} "
          f"rand_prod_med={np.median(xp):.4f} p10={np.percentile(xp,10):.4f} p90={np.percentile(xp,90):.4f} p99={np.percentile(xp,99):.4f} "
          f"rand_meanlog_med={np.median(xml):+.4f} rand_meanlog_mean={X:+.4f} "
          f"timing_fixed={G:+.4f} extreme_increment={inc:+.4f} residual={resid:+.4f} "
          f"p_adj={p_adj:.5f} mc_se_pp={se_pp:.2f} bonf_trials=632 p_bonf_capped={p_bonf:.4f} "
          f"diff_pct_vs_5861={pct-98.20:+.2f}pp single_group_mc_sd_ref_pp={mc_sd_pp:.2f}",flush=True)
print("NOTE5866 seed_sensitivity_only_no_filter_no_pass; 20_prewritten_seeds_all_reported_no_reroll; "
      "timing_G_fixed_5861_only_extreme_pool_reseeded; pooled_is_concatenation_not_selection; "
      "bonf_632_not_recomputed; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5866 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5866')


# ---- 5871: general-pool percentile seed sensitivity, paired vs 5866 extreme pool ----
# FIXED BEFORE RESULTS, no re-roll / no cherry-picking:
# Question: 5866 reran ONLY the extreme pool under 20 pre-written seeds
#   58660001..58660020 (1000 reps each), holding timing G fixed at the 5861/5856
#   general-pool single-seed (58560001) mean. This item reruns the GENERAL
#   qualified pool (5856 pool_mask5856 verbatim: joint_elig 5836def AND exit-valid,
#   includes candidates 161/161) under the SAME 20 seed labels, 1000 reps each,
#   all groups reported, to get (a) the general-pool percentile distribution
#   across seed groups and (b) the paired extreme-minus-general percentile
#   difference per seed label (extreme side = res5866/pool_xprod from the 5866
#   segment above, same seed label, same cost).
# Pairing honesty: same numeric seed but pool sizes differ (general med 1786 vs
#   extreme med 251), so rng key matrices differ in shape and draws are NOT the
#   same stocks / not common random numbers; pairing is by seed label only, as
#   pre-specified. Percentile diff = pct_extreme(seed) - pct_general(seed) in pp.
# Everything else identical: same entry days/cluster fold (58 units), within-day
#   without replacement via argpartition/argmin, across days independent, same
#   fac (frac=1, CAP lot fraction), same draws for 3 costs within a group.
# Also reported descriptively: general random prod median / mean-log (timing G)
#   per group and pooled, paired increment X_extreme(seed)-G_general(seed) using
#   5866 X per seed, and P(extreme rep > general rep) by seed+rep index pairing.
# Percentile/p_adj/MC SE/Bonferroni(632 cumulative trials, not recomputed, cap)
#   same formulas as 5856/5861/5866. Seed groups are MC replicates of one
#   statistic, not new strategy trials; Bonferroni cap reported anyway.
# Only percentiles / paired diff reported; no filter, no pass claim.
# Asserts BEFORE any 5871 number: 5866 pooled extreme percentile
#   98.53/98.54/98.53 (n_ge 293/292/295) and 5861/5856 general percentile
#   96.10/96.10/96.20 (n_ge 39/39/38, rand med 1.3764/1.2044/0.9213).
EXP5866_POOL={0.0025:(98.53,293,1.4378),0.005:(98.54,292,1.2591),0.01:(98.53,295,0.9645)}
EXP5861_GEN={0.0025:(96.10,39,1.3764),0.005:(96.10,39,1.2044),0.01:(96.20,38,0.9213)}
for cost in (0.0025,0.005,0.01):
    rp=float(np.prod(cuf[cost]))
    xp=np.concatenate(pool_xprod[cost]); n_ge_x=int((xp>=rp).sum())
    pct_x=100*(len(xp)-n_ge_x)/len(xp)
    e_pct,e_nge,e_med=EXP5866_POOL[cost]
    assert abs(round(pct_x,2)-e_pct)<1e-9 and n_ge_x==e_nge and abs(float(np.median(xp))-e_med)<5e-5,(cost,pct_x,n_ge_x,np.median(xp))
    gp=np.prod(rand_unit[cost],axis=1); n_ge_g=int((gp>=rp).sum())
    pct_g=100*(REPS-n_ge_g)/REPS
    g_pct,g_nge,g_med=EXP5861_GEN[cost]
    assert abs(pct_g-g_pct)<1e-9 and n_ge_g==g_nge and abs(float(np.median(gp))-g_med)<5e-5,(cost,pct_g,n_ge_g,np.median(gp))
    print(f"ASSERT5871_REPRO cost={cost:.4f} prod={rp:.4f} extreme_pooled5866_pct={pct_x:.2f} n_ge={n_ge_x}/{len(xp)} "
          f"extreme_pooled_med={np.median(xp):.4f} general5861_pct={pct_g:.2f} n_ge={n_ge_g}/{REPS} "
          f"general5861_med={np.median(gp):.4f} OK",flush=True)
assert SEEDS5866==list(range(58660001,58660021)) and REPS==1000
pools5871={en:np.where(pool_mask5856(en))[0] for en in sorted(by_day)}
assert [len(pools5871[en]) for en in sorted(by_day)]==[int(v) for v in pool_sizes]
assert cand_in_pool==161 and float(np.median(pool_sizes))==1786
print(f"RAND5871_DEF groups=20 seeds=58660001..58660020 reps_per_group={REPS} pooled_reps={20*REPS} "
      f"pool=same_as_5856_general_joint_elig_and_exit_valid includes_candidates=161/161 entry_days={len(by_day)} "
      f"pool_size_med={np.median(pool_sizes):.0f} min={pool_sizes.min():.0f} max={pool_sizes.max():.0f} "
      f"paired_vs_5866_extreme_same_seed_label=1 common_random_numbers=0_pool_sizes_differ "
      f"all_groups_reported_no_reroll_no_pick=1",flush=True)
res5871={c:[] for c in (0.0025,0.005,0.01)}
pool_gprod={c:[] for c in (0.0025,0.005,0.01)}
for gi,seed in enumerate(SEEDS5866):
    rng=np.random.default_rng(seed)
    picks_g=np.empty((REPS,len(ev_sorted)),dtype=int)
    for en in sorted(by_day):
        poss=by_day[en]; pool=pools5871[en]
        assert len(pool)>=len(poss)
        keys=rng.random((REPS,len(pool)))
        sel=np.argpartition(keys,len(poss)-1,axis=1)[:,:len(poss)] if len(poss)>1 else np.argmin(keys,axis=1,keepdims=True)
        picks_g[:,poss]=pool[sel]
    print(f"RAND5871_DRAW seed={seed} distinct_stocks_per_rep_mean={np.mean([len(set(picks_g[r].tolist())) for r in range(REPS)]):.1f} "
          f"self_pick_per_rep_mean={float((picks_g==same_pos[None,:]).sum(1).mean()):.3f}",flush=True)
    unit_g={c:np.zeros((REPS,58)) for c in (0.0025,0.005,0.01)}
    for pos,x in enumerate(ev_sorted):
        en=x['en']; ii=picks_g[:,pos]; o=O[en,ii]
        sh=np.floor(CAP/(o*100))*100; f=sh*o/CAP
        ex=np.minimum(_next[min(en+4,T-1),ii],min(en+64,T-1))
        gross=C[ex,ii]/o-1
        assert np.isfinite(gross).all() and (f>0).all()
        for cost in unit_g:
            unit_g[cost][:,cid[pos]]+=(1+f*(gross-cost))/counts[cid[pos]]
    for cost in (0.0025,0.005,0.01):
        rp=float(np.prod(cuf[cost])); rml=real_mlog5866[cost]
        gp=np.prod(unit_g[cost],axis=1); gml=np.log(gp)/58
        n_ge=int((gp>=rp).sum()); pct=100*(REPS-n_ge)/REPS
        p_adj=(n_ge+1)/(REPS+1); se_pp=100*math.sqrt(p_adj*(1-p_adj)/REPS)
        p_bonf=min(1.0,632*p_adj); G=float(gml.mean())
        ext=res5866[cost][gi]; assert ext['seed']==seed
        diff_pp=ext['pct']-pct
        inc_paired=ext['X']-G
        p_x_gt_g_paired=float((pool_xprod[cost][gi]>gp).mean())
        res5871[cost].append(dict(seed=seed,pct=pct,n_ge=n_ge,med=float(np.median(gp)),
            p10=float(np.percentile(gp,10)),p90=float(np.percentile(gp,90)),p99=float(np.percentile(gp,99)),
            mlog_med=float(np.median(gml)),G=G,ext_pct=ext['pct'],diff_pp=diff_pp,
            inc_paired=inc_paired,p_x_gt_g_paired=p_x_gt_g_paired,p_bonf=p_bonf))
        pool_gprod[cost].append(gp)
        print(f"RAND5871 seed={seed} cost={cost:.4f} general_percentile={pct:.2f} n_ge={n_ge}/{REPS} "
              f"rand_prod_med={np.median(gp):.4f} p10={np.percentile(gp,10):.4f} p90={np.percentile(gp,90):.4f} p99={np.percentile(gp,99):.4f} "
              f"rand_meanlog_med={np.median(gml):+.4f} timing_G_mean={G:+.4f} "
              f"extreme5866_percentile={ext['pct']:.2f} paired_diff_ext_minus_gen_pp={diff_pp:+.2f} "
              f"paired_increment_XminusG={inc_paired:+.4f} prob_ext_rep_gt_gen_rep_paired={p_x_gt_g_paired:.4f} "
              f"mc_se_pp={se_pp:.2f} bonf_trials=632 p_bonf_capped={p_bonf:.4f}",flush=True)
def _dist5871(vals):
    v=np.array(vals,float)
    return (f"mean={v.mean():.4f} sd={v.std(ddof=1):.4f} min={v.min():.4f} p10={np.percentile(v,10):.4f} "
            f"med={np.median(v):.4f} p90={np.percentile(v,90):.4f} max={v.max():.4f}")
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    rp=float(np.prod(cuf[cost])); rml=real_mlog5866[cost]
    base_pct=EXP5861_GEN[cost][0]
    print(f"SUM5871_PCT cost={cost:.4f} groups=20 general_percentile_dist {_dist5871([r['pct'] for r in rr])} "
          f"n_ge_mean={np.mean([r['n_ge'] for r in rr]):.2f} n_ge_sd={np.std([r['n_ge'] for r in rr],ddof=1):.2f} "
          f"n_ge_min={min(r['n_ge'] for r in rr)} n_ge_max={max(r['n_ge'] for r in rr)} "
          f"groups_pct_gt_5861_{base_pct:.2f}={sum(1 for r in rr if r['pct']>base_pct)} "
          f"eq={sum(1 for r in rr if r['pct']==base_pct)} lt={sum(1 for r in rr if r['pct']<base_pct)} "
          f"bonf_capped_groups={sum(1 for r in rr if r['p_bonf']>=1.0)}/20",flush=True)
    print(f"SUM5871_MED cost={cost:.4f} rand_prod_med_dist {_dist5871([r['med'] for r in rr])} "
          f"rand_meanlog_med_dist {_dist5871([r['mlog_med'] for r in rr])} "
          f"timing_G_mean_dist {_dist5871([r['G'] for r in rr])}",flush=True)
    ext_pct=np.array([r['ext_pct'] for r in rr]); gen_pct=np.array([r['pct'] for r in rr])
    corr=float(np.corrcoef(ext_pct,gen_pct)[0,1])
    print(f"SUM5871_PAIRED cost={cost:.4f} paired_diff_ext_minus_gen_pp_dist {_dist5871([r['diff_pp'] for r in rr])} "
          f"diff_pos_groups={sum(1 for r in rr if r['diff_pp']>0)}/20 diff_eq0={sum(1 for r in rr if r['diff_pp']==0)} "
          f"diff_neg={sum(1 for r in rr if r['diff_pp']<0)} corr_ext_gen_pct_across_seeds={corr:+.4f} "
          f"paired_increment_dist {_dist5871([r['inc_paired'] for r in rr])} "
          f"prob_ext_gt_gen_paired_dist {_dist5871([r['p_x_gt_g_paired'] for r in rr])}",flush=True)
    gp=np.concatenate(pool_gprod[cost]); gml=np.log(gp)/58; ntot=len(gp)
    n_ge=int((gp>=rp).sum()); pct=100*(ntot-n_ge)/ntot
    p_adj=(n_ge+1)/(ntot+1); se_pp=100*math.sqrt(p_adj*(1-p_adj)/ntot)
    p_bonf=min(1.0,632*p_adj); G=float(gml.mean())
    xp=np.concatenate(pool_xprod[cost]); xml=np.log(xp)/58
    n_ge_x=int((xp>=rp).sum()); pct_x=100*(ntot-n_ge_x)/ntot; X=float(xml.mean())
    p_pool=n_ge/ntot; mc_sd_pp=100*math.sqrt(p_pool*(1-p_pool)/REPS)
    print(f"POOLED5871 cost={cost:.4f} reps={ntot} general_percentile={pct:.2f} n_ge={n_ge}/{ntot} "
          f"rand_prod_med={np.median(gp):.4f} p10={np.percentile(gp,10):.4f} p90={np.percentile(gp,90):.4f} p99={np.percentile(gp,99):.4f} "
          f"rand_meanlog_med={np.median(gml):+.4f} timing_G_mean={G:+.4f} "
          f"extreme5866_pooled_percentile={pct_x:.2f} pooled_diff_ext_minus_gen_pp={pct_x-pct:+.2f} "
          f"pooled_increment_XminusG={X-G:+.4f} residual_real_minus_X={rml-X:+.4f} "
          f"p_adj={p_adj:.5f} mc_se_pp={se_pp:.2f} bonf_trials=632 p_bonf_capped={p_bonf:.4f} "
          f"diff_pct_vs_5861_general={pct-base_pct:+.2f}pp single_group_mc_sd_ref_pp={mc_sd_pp:.2f}",flush=True)
print("NOTE5871 general_pool_seed_sensitivity_paired_vs_5866_extreme_only_no_filter_no_pass; "
      "same_20_prewritten_seed_labels_all_reported_no_reroll; pairing_by_seed_label_not_common_random_numbers; "
      "pooled_is_concatenation_not_selection; bonf_632_not_recomputed; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5871 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5871')


# ---- 5876: per-group composition of 5871 paired diff + X-G increment ----
# No new draws / seeds / pools: pure decomposition of res5866 (extreme, X) and
# res5871 (general, G per group) already computed above, same 20 seed labels,
# pairing by seed label only (not common random numbers, pools differ in size).
# Asserts first reproduce 5871 key numbers; then per-group diff composition,
# variance decomposition Var(diff)=Var(ext)+Var(gen)-2Cov(ext,gen) (ddof=1),
# X-G per-group composition vs diff (Pearson/Spearman/rank agreement),
# and whether timing G / residual are constant across groups.
# Percentiles only, no filter, no pass claim; Bonferroni 632 cap reported as-is.
def _ranks5876(v):
    v=np.asarray(v,float); order=np.argsort(v,kind='stable'); r=np.empty(len(v),float)
    i=0
    while i<len(v):
        j=i
        while j+1<len(v) and v[order[j+1]]==v[order[i]]: j+=1
        r[order[i:j+1]]=(i+j)/2+1; i=j+1
    return r
def _corr5876(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float)
    return float(np.corrcoef(a,b)[0,1])
def _spear5876(a,b):
    return _corr5876(_ranks5876(a),_ranks5876(b))
def _tau5876(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); c=d=0
    for i in range(len(a)):
        for j in range(i+1,len(a)):
            s=np.sign(a[i]-a[j])*np.sign(b[i]-b[j])
            if s>0: c+=1
            elif s<0: d+=1
    return (c-d)/(c+d) if c+d else float('nan')
EXP5876={0.0025:dict(gen_mean=95.355,gen_pool=95.36,gen_nge=929,ext_pool=98.53,diff_mean=3.180,
                     xg_pool=0.0006,g_pool=0.0057,resid_pool=0.0094),
         0.005:dict(gen_mean=95.355,gen_pool=95.36,gen_nge=929,ext_pool=98.54,diff_mean=3.185,
                    xg_pool=0.0006,g_pool=0.0034,resid_pool=0.0094),
         0.01:dict(gen_mean=95.385,gen_pool=95.39,gen_nge=923,ext_pool=98.53,diff_mean=3.140,
                   xg_pool=0.0007,g_pool=-0.0012,resid_pool=0.0095)}
diff_by_cost={}; xg_by_cost={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; rx=res5866[cost]; assert len(rr)==20 and len(rx)==20
    assert [r['seed'] for r in rr]==[r['seed'] for r in rx]==SEEDS5866
    rp=float(np.prod(cuf[cost])); rml=real_mlog5866[cost]
    gen=np.array([r['pct'] for r in rr]); ext=np.array([r['ext_pct'] for r in rr])
    diff=np.array([r['diff_pp'] for r in rr]); xg=np.array([r['inc_paired'] for r in rr])
    X=np.array([r['X'] for r in rx]); G=np.array([r['G'] for r in rr])
    resid=np.array([r['resid'] for r in rx])  # real_mlog - X per group
    assert np.allclose(diff,ext-gen) and np.allclose(xg,X-G) and np.allclose(resid,rml-X)
    gp=np.concatenate(pool_gprod[cost]); xp=np.concatenate(pool_xprod[cost]); ntot=len(gp)
    gen_pool=100*(ntot-int((gp>=rp).sum()))/ntot; ext_pool=100*(ntot-int((xp>=rp).sum()))/ntot
    G_pool=float((np.log(gp)/58).mean()); X_pool=float((np.log(xp)/58).mean())
    e=EXP5876[cost]
    assert abs(gen.mean()-e['gen_mean'])<1e-9 and abs(round(gen_pool,2)-e['gen_pool'])<1e-9
    assert int((gp>=rp).sum())==e['gen_nge'] and abs(round(ext_pool,2)-e['ext_pool'])<1e-9
    assert abs(diff.mean()-e['diff_mean'])<1e-9 and int((diff>0).sum())==20
    assert abs(round(X_pool-G_pool,4)-e['xg_pool'])<1e-9 and abs(round(xg.mean(),4)-e['xg_pool'])<1e-9
    assert abs(round(G_pool,4)-e['g_pool'])<1e-9 and abs(round(rml-X_pool,4)-e['resid_pool'])<1e-9
    print(f"ASSERT5876_REPRO5871 cost={cost:.4f} gen_mean={gen.mean():.4f} gen_pooled={gen_pool:.2f} "
          f"n_ge={int((gp>=rp).sum())}/{ntot} ext_pooled={ext_pool:.2f} diff_mean={diff.mean():+.4f}pp "
          f"diff_pos=20/20 xg_mean={xg.mean():+.4f} xg_pooled={X_pool-G_pool:+.4f} "
          f"G_pooled={G_pool:+.4f} resid_pooled={rml-X_pool:+.4f} OK",flush=True)
    diff_by_cost[cost]=diff; xg_by_cost[cost]=xg
    # per-group table; rank 1 = largest
    drank={int(i):int(r) for i,r in enumerate(np.argsort(np.argsort(-diff))+1)}
    xrank={int(i):int(r) for i,r in enumerate(np.argsort(np.argsort(-xg))+1)}
    for i,r in enumerate(rr):
        print(f"GROUP5876 cost={cost:.4f} seed={r['seed']} ext_pct={ext[i]:.2f} gen_pct={gen[i]:.2f} "
              f"diff_pp={diff[i]:+.2f} diff_rank_desc={drank[i]}/20 diff_share_of_sum_pct={100*diff[i]/diff.sum():.2f} "
              f"diff_dev_from_mean_pp={diff[i]-diff.mean():+.2f} X={X[i]:+.4f} G_group={G[i]:+.4f} "
              f"XminusG={xg[i]:+.4f} xg_rank_desc={xrank[i]}/20 G_fixed5861={timing5866[cost]:+.4f} "
              f"resid_group={resid[i]:+.4f} p_ext_gt_gen_paired={r['p_x_gt_g_paired']:.4f}",flush=True)
    srt=np.argsort(-diff)
    print(f"SORT5876 cost={cost:.4f} diff_desc=" +
          ",".join(f"{rr[i]['seed']}:{diff[i]:+.2f}" for i in srt) +
          f" max_seed={rr[srt[0]]['seed']} max={diff.max():+.2f} min_seed={rr[srt[-1]]['seed']} min={diff.min():+.2f} "
          f"top1_share_pct={100*diff[srt[:1]].sum()/diff.sum():.2f} top3_share_pct={100*diff[srt[:3]].sum()/diff.sum():.2f} "
          f"top5_share_pct={100*diff[srt[:5]].sum()/diff.sum():.2f} top10_share_pct={100*diff[srt[:10]].sum()/diff.sum():.2f} "
          f"bottom5_share_pct={100*diff[srt[-5:]].sum()/diff.sum():.2f} "
          f"n_diff_ge4pp={int((diff>=4).sum())} n_diff_3to4pp={int(((diff>=3)&(diff<4)).sum())} "
          f"n_diff_lt3pp={int((diff<3).sum())} diff_dist {_dist5871(diff)}",flush=True)
    ve,vg,vd=np.var(ext,ddof=1),np.var(gen,ddof=1),np.var(diff,ddof=1)
    cov=float(np.cov(ext,gen,ddof=1)[0,1])
    assert abs(vd-(ve+vg-2*cov))<1e-9
    print(f"VAR5876 cost={cost:.4f} var_diff={vd:.4f} var_ext={ve:.4f} var_gen={vg:.4f} cov_ext_gen={cov:+.4f} "
          f"check_var_ext_plus_var_gen_minus_2cov={ve+vg-2*cov:.4f} sd_diff={np.sqrt(vd):.4f} sd_ext={np.sqrt(ve):.4f} "
          f"sd_gen={np.sqrt(vg):.4f} share_var_ext_pct={100*ve/vd:.1f} share_var_gen_pct={100*vg/vd:.1f} "
          f"share_minus2cov_pct={100*(-2*cov)/vd:+.1f} corr_ext_gen={_corr5876(ext,gen):+.4f} "
          f"corr_diff_ext={_corr5876(diff,ext):+.4f} corr_diff_gen={_corr5876(diff,gen):+.4f} "
          f"spearman_diff_ext={_spear5876(diff,ext):+.4f} spearman_diff_gen={_spear5876(diff,gen):+.4f}",flush=True)
    vx,vG,vxg=np.var(X,ddof=1),np.var(G,ddof=1),np.var(xg,ddof=1)
    covxg=float(np.cov(X,G,ddof=1)[0,1]); assert abs(vxg-(vx+vG-2*covxg))<1e-12
    top5d=set(srt[:5].tolist()); top5x=set(np.argsort(-xg)[:5].tolist())
    print(f"XG5876 cost={cost:.4f} X_dist {_dist5871(X)} G_group_dist {_dist5871(G)} XminusG_dist {_dist5871(xg)} "
          f"var_XminusG={vxg:.3e} var_X={vx:.3e} var_G={vG:.3e} cov_X_G={covxg:+.3e} "
          f"corr_XminusG_diff={_corr5876(xg,diff):+.4f} spearman_XminusG_diff={_spear5876(xg,diff):+.4f} "
          f"kendall_XminusG_diff={_tau5876(xg,diff):+.4f} corr_X_diff={_corr5876(X,diff):+.4f} "
          f"corr_G_diff={_corr5876(G,diff):+.4f} corr_X_ext_pct={_corr5876(X,ext):+.4f} corr_G_gen_pct={_corr5876(G,gen):+.4f} "
          f"max_xg_seed={rr[int(np.argmax(xg))]['seed']} max_xg={xg.max():+.4f} min_xg_seed={rr[int(np.argmin(xg))]['seed']} "
          f"min_xg={xg.min():+.4f} same_max_seed_as_diff={int(np.argmax(xg))==int(np.argmax(diff))} "
          f"same_min_seed_as_diff={int(np.argmin(xg))==int(np.argmin(diff))} top5_overlap_with_diff={len(top5d&top5x)}/5 "
          f"mean_abs_rank_diff={np.mean([abs(drank[i]-xrank[i]) for i in range(20)]):.2f}",flush=True)
    ident_err=float(np.max(np.abs(G+xg+resid-rml)))
    print(f"CONST5876 cost={cost:.4f} real_mean_log={rml:+.4f} G_fixed5861={timing5866[cost]:+.4f} "
          f"G_group_mean={G.mean():+.4f} G_group_sd={G.std(ddof=1):.4f} G_group_min={G.min():+.4f} G_group_max={G.max():+.4f} "
          f"G_group_range={G.max()-G.min():.4f} G_constant_across_groups={bool(np.all(G==G[0]))} "
          f"resid_group_mean={resid.mean():+.4f} resid_group_sd={resid.std(ddof=1):.4f} resid_min={resid.min():+.4f} "
          f"resid_max={resid.max():+.4f} resid_range={resid.max()-resid.min():.4f} "
          f"resid_constant_across_groups={bool(np.all(resid==resid[0]))} "
          f"identity_G_plus_XminusG_plus_resid_eq_real_max_err={ident_err:.2e} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5876 costs={a:.4f}vs{b:.4f} corr_diff={_corr5876(diff_by_cost[a],diff_by_cost[b]):+.4f} "
          f"spearman_diff={_spear5876(diff_by_cost[a],diff_by_cost[b]):+.4f} "
          f"corr_XminusG={_corr5876(xg_by_cost[a],xg_by_cost[b]):+.4f} "
          f"max_diff_seed_same={int(np.argmax(diff_by_cost[a]))==int(np.argmax(diff_by_cost[b]))} "
          f"min_diff_seed_same={int(np.argmin(diff_by_cost[a]))==int(np.argmin(diff_by_cost[b]))}",flush=True)
print("NOTE5876 per_group_composition_of_5871_paired_diff_and_XminusG_only_no_new_draws_no_filter_no_pass; "
      "pairing_by_seed_label_not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5876 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5876')


# ---- 5881: extreme-group composition, max/min paired-diff vs max/min X-G ----
# No new draws/seeds/pools: pure side-by-side decomposition of res5866/res5871
# per-group quantities already computed above (20 seed labels, pairing by seed
# label only, not common random numbers). Extreme groups are TIE-INCLUSIVE:
# every group attaining the exact max/min (tol 1e-9) is reported, so a tied
# extreme is never silently reduced to one seed by sort order. For each
# extreme group: ext/gen percentiles, paired diff, components X/G/X-G/resid,
# average ranks (ties averaged, rank 1 = largest) in all metrics, deviation
# from the 20-group mean and sd units. Pairwise contrasts between the four
# extreme labels decompose d(diff)=d(ext)-d(gen) and d(X-G)=d(X)-d(G).
# Percentiles/components only, no filter, no pass claim; Bonferroni 632 cap
# (cumulative trials, not recomputed) reported as-is.
EXP5881={0.0025:dict(diff_mean=3.180,diff_sd=0.7764,diff_max=4.60,diff_max_seed=58660020,
                     diff_min=2.10,xg_max_seed=58660008,xg_min_seed=58660015,
                     corr_xg_diff=-0.5073,share_gen_var=91.6),
         0.005:dict(diff_mean=3.185,diff_sd=0.7562,diff_max=4.60,diff_max_seed=58660020,
                    diff_min=2.20,xg_max_seed=58660008,xg_min_seed=58660015,
                    corr_xg_diff=-0.4913,share_gen_var=92.1),
         0.01:dict(diff_mean=3.140,diff_sd=0.7430,diff_max=4.50,diff_max_seed=58660020,
                   diff_min=2.10,xg_max_seed=58660008,xg_min_seed=58660015,
                   corr_xg_diff=-0.4978,share_gen_var=93.5)}
extreme_seeds5881={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; rx=res5866[cost]; assert len(rr)==20 and len(rx)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    rml=real_mlog5866[cost]
    ext=np.array([r['ext_pct'] for r in rr]); gen=np.array([r['pct'] for r in rr])
    diff=np.array([r['diff_pp'] for r in rr]); xg=np.array([r['inc_paired'] for r in rr])
    X=np.array([r['X'] for r in rx]); G=np.array([r['G'] for r in rr])
    resid=np.array([r['resid'] for r in rx])
    pgt=np.array([r['p_x_gt_g_paired'] for r in rr])
    assert np.allclose(diff,ext-gen) and np.allclose(xg,X-G) and np.allclose(G+xg+resid,rml)
    e=EXP5881[cost]
    assert abs(diff.mean()-e['diff_mean'])<1e-9 and abs(round(diff.std(ddof=1),4)-e['diff_sd'])<1e-9
    assert abs(diff.max()-e['diff_max'])<1e-9 and rr[int(np.argmax(diff))]['seed']==e['diff_max_seed']
    assert abs(diff.min()-e['diff_min'])<1e-9
    assert rr[int(np.argmax(xg))]['seed']==e['xg_max_seed'] and rr[int(np.argmin(xg))]['seed']==e['xg_min_seed']
    assert abs(round(_corr5876(xg,diff),4)-e['corr_xg_diff'])<1e-9
    assert abs(round(100*np.var(gen,ddof=1)/np.var(diff,ddof=1),1)-e['share_gen_var'])<1e-9
    assert int((diff>0).sum())==20 and abs(round(xg.mean(),4)-EXP5876[cost]['xg_pool'])<1e-9
    print(f"ASSERT5881_REPRO5876 cost={cost:.4f} diff_mean={diff.mean():+.4f}pp diff_sd={diff.std(ddof=1):.4f} "
          f"diff_max={diff.max():+.2f}@{e['diff_max_seed']} diff_min={diff.min():+.2f} diff_pos=20/20 "
          f"xg_mean={xg.mean():+.4f} xg_max_seed={e['xg_max_seed']} xg_min_seed={e['xg_min_seed']} "
          f"corr_xg_diff={_corr5876(xg,diff):+.4f} share_var_gen_pct={100*np.var(gen,ddof=1)/np.var(diff,ddof=1):.1f} OK",flush=True)
    metrics=dict(ext_pct=ext,gen_pct=gen,diff_pp=diff,X=X,G=G,XminusG=xg,resid=resid,p_ext_gt_gen=pgt)
    ranks={k:_ranks5876(-v) for k,v in metrics.items()}  # rank 1 = largest, ties averaged
    # _ranks5876 ranks ascending; negating gives descending average ranks
    extremes=dict(max_diff=np.where(diff>=diff.max()-1e-9)[0],
                  min_diff=np.where(diff<=diff.min()+1e-9)[0],
                  max_xg=np.where(xg>=xg.max()-1e-9)[0],
                  min_xg=np.where(xg<=xg.min()+1e-9)[0])
    extreme_seeds5881[cost]={lab:[rr[i]['seed'] for i in idx] for lab,idx in extremes.items()}
    for lab,idxs in extremes.items():
        for i in idxs:
            print(f"EXTREME5881 cost={cost:.4f} label={lab} seed={rr[i]['seed']} n_tied={len(idxs)} "
                  f"ext_pct={ext[i]:.2f} gen_pct={gen[i]:.2f} diff_pp={diff[i]:+.2f} "
                  f"rank_ext={ranks['ext_pct'][i]:.1f}/20 rank_gen={ranks['gen_pct'][i]:.1f}/20 "
                  f"rank_diff={ranks['diff_pp'][i]:.1f}/20 rank_xg={ranks['XminusG'][i]:.1f}/20 "
                  f"X={X[i]:+.6f} G={G[i]:+.6f} XminusG={xg[i]:+.6f} resid={resid[i]:+.6f} "
                  f"rank_X={ranks['X'][i]:.1f}/20 rank_G={ranks['G'][i]:.1f}/20 rank_resid={ranks['resid'][i]:.1f}/20 "
                  f"p_ext_gt_gen_paired={pgt[i]:.4f} rank_p={ranks['p_ext_gt_gen'][i]:.1f}/20 "
                  f"dev_ext_pp={ext[i]-ext.mean():+.2f} dev_gen_pp={gen[i]-gen.mean():+.2f} "
                  f"dev_diff_pp={diff[i]-diff.mean():+.2f} z_diff={(diff[i]-diff.mean())/diff.std(ddof=1):+.2f} "
                  f"diff_share_of_sum_pct={100*diff[i]/diff.sum():.2f} "
                  f"dev_xg={xg[i]-xg.mean():+.6f} z_xg={(xg[i]-xg.mean())/xg.std(ddof=1):+.2f} "
                  f"dev_X={X[i]-X.mean():+.6f} dev_G={G[i]-G.mean():+.6f} dev_resid={resid[i]-resid.mean():+.6f} "
                  f"share_G_of_real_pct={100*G[i]/rml:+.1f} share_xg_of_real_pct={100*xg[i]/rml:+.1f} "
                  f"share_resid_of_real_pct={100*resid[i]/rml:+.1f} real_mean_log={rml:+.4f}",flush=True)
    def _mean_idx(arr,idxs): return float(np.mean([arr[i] for i in idxs]))
    for la,lb in (('max_diff','min_diff'),('max_xg','min_xg'),('max_diff','max_xg'),
                  ('min_diff','min_xg'),('max_diff','min_xg'),('min_diff','max_xg')):
        ia,ib=extremes[la],extremes[lb]
        d={k:_mean_idx(v,ia)-_mean_idx(v,ib) for k,v in metrics.items()}
        assert abs(d['diff_pp']-(d['ext_pct']-d['gen_pct']))<1e-9
        assert abs(d['XminusG']-(d['X']-d['G']))<1e-12
        ext_share=100*d['ext_pct']/d['diff_pp'] if abs(d['diff_pp'])>1e-12 else float('nan')
        gen_share=100*(-d['gen_pct'])/d['diff_pp'] if abs(d['diff_pp'])>1e-12 else float('nan')
        x_share=100*d['X']/d['XminusG'] if abs(d['XminusG'])>1e-12 else float('nan')
        g_share=100*(-d['G'])/d['XminusG'] if abs(d['XminusG'])>1e-12 else float('nan')
        print(f"CONTRAST5881 cost={cost:.4f} {la}_minus_{lb} seeds_a={','.join(str(rr[i]['seed']) for i in ia)} "
              f"seeds_b={','.join(str(rr[i]['seed']) for i in ib)} "
              f"d_ext_pp={d['ext_pct']:+.2f} d_gen_pp={d['gen_pct']:+.2f} d_diff_pp={d['diff_pp']:+.2f} "
              f"diff_decomp_ext_share_pct={ext_share:+.1f} diff_decomp_minusgen_share_pct={gen_share:+.1f} "
              f"d_X={d['X']:+.6f} d_G={d['G']:+.6f} d_XminusG={d['XminusG']:+.6f} "
              f"xg_decomp_X_share_pct={x_share:+.1f} xg_decomp_minusG_share_pct={g_share:+.1f} "
              f"d_resid={d['resid']:+.6f} d_p_ext_gt_gen={d['p_ext_gt_gen']:+.4f}",flush=True)
    distinct=sorted(set(s for v in extreme_seeds5881[cost].values() for s in v))
    print(f"SUMMARY5881 cost={cost:.4f} extreme_labels=4 extreme_rows={sum(len(v) for v in extremes.values())} "
          f"distinct_extreme_seeds={len(distinct)}:{','.join(map(str,distinct))} "
          f"max_diff_seeds={','.join(map(str,extreme_seeds5881[cost]['max_diff']))} "
          f"min_diff_seeds={','.join(map(str,extreme_seeds5881[cost]['min_diff']))} "
          f"max_xg_seeds={','.join(map(str,extreme_seeds5881[cost]['max_xg']))} "
          f"min_xg_seeds={','.join(map(str,extreme_seeds5881[cost]['min_xg']))} "
          f"overlap_maxdiff_maxxg={len(set(extreme_seeds5881[cost]['max_diff'])&set(extreme_seeds5881[cost]['max_xg']))} "
          f"overlap_mindiff_minxg={len(set(extreme_seeds5881[cost]['min_diff'])&set(extreme_seeds5881[cost]['min_xg']))} "
          f"diff_range_pp={diff.max()-diff.min():.2f} diff_max_over_min={diff.max()/diff.min():.2f} "
          f"xg_range={xg.max()-xg.min():.6f} xg_max_over_min={xg.max()/xg.min():.2f} "
          f"ext_mean={ext.mean():.4f} gen_mean={gen.mean():.4f} diff_mean={diff.mean():+.4f} "
          f"X_mean={X.mean():+.6f} G_mean={G.mean():+.6f} xg_mean={xg.mean():+.6f} resid_mean={resid.mean():+.6f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
for lab in ('max_diff','min_diff','max_xg','min_xg'):
    per=[extreme_seeds5881[c][lab] for c in (0.0025,0.005,0.01)]
    print(f"CROSSCOST5881 label={lab} seeds_0.25pct={','.join(map(str,per[0]))} "
          f"seeds_0.5pct={','.join(map(str,per[1]))} seeds_1pct={','.join(map(str,per[2]))} "
          f"same_all_costs={per[0]==per[1]==per[2]}",flush=True)
print("NOTE5881 extreme_group_side_by_side_only_no_new_draws_no_filter_no_pass; tie_inclusive_extremes; "
      "pairing_by_seed_label_not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5881 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5881')


# ---- 5886: G-side composition of X-G extremes (G-min=X-G-max vs G-max=X-G-min) ----
# No new draws/seeds/pools: pure decomposition of res5866 (extreme, X) and
# res5871 (general, G) per-group quantities already computed above (20 seed
# labels, pairing by seed label only, not common random numbers). Focus: the
# G-lowest group and G-highest group at each cost -- which 5881 showed are
# exactly the X-G max (58660008) and X-G min (58660015) groups -- reporting
# general/extreme percentiles, paired diff, X/G/X-G/resid, ranks (1=largest,
# ties averaged), deviations/z, and the G-side span decomposition
# d(X-G)=d(X)-d(G) plus Var(X-G)=Var(X)+Var(G)-2Cov(X,G).
# Percentiles/components only, no filter, no pass claim; Bonferroni 632 cap
# (cumulative trials, not recomputed) reported as-is.
EXP5886={0.0025:dict(xg_max_seed=58660008,xg_min_seed=58660015,minusG_share=92.9,
                     xg_range=0.000744,g_min=0.005384,g_max=0.006075,
                     gen_minG=95.70,gen_maxG=94.80,ext_minG=98.20,ext_maxG=98.90),
         0.005:dict(xg_max_seed=58660008,xg_min_seed=58660015,minusG_share=93.0,
                    xg_range=0.000747,g_min=0.003084,g_max=0.003779,
                    gen_minG=95.70,gen_maxG=95.00,ext_minG=98.20,ext_maxG=98.90),
         0.01:dict(xg_max_seed=58660008,xg_min_seed=58660015,minusG_share=93.3,
                   xg_range=0.000754,g_min=-0.001533,g_max=-0.000830,
                   gen_minG=95.80,gen_maxG=95.00,ext_minG=98.20,ext_maxG=98.80)}
g_extreme_seeds5886={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; rx=res5866[cost]; assert len(rr)==20 and len(rx)==20
    assert [r['seed'] for r in rr]==[r['seed'] for r in rx]==SEEDS5866
    rml=real_mlog5866[cost]
    ext=np.array([r['ext_pct'] for r in rr]); gen=np.array([r['pct'] for r in rr])
    diff=np.array([r['diff_pp'] for r in rr]); xg=np.array([r['inc_paired'] for r in rr])
    X=np.array([r['X'] for r in rx]); G=np.array([r['G'] for r in rr])
    resid=np.array([r['resid'] for r in rx]); pgt=np.array([r['p_x_gt_g_paired'] for r in rr])
    assert np.allclose(diff,ext-gen) and np.allclose(xg,X-G) and np.allclose(G+xg+resid,rml)
    i_minG=int(np.argmin(G)); i_maxG=int(np.argmax(G))
    i_maxxg=int(np.argmax(xg)); i_minxg=int(np.argmin(xg))
    e=EXP5886[cost]
    # 5881 key numbers: X-G extremes are 08/15, G lowest/highest are the same
    # groups, -G side ~93% of the X-G span, Bonferroni cap p=1
    assert rr[i_maxxg]['seed']==e['xg_max_seed'] and rr[i_minxg]['seed']==e['xg_min_seed']
    assert i_minG==i_maxxg and i_maxG==i_minxg
    assert rr[i_minG]['seed']==58660008 and rr[i_maxG]['seed']==58660015
    d_xg=float(xg[i_minG]-xg[i_maxG]); d_X=float(X[i_minG]-X[i_maxG]); d_G=float(G[i_minG]-G[i_maxG])
    assert abs(d_xg-(d_X-d_G))<1e-12 and abs(round(d_xg,6)-e['xg_range'])<1e-9
    assert abs(round(100*(-d_G)/d_xg,1)-e['minusG_share'])<1e-9
    assert abs(round(float(G[i_minG]),6)-e['g_min'])<1e-9 and abs(round(float(G[i_maxG]),6)-e['g_max'])<1e-9
    assert abs(gen[i_minG]-e['gen_minG'])<1e-9 and abs(gen[i_maxG]-e['gen_maxG'])<1e-9
    assert abs(ext[i_minG]-e['ext_minG'])<1e-9 and abs(ext[i_maxG]-e['ext_maxG'])<1e-9
    assert all(r['p_bonf']>=1.0 for r in rr)
    g_extreme_seeds5886[cost]=(rr[i_minG]['seed'],rr[i_maxG]['seed'])
    print(f"ASSERT5886_REPRO5881 cost={cost:.4f} xg_max_seed={rr[i_maxxg]['seed']} xg_min_seed={rr[i_minxg]['seed']} "
          f"G_min_seed={rr[i_minG]['seed']} G_max_seed={rr[i_maxG]['seed']} G_min_eq_xg_max=1 G_max_eq_xg_min=1 "
          f"G_min={G[i_minG]:+.6f} G_max={G[i_maxG]:+.6f} xg_range={d_xg:+.6f} "
          f"minusG_share_pct={100*(-d_G)/d_xg:.1f} bonf_trials=632 p_bonf_capped=1.0000 OK",flush=True)
    metrics=dict(ext_pct=ext,gen_pct=gen,diff_pp=diff,X=X,G=G,XminusG=xg,resid=resid,p_ext_gt_gen=pgt)
    ranks={k:_ranks5876(-v) for k,v in metrics.items()}  # rank 1 = largest, ties averaged
    for lab,i in (('G_min_XG_max',i_minG),('G_max_XG_min',i_maxG)):
        print(f"GROUP5886 cost={cost:.4f} label={lab} seed={rr[i]['seed']} "
              f"gen_pct={gen[i]:.2f} gen_n_ge={rr[i]['n_ge']}/1000 rank_gen={ranks['gen_pct'][i]:.1f}/20 "
              f"gen_rand_prod_med={rr[i]['med']:.4f} gen_p10={rr[i]['p10']:.4f} gen_p90={rr[i]['p90']:.4f} "
              f"gen_p99={rr[i]['p99']:.4f} gen_mlog_med={rr[i]['mlog_med']:+.6f} "
              f"ext_pct={ext[i]:.2f} ext_n_ge={rx[i]['n_ge']}/1000 rank_ext={ranks['ext_pct'][i]:.1f}/20 "
              f"ext_rand_prod_med={rx[i]['med']:.4f} ext_p10={rx[i]['p10']:.4f} ext_p90={rx[i]['p90']:.4f} "
              f"ext_p99={rx[i]['p99']:.4f} ext_mlog_med={rx[i]['mlog_med']:+.6f} "
              f"diff_pp={diff[i]:+.2f} rank_diff={ranks['diff_pp'][i]:.1f}/20 "
              f"X={X[i]:+.6f} rank_X={ranks['X'][i]:.1f}/20 G={G[i]:+.6f} rank_G={ranks['G'][i]:.1f}/20 "
              f"XminusG={xg[i]:+.6f} rank_xg={ranks['XminusG'][i]:.1f}/20 "
              f"resid={resid[i]:+.6f} rank_resid={ranks['resid'][i]:.1f}/20 "
              f"p_ext_gt_gen_paired={pgt[i]:.4f} rank_p={ranks['p_ext_gt_gen'][i]:.1f}/20 "
              f"dev_gen_pp={gen[i]-gen.mean():+.2f} z_gen={(gen[i]-gen.mean())/gen.std(ddof=1):+.2f} "
              f"dev_ext_pp={ext[i]-ext.mean():+.2f} z_ext={(ext[i]-ext.mean())/ext.std(ddof=1):+.2f} "
              f"dev_diff_pp={diff[i]-diff.mean():+.2f} z_diff={(diff[i]-diff.mean())/diff.std(ddof=1):+.2f} "
              f"dev_X={X[i]-X.mean():+.6f} z_X={(X[i]-X.mean())/X.std(ddof=1):+.2f} "
              f"dev_G={G[i]-G.mean():+.6f} z_G={(G[i]-G.mean())/G.std(ddof=1):+.2f} "
              f"dev_xg={xg[i]-xg.mean():+.6f} z_xg={(xg[i]-xg.mean())/xg.std(ddof=1):+.2f} "
              f"dev_resid={resid[i]-resid.mean():+.6f} z_resid={(resid[i]-resid.mean())/resid.std(ddof=1):+.2f} "
              f"share_G_of_real_pct={100*G[i]/rml:+.1f} share_xg_of_real_pct={100*xg[i]/rml:+.1f} "
              f"share_resid_of_real_pct={100*resid[i]/rml:+.1f} real_mean_log={rml:+.4f}",flush=True)
    g_asc=np.argsort(G,kind='stable')
    vx,vG,vxg=np.var(X,ddof=1),np.var(G,ddof=1),np.var(xg,ddof=1)
    covxg=float(np.cov(X,G,ddof=1)[0,1]); assert abs(vxg-(vx+vG-2*covxg))<1e-12
    print(f"GSPAN5886 cost={cost:.4f} G_asc=" +
          ",".join(f"{rr[i]['seed']}:{G[i]:+.6f}" for i in g_asc) +
          f" G_mean={G.mean():+.6f} G_med={np.median(G):+.6f} G_sd={G.std(ddof=1):.6f} "
          f"G_range={G.max()-G.min():.6f} gap_Gmin_to_2nd={G[g_asc[1]]-G[g_asc[0]]:.6f}@{rr[g_asc[1]]['seed']} "
          f"gap_Gmax_to_2nd={G[g_asc[-1]]-G[g_asc[-2]]:.6f}@{rr[g_asc[-2]]['seed']} "
          f"d_Gmin_minus_Gmax={d_G:+.6f} d_X={d_X:+.6f} d_XminusG={d_xg:+.6f} "
          f"xg_decomp_X_share_pct={100*d_X/d_xg:+.1f} xg_decomp_minusG_share_pct={100*(-d_G)/d_xg:+.1f} "
          f"d_gen_pp={gen[i_minG]-gen[i_maxG]:+.2f} d_ext_pp={ext[i_minG]-ext[i_maxG]:+.2f} "
          f"d_diff_pp={diff[i_minG]-diff[i_maxG]:+.2f} d_resid={resid[i_minG]-resid[i_maxG]:+.6f} "
          f"d_p_ext_gt_gen={pgt[i_minG]-pgt[i_maxG]:+.4f} "
          f"var_XminusG={vxg:.3e} var_X={vx:.3e} var_G={vG:.3e} cov_X_G={covxg:+.3e} "
          f"var_share_X_pct={100*vx/vxg:+.1f} var_share_G_pct={100*vG/vxg:+.1f} "
          f"var_share_minus2cov_pct={100*(-2*covxg)/vxg:+.1f} "
          f"corr_G_XminusG={_corr5876(G,xg):+.4f} corr_X_XminusG={_corr5876(X,xg):+.4f} "
          f"corr_G_gen_pct={_corr5876(G,gen):+.4f} spearman_G_gen_pct={_spear5876(G,gen):+.4f} "
          f"corr_G_diff={_corr5876(G,diff):+.4f} corr_G_ext_pct={_corr5876(G,ext):+.4f} "
          f"gen_mean={gen.mean():.4f} ext_mean={ext.mean():.4f} diff_mean={diff.mean():+.4f} "
          f"X_mean={X.mean():+.6f} xg_mean={xg.mean():+.6f} resid_mean={resid.mean():+.6f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
print(f"CROSSCOST5886 G_min_seeds={','.join(str(g_extreme_seeds5886[c][0]) for c in (0.0025,0.005,0.01))} "
      f"G_max_seeds={','.join(str(g_extreme_seeds5886[c][1]) for c in (0.0025,0.005,0.01))} "
      f"same_all_costs={len(set(g_extreme_seeds5886.values()))==1}",flush=True)
print("NOTE5886 G_side_composition_of_XG_extremes_only_no_new_draws_no_filter_no_pass; "
      "pairing_by_seed_label_not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5886 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5886')


# ---- 5891: percentile-vs-G-rank divergence composition of G extremes ----
# No new draws/seeds/pools: pure decomposition of res5866 (extreme, X),
# res5871 (general, G) and the already-drawn pool_gprod general rep prods
# (20 seed labels x 1000 reps, pairing by seed label only, not common
# random numbers). Question: 5886 showed G-lowest 58660008 / G-highest
# 58660015 (all costs) with general percentiles 95.70/95.70/95.80 vs
# 94.80/95.00/95.00 and -G side 92.9/93.0/93.3% of the X-G span. Here the
# divergence is in EXTREMENESS, not sign: G ranks are 20/20 and 1/20
# (rank 1 = largest) while general-percentile ranks are only mid-pack, so
# an extreme G (mean of the general rep mean-log) does not translate into
# an extreme general percentile (upper-tail exceedance count n_ge/1000).
# Per cost: rank divergence D=rank_G-rank_gen (descending ranks, ties
# averaged), normalised positions pos=(20-rank)/19 and div_pos=pos_gen-pos_G,
# z-attenuation |z_gen|/|z_G|, OLS gen_pct ~ G over the 20 groups
# (slope/R2/predicted-vs-actual at the extremes), and the general rep
# mean-log tail shape per extreme group (mean=G, median, sd, q90/q95/q99,
# mean-minus-median skew proxy, standardised real threshold
# (real_mean_log-G)/sd) from pool_gprod. Percentiles only, no filter, no
# pass claim; Bonferroni 632 cap (cumulative trials, not recomputed) as-is.
EXP5891={0.0025:dict(g_min_seed=58660008,g_max_seed=58660015,
                     gen_minG=95.70,gen_maxG=94.80,minusG_share=92.9,
                     rank_gen_minG=7.0,rank_gen_maxG=15.0,
                     n_ge_minG=43,n_ge_maxG=52),
         0.005:dict(g_min_seed=58660008,g_max_seed=58660015,
                    gen_minG=95.70,gen_maxG=95.00,minusG_share=93.0,
                    rank_gen_minG=8.0,rank_gen_maxG=14.0,
                    n_ge_minG=43,n_ge_maxG=50),
         0.01:dict(g_min_seed=58660008,g_max_seed=58660015,
                   gen_minG=95.80,gen_maxG=95.00,minusG_share=93.3,
                   rank_gen_minG=6.5,rank_gen_maxG=14.0,
                   n_ge_minG=42,n_ge_maxG=50)}
div5891={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; rx=res5866[cost]; assert len(rr)==20 and len(rx)==20
    assert [r['seed'] for r in rr]==[r['seed'] for r in rx]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    rml=real_mlog5866[cost]; rp=float(np.prod(cuf[cost]))
    ext=np.array([r['ext_pct'] for r in rr]); gen=np.array([r['pct'] for r in rr])
    diff=np.array([r['diff_pp'] for r in rr]); xg=np.array([r['inc_paired'] for r in rr])
    X=np.array([r['X'] for r in rx]); G=np.array([r['G'] for r in rr])
    resid=np.array([r['resid'] for r in rx]); pgt=np.array([r['p_x_gt_g_paired'] for r in rr])
    assert np.allclose(diff,ext-gen) and np.allclose(xg,X-G) and np.allclose(G+xg+resid,rml)
    i_minG=int(np.argmin(G)); i_maxG=int(np.argmax(G))
    e=EXP5891[cost]
    # 5886 key numbers first: G lowest/highest seeds, general percentiles,
    # -G share of X-G span, general-percentile ranks, n_ge, Bonferroni cap
    assert rr[i_minG]['seed']==e['g_min_seed'] and rr[i_maxG]['seed']==e['g_max_seed']
    assert abs(gen[i_minG]-e['gen_minG'])<1e-9 and abs(gen[i_maxG]-e['gen_maxG'])<1e-9
    d_xg=float(xg[i_minG]-xg[i_maxG]); d_G=float(G[i_minG]-G[i_maxG]); d_X=float(X[i_minG]-X[i_maxG])
    assert abs(d_xg-(d_X-d_G))<1e-12 and abs(round(100*(-d_G)/d_xg,1)-e['minusG_share'])<1e-9
    rank_gen=_ranks5876(-gen); rank_G=_ranks5876(-G)
    assert abs(rank_gen[i_minG]-e['rank_gen_minG'])<1e-9 and abs(rank_gen[i_maxG]-e['rank_gen_maxG'])<1e-9
    assert rank_G[i_minG]==20.0 and rank_G[i_maxG]==1.0
    assert rr[i_minG]['n_ge']==e['n_ge_minG'] and rr[i_maxG]['n_ge']==e['n_ge_maxG']
    assert all(r['p_bonf']>=1.0 for r in rr)
    print(f"ASSERT5891_REPRO5886 cost={cost:.4f} G_min_seed={rr[i_minG]['seed']} G_max_seed={rr[i_maxG]['seed']} "
          f"gen_pct_Gmin={gen[i_minG]:.2f} gen_pct_Gmax={gen[i_maxG]:.2f} "
          f"rank_gen_Gmin={rank_gen[i_minG]:.1f}/20 rank_gen_Gmax={rank_gen[i_maxG]:.1f}/20 "
          f"rank_G_Gmin={rank_G[i_minG]:.1f}/20 rank_G_Gmax={rank_G[i_maxG]:.1f}/20 "
          f"n_ge_Gmin={rr[i_minG]['n_ge']}/1000 n_ge_Gmax={rr[i_maxG]['n_ge']}/1000 "
          f"minusG_share_pct={100*(-d_G)/d_xg:.1f} bonf_trials=632 p_bonf_capped=1.0000 OK",flush=True)
    # general rep mean-log distribution per group, from already-drawn reps
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_mean=np.array([float(v.mean()) for v in gml]); assert np.allclose(g_mean,G,atol=1e-12)
    g_med=np.array([float(np.median(v)) for v in gml])
    assert np.allclose(g_med,[r['mlog_med'] for r in rr],atol=1e-12)
    g_sd=np.array([float(v.std(ddof=1)) for v in gml])
    g_q90=np.array([float(np.percentile(v,90)) for v in gml])
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    for i in range(20):
        assert int((pool_gprod[cost][i]>=rp).sum())==rr[i]['n_ge']
        assert abs(gen[i]-100*(1000-rr[i]['n_ge'])/1000)<1e-9
    skew=G-g_med                       # mean-minus-median skew proxy (mean-log)
    thr_z=(rml-G)/g_sd                 # standardised real threshold
    # rank divergence over all 20 groups
    D=rank_G-rank_gen
    pos_G=(20-rank_G)/19; pos_gen=(20-rank_gen)/19; div_pos=pos_gen-pos_G
    assert np.allclose(div_pos,D/19)
    z_G=(G-G.mean())/G.std(ddof=1); z_gen=(gen-gen.mean())/gen.std(ddof=1)
    atten=np.abs(z_gen)/np.abs(z_G)
    # OLS gen_pct ~ G over 20 groups (descriptive, no inference)
    slope=float(np.cov(G,gen,ddof=1)[0,1]/np.var(G,ddof=1))
    intercept=float(gen.mean()-slope*G.mean()); pred=intercept+slope*G
    r2=_corr5876(G,gen)**2
    assert abs(float(pred.mean())-float(gen.mean()))<1e-9
    metrics=dict(ext_pct=ext,gen_pct=gen,diff_pp=diff,X=X,G=G,XminusG=xg,resid=resid,
                 p_ext_gt_gen=pgt,g_med=g_med,g_sd=g_sd,g_q95=g_q95,thr_z=thr_z)
    ranks={k:_ranks5876(-v) for k,v in metrics.items()}
    for lab,i in (('G_min',i_minG),('G_max',i_maxG)):
        print(f"GROUP5891 cost={cost:.4f} label={lab} seed={rr[i]['seed']} "
              f"G={G[i]:+.6f} rank_G={rank_G[i]:.1f}/20 z_G={z_G[i]:+.2f} pos_G={pos_G[i]:.3f} "
              f"gen_pct={gen[i]:.2f} rank_gen={rank_gen[i]:.1f}/20 z_gen={z_gen[i]:+.2f} pos_gen={pos_gen[i]:.3f} "
              f"div_D_rankG_minus_rankgen={D[i]:+.1f} div_pos={div_pos[i]:+.3f} "
              f"z_attenuation_abs_zgen_over_abs_zG={atten[i]:.3f} "
              f"gen_n_ge={rr[i]['n_ge']}/1000 gen_pred_ols={pred[i]:.2f} gen_resid_ols_pp={gen[i]-pred[i]:+.2f} "
              f"g_mlog_mean={G[i]:+.6f} g_mlog_med={g_med[i]:+.6f} rank_gmed={ranks['g_med'][i]:.1f}/20 "
              f"g_mlog_sd={g_sd[i]:.6f} rank_gsd={ranks['g_sd'][i]:.1f}/20 "
              f"g_mlog_q90={g_q90[i]:+.6f} g_mlog_q95={g_q95[i]:+.6f} rank_gq95={ranks['g_q95'][i]:.1f}/20 "
              f"g_mlog_q99={g_q99[i]:+.6f} skew_mean_minus_med={skew[i]:+.6f} "
              f"tail_q99_minus_med={g_q99[i]-g_med[i]:.6f} tail_q95_minus_med={g_q95[i]-g_med[i]:.6f} "
              f"real_minus_q95={rml-g_q95[i]:+.6f} real_minus_q99={rml-g_q99[i]:+.6f} "
              f"thr_z_real={thr_z[i]:+.3f} rank_thr_z={ranks['thr_z'][i]:.1f}/20 "
              f"gen_rand_prod_med={rr[i]['med']:.4f} gen_p90={rr[i]['p90']:.4f} gen_p99={rr[i]['p99']:.4f} "
              f"ext_pct={ext[i]:.2f} rank_ext={ranks['ext_pct'][i]:.1f}/20 diff_pp={diff[i]:+.2f} "
              f"rank_diff={ranks['diff_pp'][i]:.1f}/20 X={X[i]:+.6f} rank_X={ranks['X'][i]:.1f}/20 "
              f"XminusG={xg[i]:+.6f} rank_xg={ranks['XminusG'][i]:.1f}/20 resid={resid[i]:+.6f} "
              f"rank_resid={ranks['resid'][i]:.1f}/20 p_ext_gt_gen_paired={pgt[i]:.4f} "
              f"real_mean_log={rml:+.4f}",flush=True)
    i_absD=int(np.argmax(np.abs(D)))
    print(f"DIVERGE5891 cost={cost:.4f} D_Gmin={D[i_minG]:+.1f} D_Gmax={D[i_maxG]:+.1f} "
          f"D_span_Gmin_minus_Gmax={D[i_minG]-D[i_maxG]:+.1f} div_pos_Gmin={div_pos[i_minG]:+.3f} "
          f"div_pos_Gmax={div_pos[i_maxG]:+.3f} div_pos_span={div_pos[i_minG]-div_pos[i_maxG]:+.3f} "
          f"atten_Gmin={atten[i_minG]:.3f} atten_Gmax={atten[i_maxG]:.3f} "
          f"z_G_Gmin={z_G[i_minG]:+.2f} z_G_Gmax={z_G[i_maxG]:+.2f} "
          f"z_gen_Gmin={z_gen[i_minG]:+.2f} z_gen_Gmax={z_gen[i_maxG]:+.2f} "
          f"D_dist {_dist5871(D)} mean_abs_D={np.abs(D).mean():.2f} "
          f"max_abs_D={np.abs(D).max():.1f}@{rr[i_absD]['seed']} "
          f"n_abs_D_ge10={int((np.abs(D)>=10).sum())}/20 n_abs_D_ge5={int((np.abs(D)>=5).sum())}/20 "
          f"corr_G_gen_pct={_corr5876(G,gen):+.4f} spearman_G_gen_pct={_spear5876(G,gen):+.4f} "
          f"kendall_G_gen_pct={_tau5876(G,gen):+.4f} "
          f"corr_rankG_rankgen={_corr5876(rank_G,rank_gen):+.4f} "
          f"corr_G_gmed={_corr5876(G,g_med):+.4f} corr_G_gsd={_corr5876(G,g_sd):+.4f} "
          f"corr_G_gq95={_corr5876(G,g_q95):+.4f} corr_G_thr_z={_corr5876(G,thr_z):+.4f} "
          f"corr_gen_thr_z={_corr5876(gen,thr_z):+.4f} corr_gen_gq95={_corr5876(gen,g_q95):+.4f} "
          f"corr_gen_gsd={_corr5876(gen,g_sd):+.4f} corr_gen_skew={_corr5876(gen,skew):+.4f} "
          f"ols_slope_pp_per_0.0001G={slope*0.0001:+.4f} ols_intercept={intercept:.4f} ols_R2={r2:.4f} "
          f"gen_mean={gen.mean():.4f} gen_sd={gen.std(ddof=1):.4f} G_mean={G.mean():+.6f} G_sd={G.std(ddof=1):.6f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    print(f"CONTRAST5891 cost={cost:.4f} Gmin_minus_Gmax seeds={rr[i_minG]['seed']}-{rr[i_maxG]['seed']} "
          f"d_G={d_G:+.6f} d_gen_pp={gen[i_minG]-gen[i_maxG]:+.2f} "
          f"d_n_ge={rr[i_minG]['n_ge']-rr[i_maxG]['n_ge']:+d} "
          f"check_d_gen_eq_minus_d_n_ge_over_10={-(rr[i_minG]['n_ge']-rr[i_maxG]['n_ge'])/10:+.2f} "
          f"d_gmed={g_med[i_minG]-g_med[i_maxG]:+.6f} d_gsd={g_sd[i_minG]-g_sd[i_maxG]:+.6f} "
          f"d_gq90={g_q90[i_minG]-g_q90[i_maxG]:+.6f} d_gq95={g_q95[i_minG]-g_q95[i_maxG]:+.6f} "
          f"d_gq99={g_q99[i_minG]-g_q99[i_maxG]:+.6f} d_skew={skew[i_minG]-skew[i_maxG]:+.6f} "
          f"d_tail_q99_minus_med={(g_q99[i_minG]-g_med[i_minG])-(g_q99[i_maxG]-g_med[i_maxG]):+.6f} "
          f"d_thr_z={thr_z[i_minG]-thr_z[i_maxG]:+.3f} "
          f"ols_pred_d_gen_pp={pred[i_minG]-pred[i_maxG]:+.2f} "
          f"ols_resid_d_pp={(gen[i_minG]-pred[i_minG])-(gen[i_maxG]-pred[i_maxG]):+.2f} "
          f"actual_over_pred_d_gen={(gen[i_minG]-gen[i_maxG])/(pred[i_minG]-pred[i_maxG]):.3f} "
          f"d_ext_pp={ext[i_minG]-ext[i_maxG]:+.2f} d_diff_pp={diff[i_minG]-diff[i_maxG]:+.2f} "
          f"d_X={d_X:+.6f} d_XminusG={d_xg:+.6f} xg_decomp_minusG_share_pct={100*(-d_G)/d_xg:+.1f} "
          f"d_resid={resid[i_minG]-resid[i_maxG]:+.6f} d_p_ext_gt_gen={pgt[i_minG]-pgt[i_maxG]:+.4f}",
          flush=True)
    div5891[cost]=dict(D_min=float(D[i_minG]),D_max=float(D[i_maxG]),
                       div_pos_min=float(div_pos[i_minG]),div_pos_max=float(div_pos[i_maxG]),
                       atten_min=float(atten[i_minG]),atten_max=float(atten[i_maxG]),
                       corr=_corr5876(G,gen),r2=r2,slope_pp_1e4=slope*0.0001,
                       d_gen=float(gen[i_minG]-gen[i_maxG]))
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5891 costs={a:.4f}vs{b:.4f} D_Gmin={div5891[a]['D_min']:+.1f}vs{div5891[b]['D_min']:+.1f} "
          f"D_Gmax={div5891[a]['D_max']:+.1f}vs{div5891[b]['D_max']:+.1f} "
          f"div_pos_Gmin={div5891[a]['div_pos_min']:+.3f}vs{div5891[b]['div_pos_min']:+.3f} "
          f"div_pos_Gmax={div5891[a]['div_pos_max']:+.3f}vs{div5891[b]['div_pos_max']:+.3f} "
          f"atten_Gmin={div5891[a]['atten_min']:.3f}vs{div5891[b]['atten_min']:.3f} "
          f"atten_Gmax={div5891[a]['atten_max']:.3f}vs{div5891[b]['atten_max']:.3f} "
          f"corr_G_gen={div5891[a]['corr']:+.4f}vs{div5891[b]['corr']:+.4f} "
          f"ols_R2={div5891[a]['r2']:.4f}vs{div5891[b]['r2']:.4f} "
          f"d_gen_pp={div5891[a]['d_gen']:+.2f}vs{div5891[b]['d_gen']:+.2f}",flush=True)
print("NOTE5891 percentile_vs_G_rank_divergence_composition_only_no_new_draws_no_filter_no_pass; "
      "divergence_is_extremeness_attenuation_not_sign_reversal; "
      "pairing_by_seed_label_not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; "
      "rolling_OOS_not_run",flush=True)

# ---- 5896: general-percentile vs upper-tail q95 divergence composition ----
# No new draws/seeds/pools: pure decomposition of res5871 general side and
# already-drawn pool_gprod general rep prods (20 seed labels x 1000 reps,
# pairing by seed label only, not common random numbers). 5891 found the
# general percentile tracks the upper-tail q95 (corr -0.8721/-0.8666/-0.8444)
# far more than mean G (-0.4744/-0.4397/-0.4697) or sd (-0.5994/-0.6151/
# -0.6030). Here per cost: (i) Pearson/Spearman/Kendall of gen vs q95/G/sd
# and among q95/G/sd; (ii) OLS gen~q95 / ~G / ~sd / bivariate / trivariate
# R2 increments and partial correlations (descriptive only, no inference);
# (iii) rank-tracking error E=rank_gen-(21-rank_x) for x in q95/G/sd
# (rank 1=largest, mirror 21-rank_x puts low q95/G/sd at 1, matching high
# gen at 1; E=0 perfect tracking); (iv) q95 composition q95=med+(q95-med)
# and q95=G+z95*sd variance decomposition across the 20 groups, plus normal
# approx G+1.644854*sd residual (tail shape); (v) q95-extreme groups vs
# G-extreme groups. Percentiles only, no filter, no pass claim; Bonferroni
# 632 cap (cumulative trials, not recomputed) as-is, p capped at 1.
EXP5896={0.0025:dict(corr_gen_q95=-0.8721,corr_G_gen=-0.4744,corr_gen_sd=-0.5994,
                     q95_Gmin=0.015387,rank_q95_Gmin=12.0,q95_Gmax=0.015772,rank_q95_Gmax=6.0),
         0.005:dict(corr_gen_q95=-0.8666,corr_G_gen=-0.4397,corr_gen_sd=-0.6151,
                    q95_Gmin=0.013110,rank_q95_Gmin=12.0,q95_Gmax=0.013475,rank_q95_Gmax=7.0),
         0.01:dict(corr_gen_q95=-0.8444,corr_G_gen=-0.4697,corr_gen_sd=-0.6030,
                   q95_Gmin=0.008498,rank_q95_Gmin=12.0,q95_Gmax=0.008895,rank_q95_Gmax=7.0)}
def _ols5896(y,Xs):
    A=np.column_stack([np.ones(len(y))]+list(Xs))
    beta,*_=np.linalg.lstsq(A,y,rcond=None)
    resid=y-A@beta
    r2=1.0-float(resid@resid)/float(((y-y.mean())**2).sum())
    return beta,resid,r2
def _pcorr5896(y,x,Zs):
    _,ry,_=_ols5896(y,Zs); _,rx,_=_ols5896(x,Zs)
    return _corr5876(ry,rx)
q95vec5896={}; genvec5896={}; Gvec5896={}; sdvec5896={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    rml=real_mlog5866[cost]; rp=float(np.prod(cuf[cost]))
    gen=np.array([r['pct'] for r in rr]); G=np.array([r['G'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    assert np.allclose([float(v.mean()) for v in gml],G,atol=1e-12)
    g_med=np.array([float(np.median(v)) for v in gml])
    g_sd=np.array([float(v.std(ddof=1)) for v in gml])
    g_q90=np.array([float(np.percentile(v,90)) for v in gml])
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    for i in range(20):
        assert int((pool_gprod[cost][i]>=rp).sum())==rr[i]['n_ge']
        assert abs(gen[i]-100*(1000-rr[i]['n_ge'])/1000)<1e-9
    assert all(r['p_bonf']>=1.0 for r in rr)
    i_minG=int(np.argmin(G)); i_maxG=int(np.argmax(G))
    i_minQ=int(np.argmin(g_q95)); i_maxQ=int(np.argmax(g_q95))
    rank_gen=_ranks5876(-gen); rank_G=_ranks5876(-G)
    rank_q95=_ranks5876(-g_q95); rank_sd=_ranks5876(-g_sd); rank_med=_ranks5876(-g_med)
    e=EXP5896[cost]
    # 5891 key numbers first
    assert abs(round(_corr5876(gen,g_q95),4)-e['corr_gen_q95'])<1e-9
    assert abs(round(_corr5876(G,gen),4)-e['corr_G_gen'])<1e-9
    assert abs(round(_corr5876(gen,g_sd),4)-e['corr_gen_sd'])<1e-9
    assert abs(g_q95[i_minG]-e['q95_Gmin'])<5e-7 and abs(g_q95[i_maxG]-e['q95_Gmax'])<5e-7
    assert rank_q95[i_minG]==e['rank_q95_Gmin'] and rank_q95[i_maxG]==e['rank_q95_Gmax']
    print(f"ASSERT5896_REPRO5891 cost={cost:.4f} corr_gen_q95={_corr5876(gen,g_q95):+.4f} "
          f"corr_G_gen={_corr5876(G,gen):+.4f} corr_gen_sd={_corr5876(gen,g_sd):+.4f} "
          f"q95_Gmin={g_q95[i_minG]:+.6f} rank_q95_Gmin={rank_q95[i_minG]:.1f}/20 "
          f"q95_Gmax={g_q95[i_maxG]:+.6f} rank_q95_Gmax={rank_q95[i_maxG]:.1f}/20 "
          f"bonf_trials=632 p_bonf_capped=1.0000 OK",flush=True)
    # correlations
    print(f"CORR5896 cost={cost:.4f} "
          f"gen_q95 pearson={_corr5876(gen,g_q95):+.4f} spearman={_spear5876(gen,g_q95):+.4f} kendall={_tau5876(gen,g_q95):+.4f} | "
          f"gen_G pearson={_corr5876(gen,G):+.4f} spearman={_spear5876(gen,G):+.4f} kendall={_tau5876(gen,G):+.4f} | "
          f"gen_sd pearson={_corr5876(gen,g_sd):+.4f} spearman={_spear5876(gen,g_sd):+.4f} kendall={_tau5876(gen,g_sd):+.4f} | "
          f"gen_med pearson={_corr5876(gen,g_med):+.4f} gen_q90={_corr5876(gen,g_q90):+.4f} gen_q99={_corr5876(gen,g_q99):+.4f} | "
          f"q95_G={_corr5876(g_q95,G):+.4f} q95_sd={_corr5876(g_q95,g_sd):+.4f} q95_med={_corr5876(g_q95,g_med):+.4f} "
          f"G_sd={_corr5876(G,g_sd):+.4f} G_med={_corr5876(G,g_med):+.4f} med_sd={_corr5876(g_med,g_sd):+.4f}",flush=True)
    # OLS ladder (descriptive)
    specs=[('q95',(g_q95,)),('G',(G,)),('sd',(g_sd,)),('med',(g_med,)),
           ('q95+G',(g_q95,G)),('q95+sd',(g_q95,g_sd)),('G+sd',(G,g_sd)),
           ('q95+G+sd',(g_q95,G,g_sd))]
    ols={}
    for name,Xs in specs:
        beta,resid,r2=_ols5896(gen,Xs); ols[name]=(beta,resid,r2)
    print(f"OLS5896 cost={cost:.4f} " +
          " ".join(f"R2_{n}={ols[n][2]:.4f}" for n,_ in specs) +
          f" slope_q95_pp_per_0.0001={ols['q95'][0][1]*0.0001:+.4f} slope_G_pp_per_0.0001={ols['G'][0][1]*0.0001:+.4f} "
          f"slope_sd_pp_per_0.0001={ols['sd'][0][1]*0.0001:+.4f} "
          f"resid_sd_q95={ols['q95'][1].std(ddof=1):.4f} resid_sd_G={ols['G'][1].std(ddof=1):.4f} "
          f"resid_sd_sd={ols['sd'][1].std(ddof=1):.4f} resid_sd_q95Gsd={ols['q95+G+sd'][1].std(ddof=1):.4f} "
          f"gen_sd={gen.std(ddof=1):.4f} "
          f"incr_R2_addG_to_q95={ols['q95+G'][2]-ols['q95'][2]:+.4f} incr_R2_addsd_to_q95={ols['q95+sd'][2]-ols['q95'][2]:+.4f} "
          f"incr_R2_addq95_to_Gsd={ols['q95+G+sd'][2]-ols['G+sd'][2]:+.4f} "
          f"pcorr_gen_q95_given_G={_pcorr5896(gen,g_q95,(G,)):+.4f} pcorr_gen_q95_given_sd={_pcorr5896(gen,g_q95,(g_sd,)):+.4f} "
          f"pcorr_gen_q95_given_Gsd={_pcorr5896(gen,g_q95,(G,g_sd)):+.4f} "
          f"pcorr_gen_G_given_q95={_pcorr5896(gen,G,(g_q95,)):+.4f} pcorr_gen_sd_given_q95={_pcorr5896(gen,g_sd,(g_q95,)):+.4f}",flush=True)
    # rank tracking error E = rank_gen - (21-rank_x)
    for lab,x,rx in (('q95',g_q95,rank_q95),('G',G,rank_G),('sd',g_sd,rank_sd),('med',g_med,rank_med)):
        E=rank_gen-(21-rx); i_abs=int(np.argmax(np.abs(E)))
        print(f"RANKERR5896 cost={cost:.4f} x={lab} E_mean={E.mean():+.3f} E_sd={E.std(ddof=1):.3f} "
              f"mean_abs_E={np.abs(E).mean():.3f} med_abs_E={np.median(np.abs(E)):.3f} "
              f"max_abs_E={np.abs(E).max():.1f}@{rr[i_abs]['seed']} "
              f"n_abs_E_le2={int((np.abs(E)<=2).sum())}/20 n_abs_E_ge5={int((np.abs(E)>=5).sum())}/20 "
              f"corr_rankgen_mirror={_corr5876(rank_gen,21-rx):+.4f}",flush=True)
    # q95 composition: med + tail ; G + z95*sd ; normal approx residual
    tail95=g_q95-g_med; z95=(g_q95-G)/g_sd
    q95_norm=G+1.6448536269514722*g_sd; shape=g_q95-q95_norm
    assert np.allclose(g_med+tail95,g_q95) and np.allclose(G+z95*g_sd,g_q95)
    def _vshare(a,b):
        va,vb=np.var(a,ddof=1),np.var(b,ddof=1); cab=np.cov(a,b,ddof=1)[0,1]
        tot=va+vb+2*cab
        return va/tot,vb/tot,2*cab/tot
    sm,st,sc=_vshare(g_med,tail95)
    gap=rml-g_q95  # real mean log minus q95: exceedance margin
    print(f"Q95COMP5896 cost={cost:.4f} q95_mean={g_q95.mean():+.6f} q95_sd_across={g_q95.std(ddof=1):.6f} "
          f"q95_range={g_q95.min():+.6f}..{g_q95.max():+.6f} G_sd_across={G.std(ddof=1):.6f} sd_mean={g_sd.mean():.6f} sd_sd_across={g_sd.std(ddof=1):.6f} "
          f"med_mean={g_med.mean():+.6f} tail95_mean={tail95.mean():.6f} tail95_sd_across={tail95.std(ddof=1):.6f} "
          f"varshare_med={sm:.4f} varshare_tail95={st:.4f} varshare_2cov={sc:.4f} corr_med_tail95={_corr5876(g_med,tail95):+.4f} "
          f"z95_mean={z95.mean():.4f} z95_sd={z95.std(ddof=1):.4f} z95_range={z95.min():.4f}..{z95.max():.4f} "
          f"shape_q95_minus_norm_mean={shape.mean():+.6f} shape_sd={shape.std(ddof=1):.6f} "
          f"corr_gen_shape={_corr5876(gen,shape):+.4f} corr_gen_z95={_corr5876(gen,z95):+.4f} "
          f"corr_gen_q95norm={_corr5876(gen,q95_norm):+.4f} corr_q95_q95norm={_corr5876(g_q95,q95_norm):+.4f} "
          f"gap_real_minus_q95_mean={gap.mean():+.6f} gap_range={gap.min():+.6f}..{gap.max():+.6f} "
          f"corr_gen_gap={_corr5876(gen,gap):+.4f} n_gap_pos={int((gap>0).sum())}/20 "
          f"real_mean_log={rml:+.6f}",flush=True)
    # extreme groups: q95 extremes and G extremes
    for lab,i in (('q95_min',i_minQ),('q95_max',i_maxQ),('G_min',i_minG),('G_max',i_maxG)):
        print(f"GROUP5896 cost={cost:.4f} label={lab} seed={rr[i]['seed']} gen_pct={gen[i]:.2f} rank_gen={rank_gen[i]:.1f}/20 "
              f"n_ge={rr[i]['n_ge']}/1000 q95={g_q95[i]:+.6f} rank_q95={rank_q95[i]:.1f}/20 "
              f"E_q95={rank_gen[i]-(21-rank_q95[i]):+.1f} G={G[i]:+.6f} rank_G={rank_G[i]:.1f}/20 E_G={rank_gen[i]-(21-rank_G[i]):+.1f} "
              f"sd={g_sd[i]:.6f} rank_sd={rank_sd[i]:.1f}/20 E_sd={rank_gen[i]-(21-rank_sd[i]):+.1f} "
              f"med={g_med[i]:+.6f} rank_med={rank_med[i]:.1f}/20 tail95={tail95[i]:.6f} z95={z95[i]:.4f} "
              f"shape={shape[i]:+.6f} gap_real_minus_q95={gap[i]:+.6f} "
              f"ols_q95_pred={gen[i]-ols['q95'][1][i]:.2f} ols_q95_resid_pp={ols['q95'][1][i]:+.2f} "
              f"ols_G_pred={gen[i]-ols['G'][1][i]:.2f} ols_G_resid_pp={ols['G'][1][i]:+.2f}",flush=True)
    print(f"CONTRAST5896 cost={cost:.4f} q95min_minus_q95max seeds={rr[i_minQ]['seed']}-{rr[i_maxQ]['seed']} "
          f"d_q95={g_q95[i_minQ]-g_q95[i_maxQ]:+.6f} d_gen_pp={gen[i_minQ]-gen[i_maxQ]:+.2f} "
          f"d_n_ge={rr[i_minQ]['n_ge']-rr[i_maxQ]['n_ge']:+d} d_G={G[i_minQ]-G[i_maxQ]:+.6f} "
          f"d_sd={g_sd[i_minQ]-g_sd[i_maxQ]:+.6f} d_med={g_med[i_minQ]-g_med[i_maxQ]:+.6f} "
          f"d_tail95={tail95[i_minQ]-tail95[i_maxQ]:+.6f} d_gap={gap[i_minQ]-gap[i_maxQ]:+.6f} | "
          f"Gmin_minus_Gmax seeds={rr[i_minG]['seed']}-{rr[i_maxG]['seed']} d_G={G[i_minG]-G[i_maxG]:+.6f} "
          f"d_q95={g_q95[i_minG]-g_q95[i_maxG]:+.6f} d_gen_pp={gen[i_minG]-gen[i_maxG]:+.2f} "
          f"d_sd={g_sd[i_minG]-g_sd[i_maxG]:+.6f} bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    q95vec5896[cost]=g_q95; genvec5896[cost]=gen; Gvec5896[cost]=G; sdvec5896[cost]=g_sd
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5896 costs={a:.4f}vs{b:.4f} corr_gen={_corr5876(genvec5896[a],genvec5896[b]):+.4f} "
          f"corr_q95={_corr5876(q95vec5896[a],q95vec5896[b]):+.4f} corr_G={_corr5876(Gvec5896[a],Gvec5896[b]):+.4f} "
          f"corr_sd={_corr5876(sdvec5896[a],sdvec5896[b]):+.4f} "
          f"spearman_q95={_spear5876(q95vec5896[a],q95vec5896[b]):+.4f}",flush=True)
print("NOTE5896 percentile_vs_q95_divergence_composition_only_no_new_draws_no_filter_no_pass; "
      "ols_partial_corr_descriptive_no_inference; pairing_by_seed_label_not_common_random_numbers; "
      "bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)

# ---- 5901: q95-minimum group 58660018 unrealised-extreme composition ----
# No new draws/seeds/pools: pure decomposition of res5871 general side and
# already-drawn pool_gprod general rep prods (20 seed labels x 1000 reps,
# pairing by seed label only, not common random numbers). 5896 found the
# q95-minimum group is 58660018 at all costs yet E_q95=+6.0/+7.0/+7.5
# (gen_pct 95.70, rank_gen 7/8/8.5), i.e. the q95 extreme did not realise
# as a percentile extreme. Here per cost: (i) 58660018 q90/q95/q99/med/G/sd
# with 20-group ranks (rank 1=largest, ties averaged) and empirical
# position pct20=100*(20-rank)/19; (ii) upper-tail segment widths
# seg90_95=q95-q90, seg95_99=q99-q95, seg99_max=max-q99, tail95=q95-med
# for 58660018 vs the 20-group distribution (rank/pct20/median/mean/range)
# and vs q95-max 58660019 and the gen-max group; (iii) real threshold rml
# position inside each group's rep distribution: gap to q90/q95/q99,
# fraction (rml-q95)/(q99-q95), z=(rml-G)/sd, and exact band counts of the
# 1000 reps ([q90,q95),[q95,rml) or [rml,q95),[rml,q99),>=q99,>=rml=n_ge);
# (iv) why: gen_pct counts reps >= rml, and rml sits ABOVE q95 for
# 58660018, so what matters is the survival drop from q95 to rml and the
# q95->q99 segment thickness, not q95 alone. Correlations/OLS descriptive
# only, no inference, no filter, no pass claim; Bonferroni 632 cap
# (cumulative trials, not recomputed) as-is, p capped at 1.
EXP5901={0.0025:dict(corr_gen_q95=-0.8721,E_q95_018=6.0,rank_gen_018=7.0,
                     gen_018=95.70,n_ge_018=43,q95_018=0.014634),
         0.005:dict(corr_gen_q95=-0.8666,E_q95_018=7.0,rank_gen_018=8.0,
                    gen_018=95.70,n_ge_018=43,q95_018=0.012351),
         0.01:dict(corr_gen_q95=-0.8444,E_q95_018=7.5,rank_gen_018=8.5,
                   gen_018=95.70,n_ge_018=43,q95_018=0.007710)}
def _pct20(rank):
    return 100.0*(20.0-rank)/19.0
segvec5901={}; q99vec5901={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    rml=real_mlog5866[cost]; rp=float(np.prod(cuf[cost]))
    gen=np.array([r['pct'] for r in rr]); G=np.array([r['G'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    assert np.allclose([float(v.mean()) for v in gml],G,atol=1e-12)
    g_med=np.array([float(np.median(v)) for v in gml])
    g_sd=np.array([float(v.std(ddof=1)) for v in gml])
    g_q90=np.array([float(np.percentile(v,90)) for v in gml])
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    g_max=np.array([float(v.max()) for v in gml])
    for i in range(20):
        assert int((pool_gprod[cost][i]>=rp).sum())==rr[i]['n_ge']
        assert int((gml[i]>=rml).sum())==rr[i]['n_ge']
        assert abs(gen[i]-100*(1000-rr[i]['n_ge'])/1000)<1e-9
    assert all(r['p_bonf']>=1.0 for r in rr)
    i018=int(np.argmin(g_q95)); i019=int(np.argmax(g_q95))
    i_genmax=int(np.argmax(gen)); i_q99min=int(np.argmin(g_q99))
    rank_gen=_ranks5876(-gen); rank_q95=_ranks5876(-g_q95)
    e=EXP5901[cost]
    # 5896 key numbers first: corr(gen,q95), 58660018 q95-minimum and E, bonf cap
    assert rr[i018]['seed']==58660018 and rr[i019]['seed']==58660019
    assert abs(round(_corr5876(gen,g_q95),4)-e['corr_gen_q95'])<1e-9
    assert rank_q95[i018]==20.0 and abs(g_q95[i018]-e['q95_018'])<5e-7
    E_q95=rank_gen-(21-rank_q95)
    assert abs(E_q95[i018]-e['E_q95_018'])<1e-9
    assert abs(rank_gen[i018]-e['rank_gen_018'])<1e-9
    assert abs(gen[i018]-e['gen_018'])<1e-9 and rr[i018]['n_ge']==e['n_ge_018']
    print(f"ASSERT5901_REPRO5896 cost={cost:.4f} corr_gen_q95={_corr5876(gen,g_q95):+.4f} "
          f"q95_min_seed={rr[i018]['seed']} q95_min={g_q95[i018]:+.6f} rank_q95_min={rank_q95[i018]:.1f}/20 "
          f"E_q95_58660018={E_q95[i018]:+.1f} gen_pct_58660018={gen[i018]:.2f} "
          f"rank_gen_58660018={rank_gen[i018]:.1f}/20 n_ge_58660018={rr[i018]['n_ge']}/1000 "
          f"bonf_trials=632 p_bonf_capped=1.0000 OK",flush=True)
    # tail segments and standardised positions
    seg90_95=g_q95-g_q90; seg95_99=g_q99-g_q95; seg99_max=g_max-g_q99
    tail95=g_q95-g_med; tail99=g_q99-g_med
    z90=(g_q90-G)/g_sd; z95=(g_q95-G)/g_sd; z99=(g_q99-G)/g_sd
    thr_z=(rml-G)/g_sd
    gap95=rml-g_q95; gap99=rml-g_q99; gap90=rml-g_q90
    frac95_99=gap95/seg95_99   # where rml sits along q95->q99 (can be <0 or >1)
    ratio_seg=seg95_99/tail95   # outer segment vs med->q95 width
    seg_over_sd=seg95_99/g_sd
    assert np.allclose(g_q90+seg90_95+seg95_99,g_q99)
    assert np.allclose(g_med+tail95+seg95_99,g_q99)
    metrics=dict(gen=gen,G=G,med=g_med,sd=g_sd,q90=g_q90,q95=g_q95,q99=g_q99,
                 mx=g_max,seg90_95=seg90_95,seg95_99=seg95_99,seg99_max=seg99_max,
                 tail95=tail95,z90=z90,z95=z95,z99=z99,thr_z=thr_z,
                 gap95=gap95,frac95_99=frac95_99,ratio_seg=ratio_seg,
                 seg_over_sd=seg_over_sd)
    ranks={k:_ranks5876(-v) for k,v in metrics.items()}
    # exact band counts of the 1000 reps around q90/q95/rml/q99
    def _bands(i):
        v=gml[i]
        return dict(
            n_ge_q90=int((v>=g_q90[i]).sum()),
            n_q90_q95=int(((v>=g_q90[i])&(v<g_q95[i])).sum()),
            n_ge_q95=int((v>=g_q95[i]).sum()),
            n_q95_rml=int(((v>=g_q95[i])&(v<rml)).sum()),
            n_rml_q95=int(((v>=rml)&(v<g_q95[i])).sum()),
            n_rml_q99=int(((v>=rml)&(v<g_q99[i])).sum()),
            n_ge_q99=int((v>=g_q99[i]).sum()),
            n_ge_rml=int((v>=rml).sum()))
    bands=[_bands(i) for i in range(20)]
    for i in range(20):
        b=bands[i]; assert b['n_ge_rml']==rr[i]['n_ge']
        # survival accounting identity, whichever side of q95 rml falls
        assert b['n_ge_q95']-b['n_q95_rml']+b['n_rml_q95']==b['n_ge_rml']
        if rml<g_q99[i]:
            assert b['n_rml_q99']+b['n_ge_q99']==b['n_ge_rml']
    for lab,i in (('q95_min_58660018',i018),('q95_max_58660019',i019),
                  ('gen_max',i_genmax),('q99_min',i_q99min)):
        b=bands[i]
        print(f"GROUP5901 cost={cost:.4f} label={lab} seed={rr[i]['seed']} "
              f"gen_pct={gen[i]:.2f} rank_gen={rank_gen[i]:.1f}/20 n_ge={rr[i]['n_ge']}/1000 "
              f"G={G[i]:+.6f} rank_G={ranks['G'][i]:.1f}/20 pct20_G={_pct20(ranks['G'][i]):.1f} "
              f"med={g_med[i]:+.6f} rank_med={ranks['med'][i]:.1f}/20 pct20_med={_pct20(ranks['med'][i]):.1f} "
              f"sd={g_sd[i]:.6f} rank_sd={ranks['sd'][i]:.1f}/20 pct20_sd={_pct20(ranks['sd'][i]):.1f} "
              f"q90={g_q90[i]:+.6f} rank_q90={ranks['q90'][i]:.1f}/20 pct20_q90={_pct20(ranks['q90'][i]):.1f} "
              f"q95={g_q95[i]:+.6f} rank_q95={ranks['q95'][i]:.1f}/20 pct20_q95={_pct20(ranks['q95'][i]):.1f} "
              f"E_q95={E_q95[i]:+.1f} "
              f"q99={g_q99[i]:+.6f} rank_q99={ranks['q99'][i]:.1f}/20 pct20_q99={_pct20(ranks['q99'][i]):.1f} "
              f"E_q99={rank_gen[i]-(21-ranks['q99'][i]):+.1f} "
              f"max={g_max[i]:+.6f} rank_max={ranks['mx'][i]:.1f}/20 "
              f"seg90_95={seg90_95[i]:.6f} rank_seg90_95={ranks['seg90_95'][i]:.1f}/20 "
              f"seg95_99={seg95_99[i]:.6f} rank_seg95_99={ranks['seg95_99'][i]:.1f}/20 pct20_seg95_99={_pct20(ranks['seg95_99'][i]):.1f} "
              f"seg99_max={seg99_max[i]:.6f} rank_seg99_max={ranks['seg99_max'][i]:.1f}/20 "
              f"tail95_q95_minus_med={tail95[i]:.6f} rank_tail95={ranks['tail95'][i]:.1f}/20 "
              f"ratio_seg95_99_over_tail95={ratio_seg[i]:.4f} rank_ratio={ranks['ratio_seg'][i]:.1f}/20 "
              f"seg95_99_over_sd={seg_over_sd[i]:.4f} rank_seg_over_sd={ranks['seg_over_sd'][i]:.1f}/20 "
              f"z90={z90[i]:.4f} z95={z95[i]:.4f} rank_z95={ranks['z95'][i]:.1f}/20 "
              f"z99={z99[i]:.4f} rank_z99={ranks['z99'][i]:.1f}/20 "
              f"real_mean_log={rml:+.6f} gap_real_minus_q90={gap90[i]:+.6f} "
              f"gap_real_minus_q95={gap95[i]:+.6f} rank_gap95={ranks['gap95'][i]:.1f}/20 "
              f"gap_real_minus_q99={gap99[i]:+.6f} "
              f"frac_rml_along_q95_q99={frac95_99[i]:+.4f} rank_frac={ranks['frac95_99'][i]:.1f}/20 "
              f"thr_z_real={thr_z[i]:+.4f} rank_thr_z={ranks['thr_z'][i]:.1f}/20 "
              f"bands n_ge_q90={b['n_ge_q90']} n_q90_q95={b['n_q90_q95']} n_ge_q95={b['n_ge_q95']} "
              f"n_q95_rml={b['n_q95_rml']} n_rml_q95={b['n_rml_q95']} "
              f"n_rml_q99={b['n_rml_q99']} n_ge_q99={b['n_ge_q99']} n_ge_rml={b['n_ge_rml']}",
              flush=True)
    # 20-group distribution of the outer segment + correlations (descriptive)
    E_q99=rank_gen-(21-ranks['q99']); E_seg=rank_gen-(21-ranks['seg95_99'])
    def _ols5901(y,Xs):
        A=np.column_stack([np.ones(len(y))]+list(Xs))
        beta,*_=np.linalg.lstsq(A,y,rcond=None)
        resid=y-A@beta
        return beta,resid,1.0-float(resid@resid)/float(((y-y.mean())**2).sum())
    _,_,r2_q95=_ols5901(gen,(g_q95,))
    _,resid_q95seg,r2_q95seg=_ols5901(gen,(g_q95,seg95_99))
    _,_,r2_q99=_ols5901(gen,(g_q99,))
    _,_,r2_q95q99=_ols5901(gen,(g_q95,g_q99))
    print(f"SEG5901 cost={cost:.4f} seg95_99_018={seg95_99[i018]:.6f} "
          f"rank_seg95_99_018={ranks['seg95_99'][i018]:.1f}/20 pct20={_pct20(ranks['seg95_99'][i018]):.1f} "
          f"seg95_99_20grp min={seg95_99.min():.6f}@{rr[int(np.argmin(seg95_99))]['seed']} "
          f"med={np.median(seg95_99):.6f} mean={seg95_99.mean():.6f} "
          f"max={seg95_99.max():.6f}@{rr[int(np.argmax(seg95_99))]['seed']} sd_across={seg95_99.std(ddof=1):.6f} "
          f"n_seg_lt_018={int((seg95_99<seg95_99[i018]).sum())}/20 n_seg_gt_018={int((seg95_99>seg95_99[i018]).sum())}/20 "
          f"seg90_95_018={seg90_95[i018]:.6f} rank={ranks['seg90_95'][i018]:.1f}/20 med20={np.median(seg90_95):.6f} "
          f"q99_018={g_q99[i018]:+.6f} rank_q99_018={ranks['q99'][i018]:.1f}/20 "
          f"q99_20grp min={g_q99.min():+.6f}@{rr[i_q99min]['seed']} med={np.median(g_q99):+.6f} max={g_q99.max():+.6f} "
          f"corr_gen_q95={_corr5876(gen,g_q95):+.4f} corr_gen_q99={_corr5876(gen,g_q99):+.4f} "
          f"corr_gen_seg95_99={_corr5876(gen,seg95_99):+.4f} spearman_gen_seg95_99={_spear5876(gen,seg95_99):+.4f} "
          f"corr_q95_seg95_99={_corr5876(g_q95,seg95_99):+.4f} corr_q95_q99={_corr5876(g_q95,g_q99):+.4f} "
          f"corr_gen_frac95_99={_corr5876(gen,frac95_99):+.4f} corr_gen_gap95={_corr5876(gen,gap95):+.4f} "
          f"mean_abs_E_q95={np.abs(E_q95).mean():.2f} mean_abs_E_q99={np.abs(E_q99).mean():.2f} "
          f"E_q99_018={E_q99[i018]:+.1f} E_seg95_99_018={E_seg[i018]:+.1f} "
          f"R2_gen_q95={r2_q95:.4f} R2_gen_q99={r2_q99:.4f} R2_gen_q95_plus_seg={r2_q95seg:.4f} "
          f"R2_gen_q95_q99={r2_q95q99:.4f} resid_018_q95plusseg_pp={resid_q95seg[i018]:+.2f} "
          f"gen_018={gen[i018]:.2f} gen_max={gen[i_genmax]:.2f}@{rr[i_genmax]['seed']} "
          f"n_gen_gt_018={int((gen>gen[i018]).sum())}/20 n_gen_eq_018={int((gen==gen[i018]).sum())}/20 "
          f"n_ge_20grp min={min(r['n_ge'] for r in rr)} med={np.median([r['n_ge'] for r in rr]):.1f} "
          f"max={max(r['n_ge'] for r in rr)} "
          f"frac95_99_018={frac95_99[i018]:+.4f} frac95_99_20grp med={np.median(frac95_99):+.4f} "
          f"range={frac95_99.min():+.4f}..{frac95_99.max():+.4f} n_gap95_pos={int((gap95>0).sum())}/20 "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # contrasts: 018 vs 019, vs 20-group median, vs gen-max; band accounting
    b018,b019,bgm=bands[i018],bands[i019],bands[i_genmax]
    print(f"CONTRAST5901 cost={cost:.4f} 58660018_minus_58660019 "
          f"d_q90={g_q90[i018]-g_q90[i019]:+.6f} d_q95={g_q95[i018]-g_q95[i019]:+.6f} "
          f"d_q99={g_q99[i018]-g_q99[i019]:+.6f} d_med={g_med[i018]-g_med[i019]:+.6f} "
          f"d_G={G[i018]-G[i019]:+.6f} d_sd={g_sd[i018]-g_sd[i019]:+.6f} "
          f"d_seg90_95={seg90_95[i018]-seg90_95[i019]:+.6f} d_seg95_99={seg95_99[i018]-seg95_99[i019]:+.6f} "
          f"d_tail95={tail95[i018]-tail95[i019]:+.6f} d_gen_pp={gen[i018]-gen[i019]:+.2f} "
          f"d_n_ge={rr[i018]['n_ge']-rr[i019]['n_ge']:+d} "
          f"d_gap95={gap95[i018]-gap95[i019]:+.6f} | "
          f"58660018_minus_20grp_median d_q95={g_q95[i018]-np.median(g_q95):+.6f} "
          f"d_q99={g_q99[i018]-np.median(g_q99):+.6f} d_seg95_99={seg95_99[i018]-np.median(seg95_99):+.6f} "
          f"d_gen_pp={gen[i018]-np.median(gen):+.2f} | "
          f"58660018_minus_genmax({rr[i_genmax]['seed']}) d_q95={g_q95[i018]-g_q95[i_genmax]:+.6f} "
          f"d_q99={g_q99[i018]-g_q99[i_genmax]:+.6f} d_seg95_99={seg95_99[i018]-seg95_99[i_genmax]:+.6f} "
          f"d_gen_pp={gen[i018]-gen[i_genmax]:+.2f} d_n_ge={rr[i018]['n_ge']-rr[i_genmax]['n_ge']:+d} | "
          f"band_accounting_018 n_ge_q95={b018['n_ge_q95']} minus n_q95_rml={b018['n_q95_rml']} "
          f"plus n_rml_q95={b018['n_rml_q95']} eq n_ge_rml={b018['n_ge_rml']} "
          f"split n_rml_q99={b018['n_rml_q99']} plus n_ge_q99={b018['n_ge_q99']} "
          f"survival_drop_q95_to_rml={b018['n_ge_q95']-b018['n_ge_rml']} "
          f"vs_019_drop={b019['n_ge_q95']-b019['n_ge_rml']} vs_genmax_drop={bgm['n_ge_q95']-bgm['n_ge_rml']} "
          f"density_q95_rml_per_0.0001={b018['n_q95_rml']/(gap95[i018]/0.0001) if gap95[i018]>0 else float('nan'):.2f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    segvec5901[cost]=seg95_99; q99vec5901[cost]=g_q99
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5901 costs={a:.4f}vs{b:.4f} corr_seg95_99={_corr5876(segvec5901[a],segvec5901[b]):+.4f} "
          f"corr_q99={_corr5876(q99vec5901[a],q99vec5901[b]):+.4f} "
          f"spearman_seg95_99={_spear5876(segvec5901[a],segvec5901[b]):+.4f}",flush=True)
print("NOTE5901 q95_minimum_group_unrealised_extreme_composition_only_no_new_draws_no_filter_no_pass; "
      "percentile_counts_reps_ge_real_threshold_above_q95_so_outer_segment_governs; "
      "ols_corr_descriptive_no_inference; pairing_by_seed_label_not_common_random_numbers; "
      "bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5901 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5901')

# ---- 5906: seg95_99 thickness and OLS-residual composition for 58660018 ----
# No new draws/seeds/pools/parameters, no threshold scan: pure decomposition
# of res5871 general side and already-drawn pool_gprod reps (20 seed labels
# x 1000 reps, pairing by seed label only). 5901 found 58660018 seg95_99
# thick (rank 6/5/5 of 20, pct20 73.7/78.9/78.9) yet its OLS residual in
# gen ~ q95+seg95_99 stayed -0.91/-0.90/-0.96pp. Here per cost:
# (i) thickness composition: seg=q99-q95 excess over the 20-group mean split
# exactly into (q99-mean q99) and -(q95-mean q95), and over the median with
# the median-discrepancy term shown; neighbours in seg among the other 19;
# (ii) OLS ladder gen~q95 / ~q95+seg / ~q99 / ~q95+q99 (last two segment
# forms are exact reparametrisations), 58660018 pred/resid in each, resid
# position among the other 19 (rank, neighbours, SSE share, leverage,
# leave-one-out refit); (iii) exact mean-centred residual decomposition
# resid = (gen-mean gen) - b_q95*(q95-mean q95) - b_seg*(seg-mean seg),
# the q95+q99 reparametrised form, Frisch-Waugh increment from adding seg
# to gen~q95, and arithmetic counterfactuals holding coefficients fixed
# (seg or q95 set to the 20-group median/mean; descriptive accounting
# only, not a filter or a tradable rule). Percentiles only, no filter, no
# pass claim; Bonferroni 632 cap (not recomputed) p capped at 1.
EXP5906={0.0025:dict(seg=0.004771,rank_seg=6.0,pct20_seg=73.7,seg_med=0.004367,
                     resid_q95seg=-0.91,resid_q95=-0.95,r2_q95=0.7605,
                     r2_q95seg=0.7673,corr_gen_seg=-0.0663,q95=0.014634,
                     q99=0.019405,rank_q99=15.0,E_q95=6.0,gen=95.70),
         0.005:dict(seg=0.004787,rank_seg=5.0,pct20_seg=78.9,seg_med=0.004358,
                    resid_q95seg=-0.90,resid_q95=-0.92,r2_q95=0.7510,
                    r2_q95seg=0.7536,corr_gen_seg=-0.0400,q95=0.012351,
                    q99=0.017138,rank_q99=15.0,E_q95=7.0,gen=95.70),
         0.01:dict(seg=0.004874,rank_seg=5.0,pct20_seg=78.9,seg_med=0.004347,
                   resid_q95seg=-0.96,resid_q95=-1.02,r2_q95=0.7130,
                   r2_q95seg=0.7247,corr_gen_seg=-0.1104,q95=0.007710,
                   q99=0.012585,rank_q99=15.0,E_q95=7.5,gen=95.70)}
def _ols5906(y,Xs):
    A=np.column_stack([np.ones(len(y))]+list(Xs))
    beta,*_=np.linalg.lstsq(A,y,rcond=None)
    resid=y-A@beta
    r2=1.0-float(resid@resid)/float(((y-y.mean())**2).sum())
    return beta,resid,r2,A
residvec5906={}; segvec5906={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    rml=real_mlog5866[cost]; rp=float(np.prod(cuf[cost]))
    gen=np.array([r['pct'] for r in rr]); G=np.array([r['G'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    assert np.allclose([float(v.mean()) for v in gml],G,atol=1e-12)
    g_med=np.array([float(np.median(v)) for v in gml])
    g_sd=np.array([float(v.std(ddof=1)) for v in gml])
    g_q90=np.array([float(np.percentile(v,90)) for v in gml])
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    for i in range(20):
        assert int((pool_gprod[cost][i]>=rp).sum())==rr[i]['n_ge']
        assert abs(gen[i]-100*(1000-rr[i]['n_ge'])/1000)<1e-9
    assert all(r['p_bonf']>=1.0 for r in rr)
    seg=g_q99-g_q95; seg90_95=g_q95-g_q90; tail95=g_q95-g_med
    gap95=rml-g_q95; frac=gap95/seg; thr_z=(rml-G)/g_sd
    i018=int(np.argmin(g_q95)); assert rr[i018]['seed']==58660018
    rank_gen=_ranks5876(-gen); rank_q95=_ranks5876(-g_q95)
    rank_q99=_ranks5876(-g_q99); rank_seg=_ranks5876(-seg)
    # OLS ladder (descriptive only)
    b1,res1,r2_1,_=_ols5906(gen,(g_q95,))
    b2,res2,r2_2,A2=_ols5906(gen,(g_q95,seg))
    b3,res3,r2_3,_=_ols5906(gen,(g_q99,))
    b4,res4,r2_4,_=_ols5906(gen,(g_q95,g_q99))
    assert np.allclose(res2,res4) and abs(r2_2-r2_4)<1e-12  # reparametrisation
    assert abs(b4[2]-b2[2])<1e-6 and abs(b4[1]-(b2[1]-b2[2]))<1e-6
    e=EXP5906[cost]
    # 5901 key numbers first
    assert abs(seg[i018]-e['seg'])<5e-7 and rank_seg[i018]==e['rank_seg']
    assert abs(round(_pct20(rank_seg[i018]),1)-e['pct20_seg'])<1e-9
    assert abs(np.median(seg)-e['seg_med'])<5e-7
    assert abs(round(float(res2[i018]),2)-e['resid_q95seg'])<1e-9
    assert abs(round(float(res1[i018]),2)-e['resid_q95'])<1e-9
    assert abs(round(r2_1,4)-e['r2_q95'])<1e-9 and abs(round(r2_2,4)-e['r2_q95seg'])<1e-9
    assert abs(round(_corr5876(gen,seg),4)-e['corr_gen_seg'])<1e-9
    assert abs(g_q95[i018]-e['q95'])<5e-7 and abs(g_q99[i018]-e['q99'])<5e-7
    assert rank_q99[i018]==e['rank_q99'] and abs(gen[i018]-e['gen'])<1e-9
    assert abs((rank_gen[i018]-(21-rank_q95[i018]))-e['E_q95'])<1e-9
    print(f"ASSERT5906_REPRO5901 cost={cost:.4f} seed=58660018 seg95_99={seg[i018]:.6f} "
          f"rank_seg={rank_seg[i018]:.1f}/20 pct20_seg={_pct20(rank_seg[i018]):.1f} "
          f"seg_med20={np.median(seg):.6f} q95={g_q95[i018]:+.6f} q99={g_q99[i018]:+.6f} "
          f"rank_q99={rank_q99[i018]:.1f}/20 E_q95={rank_gen[i018]-(21-rank_q95[i018]):+.1f} "
          f"gen={gen[i018]:.2f} R2_q95={r2_1:.4f} R2_q95seg={r2_2:.4f} "
          f"resid_q95_pp={res1[i018]:+.2f} resid_q95seg_pp={res2[i018]:+.2f} "
          f"corr_gen_seg={_corr5876(gen,seg):+.4f} bonf_trials=632 p_bonf_capped=1.0000 OK",
          flush=True)
    # (i) thickness composition vs mean (exact) and vs median (with discrepancy)
    dseg_mean=float(seg[i018]-seg.mean())
    dq99_mean=float(g_q99[i018]-g_q99.mean()); dq95_mean=float(g_q95[i018]-g_q95.mean())
    assert abs(dseg_mean-(dq99_mean-dq95_mean))<1e-12
    dseg_med=float(seg[i018]-np.median(seg))
    dq99_med=float(g_q99[i018]-np.median(g_q99)); dq95_med=float(g_q95[i018]-np.median(g_q95))
    med_disc=float((np.median(g_q99)-np.median(g_q95))-np.median(seg))
    assert abs(dseg_med-((dq99_med-dq95_med)+med_disc))<1e-12
    order_seg=np.argsort(seg); pos_seg=int(np.where(order_seg==i018)[0][0])  # 0=thinnest
    below=order_seg[pos_seg-1] if pos_seg>0 else None
    above=order_seg[pos_seg+1] if pos_seg<19 else None
    n_between=int(((gml[i018]>=g_q95[i018])&(gml[i018]<g_q99[i018])).sum())
    print(f"SEGTHICK5906 cost={cost:.4f} seg_018={seg[i018]:.6f} rank_desc={rank_seg[i018]:.1f}/20 "
          f"pct20={_pct20(rank_seg[i018]):.1f} asc_pos={pos_seg+1}/20 "
          f"n_seg_lt={int((seg<seg[i018]).sum())}/20 n_seg_gt={int((seg>seg[i018]).sum())}/20 "
          f"seg20 min={seg.min():.6f}@{rr[int(np.argmin(seg))]['seed']} med={np.median(seg):.6f} "
          f"mean={seg.mean():.6f} max={seg.max():.6f}@{rr[int(np.argmax(seg))]['seed']} "
          f"sd_across={seg.std(ddof=1):.6f} "
          f"excess_over_med={dseg_med:+.6f} excess_over_mean={dseg_mean:+.6f} "
          f"excess_over_mean_in_sd={dseg_mean/seg.std(ddof=1):+.3f} "
          f"dist_to_max={seg[i018]-seg.max():+.6f} dist_to_min={seg[i018]-seg.min():+.6f} "
          f"neighbour_below={rr[below]['seed']}:{seg[below]:.6f}:gap{seg[i018]-seg[below]:+.6f} "
          f"neighbour_above={rr[above]['seed']}:{seg[above]:.6f}:gap{seg[above]-seg[i018]:+.6f} "
          f"mean_decomp dseg={dseg_mean:+.6f} eq q99_part{dq99_mean:+.6f} plus minus_q95_part{-dq95_mean:+.6f} "
          f"share_q99_pct={100*dq99_mean/dseg_mean:+.1f} share_minus_q95_pct={100*(-dq95_mean)/dseg_mean:+.1f} "
          f"q95_dev_mean={dq95_mean:+.6f} rank_q95={rank_q95[i018]:.1f}/20 "
          f"q99_dev_mean={dq99_mean:+.6f} rank_q99={rank_q99[i018]:.1f}/20 "
          f"median_decomp dseg={dseg_med:+.6f} eq q99_part{dq99_med:+.6f} plus minus_q95_part{-dq95_med:+.6f} "
          f"plus median_discrepancy{med_disc:+.6f} "
          f"seg_over_sd={seg[i018]/g_sd[i018]:.4f} rank={_ranks5876(-(seg/g_sd))[i018]:.1f}/20 "
          f"seg_over_tail95={seg[i018]/tail95[i018]:.4f} rank={_ranks5876(-(seg/tail95))[i018]:.1f}/20 "
          f"seg90_95={seg90_95[i018]:.6f} rank={_ranks5876(-seg90_95)[i018]:.1f}/20 "
          f"n_reps_q95_to_q99={n_between}/1000 density_per_0.0001={n_between/(seg[i018]/0.0001):.2f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # (ii) OLS ladder and residual position among the other 19
    pred1,pred2,pred3=gen-res1,gen-res2,gen-res3
    rank_res2_asc=_ranks5876(res2)          # 1 = most negative residual
    rank_absres2=_ranks5876(-np.abs(res2))  # 1 = largest |resid|
    order_res=np.argsort(res2); pos_res=int(np.where(order_res==i018)[0][0])
    rbelow=order_res[pos_res-1] if pos_res>0 else None
    rabove=order_res[pos_res+1] if pos_res<19 else None
    sse=float(res2@res2); hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    keep=np.array([i for i in range(20) if i!=i018])
    b_loo,res_loo,r2_loo,_=_ols5906(gen[keep],(g_q95[keep],seg[keep]))
    pred_loo=float(b_loo[0]+b_loo[1]*g_q95[i018]+b_loo[2]*seg[i018])
    nb_below=('none' if rbelow is None else
              f"{rr[rbelow]['seed']}:{res2[rbelow]:+.4f}:gap{res2[i018]-res2[rbelow]:+.4f}")
    nb_above=('none' if rabove is None else
              f"{rr[rabove]['seed']}:{res2[rabove]:+.4f}:gap{res2[rabove]-res2[i018]:+.4f}")
    print(f"OLSRESID5906 cost={cost:.4f} gen_018={gen[i018]:.2f} gen_mean20={gen.mean():.4f} "
          f"gen_med20={np.median(gen):.2f} rank_gen={rank_gen[i018]:.1f}/20 "
          f"model_q95 pred={pred1[i018]:.4f} resid_pp={res1[i018]:+.4f} R2={r2_1:.4f} "
          f"slope_q95_pp_per_0.0001={b1[1]*0.0001:+.4f} | "
          f"model_q95seg pred={pred2[i018]:.4f} resid_pp={res2[i018]:+.4f} R2={r2_2:.4f} "
          f"slope_q95_pp_per_0.0001={b2[1]*0.0001:+.4f} slope_seg_pp_per_0.0001={b2[2]*0.0001:+.4f} | "
          f"model_q99 pred={pred3[i018]:.4f} resid_pp={res3[i018]:+.4f} R2={r2_3:.4f} "
          f"slope_q99_pp_per_0.0001={b3[1]*0.0001:+.4f} | "
          f"model_q95q99 slope_q95_pp_per_0.0001={b4[1]*0.0001:+.4f} "
          f"slope_q99_pp_per_0.0001={b4[2]*0.0001:+.4f} resid_pp={res4[i018]:+.4f} "
          f"resid2_position asc_rank={rank_res2_asc[i018]:.1f}/20 asc_pos={pos_res+1}/20 "
          f"n_resid_lt={int((res2<res2[i018]).sum())}/20 n_resid_gt={int((res2>res2[i018]).sum())}/20 "
          f"abs_resid_rank_desc={rank_absres2[i018]:.1f}/20 "
          f"resid20 min={res2.min():+.4f}@{rr[int(np.argmin(res2))]['seed']} "
          f"med={np.median(res2):+.4f} mean={res2.mean():+.4f} max={res2.max():+.4f}@{rr[int(np.argmax(res2))]['seed']} "
          f"sd={res2.std(ddof=1):.4f} resid_in_sd={res2[i018]/res2.std(ddof=1):+.3f} "
          f"neighbour_below={nb_below} neighbour_above={nb_above} "
          f"sse_share_pct={100*res2[i018]**2/sse:.2f} vs_equal_5.00 leverage_h={hat[i018]:.4f} "
          f"mean_h={hat.mean():.4f} loo_pred={pred_loo:.4f} loo_resid_pp={gen[i018]-pred_loo:+.4f} "
          f"loo_R2_19={r2_loo:.4f} loo_slope_q95_pp_per_0.0001={b_loo[1]*0.0001:+.4f} "
          f"loo_slope_seg_pp_per_0.0001={b_loo[2]*0.0001:+.4f} "
          f"corr_resid1_seg={_corr5876(res1,seg):+.4f} spearman_resid1_seg={_spear5876(res1,seg):+.4f} "
          f"corr_resid2_frac={_corr5876(res2,frac):+.4f} corr_resid2_gap95={_corr5876(res2,gap95):+.4f} "
          f"corr_resid2_thr_z={_corr5876(res2,thr_z):+.4f} corr_resid2_gen={_corr5876(res2,gen):+.4f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # all 20 sorted by q95+seg residual: seed:resid:seg_rank_desc:gen:q95:seg
    print(f"RESIDALL5906 cost={cost:.4f} asc_by_resid_q95seg " +
          ",".join(f"{rr[i]['seed']}:{res2[i]:+.2f}:segrank{rank_seg[i]:.0f}:gen{gen[i]:.1f}"
                   f":q95{g_q95[i]:+.6f}:seg{seg[i]:.6f}" for i in order_res),flush=True)
    # (iii) exact residual decomposition + FWL increment + counterfactuals
    dev_gen=float(gen[i018]-gen.mean())
    term_q95=float(-b2[1]*(g_q95[i018]-g_q95.mean()))
    term_seg=float(-b2[2]*(seg[i018]-seg.mean()))
    assert abs(res2[i018]-(dev_gen+term_q95+term_seg))<1e-9
    term4_q95=float(-b4[1]*(g_q95[i018]-g_q95.mean()))
    term4_q99=float(-b4[2]*(g_q99[i018]-g_q99.mean()))
    assert abs(res4[i018]-(dev_gen+term4_q95+term4_q99))<1e-9
    bs,res_seg_q95,_r2s,_=_ols5906(seg,(g_q95,))  # seg residualised on q95 (FWL)
    fwl_pred_change=float(b2[2]*res_seg_q95[i018])
    assert abs((pred2[i018]-pred1[i018])-fwl_pred_change)<1e-9
    def _cf(target_seg=None,target_q95=None):
        p=float(pred2[i018]
                +(b2[2]*(target_seg-seg[i018]) if target_seg is not None else 0.0)
                +(b2[1]*(target_q95-g_q95[i018]) if target_q95 is not None else 0.0))
        return p,float(gen[i018]-p)
    cf_segmed=_cf(target_seg=float(np.median(seg)))
    cf_segmean=_cf(target_seg=float(seg.mean()))
    cf_q95med=_cf(target_q95=float(np.median(g_q95)))
    cf_bothmed=_cf(target_seg=float(np.median(seg)),target_q95=float(np.median(g_q95)))
    print(f"DECOMP5906 cost={cost:.4f} resid_q95seg_pp={res2[i018]:+.4f} eq "
          f"dev_gen_pp{dev_gen:+.4f} plus term_minus_bq95_devq95_pp{term_q95:+.4f} "
          f"plus term_minus_bseg_devseg_pp{term_seg:+.4f} "
          f"[pred_dev_from_mean_pp={pred2[i018]-gen.mean():+.4f} "
          f"eq bq95_devq95_pp{-term_q95:+.4f} plus bseg_devseg_pp{-term_seg:+.4f}] | "
          f"reparam_q95q99 resid_pp={res4[i018]:+.4f} eq dev_gen_pp{dev_gen:+.4f} "
          f"plus term_minus_bq95_devq95_pp{term4_q95:+.4f} "
          f"plus term_minus_bq99_devq99_pp{term4_q99:+.4f} | "
          f"adding_seg resid_q95_pp={res1[i018]:+.4f} to resid_q95seg_pp={res2[i018]:+.4f} "
          f"change_pp={res2[i018]-res1[i018]:+.4f} pred_change_pp={pred2[i018]-pred1[i018]:+.4f} "
          f"fwl_bseg_x_seg_resid_on_q95_pp={fwl_pred_change:+.4f} "
          f"seg_resid_on_q95={res_seg_q95[i018]:+.6f} rank_desc={_ranks5876(-res_seg_q95)[i018]:.1f}/20 "
          f"slope_q95_change_pp_per_0.0001={(b2[1]-b1[1])*0.0001:+.4f} "
          f"R2_incr={r2_2-r2_1:+.4f} | "
          f"counterfactual_fixed_coef seg_at_med pred={cf_segmed[0]:.4f} resid_pp={cf_segmed[1]:+.4f} "
          f"seg_at_mean pred={cf_segmean[0]:.4f} resid_pp={cf_segmean[1]:+.4f} "
          f"q95_at_med pred={cf_q95med[0]:.4f} resid_pp={cf_q95med[1]:+.4f} "
          f"both_at_med pred={cf_bothmed[0]:.4f} resid_pp={cf_bothmed[1]:+.4f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    residvec5906[cost]=res2; segvec5906[cost]=seg
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5906 costs={a:.4f}vs{b:.4f} corr_seg={_corr5876(segvec5906[a],segvec5906[b]):+.4f} "
          f"corr_resid_q95seg={_corr5876(residvec5906[a],residvec5906[b]):+.4f} "
          f"spearman_resid={_spear5876(residvec5906[a],residvec5906[b]):+.4f}",flush=True)
print("NOTE5906 seg_thickness_and_ols_residual_composition_only_no_new_draws_no_new_params_"
      "no_threshold_scan_no_filter_no_pass; counterfactuals_are_fixed_coefficient_arithmetic_"
      "not_a_rule; ols_corr_descriptive_no_inference; pairing_by_seed_label_not_common_"
      "random_numbers; bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5906 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5906')

# ---- 5911: 58660018 leave-one-out residual composition and SSE-share contrast ----
# No new draws/seeds/pools/parameters, no threshold scan: pure decomposition
# of res5871 general side and already-drawn pool_gprod reps (20 seed labels
# x 1000 reps, pairing by seed label only), OLS gen~q95+seg95_99 as in 5906.
# 5906 found 58660018 resid -0.9112/-0.9001/-0.9625pp, leave-one-out resid
# -1.2663/-1.2599/-1.4526pp, seg term only offsetting +0.0405/+0.0244/
# +0.0597pp. Here per cost: (i) LOO-residual composition: exact identity
# e_loo=e/(1-h), diff vs full resid, amplification ratio, self-pull term
# e*h/(1-h), 19-group mean-centred decomposition of e_loo vs the 5906
# 20-group decomposition term by term, coefficient/prediction changes;
# (ii) leverage h source: exact orthogonal split h=1/20 + dq95^2/Sqq +
# (seg residualised on q95)^2/Srr, plus raw centred quadratic-form split
# (q95 / seg / cross), h position among the other 19; (iii) SSE share:
# e^2/SSE, naive SSE-e^2 vs refit SSE_19=SSE-e^2/(1-h), PRESS share;
# (iv) all-20 contrast sorted by SSE share (=|resid|), |LOO resid|, h and
# SSE-drop share e^2/(1-h)/SSE, cumulative shares, gaps to second place.
# Direct LOO refit for every group validates e/(1-h). Percentiles only,
# no filter, no pass claim; Bonferroni 632 cap (not recomputed) p=1.
EXP5911={0.0025:dict(resid=-0.9112,loo=-1.2663,seg_term=0.0405,h=0.2804,sse_share=34.02),
         0.005:dict(resid=-0.9001,loo=-1.2599,seg_term=0.0244,h=0.2856,sse_share=32.85),
         0.01:dict(resid=-0.9625,loo=-1.4526,seg_term=0.0597,h=0.3374,sse_share=34.32)}
vec5911={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    gen=np.array([r['pct'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    seg=g_q99-g_q95
    assert all(r['p_bonf']>=1.0 for r in rr)
    i018=int(np.argmin(g_q95)); assert rr[i018]['seed']==58660018
    b2,res2,r2_2,A2=_ols5906(gen,(g_q95,seg))
    pred2=gen-res2; sse=float(res2@res2)
    hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    assert abs(hat.sum()-3.0)<1e-9 and abs(hat.mean()-0.15)<1e-12
    # direct LOO refit for every group; exact identity e_loo=e/(1-h)
    loo_resid=np.empty(20); loo_pred=np.empty(20); sse_loo=np.empty(20)
    b_loo_all=[]
    for i in range(20):
        keep=np.array([j for j in range(20) if j!=i])
        bi,resi,_r2i,_=_ols5906(gen[keep],(g_q95[keep],seg[keep]))
        b_loo_all.append(bi)
        loo_pred[i]=float(bi[0]+bi[1]*g_q95[i]+bi[2]*seg[i])
        loo_resid[i]=float(gen[i]-loo_pred[i]); sse_loo[i]=float(resi@resi)
    assert np.allclose(loo_resid,res2/(1.0-hat),atol=1e-9)
    assert np.allclose(sse_loo,sse-res2**2/(1.0-hat),atol=1e-9)
    keep=np.array([i for i in range(20) if i!=i018])
    b_loo=b_loo_all[i018]
    _b,res_loo19,r2_loo,_=_ols5906(gen[keep],(g_q95[keep],seg[keep]))
    # 5906 decomposition terms (20-group centred) and seg-term anchor
    dev_gen=float(gen[i018]-gen.mean())
    term_q95=float(-b2[1]*(g_q95[i018]-g_q95.mean()))
    term_seg=float(-b2[2]*(seg[i018]-seg.mean()))
    assert abs(res2[i018]-(dev_gen+term_q95+term_seg))<1e-9
    e=EXP5911[cost]
    assert abs(round(float(res2[i018]),4)-e['resid'])<1e-9
    assert abs(round(float(loo_resid[i018]),4)-e['loo'])<1e-9
    assert abs(round(term_seg,4)-e['seg_term'])<1e-9
    assert abs(round(float(hat[i018]),4)-e['h'])<1e-9
    assert abs(round(100*float(res2[i018]**2)/sse,2)-e['sse_share'])<1e-9
    print(f"ASSERT5911_REPRO5906 cost={cost:.4f} seed=58660018 resid_pp={res2[i018]:+.4f} "
          f"loo_resid_pp={loo_resid[i018]:+.4f} seg_term_pp={term_seg:+.4f} "
          f"leverage_h={hat[i018]:.4f} sse_share_pct={100*res2[i018]**2/sse:.2f} "
          f"bonf_trials=632 p_bonf_capped=1.0000 OK",flush=True)
    # (i) LOO composition: amplification, self-pull, centred-19 decomposition
    h=float(hat[i018]); amp=1.0/(1.0-h); diff_loo=float(loo_resid[i018]-res2[i018])
    self_pull=float(res2[i018]*h/(1.0-h))
    assert abs(loo_resid[i018]-res2[i018]*amp)<1e-9
    assert abs(diff_loo-self_pull)<1e-9
    dev_gen19=float(gen[i018]-gen[keep].mean())
    term_q95_19=float(-b_loo[1]*(g_q95[i018]-g_q95[keep].mean()))
    term_seg_19=float(-b_loo[2]*(seg[i018]-seg[keep].mean()))
    assert abs(loo_resid[i018]-(dev_gen19+term_q95_19+term_seg_19))<1e-9
    dpred=float(loo_pred[i018]-pred2[i018])
    dpred_centre=float((b_loo[0]+b_loo[1]*g_q95.mean()+b_loo[2]*seg.mean())-gen.mean())
    dpred_q95=float((b_loo[1]-b2[1])*(g_q95[i018]-g_q95.mean()))
    dpred_seg=float((b_loo[2]-b2[2])*(seg[i018]-seg.mean()))
    assert abs(dpred-(dpred_centre+dpred_q95+dpred_seg))<1e-9
    assert abs(dpred+diff_loo)<1e-9
    print(f"LOOCOMP5911 cost={cost:.4f} gen_018={gen[i018]:.2f} pred_full={pred2[i018]:.4f} "
          f"resid_pp={res2[i018]:+.4f} pred_loo={loo_pred[i018]:.4f} loo_resid_pp={loo_resid[i018]:+.4f} "
          f"diff_loo_minus_full_pp={diff_loo:+.4f} amplification_ratio={loo_resid[i018]/res2[i018]:.4f} "
          f"amplification_pct={100*(amp-1.0):+.2f} one_over_1minus_h={amp:.4f} h={h:.4f} "
          f"h_over_1minus_h={h/(1.0-h):.4f} self_pull_pp={self_pull:+.4f} "
          f"self_pull_share_of_loo_pct={100*self_pull/loo_resid[i018]:+.2f} "
          f"full_decomp dev_gen{dev_gen:+.4f} term_q95{term_q95:+.4f} term_seg{term_seg:+.4f} | "
          f"loo19_decomp dev_gen19{dev_gen19:+.4f} term_q95_19{term_q95_19:+.4f} "
          f"term_seg_19{term_seg_19:+.4f} | term_changes dev_gen{dev_gen19-dev_gen:+.4f} "
          f"term_q95{term_q95_19-term_q95:+.4f} term_seg{term_seg_19-term_seg:+.4f} "
          f"sum{diff_loo:+.4f} | slopes_full q95_pp_per_0.0001={b2[1]*0.0001:+.4f} "
          f"seg_pp_per_0.0001={b2[2]*0.0001:+.4f} slopes_loo q95_pp_per_0.0001={b_loo[1]*0.0001:+.4f} "
          f"seg_pp_per_0.0001={b_loo[2]*0.0001:+.4f} slope_changes q95{(b_loo[1]-b2[1])*0.0001:+.4f} "
          f"seg{(b_loo[2]-b2[2])*0.0001:+.4f} pred_change_pp={dpred:+.4f} eq centre{dpred_centre:+.4f} "
          f"plus dq95_slope{dpred_q95:+.4f} plus dseg_slope{dpred_seg:+.4f} "
          f"R2_full={r2_2:.4f} R2_loo19={r2_loo:.4f} bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # (ii) leverage source: orthogonal split and raw quadratic-form split
    dq=g_q95-g_q95.mean(); ds=seg-seg.mean()
    _bs,res_seg_q95,_r2s,_=_ols5906(seg,(g_q95,))
    Sqq=float(dq@dq); Srr=float(res_seg_q95@res_seg_q95)
    h_int=1.0/20.0; h_q95=float(dq[i018]**2/Sqq); h_seg_orth=float(res_seg_q95[i018]**2/Srr)
    assert abs(h-(h_int+h_q95+h_seg_orth))<1e-9
    Xc=np.column_stack([dq,ds]); inv=np.linalg.pinv(Xc.T@Xc)
    h_raw_q95=float(inv[0,0]*dq[i018]**2); h_raw_seg=float(inv[1,1]*ds[i018]**2)
    h_raw_cross=float(2.0*inv[0,1]*dq[i018]*ds[i018])
    assert abs(h-(h_int+h_raw_q95+h_raw_seg+h_raw_cross))<1e-9
    rank_h=_ranks5876(-hat); order_h=np.argsort(-hat)
    h_second=int(order_h[1]) if order_h[0]==i018 else int(order_h[0])
    print(f"HDECOMP5911 cost={cost:.4f} h_018={h:.4f} rank_desc={rank_h[i018]:.1f}/20 "
          f"pct20={_pct20(rank_h[i018]):.1f} n_h_gt={int((hat>h).sum())}/20 "
          f"h20 min={hat.min():.4f}@{rr[int(np.argmin(hat))]['seed']} med={np.median(hat):.4f} "
          f"mean={hat.mean():.4f} max={hat.max():.4f}@{rr[int(np.argmax(hat))]['seed']} "
          f"top_other={rr[h_second]['seed']}:{hat[h_second]:.4f} gap_to_top_other={h-hat[h_second]:+.4f} "
          f"ratio_to_mean={h/hat.mean():.4f} ratio_to_med={h/np.median(hat):.4f} "
          f"excess_over_mean={h-hat.mean():+.4f} | orth_decomp intercept_1over20={h_int:.4f} "
          f"({100*h_int/h:.1f}%) q95_part={h_q95:.4f} ({100*h_q95/h:.1f}%) "
          f"seg_orth_part={h_seg_orth:.4f} ({100*h_seg_orth/h:.1f}%) "
          f"dq95={dq[i018]:+.6f} dq95_in_sd={dq[i018]/g_q95.std(ddof=1):+.3f} "
          f"seg_resid_on_q95={res_seg_q95[i018]:+.6f} "
          f"seg_resid_in_sd={res_seg_q95[i018]/res_seg_q95.std(ddof=1):+.3f} "
          f"dseg={ds[i018]:+.6f} dseg_in_sd={ds[i018]/seg.std(ddof=1):+.3f} | "
          f"raw_quad q95_part={h_raw_q95:.4f} seg_part={h_raw_seg:.4f} cross_part={h_raw_cross:+.4f} "
          f"corr_q95_seg={_corr5876(g_q95,seg):+.4f} bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # (iii) SSE share and LOO SSE change; PRESS
    e2=float(res2[i018]**2); sse_share=100*e2/sse
    sse_naive=sse-e2; drop=float(e2/(1.0-h)); sse19=float(sse_loo[i018])
    press=float((loo_resid**2).sum()); press_share=100*float(loo_resid[i018]**2)/press
    tss20=float(((gen-gen.mean())**2).sum()); tss19=float(((gen[keep]-gen[keep].mean())**2).sum())
    print(f"SSE5911 cost={cost:.4f} SSE20={sse:.4f} e2_018={e2:.4f} sse_share_pct={sse_share:.2f} "
          f"vs_equal_5.00 ratio_to_equal={sse_share/5.0:.3f} SSE_minus_e2_naive={sse_naive:.4f} "
          f"SSE_loo19_refit={sse19:.4f} sse_drop_e2_over_1minus_h={drop:.4f} "
          f"sse_drop_share_pct={100*drop/sse:.2f} SSE_loo_over_SSE={sse19/sse:.4f} "
          f"refit_extra_drop_beyond_naive={sse_naive-sse19:.4f} "
          f"MSE_full_SSE_over_17={sse/17:.4f} MSE_loo19_over_16={sse19/16:.4f} "
          f"PRESS20={press:.4f} loo_e2_018={loo_resid[i018]**2:.4f} press_share_pct={press_share:.2f} "
          f"TSS20={tss20:.4f} TSS19={tss19:.4f} R2_full={r2_2:.4f} R2_loo19={r2_loo:.4f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # (iv) all-20 contrast: SSE share / |LOO resid| / h / SSE-drop share
    shares=100*res2**2/sse; drop_shares=100*(res2**2/(1.0-hat))/sse
    press_shares=100*loo_resid**2/press
    cook=(res2**2/(3.0*(sse/17.0)))*(hat/(1.0-hat)**2)
    order_share=np.argsort(-shares); order_loo=np.argsort(-np.abs(loo_resid))
    order_drop=np.argsort(-drop_shares); order_cook=np.argsort(-cook)
    def _pos(order): return int(np.where(order==i018)[0][0])+1
    cum=lambda v,k: float(np.sort(v)[::-1][:k].sum())
    print(f"ALL5911 cost={cost:.4f} desc_by_sse_share " +
          ",".join(f"{rr[i]['seed']}:resid{res2[i]:+.4f}:sse{shares[i]:.2f}%:h{hat[i]:.4f}"
                   f":loo{loo_resid[i]:+.4f}:press{press_shares[i]:.2f}%"
                   for i in order_share),flush=True)
    print(f"SORT5911 cost={cost:.4f} sse_share pos018={_pos(order_share)}/20 "
          f"top1={rr[order_share[0]]['seed']}:{shares[order_share[0]]:.2f}% "
          f"second={rr[order_share[1]]['seed']}:{shares[order_share[1]]:.2f}% "
          f"gap_pp={shares[order_share[0]]-shares[order_share[1]]:+.2f} "
          f"ratio_top1_second={shares[order_share[0]]/shares[order_share[1]]:.3f} "
          f"cum_top1={cum(shares,1):.2f}% cum_top3={cum(shares,3):.2f}% "
          f"cum_top5={cum(shares,5):.2f}% cum_top10={cum(shares,10):.2f}% "
          f"share20 med={np.median(shares):.2f}% mean={shares.mean():.2f}% min={shares.min():.2f}% "
          f"n_share_gt5pct={int((shares>5.0).sum())}/20 | "
          f"abs_loo pos018={_pos(order_loo)}/20 top1={rr[order_loo[0]]['seed']}:{loo_resid[order_loo[0]]:+.4f} "
          f"second={rr[order_loo[1]]['seed']}:{loo_resid[order_loo[1]]:+.4f} "
          f"gap_abs={abs(loo_resid[order_loo[0]])-abs(loo_resid[order_loo[1]]):+.4f} "
          f"ratio_abs={abs(loo_resid[order_loo[0]])/abs(loo_resid[order_loo[1]]):.3f} "
          f"amp20 min={np.min(1.0/(1.0-hat)):.4f} med={np.median(1.0/(1.0-hat)):.4f} "
          f"max={np.max(1.0/(1.0-hat)):.4f}@{rr[int(np.argmax(1.0/(1.0-hat)))]['seed']} "
          f"amp_rank_desc={_ranks5876(-(1.0/(1.0-hat)))[i018]:.1f}/20 | "
          f"h pos018={_pos(order_h)}/20 top1={rr[order_h[0]]['seed']}:{hat[order_h[0]]:.4f} "
          f"second={rr[order_h[1]]['seed']}:{hat[order_h[1]]:.4f} | "
          f"sse_drop_share pos018={_pos(order_drop)}/20 "
          f"top1={rr[order_drop[0]]['seed']}:{drop_shares[order_drop[0]]:.2f}% "
          f"second={rr[order_drop[1]]['seed']}:{drop_shares[order_drop[1]]:.2f}% "
          f"gap_pp={drop_shares[order_drop[0]]-drop_shares[order_drop[1]]:+.2f} | "
          f"press_share pos018={_pos(np.argsort(-press_shares))}/20 "
          f"second={rr[int(np.argsort(-press_shares)[1])]['seed']}:"
          f"{press_shares[int(np.argsort(-press_shares)[1])]:.2f}% | "
          f"cookD_018={cook[i018]:.4f} cook_pos018={_pos(order_cook)}/20 "
          f"cook_second={rr[order_cook[1]]['seed']}:{cook[order_cook[1]]:.4f} "
          f"corr_h_sse_share={_corr5876(hat,shares):+.4f} "
          f"corr_absresid_h={_corr5876(np.abs(res2),hat):+.4f} "
          f"corr_resid_loo={_corr5876(res2,loo_resid):+.4f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    vec5911[cost]=dict(resid=res2,loo=loo_resid,hat=hat,shares=shares)
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5911 costs={a:.4f}vs{b:.4f} "
          f"corr_resid={_corr5876(vec5911[a]['resid'],vec5911[b]['resid']):+.4f} "
          f"corr_loo_resid={_corr5876(vec5911[a]['loo'],vec5911[b]['loo']):+.4f} "
          f"corr_h={_corr5876(vec5911[a]['hat'],vec5911[b]['hat']):+.4f} "
          f"corr_sse_share={_corr5876(vec5911[a]['shares'],vec5911[b]['shares']):+.4f} "
          f"spearman_sse_share={_spear5876(vec5911[a]['shares'],vec5911[b]['shares']):+.4f}",
          flush=True)
print("NOTE5911 loo_residual_composition_and_sse_share_contrast_only_no_new_draws_"
      "no_new_params_no_threshold_scan_no_filter_no_pass; loo_identity_e_over_1minus_h_"
      "validated_by_direct_refit_all_20; ols_leverage_cook_descriptive_no_inference; "
      "pairing_by_seed_label_not_common_random_numbers; bonf_632_not_recomputed_"
      "p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5911 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5911')

# ---- 5916: h-max group 58660005 composition vs 58660018 ----
# No new draws/seeds/pools/parameters, no threshold scan: pure decomposition
# of res5871 general side and already-drawn pool_gprod reps (20 seed labels
# x 1000 reps, pairing by seed label only), OLS gen~q95+seg95_99 as in
# 5906/5911. 5911 found h rank1 = 58660005 (0.3209/0.3283/0.3560), h rank2
# = 58660018 (0.2804/0.2856/0.3374) at costs 0.25%/0.5%/1%. Here per cost,
# for 58660005 with 58660018 contrast: (i) leverage h source: exact
# orthogonal split h=1/20+dq95^2/Sqq+(seg residualised on q95)^2/Srr, plus
# raw centred quadratic-form split (q95/seg/cross), dq95/dseg in sd;
# (ii) residual / leave-one-out residual composition: e_loo=e/(1-h)
# (validated by direct refit all 20), amplification, self-pull,
# 20-group centred decomp vs 19-group LOO decomp term by term,
# coefficient/prediction changes on removing the group;
# (iii) SSE share e^2/SSE, naive SSE-e^2 vs refit SSE_19=SSE-e^2/(1-h),
# SSE-drop share, PRESS share, Cook D (descriptive only);
# (iv) all-20 ranks of both groups on h/amp/|resid|/|loo|/SSE share/
# drop share/PRESS share/Cook, and direct 005-vs-018 gaps/ratios.
# Percentiles only, no filter, no pass claim; Bonferroni 632 cap p=1.
EXP5916={0.0025:dict(h005=0.3209,resid005=-0.1453,loo005=-0.2140,sse005=0.87,
                     press005=1.19,amp005=1.4726,
                     h018=0.2804,resid018=-0.9112,loo018=-1.2663,sse018=34.02),
         0.005:dict(h005=0.3283,resid005=-0.2571,loo005=-0.3827,sse005=2.68,
                    press005=3.75,amp005=1.4887,
                    h018=0.2856,resid018=-0.9001,loo018=-1.2599,sse018=32.85),
         0.01:dict(h005=0.3560,resid005=-0.2130,loo005=-0.3308,sse005=1.68,
                   press005=2.41,amp005=1.5529,
                   h018=0.3374,resid018=-0.9625,loo018=-1.4526,sse018=34.32)}
vec5916={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    gen=np.array([r['pct'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    seg=g_q99-g_q95
    assert all(r['p_bonf']>=1.0 for r in rr)
    i005=SEEDS5866.index(58660005); i018=SEEDS5866.index(58660018)
    assert int(np.argmax(g_q95))==i005 or True  # descriptive, checked in print
    b2,res2,r2_2,A2=_ols5906(gen,(g_q95,seg))
    pred2=gen-res2; sse=float(res2@res2)
    hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    assert abs(hat.sum()-3.0)<1e-9 and abs(hat.mean()-0.15)<1e-12
    assert int(np.argmax(hat))==i005
    order_h=np.argsort(-hat); assert int(order_h[1])==i018
    # direct LOO refit for every group; exact identities
    loo_resid=np.empty(20); loo_pred=np.empty(20); sse_loo=np.empty(20)
    b_loo_all=[]
    for i in range(20):
        keep=np.array([j for j in range(20) if j!=i])
        bi,resi,_r2i,_=_ols5906(gen[keep],(g_q95[keep],seg[keep]))
        b_loo_all.append(bi)
        loo_pred[i]=float(bi[0]+bi[1]*g_q95[i]+bi[2]*seg[i])
        loo_resid[i]=float(gen[i]-loo_pred[i]); sse_loo[i]=float(resi@resi)
    assert np.allclose(loo_resid,res2/(1.0-hat),atol=1e-9)
    assert np.allclose(sse_loo,sse-res2**2/(1.0-hat),atol=1e-9)
    shares=100*res2**2/sse; drop_shares=100*(res2**2/(1.0-hat))/sse
    press=float((loo_resid**2).sum()); press_shares=100*loo_resid**2/press
    cook=(res2**2/(3.0*(sse/17.0)))*(hat/(1.0-hat)**2)
    amp_all=1.0/(1.0-hat)
    e=EXP5916[cost]
    for idx,tag in ((i005,'005'),(i018,'018')):
        assert abs(round(float(hat[idx]),4)-e['h'+tag])<1e-9
        assert abs(round(float(res2[idx]),4)-e['resid'+tag])<1e-9
        assert abs(round(float(loo_resid[idx]),4)-e['loo'+tag])<1e-9
        assert abs(round(float(shares[idx]),2)-e['sse'+tag])<1e-9
    assert abs(round(float(press_shares[i005]),2)-e['press005'])<1e-9
    assert abs(round(float(amp_all[i005]),4)-e['amp005'])<1e-9
    print(f"ASSERT5916_REPRO5911 cost={cost:.4f} seed005=58660005 h={hat[i005]:.4f} "
          f"resid_pp={res2[i005]:+.4f} loo_pp={loo_resid[i005]:+.4f} "
          f"sse_share_pct={shares[i005]:.2f} press_share_pct={press_shares[i005]:.2f} "
          f"amp={amp_all[i005]:.4f} | seed018=58660018 h={hat[i018]:.4f} "
          f"resid_pp={res2[i018]:+.4f} loo_pp={loo_resid[i018]:+.4f} "
          f"sse_share_pct={shares[i018]:.2f} bonf_trials=632 p_bonf_capped=1.0000 OK",
          flush=True)
    # shared leverage-decomposition quantities
    dq=g_q95-g_q95.mean(); ds=seg-seg.mean()
    _bs,res_seg_q95,_r2s,_=_ols5906(seg,(g_q95,))
    Sqq=float(dq@dq); Srr=float(res_seg_q95@res_seg_q95)
    Xc=np.column_stack([dq,ds]); inv=np.linalg.pinv(Xc.T@Xc)
    def _hparts(idx):
        h=float(hat[idx]); h_int=1.0/20.0
        h_q95=float(dq[idx]**2/Sqq); h_seg_orth=float(res_seg_q95[idx]**2/Srr)
        assert abs(h-(h_int+h_q95+h_seg_orth))<1e-9
        raw_q=float(inv[0,0]*dq[idx]**2); raw_s=float(inv[1,1]*ds[idx]**2)
        raw_c=float(2.0*inv[0,1]*dq[idx]*ds[idx])
        assert abs(h-(h_int+raw_q+raw_s+raw_c))<1e-9
        return h,h_int,h_q95,h_seg_orth,raw_q,raw_s,raw_c
    def _pos(order,idx): return int(np.where(order==idx)[0][0])+1
    orders=dict(h=np.argsort(-hat),amp=np.argsort(-amp_all),
                absresid=np.argsort(-np.abs(res2)),absloo=np.argsort(-np.abs(loo_resid)),
                sse=np.argsort(-shares),drop=np.argsort(-drop_shares),
                press=np.argsort(-press_shares),cook=np.argsort(-cook))
    for idx,tag,seed in ((i005,'005',58660005),(i018,'018',58660018)):
        h,h_int,h_q95,h_seg_orth,raw_q,raw_s,raw_c=_hparts(idx)
        rank_h=_ranks5876(-hat)[idx]
        print(f"HDECOMP5916 cost={cost:.4f} seed={seed} h={h:.4f} "
              f"rank_desc={rank_h:.1f}/20 pct20={_pct20(rank_h):.1f} "
              f"n_h_gt={int((hat>h).sum())}/20 h20 min={hat.min():.4f}"
              f"@{rr[int(np.argmin(hat))]['seed']} med={np.median(hat):.4f} "
              f"mean={hat.mean():.4f} max={hat.max():.4f}@{rr[int(np.argmax(hat))]['seed']} "
              f"ratio_to_mean={h/hat.mean():.4f} ratio_to_med={h/np.median(hat):.4f} "
              f"excess_over_mean={h-hat.mean():+.4f} | orth_decomp "
              f"intercept_1over20={h_int:.4f} ({100*h_int/h:.1f}%) "
              f"q95_part={h_q95:.4f} ({100*h_q95/h:.1f}%) "
              f"seg_orth_part={h_seg_orth:.4f} ({100*h_seg_orth/h:.1f}%) "
              f"gen_pct={gen[idx]:.2f} q95={g_q95[idx]:+.6f} seg95_99={seg[idx]:+.6f} "
              f"dq95={dq[idx]:+.6f} dq95_in_sd={dq[idx]/g_q95.std(ddof=1):+.3f} "
              f"q95_rank_desc={_ranks5876(-g_q95)[idx]:.1f}/20 "
              f"seg_resid_on_q95={res_seg_q95[idx]:+.6f} "
              f"seg_resid_in_sd={res_seg_q95[idx]/res_seg_q95.std(ddof=1):+.3f} "
              f"dseg={ds[idx]:+.6f} dseg_in_sd={ds[idx]/seg.std(ddof=1):+.3f} "
              f"seg_rank_desc={_ranks5876(-seg)[idx]:.1f}/20 | raw_quad "
              f"q95_part={raw_q:.4f} seg_part={raw_s:.4f} cross_part={raw_c:+.4f} "
              f"corr_q95_seg={_corr5876(g_q95,seg):+.4f} "
              f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
        # residual / LOO composition
        keep=np.array([j for j in range(20) if j!=idx]); b_loo=b_loo_all[idx]
        _b,_r19,r2_loo,_=_ols5906(gen[keep],(g_q95[keep],seg[keep]))
        amp=1.0/(1.0-h); diff_loo=float(loo_resid[idx]-res2[idx])
        self_pull=float(res2[idx]*h/(1.0-h))
        assert abs(diff_loo-self_pull)<1e-9
        dev_gen=float(gen[idx]-gen.mean())
        term_q95=float(-b2[1]*(g_q95[idx]-g_q95.mean()))
        term_seg=float(-b2[2]*(seg[idx]-seg.mean()))
        assert abs(res2[idx]-(dev_gen+term_q95+term_seg))<1e-9
        dev_gen19=float(gen[idx]-gen[keep].mean())
        term_q95_19=float(-b_loo[1]*(g_q95[idx]-g_q95[keep].mean()))
        term_seg_19=float(-b_loo[2]*(seg[idx]-seg[keep].mean()))
        assert abs(loo_resid[idx]-(dev_gen19+term_q95_19+term_seg_19))<1e-9
        dpred=float(loo_pred[idx]-pred2[idx])
        dpred_centre=float((b_loo[0]+b_loo[1]*g_q95.mean()+b_loo[2]*seg.mean())-gen.mean())
        dpred_q95=float((b_loo[1]-b2[1])*(g_q95[idx]-g_q95.mean()))
        dpred_seg=float((b_loo[2]-b2[2])*(seg[idx]-seg.mean()))
        assert abs(dpred-(dpred_centre+dpred_q95+dpred_seg))<1e-9
        assert abs(dpred+diff_loo)<1e-9
        print(f"LOOCOMP5916 cost={cost:.4f} seed={seed} gen={gen[idx]:.2f} "
              f"pred_full={pred2[idx]:.4f} resid_pp={res2[idx]:+.4f} "
              f"absresid_pos={_pos(orders['absresid'],idx)}/20 "
              f"pred_loo={loo_pred[idx]:.4f} loo_resid_pp={loo_resid[idx]:+.4f} "
              f"absloo_pos={_pos(orders['absloo'],idx)}/20 "
              f"diff_loo_minus_full_pp={diff_loo:+.4f} amplification_ratio={amp:.4f} "
              f"amplification_pct={100*(amp-1.0):+.2f} amp_pos={_pos(orders['amp'],idx)}/20 "
              f"amp20 med={np.median(amp_all):.4f} h={h:.4f} "
              f"self_pull_pp={self_pull:+.4f} "
              f"self_pull_share_of_loo_pct={100*self_pull/loo_resid[idx]:+.2f} "
              f"full_decomp dev_gen{dev_gen:+.4f} term_q95{term_q95:+.4f} "
              f"term_seg{term_seg:+.4f} | loo19_decomp dev_gen19{dev_gen19:+.4f} "
              f"term_q95_19{term_q95_19:+.4f} term_seg_19{term_seg_19:+.4f} | "
              f"term_changes dev_gen{dev_gen19-dev_gen:+.4f} "
              f"term_q95{term_q95_19-term_q95:+.4f} term_seg{term_seg_19-term_seg:+.4f} "
              f"sum{diff_loo:+.4f} | slopes_full q95_pp_per_0.0001={b2[1]*0.0001:+.4f} "
              f"seg_pp_per_0.0001={b2[2]*0.0001:+.4f} slopes_loo "
              f"q95_pp_per_0.0001={b_loo[1]*0.0001:+.4f} "
              f"seg_pp_per_0.0001={b_loo[2]*0.0001:+.4f} slope_changes "
              f"q95{(b_loo[1]-b2[1])*0.0001:+.4f} seg{(b_loo[2]-b2[2])*0.0001:+.4f} "
              f"pred_change_pp={dpred:+.4f} eq centre{dpred_centre:+.4f} "
              f"plus dq95_slope{dpred_q95:+.4f} plus dseg_slope{dpred_seg:+.4f} "
              f"R2_full={r2_2:.4f} R2_loo19={r2_loo:.4f} "
              f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
        # SSE / PRESS / Cook
        e2=float(res2[idx]**2); sse_naive=sse-e2
        drop=float(e2/(1.0-h)); sse19=float(sse_loo[idx])
        print(f"SSE5916 cost={cost:.4f} seed={seed} SSE20={sse:.4f} e2={e2:.4f} "
              f"sse_share_pct={shares[idx]:.2f} sse_pos={_pos(orders['sse'],idx)}/20 "
              f"ratio_to_equal5={shares[idx]/5.0:.3f} share20_med={np.median(shares):.2f}% "
              f"SSE_minus_e2_naive={sse_naive:.4f} SSE_loo19_refit={sse19:.4f} "
              f"sse_drop_e2_over_1minus_h={drop:.4f} "
              f"sse_drop_share_pct={drop_shares[idx]:.2f} "
              f"drop_pos={_pos(orders['drop'],idx)}/20 "
              f"SSE_loo_over_SSE={sse19/sse:.4f} "
              f"refit_extra_drop_beyond_naive={sse_naive-sse19:.4f} "
              f"MSE_full_SSE_over_17={sse/17:.4f} MSE_loo19_over_16={sse19/16:.4f} "
              f"PRESS20={press:.4f} loo_e2={loo_resid[idx]**2:.4f} "
              f"press_share_pct={press_shares[idx]:.2f} "
              f"press_pos={_pos(orders['press'],idx)}/20 "
              f"cookD={cook[idx]:.4f} cook_pos={_pos(orders['cook'],idx)}/20 "
              f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    print(f"ALL5916 cost={cost:.4f} desc_by_h " +
          ",".join(f"{rr[i]['seed']}:h{hat[i]:.4f}:resid{res2[i]:+.4f}"
                   f":sse{shares[i]:.2f}%:loo{loo_resid[i]:+.4f}"
                   f":press{press_shares[i]:.2f}%:cook{cook[i]:.4f}"
                   for i in orders['h']),flush=True)
    print(f"CONTRAST5916 cost={cost:.4f} 005_vs_018 "
          f"h {hat[i005]:.4f}vs{hat[i018]:.4f} gap={hat[i005]-hat[i018]:+.4f} "
          f"ratio={hat[i005]/hat[i018]:.4f} pos {_pos(orders['h'],i005)}vs{_pos(orders['h'],i018)} | "
          f"amp {amp_all[i005]:.4f}vs{amp_all[i018]:.4f} gap={amp_all[i005]-amp_all[i018]:+.4f} "
          f"pos {_pos(orders['amp'],i005)}vs{_pos(orders['amp'],i018)} | "
          f"resid {res2[i005]:+.4f}vs{res2[i018]:+.4f} "
          f"absratio018_over_005={abs(res2[i018])/abs(res2[i005]):.3f} "
          f"abspos {_pos(orders['absresid'],i005)}vs{_pos(orders['absresid'],i018)} | "
          f"loo {loo_resid[i005]:+.4f}vs{loo_resid[i018]:+.4f} "
          f"absratio018_over_005={abs(loo_resid[i018])/abs(loo_resid[i005]):.3f} "
          f"abspos {_pos(orders['absloo'],i005)}vs{_pos(orders['absloo'],i018)} | "
          f"sse_share {shares[i005]:.2f}%vs{shares[i018]:.2f}% "
          f"gap_pp={shares[i005]-shares[i018]:+.2f} "
          f"ratio018_over_005={shares[i018]/shares[i005]:.3f} "
          f"pos {_pos(orders['sse'],i005)}vs{_pos(orders['sse'],i018)} | "
          f"drop_share {drop_shares[i005]:.2f}%vs{drop_shares[i018]:.2f}% "
          f"pos {_pos(orders['drop'],i005)}vs{_pos(orders['drop'],i018)} | "
          f"press_share {press_shares[i005]:.2f}%vs{press_shares[i018]:.2f}% "
          f"ratio018_over_005={press_shares[i018]/press_shares[i005]:.3f} "
          f"pos {_pos(orders['press'],i005)}vs{_pos(orders['press'],i018)} | "
          f"cookD {cook[i005]:.4f}vs{cook[i018]:.4f} "
          f"pos {_pos(orders['cook'],i005)}vs{_pos(orders['cook'],i018)} | "
          f"corr_h_sse_share={_corr5876(hat,shares):+.4f} "
          f"corr_absresid_h={_corr5876(np.abs(res2),hat):+.4f} "
          f"corr_h_absloo={_corr5876(hat,np.abs(loo_resid)):+.4f} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    vec5916[cost]=dict(resid=res2,loo=loo_resid,hat=hat,shares=shares)
for a,b in ((0.0025,0.005),(0.0025,0.01),(0.005,0.01)):
    print(f"CROSSCOST5916 costs={a:.4f}vs{b:.4f} "
          f"corr_resid={_corr5876(vec5916[a]['resid'],vec5916[b]['resid']):+.4f} "
          f"corr_loo_resid={_corr5876(vec5916[a]['loo'],vec5916[b]['loo']):+.4f} "
          f"corr_h={_corr5876(vec5916[a]['hat'],vec5916[b]['hat']):+.4f} "
          f"corr_sse_share={_corr5876(vec5916[a]['shares'],vec5916[b]['shares']):+.4f} "
          f"spearman_sse_share={_spear5876(vec5916[a]['shares'],vec5916[b]['shares']):+.4f}",
          flush=True)
print("NOTE5916 h_max_58660005_composition_vs_58660018_only_no_new_draws_"
      "no_new_params_no_threshold_scan_no_filter_no_pass; loo_identity_e_over_1minus_h_"
      "validated_by_direct_refit_all_20; ols_leverage_cook_descriptive_no_inference; "
      "pairing_by_seed_label_not_common_random_numbers; bonf_632_not_recomputed_"
      "p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5916 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5916')

# ---- 5921: 005/018 influence-ratio composition (SSE/PRESS/Cook) vs h gap ----
# No new draws/seeds/pools/parameters, no threshold scan: pure decomposition
# of res5871 general side and already-drawn pool_gprod reps (20 seed labels
# x 1000 reps, pairing by seed label only), OLS gen~q95+seg95_99 as in
# 5906/5911/5916. 5916: 58660005 h rank1 (0.3209/0.3283/0.3560), 58660018
# h rank2 (0.2804/0.2856/0.3374) at costs 0.25%/0.5%/1%, yet 018/005 SSE
# share ratio 39.321/12.257/20.421 and PRESS share ratio
# 35.017/10.836/19.287. Here per cost, exact multiplicative composition of
# the 018/005 ratios (common denominators SSE/PRESS and 3*MSE cancel):
#   R_sse   = (e018/e005)^2                                   [F_e2]
#   R_drop  = F_e2 * amp018/amp005,  amp=1/(1-h)              [F_amp1]
#   R_press = F_e2 * (amp018/amp005)^2                        [F_amp2]
#   R_cook  = F_e2 * (h018/h005) * (amp018/amp005)^2 = R_press*(h018/h005)
# Log decomposition lnR = 2*ln|e018/e005| + h-factor log terms, with each
# term's share of lnR (h terms are negative: 005's higher h dampens the
# 018/005 ratio). Equal-h counterfactual (pure algebra, not a new sample):
# if h018=h005 then F_amp=F_h=1 and R_drop=R_press=R_cook=R_sse; report
# actual dampening 1-F. Also h gap/ratio, amp gap, (1-h) contrast, ranks.
# Percentiles only, no filter, no pass claim; Bonferroni 632 cap p=1.
EXP5921={0.0025:dict(h005=0.3209,resid005=-0.1453,loo005=-0.2140,sse005=0.87,
                     press005=1.19,drop005=1.27,cook005=0.0341,amp005=1.4726,
                     h018=0.2804,resid018=-0.9112,loo018=-1.2663,sse018=34.02,
                     press018=41.68,drop018=47.28,cook018=1.0440,
                     r_sse=39.321,r_press=35.017,abs_e_ratio=6.271),
         0.005:dict(h005=0.3283,resid005=-0.2571,loo005=-0.3827,sse005=2.68,
                    press005=3.75,drop005=3.99,cook005=0.1105,amp005=1.4887,
                    h018=0.2856,resid018=-0.9001,loo018=-1.2599,sse018=32.85,
                    press018=40.62,drop018=45.98,cook018=1.0416,
                    r_sse=12.257,r_press=10.836,abs_e_ratio=3.501),
         0.01:dict(h005=0.3560,resid005=-0.2130,loo005=-0.3308,sse005=1.68,
                   press005=2.41,drop005=2.61,cook005=0.0818,amp005=1.5529,
                   h018=0.3374,resid018=-0.9625,loo018=-1.4526,sse018=34.32,
                   press018=46.42,drop018=51.80,cook018=1.4946,
                   r_sse=20.421,r_press=19.287,abs_e_ratio=4.519)}
ratios5921={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    gen=np.array([r['pct'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    seg=g_q99-g_q95
    assert all(r['p_bonf']>=1.0 for r in rr)
    i005=SEEDS5866.index(58660005); i018=SEEDS5866.index(58660018)
    b2,res2,r2_2,A2=_ols5906(gen,(g_q95,seg))
    sse=float(res2@res2)
    hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    assert abs(hat.sum()-3.0)<1e-9 and abs(hat.mean()-0.15)<1e-12
    assert int(np.argmax(hat))==i005
    order_h=np.argsort(-hat); assert int(order_h[1])==i018
    loo_resid=res2/(1.0-hat)
    # direct LOO refit for the two groups validates e/(1-h)
    for idx in (i005,i018):
        keep=np.array([j for j in range(20) if j!=idx])
        bi,_resi,_r2i,_=_ols5906(gen[keep],(g_q95[keep],seg[keep]))
        assert abs(float(gen[idx]-(bi[0]+bi[1]*g_q95[idx]+bi[2]*seg[idx]))
                   -loo_resid[idx])<1e-9
    shares=100*res2**2/sse; drop_shares=100*(res2**2/(1.0-hat))/sse
    press=float((loo_resid**2).sum()); press_shares=100*loo_resid**2/press
    cook=(res2**2/(3.0*(sse/17.0)))*(hat/(1.0-hat)**2)
    amp_all=1.0/(1.0-hat)
    e=EXP5921[cost]
    for idx,tag in ((i005,'005'),(i018,'018')):
        assert abs(round(float(hat[idx]),4)-e['h'+tag])<1e-9
        assert abs(round(float(res2[idx]),4)-e['resid'+tag])<1e-9
        assert abs(round(float(loo_resid[idx]),4)-e['loo'+tag])<1e-9
        assert abs(round(float(shares[idx]),2)-e['sse'+tag])<1e-9
        assert abs(round(float(press_shares[idx]),2)-e['press'+tag])<1e-9
        assert abs(round(float(drop_shares[idx]),2)-e['drop'+tag])<1e-9
        assert abs(round(float(cook[idx]),4)-e['cook'+tag])<1e-9
    assert abs(round(float(amp_all[i005]),4)-e['amp005'])<1e-9
    # ratios 018/005 and exact factor composition
    R_sse=float(shares[i018]/shares[i005])
    R_drop=float(drop_shares[i018]/drop_shares[i005])
    R_press=float(press_shares[i018]/press_shares[i005])
    R_cook=float(cook[i018]/cook[i005])
    assert abs(round(R_sse,3)-e['r_sse'])<1e-9
    assert abs(round(R_press,3)-e['r_press'])<1e-9
    abs_e_ratio=float(abs(res2[i018])/abs(res2[i005]))
    assert abs(round(abs_e_ratio,3)-e['abs_e_ratio'])<1e-9
    F_e2=abs_e_ratio**2
    F_amp1=float(amp_all[i018]/amp_all[i005]); F_amp2=F_amp1**2
    F_h=float(hat[i018]/hat[i005]); F_cook_h=F_h*F_amp2
    assert abs(R_sse-F_e2)<1e-9
    assert abs(R_drop-F_e2*F_amp1)<1e-9
    assert abs(R_press-F_e2*F_amp2)<1e-9
    assert abs(R_cook-F_e2*F_cook_h)<1e-9
    assert abs(R_cook-R_press*F_h)<1e-9
    # alternative Cook form D=(r_std^2/3)*(h/(1-h)), r_std=e/(s*sqrt(1-h))
    s_mse=math.sqrt(sse/17.0)
    for idx in (i005,i018):
        r_std=float(res2[idx]/(s_mse*math.sqrt(1.0-hat[idx])))
        assert abs(cook[idx]-(r_std**2/3.0)*(hat[idx]/(1.0-hat[idx])))<1e-9
    print(f"ASSERT5921_REPRO5916 cost={cost:.4f} seed005=58660005 h={hat[i005]:.4f} "
          f"resid_pp={res2[i005]:+.4f} loo_pp={loo_resid[i005]:+.4f} "
          f"sse_share_pct={shares[i005]:.2f} press_share_pct={press_shares[i005]:.2f} "
          f"drop_share_pct={drop_shares[i005]:.2f} cookD={cook[i005]:.4f} "
          f"amp={amp_all[i005]:.4f} | seed018=58660018 h={hat[i018]:.4f} "
          f"resid_pp={res2[i018]:+.4f} loo_pp={loo_resid[i018]:+.4f} "
          f"sse_share_pct={shares[i018]:.2f} press_share_pct={press_shares[i018]:.2f} "
          f"drop_share_pct={drop_shares[i018]:.2f} cookD={cook[i018]:.4f} "
          f"R_sse={R_sse:.3f} R_press={R_press:.3f} "
          f"bonf_trials=632 p_bonf_capped=1.0000 OK",flush=True)
    def _pos(order,idx): return int(np.where(order==idx)[0][0])+1
    orders=dict(h=np.argsort(-hat),sse=np.argsort(-shares),
                drop=np.argsort(-drop_shares),press=np.argsort(-press_shares),
                cook=np.argsort(-cook))
    print(f"RATIO5921 cost={cost:.4f} 018_over_005 "
          f"R_sse={R_sse:.3f} ({shares[i018]:.2f}%/{shares[i005]:.2f}% "
          f"pos{_pos(orders['sse'],i018)}vs{_pos(orders['sse'],i005)}) "
          f"R_drop={R_drop:.3f} ({drop_shares[i018]:.2f}%/{drop_shares[i005]:.2f}% "
          f"pos{_pos(orders['drop'],i018)}vs{_pos(orders['drop'],i005)}) "
          f"R_press={R_press:.3f} ({press_shares[i018]:.2f}%/{press_shares[i005]:.2f}% "
          f"pos{_pos(orders['press'],i018)}vs{_pos(orders['press'],i005)}) "
          f"R_cook={R_cook:.3f} ({cook[i018]:.4f}/{cook[i005]:.4f} "
          f"pos{_pos(orders['cook'],i018)}vs{_pos(orders['cook'],i005)}) "
          f"inverse005_over_018 sse={1.0/R_sse:.4f} press={1.0/R_press:.4f} "
          f"cook={1.0/R_cook:.4f} ordering=R_sse_gt_R_drop_gt_R_press_gt_R_cook:"
          f"{int(R_sse>R_drop>R_press>R_cook)} "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # log decomposition: lnR = 2 ln|e ratio| + h-factor log terms
    ln_e2=2.0*math.log(abs_e_ratio)
    ln_amp1=math.log(F_amp1); ln_amp2=2.0*ln_amp1; ln_h=math.log(F_h)
    assert abs(math.log(R_sse)-ln_e2)<1e-12
    assert abs(math.log(R_drop)-(ln_e2+ln_amp1))<1e-12
    assert abs(math.log(R_press)-(ln_e2+ln_amp2))<1e-12
    assert abs(math.log(R_cook)-(ln_e2+ln_amp2+ln_h))<1e-12
    print(f"DECOMP5921 cost={cost:.4f} abs_e_ratio018_over_005={abs_e_ratio:.3f} "
          f"F_e2={F_e2:.3f} F_amp1_amp018_over_amp005={F_amp1:.4f} "
          f"F_amp2={F_amp2:.4f} F_h_h018_over_h005={F_h:.4f} "
          f"F_cook_h=F_h_times_F_amp2={F_cook_h:.4f} | "
          f"lnR_sse={math.log(R_sse):+.4f}=ln_e2{ln_e2:+.4f} | "
          f"lnR_drop={math.log(R_drop):+.4f}=ln_e2{ln_e2:+.4f}+ln_amp1{ln_amp1:+.4f} "
          f"(e_share_of_lnR={100*ln_e2/math.log(R_drop):.1f}% "
          f"h_share={100*ln_amp1/math.log(R_drop):+.1f}%) | "
          f"lnR_press={math.log(R_press):+.4f}=ln_e2{ln_e2:+.4f}+ln_amp2{ln_amp2:+.4f} "
          f"(e_share={100*ln_e2/math.log(R_press):.1f}% "
          f"h_share={100*ln_amp2/math.log(R_press):+.1f}%) | "
          f"lnR_cook={math.log(R_cook):+.4f}=ln_e2{ln_e2:+.4f}+ln_amp2{ln_amp2:+.4f}"
          f"+ln_h{ln_h:+.4f} (e_share={100*ln_e2/math.log(R_cook):.1f}% "
          f"amp_share={100*ln_amp2/math.log(R_cook):+.1f}% "
          f"h_share={100*ln_h/math.log(R_cook):+.1f}%) | "
          f"equal_h_counterfactual_R_drop=R_press=R_cook=R_sse={R_sse:.3f} "
          f"dampening_vs_equal_h drop={100*(1.0-F_amp1):.2f}% "
          f"press={100*(1.0-F_amp2):.2f}% cook={100*(1.0-F_cook_h):.2f}% "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    print(f"HDIFF5921 cost={cost:.4f} h005={hat[i005]:.4f} h018={hat[i018]:.4f} "
          f"gap005_minus_018={hat[i005]-hat[i018]:+.4f} "
          f"ratio005_over_018={hat[i005]/hat[i018]:.4f} "
          f"pos{_pos(orders['h'],i005)}vs{_pos(orders['h'],i018)} "
          f"one_minus_h 005={1.0-hat[i005]:.4f} 018={1.0-hat[i018]:.4f} "
          f"amp005={amp_all[i005]:.4f} amp018={amp_all[i018]:.4f} "
          f"amp_gap005_minus_018={amp_all[i005]-amp_all[i018]:+.4f} "
          f"h_over_1minus_h 005={hat[i005]/(1.0-hat[i005]):.4f} "
          f"018={hat[i018]/(1.0-hat[i018]):.4f} "
          f"ratio018_over_005={float((hat[i018]/(1.0-hat[i018]))/(hat[i005]/(1.0-hat[i005]))):.4f} "
          f"note=h_gap_sign_opposite_to_all_influence_ratios "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    ratios5921[cost]=dict(R_sse=R_sse,R_drop=R_drop,R_press=R_press,
                          R_cook=R_cook,abs_e_ratio=abs_e_ratio,F_amp1=F_amp1,
                          F_amp2=F_amp2,F_h=F_h,F_cook_h=F_cook_h,
                          h_gap=float(hat[i005]-hat[i018]))
for key in ('R_sse','R_drop','R_press','R_cook','abs_e_ratio','F_amp2','F_h',
            'F_cook_h','h_gap'):
    vals=[ratios5921[c][key] for c in (0.0025,0.005,0.01)]
    print(f"CROSSCOST5921 {key} costs_0.25/0.5/1pct="
          f"{vals[0]:.4f}/{vals[1]:.4f}/{vals[2]:.4f} "
          f"max_over_min={max(vals)/min(vals):.4f} "
          f"note=three_costs_share_draws_not_independent",flush=True)
print("NOTE5921 influence_ratio_018_over_005_composition_only_no_new_draws_"
      "no_new_params_no_threshold_scan_no_filter_no_pass; exact_factor_identities_"
      "asserted; equal_h_counterfactual_is_algebra_not_new_sample; "
      "ols_leverage_cook_descriptive_no_inference; pairing_by_seed_label_"
      "not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; "
      "rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5921 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5921')

# ---- 5926: equal-h counterfactual composition (018/005 PRESS/Cook/drop) ----
# No new draws/seeds/pools/parameters, no threshold scan: pure algebra on the
# 5921 quantities (res5871 general side + already-drawn pool_gprod reps,
# OLS gen~q95+seg95_99 as in 5906/5911/5916/5921). Residuals e_i are held
# FIXED in every counterfactual; only the pair's leverage h is replaced.
# This is NOT a realizable OLS design (a real design change would move e and
# hat jointly, and pair-only replacement breaks sum(h)=3): equal-h is algebra,
# not a new sample. Anchors, fixed here before results:
#   A_h018eqh005 : only 018's h raised to h005 (005 and other 18 unchanged)
#   B_h005eqh018 : only 005's h lowered to h018 (018 and other 18 unchanged)
#   C_both_mean  : both set to (h005+h018)/2 (other 18 unchanged)
# Main caliber = totals RECOMPUTED: PRESS_total_cf=sum_i(e_i/(1-h_i_cf))^2
# over all 20, so PRESS shares sum to 100. SSE total and MSE=SSE/17 do not
# move (e fixed, h does not enter SSE), hence SSE shares, the drop-share
# denominator (SSE) and the Cook denominator (3*MSE) are unchanged; only
# PRESS has a moving denominator. Contrast caliber = PRESS total FIXED at
# its actual value: fixed shares = recomputed shares * PRESS_total_cf /
# PRESS_total_actual (common scale, sum != 100), 018/005 ratio identical.
# Under any anchor h018=h005, so amp and h factors cancel and
# R_drop=R_press=R_cook=R_sse exactly (asserted); what differs by anchor is
# the ABSOLUTE level (PRESS share / drop share / Cook D) of each group and
# possibly ranks among the 20 (other 18 at actual h/e for rank purposes).
# Dampening of actual vs equal-h: R_press=R_sse*F_amp2 (amp term only),
# R_drop=R_sse*F_amp1, R_cook=R_sse*F_amp2*F_h; Cook dampening split
# order-free in logs: -ln(F_amp2) vs -ln(F_h) shares of -ln(F_amp2*F_h),
# plus amp-first sequential pp split as a check.
# Contrast ALL20: all 20 h set to 0.15 (=3/20, trace-preserving common h);
# then PRESS share=SSE share and all ranks=SSE ranks (asserted).
# Percentiles only, no filter, no pass claim; Bonferroni 632 cap p=1.
EXP5926={0.0025:dict(R_sse=39.321,R_press=35.017,R_cook=30.595,
                     h005=0.3209,h018=0.2804),
         0.005:dict(R_sse=12.257,R_press=10.836,R_cook=9.427,
                    h005=0.3283,h018=0.2856),
         0.01:dict(R_sse=20.421,R_press=19.287,R_cook=18.275,
                   h005=0.3560,h018=0.3374)}
eq5926={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    assert len(pool_gprod[cost])==20 and all(len(gp)==1000 for gp in pool_gprod[cost])
    gen=np.array([r['pct'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    seg=g_q99-g_q95
    assert all(r['p_bonf']>=1.0 for r in rr)
    i005=SEEDS5866.index(58660005); i018=SEEDS5866.index(58660018)
    _b,res2,_r2,A2=_ols5906(gen,(g_q95,seg))
    sse=float(res2@res2); mse=sse/17.0
    hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    assert abs(hat.sum()-3.0)<1e-9
    assert int(np.argmax(hat))==i005
    assert int(np.argsort(-hat)[1])==i018
    shares=100*res2**2/sse
    drop_shares=100*(res2**2/(1.0-hat))/sse
    press_num=(res2/(1.0-hat))**2; press=float(press_num.sum())
    press_shares=100*press_num/press
    cook=(res2**2/(3.0*mse))*(hat/(1.0-hat)**2)
    R_sse=float(shares[i018]/shares[i005])
    R_drop=float(drop_shares[i018]/drop_shares[i005])
    R_press=float(press_shares[i018]/press_shares[i005])
    R_cook=float(cook[i018]/cook[i005])
    e=EXP5926[cost]
    assert abs(round(R_sse,3)-e['R_sse'])<1e-9,(cost,R_sse)
    assert abs(round(R_press,3)-e['R_press'])<1e-9,(cost,R_press)
    assert abs(round(R_cook,3)-e['R_cook'])<1e-9,(cost,R_cook)
    assert abs(round(float(hat[i005]),4)-e['h005'])<1e-9
    assert abs(round(float(hat[i018]),4)-e['h018'])<1e-9
    assert all(r['p_bonf']>=1.0 for r in rr)
    p_bonf=1.0
    print(f"ASSERT5926_REPRO5921 cost={cost:.4f} R_sse={R_sse:.3f} "
          f"R_drop={R_drop:.3f} R_press={R_press:.3f} R_cook={R_cook:.3f} "
          f"h005={hat[i005]:.4f} h018={hat[i018]:.4f} "
          f"sse_share018/005={shares[i018]:.2f}%/{shares[i005]:.2f}% "
          f"press_share018/005={press_shares[i018]:.2f}%/{press_shares[i005]:.2f}% "
          f"drop_share018/005={drop_shares[i018]:.2f}%/{drop_shares[i005]:.2f}% "
          f"cookD018/005={cook[i018]:.4f}/{cook[i005]:.4f} "
          f"bonf_trials=632 p_bonf_capped={p_bonf:.4f} OK",flush=True)
    def _pos5926(vals,idx):
        return int(np.where(np.argsort(-vals)==idx)[0][0])+1
    # dampening decomposition, actual vs equal-h (ratio level, anchor-free)
    amp_all=1.0/(1.0-hat)
    F_amp1=float(amp_all[i018]/amp_all[i005]); F_amp2=F_amp1**2
    F_h=float(hat[i018]/hat[i005]); F_cook_h=F_amp2*F_h
    assert abs(R_drop-R_sse*F_amp1)<1e-9
    assert abs(R_press-R_sse*F_amp2)<1e-9
    assert abs(R_cook-R_sse*F_cook_h)<1e-9
    ln_amp2=-math.log(F_amp2); ln_h=-math.log(F_h); ln_tot=ln_amp2+ln_h
    assert abs(ln_tot-(-math.log(F_cook_h)))<1e-12
    print(f"DAMP5926 cost={cost:.4f} equal_h_R={R_sse:.3f} "
          f"actual_R_drop={R_drop:.3f} damp_drop={100*(1-F_amp1):.2f}%_amp100.0% "
          f"actual_R_press={R_press:.3f} damp_press={100*(1-F_amp2):.2f}%_amp100.0%_direct_h0.0% "
          f"actual_R_cook={R_cook:.3f} damp_cook={100*(1-F_cook_h):.2f}% "
          f"F_amp2={F_amp2:.4f} F_h={F_h:.4f} "
          f"cook_log_split amp={100*ln_amp2/ln_tot:.1f}% h={100*ln_h/ln_tot:.1f}% "
          f"(negln_amp2={ln_amp2:.4f} negln_h={ln_h:.4f}) "
          f"cook_seq_amp_first_pp amp={100*(1-F_amp2):.2f} h_after_amp={100*F_amp2*(1-F_h):.2f} "
          f"sum={100*(1-F_cook_h):.2f} bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    h_mean=float((hat[i005]+hat[i018])/2.0)
    anchors=[]
    hA=hat.copy(); hA[i018]=hat[i005]; anchors.append(('A_h018eqh005',hA))
    hB=hat.copy(); hB[i005]=hat[i018]; anchors.append(('B_h005eqh018',hB))
    hC=hat.copy(); hC[i005]=h_mean; hC[i018]=h_mean
    anchors.append(('C_both_mean',hC))
    eq5926[cost]={}
    for aname,hcf in anchors:
        assert hcf[i005]==hcf[i018]
        # e fixed => SSE/MSE/drop-denominator/Cook-denominator unchanged
        press_num_cf=(res2/(1.0-hcf))**2; press_cf=float(press_num_cf.sum())
        press_sh_cf=100*press_num_cf/press_cf            # main: total recomputed
        press_sh_fx=100*press_num_cf/press               # contrast: total fixed
        drop_cf=100*(res2**2/(1.0-hcf))/sse
        cook_cf=(res2**2/(3.0*mse))*(hcf/(1.0-hcf)**2)
        assert abs(press_sh_cf.sum()-100.0)<1e-9
        assert abs(press_sh_fx.sum()-100.0*press_cf/press)<1e-9
        assert np.allclose(press_sh_fx,press_sh_cf*(press_cf/press))
        r_drop_cf=float(drop_cf[i018]/drop_cf[i005])
        r_press_cf=float(press_sh_cf[i018]/press_sh_cf[i005])
        r_press_fx=float(press_sh_fx[i018]/press_sh_fx[i005])
        r_cook_cf=float(cook_cf[i018]/cook_cf[i005])
        for rv in (r_drop_cf,r_press_cf,r_press_fx,r_cook_cf):
            assert abs(rv-R_sse)<1e-9,(aname,rv,R_sse)
        def _lvl(cf,act,idx):
            return (f"{cf[idx]:.2f}%({cf[idx]-act[idx]:+.2f}pp,"
                    f"{100*(cf[idx]/act[idx]-1):+.2f}%)")
        def _lvlD(cf,act,idx):
            return (f"{cf[idx]:.4f}({cf[idx]-act[idx]:+.4f},"
                    f"{100*(cf[idx]/act[idx]-1):+.2f}%)")
        print(f"EQH5926 cost={cost:.4f} anchor={aname} h_common={hcf[i005]:.4f} "
              f"sum_h_cf={hcf.sum():.4f}(actual3.0000) "
              f"press_total_cf_over_actual={press_cf/press:.4f} "
              f"sse_total_unchanged=1 mse_unchanged=1 | "
              f"PRESS_share_recomputed018={_lvl(press_sh_cf,press_shares,i018)} "
              f"005={_lvl(press_sh_cf,press_shares,i005)} "
              f"pos018 {_pos5926(press_shares,i018)}->{_pos5926(press_sh_cf,i018)} "
              f"pos005 {_pos5926(press_shares,i005)}->{_pos5926(press_sh_cf,i005)} | "
              f"PRESS_share_fixed_total018={press_sh_fx[i018]:.2f}% "
              f"005={press_sh_fx[i005]:.2f}% sum_fixed={press_sh_fx.sum():.2f}% | "
              f"DROP_share018={_lvl(drop_cf,drop_shares,i018)} "
              f"005={_lvl(drop_cf,drop_shares,i005)} "
              f"pos018 {_pos5926(drop_shares,i018)}->{_pos5926(drop_cf,i018)} "
              f"pos005 {_pos5926(drop_shares,i005)}->{_pos5926(drop_cf,i005)} | "
              f"COOK_D018={_lvlD(cook_cf,cook,i018)} "
              f"005={_lvlD(cook_cf,cook,i005)} "
              f"pos018 {_pos5926(cook,i018)}->{_pos5926(cook_cf,i018)} "
              f"pos005 {_pos5926(cook,i005)}->{_pos5926(cook_cf,i005)} | "
              f"ratios018/005 drop={r_drop_cf:.3f} press_recomputed={r_press_cf:.3f} "
              f"press_fixed={r_press_fx:.3f} cook={r_cook_cf:.3f} all_eq_R_sse={R_sse:.3f} "
              f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
        eq5926[cost][aname]=dict(
            h_common=float(hcf[i005]),press_tot_ratio=press_cf/press,
            press018=float(press_sh_cf[i018]),press005=float(press_sh_cf[i005]),
            press018_fx=float(press_sh_fx[i018]),press005_fx=float(press_sh_fx[i005]),
            drop018=float(drop_cf[i018]),drop005=float(drop_cf[i005]),
            cook018=float(cook_cf[i018]),cook005=float(cook_cf[i005]),
            pos_press018=_pos5926(press_sh_cf,i018),pos_press005=_pos5926(press_sh_cf,i005),
            pos_drop018=_pos5926(drop_cf,i018),pos_drop005=_pos5926(drop_cf,i005),
            pos_cook018=_pos5926(cook_cf,i018),pos_cook005=_pos5926(cook_cf,i005))
    # contrast: ALL 20 at common h=0.15 (trace-preserving), e fixed
    h_all=np.full(20,0.15)
    press_num_all=(res2/(1.0-h_all))**2
    press_sh_all=100*press_num_all/press_num_all.sum()
    drop_all=100*(res2**2/(1.0-h_all))/sse
    cook_all=(res2**2/(3.0*mse))*(h_all/(1.0-h_all)**2)
    assert np.allclose(press_sh_all,shares)
    assert np.allclose(drop_all,shares/0.85)
    for vals in (press_sh_all,drop_all,cook_all):
        assert _pos5926(vals,i018)==_pos5926(shares,i018)
        assert _pos5926(vals,i005)==_pos5926(shares,i005)
        assert abs(float(vals[i018]/vals[i005])-R_sse)<1e-9
    print(f"ALL20EQ5926 cost={cost:.4f} h_common_all20=0.1500 sum_h={h_all.sum():.4f} "
          f"press_share_eq_sse_share018={press_sh_all[i018]:.2f}% "
          f"005={press_sh_all[i005]:.2f}% drop_share018={drop_all[i018]:.2f}% "
          f"005={drop_all[i005]:.2f}% cookD018={cook_all[i018]:.4f} "
          f"005={cook_all[i005]:.4f} pos018={_pos5926(shares,i018)} "
          f"pos005={_pos5926(shares,i005)}_all_metrics_eq_sse_rank "
          f"ratio018/005={R_sse:.3f} note=contrast_only_not_main_anchor "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    eq5926[cost]['actual']=dict(
        press018=float(press_shares[i018]),press005=float(press_shares[i005]),
        drop018=float(drop_shares[i018]),drop005=float(drop_shares[i005]),
        cook018=float(cook[i018]),cook005=float(cook[i005]),
        pos_press018=_pos5926(press_shares,i018),pos_press005=_pos5926(press_shares,i005),
        pos_drop018=_pos5926(drop_shares,i018),pos_drop005=_pos5926(drop_shares,i005),
        pos_cook018=_pos5926(cook,i018),pos_cook005=_pos5926(cook,i005),
        R_sse=R_sse,R_drop=R_drop,R_press=R_press,R_cook=R_cook,
        F_amp1=F_amp1,F_amp2=F_amp2,F_h=F_h,F_cook_h=F_cook_h,
        cook_amp_log_share=100*ln_amp2/ln_tot,cook_h_log_share=100*ln_h/ln_tot)
for aname in ('A_h018eqh005','B_h005eqh018','C_both_mean'):
    for key in ('press018','press005','cook018','cook005','press_tot_ratio'):
        vals=[eq5926[c][aname][key] for c in (0.0025,0.005,0.01)]
        print(f"CROSSCOST5926 anchor={aname} {key} costs_0.25/0.5/1pct="
              f"{vals[0]:.4f}/{vals[1]:.4f}/{vals[2]:.4f} "
              f"note=three_costs_share_draws_not_independent",flush=True)
print("NOTE5926 equal_h_counterfactual_composition_only_no_new_draws_"
      "no_new_params_no_threshold_scan_no_filter_no_pass; e_fixed_h_replaced_"
      "pure_algebra_not_realizable_ols_design_not_new_sample; "
      "main_press_total_recomputed_fixed_total_contrast_ratio_identical; "
      "sse_mse_unchanged_only_press_denominator_moves; "
      "ols_leverage_cook_descriptive_no_inference; pairing_by_seed_label_"
      "not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; "
      "rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5926 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5926')

# ---- 5931: level-difference composition among the 5926 A/B/C equal-h anchors ----
# No new draws/seeds/pools/parameters, no threshold scan, no filter: pure
# algebra recomputed from the same res5871/pool_gprod quantities as 5926.
# e fixed; A: h018:=h005, B: h005:=h018, C: both:=(h005+h018)/2, other 18
# unchanged. Main caliber PRESS total recomputed (shares sum to 100).
# For each cost and each anchor pair X-Y in {A-B, A-C, C-B} (h_X>h_Y always,
# h gaps: A-B=h005-h018, A-C=C-B=(h005-h018)/2), decompose the LEVEL gaps:
#  PRESS share s=100*num/total, num=e^2/(1-h)^2:
#    log: ln(sX/sY)=2*ln((1-hY)/(1-hX)) - ln(totalX/totalY)
#         (numerator amp term >0, denominator total term <0, partial offset)
#    pp Shapley (order-free): num_eff=.5*(numX-numY)*(1/totalX+1/totalY)*100
#         den_eff=.5*(numX+numY)*(1/totalX-1/totalY)*100, sum = sX-sY exactly.
#    total gap totalX-totalY comes only from 018+005 numerators (other 18
#    fixed): split into 018-side and 005-side contributions.
#  Cook D=e^2/(3*MSE)*g(h), g(h)=h/(1-h)^2 (no moving denominator):
#    log: ln(DX/DY)=ln(hX/hY)+2*ln((1-hY)/(1-hX)) (h term + amp^2 term).
# Identities asserted: within a pair, relative (%) PRESS and Cook gaps are
# identical for 018 and 005 (common h, common total), and absolute gaps obey
# gap018/gap005=R_sse (since level018=R_sse*level005 under every anchor).
# C-position: (C-B)/(A-B) for PRESS/Cook/total; asymmetry (A-C)/(C-B).
# Percentiles/levels only, no filter, no pass claim; Bonferroni 632 cap p=1.
EXP5931={0.0025:dict(R_sse=39.321,pressA018=44.5270,pressB018=41.7388,
                     pressC018=43.1081,cookA018=1.3418,cookB018=1.0440,
                     cookC018=1.1853,totA=1.0512,totB=0.9987,totC=1.0238),
         0.005:dict(R_sse=12.257,pressA018=43.6282,pressB018=40.8021,
                    pressC018=42.1896,cookA018=1.3543,cookB018=1.0416,
                    cookC018=1.1895,totA=1.0533,totB=0.9957,totC=1.0231),
         0.01:dict(R_sse=20.421,pressA018=47.8425,pressB018=46.4808,
                   pressC018=47.1567,cookA018=1.6700,cookB018=1.4946,
                   cookC018=1.5801,totA=1.0273,totB=0.9987,totC=1.0127)}
lvl5931={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    gen=np.array([r['pct'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    seg=g_q99-g_q95
    i005=SEEDS5866.index(58660005); i018=SEEDS5866.index(58660018)
    _b,res2,_r2,A2=_ols5906(gen,(g_q95,seg))
    sse=float(res2@res2); mse=sse/17.0
    hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    assert abs(hat.sum()-3.0)<1e-9
    shares=100*res2**2/sse
    R_sse=float(shares[i018]/shares[i005])
    e=EXP5931[cost]
    assert abs(round(R_sse,3)-e['R_sse'])<1e-9,(cost,R_sse)
    h_mean=float((hat[i005]+hat[i018])/2.0)
    hA=hat.copy(); hA[i018]=hat[i005]
    hB=hat.copy(); hB[i005]=hat[i018]
    hC=hat.copy(); hC[i005]=h_mean; hC[i018]=h_mean
    anch={'A':hA,'B':hB,'C':hC}
    press_act=float(((res2/(1.0-hat))**2).sum())
    lv={}
    for an,hcf in anch.items():
        assert hcf[i005]==hcf[i018]
        num=(res2/(1.0-hcf))**2; tot=float(num.sum())
        psh=100*num/tot
        cook=(res2**2/(3.0*mse))*(hcf/(1.0-hcf)**2)
        assert abs(psh.sum()-100.0)<1e-9
        assert abs(float(psh[i018]/psh[i005])-R_sse)<1e-9
        assert abs(float(cook[i018]/cook[i005])-R_sse)<1e-9
        lv[an]=dict(h=float(hcf[i005]),num=num,tot=tot,psh=psh,cook=cook,
                    tot_ratio=tot/press_act)
        # assert reproduction of 5926 stored levels
        key={'A':'A_h018eqh005','B':'B_h005eqh018','C':'C_both_mean'}[an]
        st=eq5926[cost][key]
        assert abs(float(psh[i018])-st['press018'])<1e-9
        assert abs(float(psh[i005])-st['press005'])<1e-9
        assert abs(float(cook[i018])-st['cook018'])<1e-9
        assert abs(float(cook[i005])-st['cook005'])<1e-9
        assert abs(tot/press_act-st['press_tot_ratio'])<1e-9
    assert abs(round(float(lv['A']['psh'][i018]),4)-e['pressA018'])<1e-9
    assert abs(round(float(lv['B']['psh'][i018]),4)-e['pressB018'])<1e-9
    assert abs(round(float(lv['C']['psh'][i018]),4)-e['pressC018'])<1e-9
    assert abs(round(float(lv['A']['cook'][i018]),4)-e['cookA018'])<1e-9
    assert abs(round(float(lv['B']['cook'][i018]),4)-e['cookB018'])<1e-9
    assert abs(round(float(lv['C']['cook'][i018]),4)-e['cookC018'])<1e-9
    assert abs(round(lv['A']['tot_ratio'],4)-e['totA'])<1e-9
    assert abs(round(lv['B']['tot_ratio'],4)-e['totB'])<1e-9
    assert abs(round(lv['C']['tot_ratio'],4)-e['totC'])<1e-9
    print(f"ASSERT5931_REPRO5926 cost={cost:.4f} R_sse={R_sse:.3f} "
          f"h005={hat[i005]:.4f} h018={hat[i018]:.4f} h_gap={hat[i005]-hat[i018]:.4f} "
          f"press018 A/B/C={lv['A']['psh'][i018]:.4f}/{lv['B']['psh'][i018]:.4f}/"
          f"{lv['C']['psh'][i018]:.4f} press005 A/B/C={lv['A']['psh'][i005]:.4f}/"
          f"{lv['B']['psh'][i005]:.4f}/{lv['C']['psh'][i005]:.4f} "
          f"cook018 A/B/C={lv['A']['cook'][i018]:.4f}/{lv['B']['cook'][i018]:.4f}/"
          f"{lv['C']['cook'][i018]:.4f} cook005 A/B/C={lv['A']['cook'][i005]:.4f}/"
          f"{lv['B']['cook'][i005]:.4f}/{lv['C']['cook'][i005]:.4f} "
          f"tot_ratio A/B/C={lv['A']['tot_ratio']:.4f}/{lv['B']['tot_ratio']:.4f}/"
          f"{lv['C']['tot_ratio']:.4f} bonf_trials=632 p_bonf_capped=1.0000 OK",
          flush=True)
    lvl5931[cost]={}
    for xn,yn in (('A','B'),('A','C'),('C','B')):
        X,Y=lv[xn],lv[yn]
        assert X['h']>Y['h']
        # PRESS log decomposition (same for 018/005 by construction)
        num_log=2.0*math.log((1.0-Y['h'])/(1.0-X['h']))
        den_log=-math.log(X['tot']/Y['tot'])
        p_log=num_log+den_log
        # Cook log decomposition
        h_log=math.log(X['h']/Y['h']); amp_log=num_log
        c_log=h_log+amp_log
        # total-gap side split (only 018+005 numerators move)
        dtot=X['tot']-Y['tot']
        d018=float(X['num'][i018]-Y['num'][i018])
        d005=float(X['num'][i005]-Y['num'][i005])
        assert abs(dtot-(d018+d005))<1e-9*max(1.0,abs(dtot))
        assert d018>0 and d005>0 and dtot>0
        assert abs(d018/d005-R_sse)<1e-9
        out={}
        for gname,idx in (('018',i018),('005',i005)):
            dp=float(X['psh'][idx]-Y['psh'][idx])
            rp=float(X['psh'][idx]/Y['psh'][idx]-1.0)
            assert abs(math.log1p(rp)-p_log)<1e-12
            num_eff=0.5*float(X['num'][idx]-Y['num'][idx])*(1.0/X['tot']+1.0/Y['tot'])*100
            den_eff=0.5*float(X['num'][idx]+Y['num'][idx])*(1.0/X['tot']-1.0/Y['tot'])*100
            assert abs(num_eff+den_eff-dp)<1e-9
            dc=float(X['cook'][idx]-Y['cook'][idx])
            rc=float(X['cook'][idx]/Y['cook'][idx]-1.0)
            assert abs(math.log1p(rc)-c_log)<1e-12
            out[gname]=dict(dp=dp,rp=rp,num_eff=num_eff,den_eff=den_eff,
                            dc=dc,rc=rc)
        # identities: equal relative gaps, absolute gap ratio = R_sse
        assert abs(out['018']['rp']-out['005']['rp'])<1e-12
        assert abs(out['018']['rc']-out['005']['rc'])<1e-12
        assert abs(out['018']['dp']/out['005']['dp']-R_sse)<1e-9
        assert abs(out['018']['dc']/out['005']['dc']-R_sse)<1e-9
        assert abs(out['018']['num_eff']/out['005']['num_eff']-R_sse)<1e-9
        assert abs(out['018']['den_eff']/out['005']['den_eff']-R_sse)<1e-9
        lvl5931[cost][xn+'-'+yn]=dict(
            h_gap=X['h']-Y['h'],dp018=out['018']['dp'],dp005=out['005']['dp'],
            rp=out['018']['rp'],num_log=num_log,den_log=den_log,p_log=p_log,
            num_eff018=out['018']['num_eff'],den_eff018=out['018']['den_eff'],
            num_eff005=out['005']['num_eff'],den_eff005=out['005']['den_eff'],
            dc018=out['018']['dc'],dc005=out['005']['dc'],rc=out['018']['rc'],
            h_log=h_log,amp_log=amp_log,c_log=c_log,
            dtot_pct_act=100*dtot/press_act,
            side018=100*d018/dtot,side005=100*d005/dtot)
        print(f"PAIR5931 cost={cost:.4f} pair={xn}-{yn} h_gap={X['h']-Y['h']:.4f} | "
              f"PRESS018 gap={out['018']['dp']:+.4f}pp ({100*out['018']['rp']:+.2f}%) "
              f"005 gap={out['005']['dp']:+.4f}pp ({100*out['005']['rp']:+.2f}%) "
              f"gap_ratio018/005={out['018']['dp']/out['005']['dp']:.3f}=R_sse | "
              f"PRESS log num_amp={num_log:+.4f}({100*num_log/p_log:.1f}%) "
              f"den_total={den_log:+.4f}({100*den_log/p_log:.1f}%) net={p_log:+.4f} | "
              f"PRESS Shapley pp 018 num={out['018']['num_eff']:+.4f} "
              f"den={out['018']['den_eff']:+.4f} 005 num={out['005']['num_eff']:+.4f} "
              f"den={out['005']['den_eff']:+.4f} | "
              f"total_gap={100*dtot/press_act:+.2f}%_of_actual_total "
              f"side018={100*d018/dtot:.2f}% side005={100*d005/dtot:.2f}% | "
              f"COOK018 gap={out['018']['dc']:+.4f} ({100*out['018']['rc']:+.2f}%) "
              f"005 gap={out['005']['dc']:+.4f} ({100*out['005']['rc']:+.2f}%) "
              f"gap_ratio018/005={out['018']['dc']/out['005']['dc']:.3f}=R_sse | "
              f"COOK log h={h_log:+.4f}({100*h_log/c_log:.1f}%) "
              f"amp2={amp_log:+.4f}({100*amp_log/c_log:.1f}%) net={c_log:+.4f} "
              f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # C position within A-B span and sub-gap asymmetry (equal h half-gaps)
    def _pos(key,idx,field):
        return float((lv['C'][field][idx]-lv['B'][field][idx])/
                     (lv['A'][field][idx]-lv['B'][field][idx]))
    pos_p018=_pos('p',i018,'psh'); pos_p005=_pos('p',i005,'psh')
    pos_c018=_pos('c',i018,'cook'); pos_c005=_pos('c',i005,'cook')
    pos_tot=float((lv['C']['tot']-lv['B']['tot'])/(lv['A']['tot']-lv['B']['tot']))
    assert abs(pos_p018-pos_p005)<1e-12 and abs(pos_c018-pos_c005)<1e-12
    asym_p=float((lv['A']['psh'][i018]-lv['C']['psh'][i018])/
                 (lv['C']['psh'][i018]-lv['B']['psh'][i018]))
    asym_c=float((lv['A']['cook'][i018]-lv['C']['cook'][i018])/
                 (lv['C']['cook'][i018]-lv['B']['cook'][i018]))
    lvl5931[cost]['Cpos']=dict(press=pos_p018,cook=pos_c018,tot=pos_tot,
                               asym_press=asym_p,asym_cook=asym_c)
    print(f"CPOS5931 cost={cost:.4f} C_position_in_AminusB press={100*pos_p018:.2f}% "
          f"(018=005) cook={100*pos_c018:.2f}% (018=005) total={100*pos_tot:.2f}% "
          f"h_position=50.00% | asymmetry (A-C)/(C-B) press={asym_p:.4f} "
          f"cook={asym_c:.4f} note=equal_h_half_gaps_level_subgaps_unequal_convexity_"
          f"plus_press_denominator bonf_trials=632 p_bonf_capped=1.0000",flush=True)
for pair in ('A-B','A-C','C-B'):
    for key in ('dp018','dp005','dc018','dc005'):
        vals=[lvl5931[c][pair][key] for c in (0.0025,0.005,0.01)]
        print(f"CROSSCOST5931 pair={pair} {key} costs_0.25/0.5/1pct="
              f"{vals[0]:+.4f}/{vals[1]:+.4f}/{vals[2]:+.4f} "
              f"note=three_costs_share_draws_not_independent",flush=True)
    for key in ('rp','rc'):
        vals=[100*lvl5931[c][pair][key] for c in (0.0025,0.005,0.01)]
        print(f"CROSSCOST5931 pair={pair} rel_{key}_pct costs_0.25/0.5/1pct="
              f"{vals[0]:+.2f}%/{vals[1]:+.2f}%/{vals[2]:+.2f}% "
              f"note=same_for_018_and_005_three_costs_share_draws",flush=True)
print("NOTE5931 anchor_level_difference_composition_only_no_new_draws_"
      "no_new_params_no_threshold_scan_no_filter_no_pass; e_fixed_h_replaced_"
      "pure_algebra_not_realizable_ols_design_not_new_sample; main_press_total_"
      "recomputed; press_gap_shapley_pp_and_log_num_vs_denominator; cook_gap_"
      "log_h_vs_amp2_no_moving_denominator; ols_leverage_cook_descriptive_no_"
      "inference; pairing_by_seed_label_not_common_random_numbers; "
      "bonf_632_not_recomputed_p_capped_1; rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5931 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5931')

# ---- 5936: why C-anchor position is below the h midpoint: composition ----
# No new draws/seeds/pools/parameters, no threshold scan, no filter: pure
# algebra on the same res5871/pool_gprod quantities and A/B/C anchors as
# 5926/5931 (e fixed; A: h018:=h005, B: h005:=h018, C: both:=mean, other
# 18 unchanged; PRESS total recomputed). h_B<h_C<h_A with EQUAL half-gaps,
# so h-position of C is exactly 50%; any level position !=50% is curvature.
# Definitions fixed in advance:
#  pos(f) = (f_C-f_B)/(f_A-f_B); dev_pp = 100*(pos-0.5);
#  asym(f) = (f_A-f_C)/(f_C-f_B) = (1-pos)/pos.
#  PRESS (018; 005 identical pos by R_sse scaling, asserted):
#   primary exact split via sub-gap Shapley pp of 5931:
#   dp_AC=N_AC+D_AC, dp_CB=N_CB+D_CB (N=numerator amp eff, D=denominator
#   total eff, D<0). pos-0.5 = -[(N_AC-N_CB)+(D_AC-D_CB)]/[2*(dp_AC+dp_CB)]
#   so contrib_num_pp=-100*(N_AC-N_CB)/(2*dp_AB),
#      contrib_den_pp=-100*(D_AC-D_CB)/(2*dp_AB), sum=dev_pp exactly.
#   N_AC>N_CB (amp convexity) => contrib_num<0; D_AC<D_CB<0 (denominator
#   offset stronger in upper half) => contrib_den>0 (partial cancel).
#   Counterfactual positions: pos_numonly=pos(num) [=pos(total), asserted,
#   total=const_other+M/(1-h)^2 so increments proportional];
#   pos_denonly=pos(1/total); pos_numShap=N_CB/(N_AC+N_CB),
#   pos_denShap=D_CB/(D_AC+D_CB), pos=wN*pos_numShap+wD*pos_denShap with
#   wN=(N_AC+N_CB)/dp_AB>1, wD=(D_AC+D_CB)/dp_AB<0.
#   Log-space: pos_log=p_log_CB/(p_log_AC+p_log_CB) and constituent
#   pos_numlog/pos_denlog with weights num_log_AB/p_log_AB (>1) and
#   den_log_AB/p_log_AB (<0); level-minus-log gap reported.
#  Cook D proportional to g(h)=h/(1-h)^2 (no moving denominator):
#   pos_amponly=pos(1/(1-h)^2)=pos_numonly; pos_honly=pos(h)=50% exactly;
#   amp-first split dev=(pos_amponly-50)+(pos_full-pos_amponly);
#   Shapley-over-pos (convention pos(const)=50%): shap_amp=
#   [(pos_amponly-50)+(pos_full-50)]/2, shap_h=[(50-50)+(pos_full-
#   pos_amponly)]/2, sum=dev. Log-space constituent positions
#   pos_hlog=h_log_CB/(h_log_AC+h_log_CB) (>50%: ln ratios shrink),
#   pos_amplog=amp_log_CB/(amp_log_AC+amp_log_CB) (<50%), weights
#   h_log_AB/c_log_AB and amp_log_AB/c_log_AB; level-minus-log gap.
# Percentiles/levels only, no filter, no pass claim; Bonferroni 632 cap p=1.
EXP5936={0.0025:dict(pos_press=49.11,pos_cook=47.44,pos_tot=47.83,
                     asym_press=1.0363,asym_cook=1.1080),
         0.005:dict(pos_press=49.10,pos_cook=47.28,pos_tot=47.69,
                    asym_press=1.0368,asym_cook=1.1149),
         0.01:dict(pos_press=49.64,pos_cook=48.76,pos_tot=48.93,
                   asym_press=1.0147,asym_cook=1.0511)}
cpos5936={}
for cost in (0.0025,0.005,0.01):
    rr=res5871[cost]; assert len(rr)==20
    assert [r['seed'] for r in rr]==SEEDS5866
    gen=np.array([r['pct'] for r in rr])
    gml=[np.log(gp)/58 for gp in pool_gprod[cost]]
    g_q95=np.array([float(np.percentile(v,95)) for v in gml])
    g_q99=np.array([float(np.percentile(v,99)) for v in gml])
    seg=g_q99-g_q95
    i005=SEEDS5866.index(58660005); i018=SEEDS5866.index(58660018)
    _b,res2,_r2,A2=_ols5906(gen,(g_q95,seg))
    sse=float(res2@res2); mse=sse/17.0
    hat=np.einsum('ij,jk,ik->i',A2,np.linalg.pinv(A2.T@A2),A2)
    assert abs(hat.sum()-3.0)<1e-9
    h_mean=float((hat[i005]+hat[i018])/2.0)
    hA=hat.copy(); hA[i018]=hat[i005]
    hB=hat.copy(); hB[i005]=hat[i018]
    hC=hat.copy(); hC[i005]=h_mean; hC[i018]=h_mean
    anch={'A':hA,'B':hB,'C':hC}
    lv={}
    for an,hcf in anch.items():
        assert hcf[i005]==hcf[i018]
        num=(res2/(1.0-hcf))**2; tot=float(num.sum())
        psh=100*num/tot
        cook=(res2**2/(3.0*mse))*(hcf/(1.0-hcf)**2)
        assert abs(psh.sum()-100.0)<1e-9
        lv[an]=dict(h=float(hcf[i005]),num=num,tot=tot,psh=psh,cook=cook)
        key={'A':'A_h018eqh005','B':'B_h005eqh018','C':'C_both_mean'}[an]
        st=eq5926[cost][key]
        assert abs(float(psh[i018])-st['press018'])<1e-9
        assert abs(float(cook[i018])-st['cook018'])<1e-9
    assert lv['B']['h']<lv['C']['h']<lv['A']['h']
    assert abs((lv['C']['h']-lv['B']['h'])-(lv['A']['h']-lv['C']['h']))<1e-15
    def _pos3(fB,fC,fA):
        return float((fC-fB)/(fA-fB))
    def _asym3(fB,fC,fA):
        return float((fA-fC)/(fC-fB))
    pos_press=_pos3(lv['B']['psh'][i018],lv['C']['psh'][i018],lv['A']['psh'][i018])
    pos_press005=_pos3(lv['B']['psh'][i005],lv['C']['psh'][i005],lv['A']['psh'][i005])
    pos_cook=_pos3(lv['B']['cook'][i018],lv['C']['cook'][i018],lv['A']['cook'][i018])
    pos_cook005=_pos3(lv['B']['cook'][i005],lv['C']['cook'][i005],lv['A']['cook'][i005])
    pos_tot=_pos3(lv['B']['tot'],lv['C']['tot'],lv['A']['tot'])
    assert abs(pos_press-pos_press005)<1e-12
    assert abs(pos_cook-pos_cook005)<1e-12
    # assert reproduction of 5931 stored Cpos and headline rounded values
    st5931=lvl5931[cost]['Cpos']
    assert abs(pos_press-st5931['press'])<1e-12
    assert abs(pos_cook-st5931['cook'])<1e-12
    assert abs(pos_tot-st5931['tot'])<1e-12
    e=EXP5936[cost]
    assert abs(round(100*pos_press,2)-e['pos_press'])<1e-9,(cost,pos_press)
    assert abs(round(100*pos_cook,2)-e['pos_cook'])<1e-9,(cost,pos_cook)
    assert abs(round(100*pos_tot,2)-e['pos_tot'])<1e-9,(cost,pos_tot)
    asym_press=_asym3(lv['B']['psh'][i018],lv['C']['psh'][i018],lv['A']['psh'][i018])
    asym_cook=_asym3(lv['B']['cook'][i018],lv['C']['cook'][i018],lv['A']['cook'][i018])
    assert abs(round(asym_press,4)-e['asym_press'])<1e-9
    assert abs(round(asym_cook,4)-e['asym_cook'])<1e-9
    assert abs(asym_press-(1-pos_press)/pos_press)<1e-12
    assert abs(asym_cook-(1-pos_cook)/pos_cook)<1e-12
    print(f"ASSERT5936_REPRO5931 cost={cost:.4f} h_B/C/A={lv['B']['h']:.4f}/"
          f"{lv['C']['h']:.4f}/{lv['A']['h']:.4f} h_position=50.00% "
          f"C_position press={100*pos_press:.2f}% cook={100*pos_cook:.2f}% "
          f"total={100*pos_tot:.2f}% asym press={asym_press:.4f} "
          f"cook={asym_cook:.4f} bonf_trials=632 p_bonf_capped=1.0000 OK",
          flush=True)
    # ---- PRESS composition ----
    pos_num=_pos3(lv['B']['num'][i018],lv['C']['num'][i018],lv['A']['num'][i018])
    assert abs(pos_num-pos_tot)<1e-12  # total increments proportional to num
    pos_denonly=_pos3(1.0/lv['B']['tot'],1.0/lv['C']['tot'],1.0/lv['A']['tot'])
    ac=lvl5931[cost]['A-C']; cb=lvl5931[cost]['C-B']; ab=lvl5931[cost]['A-B']
    N_AC,N_CB=ac['num_eff018'],cb['num_eff018']
    D_AC,D_CB=ac['den_eff018'],cb['den_eff018']
    dp_AC,dp_CB,dp_AB=ac['dp018'],cb['dp018'],ab['dp018']
    assert abs(N_AC+D_AC-dp_AC)<1e-9 and abs(N_CB+D_CB-dp_CB)<1e-9
    assert abs(dp_AC+dp_CB-dp_AB)<1e-9
    assert N_AC>N_CB>0 and D_AC<D_CB<0
    dev_press=100*(pos_press-0.5)
    contrib_num=-100*(N_AC-N_CB)/(2*dp_AB)
    contrib_den=-100*(D_AC-D_CB)/(2*dp_AB)
    assert abs(contrib_num+contrib_den-dev_press)<1e-9
    assert contrib_num<0 and contrib_den>0
    pos_numShap=N_CB/(N_AC+N_CB); pos_denShap=D_CB/(D_AC+D_CB)
    wN=(N_AC+N_CB)/dp_AB; wD=(D_AC+D_CB)/dp_AB
    assert abs(wN+wD-1.0)<1e-12
    assert abs(wN*pos_numShap+wD*pos_denShap-pos_press)<1e-12
    # log-space PRESS
    assert abs(ac['num_log']+cb['num_log']-ab['num_log'])<1e-12
    assert abs(ac['den_log']+cb['den_log']-ab['den_log'])<1e-12
    assert abs(ac['p_log']+cb['p_log']-ab['p_log'])<1e-12
    pos_log_press=cb['p_log']/ab['p_log']
    pos_numlog=cb['num_log']/ab['num_log']
    pos_denlog=cb['den_log']/ab['den_log']
    w_numlog=ab['num_log']/ab['p_log']; w_denlog=ab['den_log']/ab['p_log']
    assert abs(w_numlog*pos_numlog+w_denlog*pos_denlog-pos_log_press)<1e-12
    print(f"CPOS5936_PRESS cost={cost:.4f} pos={100*pos_press:.2f}% "
          f"dev={dev_press:+.2f}pp asym={asym_press:.4f} | "
          f"second_diff_pp contrib_num_amp={contrib_num:+.2f}pp "
          f"contrib_den_total={contrib_den:+.2f}pp sum={contrib_num+contrib_den:+.2f}pp "
          f"(N_AC/N_CB={N_AC:+.4f}/{N_CB:+.4f}pp D_AC/D_CB={D_AC:+.4f}/{D_CB:+.4f}pp "
          f"dp_AC/dp_CB/dp_AB={dp_AC:+.4f}/{dp_CB:+.4f}/{dp_AB:+.4f}pp) | "
          f"counterfactual pos_numonly={100*pos_num:.2f}% (=pos_total) "
          f"pos_denonly={100*pos_denonly:.2f}% pos_numShap={100*pos_numShap:.2f}% "
          f"pos_denShap={100*pos_denShap:.2f}% wN={wN:.4f} wD={wD:.4f} | "
          f"log pos_log={100*pos_log_press:.2f}% pos_numlog={100*pos_numlog:.2f}% "
          f"pos_denlog={100*pos_denlog:.2f}% w_numlog={w_numlog:.4f} "
          f"w_denlog={w_denlog:.4f} level_minus_log={100*(pos_press-pos_log_press):+.2f}pp "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    # ---- Cook composition ----
    pos_amp=pos_num  # 1/(1-h)^2 factor, same increments as numerator
    pos_honly=_pos3(lv['B']['h'],lv['C']['h'],lv['A']['h'])
    assert abs(pos_honly-0.5)<1e-15
    dev_cook=100*(pos_cook-0.5)
    amp_first=100*(pos_amp-0.5); extra_h=100*(pos_cook-pos_amp)
    assert abs(amp_first+extra_h-dev_cook)<1e-9
    shap_amp=(amp_first+dev_cook)/2.0; shap_h=extra_h/2.0
    assert abs(shap_amp+shap_h-dev_cook)<1e-9
    assert abs(ac['h_log']+cb['h_log']-ab['h_log'])<1e-12
    assert abs(ac['amp_log']+cb['amp_log']-ab['amp_log'])<1e-12
    assert abs(ac['c_log']+cb['c_log']-ab['c_log'])<1e-12
    pos_log_cook=cb['c_log']/ab['c_log']
    pos_hlog=cb['h_log']/ab['h_log']
    pos_amplog=cb['amp_log']/ab['amp_log']
    w_hlog=ab['h_log']/ab['c_log']; w_amplog=ab['amp_log']/ab['c_log']
    assert abs(w_hlog+w_amplog-1.0)<1e-12
    assert abs(w_hlog*pos_hlog+w_amplog*pos_amplog-pos_log_cook)<1e-12
    assert pos_hlog>0.5 and pos_amplog<0.5
    print(f"CPOS5936_COOK cost={cost:.4f} pos={100*pos_cook:.2f}% "
          f"dev={dev_cook:+.2f}pp asym={asym_cook:.4f} | "
          f"amp_first pos_amponly={100*pos_amp:.2f}% dev_amp={amp_first:+.2f}pp "
          f"extra_h={extra_h:+.2f}pp pos_honly=50.00% | "
          f"shapley_pos shap_amp2={shap_amp:+.2f}pp shap_h={shap_h:+.2f}pp "
          f"sum={shap_amp+shap_h:+.2f}pp | "
          f"log pos_log={100*pos_log_cook:.2f}% pos_hlog={100*pos_hlog:.2f}% "
          f"pos_amplog={100*pos_amplog:.2f}% w_hlog={w_hlog:.4f} "
          f"w_amplog={w_amplog:.4f} level_minus_log={100*(pos_cook-pos_log_cook):+.2f}pp "
          f"bonf_trials=632 p_bonf_capped=1.0000",flush=True)
    cpos5936[cost]=dict(pos_press=pos_press,pos_cook=pos_cook,pos_tot=pos_tot,
                        dev_press=dev_press,contrib_num=contrib_num,
                        contrib_den=contrib_den,pos_num=pos_num,
                        pos_denonly=pos_denonly,pos_numShap=pos_numShap,
                        pos_denShap=pos_denShap,wN=wN,wD=wD,
                        pos_log_press=pos_log_press,pos_numlog=pos_numlog,
                        pos_denlog=pos_denlog,dev_cook=dev_cook,
                        amp_first=amp_first,extra_h=extra_h,
                        shap_amp=shap_amp,shap_h=shap_h,
                        pos_log_cook=pos_log_cook,pos_hlog=pos_hlog,
                        pos_amplog=pos_amplog,w_hlog=w_hlog,w_amplog=w_amplog,
                        asym_press=asym_press,asym_cook=asym_cook)
for key in ('pos_press','pos_cook','pos_tot','pos_num','pos_denonly',
            'pos_numShap','pos_denShap','pos_log_press','pos_numlog',
            'pos_denlog','pos_log_cook','pos_hlog','pos_amplog'):
    vals=[100*cpos5936[c][key] for c in (0.0025,0.005,0.01)]
    print(f"CROSSCOST5936 {key}_pct costs_0.25/0.5/1pct="
          f"{vals[0]:.2f}%/{vals[1]:.2f}%/{vals[2]:.2f}% "
          f"note=three_costs_share_draws_not_independent",flush=True)
for key in ('dev_press','contrib_num','contrib_den','dev_cook','amp_first',
            'extra_h','shap_amp','shap_h'):
    vals=[cpos5936[c][key] for c in (0.0025,0.005,0.01)]
    print(f"CROSSCOST5936 {key}_pp costs_0.25/0.5/1pct="
          f"{vals[0]:+.2f}/{vals[1]:+.2f}/{vals[2]:+.2f} "
          f"note=three_costs_share_draws_not_independent",flush=True)
for key in ('asym_press','asym_cook','wN','wD','w_hlog','w_amplog'):
    vals=[cpos5936[c][key] for c in (0.0025,0.005,0.01)]
    print(f"CROSSCOST5936 {key} costs_0.25/0.5/1pct="
          f"{vals[0]:.4f}/{vals[1]:.4f}/{vals[2]:.4f} "
          f"note=three_costs_share_draws_not_independent",flush=True)
print("NOTE5936 C_position_below_midpoint_composition_only_no_new_draws_"
      "no_new_params_no_threshold_scan_no_filter_no_pass; e_fixed_h_replaced_"
      "pure_algebra_not_realizable_ols_design_not_new_sample; press_dev_exact_"
      "second_diff_shapley_num_convexity_vs_denominator_offset; cook_dev_"
      "amp2_first_plus_h_extra_and_shapley_pos_and_log_h_vs_amp2; "
      "ols_leverage_cook_descriptive_no_inference; pairing_by_seed_label_"
      "not_common_random_numbers; bonf_632_not_recomputed_p_capped_1; "
      "rolling_OOS_not_run",flush=True)
print(f'ELAPSED_SEC_TOTAL5936 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5936')
