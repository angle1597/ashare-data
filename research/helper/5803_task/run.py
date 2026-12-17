#!/usr/bin/env python3
"""5803 三候选合并删2022后块自助分位: 5798块长敏感性(循环块4/8/13/26周,
B=20000, 每块长rng种子5803重置=common starts)三成本分位 + 活跃周限定随机对照
(活跃=保留253周中任一袖套周log收益abs>1e-12, 逐种子集合; 主口径A计数匹配:
从该种子活跃周的代理周log收益中有放回抽K=活跃周数周, B=20000/种子, 种子5813;
敏感性B池限定同horizon: 同池抽253周, 种子5814; 三成本共用抽样)。只报分位不立组合。
以下5798全文逻辑逐字保留, 文末BOOT5803段为本项新增。
--- 5798原文头 ---
5798 三候选合并删2022后随机对照: 复用5793合并口径(周再平衡各1/3,
删2022周后253周终值@1%中位1.1270/等权代理删后1.4411, 脚本内assert),
报合并删后终值在等权代理保留周收益随机抽周分布中的分位(三成本)+代理自身分位+差值。
预设方法(运行前固定, 不扫): 主口径 iid 有放回抽周 -- 从主板等权代理保留253周
周log收益中有放回抽253周, B=10000, rng种子5798, 终值=exp(抽样周log收益和);
三成本与代理共用同一组抽样(common random numbers); 分位定义=
(#(null<obs)+0.5*#(null==obs))/B*100。敏感性: 循环块自助 block=4周,
B=10000, 种子5799, 64块拼接截断至253周, 其余同主口径。只报分位不立组合。
以下5793全文逻辑逐字保留, 文末RAND5798段为本项新增。
--- 5793原文头 ---
5793 三候选合并等权删2022周后: 复用5785合并口径(周再平衡各1/3,
终值@1%中位1.4299, 脚本内assert), 删2022周后报终值/相关/回撤。
只报告不立组合规则, formal_pass=0。5785全文逻辑逐字保留(锚/重叠/相关/合并/对照),
文末新增EX2022段。删2022周定义: ISO周的周末日(该周最后交易日)落在2022年者删除
(50周, 保留253周; 春节/国庆整周无交易日本无周末点); 终值=保留周log收益和的exp(逐种子, =全窗终值/2022年内子乘积,
脚本assert); 相关=保留周上重算all/union/both三口径Pearson(30种子同号配对);
回撤主口径=删2022年全部交易日后拼接的逐日权益(2023年后权益除以2022子乘积,
与5785逐日回撤可比), 另报保留周末权益回撤作对照。事后删年是集中度诊断, 非新规则。
数据加载/信号/引擎逐字复用 5778(62)/5775(548)/5776(632) 脚本逻辑, SHA门+v2面板。
定义:
- 周收益: 每候选逐日盯市权益(62 run_joint eq; 548/632 daily_dd 同式 eq, 成本离场日计)
  按 ISO 周末(该周最后交易日)取 log(eq周末/eq上周末), 全窗周序列, 空仓周=0 不删。
  相关三口径: all=全窗周; union=两候选任一非零周(主口径, 另一方零收益照计);
  both=两候选均非零周(小样本敏感性)。Pearson。
- 合并等权: 三袖套周初再平衡至各1/3, 周内权重漂移, 周收益=三袖套周简单收益均值,
  逐日权益同式构造; 每袖套容量截断仍按各自 A=100万 r=2% 计算(合并隐含总规模300万,
  同股双持不轧差, 再平衡无额外成本) -- 描述性合并, 非组合规则。
- 成交级配对: 三候选种子号相同者配对(各自rng独立, 配对仅为Monte Carlo耦合定义),
  报30配对中位/p10/p90, 不挑种子。成本三列=总成本0.25%/0.5%/1%(close臂, 滑点只在1%列并入一次)。
"""
import bisect, csv, datetime as dt, glob, gzip, hashlib, math, pathlib, time
from collections import defaultdict
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0=time.time()
W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
ANN=str(W/"goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
CAP=10000.0; COSTS=(0.0025,0.005,0.01)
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

# ---- shared elig/amt20/MCAP (5765/5775/5778 verbatim calibers) ----
main=np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<= -0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig_base=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
elig_np=main&traded&(nhist>=120)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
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
def keep_mcap_ti(t,i): return bool(np.isfinite(MCAP[t,i]) and MCAP[t,i]>thr_q20(t))
def keep_amt_ti(t,i,thr=5e7): return bool(100.0*amt20[t-1,i]>=thr)

# ================= 62 (5778 verbatim) =================
def pct(x,elig):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig&(pct(r20,elig)>0.6)&(pct(amt20,elig)<=0.2)&(pct(off60,elig)<=0.2)
mask_base=make_mask(elig_base)
P_coarse=np.cumprod(1+Rc,axis=0)
def cand_lists62(mask,elig):
    out={}
    for t in range(s,e):
        if int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out
cands_base=cand_lists62(mask_base,elig_base)
assert sum(len(v) for v in cands_base.values())==6258
cands_joint62={}
for t,ii in cands_base.items():
    keep=np.array([i for i in ii if keep_mcap_ti(t,int(i)) and keep_amt_ti(t,int(i))],dtype=int)
    if len(keep): cands_joint62[t]=keep
n62=sum(len(v) for v in cands_joint62.values())
print(f'FUNNEL 62 base=6258 joint={n62} entry_days={len(cands_joint62)}',flush=True)
assert n62==322 and len(cands_joint62)==197
def run_joint62(seed,cands,cost,A_wan=100.0,r=0.02):
    rng=np.random.default_rng(seed); K,Hd=8,10; A=A_wan*1e4
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    frac=np.ones(K); eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                fac_inv=P_coarse[t,i]/P_coarse[ent[j],i]-cost
                f=frac[j]; fac_eff=(1-f)+f*fac_inv
                cap[j]*=fac_eff
                trades.append((int(ent[j]),int(i),float(fac_eff),int(t),float(f)))
                hold[j]=-1; frac[j]=1.0
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]
            held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                    slot=A*cap[j]
                    frac[j]=min(1.0,r*100.0*AMT[t,i]/slot) if slot>0 else 0.0
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0:
                v[j]=cap[j]*((1-frac[j])+frac[j]*P_coarse[t,hold[j]]/P_coarse[ent[j],hold[j]])
        eq[t-s]=v.sum()
    return eq,trades

