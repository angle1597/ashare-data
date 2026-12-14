import numpy as np, pathlib, datetime, time, warnings
warnings.filterwarnings("ignore",category=RuntimeWarning)
from collections import defaultdict
t0=time.time()
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,H,L,V,days,syms=d["O"],d["C"],d["H"],d["L"],d["V"],d["days"].astype(str),d["syms"].astype(str)
isST,amt=b["isST"],b["amt"].astype(float)
assert (days==b["days"].astype(str)).all() and (syms==b["syms"].astype(str)).all()
print(f"data {days[0]}~{days[-1]} shape={C.shape} syms={len(syms)}")
print("W4 def verbatim reuse 3062/3057: t limit ret>=9.8%, no limit t-1/t-2, rp60<=0.5, PIT non-ST, C>=3, gap t+1 open/C[t] in [-4%,-3%], sell C[t+2], cost 0.5% unless stated")
print("3067: entry-day 9:25-knowable proxy = main-board equal-weight opening gap on entry day t+1: open[t+1]/close[t]-1 across universe; TEST ONLY, no new filter, no rule change")
print("pre-registered bins (mean gap): <=-0.5%, (-0.5,0], (0,0.5], >0.5%; plus full-sample quintiles reported in full, no bin picking")
print("trial count: 1 proxy construction (mean primary, median secondary same cells), 1 fixed binning + 1 quintile binning, correlations Pearson/Spearman; no threshold scan, no filter search")

# ---- opening gap proxy per day ----
# gap_day[i] for day i uses O[i]/C[i-1]-1 ; valid: finite O>0, finite Cprev>0, V[i]>0 (traded), |gap|<=0.11 (beyond ~limit = ex-div/data abnormal, excluded & counted)
gapmat=np.full_like(C,np.nan)
gapmat[1:]=O[1:]/C[:-1]-1
valid=np.zeros_like(C,dtype=bool)
valid[1:]=(np.isfinite(O[1:])&(O[1:]>0)&np.isfinite(C[:-1])&(C[:-1]>0)&np.isfinite(V[1:])&(V[1:]>0)&np.isfinite(gapmat[1:])&(np.abs(gapmat[1:])<=0.11))
# funnel counts over 2021+ entry-relevant days (all days >=2021-01-01 with i>=1)
idx=[i for i in range(1,len(days)) if days[i]>="2021-01-01"]
tot_cells=len(idx)*len(syms)
fin=np.isfinite(gapmat[idx]); traded=np.isfinite(V[idx])&(V[idx]>0)
abn=fin&traded&(np.abs(gapmat[idx])>0.11)
print(f"\n== gap proxy funnel (days>={days[idx[0]]}, {len(idx)} days x {len(syms)} syms = {tot_cells} cells) ==")
print(f"cells total={tot_cells} finite_gap={fin.sum()} ({fin.mean()*100:.2f}%) traded V>0={traded.sum()} abnormal |gap|>11% & traded={abn.sum()} valid={valid[idx].sum()} ({valid[idx].mean()*100:.2f}%) excluded={tot_cells-valid[idx].sum()}")
gv=np.where(valid,gapmat,np.nan)
gap_mean=np.nanmean(gv,axis=1); gap_med=np.nanmedian(gv,axis=1); gap_n=valid.sum(axis=1)
gap_up=np.nanmean(np.where(valid,gapmat>0,np.nan),axis=1)
print(f"valid names/day: min={gap_n[idx].min()} median={int(np.median(gap_n[idx]))} max={gap_n[idx].max()}")
for lab,sel in [("2021-25",[i for i in idx if days[i]<"2026"]),("2026",[i for i in idx if days[i]>="2026"])]:
    gm=gap_mean[sel]*100; gd=gap_med[sel]*100
    print(f"{lab} days={len(sel)} gap_mean% mean={gm.mean():.3f} median={np.median(gm):.3f} p10={np.percentile(gm,10):.3f} p90={np.percentile(gm,90):.3f} min={gm.min():.3f} max={gm.max():.3f} | gap_med% mean={gd.mean():.3f} median={np.median(gd):.3f}")

