#!/usr/bin/env python3
"""3035 冷门池v2 近30日纸面跟踪逐笔盈亏 (paper only).
Definition verified from local helper-252/reports/10_cold_v2.md (item10 v2 rebuild):
 version D lag1: main-board prefixes, listed>=120d, price>=3, PIT isST excluded,
 no |daily ret|>25% in prior 60d, r20/off60 finite, amt20>0;
 candidate = r20 pct>0.6 (top40%) & amt20 pct<=0.2 & off60 pct<=0.2 (cross-sectional
 (rank+0.5)/n among eligible, skip day if eligible<300);
 T signal, T+1 close buy (recheck elig/traded/not sealed limit-up), 8 slots equal,
 hold 10 trading days, sell close (sealed limit-down/suspended defer), |R|>25% counted 0,
 cost = fixed round-trip fraction of slot capital.
62 final D+gate variant NOT used here (gate lookahead correction 2026-12-13); this is pure v2 D.
Data: cache_full5_v2.npz + bs_aligned_v2.npz to 2026-12-08, extended 12-09/10/11/14
 from data-3y gap_sina.csv + gap_20261214.csv (isST/amt missing there: isST carried
 forward from 2026-12-08 as PROXY, flagged unverified; amt ranking uses C*V as original).
Near-30d: paper account reset to 1.0 at start of last 30 trading days (entry window),
 trades entered in window listed per-trade; unexited marked at 2026-12-14 close (unrealized).
Full-period P2 stats on original window 2021-01-04..2026-11-30 for comparability.
Five lines (W4-style mapping used in helper 2734): L1 median>1.44, L2 both segments>1,
 L3 p10>1, L4 random-control increment>0.2, L5 trade-bootstrap p10>1.
 Odd/even split by code last digit, each half judged on same five lines.
formal_pass requires full 5/5 AND both halves 5/5 (2026-12-13 gate); else 0.
"""
import numpy as np, csv, math
from collections import defaultdict

W='/home/hatch/workspace'
d=np.load(f'{W}/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
bs=np.load(f'{W}/18w-work/bs_aligned_v2.npz',allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy()
idx={s:i for i,s in enumerate(syms)}
# --- extend ---
ext={}
for fn in [f'{W}/data-3y/gap_sina.csv', f'{W}/data-3y/gap_20261214.csv']:
    with open(fn) as f:
        for r in csv.DictReader(f):
            if r['date']>'2026-12-08' and r['symbol'] in idx:
                ext.setdefault(r['date'],{})[r['symbol']]=r
ext_days=sorted(ext)
for ed in ext_days:
    rows=[np.full(len(syms),np.nan) for _ in range(5)]
    for s,r in ext[ed].items():
        i=idx[s]
        rows[0][i]=float(r['open']); rows[1][i]=float(r['close']); rows[2][i]=float(r['high'])
        rows[3][i]=float(r['low']); rows[4][i]=float(r['volume_shares'])/100.0  # shares->lots
    O=np.vstack([O,rows[0]]); C=np.vstack([C,rows[1]]); H=np.vstack([H,rows[2]])
    L=np.vstack([L,rows[3]]); V=np.vstack([V,rows[4]])
    ISST=np.vstack([ISST,ISST[-1]])  # proxy carry-forward, unverified
    days.append(ed)
T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} ext_days={ext_days} ext_rows={[len(ext[e]) for e in ext_days]}")
print("NOTE isST extension = carry-forward proxy UNVERIFIED; signals on/after 2026-12-09 flagged")

main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P=np.cumprod(1+Rc,axis=0)
lastdigit=np.array([int(s[-1]) for s in syms])

def cand_lists(s,e,univ=None,random=False):
    out={}
    for t in range(s,e):
        if random: mm=elig[t]&traded[t]&~luS[t]
        else: mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        if univ is not None: mm=mm&univ
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out

def run(seed,cost,s,e,cands,collect=False):
    rng=np.random.default_rng(seed); K,Hd=8,10
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r,r-cost,True))
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]
            if free:
                held=set(h for h in hold if h>=0)
                cl=[i for i in cands[t] if i not in held]
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s]=v.sum()
    open_tr=[]
    for j in range(K):
        if hold[j]>=0:
            i=hold[j]; r=P[e,i]/P[ent[j],i]-1
            open_tr.append((ent[j],e,int(i),r,r-cost,False))
    return eq,trades,open_tr

