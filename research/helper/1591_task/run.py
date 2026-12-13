#!/usr/bin/env python3
"""HELPER_TODO 1591: full-sample no-free-slot squeeze-out composition, PROV vs BASE (extends 1586/1581/1566 verbatim core).
Question: on 2024-04-08/2024-04-10/2024-05-23 (1581 dense-3), why 0 of 181
candidates traded: 8-slot free/occupied composition before entry, the pick
ordering mechanism (rng.choice random, no feature ranking), and candidate
squeeze-out decomposition (no free slot vs already-held vs random-not-picked).
Diagnosis ONLY, gate NOT changed, no parameter search, no new rule.
Definitions/data/portfolio exactly as 1581/1576/1571/1566: final gate
lvl[t]>MA20[t], provisional lvl[t-1]>MA20[t-1], item62 cold D+gate lag1,
8 slots, T signal, T+1 close buy, hold 10d close sell, costs 0.25/0.5/1%,
seeds 0..29. Data local 3y daily 2023-12-12..2026-12-11 unadjusted; isST
missing 2026-12-09..11 -> entry ineligible. Base rule from ~15,000 prior sets.
"""
import os, datetime
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
H,L,C,V,TURN,ISST = mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover"),mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")
main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl>ma                                   # final gate (entry-day close)
prov = np.zeros(T,bool); prov[1:] = lvl[:-1] > ma[:-1]  # provisional (prior close)
COSTS = np.array([0.0025,0.005,0.01]); Hd = 10; S, E = 61, T-1
yr = np.array([int(d[:4]) for d in days])
entry_cand = [np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0] if S<=t<E else np.array([],int)
              for t in range(T)]
print(f"ENTRY window {days[S]}..{days[E-1]} final_gate_open={int(above[S:E].sum())}/{E-S} prov_gate_open={int(prov[S:E].sum())}/{E-S}")
print(f"FUNNEL elig/day median={np.median(elig[S-1:E].sum(1)):.0f} cand_stockdays_signal={int(base_mask[S-1:E-1].sum())} "
      f"cand/day med={np.median(base_mask[S-1:E-1].sum(1)):.1f} zero_signal_days={int((base_mask[S-1:E-1].sum(1)==0).sum())}/{E-S}")

def cls(t):
    if prov[t] and above[t]: return "concord_open"
    if prov[t] and not above[t]: return "false_open"
    if not prov[t] and above[t]: return "false_closed"
    return "concord_closed"
CLASSES = ["concord_open","false_open","false_closed","concord_closed"]
tt_all = list(range(S,E))
for y in (2024,2025,2026,0):
    tt = [t for t in tt_all if y==0 or yr[t]==y]
    dis = [t for t in tt if prov[t]!=above[t]]
    print(f"MISMATCH {y or 'ALL'}: disagree={len(dis)}/{len(tt)} ({len(dis)/len(tt):.4f}) " +
          " ".join(f"{c}={sum(1 for t in tt if cls(t)==c)}" for c in CLASSES))
print("RECON expect ALL disagree=76/665 (0.1143), by year 29/195 23/243 24/227 (1561)")

