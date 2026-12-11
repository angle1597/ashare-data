#!/usr/bin/env python3
"""400: cold-pool (62) paper-tracking log, EXECUTABLE calibre + rerunnable script.
Legacy 62 (373) WARNING: gate/elig used entry-day t close while buying t close
(same-day misalignment, NOT executable; legacy 2.535 inflated, clean 1.722-1.965
in 348). This script therefore uses executable timing only:
  signal day s close: elig[s] (main, traded, listed>=120d, close>=3, PIT non-ST,
    no |R|>25% prior 60d) & cold mask pr20>0.6 & pamt20<=0.2 & poff60<=0.2
    (percentiles within elig[s]) & gate above[s] (main EQW level > 20d MA at s).
  entry day e=s+1 OPEN: feasible iff traded/open finite, open>=3 (prev close>=3
    already), not sealed-LU-at-open proxy (open>=prevclose*1.095), PIT non-ST[s].
    (ST status on e itself / auction queue / partial fill: 未核实.)
  exit e+10 close, deferred while no trade or sealed limit-down.
Daily update = rerun this script when new data lands: full log regenerated
deterministically (idempotent); rows whose entry/exit day is beyond the data
cutoff stay status=pending_entry/pending_exit with 未核实 fields, and are
backfilled automatically on the next run (demonstrated below by an --asof
truncation self-test). Future trading calendar 未核实: entry_date for pending
rows is written as next_trading_day_未核实, never guessed.
Outputs next to script: paper_log.csv (all candidate rows), paper_log.json
(summary + latest signal-day candidates). Portfolio check: 8 slots equal
weight, random pick among feasible candidates, seeds 0..29, costs
0.25/0.5/1%, entry window 2021-01-04..2026-11-30. No lot constraint (未核实).
Trials: 1 executable arm x 3 costs + control, no search. Paper only."""
import os, sys, hashlib, json, csv, time, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work"); HERE=os.path.dirname(os.path.abspath(__file__))
FILES=[f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/turn_aligned_v2.npz"]
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d=np.load(FILES[0],allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} data_cutoff={days[-1]} (turn file hashed only; cap proxy not used in executable log)")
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
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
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
pr20,pamt,poff=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr20>0.6)&(pamt<=0.2)&(poff<=0.2)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[S]}..{days[E]} signal_days_gate_open={int(above[S-1:E].sum())}/{E-S+1} "
      f"FUNNEL main={int(main.sum())}/{N} elig_stockdays={int(elig[S:E].sum())} cold_mask_stockdays={int(mask[S:E].sum())} "
      f"isST_stockdays_main={int((ISST[S:E]&main).sum())}")

def build_rows(cutoff_idx):
    """Candidate rows with signal day s<=cutoff_idx; entry e=s+1 may be pending."""
    rows=[]
    for s in range(S-1,cutoff_idx+1):
        if not above[s]: continue
        for i in np.where(mask[s])[0]:
            e=s+1; row=dict(signal_date=days[s],sym=syms[i],
                pr20=round(float(pr20[s,i]),4),pamt20=round(float(pamt[s,i]),4),poff60=round(float(poff[s,i]),4),
                signal_close=round(float(Cf[s,i]),4),gate_above_ma20=True)
            if e>cutoff_idx:
                row.update(entry_date="next_trading_day_未核实",entry_open="未核实",gap_pct="未核实",
                           feasible="未核实",reason="pending_next_day_data",exit_date_planned="未核实",
                           exit_date_actual="未核实",exit_close="未核实",gross_ret="未核实",net05_ret="未核实",
                           status="pending_entry")
            else:
                op=O[e,i]; reasons=[]
                if not (np.isfinite(op) and op>0): reasons.append("no_open_price")
                if not traded[e,i]: reasons.append("not_traded_entry_day")
                if np.isfinite(op) and op<Cf[s,i]*1.095 and op<3: reasons.append("open_below_3")
                if np.isfinite(op) and op>=Cf[s,i]*1.095: reasons.append("sealed_lu_at_open_proxy")
                feas=len(reasons)==0
                row.update(entry_date=days[e],
                           entry_open=round(float(op),4) if np.isfinite(op) else "未核实",
                           gap_pct=round(float(op/Cf[s,i]-1),4) if np.isfinite(op) else "未核实",
                           feasible=feas,reason="ok" if feas else ";".join(reasons))
                if not feas:
                    row.update(exit_date_planned=days[min(e+10,cutoff_idx)] if e+10<=cutoff_idx else "未核实",
                               exit_date_actual="",exit_close="",gross_ret="",net05_ret="",status="unfilled")
                else:
                    ex=e+10
                    while ex<=cutoff_idx and not (traded[ex,i] and not dnS[ex,i]): ex+=1
                    if ex>cutoff_idx:
                        row.update(exit_date_planned=days[e+10] if e+10<=cutoff_idx else "未核实",
                                   exit_date_actual="未核实",exit_close="未核实",gross_ret="未核实",
                                   net05_ret="未核实",status="pending_exit")
                    else:
                        g=float(C[ex,i]/op-1)
                        row.update(exit_date_planned=days[e+10],exit_date_actual=days[ex],
                                   exit_close=round(float(C[ex,i]),4),gross_ret=round(g,4),
                                   net05_ret=round(g-0.005,4),status="closed")
            rows.append(row)
    return rows

