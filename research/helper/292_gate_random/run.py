#!/usr/bin/env python3
"""Item 292: gate-closed random substitution. Does the 62 gate (20d MA) have value?
Arms (8 slots, hold 10d, T signal/T+1 close buy, costs 0.25/0.5/1% round-trip):
 A baseline 62 = gate-closed hold cash (no new entries when gate closed; existing holds run to exit)
 B gate-closed random: on gate-closed days fill free slots with random eligible main-board
   non-ST stocks (elig: main/traded/listed>=120/price>=3/point-in-time non-ST/no |R|>25% 60d,
   not sealed limit-up), same 10d hold/exit; gate-open days identical cold picks as A.
 C reference: cold picks with no gate at all.
Cold-pick rng seed=k and random-fill rng seed=10000+k are separate streams, so A and B
share identical cold picks per seed (paired). 30 seeds. Engine identical to item 62/240/289.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs-derived, point-in-time isST).
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)     # sealed limit-up: cannot buy at close
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)    # sealed limit-down: cannot sell
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
# market-wide sealed limit-up / limit-down counts (main board, non-ST)
lu_cnt = (main & ~ISST & luS).sum(1); dn_cnt = (main & ~ISST & dnS).sum(1)

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

def run(mode, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    cold=[None]*T; rand=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t]=idx
        idx=np.where(elig[t] & traded[t] & ~luS[t])[0]
        if len(idx): rand[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; all_trades=[]; occ=np.zeros((nsim,end-start+1))
    for k in range(nsim):
        rngc=np.random.default_rng(k); rngr=np.random.default_rng(10000+k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; typ=['']*K
        eq=np.zeros((end-start+1,nc)); tl=[]
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+r-np.array(costs)); hold[j]=-1; tl.append((ent[j],t,i,r,typ[j]))
            if t<end:
                if mode=='nogate' or above[t]:
                    cands,rng,tp=cold[t],rngc,'cold'
                elif mode=='random_closed':
                    cands,rng,tp=rand[t],rngr,'rand_closed'
                else:
                    cands=None
                if cands is not None:
                    free=[j for j in range(K) if hold[j]<0]
                    if free:
                        held=set(h for h in hold if h>=0)
                        cl=[i for i in cands if i not in held]
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; typ[j]=tp
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),trades=all_trades,occ=occ,start=start,end=end)

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

gate_open=int(above[S:E].sum()); gate_closed=(E-S)-gate_open
# longest closed streak in window
mx=cur=0
for t in range(S,E):
    cur=0 if above[t] else cur+1; mx=max(mx,cur)
print(f"GATE days in entry window: open={gate_open} closed={gate_closed} closed_share={gate_closed/(E-S):.3f} longest_closed_streak_td={mx}")
cn=np.array([int(mask[t].sum()) for t in range(S,E)])
print(f"FUNNEL cold candidates/day med={np.median(cn):.0f} mean={cn.mean():.2f} zero_days={int((cn==0).sum())}")

A=run('cash'); B=run('random_closed'); C=run('nogate')
for tag,o in (("A baseline62 = gate-closed CASH",A),("B gate-closed RANDOM fill",B),("C cold NO-gate reference",C)):
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}",flush=True)
for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
    d=B['fin'][:,ci]-A['fin'][:,ci]; ratio=B['fin'][:,ci]/A['fin'][:,ci]
    print(f"PAIRED B-A cost {c}: diff med={np.median(d):.3f} p10={np.percentile(d,10):.3f} p90={np.percentile(d,90):.3f} "
          f"ratio med={np.median(ratio):.3f} share_seeds_B>A={np.mean(d>0):.3f}")
    d2=C['fin'][:,ci]-A['fin'][:,ci]
    print(f"PAIRED C-A cost {c}: diff med={np.median(d2):.3f} share_seeds_C>A={np.mean(d2>0):.3f}")

# per-trade stats by type (0.5% net), pooled 30 seeds (overlapping, not independent)
for tag,o in (("A",A),("B",B),("C",C)):
    for tp in ('cold','rand_closed'):
        rr=np.array([r-0.005 for tl in o['trades'] for en,ex,i,r,t2 in tl if t2==tp])
        if len(rr): print(f"TRADES {tag} {tp}: pooled_n={len(rr)} per_seed_med={len(rr)/30:.0f} mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f}")
# random-closed trades by entry year
for y in range(2021,2027):
    rr=np.array([r-0.005 for tl in B['trades'] for en,ex,i,r,t2 in tl if t2=='rand_closed' and days[en][:4]==str(y)])
    if len(rr): print(f"TRADES B rand_closed entry {y}: pooled_n={len(rr)} mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f}")

dd=np.array(days[S:E+1])
for tag,o in (("A",A),("B",B)):
    cur=o['curves'][:,:,1]; yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    for tag,mode in (("A cash",'cash'),("B random",'random_closed')):
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(run(mode,start=s0,end=e0),1)}")

# weekly paired t: per-seed weekly log rets averaged across seeds per week
def weekly(o,ci=1):
    cur=o['curves'][:,:,ci]; out={}
    lr=np.diff(np.log(cur),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])  # weeks x seeds
wa,wb=weekly(A),weekly(B)
br=np.zeros(len(wa)); wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
for tag,diff in (("A vs EQW bench",wa.mean(1)-br),("B vs A (gate value, neg=gate helps)",wb.mean(1)-wa.mean(1)),("B vs EQW bench",wb.mean(1)-br)):
    t,p=stats.ttest_1samp(diff,0)
    print(f"WEEKLY {tag}: n={len(diff)} mean_weekly_diff={diff.mean():.5f} t={t:.2f} p={p:.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
fy={}
for y in (2023,2024,2025,2026):
    s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=("2026-11-30" if y==2026 else f"{y}-12-31"))
    fy[y]=(summ(run('cash',start=s0,end=e0),1)["med"],summ(run('random_closed',start=s0,end=e0),1)["med"])
print(f"FIXED-PARAM yearly standalone med 0.5% (A,B) (params full-sample-chosen, NOT rolling OOS): {fy} "
      f"cumA={np.prod([v[0] for v in fy.values()]):.3f} cumB={np.prod([v[1] for v in fy.values()]):.3f}")
print("NOTE: A and 'gate-closed cash' are the same arm by construction. Random pool=elig (tradability filters beyond main/non-ST). "
      "Close-fill slippage 未核实. Pooled trades overlap, not independent.")