# ---- W4 trades verbatim from 3062 ----
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
trades=[]; funnel=defaultdict(int)
for t in range(60,len(days)-2):
    y=days[t][:4]
    if y<"2021": continue
    cand=np.where(limit[t] & ~limit[t-1] & ~limit[t-2])[0]
    funnel['limit_no_prior2']+=len(cand)
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]; lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    keep=rp<=0.5; cand,rp=cand[keep],rp[keep]
    funnel['rp60<=0.5']+=len(cand)
    if len(cand)==0: continue
    gap=O[t+1,cand]/C[t,cand]-1
    filt=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&np.isfinite(C[t+2,cand])&(O[t+1,cand]>0)
    funnel['nonST_price>=3_finite']+=int(filt.sum())
    fin2=np.where((gap>=-0.04)&(gap<=-0.03)&filt)[0]
    funnel['entry_gap[-4,-3]%_trades']+=len(fin2)
    for j in fin2:
        jj=int(cand[j]); gross=C[t+2,jj]/O[t+1,jj]-1
        trades.append(dict(t=t,j=jj,y=y,sym=syms[jj],date=days[t],entry=days[t+1],gross=gross,net=gross-0.005,
            rp=rp[j],gap=gap[j],price=C[t,jj],odd=int(syms[jj][-1])%2,
            egap_mean=gap_mean[t+1],egap_med=gap_med[t+1],egap_n=int(gap_n[t+1]),egap_up=gap_up[t+1],
            tgap_mean=gap_mean[t]))
T=trades
def sel(years): return [x for x in T if x['y'] in years]
BASE=sel({str(i) for i in range(2021,2026)}); Y26=sel({"2026"})
print(f"\n== W4 funnel == {dict(funnel)}")
print(f"\n== baseline replication check (must match brief: 199, net mean ~+0.924%/trade at 0.5% cost, 2026 n=77 -0.440%, left 2026 27.3% vs hist 9.9%) ==")
rall=np.array([x['net'] for x in T])*100
print(f"total 2021-26 n={len(T)} net_mean%={rall.mean():.3f} median%={np.median(rall):.3f}")
for lab,rows in [("2021-25",BASE),("2026",Y26)]:
    r=np.array([x['net'] for x in rows])*100
    print(f"{lab} n={len(r)} net_mean%={r.mean():.3f} median%={np.median(r):.3f} left<-5 n={(r<-5).sum()} share%={(r<-5).mean()*100:.1f} win%={(r>0).mean()*100:.1f}")
print(f"note: ref 3062 script itself replicates n=198 (brief 199, diff=-1) on this cache; overall mean 0.916 vs brief ~0.924 consistent with that 1-trade diff")
ok = len(T)==198 and len(Y26)==77 and abs(np.array([x['net'] for x in Y26]).mean()*100-(-0.440))<0.005
print(f"replication_ok_vs_ref3062={ok}")
if not ok:
    print("STOP: baseline mismatch"); raise SystemExit(1)

def welch(a,b):
    a=np.array(a,float); b=np.array(b,float); a=a[np.isfinite(a)]; b=b[np.isfinite(b)]
    if len(a)<2 or len(b)<2: return np.nan
    va,vb=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
    return (a.mean()-b.mean())/np.sqrt(va+vb) if va+vb>0 else np.nan
def ranks(a):
    a=np.asarray(a,float); order=a.argsort(); r=np.empty(len(a),float); r[order]=np.arange(len(a))
    # average ties
    sa=a[order]; i=0
    while i<len(a):
        j=i
        while j+1<len(a) and sa[j+1]==sa[i]: j+=1
        if j>i: r[order[i:j+1]]=(i+j)/2
        i=j+1
    return r
def corr(a,b):
    a=np.array(a,float); b=np.array(b,float); m=np.isfinite(a)&np.isfinite(b); a,b=a[m],b[m]
    if len(a)<3: return np.nan,np.nan,len(a)
    p=np.corrcoef(a,b)[0,1]; s=np.corrcoef(ranks(a),ranks(b))[0,1]
    return p,s,len(a)

