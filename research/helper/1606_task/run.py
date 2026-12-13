#!/usr/bin/env python3
"""1606 T+1 constraint audit: scheduled-exit limit-down deferral, both legs.
Frozen rules copied from 1596_task/run.py (62 cold D+gate lag1 8-slot hold10
close-buy; W4 strict prior-2-days-no-LU, buy open [0.96,0.97], sell next close,
single 1w lot, seeds0-29). Only exit accounting varies:
 frozen-defer : 62 blocks dnS(R<=-9.5%&close@low)/halt; W4 blocks R<=-9.5%/halt
 expanded-defer: blocks R<=-9.5% OR one-word-down(O=H=L=C,R<0,traded) OR halt
 fake-fill    : NON-EXECUTABLE counterfactual, sell at scheduled-day close
                (limit-down price) even if limit-down/one-word; halt still defers
                (no price exists). Slot frees earlier, later picks may change.
Counts on scheduled day reported for both definitions: A R<=-9.5%, B one-word-down.
Costs roundtrip 0.25/0.5/1% per trade. Trial count: 2 legs x 3 exit modes x 3 costs
x 30 seeds, no parameter search."""
import os, collections
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
ldA=traded&(R<=-0.095)                      # definition A
oneword=traded&(O==H)&(H==L)&(L==C)&(R<0)  # definition B (1590 def)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)&main&(Cf>=3)&(~ISST)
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
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
H60[59:]=np.nanmax(sw(H,60,axis=0),axis=2); L60[59:]=np.nanmin(sw(L,60,axis=0),axis=2)
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
# note 1596 shifted rp60 by using H60b[60:]=H60[60:] (same values, NaN before 60); identical for t>=60
s0=days.index("2021-01-04"); e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
dts=days[s0:e0+1]; COSTS=(0.0025,0.005,0.01)
sig={}
for t in range(3,T):
    c=LU[t-1]&~LU[t-2]&~LU[t-3]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5)
    cand=np.where(c)[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        if len(keep): sig[t]=[int(i) for i in keep]
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1} W4sig_days={sum(1 for t in sig if s0<=t<e0)}")

def blocked(mode,leg,t,i):
    if leg=="w4":  # 1596 exit_day verbatim: halt=no finite close
        if not np.isfinite(C[t,i]): return True
        if mode=="fake": return False
        if mode=="expanded": return bool((valid[t,i] and R[t,i]<=-0.095) or oneword[t,i])
        return bool(valid[t,i] and R[t,i]<=-0.095)
    if not traded[t,i]: return True
    if mode=="fake": return False
    if mode=="expanded": return bool(ldA[t,i] or oneword[t,i])
    return bool(dnS[t,i])  # frozen cold

def cold_run(mode,K=8,Hd=10,nsim=30):
    cands=[None]*T
    for t in range(s0,e0):
        if not above[t]: continue
        idx=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
        if len(idx): cands[t]=idx
    curves=[]; alltr=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,len(COSTS)),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K; eq=np.zeros((e0-s0+1,len(COSTS))); tr=[]
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (not blocked(mode,"cold",t,i) or t==e0):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS))
                    tr.append(dict(seed=k,slot=j,en=ent[j],sched=exd[j],ex=t,i=i,r=float(r),forced=(t==e0 and blocked(mode,"cold",t,i))))
                    hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s0]=v.sum(0)
        curves.append(eq); alltr.append(tr)
    return np.array(curves),alltr

def lot_fraction(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0
def w4_run(mode,nsim=30):
    # 1596 w4_trades two-pass verbatim, exit_day generalised by mode
    alltr=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); tl=[]; free=s0
        for en in sorted(sig):
            if en<s0 or en>=e0 or en<free: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=en+1
            while x<T and blocked(mode,"w4",x,i): x+=1
            if x>=T or not np.isfinite(C[x,i]) or x<=en: continue
            tl.append((en,x,i)); free=x+1
        tr=[]; free2=s0
        for en,x,i in tl:
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            tr.append(dict(seed=k,en=en,sched=en+1,ex=x,i=i,f=f,r=float(C[x,i]/O[en,i]-1))); free2=x+1
        alltr.append(tr)
    curves=np.zeros((nsim,e0-s0+1,len(COSTS)))
    for k,tr in enumerate(alltr):
        for ci,cost in enumerate(COSTS):
            cur=1.0; ti=0
            for t in range(s0,e0+1):
                while ti<len(tr) and tr[ti]["ex"]<t: ti+=1
                if ti<len(tr) and tr[ti]["en"]<=t<=tr[ti]["ex"]:
                    q=tr[ti]
                    if t==q["ex"]: cur*=(1+q["f"]*(q["r"]-cost)); curves[k,t-s0,ci]=cur; ti+=1
                    else: curves[k,t-s0,ci]=cur*((1-q["f"])+q["f"]*Cf[t,q["i"]]/O[q["en"],q["i"]])
                else: curves[k,t-s0,ci]=cur
    return curves,alltr

