#!/usr/bin/env python3
"""Item 375: 62 split by price band 3-5 / 5-10 / 10-20 / >20 yuan, standalone.

MANIFEST (frozen before run):
- 62 baseline copied from 354_price_gate/run.py (itself 341/334): data
  cache_full5_v2.npz (front-adjusted OHLCV) + bs_aligned_v2.npz (PIT isST,
  unadjusted close_bs); main board incl delisted, PIT isST excluded daily,
  listed>=120d, Cf>=3, no |R|>25% prior 60d; signal t-1 G1 r20 pct>0.6,
  G2 amt20 pct<=0.2, G3 off60 pct<=0.2 (percentiles inside eligible incl
  Cf>=3 gate); G4 entry-day main-board EW level>20d MA; t close buy
  (eligible/traded/not sealed limit-up), hold 10d, exit close (sealed
  limit-down/suspension defer), 8 slots, seeds 0..29, costs
  0.25/0.5/1% round trip, window 2021-01-04..2026-11-30.
  Baseline must reproduce 2.535 at 0.5%. NOTE (item 348): anchor 2.535
  contains same-day timing misalignment (G4 uses t close, buy t close);
  clean entry ~1.926. All band numbers inherit this; a clean-G4 variant
  (gate at signal day s=t-1) is included. No band is an executable claim.
- PRICE CALIBRE: 62/354 price gate uses Cf = front-adjusted close, NOT
  real price. Primary bands therefore use signal-day Cf[t-1] (known at
  signal close, consistent with gate): [3,5) [5,10) [10,20) [20,inf).
  Real unadjusted price = close_bs (baostock, per 18w-work/03_align_bs.py
  'unadjusted'); variant V1 bands by close_bs[t-1]. Cf<=close_bs generally
  (front-adj anchored late), so Cf bands shift stocks DOWN vs real bands
  historically; disagreement rate printed. Percentile pool / gates are
  NEVER recomputed per band (fixed 62 pool; band only subsets candidates)
  -- isolates band return from pool-redefinition (cf item 354 >=5 artefact).
- Each band standalone: same 8 slots/10d/gate/costs, candidates restricted
  to band. Report candidate share (G4-open candidate-days), picked share
  in baseline (30 seeds pooled), eligible share, event-level fwd10 return
  of all candidates (pool composition vs in-band return), occupancy.
- Variants (>=5): V1 real-price bands(4); V2 entry-day Cf[t] bands(4);
  V3 merged 3-10 vs >10(2); V4 exclusions drop>20 / drop3-5(2);
  V5 clean-G4[s] bands(4, approx item348 CLOSE but keeps elig[t]);
  V6 band-matched random control(4): same daily candidate count drawn
  from eligible same-Cf-band non-candidates pool (rng 999), same slots.
- Trials: 1 baseline + 4 primary + 20 variant portfolios = 25 portfolios
  x 3 costs; primary also 2 segments + 6 years standalone. No search,
  no gate/band rule change on this evidence. Paper only, no orders.
- Limits: overlapping 10d holds; close slippage unverified (low-price
  tick/slippage share higher); yearly = pseudo-OOS; front-adj band !=
  tradable nominal price band (V1 addresses); anchor misalignment (348).
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); CB = bs["close_bs"].astype(float)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & (Cf >= 3)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
above_clean = np.zeros(T, bool); above_clean[1:] = above[:-1]  # gate known at signal day s=t-1
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
for y in range(2021, 2027):
    idx = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"BENCH_EW year={y} ret={np.prod(1+mret[idx])-1:.4f} ndays={len(idx)}")
print(f"FUNNEL elig_stockdays={int(elig[S-1:E-1].sum())} per_day={elig[S-1:E-1].sum()/(E-S-1):.1f} " +
      " ".join(f"{nm}={int(G[i][S-1:E-1].sum())}" for i, nm in enumerate(["G1","G2","G3"])) +
      f" mask_signal={int(mask[S-1:E-1].sum())}")

exec_t = traded & ~luS & elig
cand_all = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand_all[t] = idx
BANDS = [("3-5",3,5),("5-10",5,10),("10-20",10,20),("gt20",20,np.inf)]
def band_of(price_row, idx):
    p = price_row[idx]; out = np.full(len(idx), -1)
    for bi,(_,lo,hi) in enumerate(BANDS): out[(p>=lo)&(p<hi)] = bi
    return out
def subset_cand(price_mat, lag):
    """cand restricted by band of price_mat[t-lag]; returns list of 4 cand lists + missing count"""
    outs = [[None]*T for _ in range(4)]; miss = 0
    for t in range(S, E):
        if cand_all[t] is None: continue
        b = band_of(price_mat[t-lag], cand_all[t]); miss += int((b<0).sum())
        for bi in range(4):
            sel = cand_all[t][b==bi]
            if len(sel): outs[bi][t] = sel
    return outs, miss
cand_cf, miss_cf = subset_cand(Cf, 1)      # primary: signal-day front-adj
cand_real, miss_real = subset_cand(CB, 1)  # V1: signal-day real
cand_entry, miss_entry = subset_cand(Cf, 0)  # V2: entry-day front-adj
print(f"BAND_MISSING primary_Cf_signal={miss_cf} V1_real_signal={miss_real} V2_Cf_entry={miss_entry}")
# price calibre disagreement on candidates (G4-open)
dis = tot = 0; cross = np.zeros((4,4), int)
for t in range(S, E):
    if not above[t] or cand_all[t] is None: continue
    b1 = band_of(Cf[t-1], cand_all[t]); b2 = band_of(CB[t-1], cand_all[t])
    ok = (b1>=0)&(b2>=0); tot += int(ok.sum()); dis += int((b1[ok]!=b2[ok]).sum())
    for a,b in zip(b1[ok],b2[ok]): cross[a,b] += 1
print(f"PRICE_CALIBRE cand_G4open={tot} Cf_vs_real_band_disagree={dis} rate={dis/max(tot,1):.4f}")
print("PRICE_CALIBRE cross rows=Cf_band cols=real_band " + " | ".join(
    f"{BANDS[i][0]}:{list(cross[i])}" for i in range(4)))
# eligible share by Cf band (signal days in window)
elig_band = [int((elig[S-1:E-1] & (Cf[S-1:E-1]>=lo) & (Cf[S-1:E-1]<hi)).sum()) for _,lo,hi in BANDS]
elig_tot = sum(elig_band)
print("ELIG_SHARE " + " ".join(f"{BANDS[i][0]}={elig_band[i]}({elig_band[i]/elig_tot:.4f})" for i in range(4)))

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0025,0.005,0.01), record=False):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds),nc)); mdd = np.zeros((len(seeds),nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); trades = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((end-start+1,nc)); tl = 0
        for t in range(start,end+1):
            for j in range(K):
                i = hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross = P[t,i]/P[ent[j],i]-1
                    cap[j] *= (1+gross-costs); tl += 1
                    if record: trades.append((seed,ent[j],t,i,gross))
                    hold[j] = -1
            if t<end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j]<0]
                if free:
                    held = set(h for h in hold if h>=0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start] = sum(1 for h in hold if h>=0)
            v = cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j] = cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start] = v.sum(0)
        fin[si]=eq[-1]; pk2=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk2-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=trades)

def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")
dd = np.array(days[S:E+1]); wk={}
for i,x in enumerate(dd[1:]):
    k=dt.date.fromisoformat(x).isocalendar()[:2]; wk[k]=wk.get(k,0)+mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly_t(curves):
    out={}; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)
    for i,x in enumerate(dd[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[:,i]
    wa=np.array([out[k] for k in sorted(out)])
    tt,pp=stats.ttest_1samp(wa.mean(1)-br,0)
    return len(br),np.mean(wa.mean(1)-br),tt,pp
def ncand_of(cand,gate=above,s0=S,e0=E):
    return sum(len(cand[t]) for t in range(s0,e0) if gate[t] and cand[t] is not None)
def full_line(tag,cand,gate=above,record=False):
    o=run_port(cand,gate,range(30),record=record)
    print(f"FULL {tag} cand_gateopen={ncand_of(cand,gate)} cand_days={sum(1 for t in range(S,E) if gate[t] and cand[t] is not None)}: " +
          " | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"])) +
          f" occ_mean={o['occ'].mean():.2f}",flush=True)
    nw,md,tt,pp=weekly_t(o["curves"][:,:,1])
    print(f"WEEKLY {tag} vs EW: n_weeks={nw} mean_diff={md:.5f} t={tt:.2f} p={pp:.4f}",flush=True)
    return o

segs=[]
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    segs.append((seg,days.index(next(x for x in days if x>=a)),max(i for i,x in enumerate(days) if x<=b)))
years=[]
for y in range(2021,2027):
    s0=S if y==2021 else days.index(next(x for x in days if x>=f"{y}-01-01"))
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    years.append((y,s0,e0))

# event-level fwd10 (entry t close -> t+10 close, no defer; diagnostic)
print("EVENT fwd10 gross per G4-open candidate (t->t+10 close, no defer/cost):")
for bi,(nm,lo,hi) in enumerate(BANDS):
    rets=[]; 
    for t in range(S,E-10):
        if above[t] and cand_cf[bi][t] is not None:
            rets.extend((P[t+10,cand_cf[bi][t]]/P[t,cand_cf[bi][t]]-1).tolist())
    rets=np.array(rets)
    print(f"EVENT band={nm} n={len(rets)} mean={rets.mean():.4f} med={np.median(rets):.4f} "
          f"win={(rets>0).mean():.4f} p10={np.percentile(rets,10):.4f} p90={np.percentile(rets,90):.4f} "
          f"mean_net05={rets.mean()-0.005:.4f}")
rets=[]
for t in range(S,E-10):
    if above[t] and cand_all[t] is not None:
        rets.extend((P[t+10,cand_all[t]]/P[t,cand_all[t]]-1).tolist())
rets=np.array(rets)
print(f"EVENT band=ALL n={len(rets)} mean={rets.mean():.4f} med={np.median(rets):.4f} win={(rets>0).mean():.4f} mean_net05={rets.mean()-0.005:.4f}")

cand_tot = ncand_of(cand_all)
print(f"CAND_SHARE total_G4open={cand_tot} " + " ".join(
    f"{BANDS[i][0]}={ncand_of(cand_cf[i])}({ncand_of(cand_cf[i])/cand_tot:.4f})" for i in range(4)))
print(f"CAND_SHARE_REAL total_G4open={cand_tot} " + " ".join(
    f"{BANDS[i][0]}={ncand_of(cand_real[i])}({ncand_of(cand_real[i])/cand_tot:.4f})" for i in range(4)))

base_o = full_line("baseline_ALL", cand_all, record=True)
# picked share in baseline by signal-day Cf band
pick_band=np.zeros(4,int); pick_tot=0
seen=set()
for seed,en,ex,i,g in base_o["trades"]:
    b=band_of(Cf[en-1],np.array([i]))[0]
    if b>=0: pick_band[b]+=1
    pick_tot+=1
print(f"PICKED_SHARE baseline pooled30seeds n={pick_tot} " + " ".join(
    f"{BANDS[i][0]}={pick_band[i]}({pick_band[i]/pick_tot:.4f})" for i in range(4)))

primary={}
for bi,(nm,lo,hi) in enumerate(BANDS):
    o=full_line(f"band_{nm}",cand_cf[bi],record=True); primary[nm]=o
    for seg,s0,e0 in segs:
        os_=run_port(cand_cf[bi],above,range(30),start=s0,end=e0)
        print(f"SEGMENT {seg} band_{nm} standalone: "+" | ".join(f"{c} {summ(os_,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+
              f" occ={os_['occ'].mean():.2f} cand={ncand_of(cand_cf[bi],above,s0,e0)}",flush=True)
    for y,s0,e0 in years:
        oy=run_port(cand_cf[bi],above,range(30),start=s0,end=e0)
        print(f"YEAR {y} band_{nm} cand={ncand_of(cand_cf[bi],above,s0,e0)}: "+
              " | ".join(f"{c} {summ(oy,ci)}" for ci,c in enumerate(["0.25%","0.5%","1%"]))+
              f" occ={oy['occ'].mean():.2f}",flush=True)
    # best/worst 10 unique (entry,sym) pooled trades, gross
    uniq={}
    for seed,en,ex,i,g in o["trades"]: uniq[(en,i)]=(en,ex,i,g)
    tr=sorted(uniq.values(),key=lambda x:x[3])
    print(f"TRADES band_{nm} unique={len(tr)} gross_mean={np.mean([x[3] for x in tr]):.4f} "
          f"gross_med={np.median([x[3] for x in tr]):.4f} win={np.mean([x[3]>0 for x in tr]):.4f}")
    for tag,sel in (("WORST10",tr[:10]),("BEST10",tr[-10:][::-1])):
        print(f"{tag} band_{nm}: "+" ; ".join(
            f"{syms[i]} {days[en]}->{days[ex]} Cf_sig={Cf[en-1,i]:.2f} real_sig={CB[en-1,i]:.2f} gross={g:.4f}"
            for en,ex,i,g in sel))

# variants full only
for bi,(nm,lo,hi) in enumerate(BANDS): full_line(f"V1_realband_{nm}",cand_real[bi])
for bi,(nm,lo,hi) in enumerate(BANDS): full_line(f"V2_entryband_{nm}",cand_entry[bi])
def merge(idxs):
    out=[None]*T
    for t in range(S,E):
        parts=[cand_cf[i][t] for i in idxs if cand_cf[i][t] is not None]
        if parts: out[t]=np.concatenate(parts)
    return out
full_line("V3_merged_3-10",merge([0,1])); full_line("V3_merged_gt10",merge([2,3]))
full_line("V4_drop_gt20_3-20",merge([0,1,2])); full_line("V4_drop_3-5_ge5",merge([1,2,3]))
for bi,(nm,lo,hi) in enumerate(BANDS): full_line(f"V5_cleanG4_band_{nm}",cand_cf[bi],gate=above_clean)
full_line("V5_cleanG4_ALL",cand_all,gate=above_clean)
# V6 band-matched random
rng=np.random.default_rng(999)
for bi,(nm,lo,hi) in enumerate(BANDS):
    rc=[None]*T
    for t in range(S,E):
        if cand_cf[bi][t] is None: continue
        pool=np.where(elig[t-1] & (Cf[t-1]>=lo) & (Cf[t-1]<hi) & exec_t[t] & ~mask[t-1])[0]
        k=min(len(cand_cf[bi][t]),len(pool))
        if k: rc[t]=rng.choice(pool,k,replace=False)
    full_line(f"V6_random_band_{nm}",rc)
print(f"TRIALS 1 baseline + 4 primary bands + 21 variant portfolios (V1x4 V2x4 V3x2 V4x2 V5x5 V6x4) "
      f"= 26 portfolios x 3 costs; primary +2seg+6yr standalone each. No search. "
      f"Elapsed {time.time()-t0:.0f}s. NOTE anchor 2.535含348同日错位; Cf=前复权价非真实价; "
      f"overlapping holds; close slippage未核实; paper only.")
