#!/usr/bin/env python3
"""480: realism of the universal sealed-limit-up exclusion
   luS = (R>=9.5%) & (C>=H*0.999)   [close at intraday high, limit-up]
Question: is this fill restriction too loose (admits unbuyable) or too
strict (excludes buyable)? Answer depends on entry clock, so audit both:
  (A) close-entry strategies: sealed excluded at close t.
  (B) open-entry strategies (s+1 open): same luS applied to entry day t
      uses close-of-t information -> misclassification both ways.
All-market main board + reuse of 338 minute sample (recomputed from
helper-35 extract), 352/406 cold-pool numbers cited in report only.
Descriptive, no parameter search: thresholds 9.5/9.9 and 0.999/exact are
pre-declared sensitivity, trials=2x2 definitions x 2 entry clocks.
Queue/seal-fund/auction fill probability: no local data -> UNVERIFIED.
"""
import os, re, glob, hashlib
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace")

# ---------- code audit: how universal is the rule ----------
files = glob.glob(f"{W}/goals/goal-4/hidden_files/**/run.py", recursive=True)
pat_lus = re.compile(r"R\s*>=\s*0\.095\)?\s*&\s*\(?C\w*\s*>=\s*(?:np\.where\([^)]*\)|H\w*)\s*\*\s*0\.999")
n_lus = n_999 = n_dns = 0
for f in files:
    s = open(f, errors="ignore").read()
    n_lus += bool(pat_lus.search(s)); n_999 += "0.999" in s
    n_dns += bool(re.search(r"R\s*<=\s*-0\.095", s))
print(f"CODE_AUDIT run_py_files={len(files)} with_luS_pattern={n_lus} with_0.999={n_999} "
      f"with_dnS_sell_mirror={n_dns} (file count, not distinct strategies; duplicates UNVERIFIED)")

# ---------- panel ----------
for p in [f"{W}/18w-work/data/cache_full5_v2.npz", f"{W}/18w-work/bs_aligned_v2.npz"]:
    print(f"SHA256 {os.path.basename(p)} {hashlib.sha256(open(p,'rb').read()).hexdigest()}")
