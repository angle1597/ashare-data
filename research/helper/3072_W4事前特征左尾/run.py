import numpy as np, pathlib, datetime
from collections import defaultdict
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,H,L,V,days,syms=d["O"],d["C"],d["H"],d["L"],d["V"],d["days"].astype(str),d["syms"].astype(str)
isST,amt=b["isST"],b["amt"].astype(float)
assert (days==b["days"].astype(str)).all() and (syms==b["syms"].astype(str)).all()
print(f"data {days[0]}~{days[-1]} shape={C.shape} syms={len(syms)} fields_cache={list(d.files)} fields_bs={list(b.files)}")
print("W4 def (reuse 3062/3057): t limit ret>=9.8%, no limit t-1/t-2, rp60<=0.5, PIT non-ST, C>=3, gap t+1 open/C[t] in [-4%,-3%], sell C[t+2], cost 0.5% unless stated")
print("3072: left tail = net(0.5%) < -5%; ex-ante features only (<=t); test only, NO new filter / no threshold scan / no bin picking")
print("features: amt_cs = pct rank of amt[t] among finite amt[t]>0 cross-section that day; amt_own60 = share of prior 60d amt[t-60:t] (finite>0) below amt[t]; pre5 = C[t-1]/C[t-6]-1 (3062 def, excl limit day)")
print("turnover: NO turnover / float-mktcap field in either npz -> turnover percentile NOT computed (missing field, amt only); no proxy invented")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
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
    if len(fin)==0: continue
    row=amt[t]; row=row[np.isfinite(row)&(row>0)]; row_sorted=np.sort(row)
    for j in fin:
        jj=int(cand[j]); gross=C[t+2,jj]/O[t+1,jj]-1
        a=amt[t,jj]
        cs=np.searchsorted(row_sorted,a,side='left')/len(row_sorted) if np.isfinite(a) and a>0 and len(row_sorted) else np.nan
        hist=amt[t-60:t,jj]; hist=hist[np.isfinite(hist)&(hist>0)]
        own=(hist<a).mean() if len(hist)>=20 and np.isfinite(a) and a>0 else np.nan
        trades.append(dict(t=t,j=jj,y=y,sym=syms[jj],date=days[t],entry=days[t+1],gross=gross,net=gross-0.005,
            rp=rp[j],gap=gap[j],amt=a,amt_cs=cs,amt_own60=own,n_hist=len(hist),cs_n=len(row_sorted),
            pre5=C[t-1,jj]/C[t-6,jj]-1,pre5_incl=C[t,jj]/C[t-5,jj]-1,price=C[t,jj],odd=int(syms[jj][-1])%2))
T=trades
def sel(years): return [x for x in T if x['y'] in years]
BASE=sel({str(i) for i in range(2021,2026)}); Y26=sel({"2026"})
print("\n== baseline replication check (must match 3062: 2021-25 left 9.9% 12/121, 2026 left 27.3% 21/77) ==")
for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
    r=np.array([x['net'] for x in rows])*100
    print(f"{lab} n={len(r)} net_mean%={r.mean():.3f} median%={np.median(r):.3f} left<-5 n={(r<-5).sum()} share%={(r<-5).mean()*100:.1f} win%={(r>0).mean()*100:.1f}")
print("feature missing:", {k:int(sum(not np.isfinite(x[k]) for x in T)) for k in ['amt_cs','amt_own60','pre5']}, "amt<=0/nan:", int(sum(not(np.isfinite(x['amt']) and x['amt']>0) for x in T)))

def welch(a,b):
    a=np.array(a,float); b=np.array(b,float); a=a[np.isfinite(a)]; b=b[np.isfinite(b)]
    if len(a)<2 or len(b)<2: return np.nan
    va,vb=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
    return (a.mean()-b.mean())/np.sqrt(va+vb) if va+vb>0 else np.nan
