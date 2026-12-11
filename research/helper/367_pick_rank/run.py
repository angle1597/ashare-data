#!/usr/bin/env python3
"""Item 367: rule-62 pick method sensitivity: random vs r20-percentile ranked.
Frozen 62 engine (same as item 349, H=10): data cache_full5_v2.npz +
bs_aligned_v2.npz (SHA printed); main board incl delisted, PIT isST excluded,
listed>=120d, close>=3, no |R|>25% prior 60d; signal t-1 G1 r20 pct>0.6 /
G2 amt20 pct<=0.2 / G3 off60 pct<=0.2, G4 entry-day main-board EW level>20d MA;
buy t close (traded, not sealed LU), hold 10 trading days, sell close
(sealed LD/suspension defer), 8 slots, costs 0.25/0.5/1% roundtrip,
window 2021-01-04..2026-11-30.
ONLY pick method varies when filling k free slots from that day's candidate
list (candidates/day ~7.7, so literal 'top 8/day' cannot exceed 8 slots;
operationalisation = top-k among candidates, k=free slots):
  random   : rng.choice without replacement, seeds 0..29 (baseline anchor
             0.5% median final 2.535 must reproduce)
  r20_desc : highest t-1 r20 percentile first (strongest 20d momentum in pool;
             G1 already requires pct>0.6, so this doubles down on strength)
  r20_asc  : lowest t-1 r20 percentile first (just above 0.6 threshold,
             weakest momentum still passing G1)
Ranked modes are deterministic: 30 seeds run anyway, seed dispersion must be
zero (checked). Trials=3 modes x 3 costs=9 this item (segments/years are
standalone re-runs of same modes, pseudo-OOS not rolling OOS); prior item 293
already tested adding in-pool ranking (2.265<2.535) - count cumulatively,
do not pick the better direction as a new rule. Paper only."""
import os, hashlib, datetime as dt, time, warnings
warnings.filterwarnings('ignore',message='All-NaN slice encountered')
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
G=[elig&(pr>0.6),elig&(pa<=0.2),elig&(po<=0.2)]
mask=G[0]&G[1]&G[2]
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i,nm in enumerate(["G1_r20>0.6","G2_amt20<=0.2","G3_off60<=0.2"]):
    base=elig[S-1:E-1].sum(); pas=G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
print(f"FUNNEL elig_per_day={elig[S-1:E-1].sum()/(E-S-1):.1f} mask62_per_day={mask[S-1:E-1].sum()/(E-S-1):.2f}")
exec_t=traded&~luS&elig
cand=[None]*T
for t in range(S,E):
    idx=np.where(mask[t-1]&exec_t[t])[0]
    if len(idx): cand[t]=idx
ncand=sum(len(cand[t]) for t in range(S,E) if above[t] and cand[t] is not None)
ndays=sum(1 for t in range(S,E) if above[t] and cand[t] is not None)
print(f"FUNNEL cand62_above_total={ncand} cand_days_above={ndays} cand_per_day_above={ncand/ndays:.2f}")
# r20 percentile distribution inside candidate pool (t-1 values)
pool_pr=np.concatenate([pr[t-1,cand[t]] for t in range(S,E) if above[t] and cand[t] is not None])
print(f"POOL r20pct t-1: min={pool_pr.min():.3f} p25={np.percentile(pool_pr,25):.3f} med={np.median(pool_pr):.3f} "
      f"p75={np.percentile(pool_pr,75):.3f} max={pool_pr.max():.3f} (G1 floor 0.6 by construction)")

Hd=10
def run_port(mode,seeds,start=S,end=E,K=8,costs=(0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1))
    fill_ev=np.zeros(len(seeds)); choice_ev=np.zeros(len(seeds)); choice_cand=np.zeros(len(seeds))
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
                        fill_ev[si]+=1
                        if len(cl)>len(free):
                            choice_ev[si]+=1; choice_cand[si]+=len(cl)
                        if mode=="random":
                            pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        elif mode=="r20_desc":
                            pick=sorted(cl,key=lambda i:-pr[t-1,i])[:len(free)]
                        elif mode=="r20_asc":
                            pick=sorted(cl,key=lambda i:pr[t-1,i])[:len(free)]
                        else: raise ValueError(mode)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0); curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,
                fill_ev=fill_ev,choice_ev=choice_ev,choice_cand=choice_cand)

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