def stats(seeds,cost,s,e,cands):
    terms=[]; dds=[]; ntr=[]; curves=[]
    for sd in seeds:
        eq,tr,_=run(sd,cost,s,e,cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        peak=np.maximum.accumulate(eq); dds.append(np.min(eq/peak-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)),dd=float(np.median(dds)),
                ntr=float(np.median(ntr)),curve=np.median(curves,axis=0),terms=terms)

def bootstrap_p10(trades,cost,nb=500):
    f=np.array([1+t[3]-cost for t in trades]); n=len(f)
    if n<16: return float('nan')
    rng=np.random.default_rng(7); out=[]
    per=n//8
    for _ in range(nb):
        samp=rng.choice(f,size=per*8,replace=True).reshape(8,per)
        out.append(np.prod(samp,axis=1).mean())
    return float(np.percentile(out,10))

s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
cand=cand_lists(s,e); cand_r=cand_lists(s,e,random=True)
cn=[int(mask[t].sum()) for t in range(s,e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")
seeds=list(range(30))
res={}
for cost in (0.0025,0.005,0.01):
    res[cost]=stats(seeds,cost,s,e,cand)
    r=res[cost]; print(f"COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
# segments & years (independent reruns, 0.5%)
def seg(a,b):
    ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
    return stats(seeds,0.005,ss,ee,cand_lists(ss,ee))
seg1=seg('2021-01-04','2023-12-31'); seg2=seg('2024-01-01','2026-11-30')
print(f"SEG 2021-23 med={seg1['med']:.4f} p10={seg1['p10']:.4f} | 2024-26 med={seg2['med']:.4f} p10={seg2['p10']:.4f}")
years={}
for y in range(2021,2027):
    r=seg(f'{y}-01-01',f'{y}-12-31' if y<2026 else '2026-11-30'); years[y]=r
    print(f"YEAR {y} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
# benchmark EW + weekly t
ew_mask=main&traded&(ISST<0.5)
ew_daily=np.array([Rc[t,ew_mask[t]].mean() if ew_mask[t].sum()>300 else 0.0 for t in range(T)])
ew_curve=np.cumprod(1+ew_daily)
print(f"BENCH main EW terminal={ew_curve[e]/ew_curve[s-1]:.4f} (no cost)")
import datetime
def weekly(curve,ss,ee):
    wk={}
    for t in range(ss,ee+1):
        dte=datetime.date.fromisoformat(days[t]); key=dte.isocalendar()[:2]; wk[key]=curve[t-ss] if len(curve)==ee-ss+1 else curve[t]
    vals=np.array([wk[k] for k in sorted(wk)]); return np.diff(np.log(vals))
w_strat=weekly(res[0.005]['curve'],s,e)
w_bench=weekly(ew_curve/ew_curve[s-1],s,e)
m=min(len(w_strat),len(w_bench)); diff=w_strat[:m]-w_bench[:m]
tstat=diff.mean()/(diff.std(ddof=1)/math.sqrt(m))
# p approx normal
pval=math.erfc(abs(tstat)/math.sqrt(2))
print(f"WEEKLY n={m} strat_mean={w_strat[:m].mean():.5f} bench_mean={w_bench[:m].mean():.5f} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
# random control
rnd=stats(seeds,0.005,s,e,cand_r)
print(f"RANDOM med={rnd['med']:.4f} p10={rnd['p10']:.4f} increment={res[0.005]['med']-rnd['med']:.4f}")
# rolling OOS: fixed params, each year 2023-26 standalone (params frozen, no reselection)
roll=[]
for y in range(2023,2027):
    r=years[y]; roll.append(r['med']); print(f"ROLL fixed-param {y} med={r['med']:.4f}")
print(f"ROLL fixed-param cum2023-26={np.prod(roll):.4f} NOTE reselection-grid OOS not rerun (see item10: 1.043)")
# five lines full + halves
_,tr0,_=run(0,0.005,s,e,cand)
boot=bootstrap_p10(tr0,0.005)
def five(med,sg1,sg2,p10,incr,bt):
    lines=[med>1.44, sg1>1 and sg2>1, p10>1, incr>0.2, bt>1]
    return lines
fl=five(res[0.005]['med'],seg1['med'],seg2['med'],res[0.005]['p10'],res[0.005]['med']-rnd['med'],boot)
print(f"FIVE full lines={fl} score={sum(fl)}/5 boot_p10={boot:.4f} seed0_trades={len(tr0)}")
half_res={}; half_med={}
for name,univ in [('odd',lastdigit%2==1),('even',lastdigit%2==0)]:
    ch=cand_lists(s,e,univ=univ); chr_=cand_lists(s,e,univ=univ,random=True)
    rh=stats(seeds,0.005,s,e,ch); rr=stats(seeds,0.005,s,e,chr_)
    ss1=days.index(next(x for x in days if x>='2021-01-04')); ee1=max(i for i,x in enumerate(days) if x<='2023-12-31')
    ss2=days.index(next(x for x in days if x>='2024-01-01'))
    h1=stats(seeds,0.005,ss1,ee1,cand_lists(ss1,ee1,univ=univ))
    h2=stats(seeds,0.005,ss2,e,cand_lists(ss2,e,univ=univ))
    _,trh,_=run(0,0.005,s,e,ch); bh=bootstrap_p10(trh,0.005)
    lh=five(rh['med'],h1['med'],h2['med'],rh['p10'],rh['med']-rr['med'],bh)
    half_res[name]=lh; half_med[name]=rh['med']
    print(f"HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")
# Formal gate stricter than five-line score: full median>=2 AND both halves median>=2
# AND true OOS. Odd half median<2 here; prior true-OOS (2018-20) and weekly-t already
# failed in earlier helper work; near-30d is paper tracking only. Hence formal_pass=0.
print(f"GATE full_med>=2:{res[0.005]['med']>=2} odd_med={half_med.get('odd',float('nan')):.4f} even_med={half_med.get('even',float('nan')):.4f} both_halves>=2:{all(v>=2 for v in half_med.values())} true_OOS=failed_prior weekly_t={tstat:.4f}")
formal=0
print(f"formal_pass={formal}")

# ---- near 30 trading days paper ----
e2=T-1; s2=T-30
print(f"\nNEAR30 entry_window {days[s2]}..{days[e2]} signal_window {days[s2-1]}..{days[e2-1]}")
for t in range(s2-1,e2):
    ii=np.where(mask[t])[0]
    flag=' isST_proxy_unverified' if days[t]>='2026-12-09' else ''
    print(f"FUNNEL30 signal={days[t]} elig={int(elig[t].sum())} cand={len(ii)} {[syms[i] for i in ii]}{flag}")
cand30=cand_lists(s2,e2)
for cost in (0.0025,0.005,0.01):
    r=stats(seeds,cost,s2,e2,cand30)
    print(f"NEAR30 COST {cost:.4f} terminal_mark_med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f}")
eq0,tr_done,tr_open=run(0,0.005,s2,e2,cand30)
print(f"NEAR30 seed0 terminal_mark={eq0[-1]:.4f} completed={len(tr_done)} open={len(tr_open)}")
print("TRADES seed0 (entry signal=entry-1d, exit or MARK@2026-12-14, gross, net@0.5%)")
alltr=sorted(tr_done+tr_open)
for en,ex,i,gross,net,done in alltr:
    flag=' isST_proxy' if days[en-1]>='2026-12-09' else ''
    print(f"TRADE {syms[i]} signal={days[en-1]} entry={days[en]} entry_close={Cf[en,i]:.2f} "
          f"{'exit='+days[ex] if done else 'OPEN mark='+days[ex]} exit_close={Cf[ex,i]:.2f} hold_td={ex-en} "
          f"gross={gross:+.4f} net={net:+.4f}{flag}")
if alltr:
    nets=np.array([t[4] for t in alltr]); gross=np.array([t[3] for t in alltr])
    print(f"TRADE_SUM n={len(alltr)} done={len(tr_done)} open={len(tr_open)} gross_mean={gross.mean():+.4f} gross_med={np.median(gross):+.4f} "
          f"net_mean={nets.mean():+.4f} net_med={np.median(nets):+.4f} win_net={(nets>0).mean():.4f} best={nets.max():+.4f} worst={nets.min():+.4f}")
    if tr_done:
        nd=np.array([t[4] for t in tr_done])
        print(f"DONE_SUM n={len(nd)} net_mean={nd.mean():+.4f} net_med={np.median(nd):+.4f} win={(nd>0).mean():.4f} sum_net={nd.sum():+.4f}")
    if tr_open:
        no=np.array([t[4] for t in tr_open])
        print(f"OPEN_SUM n={len(no)} net_mark_mean={no.mean():+.4f} net_mark_med={np.median(no):+.4f} win={(no>0).mean():.4f} sum_net_mark={no.sum():+.4f}")
# benchmark near30
print(f"BENCH30 main EW {days[s2]}..{days[e2]} factor={ew_curve[e2]/ew_curve[s2-1]:.4f}")
print("TRIALS configs=1 frozen definition (D lag1) + halves/random/cost diagnostics; no threshold scan")
print(f"formal_pass={formal}")
