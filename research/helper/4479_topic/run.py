#!/usr/bin/env python3
"""4479 滚动样本外(伪OOS审计): 训练前3年/测试下1年, 逐年表 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若规则真有边际, 训练期选出的参数在紧随的未参与选参年份应仍>1且不输冻结规则太多; 只在训练期好=过拟合.
诚实边界(关键): 62/548规则族与参数网格本身由全样本(2021-2026,含测试年)发现/选参, 本项无法抹除该层泄漏.
 (a)冻结规则逐年段=全样本选定规则的逐年描述, 不是OOS.
 (b)滚动重选=仅在预定候选集(4471的OAT邻域格: 62共15格/548共9格)内, 每折只用训练3年扣0.5%终值中位(30种子)选最高格,
    测试年只执行不调参; 但候选集/规则族源于全样本, 故(b)亦为伪OOS(walk-forward within discovered family), 不升级、不报过线.
折: 训练2021-23->测2024; 2022-24->2025; 2023-25->2026(至11-30,部分年). 无更早折(需3年训练,窗口2021起).
窗口重启口径: 每窗资金重置1.0; 62入场限窗内/窗末强制平仓(截断持有注明); 548入场限窗内且离场<=窗末(防训练选参用测试年价格),
 与4471连续权益逐年比/入场年归属连乘口径不同, 数字不可混读. 基线全样本assert复现62=2.7307/548=1.9259(4471连续口径).
试次: 新试=62:15格x3折 + 548:9格x3折 =72个格-折训练评估(测试为执行非选参,全格测试值一并全报防挑), 选参决策6次;
 继承试次(62全样本筛选/548累计548)不因本项清零. formal_pass=0.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs)
"""
import pathlib, datetime, warnings, bisect
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} folds=3(train3y->test1y: 21-23->24,22-24->25,23-25->26partial) cells_62=15 cells_548=9 trials_new=72 cell-fold train evaluations +6 selections (all cells reported, test year never used for selection; family/grid from full sample => pseudo-OOS)")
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
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def yrange(y0,y1):
    idx=[t for t in range(s,e+1) if y0<=yrs[t]<=y1]; return idx[0],idx[-1]
FOLDS=[(2021,2023,2024),(2022,2024,2025),(2023,2025,2026)]

# ---------- 62 ----------
def pct_mats(price_floor):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
CACHE={}
def cand62(price=3.0,burst=20,qr=0.6,qa=0.2,qo=0.2):
    if price not in CACHE: CACHE[price]=pct_mats(price)
    elig,pr,pa,po=CACHE[price]
    mask=elig&(pr>qr)&(pa<=qa)&(po<=qo)
    out={}
    for t in range(s,e):
        if int(mask[t-1].sum())>burst: continue
        ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(ii): out[t]=ii
    return out
def run62_win(seed,cv,cost,a,b,hold=10,slots=8,force_close=True):
    rng=np.random.default_rng(seed); K=slots
    cap=np.full(K,1.0/K); hold_i=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(b-a+1); entries=0
    for t in range(a,b+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==b):
                cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold_i[j]=-1
        if t==b and force_close:  # 窗末强制平仓(含未到期,截断注明); replica用4471期末盯市不扣未平仓成本
            for j in range(K):
                i=hold_i[j]
                if i>=0: cap[j]*=(P[t,i]/P[ent[j],i]-cost); hold_i[j]=-1
        if t<b and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]; held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entries+=1
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/P[ent[j],hold_i[j]]
        eq[t-a]=v.sum()
    return eq,entries
CELLS62=[("baseline",dict()),("price2.4",dict(price=2.4)),("price3.6",dict(price=3.6)),
 ("burst16",dict(burst=16)),("burst24",dict(burst=24)),
 ("qr0.48",dict(qr=0.48)),("qr0.72",dict(qr=0.72)),
 ("qa0.16",dict(qa=0.16)),("qa0.24",dict(qa=0.24)),
 ("qo0.16",dict(qo=0.16)),("qo0.24",dict(qo=0.24)),
 ("hold8",dict(hold=8)),("hold12",dict(hold=12)),
 ("slots6",dict(slots=6)),("slots10",dict(slots=10))]
