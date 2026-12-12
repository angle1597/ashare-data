"""587 冷门最好1%事件特征描述: 582门开事件最好1%(k=round(0.01n)) vs 其余99%,
候选数(579: 入场日当日可交易冷门候选数)/入场日密度(同日聚集, distinct日/股)/
时代构成(2018-20/2021-23/2024-26+逐年), 只描述不立过滤.
复用582/579事件构造零新参: 9y面板, elig/mask(r20分位>0.6, off60分位<=0.2,
amt20分位<=0.2), 门 above[s]=主板等权水平>MA20, s=t-1, t收盘买(跳封涨停/停牌),
持10日收盘卖(封跌停/停牌顺延上限60日/面板末), 只取门开, 净=毛-0.5%.
须复现582: n=7923 net_mean=+0.104% top1% k=79 top_mean=+54.114% top_min=+29.527%
rest_mean=-0.440%. 579五分位箱边 p20=3/p40=4/p60=7/p80=10 只作描述箱复用.
n_top~79 功效明示; 事件重叠(10日持有/连续入场/同股同日聚集)使有效n更小. 纸面only."""
import os, hashlib, time
from collections import Counter
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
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
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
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
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

# 事件级记录(全期2018-26门开, 同582 ERAS[0]窗: days[s0]..面板末; s0=首日)
ev=[]  # (t, stock_idx, net, cand_count_entry_day)
for t in range(1,T-1):
    if not gate_open_entry[t]: continue
    idx=np.where(cand_cold[t])[0]
    if not len(idx): continue
    gross=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
    for j,g in zip(idx,gross):
        ev.append((t,int(j),float(g)-0.005,len(idx)))
net=np.array([e[2] for e in ev]); tt=np.array([e[0] for e in ev])
ss=np.array([e[1] for e in ev]); cand=np.array([e[3] for e in ev],dtype=float)
year=np.array([int(days[t][:4]) for t in tt])
era=np.where(year<=2020,0,np.where(year<=2023,1,2))
n=len(net); k=max(1,int(round(0.01*n)))
order=np.argsort(net)  # 升序, 同582 srt[-k:]
top_mask=np.zeros(n,bool); top_mask[order[-k:]]=True
rest_mask=~top_mask
print(f"\nREPRO582 n={n} entry_days={len(np.unique(tt))} net_mean={net.mean()*100:+.3f}% "
      f"net_med={np.median(net)*100:+.3f}% top1_k={k} top_mean={net[top_mask].mean()*100:+.3f}% "
      f"top_min={net[top_mask].min()*100:+.3f}% top_max={net[top_mask].max()*100:+.3f}% "
      f"rest_n={int(rest_mask.sum())} rest_mean={net[rest_mask].mean()*100:+.3f}% "
      f"rest_med={np.median(net[rest_mask])*100:+.3f}%")
assert n==7923 and k==79
assert abs(net.mean()*100-0.104)<0.0005 and abs(net[top_mask].mean()*100-54.114)<0.0005
print("REPRO582_OK n=7923 net+0.104% top1mean+54.114% exact to printed precision")

def desc(lab,x):
    q=np.percentile(x,[10,25,50,75,90])
    print(f"{lab} n={len(x)} mean={x.mean():.3f} std={x.std(ddof=1):.3f} "
          f"p10={q[0]:.1f} p25={q[1]:.1f} med={q[2]:.1f} p75={q[3]:.1f} p90={q[4]:.1f} "
          f"min={x.min():.0f} max={x.max():.0f}")

print("\n=== A 候选数(入场日当日候选数, 事件加权) top1% vs rest99% ===")
desc("CAND top1",cand[top_mask]); desc("CAND rest99",cand[rest_mask]); desc("CAND all",cand)
print(f"CAND_DIFF mean_top_minus_rest={cand[top_mask].mean()-cand[rest_mask].mean():+.3f} "
      f"med_top_minus_rest={np.median(cand[top_mask])-np.median(cand[rest_mask]):+.1f}")
# 579五分位箱 (0,3] (3,4] (4,7] (7,10] (10,inf)
bins=[(0,3,"Q1(0,3]"),(3,4,"Q2(3,4]"),(4,7,"Q3(4,7]"),(7,10,"Q4(7,10]"),(10,10**9,"Q5(10,inf)")]
for lo,hi,lab in bins:
    inb=(cand>lo)&(cand<=hi)
    print(f"CANDBIN {lab} all_n={int(inb.sum())} all_share={inb.mean():.4f} "
          f"top_n={int((inb&top_mask).sum())} top_share={((inb&top_mask).sum()/k):.4f} "
          f"rest_n={int((inb&rest_mask).sum())} rest_share={((inb&rest_mask).sum()/rest_mask.sum()):.4f} "
          f"top_rate_in_bin={(inb&top_mask).sum()/inb.sum()*100:.3f}%")
for thr in (8,10):
    inb=cand>thr
    print(f"CANDGT{thr} all_share={inb.mean():.4f} top_share={(inb&top_mask).sum()/k:.4f} "
          f"rest_share={(inb&rest_mask).sum()/rest_mask.sum():.4f} top_n={int((inb&top_mask).sum())}")

