"""514 W4滚动样本外与参数邻域:正式判定是否达标(是/否).

W4中心格继承510/57/116:前日首板涨停且前2日未涨停,rp60<=0.5,次日开盘落
前收96-97%买入,次日收盘卖(跌停/停牌顺延),单票1万整手占比f,30种子单票篮子.
基线须复现0.5%终值中位3.7996.
邻域(小邻域,9格):开盘带[0.955,0.965]/[0.96,0.97]/[0.965,0.975] x rp60 0.4/0.5/0.6.
滚动OOS:前3年训练(9格中按训练期0.5%终值中位选参)->测下1年,
三折 train2021-23/test2024, 2022-24/2025, 2023-25/2026(至11-30).
判定线(预先写死):
 L1 扣0.5%全期终值中位>=2
 L2 两段2021-23/2024-26(周曲线切分)均>1
 L3 滚动OOS成立:三折拼接(逐种子连乘)中位>1 且 每折测试年中位>1
 L4 邻域平台(诊断):8个邻格终值中位>=2 且 至少半数邻格>=2
正式达标 = L1&L2&L3;L4单列诊断.对照:主板等权(510 BASE472口径)+同期随机
(同入场日随机主板非ST价>=3票开盘买次日收盘卖,同篮子时序).
需本地v2面板 ~/workspace/18w-work.纸面研究,不下单.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; di={x:i for i,x in enumerate(days)}
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12)
S,E=di["2021-01-04"],di["2026-11-30"]; ND=E-S+1
print(f"WINDOW {days[S]}..{days[E]} ndays={ND}")
COSTS=np.array([0.0025,0.005,0.01]); NSEED=30
BANDS=[(0.955,0.965),(0.96,0.97),(0.965,0.975)]; RPS=[0.4,0.5,0.6]
CONFIGS=[(b,r) for b in BANDS for r in RPS]; CENTRE=((0.96,0.97),0.5)

# ---- 事件生成(9格共用候选底座) ----
base_by_day={}
for en in range(S,E):
    cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&~ISST[en-1]
                 &(Cf[en-1]>=3)&np.isfinite(rp60[en-1]))[0]
    lst=[]
    for i in cnd:
        if not np.isfinite(O[en,i]): continue
        op=O[en,i]/Cf[en-1,i]
        x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        lst.append((int(i),float(op),float(rp60[en-1,i]),x,float(C[x,i]/p-1),float(f)))
    if lst: base_by_day[en]=lst
def events(cfg):
    (lo,hi),rp=cfg; ev=[]
    for en,lst in base_by_day.items():
        for i,op,r,x,ret,f in lst:
            if lo<=op<=hi and r<=rp:
                ev.append(dict(en=en,ex=x,ret=ret,f=f,i=i))
    return ev
EV={cfg:events(cfg) for cfg in CONFIGS}
for cfg in CONFIGS:
    print(f"FUNNEL cfg band={cfg[0]} rp60<={cfg[1]} events={len(EV[cfg])}")

def basket(ev,s,e,costs=COSTS,curve=False):
    """单票篮子:入场日en in [s,e],非重叠顺序取票(rng.choice,510口径),30种子.
    返回 fin(seed,cost), ntr(seed)[, daily curves(seed,day,cost) 仅全期]."""
    by={}
    for c in ev:
        if s<=c["en"]<=e: by.setdefault(c["en"],[]).append(c)
    fin=np.zeros((NSEED,len(costs))); ntr=np.zeros(NSEED)
    curves=np.ones((NSEED,ND,len(costs))) if curve else None
    for sd in range(NSEED):
        rng=np.random.default_rng(sd); free=-1; taken=[]
        for en in sorted(by):
            if en<=free: continue
            lst=by[en]; c=lst[int(rng.choice(len(lst)))]
            taken.append(c); free=c["ex"]
        ntr[sd]=len(taken); cap=np.ones(len(costs))
        if not curve:
            for c in taken: cap=cap*(1+c["f"]*(c["ret"]-costs))
            fin[sd]=cap; continue
        cur=None; ti=0
        for t in range(S,E+1):
            while ti<len(taken) and taken[ti]["en"]<=t and cur is None:
                cur=taken[ti]; ti+=1
            if cur is not None and t>=cur["en"]:
                if t>=cur["ex"]:
                    cap=cap*(1+cur["f"]*(cur["ret"]-costs)); curves[sd,t-S]=cap; cur=None
                else:
                    fac=(1+cur["ret"])*Cf[t,cur["i"]]/Cf[cur["ex"],cur["i"]]
                    curves[sd,t-S]=cap*(1+cur["f"]*(fac-1))
            else:
                curves[sd,t-S]=cap
        fin[sd]=cap
    return (fin,ntr,curves) if curve else (fin,ntr)

def med(a): return float(np.median(a))
def q(a,p): return float(np.percentile(a,p))
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def tstat(x):
    x=np.asarray(x,float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 and x.std(ddof=1)>0 else float('nan')

# ---- 中心格全期 + 周曲线 ----
fin_c,ntr_c,cur_c=basket(EV[CENTRE],S,E,curve=True)
print(f"CENTRE ntr_med={int(np.median(ntr_c))} events={len(EV[CENTRE])}")
for ci,lab in enumerate(["0.25%","0.5%","1%"]):
    print(f"CENTRE@{lab} term_med={med(fin_c[:,ci]):.4f} p10={q(fin_c[:,ci],10):.4f} p90={q(fin_c[:,ci],90):.4f}")
print(f"BASELINE_CHECK centre_0.5={med(fin_c[:,1]):.4f} expected=3.7996")
wk_key=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]]
last_idx={}
for i,k in enumerate(wk_key): last_idx[k]=i
wkeys=sorted(last_idx); wpos=np.array([last_idx[k] for k in wkeys])
wyear=np.array([int(days[S+i][:4]) for i in wpos])
def weekly_ret(c1):
    lv=c1[wpos]; prev=np.concatenate([[1.0],lv[:-1]]); return lv/prev-1
WK=np.array([[weekly_ret(cur_c[sd,:,ci]) for ci in range(3)] for sd in range(NSEED)]) # seed,cost,week
def seg_years(wkret):
    eq=np.concatenate([[1.0],np.cumprod(1+wkret)])
    yrs={}
    for y in range(2021,2027):
        idx=np.where(wyear==y)[0]
        yrs[y]=float(eq[idx[-1]+1]/eq[idx[0]]) if len(idx) else float('nan')
    seg1=yrs[2021]*yrs[2022]*yrs[2023]; seg2=yrs[2024]*yrs[2025]*yrs[2026]
    return seg1,seg2,yrs
seg=np.array([seg_years(WK[sd,1])[:2] for sd in range(NSEED)])
yrs=np.array([[seg_years(WK[sd,1])[2][y] for y in range(2021,2027)] for sd in range(NSEED)])
mdd_w=np.array([mdd(np.concatenate([[1.0],np.cumprod(1+WK[sd,1])])) for sd in range(NSEED)])
wk_t=np.array([tstat(WK[sd,1]) for sd in range(NSEED)])
print(f"WEEKS n={len(wkeys)} {wkeys[0]}..{wkeys[-1]}")
print(f"CENTRE_WK@0.5% mdd_med={med(mdd_w):.4f} seg21-23_med={med(seg[:,0]):.4f} seg24-26_med={med(seg[:,1]):.4f} "
      f"years_med={'/'.join(f'{med(yrs[:,j]):.4f}' for j in range(6))} wk_t_med={med(wk_t):.2f} "
      f"wk_mean_med={med(WK[:,:, :].mean(2)[:,1])*100:.4f}%")

# ---- 对照:主板等权(510口径)+同期随机 ----
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq=np.ones(ND); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
base_g,base_c=base_curve(0.0),base_curve(0.005)
wk_base=weekly_ret(base_g)
print(f"BASE_EW gross_term={base_g[-1]:.4f} mdd={mdd(base_g):.4f} cost0.5_term={base_c[-1]:.4f}")
diff_ew=np.array([tstat(WK[sd,1]-wk_base) for sd in range(NSEED)])
print(f"DIFF centre_minus_EWgross weekly t_med={med(diff_ew):.2f}")
# 同期随机:同中心格入场日集合,随机主板非ST价>=3可交易票,开盘买次日收盘卖
rand_pool={}
for en in sorted({c['en'] for c in EV[CENTRE]}):
    idx=np.where(main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
    rand_pool[en]=idx
def rand_events(seed):
    rng=np.random.default_rng(10000+seed); ev=[]
    for en,idx in rand_pool.items():
        i=int(idx[rng.integers(len(idx))]); x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        ev.append(dict(en=en,ex=x,ret=float(C[x,i]/p-1),f=float(f),i=i))
    return ev
rand_fin=[]; rand_wk=[]
for sd in range(NSEED):
    f1,_,cv=basket(rand_events(sd),S,E,curve=True)  # 篮子内rng种子sd与中心配对
    rand_fin.append(f1[sd]); rand_wk.append(weekly_ret(cv[sd,:,1]))
rand_fin=np.array(rand_fin); rand_wk=np.array(rand_wk)
diff_rand=np.array([tstat(WK[sd,1]-rand_wk[sd]) for sd in range(NSEED)])
print(f"RANDOM_SYNC@0.5% term_med={med(rand_fin[:,1]):.4f} p10={q(rand_fin[:,1],10):.4f} p90={q(rand_fin[:,1],90):.4f}")
print(f"DIFF centre_minus_RANDOM weekly t_med={med(diff_rand):.2f}")

# ---- 邻域9格全期 ----
grid={}
for cfg in CONFIGS:
    f1,n1=basket(EV[cfg],S,E)
    grid[cfg]=f1
    print(f"GRID band={cfg[0]} rp60<={cfg[1]} events={len(EV[cfg])} ntr_med={int(np.median(n1))} "
          f"term_med 0.25/0.5/1%={med(f1[:,0]):.4f}/{med(f1[:,1]):.4f}/{med(f1[:,2]):.4f} "
          f"p10_0.5={q(f1[:,1],10):.4f} p90_0.5={q(f1[:,1],90):.4f}")
neigh=[med(grid[cfg][:,1]) for cfg in CONFIGS if cfg!=CENTRE]
print(f"NEIGHBOURS n=8 term_med_of_neighbours={med(np.array(neigh)):.4f} min={min(neigh):.4f} max={max(neigh):.4f} "
      f"share_ge2={np.mean(np.array(neigh)>=2):.4f} centre={med(fin_c[:,1]):.4f} centre_over_neighmed={med(fin_c[:,1])/med(np.array(neigh)):.4f}")

# ---- 滚动OOS:前3年选参测下1年 ----
def yrange(y0,y1):
    s=di[[x for x in days if x[:4]==str(y0)][0]]; e=di[[x for x in days if x[:4]==str(y1)][-1]]
    return max(s,S),min(e,E)
folds=[((2021,2023),2024),((2022,2024),2025),((2023,2025),2026)]
sel_test=np.ones(NSEED); fix_test=np.ones(NSEED); fold_med=[]; fix_med=[]
for (ty0,ty1),test_y in folds:
    ts,te=yrange(ty0,ty1); xs,xe=yrange(test_y,test_y)
    train_med={}
    for cfg in CONFIGS:
        f1,_=basket(EV[cfg],ts,te,costs=np.array([0.005]))
        train_med[cfg]=med(f1[:,0])
    chosen=max(CONFIGS,key=lambda c:train_med[c])
    fsel,nsel=basket(EV[chosen],xs,xe,costs=np.array([0.005]))
    ffix,nfix=basket(EV[CENTRE],xs,xe,costs=np.array([0.005]))
    sel_test*=fsel[:,0]; fix_test*=ffix[:,0]
    fold_med.append(med(fsel[:,0])); fix_med.append(med(ffix[:,0]))
    print(f"FOLD train{ty0}-{ty1} test{test_y} chosen_band={chosen[0]} chosen_rp60<={chosen[1]} "
          f"train_med_chosen={train_med[chosen]:.4f} train_med_centre={train_med[CENTRE]:.4f} "
          f"test_med_chosen={med(fsel[:,0]):.4f} test_p10={q(fsel[:,0],10):.4f} test_p90={q(fsel[:,0],90):.4f} ntr_med={int(np.median(nsel))} "
          f"test_med_fixed_centre={med(ffix[:,0]):.4f} ntr_fixed_med={int(np.median(nfix))}")
    print("FOLD_TRAIN_GRID "+" ".join(f"{c[0]}/{c[1]}={train_med[c]:.4f}" for c in CONFIGS))
print(f"ROLLING_OOS spliced2024-26 chosen term_med={med(sel_test):.4f} p10={q(sel_test,10):.4f} p90={q(sel_test,90):.4f} "
      f"fold_meds={'/'.join(f'{x:.4f}' for x in fold_med)} min_fold_med={min(fold_med):.4f}")
print(f"ROLLING_FIXED centre_same_period term_med={med(fix_test):.4f} p10={q(fix_test,10):.4f} p90={q(fix_test,90):.4f} "
      f"fold_meds={'/'.join(f'{x:.4f}' for x in fix_med)}")

# ---- 正式判定 ----
L1=med(fin_c[:,1])>=2; L2=med(seg[:,0])>1 and med(seg[:,1])>1
L3=med(sel_test)>1 and min(fold_med)>1
L4=med(np.array(neigh))>=2 and np.mean(np.array(neigh)>=2)>=0.5
print(f"GATE L1_term_med_ge2={'YES' if L1 else 'NO'} value={med(fin_c[:,1]):.4f}")
print(f"GATE L2_both_segments_gt1={'YES' if L2 else 'NO'} seg={med(seg[:,0]):.4f}/{med(seg[:,1]):.4f}")
print(f"GATE L3_rolling_oos={'YES' if L3 else 'NO'} spliced={med(sel_test):.4f} min_fold={min(fold_med):.4f}")
print(f"GATE L4_neighbourhood_platform_diagnostic={'YES' if L4 else 'NO'} neigh_med={med(np.array(neigh)):.4f} share_ge2={np.mean(np.array(neigh)>=2):.4f}")
print(f"VERDICT formal_gate_L1_L2_L3={'YES' if (L1 and L2 and L3) else 'NO'}")
print("TRIALS grid=9 configs x3 costs full-period + rolling 3 folds x9 train-select + centre/random/EW; "
      "centre inherited 57/116/510, neighbourhood/rolling definitions fixed in docstring before run; "
      "historical cumulative ~15000 param sets (LESSONS) not erased")
print("NOTE 2026 test year ends 2026-11-30 (data end); train selection by median terminal only, "
      "selection noise across 30 seeds unverified beyond p10/p90; Cf split-adjusted only, dividend unverified; "
      "slippage beyond cost unverified; earnings-loss filter no field unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