# ================= 548/632 shared build (5775/5776 verbatim) =================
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
    base=Cf if cf_pos else C
    pos60=np.full((T,N),np.nan)
    for j0 in range(0,N,512):
        w=sw(base[:,j0:j0+512],60,axis=0)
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
def filt_by(by):
    out={}
    for t,lst in by.items():
        k=[ev for ev in lst if keep_mcap_ti(ev['en'],ev['i']) and keep_amt_ti(ev['en'],ev['i'])]
        if k: out[t]=k
    return out
def pool_n(by): return sum(len(v) for v in by.values())
def basket(by,seed,cost,A_wan=100.0,r=0.02):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        lst=by[t]; tr=dict(lst[int(rng.integers(len(lst)))])
        intended=A_wan*1e4*cap*tr['f']
        frac=min(1.0,r*100.0*AMT[tr['en'],tr['i']]/intended) if intended>0 else 0.0
        tr['frac']=frac; tr['fac']=1+tr['f']*frac*(tr['r']-cost)
        taken.append(tr); free=tr['ex']; cap*=tr['fac']
    return cap,taken
def daily_eq_basket(taken):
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
                g=Cf[t,tr['i']]/O[tr['en'],tr['i']]-1
                cur=cap*(1+tr['f']*tr['frac']*g)
        eq[t-s]=cur
    return eq

# ---- 548 signal (5775 verbatim) ----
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
sig548=pos60_lowcold(sig548,cf_pos=False)
by548,sk548=build(sig548); by548j=filt_by(by548)
print(f'FUNNEL 548 base={pool_n(by548)} joint={pool_n(by548j)} entry_days={len(by548j)} skips={sk548}',flush=True)
assert pool_n(by548)==153 and pool_n(by548j)==74 and len(by548j)==45

# ---- 632 signal (5776 verbatim) ----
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
by632,sk632=build(sig632); by632j=filt_by(by632)
print(f'FUNNEL 632 base={pool_n(by632)} joint={pool_n(by632j)} entry_days={len(by632j)} skips={sk632}',flush=True)
assert pool_n(by632)==35 and pool_n(by632j)==26 and len(by632j)==24

# ================= run all sleeves: eq / trades / terms per cost x seed =================
CANDS=['62','548','632']
ANCHOR={'62':{0.0025:1.1396,0.005:1.0970,0.01:1.0177},
        '548':{0.0025:2.4452,0.005:2.3339,0.01:2.1157},
        '632':{0.0025:1.4586,0.005:1.3852,0.01:1.2482}}
EQ={c:{} for c in CANDS}; TR={c:{} for c in CANDS}; TERM={c:{} for c in CANDS}
for cost in COSTS:
    for sd in range(30):
        eq,tr=run_joint62(sd,cands_joint62,cost)
        EQ['62'][(cost,sd)]=eq; TR['62'][(cost,sd)]=[(en,i,ex) for en,i,fac,ex,f in tr]; TERM['62'][(cost,sd)]=float(eq[-1])
        for cand,by in (('548',by548j),('632',by632j)):
            cap,taken=basket(by,sd,cost)
            EQ[cand][(cost,sd)]=daily_eq_basket(taken)
            TR[cand][(cost,sd)]=[(x['en'],x['i'],x['ex']) for x in taken]
            TERM[cand][(cost,sd)]=float(cap)
    for cand in CANDS:
        terms=np.array([TERM[cand][(cost,sd)] for sd in range(30)])
        assert abs(np.median(terms)-ANCHOR[cand][cost])<5e-5,(cand,cost,np.median(terms))
        # trade keys identical across costs (selection independent of cost)
        if cost!=COSTS[0]:
            for sd in range(30):
                assert TR[cand][(cost,sd)]==TR[cand][(COSTS[0],sd)]
print('ASSERT joint anchors 62 1.1396/1.0970/1.0177 548 2.4452/2.3339/2.1157 632 1.4586/1.3852/1.2482 OK; trade keys cost-invariant OK',flush=True)

def maxdd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def med_p(v): 
    v=np.array(v,float); return float(np.median(v)),float(np.percentile(v,10)),float(np.percentile(v,90))
# week structure
week_ends=[]; seen={}
for t in range(s,e+1):
    y,w,_=dt.date.fromisoformat(days[t]).isocalendar()
    seen[(y,w)]=t
week_ends=sorted(seen.values()); week_keys=sorted(seen,key=lambda k:seen[k])
print(f'WEEKS total={len(week_ends)} first_end={days[week_ends[0]]} last_end={days[week_ends[-1]]}',flush=True)
def weekly_log(eq):
    out=[]; prev=1.0
    for t in week_ends:
        v=eq[t-s]; out.append(math.log(v/prev)); prev=v
    return np.array(out)
def tstat(x):
    x=np.array(x,float)
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def seg_ratio(eq,y0,y1):
    i1=max(t for t in range(s,e+1) if yrs[t]<=y1)-s
    i0=(max(t for t in range(s,e+1) if yrs[t]<y0)-s) if y0>2021 else None
    return float(eq[i1]/(eq[i0] if i0 is not None else 1.0))

