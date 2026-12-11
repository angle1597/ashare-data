"""HELPER_TODO 11+112: steady-cold + panic-switch-to-oversold, v2 real isST, deep.
Reuses hb5_v2.py rules verbatim for baseline (K3, panic LD>=50, cost 0.5%, 30 seeds, seed0):
 steady: signal t main,valid,~isST,C>=3, r60>=0.30, lu60==0, max60<0.07, amt20 pct<=1/3;
 buy t+1 close (R<9.5%), exit first non-LU close after first LU (cap120d), LD/susp defer.
 panic: day t LD(nonST,valid)>=thr; act t+1 close: sell steady (if not LD), buy top
 r20+vr rank-sum picks into free slots, hold 10d close, LD defer. Free slots refill steady daily.
All variants are labelled; baseline path must reproduce 1.8284346910384042.
"""
import json, os, csv, math
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as swv

W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
D=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(D[k].astype(float) for k in ("O","C","H","L","V"))
days=np.array([str(x)[:10] for x in D["days"]]); syms=np.array([str(s) for s in D["syms"]])
B=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); isST=B["isST"].astype(bool); AMT=B["amt"].astype(float)
names={}
try:
    import csv as _csv
    for r in _csv.DictReader(open(f"{W}/data/meta.csv",encoding="utf-8")):
        names[r["code"].replace(".","")]=r["name"]
except Exception as e: print("meta names unavailable",e)
T,N=C.shape
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.full_like(C,np.nan); R[1:]=Cf[1:]/Cf[:-1]-1
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
LU=valid&(R>=0.095); LD=valid&(R<=-0.095)
yrs=np.array([int(d[:4]) for d in days]); mos=np.array([d[:7] for d in days])
s1=next(i for i,d in enumerate(days) if d>="2021-01-04"); e1=max(i for i,d in enumerate(days) if d<="2026-11-30")
nDN=(LD&~isST&valid).sum(1)
# NOTE original: panic count over ALL valid nonST (not main-only). Preserve; also compute main-only for audit.
nDN_main=(LD&~isST&valid&main[None,:]).sum(1)

r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
r60=np.full_like(C,np.nan); r60[60:]=Cf[60:]/Cf[:-60]-1
csA=np.cumsum(np.where(valid,AMT,0.),axis=0); cnA=np.cumsum(valid.astype(float),axis=0)
amt20=np.full_like(C,np.nan); amt20[20:]=(csA[20:]-csA[:-20])/np.maximum(cnA[20:]-cnA[:-20],1)
csV=np.cumsum(np.where(valid,V,0.),axis=0)
V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1); V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
vr=V5/V60
Rfill=np.where(np.isfinite(R),R,-np.inf); max60=np.full_like(C,-np.inf); max60[59:]=np.max(swv(Rfill,60,axis=0),axis=2)
lu60=np.cumsum(LU.astype(float),axis=0); lu60c=lu60.copy(); lu60c[60:]=lu60[60:]-lu60[:-60]

