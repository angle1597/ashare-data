"""1848: signal crowding - same-day candidate count >10 vs <=10, next forward return decay?
62 frozen cold candidate pool (1765/1844 engine verbatim). Event layer only:
each candidate day t (signal t-1, gate above, entry t close as in 62), basket = equal-weight
all buyable (non-sealed luS) candidates that day; per-stock exit first traded non-limit-down
close >= t+10 (62 defer rule), cap e0; days with t+10>e0 excluded (incomplete).
Tier by candidate count that day: <=10 vs >10 (threshold given by task, NOT scanned).
Primary tier count = buyable count; also report all-candidate count tier as sensitivity.
Net = gross - flat cost (0.25/0.5/1%). Weekly clustering: ISO week of entry, week-mean of
daily baskets, t vs 0 and vs EW-market 10d forward; paired weekly diff where both tiers present.
Overlapping 10d windows non-independent. Descriptive only, no passing verdict (292).
Anchor: 62 current 0.5% 30-seed median must = 2.3442 or stop. Data ends 2026-11-30."""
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
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF1848 tier: buyable candidate count on entry day t <=10 vs >10 (task-given, no scan); basket EW buyable cands, entry t close, exit first traded non-dnS close >=t+10 cap e0, t+10>e0 excluded; net=gross-cost flat; sensitivity tier by all-candidate count incl sealed, basket still buyable; also all-cand basket gross for reference")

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
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={pool_days} cand_pool_total={pool_tot}")

# ---- anchor 62 current 0.5% ----
def run62(k,cost=0.005,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1)
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq
fin=np.array([run62(k)[-1] for k in range(30)])
print(f"ANCHOR62 current_0.5 med={np.median(fin):.4f} must=2.3442 match={abs(np.median(fin)-2.3442)<0.00005} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f}")
if abs(np.median(fin)-2.3442)>=0.00005: print("STOP anchor mismatch"); raise SystemExit(1)

# ---- event layer ----
# EW market 10d forward (entry t close to t+10 close, mret cumprod)
lvl_full=np.cumprod(1+mret)
rows=[]
defer_tot=0; stock_tot=0; excl_incomplete=0; excl_allsealed=0
for t in range(s0,e0):
    if cands[t] is None: continue
    if t+10>e0: excl_incomplete+=1; continue
    idx_all=[int(i) for i in cands[t]]
    idx=[i for i in idx_all if not luS[t,i]]
    if not idx: excl_allsealed+=1; continue
    rets=[]; rets_all=[]
    for i in idx_all:
        x=t+10
        while x<e0 and not (traded[x,i] and not dnS[x,i]): x+=1
        r=float(P[x,i]/P[t,i]-1); rets_all.append(r)
        if i in idx:
            rets.append(r); stock_tot+=1
            if x>t+10: defer_tot+=1
    wk=pd.Timestamp(days[t]).strftime("%G-%V")
    rows.append(dict(t=t,date=days[t],yr=int(days[t][:4]),wk=wk,
                     n_all=len(idx_all),n=len(idx),n_sealed=len(idx_all)-len(idx),
                     gross=float(np.mean(rets)),gross_all=float(np.mean(rets_all)),
                     med_stock=float(np.median(rets)),
                     ew10=float(lvl_full[t+10]/lvl_full[t]-1)))
df=pd.DataFrame(rows)
print(f"EVENT days={len(df)} excl_incomplete_t10_gt_e0={excl_incomplete} excl_allsealed={excl_allsealed} stock_obs_buyable={stock_tot} exit_defer={defer_tot} defer_share={defer_tot/stock_tot:.4f} weeks={df.wk.nunique()} date_range={df.date.min()}..{df.date.max()}")
# distribution of counts
for col in ["n","n_all"]:
    v=df[col].values
    print(f"DIST {col} mean={v.mean():.2f} med={np.median(v):.0f} p10={np.percentile(v,10):.0f} p25={np.percentile(v,25):.0f} p75={np.percentile(v,75):.0f} p90={np.percentile(v,90):.0f} p95={np.percentile(v,95):.0f} max={v.max()} "
          f"bins 1:{int((v==1).sum())} 2-5:{int(((v>=2)&(v<=5)).sum())} 6-10:{int(((v>=6)&(v<=10)).sum())} 11-20:{int(((v>=11)&(v<=20)).sum())} 21-50:{int(((v>=21)&(v<=50)).sum())} >50:{int((v>50).sum())} "
          f"le10_days={int((v<=10).sum())} ({(v<=10).mean():.4f}) gt10_days={int((v>10).sum())} ({(v>10).mean():.4f})")
print(f"DIST sealed_per_day mean={df.n_sealed.mean():.3f} days_with_sealed={int((df.n_sealed>0).sum())} sealed_share_pool={df.n_sealed.sum()/df.n_all.sum():.4f}")