def st(cur):
    fin=cur[:,-1]; pk=np.maximum.accumulate(cur,1); mdd=(cur/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
def seg(cur,y0,y1):
    idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
    base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); return cur[:,idx[-1]]/base
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups=wk.groupby(wk).indices
def weekly(cur):
    return np.array([[cur[k][idx[-1]]/(cur[k][idx[0]-1] if idx[0]>0 else 1.0)-1 for idx in groups.values()] for k in range(len(cur))])
we=weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(we)}")

results={}
for leg,runner in [("cold62",cold_run),("W4",w4_run)]:
    for mode in ["frozen","expanded","fake"]:
        curves,alltr=runner(mode); results[(leg,mode)]=(curves,alltr)
        flat=[q for tr in alltr for q in tr]
        print(f"[{leg}/{mode}] trades_total30seeds={len(flat)} per_seed_med={np.median([len(t) for t in alltr]):.1f} range={min(len(t) for t in alltr)}-{max(len(t) for t in alltr)}")
        for ci,cost in enumerate(COSTS):
            print(f"[{leg}/{mode}] cost{cost} {st(curves[:,:,ci])}")
    # counts from frozen trades (baseline scheduled days)
    flat=[q for tr in results[(leg,"frozen")][1] for q in tr]
    n=len(flat)
    for lab,arr in [("A_R<=-9.5%",ldA),("B_oneword_down",oneword),("dnS_sealed",dnS)]:
        hits=[q for q in flat if q["sched"]<T and arr[q["sched"],q["i"]]]
        perseed=[sum(1 for q in tr if q["sched"]<T and arr[q["sched"],q["i"]]) for tr in results[(leg,"frozen")][1]]
        print(f"[{leg}/sched-hit {lab}] n={len(hits)}/{n} share={len(hits)/n:.5f} per_seed_med={np.median(perseed):.1f} mean={np.mean(perseed):.2f} range={min(perseed)}-{max(perseed)} seeds_with={sum(1 for x in perseed if x>0)}/30")
    both=sum(1 for q in flat if ldA[q["sched"],q["i"]] and oneword[q["sched"],q["i"]])
    either=sum(1 for q in flat if ldA[q["sched"],q["i"]] or oneword[q["sched"],q["i"]])
    halt=sum(1 for q in flat if not traded[q["sched"],q["i"]])
    bnotA=sum(1 for q in flat if oneword[q["sched"],q["i"]] and not ldA[q["sched"],q["i"]])
    print(f"[{leg}/sched-hit overlap] A&B={both} AorB={either} share={either/n:.5f} B_not_A={bnotA} halt_or_notraded_sched={halt} share={halt/n:.5f}")
    # actual exit day hits (frozen) - cf 1590
    for lab,arr in [("A_R<=-9.5%",ldA),("B_oneword_down",oneword)]:
        hits=sum(1 for q in flat if arr[q["ex"],q["i"]])
        print(f"[{leg}/actual-exit-hit frozen {lab}] n={hits}/{n} share={hits/n:.5f}")
    # defer distribution frozen & expanded
    for mode in ["frozen","expanded"]:
        fl=[q for tr in results[(leg,mode)][1] for q in tr]
        dd=np.array([q["ex"]-q["sched"] for q in fl]); dist=collections.Counter(dd.tolist())
        print(f"[{leg}/defer {mode}] deferred_n={int((dd>0).sum())}/{len(fl)} share={(dd>0).mean():.5f} "
              f"dist_days={dict(sorted(dist.items()))} max={dd.max()} mean_all={dd.mean():.4f} mean_deferred={dd[dd>0].mean() if (dd>0).any() else 0:.4f}")
    # paired terminal diffs defer - fake (fake NON-EXECUTABLE)
    for mode in ["frozen","expanded"]:
        for ci,cost in enumerate(COSTS):
            diff=results[(leg,mode)][0][:,-1,ci]-results[(leg,"fake")][0][:,-1,ci]
            ratio=results[(leg,mode)][0][:,-1,ci]/results[(leg,"fake")][0][:,-1,ci]
            print(f"[{leg}/paired {mode}-fake NONEXEC] cost{cost} diff_med={np.median(diff):.4f} mean={diff.mean():.4f} "
                  f"p10={np.percentile(diff,10):.4f} p90={np.percentile(diff,90):.4f} range={diff.min():.4f}..{diff.max():.4f} "
                  f"pos={int((diff>0).sum())}/30 neg={int((diff<0).sum())}/30 zero={int((diff==0).sum())}/30 ratio_med={np.median(ratio):.4f}")
    # distinct events (dedup across seeds) among frozen deferred / sched hits
    for lab,pred in [("schedA",lambda q: ldA[q["sched"],q["i"]]),("schedB",lambda q: oneword[q["sched"],q["i"]]),
                     ("deferred_frozen",lambda q: q["ex"]>q["sched"]),("sched_halt",lambda q: not traded[q["sched"],q["i"]])]:
        ev={(q["i"],q["sched"]) for q in flat if pred(q)}
        print(f"[{leg}/distinct {lab}] distinct_stock_sched={len(ev)} seed_trades={sum(1 for q in flat if pred(q))}")
    # FIXED isolation: frozen trade list, deferred trades revalued at sched-day close
    # (fake price; halt sched day uses forward-filled Cf/P = last close, labelled), idle until next frozen entry
    for ci,cost in enumerate(COSTS):
        terms_f=[]; terms_x=[]
        for tr in results[(leg,"frozen")][1]:
            if leg=="cold62":
                capf=np.full(8,1/8); capx=np.full(8,1/8)
                for q in tr:
                    capf[q["slot"]]*=(1+q["r"]-cost)
                    rx=P[q["sched"],q["i"]]/P[q["en"],q["i"]]-1
                    capx[q["slot"]]*=(1+rx-cost)
                terms_f.append(capf.sum()); terms_x.append(capx.sum())
            else:
                tf=tx=1.0
                for q in tr:
                    tf*=(1+q["f"]*(q["r"]-cost))
                    rx=Cf[q["sched"],q["i"]]/O[q["en"],q["i"]]-1
                    tx*=(1+q["f"]*(rx-cost))
                terms_f.append(tf); terms_x.append(tx)
        diff=np.array(terms_f)-np.array(terms_x)
        print(f"[{leg}/FIXED frozen-fake NONEXEC] cost{cost} fake_term_med={np.median(terms_x):.4f} diff_med={np.median(diff):.4f} mean={diff.mean():.4f} "
              f"p10={np.percentile(diff,10):.4f} p90={np.percentile(diff,90):.4f} range={diff.min():.4f}..{diff.max():.4f} pos={int((diff>0).sum())}/30 neg={int((diff<0).sum())}/30 zero={int((diff==0).sum())}/30")
    # segments/years/weekly for frozen vs fake at 0.5%
    for mode in ["frozen","fake"]:
        cur=results[(leg,mode)][0][:,:,1]
        print(f"[{leg}/{mode} 0.5%] seg2021-23 med={np.median(seg(cur,2021,2023)):.4f} seg2024-26 med={np.median(seg(cur,2024,2026)):.4f} "
              +" ".join(f"y{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021,2027)))
        w=weekly(cur); ts=[stats.ttest_rel(w[k],we).statistic for k in range(30)]
        print(f"[{leg}/{mode} 0.5%] weekly_t_vsEQW med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
    wf=weekly(results[(leg,"frozen")][0][:,:,1]); wkf=weekly(results[(leg,"fake")][0][:,:,1])
    ts=[stats.ttest_rel(wf[k],wkf[k]).statistic if np.std(wf[k]-wkf[k])>0 else np.nan for k in range(30)]
    print(f"[{leg} 0.5%] weekly paired t frozen-vs-fake(NONEXEC) med={np.nanmedian(ts):.3f} p10={np.nanpercentile(ts,10):.3f} p90={np.nanpercentile(ts,90):.3f} nan_seeds={int(np.isnan(ts).sum())}")
    prod=np.ones(30)
    for y in range(2023,2027): prod*=seg(results[(leg,"frozen")][0][:,:,1],y,y)
    print(f"[{leg}/frozen 0.5%] rolling_pseudoOOS_2023-26_yearlyfixed med={np.median(prod):.4f} p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f} (fixed params, not true OOS)")
    # examples of deferred trades (first 10 frozen)
    ex=[q for q in flat if q["ex"]>q["sched"]][:10]
    for q in ex:
        print(f"[{leg}/defer-example] seed={q['seed']} {syms[q['i']]} en={days[q['en']]} sched={days[q['sched']]} ex={days[q['ex']]} "
              f"defer={q['ex']-q['sched']}d schedR={R[q['sched'],q['i']]:.4f} oneword={bool(oneword[q['sched'],q['i']])} traded={bool(traded[q['sched'],q['i']])} r={q['r']:.4f}")
print("TRIALS 2legs x 3exit_modes x 3costs x 30seeds; no parameter search; fake-fill is non-executable counterfactual only")
print("DONE")