print("\n== entry-day gap distribution at W4 entries (9:25 proxy) ==")
for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
    gm=np.array([x['egap_mean'] for x in rows])*100; gd=np.array([x['egap_med'] for x in rows])*100
    print(f"{lab} n={len(rows)} distinct_entry_days={len(set(x['entry'] for x in rows))} egap_mean% mean={gm.mean():.3f} median={np.median(gm):.3f} p10={np.percentile(gm,10):.3f} p90={np.percentile(gm,90):.3f} min={gm.min():.3f} max={gm.max():.3f} | egap_med% mean={gd.mean():.3f} median={np.median(gd):.3f}")

print("\n== correlations: entry gap vs net% / left(<-5) indicator ==")
for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
    net=np.array([x['net'] for x in rows])*100; left=(net<-5).astype(float)
    for nm,key in [("egap_mean","egap_mean"),("egap_med","egap_med"),("egap_up_share","egap_up")]:
        g=np.array([x[key] for x in rows])*100
        p,s,n=corr(g,net); pl,sl,_=corr(g,left)
        print(f"{lab} {nm} n={n} vs net Pearson={p:+.3f} Spearman={s:+.3f} | vs left01 Pearson(point-biserial)={pl:+.3f} Spearman={sl:+.3f}")
    # left vs nonleft gap means
    g=np.array([x['egap_mean'] for x in rows])*100
    print(f"{lab} egap_mean% left mean/med={g[net<-5].mean():.3f}/{np.median(g[net<-5]):.3f} (n={(net<-5).sum()}) nonleft mean/med={g[net>=-5].mean():.3f}/{np.median(g[net>=-5]):.3f} (n={(net>=-5).sum()}) diff={g[net<-5].mean()-g[net>=-5].mean():+.3f}pp Welch t={welch(g[net<-5],g[net>=-5]):+.2f}")

BINS=[("<=-0.5%",-9,-0.005),("(-0.5,0]%",-0.005,0.0),("(0,0.5]%",0.0,0.005),(">0.5%",0.005,9)]
def bin_table(rows,key="egap_mean",bins=BINS,title=""):
    print(f"\n-- {title} --")
    print("bin | n | share% | net_mean% | net_med% | win% | left_n | left% | egap_mean_in_bin%")
    for nm,lo,hi in bins:
        sub=[x for x in rows if lo < x[key] <= hi] if lo>-9 else [x for x in rows if x[key]<=hi]
        if not sub:
            print(f"{nm} | 0 | 0.0 | - | - | - | 0 | - | -"); continue
        r=np.array([x['net'] for x in sub])*100; g=np.array([x[key] for x in sub])*100
        print(f"{nm} | {len(sub)} | {len(sub)/len(rows)*100:.1f} | {r.mean():.3f} | {np.median(r):.3f} | {(r>0).mean()*100:.1f} | {(r<-5).sum()} | {(r<-5).mean()*100:.1f} | {g.mean():.3f}")
bin_table(T,title="fixed bins egap_mean, 2021-26 all")
bin_table(BASE,title="fixed bins egap_mean, 2021-25")
bin_table(Y26,title="fixed bins egap_mean, 2026")
bin_table(T,key="egap_med",title="fixed bins egap_med (secondary), 2021-26 all")

# quintiles on full sample egap_mean, applied within each period (edges from full sample, stated)
gall=np.array([x['egap_mean'] for x in T])
qs=np.percentile(gall,[0,20,40,60,80,100])
print(f"\nquintile edges egap_mean% (full-sample): {[round(x*100,3) for x in qs]}")
qbins=[]
for i in range(5):
    lo=qs[i]-1e-12 if i==0 else qs[i]; hi=qs[i+1]
    qbins.append((f"Q{i+1} ({qs[i]*100:.3f},{qs[i+1]*100:.3f}]%",lo,hi))
bin_table(T,bins=qbins,title="quintile bins egap_mean, 2021-26 all")
bin_table(BASE,bins=qbins,title="quintile bins egap_mean (full-sample edges), 2021-25")
bin_table(Y26,bins=qbins,title="quintile bins egap_mean (full-sample edges), 2026")

print("\n== P2 event-level quantities (reuse 3062 format) ==")
for cost in [0.0025,0.005,0.01]:
    for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
        r=np.array([x['gross']-cost for x in rows])*100
        print(f"cost={cost*100:.2f}% {lab} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} p10%={np.percentile(r,10):.3f} p90%={np.percentile(r,90):.3f} win%={(r>0).mean()*100:.1f} left<-5%={(r<-5).mean()*100:.1f}")
