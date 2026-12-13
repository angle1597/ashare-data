"""1845: monthly turnover & actual cost decomposition, 62 frozen single-stock cold pool.
Engine verbatim from 1844/1765 (flat cost, sealed-first -> pend substitute, Hd=10).
Costs 0 (gross) / 0.25 / 0.5 / 1% flat roundtrip deducted at exit factor (1+r-cost).
Anchors must match or stop: 62 current med 0.25/0.5/1% = 2.9899/2.3442/1.4380.
0 new params, no threshold scan, no passing verdict (292). Data ends 2026-11-30.
Turnover defs: roundtrip = 1 trade; notional turnover per roundtrip = 2x NAV (buy+sell,
full-position single stock, approx ignoring price move); holding days = exit-ent
(trading days); empty share = 1 - sum(holding days)/window trading days (entry close
to exit close occupancy; exit day itself counted in holding interval [ent,exit)).
Cost drag: log_drag = log(gross_term)-log(net_term) per seed (paired, same trades);
annualized = log_drag / calendar years; cost share of gross = log_drag/log(gross_term)
(only meaningful when gross_term>1; also arithmetic (gross-net)/(gross-1))."""
import os, warnings, datetime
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
dts = days[s0:e0+1]; ndays = e0-s0+1
cal_years = (datetime.date.fromisoformat(days[e0]) - datetime.date.fromisoformat(days[s0])).days/365.25
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={ndays} cal_years={cal_years:.4f} trading_years252={ndays/252:.4f}")
print("DEF1845 62 current only (1765/1844 verbatim); costs gross0/0.25/0.5/1% flat; trades identical across costs (entry logic cash-independent, verified below); monthly by entry month for entries, exit month for exits/cost; holding days split across calendar months by trading-day date.")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def curve_stats(name, curves, mret):
    fin = curves[:,-1]; ext = np.hstack([np.ones((len(curves),1)), curves])
    mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    eqw = np.cumprod(1+mret[s0:e0+1]); we = weekly(eqw[None,:])[0]; w = weekly(curves)
    t0 = [stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k],we).statistic for k in range(len(curves))]
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    o=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
           mn=float(fin.min()),mx=float(fin.max()),below1=float((fin<1).mean()),ge2=float((fin>=2).mean()),
           mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs,
           eqw=float(eqw[-1]),t0=float(np.median(t0)),te=float(np.median(te)),te_p10=float(np.percentile(te,10)))
    print(f"CELL {name} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} min={o['mn']:.4f} max={o['mx']:.4f} "
          f"below1={o['below1']:.4f} ge2={o['ge2']:.4f} mdd_med={o['mdd_med']:.4f} mdd_worst={o['mdd_worst']:.4f} "
          f"seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={o['t0']:.3f} wk_tEW_med={o['te']:.3f} wk_tEW_p10={o['te_p10']:.3f} eqw_term={o['eqw']:.4f} nweeks={len(GROUPS)}")
    return o, fin, mdd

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
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={pool_days} cand_pool_total={pool_tot}")

def run62(k,cost,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1
    eq=np.zeros(ndays); att=blk=sub=entries=pend_entries=0
    trades=[]  # (ent, exit, i, gross_r)
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost)
            trades.append((ent,t,hold,float(r))); hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1; pend_entries+=1; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; sub+=1
                else:
                    hold=i; ent=t; exd=t+Hd; entries+=1
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    open_at_end = 1 if hold>=0 else 0
    return eq,dict(att=att,blk=blk,sub=sub,entries=entries,pend_entries=pend_entries,
                   trades=trades,open_at_end=open_at_end)

COSTS=[0.0,0.0025,0.005,0.01]
res={}
for cost in COSTS:
    curves=[]; sts=[]
    for k in range(30):
        eq,st=run62(k,cost); curves.append(eq); sts.append(st)
    curves=np.array(curves); o,fin,mdd=curve_stats(f"62_current_flat{cost}",curves,mret)
    res[cost]=dict(o=o,fin=fin,mdd=mdd,sts=sts,curves=curves)
