"""513 W4滑点与封板假设压力.

基线=W4(57/116引擎,经510复用): 前日首板涨停且前2日未涨停, rp60<=0.5, 主板非ST价>=3,
入场日开盘96-97%买, 次日收盘卖; 卖出日封跌停(R<=-9.5%)或无收盘价则顺延至首个可卖日;
单票1万整手占比f, 单票顺序篮子30种子(rng.choice). 基线须复现510: 0.25/0.5/1%终值中位
5.3617/3.7996/1.9034.

压力全因子(全报不选最优), 均叠加0.5%往返成本:
  顺延轴: 0(基线) / SEAL+1 / SEAL+3 / ALL+1 / ALL+3
    SEAL+k: 仅当原定卖出日(en+1)封跌停时, 在基线首个可卖日x0之后再多封k个交易日,
            新卖出日若仍封跌停/无价继续顺延至可卖日(字面口径).
    ALL+k : 全部交易一律在x0之后多持k个交易日(强压力对照, 模拟普遍封板/卖不出),
            新卖出日封跌停/无价同样继续顺延. 顺延期间占用仓位, 后续信号被挡(篮子free日后移).
  滑点轴: 额外滑点 0 / 0.3% / 0.5% / 1% (每笔在0.5%成本外再扣, 总扣0.5/0.8/1.0/1.5%).
对照: 主板等权(510 BASE472口径, 毛/扣0.5%月换手) + 同期随机单票篮子(同入场日随机抽
主板非ST价>=3可交易股, 开盘买次日收盘卖封板顺延, 扣0.5%, 30种子).
纸面研究, 不下单. 需本地v2面板 ~/workspace/18w-work.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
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
S,E=di["2021-01-04"],di["2026-11-30"]; ND=E-S+1
print(f"WINDOW {days[S]}..{days[E]} ndays={ND}")

# ---- W4 events (57 engine via 510, verbatim) ----
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60=(Cf-L60)/np.maximum(H60-L60,1e-12)
def sellable_from(x,i):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x
raw=[]  # en, x0(baseline exit), sealed_at_planned, entry price, f, i
for en in range(S,E):
    cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&~ISST[en-1]
                 &(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5))[0]
    for i in cnd:
        op=O[en,i]/Cf[en-1,i] if np.isfinite(O[en,i]) else np.nan
        if not (0.96<=op<=0.97): continue
        x=sellable_from(en+1,i)
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        sealed=bool(valid[en+1,i] and R[en+1,i]<=-0.095) if en+1<T else False
        raw.append(dict(en=en,x0=x,sealed=sealed,p=float(p),f=float(f),i=int(i)))
n_sealed=sum(r["sealed"] for r in raw)
delay0=np.array([r["x0"]-(r["en"]+1) for r in raw])
print(f"FUNNEL W4_signals={len(raw)} entry_days={len(set(r['en'] for r in raw))} "
      f"planned_exit_sealed_limitdown={n_sealed} baseline_exit_delay_days_dist="
      + ",".join(f"{k}d:{int((delay0==k).sum())}" for k in sorted(set(delay0.tolist())))
      + f" exit_beyond_window={sum(r['x0']>E for r in raw)}")

def make_events(mode,k):
    """mode: BASE/SEAL/ALL; k extra sealed/holding days beyond baseline exit x0."""
    ev=[]; dropped=0; affected=0; extra=[]
    for r in raw:
        x=r["x0"]
        if k>0 and (mode=="ALL" or (mode=="SEAL" and r["sealed"])):
            affected+=1
            x=sellable_from(r["x0"]+k,r["i"])
            if x>=T or not np.isfinite(C[x,r["i"]]): dropped+=1; continue
            extra.append(x-r["x0"])
        ev.append(dict(en=r["en"],ex=x,ret=float(C[x,r["i"]]/r["p"]-1),f=r["f"],i=r["i"]))
    return ev,affected,dropped,extra

NSEED=30
def basket_curves(cands,costs):
    """单票篮子日频MTM曲线(510 basket_curves口径, rng.choice); costs=每笔总扣除率数组."""
    costs=np.asarray(costs,float)
    by_day={}
    for c in cands: by_day.setdefault(c["en"],[]).append(c)
    curves=np.ones((NSEED,ND,len(costs))); ntr=np.zeros(NSEED); active=np.zeros((NSEED,ND))
    for sd in range(NSEED):
        rng=np.random.default_rng(sd); free=-1; taken=[]
        for en in sorted(by_day):
            if en<=free or en>E: continue
            lst=by_day[en]
            c=lst[int(rng.choice(len(lst)))]
            taken.append(c); free=c["ex"]
        ntr[sd]=len(taken); cap=np.ones(len(costs)); cur=None; ti=0
        for t in range(S,E+1):
            while ti<len(taken) and taken[ti]["en"]<=t and cur is None:
                cur=taken[ti]; ti+=1
            if cur is not None and t>=cur["en"]:
                active[sd,t-S]=1
                if t>=cur["ex"]:
                    cap=cap*(1+cur["f"]*(cur["ret"]-costs)); curves[sd,t-S]=cap; cur=None
                else:
                    fac=(1+cur["ret"])*Cf[t,cur["i"]]/Cf[cur["ex"],cur["i"]]
                    curves[sd,t-S]=cap*(1+cur["f"]*(fac-1))
            else:
                curves[sd,t-S]=cap
    return curves,ntr,active

# ---- 主板等权对照(510 BASE472 verbatim) ----
bad=np.abs(R)>0.25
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
print(f"BASE472 gross_term={base_g[-1]:.4f} mdd={(base_g/np.maximum.accumulate(base_g)-1).min():.4f} cost0.5_term={base_c[-1]:.4f}")

# ---- 周收益工具(510 verbatim) ----
wk_key=[dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]]
last_idx={}
for i,k in enumerate(wk_key): last_idx[k]=i
wkeys=sorted(last_idx); wpos=np.array([last_idx[k] for k in wkeys])
def weekly_ret(curve1d):
    lv=curve1d[wpos]; prev=np.concatenate([[1.0],lv[:-1]])
    return lv/prev-1
print(f"WEEKS n={len(wkeys)} {wkeys[0]}..{wkeys[-1]}")
wk_base=weekly_ret(base_g)
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def seg_year(eq_wk):
    yrs=np.array([k[0] for k in wkeys])
    def fac(sel):
        idx=np.where(sel)[0]
        if len(idx)==0: return np.nan
        return eq_wk[idx[-1]+1]/eq_wk[idx[0]]
    return fac(yrs<=2023),fac(yrs>=2024),[fac(yrs==y) for y in range(2021,2027)]
def stats_line(name,wk_seed,ntr=None,act=None):
    eq=np.cumprod(1+wk_seed,axis=1); eq0=np.concatenate([np.ones((len(wk_seed),1)),eq],axis=1)
    term=eq[:,-1]; mdds=np.array([mdd(eq0[i]) for i in range(len(wk_seed))])
    s1=np.array([seg_year(eq0[i])[0] for i in range(len(wk_seed))])
    s2=np.array([seg_year(eq0[i])[1] for i in range(len(wk_seed))])
    yr=np.array([seg_year(eq0[i])[2] for i in range(len(wk_seed))])
    ex=wk_seed-wk_base; tt=np.array([stats.ttest_1samp(ex[i],0).statistic for i in range(len(wk_seed))])
    wk_t=np.array([stats.ttest_1samp(wk_seed[i],0).statistic for i in range(len(wk_seed))])
    extra=""
    if ntr is not None: extra+=f" ntr_med={int(np.median(ntr))}"
    if act is not None: extra+=f" active_share={act.mean():.4f}"
    print(f"STAT {name} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
          f"mdd_wk_med={np.median(mdds):.4f} seg21-23_med={np.median(s1):.4f} seg24-26_med={np.median(s2):.4f} "
          f"years_med="+"/".join(f"{np.median(yr[:,j]):.4f}" for j in range(6))+
          f" wk_t_med={np.median(wk_t):.2f} vsEWgross_t_med={np.median(tt):.2f} "
          f"wk_mean_med={np.median(wk_seed.mean(1))*100:.4f}% wk_std_med={np.median(wk_seed.std(1,ddof=1))*100:.4f}%"+extra)
    return term

def wk_of(curves,ci):
    return np.array([weekly_ret(curves[sd,:,ci]) for sd in range(NSEED)])

# ---- 基线三档成本(P2) ----
ev_base,_,_,_=make_events("BASE",0)
base_cur,base_ntr,base_act=basket_curves(ev_base,[0.0025,0.005,0.01])
for ci,lab in enumerate(["0.25%","0.5%","1%"]):
    stats_line(f"W4_BASE_cost{lab}",wk_of(base_cur,ci),base_ntr,base_act)
got=[float(np.median(base_cur[:,-1,ci])) for ci in range(3)]
print("BASELINE W4 daily_term_med="+"/".join(f"{g:.4f}" for g in got)+" expected=5.3617/3.7996/1.9034")

# ---- 压力全因子: 顺延 x 滑点(叠加0.5%成本) ----
SLIPS=[0.0,0.003,0.005,0.01]; SLAB=["slip0","slip0.3%","slip0.5%","slip1%"]
CELLS=[("BASE",0),("SEAL",1),("SEAL",3),("ALL",1),("ALL",3)]
wk_cells={}
for mode,k in CELLS:
    ev,aff,drop,extra=make_events(mode,k)
    lab=f"{mode}+{k}" if k else "BASE+0"
    ex_dist=",".join(f"{v}d:{extra.count(v)}" for v in sorted(set(extra))) if extra else "none"
    print(f"CELL {lab} events={len(ev)} affected={aff} dropped_beyond_panel={drop} "
          f"extra_delay_dist={ex_dist} exit_beyond_window={sum(e['ex']>E for e in ev)}")
    cur,ntr,act=basket_curves(ev,[0.005+s for s in SLIPS])
    for ci in range(len(SLIPS)):
        wk=wk_of(cur,ci); wk_cells[(lab,ci)]=wk
        stats_line(f"W4_{lab}_{SLAB[ci]}_total{0.5+SLIPS[ci]*100:.1f}%",wk,ntr,act)

# ---- 同期随机对照(同入场日随机单票, 扣0.5%) ----
entry_days=sorted(set(r["en"] for r in raw))
rand_wk=[]
for sd in range(NSEED):
    rng=np.random.default_rng(2000+sd); ev=[]
    for en in entry_days:
        idx=np.where(main&traded[en]&~ISST[en]&(Cf[en]>=3)&np.isfinite(O[en])&(O[en]>0))[0]
        if len(idx)==0: continue
        i=int(idx[rng.integers(len(idx))]); x=sellable_from(en+1,i)
        if x>=T or not np.isfinite(C[x,i]): continue
        p=O[en,i]; sh=int(10000//(p*100))*100; f=sh*p/10000 if sh>0 else 0.0
        ev.append(dict(en=en,ex=x,ret=float(C[x,i]/p-1),f=float(f),i=i))
    # 随机对照每种子已是一条路径, 单独走一遍顺序篮子:
    cap=1.0; free=-1; curve=np.ones(ND); cur_ev=None; taken=[]
    for e in ev:
        if e["en"]<=free or e["en"]>E: continue
        taken.append(e); free=e["ex"]
    ti=0
    for t in range(S,E+1):
        while ti<len(taken) and taken[ti]["en"]<=t and cur_ev is None:
            cur_ev=taken[ti]; ti+=1
        if cur_ev is not None and t>=cur_ev["en"]:
            if t>=cur_ev["ex"]:
                cap=cap*(1+cur_ev["f"]*(cur_ev["ret"]-0.005)); curve[t-S]=cap; cur_ev=None
            else:
                fac=(1+cur_ev["ret"])*Cf[t,cur_ev["i"]]/Cf[cur_ev["ex"],cur_ev["i"]]
                curve[t-S]=cap*(1+cur_ev["f"]*(fac-1))
        else:
            curve[t-S]=cap
    rand_wk.append(weekly_ret(curve))
    if sd==0: print(f"RANDOM taken_seed0={len(taken)}")
rand_wk=np.array(rand_wk)
stats_line("RANDOM_same_entry_days_cost0.5%",rand_wk)
for lab in ["BASE+0","SEAL+1","SEAL+3","ALL+1","ALL+3"]:
  for ci in range(len(SLIPS)):
    ex=wk_cells[(lab,ci)]-rand_wk
    tt=[stats.ttest_1samp(ex[i],0).statistic for i in range(NSEED)]
    print(f"DIFF W4_{lab}_{SLAB[ci]} minus RANDOM weekly t_med={np.median(tt):.2f} mean_diff_med={np.median(ex.mean(1))*100:.4f}%")

print("TRIALS stress cells=5 delay x 4 slip =20 (incl baseline slip0) + baseline cost0.25/1% 2 cells; "
      "W4 params all inherited (57/116 via 510), zero search/selection in this item, all cells reported; "
      "historical cumulative ~15000 param sets (LESSONS) not erased")
print("NOTE SEAL+k literal: only planned-exit sealed-limit-down events delayed extra k days beyond first sellable day; "
      "ALL+k unconditional strong stress for every trade; delayed exit still rolls past sealed/missing days; "
      "slippage is a flat per-trade extra deduction on top of 0.5% round-trip cost, real auction slippage unverified; "
      "sealed judged by close return<=-9.5% (intraday opening unverified, cf item35); Cf split-adjusted only, "
      "dividend unverified; earnings-loss filter no field unverified; terminal is 30-seed median, not single-stock expectation. "
      "Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