def spearman(x,y):
    x=np.array(x,float); y=np.array(y,float); m=np.isfinite(x)&np.isfinite(y); x,y=x[m],y[m]
    if len(x)<3: return np.nan,len(x)
    rx=np.argsort(np.argsort(x)).astype(float); ry=np.argsort(np.argsort(y)).astype(float)
    return np.corrcoef(rx,ry)[0,1],len(x)

FEATS=[("amt_cs","涨停日成交额横截面分位"),("amt_own60","涨停日成交额自身前60日分位"),("pre5","涨停前5日涨幅C[t-1]/C[t-6]-1")]
print("\n== left vs non-left feature means/medians + correlations (descriptive) ==")
for key,lab in FEATS:
    for plab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
        left=[x[key]*(100 if key=='pre5' else 1) for x in rows if x['net']<-0.05 and np.isfinite(x[key])]
        non=[x[key]*(100 if key=='pre5' else 1) for x in rows if x['net']>=-0.05 and np.isfinite(x[key])]
        rho,n=spearman([x[key] for x in rows],[x['net'] for x in rows])
        fv=np.array([x[key] for x in rows],float); lv=np.array([1.0 if x['net']<-0.05 else 0.0 for x in rows]); m=np.isfinite(fv); rhoL=np.corrcoef(fv[m],lv[m])[0,1]
        print(f"{key} {lab} {plab}: left n={len(left)} mean/med={np.nanmean(left):.3f}/{np.nanmedian(left):.3f} non n={len(non)} mean/med={np.nanmean(non):.3f}/{np.nanmedian(non):.3f} diff={np.nanmean(left)-np.nanmean(non):+.3f} welch_t={welch(left,non):+.2f} spearman_vs_net={rho:+.3f} pearson_vs_left={rhoL:+.3f} (n={n})")

# fixed bins, pre-set, no scanning
BINS={
 "amt_cs":([(0,0.25),(0.25,0.5),(0.5,0.75),(0.75,0.9),(0.9,1.0001)],["<P25","P25-50","P50-75","P75-90",">=P90"]),
 "amt_own60":([(0,0.25),(0.25,0.5),(0.5,0.75),(0.75,0.9),(0.9,1.0001)],["<P25","P25-50","P50-75","P75-90",">=P90"]),
 "pre5":([(-9,-0.10),(-0.10,-0.05),(-0.05,0.0),(0.0,0.05),(0.05,9)],["<-10%","-10~-5%","-5~0%","0~5%",">=5%"]),
}
print("\n== fixed-bin left-tail rate / net mean by period (bins pre-set; small cells flagged by n) ==")
for key,lab in FEATS:
    edges,labels=BINS[key]
    print(f"-- {key} {lab} --")
    print("bin | 2021-25 n left_n left% net_mean% net_med% | 2026 n left_n left% net_mean% net_med% | pooled n left% net_mean%")
    for (lo,hi),bl in zip(edges,labels):
        cells=[]
        for rows in [BASE,Y26,T]:
            sub=[x for x in rows if np.isfinite(x[key]) and lo<=x[key]<hi]
            r=np.array([x['net'] for x in sub])*100
            cells.append((len(sub),int((r<-5).sum()) if len(r) else 0,(r<-5).mean()*100 if len(r) else np.nan,r.mean() if len(r) else np.nan,np.median(r) if len(r) else np.nan))
        print(f"{bl} | {cells[0][0]} {cells[0][1]} {cells[0][2]:.1f} {cells[0][3]:.3f} {cells[0][4]:.3f} | {cells[1][0]} {cells[1][1]} {cells[1][2]:.1f} {cells[1][3]:.3f} {cells[1][4]:.3f} | {cells[2][0]} {cells[2][2]:.1f} {cells[2][3]:.3f}")

