import numpy as np, pathlib, datetime
from collections import defaultdict
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,H,L,V,days,syms=d["O"],d["C"],d["H"],d["L"],d["V"],d["days"].astype(str),d["syms"].astype(str)
isST,amt=b["isST"],b["amt"].astype(float)
assert (days==b["days"].astype(str)).all() and (syms==b["syms"].astype(str)).all()
print(f"data {days[0]}~{days[-1]} shape={C.shape} syms={len(syms)}")
print("W4 def (reuse 3057/3052): t limit ret>=9.8%, no limit t-1/t-2, rp60<=0.5, PIT non-ST, C>=3, gap t+1 open/C[t] in [-4%,-3%], sell C[t+2], cost 0.5% unless stated")
print("3062: left tail = net(0.5%) < -5%; attribution only, NO new filter / no tuning / no threshold scan")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
# market proxies per day: equal-weight mean/median ret, limit count, up share
mkt_mean=np.nanmean(np.where(np.isfinite(ret),ret,np.nan),axis=1)
mkt_med=np.nanmedian(ret,axis=1)
lim_cnt=limit.sum(axis=1)
up_share=np.nanmean(ret>0,axis=1)
# 20d trailing median volume/amount (excl t) via loop over candidates only later; precompute rolling median approx with stride? candidates few: compute per trade
trades=[]
for t in range(60,len(days)-2):
    y=days[t][:4]
    if y<"2021": continue
    cand=np.where(limit[t] & ~limit[t-1] & ~limit[t-2])[0]
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    keep=rp<=0.5; cand,rp=cand[keep],rp[keep]
    if len(cand)==0: continue
    gap=O[t+1,cand]/C[t,cand]-1
    filt=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&np.isfinite(C[t+2,cand])&(O[t+1,cand]>0)
    fin=np.where((gap>=-0.04)&(gap<=-0.03)&filt)[0]
    for j in fin:
        jj=int(cand[j]); gross=C[t+2,jj]/O[t+1,jj]-1
        v20=np.nanmedian(V[t-20:t,jj]); a20=np.nanmedian(amt[t-20:t,jj])
        trades.append(dict(t=t,j=jj,y=y,sym=syms[jj],date=days[t],entry=days[t+1],gross=gross,net=gross-0.005,
            rp=rp[j],gap=gap[j],limret=ret[t,jj],seal_gap=H[t,jj]/C[t,jj]-1,close_at_high=float(abs(H[t,jj]-C[t,jj])<1e-9),
            amt=amt[t,jj],vol=V[t,jj],vol_ratio=V[t,jj]/v20 if v20>0 else np.nan,amt_ratio=amt[t,jj]/a20 if a20>0 else np.nan,
            price=C[t,jj],odd=int(syms[jj][-1])%2,
            mkt_entry=mkt_mean[t+1],mktmed_entry=mkt_med[t+1],lim_entry=lim_cnt[t+1],lim_t=lim_cnt[t],up_entry=up_share[t+1],
            mkt_t=mkt_mean[t],day1=C[t+1,jj]/O[t+1,jj]-1,day2=C[t+2,jj]/C[t+1,jj]-1,
            entry_close_ret=ret[t+1,jj],sell_ret=ret[t+2,jj],
            pre5=C[t-1,jj]/C[t-6,jj]-1 if t>=6 else np.nan, pre20=C[t-1,jj]/C[t-21,jj]-1 if t>=21 else np.nan,
            amp_t=H[t,jj]/L[t,jj]-1 if L[t,jj]>0 else np.nan))
T=trades
def sel(years): return [x for x in T if x['y'] in years]
BASE=sel({str(i) for i in range(2021,2026)}); Y26=sel({"2026"})
print(f"\n== baseline replication check ==")
print(f"total 2021-26 n={len(T)} (2021-25 n={len(BASE)} + 2026 n={len(Y26)}); task brief said 199, replicated {len(T)} diff={len(T)-199}")
for lab,rows in [("2021-25",BASE),("2026",Y26)]:
    r=np.array([x['net'] for x in rows])*100
    print(f"{lab} n={len(r)} net_mean%={r.mean():.3f} median%={np.median(r):.3f} left<-5 n={(r<-5).sum()} share%={(r<-5).mean()*100:.1f} win%={(r>0).mean()*100:.1f}")
