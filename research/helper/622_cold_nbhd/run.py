"""622 cold-pool parameter neighbourhood: threshold x hold x price-floor grid, platform vs isolated-peak descriptive only.
Engine/panel verbatim from 619 (614/608/603/598/593/588): 9y panel, elig main&traded&nhist>=120&Cf>=price_floor&~isST(PIT)&bad60==0&finite r20/off60&amt20>0;
pct ranks of r20/amt20/off60 within elig(price floor); cold mask pr>pr_min & po<=po_max & pa<=pa_max;
gate above[s] (main EW level>MA20), s=t-1, buy t close skip sealed limit-up/suspended, sell t+hold close defer sealed limit-down/suspended <=60d;
net=gross-0.5% (0.25/1% by shift). Centre cell (0.60/0.20/0.20, hold10, price>=3) must reproduce 619 exactly.
Grid: thr 5 levels joint (pr_min,po_max,pa_max)=(0.50,.30,.30)(.55,.25,.25)(.60,.20,.20)(.65,.15,.15)(.70,.10,.10) loose->tight;
hold 5/7/10/13/15; price floor 2.0/2.5/3.0/3.5/4.0. Total 125 cells = 125 parameter sets tried (trial count).
Neighbourhood describes platform/isolated peak ONLY; picking the best cell as a new rule is forbidden. Paper only."""
import os, hashlib, time, datetime as _dt, itertools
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
base_elig=main&traded&(nhist>=120)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
gate=np.zeros(T,bool); gate[1:]=above[:-1]
year_of=np.array([int(x[:4]) for x in days])
wk_id=np.array([_dt.date.fromisoformat(x).isocalendar()[0]*100+_dt.date.fromisoformat(x).isocalendar()[1] for x in days])

THR=[(0.50,0.30,0.30),(0.55,0.25,0.25),(0.60,0.20,0.20),(0.65,0.15,0.15),(0.70,0.10,0.10)]
THR_LAB=["T-2(.50/.30/.30)","T-1(.55/.25/.25)","T0(.60/.20/.20)","T+1(.65/.15/.15)","T+2(.70/.10/.10)"]
HOLD=[5,7,10,13,15]; PRICE=[2.0,2.5,3.0,3.5,4.0]
print(f"GRID thr={THR} hold={HOLD} price={PRICE} cells={len(THR)*len(HOLD)*len(PRICE)} (=trial count, descriptive only, best cell NOT a rule)")

ok_exit=traded&~dnS
def exit_for(tt,jj,hold):
    # 619 deferral, event-level (memory-light): sell t+hold, defer sealed limit-down/suspended <=60d
    ex=np.minimum(tt+hold,T-1); bad_e=~ok_exit[ex,jj]
    for k in range(1,61):
        cand=np.minimum(tt+hold+k,T-1)
        fix=bad_e&ok_exit[cand,jj]; ex=np.where(fix,cand,ex); bad_e=bad_e&~ok_exit[cand,jj]
        if not bad_e.any(): break
    return ex
del O,H,L,V,R,Rc,Hf,Lf,AMT,bs,d
import gc; gc.collect()

def cell_stats(tt,gross):
    net=gross-0.005; n=len(net)
    wk=wk_id[tt]; yr=year_of[tt]
    # week cluster-robust t for event mean
    dfw=pd.DataFrame({"wk":wk,"r":net-np.mean(net)})
    S=dfw.groupby("wk")["r"].sum().values; G=len(S)
    se=np.sqrt((G/(G-1))*np.sum(S**2))/n if G>1 else np.nan
    mean=net.mean()
    def seg(a,b):
        m=(yr>=a)&(yr<=b)
        return int(m.sum()), (net[m].mean() if m.any() else np.nan)
    ne,me=seg(2021,2023); nl,ml=seg(2024,2026)
    # day-equal mean
    dayeq=pd.DataFrame({"t":tt,"net":net}).groupby("t")["net"].mean()
    return dict(n=n,days=int(len(dayeq)),weeks=int(G),mean=mean,med=np.median(net),
                p10=np.quantile(net,.10),p90=np.quantile(net,.90),win=(net>0).mean(),
                se=se,t=mean/se,dayeq=dayeq.mean(),ne=ne,me=me,nl=nl,ml=ml,
                gross_mean=gross.mean())

