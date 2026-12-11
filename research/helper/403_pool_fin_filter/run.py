#!/usr/bin/env python3
"""Item 403: incremental value of latest-financials non-loss filter on cold pool, by year.
62 cold pool (373 engine): signal s G1 r20 pct>0.6 & G2 amt20 pct<=0.2 & G3 off60 pct<=0.2
within eligible (main board incl delisted, PIT isST excl, listed>=120d, Cf>=3, no |R|>25% 60d).
HEADLINE = T+1 executable clean calibre: gate above[s] (EW level>20d MA known at signal close),
entry t=s+1 close, fill only traded[t]&not sealed limit-up, hold 10d close sell (sealed LD/susp defer),
8 slots, seeds 0..29 paired, costs 0.25/0.5/1% round trip, 2021-01-04..2026-11-30.
LEGACY comparison: gate above[t]+elig[t] with t close buy (348 same-day misalignment, anchor 2.535) --
labelled legacy, NOT attainable.
Fin data: ~/workspace/18w-work/data/fin_bs.parquet (BaoStock profit table; pubDate=announcement date).
PIT alignment: latest record with pubDate<=signal day s (same-pubDate: latest statDate); strict variant
pubDate<s. netProfit = YTD cumulative (23 prereg verified); epsTTM separate. No deducted-profit field --
koufei calibre UNVERIFIED/not proxied. Missing fin record: kept in main filter (missing!=loss),
dropped in hasfin variant; coverage printed. Announcement intraday timing / restatements UNVERIFIED.
Arms: clean base/finNP>=0/finEPS>=0/both/lossNP-only/strictNP/hasfinNP/roe>=0, legacy base/finNP/finEPS,
clean random-elig control (+finNP random). Trials counted in output; no parameter search. Paper only."""
import os
EXTRA_FILES=[os.path.expanduser("~/workspace/18w-work/data/fin_bs.parquet")]

import hashlib, os, datetime as dt, time, sys
try:
    import pyarrow  # noqa
except Exception:
    v=os.path.expanduser("~/workspace/expert-lane-B/venv/bin/python")
    if os.path.exists(v) and not os.environ.get("_REEXEC403"):
        os.environ["_REEXEC403"]="1"; os.execv(v,[v]+sys.argv)
import numpy as np, pandas as pd
import math
class _Stats:
    @staticmethod
    def _betacf(a,b,x):
        MAXIT,eps,fpmin=200,3e-14,1e-300; qab,qap,qam=a+b,a+1,a-1; c=1.0; d=1-qab*x/qap
        if abs(d)<fpmin: d=fpmin
        d=1/d; h=d
        for m in range(1,MAXIT+1):
            m2=2*m
            aa=m*(b-m)*x/((qam+m2)*(a+m2)); d=1+aa*d
            if abs(d)<fpmin: d=fpmin
            c=1+aa/c
            if abs(c)<fpmin: c=fpmin
            d=1/d; h*=d*c
            aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2)); d=1+aa*d
            if abs(d)<fpmin: d=fpmin
            c=1+aa/c
            if abs(c)<fpmin: c=fpmin
            d=1/d; de=d*c; h*=de
            if abs(de-1)<eps: break
        return h
    @classmethod
    def ttest_1samp(cls,x,popmean=0):
        x=np.asarray(x,float); x=x[np.isfinite(x)]; n=len(x)
        if n<2: return float("nan"),float("nan")
        mu=x.mean()-popmean; sd=x.std(ddof=1)
        if sd==0: return float("nan"),float("nan")
        t=mu/(sd/math.sqrt(n)); df=n-1; xb=df/(df+t*t); a,b=df/2,0.5
        bt=math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(xb)+b*math.log(1-xb))
        p=bt*cls._betacf(a,b,xb)/a if xb<(a+1)/(a+b+2) else 1-bt*cls._betacf(b,a,1-xb)/b
        return float(t),float(min(max(p,0.0),1.0))