rows=build_rows(T-1)
from collections import Counter
st=Counter(r["status"] for r in rows)
feas=[r for r in rows if r["feasible"] is True]; closed=[r for r in rows if r["status"]=="closed"]
print(f"LOG rows={len(rows)} status={dict(st)} feasible={len(feas)} unfilled={st.get('unfilled',0)} "
      f"feasible_rate_of_resolved={len(feas)/max(len(feas)+st.get('unfilled',0),1):.4f}")
print(f"LOG unfilled_reasons={dict(Counter(r['reason'] for r in rows if r['status']=='unfilled'))}")
if closed:
    g=np.array([r["gross_ret"] for r in closed]); net=g-0.005
    print(f"EVENT closed n={len(closed)} mean_gross={g.mean():+.4f} median_gross={np.median(g):+.4f} win={np.mean(g>0):.3f} "
          f"net05_mean={net.mean():+.4f} t_net05={net.mean()/(net.std(ddof=1)/math.sqrt(len(net))):.2f} "
          f"p10={np.percentile(g,10):+.4f} p90={np.percentile(g,90):+.4f}")
    by={}
    for r in closed: by.setdefault(r["entry_date"][:4],[]).append(r["gross_ret"])
    print("EVENT_YEAR "+" ".join(f"{y}:mean={np.mean(v):+.4f}(n={len(v)})" for y,v in sorted(by.items())))
latest_sig=max((r["signal_date"] for r in rows),default=None)
latest=[r for r in rows if r["signal_date"]==latest_sig]
print(f"LATEST signal_date={latest_sig} gate_open={bool(above[T-1])} candidates={len(latest)}")
for r in latest: print(f"LATEST_CAND {r}")
last_resolved=max((r["signal_date"] for r in rows if r["status"]!="pending_entry"),default=None)
lr=[r for r in rows if r["signal_date"]==last_resolved]
print(f"LAST_RESOLVED signal_date={last_resolved} candidates={len(lr)} feasible={sum(1 for r in lr if r['feasible'] is True)}")
for r in lr[:20]: print(f"LAST_RESOLVED_CAND sym={r['sym']} entry={r['entry_date']} open={r['entry_open']} gap={r['gap_pct']} feasible={r['feasible']} reason={r['reason']} status={r['status']}")
# backfill self-test: truncate one day earlier, pending rows must resolve in full run
rows_prev=build_rows(days.index(last_resolved)); pend=[r for r in rows_prev if r["status"]=="pending_entry"]
key={(r["signal_date"],r["sym"]):r for r in rows}
resolved=[key[(r["signal_date"],r["sym"])] for r in pend if (r["signal_date"],r["sym"]) in key]
print(f"BACKFILL_TEST asof={last_resolved} pending_entry={len(pend)} resolved_in_full={sum(1 for r in resolved if r['status']!='pending_entry')} "
      f"of_which_feasible={sum(1 for r in resolved if r['feasible'] is True)} still_pending_exit={sum(1 for r in resolved if r['status']=='pending_exit')}")
# write CSV/JSON
fields=["signal_date","entry_date","sym","pr20","pamt20","poff60","signal_close","gate_above_ma20",
        "entry_open","gap_pct","feasible","reason","exit_date_planned","exit_date_actual","exit_close",
        "gross_ret","net05_ret","status"]
with open(os.path.join(HERE,"paper_log.csv"),"w",newline="") as fh:
    wtr=csv.DictWriter(fh,fieldnames=fields); wtr.writeheader(); wtr.writerows(rows)
