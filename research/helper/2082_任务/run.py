#!/usr/bin/env python3
"""2082 spell156 enter tail two days per-stock contribution concentration.
Descriptive only, no new threshold/scan/pass claim. Caliber verbatim 2077:
 pool main&traded&~bad(|R|>0.25), R from ffilled close, Rc=0 if bad (bad excluded
 from pool), mret=daily mean Rc over pool; per-stock contrib=Rc/n_pool, sum=mret.
Enter tail days 2026-11-19/20 (2077 W45 enter days); rebound exit days
 2026-11-04/05 (2077 exit_part sum -0.0347) same-caliber contrast.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time
import numpy as np
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2077 caliber, no new threshold/scan, descriptive only")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0);Cf=C.copy()
for t in range(1,T):Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
bad=np.abs(R)>0.25;Rc=np.where(bad,0.,R)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])

# anchor: W45 sliding decomposition enter_part sum (2077)
sig=[di[f"2026-11-0{k}"] for k in range(2,7)]
fwd=[np.prod(1+mret[s+1:s+11])-1 for s in sig]
eps=[];xps=[]
for a in sig[:-1]:
    f=np.prod(1+mret[a+1:a+11])-1;me,mn=mret[a+1],mret[a+11]
    eps.append((1+f)*mn/(1+me));xps.append(-(1+f)*me/(1+me))
print(f"ANCHOR W45 fwd10_first={fwd[0]:+.4f} last={fwd[-1]:+.4f} Delta={fwd[-1]-fwd[0]:+.4f} "
      f"enter_part_sum={sum(eps):+.4f} ({sum(eps)/(fwd[-1]-fwd[0])*100:+.1f}% of Delta) "
      f"exit_part_sum={sum(xps):+.4f} rebound_exit_1104_1105_part={xps[1]+xps[2]:+.4f}")

def day(tag,date):
    t=di[date];pool=m[t];r=Rc[t,pool];n=len(r);mr=r.mean()
    contrib=r/n
    neg=np.sort(contrib[contrib<0])          # most negative first
    pos=np.sort(contrib[contrib>0])[::-1]    # most positive first
    neg_sum, pos_sum = neg.sum(), pos.sum()
    dn,up,flat=int((r<0).sum()),int((r>0).sum()),int((r==0).sum())
    print(f"\nDAY {tag} {date} n_pool={n} excl_main_notpool={int(main.sum()-n)} "
          f"(not_traded={int((main&~traded[t]).sum())} bad={int((main&traded[t]&bad[t]).sum())}) "
          f"mret={mr:+.4f} median_Rc={np.median(r):+.4f} mean_neg_Rc={r[r<0].mean():+.4f} mean_pos_Rc={r[r>0].mean():+.4f}")
    print(f"  BREADTH down={dn} ({dn/n*100:.1f}%) up={up} ({up/n*100:.1f}%) flat={flat} ({flat/n*100:.1f}%) "
          f"neg_contrib_sum={neg_sum:+.4f} pos_contrib_sum={pos_sum:+.4f} net={neg_sum+pos_sum:+.4f} "
          f"gross_abs={neg_sum.__abs__()+pos_sum:.4f} neg_share_gross={abs(neg_sum)/(abs(neg_sum)+pos_sum)*100:.1f}%")
    for k in (10,50,100,500):
        tn,tp=neg[:k].sum(),pos[:k].sum()
        print(f"  TOP{k} neg_contrib={tn:+.6f} share_of_neg_sum={tn/neg_sum*100:.2f}% share_of_mret={tn/mr*100:+.1f}% "
              f"mean_Rc_top{k}neg={np.sort(r)[:k].mean():+.4f} | pos_contrib={tp:+.6f} share_of_pos_sum={tp/pos_sum*100:.2f}% "
              f"share_of_mret={tp/mr*100:+.1f}% mean_Rc_top{k}pos={np.sort(r)[::-1][:k].mean():+.4f} "
              f"| top{k}_as_pct_pool={k/n*100:.2f}%")
    # concentration HHI within neg side / pos side
    for lab,arr,tot in (("NEG",neg,neg_sum),("POS",pos,pos_sum)):
        sh=np.abs(arr)/abs(tot);hhi=float((sh**2).sum())
        print(f"  HHI {lab} hhi={hhi:.6f} eff_n={1/hhi:.1f} n_side={len(arr)} equal_share_hhi={1/len(arr):.6f}")
    # leave-top-out rest mean (descriptive accounting)
    srt=np.sort(r)
    for k in (10,50):
        rest_neg=srt[k:];rest_pos=srt[::-1][k:]
        print(f"  LEAVE_TOP{k}_NEG_OUT rest_n={len(rest_neg)} rest_mean_Rc={rest_neg.mean():+.4f} "
              f"| LEAVE_TOP{k}_POS_OUT rest_mean_Rc={rest_pos.mean():+.4f}")
    # deciles of Rc
    qs=np.percentile(r,[1,5,10,25,50,75,90,95,99])
    print(f"  PCT_Rc "+" ".join(f"p{p}={q:+.4f}" for p,q in zip([1,5,10,25,50,75,90,95,99],qs))
          +f" min={r.min():+.4f} max={r.max():+.4f}")
    # worst/best 5 syms (identifiers from panel)
    idx=np.where(pool)[0];order=np.argsort(r)
    print("  WORST5 "+" ".join(f"{syms[idx[i]]}:{r[i]:+.4f}" for i in order[:5]))
    print("  BEST5 "+" ".join(f"{syms[idx[i]]}:{r[i]:+.4f}" for i in order[::-1][:5]))
    return dict(date=date,n=n,mret=mr,dn=dn,up=up,neg_sum=neg_sum,pos_sum=pos_sum,
                top10neg=neg[:10].sum(),top50neg=neg[:50].sum(),
                top10pos=pos[:10].sum(),top50pos=pos[:50].sum())

res={}
for tag,date in (("ENTER_TAIL","2026-11-19"),("ENTER_TAIL","2026-11-20"),
                 ("REBOUND_EXIT","2026-11-04"),("REBOUND_EXIT","2026-11-05")):
    res[date]=day(tag,date)

print("\n== CHECKS ==")
checks=[
 ("anchor_mret_2026-11-19_-0.0222",round(res["2026-11-19"]['mret'],4)==-0.0222),
 ("anchor_mret_2026-11-20_-0.0404",round(res["2026-11-20"]['mret'],4)==-0.0404),
 ("anchor_enter_part_sum_-0.0818_80.9pct",round(sum(eps),4)==-0.0818 and round(sum(eps)/(fwd[-1]-fwd[0])*100,1)==80.9),
 ("anchor_rebound_exit_part_-0.0347",round(xps[1]+xps[2],4)==-0.0347),
 ("anchor_rebound_mret_1104_+0.0172_1105_+0.0192",
  round(res["2026-11-04"]['mret'],4)==0.0172 and round(res["2026-11-05"]['mret'],4)==0.0192),
 ("contrib_sum_eq_mret_each_day",
  all(abs(v['neg_sum']+v['pos_sum']-v['mret'])<1e-12 for v in res.values())),
 ("breadth_sum_eq_pool_each_day",
  all(v['dn']+v['up']<=v['n'] for v in res.values())),
]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS_TOTAL {sum(ok for _,ok in checks)}/{len(checks)} PASS")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW pool incl ST/low-price per 2077 caliber, gross no costs; contrib=Rc/n_pool accounting, "
      "share_of_mret can exceed 100% when opposite side offsets; no new threshold, no pass claim; paper only.")
