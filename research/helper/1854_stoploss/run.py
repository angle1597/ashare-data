"""1854: stoploss comparison none / -8% / -12% on 62 frozen single-stock cold, hold 10d.
Reuse 1844/1765 engine verbatim (current arm: sealed-first -> pend substitute).
Stop rule (given, not scanned): on a traded day t>ent and t<planned exd, if
P[t]/P[ent]-1 <= -thr (close vs entry close, adjusted), lock trigger; sell at
next day close (t+1), deferred while suspended/not traded or sealed limit-down
(dnS), forced at e0. Recovery after trigger does not cancel. Occupancy: slot
released at actual sell close; same-day close re-entry allowed exactly as in
original engine (exit processed before pend/new-candidate entry that day);
otherwise wait for next candidate day under original gate/mask/rng(k,t).
Costs flat 0.25/0.5/1% roundtrip deducted at exit. 30 seeds. Anchor none
2.9899/2.3442/1.4380 must match or stop. Descriptive only, no passing verdict.
Data 2021-01-04..2026-11-30."""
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
print("DEF1854 62 frozen (1765/1844 current verbatim): signal t-1 mask+EW gate, rng(k,t) shuffle, sealed-first(luS)->pend substitute next non-sealed traded close; Hd=10 planned close sell, dnS/suspension defer, flat cost at exit (1+r-cost).")
print("DEF1854 stop thr in {none,0.08,0.12} given not scanned: traded day t, ent<t<planned_exd, P[t]/P[ent]-1<=-thr locks trigger, sell t+1 close defer dnS/not-traded, forced e0; no cancel on recovery; earliest trigger ent+1 close -> earliest sell ent+2 close (T+1 executable, signal-to-sell lag 1d); slot released at sell close, same-day close re-entry allowed as original (exit before entry), else next candidate day.")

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