stats=_Stats()
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
FILES=[f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"]+EXTRA_FILES
for f in FILES: print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
d=np.load(FILES[0],allow_pickle=True); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(FILES[1],allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); CB=bs["close_bs"].astype(float)
print(f"DATA T={T} N={N} days {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr20,pamt,poff=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr20>0.6)&(pamt<=0.2)&(poff<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04")); E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) legacy_gate_open={int(above[S:E].sum())}/{(E-S)} clean_gate_open={int(above[S-1:E-1].sum())}/{(E-S)}")
print(f"FUNNEL main={int(main.sum())}/{N} elig_stockdays_window={int(elig[S:E].sum())} cold_mask_stockdays_window={int(mask[S:E].sum())} isST_stockdays_main_window={int((ISST[S:E]&main).sum())}")

def run(cand_sig, mode="clean", K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    # cand_sig: bool[T,N] known at signal day s=t-1. clean: gate above[s], fill traded[t]&~luS[t] only.
    # legacy: gate above[t] + elig[t] (348 same-day misalignment, comparison only).
    cold=[None]*T
    for t in range(start,end):
        idx=np.where(cand_sig[t-1]&traded[t]&~luS[t]&((elig[t]) if mode=="legacy" else True))[0]
        if len(idx): cold[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; occ=np.zeros((nsim,end-start+1))
    gate=np.zeros(T,bool)
    if mode=="legacy": gate[:]=above
    else: gate[1:]=above[:-1]
    for k in range(nsim):
        rngc=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(costs)); hold[j]=-1; tl+=1
            if t<end and gate[t] and cold[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[int(i) for i in cold[t] if i not in held]
                    if cl:
                        pick=list(rngc.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            vv=cap.copy()
            for j in range(K):
                if hold[j]>=0: vv[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=vv.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=tl; curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)
def summ(o,ci):
    f=o["fin"][:,ci]; return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
        f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
def cand_count(cand_sig,mode,start=S,end=E):
    gate=np.zeros(T,bool)
    if mode=="legacy": gate[:]=above
    else: gate[1:]=above[:-1]
    n=0; nd=0
    for t in range(start,end):
        if not gate[t]: continue
        c=int((cand_sig[t-1]&traded[t]&~luS[t]&((elig[t]) if mode=="legacy" else True)).sum()); n+=c; nd+= c>0
    return n,nd
def do_arms(arms):
    res={}
    for tag,cand,mode in arms:
        o=run(cand,mode); res[tag]=o; n,nd=cand_count(cand,mode)
        for ci,c in enumerate(["0.25%","0.5%","1%"]):
            print(f"FULL {tag} mode={mode} cand_gateopen={n} cand_days={nd} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
    return res
def yearly(res,tags):
    dd=np.array(days[S:E+1])
    for tag in tags:
        cur=res[tag]['curves'][:,:,1]; yr={}
        for y in range(2021,2027):
            idx=np.where([x[:4]==str(y) for x in dd])[0]; i0=max(idx[0]-1,0)
            rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
            yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
        print(f"YEARLY {tag} 0.5% med/p10: {yr}")
def segments(arm_map,tags):
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        for tag in tags:
            cand,mode=arm_map[tag]; o=run(cand,mode,start=s0,end=e0)
            print(f"SEGMENT {seg} {tag} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+f" occ_mean={o['occ'].mean():.2f}",flush=True)
    for a,b in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        for tag in tags:
            cand,mode=arm_map[tag]; o=run(cand,mode,start=s0,end=e0)
            print(f"ROLL2Y {days[s0]}..{days[e0]} {tag} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}",flush=True)
    # yearly standalone for first tags (incremental by year)
    for y in range(2021,2027):
        a=f"{y}-01-01"; b=f"{y}-12-31" if y<2026 else "2026-11-30"
        s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
        for tag in tags:
            cand,mode=arm_map[tag]; o=run(cand,mode,start=s0,end=e0)
            print(f"YEAR_STANDALONE {y} {tag} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}",flush=True)
def weekly_stats(res,tags,base_tag,rand_tag):
    dd=np.array(days[S:E+1])
    def weekly(o):
        cur=o['curves'][:,:,1]; out={}
        lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1)
        for i,x in enumerate(dd[1:]):
            key=dt.date.fromisoformat(x).isocalendar()[:2]; out[key]=out.get(key,0)+lr[:,i]
        return np.array([out[k] for k in sorted(out)])
    wk={}
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
    br=np.array([wk[k] for k in sorted(wk)]); wb=weekly(res[base_tag]); wr=weekly(res[rand_tag])
    for tag in tags:
        w=weekly(res[tag]); t1,p1=stats.ttest_1samp(w.mean(1)-br,0)
        line=f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
        if tag!=base_tag:
            t2,p2=stats.ttest_1samp(w.mean(1)-wb.mean(1),0); line+=f" | vs {base_tag}: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
        if tag!=rand_tag:
            t3,p3=stats.ttest_1samp(w.mean(1)-wr.mean(1),0); line+=f" | vs {rand_tag}: mean_diff={np.mean(w.mean(1)-wr.mean(1)):.5f} t={t3:.2f} p={p3:.4f}"
        print(line)
    lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
    print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
def event_layer(groups):
    # groups: list (label, cand_sig) clean gate; entry t=s+1 close, exit t+10 deferred
    evs={lab:[] for lab,_ in groups}
    for t in range(S,E):
        if not above[t-1]: continue
        for lab,cand in groups:
            for i in np.where(cand[t-1]&traded[t]&~luS[t])[0]:
                ex=t+10
                while ex<E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
                evs[lab].append((t,int(i),P[ex,i]/P[t,i]-1-0.005,ex))
    for lab,_ in groups:
        ev=pd.DataFrame(evs[lab],columns=["t","i","net","ex"])
        if len(ev)==0: print(f"EVENT {lab} n=0"); continue
        ev["year"]=[int(days[t][:4]) for t in ev["t"]]; g=ev["net"]
        ts,pv=stats.ttest_1samp(g,0)
        print(f"EVENT {lab} n={len(g)} mean_net={g.mean():.4f} med={g.median():.4f} win={(g>0).mean():.3f} p10={g.quantile(.1):.4f} p90={g.quantile(.9):.4f} t_vs0={ts:.2f} p={pv:.4f} "
              f"seg21_23_mean={ev[ev.year<=2023]['net'].mean():.4f} n21_23={int((ev.year<=2023).sum())} seg24_26_mean={ev[ev.year>=2024]['net'].mean():.4f} n24_26={int((ev.year>=2024).sum())}")
        print(f"EVENT_YEAR {lab} mean_net by year: "+str({int(y):(round(float(x['net'].mean()),4),len(x)) for y,x in ev.groupby('year')}))
        for lab2,sub in (("BESTD",ev.sort_values('net',ascending=False).drop_duplicates('i').head(10)),
                         ("WORSTD",ev.sort_values('net').drop_duplicates('i').head(10))):
            for _,r in sub.iterrows():
                t,i=int(r.t),int(r.i)
                print(f"{lab2} {lab} entry={days[t]} sym={syms[i]} signal_close_cf={Cf[t-1,i]:.2f} real_close_bs_sig={CB[t-1,i]:.2f} exit={days[int(r.ex)]} net05={r.net:.4f} pr20={pr20[t-1,i]:.3f} pamt20={pamt[t-1,i]:.3f} poff60={poff[t-1,i]:.3f}")

# ---- fin PIT grids ----
fin=pd.read_parquet(EXTRA_FILES[0])
print(f"FIN shape={fin.shape} cols={list(fin.columns)} pub {fin.pubDate.min()}..{fin.pubDate.max()} stat {fin.statDate.min()}..{fin.statDate.max()}")
for c in ["netProfit","epsTTM","roeAvg"]:
    s=pd.to_numeric(fin[c],errors="coerce"); print(f"FINCOL {c} nan={int(s.isna().sum())} neg={int((s<0).sum())} med={s.median():.4g}")
fin["code2"]=fin.code.str.replace(".","",regex=False); cidx={s:i for i,s in enumerate(syms)}
fin=fin[fin.code2.isin(cidx)].copy()
print(f"FIN codes_in_panel={fin.code2.nunique()} panel_no_fin={N-fin.code2.nunique()}")
def fin_grid(field,strict=False):
    g=fin.sort_values(["pubDate","statDate"]).groupby(["code2","pubDate"],as_index=False).tail(1)
    val=np.full((T,N),np.nan); known=np.zeros((T,N),bool)
    for code,gg in g.groupby("code2"):
        j=cidx[code]; pos=np.searchsorted(days,gg.pubDate.astype(str).str[:10].values,side="right" if strict else "left")
        ev=np.full(T,np.nan)
        for p,v in zip(pos,pd.to_numeric(gg[field],errors="coerce").values.astype(float)):
            if p<T and np.isfinite(v): ev[p]=v
        idx=np.where(np.isfinite(ev),np.arange(T),0); np.maximum.accumulate(idx,out=idx)
        val[:,j]=ev[idx]; known[:,j]=np.isfinite(ev[idx])
    return val,known
NP,KN=fin_grid("netProfit"); EPS,KE=fin_grid("epsTTM"); ROE,KR=fin_grid("roeAvg"); NP_strict,_=fin_grid("netProfit",strict=True)
# candidate funnel on clean gate-open entry days
for lab,cond in [("base",np.ones((T,N),bool)),("finNP_keep",~(KN&(NP<0))),("finNP_loss_removed",KN&(NP<0)),
                 ("finEPS_keep",~(KE&(EPS<0))),("unknownNP",~KN),("unknownEPS",~KE)]:
    n,nd=cand_count(mask&cond,"clean"); print(f"FUNNEL403 {lab} cand_gateopen_clean={n} cand_days={nd}")
arms=[("clean_base",mask,"clean"),
 ("clean_finNP",mask&~(KN&(NP<0)),"clean"),
 ("clean_finEPS",mask&~(KE&(EPS<0)),"clean"),
 ("clean_finBOTH",mask&~(KN&(NP<0))&~(KE&(EPS<0)),"clean"),
 ("clean_lossNP_only",mask&(KN&(NP<0)),"clean"),
 ("clean_strictNP",mask&~(KN&(NP_strict<0)),"clean"),
 ("clean_hasfinNP",mask&KN&~(NP<0),"clean"),
 ("clean_roe",mask&~(KR&(ROE<0)),"clean"),
 ("legacy_base",mask,"legacy"),
 ("legacy_finNP",mask&~(KN&(NP<0)),"legacy"),
 ("legacy_finEPS",mask&~(KE&(EPS<0)),"legacy"),
 ("clean_RAND_ELIG",elig,"clean"),
 ("clean_RAND_finNP",elig&~(KN&(NP<0)),"clean")]
res=do_arms(arms); arm_map={t:(c,mo) for t,c,mo in arms}
yearly(res,[a[0] for a in arms])
segments(arm_map,["clean_base","clean_finNP","clean_finEPS","clean_lossNP_only"])
weekly_stats(res,[a[0] for a in arms],"clean_base","clean_RAND_ELIG")
event_layer([("clean_base",mask),("clean_finNP_keep",mask&~(KN&(NP<0))),("clean_lossNP_removed",mask&(KN&(NP<0))),
             ("clean_finEPS_keep",mask&~(KE&(EPS<0))),("clean_lossEPS_removed",mask&(KE&(EPS<0)))])
print(f"TRIALS {len(arms)} portfolio arms x3 costs={len(arms)*3} cells + segments/rolling/year-standalone 4 arms + event 5 groups, no search. Elapsed {time.time()-t0:.0f}s. "
      "NOTE headline clean T+1 (gate at signal close, next-day close entry); legacy含348同日错位不可执行; fin PIT pubDate<=s, intraday/restatement未核实, no koufei field; "
      "missing fin kept in main; weekly/event t overlap optimistic; close slippage未核实; paper only.")
