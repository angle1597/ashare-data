#!/usr/bin/env python3
"""396: W4 rolling OOS sensitivity: training window x selection objective,
with concatenated (stitched) equity curve. Increment over 379 (3y window,
terminal objective only, 0.9523 vs fixed 1.4020):
  windows  : 2y / 3y(379) / expanding(all years from 2021)
  objectives: TERM = median sequential terminal @0.5% (379)
              EVENTMEAN = mean net event return over ALL train signals
                          (gross-0.5%, equal-weight, overlapping, non-sequential)
              SHARPE = mean(net event)/std(net event) per event (no sqrt(n))
  = 9 arms. Primary comparison: common test segment 2024-2026 (2026 partial),
  per-year selected params stitched sequentially, vs fixed original params.
  Secondary: extended 2023-2026 stitch for 2y/expanding (2023 fold train
  2021-22, identical for both) vs fixed orig same years.
  Curve data: monthly NAV snapshots (median-terminal draw @0.5%, cash when
  flat, NAV steps at exit close) for all 9 arms + fixed orig + EW bench;
  per-fold segment NAV for median draw; full per-trade stitch table for the
  primary arm (3y/TERM, replicates 379 seeds exactly).
W4 base/grid/eligibility frozen as 379: band3 x rp60[0.3,0.5,0.7] x lag[1,2]
=18 combos, eligibility train filled-median>=20 (same absolute gate all
windows, to isolate window/objective), tie-break closer to original.
Selection uses ONLY years before test year (PIT). Panel 2020-09-28 start,
entry from 2021-01-04. Paper only. Honesty: grid/objectives/windows chosen
after seeing 379 result -> sensitivity/robustness check, NOT pristine OOS;
best-of-9 arms must not be cherry-picked (trials counted)."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
NSIM_SEL=int(os.environ.get("NSIM_SEL","2000")); NSIM=int(os.environ.get("NSIM","5000"))
COSTS=np.array([0.0025,0.005,0.01]); CLAB=["0.25%","0.5%","1%"]
BANDS=[(0.95,0.96,True,False,"0.95-0.96"),(0.96,0.97,True,True,"0.96-0.97orig"),(0.97,0.98,False,True,"0.97-0.98")]
RPS=[0.3,0.5,0.7]; LAGS=[1,2]
COMBOS=[(bi,rp,lag) for bi in range(3) for rp in RPS for lag in LAGS]
ORIG=(1,0.5,1)
def lab(c): return f"band{BANDS[c[0]][4]}|rp{c[1]}|en+{c[2]}"
print("GRID_FROZEN band3=[0.95,0.96)/[0.96,0.97]orig/(0.97,0.98] rp60=[0.3,0.5orig,0.7] lag=[en+1orig,en+2] combos=18 (same as 379)")
print("ARMS_FROZEN windows=[2y,3y,expanding] objectives=[TERM,EVENTMEAN,SHARPE] arms=9 primary_test=2024-2026common secondary_ext=2023-2026(2y/exp only)")
print("OBJECTIVES TERM=median seq terminal@0.5% EVENTMEAN=mean(gross-0.005) all train signals SHARPE=mean(net)/std(net) per event; elig filled_med>=20 all arms; tie=closer to orig")
print(f"MANIFEST nsim_sel={NSIM_SEL} nsim_test={NSIM} trials=18 combos x9 arms x3 folds=486 selection evals (144 unique window-combo train sims +2023 fold 18) +9 concat arms +fixed orig; do NOT cherry-pick best arm")
print("SEEDS train: 3y windows reuse 379 seeds (379000+fold*100+combo) for exact replication; other windows 396000+win_id*100+combo; concat 3yTERM=379600 fixed=379601 others 396600+arm_idx ext 396700+")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); T,N=C.shape; di={x:i for i,x in enumerate(days)}
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept=panel_as_given(no-price/limit-down exit deferred, no valid exit dropped)")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25); LU=valid&(R>=0.095)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} PIT: signal uses t-1/t-2 only, isST at t-1, rp60 to t-1; selection uses only pre-test years; T+1 exit en+lag close")
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy(); L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_orig"],0)
def build(combo,funnel=False):
    bi,rp_max,lag=combo; lo,hi,lo_inc,hi_inc,_=BANDS[bi]; sig={}
    for t in range(max(2,s0),e0):
        a=LU[t-1]
        if funnel: stages["lu_prev"]+=int(a.sum())
        a=a&~LU[t-2]
        if funnel: stages["no_lu_prev2"]+=int(a.sum())
        a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
        if funnel: stages["main_valid_nonST_price3"]+=int(a.sum())
        a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=rp_max)
        if funnel: stages["rp60_le05"]+=int(a.sum())
        cand=np.where(a)[0]
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]
            keep=cand[((op>=lo) if lo_inc else (op>lo))&((op<=hi) if hi_inc else (op<hi))]
            if funnel: stages["open_band_orig"]+=int(len(keep))
            if len(keep): sig[t]=keep.astype(int)
    return sig
def prep(cand_by_day,exit_lag):
    out={}
    for en,idx in cand_by_day.items():
        idx=np.asarray(idx,dtype=int); x=np.full(len(idx),en+exit_lag,dtype=int)
        for _ in range(T):
            xc=np.minimum(x,T-1)
            bad=(x<T)&(~np.isfinite(C[xc,idx])|(valid[xc,idx]&(R[xc,idx]<=-0.095)))
            if not bad.any(): break
            x=np.where(bad,x+1,x)
        ok=(x<T)&np.isfinite(C[np.minimum(x,T-1),idx])&(x>en); xc=np.minimum(x,T-1)
        r=np.where(ok,C[xc,idx]/O[en,idx]-1,0.0); p=O[en,idx]
        sh=np.where(np.isfinite(p)&(p>0),(10000.0//(np.where(p>0,p,np.nan)*100))*100,0)
        f=np.where(sh>0,sh*p/10000.0,0.0); out[en]=(x,r,f,ok)
    return out
SIG={}; PREP={}
for c in COMBOS:
    SIG[c]=build(c,funnel=(c==ORIG)); PREP[c]=prep(SIG[c],c[2])
print("FUNNEL_ORIG "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signal_days={len(SIG[ORIG])}")
for c in COMBOS:
    per={y:sum(len(SIG[c][t]) for t in SIG[c] if yrs[t]==y) for y in range(2021,2027)}
    inv=sum(int((~v[3]).sum()) for v in PREP[c].values())
    print(f"COMBO {lab(c)} signals={sum(per.values())} by_year={per} days={len(SIG[c])} no_valid_exit={inv}")
# event gross returns per combo per year (all signals, ok exits)
EVY={c:{y:[] for y in range(2021,2027)} for c in COMBOS}
for c in COMBOS:
    for en in sorted(SIG[c]):
        x,r,f,ok=PREP[c][en]
        EVY[c][int(yrs[en])].extend(r[ok].tolist())
for c in COMBOS:
    for y in EVY[c]: EVY[c][y]=np.array(EVY[c][y])
# EW bench + weeks (primary OOS 2024..e0)
elig=np.zeros_like(valid); elig[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig.sum(axis=1); ew_r=np.where(cnt>0,np.where(elig,R,0).sum(axis=1)/np.maximum(cnt,1),0.0); ew_r[0]=0
oos0=min(i for i in range(T) if yrs[i]==2024)
wk_key={}
for t in range(oos0,e0+1):
    y,m,dd=map(int,days[t].split("-")); wk_key[t]=date(y,m,dd).isocalendar()[:2]
weeks=sorted(set(wk_key.values())); wk_idx={k:i for i,k in enumerate(weeks)}
ew_wk=np.zeros(len(weeks))
for t in range(oos0,e0+1): ew_wk[wk_idx[wk_key[t]]]+=math.log1p(ew_r[t])
def ew_stats(a,b):
    term=float(np.prod(1+ew_r[a:b+1])); eq=np.cumprod(1+ew_r[a:b+1])
    return term,float((eq/np.maximum.accumulate(eq)-1).min())
ew_term,ew_mdd=ew_stats(oos0,e0)
print(f"BENCH_EW_OOS2024-26 terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)} window={days[oos0]}..{days[e0]}")
for y in (2023,2024,2025,2026):
    a=min(i for i in range(T) if yrs[i]==y); b=max(i for i in range(e0+1) if yrs[i]==y)
    print(f"BENCH_EW_YEAR {y} terminal={ew_stats(a,b)[0]:.4f}")
def simulate(day_items,seed,n,weekly=False,record_draw=None):
    rng=np.random.default_rng(seed)
    free=np.full(n,day_items[0][0] if day_items else s0,dtype=int)
    logterm=np.zeros((n,3)); eq=np.ones((n,3)); peak=np.ones((n,3)); mdd=np.zeros((n,3)); ntr=np.zeros(n,dtype=int)
    wk=np.zeros((n,len(weeks))) if weekly else None
    filled_wk=np.zeros((n,len(weeks)),dtype=bool) if weekly else None
    trades=[]  # for record_draw: (en, sym_idx, exit_t, gross, fill_frac)
    for en,idx,pr in day_items:
        if len(idx)==0: continue
        x,r,f,ok=pr; j=rng.integers(len(idx),size=n)
        active=(en>=free)&ok[j]
        if not active.any(): continue
        if record_draw is not None and active[record_draw] and f[j[record_draw]]>0:
            k=j[record_draw]; trades.append((en,int(idx[k]),int(x[k]),float(r[k]),float(f[k])))
        free=np.where(active,x[j]+1,free); rec=active&(f[j]>0)
        if rec.any():
            fac=np.where(rec[:,None],1+f[j][:,None]*(r[j][:,None]-COSTS[None,:]),1.0)
            logterm+=np.log(fac); eq*=fac; peak=np.maximum(peak,eq); mdd=np.minimum(mdd,eq/peak-1); ntr+=rec
            if weekly and en in wk_key:
                wk[:,wk_idx[wk_key[en]]]+=np.log(fac[:,1]); filled_wk[rec,wk_idx[wk_key[en]]]=True
    return dict(term=np.exp(logterm),mdd=mdd,ntr=ntr,wk=wk,
                filled_wk=filled_wk.sum(axis=1) if weekly else None,trades=trades)
def items(combo,yset):
    return [(t,SIG[combo][t],PREP[combo][t]) for t in sorted(SIG[combo]) if yrs[t] in yset]
def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"
def dist_to_orig(c): return abs(c[0]-1)+abs(RPS.index(c[1])-1)+abs(c[2]-1)
# ---- training windows ----
def train_years(window,test_y):
    if window=="2y": return list(range(test_y-2,test_y))
    if window=="3y": return list(range(test_y-3,test_y))
    return list(range(2021,test_y))  # expanding
WINDOWS=["2y","3y","exp"]; OBJECTIVES=["TERM","EVENTMEAN","SHARPE"]
TEST_YEARS=[2024,2025,2026]
# unique train windows needed (incl 2023 fold: 2021-22)
uniq={}
for w in WINDOWS:
    for ty in TEST_YEARS+[2023]:
        if ty==2023 and w=="3y": continue
        uniq[tuple(train_years(w,ty))]=None
uniq=sorted(uniq)
print(f"TRAIN_WINDOWS_UNIQUE {uniq}")
# train sims + event stats per (window_years, combo); seed: 3y windows as 379
train_stats={}  # (years_tuple, combo) -> dict
for wi,yt in enumerate(uniq):
    is_3y = len(yt)==3 and yt[0]>=2021 and yt[-1]-yt[0]==2 and (yt[-1]+1) in TEST_YEARS and yt==tuple(train_years("3y",yt[-1]+1))
    for ci,c in enumerate(COMBOS):
        seed=(379000+(yt[-1]+1-2024)*100+ci) if is_3y else (396000+wi*100+ci)
        o=simulate(items(c,set(yt)),seed,NSIM_SEL)
        ev=np.concatenate([EVY[c][y] for y in yt]) if sum(len(EVY[c][y]) for y in yt) else np.array([])
        net=ev-0.005
        train_stats[(yt,c)]=dict(
            TERM=float(np.median(o['term'][:,1])),
            EVENTMEAN=float(net.mean()) if len(net) else -9,
            SHARPE=float(net.mean()/net.std(ddof=1)) if len(net)>1 and net.std(ddof=1)>0 else -9,
            ntr_med=float(np.median(o['ntr'])), n_ev=int(len(ev)),
            ev_mean_gross=float(ev.mean()) if len(ev) else float('nan'),
            ev_std=float(ev.std(ddof=1)) if len(ev)>1 else float('nan'))
    print(f"TRAIN_DONE years={yt} seed_base={'379' if is_3y else 396000+wi*100}")
# ---- selection per arm per fold ----
selected={}  # (window,obj,test_y)->combo
for w in WINDOWS:
    for obj in OBJECTIVES:
        for ty in TEST_YEARS+([2023] if w!="3y" else []):
            yt=tuple(train_years(w,ty))
            rows=[(c,train_stats[(yt,c)]) for c in COMBOS]
            elig_rows=[(c,s) for c,s in rows if s['ntr_med']>=20]
            ranked=sorted(elig_rows,key=lambda cs:(-cs[1][obj],dist_to_orig(cs[0])))
            sel,ss=ranked[0]; selected[(w,obj,ty)]=sel
            orig_s=train_stats[(yt,ORIG)]
            orig_rank=1+sum(1 for c,s in elig_rows if s[obj]>orig_s[obj])
            print(f"SELECT arm={w}/{obj} test={ty} train={list(yt)} sel={lab(sel)} obj_val={ss[obj]:.4f} "
                  f"train_ntr_med={ss['ntr_med']:.0f} train_n_ev={ss['n_ev']} train_TERM={ss['TERM']:.4f} "
                  f"train_EVENTMEAN={ss['EVENTMEAN']:+.4f} train_SHARPE={ss['SHARPE']:+.4f} | "
                  f"runnerup={lab(ranked[1][0])}({ranked[1][1][obj]:.4f}) orig_obj={orig_s[obj]:.4f} orig_rank={orig_rank}/{len(elig_rows)} inelig={len(rows)-len(elig_rows)}")
# ---- concatenated arms, primary 2024-2026 ----
def concat_items(sel_map,ys):
    it=[]
    for y in ys: it+=items(sel_map[y],{y})
    return sorted(it,key=lambda z:z[0])
arms={}  # name -> (items, seed, sel_map)
ai=0
for w in WINDOWS:
    for obj in OBJECTIVES:
        name=f"{w}/{obj}"
        sel_map={y:selected[(w,obj,y)] for y in TEST_YEARS}
        seed=379600 if name=="3y/TERM" else 396600+ai
        arms[name]=(concat_items(sel_map,TEST_YEARS),seed,sel_map); ai+=1
arms["FIXED_ORIG"]=(items(ORIG,set(TEST_YEARS)),379601,{y:ORIG for y in TEST_YEARS})
res={}; med_trades={}
for name,(it,seed,sel_map) in arms.items():
    o=simulate(it,seed,NSIM,weekly=True); res[name]=o
    mi=int(np.argsort(o['term'][:,1])[NSIM//2])
    o2=simulate(it,seed,NSIM,record_draw=mi)  # same seed/draws -> median path trades
    assert abs(o2['term'][mi,1]-o['term'][mi,1])<1e-12
    med_trades[name]=o2['trades']
    diff=o['wk']-ew_wk[None,:]; ts=diff.mean(1)/(diff.std(1,ddof=1)/math.sqrt(len(weeks)))
    print(f"CONCAT {name} sel={[lab(sel_map[y]) for y in TEST_YEARS]} ntr_med={np.median(o['ntr']):.0f} "
          f"filled_weeks_med={np.median(o['filled_wk']):.0f}/{len(weeks)} "
          +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])} share>1={np.mean(o['term'][:,i]>1):.3f}" for i in range(3))
          +f" MDDmed05={np.median(o['mdd'][:,1]):.4f} MDDp10_05={np.percentile(o['mdd'][:,1],10):.4f} "
          f"weekly_t_vs_EW_med={np.median(ts):.2f} med_draw_term05={o['term'][mi,1]:.4f} med_draw_ntr={len(o2['trades'])}")
# per-fold independent test-year stats per arm (0.5%)
for name,(it,seed,sel_map) in arms.items():
    parts=[]
    for y in TEST_YEARS:
        o=simulate(items(sel_map[y],{y}),396800+y,NSIM)
        parts.append(f"{y}:med={np.median(o['term'][:,1]):.4f}(p10={np.percentile(o['term'][:,1],10):.4f},ntr={np.median(o['ntr']):.0f},sig={sum(len(SIG[sel_map[y]][t]) for t in SIG[sel_map[y]] if yrs[t]==y)})")
    print(f"PERFOLD {name} "+" ".join(parts))
# event layer per arm (selected signal pool, test years)
for name,(it,seed,sel_map) in arms.items():
    ev=np.concatenate([EVY[sel_map[y]][y] for y in TEST_YEARS])
    print(f"EVENT_OOS {name} n={len(ev)} mean={ev.mean():+.4f} median={np.median(ev):+.4f} win={np.mean(ev>0):.3f} "
          f"t={ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev))):.2f} net05_mean={ev.mean()-0.005:+.4f}")
# ---- stitched curve: monthly NAV snapshots, median draw @0.5% ----
# NAV steps at exit close; cash (flat) otherwise. Month-end = last trading day <= month end in OOS window.
month_ends=[]
for t in range(oos0,e0+1):
    if t==e0 or days[t][:7]!=days[t+1][:7]: month_ends.append(t)
def nav_series(trades):
    # returns dict t->NAV after exits on/before t
    evs=sorted((x,1+f*(r-0.005)) for en,i,x,r,f in trades)
    out={}; nav=1.0; k=0
    for t in month_ends:
        while k<len(evs) and evs[k][0]<=t: nav*=evs[k][1]; k+=1
        out[t]=nav
    return out
navs={name:nav_series(med_trades[name]) for name in arms}
ew_nav={}; nav=1.0; prev=oos0
# EW NAV from oos0 (2024-01-02) compounding daily ew_r
ew_cum=np.cumprod(1+ew_r[oos0:e0+1])
for t in month_ends: ew_nav[t]=float(ew_cum[t-oos0])
names=list(arms)
print("CURVE_MONTHLY_NAV median_draw@0.5% cols="+" ".join(names)+" EW")
for t in month_ends:
    print(f"NAV {days[t]} "+" ".join(f"{navs[n][t]:.4f}" for n in names)+f" {ew_nav[t]:.4f}")
# per-fold segment NAV (median draw): NAV at fold start (prev year-end) -> fold end
for name in names:
    tr=sorted(med_trades[name],key=lambda z:z[2]); nav=1.0; segs=[]
    for y in TEST_YEARS:
        start=nav; n=0
        for en,i,x,r,f in tr:
            if int(days[en][:4])==y: nav*=1+f*(r-0.005); n+=1
        segs.append(f"{y}:{start:.4f}->{nav:.4f}(x{nav/start:.4f},ntr={n})")
    print(f"SEGMENT_NAV {name} "+" ".join(segs)+f" final={nav:.4f}")
# full per-trade stitch table, primary arm 3y/TERM median draw
print("STITCH_TRADES arm=3y/TERM median_draw cost=0.5% (entry sym exit gross fill_frac factor cumNAV combo_of_entry_year)")
sel_map=arms["3y/TERM"][2]; nav=1.0
for en,i,x,r,f in sorted(med_trades["3y/TERM"],key=lambda z:z[0]):
    fac=1+f*(r-0.005); nav*=fac
    print(f"TRADE entry={days[en]} sym={syms[i]} exit={days[x]} gross={r:+.4f} fill={f:.4f} factor={fac:.4f} cumNAV={nav:.4f} combo={lab(sel_map[int(days[en][:4])])}")
# best/worst of that median path
tr=med_trades["3y/TERM"]
for tag,sel in (("BEST5_MEDPATH",sorted(tr,key=lambda z:-z[3])[:5]),("WORST5_MEDPATH",sorted(tr,key=lambda z:z[3])[:5])):
    for en,i,x,r,f in sel: print(f"{tag} entry={days[en]} sym={syms[i]} gross={r:+.4f} exit={days[x]}")
# ---- secondary extended 2023-2026 for 2y/exp ----
for w in ("2y","exp"):
    for obj in OBJECTIVES:
        sel_map={y:selected[(w,obj,y)] for y in [2023,2024,2025,2026]}
        it=concat_items(sel_map,[2023,2024,2025,2026])
        o=simulate(it,396700+len(w)*10+OBJECTIVES.index(obj),NSIM)
        print(f"CONCAT_EXT2023-26 {w}/{obj} sel2023={lab(sel_map[2023])} ntr_med={np.median(o['ntr']):.0f} "
              +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))
              +f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
o=simulate(items(ORIG,{2023,2024,2025,2026}),396799,NSIM)
print(f"CONCAT_EXT2023-26 FIXED_ORIG ntr_med={np.median(o['ntr']):.0f} "
      +" ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))+f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
a23=min(i for i in range(T) if yrs[i]==2023)
print(f"BENCH_EW_2023-26 terminal={ew_stats(a23,e0)[0]:.4f} mdd={ew_stats(a23,e0)[1]:.4f}")
# robustness summary counts
med05={n:float(np.median(res[n]['term'][:,1])) for n in arms}
arm_names=[n for n in arms if n!="FIXED_ORIG"]
print(f"ROBUST arms_beat_fixed_orig={sum(1 for n in arm_names if med05[n]>med05['FIXED_ORIG'])}/9 "
      f"arms_above_1={sum(1 for n in arm_names if med05[n]>1)}/9 best_arm={max(arm_names,key=lambda n:med05[n])}({max(med05[n] for n in arm_names):.4f}) "
      f"worst_arm={min(arm_names,key=lambda n:med05[n])}({min(med05[n] for n in arm_names):.4f}) fixed={med05['FIXED_ORIG']:.4f} "
      f"orig_selected_folds={sum(1 for (w,obj,ty),c in selected.items() if ty in TEST_YEARS and c==ORIG)}/27")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE arms/windows/objectives chosen after 379 -> sensitivity check not pristine OOS; best-of-9 is selection-biased, judge the distribution; 2026 partial; auction fill/slippage 未核实; same-day candidates not independent; EVENTMEAN/SHARPE use overlapping all-signal pool (not sequential). Paper only.")
