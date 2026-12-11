#!/usr/bin/env python3
"""Item 369: rule-62 signal percentile threshold neighbourhood 27-cell grid.
Frozen engine from item 349: data cache_full5_v2.npz + bs_aligned_v2.npz;
main board incl delisted, PIT isST excluded, listed>=120d, close>=3,
no |R|>25% prior 60d; signal t-1 G1 r20 pct>r_thr / G2 amt20 pct<=a_thr /
G3 off60 pct<=o_thr, G4 entry-day main-board EW level>20d MA; buy t close
(traded, not sealed LU), hold H=10 trading days, sell close (sealed
LD/suspension defer), 8 slots, seeds 0..29 per cell, costs 0.25/0.5/1%
roundtrip, window 2021-01-04..2026-11-30.
Grid r_thr in {0.5,0.6,0.7} x a_thr in {0.1,0.2,0.3} x o_thr in {0.1,0.2,0.3}
=27 cells; baseline (0.6,0.2,0.2) anchor med 2.535 @0.5% (item 349).
Trials=27 cells (x3 costs reported, not independent); best cell is 27-choose-1
and must be discounted; judge platform vs spike only, do not re-tune.
Yearly/segment standalone = pseudo-OOS, NOT rolling OOS. Paper only."""
import os, hashlib, datetime as dt, time, itertools
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
print(f"FUNNEL elig_per_day={elig[S-1:E-1].sum()/(E-S-1):.1f}")
exec_t=traded&~luS&elig

def make_cand(r_thr,a_thr,o_thr):
    mask=elig&(pr>r_thr)&(pa<=a_thr)&(po<=o_thr)
    cand=[None]*T
    for t in range(S,E):
        idx=np.where(mask[t-1]&exec_t[t])[0]
        if len(idx): cand[t]=idx
    return cand, mask[S-1:E-1].sum()/(E-S-1)

def run_port(cand,Hd=10,seeds=range(30),start=S,end=E,K=8,costs=(0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(1+P[t,i]/P[ent[j],i]-1-costs); tl+=1; hold[j]=-1
            if t<end and above[t] and cand[t] is not None and len(cand[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)

def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    lv2=np.cumprod(1+mret[s0+1:e0+1]); pk2=np.maximum.accumulate(lv2)
    print(f"BENCH_EW segment={seg} fin={lv2[-1]:.3f} mdd={(lv2/pk2-1).min():.3f}")
for y in range(2021,2027):
    idx=[t for t in range(S,E+1) if days[t][:4]==str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")

dd=np.array(days[S:E+1]); wk={}
for i,x in enumerate(dd[1:]):
    k=dt.date.fromisoformat(x).isocalendar()[:2]; wk[k]=wk.get(k,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out={}; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])

cells=[]
for r_thr,a_thr,o_thr in itertools.product((0.5,0.6,0.7),(0.1,0.2,0.3),(0.1,0.2,0.3)):
    cand,per_day=make_cand(r_thr,a_thr,o_thr)
    o=run_port(cand)
    meds=[float(np.median(o["fin"][:,ci])) for ci in range(3)]
    f=o["fin"][:,1]
    cells.append(dict(r=r_thr,a=a_thr,o=o_thr,med=meds[1],meds=meds,
                      p10=float(np.percentile(f,10)),p90=float(np.percentile(f,90)),
                      mdd=float(np.median(o["mdd"][:,1])),ntr=float(np.median(o["ntr"])),
                      occ=float(o["occ"].mean()),per_day=float(per_day),obj=o,cand=cand))
    tag=" BASELINE" if (r_thr,a_thr,o_thr)==(0.6,0.2,0.2) else ""
    print(f"CELL r20>{r_thr} amt20<={a_thr} off60<={o_thr}{tag} cand_per_day={per_day:.2f} "
          f"cost0.25 med={meds[0]:.3f} cost0.5 med={meds[1]:.3f} p10={cells[-1]['p10']:.3f} p90={cells[-1]['p90']:.3f} "
          f"cost1 med={meds[2]:.3f} mdd_med={cells[-1]['mdd']:.3f} ntr_med={cells[-1]['ntr']:.0f} occ_mean={cells[-1]['occ']:.2f}",flush=True)

med_all=np.array([c["med"] for c in cells])
order=np.argsort(med_all)
base=[c for c in cells if (c["r"],c["a"],c["o"])==(0.6,0.2,0.2)][0]
rank=int((med_all<base["med"]).sum())+1
print(f"GRID27 cost0.5 med-of-cells={np.median(med_all):.3f} q25={np.percentile(med_all,25):.3f} q75={np.percentile(med_all,75):.3f} "
      f"min={med_all.min():.3f} max={med_all.max():.3f} cells_med>2:{int((med_all>2).sum())}/27 >1.5:{int((med_all>1.5).sum())}/27 "
      f">1:{int((med_all>1).sum())}/27 <=1:{int((med_all<=1).sum())}/27")
for lbl,c in (("WORST",cells[order[0]]),("BEST",cells[order[-1]]),("BASELINE",base)):
    print(f"{lbl} r20>{c['r']} amt20<={c['a']} off60<={c['o']} med0.5={c['med']:.3f} p10={c['p10']:.3f} p90={c['p90']:.3f} "
          f"mdd_med={c['mdd']:.3f} ntr_med={c['ntr']:.0f} occ={c['occ']:.2f} cand_per_day={c['per_day']:.2f}")
print(f"BASELINE_RANK {rank}/27 ascending (1=worst); anchor check med={base['med']:.3f} vs 2.535 item349")
# marginal means per threshold level (descriptive, cells correlated)
for key,vals in (("r",(0.5,0.6,0.7)),("a",(0.1,0.2,0.3)),("o",(0.1,0.2,0.3))):
    print("MARGINAL "+" ".join(f"{key}={v}:med_of_9={np.median([c['med'] for c in cells if c[key]==v]):.3f}" for v in vals))
# baseline full breakdown for P2 table
o=base["obj"]
for ci,c in enumerate(["0.25%","0.5%","1%"]):
    print(f"BASELINE FULL cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}")
wa=weekly(o["curves"][:,:,1])
tt,pp=stats.ttest_1samp(wa.mean(1)-br,0)
print(f"BASELINE WEEKLY cost=0.5% vs EW: n_weeks={len(br)} mean_diff_log={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    os_=run_port(base["cand"],start=s0,end=e0)
    print(f"BASELINE SEGMENT {seg} standalone: "+" | ".join(f"{c} {summ(os_,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"])))
for y in range(2021,2027):
    s0=S if y==2021 else days.index(next(x for x in days if x>=f"{y}-01-01"))
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    oy=run_port(base["cand"],start=s0,end=e0)
    print(f"BASELINE YEAR {y} {days[s0]}..{days[e0]} cost=0.5%: {summ(oy,1)} occ={oy['occ'].mean():.2f}")
print(f"TRIALS 27 cells x 3 costs reported (costs not independent trials); seeds 0..29 per cell; "
      f"best cell is 27-choose-1, discount accordingly, do not re-tune thresholds on this grid. "
      f"Yearly/segment=pseudo-OOS not rolling OOS. Elapsed {time.time()-t0:.0f}s. close slippage未核实; paper only.")