CV62={name:cand62(**{k:v for k,v in kw.items() if k in ('price','burst','qr','qa','qo')}) for name,kw in CELLS62}
KW62=dict(CELLS62)
# replica: continuous full window = window restart at s..e (4471口径, 窗末e强制平与原run62同)
eqs=np.array([run62_win(sd,CV62["baseline"],0.005,s,e,force_close=False)[0] for sd in range(30)])
assert abs(float(np.median(eqs[:,-1]))-2.7307)<0.00005,"62 replica failed"; print("REPLICA_OK 62 baseline=2.7307")
def eval62(name,a,b,cost):
    kw=KW62[name]
    rr=[run62_win(sd,CV62[name],cost,a,b,kw.get('hold',10),kw.get('slots',8)) for sd in range(30)]
    return np.array([x[0] for x in rr]), int(np.median([x[1] for x in rr]))
# per fold: train all cells c05 -> select; test all cells c05 (descriptive, after selection fixed in code)
chain62={"frozen":[],"reselected":[]}  # per fold (eqs_test_c05, a,b)
for (ty0,ty1,tey) in FOLDS:
    a,b=yrange(ty0,ty1); ta,tb=yrange(tey,tey)
    train_med={}; test_res={}
    for name,_ in CELLS62:
        eqtr,_=eval62(name,a,b,0.005); train_med[name]=float(np.median(eqtr[:,-1]))
    sel=max(CELLS62,key=lambda x:train_med[x[0]])[0]  # 只用训练期; 并列取先列(baseline优先序)
    rank_frozen=1+sum(1 for v in train_med.values() if v>train_med["baseline"])
    for name,_ in CELLS62:
        eqte,ent=eval62(name,ta,tb,0.005); test_res[name]=(eqte,ent)
    for tag,name in (("frozen","baseline"),("reselected",sel)):
        meds={}
        for cost in (0.0025,0.005,0.01):
            eqc,_=eval62(name,ta,tb,cost); meds[cost]=float(np.median(eqc[:,-1]))
            if cost==0.005: eq5=eqc
        terms=eq5[:,-1]; dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eq5]))
        print(f"FOLD62 test={tey} train={ty0}-{ty1} {tag} cell={name} train_med_c05={train_med[name]:.4f} frozen_train_rank={rank_frozen}/15 "
              f"test_c025={meds[0.0025]:.4f} test_c05={meds[0.005]:.4f} test_c10={meds[0.01]:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={dd:.4f} entries_med={test_res[name][1]}")
        chain62[tag].append((eq5,ta,tb))
    print(f"ALLCELLS62 test={tey} " + " ".join(f"{name}:train{train_med[name]:.4f}/test{float(np.median(test_res[name][0][:,-1])):.4f}" for name,_ in CELLS62))
def chain_stats62(tag):
    # per-seed chained equity across test years (restart each year)
    curves=[]
    for sd in range(30):
        parts=[]; mult=1.0
        for eq5,ta,tb in chain62[tag]:
            parts.append(eq5[sd]*mult); mult*=eq5[sd,-1]
        curves.append(np.concatenate(parts))
    curves=np.array(curves); terms=curves[:,-1]
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in curves]))
    med=np.median(curves,axis=0)
    # weekly t on chained median curve, dates = concatenated test-year days
    tdays=[]
    for eq5,ta,tb in chain62[tag]: tdays+=days[ta:tb+1]
    wk={}
    for k,dt in enumerate(tdays):
        iso=datetime.date.fromisoformat(dt).isocalendar()[:2]; wk[iso]=med[k]
    vals=np.array(list(wk.values())); wt=tstat(np.diff(np.log(vals)))
    return terms,dd,wt,len(vals)-1
for tag in ("frozen","reselected"):
    terms,dd,wt,nwk=chain_stats62(tag)
    print(f"CHAIN62 {tag} test2024-26 chained_med={float(np.median(terms)):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={dd:.4f} week_t={wt:.3f} nweeks={nwk}")