d = np.load(f"{W}/18w-work/data/cache_full5_v2.npz", allow_pickle=True)
O,C,H,L,V = [d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs = np.load(f"{W}/18w-work/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); T,N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} prefixes={sorted(set(s[:5] for s in syms))}")
pc = np.vstack([np.full((1,N),np.nan), C[:-1]])
R, og, hg = C/pc-1, O/pc-1, H/pc-1
amp = (H-L)/pc
traded = np.isfinite(O)&np.isfinite(C)&np.isfinite(H)&np.isfinite(L)&(V>0)&np.isfinite(pc)&(pc>0)
t0 = days.index("2021-01-04"); t1 = days.index("2026-11-30")
win = np.zeros((T,N),bool); win[t0:t1+1]=True
elig = win & traded & ~ISST & (C>=3)
print(f"UNIVERSE {days[t0]}..{days[t1]} elig_stock_days={elig.sum()} "
      f"(main board, PIT isST excluded that day, C>=3, traded)")

sealed   = elig & (R>=0.095) & (C>=H*0.999)          # luS, the rule under audit
seal_d1  = elig & (R>=0.095)                          # close limit, any close-vs-high
d1_not_d8= seal_d1 & ~sealed                          # admitted by luS, close ~limit
touch    = elig & (hg>=0.095)
touch_ns = touch & ~sealed                            # admitted, touched limit intraday
open_lu  = elig & (og>=0.095)
oneword  = sealed & (amp<=0.001)
def line(name, m, base=None):
    b = elig.sum() if base is None else base
    print(f"CAT {name} n={int(m.sum())} share_elig={m.sum()/elig.sum():.5f} share_base={m.sum()/b:.4f}")
line("sealed_luS_excluded", sealed); line("seal_close_D1", seal_d1)
line("D1_not_D8_admitted_close_near_limit", d1_not_d8, sealed.sum())
line("touch_limit", touch); line("touch_not_sealed_admitted", touch_ns, sealed.sum())
line("open_limit", open_lu); line("oneword_sealed", oneword, sealed.sum())

# ---------- (B) open-entry misclassification ----------
sealed_open_buyable = sealed & (og<0.095)             # excluded, but open was buyable
sealed_open_far     = sealed & (og<0.09)
openlu_not_sealed   = open_lu & ~sealed               # admitted, but open unbuyable
open_near           = elig & (og>=0.09) & (og<0.095) & ~sealed
print(f"OPEN_ENTRY too_strict_sealed_but_open_buyable n={sealed_open_buyable.sum()} "
      f"share_of_sealed={sealed_open_buyable.sum()/sealed.sum():.4f} "
      f"(open_gap<9%: n={sealed_open_far.sum()} share={sealed_open_far.sum()/sealed.sum():.4f})")
print(f"OPEN_ENTRY too_loose_open_limit_but_admitted n={openlu_not_sealed.sum()} "
      f"share_elig={openlu_not_sealed.sum()/elig.sum():.5f} ratio_to_sealed={openlu_not_sealed.sum()/sealed.sum():.4f} "
      f"open_near_9to9.5_admitted n={open_near.sum()} (queue risk UNVERIFIED)")

# ---------- (A) close-entry misclassification (daily-line proxies) ----------
sealed_dipped = sealed & (L <= C*0.99)                # traded >=1% below close intraday
sealed_amp2   = sealed & (amp<=0.02); sealed_amp5 = sealed & (amp<=0.05)
close_near    = elig & ~sealed & (R>=0.09) & (R<0.095)
print(f"CLOSE_ENTRY too_strict_proxies sealed_dipped_1pct_below_close n={sealed_dipped.sum()} "
      f"share_sealed={sealed_dipped.sum()/sealed.sum():.4f}; sealed_amp<=2% n={sealed_amp2.sum()} "
      f"share={sealed_amp2.sum()/sealed.sum():.4f}; amp<=5% n={sealed_amp5.sum()} share={sealed_amp5.sum()/sealed.sum():.4f}; "
      f"oneword share={oneword.sum()/sealed.sum():.4f}")
print(f"CLOSE_ENTRY too_loose_proxies D1_not_D8 n={d1_not_d8.sum()} ratio_to_sealed={d1_not_d8.sum()/sealed.sum():.4f}; "
      f"close_ret_9to9.5_admitted n={close_near.sum()} ratio_to_sealed={close_near.sum()/sealed.sum():.4f} "
      f"(close queue fill UNVERIFIED)")

# ---------- threshold / tick sensitivity ----------
for nm, m in [("R>=0.099&C>=H*0.999", elig&(R>=0.099)&(C>=H*0.999)),
              ("R>=0.095&C>=H_exact", elig&(R>=0.095)&(C>=H)),
              ("R>=0.095&C>=H*0.995", elig&(R>=0.095)&(C>=H*0.995)),
              ("open>=0.099_not_sealed", elig&(og>=0.099)&~sealed)]:
    print(f"SENS {nm} n={int(m.sum())} diff_vs_sealed={int(m.sum()-sealed.sum())}")

# ---------- forward returns (gross, overlapping; bias sign only) ----------
def fwd(mask, k, base="C"):
    P = C if base=="C" else O
    num = np.full((T,N),np.nan); num[:-k]=C[k:]
    r = num/P-1; v = r[mask & np.isfinite(r)]
    return f"n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} win={(v>0).mean():.3f}" if len(v) else "n=0"
for nm, m in [("sealed_excluded",sealed),("sealed_open_buyable",sealed_open_buyable),
              ("oneword",oneword),("sealed_nononeword",sealed&~oneword),
              ("sealed_and_open_limit",sealed&open_lu),("touch_not_sealed_admitted",touch_ns),
              ("D1_not_D8_admitted",d1_not_d8),("open_limit_not_sealed_admitted",openlu_not_sealed),
              ("elig_all",elig)]:
    print(f"FWD_CLOSE {nm} +1d[{fwd(m,1)}] +5d[{fwd(m,5)}] +10d[{fwd(m,10)}]")
for nm, m in [("sealed_open_buyable_from_open",sealed_open_buyable),
              ("open_limit_not_sealed_from_open_fictional",openlu_not_sealed),
              ("elig_all_from_open",elig)]:
    print(f"FWD_OPEN {nm} to_+10d_close[{fwd(m,10,'O')}] same_day_close[{fwd(m,0,'O') if False else ''}]"
          .replace(" same_day_close[]",""))
# next-day open gap after sealed (chase cost proxy)
ngo = np.full((T,N),np.nan); ngo[:-1]=O[1:]/C[:-1]-1
for nm,m in [("sealed",sealed),("touch_not_sealed",touch_ns),("elig",elig)]:
    v=ngo[m&np.isfinite(ngo)]; print(f"NEXT_OPEN_GAP {nm} n={len(v)} mean={v.mean():+.4f} med={np.median(v):+.4f} "
                                      f"share_next_open_limit={(v>=0.095).mean():.4f}")

# ---------- yearly ----------
for y in range(2021,2027):
    ym = elig & np.array([x.startswith(str(y)) for x in days])[:,None]
    print(f"YEAR {y} elig={int(ym.sum())} sealed_share={(sealed&ym).sum()/ym.sum():.5f} "
          f"openlu_not_sealed_share={(openlu_not_sealed&ym).sum()/ym.sum():.5f} "
          f"sealed_open_buyable_share_of_sealed={(sealed_open_buyable&ym).sum()/max((sealed&ym).sum(),1):.4f}")

# ---------- 338 minute sample recompute (enriched, not all-market) ----------
mex = pd.read_csv(f"{W}/goals/goal-4/hidden_files/helper-35/35_limit_fill/results/minute_limit_extract.csv")
det = pd.read_csv(f"{W}/goals/goal-4/hidden_files/helper-35/35_limit_fill/results/limit_day_detail.csv")
cov = det[det.covered==1]
print(f"MIN338 covered={len(cov)} cols_detail={[c for c in det.columns]}")
# join daily panel to classify sealed within covered, truth = lu_open_min
didx={x:i for i,x in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
rows=[]
for _,r in cov.iterrows():
    if r.sym in sidx and r.date in didx:
        t,i=didx[r.date],sidx[r.sym]
        rows.append((r.lu_open_min, R[t,i]>=0.095 and C[t,i]>=H[t,i]*0.999, hg[t,i]>=0.095))
a=np.array([(x[0],x[1],x[2]) for x in rows],dtype=float)
se=a[:,1]==1; to=a[:,2]==1
print(f"MIN338 joined={len(a)} touch={int(to.sum())} sealed={int(se.sum())} "
      f"sealed_opened>=1min_share={(a[se,0]>=1).mean():.4f} sealed_opened>=5min_share={(a[se,0]>=5).mean():.4f} "
      f"sealed_never_opened_share={(a[se,0]==0).mean():.4f} "
      f"notsealed_touch_open<5_share={(a[to&~se,0]<5).mean() if (to&~se).sum() else float('nan'):.4f} "
      f"n_notsealed_touch={int((to&~se).sum())} (ENRICHED W4/cold sample, extrapolation UNVERIFIED)")
print("NOTE queue position, seal fund, 09:25 auction fill, opened-window capacity: no local data, UNVERIFIED. "
      "Adjusted-price panel: 9.5% threshold absorbs tick rounding, exact limit price UNVERIFIED.")
