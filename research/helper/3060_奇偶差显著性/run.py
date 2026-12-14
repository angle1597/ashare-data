#!/usr/bin/env python3
"""3060 冷门奇偶前向收益差显著性 (paper only, 只检验不调参).
Reuses 3051 run.py engine/definition verbatim; adds candidate fwd-10d
odd-even diff bootstrap (iid / date-cluster / 20d&60d calendar-block),
yearly diffs, Welch t, non-overlap offset sensitivity. formal_pass=0.
Engine/definition reused verbatim from 3037 run.py (cold v2 D lag1, 8 slots,
hold 10d, 30 seeds, odd/even split by code last digit).
Attribution: odd/even candidate counts, price-band dist, amt20 dist,
prefix composition, candidate fwd-10d returns, yearly odd/even terminal diff,
candidate overlap. Local npz fields: O/C/H/L/V + isST/amt only ->
industry / market-cap = UNVERIFIED (no field), not fabricated.
formal_pass=0 because odd-half median 1.8850<2 (2026-12-13 gate). No tuning.
"""
import numpy as np, csv, math, datetime
from collections import Counter

W='/home/hatch/workspace'
d=np.load(f'{W}/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
bs=np.load(f'{W}/18w-work/bs_aligned_v2.npz',allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
print(f"FIELDS cache={list(d.files)} bs={list(bs.files)} industry=NONE mktcap=NONE -> UNVERIFIED")
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy()
idx={s:i for i,s in enumerate(syms)}
ext={}
for fn in [f'{W}/data-3y/gap_sina.csv', f'{W}/data-3y/gap_20261214.csv']:
    with open(fn) as f:
        for r in csv.DictReader(f):
            if r['date']>'2026-12-08' and r['symbol'] in idx:
                ext.setdefault(r['date'],{})[r['symbol']]=r
for ed in sorted(ext):
    rows=[np.full(len(syms),np.nan) for _ in range(5)]
    for s_,r in ext[ed].items():
        i=idx[s_]
        rows[0][i]=float(r['open']); rows[1][i]=float(r['close']); rows[2][i]=float(r['high'])
        rows[3][i]=float(r['low']); rows[4][i]=float(r['volume_shares'])/100.0
    O=np.vstack([O,rows[0]]); C=np.vstack([C,rows[1]]); H=np.vstack([H,rows[2]])
    L=np.vstack([L,rows[3]]); V=np.vstack([V,rows[4]])
    ISST=np.vstack([ISST,ISST[-1]]); days.append(ed)
T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} (ext beyond window unused)")

main=np.array([s_[2:5] in ('600','601','603','605','000','001','002','003') for s_ in syms])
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
lastdigit=np.array([int(s_[-1]) for s_ in syms])
odd_u=lastdigit%2==1; even_u=~odd_u

def cand_lists(s,e,univ=None,random=False):
    out={}
    for t in range(s,e):
        mm=(elig[t]&traded[t]&~luS[t]) if random else (mask[t-1]&traded[t]&elig[t]&~luS[t])
        if univ is not None: mm=mm&univ
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out

def run(seed,cost,s,e,cands):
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
    return eq,trades

def stats(seeds,cost,s,e,cands):
    terms=[];dds=[];ntr=[];curves=[]
    for sd in seeds:
        eq,tr=run(sd,cost,s,e,cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        peak=np.maximum.accumulate(eq); dds.append(np.min(eq/peak-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)),dd=float(np.median(dds)),
                ntr=float(np.median(ntr)),curve=np.median(curves,axis=0),terms=terms)

def bootstrap_p10(trades,cost,nb=500):
    f=np.array([1+t[3]-cost for t in trades]); n=len(f)
    if n<16: return float('nan')
    rng=np.random.default_rng(7); out=[]; per=n//8
    for _ in range(nb):
        samp=rng.choice(f,size=per*8,replace=True).reshape(8,per)
        out.append(np.prod(samp,axis=1).mean())
    return float(np.percentile(out,10))

s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
seeds=list(range(30))
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
cand=cand_lists(s,e); cand_r=cand_lists(s,e,random=True)
cn=[int(mask[t].sum()) for t in range(s,e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")
res={}
for cost in (0.0025,0.005,0.01):
    res[cost]=stats(seeds,cost,s,e,cand); r=res[cost]
    print(f"COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
def seg_idx(a,b):
    return (days.index(next(x for x in days if x>=a)),
            max(i for i,x in enumerate(days) if x<=b))
def seg(a,b,univ=None):
    ss,ee=seg_idx(a,b); return stats(seeds,0.005,ss,ee,cand_lists(ss,ee,univ=univ))
seg1=seg('2021-01-04','2023-12-31'); seg2=seg('2024-01-01','2026-11-30')
print(f"SEG 2021-23 med={seg1['med']:.4f} p10={seg1['p10']:.4f} | 2024-26 med={seg2['med']:.4f} p10={seg2['p10']:.4f}")
years={y:seg(f'{y}-01-01',f'{y}-12-31' if y<2026 else '2026-11-30') for y in range(2021,2027)}
for y,r in years.items(): print(f"YEAR {y} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")

# ---- halves (replicate 3037) + yearly halves ----
half={}
for name,univ in [('odd',odd_u),('even',even_u)]:
    ch=cand_lists(s,e,univ=univ); chr_=cand_lists(s,e,univ=univ,random=True)
    rh=stats(seeds,0.005,s,e,ch); rr=stats(seeds,0.005,s,e,chr_)
    h1=seg('2021-01-04','2023-12-31',univ); h2=seg('2024-01-01','2026-11-30',univ)
    _,trh=run(0,0.005,s,e,ch); bh=bootstrap_p10(trh,0.005)
    yh={y:seg(f'{y}-01-01',f'{y}-12-31' if y<2026 else '2026-11-30',univ) for y in range(2021,2027)}
    half[name]=dict(r=rh,rand=rr,h1=h1,h2=h2,boot=bh,years=yh,cands=ch,tr0=trh)
    lines=[rh['med']>1.44,h1['med']>1 and h2['med']>1,rh['p10']>1,rh['med']-rr['med']>0.2,bh>1]
    print(f"HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lines} score={sum(lines)}/5")
    # seed0 trade-level
    tr=np.array([t[3] for t in trh])
    print(f"TRADE0 {name} n={len(tr)} gross_mean={tr.mean():+.4f} gross_med={np.median(tr):+.4f} win={(tr>0).mean():.4f} net_mean={tr.mean()-0.005:+.4f}")
print(f"HALFDIFF full odd-even med={half['odd']['r']['med']-half['even']['r']['med']:+.4f} ratio={half['odd']['r']['med']/half['even']['r']['med']:.4f} seg21-23 diff={half['odd']['h1']['med']-half['even']['h1']['med']:+.4f} seg24-26 diff={half['odd']['h2']['med']-half['even']['h2']['med']:+.4f}")
for y in range(2021,2027):
    o,ev=half['odd']['years'][y],half['even']['years'][y]
    print(f"YEARDIFF {y} odd_med={o['med']:.4f} odd_p10={o['p10']:.4f} even_med={ev['med']:.4f} even_p10={ev['p10']:.4f} diff={o['med']-ev['med']:+.4f} ratio={o['med']/ev['med']:.4f} full_med={years[y]['med']:.4f}")

# ---- candidate composition (signal day t in [s,e), mask[t]) ----
def comp(name,univ):
    ts=[];ii_all=[]
    for t in range(s,e):
        ii=np.where(mask[t]&univ)[0]
        if len(ii): ts.append((t,ii)); ii_all.append(ii)
    flat=np.concatenate(ii_all) if ii_all else np.array([],int)
    tt=np.concatenate([np.full(len(ii),t) for t,ii in ts]) if ts else np.array([],int)
    perday=np.array([int((mask[t]&univ).sum()) for t in range(s,e)])
    price=Cf[tt,flat]; amt=amt20[tt,flat]; rr=r20[tt,flat]; off=off60[tt,flat]
    bands=[(3,5),(5,10),(10,20),(20,50),(50,1e9)]
    bshare=[float(((price>=a)&(price<b)).mean()) for a,b in bands]
    pref=Counter(syms[i][2:5] for i in flat)
    elig_perday=np.array([int((elig[t]&univ).sum()) for t in range(s,e)])
    print(f"COMP {name} cand_obs={len(flat)} uniq_syms={len(set(flat.tolist()))} cand/day med={np.median(perday):.1f} mean={perday.mean():.2f} zero_days={int((perday==0).sum())}/{len(perday)} elig/day med={np.median(elig_perday):.0f} cand_rate_of_elig={len(flat)/max(1,int(sum(int((elig[t]&univ).sum()) for t in range(s,e)))):.5f}")
    print(f"PRICE {name} med={np.median(price):.2f} p25={np.percentile(price,25):.2f} p75={np.percentile(price,75):.2f} bands[3-5,5-10,10-20,20-50,50+]="+" ".join(f"{x:.4f}" for x in bshare))
    print(f"AMT20 {name} med={np.median(amt):.1f} p25={np.percentile(amt,25):.1f} p75={np.percentile(amt,75):.1f} mean={amt.mean():.1f} (unit=C*V_lots=100CNY)")
    print(f"FEAT {name} r20 med={np.median(rr):+.4f} mean={rr.mean():+.4f} | off60 med={np.median(off):+.4f} mean={off.mean():+.4f}")
    print(f"PREFIX {name} "+" ".join(f"{k}:{pref.get(k,0)/len(flat):.4f}" for k in ('600','601','603','605','000','001','002','003')))
    # candidate fwd return: entry t+1 close -> t+11 close (P ratio, |R|>25% clipped 0 in P)
    ok=(tt+11<=e)
    fwd=P[tt[ok]+11,flat[ok]]/P[tt[ok]+1,flat[ok]]-1
    print(f"FWD10 {name} n={len(fwd)} mean={fwd.mean():+.4f} med={np.median(fwd):+.4f} win={(fwd>0).mean():.4f} p10={np.percentile(fwd,10):+.4f} p90={np.percentile(fwd,90):+.4f}")
    # yearly cand obs + fwd
    for y in range(2021,2027):
        m=np.array([days[t][:4]==str(y) for t in tt])
        ok_y=m.copy(); ok_y[tt+11>e]=False
        fy=P[tt[ok_y]+11,flat[ok_y]]/P[tt[ok_y]+1,flat[ok_y]]-1 if ok_y.sum() else np.array([np.nan])
        print(f"COMPYEAR {name} {y} cand_obs={int(m.sum())} uniq={len(set(flat[m].tolist()))} price_med={np.median(price[m]) if m.sum() else float('nan'):.2f} amt20_med={np.median(amt[m]) if m.sum() else float('nan'):.1f} fwd10_n={int(ok_y.sum())} fwd10_mean={np.nanmean(fy):+.4f} fwd10_med={np.nanmedian(fy):+.4f}")
    return set(flat.tolist()), len(flat)
odd_syms,n_odd=comp('odd',odd_u)
even_syms,n_even=comp('even',even_u)
print(f"OVERLAP uniq_odd={len(odd_syms)} uniq_even={len(even_syms)} intersect={len(odd_syms&even_syms)} (disjoint by construction: code last digit) cand_obs odd={n_odd} even={n_even} odd_share={n_odd/(n_odd+n_even):.4f}")
# entry-eligible counts (cand_lists level)
for name in ('odd','even'):
    ch=half[name]['cands']; tot=sum(len(v) for v in ch.values())
    print(f"ENTRYCAND {name} total={tot} days_with={len(ch)} per_day_mean={tot/(e-s):.2f}")
# universe base
print(f"UNIV main_syms={int(main.sum())} odd={int((main&odd_u).sum())} even={int((main&even_u).sum())} all_syms={N} odd_all={int(odd_u.sum())} even_all={int(even_u.sum())}")


# ---- 3060 significance: candidate fwd-10d odd-even diff (only test, no tuning) ----
# Candidate obs: signal day t in [s,e), mask[t], fwd = P[t+11]/P[t+1]-1, t+11<=e (3051 FWD10口径)
obs_t=[]; obs_i=[]
for t in range(s,e):
    if t+11>e: continue
    ii=np.where(mask[t])[0]
    if len(ii): obs_t.append(np.full(len(ii),t)); obs_i.append(ii)
OT=np.concatenate(obs_t); OI=np.concatenate(obs_i)
FWD=P[OT+11,OI]/P[OT+1,OI]-1
ISODD=odd_u[OI]
YR=np.array([int(days[t][:4]) for t in OT])
fo,fe=FWD[ISODD],FWD[~ISODD]
diff_obs=float(fo.mean()-fe.mean())
print(f"SIGBASE n_odd={len(fo)} n_even={len(fe)} mean_odd={fo.mean():+.6f} mean_even={fe.mean():+.6f} diff_odd_even={diff_obs:+.6f} med_odd={np.median(fo):+.6f} med_even={np.median(fe):+.6f} med_diff={np.median(fo)-np.median(fe):+.6f} sd_odd={fo.std(ddof=1):.6f} sd_even={fe.std(ddof=1):.6f} win_odd={(fo>0).mean():.4f} win_even={(fe>0).mean():.4f} win_diff={(fo>0).mean()-(fe>0).mean():+.4f}")
sp=math.sqrt(((len(fo)-1)*fo.var(ddof=1)+(len(fe)-1)*fe.var(ddof=1))/(len(fo)+len(fe)-2))
print(f"SIGEFFECT cohen_d={diff_obs/sp:+.4f} pooled_sd={sp:.6f}")
# Welch t (iid assumption; anti-conservative under overlap/clustering, reference only)
se_w=math.sqrt(fo.var(ddof=1)/len(fo)+fe.var(ddof=1)/len(fe))
t_w=diff_obs/se_w; p_w=math.erfc(abs(t_w)/math.sqrt(2))
print(f"WELCH iid_assumption diff={diff_obs:+.6f} se={se_w:.6f} t={t_w:.4f} p_norm_approx={p_w:.4f} ci95=[{diff_obs-1.96*se_w:+.6f},{diff_obs+1.96*se_w:+.6f}]")

def boot_summary(name,diffs,obs):
    lo,hi=np.percentile(diffs,[2.5,97.5]); lo90,hi90=np.percentile(diffs,[5,95])
    # centered two-sided bootstrap p: P(|diff*-obs|>=|obs|)
    p_c=float((np.abs(diffs-obs)>=abs(obs)).mean())
    print(f"BOOT {name} B={len(diffs)} diff={obs:+.6f} boot_mean={diffs.mean():+.6f} boot_se={diffs.std(ddof=1):.6f} ci95=[{lo:+.6f},{hi:+.6f}] ci90=[{lo90:+.6f},{hi90:+.6f}] p_centered={p_c:.4f} frac_le0={(diffs<=0).mean():.4f} frac_ge0={(diffs>=0).mean():.4f}")
    return lo,hi,p_c

B=10000; rng=np.random.default_rng(3060)
# iid two-sample bootstrap (mean + median + win), chunked
d_mean=np.empty(B); d_med=np.empty(B); d_win=np.empty(B)
for b0 in range(0,B,1000):
    bb=min(1000,B-b0)
    so=fo[rng.integers(0,len(fo),(bb,len(fo)))]; se_=fe[rng.integers(0,len(fe),(bb,len(fe)))]
    d_mean[b0:b0+bb]=so.mean(1)-se_.mean(1)
    d_med[b0:b0+bb]=np.median(so,axis=1)-np.median(se_,axis=1)
    d_win[b0:b0+bb]=(so>0).mean(1)-(se_>0).mean(1)
boot_summary('iid_mean',d_mean,diff_obs)
boot_summary('iid_median',d_med,float(np.median(fo)-np.median(fe)))
boot_summary('iid_winrate',d_win,float((fo>0).mean()-(fe>0).mean()))

def cluster_boot(cluster_id,label,B=10000,seed=3061):
    # resample clusters with replacement; per-cluster odd/even sums+counts pre-aggregated
    uniq,inv=np.unique(cluster_id,return_inverse=True); D=len(uniq)
    osum=np.bincount(inv,weights=np.where(ISODD,FWD,0.0),minlength=D)
    esum=np.bincount(inv,weights=np.where(ISODD,0.0,FWD),minlength=D)
    ocnt=np.bincount(inv,weights=ISODD.astype(float),minlength=D)
    ecnt=np.bincount(inv,weights=(~ISODD).astype(float),minlength=D)
    r=np.random.default_rng(seed); diffs=np.empty(B)
    for b0 in range(0,B,1000):
        bb=min(1000,B-b0); idx=r.integers(0,D,(bb,D))
        diffs[b0:b0+bb]=osum[idx].sum(1)/ocnt[idx].sum(1)-esum[idx].sum(1)/ecnt[idx].sum(1)
    print(f"CLUSTER {label} clusters={D}")
    boot_summary(label,diffs,diff_obs)
    return diffs

# date-cluster: same signal day resampled as unit (cross-section correlation)
cluster_boot(OT,'date_cluster_mean',seed=3061)
# calendar-block: consecutive trading-day blocks of signal date (overlap + regime persistence)
for blk in (20,60):
    cluster_boot((OT-s)//blk,f'block{blk}d_mean',seed=3062+blk)
# stock-cluster sensitivity: same stock repeated candidates
cluster_boot(OI,'stock_cluster_mean',seed=3065)

# non-overlapping signal-date offsets (every 10 trading days), 10 offsets
offs=[]
for off in range(10):
    m=((OT-s)%10==off)
    do=float(FWD[m&ISODD].mean()-FWD[m&~ISODD].mean()); offs.append(do)
    print(f"NONOVERLAP offset={off} n_odd={int((m&ISODD).sum())} n_even={int((m&~ISODD).sum())} diff={do:+.6f}")
offs=np.array(offs)
print(f"NONOVERLAP_SUMMARY offsets=10 diff_mean={offs.mean():+.6f} diff_med={np.median(offs):+.6f} min={offs.min():+.6f} max={offs.max():+.6f} neg_offsets={int((offs<0).sum())}/10")

# yearly diffs: iid Welch ref + date-cluster bootstrap within year
for y in range(2021,2027):
    m=YR==y; yo,ye=FWD[m&ISODD],FWD[m&~ISODD]; dy=float(yo.mean()-ye.mean())
    sey=math.sqrt(yo.var(ddof=1)/len(yo)+ye.var(ddof=1)/len(ye)); ty=dy/sey
    py=math.erfc(abs(ty)/math.sqrt(2))
    print(f"YEARSIG {y} n_odd={len(yo)} n_even={len(ye)} mean_odd={yo.mean():+.6f} mean_even={ye.mean():+.6f} diff={dy:+.6f} med_diff={np.median(yo)-np.median(ye):+.6f} win_diff={(yo>0).mean()-(ye>0).mean():+.4f} welch_t={ty:.4f} welch_p={py:.4f}")
    # date-cluster within year
    sub_t,sub_f,sub_o=OT[m],FWD[m],ISODD[m]
    uniq,inv=np.unique(sub_t,return_inverse=True); D=len(uniq)
    osum=np.bincount(inv,weights=np.where(sub_o,sub_f,0.0),minlength=D)
    esum=np.bincount(inv,weights=np.where(sub_o,0.0,sub_f),minlength=D)
    ocnt=np.bincount(inv,weights=sub_o.astype(float),minlength=D)
    ecnt=np.bincount(inv,weights=(~sub_o).astype(float),minlength=D)
    r=np.random.default_rng(3100+y); diffs=np.empty(B)
    for b0 in range(0,B,1000):
        bb=min(1000,B-b0); idx=r.integers(0,D,(bb,D))
        diffs[b0:b0+bb]=osum[idx].sum(1)/ocnt[idx].sum(1)-esum[idx].sum(1)/ecnt[idx].sum(1)
    lo,hi=np.percentile(diffs,[2.5,97.5]); pc=float((np.abs(diffs-dy)>=abs(dy)).mean())
    print(f"YEARBOOT {y} method=date_cluster B={B} clusters={D} diff={dy:+.6f} boot_se={diffs.std(ddof=1):.6f} ci95=[{lo:+.6f},{hi:+.6f}] p_centered={pc:.4f}")
print("MULTIPLICITY yearly_tests=6 bonferroni_alpha=0.0083 (reference; no threshold scan, no tuning)")
print("SIG_NOTE fwd obs overlap 10d & repeat stocks & same-day cross-section: iid/Welch SE anti-conservative; block/stock-cluster are dependence-robust checks")

# ---- benchmark / weekly t / random / rolling (3037口径, for P2) ----
ret_raw=np.full_like(C,np.nan); ret_raw[1:]=C[1:]/C[:-1]-1
ew_daily=np.zeros(T); ew_n=np.zeros(T,int)
for t in range(1,T):
    m=main&(ISST[t-1]<0.5)&(C[t-1]>=3)&np.isfinite(ret_raw[t])
    ew_n[t]=int(m.sum()); ew_daily[t]=np.nanmean(ret_raw[t,m]) if ew_n[t]>50 else 0.0
ew_curve=np.cumprod(1+ew_daily)
print(f"BENCH main EW terminal={ew_curve[e]/ew_curve[s-1]:.4f} (no cost)")
def weekly(curve,ss,ee):
    wk={}
    for t in range(ss,ee+1):
        key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key]=curve[t-ss] if len(curve)==ee-ss+1 else curve[t]
    vals=np.array([wk[k] for k in sorted(wk)]); return np.diff(np.log(vals))
w1=weekly(res[0.005]['curve'],s,e); w2=weekly(ew_curve/ew_curve[s-1],s,e)
m=min(len(w1),len(w2)); diff=w1[:m]-w2[:m]
tstat=diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval=math.erfc(abs(tstat)/math.sqrt(2))
print(f"WEEKLY n={m} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
rnd=stats(seeds,0.005,s,e,cand_r)
print(f"RANDOM med={rnd['med']:.4f} p10={rnd['p10']:.4f} increment={res[0.005]['med']-rnd['med']:.4f}")
roll=[years[y]['med'] for y in range(2023,2027)]
print("ROLL fixed-param "+" ".join(f"{y}={years[y]['med']:.4f}" for y in range(2023,2027))+f" cum2023-26={np.prod(roll):.4f}")
_,tr0=run(0,0.005,s,e,cand); boot=bootstrap_p10(tr0,0.005)
fl=[res[0.005]['med']>1.44,seg1['med']>1 and seg2['med']>1,res[0.005]['p10']>1,res[0.005]['med']-rnd['med']>0.2,boot>1]
print(f"FIVE full lines={fl} score={sum(fl)}/5 boot_p10={boot:.4f}")
print(f"GATE full_med={res[0.005]['med']:.4f} odd_med={half['odd']['r']['med']:.4f} even_med={half['even']['r']['med']:.4f} odd>=2:{half['odd']['r']['med']>=2} both_halves>=2:{half['odd']['r']['med']>=2 and half['even']['r']['med']>=2}")
print("formal_pass=0")
print("TRIALS configs=1 frozen definition + significance diagnostics; no tuning, no threshold scan")
print("formal_pass=0")
