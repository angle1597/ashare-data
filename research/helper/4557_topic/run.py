#!/usr/bin/env python3
"""4557 Market-cap bin attribution for frozen 62 rule (attribution only, no
bin-restricted portfolio, no change to frozen rule, formal_pass=0).

Frozen 62 engine as in 4541: mainboard incl panel delisted, PIT isST<0.5,
price>=3, nhist>=120, bad60=0, r20 pct>0.6 / amt20 pct<=0.2 / off60 pct<=0.2,
burst signal-day cand>20 skip, signal t-1 close, entry t close (sealed
limit-up excluded), exit t+10 close (limit-down defer), 8 slots, 30 seeds.
Costs 0.25/0.5/1% round-trip, weekly equal-weight t, two segments
2021-23/2024-26, PIT mainboard EW bench control.

Market cap definition (pre-registered, fixed bins in CNY 100m / yi):
  total_mktcap_yi = totalShare_PIT * close[signal_day=t-1] / 1e8
  totalShare from fin_bs.csv.gz (baostock query_profit_data, unit = shares,
  verified by magnitude: 601398=3.564e11, 600519=1.250e9), PIT = latest
  row with pubDate <= signal day; missing -> UNKNOWN bin, no imputation.
  Bins: <30, 30-50, 50-100, 100-300, >=300 (yi). Float mktcap (liqaShare,
  same PIT/price) reported as same-bin robustness only.
Attribution layers: elig stock-days, entry candidates (forward t->t+10,
limit-down defer), pooled closed legs (30 seeds). No new strategy trial.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4557 topic=mktcap_bin_attribution_62 date=2026-12-15 trials_new_strategy=0 descriptive_bins=5 formal_pass=0")
print("PREREG bins_yi=[<30,30-50,50-100,100-300,>=300] mktcap=totalShare_PIT(pubDate<=signal_t-1)*close[t-1]/1e8 unit_totalShare=shares(baostock, magnitude-verified) missing=UNKNOWN_no_impute attribution_only=1 no_bin_portfolio=1")

# ---- frozen engine panel (4541) ----
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"FUNNEL mainboard_syms={int(main.sum())} nonmain_syms={int((~main).sum())} (panel incl delisted, point-in-time isST)")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW hist {days[s]}..{days[e]} days={L_} seg_split={days[t23]}")

# ---- PIT totalShare / liqaShare matrices from fin_bs ----
fin=pd.read_csv(W/"18w-work/data/fin_bs.csv.gz", usecols=["code","pubDate","statDate","totalShare","liqaShare"])
fin["sym"]=fin["code"].str.replace(".","",regex=False)
print(f"FIN rows={len(fin)} codes={fin['sym'].nunique()} pubDate {fin['pubDate'].min()}..{fin['pubDate'].max()} statDate_max={fin['statDate'].max()} "
      f"totalShare_finite={fin['totalShare'].notna().mean():.4f} liqaShare_finite={fin['liqaShare'].notna().mean():.4f}")
for code in ("sh601398","sh600519"):
    r=fin[fin.sym==code].sort_values("pubDate").iloc[-1]
    print(f"FIN_UNIT_CHECK {code} latest_pub={r.pubDate} totalShare={r.totalShare:.4e} liqaShare={r.liqaShare:.4e} (shares magnitude)")
sym_idx={x:i for i,x in enumerate(syms)}
day_arr=np.array(days)
TS=np.full((T,N),np.nan); LQ=np.full((T,N),np.nan)
matched=0
for sym,g in fin.sort_values("pubDate").groupby("sym"):
    if sym not in sym_idx: continue
    matched+=1; j=sym_idx[sym]
    # latest row with pubDate <= day: searchsorted on pubDates
    k=np.searchsorted(g["pubDate"].values, day_arr, side="right")-1
    ok=k>=0
    TS[ok,j]=g["totalShare"].values[k[ok]]
    LQ[ok,j]=g["liqaShare"].values[k[ok]]
print(f"FIN matched_syms={matched} panel_syms={N} unmatched_panel={N-matched}")
MCAP=TS*Cf/1e8      # yi CNY, signal-day close
FCAP=LQ*Cf/1e8
EDGES=[0,30,50,100,300,np.inf]; LABELS=["<30","30-50","50-100","100-300",">=300"]
def binof(x):
    if not np.isfinite(x): return 5
    return int(np.searchsorted(EDGES[1:-1],x,side="right"))
BIN=np.full((T,N),5,dtype=int)
fin_m=np.isfinite(MCAP)
BIN[fin_m]=np.searchsorted(np.array(EDGES[1:-1]),MCAP[fin_m],side="right")
FBIN=np.full((T,N),5,dtype=int); fin_f=np.isfinite(FCAP)
FBIN[fin_f]=np.searchsorted(np.array(EDGES[1:-1]),FCAP[fin_f],side="right")

# bench PIT EW
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
bench_nav=np.cumprod(1+r_b[s:e+1])
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
print(f"BENCH gross_term={bench_nav[-1]:.4f} seg1={bench_nav[t23-s]:.4f} seg2={bench_nav[-1]/bench_nav[t23-s]:.4f} "
      f"dd={np.min(bench_nav/np.maximum.accumulate(bench_nav)-1):.4f} week_t={tstat(np.diff(np.log(bench_nav[wk_endk]))):.3f} weeks={len(wk_endk)-1}")

elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}; burst_days=0; sealed_excl=0; cand_pre_seal=0
for t in range(s,e):
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    cand_pre_seal+=len(pre); sealed_excl+=int(luS[t,pre].sum()) if len(pre) else 0
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"FUNNEL burst_skip_days={burst_days} cand_days={len(cv)} cand_total={sum(len(v) for v in cv.values())} "
      f"cand_pre_seal={cand_pre_seal} sealed_lu_excluded={sealed_excl} sealed_frac={sealed_excl/max(cand_pre_seal,1):.4f}")

# elig-layer bin shares (signal days s-1..e-1)
el=elig[s-1:e]; bn=BIN[s-1:e]
print(f"ELIG stockdays={int(el.sum())} mktcap_known_share={float((bn[el]<5).mean()):.4f}")
for b in range(6):
    lab=LABELS[b] if b<5 else "UNKNOWN"
    print(f"ELIG_BIN bin={lab} n={int((el&(bn==b)).sum())} share={float((el&(bn==b)).sum()/el.sum()):.4f}")

# ---- candidates with forward return (entry t close -> t+10 close, dn defer) ----
cands=[]
for t,ii in cv.items():
    for i in ii:
        x=min(t+10,e)
        while x<e and not (traded[x,i] and not dnS[x,i]): x+=1
        gross=float(P[x,i]/P[t,i])
        bench_fwd=float(bench_nav[min(x,e)-s]/bench_nav[t-s])
        cands.append(dict(entry_t=t,exit_t=x,stock=int(i),sym=syms[i],bin=int(BIN[t-1,i]),fbin=int(FBIN[t-1,i]),
                          mcap=float(MCAP[t-1,i]),fcap=float(FCAP[t-1,i]),price=float(Cf[t-1,i]),
                          amt20=float(amt20[t-1,i]),r20=float(r20[t-1,i]),off60=float(off60[t-1,i]),
                          gross=gross,bench_fwd=bench_fwd,trunc=int(x>=e and t+10>e)))
print(f"CAND n={len(cands)} mktcap_known={sum(c['bin']<5 for c in cands)} unknown={sum(c['bin']==5 for c in cands)} "
      f"float_known={sum(c['fbin']<5 for c in cands)} trunc_exit={sum(c['trunc'] for c in cands)} "
      f"uniq_stocks={len(set(c['stock'] for c in cands))}")
mc=np.array([c['mcap'] for c in cands if np.isfinite(c['mcap'])])
print(f"CAND_MCAP_YI p10={np.percentile(mc,10):.1f} p25={np.percentile(mc,25):.1f} med={np.median(mc):.1f} p75={np.percentile(mc,75):.1f} p90={np.percentile(mc,90):.1f} min={mc.min():.1f} max={mc.max():.1f}")
fc=np.array([c['fcap'] for c in cands if np.isfinite(c['fcap'])])
print(f"CAND_FCAP_YI med={np.median(fc):.1f} p25={np.percentile(fc,25):.1f} p75={np.percentile(fc,75):.1f} "
      f"bin_agree_share={np.mean([c['bin']==c['fbin'] for c in cands if c['bin']<5 and c['fbin']<5]):.4f}")
# spearman log mcap vs net
from scipy.stats import spearmanr
sel=[c for c in cands if np.isfinite(c['mcap'])]
sp=spearmanr(np.log([c['mcap'] for c in sel]),[c['gross']-0.005 for c in sel])
print(f"SPEARMAN log_mcap_vs_cand_net05 rho={sp.statistic:.4f} p={sp.pvalue:.4g} n={len(sel)} (pooled, overlapping, descriptive)")

def wk_key(t): return datetime.date.fromisoformat(days[t]).isocalendar()[:2]
all_wk={}
for c in cands: all_wk.setdefault(wk_key(c['entry_t']),[]).append(c['gross']-0.005)
all_wk_mean={k:float(np.mean(v)) for k,v in all_wk.items()}

def bin_stats(rows,label):
    if not rows:
        print(f"BIN {label} n=0"); return
    g=np.array([c['gross'] for c in rows]); bf=np.array([c['bench_fwd'] for c in rows])
    out=[f"BIN {label} n={len(rows)} share={len(rows)/len(cands):.4f} uniq={len(set(c['stock'] for c in rows))}"]
    for cost in (0.0025,0.005,0.01):
        net=g-cost
        out.append(f"net{cost*100:g}_mean={net.mean()-1:+.4f} win={(net>1).mean():.4f}")
    net=g-0.005
    out.append(f"net05_med={np.median(net)-1:+.4f} p10={np.percentile(net,10)-1:+.4f} p90={np.percentile(net,90)-1:+.4f}")
    out.append(f"bench_fwd_mean={bf.mean()-1:+.4f} excess05_mean={net.mean()-bf.mean():+.4f}")
    for seg,(a,b) in enumerate([(s,t23),(t23+1,e)],1):
        r2=[c for c in rows if a<=c['entry_t']<=b]
        out.append(f"seg{seg}_n={len(r2)} seg{seg}_net05={np.mean([c['gross'] for c in r2])-0.005-1:+.4f}" if r2 else f"seg{seg}_n=0")
    wk={}
    for c in rows: wk.setdefault(wk_key(c['entry_t']),[]).append(c['gross']-0.005)
    wm=np.array([np.mean(v) for v in wk.values()])
    diff=np.array([np.mean(v)-all_wk_mean[k] for k,v in wk.items()])
    out.append(f"weeks={len(wm)} week_ew_net05_mean={wm.mean()-1:+.4f} week_t={tstat(wm-1):.3f} week_diff_vs_allcand_t={tstat(diff):.3f}")
    out.append(f"med_mcap={np.median([c['mcap'] for c in rows if np.isfinite(c['mcap'])]):.1f}" if any(np.isfinite(c['mcap']) for c in rows) else "med_mcap=NA")
    out.append(f"med_price={np.median([c['price'] for c in rows]):.2f} med_amt20={np.median([c['amt20'] for c in rows]):.3e} "
               f"med_r20={np.median([c['r20'] for c in rows]):+.4f} med_off60={np.median([c['off60'] for c in rows]):+.4f}")
    tot=sum(c['gross']-0.005-1 for c in cands)
    out.append(f"sum_net05_share={sum(c['gross']-0.005-1 for c in rows)/tot:.4f}" if tot!=0 else "sum_net05_share=NA")
    print(" ".join(out))

for b in range(6):
    bin_stats([c for c in cands if c['bin']==b], LABELS[b] if b<5 else "UNKNOWN")
bin_stats(cands,"ALL")
print("-- float mktcap same bins (robustness, candidate layer) --")
for b in range(6):
    bin_stats([c for c in cands if c['fbin']==b], "F_"+(LABELS[b] if b<5 else "UNKNOWN"))
print("-- yearly candidate net05 by bin (n / mean) --")
for yr in range(2021,2027):
    cells=[]
    for b in range(5):
        r2=[c for c in cands if c['bin']==b and days[c['entry_t']][:4]==str(yr)]
        cells.append(f"{LABELS[b]}:{len(r2)}/{np.mean([c['gross'] for c in r2])-0.005-1:+.4f}" if r2 else f"{LABELS[b]}:0/NA")
    r2=[c for c in cands if days[c['entry_t']][:4]==str(yr)]
    print(f"YEAR {yr} n={len(r2)} net05={np.mean([c['gross'] for c in r2])-0.005-1:+.4f} "+" ".join(cells))

# ---- frozen portfolio baseline + pooled legs by bin ----
bin_map={(c['entry_t'],c['stock']):c['bin'] for c in cands}
def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost)
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; leg_list.append(lg)
                open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,stock=int(i),entry_t=t,bin=bin_map.get((t,int(i)),5))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); leg_list.append(lg)
    return eq,leg_list
all_legs=None
for cost in (0.0025,0.005,0.01):
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
    wk=np.diff(np.log(med[wk_endk])); bwk=np.diff(np.log(bench_nav[wk_endk]))
    print(f"BASE cost={cost:.4f} term_med={med[-1]:.4f} term_p10={np.percentile(eqs[:,-1],10):.4f} term_p90={np.percentile(eqs[:,-1],90):.4f} "
          f"dd_med={np.min(med/np.maximum.accumulate(med)-1):.4f} seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} "
          f"week_t={tstat(wk):.3f} excess_week_t_vs_bench_gross={tstat(wk-bwk):.3f} weeks={len(wk)}")
    if cost==0.005: all_legs=[lg for q in rr for lg in q[1]]
closed=[lg for lg in all_legs if lg['exit_t']<=e]
print(f"LEGS pooled={len(all_legs)} closed={len(closed)} open_at_end={len(all_legs)-len(closed)}")
tot_leg=sum(lg['gross']-0.005-1 for lg in closed)
for b in range(6):
    rows=[lg for lg in closed if lg['bin']==b]; lab=LABELS[b] if b<5 else "UNKNOWN"
    if not rows: print(f"LEG_BIN {lab} n=0"); continue
    g=np.array([lg['gross'] for lg in rows])
    seg=[]
    for a,bb in [(s,t23),(t23+1,e)]:
        r2=[lg for lg in rows if a<=lg['entry_t']<=bb]
        seg.append(f"{len(r2)}/{np.mean([x['gross'] for x in r2])-0.005-1:+.4f}" if r2 else "0/NA")
    print(f"LEG_BIN {lab} n={len(rows)} share={len(rows)/len(closed):.4f} uniq={len(set(lg['stock'] for lg in rows))} "
          f"net025_mean={g.mean()-0.0025-1:+.4f} net05_mean={g.mean()-0.005-1:+.4f} net1_mean={g.mean()-0.01-1:+.4f} "
          f"net05_med={np.median(g)-0.005-1:+.4f} win05={(g-0.005>1).mean():.4f} seg1_n/mean={seg[0]} seg2_n/mean={seg[1]} "
          f"sum_net05_share={sum(lg['gross']-0.005-1 for lg in rows)/tot_leg:.4f}")
g=np.array([lg['gross'] for lg in closed])
print(f"LEG_BIN ALL n={len(closed)} net05_mean={g.mean()-0.005-1:+.4f} win05={(g-0.005>1).mean():.4f}")
print("NOTE attribution only: bins are ex-post descriptive cuts of frozen-rule candidates/legs; no bin filter adopted, "
      "frozen 62 unchanged, paper 0/30; candidate forwards overlap in time and pooled legs repeat across seeds (not independent); "
      "totalShare PIT by pubDate but share count is report-period value (statDate), intra-period share changes unverified; slippage unverified, no true OOS")
print("formal_pass=0")
