"""2722 R3(W4)参数邻域: 冻结W4(P1: 前日首板涨停>=9.5%,前2日未涨停,rp60<=0.5,价>=3,
次日开盘落前收[0.96,0.97]买,单槽1万整手,次日收盘卖跌停顺延)每参数+-20%逐一网格(OAT),
列终值中位与最差格. 不挑最优格包装策略. 五线+奇偶分半门槛同1637. 纸面研究不下单."""
import os, numpy as np, pandas as pd
W=os.path.expanduser("~/workspace/18w-work")
MAIN3=("600","601","603","605","000","001","002","003")
d=np.load(f"{W}/data/cache_full5_v2.npz"); b=np.load(f"{W}/bs_aligned_v2.npz")
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
ISST=b["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in MAIN3 for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())}")
RP={}
for w in (48,60,72):
    Hx=pd.DataFrame(H).rolling(w,min_periods=1).max().values
    Lx=pd.DataFrame(L).rolling(w,min_periods=1).min().values
    RP[w]=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW entry {days[a]}..{days[bnd]} days={bnd-a+1}")
# 主板等权对照
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
ew_eq=np.cumprod(1+mret[a:bnd+1]); print(f"EW terminal={ew_eq[-1]:.4f}")

BASE=dict(lu=0.095,rp=0.5,rpw=60,lo=0.96,hi=0.97,px=3.0,nolu=1)
def events(p,half=None):
    LU=valid&(R>=p['lu']); rp=RP[p['rpw']]; by={}
    hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
    for en in range(max(a,2),bnd):
        ok=LU[en-1]&main&hm&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=p['px'])&np.isfinite(rp[en-1])&(rp[en-1]<=p['rp'])
        for k in range(1,p['nolu']+1): ok&=~LU[en-1-k]
        lst=[]
        for i in np.where(ok)[0]:
            if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
            op=O[en,i]/Cf[en-1,i]
            if not (p['lo']<=op<=p['hi']): continue
            x=en+1
            while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
            if x>=T: continue
            lst.append((int(i),x))
        if lst: by[en]=lst
    return by