for cand in CANDS:
    for cost in COSTS:
        terms=[TERM[cand][(cost,sd)] for sd in range(30)]
        m,p10,p90=med_p(terms)
        dds=[maxdd(EQ[cand][(cost,sd)]) for sd in range(30)]
        ntr=[len(TR[cand][(cost,sd)]) for sd in range(30)]
        ms=int(np.argsort(terms)[15])
        wk=weekly_log(EQ[cand][(cost,ms)])
        act=np.abs(wk)>1e-12
        print(f'SLEEVE {cand} cost={cost:.4f} term_med={m:.4f} p10={p10:.4f} p90={p90:.4f} '
              f'trades_med={np.median(ntr):.0f} trades_min={min(ntr)} trades_max={max(ntr)} '
              f'dd_med={np.median(dds):.4f} seg21-23_med={np.median([seg_ratio(EQ[cand][(cost,sd)],2021,2023) for sd in range(30)]):.4f} '
              f'seg24-26_med={np.median([seg_ratio(EQ[cand][(cost,sd)],2024,2026) for sd in range(30)]):.4f} '
              f'median_seed={ms} wk_active_medseed={int(act.sum())} wk_t_all_medseed={tstat(wk):.2f} wk_t_active_medseed={tstat(wk[act]):.2f}',flush=True)
    ys=[]
    for y in range(2021,2027):
        ys.append(f'{y}:{np.median([seg_ratio(EQ[cand][(0.01,sd)],y,y) for sd in range(30)]):.4f}')
    print(f'YEARLY_EQ {cand} cost=0.0100 '+' '.join(ys),flush=True)

# ================= overlap: pool level =================
pool={'62':[(t,int(i)) for t,ii in cands_joint62.items() for i in ii],
      '548':[(ev['en'],ev['i']) for lst in by548j.values() for ev in lst],
      '632':[(ev['en'],ev['i']) for lst in by632j.values() for ev in lst]}
def wkkey(t):
    y,w,_=dt.date.fromisoformat(days[t]).isocalendar(); return (y,w)
def sets_of(pairs):
    return {'date':set(t for t,i in pairs),'sym':set(i for t,i in pairs),
            'date_sym':set(pairs),'week':set(wkkey(t) for t,i in pairs)}
POOLSETS={c:sets_of(pool[c]) for c in CANDS}
for c in CANDS:
    ss=POOLSETS[c]
    print(f'POOL {c} n={len(pool[c])} dates={len(ss["date"])} syms_unique={len(ss["sym"])} weeks={len(ss["week"])} '
          f'first={days[min(ss["date"])]} last={days[max(ss["date"])]}',flush=True)
def overlap_line(tag,A,B):
    for kind in ('date','sym','date_sym','week'):
        a,b=A[kind],B[kind]; inter=len(a&b); union=len(a|b)
        print(f'OVERLAP {tag} kind={kind} nA={len(a)} nB={len(b)} inter={inter} '
              f'jaccard={inter/union if union else float("nan"):.4f} overlap_coef={inter/min(len(a),len(b)) if a and b else float("nan"):.4f}',flush=True)
for a,b in (('62','548'),('62','632'),('548','632')):
    overlap_line(f'POOL {a}-{b}',POOLSETS[a],POOLSETS[b])
for kind in ('date','sym','date_sym','week'):
    inter=len(POOLSETS['62'][kind]&POOLSETS['548'][kind]&POOLSETS['632'][kind])
    union=len(POOLSETS['62'][kind]|POOLSETS['548'][kind]|POOLSETS['632'][kind])
    print(f'OVERLAP POOL triple kind={kind} inter={inter} union={union} jaccard={inter/union:.4f}',flush=True)

# ================= overlap: executed level, 30 paired seeds =================
def hold_days(trades):
    out=set()
    for en,i,ex in trades: out.update(range(en,ex+1))
    return out
for a,b in (('62','548'),('62','632'),('548','632')):
    for kind in ('date','sym','date_sym','week','hold_day'):
        inters=[]; jacs=[]; ocs=[]
        for sd in range(30):
            ta=[(en,i) for en,i,ex in TR[a][(0.01,sd)]]; tb=[(en,i) for en,i,ex in TR[b][(0.01,sd)]]
            if kind=='hold_day':
                sa,sb=hold_days(TR[a][(0.01,sd)]),hold_days(TR[b][(0.01,sd)])
            else:
                sa,sb=sets_of(ta)[kind],sets_of(tb)[kind]
            inter=len(sa&sb); inters.append(inter)
            jacs.append(inter/len(sa|sb) if sa|sb else np.nan)
            ocs.append(inter/min(len(sa),len(sb)) if sa and sb else np.nan)
        im,ip10,ip90=med_p(inters); jm,jp10,jp90=med_p(jacs); om,op10,op90=med_p(ocs)
        print(f'OVERLAP_EXEC {a}-{b} kind={kind} inter_med={im:.1f} inter_p10={ip10:.1f} inter_p90={ip90:.1f} '
              f'jaccard_med={jm:.4f} jaccard_p10={jp10:.4f} jaccard_p90={jp90:.4f} '
              f'overlap_coef_med={om:.4f} overlap_coef_p10={op10:.4f} overlap_coef_p90={op90:.4f}',flush=True)
for sd in (0,):
    pass
# holding exposure per sleeve (median across seeds, cost-invariant trades)
for c in CANDS:
    hd=[len(hold_days(TR[c][(0.01,sd)])) for sd in range(30)]
    print(f'HOLD_DAYS {c} med={np.median(hd):.0f} min={min(hd)} max={max(hd)} window_days={e-s+1} share_med={np.median(hd)/(e-s+1):.4f}',flush=True)

# ================= weekly correlation =================
WK={c:{cost:[weekly_log(EQ[c][(cost,sd)]) for sd in range(30)] for cost in COSTS} for c in CANDS}
def corr(x,y):
    if len(x)<3 or x.std(ddof=1)==0 or y.std(ddof=1)==0: return float('nan')
    return float(np.corrcoef(x,y)[0,1])
