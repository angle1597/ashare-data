#!/usr/bin/env python3
"""2030 W4 rp60 share rise mechanism after 2026-06 (descriptive monthly only).
Frozen 2025口径: entry t 2021-01-04..2026-11-30, signal day s=t-1;
eligLU = LU[s]>=9.5% & no LU[s-1],LU[s-2] & main & valid[s] & PIT non-ST & Cf[s]>=3;
cand = eligLU & rp60[s]<=0.5; rp_share=cand/eligLU.
Decomposition of rp_share into (a) low-pool expansion and (b) LU composition:
Universe U[s]=main&valid&nonST&Cf>=3&rp60 finite (same filters minus LU conditions);
low = U & rp60<=0.5, high=U&rp60>0.5; p=|low|/|U| (pool share, stock-days pooled).
r_low=|cand|/|low| , r_high=|eligLU-cand|/|high|  (eligLU incidence per stock-day;
note eligLU also requires no LU prior 2d, so r is eligLU incidence, not raw LU rate;
raw LU incidence also reported).
Identity: rp_share = p*r_low/(p*r_low+(1-p)*r_high);
logit(rp_share)=logit(p)+log(r_low/r_high)  -> exact additive split of change
into pool-expansion term dlogit(p) and composition/propensity term dlog(r_low/r_high).
Monthly by entry month t (signal s=t-1, as 2025). No scan, no returns, no pass claim.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,math,time
from collections import defaultdict
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive, frozen 2025口径, no scan/no selection/no returns")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool);T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]);Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25);LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan;L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"):rp60=(Cf-L60)/(H60-L60)
s0,e0=di["2021-01-04"],di["2026-11-30"]
print(f"ENTRY_WINDOW {days[s0]}..{days[e0]} trading_days={e0-s0+1} month_key=entry_month(t) signal=s=t-1")
# agg: tdays,U,low,high,elig,cand,elig_high,lu_low_raw,lu_high_raw,lu_all
agg=defaultdict(lambda:np.zeros(10,dtype=np.int64))
for t in range(s0,e0+1):
    s=t-1
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])
    low=base&(rp60[s]<=0.5);high=base&(rp60[s]>0.5)
    elig=LU[s]&~LU[s-1]&~LU[s-2]&base
    cand=elig&(rp60[s]<=0.5);eh=elig&(rp60[s]>0.5)
    vals=np.array([1,int(base.sum()),int(low.sum()),int(high.sum()),int(elig.sum()),int(cand.sum()),int(eh.sum()),
                   int((LU[s]&low).sum()),int((LU[s]&high).sum()),int(LU[s].sum())])
    keys=[days[t][:7],days[t][:4],"ALL","2021-25" if int(days[t][:4])<=2025 else "2026pool"]
    if days[t].startswith("2026"):
        keys.append("2026-01_05" if int(days[t][5:7])<=5 else "2026-06_11")
    if days[t]>="2021-01-04" and days[t]<="2023-12-31":keys.append("2021-23")
    if days[t]>="2024-01-01":keys.append("2024-26")
    for k in keys:agg[k]+=vals
def rates(a):
    td,U,low,high,el,ca,eh,lul,luh,lua=a
    p=low/U if U else np.nan;rp=ca/el if el else np.nan
    rl=ca/low if low else np.nan;rh=eh/high if high else np.nan
    return dict(td=int(td),U=int(U),low=int(low),high=int(high),elig=int(el),cand=int(ca),eh=int(eh),
        lu_low=int(lul),lu_high=int(luh),lu=int(lua),U_day=U/td,low_day=low/td,p=p,rp=rp,
        r_low=rl,r_high=rh,rr=rl/rh if rh else np.nan,
        rawlu_low=lul/low if low else np.nan,rawlu_high=luh/high if high else np.nan,
        elig_day=el/td,cand_day=ca/td)
def show(key,label=None):
    r=rates(agg[key])
    print(f"AGG {label or key} tdays={r['td']} U={r['U']} low={r['low']} high={r['high']} elig={r['elig']} cand={r['cand']} elig_high={r['eh']} "
          f"U_per_day={r['U_day']:.1f} low_per_day={r['low_day']:.1f} p_pool={r['p']:.4f} rp_share={r['rp']:.4f} "
          f"r_low={r['r_low']:.6f} r_high={r['r_high']:.6f} rr={r['rr']:.4f} rawLU_low={r['rawlu_low']:.6f} rawLU_high={r['rawlu_high']:.6f} "
          f"elig_per_day={r['elig_day']:.4f} cand_per_day={r['cand_day']:.4f}")
    # identity check
    pred=r['p']*r['r_low']/(r['p']*r['r_low']+(1-r['p'])*r['r_high'])
    assert abs(pred-r['rp'])<1e-12,(key,pred,r['rp'])
    return r
print("\n== TOTALS / RECONCILE 2025 (elig=54937 cand=13088 rp=0.2382; 2026 elig=10417 cand=3493) ==")
rall=show("ALL");print(f"RECONCILE elig={rall['elig']} cand={rall['cand']} rp_share={rall['rp']:.4f}")
assert (rall['elig'],rall['cand'])==(54937,13088)
print("RECONCILE_2025 OK")
print("\n== YEARLY ==");yr={y:show(str(y)) for y in range(2021,2027)}
print("\n== POOLED / SEGMENTS ==")
base=show("2021-25");y26=show("2026pool","2026");seg1=show("2021-23");seg2=show("2024-26")
sub1=show("2026-01_05");sub2=show("2026-06_11")
def logit(x):return math.log(x/(1-x))
def decomp(a,b,la,lb):
    tot=logit(b['rp'])-logit(a['rp']);pool=logit(b['p'])-logit(a['p']);comp=math.log(b['rr']/a['rr'])
    resid=tot-pool-comp
    print(f"DECOMP {lb}_vs_{la} rp {a['rp']:.4f}->{b['rp']:.4f} dlogit_rp={tot:+.4f} pool_dlogit_p={pool:+.4f} pool_share={(pool/tot*100 if tot else float('nan')):+.1f}% "
          f"comp_dlog_rr={comp:+.4f} comp_share={(comp/tot*100 if tot else float('nan')):+.1f}% residual={resid:+.2e} "
          f"p {a['p']:.4f}->{b['p']:.4f} rr {a['rr']:.4f}->{b['rr']:.4f} r_low {a['r_low']:.6f}->{b['r_low']:.6f} r_high {a['r_high']:.6f}->{b['r_high']:.6f}")
    # counterfactual rp: only p at b / only rr at b
    def rp_of(p,rr):return p*rr/(p*rr+(1-p))
    print(f"COUNTERFACT {lb}_vs_{la} rp_base={a['rp']:.4f} only_pool_at_{lb}={rp_of(b['p'],a['rr']):.4f} only_comp_at_{lb}={rp_of(a['p'],b['rr']):.4f} actual_{lb}={b['rp']:.4f}")
    assert abs(resid)<1e-12
print("\n== DECOMP pooled ==")
decomp(base,sub2,"2021-25","2026-06_11");decomp(base,y26,"2021-25","2026")
decomp(sub1,sub2,"2026-01_05","2026-06_11");decomp(yr[2025],sub2,"2025","2026-06_11")
decomp(base,sub1,"2021-25","2026-01_05")
for y in range(2021,2026):decomp(yr[y],sub2,str(y),"2026-06_11")
print("\n== MONTHLY (entry month) ==")
months=sorted(k for k in agg if len(k)==7 and k[4]=="-" and k[5:].isdigit() and 1<=int(k[5:])<=12)
mr={}
for k in months:mr[k]=show(k)
print("\n== MONTHLY 2026 decomp vs 2021-25 ==")
for k in months:
    if k.startswith("2026"):decomp(base,mr[k],"2021-25",k)
print("\n== MONTHLY SUMMARY ==")
for lab,keys in (("2021-25_months",[k for k in months if k<"2026"]),("2026-01_05_months",[k for k in months if "2026-01"<=k<="2026-05"]),
                 ("2026-06_11_months",[k for k in months if k>="2026-06"])):
    for f in ("p","rp","rr","r_low","r_high","low_day","U_day"):
        v=np.array([mr[k][f] for k in keys],float)
        print(f"MSTAT {lab} {f} n_months={len(v)} med={np.median(v):.4f} min={np.min(v):.4f} max={np.max(v):.4f}")
print("\n== CHECKS ==")
checks=[]
checks.append(("reconcile_2025_elig_cand",rall['elig']==54937 and rall['cand']==13088))
checks.append(("U_eq_low_plus_high_all",all(agg[k][1]==agg[k][2]+agg[k][3] for k in agg)))
checks.append(("elig_eq_cand_plus_high_all",all(agg[k][4]==agg[k][5]+agg[k][6] for k in agg)))
checks.append(("months_sum_eq_ALL",sum(agg[k][0] for k in months)==agg["ALL"][0] and sum(agg[k][5] for k in months)==agg["ALL"][5]))
checks.append(("sub1_plus_sub2_eq_2026",agg["2026-01_05"][5]+agg["2026-06_11"][5]==agg["2026pool"][5]))
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; accounting identity not causal; r=eligLU incidence incl no-LU-prior-2d condition; 2026 to 2026-11-30 entry; no returns/pass claim; paper only.")
