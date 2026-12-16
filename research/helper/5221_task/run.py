#!/usr/bin/env python3
"""5221 62杀线总0.80%口径2026段与逐年审计(续5214): 逐年终值与2026段<1构成.
只审计不改冻结不报过线 formal_pass=0. 复用5214冻结爆发日版引擎:
主板/含退市/PIT逐日isST剔除/上市>=120日/价>=3/近60日无|单日|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T信号/T+1收盘买(复核资格/有成交/非封涨停)/8槽等权/持10日收盘卖/封跌停停牌顺延/
信号日候选>20爆发日不进槽/无大盘门/30种子0-29. 选股与进出时点不随成本改变.
总成本0.80%=基础0.5%+单边滑点0.15%双腿(额外0.30%单腿入场一次计,加性 cap*=(1+r-总成本)).
逐年=全期连续NAV年末/上年末比率(2021以回测起点NAV=1为基); 2026段=2026独立重启段(5214口径,
对账0.8071). 两段/奇偶两半为独立重启,只审计不做五线判定.
对账assert(容差5e-4,四舍五入到4位小数口径): 全期总0.80%中位1.9611、2026段总0.80%中位0.8071、
全期总0.50%中位2.7307、2026段总0.50%中位0.8494 (均5214).
依赖本地缓存 ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz.
"""
import os, datetime as dt
import numpy as np
W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
lastdigit=np.array([int(s[-1]) for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
# 成本列: 0%=毛收益分解用(仅审计) / 0.50%基础 / 0.80%杀线换算列
COSTS=[0.0,0.005,0.008]
LABELS=["gross0.00%","total0.50%","total0.80%(kill-line)"]
def run(start="2021-01-04",end="2026-11-30",nsim=30,univ=None,record=False):
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T; burst=0; sigdays=0
    for t in range(s,e):
        sigdays+=1
        if int(mask[t-1].sum())>20: burst+=1; continue
        mm=mask[t-1]&traded[t]&~luS[t]&elig[t]
        if univ is not None: mm=mm&univ
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]  # trades: (seed,entry_day,exit_day,sym,gross_r)
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); ntl=0
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
                    if record: trades.append((k,days[ent[j]],days[t],syms[i],float(r)))
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,burst=burst,sigdays=sigdays,s=s,e=e,
                curves=np.array(curves),trades=trades)
def q(a): return f"med={np.median(a):.4f} p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f}"
def show(tag,o):
    print(f"[{tag}] burst_days={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f} "
          f"trades_p10={np.percentile(o['ntr'],10):.0f} trades_p90={np.percentile(o['ntr'],90):.0f}")
    for ci,lab in enumerate(LABELS):
        print(f"  {lab} {q(o['fin'][:,ci])} mdd_med={np.median(o['mdd'][:,ci]):.4f} "
              f"share_seeds_lt1={np.mean(o['fin'][:,ci]<1):.4f}")
o=run(); show("FULL 2021-01-04..2026-11-30",o)
for ci,tgt,lab in [(2,1.9611,"total0.80% FULL"),(1,2.7307,"total0.50% FULL")]:
    v=float(np.median(o['fin'][:,ci]))
    print(f"REPLICA {lab} med={v:.4f} target5214={tgt} diff={v-tgt:+.6f} tol=5e-4")
    assert abs(v-tgt)<5e-4, f"replica fail {lab}, stop"
# ---- 逐年连续NAV比率: 全期曲线年末/上年末 (2021基=起点NAV, 2026至11-30) ----
dd=days[o['s']:o['e']+1]
print("[YEARLY continuous NAV ratio, full-run curves; 2021 base=start NAV, 2026 to 2026-11-30]")
prev_idx=None
for y in range(2021,2027):
    idx=max(i for i,x in enumerate(dd) if x<=f"{y}-12-31")
    for ci in (1,2):
        if prev_idx is None: ratio=o['curves'][:,idx,ci]/o['curves'][:,0,ci]
        else: ratio=o['curves'][:,idx,ci]/o['curves'][:,prev_idx,ci]
        print(f"  YEAR {y} {LABELS[ci]} end={dd[idx]} {q(ratio)} share_seeds_lt1={np.mean(ratio<1):.4f}")
    prev_idx=idx
# ---- 逐年独立重启段(5214逐年口径, 对照) ----
print("[YEARLY restart segment, 5214 convention]")
for y in range(2021,2027):
    oo=run(start=f"{y}-01-01",end=min(f"{y}-12-31","2026-11-30"))
    print(f"  YEAR {y} burst={oo['burst']}/{oo['sigdays']} trades_med={np.median(oo['ntr']):.0f} "
          + " ".join(f"{LABELS[ci]} {q(oo['fin'][:,ci])}" for ci in (1,2)))
# ---- 2026段构成 (独立重启, record trades) ----
o26=run(start="2026-01-01",end="2026-11-30",record=True)
show("SEG2026 restart 2026-01-01..2026-11-30",o26)
for ci,tgt,lab in [(2,0.8071,"total0.80% SEG2026"),(1,0.8494,"total0.50% SEG2026")]:
    v=float(np.median(o26['fin'][:,ci]))
    print(f"REPLICA {lab} med={v:.4f} target5214={tgt} diff={v-tgt:+.6f} tol=5e-4")
    assert abs(v-tgt)<5e-4, f"replica fail {lab}, stop"