for cost in COSTS:
    for a,b in (('62','548'),('62','632'),('548','632')):
        for mode in ('all','union','both'):
            cs=[]; ns=[]
            for sd in range(30):
                x,y=WK[a][cost][sd],WK[b][cost][sd]
                if mode=='all': m=np.ones(len(x),bool)
                elif mode=='union': m=(np.abs(x)>1e-12)|(np.abs(y)>1e-12)
                else: m=(np.abs(x)>1e-12)&(np.abs(y)>1e-12)
                cs.append(corr(x[m],y[m])); ns.append(int(m.sum()))
            cm,cp10,cp90=med_p([c for c in cs if np.isfinite(c)])
            print(f'CORR cost={cost:.4f} pair={a}-{b} mode={mode} weeks_med={np.median(ns):.0f} weeks_min={min(ns)} weeks_max={max(ns)} '
                  f'corr_med={cm:.4f} corr_p10={cp10:.4f} corr_p90={cp90:.4f} corr_min={np.nanmin(cs):.4f} corr_max={np.nanmax(cs):.4f}',flush=True)
# active-week counts per sleeve
for c in CANDS:
    act=[int((np.abs(WK[c][0.01][sd])>1e-12).sum()) for sd in range(30)]
    print(f'WK_ACTIVE {c} cost=0.0100 med={np.median(act):.0f} min={min(act)} max={max(act)} total_weeks={len(week_ends)}',flush=True)

# ================= combined equal weight (weekly rebalance 1/3) =================
def combined_eq(cost,sd):
    eqs=[EQ[c][(cost,sd)] for c in CANDS]
    out=np.ones(e-s+1); base=1.0; prev_end=-1
    bounds=[-1]+[t-s for t in week_ends]
    for bi in range(1,len(bounds)):
        lo,hi=bounds[bi-1],bounds[bi]
        for idx in range(lo+1,hi+1):
            ratios=[eq[idx]/(eq[lo] if lo>=0 else 1.0) for eq in eqs]
            out[idx]=base*float(np.mean(ratios))
        base=out[hi]
    return out
COMB={}
for cost in COSTS:
    terms=[]; dds=[]; wts_all=[]; wts_act=[]; eqs=[]
    for sd in range(30):
        eq=combined_eq(cost,sd); eqs.append(eq); terms.append(float(eq[-1])); dds.append(maxdd(eq))
        wk=weekly_log(eq); wts_all.append(tstat(wk)); wts_act.append(tstat(wk[np.abs(wk)>1e-12]))
    COMB[cost]=eqs
    m,p10,p90=med_p(terms); ms=int(np.argsort(terms)[15])
    print(f'COMBINED_EW cost={cost:.4f} term_med={m:.4f} p10={p10:.4f} p90={p90:.4f} term_min={min(terms):.4f} term_max={max(terms):.4f} '
          f'dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f} '
          f'seg21-23_med={np.median([seg_ratio(eq,2021,2023) for eq in eqs]):.4f} seg24-26_med={np.median([seg_ratio(eq,2024,2026) for eq in eqs]):.4f} '
          f'wk_t_all_med={np.median(wts_all):.2f} wk_t_active_med={np.median(wts_act):.2f} median_seed={ms} wk_t_all_medseed={wts_all[ms]:.2f}',flush=True)
    ys=[]
    for y in range(2021,2027):
        ys.append(f'{y}:{np.median([seg_ratio(eq,y,y) for eq in eqs]):.4f}')
    print(f'YEARLY_EQ COMBINED_EW cost={cost:.4f} '+' '.join(ys),flush=True)
    # naive terminal mean for reference (buy-hold 1/3, no rebalance)
    bh=[float(np.mean([TERM[c][(cost,sd)] for c in CANDS])) for sd in range(30)]
    bm,bp10,bp90=med_p(bh)
    print(f'COMBINED_BUYHOLD_REF cost={cost:.4f} term_med={bm:.4f} p10={bp10:.4f} p90={bp90:.4f} (1/3 initial, no rebalance; reference only)',flush=True)

# ================= mainboard EW proxy control (5757 caliber) =================
mkt_ret=np.zeros(T); mkt_n=np.zeros(T,int)
for t in range(1,T):
    msk=main&traded[t]&traded[t-1]&~bad[t]
    mkt_n[t]=int(msk.sum()); mkt_ret[t]=float(np.mean(R[t,msk])) if msk.any() else 0.0
mkt_lvl=np.cumprod(1+mkt_ret)
ew_eq=mkt_lvl[s:e+1]/mkt_lvl[s-1]
ew_wk=weekly_log(ew_eq)
print(f'CONTROL_EW_PROXY n_stocks_med={np.median(mkt_n[s:e+1]):.0f} term={ew_eq[-1]:.4f} dd={maxdd(ew_eq):.4f} '
      f'seg21-23={seg_ratio(ew_eq,2021,2023):.4f} seg24-26={seg_ratio(ew_eq,2024,2026):.4f} wk_t_all={tstat(ew_wk):.2f} '
      f'note=mainboard_EW_proxy_not_index_unverified',flush=True)
ys=[]
for y in range(2021,2027): ys.append(f'{y}:{seg_ratio(ew_eq,y,y):.4f}')
print('YEARLY_EQ CONTROL_EW_PROXY '+' '.join(ys),flush=True)
for cost in COSTS:
    terms=[float(eq[-1]) for eq in COMB[cost]]; ms=int(np.argsort(terms)[15])
    cw=weekly_log(COMB[cost][ms]); diff=cw-ew_wk
    print(f'CONTROL_DIFF cost={cost:.4f} combined_medseed={ms} corr_wk_all={corr(cw,ew_wk):.4f} '
          f'diff_log_mean_wk={diff.mean():.6f} diff_t_all={tstat(diff):.2f} weeks={len(diff)}',flush=True)
    for c in CANDS:
        tms=int(np.argsort([TERM[c][(cost,sd)] for sd in range(30)])[15])
        x=WK[c][cost][tms]
        print(f'CONTROL_DIFF_SLEEVE cost={cost:.4f} cand={c} corr_wk_all_vs_EW={corr(x,ew_wk):.4f} diff_t_all={tstat(x-ew_wk):.2f}',flush=True)