rows=[]; centre=None; centre_ev=None
for pi,pf in enumerate(PRICE):
    elig=base_elig&(Cf>=pf)
    pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
    for ti,(prmin,pomax,pamax) in enumerate(THR):
        mask=elig&(pr>prmin)&(po<=pomax)&(pa<=pamax)
        cand=np.zeros_like(mask); cand[1:]=mask[:-1]&traded[1:]&~luS[1:]
        cand[:1]=False; cand[T-1:]=False
        sel=cand&gate[:,None]
        tt,jj=np.where(sel)
        for hi,hold in enumerate(HOLD):
            gross=P[exit_for(tt,jj,hold),jj]/P[tt,jj]-1.0
            s=cell_stats(tt,gross)
            s.update(pi=pi,ti=ti,hi=hi,pf=pf,thr=THR[ti],hold=hold)
            rows.append(s)
            print(f"CELL price>={pf:.1f} {THR_LAB[ti]} hold={hold} n={s['n']} days={s['days']} weeks={s['weeks']} "
                  f"mean={s['mean']*100:+.3f}% med={s['med']*100:+.3f}% p10={s['p10']*100:+.3f}% p90={s['p90']*100:+.3f}% win={s['win']*100:.1f}% "
                  f"se={s['se']*100:.3f}% wkcluster_t={s['t']:+.3f} dayeq={s['dayeq']*100:+.3f}% "
                  f"early21-23_n={s['ne']} mean={s['me']*100:+.3f}% late24-26_n={s['nl']} mean={s['ml']*100:+.3f}%")
            if pi==2 and ti==2 and hi==2:
                centre=s; centre_ev=(tt.copy(),gross.copy())
    del pr,pa,po,elig; gc.collect()
    print(f"PRICE_DONE pf={pf} elapsed={time.time()-t0:.0f}s",flush=True)

# centre alignment vs 619
c=centre
print(f"CENTRE n={c['n']} mean={c['mean']*100:+.3f}% med={c['med']*100:+.3f}% win={c['win']*100:.1f}% t={c['t']:+.3f} dayeq={c['dayeq']*100:+.3f}% "
      f"early_n={c['ne']} early_mean={c['me']*100:+.3f}% late_n={c['nl']} late_mean={c['ml']*100:+.3f}% (619 ref n=7923 mean+0.104% med-0.230% win48.6% t+0.160 dayeq+0.670% early2655/+1.254% late3474/-0.238%)")
assert c['n']==7923 and round(c['mean']*100,3)==0.104 and round(c['med']*100,3)==-0.230
assert round(c['win']*100,1)==48.6 and round(c['t'],3)==0.160 and round(c['dayeq']*100,3)==0.670
assert c['ne']==2655 and round(c['me']*100,3)==1.254 and c['nl']==3474 and round(c['ml']*100,3)==-0.238
print("ASSERT619 OK centre cell reproduces 619 exactly")
for cst in (0.0025,0.005,0.01):
    m=c['gross_mean']-cst
    print(f"CENTRE_COST cost={cst*100:.2f}% mean={m*100:+.3f}% t={m/c['se']:+.3f} (se={c['se']*100:.3f}% unchanged)")

# centre yearly + week-equal plain t + control (elig pool, same gate/hold/price)
tt,gross=centre_ev; net=gross-0.005; yr=year_of[tt]
for y in range(2018,2027):
    m=yr==y
    if m.any():
        dfw=pd.DataFrame({"wk":wk_id[tt[m]],"r":net[m]-net[m].mean()})
        S=dfw.groupby("wk")["r"].sum().values; G=len(S)
        se=np.sqrt((G/(G-1))*np.sum(S**2))/m.sum()
        print(f"CENTRE_YEAR {y} n={int(m.sum())} weeks={G} mean={net[m].mean()*100:+.3f}% med={np.median(net[m])*100:+.3f}% win={(net[m]>0).mean()*100:.1f}% wkcluster_t={net[m].mean()/se:+.3f}")
wkm=pd.DataFrame({"wk":wk_id[tt],"net":net}).groupby("wk")["net"].mean().values
print(f"CENTRE_WEEKEQ weeks={len(wkm)} week_mean_of_means={wkm.mean()*100:+.3f}% plain_t={wkm.mean()/(wkm.std(ddof=1)/np.sqrt(len(wkm))):+.3f} week_pos={(wkm>0).mean()*100:.1f}%")
elig3=base_elig&(Cf>=3.0)
cand=np.zeros_like(elig3); cand[1:]=elig3[:-1]&traded[1:]&~luS[1:]; cand[T-1:]=False
sel=cand&gate[:,None]; tt2,jj2=np.where(sel)
g2=P[exit_for(tt2,jj2,10),jj2]/P[tt2,jj2]-1.0; cs=cell_stats(tt2,g2)
print(f"CONTROL elig_pool(price>=3,gate,hold10) n={cs['n']} mean={cs['mean']*100:+.3f}% med={cs['med']*100:+.3f}% win={cs['win']*100:.1f}% wkcluster_t={cs['t']:+.3f} dayeq={cs['dayeq']*100:+.3f}% early_mean={cs['me']*100:+.3f}% late_mean={cs['ml']*100:+.3f}%")
# weekly paired diff centre - control
a=pd.DataFrame({"wk":wk_id[tt],"net":net}).groupby("wk")["net"].mean()
b=pd.DataFrame({"wk":wk_id[tt2],"net":g2-0.005}).groupby("wk")["net"].mean()
both=pd.concat([a,b],axis=1,keys=["cold","ctrl"]).dropna(); diff=(both["cold"]-both["ctrl"]).values
print(f"CONTROL_DIFF paired_weeks={len(diff)} cold_minus_ctrl_weekmean={diff.mean()*100:+.3f}pp plain_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):+.3f}")