def run(by,cost,seed,aa=None,bb=None):
    aa=a if aa is None else aa; bb=bnd if bb is None else bb
    rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(bb-aa+1); cur=None; free=-1; facs=[]; entries=[]
    for t in range(aa,bb+1):
        if cur and t>=cur[2]:
            i,en,x,px,f=cur; r=Cf[x,i]/px-1; cap*=(1+f*(r-cost)); facs.append(1+f*(r-cost)); free=x; cur=None
        if cur is None and t>free and t in by and t<bb:
            lst=by[t]; i,x=lst[int(rng.choice(len(lst)))]; px=O[t,i]
            sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
            cur=(i,t,min(x,bb),px,f); entries.append(t)
        eq[t-aa]=cap*(1+cur[4]*(Cf[t,cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i,en,x,px,f=cur; r=Cf[bb,i]/px-1; facs.append(1+f*(r-cost)); eq[-1]=cap*(1+f*(r-cost))
    return eq,facs,entries
def stats(by,cost=0.005,seeds=range(30)):
    terms=[];eqs=[];ntr=[];allfac=[]
    for s in seeds:
        eq,facs,_=run(by,cost,s); terms.append(eq[-1]); eqs.append(eq); ntr.append(len(facs)); allfac.append(facs)
    terms=np.array(terms)
    dd=np.median([ (eq/np.maximum.accumulate(eq)-1).min() for eq in eqs])
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd=float(dd),ntr=float(np.median(ntr)),terms=terms,eqs=eqs,facs=allfac)
def slices(by):
    out={}
    for name,(s,e) in dict(seg21_23=("2021-01-04","2023-12-29"),seg24_26=("2024-01-02","2026-11-30")).items():
        aa,bb=di[s],di[e]; out[name]=float(np.median([run(by,0.005,sd,aa,bb)[0][-1] for sd in range(30)]))
    yrs={}
    for y in range(2021,2027):
        ds=[i for i,x in enumerate(days) if x.startswith(str(y)) and a<=i<=bnd]
        yrs[y]=float(np.median([run(by,0.005,sd,ds[0],ds[-1])[0][-1] for sd in range(30)]))
    return out,yrs
def weekly_t(eqs):
    # 周五锚: 每周最后交易日
    wk={}
    for i in range(a,bnd+1):
        dt=pd.Timestamp(days[i]); wk.setdefault((dt.isocalendar()[0],dt.isocalendar()[1]),[]).append(i)
    idx=np.array([v[-1] for v in wk.values()])
    ew_w=np.diff(np.log(np.concatenate([[1.],ew_eq[idx-a]])))
    ts=[];ts0=[]
    for eq in eqs:
        w=np.diff(np.log(np.concatenate([[1.],eq[idx-a]])))
        for arr,acc in ((w-ew_w,ts),(w,ts0)):
            acc.append(arr.mean()/(arr.std(ddof=1)/np.sqrt(len(arr))) if arr.std()>0 else 0)
    return len(idx),float(np.median(ts)),float(np.median(ts0))
def random_ctrl(entries,half=None):
    rng=np.random.default_rng(1000); terms=[]
    hm=np.ones(N,bool) if half is None else np.array([int(s[-1])%2==half for s in syms])
    for s in range(30):
        cap=1.0
        for en in entries:
            pool=np.where(main&hm&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
            if len(pool)==0: continue
            i=int(rng.choice(pool)); px=O[en,i]; x=en+1
            while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
            if x>=T: continue
            sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.
            cap*=(1+f*(Cf[min(x,bnd),i]/px-1-0.005))
        terms.append(cap)
    return float(np.median(terms))
def boot_p10(facs_list):
    rng=np.random.default_rng(20261211); out=[]
    for facs in facs_list:
        f=np.array(facs)
        if len(f)==0: continue
        idx=rng.integers(0,len(f),size=(500,len(f))); out.append(np.prod(f[idx],axis=1))
    allv=np.concatenate(out); return float(np.percentile(allv,10)),float(np.median(allv)),float((allv<1).mean())

# ---- 网格 OAT ----
grid=[("BASE冻结",dict(BASE))]
for name,key,vals in [("涨停阈值lu","lu",[0.076,0.114]),("rp60上限","rp",[0.4,0.6]),
    ("rp窗口","rpw",[48,72]),("带宽下沿lo(跌幅4%+-20%)","lo",[0.952,0.968]),
    ("带宽上沿hi(跌幅3%+-20%)","hi",[0.964,0.976]),("价下限","px",[2.4,3.6]),
    ("前未涨停天数nolu(类别邻域)","nolu",[0,2])]:
    for v in vals:
        p=dict(BASE); p[key]=v; grid.append((f"{name}={v}",p))
print(f"GRID cells={len(grid)} (OAT: 7参数x2邻域+基格; 持仓1日+-20%非整数固定; 每格种子0-29x成本3档)")
cells={}
for name,p in grid:
    by=events(p); cand=sum(len(v) for v in by.values())
    st={c:stats(by,c) for c in (0.0025,0.005,0.01)}
    cells[name]=(p,by,st,cand)
    print(f"CELL {name} cand={cand} entrydays={len(by)} ntr_med={st[0.005]['ntr']:.0f} "
          f"med025={st[0.0025]['med']:.4f} med05={st[0.005]['med']:.4f} med10={st[0.01]['med']:.4f} "
          f"p10={st[0.005]['p10']:.4f} p90={st[0.005]['p90']:.4f} dd={st[0.005]['dd']:.4f}")
worst=min(cells,key=lambda k:cells[k][2][0.005]['med'])
best=max(cells,key=lambda k:cells[k][2][0.005]['med'])
print(f"WORST {worst} med05={cells[worst][2][0.005]['med']:.4f}")
print(f"BEST(仅报不包装) {best} med05={cells[best][2][0.005]['med']:.4f}")
for name in ("BASE冻结",worst):
    p,by,st,cand=cells[name]; seg,yrs=slices(by); nw,tv,t0=weekly_t(st[0.005]['eqs'])
    _,_,entries=run(by,0.005,0); rc=random_ctrl(entries); bp,bm,bf=boot_p10(st[0.005]['facs'])
    print(f"DETAIL {name} seg21_23={seg['seg21_23']:.4f} seg24_26={seg['seg24_26']:.4f} "
          f"years="+" ".join(f"{y}:{yrs[y]:.4f}" for y in yrs)+
          f" weeks={nw} weekly_t_vsEW_med={tv:.3f} weekly_t_vs0_med={t0:.3f} EW={ew_eq[-1]:.4f} "
          f"rand_ctrl_med={rc:.4f} rand_incr={st[0.005]['med']-rc:.4f} boot_p10={bp:.4f} boot_med={bm:.4f} boot_frac_lt1={bf:.4f} "
          f"ge2_seeds={int((st[0.005]['terms']>=2).sum())}/30")
    L=[st[0.005]['med']>1.44, seg['seg21_23']>1 and seg['seg24_26']>1, st[0.005]['p10']>1,
       st[0.005]['med']-rc>0.2, bp>1]
    print(f"FIVELINE {name} L1med>1.44={L[0]} L2segs>1={L[1]} L3p10>1={L[2]} L4incr>0.2={L[3]} L5bootp10>1={L[4]} score={sum(L)}/5")
# ---- 基格奇偶分半五线 ----
for half,label in ((1,"奇"),(0,"偶")):
    by=events(BASE,half=half); st=stats(by,0.005); seg,yrs=slices(by)
    _,_,entries=run(by,0.005,0); rc=random_ctrl(entries,half=half); bp,bm,bf=boot_p10(st['facs'])
    st25=stats(by,0.0025); st10=stats(by,0.01)
    L=[st['med']>1.44, seg['seg21_23']>1 and seg['seg24_26']>1, st['p10']>1, st['med']-rc>0.2, bp>1]
    print(f"HALF {label} cand={sum(len(v) for v in by.values())} ntr_med={st['ntr']:.0f} med025={st25['med']:.4f} med05={st['med']:.4f} med10={st10['med']:.4f} "
          f"p10={st['p10']:.4f} p90={st['p90']:.4f} dd={st['dd']:.4f} seg={seg['seg21_23']:.4f}/{seg['seg24_26']:.4f} "
          f"rand={rc:.4f} incr={st['med']-rc:.4f} boot_p10={bp:.4f} score={sum(L)}/5 L={L}")
print("ROLLING_OOS 冻结参数无重估: 2024/2025/2026逐年切片即伪滚动(参数全样本选定,非真OOS); 见DETAIL years")
print("DONE")
