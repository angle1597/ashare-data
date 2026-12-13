"""1847: >=3 yuan filter gain + low-price tail risk, 62 frozen single-stock cold.
Two arms only: current RAW>=3 vs drop price floor (RAW finite only), all else same,
same seeds rng(k,t). Percentile ranks recomputed within each arm's elig universe
(consequence of dropping floor; stated). 0 new params (no 2/4 yuan tiers, 1771 done).
Tail: entered trades in no-floor arm with RAW[entry]<3 (also signal-day RAW),
gross r distribution, ST-after, delist-proxy. Costs 0.25/0.5/1% flat, 30 seeds.
Anchor 62 current med 2.9899/2.3442/1.4380 must reproduce or stop. No passing verdict."""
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
print("DEF1847 62 frozen (1765/1844 verbatim): signal t-1 mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 within elig, EW gate above[t-1], shuffled-first (rng(k,t)) at t close, sealed luS -> pend substitute first non-sealed, Hd=10 close sell defer limit-down/suspension, flat cost at exit (1+r-cost). Arm price3: elig requires RAW>=3. Arm nofloor: elig requires RAW finite only (price floor dropped); percentile ranks recomputed within nofloor elig (universe expansion consequence). All other filters identical: main, ~ISST point-in-time, hist>=120, bad60==0, amt_raw>0.")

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
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma

def pct_within(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp

def build(elig):
    mask = elig & (pct_within(r20,elig)>0.6) & (pct_within(amt_raw,elig)<=0.2) & (pct_within(off60,elig)<=0.2)
    cands=[None]*T
    for t in range(s0,e0):
        if not above[t-1]: continue
        idx=np.where(mask[t-1] & traded[t] & elig[t])[0]
        if len(idx): cands[t]=idx
    return mask,cands

elig3 = base_elig & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0)
eligN = base_elig & np.isfinite(RAW) & (amt_raw>0)  # floor dropped only
arms={}
for name,elig in [("price3",elig3),("nofloor",eligN)]:
    mask,cands=build(elig)
    pool=[c for c in cands[s0:e0] if c is not None]
    pool_tot=sum(len(c) for c in pool)
    # <3 share in candidate pool: RAW at entry day t
    low=0; low_sig=0
    for t in range(s0,e0):
        if cands[t] is None: continue
        low+=int((RAW[t,cands[t]]<3).sum()); low_sig+=int((RAW[t-1,cands[t]]<3).sum())
    print(f"FUNNEL {name} elig_days_med={np.median(elig[s0:e0].sum(1)):.0f} elig_days_mean={elig[s0:e0].sum(1).mean():.1f} "
          f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} gate_days={int(above[s0:e0].sum())}/{e0-s0} "
          f"cand_days={len(pool)} cand_pool_total={pool_tot} cand_pool_low3_entry={low} cand_pool_low3_share={low/pool_tot if pool_tot else float('nan'):.4f} "
          f"cand_pool_low3_signal={low_sig} cand_pool_low3_signal_share={low_sig/pool_tot if pool_tot else float('nan'):.4f}")
    arms[name]=(elig,mask,cands)

# delist proxy: last traded index in panel; never trades in final 20 panel days before e0
last_traded=np.full(N,-1)
for i in range(N):
    idx=np.where(traded[:e0+1,i])[0]
    if len(idx): last_traded[i]=idx[-1]
delist_proxy = last_traded < (e0-20)  # disappeared >20 trading days before window end, never resumes in window
print(f"DELISTPROXY def=last_traded<e0-20 ({days[e0-20]}) & never resumes by {days[e0]}; main_stocks_flagged={int((delist_proxy&main).sum())}/{int(main.sum())} note=suspension/long-halt indistinguishable, proxy only, unverified vs exchange delist list")

