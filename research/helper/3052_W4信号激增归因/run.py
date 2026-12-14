import numpy as np, pathlib
from collections import defaultdict
base=pathlib.Path.home()/"workspace/18w-work"
d=np.load(base/"data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(base/"bs_aligned_v2.npz",allow_pickle=True)
O,C,days,syms=d["O"],d["C"],d["days"].astype(str),d["syms"].astype(str)
isST=b["isST"]
assert (days==b["days"].astype(str)).all() and (syms==b["syms"].astype(str)).all()
print(f"data {days[0]}~{days[-1]} shape={C.shape} syms={len(syms)}")
print("W4 def (reuse 3034): t limit ret>=9.8%, no limit t-1/t-2, rp60<=0.5, PIT non-ST, C>=3, gap t+1 open/C[t] in [-4%,-3%], sell C[t+2], cost 0.5%")
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
limit=ret>=0.098
# monthly funnel by signal month t
# stages: ndays, univ(stock-days finite C), limit, noprior, rp, gaphit(rp&gap band), filled(gaphit & ST/price/finite filter)
M=defaultdict(lambda: np.zeros(7,dtype=float))
bands=defaultdict(lambda: np.zeros(5,dtype=float))  # gap bands among rp-pass&filter-pass: <-5,-5~-4,-4~-3,-3~-2,>=-2 (yearly)
filled_ret=defaultdict(list)
for t in range(60,len(days)-2):
    ym=days[t][:7]; y=days[t][:4]
    m=M[ym]; m[0]+=1; m[1]+=np.isfinite(C[t]).sum()
    lim=np.where(limit[t])[0]; m[2]+=len(lim)
    cand=np.where(limit[t] & ~limit[t-1] & ~limit[t-2])[0]; m[3]+=len(cand)
    if len(cand)==0: continue
    w=C[t-59:t+1][:,cand]
    lo=np.nanmin(w,axis=0); hi=np.nanmax(w,axis=0)
    rp=(C[t,cand]-lo)/np.where(hi>lo,hi-lo,np.nan)
    cand=cand[rp<=0.5]; m[4]+=len(cand)
    if len(cand)==0: continue
    gap=O[t+1,cand]/C[t,cand]-1
    gaphit=(gap>=-0.04)&(gap<=-0.03)
    m[5]+=int(gaphit.sum())
    filt=(~isST[t,cand])&(C[t,cand]>=3)&np.isfinite(O[t+1,cand])&np.isfinite(C[t+2,cand])&(O[t+1,cand]>0)
    # neighboring bands among rp+filter pass (denominator for gap distribution)
    g=gap[filt]
    bands[y]+=np.array([(g<-0.05).sum(),((g>=-0.05)&(g<-0.04)).sum(),((g>=-0.04)&(g<=-0.03)).sum(),((g>-0.03)&(g<-0.02)).sum(),(g>=-0.02).sum()],dtype=float)
    fin=cand[gaphit & filt]; m[6]+=len(fin)
    for j in fin: filled_ret[y].append(C[t+2,j]/O[t+1,j]-1-0.005)

def show(label,v):
    nd,univ,lim,nop,rp,gh,fil=v
    print(f"{label} days={nd:.0f} univ/day={univ/max(nd,1):.0f} limit={lim:.0f}({lim/max(nd,1):.1f}/d) noprior={nop:.0f}({nop/max(lim,1)*100:.1f}%) rp={rp:.0f}({rp/max(nop,1)*100:.1f}%) gaphit={gh:.0f}({gh/max(rp,1)*100:.2f}%) filled={fil:.0f}({fil/max(gh,1)*100:.1f}%ofgap) filled/mo_equiv={fil:.0f}")

print("\n== monthly funnel 2021-2026 (signal month t) ==")
print("ym days univ/d limit limit/d noprior nop% rp rp% gaphit gap% filled fil%ofgap")
for ym in sorted(M):
    if ym<"2021-01": continue
    nd,univ,lim,nop,rp,gh,fil=M[ym]
    print(f"{ym} {nd:.0f} {univ/nd:.0f} {lim:.0f} {lim/nd:.1f} {nop:.0f} {nop/max(lim,1)*100:.1f} {rp:.0f} {rp/max(nop,1)*100:.1f} {gh:.0f} {gh/max(rp,1)*100:.2f} {fil:.0f} {fil/max(gh,1)*100:.0f}")

print("\n== yearly funnel ==")
Y={}
for y in [str(i) for i in range(2021,2027)]:
    v=sum((M[ym] for ym in M if ym.startswith(y)),np.zeros(7)); Y[y]=v; show(y,v)
    r=np.array(filled_ret[y])
    if len(r): print(f"  {y} filled net mean%={r.mean()*100:.3f} median%={np.median(r)*100:.3f} win%={(r>0).mean()*100:.1f} n={len(r)}")

print("\n== gap-band distribution among rp+filter pass (yearly, % of denom) ==")
for y in sorted(bands):
    if y<"2021": continue
    bb=bands[y]; print(f"{y} denom={bb.sum():.0f} <-5%:{bb[0]/bb.sum()*100:.2f} -5~-4:{bb[1]/bb.sum()*100:.2f} -4~-3:{bb[2]/bb.sum()*100:.2f} -3~-2:{bb[3]/bb.sum()*100:.2f} >=-2:{bb[4]/bb.sum()*100:.2f}")

# attribution: monthly-average basis, 2026 Jan-Nov (full months) vs baselines
def agg(months): return sum((M[ym] for ym in months),np.zeros(7))
cur_months=[f"2026-{i:02d}" for i in range(1,12)]
for name,base_months in [("2021-2025",[ym for ym in sorted(M) if "2021-01"<=ym<="2025-12"]),
                          ("2023-2025",[ym for ym in sorted(M) if "2023-01"<=ym<="2025-12"]),
                          ("2025",[ym for ym in sorted(M) if ym.startswith("2025")])]:
    cur=agg(cur_months)/len(cur_months); bas=agg(base_months)/len(base_months)
    print(f"\n== attribution per-month: 2026Jan-Nov vs {name} ==")
    show(" cur/mo",cur); show(" base/mo",bas)
    # multiplicative decomposition filled/mo = limit/mo * p_nop * p_rp * p_gap * p_fil
    def parts(v):
        return np.array([v[2],v[3]/v[2],v[4]/v[3],v[5]/v[4],v[6]/v[5]])
    pc,pb=parts(cur),parts(bas); ratio=pc/pb
    labels=["limit/mo","p_noprior","p_rp","p_gapband","p_filled|gap"]
    print(f" filled/mo ratio={cur[6]/bas[6]:.3f} ({bas[6]:.2f}->{cur[6]:.2f})")
    logtot=np.log(cur[6]/bas[6])
    for lab,r in zip(labels,ratio):
        print(f"  {lab}: ratio={r:.3f} log_share={np.log(r)/logtot*100:.1f}%")
    # sequential counterfactual: replace one stage at a time with current, rest baseline
    print("  counterfactual filled/mo if only that stage at 2026 level:")
    for i,lab in enumerate(labels):
        p=pb.copy(); p[i]=pc[i]; print(f"   {lab}: {np.prod(p):.2f}")
print("\nformal_pass=0 (observation only; no pass claim, no split-half needed)")