def qrank_day(X,mask):
    out=np.full(N,np.nan); idx=np.where(mask&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out

def build_steady(r60min=0.30,amtq=1/3):
    cand={}
    for t in range(max(s1,60),e1):
        elig=main&valid[t]&~isST[t]&(Cf[t]>=3)&np.isfinite(r60[t])&np.isfinite(amt20[t])
        amtp=qrank_day(amt20[t],elig)
        m=elig&(r60[t]>=r60min)&(lu60c[t]==0)&(max60[t]<0.07)&(amtp<=amtq)
        idx=np.where(m)[0]
        if len(idx): cand[t]=idx
    return cand
steady_cand=build_steady()
# eligible universe per day (random controls / panic random)
elig_day={}
for t in range(s1-1,e1):
    elig_day[t]=np.where(main&valid[t]&~isST[t]&(Cf[t]>=3))[0]

panic_pick={}; panic_U={}
for t in range(s1,e1):
    if nDN[t]>=30:
        U=main&valid[t]&~isST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
        q20=qrank_day(r20[t],U); qv=qrank_day(vr[t],U); score=np.where(U,q20+qv,np.inf)
        order=np.argsort(score); panic_pick[t]=[int(i) for i in order if np.isfinite(score[i])]
        panic_U[t]=np.where(U)[0]

_exit={}
def steady_exit_day(i,entry):
    key=(int(i),int(entry))
    if key in _exit: return _exit[key]
    lu=None
    for x in range(entry,min(entry+120,T)):
        if LU[x,i]: lu=x; break
    if lu is None: out=min(entry+120,e1)
    else:
        out=min(entry+120,e1)
        for x in range(lu+1,min(entry+120,T)+1):
            if x>e1: out=e1; break
            if not LU[x,i] and np.isfinite(C[x,i]): out=x; break
    _exit[key]=out; return out

TRIALS=[]
def run_combo(K=3,cost=0.005,nsim=30,seed=0,use_panic=True,thr=50,panic_hold=10,
              steady=None,panic_mode="rank",refill="steady",entry_mode="close",
              a=None,b=None,account=None,slip_extra=0.0,ret_cap=None,ret_zero_above=None,
              label=""):
    """panic_mode rank|random|none ; refill steady|random|none.
    account: yuan, single buy <=1% entry-day AMT (excess cash in slot).
    slip_extra: extra roundtrip cost if entry AMT<1e8."""
    if steady is None: steady=steady_cand
    a=s1 if a is None else a; b=e1 if b is None else b
    TRIALS.append(label or f"K{K}_thr{thr}_cost{cost}_{panic_mode}_{refill}_{entry_mode}")
    panic_days=set(t for t in range(a-1,b) if nDN[t]>=thr) if use_panic else set()
    rng=np.random.default_rng(seed); rng2=np.random.default_rng(seed+99991)
    fins=[];mdds=[];curves=[];all_trades=[];occup=[]
    for k in range(nsim):
        cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; kind=[""]*K
        entp=np.zeros(K); frac=np.ones(K); ecost=np.full(K,cost)
        eq=np.zeros(b-a+1); trades=[]; occ=0
        def sell(j,t,reason):
            i=hold_i[j]; px=C[t,i] if np.isfinite(C[t,i]) else Cf[t,i]; r=px/entp[j]-1; rr=r
            if ret_cap is not None: rr=min(rr,ret_cap)
            if ret_zero_above is not None and r>ret_zero_above: rr=0.0
            before=cap[j]; cap[j]*=((1-frac[j])+frac[j]*(1+rr-ecost[j]))
            trades.append(dict(seed=k,sym=str(syms[i]),name=names.get(str(syms[i]),""),kind=kind[j],
                entry=days[ent[j]],exit=days[t],entry_idx=int(ent[j]),exit_idx=int(t),
                hold_days=int(t-ent[j]),ret=float(r),net=float(rr-ecost[j]),cost=float(ecost[j]),
                slot_cap_before=float(before),contrib=float(before*frac[j]*(rr-ecost[j])),
                entry_amt=float(AMT[ent[j],i]) if np.isfinite(AMT[ent[j],i]) else None,
                reason=reason,frac=float(frac[j])))
            hold_i[j]=-1
        def buy(j,i,t,knd):
            hold_i[j]=int(i); ent[j]=t; kind[j]=knd
            entp[j]=O[t,i] if entry_mode=="open" else C[t,i]
            exd[j]=t+panic_hold if knd=="panic" else steady_exit_day(int(i),t)
            ecost[j]=cost+(slip_extra if (np.isfinite(AMT[t,i]) and AMT[t,i]<1e8) else 0.0)
            frac[j]=1.0
            if account:
                slot_yuan=cap[j]*account; lim=0.01*AMT[t,i] if np.isfinite(AMT[t,i]) else slot_yuan
                frac[j]=float(min(1.0,lim/max(slot_yuan,1e-9)))
        for t in range(a,b+1):
            for j in range(K):
                i=hold_i[j]
                if i<0: continue
                if kind[j]=="panic":
                    if t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==b): sell(j,t,"panic_hold")
                else:
                    xd=steady_exit_day(i,ent[j])
                    if t>=xd and ((valid[t,i] and R[t,i]>-0.095) or t==b): sell(j,t,"steady_lu_exit")
            if use_panic and (t-1) in panic_days:
                pt=t-1
                for j in range(K):
                    i=hold_i[j]
                    if i>=0 and kind[j] in ("steady","random") and ((valid[t,i] and R[t,i]>-0.095) or t==b):
                        sell(j,t,"panic_switch_sell")
                free=[j for j in range(K) if hold_i[j]<0]
                if free:
                    if panic_mode=="rank":
                        pool=[i for i in panic_pick.get(pt,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                        picks=pool[:len(free)]
                    elif panic_mode=="random":
                        pool=[int(i) for i in panic_U.get(pt,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                        picks=list(rng2.choice(pool,size=min(len(free),len(pool)),replace=False)) if pool else []
                    else: picks=[]
                    for j,i in zip(free,picks): buy(j,i,t,"panic")
            if t<b and refill!="none":
                free=[j for j in range(K) if hold_i[j]<0]
                if free:
                    held=set(h for h in hold_i if h>=0)
                    if refill=="steady":
                        cl=[i for i in steady.get(t-1,[]) if i not in held and np.isfinite(C[t,i]) and R[t,i]<0.095] if (t-1) in steady else []
                    else:
                        cl=[int(i) for i in elig_day.get(t-1,[]) if i not in held and np.isfinite(C[t,i]) and R[t,i]<0.095]
                    if entry_mode=="open":
                        cl=[i for i in cl if np.isfinite(O[t,i]) and O[t,i]>0 and (t==0 or O[t,i]/Cf[t-1,i]-1<0.095)]
                    if cl:
                        pick=list(rng.choice(cl,size=min(len(free),len(cl)),replace=False)) if len(cl)>len(free) else cl
                        for j,i in zip(free,pick): buy(j,i,t,"steady" if refill=="steady" else "random")
            v=cap.copy()
            for j in range(K):
                i=hold_i[j]
                if i>=0: v[j]=cap[j]*((1-frac[j])+frac[j]*Cf[t,i]/entp[j])
            eq[t-a]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
        # mark open positions (no cost) as trades_open for audit, not in trades
        fins.append(eq[-1]); pk=np.maximum.accumulate(eq); mdds.append((eq/pk-1).min())
        curves.append(eq); all_trades.append(trades); occup.append(occ/len(eq))
    fins=np.array(fins); mdds=np.array(mdds); curves=np.array(curves)
    med_curve=np.median(curves,axis=0)
    def seg_ratio(x0,x1,curve=med_curve):
        return float(curve[x1-a]/curve[x0-a])
    yr={}
    for y in range(2021,2027):
        ys=[i for i in range(a,b+1) if yrs[i]==y]
        if len(ys)>=2:
            # per-seed year ratio (first day of year in window as base, original convention)
            yr[str(y)]=float(np.median(curves[:,ys[-1]-a]/curves[:,ys[0]-a]))
    seg={}
    i24=next((i for i in range(a,b+1) if days[i]>="2024-01-01"),None)
    if i24 and a<s1+5:
        seg={"21-23":float(np.median(curves[:,i24-a]/curves[:,0])),"24-26":float(np.median(curves[:,b-a]/curves[:,i24-a]))}
    ntr=[len(x) for x in all_trades]
    return dict(label=label,K=K,cost=cost,thr=thr,nsim=nsim,
        fin_median=float(np.median(fins)),fin_p10=float(np.percentile(fins,10)),fin_p90=float(np.percentile(fins,90)),
        fin_mean=float(np.mean(fins)),mdd_median=float(np.median(mdds)),
        seg_median=seg,year_median=yr,trades_median=float(np.median(ntr)),
        trades_by_kind={kd:float(np.median([sum(1 for x in tr if x["kind"]==kd) for tr in all_trades])) for kd in ("steady","panic","random")},
        occupancy=float(np.median(occup)),_fins=fins,_curves=curves,_med=med_curve,_trades=all_trades,_a=a,_b=b)

def pub(r):
    return {k:v for k,v in r.items() if not k.startswith("_")}
def show(tag,r):
    print(f"{tag}: fin_med={r['fin_median']:.6f} p10={r['fin_p10']:.4f} p90={r['fin_p90']:.4f} mdd={r['mdd_median']:.4f} seg={r['seg_median']} yr={ {k:round(v,4) for k,v in r['year_median'].items()} } trades_med={r['trades_median']} by_kind={r['trades_by_kind']} occ={r['occupancy']:.3f}",flush=True)

res={}
# ---- funnel / panic counts ----
funnel={}
for thr in (30,40,50,60,80):
    pd=[t for t in range(s1,e1) if nDN[t]>=thr]
    funnel[str(thr)]=dict(days=len(pd),by_year={str(y):int(sum(1 for t in pd if yrs[t]==y)) for y in range(2021,2027)})
sc=[len(v) for v in steady_cand.values()]
funnel["steady_cand_per_day"]=dict(days_with=int(len(sc)),median=float(np.median(sc)),mean=float(np.mean(sc)),p90=float(np.percentile(sc,90)),max=int(np.max(sc)))
funnel["panic50_main_only_days"]=int(sum(1 for t in range(s1,e1) if nDN_main[t]>=50))
funnel["panic50_dates_2026"]=[days[t] for t in range(s1,e1) if nDN[t]>=50 and yrs[t]==2026]
res["funnel"]=funnel; print("FUNNEL",json.dumps(funnel,ensure_ascii=False),flush=True)

# ---- baseline reproduction + costs ----
base={}
for cost in (0.0025,0.005,0.01):
    r=run_combo(cost=cost,label=f"base_K3_thr50_cost{cost}"); base[cost]=r; show(f"BASE cost{cost}",r)
res["base_costs"]={str(k):pub(v) for k,v in base.items()}
print(f"REPRO_CHECK fin_median={base[0.005]['fin_median']:.13f} expected=1.8284346910384 diff={base[0.005]['fin_median']-1.8284346910384042:.2e}",flush=True)

# ---- threshold sensitivity ----
thr_res={}
for thr in (30,40,50,60):
    r=base[0.005] if thr==50 else run_combo(thr=thr,label=f"thr{thr}")
    thr_res[thr]=r; show(f"THR{thr}",r)
res["thresholds"]={str(k):pub(v) for k,v in thr_res.items()}

# ---- decomposition controls ----
controls={}
controls["steady_only"]=run_combo(use_panic=False,label="steady_only"); show("STEADY_ONLY",controls["steady_only"])
controls["panic_only"]=run_combo(refill="none",label="panic_only_cash_else"); show("PANIC_ONLY",controls["panic_only"])
controls["combo_random_panic"]=run_combo(panic_mode="random",label="combo_random_panic_picks"); show("COMBO_RAND_PANIC",controls["combo_random_panic"])
controls["random_refill_panic_rank"]=run_combo(refill="random",label="random_refill_plus_panic_rank"); show("RAND_REFILL+PANIC",controls["random_refill_panic_rank"])
controls["random_refill_no_panic"]=run_combo(refill="random",use_panic=False,label="random_refill_no_panic"); show("RAND_REFILL_NOPANIC",controls["random_refill_no_panic"])
controls["panic_switch_sell_only"]=run_combo(panic_mode="none",label="panic_forced_sell_no_panic_buy"); show("FORCED_SELL_ONLY",controls["panic_switch_sell_only"])
res["controls"]={k:pub(v) for k,v in controls.items()}

# ---- variants >=5 ----
variants={}
variants["K2"]=run_combo(K=2,label="K2"); show("K2",variants["K2"])
variants["K5"]=run_combo(K=5,label="K5"); show("K5",variants["K5"])
variants["panic_hold5"]=run_combo(panic_hold=5,label="panic_hold5"); show("PANIC_HOLD5",variants["panic_hold5"])
variants["panic_hold15"]=run_combo(panic_hold=15,label="panic_hold15"); show("PANIC_HOLD15",variants["panic_hold15"])
variants["r60ge20"]=run_combo(steady=build_steady(0.20),label="steady_r60>=0.20"); show("R60>=20",variants["r60ge20"])
variants["r60ge40"]=run_combo(steady=build_steady(0.40),label="steady_r60>=0.40"); show("R60>=40",variants["r60ge40"])
variants["amtq25"]=run_combo(steady=build_steady(0.30,0.25),label="steady_amtq0.25"); show("AMTQ25",variants["amtq25"])
variants["amtq50"]=run_combo(steady=build_steady(0.30,0.50),label="steady_amtq0.50"); show("AMTQ50",variants["amtq50"])
variants["entry_open"]=run_combo(entry_mode="open",label="entry_T+1_open_diag"); show("ENTRY_OPEN",variants["entry_open"])
res["variants"]={k:pub(v) for k,v in variants.items()}

# ---- breakeven cost scan ----
scan=[]
for ci in range(0,31):
    cost=ci*0.001
    r=run_combo(cost=cost,label=f"costscan_{cost:.3f}")
    scan.append((cost,r["fin_median"],float(np.percentile(r["_fins"],10)),
                 r["seg_median"].get("21-23"),r["seg_median"].get("24-26")))
    print(f"COSTSCAN {cost:.3f} med={r['fin_median']:.4f} p10={scan[-1][2]:.4f} seg={r['seg_median']}",flush=True)
def breakeven(idx,target=1.0):
    for (c0,*v0),(c1,*v1) in zip(scan,scan[1:]):
        if (v0[idx]-target)*(v1[idx]-target)<=0 and v0[idx]!=v1[idx]:
            return float(c0+(target-v0[idx])*(c1-c0)/(v1[idx]-v0[idx]))
    return None
# eq bench first (for target)
eq_ret=np.zeros(e1-s1+1)
for t in range(s1,e1+1):
    m=main&valid[t]&~isST[t]&(Cf[t]>=3)&np.isfinite(R[t])
    eq_ret[t-s1]=np.nanmean(R[t,m]) if m.sum() else 0.0
eq_curve=np.cumprod(1+eq_ret); eq_curve=eq_curve/eq_curve[0]* (base[0.005]["_med"][0]/base[0.005]["_med"][0])
# align start=1 at s1 (first day return included in both approx; report as-is)
eq_final=float(eq_curve[-1]); i24=next(i for i in range(s1,e1+1) if days[i]>="2024-01-01")
eq_seg={"21-23":float(eq_curve[i24-s1]/eq_curve[0]),"24-26":float(eq_curve[-1]/eq_curve[i24-s1])}
eq_yr={}
for y in range(2021,2027):
    ys=[i for i in range(s1,e1+1) if yrs[i]==y]; eq_yr[str(y)]=float(eq_curve[ys[-1]-s1]/eq_curve[ys[0]-s1])
print(f"EQ_BENCH final={eq_final:.4f} seg={eq_seg} yr={eq_yr} mdd={(eq_curve/np.maximum.accumulate(eq_curve)-1).min():.4f}",flush=True)
res["eq_bench"]=dict(final=eq_final,seg=eq_seg,year=eq_yr,mdd=float((eq_curve/np.maximum.accumulate(eq_curve)-1).min()))
res["cost_scan"]=scan
res["breakeven"]=dict(median_eq1=breakeven(0,1.0),p10_eq1=breakeven(1,1.0),
    median_eq_bench=breakeven(0,eq_final),seg21_23_eq1=breakeven(2,1.0),seg24_26_eq1=breakeven(3,1.0))
print("BREAKEVEN",res["breakeven"],flush=True)

# ---- capacity + slippage stress ----
cap_res={}
for acct in (100000,500000,2000000):
    r=run_combo(account=acct,label=f"capacity_{acct}"); cap_res[str(acct)]=r; show(f"CAP{acct}",r)
for extra in (0.005,0.01):
    r=run_combo(slip_extra=extra,label=f"slip_extra{extra}_amt<1e8"); cap_res[f"slip{extra}"]=r; show(f"SLIP+{extra}",r)
res["capacity_slip"]={k:pub(v) for k,v in cap_res.items()}

# ---- drop best trades ----
pooled=[x for tr in base[0.005]["_trades"] for x in tr]
rets=np.array([x["ret"] for x in pooled]); p95=float(np.percentile(rets,95)); p90=float(np.percentile(rets,90))
for nm,kw in (("drop_best5_zero",dict(ret_zero_above=p95)),("winsor_p95",dict(ret_cap=p95)),("winsor_p90",dict(ret_cap=p90))):
    r=run_combo(label=nm,**kw); res.setdefault("tail",{})[nm]=pub(r); show(nm.upper(),r)
print(f"TRADE_RET p50={np.median(rets):.4f} p90={p90:.4f} p95={p95:.4f} mean={rets.mean():.4f} win={(rets>0.005).mean():.4f} n_pooled={len(pooled)}",flush=True)

# ---- weekly t ----
def weekly(curve,a=s1):
    idx={}
    for i in range(a,e1+1):
        # ISO week key
        import datetime; d=datetime.date.fromisoformat(days[i]); idx[d.isocalendar()[:2]]=i
    ks=sorted(idx); pos=[idx[k]-a for k in ks]
    vals=curve[pos]; return ks,vals[1:]/vals[:-1]-1
def paired_t(x,y):
    d=np.array(x)-np.array(y); n=len(d)
    t=float(d.mean()/(d.std(ddof=1)/math.sqrt(n))) if n>2 and d.std(ddof=1)>0 else None
    # normal approx p
    p=float(math.erfc(abs(t)/math.sqrt(2))) if t is not None else None
    return dict(n_weeks=int(n),mean_diff=float(d.mean()),t=t,p_norm=p)
_,wk_base=weekly(base[0.005]["_med"]); _,wk_eq=weekly(eq_curve)
wk={}
wk["base_vs_eq"]=paired_t(wk_base,wk_eq)
for nm,r in [("steady_only",controls["steady_only"]),("combo_random_panic",controls["combo_random_panic"]),
             ("random_refill_no_panic",controls["random_refill_no_panic"]),("panic_only",controls["panic_only"])]:
    _,w=weekly(r["_med"]); wk[f"base_vs_{nm}"]=paired_t(wk_base,w); wk[f"{nm}_vs_eq"]=paired_t(w,wk_eq)
res["weekly_t"]=wk; print("WEEKLY_T",json.dumps(wk),flush=True)

# ---- concentration: months (median curve) + trades ----
med=base[0.005]["_med"]
month_idx={}
for i in range(s1,e1+1): month_idx[mos[i]]=i
mks=sorted(month_idx); mvals=np.array([med[month_idx[k]-s1] for k in mks])
mlog=np.diff(np.log(mvals)); mlabels=mks[1:]
order=np.argsort(-mlog); top3=[(mlabels[i],float(mlog[i])) for i in order[:3]]
tot_log=float(np.log(mvals[-1]/mvals[0]))
conc=dict(total_log_median_curve=tot_log,top3_months=top3,top3_share=float(sum(v for _,v in top3)/tot_log),
    fin_median_curve=float(mvals[-1]),fin_drop_top3_months=float(np.exp(tot_log-sum(v for _,v in top3))),
    pos_months=int((mlog>0).sum()),n_months=int(len(mlog)),
    worst_months=[(mlabels[i],float(mlog[i])) for i in order[-5:][::-1]])
# per-seed top3
shares=[];remain=[]
for curve in base[0.005]["_curves"]:
    mv=np.array([curve[month_idx[k]-s1] for k in mks]); ml=np.diff(np.log(np.maximum(mv,1e-12)))
    tl=np.log(mv[-1]/mv[0]); s=np.sort(ml)[-3:].sum()
    if tl>0: shares.append(s/tl); remain.append(np.exp(tl-s))
conc["per_seed_top3_share_median"]=float(np.median(shares)); conc["per_seed_fin_drop_top3_median"]=float(np.median(remain))
# trade concentration pooled (contrib = slot_cap_before*(net), initial equity=1)
contrib=np.array([x["contrib"] for x in pooled]); srt=np.sort(contrib)[::-1]
conc["trade_contrib_sum_pooled"]=float(contrib.sum())
for kk in (1,3,5,10,20):
    conc[f"top{kk}_trades_share_of_pooled_contrib"]=float(srt[:kk].sum()/contrib.sum())
nb=max(1,int(round(0.05*len(pooled))))
conc["best5pct_trades_share"]=float(srt[:nb].sum()/contrib.sum()); conc["best5pct_n"]=int(nb)
# by kind pooled
bykind={}
for kd in ("steady","panic"):
    xs=[x for x in pooled if x["kind"]==kd]; rr=np.array([x["net"] for x in xs]); cc=np.array([x["contrib"] for x in xs])
    bykind[kd]=dict(n_pooled=len(xs),n_per_seed=len(xs)/30,mean_net=float(rr.mean()),median_net=float(np.median(rr)),
        win=float((rr>0).mean()),contrib_sum=float(cc.sum()),hold_median=float(np.median([x["hold_days"] for x in xs])),
        entry_amt_median=float(np.median([x["entry_amt"] for x in xs if x["entry_amt"]])),
        amt_lt_1e8_share=float(np.mean([x["entry_amt"]<1e8 for x in xs if x["entry_amt"]])))
conc["by_kind"]=bykind
res["concentration"]=conc; print("CONCENTRATION",json.dumps(conc,ensure_ascii=False),flush=True)

# ---- 2026 decomposition ----
d26={}
for nm,r in [("base",base[0.005]),("steady_only",controls["steady_only"]),("panic_only",controls["panic_only"]),
             ("combo_random_panic",controls["combo_random_panic"])]+[(f"thr{thr}",thr_res[thr]) for thr in (30,40,60)]:
    d26[nm]=r["year_median"].get("2026")
d26["eq_bench"]=eq_yr["2026"]
# monthly 2026 median curve + eq
rows26=[]
prev_m=None
for k in mks:
    if k>="2025-12":
        i=month_idx[k]
        if prev_m is not None:
            rows26.append(dict(month=k,strat_log=float(np.log(med[i-s1]/med[prev_m-s1])),
                eq_log=float(np.log(eq_curve[i-s1]/eq_curve[prev_m-s1]))))
        prev_m=i
d26["monthly"]=[r for r in rows26 if r["month"].startswith("2026")]
# within-2026 peak-to-end / maxDD on median curve
idx26=[i for i in range(s1,e1+1) if yrs[i]==2026]; c26=med[[i-s1 for i in idx26]]
d26["median_curve_2026_start"]=float(c26[0]); d26["peak_date"]=days[idx26[int(np.argmax(c26))]]
d26["peak_to_end"]=float(c26[-1]/c26.max()-1); d26["maxdd_within_2026"]=float((c26/np.maximum.accumulate(c26)-1).min())
d26["year_ratio_first_to_last"]=float(c26[-1]/c26[0])
# trades exiting in 2026 / entering in 2026 by kind (pooled)
for when,key in (("exit","exit"),("entry","entry")):
    dd={}
    for kd in ("steady","panic"):
        xs=[x for x in pooled if x["kind"]==kd and x[key].startswith("2026")]
        if xs:
            rr=np.array([x["net"] for x in xs])
            dd[kd]=dict(n_pooled=len(xs),n_per_seed=len(xs)/30,mean_net=float(rr.mean()),median_net=float(np.median(rr)),
                        win=float((rr>0).mean()),contrib_per_seed=float(np.sum([x["contrib"] for x in xs])/30))
    d26[f"trades_{when}_2026"]=dd
# forced sells 2026 + forgone: subsequent 10d return of sold steady (seed pooled, dedup approx by seed)
fs=[x for x in pooled if x["reason"]=="panic_switch_sell"]
def fwd(x,h=10):
    i=syms.tolist().index(x["sym"]); t=x["exit_idx"]; x2=min(t+h,e1)
    return float(Cf[x2,i]/Cf[t,i]-1)
for yr in ("2026","all"):
    xs=[x for x in fs if yr=="all" or x["exit"].startswith(yr)]
    if xs:
        fw=np.array([fwd(x) for x in xs])
        d26[f"forced_sell_{yr}"]=dict(n_pooled=len(xs),n_per_seed=len(xs)/30,mean_net_at_sell=float(np.mean([x["net"] for x in xs])),
            fwd10_mean=float(fw.mean()),fwd10_median=float(np.median(fw)))
# panic event layer: top3 picks per panic day, buy t+1 close hold10 vs eq same window vs random eligible mean approx (U mean)
ev=[]
for thr in (30,40,50,60):
    rows=[]
    for t in range(s1,e1-11):
        if nDN[t]>=thr and t in panic_pick:
            picks=[i for i in panic_pick[t] if np.isfinite(C[t+1,i]) and R[t+1,i]<0.095][:3]
            if not picks: continue
            rr=np.mean([Cf[min(t+11,e1),i]/C[t+1,i]-1 for i in picks])
            eqr=eq_curve[min(t+11,e1)-s1]/eq_curve[t+1-s1]-1
            U=[i for i in panic_U[t] if np.isfinite(C[t+1,i])]
            ur=np.mean([Cf[min(t+11,e1),i]/C[t+1,i]-1 for i in U]) if U else np.nan
            rows.append((days[t],rr,eqr,ur))
    a=np.array([[r[1],r[2],r[3]] for r in rows])
    ev.append(dict(thr=thr,n_events=len(rows),pick_mean=float(a[:,0].mean()),pick_median=float(np.median(a[:,0])),
        eq_mean=float(a[:,1].mean()),universe_mean=float(a[:,2].mean()),
        excess_vs_eq=float((a[:,0]-a[:,1]).mean()),excess_vs_universe=float((a[:,0]-a[:,2]).mean()),
        win_vs_eq=float((a[:,0]>a[:,1]).mean())))
    print("PANIC_EVENT",ev[-1],flush=True)
res["panic_event_layer"]=ev
res["decomp_2026"]=d26; print("DECOMP2026",json.dumps(d26,ensure_ascii=False),flush=True)

# ---- failure regimes: monthly median curve ----
reg={}
eq_mvals=np.array([eq_curve[month_idx[k]-s1] for k in mks]); eq_mlog=np.diff(np.log(eq_mvals))
panic_in_month=np.array([sum(1 for t in range(s1,e1) if mos[t]==k and nDN[t]>=50) for k in mlabels])
def regime(mask,name):
    if mask.sum()==0: return
    reg[name]=dict(n_months=int(mask.sum()),strat_log_mean=float(mlog[mask].mean()),eq_log_mean=float(eq_mlog[mask].mean()),
                   excess_log_mean=float((mlog-eq_mlog)[mask].mean()),strat_pos_share=float((mlog[mask]>0).mean()))
regime(eq_mlog>0.03,"eq_up_gt3pct"); regime((eq_mlog>=-0.03)&(eq_mlog<=0.03),"eq_flat_pm3pct"); regime(eq_mlog<-0.03,"eq_down_lt-3pct")
regime(panic_in_month>0,"panic_month"); regime(panic_in_month==0,"no_panic_month")
regime(np.array([int(k[:4])<=2023 for k in mlabels]),"2021-23"); regime(np.array([int(k[:4])>=2024 for k in mlabels]),"2024-26")
res["regimes_monthly"]=reg; print("REGIMES",json.dumps(reg),flush=True)
# risk extras median curve
pk=np.maximum.accumulate(med); dd=med/pk-1
under=0;maxunder=0
for v in dd:
    under=under+1 if v<0 else 0; maxunder=max(maxunder,under)
res["risk_median_curve"]=dict(mdd=float(dd.min()),mdd_date=days[s1+int(np.argmin(dd))],longest_underwater_days=int(maxunder),
    worst_month=top3 and conc["worst_months"][0])
print("RISK",res["risk_median_curve"],flush=True)

# ---- rolling OOS: thr in {30,40,50,60,inf(steady)} train prev3y 10 seeds, test 30 ----
def year_bounds(y):
    ys=[i for i in range(s1,e1+1) if yrs[i]==y]; return ys[0],ys[-1]
roll=[]
for ty in (2024,2025,2026):
    tr_a,_=year_bounds(ty-3); _,tr_b=year_bounds(ty-1); te_a,te_b=year_bounds(ty)
    cand=[]
    for thr in (30,40,50,60,10**9):
        r=run_combo(thr=thr,use_panic=thr<10**9,nsim=10,a=tr_a,b=tr_b,label=f"roll_train{ty}_thr{thr}")
        cand.append((thr,r["fin_median"])); print(f"ROLL train->{ty} thr{thr} med10={r['fin_median']:.4f}",flush=True)
    best=max(cand,key=lambda x:x[1])[0]
    rt=run_combo(thr=best,use_panic=best<10**9,nsim=30,a=te_a,b=te_b,label=f"roll_test{ty}_thr{best}")
    rf=run_combo(thr=50,nsim=30,a=te_a,b=te_b,label=f"roll_test{ty}_fixed50")
    roll.append(dict(test_year=ty,train=f"{ty-3}-{ty-1}",candidates={str(k):v for k,v in cand},
        chosen_thr=("steady_only" if best>10**8 else best),test_median=rt["fin_median"],test_p10=rt["fin_p10"],
        fixed50_median=rf["fin_median"],fixed50_p10=rf["fin_p10"]))
    print("ROLL",roll[-1],flush=True)
roll_cum=float(np.prod([r["test_median"] for r in roll])); roll_fixed=float(np.prod([r["fixed50_median"] for r in roll]))
res["rolling_oos"]=dict(rows=roll,chosen_cum=roll_cum,fixed50_cum=roll_fixed)
print(f"ROLL_CUM chosen={roll_cum:.4f} fixed50={roll_fixed:.4f}",flush=True)

# ---- best/worst 10 seed0 + trades files ----
seed0=sorted(base[0.005]["_trades"][0],key=lambda x:x["net"])
res["worst10_seed0"]=seed0[:10]; res["best10_seed0"]=seed0[-10:][::-1]
for x in seed0[:10]+seed0[-10:]:
    print("TRADE",x["kind"],x["sym"],x["name"],x["entry"],x["exit"],f"net={x['net']:.4f}",x["reason"],flush=True)
with open(f"{OUT}/trades.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(base[0.005]["_trades"][0][0].keys())); w.writeheader()
    for x in base[0.005]["_trades"][0]: w.writerow(x)
with open(f"{OUT}/trades_pooled.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(pooled[0].keys())); w.writeheader()
    for x in pooled: w.writerow(x)
# monthly curve csv
with open(f"{OUT}/monthly.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["month","strat_median_curve","eq_curve","strat_log","eq_log","panic50_days"])
    for i,k in enumerate(mks):
        w.writerow([k,float(mvals[i]),float(eq_mvals[i]),
                    float(mlog[i-1]) if i>0 else "",float(eq_mlog[i-1]) if i>0 else "",
                    int(sum(1 for t in range(s1,e1) if mos[t]==k and nDN[t]>=50))])

res["trials_this_run"]=dict(n_configs=len(TRIALS),configs=TRIALS,
    note="each config 30 seeds unless rolling train=10; prior selection ~15000 param sets per 10/62 reports (not rerun here)")
print(f"TRIALS_THIS_RUN n_configs={len(TRIALS)}",flush=True)
json.dump(res,open(f"{OUT}/results.json","w",encoding="utf-8"),ensure_ascii=False,indent=1,default=str)
print("DONE")