print("expected per brief/3057: 2026 n=77 net_mean=-0.440 left share 27.3%; 2021-25 left 9.9%")

def welch(a,b):
    a=np.array(a,float); b=np.array(b,float); a=a[np.isfinite(a)]; b=b[np.isfinite(b)]
    if len(a)<2 or len(b)<2: return np.nan
    va,vb=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
    return (a.mean()-b.mean())/np.sqrt(va+vb) if va+vb>0 else np.nan

FEATS=[("limret% 涨停日涨幅",lambda x:x['limret']*100),("seal_gap% (H-C)/C封板缺口",lambda x:x['seal_gap']*100),
 ("close_at_high% 收盘=最高",lambda x:x['close_at_high']*100),("amp_t% 涨停日振幅H/L-1",lambda x:x['amp_t']*100),
 ("amt_亿 涨停日成交额",lambda x:x['amt']/1e8),("log10_amt",lambda x:np.log10(x['amt']) if x['amt']>0 else np.nan),
 ("vol_ratio 量比代理V/med20",lambda x:x['vol_ratio']),("amt_ratio 额比代理amt/med20",lambda x:x['amt_ratio']),
 ("rp60",lambda x:x['rp']),("gap% 入场低开",lambda x:x['gap']*100),("price 涨停日收盘价",lambda x:x['price']),
 ("mkt_entry% 入场日等权均涨幅",lambda x:x['mkt_entry']*100),("mktmed_entry% 入场日中位涨幅",lambda x:x['mktmed_entry']*100),
 ("lim_entry 入场日涨停家数",lambda x:x['lim_entry']),("lim_t 涨停日涨停家数",lambda x:x['lim_t']),
 ("up_entry% 入场日上涨占比",lambda x:x['up_entry']*100),("mkt_t% 涨停日等权均涨幅",lambda x:x['mkt_t']*100),
 ("pre5% 涨停前5日涨幅(t-6->t-1)",lambda x:x['pre5']*100),("pre20% 涨停前20日涨幅",lambda x:x['pre20']*100),
 ("odd% 代码末位奇数占比",lambda x:x['odd']*100)]
GROUPS=[("2021-25左尾",[x for x in BASE if x['net']<-0.05]),("2021-25非左尾",[x for x in BASE if x['net']>=-0.05]),
        ("2026左尾",[x for x in Y26 if x['net']<-0.05]),("2026非左尾",[x for x in Y26 if x['net']>=-0.05])]
print("\n== feature table: mean/median by group (n in header) ==")
print(" | ".join([f"{g} n={len(r)}" for g,r in GROUPS]))
print("feature | "+" | ".join([g+" mean/med" for g,_ in GROUPS])+" | 2026左-非 mean差(med差) t | 2021-25左-非 mean差 t | 2026左-历史左 mean差 t")
for name,f in FEATS:
    vals=[[f(x) for x in r] for _,r in GROUPS]
    cells=[]
    for v in vals:
        v=np.array(v,float); v=v[np.isfinite(v)]
        cells.append(f"{v.mean():.3f}/{np.median(v):.3f}" if len(v) else "nan")
    d26=np.nanmean(vals[2])-np.nanmean(vals[3]); d26m=np.nanmedian(vals[2])-np.nanmedian(vals[3])
    db=np.nanmean(vals[0])-np.nanmean(vals[1]); dl=np.nanmean(vals[2])-np.nanmean(vals[0])
    print(f"{name} | "+" | ".join(cells)+f" | {d26:+.3f}({d26m:+.3f}) t={welch(vals[2],vals[3]):+.2f} | {db:+.3f} t={welch(vals[0],vals[1]):+.2f} | {dl:+.3f} t={welch(vals[2],vals[0]):+.2f}")

print("\n== price bands share% and odd/even counts ==")
for g,rows in GROUPS:
    p=np.array([x['price'] for x in rows]); odd=sum(x['odd'] for x in rows)
    bands=[(p<5).mean()*100,((p>=5)&(p<10)).mean()*100,((p>=10)&(p<20)).mean()*100,(p>=20).mean()*100]
    print(f"{g} n={len(rows)} price<5/5-10/10-20/>=20 %={[round(x,1) for x in bands]} odd={odd} even={len(rows)-odd} odd%={odd/len(rows)*100:.1f}")