# heat tables
def get(pi,ti,hi): return [r for r in rows if r['pi']==pi and r['ti']==ti and r['hi']==hi][0]
for pi,pf in enumerate(PRICE):
    print(f"\nHEAT_MEAN% price>={pf:.1f} rows=thr cols=hold{HOLD}")
    for ti in range(5):
        print(f"  {THR_LAB[ti]:18s} "+" ".join(f"{get(pi,ti,hi)['mean']*100:+7.3f}" for hi in range(5)))
    print(f"HEAT_T price>={pf:.1f} rows=thr cols=hold{HOLD}")
    for ti in range(5):
        print(f"  {THR_LAB[ti]:18s} "+" ".join(f"{get(pi,ti,hi)['t']:+7.3f}" for hi in range(5)))
    print(f"HEAT_N price>={pf:.1f} rows=thr cols=hold{HOLD}")
    for ti in range(5):
        print(f"  {THR_LAB[ti]:18s} "+" ".join(f"{get(pi,ti,hi)['n']:7d}" for hi in range(5)))
print("\nHEAT_MEAN% hold=10 rows=thr cols=price"+str(PRICE))
for ti in range(5):
    print(f"  {THR_LAB[ti]:18s} "+" ".join(f"{get(pi,ti,2)['mean']*100:+7.3f}" for pi in range(5)))
print("HEAT_MEAN% thr=T0 rows=price cols=hold"+str(HOLD))
for pi,pf in enumerate(PRICE):
    print(f"  price>={pf:.1f}          "+" ".join(f"{get(pi,2,hi)['mean']*100:+7.3f}" for hi in range(5)))

# marginals (mean of cell means over other dims; descriptive)
for name,key,vals,lab in [("thr",'ti',range(5),THR_LAB),("hold",'hi',range(5),[str(h) for h in HOLD]),
                          ("price",'pi',range(5),[str(p) for p in PRICE])]:
    for v in vals:
        sub=[r for r in rows if r[key]==v]
        print(f"MARGINAL {name}={lab[v]} cells={len(sub)} cellmean_avg={np.mean([r['mean'] for r in sub])*100:+.3f}% "
              f"cellmean_med={np.median([r['mean'] for r in sub])*100:+.3f}% t_avg={np.mean([r['t'] for r in sub]):+.3f} "
              f"share_mean_pos={np.mean([r['mean']>0 for r in sub])*100:.0f}% share_t>=1.96={np.mean([r['t']>=1.96 for r in sub])*100:.0f}% "
              f"early_avg={np.mean([r['me'] for r in sub])*100:+.3f}% late_avg={np.mean([r['ml'] for r in sub])*100:+.3f}%")

# platform / isolated-peak diagnostics
means=np.array([r['mean'] for r in rows]); ts=np.array([r['t'] for r in rows])
print(f"\nGRID_DIST cells=125 mean_pos={int((means>0).sum())}/125 ({(means>0).mean()*100:.1f}%) t>=1.96={int((ts>=1.96).sum())}/125 t>=1={int((ts>=1).sum())}/125 t<0={int((ts<0).sum())}/125 "
      f"cellmean p10={np.quantile(means,.1)*100:+.3f}% med={np.median(means)*100:+.3f}% p90={np.quantile(means,.9)*100:+.3f}% max={means.max()*100:+.3f}% min={means.min()*100:+.3f}%")
print(f"GRID_DIST early_pos={int(sum(r['me']>0 for r in rows))}/125 late_pos={int(sum(r['ml']>0 for r in rows))}/125 both_seg_pos={int(sum(r['me']>0 and r['ml']>0 for r in rows))}/125")
rank_mean=1+int((means>c['mean']).sum()); rank_t=1+int((ts>c['t']).sum())
print(f"CENTRE_RANK by_mean={rank_mean}/125 by_t={rank_t}/125 (1=highest; descriptive, not selection)")
def neighbours(pi,ti,hi):
    out=[]
    for dpi,dti,dhi,lab in [(1,0,0,'price+1'),(-1,0,0,'price-1'),(0,1,0,'thr+1'),(0,-1,0,'thr-1'),(0,0,1,'hold+1'),(0,0,-1,'hold-1')]:
        q=(pi+dpi,ti+dti,hi+dhi)
        if all(0<=x<5 for x in q): out.append((lab,get(*q)))
    return out
