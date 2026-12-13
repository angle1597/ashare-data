#!/usr/bin/env python3
"""2035 W4 r_low doubling composition: 2026-06_11 vs 2026-01_05 (descriptive only).
Frozen 2030/2025口径: entry t 2021-01-04..2026-11-30, signal s=t-1;
U=main&valid[s]&PIT non-ST&Cf[s]>=3&rp60 finite; low=U&rp60<=0.5;
cand=LU[s]>=9.5%&no LU[s-1],LU[s-2]&low; r_low=|cand|/|low| (stock-days pooled).
Periods by entry month: A=2026-01_05, B=2026-06_11. One-way shift-share (Bennet
symmetric, exact): delta_r = sum_g dw_g*(rA_g+rB_g)/2 [composition]
+ sum_g (wA_g+wB_g)/2*dr_g [within-group rate], w=share of low stock-days.
Dimensions (available fields only): code segment (NOT industry; industry field
absent from both panels -> unverified), amt quintiles (cuts from A low pool;
amt=prior-day (s-1) turnover amount, liquidity/size proxy, NOT market cap - shares
outstanding absent -> market cap unverified), price bins (s-1 close), ret60/ret20 bins ending s-1
(prior fall, excludes signal-day LU jump), rp60 depth bins (at s, definition). Fixed descriptive bins, no scan/selection/returns.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz"""
import os,hashlib,math,time
from collections import defaultdict
import numpy as np,pandas as pd
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 descriptive shift-share, frozen 2030口径, no scan/no selection/no returns")
print("FIELDS cache=O,C,H,L,V,days,syms bs=isST,amt,close_bs,days,syms industry=ABSENT shares_outstanding=ABSENT")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool);AMT=bs["amt"].astype(float);T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
code3=np.array([s[-6:][:3] for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]);Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25);LU=valid&(R>=0.095)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan;L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"):
    rp60=(Cf-L60)/(H60-L60);dd60=Cf/H60-1
ret20=np.full_like(Cf,np.nan);ret20[20:]=Cf[20:]/Cf[:-20]-1
ret60=np.full_like(Cf,np.nan);ret60[60:]=Cf[60:]/Cf[:-60]-1
s0,e0=di["2021-01-04"],di["2026-11-30"]
# collect low-pool stock-days for A/B only; also totals for reconcile vs 2030
rec=[];tot=defaultdict(lambda:[0,0,0])  # key -> tdays, low, cand
for t in range(s0,e0+1):
    s=t-1
    base=main&valid[s]&~ISST[s]&(Cf[s]>=3)&np.isfinite(rp60[s])
    low=base&(rp60[s]<=0.5)
    cand=LU[s]&~LU[s-1]&~LU[s-2]&low
    ym=days[t][:7]
    keys=["ALL","2021-25" if ym<"2026" else "2026"]
    if ym.startswith("2026"):keys.append("A_2026-01_05" if int(ym[5:7])<=5 else "B_2026-06_11")
    for k in keys:
        tot[k][0]+=1;tot[k][1]+=int(low.sum());tot[k][2]+=int(cand.sum())
    if ym.startswith("2026"):
        per="A" if int(ym[5:7])<=5 else "B"
        idx=np.where(low)[0]
        # price/amt/prior returns lagged to s-1 so signal-day LU jump does not
        # mechanically create the composition; rp60 stays at s (pool definition)
        df=pd.DataFrame(dict(per=per,cand=cand[idx].astype(int),code=code3[idx],
            price=Cf[s-1,idx],amt=AMT[s-1,idx],ret20=ret20[s-1,idx],ret60=ret60[s-1,idx],
            rp60=rp60[s,idx],rp60_pre=rp60[s-1,idx],dd60=dd60[s-1,idx]))
        rec.append(df)