for lab,rows in [("2021-25全部",BASE),("2026全部",Y26)]:
    odd=sum(x['odd'] for x in rows); print(f"{lab} n={len(rows)} odd={odd} even={len(rows)-odd} odd%={odd/len(rows)*100:.1f} left_odd_n={sum(x['odd'] for x in rows if x['net']<-0.05)} left_n={sum(1 for x in rows if x['net']<-0.05)}")

print("\n== left-tail severity & contribution (net 0.5%) ==")
for lab,rows in [("2021-25",BASE),("2026",Y26)]:
    r=np.array([x['net'] for x in rows])*100; left=r[r<-5]; non=r[r>=-5]
    print(f"{lab} n={len(r)} mean={r.mean():.3f} left_n={len(left)} left_mean={left.mean():.3f} left_med={np.median(left):.3f} left_min={left.min():.3f} nonleft_mean={non.mean():.3f} nonleft_med={np.median(non):.3f} left_sum_pp={left.sum():.2f} total_sum_pp={r.sum():.2f} mean_ex_left={non.mean():.3f}")
    # decomposition of mean diff contribution done below
rB=np.array([x['net'] for x in BASE])*100; r26=np.array([x['net'] for x in Y26])*100
def comp(r):
    l=r[r<-5]; n=r[r>=-5]; return len(l)/len(r),l.mean(),n.mean()
sb,lb,nb=comp(rB); s26,l26,n26=comp(r26)
print(f"mean diff 2026-base={r26.mean()-rB.mean():.3f}pp; left share {sb*100:.1f}%->{s26*100:.1f}%, left mean {lb:.3f}->{l26:.3f}, nonleft mean {nb:.3f}->{n26:.3f}")
print(f"counterfactual: 2026 left-share x base group means = {s26*lb+(1-s26)*nb:.3f}% ; base share x 2026 group means = {sb*l26+(1-sb)*n26:.3f}%")

print("\n== holding decomposition left vs non (gross legs %) ==")
for g,rows in GROUPS:
    d1=np.array([x['day1'] for x in rows])*100; d2=np.array([x['day2'] for x in rows])*100; gr=np.array([x['gross'] for x in rows])*100
    ec=np.array([x['entry_close_ret'] for x in rows])*100; sr=np.array([x['sell_ret'] for x in rows])*100
    print(f"{g} n={len(rows)} gross_mean={gr.mean():.3f} buyopen->t+1close mean/med={d1.mean():.3f}/{np.median(d1):.3f} t+1close->t+2close mean/med={d2.mean():.3f}/{np.median(d2):.3f} entry_day_close_ret mean={ec.mean():.3f} sell_day_ret mean={sr.mean():.3f}")

print("\n== 2026 left-tail list (signal date sym net% gap% rp price amt亿 vol_ratio mkt_entry% lim_entry) ==")
for x in sorted([x for x in Y26 if x['net']<-0.05],key=lambda z:z['net']):
    print(f"{x['date']} {x['sym']} net={x['net']*100:.2f} gap={x['gap']*100:.2f} rp={x['rp']:.3f} price={x['price']:.2f} amt={x['amt']/1e8:.2f} volr={x['vol_ratio']:.2f} mktE={x['mkt_entry']*100:.2f} limE={x['lim_entry']} odd={x['odd']}")
print("\n== 2021-25 left-tail list ==")
for x in sorted([x for x in BASE if x['net']<-0.05],key=lambda z:z['net']):
    print(f"{x['date']} {x['sym']} net={x['net']*100:.2f} gap={x['gap']*100:.2f} rp={x['rp']:.3f} price={x['price']:.2f} amt={x['amt']/1e8:.2f} volr={x['vol_ratio']:.2f} mktE={x['mkt_entry']*100:.2f} limE={x['lim_entry']} odd={x['odd']}")

print("\n== P2 event-level quantities ==")
for cost in [0.0025,0.005,0.01]:
    for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
        r=np.array([x['gross']-cost for x in rows])*100
        print(f"cost={cost*100:.2f}% {lab} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} p10%={np.percentile(r,10):.3f} p90%={np.percentile(r,90):.3f} win%={(r>0).mean()*100:.1f} left<-5%={(r<-5).mean()*100:.1f}")