for lab,r in neighbours(2,2,2):
    print(f"CENTRE_NB {lab} price>={r['pf']:.1f} {THR_LAB[r['ti']]} hold={r['hold']} n={r['n']} mean={r['mean']*100:+.3f}% (d={(r['mean']-c['mean'])*100:+.3f}pp) t={r['t']:+.3f} early={r['me']*100:+.3f}% late={r['ml']*100:+.3f}%")
nb=[r for _,r in neighbours(2,2,2)]
print(f"CENTRE_NB_SUMMARY face6 mean_avg={np.mean([r['mean'] for r in nb])*100:+.3f}% mean_min={min(r['mean'] for r in nb)*100:+.3f}% mean_max={max(r['mean'] for r in nb)*100:+.3f}% pos={sum(r['mean']>0 for r in nb)}/6 t>=1.96={sum(r['t']>=1.96 for r in nb)}/6")
# 26-neighbourhood (Chebyshev<=1) around centre
cube=[get(pi,ti,hi) for pi in (1,2,3) for ti in (1,2,3) for hi in (1,2,3)]
print(f"CENTRE_CUBE27 mean_avg={np.mean([r['mean'] for r in cube])*100:+.3f}% mean_med={np.median([r['mean'] for r in cube])*100:+.3f}% pos={sum(r['mean']>0 for r in cube)}/27 t>=1.96={sum(r['t']>=1.96 for r in cube)}/27 t_avg={np.mean([r['t'] for r in cube]):+.3f} both_seg_pos={sum(r['me']>0 and r['ml']>0 for r in cube)}/27")
# max cell diagnostics ONLY to judge isolation; forbidden as rule
for crit,key in [("mean",'mean'),("t",'t')]:
    rmax=max(rows,key=lambda r:r[key])
    nbs=neighbours(rmax['pi'],rmax['ti'],rmax['hi'])
    print(f"MAXCELL_{crit} price>={rmax['pf']:.1f} {THR_LAB[rmax['ti']]} hold={rmax['hold']} n={rmax['n']} mean={rmax['mean']*100:+.3f}% t={rmax['t']:+.3f} early={rmax['me']*100:+.3f}% late={rmax['ml']*100:+.3f}% "
          f"face_nb={len(nbs)} nb_mean_avg={np.mean([r['mean'] for _,r in nbs])*100:+.3f}% nb_mean_max={max(r['mean'] for _,r in nbs)*100:+.3f}% nb_pos={sum(r['mean']>0 for _,r in nbs)}/{len(nbs)} nb_t>=1.96={sum(r['t']>=1.96 for _,r in nbs)}/{len(nbs)} (DIAGNOSTIC ONLY, forbidden as new rule)")
    for lab,r in nbs:
        print(f"  MAXNB_{crit} {lab} mean={r['mean']*100:+.3f}% t={r['t']:+.3f} n={r['n']}")
# smoothness: adjacent-cell mean differences along each axis
for axis,name in [(0,'price'),(1,'thr'),(2,'hold')]:
    diffs=[]
    for pi,ti,hi in itertools.product(range(5),repeat=3):
        q=[pi,ti,hi]
        if q[axis]<4:
            q2=q.copy(); q2[axis]+=1
            diffs.append(abs(get(*q2)['mean']-get(pi,ti,hi)['mean']))
    diffs=np.array(diffs)
    print(f"SMOOTH axis={name} adj_pairs={len(diffs)} |dmean| med={np.median(diffs)*100:.3f}pp p90={np.quantile(diffs,.9)*100:.3f}pp max={diffs.max()*100:.3f}pp")

print("\nTRIALS 125 grid cells = 125 parameter sets tried (5 thr x 5 hold x 5 price); neighbourhood descriptive only, best cell forbidden as rule, 0 rules derived")
print("NOTE overlapping events not a portfolio (no terminal/drawdown); week-cluster t not HAC/multiple-testing corrected (125 cells: t>=1.96 share expected inflated by selection if cherry-picked); thr axis moves 3 cutoffs jointly, single-cutoff effects not separated; price floor changes elig universe AND pct-rank base; net=gross-flat cost, extra slippage unverified; survivorship/delisted unverified. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