tf,_,_,_=chain_stats62("frozen"); tr_,_,_,_=chain_stats62("reselected")
print(f"CHAIN62 diff_reselected_minus_frozen_paired_t={tstat(tr_-tf):.3f} (same seeds; no random-market control for 62, as in 4471)")

# ---------- 548 ----------
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz",dtype={'code':str})
fin=fin.dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)].copy()
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
allr=m[['code6','pub']].sort_values(['code6','pub'])
code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
sell=np.isfinite(C)&(R>-0.095); jdx=np.arange(N)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(sell[_t],_t,_nxt); _next[_t]=_nxt
CAP=10000.0
def events548(pos_thr=0.40,price=3.0,hold=5,dedup=180):
    keep=[]; last={}
    for c,sd in zip(allr.code6,allr.pub):
        dd=datetime.date.fromisoformat(sd)
        if c not in last or (dd-last[c]).days>dedup: keep.append((c,sd)); last[c]=dd
    sig=np.zeros((T,N),bool)
    for code,sd in keep:
        bi=bisect.bisect_right(days,sd)
        if bi<T and code in code_idx: sig[bi,code_idx[code]]=True
    sig[:s]=False; sig[e+1:]=False
    low=np.zeros((T,N),bool); low[61:]=(pos60[60:-1]<=pos_thr)&(Cf[60:-1]/Cf[40:-21]-1<=0)
    sig=sig&low
    by={}
    for t in range(s,e+1):
        if not sig[t].any(): continue
        ex_tgt=t+hold-1
        if ex_tgt>=T: continue
        ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
        ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
        lst=[]
        for i in np.where(sig[t])[0]:
            o=O[t,i]
            if not np.isfinite(o) or o<=0 or ISST[t,i]>=0.5 or Cf[t-1,i]<price or o>=1.095*Cf[t-1,i] or not ok[i]: continue
            sh=int(CAP//(o*100))*100
            if sh<=0: continue
            lst.append(dict(en=t,ex=int(ex_all[i]),i=int(i),f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
        if lst: by[t]=lst
    return by
def basket548(by,seed,cost):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']; cap*=1+tr['f']*(tr['r']-cost)
    return cap,taken
def control548(by,price,hold,cost):
    terms=[]
    for sd in range(1000,1030):
        rng=np.random.default_rng(sd); free=-1; cap=1.0
        for t in sorted(by):
            if t<=free: continue
            ex_tgt=t+hold-1
            if ex_tgt>=T: continue
            ex_all=np.minimum(_next[min(ex_tgt,T-1),jdx],min(ex_tgt+60,T-1))
            ok=(ex_all<T)&np.isfinite(C[ex_all,jdx])&(R[ex_all,jdx]>-0.095)
            elig=np.where(np.isfinite(O[t])&(O[t]>0)&(ISST[t]<0.5)&(Cf[t-1]>=price)&(O[t]<1.095*Cf[t-1])&ok)[0]
            elig=np.array([i for i in elig if int(CAP//(O[t,i]*100))>0])
            if len(elig)==0: continue
            i=int(elig[int(rng.integers(len(elig)))])
            o=O[t,i]; f=int(CAP//(o*100))*100*o/CAP; r=float(C[ex_all[i],i]/o-1)
            cap*=1+f*(r-cost); free=int(ex_all[i])
        terms.append(cap)
    return np.array(terms)
CELLS548=[("baseline",dict()),("pos0.32",dict(pos_thr=0.32)),("pos0.48",dict(pos_thr=0.48)),
 ("price2.4",dict(price=2.4)),("price3.6",dict(price=3.6)),
 ("hold4",dict(hold=4)),("hold6",dict(hold=6)),
 ("dedup144",dict(dedup=144)),("dedup216",dict(dedup=216))]
BY548={name:events548(**kw) for name,kw in CELLS548}; KW548=dict(CELLS548)
rr=[basket548(BY548["baseline"],sd,0.005) for sd in range(30)]
assert abs(float(np.median([x[0] for x in rr]))-1.9259)<0.00005,"548 replica failed"; print("REPLICA_OK 548 baseline=1.9259")
def win_by(by,a,b):
    # 入场限窗内且离场<=窗末 (防训练选参使用测试年价格; 测试年同口径)
    return {t:[x for x in v if x['ex']<=b] for t,v in by.items() if a<=t<=b and any(x['ex']<=b for x in v)}
def eval548(name,a,b,cost):
    by=win_by(BY548[name],a,b)
    runs=[basket548(by,sd,cost) for sd in range(30)]
    return by,runs,np.array([x[0] for x in runs])
chain548={"frozen":[],"reselected":[]}  # per fold terms c05
ev548={"frozen":[],"reselected":[]}
for (ty0,ty1,tey) in FOLDS:
    a,b=yrange(ty0,ty1); ta,tb=yrange(tey,tey)
    train_med={}
    for name,_ in CELLS548:
        _,_,terms=eval548(name,a,b,0.005); train_med[name]=float(np.median(terms))
    sel=max(CELLS548,key=lambda x:train_med[x[0]])[0]
    rank_frozen=1+sum(1 for v in train_med.values() if v>train_med["baseline"])
    test_med={}
    for name,_ in CELLS548:
        _,_,terms=eval548(name,ta,tb,0.005); test_med[name]=float(np.median(terms))
    for tag,name in (("frozen","baseline"),("reselected",sel)):
        meds={}; by=None; runs=None; terms=None
        for cost in (0.0025,0.005,0.01):
            by,runs,tc=eval548(name,ta,tb,cost); meds[cost]=float(np.median(tc))
            if cost==0.005: terms=tc
        dds=[]
        for _,tr in runs:
            eq=np.cumprod([1]+[1+x['f']*(x['r']-0.005) for x in tr]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        kw=KW548[name]
        ctrl=control548(by,kw.get('price',3.0),kw.get('hold',5),0.005)
        nev=sum(len(v) for v in by.values())
        print(f"FOLD548 test={tey} train={ty0}-{ty1} {tag} cell={name} train_med_c05={train_med[name]:.4f} frozen_train_rank={rank_frozen}/9 "
              f"test_events={nev} test_days={len(by)} trades_med={int(np.median([len(tr) for _,tr in runs]))} "
              f"test_c025={meds[0.0025]:.4f} test_c05={meds[0.005]:.4f} test_c10={meds[0.01]:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={float(np.median(dds)):.4f} "
              f"ctrl_med={float(np.median(ctrl)):.4f} diff_vs_ctrl_paired_t={tstat(terms-ctrl):.3f}")
        chain548[tag].append(terms); ev548[tag]+=[x for v in by.values() for x in v]
    print(f"ALLCELLS548 test={tey} " + " ".join(f"{name}:train{train_med[name]:.4f}/test{test_med[name]:.4f}" for name,_ in CELLS548))
for tag in ("frozen","reselected"):
    terms=np.prod(np.array(chain548[tag]),axis=0)
    wk={}
    for x in ev548[tag]: wk.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2],[]).append(x['r']-0.005)
    wt=tstat([np.mean(v) for v in wk.values()])
    print(f"CHAIN548 {tag} test2024-26 chained_med={float(np.median(terms)):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} week_t={wt:.3f} nweeks={len(wk)} events={len(ev548[tag])}")
tf=np.prod(np.array(chain548["frozen"]),axis=0); tr_=np.prod(np.array(chain548["reselected"]),axis=0)
print(f"CHAIN548 diff_reselected_minus_frozen_paired_t={tstat(tr_-tf):.3f} (same seeds)")
print("NOTE (a)frozen yearly = full-sample-selected rule description, not OOS; (b)rolling reselection within full-sample-derived grid = pseudo-OOS, cannot upgrade; true OOS requires rule+grid frozen before test period / forward paper")
print("formal_pass=0 (rolling pseudo-OOS audit only; no test-year tuning, paper-only candidates unchanged)")