# sequential compounding (entry-date order, overlapping trades compounded sequentially = event sequence, NOT portfolio)
for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
    r=np.array([x['net'] for x in sorted(rows,key=lambda z:(z['entry'],z['sym']))])
    eq=np.cumprod(1+r); peak=np.maximum.accumulate(eq); dd=(eq/peak-1).min()*100
    print(f"seq-compound net0.5 {lab} n={len(r)} terminal_x={eq[-1]:.4f} maxDD%={dd:.2f} (sequential event compounding, overlaps ignored, not a portfolio)")
print("-- yearly net0.5 --")
for y in [str(i) for i in range(2021,2027)]:
    rows=sel({y}); r=np.array([x['net'] for x in rows])*100
    print(f"{y} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} left_n={(r<-5).sum()} left%={(r<-5).mean()*100:.1f} win%={(r>0).mean()*100:.1f}")
print("-- two halves by signal date (2021-23 vs 2024-26) and code odd/even (descriptive, no pass claim) --")
for lab,rows in [("2021-23",sel({'2021','2022','2023'})),("2024-26",sel({'2024','2025','2026'})),("odd",[x for x in T if x['odd']==1]),("even",[x for x in T if x['odd']==0]),
                 ("2026 odd",[x for x in Y26 if x['odd']==1]),("2026 even",[x for x in Y26 if x['odd']==0])]:
    r=np.array([x['net'] for x in rows])*100
    print(f"{lab} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} left%={(r<-5).mean()*100:.1f}")
print(f"control diff t (Welch, net%): 2026 vs 2021-25 t={welch(r26,rB):+.2f}; 2026 left vs nonleft is definitional (no t); odd vs even all t={welch([x['net']*100 for x in T if x['odd']==1],[x['net']*100 for x in T if x['odd']==0]):+.2f}")
# weekly t: ISO week of entry, weekly mean of net
wk=defaultdict(list)
for x in T:
    iso=datetime.date.fromisoformat(x['entry']).isocalendar(); wk[(iso[0],iso[1])].append(x['net']*100)
for lab,pred in [("2021-25",lambda k:k[0]<2026),("2026",lambda k:k[0]==2026),("2021-26",lambda k:True)]:
    wm=np.array([np.mean(v) for k,v in wk.items() if pred(k)])
    tval=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))) if len(wm)>1 else np.nan
    print(f"weekly {lab} weeks={len(wm)} weekly_mean%={wm.mean():.3f} weekly_std%={wm.std(ddof=1):.3f} t={tval:+.2f}")
# rolling OOS: expanding prior mean vs next year; rolling 50-trade mean last
print("-- rolling/expanding OOS (descriptive) --")
for y in range(2022,2027):
    prior=[x['net']*100 for x in T if int(x['y'])<y]; cur=[x['net']*100 for x in T if int(x['y'])==y]
    print(f"prior<{y} n={len(prior)} mean%={np.mean(prior):.3f} -> {y} n={len(cur)} mean%={np.mean(cur):.3f} left%={(np.array(cur)<-5).mean()*100:.1f}")
rall=np.array([x['net']*100 for x in sorted(T,key=lambda z:(z['entry'],z['sym']))])
for k in [30,50]:
    print(f"last{k} trades mean%={rall[-k:].mean():.3f} left%={(rall[-k:]<-5).mean()*100:.1f}; prior{len(rall)-k} mean%={rall[:-k].mean():.3f}")
print("\n== clustering ==")
for lab,rows in [("2021-25",BASE),("2026",Y26)]:
    left=[x for x in rows if x['net']<-0.05]
    from collections import Counter
    cs=Counter(x['date'] for x in left); ce=Counter(x['entry'] for x in left)
    cm=Counter(x['date'][:7] for x in left)
    print(f"{lab} left_n={len(left)} distinct_signal_dates={len(cs)} distinct_entry_dates={len(ce)} max_same_signal_date={max(cs.values())} multi_dates={ {k:v for k,v in sorted(cs.items()) if v>1} } by_month={dict(sorted(cm.items()))}")
    allc=Counter(x['date'] for x in rows)
    print(f" {lab} all_n={len(rows)} distinct_signal_dates={len(allc)} max_same_date={max(allc.values())}")

print("\nformal_pass=0 (W4 observation, 2026 decay; attribution only, no new filter, no pass claim, split-half not triggered as pass gate)")