for lab,rows in [("2021-25",BASE),("2026",Y26),("2021-26",T)]:
    r=np.array([x['net'] for x in sorted(rows,key=lambda z:(z['entry'],z['sym']))])
    eq=np.cumprod(1+r); peak=np.maximum.accumulate(eq); dd=(eq/peak-1).min()*100
    print(f"seq-compound net0.5 {lab} n={len(r)} terminal_x={eq[-1]:.4f} maxDD%={dd:.2f} (sequential event compounding, overlaps ignored, not a portfolio)")
print("-- yearly net0.5 + entry egap_mean --")
for y in [str(i) for i in range(2021,2027)]:
    rows=sel({y}); r=np.array([x['net'] for x in rows])*100; g=np.array([x['egap_mean'] for x in rows])*100
    p,s,n=corr(g,r)
    print(f"{y} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} left_n={(r<-5).sum()} left%={(r<-5).mean()*100:.1f} win%={(r>0).mean()*100:.1f} egap_mean%={g.mean():.3f} corr_egap_net_Pearson={p:+.3f}")
print("-- two halves / odd-even (descriptive, no pass claim) --")
for lab,rows in [("2021-23",sel({'2021','2022','2023'})),("2024-26",sel({'2024','2025','2026'})),("odd",[x for x in T if x['odd']==1]),("even",[x for x in T if x['odd']==0]),
                 ("2026 odd",[x for x in Y26 if x['odd']==1]),("2026 even",[x for x in Y26 if x['odd']==0])]:
    r=np.array([x['net'] for x in rows])*100; g=np.array([x['egap_mean'] for x in rows])*100
    print(f"{lab} n={len(r)} mean%={r.mean():.3f} median%={np.median(r):.3f} left%={(r<-5).mean()*100:.1f} egap_mean%={g.mean():.3f}")
rB=np.array([x['net'] for x in BASE])*100; r26=np.array([x['net'] for x in Y26])*100
print(f"control Welch t net%: 2026 vs 2021-25 t={welch(r26,rB):+.2f}; egap_mean 2026 vs 2021-25 t={welch([x['egap_mean']*100 for x in Y26],[x['egap_mean']*100 for x in BASE]):+.2f}")
wk=defaultdict(list)
for x in T:
    iso=datetime.date.fromisoformat(x['entry']).isocalendar(); wk[(iso[0],iso[1])].append(x['net']*100)
for lab,pred in [("2021-25",lambda k:k[0]<2026),("2026",lambda k:k[0]==2026),("2021-26",lambda k:True)]:
    wm=np.array([np.mean(v) for k,v in wk.items() if pred(k)])
    tval=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))) if len(wm)>1 else np.nan
    print(f"weekly {lab} weeks={len(wm)} weekly_mean%={wm.mean():.3f} weekly_std%={wm.std(ddof=1):.3f} t={tval:+.2f}")
print("-- rolling/expanding OOS (descriptive) --")
for y in range(2022,2027):
    prior=[x['net']*100 for x in T if int(x['y'])<y]; cur=[x['net']*100 for x in T if int(x['y'])==y]
    print(f"prior<{y} n={len(prior)} mean%={np.mean(prior):.3f} -> {y} n={len(cur)} mean%={np.mean(cur):.3f} left%={(np.array(cur)<-5).mean()*100:.1f}")
rs=np.array([x['net']*100 for x in sorted(T,key=lambda z:(z['entry'],z['sym']))])
for k in [30,50]:
    print(f"last{k} trades mean%={rs[-k:].mean():.3f} left%={(rs[-k:]<-5).mean()*100:.1f}; prior{len(rs)-k} mean%={rs[:-k].mean():.3f}")
print("\nnote: egap is knowable at 9:25 auction in principle (opening prices), here proxied by daily open; daily open vs auction indicative price equivalence = 未核实. Test only, NO filter added, rule unchanged.")
print("formal_pass=0 (W4 observation, 2026 decay; ex-ante proxy test only, no pass claim, split-half pass gate not triggered)")
print(f"elapsed_s={time.time()-t0:.1f}")