print('RANDOM_CONTROL combined=NOT_RUN_unverified ROLLING_OOS=NOT_RUN_unverified',flush=True)

# ================= 5793 EX2022: delete 2022 weeks =================
# week attributed to calendar year of its week-end trading day
wk_year=np.array([int(days[t][:4]) for t in week_ends])
keep_wk=wk_year!=2022; del_wk=wk_year==2022
print(f'EX2022_WEEKS total={len(week_ends)} deleted2022={int(del_wk.sum())} retained={int(keep_wk.sum())} '
      f'first_deleted_end={days[week_ends[int(np.argmax(del_wk))]]} last_deleted_end={days[week_ends[len(week_ends)-1-int(np.argmax(del_wk[::-1]))]]} '
      f'first_retained_after_end={days[week_ends[int(np.argmax(del_wk))+int(del_wk.sum())]]}',flush=True)
assert int(del_wk.sum())==50 and int(keep_wk.sum())==253
COMB_ANCHOR={0.0025:1.6421,0.005:1.5683,0.01:1.4299}
for cost in COSTS:
    _tm=float(np.median([float(eq[-1]) for eq in COMB[cost]]))
    assert abs(_tm-COMB_ANCHOR[cost])<5e-5,(cost,_tm)
print('ASSERT combined anchors 1.6421/1.5683/1.4299 OK (5785 caliber)',flush=True)
def spliced_daily(eq):
    # drop 2022 trading days; post-2022 level divided by 2022 subproduct
    seg22=seg_ratio(eq,2022,2022)
    idx=[t-s for t in range(s,e+1) if yrs[t]!=2022]
    out=eq[idx].copy()
    post=np.array([yrs[t]>2022 for t in range(s,e+1) if yrs[t]!=2022])
    out[post]/=seg22
    return out,seg22
def wk_spliced_eq(wklog):
    return np.exp(np.cumsum(wklog[keep_wk]))
# sleeves ex2022 (context)
for cand in CANDS:
    for cost in COSTS:
        terms_ex=[]; dds_ex=[]; ddwk_ex=[]; shares=[]; wts=[]
        for sd in range(30):
            eq=EQ[cand][(cost,sd)]; sp,seg22=spliced_daily(eq)
            wk=WK[cand][cost][sd]
            terms_ex.append(float(np.exp(wk[keep_wk].sum())))
            assert abs(terms_ex[-1]-float(eq[-1])/seg22)<1e-9*max(1.0,terms_ex[-1])
            assert abs(sp[-1]-terms_ex[-1])<1e-9*max(1.0,terms_ex[-1])
            dds_ex.append(maxdd(sp)); ddwk_ex.append(maxdd(wk_spliced_eq(wk)))
            shares.append(math.log(seg22)/math.log(float(eq[-1])) if eq[-1]>1 else float('nan'))
            wts.append(tstat(wk[keep_wk]))
        m,p10,p90=med_p(terms_ex)
        print(f'EX2022_SLEEVE {cand} cost={cost:.4f} term_ex_med={m:.4f} p10={p10:.4f} p90={p90:.4f} '
              f'dd_daily_spliced_med={np.median(dds_ex):.4f} dd_weekly_spliced_med={np.median(ddwk_ex):.4f} '
              f'logshare2022_med={np.nanmedian(shares):.4f} wk_t_retained_med={np.median(wts):.2f}',flush=True)
    act=[int((np.abs(WK[cand][0.01][sd][keep_wk])>1e-12).sum()) for sd in range(30)]
    act22=[int((np.abs(WK[cand][0.01][sd][del_wk])>1e-12).sum()) for sd in range(30)]
    print(f'EX2022_WK_ACTIVE {cand} cost=0.0100 retained_med={np.median(act):.0f} deleted2022_med={np.median(act22):.0f}',flush=True)
# combined ex2022 (headline)
for cost in COSTS:
    terms_ex=[]; dds_ex=[]; ddwk_ex=[]; shares=[]; wts=[]; wts_act=[]
    seg2123ex=[]; seg2426=[]
    for sd in range(30):
        eq=COMB[cost][sd]; sp,seg22=spliced_daily(eq)
        wk=weekly_log(eq)
        terms_ex.append(float(np.exp(wk[keep_wk].sum())))
        assert abs(terms_ex[-1]-float(eq[-1])/seg22)<1e-9*max(1.0,terms_ex[-1])
        assert abs(sp[-1]-terms_ex[-1])<1e-9*max(1.0,terms_ex[-1])
        dds_ex.append(maxdd(sp)); ddwk_ex.append(maxdd(wk_spliced_eq(wk)))
        shares.append(math.log(seg22)/math.log(float(eq[-1])))
        wts.append(tstat(wk[keep_wk])); wts_act.append(tstat(wk[keep_wk][np.abs(wk[keep_wk])>1e-12]))
        seg2123ex.append(seg_ratio(eq,2021,2021)*seg_ratio(eq,2023,2023))
        seg2426.append(seg_ratio(eq,2024,2026))
    m,p10,p90=med_p(terms_ex); ms=int(np.argsort(terms_ex)[15])
    print(f'EX2022_COMBINED_EW cost={cost:.4f} term_ex_med={m:.4f} p10={p10:.4f} p90={p90:.4f} '
          f'term_ex_min={min(terms_ex):.4f} term_ex_max={max(terms_ex):.4f} '
          f'dd_daily_spliced_med={np.median(dds_ex):.4f} dd_daily_p10={np.percentile(dds_ex,10):.4f} dd_daily_p90={np.percentile(dds_ex,90):.4f} '
          f'dd_weekly_spliced_med={np.median(ddwk_ex):.4f} logshare2022_med={np.median(shares):.4f} '
          f'logshare2022_p10={np.percentile(shares,10):.4f} logshare2022_p90={np.percentile(shares,90):.4f} '
          f'seg21+23_ex2022_med={np.median(seg2123ex):.4f} seg24-26_med={np.median(seg2426):.4f} '
          f'wk_t_retained_med={np.median(wts):.2f} wk_t_retained_active_med={np.median(wts_act):.2f} '
          f'median_seed_ex={ms} wk_t_retained_medseed={wts[ms]:.2f}',flush=True)
    ys=[]
    for y in (2021,2023,2024,2025,2026):
        ys.append(f'{y}:{np.median([seg_ratio(eq,y,y) for eq in COMB[cost]]):.4f}')
    print(f'EX2022_YEARLY_EQ COMBINED_EW cost={cost:.4f} '+' '.join(ys)+' (2022 deleted)',flush=True)
    bh_ex=[float(np.mean([float(np.exp(WK[c][cost][sd][keep_wk].sum())) for c in CANDS])) for sd in range(30)]
    bm,bp10,bp90=med_p(bh_ex)
    print(f'EX2022_COMBINED_BUYHOLD_REF cost={cost:.4f} term_ex_med={bm:.4f} p10={bp10:.4f} p90={bp90:.4f} (mean of sleeve ex2022 terms; reference only)',flush=True)
