"""1849: weekday effect of 62 frozen single-stock cold entries (descriptive only).
Reuses 1844/1765 engine verbatim for 62 current arm (flat cost, sealed-first -> pend substitute),
30 seeds, 2021-01-04..2026-11-30. Anchor: 0.5% terminal median 2.3442 must match or stop.
Trades grouped by entry weekday (Mon..Fri); net single-trade return r-cost at 0.25/0.5/1%.
Pooled-seed trades are NOT independent (same stock/date repeated across seeds):
also report dedup (entry_date,stock) unique trades and entry-date-clustered stats
(cluster-mean t + cluster-robust SE t). Yearly + two-segment stability. 0 param search,
no rule change, no passing verdict (292)."""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
wd_all = pd.to_datetime(days).dayofweek.values  # Mon=0
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF1849 62 current verbatim 1844/1765: signal t-1 mask, EW gate above[t-1], empty slot rng(k,t) shuffle pick 1, buy t close; sealed-first (luS) -> pend first non-sealed substitute bought its first buyable close; hold 10 trading days close sell, limit-down/suspension defer; flat roundtrip cost at exit factor (1+r-cost). Entry weekday = actual buy date weekday (pend entries counted on substitute buy date, not signal date).")

# weekly/EW for P2 context
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])

# 62 features verbatim
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS>0), AMTBS/100.0, 0.0),20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
base_elig = traded & (nhist>=120) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0)
def pct_within(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask = elig_b & (pct_within(r20,elig_b)>0.6) & (pct_within(amt_raw,elig_b)<=0.2) & (pct_within(off60,elig_b)<=0.2)
cands=[None]*T
for t in range(s0,e0):
    if not above[t-1]: continue
    idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t]=idx
pool_tot=sum(len(c) for c in cands[s0:e0] if c is not None)
pool_days=sum(1 for c in cands[s0:e0] if c is not None)
cand_wd=[wd_all[t] for t in range(s0,e0) if cands[t] is not None]
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={pool_days} cand_pool_total={pool_tot} "
      f"cand_days_by_wd="+" ".join(f"{n}={cand_wd.count(i)}" for i,n in enumerate(['Mon','Tue','Wed','Thu','Fri'])))

def run62(k,cost,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; cur_sub=False
    eq=np.zeros(e0-s0+1); trades=[]
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost)
            trades.append(dict(seed=k,ent=ent,ex=t,i=hold,r=float(r),is_sub=cur_sub,hold_days=t-ent))
            hold=-1; cur_sub=False
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; cur_sub=True; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,trades

def curve_stats(name,curves):
    fin=curves[:,-1]; ext=np.hstack([np.ones((len(curves),1)),curves])
    mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    eqw=np.cumprod(1+mret[s0:e0+1]); we=weekly(eqw[None,:])[0]; w=weekly(curves)
    t0=[stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))]
    te=[stats.ttest_rel(w[k],we).statistic for k in range(len(curves))]
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    print(f"CELL {name} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"min={fin.min():.4f} max={fin.max():.4f} below1={(fin<1).mean():.4f} ge2={(fin>=2).mean():.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} "
          f"yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={np.median(t0):.3f} wk_tEW_med={np.median(te):.3f} wk_tEW_p10={np.percentile(te,10):.3f} eqw_term={eqw[-1]:.4f} nweeks={len(GROUPS)}")
    return float(np.median(fin))

meds={}; all_trades=None
for cost in [0.0025,0.005,0.01]:
    curves=[]; trs=[]
    for k in range(30):
        eq,tr=run62(k,cost); curves.append(eq); trs+=tr
    meds[cost]=curve_stats(f"62_current_flat{cost}",np.array(curves))
    if cost==0.005: all_trades=trs