# 成本拖累分解: 毛(0%) -> 0.50% -> 0.80%
g,base,kill=[float(np.median(o26['fin'][:,ci])) for ci in (0,1,2)]
print(f"[SEG2026 cost-drag decomposition, median NAV] gross0%={g:.4f} total0.50%={base:.4f} total0.80%={kill:.4f}")
print(f"  base0.50% drag: ratio={base/g:.4f} log={np.log(base/g):+.4f}; "
      f"extra0.30%(kill-line) drag: ratio={kill/base:.4f} log={np.log(kill/base):+.4f}; "
      f"total drag ratio={kill/g:.4f} log={np.log(kill/g):+.4f}")
print(f"  2026 shortfall vs 1: gross {g-1:+.4f}, total0.50% {base-1:+.4f}, total0.80% {kill-1:+.4f}; "
      f"extra-cost share of log shortfall={np.log(kill/base)/np.log(kill):.4f}")
gf,bf,kf=[float(np.median(o['fin'][:,ci])) for ci in (0,1,2)]
print(f"[FULL cost-drag decomposition, median NAV] gross0%={gf:.4f} total0.50%={bf:.4f} total0.80%={kf:.4f} "
      f"base_ratio={bf/gf:.4f} extra_ratio={kf/bf:.4f}")
# 逐月: 2026重启曲线月末/上月末比率 + 按退出月交易统计( pooled 30种子, 含重复)
dd26=days[o26['s']:o26['e']+1]
print("[SEG2026 monthly continuous NAV ratio (restart curves) + exit-month trades pooled30seeds]")
prev=None
for mo in range(1,12):
    idx=max(i for i,x in enumerate(dd26) if x<=f"2026-{mo:02d}-31")
    line=f"  2026-{mo:02d} end={dd26[idx]}"
    for ci in (1,2):
        ratio=o26['curves'][:,idx,ci]/(o26['curves'][:,0,ci] if prev is None else o26['curves'][:,prev,ci])
        line+=f" | {LABELS[ci]} {q(ratio)}"
    tr=[t for t in o26['trades'] if t[2][:7]==f"2026-{mo:02d}"]
    if tr:
        net08=np.array([t[4]-0.008 for t in tr]); net05=np.array([t[4]-0.005 for t in tr])
        line+=(f" | exits_pooled={len(tr)} win08={np.mean(net08>0):.4f} win05={np.mean(net05>0):.4f} "
               f"mean_net08={net08.mean():+.4f} med_net08={np.median(net08):+.4f}")
    else:
        line+=" | exits_pooled=0"
    print(line); prev=idx
# 2026交易总构成
tr=o26['trades']; gross=np.array([t[4] for t in tr])
for ci,cost in [(0,0.0),(1,0.005),(2,0.008)]:
    net=gross-cost
    perseed_win=[np.mean([t[4]-cost>0 for t in tr if t[0]==k]) for k in range(30)]
    print(f"[SEG2026 trades {LABELS[ci]}] pooled_n={len(tr)} per_seed_med={np.median(o26['ntr']):.0f} "
          f"win_pooled={np.mean(net>0):.4f} win_perseed_med={np.median(perseed_win):.4f} "
          f"mean_net={net.mean():+.4f} med_net={np.median(net):+.4f} "
          f"mean_win={net[net>0].mean():+.4f} mean_loss={net[net<=0].mean():+.4f} "
          f"share_gt+10%={np.mean(net>0.10):.4f} share_lt-10%={np.mean(net<-0.10):.4f}")
best=max(tr,key=lambda t:t[4]); worst=min(tr,key=lambda t:t[4])
for tag,t in [("BEST",best),("WORST",worst)]:
    print(f"[SEG2026 {tag} pooled] seed={t[0]} entry={t[1]} exit={t[2]} sym={t[3]} gross_r={t[4]:+.4f} "
          f"net05={t[4]-0.005:+.4f} net08={t[4]-0.008:+.4f}")
perseed_best=[max(t[4] for t in tr if t[0]==k) for k in range(30)]
perseed_worst=[min(t[4] for t in tr if t[0]==k) for k in range(30)]
print(f"[SEG2026 per-seed extremes gross] best_med={np.median(perseed_best):+.4f} worst_med={np.median(perseed_worst):+.4f}")
# 入场月构成(信号供给)
for mo in range(1,12):
    n=sum(1 for t in tr if t[1][:7]==f"2026-{mo:02d}")
    print(f"  entries_pooled 2026-{mo:02d}={n}")
# ---- 两段 (独立重启) ----
for tag,kw in [("SEG 2021-23",dict(end="2023-12-29")),("SEG 2024-26",dict(start="2024-01-02"))]:
    show(tag,run(**kw))
# ---- 奇偶两半 (只审计): 全期/两段/2026段 ----
for name,univ in [("ODD",lastdigit%2==1),("EVEN",lastdigit%2==0)]:
    show(f"HALF {name} FULL",run(univ=univ))
    for tag,kw in [("SEG 2021-23",dict(end="2023-12-29")),("SEG 2024-26",dict(start="2024-01-02")),
                   ("SEG2026",dict(start="2026-01-01",end="2026-11-30"))]:
        show(f"HALF {name} {tag}",run(univ=univ,**kw))
# weekly t 总0.80% (沿5214, 中位曲线 vs 主板等权)
ci=2; cur=np.median(o['curves'][:,:,ci],axis=0)
lr=np.diff(np.log(cur)); br=mret[o['s']+1:o['e']+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0])
    wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
ex=a-b; tstat=ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
print(f"WEEKLY {LABELS[ci]} n={len(ex)} excess_mean={ex.mean():.6f} t={tstat:.4f} (vs mainboard EQW, median curve)")
print("NOTE yearly continuous ratio != yearly restart segment; 2026 segment 0.8071 is restart convention (5214)")
print("formal_pass=0 (只审计;不改冻结/不立过滤/未做五线判定,不报过线)")