# correlation ex2022
for cost in COSTS:
    for a,b in (('62','548'),('62','632'),('548','632')):
        for mode in ('all','union','both'):
            cs=[]; ns=[]
            for sd in range(30):
                x,y=WK[a][cost][sd][keep_wk],WK[b][cost][sd][keep_wk]
                if mode=='all': m=np.ones(len(x),bool)
                elif mode=='union': m=(np.abs(x)>1e-12)|(np.abs(y)>1e-12)
                else: m=(np.abs(x)>1e-12)&(np.abs(y)>1e-12)
                cs.append(corr(x[m],y[m])); ns.append(int(m.sum()))
            cm,cp10,cp90=med_p([c for c in cs if np.isfinite(c)])
            print(f'EX2022_CORR cost={cost:.4f} pair={a}-{b} mode={mode} weeks_med={np.median(ns):.0f} weeks_min={min(ns)} weeks_max={max(ns)} '
                  f'corr_med={cm:.4f} corr_p10={cp10:.4f} corr_p90={cp90:.4f} corr_min={np.nanmin(cs):.4f} corr_max={np.nanmax(cs):.4f}',flush=True)
# control EW proxy ex2022
ew_sp,ew_seg22=spliced_daily(ew_eq)
ew_term_ex=float(np.exp(ew_wk[keep_wk].sum()))
assert abs(ew_term_ex-float(ew_eq[-1])/ew_seg22)<1e-9
print(f'EX2022_CONTROL_EW_PROXY term_ex={ew_term_ex:.4f} dd_daily_spliced={maxdd(ew_sp):.4f} '
      f'dd_weekly_spliced={maxdd(wk_spliced_eq(ew_wk)):.4f} wk_t_retained={tstat(ew_wk[keep_wk]):.2f} '
      f'logshare2022={math.log(ew_seg22)/math.log(float(ew_eq[-1])):.4f} note=mainboard_EW_proxy_not_index_unverified',flush=True)
for cost in COSTS:
    terms_ex=[float(np.exp(weekly_log(COMB[cost][sd])[keep_wk].sum())) for sd in range(30)]
    ms=int(np.argsort(terms_ex)[15])
    cw=weekly_log(COMB[cost][ms])[keep_wk]; ewk=ew_wk[keep_wk]; diff=cw-ewk
    print(f'EX2022_CONTROL_DIFF cost={cost:.4f} combined_medseed_ex={ms} corr_wk_retained={corr(cw,ewk):.4f} '
          f'diff_log_mean_wk={diff.mean():.6f} diff_t_retained={tstat(diff):.2f} weeks={len(diff)}',flush=True)
    for c in CANDS:
        tex=[float(np.exp(WK[c][cost][sd][keep_wk].sum())) for sd in range(30)]
        tms=int(np.argsort(tex)[15]); x=WK[c][cost][tms][keep_wk]
        print(f'EX2022_CONTROL_DIFF_SLEEVE cost={cost:.4f} cand={c} corr_wk_retained_vs_EW={corr(x,ewk):.4f} diff_t_retained={tstat(x-ewk):.2f}',flush=True)
print('EX2022_RANDOM_CONTROL superseded_by_RAND5798_below ROLLING_OOS=NOT_RUN_unverified',flush=True)

# ================= 5798 RAND: proxy retained-week bootstrap percentile =================
# Pre-specified: iid with-replacement resample of 253 weekly log returns from
# mainboard EW proxy retained weeks, B=10000, seed 5798, common draws across
# costs/proxy. Sensitivity: circular block bootstrap block=4, seed 5799.
EX_ANCHOR={0.0025:1.2719,0.005:1.2218,0.01:1.1270}
obs_terms={}; obs_med={}
for cost in COSTS:
    obs_terms[cost]=np.array([float(np.exp(weekly_log(COMB[cost][sd])[keep_wk].sum())) for sd in range(30)])
    obs_med[cost]=float(np.median(obs_terms[cost]))
    assert abs(obs_med[cost]-EX_ANCHOR[cost])<5e-5,(cost,obs_med[cost])
assert abs(ew_term_ex-1.4411)<5e-5,ew_term_ex
print('ASSERT ex2022 combined anchors 1.2719/1.2218/1.1270 and proxy 1.4411 OK (5793 caliber)',flush=True)
pool=ew_wk[keep_wk].copy(); nwk=len(pool)
assert nwk==253
print(f'RAND_POOL source=mainboard_EW_proxy_retained_weekly_log n={nwk} mean={pool.mean():.6f} sd={pool.std(ddof=1):.6f} '
      f'min={pool.min():.6f} max={pool.max():.6f} sum_log={pool.sum():.6f} term={math.exp(pool.sum()):.4f} '
      f'note=proxy_not_index_unverified',flush=True)
