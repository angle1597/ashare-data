#!/usr/bin/env python3
"""923 W4参数邻域九宫格(邻域敏感性, trials=9, 不选最优格改规则, 纸面only)。
W4原定义(911/917): t-1涨停R>=0.095、t-2未涨停、主板valid非ST价>=3、
rp60(t-1)<=0.5、t日开盘比O[t]/Cf[t-1] in [0.96,0.97]; t开盘买单票(同日多信号
30种子随机抽1, 100股整手/1万本金), t+1收盘卖(跌停/停牌顺延), 往返成本扣。
九宫格定义(±20%): rp60阈值 0.5*{0.8,1,1.2}=0.4/0.5/0.6;
开盘带宽固定0.01, 带下界距1的距离0.04*{0.8,1,1.2}反向平移:
下界=1-0.04*{1.2,1,0.8}=0.952/0.960/0.968, 带=[下界,下界+0.01]
即[0.952,0.962]/[0.960,0.970]/[0.968,0.978](中心0.957/0.965/0.973)。
主表扣0.5%; 中心格附0.25%/0.5%/1%三档。中心格须复现917锚:
信号247/186日, 终值中位3.7996 p10 2.8857 p90 4.7325, 两段2.6825/1.3892。
悬崖点定义(描述): 相邻格终值中位比值<=0.7或>=1/0.7, 或任一格终值中位<1。
不据九宫格改参数/立规则; 最优格仅为9次试验中最大值, 不作选择依据。"""
import hashlib, json, os
from datetime import date, timedelta
import numpy as np, pandas as pd
W=os.path.expanduser("~/workspace/18w-work"); DATA=W+"/data"; CAPITAL=10_000.0
EXP={f"{DATA}/cache_full5_v2.npz":"d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
     f"{W}/bs_aligned_v2.npz":"9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for p,exp in EXP.items():
    h=hashlib.sha256(open(p,"rb").read()).hexdigest()
    print(f"SHA {os.path.basename(p)} {h} match={h==exp}",flush=True); assert h==exp
d=np.load(f"{DATA}/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape; assert (T,N)==(1500,3446)
b=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False); ISST=b["isST"].astype(bool)
assert list(b["days"])==days and list(b["syms"])==syms
main=np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}",flush=True)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
s=didx["2021-01-04"]; e=didx["2026-11-30"]
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
d0,d1=date.fromisoformat(days[s]),date.fromisoformat(days[e])
mondays=[]; cur=d0-timedelta(days=d0.weekday())
while cur<=d1: mondays.append(cur); cur+=timedelta(days=7)
assert len(mondays)==309
midx={m:k for k,m in enumerate(mondays)}
def wk_of(t):
    dd=date.fromisoformat(days[t]); return midx[dd-timedelta(days=dd.weekday())]
# 预筛池: 与rp/开盘带无关的前三级, 每日候选idx+rp+op
pool={}
for t in range(s+1,e):
    a=LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])
    idx=np.where(a)[0]
    if len(idx): pool[t]=(idx,rp60[t-1,idx],O[t,idx]/Cf[t-1,idx])
print(f"POOL days={len(pool)} cand={sum(len(v[0]) for v in pool.values())} window={days[s+1]}..{days[e-1]}",flush=True)
def signals(rp_thr,lo):
    sig={}
    for t,(idx,rp,op) in pool.items():
        keep=idx[(rp<=rp_thr)&(op>=lo)&(op<=lo+0.01)]
        if len(keep): sig[t]=[int(i) for i in keep]
    return sig
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op<=0: return 0.0
    sh=int(CAPITAL//(op*100))*100
    return (sh*op/CAPITAL) if sh>0 else 0.0
def run_cell(sig,cost=0.005,seeds=range(30)):
    runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl=[]; free=s
        for en in sorted(sig):
            if en<free or en>=e: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=s
        for en,x,i in tl:
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),cost=cost,yr=int(yrs[en])))
            free2=x+1
        eq=1.0
        for tr in taken: eq*=1+tr["f"]*(tr["r"]-tr["cost"])
        runs.append(dict(terminal=float(eq),trades=taken))
    return runs