def tstat(x):
    x=np.asarray(x,float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')

# ---- event layer: all entry candidates by gate class, 10d fwd ----
def event_stats(tt,label):
    ev, wk, ew10 = [], {}, []
    for t in tt:
        iso = datetime.date.fromisoformat(days[t]).isocalendar(); k=(iso[0],iso[1])
        if len(entry_cand[t]): ew10.append(lvl[min(t+Hd,E)]/lvl[t]-1)
        for i in entry_cand[t]:
            x = min(t+Hd,E)
            while x<E and not (traded[x,i] and not dnS[x,i]): x += 1
            r = P[x,i]/P[t,i]-1; ev.append(r); wk.setdefault(k,[]).append(r-0.005)
    ev=np.array(ev); wkm=np.array([np.mean(v) for v in wk.values()]) if wk else np.array([])
    cand=np.array([len(entry_cand[t]) for t in tt])
    if len(ev):
        print(f"EVENT {label}: days={len(tt)} cand_stockdays={int(cand.sum())} cand/day_mean={cand.mean():.2f} zero_cand_days={int((cand==0).sum())} "
              f"n={len(ev)} gross_mean={ev.mean():+.4f} med={np.median(ev):+.4f} win={(ev>0).mean():.4f} "
              f"net_mean 0.25/0.5/1%={ev.mean()-0.0025:+.4f}/{ev.mean()-0.005:+.4f}/{ev.mean()-0.01:+.4f} "
              f"p10={np.quantile(ev,.1):+.4f} p90={np.quantile(ev,.9):+.4f} | week_cluster_net05 weeks={len(wkm)} wkmean={wkm.mean():+.4f} wk_sd={wkm.std(ddof=1):.4f} t={tstat(wkm):.3f} "
              f"| EW10d_on_cand_days n_days={len(ew10)} mean={np.mean(ew10):+.4f} med={np.median(ew10):+.4f}")
    else:
        print(f"EVENT {label}: days={len(tt)} cand_stockdays=0")
    return ev
for y in (0,2024,2025,2026):
    for c in CLASSES:
        event_stats([t for t in tt_all if cls(t)==c and (y==0 or yr[t]==y)], f"{y or 'ALL'} {c}")
# mismatch context: distance to MA (final & provisional), entry-day EW return
for c in CLASSES:
    tt=np.array([t for t in tt_all if cls(t)==c])
    fd=lvl[tt]/ma[tt]-1; pd_=lvl[tt-1]/ma[tt-1]-1
    print(f"CONTEXT {c}: days={len(tt)} final_dist med={np.median(fd):+.4f} |final_dist|_med={np.median(np.abs(fd)):.4f} "
          f"prov_dist med={np.median(pd_):+.4f} |prov_dist|_med={np.median(np.abs(pd_)):.4f} "
          f"entryday_EWret mean={mret[tt].mean():+.4f} med={np.median(mret[tt]):+.4f}")
# monthly mismatch counts
bym={}
for t in tt_all:
    if prov[t]!=above[t]: bym.setdefault(days[t][:7],[]).append(cls(t))
print("MISMATCH monthly: " + " ".join(f"{k}:FO{v.count('false_open')}/FC{v.count('false_closed')}" for k,v in sorted(bym.items())))

# ---- portfolio shadow: BASE(final gate) vs PROV(provisional gate) ----
def run(gate, nsim=30):
    nc=len(COSTS); curves=np.zeros((nsim,E-S+1,nc)); occ=np.zeros((nsim,E-S+1)); trades=[]
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        for t in range(S,E+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-COSTS)
                    trades.append((k,ent[j],t,r,cls(ent[j]))); hold[j]=-1
            if t<E and gate[t] and len(entry_cand[t]):
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in entry_cand[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[k,t-S]=sum(1 for h in hold if h>=0)/8
            eq=cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq+=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S]=eq
    return curves,occ,pd.DataFrame(trades,columns=["seed","ent","ext","r","cls"])
res={}
for name,gate in [("BASE_final",above),("PROV",prov),("CONCORD_ONLY",above&prov),("UNION",above|prov)]:
    curves,occ,tr=run(gate); tr["ent_yr"]=yr[tr.ent.values]; tr["hold_d"]=tr.ext-tr.ent
    res[name]=dict(curves=curves,occ=occ,tr=tr)
def idx_le(d): return max(i for i,x in enumerate(days) if x<=d)
bounds={"2024":(S-1,idx_le("2024-12-31")),"2025":(idx_le("2024-12-31"),idx_le("2025-12-31")),
        "2026":(idx_le("2025-12-31"),E),"2024-2025":(S-1,idx_le("2025-12-31")),"FULL":(S-1,E)}
def seg_ratio(curves,ci,a,b):
    base=np.ones(curves.shape[0]) if a<S else curves[:,a-S,ci]
    return curves[:,b-S,ci]/base
for name in res:
    curves=res[name]["curves"]
    for bname,(a,b) in bounds.items():
        seg=[float(np.median(seg_ratio(curves,ci,a,b))) for ci in range(3)]
        print(f"SEG {name} {bname} days={b-a} 0.25/0.5/1%={seg[0]:.4f}/{seg[1]:.4f}/{seg[2]:.4f} "
              f"p10/p90_05={np.percentile(seg_ratio(curves,1,a,b),10):.4f}/{np.percentile(seg_ratio(curves,1,a,b),90):.4f} EW={lvl[b]/lvl[a]:.4f}")
    mdd=[(curves[k,:,1]/np.maximum.accumulate(curves[k,:,1])-1).min() for k in range(30)]
    print(f"FIN {name} med05={np.median(seg_ratio(curves,1,*bounds['FULL'])):.4f} "
          f"p10_05={np.percentile(seg_ratio(curves,1,*bounds['FULL']),10):.4f} p90_05={np.percentile(seg_ratio(curves,1,*bounds['FULL']),90):.4f} "
          f"MDD05_seedmed={np.median(mdd):.4f} occ_mean={res[name]['occ'].mean():.4f}")
print("REPLICATION BASE_final FULL 0.25/0.5/1% expect 2.4993/2.2559/1.8370 (1556)")
for bname,(a,b) in bounds.items():
    for ci,c in enumerate(COSTS):
        d=seg_ratio(res["PROV"]["curves"],ci,a,b)-seg_ratio(res["BASE_final"]["curves"],ci,a,b)
        ratio=seg_ratio(res["PROV"]["curves"],ci,a,b)/seg_ratio(res["BASE_final"]["curves"],ci,a,b)
        print(f"SHADOW_DIFF {bname} cost={c}: prov-base seg med={np.median(d):+.4f} p10={np.percentile(d,10):+.4f} p90={np.percentile(d,90):+.4f} "
              f"ratio_med={np.median(ratio):.4f} seeds_prov_better={int((d>0).sum())}/30")
# weekly t
wk_key=[(lambda iso:(iso[0],iso[1]))(datetime.date.fromisoformat(days[t]).isocalendar()) for t in range(S,E+1)]
wk_ends=[i for i in range(len(wk_key)) if i==len(wk_key)-1 or wk_key[i+1]!=wk_key[i]]
wk_t_idx=[S+i for i in wk_ends]
def weekly_log(curve): return np.diff(np.log(curve[wk_ends]))
ew_wk=np.diff(np.log(lvl[wk_t_idx])); wk_yr=np.array([yr[t] for t in wk_t_idx[1:]])
for label,mask in [("FULL",np.ones(len(wk_yr),bool)),("2026",wk_yr==2026)]:
    for name in ("BASE_final","PROV"):
        ts=[tstat(weekly_log(res[name]["curves"][k,:,1])[mask]-ew_wk[mask]) for k in range(30)]
        print(f"WEEKLY_T {label} {name} vsEW @0.5%: weeks={int(mask.sum())} t_seedmed={np.median(ts):.3f}")
    dts=[tstat(weekly_log(res["PROV"]["curves"][k,:,1])[mask]-weekly_log(res["BASE_final"]["curves"][k,:,1])[mask]) for k in range(30)]
    dwk=[float((weekly_log(res["PROV"]["curves"][k,:,1])[mask]-weekly_log(res["BASE_final"]["curves"][k,:,1])[mask]).mean()) for k in range(30)]
    print(f"WEEKLY_T {label} PROV-BASE_final paired @0.5%: weeks={int(mask.sum())} t_seedmed={np.median(dts):.3f} mean_wk_logdiff_med={np.median(dwk):+.5f}")
# trades by entry class (shadow composition at slot level)
for name in res:
    tr=res[name]["tr"]
    for c in CLASSES:
        s2=tr[tr.cls==c]
        if len(s2):
            ps=s2.groupby("seed").size().reindex(range(30),fill_value=0)
            print(f"TRADES {name} {c}: n/seed_med={np.median(ps):.0f} pooled={len(s2)} gross mean={s2.r.mean():+.4f} med={s2.r.median():+.4f} "
                  f"win_gross={(s2.r>0).mean():.4f} net05mean={s2.r.mean()-0.005:+.4f} hold_d_mean={s2.hold_d.mean():.2f}")
    for y in (2024,2025,2026):
        s2=tr[tr.ent_yr==y]; ps=s2.groupby("seed").size().reindex(range(30),fill_value=0)
        mm=s2[s2.cls.isin(["false_open","false_closed"])]
        print(f"TRADES_YR {name} {y}: n/seed_med={np.median(ps):.0f} mismatch_entry_pooled={len(mm)}")

# ---- 1571 symmetry: period / gate-distance composition + yearly shadow decomposition ----
print("SYM_NOTE mismatch <=> final gate flipped vs prior day (prov=above[t-1]); FO=flip-down, FC=flip-up must alternate, counts differ <=1 mechanically")
mm=[t for t in tt_all if prov[t]!=above[t]]
print(f"SYM_SEQ first={days[mm[0]]}:{cls(mm[0])} last={days[mm[-1]]}:{cls(mm[-1])} alternations={sum(1 for a,b in zip(mm,mm[1:]) if cls(a)!=cls(b))}/{len(mm)-1} start_above={bool(above[S-1])} end_above={bool(above[E-1])}")
for c in ("false_open","false_closed"):
    tt=[t for t in mm if cls(t)==c]
    gaps=[b-a for a,b in zip(mm,mm[1:]) if cls(a)==c]  # spell length until next flip
    print(f"SYM_SPELL {c}: n={len(tt)} spell_to_next_flip_d mean={np.mean(gaps):.2f} med={np.median(gaps):.1f} p10={np.percentile(gaps,10):.1f} p90={np.percentile(gaps,90):.1f} max={max(gaps)} consec_next_day={sum(1 for g in gaps if g==1)}")
    print(f"SYM_WEEKDAY {c}: " + " ".join(f"{d}={sum(1 for t in tt if datetime.date.fromisoformat(days[t]).weekday()==i)}" for i,d in enumerate(["Mon","Tue","Wed","Thu","Fri"])))
for lab,key in [("half",lambda t:f"{yr[t]}H{1 if int(days[t][5:7])<=6 else 2}"),("quarter",lambda t:f"{yr[t]}Q{(int(days[t][5:7])-1)//3+1}")]:
    ks=sorted({key(t) for t in tt_all})
    print(f"SYM_PERIOD {lab}: " + " ".join(f"{k}:FO{sum(1 for t in mm if key(t)==k and cls(t)=='false_open')}/FC{sum(1 for t in mm if key(t)==k and cls(t)=='false_closed')}/{sum(1 for t in tt_all if key(t)==k)}d" for k in ks))
# day-level event means (equal day weight) vs candidate-weighted, by class and year
def day_means(tt):
    out=[]
    for t in tt:
        if len(entry_cand[t]):
            rs=[]
            for i in entry_cand[t]:
                x=min(t+Hd,E)
                while x<E and not (traded[x,i] and not dnS[x,i]): x+=1
                rs.append(P[x,i]/P[t,i]-1)
            out.append((t,float(np.mean(rs)),len(rs)))
    return out
for y in (0,2024,2025,2026):
    dm={c:day_means([t for t in tt_all if cls(t)==c and (y==0 or yr[t]==y)]) for c in ("false_open","false_closed")}
    a=np.array([v for _,v,_ in dm["false_open"]]); b=np.array([v for _,v,_ in dm["false_closed"]])
    if len(a)>2 and len(b)>2:
        se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
        print(f"SYM_DAYLEVEL {y or 'ALL'}: FO days_with_cand={len(a)} daymean_gross={a.mean():+.4f} med={np.median(a):+.4f} cand={sum(n for _,_,n in dm['false_open'])} | FC days_with_cand={len(b)} daymean_gross={b.mean():+.4f} med={np.median(b):+.4f} cand={sum(n for _,_,n in dm['false_closed'])} | diff_FO-FC={a.mean()-b.mean():+.4f} welch_t={(a.mean()-b.mean())/se:+.3f}")
# gate-distance composition: fixed descriptive bins on |prov_dist| and |final_dist|
def dist_bin(x): return "0-0.5%" if x<=0.005 else ("0.5-1%" if x<=0.01 else ">1%")
for which in ("prov","final"):
    for c in ("false_open","false_closed"):
        tt=[t for t in mm if cls(t)==c]
        dv=np.array([abs(lvl[t-1]/ma[t-1]-1) if which=="prov" else abs(lvl[t]/ma[t]-1) for t in tt])
        print(f"SYM_DIST {which} {c}: |dist| mean={dv.mean():.4f} med={np.median(dv):.4f} p10={np.percentile(dv,10):.4f} p90={np.percentile(dv,90):.4f} max={dv.max():.4f} bins=" +
              " ".join(f"{b}:{int(sum(1 for x in dv if dist_bin(x)==b))}" for b in ("0-0.5%","0.5-1%",">1%")))
for which in ("prov","final"):
    for b in ("0-0.5%","0.5-1%",">1%"):
        for c in ("false_open","false_closed"):
            tt=[t for t in mm if cls(t)==c and dist_bin(abs(lvl[t-1]/ma[t-1]-1) if which=="prov" else abs(lvl[t]/ma[t]-1))==b]
            dm=day_means(tt); cand=sum(n for _,_,n in dm)
            cw=np.average([v for _,v,_ in dm],weights=[n for _,_,n in dm]) if dm else float('nan')
            print(f"SYM_DIST_EVENT {which}_bin={b} {c}: days={len(tt)} cand={cand} cand/day={(cand/len(tt) if tt else 0):.2f} gross_candwtd={cw:+.4f} net05={cw-0.005:+.4f}")
# entry-day EW move magnitude bins (descriptive)
for b,lo,hi in [("<1%",0,0.01),("1-2%",0.01,0.02),(">2%",0.02,9)]:
    for c in ("false_open","false_closed"):
        tt=[t for t in mm if cls(t)==c and lo<=abs(mret[t])<hi]; dm=day_means(tt); cand=sum(n for _,_,n in dm)
        cw=np.average([v for _,v,_ in dm],weights=[n for _,_,n in dm]) if dm else float('nan')
        print(f"SYM_EWMOVE bin={b} {c}: days={len(tt)} cand={cand} gross_candwtd={cw:+.4f} net05={cw-0.005:+.4f} entryEW_mean={(np.mean([mret[t] for t in tt]) if tt else float('nan')):+.4f}")
# yearly shadow decomposition via counterfactual gates (paired seeds, 0.5% + ratio all costs)
for bname,(a,bb) in bounds.items():
    if bname=="2024-2025": continue
    g={n:seg_ratio(res[n]["curves"],1,a,bb) for n in res}
    parts={"FC_incl_BASE-CONCORD":g["BASE_final"]-g["CONCORD_ONLY"],"FO_incl_PROV-CONCORD":g["PROV"]-g["CONCORD_ONLY"],
           "FO_given_FC_UNION-BASE":g["UNION"]-g["BASE_final"],"FC_given_FO_UNION-PROV":g["UNION"]-g["PROV"],
           "interaction":g["UNION"]-g["BASE_final"]-g["PROV"]+g["CONCORD_ONLY"],"shadow_PROV-BASE":g["PROV"]-g["BASE_final"]}
    print(f"SYM_DECOMP {bname} @0.5% segmed BASE={np.median(g['BASE_final']):.4f} PROV={np.median(g['PROV']):.4f} CONCORD={np.median(g['CONCORD_ONLY']):.4f} UNION={np.median(g['UNION']):.4f} | " +
          " ".join(f"{k}_med={np.median(v):+.4f}(pos{int((v>0).sum())}/30)" for k,v in parts.items()) +
          f" | logratio_PROV/BASE_med={np.median(np.log(g['PROV']/g['BASE_final'])):+.4f}")
for name in ("BASE_final","PROV","CONCORD_ONLY","UNION"):
    tr=res[name]["tr"]
    for y in (2024,2025,2026):
        for c in CLASSES:
            s2=tr[(tr.ent_yr==y)&(tr.cls==c)]
            if len(s2):
                ps=s2.groupby("seed").size().reindex(range(30),fill_value=0)
                print(f"TRADES_YR_CLASS {name} {y} {c}: n/seed_med={np.median(ps):.0f} pooled={len(s2)} gross_mean={s2.r.mean():+.4f} net05={s2.r.mean()-0.005:+.4f} win={(s2.r>0).mean():.4f}")

# ---- 1576 false-open inclusion composition: single-candidate return / gate distance ----
def qfmt(x):
    x=np.asarray(x,float)
    return " ".join(f"p{int(q*100)}={np.quantile(x,q):+.4f}" for q in (0.05,0.10,0.25,0.50,0.75,0.90,0.95))
def rfmt(x):
    x=np.asarray(x,float)
    return (f"n={len(x)} mean={x.mean():+.4f} med={np.median(x):+.4f} sd={x.std(ddof=1):.4f} win={(x>0).mean():.4f} "
            f"net05mean={x.mean()-0.005:+.4f} {qfmt(x)} tail<=-10%={(x<=-0.10).mean():.4f} tail<=-20%={(x<=-0.20).mean():.4f} "
            f"tail>=+10%={(x>=0.10).mean():.4f} tail>=+20%={(x>=0.20).mean():.4f} min={x.min():+.4f} max={x.max():+.4f}")
def spearman(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float)
    ra=pd.Series(a).rank().values; rb=pd.Series(b).rank().values
    return float(np.corrcoef(ra,rb)[0,1]) if len(a)>2 else float('nan')
# candidate-level event records
cand_rec=[]
for t in tt_all:
    for i in entry_cand[t]:
        x=min(t+Hd,E)
        while x<E and not (traded[x,i] and not dnS[x,i]): x+=1
        cand_rec.append((t,yr[t],cls(t),P[x,i]/P[t,i]-1,lvl[t-1]/ma[t-1]-1,lvl[t]/ma[t]-1,mret[t],len(entry_cand[t])))
CR=pd.DataFrame(cand_rec,columns=["t","yr","cls","r","prov_dist","final_dist","ew_ret","cand_day"])
for c in ("false_open","concord_open"):
    s2=CR[CR.cls==c]
    print(f"FO_EVENT {c}: days={s2.t.nunique()} cand={len(s2)} cand/day_alldays={len(s2)/sum(1 for t in tt_all if cls(t)==c):.2f} {rfmt(s2.r.values)}")
    dm=s2.groupby("t").r.mean()
    print(f"FO_EVENT_DAYEQ {c}: days_with_cand={len(dm)} daymean_mean={dm.mean():+.4f} daymean_med={dm.median():+.4f} neg_days={(dm<0).mean():.4f} {qfmt(dm.values)}")
    for y in (2024,2025,2026):
        s3=s2[s2.yr==y]
        if len(s3): print(f"FO_EVENT_YR {c} {y}: days={s3.t.nunique()} {rfmt(s3.r.values)}")
# gate-distance distribution: candidate-weighted and day-equal
for c in ("false_open","concord_open"):
    s2=CR[CR.cls==c]; days_c=sorted({t for t in tt_all if cls(t)==c})
    for which,col,dayv in [("prov","prov_dist",np.array([lvl[t-1]/ma[t-1]-1 for t in days_c])),
                            ("final","final_dist",np.array([lvl[t]/ma[t]-1 for t in days_c]))]:
        print(f"FO_GATEDIST {c} {which}_signed candwtd: mean={s2[col].mean():+.4f} med={s2[col].median():+.4f} {qfmt(s2[col].values)}")
        print(f"FO_GATEDIST {c} {which}_signed dayeq: n_days={len(dayv)} mean={dayv.mean():+.4f} med={np.median(dayv):+.4f} {qfmt(dayv)} bins_abs=" +
              " ".join(f"{b}:days{int(sum(1 for x in dayv if dist_bin(abs(x))==b))}/cand{int(sum(1 for x in s2[col] if dist_bin(abs(x))==b))}({(np.abs(s2[col]).apply(dist_bin)==b).mean():.4f})" for b in ("0-0.5%","0.5-1%",">1%")))
    print(f"FO_CORR {c}: cand spearman r_vs_prov_dist={spearman(s2.r,s2.prov_dist):+.4f} r_vs_final_dist={spearman(s2.r,s2.final_dist):+.4f} r_vs_entryEW={spearman(s2.r,s2.ew_ret):+.4f} | daylevel spearman daymean_vs_prov={spearman(s2.groupby('t').r.mean().values,s2.groupby('t').prov_dist.first().values):+.4f} daymean_vs_final={spearman(s2.groupby('t').r.mean().values,s2.groupby('t').final_dist.first().values):+.4f}")
# fixed-bin breakdown (1571 bins), FO vs concord
for which,col in [("prov","prov_dist"),("final","final_dist")]:
    for b in ("0-0.5%","0.5-1%",">1%"):
        for c in ("false_open","concord_open"):
            s2=CR[(CR.cls==c)&(CR[col].abs().apply(dist_bin)==b)]
            nd=sum(1 for t in tt_all if cls(t)==c and dist_bin(abs(lvl[t-1]/ma[t-1]-1) if which=="prov" else abs(lvl[t]/ma[t]-1))==b)
            if len(s2): print(f"FO_BIN {which}_bin={b} {c}: days={nd} cand={len(s2)} cand_share={len(s2)/len(CR[CR.cls==c]):.4f} cand/day={(len(s2)/nd if nd else 0):.2f} {rfmt(s2.r.values)}")
            else: print(f"FO_BIN {which}_bin={b} {c}: days={nd} cand=0")
# concentration of FO candidate returns
fo=CR[CR.cls=="false_open"].copy(); co=CR[CR.cls=="concord_open"]
for lab,s2 in [("false_open",fo),("concord_open",co)]:
    sr=np.sort(s2.r.values); tot=s2.r.sum()
    print(f"FO_CONC {lab}: cand={len(s2)} sum_r={tot:+.4f} worst10_sum={sr[:10].sum():+.4f} best10_sum={sr[-10:].sum():+.4f} "
          f"bottom_decile_sum={sr[:max(1,len(sr)//10)].sum():+.4f} top_decile_sum={sr[-max(1,len(sr)//10):].sum():+.4f} neg_cand_share={(s2.r<0).mean():.4f} neg_sum={s2.r[s2.r<0].sum():+.4f} pos_sum={s2.r[s2.r>0].sum():+.4f}")
    byd=s2.groupby("t").agg(n=("r","size"),sum_r=("r","sum"),mean_r=("r","mean")).sort_values("sum_r")
    for k in (3,5,10):
        w=byd.head(k)
        print(f"FO_CONC_DAYS {lab} worst{k}days: cand={int(w.n.sum())} cand_share={w.n.sum()/len(s2):.4f} sum_r={w.sum_r.sum():+.4f} dates=" +
              ",".join(f"{days[int(t)]}:n{int(r.n)}/{r.mean_r:+.4f}" for t,r in w.iterrows()))
# slot layer: actual trades (pooled 30 seeds, overlapping)
for name,c in [("PROV","false_open"),("PROV","concord_open"),("CONCORD_ONLY","concord_open"),("BASE_final","concord_open")]:
    tr=res[name]["tr"]; s2=tr[tr.cls==c].copy()
    s2["prov_dist"]=[lvl[int(t)-1]/ma[int(t)-1]-1 for t in s2.ent]
    s2["final_dist"]=[lvl[int(t)]/ma[int(t)]-1 for t in s2.ent]
    perseed=s2.groupby("seed").agg(n=("r","size"),mean_r=("r","mean"))
    print(f"FO_SLOT {name} {c}: pooled={len(s2)} n/seed_med={perseed.n.median():.0f} seedmean_med={perseed.mean_r.median():+.4f} seedmean_p10={perseed.mean_r.quantile(.1):+.4f} seedmean_p90={perseed.mean_r.quantile(.9):+.4f} {rfmt(s2.r.values)}")
    print(f"FO_SLOT_DIST {name} {c}: prov_dist mean={s2.prov_dist.mean():+.4f} med={s2.prov_dist.median():+.4f} {qfmt(s2.prov_dist.values)} | final_dist mean={s2.final_dist.mean():+.4f} med={s2.final_dist.median():+.4f} {qfmt(s2.final_dist.values)}")
    for y in (2024,2025,2026):
        s3=s2[s2.ent_yr==y]
        if len(s3): print(f"FO_SLOT_YR {name} {c} {y}: {rfmt(s3.r.values)}")
for b in ("0-0.5%","0.5-1%",">1%"):
    tr=res["PROV"]["tr"]; s2=tr[tr.cls=="false_open"].copy()
    s2["prov_dist"]=[lvl[int(t)-1]/ma[int(t)-1]-1 for t in s2.ent]
    s3=s2[s2.prov_dist.abs().apply(dist_bin)==b]
    if len(s3): print(f"FO_SLOT_PROVBIN prov_bin={b} PROV false_open: share={len(s3)/len(s2):.4f} {rfmt(s3.r.values)}")
print("FO_NOTE event layer=all candidates (no slot limit); slot layer=8-slot filled trades pooled over 30 seeds (overlapping, not independent n); final_dist is post-close info, descriptive only")

# ---- 1581 dense false-open days: identify top3 by candidate count, per-day state, excl-3 recompute ----
fo_days=[t for t in tt_all if cls(t)=="false_open"]
fo_counts=sorted(((len(entry_cand[t]),t) for t in fo_days),key=lambda x:(-x[0],x[1]))
fo_counts_2024=sorted(((len(entry_cand[t]),t) for t in fo_days if yr[t]==2024),key=lambda x:(-x[0],x[1]))
dense=[t for _,t in fo_counts[:3]]; dense_set=set(dense)
print("DENSE_TOP10_FO_BY_CAND " + " ".join(f"{days[t]}:n{n}" for n,t in fo_counts[:10]))
print("DENSE_TOP5_FO2024_BY_CAND " + " ".join(f"{days[t]}:n{n}" for n,t in fo_counts_2024[:5]))
print(f"DENSE3 dates={[days[t] for t in dense]} all_in_2024={all(yr[t]==2024 for t in dense)} same_as_2024_top3={set(dense)=={t for _,t in fo_counts_2024[:3]}} "
      f"cand={sum(len(entry_cand[t]) for t in dense)}/{sum(len(entry_cand[t]) for t in fo_days)} share={sum(len(entry_cand[t]) for t in dense)/sum(len(entry_cand[t]) for t in fo_days):.4f} "
      f"next_day_n={fo_counts[3][0]} ({days[fo_counts[3][1]]}) fo_cand/day med={np.median([n for n,_ in fo_counts]):.1f} p75={np.percentile([n for n,_ in fo_counts],75):.1f} p90={np.percentile([n for n,_ in fo_counts],90):.1f}")
# per-day: candidates, gate distance, market state (EW lvl/MA/mret only; final_dist post-close)
for t in dense:
    s2=CR[CR.t==t]
    print(f"DENSE_DAY {days[t]} weekday={datetime.date.fromisoformat(days[t]).strftime('%a')} cand={len(entry_cand[t])} signal_cand_prevday={int(base_mask[t-1].sum())} "
          f"elig_prevday={int(elig[t-1].sum())} elig_entry={int(elig[t].sum())} cand_share_of_elig_prev={len(entry_cand[t])/max(int(elig[t-1].sum()),1):.4f} "
          f"prov_dist={lvl[t-1]/ma[t-1]-1:+.4f} prov_bin={dist_bin(abs(lvl[t-1]/ma[t-1]-1))} final_dist={lvl[t]/ma[t]-1:+.4f} final_bin={dist_bin(abs(lvl[t]/ma[t]-1))} "
          f"dist_swing_pp={(lvl[t]/ma[t]-lvl[t-1]/ma[t-1])*100:+.2f} EWret_signalday={mret[t-1]:+.4f} EWret_entryday={mret[t]:+.4f} "
          f"EW_prior10_to_entry={lvl[t]/lvl[t-10]-1:+.4f} EW_fwd10_from_entry={lvl[min(t+Hd,E)]/lvl[t]-1:+.4f} MA20_slope20={ma[t]/ma[t-20]-1:+.4f} "
          f"prev_class={cls(t-1) if t-1>=S else 'pre_window'} next_class={cls(t+1) if t+1<E else 'post_window'}")
    print(f"DENSE_DAY_RET {days[t]}: {rfmt(s2.r.values)} sum_r={s2.r.sum():+.4f}")
s_dense=CR[CR.t.isin(dense_set)]; s_fo=CR[CR.cls=="false_open"]; s_co=CR[CR.cls=="concord_open"]
print(f"DENSE3_EVENT pooled: days=3 cand_share={len(s_dense)/len(s_fo):.4f} sum_r={s_dense.r.sum():+.4f} sum_share_of_FO={s_dense.r.sum()/s_fo.r.sum():.4f} {rfmt(s_dense.r.values)}")
dm_dense=s_dense.groupby("t").r.mean()
print(f"DENSE3_EVENT_DAYEQ: daymean_mean={dm_dense.mean():+.4f} daymean_med={dm_dense.median():+.4f} neg_days={(dm_dense<0).mean():.4f}")
# excl-3 event layer
for lab,s2 in [("FO_excl_dense3",s_fo[~s_fo.t.isin(dense_set)]),("FO2024_excl_dense3",s_fo[(s_fo.yr==2024)&(~s_fo.t.isin(dense_set))]),
               ("FO2025_2026_only",s_fo[s_fo.yr>=2025])]:
    dm=s2.groupby("t").r.mean()
    print(f"EXCL_EVENT {lab}: days_with_cand={s2.t.nunique()} cand={len(s2)} sum_r={s2.r.sum():+.4f} {rfmt(s2.r.values)}")
    print(f"EXCL_EVENT_DAYEQ {lab}: daymean_mean={dm.mean():+.4f} daymean_med={dm.median():+.4f} neg_days={(dm<0).mean():.4f} {qfmt(dm.values)}")
print(f"EXCL_GAP event mean FO_all={s_fo.r.mean():+.4f} FO_excl={s_fo[~s_fo.t.isin(dense_set)].r.mean():+.4f} concord_open={s_co.r.mean():+.4f} "
      f"gap_excl_vs_concord={s_fo[~s_fo.t.isin(dense_set)].r.mean()-s_co.r.mean():+.4f} win FO_all={(s_fo.r>0).mean():.4f} FO_excl={(s_fo[~s_fo.t.isin(dense_set)].r>0).mean():.4f} concord={(s_co.r>0).mean():.4f}")
# gate-distance composition excl-3 (does the >1% prov bin survive?)
s_ex=s_fo[~s_fo.t.isin(dense_set)]
for lab,s2,tt in [("FO_all",s_fo,fo_days),("FO_excl_dense3",s_ex,[t for t in fo_days if t not in dense_set]),("dense3",s_dense,dense)]:
    dayv=np.array([lvl[t-1]/ma[t-1]-1 for t in tt]); fdayv=np.array([lvl[t]/ma[t]-1 for t in tt])
    print(f"EXCL_GATEDIST {lab}: n_days={len(tt)} prov_dayeq mean={dayv.mean():+.4f} med={np.median(dayv):+.4f} prov_candwtd mean={s2.prov_dist.mean():+.4f} med={s2.prov_dist.median():+.4f} "
          f"final_dayeq mean={fdayv.mean():+.4f} med={np.median(fdayv):+.4f} final_candwtd mean={s2.final_dist.mean():+.4f} med={s2.final_dist.median():+.4f} "
          f"prov_bins=" + " ".join(f"{b}:days{int(sum(1 for x in dayv if dist_bin(abs(x))==b))}/cand{int((s2.prov_dist.abs().apply(dist_bin)==b).sum())}" for b in ("0-0.5%","0.5-1%",">1%")))
for b in ("0-0.5%","0.5-1%",">1%"):
    s2=s_ex[s_ex.prov_dist.abs().apply(dist_bin)==b]
    if len(s2): print(f"EXCL_BIN prov_bin={b} FO_excl_dense3: cand={len(s2)} share={len(s2)/len(s_ex):.4f} {rfmt(s2.r.values)}")
    else: print(f"EXCL_BIN prov_bin={b} FO_excl_dense3: cand=0")
# slot layer excl-3 (actual PROV trades; pooled 30 seeds, overlapping)
tr_prov=res["PROV"]["tr"]; fo_tr=tr_prov[tr_prov.cls=="false_open"]
for lab,s2 in [("PROV_FO_dense3_only",fo_tr[fo_tr.ent.isin(dense_set)]),("PROV_FO_excl_dense3",fo_tr[~fo_tr.ent.isin(dense_set)])]:
    if len(s2):
        ps=s2.groupby("seed").agg(n=("r","size"),mean_r=("r","mean")).reindex(range(30))
        print(f"EXCL_SLOT {lab}: pooled={len(s2)} share_of_FO_trades={len(s2)/len(fo_tr):.4f} n/seed_med={ps.n.fillna(0).median():.0f} seeds_with_trade={int(ps.n.notna().sum())}/30 "
              f"seedmean_med={ps.mean_r.median():+.4f} {rfmt(s2.r.values)} entry_dates=" + ",".join(f"{days[int(t)]}:{int(n)}" for t,n in s2.groupby('ent').size().items()))
    else:
        print(f"EXCL_SLOT {lab}: pooled=0")
# portfolio counterfactual: PROV forced closed on dense3 only (ex-post; BASE/CONCORD already closed those days)
gate_excl=prov.copy()
for t in dense: gate_excl[t]=False
curves_ex,occ_ex,tr_ex=run(gate_excl); tr_ex["ent_yr"]=yr[tr_ex.ent.values]; tr_ex["hold_d"]=tr_ex.ext-tr_ex.ent
res["PROV_EXCL3"]=dict(curves=curves_ex,occ=occ_ex,tr=tr_ex)
for bname,(a,bb) in bounds.items():
    seg=[float(np.median(seg_ratio(curves_ex,ci,a,bb))) for ci in range(3)]
    print(f"EXCL_SEG PROV_EXCL3 {bname} days={bb-a} 0.25/0.5/1%={seg[0]:.4f}/{seg[1]:.4f}/{seg[2]:.4f} "
          f"p10/p90_05={np.percentile(seg_ratio(curves_ex,1,a,bb),10):.4f}/{np.percentile(seg_ratio(curves_ex,1,a,bb),90):.4f} EW={lvl[bb]/lvl[a]:.4f}")
mdd_ex=[(curves_ex[k,:,1]/np.maximum.accumulate(curves_ex[k,:,1])-1).min() for k in range(30)]
print(f"EXCL_FIN PROV_EXCL3 med05={np.median(seg_ratio(curves_ex,1,*bounds['FULL'])):.4f} p10_05={np.percentile(seg_ratio(curves_ex,1,*bounds['FULL']),10):.4f} "
      f"p90_05={np.percentile(seg_ratio(curves_ex,1,*bounds['FULL']),90):.4f} MDD05_seedmed={np.median(mdd_ex):.4f} occ_mean={occ_ex.mean():.4f}")
for bname,(a,bb) in bounds.items():
    if bname=="2024-2025": continue
    g={n:seg_ratio(res[n]["curves"],1,a,bb) for n in ("BASE_final","PROV","CONCORD_ONLY","PROV_EXCL3")}
    parts={"FO_incl_PROV-CONCORD":g["PROV"]-g["CONCORD_ONLY"],"FO_incl_excl3_PROV_EXCL3-CONCORD":g["PROV_EXCL3"]-g["CONCORD_ONLY"],
           "dense3_contrib_PROV-PROV_EXCL3":g["PROV"]-g["PROV_EXCL3"],"shadow_PROV-BASE":g["PROV"]-g["BASE_final"],
           "shadow_excl3_PROV_EXCL3-BASE":g["PROV_EXCL3"]-g["BASE_final"]}
    print(f"EXCL_DECOMP {bname} @0.5% segmed BASE={np.median(g['BASE_final']):.4f} PROV={np.median(g['PROV']):.4f} CONCORD={np.median(g['CONCORD_ONLY']):.4f} PROV_EXCL3={np.median(g['PROV_EXCL3']):.4f} | " +
          " ".join(f"{k}_med={np.median(v):+.4f}(pos{int((v>0).sum())}/30)" for k,v in parts.items()) +
          f" | logratio_PROV_EXCL3/CONCORD_med={np.median(np.log(g['PROV_EXCL3']/g['CONCORD_ONLY'])):+.4f} logratio_PROV/CONCORD_med={np.median(np.log(g['PROV']/g['CONCORD_ONLY'])):+.4f}")
for ci,c in enumerate(COSTS):
    a,bb=bounds["FULL"]
    d1=seg_ratio(curves_ex,ci,a,bb)-seg_ratio(res["CONCORD_ONLY"]["curves"],ci,a,bb)
    d2=seg_ratio(res["PROV"]["curves"],ci,a,bb)-seg_ratio(curves_ex,ci,a,bb)
    print(f"EXCL_FULL_COST cost={c}: FO_incl_excl3 med={np.median(d1):+.4f} pos={int((d1>0).sum())}/30 | dense3_contrib med={np.median(d2):+.4f} pos={int((d2>0).sum())}/30")
for c in CLASSES:
    s2=tr_ex[tr_ex.cls==c]
    if len(s2):
        ps=s2.groupby("seed").size().reindex(range(30),fill_value=0)
        print(f"EXCL_TRADES PROV_EXCL3 {c}: n/seed_med={np.median(ps):.0f} pooled={len(s2)} gross mean={s2.r.mean():+.4f} med={s2.r.median():+.4f} win={(s2.r>0).mean():.4f} net05mean={s2.r.mean()-0.005:+.4f}")
for label,mask in [("FULL",np.ones(len(wk_yr),bool)),("2026",wk_yr==2026)]:
    ts=[tstat(weekly_log(curves_ex[k,:,1])[mask]-ew_wk[mask]) for k in range(30)]
    dts=[tstat(weekly_log(curves_ex[k,:,1])[mask]-weekly_log(res["BASE_final"]["curves"][k,:,1])[mask]) for k in range(30)]
    print(f"EXCL_WEEKLY_T {label} PROV_EXCL3 vsEW @0.5%: weeks={int(mask.sum())} t_seedmed={np.median(ts):.3f} | PROV_EXCL3-BASE paired t_seedmed={np.median(dts):.3f}")
# why zero slot trades on dense days? trace free slots before entry under PROV (same rng sequence as run())
def trace_free(gate,trace_days,nsim=30):
    out={t:[] for t in trace_days}; picks={t:[] for t in trace_days}
    for k in range(nsim):
        rng=np.random.default_rng(k); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        for t in range(S,E+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E): hold[j]=-1
            if t in out: out[t].append(sum(1 for h in hold if h<0))
            if t<E and gate[t] and len(entry_cand[t]):
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in entry_cand[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    if t in picks: picks[t].append(len(pick))
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            if t in picks and len(picks[t])==k: picks[t].append(0)
    return out,picks
for gname,gate in [("PROV",prov),("BASE_final",above),("CONCORD_ONLY",above&prov)]:
    fr,pk=trace_free(gate,dense)
    for t in dense:
        print(f"DENSE_FREESLOT {gname} {days[t]}: free_before_entry per-seed min={min(fr[t])} med={np.median(fr[t]):.0f} max={max(fr[t])} seeds_free0={sum(1 for x in fr[t] if x==0)}/30 picks_total={sum(pk[t])}")
# entries in the 10 trading days before each dense day under PROV (slot-fill context)
for t in dense:
    win=[u for u in range(max(S,t-10),t)]
    print(f"DENSE_CONTEXT {days[t]} prior10d: " + " ".join(f"{days[u]}:{cls(u)}/cand{len(entry_cand[u])}" for u in win))
print("EXCL_NOTE dense3 chosen ex-post by candidate count (task-fixed top3, no threshold searched); PROV_EXCL3 uses named past dates, not executable, gate NOT changed; "
      "removing dense/bad days ex-post mechanically flatters FO stats -- read as accounting decomposition only")


# ---- 1586 dense-day 0-trade composition: slot occupancy / pick ordering / squeeze-out ----
# trace_full replicates run() rng sequence exactly (rng.choice only when free>0 and cl>free)
def trace_full(gate, trace_days, nsim=30):
    snap = {t: [] for t in trace_days}; fills = []; next_entry = {t: [] for t in trace_days}
    for k in range(nsim):
        rng = np.random.default_rng(k); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        for t in range(S, E+1):
            exits_today = 0
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    hold[j] = -1; exits_today += 1
            free_before = sum(1 for h in hold if h < 0)
            held_list = [(hold[j], ent[j], exd[j]) for j in range(8) if hold[j] >= 0]
            if t in snap:
                cand = list(entry_cand[t]) if t < E else []
                held_set = {h for h, _, _ in held_list}
                snap[t].append(dict(seed=k, free=free_before, exits=exits_today, held=held_list,
                                    cand=cand, overlap=[i for i in cand if i in held_set]))
            if t < E and gate[t] and len(entry_cand[t]):
                free = [j for j in range(8) if hold[j] < 0]
                pick = []
                if free:
                    held_set = {h for h in hold if h >= 0}
                    cl = [i for i in entry_cand[t] if i not in held_set]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                fills.append((k, t, free_before, len(entry_cand[t]), len(pick)))
                for td in trace_days:
                    if t > td and len(pick) > 0 and len(next_entry[td]) == k:
                        next_entry[td].append(t)
    return snap, fills, next_entry

dense_sorted = sorted(dense)
for gname, gate in [("PROV", prov), ("BASE_final", above), ("CONCORD_ONLY", above & prov)]:
    snap, fills, next_entry = trace_full(gate, dense_sorted)
    fill_df = pd.DataFrame(fills, columns=["seed", "t", "free_before", "cand", "picks"])
    for t in dense_sorted:
        ss = snap[t]; frees = np.array([x["free"] for x in ss]); exits = np.array([x["exits"] for x in ss])
        pk = fill_df[fill_df.t == t]
        picks_total = int(pk.picks.sum()) if len(pk) else 0
        cand_n = len(entry_cand[t]); overlaps = np.array([len(x["overlap"]) for x in ss])
        print(f"SLOT1586 {gname} {days[t]} cls={cls(t)} gate_open={bool(gate[t])} cand={cand_n} "
              f"free_before min={frees.min()} med={np.median(frees):.0f} max={frees.max()} seeds_free0={int((frees==0).sum())}/30 "
              f"exits_today_total={int(exits.sum())} seeds_exit>0={int((exits>0).sum())}/30 "
              f"picks_total={picks_total} squeezed_candseeds={cand_n*30-picks_total} "
              f"overlap_held_per_seed min={overlaps.min()} med={np.median(overlaps):.0f} max={overlaps.max()} mean={overlaps.mean():.2f}")
        held_all = [h for x in ss for h in x["held"]]
        if held_all:
            ent_counts = pd.Series([days[e] for _, e, _ in held_all]).value_counts().sort_index()
            cls_counts = pd.Series([cls(e) for _, e, _ in held_all]).value_counts()
            ages = np.array([t - e for _, e, _ in held_all]); to_exit = np.array([x - t for _, _, x in held_all])
            print(f"SLOT1586_OCC {gname} {days[t]}: occupied_slotseeds={len(held_all)}/240 "
                  f"entry_dates=" + ",".join(f"{d}:{int(n)}" for d, n in ent_counts.items()) +
                  " entry_cls=" + ",".join(f"{c}:{int(n)}" for c, n in cls_counts.items()) +
                  f" age_d mean={ages.mean():.2f} med={np.median(ages):.0f} min={ages.min()} max={ages.max()} "
                  f"days_to_sched_exit mean={to_exit.mean():.2f} med={np.median(to_exit):.0f} min={to_exit.min()} max={to_exit.max()}")
            exd_counts = pd.Series([days[x] for _, _, x in held_all]).value_counts().sort_index()
            print(f"SLOT1586_RELEASE {gname} {days[t]}: sched_exit_dates=" + ",".join(f"{d}:{int(n)}" for d, n in exd_counts.items()))
        ne = next_entry[t]
        if ne:
            print(f"SLOT1586_NEXTENTRY {gname} {days[t]}: seeds_with_later_entry={len(ne)}/30 next_entry_gap_d med={np.median([x-t for x in ne]):.0f} min={min(x-t for x in ne)} max={max(x-t for x in ne)} dates=" +
                  ",".join(f"{d}:{int(n)}" for d, n in pd.Series([days[x] for x in ne]).value_counts().sort_index().items()))
    for t in dense_sorted:
        win = list(range(max(S, t-15), t+1))
        parts = []
        for u in win:
            pk = fill_df[fill_df.t == u]
            if len(pk):
                parts.append(f"{days[u]}:{cls(u)}/cand{len(entry_cand[u])}/freeMed{np.median(pk.free_before):.0f}/seedsFree>0:{int((pk.free_before>0).sum())}/picks{int(pk.picks.sum())}")
            else:
                parts.append(f"{days[u]}:{cls(u)}/cand{len(entry_cand[u])}/no_fill_attempt")
        print(f"SLOT1586_FILL15 {gname} upto {days[t]}: " + " ".join(parts))

print("SLOT1586_ORDER pick_mechanism=rng.choice(cl,len(free),replace=False) uniform_random_no_feature_ranking; cl=candidates_excluding_currently_held; "
      "entry_cand_order=np.where_symbol_index_order; rng_called_only_if free>0 and len(cl)>free; on dense days free=0 all seeds (PROV) so rng never called and ordering irrelevant")
for t in dense_sorted:
    cand = entry_cand[t]; s2 = CR[CR.t == t]
    print(f"SLOT1586_SQUEEZED {days[t]}: cand={len(cand)} squeezed={len(cand)} cand_seeds={len(cand)*30} picks=0 "
          f"signal_day={days[t-1]} r20p_med={np.median(r20p[t-1, cand]):.4f} amtp_med={np.median(amtp[t-1, cand]):.4f} offp_med={np.median(offp[t-1, cand]):.4f} "
          f"fwd10 {rfmt(s2.r.values)}")
tot_cand = sum(len(entry_cand[t]) for t in dense_sorted)
print(f"SLOT1586_TOTAL dense3 cand={tot_cand} cand_seeds={tot_cand*30} PROV_picks=0 squeezed_share=1.0000 reason_no_free_slot_share=1.0000 (free=0 in 90/90 seed-days under PROV; BASE/CONCORD gate closed those days)")
print("SLOT1586_NOTE slot-seeds pooled over 30 seeds are overlapping paths, not independent n; occupancy is path-dependent (prior random picks), zero free slots is a realised-path result, not structural protection; diagnosis only, gate NOT changed")

print("TRIALS configs=5 diagnostic inherited from 1581 (BASE/PROV/CONCORD/UNION/PROV_EXCL3) + slot-trace decomposition on 3 named dense days x3 gates x30 seeds, no new params searched, no new rule, bins descriptive only) "
      "x 3 costs x 30 seeds; base rule from ~15,000 prior sets (item62/1525); gate NOT changed; diagnosis only")

# ---- 1591 full-sample no-free-slot squeeze-out composition: PROV vs BASE ----
# Candidate day (fill-attempt day) := gate open AND entry_cand[t]>0, t in [S,E).
# free_before := empty slots after that day's exits, before entry (1586 def).
# Fate per candidate-seed: picked / squeezed_no_free (free=0, not held) /
# squeezed_random (free>0, not held, rng did not pick) / held_excluded
# (already held; on free=0 days held candidates are counted held_excluded,
# the rest squeezed_no_free -- 1586 dense3: all 181 squeezed, overlap subset).
# Event return r = same 10d fwd as CR (T+1 close entry t, exit t+10 close,
# limit-down/suspension deferral). Pooled cand-seeds overlap across 30 seeds,
# NOT independent n; distinct candidate-day layer reported alongside.
print("SQUEEZE1591_DEF candidate_day=gate_open & cand>0; free_before=after exits before entry; fate in {picked,squeezed_no_free,squeezed_random,held_excluded}; diagnosis only, gate NOT changed, no new params")
ret_map = {}
for t in tt_all:
    for i in entry_cand[t]:
        x = min(t + Hd, E)
        while x < E and not (traded[x, i] and not dnS[x, i]): x += 1
        ret_map[(t, int(i))] = P[x, i] / P[t, i] - 1

def trace_all(gate, nsim=30):
    recs = []  # (seed,t,free,cand_n,picks_n,cls,yr)
    fates = []  # (seed,t,cls,yr,fate,r)
    for k in range(nsim):
        rng = np.random.default_rng(k); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    hold[j] = -1
            if t < E and gate[t] and len(entry_cand[t]):
                free = [j for j in range(8) if hold[j] < 0]
                held_set = {h for h in hold if h >= 0}
                cl = [int(i) for i in entry_cand[t] if i not in held_set]
                pick = []
                if free:
                    pick = [int(i) for i in (rng.choice(cl, len(free), replace=False) if len(cl) > len(free) else cl)]
                pick_set = set(pick)
                recs.append((k, t, len(free), len(entry_cand[t]), len(pick), cls(t), int(yr[t])))
                for i in entry_cand[t]:
                    i = int(i)
                    if i in held_set: fate = "held_excluded"
                    elif i in pick_set: fate = "picked"
                    elif len(free) == 0: fate = "squeezed_no_free"
                    else: fate = "squeezed_random"
                    fates.append((k, t, cls(t), int(yr[t]), fate, ret_map[(t, i)]))
                for j, i in zip(free, pick):
                    hold[j] = i; ent[j] = t; exd[j] = t + Hd
    return (pd.DataFrame(recs, columns=["seed","t","free","cand","picks","cls","yr"]),
            pd.DataFrame(fates, columns=["seed","t","cls","yr","fate","r"]))

for gname, gate in [("BASE_final", above), ("PROV", prov)]:
    R_, F_ = trace_all(gate)
    gate_days = [t for t in tt_all if gate[t]]
    cand_days = sorted(R_.t.unique())
    free0 = R_[R_.free == 0]
    per_day_free0share = (R_.free == 0).groupby(R_.t).mean()
    per_seed_free0share = (R_.free == 0).groupby(R_.seed).mean()
    print(f"SQUEEZE1591 {gname}: gate_open_days={len(gate_days)}/665 candidate_days={len(cand_days)} "
          f"gate_open_zero_cand_days={len(gate_days)-len(cand_days)} seed_days={len(R_)} "
          f"free0_seed_days={len(free0)} free0_share_seeddays={len(free0)/len(R_):.4f} "
          f"free0_share_of_gate_open_seeddays={len(free0)/(len(gate_days)*30):.4f} "
          f"days_all30_free0={int((per_day_free0share==1).sum())} ({(per_day_free0share==1).mean():.4f} of cand days) "
          f"days_any_free0={int((per_day_free0share>0).sum())} ({(per_day_free0share>0).mean():.4f}) "
          f"days_none_free0={int((per_day_free0share==0).sum())} "
          f"per_seed_free0_share med={per_seed_free0share.median():.4f} min={per_seed_free0share.min():.4f} max={per_seed_free0share.max():.4f}")
    print(f"SQUEEZE1591_FREEDIST {gname}: " + " ".join(
        f"free{f}:{int((R_.free==f).sum())}({(R_.free==f).mean():.4f})" for f in range(9)) +
        f" free_mean={R_.free.mean():.4f} free_med={R_.free.median():.0f}")
    print(f"SQUEEZE1591_CAND {gname}: cand_seeds={int(R_.cand.sum())} picks_pooled={int(R_.picks.sum())} "
          f"trades_pooled_check={len(res[gname]['tr'])} cand_on_free0_seeddays={int(free0.cand.sum())} "
          f"cand_share_on_free0={free0.cand.sum()/R_.cand.sum():.4f} "
          f"cand/day free0_mean={free0.cand.mean():.2f} free>0_mean={R_[R_.free>0].cand.mean():.2f} all_mean={R_.cand.mean():.2f} "
          f"cand/day_med free0={free0.cand.median():.0f} free>0={R_[R_.free>0].cand.median():.0f}")
    for fate in ("picked", "squeezed_no_free", "squeezed_random", "held_excluded"):
        s2 = F_[F_.fate == fate]
        if len(s2):
            print(f"SQUEEZE1591_FATE {gname} {fate}: cand_seeds={len(s2)} share={len(s2)/len(F_):.4f} "
                  f"days={s2.t.nunique()} {rfmt(s2.r.values)}")
        else:
            print(f"SQUEEZE1591_FATE {gname} {fate}: cand_seeds=0")
    # squeezed total (no_free+random) vs picked: day-composition, pick is random
    sq = F_[F_.fate.isin(["squeezed_no_free", "squeezed_random"])]
    print(f"SQUEEZE1591_SQUEEZED_ALL {gname}: cand_seeds={len(sq)} share={len(sq)/len(F_):.4f} {rfmt(sq.r.values)}")
    # by gate class and year: free0 share + fate returns
    for c in sorted(R_.cls.unique()):
        rc = R_[R_.cls == c]; fc = F_[F_.cls == c]
        print(f"SQUEEZE1591_CLS {gname} {c}: cand_days={rc.t.nunique()} seed_days={len(rc)} "
              f"free0_share={(rc.free==0).mean():.4f} cand_seeds={int(rc.cand.sum())} picks={int(rc.picks.sum())} " +
              " | ".join(f"{fate}:n{len(fc[fc.fate==fate])}/mean{fc[fc.fate==fate].r.mean():+.4f}" if len(fc[fc.fate==fate]) else f"{fate}:n0"
                         for fate in ("picked","squeezed_no_free","squeezed_random","held_excluded")))
    for y in (2024, 2025, 2026):
        ry = R_[R_.yr == y]; fy = F_[F_.yr == y]
        if len(ry):
            print(f"SQUEEZE1591_YR {gname} {y}: cand_days={ry.t.nunique()} seed_days={len(ry)} "
                  f"free0_share={(ry.free==0).mean():.4f} cand_seeds={int(ry.cand.sum())} picks={int(ry.picks.sum())} " +
                  " | ".join(f"{fate}:n{len(fy[fy.fate==fate])}/mean{fy[fy.fate==fate].r.mean():+.4f}" if len(fy[fy.fate==fate]) else f"{fate}:n0"
                             for fate in ("picked","squeezed_no_free","squeezed_random")))
    # distinct candidate-day layer: days where ALL seeds free0 (fully squeezed days)
    all0_days = [t for t in cand_days if per_day_free0share[t] == 1]
    any0_days = [t for t in cand_days if per_day_free0share[t] > 0]
    for lab, dl in [("all30_free0", all0_days), ("any_free0", any0_days),
                    ("never_free0", [t for t in cand_days if per_day_free0share[t] == 0])]:
        rs = np.array([ret_map[(t, int(i))] for t in dl for i in entry_cand[t]])
        dm = np.array([np.mean([ret_map[(t, int(i))] for i in entry_cand[t]]) for t in dl]) if dl else np.array([])
        if len(rs):
            print(f"SQUEEZE1591_DISTINCT {gname} {lab}: days={len(dl)} share_cand_days={len(dl)/len(cand_days):.4f} "
                  f"distinct_cand={len(rs)} cand/day_mean={len(rs)/len(dl):.2f} {rfmt(rs)} "
                  f"dayeq_mean={dm.mean():+.4f} dayeq_med={np.median(dm):+.4f} neg_days={(dm<0).mean():.4f}")
        else:
            print(f"SQUEEZE1591_DISTINCT {gname} {lab}: days=0")
    if gname == "PROV":
        d3 = R_[R_.t.isin(dense_set)]
        print(f"SQUEEZE1591_DENSE3_IN_FULL PROV: seed_days={len(d3)} free0={int((d3.free==0).sum())} "
              f"cand_seeds={int(d3.cand.sum())} picks={int(d3.picks.sum())} "
              f"share_of_PROV_free0_seeddays={len(d3)/max(len(free0),1):.4f} "
              f"share_of_PROV_cand_on_free0={d3.cand.sum()/max(free0.cand.sum(),1):.4f}")
print("SQUEEZE1591_NOTE picked vs squeezed return gap is day/timing composition only: pick is rng.choice uniform among non-held candidates, no feature ranking (1586); "
      "free0 is a realised occupancy path (prior random picks + 10d hold), not structural protection; pooled cand-seeds overlap, not independent n; gate NOT changed")
print("TRIALS1591 configs=2 gates (BASE/PROV) full-sample slot trace x30 seeds + inherited 1586/1581 diagnostic configs x3 costs x30 seeds; new params 0, no search, no new rule; base rule from ~15,000 prior sets (item62/1525)")