def run62(k,cost,thr,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; plan_exd=0; pend=-1
    eq=np.zeros(e0-s0+1)
    att=blk=sub=entries=pend_entries=ntr=0
    trig=early_exit=same_as_plan=defer_days=stop_defer_days=0
    trade_r=[]; stop_r=[]; norm_r=[]; hold_days=[]; stop_hold=[]; trig_r_at_trigger=[]; trig_lag=[]
    stopped=False; trig_day=None
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd:
            if traded[t,hold] and not dnS[t,hold] or t==e0:
                r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trade_r.append(r)
                hold_days.append(t-ent)
                if stopped:
                    stop_r.append(r); stop_hold.append(t-ent)
                    if t<plan_exd: early_exit+=1
                    else: same_as_plan+=1
                    trig_lag.append(t-trig_day)
                else:
                    norm_r.append(r)
                hold=-1; stopped=False; trig_day=None
            else:
                defer_days+=1
                if stopped: stop_defer_days+=1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=plan_exd=t+Hd; entries+=1; pend_entries+=1; pend=-1; stopped=False
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; sub+=1
                else:
                    hold=i; ent=t; exd=plan_exd=t+Hd; entries+=1; stopped=False
        # stop check at close t (after any entry today; ent<t excludes entry day)
        if thr is not None and hold>=0 and not stopped and ent<t<plan_exd and traded[t,hold]:
            rr=P[t,hold]/P[ent,hold]-1
            if rr<=-thr:
                stopped=True; trig+=1; trig_day=t; trig_r_at_trigger.append(rr)
                exd=min(exd,t+1)
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,dict(att=att,blk=blk,sub=sub,entries=entries,pend_entries=pend_entries,ntr=ntr,
                   trig=trig,early_exit=early_exit,same_as_plan=same_as_plan,
                   defer_days=defer_days,stop_defer_days=stop_defer_days,
                   trade_r=trade_r,stop_r=stop_r,norm_r=norm_r,hold_days=hold_days,
                   stop_hold=stop_hold,trig_r=trig_r_at_trigger,trig_lag=trig_lag,
                   open_at_end=int(hold>=0))

ARMS=[("none",None),("stop8",0.08),("stop12",0.12)]
res={}
for name,thr in ARMS:
    for cost in [0.0025,0.005,0.01]:
        curves=[]; sts=[]
        for k in range(30):
            eq,st=run62(k,cost,thr); curves.append(eq); sts.append(st)
        curves=np.array(curves); o,fin,mdd=curve_stats(f"62_{name}_flat{cost}",curves,mret)
        def pooled(field): return np.array([x for st in sts for x in st[field]],float)
        tr, sr, nr = pooled("trade_r"), pooled("stop_r"), pooled("norm_r")
        hd, shd, trr, lag = pooled("hold_days"), pooled("stop_hold"), pooled("trig_r"), pooled("trig_lag")
        print(f"FUNNEL {name} cost={cost} att_med={np.median([x['att'] for x in sts]):.0f} att_pooled={sum(x['att'] for x in sts)} "
              f"blk_pooled={sum(x['blk'] for x in sts)} entries_med={np.median([x['entries'] for x in sts]):.0f} entries_pooled={sum(x['entries'] for x in sts)} "
              f"trades_med={np.median([x['ntr'] for x in sts]):.0f} trades_pooled={sum(x['ntr'] for x in sts)} "
              f"pend_entries_med={np.median([x['pend_entries'] for x in sts]):.0f} open_at_end_pooled={sum(x['open_at_end'] for x in sts)} "
              f"trig_med={np.median([x['trig'] for x in sts]):.0f} trig_pooled={sum(x['trig'] for x in sts)} "
              f"trig_share_of_trades_pooled={sum(x['trig'] for x in sts)/max(sum(x['ntr'] for x in sts),1):.4f} "
              f"early_exit_pooled={sum(x['early_exit'] for x in sts)} same_as_plan_pooled={sum(x['same_as_plan'] for x in sts)} "
              f"defer_days_pooled={sum(x['defer_days'] for x in sts)} stop_defer_days_pooled={sum(x['stop_defer_days'] for x in sts)} "
              f"hold_days_med_pooled={np.median(hd) if len(hd) else float('nan'):.1f} hold_days_mean_pooled={hd.mean() if len(hd) else float('nan'):.2f}")
        if len(tr):
            print(f"TRADE {name} cost={cost} n_pooled={len(tr)} gross_mean={tr.mean():.4f} gross_med={np.median(tr):.4f} win={(tr>0).mean():.4f} min={tr.min():.4f} max={tr.max():.4f}")
        if len(sr):
            print(f"STOPTRADE {name} cost={cost} n_pooled={len(sr)} gross_mean={sr.mean():.4f} gross_med={np.median(sr):.4f} win={(sr>0).mean():.4f} min={sr.min():.4f} max={sr.max():.4f} "
                  f"trig_close_r_mean={trr.mean():.4f} trig_close_r_med={np.median(trr):.4f} trig_to_sell_lag_med={np.median(lag):.0f} trig_to_sell_lag_max={lag.max():.0f} "
                  f"stop_hold_med={np.median(shd):.0f} stop_hold_mean={shd.mean():.2f}")
        if len(nr):
            print(f"NORMTRADE {name} cost={cost} n_pooled={len(nr)} gross_mean={nr.mean():.4f} gross_med={np.median(nr):.4f} win={(nr>0).mean():.4f}")
        res[(name,cost)]=(o,fin,mdd,sts)

ok=all(abs(res[("none",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR none meds={[round(res[('none',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

for cost in [0.0025,0.005,0.01]:
    a=res[("none",cost)]
    for name in ["stop8","stop12"]:
        b=res[(name,cost)]; pdiff=b[1]-a[1]; pratio=b[1]/a[1]; dmdd=b[2]-a[2]
        print(f"DIFF {name}-none cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
              f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
              f"paired_ratio_med={np.median(pratio):.4f} frac_better={(pdiff>0).mean():.4f} frac_zero={(np.abs(pdiff)<1e-12).mean():.4f} frac_worse={(pdiff<0).mean():.4f} "
              f"mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} paired_mdd_diff_med_pp={100*np.median(dmdd):.2f} "
              f"seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f} "
              f"trades_med_diff={np.median([x['ntr'] for x in b[3]])-np.median([x['ntr'] for x in a[3]]):.0f}")
print("TRIALS1854 arms=3(none/-8%/-12% given) x costs(0.25/0.5/1%)=9 cells x30 seeds; new_param_search=0, no threshold scan; pooled trade stats across seeds not independent; descriptive only, no split-half, no passing verdict (292)")
print("NOTE1854 stop sells next close not trigger close (one-day lag gap included); intraday low breach without close breach does not trigger; deferral can push actual loss well past thr; early exit frees slot and may add trades (frequency/occupancy effect included in terminal diff, not pure same-trade truncation); eqw no cost; 2026 Jan-Nov only.")
