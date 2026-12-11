#!/usr/bin/env python3
"""Item 310: capacity curve of strategy 62 under a per-ticket turnover cap.
62 = cold picks (r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2) + gate (main-board
EQW level above 20d MA on entry day), 8 slots, T signal / T+1 close buy, hold 10d
close sell (sealed limit-down/suspension defer), costs 0.25/0.5/1% round-trip.
Engine/data identical to item 292 (cache_full5_v2 + bs_aligned_v2 point-in-time isST).

Capacity arms: capital in {50k, 500k, 5,000k} CNY x cap in {1%,2%,5%} of entry-day
turnover, plus unconstrained baseline. FROZEN constraint rule:
  - ticket amount = slot equity at entry on the 0.5%-cost track x capital
    (initially capital/8; compounds with the slot, so capacity tightens as it grows);
  - entry-day turnover = bs_aligned_v2 amt (daily_bs amount, CNY) of that stock/day;
    missing/zero amt fails the cap;
  - if ticket > cap x turnover: SKIP that candidate and fill the slot with the next
    candidate from the same day's cold pool (random order, separate rng stream);
    if no remaining candidate passes (or pool exhausted), slot stays CASH that day
    and retries next gate-open day. No partial fills.
Initial picks use rng seed=k exactly as item 292 (paired with baseline); replacement
ordering uses rng seed=20000+k. 30 seeds. One sensitivity arm: 5,000k x 1% with ticket
fixed at initial capital/8 (no compounding) to isolate the compounding effect.
Sell side is NOT capped (limitation). Trials: 1 rule x 10 arms + 1 sensitivity, no search.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
AMT_BS = bs["amt"].astype(float)          # daily_bs amount, CNY (entry-day turnover)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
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

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open_entry_days={int(above[S:E].sum())}/{(E-S)}")

def run(capital=None, cap_frac=None, fixed_ticket=False, K=8, Hd=10,
        costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    cold=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; occ=np.zeros((nsim,end-start+1))
    st=dict(attempts=0,skipped=0,repl_examined=0,repl_filled=0,cash_left=0,amt_missing=0)
    part=[]  # participation ticket/turnover at 50k-capital scale, filled trades (baseline diag)
    for k in range(nsim):
        rngc=np.random.default_rng(k); rngr=np.random.default_rng(20000+k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+r-np.array(costs)); hold[j]=-1; tl+=1
            if t<end and above[t] and cold[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cold[t] if i not in held]
                    pick=list(rngc.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                    pick=[int(i) for i in pick]
                    def ticket(j):
                        return capital/K if fixed_ticket else cap[j,1]*capital
                    def passes(j,i):
                        a=AMT_BS[t,i]
                        if not (np.isfinite(a) and a>0):
                            st['amt_missing']+=1; return False
                        return ticket(j) <= cap_frac*a
                    queue=[]
                    for j,i in zip(free,pick):
                        if cap_frac is None:
                            hold[j]=i; ent[j]=t; exd[j]=t+Hd
                            a=AMT_BS[t,i]
                            if np.isfinite(a) and a>0: part.append(cap[j,1]*50000.0/a)
                        else:
                            st['attempts']+=1
                            if passes(j,i):
                                hold[j]=i; ent[j]=t; exd[j]=t+Hd
                            else:
                                st['skipped']+=1; queue.append(j)
                    if queue:
                        rest=[i for i in cl if i not in pick]
                        if rest: rest=[rest[q] for q in rngr.permutation(len(rest))]
                        for j in queue:
                            filled=False
                            for i in list(rest):
                                st['repl_examined']+=1
                                if passes(j,i):
                                    hold[j]=i; ent[j]=t; exd[j]=t+Hd
                                    rest.remove(i); st['repl_filled']+=1; filled=True; break
                            if not filled: st['cash_left']+=1
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=tl
        curves.append(eq)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,st=st,part=np.array(part))

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

def skipstr(o):
    s=o['st']
    if s['attempts']==0: return "skip_rate=NA"
    return (f"attempts/seed={s['attempts']/30:.0f} skip_rate={s['skipped']/s['attempts']:.4f} "
            f"repl_filled/seed={s['repl_filled']/30:.1f} cash_left/seed={s['cash_left']/30:.1f} "
            f"repl_examined/seed={s['repl_examined']/30:.1f} amt_missing={s['amt_missing']}")

# candidate-pool turnover diagnostic (gate-open entry days, fixed initial tickets)
pool_amt=[]
for t in range(S,E):
    if above[t]:
        idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        a=AMT_BS[t,idx]; pool_amt.extend(a[np.isfinite(a)&(a>0)].tolist())
pool_amt=np.array(pool_amt)
print(f"POOL cold candidates gate-open entry days: n={len(pool_amt)} entry-day turnover CNY "
      f"p10={np.percentile(pool_amt,10):.3g} med={np.median(pool_amt):.3g} p90={np.percentile(pool_amt,90):.3g}")
for capital in (50000,500000,5000000):
    tk=capital/8
    print(f"POOL pass share fixed ticket={tk:.0f}: " +
          " ".join(f"cap{int(c*100)}%={np.mean(tk<=c*pool_amt):.4f}" for c in (0.01,0.02,0.05)))

ARMS=[("base_unconstrained",None,None,False)]
for capital in (50000,500000,5000000):
    for c in (0.01,0.02,0.05):
        ARMS.append((f"cap{capital//10000}wan_{int(c*100)}pct",capital,c,False))
ARMS.append(("sens_cap500wan_1pct_fixedticket",5000000,0.01,True))

res={}
for tag,capital,c,fx in ARMS:
    o=run(capital,c,fx); res[tag]=o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} "
          f"occ_mean={o['occ'].mean():.2f} {skipstr(o)}",flush=True)

base=res["base_unconstrained"]
part=base['part']
for capital,mult in ((50000,1),(500000,10),(5000000,100)):
    pp=part*mult
    print(f"PARTICIPATION base filled trades capital={capital}: ticket/turnover "
          f"med={np.median(pp):.5f} p90={np.percentile(pp,90):.5f} p99={np.percentile(pp,99):.5f} "
          f"share>1%={np.mean(pp>0.01):.4f} share>2%={np.mean(pp>0.02):.4f} share>5%={np.mean(pp>0.05):.4f} n={len(pp)}")

for tag,capital,c,fx in ARMS[1:]:
    o=res[tag]
    for ci,cl in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
        d=o['fin'][:,ci]-base['fin'][:,ci]
        print(f"PAIRED {tag}-base cost {cl}: diff_med={np.median(d):.3f} ratio_med={np.median(o['fin'][:,ci]/base['fin'][:,ci]):.3f} "
              f"share_seeds_above_base={np.mean(d>0):.3f}")

dd=np.array(days[S:E+1])
for tag in ("base_unconstrained","cap50wan_1pct","cap500wan_1pct","cap500wan_5pct"):
    cur=res[tag]['curves'][:,:,1]; yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    for tag,capital,c,fx in ARMS:
        o=run(capital,c,fx,start=s0,end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)} {skipstr(o)}",flush=True)

def weekly(o,ci=1):
    cur=o['curves'][:,:,ci]; out={}
    lr=np.diff(np.log(cur),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])
wb=weekly(base)
wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
for tag,capital,c,fx in ARMS:
    w=weekly(res[tag])
    t1,p1=stats.ttest_1samp(w.mean(1)-br,0)
    line=f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={np.mean(w.mean(1)-br):.5f} t={t1:.2f} p={p1:.4f}"
    if tag!="base_unconstrained":
        t2,p2=stats.ttest_1samp(w.mean(1)-wb.mean(1),0)
        line+=f" | vs base: mean_diff={np.mean(w.mean(1)-wb.mean(1)):.5f} t={t2:.2f} p={p2:.4f}"
    print(line)
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print("NOTE: skip+next-candidate, no partial fills; ticket=slot equity(0.5% track)xcapital unless fixedticket; "
      "sell side uncapped; close-fill slippage/impact beyond cap 未核实; pooled attempts overlap seeds, not independent.")
