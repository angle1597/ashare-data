#!/usr/bin/env python3
"""5770 548/632可成交性联合约束: 同5765口径四约束一并施加,只报脚本输出。
548=季报epsTTM负转正x低位冷票(hold5,基线篮子中位1.9259);632=中标后31-365日增持计划x低位冷票(hold5,1.5274)。
事件构建逐字复用548原脚本/4950(632复算)信号与build逻辑,不改冻结;基线锚assert复现才继续。
四约束(5765): ①微盘剔除=入场日elig_base(5765同定义)横截面市值20分位,候选市值<=线剔除,
 市值=Cf x fin_bs totalShare(pubDate<=当日PIT前向填充);②成交额A20=入场前一日止20日均成交额
 approx 100*amt20[en-1]>=5000万(>=1亿只作漏斗行);①②取交集同一笔只删一次,漏斗+交叠分解。
③容量=金额截断非剔除:单票顺序篮子,拟投入=A*运行资本*f(整手占比),实际占比=min(1,r*入场日成交额approx/拟投入),
 超限闲置现金0收益不调拨,离场不约束;A=100/500万,r=2%/5%(5751/5765档)。
④滑点只计一次两臂分开:close成本臂总成本1.0%(0.5冻结+0.5滑点,5750A类推);open滑点臂开盘x(1+0.5%)买+0.5%成本(5750B,548/632本为开盘买故为字面口径)。绝不叠加。
篮子:同入场日多事件随机取一(种子0-29),非重叠顺序复利(原引擎),过滤改变同日池与顺序即漏斗效应本身。
formal_pass=0:联合可成交性审计,不立过滤不扫阈值不报新过线;既有纸面候选定级不在本项改判,故不触发分半报过线流程。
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

# ---- 548 signal (verbatim) ----
finpd=pd.read_csv(DATA/'fin_bs.csv.gz',dtype={'code':str})
finpd=finpd.dropna(subset=['epsTTM','pubDate','statDate'])
finpd['statDate']=pd.to_datetime(finpd.statDate); finpd['pubDate']=pd.to_datetime(finpd.pubDate)
finpd=finpd.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
finpd['eps_prev']=finpd.groupby('code').epsTTM.shift(1)
mm=finpd[(finpd.statDate.dt.month.isin([3,6,9]))&(finpd.epsTTM>0)&(finpd.eps_prev<0)]
mm=mm.sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
mm=mm.assign(code6=mm.code.str[-6:],pub=mm.pubDate.dt.strftime('%Y-%m-%d'))
allr=mm[['code6','pub']].rename(columns={'code6':'code','pub':'signal_date'}).sort_values(['code','signal_date'])
keep=[]; last={}
for c,sd in zip(allr.code,allr.signal_date):
    dd=dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
sig548=inc.copy(); sig548[:s]=False; sig548[e+1:]=False
n_before548=int(sig548.sum()); sig548=pos60_lowcold(sig548,cf_pos=False)
print(f'548 FUNNEL qturn_raw={len(allr)} dedup={len(keep)} signal_before_lowcold={n_before548} signal={int(sig548.sum())} signal_days={int((sig548.sum(1)>0).sum())}',flush=True)
by548,sk548=build(sig548)
print(f'548 buyable={sum(len(v) for v in by548.values())} days={len(by548)} skips={sk548}',flush=True)

# ---- 632 signal (4950 verbatim) ----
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

for cand,by0,anchor in (('548',by548,1.9259),('632',by632,1.5274)):
    print(f'== {cand} funnel + ladder ==',flush=True)
    by_m=filt(by0,keep_mcap); by_a=filt(by0,keep_amt)
    by_j=filt(by0,lambda ev: keep_mcap(ev) and keep_amt(ev))
    by_j1=filt(by0,lambda ev: keep_mcap(ev) and keep_amt(ev,1e8))
    by_a1=filt(by0,lambda ev: keep_amt(ev,1e8))
    evs=[ev for v in by0.values() for ev in v]
    bp=sum(keep_mcap(ev) and keep_amt(ev) for ev in evs)
    omf=sum((not keep_mcap(ev)) and keep_amt(ev) for ev in evs)
    oaf=sum(keep_mcap(ev) and (not keep_amt(ev)) for ev in evs)
    bf=sum((not keep_mcap(ev)) and (not keep_amt(ev)) for ev in evs)
    mcaps=np.array([MCAP[ev['en'],ev['i']]/1e8 for ev in evs]); a20=np.array([100*amt20[ev['en']-1,ev['i']]/1e8 for ev in evs])
    print(f'POOL {cand} n={len(evs)} entry_days={len(by0)} mcap_yi_med={np.nanmedian(mcaps):.2f} mcap_nan={int(np.sum(~np.isfinite(mcaps)))} '
          f'thr_q20_yi_med={np.median([thr_q20(ev["en"])/1e8 for ev in evs]):.2f} a20_yi_med={np.median(a20):.4f} a20_yi_p90={np.percentile(a20,90):.4f}',flush=True)
    print(f'FUNNEL {cand} stage0_base n={pool_n(by0)} entry_days={len(by0)}',flush=True)
    print(f'FUNNEL {cand} stage1_+mcap5760A n={pool_n(by_m)} keep_vs_base={pool_n(by_m)/pool_n(by0):.4f} removed={pool_n(by0)-pool_n(by_m)} entry_days={len(by_m)}',flush=True)
    print(f'FUNNEL {cand} stage2_+amt5761A20_5000w n={pool_n(by_j)} keep_vs_stage1={(pool_n(by_j)/pool_n(by_m) if pool_n(by_m) else float("nan")):.4f} keep_vs_base={pool_n(by_j)/pool_n(by0):.4f} removed_at_stage2={pool_n(by_m)-pool_n(by_j)} entry_days={len(by_j)}',flush=True)
    print(f'FUNNEL {cand} alt_order_amt_first n={pool_n(by_a)} keep_vs_base={pool_n(by_a)/pool_n(by0):.4f} then_mcap_n={pool_n(by_j)} removed_at_mcap={pool_n(by_a)-pool_n(by_j)}',flush=True)
    print(f'OVERLAP {cand} both_pass={bp} only_mcap_fail={omf} only_amt_fail={oaf} both_fail={bf} sum={bp+omf+oaf+bf}',flush=True)
    print(f'FUNNEL {cand} amt_1e8_alone n={pool_n(by_a1)} amt_1e8_joint n={pool_n(by_j1)}',flush=True)
    print(f'PARITY_JOINT {cand} odd={sum(1 for v in by_j.values() for ev in v if int(ev["sym"][-1])%2==1)} even={sum(1 for v in by_j.values() for ev in v if int(ev["sym"][-1])%2==0)} (计数only,不作分半过线判定)',flush=True)
    assert bp==pool_n(by_j) and bp+omf+oaf+bf==pool_n(by0)
    a0=stats(cand,'ANCHOR_base_cost0.5',by0,0.005)
    assert abs(a0-anchor)<5e-5, f'{cand} anchor {a0} != {anchor} STOP'
    print(f'ASSERT {cand} baseline anchor {anchor} reproduced OK',flush=True)
    stats(cand,'ANCHOR_mcap_only',by_m,0.005)
    stats(cand,'ANCHOR_amt_only5000w',by_a,0.005)
    stats(cand,'ANCHOR_cap_only_A500_r2',by0,0.005,500.0,0.02)
    stats(cand,'ANCHOR_cap_only_A500_r5',by0,0.005,500.0,0.05)
    stats(cand,'ANCHOR_slip_only_open0.5+cost0.5',by0,0.005,slip_open=0.005)
    stats(cand,'ANCHOR_cost_only1.0',by0,0.01)
    stats(cand,'L2_+mcap+amt5000w',by_j,0.005,yearly=True)
    stats(cand,'L3_+cap_A100_r2',by_j,0.005,100.0,0.02)
    stats(cand,'L3b_+cap_A500_r2',by_j,0.005,500.0,0.02)
    stats(cand,'L4_close_+slip_as_cost_total1.0_A100_r2',by_j,0.01,100.0,0.02,yearly=True)
    stats(cand,'L4b_close_+slip_as_cost_total1.0_A500_r2',by_j,0.01,500.0,0.02)
    stats(cand,'L4open_open_slip0.5+cost0.5_A100_r2',by_j,0.005,100.0,0.02,slip_open=0.005,yearly=True)
    stats(cand,'L4open_b_A500_r2',by_j,0.005,500.0,0.02,slip_open=0.005)
    print(f'== {cand} joint grid capacity x friction ==',flush=True)
    for A_wan in (100.0,500.0):
        for r in (0.02,0.05):
            for cost in (0.0025,0.005,0.01,0.015):
                stats(cand,f'JOINT_close_A{int(A_wan)}_r{int(r*100)}_cost{cost:.4f}',by_j,cost,A_wan,r)
            stats(cand,f'JOINT_open_A{int(A_wan)}_r{int(r*100)}_slip0.005+cost0.005',by_j,0.005,A_wan,r,slip_open=0.005)
print('TRIALS this_item_new_params=0 (四约束档位全沿5765/5760/5761/5751/5750,无新扫参) cumulative_548=548 cumulative_632=632')
print(f'ELAPSED_SEC {time.time()-t0:.1f}',flush=True)
print('formal_pass=0')
print('DONE 5770')