ok=all(abs(res[c]['o']['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR62 meds={[round(res[c]['o']['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)
# trades identical across costs?
same=all(res[c]['sts'][k]['trades']==res[0.0]['sts'][k]['trades'] for c in COSTS for k in range(30))
print(f"TRADES_IDENTICAL_ACROSS_COSTS={same}")
sts=res[0.005]['sts']
ntr=np.array([len(s['trades']) for s in sts],float)
ent_n=np.array([s['entries'] for s in sts],float)
print(f"TURNOVER_TOTAL trades_med={np.median(ntr):.0f} trades_p10={np.percentile(ntr,10):.1f} trades_p90={np.percentile(ntr,90):.1f} trades_min={ntr.min():.0f} trades_max={ntr.max():.0f} "
      f"entries_med={np.median(ent_n):.0f} open_at_end_seeds={sum(s['open_at_end'] for s in sts)}/30 "
      f"trades_per_cal_year_med={np.median(ntr)/cal_years:.2f} trades_per_month_med={np.median(ntr)/(cal_years*12):.3f} "
      f"notional_turnover_per_year_xNAV_med={2*np.median(ntr)/cal_years:.2f} (2x per roundtrip)")
holds=np.array([x[1]-x[0] for s in sts for x in s['trades']],float)
hold_per_seed=np.array([np.mean([x[1]-x[0] for x in s['trades']]) for s in sts])
empty_per_seed=np.array([1-sum(x[1]-x[0] for x in s['trades'])/ndays for s in sts])
gap=[]
for s in sts:
    tr=sorted(s['trades'])
    gap += [tr[j+1][0]-tr[j][1] for j in range(len(tr)-1)]
gap=np.array(gap,float)
print(f"HOLDING pooled_trades={len(holds)} hold_days_mean={holds.mean():.2f} hold_days_med={np.median(holds):.0f} hold_days_p90={np.percentile(holds,90):.0f} hold_days_max={holds.max():.0f} "
      f"hold_eq10_share={(holds==10).mean():.4f} hold_gt10_share={(holds>10).mean():.4f} hold_lt10_share={(holds<10).mean():.4f} "
      f"per_seed_mean_hold_med={np.median(hold_per_seed):.2f} empty_share_med={np.median(empty_per_seed):.4f} empty_share_p10={np.percentile(empty_per_seed,10):.4f} empty_share_p90={np.percentile(empty_per_seed,90):.4f} "
      f"gap_days_mean={gap.mean():.2f} gap_days_med={np.median(gap):.0f} gap0_share={(gap==0).mean():.4f}")
gross_r=np.array([x[3] for s in sts for x in s['trades']],float)
print(f"GROSS_TRADE pooled_n={len(gross_r)} gross_mean={gross_r.mean():.4f} gross_med={np.median(gross_r):.4f} win={(gross_r>0).mean():.4f}")

# ---- monthly ----
months=sorted(set(x[:7] for x in dts))
mdays={mo:sum(1 for x in dts if x[:7]==mo) for mo in months}
print("MONTHLY month trading_days entries_med exits_med hold_days_med empty_share_med entries_pooled exits_pooled")
mrows=[]
for mo in months:
    ent_c=[]; ex_c=[]; hd_c=[]
    for s in sts:
        ent_c.append(sum(1 for x in s['trades'] if days[x[0]][:7]==mo))
        ex_c.append(sum(1 for x in s['trades'] if days[x[1]][:7]==mo))
        hd=0
        for a,b,i,r in s['trades']:
            hd+=sum(1 for t in range(a,b) if days[t][:7]==mo)
        hd_c.append(hd)
    ent_c=np.array(ent_c,float); ex_c=np.array(ex_c,float); hd_c=np.array(hd_c,float)
    empty=1-hd_c/mdays[mo]
    mrows.append((mo,mdays[mo],np.median(ent_c),np.median(ex_c),np.median(hd_c),np.median(empty),ent_c.sum(),ex_c.sum()))
    print(f"MONTH {mo} td={mdays[mo]} entries_med={np.median(ent_c):.1f} exits_med={np.median(ex_c):.1f} hold_days_med={np.median(hd_c):.1f} empty_med={np.median(empty):.4f} entries_pooled={ent_c.sum():.0f} exits_pooled={ex_c.sum():.0f}")
# monthly summary stats (median across months of per-month medians; and pooled-per-seed averages)
print(f"MONTHLY_SUMMARY n_months={len(months)} entries_med_of_month_meds={np.median([r[2] for r in mrows]):.2f} exits_med_of_month_meds={np.median([r[3] for r in mrows]):.2f} "
      f"hold_days_med_of_month_meds={np.median([r[4] for r in mrows]):.1f} empty_med_of_month_meds={np.median([r[5] for r in mrows]):.4f} "
      f"months_zero_entries_med={sum(1 for r in mrows if r[2]==0)} months_entries_ge3_med={sum(1 for r in mrows if r[2]>=3)} "
      f"avg_entries_per_month_per_seed={ntr.mean()/len(months):.3f} avg_exits_per_month_per_seed={ntr.mean()/len(months):.3f}")
# by calendar month-of-year
for mm in range(1,13):
    rows=[r for r in mrows if int(r[0][5:7])==mm]
    print(f"MONTHOFYEAR {mm:02d} n_years={len(rows)} entries_med_avg={np.mean([r[2] for r in rows]):.2f} empty_med_avg={np.mean([r[5] for r in rows]):.4f}")

# ---- cost drag overall + yearly ----
gfin=res[0.0]['fin']
for cost in [0.0025,0.005,0.01]:
    nfin=res[cost]['fin']
    logdrag=np.log(gfin)-np.log(nfin)
    share_log=np.where(gfin>1, logdrag/np.log(gfin), np.nan)
    share_arith=np.where(gfin>1,(gfin-nfin)/(gfin-1),np.nan)
    approx=np.array([sum(-np.log(1-cost/(1+x[3])) for x in s['trades']) for s in sts])
    print(f"COSTDRAG cost={cost} gross_med={np.median(gfin):.4f} net_med={np.median(nfin):.4f} med_ratio_net_gross={np.median(nfin)/np.median(gfin):.4f} "
          f"paired_logdrag_med={np.median(logdrag):.4f} paired_logdrag_p10={np.percentile(logdrag,10):.4f} paired_logdrag_p90={np.percentile(logdrag,90):.4f} "
          f"annualized_logdrag_med={np.median(logdrag)/cal_years:.4f} annualized_pct_drag_med={1-np.exp(-np.median(logdrag)/cal_years):.4f} "
          f"cost_share_gross_log_med={np.nanmedian(share_log):.4f} cost_share_gross_log_p10={np.nanpercentile(share_log,10):.4f} cost_share_gross_log_p90={np.nanpercentile(share_log,90):.4f} "
          f"seeds_gross_gt1={int((gfin>1).sum())}/30 cost_share_arith_med={np.nanmedian(share_arith):.4f} "
          f"per_trade_logdrag_med={np.median(logdrag/ntr):.5f} approx_sum_check_maxabsdiff={np.max(np.abs(approx-logdrag)):.2e} "
          f"naive_ntr_x_cost_med={np.median(ntr)*cost:.4f} gross_log_med={np.median(np.log(gfin)):.4f} net_log_med={np.median(np.log(nfin)):.4f} "
          f"gross_ann_log_med={np.median(np.log(gfin))/cal_years:.4f} net_ann_log_med={np.median(np.log(nfin))/cal_years:.4f}")
# yearly (exit-year factor product per seed)
for y in range(2021,2027):
    n_y=np.array([sum(1 for x in s['trades'] if int(days[x[1]][:4])==y) for s in sts],float)
    ent_y=np.array([sum(1 for x in s['trades'] if int(days[x[0]][:4])==y) for s in sts],float)
    hd_y=[]
    for s in sts:
        hd_y.append(sum(1 for a,b,i,r in s['trades'] for t in range(a,b) if int(days[t][:4])==y))
    td_y=sum(1 for x in dts if int(x[:4])==y)
    empty_y=1-np.array(hd_y)/td_y
    line=f"YEAR {y} td={td_y} entries_med={np.median(ent_y):.0f} exits_med={np.median(n_y):.0f} exits_p10={np.percentile(n_y,10):.0f} exits_p90={np.percentile(n_y,90):.0f} empty_med={np.median(empty_y):.4f} turnover_xNAV_med={2*np.median(n_y):.1f}"
    for cost in [0.0,0.0025,0.005,0.01]:
        fac=np.array([np.prod([1+x[3]-cost for x in s['trades'] if int(days[x[1]][:4])==y]) if any(int(days[x[1]][:4])==y for x in s['trades']) else 1.0 for s in sts])
        line+=f" fac{cost}_med={np.median(fac):.4f}"
        if cost>0:
            gfac=np.array([np.prod([1+x[3] for x in s['trades'] if int(days[x[1]][:4])==y]) if any(int(days[x[1]][:4])==y for x in s['trades']) else 1.0 for s in sts])
            ld=np.log(gfac)-np.log(fac)
            shr=np.where(gfac>1,ld/np.log(gfac),np.nan)
            line+=f" logdrag{cost}_med={np.median(ld):.4f} share{cost}_med={np.nanmedian(shr):.4f}(n_gross_gt1={int((gfac>1).sum())})"
    print(line)
# segments exit-year
for label,cond in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
    n_s=np.array([sum(1 for x in s['trades'] if cond(int(days[x[1]][:4]))) for s in sts],float)
    line=f"SEGMENT {label} exits_med={np.median(n_s):.0f}"
    for cost in [0.0,0.0025,0.005,0.01]:
        fac=np.array([np.prod([1+x[3]-cost for x in s['trades'] if cond(int(days[x[1]][:4]))]) for s in sts])
        line+=f" fac{cost}_med={np.median(fac):.4f}"
        if cost>0:
            gfac=np.array([np.prod([1+x[3] for x in s['trades'] if cond(int(days[x[1]][:4]))]) for s in sts])
            ld=np.log(gfac)-np.log(fac); shr=np.where(gfac>1,ld/np.log(gfac),np.nan)
            line+=f" logdrag{cost}_med={np.median(ld):.4f} share{cost}_med={np.nanmedian(shr):.4f}"
    print(line)
# rolling 2y windows (exit-year factor, descriptive)
for y0 in range(2021,2025):
    line=f"ROLL2Y {y0}-{y0+1}"
    for cost in [0.005]:
        fac=np.array([np.prod([1+x[3]-cost for x in s['trades'] if y0<=int(days[x[1]][:4])<=y0+1]) for s in sts])
        line+=f" fac{cost}_med={np.median(fac):.4f} p10={np.percentile(fac,10):.4f}"
    print(line)

# ---- random control: same entry/exit schedule per seed, random main traded non-ST price>=3 stock at entry ----
rand_curves=[]; rand_fin={c:[] for c in COSTS}
for k,s in enumerate(sts):
    rng=np.random.default_rng(10000+k)
    picks=[]
    for a,b,i,r in s['trades']:
        pool=np.where(main & traded[a] & (~ISST[a]) & np.isfinite(RAW[a]) & (RAW[a]>=3))[0]
        j=int(rng.choice(pool)); picks.append((a,b,j,float(P[b,j]/P[a,j]-1)))
    for cost in COSTS:
        rand_fin[cost].append(float(np.prod([1+x[3]-cost for x in picks])) if picks else 1.0)
    # curve at 0.5
    cash=1.0; curve=np.ones(ndays); ti=0; tr=sorted(picks)
    holdmap={}
    for a,b,j,r in tr:
        for t in range(a,b): holdmap[t]=(a,j,cash)
        cash*=(1+r-0.005); holdmap[b]=None
        # store cash after exit via second pass below
    # simpler second pass
    cash=1.0; curve=np.ones(ndays); idx=0; tr=sorted(picks)
    for t in range(s0,e0+1):
        while idx<len(tr) and tr[idx][1]<t: idx+=1
        if idx<len(tr) and tr[idx][0]<=t<=tr[idx][1]:
            a,b,j,r=tr[idx]
            if t<b: curve[t-s0]=cash*P[t,j]/P[a,j]
            else: cash*=(1+r-0.005); curve[t-s0]=cash
        else: curve[t-s0]=cash
    rand_curves.append(curve)
rand_curves=np.array(rand_curves)
o_r,fin_r,mdd_r=curve_stats("RANDOM_same_schedule_flat0.005",rand_curves,mret)
for cost in COSTS:
    print(f"RANDOM cost={cost} term_med={np.median(rand_fin[cost]):.4f} p10={np.percentile(rand_fin[cost],10):.4f} p90={np.percentile(rand_fin[cost],90):.4f}")
w62=weekly(res[0.005]['curves']); wr=weekly(rand_curves)
trnd=[stats.ttest_rel(w62[k],wr[k]).statistic for k in range(30)]
print(f"WK_T_62_vs_RANDOM med={np.median(trnd):.3f} p10={np.percentile(trnd,10):.3f} p90={np.percentile(trnd,90):.3f}")
print("TRIALS1845 arms=1 (62 current) x costs(gross/0.25/0.5/1%)=4 cells x30 seeds + random same-schedule control; new_param_search=0; thresholds frozen 1765; monthly/yearly descriptives pooled-seed not independent; no split-half, no passing verdict (292)")
print("NOTE1845 cost is flat roundtrip % of NAV deducted at exit (1+r-cost), not % of traded notional split buy/sell; turnover xNAV=2/trade is notional approx; empty share uses [ent,exit) occupancy; 2026 is Jan-Nov (11 months, td printed); yearly factor by exit year differs from curve yearly (mark-to-market) in CELL yrs.")
