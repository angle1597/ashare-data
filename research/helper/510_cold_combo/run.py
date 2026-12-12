"""510 冷门池(497干净口径)与R1/R2/W4相关性与合并组合回撤.

腿定义(全部继承,本项零参数搜索):
- COLD: 497冷门干净口径原样复算(8槽,持10日,门=主板等权>MA20前日,信号t-1->t收盘价锚入场,
  涨停封死剔除,跌停顺延),30种子. 基线须复现497: 0.25/0.5/1%中位2.3819/1.9264/1.2667.
- W4: 57项引擎原样(前日首板涨停,前2日未涨停,rp60<=0.5,开盘96-97%买,次日收盘卖,1万整手f,
  单票篮子30种子). 基线须复现57/116: 5.3617/3.7996/1.9034.
- R1: 09 S9A事件表events_r1.csv(647笔,池内分流t+2开盘买持5日),单票篮子30种子,
  f=1万整手占比(原43篮子rng顺序未随附,选票rng为本项rng.integers,终值只要求量级对齐439:0.0049/0.0037/0.0022).
- R2: 103合并事件表events_r2.csv(5227笔,公告后首可买开盘买持5日ret5),单票篮子30种子,
  rng顺序同103 basket(). 基线须复现439: 0.0185/0.0103/0.0032.
组合: 袖级等权,周频再平衡(周收益=各腿周简单收益均值,连乘);相关=周收益Pearson,30种子配对中位.
对照: 主板等权(497 BASE472口径)+497随机elig冷门. 纸面研究,不下单.
需本地v2面板 ~/workspace/18w-work + 同目录events_r1/r2.csv.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__))
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; di={x:i for i,x in enumerate(days)}; cidx={s[-6:]:i for i,s in enumerate(syms)}
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S,E=di["2021-01-04"],di["2026-11-30"]; ND=E-S+1
print(f"WINDOW {days[S]}..{days[E]} ndays={ND} gate_above_s_days={int(above[S-1:E-1].sum())}")
cand=[None]*T; cand_rand=[None]*T; gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
for t in range(S,E):
    if above[t-1]:
        idx=np.where(mask[t-1]&traded[t]&~luS[t])[0]
        if len(idx): cand[t]=idx
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
print(f"FUNNEL cold_cand_cells={sum(len(c) for c in cand if c is not None)} rand_cells={sum(len(c) for c in cand_rand if c is not None)}")

COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]; NSEED=30
def run_port(cand_,seeds,K=8,Hd=10):
    nc=len(COSTS); fin=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds)); curves=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,nc),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K; eq=np.zeros((ND,nc)); tl=0
        for t in range(S,E+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    cap[j]*=(P[t,i]/P[ent[j],i]-COSTS); tl+=1; hold[j]=-1
            if t<E and gate[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-S]=v.sum(0)
        fin[si]=eq[-1]; curves.append(eq); ntr[si]=tl
    return np.array(curves),fin,ntr  # curves seed,day,cost

# ---- W4 events (57 engine) ----
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12)
evw4=[]
for en in range(S,E):
    cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&~ISST[en-1]
                 &(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5))[0]
    for i in cnd:
        op=O[en,i]/Cf[en-1,i] if np.isfinite(O[en,i]) else np.nan
        if not (0.96<=op<=0.97): continue
        x=en+1
        while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        evw4.append(dict(en=en,ex=x,ret=float(C[x,i]/p-1),f=float(f),i=int(i)))
# ---- R1/R2 events ----
evr1=[]
for r in pd.read_csv(f"{HERE}/events_r1.csv").itertuples():
    en,ex=di[str(r.entry_date)[:10]],di[str(r.exit_date)[:10]]
    p=float(r.entry_open); sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
    evr1.append(dict(en=en,ex=ex,ret=float(r.exit_price/p-1),f=float(f),i=cidx[str(r.sym)[-6:]]))
evr2=[]
for r in pd.read_csv(f"{HERE}/events_r2.csv",dtype={"code":str}).itertuples():
    en,ex=di[str(r.entry_date)[:10]],di[str(r.exit5_date)[:10]]
    evr2.append(dict(en=en,ex=ex,ret=float(r.ret5),f=1.0,i=cidx[str(r.code).zfill(6)]))
print(f"FUNNEL events W4={len(evw4)} R1={len(evr1)} R2={len(evr2)}")

def basket_curves(cands,choice=False):
    """单票篮子日频MTM曲线(57 basket_curves口径);choice=True用rng.choice(W4原口径),否则rng.integers(103口径)."""
    by_day={}
    for c in cands: by_day.setdefault(c["en"],[]).append(c)
    curves=np.ones((NSEED,ND,len(COSTS))); ntr=np.zeros(NSEED); active=np.zeros((NSEED,ND))
    for sd in range(NSEED):
        rng=np.random.default_rng(sd); free=-1; taken=[]
        for en in sorted(by_day):
            if en<=free or en>E: continue
            lst=by_day[en]
            c=lst[int(rng.choice(len(lst))) if choice else int(rng.integers(len(lst)))]
            taken.append(c); free=c["ex"]
        ntr[sd]=len(taken); cap=np.ones(len(COSTS)); cur=None; ti=0
        for t in range(S,E+1):
            while ti<len(taken) and taken[ti]["en"]<=t and cur is None:
                cur=taken[ti]; ti+=1
            if cur is not None and t>=cur["en"]:
                active[sd,t-S]=1
                if t>=cur["ex"]:
                    cap=cap*(1+cur["f"]*(cur["ret"]-COSTS)); curves[sd,t-S]=cap; cur=None
                else:
                    fac=(1+cur["ret"])*Cf[t,cur["i"]]/Cf[cur["ex"],cur["i"]]
                    curves[sd,t-S]=cap*(1+cur["f"]*(fac-1))
            else:
                curves[sd,t-S]=cap
    return curves,ntr,active

cold_cur,cold_fin,cold_ntr=run_port(cand,range(NSEED))
rand_cur,rand_fin,rand_ntr=run_port(cand_rand,range(1000,1000+NSEED))
w4_cur,w4_ntr,w4_act=basket_curves(evw4,choice=True)
r1_cur,r1_ntr,r1_act=basket_curves(evr1)
r2_cur,r2_ntr,r2_act=basket_curves(evr2)
LEGS={"COLD497":cold_cur,"W4":w4_cur,"R1":r1_cur,"R2":r2_cur}
NTR={"COLD497":cold_ntr,"W4":w4_ntr,"R1":r1_ntr,"R2":r2_ntr}
ACT={"W4":w4_act,"R1":r1_act,"R2":r2_act}
for nm in LEGS:
    print(f"LEG {nm} ntr_med={int(np.median(NTR[nm]))}"+(f" active_share={ACT[nm].mean():.4f}" if nm in ACT else ""))

# ---- 主板等权对照(497 BASE472) ----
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
print(f"BASE472 gross_term={base_g[-1]:.4f} mdd={(base_g/np.maximum.accumulate(base_g)-1).min():.4f} "
      f"cost0.5_term={base_c[-1]:.4f} RANDOM497_0.5 med={np.median(rand_fin[:,1]):.4f} p10={np.percentile(rand_fin[:,1],10):.4f} p90={np.percentile(rand_fin[:,1],90):.4f}")

# ---- 周收益 ----
wk_key=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]]
last_idx={}
for i,k in enumerate(wk_key): last_idx[k]=i
wkeys=sorted(last_idx); wpos=np.array([last_idx[k] for k in wkeys])
def weekly_ret(curve1d):
    lv=curve1d[wpos]; prev=np.concatenate([[1.0],lv[:-1]])
    return lv/prev-1
print(f"WEEKS n={len(wkeys)} {wkeys[0]}..{wkeys[-1]}")
WK={nm:np.array([[weekly_ret(LEGS[nm][sd,:,ci]) for ci in range(3)] for sd in range(NSEED)]) for nm in LEGS}  # seed,cost,week
wk_base=weekly_ret(base_g); wk_base_c=weekly_ret(base_c)
wk_rand=np.array([weekly_ret(rand_cur[sd,:,1]) for sd in range(NSEED)])

def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def seg_year(eq_wk):
    """eq_wk: 周曲线(含起点1). 返回两段/逐年因子(按周所属年切分)."""
    yrs=np.array([k[0] for k in wkeys])
    def fac(sel):
        idx=np.where(sel)[0]
        if len(idx)==0: return np.nan
        a=eq_wk[idx[0]]; b=eq_wk[idx[-1]+1]; return b/a
    return fac(yrs<=2023),fac(yrs>=2024),[fac(yrs==y) for y in range(2021,2027)]
def stats_line(name,wk_seed):  # wk_seed: seed,week weekly returns
    eq=np.cumprod(1+wk_seed,axis=1); eq0=np.concatenate([np.ones((len(wk_seed),1)),eq],axis=1)
    term=eq[:,-1]; mdds=np.array([mdd(eq0[i]) for i in range(len(wk_seed))])
    s1=np.array([seg_year(eq0[i])[0] for i in range(len(wk_seed))])
    s2=np.array([seg_year(eq0[i])[1] for i in range(len(wk_seed))])
    yr=np.array([seg_year(eq0[i])[2] for i in range(len(wk_seed))])
    ex=wk_seed-wk_base; tt=np.array([stats.ttest_1samp(ex[i],0).statistic for i in range(len(wk_seed))])
    wk_t=np.array([stats.ttest_1samp(wk_seed[i],0).statistic for i in range(len(wk_seed))])
    print(f"STAT {name} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
          f"mdd_wk_med={np.median(mdds):.4f} seg21-23_med={np.median(s1):.4f} seg24-26_med={np.median(s2):.4f} "
          f"years_med="+"/".join(f"{np.median(yr[:,j]):.4f}" for j in range(6))+
          f" wk_t_med={np.median(wk_t):.2f} vsEWgross_t_med={np.median(tt):.2f} wk_mean_med={np.median(wk_seed.mean(1))*100:.4f}% wk_std_med={np.median(wk_seed.std(1,ddof=1))*100:.4f}%")
    return term,mdds

for nm in LEGS:
    for ci in range(3):
        stats_line(f"LEG_{nm}@{CLAB[ci]}",WK[nm][:,ci,:])
# 基线对齐检查(日频终值中位)
for nm,exp in (("COLD497",[2.3819,1.9264,1.2667]),("W4",[5.3617,3.7996,1.9034]),
               ("R1",[0.0049,0.0037,0.0022]),("R2",[0.0185,0.0103,0.0032])):
    got=[float(np.median(LEGS[nm][:,-1,ci])) for ci in range(3)]
    print(f"BASELINE {nm} daily_term_med="+"/".join(f"{g:.4f}" for g in got)+" expected="+"/".join(f"{e:.4f}" for e in exp))
# 相关(0.5%主格+三档)
names=list(LEGS)
for ci in range(3):
    for a in range(len(names)):
        for b in range(a+1,len(names)):
            cs=[np.corrcoef(WK[names[a]][sd,ci],WK[names[b]][sd,ci])[0,1] for sd in range(NSEED)]
            print(f"CORR@{CLAB[ci]} {names[a]}~{names[b]} med={np.median(cs):.4f} p10={np.percentile(cs,10):.4f} p90={np.percentile(cs,90):.4f}")
# 下跌周相关(0.5%,主板等权周收益<0)
down=wk_base<0
print(f"DOWNWEEKS n={int(down.sum())}/{len(wkeys)}")
for a in range(len(names)):
    for b in range(a+1,len(names)):
        cs=[np.corrcoef(WK[names[a]][sd,1][down],WK[names[b]][sd,1][down])[0,1] for sd in range(NSEED)]
        print(f"CORR_DOWN@0.5% {names[a]}~{names[b]} med={np.median(cs):.4f}")
# 组合:周再平衡等权
COMBOS={"COLD+W4":["COLD497","W4"],"COLD+R1":["COLD497","R1"],"COLD+R2":["COLD497","R2"],
        "COLD+W4+R1+R2":["COLD497","W4","R1","R2"],"W4+R1+R2":["W4","R1","R2"]}
for cname,members in COMBOS.items():
    for ci in range(3):
        wk=np.mean([WK[m][:,ci,:] for m in members],axis=0)
        stats_line(f"COMBO_{cname}@{CLAB[ci]}",wk)
# 组合 vs 随机冷门腿替换对照(0.5%): COLD换成RANDOM497的COLD+W4
wk=np.mean([wk_rand,WK["W4"][:,1,:]],axis=0); stats_line("COMBO_RANDCOLD+W4@0.5%",wk)
ex=np.mean([WK["COLD497"][:,1,:],WK["W4"][:,1,:]],axis=0)-wk
tt=[stats.ttest_1samp(ex[i],0).statistic for i in range(NSEED)]
print(f"DIFF COLD+W4 minus RANDCOLD+W4 weekly t_med={np.median(tt):.2f} mean_diff_med={np.median(ex.mean(1))*100:.4f}%")
print("TRIALS combos=5 equal-weight weekly-rebalanced x3 costs + corr 6 pairs x3 + down-week corr; leg params all inherited (497/57-116/09/103), zero search/selection in this item; historical cumulative ~15000 param sets (LESSONS) not erased")
print("NOTE sleeve-level equal weight: COLD=8-slot portfolio, W4/R1/R2=single-stock sequential baskets; weekly rebalance cost not charged (turnover unverified); R1 selection rng differs from original 43 (order not archived), f=10k lot fraction; R2 earn_up title subset, real universe unverified; legs falsified/observation status unchanged by merging; Cf split-adjusted only, dividend unverified; slippage beyond cost unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