summary=dict(data_cutoff=days[-1],calibre="executable: signal s close -> entry s+1 open -> exit entry+10 close deferred sealed-LD/no-trade",
             legacy_warning="373 legacy same-day misalignment NOT used; legacy 2.535 not comparable",
             rows=len(rows),status=dict(st),latest_signal_date=latest_sig,latest_candidates=latest,
             future="未核实")
with open(os.path.join(HERE,"paper_log.json"),"w") as fh: json.dump(summary,fh,ensure_ascii=False,indent=1)
print(f"WROTE paper_log.csv rows={len(rows)} paper_log.json latest_candidates={len(latest)}")

# portfolio check on executable candidates (entry window S..E)
cand={}
for s in range(S-1,E):
    if not above[s]: continue
    e=s+1
    idx=[int(i) for i in np.where(mask[s])[0]
         if np.isfinite(O[e,i]) and O[e,i]>=3 and traded[e,i] and O[e,i]<Cf[s,i]*1.095]
    if idx: cand[e]=idx
print(f"PORT cand_entry_days={len(cand)} cand_total={sum(len(v) for v in cand.values())}")
rand_pool={}
for t in range(S,E):
    if above[t-1]:
        rand_pool[t]=[int(i) for i in np.where(elig[t-1])[0]
                      if np.isfinite(O[t,i]) and O[t,i]>=3 and traded[t,i] and O[t,i]<Cf[t-1,i]*1.095]
def run_port(start,end,rand_elig=False,nsim=30,K=8,Hd=10,costs=(0.0025,0.005,0.01)):
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim); curves=[]; occ=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K; epx=[0.0]*K
        eq=np.zeros((end-start+1,nc)); tl=0; oc=np.zeros(end-start+1)
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    px=C[t,i] if np.isfinite(C[t,i]) else Cf[t,i]
                    r=px/epx[j]-1; cap[j]*=(1+r-np.array(costs)); hold[j]=-1; tl+=1
            if t<end:
                if rand_elig:
                    pool=rand_pool.get(t,[])
                else:
                    pool=cand.get(t,[])
                free=[j for j in range(K) if hold[j]<0]
                if free and pool:
                    held=set(h for h in hold if h>=0); cl=[i for i in pool if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; epx[j]=O[t,i]
            vv=cap.copy()
            for j in range(K):
                if hold[j]>=0: vv[j]=cap[j]*(Cf[t,hold[j]]/epx[j])
            eq[t-start]=vv.sum(0); oc[t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=tl
        curves.append(eq); occ.append(oc)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=np.array(occ))
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
res={}
for tag,kw in (("EXEC62",{}),("RAND_ELIG_EXEC",dict(rand_elig=True))):
    o=run_port(S,E,**kw); res[tag]=o
    for ci,c in enumerate(["0.25%","0.5%","1%"]):
        print(f"FULL {tag} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
dd=np.array(days[S:E+1])
for tag,o in res.items():
    cur=o['curves'][:,:,1]; yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    for tag,kw in (("EXEC62",{}),("RAND_ELIG_EXEC",dict(rand_elig=True))):
        o=run_port(s0,e0,**kw)
        print(f"SEGMENT {seg} {tag}: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+f" occ_mean={o['occ'].mean():.2f}")
for a,b in (("2021-01-04","2022-12-30"),("2022-01-04","2023-12-29"),("2023-01-03","2024-12-31"),
            ("2024-01-02","2025-12-31"),("2025-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run_port(s0,e0)
    print(f"ROLL2Y {days[s0]}..{days[e0]} EXEC62 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f}")
def weekly(o):
    cur=o['curves'][:,:,1]; out={}
    lr=np.diff(np.log(np.maximum(cur,1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]; out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])
wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
for tag,o in res.items():
    w=weekly(o); t1,p1=stats.ttest_1samp(w.mean(1)-br,0)
    line=f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag!="RAND_ELIG_EXEC":
        wr=weekly(res["RAND_ELIG_EXEC"]); t2,p2=stats.ttest_1samp(w.mean(1)-wr.mean(1),0)
        line+=f" | vs RAND: mean_diff={np.mean(w.mean(1)-wr.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"TRIALS 1 executable arm + 1 control x 3 costs = 6 cells, no search; elapsed {time.time()-t0:.0f}s")
print("NOTE executable calibre differs from legacy 62 (gate/mask at s, entry s+1 open vs legacy t close): finals NOT comparable to legacy 2.535; "
      "sealed-LU-at-open is a proxy, auction queue/partial fill/ST-on-entry-day/lot constraint 未核实; future rows pending until new data, 未核实; "
      "weekly t has 10d-hold overlap, optimistic. Paper only, no orders.")