def tier_stats(name,sub):
    g=sub.gross.values; ex=g-sub.ew10.values
    # weekly cluster: week mean of daily baskets
    wk=sub.groupby("wk").agg(g=("gross","mean"),ex=("ew10",lambda s: np.nan),n=("gross","size"))
    wk_g=sub.groupby("wk").gross.mean().values
    wk_ex=(sub.assign(ex=ex).groupby("wk").ex.mean()).values
    def tstat(a): return float(a.mean()/(a.std(ddof=1)/np.sqrt(len(a)))) if len(a)>1 and a.std(ddof=1)>0 else float('nan')
    yrs={}
    for y in range(2021,2027):
        s=sub[sub.yr==y]
        yrs[y]=(len(s),float(s.gross.mean()) if len(s) else np.nan,float(s.gross.median()) if len(s) else np.nan)
    seg={}
    for lab,ys in [("21_23",[2021,2022,2023]),("24_26",[2024,2025,2026])]:
        s=sub[sub.yr.isin(ys)]; seg[lab]=(len(s),float(s.gross.mean()),float(s.gross.median()))
    print(f"TIER {name} days={len(sub)} weeks={sub.wk.nunique()} stocks={int(sub.n.sum())} n_per_day_mean={sub.n.mean():.2f} n_per_day_med={sub.n.median():.0f} "
          f"gross_mean={g.mean():.4f} gross_med={np.median(g):.4f} p10={np.percentile(g,10):.4f} p90={np.percentile(g,90):.4f} win={(g>0).mean():.4f} min={g.min():.4f} max={g.max():.4f} "
          f"net025_mean={g.mean()-0.0025:.4f} net05_mean={g.mean()-0.005:.4f} net05_med={np.median(g)-0.005:.4f} net1_mean={g.mean()-0.01:.4f} "
          f"ew10_mean={sub.ew10.mean():.4f} excess_mean={ex.mean():.4f} excess_med={np.median(ex):.4f} "
          f"wk_t_gross={tstat(wk_g):.3f} wk_t_net05={tstat(wk_g-0.005):.3f} wk_t_excess={tstat(wk_ex):.3f} nweeks={len(wk_g)} "
          f"seg21_23 n={seg['21_23'][0]} mean={seg['21_23'][1]:.4f} med={seg['21_23'][2]:.4f} seg24_26 n={seg['24_26'][0]} mean={seg['24_26'][1]:.4f} med={seg['24_26'][2]:.4f} "
          f"yrs="+" ".join(f"{y}:n={yrs[y][0]},mean={yrs[y][1]:.4f},med={yrs[y][2]:.4f}" for y in range(2021,2027)))
    return g,ex,wk_g

for tier_col,label in [("n","buyable_count"),("n_all","allcand_count_sens")]:
    lo=df[df[tier_col]<=10]; hi=df[df[tier_col]>10]
    g_lo,ex_lo,wk_lo=tier_stats(f"{label}_le10",lo)
    g_hi,ex_hi,wk_hi=tier_stats(f"{label}_gt10",hi)
    # paired weekly diff (weeks with both tiers)
    a=lo.groupby("wk").gross.mean(); b=hi.groupby("wk").gross.mean()
    common=a.index.intersection(b.index); diff=(b[common]-a[common]).values
    def tstat(x): return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>1 else float('nan')
    print(f"DIFF {label} gt10_minus_le10 gross_mean_diff={g_hi.mean()-g_lo.mean():.4f} gross_med_diff={np.median(g_hi)-np.median(g_lo):.4f} "
          f"net05_mean_diff={g_hi.mean()-g_lo.mean():.4f} excess_mean_diff={ex_hi.mean()-ex_lo.mean():.4f} win_diff={(g_hi>0).mean()-(g_lo>0).mean():.4f} "
          f"paired_weeks={len(common)} paired_wk_diff_mean={diff.mean():.4f} paired_wk_diff_med={np.median(diff):.4f} paired_wk_t={tstat(diff):.3f} frac_weeks_gt10_better={(diff>0).mean():.4f}")

# all-candidate basket reference (incl sealed at close, unbuyable part)
for lab,sub in [("le10",df[df.n<=10]),("gt10",df[df.n>10])]:
    print(f"REF allcand_basket_{lab} days={len(sub)} gross_all_mean={sub.gross_all.mean():.4f} gross_all_med={sub.gross_all.median():.4f} buyable_gross_mean={sub.gross.mean():.4f}")
# correlation count vs return (descriptive, single pre-set)
print(f"CORR n_vs_gross pearson={df.n.corr(df.gross):.4f} spearman={df.n.corr(df.gross,method='spearman'):.4f} logn_pearson={np.log(df.n).corr(df.gross):.4f} n_vs_ew10 pearson={df.n.corr(df.ew10):.4f}")
# yearly tier counts share
for y in range(2021,2027):
    s=df[df.yr==y]
    print(f"YEAR {y} days={len(s)} le10={int((s.n<=10).sum())} gt10={int((s.n>10).sum())} gt10_share={(s.n>10).mean() if len(s) else np.nan:.4f} n_mean={s.n.mean() if len(s) else np.nan:.2f}")
print("TRIALS1848 tiers=2 (threshold 10 task-given, no scan) + 1 sensitivity tier-definition (all-cand count) + allcand basket ref; costs 3 flat; new_param_search=0; overlapping 10d windows non-independent, weekly clustering reported; no split-half, no passing verdict (292)")
print("NOTE1848 basket EW all buyable candidates != 62 single random pick with occupancy/pend; crowding days may proxy market/gate regime and pool dilution, descriptive not causal; sealed excluded from basket (unbuyable at close, cf 1844), sealed share small; EW10 control no cost, no defer.")
