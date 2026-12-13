"""1862: lockup-exit descriptive on 1847 price3 arm. Based on 1847:
 >=3 yuan filter gain + low-price tail risk, 62 frozen single-stock cold.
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
mask,cands = build(elig3)
pool=[c for c in cands[s0:e0] if c is not None]
print(f"FUNNEL price3 elig_days_med={np.median(elig3[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={len(pool)} cand_pool_total={sum(len(c) for c in pool)}")
print("DEF1862 baseline=1847 price3 arm verbatim (62 frozen, Hd=10, flat cost at exit). Events in hold window (ent,ex] i.e. ent+1..ex: "
      "low3=traded & RAW finite & RAW<3; st=ISST point-in-time True (any traded state); susp=not traded (no bar/volume). "
      "Forced-exit hypothetical arms (descriptive only, rule NOT changed): trigger in {any,low3,st,susp}; event day d (d>ent) -> exit attempt from d+1, "
      "sell first day traded & not sealed limit-down (dnS, plus ST 5% sealed approx ISST&R<=-4.5%&close at low), defer otherwise; T+1 respected (exit>ent always); "
      "scheduled Hd=10 exit unchanged if earlier; freed cash redeploys via same candidate/seed logic (terminal diff includes redeployment). Costs 0.25/0.5/1%, 30 seeds.")

EV = {
 "low3": traded & np.isfinite(RAW) & (RAW<3),
 "st": ISST.copy(),
 "susp": ~traded,
}
EV["any"] = EV["low3"] | EV["st"] | EV["susp"]
# ST-aware sealed limit-down for forced-exit sellability only
dnS_st = dnS | (ISST & traded & (R<=-0.045) & (Cf<=Lf*1.001))

def run62f(k,cost,trigger=None,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; pend_sig=-1
    eq=np.zeros(e0-s0+1); att=blk=sub=nosub=entries=pend_entries=ntr=0
    forced=0; forced_defer_days=0
    trades=[]; cur=None; force_due=False; force_since=None
    for t in range(s0,e0+1):
        if hold>=0 and trigger and not force_due and t-1>ent and EV[trigger][t-1,hold]:
            force_due=True; force_since=t
        if hold>=0 and (t>=exd or force_due) and ((traded[t,hold] and not dnS_st[t,hold]) or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1
            is_forced = bool(force_due and t<exd)
            if is_forced: forced+=1; forced_defer_days+=int(t-force_since)
            cur.update(ex=t,ex_date=days[t],r=float(r),hold_days=int(t-ent),forced=is_forced)
            trades.append(cur); hold=-1; cur=None; force_due=False; force_since=None
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1; pend_entries+=1; force_due=False
                cur=dict(seed=k,i=int(hold),sym=syms[hold],ent=t,ent_date=days[t],sig=pend_sig,
                         raw_ent=float(RAW[t,hold]),pend=True)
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
                    hold=i; ent=t; exd=t+Hd; entries+=1; force_due=False
                    cur=dict(seed=k,i=int(i),sym=syms[i],ent=t,ent_date=days[t],sig=t-1,
                             raw_ent=float(RAW[t,i]),pend=False)
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,dict(att=att,blk=blk,sub=sub,nosub=nosub,entries=entries,pend_entries=pend_entries,
                   ntr=ntr,trades=trades,open_end=int(hold>=0),forced=forced,forced_defer_days=forced_defer_days)

ARMS=[("baseline",None),("force_any","any"),("force_low3","low3"),("force_st","st"),("force_susp","susp")]
res={}
for name,trig in ARMS:
    for cost in [0.0025,0.005,0.01]:
        curves=[]; sts=[]
        for k in range(30):
            eq,st=run62f(k,cost,trig); curves.append(eq); sts.append(st)
        curves=np.array(curves); o,fin,mdd=curve_stats(f"62_price3_{name}_flat{cost}",curves,mret)
        print(f"FUNNELRUN {name} cost={cost} att_med={np.median([x['att'] for x in sts]):.0f} blk_med={np.median([x['blk'] for x in sts]):.0f} "
              f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
              f"trades_pooled={sum(x['ntr'] for x in sts)} forced_pooled={sum(x['forced'] for x in sts)} "
              f"forced_per_seed_med={np.median([x['forced'] for x in sts]):.0f} forced_defer_days_pooled={sum(x['forced_defer_days'] for x in sts)} "
              f"open_end_seeds={sum(x['open_end'] for x in sts)}/30")
        res[(name,cost)]=(o,fin,mdd,sts)

ok=all(abs(res[("baseline",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR62 baseline meds={[round(res[('baseline',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

for name,_ in ARMS[1:]:
    for cost in [0.0025,0.005,0.01]:
        a=res[("baseline",cost)]; b=res[(name,cost)]
        pdiff=b[1]-a[1]; pratio=b[1]/a[1]; dmdd=b[2]-a[2]
        print(f"DIFF {name}-baseline cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
              f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
              f"paired_ratio_med={np.median(pratio):.4f} frac_gt={(pdiff>0).mean():.4f} frac_zero={(np.abs(pdiff)<1e-12).mean():.4f} frac_neg={(pdiff<0).mean():.4f} "
              f"mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} paired_mdd_diff_med_pp={100*np.median(dmdd):.2f} "
              f"seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f} "
              f"yrs_diff="+" ".join(f"{2021+i}={b[0]['yrs'][i]-a[0]['yrs'][i]:.4f}" for i in range(6)))

# ---- Event descriptives on baseline trades (trade set cost-independent; use 0.5% run) ----
sts=res[("baseline",0.005)][3]
alltr=[tr for st in sts for tr in st['trades']]
print(f"BASETRADES pooled={len(alltr)} per_seed_med={np.median([x['ntr'] for x in sts]):.0f} "
      f"entry_raw_lt3={sum(tr['raw_ent']<3 for tr in alltr)} entry_isST={sum(bool(ISST[tr['ent'],tr['i']]) for tr in alltr)} "
      f"hold_days_med={np.median([tr['hold_days'] for tr in alltr]):.0f} hold_gt10={sum(tr['hold_days']>10 for tr in alltr)} "
      f"hold_gt60={sum(tr['hold_days']>60 for tr in alltr)} hold_max={max(tr['hold_days'] for tr in alltr)}")
for ev in ["low3","st","susp","any"]:
    per=[]  # (seed, ndays, first_lag, hold_days, r)
    for tr in alltr:
        seg=EV[ev][tr['ent']+1:tr['ex']+1, tr['i']]
        nd=int(seg.sum())
        if nd: per.append((tr['seed'],nd,int(np.argmax(seg))+1,tr['hold_days'],tr['r'],tr))
    seeds_hit=len(set(p[0] for p in per))
    per_seed=[sum(1 for p in per if p[0]==k) for k in range(30)]
    if per:
        ndays=np.array([p[1] for p in per],float); lags=np.array([p[2] for p in per],float)
        rr=np.array([p[4] for p in per]); share_hold=np.array([p[1]/p[3] for p in per])
        print(f"EVENT {ev} trades_hit_pooled={len(per)}/{len(alltr)} share={len(per)/len(alltr):.4f} seeds_hit={seeds_hit}/30 "
              f"hits_per_seed_med={np.median(per_seed):.0f} hits_per_seed_max={max(per_seed)} "
              f"event_days_total_pooled={int(ndays.sum())} event_days_per_hit_med={np.median(ndays):.0f} p90={np.percentile(ndays,90):.0f} max={ndays.max():.0f} "
              f"first_lag_med={np.median(lags):.0f} first_lag_p10={np.percentile(lags,10):.0f} first_lag_p90={np.percentile(lags,90):.0f} "
              f"event_share_of_hold_med={np.median(share_hold):.4f} hit_gross_mean={rr.mean():.4f} hit_gross_med={np.median(rr):.4f} hit_win={(rr>0).mean():.4f}")
    else:
        print(f"EVENT {ev} trades_hit_pooled=0/{len(alltr)} share=0.0000 seeds_hit=0/30")
# combos
from collections import Counter
combos=Counter()
for tr in alltr:
    key=tuple(ev for ev in ["low3","st","susp"] if EV[ev][tr['ent']+1:tr['ex']+1,tr['i']].any())
    combos[key]+=1
for key,cnt in sorted(combos.items(),key=lambda x:-x[1]):
    print(f"COMBO {'+'.join(key) if key else 'none'} n={cnt} share={cnt/len(alltr):.4f}")
# event by entry year
for y in range(2021,2027):
    sub=[tr for tr in alltr if int(tr['ent_date'][:4])==y]
    if not sub: continue
    parts=[]
    for ev in ["low3","st","susp"]:
        h=sum(bool(EV[ev][tr['ent']+1:tr['ex']+1,tr['i']].any()) for tr in sub)
        parts.append(f"{ev}={h}({h/len(sub):.4f})")
    print(f"EVENTYEAR {y} trades={len(sub)} "+" ".join(parts))
# worst / longest event trades examples
evtr=[]
for tr in alltr:
    nd={ev:int(EV[ev][tr['ent']+1:tr['ex']+1,tr['i']].sum()) for ev in ["low3","st","susp"]}
    if any(nd.values()): evtr.append((tr,nd))
for tr,nd in sorted(evtr,key=lambda x:x[0]['r'])[:8]:
    print(f"EVENTWORST sym={tr['sym']} seed={tr['seed']} ent={tr['ent_date']} ex={tr['ex_date']} raw_ent={tr['raw_ent']:.4f} "
          f"gross_r={tr['r']:.4f} hold_days={tr['hold_days']} low3_days={nd['low3']} st_days={nd['st']} susp_days={nd['susp']}")
for tr,nd in sorted(evtr,key=lambda x:-x[0]['hold_days'])[:8]:
    print(f"EVENTLONG sym={tr['sym']} seed={tr['seed']} ent={tr['ent_date']} ex={tr['ex_date']} raw_ent={tr['raw_ent']:.4f} "
          f"gross_r={tr['r']:.4f} hold_days={tr['hold_days']} low3_days={nd['low3']} st_days={nd['st']} susp_days={nd['susp']}")

# ---- Same-trade counterfactual: exit at first sellable day after first event (no redeployment) ----
for ev in ["low3","st","susp","any"]:
    diffs=[]; saved=[]
    for tr in alltr:
        seg=np.where(EV[ev][tr['ent']+1:tr['ex']+1,tr['i']])[0]
        if len(seg)==0: continue
        d=tr['ent']+1+int(seg[0])
        x=None
        for t in range(d+1, min(tr['ex'],e0)+1):
            if traded[t,tr['i']] and not dnS_st[t,tr['i']]: x=t; break
        if x is None or x>=tr['ex']: continue  # forced exit not earlier than actual
        r_f=P[x,tr['i']]/P[tr['ent'],tr['i']]-1
        diffs.append(r_f-tr['r']); saved.append(tr['ex']-x)
    if diffs:
        dd=np.array(diffs)
        print(f"SAMETRADE {ev} n_earlier_exit={len(dd)} gross_diff_mean={dd.mean():.4f} gross_diff_med={np.median(dd):.4f} "
              f"frac_better={(dd>0).mean():.4f} days_saved_med={np.median(saved):.0f} days_saved_max={max(saved)} "
              f"note=same-trade gross, cost cancels approx (one exit either way), no redeployment")
    else:
        print(f"SAMETRADE {ev} n_earlier_exit=0")
print("TRIALS1862 arms=5 (baseline + force any/low3/st/susp descriptive) x costs(0.25/0.5/1%)=15 cells x30 seeds; new_param_search=0 (no threshold scan, trigger definitions fixed by task); pooled-seed descriptives not independent; no split-half, no passing verdict (292), rule unchanged")
print("NOTE1862 susp=~traded in panel (suspension vs data gap indistinguishable, unverified vs exchange halt list); ST flag point-in-time isST from bs_aligned_v2, announcement timing unverified; low3 uses RAW close_bs<3 on traded days only (suspended days not counted as low3); forced-exit sellability uses dnS + ST 5% sealed approx, intraday queue/liquidity unverified; open-at-end unsettled in cash, curve marks it; terminal diff includes redeployment + path dependence, same-trade diff excludes it.")