print("\n== joint descriptive (amt_cs >=P75 vs <P75) x (pre5<0 vs >=0); NOT a filter candidate ==")
for plab,rows in [("2021-25",BASE),("2026",Y26)]:
    for alab,af in [("amt_cs<P75",lambda x:x['amt_cs']<0.75),("amt_cs>=P75",lambda x:x['amt_cs']>=0.75)]:
        forplab=None
        for plab2,pf in [("pre5<0",lambda x:x['pre5']<0),("pre5>=0",lambda x:x['pre5']>=0)]:
            sub=[x for x in rows if af(x) and pf(x)]; r=np.array([x['net'] for x in sub])*100
            print(f"{plab} {alab} {plab2} n={len(sub)} left%={(r<-5).mean()*100 if len(r) else np.nan:.1f} net_mean%={r.mean() if len(r) else np.nan:.3f}")

print("\n== P2 event-level quantities ==")
for cost in [0.0025,0.005,0.01]:
    for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
        r=np.array([x['gross']-cost for x in rows])*100
        print(f"cost={cost*100:.2f}% {lab} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} p10%={np.percentile(r,10):.3f} p90%={np.percentile(r,90):.3f} win%={(r>0).mean()*100:.1f} left<-5%={(r<-5).mean()*100:.1f}")
for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
    r=np.array([x['net'] for x in sorted(rows,key=lambda z:(z['entry'],z['sym']))])
    eq=np.cumprod(1+r); peak=np.maximum.accumulate(eq); dd=(eq/peak-1).min()*100
    print(f"seq-compound net0.5 {lab} n={len(r)} terminal_x={eq[-1]:.4f} maxDD%={dd:.2f} (sequential event compounding, overlaps ignored, not a portfolio)")
print("-- yearly net0.5 --")
for y in [str(i) for i in range(2021,2027)]:
    rows=sel({y}); r=np.array([x['net'] for x in rows])*100
    print(f"{y} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} left_n={(r<-5).sum()} left%={(r<-5).mean()*100:.1f} win%={(r>0).mean()*100:.1f} amt_cs_med={np.nanmedian([x['amt_cs'] for x in rows]):.3f} own60_med={np.nanmedian([x['amt_own60'] for x in rows]):.3f} pre5_med%={np.nanmedian([x['pre5'] for x in rows])*100:.2f}")
print("-- halves descriptive --")
for lab,rows in [("2021-23",sel({'2021','2022','2023'})),("2024-26",sel({'2024','2025','2026'})),("odd",[x for x in T if x['odd']==1]),("even",[x for x in T if x['odd']==0])]:
    r=np.array([x['net'] for x in rows])*100
    print(f"{lab} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} left%={(r<-5).mean()*100:.1f}")
wk=defaultdict(list)
for x in T:
    iso=datetime.date.fromisoformat(x['entry']).isocalendar(); wk[(iso[0],iso[1])].append(x['net']*100)
for lab,pred in [("2021-25",lambda k:k[0]<2026),("2026",lambda k:k[0]==2026),("2021-26",lambda k:True)]:
    wm=np.array([np.mean(v) for k,v in wk.items() if pred(k)])
    tval=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))) if len(wm)>1 else np.nan
    print(f"weekly {lab} weeks={len(wm)} weekly_mean%={wm.mean():.3f} weekly_std%={wm.std(ddof=1):.3f} t={tval:+.2f}")
print("-- rolling/expanding OOS descriptive --")
for y in range(2022,2027):
    prior=[x['net']*100 for x in T if int(x['y'])<y]; cur=[x['net']*100 for x in T if int(x['y'])==y]
    print(f"prior<{y} n={len(prior)} mean%={np.mean(prior):.3f} -> {y} n={len(cur)} mean%={np.mean(cur):.3f} left%={(np.array(cur)<-5).mean()*100:.1f}")
rall=np.array([x['net']*100 for x in sorted(T,key=lambda z:(z['entry'],z['sym']))])
for k in [30,50]:
    print(f"last{k} trades mean%={rall[-k:].mean():.3f} left%={(rall[-k:]<-5).mean()*100:.1f}; prior{len(rall)-k} mean%={rall[:-k].mean():.3f}")
print("\ntrials: 3 ex-ante features x fixed bins (5 each), 1 joint 2x2 descriptive; no filter added, no threshold scan, no bin selected as rule")
print("formal_pass=0 (W4 observation, 2026 decay; test only, no pass claim)")