ok=abs(meds[0.005]-2.3442)<0.00005
print(f"ANCHOR62 meds={[round(meds[c],4) for c in [0.0025,0.005,0.01]]} must_0.5=2.3442 match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

df=pd.DataFrame(all_trades)
df["ent_date"]=[days[t] for t in df.ent]; df["ex_date"]=[days[t] for t in df.ex]
df["wd"]=wd_all[df.ent.values]; df["ex_wd"]=wd_all[df.ex.values]
df["yr"]=[int(x[:4]) for x in df.ent_date]
NAMES=['Mon','Tue','Wed','Thu','Fri']
print(f"TRADES pooled={len(df)} per_seed_med={df.groupby('seed').size().median():.0f} per_seed_range={df.groupby('seed').size().min()}-{df.groupby('seed').size().max()} "
      f"unique_ent_stock={df.drop_duplicates(['ent','i']).shape[0]} unique_ent_dates={df.ent.nunique()} unique_stocks={df.i.nunique()} "
      f"sub_pooled={int(df.is_sub.sum())} hold_days_med={df.hold_days.median():.0f} hold_gt10={int((df.hold_days>10).sum())}")

def summ(x):
    x=np.asarray(x,float); n=len(x)
    if n==0: return "n=0"
    t=x.mean()/(x.std(ddof=1)/np.sqrt(n)) if n>1 and x.std(ddof=1)>0 else np.nan
    p=2*stats.t.sf(abs(t),n-1) if np.isfinite(t) else np.nan
    return (f"n={n} mean={x.mean():.4f} med={np.median(x):.4f} sd={x.std(ddof=1):.4f} "
            f"t={t:.3f} p={p:.4f} win={(x>0).mean():.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} min={x.min():.4f} max={x.max():.4f}")

# pooled by weekday, three costs (net = r-cost; t shifts with cost)
for cost in [0.0025,0.005,0.01]:
    print(f"WD_POOLED cost={cost} ALL "+summ(df.r-cost))
    for w in range(5):
        sub=df[df.wd==w]
        print(f"WD_POOLED cost={cost} {NAMES[w]} share={len(sub)/len(df):.4f} "+summ(sub.r-cost))

# dedup unique (ent,i): each independent pick once
du=df.drop_duplicates(['ent','i']).copy()
print(f"DEDUP n={len(du)} dup_factor={len(df)/len(du):.3f}")
for cost in [0.0025,0.005,0.01]:
    print(f"WD_DEDUP cost={cost} ALL "+summ(du.r-cost))
    for w in range(5):
        sub=du[du.wd==w]
        print(f"WD_DEDUP cost={cost} {NAMES[w]} share={len(sub)/len(du):.4f} "+summ(sub.r-cost))

# entry-date clustered: cluster = entry date (pooled trades within date averaged);
# cluster-mean t across dates + cluster-robust SE for pooled mean
for cost in [0.005]:
    print(f"WD_CLUSTER cost={cost} (cluster=entry date, pooled trades)")
    for w in range(5):
        sub=df[df.wd==w].copy(); sub["net"]=sub.r-cost
        cm=sub.groupby("ent")["net"].mean()
        # CR SE: meat = sum_g (sum_i e_i)^2, e=resid vs pooled mean; var=meat/n^2 * G/(G-1)
        mu=sub.net.mean(); e=sub.net-mu
        meat=float((e.groupby(sub.ent).sum()**2).sum()); G=sub.ent.nunique(); n=len(sub)
        se_cr=np.sqrt(meat)/n*np.sqrt(G/(G-1)); t_cr=mu/se_cr
        t_cm=cm.mean()/(cm.std(ddof=1)/np.sqrt(len(cm)))
        print(f"WD_CLUSTER {NAMES[w]} dates={G} trades={n} trades_per_date={n/G:.2f} pooled_mean={mu:.4f} "
              f"cluster_mean={cm.mean():.4f} cluster_med={cm.median():.4f} t_cluster_mean={t_cm:.3f} "
              f"se_naive={sub.net.std(ddof=1)/np.sqrt(n):.4f} se_cr={se_cr:.4f} t_cr={t_cr:.3f} "
              f"eff_n_cr={(sub.net.std(ddof=1)/se_cr)**2:.1f}")

# between-weekday tests on dedup (0.5%): ANOVA, Kruskal, max-min spread, pairwise Welch
groups=[(du[du.wd==w].r-0.005).values for w in range(5)]
F,pF=stats.f_oneway(*groups); Hk,pk=stats.kruskal(*groups)
means=np.array([g.mean() for g in groups])
print(f"BETWEEN dedup cost=0.005 ANOVA_F={F:.3f} p={pF:.4f} Kruskal_H={Hk:.3f} p={pk:.4f} "
      f"max_mean={NAMES[int(means.argmax())]}={means.max():.4f} min_mean={NAMES[int(means.argmin())]}={means.min():.4f} spread={means.max()-means.min():.4f}")
gp=[(df[df.wd==w].r-0.005).values for w in range(5)]
F2,pF2=stats.f_oneway(*gp)
print(f"BETWEEN pooled cost=0.005 ANOVA_F={F2:.3f} p={pF2:.4f} (pooled not independent, inflated df)")
for a in range(5):
    for b in range(a+1,5):
        tt,pp=stats.ttest_ind(groups[a],groups[b],equal_var=False)
        print(f"PAIR dedup {NAMES[a]}-{NAMES[b]} diff={means[a]-means[b]:.4f} welch_t={tt:.3f} p={pp:.4f} bonf_p={min(pp*10,1):.4f}")

# segments + yearly (dedup and pooled, 0.5%)
for label,frame in [("DEDUP",du),("POOLED",df)]:
    for seg,lo,hi in [("21_23",2021,2023),("24_26",2024,2026)]:
        f=frame[(frame.yr>=lo)&(frame.yr<=hi)]
        print(f"SEG_{label} {seg} ALL "+summ(f.r-0.005))
        for w in range(5):
            print(f"SEG_{label} {seg} {NAMES[w]} "+summ(f[f.wd==w].r-0.005))
    for y in range(2021,2027):
        f=frame[frame.yr==y]
        cells=[]
        for w in range(5):
            x=(f[f.wd==w].r-0.005).values
            cells.append(f"{NAMES[w]}:n={len(x)},mean={x.mean():.4f}" if len(x) else f"{NAMES[w]}:n=0")
        print(f"YEAR_{label} {y} ALL_n={len(f)} ALL_mean={(f.r-0.005).mean():.4f} "+" ".join(cells))

# rank stability: weekday mean rank per year (dedup)
for y in range(2021,2027):
    f=du[du.yr==y]; mm={w:(f[f.wd==w].r-0.005).mean() for w in range(5) if (f.wd==w).any()}
    order=">".join(NAMES[i] for i in sorted(mm,key=mm.get,reverse=True))+" (n=0 excluded: "+",".join(NAMES[w] for w in range(5) if w not in mm)+")" 
    print(f"RANK_DEDUP {y} {order}")
# entry->exit weekday mapping (hold 10 trading days)
ct=pd.crosstab(df.wd,df.ex_wd,normalize='index')
for w in range(5):
    print(f"EXITWD pooled {NAMES[w]} "+" ".join(f"{NAMES[j]}={ct.loc[w,j]:.3f}" if j in ct.columns else f"{NAMES[j]}=0.000" for j in range(5)))
# per-seed weekday mean dispersion (0.5%): median across seeds of seed-level mean
for w in range(5):
    sm=df[df.wd==w].groupby('seed').apply(lambda g:(g.r-0.005).mean())
    sn=df[df.wd==w].groupby('seed').size()
    print(f"SEEDLEVEL {NAMES[w]} seeds_with={len(sm)}/30 n_per_seed_med={sn.median():.0f} seed_mean_med={sm.median():.4f} seed_mean_p10={sm.quantile(0.1):.4f} seed_mean_p90={sm.quantile(0.9):.4f} frac_seeds_mean_pos={(sm>0).mean():.4f}")
print("TRIALS1849 1 frozen arm x 30 seeds; 5 weekday groups descriptive; costs 0.25/0.5/1% sensitivity only; new_param_search=0; pairwise 10 comparisons Bonferroni printed; no split-half, no passing verdict, no rule change (292)")
print("NOTE1849 pooled trades repeat same (date,stock) across seeds (dup factor printed); dedup still shares entry dates across stocks and overlapping 10d holds, cluster-by-entry-date is the conservative t; weekday confounded with gate/candidate-day availability and exit weekday (10 trading day hold); holidays shift trading weekday composition.")