def summarize(sig,runs):
    terms=np.array([r["terminal"] for r in runs])
    med_i=int(np.argsort(terms)[15]); mrun=runs[med_i]
    cnt=np.zeros(len(mondays),int); wk=np.ones(len(mondays))
    for tr in mrun["trades"]:
        k=wk_of(tr["en"]); cnt[k]+=1; wk[k]*=1+tr["f"]*(tr["r"]-tr["cost"])
    wk-=1
    eqc=np.concatenate([[1.0],np.cumprod([1+t["f"]*(t["r"]-t["cost"]) for t in mrun["trades"]])]) if mrun["trades"] else np.array([1.0])
    def seg(lo,hi):
        vals=[]
        for r in runs:
            fac=[1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if lo<=t["yr"]<=hi]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        return round(float(np.nanmedian(vals)),4)
    yearly={}
    for y in range(2021,2027):
        vals=[]
        for r in runs:
            fac=[1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"]==y]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        yearly[str(y)]=round(float(np.nanmedian(vals)),4)
    allr=[t["r"]-t["cost"] for r in runs for t in r["trades"]]
    return dict(signals=sum(len(v) for v in sig.values()),sig_days=len(sig),
        trades_med=int(np.median([len(r["trades"]) for r in runs])),
        term_med=round(float(np.median(terms)),4),p10=round(float(np.percentile(terms,10)),4),
        p90=round(float(np.percentile(terms,90)),4),
        maxdd_medseed=round(float(np.min(eqc/np.maximum.accumulate(eqc)-1)),4),
        seg21_23=seg(2021,2023),seg24_26=seg(2024,2026),yearly=yearly,
        weekly_t=round(float(np.mean(wk)/(np.std(wk,ddof=1)/np.sqrt(len(wk)))),2) if np.std(wk,ddof=1)>0 else None,
        per_trade_mean_net=round(float(np.mean(allr)),6) if allr else None,
        per_trade_win=round(float(np.mean(np.array(allr)>0)),4) if allr else None)
RP=[0.4,0.5,0.6]; LO=[0.952,0.960,0.968]
grid={}
for rp_thr in RP:
    for lo in LO:
        sig=signals(rp_thr,lo); runs=run_cell(sig,0.005); sm=summarize(sig,runs)
        grid[(rp_thr,lo)]=sm
        print(f"CELL rp<={rp_thr} band=[{lo:.3f},{lo+0.01:.3f}] cost=0.005 "+json.dumps(sm,ensure_ascii=False),flush=True)
c=grid[(0.5,0.960)]
assert (c["signals"],c["sig_days"])==(247,186),c
assert (c["term_med"],c["p10"],c["p90"])==(3.7996,2.8857,4.7325),c
assert (c["seg21_23"],c["seg24_26"])==(2.6825,1.3892),c
print("CENTER ANCHOR PASSED 247/186 term 3.7996/2.8857/4.7325 seg 2.6825/1.3892 (917)",flush=True)
# 中心格三档成本
sig_c=signals(0.5,0.960)
for cost in (0.0025,0.005,0.01):
    sm=summarize(sig_c,run_cell(sig_c,cost))
    print(f"CENTER_COST cost={cost} term_med={sm['term_med']} p10={sm['p10']} p90={sm['p90']} "
          f"maxdd={sm['maxdd_medseed']} seg={sm['seg21_23']}/{sm['seg24_26']} weekly_t={sm['weekly_t']}",flush=True)
# 热力表(终值中位)与相邻比值/悬崖
print("HEAT term_med rows=rp_thr cols=band_lo "+" ".join(f"{lo:.3f}" for lo in LO),flush=True)
for rp_thr in RP:
    print(f"HEAT rp<={rp_thr} "+" ".join(f"{grid[(rp_thr,lo)]['term_med']:.4f}" for lo in LO),flush=True)
print("HEAT signals rows=rp_thr cols=band_lo",flush=True)
for rp_thr in RP:
    print(f"HEATSIG rp<={rp_thr} "+" ".join(str(grid[(rp_thr,lo)]['signals']) for lo in LO),flush=True)
cliffs=[]
for rp_thr in RP:
    for a,b_ in zip(LO,LO[1:]):
        ratio=grid[(rp_thr,b_)]["term_med"]/grid[(rp_thr,a)]["term_med"]
        print(f"ADJ band rp<={rp_thr} {a:.3f}->{b_:.3f} ratio={ratio:.4f}",flush=True)
        if ratio<=0.7 or ratio>=1/0.7: cliffs.append(f"rp<={rp_thr} band {a:.3f}->{b_:.3f} ratio={ratio:.4f}")
for lo in LO:
    for a,b_ in zip(RP,RP[1:]):
        ratio=grid[(b_,lo)]["term_med"]/grid[(a,lo)]["term_med"]
        print(f"ADJ rp band_lo={lo:.3f} {a}->{b_} ratio={ratio:.4f}",flush=True)
        if ratio<=0.7 or ratio>=1/0.7: cliffs.append(f"band_lo={lo:.3f} rp {a}->{b_} ratio={ratio:.4f}")
terms9=[grid[k]["term_med"] for k in grid]
print(f"GRID9 term_med min={min(terms9):.4f} max={max(terms9):.4f} center={c['term_med']} "
      f"max/min={max(terms9)/min(terms9):.4f} cells_below1={sum(1 for v in terms9 if v<1)} "
      f"cells_above_center={sum(1 for v in terms9 if v>c['term_med'])}",flush=True)
print(f"CLIFFS n={len(cliffs)} {json.dumps(cliffs,ensure_ascii=False)}",flush=True)
# 对照组: 主板等权全期(917同口径, 无成本)
daily_ew=np.zeros(T)
for t in range(s,e+1):
    m=valid[t]; daily_ew[t]=float(np.mean(R[t,m])) if np.any(m) else 0.0
print(f"EW full_cum={float(np.prod(1+daily_ew[s:e+1])-1):.4f} (valid股日R均值连乘,无成本,含ST至消失)",flush=True)
print("DONE trials=9 neighborhood sensitivity only, no optimal-cell selection, no rule change, paper only",flush=True)
