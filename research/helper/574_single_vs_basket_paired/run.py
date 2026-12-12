"""574 single vs basket paired: K1 vs K8 same seed labels 0..199, descriptive only, no recommendation.
Engine reused verbatim from 567/563/558: BASE cold, gate above, s=t-1 signal t close buy (skip sealed LU/suspended), hold 10d close sell (sealed LD/susp defer, window-end force), roundtrip additive cost net=gross-C.
Primary pairing = same seed label only (rng consumption differs K1 vs K8, paths diverge). Sensitivity = nested K8 slot0 gross sequence scaled to full capital (exact same first-slot path, but slot0 is 1/8 component of K8 and candidate exclusion by other slots applies). Paper only."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
def manifest(f):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
panel_f,bs_f=f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"
for f in (panel_f,bs_f): manifest(f)
d=np.load(panel_f,allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(bs_f,allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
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
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
BASE=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S=di["2021-01-04"]; E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_signal_days={int(above[S-1:E-1].sum())}")
sig=slice(S-1,E-1)
print(f"FUNNEL elig_signal_stockdays={int(elig[sig].sum())} BASE_mask={int(BASE[sig].sum())} per_day={BASE[sig].sum()/(E-S-1):.3f} zero_days={int((BASE[sig].sum(1)==0).sum())}/{E-S-1}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (unverified)")

def make_cand(mask):
    cand=[None]*T; skip=0; denom=0
    for t in range(max(S,1),E):
        if above[t-1]:
            bb=mask[t-1]&traded[t]; denom+=int(bb.sum())
            idx=np.where(bb&~luS[t])[0]; skip+=int(bb.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
cand,denom,skip=make_cand(BASE)
tot=sum(len(c) for c in cand if c is not None)
cand_days=sum(1 for c in cand[S:E] if c is not None)
print(f"CELL BASE clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/denom:.4f} cand_days={cand_days} cand_per_candday={tot/cand_days:.3f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}",flush=True)


COSTS=[0.0,0.0025,0.005,0.0075,0.01,0.015,0.02]
CLAB=["0%","0.25%","0.5%","0.75%","1%","1.5%","2%"]
def run_port(cand_,seeds,start=S,end=E,K=8,Hd=10,costs=COSTS):
    costs=np.array(costs); nc=len(costs); seeds=list(seeds)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    occ=np.zeros((len(seeds),end-start+1)); alltrades=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    trades.append((j,ent[j],t,int(i),float(gross)))
                    cap[j]*=(gross-costs); tl+=1; hold[j]=-1
            if t<end and t>=1 and above[t-1] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,occ=occ,trades=alltrades,K=K)

def stats(f):
    return dict(med=float(np.median(f)),p10=float(np.percentile(f,10)),p90=float(np.percentile(f,90)),
                pge2=float((f>=2).mean()),pge1=float((f>=1).mean()),plt1=float((f<1).mean()))



# ===== 574 paired =====
from scipy import stats as st
COST_IDX=[(0.0025,1,"0.25%"),(0.005,2,"0.5%"),(0.01,4,"1%")]
def q(f): return np.percentile(f,[10,50,90])
def paired(a,b,lab):
    # a=K1(or nested), b=K8, same seed index
    d=a-b; r=a/b; lr=np.log(r)
    win=int((a>b).sum()); lose=int((a<b).sum()); tie=int((a==b).sum())
    sign=st.binomtest(win,win+lose,0.5) if win+lose else None
    try: wil=st.wilcoxon(d)
    except Exception as e: wil=None
    quad=(int(((a>=2)&(b>=2)).sum()),int(((a>=2)&(b<2)).sum()),int(((a<2)&(b>=2)).sum()),int(((a<2)&(b<2)).sum()))
    print(f"PAIRED {lab} n={len(a)} K1 med={np.median(a):.4f} p10={q(a)[0]:.4f} p90={q(a)[2]:.4f} P_ge2={(a>=2).mean():.4f} P_lt1={(a<1).mean():.4f} | K8 med={np.median(b):.4f} p10={q(b)[0]:.4f} p90={q(b)[2]:.4f} P_ge2={(b>=2).mean():.4f} P_lt1={(b<1).mean():.4f}")
    print(f"DIFF {lab} diff=K1-K8 med={np.median(d):.4f} p10={q(d)[0]:.4f} p90={q(d)[2]:.4f} mean={d.mean():.4f} sd={d.std(ddof=1):.4f} min={d.min():.4f} max={d.max():.4f} | ratio med={np.median(r):.4f} p10={q(r)[0]:.4f} p90={q(r)[2]:.4f} mean={r.mean():.4f} | logratio med={np.median(lr):.4f} p10={q(lr)[0]:.4f} p90={q(lr)[2]:.4f}")
    print(f"WIN {lab} P_K1_gt_K8={win/len(a):.4f} ({win}/{len(a)}) lose={lose} tie={tie} sign_test_p_two_sided={sign.pvalue:.4g} wilcoxon_W={wil.statistic:.1f} wilcoxon_p_two_sided={wil.pvalue:.4g} spearman_log={st.spearmanr(np.log(a),np.log(b)).statistic:.4f} pearson_log={np.corrcoef(np.log(a),np.log(b))[0,1]:.4f}")
    print(f"QUAD {lab} both_ge2={quad[0]} ({quad[0]/len(a):.4f}) K1ge2_K8lt2={quad[1]} ({quad[1]/len(a):.4f}) K1lt2_K8ge2={quad[2]} ({quad[2]/len(a):.4f}) both_lt2={quad[3]} ({quad[3]/len(a):.4f}) | P_K1ge2_given_K8lt2={(quad[1]/(quad[1]+quad[3]) if quad[1]+quad[3] else float('nan')):.4f} P_K8ge2_given_K1lt2={(quad[2]/(quad[2]+quad[3]) if quad[2]+quad[3] else float('nan')):.4f} mcnemar_exact_p={st.binomtest(min(quad[1],quad[2]),quad[1]+quad[2],0.5).pvalue if quad[1]+quad[2] else float('nan'):.4g}")
    # downside quadrants <1
    print(f"QUAD1 {lab} both_lt1={int(((a<1)&(b<1)).sum())} K1lt1_K8ge1={int(((a<1)&(b>=1)).sum())} K1ge1_K8lt1={int(((a>=1)&(b<1)).sum())} both_ge1={int(((a>=1)&(b>=1)).sum())}")
    return d,r

k1=run_port(cand,range(200),K=1)
k8=run_port(cand,range(200),K=8)
print(f"NTR K1 med={np.median(k1['ntr']):.0f} min={k1['ntr'].min():.0f} max={k1['ntr'].max():.0f} occ={k1['occ'].mean():.4f} | K8 med={np.median(k8['ntr']):.0f} min={k8['ntr'].min():.0f} max={k8['ntr'].max():.0f} occ={k8['occ'].mean():.4f}")
print(f"REPRO K1 0.5% med={np.median(k1['fin'][:,2]):.4f} P_ge2={(k1['fin'][:,2]>=2).mean():.4f} p10={np.percentile(k1['fin'][:,2],10):.4f} mdd_med={np.median(k1['mdd'][:,2]):.4f} (target 2.2118/0.5800/1.1780/-0.3890)")
print(f"REPRO K8 0.5% med={np.median(k8['fin'][:,2]):.4f} P_ge2={(k8['fin'][:,2]>=2).mean():.4f} p10={np.percentile(k8['fin'][:,2],10):.4f} p90={np.percentile(k8['fin'][:,2],90):.4f} mdd_med={np.median(k8['mdd'][:,2]):.4f} (563 hist 1.8782/0.3300/mdd -0.2444)")
for c,ci,cl in COST_IDX:
    print(f"MDD cost{cl} K1_med={np.median(k1['mdd'][:,ci]):.4f} K8_med={np.median(k8['mdd'][:,ci]):.4f} paired_mdd_diff_K1minusK8_med={np.median(k1['mdd'][:,ci]-k8['mdd'][:,ci]):.4f} P_K1_mdd_worse={(k1['mdd'][:,ci]<k8['mdd'][:,ci]).mean():.4f}")
    paired(k1['fin'][:,ci],k8['fin'][:,ci],f"primary_sameseed_cost{cl}")

# overlap of actual trades (entry day, symbol) same seed: proves paths diverge
ov_slot0=[];ov_any=[];same_first=0
for si in range(200):
    a={(e,i) for _,e,_,i,_ in k1['trades'][si]}
    s0={(e,i) for j,e,_,i,_ in k8['trades'][si] if j==0}
    any8={(e,i) for _,e,_,i,_ in k8['trades'][si]}
    ov_slot0.append(len(a&s0)/len(a)); ov_any.append(len(a&any8)/len(a))
    if k1['trades'][si] and k8['trades'][si]:
        # first K8 trade recorded is slot order on first exit day, not entry; compare earliest entry picks
        e1=min(e for _,e,_,_,_ in k1['trades'][si]); i1=[i for _,e,_,i,_ in k1['trades'][si] if e==e1][0]
        e8=min(e for _,e,_,_,_ in k8['trades'][si]); picks8={i for _,e,_,i,_ in k8['trades'][si] if e==e8}
        same_first+= int(e1==e8 and i1 in picks8)
print(f"OVERLAP K1_trades_also_in_K8slot0_frac med={np.median(ov_slot0):.4f} mean={np.mean(ov_slot0):.4f} | also_in_any_K8slot med={np.median(ov_any):.4f} mean={np.mean(ov_any):.4f} | first_pick_in_K8_first_batch={same_first}/200={same_first/200:.4f}")

# Nested sensitivity: K8 slot0 scaled to full capital
for c,ci,cl in COST_IDX:
    nested=np.array([np.prod([g-c for j,_,_,_,g in trs if j==0]) for trs in k8['trades']])
    ntr0=[sum(1 for j,*_ in trs if j==0) for trs in k8['trades']]
    print(f"NESTED slot0 ntr med={np.median(ntr0):.0f} min={min(ntr0)} max={max(ntr0)} cost{cl} nested_med={np.median(nested):.4f} (standalone K1 med={np.median(k1['fin'][:,ci]):.4f})")
    paired(nested,k8['fin'][:,ci],f"nested_slot0_vs_K8_cost{cl}")


# slot-assignment diagnostic (nested anomaly check)
for j in range(8):
    nest=np.array([np.prod([g-0.005 for jj,_,_,_,g in trs if jj==j]) for trs in k8['trades']])
    ntrj=[sum(1 for jj,*_ in trs if jj==j) for trs in k8['trades']]
    symj=[np.median([i for jj,_,_,i,_ in trs if jj==j]) for trs in k8['trades']]
    print(f"SLOTDIAG slot{j} cost0.5% nested_med={np.median(nest):.4f} p10={np.percentile(nest,10):.4f} p90={np.percentile(nest,90):.4f} P_ge2={(nest>=2).mean():.4f} ntr_med={np.median(ntrj):.0f} median_sym_index_med={np.median(symj):.0f}")

# Segments, capital reset, same seed labels
for lab,a,b in (("2021-2023",S,max(i for i,x in enumerate(days) if x<="2023-12-31")),
                ("2024-2026",min(i for i,x in enumerate(days) if x>="2024-01-01"),E)):
    o1=run_port(cand,range(200),start=a,end=b,K=1); o8=run_port(cand,range(200),start=a,end=b,K=8)
    print(f"SEGMENT {lab} {days[a]}..{days[b]} ntr K1med={np.median(o1['ntr']):.0f} K8med={np.median(o8['ntr']):.0f}")
    for c,ci,cl in COST_IDX:
        paired(o1['fin'][:,ci],o8['fin'][:,ci],f"segment_{lab}_cost{cl}")

print("YEARLY unverified (not computed this item)")
print("TRIALS 1 descriptive pairing: K1 vs K8 x seeds0-199 x costs 0.25/0.5/1% + nested slot0 sensitivity + 2 segments; no parameter scan/selection; rule family ~15000 sets unverified")
print("NOTE primary pairing is seed-label only: rng.choice consumes differently for K=1 vs K=8 (1 vs up to 8 picks/day, different free-slot timing and held-exclusion), so same seed != same stocks/path (see OVERLAP); sign/Wilcoxon/McNemar treat 200 seed pairs as units sharing one price history, p-values describe draw-luck only, not strategy/history uncertainty (unverified, larger); nested slot0 shares exact path but is a 1/8 component of K8 (mechanical dependence) and faces other-slot exclusion, so it is sensitivity not standalone K1; Cf dividend/delist proxy/real slippage-impact unverified. Paper only, no orders, no recommendation of single-stock.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