def pctile_of(null,obs):
    return float(((null<obs).sum()+0.5*(null==obs).sum())/len(null)*100.0)
B=10000
rng=np.random.default_rng(5798)
idx=rng.integers(0,nwk,size=(B,nwk))
null_log=pool[idx].sum(axis=1); null_term=np.exp(null_log)
qs=np.percentile(null_term,[5,10,25,50,75,90,95])
print(f'RAND_NULL_IID B={B} seed=5798 draw_weeks={nwk} with_replacement=1 '
      f'term_mean={null_term.mean():.4f} term_p5={qs[0]:.4f} p10={qs[1]:.4f} p25={qs[2]:.4f} p50={qs[3]:.4f} '
      f'p75={qs[4]:.4f} p90={qs[5]:.4f} p95={qs[6]:.4f} log_mean={null_log.mean():.6f} log_sd={null_log.std(ddof=1):.6f}',flush=True)
for cost in COSTS:
    pcts=np.array([pctile_of(null_term,x) for x in obs_terms[cost]])
    pm=pctile_of(null_term,obs_med[cost])
    # diff vs fixed proxy observed: null_diff=null_term-proxy_obs, monotone in null_term
    diff_term=obs_med[cost]-ew_term_ex; diff_log=math.log(obs_med[cost])-math.log(ew_term_ex)
    pct_diff=pctile_of(null_term-ew_term_ex,diff_term)
    assert abs(pct_diff-pm)<1e-9
    ms=int(np.argsort(obs_terms[cost])[15])
    cw=weekly_log(COMB[cost][ms])[keep_wk]
    print(f'RAND_IID cost={cost:.4f} obs_term_med={obs_med[cost]:.4f} pct_of_median={pm:.2f} '
          f'exceed_share_ge_obs={(null_term>=obs_med[cost]).mean()*100:.2f} '
          f'per_seed_pct_med={np.median(pcts):.2f} per_seed_pct_p10={np.percentile(pcts,10):.2f} '
          f'per_seed_pct_p90={np.percentile(pcts,90):.2f} per_seed_pct_min={pcts.min():.2f} per_seed_pct_max={pcts.max():.2f} '
          f'diff_term_vs_proxy={diff_term:.4f} diff_log_vs_proxy={diff_log:.6f} pct_of_diff={pct_diff:.2f} '
          f'combined_wk_sd_medseed={cw.std(ddof=1):.6f} combined_wk_mean_medseed={cw.mean():.6f} '
          f'combined_active_weeks_medseed={int((np.abs(cw)>1e-12).sum())}',flush=True)
pm_proxy=pctile_of(null_term,ew_term_ex)
print(f'RAND_IID_PROXY obs_term={ew_term_ex:.4f} pct_of_proxy={pm_proxy:.2f} '
      f'exceed_share_ge_obs={(null_term>=ew_term_ex).mean()*100:.2f} '
      f'note=self_referential_pool_center_calibration_not_evidence',flush=True)
# sensitivity: circular block bootstrap, block=4 weeks
rngb=np.random.default_rng(5799); blk=4; nblk=int(math.ceil(nwk/blk))
starts=rngb.integers(0,nwk,size=(B,nblk))
offs=np.arange(blk)
bidx=((starts[:,:,None]+offs[None,None,:])%nwk).reshape(B,nblk*blk)[:,:nwk]
nullb_term=np.exp(pool[bidx].sum(axis=1))
qsb=np.percentile(nullb_term,[5,25,50,75,95])
print(f'RAND_NULL_BLOCK4 B={B} seed=5799 block_weeks={blk} circular=1 term_mean={nullb_term.mean():.4f} '
      f'term_p5={qsb[0]:.4f} p25={qsb[1]:.4f} p50={qsb[2]:.4f} p75={qsb[3]:.4f} p95={qsb[4]:.4f}',flush=True)
for cost in COSTS:
    pcts=np.array([pctile_of(nullb_term,x) for x in obs_terms[cost]])
    print(f'RAND_BLOCK4 cost={cost:.4f} obs_term_med={obs_med[cost]:.4f} pct_of_median={pctile_of(nullb_term,obs_med[cost]):.2f} '
          f'per_seed_pct_med={np.median(pcts):.2f} per_seed_pct_p10={np.percentile(pcts,10):.2f} per_seed_pct_p90={np.percentile(pcts,90):.2f}',flush=True)
print(f'RAND_BLOCK4_PROXY obs_term={ew_term_ex:.4f} pct_of_proxy={pctile_of(nullb_term,ew_term_ex):.2f}',flush=True)
print('RAND_CAVEAT same_horizon_253wk_log_terminal_caliber_only exposure_vol_not_matched '
      'combined_sparse_idle_cash_vs_proxy_fully_invested iid_breaks_autocorr_vol_clustering '
      'percentile_not_significance_not_OOS',flush=True)
print(f'DONE elapsed={time.time()-t0:.1f}s formal_pass=0 percentile_only_no_combination_rule',flush=True)