df=pd.concat(rec,ignore_index=True)
print("\n== TOTALS / RECONCILE 2030 (A r_low=0.003962 B r_low=0.010642; ALL elig/cand not recomputed here) ==")
for k in ("ALL","2021-25","2026","A_2026-01_05","B_2026-06_11"):
    td,low,ca=tot[k]
    print(f"AGG {k} tdays={td} low={low} cand={ca} low_per_day={low/td:.1f} cand_per_day={ca/td:.4f} r_low={ca/low:.6f}")
A=df[df.per=="A"];B=df[df.per=="B"]
rA,rB=A.cand.mean(),B.cand.mean();dr=rB-rA
print(f"HEADLINE r_low A={rA:.6f} B={rB:.6f} delta={dr:+.6f} ratio_B_over_A={rB/rA:.4f} nA={len(A)} candA={int(A.cand.sum())} nB={len(B)} candB={int(B.cand.sum())}")
assert round(rA,6)==0.003962 and round(rB,6)==0.010642,(rA,rB)
print("RECONCILE_2030_r_low OK")
# cand/day log split: cand/day = low/day * r_low
la,lb=tot["A_2026-01_05"][1]/tot["A_2026-01_05"][0],tot["B_2026-06_11"][1]/tot["B_2026-06_11"][0]
ca_,cb_=tot["A_2026-01_05"][2]/tot["A_2026-01_05"][0],tot["B_2026-06_11"][2]/tot["B_2026-06_11"][0]
print(f"CANDDAY A={ca_:.4f} B={cb_:.4f} ratio={cb_/ca_:.4f} log_total={math.log(cb_/ca_):+.4f} "
      f"log_low_per_day={math.log(lb/la):+.4f} share={math.log(lb/la)/math.log(cb_/ca_)*100:+.1f}% "
      f"log_r_low={math.log(rB/rA):+.4f} share={math.log(rB/rA)/math.log(cb_/ca_)*100:+.1f}%")
# feature levels: low pool vs cand, A vs B
print("\n== FEATURE LEVELS (mean/med; price/amt/ret/dd60 at s-1, rp60 at s; amt in 1e8 yuan) ==")
for lab,sub in (("A_low",A),("A_cand",A[A.cand==1]),("B_low",B),("B_cand",B[B.cand==1])):
    print(f"FEAT {lab} n={len(sub)} price_mean={sub.price.mean():.4f} price_med={sub.price.median():.4f} "
          f"amt1e8_mean={sub.amt.mean()/1e8:.4f} amt1e8_med={sub.amt.median()/1e8:.4f} amt_finite_share={np.isfinite(sub.amt).mean():.4f} "
          f"ret20_mean={sub.ret20.mean():+.4f} ret20_med={sub.ret20.median():+.4f} ret60_mean={sub.ret60.mean():+.4f} ret60_med={sub.ret60.median():+.4f} "
          f"rp60_mean={sub.rp60.mean():.4f} rp60_med={sub.rp60.median():.4f} rp60_pre_mean={sub.rp60_pre.mean():.4f} rp60_pre_med={sub.rp60_pre.median():.4f} "
          f"dd60_pre_mean={sub.dd60.mean():+.4f} dd60_pre_med={sub.dd60.median():+.4f}")
# dimensions
cuts=np.nanquantile(A.amt,[.2,.4,.6,.8])
print(f"\nAMT_QUINTILE_CUTS_FROM_A yuan={[f'{c:.0f}' for c in cuts]} (1e8: {[f'{c/1e8:.4f}' for c in cuts]})")
def amt_q(x):
    if not np.isfinite(x):return "amt_missing"
    return f"Q{int(np.searchsorted(cuts,x,side='left'))+1}"
def price_bin(x):return "<5" if x<5 else "5-<10" if x<10 else "10-<20" if x<20 else ">=20"
def ret_bin(x):
    if not np.isfinite(x):return "missing"
    return "<-30%" if x<-0.30 else "-30-<-15%" if x<-0.15 else "-15-<0%" if x<0 else ">=0%"