def run62(k,cost,cands,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; pend_sig=-1
    eq=np.zeros(e0-s0+1); att=blk=sub=nosub=entries=pend_entries=ntr=0
    trades=[]  # dict per completed trade
    cur=None
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1
            cur.update(ex=t,ex_date=days[t],r=float(r),hold_days=int(t-ent))
            trades.append(cur); hold=-1; cur=None
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1; pend_entries+=1
                cur=dict(i=int(hold),sym=syms[hold],ent=t,ent_date=days[t],sig=pend_sig,
                         raw_ent=float(RAW[t,hold]),raw_sig=float(RAW[pend_sig,hold]) if pend_sig>=0 else float('nan'),pend=True)
                pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; pend_sig=t-1; sub+=1
                    else: nosub+=1
                else:
                    hold=i; ent=t; exd=t+Hd; entries+=1
                    cur=dict(i=int(i),sym=syms[i],ent=t,ent_date=days[t],sig=t-1,
                             raw_ent=float(RAW[t,i]),raw_sig=float(RAW[t-1,i]),pend=False)
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    # open-at-end trade not in trades (cash not settled); count it
    return eq,dict(att=att,blk=blk,sub=sub,nosub=nosub,entries=entries,pend_entries=pend_entries,ntr=ntr,trades=trades,open_end=int(hold>=0))

res={}
for name in ["price3","nofloor"]:
    cands=arms[name][2]
    for cost in [0.0025,0.005,0.01]:
        curves=[]; sts=[]
        for k in range(30):
            eq,st=run62(k,cost,cands); curves.append(eq); sts.append(st)
        curves=np.array(curves); o,fin,mdd=curve_stats(f"62_{name}_flat{cost}",curves,mret)
        low_ent=[sum(1 for tr in st['trades'] if tr['raw_ent']<3) for st in sts]
        print(f"FUNNELRUN {name} cost={cost} att_med={np.median([x['att'] for x in sts]):.0f} blk_med={np.median([x['blk'] for x in sts]):.0f} "
              f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
              f"trades_pooled={sum(x['ntr'] for x in sts)} low3_trades_med={np.median(low_ent):.0f} low3_trades_pooled={sum(low_ent)} "
              f"low3_trade_share_pooled={sum(low_ent)/max(sum(x['ntr'] for x in sts),1):.4f} "
              f"seeds_with_low3={sum(v>0 for v in low_ent)}/30 open_end_seeds={sum(x['open_end'] for x in sts)}/30")
        res[(name,cost)]=(o,fin,mdd,sts)

ok=all(abs(res[("price3",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR62 price3 meds={[round(res[('price3',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

for cost in [0.0025,0.005,0.01]:
    a=res[("price3",cost)]; b=res[("nofloor",cost)]
    pdiff=b[1]-a[1]; pratio=b[1]/a[1]; dmdd=b[2]-a[2]
    print(f"DIFF nofloor-price3 cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
          f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
          f"paired_ratio_med={np.median(pratio):.4f} frac_nofloor_gt={(pdiff>0).mean():.4f} frac_zero={(np.abs(pdiff)<1e-12).mean():.4f} frac_neg={(pdiff<0).mean():.4f} "
          f"mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} paired_mdd_diff_med_pp={100*np.median(dmdd):.2f} "
          f"seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f} "
          f"yrs_diff="+" ".join(f"{2021+i}={b[0]['yrs'][i]-a[0]['yrs'][i]:.4f}" for i in range(6)))

def tail_desc(label,trades):
    if not trades:
        print(f"TAIL {label} n_pooled=0"); return
    rr=np.array([tr['r'] for tr in trades],float)
    raw=np.array([tr['raw_ent'] for tr in trades],float)
    uniq=len(set(tr['i'] for tr in trades))
    # ST / delist
    st_ent=np.mean([ISST[tr['ent'],tr['i']] for tr in trades])
    st_hold=np.mean([ISST[tr['ent']:tr['ex']+1,tr['i']].any() for tr in trades])
    st_60=np.mean([ISST[tr['ent']:min(tr['ent']+61,e0+1),tr['i']].any() for tr in trades])
    st_ever_after=np.mean([ISST[tr['ent']:e0+1,tr['i']].any() for tr in trades])
    dl=np.mean([delist_proxy[tr['i']] for tr in trades])
    dl_uniq=np.mean([delist_proxy[i] for i in set(tr['i'] for tr in trades)])
    st_ever_uniq=np.mean([ISST[:,i].any() for i in set(tr['i'] for tr in trades)])
    worst=sorted(trades,key=lambda x:x['r'])[:5]
    print(f"TAIL {label} n_pooled={len(rr)} uniq_syms={uniq} raw_ent_med={np.median(raw):.4f} raw_ent_min={raw.min():.4f} raw_ent_p10={np.percentile(raw,10):.4f} "
          f"gross_mean={rr.mean():.4f} gross_med={np.median(rr):.4f} gross_p1={np.percentile(rr,1):.4f} gross_p5={np.percentile(rr,5):.4f} "
          f"gross_p10={np.percentile(rr,10):.4f} gross_p90={np.percentile(rr,90):.4f} gross_p95={np.percentile(rr,95):.4f} gross_p99={np.percentile(rr,99):.4f} "
          f"win={(rr>0).mean():.4f} le_-10pct={(rr<=-0.10).mean():.4f} le_-20pct={(rr<=-0.20).mean():.4f} le_-30pct={(rr<=-0.30).mean():.4f} "
          f"ge_20pct={(rr>=0.20).mean():.4f} ge_50pct={(rr>=0.50).mean():.4f} min={rr.min():.4f} max={rr.max():.4f} "
          f"net05_mean={rr.mean()-0.005:.4f} hold_days_med={np.median([tr['hold_days'] for tr in trades]):.0f} hold_days_max={max(tr['hold_days'] for tr in trades)} "
          f"st_at_entry_share={st_ent:.4f} st_during_hold_share={st_hold:.4f} st_within60d_share={st_60:.4f} st_ever_after_entry_share={st_ever_after:.4f} "
          f"delist_proxy_share_pooled={dl:.4f} delist_proxy_share_uniq={dl_uniq:.4f} st_ever_panel_share_uniq={st_ever_uniq:.4f}")
    for tr in worst:
        print(f"TAILWORST {label} sym={tr['sym']} ent={tr['ent_date']} ex={tr['ex_date']} raw_ent={tr['raw_ent']:.4f} gross_r={tr['r']:.4f} hold_days={tr['hold_days']} delist_proxy={bool(delist_proxy[tr['i']])} st_ever_after={bool(ISST[tr['ent']:e0+1,tr['i']].any())}")

# tail at 0.5% cost run (gross r cost-independent; trade set identical across costs? entries depend only on occupancy dates, not cash -> same)
for name in ["nofloor","price3"]:
    alltr=[tr for st in res[(name,0.005)][3] for tr in st['trades']]
    tail_desc(f"{name}_all",alltr)
    tail_desc(f"{name}_low3_entry",[tr for tr in alltr if tr['raw_ent']<3])
    tail_desc(f"{name}_ge3_entry",[tr for tr in alltr if tr['raw_ent']>=3])
    tail_desc(f"{name}_low3_signal",[tr for tr in alltr if tr['raw_sig']<3])

# low3 by entry year (nofloor)
alltr=[tr for st in res[("nofloor",0.005)][3] for tr in st['trades']]
for y in range(2021,2027):
    sub=[tr for tr in alltr if int(tr['ent_date'][:4])==y]
    low=[tr for tr in sub if tr['raw_ent']<3]
    if sub:
        rr=np.array([tr['r'] for tr in low]) if low else np.array([])
        print(f"LOW3YEAR {y} trades_pooled={len(sub)} low3={len(low)} low3_share={len(low)/len(sub):.4f} "
              f"low3_gross_mean={rr.mean() if len(rr) else float('nan'):.4f} low3_gross_med={np.median(rr) if len(rr) else float('nan'):.4f} low3_min={rr.min() if len(rr) else float('nan'):.4f}")

for name in ["price3","nofloor"]:
    sts=res[(name,0.005)][3]
    ntr=np.array([x['ntr'] for x in sts]); mx=np.array([max([tr['hold_days'] for tr in x['trades']],default=0) for x in sts])
    longtr=[tr for st in sts for tr in st['trades'] if tr['hold_days']>60]
    print(f"LOCKUP {name} trades_per_seed_min={ntr.min()} p10={np.percentile(ntr,10):.0f} med={np.median(ntr):.0f} p90={np.percentile(ntr,90):.0f} max={ntr.max()} "
          f"maxhold_per_seed_med={np.median(mx):.0f} maxhold_per_seed_max={mx.max()} seeds_maxhold_gt60={int((mx>60).sum())}/30 seeds_maxhold_gt250={int((mx>250).sum())}/30 "
          f"long_gt60_trades_pooled={len(longtr)} long_gt60_low3={sum(tr['raw_ent']<3 for tr in longtr)} long_gt60_uniq_syms={len(set(tr['i'] for tr in longtr))}")
    for tr in sorted(longtr,key=lambda x:-x['hold_days'])[:8]:
        print(f"LOCKUPTR {name} sym={tr['sym']} ent={tr['ent_date']} ex={tr['ex_date']} raw_ent={tr['raw_ent']:.4f} gross_r={tr['r']:.4f} hold_days={tr['hold_days']} delist_proxy={bool(delist_proxy[tr['i']])}")
print("TRIALS1847 arms=2 (price3/nofloor) x costs(0.25/0.5/1%)=6 cells x30 seeds; new_param_search=0; no 2/4 yuan tiers (1771); tail descriptives pooled-seed not independent; no split-half, no passing verdict (292)")
print("NOTE1847 dropping floor also expands percentile-rank universe and candidate pool composition (not pure same-pool addition); low3 defined by RAW close_bs at entry (signal variant also printed); ST at entry =0 by construction (elig ~ISST); delist is last-traded proxy only, unverified vs exchange list; open-at-end position unsettled in cash (count printed), curve marks it.")
