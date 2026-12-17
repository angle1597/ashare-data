"""5836 632最远>180组top构成:5831高分位组12笔top3集中度与删top1-3后子乘积/分位,只报告不立过滤。复用5831引擎(5826/5821/5811/5816,5770口径),assert复现5826最远三组子乘积(@1% 1.0005/1.1221/1.1118,>180组12笔)与5831该组随机分位(A broad@1% 87.60等)后,按@1% logfac排序算top1/top2/top3集中度(log占比),删top1/删top1-2/删top1-3后剩余11/10/9笔子乘积三成本与同口径随机分位。随机复用5831引擎/种子/原抽样逐笔fac:A臂固定中位种子表剩余仓位连乘,B臂每rep抽30表之一并删该表自身topk后剩余仓位连乘(配对);broad/joint_elig双池,同入场日/同剩余笔数,1000次/臂。事后删top为构成诊断,非可交易过滤。
5811历史:5811 632删2024-02整月后21笔成交逐年子乘积/top3集中度与市场同期对照,只报告不立过滤。复用5806删月池与5801口径,锚点链assert后做逐年/top/同期EW分解。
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

def analyze(conv):
    subprods={}
    for cost in (0.0025,0.005,0.01):
        _,tr=basket(by_j,ms,cost,100.0,0.02)
        for x in tr:
            ev=gap_of[(x['date'],x['sym'])]
            x['gap']=ev[f'gap_{conv}']; x['grp']=ev[f'grp_{conv}']; x['nqual']=ev['nqual']
        logs=np.array([math.log(x['fac']) for x in tr]); tot=logs.sum(); pos=logs[logs>0].sum()
        prod_groups=1.0; subprods[cost]={}
        for g in GROUPS+('unknown',):
            idx=[k for k,x in enumerate(tr) if x['grp']==g]
            if not idx:
                print(f"GRP conv={conv} cost={cost:.4f} group={g} trades=0 subprod=NA",flush=True)
                subprods[cost][g]=None; continue
            sub=float(np.prod([tr[k]['fac'] for k in idx])); prod_groups*=sub; subprods[cost][g]=sub
            lg=logs[idx]; order=[idx[k] for k in np.argsort(-lg)]
            gpos=lg[lg>0].sum(); gtot=lg.sum(); top1=tr[order[0]]
            print(f"GRP conv={conv} cost={cost:.4f} group={g} trades={len(idx)} subprod={sub:.4f} logsum={gtot:+.4f} logshare_total_all={gtot/tot:+.4f} logshare_pos_all={gtot/pos:+.4f} n_pos={int((lg>0).sum())} n_neg={int((lg<0).sum())} pos_log_in_grp={gpos:.4f} top1={top1['date']}:{top1['sym']}:gap{top1['gap']}:r{top1['r']:+.4f}:fac{top1['fac']:.4f} top1_logshare_pos_in_grp={logs[order[0]]/gpos if gpos>0 else float('nan'):.4f} top3_logshare_pos_in_grp={logs[order[:min(3,len(order))]].sum()/gpos if gpos>0 else float('nan'):.4f} top3_n={min(3,len(order))} ew_win_prod={float(np.prod([ew_win[(tr[k]['date'],tr[k]['sym'])] for k in idx])):.4f} median_excess_r_minus_ew={np.median([tr[k]['r']-(ew_win[(tr[k]['date'],tr[k]['sym'])]-1) for k in idx]):+.4f} n_excess_pos={sum(1 for k in idx if tr[k]['r']>ew_win[(tr[k]['date'],tr[k]['sym'])]-1)}/{len(idx)} syms={','.join(tr[k]['date']+':'+tr[k]['sym']+':g'+str(tr[k]['gap']) for k in idx)}",flush=True)
            for rank,k in enumerate(order[:3],1):
                x=tr[k]
                print(f"GRP_TOP conv={conv} cost={cost:.4f} group={g} rank={rank} date={x['date']} sym={x['sym']} gap={x['gap']} nqual={x['nqual']} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac={x['fac']:.4f} logfac={logs[k]:+.4f} logshare_pos_in_grp={logs[k]/gpos if gpos>0 else float('nan'):.4f} logshare_pos_all={logs[k]/pos:.4f}",flush=True)
            bot=order[-1]; x=tr[bot]
            print(f"GRP_BOT conv={conv} cost={cost:.4f} group={g} date={x['date']} sym={x['sym']} gap={x['gap']} r={x['r']:+.4f} fac={x['fac']:.4f}",flush=True)
        term=float(np.prod([x['fac'] for x in tr]))
        assert abs(prod_groups-term)<1e-9,(conv,cost,prod_groups,term)
        print(f"GRP_PROD_CHECK conv={conv} cost={cost:.4f} prod_group_subprod={prod_groups:.4f} term_median_seed={term:.4f} term_med30_anchor={JOINT_ANCHOR[cost]:.4f} total_log={tot:+.4f} pos_log={pos:.4f} equal=True",flush=True)
        for g in GROUPS:
            subs=[]; ns=[]
            for sd in range(30):
                _,trsd=basket(by_j,sd,cost,100.0,0.02)
                sel=[x for x in trsd if gap_of[(x['date'],x['sym'])][f'grp_{conv}']==g]
                ns.append(len(sel)); subs.append(float(np.prod([x['fac'] for x in sel])) if sel else float('nan'))
            print(f"GRP_30SEED conv={conv} cost={cost:.4f} group={g} trades_min={min(ns)} trades_med={float(np.median(ns)):.0f} trades_max={max(ns)} subprod_min={np.nanmin(subs):.4f} subprod_med={np.nanmedian(subs):.4f} subprod_max={np.nanmax(subs):.4f}",flush=True)
    return subprods

sub_near=analyze('near')
# assert reproduce 5821 nearest subproducts (report.md values)
NEAR_ANCHOR={0.0025:(1.0428,1.2722,1.0995),0.005:(1.0259,1.2396,1.0893),0.01:(0.9927,1.1761,1.0691)}
for cost,vals in NEAR_ANCHOR.items():
    for g,v in zip(GROUPS,vals):
        assert abs(sub_near[cost][g]-v)<5e-5,(cost,g,sub_near[cost][g],v)
print('ASSERT 5821 nearest subproducts reproduce OK le90/91_180/gt180 @1pct=0.9927/1.1761/1.0691 @0.5pct=1.0259/1.2396/1.0893 @0.25pct=1.0428/1.2722/1.0995',flush=True)
sub_far=analyze('far')
FAR_ANCHOR={0.0025:(1.0284,1.1711,1.2111),0.005:(1.0190,1.1548,1.1771),0.01:(1.0005,1.1221,1.1118)}
for cost,vals in FAR_ANCHOR.items():
    for g,v in zip(GROUPS,vals):
        assert abs(sub_far[cost][g]-v)<5e-5,(cost,g,sub_far[cost][g],v)
print('ASSERT 5826 farthest subproducts reproduce OK le90/91_180/gt180 @1pct=1.0005/1.1221/1.1118 @0.5pct=1.0190/1.1548/1.1771 @0.25pct=1.0284/1.1711/1.2111',flush=True)
for cost in (0.0025,0.005,0.01):
    print(f"COMPARE cost={cost:.4f} near_le90={sub_near[cost]['le90']:.4f} far_le90={sub_far[cost]['le90'] if sub_far[cost]['le90'] is not None else float('nan'):.4f} near_91_180={sub_near[cost]['91_180']:.4f} far_91_180={sub_far[cost]['91_180'] if sub_far[cost]['91_180'] is not None else float('nan'):.4f} near_gt180={sub_near[cost]['gt180']:.4f} far_gt180={sub_far[cost]['gt180']:.4f} term_anchor={JOINT_ANCHOR[cost]:.4f}",flush=True)
_,tr=basket(by_j,ms,0.01,100.0,0.02)
for x in tr:
    ev=gap_of[(x['date'],x['sym'])]
    print(f"TRADE_GAP date={x['date']} sym={x['sym']} ex={days[x['ex']]} gap_nearest={ev['gap_near']} gap_farthest={ev['gap_far']} nqual={ev['nqual']} group_nearest={ev['grp_near']} group_farthest={ev['grp_far']} switched={ev['grp_near']!=ev['grp_far']} r={x['r']:+.4f} f={x['f']:.4f} frac={x['frac']:.4f} fac1pct={x['fac']:.4f} ew_win_fac={ew_win[(x['date'],x['sym'])]:.4f} excess={x['r']-(ew_win[(x['date'],x['sym'])]-1):+.4f}",flush=True)
not_traded=[ev for ev in pool_evs if (ev['date'],ev['sym']) not in tr_keys]
print(f"NOT_TRADED_MEDIAN_SEED n={len(not_traded)} evs={[(ev['date'],ev['sym'],ev['gap_near'],ev['gap_far'],ev['grp_near'],ev['grp_far'],round(ev['r'],4)) for ev in not_traded]} note=same_day_pick_or_overlap_blocked_in_median_sched",flush=True)

# ---- 5836: far gt180 (12 trades, median seed) top3 concentration + delete-top subproduct/percentile ----
# Ranking: by log fac at cost 1.0% (main caliber), asserted identical order at 0.25/0.5%.
# Concentration denominators: pos_log_in_grp (sum of positive logfac in group), net logsum of
# group, pos_log_all22. Deletion k=1/2/3 removes top1 / top1-2 / top1-3 (ex-post accounting,
# NOT a tradable filter); remaining subproduct = prod of remaining facs (chronological).
# Random: 5831 engine/seeds/draws reused exactly. Per-position random fac matrix is generated
# with the 5831 seed for far-gt180; k=0 product over all positions must assert-reproduce the
# 5831 percentiles (A broad@1% 87.60 etc.), and delete-k random product is the SAME draws
# multiplied over remaining positions only (same entry days / same remaining count, cap_before
# of remaining positions retained). A arm: fixed median-seed subset. B arm: each rep draws 1
# of 30 schedules (5831 alloc seeds), deletes THAT schedule's own top-k (ranked @1% within its
# far-gt180 subset, n=12-13), paired strat = that schedule's remaining subproduct.
def pool_mask(t,kind):
    o=O[t]
    broad=(main & np.isfinite(o) & (o>0) & (o<=100.0) & ~isST[t] & (Cf[t-1]>=3)
           & (o<1.095*Cf[t-1]) & np.isfinite(C[t]))
    if kind=='broad': return broad
    if kind=='joint_elig':
        return broad & np.isfinite(MCAP[t]) & (MCAP[t]>thr_q20(t)) & (100.0*amt20[t-1]>=5e7)
    raise ValueError(kind)

def sched_group_subset(sd,conv,g):
    out={}
    for cost in (0.0025,0.005,0.01):
        _,tr=basket(by_j,sd,cost,100.0,0.02)
        cap=1.0; sub=[]
        for x in tr:
            ev=gap_of[(x['date'],x['sym'])]
            if ev[f'grp_{conv}']==g:
                sub.append(dict(en=x['en'],date=x['date'],sym=x['sym'],cap_before=cap,fac=x['fac']))
            cap*=x['fac']
        out[cost]=sub
    assert [x['date'] for x in out[0.0025]]==[x['date'] for x in out[0.01]]
    return out

def run_random_positions(sub_by_cost,reps,seed,kind):
    """5831 run_random_group, but return per-position fac matrix (reps x n) per cost."""
    base=sub_by_cost[0.01]
    rng=np.random.default_rng(seed)
    picks=np.empty((reps,len(base)),dtype=int); pool_sizes=[]
    for c,x in enumerate(base):
        pool=np.where(pool_mask(x['en'],kind))[0]; pool_sizes.append(len(pool))
        assert len(pool)>=1
        picks[:,c]=pool[rng.integers(0,len(pool),size=reps)]
    out={}
    for cost in (0.0025,0.005,0.01):
        mat=np.empty((reps,len(base)))
        for c,x in enumerate(base):
            en=x['en']; ii=picks[:,c]; o=O[en,ii]
            sh=np.floor(CAP/(o*100))*100; f=sh*o/CAP
            cap_before=sub_by_cost[cost][c]['cap_before']
            intended=100.0*1e4*cap_before*f
            frac=np.minimum(1.0,0.02*100.0*AMT[en,ii]/np.where(intended>0,intended,np.inf))
            ex=np.minimum(_next[min(en+4,T-1),ii],min(en+64,T-1))
            gross=C[ex,ii]/o-1
            mat[:,c]=1+f*frac*(gross-cost)
        out[cost]=mat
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
    print(f"PCT {name} strat={ss} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} p90={np.percentile(rand,90):.4f} p99={np.percentile(rand,99):.4f} max={rand.max():.4f} n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.3f} cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={ph[0]:.2f}/{ph[1]:.2f}",flush=True)
    return pctile

REPS=1000
# assert far three-group trade counts (median seed) 4/6/12
far_counts={g:sum(1 for x in tr_ms if gap_of[(x['date'],x['sym'])]['grp_far']==g) for g in GROUPS}
assert far_counts=={'le90':4,'91_180':6,'gt180':12}, far_counts
print(f"ASSERT 5831 far groups trades le90/91_180/gt180=4/6/12 OK gt180_n=12 median_seed={ms}",flush=True)

SUBSETS={sd:sched_group_subset(sd,'far','gt180') for sd in range(30)}
base=SUBSETS[ms][0.01]
assert len(base)==12
capb=','.join(format(x['cap_before'],'.4f') for x in base)
print(f"GT180_DEF conv=far group=gt180 median_seed={ms} trades=12 entry_dates={','.join(x['date'] for x in base)} syms={','.join(x['sym'] for x in base)} strat_subprod_0.25pct={float(np.prod([x['fac'] for x in SUBSETS[ms][0.0025]])):.4f} strat_subprod_0.5pct={float(np.prod([x['fac'] for x in SUBSETS[ms][0.005]])):.4f} strat_subprod_1pct={float(np.prod([x['fac'] for x in base])):.4f} cap_before_1pct={capb} trades_30sched_min={min(len(SUBSETS[sd][0.01]) for sd in range(30))} max={max(len(SUBSETS[sd][0.01]) for sd in range(30))}",flush=True)

# ranking by logfac @1%; assert same order all costs; assert top3 identity vs 5831 GRP_TOP
def rank_idx(sub_by_cost):
    orders={}
    for cost in (0.0025,0.005,0.01):
        lg=np.array([math.log(x['fac']) for x in sub_by_cost[cost]])
        orders[cost]=list(np.argsort(-lg))
    assert orders[0.0025]==orders[0.005]==orders[0.01], orders
    return orders[0.01]
order=rank_idx(SUBSETS[ms])
top3_keys=[(base[i]['date'],base[i]['sym']) for i in order[:3]]
assert top3_keys==[('2022-04-22','sh600039'),('2023-08-28','sz000534'),('2025-03-13','sh603619')], top3_keys
print(f"ASSERT gt180 top3 @1pct logfac = 2022-04-22:sh600039 / 2023-08-28:sz000534 / 2025-03-13:sh603619, order identical at 0.25/0.5/1.0pct OK",flush=True)

# concentration + ranked list per cost
for cost in (0.0025,0.005,0.01):
    sub=SUBSETS[ms][cost]
    lg=np.array([math.log(x['fac']) for x in sub])
    pos=float(lg[lg>0].sum()); net=float(lg.sum())
    lg_all=np.array([math.log(x['fac']) for x in fac_by_cost[cost].values()])
    pos_all=float(lg_all[lg_all>0].sum())
    cum=np.cumsum(lg[order])
    print(f"CONC cost={cost:.4f} n=12 n_pos={int((lg>0).sum())} n_neg={int((lg<0).sum())} subprod={float(np.prod([x['fac'] for x in sub])):.4f} net_log={net:+.4f} pos_log_in_grp={pos:.4f} pos_log_all22={pos_all:.4f} "
          f"top1_log={lg[order[0]]:+.4f} top1_share_pos_in_grp={lg[order[0]]/pos:.4f} top1_share_net={lg[order[0]]/net:+.4f} "
          f"cumtop2_log={cum[1]:+.4f} cumtop2_share_pos_in_grp={cum[1]/pos:.4f} cumtop2_share_net={cum[1]/net:+.4f} "
          f"cumtop3_log={cum[2]:+.4f} cumtop3_share_pos_in_grp={cum[2]/pos:.4f} cumtop3_share_net={cum[2]/net:+.4f} cumtop3_share_pos_all22={cum[2]/pos_all:.4f} "
          f"rest9_log={net-cum[2]:+.4f} rest9_subprod={math.exp(net-cum[2]):.4f}",flush=True)
    for rank,i in enumerate(order,1):
        x=sub[i]; k=(x['date'],x['sym']); ev=gap_of[k]; tr=fac_by_cost[cost][k]
        print(f"RANK cost={cost:.4f} rank={rank} date={x['date']} sym={x['sym']} gap_far={ev['gap_far']} gap_near={ev['gap_near']} nqual={ev['nqual']} ex={days[tr['ex']]} r={tr['r']:+.4f} f={tr['f']:.4f} frac={tr['frac']:.4f} fac={x['fac']:.4f} logfac={lg[i]:+.4f} logshare_pos_in_grp={lg[i]/pos:+.4f} cum_logshare_pos_in_grp={cum[rank-1]/pos:+.4f} ew_win_fac={ew_win[k]:.4f} excess_r_minus_ew={tr['r']-(ew_win[k]-1):+.4f}",flush=True)

# group yearly / segment / weekly-t / trade-order drawdown (descriptive, median seed)
for cost in (0.0025,0.005,0.01):
    sub=SUBSETS[ms][cost]
    ys=[]
    for y in range(2021,2027):
        sel=[x['fac'] for x in sub if int(x['date'][:4])==y]
        ys.append(f"{y}:n{len(sel)}:{float(np.prod(sel)):.4f}" if sel else f"{y}:n0:NA")
    seg1=float(np.prod([x['fac'] for x in sub if int(x['date'][:4])<=2023]))
    seg2=float(np.prod([x['fac'] for x in sub if int(x['date'][:4])>=2024]))
    wk={}
    for x in sub:
        yy,ww,_=dt.date.fromisoformat(x['date']).isocalendar()
        wk[(yy,ww)]=wk.get((yy,ww),0.0)+math.log(x['fac'])
    xv=np.array(list(wk.values()))
    wt=float(xv.mean()/(xv.std(ddof=1)/math.sqrt(len(xv)))) if len(xv)>2 and xv.std(ddof=1)>0 else float('nan')
    eq=np.cumprod([x['fac'] for x in sub]); eq1=np.concatenate([[1.0],eq])
    dd=float(np.min(eq1/np.maximum.accumulate(eq1)-1))
    print(f"GT180_SPLIT cost={cost:.4f} yearly={' '.join(ys)} seg21-23={seg1:.4f} seg24-26={seg2:.4f} weeks={len(xv)} weekly_t={wt:+.2f} tradeorder_dd={dd:.4f} note=trade_order_subprod_equity_not_daily_mtm",flush=True)

# deletion strat subproducts (median seed), k=0..3
strat_del={}
for k in range(4):
    rem=sorted(set(range(12))-set(order[:k]))
    strat_del[k]={}
    for cost in (0.0025,0.005,0.01):
        sub=SUBSETS[ms][cost]
        strat=float(np.prod([sub[i]['fac'] for i in rem]))
        strat_del[k][cost]=strat
        lg=np.array([math.log(sub[i]['fac']) for i in rem])
        ew=float(np.prod([ew_win[(sub[i]['date'],sub[i]['sym'])] for i in rem]))
        print(f"DEL_STRAT arm=A_fixed_median del_top{k} remaining_n={len(rem)} cost={cost:.4f} subprod={strat:.4f} net_log={lg.sum():+.4f} n_pos={int((lg>0).sum())} n_neg={int((lg<0).sum())} ew_win_prod_remaining={ew:.4f} deleted={','.join(base[i]['date']+':'+base[i]['sym'] for i in order[:k]) if k else 'none'} remaining_dates={','.join(base[i]['date'] for i in rem)}",flush=True)
assert abs(strat_del[0][0.01]-1.1118)<5e-5 and abs(strat_del[0][0.005]-1.1771)<5e-5 and abs(strat_del[0][0.0025]-1.2111)<5e-5

# 5831 percentile anchors for far gt180 k=0: (kind, arm) -> {cost: pctile}
PCT_ANCHOR={('broad','A'):{0.0025:90.00,0.005:89.50,0.01:87.60},
            ('joint_elig','A'):{0.0025:91.90,0.005:91.70,0.01:91.50},
            ('broad','B'):{0.0025:90.50,0.005:90.30,0.01:89.40},
            ('joint_elig','B'):{0.0025:92.50,0.005:92.30,0.01:91.90}}
pct_store={}
# A arm: 5831 seeds far(ci=0) gt180(gi=2): broad 58312001, joint_elig 58312101
for ki,kind in enumerate(('broad','joint_elig')):
    seedA=58310000+0*10000+2*1000+ki*100+1
    mat,ps=run_random_positions(SUBSETS[ms],REPS,seedA,kind)
    print(f"RAND A_fixed_median conv=far group=gt180 kind={kind} reps={REPS} seed={seedA} trades=12 pool_size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)} note=same_draws_as_5831_delete_k_uses_remaining_positions_only",flush=True)
    for k in range(4):
        rem=sorted(set(range(12))-set(order[:k]))
        for c in (0.0025,0.005,0.01):
            rand=np.prod(mat[c][:,rem],axis=1)
            pct_store[('A',kind,k,c)]=pct_report(f"A_far_gt180_del_top{k}_rem{len(rem)}_{kind}_cost{c:.4f}",rand,strat_del[k][c])
    for c in (0.0025,0.005,0.01):
        assert abs(pct_store[('A',kind,0,c)]-PCT_ANCHOR[(kind,'A')][c])<1e-9,(kind,c,pct_store[('A',kind,0,c)])
    print(f"ASSERT 5831 A far_gt180 {kind} pctiles reproduce OK 0.25/0.5/1.0pct={PCT_ANCHOR[(kind,'A')][0.0025]:.2f}/{PCT_ANCHOR[(kind,'A')][0.005]:.2f}/{PCT_ANCHOR[(kind,'A')][0.01]:.2f}",flush=True)

# B arm: 5831 alloc seeds broad 58310201 / joint 58310202; per-schedule seed 58313000+ki*1000+sd
for ki,kind in enumerate(('broad','joint_elig')):
    seedB=58310201+ki
    alloc=np.random.default_rng(seedB).integers(0,30,size=REPS); counts=np.bincount(alloc,minlength=30)
    rand_del={k:{c:np.empty(REPS) for c in (0.0025,0.005,0.01)} for k in range(4)}
    strat_pair={k:{c:np.empty(REPS) for c in (0.0025,0.005,0.01)} for k in range(4)}
    ps_all=[]; ns_rep={k:[] for k in range(4)}; top_by_sd={}
    for sd in range(30):
        pos=np.where(alloc==sd)[0]
        sub_sd=SUBSETS[sd]; n_sd=len(sub_sd[0.01])
        ord_sd=rank_idx(sub_sd)
        top_by_sd[sd]=tuple((sub_sd[0.01][i]['date'],sub_sd[0.01][i]['sym']) for i in ord_sd[:3])
        if len(pos)==0: continue
        mat,ps2=run_random_positions(sub_sd,len(pos),58311000+0*100000+2*10000+ki*1000+sd,kind)
        for k in range(4):
            rem=sorted(set(range(n_sd))-set(ord_sd[:k]))
            for c in (0.0025,0.005,0.01):
                rand_del[k][c][pos]=np.prod(mat[c][:,rem],axis=1)
                strat_pair[k][c][pos]=float(np.prod([sub_sd[c][i]['fac'] for i in rem]))
            ns_rep[k]+=[len(rem)]*len(pos)
        ps_all+=ps2
    distinct_top3=len(set(top_by_sd.values()))
    print(f"RAND B_mixture conv=far group=gt180 kind={kind} reps={REPS} alloc_seed={seedB} alloc_counts_min={counts.min()} med={np.median(counts):.0f} max={counts.max()} pool_size_med={np.median(ps_all):.0f} distinct_top3_sets_30sched={distinct_top3} note=delete_each_schedule_own_topk_ranked_1pct_same_draws_as_5831",flush=True)
    for k in range(4):
        print(f"DEL_STRAT arm=B_mixture del_top{k} kind={kind} remaining_n_min={min(ns_rep[k])} med={float(np.median(ns_rep[k])):.0f} max={max(ns_rep[k])} strat_paired_med_0.25pct={np.median(strat_pair[k][0.0025]):.4f} strat_paired_med_0.5pct={np.median(strat_pair[k][0.005]):.4f} strat_paired_med_1pct={np.median(strat_pair[k][0.01]):.4f} strat_paired_min_1pct={strat_pair[k][0.01].min():.4f} strat_paired_max_1pct={strat_pair[k][0.01].max():.4f}",flush=True)
        for c in (0.0025,0.005,0.01):
            pct_store[('B',kind,k,c)]=pct_report(f"B_far_gt180_del_top{k}_{kind}_cost{c:.4f}_paired",rand_del[k][c],strat_pair[k][c])
    for c in (0.0025,0.005,0.01):
        assert abs(pct_store[('B',kind,0,c)]-PCT_ANCHOR[(kind,'B')][c])<1e-9,(kind,c,pct_store[('B',kind,0,c)])
    print(f"ASSERT 5831 B far_gt180 {kind} pctiles reproduce OK 0.25/0.5/1.0pct={PCT_ANCHOR[(kind,'B')][0.0025]:.2f}/{PCT_ANCHOR[(kind,'B')][0.005]:.2f}/{PCT_ANCHOR[(kind,'B')][0.01]:.2f}",flush=True)

for arm in ('A','B'):
    for kind in ('broad','joint_elig'):
        for c in (0.0025,0.005,0.01):
            print(f"PCT_DEL_SUMMARY arm={arm} kind={kind} cost={c:.4f} pctile_del0={pct_store[(arm,kind,0,c)]:.2f} pctile_del_top1={pct_store[(arm,kind,1,c)]:.2f} pctile_del_top1_2={pct_store[(arm,kind,2,c)]:.2f} pctile_del_top1_3={pct_store[(arm,kind,3,c)]:.2f} drop_del3_minus_del0_pp={pct_store[(arm,kind,3,c)]-pct_store[(arm,kind,0,c)]:+.2f} note=ex_post_deletion_constitution_diagnostic_not_filter_remaining_n_and_entry_days_change_with_k",flush=True)
print("NOTE 5836 concentration/deletion only, no filter/threshold/pass claim; ex-post delete-top is not tradable and remaining-n/entry-day sets change with k so percentiles across k are descriptive, not a significance ladder; raw p not multiple-testing corrected (2arm x 2pool x 3cost x 4k=48 percentiles incl k=0 anchors); 632 cumulative trials=632 (not recomputed); random pools include joint candidates themselves; gt180 n=12 median seed (12-13 over 30 sched, 2 distinct schedules) small sample unstable; EW proxy local mainboard equal-weight not index unverified; announce_date gap, open-arm deletion and rolling OOS unverified")
print("NOTE 5826 farthest qualifying bid gap only vs 5821 nearest, fixed task bins, no filter/threshold scan proposed; EW proxy local mainboard equal-weight not index unverified; rolling OOS unverified; 26 pool/22 trades small sample")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5836')
