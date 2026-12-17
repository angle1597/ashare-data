#!/usr/bin/env python3
"""5816 632删月后top3机制核查:5811 top3逐笔信号链/入场前20日量价/持仓窗vs主板等权/本地公告催化,只报告。复用5811引擎复现锚(删月21笔1.0381@1%等assert)后逐笔核查。
5770 548/632可成交性联合约束: 同5765口径四约束一并施加,只报脚本输出。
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

# ---- 5792: delete top1 (sz002168,2024-02-06) from 26 pool -> 25 pool, report only ----
def seq_term(trades,cost):
    cap=1.0; facs=[]; fracs=[]
    for x in trades:
        intended=100.0*1e4*cap*x['f']
        frac=min(1.0,0.02*100.0*AMT[x['en'],x['i']]/intended) if intended>0 else 0.0
        fac=1+x['f']*frac*(x['r']-cost); facs.append(fac); fracs.append(frac); cap*=fac
    return cap,facs,fracs
TOP_SYM='sz002168'; TOP_DATE='2024-02-06'
for cost in (0.0025,0.005,0.01):
    cap,tr=basket(by_j,ms,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs)
    j=[k for k,x in enumerate(tr) if x['sym']==TOP_SYM and x['date']==TOP_DATE]
    assert len(j)==1 and order[0]==j[0],(cost,j,order[:3])
    print(f"TOP1_CHECK cost={cost:.4f} sym={TOP_SYM} date={TOP_DATE} rank=1 fac={tr[j[0]]['fac']:.4f} logshare={logs[j[0]]/logs.sum():.4f} term={cap:.4f}",flush=True)
by_r=filt(by_j,lambda ev: not (ev['sym']==TOP_SYM and ev['date']==TOP_DATE))
assert pool_n(by_r)==25,(pool_n(by_r),)
print(f"REMAIN_POOL pool_n={pool_n(by_r)} entry_days={len(by_r)} deleted={TOP_SYM}@{TOP_DATE} orig_pool=26 orig_entry_days=24",flush=True)
for t in sorted(by_r):
    for ev in by_r[t]:
        print(f"REMAIN_EV date={ev['date']} sym={ev['sym']} r={ev['r']:+.4f} f={ev['f']:.4f} ex={days[ev['ex']]}",flush=True)
# schedule-deletion-only anchor (5787: 1.2056/1.1472/1.0381, 21 trades, no refill)
ANCHOR_DEL={0.0025:1.2056,0.005:1.1472,0.01:1.0381}
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_j,ms,cost,100.0,0.02)
    kept=[x for x in tr if not (x['sym']==TOP_SYM and x['date']==TOP_DATE)]
    cap,_,_=seq_term(kept,cost)
    print(f"SCHED_DEL_ONLY cost={cost:.4f} trades={len(kept)} term={cap:.4f} anchor5787={ANCHOR_DEL[cost]:.4f}",flush=True)
    assert abs(cap-ANCHOR_DEL[cost])<5e-5,(cost,cap)
print('ASSERT sched-del anchors 1.2056/1.1472/1.0381 reproduce 5787 OK',flush=True)
# remaining-pool re-basket 30 seeds (refill allowed: previously blocked/same-day events may enter)
terms_r={}; scheds_r={}
for cost in (0.0025,0.005,0.01):
    med_r_c=stats('632R25',f'JOINTminusTOP1_close_A100_r2_cost{cost:.4f}',by_r,cost,100.0,0.02,yearly=True)
    terms_r[cost]={}
    for sd in range(30):
        cap,tr=basket(by_r,sd,cost,100.0,0.02); terms_r[cost][sd]=cap
        if cost==0.01: scheds_r[sd]=tr
med_r={c:float(np.median(list(terms_r[c].values()))) for c in terms_r}
ms_r=int(np.argsort([terms_r[0.01][i] for i in range(30)])[15])
for c in (0.0025,0.005,0.01):
    v=np.array([terms_r[c][i] for i in range(30)])
    print(f"STRAT_R25 cost={c:.4f} med30={med_r[c]:.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} median_seed_cost1.0={ms_r} median_seed_term={terms_r[c][ms_r]:.4f} orig_med30={med[c]:.4f} delta_med={med_r[c]-med[c]:+.4f}",flush=True)
tr_r=scheds_r[ms_r]
print(f"SCHED_R25 median_seed={ms_r} trades={len(tr_r)} entry_days={len(set(x['en'] for x in tr_r))} first_entry={days[min(x['en'] for x in tr_r)]} last_entry={days[max(x['en'] for x in tr_r)]} distinct_schedules={len(set(tuple((x['en'],x['i']) for x in scheds_r[i]) for i in range(30)))} trades_30seeds_min={min(len(scheds_r[i]) for i in range(30))} med={np.median([len(scheds_r[i]) for i in range(30)]):.0f} max={max(len(scheds_r[i]) for i in range(30))}",flush=True)
orig_keys=set((x['en'],x['i']) for x in tr_ms); r_keys=set((x['en'],x['i']) for x in tr_r)
print(f"REFILL median_sched added_vs_orig_minus_top1={sorted((days[en],syms[i]) for en,i in r_keys-(orig_keys-{(day_idx[TOP_DATE],code_idx['002168'])}))} removed_beyond_top1={sorted((days[en],syms[i]) for en,i in (orig_keys-{(day_idx[TOP_DATE],code_idx['002168'])})-r_keys)}",flush=True)
# top3 concentration in remaining pool: median-seed schedule + 30-seed median shares
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_r,ms_r,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs)
    tot=logs.sum(); pos=logs[logs>0].sum()
    for rank,k in enumerate(order[:3],1):
        x=tr[k]
        print(f"TOP3_R25 cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logfac={logs[k]:.4f} logshare_total={logs[k]/tot if tot!=0 else float('nan'):.4f} logshare_pos={logs[k]/pos if pos>0 else float('nan'):.4f}",flush=True)
    cap_all=seq_term(tr,cost)[0]
    cap_d1=seq_term([x for kk,x in enumerate(tr) if kk!=order[0]],cost)[0]
    cap_d3=seq_term([x for kk,x in enumerate(tr) if kk not in set(order[:3].tolist())],cost)[0]
    print(f"CONC_R25 cost={cost:.4f} trades={len(tr)} term={cap_all:.4f} total_log={tot:.4f} pos_log={pos:.4f} top1_logshare_total={logs[order[0]]/tot:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top1_logshare_pos={logs[order[0]]/pos:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} term_del_newtop1={cap_d1:.4f} term_del_newtop3={cap_d3:.4f} n_pos={int((logs>0).sum())} n_neg={int((logs<0).sum())}",flush=True)
    sh1=[];sh3=[];sh1p=[];sh3p=[]
    for sd in range(30):
        _,trsd=basket(by_r,sd,cost,100.0,0.02)
        lg=np.array([math.log(x['fac']) for x in trsd]); o=np.argsort(-lg)
        if lg.sum()>0: sh1.append(lg[o[0]]/lg.sum()); sh3.append(lg[o[:3]].sum()/lg.sum())
        pp=lg[lg>0].sum()
        if pp>0: sh1p.append(lg[o[0]]/pp); sh3p.append(lg[o[:3]].sum()/pp)
    print(f"CONC_R25_30SEED cost={cost:.4f} top1_logshare_total_med={np.median(sh1):.4f} top3_logshare_total_med={np.median(sh3):.4f} top1_logshare_pos_med={np.median(sh1p):.4f} top3_logshare_pos_med={np.median(sh3p):.4f} n_seeds_total_log_pos={len(sh1)}",flush=True)
# original-pool top3 for comparison (median seed)
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_j,ms,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs); tot=logs.sum(); pos=logs[logs>0].sum()
    print(f"CONC_ORIG26 cost={cost:.4f} trades={len(tr)} term={seq_term(tr,cost)[0]:.4f} top1_logshare_total={logs[order[0]]/tot:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} top3={[(tr[k]['date'],tr[k]['sym']) for k in order[:3]]}",flush=True)

# ---- 5796: same-window two trades + market EW proxy + delete whole window ----
WIN_DATE='2024-02-06'; WIN_SYMS=('sz002168','sz000035')
win_evs=[ev for ev in [e for v in by_j.values() for e in v] if ev['date']==WIN_DATE]
assert sorted(e['sym'] for e in win_evs)==sorted(WIN_SYMS), win_evs
en=day_idx[WIN_DATE]
for ev in sorted(win_evs,key=lambda x:x['sym']):
    print(f"WIN_EV date={ev['date']} sym={ev['sym']} r={ev['r']:+.4f} f={ev['f']:.4f} ex={days[ev['ex']]} hold_days={ev['ex']-ev['en']+1}",flush=True)
# fac in actual schedules: 002168 in orig median, 000035 in delete-top1 median (refill)
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_j,ms,cost,100.0,0.02)
    x=[z for z in tr if z['sym']=='sz002168' and z['date']==WIN_DATE][0]
    logs=np.array([math.log(z['fac']) for z in tr])
    _,trr=basket(by_r,ms_r,cost,100.0,0.02)
    y=[z for z in trr if z['sym']=='sz000035' and z['date']==WIN_DATE][0]
    logsr=np.array([math.log(z['fac']) for z in trr])
    print(f"WIN_FAC cost={cost:.4f} sz002168_r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac_orig_sched={x['fac']:.4f} logshare_orig_total={math.log(x['fac'])/logs.sum():.4f} sz000035_r={y['r']:+.4f} f={y['f']:.4f} frac={y['frac']:.4f} fac_delTop1_sched={y['fac']:.4f} logshare_delTop1_total={math.log(y['fac'])/logsr.sum():.4f} note=two_never_coexist_single_stock_basket",flush=True)
# market EW proxy same window, 5793 caliber: daily mean R, main&traded[t]&traded[t-1]&~bad
mkt_ret=np.zeros(T); mkt_n=np.zeros(T,int)
for t in range(1,T):
    msk=main&traded[t]&traded[t-1]&~bad[t]
    mkt_n[t]=int(msk.sum()); mkt_ret[t]=float(np.mean(R[t,msk])) if msk.any() else 0.0
ex_win=max(e['ex'] for e in win_evs)
assert len(set(e['ex'] for e in win_evs))==1
for a,b,label in [(en,ex_win,'en_to_ex_incl_prevclose_base'),(en+1,ex_win,'enplus1_to_ex_close2close'),(en,en,'entry_day'),(en+1,en+4,'enplus1_to_target_ex')]:
    fac=float(np.prod(1+mkt_ret[a:b+1]))
    print(f"WIN_EW_PROXY {label} {days[a]}..{days[b]} fac={fac:.4f} ret={fac-1:+.4f} n_med={np.median(mkt_n[a:b+1]):.0f} daily_rets={','.join(f'{days[t]}:{mkt_ret[t]:+.4f}(n{mkt_n[t]})' for t in range(a,b+1))} note=5793_caliber_mainboard_EW_proxy_not_index_unverified",flush=True)
# cross-section open(en)->close(ex) mainboard distribution + ranks of the two
o=O[en]; cex=C[ex_win]
msk=main&np.isfinite(o)&(o>0)&np.isfinite(cex)&traded[en]
rets=np.full(N,np.nan); rets[msk]=cex[msk]/o[msk]-1
vals=rets[np.isfinite(rets)]
print(f"WIN_XSEC open_{WIN_DATE}_to_close_{days[ex_win]} n={len(vals)} mean={vals.mean():+.4f} median={np.median(vals):+.4f} p10={np.percentile(vals,10):+.4f} p90={np.percentile(vals,90):+.4f} share_pos={(vals>0).mean():.4f}",flush=True)
for ev in sorted(win_evs,key=lambda x:x['sym']):
    pct=float((vals<ev['r']).mean()*100)
    print(f"WIN_XSEC_RANK sym={ev['sym']} r={ev['r']:+.4f} pctile_vs_mainboard_open2ex={pct:.2f} excess_vs_xsec_mean={ev['r']-vals.mean():+.4f} excess_vs_xsec_median={ev['r']-np.median(vals):+.4f}",flush=True)
# also EW proxy full-window anchor for context (5793 term)
mkt_lvl=np.cumprod(1+mkt_ret); ew_eq=mkt_lvl[s:e+1]/mkt_lvl[s-1]
print(f"EW_PROXY_FULL term={ew_eq[-1]:.4f} n_med={np.median(mkt_n[s:e+1]):.0f} note=5793_caliber_not_index_unverified",flush=True)

# delete whole window: pool 26-2=24, rebasket 30 seeds (refill from previously blocked allowed)
by_w=filt(by_j,lambda ev: ev['date']!=WIN_DATE)
assert pool_n(by_w)==24 and len(by_w)==23,(pool_n(by_w),len(by_w))
print(f"DELWIN_POOL pool_n={pool_n(by_w)} entry_days={len(by_w)} deleted_date={WIN_DATE} deleted={','.join(WIN_SYMS)} orig_pool=26 orig_entry_days=24 delTop1_pool=25",flush=True)
terms_w={}; scheds_w={}
for cost in (0.0025,0.005,0.01):
    stats('632W24',f'JOINTminusWIN20240206_close_A100_r2_cost{cost:.4f}',by_w,cost,100.0,0.02,yearly=True)
    terms_w[cost]={}
    for sd in range(30):
        cap,tr=basket(by_w,sd,cost,100.0,0.02); terms_w[cost][sd]=cap
        if cost==0.01: scheds_w[sd]=tr
med_w={c:float(np.median(list(terms_w[c].values()))) for c in terms_w}
ms_w=int(np.argsort([terms_w[0.01][i] for i in range(30)])[15])
for c in (0.0025,0.005,0.01):
    v=np.array([terms_w[c][i] for i in range(30)])
    print(f"STRAT_W24 cost={c:.4f} med30={med_w[c]:.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} median_seed_cost1.0={ms_w} median_seed_term={terms_w[c][ms_w]:.4f} orig26_med={med[c]:.4f} delta_vs_orig={med_w[c]-med[c]:+.4f} logshare_window_vs_orig={(math.log(med[c])-math.log(med_w[c]))/math.log(med[c]):.4f} delTop1_25_med={med_r[c]:.4f} delta_vs_delTop1={med_w[c]-med_r[c]:+.4f} schedDelOnly21={ANCHOR_DEL[c]:.4f}",flush=True)
tr_w=scheds_w[ms_w]
print(f"SCHED_W24 median_seed={ms_w} trades={len(tr_w)} entry_days={len(set(x['en'] for x in tr_w))} first_entry={days[min(x['en'] for x in tr_w)]} last_entry={days[max(x['en'] for x in tr_w)]} distinct_schedules={len(set(tuple((x['en'],x['i']) for x in scheds_w[i]) for i in range(30)))} trades_30seeds_min={min(len(scheds_w[i]) for i in range(30))} med={np.median([len(scheds_w[i]) for i in range(30)]):.0f} max={max(len(scheds_w[i]) for i in range(30))}",flush=True)
w_keys=set((x['en'],x['i']) for x in tr_w)
print(f"REFILL_W24 added_vs_orig_minus_win={sorted((days[en2],syms[i]) for en2,i in w_keys-(orig_keys-{(en,code_idx['002168'])}))} removed_beyond_win_vs_orig={sorted((days[en2],syms[i]) for en2,i in (orig_keys-{(en,code_idx['002168'])})-w_keys)}",flush=True)
for x in tr_w:
    print(f"W24_TRADE date={x['date']} sym={x['sym']} r={x['r']:+.4f} ex={days[x['ex']]}",flush=True)
# top3 concentration delete-window pool
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_w,ms_w,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs); tot=logs.sum(); pos=logs[logs>0].sum()
    for rank,k in enumerate(order[:3],1):
        x=tr[k]
        print(f"TOP3_W24 cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logshare_total={logs[k]/tot:.4f} logshare_pos={logs[k]/pos:.4f}",flush=True)
    cap_d1=seq_term([x for kk,x in enumerate(tr) if kk!=order[0]],cost)[0]
    cap_d3=seq_term([x for kk,x in enumerate(tr) if kk not in set(order[:3].tolist())],cost)[0]
    print(f"CONC_W24 cost={cost:.4f} trades={len(tr)} term={seq_term(tr,cost)[0]:.4f} total_log={tot:.4f} pos_log={pos:.4f} top1_logshare_total={logs[order[0]]/tot:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top1_logshare_pos={logs[order[0]]/pos:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} term_del_newtop1_schedonly={cap_d1:.4f} term_del_newtop3_schedonly={cap_d3:.4f} n_pos={int((logs>0).sum())} n_neg={int((logs<0).sum())}",flush=True)

# refill-window context: 2024-02-08 candidates (blocked in orig by 02-06 holding)
for ev in sorted([e for v in by_j.values() for e in v if e['date']=='2024-02-08'],key=lambda x:x['sym']):
    print(f"REFILL_EV date={ev['date']} sym={ev['sym']} r={ev['r']:+.4f} f={ev['f']:.4f} ex={days[ev['ex']]}",flush=True)
en2=day_idx['2024-02-08']; ex2=day_idx['2024-02-22']
print(f"REFILL_EW_PROXY en_to_ex {days[en2]}..{days[ex2]} fac={float(np.prod(1+mkt_ret[en2:ex2+1])):.4f} ret={float(np.prod(1+mkt_ret[en2:ex2+1]))-1:+.4f} note=5793_caliber_not_index_unverified",flush=True)
o2=O[en2]; m2=main&np.isfinite(o2)&(o2>0)&np.isfinite(C[ex2])&traded[en2]
v2=(C[ex2][m2]/o2[m2]-1)
print(f"REFILL_XSEC open_{days[en2]}_to_close_{days[ex2]} n={len(v2)} mean={v2.mean():+.4f} median={np.median(v2):+.4f} share_pos={(v2>0).mean():.4f} sz002829_r=+0.2389 pctile={float((v2<0.2389).mean()*100):.2f} sz002627_r=+0.1032 pctile={float((v2<0.1032).mean()*100):.2f}",flush=True)
for c in (0.0025,0.005,0.01):
    from collections import Counter
    cnt=Counter(round(v,4) for v in terms_w[c].values())
    print(f"SEED_DIST_W24 cost={c:.4f} distinct_terms={dict(sorted(cnt.items()))}",flush=True)

# ---- 5801: new top3 / yearly composition after 02-06 delete, then delete 02-08 window ----
# 口径写清: 第一步=5796删2024-02-06整窗(池26->24,替补sz002829@02-08入中位表);
# 第二步=从该24笔池删去入场日2024-02-08的全部池事件(sz002829+sz002627两笔)得22笔池,30种子重跑篮子(允许替补,同5796池删口径;非成交表删笔不替补)。
assert abs(med_w[0.0025]-1.4878)<5e-5 and abs(med_w[0.005]-1.4130)<5e-5 and abs(med_w[0.01]-1.2734)<5e-5
print('ASSERT W24 anchors 1.4878/1.4130/1.2734 reproduce 5796 OK',flush=True)
print(f"POOL_YEAR_W24 "+' '.join(f"{y}:pool{sum(1 for v in by_w.values() for e in v if e['yr']==y)}/days{sum(1 for t in by_w if yrs[t]==y)}" for y in range(2021,2027)),flush=True)
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_w,ms_w,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs); tot=logs.sum(); pos=logs[logs>0].sum()
    assert tr[order[0]]['sym']=='sz002829' and tr[order[0]]['date']=='2024-02-08'
    for rank,k in enumerate(order[:3],1):
        x=tr[k]
        print(f"TOP3_5801_W24 cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} ex={days[x['ex']]} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logfac={logs[k]:.4f} logshare_total={logs[k]/tot:.4f} logshare_pos={logs[k]/pos:.4f}",flush=True)
    print(f"CONC_5801_W24 cost={cost:.4f} trades={len(tr)} term={seq_term(tr,cost)[0]:.4f} total_log={tot:.4f} pos_log={pos:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} n_pos={int((logs>0).sum())} n_neg={int((logs<0).sum())}",flush=True)
    for y in range(2021,2027):
        idx=[k for k,x in enumerate(tr) if x['yr']==y]
        sub=float(np.prod([tr[k]['fac'] for k in idx])) if idx else float('nan')
        lg=float(logs[idx].sum()) if idx else 0.0
        top=max(idx,key=lambda k:logs[k]) if idx else None
        print(f"YEAR_COMP_W24 cost={cost:.4f} year={y} trades={len(idx)} subprod={sub:.4f} logsum={lg:.4f} logshare_total={lg/tot:.4f} n_pos={int(sum(1 for k in idx if logs[k]>0))} n_neg={int(sum(1 for k in idx if logs[k]<0))} top={tr[top]['date']}:{tr[top]['sym']}:r{tr[top]['r']:+.4f}:fac{tr[top]['fac']:.4f} syms={','.join(tr[k]['sym'] for k in idx)}",flush=True)

DEL2_DATE='2024-02-08'
del2_evs=sorted([e for v in by_w.values() for e in v if e['date']==DEL2_DATE],key=lambda x:x['sym'])
assert [e['sym'] for e in del2_evs]==['sz002627','sz002829'], del2_evs
for ev in del2_evs:
    print(f"DEL2_EV date={ev['date']} sym={ev['sym']} r={ev['r']:+.4f} f={ev['f']:.4f} ex={days[ev['ex']]} note=pool_event_deleted_before_rebasket",flush=True)
by_w2=filt(by_w,lambda ev: ev['date']!=DEL2_DATE)
assert pool_n(by_w2)==22 and len(by_w2)==22,(pool_n(by_w2),len(by_w2))
print(f"DEL2_POOL pool_n={pool_n(by_w2)} entry_days={len(by_w2)} deleted_date={DEL2_DATE} deleted=sz002627,sz002829 from_W24_pool=24 orig26_pool=26 caliber=delete_entry_date_pool_events_then_rebasket_refill_allowed",flush=True)
print(f"POOL_YEAR_W22 "+' '.join(f"{y}:pool{sum(1 for v in by_w2.values() for e in v if e['yr']==y)}/days{sum(1 for t in by_w2 if yrs[t]==y)}" for y in range(2021,2027)),flush=True)
terms_w2={}; scheds_w2={}
for cost in (0.0025,0.005,0.01):
    stats('632W22',f'JOINTminus0206minus0208_close_A100_r2_cost{cost:.4f}',by_w2,cost,100.0,0.02,yearly=True)
    terms_w2[cost]={}
    for sd in range(30):
        cap,tr=basket(by_w2,sd,cost,100.0,0.02); terms_w2[cost][sd]=cap
        if cost==0.01: scheds_w2[sd]=tr
med_w2={c:float(np.median(list(terms_w2[c].values()))) for c in terms_w2}
ms_w2=int(np.argsort([terms_w2[0.01][i] for i in range(30)])[15])
for c in (0.0025,0.005,0.01):
    v=np.array([terms_w2[c][i] for i in range(30)])
    print(f"STRAT_W22 cost={c:.4f} med30={med_w2[c]:.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} median_seed_cost1.0={ms_w2} median_seed_term={terms_w2[c][ms_w2]:.4f} W24_med={med_w[c]:.4f} delta_vs_W24={med_w2[c]-med_w[c]:+.4f} orig26_med={med[c]:.4f} delta_vs_orig26={med_w2[c]-med[c]:+.4f} schedDelOnly21_anchor={ANCHOR_DEL[c]:.4f} delta_vs_schedDelOnly={med_w2[c]-ANCHOR_DEL[c]:+.4f}",flush=True)
    from collections import Counter
    cnt=Counter(round(float(x),4) for x in v)
    print(f"SEED_DIST_W22 cost={c:.4f} distinct_terms={dict(sorted(cnt.items()))}",flush=True)
tr_w2=scheds_w2[ms_w2]
print(f"SCHED_W22 median_seed={ms_w2} trades={len(tr_w2)} entry_days={len(set(x['en'] for x in tr_w2))} first_entry={days[min(x['en'] for x in tr_w2)]} last_entry={days[max(x['en'] for x in tr_w2)]} distinct_schedules={len(set(tuple((x['en'],x['i']) for x in scheds_w2[i]) for i in range(30)))} trades_30seeds_min={min(len(scheds_w2[i]) for i in range(30))} med={np.median([len(scheds_w2[i]) for i in range(30)]):.0f} max={max(len(scheds_w2[i]) for i in range(30))}",flush=True)
w2_keys=set((x['en'],x['i']) for x in tr_w2)
print(f"REFILL_W22 added_vs_W24_minus_sz002829={sorted((days[en2],syms[i]) for en2,i in w2_keys-(w_keys-{(day_idx[DEL2_DATE],code_idx['002829'])}))} removed_beyond_0208_vs_W24={sorted((days[en2],syms[i]) for en2,i in (w_keys-{(day_idx[DEL2_DATE],code_idx['002829'])})-w2_keys)}",flush=True)
for x in tr_w2:
    print(f"W22_TRADE date={x['date']} sym={x['sym']} r={x['r']:+.4f} ex={days[x['ex']]}",flush=True)
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_w2,ms_w2,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs); tot=logs.sum(); pos=logs[logs>0].sum()
    for rank,k in enumerate(order[:3],1):
        x=tr[k]
        print(f"TOP3_W22 cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} ex={days[x['ex']]} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logshare_total={logs[k]/tot:.4f} logshare_pos={logs[k]/pos:.4f}",flush=True)
    print(f"CONC_W22 cost={cost:.4f} trades={len(tr)} term={seq_term(tr,cost)[0]:.4f} total_log={tot:.4f} pos_log={pos:.4f} top1_logshare_total={logs[order[0]]/tot:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} n_pos={int((logs>0).sum())} n_neg={int((logs<0).sum())}",flush=True)
    for y in range(2021,2027):
        idx=[k for k,x in enumerate(tr) if x['yr']==y]
        sub=float(np.prod([tr[k]['fac'] for k in idx])) if idx else float('nan')
        lg=float(logs[idx].sum()) if idx else 0.0
        top=max(idx,key=lambda k:logs[k]) if idx else None
        print(f"YEAR_COMP_W22 cost={cost:.4f} year={y} trades={len(idx)} subprod={sub:.4f} logsum={lg:.4f} logshare_total={lg/tot:.4f} n_pos={int(sum(1 for k in idx if logs[k]>0))} n_neg={int(sum(1 for k in idx if logs[k]<0))} top={tr[top]['date']}:{tr[top]['sym']}:r{tr[top]['r']:+.4f}:fac{tr[top]['fac']:.4f} syms={','.join(tr[k]['sym'] for k in idx)}",flush=True)

# ---- 5806: delete ALL 2024-02 entry pool events from joint 26 pool + random percentile (5776 caliber) ----
# 口径: 删除对象=联合池(by_j,26笔)中入场日落在2024-02的全部池事件,删后30种子重跑篮子(允许替补,同5801池删口径)。
# 锚点链: 联合26 -> 删02-06整窗24(1.4878/1.4130/1.2734) -> 再删02-08得22(1.2056/1.1472/1.0381) 已在上方assert/输出;
# 本节从联合26直接删整月,核对与5801两步删池是否逐笔相同(即02月是否还有02-06/02-08之外的入场事件)。
assert abs(med_w2[0.0025]-1.2056)<5e-5 and abs(med_w2[0.005]-1.1472)<5e-5 and abs(med_w2[0.01]-1.0381)<5e-5
print('ASSERT 5801 chain anchors joint26/W24/W22(1.0381@1%) reproduced OK',flush=True)
feb_evs=sorted([e for v in by_j.values() for e in v if e['date'].startswith('2024-02')],key=lambda x:(x['date'],x['sym']))
print(f"FUNNEL_5806 stage_joint26 pool_n={pool_n(by_j)} entry_days={len(by_j)}",flush=True)
for ev in feb_evs:
    print(f"FEB_EV date={ev['date']} sym={ev['sym']} r={ev['r']:+.4f} f={ev['f']:.4f} ex={days[ev['ex']]}",flush=True)
print(f"FUNNEL_5806 feb2024_pool_events={len(feb_evs)} feb_entry_days={len(set(e['date'] for e in feb_evs))} feb_dates={sorted(set(e['date'] for e in feb_evs))}",flush=True)
by_feb=filt(by_j,lambda ev: not ev['date'].startswith('2024-02'))
print(f"FUNNEL_5806 stage_del_feb_all pool_n={pool_n(by_feb)} entry_days={len(by_feb)} deleted={len(feb_evs)}",flush=True)
print(f"FUNNEL_5806 chain joint26={pool_n(by_j)} del0206={pool_n(by_w)} del0206_0208={pool_n(by_w2)} del_feb_all={pool_n(by_feb)} extra_feb_beyond_0206_0208={len(feb_evs)-4}",flush=True)
feb_keys=set((e['en'],e['i']) for v in by_feb.values() for e in v)
w22_keys=set((e['en'],e['i']) for v in by_w2.values() for e in v)
print(f"POOL_EQ_5806 del_feb_all_equals_5801_W22={feb_keys==w22_keys} symdiff={sorted((days[a],syms[b]) for a,b in feb_keys^w22_keys)}",flush=True)
print(f"POOL_YEAR_FEBDEL "+' '.join(f"{y}:pool{sum(1 for v in by_feb.values() for e in v if e['yr']==y)}/days{sum(1 for t in by_feb if yrs[t]==y)}" for y in range(2021,2027)),flush=True)
terms_f={}; scheds_f={}
for cost in (0.0025,0.005,0.01):
    stats('632FEBDEL',f'JOINTminus202402all_close_A100_r2_cost{cost:.4f}',by_feb,cost,100.0,0.02,yearly=True)
    terms_f[cost]={}
    for sd in range(30):
        cap,tr=basket(by_feb,sd,cost,100.0,0.02); terms_f[cost][sd]=cap
        if cost==0.01: scheds_f[sd]=tr
med_f={c:float(np.median(list(terms_f[c].values()))) for c in terms_f}
ms_f=int(np.argsort([terms_f[0.01][i] for i in range(30)])[15])
for c in (0.0025,0.005,0.01):
    v=np.array([terms_f[c][i] for i in range(30)])
    print(f"STRAT_FEBDEL cost={c:.4f} med30={med_f[c]:.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} median_seed_cost1.0={ms_f} median_seed_term={terms_f[c][ms_f]:.4f} joint26_med={med[c]:.4f} delta_vs_joint26={med_f[c]-med[c]:+.4f} W24_del0206_med={med_w[c]:.4f} delta_vs_W24={med_f[c]-med_w[c]:+.4f} W22_5801_med={med_w2[c]:.4f} delta_vs_W22={med_f[c]-med_w2[c]:+.4f}",flush=True)
    from collections import Counter
    cnt=Counter(round(float(x),4) for x in v)
    print(f"SEED_DIST_FEBDEL cost={c:.4f} distinct_terms={dict(sorted(cnt.items()))}",flush=True)
tr_f=scheds_f[ms_f]
print(f"SCHED_FEBDEL median_seed={ms_f} trades={len(tr_f)} entry_days={len(set(x['en'] for x in tr_f))} entry_weeks={len(set(dt.date.fromisoformat(x['date']).isocalendar()[:2] for x in tr_f))} first_entry={days[min(x['en'] for x in tr_f)]} last_entry={days[max(x['en'] for x in tr_f)]} distinct_schedules={len(set(tuple((x['en'],x['i']) for x in scheds_f[i]) for i in range(30)))} trades_30seeds_min={min(len(scheds_f[i]) for i in range(30))} med={np.median([len(scheds_f[i]) for i in range(30)]):.0f} max={max(len(scheds_f[i]) for i in range(30))} feb_entries_in_sched={sum(1 for x in tr_f if x['date'].startswith('2024-02'))}",flush=True)
f_keys=set((x['en'],x['i']) for x in tr_f)
print(f"REFILL_FEBDEL added_vs_joint26_minus_febtop={sorted((days[a],syms[b]) for a,b in f_keys-(orig_keys-{(day_idx['2024-02-06'],code_idx['002168'])}))} removed_beyond_feb_vs_joint26={sorted((days[a],syms[b]) for a,b in (orig_keys-{(day_idx['2024-02-06'],code_idx['002168'])})-f_keys)} note=joint26_median_sched_only_held_sz002168_of_feb4",flush=True)
for x in tr_f:
    print(f"FEBDEL_TRADE date={x['date']} sym={x['sym']} r={x['r']:+.4f} ex={days[x['ex']]}",flush=True)
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_feb,ms_f,cost,100.0,0.02)
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs); tot=logs.sum(); pos=logs[logs>0].sum()
    for rank,k in enumerate(order[:3],1):
        x=tr[k]
        print(f"TOP3_FEBDEL cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} ex={days[x['ex']]} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logshare_total={logs[k]/tot:.4f} logshare_pos={logs[k]/pos:.4f}",flush=True)
    print(f"CONC_FEBDEL cost={cost:.4f} trades={len(tr)} term={seq_term(tr,cost)[0]:.4f} total_log={tot:.4f} pos_log={pos:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} n_pos={int((logs>0).sum())} n_neg={int((logs<0).sum())}",flush=True)
    for y in range(2021,2027):
        idx=[k for k,x in enumerate(tr) if x['yr']==y]
        sub=float(np.prod([tr[k]['fac'] for k in idx])) if idx else float('nan')
        print(f"YEAR_COMP_FEBDEL cost={cost:.4f} year={y} trades={len(idx)} subprod={sub:.4f} n_pos={int(sum(1 for k in idx if logs[k]>0))} n_neg={int(sum(1 for k in idx if logs[k]<0))} syms={','.join(tr[k]['sym'] for k in idx)}",flush=True)
# Feb-2024 market EW proxy (5793 caliber, already computed mkt_ret) for context
feb_days=[t for t in range(s,e+1) if days[t].startswith('2024-02')]
print(f"FEB_EW_PROXY {days[feb_days[0]]}..{days[feb_days[-1]]} ndays={len(feb_days)} fac={float(np.prod(1+mkt_ret[feb_days[0]:feb_days[-1]+1])):.4f} ret={float(np.prod(1+mkt_ret[feb_days[0]:feb_days[-1]+1]))-1:+.4f} n_med={np.median(mkt_n[feb_days[0]:feb_days[-1]+1]):.0f} note=5793_caliber_mainboard_EW_proxy_not_index_unverified",flush=True)


# ---- 5811: 21-trade yearly subproducts / top3 concentration / market same-period ----
# 口径: 对象=5806删2024-02整月后中位表21笔(distinct_schedules=1,30种子同表);逐年按入场年分组,
# 子乘积=年内fac连乘(三成本),连乘六年应=终值(assert);top按log(fac)降序;
# 市场同期=5793主板等权代理mkt_ret(本地构造、非指数、未核实): (a)日历年fac (b)每笔入场..离场窗fac连乘。
assert len(tr_f)==21 and med_f[0.01]==med_w2[0.01]
# calendar-year EW proxy
ew_year={}
for y in range(2021,2027):
    idx=[t for t in range(s,e+1) if yrs[t]==y]
    fac=float(np.prod(1+mkt_ret[idx[0]:idx[-1]+1])); ew_year[y]=fac
    print(f"EW_YEAR year={y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)} fac={fac:.4f} ret={fac-1:+.4f} n_med={np.median(mkt_n[idx[0]:idx[-1]+1]):.0f} note=5793_caliber_mainboard_EW_proxy_not_index_unverified partial={'2021_from_0104' if y==2021 else '2026_to_1130' if y==2026 else 'full'}",flush=True)
print(f"EW_YEAR_PROD fac={float(np.prod(list(ew_year.values()))):.4f} full_window_EW={ew_eq[-1]:.4f}",flush=True)
# per-trade EW window (en..ex inclusive, prev-close base for en day ret)
trade_ew=[]
for x in tr_f:
    fac=float(np.prod(1+mkt_ret[x['en']:x['ex']+1])); trade_ew.append(fac)
    print(f"TRADE_EW date={x['date']} sym={x['sym']} ex={days[x['ex']]} r={x['r']:+.4f} ew_win_fac={fac:.4f} ew_win_ret={fac-1:+.4f} excess_r_minus_ew={x['r']-(fac-1):+.4f}",flush=True)
print(f"TRADE_EW_ALL n={len(trade_ew)} prod_ew_win={float(np.prod(trade_ew)):.4f} median_excess={np.median([x['r']-(f-1) for x,f in zip(tr_f,trade_ew)]):+.4f} mean_excess={np.mean([x['r']-(f-1) for x,f in zip(tr_f,trade_ew)]):+.4f} n_excess_pos={sum(1 for x,f in zip(tr_f,trade_ew) if x['r']>f-1)}/{len(tr_f)} note=EW_fully_invested_each_window_vs_strategy_f_frac_cost_idle_cash_not_like_for_like",flush=True)
for y in range(2021,2027):
    idx=[k for k,x in enumerate(tr_f) if x['yr']==y]
    if idx:
        print(f"TRADE_EW_YEAR year={y} trades={len(idx)} prod_ew_win={float(np.prod([trade_ew[k] for k in idx])):.4f} median_excess={np.median([tr_f[k]['r']-(trade_ew[k]-1) for k in idx]):+.4f} n_excess_pos={sum(1 for k in idx if tr_f[k]['r']>trade_ew[k]-1)}/{len(idx)} ew_calendar_fac={ew_year[y]:.4f}",flush=True)
for cost in (0.0025,0.005,0.01):
    _,tr=basket(by_feb,ms_f,cost,100.0,0.02)
    assert [(x['date'],x['sym']) for x in tr]==[(x['date'],x['sym']) for x in tr_f]
    logs=np.array([math.log(x['fac']) for x in tr]); order=np.argsort(-logs); tot=logs.sum(); pos=logs[logs>0].sum(); neg=logs[logs<0].sum()
    term=seq_term(tr,cost)[0]
    # yearly
    cum=1.0; prod_years=1.0
    for y in range(2021,2027):
        idx=[k for k,x in enumerate(tr) if x['yr']==y]
        sub=float(np.prod([tr[k]['fac'] for k in idx])) if idx else 1.0
        prod_years*=sub; cum*=sub
        lg=float(logs[idx].sum()) if idx else 0.0
        top=max(idx,key=lambda k:logs[k]) if idx else None
        bot=min(idx,key=lambda k:logs[k]) if idx else None
        ew_win_y=float(np.prod([trade_ew[k] for k in idx])) if idx else float('nan')
        print(f"YEAR_5811 cost={cost:.4f} year={y} trades={len(idx)} subprod={sub:.4f} cumprod={cum:.4f} logsum={lg:+.4f} logshare_total={lg/tot:+.4f} logshare_pos={lg/pos:+.4f} n_pos={int(sum(1 for k in idx if logs[k]>0))} n_neg={int(sum(1 for k in idx if logs[k]<0))} best={tr[top]['date']}:{tr[top]['sym']}:r{tr[top]['r']:+.4f}:fac{tr[top]['fac']:.4f} worst={tr[bot]['date']}:{tr[bot]['sym']}:r{tr[bot]['r']:+.4f}:fac{tr[bot]['fac']:.4f} ew_calendar_fac={ew_year[y]:.4f} ew_tradewin_prod={ew_win_y:.4f} subprod_minus_ewcal={sub-ew_year[y]:+.4f} syms={','.join(tr[k]['sym'] for k in idx)}",flush=True)
    assert abs(prod_years-term)<1e-9,(cost,prod_years,term)
    print(f"YEAR_PROD_CHECK cost={cost:.4f} prod_yearly_subprod={prod_years:.4f} term={term:.4f} equal=True",flush=True)
    # segments
    for label,mask in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]:
        idx=[k for k,x in enumerate(tr) if mask(x['yr'])]
        print(f"SEG_5811 cost={cost:.4f} seg={label} trades={len(idx)} subprod={float(np.prod([tr[k]['fac'] for k in idx])):.4f} logshare_total={logs[idx].sum()/tot:+.4f} n_pos={int(sum(1 for k in idx if logs[k]>0))} n_neg={int(sum(1 for k in idx if logs[k]<0))}",flush=True)
    # top3 + bottom3 concentration
    for rank,k in enumerate(order[:3],1):
        x=tr[k]
        print(f"TOP3_5811 cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} ex={days[x['ex']]} yr={x['yr']} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logfac={logs[k]:+.4f} logshare_total={logs[k]/tot:.4f} logshare_pos={logs[k]/pos:.4f} ew_win_fac={trade_ew[k]:.4f} excess={x['r']-(trade_ew[k]-1):+.4f}",flush=True)
    for rank,k in enumerate(order[-3:][::-1],1):
        x=tr[k]
        print(f"BOT3_5811 cost={cost:.4f} rank_from_bottom={rank} date={x['date']} sym={x['sym']} ex={days[x['ex']]} yr={x['yr']} r={x['r']:+.4f} fac={x['fac']:.4f} logfac={logs[k]:+.4f} logshare_total={logs[k]/tot:.4f} ew_win_fac={trade_ew[k]:.4f} excess={x['r']-(trade_ew[k]-1):+.4f}",flush=True)
    cap_d1=seq_term([x for kk,x in enumerate(tr) if kk!=order[0]],cost)[0]
    cap_d3=seq_term([x for kk,x in enumerate(tr) if kk not in set(order[:3].tolist())],cost)[0]
    cap_rest_top3only=float(np.prod([tr[k]['fac'] for k in order[:3]]))
    print(f"CONC_5811 cost={cost:.4f} trades={len(tr)} term={term:.4f} total_log={tot:+.4f} pos_log={pos:.4f} neg_log={neg:.4f} n_pos={int((logs>0).sum())} n_neg={int((logs<0).sum())} top1_logshare_pos={logs[order[0]]/pos:.4f} top2cum_logshare_pos={logs[order[:2]].sum()/pos:.4f} top3_logshare_pos={logs[order[:3]].sum()/pos:.4f} top3_logshare_total={logs[order[:3]].sum()/tot:.4f} top3_years={','.join(str(tr[k]['yr']) for k in order[:3])} top3_subprod={cap_rest_top3only:.4f} term_del_top1_schedonly={cap_d1:.4f} term_del_top3_schedonly={cap_d3:.4f} note=del_schedonly_no_refill_capacity_recalc",flush=True)

# ---- 5816: top3 mechanism audit (signal chain / pre20 vol-price / hold vs EW / local ann) ----
# 对象=5811删月后21笔top3;只报告不立过滤;公告只查本地分类目录,不联网;查不到写未核实。
assert abs(med[0.0025]-1.4586)<5e-5 and abs(med[0.005]-1.3852)<5e-5 and abs(med[0.01]-1.2482)<5e-5
assert abs(med_f[0.0025]-1.2056)<5e-5 and abs(med_f[0.005]-1.1472)<5e-5 and abs(med_f[0.01]-1.0381)<5e-5
print('ASSERT_5816 anchors joint26=1.4586/1.3852/1.2482 delmonth21=1.2056/1.1472/1.0381@1% reproduced OK',flush=True)
TOP3_SPEC=[('sh600039','2022-04-22'),('sz000534','2023-08-28'),('sh600487','2026-11-05')]
_,tr_cost1=basket(by_feb,ms_f,0.01,100.0,0.02)
logs1=np.array([math.log(x['fac']) for x in tr_cost1]); ord1=np.argsort(-logs1)
assert [(tr_cost1[k]['sym'],tr_cost1[k]['date']) for k in ord1[:3]]==TOP3_SPEC, [(tr_cost1[k]['sym'],tr_cost1[k]['date']) for k in ord1[:3]]
print(f"TOP3_IDENTITY_5816 assert_ok={TOP3_SPEC} term@1%={seq_term(tr_cost1,0.01)[0]:.4f} trades={len(tr_cost1)}",flush=True)
# full local announcement table (same classified dir as script head ANN)
full_rows=[]
for fpath in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
    full_rows.append(pd.read_csv(fpath,dtype={'code':str}))
ann_full=pd.concat(full_rows,ignore_index=True)
ann_full['code']=ann_full.code.astype(str).str.zfill(6)
for c in ('announce_date','signal_date'): ann_full[c]=ann_full[c].astype(str).str[:10]
print(f"ANN_LOCAL dir={ANN} rows={len(ann_full)} cols={','.join(ann_full.columns)} years={sorted(ann_full.signal_date.str[:4].unique())}",flush=True)
def pctile(vals,x):
    v=np.asarray(vals,float); v=v[np.isfinite(v)]
    return float((v<x).mean()*100) if len(v) and np.isfinite(x) else float('nan')
for rank,(sym,entry) in enumerate(TOP3_SPEC,1):
    k=[j for j,x in enumerate(tr_f) if x['sym']==sym and x['date']==entry][0]
    x=tr_f[k]; en,ex,i=x['en'],x['ex'],x['i']; code=sym[-6:]
    facs={}
    for cost in (0.0025,0.005,0.01):
        _,trc=basket(by_feb,ms_f,cost,100.0,0.02); facs[cost]=trc[k]['fac']
    ew=trade_ew[k]
    print(f"\n=== TOP{rank}_5816 sym={sym} code={code} entry={entry} ex={days[ex]} hold_trading_days={ex-en+1} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={facs[0.0025]:.4f}/{facs[0.005]:.4f}/{facs[0.01]:.4f} ew_win_fac={ew:.4f} ew_win_ret={ew-1:+.4f} excess_r_minus_ew={x['r']-(ew-1):+.4f} logshare_pos@1%={logs1[k]/logs1[logs1>0].sum():.4f} ===",flush=True)
    # --- signal chain from local ann (same filters as 632 build) ---
    sub=ann_full[ann_full.code==code].sort_values(['signal_date','announce_date','title'])
    inc=sub[(sub.category=='increase')&(sub.stage=='plan')&(~sub.title.str.contains('终止|取消',na=False))&(sub.signal_date==entry)]
    print(f"SIGNAL_INC_PLAN n_match_signaldate_eq_entry={len(inc)}",flush=True)
    for _,row in inc.iterrows():
        print(f"  INC announce={row.announce_date} disclose_ts={row.disclose_ts} bucket={row.bucket} signal={row.signal_date} name={row['name']} category={row.category} stage={row.stage} title={row.title}",flush=True)
    if len(inc)==0: print('  INC 未核实:本地分类目录无signal_date=入场日的increase/plan行',flush=True)
    inc_any=sub[(sub.category=='increase')&(sub.signal_date>=str(dt.date.fromisoformat(entry)-dt.timedelta(days=10)))&(sub.signal_date<=str(dt.date.fromisoformat(entry)+dt.timedelta(days=10)))]
    for _,row in inc_any.iterrows():
        print(f"  INC_NEAR10D announce={row.announce_date} signal={row.signal_date} stage={row.stage} title={row.title}",flush=True)
    entry_d=dt.date.fromisoformat(entry)
    qual=[]
    for _,row in sub[(sub.category=='contract')&(sub.title.str.contains('中标',na=False))&(~sub.title.str.contains('终止|取消|候选人|预中标|拟中标',na=False))].iterrows():
        gap=(entry_d-dt.date.fromisoformat(row.signal_date)).days
        if 31<=gap<=365: qual.append((gap,row))
    qual.sort(key=lambda z:z[0])
    print(f"SIGNAL_CONTRACT_QUAL n_31_365d_before_entry={len(qual)} nearest_gap_days={qual[0][0] if qual else '未核实'} farthest_gap_days={qual[-1][0] if qual else '未核实'}",flush=True)
    for gap,row in qual:
        print(f"  CONTRACT gap_days={gap} announce={row.announce_date} signal={row.signal_date} name={row['name']} stage={row.stage} title={row.title}",flush=True)
    if not qual: print('  CONTRACT 未核实:本地分类目录无31-365日内合格中标行(与信号构建矛盾须明说)',flush=True)
    # all local ann around entry/hold and between nearest contract and entry (category counts)
    lo=str(entry_d-dt.timedelta(days=30)); hi=days[ex]
    win=sub[(sub.signal_date>=lo)&(sub.signal_date<=hi)]
    print(f"ANN_WIN entry-30d..ex {lo}..{hi} n={len(win)} by_category={win.category.value_counts().to_dict()}",flush=True)
    for _,row in win.iterrows():
        print(f"  ANN_WIN_ROW announce={row.announce_date} disclose_ts={row.disclose_ts} bucket={row.bucket} signal={row.signal_date} cat={row.category} stage={row.stage} title={row.title}",flush=True)
    if qual:
        c_lo=qual[0][1].signal_date
        between=sub[(sub.signal_date>c_lo)&(sub.signal_date<entry)]
        print(f"ANN_BETWEEN nearest_contract_signal={c_lo}..entry_excl n={len(between)} by_category={between.category.value_counts().to_dict()}",flush=True)
    # --- pre20 vol-price / position (Cf engine caliber) ---
    pre_close=Cf[en-1,i]; gap_open=O[en,i]/pre_close-1
    ret5=Cf[en-1,i]/Cf[en-6,i]-1; ret20=Cf[en-1,i]/Cf[en-21,i]-1; ret60=Cf[en-1,i]/Cf[en-61,i]-1
    w60=Cf[en-60:en,i]; lo60,hi60=np.nanmin(w60),np.nanmax(w60); pos60=(pre_close-lo60)/(hi60-lo60) if hi60>lo60 else np.nan
    vpre20=np.nanmean(V[en-20:en,i]); vpre5=np.nanmean(V[en-5:en,i]); vpre60=np.nanmean(V[en-60:en,i])
    amt_pre20=100.0*amt20[en-1,i]
    ew_pre20=float(np.prod(1+mkt_ret[en-20:en])); ew_pre5=float(np.prod(1+mkt_ret[en-5:en]))
    # cross-section percentiles at en-1 (main traded finite)
    msk=main&traded[en-1]
    xs_ret20=np.full(N,np.nan); xs_ret20[msk]=Cf[en-1,msk]/Cf[en-21,msk]-1
    xs_gap=np.full(N,np.nan); mg=main&traded[en]&np.isfinite(O[en])&(O[en]>0); xs_gap[mg]=O[en,mg]/Cf[en-1,mg]-1
    xs_hold=np.full(N,np.nan); mh=main&np.isfinite(O[en])&(O[en]>0)&np.isfinite(C[ex])&traded[en]; xs_hold[mh]=C[ex,mh]/O[en,mh]-1
    print(f"PRE20 pre_close={pre_close:.4f} open={O[en,i]:.4f} gap_open={gap_open:+.4f} gap_pctile_main={pctile(xs_gap,gap_open):.2f} ret5_pre={ret5:+.4f} ret20_pre={ret20:+.4f} ret20_pctile_main={pctile(xs_ret20,ret20):.2f} ret60_pre={ret60:+.4f} pos60_pre={pos60:.4f} lo60={lo60:.4f} hi60={hi60:.4f} dist_hi60={pre_close/hi60-1:+.4f} dist_lo60={pre_close/lo60-1:+.4f} lowcold_check pos60<=0.40:{bool(pos60<=0.40)} ret20<=0:{bool(ret20<=0)}",flush=True)
    print(f"PRE20_VOL v_mean5_pre={vpre5:.1f} v_mean20_pre={vpre20:.1f} v_mean60_pre={vpre60:.1f} vol_ratio_5v20={vpre5/vpre20:.4f} vol_ratio_20v60={vpre20/vpre60:.4f} amt20_pre_yi={amt_pre20/1e8:.4f} mcap_entry_yi={MCAP[en,i]/1e8:.2f} mcap_q20_yi={thr_q20(en)/1e8:.2f} ew_pre5_fac={ew_pre5:.4f} ew_pre20_fac={ew_pre20:.4f} stock_minus_ew_pre20={ret20-(ew_pre20-1):+.4f}",flush=True)
    print(f"PRE5_DAILY "+' '.join(f"{days[t]}:R{R[t,i]:+.4f},Vratio20={V[t,i]/vpre20:.3f}" for t in range(en-5,en)),flush=True)
    # --- hold path vs EW + xsec ---
    print(f"HOLD_XSEC open_to_ex n_main={int(np.isfinite(xs_hold).sum())} mean={np.nanmean(xs_hold):+.4f} median={np.nanmedian(xs_hold):+.4f} p90={np.nanpercentile(xs_hold,90):+.4f} share_pos={float(np.nanmean(xs_hold>0)):.4f} stock_r={x['r']:+.4f} pctile={pctile(xs_hold,x['r']):.2f} excess_vs_xsec_mean={x['r']-np.nanmean(xs_hold):+.4f} excess_vs_xsec_median={x['r']-np.nanmedian(xs_hold):+.4f}",flush=True)
    cum_ew=1.0
    for t in range(en,ex+1):
        cum_ew*=1+mkt_ret[t]
        print(f"  HOLD_DAY {days[t]} stock_close_vs_open={Cf[t,i]/O[en,i]-1:+.4f} stock_R={R[t,i]:+.4f} ew_daily={mkt_ret[t]:+.4f}(n{mkt_n[t]}) ew_cum_fac={cum_ew:.4f} Vratio_pre20={V[t,i]/vpre20:.3f} close={Cf[t,i]:.4f}",flush=True)
    print(f"HOLD_SUM entry_vol_ratio_pre20={V[en,i]/vpre20:.3f} hold_vol_mean_ratio_pre20={np.nanmean(V[en:ex+1,i])/vpre20:.3f} max_close_vs_open={np.nanmax(Cf[en:ex+1,i])/O[en,i]-1:+.4f} min_close_vs_open={np.nanmin(Cf[en:ex+1,i])/O[en,i]-1:+.4f} ew_win_fac_repro={cum_ew:.4f} assert_eq_trade_ew={abs(cum_ew-ew)<1e-12}",flush=True)
    assert abs(cum_ew-ew)<1e-12
print('NOTE_5816 mechanism audit only, no filter/threshold; ann=local classified titles only, amounts/identity of increaser/sector/fund-flow unverified unless in title; EW=5793 local mainboard proxy not index unverified; 3 trades ex-post top selection, no causal claim from n=3')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5816')