def rp_bin(x):return "<=0.10" if x<=0.10 else "0.10-0.25" if x<=0.25 else "0.25-0.50"
df["amt_q"]=df.amt.map(amt_q);df["price_bin"]=df.price.map(price_bin)
df["ret60_bin"]=df.ret60.map(ret_bin);df["ret20_bin"]=df.ret20.map(ret_bin);df["rp60_bin"]=df.rp60.map(rp_bin)
ORDERS={"code":["600","601","603","605","000","001","002","003"],
 "amt_q":["Q1","Q2","Q3","Q4","Q5","amt_missing"],
 "price_bin":["<5","5-<10","10-<20",">=20"],
 "ret60_bin":["<-30%","-30-<-15%","-15-<0%",">=0%","missing"],
 "ret20_bin":["<-30%","-30-<-15%","-15-<0%",">=0%","missing"],
 "rp60_bin":["<=0.10","0.10-0.25","0.25-0.50"]}
LABELS={"code":"code_segment_NOT_industry","amt_q":"amt_quintile_Acuts_liquidity_size_proxy_NOT_mktcap",
 "price_bin":"price_bin","ret60_bin":"ret60_prior60d","ret20_bin":"ret20_prior20d","rp60_bin":"rp60_depth"}
checks=[("reconcile_2030_r_low",round(rA,6)==0.003962 and round(rB,6)==0.010642),
        ("A_plus_B_eq_2026_low_cand",len(A)+len(B)==tot["2026"][1] and int(A.cand.sum()+B.cand.sum())==tot["2026"][2])]
for dim,order in ORDERS.items():
    print(f"\n== SHIFT-SHARE {LABELS[dim]} (Bennet exact; delta_r={dr:+.6f}) ==")
    comp_tot=within_tot=0.0;nA_sum=nB_sum=cA_sum=cB_sum=0
    for g in order:
        a=df[(df.per=="A")&(df[dim]==g)];b=df[(df.per=="B")&(df[dim]==g)]
        if len(a)==0 and len(b)==0:continue
        wA,wB=len(a)/len(A),len(b)/len(B)
        rgA=a.cand.mean() if len(a) else 0.0;rgB=b.cand.mean() if len(b) else 0.0
        comp=(wB-wA)*(rgA+rgB)/2;within=(wA+wB)/2*(rgB-rgA)
        comp_tot+=comp;within_tot+=within
        nA_sum+=len(a);nB_sum+=len(b);cA_sum+=int(a.cand.sum());cB_sum+=int(b.cand.sum())
        print(f"GRP {dim}={g} nA={len(a)} candA={int(a.cand.sum())} wA={wA:.4f} candshareA={a.cand.sum()/max(A.cand.sum(),1):.4f} rA={rgA:.6f} "
              f"nB={len(b)} candB={int(b.cand.sum())} wB={wB:.4f} candshareB={b.cand.sum()/max(B.cand.sum(),1):.4f} rB={rgB:.6f} "
              f"r_ratio={(rgB/rgA if rgA>0 else float('nan')):.4f} comp={comp:+.6f} comp_share_delta={comp/dr*100:+.1f}% "
              f"within={within:+.6f} within_share_delta={within/dr*100:+.1f}%")
    print(f"SUM {dim} composition={comp_tot:+.6f} share={comp_tot/dr*100:+.1f}% within={within_tot:+.6f} share={within_tot/dr*100:+.1f}% "
          f"total={comp_tot+within_tot:+.6f} delta_r={dr:+.6f} residual={comp_tot+within_tot-dr:+.2e}")
    checks.append((f"{dim}_groups_partition",nA_sum==len(A) and nB_sum==len(B) and cA_sum==int(A.cand.sum()) and cB_sum==int(B.cand.sum())))
    checks.append((f"{dim}_bennet_exact",abs(comp_tot+within_tot-dr)<1e-12))
print("\n== CHECKS ==")
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE descriptive only; industry/market-cap fields absent (unverified), code segment and amt are proxies only; "
      "shift-share is accounting, not causal; fixed bins, no scan/selection; no returns/pass claim; paper only.")