# ================= 5803 BOOT: block-length sensitivity + active-week control =================
# Pre-specified (see header): circular block bootstrap L=4/8/13/26, B=20000,
# rng seed 5803 reset per L (common block starts); active-week iid control
# A count-matched (draw K) seed 5813, B pool-restricted 253wk seed 5814.
B2=20000
for blk in (4,8,13,26):
    rngb=np.random.default_rng(5803); nblk=int(math.ceil(nwk/blk))
    starts=rngb.integers(0,nwk,size=(B2,nblk))
    offs=np.arange(blk)
    bidx=((starts[:,:,None]+offs[None,None,:])%nwk).reshape(B2,nblk*blk)[:,:nwk]
    nlog=pool[bidx].sum(axis=1); nterm=np.exp(nlog)
    qs=np.percentile(nterm,[5,25,50,75,95])
    print(f'BOOT5803_NULL block={blk} B={B2} seed=5803 circular=1 draw_weeks={nwk} term_mean={nterm.mean():.4f} '
          f'term_p5={qs[0]:.4f} p25={qs[1]:.4f} p50={qs[2]:.4f} p75={qs[3]:.4f} p95={qs[4]:.4f} '
          f'log_mean={nlog.mean():.6f} log_sd={nlog.std(ddof=1):.6f}',flush=True)
    for cost in COSTS:
        pcts=np.array([pctile_of(nterm,x) for x in obs_terms[cost]])
        print(f'BOOT5803 block={blk} cost={cost:.4f} obs_term_med={obs_med[cost]:.4f} '
              f'pct_of_median={pctile_of(nterm,obs_med[cost]):.2f} exceed_share_ge_obs={(nterm>=obs_med[cost]).mean()*100:.2f} '
              f'per_seed_pct_med={np.median(pcts):.2f} per_seed_pct_p10={np.percentile(pcts,10):.2f} '
              f'per_seed_pct_p90={np.percentile(pcts,90):.2f}',flush=True)
    print(f'BOOT5803_PROXY block={blk} obs_term={ew_term_ex:.4f} pct_of_proxy={pctile_of(nterm,ew_term_ex):.2f}',flush=True)
# active-week masks: any sleeve weekly log return nonzero, retained weeks, per seed
masks=[]
for sd in range(30):
    m=np.zeros(nwk,bool)
    for cand in CANDS:
        m|=(np.abs(WK[cand][0.01][sd][keep_wk])>1e-12)
    masks.append(m)
    for cost in COSTS:  # active set cost-invariance check
        mc=np.zeros(nwk,bool)
        for cand in CANDS:
            mc|=(np.abs(WK[cand][cost][sd][keep_wk])>1e-12)
        assert (mc==m).all(),(sd,cost)
Ks=np.array([int(m.sum()) for m in masks])
comb_act=np.array([int((np.abs(weekly_log(COMB[0.01][sd])[keep_wk])>1e-12).sum()) for sd in range(30)])
pool_means=np.array([pool[m].mean() for m in masks]); pool_sds=np.array([pool[m].std(ddof=1) for m in masks])
proxy_act=np.array([math.exp(pool[m].sum()) for m in masks])
inactive_means=np.array([pool[~m].mean() for m in masks])
print(f'ACTIVE5803_DEF any_sleeve_wklog_abs_gt_1e-12 retained_weeks={nwk} K_med={np.median(Ks):.0f} K_min={Ks.min()} K_max={Ks.max()} '
      f'combined_active_med={np.median(comb_act):.0f} cost_invariant=1 '
      f'proxy_active_pool_mean_med={np.median(pool_means):.6f} sd_med={np.median(pool_sds):.6f} '
      f'proxy_inactive_pool_mean_med={np.median(inactive_means):.6f} '
      f'proxy_active_term_med={np.median(proxy_act):.4f} p10={np.percentile(proxy_act,10):.4f} p90={np.percentile(proxy_act,90):.4f}',flush=True)
for tag,seed,draw253 in (('A_COUNTMATCH',5813,False),('B_POOL253',5814,True)):
    rng=np.random.default_rng(seed)
    pcts={c:[] for c in COSTS}; pct_proxy=[]; null_p50=[]; null_p5=[]; null_p95=[]
    for sd in range(30):
        pa=pool[masks[sd]]; K=len(pa); draw=nwk if draw253 else K
        idx=rng.integers(0,K,size=(B2,draw)); nt=np.exp(pa[idx].sum(axis=1))
        for c in COSTS: pcts[c].append(pctile_of(nt,obs_terms[c][sd]))
        pct_proxy.append(pctile_of(nt,ew_term_ex if draw253 else proxy_act[sd]))
        q=np.percentile(nt,[5,50,95]); null_p5.append(q[0]); null_p50.append(q[1]); null_p95.append(q[2])
    print(f'ACTIVE5803_NULL {tag} B={B2} seed={seed} draw_weeks={"253" if draw253 else "K_active"} '
          f'null_p50_med={np.median(null_p50):.4f} null_p50_p10={np.percentile(null_p50,10):.4f} null_p50_p90={np.percentile(null_p50,90):.4f} '
          f'null_p5_med={np.median(null_p5):.4f} null_p95_med={np.median(null_p95):.4f}',flush=True)
    for c in COSTS:
        a=np.array(pcts[c])
        print(f'ACTIVE5803 {tag} cost={c:.4f} obs_term_med={obs_med[c]:.4f} per_seed_pct_med={np.median(a):.2f} '
              f'per_seed_pct_p10={np.percentile(a,10):.2f} per_seed_pct_p90={np.percentile(a,90):.2f} '
              f'per_seed_pct_min={a.min():.2f} per_seed_pct_max={a.max():.2f}',flush=True)
    pa_pct=np.array(pct_proxy)
    print(f'ACTIVE5803_PROXY {tag} per_seed_pct_med={np.median(pa_pct):.2f} p10={np.percentile(pa_pct,10):.2f} p90={np.percentile(pa_pct,90):.2f} '
          f'note={"proxy_full_term_vs_active_pool_253wk" if draw253 else "proxy_active_term_self_referential_calibration"}',flush=True)
print('BOOT5803_CAVEAT circular_blocks_wrap_retained_splice_and_end_to_start active_mask_seed_dependent_post_hoc '
      'activeA_proxy_fully_invested_Kwk_vs_combined_sparse_idle activeB_extrapolates_active_pool_mean_to_253wk '
      'percentile_not_significance_not_OOS exposure_vol_not_matched',flush=True)
print(f'DONE5803 elapsed={time.time()-t0:.1f}s formal_pass=0 percentile_only_no_combination_rule',flush=True)