MODES=["random","r20_desc","r20_asc"]
full={}
for mode in MODES:
    o=run_port(mode,range(30)); full[mode]=o
    for ci,c in enumerate(["0.25%","0.5%","1%"]):
        print(f"MODE={mode} FULL cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f} "
              f"seed_fin_std={o['fin'][:,ci].std():.6f} seed_fin_min={o['fin'][:,ci].min():.3f} seed_fin_max={o['fin'][:,ci].max():.3f}")
    print(f"MODE={mode} CHOICE fill_events_med={np.median(o['fill_ev']):.0f} choice_events_med={np.median(o['choice_ev']):.0f} "
          f"choice_share_med={np.median(o['choice_ev']/np.maximum(o['fill_ev'],1)):.3f} "
          f"cand_per_choice_med={np.median(o['choice_cand']/np.maximum(o['choice_ev'],1)):.2f}")
anchor=np.median(full["random"]["fin"][:,1])
print(f"ANCHOR random 0.5% median final={anchor:.3f} target=2.535 diff={anchor-2.535:+.3f} "
      f"{'REPRODUCED' if abs(anchor-2.535)<0.0005 else 'MISMATCH'}")
# ranked final vs random seed distribution @0.5%
rf=full["random"]["fin"][:,1]
for mode in ("r20_desc","r20_asc"):
    f=float(full[mode]["fin"][0,1])
    print(f"VS_RANDOM_SEEDS mode={mode} fin05={f:.3f} random_med={np.median(rf):.3f} ratio={f/np.median(rf):.3f} "
          f"pctile_in_random_seeds={100*(rf<f).mean():.1f} seeds_beaten={int((rf<f).sum())}/30")
# weekly t @0.5%: each mode (random = 30-seed mean curve) vs EW; ranked vs random-mean
wa={mode:weekly(full[mode]["curves"][:,:,1]) for mode in MODES}
rand_wk=wa["random"].mean(1)  # weekly() -> (n_weeks, n_seeds)
for mode in MODES:
    series=rand_wk if mode=="random" else wa[mode][:,0]
    tt,pp=stats.ttest_1samp(series-br,0)
    print(f"WEEKLY mode={mode} cost=0.5% vs EW: n_weeks={len(br)} mean_diff_log={np.mean(series-br):.5f} t={tt:.2f} p={pp:.4f}")
for mode in ("r20_desc","r20_asc"):
    tt,pp=stats.ttest_1samp(wa[mode][:,0]-rand_wk,0)
    print(f"WEEKLY mode={mode} cost=0.5% vs random_mean: mean_diff_log={np.mean(wa[mode][:,0]-rand_wk):.5f} t={tt:.2f} p={pp:.4f}")
for mode in MODES:
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        os_=run_port(mode,range(30),start=s0,end=e0)
        print(f"MODE={mode} SEGMENT {seg} standalone: "+" | ".join(f"{c} {summ(os_,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"])))
    for y in range(2021,2027):
        s0=S if y==2021 else days.index(next(x for x in days if x>=f"{y}-01-01"))
        e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
        oy=run_port(mode,range(30),start=s0,end=e0)
        print(f"MODE={mode} YEAR {y} {days[s0]}..{days[e0]} cost=0.5%: {summ(oy,1)} occ={oy['occ'].mean():.2f}")
print(f"TRIALS 3 modes x 3 costs=9 this item; item 293 already tested in-pool ranking (2.265<random 2.535, "
      f"exact ranked factor/calibre of 293 not in this script - 未核实), cumulative trials must count both; "
      f"do not adopt better direction without OOS. Segment/year=pseudo-OOS not rolling OOS. "
      f"Weekly t ignores overlap autocorrelation (10d holds) - overstated. "
      f"Elapsed {time.time()-t0:.0f}s. close slippage未核实; paper only.")