print("\n=== B 入场日密度/聚集 top1% vs rest99% ===")
for lab,m in (("top1",top_mask),("rest99",rest_mask),("all",np.ones(n,bool))):
    dcount=Counter(tt[m].tolist()); scount=Counter(ss[m].tolist())
    per_day=np.array(list(dcount.values()),dtype=float)
    print(f"DENSITY {lab} n={int(m.sum())} distinct_entry_days={len(dcount)} "
          f"events_per_distinct_day={m.sum()/len(dcount):.3f} max_same_day={int(per_day.max())} "
          f"days_with_ge2={int((per_day>=2).sum())} share_events_on_ge2_days="
          f"{sum(v for v in dcount.values() if v>=2)/m.sum():.4f} "
          f"distinct_stocks={len(scount)} max_same_stock={max(scount.values())} "
          f"stocks_ge2={sum(1 for v in scount.values() if v>=2)} "
          f"share_events_repeat_stock={sum(v for v in scount.values() if v>=2)/m.sum():.4f}")
all_days=np.unique(tt); top_days=np.unique(tt[top_mask])
print(f"DENSITY entry_days_all={len(all_days)} entry_days_with_top={len(top_days)} "
      f"frac_entry_days_with_top={len(top_days)/len(all_days):.4f}")
# 同日候选内 top占比: top事件所在日的 top/cand
top_per_day=Counter(tt[top_mask].tolist())
frac=np.array([top_per_day[t]/cand[tt==t][0] for t in top_days])
print(f"DENSITY top_days top_frac_of_cand mean={frac.mean():.4f} med={np.median(frac):.4f} max={frac.max():.4f}")
# 日层: 有top日 vs 无top日的候选数(日等权)
cand_day={t:cand[tt==t][0] for t in all_days}
cd_top=np.array([cand_day[t] for t in top_days])
cd_no=np.array([cand_day[t] for t in all_days if t not in set(top_days.tolist())])
desc("CAND_DAYEQ days_with_top",cd_top); desc("CAND_DAYEQ days_without_top",cd_no)
# 入场日间隔(自然交易日序号差, top distinct日)
gaps=np.diff(np.sort(top_days)).astype(float)
if len(gaps): desc("TOPDAY_GAP_trading_days",gaps)

print("\n=== C 时代构成 top1% vs rest99% ===")
for e,lab in enumerate(("2018-20","2021-23","2024-26")):
    inb=era==e
    print(f"ERA {lab} all_n={int(inb.sum())} all_share={inb.mean():.4f} "
          f"top_n={int((inb&top_mask).sum())} top_share={(inb&top_mask).sum()/k:.4f} "
          f"expected_top_if_proportional={k*inb.mean():.2f} "
          f"rest_n={int((inb&rest_mask).sum())} rest_share={(inb&rest_mask).sum()/rest_mask.sum():.4f} "
          f"top_rate_in_era={(inb&top_mask).sum()/inb.sum()*100:.3f}% "
          f"top_net_mean={net[inb&top_mask].mean()*100:+.3f}% rest_net_mean={net[inb&rest_mask].mean()*100:+.3f}% "
          f"top_cand_mean={cand[inb&top_mask].mean():.3f} rest_cand_mean={cand[inb&rest_mask].mean():.3f} "
          f"top_cand_med={np.median(cand[inb&top_mask]):.1f} rest_cand_med={np.median(cand[inb&rest_mask]):.1f}")
for y in sorted(np.unique(year)):
    inb=year==y
    tm=net[inb&top_mask].mean()*100 if (inb&top_mask).any() else float('nan')
    print(f"YEAR {y} all_n={int(inb.sum())} all_share={inb.mean():.4f} top_n={int((inb&top_mask).sum())} "
          f"top_share={(inb&top_mask).sum()/k:.4f} expected={k*inb.mean():.2f} "
          f"top_rate={(inb&top_mask).sum()/inb.sum()*100:.3f}% top_net_mean={tm:+.3f}%")

print("\n=== D 功效(n_top=79) ===")
for p in (0.1,0.25,0.5):
    se=np.sqrt(p*(1-p)/k)
    print(f"POWER share_p={p} se={se:.4f} approx95_halfwidth_pp={1.96*se*100:.1f}")
print(f"POWER cand_mean_top_se_naive={cand[top_mask].std(ddof=1)/np.sqrt(k):.3f} "
      f"(naive, ignores same-day/stock clustering and 10d overlap -> understates)")
print("TRIALS 1 frozen rule (582/579); descriptive contrasts: cand dist + 5 bins + >8/>10, "
      "day/stock clustering, 3 eras + 9 years; 0 new parameter sets, 0 filters derived")
print("NOTE top1% defined ex-post by realized net (lookahead label, not tradable ex-ante); "
      "n_top=79 events but distinct days/stocks smaller (see DENSITY), overlapping 10d holds, "
      "effective n < 79 unverified; share differences <~11pp within naive noise at p=0.5; "
      "cand count is same-day supply (579), contemporaneous not causal; 2018 warmup, 2026 partial; "
      "survivorship/delisted and slippage beyond 0.5% unverified. Paper only, no candidate, no filter.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
